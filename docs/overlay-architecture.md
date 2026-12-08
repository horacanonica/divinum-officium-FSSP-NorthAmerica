# Particular calendar overlays

Stock Rubrics 1960 comes from upstream. The fork adds FSSP, national, diocesan and parish differences through a registry, local date tables and separate text files. [Add a parish](adding-a-parish-calendar.md) · [Divergences](upstream-divergences.md) · [Change log](change-log.md).

| Path under `web/www` | Role and order |
|---|---|
| `Tabulae/data.txt` then `Tabulae/data.particular.txt` | The fork registry comes last; a duplicate version replaces the earlier entire row. Columns are version, kalendar, transfer, stransfer, base, transferbase. |
| `Tabulae/Kalendaria/<stem>.txt` | A local fixed-date record takes priority over the parent's record for the same date; otherwise follow `base`. This selects calendar data, not the winner of occurrence or concurrence. |
| `Tabulae/{Transfer,Stransfer}/Particular/` | Directorium reads the corresponding stock/diocesan letter or Easter-date files before the scoped particular files, with leap variants. The last matching record for the key wins; a `;;` selector scopes the row. `transferbase` is separate from `base`. |
| `Tabulae/Tempora/Particular.txt` | Appended only while reading Generale; the selected version's transfer selector scopes entries. See Holy Family rows. |
| `horas/horas.particular.versions` | Runtime menu supplement for Office and Mass via `dialogcommon.pl`. Keep shared menus upstream. |
| `{horas,missa}/<Language>/{Sancti,Tempora}/` | Text for the chosen token in the appropriate book and language. The `np` suffix has no inherent fallback; explicit `@` references do. |

Check the registry, not the menu label. The usual U.S. line is stock 1960 → FSSP → FSSP USA → diocese → parish. Canada uses FSSP Canada, not FSSP USA. Guadalajara currently inherits FSSP directly. Before adding another Mexican location, separate the Mexican national layer from Guadalajara's diocesan layer.

A fixed-date record uses `MM-DD=FileRef[~AnotherRef]=Label=ClassNumber=`. The tail is another candidate, not an instruction to commemorate it under all circumstances. In a proper, `@Sancti/12-08` explicitly inherits the matching section from another file; `@:Ant Vespera:…` refers to a section in the same file and can apply substitutions. For an actual example see `12-12np.txt`. Verify the rendered vernacular is a translation of the Latin selected for that calendar, not just a fallback with the same title. See `SetupString.pl` for text fallback.

Use `docker-compose.fssp.yml` for the fork stack. Run isolated engines and restart them after source edits to avoid stale lookup caches. Generated inputs and outputs are documented in the [province runbook](../fssp/README.md).
