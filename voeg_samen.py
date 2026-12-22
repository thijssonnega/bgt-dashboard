# =============================================================================
# WAT DOET DIT SCRIPT?
# Dit script plakt twee of meer meldingenbestanden aan elkaar tot één bestand.
# Het dashboard kan dan alle meldingen tegelijk laten zien: de controles op de
# BGT-data (uit maak_meldingen.py) én de meldingen op basis van luchtfoto's
# (uit groensignaal.py).
# Voordat het samenvoegt, controleert het of de bestanden bij elkaar passen:
# - komen ze van dezelfde BGT-data?
# - heeft geen enkele melding hetzelfde nummer als een andere?
# - betekent een soort melding overal hetzelfde?
# Gaat er iets mis, dan stopt het script met een foutmelding en schrijft het niets.
#
# WAT GAAT ERIN?
# - Twee of meer GeoJSON-bestanden met meldingen (standaard
#   dashboard/meldingen.geojson en dashboard/meldingen_groen.geojson).
#   GeoJSON is een tekstbestand met vormen op de kaart plus eigenschappen.
# - Optioneel een JSON-bestand (bijv. typen_verschil_algemeen.json) met nieuwe
#   namen en uitleg voor bepaalde soorten meldingen.
#
# Sinds ronde 1 berekent het ook per BGT-vlak een score over alle bestanden
# samen en zet het bij elk signaal of het als melding telt (zie bereken_score).
#
# WAT KOMT ERUIT?
# - Eén samengevoegd bestand, standaard dashboard/meldingen_alle.geojson.
# - Een kort overzicht in het venster: hoeveel meldingen, van welke soort.
# =============================================================================
"""Voeg meldingen.geojson en meldingen_groen.geojson samen tot meldingen_alle.geojson.

- features: achter elkaar (eerst meldingen.geojson, dan meldingen_groen.geojson)
- metadata: die van meldingen.geojson blijft staan (ook sha256_bronbestand), met
  metadata.typen en metadata.aantal_per_type van beide bestanden samengevoegd en een
  extra veld 'samengevoegd_uit' met de bronbestanden
- controles: zelfde werkset (sha256_bronbestand), geen dubbele id's, aantal klopt,
  geen type dat in beide bestanden een andere betekenis heeft
- een bestaand uitvoerbestand wordt niet overschreven
- --zonder-type TYPE laat een type weg
- --vervang-typen BESTAND.json vervangt bewust label/uitleg van de genoemde typen door
  één definitie. Alleen voor die typen vervalt de controle op tegenstrijdige uitleg; de
  oorspronkelijke teksten per bron komen in metadata.vervangen_typen. De ernst mag niet
  veranderen, omdat die ook in elke melding staat.

Gebruik:
    python voeg_samen.py
    python voeg_samen.py dashboard/meldingen.geojson dashboard/meldingen_groen.geojson \
        --uitvoer dashboard/meldingen_alle.geojson
    python voeg_samen.py dashboard/meldingen_alle.geojson \
        dashboard/meldingen_groen_verschil_2024_2026.geojson \
        --vervang-typen typen_verschil_algemeen.json --uitvoer dashboard/meldingen_alle_v3.geojson
"""
import argparse
import collections
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import drempels as dr


