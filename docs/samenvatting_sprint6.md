# Samenvatting sprint 6: BGT-meldingen dashboard IJsselstein

Bronmateriaal voor het toetsrapport, het advies en de handleiding. Alles hieronder komt uit de code, de data, `docs/README_technisch.md` (de vroegere `README.md`), `CHANGELOG.md`, `drempels.json`, `data/beoordelingen_2026-12-07.csv` en `docs/proef_hr_cir.md` (branch `feature/hr-cir-proef`) (stand: 07-12-2026; bijgewerkt voor ronde 7, definitieve beoordeling en HR-proef; bijgewerkt 10-12-2026 voor ronde 8 en 9: proeven AHN6 en NDVI, infraroodcheck, steekproef gemeente `data/beoordelingen_steekproef_2026-12-10.csv`). Wat in geen van die bronnen staat, is als **onbekend** aangegeven.

Begrippen:
- **Signaal** = alles wat de controles vinden. Staat in de meldingsbestanden en heeft een vast ID (M-, G-, V-, W-, X-, Y-).
- **Melding** = een signaal met `telt_als_melding` = ja.

---

## 1. Overzicht per ronde

| Ronde | Datum | Wat is aangepast | Waarom | Meldingen (signalen) vóór → na |
| --- | --- | --- | --- | --- |
| – | 12-11-2026 | Eerste versie (commit `9220acd`) | – | 353 (353): elk signaal telde als melding |
| 1 | 26-11-2026 | Alle drempels in `drempels.json`; twee zeven ("signaal" en "melding", strenger: KLEIN_M2 5 → 2, LAAG_AANDEEL 0,20 → 0,10, MIN_PIXELS 16 → 64); score per BGT-vlak (regel B); groen afgenomen laag → midden; dashboard-vinkje voor signalen; `bouw_dashboard.py` | Feedback gemeente: het dashboard gaf te snel een melding | 353 (353) → **24 (353)** |
| 2 | 30-11-2026 | OpenCV-groenherkenning (HSV, uit DMG 1/2) per BGT-vlak als extra informatie in de CSV's; schaduwfilter; daarna kaartlaag "Groen volgens OpenCV (beta)" in het dashboard (`maak_opencv_laag.py`) | Groenherkenning uit DMG 1/2 koppelen aan het dashboard, zonder invloed op de meldingen | 24 (353) → 24 (353) |
| 3 | 30-11-2026 | Veld `opencv_oordeel` per groensignaal (bevestigd / oneens / geen waarde; bij tegenstrijdig: eens met ExG / NDVI / geen van beide); vinkje "Alleen meldingen die OpenCV bevestigt" | Laten zien of OpenCV hetzelfde ziet als ExG en NDVI; uitdrukkelijk geen "2 van 3"-stemming | 24 (353) → 24 (353) |
| 4 | 30-11-2026 | Groen afgenomen midden → info (telt niet meer); mogelijk verhard alleen als de BGT-klasse groen is; informatieveld `eerder_groen` (2024); onderbouwing VERANDERING_DREMPEL vervalt | Handmatige beoordeling: de 12 meldingen groen afgenomen waren snoei, seizoen en schaduw, geen BGT-mutaties (zie CHANGELOG ronde 4) | 24 (353) → **11 (353)** |
| 5 | 30-11-2026 | AHN-proef: `download_ahn.py`, nDSM per vlak, veld `ahn_oordeel`, vinkje "Alleen meldingen zonder begroeiing volgens AHN (proef)", `vergelijk_ahn.py` | Beoordeling van de 11 meldingen (30-11): 5 terecht, 3 onzeker, 3 fout; mogelijk door struiken/donker groen met hoogte | 11 (353) → 11 (353); met AHN-vinkje 7 |
| 6 | 30-11-2026 | AHN van proeffilter naar informatie: AHN-vinkje weggehaald; detailpaneel toont AHN-oordeel, aandeel, mediaanhoogte, versie en inwinperiode; drempels gemarkeerd als "proef, niet in gebruik als filter"; `download_ahn.py --ahn-versie` | De AHN-proef filterde 2 terechte meldingen weg en maar 1 foute | 11 (353) → 11 (353) |
| 7 | 07-12-2026 | Definitieve beoordeling (`data/beoordelingen_2026-12-07.csv`, met notities); HR-proef (NDVI en ExG op 8 cm, branch `feature/hr-cir-proef`), **niet ingevoerd**. Code en meldingen ongewijzigd | Beoordeling afronden; nagaan of de 25 cm-resolutie de foute meldingen verklaart | 11 (353) → 11 (353) |
| 8 | 10-12-2026 | Proeven AHN6 als filter en NDVI/groen in 2025 (varianten A–F), **niet ingevoerd**; steekproef van 39 gemeentemeldingen beoordeeld | AHN4 te oud; struikjes en droog gras zijn rood op infrarood maar gaven een melding | 11 (353) → 11 (353) |
| 9 | 10-12-2026 | **Infraroodcheck**: melding mogelijk verhard vervalt bij mediaan NDVI 2026 > 0,10, behalve bij meer dan 50% schaduw; detailpaneel toont mediaan NDVI en schaduw; AHN6 in plaats van AHN4 (informatie) | Definitie opdrachtgever: begroeid = rood op infrarood; getoetst op 50 beoordelingen (54,3% → 32,1% onterecht) | 11 (353) → **8 (353)**; gemeente 463 (4.248) → **268 (4.248)** |

Wat er in ronde 4 wegviel (24 → 11): 12 × groen afgenomen (nu info) en M-0005 (plus-kenmerk onbekend). M-0005 telde alleen mee doordat X-0001 op hetzelfde vlak lag.

