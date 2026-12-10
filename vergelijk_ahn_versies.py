# =============================================================================
# WAT DOET DIT SCRIPT? (AHN6-proef)
# Zet per handmatig beoordeelde melding "mogelijk verhard" het AHN4- en het
# AHN6-oordeel naast elkaar, en rekent uit wat het percentage onterecht zou
# worden als AHN als filter werd gebruikt ("begroeiing aanwezig" -> weg).
# Alleen een proef: telt_als_melding verandert niet, drempels ook niet.
#
# Koppelen gaat op lokaal_id (het BGT-vlak), niet op het meldings-ID, omdat
# de ID's per run kunnen verschillen. Alleen type mogelijk_verhard: hetzelfde
# vlak kan ook een signaal "groen afgenomen" hebben.
#
# WAT GAAT ERIN?
# - beoordelingen.csv (dashboard-export: id, lokaal_id, type, status, notitie)
# - AHN4: dashboard/meldingen_alle_v3.geojson (ahn_oordeel per signaal)
# - AHN6: uitvoer_ahn6/meldingen_groen.geojson (groensignaal.py --ahn-map data/ahn6)
#
# WAT KOMT ERUIT?
# - Een Markdown-bestand met de tabel en de percentages (--uitvoer), en
#   dezelfde tekst in het venster.
#
# Gebruik:
#   python vergelijk_ahn_versies.py data/beoordelingen_2026-12-07.csv
# =============================================================================
import argparse
import csv
import json
from pathlib import Path

import drempels as dr

TYPE = 'mogelijk_verhard'
OORDEEL = {'terecht': 'terecht', 'onterecht': 'onterecht', 'fout': 'onterecht', 'onzeker': 'onzeker'}


def lees_beoordelingen(pad):
    tekst = Path(pad).read_text(encoding='utf-8-sig')
    kop = tekst.splitlines()[0]
    rijen = csv.DictReader(tekst.splitlines(), delimiter=';' if kop.count(';') >= kop.count(',') else ',')
    uit = {}
    for r in rijen:
        if r.get('type') == TYPE and OORDEEL.get((r.get('status') or '').strip().lower()):
            uit[r['lokaal_id']] = {'id': r['id'], 'oordeel': OORDEEL[r['status'].strip().lower()],
                                   'notitie': (r.get('notitie') or '').strip()}
    return uit


def per_vlak(pad):
    d = json.loads(Path(pad).read_text(encoding='utf-8'))
    return {f['properties']['lokaal_id']: f['properties'] for f in d['features'] if f['properties']['type'] == TYPE}, \
        d.get('metadata', {})


def pct(a, b):
    return f'{a / b:.1%}'.replace('.', ',') if b else '-'


def aandeel(p):
    a = p.get('ahn_aandeel_begroeiing')
    return '-' if a is None else f'{a:.0%}'


# Percentage onterecht als "begroeiing aanwezig" wordt weggefilterd.
def als_filter(rijen, sleutel):
    over = [r for r in rijen if r[sleutel] != 'begroeiing aanwezig']
    weg = [r for r in rijen if r[sleutel] == 'begroeiing aanwezig']
    n_on = sum(r['oordeel'] == 'onterecht' for r in over)
    return {'over': len(over), 'onterecht': n_on, 'pct': pct(n_on, len(over)),
            'weg_terecht': [r['id'] for r in weg if r['oordeel'] == 'terecht'],
            'weg_onterecht': [r['id'] for r in weg if r['oordeel'] == 'onterecht']}


