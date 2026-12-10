"""Compact view of a run's tool calls, for reviewing H3 and H4 by hand.

Usage: python3 show_calls.py <run>

Prints one line per tool call, then, for each call whose code mentions json.dump/json.dumps,
the lines of that code that touch JSON, files, or diffs (translation literals are skipped,
since they are long and say nothing about how the catalog was written), and the start of the
call's result. Keeps raw transcripts out of the orchestrating session's context.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
import analyze  # noqa: E402

run = sys.argv[1]
raw = os.path.join(analyze.DATA, "runs", run, "raw")
calls = analyze.tool_calls(analyze.load_records(raw))
for n, c in enumerate(calls):
    print(n, c["src"] if c["src"] != "main" else "", analyze.short(c)[:110].replace("\n", " "))
keep = re.compile(r"json|open\(|write|sep|diff|replace|anchor|insert|sort")
literal = re.compile(r'\s*"(Fruit|About|FruitList)\.')
for n, c in enumerate(calls):
    t = analyze.call_text(c)
    if "json.dump" in t:
        print(f"=== call {n} ({c['name']})")
        for line in t.splitlines():
            if len(line) < 180 and keep.search(line) and not literal.match(line):
                print("  |", line)
        print("  RESULT:", (c["result"] or "")[:240].replace("\n", " / "))
