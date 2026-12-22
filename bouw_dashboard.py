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
#   python bouw_dashboard.py --ahn-bron dataportaal --ahn-lijsten <map met ahn6_dsm.txt en ahn6_dtm.txt>
#     (AHN6-proef: AHN6-kaartbladen van het Dataportaal AHN in data/ahn6/; LET OP: bouwt
#      net als altijd dashboard/ opnieuw op. Voor de proef zelf is alleen groensignaal.py
#      met --ahn-map data/ahn6 naar uitvoer_ahn6/ gedraaid, zie docs/proef_ahn6.md.)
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
# AHN6-proef: waar download_ahn.py --ahn-bron dataportaal de AHN neerzet.
AHN_DATAPORTAAL_MAP = 'data/ahn6'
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


# Ronde 12: zet de vorige uitvoer terug als de keten halverwege stopt. Anders blijft
# het dashboard leeg of half gebouwd achter. De nieuwe, onvolledige bestanden gaan weg.
def zet_terug(bron):
    for patroon in UITVOER:
        for pad in MAP.glob(patroon):
            pad.unlink()
    terug = [p for p in sorted(bron.rglob('*')) if p.is_file()]
    for pad in terug:
        shutil.copy2(pad, MAP / pad.relative_to(bron))
    print(f'\nDe keten is gestopt; {len(terug)} bestanden van de vorige uitvoer zijn teruggezet. '
          'Het dashboard is dus niet veranderd.', flush=True)


# Draait één script van de keten. Stopt alles als het script een fout geeft,
# zodat je nooit een half gebouwd dashboard krijgt zonder het te merken.
def draai(*argumenten):
    opdracht = [sys.executable, *map(str, argumenten)]
    print('\n>>> ' + ' '.join(opdracht[1:]), flush=True)
    resultaat = subprocess.run(opdracht, cwd=MAP)
    if resultaat.returncode != 0:
        raise SystemExit(f'FOUT: {argumenten[0]} stopte met code {resultaat.returncode}.')


def main():
    parser = argparse.ArgumentParser(description='Bouw alle dashboardbestanden opnieuw op.')
    parser.add_argument('--zonder-opencv', action='store_true',
                        help='zonder OpenCV-groenherkenning (de meldingen blijven hetzelfde)')
    parser.add_argument('--info-telt-mee', action='store_true',
                        help='laat ook signalen met ernst info als melding tellen')
    parser.add_argument('--ahn-versie', default=None,
                        help='AHN-versie voor de AHN-informatie, bijv. AHN6 (standaard die van download_ahn.py)')
    parser.add_argument('--ahn-bron', choices=('pdok', 'dataportaal'), default='pdok',
                        help='pdok (standaard) of dataportaal (AHN6-proef, kaartbladen uit de lijsten)')
    parser.add_argument('--ahn-lijsten', default=None,
                        help='met --ahn-bron dataportaal: map met ahn6_dsm.txt en ahn6_dtm.txt (standaard de projectmap)')
    dr.voeg_argumenten_toe(parser)
    args = parser.parse_args()
    if args.ahn_lijsten and args.ahn_bron != 'dataportaal':
        parser.error('--ahn-lijsten hoort bij --ahn-bron dataportaal')

    # Eerst de drempels controleren, zodat een typefout niets verplaatst.
    dr.laad(args.drempels, args.drempel)
    drempel_opties = ['--drempels', args.drempels] + [x for w in args.drempel for x in ('--drempel', w)]
    opencv = [] if args.zonder_opencv else ['--opencv']
    info = ['--info-telt-mee'] if args.info_telt_mee else []

    # AHN (proef, ronde 5) vóór het opzijzetten: download_ahn.py bepaalt het
    # gebied uit dashboard/meldingen_groen.geojson en hergebruikt bestaande bestanden.
    ahn_opties, ahn_map = [], []
    if args.ahn_bron == 'dataportaal':
        ahn_opties = ['--ahn-bron', 'dataportaal', '--uitmap', AHN_DATAPORTAAL_MAP]             + (['--ahn-lijsten', args.ahn_lijsten] if args.ahn_lijsten else [])
        ahn_map = ['--ahn-map', AHN_DATAPORTAAL_MAP]
    draai('download_ahn.py', *(['--ahn-versie', args.ahn_versie] if args.ahn_versie else []), *ahn_opties)
    vorige = zet_opzij()
    try:
        draai('maak_meldingen.py', WERKSET, '--uitvoer', 'dashboard/meldingen.geojson', *drempel_opties)
        draai('groensignaal.py', WERKSET, '--uitvoer', 'dashboard/meldingen_groen.geojson', *opencv, *ahn_map, *drempel_opties)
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
    except BaseException:   # ook bij Ctrl+C
        zet_terug(vorige)
        raise

    # Eindoverzicht uit het bestand dat het dashboard laadt.
    m = json.loads((MAP / 'dashboard/meldingen_alle_v3.geojson').read_text(encoding='utf-8'))['metadata']
    print(f"\nKlaar: {m['score']['aantal_meldingen']} meldingen ({m['score']['aantal_signalen']} signalen) "
          f"in dashboard/meldingen_alle_v3.geojson, OpenCV {'uit' if args.zonder_opencv else 'aan'}.")
    for t, n in m['aantal_per_type'].items():
        print(f"  {m['meldingen_per_type'][t]:4d} ({n:3d})  {m['typen'][t]['label']}")


if __name__ == '__main__':
    main()
