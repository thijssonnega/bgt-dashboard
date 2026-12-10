# =============================================================================
# WAT DOET DIT SCRIPT? (meetronde gemeente, branch feature/gemeente-meetronde)
# Draait de keten voor de hele gemeente IJsselstein in plaats van alleen het
# testgebied, en meet de looptijd per stap. Dit is een meting, geen nieuw
# product. De uitvoer van het testgebied (dashboard/, data/) wordt niet
# aangeraakt.
#
# Downloads (overslaan met --zonder-downloads):
#   1. gemeentegrens GM0353 bij PDOK (bestuurlijke gebieden, OGC API)
#   2. alle begroeide terreindelen binnen die grens (BGT OGC API, alle pagina's),
#      met dezelfde selectie als de werkset: eind_registratie en
#      termination_date leeg
#   3. luchtfoto's 2026 en 2024, RGB en infrarood (tegels + .vrt). Alleen wat
#      de meldingen nodig hebben; de andere jaarparen worden overgeslagen.
#   4. AHN (DSM en DTM, tegels + .vrt), alleen informatie (overslaan met --zonder-ahn)
#   Alles in data_gemeente/ (staat in .gitignore).
#
# Keten (zelfde stappen en drempels als bouw_dashboard.py, alleen het jaarpaar
# 2024-2026, want alleen dat zit in meldingen_alle_v3.geojson):
#   maak_meldingen.py, groensignaal.py (2026), groensignaal.py --vergelijk 2024 2026,
#   maak_opencv_laag.py, voeg_samen.py (2x), en een kopie van het dashboard.
#   Uitvoer in uitvoer_gemeente/dashboard/ en uitvoer_gemeente/data/.
#
# Looptijden: uitvoer_gemeente/looptijden_<met|zonder>_downloads.json, met de
# computer waarop is gemeten. Logboek per stap in uitvoer_gemeente/logs/.
#
# Ronde 9: --ahn-bron dataportaal gebruikt AHN6 (kaartbladen van het Dataportaal
# AHN, zie download_ahn.py) in data_gemeente/ahn6/ in plaats van AHN4 van PDOK.
# --niet-meten bouwt opnieuw zonder looptijden_*.json te overschrijven (de
# meting van de meetronde blijft dan staan).
#
# Gebruik:
#   python meetronde_gemeente.py                       (met downloads)
#   python meetronde_gemeente.py --zonder-downloads    (alleen de keten)
#   python meetronde_gemeente.py --ahn-bron dataportaal --niet-meten
# =============================================================================
import argparse
import ctypes
import json
import os
import platform
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

MAP = Path(__file__).resolve().parent
DATA = MAP / 'data_gemeente'
UIT = MAP / 'uitvoer_gemeente'
GEMEENTE = 'GM0353'
GRENS = DATA / f'gemeentegrens_{GEMEENTE}.geojson'
WERKSET = DATA / 'BGT_gemeente_IJsselstein_actueel.geojson'
GRENS_URL = ('https://api.pdok.nl/kadaster/bestuurlijkegebieden/ogc/v1/collections/gemeentegebied/items?'
             + urllib.parse.urlencode({'f': 'json', 'identificatie': GEMEENTE}))
BGT_URL = 'https://api.pdok.nl/lv/bgt/ogc/v1/collections/begroeidterreindeel/items'
AGENT = {'User-Agent': 'bgt-meetronde/1.0'}
JAREN = (2026, 2024)    # 2026: meldingen; 2024: eerder_groen, X-signalen en OpenCV-laag


def lees_json(url, pogingen=4):
    laatste = None
    for poging in range(pogingen):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=120) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001 - opnieuw proberen, daarna echt falen
            laatste = e
            time.sleep(3 * (poging + 1))
    raise SystemExit(f'FOUT: {url}\n  {laatste}')


