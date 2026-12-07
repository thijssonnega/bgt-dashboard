# Meetronde: de keten voor de hele gemeente IJsselstein

Stand: 07-12-2026, branch `feature/gemeente-meetronde`. Dit is een meting, geen nieuw product. De uitvoer van het testgebied (`dashboard/`, `data/`) is niet aangeraakt. Met de aangepaste code geeft de gewone keten voor het testgebied precies dezelfde meldingen, vlakken, OpenCV-laag en CSV's als eerst (gecontroleerd).

Doel:
1. criterium 4 toetsen: minimaal 1.000 BGT-objecten binnen vijf minuten verwerkt;
2. een steekproef van meldingen maken om te beoordelen;
3. zien of er buiten het testgebied andere fouten opduiken.

## Uitkomst in het kort

- **Criterium 4 wordt gehaald.** De keten verwerkt 527 objecten per minuut. 1.000 objecten kosten dus ongeveer 1,9 minuut; de eis is 200 per minuut.
  - Met alle downloads erbij zijn het er 215 per minuut (tegen 200 nodig). Dat is maar net genoeg.
  - De hele gemeente (10.582 objecten) duurt 20 minuten zonder downloads en 49 minuten met downloads.
- **Gemeente: 4.248 signalen, waarvan 463 meldingen.** Het testgebied heeft er 353 en 11.
  - 434 van de 463 meldingen zijn "mogelijk verhard of kaal".
  - Buiten het testgebied krijgt 4,3% van de vlakken die melding, binnen het testgebied 1,8%.
- **De 11 meldingen van het testgebied komen allemaal terug** (op lokaal_id). Op vlakken van het testgebied komen er 4 bij:
  - 1 randvlak dat nu helemaal op de foto staat;
  - 3 kleine vlakken waarvan de pixelwaarden net anders uitvallen door een andere indeling van de luchtfoto-aanvragen (zie "Beperkingen").
- **Geen nieuwe soorten fouten.** De zes hoog-controles (ongeldige vorm, overlap, dubbele vorm, dubbel lokaal_id, leeg veld, waarde buiten domein) vinden ook in de hele gemeente niets.
  - Wel nieuw: plus-kenmerk onbekend (24) en klein vlak (5) tellen buiten het testgebied soms mee als melding. Dat komt doordat er op hetzelfde vlak een tweede signaal ligt (score 2).
- **Het dashboard laadt nog vlot:** ongeveer 3 seconden met alle 10.582 vlakken, tegen 0,5 seconde voor het testgebied. Een oplossing is daarom niet nodig.
- **Bronhouders:** 403 van de 463 meldingen (87%) liggen op objecten van de gemeente zelf (G0353). Alleen die kan de gemeente aanpassen. De andere 60 horen bij de provincie, het waterschap, L0001 en twee buurgemeenten (zie §1).
- **Beperking:** meldingen rond de drempel kunnen omslaan door de manier waarop PDOK de foto in tegels levert (zie §8). In het testgebied gebeurde dat bij 3 kleine vlakken.
- **Steekproef:** 40 van de 448 meldingen buiten het testgebied, met vaste seed. De lijst staat in `uitvoer_gemeente/steekproef_buiten_testgebied.csv`.

## 1. Gebied en BGT

- **Gemeentegrens:** PDOK bestuurlijke gebieden (OGC API), `gemeentegebied`, `identificatie=GM0353` (IJsselstein, provincie Utrecht).
  - 21,7 km².
  - Opgehaald op 07-12-2026 en bewaard als `data_gemeente/gemeentegrens_GM0353.geojson`.
- **BGT:** PDOK BGT OGC API, `begroeidterreindeel`, `bbox` = omhullende van de grens, `limit=1000`. Alle 41 pagina's zijn afgelopen (via de `next`-links).
  - 40.400 features opgehaald, waarvan 0 dubbel door de paginering.
  - Weggelaten: 21.607 niet actueel (eind_registratie of termination_date ingevuld; dezelfde selectie als de werkset) en 8.211 die de grens niet raken.
  - **Werkset: 10.582 objecten.** 174 daarvan kruisen de grens; het hele object is meegenomen, net als in het testgebied. Alle objecten zijn polygonen en er zijn geen dubbele lokaal_id's.
  - Opgeslagen als `data_gemeente/BGT_gemeente_IJsselstein_actueel.geojson`, met de telling in `.info.json`.
  - 7 vlakken van het testgebied liggen buiten de gemeentegrens en zitten dus niet in deze set: 6 × G0344 (Utrecht) en 1 × L0001.

