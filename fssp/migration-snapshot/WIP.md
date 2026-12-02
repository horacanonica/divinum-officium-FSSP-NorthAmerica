# Overlay migration, stopped 2 December 2026

Work stopped on purpose before the upstream merge. Nothing in this note is a finished comparison.

Branch `migration/upstream-overlay-2026-12`, commit before this note: `657c452909`.
Not merged. Not deployed. No pull request has been opened.

## What is already on the branch

1. `f31df9de63` — pre-migration snapshot of the Office, taken from commit `b1bafe7` before any overlay edit. 110 Rubrics 1960 calendars, ordo for 2010–2040, and sample Office and Mass texts. See `README.md` in this folder.
2. `6584f707ba` — particular calendars moved into overlay files (`Transfer/Particular/`, `Tempora/Particular.txt`, `data.particular.txt`, `horas.particular.versions`, and `…np` feast files). Shared transfer tables were put back to the fork point `d1de8f47`.
3. `f6de77063a` — merge of master at `1de11c5d54` (Quincy dedication uses Common C8 only, and does not include St Bibiana).
4. `146b4989e9` — dedication files must not `@`-include the saint of the day. Regression test is in `scripts/na_province/test_na.py`.
5. `657c452909` — the nine vernacular `…np` files are full copies of that language’s feast. A one-line `@` does not override the Latin of the same file, and that was wrong.

`upstream/master` is still `12159e7156102b5c1aad29c612beab281ea96ec5`. It has not been merged.

`origin/master` has since moved to `504131441d` (“Update EPUB download catalog [skip ci]”). That commit is not in this branch. The merge-base with `origin/master` is `1de11c5d54`. It was not merged here, because this stop is before any new merge.

## What was running when this stop happened

A full live comparison (`verify_live.py` against ports 8080–8087) had been started earlier against Plack processes that were still the servers from before the overlay. Those results are discarded. They included USA 1960 and FSSP USA counts of 105, and small counts for Richmond, Sacramento, and Chesapeake. Do not use those numbers. The servers had cached the old one-line `@` files.

Those servers were stopped. Eight new Plack processes were started, and a short smoke test on port 8080 matched the snapshot:

- USA 1960, 11-13-2026, English Matins and Lauds
- USA 1960, 09-26-2026, Italian Lauds
- USA 1960, 12-12-2026, Latin Matins and French Matins
- FSSP, 2026, full ordo
- Quincy, 12-02-2026, Latin Matins: no Bibiana, and the Common of the Dedication lesson is present. That day is expected to differ from the 1 December snapshot. Compare it with the corrected master, not with the snapshot.

A fresh full `verify_live.py` was then started at 02:13 UTC. It had only begun the 1960 ordo (years 2023 and 2024 were seen). It wrote no `verify-report.txt` and no “checked” lines. It was killed on this stop, along with every Plack process. Exit was 143.

## What remains, in order

Do not push master, do not merge, do not deploy, and do not touch `snapshot/*` branches. The pull request, when the work is actually finished, is a draft to `master` only.

1. Start a local engine again. Docker is not installed here. The repo is symlinked at `/var/www` (that is what `app.psgi` requires). Use `plackup --host 127.0.0.1` on ports 8080–8087. Restart Plack after any edit to Perl or to an Office file. `setupstring` and `%INC` keep the old copies for the life of the process.

2. Re-run the full comparison before merging upstream:

   ```
   python3 -u fssp/migration-snapshot/verify_live.py
   ```

   It reads `manifest.json` (110 calendars). It writes `verify-report.txt` only when every worker has finished. The goal is an empty diff except dedication days changed by the Quincy C8 hotfix. Investigate any other difference and fix it before the upstream merge. Mass for these calendars, except Quincy, still follows the 1960 fallback, because `missa.dialog` must not list the particular calendars. That matches the snapshot. Do not “fix” it during this comparison.

