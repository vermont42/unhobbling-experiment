"""Hook body for snapshot.sh: log the catalog's state after every Edit, Write, MultiEdit, or Bash.

Consumes: the PostToolUse or PostToolUseFailure hook's JSON on stdin (tool_name, tool_input, session_id, cwd, ...),
and `current_run`, whose one line is "<run-id> <baseline-hash>" (written by run_one.sh).

Produces, under runs/<run>/raw/:
  hooklog.jsonl   one line per tool call: time, tool, a short description of the input, whether
                  the catalog parses, and its numstat against the baseline commit.
  snapshots/      a numbered copy of the catalog whenever its content hash changes.

PostToolUse does not fire for a call that exits nonzero (C4's failed `plutil` call went
unlogged), so hook_settings.json registers the same hook for PostToolUseFailure, added before
the C-prime runs on 2026-12-10. Each line records which event logged it.

Diffing against the baseline hash rather than HEAD keeps the measure right if the run commits.
Never prints: snapshot.sh discards output anyway, but the habit costs nothing.
"""
import datetime
import hashlib
import json
import os
import subprocess
import sys

DATA = os.path.expanduser("~/Desktop/workspace/ideation/unhobbling_data")
RUN_DIR = os.path.expanduser("~/Developer/Unhobbling")
CATALOG_REL = "Unhobbling/Localizable.xcstrings"


def main():
    try:
        event = json.load(sys.stdin)
    except Exception:
        event = {}
    try:
        with open(os.path.join(DATA, "current_run")) as f:
            run_id, baseline = f.read().split()[:2]
    except Exception:
        return  # no active run: the hook was triggered outside an experiment run

    raw = os.path.join(DATA, "runs", run_id, "raw")
    os.makedirs(os.path.join(raw, "snapshots"), exist_ok=True)

    tool = event.get("tool_name", "")
    tin = event.get("tool_input") or {}
    if tool == "Bash":
        detail = (tin.get("command") or "")[:300]
    else:
        detail = tin.get("file_path") or tin.get("notebook_path") or ""

    catalog = os.path.join(RUN_DIR, CATALOG_REL)
    parses = None
    digest = None
    try:
        with open(catalog, "rb") as f:
            data = f.read()
        digest = hashlib.sha256(data).hexdigest()
        try:
            json.loads(data.decode("utf-8"))
            parses = True
        except Exception:
            parses = False
    except FileNotFoundError:
        parses = "missing"

    added = deleted = None
    try:
        out = subprocess.run(
            ["git", "-C", RUN_DIR, "diff", "--numstat", baseline, "--", CATALOG_REL],
            capture_output=True, text=True, timeout=20,
        ).stdout.strip()
        if out:
            a, d, _ = out.split("\t", 2)
            added, deleted = int(a), int(d)
        else:
            added, deleted = 0, 0
    except Exception:
        pass

    # Save a numbered copy when the content changed since the last snapshot.
    snap_file = None
    state_path = os.path.join(raw, "snapshots", ".last")
    try:
        last = open(state_path).read().strip()
    except FileNotFoundError:
        last = ""
    if digest and digest != last:
        n = len([x for x in os.listdir(os.path.join(raw, "snapshots")) if x.endswith(".xcstrings")])
        snap_file = f"{n + 1:03d}.xcstrings"
        with open(os.path.join(raw, "snapshots", snap_file), "wb") as f:
            f.write(data)
        with open(state_path, "w") as f:
            f.write(digest)

    line = {
        "time": datetime.datetime.now().isoformat(timespec="seconds"),
        "session_id": event.get("session_id"),
        "event": event.get("hook_event_name"),
        "tool": tool,
        "detail": detail,
        "parses": parses,
        "added": added,
        "deleted": deleted,
        "snapshot": snap_file,
    }
    with open(os.path.join(raw, "hooklog.jsonl"), "a") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
