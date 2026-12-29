# Wijzigingen

## Opgeruimd (29-12-2026): 9 md-bestanden weg

Alleen documentatie; code, data, drempels en meldingen zijn niet veranderd.

- **Tabellen die de proefscripts zelf maken (7):** de zes `.md`-bestanden in `uitvoer_ndvi_meerjaren/` en `uitvoer_ahn6/vergelijking_ahn4_ahn6.md`. De conclusies staan in `docs/`.
- **Verouderd (2):** `docs/README_technisch.md` en `docs/samenvatting_sprint6.md`. Oudere rondes hieronder verwijzen er nog naar; ze staan in de [geschiedenis](https://github.com/thijssonnega/bgt-dashboard/tree/b00ca95/docs).

## Ronde 14 (29-12-2026): water als bètalaag

De drempels, de ID's, de scores en de meldingen zijn niet veranderd (testgebied 8, gemeente 240). `meldingen_alle_v3.geojson` is in beide dashboards byte voor byte gelijk aan `main`.

- **Vinkje "Water (bèta)"** in het filterpaneel, standaard uit. Het toont eerst alleen "lijkt geen water"; "water" en "niet te beoordelen" zijn aan te zetten.
- **Telt nergens in mee.** De laag staat in een eigen bestand (`water_beta.geojson`), niet tussen de meldingen.
- **Oordelen apart.** Wel water, geen water of onzeker, met notitie. Ze hebben een eigen opslag in de browser en een eigen export (CSV en JSON). De gewone import weigert ze. Terugzetten van een water-export kan nog niet.
- **Welke vlakken:** alle waterdelen van de gemeente (G0353) zonder "greppel, droge sloot" (21), en waterdelen van 5 m of breder van andere bronhouders (210).
- **Regels:** precies die uit `proef_water/grenzen_water.json`. De vertaling van jaren naar één uitkomst per vlak staat in `proef_water/regels.py` en is vastgelegd voor de meting: "lijkt geen water" alleen als 2025 en 2026 het allebei zeggen, "niet te beoordelen" als de jaren elkaar tegenspreken.

Aantallen gemeente (231 vlakken):

| Bronhouder | Water | Lijkt geen water | Niet te beoordelen | Totaal |
| --- | --- | --- | --- | --- |
| W0636 Hoogheemraadschap De Stichtse Rijnlanden | 72 | 45 | 70 | 187 |
| G0353 Gemeente IJsselstein | 1 | 13 | 7 | 21 |
| L0002 Rijkswaterstaat (naam niet bevestigd) | 20 | 1 | 2 | 23 |
| **Totaal** | **93** | **59** | **79** | **231** |

Van de 21 eigen vlakken zijn er 15 smaller dan 5 m ("smal, onbetrouwbaar"). In het testgebied liggen 8 van deze vlakken: 5 water, 3 niet te beoordelen, 0 lijkt geen water.

**Let op: "lijkt geen water" is nu vaak onterecht, ook bij breed water.** Claude heeft alle 59 op de infraroodfoto's van 2025 en 2026 bekeken. Bij minstens 36 van de 46 brede vlakken van andere bronhouders is gewoon water te zien; troebel of ondiep water is daar te licht in infrarood. Bij 7 van de 13 eigen vlakken is geen water te zien. Dit is een snelle blik, geen beoordeling door de gemeente. De grenzen zijn er niet op aangepast.

## Ronde 13 (22-12-2026): twee soorten alleen informatie, CSV importeren

De NDVI-grens blijft 0,10.

- **Plus-kenmerk onbekend en klein vlak tellen niet meer mee** als melding en niet in de score van het vlak. Ze gaan over de BGT-gegevens zelf, niet over een verandering buiten. Ze blijven als signaal in de data en zijn te zien met "Ook signalen tonen". Instelling: `score.telt_niet_mee` in `drempels.json`.
- **CSV importeren.** Een geëxporteerde CSV kan nu terug in het dashboard, gekoppeld op soort en lokaal_id. Rijen zonder lokaal_id of zonder passend signaal worden overgeslagen en geteld.

| | Testgebied | Gemeente |
| --- | --- | --- |
| Meldingen | 8 (gelijk) | 240 (was 268) |
| Signalen in de data (gelijk) | 353 | 4.248 |

Alle 240 meldingen zijn "mogelijk verhard of kaal" en waren al een melding. Weg zijn 23 keer plus-kenmerk onbekend en 5 keer klein vlak. ID's, lokaal_id's en geometrieën van alle signalen zijn vergeleken met `main` en gelijk. Alleen `voeg_samen.py` is opnieuw gedraaid, op de bestaande tussenbestanden.

## Ronde 12 (22-12-2026): beoordelingen vast aan hun vlak, vorige uitvoer terug bij een fout

De drempels, de ID's en de meldingen zijn niet veranderd (testgebied 8, gemeente 268).

- **Beoordelingen volgen het vlak.** Een ID zoals G-0011 is een volgnummer. Bij een nieuwe foto of andere drempels schuiven de nummers op, en dan hoorde een oude beoordeling ineens bij een ander vlak. Een beoordeling bewaart nu ook de soort en het lokaal_id. Bij laden en importeren zoekt het dashboard daarmee het juiste signaal. Bestaat het signaal niet meer, dan blijft de beoordeling bewaard en gaat hij mee in de export.
- **Niet te controleren:** signalen zonder lokaal_id (ingesloten open ruimte) en beoordelingen van voor deze ronde die alleen een ID hebben.
- **Twee tabbladen** met hetzelfde dashboard overschrijven elkaars beoordelingen niet meer.
- **Waarschuwing** als de browser niets kan bewaren (opslag vol of geblokkeerd). Eerst merkte je dat pas na het sluiten.
- **`bouw_dashboard.py` zet de vorige uitvoer terug** als de keten halverwege stopt. Eerst bleef het dashboard dan leeg of half gebouwd achter en moest je zelf uit `oud/` terugkopiëren.

## Ronde 11 (22-12-2026): aparte opslag, stoppen zonder infrarood, uitleg bij de NDVI-grens

De drempels, de ID's en de meldingen zijn niet veranderd (testgebied 8, gemeente 268).

- **Beoordelingen per dashboard apart.** Testgebied en gemeente bewaarden beoordelingen onder dezelfde sleutel, terwijl dezelfde ID's (353 stuks) bij andere vlakken horen. In dezelfde browser kwamen oordelen zo bij het verkeerde vlak. De sleutel bevat nu de sha256 van de BGT-werkset. De oude opslag wordt niet gewist; met de knop "Eerdere beoordelingen overnemen" zet je hem over naar het dashboard waar hij bij hoort. Aangepast in beide `index.html`-bestanden.
- **Stoppen als de infraroodfoto ontbreekt.** `groensignaal.py` ging bij een mislukte download door op alleen de kleurenfoto, zonder infraroodcheck. Nu stopt het met een foutmelding. Bewust zonder infrarood draaien kan nog met `--zonder-cir`.
- **NDVI-grens hoort bij de foto van 2026.** Dat staat nu in `drempels.json`, de README en het detailpaneel. Bij een nieuwe foto moet de grens opnieuw worden bepaald en getoetst.

## Ronde 10 (10-12-2026): dashboard eenvoudiger voor de gemeente

Alleen weergave. De drempels, de ID's, de berekeningen en welke signalen als melding tellen zijn niet veranderd: alle features in de meldingenbestanden zijn gelijk (gecontroleerd tegen `main`); alleen de metadata heeft er het deel `dashboard` bij.

**Verborgen** (ook met "Ook signalen tonen"): groen afgenomen, groen toegenomen, groensignaal tegenstrijdig, randobject en ingesloten open ruimte. Ze blijven in de data en worden nog steeds berekend.
- Instelbaar in `drempels.json`, nieuw deel "dashboard" → `verbergen_in_dashboard`, met onderbouwing per soort: minder of meer groen is volgens de opdrachtgever geen BGT-mutatie (12 van de 13 beoordeelde signalen groen afgenomen waren onterecht); groensignaal tegenstrijdig en ingesloten open ruimte zijn info en tellen nooit mee; randobject komt alleen door de afbakening van het gebied.
- `voeg_samen.py` zet de instelling in de metadata (`metadata.dashboard`); het dashboard leest hem daar.
- Verborgen soorten tellen niet mee in "signalen zichtbaar", de voortgang en de aantallen per soort. Bestaande beoordelingen van verborgen signalen blijven bij export en import bewaard.

**Verplaatst:** de zes controles op de BGT-gegevens (ongeldige geometrie, overlap tussen vlakken, dubbele geometrie, dubbel lokaal_id, leeg basisveld, waarde buiten domein) staan in het filterpaneel in een eigen blok "Controles op BGT-gegevens", standaard ingeklapt. Vindt een controle iets, dan klapt het blok open en staat er bovenaan een rode waarschuwing met het aantal per soort. De controles blijven draaien.

**Weggehaald:** het vinkje "Alleen meldingen die OpenCV bevestigt (beta)". Het OpenCV-oordeel in het detailpaneel blijft.

**Weggehaald (aanvulling, direct op `main`):**
- Het vinkje "Vlakken opvullen" (uit `3189ce7`). Meldingen en signalen worden altijd alleen omlijnd getekend (geen vulling); het vlak blijft klikbaar binnen de omlijning.
- De kaartlaag "Groen volgens OpenCV (beta)" met de legenda (uit ronde 2). Het OpenCV-oordeel en de OpenCV-waarden per vlak blijven als informatie in het detailpaneel en in de popup van een BGT-vlak; `maak_opencv_laag.py` maakt daarvoor nog steeds `opencv_vlakken.json`.
- Alleen `dashboard/index.html` en `uitvoer_gemeente/dashboard/index.html` zijn aangepast; data, drempels en meldingen zijn ongewijzigd. Getest: beide dashboards laden zonder JavaScript-fouten, 8 en 268 meldingen, alle meldingsvlakken zonder vulling, OpenCV-informatie in het detailpaneel aanwezig.

**Resultaat**

| | Testgebied | Gemeente |
| --- | --- | --- |
| Meldingen (gelijk) | 8 | 268 |
| Signalen in de data (gelijk) | 353 | 4.248 |
| Signalen getoond met "Ook signalen tonen" | 145 (was 353) | 1.806 (was 4.248) |

**Getest:**
- **Laden:** beide dashboards laden zonder JavaScript-fouten.
- **Meldingen:** gelijk gebleven, met dezelfde ID's.
- **Zoeken:** op meerdere ID's werkt het nog (lijst van 40 ID's: 25 meldingen, 40 met signalen).
- **Waarschuwing:** getest met een bewust kapotte kopie van de data (2 × overlap, 1 × leeg basisveld; niet gecommit). Het blok klapt open en de waarschuwing verschijnt.
- **Looptijdmeting:** de meting van 07-12 is niet overschreven (`--niet-meten`).

