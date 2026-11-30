# =============================================================================
# WAT DOET DIT SCRIPT? (proef, ronde 5)
# Downloadt de AHN-hoogtedata (DSM en DTM, 0,5 m) bij PDOK voor het gebied van
# de signalen "mogelijk verhard of kaal". Daarmee kan groensignaal.py per vlak
# kijken of er iets met hoogte staat (struiken, bomen), ook als het op de foto
# niet groen lijkt.
# - DSM (Digital Surface Model): de hoogte van alles wat er staat, ook planten.
# - DTM (Digital Terrain Model): de hoogte van de kale grond (maaiveld).
# Het verschil (nDSM = DSM - DTM) is de hoogte van wat er op de grond staat.
#
# Welke AHN? PDOK levert alleen de "actuele" AHN. Dat is AHN4, ingewonnen
# tussen 30-11-2019 en 25-03-2022, in het voorjaar (bladloos seizoen), volgens
# de PDOK-metadata. AHN5 en AHN6 staan (nog) niet bij PDOK. Het precieze
# vliegmoment per plek staat alleen in de vlieglijndata van de AHN-viewer.
#
# WAT GAAT ERIN?
# - dashboard/meldingen_groen.geojson: de signalen "mogelijk verhard of kaal"
#   bepalen het gebied (met 10 m rand). Ontbreekt dat bestand, dan het hele testgebied.
#
# WAT KOMT ERUIT?
# - data/ahn/ahn4_dsm_05m.tif, data/ahn/ahn4_dtm_05m.tif en data/ahn/ahn_info.json
#   (herkomst). Deze bestanden staan in .gitignore en gaan niet mee in git.
#   Bestaan ze al, dan worden ze hergebruikt (met --opnieuw opnieuw ophalen).
#
# Gebruik:
#   python download_ahn.py
#   python download_ahn.py --opnieuw
# =============================================================================
import argparse
import json
import math
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import rasterio
import shapely
from pyproj import Transformer
from shapely.geometry import box, shape

from maak_meldingen import BBOX_3857

MAP = Path(__file__).resolve().parent
WCS = 'https://service.pdok.nl/rws/ahn/wcs/v1_0'
COVERAGES = {'dsm': 'dsm_05m', 'dtm': 'dtm_05m'}
UITMAP = MAP / 'data' / 'ahn'
RAND_M = 10          # extra rand rond de vlakken, zodat randpixels er zeker in zitten
RES = 0.5            # pixelgrootte van de AHN-rasters bij PDOK
# Herkomst, letterlijk uit de PDOK-metadata (NGR, dataset 41daef8b-155e-4608-b49c-c87ea45d931g,
# opgehaald 30-11-2026).
AHN_VERSIE = 'AHN4'
INWINPERIODE = ('2019-11-30', '2022-03-25')


# Het gebied: de omhullende van alle signalen "mogelijk verhard of kaal" in RD
# (meters), met een rand, afgerond op het 0,5 m-raster van AHN.
def gebied():
    pad = MAP / 'dashboard' / 'meldingen_groen.geojson'
    if pad.exists():
        fs = [f for f in json.loads(pad.read_text(encoding='utf-8'))['features']
              if f['properties']['type'] == 'mogelijk_verhard']
        tr = Transformer.from_crs(4326, 28992, always_xy=True)
        vormen = [shapely.transform(shape(f['geometry']), lambda c: np.column_stack(tr.transform(c[:, 0], c[:, 1])))
                  for f in fs]
        x0, y0, x1, y1 = shapely.union_all(vormen).bounds
        bron = f'{len(fs)} signalen mogelijk verhard in {pad.name}'
    else:
        tr = Transformer.from_crs(3857, 28992, always_xy=True)
        x0, y0, x1, y1 = shapely.transform(box(*BBOX_3857), lambda c: np.column_stack(tr.transform(c[:, 0], c[:, 1]))).bounds
        bron = 'hele testgebied (meldingen_groen.geojson ontbreekt)'
    x0, y0 = math.floor((x0 - RAND_M) / RES) * RES, math.floor((y0 - RAND_M) / RES) * RES
    x1, y1 = math.ceil((x1 + RAND_M) / RES) * RES, math.ceil((y1 + RAND_M) / RES) * RES
    return (x0, y0, x1, y1), bron


# Haalt één raster op met een WCS GetCoverage-verzoek. Controleert dat er echt
# een GeoTIFF terugkomt (fouten komen als XML), en probeert het een paar keer.
def haal(coverage, bbox, doel, pogingen=3):
    x0, y0, x1, y1 = bbox
    params = [('service', 'WCS'), ('version', '2.0.1'), ('request', 'GetCoverage'), ('coverageId', coverage),
              ('subset', f'x({x0},{x1})'), ('subset', f'y({y0},{y1})'), ('format', 'image/tiff')]
    url = WCS + '?' + urllib.parse.urlencode(params, safe='(),')
    laatste = None
    for poging in range(pogingen):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'bgt-ahn-proef/1.0'})
            with urllib.request.urlopen(req, timeout=300) as r:
                inhoud, ctype = r.read(), r.headers.get('Content-Type', '')
            if 'tiff' not in ctype:
                raise RuntimeError(f'geen GeoTIFF maar {ctype}: {inhoud[:300]!r}')
            doel.write_bytes(inhoud)
            with rasterio.open(doel) as ds:   # controle: leesbaar, juiste CRS en resolutie
                if ds.crs.to_epsg() != 28992 or abs(ds.res[0] - RES) > 1e-6:
                    raise RuntimeError(f'onverwacht raster: {ds.crs}, {ds.res}')
            return url
        except Exception as e:  # noqa: BLE001 - opnieuw proberen, daarna echt falen
            laatste = e
            time.sleep(3 * (poging + 1))
    raise SystemExit(f'FOUT: AHN-download mislukt na {pogingen} pogingen ({coverage}).\n  {url}\n  {laatste}')


def main():
    parser = argparse.ArgumentParser(description='Download AHN DSM en DTM (0,5 m) bij PDOK voor de proef.')
    parser.add_argument('--opnieuw', action='store_true', help='ook ophalen als de bestanden al bestaan')
    args = parser.parse_args()
    paden = {k: UITMAP / f'ahn4_{k}_05m.tif' for k in COVERAGES}
    info_pad = UITMAP / 'ahn_info.json'
    if not args.opnieuw and all(p.exists() for p in paden.values()) and info_pad.exists():
        print(f'AHN bestaat al, hergebruikt: {UITMAP}')
        return
    UITMAP.mkdir(parents=True, exist_ok=True)
    bbox, bron = gebied()
    print(f'AHN ophalen voor {bron}: RD {bbox}')
    urls = {k: haal(c, bbox, paden[k]) for k, c in COVERAGES.items()}
    info = {
        'ahn_versie': AHN_VERSIE, 'inwinperiode_metadata': ' t/m '.join(INWINPERIODE),
        'opmerking': 'Ingewonnen in het voorjaar (bladloos seizoen). Exact vliegmoment per plek: vlieglijndata AHN-viewer.',
        'service': WCS, 'coverages': COVERAGES, 'bbox_rd': list(bbox), 'gebied': bron, 'resolutie_m': RES,
        'gedownload_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'urls': urls,
    }
    info_pad.write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding='utf-8')
    for k, p in paden.items():
        print(f'  {k}: {p.relative_to(MAP)} ({p.stat().st_size / 1e6:.1f} MB)')


if __name__ == '__main__':
    main()
