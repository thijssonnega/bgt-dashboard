# Proef NDVI en meerdere jaren voor "mogelijk verhard of kaal" (10-12-2026)

Branch `feature/ndvi-meerjaren-proef` (vanaf `feature/ahn6-proef`). Alleen een proef. De signaal-drempels (en dus de ID's) en `telt_als_melding` zijn niet veranderd, en `dashboard/` en `uitvoer_gemeente/` zijn niet aangeraakt. Er is niet met drempels geschoven: alleen de vooraf afgesproken varianten zijn doorgerekend.

## Uitkomst in het kort

**Variant B ("in 2025 duidelijk groen") haalt de meeste foute meldingen weg zonder een terechte te raken.**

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

## Gemeente (zonder beoordelingen)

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

## Per melding in het testgebied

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

## Wat opvalt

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

## Werkwijze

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
- **Uitvoer:** `uitvoer_ndvi_meerjaren/` (`testgebied_per_melding.csv` en `.md`, `varianten.md`, `gemeente.md`).

## Conclusie

B is de enige losse regel die in het testgebied foute meldingen weghaalt zonder een terechte te raken: van 54,5% naar 37,5% onterecht. In de gemeente is B ook de voorzichtigste regel: 48 van de 434 meldingen "mogelijk verhard" vallen weg. Een infraroodgrens op 2026 alleen (A) voegt in het testgebied niets toe aan B. Op 0,10 haalt die grens een terechte melding weg, en in de gemeente veel meer meldingen waarvan niet bekend is of ze fout zijn.

Voordat B echt wordt ingevoerd, is het verstandig om een steekproef te beoordelen van de 48 gemeentemeldingen die B zou weghalen. Hoeveel daarvan terecht waren, is nu nog onbekend.