In elke ronde bleven de ID's, typen, lokaal_id's, toelichtingen en geometrieën van alle 353 signalen gelijk (in ronde 9 ook gecontroleerd voor de 4.248 signalen van de gemeente). Dat is na elke ronde gecontroleerd tegen de vorige commit. Alleen de ernst van groen afgenomen veranderde: in ronde 1 van laag naar midden, in ronde 4 van midden naar info.

---

## 2. Huidige meldingslogica in gewone taal

**Doel (sinds ronde 4):** een melding betekent "de BGT zegt dat een vlak groen is, maar op de luchtfoto is het niet groen" (verhard of kaal).

**Werkset:** 824 begroeide terreindelen in het testgebied, allemaal met status "bestaand".

**Soorten signalen** (`meldingen_alle_v3.geojson`, het bestand dat het dashboard laadt):

| Soort | Ernst | Bron | Wanneer een signaal |
| --- | --- | --- | --- |
| Ongeldige geometrie, overlap, dubbele geometrie, dubbel lokaal_id, leeg basisveld, waarde buiten domein | hoog | `maak_meldingen.py` | Fout in de BGT-data zelf |
| Plus-kenmerk onbekend | laag | `maak_meldingen.py` | Groenvoorziening zonder `plus_fysiek_voorkomen` |
| Klein vlak | laag | `maak_meldingen.py` | Oppervlakte < KLEIN_M2 |
| Randobject | info | `maak_meldingen.py` | Vlak raakt de rand van het testgebied |
| Ingesloten open ruimte | info | `maak_meldingen.py` | Gat binnen de unie van de groenvlakken |
| Mogelijk verhard of kaal | midden | `groensignaal.py` (luchtfoto 2026) | ExG **én** NDVI: aandeel groene pixels < LAAG_AANDEEL |
| Groensignaal tegenstrijdig | info | `groensignaal.py` | De ene index ≥ HOOG_AANDEEL, de andere < LAAG_AANDEEL |
| Groen afgenomen | info (sinds ronde 4) | `groensignaal.py --vergelijk 2024 2026` | ExG én NDVI minstens VERANDERING_DREMPEL onder de verwachting |
| Groen toegenomen | info | idem | ExG én NDVI minstens VERANDERING_DREMPEL boven de verwachting |

Bij de jaarvergelijking is de verwachting: het aandeel groen van het eerste jaar plus de mediane verandering van dezelfde soort groen, afgekapt op 0–100%. Dat is een correctie voor het seizoen.

**Wanneer is een signaal een melding?** Er moet aan drie voorwaarden tegelijk worden voldaan:
1. Het signaal haalt de **meldingsdrempels** (de strenge zeef, veld `haalt_meldingsdrempels`). Voor mogelijk verhard hoort daar ook bij dat het vlak in de BGT groen is.
2. De ernst is **geen info**. Met `--info-telt-mee` vervalt deze voorwaarde.
3. De **score van het BGT-vlak** is minstens 2.
4. **Infraroodcheck (sinds ronde 9), alleen mogelijk verhard:** de mediaan NDVI 2026 van het vlak is niet hoger dan NDVI_MEDIAAN_MAX (0,10). Ligt hij hoger, dan is het vlak volgens de opdrachtgever begroeid (rood op infrarood) en telt het signaal niet ("begroeid volgens infrarood (mediaan NDVI x,xx)"). Uitzondering: meer dan SCHADUW_MAX_AANDEEL (50%) van het vlak in de schaduw (V < 60, bestaand schaduwfilter); dan geldt de check niet ("schaduw, NDVI onbetrouwbaar"). Een begroeid signaal telt ook niet mee voor de score van zijn vlak (gewicht 0, net als info; zelfde principe als M-0005 in ronde 4). Daardoor kan een ander signaal op dat vlak onder het minimum zakken: in de gemeente M-0221 (plus-kenmerk onbekend, lokaal_id `P0026.43107ec426f762b7e0531221500a4095`), dat zijn score 3 dankzij G-0795 (begroeid) had.

**De score per BGT-vlak (regel B):** de som van de gewichten van alle signalen op hetzelfde lokaal_id die de meldingsdrempels halen, over alle samengevoegde bestanden samen. De gewichten zijn: hoog 3, midden 2, laag 1, info 0. Eén midden- of hoog-signaal is dus genoeg, één los laag-signaal niet, twee laag-signalen op hetzelfde vlak wel. Dit wordt berekend in `voeg_samen.py` → `bereken_score`.

**BGT-klassen die als groen tellen** (`drempels.json` → `mogelijk_verhard.bgt_groen_klassen`): status "bestaand" en een `fysiek_voorkomen` uit deze lijst:
- groenvoorziening, grasland agrarisch, grasland overig
- loofbos, gemengd bos, naaldbos, heide, struiken, houtwal
- moeras, rietland, kwelder, fruitteelt, boomteelt

Niet als groen tellen bouwland en duin. In de werkset komen alleen groenvoorziening (808), grasland agrarisch (15) en grasland overig (1) voor. Alle 824 vlakken zijn dus groen.

**Informatievelden** (tellen niet mee voor de melding):
- `opencv_oordeel`
- `ahn_oordeel` met `ahn_aandeel_begroeiing`, `ahn_mediaan_hoogte_m`, `ahn_versie`, `ahn_inwinperiode` en `luchtfoto_jaar`: informatie voor de beoordelaar, geen filter (besluit ronde 6). Sinds ronde 9 AHN6 (Dataportaal AHN, inwindatum onbekend, jaar volgens bestandsnaam 2026)
- `ndvi_mediaan`, `ndvi_jaar` en `schaduw_aandeel` (ronde 9): de invoer van de infraroodcheck, ook getoond in het detailpaneel; `infraroodcheck` = begroeid / schaduw / niet begroeid
- `eerder_groen` (was het vlak in 2024 groen volgens ExG én NDVI)

---

## 3. Alle drempels

Bron: `drempels.json`, behalve waar een codebestand staat. Per keer overschrijven kan met `--drempel NAAM=WAARDE`.

