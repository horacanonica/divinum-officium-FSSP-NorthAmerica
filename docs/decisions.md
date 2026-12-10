# Calendar and upstream decisions

| Decision | Evidence and required check |
|---|---|
| Accept upstream's sixth day in the Christmas octave on Dec 30, 2022; no Sunday within the octave. | [Upstream 1040361d](https://github.com/DivinumOfficium/divinum-officium/commit/1040361d); Fr. Franco confirmed against the FSSP 2023 Ordo in the review brief. |
| Accept upstream's Annunciation transfer rule. | Upstream `Transfer/327.txt` and `328.txt`; compare Apr 5, 2027 with Mar 25. Separately check the commemoration result, not merely the new date. |
| Preserve the English C5 fourth responsory verse translating Latin *Justum deduxit*. | Check `Commune/C5.txt` in both languages and `fssp/upstream-c5-responsory4.txt`. This is a translation correction, not a local feast rule. |
| Keep Sacramento Cathedral Dedication on June 30 as a first-class Office; treat the following Sunday's external solemnity separately. | [Sacramento source note](sacramento-cathedral-dedication.md); compare June 30 and July 4, 2027. Default Ordo does not encode the external solemnity. |
| Quincy uses the Common of the Dedication on Dec 2, not the St. Bibiana proper or an ordinary commemoration simply because it is her ordinary date. | `1de11c5d54`, `Kalendaria/Quincy.txt`, `Sancti/12-02q.txt`. Check Office and Mass and keep the Advent commemoration. |
| Saturday after First Vespers of Sunday keeps Saturday Compline. | [#17](https://github.com/horacanonica/divinum-officium-FSSP-NorthAmerica/pull/17) and `t/psalmi_compline.t`; do not generalize to First Vespers of a feast on another day. |
| Keep a local vernacular proper unless the replacement translates the chosen local Latin lessons. | Compare actual rendered language output and referenced sections, not the file names. |
| Accept ordinary upstream corrections through reviewed cumulative drafts; local precedence or transfer changes need Fr. Franco's review. | [#23](https://github.com/horacanonica/divinum-officium-FSSP-NorthAmerica/pull/23) never merges; no blanket cosign for future PRs. |

`5f213c602d` changed the shared Mass Ascension Vigil priority and two English *Qui tecum* conclusions. Decisions on making these upstream fixes or additional overlays are still open. Record new decisions and tests in the [running log](change-log.md).
