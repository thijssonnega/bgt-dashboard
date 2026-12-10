# Uitleg: voeg_samen.py

## 1. Hoe werkt het script, van begin tot eind?

1. Het script krijgt twee of meer meldingenbestanden. Standaard zijn dat de BGT-controles en de groenmeldingen.
2. Het leest elk bestand en maakt er een sha256-vingerafdruk van.
3. Optioneel leest het een JSON-bestand met nieuwe namen en uitleg voor bepaalde soorten meldingen, en controleert of dat goed is ingevuld.
4. Het controleert of de opgegeven soorten (bij `--zonder-type` en `--vervang-typen`) echt bestaan en elkaar niet tegenspreken.
5. Het eerste bestand is de basis: de metadata daarvan wordt overgenomen.
6. Per bestand wordt gecontroleerd of het van dezelfde BGT-data komt, en of een soort melding overal dezelfde betekenis heeft.
7. De meldingen worden achter elkaar gezet, behalve de soorten die weggelaten moeten worden.
8. Daarna volgen drie eindcontroles: geen dubbele nummers, het totaal klopt, en elke soort heeft een beschrijving.
9. De metadata wordt bijgewerkt met de nieuwe tellingen en een lijst van alle bronbestanden.
10. Het resultaat wordt weggeschreven (nooit over een bestaand bestand heen) en er komt een overzicht in het venster.

## 2. De 5 belangrijkste keuzes

1. **Stoppen bij elke twijfel.** Bij elk probleem stopt het script met `sys.exit` en een duidelijke foutmelding, en schrijft het niets. Een half kloppend bestand in het dashboard is erger dan geen bestand.
2. **Controle op dezelfde werkset via sha256.** Meldingen van verschillende versies van de BGT-data passen niet bij elkaar. De vingerafdruk in de metadata maakt dat controleerbaar.
3. **Unieke nummers via beginletters.** Elk script gebruikt een eigen beginletter (M, G, V, W, ...). Het script controleert dat er na het samenvoegen geen dubbele nummers zijn.
4. **Vervangen van teksten alleen bewust, en met spoor.** Met `--vervang-typen` mag je label en uitleg veranderen, maar de oude teksten worden bewaard in `metadata.vervangen_typen`. De ernst mag niet veranderen, omdat die ook in elke losse melding staat.
5. **Herkomst bewaren.** In `samengevoegd_uit` staat per bronbestand de naam, vingerafdruk, aantal en drempels. Is een bron zelf al samengevoegd, dan blijft ook díe herkomst bewaard. Zo kun je een samengevoegd bestand opnieuw samenvoegen zonder informatie te verliezen.

## 3. Oefenvragen

**V: Wat gebeurt er als je een bestand toevoegt dat van andere BGT-data komt?**
A: Het script ziet dat de `sha256_bronbestand` niet gelijk is aan die van het eerste bestand en stopt met een foutmelding.

**V: Waarom mag de ernst niet veranderen met `--vervang-typen`, maar de uitleg wel?**
A: De ernst staat ook in elke losse melding. Verander je hem alleen in de metadata, dan zegt het dashboard twee verschillende dingen. De uitleg staat alleen in de metadata.

**V: Waarom bestaan er beginletters zoals M- en G- in de meldingnummers?**
A: Elk script nummert vanaf 1. Zonder eigen beginletter zouden er na het samenvoegen twee meldingen "0001" zijn. Het script controleert hier ook op.

**V: Waarom kun je een soort niet tegelijk weglaten en vervangen?**
A: Dat is tegenstrijdig: weglaten betekent "niet opnemen", vervangen betekent "wel opnemen met andere tekst". Het script stopt liever dan te raden wat je bedoelt.

**V: Waarom wordt het aantal meldingen achteraf nog eens nagerekend?**
A: Als extra veiligheid. Het totaal moet gelijk zijn aan de optelsom per bronbestand. Klopt dat niet, dan is er onderweg iets misgegaan.
