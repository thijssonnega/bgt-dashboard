# Proef: is BGT-water nog water? Uitkomst testgebied (29-12-2026)

Alleen een proef. Het dashboard, `drempels.json` en main zijn niet veranderd. De hele gemeente is nog niet gedaan.

**Conclusie: met deze vaste grens werkt het op open breed water, maar niet op ondiepe, smalle sloten.** Er zijn 0 kandidaten. Dat bewijst niet dat er niets veranderd is, want 21 van de 39 vlakken zijn niet te beoordelen en 9 van de 10 vlakken "nooit water" zijn op de foto (gezien door Claude, niet door een medewerker) gewoon een sloot.

## Vlakken
39 actuele waterdelen raken het testgebied; 25 liggen er voor minstens 80% in. Van de rest is alleen het deel in het gebied gemeten.

| Breedte (rechthoek met zelfde omtrek en oppervlakte) | Aantal | Te smal | Water in 2025 en 2026 | Wisselend | Nooit water | Nooit te beoordelen |
|---|---|---|---|---|---|---|
| < 1 m | 0 | 0 | 0 | 0 | 0 | 0 |
| 1-2 m | 12 | 0 | 1 | 2 | 6 | 3 |
| 2-5 m | 18 | 0 | 2 | 0 | 4 | 12 |
| >= 5 m | 9 | 0 | 3 | 0 | 0 | 6 |

Type: 37 waterloop, 2 watervlakte. Bronhouder: 37 W0636, 2 L0002.

## Grens (vastgelegd in commit 48d252c, voor het meten van smalle vlakken)
Zie `grenzen_water.json`. De mediaan NIR beslist; NDVI alleen scheidt water slecht van weg. Op blokken van 5 x 5 m:

| Jaar | NIR-grens | Breed water goed | Weg ziet eruit als water | Groen ziet eruit als water |
|---|---|---|---|---|
| 2022 | 80 | 96,7% | 11,2% | 0,8% |
| 2023 | 57 | 95,3% | 19,7% | 3,0% |
| 2024 | 88 | 92,0% | 28,6% | 4,8% |
| 2025 | 53 | 97,4% | 2,0% | 0,4% |
| 2026 | 83 | 90,7% | 6,9% | 0,5% |

Dezelfde blokken zijn gebruikt om de grens te kiezen, dus dit is de gunstige kant. Met steeds een water weggelaten was het slechtste water 63% goed (2024) tot 91% (2025).

## Beperkingen
- Infrarood 2022-2024 is een zomervlucht (15 mei - 15 aug), 2025 en 2026 januari-juni. RGB en infrarood zijn in 2022-2024 dus op andere dagen gemaakt. Meer groen op het water in 2022-2024 kan alleen seizoen zijn, en dat maakt "eerder water" moeilijker te vinden.
- Ondiep of troebel slootwater heeft een hogere NIR dan breed water en wordt dan "begroeid" of "verhard of kaal". In 2025 heeft het dezelfde NDVI als asfalt.
- Bomenregel: 21 vlakken vallen af omdat meer dan de helft binnen 2 m van iets hoogs ligt. Bij grote wateren is dat te streng. Zonder die helft-eis (minstens 16 vrije pixels) zijn het er 7, met 10 x water, 16 x nooit water, 6 x wisselend en nog steeds 0 kandidaten.
- AHN-hoogte komt van PDOK (volgens de README AHN4); de inwindatum kon nu niet worden gecontroleerd.
- De grens rust op 6 brede wateren uit een klein gebied.

## Beoordelingspagina
Er zijn geen kandidaten en maar 6 vlakken "water in 2025 en 2026". Afwijkend van de opdracht staan daarom alle 18 vlakken met minstens een oordeel door elkaar op de pagina (seed 20261229). De sleutel staat in `uitvoer_testgebied/sleutel_beoordeling.csv`; kijk daar pas in na het beoordelen.

## Opnieuw draaien
`python haal_water.py`, `python ijk_breed_water.py`, `python meet_water.py`, `python maak_beoordeling.py`. Downloads komen in `WATER_DATA` (standaard `~/bgt_water_data`), buiten de repo. `ijk_breed_water.py` geeft alleen een voorstel; de vaste waarden staan in `grenzen_water.json`.
