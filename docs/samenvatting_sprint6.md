# Samenvatting sprint 6: BGT-meldingen dashboard IJsselstein

Bronmateriaal voor het toetsrapport, het advies en de handleiding. Alles hieronder komt uit de code, de data, `README.md`, `CHANGELOG.md`, `drempels.json` en `data/beoordelingen_2026-11-30.csv` (stand: commit `e13c366`, 30-11-2026; bijgewerkt voor ronde 6, AHN als informatie). Wat in geen van die bronnen staat, is als **onbekend** aangegeven.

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
| 5 | 30-11-2026 | AHN-proef: `download_ahn.py`, nDSM per vlak, veld `ahn_oordeel`, vinkje "Alleen meldingen zonder begroeiing volgens AHN (proef)", `vergelijk_ahn.py` | Beoordeling van de 11 meldingen: 5 terecht, 3 onzeker, 3 fout; mogelijk door struiken/donker groen met hoogte | 11 (353) → 11 (353); met AHN-vinkje 7 |
| 6 | 30-11-2026 | AHN van proeffilter naar informatie: AHN-vinkje weggehaald; detailpaneel toont AHN-oordeel, aandeel, mediaanhoogte, versie en inwinperiode; drempels gemarkeerd als "proef, niet in gebruik als filter"; `download_ahn.py --ahn-versie` | De AHN-proef filterde 2 terechte meldingen weg en maar 1 foute | 11 (353) → 11 (353) |

Wat er in ronde 4 wegviel (24 → 11): 12 × groen afgenomen (nu info) en M-0005 (plus-kenmerk onbekend). M-0005 telde alleen mee doordat X-0001 op hetzelfde vlak lag.

In elke ronde bleven de ID's, typen, lokaal_id's, toelichtingen en geometrieën van alle 353 signalen gelijk. Dat is na elke ronde gecontroleerd tegen de vorige commit. Alleen de ernst van groen afgenomen veranderde: in ronde 1 van laag naar midden, in ronde 4 van midden naar info.

Ronde 1 koos "regel B in plaats van regel A". Wat regel A inhield: **onbekend** (de eerdere uitwerking is verloren gegaan; zie CHANGELOG).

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

**De score per BGT-vlak (regel B):** de som van de gewichten van alle signalen op hetzelfde lokaal_id die de meldingsdrempels halen, over alle samengevoegde bestanden samen. De gewichten zijn: hoog 3, midden 2, laag 1, info 0. Eén midden- of hoog-signaal is dus genoeg, één los laag-signaal niet, twee laag-signalen op hetzelfde vlak wel. Dit wordt berekend in `voeg_samen.py` → `bereken_score`.

**BGT-klassen die als groen tellen** (`drempels.json` → `mogelijk_verhard.bgt_groen_klassen`): status "bestaand" en een `fysiek_voorkomen` uit deze lijst:
- groenvoorziening, grasland agrarisch, grasland overig
- loofbos, gemengd bos, naaldbos, heide, struiken, houtwal
- moeras, rietland, kwelder, fruitteelt, boomteelt

Niet als groen tellen bouwland en duin. In de werkset komen alleen groenvoorziening (808), grasland agrarisch (15) en grasland overig (1) voor. Alle 824 vlakken zijn dus groen.

**Informatievelden** (tellen niet mee voor de melding):
- `opencv_oordeel`
- `ahn_oordeel` met `ahn_aandeel_begroeiing`, `ahn_mediaan_hoogte_m`, `ahn_versie`, `ahn_inwinperiode` en `luchtfoto_jaar`: informatie voor de beoordelaar, geen filter (besluit ronde 6)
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
| Mogelijk verhard of kaal | 36 | **11** | 11 | **7** | 7 |
| Groensignaal tegenstrijdig | 50 | 0 | 0 | 0 | 0 |
| Groen afgenomen | 13 | 0 | 0 | 0 | 0 |
| Groen toegenomen | 25 | 0 | 0 | 0 | 0 |
| **Totaal** | **353** | **11** | **11** | **7** | **7** |

- OpenCV-filter = vinkje "Alleen meldingen die OpenCV bevestigt".
- AHN-kolom = wat het vinkje "Alleen meldingen zonder begroeiing volgens AHN (proef)" in ronde 5 overliet. Dat vinkje is in ronde 6 weggehaald: AHN is alleen informatie. Het aantal meldingen is dus 11.
- Bij alle 36 signalen mogelijk verhard geeft AHN 22 × "begroeiing aanwezig" en 14 × "geen begroeiing".

---

## 5. Beoordeling

**Bron:** `data/beoordelingen_2026-11-30.csv`, een dashboard-export van 30-11-2026 (11:12–11:23 UTC). De beoordelingen zijn gedaan vóór de AHN-check (ronde 5). In de export heet "fout" "onterecht". De kolom notitie is bij alle beoordelingen leeg, dus de oorzaak is **onbekend**. Wie beoordeelde (kolom `door`) is ook niet ingevuld.