| Naam | Signaal | Melding | Onderbouwing (samengevat uit `drempels.json`) | Proef? |
| --- | --- | --- | --- | --- |
| KLEIN_M2 | 5 m² | 2 m² | Signaal: verkennende drempel uit het Data Quality Rapport. Melding: vastgesteld in ronde 1; 2 m² = 32 pixels; waarom precies 2: navragen | nee |
| OVERLAP_M2 | 0,01 m² | 0,01 m² | 10 × 10 cm; kleiner is afronding | nee |
| EXG_DREMPEL | 0,07 | – | Otsu-drempel (0,071), afgerond | nee |
| NDVI_DREMPEL | 0,25 | – | Otsu-drempel (0,261), afgerond | nee |
| LAAG_AANDEEL | 0,20 | 0,10 | Signaal: gevoeligheidstest 0,1/0,2/0,3 → 26/38/51. Melding: vrijwel geen groen in RGB én infrarood; 11 van de 36 verhard-signalen halen hem | nee |
| HOOG_AANDEEL | 0,50 | 0,50 | Duidelijk groen volgens één index | nee |
| MIN_PIXELS | 16 (1 m²) | 64 (4 m²) | Melding: kleine vlakken hebben veel randpixels; waarom precies 64: navragen | nee |
| MIN_DEKKING | 0,80 | 0,80 | Randobjecten: onder 80% van het vlak op de foto geen oordeel (60 vlakken) | nee |
| VERANDERING_DREMPEL | 0,40 | 0,40 | Robuuste spreiding 0,33/0,28. De onderbouwing uit ronde 1 (X-0001/X-0008) **geldt sinds ronde 4 niet meer**; waarde niet aangepast | nee |
| MIN_KLASSE | 10 | – | Mediaan per soort pas vanaf 10 vlakken | nee |
| NDVI_MEDIAAN_MAX | – | 0,10 | Ronde 9. Definitie opdrachtgever (begroeid = rood op infrarood); getoetst op 50 beoordelingen: 16 van 25 onterechte en 2 van 21 terechte weg; 0,10 uit de vooraf gekozen waarden 0,10/0,12/0,15 | nee |
| SCHADUW_MAX_AANDEEL | – | 0,5 | Ronde 9. Uitzondering op NDVI_MEDIAAN_MAX; schaduw = V < opencv.schaduw_v (60). Besluit opdrachtgever; grijpt nu bij geen enkel vlak in | nee |
| score.gewichten | hoog 3, midden 2, laag 1, info 0 | | Regel B (ronde 1) | nee |
| score.minimum | 2 | | Eén midden/hoog, of twee laag op hetzelfde vlak | nee |
| score.info_telt_mee | false | | Info blijft signaal, telt niet mee | nee |
| mogelijk_verhard.bgt_groen_klassen | zie §2 | | Ronde 4; bouwland en duin niet | nee |
| mogelijk_verhard.eerder_jaar | 2024 | | Zelfde jaar als de X-signalen; 2025 is bladloos | nee (informatie) |
| ahn_proef.AHN_MIN_HOOGTE | 0,5 m | | Lager is gras of AHN-ruis; niet getoetst | **ja, niet in gebruik als filter** (ronde 6) |
| ahn_proef.AHN_MAX_HOOGTE | 15 m | | Hoger is meestal boom, gebouw of fout; niet getoetst | **ja, niet in gebruik als filter** (ronde 6) |
| ahn_proef.AHN_MIN_AANDEEL | 0,30 | | Beginwaarde; ook 0,20 en 0,50 bekeken, niet aangepast | **ja, niet in gebruik als filter** (ronde 6) |
| opencv.schaduwfilter | aan | | Schaduwfilter uit DMG 2 | beta |
| opencv.schaduw_v | 60 | | Uit `dmg2_vlekken.py` (SCHADUW_V) | beta |
| opencv.kaart_verandering | 0,10 | | Alleen kaartkleur; waarom 0,10: navragen | beta |
| opencv.kaart_jaren | 2024, 2026 | | Gelijk aan de X-signalen | beta |
| OpenCV HSV-grenzen (`groen_opencv.py`) | H 30–95, S 25–255, V 20–255 | | Uit DMG 1 (`groen_verandering.py`); waarom deze waarden: navragen | beta |
| OpenCV opening (`groen_opencv.py`) | 3 × 3 pixels | | Uit DMG 1; op 0,25 m ≈ 75 × 75 cm | beta |
| RESOLUTIE_M (`groensignaal.py`) | 0,25 m | | Infrarood 2022–2024 bestaat niet scherper | nee (technisch) |

---

## 4. Aantallen per soort nu (`meldingen_alle_v3.geojson`)

Met en zonder OpenCV-groenherkenning (`--zonder-opencv`) zijn de meldingen gelijk.

| Soort | Signalen | Meldingen | + OpenCV-filter | AHN "geen begroeiing" (vinkje ronde 5, vervallen) | + beide |
| --- | --- | --- | --- | --- | --- |
| Hoog-controles (6 soorten) | 0 | 0 | 0 | 0 | 0 |
| Plus-kenmerk onbekend | 42 | 0 | 0 | 0 | 0 |
| Klein vlak | 67 | 0 | 0 | 0 | 0 |
| Randobject | 86 | 0 | 0 | 0 | 0 |
| Ingesloten open ruimte | 34 | 0 | 0 | 0 | 0 |
| Mogelijk verhard of kaal | 36 | **8** (11 vóór ronde 9) | 8 | **7** (ronde 5, op de 11) | 7 |
| Groensignaal tegenstrijdig | 50 | 0 | 0 | 0 | 0 |
| Groen afgenomen | 13 | 0 | 0 | 0 | 0 |
| Groen toegenomen | 25 | 0 | 0 | 0 | 0 |
| **Totaal** | **353** | **8** | **8** | **7** | **7** |

