# Uitleg: maak_meldingen.py

## 1. Hoe werkt het script, van begin tot eind?

1. Het script leest een GeoJSON-bestand met de groenvlakken uit de BGT voor het testgebied.
2. Alle vormen worden omgerekend van graden naar meters (RD New), zodat oppervlaktes in m² kloppen.
3. Daarna wordt elk vlak apart gecontroleerd: is de vorm geldig, zijn de vier verplichte velden ingevuld, staan er alleen toegestane woorden in, komt het id maar één keer voor?
4. Ook wordt gekeken of het vlak kleiner is dan 5 m², of de "plus"-soort ontbreekt en of het vlak de rand van het testgebied raakt.
5. Vervolgens worden vlakken in paren vergeleken op dubbele vormen en overlap. Een ruimtelijke index (STRtree) zorgt dat alleen buren met elkaar worden vergeleken.
6. Alle vlakken worden samengevoegd tot één vorm. Gaten daarin worden gemeld als "open ruimte".
7. De meldingen worden in een vaste volgorde gezet en krijgen een nummer (M-0001, M-0002, ...).
8. Bij het bestand komt metadata: welk bronbestand (met vingerafdruk), welke drempels en welke softwareversies.
9. Daarnaast maakt het script een kaartlaag met alle vlakken en hun soort groen voor het dashboard.
10. Beide bestanden worden weggeschreven, maar nooit over een bestaand bestand heen, en er komt een telling in het venster.

## 2. De 5 belangrijkste keuzes

1. **Een melding is een signaal, geen fout.** De drempels (5 m², 0,01 m²) zijn verkennend en geen officiële BGT-normen. Daarom heeft elke melding een ernst (hoog, laag, info) en uitleg, zodat een mens beslist.
2. **Rekenen in RD New (meters).** De data staat in graden, en in graden kun je geen m² berekenen. Daarom wordt alles eerst omgerekend naar het Nederlandse stelsel in meters.
3. **Ongeldige vlakken alleen tijdelijk herstellen.** Voor de overlapberekening wordt `make_valid` gebruikt, maar de oorspronkelijke data blijft ongewijzigd. Het ongeldige vlak krijgt al een eigen melding.
4. **STRtree voor de paarvergelijking.** Elk vlak met elk ander vlak vergelijken kost bij duizenden vlakken miljoenen berekeningen. De index zoekt snel alleen de vlakken in de buurt op.
5. **Reproduceerbaarheid.** Vaste sortering (zodat elke melding steeds hetzelfde nummer krijgt), afronden op 7 decimalen (ongeveer 1 cm) en een sha256-vingerafdruk van de bron zorgen dat je bij opnieuw draaien precies hetzelfde krijgt en kunt nagaan welke data is gebruikt.

## 3. Oefenvragen

**V: Waarom rekent het script de vormen om naar EPSG:28992?**
A: Omdat de data in graden staat en je in graden geen oppervlakte in m² kunt uitrekenen. RD New (EPSG:28992) werkt in meters.

**V: Waarom staat er `if j <= i: continue` in de overlapcontrole?**
A: Zo wordt elk paar maar één keer bekeken (A met B, niet ook B met A) en wordt een vlak niet met zichzelf vergeleken. Anders zou elke overlap dubbel gemeld worden.

**V: Is een "open ruimte"-melding een fout in de BGT?**
A: Niet per se. De werkset bevat alleen begroeide vlakken. Het gat kan dus een weg, pad of gebouw zijn. Daarom heeft deze melding de ernst "info".

**V: Waarom stopt het script als het uitvoerbestand al bestaat?**
A: Om te voorkomen dat eerder werk per ongeluk wordt overschreven. Je moet bewust een nieuwe naam kiezen of het oude bestand verwijderen.

**V: Waarom worden de meldingen gesorteerd voordat ze een nummer krijgen?**
A: Zodat dezelfde melding bij opnieuw draaien hetzelfde nummer krijgt. Dan kun je naar een melding verwijzen (bijv. M-0042) en blijft dat kloppen.