| ID | Soort | Melding nu? | Mijn oordeel | Oorzaak | OpenCV-oordeel | AHN-oordeel | AHN aandeel 0,5–15 m | AHN mediaanhoogte |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| G-0007 | mogelijk verhard | ja | fout | onbekend | bevestigd | geen begroeiing | 0% | 0,00 m |
| G-0011 | mogelijk verhard | ja | onzeker | onbekend | bevestigd | geen begroeiing | 0% | 0,00 m |
| G-0013 | mogelijk verhard | ja | onzeker | onbekend | bevestigd | geen begroeiing | 1% | 0,00 m |
| G-0015 | mogelijk verhard | ja | terecht | onbekend | bevestigd | begroeiing aanwezig | 97% | 1,86 m |
| G-0020 | mogelijk verhard | ja | fout | onbekend | bevestigd | geen begroeiing | 4% | 0,00 m |
| G-0023 | mogelijk verhard | ja | fout | onbekend | bevestigd | begroeiing aanwezig | 100% | 4,25 m |
| G-0027 | mogelijk verhard | ja | terecht | onbekend | bevestigd | geen begroeiing | 6% | 0,00 m |
| G-0030 | mogelijk verhard | ja | terecht | onbekend | bevestigd | geen begroeiing | 0% | 0,00 m |
| G-0031 | mogelijk verhard | ja | terecht | onbekend | bevestigd | geen begroeiing | 0% | 0,00 m |
| G-0033 | mogelijk verhard | ja | terecht | onbekend | bevestigd | begroeiing aanwezig | 67% | 0,80 m |
| G-0034 | mogelijk verhard | ja | onzeker | onbekend | bevestigd | begroeiing aanwezig | 55% | 0,88 m |
| X-0001 | groen afgenomen | nee (sinds ronde 4) | onzeker | onbekend | bevestigd | n.v.t. | – | – |
| X-0002 | groen afgenomen | nee (sinds ronde 4) | onzeker | onbekend | oneens | n.v.t. | – | – |

**Percentage onterecht (fout)** van de huidige meldingen. X-0001 en X-0002 zijn geen meldingen meer en tellen hier niet mee.

| Rekenwijze | Zonder AHN-filter (11 meldingen: 5 terecht, 3 onzeker, 3 fout) | Met AHN-filter, proefuitkomst ronde 5, niet in gebruik (7 meldingen: 3 terecht, 2 onzeker, 2 fout) |
| --- | --- | --- |
| Onzeker telt als fout | 6 van 11 = **54,5%** | 4 van 7 = **57,1%** |
| Onzeker telt als terecht | 3 van 11 = **27,3%** | 2 van 7 = **28,6%** |
| Zonder de onzekere | 3 van 8 = **37,5%** | 2 van 5 = **40,0%** |

Het AHN-filter haalt G-0015 (terecht), G-0023 (fout), G-0033 (terecht) en G-0034 (onzeker) weg.

**Toetsset:** X-0001 en X-0008 tellen niet mee in de eindtoets, omdat ze gebruikt zijn om VERANDERING_DREMPEL te kiezen (CHANGELOG ronde 1).

---

## 6. Conclusies uit de data

### Wat de data laat zien (feiten)

**Groen afgenomen telt niet meer mee**
- Volgens de handmatige beoordeling in ronde 4 (CHANGELOG) waren de 12 meldingen groen afgenomen snoei, seizoen en schaduw, geen BGT-mutaties: het vlak is nog steeds groen. X-0001 (doolhofhaag gesnoeid) is nagekeken en is geen BGT-mutatie.
- In `beoordelingen.csv` zijn van deze 12 alleen X-0001 en X-0002 beoordeeld, allebei als "onzeker". De beoordeling van de andere 10 staat niet in een bestand: **onbekend** in de data.
- De foto's verschillen per jaar in bladstand: 2025 is bladloos, 2026 in blad, 2024 een donkere opname (README, tabel "Welke luchtfotojaren zijn bladloos of in blad?").
- OpenCV was het bij 7 van de 12 meldingen groen afgenomen oneens met ExG en NDVI (ronde 3).

**OpenCV helpt niet als filter**
- OpenCV bevestigt alle 11 huidige meldingen, ook de 3 die als fout zijn beoordeeld (G-0007, G-0020, G-0023).
- Met het OpenCV-filter blijven er dus 11 van de 11 over; het filter haalt geen enkele foute melding weg.
- OpenCV (HSV) en ExG gebruiken allebei de kleur van dezelfde RGB-foto (README, "Waarom geen 2 van 3").

**Wat AHN oplevert**
- Met AHN_MIN_AANDEEL 0,30 krijgen 1 van de 3 foute (G-0023), 1 van de 3 onzekere (G-0034) en 2 van de 5 terechte meldingen (G-0015, G-0033) "begroeiing aanwezig".
- Bij 0,20 en 0,50 is de uitkomst gelijk, omdat de aandelen 0–6% of 55–100% zijn.
- Het percentage onterecht gaat met het AHN-filter niet omlaag: 37,5% → 40,0% zonder de onzekere, 27,3% → 28,6% met onzeker als terecht, 54,5% → 57,1% met onzeker als fout.
- G-0007 en G-0020 (fout) hebben volgens AHN geen hoogte (0% tussen 0,5 en 15 m).
- **Besluit ronde 6:** AHN is alleen informatie voor de beoordelaar, geen filter. Reden: als filter haalde de proef 2 terechte meldingen weg en maar 1 foute. De drempels zijn niet aangepast.

