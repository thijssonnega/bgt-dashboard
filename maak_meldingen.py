# =============================================================================
# WAT DOET DIT SCRIPT?
# Dit script controleert een stukje van de BGT op mogelijke fouten.
# De BGT (Basisregistratie Grootschalige Topografie) is de officiële digitale kaart
# van Nederland. Hier gaat het alleen om "begroeid terreindeel": vlakken met gras,
# struiken, bos en ander groen.
# Het script zoekt bijvoorbeeld naar vlakken die elkaar overlappen, lege velden,
# heel kleine vlakken en vlakken met een vorm die niet klopt.
# Elke gevonden kwestie heet een "melding". Een melding is een aanwijzing om te
# bekijken, geen bewezen fout.
#
# WAT GAAT ERIN?
# - Eén GeoJSON-bestand met de BGT-vlakken, bijvoorbeeld
#   data/BGT_testgebied_actueel.geojson.
#   (GeoJSON is een tekstbestand waarin vormen op de kaart staan, met per vorm
#   een lijstje eigenschappen, zoals de soort groen.)
#
# WAT KOMT ERUIT?
# - dashboard/meldingen.geojson: alle meldingen, met de plek op de kaart en uitleg.
# - dashboard/bgt_vlakken.geojson: alle BGT-vlakken met per vlak de soort groen,
#   zodat het dashboard ze in kleur op de kaart kan tekenen.
# - Een kort overzicht in het venster: hoeveel meldingen van elk soort.
#
# Andere scripts (groensignaal.py) lenen een paar hulpfuncties uit dit bestand.
# =============================================================================
"""Maak meldingen.geojson uit een lokale BGT-werkset (begroeidterreindeel).

Elke melding is een signaal, geen vastgestelde fout. De controles en drempels
zijn dezelfde als in controleer_bgt.py en controleer_ruimtelijk.py uit het
Data Quality Rapport. Vereist: Python 3.10+, shapely 2 en pyproj 3.

Gebruik:
    python maak_meldingen.py data/BGT_testgebied_actueel.geojson \
        --uitvoer dashboard/meldingen.geojson
"""
# Hieronder halen we gereedschap binnen dat Python al heeft of dat apart is
# geïnstalleerd. Belangrijkste:
# - shapely: rekenen met vormen (vlakken, lijnen), zoals oppervlakte en overlap.
# - pyproj: omrekenen tussen coördinatenstelsels. Een coördinatenstelsel is de
#   manier waarop een plek als getallen wordt geschreven: in graden (lengte- en
#   breedtegraad) of in meters.
# - numpy: snel rekenen met lange rijen getallen tegelijk.
import argparse
import collections
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import shapely
from pyproj import Transformer
from shapely.geometry import Polygon, box, mapping, shape
from shapely.ops import unary_union
from shapely.strtree import STRtree
from shapely.validation import explain_validity, make_valid

import drempels as dr

# Gebied van de API-aanvraag (EPSG:3857), zoals in het rapport.
# Dit is de rechthoek van het testgebied: links, onder, rechts, boven.
# EPSG:3857 is het coördinatenstelsel van webkaarten (zoals Google Maps), in meters.
# We hebben het nodig om te zien welke vlakken de rand van het gebied raken.
BBOX_3857 = (560822.7, 6805306.6, 562441.9, 6806302.7)

# De drempels (KLEIN_M2 en OVERLAP_M2) staan in drempels.json, met onderbouwing.
# Een drempel is een grens: boven of onder die waarde geven we een signaal.
# Er zijn twee zeven: "signaal" (ruim) bepaalt wat er in het bestand komt,
# "melding" (streng) bepaalt welke signalen als melding meetellen.

# Waardelijsten uit BGT-catalogus 1.2 (par. 9.8 en 9.1), zoals in controleer_bgt.py.
# Dit zijn de enige toegestane woorden voor het veld "fysiek_voorkomen" (de soort
# begroeiing). Staat er iets anders, dan is dat een melding "waarde_buiten_domein".
FYSIEK = {'loofbos', 'gemengd bos', 'naaldbos', 'heide', 'struiken',
          'houtwal', 'duin', 'grasland overig', 'moeras', 'rietland',
          'kwelder', 'fruitteelt', 'boomteelt', 'bouwland',
          'grasland agrarisch', 'groenvoorziening'}
