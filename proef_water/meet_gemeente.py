# =============================================================================
# Betalaag water: meet de gekozen waterdelen (haal_gemeente.gekozen) met de vastgelegde
# regels en schrijft water_beta.geojson voor beide dashboards plus een CSV.
# Raakt de gewone meldingen, scores en ID's niet: alleen dit losse bestand.
# Gebruik: python haal_gemeente.py && python meet_gemeente.py
# =============================================================================
import csv, hashlib, json, sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import numpy as np, rasterio, shapely
from pyproj import Transformer
from rasterio.features import rasterize
from scipy import ndimage as nd
from shapely.geometry import box, mapping
import haal_gemeente as hg
from regels import G, breedte, klasse, oordeel_jaar, uitkomst

HIER = Path(__file__).resolve().parent
MAP = HIER.parent
JAREN = range(2022, 2027)
FOTO = box(131031.75, 448975.5, 132033, 449593)   # testgebied
NAMEN = {'G0353': 'Gemeente IJsselstein', 'W0636': 'Hoogheemraadschap De Stichtse Rijnlanden',
         'L0002': 'Rijkswaterstaat, naam niet bevestigd', 'G0344': 'Gemeente Utrecht'}
UITLEG = 'Dit is een proef: breed water wordt beter herkend dan smalle sloten.'
_c = {}


def init():
    _c['water'] = [s for _, s in hg.actueel('waterdeel_ruim.json')]
    _c['brug'] = [s for _, s in hg.actueel('overbruggingsdeel.json')]
    _c['wb'], _c['bb'] = shapely.STRtree(_c['water']), shapely.STRtree(_c['brug'])


