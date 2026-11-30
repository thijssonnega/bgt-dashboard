# =============================================================================
# WAT DOET DIT SCRIPT? (proef, ronde 5)
# Zet de handmatige beoordeling van de meldingen naast het AHN-oordeel.
# Zo zie je of de AHN-check de foute meldingen herkent ("begroeiing aanwezig")
# en hoeveel terechte meldingen hij ten onrechte zou wegfilteren.
# De drempel AHN_MIN_AANDEEL wordt NIET aangepast: het script laat alleen zien
# hoe het uitpakt bij de waarde uit drempels.json en ter vergelijking bij 0,20
# en 0,50.
#
# WAT GAAT ERIN?
# - beoordelingen.csv: de CSV-export van het dashboard (kolommen id, status,
#   notitie, ...) of een eigen bestand met kolommen id, oordeel/status en
#   oorzaak/notitie. Scheidingsteken ; of ,. "onterecht" telt als "fout".
# - dashboard/meldingen_alle_v3.geojson (met ahn_oordeel per signaal).
#
# WAT KOMT ERUIT?
# - Een tabel in Markdown (voor de README) en de tellingen, in het venster.
#
# Gebruik:
#   python vergelijk_ahn.py beoordelingen.csv
# =============================================================================
import argparse
import csv
import json
from pathlib import Path

import drempels as dr

# Andere schrijfwijzen van hetzelfde oordeel
OORDEEL = {'terecht': 'terecht', 'onterecht': 'fout', 'fout': 'fout', 'onzeker': 'onzeker'}


# Leest de beoordelingen. Kolomnamen zonder hoofdletters; het eerste passende
# kolomnaam-alternatief wordt gebruikt.
def lees_beoordelingen(pad):
    tekst = Path(pad).read_text(encoding='utf-8-sig')
    scheiding = ';' if tekst.splitlines()[0].count(';') >= tekst.splitlines()[0].count(',') else ','
    rijen = list(csv.DictReader(tekst.splitlines(), delimiter=scheiding))
    kies = lambda r, *namen: next((r[k] for k in r if k and k.strip().lower() in namen and r[k] is not None), '')
    uit = {}
    for r in rijen:
        i = kies(r, 'id').strip()
        o = OORDEEL.get(kies(r, 'oordeel', 'status', 'beoordeling', 'mijn oordeel').strip().lower())
        if i and o:
            uit[i] = {'oordeel': o, 'oorzaak': kies(r, 'oorzaak', 'notitie', 'reden').strip()}
    return uit


def main():
    parser = argparse.ArgumentParser(description='Vergelijk de handmatige beoordeling met het AHN-oordeel.')
    parser.add_argument('beoordelingen', help='beoordelingen.csv')
    parser.add_argument('--meldingen', default='dashboard/meldingen_alle_v3.geojson')
    dr.voeg_argumenten_toe(parser)
    args = parser.parse_args()
    d = dr.laad(args.drempels, args.drempel)
    drempel = dr.waarde(d, 'ahn_proef', 'AHN_MIN_AANDEEL')
    beoordeling = lees_beoordelingen(args.beoordelingen)
    features = {f['properties']['id']: f['properties']
                for f in json.loads(Path(args.meldingen).read_text(encoding='utf-8'))['features']}
    ontbreekt = sorted(set(beoordeling) - set(features))
    if ontbreekt:
        print(f'LET OP: {len(ontbreekt)} beoordeelde ID\'s staan niet in {args.meldingen}: {ontbreekt}')

    print('| ID | Mijn oordeel | Oorzaak | ahn_oordeel | Aandeel 0,5–15 m | Mediaanhoogte |')
    print('| --- | --- | --- | --- | --- | --- |')
    rijen = []
    for i in sorted(beoordeling):
        if i not in features:
            continue
        p, b = features[i], beoordeling[i]
        # Alleen signalen waar AHN iets over zegt (mogelijk verhard); n.v.t. telt niet mee.
        if p.get('ahn_oordeel') in (None, 'n.v.t.'):
            print(f"(overgeslagen: {i}, {p['type']}, ahn_oordeel {p.get('ahn_oordeel')})")
            continue
        a, h = p.get('ahn_aandeel_begroeiing'), p.get('ahn_mediaan_hoogte_m')
        rijen.append((b['oordeel'], a))
        print(f"| {i} | {b['oordeel']} | {b['oorzaak'] or '-'} | {p.get('ahn_oordeel', '-')} | "
              f"{'-' if a is None else f'{a:.0%}'} | {'-' if h is None else f'{h:.2f} m'} |")

    # Hoeveel krijgen "begroeiing aanwezig" per oordeel, bij 0,20 / drempel / 0,50?
    print()
    for t in sorted({0.20, drempel, 0.50}):
        tel = {}
        for oordeel in ('fout', 'onzeker', 'terecht'):
            groep = [a for o, a in rijen if o == oordeel]
            tel[oordeel] = (sum(a is not None and a >= t for a in groep), len(groep))
        print(f"AHN_MIN_AANDEEL {t:.2f}{' (drempels.json)' if t == drempel else ''}: 'begroeiing aanwezig' bij "
              + ', '.join(f'{o} {n} van {m}' for o, (n, m) in tel.items())
              + f" -> ten onrechte weggefilterd (terecht): {tel['terecht'][0]}")


if __name__ == '__main__':
    main()
