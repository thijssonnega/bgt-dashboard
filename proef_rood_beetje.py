# =============================================================================
# WAT DOET DIT SCRIPT? (proef, aanvulling op de infraroodcheck van ronde 9)
# Rekent door wat er gebeurt als een melding "mogelijk verhard of kaal" ook
# vervalt wanneer de mediaan NDVI 2026 boven ROOD_BEETJE ligt (maar op of
# onder NDVI_MEDIAAN_MAX, 0,10) én AHN6 "begroeiing aanwezig" ziet (0,5 m, 30%).
# ROOD_BEETJE = 0,03 / 0,05 / 0,08, vooraf vastgelegd; niet zelf schuiven.
# Alleen een proef: er wordt niets ingevoerd, drempels en meldingen veranderen niet.
#
# Uitgangspunt is de huidige uitvoer (ronde 9): wat nu een melding is.
# Net als in ronde 9 telt een vervallen melding niet mee voor de score van het
# vlak; andere meldingen op hetzelfde vlak die daardoor onder het minimum
# zakken, worden apart geteld.
#
# WAT GAAT ERIN?
# - dashboard/ en uitvoer_gemeente/dashboard/meldingen_alle_v3.geojson
#   (ndvi_mediaan, ahn_oordeel = AHN6, telt_als_melding, score_vlak)
# - data/beoordelingen_2026-12-07.csv en data/beoordelingen_steekproef_2026-12-10.csv
#
# WAT KOMT ERUIT?
# - uitvoer_ndvi_meerjaren/rood_beetje.md, en dezelfde tekst in het venster.
#
# Gebruik:
#   python proef_rood_beetje.py
# =============================================================================
import csv
import json
from pathlib import Path

import drempels as dr

MAP = Path(__file__).resolve().parent
ROOD_BEETJE = (0.03, 0.05, 0.08)
SETS = [('Testgebied', 'data/beoordelingen_2026-12-07.csv', 'dashboard/meldingen_alle_v3.geojson'),
        ('Steekproef', 'data/beoordelingen_steekproef_2026-12-10.csv', 'uitvoer_gemeente/dashboard/meldingen_alle_v3.geojson')]


def nl(x, d=2):
    return '-' if x is None else f'{x:.{d}f}'.replace('.', ',')


def pct(a, b):
    return f'{a / b:.1%}'.replace('.', ',') if b else '-'


def lees(pad):
    return [f['properties'] for f in json.loads((MAP / pad).read_bytes())['features']]


def extra_weg(p, grens, max_ndvi):
    """Valt deze melding extra weg bij ROOD_BEETJE = grens?"""
    m = p.get('ndvi_mediaan')
    return (p['type'] == 'mogelijk_verhard' and p['telt_als_melding'] and m is not None
            and grens < m <= max_ndvi and p.get('ahn_oordeel') == 'begroeiing aanwezig')


def gevolg(props, grens, max_ndvi, minimum, gewicht):
    """Extra weggevallen mogelijk-verhard-meldingen, en andere meldingen op dezelfde vlakken die daardoor vervallen."""
    weg = [p for p in props if extra_weg(p, grens, max_ndvi)]
    verlies = {}
    for p in weg:
        verlies[p['lokaal_id']] = verlies.get(p['lokaal_id'], 0) + gewicht[p['ernst']]
    ook = [p for p in props if p['telt_als_melding'] and p['lokaal_id'] in verlies and not extra_weg(p, grens, max_ndvi)
           and p['score_vlak'] - verlies[p['lokaal_id']] < minimum]
    return weg, ook


