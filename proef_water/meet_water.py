# =============================================================================
# Proef: is BGT-water nog water? Meet elk waterdeel in het testgebied per jaar en
# deelt het in volgens grenzen_water.json (vooraf vastgelegd). Verandert niets
# aan het dashboard of drempels.json. Downloads staan buiten de repo (DATA in
# ijk_breed_water.py). Uitvoer: proef_water/uitvoer_testgebied/.
# =============================================================================
import csv, glob, json
from collections import Counter
from pathlib import Path
import numpy as np, rasterio, shapely
from rasterio.features import rasterize
from scipy import ndimage as nd
from shapely.geometry import box, mapping
import ijk_breed_water as ij

HIER = Path(__file__).resolve().parent
UIT = HIER / 'uitvoer_testgebied'
G = json.loads((HIER / 'grenzen_water.json').read_text(encoding='utf-8'))
FOTO = box(131031.75, 448975.5, 132033, 449593)
JAREN = range(2022, 2027)


def klasse(b):
    return '<1 m' if b < 1 else '1-2 m' if b < 2 else '2-5 m' if b < 5 else '>=5 m'


def main():
    UIT.mkdir(exist_ok=True)
    vl = sorted(((p, s) for p, s in ij.lees('waterdeel') if s.intersects(FOTO)), key=lambda x: x[0]['lokaal_id'])
    ras = lambda g, **k: rasterize([(mapping(g), 1)], out_shape=(ij.H, ij.B), transform=ij.T, dtype='uint8', **k) > 0
    alle_water = shapely.union_all([s for _, s in ij.lees('waterdeel')])
    brug = ras(shapely.union_all([s for _, s in ij.lees('overbruggingsdeel')]))
    dicht = nd.binary_dilation(ij.hoog, iterations=round(G['marge_hoog_m'] / .25)) | brug
    foto = {j: {k: rasterio.open(glob.glob(f'{ij.D}luchtfoto_{j}_*_{k}.tif')[0]).read().astype('float32') for k in ('rgb', 'cir')} for j in JAREN}
    rijen = []
    for p, s in vl:
        zicht = s.intersection(FOTO)
        b = ij.breedte(s)
        binnen = ras(zicht) & ~ras(s.boundary, all_touched=True)
        vrij = binnen & ~dicht
        r0, r1 = G['ring_m']
        rg = zicht.buffer(r1).difference(s.buffer(r0)).difference(alle_water).intersection(FOTO)
        ring = ras(rg) if rg.area > 1 else np.zeros_like(binnen)
        r = {'lokaal_id': p['lokaal_id'], 'type': p['type'], 'bronhouder': p['bronhouder'], 'breedte_m': round(b, 2),
             'breedteklasse': klasse(b), 'opp_m2': round(s.area, 1), 'deel_in_gebied': round(zicht.area / s.area, 3),
             'pixels_binnen': int(binnen.sum()), 'pixels_vrij': int(vrij.sum())}
        for j in JAREN:
            g = G['per_jaar'][str(j)]
            c, rgb = foto[j]['cir'], foto[j]['rgb']
            m = vrij if vrij.sum() >= G['min_pixels'] else binnen
            nir = ndvi = v = rn = None
            if m.any() and binnen.sum() >= G['min_pixels']:
                n, rd = c[0][m], c[1][m]
                nir, ndvi, v = float(np.median(n)), float(np.median((n - rd) / np.maximum(n + rd, 1))), float(np.median(rgb[:, m].max(0)))
            if ring.any():
                rn = float(np.median(c[0][ring]))
            if binnen.sum() < G['min_pixels']:
                o = 'niet te beoordelen: te smal'
            elif vrij.sum() < G['min_pixels'] or vrij.sum() < G['min_deel_vrij'] * binnen.sum():
                o = 'niet te beoordelen: bomen, gebouw of brug'
            elif nir <= g['nir_water_max']:
                o = ('niet te beoordelen: schaduw' if rn is not None and rn <= g['nir_water_max'] else
                     'niet te beoordelen: donker groen' if ndvi > g['ndvi_water_max'] else 'water')
            else:
                o = 'begroeid' if ndvi >= g['ndvi_begroeid_min'] else 'verhard of kaal'
            r |= {f'nir_{j}': nir, f'ndvi_{j}': None if ndvi is None else round(ndvi, 3), f'v_{j}': v, f'nir_ring_{j}': rn, f'oordeel_{j}': o}
        o = [r[f'oordeel_{j}'] for j in JAREN]
        nee = lambda x: x in ('begroeid', 'verhard of kaal')
        if o[0] == 'niet te beoordelen: te smal':
            r['uitkomst'] = 'te smal'
        elif nee(o[3]) and nee(o[4]) and 'water' in o[:3]:
            r['uitkomst'] = 'kandidaat'
        elif 'water' not in o:
            r['uitkomst'] = 'nooit water' if any(map(nee, o)) else 'nooit te beoordelen'
        elif o[3] == o[4] == 'water':
            r['uitkomst'] = 'water in 2025 en 2026'
        else:
            r['uitkomst'] = 'wisselend'
        rijen.append(r)
    with open(UIT / 'water_per_vlak.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, list(rijen[0]), delimiter=';'); w.writeheader(); w.writerows(rijen)
    T = lambda k, rr=rijen: dict(Counter(r[k] for r in rr))
    print(len(rijen), T('type'), T('bronhouder'), T('breedteklasse'))
    print('bijna geheel in gebied (>=80%):', sum(r['deel_in_gebied'] >= .8 for r in rijen))
    for k in ('<1 m', '1-2 m', '2-5 m', '>=5 m'):
        print(k, T('uitkomst', [r for r in rijen if r['breedteklasse'] == k]))
    for j in JAREN: print(j, T(f'oordeel_{j}'))
    print(T('uitkomst'))
    for r in rijen:
        print(r['lokaal_id'][:12], r['breedte_m'], r['deel_in_gebied'], r['pixels_binnen'], r['pixels_vrij'], '|',
              ' '.join(f"{r[f'oordeel_{j}'].replace('niet te beoordelen: ', '?')[:9]}({r[f'nir_{j}']},{r[f'ndvi_{j}']},r{r[f'nir_ring_{j}']})" for j in JAREN), '|', r['uitkomst'])


if __name__ == '__main__':
    main()
