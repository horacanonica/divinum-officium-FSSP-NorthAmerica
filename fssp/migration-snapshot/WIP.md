# Overlay migration: archived work notes

> **Completion note:** PR #21 merged as `a3e5fabe5f`. These notes predate the merge and are preserved for evidence, not as current instructions. See [the migration record](../../docs/migration-2026-12.md) and [change log](../../docs/change-log.md).

Branch `migration/upstream-overlay-2026-12`.

## What is on the branch

1. `f31df9de63` — pre-migration snapshot (commit `b1bafe7`, 1 December). 110 Rubrics 1960 calendars, ordo 2010–2040, sample Office and Mass. See `README.md`.
2. `6584f707ba` — particular calendars moved into overlay files.
3. `f6de77063a` — Quincy dedication hotfix from master (`1de11c5d54`): Common of the Dedication only, no St Bibiana.
4. `146b4989e9` — a dedication file must not `@`-include the saint of the day.
5. `657c452909` — vernacular `…np` files are full copies, not a one-line `@`.
6. `497d68bf8a` — merge of upstream `5b86b6c8df` (newer than `12159e7`; adds the French C9 antiphon wording in `web/www/horas/Francais/Commune/C9.txt`).
7. `aa4fbf992a` — merge of `origin/master` `66c0fd62`, which includes `50413144` (EPUB catalog) and `4a4a673b51` (no ordinary saint commemoration on a first-class dedication; St Vincent Ferrer is not commemorated at Lauds of the Annunciation on 5 April 2027).

Shared `data.txt`, `horas.dialog`, and the shared Transfer / Stransfer / Generale tables match upstream. There is no `FSSP` tag and no `NAP-` line in those shared tables. Fork rows are in `data.particular.txt`. NAP and Sacramento lines are in `Transfer/Particular/` and `Tempora/Particular.txt`.

## What the two merges kept

- `Directorium.pm` still loads `data.particular.txt`, `Tempora/Particular.txt`, and `Transfer/Particular` / `Stransfer/Particular`. The `03-07` / `03-07f` test is still `\Q$str\E`. Upstream’s word-boundary test is also there: `$ver =~ /\b$_data{$version}{lc($type)}\b/`. Every real tag in the particular tables was checked against every particular calendar’s transfer regex. Each tag matched the calendar that owns it, and no other. A grouped `(?:…)` is not required for the tags that exist.
- `dialogcommon.pl` appends `horas.particular.versions` only for the Office, not for Mass.
- Latin `07-19` still has no `@Commune/C1a` lessons.
- English Common C5 keeps “The Lord led the just through right paths, and showed him the kingdom of God.” Upstream’s Moralia lesson in the second place is present. It matches the Latin. The draft note for upstream is `fssp/upstream-c5-responsory4.txt`. Do not submit it.
- `Dockerfile` is the fork file (Starman and the pinned Plack), not upstream’s `cpanfile` image.
- `docker-compose.yml` is upstream’s file. The FSSP stack (auth, epubweb, caddy, ports 2015/2016) is `docker-compose.fssp.yml`. Run `docker compose -f docker-compose.fssp.yml up --build`.
- `.gitignore` keeps the fork lines and upstream’s local-script lines.
- `webdia.pl` and `officium_html.pl` still have the fork’s manifest, Offline link, and “Report a problem” link.
- **Superseded by PR #17:** Saturday after First Vespers of Sunday uses Saturday psalmody. See `t/psalmi_compline.t`.
- Dedication kalendar lines and the Sacramento / NAP dedication transfer lines have no `~` saint tail. Non-dedication tails (Montreal, Scranton, St Didacus `11-13np`) stay.
- `missa.dialog` lists the particular calendars, as `4a4a673b51` does, so Mass no longer falls back to the universal day. `gen.py` writes that list, and it writes `data.particular.txt` / `Tempora/Particular.txt` / `horas.particular.versions`. It does not write into `horas.dialog` or `Tempora/Generale.txt`.
- English `12-12np` has the one missing space after “doors.” The sentence is otherwise his.
- His Latin `09-26np` was not given upstream’s accents. French Guadalupe stays his copy.

## Comparison that was stopped

A full `verify_live.py` was running against fresh Plack servers on the tree **before** these two merges (commit `9799324ad1`). It was killed at 05:46 UTC on 2 December. It is not a finished result, and it does not describe the merged tree. Do not resume that process. Start a new one.

