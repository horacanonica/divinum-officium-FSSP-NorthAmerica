# Canadian propers — instructions for future AI sessions

STATUS: RESEARCH IN PROGRESS (2026-12-19). The historical Canadian supplement has been located and inspected. **No new entries are activated by this research note.** Confirm the scope of concessions and the current FSSP Ordo before publication.

## Primary historical witness

*Officia propria Canadensis ditionis*, Pars prior and Pars altera, Tours: Mame, 1963 (colophon 2936-1963; dépôt légal, 2e trimestre 1963). [Scan of both parts](https://archive.org/details/OfficiaPropriaCanadensis) ([PDF](https://archive.org/download/OfficiaPropriaCanadensis/Officia%20propria%20Canadensis.pdf)). Visually inspected the specified printed pages; the public scan is image-only and the PDF metadata attributes it to Fr. Brian T. Austin, FSSP. No approval decree is visible in the inspected pages; distinguish territorial, diocesan/titular and conditional entries. Printed page numbers restart in each part.

## Owner's proposed additions and verification

The eight dates match the [CCCB's modern Proper Calendar for the Dioceses of Canada, p. 7](https://www.cccb.ca/wp-content/uploads/2025/03/Ordo-Pastoral-Notes-Revised-Mar-2025.pdf#page=7). Its Memorial/Feast ranks cannot simply be converted to III/II class in the 1960 rubrics.

| Date | Proposed title/rank | Findings and next action |
|---|---|---|
| Jan 7 | André Bessette, Confessor, III | Beatified 1982, canonized 2010. Not in historical supplement. Hold pending authorization and permitted date/observance. |
| Jan 12 | Marguerite Bourgeoys, Virgin, III | Pars prior pp. 15–18 (PDF spreads 8–10), as a Blessed (beatified 1950; canonized 1982). III class where conceded; I class in her institute. Proper Lessons IV–VI, contracted for III class, collect and canticle antiphons are printed; remaining parts from Common of Virgins. Confirm Canadian FSSP scope and permitted update to saint title. |
| Apr 17 | Kateri Tekakwitha, Virgin, III | Beatified 1980, canonized 2012; not in historical supplement. Hold. |
| Apr 30 | Marie de l'Incarnation, Virgin, III | Beatified 1980, canonized 2014; not in supplement. April 30 also conflicts with St Catherine of Siena, protected under Cum sanctissima. Hold. |
| May 6 | François de Laval, Bishop/Confessor, III | Beatified 1980, canonized 2014; not in supplement. Hold. |
| Sep 26 | Jean de Brébeuf, Isaac Jogues and Companions, Martyrs, II | Pars altera pp. 39–44 (PDF spreads 52–55); explicitly II and Brébeuf first; FSSP 2026 Ordo also confirms rank/date. Common of Several Martyrs except specified proper text. Lessons IV–IX and responsories, collect (John before Isaac), commemoration of Ss Cyprian and Justina at Lauds. Existing Sancti/09-26np supplies substantially the same original Matins texts already in the repository, but must not import its USA rank/order or shortened III-class legend; compare every section against scan and fix the seventeenth-century typo and other differences in Canadian source. Introduce distinct Canadian file, not inherited USA calendar. |
| Oct 16 | Marguerite d'Youville, III | Pars altera pp. 56–58 (PDF spreads 61–62), as a Blessed (beatified 1959, canonized 1990). **Widow**, not virgin. III class where conceded, II in her institute. Proper Lesson III, collect and canticle antiphons, plus printed commemoration of St Hedwig. Confirm scope and approved title, and collision with Calgary's II-class St Gerard. |
| Dec 12 | Our Lady of Guadalupe, II | Pars prior p. 5 onward (PDF spread 3 onward), III class where conceded. Already III in CAN1960 and FSSP 2026 Ordo. The [1999 decree described by CCCB](https://www.cccb.ca/wp-content/uploads/2017/11/161-Re-visioning-Confirmation-within-the-Christian-Initiation-of-Children.pdf#page=60), Prot. 803/99/L, raises the modern optional memorial to Feast; it does not by itself establish II class in the older calendar. Keep III unless a specifically applicable old-use source establishes II. |

### Post-1960 saints

The [CDF decree Cum sanctissima (22 February 2020)](https://www.vatican.va/roman_curia/congregations/cfaith/documents/rc_con_cfaith_doc_20200222_decreto-cum-sanctissima_la.html), nos. 1–5, provides conditional, optional celebration of newer saints, with rubrical restrictions, approved text selection, and the prescribed date. It does not automatically populate CAN1960 with modern national memorials. No. 7 assigns the house superior decisions about conventual Mass and common/choral Office; no. 8 and annex protect specified feasts, including Apr 30 Catherine of Siena. Check the actual applicable date, old-use permissions, and FSSP Ordo before activating any new saint; do not compose unofficial hagiographic lessons as if approved Latin propers.

Additional references: [Holy See beatifications under John Paul II](https://www.vatican.va/news_services/liturgy/saints/ns_lit_doc_list_blesseds-jp-ii_en.html); [canonizations under John Paul II](https://www.vatican.va/news_services/liturgy/saints/index_saints_en.html); [traditional Canadian calendar and source index (research cross-check, not authority for FSSP)](https://ordo.fsspx.org/la/browse/propers/canada).

The supplement also includes additional feasts and local diocesan entries not on the owner's list (e.g. St Francis Xavier, secondary patron of Canada, II class Dec 3). Inventory these separately rather than silently adding them. Confirm actual concession/Ordo, verify Latin and any translation against the printed witness and applicable redistribution rights, then test independent CAN1960 inheritance, calendar conflicts, Matins lessons/collects, snapshots, and affected Canadian EPUBs. Preserve USA and Mexico calendars.

## Which apostolates are Canadian
Every site in fssp/na_province.yaml with `country: CA`. As of the 2026 Ordo:
- Diocese of Calgary, AB — St. Anthony Church (+ FSSP Calgary House)
- Archdiocese of Edmonton, AB — Vital Grandin Chaplaincy: Assumption Catholic Church; St. Edmund's Parish
- Archdiocese of Vancouver, BC — Holy Family Parish
- Archdiocese of Québec, QC — Église Saint-Zéphirin-de-Stadacona
- Archdiocese of Montréal, QC — Église St-Irénée
- Archdiocese of Ottawa, ON — St. Clement Parish (at St. Anne Church)
- Diocese of St. Catharines, ON — St. Aloysius Parish, Thorold
- Diocese of Saskatoon, SK — Sacred Heart of Jesus Latin Mass Community, St. Joseph's Church
If a new Canadian apostolate is added, it MUST use the CAN1960 chain, never USA1960.

## Repo specifics (how the chain is actually built here)
- Canadian chain: `Rubrics 1960 - 1960` → `Rubrics 1960 - FSSP` → `Rubrics 1960 - FSSP Canada` (kalendar `CAN1960`) → diocese → site.
  The USA chain is `… → FSSP → FSSP USA` (kalendar `USA1960`) → diocese → site. FSSP is delta-only, so it stacks on either.
- The legacy `Rubrics 1960 - Niagara` calendar was re-based onto `FSSP Canada`.
- Version names must also be listed in `web/www/horas/horas.dialog` `[versions]`.

## Hard rule
Canadian calendars never inherit from USA1960. The test suite (scripts/na_province/test_na.py) enforces this — do not weaken that test. The only North-American item currently activated in CAN1960 is Dec 12 Our Lady of Guadalupe (III class), independently of USA1960.

## How to incorporate the Canadian propers when verified
1. Read the supplied source (scan/PDF/text). Extract every calendar entry: date, Latin title, 1960 rank, and full Office texts (or Commune references).
2. Put them ONLY in the CAN1960 layer, using the same Sancti file conventions as USA1960 (separate files/namespace — never edit USA files to serve Canada).
3. Known items to expect/verify (from the FSSP 2026 Ordo):
   - Sep 26 Canadian Martyrs — II class, St. Jean de Brébeuf named first (vs USA: III class, Isaac Jogues first).
   - Dec 12 Our Lady of Guadalupe — listed "ubi conceditur" in Officia Propria Canadensis; already in CAN1960 as III class, consistent with the historical witness; do not infer old-use ranks from the modern CDW decree.
   - Expect also: St. Joseph principal patron of Canada (Mar 19, already I class), St. Anne (Jul 26, patroness of Québec), and Canadian saints/blesseds of the 1962 supplement. Implement only what the source actually contains.
4. Where a Canadian entry and a diocesan or site entry collide, the site/diocese layers sit above CAN1960 and win per 1960 precedence — re-run the 2026/2027 render and check transfers.
5. Re-run: the "no USA inheritance" test, full-year renders for every Canadian site, and compare 2026 against the FSSP Ordo calendar pages (any line tagged CAN or CAN & USA).
6. Update the pending header in CAN1960 and this file's STATUS line to distinguish activated entries from those still awaiting verification.
