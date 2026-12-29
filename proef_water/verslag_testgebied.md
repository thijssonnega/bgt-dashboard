# Proef: is BGT-water nog water? Uitkomst testgebied (29-12-2026)

Alleen een proef. Het dashboard, `drempels.json` en main zijn niet veranderd. De hele gemeente is nog niet gemeten, alleen geteld (onderaan).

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

## Telling hele gemeente (29-12-2026, zonder luchtfoto's)
Alleen geteld, niets gemeten. Bron: BGT waterdeel via PDOK (stand 29-12-2026 15:33 UTC), actuele vlakken die de gemeentegrens raken of erbinnen liggen (zelfde selectie als `meetronde_gemeente.py`). Script: `python tel_gemeente.py`.

| Bronhouder | Naam | < 1 m | 1-2 m | 2-5 m | >= 5 m | Totaal |
|---|---|---|---|---|---|---|
| W0636 | Hoogheemraadschap De Stichtse Rijnlanden | 42 | 351 | 777 | 187 | 1357 |
| G0353 | Gemeente IJsselstein | 2 | 11 | 17 | 6 | 36 |
| L0002 | Rijkswaterstaat | 0 | 1 | 2 | 23 | 26 |
| G0344 | Gemeente Utrecht | 0 | 0 | 1 | 0 | 1 |
| **Totaal** | | **44** | **363** | **797** | **216** | **1420** |

**Van de gemeente zelf (G0353): 36 vlakken, waarvan 23 breder dan 2 m.**

| Type (G0353) | < 1 m | 1-2 m | 2-5 m | >= 5 m | Totaal | Breder dan 2 m |
|---|---|---|---|---|---|---|
| waterloop | 1 | 9 | 5 | 3 | 18 | 8 |
| watervlakte | 0 | 0 | 0 | 3 | 3 | 3 |
| greppel, droge sloot | 1 | 2 | 12 | 0 | 15 | 12 |

- Een "greppel, droge sloot" hoeft volgens de BGT geen water te bevatten. Zonder dat type blijven er 21 gemeentevlakken over, waarvan 11 breder dan 2 m.
- Breedte is een berekende gemiddelde breedte (rechthoek met zelfde omtrek en oppervlakte), geen gemeten breedte. Rond de 2 m is dat gevoelig: 3 gemeentevlakken liggen tussen 1,9 en 2,1 m, waarvan 2 boven 2 m.
- 56 van de 1420 vlakken liggen voor de helft of meer buiten de gemeente, waarvan 25 er vrijwel alleen aan raken (minder dan 1% erin). Alle 36 vlakken van G0353 liggen er voor meer dan de helft in.
- Namen: IJsselstein en Utrecht zijn gecontroleerd in de gemeentenlaag van PDOK. PDOK noemt De Stichtse Rijnlanden als waterbeheerder in dit gebied. De officiele lijst die de codes W0636 en L0002 aan een naam koppelt is niet gevonden; vooral "Rijkswaterstaat" bij L0002 is dus niet bevestigd.

## Betalaag in het dashboard (29-12-2026)
Later op 29-12-2026 is een deel van de gemeente wel gemeten: 231 vlakken (21 eigen, 210 brede van anderen). Uitkomst en beperkingen staan in `CHANGELOG.md`, ronde 14; de meting per vlak in `uitvoer_gemeente/water_beta.csv`. De vlakken worden daar in hun geheel gemeten. De vier vlakken die helemaal in het testgebied liggen krijgen dezelfde oordelen als hierboven; drie van de vier andere wijken in minstens een jaar af, omdat hier maar een deel is gemeten.