# Regel B (ronde 1, 26-11-2026): score per BGT-vlak.
# Alleen signalen die de strenge meldingsdrempels halen, tellen mee voor de
# score van hun vlak, met een gewicht per ernst (hoog 3, midden 2, laag 1,
# info 0). Een signaal telt als melding als het zelf de drempels haalt, zijn
# vlak minstens de minimale score heeft (2) en het geen info is (tenzij
# --info-telt-mee). Zo geeft één los "laag"-signaal geen melding meer, maar
# twee laag-signalen op hetzelfde vlak, of één midden/hoog, wel.
# De score wordt berekend over álle samengevoegde bestanden samen, omdat
# signalen uit verschillende scripts over hetzelfde vlak kunnen gaan.
# Er wordt niets weggegooid: elk signaal krijgt de velden score_vlak,
# telt_als_melding en reden_melding. De ID's veranderen niet.
#
# Ronde 13 (22-12-2026): de soorten in score.telt_niet_mee (drempels.json) zijn alleen
# informatie. Ze tellen nooit als melding en wegen 0 in de score van hun vlak.
#
# Ronde 9 (10-12-2026): infraroodcheck voor "mogelijk verhard of kaal". Een
# signaal dat volgens de score als melding zou tellen, telt toch niet als de
# mediaan NDVI van het vlak boven NDVI_MEDIAAN_MAX ligt: volgens de
# opdrachtgever is het vlak dan begroeid (rood op infrarood). Uitzondering: ligt
# meer dan SCHADUW_MAX_AANDEEL van het vlak in de schaduw, dan is NDVI
# onbetrouwbaar en blijft de melding staan. Een signaal dat zo "begroeid" is,
# telt ook niet mee voor de score van zijn BGT-vlak (gewicht 0, net als info;
# hetzelfde principe als M-0005 in ronde 4). Andere signalen op dat vlak kunnen
# daardoor onder het minimum zakken.
# Bestanden zonder ndvi_mediaan (van voor ronde 9): geen check.
def infraroodcheck(p, d):
    if p.get('type') != 'mogelijk_verhard' or p.get('ndvi_mediaan') is None:
        return None
    grens = dr.waarde(d, 'melding', 'NDVI_MEDIAAN_MAX')
    if p['ndvi_mediaan'] <= grens:
        return None
    nl = lambda x: f'{x:.2f}'.replace('.', ',')
    if p.get('schaduw_aandeel') is not None and p['schaduw_aandeel'] > dr.waarde(d, 'melding', 'SCHADUW_MAX_AANDEEL'):
        return ('schaduw', f"Infraroodcheck geldt niet: schaduw, NDVI onbetrouwbaar "
                           f"({p['schaduw_aandeel']:.0%} van het vlak in schaduw; mediaan NDVI {nl(p['ndvi_mediaan'])}).")
    return ('begroeid', f"begroeid volgens infrarood (mediaan NDVI {nl(p['ndvi_mediaan'])})")


