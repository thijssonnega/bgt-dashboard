# Proef AHN6 als filter (10-12-2026)

Branch `feature/ahn6-proef`. Alleen een proef: `telt_als_melding` en de drempels zijn niet veranderd, en `dashboard/` en `uitvoer_gemeente/` zijn niet aangeraakt.

## Uitkomst in het kort

**AHN6 helpt niet als filter.** Het is minder slecht dan AHN4, maar het percentage onterecht gaat nog steeds iets omhoog in plaats van omlaag.

| | Meldingen over | Waarvan onterecht | Percentage onterecht |
| --- | --- | --- | --- |
| Zonder AHN-filter (nu) | 11 | 6 | **54,5%** |
| AHN4 als filter | 7 | 5 | 71,4% |
| AHN6 als filter | 7 | 4 | **57,1%** |

- AHN6 filtert 4 meldingen weg: 2 onterechte (G-0011, G-0023) en 2 terechte (G-0015, G-0027).
- AHN4 filterde ook 4 meldingen weg, maar dat waren 1 onterechte en 3 terechte.
- Bij 4 van de 11 beoordeelde meldingen geven AHN4 en AHN6 een ander oordeel (G-0011, G-0027, G-0033, G-0034).
- Met 11 beoordeelde meldingen zijn deze cijfers niet statistisch hard. Eén melding meer of minder verschuift het percentage al met ongeveer 9 procentpunt.

## Waarom AHN6?

