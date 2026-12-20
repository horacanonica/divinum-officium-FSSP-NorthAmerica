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


## EPUB download site — protected master (owner change, 2026-12-20)

The owner set repository **Settings → Pages → Build and deployment → Source**
to **GitHub Actions** on 2026-12-20 (verified in GitHub settings). Keep it that
way. Do not switch to "Deploy from a branch", add a branch-protection bypass,
or restore the old bot commit/push of `docs/catalog.json` to `master`.
The master rule correctly rejected that push with GH013, even though EPUB
release uploads succeeded.

`.github/workflows/epub-downloads.yml` is the publication workflow. Its
authoritative rolling build state is `catalog.json` on release
`epub-library-la`; the tracked `docs/catalog.json` is a historical copy, not
the planning baseline. Each master push/nightly run reads the release catalog,
merges only verified build fragments, verifies asset names and sizes, uploads
the release catalog, and deploys the generated `docs/` artifact directly to
the `github-pages` environment. The workflow must verify that the live site's
catalog hash matches the published release catalog. A failed deploy or
mismatch is not a successful publication. A zero-build push or nightly run
must still deploy after a successful catalog refresh; never remove the
explicit deploy guard or its zero-build regression check. Preserve the 48-job
batch cap and per-calendar/year fingerprints. Never stamp a file current merely because it
exists. See `docs/ai/GROK_HANDOFF.md` for operational context.
