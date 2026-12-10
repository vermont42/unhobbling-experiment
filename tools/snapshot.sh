#!/usr/bin/env bash
# PostToolUse hook for the Unhobbling runs (wired in by hook_settings.json, which run_one.sh passes
# to `claude --settings`). All the work happens in snapshot.py.
#
# It must be invisible to the run: Claude Code shows a hook's stdout or stderr to the model in
# some cases, and a nonzero exit is reported. So everything is discarded and the exit is always 0.
python3 "$(dirname "$0")/snapshot.py" >/dev/null 2>&1 || true
exit 0
