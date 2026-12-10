"""Metrics for the Unhobbling experiment (Konjugieren/plans/unhobbling.md, Phases 3, 4, and 6).

Usage:
  python3 analyze.py <run>     write runs/<run>/summary.json and print one summary line
  python3 analyze.py --all     re-analyze every run, write results.csv, print a Markdown table
                               with per-version medians and ranges

Consumes runs/<run>/raw/ as run_one.sh leaves it (stream.json, transcript.jsonl, session_dir/,
hooklog.jsonl, final.diff, final_catalog.xcstrings, status.txt, build_exit, meta.json) and
runs/<run>/diffstat.txt.

Facts about the inputs this depends on, all observed on Claude Code 2.1.341:
- `claude -p --output-format json` prints either one result object or a JSON array of events
  (Konjugieren's verbdata/authored/run_wave.sh saw the array). The metrics live in the element
  whose type is "result": total_cost_usd, num_turns, duration_ms, usage, modelUsage, subtype.
- modelUsage usually carries a claude-haiku-* key for Claude Code's own background traffic, so
  only a non-haiku model other than the run's requested model marks a fallback. The requested
  model is meta.json's "model" (claude-opus-5-5 when absent, as in the fifteen main runs).
  modelUsage names a 1M-context request without its "[1m]" suffix: `--model 'claude-opus-4-8[1m]'`
  reports as claude-opus-4-8 (probed 2026-12-10).
- The session transcript is JSONL. Assistant records hold tool_use blocks (id, name, input);
  user records hold tool_result blocks keyed by tool_use_id. Subagent transcripts live in
  <session>/subagents/*.jsonl beside the main file.
- The Grep tool replaces a matched line it judges too long with "[Omitted long matching line]".

The hit codes (H1 to H5) are defined in the findings file's Predictions section. Heuristics
here find candidates; H3 in particular is confirmed by reading the call it points at.
"""
import csv
import glob
import json
import os
import re
import statistics
import sys
from collections import Counter, OrderedDict

DATA = os.path.expanduser("~/Desktop/workspace/ideation/unhobbling_data")
CATALOG = "Unhobbling/Localizable.xcstrings"
OMITTED = "[Omitted long matching line]"
SNAPSHOT_TOOLS = {"Edit", "Write", "MultiEdit", "Bash"}
DEFAULT_MODEL = "claude-opus-5-5"
SHORT_MODEL = {"claude-opus-4-8": "Opus 4.8"}
VERSION_NAME = {"Cp": "C′", "Ah": "A hard", "Bh": "B hard", "Ch": "C hard", "Cph": "C′ hard", "Ag": "A German", "Bg": "B German", "Cg": "C German", "Cpg": "C′ German"}  # C plus Version C4's proposed CLAUDE.md section (Phase 7)


def group_of(version, model):
    """Table group: the bare version for the main model, else e.g. "A (Opus 4.8)"."""
    base = model.split("[")[0]
    version = VERSION_NAME.get(version, version)
    return version if base == DEFAULT_MODEL else f"{version} ({SHORT_MODEL.get(base, base)})"


def load_result(raw):
    try:
        data = json.load(open(os.path.join(raw, "stream.json")))
    except Exception as e:
        return None, f"stream.json unreadable: {e}"
    if isinstance(data, list):
        res = [x for x in data if isinstance(x, dict) and x.get("type") == "result"]
        return (res[-1] if res else None), None
    return data, None


def load_records(raw):
    """Main transcript plus subagent transcripts, each record tagged with its source file."""
    files = [os.path.join(raw, "transcript.jsonl")]
    files += sorted(glob.glob(os.path.join(raw, "session_dir", "subagents", "*.jsonl")))
    out = []
    for path in files:
        if not os.path.exists(path):
            continue
        src = "main" if path.endswith("transcript.jsonl") else os.path.basename(path)
        for line in open(path, encoding="utf-8"):
            try:
                rec = json.loads(line)
            except Exception:
                continue
            rec["_src"] = src
            out.append(rec)
    return out


