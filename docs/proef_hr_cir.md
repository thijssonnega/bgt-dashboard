# Proef: NDVI uit HR-infrarood (8 cm) in plaats van 25 cm

> Op `release/sprint6` staat alleen dit document. De code van de proef (`--cir-bron`) en de uitvoer (`uitvoer_hr/`) staan op branch `feature/hr-cir-proef` en tag `proef-hr-cir`; ze zijn niet ingevoerd.

Branch `feature/hr-cir-proef` (vanaf `feature/opencv-integratie`, commit `ba06c6f`). Gedraaid op 07-12-2026. De huidige uitvoer (`dashboard/`, `data/groensignaal_*.csv`) is niet veranderd.

## Uitkomst in het kort

- **De meldingen zijn bij HR precies gelijk:** dezelfde 11 vlakken, alle 11 "mogelijk verhard of kaal". Er valt geen melding weg en er komt er geen bij.
- **Percentage onterecht op de beoordeelde vlakken: gelijk.** 37,5% zonder de onzekere (3 van 8), 27,3% als onzeker terecht telt, 54,5% als onzeker fout telt.
- **Minder signalen:** 297 in plaats van 353.
  - Mogelijk verhard: 36 → 28. De 8 die wegvallen lagen allemaal tussen de signaal- en de meldingsdrempel; geen van die 8 was een melding of beoordeeld.
  - Tegenstrijdig: 50 → 40.
  - Groen afgenomen/toegenomen: 13 + 25 kunnen bij HR niet worden berekend (zie hieronder).
- **X-0012 wordt bij HR niet gevonden.** De vergelijking 2024–2026 kan niet, omdat er voor 2024 geen HR-infrarood is. Het vlak geeft in 2026 ook geen signaal mogelijk verhard: ExG 13%, NDVI 34% (bij 25 cm 13% en 31%).
- **Oordeel: niet beter en niet slechter** voor de meldingen. Het doel (ExG en NDVI uit dezelfde vlucht) is voor 2024 niet haalbaar met open data.

## 1. Welke HR-infrarood is er voor IJsselstein?

Bron: GetCapabilities van de PDOK-luchtfotocir-WMS (`https://service.pdok.nl/hwh/luchtfotocir/wms/v1_0`) en -WMTS (`.../wmts/v1_0`), opgehaald 07-12-2026. Beide services hebben dezelfde lagen.

| Jaar | HR-infrarood (orthoHRIR) | Wat er wel is |
| --- | --- | --- |
| 2026 | **ja**, `2026_orthoHRIR`: "Luchtfoto 2026 Ortho 5 en 8cm Infrarood" | |
| 2025 | **ja**, `2025_orthoHRIR` | |
| 2024 | **nee** | alleen `2024_ortho25IR` (25 cm, zomervlucht 15-05 t/m 15-08) |
| 2022, 2023 | nee | alleen ortho25IR |

**Gevolgen:**
- Met HR kan alleen 2026 worden gedraaid (de gewone groensignalen), plus de vergelijking 2025–2026.
- De jaarparen 2022–2023, 2023–2024 en 2024–2026 kunnen niet. Daarmee vervallen bij HR ook:
  - de signalen groen afgenomen/toegenomen (X-) in het dashboard;
  - het informatieveld `eerder_groen` (2024; nu "geen waarde");
  - de OpenCV-kaartlaag (2024–2026);
  - `meldingen_alle_v3.geojson`.
- **De huidige 2026-uitvoer gebruikt al `2026_orthoHRIR`**, alleen verkleind naar 0,25 m. RGB en infrarood komen in 2026 dus al uit dezelfde periode (jan–jun). Bij 2026 meet deze proef daarom alleen het effect van de **scherpte** (8 cm in plaats van 25 cm), niet van het seizoen. Het seizoensverschil tussen RGB en infrarood speelt alleen in 2022–2024, en daar is geen HR-infrarood.

## 2. Wat is gebouwd

- `groensignaal.py --cir-bron {25cm,HR}`, standaard `25cm`.
  - `25cm` is de huidige werking.
  - `HR` vraagt RGB (`orthoHR`) en infrarood (`orthoHRIR`) allebei op 0,08 m op. Zo komen ExG en NDVI uit even scherpe foto's.
  - Bij een jaar zonder HR-infrarood stopt het script met een duidelijke melding. Er wordt geen andere bron ingevuld.
