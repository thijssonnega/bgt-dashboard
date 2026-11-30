# =============================================================================
# WAT DOET DIT SCRIPT?
# Bouwt alle bestanden voor het dashboard in één keer opnieuw op.
# 1. Het zet de bestaande uitvoer eerst opzij in oud/<tijdstempel>/, zodat er
#    nooit iets verloren gaat en de andere scripts (die niets overschrijven)
#    gewoon kunnen draaien.
# 2. Daarna draait het de hele keten:
#    download_ahn.py        -> data/ahn/ (AHN4 DSM/DTM, proef; hergebruikt als ze er al zijn)
#    maak_meldingen.py      -> dashboard/meldingen.geojson en bgt_vlakken.geojson
#    groensignaal.py        -> dashboard/meldingen_groen.geojson (2026)
#    groensignaal.py --vergelijk voor 2022-2023, 2023-2024, 2024-2026 en 2025-2026
#    maak_opencv_laag.py    -> dashboard/opencv_vlakken.json (OpenCV-kaartlaag, alleen met OpenCV)
#    voeg_samen.py          -> dashboard/meldingen_alle.geojson
#    voeg_samen.py          -> dashboard/meldingen_alle_v3.geojson (dit laadt het dashboard)
#    Standaard met de OpenCV-groenherkenning (extra kolommen in de CSV's in data/).
#
# WAT GAAT ERIN?
# - data/BGT_testgebied_actueel.geojson en de luchtfoto's in data/ (worden
#   hergebruikt; ontbreekt er een, dan downloadt groensignaal.py hem).
# - drempels.json, eventueel met --drempel NAAM=WAARDE voor één keer.
#
# WAT KOMT ERUIT?
# - Alle bestanden in dashboard/ en de CSV's in data/, en een overzicht met
#   het aantal meldingen (signalen) per soort.
#
# Gebruik:
#   python bouw_dashboard.py
#   python bouw_dashboard.py --zonder-opencv
#   python bouw_dashboard.py --drempel KLEIN_M2=3 --info-telt-mee
#   python bouw_dashboard.py --ahn-versie AHN6   (AHN-informatie met een andere versie)
# =============================================================================
import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import drempels as dr

MAP = Path(__file__).resolve().parent
WERKSET = 'data/BGT_testgebied_actueel.geojson'
# Jaarparen die worden vergeleken. 2025-2026 houdt zijn oorspronkelijke bestandsnaam.
JAARPAREN = [(2022, 2023), (2023, 2024), (2024, 2026), (2025, 2026)]
# Wat er opzij wordt gezet: alle uitvoer van de keten. De luchtfoto's en de
# werkset blijven staan, want die zijn invoer.
UITVOER = ['dashboard/meldingen*.geojson', 'dashboard/bgt_vlakken.geojson', 'dashboard/opencv_vlakken.json',
           'data/groensignaal_*.csv']


# Zet alle bestaande uitvoer in oud/<tijdstempel>/, met dezelfde mappen
# (dashboard/, data/) als in het project. Geeft de map terug.
def zet_opzij():
    stempel = datetime.now().strftime('%Y%m%d-%H%M%S')
    doel = MAP / 'oud' / stempel
    verplaatst = 0
    for patroon in UITVOER:
        for pad in sorted(MAP.glob(patroon)):
            nieuw = doel / pad.relative_to(MAP)
            nieuw.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(pad), str(nieuw))
            verplaatst += 1
    print(f'{verplaatst} bestaande bestanden verplaatst naar {doel.relative_to(MAP)}')
    return doel


# Draait één script van de keten. Stopt alles als het script een fout geeft,
# zodat je nooit een half gebouwd dashboard krijgt zonder het te merken.
def draai(*argumenten):
    opdracht = [sys.executable, *map(str, argumenten)]
    print('\n>>> ' + ' '.join(opdracht[1:]), flush=True)
    resultaat = subprocess.run(opdracht, cwd=MAP)
    if resultaat.returncode != 0:
        raise SystemExit(f'FOUT: {argumenten[0]} stopte met code {resultaat.returncode}. '
                         'De vorige uitvoer staat in oud/.')


def main():
    parser = argparse.ArgumentParser(description='Bouw alle dashboardbestanden opnieuw op.')
    parser.add_argument('--zonder-opencv', action='store_true',
                        help='zonder OpenCV-groenherkenning (de meldingen blijven hetzelfde)')
    parser.add_argument('--info-telt-mee', action='store_true',
                        help='laat ook signalen met ernst info als melding tellen')
    parser.add_argument('--ahn-versie', default=None,
                        help='AHN-versie voor de AHN-informatie, bijv. AHN6 (standaard die van download_ahn.py)')
    dr.voeg_argumenten_toe(parser)
    args = parser.parse_args()

    # Eerst de drempels controleren, zodat een typefout niets verplaatst.
    dr.laad(args.drempels, args.drempel)
    drempel_opties = ['--drempels', args.drempels] + [x for w in args.drempel for x in ('--drempel', w)]
    opencv = [] if args.zonder_opencv else ['--opencv']
    info = ['--info-telt-mee'] if args.info_telt_mee else []

    # AHN (proef, ronde 5) vóór het opzijzetten: download_ahn.py bepaalt het
    # gebied uit dashboard/meldingen_groen.geojson en hergebruikt bestaande bestanden.
    draai('download_ahn.py', *(['--ahn-versie', args.ahn_versie] if args.ahn_versie else []))
    zet_opzij()
    draai('maak_meldingen.py', WERKSET, '--uitvoer', 'dashboard/meldingen.geojson', *drempel_opties)
    draai('groensignaal.py', WERKSET, '--uitvoer', 'dashboard/meldingen_groen.geojson', *opencv, *drempel_opties)
    for oud, nieuw in JAARPAREN:
        draai('groensignaal.py', WERKSET, '--vergelijk', oud, nieuw, *opencv, *drempel_opties)
    # OpenCV-waarden per vlak klaarzetten voor de kaartlaag in het dashboard
    # (alleen met OpenCV; zonder toont het dashboard "geen OpenCV-data").
    if not args.zonder_opencv:
        draai('maak_opencv_laag.py', *drempel_opties)
    draai('voeg_samen.py', 'dashboard/meldingen.geojson', 'dashboard/meldingen_groen.geojson',
          '--uitvoer', 'dashboard/meldingen_alle.geojson', *info, *drempel_opties)
    draai('voeg_samen.py', 'dashboard/meldingen_alle.geojson', 'dashboard/meldingen_groen_verschil_2024_2026.geojson',
          '--vervang-typen', 'typen_verschil_algemeen.json', '--uitvoer', 'dashboard/meldingen_alle_v3.geojson',
          *info, *drempel_opties)

    # Eindoverzicht uit het bestand dat het dashboard laadt.
    m = json.loads((MAP / 'dashboard/meldingen_alle_v3.geojson').read_text(encoding='utf-8'))['metadata']
    print(f"\nKlaar: {m['score']['aantal_meldingen']} meldingen ({m['score']['aantal_signalen']} signalen) "
          f"in dashboard/meldingen_alle_v3.geojson, OpenCV {'uit' if args.zonder_opencv else 'aan'}.")
    for t, n in m['aantal_per_type'].items():
        print(f"  {m['meldingen_per_type'][t]:4d} ({n:3d})  {m['typen'][t]['label']}")


if __name__ == '__main__':
    main()