| Bronhouder | Objecten | Vlakken met melding mogelijk verhard | Meldingen (alle soorten) | Aandeel van alle 463 meldingen |
| --- | --- | --- | --- | --- |
| G0353 (gemeente IJsselstein) | 9.824 | 392 (4,0%) | 403 | 87,0% |
| L0001 | 481 | 14 (2,9%) | 14 | 3,0% |
| P0026 (provincie Utrecht) | 140 | 21 (15,0%) | 39 | 8,4% |
| L0002 | 61 | 0 | 0 | 0% |
| W0636 (waterschap) | 26 | 5 (19,2%) | 5 | 1,1% |
| G0331 | 24 | 1 | 1 | 0,2% |
| G0344 (Utrecht) | 14 | 1 | 1 | 0,2% |
| G0335 | 11 | 0 | 0 | 0% |
| G0356 | 1 | 0 | 0 | 0% |
| **Totaal** | **10.582** | **434** | **463** | **100%** |

"Meldingen (alle soorten)" telt ook plus-kenmerk onbekend en klein vlak. Bij de provincie zijn dat er 18 meer dan het aantal vlakken met mogelijk verhard.

Opvallend: bij de provincie (P0026) en het waterschap (W0636) krijgt een veel groter deel van de vlakken een melding dan bij de gemeente. Waarom, is niet nagekeken. Mogelijk gaat het om smalle bermen en taluds, die op een foto van 25 cm lastig te meten zijn.

**De gemeente kan alleen haar eigen objecten aanpassen.** In de BGT past elke bronhouder alleen zijn eigen objecten aan. De gemeente IJsselstein (G0353) kan dus alleen iets doen met de 403 meldingen (87%) op haar eigen objecten. De 60 meldingen (13%) op objecten van andere bronhouders zijn alleen door te geven aan die bronhouder:
- provincie Utrecht (P0026): 39;
- L0001: 14;
- waterschap (W0636): 5;
- G0331 en G0344: elk 1.

Het dashboard maakt dat onderscheid nu niet. Het veld `bronhouder` staat wel bij elke melding.

## 2. Luchtfoto's en AHN

- **Alleen wat de meldingen nodig hebben:** 2026 RGB en infrarood (de meldingen) en 2024 RGB en infrarood (eerder_groen, de X-signalen en de OpenCV-laag).
  - **Overgeslagen:** de jaarparen 2022–2023, 2023–2024 en 2025–2026. Die zitten niet in `meldingen_alle_v3.geojson` (het bestand dat het dashboard laadt). De aantallen zijn dus vergelijkbaar met de 353 / 11 van het testgebied.
- **Tegels:** hetzelfde raster van 0,25 m als in het testgebied (zelfde pixelrooster), maar per WMS-verzoek een GeoTIFF-tegel van maximaal 2000 × 2000 px, samengevoegd met een `.vrt` (zoals in de HR-proef).
  - Alleen tegels waar een BGT-vlak in ligt: 140 van de 224 per foto.
  - De grootste tegel is 10,5 MB.
- **AHN:** haalbaar. Eén aanvraag voor de hele gemeente weigert de WCS (fout 400). Per tegel van 1 × 1 km lukt het wel: 45 tegels per laag (DSM en DTM), elk tot 12,8 MB, met een `.vrt`.
  - Het is AHN4, ingewonnen 30-11-2019 t/m 25-03-2022.
  - Alleen informatie, net als in het testgebied.
- Alle downloads staan in `data_gemeente/` (4,6 GB), en die map staat in `.gitignore`.

## 3. Wat er aan de code is aangepast (alleen met `--gebied`)

Zonder de nieuwe opties werkt alles zoals voorheen.

- **`maak_meldingen.py --gebied`:** de gemeentegrens is de rand voor "randobject", in plaats van de rechthoek van het testgebied.
- **`groensignaal.py --gebied` (en `--csv`):**
  - het raster beslaat de gemeente;
  - de luchtfoto wordt als tegels met een `.vrt` opgehaald.
- **`groensignaal.py`, berekening per vlak.** De hele foto (27.226 × 31.732 px, ongeveer 2,6 GB per foto) past niet in 7,4 GB werkgeheugen. Daarom:
  - OpenCV-groen en het schaduwfilter worden per vlak berekend, op een uitsnede met 4 pixels rand. Op alle 824 vlakken van het testgebied geeft dat precies hetzelfde aandeel als de berekening over de hele foto (gecontroleerd voor 2024 en 2026).
  - De mediaan over het hele gebied (alleen informatie) wordt per strook met een histogram bepaald, afgerond op 0,0001.
  - AHN wordt per vlak uit de tegels gelezen.
