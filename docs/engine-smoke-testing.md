# DO Fork traffic-readiness test drafts

Reviewed master: `ff534d1ed9dcf8595912f4a8924d9b2980edc702`. Nothing in this folder has been pushed.

## Existing coverage and gaps

- `t/` checks Date, Directorium, Lexicon, color and precedence, scripting, options, particular calendars, and Compline; all **333 assertions across 11 files** passed locally at the pinned revision. `docker/test_web_supervisor.py` also passed its three simulated watchdog tests; these are not a latency or OOM test.
- `regress/` currently contains only the historical formatter in `regress/scripts/fix_database_formatting.py`; the current extensive baseline comparison is `.github/workflows/overlay-snapshot.yml:23–65`, which preserves 12 result shards. Check the reports: line 55–56 marks comparison differences as warnings, not automatic blocking failures.
- `.github/workflows/na-province.yml:27–47` tries curl from inside the production image during readiness and renders, and invokes Perl tests there. `Dockerfile:16–30` doesn't explicitly install curl or Test2::V0. Do not assume either comes transitively: host-side curl to a loopback published port, and explicit host-side test tooling, avoid depending on the runtime image for CI-only utilities. To fix the existing job fully, migrate the curl invocation in both `scripts/na_province/render.py:16–18` and `scripts/na_province/test_na.py`'s `_office` helper too, or install curl and test dependencies in a dedicated test image; just changing the readiness step is insufficient.
- Existing `SitesRender` checks two ordinary years for generated calendars and the focused tests assert parish winners, ranks, transfers and dedications. The new smoke checks complete Ordo date sets and representative browser renders, rather than reasserting all rubrics. It recognizes normal-year 2026 and leap-year 2028 (110 calendars discovered, 80,410 annual date entries total). It samples Matins, Lauds, Vespers, Compline and Mass over leap day, Holy Week, the FSSP transfer window and Sunday concurrence dates. Good Friday skips only the ordinary Mass request. Recognized missing-file/Perl warnings and failed HTTP responses fail CI; silent fallback is not always distinguishable without a specific assertion or application diagnostics. This does not fuzz deployed targets.

## Try on a review branch

Copy `scripts/smoke/` and `.github/workflows/engine-http-smoke.yml` into the candidate checkout. Configure the workflow as a required check only after the first green run. Existing snapshot spot checks remain valuable; schedule the new smoke weekly and run it on engine/data changes rather than short documentation changes.

One-calendar preflight and then bounded load (run k6 on the host):

```sh
docker build -t do-local .
docker run -d --name do-local --cpus=1 --memory=256m \
  -e STARMAN_WORKERS=2 -e ORDO_WARM_ON_START=0 \
  -p 127.0.0.1:18080:8080 do-local
curl --fail --max-time 5 http://127.0.0.1:18080/ >/dev/null
python3 scripts/smoke/check_public_engine.py --version 'Rubrics 1960 - Sacramento'
k6 run scripts/smoke/local-baseline.k6.js
docker inspect --format '{{.State.OOMKilled}} {{.State.Status}}' do-local
docker rm -f do-local
```

Use `docker stats do-local` concurrently to observe CPU, memory and whether requests queue under the same traffic. Repeat on a fresh container with 512 MB and two workers. Compare p95 by endpoint, request errors, achieved requests/second, restarts and peak memory before choosing production sizing. Passing 5 local virtual users is a baseline, not a production capacity guarantee.

**Validation:** Python discovery, four fixture checks, YAML parsing and JS syntax passed. Docker and k6 weren't available in the audit environment, so the HTTP matrix and load measurement are not claimed as run.