## Ronde 9 (10-12-2026): infraroodcheck voor "mogelijk verhard of kaal", AHN6 als informatie

**Besluit opdrachtgever.** Een vlak is begroeid als het rood terugkomt op infrarood, ongeacht hoe het er op de kleurenfoto uitziet. Een melding "mogelijk verhard of kaal" vervalt daarom als de mediaan NDVI 2026 van het vlak boven 0,10 ligt. Uitzondering: ligt meer dan de helft van het vlak in de schaduw (bestaand schaduwfilter), dan geldt de check niet en blijft de melding staan met "schaduw, NDVI onbetrouwbaar". G-0433 (stoep naast een haag) en G-0664 (asfalt in schaduw) zijn na controle terecht.

**Eerst getoetst op 50 beoordelingen** (11 testgebied, 39 steekproef gemeente). D zonder en D met schaduwuitzondering geven precies hetzelfde: geen enkel beoordeeld vlak heeft meer dan 50% schaduw (V < 60), ook G-0664 niet (1%). De uitzondering haalt dus geen onterechte meldingen terug en geen terechte; volgens de afspraak ("minstens zo goed") is de versie mét uitzondering ingevoerd. Ook in de hele gemeente grijpt de uitzondering nu nergens in.

**Wat is aangepast**
- `drempels.json`, deel "melding": `NDVI_MEDIAAN_MAX` 0,10 en `SCHADUW_MAX_AANDEEL` 0,5, met onderbouwing. De signaal-drempels, de ID's en de signalen zelf zijn gelijk (per ID gecontroleerd: type, lokaal_id, ernst, drempeluitkomst, toelichting en geometrie van alle 353 en 4.248 signalen).
- `groensignaal.py`: per signaal mogelijk verhard de informatievelden `ndvi_mediaan`, `ndvi_jaar` en `schaduw_aandeel` (deel van de pixels met V < `opencv.schaduw_v` op de kleurenfoto 2026).
- `voeg_samen.py`: de infraroodcheck na de score per vlak. Vervallen meldingen blijven als signaal in de data met `reden_melding` "Telt niet als melding: begroeid volgens infrarood (mediaan NDVI x,xx)." en `infraroodcheck` = "begroeid"; te zien met het vinkje "Ook signalen tonen". Een signaal dat "begroeid" is, telt ook niet mee voor de score van zijn BGT-vlak (gewicht 0, net als info; hetzelfde principe als M-0005 in ronde 4). Metadata `infraroodcheck` met de aantallen.
- Dashboard: in het detailpaneel bij elke melding mogelijk verhard de mediaan NDVI 2026, het aandeel schaduw en de uitkomst van de check. AHN6 in plaats van AHN4 (informatie, geen filter).
- `download_ahn.py --ahn-bron dataportaal` werkt nu ook voor de gemeente (`--gebied`, kaartbladen + `.vrt`). Kaartbladen 128000_445000 en 128000_446000 staan niet in de AHN6-lijsten; vlakken daar krijgen "geen data". `meetronde_gemeente.py`: opties `--ahn-bron dataportaal` en `--niet-meten` (bouwt opnieuw zonder de looptijdmeting van 07-12 te overschrijven).
- `toets_beoordelingen.py`: toetst de check op alle beoordelingen.
- `data/beoordelingen_steekproef_2026-12-10.csv`: dashboard-export van de steekproef (39 meldingen).

