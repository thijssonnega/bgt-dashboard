# =============================================================================
# WAT DOET DIT SCRIPT? (meetronde gemeente)
# Trekt een willekeurige, herhaalbare steekproef van meldingen buiten het
# testgebied, om met de hand te beoordelen in het dashboard van
# uitvoer_gemeente/.
# - Bron: uitvoer_gemeente/dashboard/meldingen_alle_v3.geojson, alleen signalen
#   met telt_als_melding = true.
# - "Buiten het testgebied": het lokaal_id staat niet in de werkset van het
#   testgebied (data/BGT_testgebied_actueel.geojson, 824 vlakken).
# - Vaste seed (SEED), dus elke keer dezelfde lijst. Zijn er minder meldingen
#   dan AANTAL, dan komen ze allemaal in de lijst.
# - Uitvoer: uitvoer_gemeente/steekproef_buiten_testgebied.csv (; gescheiden,
#   UTF-8), met lege kolommen status, notitie en door voor de beoordeling.
#
# Gebruik: python steekproef_gemeente.py
# =============================================================================
import csv
import json
import random
from pathlib import Path

from shapely.geometry import shape

MAP = Path(__file__).resolve().parent
MELDINGEN = MAP / 'uitvoer_gemeente' / 'dashboard' / 'meldingen_alle_v3.geojson'
TESTGEBIED = MAP / 'data' / 'BGT_testgebied_actueel.geojson'
UIT = MAP / 'uitvoer_gemeente' / 'steekproef_buiten_testgebied.csv'
SEED = 20261207
AANTAL = 40


def main():
    test = {f['properties']['lokaal_id'] for f in json.loads(TESTGEBIED.read_bytes())['features']}
    fs = [f for f in json.loads(MELDINGEN.read_bytes())['features']
          if f['properties']['telt_als_melding'] and f['properties']['lokaal_id'] not in test]
    fs.sort(key=lambda f: f['properties']['id'])
    gekozen = fs if len(fs) <= AANTAL else random.Random(SEED).sample(fs, AANTAL)
    gekozen.sort(key=lambda f: f['properties']['id'])
    kol = ['nr', 'id', 'lokaal_id', 'type', 'ernst', 'bronhouder', 'fysiek_voorkomen', 'plus_fysiek_voorkomen',
           'oppervlakte_m2', 'score_vlak', 'opencv_oordeel', 'ahn_oordeel', 'eerder_groen', 'lon', 'lat',
           'toelichting', 'reden_melding', 'status', 'notitie', 'door']
    with open(UIT, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=kol, delimiter=';', extrasaction='ignore')
        w.writeheader()
        for i, f in enumerate(gekozen, 1):
            p = f['properties']
            punt = shape(f['geometry']).representative_point()
            w.writerow({**p, 'nr': i, 'lon': round(punt.x, 6), 'lat': round(punt.y, 6),
                        'status': '', 'notitie': '', 'door': ''})
    soorten = {}
    for f in gekozen:
        soorten[f['properties']['type']] = soorten.get(f['properties']['type'], 0) + 1
    print(f'{len(fs)} meldingen buiten het testgebied; steekproef {len(gekozen)} (seed {SEED}) -> {UIT}')
    print('  per soort: ' + ', '.join(f'{t} {n}' for t, n in sorted(soorten.items())))


if __name__ == '__main__':
    main()
