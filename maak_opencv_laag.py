# =============================================================================
# WAT DOET DIT SCRIPT?
# Zet de OpenCV-groenwaarden per BGT-vlak klaar voor het dashboard.
# groensignaal.py --vergelijk --opencv schrijft die waarden alleen naar een
# CSV in data/. Het dashboard leest geen CSV's, daarom maakt dit script er
# een klein JSON-bestand van: per lokaal_id het aandeel OpenCV-groen in beide
# jaren, de verandering, en ter vergelijking ExG en NDVI uit dezelfde CSV.
# Er wordt niets bijverzonnen: een vlak zonder OpenCV-waarde (bijvoorbeeld
# helemaal in de schaduw) krijgt "null", niet 0.
#
# OpenCV is extra informatie (beta) en telt niet mee voor de meldingen.
# Dit script raakt de meldingsbestanden niet aan.
#
# WAT GAAT ERIN?
# - data/groensignaal_<oud>_<nieuw>.csv (uit groensignaal.py --vergelijk --opencv)
# - drempels.json, deel "opencv": kaart_jaren en kaart_verandering
#
# WAT KOMT ERUIT?
# - dashboard/opencv_vlakken.json
#
# Gebruik:
#   python maak_opencv_laag.py
# =============================================================================
import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import drempels as dr

MAP = Path(__file__).resolve().parent


# Leest een getal uit de CSV. Lege cellen (of "None") worden null, nooit 0:
# "geen waarde" is iets anders dan "geen groen".
def getal(tekst):
    return None if tekst in (None, '', 'None') else float(tekst)


# Deelt een vlak in voor de kleur op de kaart: afname, gelijk of toename,
# of geen_waarde als OpenCV voor dit vlak niets heeft.
def klasse(verschil, grens):
    if verschil is None:
        return 'geen_waarde'
    if verschil <= -grens:
        return 'afname'
    if verschil >= grens:
        return 'toename'
    return 'gelijk'


def main():
    parser = argparse.ArgumentParser(description='Maak dashboard/opencv_vlakken.json uit de OpenCV-kolommen van de CSV.')
    parser.add_argument('--uitvoer', default='dashboard/opencv_vlakken.json')
    parser.add_argument('--data', default='data', help='map met de CSV van groensignaal.py')
    dr.voeg_argumenten_toe(parser)
    args = parser.parse_args()
    d = dr.laad(args.drempels, args.drempel)
    ocv = d.get('opencv', {})
    oud, nieuw = ocv.get('kaart_jaren', [2024, 2026])
    grens = ocv.get('kaart_verandering', 0.1)

    uit = Path(args.uitvoer)
    if uit.exists():
        parser.error(f'{uit} bestaat al; verwijder het of kies een andere naam')
    bron = Path(args.data) / f'groensignaal_{oud}_{nieuw}.csv'
    if not bron.exists():
        raise SystemExit(f'FOUT: {bron} ontbreekt. Draai eerst groensignaal.py --vergelijk {oud} {nieuw} --opencv.')
    raw = bron.read_bytes()
    rijen = list(csv.DictReader(raw.decode('utf-8').splitlines(), delimiter=';'))
    kol_oud, kol_nieuw = f'ocv_aandeel_{oud}', f'ocv_aandeel_{nieuw}'
    if not rijen or kol_oud not in rijen[0]:
        # De CSV is zonder --opencv gemaakt: dan zijn er echt geen OpenCV-waarden.
        raise SystemExit(f'FOUT: {bron} heeft geen kolom {kol_oud}. Draai groensignaal.py met --opencv '
                         '(of bouw_dashboard.py zonder --zonder-opencv).')

    vlakken, telling = {}, {'afname': 0, 'gelijk': 0, 'toename': 0, 'geen_waarde': 0}
    for r in rijen:
        a, b = getal(r[kol_oud]), getal(r[kol_nieuw])
        verschil = None if a is None or b is None else b - a
        k = klasse(verschil, grens)
        telling[k] += 1
        vlakken[r['lokaal_id']] = {
            'ocv_oud': a, 'ocv_nieuw': b, 'ocv_verschil': verschil, 'klasse': k,
            'schaduw_weggelaten': getal(r.get('ocv_schaduw_weggelaten')),
            'exg_oud': getal(r.get(f'exg_aandeel_{oud}')), 'exg_nieuw': getal(r.get(f'exg_aandeel_{nieuw}')),
            'ndvi_oud': getal(r.get(f'ndvi_aandeel_{oud}')), 'ndvi_nieuw': getal(r.get(f'ndvi_aandeel_{nieuw}')),
        }

    resultaat = {
        'metadata': {
            'jaren': [oud, nieuw],
            'bron': bron.name,
            'sha256_bron': hashlib.sha256(raw).hexdigest(),
            'gegenereerd_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
            'kaart_verandering': grens,
            'schaduwfilter': 'ocv_schaduw_weggelaten' in rijen[0],
            'schaduw_v': ocv.get('schaduw_v') if 'ocv_schaduw_weggelaten' in rijen[0] else None,
            'aantal_per_klasse': telling,
            'uitleg': 'OpenCV is extra informatie (beta) en telt niet mee voor de meldingen. Aandeel groen per '
                      'BGT-vlak volgens de HSV-methode van DMG 1/2 (groen_opencv.py). Afname/toename: verandering '
                      f'van minstens {grens * 100:.0f} procentpunt.',
        },
        'vlakken': vlakken,
    }
    uit.parent.mkdir(parents=True, exist_ok=True)
    uit.write_text(json.dumps(resultaat, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(f'{len(vlakken)} vlakken ({oud}-{nieuw}) -> {uit}: ' + ', '.join(f'{k} {n}' for k, n in telling.items()))


if __name__ == '__main__':
    main()
