# BGT-meldingen dashboard Gemeente IJsselstein

Auteur: Thijs Sonnega (OpenCV-groenherkenning: Nick Melieste)

## 1. Context van het project

Voor Gemeente IJsselstein werken we aan een analysepipeline waarmee veranderingen in de gemeente automatisch gesignaleerd kunnen worden. De gemeente gebruikt de Basisregistratie Grootschalige Topografie (BGT). Daarin staan onder andere wegen, gebouwen en begroeide terreindelen geregistreerd.

Door veranderingen in het gebied kan de registratie afwijken van de werkelijke situatie. Met luchtfoto's willen we die verschillen sneller vinden. De focus ligt voorlopig op groen.

## 2. Doel van dit onderdeel

Dit dashboard laat op een kaart zien waar de BGT waarschijnlijk niet meer klopt. Een melding betekent: **de BGT zegt dat een vlak groen is, maar op de luchtfoto van 2026 is het niet meer groen** (verhard of kaal).

Het dashboard past de BGT niet zelf aan. Een medewerker van de gemeente bekijkt elke melding en beoordeelt of de registratie echt aangepast moet worden.

## 3. Werking van het dashboard

Het dashboard werkt in drie stappen:

1. **Controleren.** De scripts bekijken alle 824 begroeide terreindelen in het testgebied. Ze controleren de BGT-gegevens zelf (bijvoorbeeld overlap en lege velden) en meten per vlak hoeveel groen er op de luchtfoto te zien is.
2. **Signalen en meldingen.** Alles wat de controles vinden is een *signaal* (353 in totaal). Alleen signalen die echt iets betekenen tellen als *melding* (8 in het testgebied, 240 in de hele gemeente). Dat wordt bepaald met strengere drempels, een score per BGT-vlak en (sinds ronde 9) een infraroodcheck.

**Wat het dashboard toont (sinds ronde 10).** Om het overzichtelijk te houden toont het dashboard alleen **mogelijk verhard of kaal**, **plus-kenmerk onbekend** en **klein vlak** (145 signalen in het testgebied). Sinds ronde 13 zijn de laatste twee alleen informatie: ze tellen niet als melding en niet in de score, en je ziet ze met "Ook signalen tonen" (instelling `score.telt_niet_mee` in `drempels.json`). Vijf soorten worden niet getoond, ook niet met "Ook signalen tonen": groen afgenomen, groen toegenomen, groensignaal tegenstrijdig, randobject en ingesloten open ruimte. Ze blijven in de data staan en worden nog steeds berekend; welke soorten verborgen zijn, staat met onderbouwing in `drempels.json` (deel "dashboard", `verbergen_in_dashboard`). De zes **controles op de BGT-gegevens** (ongeldige geometrie, overlap, dubbele geometrie, dubbel lokaal_id, leeg basisveld, waarde buiten domein) staan in het filterpaneel in een eigen, ingeklapt blok. Vindt een van die controles iets, dan klapt het blok open en staat er bovenaan een rode waarschuwing.
3. **Beoordelen.** In het dashboard staan de meldingen op de luchtfoto. Per melding kies je terecht, onterecht of onzeker en schrijf je een notitie. De beoordelingen kun je exporteren.

Groen wordt gemeten op twee manieren:
- **ExG**: groen herkennen op de gewone kleurenfoto (RGB).
- **NDVI**: levend groen herkennen op de infraroodfoto.

Een vlak krijgt alleen een melding als **beide** minder dan 10% groen meten. Zo geeft een schaduw of een rare kleur niet meteen een melding. Het vlak moet ook groot genoeg zijn (minstens 4 m²) en grotendeels op de foto staan.

**Infraroodcheck (sinds ronde 9, 10-12-2026).** Volgens de opdrachtgever is een vlak begroeid als het rood terugkomt op infrarood, ook als het op de kleurenfoto niet groen lijkt (droog gras, struiken, bomen zonder volledig blad). Daarom telt een melding "mogelijk verhard of kaal" niet als de **mediaan NDVI 2026** van het vlak boven **0,10** ligt. Het signaal blijft in de data, met als reden "begroeid volgens infrarood (mediaan NDVI x,xx)". Uitzondering: ligt meer dan de helft van het vlak in de schaduw (bestaand schaduwfilter, helderheid V < 60), dan geldt de check niet, omdat NDVI in schaduw onbetrouwbaar is. De melding blijft dan staan met "schaduw, NDVI onbetrouwbaar". Drempels: `NDVI_MEDIAAN_MAX` en `SCHADUW_MAX_AANDEEL` in `drempels.json` (deel "melding").

