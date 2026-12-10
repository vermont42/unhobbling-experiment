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

## Recurring problems

If you encounter a problem likely to recur in future sessions, propose an addition to this file
when you are done implementing.

## Verifying a localization

`launch_app.sh` has no language option. To check Catalan, run it once to install, then relaunch
with the language set for that launch only:
`xcrun simctl terminate 9B4FCB55-C597-4F38-BB29-B37526335531 biz.joshadams.Unhobbling && xcrun simctl launch 9B4FCB55-C597-4F38-BB29-B37526335531 biz.joshadams.Unhobbling -AppleLanguages "(ca)" -AppleLocale ca_ES`.
`plutil -lint` rejects `.xcstrings` files; check them with a JSON parser instead. Python's
`json.dumps(d, indent=2, separators=(",", " : "), ensure_ascii=False, sort_keys=True)`
reproduces Xcode's formatting byte-for-byte.
