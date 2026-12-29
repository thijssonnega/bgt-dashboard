# Telt alleen de actuele BGT-waterdelen in de gemeente IJsselstein (geen luchtfoto's).
# Zelfde selectie als meetronde_gemeente.py: actueel, en raakt de gemeentegrens of ligt erbinnen.
import json, urllib.parse
from collections import Counter
import shapely
from shapely.geometry import shape
from haal_water import open_url, W, RD
API = 'https://api.pdok.nl/'


def breedte(s):  # breedte van de rechthoek met dezelfde omtrek en oppervlakte (als in ijk_breed_water.py)
    d = s.length ** 2 - 16 * s.area
    return (s.length - d ** .5) / 4 if d > 0 else s.area ** .5


def klasse(b):
    return '<1 m' if b < 1 else '1-2 m' if b < 2 else '2-5 m' if b < 5 else '>=5 m'


W.mkdir(parents=True, exist_ok=True)
g = json.loads(open_url(API + 'kadaster/bestuurlijkegebieden/ogc/v1/collections/gemeentegebied/items?' +
                        urllib.parse.urlencode({'f': 'json', 'identificatie': 'GM0353', 'crs': RD})))
assert len(g['features']) == 1, g
print(g['features'][0]['properties'])
grens = shape(g['features'][0]['geometry'])
u = API + 'lv/bgt/ogc/v1/collections/waterdeel/items?' + urllib.parse.urlencode(
    {'f': 'json', 'limit': 1000, 'bbox': ','.join(map(str, grens.bounds)), 'bbox-crs': RD, 'crs': RD})
alle, stempel, pag = {}, None, 0
while u:
    d = json.loads(open_url(u)); stempel = stempel or d['timeStamp']; pag += 1
    alle |= {f['id']: f for f in d['features']}
    u = next((l['href'] for l in d['links'] if l['rel'] == 'next'), None)
(W / 'waterdeel_gemeente.json').write_text(json.dumps(list(alle.values())))
R = []
for f in alle.values():
    p, s = f['properties'], shape(f['geometry'])
    if p['eind_registratie'] is None and p['termination_date'] is None and s.intersects(grens):
        R.append((p, s, breedte(s), s.intersection(grens).area / s.area))
print('opgehaald', stempel, 'paginas', pag, 'versies', len(alle), 'actueel in gemeente', len(R), 'dubbel lokaal_id', len(R) - len({p['lokaal_id'] for p, *_ in R}))
print('status', Counter(p['status'] for p, *_ in R), 'niveau', Counter(p['relatieve_hoogteligging'] for p, *_ in R), 'ongeldig', sum(not s.is_valid for _, s, *_ in R))
print('type', Counter(p['type'] for p, *_ in R))
for naam, X in (('raakt gemeente', R), ('meer dan helft erin', [r for r in R if r[3] > .5]), ('alleen rand (<1% erin)', [r for r in R if r[3] < .01])):
    print(naam, len(X), 'totaal per klasse', dict(Counter(klasse(r[2]) for r in X)))
    for b, n in Counter(r[0]['bronhouder'] for r in X).most_common():
        print('  ', b, n, dict(Counter(klasse(r[2]) for r in X if r[0]['bronhouder'] == b)))
G = [r for r in R if r[0]['bronhouder'] == 'G0353']
print('G0353', len(G), 'breder dan 2 m', sum(r[2] > 2 for r in G), Counter(r[0]['type'] for r in G))
print('G0353 op bijna 2 m', sum(1.9 < r[2] <= 2.1 for r in G))