def haal_grens():
    d = lees_json(GRENS_URL)
    if d.get('numberReturned') != 1 or d['features'][0]['properties'].get('identificatie') != GEMEENTE:
        raise SystemExit(f'FOUT: gemeentegrens {GEMEENTE} niet eenduidig gevonden')
    DATA.mkdir(exist_ok=True)
    GRENS.write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8')
    p = d['features'][0]['properties']
    return {'gemeente': f"{p['naam']} ({p['identificatie']})", 'url': GRENS_URL, 'opgehaald': d.get('timeStamp')}


# Alle begroeide terreindelen in de omhullende van de grens, alle pagina's;
# daarna de selectie van de werkset en alleen wat de grens raakt of erbinnen ligt.
def haal_bgt():
    from shapely.geometry import shape
    import shapely
    grens = shapely.union_all([shape(f['geometry']) for f in json.loads(GRENS.read_bytes())['features']])
    x0, y0, x1, y1 = grens.bounds
    url = BGT_URL + '?' + urllib.parse.urlencode({'f': 'json', 'limit': 1000, 'bbox': f'{x0},{y0},{x1},{y1}'})
    alle, paginas, eerste_stempel = [], 0, None
    while url:
        d = lees_json(url)
        paginas += 1
        eerste_stempel = eerste_stempel or d.get('timeStamp')
        alle.extend(d['features'])
        url = next((l['href'] for l in d.get('links', []) if l.get('rel') == 'next'), None)
    uniek = {}
    for f in alle:                       # dezelfde versie twee keer (paginering) telt één keer
        uniek.setdefault((f.get('id'), f['properties'].get('lokaal_id')), f)
    actueel = [f for f in uniek.values()
               if f['properties'].get('eind_registratie') is None and f['properties'].get('termination_date') is None]
    binnen = [f for f in actueel if shape(f['geometry']).intersects(grens)]
    binnen.sort(key=lambda f: f['properties'].get('lokaal_id') or '')
    uit = [{'type': 'Feature', 'properties': f['properties'], 'geometry': f['geometry'], 'id': f.get('id')} for f in binnen]
    WERKSET.write_text(json.dumps({'type': 'FeatureCollection', 'features': uit}, ensure_ascii=False), encoding='utf-8')
    kruist = sum(not shape(f['geometry']).within(grens) for f in binnen)
    lokaal = Counter(f['properties'].get('lokaal_id') for f in binnen)
    info = {
        'bron': BGT_URL, 'bbox_wgs84': [x0, y0, x1, y1], 'paginas': paginas, 'opgehaald': eerste_stempel,
        'features_api': len(alle), 'dubbel_door_paginering': len(alle) - len(uniek),
        'niet_actueel_weggelaten': len(uniek) - len(actueel),
        'buiten_grens_weggelaten': len(actueel) - len(binnen),
        'aantal_objecten': len(binnen), 'kruist_de_grens': kruist,
        'dubbele_lokaal_id': sum(n - 1 for n in lokaal.values() if n > 1),
        'per_bronhouder': dict(Counter(f['properties'].get('bronhouder') for f in binnen).most_common()),
        'geometrie': dict(Counter(f['geometry']['type'] for f in binnen)),
    }
    WERKSET.with_suffix('.info.json').write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding='utf-8')
    return info


def haal_luchtfotos():
    sys.path.insert(0, str(MAP))
    import groensignaal as gs
    gs.stel_gebied_in(GRENS, WERKSET)
    uit = {}
    for jaar in JAREN:
        for soort in ('rgb', 'cir'):
            t = time.perf_counter()
            pad, info = gs.download(soort, DATA, jaar)
            uit[f'{soort}_{jaar}'] = {'bestand': pad.name, 'tegels': info.get('tegels'),
                                     'grootste_tegel_mb': info.get('grootste_tegel_mb'),
                                     'seconden': round(time.perf_counter() - t, 1)}
    return uit


