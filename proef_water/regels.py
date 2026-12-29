# De vastgelegde regels uit grenzen_water.json, als functies. Gebruikt door de proef
# (meet_water.py) en de betalaag (meet_gemeente.py), zodat beide precies hetzelfde doen.
import json
from pathlib import Path

G = json.loads((Path(__file__).resolve().parent / 'grenzen_water.json').read_text(encoding='utf-8'))
NIET = 'niet te beoordelen: '
NEE = ('begroeid', 'verhard of kaal')


def breedte(s):  # breedte van de rechthoek met dezelfde omtrek en oppervlakte
    d = s.length ** 2 - 16 * s.area
    return (s.length - d ** .5) / 4 if d > 0 else s.area ** .5


def klasse(b):
    return '<1 m' if b < 1 else '1-2 m' if b < 2 else '2-5 m' if b < 5 else '>=5 m'


def oordeel_jaar(jaar, n_binnen, n_vrij, nir, ndvi, nir_ring):
    g = G['per_jaar'][str(jaar)]
    if n_binnen < G['min_pixels']:
        return NIET + 'te smal'
    if n_vrij < G['min_pixels'] or n_vrij < G['min_deel_vrij'] * n_binnen:
        return NIET + 'bomen, gebouw of brug'
    if nir <= g['nir_water_max']:
        if nir_ring is not None and nir_ring <= g['nir_water_max']:
            return NIET + 'schaduw'
        return NIET + 'donker groen' if ndvi > g['ndvi_water_max'] else 'water'
    return 'begroeid' if ndvi >= g['ndvi_begroeid_min'] else 'verhard of kaal'


# Eén uitkomst per vlak voor de betalaag, vastgelegd op 29-12-2026 voor de meting van de gemeente.
# Alleen de twee nieuwste jaren tellen (zoals in regel 5). Zijn die het niet eens, of is er maar
# één jaar "geen water" en het andere niet te meten, dan doen we geen uitspraak.
def uitkomst(o):  # o: {jaar: oordeel}
    a, b = o[2025], o[2026]
    tekst = f'2025: {a.removeprefix(NIET)}, 2026: {b.removeprefix(NIET)}'.replace('begroeid', 'begroeid (kan kroos zijn)')
    if a in NEE and b in NEE:
        eerder = [str(j) for j in (2022, 2023, 2024) if o[j] == 'water']
        return 'lijkt geen water', tekst + ('. Eerder wel water: ' + ', '.join(eerder) if eerder else '. Ook in 2022-2024 niet als water herkend') + '.'
    if 'water' in (a, b) and a not in NEE and b not in NEE:
        return 'water', tekst + '.'
    if a not in NEE and b not in NEE:
        redenen = sorted({x.removeprefix(NIET) for x in (a, b)})
        return 'niet te beoordelen', 'Niet te meten door: ' + '; '.join(redenen) + '.'
    return 'niet te beoordelen', ('De jaren spreken elkaar tegen. ' if 'water' in (a, b) else 'Maar één jaar te meten. ') + tekst + '.'
