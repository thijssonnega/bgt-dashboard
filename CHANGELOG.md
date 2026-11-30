# Wijzigingen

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
- **Regel B in plaats van regel A.** Gekozen is regel B: de score wordt per BGT-vlak opgeteld over alle signalen die de meldingsdrempels halen. Zo telt één los laag-signaal (bijvoorbeeld plus-kenmerk onbekend) niet, maar wel als er op hetzelfde vlak nog iets anders aan de hand is. Wat regel A precies inhield, staat niet meer in de code of documentatie, omdat de eerdere uitwerking verloren is gegaan. Vul dat hier aan.
- **`VERANDERING_DREMPEL` 0,40 in plaats van 0,50.** Bij 0,50 vielen twee nagekeken echte veranderingen weg: X-0001 (doolhofhaag gesnoeid) en X-0008 (terrein heringericht). Dit berust op een klein aantal nagekeken meldingen. X-0001 en X-0008 tellen niet mee in de eindtoets, omdat ze gebruikt zijn om de drempel te kiezen.
- **ID's gelijk gebleven.** De strenge zeef haalt niets uit het bestand, maar zet alleen `telt_als_melding`. Daardoor blijven bestaande beoordelingen in de browser (die aan het ID hangen) geldig.

**Open punten**
- `VERANDERING_DREMPEL` opnieuw bekijken als er beoordelingen uit het dashboard zijn.
- Waarom precies `KLEIN_M2` = 2 en `MIN_PIXELS` = 64: vastgelegd in ronde 1; de onderbouwing per waarde navragen bij het team (zie `drempels.json`).
- Groen toegenomen (info) telt niet als melding, maar blijft als signaal te beoordelen, zodat beide richtingen van DM-02 toetsbaar blijven.