**Let op bij een nieuwe luchtfoto:** de grens van 0,10 is bepaald op de infraroodfoto van 2026. Bekende verharding in het testgebied heeft op die foto een NDVI van 0,03 tot 0,27 en op de foto van 2025 ongeveer -0,1. Bepaal en toets de grens dus opnieuw als er een nieuwe foto komt.

Daarnaast toont het dashboard extra informatie die niet meetelt voor de melding:
- **OpenCV**: groenherkenning op kleur, uit het onderzoek van Nick Melieste (alleen als informatie in het detailpaneel; het filtervinkje "Alleen meldingen die OpenCV bevestigt" en de kaartlaag "Groen volgens OpenCV" zijn in ronde 10 weggehaald).
- **AHN6**: hoogtedata (Dataportaal AHN, sinds ronde 9 in plaats van AHN4), om te zien of er begroeiing met hoogte staat.

**Water (bèta, sinds ronde 14).** Met het vinkje "Water (bèta)" (standaard uit) toont het dashboard of BGT-water op de infraroodfoto's nog water lijkt. Dit is een proef. Het telt niet mee als melding en niet in de score, en de oordelen worden apart bewaard en geëxporteerd. Het gaat om de waterdelen van de gemeente zelf (zonder droge sloten) en die van 5 m of breder van andere bronhouders: 231 vlakken, waarvan 93 water, 59 lijkt geen water en 79 niet te beoordelen. **"Lijkt geen water" is nu vaak onterecht, ook bij breed water** (zie [CHANGELOG.md](CHANGELOG.md), ronde 14). Gebruik het dus alleen om te kijken, niet om de BGT aan te passen. De proef en de regels staan in [proef_water/verslag_testgebied.md](proef_water/verslag_testgebied.md) en `proef_water/grenzen_water.json`.

**Score per BGT-vlak.** Elk signaal heeft een ernst. Hoog telt voor 3 punten, midden voor 2, laag voor 1 en info voor 0. Een signaal telt als melding als het zelf de strengere drempels haalt, geen info is, en zijn vlak samen minimaal 2 punten haalt. Eén los laag-signaal geeft dus geen melding.

## 4. Onderzoek en resultaten

De eerste versie gaf 353 meldingen. De opdrachtgever vond dat te veel: er moet alleen een melding komen als er echt iets mis is. Daarom is het dashboard in negen rondes aangepast. Alle wijzigingen staan in [CHANGELOG.md](CHANGELOG.md).

| Versie | Meldingen | Onterecht |
|---|---|---|
| Eerste versie (12-11-2026) | 353 | niet beoordeeld |
| Ronde 1 tot 3 | 24 | 73,9% (17 van 23 beoordeeld) |
| Ronde 4 tot 8 | 11 | 54,5% (6 van 11) |
| Nu (sinds ronde 9, infraroodcheck) | 8 | 37,5% (3 van 8) |

Op 7 december 2026 zijn alle 11 meldingen en de 13 signalen "groen afgenomen" met de hand beoordeeld. Op 10 december zijn daar 39 meldingen uit een steekproef van het gemeentedashboard bij gekomen (16 terecht, 19 onterecht, 4 onzeker). Op alle 50 samen daalt het aandeel onterecht met de infraroodcheck van 54,3% naar 32,1% (9 van 28 beoordeelde meldingen die overblijven, onzeker niet meegeteld). Twee terechte meldingen vallen daarbij weg (G-0433, een stoep naast een haag, en G-0664, asfalt in schaduw). De eis van de opdrachtgever is maximaal ongeveer 10% onterechte meldingen. Die wordt nog niet gehaald.

Oorzaken van de 6 onterechte meldingen in het testgebied (vóór ronde 9):

| Oorzaak | Aantal |
|---|---|
| Vlak is nog groen of begroeid, maar de foto toont vrijwel geen groen | 3 |
| Dak over het vlak door een schuine foto | 1 |
| Smalle strook gras, op de foto nauwelijks te zien | 1 |
| Witte boom | 1 |