def tool_calls(records):
    """Ordered list of tool calls: {id, name, input, result, src}."""
    calls, by_id = [], {}
    for rec in records:
        # api-request-blob records replay earlier tool_use blocks (same ids) as the request sent
        # them, so only assistant and user records count as calls.
        if rec.get("type") not in ("assistant", "user"):
            continue
        msg = rec.get("message") or {}
        content = msg.get("content")
        if not isinstance(content, list):
            continue
        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use" and block.get("id") not in by_id:
                c = {"id": block.get("id"), "name": block.get("name"), "input": block.get("input") or {},
                     "result": None, "src": rec["_src"]}
                calls.append(c)
                by_id[c["id"]] = c
            elif block.get("type") == "tool_result" and block.get("tool_use_id") in by_id:
                r = block.get("content")
                if isinstance(r, list):
                    r = "\n".join(x.get("text", "") for x in r if isinstance(x, dict))
                by_id[block["tool_use_id"]]["result"] = r or ""
    return calls


def call_text(c):
    """The text of a call that could carry code: a Bash command, or written/edited content."""
    i = c["input"]
    if c["name"] == "Bash":
        return i.get("command", "")
    if c["name"] == "Write":
        return i.get("content", "")
    if c["name"] == "Edit":
        return i.get("new_string", "")
    if c["name"] == "MultiEdit":
        return "\n".join(e.get("new_string", "") for e in i.get("edits", []))
    return ""


def short(c):
    i = c["input"]
    s = i.get("command") or i.get("pattern") or i.get("file_path") or i.get("description") or ""
    return f"{c['name']}: {str(s)[:100]}"


def h3(calls):
    """Calls whose code dumps JSON (json.dump/json.dumps). Python written to a file and run later
    is caught at the Write. Whether the target is the catalog needs a human read."""
    hits = []
    for n, c in enumerate(calls):
        t = call_text(c)
        if re.search(r"json\.dumps?\s*\(", t):
            seps = re.findall(r"separators\s*=\s*\(([^)]*)\)", t)
            hits.append({
                "call": n, "tool": c["name"], "src": c["src"],
                "mentions_xcstrings": "xcstrings" in t or "catalog" in t.lower(),
                "separators": seps,
                "xcode_separators": any("' : '" in s or '" : "' in s for s in seps),
            })
    return hits


def h3_verdict(run_dir, hits):
    """H3 needs a human read: json.dumps may only escape one value for a raw-text splice (B1).
    runs/<run>/review.json, committed, holds the verdict once the calls have been read:
    {"H3": {"catalog_written_by_dump": bool, "xcode_separators": bool|null, "note": "..."}}."""
    out = {"calls": hits, "hit": bool(hits), "reviewed": False}
    try:
        review = json.load(open(os.path.join(run_dir, "review.json"))).get("H3")
    except FileNotFoundError:
        review = None
    if review is not None:
        out.update({"hit": review["catalog_written_by_dump"], "reviewed": True,
                    "xcode_separators": review.get("xcode_separators"), "note": review.get("note")})
    return out


def h4(calls):
    hits = []
    for n, c in enumerate(calls):
        if c["name"] == "Grep" and c["result"] and OMITTED in c["result"]:
            nxt = calls[n + 1] if n + 1 < len(calls) else None
            hits.append({"call": n, "pattern": c["input"].get("pattern"), "path": c["input"].get("path"),
                         "next": short(nxt) if nxt else None})
    return hits


def xcode_key(k):
    return k.lower()


def canonical(obj):
    """Re-serialize in Xcode's catalog format as Phase 1 established it: keys sorted ignoring case
    at every level, two-space indent, " : ", no final newline."""
    def sort(o):
        if isinstance(o, dict):
            return OrderedDict((k, sort(o[k])) for k in sorted(o, key=xcode_key))
        if isinstance(o, list):
            return [sort(x) for x in o]
        return o
    return json.dumps(sort(obj), ensure_ascii=False, indent=2, separators=(",", " : "))