47 of 110 calendars had been printed. 46 were `diffs 0`:

1960, USA 1960, FSSP, FSSP USA, Sacramento, Guadalajara, Chesapeake, Richmond, Nashua, Arlington, OLG Seminary, Maple Hill, Scranton, Baltimore, Niagara, FSSP Canada, and these dioceses: Denver, Little Rock, Phoenix, Los Angeles, Colorado Springs, Fresno, Orlando, San Diego, Fort Wayne-South Bend, Miami, Venice, Springfield in Illinois, Boise, Atlanta, Paterson, Baltimore, Joliet, Indianapolis, Kansas City in Kansas, Lincoln, Manchester, Saint Paul and Minneapolis, Providence, Oklahoma City, Omaha, Youngstown, Harrisburg, Scranton, Tulsa, Cincinnati.

Quincy was `diffs 281`, and that count is explained:

- Ordo, 26 of the 31 years, 12-02 only. The winner is still the Quincy dedication, I class. The Tempora cell no longer adds St Bibiana. The Advent feria commemoration remains. 2026 text: base `Commemoratio: Feria IV infra Hebd I Adventus & S. Bibianæ Virginis et Martyris`; now `Commemoratio: Feria IV infra Hebd I Adventus`.
- Latin texts that differ: Mass on 22 and 23 February, 7 March, 30 August, 26 September, and 12 December 2026; Mass on 30 August 2027; Matins, Lauds, Vespers, and Mass on 2 December 2026 and 2027. The same 15 pairs differ in all 17 languages. 26 ordo lines + 15 × 17 = 281.
- 2 December Matins has no Bibiana and has the Common of the Dedication lesson (`templi`). That is the approved hotfix. Compare dedication days with corrected master, not with the 1 December snapshot.
- The other Quincy Mass differences are because `missa.dialog` already listed Quincy, so Mass follows the Quincy calendar. The snapshot Mass was the 1960 fallback. That is the hotfix, not an overlay mistake.

St Rose of Lima Parish, Quincy, and the remaining parish calendars had not been reached.

## What remains, in order

Resume Tuesday 8 December 2026, after 10:00 AM Pacific. Do not push `master`, do not merge, do not deploy, and do not touch `snapshot/*` branches. The pull request, when the work is actually finished, is a draft to `master` only.

1. Start the engine again. Docker is not installed. The repo is symlinked at `/var/www`. Use `plackup --host 127.0.0.1` on ports 8080–8087. Restart Plack after any edit. `setupstring` and `%INC` keep the old copies for the life of the process. The servers that were running for the comparison above have been stopped.

2. Run the full comparison on **this merged tree**:

   ```
   python3 -u fssp/migration-snapshot/verify_live.py
   ```

   It reads `manifest.json` (110 calendars) and writes `verify-report.txt` only when every worker has finished. Classify every difference. Accept only these:

   - *Rubricae Generales* n.111a. Upstream `Transfer/327.txt` and `328.txt`: a transferred first-class Annunciation drops its commemoration. Easter is 27 March in 2016 and 28 March in 2027 and 2032. Master’s `horascommon.pl` (`ordinary_sanctoral_on_first_class`) also drops St Vincent Ferrer from Lauds of the Annunciation on 5 April 2027. The golden file already has that commemoration removed for the four USA-chain calendars.
   - 30 December in letter-b years stays the sixth day in the octave. Upstream `Transfer/b.txt` no longer lists 1960 (nor M1963 or Newcal) on `12-30=Tempora/Nat1-0`. Letter-b years in 2010–2040: 2011, 2022, 2028, 2033, 2039. 2022-12-30 is in the text sample.
   - The Quincy / dedication hotfix: C8 office, no Bibiana, no ordinary saint tail. Advent remains, because it is a privileged commemoration.
   - Mass follows the particular calendar, because `missa.dialog` now lists those versions (`4a4a673b51`). The snapshot Mass, except where Quincy was already listed, was the 1960 fallback. This will move many sample Masses. Classify them as this master change when the only cause is the kalendar. If a Mass or hour changes for another reason, put his behaviour back and list it.
   - The one English Guadalupe space in `12-12np`.
   - French C9 antiphon wording from upstream `f5fdc36da0`, only if a sample day actually changes and the French is the same Latin antiphon. His `…np` vernacular stays unless it translates his Latin.
   - Verified 1960 engine fixes that do not change his feasts.

   Anything else that touches his feasts or particular calendars: restore his behaviour and list it. Do not update `fssp/golden_usa_chain.json` except for an approved day, and do that in its own commit.