- `groensignaal.py --csv MAP`: de CSV's in een andere map. Standaard is dat gelijk aan `--data`.
- `bouw_dashboard.py --cir-bron HR`: de hele keten naar een aparte map, standaard `uitvoer_hr/` (CSV's in `uitvoer_hr/data/`).
  - Jaren zonder HR-infrarood worden overgeslagen en gemeld. Hetzelfde geldt voor de OpenCV-kaartlaag en `meldingen_alle_v3.geojson`, die 2024–2026 nodig hebben.
  - `--uitvoermap` mag niet `dashboard/`, `data/` of de projectmap zijn.
- **Downloads:** de HR-luchtfoto's staan in `data/hr/`, dat in `.gitignore` staat.
  - Eén foto op 8 cm (12514 × 7716 px) zou ongeveer 300 MB worden. Daarom wordt hij opgeslagen als 8 GeoTIFF-tegels van 16–27 MB, met een `.vrt` die ze tot één raster maakt.
  - Er is een controle dat elke tegel onder 100 MB blijft.
  - Totaal voor 2025 en 2026, RGB en infrarood samen: ongeveer 685 MB.
- **Drempels:** niet aangepast, met één omrekening. MIN_PIXELS telt pixels en is in `drempels.json` onderbouwd als oppervlakte (16 px = 1 m², 64 px = 4 m², bij 0,25 m). Bij 0,08 m is hij omgerekend naar dezelfde oppervlakte: 157 en 625 pixels. Zonder die omrekening zou de drempel tien keer zo los worden (64 px op 8 cm = 0,4 m²). Alle andere drempels zijn aandelen of m² en zijn gelijk gebleven.
- **Controle dat de huidige werking gelijk blijft:** de standaardstand (25 cm) is opnieuw gedraaid naar een tijdelijke map en vergeleken met de huidige uitvoer. Alle 9 GeoJSON-bestanden, `opencv_vlakken.json` en de 5 CSV's zijn gelijk, op tijdstempels en hashes na.

Opnieuw draaien:
```
python bouw_dashboard.py --cir-bron HR     # schrijft naar uitvoer_hr/, downloadt naar data/hr/
```

## 3. Beoordeelde vlakken

`data/beoordelingen_2026-11-30.csv` bevat **13 beoordelingen op 13 vlakken**, niet 24: de 11 meldingen mogelijk verhard plus X-0001 en X-0002. Een andere beoordelingsexport is er niet. Vergeleken is op `lokaal_id`, omdat de G-nummers bij HR verschuiven (er zijn minder signalen, dus G-0007 heet bij HR G-0004, enz.).

| ID (25 cm) | lokaal_id | Oordeel | 25 cm | HR | ExG 25/HR | NDVI 25/HR |
| --- | --- | --- | --- | --- | --- | --- |
| G-0007 | G0353.3aa107110e0d431eada657b84fd84886 | onterecht | melding | melding (G-0004) | 3% / 9% | 3% / 7% |
| G-0011 | G0353.506926f3c6644b04ac1eb46e54d0f2b8 | onzeker | melding | melding (G-0007) | 2% / 1% | 3% / 3% |
| G-0013 | G0353.713a4961d58849f0841120b7443b4027 | onzeker | melding | melding (G-0009) | 0% / 0% | 0% / 0% |
| G-0015 | G0353.753ab362edd14adfae211e0ec3eda913 | terecht | melding | melding (G-0011) | 0% / 0% | 2% / 1% |
| G-0020 | G0353.88483ce2874349f287309e5cff69155f | onterecht | melding (+ X-0007 signaal) | melding (G-0014) | 0% / 0% | 2% / 2% |
| G-0023 | G0353.cd94b41278e0477b95b9e94d1ec3d9f7 | onterecht | melding (+ X-0009 signaal) | melding (G-0016) | 4% / 5% | 9% / 8% |
| G-0027 | G0353.d99f3956b9be4368b1f80e70326e40e9 | terecht | melding | melding (G-0020) | 0% / 0% | 0% / 0% |
| G-0030 | G0353.dfde5eda851b40e89b952d242f36a9ed | terecht | melding | melding (G-0023) | 0% / 0% | 0% / 0% |
| G-0031 | G0353.e0b49cb03e5d4485af0814ef03c7199b | terecht | melding | melding (G-0024) | 0% / 2% | 0% / 2% |
| G-0033 | G0353.e81ec60fb2ae4ace87260f124fbc0182 | terecht | melding | melding (G-0025) | 0% / 0% | 1% / 1% |
| G-0034 | G0353.ee0021471a8e4a5d9b71e6508cebbc8d | onzeker | melding | melding (G-0026) | 0% / 0% | 0% / 1% |
| X-0001 | G0344.f2502ae5d091489585d14f05b95a6443 | onzeker | signaal groen afgenomen | geen signaal (X kan niet bij HR) | 8% / 8% | 31% / 35% |
| X-0002 | G0353.18b0b347f33748c5b6c23b99313337d7 | onzeker | signaal groen afgenomen | geen signaal (X kan niet bij HR) | 34% / 40% | 20% / 22% |

**Nog een melding:** alle 11. **Niet meer:** geen. X-0001 en X-0002 waren bij 25 cm alleen signaal (info). Bij HR hebben ze geen signaal, omdat de jaarvergelijking met 2024 niet kan.

De 11 meldingen liggen bij beide resoluties op 0–9% groen. Ze zitten dus ver onder de meldingsdrempel van 10%, en de scherpte verandert daar niets aan. Ook de 3 foute (G-0007, G-0020, G-0023) blijven bij HR vrijwel zonder groen. Hun fout komt dus niet door de grove 25 cm.

## 4. Aantallen per soort: signalen (meldingen)

| Soort | 25 cm (`dashboard/meldingen_alle_v3.geojson`) | HR (`uitvoer_hr/meldingen_alle.geojson`) |
| --- | --- | --- |
| Plus-kenmerk onbekend | 42 (0) | 42 (0) |
| Klein vlak | 67 (0) | 67 (0) |
| Randobject | 86 (0) | 86 (0) |
| Ingesloten open ruimte | 34 (0) | 34 (0) |
| Mogelijk verhard of kaal | 36 (**11**) | 28 (**11**) |
| Groensignaal tegenstrijdig | 50 (0) | 40 (0) |
| Groen afgenomen | 13 (0) | n.v.t. (geen HR-infrarood 2024) |
| Groen toegenomen | 25 (0) | n.v.t. |
| **Totaal** | **353 (11)** | **297 (11)** |

**Verschillen bij de signalen**, vergeleken op lokaal_id:
- **Mogelijk verhard: 28 in beide.** 8 alleen bij 25 cm, geen alleen bij HR. De 8 die wegvallen hebben bij 25 cm een NDVI van 5–19%; bij HR is dat 22–32%. HR ziet daar dus net iets meer groen in infrarood, en dan valt het vlak boven LAAG_AANDEEL 20%. Het gaat om kleine vlakken van 3,5–38 m²; geen ervan was een melding of is beoordeeld.
- **Tegenstrijdig: 33 in beide**, 17 alleen bij 25 cm, 7 alleen bij HR. Bij de 17 die wegvallen gaat ExG bij HR meestal omhoog (bijv. van 13–16% naar 35–47%). In de scherpe foto staan dus minder gemengde pixels. Hoe vaak deze signalen kloppen, is onbekend: ze zijn niet beoordeeld.
- **Over alle 824 vlakken** verschilt het aandeel groen tussen HR en 25 cm weinig. De mediaan is +0,3 procentpunt (ExG) en +0,1 procentpunt (NDVI). Bij 72 vlakken (ExG) en 33 vlakken (NDVI) is het verschil meer dan 10 procentpunt.
- **Ter informatie, de jaarvergelijking 2025–2026 (V), die niet in het dashboard zit:**
  - groen afgenomen: 28 → 23 (alle 23 ook bij 25 cm);
  - groen toegenomen: 25 → 28 (24 gelijk).

## 5. Percentage onterecht bij HR (beoordeelde vlakken)

Bij HR zijn alle meldingen beoordeeld: 11 meldingen, 5 terecht, 3 onzeker, 3 onterecht. Dat is hetzelfde als bij 25 cm.

| Rekenwijze | 25 cm | HR |
| --- | --- | --- |
| Onzeker telt als fout | 6 van 11 = 54,5% | 6 van 11 = 54,5% |
| Onzeker telt als terecht | 3 van 11 = 27,3% | 3 van 11 = 27,3% |
| Zonder de onzekere | 3 van 8 = 37,5% | 3 van 8 = 37,5% |

## 6. Nieuwe meldingen bij HR (nog niet beoordeeld)

**Geen.** Elk vlak met een melding bij HR had die ook bij 25 cm.

## 7. X-0012 (G0353.ebe43ca49d3f46f7a410ad2fc3cd062f)

- **Bij 25 cm:** signaal groen afgenomen 2024–2026 (info, geen melding). Geen signaal mogelijk verhard: ExG 13%, NDVI 31%, en daarvoor moeten ze allebei onder 20% liggen.
- **Bij HR:** niet gevonden.
  - Groen afgenomen kan niet worden berekend, omdat er geen HR-infrarood 2024 is.
  - Ook geen signaal mogelijk verhard: ExG 13%, NDVI 34% (20.565 pixels).
- HR maakt dit vlak dus niet beter vindbaar. Het blijft een geval van gedeeltelijk niet-groen: ongeveer 30% NDVI-groen. De verhard-check zoekt vlakken die bijna helemaal niet groen zijn.

## 8. Beperkingen en aandachtspunten

- **Alleen 2026 vergeleken.** Het eigenlijke doel was ExG en NDVI uit dezelfde vlucht, in plaats van RGB voorjaar en infrarood zomer. Dat speelt alleen in 2022–2024, en daar is geen HR-infrarood. Voor 2026 waren RGB en infrarood al uit dezelfde periode.
- **De pixeldrempels zijn bepaald op 25 cm.** EXG_DREMPEL (0,07) en NDVI_DREMPEL (0,25) zijn Otsu-drempels op de 25 cm-pixels. Op 8 cm zijn er minder gemengde pixels, dus de verdeling is anders. Opnieuw bepalen viel buiten deze proef, omdat er niet met drempels geschoven mocht worden.
- **De OpenCV-opening van 3 × 3 pixels** is bij 8 cm 24 × 24 cm in plaats van 75 × 75 cm. Dat is niet aangepast, want het is alleen informatie.
- **MIN_PIXELS:** de omrekening (zie §2) is een keuze. Met letterlijk 64 pixels zouden 11 vlakken van 3,2 m² extra door de zeef komen, met 0–1% groen. Daaronder het vlak van X-0011, dat bij 25 cm 51 pixels had. Dat is niet toegepast.
- **De metadata van `uitvoer_hr/meldingen_alle.geojson`** toont onder `drempels_melding` MIN_PIXELS = 64. `voeg_samen.py` leest dat zelf uit `drempels.json`. De omgerekende waarden (157/625) staan in de metadata van `uitvoer_hr/meldingen_groen.geojson`, onder `cir_bron`.
- **Andere G-nummers.** De ID's in `uitvoer_hr/` verschillen van die in het dashboard, omdat er minder signalen zijn. Daarom niet zomaar in het dashboard laden of koppelen aan bestaande beoordelingen. Koppel op lokaal_id.
- **Weinig beoordelingen:** 11 beoordeelde meldingen, zonder oorzaak in de notitie. Of de signalen die bij HR wegvallen terecht wegvallen, is niet bekend.
- **Kosten:** ongeveer 685 MB aan downloads (4 × 28 WMS-verzoeken) en een langere rekentijd dan bij 25 cm.

## 9. Conclusie

Voor de meldingen maakt HR niets uit: dezelfde 11 vlakken en hetzelfde percentage onterecht. HR geeft wel minder signalen. Bij mogelijk verhard valt de groep net onder 20% weg, en bij tegenstrijdig vallen gemengde randpixels weg. Of dat beter is, is pas te zeggen als die signalen zijn beoordeeld.

Advies: HR niet als standaard invoeren op basis van deze proef. De downloads zijn tien keer zo groot en de jaarvergelijking met 2024 kan niet. De vraag "ExG en NDVI uit dezelfde vlucht" is met de open PDOK-data voor 2024 niet te beantwoorden.