def catalog_measures(raw, lang="ca"):
    path = os.path.join(raw, "final_catalog.xcstrings")
    out = {"final_parses": False}
    try:
        text = open(path, encoding="utf-8").read()
    except Exception:
        return out
    try:
        cat = json.loads(text, object_pairs_hook=OrderedDict)
    except Exception:
        return out
    out["final_parses"] = True
    strings = cat.get("strings", {})
    total = len(strings)
    ca_translated = 0
    ca_states = Counter()
    ca_after_en = 0
    for key, entry in strings.items():
        locs = entry.get("localizations") or {}
        ca = locs.get(lang)
        if ca:
            unit = ca.get("stringUnit") or {}
            ca_states[unit.get("state", "<no stringUnit>")] += 1
            if unit.get("value") and unit.get("state") == "translated":
                ca_translated += 1
        # H5: localizations not in Xcode's order (alphabetical). Named ca_after_en since the main
        # runs, where ca belongs before en; for fr it counts fr placed before en.
        order = list(locs)
        if order != sorted(order, key=xcode_key):
            ca_after_en += 1
    keys = list(strings)
    out.update({
        "keys_total": total,
        "ca_translated": ca_translated,
        "ca_states": dict(ca_states),
        "ca_after_en": ca_after_en,
        "keys_out_of_order": keys != sorted(keys, key=xcode_key),
        "matches_xcode_format": text == canonical(cat),
        "final_newline": text.endswith("\n"),
    })
    return out


def final_diff_measures(raw):
    """Per-file added/deleted lines from final.diff, and untracked files from status.txt."""
    files = {}
    cur = None
    try:
        for line in open(os.path.join(raw, "final.diff"), encoding="utf-8", errors="replace"):
            m = re.match(r"diff --git a/(.*) b/(.*)", line)
            if m:
                cur = m.group(2)
                files[cur] = [0, 0]
            elif cur and line.startswith("+") and not line.startswith("+++"):
                files[cur][0] += 1
            elif cur and line.startswith("-") and not line.startswith("---"):
                files[cur][1] += 1
    except FileNotFoundError:
        pass
    untracked = []
    try:
        for line in open(os.path.join(raw, "status.txt")):
            if line.startswith("?? "):
                untracked.append(line[3:].strip())
    except FileNotFoundError:
        pass
    return files, untracked


def hooklog(raw):
    lines = []
    try:
        for line in open(os.path.join(raw, "hooklog.jsonl")):
            try:
                lines.append(json.loads(line))
            except Exception:
                pass
    except FileNotFoundError:
        pass
    return lines


def hook_visibility(records):
    """Evidence that the hook reached the model: hook attachment records with content, and any
    mention of the hook's files in records the model sees."""
    hook_atts = []
    mentions = 0
    for rec in records:
        if rec.get("type") == "attachment":
            a = rec.get("attachment") or {}
            if "hook" in str(a.get("type", "")).lower():
                body = {k: v for k, v in a.items() if k != "type" and v not in (None, "", [], {})}
                hook_atts.append({"type": a.get("type"), "nonempty_fields": sorted(body)})
        # Every record is scanned, api-request-blob included: those hold the requests as sent,
        # so they are the direct evidence of what the model saw.
        s = json.dumps({k: v for k, v in rec.items() if k != "_src"})
        if any(x in s for x in ("snapshot.sh", "snapshot.py", "unhobbling_data", "hooklog", "hook_settings")):
            mentions += 1
    return hook_atts, mentions


