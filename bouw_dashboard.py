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
#   python bouw_dashboard.py --cir-bron HR       (proef HR-infrarood, naar uitvoer_hr/)
#
# Proef HR-infrarood (--cir-bron HR, december 2026): de hele keten schrijft dan
# naar een aparte map (standaard uitvoer_hr/, met de CSV's in uitvoer_hr/data/).
# dashboard/ en data/groensignaal_*.csv blijven onaangeroerd. Jaren zonder
# HR-infrarood bij PDOK (2022-2024) worden overgeslagen, en daarmee ook de
# jaarparen, de OpenCV-kaartlaag (2024-2026) en meldingen_alle_v3.geojson.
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
# Met een eigen uitvoermap (proef) alleen de bestanden in die map.
def zet_opzij(uitvoermap=None):
    stempel = datetime.now().strftime('%Y%m%d-%H%M%S')
    doel = MAP / 'oud' / stempel
    verplaatst = 0
    patronen = UITVOER if uitvoermap is None else [
        f'{uitvoermap}/meldingen*.geojson', f'{uitvoermap}/bgt_vlakken.geojson',
        f'{uitvoermap}/opencv_vlakken.json', f'{uitvoermap}/data/groensignaal_*.csv']
    for patroon in patronen:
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
    parser.add_argument('--cir-bron', choices=('25cm', 'HR'), default='25cm',
                        help='25cm (standaard, huidige werking) of HR (proef: 0,08 m, alleen 2025 en 2026)')
    parser.add_argument('--uitvoermap', default=None,
                        help='aparte map voor alle uitvoer (standaard: dashboard/ en data/; '
                             'bij --cir-bron HR: uitvoer_hr)')
    dr.voeg_argumenten_toe(parser)
    args = parser.parse_args()
    hr = args.cir_bron == 'HR'
    u = args.uitvoermap or ('uitvoer_hr' if hr else None)
    if u is not None and Path(u).resolve() in (MAP / 'dashboard', MAP / 'data', MAP):
        parser.error(f'--uitvoermap {u}: kies een aparte map, niet dashboard/, data/ of de projectmap')
    # Paden: zonder uitvoermap precies zoals voorheen.
    dash = 'dashboard' if u is None else u
    csv_optie = [] if u is None else ['--csv', f'{u}/data']
    bron_optie = ['--cir-bron', 'HR'] if hr else []

    # Eerst de drempels controleren, zodat een typefout niets verplaatst.
    d = dr.laad(args.drempels, args.drempel)
    drempel_opties = ['--drempels', args.drempels] + [x for w in args.drempel for x in ('--drempel', w)]
    opencv = [] if args.zonder_opencv else ['--opencv']
    info = ['--info-telt-mee'] if args.info_telt_mee else []

    # AHN (proef, ronde 5) vóór het opzijzetten: download_ahn.py bepaalt het
    # gebied uit dashboard/meldingen_groen.geojson en hergebruikt bestaande bestanden.
    draai('download_ahn.py', *(['--ahn-versie', args.ahn_versie] if args.ahn_versie else []))
    zet_opzij(u)
    draai('maak_meldingen.py', WERKSET, '--uitvoer', f'{dash}/meldingen.geojson', *drempel_opties)
    draai('groensignaal.py', WERKSET, '--uitvoer', f'{dash}/meldingen_groen.geojson', *opencv, *drempel_opties,
          *csv_optie, *bron_optie)
    paren = JAARPAREN
    if hr:
        from groensignaal import HR_CIR_LAGEN
        paren = [(o, n) for o, n in JAARPAREN if o in HR_CIR_LAGEN and n in HR_CIR_LAGEN]
        for o, n in JAARPAREN:
            if (o, n) not in paren:
                print(f'\n--- {o}-{n} overgeslagen: PDOK heeft geen HR-infrarood voor '
                      f'{[j for j in (o, n) if j not in HR_CIR_LAGEN]}.')
    for oud, nieuw in paren:
        naam = 'meldingen_groen_verschil.geojson' if (oud, nieuw) == (2025, 2026) else \
            f'meldingen_groen_verschil_{oud}_{nieuw}.geojson'
        uit_optie = [] if u is None else ['--uitvoer', f'{u}/{naam}']
        draai('groensignaal.py', WERKSET, '--vergelijk', oud, nieuw, *opencv, *drempel_opties,
              *uit_optie, *csv_optie, *bron_optie)
    # OpenCV-waarden per vlak klaarzetten voor de kaartlaag in het dashboard
    # (alleen met OpenCV; zonder toont het dashboard "geen OpenCV-data").
    kaart_jaren = tuple(d.get('opencv', {}).get('kaart_jaren', [2024, 2026]))
    if not args.zonder_opencv:
        if kaart_jaren not in paren:
            print(f'\n--- OpenCV-kaartlaag overgeslagen: jaarpaar {kaart_jaren[0]}-{kaart_jaren[1]} is niet gedraaid.')
        else:
            draai('maak_opencv_laag.py', *drempel_opties,
                  *([] if u is None else ['--data', f'{u}/data', '--uitvoer', f'{u}/opencv_vlakken.json']))
    draai('voeg_samen.py', f'{dash}/meldingen.geojson', f'{dash}/meldingen_groen.geojson',
          '--uitvoer', f'{dash}/meldingen_alle.geojson', *info, *drempel_opties)
    eind = f'{dash}/meldingen_alle_v3.geojson'
    if (2024, 2026) in paren:
        draai('voeg_samen.py', f'{dash}/meldingen_alle.geojson', f'{dash}/meldingen_groen_verschil_2024_2026.geojson',
              '--vervang-typen', 'typen_verschil_algemeen.json', '--uitvoer', eind,
              *info, *drempel_opties)
    else:
        eind = f'{dash}/meldingen_alle.geojson'
        print(f'\n--- meldingen_alle_v3.geojson overgeslagen: 2024-2026 is niet gedraaid. Eindbestand: {eind}')

    # Eindoverzicht uit het bestand dat het dashboard laadt.
    m = json.loads((MAP / eind).read_text(encoding='utf-8'))['metadata']
    print(f"\nKlaar: {m['score']['aantal_meldingen']} meldingen ({m['score']['aantal_signalen']} signalen) "
          f"in {eind}, OpenCV {'uit' if args.zonder_opencv else 'aan'}, CIR-bron {args.cir_bron}.")
    for t, n in m['aantal_per_type'].items():
        print(f"  {m['meldingen_per_type'][t]:4d} ({n:3d})  {m['typen'][t]['label']}")


if __name__ == '__main__':
    main()
