# =============================================================================
# WAT DOET DIT BESTAND?
# Leest drempels.json, het ene bestand waarin alle drempels van het project
# staan, en verwerkt aanpassingen die je per keer meegeeft met
# --drempel NAAM=WAARDE. Alle scripts (maak_meldingen.py, groensignaal.py,
# voeg_samen.py en bouw_dashboard.py) gebruiken dit, zodat een drempel maar
# op één plek staat.
#
# drempels.json heeft vier delen:
# - "signaal": de ruime zeef. Bepaalt wat er in de meldingsbestanden komt en
#   daarmee de meldings-ID's. Aanpassen verandert de ID's.
# - "melding": de strenge zeef. Bepaalt welke signalen als melding meetellen.
#   Pas dit aan als je meer of minder meldingen wilt.
# - "score": gewichten per ernst en de minimale score per BGT-vlak.
# - "opencv": instellingen voor de OpenCV-groenherkenning.
#
# Voorbeelden van --drempel:
#   --drempel KLEIN_M2=3            (naam zonder punt: "melding" als hij daar
#                                    staat, anders "signaal")
#   --drempel signaal.KLEIN_M2=4    (expliciet de ruime zeef)
#   --drempel score.minimum=3
#   --drempel score.gewichten.laag=2
#   --drempel opencv.schaduwfilter=false
# =============================================================================
import json
import re
from pathlib import Path

DREMPELS_JSON = Path(__file__).resolve().parent / 'drempels.json'

# De drempels die in beide zeven voorkomen, met de richting waarin "strenger"
# ligt. Daarmee waarschuwen we als de meldingszeef ruimer is dan de
# signaalzeef: dan kunnen er geen extra meldingen bijkomen, want alleen
# signalen kunnen melding worden.
#   'lager'  = een lagere waarde is strenger (bijv. kleiner dan KLEIN_M2)
#   'hoger'  = een hogere waarde is strenger (bijv. minstens MIN_PIXELS)
STRENGER = {
    'KLEIN_M2': 'lager', 'OVERLAP_M2': 'hoger', 'LAAG_AANDEEL': 'lager', 'HOOG_AANDEEL': 'hoger',
    'MIN_PIXELS': 'hoger', 'MIN_DEKKING': 'hoger', 'VERANDERING_DREMPEL': 'hoger',
}


# Voegt de opties --drempels en --drempel toe aan een script. Zo werken ze in
# alle scripts op dezelfde manier.
def voeg_argumenten_toe(parser):
    parser.add_argument('--drempels', default=str(DREMPELS_JSON),
                        help='bestand met alle drempels (standaard drempels.json naast de scripts)')
    parser.add_argument('--drempel', action='append', default=[], metavar='NAAM=WAARDE',
                        help='overschrijf één drempel voor deze keer, bijv. --drempel KLEIN_M2=3 of '
                             '--drempel score.minimum=3; herhaalbaar')


# Leest drempels.json en past de --drempel-aanpassingen toe. Stopt met een
# duidelijke foutmelding bij een onbekende naam of een verkeerd soort waarde,
# zodat een typefout nooit stilletjes wordt genegeerd.
def laad(pad=DREMPELS_JSON, overschrijvingen=(), stil=False):
    pad = Path(pad)
    if not pad.exists():
        raise SystemExit(f'FOUT: {pad} niet gevonden. Alle drempels staan in drempels.json.')
    d = json.loads(pad.read_text(encoding='utf-8'))
    for deel in ('signaal', 'melding', 'score'):
        if deel not in d:
            raise SystemExit(f'FOUT: {pad}: deel "{deel}" ontbreekt')
    d['_overschreven'] = {}
    for tekst in overschrijvingen:
        _pas_toe(d, tekst)
    if not stil:
        for naam, (oud, nieuw) in d['_overschreven'].items():
            print(f'  drempel aangepast voor deze keer: {naam} = {nieuw} (in {pad.name}: {oud})')
        for naam, richting in STRENGER.items():
            if naam in d['melding'] and naam in d['signaal']:
                s, m = waarde(d, 'signaal', naam), waarde(d, 'melding', naam)
                if (m > s) if richting == 'lager' else (m < s):
                    print(f'  LET OP: melding.{naam} ({m}) is ruimer dan signaal.{naam} ({s}). '
                          'Alleen signalen kunnen melding worden; pas dan ook "signaal" aan.')
    return d


# Geeft de waarde van één drempel, bijvoorbeeld waarde(d, 'melding', 'KLEIN_M2').
def waarde(d, deel, naam):
    item = d[deel][naam]
    return item['waarde'] if isinstance(item, dict) and 'waarde' in item else item


# Alle waarden van één deel als gewone tabel {naam: waarde}, zonder onderbouwing.
def waarden(d, deel):
    return {k: waarde(d, deel, k) for k in d[deel] if not k.startswith('_')}


# Leest een getal zoals de gebruiker het typt: ook met een komma (0,10).
# true/false worden ja/nee-waarden. Anders blijft het tekst.
def _lees_waarde(ruw):
    if re.fullmatch(r'-?\d+,\d+', ruw.strip()):
        ruw = ruw.replace(',', '.')
    try:
        return json.loads(ruw)
    except json.JSONDecodeError:
        return ruw


# Verwerkt één --drempel NAAM=WAARDE. De naam is een pad met punten
# (score.gewichten.laag). Een "waarde"-laag in het bestand mag je overslaan.
def _pas_toe(d, tekst):
    if '=' not in tekst:
        raise SystemExit(f'FOUT: --drempel {tekst!r}: gebruik NAAM=WAARDE, bijv. KLEIN_M2=3')
    naam, ruw = (s.strip() for s in tekst.split('=', 1))
    nieuw = _lees_waarde(ruw)
    pad = naam.split('.')
    if len(pad) == 1:
        if naam in d['melding']:
            pad = ['melding', naam]
        elif naam in d['signaal']:
            pad = ['signaal', naam]
        else:
            raise SystemExit(f'FOUT: --drempel {naam}: onbekende drempel. Bekend: '
                             f'{sorted(set(d["melding"]) | set(d["signaal"]))}, of een pad zoals score.minimum')
    node = d
    for stap in pad[:-1]:
        if isinstance(node, dict) and stap not in node and isinstance(node.get('waarde'), dict):
            node = node['waarde']
        if not isinstance(node, dict) or stap not in node or stap.startswith('_'):
            raise SystemExit(f'FOUT: --drempel {naam}: "{stap}" bestaat niet in drempels.json')
        node = node[stap]
    laatste = pad[-1]
    if isinstance(node, dict) and laatste not in node and isinstance(node.get('waarde'), dict):
        node = node['waarde']
    if not isinstance(node, dict) or laatste not in node or laatste.startswith('_'):
        raise SystemExit(f'FOUT: --drempel {naam}: "{laatste}" bestaat niet in drempels.json')
    doel = node[laatste]
    houder, sleutel = (doel, 'waarde') if isinstance(doel, dict) and 'waarde' in doel else (node, laatste)
    oud = houder[sleutel]
    # Zelfde soort waarde als in het bestand: ja/nee blijft ja/nee, een getal blijft een getal.
    if isinstance(oud, bool) != isinstance(nieuw, bool) or \
       (isinstance(oud, (int, float)) and not isinstance(nieuw, (int, float))) or isinstance(oud, dict):
        raise SystemExit(f'FOUT: --drempel {naam}={ruw}: verwacht hetzelfde soort waarde als {oud!r}')
    houder[sleutel] = nieuw
    d['_overschreven']['.'.join(pad)] = (oud, nieuw)