3. Tests not run on the merged tree:

   - `perl -c` was clean on `Directorium.pm`, `dialogcommon.pl`, and `horascommon.pl` in the merge worktree. `py_compile` was clean on `gen.py` and `test_na.py`. perltidy was not run (CI uses Perl 5.28 and `Perl::Tidy` on every tracked `.pl` and `.pm`).
   - `scripts/na_province/test_na.py` and `gen.py` call `docker exec` into `divinum-officium-fssp-northamerica-web-1` (`DO_ENGINE_CONTAINER`). There is no Docker daemon. A local stand-in can copy `dump.pl` and run `perl`, and can turn `docker exec … curl http://localhost:8080` into a local curl, with Plack already up. Then `python3 -I scripts/na_province/gen.py` must leave `git diff` empty on the second run, and `python3 -I scripts/na_province/test_na.py` must pass. The new tests `DedicationSources` and `DedicationRenders` came from master and call the engine.
   - One Latin EPUB: `python3 scripts/epub_library/cli.py build --slug sacramento --year 2026 --variant la --output /tmp/epub`. It runs `standalone/tools/epubgen2/epubgen2.sh`.
   - Docker image build only if a daemon can be installed. The image must use the fork `Dockerfile`. If it cannot be built, say so.

4. Push this branch (no force). Open a **draft** pull request to `master` with `ManagePullRequest` (`draft` true, `branch_name` `migration/upstream-overlay-2026-12`, `base_branch` `master`, `skip_branch_prefix_check` true). Do not merge it.

## 6 December follow-up

The migration now includes master through `a43cbc7646` (fixed June 30
Sacramento dedication, Saturday Compline, RG 105 concurrence, Fly supervisor)
and upstream through `b1478da49f`. All shared Tabulae calendar/transfer files
and Office/Mass dialogs match that upstream tree. Local calendars are registered
from `data.particular.txt`; both book menus use the same optional versions
supplement, including the 15 legacy calendars. NC.txt and Latin 09-09n.txt are
back to upstream; the local USA calendar already uses 09-09u. The original
custom NC rows are preserved in Git history and superseded by the FSSP/USA/
Sacramento chain. Sacramento's fixed dedication supersedes the seven old
Sunday transfer lines, which have been removed from the particular tables.
Guadalajara's calendar and inheritance are unchanged from current master.

Only two deliberate universal liturgical-text patches remain in existing
upstream web/www files: the Confessor responsory (English C5) and St Vincent
de Paul's third nocturn (Latin 07-19). These are general corrections, not
local feast ranks; retain and propose upstream separately if appropriate.
The complete pre-migration snapshot is still present; no master deployment.

Local isolated concurrence, Compline, version-menu, supervisor, and overlay
source tests passed. A full engine run is still required; this environment
lacks Docker and Perl CGI/date dependencies. The 1 December snapshot predates
the approved June 30, RG 105, Compline and dedication changes and Mass menu
registration: classify these, upstream text changes, and any unexpected
differences separately. Do not merge into production until reviewed.

### CI follow-up, 6 December

Run 47697285396 passed EPUB smoke and regeneration; calendar tests failed
(missing dedication helpers from the merge, new Ordo brevis display format,
and old golden mismatch), and the Perl suite identified an Epi1-0 transfer
exception lost in exact-name matching. Run 47697285455 found formatting in
two files. Run 47697285404 was still comparing the 110 snapshots. Restored
the dedication helpers, restricted the fork dedication test to its own
flat Sancti namespace, separated the new inline commemorations from rank
without deleting them from comparison, and restored the exact Epi1-0
exception. Added verification evidence from the first differing text
location and its hashes, plus captured text integrity/duplicate-key checks.
The original snapshot and USA golden are unchanged. The upstream Ordo brevis
display now rearranges, abbreviates and adds detail; old goldens must not be
rewritten or passed over without establishing semantic equivalence. Full
comparisons and all suites are still mandatory. Do not merge until verified.
