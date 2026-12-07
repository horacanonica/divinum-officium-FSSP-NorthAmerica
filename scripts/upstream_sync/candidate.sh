#!/usr/bin/env bash
# Prepare a candidate in an isolated clean checkout. Never writes a remote.
set -euo pipefail
upstream=$(git rev-parse --verify "${1:?upstream tip required}^{commit}")
requested=${2:-}
base=$(git rev-parse HEAD)
test -z "$(git status --porcelain)" || { echo 'Checkout is not clean.' >&2; exit 1; }
target=$upstream
if [[ -n "$requested" ]]; then
  if [[ ! "$requested" =~ ^[0-9a-f]{40}$ ]] ||
     ! grep -Fx "$requested" < <(git rev-list --first-parent "$upstream") >/dev/null; then
    echo 'Pick a full 40-character commit on the first-parent history of upstream master.' >&2
    exit 1
  fi
  target=$requested
fi
if git merge-base --is-ancestor "$target" "$base"; then
  echo "Upstream ${target:0:12} is already in the fork. Nothing to do." >&2
  exit 3
fi
common=$(git merge-base "$base" "$upstream")
if ! git merge-base --is-ancestor "$common" "$target"; then
  echo 'Requested batch does not extend the upstream history already incorporated.' >&2
  exit 1
fi
# Don't let an upstream change modify the automation that will review it.
if ! git diff --quiet "$common" "$target" -- .github scripts/upstream_sync; then
  echo 'Upstream changes automation files. Review and merge this batch manually.' >&2
  git diff --name-only "$common" "$target" -- .github scripts/upstream_sync >&2
  exit 1
fi
if ! git -c core.hooksPath=/dev/null merge --no-ff --no-edit --no-commit "$target" >&2; then
  echo 'Upstream merge stopped. Conflicting paths:' >&2
  git diff --name-only --diff-filter=U >&2
  git merge --abort 2>/dev/null || true
  exit 1
fi
git -c core.hooksPath=/dev/null commit -m "Prepare upstream Divinum Officium sync through ${target:0:12}" >&2
printf '%s\n' "$target"
