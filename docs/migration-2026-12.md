# December 2026 overlay migration

| Checkpoint | Evidence |
|---|---|
| Preservation snapshot | `f31df9de63` captures pre-migration snapshot for `b1bafe7`: Ordines 2010–2040 plus sampled Office and Mass. Do not replace that baseline with the migration output. The actual fork parent `a43cbc7646` includes later approved changes. |
| Migration | [#21](https://github.com/horacanonica/divinum-officium-FSSP-NorthAmerica/pull/21) merged as `a3e5fabe5f` Dec 6 at 20:58 PST; imported upstream `b1478da49f`; final head `5f213c602d`. |
| Previous targeted checks | Code and calendar CI at `5f213c602d`: 31 Python checks, 333 Perl tests, regenerated calendar diff and Sacramento Latin EPUB. The prior verification confirmed the two final Mass fixes against the preceding candidate, not a full semantic preservation audit against the old fork. |
| Deployment | [47753040717](https://github.com/horacanonica/divinum-officium-FSSP-NorthAmerica/actions/runs/47753040717) stopped at the flyctl installer (exit 56 per incident notes); successful [47880574126](https://github.com/horacanonica/divinum-officium-FSSP-NorthAmerica/actions/runs/47880574126) was the #23 push at `3384dcf7cf`. Deploy success does not establish liturgical parity. |
| Ongoing sync | [#23](https://github.com/horacanonica/divinum-officium-FSSP-NorthAmerica/pull/23), Dec 7. Cumulative draft reviews only. See [the runbook](upstream-sync.md) and [change log](change-log.md). |

## Reading the evidence

The [12 shard reports](https://github.com/horacanonica/divinum-officium-FSSP-NorthAmerica/actions/runs/47719369125) are from the exact PR head. The workflow warns on snapshot differences and uploads reports; green is not equivalent to unchanged. The [tree comparison](migration-audit/pr21-tree-delta.tsv) lists source changes against the imported upstream, a different comparison from rendered differences against the earlier fork snapshot.

`44396466cc` preserves the USA golden file but normalizes wording, one new informational temporal label, and the order of auxiliary cells. Its Vespers abbreviation regex also replaces substrings rather than parsed tokens. Tests confirm detection of specific changed winners/ranks, reversed Vespers choices and lost commemorations; they do not prove arbitrary display and textual changes remain visible. Check raw cells and actual Office/Mass renders for semantic decisions.

See [decisions](decisions.md), [upstream divergences](upstream-divergences.md), and [the running log](change-log.md). [Archived work notes](../fssp/migration-snapshot/WIP.md) are historical, not instructions to redo the merge.

## Named rendering checks

Pinned comparison of `a43cbc7646` and `a3e5fabe5f` through the Office and Mass CGI entry points:

- Sacramento, June 30, 2027: first-class Cathedral Dedication with its collect at Lauds and Mass. Evening: first Vespers of the Precious Blood. July 4 ordinary Sunday Office/default Mass is not displaced by a dedication. This does not say an optional external solemnity is encoded in the Ordo.
- Sacramento, Dec 8, 2026: Immaculate Conception, first class, with Advent feria at Lauds and Mass. Dec 12: Second Vespers of Guadalupe with Gaudete commemorated. Tested December 5–7 Compline separately; Saturday and Sunday did not collapse into one case.
- Quincy, Dec 2: first-class Dedication with its collect and Advent feria; no St. Bibiana. The universal December 2 result is a separate control.
- Universal 1960, Dec 30, 2022: sixth day in the Christmas octave replaces the old Sunday label and Office/Mass; intended upstream correction. Apr 5, 2027 receives the transferred Annunciation; the preceding Maundy Thursday March 25 is not displaced.
- Ascension Vigil: Cincinnati May 13, 2026 and Guadalajara May 16, 2012 retain the Vigil as a commemoration behind their second-class feasts at Mass, in line with Lauds. A universal 1960 Vigil control still wins.
- Guadalajara, Feb 25, 2026: Lenten Ember Wednesday is principal with local Bl. Sebastian commemorated; the shared Mass source is upstream-identical. The local proper did not disappear. Guadalajara October 12 Zapopan still wins. Additional checks sampled provincial, U.S., Canadian and particular feasts.

## Follow-up priority

1. The snapshot job warns rather than failing on differences. Treat unknowns as a human review queue, not as passing rows. Keep the current verified baseline and improve reporting without broadening the normalizer.
2. Audit shared rubrical guards independently from local files. In particular, commemoration changes can appear in Ordo columns or a rendered service without a winner change; do not classify a whole text by the first visible line.
3. Verify the first real scheduled sync, not the PR-event self-test. No production change or routine automated merge is part of this documentation PR.

## Classification of the 12 original shards

[Counts by calendar](migration-audit/per-calendar.csv). These counts are **records**, not distinct bugs, days, or prayers. All 12 artifact ZIPs were matched to their GitHub SHA-256 digests on the final PR-head run. Each of the 110 calendar names belongs to the expected shard. There were no verifier-error records or structural date mismatches.

| Working class | Records | Scope of proof |
|---|---:|---|
| A – display only | 260,565 | 218,589 complete Ordo rows with only known display changes; 41,976 complete rendered texts equal after exactly the proven header rank-separator change. |
| B – traced to upstream | 4,737 | St. Martin I title; reviewed transfer winner rows and three transferred-Annunciation commemoration rows per calendar; Christmas octave corrections; inherited Vigil Office rows. This count is for the audited Ordo records, not an endorsement of all shared upstream changes. |
| C – intended fork changes | 102 | Sacramento June 30 records and Quincy records where only the St. Bibiana commemoration was dropped after display normalization. |
| D – confirmed regression | 0 | None established by this ledger; **not** a claim that none exist. |
| E – unresolved | 392,106 | 153,412 complete but still unresolved Ordo rows and 238,694 text rows representing 16,788 distinct full hash pairs. |
| **Total** | **657,510** | 376,840 Ordo rows, 238,694 residual text rows, and 41,976 header-format rows. |

Examples: A: Jan 2, 2010 Universal 1960 Ordo preserves the same day and Vespers decision while shortening the label from “Vespera de sequenti.” to “Vesp. de seq.”; Dec 26, 2022 Universal 1960 Latin Lauds changes only the title/rank separator. B: Dec 30, 2022 Universal 1960 changes the Sunday-in-octave output to the sixth day in the Octave; the St. Martin entry gains the pontifical numeral (Nov 12). C: Sacramento June 30 uses the Cathedral Dedication rather than the old calendar's principal entry; Quincy Dec 2 drops the ordinary Bibiana commemoration while retaining the Dedication. D: no confirmed example. E: Dec 26, 2022 Universal 1960 Latin Matins adds a visible commemoration label; Latin Mass shows “et” before “elevátis”; neither isolated excerpt establishes what else changed in its full render.

Next work: regroup E by exact digest pairs, replay both sides for the exported samples, and classify whole observations only where their complete differences can be explained. Treat raw Ordo cell labels and actual rendered content as distinct evidence. Replayed the three existing guard tests (all passed) and two counterexamples: an arbitrary ferial label and reordered commemorations compared equal. Leave the golden fixture unchanged; prefer a specific presentation allowlist over silent normalization of a new or unknown field.