**Resultaat**

| | Testgebied voor → na | Gemeente voor → na |
| --- | --- | --- |
| Mogelijk verhard of kaal | 11 → **8** | 434 → **240** |
| Plus-kenmerk onbekend | 0 → 0 | 24 → **23** |
| Klein vlak | 0 → 0 | 5 → 5 |
| **Meldingen totaal** | **11 → 8** | **463 → 268** |
| Signalen | 353 → 353 | 4.248 → 4.248 |

Aandeel onterecht (beoordeelde meldingen, onzeker apart): testgebied 54,5% → 37,5%; steekproef 54,3% → 30,0%; samen 54,3% → **32,1%**. Weggevallen: 16 onterechte en 2 terechte meldingen (G-0433, G-0664).

**Open punten**
- G-0433 en G-0664 zijn terecht maar vallen weg (mediaan NDVI 0,17 en 0,21). Bij G-0664 ziet het schaduwfilter de schaduw niet (1%).
- ~~M-0221 blijft een melding dankzij de vervallen melding op hetzelfde vlak~~: opgelost, zie hieronder ("Begroeid telt niet mee voor de score").
- De drempel is gekozen en getoetst op dezelfde 50 meldingen. Een nieuwe steekproef is nodig om het effect onafhankelijk te bevestigen.