- **`download_ahn.py --gebied --werkset --uitmap`:** AHN in tegels.
- **Nieuwe scripts:**
  - `meetronde_gemeente.py`: haalt alles op, draait de keten en meet de tijd;
  - `steekproef_gemeente.py`: trekt de steekproef.
- **Geen drempels aangepast.**

## 4. Looptijd

**Computer:** laptop met AMD Ryzen 3 4300U (4 kernen), 7,4 GB werkgeheugen, Windows 11, Python 3.12.10. Gegevens op de lokale schijf (OneDrive-map). Tijdens de meting draaide verder niets zwaars.

**Stappen:** precies de stappen van `bouw_dashboard.py` voor de bestanden die het dashboard laadt:
1. `maak_meldingen.py`;
2. `groensignaal.py` (2026, met 2024 voor eerder_groen en met OpenCV);
3. `groensignaal.py --vergelijk 2024 2026`;
4. `maak_opencv_laag.py`;
5. twee keer `voeg_samen.py`;
6. het dashboard kopiëren.

Gemeten met `python meetronde_gemeente.py`: de eerste keer met downloads, de tweede keer `--zonder-downloads`. Beide keren kwam er precies dezelfde uitvoer uit.

| Stap | Met downloads (s) | Zonder downloads (s) |
| --- | --- | --- |
| Download gemeentegrens | 0,2 | – |
| Download BGT (41 pagina's) | 359 | – |
| Download luchtfoto's (4 × 140 tegels) | 712 | – |
| Download AHN (2 × 45 tegels) | 258 | – |
| `maak_meldingen.py` | 20 | 19 |
| `groensignaal.py` 2026 | 626 | 396 |
| `groensignaal.py --vergelijk 2024 2026` | 979 | 787 |
| `maak_opencv_laag.py` | 0,5 | 0,4 |
| `voeg_samen.py` (2×) | 1,9 | 1,5 |
| Dashboard kopiëren | 0,1 | 0,1 |
| **Keten** | **1.628 (27 min)** | **1.204 (20 min)** |
| **Totaal** | **2.958 (49 min)** | **1.205 (20 min)** |
| Objecten per minuut (keten) | 390 | 527 |
| Objecten per minuut (totaal) | 215 | 527 |

**Criterium 4 (1.000 objecten in 5 minuten = 200 per minuut):**
- **De keten zonder downloads haalt het ruim** met 527 per minuut. De eerste, koude keer was dat 390 per minuut.
- **Met downloads haalt het net** (215 per minuut). De downloads hangen vooral af van de oppervlakte (luchtfoto's, AHN) en van PDOK (BGT: 6 minuten voor 41 pagina's), niet van het aantal objecten.
- **Kanttekening:** het tempo is gemeten op de hele gemeente en daarna omgerekend naar 1.000 objecten. Er is geen aparte run met precies 1.000 objecten gedaan.
- **Waar de tijd zit:** vrijwel alles zit in `groensignaal.py`, dat per vlak ExG, NDVI en OpenCV voor twee jaren berekent.
  - Het jaarpaar 2024–2026 rekent 2026 nog een keer uit (dat doet de keten ook in het testgebied).
  - Daarnaast zit er de mediaan over het hele gebied in.

## 5. Signalen en meldingen per soort

Signalen (meldingen). "Binnen / buiten testgebied": lokaal_id wel of niet in de werkset van het testgebied.

| Soort | Ernst | Testgebied (nu) | Gemeente | Gemeente, binnen testgebied | Gemeente, buiten testgebied |
| --- | --- | --- | --- | --- | --- |
| Hoog-controles (6 soorten) | hoog | 0 (0) | 0 (0) | 0 (0) | 0 (0) |
| Plus-kenmerk onbekend | laag | 42 (0) | 279 (24) | 37 (0) | 242 (24) |
| Klein vlak | laag | 67 (0) | 712 (5) | 67 (0) | 645 (5) |
| Randobject | info | 86 (0) | 176 (0) | 5 (0) | 171 (0) |
| Ingesloten open ruimte | info | 34 (0) | 735 (0) | 0 (0) | 735 (0) |
| Mogelijk verhard of kaal | midden | 36 (11) | 815 (434) | 36 (15) | 779 (419) |
| Groensignaal tegenstrijdig | info | 50 (0) | 971 (0) | 46 (0) | 925 (0) |
| Groen afgenomen | info | 13 (0) | 291 (0) | 16 (0) | 275 (0) |
| Groen toegenomen | info | 25 (0) | 269 (0) | 22 (0) | 247 (0) |
| **Totaal** | | **353 (11)** | **4.248 (463)** | **229 (15)** | **4.019 (448)** |

Toelichting:
- **Randobject:** in het testgebied raakten 86 vlakken de rechthoek van het testgebied. In de gemeente gaat het om de gemeentegrens, en daar raken 176 vlakken die grens.
- **Plus-kenmerk onbekend en klein vlak** tellen buiten het testgebied 29 keer als melding.
  - 19 keer ligt er op hetzelfde vlak ook een melding mogelijk verhard (score 1 + 2).
  - 5 keer liggen plus-kenmerk onbekend en klein vlak (kleiner dan 2 m²) samen op één vlak (score 1 + 1 = 2). Dat geeft samen 10 meldingen.
  - Dit volgt uit de bestaande score per BGT-vlak. In het testgebied kwam die combinatie niet voor.
- **Mogelijk verhard (434 meldingen):**
  - OpenCV bevestigt 421, oneens 13;
  - AHN: 300 geen begroeiing, 125 begroeiing aanwezig, 9 geen data;
  - eerder groen (2024): 254 nee, 140 onduidelijk, 40 ja.
- **Mogelijk verhard op een niet-groen BGT-vlak:** 4 signalen op bouwland. Die halen de meldingszeef niet (BGT-groenfilter uit ronde 4). Dit is de eerste keer dat dat filter iets tegenhoudt.

### Meldingen binnen het testgebied, op lokaal_id

Alle 11 meldingen van het testgebied zijn ook in de gemeente een melding. De ID's verschillen, omdat de nummering over de hele gemeente loopt:

| Testgebied | Gemeente | lokaal_id |
| --- | --- | --- |
| G-0007 | G-0168 | G0353.3aa107110e0d431eada657b84fd84886 |
| G-0011 | G-0222 | G0353.506926f3c6644b04ac1eb46e54d0f2b8 |
| G-0013 | G-0317 | G0353.713a4961d58849f0841120b7443b4027 |
| G-0015 | G-0332 | G0353.753ab362edd14adfae211e0ec3eda913 |
| G-0020 | G-0389 | G0353.88483ce2874349f287309e5cff69155f |
| G-0023 | G-0580 | G0353.cd94b41278e0477b95b9e94d1ec3d9f7 |
| G-0027 | G-0615 | G0353.d99f3956b9be4368b1f80e70326e40e9 |
| G-0030 | G-0635 | G0353.dfde5eda851b40e89b952d242f36a9ed |
| G-0031 | G-0640 | G0353.e0b49cb03e5d4485af0814ef03c7199b |
| G-0033 | G-0668 | G0353.e81ec60fb2ae4ace87260f124fbc0182 |
| G-0034 | G-0688 | G0353.ee0021471a8e4a5d9b71e6508cebbc8d |

Op vlakken van het testgebied komen er 4 meldingen bij:

| Gemeente | lokaal_id | In het testgebied | ExG → | NDVI → | Pixels / dekking | Oorzaak |
| --- | --- | --- | --- | --- | --- | --- |
| G-0603 | G0353.d5f25cc8b3b5432197f1f543f98c9486 | geen signaal | 5% → 2% | 4% → 6% | 250 → 1.463 px, 17% → 100% | randvlak, nu helemaal op de foto |
| G-0190 | G0353.42d670a1b34f44debed147abe609d77a | G-0008, signaal | 17% → 0% | 0% → 3% | 86 px | andere pixelwaarden |
| G-0383 | G0353.8709a685f7934b358971f548eb0d63d2 | G-0019, signaal | 0% → 0% | 16% → 9% | 68 px | andere pixelwaarden |
| G-0620 | G0353.dbc2b4b51b674518bb6e46b88d298465 | G-0028, signaal | 0% → 0% | 13% → 4% | 79 px | andere pixelwaarden |

Ook bij de signalen verschuift er iets. De info-soorten (tegenstrijdig, groen afgenomen of toegenomen) verschillen bij een handvol vlakken. Bij groen afgenomen en toegenomen komt dat ook doordat de correctie per soort groen nu over de hele gemeente wordt berekend.

## 6. Dashboard

- **Waar:** `uitvoer_gemeente/dashboard/`, een kopie van `dashboard/index.html` en `lib/`. Starten met `powershell -ExecutionPolicy Bypass -File uitvoer_gemeente/serve.ps1 -Port 8001`.
- **Wat het laadt:** ongeveer 39 MB: `bgt_vlakken.geojson` 24,7 MB, `meldingen_alle_v3.geojson` 11,9 MB en `opencv_vlakken.json` 2,4 MB. Voor het testgebied is dat 1,9 MB.
- **Laadtest:** Edge headless via het DevTools-protocol, lokaal via `serve.ps1`, elk dashboard 3 keer.

| | Testgebied | Gemeente |
| --- | --- | --- |
| Laden tot de bronregel gevuld is | 0,5–0,6 s | 2,7–3,1 s |
| Vinkje "Ook signalen tonen" (alle signalen tekenen) | 0,05 s | 0,45–0,9 s |
| Getekende vlakken en signalen (SVG) | 1.177 | 14.830 |
| JS-geheugen | 15 MB | ongeveer 220 MB |

**Oordeel: nog vlot genoeg; geen oplossing nodig.**
- Niet gemeten: schuiven en zoomen met de hand, en laden via internet. Bij 50 Mbit/s komt daar ongeveer 6 seconden downloadtijd bij.
- **Bekend probleem:** `python -m http.server` leverde op deze computer de bestanden traag en soms onvolledig, ook voor het testgebied. Met `serve.ps1` ging het goed.

## 7. Steekproef

- **Bestand:** `uitvoer_gemeente/steekproef_buiten_testgebied.csv`, gemaakt met `python steekproef_gemeente.py`.
- **Welke meldingen:** de 448 meldingen buiten het testgebied (lokaal_id niet in de werkset van het testgebied).
- **Trekking:** willekeurig, 40 stuks, seed 20261207. Twee keer draaien gaf exact hetzelfde bestand.
- **Inhoud:** 39 × mogelijk verhard of kaal en 1 × plus-kenmerk onbekend.
- **Kolommen:**
  - ID, lokaal_id, soort, BGT-klasse, oppervlakte, score;
  - OpenCV-, AHN- en eerder-groen-oordeel;
  - een punt in het vlak (lon/lat), toelichting en reden;
  - lege kolommen `status`, `notitie` en `door` voor de beoordeling.
- **Let op:** de ID's horen bij het dashboard in `uitvoer_gemeente/`, niet bij het testgebied. G-0008 in de steekproef is een ander vlak dan G-0008 in het testgebied.

## 8. Beperkingen

- **Meldingen rond de drempel kunnen omslaan door hoe PDOK de foto in tegels levert.**
  - **Hoe de foto binnenkomt:** de luchtfoto komt via de WMS als losse JPEG-tegels binnen. PDOK schaalt en comprimeert elke tegel apart.
  - **Gevolg:** dezelfde plek krijgt bij een andere tegelindeling iets andere pixelwaarden. Tussen de download van het testgebied en die van de gemeente scheelde dat gemiddeld 3 tot 6 van de 255 per pixel, verspreid over het hele gebied, zonder verschuiving.
  - **Gecontroleerd:** de foto zelf is niet veranderd. Met dezelfde URL als op 09-11-2026 levert PDOK nu exact dezelfde pixels.
  - **Effect:** voor de meeste vlakken maakt dat niets uit. Bij kleine vlakken (60 tot 90 pixels) met een aandeel groen vlak bij de meldingsdrempel van 10% kan het wel. In het testgebied werden zo 3 signalen een melding (G-0190, G-0383 en G-0620 in de gemeente), bijvoorbeeld NDVI 16% → 9%.
  - **Omgekeerd:** een melding kan om dezelfde reden ook wegvallen.
  - **Wat dit betekent:** een melding vlak bij de drempel is dus geen vaste uitkomst. Voor herhaalbare uitkomsten moeten de foto's met dezelfde tegelindeling worden opgehaald, of worden bewaard. De bestanden in `data_gemeente/` staan niet in git; de `.json` naast elke foto bevat wel alle aanvraag-URL's.
- **De meldingen buiten het testgebied zijn niet beoordeeld.** Of het grotere aandeel meldingen (4,3% tegen 1,8%) echte mutaties zijn of vaker fout, moet de steekproef laten zien.
- **De looptijd is op één laptop gemeten.** De downloadtijd hangt af van PDOK en de verbinding.
- **Niet meegedaan:** de jaarparen 2022–2023, 2023–2024 en 2025–2026. Ze tellen niet mee voor de meldingen, maar staan wel in het dashboard van het testgebied als losse bestanden.