# Alleen vlakken met status "bestaand" horen in deze werkset.
STATUS = {'bestaand'}
# De vier velden die altijd ingevuld moeten zijn.
BASIS = ['lokaal_id', 'fysiek_voorkomen', 'bronhouder', 'status']

# type -> (label, ernst, uitleg). De volgorde bepaalt ook de volgorde in het dashboard.
# Per soort melding: een korte naam voor op het scherm, hoe ernstig het is
# (hoog, laag of info) en een uitleg in gewone woorden.
# Het is een functie, omdat de uitleg de signaaldrempels uit drempels.json noemt.
def maak_typen(KLEIN_M2, OVERLAP_M2):
  return {
    'ongeldige_geometrie': ('Ongeldige geometrie', 'hoog',
                            'Het vlak is ongeldig volgens GEOS.'),
    'overlap': ('Overlap tussen vlakken', 'hoog',
                f'Twee vlakken overlappen elkaar met meer dan {OVERLAP_M2} m2.'),
    'dubbele_geometrie': ('Dubbele geometrie', 'hoog',
                          'Twee objecten hebben exact dezelfde vorm.'),
    'dubbel_lokaal_id': ('Dubbel lokaal_id', 'hoog',
                         'Dit lokaal_id komt in meer dan een record voor.'),
    'leeg_basisveld': ('Leeg basisveld', 'hoog',
                       'Een van de vier basisvelden is leeg.'),
    'waarde_buiten_domein': ('Waarde buiten domein', 'hoog',
                             'fysiek_voorkomen of status staat niet in de catalogus.'),
    'plus_onbekend': ('Plus-kenmerk onbekend', 'laag',
                      'Groenvoorziening zonder aanvullend vegetatiekenmerk. '
                      'Het veld is optioneel; dit is geen normoverschrijding.'),
    'klein_vlak': ('Klein vlak', 'laag',
                   f'Kleiner dan {KLEIN_M2:g} m2: gevoeliger voor schaduw, randpixels '
                   'en kleine positieverschillen op beeldmateriaal. Geen BGT-afkeurgrens.'),
    'randobject': ('Randobject', 'info',
                   'Het vlak raakt of kruist de rand van het gekozen gebied. '
                   'Het vlak is niet afgeknipt.'),
    'open_ruimte': ('Ingesloten open ruimte', 'info',
                    'Open ruimte binnen de unie van begroeide terreindelen. '
                    'Geen bewezen BGT-gat: andere vlaktypen ontbreken in de werkset.'),
  }


# Tekst bij signalen zonder eigen meldingsdrempel (zoals de hoog-controles):
# die halen de strenge zeef altijd en tellen dan mee via de score.
ZONDER_DREMPEL = 'Geen meldingsdrempel voor dit type: telt mee voor de score van het vlak.'


# Kijkt of een veld leeg is. Een veld telt als leeg als er niets in staat, of
# alleen spaties. Nodig omdat lege velden in de data op beide manieren voorkomen.
def leeg(waarde):
    return waarde is None or (isinstance(waarde, str) and not waarde.strip())


# Rondt alle coördinaten van een vorm af op 7 cijfers achter de komma.
# In graden is 7 decimalen ongeveer 1 cm: nauwkeurig genoeg, en het bestand
# wordt kleiner en elke keer precies hetzelfde.
def afronden(geom, decimalen=7):
    return shapely.transform(geom, lambda c: np.round(c, decimalen))