**Begroeid telt niet mee voor de score (aanvulling ronde 9, 10-12-2026).** In de eerste versie van ronde 9 telde een vervallen melding "begroeid volgens infrarood" nog mee voor de score van het BGT-vlak. Daardoor bleef M-0221 (plus-kenmerk onbekend, laag) een melding: het vlak haalde score 3 met G-0795 (mogelijk verhard, mediaan NDVI 0,20, begroeid). Nu weegt een begroeid signaal 0, net als info (zelfde principe als M-0005 in ronde 4).
- `voeg_samen.py` (`bereken_score`): de infraroodcheck gebeurt vóór de score; een begroeid signaal telt niet mee voor de score van zijn vlak. Drempels en signalen zijn niet veranderd.
- Vervallen: **M-0221** (plus-kenmerk onbekend, lokaal_id `P0026.43107ec426f762b7e0531221500a4095`, gemeente), score 3 → 1. In het testgebied vervalt niets.
- Meldingen per soort: testgebied ongewijzigd (8: mogelijk verhard 8). Gemeente 269 → **268**: mogelijk verhard 240, plus-kenmerk onbekend 24 → 23, klein vlak 5.
- Gecontroleerd per ID tegen de eerste versie van ronde 9: dezelfde ID's, typen, lokaal_id's, ernst, drempeluitkomst, toelichting, geometrie en meetwaarden voor alle 353 en 4.248 signalen. `telt_als_melding` verandert alleen bij M-0221; `score_vlak` verandert bij 5 (testgebied) en 248 (gemeente) signalen op vlakken met een begroeid signaal. De beoordeelde meldingen veranderen niet: aandeel onterecht blijft 37,5% / 30,0% / 32,1%.

## Ronde 8 (10-12-2026): proeven AHN6 en NDVI (branches `feature/ahn6-proef`, `feature/ndvi-meerjaren-proef`)

Alleen proeven; de meldingen veranderden niet. Zie `docs/proef_ahn6.md` en `docs/proef_ndvi_meerjaren.md`.
- **AHN6 als filter** (Dataportaal AHN, kaartbladen 0,5 m): 11 meldingen → 57,1% onterecht (AHN4: 71,4%). Helpt niet; wel beter dan AHN4.
- **NDVI 2026 en groen in 2025** (varianten A–F, vooraf vastgelegd), op 50 beoordelingen: mediaan NDVI > 0,10 haalt 16 van 25 onterechte en 2 van 21 terechte weg (54,3% → 32,1%). Groen in 2025 (B) raakt een echte wijziging (G-0805); AHN6 (E) helpt niet.

## Dashboard: weergave en zoeken (10-12-2026, branch `feature/gemeente-meetronde`)

Alleen weergave; data en meldingen ongewijzigd. In `dashboard/` en `uitvoer_gemeente/dashboard/`.
- Meldingen en signalen worden standaard alleen als omlijning getekend (geen vulling), zodat de luchtfoto zichtbaar blijft. Vinkje "Vlakken opvullen" onder Kaartlagen (standaard uit) zet de vulling terug. Het vlak blijft klikbaar binnen de omlijning (commit `3189ce7`).
- Zoekveld: meerdere termen, gescheiden door komma's, puntkomma's of spaties, tonen alles wat op minstens één term past (OF); hoofdletters maken niet uit. Getest: een lijst van 40 ID's geeft precies 40 resultaten (commit `9c21371`).

## Meetronde gemeente (07-12-2026, branch `feature/gemeente-meetronde`)

De keten is gedraaid voor de hele gemeente IJsselstein: 10.582 begroeide terreindelen binnen grens GM0353, uit de PDOK OGC API. Dit is een meting, geen nieuw product, en er zijn geen drempels aangepast. Zie `docs/meetronde_gemeente.md`.
- **Criterium 4 gehaald:** de keten verwerkt 527 objecten per minuut (laptop, Ryzen 3 4300U, 7,4 GB). Met downloads zijn dat er 215 per minuut; de eis is 200.
- **4.248 signalen, waarvan 463 meldingen.** De 11 meldingen van het testgebied komen allemaal terug. Er zijn geen nieuwe soorten fouten; de hoog-controles vinden nog steeds niets.
- **Code (alleen met `--gebied`):** luchtfoto en AHN in tegels met een `.vrt`; OpenCV, schaduwfilter en AHN per vlak. Zonder de nieuwe opties is de uitvoer voor het testgebied gelijk (gecontroleerd).
- **Nieuwe scripts:** `meetronde_gemeente.py` en `steekproef_gemeente.py`. De downloads staan in `data_gemeente/`, dat in `.gitignore` staat.

## Ronde 7 (07-12-2026): definitieve beoordeling en HR-proef (niet ingevoerd)

**Definitieve beoordeling.** `data/beoordelingen_2026-12-07.csv`: 24 beoordelingen door Thijs Sonnega, met notities (dashboard-export, daarna aangevuld: G-0034 toegevoegd, notities bij G-0015, G-0033 en de X-signalen achteraf op basis van een mondelinge toelichting). Die vervangt `data/beoordelingen_2026-11-30.csv` als bron; het oude bestand blijft staan voor de geschiedenis.
- Mogelijk verhard (11 meldingen): 5 terecht, 6 onterecht, geen onzeker meer: **54,5% onterecht**. Ten opzichte van 30-11: G-0011 en G-0013 van onzeker naar onterecht, G-0031 van terecht naar onterecht, G-0034 van onzeker naar terecht.
- Groen afgenomen (13 signalen): 1 terecht (X-0012, speelplek onder bomen), 12 onterecht (11× nog groen, alleen minder groen; X-0008 BGT al bijgewerkt). Dat bevestigt het besluit van ronde 4 om groen afgenomen als info te behandelen.
- Oude versie (24 meldingen, ronde 1–3) tegenover nu (11): 17 van 23 beoordeelde meldingen onterecht (73,9%; M-0005 niet beoordeeld) → 6 van 11 (54,5%).
- Oorzaken bij de 6 foute meldingen (notities): vlak is nog groen of begroeid 3×, dak over het vlak door de schuine foto 1×, smalle strook gras 1×, witte (bloeiende) boom 1×.