3. Merge `upstream/master` (`12159e7`, or newer if it has moved). Also merge the latest `origin/master` so `50413144` is included, and check that it is only the EPUB catalog. Then put these fork pieces back, because the merge will touch the same files:

   - `Directorium.pm`: keep the loader for `Transfer/Particular/`, `Stransfer/Particular/`, `Tempora/Particular.txt`, and `data.particular.txt`. Keep the `03-07` / `03-07f` match (`\Q$str\E`). Combine that with upstream’s word-boundary change. Do not drop either.
   - `dialogcommon.pl`: append `horas.particular.versions` only when the dialog is the Office, not Mass.
   - Latin `07-19`: do not put back the three `@Commune/C1a` lessons (Vincent de Paul). Upstream does not change that file.
   - English Common C5: take upstream, then restore Responsory 4 to “The Lord led the just through right paths, and showed him the kingdom of God.” Upstream’s “pit” verse does not match the Latin `Justum deduxit`. Upstream’s Moralia lesson in the second place does match the Latin and can stay. The proposed upstream issue is `fssp/upstream-c5-responsory4.txt`. Do not submit it.
   - `.gitignore`: keep both the fork lines and the upstream lines.
   - `Dockerfile`: keep the fork file (Starman, not the upstream image rewrite) unless a combined file is actually built and smoked.
   - `docker-compose.yml`: take upstream. Put the fork’s auth, epubweb, caddy, restart, ports, and network in an override file. `docker-compose.override.yml` is gitignored, so `git add -f` it, or use another filename.
   - `webdia.pl` and `officium_html.pl`: keep the fork’s PWA and “Report a problem” chrome. Take unrelated upstream hunks.
   - Do not put `FSSP` tags back onto transfer lines. Do not point a dedication file at `@Sancti/MM-DD`.

4. Fr. Franco’s decisions for that merge:

   - Accept *Rubricae Generales* n.111a: a transferred first-class Annunciation drops its commemoration (`Transfer/327.txt` and `328.txt`, commit `0a6181fa`).
   - Accept upstream `1040361d`: 1960 is removed from 12-30 in `Transfer/b.txt`. 30 December 2022 stays the sixth day in the octave.
   - Vernacular follows his Latin. Upstream vernacular replaces his text only where it is a translation of his Latin for that feast, not of the 1960 Newcal or USA 2020 text. Otherwise his `…np` copy wins. French Guadalupe stays his. The English Guadalupe chapter has a missing space after “doors.” in upstream (`12-12n`); that one space matches his sentence and may be applied to the `np` file.
   - Latin `09-26n` upstream changes are accents on lessons he did not rewrite, plus his own antiphon and spelling in the `np` file. Leave his `np` Latin as it is unless he asks for the accents. His calendars then stay on his text.

5. After that merge, run `verify_live.py` again. Classify every remaining difference. Accept only n.111a, the 30 December letter-b year, verified 1960 code fixes, vernacular that matches his Latin, and the Quincy dedication change. Anything else that touches his feasts: put his behaviour back and list it.

6. Tests not yet run: `perl -c` was used earlier on the edited Perl; perltidy was not. `scripts/na_province/test_na.py` and `gen.py` call `docker exec` into `divinum-officium-fssp-northamerica-web-1`, and the Docker daemon is not available. The file-only dedication tests passed before this stop. Still to do: the full `test_na.py` suite, a `gen.py` no-diff check, one Latin EPUB build (`python3 scripts/epub_library/cli.py build --slug SLUG --year YEAR --variant la`), and a Docker image build if a daemon can be installed. Update `fssp/golden_usa_chain.json` only for approved days, in a separate commit.

7. Push this branch (no force). Open a draft pull request to `master` with `ManagePullRequest` (`draft` true, `branch_name` `migration/upstream-overlay-2026-12`, `base_branch` `master`, `skip_branch_prefix_check` true, because this branch name was required). Do not merge it.
