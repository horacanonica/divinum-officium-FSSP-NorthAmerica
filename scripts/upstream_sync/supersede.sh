#!/usr/bin/env bash
# Uses the workflow's trusted base checkout; never runs code from a sync draft.
set -euo pipefail
api="repos/$GITHUB_REPOSITORY/pulls"
here=$(cd "$(dirname "$0")" && pwd)
[[ "$NEW_NUMBER" =~ ^[0-9]+$ ]]
[[ "$(git ls-remote origin refs/heads/master | cut -f1)" == "$NEW_BASE" ]] || {
  echo 'Fork master changed while testing; kept older drafts.'
  exit 0
}
git fetch --no-tags origin "$NEW_HEAD"
[[ "$(git show -s --format=%P FETCH_HEAD)" == "$NEW_BASE $NEW_TARGET" ]]
safe_draft() {
  jq -e --arg repo "$GITHUB_REPOSITORY" '
    .draft and .state == "open" and .user.login == "github-actions[bot]" and
    .base.ref == "master" and .head.repo.full_name == $repo and
    (.comments // 0) == 0 and (.review_comments // 0) == 0 and
    (.head.ref | test("^automation/upstream-sync/[0-9a-f]{12}-[0-9a-f]{12}$"))
  ' >/dev/null
}
replacement=$(gh api "$api/$NEW_NUMBER")
if ! safe_draft <<<"$replacement" || [[ "$(jq -r .head.sha <<<"$replacement")" != "$NEW_HEAD" ]]; then
  echo 'Replacement draft changed during testing; kept older drafts.'
  exit 0
fi
list=$(gh api --paginate "$api?state=open&base=master&per_page=100" --jq '.[].number')
while read -r number; do
  [[ "$number" =~ ^[0-9]+$ && "$number" != "$NEW_NUMBER" ]] || continue
  old=$(gh api "$api/$number")
  if ! safe_draft <<<"$old"; then continue; fi
  head=$(jq -r .head.sha <<<"$old")
  branch=$(jq -r .head.ref <<<"$old")
  body=$(jq -r '.body // ""' <<<"$old")
  # Only the originally published commit qualifies. An edited or manually
  # rebased branch must remain open, even if its name looks automated.
  marker=$(grep -E "^<!-- do-upstream-sync:${head}:[0-9a-f]{40}:[0-9a-f]{40}:[0-9a-f]{64} -->$" <<<"$body" || true)
  [[ -n "$marker" && "$marker" != *$'\n'* ]] || continue
  record=${marker#<!-- do-upstream-sync:}
  record=${record% -->}
  IFS=: read -r pinned old_base old_target body_hash <<<"$record"
  [[ "${body##*$'\n'}" == "$marker" ]] || continue
  actual_hash=$(printf '%s' "${body%$'\n'$marker}" | sha256sum | cut -d' ' -f1)
  [[ "$body_hash" == "$actual_hash" ]] || continue
  [[ "$(jq -r .title <<<"$old")" == "Sync Divinum Officium upstream through ${old_target:0:12}" ]] || continue
  [[ "$head" == "$pinned" && "$branch" == "automation/upstream-sync/${old_target:0:12}-${old_base:0:12}" ]] || continue
  if ! bash "$here/covered.sh" "$old_base" "$old_target" "$NEW_BASE" "$NEW_TARGET"; then continue; fi
  # A fresh check narrows races with human activity during the review window.
  fresh=$(gh api "$api/$number")
  safe_draft <<<"$fresh" || continue
  [[ "$(jq -r .head.sha <<<"$fresh")" == "$head" ]] || continue
  [[ "$(jq -r .updated_at <<<"$fresh")" == "$(jq -r .updated_at <<<"$old")" ]] || continue
  gh pr close "$number" --repo "$GITHUB_REPOSITORY" \
    --comment "Superseded by cumulative sync #$NEW_NUMBER after its checks completed. The branch and discussion are retained."
  printf 'Closed superseded draft #%s; replacement is #%s.\n' "$number" "$NEW_NUMBER" >> "$GITHUB_STEP_SUMMARY"
done <<<"$list"
