#!/usr/bin/env bash
set -euo pipefail
scripts="$(cd "$(dirname "$0")" && pwd)"
planner="$scripts/candidate.sh"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
git init -q -b master
git config user.name Test
git config user.email test@example.invalid
commit() { git add .; git commit -qm "$1"; }
printf 'original\n' > separate.txt
commit root
old=$(git rev-parse HEAD)
git switch -qc upstream
printf 'batch 1\n' > first.txt
commit first
first=$(git rev-parse HEAD)
printf 'batch 2\n' > second.txt
commit second
second=$(git rev-parse HEAD)
git switch -q master
printf 'fork proper\n' > local-calendar.txt
commit local
fork=$(git rev-parse HEAD)
test "$(bash "$planner" "$second" "$first")" = "$first"
test "$(git show -s --format=%P HEAD)" = "$fork $first"
test -f first.txt && test ! -e second.txt
test "$(cat local-calendar.txt)" = 'fork proper'
# Merging in order leaves the earlier batch in history without importing it again.
batch=$(git rev-parse HEAD)
test "$(bash "$planner" "$second")" = "$second"
test "$(git show -s --format=%P HEAD)" = "$batch $second"
test -f second.txt
after=$(git rev-parse HEAD)
bash "$scripts/covered.sh" "$fork" "$first" "$after" "$second"
if bash "$scripts/covered.sh" "$fork" "$second" "$after" "$first"; then exit 1; fi
if bash "$scripts/covered.sh" "$fork" "$first" "$old" "$second"; then exit 1; fi
status=0
bash "$planner" "$second" "$first" || status=$?
test "$status" -eq 3
before=$(git rev-parse HEAD)
if bash "$planner" "$second" --help; then exit 1; fi
if bash "$planner" "$second" "$fork"; then exit 1; fi
test "$before" = "$(git rev-parse HEAD)"
git switch -q upstream
mkdir .github
printf 'workflow revision\n' > .github/config
commit unsafe
unsafe=$(git rev-parse HEAD)
git switch -q master
if bash "$planner" "$unsafe"; then exit 1; fi
test "$before" = "$(git rev-parse HEAD)"
test ! -e .github
git switch -qc upstream-conflict "$second"
printf 'changed upstream\n' > separate.txt
commit upstream-conflict
conflict=$(git rev-parse HEAD)
git switch -q master
printf 'changed locally\n' > separate.txt
commit local-conflict
before=$(git rev-parse HEAD)
if bash "$planner" "$conflict"; then exit 1; fi
test "$before" = "$(git rev-parse HEAD)"
test "$(cat separate.txt)" = 'changed locally'
test -z "$(git status --porcelain)"
echo 'Sequential batches, no-op, invalid target, automation guard and conflict tests pass.'
