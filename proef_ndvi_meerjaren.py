# =============================================================================
# WAT DOET DIT SCRIPT? (proef NDVI en meerdere jaren, branch feature/ndvi-meerjaren-proef)
# Rekent door of twee extra regels foute meldingen "mogelijk verhard of kaal"
# zouden weghalen. Alleen een proef: de signaal-drempels, de ID's en
# telt_als_melding veranderen niet. Er wordt niet met drempels geschoven; alleen
# de vaste varianten hieronder worden doorgerekend.
#
#   A  Infrarood: geen melding als de gemiddelde NDVI 2026 boven 0,10 / 0,15 / 0,20 ligt.
#      (Struikjes en zwak of droog gras zijn op de kleurenfoto niet groen, maar
#      wel rood op infrarood, ook als ze onder de NDVI-pixelgrens van 0,25 blijven.)
#   B  Meerdere jaren: geen melding als het vlak in 2025 duidelijk groen was:
#      aandeel ExG- of NDVI-pixels boven de pixelgrens minstens 50%.
#   C  A en B samen, met elke waarde uit A.
#
# WAT GAAT ERIN?
# - Testgebied: dashboard/meldingen_alle_v3.geojson (welke meldingen),
#   data/BGT_testgebied_actueel.geojson (geometrie), de luchtfoto's 2025 en
#   2026 in data/ en data/beoordelingen_2026-12-07.csv.
# - Gemeente: uitvoer_gemeente/dashboard/meldingen_alle_v3.geojson,
#   uitvoer_gemeente/data/groensignaal_per_vlak.csv (NDVI 2026) en de
#   luchtfoto 2025 voor de gemeente. Die wordt opgehaald bij PDOK (alleen de
#   tegels rond de meldingen mogelijk verhard) in data_gemeente/ (.gitignore).
#
# WAT KOMT ERUIT?
# - uitvoer_ndvi_meerjaren/testgebied_per_melding.csv en .md, varianten.md en
#   gemeente.md, plus dezelfde tekst in het venster.
#
# Gebruik:
#   python proef_ndvi_meerjaren.py
#   python proef_ndvi_meerjaren.py --zonder-gemeente
# =============================================================================
import argparse
import csv
import json
from pathlib import Path

import drempels as dr
import groensignaal as gs

MAP = Path(__file__).resolve().parent
UIT = MAP / 'uitvoer_ndvi_meerjaren'
TYPE = 'mogelijk_verhard'
A_WAARDEN = (0.10, 0.15, 0.20)     # variant A: gemiddelde NDVI 2026 boven deze waarde -> geen melding
B_AANDEEL = 0.50                   # variant B: ExG- of NDVI-aandeel 2025 minstens dit -> geen melding
EERDER = 2025


def nl(x, d=2):
    return '-' if x is None else f'{x:.{d}f}'.replace('.', ',')


def pct(a, b):
    return f'{a / b:.1%}'.replace('.', ',') if b else '-'


# Welke regels halen een melding weg? Geeft per variantnaam een functie(rij) -> True = weg.
def varianten():
    a = lambda t: (lambda r: r['ndvi_gem_2026'] is not None and r['ndvi_gem_2026'] > t)
    b = lambda r: any(r[k] is not None and r[k] >= B_AANDEEL for k in ('exg_aandeel_2025', 'ndvi_aandeel_2025'))
    v = {f'A NDVI 2026 > {nl(t)}': a(t) for t in A_WAARDEN}
    v['B 2025 groen (ExG of NDVI >= 50%)'] = b
    for t in A_WAARDEN:
        v[f'C NDVI 2026 > {nl(t)} of 2025 groen'] = (lambda fa: lambda r: fa(r) or b(r))(a(t))
    return v


def meldingen(pad):
    d = json.loads(Path(pad).read_text(encoding='utf-8'))
    return d['features']


def lees_csv(pad):
    with open(pad, encoding='utf-8') as fh:
        return {r['lokaal_id']: r for r in csv.DictReader(fh, delimiter=';')}


def getal(v):
    return None if v in (None, '', 'None', 'nan') else float(v)