**HR-proef (niet ingevoerd).** NDVI en ExG op 8 cm in plaats van 25 cm (branch `feature/hr-cir-proef`, tag `proef-hr-cir`; het verslag staat sinds `release/sprint6` ook in `docs/proef_hr_cir.md`). Dezelfde 11 meldingen; de 6 foute meldingen blijven ook op 8 cm op 0–9% groen. Resolutie is dus niet de oorzaak van de foute meldingen. Voor 2024 is er geen HR-infrarood bij PDOK. Niet ingevoerd; code en meldingen op deze branch zijn ongewijzigd.

**Documentatie:** `docs/samenvatting_sprint6.md` bijgewerkt (beoordeling, oorzaken, HR-proef; alleen regel B beschreven). Ronde 1 hieronder: "regel B in plaats van regel A" → "score per BGT-vlak (regel B)".

## Ronde 6 (30-11-2026): AHN van proeffilter naar informatie

**Besluit.** Uit de AHN-proef (ronde 5) bleek dat AHN als filter 2 terechte meldingen wegfilterde (G-0015, G-0033) en maar 1 foute (G-0023); zie `docs/samenvatting_sprint6.md`. AHN wordt daarom alleen informatie voor de beoordelaar, geen filter. De drempels zijn niet aangepast.

**Wat is aangepast**
- Dashboard: het vinkje "Alleen meldingen zonder begroeiing volgens AHN" is weggehaald. Bij "mogelijk verhard of kaal" toont het detailpaneel het AHN-oordeel, het aandeel pixels tussen 0,5 en 15 m, de mediaanhoogte, en de AHN-versie met inwinperiode, met de tekst "AHN is informatie voor de beoordeling en telt niet mee voor de melding. Let op: de AHN is van 2019–2022, de luchtfoto van 2026." Zonder AHN-meting staat er "geen AHN-gegevens".
- `groensignaal.py`: de AHN-berekening en de velden blijven staan. Nieuw per signaal mogelijk verhard: `ahn_versie`, `ahn_inwinperiode` en `luchtfoto_jaar`. De actieve AHN-versie wordt gelezen uit `data/ahn/ahn_info.json`.
- `drempels.json`: `AHN_MIN_HOOGTE`, `AHN_MAX_HOOGTE` en `AHN_MIN_AANDEEL` hebben `"status": "proef, niet in gebruik als filter"`. De waarden zijn ongewijzigd.
- `download_ahn.py --ahn-versie` (ook in `bouw_dashboard.py`): een andere AHN-versie met één instelling. Het script leest in de PDOK-metadata welke versie PDOK levert en stopt als die niet de gevraagde is (getest: `--ahn-versie AHN6` geeft "PDOK levert nu AHN4, niet AHN6"). De inwinperiode komt uit de metadata.
- README: AHN-uitleg (informatie, geen filter; reden, beperkingen, vervolgstap) en hoe je de proef opnieuw draait.

**Resultaat:** `telt_als_melding`, de ID's en de aantallen zijn gelijk: 11 meldingen (353 signalen), allemaal mogelijk verhard of kaal. AHN: AHN4, inwinperiode volgens PDOK 30-11-2019 t/m 25-03-2022.

**Open punten**
- Opnieuw toetsen met een AHN die even oud is als de luchtfoto (AHN6 zodra die voor IJsselstein bij PDOK staat) en met meer beoordeelde meldingen (met oorzaak in de notitie).

## Ronde 5 (30-11-2026): AHN-proef

**Aanleiding.** Handmatige beoordeling van de 11 meldingen (export `data/beoordelingen_2026-11-30.csv`, gedaan vóór de AHN-check): 5 terecht, 3 onzeker, 3 fout. Een deel van de fouten zou komen door struiken of donker groen dat op de foto niet groen lijkt, maar wel hoogte heeft.

**Wat is toegevoegd (proef; de meldingen veranderen niet)**
- `download_ahn.py`: AHN DSM en DTM (0,5 m) via de PDOK-WCS, alleen voor het gebied van de signalen mogelijk verhard. PDOK levert **AHN4**, ingewonnen van 30-11-2019 t/m 25-03-2022 (bladloos seizoen); AHN5 en AHN6 staan niet bij PDOK. De bestanden staan in `data/ahn/`, dat in `.gitignore` staat. `bouw_dashboard.py` roept het script aan (en hergebruikt bestaande bestanden).
- `groensignaal.py`: nDSM = DSM − DTM. Per vlak met signaal mogelijk verhard: het aandeel pixels tussen 0,5 en 15 m, de mediaanhoogte, de dekking, en `ahn_oordeel` ("begroeiing aanwezig" / "geen begroeiing" / "geen data"). Andere soorten krijgen "n.v.t.".
- `drempels.json` → "ahn_proef": `AHN_MIN_HOOGTE` 0,5, `AHN_MAX_HOOGTE` 15, `AHN_MIN_AANDEEL` 0,30, gemarkeerd als proef.
- Dashboard: AHN-oordeel, aandeel en mediaanhoogte in het detailpaneel; vinkje "Alleen meldingen zonder begroeiing volgens AHN (proef)", standaard uit.
- `vergelijk_ahn.py`: zet de handmatige beoordeling naast het AHN-oordeel, bij 0,30 en ter vergelijking bij 0,20 en 0,50.
- `telt_als_melding` en alle ID's zijn ongewijzigd: 11 meldingen (353 signalen). Met het AHN-vinkje aan blijven er 7 over.

