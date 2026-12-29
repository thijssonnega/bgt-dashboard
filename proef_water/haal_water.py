# Haalt de BGT-lagen en AHN-hoogte van het testgebied op bij PDOK, buiten de repo.
# Map: omgevingsvariabele WATER_DATA (standaard ~/bgt_water_data). De luchtfoto's
# 2022-2026 van het testgebied stonden al in data/ en worden alleen gelezen.
import json, os, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
W = Path(os.environ.get('WATER_DATA', Path.home() / 'bgt_water_data'))
RD = 'http://www.opengis.net/def/crs/EPSG/0/28992'
BBOX = '131031.75,448975.5,132033,449593'


def open_url(u, pogingen=4):
    for i in range(pogingen):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'bgt-meetronde/1.0'}), timeout=120).read()
        except Exception:
            if i == pogingen - 1:
                raise
            time.sleep(3 * (i + 1))


def laag(c):
    u, alle = f'https://api.pdok.nl/lv/bgt/ogc/v1/collections/{c}/items?' + urllib.parse.urlencode(
        {'f': 'json', 'limit': 1000, 'bbox': BBOX, 'bbox-crs': RD, 'crs': RD}), {}
    while u:
        d = json.loads(open_url(u))
        alle |= {f['id']: f for f in d['features']}
        u = next((l['href'] for l in d['links'] if l['rel'] == 'next'), None)
    (W / f'{c}_ruw.json').write_text(json.dumps(list(alle.values())))
    return c, len(alle)


def ahn(c):
    b = open_url(f'https://service.pdok.nl/rws/ahn/wcs/v1_0?SERVICE=WCS&VERSION=2.0.1&REQUEST=GetCoverage&COVERAGEID={c}_05m'
                 '&FORMAT=image/tiff&SUBSET=x(131025,132040)&SUBSET=y(448970,449600)')
    (W / f'ahn_{c}.tif').write_bytes(b)
    return c, len(b)


if __name__ == '__main__':
    W.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as e:
        for r in [*e.map(laag, ('waterdeel', 'overbruggingsdeel', 'wegdeel', 'begroeidterreindeel')), *e.map(ahn, ('dsm', 'dtm'))]:
            print(*r)