def draai(naam, *argumenten):
    opdracht = [sys.executable, *map(str, argumenten)]
    (UIT / 'logs').mkdir(parents=True, exist_ok=True)
    log = UIT / 'logs' / f'{naam}.log'
    print(f'>>> {naam}: ' + ' '.join(opdracht[1:]), flush=True)
    with open(log, 'w', encoding='utf-8') as fh:
        r = subprocess.run(opdracht, cwd=MAP, stdout=fh, stderr=subprocess.STDOUT,
                           env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
    if r.returncode != 0:
        raise SystemExit(f'FOUT: {naam} stopte met code {r.returncode}; zie {log}')


def computer():
    class Geheugen(ctypes.Structure):
        _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong)] + \
                   [(n, ctypes.c_ulonglong) for n in ('tot', 'vrij', 'totpf', 'vrijpf', 'totv', 'vrijv', 'ext')]
    ram = None
    if os.name == 'nt':
        g = Geheugen(); g.dwLength = ctypes.sizeof(Geheugen)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(g))
        ram = round(g.tot / 2 ** 30, 1)
    cpu = platform.processor()
    if os.name == 'nt':
        try:
            cpu = subprocess.run(['powershell', '-NoProfile', '-Command', '(Get-CimInstance Win32_Processor).Name'],
                                 capture_output=True, text=True, timeout=60).stdout.strip() or cpu
        except Exception:  # noqa: BLE001 - dan de korte naam
            pass
    return {'processor': cpu, 'kernen': os.cpu_count(), 'werkgeheugen_gb': ram,
            'besturingssysteem': platform.platform(), 'python': platform.python_version()}