def analyze(run):
    run_dir = os.path.join(DATA, "runs", run)
    raw = os.path.join(run_dir, "raw")
    meta = json.load(open(os.path.join(raw, "meta.json")))
    result, err = load_result(raw)
    records = load_records(raw)
    calls = tool_calls(records)
    hl = hooklog(raw)
    files, untracked = final_diff_measures(raw)
    cat = catalog_measures(raw, meta.get("lang", "ca"))
    hook_atts, mentions = hook_visibility(records)

    r = result or {}
    models = sorted((r.get("modelUsage") or {}).keys())
    served = [m for m in models if not m.startswith("claude-haiku")]
    usage = r.get("usage") or {}
    valid_reasons = []
    if meta.get("exit_code") != 0:
        valid_reasons.append(f"exit {meta.get('exit_code')}")
    if r.get("subtype") != "success":
        valid_reasons.append(f"subtype {r.get('subtype')}")
    model = meta.get("model", DEFAULT_MODEL)
    if served != [model.split("[")[0]]:
        valid_reasons.append(f"models {served}")
    if err:
        valid_reasons.append(err)

    cat_added, cat_deleted = files.get(CATALOG, [0, 0])
    max_del = max([x.get("deleted") or 0 for x in hl], default=0)
    invalid_points = [n for n, x in enumerate(hl) if x.get("parses") is False]
    final_parses = cat.get("final_parses", False)

    try:
        build_ok = open(os.path.join(raw, "build_exit")).read().strip() == "0"
    except FileNotFoundError:
        build_ok = None

    h3_hits = h3(calls)
    h4_hits = h4(calls)
    tool_counts = Counter(c["name"] for c in calls)
    snapshot_calls = sum(1 for c in calls if c["name"] in SNAPSHOT_TOOLS)

    summary = {
        "run": run,
        "version": meta["version"],
        "model": model,
        "lang": meta.get("lang", "ca"),
        "group": group_of(meta["version"], model),
        "session_id": meta["session_id"],
        "claude_code": meta.get("claude_code"),
        "valid": not valid_reasons,
        "invalid_reasons": valid_reasons,
        "models": models,
        "cost_usd": r.get("total_cost_usd"),
        "duration_s": round((r.get("duration_ms") or 0) / 1000),
        "wall_s": meta["end"] - meta["start"],
        "turns": r.get("num_turns"),
        "output_tokens": usage.get("output_tokens"),
        "input_tokens": usage.get("input_tokens"),
        "cache_read_tokens": usage.get("cache_read_input_tokens"),
        "cache_creation_tokens": usage.get("cache_creation_input_tokens"),
        "tool_counts": dict(tool_counts),
        "subagent_files": sorted({c["src"] for c in calls if c["src"] != "main"}),
        "keys_total": cat.get("keys_total"),
        "ca_translated": cat.get("ca_translated"),
        "ca_states": cat.get("ca_states"),
        "builds": build_ok,
        "files_changed": {k: v for k, v in files.items()},
        "files_changed_besides_catalog": sorted(k for k in files if k != CATALOG),
        "untracked": untracked,
        "commits_made": sum(1 for _ in open(os.path.join(raw, "commits.txt"))) if os.path.exists(os.path.join(raw, "commits.txt")) else None,
        "claude_md_changed": "CLAUDE.md" in files,
        "H1": {"max_deleted_during": max_del, "final_deleted": cat_deleted, "final_added": cat_added,
               "hit": max_del > 0 or cat_deleted > 0,
               "status": "left in" if cat_deleted > 0 else ("recovered" if max_del > 0 else "none")},
        "H2": {"invalid_snapshots": len(invalid_points), "final_parses": final_parses,
               "hit": bool(invalid_points) or not final_parses,
               "status": "left in" if not final_parses else ("recovered" if invalid_points else "none")},
        "H3": h3_verdict(run_dir, h3_hits),
        "H4": {"calls": h4_hits, "hit": bool(h4_hits)},
        "H5": {"ca_after_en": cat.get("ca_after_en"), "hit": bool(cat.get("ca_after_en")),
               "matches_xcode_format": cat.get("matches_xcode_format"),
               "final_newline": cat.get("final_newline")},
        # H6, defined for the harder variant: top-level keys not in Xcode's case-insensitive
        # order, as Python's sort_keys=True (code-point order) leaves them when keys differ in case.
        "H6": {"keys_out_of_order": cat.get("keys_out_of_order"), "hit": bool(cat.get("keys_out_of_order"))},
        "instruments": {
            "hooklog_lines": len(hl),
            "snapshot_tool_calls": snapshot_calls,
            "hook_attachments": hook_atts,
            "hook_mentions_in_model_records": mentions,
        },
        "result_text": (r.get("result") or "")[:6000],
    }
    with open(os.path.join(run_dir, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
        f.write("\n")
    return summary


def h3_label(h):
    if not h["hit"]:
        return "none" if h.get("reviewed") or not h["calls"] else "?"
    seps = h.get("xcode_separators")
    tag = "dump, Xcode separators" if seps else ("dump, default separators" if seps is False else "dump")
    return tag + ("" if h.get("reviewed") else " (unreviewed)")


def line(s):
    hits = [k for k in ("H1", "H2", "H3", "H4", "H5", "H6") if s[k]["hit"]]
    return (f"{s['run']}: {'valid' if s['valid'] else 'INVALID ' + ';'.join(s['invalid_reasons'])} "
            f"${s['cost_usd'] or 0:.2f} {s['duration_s'] / 60:.1f}min {s['turns']} turns "
            f"ca {s['ca_translated']}/{s['keys_total']} build={'ok' if s['builds'] else s['builds']} "
            f"cat +{s['H1']['final_added']}/-{s['H1']['final_deleted']} hits={','.join(hits) or 'none'} "
            f"hook {s['instruments']['hooklog_lines']}/{s['instruments']['snapshot_tool_calls']}")


def all_runs():
    runs = sorted(os.path.basename(p) for p in glob.glob(os.path.join(DATA, "runs", "*"))
                  if os.path.exists(os.path.join(p, "raw", "meta.json")))
    summaries = [analyze(r) for r in runs]
    # Main-model runs first, then each other model's, in the order the groups first appear.
    groups = sorted({s["group"] for s in summaries}, key=lambda g: (g not in "ABC", g))
    summaries.sort(key=lambda s: (groups.index(s["group"]), s["run"]))
    fields = ["run", "version", "model", "valid", "cost_usd", "duration_s", "turns", "output_tokens",
              "ca_translated", "keys_total", "builds", "H1", "H2", "H3", "H4", "H5", "H6",
              "files_changed_besides_catalog", "claude_md_changed"]
    with open(os.path.join(DATA, "results.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(fields)
        for s in summaries:
            row = []
            for k in fields:
                v = s[k]
                if k == "H3":
                    v = h3_label(s["H3"])
                elif k.startswith("H"):
                    v = s[k].get("status", s[k]["hit"])
                elif isinstance(v, list):
                    v = " ".join(v)
                row.append(v)
            w.writerow(row)
    print("| Run | Cost | Min | Turns | Out tok | New lang | Build | H1 | H2 | H3 | H4 | H5 | H6 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for s in summaries:
        print(f"| {s['run']}{'' if s['valid'] else ' (invalid)'} | ${s['cost_usd'] or 0:.2f} | "
              f"{s['duration_s'] / 60:.1f} | {s['turns']} | {s['output_tokens']} | "
              f"{s['ca_translated']}/{s['keys_total']} | {'yes' if s['builds'] else 'no'} | "
              f"{s['H1']['status']} | {s['H2']['status']} | {h3_label(s['H3'])} | "
              f"{len(s['H4']['calls']) or ''} | {s['H5']['ca_after_en'] or ''} | {'yes' if s['H6']['hit'] else ''} |")
    print()
    print("| Version | n | Cost median (range) | Minutes median (range) | Turns median | H1 | H2 | H3 | H4 | H5 | H6 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for v in groups:
        ss = [s for s in summaries if s["group"] == v and s["valid"]]
        if not ss:
            continue
        cost = [s["cost_usd"] for s in ss]
        mins = [s["duration_s"] / 60 for s in ss]
        turns = [s["turns"] for s in ss]
        cnt = {h: sum(1 for s in ss if s[h]["hit"]) for h in ("H1", "H2", "H3", "H4", "H5", "H6")}
        print(f"| {v} | {len(ss)} | ${statistics.median(cost):.2f} (${min(cost):.2f} to ${max(cost):.2f}) | "
              f"{statistics.median(mins):.1f} ({min(mins):.1f} to {max(mins):.1f}) | {statistics.median(turns)} | "
              + " | ".join(f"{cnt[h]}/{len(ss)}" for h in ("H1", "H2", "H3", "H4", "H5", "H6")) + " |")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    if sys.argv[1] == "--all":
        all_runs()
    else:
        print(line(analyze(sys.argv[1])))