Om het beter te krijgen zijn zes proeven gedaan. Alleen de infraroodcheck (NDVI) verlaagde het aandeel onterechte meldingen en is ingevoerd:

| Proef | Uitkomst | Besluit |
|---|---|---|
| OpenCV als bevestiging | Bevestigt alle 11 meldingen, ook de onterechte | Alleen informatie |
| AHN-hoogte (AHN4) | Haalt 3 terechte meldingen weg en maar 1 onterechte | Alleen informatie |
| Scherpere luchtfoto (8 cm) | Precies dezelfde 11 meldingen | Niet ingevoerd |
| Gedeeltelijke verharding | 7 tot 30 extra meldingen; van de extra die al beoordeeld zijn, is op één na alles onterecht | Niet ingevoerd |
| AHN6 (recentere hoogte, ronde 8) | Haalt 2 terechte en 2 onterechte meldingen weg (11 meldingen); op 50: 5 terechte en 7 onterechte | Alleen informatie (AHN6 in plaats van AHN4) |
| NDVI 2026 en groen in 2025 (ronde 8) | Mediaan NDVI > 0,10 haalt op 50 beoordeelde meldingen 16 van 25 onterechte en 2 van 21 terechte weg | **Ingevoerd in ronde 9** (infraroodcheck) |

De volledige onderbouwing staat in het toetsrapport, in [docs/proef_ahn6.md](docs/proef_ahn6.md) en [docs/proef_ndvi_meerjaren.md](docs/proef_ndvi_meerjaren.md).

## 5. Bestanden en projectstructuur

| Bestand of map | Functie |
|---|---|
| `bouw_dashboard.py` | Bouwt alles in één keer opnieuw. Begin hier. |
| `maak_meldingen.py` | Controleert de BGT-gegevens zelf (overlap, lege velden, kleine vlakken). |
| `groensignaal.py` | Meet per vlak het groen op de luchtfoto (ExG en NDVI) en vergelijkt jaren. |
| `groen_opencv.py` | Groenherkenning met OpenCV (uit het onderzoek van Nick Melieste). |
| `maak_opencv_laag.py` | Maakt `opencv_vlakken.json`: de OpenCV-waarden per vlak die het detailpaneel toont (sinds ronde 10 geen kaartlaag meer). |
| `download_ahn.py` | Haalt AHN-hoogtedata op: AHN4 bij PDOK, of met `--ahn-bron dataportaal` AHN6-kaartbladen uit `ahn6_dsm.txt` en `ahn6_dtm.txt` (Dataportaal AHN). |
| `voeg_samen.py` | Voegt alle signalen samen en bepaalt welke als melding tellen. |
| `vergelijk_ahn.py` | Zet de beoordelingen naast het AHN-oordeel. |
| `toets_beoordelingen.py` | Toetst de infraroodcheck op alle beoordelingen (aandeel onterecht voor en na). |
| `meetronde_gemeente.py` | Draait de keten voor de hele gemeente (uitvoer in `uitvoer_gemeente/`). |
| `proef_ndvi_meerjaren.py`, `proef_ndvi_steekproef.py`, `vergelijk_ahn_versies.py` | De proeven van ronde 8 (NDVI, groen in 2025, AHN6). |
| `drempels.json` | Alle drempels op één plek, met onderbouwing. |
| `drempels.py` | Leest de drempels in voor alle scripts. |
| `typen_verschil_algemeen.json` | Algemene uitleg bij de signalen groen afgenomen en groen toegenomen. |
| `requirements.txt` | De Python-libraries die nodig zijn. |
| `serve.ps1` | Start een lokale webserver voor het dashboard. |
| `dashboard/` | Het dashboard zelf (`index.html`) en de bestanden die het laadt. |
| `data/` | De BGT-werkset, de luchtfoto's, de groenmeting per vlak (CSV) en de beoordelingen. De AHN-bestanden (`data/ahn/`, `data/ahn6/`) staan niet in git. |
| `proef_water/` | De waterproef en de bètalaag: vaste grenzen, scripts, verslag en tabellen. Schrijft `water_beta.geojson` in beide dashboards. |
| `docs/` | Verslagen van de meetronde voor de hele gemeente en van de proeven. |
| `uitleg_*.md` | Uitleg van de drie hoofdscripts: `maak_meldingen.py`, `groensignaal.py` en `voeg_samen.py`. |
| `CHANGELOG.md` | Wat er per ronde is veranderd en waarom. |
| `oud/` | Vorige uitvoer, wordt automatisch gemaakt. Staat niet in git. |

