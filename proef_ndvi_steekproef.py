# =============================================================================
# WAT DOET DIT SCRIPT? (proef NDVI en meerdere jaren, ronde 2: steekproef gemeente)
# Zelfde proef als proef_ndvi_meerjaren.py, nu op 50 beoordeelde meldingen
# "mogelijk verhard": 11 uit het testgebied en 39 uit de steekproef van het
# gemeentedashboard. Alleen een proef: de signaal-drempels, de ID's en
# telt_als_melding veranderen niet. Alleen de vooraf afgesproken varianten:
#
#   A  geen melding als de gemiddelde NDVI 2026 boven 0,10 / 0,15 / 0,20 ligt
#   B  geen melding als het vlak in 2025 groen was (ExG- of NDVI-aandeel >= 50%)
#   C  A of B (met elke waarde uit A)
#   D  geen melding als de mediane NDVI 2026 boven 0,10 / 0,12 / 0,15 ligt
#   E  geen melding als AHN6 "begroeiing aanwezig" zegt (0,5 m, 30%; drempels.json)
#   F  de beste A- of D-variant, of E. "Beste" is vooraf vastgelegd: op alle 50
#      de minste terechte weg, dan de meeste onterechte weg, dan de minste
#      gemeentemeldingen weg (voorzichtigst).
#
# Percentage onterecht = onterecht / (terecht + onterecht); onzeker apart.
#
# WAT GAAT ERIN?
# - data/beoordelingen_2026-12-07.csv (testgebied) en
#   data/beoordelingen_steekproef_2026-12-10.csv (gemeente), gekoppeld op lokaal_id.
# - Testgebied: dashboard/meldingen_alle_v3.geojson (AHN4), de werkset en de
#   luchtfoto's 2025/2026 in data/.
# - Gemeente: uitvoer_gemeente/dashboard/meldingen_alle_v3.geojson (meldingen,
#   AHN4), uitvoer_gemeente/data/groensignaal_per_vlak.csv (NDVI 2026 van alle
#   vlakken), luchtfoto 2025 in data_gemeente/ (van proef_ndvi_meerjaren.py) en
#   luchtfoto 2026 rond de steekproef in data_gemeente/steekproef_2026/.
# - AHN6: kaartbladen in data/ahn6/kaartbladen/ (ontbrekende worden opgehaald
#   uit ahn6_dsm.txt en ahn6_dtm.txt). data/ahn6/ en data_gemeente/ staan in .gitignore.
#
# WAT KOMT ERUIT?
# - uitvoer_ndvi_meerjaren/beoordeeld_per_melding.csv en .md (alle 50),
#   varianten_50.md (per variant: testgebied, steekproef, samen, gemeente).
#
# Gebruik:
#   python proef_ndvi_steekproef.py
# =============================================================================
import csv
import json
from pathlib import Path

import numpy as np
import rasterio
import shapely
from pyproj import Transformer
from rasterio.merge import merge
from shapely.geometry import shape

import download_ahn as da
import drempels as dr
import groensignaal as gs
import meetronde_gemeente as mg

MAP = Path(__file__).resolve().parent
UIT = MAP / 'uitvoer_ndvi_meerjaren'
TYPE = 'mogelijk_verhard'
PIXELGRENZEN = (0.10, 0.15, 0.20, 0.25)
A_WAARDEN = (0.10, 0.15, 0.20)
D_WAARDEN = (0.10, 0.12, 0.15)
B_AANDEEL = 0.50
AHN6_MAP = MAP / 'data' / 'ahn6' / 'kaartbladen'
NAAR_RD = Transformer.from_crs(4326, 28992, always_xy=True)


def rd(geom):
    return shapely.transform(shape(geom), lambda c: np.column_stack(NAAR_RD.transform(c[:, 0], c[:, 1])))


def nl(x, d=2):
    return '-' if x is None else f'{x:.{d}f}'.replace('.', ',')


def pct(a, b):
    return f'{a / b:.1%}'.replace('.', ',') if b else '-'


def getal(v):
    return None if v in (None, '', 'None', 'nan') else float(v)


