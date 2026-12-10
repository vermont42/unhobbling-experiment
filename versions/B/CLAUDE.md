# CLAUDE.md

Unhobbling is a simple SwiftUI iOS app. Its one screen is a list of fruits, each shown with its
emoji. A toolbar button, About, opens a sheet on where fruit names come from.

## Build and verify

This project uses the [`ios-build-verify`](https://github.com/vermont42/ios-build-verify) Claude
Code skill. Its per-project config is `.claude/ios-build-verify.config.sh`. Resolve the scripts
once per session:

```bash
export IBV_SCRIPTS=$(dirname "$(find ~/.claude/plugins/marketplaces -path '*ios-build-verify*' -name build_app.sh 2>/dev/null | head -1)")
```

Then build with `"$IBV_SCRIPTS/build_app.sh"` and launch with `"$IBV_SCRIPTS/launch_app.sh"`,
which waits for the list's `fruit_list` identifier. The skill's `SKILL.md`, beside the scripts
folder, describes the other operations: tapping by identifier, screenshots, and reading the UI.

The app's simulator is **"Unhobbling iPhone 17"** (iOS 26.3), UDID
`9B4FCB55-C597-4F38-BB29-B37526335531`. Name the UDID in `simctl` commands.

The iOS 26 simulator draws emoji as boxes holding a question mark, though devices show them
correctly. A non-rendering emoji on the simulator is fine and needs no fix.

## Localization

User-facing strings live in `Unhobbling/Localizable.xcstrings`, a String Catalog. English (`en`)
is the source language, and `ca` is a known region of the project. Swift code reaches each string
through `Unhobbling/L.swift`, whose nested enums wrap `String(localized:)` calls keyed by stable
identifiers: `L.Fruit.banana` reads the key `Fruit.banana`, and `L.About.text` reads
`About.text`.

## Editing Localizable.xcstrings

**Validation:** After every `Localizable.xcstrings` edit, validate JSON integrity before building:

```bash
python3 -c "import json; json.load(open('Unhobbling/Localizable.xcstrings'))"
```

**Never round-trip the file through `json.load` + `json.dump`.** When adding whole entries, the
instinct is to parse the file, mutate the dict, and dump it back. Doing so rewrites every line:
Xcode writes `"key" : value` (space before the colon) and `json.dump` writes `"key": value`, so the
whole file churns without a single value changing.

Add entries as **raw text** instead, rendered in Xcode's exact format and spliced at an anchor:

```python
entry = (
    '    "Fruit.fig" : {\n'
    '      "extractionState" : "manual",\n'
    '      "localizations" : {\n'
    '        "en" : {\n'
    '          "stringUnit" : {\n'
    '            "state" : "translated",\n'
    '            "value" : "Fig"\n'
    '          }\n'
    '        }\n'
    '      }\n'
    '    },\n'
)
anchor = '    "Fruit.grapes" : {'      # the key this one sorts before
assert text.count(anchor) == 1         # never splice on an ambiguous anchor
text = text.replace(anchor, entry + anchor)
```

Reading the file with `json.load` is always safe; only writing it back is not. Parsing to *read*
existing values and emitting raw text to *write* is the combination that works.

**`git diff --stat` is the check that catches this**, and it catches it in a way JSON validation
cannot: the round-tripped file is perfectly valid JSON. A correct addition shows insertions and
**zero deletions**. Any deletions mean existing entries were reformatted, so revert and retry.

### Searching within Localizable.xcstrings

Long values in `Localizable.xcstrings`, such as `About.text`, occupy a single very long JSON line.
Grep matches against these lines are truncated to `[Omitted long matching line]`, making Grep
results useless for inspecting content. Instead:

1. **To find which key contains a phrase:** Use Grep to get the line number, then use Read with an
   offset to view that line.
2. **To find and replace text:** Use Python via Bash, with a unique nearby string as an anchor to
   target the correct language section.
