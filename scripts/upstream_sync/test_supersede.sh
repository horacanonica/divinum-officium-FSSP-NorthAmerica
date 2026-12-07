#!/usr/bin/env bash
set -euo pipefail
script=$(realpath scripts/upstream_sync/supersede.sh)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
git init -qb master
git config user.name test
git config user.email test@example.invalid
echo fork > f; git add f; git commit -qm fork
export NEW_BASE=$(git rev-parse HEAD)
git switch -qc upstream
echo first > a; git add a; git commit -qm first
old_target=$(git rev-parse HEAD)
echo second > b; git add b; git commit -qm second
export NEW_TARGET=$(git rev-parse HEAD)
git switch -qc older "$NEW_BASE"
git merge -q --no-ff -m 'first draft' "$old_target"
oldhead=$(git rev-parse HEAD)
git switch -qc latest "$NEW_BASE"
git merge -q --no-ff -m 'latest draft' "$NEW_TARGET"
export NEW_HEAD=$(git rev-parse HEAD) NEW_NUMBER=200 GITHUB_REPOSITORY=example/test
git remote add origin .
export MOCKDIR="$tmp/testdir"
mkdir "$MOCKDIR"
export GITHUB_STEP_SUMMARY="$MOCKDIR/summary"
data='Original bot body unchanged'
digest=$(printf '%s' "$data" | sha256sum | cut -d' ' -f1)
write_pr() {
  local n=$1 head=$2 target=$3 marker=$4 name=$5 comments=$6
  jq -n --argjson number "$n" --arg head "$head" --arg branch "automation/upstream-sync/${target:0:12}-${NEW_BASE:0:12}" \
    --arg body "$marker" --arg title "$name" --argjson comments "$comments" \
    '{number:$number,draft:true,state:"open",user:{login:"github-actions[bot]"},base:{ref:"master"},head:{sha:$head,ref:$branch,repo:{full_name:"example/test"}},body:$body,title:$title,updated_at:"same",comments:$comments,review_comments:0}' > "$MOCKDIR/$n.json"
}
marker="$data"$'\n'"<!-- do-upstream-sync:$oldhead:$NEW_BASE:$old_target:$digest -->"
title="Sync Divinum Officium upstream through ${old_target:0:12}"
write_pr 200 "$NEW_HEAD" "$NEW_TARGET" irrelevant 'latest title' 0
write_pr 100 "$oldhead" "$old_target" "$marker" "$title" 0
write_pr 101 "$oldhead" "$old_target" "edited $marker" "$title" 0
write_pr 102 "$oldhead" "$old_target" "$marker" "$title" 1
write_pr 103 "$oldhead" "$old_target" "$marker" "changed title" 0
write_pr 104 "$NEW_HEAD" "$old_target" "$marker" "$title" 0
cat > "$MOCKDIR/gh" <<'MOCK'
#!/bin/bash
if [[ "$1" == api && "$2" == --paginate ]]; then printf '%s\n' 100 101 102 103 104 200
elif [[ "$1" == api ]]; then cat "$MOCKDIR/${2##*/}.json"
elif [[ "$1 $2" == 'pr close' ]]; then echo "$3" >> "$MOCKDIR/closed"
else exit 1; fi
MOCK
chmod +x "$MOCKDIR/gh"
PATH="$MOCKDIR:$PATH" bash "$script"
test "$(cat "$MOCKDIR/closed")" = 100
echo 'Only untouched, covered draft was closed; body, title, discussion and code changes were left alone.'