# De hoofdcontrole. Leest alle BGT-vlakken, voert alle controles uit en geeft
# een lijst meldingen terug in het vaste formaat dat het dashboard verwacht.
# d = de ingelezen drempels.json (zie drempels.py). De signaaldrempels bepalen
# welke signalen er komen; de meldingsdrempels bepalen per signaal of het de
# strenge zeef haalt (veld haalt_meldingsdrempels).
# gebied (meetronde gemeente): optioneel een GeoJSON met de gemeentegrens. Dan
# is de rand voor "randobject" die grens in plaats van de rechthoek van het
# testgebied. Zonder gebied verandert er niets.
def lees_gebied_3857(gebied):
    g = shapely.union_all([shape(f['geometry']) for f in json.loads(Path(gebied).read_bytes())['features']])
    tr = Transformer.from_crs(4326, 3857, always_xy=True)
    return shapely.transform(g, lambda c: np.column_stack(tr.transform(c[:, 0], c[:, 1])))


def maak_meldingen(pad, d=None, gebied=None):
    d = d or dr.laad(stil=True)
    KLEIN_M2, OVERLAP_M2 = dr.waarde(d, 'signaal', 'KLEIN_M2'), dr.waarde(d, 'signaal', 'OVERLAP_M2')
    KLEIN_MELDING, OVERLAP_MELDING = dr.waarde(d, 'melding', 'KLEIN_M2'), dr.waarde(d, 'melding', 'OVERLAP_M2')
    TYPEN = maak_typen(KLEIN_M2, OVERLAP_M2)
    pad = Path(pad)
    # We bewaren het bestand ook als ruwe bytes, zodat we straks een
    # "vingerafdruk" (sha256) kunnen maken. Zo is later te controleren welke
    # versie van de data is gebruikt.
    raw = pad.read_bytes()
    features = json.loads(raw)['features']
    # props = de eigenschappen per vlak (soort groen, id, ...),
    # geoms = de vormen zelf. Ze staan in dezelfde volgorde.
    props = [f['properties'] for f in features]
    geoms_4326 = [shape(f['geometry']) for f in features]

    # De data staat in graden (EPSG:4326). Om in vierkante meters te rekenen
    # zetten we de vormen om naar RD New (EPSG:28992), het Nederlandse stelsel
    # in meters. EPSG:3857 is nodig voor de rand van het testgebied.
    naar_rd = Transformer.from_crs(4326, 28992, always_xy=True)
    naar_3857 = Transformer.from_crs(4326, 3857, always_xy=True)
    naar_4326 = Transformer.from_crs(28992, 4326, always_xy=True)

    # Hulpje: zet alle punten van een vorm om naar een ander coördinatenstelsel.
    def projecteer(geom, tr):
        return shapely.transform(geom, lambda c: np.column_stack(tr.transform(c[:, 0], c[:, 1])))

    geoms_rd = [projecteer(g, naar_rd) for g in geoms_4326]
    geoms_3857 = [projecteer(g, naar_3857) for g in geoms_4326]
    # De buitenrand van het testgebied, als lijn.
    bbox_grens = box(*BBOX_3857).boundary
    gebied_3857 = None
    if gebied:
        # Meetronde gemeente: de gemeentegrens is de rand.
        gebied_3857 = lees_gebied_3857(gebied)
        bbox_grens = gebied_3857.boundary

    meldingen = []

    # Hulpje: voegt één melding toe aan de lijst. Zo staat elke melding meteen
    # in dezelfde vorm, wat er ook gevonden is.
    # zeef/reden: haalt het signaal de strenge meldingsdrempels, en waarom (niet).
    def voeg_toe(typ, geom_4326, p, toelichting, lokaal_id=None, oppervlakte=None,
                 zeef=True, reden=ZONDER_DREMPEL):
        meldingen.append({
            'type': typ,
            'geometry': geom_4326,
            'lokaal_id': lokaal_id if lokaal_id is not None else (p or {}).get('lokaal_id'),
            'toelichting': toelichting,
            'p': p or {},
            'oppervlakte': oppervlakte,
            'zeef': zeef,
            'reden': reden,
        })

    # Per object
    # Eerst tellen we hoe vaak elk lokaal_id (het unieke nummer van een vlak)
    # voorkomt. Komt een nummer vaker dan één keer voor, dan klopt er iets niet.
    id_telling = collections.Counter(p['lokaal_id'] for p in props if not leeg(p.get('lokaal_id')))
    # Daarna lopen we elk vlak één voor één langs en doen we alle controles die
    # alleen over dat ene vlak gaan.
    for i, p in enumerate(props):
        g4326, grd = geoms_4326[i], geoms_rd[i]
        opp = grd.area
        # Klopt de vorm? Bijvoorbeeld: een rand die zichzelf kruist is ongeldig.
        if not g4326.is_valid:
            voeg_toe('ongeldige_geometrie', g4326, p, explain_validity(g4326), oppervlakte=opp)
        # Zijn alle vier de verplichte velden ingevuld?
        lege = [k for k in BASIS if leeg(p.get(k))]
        if lege:
            voeg_toe('leeg_basisveld', g4326, p, 'Leeg: ' + ', '.join(lege), oppervlakte=opp)
        # Staat er in "fysiek_voorkomen" of "status" een woord dat niet in de
        # officiële lijst staat?
        if (not leeg(p.get('fysiek_voorkomen')) and p['fysiek_voorkomen'] not in FYSIEK) or \
           (not leeg(p.get('status')) and p['status'] not in STATUS):
            voeg_toe('waarde_buiten_domein', g4326, p,
                     f"fysiek_voorkomen={p.get('fysiek_voorkomen')!r}, status={p.get('status')!r}",
                     oppervlakte=opp)
        if not leeg(p.get('lokaal_id')) and id_telling[p['lokaal_id']] > 1:
            voeg_toe('dubbel_lokaal_id', g4326, p,
                     f"Komt {id_telling[p['lokaal_id']]} keer voor.", oppervlakte=opp)
        # Bij "groenvoorziening" mag je extra aangeven wat voor groen het is
        # (bijv. heesters). Is dat niet gedaan, dan melden we het licht ("laag"),
        # omdat dat veld niet verplicht is.
        if p.get('fysiek_voorkomen') == 'groenvoorziening' and leeg(p.get('plus_fysiek_voorkomen')):
            reden = p.get('plus_fysiek_voorkomen_leeg') or 'onbekend'
            voeg_toe('plus_onbekend', g4326, p,
                     f'plus_fysiek_voorkomen is leeg (reden in bron: {reden}).', oppervlakte=opp)
        if opp < KLEIN_M2:
            # Strenge zeef: alleen nog kleiner dan de meldingsdrempel (bijv. 2 m2).
            zeef = opp < KLEIN_MELDING
            voeg_toe('klein_vlak', g4326, p, f'Oppervlakte {opp:.2f} m2.', oppervlakte=opp, zeef=zeef,
                     reden=f"Oppervlakte {opp:.2f} m2 is {'' if zeef else 'niet '}kleiner dan de "
                           f'meldingsdrempel KLEIN_M2 = {KLEIN_MELDING:g} m2.')
        # Raakt het vlak de rand van het testgebied? Dan zien we misschien maar
        # een deel ervan. Dat is goed om te weten bij andere meldingen.
        if geoms_3857[i].intersects(bbox_grens):
            voeg_toe('randobject', g4326, p,
                     'Raakt of kruist de rand van het gekozen gebied.', oppervlakte=opp)

    # Per paar: gelijke vormen en overlap. Ongeldige vlakken worden alleen voor deze
    # berekening hersteld (make_valid); de oorspronkelijke data blijft ongewijzigd en
    # het ongeldige vlak is hierboven al gemeld.
    reken = [g if g.is_valid else make_valid(g) for g in geoms_rd]
    # Elk vlak met elk ander vlak vergelijken duurt erg lang. Een STRtree is een
    # soort index (zoals in een boek): je vraagt snel op welke vlakken in de buurt
    # liggen, en alleen die vergelijken we.
    boom = STRtree(reken)
    for i, g in enumerate(reken):
        for j0 in boom.query(g):
            j = int(j0)
            # Elk paar maar één keer bekijken (A met B, niet ook B met A),
            # en een vlak niet met zichzelf vergelijken.
            if j <= i:
                continue
            if g.equals(reken[j]):
                voeg_toe('dubbele_geometrie', geoms_4326[i], props[i],
                         f"Zelfde vorm als {props[j].get('lokaal_id')}.", oppervlakte=g.area)
            # Het stuk waar de twee vlakken over elkaar heen liggen.
            doorsnede = g.intersection(reken[j])
            if doorsnede.area > OVERLAP_M2:
                zeef = doorsnede.area > OVERLAP_MELDING
                voeg_toe('overlap', afronden(projecteer(doorsnede, naar_4326)), props[i],
                         f"Overlapt {props[j].get('lokaal_id')} over {doorsnede.area:.2f} m2.",
                         oppervlakte=doorsnede.area, zeef=zeef,
                         reden=f"Overlap {doorsnede.area:.2f} m2 is {'' if zeef else 'niet '}groter dan de "
                               f'meldingsdrempel OVERLAP_M2 = {OVERLAP_MELDING:g} m2.')

    # Ingesloten open ruimten in de unie van alle vlakken
    # We plakken alle groenvlakken samen tot één grote vorm (de "unie").
    # Gaten die helemaal door groen zijn omringd, melden we als "open ruimte".
    # Dat is alleen informatie: daar kan best een pad of gebouw liggen, want die
    # zitten niet in deze werkset.
    unie = unary_union(reken)
    if unie.geom_type == 'Polygon':
        delen = [unie]
    else:
        delen = [d for d in getattr(unie, 'geoms', []) if d.geom_type == 'Polygon']
    for deel in delen:
        # "interiors" zijn de binnenranden van een vlak: de gaten.
        for ring in deel.interiors:
            gat = Polygon(ring)
            voeg_toe('open_ruimte', afronden(projecteer(gat, naar_4326)), None,
                     f'Ingesloten open ruimte van {gat.area:.2f} m2.',
                     lokaal_id=None, oppervlakte=gat.area)

    # Vaste volgorde: type, daarna lokaal_id, zodat ID's reproduceerbaar zijn
    # (Als je het script opnieuw draait, krijgt dezelfde melding hetzelfde nummer.)
    volgorde = {t: n for n, t in enumerate(TYPEN)}
    meldingen.sort(key=lambda m: (volgorde[m['type']], str(m['lokaal_id']), m['toelichting']))

    # Nu zetten we elke melding om naar het vaste formaat voor het dashboard,
    # met een nummer M-0001, M-0002, enzovoort.
    uit = []
    for n, m in enumerate(meldingen, 1):
        p = m['p']
        # Uit de registratiedatum halen we alleen het jaar. Lukt dat niet
        # (lege of rare datum), dan laten we het jaar leeg.
        jaar = None
        if not leeg(p.get('tijdstip_registratie')):
            try:
                jaar = datetime.fromisoformat(p['tijdstip_registratie'].replace('Z', '+00:00')).year
            except ValueError:
                pass
        uit.append({
            'type': 'Feature',
            'geometry': mapping(afronden(m['geometry'])),
            'properties': {
                'id': f'M-{n:04d}',
                'type': m['type'],
                'ernst': TYPEN[m['type']][1],
                'toelichting': m['toelichting'],
                'lokaal_id': m['lokaal_id'],
                'bronhouder': p.get('bronhouder'),
                'fysiek_voorkomen': p.get('fysiek_voorkomen'),
                'plus_fysiek_voorkomen': p.get('plus_fysiek_voorkomen'),
                'registratiejaar': jaar,
                'oppervlakte_m2': None if m['oppervlakte'] is None else round(m['oppervlakte'], 2),
                # Nieuw (ronde 1): haalt dit signaal de strenge meldingsdrempels?
                # Of het echt als melding telt, bepaalt voeg_samen.py met de score per vlak.
                'haalt_meldingsdrempels': m['zeef'],
                'reden_drempels': m['reden'],
                # Ronde 3: OpenCV beoordeelt alleen groensignalen; deze soorten niet.
                'opencv_oordeel': 'n.v.t.',
                # Ronde 5 (proef): AHN beoordeelt alleen "mogelijk verhard".
                'ahn_oordeel': 'n.v.t.',
            },
        })

    # Naast de meldingen zelf schrijven we "metadata": gegevens over de
    # berekening. Welk bronbestand, wanneer, met welke drempels en welke
    # softwareversies. Zo kan iemand later nagaan hoe de uitkomst tot stand kwam.
    telling = collections.Counter(f['properties']['type'] for f in uit)
    return {
        'type': 'FeatureCollection',
        'metadata': {
            'bronbestand': pad.name,
            'sha256_bronbestand': hashlib.sha256(raw).hexdigest(),
            'aantal_objecten': len(features),
            'gegenereerd_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
            'drempels': {'klein_vlak_m2': KLEIN_M2, 'overlap_m2': OVERLAP_M2},
            'drempels_melding': {'klein_vlak_m2': KLEIN_MELDING, 'overlap_m2': OVERLAP_MELDING},
            'bbox_epsg3857': list(gebied_3857.bounds) if gebied else list(BBOX_3857),
            **({'gebied': Path(gebied).name} if gebied else {}),
            'software': {'shapely': shapely.__version__, 'GEOS': shapely.geos_version_string},
            'let_op': 'Een melding is een signaal en geen vastgestelde fout. '
                      'Drempels zijn verkennende onderzoeksdrempels, geen BGT-normen.',
            'typen': {t: {'label': v[0], 'ernst': v[1], 'uitleg': v[2]} for t, v in TYPEN.items()},
            'aantal_per_type': {t: telling.get(t, 0) for t in TYPEN},
        },
        'features': uit,
    }


