# Haalt voor de betalaag op bij PDOK, buiten de repo (WATER_DATA): gemeentegrens, BGT-waterdelen,
# overbruggingen, en alleen de tegels van 500 m rond de gekozen vlakken: infrarood 2022-2026 en AHN.
# RGB is niet nodig: helderheid beslist niet mee (grenzen_water.json). Bestaande tegels blijven staan.
import json, sys, urllib.parse
from concurrent.futures import ThreadPoolExecutor
import shapely
from shapely.geometry import box, shape
from haal_water import open_url, W, RD
from regels import breedte
sys.path.append(str(__import__('pathlib').Path(__file__).resolve().parent.parent))
from groensignaal import LAGEN, SERVICE
API, T = 'https://api.pdok.nl/', 500


def items(pad, **q):
    u, uit = API + pad + '/items?' + urllib.parse.urlencode({'f': 'json', 'limit': 1000, 'crs': RD, **q}), {}
    while u:
        d = json.loads(open_url(u)); uit |= {f['id']: f for f in d['features']}
        u = next((l['href'] for l in d['links'] if l['rel'] == 'next'), None)
    return list(uit.values())


def bewaar(naam, x): (W / naam).write_text(json.dumps(x))
def laad(naam): return json.loads((W / naam).read_text())
def actueel(naam):
    return [(f['properties'], shape(f['geometry'])) for f in laad(naam)
            if f['properties']['eind_registratie'] is None and f['properties']['termination_date'] is None]


# Keuze van de opdrachtgever: eigen vlakken zonder droge sloten, en van anderen alleen 5 m of breder.
def gekozen():
    grens = shape(laad('grens.json')[0]['geometry'])
    return sorted(((p, s) for p, s in actueel('waterdeel.json') if s.intersects(grens) and
                   (p['type'] != 'greppel, droge sloot' if p['bronhouder'] == 'G0353' else breedte(s) >= 5)), key=lambda x: x[0]['lokaal_id'])


def tegels(vl):
    uit = set()
    for _, s in vl:
        z = s.buffer(40); x0, y0, x1, y1 = z.bounds
        uit |= {(i, j) for i in range(int(x0 // T), int(x1 // T) + 1) for j in range(int(y0 // T), int(y1 // T) + 1)
                if z.intersects(box(i * T, j * T, i * T + T, j * T + T))}
    return sorted(uit)


def tegel(a):
    pad, url, begin = a
    if not pad.exists():
        b = open_url(url)
        if not b.startswith(begin):
            raise SystemExit(f'FOUT: onverwacht antwoord voor {pad.name}: {b[:200]}')
        pad.write_bytes(b)


if __name__ == '__main__':
    W.mkdir(parents=True, exist_ok=True); (W / 't').mkdir(exist_ok=True)
    B = {'bbox-crs': RD}
    g = items('kadaster/bestuurlijkegebieden/ogc/v1/collections/gemeentegebied', identificatie='GM0353')
    assert len(g) == 1; bewaar('grens.json', g)
    w = items('lv/bgt/ogc/v1/collections/waterdeel', bbox=','.join(map(str, shape(g[0]['geometry']).bounds)), **B)
    bewaar('waterdeel.json', w)
    vl = gekozen(); print('gekozen', len(vl))
    # Een vlak kan ver buiten de gemeente doorlopen: ook daar de buren en bruggen ophalen.
    bb = ','.join(map(str, shapely.total_bounds([s.buffer(40) for _, s in vl])))
    bewaar('waterdeel_ruim.json', items('lv/bgt/ogc/v1/collections/waterdeel', bbox=bb, **B))
    bewaar('overbruggingsdeel.json', items('lv/bgt/ogc/v1/collections/overbruggingsdeel', bbox=bb, **B))
    werk = []
    for i, j in tegels(vl):
        b = (i * T, j * T, i * T + T, j * T + T)
        for jaar in range(2022, 2027):
            werk.append((W / 't' / f'cir_{jaar}_{i}_{j}.jpg', SERVICE['cir'] + '?' + urllib.parse.urlencode({
                'SERVICE': 'WMS', 'VERSION': '1.3.0', 'REQUEST': 'GetMap', 'LAYERS': LAGEN[jaar]['cir'], 'STYLES': '', 'CRS': 'EPSG:28992',
                'BBOX': ','.join(map(str, b)), 'WIDTH': 4 * T, 'HEIGHT': 4 * T, 'FORMAT': 'image/jpeg'}), b'\xff\xd8'))
        for c in ('dsm', 'dtm'):
            werk.append((W / 't' / f'{c}_{i}_{j}.tif', f'https://service.pdok.nl/rws/ahn/wcs/v1_0?SERVICE=WCS&VERSION=2.0.1&REQUEST=GetCoverage'
                         f'&COVERAGEID={c}_05m&FORMAT=image/tiff&SUBSET=x({b[0]},{b[2]})&SUBSET=y({b[1]},{b[3]})', b'II'))
    print('tegelbestanden', len(werk), flush=True)
    with ThreadPoolExecutor(8) as e:
        for n, _ in enumerate(e.map(tegel, werk), 1):
            if n % 200 == 0: print(n, flush=True)
    print('klaar')