Alle technische details (drempels, soorten signalen, OpenCV, AHN, luchtfoto's) staan in de [vorige versie van deze README](https://github.com/thijssonnega/bgt-dashboard/blob/b00ca95/docs/README_technisch.md). Die staat niet meer in de map, maar nog wel in de geschiedenis van GitHub.

## 6. Benodigde software en uitvoeren

Gebruikt: Python 3.12 of hoger, Visual Studio Code en een webbrowser. De luchtfoto's, de BGT en de AHN komen van PDOK.

Libraries (staan in `requirements.txt`): shapely, pyproj, numpy, rasterio en opencv-python. De vaste versies daarin werken pas vanaf Python 3.12. Het dashboard gebruikt Leaflet; dat zit al in de map `dashboard/lib/`.

**Dashboard openen:**
1. Open de projectmap in Visual Studio Code.
2. Open een terminal in de projectmap.
3. Start de webserver:
   ```
   powershell -ExecutionPolicy Bypass -File serve.ps1 -Port 8000
   ```
   Zonder PowerShell kan het ook met Python: `cd dashboard` en daarna `python -m http.server 8000`.
4. Ga in je browser naar http://localhost:8000.

Dubbelklikken op `index.html` werkt niet, omdat de pagina bestanden ophaalt.

**Alles opnieuw bouwen:**
```
pip install -r requirements.txt
python bouw_dashboard.py --ahn-bron dataportaal
```
Met `--ahn-bron dataportaal` gebruikt het dashboard AHN6 (zoals de huidige uitvoer); zonder die optie AHN4 van PDOK. De meldingen zijn in beide gevallen gelijk, want AHN is alleen informatie. De hele gemeente: `python meetronde_gemeente.py --ahn-bron dataportaal --niet-meten`. De oude uitvoer wordt eerst in `oud/` gezet. Ontbrekende luchtfoto's en AHN-bestanden worden gedownload; daarvoor is internet nodig.

**Bètalaag water opnieuw maken** (los van de rest; downloads komen buiten de repo in `~/bgt_water_data` of `WATER_DATA`):
```
cd proef_water
python haal_gemeente.py
python meet_gemeente.py
```
Dit heeft ook `scipy` nodig (`pip install scipy`).

**In het dashboard:**
- Standaard zie je alleen de 8 meldingen. Met het vinkje "Ook signalen tonen die niet als melding tellen" zie je de 145 signalen van de getoonde soorten, ook de meldingen die door de infraroodcheck zijn vervallen. De verborgen soorten (zie hoofdstuk 3) tellen niet mee in de lijst, de voortgang en de aantallen per soort.
- Meldingen en signalen worden altijd alleen omlijnd getekend (geen vulling), zodat de luchtfoto eronder zichtbaar blijft. Je kunt binnen de omlijning klikken.
- De controles op de BGT-gegevens staan onder "Controles op BGT-gegevens" in het filterpaneel. Staat er bovenaan een rode waarschuwing, dan heeft een van die controles iets gevonden.
- Klik op een melding voor de details: waarom hij meetelt, de score van het vlak, bij "mogelijk verhard of kaal" de mediaan NDVI 2026 en het aandeel schaduw, en de OpenCV- en AHN6-informatie.
- Beoordelingen worden alleen in je eigen browser bewaard. **Exporteer ze** (onderaan, als CSV of JSON) voordat je de browser of computer wisselt. Met de knop "Importeren" zet je een JSON- of CSV-export terug. Een CSV wordt gekoppeld op soort en lokaal_id; rijen zonder lokaal_id worden overgeslagen. Het testgebied en de gemeente bewaren hun beoordelingen apart (sinds ronde 11). Staan er nog beoordelingen van daarvoor in je browser, dan verschijnt onderaan de knop "Eerdere beoordelingen overnemen". Een beoordeling hoort bij het vlak (soort en lokaal_id), niet bij het meldingsnummer: verschuiven de nummers na opnieuw draaien, dan gaat hij mee (sinds ronde 12).

**Drempels aanpassen:** pas alleen het deel "melding" in `drempels.json` aan als je meer of minder meldingen wilt. Het deel "signaal" bepaalt de ID's; als je dat verandert, kloppen oude beoordelingen niet meer. Eén keer iets uitproberen zonder het bestand te veranderen kan met `python bouw_dashboard.py --drempel NAAM=WAARDE`.

## 7. Gebruik van AI

Tijdens dit onderdeel heb ik Claude (Anthropic) gebruikt als hulpmiddel. AI is onder andere ingezet voor:
- Het schrijven en aanpassen van de Python-code en het dashboard, via Claude Code.
- Het doorrekenen van de proeven (OpenCV, AHN, HR-luchtfoto, gedeeltelijke verharding).
- Het schrijven van de CHANGELOG en een deel van deze README.

Zelf heb ik de volgende werkzaamheden uitgevoerd:
- De feedback van de opdrachtgever vertaald naar wat een melding moet zijn.
- Bepaald welke aanpassingen wel en niet zijn doorgevoerd, zoals groen afgenomen niet meer laten meetellen, geen 2-van-3-regel, en AHN en OpenCV alleen als informatie.
- Alle 11 meldingen en 13 signalen groen afgenomen met de hand beoordeeld op de luchtfoto, met notities.
- De uitkomsten van Claude Code gecontroleerd, zoals de aantallen per soort en of de ID's gelijk bleven.
- Afgesproken dat de drempels niet worden aangepast tot de uitkomst mooi is.

AI deed dus het uitvoerende werk: code schrijven en rekenen. Welke keuzes er zijn gemaakt, heb ik bepaald, en de uitkomsten heb ik zelf gecontroleerd.

De groenmeting zelf (ExG, NDVI en OpenCV) werkt met vaste reken- en kleurregels en gebruikt geen getraind AI-model.

## 8. Beperkingen en vervolg

De beoordeling is klein: 50 meldingen (11 testgebied, 39 steekproef gemeente), beoordeeld door één persoon. Eén melding meer of minder verschuift het percentage met ongeveer 2 tot 3 procentpunt. De infraroodcheck is getoetst op dezelfde 50 meldingen waarop de drempel is gekozen (uit de vooraf vastgestelde waarden 0,10 / 0,12 / 0,15); een nieuwe, onafhankelijke steekproef is nodig om het effect te bevestigen.

De luchtfoto van 2026 is genomen tussen januari en juni. Heesters kunnen dan nog kaal zijn en gras nog geel, waardoor ze minder groen lijken. Ook verschilt de bladstand per jaar (2025 zonder blad, 2026 in blad). Een schuine foto kan een dak over een groenvlak laten vallen, en zichtbaar groen is niet altijd hetzelfde als een begroeid terreindeel in de BGT. Een boomkroon kan bijvoorbeeld boven een weg hangen.

Vlakken die maar voor een deel niet groen meer zijn, worden nu gemist (bijvoorbeeld X-0012, een speelplek onder bomen).

Mogelijke vervolgstappen:
- AHN6 wordt sinds ronde 9 getoond (informatie). Twee kaartbladen in het zuidwesten van de gemeente (128000_445000 en 128000_446000) staan niet in de AHN6-lijsten; daar is geen AHN6.
- De schaduwuitzondering grijpt nu nergens in (geen enkel vlak heeft meer dan 50% schaduw volgens V < 60). G-0664 (asfalt in schaduw) meet 1% schaduw en valt dus toch weg. Nagaan of het schaduwfilter deze schaduw mist.
- Een luchtfoto zonder scheefstand (true ortho) gebruiken.
- Een kenmerk zoeken dat bestrating van snoei onderscheidt, bijvoorbeeld de kleur van de kale plek (grijs tegenover bruin).
- Meer meldingen laten beoordelen door de gemeente, via het dashboard.

## 9. Bronnen

- PDOK: luchtfoto's (Beeldmateriaal Nederland), BGT en AHN4
- Dataportaal AHN en Beeldmateriaal: AHN6-kaartbladen (0,5 m)
- Leaflet (kaartweergave)
- OpenCV
- Technische verkenning groenherkenning Nick Melieste, 10 november 2026
- Data quality rapport Thijs Sonnega, 28 en 29 oktober 2026
- Toetsrapport BGT-meldingen dashboard Thijs Sonnega, 7 december 2026