def bereken_score(features, d, info_telt_mee=None):
    gewicht = dr.waarde(d, 'score', 'gewichten')
    minimum = dr.waarde(d, 'score', 'minimum')
    # Ronde 13: soorten die alleen informatie zijn (een ouder drempelbestand heeft dit deel niet).
    telt_niet_mee = list(dr.waarde(d, 'score', 'telt_niet_mee')) if 'telt_niet_mee' in d['score'] else []
    alleen_info = lambda p: p['type'] in telt_niet_mee
    if info_telt_mee is None:
        info_telt_mee = dr.waarde(d, 'score', 'info_telt_mee')
    # Oudere bestanden zonder het veld: dan geldt het signaal als "gehaald".
    haalt = lambda p: p.get('haalt_meldingsdrempels', True)
    # Ronde 9: infraroodcheck vooraf, voor elk signaal dat anders mee zou kunnen tellen.
    # "begroeid" telt niet als melding en weegt 0 in de score van het vlak.
    kandidaat = lambda p: haalt(p) and not (p['ernst'] == 'info' and not info_telt_mee)
    check = {p['id']: infraroodcheck(p, d) for p in (f['properties'] for f in features) if kandidaat(p)}
    begroeid = lambda p: (check.get(p['id']) or ('',))[0] == 'begroeid'
    score = collections.Counter()
    bijdrage = collections.defaultdict(list)
    for f in features:
        p = f['properties']
        if p.get('lokaal_id') and haalt(p) and not begroeid(p) and not alleen_info(p):
            score[p['lokaal_id']] += gewicht[p['ernst']]
            bijdrage[p['lokaal_id']].append(f"{p['id']} {p['type']} ({p['ernst']}, {gewicht[p['ernst']]})")
    for f in features:
        p = f['properties']
        w = gewicht[p['ernst']]
        # Signalen zonder vlak (open ruimte) hebben alleen hun eigen gewicht.
        s = score[p['lokaal_id']] if p.get('lokaal_id') else (w if haalt(p) and not begroeid(p) and not alleen_info(p) else 0)
        c = check.get(p['id'])
        if not haalt(p):
            telt, reden = False, 'Telt niet als melding: haalt de meldingsdrempels niet. ' + (p.get('reden_drempels') or '')
        elif alleen_info(p):
            telt, reden = False, ('Telt niet als melding: deze soort is alleen informatie over de BGT-gegevens '
                                  '(score.telt_niet_mee in drempels.json). Telt ook niet mee voor de score van het vlak.')
        elif p['ernst'] == 'info' and not info_telt_mee:
            telt, reden = False, ('Telt niet als melding: ernst info telt niet mee (alleen met --info-telt-mee). '
                                  'Blijft als signaal te beoordelen.')
        elif begroeid(p):
            telt, reden = False, f'Telt niet als melding: {c[1]}. Telt ook niet mee voor de score van het vlak.'
        elif s < minimum:
            telt, reden = False, (f'Telt niet als melding: score van het vlak is {s}, minimaal {minimum} nodig. '
                                  f'Dit signaal weegt {w} (ernst {p["ernst"]}).')
        else:
            mee = '; '.join(bijdrage[p['lokaal_id']]) if p.get('lokaal_id') else f"{p['id']} ({w})"
            telt, reden = True, f'Telt als melding: score van het vlak is {s} (minimaal {minimum}). Bijdragen: {mee}.'
            if c:   # schaduw: de check geldt niet, de melding blijft
                reden += ' ' + c[1]
                if 'schaduw, NDVI onbetrouwbaar' not in (p.get('toelichting') or ''):
                    p['toelichting'] = (p.get('toelichting') or '').rstrip() + ' Schaduw, NDVI onbetrouwbaar.'
        if kandidaat(p):
            p['infraroodcheck'] = c[0] if c else (
                'n.v.t.' if p.get('type') != 'mogelijk_verhard' or p.get('ndvi_mediaan') is None else 'niet begroeid')
        p['score_vlak'] = s
        p['telt_als_melding'] = telt
        p['reden_melding'] = reden.strip()
    return {'gewichten': gewicht, 'minimum': minimum, 'info_telt_mee': info_telt_mee,
            'telt_niet_mee': telt_niet_mee,
            'zonder_veld_haalt_meldingsdrempels': sum('haalt_meldingsdrempels' not in f['properties'] for f in features)}


# Leest één meldingenbestand en maakt er meteen een "vingerafdruk" (sha256) van.
# Een sha256 is een lange code die alleen hetzelfde is als het bestand precies
# hetzelfde is. Die bewaren we, zodat later na te gaan is welke versie is gebruikt.
def lees(pad):
    raw = Path(pad).read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


# Leest het optionele bestand met nieuwe namen en uitleg voor bepaalde soorten
# meldingen, en controleert of het goed is ingevuld. Zo voorkom je dat een
# typefout in dat bestand ongemerkt in het dashboard terechtkomt.
def lees_vervanging(pad):
    """Lees {type: {label, ernst, uitleg}} en controleer de vorm."""
    if not pad:
        return {}
    data = json.loads(Path(pad).read_text(encoding='utf-8'))
    for t, info in data.items():
        # Velden die met een liggend streepje beginnen (zoals "_toelichting")
        # zijn alleen uitleg voor mensen en slaan we over.
        if t.startswith('_'):
            continue  # commentaarvelden
        # Elk soort melding moet precies drie dingen hebben: label, ernst en
        # uitleg, en geen van drieën mag leeg zijn.
        if set(info) != {'label', 'ernst', 'uitleg'} or not all(isinstance(v, str) and v for v in info.values()):
            sys.exit(f'FOUT: {pad}: type {t!r} moet precies label, ernst en uitleg hebben (niet leeg)')
    return {t: info for t, info in data.items() if not t.startswith('_')}