def main():
    parser = argparse.ArgumentParser(description='Meetronde: de keten voor de hele gemeente IJsselstein.')
    parser.add_argument('--zonder-downloads', action='store_true', help='alleen de keten; downloads moeten er al zijn')
    parser.add_argument('--zonder-ahn', action='store_true', help='AHN niet downloaden (ahn_oordeel "geen data")')
    parser.add_argument('--ahn-bron', choices=('pdok', 'dataportaal'), default='pdok',
                        help='pdok (AHN4, standaard) of dataportaal (AHN6-kaartbladen uit ahn6_dsm.txt/ahn6_dtm.txt)')
    parser.add_argument('--niet-meten', action='store_true',
                        help='looptijden_*.json niet overschrijven (alleen opnieuw bouwen)')
    args = parser.parse_args()
    ahn_map = DATA / ('ahn6' if args.ahn_bron == 'dataportaal' else 'ahn')
    tijden, info = {}, {}
    begin = time.perf_counter()

    def stap(naam, functie, *a):
        t = time.perf_counter()
        resultaat = functie(*a)
        tijden[naam] = round(time.perf_counter() - t, 1)
        print(f'    {naam}: {tijden[naam]} s', flush=True)
        return resultaat

    if args.zonder_downloads:
        ontbreekt = [p for p in (GRENS, WERKSET) if not p.exists()]
        if ontbreekt:
            raise SystemExit(f'FOUT: {ontbreekt} ontbreekt; draai eerst zonder --zonder-downloads')
    else:
        DATA.mkdir(exist_ok=True)
        info['grens'] = stap('download gemeentegrens', haal_grens)
        info['bgt'] = stap('download BGT', haal_bgt)
        print(f"    {info['bgt']['aantal_objecten']} objecten; per bronhouder {info['bgt']['per_bronhouder']}")
        info['luchtfoto'] = stap("download luchtfoto's (2026 en 2024, RGB en infrarood)", haal_luchtfotos)
        if not args.zonder_ahn:
            stap('download AHN', draai, 'download_ahn', 'download_ahn.py', '--gebied', GRENS, '--werkset', WERKSET,
                 '--uitmap', ahn_map, *(['--ahn-bron', 'dataportaal'] if args.ahn_bron == 'dataportaal' else []))
    downloads = round(time.perf_counter() - begin, 1)

    # Eigen uitvoer van een vorige meting opruimen (de scripts overschrijven niets).
    d, c = UIT / 'dashboard', UIT / 'data'
    for patroon in ('meldingen*.geojson', 'bgt_vlakken.geojson', 'opencv_vlakken.json'):
        for p in d.glob(patroon):
            p.unlink()
    for p in c.glob('groensignaal_*.csv'):
        p.unlink()
    d.mkdir(parents=True, exist_ok=True)
    c.mkdir(parents=True, exist_ok=True)

    t_keten = time.perf_counter()
    gs = ['groensignaal.py', WERKSET, '--gebied', GRENS, '--data', DATA, '--csv', c, '--opencv', '--ahn-map', ahn_map]
    stap('maak_meldingen', draai, 'maak_meldingen', 'maak_meldingen.py', WERKSET, '--gebied', GRENS,
         '--uitvoer', d / 'meldingen.geojson')
    stap('groensignaal 2026', draai, 'groensignaal_2026', *gs, '--uitvoer', d / 'meldingen_groen.geojson')
    stap('groensignaal 2024-2026', draai, 'groensignaal_2024_2026', *gs, '--vergelijk', 2024, 2026,
         '--uitvoer', d / 'meldingen_groen_verschil_2024_2026.geojson')
    stap('maak_opencv_laag', draai, 'maak_opencv_laag', 'maak_opencv_laag.py', '--data', c,
         '--uitvoer', d / 'opencv_vlakken.json')
    stap('voeg_samen (1)', draai, 'voeg_samen_1', 'voeg_samen.py', d / 'meldingen.geojson', d / 'meldingen_groen.geojson',
         '--uitvoer', d / 'meldingen_alle.geojson')
    stap('voeg_samen (2)', draai, 'voeg_samen_2', 'voeg_samen.py', d / 'meldingen_alle.geojson',
         d / 'meldingen_groen_verschil_2024_2026.geojson', '--vervang-typen', 'typen_verschil_algemeen.json',
         '--uitvoer', d / 'meldingen_alle_v3.geojson')

    def kopieer_dashboard():
        shutil.copyfile(MAP / 'dashboard' / 'index.html', d / 'index.html')
        shutil.copytree(MAP / 'dashboard' / 'lib', d / 'lib', dirs_exist_ok=True)
    stap('dashboard kopiëren', kopieer_dashboard)
    keten = round(time.perf_counter() - t_keten, 1)

    m = json.loads((d / 'meldingen_alle_v3.geojson').read_text(encoding='utf-8'))['metadata']
    n = m['aantal_objecten']
    modus = 'zonder_downloads' if args.zonder_downloads else 'met_downloads'
    totaal = round(time.perf_counter() - begin, 1)
    resultaat = {
        'gemeten_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'modus': modus, 'computer': computer(), 'aantal_objecten': n,
        'seconden_per_stap': tijden, 'seconden_downloads': downloads if not args.zonder_downloads else 0,
        'seconden_keten': keten, 'seconden_totaal': totaal,
        'objecten_per_minuut_keten': round(n / (keten / 60)), 'objecten_per_minuut_totaal': round(n / (totaal / 60)),
        'criterium_4': {'eis': '1000 objecten in 5 minuten (200 per minuut)',
                        'keten': n / (keten / 60) >= 200, 'totaal': n / (totaal / 60) >= 200},
        'meldingen': m['score']['aantal_meldingen'], 'signalen': m['score']['aantal_signalen'],
        **info,
    }
    if args.niet_meten:
        print(f'(--niet-meten: looptijden_{modus}.json niet overschreven)')
    else:
        (UIT / f'looptijden_{modus}.json').write_text(json.dumps(resultaat, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f"\nKlaar ({modus}): {n} objecten, keten {keten} s ({resultaat['objecten_per_minuut_keten']}/min), "
          f"totaal {totaal} s; {m['score']['aantal_meldingen']} meldingen ({m['score']['aantal_signalen']} signalen)")


if __name__ == '__main__':
    main()
