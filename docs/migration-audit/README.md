# Audit data

- [PR #21 tree delta](pr21-tree-delta.tsv): raw Git tree comparison, no rename inference, between the exact imported upstream and fork merge; includes all fork-added paths. The status notes distinguish items named in the review brief from historic evidence and leave unresolved documentation as unresolved. See the [narrative divergence register](../upstream-divergences.md).
- [Per-calendar counts](per-calendar.csv): exact 110 versions in the order of the pinned snapshot manifest. Add the common prefix `Rubrics 1960 - ` to recover the version key. The `total` is the sum of A–E; D=0 means none confirmed, not no regressions.

Raw inputs: [12 original shard artifacts, run 47719369125](https://github.com/horacanonica/divinum-officium-FSSP-NorthAmerica/actions/runs/47719369125) on `5f213c602dfedffa7eaa49a8aed6efe16ba2dd40`. Match each ZIP to the published SHA-256 and manifest assignments (shard `i` contains `versions[i::12]`). Parse unique calendar/year/date Ordo keys and calendar/date/hour/language text keys. Count the complete before/after Ordo records, complete text header-separator-only markers, and remaining text excerpts distinctly. No errors or missing date sequences were observed. GitHub retention may expire; do not silently substitute earlier artifacts.

## Working classification

- **A, format:** `TEXT-RANK-SEPARATOR` proves equality of the entire normalized text in the verifier. For Ordo records only: require the same winner, rank, date and weekday; accept unchanged color or the known purple→deeppink CSS difference for Advent III/Lent IV; permit the renderer's exact Vespers abbreviation and known heading, whitespace and column swaps only where the original cell information remains intact. This does not compare services on those dates.
- **B, upstream:** use exact St. Martin I title and independently traced transfer, Christmas octave and Vigil Office signatures. Earlier source verification and named controls are in the [release record](../migration-2026-12.md).
- **C, intended fork:** exact Sacramento June 30 schedule and Quincy (both registered aliases) records where the Bibiana commemoration is the verified difference after display normalization.
- **D, regression:** require a demonstrated unapproved or lost local behavior with the same calendar version, entry point, date and controls.
- **E, unresolved:** everything else, including every residual `TEXT` first-change excerpt. Full SHA-256 for each side permits grouping and replay; an excerpt never proves no further change. Don't add overlapping counts across classes, or interpret these records as unique defects.

Record a regression with exact commit, calendar, date, language, office, expected source, before/after and verification command. Preserve the unchanged historical baseline. See [the running log](../change-log.md).

[Shared-path history](pr21-shared-path-history.tsv) adds the last non-merge fork commit that touched each of the 36 shared paths in the pinned comparison. A last touch is a provenance clue, not proof that commit created every surviving hunk; the exact blob IDs are in the tree delta. The Annunciation transfer classification covers just the three known signatures (Apr 4, 2016 and Apr 5, 2027/2032) across all 110 calendars; it does not classify every commemorative change on a first-class day.
