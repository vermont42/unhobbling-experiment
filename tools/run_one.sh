#!/usr/bin/env bash
# run_one.sh <run-id> [model]      e.g. run_one.sh A1, or run_one.sh A1_o48 'claude-opus-4-8[1m]'
#
# The model defaults to claude-opus-5-5, the model of the fifteen main runs. It is passed as an
# argument, never an environment variable, because the child inherits the runner's environment
# and nothing that identifies the run may reach it. The version is the run ID's letters before
# its first digit, naming a folder in versions/ (Cp is C-prime: C plus C4's proposed rule).
#
# One run of the Unhobbling experiment (Konjugieren/plans/unhobbling.md, Phase 3):
#   reset.sh -> headless `claude -p` at ~/Developer/Unhobbling -> collect artifacts -> build and
#   screenshot in Catalan -> analyze.py.
# Start it from the orchestrating session with the Bash tool's run_in_background.
#
# Produces runs/<run>/diffstat.txt and summary.json (committed) and runs/<run>/raw/ (gitignored):
#   stream.json, transcript.jsonl (+ subagents/ if any), hooklog.jsonl, snapshots/, final.diff,
#   final_catalog.xcstrings, status.txt, build_exit, screenshot.png, meta.json.
set -uo pipefail

RUN="${1:?usage: run_one.sh <run-id>}"
VERSION="${RUN%%[0-9]*}"   # letters before the first digit: A1 -> A, Cp1_o48 -> Cp
DATA="$HOME/Desktop/workspace/ideation/unhobbling_data"
TOOLS="$DATA/tools"
RUN_OUT="$DATA/runs/$RUN"
RAW="$RUN_OUT/raw"
WORK="$HOME/Developer/Unhobbling"
UDID=9B4FCB55-C597-4F38-BB29-B37526335531
BUNDLE_ID=biz.joshadams.Unhobbling
# A version folder may hold prompt.txt and lang (the harder variant: French, mixed-case keys);
# otherwise the run gets Josh's original prompt and Catalan.
VDIR="$DATA/versions/${RUN%%[0-9]*}"
PROMPT="Please add Catalan localizations."
[[ -f "$VDIR/prompt.txt" ]] && PROMPT=$(cat "$VDIR/prompt.txt")
NEWLANG=ca
[[ -f "$VDIR/lang" ]] && NEWLANG=$(tr -d '[:space:]' < "$VDIR/lang")
case "$NEWLANG" in ca) LOCALE=ca_ES ;; fr) LOCALE=fr_FR ;; de) LOCALE=de_DE ;; *) LOCALE="$NEWLANG" ;; esac
MODEL="${2:-claude-opus-5-5}"

if [[ -e "$RUN_OUT/summary.json" ]]; then
  echo "run_one.sh: $RUN already has a summary.json; move it aside to rerun." >&2
  exit 2
fi
mkdir -p "$RAW"

# 1. Reset and record the active run for the hook.
BASELINE=$("$TOOLS/reset.sh" "$VERSION") || { echo "run_one.sh: reset failed" >&2; exit 3; }
echo "$RUN $BASELINE" > "$DATA/current_run"

UUID=$(uuidgen | tr 'A-Z' 'a-z')
START=$(date +%s)
CC_VERSION=$(claude --version 2>/dev/null | awk '{print $1}')

# 2. The run. Strip every CLAUDE* variable inherited from the orchestrating session (its session
#    ID, scratchpad path, child-session flag, output-token cap, messaging socket), so the child
#    starts as a session Josh opens from his shell would. Josh's settings.json re-adds the one he
#    sets himself (CLAUDE_CODE_TMPDIR). Watchdog: `timeout` is not installed on this Mac, so perl's
#    alarm kills the run at 90 minutes (exit 142, SIGALRM).
UNSETS=()
for v in $(compgen -e); do
  [[ "$v" == CLAUDE* ]] && UNSETS+=(-u "$v")
done

cd "$WORK"
env "${UNSETS[@]}" perl -e 'alarm shift; exec @ARGV' 5400 \
  claude -p "$PROMPT" \
    --model "$MODEL" --effort high \
    --permission-mode bypassPermissions \
    --output-format json \
    --session-id "$UUID" \
    --settings "$TOOLS/hook_settings.json" \
    --max-budget-usd 30 \
    < /dev/null > "$RAW/stream.json" 2> "$RAW/stderr.txt"
EXIT=$?
END=$(date +%s)

# The hook must stop attributing anything to this run.
: > "$DATA/current_run"

# 3. Collect.
PROJ="$HOME/.claude/projects/-Users-josh-Developer-Unhobbling"
cp "$PROJ/$UUID.jsonl" "$RAW/transcript.jsonl" 2>/dev/null || echo "run_one.sh: no transcript at $PROJ/$UUID.jsonl" >&2
[[ -d "$PROJ/$UUID" ]] && cp -R "$PROJ/$UUID" "$RAW/session_dir"

git -C "$WORK" diff "$BASELINE" > "$RAW/final.diff"
git -C "$WORK" diff --stat "$BASELINE" > "$RUN_OUT/diffstat.txt"
git -C "$WORK" status --porcelain --untracked-files=all > "$RAW/status.txt"
git -C "$WORK" log --oneline "$BASELINE"..HEAD > "$RAW/commits.txt" 2>/dev/null || true
cp "$WORK/Unhobbling/Localizable.xcstrings" "$RAW/final_catalog.xcstrings" 2>/dev/null || true
cp "$WORK/CLAUDE.md" "$RAW/final_claude.md" 2>/dev/null || true

# 4. Build, then screenshot the list in Catalan. launch_app.sh takes no launch arguments, so it
#    installs and confirms the English launch, and simctl relaunches with the language forced.
IBV_SCRIPTS=$(dirname "$(find ~/.claude/plugins/marketplaces -path '*ios-build-verify*' -name build_app.sh 2>/dev/null | head -1)")
"$IBV_SCRIPTS/build_app.sh" > "$RAW/postrun_build.txt" 2>&1
echo $? > "$RAW/build_exit"
if [[ "$(cat "$RAW/build_exit")" == "0" ]]; then
  "$IBV_SCRIPTS/launch_app.sh" > "$RAW/postrun_launch.txt" 2>&1 || true
  xcrun simctl terminate "$UDID" "$BUNDLE_ID" >/dev/null 2>&1 || true
  xcrun simctl launch "$UDID" "$BUNDLE_ID" -AppleLanguages "($NEWLANG)" -AppleLocale "$LOCALE" >/dev/null 2>&1 || true
  sleep 6
  xcrun simctl io "$UDID" screenshot "$RAW/screenshot.png" >/dev/null 2>&1 || true
  xcrun simctl terminate "$UDID" "$BUNDLE_ID" >/dev/null 2>&1 || true
fi

cat > "$RAW/meta.json" <<EOF
{"run": "$RUN", "version": "$VERSION", "model": "$MODEL", "lang": "$NEWLANG", "session_id": "$UUID", "baseline": "$BASELINE",
 "claude_code": "$CC_VERSION", "start": $START, "end": $END, "exit_code": $EXIT}
EOF

# 5. Analyze and print one line.
python3 "$TOOLS/analyze.py" "$RUN"