**Resultaat van de vergelijking.** "Begroeiing aanwezig" bij 1 van de 3 foute (G-0023), 1 van de 3 onzekere (G-0034) en 2 van de 5 terechte meldingen (G-0015, G-0033). Die laatste 2 zouden ten onrechte worden weggefilterd. Bij 0,20, 0,30 en 0,50 is de uitkomst gelijk, omdat de aandelen 0–6% of 55–100% zijn. Op deze 11 meldingen onderscheidt AHN fout niet van terecht. De drempels zijn niet aangepast.

**Open punten**
- AHN4 (2019–2022) is 4 tot 6 jaar ouder dan de luchtfoto van 2026. Een struik die daarna is weggehaald, staat er in AHN nog wel. Nakijken of G-0015 en G-0033 zo'n geval zijn (struik weggehaald na de AHN-opname).
- AHN5 gebruiken zodra die bij PDOK beschikbaar is.
- In de beoordelingen is geen oorzaak ingevuld (kolom notitie leeg). Voor de foute meldingen G-0007 en G-0020 (geen hoogte volgens AHN) de oorzaak vastleggen.
- 11 meldingen is te weinig voor een conclusie. Opnieuw vergelijken met meer beoordeelde signalen (bijv. alle 36 signalen mogelijk verhard: 22 "begroeiing aanwezig", 14 "geen begroeiing").
- Hoogte zegt niet of iets groen is (schuur, muur, auto tellen ook mee).

## Ronde 4 (30-11-2026): BGT zegt groen, foto zegt niet groen

**Handmatige beoordeling.** De 12 meldingen "groen afgenomen" bleken geen echte BGT-mutaties: het ging om snoei, seizoen en schaduw, en het vlak is nog steeds groen. X-0001 (doolhofhaag gesnoeid) is nagekeken en is geen BGT-mutatie. We zoeken alleen vlakken die in de BGT groen zijn, maar op de luchtfoto niet meer groen (verhard of kaal).