# Leest een venster uit de tegels van 500 m; r = pixels per meter. Wat buiten de tegels valt blijft leeg.
def venster(naam, ext, x0, y0, x1, y1, r, banden):
    T, uit = hg.T, np.full((banden, round((y1 - y0) * r), round((x1 - x0) * r)), np.nan, 'float32')
    for i in range(int(x0 // T), int(-(-x1 // T))):
        for j in range(int(y0 // T), int(-(-y1 // T))):
            p = hg.W / 't' / f'{naam}_{i}_{j}.{ext}'
            if not p.exists(): continue
            with rasterio.open(p) as ds: a = ds.read(list(range(1, banden + 1))).astype('float32')
            assert a.shape[1:] == (T * r, T * r), (p.name, a.shape)
            ax0, ax1, ay0, ay1 = max(x0, i * T), min(x1, i * T + T), max(y0, j * T), min(y1, j * T + T)
            uit[:, round((y1 - ay1) * r):round((y1 - ay0) * r), round((ax0 - x0) * r):round((ax1 - x0) * r)] = \
                a[:, round((j * T + T - ay1) * r):round((j * T + T - ay0) * r), round((ax0 - i * T) * r):round((ax1 - i * T) * r)]
    return uit


def meet(ps):
    import warnings; warnings.filterwarnings('ignore', category=rasterio.errors.NotGeoreferencedWarning)
    p, s = ps
    x0, y0, x1, y1 = (int(np.floor(s.bounds[0] - 30)), int(np.floor(s.bounds[1] - 30)), int(np.ceil(s.bounds[2] + 30)), int(np.ceil(s.bounds[3] + 30)))
    dsm, dtm = (venster(c, 'tif', x0, y0, x1, y1, 2, 1)[0] for c in ('dsm', 'dtm'))
    for a in (dsm, dtm): a[a > 1e30] = np.nan
    if np.isfinite(dtm).any():
        ix = nd.distance_transform_edt(np.isnan(dtm), return_distances=False, return_indices=True)
        hoog = np.nan_to_num(dsm - dtm[tuple(ix)]) > G['hoogte_m']
    else:
        hoog = np.zeros(dsm.shape, bool)
    hoog = hoog.repeat(2, 0).repeat(2, 1)
    tr = rasterio.transform.from_origin(x0, y1, .25, .25)
    ras = lambda g, **k: (rasterize([(mapping(g), 1)], out_shape=hoog.shape, transform=tr, dtype='uint8', **k) > 0) if not g.is_empty else np.zeros(hoog.shape, bool)
    raam = box(x0, y0, x1, y1)
    brug = shapely.union_all([_c['brug'][i] for i in _c['bb'].query(raam)])
    dicht = nd.binary_dilation(hoog, iterations=round(G['marge_hoog_m'] / .25)) | ras(brug)
    binnen = ras(s) & ~ras(s.boundary, all_touched=True)
    vrij = binnen & ~dicht
    r0, r1 = G['ring_m']
    rg = s.buffer(r1).difference(s.buffer(r0)).difference(shapely.union_all([_c['water'][i] for i in _c['wb'].query(raam)]))
    ring = ras(rg) if rg.area > 1 else np.zeros_like(binnen)
    b = breedte(s)
    r = {'lokaal_id': p['lokaal_id'], 'type': p['type'], 'bronhouder': p['bronhouder'], 'breedte_m': round(b, 2), 'breedteklasse': klasse(b),
         'opp_m2': round(s.area, 1), 'pixels_binnen': int(binnen.sum()), 'pixels_vrij': int(vrij.sum())}
    o = {}
    for j in JAREN:
        c = venster(f'cir_{j}', 'jpg', x0, y0, x1, y1, 4, 3)
        m = vrij if vrij.sum() >= G['min_pixels'] else binnen
        nir = ndvi = rn = None
        if binnen.sum() >= G['min_pixels']:
            n, rd = c[0][m], c[1][m]
            assert np.isfinite(n).all(), ('tegel ontbreekt', p['lokaal_id'], j)
            nir, ndvi = float(np.median(n)), float(np.median((n - rd) / np.maximum(n + rd, 1)))
        if ring.any(): rn = float(np.median(c[0][ring]))
        o[j] = oordeel_jaar(j, binnen.sum(), vrij.sum(), nir, ndvi, rn)
        r |= {f'nir_{j}': nir, f'ndvi_{j}': None if ndvi is None else round(ndvi, 3), f'nir_ring_{j}': rn, f'oordeel_{j}': o[j]}
    r['uitkomst'], r['reden'] = uitkomst(o)
    r['betrouwbaarheid'] = 'smal, onbetrouwbaar' if b < 5 else ''
    return r


def main():
    vl = hg.gekozen()
    with ProcessPoolExecutor(4, initializer=init) as e:
        R = list(e.map(meet, vl, chunksize=4))
    assert len(R) == len(vl) == len({r['lokaal_id'] for r in R})
    onbekend = {r['bronhouder'] for r in R} - set(NAMEN)
    if onbekend: raise SystemExit(f'FOUT: bronhouder zonder naam: {onbekend}')
    uit = HIER / 'uitvoer_gemeente'; uit.mkdir(exist_ok=True)
    with open(uit / 'water_beta.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, list(R[0]), delimiter=';'); w.writeheader(); w.writerows(R)
    tf = Transformer.from_crs(28992, 4326, always_xy=True)
    wgs = lambda s: shapely.transform(s, lambda c: np.round(np.column_stack(tf.transform(c[:, 0], c[:, 1])), 7))
    F = []
    for (p, s), r in zip(vl, R):
        F.append((s, {'type': 'Feature', 'geometry': mapping(wgs(s)), 'properties': {
            **{k: r[k] for k in ('lokaal_id', 'type', 'bronhouder', 'breedte_m', 'opp_m2', 'uitkomst', 'reden', 'betrouwbaarheid')},
            'bronhouder_naam': NAMEN[r['bronhouder']], 'per_jaar': {str(j): r[f'oordeel_{j}'] for j in JAREN}}}))
    for gebied, pad, fs in (('gemeente', 'uitvoer_gemeente/dashboard', [f for _, f in F]), ('testgebied', 'dashboard', [f for s, f in F if s.intersects(FOTO)])):
        T = Counter((f['properties']['uitkomst'], f['properties']['bronhouder']) for f in fs)
        (MAP / pad / 'water_beta.geojson').write_text(json.dumps({'type': 'FeatureCollection', 'metadata': {
            'gebied': gebied, 'uitleg': UITLEG, 'gegenereerd_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
            'bron': 'BGT waterdeel, infraroodfoto 2022-2026 en AHN via PDOK', 'aantal': len(fs),
            'sha256_grenzen': hashlib.sha256((HIER / 'grenzen_water.json').read_bytes()).hexdigest()}, 'features': fs},
            ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
        print(f'\n{gebied}: {len(fs)} vlakken', dict(Counter(f['properties']['uitkomst'] for f in fs)))
        for k, n in sorted(T.items()): print('  ', *k, n)
    print('\neigen vlakken', Counter((r['uitkomst'], r['betrouwbaarheid']) for r in R if r['bronhouder'] == 'G0353'))
    print('droge sloot bij anderen', Counter(r['bronhouder'] for r in R if r['type'] == 'greppel, droge sloot'))
    print('redenen', Counter(r['reden'] for r in R if r['uitkomst'] == 'niet te beoordelen').most_common(8))
    print('type', Counter(r['type'] for r in R))
    oud = {r['lokaal_id']: r for r in csv.DictReader(open(HIER / 'uitvoer_testgebied/water_per_vlak.csv', encoding='utf-8'), delimiter=';')}
    for r in R:
        q = oud.get(r['lokaal_id'])
        if q: print('vgl testgebied', r['lokaal_id'][:12], 'deel in gebied', q['deel_in_gebied'], 'vrij', q['pixels_vrij'], r['pixels_vrij'],
                    'NIR max verschil', max(abs(float(q[f'nir_{j}']) - r[f'nir_{j}']) for j in JAREN), 'zelfde oordelen', all(q[f'oordeel_{j}'] == r[f'oordeel_{j}'] for j in JAREN))


if __name__ == '__main__':
    main()