# Bepaalt per vlak één "soort groen" (klasse), bijvoorbeeld "heesters" of
# "gras- en kruidachtigen". Nodig om de vlakken op de kaart een kleur te geven
# en om in groensignaal.py vlakken van dezelfde soort met elkaar te vergelijken.
def klasse_van(p):
    """Soort groen voor de kaart: het plus-kenmerk, of (zonder) 'plus onbekend' bij
    groenvoorziening, of bij de graslandklassen het fysiek_voorkomen zelf."""
    if not leeg(p.get('plus_fysiek_voorkomen')):
        return p['plus_fysiek_voorkomen']
    if p.get('fysiek_voorkomen') == 'groenvoorziening':
        return 'plus onbekend'
    return p.get('fysiek_voorkomen') or 'onbekend'


# Vaste volgorde in de legenda; soorten die hier niet in staan komen daarna.
KLASSE_VOLGORDE = ['bosplantsoen', 'heesters', 'gras- en kruidachtigen', 'planten',
                   'bodembedekkers', 'struikrozen', 'plus onbekend',
                   'grasland agrarisch', 'grasland overig']


# Maakt een kaartlaag met álle BGT-vlakken (niet alleen die met een melding),
# elk met zijn soort groen en oppervlakte. Het dashboard tekent deze laag
# onder de meldingen, zodat je ziet waar alles ligt.
def maak_vlakken(pad):
    """Alle BGT-vlakken van de werkset, met een klasse per vlak, voor de kaartlaag."""
    pad = Path(pad)
    raw = pad.read_bytes()
    features = json.loads(raw)['features']
    naar_rd = Transformer.from_crs(4326, 28992, always_xy=True)

    uit = []
    for f in features:
        p = f['properties']
        g = shape(f['geometry'])
        # Oppervlakte in m2: daarvoor eerst omrekenen van graden naar meters (RD).
        opp = shapely.transform(g, lambda c: np.column_stack(naar_rd.transform(c[:, 0], c[:, 1]))).area
        jaar = None
        if not leeg(p.get('tijdstip_registratie')):
            try:
                jaar = datetime.fromisoformat(p['tijdstip_registratie'].replace('Z', '+00:00')).year
            except ValueError:
                pass
        uit.append({
            'type': 'Feature',
            'geometry': mapping(afronden(g)),
            'properties': {
                'lokaal_id': p.get('lokaal_id'),
                'klasse': klasse_van(p),
                'fysiek_voorkomen': p.get('fysiek_voorkomen'),
                'plus_fysiek_voorkomen': p.get('plus_fysiek_voorkomen'),
                'bronhouder': p.get('bronhouder'),
                'registratiejaar': jaar,
                'oppervlakte_m2': round(opp, 2),
            },
        })

    # Tel hoeveel vlakken er van elke soort zijn en zet de soorten in een vaste
    # volgorde voor de legenda. Onbekende soorten komen achteraan, op alfabet.
    telling = collections.Counter(f['properties']['klasse'] for f in uit)
    volgorde = [k for k in KLASSE_VOLGORDE if k in telling] + \
               sorted(k for k in telling if k not in KLASSE_VOLGORDE)
    return {
        'type': 'FeatureCollection',
        'metadata': {
            'bronbestand': pad.name,
            'sha256_bronbestand': hashlib.sha256(raw).hexdigest(),
            'aantal_objecten': len(uit),
            'gegenereerd_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
            'klassen': volgorde,
            'aantal_per_klasse': {k: telling[k] for k in volgorde},
            'let_op': 'Klasse = plus_fysiek_voorkomen. "plus onbekend" betekent: groenvoorziening '
                      'zonder aanvullend kenmerk. De graslandklassen hebben in de catalogus geen plus-kenmerk.',
        },
        'features': uit,
    }