- OpenCV-filter = vinkje "Alleen meldingen die OpenCV bevestigt".
- AHN-kolom = wat het vinkje "Alleen meldingen zonder begroeiing volgens AHN (proef)" in ronde 5 overliet. Dat vinkje is in ronde 6 weggehaald: AHN is alleen informatie. Het aantal meldingen is dus 11.
- Bij alle 36 signalen mogelijk verhard gaf AHN4 22 × "begroeiing aanwezig" en 14 × "geen begroeiing". Met AHN6 (ronde 9) is dat 26 × "begroeiing aanwezig" en 10 × "geen begroeiing".
- Ronde 9: G-0007, G-0020 en G-0023 tellen niet meer (begroeid volgens infrarood). Hele gemeente: 463 → 268 meldingen (mogelijk verhard 434 → 240; plus-kenmerk onbekend 24 → 23, want M-0221 telde alleen mee dankzij de begroeide G-0795 op hetzelfde vlak; klein vlak 5 ongewijzigd).

---

## 5. Beoordeling

**Bron:** `data/beoordelingen_2026-12-07.csv`, een dashboard-export van 07-12-2026 (08:12–08:57 UTC), daarna aangevuld.
- **Inhoud:** 24 beoordelingen: alle 11 meldingen mogelijk verhard en alle 13 signalen groen afgenomen, elk met een notitie.
- **Beoordelaar:** Thijs Sonnega (kolom `door`).
- **Achteraf aangevuld:** G-0034 is na de export toegevoegd. De notities bij G-0015, G-0033, X-0008, X-0012 en bij de X-signalen met "nog gewoon groen" zijn achteraf aangevuld op basis van een mondelinge toelichting van de beoordelaar.
- **"fout" heet in de export "onterecht".**
- **Vervangt** `data/beoordelingen_2026-11-30.csv` (13 beoordelingen, zonder notities, vóór de AHN-check). Dat bestand blijft staan voor de geschiedenis. Het oordeel van 30-11 staat ter vergelijking in de tabel.

### Mogelijk verhard of kaal (de 11 meldingen)

| ID | Oordeel 07-12 | Oordeel 30-11 | Notitie | Oorzaak (samengevat) | OpenCV | AHN-oordeel | AHN aandeel 0,5–15 m | Groen op 8 cm (ExG / NDVI, HR-proef) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| G-0007 | onterecht | fout | "is gewoon nog gras" | nog groen (gras) | bevestigd | geen begroeiing | 0% | 9% / 7% |
| G-0011 | onterecht | onzeker | "je ziet alleen een dak vanwege schuine foto" | dak over het vlak (schuine foto) | bevestigd | geen begroeiing | 0% | 1% / 3% |
| G-0013 | onterecht | onzeker | "gewoon een heel dun strookje gras, Door de slechte resolutie van de foto kan je het niet zo goed zien maar je ziet nog wel rood terug komen lichtjes en groen" | smalle strook gras | bevestigd | geen begroeiing | 1% | 0% / 0% |
| G-0015 | terecht | terecht | "terecht: verhard" | verhard | bevestigd | begroeiing aanwezig | 97% | 0% / 1% |
| G-0020 | onterecht | fout | "struikjes en wel begroeid" | nog begroeid (struiken) | bevestigd | geen begroeiing | 4% | 0% / 2% |
| G-0023 | onterecht | fout | "de boom is wit" | witte boom (mogelijk bloesem) | bevestigd | begroeiing aanwezig | 100% | 5% / 8% |
| G-0027 | terecht | terecht | "asfalt" | verhard | bevestigd | geen begroeiing | 6% | 0% / 0% |
| G-0030 | terecht | terecht | "is verhard" | verhard | bevestigd | geen begroeiing | 0% | 0% / 0% |
| G-0031 | onterecht | terecht | "er is nog wel groen" | nog groen | bevestigd | geen begroeiing | 0% | 2% / 2% |
| G-0033 | terecht | terecht | "terecht: verhard" | verhard | bevestigd | begroeiing aanwezig | 67% | 0% / 1% |
| G-0034 | terecht | onzeker | "terecht: geasfalteerd" | verhard (asfalt) | bevestigd | begroeiing aanwezig | 55% | 0% / 1% |

Samen: **5 terecht, 6 onterecht, geen onzeker meer → 54,5% onterecht** (6 van 11).

Veranderd ten opzichte van 30-11:
- G-0011 en G-0013: van onzeker naar onterecht.
- G-0031: van terecht naar onterecht.
- G-0034: van onzeker naar terecht.

Het nieuwe percentage valt samen met de strengste rekenwijze van 30-11 ("onzeker telt als fout", 54,5%).

### Groen afgenomen (13 signalen, sinds ronde 4 info)

**1 terecht (X-0012), 12 onterecht**: X-0001 t/m X-0011 en X-0013.
- **Onterecht, 11×** (X-0001 t/m X-0007, X-0009 t/m X-0011, X-0013): "onterecht: nog gewoon groen, alleen minder groen, geen mutatie".
- **Onterecht, X-0008:** "onterecht: BGT al bijgewerkt (21-08-2025)". Dat klopt met `tijdstip_registratie` van het vlak.
- **Terecht, X-0012:** "terecht: speelplek onder bomen, BGT zegt groen". Volgens de technische README lag de speelplek er in 2023 al (Y-0024) en lag hij in 2024 onder dicht bladerdak. Het signaal wijst dus een echte afwijking tussen BGT en terrein aan, maar die is niet in 2024–2026 ontstaan.
- **X-0012** ligt op vlak `G0353.ebe43ca49d3f46f7a410ad2fc3cd062f` (gras- en kruidachtigen). Op dat vlak ligt geen signaal mogelijk verhard: ExG 13% en NDVI 31% groen in 2026, terwijl daarvoor beide onder 20% moeten zijn.
- **Toetsset:** X-0001 en X-0008 tellen niet mee in de eindtoets, omdat ze gebruikt zijn om VERANDERING_DREMPEL te kiezen (CHANGELOG ronde 1). Zonder die twee: 1 terecht, 10 onterecht.

