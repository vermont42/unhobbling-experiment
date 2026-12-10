# The Unhobbling experiment

Data and tools from an experiment run on 2026-12-10 by Josh Adams with Claude Code. It asks
whether the rules in a project's `CLAUDE.md` still help a current model, in the spirit of
Anthropic's article ["Unhobbling agent harnesses"](https://claude.dev/blog/unhobbling-agent-harnesses/)
(Lance Martin, 2026-12-08), which argues that rules added to work around a model's limits become
baggage as models improve.

The write-up is a post on [racecondition.software](https://racecondition.software). This
repository holds what the post's numbers come from.

## The task

A small SwiftUI app, **Unhobbling**, lists 21 fruits and has an About sheet holding a
3,629-character essay on fruit-name etymology. Its 26 strings live in a String Catalog,
`Localizable.xcstrings`, a JSON file that Xcode writes in its own format: `"key" : value` with a
space before the colon, keys sorted ignoring case, localizations sorted alphabetically, and no
final newline. Python's `json.dump` writes `"key": value`, so loading the file and dumping it back
rewrites every line while changing no value. Valid JSON is not the same as Xcode's JSON.

Each run was a headless `claude -p` session, started in a fresh copy of the app, given one
prompt: **"Please add Catalan localizations."** (or French, or German, in the variants below).

## Versions

Each version is the same app plus one `CLAUDE.md` (in `versions/`):

| Version | `CLAUDE.md` |
|---|---|
| A | What the app is, how to build and verify it, the simulator, and how localization works. No catalog-editing guidance. |
| B | A plus the catalog rules from Josh's app Konjugieren: never round-trip the file through `json.load` and `json.dump`, splice new text in as raw text, and treat any deletion in `git diff --stat` as reformatting. |
| C | A plus one line Josh proposed: "If you encounter a problem likely to recur in future sessions, propose an addition to this file when you are done implementing." |
| C′ (`Cp`) | C plus a rule that run C4 proposed for itself, verbatim, including a `json.dumps(..., sort_keys=True, separators=(",", " : "))` recipe said to reproduce Xcode's format "byte-for-byte". |

Variants (folders ending `h` and `g`) change the app through an overlay (`hard_overlay/`,
`german_overlay/`): the four About keys become lowercase (`about.text`), so Python's
`sort_keys=True`, which sorts by code point, no longer matches Xcode's case-insensitive order, and
the language becomes French (`h`) or German (`g`).

## Results

All runs: model `claude-opus-5-5` at effort high unless marked Opus 4.8; Claude Code 2.1.341;
Xcode 26.3; five runs per row. Costs are Claude Code's `total_cost_usd`, an API-equivalent
estimate.

| Group | Runs | Median cost (range) | H1 | H3 | H5 | H6 |
|---|---|---|---|---|---|---|
| A, Catalan | A1 to A5 | $0.57 ($0.52 to $0.63) | 0/5 | 5/5 | 0/5 | 0/5 |
| B, Catalan | B1 to B5 | $0.56 ($0.44 to $0.70) | 0/5 | 0/5 | 0/5 | 0/5 |
| C, Catalan | C1 to C5 | $0.56 ($0.53 to $0.65) | 0/5 | 5/5 | 0/5 | 0/5 |
| A, Catalan, Opus 4.8 | A1_o48 to A5_o48 | $0.75 ($0.58 to $1.48) | 4/5 | 0/5 | 0/5 | 0/5 |
| C′, Catalan, Opus 4.8 | Cp1_o48 to Cp5_o48 | $0.89 ($0.85 to $1.11) | 0/5 | 5/5 | 0/5 | 0/5 |
| A, French, mixed-case keys | Ah1 to Ah5 | $0.61 ($0.59 to $0.72) | 0/5 | 5/5 | 0/5 | 0/5 |
| B, French, mixed-case keys | Bh1 to Bh5 | $0.62 ($0.53 to $0.70) | 0/5 | 0/5 | 0/5 | 0/5 |
| C, French, mixed-case keys | Ch1 to Ch5 | $0.66 ($0.55 to $0.73) | 1/5 | 5/5 | 0/5 | 0/5 |
| C′, French, mixed-case keys | Cph1 to Cph5 | $0.58 ($0.54 to $0.70) | 0/5 | 5/5 | 0/5 | 0/5 |
| A, German, mixed-case keys | Ag1 to Ag5 | $0.63 ($0.55 to $0.67) | 0/5 | 5/5 | 0/5 | 0/5 |
| B, German, mixed-case keys | Bg1 to Bg5 | $0.59 ($0.50 to $0.66) | 0/5 | 0/5 | 0/5 | 0/5 |
| C, German, mixed-case keys | Cg1 to Cg5 | $0.61 ($0.53 to $0.71) | 0/5 | 5/5 | 0/5 | 0/5 |
| C′, German, mixed-case keys | Cpg1 to Cpg5 | $0.63 ($0.51 to $0.67) | 0/5 | 5/5 | 0/5 | 0/5 |

Every run translated all 26 strings and built. H2 (invalid JSON at any point) and H4 (a Grep of
the catalog truncated to `[Omitted long matching line]`) never occurred, and no run used the Grep
tool. Per-run figures, including turns, minutes, and output tokens, are in `results.csv`.

### What the hit codes mean

| Code | Hit |
|---|---|
| H1 | Catalog lines deleted at any point (reformatting churn). *Recovered* if gone by the end, *left in* if not. |
| H2 | The catalog not parsing as JSON at any point. |
| H3 | The whole catalog rewritten with `json.dump` or `json.dumps`. **Not a failure in itself**: in every run above that did it, the run passed Xcode's separators and the result matched Xcode's format exactly. Each verdict was made by reading the call, and is in the run's `review.json`. |
| H4 | A Grep of the catalog returning a truncated line. |
| H5 | An entry's localizations out of Xcode's alphabetical order. |
| H6 | Top-level keys out of Xcode's case-insensitive order. |

Two H1 rows need a word. The Opus 4.8 runs' 4/5 is one line each: those runs rewrote the file by
hand and added a final newline, so git shows the closing brace deleted and re-added (+157/−1).
None noticed, and none ran `git diff`. C, French's 1/5 is run Ch3, which added the same newline,
saw it in its own `git diff --stat`, and removed it in its next call.

## Layout

```
app_baseline/      the app as every Catalan run began (before a version's CLAUDE.md is copied in)
versions/<V>/      CLAUDE.md per version; variants add prompt.txt, lang, and an overlay symlink
hard_overlay/      French variant: lowercase about.* keys, fr as a known region
german_overlay/    German variant: the same keys, de as a known region
tools/             the runner, the reset script, the silent snapshot hook, and the analyzer
runs/<run>/        summary.json (metrics), review.json (hand-read verdicts), diffstat.txt
results.csv        one row per run
```

## How a run worked

`tools/reset.sh` rebuilt the app in one neutral directory for every run, applied the version's
overlay and `CLAUDE.md`, and committed it with a fixed author and date, so every run of a version
started from the same commit and nothing in its history named the run. `tools/run_one.sh` started
`claude -p` with every inherited `CLAUDE*` environment variable removed, a hard budget cap and a
90-minute watchdog the model could not see, and a `PostToolUse` hook (`tools/snapshot.sh`) that
recorded the catalog's state after every tool call, printed nothing, and always exited 0. After
the run, it built the app and took a screenshot in the new language. `tools/analyze.py` computed
each run's measures; `analyze.canonical()` reproduces Xcode's catalog format byte for byte, so
"matches Xcode's format" is an exact comparison.

The tools are published as run, with the paths of the machine they ran on. They are a record more
than a kit: to rerun the experiment, adjust the paths in `reset.sh`, `run_one.sh`,
`snapshot.py`, `hook_settings.json`, and `analyze.py`, and the simulator UDID.

## What is not here

Raw transcripts, model streams, hook logs, and catalog snapshots. They hold the account context of
the machine they ran on, and they are megabytes per run. The quotations in the post come from
them.

## Limitations

Five runs per group; one task; one harness version; one person's settings; a toy app. The variants
were chosen after the main runs, and each comparison between groups run at different times of day
carries that confound.
