# Upstream divergences at the December 2026 migration

Compare imported upstream `b1478da49f` directly to merge `a3e5fabe5f`, not to today's upstream. See the [full inventory of all 4,000 paths](migration-audit/pr21-tree-delta.tsv), including file modes and exact blob IDs. See also the [36 shared-path history entries](migration-audit/pr21-shared-path-history.tsv). There are 19 content differences among shared paths, 17 more whose only difference is the executable bit, and 3,964 fork-only paths. The brief's list is not exhaustive. “Not listed in brief” is not the same as “no documented provenance.”

| Area | How it differs and why |
|---|---|
| Overlay engine | `Directorium.pm` reads particular registries/transfers/Tempora and keeps similarly named transfer tokens separate; `dialogcommon.pl` supplies fork menu entries. #21. |
| Local data and propers | Fork-only records and references, with generator/manifests and baseline snapshots. `Stransfer/Particular` is supported; it need not contain tracked files. #21 and earlier location work. |
| Shared precedence and commemorations | `horascommon.pl` and `orationes.pl` also diverge. `10599afe4e` addresses equal first-class Sunday concurrence; `4a4a673b51` addresses ordinary commemorations on first-class days. These are not just interface changes. Follow dated examples before approving any attempt to narrow or upstream them. |
| Compline | `psalmi.pl` differs in cosmetic/declaration lines and mode; do not interpret blob inequality as proof of different Saturday behavior. Verify with [#17](https://github.com/horacanonica/divinum-officium-FSSP-NorthAmerica/pull/17) and calendar controls. |
| Shared texts | English C5 is an owner-approved translation correction. Latin 07-19 removes three inherited lesson references (earlier source commit `b18647ee9d`); exact owner decision date not established. `5f213c602d` changes the shared Latin Mass Ascension Vigil priority and the English *Qui tecum* conclusions. |
| Build, interface and EPUB tooling | Fork Dockerfile, startup/PWA, public download tooling, UI, docs and workflow changes. See exact paths in the ledger; the fork stack is `docker-compose.fssp.yml`. Executable bits are not content edits, but can affect deploys. |

For approval and rationale details, see [Decisions](decisions.md) and the [change log](change-log.md).