### Percentage onterecht: oude versie (24 meldingen) tegenover nu (11)

De oude versie is ronde 1–3: 11 × mogelijk verhard, 12 × groen afgenomen (X-0001 t/m X-0013 zonder X-0011) en M-0005 (plus-kenmerk onbekend). Beide kolommen gebruiken de beoordeling van 07-12.

| | Oude versie (ronde 1–3) | Nu (sinds ronde 4) |
| --- | --- | --- |
| Meldingen | 24 | 11 |
| Beoordeeld | 23 (M-0005 niet) | 11 |
| Terecht | 6 (5 mogelijk verhard + X-0012) | 5 |
| Onterecht | 17 (6 mogelijk verhard + 11 groen afgenomen) | 6 |
| **Percentage onterecht** | **73,9%** (17 van 23) | **54,5%** (6 van 11) |
| Zonder de toetsset (X-0001, X-0008) | 71,4% (15 van 21) | 54,5% |

Ronde 4 haalde 11 foute meldingen weg (groen afgenomen) en 1 terechte (X-0012).

### Oorzaken uit de notities, geteld

| Soort | Oordeel | Oorzaak | Aantal | Signalen |
| --- | --- | --- | --- | --- |
| Mogelijk verhard | onterecht | vlak is nog groen of begroeid (gras, struiken) | 3 | G-0007, G-0020, G-0031 |
| Mogelijk verhard | onterecht | dak over het vlak door de schuine foto | 1 | G-0011 |
| Mogelijk verhard | onterecht | smalle strook gras, op de foto nauwelijks te zien | 1 | G-0013 |
| Mogelijk verhard | onterecht | witte boom (mogelijk bloesem) | 1 | G-0023 |
| Mogelijk verhard | terecht | verhard / asfalt | 5 | G-0015, G-0027, G-0030, G-0033, G-0034 |
| Groen afgenomen | onterecht | nog groen, alleen minder groen, geen mutatie | 11 | X-0001 t/m X-0007, X-0009 t/m X-0011, X-0013 |
| Groen afgenomen | onterecht | BGT al bijgewerkt (21-08-2025) | 1 | X-0008 |
| Groen afgenomen | terecht | speelplek onder bomen, BGT zegt groen | 1 | X-0012 |
| **Totaal** | | | **24** | |

**Samen:**
- **Onterecht, 18 signalen.** Bij 14 is het vlak nog groen: 3 meldingen mogelijk verhard en 11 signalen groen afgenomen. Bij 3 komt het door de foto: dak, smalle strook, witte boom. Bij 1 was de BGT al bijgewerkt.
- **Terecht, 6 signalen.** 5 × verhard (mogelijk verhard) en 1 × speelplek (groen afgenomen).

De indeling in oorzaken is samengevat uit de vrije tekst. De letterlijke notities staan in de tabellen hierboven.

---

### Ronde 9: infraroodcheck getoetst op alle beoordelingen

Bronnen: `data/beoordelingen_2026-12-07.csv` (testgebied) en `data/beoordelingen_steekproef_2026-12-10.csv` (39 meldingen uit de steekproef van het gemeentedashboard: 16 terecht, 19 onterecht, 4 onzeker; van de onterechte zijn er 18 "rood op infrarood, begroeid"). Uitkomst van `python toets_beoordelingen.py`:

| Set | Meldingen voor | terecht / onterecht / onzeker | % onterecht voor | Meldingen na | terecht / onterecht / onzeker | % onterecht na |
| --- | --- | --- | --- | --- | --- | --- |
| Testgebied | 11 | 5 / 6 / 0 | 54,5% | 8 | 5 / 3 / 0 | **37,5%** |
| Steekproef gemeente | 39 | 16 / 19 / 4 | 54,3% | 24 | 14 / 6 / 4 | **30,0%** |
| Samen | 50 | 21 / 25 / 4 | 54,3% | 32 | 19 / 9 / 4 | **32,1%** |

- % onterecht = onterecht ÷ (terecht + onterecht); onzeker staat apart.
- Weggevallen: 16 onterechte meldingen (G-0007, G-0020, G-0023; G-0016, G-0082, G-0145, G-0147, G-0155, G-0212, G-0499, G-0608, G-0610, G-0629, G-0634, G-0674, G-0721) en **2 terechte** (G-0433, stoep naast een haag, mediaan NDVI 0,17; G-0664, asfalt in schaduw, 0,21).
- De schaduwuitzondering grijpt bij geen enkele beoordeelde melding in: het hoogste aandeel schaduw onder de 50 is 29%, en G-0664 meet 1%.
- Overgebleven onterechte meldingen (9): onder meer dak of schuine foto (G-0011, G-0300), smalle strook (G-0013), "nog groen" (G-0031), boom (G-0546) en "rood op infrarood" met een mediaan net onder 0,10 (G-0083, G-0325, G-0398, G-0510).
- De drempel is gekozen en getoetst op dezelfde 50 meldingen; dat is geen onafhankelijke toets.

## 6. Conclusies uit de data

### Wat de data laat zien (feiten)

**Groen afgenomen telt terecht niet meer mee**
- Van de 13 signalen groen afgenomen zijn er 12 onterecht beoordeeld en 1 terecht (X-0012). Bij 11 van de 12 onterechte is het vlak nog groen, alleen minder groen; bij X-0008 was de BGT al bijgewerkt (21-08-2025). Dat bevestigt het besluit van ronde 4: snoei, seizoen en schaduw zijn geen BGT-mutaties.
- De foto's verschillen per jaar in bladstand: 2025 is bladloos, 2026 in blad, 2024 een donkere opname (technische README, tabel "Welke luchtfotojaren zijn bladloos of in blad?").
- OpenCV was het bij 7 van de 12 meldingen groen afgenomen oneens met ExG en NDVI (ronde 3).
- Het ene terechte geval (X-0012, speelplek onder bomen) wordt sinds ronde 4 nergens meer als melding gevonden.

