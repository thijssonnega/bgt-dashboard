# Uitleg: groensignaal.py

## 1. Hoe werkt het script, van begin tot eind?

1. Het script leest de BGT-groenvlakken en rekent de rechthoek van het testgebied om naar RD New (meters), afgerond op hele pixels van 25 cm.
2. Het downloadt bij PDOK de luchtfoto's (kleur en infrarood) in tegels van maximaal 2000 pixels, plakt die aan elkaar en slaat ze op als GeoTIFF. Een foto die al op de computer staat, wordt opnieuw gebruikt.
3. Voor elk BGT-vlak pakt het alleen de pixels die binnen het vlak liggen (met een masker).
4. Per pixel berekent het de ExG (hoe groen is de kleur) en de NDVI (hoeveel infrarood ten opzichte van rood).
5. Per vlak vat het die samen in gemiddelde, mediaan en aandeel "groene" pixels boven de drempel (ExG 0,07, NDVI 0,25).
6. Het controleert of de infraroodbanden in de goede volgorde staan; anders stopt het.
7. In de gewone stand geeft het een melding "mogelijk verhard" als beide metingen minder dan 20% groen zien, en "tegenstrijdig" als de ene veel en de andere bijna geen groen ziet.
8. In de vergelijkstand rekent het dit voor twee jaren uit en berekent per vlak een verwachting: het oude aandeel plus de mediane stijging van dezelfde soort groen.
9. Wijken ExG en NDVI allebei minstens 0,40 dezelfde kant op af van die verwachting, dan komt er een melding "groen afgenomen" of "groen toegenomen".
10. Alles gaat naar een CSV-tabel en een GeoJSON-meldingenbestand in hetzelfde formaat als maak_meldingen.py, met metadata over foto's, drempels en seizoen.

## 2. De 5 belangrijkste keuzes

1. **Twee metingen in plaats van één (ExG én NDVI).** Kleur alleen wordt misleid door schaduw. Infrarood alleen is een andere vlucht met eigen fouten. Een melding komt pas als beide hetzelfde zeggen. Zijn ze het oneens, dan wordt dat juist apart gemeld.
2. **Drempels gekozen met data, niet op gevoel.** De pixeldrempels komen uit de Otsu-methode (de beste scheiding tussen groen en niet-groen in dit gebied). De vlakdrempel 0,20 en de verschildrempel 0,40 zijn gekozen na een gevoeligheidstest. De resultaten van die tests staan in de code.
3. **Corrigeren voor het seizoen bij het vergelijken van jaren.** 2025 is met kale bomen gefotografeerd en 2026 met bomen in blad. Een ruw verschil zou vooral het seizoen meten (500+ vlakken "toegenomen"). Daarom wordt vergeleken met wat je verwacht voor die soort groen.
4. **Mediaan in plaats van gemiddelde.** Voor de stijging per soort en de spreiding (MAD) wordt de mediaan gebruikt. Zo verstoren de paar vlakken die echt veranderd zijn de "gewone" verandering niet.
5. **Voorzichtig en herhaalbaar.** Vlakken met te weinig pixels (minder dan 1 m²) of minder dan 80% op de foto worden overgeslagen. Er wordt een vast fotojaar gebruikt in plaats van "Actueel". Foto's worden hergebruikt, bestaande uitvoer wordt nooit overschreven en de herkomst staat in de metadata.

## 3. Oefenvragen

**V: Wat is het verschil tussen ExG en NDVI, en waarom gebruik je ze allebei?**
A: ExG meet hoe groen de kleur is op een gewone foto. NDVI meet hoeveel infrarood licht er wordt weerkaatst ten opzichte van rood; planten weerkaatsen veel infrarood. ExG zakt weg in schaduw en NDVI minder, dus samen zijn ze betrouwbaarder dan elk apart.

**V: Waarom deel je bij ExG eerst door R+G+B?**
A: Dan telt alleen de verhouding tussen de kleuren en niet hoe licht of donker een pixel is. Een groen grasveld in de schaduw blijft dan groen.

**V: Waarom vergelijk je bij twee jaren niet gewoon het ruwe verschil?**
A: Omdat de foto's in een ander seizoen zijn gemaakt. In 2025 zijn de bomen kaal en in 2026 in blad, dus bijna alles lijkt groener. Door te vergelijken met de gewone stijging van dezelfde soort groen meet je echte veranderingen in plaats van het seizoen.

**V: Hoe is de drempel van 0,40 voor verandering gekozen?**
A: De gewone spreiding van de afwijking (1,4826 × MAD) is 0,33 voor ExG en 0,28 voor NDVI. 0,40 ligt daar net boven. De gevoeligheidstest liet zien dat 0,30 te veel meldingen geeft en 0,60 bijna geen.

**V: Wat doet de bandcontrole, en waarom stopt het script als die mislukt?**
A: In groenvlakken moet infrarood hoger zijn dan rood. Is dat niet zo, dan zijn de banden waarschijnlijk verwisseld en is elke NDVI fout. Dan is het beter te stoppen dan honderden foute meldingen te maken.
