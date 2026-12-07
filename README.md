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
2. **Signalen en meldingen.** Alles wat de controles vinden is een *signaal* (353 in totaal). Alleen signalen die echt iets betekenen tellen als *melding* (11). Dat wordt bepaald met strengere drempels en een score per BGT-vlak.
3. **Beoordelen.** In het dashboard staan de meldingen op de luchtfoto. Per melding kies je terecht, onterecht of onzeker en schrijf je een notitie. De beoordelingen kun je exporteren.

Groen wordt gemeten op twee manieren:
- **ExG**: groen herkennen op de gewone kleurenfoto (RGB).
- **NDVI**: levend groen herkennen op de infraroodfoto.

Een vlak krijgt alleen een melding als **beide** minder dan 10% groen meten. Zo geeft een schaduw of een rare kleur niet meteen een melding. Het vlak moet ook groot genoeg zijn (minstens 4 m²) en grotendeels op de foto staan.

Daarnaast toont het dashboard extra informatie die niet meetelt voor de melding:
- **OpenCV**: groenherkenning op kleur, uit het onderzoek van Nick Melieste.
- **AHN**: hoogtedata, om te zien of er begroeiing met hoogte staat.

**Score per BGT-vlak.** Elk signaal heeft een ernst. Hoog telt voor 3 punten, midden voor 2, laag voor 1 en info voor 0. Een signaal telt als melding als het zelf de strengere drempels haalt, geen info is, en zijn vlak samen minimaal 2 punten haalt. Eén los laag-signaal geeft dus geen melding.

## 4. Onderzoek en resultaten

De eerste versie gaf 353 meldingen. De opdrachtgever vond dat te veel: er moet alleen een melding komen als er echt iets mis is. Daarom is het dashboard in zeven rondes aangepast. Alle wijzigingen staan in [CHANGELOG.md](CHANGELOG.md).

| Versie | Meldingen | Onterecht |
|---|---|---|
| Eerste versie (12-11-2026) | 353 | niet beoordeeld |
| Ronde 1 tot 3 | 24 | 73,9% (17 van 23 beoordeeld) |
| Nu (sinds ronde 4) | 11 | 54,5% (6 van 11) |

Op 7 december 2026 zijn alle 11 meldingen en de 13 signalen "groen afgenomen" met de hand beoordeeld. De eis van de opdrachtgever is maximaal ongeveer 10% onterechte meldingen. Die wordt nog niet gehaald.

Oorzaken van de 6 onterechte meldingen:

| Oorzaak | Aantal |
|---|---|
| Vlak is nog groen of begroeid, maar de foto toont vrijwel geen groen | 3 |
| Dak over het vlak door een schuine foto | 1 |
| Smalle strook gras, op de foto nauwelijks te zien | 1 |
| Witte boom | 1 |

Om het beter te krijgen zijn vier proeven gedaan. Geen ervan verlaagde het aandeel onterechte meldingen:

| Proef | Uitkomst | Besluit |
|---|---|---|
| OpenCV als bevestiging | Bevestigt alle 11 meldingen, ook de onterechte | Alleen informatie |
| AHN-hoogte (AHN4) | Haalt 3 terechte meldingen weg en maar 1 onterechte | Alleen informatie |
| Scherpere luchtfoto (8 cm) | Precies dezelfde 11 meldingen | Niet ingevoerd |
| Gedeeltelijke verharding | 7 tot 30 extra meldingen; van de extra die al beoordeeld zijn, is op één na alles onterecht | Niet ingevoerd |

De volledige onderbouwing staat in het toetsrapport en in [docs/samenvatting_sprint6.md](docs/samenvatting_sprint6.md).

## 5. Bestanden en projectstructuur

| Bestand of map | Functie |
|---|---|
| `bouw_dashboard.py` | Bouwt alles in één keer opnieuw. Begin hier. |
| `maak_meldingen.py` | Controleert de BGT-gegevens zelf (overlap, lege velden, kleine vlakken). |
| `groensignaal.py` | Meet per vlak het groen op de luchtfoto (ExG en NDVI) en vergelijkt jaren. |
| `groen_opencv.py` | Groenherkenning met OpenCV (uit het onderzoek van Nick Melieste). |
| `maak_opencv_laag.py` | Maakt de OpenCV-kaartlaag voor het dashboard. |
| `download_ahn.py` | Haalt AHN-hoogtedata op bij PDOK. |
| `voeg_samen.py` | Voegt alle signalen samen en bepaalt welke als melding tellen. |
| `vergelijk_ahn.py` | Zet de beoordelingen naast het AHN-oordeel. |
| `drempels.json` | Alle drempels op één plek, met onderbouwing. |
| `drempels.py` | Leest de drempels in voor alle scripts. |
| `typen_verschil_algemeen.json` | Algemene uitleg bij de signalen groen afgenomen en groen toegenomen. |
| `requirements.txt` | De Python-libraries die nodig zijn. |
| `serve.ps1` | Start een lokale webserver voor het dashboard. |
| `dashboard/` | Het dashboard zelf (`index.html`) en de bestanden die het laadt. |
| `data/` | De BGT-werkset, de luchtfoto's, de groenmeting per vlak (CSV) en de beoordelingen. De AHN-bestanden (`data/ahn/`) staan niet in git. |
| `docs/` | Samenvatting van sprint 6 en de technische README. |
| `uitleg_*.md` | Uitleg van de drie hoofdscripts: `maak_meldingen.py`, `groensignaal.py` en `voeg_samen.py`. |
| `CHANGELOG.md` | Wat er per ronde is veranderd en waarom. |
| `oud/` | Vorige uitvoer, wordt automatisch gemaakt. Staat niet in git. |