**De resolutie is niet de oorzaak van de foute meldingen**
- In de HR-proef zijn ExG en NDVI berekend op 8 cm in plaats van 25 cm (`docs/proef_hr_cir.md`, branch `feature/hr-cir-proef`).
- Uitkomst: dezelfde 11 meldingen. Er valt geen melding weg en er komt er geen bij.
- De 6 foute meldingen hebben ook op 8 cm maar 0–9% groen (zie de tabel in §5). Een scherpere analyse maakt ze dus niet groener.
- De oorzaken in de notities passen daarbij:
  - een dak over het vlak (G-0011) en een witte boom (G-0023) hebben met scheefstand en kleur te maken, niet met scherpte;
  - bij G-0013 noemt de beoordelaar de "slechte resolutie van de foto", maar ook op 8 cm meet het script daar 0% groen.
- De proef is niet ingevoerd. Voor 2024 bestaat bij PDOK geen HR-infrarood.

**OpenCV helpt niet als filter**
- OpenCV bevestigt alle 11 huidige meldingen, ook de 6 die als onterecht zijn beoordeeld.
- Met het OpenCV-filter blijven er dus 11 van de 11 over; het filter haalt geen enkele foute melding weg.
- OpenCV (HSV) en ExG gebruiken allebei de kleur van dezelfde RGB-foto (technische README, "Waarom geen 2 van 3").

**Wat AHN oplevert**
- Met AHN_MIN_AANDEEL 0,30 krijgen 1 van de 6 onterechte (G-0023) en 3 van de 5 terechte meldingen (G-0015, G-0033, G-0034) "begroeiing aanwezig".
- Als filter zou AHN 7 meldingen overlaten, waarvan 5 onterecht. Het percentage onterecht gaat dan **omhoog**: van 54,5% naar 71,4%.
- 5 van de 6 onterechte meldingen (G-0007, G-0011, G-0013, G-0020, G-0031) hebben volgens AHN geen hoogte (0–4% tussen 0,5 en 15 m).
- **Besluit ronde 6:** AHN is alleen informatie voor de beoordelaar, geen filter. Met de beoordeling van 07-12 is dat nog duidelijker: als filter haalt AHN 3 terechte meldingen weg en maar 1 foute.

### Interpretatie (mening; niet bewezen door de data)
- Groen afgenomen meet vooral verschillen tussen opnames (seizoen, bladstand, schaduw) en niet de vraag "BGT zegt groen, foto zegt niet groen". De beoordeling (12 van 13 onterecht) ondersteunt dat.
- OpenCV voegt als filter weinig toe naast ExG, omdat het dezelfde RGB-foto gebruikt. Het kan wel helpen bij het beoordelen (kaartlaag, oordeel in het detailpaneel).
- AHN4 is mogelijk te oud voor deze vraag. G-0015, G-0033 en G-0034 zijn volgens de notities verhard of geasfalteerd, maar AHN ziet er 55–97% hoogte tussen 0,5 en 15 m. Het groen kan na 2019–2022 zijn weggehaald, of er hangen kruinen boven de verharding. Dat is niet nagekeken.
- De grootste groep fouten (3 van 6) is "nog groen", terwijl de foto ook op 8 cm vrijwel geen groen toont. Hoe dat komt, is **onbekend**. Mogelijk verschilt het moment van de foto (jan–jun 2026) en van de beoordeling, of ligt er schaduw of een kruin over het vlak. Dat is niet nagekeken.
- Met 11 beoordeelde meldingen is geen van deze conclusies statistisch hard.

---

## 7. Databronnen

**Luchtfoto's (PDOK WMS, gedownload 09-11-2026)**
- Alle rasters zijn opgevraagd op **0,25 m**, 4005 × 2470 px, EPSG:28992, als 8-bit JPEG via WMS en samengevoegd tot GeoTIFF.
- De bron-RGB (orthoHR) is 5–8 cm.

| Jaar | RGB-laag | Opnameperiode RGB (metadata) | CIR-laag | Opnameperiode CIR (metadata) | Conditie op de foto (technische README) |
| --- | --- | --- | --- | --- | --- |
| 2022 | 2022_orthoHR | 01-01 t/m 01-06-2022 | 2022_ortho25IR (25 cm) | 15-05 t/m 15-08-2022 | RGB bladloos, CIR in blad |
| 2023 | 2023_orthoHR | 01-01 t/m 01-06-2023 | 2023_ortho25IR (25 cm) | 15-05 t/m 15-08-2023 | RGB in blad (licht, jong blad), CIR in blad |
| 2024 | 2024_orthoHR | 01-01 t/m 01-06-2024 | 2024_ortho25IR (25 cm) | 15-05 t/m 15-08-2024 | RGB donkere opname, blad per plek verschillend; CIR in blad |
| 2025 | 2025_orthoHR | 01-01 t/m 01-06-2025 | 2025_orthoHRIR | 01-01 t/m 01-06-2025 | bladloos (RGB en CIR) |
| 2026 | 2026_orthoHR | 01-01 t/m 01-06-2026 | 2026_orthoHRIR | 01-01 t/m 01-06-2026 | in blad (RGB en CIR) |

Het exacte vliegmoment per plek is **onbekend**: de metadata noemt alleen de periode, en de WMS-lagen geven via GetFeatureInfo geen datum.

