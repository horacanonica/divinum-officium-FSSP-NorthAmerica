# Repository maintenance

## Merge and EPUB publication

For a fix or calendar change requested by the repository owner, use a focused
pull request and arrange for it to merge automatically **after verification**:
wait for all applicable GitHub Actions checks on the current PR head to pass,
review snapshot differences where applicable, and investigate failures instead
of bypassing checks. Confirm the merge into master. If GitHub's native auto-merge
is unavailable or cannot guarantee these gates, use an authorized monitored
merge of that specific PR with its verified head SHA.

Do not automatically merge unrelated PRs, third-party contributions, or the
periodic upstream sync without separate authorization. Preserve local calendar
layers and their tests.

After merging a change affecting EPUB contents or generation, verify that the
master EPUB downloads workflow rebuilds the affected Latin calendar/year files,
uploads the assets, and refreshes the download catalog. A shared generator or
Office-data change may affect the entire library; follow the successive
fingerprint-based batches through completion, rather than claiming publication
as soon as the PR merges. Report and resolve failures within the requested
scope; do not skip checks or force unrelated rebuilds.