def main():
    parser = argparse.ArgumentParser(description='Vergelijk het AHN4- en AHN6-oordeel met de handmatige beoordeling.')
    parser.add_argument('beoordelingen')
    parser.add_argument('--ahn4', default='dashboard/meldingen_alle_v3.geojson')
    parser.add_argument('--ahn6', default='uitvoer_ahn6/meldingen_groen.geojson')
    parser.add_argument('--uitvoer', default='uitvoer_ahn6/vergelijking_ahn4_ahn6.md')
    dr.voeg_argumenten_toe(parser)
    args = parser.parse_args()
    d = dr.waarden(dr.laad(args.drempels, args.drempel), 'ahn_proef')
    beoordeling = lees_beoordelingen(args.beoordelingen)
    ahn4, _ = per_vlak(args.ahn4)
    ahn6, meta6 = per_vlak(args.ahn6)
    info6 = meta6.get('ahn_proef', {})
    if info6.get('ahn_versie') != 'AHN6':
        raise SystemExit(f"FOUT: {args.ahn6} is niet met AHN6 gemaakt (ahn_versie {info6.get('ahn_versie')}).")
    if info6.get('drempels') != d:
        raise SystemExit(f"FOUT: andere drempels in {args.ahn6}: {info6.get('drempels')} (drempels.json: {d}).")

    regels = [f'Drempels (drempels.json, niet aangepast): AHN_MIN_HOOGTE {d["AHN_MIN_HOOGTE"]:g} m, '
              f'AHN_MAX_HOOGTE {d["AHN_MAX_HOOGTE"]:g} m, AHN_MIN_AANDEEL {d["AHN_MIN_AANDEEL"]:.2f}.', '',
              '| ID | lokaal_id | Oordeel | Notitie | AHN4 | AHN4 aandeel | AHN6 | AHN6 aandeel | AHN6 mediaan | Verandert |',
              '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    rijen = []
    for lid, b in sorted(beoordeling.items(), key=lambda kv: kv[1]['id']):
        p4, p6 = ahn4.get(lid), ahn6.get(lid)
        if p4 is None or p6 is None:
            raise SystemExit(f"FOUT: {b['id']} ({lid}) ontbreekt in {'AHN4' if p4 is None else 'AHN6'}-uitvoer.")
        r = {**b, 'ahn4': p4.get('ahn_oordeel'), 'ahn6': p6.get('ahn_oordeel')}
        rijen.append(r)
        m = p6.get('ahn_mediaan_hoogte_m')
        regels.append(f"| {b['id']} | {lid[-8:]} | {b['oordeel']} | {b['notitie'] or '-'} | {r['ahn4']} | {aandeel(p4)} | "
                      f"{r['ahn6']} | {aandeel(p6)} | {'-' if m is None else f'{m:.2f} m'} | "
                      f"{'**ja**' if r['ahn4'] != r['ahn6'] else 'nee'} |")

    n, n_on = len(rijen), sum(r['oordeel'] == 'onterecht' for r in rijen)
    f4, f6 = als_filter(rijen, 'ahn4'), als_filter(rijen, 'ahn6')
    regels += ['', f'Beoordeelde meldingen mogelijk verhard: {n}, waarvan {n_on} onterecht.', '',
               '| | Meldingen over | Waarvan onterecht | Percentage onterecht | Terecht weggefilterd | Onterecht weggefilterd |',
               '| --- | --- | --- | --- | --- | --- |',
               f'| Zonder AHN-filter (nu) | {n} | {n_on} | {pct(n_on, n)} | - | - |']
    for naam, f in (('AHN4 als filter', f4), ('AHN6 als filter', f6)):
        regels.append(f"| {naam} | {f['over']} | {f['onterecht']} | {f['pct']} | "
                      f"{len(f['weg_terecht'])} ({', '.join(f['weg_terecht']) or '-'}) | "
                      f"{len(f['weg_onterecht'])} ({', '.join(f['weg_onterecht']) or '-'}) |")

    # Ter informatie: alle signalen mogelijk verhard (ook onbeoordeeld), AHN4 tegenover AHN6.
    gedeeld = sorted(set(ahn4) & set(ahn6))
    kruis = {}
    for lid in gedeeld:
        k = (ahn4[lid].get('ahn_oordeel'), ahn6[lid].get('ahn_oordeel'))
        kruis[k] = kruis.get(k, 0) + 1
    regels += ['', f'Alle signalen mogelijk verhard (ook niet beoordeeld): {len(gedeeld)} in beide '
               f'(AHN4-uitvoer {len(ahn4)}, AHN6-uitvoer {len(ahn6)}).', '', '| AHN4 | AHN6 | Aantal |', '| --- | --- | --- |']
    regels += [f'| {a} | {b} | {c} |' for (a, b), c in sorted(kruis.items(), key=lambda kv: -kv[1])]

    tekst = '\n'.join(regels) + '\n'
    print(tekst)
    Path(args.uitvoer).parent.mkdir(parents=True, exist_ok=True)
    Path(args.uitvoer).write_text(tekst, encoding='utf-8')
    print(f'-> {args.uitvoer}')


if __name__ == '__main__':
    main()
