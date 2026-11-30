# =============================================================================
# WAT DOET DIT SCRIPT? (proef, ronde 5; sinds ronde 6 alleen informatie)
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
# - data/ahn/<versie>_dsm_05m.tif en <versie>_dtm_05m.tif (bijv. ahn4_...),
#   data/ahn/<versie>_info.json (herkomst) en data/ahn/ahn_info.json: welke
#   versie groensignaal.py gebruikt. Deze bestanden staan in .gitignore.
#   Bestaan ze al, dan worden ze hergebruikt (met --opnieuw opnieuw ophalen).
#
# ANDERE AHN-VERSIE (ronde 6): met --ahn-versie, bijv. --ahn-versie AHN6.
# PDOK levert altijd alleen de "actuele" AHN. Het script leest in de PDOK-
# metadata welke versie dat nu is en stopt als die niet overeenkomt met wat je
# vraagt. Zo wordt nooit stilletjes een andere versie gebruikt. De inwinperiode
# komt ook uit de metadata.
#
# Gebruik:
#   python download_ahn.py
#   python download_ahn.py --opnieuw
#   python download_ahn.py --ahn-versie AHN6 --opnieuw
# =============================================================================
import argparse
import html
import json
import math
import re
import shutil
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
STANDAARD_VERSIE = 'AHN4'   # wat PDOK op 30-11-2026 levert (ingewonnen 2019-11-30 t/m 2022-03-25)
# Waar de metadata staat: de capabilities verwijzen naar de servicemetadata
# (daarin "Het huidige AHN is versie ..."), de ATOM-feed naar de datasetmetadata
# (daarin de inwinperiode).
CAPS = WCS + '?request=GetCapabilities&service=WCS'
ATOM_DSM = 'https://service.pdok.nl/rws/actueel-hoogtebestand-nederland/atom/dsm_05m.xml'


def lees_tekst(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'bgt-ahn-proef/1.0'})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read().decode('utf-8', errors='replace')


# Welke AHN-versie levert PDOK nu, en wat is de inwinperiode? Uit de metadata.
# Geeft (versie of None, (begin, eind) of None).
def pdok_metadata():
    versie = periode = None
    try:
        caps = lees_tekst(CAPS)
        m = re.search(r'<inspire_common:URL>([^<]+)', caps)
        if m:
            v = re.search(r'huidige AHN is versie (\d+)', lees_tekst(html.unescape(m[1])))
            versie = f'AHN{v[1]}' if v else None
        atom = lees_tekst(ATOM_DSM)
        d = re.search(r'href="([^"]*GetRecordById[^"]*)"[^>]*rel="describedby"', atom)
        if d:
            ds = lees_tekst(html.unescape(d[1]))
            b, e = re.search(r'<gml:beginPosition>([^<]+)', ds), re.search(r'<gml:endPosition>([^<]+)', ds)
            periode = (b[1].strip(), e[1].strip()) if b and e else None
            if versie is None:
                v = re.search(r'\bAHN(\d)\b', ds)
                versie = f'AHN{v[1]}' if v else None
    except Exception as e:  # noqa: BLE001 - dan blijft het onbekend en stopt main()
        print(f'  LET OP: PDOK-metadata niet gelezen: {e}')
    return versie, periode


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
    parser.add_argument('--ahn-versie', default=STANDAARD_VERSIE,
                        help=f'welke AHN-versie (standaard {STANDAARD_VERSIE}); PDOK moet die als actuele AHN leveren')
    args = parser.parse_args()
    versie = args.ahn_versie.upper().replace(' ', '')
    paden = {k: UITMAP / f'{versie.lower()}_{k}_05m.tif' for k in COVERAGES}
    info_versie = UITMAP / f'{versie.lower()}_info.json'
    actief = UITMAP / 'ahn_info.json'

    # Hergebruiken als deze versie er al is; dan alleen "actief" maken.
    if not args.opnieuw and all(p.exists() for p in paden.values()):
        if info_versie.exists():
            shutil.copyfile(info_versie, actief)
            print(f'{versie} bestaat al, hergebruikt: {UITMAP}')
            return
        if actief.exists() and json.loads(actief.read_text(encoding='utf-8')).get('ahn_versie') == versie:
            # Bestanden van voor ronde 6 (zonder <versie>_info.json): info aanvullen.
            info = json.loads(actief.read_text(encoding='utf-8'))
            info['bestanden'] = {k: p.name for k, p in paden.items()}
            for doel in (info_versie, actief):
                doel.write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding='utf-8')
            print(f'{versie} bestaat al, hergebruikt: {UITMAP}')
            return

    # Welke versie levert PDOK nu? Alleen downloaden als dat de gevraagde is.
    versie_pdok, periode = pdok_metadata()
    if versie_pdok is None:
        raise SystemExit('FOUT: kon in de PDOK-metadata niet vinden welke AHN-versie de WCS levert. '
                         'Niets gedownload, zodat er geen data met een verkeerd label komt.')
    if versie_pdok != versie:
        raise SystemExit(f'FOUT: PDOK levert nu {versie_pdok}, niet {versie}. Niets gedownload. '
                         f'Probeer het opnieuw als {versie} de actuele AHN bij PDOK is.')
    UITMAP.mkdir(parents=True, exist_ok=True)
    bbox, bron = gebied()
    print(f'{versie} ophalen voor {bron}: RD {bbox}')
    urls = {k: haal(c, bbox, paden[k]) for k, c in COVERAGES.items()}
    info = {
        'ahn_versie': versie,
        'inwinperiode_metadata': ' t/m '.join(periode) if periode else 'onbekend',
        'opmerking': 'Uit de PDOK-metadata. Exact vliegmoment per plek: vlieglijndata AHN-viewer.',
        'service': WCS, 'coverages': COVERAGES, 'bbox_rd': list(bbox), 'gebied': bron, 'resolutie_m': RES,
        'gedownload_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'urls': urls,
        'bestanden': {k: p.name for k, p in paden.items()},
    }
    for doel in (info_versie, actief):
        doel.write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding='utf-8')
    for k, p in paden.items():
        print(f'  {k}: {p.relative_to(MAP)} ({p.stat().st_size / 1e6:.1f} MB)')
    print(f"  inwinperiode volgens PDOK-metadata: {info['inwinperiode_metadata']}")


if __name__ == '__main__':
    main()
