# Migration snapshot (1 December 2026)

Baseline of the Office before particular calendars were moved into overlay files.
Captured from the running engine (`kalendar.pl`, `officium.pl`, `missa.pl`) at commit `b1bafe7`.

- `ordo/<calendar>/<year>.jsonl` is the full year, 2010 through 2040, for every Rubrics 1960 calendar. Each line is the winner, rank, colour, the Tempora column, the Sanctorum column, and the Vespers note.
- `text/<calendar>.jsonl.gz` is Matins, Lauds, Vespers, Compline, and Mass, in Latin and every vernacular listed in `horas.dialog` except chant notation. Days are the sample set (feria, Sunday, Sunday after Epiphany, 22 and 23 February, 7 and 19 and 25 March, 26 September, 25 October, 12 December, the 2022 Christmas octave, the 2024 Annunciation transfer, the Sacramento dedication window) plus each particular calendar's own feast dates in 2026 and 2027.
- `manifest.json` lists the calendars, years, and languages.
- `compare.py BASELINE FRESH` prints every ordo day or office text that differs.

`capture.py` reads a local engine on ports 8080-8087 and can be resumed.