# Berekent ExG/NDVI per vlak met dezelfde code en drempels als groensignaal.py.
def meet(features, jaar, map_data):
    rgb, _ = gs.download('rgb', map_data, jaar)
    cir, _ = gs.download('cir', map_data, jaar)
    return {r['lokaal_id']: r for r in gs.bereken(features, rgb, cir)}


def testgebied():
    beoordeling = {}
    with open(MAP / 'data/beoordelingen_2026-12-07.csv', encoding='utf-8-sig') as fh:
        for r in csv.DictReader(fh, delimiter=';'):
            if r['type'] == TYPE:
                beoordeling[r['lokaal_id']] = r
    mv = [f for f in meldingen(MAP / 'dashboard/meldingen_alle_v3.geojson')
          if f['properties']['type'] == TYPE and f['properties'].get('telt_als_melding')]
    werkset = {f['properties']['lokaal_id']: f
               for f in json.loads((MAP / 'data/BGT_testgebied_actueel.geojson').read_bytes())['features']}
    vlakken = [werkset[f['properties']['lokaal_id']] for f in mv]
    m26, m25 = meet(vlakken, gs.JAAR, MAP / 'data'), meet(vlakken, EERDER, MAP / 'data')

    # Controle: 2026 moet gelijk zijn aan data/groensignaal_per_vlak.csv, 2025 aan groensignaal_2025_2026.csv.
    c26, c25 = lees_csv(MAP / 'data/groensignaal_per_vlak.csv'), lees_csv(MAP / 'data/groensignaal_2025_2026.csv')
    for lid in m26:
        for k in ('ndvi_gem', 'exg_aandeel', 'ndvi_aandeel'):
            assert abs(m26[lid][k] - getal(c26[lid][k])) < 1e-3, (lid, k, m26[lid][k], c26[lid][k])
            assert abs(m25[lid][k] - getal(c25[lid][f'{k}_2025'])) < 1e-3, (lid, k, '2025')

    rijen = []
    for f in sorted(mv, key=lambda f: f['properties']['id']):
        p = f['properties']
        lid, b = p['lokaal_id'], beoordeling.get(p['lokaal_id'])
        r26, r25 = m26[lid], m25[lid]
        rijen.append({'id': p['id'], 'lokaal_id': lid, 'oordeel': b['status'] if b else 'niet beoordeeld',
                      'notitie': (b or {}).get('notitie', ''),
                      'ndvi_gem_2026': r26['ndvi_gem'], 'ndvi_med_2026': r26['ndvi_med'],
                      'exg_aandeel_2026': r26['exg_aandeel'], 'ndvi_aandeel_2026': r26['ndvi_aandeel'],
                      'exg_gem_2025': r25['exg_gem'], 'exg_aandeel_2025': r25['exg_aandeel'],
                      'ndvi_gem_2025': r25['ndvi_gem'], 'ndvi_aandeel_2025': r25['ndvi_aandeel']})
    return rijen


def gemeente():
    import meetronde_gemeente as mg
    features = [f for f in meldingen(MAP / 'uitvoer_gemeente/dashboard/meldingen_alle_v3.geojson')]
    totaal = sum(bool(f['properties'].get('telt_als_melding')) for f in features)
    mv = [f for f in features if f['properties']['type'] == TYPE and f['properties'].get('telt_als_melding')]
    if not mg.GRENS.exists():
        print('gemeentegrens ophalen bij PDOK'), mg.haal_grens()
    # Werkset voor de download: alleen de vlakken van de meldingen mogelijk verhard,
    # zodat alleen de tegels daaromheen worden opgehaald.
    werk = mg.DATA / 'proef_ndvi_meldingen_mogelijk_verhard.geojson'
    werk.write_text(json.dumps({'type': 'FeatureCollection', 'features': mv}, ensure_ascii=False), encoding='utf-8')
    gs.stel_gebied_in(mg.GRENS, werk)
    m25 = meet(mv, EERDER, mg.DATA)
    c26 = lees_csv(MAP / 'uitvoer_gemeente/data/groensignaal_per_vlak.csv')
    rijen = []
    for f in mv:
        lid = f['properties']['lokaal_id']
        rijen.append({'id': f['properties']['id'], 'ndvi_gem_2026': getal(c26[lid]['ndvi_gem']),
                      'exg_aandeel_2025': m25[lid]['exg_aandeel'], 'ndvi_aandeel_2025': m25[lid]['ndvi_aandeel'],
                      'n_pixels_2025': m25[lid]['n_pixels']})
    return totaal, rijen