### Interpretatie (mening; niet bewezen door de data)
- Groen afgenomen meet vooral verschillen tussen opnames (seizoen, bladstand, schaduw) en niet de vraag "BGT zegt groen, foto zegt niet groen". Daarom is het terecht als informatie behandeld.
- OpenCV voegt als filter weinig toe naast ExG, omdat het dezelfde RGB-foto gebruikt. Het kan wel helpen bij het beoordelen (kaartlaag, oordeel in het detailpaneel).
- AHN4 is mogelijk te oud voor deze vraag: bij G-0015 en G-0033 kan het groen na 2019–2022 zijn weggehaald. Dat is niet nagekeken.
- De fouten bij G-0007 en G-0020 komen niet door hoogte. De oorzaak is onbekend, omdat de notities leeg zijn.
- Met 11 beoordeelde meldingen is geen van deze conclusies statistisch hard.

---

## 7. Databronnen

**Luchtfoto's (PDOK WMS, gedownload 09-11-2026)**
- Alle rasters zijn opgevraagd op **0,25 m**, 4005 × 2470 px, EPSG:28992, als 8-bit JPEG via WMS en samengevoegd tot GeoTIFF.
- De bron-RGB (orthoHR) is 5–8 cm.

| Jaar | RGB-laag | Opnameperiode RGB (metadata) | CIR-laag | Opnameperiode CIR (metadata) | Conditie op de foto (README) |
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

**Beoordelingen:** `data/beoordelingen_2026-11-30.csv` (13 beoordelingen, zie §5).

---

## 8. Beperkingen

- **Weinig beoordelingen:** 11 beoordeelde meldingen, en geen oorzaak ingevuld. Alle conclusies in §6 berusten daarop.
- **Scheve foto's:** of de luchtfoto's true ortho zijn, staat niet in de code of de documentatie. Scheefstand van gebouwen en bomen is niet gemeten: **onbekend**. Wel gecontroleerd: zonder verschuiving van het raster is het contrast tussen binnen en buiten de BGT-vlakken het grootst (README).
- **Resolutie:**
  - Alles wordt op 0,25 m geanalyseerd, terwijl de RGB-bron 5–8 cm is. Dat is nodig omdat het infrarood van 2022–2024 alleen 25 cm is.
  - Smalle stroken langs gevels krijgen randpixels van dak of stoep (README).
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
    - De PDOK-achtergrondtegels zijn niet getest in de omgeving waarin het eerste prototype is gebouwd (README, "Beperkingen").

---

## 9. Open punten en mogelijke vervolgstappen

**Open punten uit de CHANGELOG**
- De onderbouwing van VERANDERING_DREMPEL is vervallen: opnieuw kiezen of groen afgenomen/toegenomen helemaal laten vallen, op basis van beoordelingen.
- De lijst groene BGT-klassen laten bevestigen door de gemeente (vooral bouwland, duin, moeras, kwelder).
- Waarom KLEIN_M2 = 2, MIN_PIXELS = 64, de OpenCV-kaartgrens 0,10 en de HSV-grenzen: navragen.
- Wat regel A inhield: onbekend; aanvullen.
- Nakijken of G-0015 en G-0033 groen hadden dat na de AHN4-opname is weggehaald.
- AHN opnieuw toetsen met een AHN die even oud is als de luchtfoto (AHN6 zodra die voor IJsselstein bij PDOK staat) en met meer beoordeelde meldingen: `python download_ahn.py --ahn-versie AHN6 --opnieuw`, dan `python bouw_dashboard.py --ahn-versie AHN6`, dan `python vergelijk_ahn.py <export>.csv` (zie README). `download_ahn.py` stopt als PDOK nog niet die versie levert.
- De oorzaak vastleggen bij de foute meldingen G-0007 en G-0020.
- Het OpenCV-schaduwfilter (V = 60) is mogelijk te streng voor de PDOK-foto's.

**Mogelijke vervolgstappen** (genoemd in de opdracht voor deze samenvatting; geen van alle zit nu in de code)
- **True ortho:** een luchtfoto zonder scheefstand gebruiken, zodat boomkruinen en gevels niet over de vlakken vallen. Of PDOK die voor deze jaren heeft: onbekend.
- **HR-luchtfoto:** op hogere resolutie analyseren dan 0,25 m (de RGB-bron is 5–8 cm). Daarvoor is ook infrarood in dezelfde resolutie nodig; dat bestaat alleen voor 2025 en 2026 (orthoHRIR).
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
- Eerste versie van dit document: commit `fb0cdf9`, na `e13c366` ("Ronde 5: AHN-proef bij mogelijk verhard"). De bijwerking voor ronde 6 staat in de commit daarna.
- Niet in git: `oud/`, `__pycache__/` en `data/ahn/` (`.gitignore`).
