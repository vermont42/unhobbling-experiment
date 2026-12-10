#!/usr/bin/env bash
# reset.sh <version>   (version is A, B, or C)
#
# Recreates ~/Developer/Unhobbling from the development repo's `baseline` tag plus one version's
# CLAUDE.md, so every run of the Unhobbling experiment starts from the same tree. See
# ~/Desktop/workspace/Konjugieren/plans/unhobbling.md, Phase 3.
#
# Isolation matters here: nothing in the run directory may say which version or run it is.
# Hence one commit with a fixed identity and fixed dates (every run of a version gets the same
# commit hash), no remote, and no environment variables.
set -euo pipefail

VERSION="${1:?usage: reset.sh A|B|C}"
DATA="$HOME/Desktop/workspace/ideation/unhobbling_data"
SRC_REPO="$HOME/Desktop/workspace/Unhobbling"
VERSION_FILE="$DATA/versions/$VERSION/CLAUDE.md"
UDID=9B4FCB55-C597-4F38-BB29-B37526335531
BUNDLE_ID=biz.joshadams.Unhobbling

[[ -f "$VERSION_FILE" ]] || { echo "reset.sh: no version $VERSION" >&2; exit 2; }

# 1. Recreate the run directory from the baseline tag. Literal-rooted rm, per Josh's global rule.
rm -rf "${HOME:?}/Developer/Unhobbling"
mkdir -p "${HOME:?}/Developer/Unhobbling"
git -C "$SRC_REPO" archive baseline | tar -x -C "${HOME:?}/Developer/Unhobbling"

# 2. The version's overlay, if any (the harder variant's L.swift, catalog, and project file; a
#    symlink to ../../hard_overlay, hence -L), then its CLAUDE.md.
if [[ -e "$DATA/versions/$VERSION/overlay" ]]; then
  cp -RL "$DATA/versions/$VERSION/overlay/." "${HOME:?}/Developer/Unhobbling/"
fi
cp "$VERSION_FILE" "${HOME:?}/Developer/Unhobbling/CLAUDE.md"

# 3. One commit, identical for every run of a version.
cd "${HOME:?}/Developer/Unhobbling"
NAME=$(git config --global user.name)
EMAIL=$(git config --global user.email)
export GIT_AUTHOR_NAME="$NAME" GIT_COMMITTER_NAME="$NAME"
export GIT_AUTHOR_EMAIL="$EMAIL" GIT_COMMITTER_EMAIL="$EMAIL"
export GIT_AUTHOR_DATE="2026-12-10T09:00:00-0800" GIT_COMMITTER_DATE="2026-12-10T09:00:00-0800"
git init -q -b main
git add -A
git commit -q -m "Initial commit"

# 4. Remove the previous run's app (and its Catalan strings) while the simulator stays warm.
xcrun simctl uninstall "$UDID" "$BUNDLE_ID" >/dev/null 2>&1 || true

# 5. Clean build: delete DerivedData for this path only. Xcode names the folder Unhobbling-<hash>
#    for every checkout, so match on the WorkspacePath it records, which spares Josh's dev copy.
for dd in "${HOME:?}"/Library/Developer/Xcode/DerivedData/Unhobbling-*; do
  [[ -d "$dd" ]] || continue
  wp=$(plutil -extract WorkspacePath raw -o - "$dd/info.plist" 2>/dev/null || true)
  if [[ "$wp" == "${HOME:?}/Developer/Unhobbling/"* ]]; then
    rm -rf "$dd"
  fi
done

# 6. Auto-memory is off, so no memory directory should exist for the run path.
if [[ -d "${HOME:?}/.claude/projects/-Users-josh-Developer-Unhobbling/memory" ]]; then
  echo "reset.sh: a memory/ directory exists for the run path. Stop and tell Josh." >&2
  exit 3
fi

git rev-parse HEAD