**AHN (PDOK WCS `https://service.pdok.nl/rws/ahn/wcs/v1_0`, gedownload 30-11-2026)**
- **AHN4**, DSM en DTM, 0,5 m.
- Inwinperiode volgens de PDOK-metadata: **30-11-2019 t/m 25-03-2022**, in het voorjaar (bladloos seizoen). Het exacte jaar voor kaartblad 38FN1 (IJsselstein) is **onbekend** (alleen in de vlieglijndata van de AHN-viewer).
- AHN5 en AHN6 staan niet bij PDOK.
- Gebied: RD 131107,0 448979,5 – 131801,0 449572,5 (de 36 signalen mogelijk verhard, met 10 m rand).

**BGT**
- `data/BGT_testgebied_actueel.geojson`: 824 begroeide terreindelen, EPSG:4326, bbox van de API-aanvraag in EPSG:3857 (`BBOX_3857` in `maak_meldingen.py`).
- Bronhouders: G0353 (800), L0001 (16), G0344 (7), L0002 (1).
- **Downloaddatum: onbekend.** Wel bekend: het bestand zit in de eerste commit (`9220acd`, 12-11-2026), en de laatste `lv_publicatiedatum` in de data is 13-11-2025 (laatste `tijdstip_registratie` 04-11-2025).
- De controles komen uit het Data Quality Rapport (`controleer_bgt.py`, `controleer_ruimtelijk.py`). De waardelijsten komen uit BGT-catalogus 1.2.

**Beoordelingen:** `data/beoordelingen_2026-12-07.csv` (24 beoordelingen door Thijs Sonnega, met notities; deels achteraf aangevuld, zie §5). De eerdere export `data/beoordelingen_2026-11-30.csv` (13 beoordelingen, zonder notities) blijft staan voor de geschiedenis.

---

## 8. Beperkingen

- **Weinig beoordelingen:** 11 beoordeelde meldingen en 13 beoordeelde signalen groen afgenomen, door één beoordelaar. Een deel van de notities en G-0034 zijn achteraf aangevuld (zie §5). Alle conclusies in §6 berusten daarop.
- **Scheve foto's:** of de luchtfoto's true ortho zijn, staat niet in de code of de documentatie. Scheefstand van gebouwen en bomen is niet gemeten: **onbekend**. Wel gecontroleerd: zonder verschuiving van het raster is het contrast tussen binnen en buiten de BGT-vlakken het grootst (technische README).
- **Resolutie:**
  - Alles wordt op 0,25 m geanalyseerd, terwijl de RGB-bron 5–8 cm is. Dat is nodig omdat het infrarood van 2022–2024 alleen 25 cm is.
  - Smalle stroken langs gevels krijgen randpixels van dak of stoep (technische README).
  - De OpenCV-opening van 3 × 3 is ±75 × 75 cm.
- **Verschil in jaar tussen AHN en luchtfoto:** AHN4 (2019–2022) is 4 tot 6 jaar ouder dan de luchtfoto van 2026. Een struik die daarna is weggehaald, staat er in AHN nog wel. AHN4 is in het bladloze seizoen ingewonnen. Waar de DTM geen meting heeft (onder gebouwen, overkappingen, soms dichte begroeiing), ontbreekt de nDSM; bij G-0023 en G-0033 heeft ongeveer 55–60% van het vlak een meting. Hoogte zegt ook niet of iets groen is (schuur, muur, auto).
- **Verder in de code en documentatie:**
  - **Kleur en meetmethode:**
    - De NDVI is een pseudo-NDVI op 8-bit JPEG-waarden, niet radiometrisch gekalibreerd.
    - De bandvolgorde van CIR staat niet in de metadata. Het script neemt NIR = band 1 aan en controleert dat.
    - Schaduw: ExG zakt weg in slagschaduw.
    - Kunstgras ziet er groen uit, maar heeft een lage NDVI.
    - Een boomkruin boven verharding (of andersom): de foto ziet het kronendak, de BGT beschrijft de grond.
    - Het schaduwfilter (V < 60) laat bij 2023–2024 en 2024–2026 24–28% van het gebied weg (ronde 2).
  - **Seizoen en tijd:**
    - Seizoensverschil tussen jaren; RGB en CIR zijn in 2022–2024 aparte vluchten.
    - `tijdstip_registratie` is de datum van de huidige versie van een object, niet van het ontstaan.
  - **Gebied en drempels:**
    - Randobjecten: 60 vlakken liggen voor minder dan 80% op de foto en krijgen geen groenoordeel.
    - Open ruimten zijn geen bewezen BGT-gaten: andere vlaktypen ontbreken in de werkset.
    - Alle drempels zijn verkennend, geen BGT-normen.
  - **Dashboard:**
    - Beoordelingen worden alleen in de eigen browser bewaard (export/import). Er is geen gedeelde opslag of gebruikersbeheer.
    - De PDOK-achtergrondtegels zijn niet getest in de omgeving waarin het eerste prototype is gebouwd (technische README, "Beperkingen").

---

## 9. Open punten en mogelijke vervolgstappen

**Open punten uit de CHANGELOG**
- De onderbouwing van VERANDERING_DREMPEL is vervallen: opnieuw kiezen of groen afgenomen/toegenomen helemaal laten vallen, op basis van beoordelingen.
- De lijst groene BGT-klassen laten bevestigen door de gemeente (vooral bouwland, duin, moeras, kwelder).
- Waarom KLEIN_M2 = 2, MIN_PIXELS = 64, de OpenCV-kaartgrens 0,10 en de HSV-grenzen: navragen.
- Nakijken of G-0015 en G-0033 groen hadden dat na de AHN4-opname is weggehaald.
- AHN opnieuw toetsen met een AHN die even oud is als de luchtfoto (AHN6 zodra die voor IJsselstein bij PDOK staat) en met meer beoordeelde meldingen: `python download_ahn.py --ahn-versie AHN6 --opnieuw`, dan `python bouw_dashboard.py --ahn-versie AHN6`, dan `python vergelijk_ahn.py <export>.csv` (zie de technische README). `download_ahn.py` stopt als PDOK nog niet die versie levert.
- Nagaan waarom G-0007, G-0020 en G-0031 op de luchtfoto vrijwel geen groen tonen, terwijl ze volgens de beoordeling nog groen zijn (ook op 8 cm 0–9%).
- X-0012 (terecht) heeft geen signaal mogelijk verhard (ExG 13%, NDVI 31%): een vlak dat maar gedeeltelijk niet groen is, wordt met de huidige verhard-check gemist.
- Het OpenCV-schaduwfilter (V = 60) is mogelijk te streng voor de PDOK-foto's.