def main():
    parser = argparse.ArgumentParser(description='Proef: NDVI 2026 en groen in 2025 als extra regel voor mogelijk verhard.')
    parser.add_argument('--zonder-gemeente', action='store_true', help='alleen het testgebied')
    args = parser.parse_args()
    gs.stel_drempels_in(dr.laad())
    UIT.mkdir(exist_ok=True)
    print(f"Pixelgrenzen (drempels.json, ongewijzigd): EXG_DREMPEL {gs.EXG_DREMPEL}, NDVI_DREMPEL {gs.NDVI_DREMPEL}")

    # --- Testgebied: per melding ---
    rijen = testgebied()
    with open(UIT / 'testgebied_per_melding.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rijen[0]), delimiter=';')
        w.writeheader()
        w.writerows({k: (f'{v:.4f}' if isinstance(v, float) else v) for k, v in r.items()} for r in rijen)
    t = ['| ID | Oordeel | Notitie | NDVI gem 2026 | NDVI med 2026 | ExG gem 2025 | ExG-aandeel 2025 | NDVI gem 2025 | NDVI-aandeel 2025 |',
         '| --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    t += [f"| {r['id']} | {r['oordeel']} | {r['notitie'] or '-'} | {nl(r['ndvi_gem_2026'])} | {nl(r['ndvi_med_2026'])} | "
          f"{nl(r['exg_gem_2025'], 3)} | {pct(r['exg_aandeel_2025'], 1)} | {nl(r['ndvi_gem_2025'])} | {pct(r['ndvi_aandeel_2025'], 1)} |"
          for r in rijen]
    (UIT / 'testgebied_per_melding.md').write_text('\n'.join(t) + '\n', encoding='utf-8')
    print('\n'.join(t))

    # --- Testgebied: varianten ---
    n, n_on = len(rijen), sum(r['oordeel'] == 'onterecht' for r in rijen)
    v = ['| Variant | Weg: onterecht | Weg: terecht | Meldingen over | Waarvan onterecht | Percentage onterecht |',
         '| --- | --- | --- | --- | --- | --- |',
         f'| Nu (geen extra regel) | - | - | {n} | {n_on} | {pct(n_on, n)} |']
    for naam, weg in varianten().items():
        w_on = [r['id'] for r in rijen if weg(r) and r['oordeel'] == 'onterecht']
        w_te = [r['id'] for r in rijen if weg(r) and r['oordeel'] == 'terecht']
        over = [r for r in rijen if not weg(r)]
        o_on = sum(r['oordeel'] == 'onterecht' for r in over)
        v.append(f"| {naam} | {len(w_on)} ({', '.join(w_on) or '-'}) | {len(w_te)} ({', '.join(w_te) or '-'}) | "
                 f"{len(over)} | {o_on} | {pct(o_on, len(over))} |")
    (UIT / 'varianten.md').write_text('\n'.join(v) + '\n', encoding='utf-8')
    print('\n' + '\n'.join(v))

    # --- Gemeente: alleen aantallen ---
    if args.zonder_gemeente:
        return
    totaal, g = gemeente()
    zonder = sum(r['n_pixels_2025'] < gs.MIN_PIXELS or r['exg_aandeel_2025'] is None for r in g)
    s = [f'Meldingen nu: {totaal}, waarvan {len(g)} mogelijk verhard. 2025-waarden ontbreken of te weinig pixels: {zonder}.', '',
         '| Variant | Mogelijk verhard weg | Meldingen over (van ' + str(totaal) + ') |', '| --- | --- | --- |']
    for naam, weg in varianten().items():
        k = sum(bool(weg(r)) for r in g)
        s.append(f'| {naam} | {k} | {totaal - k} |')
    (UIT / 'gemeente.md').write_text('\n'.join(s) + '\n', encoding='utf-8')
    print('\n' + '\n'.join(s))


if __name__ == '__main__':
    main()