Alle technische details (drempels, soorten signalen, OpenCV, AHN, luchtfoto's) staan in [docs/README_technisch.md](docs/README_technisch.md), de vorige versie van deze README.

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
python bouw_dashboard.py
```
De oude uitvoer wordt eerst in `oud/` gezet. Ontbrekende luchtfoto's en AHN-bestanden worden gedownload; daarvoor is internet nodig.

**In het dashboard:**
- Standaard zie je alleen de 11 meldingen. Met het vinkje "Ook signalen tonen die niet als melding tellen" zie je alle 353 signalen.
- Klik op een melding voor de details: waarom hij meetelt, de score van het vlak, en de OpenCV- en AHN-informatie.
- Beoordelingen worden alleen in je eigen browser bewaard. **Exporteer ze** (onderaan, als CSV of JSON) voordat je de browser of computer wisselt. Met de knop "Importeren" zet je een JSON-export terug.

**Drempels aanpassen:** pas alleen het deel "melding" in `drempels.json` aan als je meer of minder meldingen wilt. Het deel "signaal" bepaalt de ID's; als je dat verandert, kloppen oude beoordelingen niet meer. Eén keer iets uitproberen zonder het bestand te veranderen kan met `python bouw_dashboard.py --drempel NAAM=WAARDE`.

## 7. Gebruik van AI

Tijdens dit onderdeel heb ik Claude (Anthropic) gebruikt als hulpmiddel. AI is onder andere ingezet voor:
- Het schrijven en aanpassen van de Python-code en het dashboard, via Claude Code.
- Het opstellen van de opdrachten (prompts) voor Claude Code.
- Het doorrekenen van de proeven (OpenCV, AHN, HR-luchtfoto, gedeeltelijke verharding).
- Het opzetten van documentatie, zoals de CHANGELOG, de samenvatting, het toetsrapport en deze README.

Zelf heb ik de volgende werkzaamheden uitgevoerd:
- De feedback van de opdrachtgever vertaald naar wat een melding moet zijn.
- Bepaald welke aanpassingen wel en niet zijn doorgevoerd, zoals groen afgenomen niet meer laten meetellen, geen 2-van-3-regel, en AHN en OpenCV alleen als informatie.
- Alle 11 meldingen en 13 signalen groen afgenomen met de hand beoordeeld op de luchtfoto, met notities.
- De uitkomsten van Claude Code gecontroleerd, zoals de aantallen per soort en of de ID's gelijk bleven.
- Afgesproken dat de drempels niet worden aangepast tot de uitkomst mooi is.

AI deed dus het uitvoerende werk: code schrijven, rekenen en teksten opstellen. Welke keuzes er zijn gemaakt, heb ik bepaald, en de uitkomsten heb ik zelf gecontroleerd.

De groenmeting zelf (ExG, NDVI en OpenCV) werkt met vaste reken- en kleurregels en gebruikt geen getraind AI-model.

## 8. Beperkingen en vervolg

De beoordeling is klein: 11 meldingen, beoordeeld door één persoon. Eén melding meer of minder verschuift het percentage met ongeveer 9 procentpunt.

De luchtfoto van 2026 is genomen tussen januari en juni. Heesters kunnen dan nog kaal zijn en gras nog geel, waardoor ze minder groen lijken. Ook verschilt de bladstand per jaar (2025 zonder blad, 2026 in blad). Een schuine foto kan een dak over een groenvlak laten vallen, en zichtbaar groen is niet altijd hetzelfde als een begroeid terreindeel in de BGT. Een boomkroon kan bijvoorbeeld boven een weg hangen.

Vlakken die maar voor een deel niet groen meer zijn, worden nu gemist (bijvoorbeeld X-0012, een speelplek onder bomen).

Mogelijke vervolgstappen:
- Hoogtedata van hetzelfde jaar als de luchtfoto gebruiken, zoals AHN6 zodra die voor IJsselstein beschikbaar is.
- Een luchtfoto zonder scheefstand (true ortho) gebruiken.
- Een kenmerk zoeken dat bestrating van snoei onderscheidt, bijvoorbeeld de kleur van de kale plek (grijs tegenover bruin).
- Meer meldingen laten beoordelen door de gemeente, via het dashboard.

## 9. Bronnen

- PDOK: luchtfoto's (Beeldmateriaal Nederland), BGT en AHN
- Leaflet (kaartweergave)
- OpenCV
- Technische verkenning groenherkenning Nick Melieste, 10 november 2026
- Data quality rapport Thijs Sonnega, 28 en 29 oktober 2026
- Toetsrapport BGT-meldingen dashboard Thijs Sonnega, 7 december 2026
