# =============================================================================
# WAT DOET DIT SCRIPT? (ronde 9)
# Toetst de infraroodcheck (NDVI_MEDIAAN_MAX, SCHADUW_MAX_AANDEEL) op alle
# handmatige beoordelingen: het aandeel onterecht onder de beoordeelde
# meldingen vóór en na de check, en welke terechte meldingen wegvallen.
#
# "Voor" = telde als melding zonder de infraroodcheck: telt_als_melding, of
# weggevallen met infraroodcheck "begroeid" (de check is het enige wat in
# ronde 9 aan telt_als_melding is veranderd). "Na" = telt_als_melding nu.
# Gekoppeld op lokaal_id en type. Beoordeelde signalen die vóór de check al
# geen melding waren (bijv. groen afgenomen, X-...), tellen niet mee.
# Percentage onterecht = onterecht / (terecht + onterecht); onzeker apart.
#
# Gebruik:
#   python toets_beoordelingen.py
#   (standaard: testgebied data/beoordelingen_2026-12-07.csv tegen
#    dashboard/meldingen_alle_v3.geojson, steekproef
#    data/beoordelingen_steekproef_2026-12-10.csv tegen
#    uitvoer_gemeente/dashboard/meldingen_alle_v3.geojson)
# =============================================================================
import csv
import json
from pathlib import Path

MAP = Path(__file__).resolve().parent
SETS = [('Testgebied', 'data/beoordelingen_2026-12-07.csv', 'dashboard/meldingen_alle_v3.geojson'),
        ('Steekproef gemeente', 'data/beoordelingen_steekproef_2026-12-10.csv',
         'uitvoer_gemeente/dashboard/meldingen_alle_v3.geojson')]


def pct(a, b):
    return f'{a / b:.1%}'.replace('.', ',') if b else '-'


def toets(beoordelingen, meldingen):
    with open(MAP / beoordelingen, encoding='utf-8-sig', newline='') as fh:
        rijen = list(csv.DictReader(fh, delimiter=';'))
    per = {(f['properties']['lokaal_id'], f['properties']['type']): f['properties']
           for f in json.loads((MAP / meldingen).read_bytes())['features']}
    uit = []
    for r in rijen:
        p = per.get((r['lokaal_id'], r['type']))
        if p is None:
            raise SystemExit(f"FOUT: {r['id']} ({r['lokaal_id']}, {r['type']}) niet gevonden in {meldingen}")
        if p['id'] != r['id']:
            raise SystemExit(f"FOUT: {r['id']} heeft nu ID {p['id']}; de ID's zijn veranderd")
        voor = p['telt_als_melding'] or p.get('infraroodcheck') == 'begroeid'
        if voor:
            uit.append({'id': r['id'], 'oordeel': r['status'], 'na': p['telt_als_melding'],
                        'ndvi_mediaan': p.get('ndvi_mediaan'), 'schaduw': p.get('schaduw_aandeel'),
                        'check': p.get('infraroodcheck')})
    return uit


def regel(naam, groep):
    tel = lambda g, o: sum(r['oordeel'] == o for r in g)
    na = [r for r in groep if r['na']]
    weg = [r for r in groep if not r['na']]
    return (f"| {naam} | {len(groep)} | {tel(groep, 'terecht')} / {tel(groep, 'onterecht')} / {tel(groep, 'onzeker')} | "
            f"**{pct(tel(groep, 'onterecht'), tel(groep, 'onterecht') + tel(groep, 'terecht'))}** | "
            f"{len(na)} | {tel(na, 'terecht')} / {tel(na, 'onterecht')} / {tel(na, 'onzeker')} | "
            f"**{pct(tel(na, 'onterecht'), tel(na, 'onterecht') + tel(na, 'terecht'))}** | "
            f"{', '.join(r['id'] for r in weg if r['oordeel'] == 'terecht') or '-'} |"), weg


def main():
    regels = ['| Set | Meldingen voor | t / o / ? | % onterecht voor | Meldingen na | t / o / ? | % onterecht na | Terecht weggevallen |',
              '| --- | --- | --- | --- | --- | --- | --- | --- |']
    alle, details = [], []
    for naam, b, m in SETS:
        groep = toets(b, m)
        alle += groep
        tekst, weg = regel(naam, groep)
        regels.append(tekst)
        details += [f"- {naam}: {r['id']} ({r['oordeel']}, mediaan NDVI {r['ndvi_mediaan']:.2f}, schaduw {r['schaduw']:.0%})".replace('.', ',')
                    for r in weg]
        schaduw = [r for r in groep if r['check'] == 'schaduw']
        details += [f"- {naam}: {r['id']} blijft door schaduw ({r['oordeel']})" for r in schaduw]
    regels.append(regel('Samen', alle)[0])
    print('\n'.join(regels))
    print('\n"t / o / ?" = terecht / onterecht / onzeker; % onterecht = onterecht / (terecht + onterecht).\n')
    print('Weggevallen (begroeid volgens infrarood):')
    print('\n'.join(details) or '- geen')


if __name__ == '__main__':
    main()