def main():
    d = dr.laad()
    max_ndvi = dr.waarde(d, 'melding', 'NDVI_MEDIAAN_MAX')
    minimum, gewicht = dr.waarde(d, 'score', 'minimum'), dr.waarde(d, 'score', 'gewichten')
    data = {naam: lees(m) for naam, _, m in SETS}
    beoordeeld = {}
    for naam, b, _ in SETS:
        per = {(p['lokaal_id'], p['type']): p for p in data[naam]}
        with open(MAP / b, encoding='utf-8-sig', newline='') as fh:
            rijen = []
            for r in csv.DictReader(fh, delimiter=';'):
                p = per[(r['lokaal_id'], r['type'])]
                assert p['id'] == r['id'], (r['id'], p['id'])
                # Alleen wat vóór ronde 9 een melding was (zelfde basis als toets_beoordelingen.py).
                if p['telt_als_melding'] or p.get('infraroodcheck') == 'begroeid':
                    rijen.append({**r, 'notitie': r['notitie'].replace('\n', ' ').strip(), 'p': p})
        beoordeeld[naam] = rijen

    uit = [f'Uitgangspunt: ronde 9 (NDVI_MEDIAAN_MAX {nl(max_ndvi)}, AHN6 met AHN_MIN_HOOGTE 0,5 m en '
           f'AHN_MIN_AANDEEL 0,30). Extra regel: geen melding als {nl(max_ndvi)} >= mediaan NDVI > ROOD_BEETJE '
           'én AHN6 "begroeiing aanwezig".', '']

    # --- Per variant: beoordeelde meldingen ---
    uit += ['| Variant | Set | Extra weg: onterecht | Extra weg: terecht | Extra weg: onzeker | Over (t / o / ?) | % onterecht |',
            '| --- | --- | --- | --- | --- | --- | --- |']
    for grens in (None, *ROOD_BEETJE):
        naam_v = 'Nu (ronde 9)' if grens is None else f'ROOD_BEETJE {nl(grens)}'
        alle = []
        for naam, _, _ in SETS:
            rijen = beoordeeld[naam]
            alle += rijen
            uit.append(regel(naam_v, naam, rijen, grens, max_ndvi))
        uit.append(regel(naam_v, 'Samen', alle, grens, max_ndvi))

    # --- Gemeente ---
    gem = data['Steekproef']
    nu = sum(p['telt_als_melding'] for p in gem)
    uit += ['', f'Gemeente (nu {nu} meldingen):', '',
            '| Variant | Mogelijk verhard extra weg | Andere meldingen op dezelfde vlakken die vervallen | Meldingen over |',
            '| --- | --- | --- | --- |']
    for grens in ROOD_BEETJE:
        weg, ook = gevolg(gem, grens, max_ndvi, minimum, gewicht)
        ook_tekst = (' (' + ', '.join(f"{p['id']} {p['type']}" for p in ook) + ')') if ook else ''
        uit.append(f"| ROOD_BEETJE {nl(grens)} | {len(weg)} | {len(ook)}{ook_tekst} | {nu - len(weg) - len(ook)} |")
    # Testgebied: zelfde controle op andere meldingen
    for grens in ROOD_BEETJE:
        _, ook = gevolg(data['Testgebied'], grens, max_ndvi, minimum, gewicht)
        if ook:
            uit.append(f"Testgebied, ROOD_BEETJE {nl(grens)}: ook vervallen {[p['id'] for p in ook]}")

    # --- Per beoordeelde melding met 0 < mediaan NDVI <= 0,10 ---
    uit += ['', f'Beoordeelde meldingen met mediaan NDVI tussen 0 en {nl(max_ndvi)} (gesorteerd op mediaan):', '',
            '| ID | Oordeel | Mediaan NDVI | AHN6 | Valt weg bij 0,03 / 0,05 / 0,08 | Notitie |', '| --- | --- | --- | --- | --- | --- |']
    rijen = [r for naam in beoordeeld for r in beoordeeld[naam]
             if r['p'].get('ndvi_mediaan') is not None and 0 < r['p']['ndvi_mediaan'] <= max_ndvi]
    for r in sorted(rijen, key=lambda r: r['p']['ndvi_mediaan']):
        p = r['p']
        valt = ' / '.join('ja' if extra_weg(p, g, max_ndvi) else '-' for g in ROOD_BEETJE)
        uit.append(f"| {r['id']} | {r['status']} | {nl(p['ndvi_mediaan'], 3)} | {p.get('ahn_oordeel')} | {valt} | {r['notitie'] or '-'} |")

    tekst = '\n'.join(uit) + '\n'
    (MAP / 'uitvoer_ndvi_meerjaren' / 'rood_beetje.md').write_text(tekst, encoding='utf-8')
    print(tekst)


def regel(variant, naam, rijen, grens, max_ndvi):
    na = lambda r: r['p']['telt_als_melding'] and not (grens is not None and extra_weg(r['p'], grens, max_ndvi))
    weg = [r for r in rijen if r['p']['telt_als_melding'] and not na(r)]
    over = [r for r in rijen if na(r)]
    ids = lambda o: [r['id'] for r in weg if r['status'] == o]
    lijst = lambda o: f"{len(ids(o))}" + (f" ({', '.join(ids(o))})" if ids(o) else '')
    t = sum(r['status'] == 'terecht' for r in over)
    o = sum(r['status'] == 'onterecht' for r in over)
    z = sum(r['status'] == 'onzeker' for r in over)
    return f"| {variant} | {naam} | {lijst('onterecht')} | {lijst('terecht')} | {lijst('onzeker')} | {t} / {o} / {z} | {pct(o, o + t)} |"


if __name__ == '__main__':
    main()