# Het eigenlijke samenvoegen. Leest alle bestanden, controleert of ze bij elkaar
# passen, zet alle meldingen achter elkaar en maakt nieuwe metadata (gegevens
# over waar alles vandaan komt). Bij een probleem stopt het met een foutmelding.
def voeg_samen(paden, zonder_typen=(), vervang=None, drempels=None, info_telt_mee=None):
    # drempels = ingelezen drempels.json (eigen naam: d wordt hieronder gebruikt voor elk bestand)
    drempels = drempels or dr.laad(stil=True)
    zonder_typen = set(zonder_typen)
    vervang = vervang or {}
    delen = [(Path(p), *lees(p)) for p in paden]
    # Alle soorten meldingen die in minstens één bestand voorkomen.
    alle_typen = {t for _, d, _ in delen for t in d.get('metadata', {}).get('typen', {})}
    # Eerst controleren of de gebruiker geen soort heeft opgegeven die nergens
    # bestaat. Dat is meestal een typefout, en die willen we niet negeren.
    onbekend = sorted(zonder_typen - alle_typen)
    if onbekend:
        sys.exit(f'FOUT: --zonder-type {onbekend} komt in geen enkel bestand voor')
    onbekend = sorted(set(vervang) - alle_typen)
    if onbekend:
        sys.exit(f'FOUT: --vervang-typen {onbekend} komt in geen enkel bestand voor')
    # Een soort tegelijk weglaten én vervangen kan niet; dat is tegenstrijdig.
    dubbel_opgegeven = sorted(set(vervang) & zonder_typen)
    if dubbel_opgegeven:
        sys.exit(f'FOUT: {dubbel_opgegeven} staat zowel bij --zonder-type als bij --vervang-typen')
    # Het eerste bestand is de basis: zijn metadata nemen we over.
    basis = delen[0][1]
    meta = dict(basis['metadata'])
    # De vingerafdruk van de BGT-data waar het eerste bestand op gebaseerd is.
    # Alle andere bestanden moeten van dezelfde data komen.
    werkset = meta.get('sha256_bronbestand')

    features, typen, per_type, bronnen = [], {}, collections.Counter(), []
    oorspronkelijk = collections.defaultdict(dict)   # type -> {bestand: info}
    # Bestand voor bestand: controleren en de meldingen toevoegen.
    for pad, d, sha in delen:
        m = d.get('metadata', {})
        # Komt dit bestand van andere BGT-data? Dan passen de meldingen niet bij
        # elkaar en stoppen we.
        if m.get('sha256_bronbestand') != werkset:
            sys.exit(f'FOUT: {pad} hoort bij een andere werkset '
                     f'(sha256_bronbestand {m.get("sha256_bronbestand")} != {werkset})')
        # Per soort melding de beschrijving (label, ernst, uitleg) verzamelen.
        for t, info in m.get('typen', {}).items():
            if t in zonder_typen:
                continue
            if t in vervang:
                # Bewust vervangen: geen controle op gelijke uitleg, wel op gelijke ernst
                if info.get('ernst') != vervang[t]['ernst']:
                    sys.exit(f'FOUT: --vervang-typen {t!r}: ernst {vervang[t]["ernst"]!r} wijkt af van '
                             f'{info.get("ernst")!r} in {pad}; de ernst staat ook in elke melding')
                # De oude tekst bewaren we, zodat zichtbaar blijft wat er is vervangen.
                oorspronkelijk[t][pad.name] = info
                typen.setdefault(t, dict(vervang[t]))
                continue
            # Dezelfde soort melding met een andere uitleg in twee bestanden zou
            # verwarrend zijn in het dashboard. Daarom stoppen we dan.
            if t in typen and typen[t] != info:
                sys.exit(f'FOUT: type {t!r} heeft in {pad} een andere label/ernst/uitleg')
            typen.setdefault(t, info)
        # Neem alle meldingen over, behalve de soorten die weggelaten moeten worden.
        opgenomen = [f for f in d['features'] if f['properties']['type'] not in zonder_typen]
        for f in opgenomen:
            per_type[f['properties']['type']] += 1
        features.extend(opgenomen)
        # Per bronbestand noteren we waar het vandaan kwam en hoeveel meldingen
        # erin zaten. Zo is de herkomst van het samengevoegde bestand terug te vinden.
        bron = {
            'bestand': pad.name,
            'sha256': sha,
            'aantal_features': len(opgenomen),
            'gegenereerd_utc': m.get('gegenereerd_utc'),
            'drempels': m.get('drempels'),
        }
        if len(opgenomen) != len(d['features']):
            bron['weggelaten'] = dict(collections.Counter(
                f['properties']['type'] for f in d['features'] if f['properties']['type'] in zonder_typen))
        if m.get('samengevoegd_uit'):
            # Bron is zelf al een samengevoegd bestand: herkomst bewaren
            bron['bestond_uit'] = m['samengevoegd_uit']
        bronnen.append(bron)
    # De ernst staat ook in elke losse melding. Die moet gelijk zijn aan de
    # ernst in het vervangbestand, anders zegt het dashboard twee verschillende dingen.
    for f in features:
        t = f['properties']['type']
        if t in vervang and f['properties'].get('ernst') != vervang[t]['ernst']:
            sys.exit(f"FOUT: melding {f['properties']['id']} heeft ernst {f['properties'].get('ernst')!r}, "
                     f"--vervang-typen zegt {vervang[t]['ernst']!r}")

    # Controles
    # 1. Geen twee meldingen met hetzelfde nummer (id). Daarom gebruiken de
    #    scripts verschillende beginletters: M-, G-, V-, W-, enzovoort.
    dubbel = [i for i, n in collections.Counter(f['properties']['id'] for f in features).items() if n > 1]
    if dubbel:
        sys.exit(f'FOUT: {len(dubbel)} dubbele id\'s, bijvoorbeeld {dubbel[:5]}')
    # 2. Het totaal moet gelijk zijn aan de optelsom per bestand.
    verwacht = sum(b['aantal_features'] for b in bronnen)
    if len(features) != verwacht:
        sys.exit(f'FOUT: {len(features)} features, verwacht {verwacht}')
    # 3. Elke soort melding moet een beschrijving hebben, anders weet het
    #    dashboard niet wat het moet tonen.
    zonder_type = sorted({f['properties']['type'] for f in features} - set(typen))
    if zonder_type:
        sys.exit(f'FOUT: typen zonder beschrijving in metadata.typen: {zonder_type}')

    # Een typefout in score.telt_niet_mee zou ongemerkt niets doen; meld het daarom.
    if 'telt_niet_mee' in drempels['score']:
        onbekend = sorted(set(dr.waarde(drempels, 'score', 'telt_niet_mee')) - set(typen) - zonder_typen)
        if onbekend:
            sys.exit(f'FOUT: score.telt_niet_mee {onbekend} komt in geen enkel bestand voor')

    # Score per vlak over alle bestanden samen (regel B, zie bereken_score).
    instelling = bereken_score(features, drempels, info_telt_mee)
    meldingen_per_type = collections.Counter(f['properties']['type'] for f in features
                                             if f['properties']['telt_als_melding'])

    # Alles in orde: de nieuwe metadata invullen.
    meta['typen'] = typen
    # aantal_per_type = alle signalen (zoals voorheen); meldingen_per_type = wat als melding telt.
    meta['aantal_per_type'] = {t: per_type.get(t, 0) for t in typen}
    meta['meldingen_per_type'] = {t: meldingen_per_type.get(t, 0) for t in typen}
    meta['score'] = {**instelling, 'aantal_signalen': len(features),
                     'aantal_meldingen': sum(meldingen_per_type.values()),
                     'drempels_melding': dr.waarden(drempels, 'melding'),
                     'drempels_aangepast': {k: v[1] for k, v in drempels.get('_overschreven', {}).items()},
                     'uitleg': 'Een signaal telt als melding als het de meldingsdrempels haalt, geen info is '
                               '(tenzij info_telt_mee) en de score van zijn BGT-vlak minstens het minimum is. '
                               'De score is de som van de gewichten (per ernst) van alle signalen op dat vlak '
                               'die de meldingsdrempels halen, over alle samengevoegde bestanden.'
                               + (' Alleen informatie, telt nooit mee: '
                                  + ', '.join(typen[t]['label'] for t in instelling['telt_niet_mee'] if t in typen) + '.'
                                  if instelling['telt_niet_mee'] else '')}
    # Ronde 9: uitkomst van de infraroodcheck (mogelijk verhard of kaal).
    check = collections.Counter(f['properties']['infraroodcheck'] for f in features
                                if f['properties'].get('infraroodcheck') not in (None, 'n.v.t.'))
    meta['infraroodcheck'] = {
        'begroeid_geen_melding': check.get('begroeid', 0), 'schaduw_blijft_melding': check.get('schaduw', 0),
        'niet_begroeid': check.get('niet begroeid', 0),
        'ndvi_mediaan_max': dr.waarde(drempels, 'melding', 'NDVI_MEDIAAN_MAX'),
        'schaduw_max_aandeel': dr.waarde(drempels, 'melding', 'SCHADUW_MAX_AANDEEL'),
        'uitleg': ('Ronde 9: een signaal mogelijk verhard of kaal dat anders als melding zou tellen, telt niet als '
                   'de mediaan NDVI boven NDVI_MEDIAAN_MAX ligt (begroeid volgens infrarood), behalve als meer dan '
                   'SCHADUW_MAX_AANDEEL van het vlak in de schaduw ligt (NDVI onbetrouwbaar).')}
    # Ronde 10: welke soorten het dashboard niet toont (alleen weergave; de signalen blijven
    # in de data en tellen mee zoals altijd). Soorten die (nog) niet in dit bestand staan, worden
    # gemeld maar niet als fout behandeld: groen afgenomen/toegenomen komen pas bij de tweede
    # samenvoeging (v3) erbij.
    if 'dashboard' in drempels:
        verbergen = dr.waarde(drempels, 'dashboard', 'verbergen_in_dashboard')
        niet_hier = sorted(set(verbergen) - set(typen))
        if niet_hier:
            print(f'  verbergen_in_dashboard: {niet_hier} komen in dit bestand niet voor')
        meta['dashboard'] = {'verbergen_in_dashboard': list(verbergen),
                             'uitleg': 'Alleen weergave: deze soorten toont het dashboard niet (ook niet met '
                                       '"Ook signalen tonen"). Ze blijven in de data en worden nog steeds berekend.'}
    # Ronde 3: OpenCV-oordeel per soort, apart voor meldingen en voor alle signalen.
    # Alleen informatie; het verandert niets aan telt_als_melding.
    oordeel = {'meldingen': collections.defaultdict(collections.Counter), 'signalen': collections.defaultdict(collections.Counter)}
    for f in features:
        p = f['properties']
        o = p.get('opencv_oordeel', 'onbekend')
        oordeel['signalen'][p['type']][o] += 1
        if p['telt_als_melding']:
            oordeel['meldingen'][p['type']][o] += 1
    meta['opencv_oordeel'] = {
        'meldingen': {t: dict(c) for t, c in oordeel['meldingen'].items()},
        'signalen': {t: dict(c) for t, c in oordeel['signalen'].items()},
        'uitleg': 'OpenCV is extra informatie (beta) en telt niet mee voor de meldingen. "bevestigd": OpenCV ziet '
                  'dezelfde richting als ExG en NDVI, met dezelfde drempels; "oneens": niet; "geen waarde": geen '
                  'OpenCV-waarde. Bij groensignaal tegenstrijdig: met welke index OpenCV het eens is.',
    }
    meta['samengevoegd_uit'] = bronnen
    if vervang:
        meta['vervangen_typen'] = {t: {'nieuw': vervang[t], 'oorspronkelijk_per_bron': oorspronkelijk[t]}
                                   for t in vervang}
    else:
        # Kwam er uit een eerder samengevoegd bestand nog een oude lijst
        # "vervangen_typen" mee, dan klopt die nu niet meer: weghalen.
        meta.pop('vervangen_typen', None)
    meta['samengevoegd_utc'] = datetime.now(timezone.utc).isoformat(timespec='seconds')
    return {'type': 'FeatureCollection', 'metadata': meta, 'features': features}