# Het startpunt als je het script uitvoert. Leest wat je op de opdrachtregel
# hebt ingetypt, maakt beide uitvoerbestanden en toont een overzicht.
def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('bestand', help='lokale werkset (GeoJSON, EPSG:4326)')
    parser.add_argument('--uitvoer', default='dashboard/meldingen.geojson')
    parser.add_argument('--vlakken', default=None,
                        help='uitvoer met alle BGT-vlakken (standaard: bgt_vlakken.geojson naast --uitvoer)')
    parser.add_argument('--gebied', default=None,
                        help='GeoJSON met de grens van het gebied (meetronde gemeente); '
                             'dan is die grens de rand voor randobject. Standaard de rechthoek van het testgebied.')
    dr.voeg_argumenten_toe(parser)
    args = parser.parse_args()
    # Drempels inlezen (en eventuele --drempel-aanpassingen) vóór er iets gebeurt.
    d = dr.laad(args.drempels, args.drempel)
    uit = Path(args.uitvoer)
    uit_vlakken = Path(args.vlakken) if args.vlakken else uit.parent / 'bgt_vlakken.geojson'
    # Veiligheid: bestaat een uitvoerbestand al, dan stoppen we. Zo gooi je
    # nooit per ongeluk eerder werk weg.
    for pad in (uit, uit_vlakken):
        if pad.exists():
            parser.error(f'{pad} bestaat al; verwijder het of kies een andere naam')
    resultaat = maak_meldingen(args.bestand, d, args.gebied)
    vlakken = maak_vlakken(args.bestand)
    uit.parent.mkdir(parents=True, exist_ok=True)
    uit_vlakken.parent.mkdir(parents=True, exist_ok=True)
    # Wegschrijven zonder spaties en enters (separators), zodat het bestand
    # klein blijft en het dashboard het snel laadt.
    uit.write_text(json.dumps(resultaat, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    uit_vlakken.write_text(json.dumps(vlakken, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    m = resultaat['metadata']
    print(f"{len(resultaat['features'])} meldingen uit {m['aantal_objecten']} objecten -> {uit}")
    for t, n in m['aantal_per_type'].items():
        print(f'  {n:4d}  {t}')
    print(f"{len(vlakken['features'])} BGT-vlakken -> {uit_vlakken}")
    for k, n in vlakken['metadata']['aantal_per_klasse'].items():
        print(f'  {n:4d}  {k}')


# Deze regel zorgt dat main() alleen draait als je dit bestand zelf start,
# en niet als een ander script (groensignaal.py) er functies uit leent.
if __name__ == '__main__':
    main()