**Wat is aangepast**
- **Groen afgenomen** heeft ernst **info** (was midden). Het blijft een signaal (ID's gelijk), maar telt niet meer als melding en draagt niet meer bij aan de score van een vlak. Aangepast in `groensignaal.py` (`TYPEN_VERSCHIL`) en `typen_verschil_algemeen.json`.
- **Mogelijk verhard of kaal** telt alleen als melding als het vlak in de BGT groen is: status "bestaand" en een `fysiek_voorkomen` uit `drempels.json` → `mogelijk_verhard.bgt_groen_klassen`. Groen: groenvoorziening, grasland agrarisch, grasland overig, loofbos, gemengd bos, naaldbos, heide, struiken, houtwal, moeras, rietland, kwelder, fruitteelt, boomteelt. Niet groen: bouwland, duin. Dit zit in de meldingszeef, niet in de signaalzeef, zodat ID's gelijk blijven. Op de werkset zijn alle 824 vlakken groen; dit filter haalt er nu dus niets uit.
- **Nieuw informatieveld** bij mogelijk verhard: `eerder_groen` ("ja" / "nee" / "onduidelijk" / "geen waarde"), met `eerder_groen_jaar` (2024, `mogelijk_verhard.eerder_jaar`) en `eerder_groen_reden`. Was het vlak in 2024 groen volgens ExG én NDVI, met de bestaande drempels `HOOG_AANDEEL` en `LAAG_AANDEEL`? Telt niet mee voor de melding. Ook `bgt_groen` (ja/nee).
- Dashboard: "Eerder groen (2024)" in het detailpaneel. Het OpenCV-oordeel en het OpenCV-vinkje zijn ongewijzigd.
- `drempels.json`: de onderbouwing van `VERANDERING_DREMPEL` 0,40 vermeldt dat die niet meer geldt. De waarde is niet aangepast.
- Er zijn geen drempels verschoven. Alle 353 signalen houden hun ID, type, lokaal_id, toelichting en geometrie (gecontroleerd tegen ronde 3). Alleen de ernst van de 65 groen-afgenomen-signalen in de bestanden is veranderd (midden → info).

**Resultaat: 24 → 11 meldingen** (353 signalen). Alle 11 zijn mogelijk verhard of kaal. Met het filter "Alleen meldingen die OpenCV bevestigt" blijven het er ook 11. Weggevallen: 12 × groen afgenomen (nu info) en M-0005 (plus-kenmerk onbekend), dat alleen meetelde via X-0001 op hetzelfde vlak. Van de 11 was het vlak in 2024 bij 8 ook al niet groen, bij 1 wel (G-0020), en bij 2 is het onduidelijk.

**X-0008** (terrein heringericht) is geen melding meer. Het blijft een signaal groen afgenomen (info), en op zijn vlak ligt geen signaal mogelijk verhard.

**Open punten**
- De onderbouwing van `VERANDERING_DREMPEL` (0,40) geldt niet meer. De waarde bepaalt nu alleen welke signalen groen afgenomen/toegenomen er zijn. Opnieuw kiezen of het type helemaal laten vallen, op basis van beoordelingen.
- Een echte omvorming van groen naar verharding die al vóór 2024 bestond, wordt wel gevonden (8 van de 11 zijn al in 2024 niet groen). Een recente omvorming (zoals G-0020) wordt alleen gevonden als 2026 ook echt niet groen is.
- De lijst met groene BGT-klassen (`bgt_groen_klassen`) laten bevestigen door de gemeente, vooral bouwland, duin, moeras en kwelder.
- De 11 meldingen nog handmatig beoordelen in het dashboard.

## Ronde 3 (30-11-2026): OpenCV-oordeel per groensignaal (beta)

**Wat is toegevoegd**
- Veld `opencv_oordeel` (met `opencv_reden`) bij elk signaal van mogelijk verhard of kaal, groen afgenomen, groen toegenomen en groensignaal tegenstrijdig. De waarden zijn "bevestigd", "oneens" of "geen waarde"; bij tegenstrijdig "eens met ExG", "eens met NDVI" of "geen van beide". Andere soorten krijgen "n.v.t.". OpenCV gebruikt dezelfde signaaldrempels uit `drempels.json` als ExG en NDVI (`LAAG_AANDEEL`, `HOOG_AANDEEL`, `VERANDERING_DREMPEL`). Bij de jaarvergelijking gebruikt OpenCV ook dezelfde correctie per soort groen (nieuwe CSV-kolommen `ocv_stijging_klasse`, `ocv_aandeel_verwacht_<jaar>` en `ocv_afwijking`).
- `metadata.opencv_oordeel` in de samengevoegde bestanden: telling per soort, voor meldingen en voor signalen.
- Dashboard: het oordeel staat in het detailpaneel, en er is een vinkje "Alleen meldingen die OpenCV bevestigt (beta)", standaard uit.

**Resultaat:** `telt_als_melding` is ongewijzigd: 24 meldingen (353 signalen), dezelfde ID's. Van de 24 meldingen zijn er 16 bevestigd (mogelijk verhard 11 van 11, groen afgenomen 5 van 12), 7 oneens (allemaal groen afgenomen) en 1 n.v.t. (plus-kenmerk onbekend). X-0001 is bevestigd, X-0008 is oneens.

**Keuze: geen "2 van 3".** OpenCV stemt niet mee over wat een melding is. OpenCV en ExG gebruiken allebei de kleur van dezelfde RGB-foto (niet onafhankelijk), OpenCV is niet gevalideerd op de PDOK-foto's, en de meldingen en ID's uit ronde 1 blijven de basis voor beoordeling en eindtoets. Zie de README.

**Open punten**
- Bij groen afgenomen is OpenCV het bij 7 van de 12 meldingen oneens, ook bij X-0008 (bij nakijken een echte verandering). Of OpenCV hier iets toevoegt, moet blijken uit de beoordelingen in het dashboard.
- Het oordeel gebruikt de signaaldrempels. Met de strengere `LAAG_AANDEEL` van de meldingszeef (0,10) zouden 10 van de 11 verhard-meldingen bevestigd zijn (G-0007 heeft 14% OpenCV-groen).

## Ronde 2 (30-11-2026): OpenCV-groenherkenning per BGT-vlak

**Wat is toegevoegd.** De groenherkenning uit DMG 1/2 (`groen_verandering.py` en `dmg2_vlekken.py`: HSV-grenzen 30–95 / 25–255 / 20–255, opening 3×3) is gekoppeld aan `groensignaal.py`, als extra informatie naast ExG en NDVI.

- `groen_opencv.py`: het groenmasker (`maak_groenmasker`) en het schaduwfilter van DMG 2 (`maak_lichtmasker`). OpenCV leest foto's als BGR, rasterio als RGB; de functie zet dat om, zodat elke pixel dezelfde HSV-waarde krijgt als in het DMG-script (getest: pixel voor pixel gelijk).
- `groensignaal.py --opencv`: per BGT-vlak het aandeel OpenCV-groen in de CSV (`ocv_aandeel`; bij `--vergelijk` per jaar plus het verschil). Het masker wordt over de hele foto gemaakt en daarna per vlak geteld, met precies dezelfde pixels als ExG en NDVI.
- Schaduwfilter (alleen bij `--vergelijk` met `--opencv`): pixels die in een van beide jaren donker zijn (V < 60) tellen niet mee. Aan/uit in `drempels.json` (`opencv.schaduwfilter`, `opencv.schaduw_v`). Extra kolom `ocv_schaduw_weggelaten`.
- `bouw_dashboard.py` draait de OpenCV-herkenning standaard mee (`--zonder-opencv` om hem over te slaan).

**Geen invloed op de meldingen.** OpenCV verandert niets aan de meldingsbestanden: met en zonder OpenCV zijn alle meldingsbestanden gelijk (24 meldingen, 353 signalen).

**OpenCV nu zichtbaar in het dashboard.** Eerst stonden de OpenCV-waarden alleen in de CSV's in `data/`, die het dashboard niet leest. Nu:
- `maak_opencv_laag.py` (nieuwe stap in `bouw_dashboard.py`) zet ze om naar `dashboard/opencv_vlakken.json` (jaarpaar 2024–2026, instelbaar met `opencv.kaart_jaren`).
- Kaartlaag "Groen volgens OpenCV (beta)", standaard uit, gekleurd op afname / gelijk / toename (grens 10 procentpunt, `opencv.kaart_verandering`), met legenda en de tekst "OpenCV is extra informatie (beta) en telt niet mee voor de meldingen."
- Detailpaneel en pop-up: OpenCV-groen in beide jaren, de verandering, en ExG/NDVI ter vergelijking; "geen OpenCV-waarde" in plaats van 0.
- Getest: meldingen exact gelijk aan de vorige versie (24/353, zelfde ID's), geen fouten in de console met de laag aan en uit.

**Open punten**
- De grens V = 60 komt uit de DMG-foto's. Op de PDOK-foto's valt bij 2023–2024 en 2024–2026 24–28% van het gebied weg als schaduw (2025–2026: 11%), vooral door de donkere opname van 2024. Mogelijk te streng; nakijken.
- De opening van 3×3 is op 0,25 m-pixels ongeveer 75×75 cm. Bij kleine vlakken kan dat echt groen weghalen.
- De grens van 10 procentpunt voor de kaartkleur is een weergavekeuze; waarom precies 10: navragen.
- 19 vlakken liggen volgens het schaduwfilter helemaal in de schaduw en hebben daarom geen OpenCV-waarde.

## Ronde 1 (26-11-2026): minder, maar betere meldingen

**Feedback van de opdrachtgever (Gemeente IJsselstein):** het dashboard gaf te snel een melding. Er moet alleen een melding komen als er echt iets mis is.

**Wat is aangepast**
- **Drempels op één plek:** alle drempels staan in `drempels.json`, met per drempel een onderbouwing. Per keer te overschrijven met `--drempel NAAM=WAARDE` in alle scripts (`maak_meldingen.py`, `groensignaal.py`, `voeg_samen.py`, `bouw_dashboard.py`).
- **Twee zeven:** "signaal" (de oude, ruime drempels) bepaalt wat er in de bestanden komt en daarmee de ID's; "melding" (strenger) bepaalt wat als melding meetelt. Strenger: `KLEIN_M2` 5 → 2, `LAAG_AANDEEL` 0,20 → 0,10, `MIN_PIXELS` 16 → 64. Gelijk gebleven: `OVERLAP_M2` 0,01, `HOOG_AANDEEL` 0,50, `MIN_DEKKING` 0,80, `VERANDERING_DREMPEL` 0,40.
- **Score per BGT-vlak (regel B):** gewichten hoog 3, midden 2, laag 1, info 0. Een signaal telt als melding vanaf score 2 op zijn vlak, berekend over alle meldingsbestanden samen. Info telt standaard niet mee (`--info-telt-mee` om dat wel te doen).
- **Groen afgenomen** heeft nu ernst midden (was laag).
- **Alles blijft in het bestand:** elk signaal heeft `haalt_meldingsdrempels`, `reden_drempels`, `score_vlak`, `telt_als_melding` en `reden_melding`. ID's, type, lokaal_id, toelichting en geometrie zijn ongewijzigd.
- **Dashboard:** vinkje "Ook signalen tonen die niet als melding tellen" (standaard uit), per soort "meldingen (signalen)", en in het detailpaneel of een signaal meetelt, waarom, en de score van het vlak.
- **`bouw_dashboard.py`:** zet bestaande uitvoer in `oud/<tijdstempel>/` en draait daarna de hele keten.
- `requirements.txt`: numpy, rasterio en opencv-python toegevoegd.

**Resultaat:** 353 signalen → **24 meldingen** (plus-kenmerk onbekend 1, mogelijk verhard of kaal 11, groen afgenomen 12; alle andere soorten 0). Zie de README voor de lijst.

**Keuzes**
- **Score per BGT-vlak (regel B).** De score wordt per BGT-vlak opgeteld over alle signalen die de meldingsdrempels halen. Zo telt één los laag-signaal (bijvoorbeeld plus-kenmerk onbekend) niet, maar wel als er op hetzelfde vlak nog iets anders aan de hand is.
- **`VERANDERING_DREMPEL` 0,40 in plaats van 0,50.** Bij 0,50 vielen twee nagekeken echte veranderingen weg: X-0001 (doolhofhaag gesnoeid) en X-0008 (terrein heringericht). Dit berust op een klein aantal nagekeken meldingen. X-0001 en X-0008 tellen niet mee in de eindtoets, omdat ze gebruikt zijn om de drempel te kiezen.
- **ID's gelijk gebleven.** De strenge zeef haalt niets uit het bestand, maar zet alleen `telt_als_melding`. Daardoor blijven bestaande beoordelingen in de browser (die aan het ID hangen) geldig.

**Open punten**
- `VERANDERING_DREMPEL` opnieuw bekijken als er beoordelingen uit het dashboard zijn.
- Waarom precies `KLEIN_M2` = 2 en `MIN_PIXELS` = 64: vastgelegd in ronde 1; de onderbouwing per waarde navragen bij het team (zie `drempels.json`).
- Groen toegenomen (info) telt niet als melding, maar blijft als signaal te beoordelen, zodat beide richtingen van DM-02 toetsbaar blijven.