# Het startpunt als je het script uitvoert. Leest wat je op de opdrachtregel
# hebt ingetypt, voert het samenvoegen uit, schrijft het bestand weg en toont
# een overzicht.
def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('bestanden', nargs='*',
                        default=['dashboard/meldingen.geojson', 'dashboard/meldingen_groen.geojson'],
                        help='in te voegen bestanden; het eerste levert de metadata')
    parser.add_argument('--uitvoer', default='dashboard/meldingen_alle.geojson')
    parser.add_argument('--zonder-type', action='append', default=[], metavar='TYPE',
                        help='laat dit meldingstype weg (features en metadata.typen); herhaalbaar')
    parser.add_argument('--vervang-typen', metavar='JSON',
                        help='JSON {type: {label, ernst, uitleg}}: vervang bewust label en uitleg van deze typen')
    parser.add_argument('--info-telt-mee', action='store_true',
                        help='laat ook signalen met ernst info als melding tellen (standaard niet)')
    dr.voeg_argumenten_toe(parser)
    args = parser.parse_args()
    drempels = dr.laad(args.drempels, args.drempel)
    uit = Path(args.uitvoer)
    # Veiligheid: een bestaand bestand nooit overschrijven.
    if uit.exists():
        parser.error(f'{uit} bestaat al; verwijder het of kies een andere naam')
    # Samenvoegen heeft pas zin met minstens twee bestanden.
    if len(args.bestanden) < 2:
        parser.error('geef minstens twee bestanden')

    vervang = lees_vervanging(args.vervang_typen)
    resultaat = voeg_samen(args.bestanden, args.zonder_type, vervang, drempels,
                           True if args.info_telt_mee else None)
    # Compact wegschrijven (zonder spaties), zodat het dashboard het snel laadt.
    uit.write_text(json.dumps(resultaat, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    # Overzicht in het venster, bijvoorbeeld "120 + 64 = 184 meldingen".
    m = resultaat['metadata']
    som = ' + '.join(str(b['aantal_features']) for b in m['samengevoegd_uit'])
    print(f"{som} = {len(resultaat['features'])} meldingen, geen dubbele id's -> {uit}")
    for b in m['samengevoegd_uit']:
        if b.get('weggelaten'):
            print(f"  weggelaten uit {b['bestand']}: {b['weggelaten']}")
    # Bij vervangen teksten laten we oud en nieuw zien, zodat je kunt nagaan
    # of de vervanging klopt.
    for t, v in m.get('vervangen_typen', {}).items():
        print(f"  VERVANGEN (--vervang-typen {args.vervang_typen}): type {t!r}")
        for bestand, info in v['oorspronkelijk_per_bron'].items():
            print(f"    was in {bestand}: label {info.get('label')!r}, uitleg {info.get('uitleg', '')[:70]!r}...")
        print(f"    nu: label {v['nieuw']['label']!r}, ernst {v['nieuw']['ernst']!r}")
        print(f"    controle op gelijke uitleg tussen bronnen is voor dit type uitgezet; "
              f"oorspronkelijke teksten staan in metadata.vervangen_typen")
    sc = m['score']
    print(f"{sc['aantal_meldingen']} meldingen ({sc['aantal_signalen']} signalen); score per vlak minimaal "
          f"{sc['minimum']}, info telt {'wel' if sc['info_telt_mee'] else 'niet'} mee")
    if sc['zonder_veld_haalt_meldingsdrempels']:
        print(f"  LET OP: {sc['zonder_veld_haalt_meldingsdrempels']} signalen zonder veld haalt_meldingsdrempels "
              '(ouder bestand); die gelden als gehaald. Bouw opnieuw met bouw_dashboard.py.')
    print('  meldingen (signalen) per soort:')
    for t, n in m['aantal_per_type'].items():
        print(f"  {m['meldingen_per_type'][t]:4d} ({n:3d})  {t}")


# main() alleen uitvoeren als je dit bestand zelf start.
if __name__ == '__main__':
    main()
