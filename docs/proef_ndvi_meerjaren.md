# Proef NDVI en meerdere jaren voor "mogelijk verhard of kaal" (10-12-2026)

Ronde 3 (aanvulling "rood beetje" + AHN6, na invoering van ronde 9) staat bovenaan, daarna ronde 2 (50 beoordeelde meldingen) en ronde 1 (alleen het testgebied).

Branch `feature/ndvi-meerjaren-proef` (vanaf `feature/ahn6-proef`). Alleen een proef. De signaal-drempels (en dus de ID's) en `telt_als_melding` zijn niet veranderd, en `dashboard/` en `uitvoer_gemeente/` zijn niet aangeraakt. Er is niet met drempels geschoven: alleen de vooraf afgesproken varianten zijn doorgerekend.

## Ronde 3 (na invoering ronde 9): "rood beetje" en AHN6 (proef, niet ingevoerd)

**Vraag.** Helpt een aanvulling op de infraroodcheck van ronde 9? Extra regel: geen melding als de mediaan NDVI 2026 boven ROOD_BEETJE ligt (maar op of onder 0,10) **én** AHN6 "begroeiing aanwezig" ziet (0,5 m, 30%). ROOD_BEETJE = 0,03 / 0,05 / 0,08, vooraf vastgelegd. Uitgangspunt is de uitvoer van ronde 9 (testgebied 8 meldingen, gemeente 268). Niets ingevoerd. Script: `python proef_rood_beetje.py`, uitvoer in `uitvoer_ndvi_meerjaren/rood_beetje.md` (niet in git).

### Uitkomst

**Geen van de drie varianten helpt.** Elke variant haalt minstens evenveel terechte als onterechte meldingen weg.

| Variant | Extra weg: onterecht | Extra weg: terecht | Testgebied | Steekproef | Samen | Gemeente over |
| --- | --- | --- | --- | --- | --- | --- |
| Nu (ronde 9) | - | - | 37,5% | 30,0% | **32,1%** | 268 |
| ROOD_BEETJE 0,03 | 2 (G-0011, G-0546) | 4 (G-0015, G-0239, G-0313, G-0333) | 33,3% | 31,2% | 31,8% | 221 |
| ROOD_BEETJE 0,05 | 1 (G-0546) | 4 (G-0015, G-0239, G-0313, G-0333) | 42,9% | 31,2% | 34,8% | 232 |
| ROOD_BEETJE 0,08 | 0 | 1 (G-0015) | 42,9% | 30,0% | 33,3% | 258 |

- Percentages: onterecht ÷ (terecht + onterecht) van de beoordeelde meldingen die overblijven. Er valt geen onzekere melding extra weg; de 4 onzekere blijven apart.
- **0,03** zakt op alle 50 maar 0,3 procentpunt (32,1% → 31,8%), maar kost 4 terechte meldingen voor 2 onterechte. In de gemeente vallen 46 meldingen mogelijk verhard weg, en daardoor ook M-0112 (plus-kenmerk onbekend), dat zijn score alleen dankzij zo'n melding haalde (zelfde principe als M-0221 in ronde 9).
- **0,05** haalt 1 onterechte en 4 terechte weg: slechter (34,8%). Gemeente: 36 weg.
- **0,08** haalt alleen de terechte G-0015 weg: slechter (33,3%). Gemeente: 10 weg.
- Oorzaak: AHN6 ziet "begroeiing aanwezig" ook bij vier terechte, verharde vlakken met een iets rode NDVI (G-0015, G-0239, G-0313, G-0333). Dat past bij de AHN6-proef (`docs/proef_ahn6.md`): hoogte op verharding kan van auto's, voorwerpen of overhangende kruinen komen. Dat is niet nagekeken.

### Beoordeelde meldingen met mediaan NDVI tussen 0 en 0,10

Gesorteerd op mediaan NDVI. "Valt weg" = bij ROOD_BEETJE 0,03 / 0,05 / 0,08.

| ID | Oordeel | Mediaan NDVI | AHN6 | Valt weg | Notitie |
| --- | --- | --- | --- | --- | --- |
| G-0207 | onzeker | 0,003 | begroeiing aanwezig | - / - / - | Je kan het niet zien, groen zit tegen of onder het gebouw aan |
| G-0808 | terecht | 0,005 | geen begroeiing | - / - / - | - |
| G-0008 | terecht | 0,009 | geen begroeiing | - / - / - | er is wat verhard |
| G-0146 | terecht | 0,015 | geen begroeiing | - / - / - | Klopt wel redelijk, er zijn wel stukjes groen maar niet een volledig goeie lijn er zijn ook stukjes niet meer begroeid |
| G-0030 | terecht | 0,016 | geen begroeiing | - / - / - | is verhard |
| G-0220 | terecht | 0,023 | geen begroeiing | - / - / - | is verhard |
| G-0673 | onzeker | 0,024 | begroeiing aanwezig | - / - / - | Foto is schuin, groen zit waarschijnlijk langs het pand kan je niet zien op de foto |
| G-0027 | terecht | 0,029 | begroeiing aanwezig | - / - / - | asfalt |
| G-0011 | onterecht | 0,040 | begroeiing aanwezig | ja / - / - | je ziet alleen een dak vanwege schuine foto |
| G-0546 | onterecht | 0,051 | begroeiing aanwezig | ja / ja / - | Boom, AHN begroeiing rood op infrarood |
| G-0239 | **terecht** | 0,052 | begroeiing aanwezig | ja / ja / - | is verhard |
| G-0271 | terecht | 0,054 | geen begroeiing | - / - / - | Er lijkt een deel verhard te zijn aan de linkerkant |
| G-0313 | **terecht** | 0,055 | begroeiing aanwezig | ja / ja / - | Zal wel verhard zijn |
| G-0013 | onterecht | 0,055 | geen begroeiing | - / - / - | gewoon een heel dun strookje gras, door de slechte resolutie van de foto kan je het niet zo goed zien maar je ziet nog wel rood terug komen lichtjes en groen |
| G-0798 | terecht | 0,059 | geen begroeiing | - / - / - | is verhard |
| G-0690 | terecht | 0,060 | geen begroeiing | - / - / - | verhard |
| G-0333 | **terecht** | 0,076 | begroeiing aanwezig | ja / ja / - | Is verhard |
| G-0015 | **terecht** | 0,081 | begroeiing aanwezig | ja / ja / ja | terecht: verhard |
| G-0031 | onterecht | 0,084 | geen begroeiing | - / - / - | er is nog wel groen |
| G-0398 | onterecht | 0,092 | geen begroeiing | - / - / - | Is een struik, komt niet als groen maar wel als rood terug |
| G-0034 | terecht | 0,094 | geen begroeiing | - / - / - | terecht: geasfalteerd |
| G-0510 | onterecht | 0,096 | geen begroeiing | - / - / - | ahn4 zegt geen boom, ik zie wel een boom. Komt ook rood op infrarood terug. begroeid |
| G-0325 | onterecht | 0,097 | geen begroeiing | - / - / - | Komt wel rood terug |
| G-0083 | onterecht | 0,098 | geen begroeiing | - / - / - | Ook wat gedroogd gras, er komt nog steeds op de infrarood nog wel wat rood naar boven maar wel lichtjes |
| G-0099 | onzeker | 0,099 | geen begroeiing | - / - / - | Kan het niet goed zien, zijn maar paar pixels lijkt zwart of heel donker rood misschien |

Wat de tabel laat zien:
- De onterechte meldingen tussen 0,08 en 0,10 die "rood op infrarood" zijn (G-0398, G-0510, G-0325, G-0083), hebben **geen** AHN6-begroeiing. De extra regel raakt ze dus niet, bij geen enkele waarde van ROOD_BEETJE.
- AHN6 "begroeiing aanwezig" zit in dit bereik vooral bij terechte en onzekere meldingen (G-0027, G-0239, G-0313, G-0333, G-0015, G-0207, G-0673). Onterecht zijn alleen G-0011 (dak) en G-0546 (boom).

### Conclusie ronde 3

Niet invoeren. AHN6 onderscheidt in dit NDVI-bereik terecht niet van onterecht; de foute meldingen met een beetje rood hebben juist geen hoogte. Ronde 9 (mediaan NDVI > 0,10) blijft ongewijzigd.

---

## Ronde 2: 50 beoordeelde meldingen (testgebied + steekproef gemeente)

### Uitkomst in het kort

**Op alle 50 beoordeelde meldingen haalt geen enkele variant foute meldingen weg zonder ook een terechte te raken.** De conclusie van ronde 1 ("B raakt geen terechte") blijft dus niet overeind: in de steekproef haalt B de terechte melding G-0805 weg.

| Variant (alle 50) | Weg: onterecht | Weg: terecht | Weg: onzeker | % onterecht | Gemeente over (van 463) |
| --- | --- | --- | --- | --- | --- |
| Nu | - | - | - | **54,3%** | 463 |
| A gem. NDVI 2026 > 0,10 | **18** | 3 | 0 | **28,0%** | 254 |
| A gem. NDVI 2026 > 0,15 | 6 | 2 | 0 | 50,0% | 375 |
| A gem. NDVI 2026 > 0,20 | 0 | 1 | 0 | 55,6% | 459 |
| B 2025 groen | 4 | 1 | 0 | 51,2% | 415 |
| C A 0,10 of B | 18 | 4 | 0 | 29,2% | 228 |
| C A 0,15 of B | 9 | 3 | 0 | 47,1% | 339 |
| C A 0,20 of B | 4 | 2 | 0 | 52,5% | 411 |
| **D med. NDVI 2026 > 0,10** | **16** | **2** | 0 | **32,1%** | 269 |
| D med. NDVI 2026 > 0,12 | 12 | 2 | 0 | 40,6% | 309 |
| D med. NDVI 2026 > 0,15 | 6 | 2 | 0 | 50,0% | 366 |
| E AHN6 begroeiing | 7 | 5 | 3 | 52,9% | 308 |
| F A 0,20 of E (zie onder) | 7 | 6 | 3 | 54,5% | 306 |

- "% onterecht" = onterecht ÷ (terecht + onterecht) van de meldingen die overblijven. Onzeker telt daar niet in mee en staat apart (nu 4).
- **Minste terechte weg met een echte winst:** D met de mediaan boven 0,10. Die haalt 16 van de 25 onterechte meldingen weg en 2 van de 21 terechte (G-0433 en G-0664): van 54,3% naar 32,1% onterecht.
- **Meeste onterechte weg:** A met het gemiddelde boven 0,10. Die haalt 18 onterechte weg, maar ook 3 terechte (G-0034, G-0433, G-0664): naar 28,0%.
- **Bij 2 terechte meldingen loopt elke NDVI-variant vast.** G-0433 ("is inderdaad een stoep") en G-0664 ("is verhard") hebben een hoge NDVI: gemiddeld 0,17 en 0,22, en 99% en 100% van de pixels boven 0,10. Elke NDVI-grens tot en met 0,15 haalt ze weg; dat geldt voor A en D allebei.
- **E (AHN6) helpt niet als filter.** E haalt 7 onterechte, 5 terechte en 3 onzekere meldingen weg. Dat past bij de AHN6-proef (`docs/proef_ahn6.md`).
- **B raakt een echte wijziging.** G-0805 ("is inderdaad niet meer groen") was in 2025 nog groen (ExG 69%, NDVI 81%). B haalt dus precies de vlakken weg die tussen 2025 en 2026 echt zijn veranderd. In de steekproef haalt B 1 onterechte (G-0155) en 1 terechte weg.
- **Gemeente:** de varianten met de meeste winst halen veel meldingen weg. Met D 0,10 vallen 194 van de 434 meldingen "mogelijk verhard" weg. Hoeveel daarvan terecht waren, is alleen voor de 39 uit de steekproef bekend.
- Met 50 beoordeelde meldingen (46 zonder onzeker) is dit beter dan in ronde 1, maar nog steeds een kleine steekproef. Eén melding verschuift het percentage met ongeveer 2 tot 3 procentpunt.

### Variant F

F is "de beste A- of D-variant, of E". "Beste" is **vóór het doorrekenen** vastgelegd:
1. op alle 50 de minste terechte meldingen weg;
2. dan de meeste onterechte weg;
3. dan de minste gemeentemeldingen weg.

Volgens die regel wint A 0,20 (1 terechte weg, 0 onterechte). Dat maakt F bijna gelijk aan E, en dus niet bruikbaar. De regel legde te veel nadruk op "minste terecht", omdat geen enkele variant 0 terechte raakt.

Ter informatie (geen extra drempel, alleen een andere keuze uit de vaste A/D-waarden): D 0,10 of E haalt op alle 50 19 onterechte, 7 terechte en 3 onzekere meldingen weg. Dat geeft 30,0% onterecht, met meer terechte meldingen kwijt dan D 0,10 alleen. E maakt het dus slechter.

### Waar scheiden terecht en onterecht?

Volledige tabel (alle 50, met de percentages pixels boven 0,10, 0,15, 0,20 en 0,25, ExG en NDVI 2025, AHN4 en AHN6): `uitvoer_ndvi_meerjaren/beoordeeld_per_melding.csv`. Hieronder alleen het oordeel en de NDVI 2026, gesorteerd op het gemiddelde.

| ID | Oordeel | NDVI gem 2026 | NDVI med 2026 |
| --- | --- | --- | --- |
| G-0248 | **terecht** | -0,01 | -0,01 |
| G-0300 | onterecht | -0,01 | -0,01 |
| G-0805 | **terecht** | -0,00 | -0,02 |
| G-0123 | onzeker | -0,00 | -0,00 |
| G-0459 | **terecht** | -0,00 | -0,01 |
| G-0207 | onzeker | 0,00 | 0,00 |
| G-0808 | **terecht** | 0,01 | 0,00 |
| G-0030 | **terecht** | 0,02 | 0,02 |
| G-0033 | **terecht** | 0,02 | -0,00 |
| G-0008 | **terecht** | 0,02 | 0,01 |
| G-0667 | **terecht** | 0,02 | -0,01 |
| G-0220 | **terecht** | 0,03 | 0,02 |
| G-0146 | **terecht** | 0,03 | 0,02 |
| G-0027 | **terecht** | 0,04 | 0,03 |
| G-0239 | **terecht** | 0,05 | 0,05 |
| G-0013 | onterecht | 0,06 | 0,06 |
| G-0546 | onterecht | 0,07 | 0,05 |
| G-0673 | onzeker | 0,07 | 0,02 |
| G-0690 | **terecht** | 0,07 | 0,06 |
| G-0798 | **terecht** | 0,07 | 0,06 |
| G-0011 | onterecht | 0,07 | 0,04 |
| G-0333 | **terecht** | 0,08 | 0,08 |
| G-0271 | **terecht** | 0,08 | 0,05 |
| G-0313 | **terecht** | 0,09 | 0,06 |
| G-0031 | onterecht | 0,09 | 0,08 |
| G-0015 | **terecht** | 0,09 | 0,08 |
| G-0510 | onterecht | 0,10 | 0,10 |
| G-0099 | onzeker | 0,10 | 0,10 |
| G-0083 | onterecht | 0,10 | 0,10 |
| G-0325 | onterecht | 0,10 | 0,10 |
| G-0034 | **terecht** | 0,10 | 0,09 |
| G-0674 | onterecht | 0,11 | 0,12 |
| G-0398 | onterecht | 0,11 | 0,09 |
| G-0082 | onterecht | 0,12 | 0,11 |
| G-0212 | onterecht | 0,12 | 0,12 |
| G-0145 | onterecht | 0,13 | 0,12 |
| G-0634 | onterecht | 0,14 | 0,14 |
| G-0020 | onterecht | 0,14 | 0,14 |
| G-0499 | onterecht | 0,14 | 0,15 |
| G-0629 | onterecht | 0,14 | 0,15 |
| G-0155 | onterecht | 0,14 | 0,14 |
| G-0023 | onterecht | 0,15 | 0,12 |
| G-0147 | onterecht | 0,16 | 0,17 |
| G-0610 | onterecht | 0,17 | 0,18 |
| G-0016 | onterecht | 0,17 | 0,17 |
| G-0721 | onterecht | 0,17 | 0,17 |
| G-0433 | **terecht** | 0,17 | 0,17 |
| G-0608 | onterecht | 0,17 | 0,18 |
| G-0007 | onterecht | 0,18 | 0,17 |
| G-0664 | **terecht** | 0,22 | 0,21 |

Wat de tabel laat zien:

- **Onder een gemiddelde van 0,10:** 29 meldingen, waarvan alle 18 terechte die niet boven 0,10 liggen, 7 onterechte en de 4 onzekere. De 7 onterechte zijn:
  - G-0011 en G-0300: dak of schuine foto;
  - G-0013: smalle strook gras;
  - G-0031 ("nog groen") en G-0546 (boom);
  - G-0083 en G-0510: "rood op infrarood", maar met 0,0995 en 0,0964 net onder 0,10 (in de tabel afgerond als 0,10).
- **Van 0,10 tot en met 0,15:** 13 meldingen, waarvan 12 onterecht ("rood op infrarood": gedroogd gras, struiken, bomen zonder volledig blad) en 1 terecht (G-0034, 0,1035).
- **Boven 0,15:** 8 meldingen, waarvan 6 onterecht. De 2 terechte zijn G-0433 (stoep, 0,17) en G-0664 (verhard, 0,22).
- **Mogelijke verklaring voor G-0433 en G-0664 (niet nagekeken):** volgens de regel van de opdrachtgever ("begroeid als het rood terugkomt op infrarood") zouden deze vlakken begroeid zijn, want bijna alle pixels zijn rood op infrarood. Het kan zijn dat er een kruin over de verharding hangt, dat er onkruid tussen de tegels staat, of dat het oordeel herzien moet worden. Een tweede blik op deze twee bepaalt grotendeels of NDVI als filter werkt.

### Werkwijze ronde 2

`python proef_ndvi_steekproef.py`

- **Beoordelingen:**
  - `data/beoordelingen_2026-12-07.csv`: testgebied, 11 meldingen.
  - `data/beoordelingen_steekproef_2026-12-10.csv`: de dashboard-export van 10-12, 39 meldingen (16 terecht, 19 onterecht, 4 onzeker), allemaal "mogelijk verhard".
  - Gekoppeld op `lokaal_id`.
- **NDVI 2026:**
  - Het gemiddelde, de mediaan en de percentages pixels boven 0,10, 0,15, 0,20 en 0,25 zijn met dezelfde pixelselectie en formule berekend als in `groensignaal.py`.
  - Testgebied: de foto in `data/`.
  - Gemeente: de foto 2026 rond de 39 steekproefmeldingen, opgehaald bij PDOK in `data_gemeente/steekproef_2026/` (23 van de 224 tegels per laag). Gecontroleerd tegen `uitvoer_gemeente/data/groensignaal_per_vlak.csv`.
  - Voor de gemeentetelling van A, C en D: de NDVI uit die CSV.
- **ExG en NDVI 2025:**
  - Testgebied: de foto in `data/`.
  - Gemeente: de foto in `data_gemeente/` uit ronde 1.
- **AHN4:** het `ahn_oordeel` uit de meldingenbestanden (testgebied `dashboard/`, gemeente `uitvoer_gemeente/dashboard/`).
- **AHN6:**
  - Per vlak berekend met `groensignaal.ahn_meting`, dus met dezelfde drempels (0,5 m, 30%), op de kaartbladen uit `ahn6_dsm.txt` en `ahn6_dtm.txt`.
  - Voor de 434 gemeentemeldingen zijn 28 kaartbladen per laag nodig. Er zijn 19 per laag bijgehaald, in `data/ahn6/kaartbladen/`.
  - Testgebied: gecontroleerd tegen `uitvoer_ahn6/`, met hetzelfde oordeel voor alle 11.
- **Niet in git:** `data/ahn6/` en `data_gemeente/` staan in `.gitignore`.
- **Uitvoer:** `uitvoer_ndvi_meerjaren/beoordeeld_per_melding.csv`. Het script maakt ook `beoordeeld_per_melding.md` en `varianten_50.md` (per variant apart voor testgebied, steekproef, samen en gemeente); die staan niet in git.

### Conclusie ronde 2

- **NDVI 2026 werkt als filter, maar niet zonder verlies.** De mediaan boven 0,10 (D 0,10) haalt bijna twee derde van de foute meldingen weg en 2 van de 21 terechte; het gemiddelde boven 0,10 (A 0,10) haalt wat meer foute weg, maar ook een terechte meer. Dat past bij de regel van de opdrachtgever (begroeid als het rood terugkomt op infrarood). De 0,25 van de pixelgrens is daarvoor te streng.
- **B en E helpen niet.** B raakt echte wijzigingen tussen 2025 en 2026, E haalt bijna evenveel terechte als onterechte meldingen weg.
- **Volgende stap voordat er iets wordt ingevoerd:**
  - opnieuw naar G-0433 en G-0664 kijken;
  - een steekproef beoordelen van de gemeentemeldingen die D 0,10 zou weghalen.

---

## Ronde 1: 11 meldingen in het testgebied

### Uitkomst in het kort (ronde 1)

**Variant B ("in 2025 duidelijk groen") haalt de meeste foute meldingen weg zonder een terechte te raken.** *(Ronde 2 laat zien dat B in de steekproef wel een terechte melding raakt.)*

| Variant | Weg: onterecht | Weg: terecht | Over | Percentage onterecht |
| --- | --- | --- | --- | --- |
| Nu | - | - | 11 | **54,5%** |
| A NDVI 2026 > 0,10 | 3 | 1 (G-0034) | 7 | 42,9% |
| A NDVI 2026 > 0,15 | 1 | 0 | 10 | 50,0% |
| A NDVI 2026 > 0,20 | 0 | 0 | 11 | 54,5% |
| **B 2025 groen (ExG of NDVI ≥ 50%)** | **3** | **0** | **8** | **37,5%** |
| C A 0,10 of B | 3 | 1 (G-0034) | 7 | 42,9% |
| C A 0,15 of B | 3 | 0 | 8 | 37,5% |
| C A 0,20 of B | 3 | 0 | 8 | 37,5% |

- B haalt G-0007, G-0020 en G-0023 weg. Dat zijn 3 van de 6 onterechte meldingen, en geen terechte.
- C met 0,15 of 0,20 geeft in het testgebied precies dezelfde uitkomst als B. A voegt daar dus niets toe. In de gemeente haalt C met 0,15 wel 2,6 keer zoveel meldingen weg als B (124 tegenover 48), en of die extra meldingen fout zijn, is onbekend.
- A met 0,10 haalt ook een terechte melding weg (G-0034, NDVI 0,1035, net boven de grens).
- Met 11 beoordeelde meldingen zijn deze cijfers niet statistisch hard. Eén melding verschuift het percentage al met 9 tot 14 procentpunt.

### Gemeente (zonder beoordelingen)

Nu zijn er 463 meldingen, waarvan 434 "mogelijk verhard". De varianten raken alleen die 434.

| Variant | Mogelijk verhard weg | Meldingen over (van 463) |
| --- | --- | --- |
| A NDVI 2026 > 0,10 | 209 | 254 |
| A NDVI 2026 > 0,15 | 88 | 375 |
| A NDVI 2026 > 0,20 | 4 | 459 |
| **B 2025 groen** | **48** | **415** |
| C A 0,10 of B | 235 | 228 |
| C A 0,15 of B | 124 | 339 |
| C A 0,20 of B | 52 | 411 |

- Voor alle 434 vlakken zijn er 2025-waarden met genoeg pixels.
- Bij A 0,10 valt bijna de helft weg. In het testgebied zit een terechte melding (G-0034, verhard) al op 0,10. De grens van 0,10 ligt dus dicht bij wat verharding zelf aan NDVI geeft.
- Of de weggevallen gemeentemeldingen terecht of onterecht waren, is niet bekend. Daar zijn nog geen beoordelingen.

### Per melding in het testgebied

"Aandeel" is het deel van de pixels boven de pixelgrens (EXG_DREMPEL 0,07 en NDVI_DREMPEL 0,25, uit `drempels.json` en ongewijzigd).

| ID | Oordeel | Notitie | NDVI gem 2026 | NDVI med 2026 | ExG gem 2025 | ExG-aandeel 2025 | NDVI gem 2025 | NDVI-aandeel 2025 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| G-0007 | onterecht | is gewoon nog gras | 0,18 | 0,17 | 0,061 | 32% | 0,24 | **52%** |
| G-0011 | onterecht | dak, schuine foto | 0,07 | 0,04 | -0,034 | 0% | -0,01 | 0% |
| G-0013 | onterecht | heel dun strookje gras | 0,06 | 0,06 | 0,000 | 0% | -0,00 | 0% |
| G-0015 | terecht | verhard | 0,09 | 0,08 | -0,008 | 0% | -0,08 | 0% |
| G-0020 | onterecht | struikjes en wel begroeid | 0,14 | 0,14 | 0,044 | 16% | 0,25 | **63%** |
| G-0023 | onterecht | de boom is wit | 0,15 | 0,12 | 0,073 | **63%** | 0,31 | **87%** |
| G-0027 | terecht | asfalt | 0,04 | 0,03 | -0,031 | 0% | -0,04 | 0% |
| G-0030 | terecht | is verhard | 0,02 | 0,02 | -0,005 | 0% | -0,11 | 0% |
| G-0031 | onterecht | er is nog wel groen | 0,09 | 0,08 | -0,007 | 0% | -0,00 | 0% |
| G-0033 | terecht | verhard | 0,02 | -0,00 | -0,002 | 0% | -0,09 | 0% |
| G-0034 | terecht | geasfalteerd | 0,10 | 0,09 | -0,002 | 0% | -0,10 | 0% |

De volledige getallen, ook ExG en NDVI 2026, staan in `uitvoer_ndvi_meerjaren/testgebied_per_melding.csv`.

### Wat opvalt

Feiten uit de data:

- **Alle 5 terechte meldingen zijn in 2025 niet groen.** Ze hebben 0% ExG en 0% NDVI, met een gemiddelde NDVI 2025 tussen -0,11 en -0,04. Dat past bij "echte verharding is in beide jaren niet groen".
- **3 onterechte meldingen waren in 2025 duidelijk groen.** G-0007 en G-0020 zijn vooral groen op infrarood (52% en 63%), G-0023 op beide (63% en 87%).
- **NDVI 2026 alleen scheidt minder goed.** De terechte meldingen liggen tussen 0,02 en 0,10, de onterechte tussen 0,06 en 0,18. Die gebieden overlappen.
- **3 onterechte meldingen worden door geen enkele variant herkend:**
  - G-0011 (dak, schuine foto);
  - G-0013 (heel smalle strook gras);
  - G-0031 ("er is nog wel groen", maar in beide jaren 0% groen en NDVI 2026 0,09).

  Bij deze drie meet de foto in beide jaren geen groen. Daar helpt een extra jaar of infrarood dus niet.

Mogelijke verklaringen (niet nagekeken):

- G-0023 ("de boom is wit") was in 2025 groen. Dat past bij bloesem op de foto van 2026.
- Bij G-0031 ligt er mogelijk iets over het vlak, zoals schaduw of een kruin, of het groen is smaller dan een pixel van 25 cm.

### Werkwijze

`python proef_ndvi_meerjaren.py` (met `--zonder-gemeente` alleen het testgebied).

- **Testgebied:**
  - De 11 meldingen "mogelijk verhard" met `telt_als_melding` komen uit `dashboard/meldingen_alle_v3.geojson`, met de geometrie uit `data/BGT_testgebied_actueel.geojson`.
  - ExG en NDVI zijn opnieuw berekend met dezelfde code als `groensignaal.py` (`bereken`), op de luchtfoto's 2025 en 2026 in `data/`. Die stonden er al; er is niets opnieuw gedownload.
  - Het script controleert dat de uitkomst gelijk is aan `data/groensignaal_per_vlak.csv` (2026) en `data/groensignaal_2025_2026.csv` (2025).
  - Het oordeel komt uit `data/beoordelingen_2026-12-07.csv`, gekoppeld op `lokaal_id`.
- **Gemeente:**
  - Meldingen uit `uitvoer_gemeente/dashboard/meldingen_alle_v3.geojson`, NDVI 2026 uit `uitvoer_gemeente/data/groensignaal_per_vlak.csv`.
  - De luchtfoto 2025 (PDOK, `2025_orthoHR` en `2025_orthoHRIR`, op 0,25 m) is opgehaald, maar alleen de tegels rond de 434 meldingen "mogelijk verhard": 71 van de 224 tegels per laag. Ze staan in `data_gemeente/`, dat in `.gitignore` staat.
  - De gemeentegrens komt opnieuw van PDOK.
  - Als geometrie is die van de melding gebruikt. Die wijkt door afronding hooguit 0,6% van de oppervlakte af van het BGT-vlak (gecontroleerd in het testgebied).
- **Varianten:**
  - A: gemiddelde NDVI 2026 strikt groter dan 0,10, 0,15 of 0,20.
  - B: ExG-aandeel of NDVI-aandeel 2025 minstens 50%.
  - C: A of B.
- **Uitvoer:** `uitvoer_ndvi_meerjaren/` (`testgebied_per_melding.csv`; het script maakt ook `testgebied_per_melding.md`, `varianten.md` en `gemeente.md`, die staan niet in git).

### Conclusie

B is de enige losse regel die in het testgebied foute meldingen weghaalt zonder een terechte te raken: van 54,5% naar 37,5% onterecht. In de gemeente is B ook de voorzichtigste regel: 48 van de 434 meldingen "mogelijk verhard" vallen weg. Een infraroodgrens op 2026 alleen (A) voegt in het testgebied niets toe aan B. Op 0,10 haalt die grens een terechte melding weg, en in de gemeente veel meer meldingen waarvan niet bekend is of ze fout zijn.

Voordat B echt wordt ingevoerd, is het verstandig om een steekproef te beoordelen van de 48 gemeentemeldingen die B zou weghalen. Hoeveel daarvan terecht waren, is nu nog onbekend.