AHN4 is ingewonnen van 2019 tot en met 2022, dus 4 tot 6 jaar vóór de luchtfoto van 2026. Een mogelijke verklaring voor de slechte uitkomst van AHN4 was dat groen sindsdien is weggehaald ([samenvatting sprint 6](https://github.com/thijssonnega/bgt-dashboard/blob/b00ca95/docs/samenvatting_sprint6.md)). AHN6 staat niet bij PDOK, maar wel bij het Dataportaal AHN en Beeldmateriaal.

## Werkwijze

1. **Download.** `python download_ahn.py --ahn-bron dataportaal --ahn-versie AHN6`
   - De downloadlinks komen uit `ahn6_dsm.txt` en `ahn6_dtm.txt` in de projectmap: kaartbladen van 1 × 1 km op 0,5 m.
   - Alleen de kaartbladen die het testgebied raken worden opgehaald. Het testgebied is hier alle 824 BGT-vlakken van `data/BGT_testgebied_actueel.geojson`, plus 10 m rand. Dat zijn 9 kaartbladen per laag: x 130000–132000 en y 448000–450000.
   - De kaartbladen worden samengevoegd tot één DSM en één DTM in `data/ahn6/`. Die map staat in `.gitignore`.
   - De kaartbladen gebruiken -9999 voor "geen meting". Dat wordt omgezet naar dezelfde waarde als bij PDOK (3,4e38). Anders zou -9999 als echte hoogte meetellen.
2. **Berekening.** `python groensignaal.py data/BGT_testgebied_actueel.geojson --uitvoer uitvoer_ahn6/meldingen_groen.geojson --csv uitvoer_ahn6 --ahn-map data/ahn6`
   - De berekening werkt precies zoals bij AHN4, met dezelfde drempels uit `drempels.json`: AHN_MIN_HOOGTE 0,5 m, AHN_MAX_HOOGTE 15 m en AHN_MIN_AANDEEL 0,30.
   - Er komen dezelfde 36 signalen "mogelijk verhard" uit als in de huidige uitvoer, waarvan 11 de meldingsdrempels halen.
3. **Vergelijking.** `python vergelijk_ahn_versies.py data/beoordelingen_2026-12-07.csv`
   - De beoordelingen worden gekoppeld op `lokaal_id`, met alleen type `mogelijk_verhard`.
   - Het AHN4-oordeel komt uit `dashboard/meldingen_alle_v3.geojson`, het AHN6-oordeel uit `uitvoer_ahn6/meldingen_groen.geojson`.
   - `vergelijk_ahn_versies.py` schrijft de tabel ook naar `uitvoer_ahn6/vergelijking_ahn4_ahn6.md` (niet in git).
   - De bekende cijfers (54,5% nu en 71,4% met AHN4) komen er exact uit. Daarmee is de koppeling gecontroleerd.

`bouw_dashboard.py` heeft dezelfde optie `--ahn-bron dataportaal` (met `--ahn-lijsten`), maar is voor deze proef niet gedraaid. Dat script bouwt altijd `dashboard/` opnieuw op.

## Inwindatum

- **Niet bekend.** De GeoTIFF-kaartbladen bevatten geen inwindatum in hun metadata.
- De bestandsnamen beginnen met `AHN6_2026_...`. Dat jaar staat in `data/ahn6/ahn6_info.json` als "jaar volgens bestandsnaam", maar is geen gecontroleerde inwindatum.
- Volgens het Nationaal Georegister wordt AHN6 ingewonnen in 2025–2027.
- Het precieze vliegmoment, en dus ook of het blad aan de bomen zat, is niet nagekeken.

## Per beoordeelde melding

"Aandeel" is het deel van de pixels in het vlak met een hoogte (nDSM) tussen 0,5 en 15 m. Vanaf 30% krijgt een vlak "begroeiing aanwezig".

| ID | Oordeel | Notitie | AHN4 | Aandeel | AHN6 | Aandeel | Mediaan AHN6 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| G-0007 | onterecht | is gewoon nog gras | geen begroeiing | 0% | geen begroeiing | 17% | 0,01 m |
| G-0011 | onterecht | dak, schuine foto | geen begroeiing | 0% | **begroeiing aanwezig** | 49% | 0,21 m |
| G-0013 | onterecht | dun strookje gras | geen begroeiing | 1% | geen begroeiing | 3% | 0,02 m |
| G-0015 | terecht | verhard | begroeiing aanwezig | 97% | begroeiing aanwezig | 30% | 0,02 m |
| G-0020 | onterecht | struikjes en wel begroeid | geen begroeiing | 4% | geen begroeiing | 7% | 0,02 m |
| G-0023 | onterecht | de boom is wit | begroeiing aanwezig | 100% | begroeiing aanwezig | 100% | 4,33 m |
| G-0027 | terecht | asfalt | geen begroeiing | 6% | **begroeiing aanwezig** | 38% | 0,07 m |
| G-0030 | terecht | is verhard | geen begroeiing | 0% | geen begroeiing | 4% | 0,02 m |
| G-0031 | onterecht | er is nog wel groen | geen begroeiing | 0% | geen begroeiing | 0% | 0,02 m |
| G-0033 | terecht | verhard | begroeiing aanwezig | 67% | **geen begroeiing** | 19% | 0,03 m |
| G-0034 | terecht | geasfalteerd | begroeiing aanwezig | 55% | **geen begroeiing** | 25% | 0,03 m |

Over alle 36 signalen "mogelijk verhard" (ook de niet beoordeelde) heeft het oordeel 10 keer een andere uitkomst dan met AHN4:

| AHN4 → AHN6 | Aantal |
| --- | --- |
| zelfde oordeel | 26 |
| geen begroeiing → begroeiing aanwezig | 7 |
| begroeiing aanwezig → geen begroeiing | 3 |

## Wat opvalt

Feiten uit de data:

- **De drie terechte meldingen met veel hoogte in AHN4 hebben in AHN6 minder hoogte.** Bij G-0015 gaat het aandeel van 97% naar 30%, bij G-0033 van 67% naar 19% en bij G-0034 van 55% naar 25%. Dat past bij de verwachting dat AHN4 te oud was. G-0015 blijft wel net op de drempel (30%).
- **De vlakken zijn heel klein.** De beoordeelde vlakken zijn 4 tot 35 m², dus 16 tot 140 pixels van 0,5 m. Een paar pixels verschil kan het oordeel al omgooien.
- **G-0011 (onterecht, "dak, schuine foto")** wordt met AHN6 weggefilterd. 23% van de pixels ligt boven 5 m, wat past bij het dak dat de beoordelaar noemt. Het filter heeft hier dus gelijk, maar om een andere reden dan begroeiing.
- **G-0015 en G-0027 (terecht verhard/asfalt).** De hoogte ligt alleen tussen 0,5 en 2,2 m, met niets erboven. Bij G-0015 ontbreekt op 34% van het vlak de grondmeting (DTM) en bij G-0027 op 11%.
- **G-0023 (witte boom)** heeft in beide versies 100% begroeiing. Dat is de enige onterechte melding die zowel AHN4 als AHN6 herkent.
- **G-0007, G-0013, G-0020 en G-0031 (onterecht, "nog groen/begroeid")** hebben ook in AHN6 geen hoogte. Als daar nog groen staat, is het lager dan 0,5 m (gras).
- **Gat in de data.** Eén DSM-kaartblad (132000_449000) mist een aaneengesloten stuk van ongeveer 500 × 900 m. Dat ligt grotendeels buiten de luchtfoto (oostelijk van x = 132033), en geen enkel signaal kreeg "geen data".

Mogelijke verklaringen (niet nagekeken):

- Bij G-0015 en G-0027 kunnen geparkeerde auto's of andere voorwerpen de hoogte geven. Hoogte tussen 0,5 en 2,2 m zonder iets hogers, en een ontbrekende grondmeting, passen daarbij. Het kan ook een lage haag langs de rand zijn.
- AHN6 is mogelijk in een ander seizoen of op een ander moment ingewonnen dan de luchtfoto.

## Conclusie

Als filter haalt AHN6 evenveel terechte als onterechte meldingen weg (2 en 2). Het percentage onterecht gaat daardoor van 54,5% naar 57,1%, in plaats van omlaag. AHN6 is wel duidelijk beter dan AHN4 (71,4%): de hoogte op de verharde vlakken die AHN4 nog zag, is in AHN6 grotendeels weg.

De meeste onterechte meldingen (4 van 6) gaan over vlakken met laag groen of gras. Hoogtedata kan die per definitie niet herkennen. Het advies blijft daarom: **AHN is informatie voor de beoordelaar, geen filter.** AHN6 is daarvoor wel een betere bron dan AHN4, omdat het recenter is.

## Bestanden

- `download_ahn.py`: nieuwe optie `--ahn-bron dataportaal` en `--ahn-lijsten`. De standaard (`pdok`) is ongewijzigd.
- `bouw_dashboard.py`: dezelfde opties, doorgegeven aan `download_ahn.py` en `groensignaal.py`. De standaard is ongewijzigd.
- `groensignaal.py`: nieuwe optie `--ahn-map` (standaard `<data>/ahn`, ongewijzigd). De tekst in `ahn_reden` noemt nu de gebruikte AHN-versie in plaats van altijd "AHN4".
- `vergelijk_ahn_versies.py`: nieuw script voor de vergelijking.
- `ahn6_dsm.txt` en `ahn6_dtm.txt`: de downloadlinks.
- `uitvoer_ahn6/`: de AHN6-uitvoer (meldingen, CSV per vlak en de vergelijkingstabel).