**Mogelijke vervolgstappen** (genoemd in de opdracht voor deze samenvatting; geen van alle zit nu in de code)
- **True ortho:** een luchtfoto zonder scheefstand gebruiken, zodat boomkruinen en gevels niet over de vlakken vallen (vgl. G-0011: dak over het vlak). Of PDOK die voor deze jaren heeft: onbekend.
- **HR-luchtfoto:** getest in ronde 7 (branch `feature/hr-cir-proef`, `docs/proef_hr_cir.md`): dezelfde 11 meldingen, geen verbetering; niet ingevoerd. HR-infrarood bestaat alleen voor 2025 en 2026 (orthoHRIR).
- **Minimale breedte:** er is nu geen breedte-eis, alleen oppervlakte (KLEIN_M2, MIN_PIXELS). Een minimale breedte zou smalle stroken met veel randpixels kunnen uitsluiten.
- **Meer beoordelingen via het dashboard:** bij voorkeur alle 36 signalen mogelijk verhard, met notitie (oorzaak) en "gebruik" (voorbeeld of toets). Die beoordelingen gescheiden houden van de locaties waarmee drempels zijn gekozen.

---

## 10. Technisch

**Opnieuw bouwen** (vanuit de map `BGT_dashboard`, Python 3.10+):
```
pip install -r requirements.txt
python bouw_dashboard.py                 # alles, met OpenCV en AHN-informatie
python bouw_dashboard.py --ahn-versie AHN6   # AHN-informatie met een andere versie (als PDOK die levert)
python bouw_dashboard.py --zonder-opencv # zonder OpenCV (meldingen gelijk)
python bouw_dashboard.py --info-telt-mee --drempel KLEIN_M2=3   # voorbeeld: andere instellingen
```
- `bouw_dashboard.py` zet bestaande uitvoer eerst in `oud/<tijdstempel>/`.
- Luchtfoto's en AHN worden hergebruikt als ze er al zijn, anders gedownload. AHN opnieuw ophalen: `python download_ahn.py --opnieuw` (andere versie: `--ahn-versie AHN6`; het script controleert in de PDOK-metadata welke versie PDOK levert).
- AHN-vergelijking: `python vergelijk_ahn.py data/beoordelingen_2026-11-30.csv`.

**Dashboard openen:**
```
powershell -ExecutionPolicy Bypass -File serve.ps1 -Port 8000
```
Open daarna http://localhost:8000. Dubbelklikken op `index.html` werkt niet.

**Requirements** (`requirements.txt`): shapely==2.2.0, pyproj==3.8.0, numpy==2.5.4, rasterio==1.5.2, opencv-python==5.1.0.95.

**Scripts**

| Script | Wat het doet |
| --- | --- |
| `bouw_dashboard.py` | Bouwt de hele keten opnieuw, in deze volgorde: download_ahn → maak_meldingen → groensignaal (2026 en 4 jaarparen) → maak_opencv_laag → 2× voeg_samen |
| `maak_meldingen.py` | BGT-controles → `dashboard/meldingen.geojson` en `bgt_vlakken.geojson` |
| `groensignaal.py` | Luchtfoto's (PDOK) → ExG/NDVI/OpenCV per vlak → `meldingen_groen*.geojson` en `data/groensignaal_*.csv`; ook bgt_groen, eerder_groen, opencv_oordeel, ahn_oordeel |
| `groen_opencv.py` | OpenCV-groenmasker en schaduwfilter (uit DMG 1/2) |
| `maak_opencv_laag.py` | OpenCV-kolommen uit de CSV → `dashboard/opencv_vlakken.json` (kaartlaag) |
| `download_ahn.py` | AHN DSM/DTM (0,5 m) via PDOK → `data/ahn/` (niet in git); `--ahn-versie`, met controle van de versie en inwinperiode in de PDOK-metadata |
| `voeg_samen.py` | Voegt meldingsbestanden samen, controleert ze, berekent de score per vlak en `telt_als_melding` → `meldingen_alle.geojson`, `meldingen_alle_v3.geojson` |
| `vergelijk_ahn.py` | Handmatige beoordeling naast het AHN-oordeel |
| `drempels.py` | Leest `drempels.json` en `--drempel NAAM=WAARDE` |
| `serve.ps1` | Lokale webserver voor `dashboard/` |
| `dashboard/index.html` | Het dashboard. Laadt `meldingen_alle_v3.geojson`, `bgt_vlakken.geojson` en `opencv_vlakken.json` |

**Git**
- Repository: `https://github.com/thijssonnega/bgt-dashboard`
- Branch: `feature/opencv-integratie` (niet gemerged naar `main`)
- Eerste versie van dit document: commit `fb0cdf9`, na `e13c366` ("Ronde 5: AHN-proef bij mogelijk verhard"). De bijwerking voor ronde 6 staat in de commit daarna (`ba06c6f`); die voor ronde 7 in de commit daarna.
- HR-proef: branch `feature/hr-cir-proef` (commit `d1479a1`), niet gemerged.
- Niet in git: `oud/`, `__pycache__/` en `data/ahn/` (`.gitignore`); op de HR-branch ook `data/hr/`.