def lees_csv(pad, sep=';'):
    with open(pad, encoding='utf-8-sig', newline='') as fh:
        return list(csv.DictReader(fh, delimiter=sep))


# ---------------------------------------------------------------------------
# Metingen
# ---------------------------------------------------------------------------
# NDVI per pixel voor elk vlak (dezelfde pixelselectie en formule als groensignaal.py).
def ndvi_pixels(features, cir_pad):
    uit = {}
    with rasterio.open(cir_pad) as cir:
        for f in features:
            pc = gs.pixels_in(cir, rd(f['geometry']))
            uit[f['properties']['lokaal_id']] = gs.ndvi(pc[:, None, :])[0] if pc.shape[1] else np.array([])
    return uit


# AHN6-oordeel per vlak met groensignaal.ahn_meting (zelfde drempels), op een
# mozaïek van de kaartbladen rond het vlak. Ontbrekende kaartbladen worden opgehaald.
def ahn6_oordelen(features):
    bladen = {k: {(b['x'], b['y']): b for b in da.lees_lijst(MAP / f'ahn6_{k}.txt')} for k in ('dsm', 'dtm')}
    AHN6_MAP.mkdir(parents=True, exist_ok=True)
    uit = {}
    for f in features:
        g = rd(f['geometry'])
        x0, y0, x1, y1 = g.bounds
        bb = (np.floor(x0 / da.RES) * da.RES - 1, np.floor(y0 / da.RES) * da.RES - 1,
              np.ceil(x1 / da.RES) * da.RES + 1, np.ceil(y1 / da.RES) * da.RES + 1)
        cellen = {(x, y) for x in range(int(bb[0] // 1000) * 1000, int(bb[2]) + 1, 1000)
                  for y in range(int(bb[1] // 1000) * 1000, int(bb[3]) + 1, 1000) if x < bb[2] and y < bb[3]}
        lagen = {}
        for k in ('dsm', 'dtm'):
            paden = []
            for c in sorted(cellen):
                if c not in bladen[k]:
                    raise SystemExit(f'FOUT: AHN6-kaartblad {c} ({k}) staat niet in ahn6_{k}.txt')
                pad = AHN6_MAP / bladen[k][c]['naam']
                if not pad.exists():
                    print(f'  download {pad.name}')
                    da.haal_blad(bladen[k][c], pad)
                paden.append(pad)
            bronnen = [rasterio.open(p) for p in paden]
            try:
                nodata = bronnen[0].nodata
                data, transform = merge(bronnen, bounds=bb, res=da.RES, nodata=nodata)
            finally:
                for ds in bronnen:
                    ds.close()
            a = data[0].astype(np.float64)
            a[(a == nodata) | ~np.isfinite(a)] = np.nan
            lagen[k] = (a, transform)
        (dsm, t), (dtm, _) = lagen['dsm'], lagen['dtm']
        ahn = {'ndsm': dsm - dtm, 'transform': t, 'info': {'ahn_versie': 'AHN6'}}
        uit[f['properties']['lokaal_id']] = gs.ahn_meting(f, ahn)
    return uit


def rij_waarden(lid, pix26, r26, r25):
    px = pix26.get(lid, np.array([]))
    px = px[np.isfinite(px)]
    return {
        'ndvi_gem_2026': r26['ndvi_gem'], 'ndvi_med_2026': r26['ndvi_med'],
        **{f'ndvi_boven_{nl(t)}': (float((px > t).mean()) if px.size else None) for t in PIXELGRENZEN},
        'exg_aandeel_2026': r26['exg_aandeel'],
        'exg_gem_2025': r25['exg_gem'], 'exg_aandeel_2025': r25['exg_aandeel'],
        'ndvi_gem_2025': r25['ndvi_gem'], 'ndvi_aandeel_2025': r25['ndvi_aandeel'], 'n_pixels': r26['n_pixels'],
    }


def testgebied():
    beoordeling = {r['lokaal_id']: r for r in lees_csv(MAP / 'data/beoordelingen_2026-12-07.csv') if r['type'] == TYPE}
    mv = [f for f in json.loads((MAP / 'dashboard/meldingen_alle_v3.geojson').read_bytes())['features']
          if f['properties']['type'] == TYPE and f['properties'].get('telt_als_melding')]
    werkset = {f['properties']['lokaal_id']: f
               for f in json.loads((MAP / 'data/BGT_testgebied_actueel.geojson').read_bytes())['features']}
    vlakken = [werkset[f['properties']['lokaal_id']] for f in mv]
    gs.GEBIED = None
    d = MAP / 'data'
    rgb26, cir26 = gs.download('rgb', d, 2026)[0], gs.download('cir', d, 2026)[0]
    r26 = {r['lokaal_id']: r for r in gs.bereken(vlakken, rgb26, cir26)}
    r25 = {r['lokaal_id']: r for r in gs.bereken(vlakken, gs.download('rgb', d, 2025)[0], gs.download('cir', d, 2025)[0])}
    pix = ndvi_pixels(vlakken, cir26)
    ahn6 = ahn6_oordelen(vlakken)
    # Controle: zelfde AHN6-oordeel als uitvoer_ahn6 (de eerdere AHN6-proef).
    vorig = {f['properties']['lokaal_id']: f['properties'] for f in
             json.loads((MAP / 'uitvoer_ahn6/meldingen_groen.geojson').read_bytes())['features']}
    for lid, a in ahn6.items():
        assert a['ahn_oordeel'] == vorig[lid]['ahn_oordeel'], (lid, a, vorig[lid]['ahn_oordeel'])
    rijen = []
    for f in sorted(mv, key=lambda f: f['properties']['id']):
        p, lid = f['properties'], f['properties']['lokaal_id']
        b = beoordeling[lid]
        rijen.append({'bron': 'testgebied', 'id': p['id'], 'lokaal_id': lid, 'oordeel': b['status'],
                      'notitie': b['notitie'], **rij_waarden(lid, pix, r26[lid], r25[lid]),
                      'ahn4': p.get('ahn_oordeel'), 'ahn6': ahn6[lid]['ahn_oordeel'],
                      'ahn6_aandeel': ahn6[lid]['ahn_aandeel_begroeiing']})
    return rijen


def gemeente():
    """Geeft (aantal meldingen nu, alle 434 mv-meldingen met waarden, de 39 beoordeelde rijen)."""
    beoordeling = {r['lokaal_id']: r for r in lees_csv(MAP / 'data/beoordelingen_steekproef_2026-12-10.csv')}
    features = json.loads((MAP / 'uitvoer_gemeente/dashboard/meldingen_alle_v3.geojson').read_bytes())['features']
    totaal = sum(bool(f['properties'].get('telt_als_melding')) for f in features)
    mv = [f for f in features if f['properties']['type'] == TYPE and f['properties'].get('telt_als_melding')]
    per_lid = {f['properties']['lokaal_id']: f for f in mv}
    ontbreekt = [r['id'] for lid, r in beoordeling.items() if lid not in per_lid]
    if ontbreekt:
        raise SystemExit(f'FOUT: beoordeelde meldingen niet gevonden als melding mogelijk verhard: {ontbreekt}')
    c26 = {r['lokaal_id']: r for r in lees_csv(MAP / 'uitvoer_gemeente/data/groensignaal_per_vlak.csv')}
    if not mg.GRENS.exists():
        mg.haal_grens()

    # 2025 voor alle 434 (tegels rond de meldingen mogelijk verhard, al opgehaald door proef_ndvi_meerjaren.py).
    gs.stel_gebied_in(mg.GRENS, mg.DATA / 'proef_ndvi_meldingen_mogelijk_verhard.geojson')
    r25 = {r['lokaal_id']: r for r in gs.bereken(mv, gs.download('rgb', mg.DATA, 2025)[0], gs.download('cir', mg.DATA, 2025)[0])}

    # 2026 voor de 39 beoordeelde: luchtfoto rond de steekproef, in een eigen map,
    # zodat de .vrt niet verward wordt met een volledige gemeentedownload.
    stp = [per_lid[lid] for lid in beoordeling]
    map26 = mg.DATA / 'steekproef_2026'
    map26.mkdir(parents=True, exist_ok=True)
    werk = map26 / 'steekproef_meldingen.geojson'
    werk.write_text(json.dumps({'type': 'FeatureCollection', 'features': stp}, ensure_ascii=False), encoding='utf-8')
    gs.stel_gebied_in(mg.GRENS, werk)
    rgb26, cir26 = gs.download('rgb', map26, 2026)[0], gs.download('cir', map26, 2026)[0]
    r26 = {r['lokaal_id']: r for r in gs.bereken(stp, rgb26, cir26)}
    pix = ndvi_pixels(stp, cir26)
    # Controle: NDVI 2026 gelijk aan de gemeente-uitvoer (andere download, zelfde foto).
    for lid, r in r26.items():
        assert abs(r['ndvi_gem'] - getal(c26[lid]['ndvi_gem'])) < 0.01, (lid, r['ndvi_gem'], c26[lid]['ndvi_gem'])

    print(f'AHN6 voor {len(mv)} gemeentemeldingen')
    ahn6 = ahn6_oordelen(mv)
    alle = []
    for f in mv:
        p, lid = f['properties'], f['properties']['lokaal_id']
        alle.append({'id': p['id'], 'ndvi_gem_2026': getal(c26[lid]['ndvi_gem']), 'ndvi_med_2026': getal(c26[lid]['ndvi_med']),
                     'exg_aandeel_2025': r25[lid]['exg_aandeel'], 'ndvi_aandeel_2025': r25[lid]['ndvi_aandeel'],
                     'ahn6': ahn6[lid]['ahn_oordeel']})
    rijen = []
    for lid, b in sorted(beoordeling.items(), key=lambda kv: kv[1]['id']):
        p = per_lid[lid]['properties']
        rijen.append({'bron': 'steekproef', 'id': b['id'], 'lokaal_id': lid, 'oordeel': b['status'],
                      'notitie': b['notitie'].replace('\n', ' ').strip(), **rij_waarden(lid, pix, r26[lid], r25[lid]),
                      'ahn4': p.get('ahn_oordeel'), 'ahn6': ahn6[lid]['ahn_oordeel'],
                      'ahn6_aandeel': ahn6[lid]['ahn_aandeel_begroeiing']})
    return totaal, alle, rijen


# ---------------------------------------------------------------------------
# Varianten
# ---------------------------------------------------------------------------
def regel_a(t):
    return lambda r: r['ndvi_gem_2026'] is not None and r['ndvi_gem_2026'] > t


def regel_d(t):
    return lambda r: r['ndvi_med_2026'] is not None and r['ndvi_med_2026'] > t


def regel_b(r):
    return any(r[k] is not None and r[k] >= B_AANDEEL for k in ('exg_aandeel_2025', 'ndvi_aandeel_2025'))


def regel_e(r):
    return r['ahn6'] == 'begroeiing aanwezig'


def of(*regels):
    return lambda r: any(f(r) for f in regels)


def telling(rijen, weg):
    w = [r for r in rijen if weg(r)]
    o = [r for r in rijen if not weg(r)]
    tel = lambda groep, oordeel: [r['id'] for r in groep if r['oordeel'] == oordeel]
    return {'weg_on': tel(w, 'onterecht'), 'weg_te': tel(w, 'terecht'), 'weg_oz': tel(w, 'onzeker'),
            'over_on': len(tel(o, 'onterecht')), 'over_te': len(tel(o, 'terecht')), 'over_oz': len(tel(o, 'onzeker'))}


def main():
    gs.stel_drempels_in(dr.laad())
    UIT.mkdir(exist_ok=True)
    t_rijen = testgebied()
    totaal, gem_alle, s_rijen = gemeente()
    alle50 = t_rijen + s_rijen

    # --- Tabel per beoordeelde melding ---
    velden = list(alle50[0])
    with open(UIT / 'beoordeeld_per_melding.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=velden, delimiter=';')
        w.writeheader()
        w.writerows({k: (f'{v:.4f}' if isinstance(v, float) else v) for k, v in r.items()} for r in alle50)
    kop = ('| Bron | ID | Oordeel | NDVI gem 2026 | NDVI med 2026 | >0,10 | >0,15 | >0,20 | >0,25 | '
           'ExG 2025 | NDVI 2025 | AHN4 | AHN6 | Notitie |')
    t = [kop, '| ' + ' | '.join(['---'] * 14) + ' |']
    for r in sorted(alle50, key=lambda r: (r['ndvi_gem_2026'] if r['ndvi_gem_2026'] is not None else 9)):
        t.append(f"| {r['bron']} | {r['id']} | {r['oordeel']} | {nl(r['ndvi_gem_2026'])} | {nl(r['ndvi_med_2026'])} | "
                 + ' | '.join(pct(r[f'ndvi_boven_{nl(x)}'] or 0, 1) if r[f'ndvi_boven_{nl(x)}'] is not None else '-'
                              for x in PIXELGRENZEN)
                 + f" | {pct(r['exg_aandeel_2025'], 1)} | {pct(r['ndvi_aandeel_2025'], 1)} | {r['ahn4']} | {r['ahn6']} | "
                 f"{(r['notitie'] or '-')[:70]} |")
    (UIT / 'beoordeeld_per_melding.md').write_text('\n'.join(t) + '\n', encoding='utf-8')

    # --- Varianten ---
    varianten = {}
    for x in A_WAARDEN:
        varianten[f'A gem. NDVI 2026 > {nl(x)}'] = regel_a(x)
    varianten['B 2025 groen'] = regel_b
    for x in A_WAARDEN:
        varianten[f'C A {nl(x)} of B'] = of(regel_a(x), regel_b)
    for x in D_WAARDEN:
        varianten[f'D med. NDVI 2026 > {nl(x)}'] = regel_d(x)
    varianten['E AHN6 begroeiing'] = regel_e
    # F: beste A of D volgens de vooraf vastgelegde regel.
    kandidaten = [n for n in varianten if n.startswith(('A ', 'D '))]
    def score(n):
        c = telling(alle50, varianten[n])
        return (len(c['weg_te']), -len(c['weg_on']), sum(bool(varianten[n](r)) for r in gem_alle))
    beste = min(kandidaten, key=score)
    varianten[f'F {beste.split(" ", 1)[1]} of E'] = of(varianten[beste], regel_e)

    v = [f'Beste A- of D-variant voor F (minste terecht weg, dan meeste onterecht weg, dan minste gemeente weg): **{beste}**.', '']
    for naam_groep, groep in (('Testgebied (11)', t_rijen), ('Steekproef gemeente (39)', s_rijen), ('Samen (50)', alle50)):
        nu = telling(groep, lambda r: False)
        v += [f'### {naam_groep}', '',
              f"Nu: {nu['over_te']} terecht, {nu['over_on']} onterecht, {nu['over_oz']} onzeker -> "
              f"{pct(nu['over_on'], nu['over_on'] + nu['over_te'])} onterecht.", '',
              '| Variant | Weg: onterecht | Weg: terecht | Weg: onzeker | Over (t / o / ?) | % onterecht |',
              '| --- | --- | --- | --- | --- | --- |']
        for naam, weg in varianten.items():
            c = telling(groep, weg)
            lijst = lambda ids: f"{len(ids)}" + (f" ({', '.join(ids)})" if ids and len(ids) <= 6 else '')
            v.append(f"| {naam} | {lijst(c['weg_on'])} | {lijst(c['weg_te'])} | {len(c['weg_oz'])} | "
                     f"{c['over_te']} / {c['over_on']} / {c['over_oz']} | {pct(c['over_on'], c['over_on'] + c['over_te'])} |")
        v.append('')
    v += ['### Gemeente', '', f'Meldingen nu: {totaal}, waarvan {len(gem_alle)} mogelijk verhard.', '',
          f'| Variant | Mogelijk verhard weg | Meldingen over (van {totaal}) |', '| --- | --- | --- |']
    for naam, weg in varianten.items():
        k = sum(bool(weg(r)) for r in gem_alle)
        v.append(f'| {naam} | {k} | {totaal - k} |')
    (UIT / 'varianten_50.md').write_text('\n'.join(v) + '\n', encoding='utf-8')
    print('\n'.join(t))
    print('\n' + '\n'.join(v))


if __name__ == '__main__':
    main()
