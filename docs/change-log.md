# Fork change log and audit handoff

This is the running record for reviewers, human or AI. Start here before changing code or rerunning an old audit. It records observed facts, decisions, tests, and open work; it is not an assertion that all liturgical outputs match.

## How to append an entry

For each task or PR, record: date (UTC), fork base and upstream commit, changed paths, why and who approved the behavior, PR/commit or “not pushed,” exact verification command or Actions run ID and outcome, and remaining work. A previous test result applies only to its stated commit and scope. Keep documentation, rubrical fixes, and upstream imports in separate PRs where practical. Do not change the baseline to make a check pass. Do not merge or deploy until Fr. Franco approves that PR.

## 2026-12-08 · Post-merge audit opened

- **Pinned comparison:** upstream `b1478da49ff7b693e28bcfe42e572c4675dcad0f` → [#21 merge](https://github.com/horacanonica/divinum-officium-FSSP-NorthAmerica/pull/21) `a3e5fabe5fb4bf1b0410d2bf40a77c68c73285a0`. The two merge parents are pre-migration fork `a43cbc76468f08aa667bc3882c36fb056212ae62` and PR head `5f213c602dfedffa7eaa49a8aed6efe16ba2dd40`. The review branch starts from current fork master `45b7b0215d81a403d8a4127c0309bc4116a2706b`, which includes sync setup [#23](https://github.com/horacanonica/divinum-officium-FSSP-NorthAmerica/pull/23).
- **Added** this handoff and the [complete baseline tree ledger](migration-audit/pr21-tree-delta.tsv). Reproduce with `git diff --raw --no-abbrev --no-renames -z b1478da49f a3e5fabe5f`. Counts exclude renaming heuristics: 3,964 fork-only paths; 36 shared paths differ, of which 17 are mode-only and 19 have different blobs. No upstream path is missing at this comparison. A mode-only change is not a text change. “Not listed in brief” means the difference was not specifically named in the review brief; it does not mean the decision was never documented elsewhere.
- **No behavior change:** the audit branch is for documentation and evidence. Neither production master nor deployment was changed by the audit.
- **Do not repeat:** preserve the original baseline and validated report ZIPs from [Actions run 47719369125](https://github.com/horacanonica/divinum-officium-FSSP-NorthAmerica/actions/runs/47719369125). Compare the run SHA, not just the workflow's green badge. The final pre-merge targeted verification deliberately covered the two Mass corrections, not every difference between the migrated and original fork.

### Weekly sync verification

- GitHub workflow [443714150](https://github.com/horacanonica/divinum-officium-FSSP-NorthAmerica/actions/workflows/upstream-sync.yml) is active on default branch master. Schedule: Mondays 17:27 UTC (09:27 PST / 10:27 PDT). #23 was merged at 17:35 UTC Dec 7, after that Monday's slot.
- GitHub listed two successful setup PR-event runs, including [47754161056](https://github.com/horacanonica/divinum-officium-FSSP-NorthAmerica/actions/runs/47754161056), and no live scheduled/dispatch run as of Dec 8. The next intended slot is Dec 14; verify the actual run and draft creation before calling it operational end to end.
- Scheduled or master-dispatched runs fetch upstream, prepare a cumulative draft, run lint/NA calendar/snapshot/parish parity, and can close eligible superseded bot drafts only after the dependent jobs succeed. They do not ready or merge PRs, delete old branches, or deploy. Reuse `docs/upstream-sync.md` for sequencing and a SHA cutoff; a reviewed merge must keep upstream ancestry.

### Documentation changes in this branch

| Paths | Change |
|---|---|
| `docs/change-log.md`, `docs/migration-2026-12.md` | Running handoff and historical release record, date checks, scope of evidence and open reviewer questions. |
| `docs/overlay-architecture.md`, `docs/adding-a-parish-calendar.md` | Load order, scoped transfers, book/language lookup, and a reproducible parish maintenance guide. |
| `docs/decisions.md`, `docs/upstream-divergences.md` | Owner decisions with source pointers separated from source deltas that are pending review. |
| `docs/migration-audit/` | Exact merge-tree inventory and audit counts; retain raw artifacts at the linked Actions run. |
| `README.md`, `CUSTOM_CALENDARS.md`, `docs/how-the-calendar-works.md`, `fssp/README.md`, `fssp/migration-snapshot/WIP.md` | Replace obsolete write-in-stock instructions, correct the archived Compline note, and point to the maintained guides. |

Verification: `git diff --check`, changed relative Markdown link resolution, and inventory cardinality/status checks. The documentation PR does not itself change executable behavior or enable deployment.

## 2026-12-09 · Principal-day census and Ascension Vespers notice

- **Complete principal-day census:** parsed every original Ordo difference from run 47719369125. The [23 exact title/rank groups](migration-audit/principal-day-groups.tsv) account for all 3,911 such rows. The Ordo title is not the full rendered Office or Mass. The 447 Latin CGI replays used fork parent `a43cbc7646`, migration web tree `a3e5fabe5f` (identical to `45b7b0215d` under `web/`), and imported upstream `b1478da49f` where the same universal calendar exists. Current master `b3b63a20c7` differed from `45b7b0215d` only in the EPUB catalog when checked.
- **What explains the groups:** St. Martin I title (2,970), Christmas octave day six (550), [upstream Precious Blood transfer](https://github.com/DivinumOfficium/divinum-officium/commit/71c226ceb134351c9c2baaf4dbb2b6373ce5d534) from July 2 to July 4, 2011 (220), [upstream omission of the transferred feast's Vigil](https://github.com/DivinumOfficium/divinum-officium/commit/bf4a16c4074f0bb6514fafe9bd6466656f640813) on June 23, 2038 (110), approved Sacramento Dedication changes (54), and the locally outranking second-class feasts on the Ascension Vigil (7). The Guadalajara July 4, 2011 row is in the 220: the local second-class title was displaced by the inherited first-class Precious Blood. That does not establish parity of all text on those dates.
- **Confirmed regression, notice only:** on seven dates/calendars in the last group, including Cincinnati / Holy Family Dayton on May 13 in 2015, 2026 and 2037, and Guadalajara on May 16, 2012, the migrated Ordo and First Vespers heading incorrectly advertise commemoration of the preceding saint. The old fork does not advertise it; the migrated prayer body already omits it. RG 108–109 restrict Vespers to privileged commemorations. Keep the legitimate Ascension Vigil commemoration at the earlier Lauds/Mass. Do not recategorize all seven raw Ordo rows as pure display; they also contain an explained change of daytime winner.
- **Separate draft fix:** [PR #25](https://github.com/horacanonica/divinum-officium-FSSP-NorthAmerica/pull/25), `b53664565d`, parent `b3b63a20c7`. Changed only `web/cgi-bin/horas/horascommon.pl` and `t/concurrence_calendar_1960.t`; scope: 1960, First Vespers of Ascension, preceding second-class sanctoral office. `prove -lr t` passed all 349 with the project Perl path and dependencies. The new test failed on the unpatched source (six assertions). CGI comparisons across the seven affected calendar/years changed only the seven expected Ordo notices (2,556 rows checked). Across 48 Latin/English CGI checks, Vespers prayer bodies, Lauds, Mass and Universal 1960 controls were unchanged. Not merged or deployed.
- **Text pass underway:** paired strict SHA-256s yielded 16,788 exact groups for the 238,694 residual text records. At this checkpoint 2,106 unique pairs covering 179,578 records matched both raw report digests using the preserved Sacramento baseline and exact migration rendering. This proves full-text replay, **not** that those differences are all resolved or harmless. Keep the original counts as the historical first-pass worksheet. Next: examine the full line deltas by source, including Vespers and commemorations that can differ even when the principal day is identical.
