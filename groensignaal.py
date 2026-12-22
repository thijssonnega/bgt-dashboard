# =============================================================================
# WAT DOET DIT SCRIPT?
# Dit script kijkt op luchtfoto's of de groenvlakken uit de BGT er ook echt
# groen uitzien. De BGT is de officiële digitale kaart van Nederland; hier gaat
# het om vlakken met gras, struiken en bos.
# Zegt de BGT "hier is groen", maar is er op de foto bijna geen groen te zien?
# Dan maakt het script een melding: misschien is het vlak verhard (bestraat).
# Het script kan ook twee jaren vergelijken: is een vlak groener of minder
# groen geworden dan je zou verwachten?
# Een melding is een aanwijzing om met de hand na te kijken, geen bewezen fout.
#
# HOE MEET HET "GROEN"? Met twee getallen per pixel (een pixel is één puntje
# van de foto; hier 25 x 25 cm op de grond):
# - ExG: uit een gewone kleurenfoto (RGB = rood, groen, blauw). Hoe groener
#   de kleur ten opzichte van rood en blauw, hoe hoger.
# - NDVI: uit een infraroodfoto. Planten weerkaatsen veel infrarood licht (dat
#   ons oog niet ziet) en weinig rood. Hoe meer infrarood ten opzichte van rood,
#   hoe hoger. Dit werkt ook als het blad niet heel groen van kleur is.
#
# WAT GAAT ERIN?
# - Een GeoJSON-bestand met de BGT-vlakken (data/BGT_testgebied_actueel.geojson).
#   GeoJSON is een tekstbestand met vormen op de kaart plus eigenschappen.
# - Luchtfoto's van PDOK (een website van de overheid met kaartdata). Het
#   script downloadt die zelf, of gebruikt ze opnieuw als ze al in data/ staan.
#
# WAT KOMT ERUIT?
# - Gewone stand: data/groensignaal_per_vlak.csv (een tabel met per vlak de
#   groenwaarden, te openen in Excel) en dashboard/meldingen_groen.geojson
#   (de meldingen voor het dashboard).
# - Met --vergelijk JAAR1 JAAR2: data/groensignaal_JAAR1_JAAR2.csv en
#   dashboard/meldingen_groen_verschil_JAAR1_JAAR2.geojson.
# - De gedownloade foto's als .tif-bestanden in data/, met een .json-bestand
#   ernaast dat beschrijft waar de foto vandaan komt.
# =============================================================================
"""Groensignaal per BGT-vlak uit de PDOK-luchtfoto 2026 (RGB en infrarood).

Stap 1  Download de luchtfoto's van het testgebied als GeoTIFF (EPSG:28992) via de
        PDOK WMS (er is geen WCS voor de luchtfoto's). Bestaande rasters worden
        hergebruikt en niet opnieuw opgehaald of overschreven.
Stap 2  Per BGT-vlak: ExG (RGB) en NDVI (infrarood): gemiddelde, mediaan en aandeel
        pixels boven de drempel. Uitvoer per vlak naar data/groensignaal_per_vlak.csv.
Stap 3  Meldingen "mogelijk_verhard" en "groensignaal_tegenstrijdig" in hetzelfde formaat
        als dashboard/meldingen.geojson, naar een NIEUW bestand (meldingen_groen.geojson).

Elke melding is een signaal, geen vastgestelde fout. Luchtfoto en BGT kunnen een ander
moment beschrijven (schaduw, bomen over verharding, seizoen; de foto's van 2026 zijn
opgenomen tussen januari en juni). De drempels hieronder zijn verkennend.

Vereist: Python 3.10+, shapely 2, pyproj 3, numpy, rasterio.

Met --vergelijk JAAR1 JAAR2: zelfde werkwijze voor twee jaren, per vlak het verschil
(data/groensignaal_JAAR1_JAAR2.csv) en meldingen "groen_afgenomen" en "groen_toegenomen"
(dashboard/meldingen_groen_verschil_JAAR1_JAAR2.geojson; voor 2025-2026 de oorspronkelijke
naam meldingen_groen_verschil.geojson). Met één jaar wordt met 2026 vergeleken.
Zie de constanten VERANDERING_DREMPEL, PREFIX_VERSCHIL en CONDITIE.

Met --opencv: per vlak ook het aandeel groen volgens de OpenCV-methode van DMG
(groen_opencv.py, HSV-grenzen) als extra kolom in de CSV. Alleen ter vergelijking:
de meldingen blijven gebaseerd op ExG en NDVI en veranderen niet.
Bij --vergelijk met --opencv kan het schaduwfilter van DMG 2 aan of uit in drempels.json
("opencv": {"schaduwfilter": true/false, "schaduw_v": 60}). Het geldt alleen voor de
OpenCV-kolommen.

Gebruik:
    python groensignaal.py data/BGT_testgebied_actueel.geojson \
        --uitvoer dashboard/meldingen_groen.geojson
    python groensignaal.py data/BGT_testgebied_actueel.geojson --vergelijk 2025 2026
    python groensignaal.py data/BGT_testgebied_actueel.geojson --vergelijk 2022 2023
"""
# Gereedschap dat we gebruiken. De belangrijkste:
# - numpy: rekenen met een array. Een array is een tabel met getallen; een
#   foto is zo'n tabel, met per pixel een getal voor elke kleur.
# - rasterio: foto's met een plek op de kaart lezen en schrijven. Zo'n foto
#   heet een raster: een raster van pixels waarvan we weten waar ze liggen.
# - shapely: rekenen met vormen (vlakken).
# - pyproj: omrekenen tussen coördinatenstelsels (graden of meters).
import argparse
import collections
import csv
import hashlib
import html
import json
import math
import time
import urllib.parse
import urllib.request
import warnings
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import rasterio
import shapely
from pyproj import Transformer
from rasterio.features import geometry_mask
from rasterio.io import MemoryFile
from rasterio.transform import from_origin
from rasterio.windows import Window, from_bounds
from shapely.geometry import box, mapping, shape
from shapely.strtree import STRtree

# Een paar onderdelen lenen we uit maak_meldingen.py, zodat beide scripts
# hetzelfde gebied en dezelfde indeling in soorten groen gebruiken.
from maak_meldingen import BBOX_3857, afronden, klasse_van, leeg
import drempels as dr

# De losse JPEG-blokken van de WMS hebben geen georeferentie; die zetten we zelf.
# (Georeferentie = de informatie waar op aarde de foto ligt. De waarschuwing
# daarover zetten we uit, omdat we dat zelf regelen.)
warnings.filterwarnings('ignore', category=rasterio.errors.NotGeoreferencedWarning)

# ---------------------------------------------------------------------------
# Bron: PDOK WMS, waarden letterlijk uit GetCapabilities (opgehaald 2026-11-09).
#   https://service.pdok.nl/hwh/luchtfotorgb/wms/v1_0?request=GetCapabilities&service=WMS
#   https://service.pdok.nl/hwh/luchtfotocir/wms/v1_0?request=GetCapabilities&service=WMS
# WMS 1.3.0, enige GetMap-formaat image/jpeg, MaxWidth/MaxHeight 2500.
# De WCS-endpoints (.../wcs/v1_0) geven "not found": er is geen WCS.
# De lagen zijn niet "queryable": GetFeatureInfo geeft geen opnamedatum per plek.
#
# Uitleg: een WMS is een webadres waar je een stukje kaart als plaatje kunt
# opvragen. Je geeft aan welk gebied en hoe groot, en je krijgt een JPEG terug.
# "rgb" = gewone kleurenfoto, "cir" = infraroodfoto.
# ---------------------------------------------------------------------------
SERVICE = {
    'rgb': 'https://service.pdok.nl/hwh/luchtfotorgb/wms/v1_0',
    'cir': 'https://service.pdok.nl/hwh/luchtfotocir/wms/v1_0',
}
# Laagnaam per jaar, telkens een definitief product, niet "Actueel". RGB: orthoHR (5-8 cm).
# Infrarood: orthoHRIR waar die bestaat (2025, 2026); voor 2022-2024 heeft de WMS alleen
# ortho25IR (25 cm). Alle rasters worden op 0,25 m opgevraagd.
# (Niet "Actueel", omdat die laag steeds verandert; een vast jaar geeft
# elke keer dezelfde foto en dus dezelfde uitkomst.)
LAGEN = {
    2026: {'rgb': '2026_orthoHR', 'cir': '2026_orthoHRIR'},
    2025: {'rgb': '2025_orthoHR', 'cir': '2025_orthoHRIR'},
    2024: {'rgb': '2024_orthoHR', 'cir': '2024_ortho25IR'},
    2023: {'rgb': '2023_orthoHR', 'cir': '2023_ortho25IR'},
    2022: {'rgb': '2022_orthoHR', 'cir': '2022_ortho25IR'},
}
# Opnameperiode per laag uit de metadata (Nationaal Georegister, gml:beginPosition/
# endPosition), met de uuid van de MetadataURL uit GetCapabilities.
# Let op: voor 2022-2024 is infrarood een aparte zomervlucht (15 mei - 15 aug), RGB niet.
# (Dit is alleen om vast te leggen wanneer de foto's zijn gemaakt, want het
# seizoen heeft veel invloed op hoe groen iets eruitziet.)
OPNAME = {
    2026: {'rgb': (('2026-01-01', '2026-06-01'), '4d8e14a9-302c-48e7-a0ee-1b23ed2a2122'),
           'cir': (('2026-01-01', '2026-06-01'), '3e94cc75-c4e8-404d-9dd1-6bf710093af1')},
    2025: {'rgb': (('2025-01-01', '2025-06-01'), 'bc9b2d88-9d6b-46c9-ad0e-23f0b7da657c'),
           'cir': (('2025-01-01', '2025-06-01'), 'f08b421f-1ebb-4f74-85e6-fc401577d4e7')},
    2024: {'rgb': (('2024-01-01', '2024-06-01'), '8b4d70cd-4233-4299-8ce6-01943d1bbd1f'),
           'cir': (('2024-05-15', '2024-08-15'), '22279b6e-1a05-49a0-92e3-fee16cc34ce5')},
    2023: {'rgb': (('2023-01-01', '2023-06-01'), '84ae8387-a93b-4a70-ac5c-6bb47792c1b4'),
           'cir': (('2023-05-15', '2023-08-15'), 'a9beeba1-721b-415a-8e6e-f31af55eee1c')},
    2022: {'rgb': (('2022-01-01', '2022-06-01'), 'cd9b7810-054e-4c8a-94dc-c9cf35a30f1d'),
           'cir': (('2022-05-15', '2022-08-15'), 'ac33d7d4-10a1-4151-b742-7aa064734a3e')},
}
JAAR = 2026                 # het jaar voor de gewone groensignaal-meldingen


# Geeft voor een soort foto (rgb of cir) en een jaar: het webadres, de laagnaam
# en de bestandsnaam waaronder we de foto opslaan. Zo staat dat op één plek.
def bron(soort, jaar=JAAR):
    laag = LAGEN[jaar][soort]
    return {'url': SERVICE[soort], 'laag': laag, 'bestand': f'luchtfoto_{laag}_{soort}.tif'}
CRS = 'EPSG:28992'          # RD New: in meters, dus pixelgrootte = grondresolutie
# 0,25 m omdat de infraroodfoto's van 2022-2024 niet scherper bestaan. Met
# dezelfde pixelgrootte voor alle jaren zijn de foto's direct te vergelijken.
RESOLUTIE_M = 0.25          # pixelgrootte van het opgevraagde raster (bron is 5-8 cm)
# PDOK geeft maximaal 2500 pixels per keer; 2000 laat wat ruimte over.
MAX_PX = 2000               # per WMS-verzoek (service-maximum is 2500)

# ---------------------------------------------------------------------------
# Meetronde gemeente (--gebied). Standaard None: dan werkt alles zoals voorheen
# voor het testgebied. Met --gebied (GeoJSON met de gemeentegrens):
# - het raster beslaat de gemeente en alle vlakken van de werkset;
# - de luchtfoto wordt per WMS-verzoek als losse GeoTIFF-tegel opgeslagen
#   (elk ruim onder 100 MB), met een .vrt die ze samenvoegt. Alleen tegels
#   waar een BGT-vlak in ligt worden opgehaald;
# - OpenCV en het schaduwfilter worden per vlak berekend op een uitsnede met
#   OCV_MARGE pixels rand, in plaats van over de hele foto (die past niet in
#   het geheugen). De opening van 3 x 3 kijkt maar 2 pixels ver, dus binnen
#   het vlak geeft dat dezelfde uitkomst;
# - de mediaan over het hele gebied wordt per strook met een histogram bepaald
#   (afgerond op 0,0001; alleen informatie).
# ---------------------------------------------------------------------------
GEBIED = None
OCV_MARGE = 4


def stel_gebied_in(gebied_pad, werkset_pad):
    global GEBIED
    naar_rd = Transformer.from_crs(4326, 28992, always_xy=True)
    rd = lambda g: shapely.transform(g, lambda c: np.column_stack(naar_rd.transform(c[:, 0], c[:, 1])))
    grens = rd(shapely.union_all([shape(f['geometry']) for f in json.loads(Path(gebied_pad).read_bytes())['features']]))
    vlakken = [rd(shape(f['geometry'])) for f in json.loads(Path(werkset_pad).read_bytes())['features']]
    x0, y0, x1, y1 = shapely.union_all([box(*grens.bounds)] + [box(*v.bounds) for v in vlakken]).bounds
    r = RESOLUTIE_M
    minx, miny = math.floor((x0 - 5) / r) * r, math.floor((y0 - 5) / r) * r
    maxx, maxy = math.ceil((x1 + 5) / r) * r, math.ceil((y1 + 5) / r) * r
    tr = Transformer.from_crs(28992, 3857, always_xy=True)
    b3857 = shapely.transform(box(minx, miny, maxx, maxy), lambda c: np.column_stack(tr.transform(c[:, 0], c[:, 1]))).bounds
    GEBIED = {'naam': Path(gebied_pad).name, 'vlakken': STRtree(vlakken),
              'grid': (minx, miny, maxx, maxy, round((maxx - minx) / r), round((maxy - miny) / r)),
              'bbox_epsg3857': list(b3857)}


# Uitsnede (window) van de foto rond een vlak, binnen de foto.
def venster(ds, geom):
    win = from_bounds(*geom.bounds, transform=ds.transform)
    win = win.round_offsets(op='floor').round_lengths(op='ceil')
    return win.intersection(Window(0, 0, ds.width, ds.height))


# Meetronde gemeente: OpenCV-groen voor de pixels binnen één vlak, berekend op
# een uitsnede met OCV_MARGE pixels rand (zie boven).
def groen_per_vlak(ds, geom):
    from groen_opencv import maak_groenmasker
    win = venster(ds, geom)
    c, r, w, h = int(win.col_off), int(win.row_off), int(win.width), int(win.height)
    groot = Window(c - OCV_MARGE, r - OCV_MARGE, w + 2 * OCV_MARGE, h + 2 * OCV_MARGE).intersection(
        Window(0, 0, ds.width, ds.height))
    masker = maak_groenmasker(ds.read(window=groot))
    dr0, dc0 = r - int(groot.row_off), c - int(groot.col_off)
    stuk = masker[dr0:dr0 + h, dc0:dc0 + w]
    binnen = ~geometry_mask([mapping(geom)], out_shape=stuk.shape, transform=ds.window_transform(win), all_touched=False)
    return stuk[binnen]


# Meetronde gemeente: schaduwfilter (licht in beide jaren) voor de pixels binnen
# één vlak. Het filter kijkt per pixel, dus een uitsnede geeft hetzelfde.
def licht_per_vlak(licht, ds, geom):
    from groen_opencv import maak_lichtmasker
    win = venster(ds, geom)
    stuk = maak_lichtmasker(licht['oud'].read(window=win), licht['nieuw'].read(window=win), licht['v'])
    binnen = ~geometry_mask([mapping(geom)], out_shape=stuk.shape, transform=ds.window_transform(win), all_touched=False)
    return stuk[binnen]

# Ronde 9: aandeel schaduw van één vlak op de kleurenfoto, met het bestaande
# schaduwfilter (groen_opencv.maak_lichtmasker: pixel in schaduw als V < schaduw_v).
# Werkt op een uitsnede, dus ook op de tegels (.vrt) van de meetronde gemeente.
def schaduw_aandeel(ds, geom, v_grens):
    from groen_opencv import maak_lichtmasker
    win = venster(ds, geom)
    rgb = ds.read([1, 2, 3], window=win)
    licht = maak_lichtmasker(rgb, rgb, v_grens)
    binnen = ~geometry_mask([mapping(geom)], out_shape=licht.shape, transform=ds.window_transform(win), all_touched=False)
    return round(float(1 - licht[binnen].mean()), 4) if binnen.any() else None


# CIR-banden. De metadata noemt de volgorde niet; dit is de gangbare CIR-samenstelling
# (NIR als rood, rood als groen, groen als blauw). Het script controleert dit: binnen de
# BGT-vlakken moet band 1 gemiddeld hoger zijn dan band 2 (vegetatie reflecteert NIR).
# (Een band is één laag van de foto. Een kleurenfoto heeft er drie. NIR =
# nabij-infrarood. Python telt vanaf 0, dus 0 = eerste band, 1 = tweede.)
CIR_NIR, CIR_ROOD = 0, 1

# ---------------------------------------------------------------------------
# Verkennende drempels (geen normen). De waarden en de onderbouwing staan in
# drempels.json (deel "signaal"); hieronder worden ze ingelezen. Het deel
# "melding" bevat de strengere waarden die bepalen of een signaal als melding telt.
# ---------------------------------------------------------------------------
# ExG = 2g - r - b op chromatische coordinaten (r = R/(R+G+B), enz.). Daardoor telt
# alleen de kleurverhouding en niet de helderheid; schaduw en zon wegen minder zwaar.
# NDVI = (NIR - R) / (NIR + R) op de 8-bit JPEG-waarden van de WMS. Dat is een
# "pseudo-NDVI": niet radiometrisch gekalibreerd, alleen onderling vergelijkbaar.
#
# Pixeldrempels: Otsu-drempel (scheiding in twee groepen) over alle pixels van het
# testgebied, afgerond. Op deze werkset: ExG 0,071 -> 0,07 en NDVI 0,261 -> 0,25.
# Ter controle de medianen: ExG 0,14 binnen de BGT-vlakken en 0,01 erbuiten; NDVI
# 0,44 binnen en 0,15 erbuiten. De drempels liggen dus tussen groen en niet-groen.
#
# In gewone woorden: Otsu is een rekenmethode die de grens zoekt die alle
# pixels zo goed mogelijk in twee groepen verdeelt ("groen" en "niet groen").
# Een mediaan is het middelste getal als je alles op volgorde zet; een paar
# uitschieters hebben er weinig invloed op.
#
# Betekenis van de drempels (waarden in drempels.json):
# - EXG_DREMPEL, NDVI_DREMPEL: pixel telt als "groen" boven deze waarde.
# - LAAG_AANDEEL: minder dan dit aandeel groene pixels = laag groensignaal.
#   (Een aandeel van 0,20 betekent: 20% van de pixels in het vlak is groen.)
# - HOOG_AANDEEL: meer dan dit aandeel = duidelijk groen.
# - MIN_PIXELS: minder pixels = te weinig om iets te zeggen (16 = 1 m2).
# - MIN_DEKKING: randobjecten lopen buiten het testgebied door; onder deze
#   dekking (pixeloppervlak / vlakoppervlak) geen oordeel.

# ---------------------------------------------------------------------------
# Vergelijking tussen jaren (--vergelijk 2025). Verkennende drempels.
# ---------------------------------------------------------------------------
# Probleem: 2025 en 2026 vallen volgens de metadata allebei in jan-jun, maar op de foto is
# 2025 bladloos en 2026 vol in blad. Gemiddeld stijgt het aandeel groene pixels per vlak
# daardoor met 0,5 (heesters +0,6, gras +0,4). Een vaste drempel op het ruwe verschil meet
# dan vooral het seizoen (500+ vlakken "toegenomen").
# Daarom: verwacht aandeel 2026 = aandeel 2025 + mediane stijging van dezelfde soort groen,
# afgekapt op 0..1 (zodat vlakken die al groen waren, zoals wintergroen, niet als "gedaald"
# tellen). Afwijking = werkelijk 2026 - verwacht. Een melding alleen als ExG en NDVI
# allebei dezelfde kant op afwijken.
# Drempel 0,40: de robuuste spreiding (1,4826 x MAD) van de afwijking is 0,33 (ExG) en
# 0,28 (NDVI). 0,40 ligt boven één spreiding van beide. Gevoeligheid op deze werkset
# (afgenomen / toegenomen): 0,30 -> 52 / 70, 0,40 -> 28 / 25, 0,50 -> 16 / 11, 0,60 -> 8 / 0.
#
# Dezelfde drempel geldt voor elk jaarpaar, zodat de aantallen vergelijkbaar zijn. De
# spreiding en gevoeligheid per paar staan in de README.
#
# In gewone woorden: de spreiding zegt hoe ver vlakken "normaal" van de
# verwachting afwijken. Een melding komt alleen als een vlak duidelijk verder
# afwijkt dan normaal. MIN_KLASSE: soorten met minder vlakken krijgen de
# mediane stijging van alle vlakken.

# Namen van de drempels die dit script uit drempels.json gebruikt.
SIGNAAL_NAMEN = ('EXG_DREMPEL', 'NDVI_DREMPEL', 'LAAG_AANDEEL', 'HOOG_AANDEEL', 'MIN_PIXELS',
                 'MIN_DEKKING', 'VERANDERING_DREMPEL', 'MIN_KLASSE')


# Zet de drempels uit drempels.json klaar als gewone namen (EXG_DREMPEL enz.),
# zodat de rest van het script ze kan gebruiken zoals vroeger de vaste getallen.
# MELDING bevat de strengere waarden van de meldingszeef.
def stel_drempels_in(d):
    global D, MELDING
    D = d
    for naam in SIGNAAL_NAMEN:
        globals()[naam] = dr.waarde(d, 'signaal', naam)
    MELDING = dr.waarden(d, 'melding')


# Bij het inladen van het script: de standaardwaarden uit drempels.json.
# main() leest ze opnieuw in als er --drempels of --drempel is meegegeven.
stel_drempels_in(dr.laad(stil=True))

# ID-prefix per jaarpaar, zodat meldingen van verschillende paren niet botsen.
# (Een prefix is de beginletter van het meldingnummer, zoals V-0001.)
PREFIX_VERSCHIL = {(2025, 2026): 'V', (2022, 2023): 'W', (2024, 2026): 'X', (2023, 2024): 'Y'}
# Conditie per jaar en soort (zie README, "Welke luchtfotojaren zijn bladloos of in blad?").
# RGB: vastgesteld op alle bosplantsoen- en heestervlakken (mediane ExG, aandeel groene
# pixels) plus een montage per jaar; eerder alleen op één bomenrij, waardoor 2023 ten
# onrechte bladloos heette. Infrarood: bomenrij en overzichtsbeeld. Alleen voor teksten.
CONDITIE = {
    2022: {'rgb': 'bladloos', 'cir': 'in blad'},
    2023: {'rgb': 'in blad (licht, jong blad)', 'cir': 'in blad'},
    2024: {'rgb': 'donkere opname, blad per plek verschillend', 'cir': 'in blad'},
    2025: {'rgb': 'bladloos', 'cir': 'bladloos'},
    2026: {'rgb': 'in blad', 'cir': 'in blad'},
}
# Voor 2025-2026 blijven label, uitleg en toelichting zoals in de V-meldingen die al in
# het dashboard staan (meldingen_alle_v2.geojson), zodat opnieuw draaien hetzelfde geeft.
OORSPRONKELIJK_PAAR = (2025, 2026)

# De twee soorten meldingen van de gewone stand: (naam op scherm, ernst, uitleg).
TYPEN = {
    'mogelijk_verhard': (
        'Mogelijk verhard of kaal', 'midden',
        'BGT zegt begroeid, maar op de luchtfoto 2026 is weinig groen te zien: '
        'zowel in RGB (ExG) als in infrarood (NDVI) is het aandeel groene pixels laag. '
        'Kan ook komen door schaduw, kale struiken (opname jan-jun) of een verschoven grens.'),
    'groensignaal_tegenstrijdig': (
        'Groensignaal tegenstrijdig', 'info',
        'RGB (ExG) en infrarood (NDVI) zijn het oneens: de ene index ziet duidelijk groen, '
        'de andere nauwelijks. Vaak komt dat door schaduw: in de slagschaduw van gebouwen '
        'zakt ExG weg terwijl NDVI nog vegetatie ziet. Ook kale takken of een bijzondere '
        'kleur kunnen het veroorzaken. Met de hand bekijken.'),
}

# De twee soorten meldingen bij het vergelijken van jaren.
# Ernst van groen_afgenomen: ronde 1 "midden" (was "laag"); sinds ronde 4
# (30-11-2026) "info". Handmatige beoordeling liet zien dat afnames snoei,
# seizoen en schaduw zijn, geen BGT-mutaties: het vlak is nog steeds groen.
# Het blijft een signaal (ID's gelijk), maar telt niet meer als melding.
TYPEN_VERSCHIL = {
    'groen_afgenomen': (
        'Groen afgenomen (experimenteel, seizoensgevoelig)', 'info',
        'Het vlak is in 2026 duidelijk minder groen dan verwacht op basis van 2025 en de '
        'gemiddelde verandering van dezelfde soort groen, in RGB (ExG) en infrarood (NDVI). '
        'Let op: de jaren zijn verschillend in blad opgenomen. In 2025 zijn bomen en heesters '
        'kaal, in 2026 staan ze in blad. Er is per soort groen voor gecorrigeerd, maar de '
        'melding blijft gevoelig voor het seizoen. Mogelijk gerooid, verhard of vervangen. '
        'Andere oorzaken die bij nakijken zijn gezien: bloesem (witte kruinen) in 2026 en '
        'schaduw van bomen die in 2026 in blad staan.'),
    'groen_toegenomen': (
        'Groen toegenomen', 'info',
        'Het vlak is in 2026 duidelijk groener dan verwacht op basis van 2025 en de gemiddelde '
        'verandering van dezelfde soort groen, in RGB (ExG) en infrarood (NDVI). Mogelijk '
        'nieuw aangeplant of ingezaaid. Bij nakijken bleek dit vaak seizoen: bomen die in 2026 '
        'in blad boven het vlak hangen, of lange winterschaduw in 2025. Weinig betrouwbaar.'),
}

STATS_CSV = 'groensignaal_per_vlak.csv'

# Leest de OpenCV-instellingen uit het deel "opencv" van drempels.json (al
# ingelezen in d, inclusief --drempel-aanpassingen) en controleert ze.
# Ontbreekt dat deel, dan staat het schaduwfilter uit. Een fout ingevulde
# waarde geeft een duidelijke foutmelding, in plaats van stilletjes een
# verkeerde instelling te gebruiken.
def lees_drempels(d):
    # kaart_*: instellingen voor de kaartlaag in het dashboard (maak_opencv_laag.py)
    standaard = {'schaduwfilter': False, 'schaduw_v': 60, 'kaart_verandering': 0.1, 'kaart_jaren': [2024, 2026]}
    pad = 'drempels.json'
    if 'opencv' not in d:
        print(f'  geen deel "opencv" in {pad}: schaduwfilter uit.')
        return standaard
    ocv = d['opencv']
    uit = {**standaard, **{k: v for k, v in ocv.items() if not k.startswith('_')}}
    if set(uit) != set(standaard):
        raise SystemExit(f'FOUT: {pad}: onbekende instelling(en) {sorted(set(uit) - set(standaard))} onder "opencv"')
    if not isinstance(uit['schaduwfilter'], bool):
        raise SystemExit(f'FOUT: {pad}: "schaduwfilter" moet true of false zijn')
    # V loopt van 0 (zwart) tot 255 (heel licht). bool telt in Python ook als
    # getal, daarom sluiten we dat apart uit.
    if isinstance(uit['schaduw_v'], bool) or not isinstance(uit['schaduw_v'], int) or not 0 <= uit['schaduw_v'] <= 255:
        raise SystemExit(f'FOUT: {pad}: "schaduw_v" moet een heel getal van 0 t/m 255 zijn')
    return uit


# ---------------------------------------------------------------------------
# Stap 1: download
# ---------------------------------------------------------------------------
# Rekent de rechthoek van het testgebied om van het webkaartstelsel (EPSG:3857)
# naar het Nederlandse stelsel in meters (RD). Nodig omdat we de foto in RD
# opvragen. De randen worden netjes afgerond op hele pixels van 25 cm, zodat
# elk jaar precies hetzelfde pixelraster krijgt en we pixel voor pixel kunnen
# vergelijken.
def rd_grid():
    """Bbox van het testgebied (EPSG:3857) als RD-bbox, naar buiten afgerond op het pixelraster."""
    if GEBIED is not None:
        return GEBIED['grid']
    tr = Transformer.from_crs(3857, 28992, always_xy=True)
    x0, y0, x1, y1 = BBOX_3857
    # randen verdichten, zodat de RD-omhullende het hele gebied bevat
    # (Een rechte rand in het ene stelsel is in het andere een tikje gebogen.
    # Door 101 punten per rand om te rekenen in plaats van alleen de 4 hoeken,
    # valt er zeker niets buiten de boot.)
    t = np.linspace(0, 1, 101)
    xs = np.concatenate([x0 + (x1 - x0) * t, np.full_like(t, x1), x1 - (x1 - x0) * t, np.full_like(t, x0)])
    ys = np.concatenate([np.full_like(t, y0), y0 + (y1 - y0) * t, np.full_like(t, y1), y1 - (y1 - y0) * t])
    ex, ey = tr.transform(xs, ys)
    r = RESOLUTIE_M
    # Naar buiten afronden (floor = omlaag, ceil = omhoog), zodat het hele
    # gebied erin past.
    minx, miny = math.floor(min(ex) / r) * r, math.floor(min(ey) / r) * r
    maxx, maxy = math.ceil(max(ex) / r) * r, math.ceil(max(ey) / r) * r
    return minx, miny, maxx, maxy, round((maxx - minx) / r), round((maxy - miny) / r)


# Bouwt het webadres om bij PDOK één stuk luchtfoto op te vragen: welk gebied,
# welke laag (jaar en soort foto), hoeveel pixels breed en hoog.
def getmap_url(b, bbox, breedte, hoogte):
    params = {
        'SERVICE': 'WMS', 'VERSION': '1.3.0', 'REQUEST': 'GetMap',
        'LAYERS': b['laag'], 'STYLES': '', 'CRS': CRS,
        # EPSG:28992 heeft as-volgorde x (oost), y (noord), ook in WMS 1.3.0
        'BBOX': ','.join(f'{v:.2f}' for v in bbox),
        'WIDTH': str(breedte), 'HEIGHT': str(hoogte), 'FORMAT': 'image/jpeg',
    }
    return b['url'] + '?' + urllib.parse.urlencode(params, safe=':,')


# Downloadt één plaatje van internet. Lukt het niet, dan probeert het nog een
# paar keer, met steeds iets langer wachten ertussen. Internet of de server
# kan namelijk even haperen; zonder opnieuw proberen zou het hele script stoppen.
def haal(url, pogingen=3):
    laatste = None
    for poging in range(pogingen):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'bgt-groensignaal/1.0'})
            # Maximaal 120 seconden wachten op antwoord. Waarom deze waarde: navragen.
            with urllib.request.urlopen(req, timeout=120) as r:
                inhoud, ctype = r.read(), r.headers.get('Content-Type', '')
            if not ctype.startswith('image/'):
                # WMS geeft fouten als XML (ServiceException) met status 200
                # (Dus: de server zegt "gelukt", maar stuurt een foutbericht in
                # plaats van een plaatje. Dat vangen we hier zelf af.)
                raise RuntimeError(f'geen afbeelding maar {ctype}: {inhoud[:300]!r}')
            return inhoud
        except Exception as e:  # noqa: BLE001 - alles opnieuw proberen, daarna echt falen
            laatste = e
            # Wachten: 2 seconden, dan 4, dan 6.
            time.sleep(2 * (poging + 1))
    raise RuntimeError(f'download mislukt na {pogingen} pogingen: {url}\n  {laatste}')


# Haalt de complete luchtfoto van het testgebied op en slaat die op als
# GeoTIFF (een fotobestand waarin ook staat waar op aarde het ligt).
# Het gebied is te groot voor één verzoek, dus het knipt het op in tegels,
# haalt die één voor één op en plakt ze weer aan elkaar.
# Staat de foto al op de computer, dan wordt die opnieuw gebruikt. Dat scheelt
# tijd en zorgt dat je bij opnieuw draaien precies dezelfde foto gebruikt.
def download(soort, map_data, jaar=JAAR):
    """Haal een luchtfoto op als GeoTIFF. Geeft (pad, info). Bestaat het bestand al, dan hergebruiken."""
    b = bron(soort, jaar)
    if GEBIED is not None:
        return download_tegels(b, soort, map_data, jaar)
    pad = Path(map_data) / b['bestand']
    info_pad = pad.with_suffix('.json')
    if pad.exists():
        info = json.loads(info_pad.read_text(encoding='utf-8')) if info_pad.exists() else {}
        print(f'  {soort} {jaar}: bestaat al, hergebruikt: {pad}')
        return pad, info
    minx, miny, maxx, maxy, w, h = rd_grid()
    r = RESOLUTIE_M
    # Een lege foto (alle pixels 0 = zwart) met 3 banden, die we tegel voor
    # tegel gaan vullen.
    data = np.zeros((3, h, w), dtype=np.uint8)
    urls = []
    # Hoeveel tegels er nodig zijn in de breedte (nx) en de hoogte (ny).
    nx, ny = math.ceil(w / MAX_PX), math.ceil(h / MAX_PX)
    print(f'  {soort} {jaar}: {w} x {h} px in {nx * ny} verzoeken ({b["laag"]}) ...')
    for iy in range(ny):
        for ix in range(nx):
            # Linkerbovenhoek van deze tegel (in pixels) en de grootte ervan.
            # De laatste tegel in een rij of kolom kan kleiner zijn.
            c0, r0 = ix * MAX_PX, iy * MAX_PX
            cw, rh = min(MAX_PX, w - c0), min(MAX_PX, h - r0)
            # rij 0 is de noordrand
            # (In een foto begint rij 0 bovenaan, op de kaart is boven het noorden.
            # Daarom tellen we de y-waarde vanaf de bovenrand naar beneden.)
            tb = (minx + c0 * r, maxy - (r0 + rh) * r, minx + (c0 + cw) * r, maxy - r0 * r)
            url = getmap_url(b, tb, cw, rh)
            urls.append(url)
            with MemoryFile(haal(url)) as mf, mf.open() as ds:
                blok = ds.read()
            # Controle: heeft PDOK een plaatje van de gevraagde grootte gestuurd?
            if blok.shape != (3, rh, cw):
                raise RuntimeError(f'onverwachte vorm {blok.shape} voor {url}')
            # De tegel op de juiste plek in de grote foto zetten.
            data[:, r0:r0 + rh, c0:c0 + cw] = blok
    # Is alles nog zwart, dan is er niets binnengekomen; dat is een fout.
    if data.max() == 0:
        raise RuntimeError(f'{soort} {jaar}: alle pixels zijn 0, de download is leeg')
    pad.parent.mkdir(parents=True, exist_ok=True)
    # Opslaan als GeoTIFF, met de plek op aarde erbij en ingepakt (deflate)
    # zodat het bestand kleiner wordt.
    with rasterio.open(pad, 'w', driver='GTiff', width=w, height=h, count=3, dtype='uint8',
                       crs=CRS, transform=from_origin(minx, maxy, r, r),
                       compress='deflate', tiled=True, photometric='RGB') as ds:
        ds.write(data)
    # Naast de foto een klein bestand met de herkomst: welke laag, welk gebied,
    # wanneer gedownload en met welke webadressen. Zo kan iemand het controleren.
    info = {
        'service': b['url'], 'laag': b['laag'], 'crs': CRS,
        'bbox_rd': [minx, miny, maxx, maxy], 'resolutie_m': r, 'pixels': [w, h],
        'formaat_bron': 'image/jpeg (WMS GetMap), samengevoegd tot GeoTIFF',
        'opnameperiode_metadata': ' t/m '.join(OPNAME[jaar][soort][0]),
        'metadata_uuid': OPNAME[jaar][soort][1],
        'gedownload_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'getmap_urls': urls,
    }
    info_pad.write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'  {soort} {jaar}: opgeslagen: {pad} ({pad.stat().st_size / 1e6:.1f} MB)')
    return pad, info


# Meetronde gemeente: dezelfde WMS-verzoeken als download(), maar elk verzoek
# wordt een eigen GeoTIFF-tegel (map tegels_<laag>_<soort>/) en een .vrt voegt ze
# samen. Tegels zonder BGT-vlak worden overgeslagen (in de .vrt zijn ze 0, net
# als lege pixels). Een al opgehaalde tegel wordt hergebruikt, zodat een
# afgebroken download verder kan.
def download_tegels(b, soort, map_data, jaar):
    pad = Path(map_data) / b['bestand'].replace('.tif', '.vrt')
    info_pad = pad.with_suffix('.json')
    if pad.exists():
        info = json.loads(info_pad.read_text(encoding='utf-8')) if info_pad.exists() else {}
        print(f'  {soort} {jaar}: bestaat al, hergebruikt: {pad}')
        return pad, info
    minx, miny, maxx, maxy, w, h = rd_grid()
    r = RESOLUTIE_M
    map_tegels = pad.parent / f'tegels_{pad.stem}'
    map_tegels.mkdir(parents=True, exist_ok=True)
    nx, ny = math.ceil(w / MAX_PX), math.ceil(h / MAX_PX)
    urls, bronnen, overgeslagen, max_mb, iets = [], {1: [], 2: [], 3: []}, 0, 0.0, False
    print(f'  {soort} {jaar}: {w} x {h} px, {nx * ny} tegels van max. {MAX_PX} px ({b["laag"]}) ...')
    for iy in range(ny):
        for ix in range(nx):
            c0, r0 = ix * MAX_PX, iy * MAX_PX
            cw, rh = min(MAX_PX, w - c0), min(MAX_PX, h - r0)
            tb = (minx + c0 * r, maxy - (r0 + rh) * r, minx + (c0 + cw) * r, maxy - r0 * r)
            if not len(GEBIED['vlakken'].query(box(*tb))):
                overgeslagen += 1
                continue
            tegel = map_tegels / f't_{iy:03d}_{ix:03d}.tif'
            url = getmap_url(b, tb, cw, rh)
            urls.append(url)
            if not tegel.exists():
                with MemoryFile(haal(url)) as mf, mf.open() as ds:
                    blok = ds.read()
                if blok.shape != (3, rh, cw):
                    raise RuntimeError(f'onverwachte vorm {blok.shape} voor {url}')
                tijdelijk = tegel.with_suffix('.tmp')
                with rasterio.open(tijdelijk, 'w', driver='GTiff', width=cw, height=rh, count=3, dtype='uint8',
                                   crs=CRS, transform=from_origin(tb[0], tb[3], r, r),
                                   compress='deflate', tiled=True, photometric='RGB') as ds:
                    ds.write(blok)
                tijdelijk.replace(tegel)
                iets = iets or blok.max() > 0
            else:
                iets = True
            mb = tegel.stat().st_size / 1e6
            if mb >= 100:
                raise RuntimeError(f'{tegel} is {mb:.0f} MB; maak MAX_PX kleiner')
            max_mb = max(max_mb, mb)
            for band in bronnen:
                bronnen[band].append(
                    f'<SimpleSource><SourceFilename relativeToVRT="1">{map_tegels.name}/{tegel.name}</SourceFilename>'
                    f'<SourceBand>{band}</SourceBand><SrcRect xOff="0" yOff="0" xSize="{cw}" ySize="{rh}"/>'
                    f'<DstRect xOff="{c0}" yOff="{r0}" xSize="{cw}" ySize="{rh}"/></SimpleSource>')
    if not iets:
        raise RuntimeError(f'{soort} {jaar}: alle pixels zijn 0, de download is leeg')
    kleur = {1: 'Red', 2: 'Green', 3: 'Blue'}
    banden = ''.join(f'<VRTRasterBand dataType="Byte" band="{k}"><ColorInterp>{kleur[k]}</ColorInterp>'
                     + ''.join(v) + '</VRTRasterBand>' for k, v in bronnen.items())
    srs = rasterio.crs.CRS.from_string(CRS).to_wkt()
    pad.write_text(f'<VRTDataset rasterXSize="{w}" rasterYSize="{h}"><SRS>{html.escape(srs)}</SRS>'
                   f'<GeoTransform>{minx!r}, {r!r}, 0, {maxy!r}, 0, {-r!r}</GeoTransform>{banden}</VRTDataset>',
                   encoding='utf-8')
    info = {
        'service': b['url'], 'laag': b['laag'], 'crs': CRS,
        'bbox_rd': [minx, miny, maxx, maxy], 'resolutie_m': r, 'pixels': [w, h],
        'formaat_bron': 'image/jpeg (WMS GetMap), per verzoek een GeoTIFF-tegel, samengevoegd met een .vrt',
        'tegels': len(urls), 'tegels_overgeslagen_geen_vlak': overgeslagen, 'grootste_tegel_mb': round(max_mb, 1),
        'gebied': GEBIED['naam'],
        'opnameperiode_metadata': ' t/m '.join(OPNAME[jaar][soort][0]),
        'metadata_uuid': OPNAME[jaar][soort][1],
        'gedownload_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'getmap_urls': urls,
    }
    info_pad.write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'  {soort} {jaar}: {len(urls)} tegels ({overgeslagen} overgeslagen, grootste {max_mb:.1f} MB) -> {pad}')
    return pad, info


# ---------------------------------------------------------------------------
# Stap 2: indexen per vlak
# ---------------------------------------------------------------------------
# Berekent per pixel de ExG ("hoe groen is de kleur") uit een kleurenfoto.
# Eerst wordt elke kleur gedeeld door de som van rood + groen + blauw. Zo telt
# alleen de verhouding tussen de kleuren en niet hoe licht of donker de pixel
# is. Daardoor heeft schaduw minder invloed.
def exg(blok):
    rgb = blok.astype(np.float32)
    som = rgb.sum(axis=0)
    # Een helemaal zwarte pixel (som 0) kunnen we niet delen; die maken we
    # "leeg" (nan = geen getal), zodat hij niet meetelt.
    som[som == 0] = np.nan
    r, g, b = rgb / som
    return 2 * g - r - b


# Berekent per pixel de NDVI uit een infraroodfoto: (infrarood - rood) gedeeld
# door (infrarood + rood). Planten geven een hoge waarde, stenen en asfalt een lage.
def ndvi(blok):
    nir, rood = blok[CIR_NIR].astype(np.float32), blok[CIR_ROOD].astype(np.float32)
    noemer = nir + rood
    # Delen door 0 voorkomen: zulke pixels tellen niet mee.
    noemer[noemer == 0] = np.nan
    return (nir - rood) / noemer


# Vat alle pixelwaarden van één vlak samen in drie getallen: gemiddelde,
# mediaan en het aandeel pixels boven de drempel (het deel dat "groen" is).
# Dat aandeel gebruiken we later voor de meldingen.
def samenvatting(waarden, drempel):
    w = waarden[np.isfinite(waarden)]
    if w.size == 0:
        return None, None, None
    return float(w.mean()), float(np.median(w)), float((w > drempel).mean())


# Pakt uit de foto alleen de pixels die binnen één BGT-vlak liggen.
# Eerst lezen we alleen het rechthoekje rond het vlak (sneller dan de hele foto).
# Daarna maken we een masker: een laag van ja/nee per pixel die zegt of de
# pixel binnen het vlak valt. Een pixel telt mee als zijn middelpunt erin ligt.
def pixels_in(ds, geom):
    """Pixels (3, n) waarvan het middelpunt binnen het vlak valt."""
    win = from_bounds(*geom.bounds, transform=ds.transform)
    win = win.round_offsets(op='floor').round_lengths(op='ceil')
    # Niet buiten de foto lezen (bij vlakken op de rand van het gebied).
    win = win.intersection(Window(0, 0, ds.width, ds.height))
    blok = ds.read(window=win)
    # geometry_mask geeft "True" voor pixels BUITEN het vlak; met ~ draaien
    # we dat om, zodat "binnen" True is.
    binnen = ~geometry_mask([mapping(geom)], out_shape=blok.shape[1:],
                            transform=ds.window_transform(win), all_touched=False)
    return blok[:, binnen]


# Hetzelfde als pixels_in, maar dan voor een groenmasker in plaats van de foto.
# Het masker is al vooraf over de hele foto gemaakt (zie bereken). Hier knippen
# we er precies hetzelfde rechthoekje uit als pixels_in uit de foto knipt, en
# houden we alleen de pixels binnen het vlak over. Zo tellen ExG, NDVI en
# OpenCV per vlak precies dezelfde pixels.
def masker_in(masker, ds, geom):
    """Waarden (n,) van een masker over de hele foto, voor de pixels binnen het vlak."""
    win = from_bounds(*geom.bounds, transform=ds.transform)
    win = win.round_offsets(op='floor').round_lengths(op='ceil')
    win = win.intersection(Window(0, 0, ds.width, ds.height))
    rijen, kolommen = win.toslices()
    stuk = masker[rijen, kolommen]
    binnen = ~geometry_mask([mapping(geom)], out_shape=stuk.shape,
                            transform=ds.window_transform(win), all_touched=False)
    return stuk[binnen]


# Rekent voor elk BGT-vlak de groenwaarden uit (ExG en, als er een
# infraroodfoto is, NDVI). Geeft een tabel terug met één rij per vlak.
# Met ocv=True komt er ook het aandeel OpenCV-groen bij (methode van DMG).
# Met licht (een lichtmasker over de hele foto, zie maak_lichtmasker) telt
# OpenCV alleen de pixels die niet in de schaduw liggen.
# Aan het eind controleert het of de infraroodbanden in de goede volgorde staan.
def bereken(features, rgb_pad, cir_pad, ocv=False, licht=None):
    # De vlakken staan in graden; de foto in meters (RD). Om ze op elkaar te
    # leggen moeten ze in hetzelfde stelsel staan.
    naar_rd = Transformer.from_crs(4326, 28992, always_xy=True)
    rgb = rasterio.open(rgb_pad)
    cir = rasterio.open(cir_pad) if cir_pad else None
    # OpenCV-groenmasker één keer over de héle kleurenfoto maken. Per vlak
    # zou niet goed gaan: het ruisfilter kijkt naar buurpixels, ook net
    # buiten het vlak. OpenCV wordt alleen ingeladen als het nodig is, zodat
    # het script zonder --opencv ook werkt als OpenCV niet is geïnstalleerd.
    ocv_masker = None
    if ocv and GEBIED is not None:
        ocv_masker = 'per vlak'      # meetronde gemeente: zie groen_per_vlak
    elif ocv:
        from groen_opencv import maak_groenmasker
        ocv_masker = maak_groenmasker(rgb.read())
    rijen = []
    controle = []
    # Voor elk BGT-vlak: zet het om naar meters, pak de pixels erbinnen en
    # bereken hoe groen het is.
    for f in features:
        p = f['properties']
        g = shapely.transform(shape(f['geometry']),
                              lambda c: np.column_stack(naar_rd.transform(c[:, 0], c[:, 1])))
        px = pixels_in(rgb, g)
        # "dekking" = welk deel van het vlak echt op de foto staat. Bij vlakken
        # die buiten het testgebied doorlopen is dat minder dan 100%.
        rij = {'lokaal_id': p.get('lokaal_id'), 'klasse': klasse_van(p),
               'oppervlakte_m2': round(g.area, 2), 'n_pixels': int(px.shape[1]),
               'dekking': px.shape[1] * RESOLUTIE_M ** 2 / g.area if g.area > 0 else 0.0}
        rij['exg_gem'], rij['exg_med'], rij['exg_aandeel'] = samenvatting(exg(px[:, None, :])[0], EXG_DREMPEL)
        if cir is not None:
            pc = pixels_in(cir, g)
            # Optellen van de infrarood- en roodwaarden, voor de bandcontrole hieronder.
            controle.append(pc[[CIR_NIR, CIR_ROOD]].astype(np.float64).sum(axis=1))
            rij['ndvi_gem'], rij['ndvi_med'], rij['ndvi_aandeel'] = samenvatting(ndvi(pc[:, None, :])[0], NDVI_DREMPEL)
        if ocv_masker is not None:
            # Aandeel pixels in het vlak dat OpenCV groen vindt (0 = niets, 1 = alles).
            # Zonder pixels (vlak buiten de foto) blijft het leeg.
            m = groen_per_vlak(rgb, g) if GEBIED is not None else masker_in(ocv_masker, rgb, g)
            if licht is not None:
                # Schaduwfilter: alleen pixels die in beide jaren licht zijn.
                # We noteren ook welk deel van het vlak daardoor is weggelaten,
                # zodat je ziet hoeveel van het vlak nog echt meetelt.
                lv = licht_per_vlak(licht, rgb, g) if GEBIED is not None else masker_in(licht, rgb, g)
                rij['ocv_schaduw'] = float(1 - lv.mean()) if lv.size else None
                m = m[lv]
            rij['ocv_aandeel'] = float(m.mean()) if m.size else None
        rijen.append(rij)
    rgb.close()
    if cir is not None:
        cir.close()
        # Bandcontrole: in groenvlakken moet infrarood gemiddeld hoger zijn dan
        # rood. Is dat niet zo, dan zijn de banden waarschijnlijk verwisseld en
        # klopt de NDVI niet. Dan stoppen we liever dan foute meldingen te maken.
        nir_som, rood_som = np.sum(controle, axis=0)
        if nir_som <= rood_som:
            raise RuntimeError('CIR-bandcontrole mislukt: band NIR is binnen de groenvlakken niet hoger '
                               'dan band rood. Controleer CIR_NIR/CIR_ROOD.')
    return rijen


# ---------------------------------------------------------------------------
# Stap 3: meldingen
# ---------------------------------------------------------------------------
# Zet een getal om naar tekst met een vast aantal cijfers achter de komma,
# of een streepje als er geen getal is. Voor de toelichtingen.
def fmt(v, d=2):
    return '-' if v is None else f'{v:.{d}f}'


# Beslist voor één vlak of er een melding komt, en zo ja welke.
# Te kleine vlakken of vlakken die maar half op de foto staan slaan we over,
# want daar is de meting niet betrouwbaar.
# m = de drempels om mee te beoordelen. Zonder m: de signaaldrempels (ruime
# zeef). Met m = MELDING: de strengere meldingsdrempels (strenge zeef).
def beoordeel(rij, met_cir, m=None):
    """Geeft een meldingstype of None. Alleen met genoeg pixels en genoeg dekking."""
    m = m or {'LAAG_AANDEEL': LAAG_AANDEEL, 'HOOG_AANDEEL': HOOG_AANDEEL,
              'MIN_PIXELS': MIN_PIXELS, 'MIN_DEKKING': MIN_DEKKING}
    laag, hoog = m['LAAG_AANDEEL'], m['HOOG_AANDEEL']
    if rij['n_pixels'] < m['MIN_PIXELS'] or rij['dekking'] < m['MIN_DEKKING'] or rij['exg_aandeel'] is None:
        return None
    e = rij['exg_aandeel']
    # Zonder infraroodfoto kijken we alleen naar de kleurenfoto.
    if not met_cir:
        return 'mogelijk_verhard' if e < laag else None
    n = rij['ndvi_aandeel']
    if n is None:
        return None
    # Beide metingen zien weinig groen: misschien is het vlak verhard of kaal.
    # We eisen dat ze het allebei zeggen, zodat één verkeerde meting geen
    # melding geeft.
    if e < laag and n < laag:
        return 'mogelijk_verhard'
    # De ene meting ziet veel groen, de andere bijna niets: dat is vreemd en
    # moet iemand met de hand bekijken (vaak schaduw).
    if (e >= hoog and n < laag) or (n >= hoog and e < laag):
        return 'groensignaal_tegenstrijdig'
    return None


# Strenge zeef voor een groensignaal: geeft (haalt de meldingsdrempels ja/nee,
# reden in gewone woorden). Het signaal haalt de zeef als dezelfde beoordeling
# met de strengere meldingsdrempels nog steeds hetzelfde type oplevert.
# Ronde 4: is het vlak in de BGT groen? Begroeid terreindeel (de werkset) met
# status "bestaand" en een fysiek_voorkomen uit drempels.json
# (mogelijk_verhard.bgt_groen_klassen). Alleen dan kan "mogelijk verhard of
# kaal" een melding zijn: we zoeken "BGT zegt groen, foto zegt niet groen".
def bgt_groen(p):
    return (p or {}).get('status') == 'bestaand' and \
        (p or {}).get('fysiek_voorkomen') in dr.waarde(D, 'mogelijk_verhard', 'bgt_groen_klassen')


def zeef_groen(rij, typ, met_cir, p=None):
    m = MELDING
    ok = beoordeel(rij, met_cir, m) == typ
    # Mogelijk verhard: alleen een melding als de BGT zegt dat het vlak groen is.
    # Het signaal blijft in het bestand (ID gelijk), maar haalt de zeef dan niet.
    if typ == 'mogelijk_verhard' and p is not None and not bgt_groen(p):
        return False, (f"BGT-klasse fysiek_voorkomen = {p.get('fysiek_voorkomen')!r}, status = {p.get('status')!r}: "
                       'telt in de BGT niet als groen (zie mogelijk_verhard.bgt_groen_klassen in drempels.json).')
    if rij['n_pixels'] < m['MIN_PIXELS']:
        return ok, f"{rij['n_pixels']} pixels, minder dan de meldingsdrempel MIN_PIXELS = {m['MIN_PIXELS']}."
    if rij['dekking'] < m['MIN_DEKKING']:
        return ok, f"{min(rij['dekking'], 1):.0%} van het vlak op de foto, minder dan MIN_DEKKING = {m['MIN_DEKKING']:.0%}."
    e = f"{rij['exg_aandeel']:.0%}"
    n = '-' if rij.get('ndvi_aandeel') is None else f"{rij['ndvi_aandeel']:.0%}"
    if typ == 'mogelijk_verhard':
        eis = f"beide onder LAAG_AANDEEL = {m['LAAG_AANDEEL']:.0%}"
    else:
        eis = (f"de ene minstens HOOG_AANDEEL = {m['HOOG_AANDEEL']:.0%} en de andere onder "
               f"LAAG_AANDEEL = {m['LAAG_AANDEEL']:.0%}")
    return ok, (f"Groene pixels ExG {e}, NDVI {n}; voor een melding: {eis}. "
                f"{'Gehaald' if ok else 'Niet gehaald'}."
                + (' BGT-klasse is groen.' if typ == 'mogelijk_verhard' and p is not None else ''))


# Ronde 4, alleen informatie: was het vlak in het eerdere jaar (drempels.json,
# mogelijk_verhard.eerder_jaar) nog wel groen volgens ExG én NDVI? Met de
# bestaande signaaldrempels: "ja" als beide minstens HOOG_AANDEEL groen zien,
# "nee" als beide onder LAAG_AANDEEL liggen, anders "onduidelijk".
# Telt niet mee voor de melding.
def eerder_groen(rij_eerder, jaar):
    if rij_eerder is None:
        return {'eerder_groen': 'geen waarde', 'eerder_groen_jaar': jaar,
                'eerder_groen_reden': f'Geen luchtfoto van {jaar} gebruikt.'}
    e, n = rij_eerder.get('exg_aandeel'), rij_eerder.get('ndvi_aandeel')
    if e is None or n is None or rij_eerder['n_pixels'] < MIN_PIXELS:
        return {'eerder_groen': 'geen waarde', 'eerder_groen_jaar': jaar,
                'eerder_groen_reden': f'Geen bruikbare ExG/NDVI-waarde in {jaar}.'}
    if e >= HOOG_AANDEEL and n >= HOOG_AANDEEL:
        oordeel = 'ja'
    elif e < LAAG_AANDEEL and n < LAAG_AANDEEL:
        oordeel = 'nee'
    else:
        oordeel = 'onduidelijk'
    return {'eerder_groen': oordeel, 'eerder_groen_jaar': jaar,
            'eerder_groen_reden': (f'In {jaar}: groene pixels ExG {e:.0%}, NDVI {n:.0%}. "ja" = beide minstens '
                                   f'{HOOG_AANDEEL:.0%} (HOOG_AANDEEL), "nee" = beide onder {LAAG_AANDEEL:.0%} '
                                   '(LAAG_AANDEEL), anders "onduidelijk". Alleen informatie.')}


# Maakt de uitlegtekst bij een melding, met de gemeten getallen erin.
# Zo kan iemand in het dashboard zien wáárom het vlak een melding kreeg.
def toelichting(rij, met_cir):
    t = (f"ExG: {rij['exg_aandeel'] * 100:.0f}% groene pixels (> {EXG_DREMPEL}), "
         f"gemiddeld {fmt(rij['exg_gem'], 3)}, mediaan {fmt(rij['exg_med'], 3)}.")
    if met_cir:
        t += (f" NDVI: {rij['ndvi_aandeel'] * 100:.0f}% groene pixels (> {NDVI_DREMPEL}), "
              f"gemiddeld {fmt(rij['ndvi_gem'])}, mediaan {fmt(rij['ndvi_med'])}.")
    return t + f" {rij['n_pixels']} pixels van {RESOLUTIE_M} m, {min(rij['dekking'], 1) * 100:.0f}% van het vlak op de foto."


# Haalt uit de registratiedatum van een vlak alleen het jaar. Geeft niets
# terug als de datum leeg of onleesbaar is, in plaats van te crashen.
def registratiejaar(p):
    if leeg(p.get('tijdstip_registratie')):
        return None
    try:
        return datetime.fromisoformat(p['tijdstip_registratie'].replace('Z', '+00:00')).year
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# OpenCV-oordeel (ronde 3, beta). Ziet OpenCV hetzelfde als ExG en NDVI?
# Met dezelfde drempels uit drempels.json (deel "signaal", de drempels waarmee
# het signaal is ontstaan). Alleen extra informatie: het verandert niets aan
# het signaal of aan telt_als_melding. Geeft (oordeel, reden).
#   "bevestigd"      OpenCV ziet dezelfde richting
#   "oneens"         OpenCV ziet dat niet
#   "geen waarde"    geen OpenCV-waarde (zonder --opencv, of vlak helemaal in schaduw)
#   tegenstrijdig:   "eens met ExG", "eens met NDVI" of "geen van beide"
# ---------------------------------------------------------------------------
def ocv_oordeel_groen(rij, typ):
    if rij.get('ocv_aandeel') is None:
        return 'geen waarde', ('Geen OpenCV-waarde voor dit vlak.' if 'ocv_aandeel' in rij
                               else 'Geen OpenCV-waarde: gedraaid zonder --opencv.')
    o, laag, hoog = rij['ocv_aandeel'], LAAG_AANDEEL, HOOG_AANDEEL
    if typ == 'mogelijk_verhard':
        ok = o < laag
        return ('bevestigd' if ok else 'oneens'), (
            f'OpenCV-groen {JAAR}: {o:.0%}. ExG en NDVI zien minder dan {laag:.0%} groen (LAAG_AANDEEL); '
            f"OpenCV {'ook' if ok else 'niet'}.")
    # Tegenstrijdig: de ene index ziet duidelijk groen, de andere bijna niets.
    # Met welke van de twee is OpenCV het eens?
    kant = lambda v: 'groen' if v >= hoog else 'weinig groen' if v < laag else 'ertussenin'
    k, ke, kn = kant(o), kant(rij['exg_aandeel']), kant(rij['ndvi_aandeel'])
    oordeel = 'eens met ExG' if k == ke else 'eens met NDVI' if k == kn else 'geen van beide'
    return oordeel, (f"OpenCV-groen {JAAR}: {o:.0%} ({k}); ExG {rij['exg_aandeel']:.0%} ({ke}), "
                     f"NDVI {rij['ndvi_aandeel']:.0%} ({kn}). Grenzen: < {laag:.0%} weinig, ≥ {hoog:.0%} groen.")


def ocv_oordeel_verschil(rij, typ, jaar_oud, jaar_nieuw):
    if 'ocv_afwijking' not in rij:
        return 'geen waarde', 'Geen OpenCV-waarde: gedraaid zonder --opencv.'
    a = rij['ocv_afwijking']
    if a is None:
        return 'geen waarde', 'Geen OpenCV-waarde voor dit vlak in een van beide jaren (bijv. helemaal schaduw).'
    grens = VERANDERING_DREMPEL
    ok = a <= -grens if typ == 'groen_afgenomen' else a >= grens
    richting = 'minder' if typ == 'groen_afgenomen' else 'meer'
    return ('bevestigd' if ok else 'oneens'), (
        f"OpenCV-groen {rij[f'ocv_aandeel_{jaar_oud}']:.0%} ({jaar_oud}) -> {rij[f'ocv_aandeel_{jaar_nieuw}']:.0%} "
        f"({jaar_nieuw}), verwacht {rij[f'ocv_aandeel_verwacht_{jaar_nieuw}']:.0%}, afwijking {a * 100:+.0f} pp. "
        f'ExG en NDVI zien minstens {grens * 100:.0f} pp {richting} groen dan verwacht (VERANDERING_DREMPEL, '
        f"zelfde correctie per soort groen); OpenCV {'ook' if ok else 'niet'}.")


# Zet een lijst meldingen om naar een compleet bestand in precies hetzelfde
# formaat als meldingen.geojson van maak_meldingen.py. Dat is nodig zodat het
# dashboard alle meldingen op dezelfde manier kan tonen en voeg_samen.py ze
# kan samenvoegen. Ook komt er metadata bij: welke data, drempels, foto's en
# softwareversies zijn gebruikt.
def collectie(bron_pad, meldingen, typen, prefix, drempels, infos, let_op):
    """FeatureCollection in het formaat van meldingen.geojson.

    meldingen: lijst van (type, bron-feature, toelichting, oppervlakte_m2, haalt
    meldingsdrempels, reden). Volgorde en nummering: type (volgorde van `typen`),
    dan lokaal_id; ID = prefix + volgnummer.
    """
    bron_pad = Path(bron_pad)
    raw = bron_pad.read_bytes()
    n_objecten = len(json.loads(raw)['features'])
    # Vaste volgorde, zodat dezelfde melding bij opnieuw draaien hetzelfde nummer krijgt.
    volgorde = {t: n for n, t in enumerate(typen)}
    meldingen = sorted(meldingen, key=lambda m: (volgorde[m[0]], str(m[1]['properties'].get('lokaal_id'))))
    uit = []
    # extra: optioneel een tabel met extra velden (bijv. eerder_groen, ronde 4)
    for n, (typ, f, tekst, opp, zeef, reden, ocv_oordeel, ocv_reden, *extra) in enumerate(meldingen, 1):
        p = f['properties']
        uit.append({
            'type': 'Feature',
            'geometry': mapping(afronden(shape(f['geometry']))),
            'properties': {
                'id': f'{prefix}-{n:04d}',
                'type': typ,
                'ernst': typen[typ][1],
                'toelichting': tekst,
                'lokaal_id': p.get('lokaal_id'),
                'bronhouder': p.get('bronhouder'),
                'fysiek_voorkomen': p.get('fysiek_voorkomen'),
                'plus_fysiek_voorkomen': p.get('plus_fysiek_voorkomen'),
                'registratiejaar': registratiejaar(p),
                'oppervlakte_m2': opp,
                # Nieuw (ronde 1): haalt dit signaal de strenge meldingsdrempels?
                # Of het echt als melding telt, bepaalt voeg_samen.py met de score per vlak.
                'haalt_meldingsdrempels': zeef,
                'reden_drempels': reden,
                # Ronde 3: ziet OpenCV hetzelfde? Alleen informatie, telt niet mee.
                'opencv_oordeel': ocv_oordeel,
                'opencv_reden': ocv_reden,
                **(extra[0] if extra else {}),
            },
        })
    telling = collections.Counter(f['properties']['type'] for f in uit)
    return {
        'type': 'FeatureCollection',
        'metadata': {
            'bronbestand': bron_pad.name,
            # Vingerafdruk van de BGT-data. voeg_samen.py controleert hiermee
            # of alle meldingenbestanden van dezelfde data komen.
            'sha256_bronbestand': hashlib.sha256(raw).hexdigest(),
            'aantal_objecten': n_objecten,
            'gegenereerd_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
            # klein_vlak_m2 en overlap_m2 staan erbij omdat het dashboard ze toont
            'drempels': {'klein_vlak_m2': dr.waarde(D, 'signaal', 'KLEIN_M2'),
                         'overlap_m2': dr.waarde(D, 'signaal', 'OVERLAP_M2'), **drempels},
            'drempels_melding': MELDING,
            'bbox_epsg3857': GEBIED['bbox_epsg3857'] if GEBIED is not None else list(BBOX_3857),
            **({'gebied': GEBIED['naam']} if GEBIED is not None else {}),
            'luchtfoto': infos,
            'software': {'shapely': shapely.__version__, 'rasterio': rasterio.__version__,
                         'GDAL': rasterio.__gdal_version__, 'numpy': np.__version__},
            'let_op': let_op,
            'typen': {t: {'label': v[0], 'ernst': v[1], 'uitleg': v[2]} for t, v in typen.items()},
            'aantal_per_type': {t: telling.get(t, 0) for t in typen},
        },
        'features': uit,
    }


# Maakt de meldingen van de gewone stand (één jaar): voor elk vlak beoordelen,
# de vlakken met een melding verzamelen en er een bestand van maken.
# ---------------------------------------------------------------------------
# AHN-proef (ronde 5): staat er iets met hoogte op een vlak "mogelijk verhard"?
# Struiken of donker groen lijken op de foto soms niet groen, maar hebben wel
# hoogte. nDSM = DSM - DTM = hoogte boven de grond. Alleen informatie (veld
# ahn_oordeel); telt niet mee voor de melding. Bestanden: download_ahn.py.
# Ronde 6: besloten dat AHN informatie voor de beoordelaar blijft en geen
# filter wordt (de proef filterde 2 terechte en maar 1 foute melding weg).
# De berekening blijft staan, zodat hij later opnieuw te toetsen is.
# ---------------------------------------------------------------------------
AHN_GEEN = 1e30      # AHN gebruikt 3,4e38 voor "geen meting"


# Leest DSM en DTM en maakt de nDSM. Geeft None als de AHN-bestanden ontbreken;
# dan krijgen de signalen ahn_oordeel "geen data".
# map_ahn (AHN6-proef): andere AHN-map, bijv. data/ahn6; standaard <data>/ahn.
def laad_ahn(map_data, map_ahn=None):
    map_ahn = Path(map_ahn) if map_ahn else Path(map_data) / 'ahn'
    info_pad = map_ahn / 'ahn_info.json'
    # Ronde 6: ahn_info.json zegt welke AHN-versie actief is (download_ahn.py --ahn-versie).
    bestanden = (json.loads(info_pad.read_text(encoding='utf-8')).get('bestanden') if info_pad.exists() else None) \
        or {'dsm': 'ahn4_dsm_05m.tif', 'dtm': 'ahn4_dtm_05m.tif'}
    dsm_pad, dtm_pad = map_ahn / bestanden['dsm'], map_ahn / bestanden['dtm']
    if not (dsm_pad.exists() and dtm_pad.exists()):
        print(f'  LET OP: geen AHN in {map_ahn} (draai download_ahn.py); ahn_oordeel wordt "geen data".')
        return None
    if dsm_pad.suffix == '.vrt':
        # Meetronde gemeente: AHN in tegels. Niet alles in het geheugen; per vlak
        # wordt alleen de uitsnede gelezen (zie ahn_meting).
        a, b = rasterio.open(dsm_pad), rasterio.open(dtm_pad)
        if (a.transform, a.shape) != (b.transform, b.shape):
            raise RuntimeError('AHN: DSM en DTM liggen niet op hetzelfde raster')
        info = json.loads(info_pad.read_text(encoding='utf-8')) if info_pad.exists() else {}
        return {'dsm_ds': a, 'dtm_ds': b, 'transform': a.transform, 'info': info}
    with rasterio.open(dsm_pad) as a, rasterio.open(dtm_pad) as b:
        if (a.transform, a.shape) != (b.transform, b.shape):
            raise RuntimeError('AHN: DSM en DTM liggen niet op hetzelfde raster')
        dsm, dtm, transform = a.read(1), b.read(1), a.transform
    # Alleen waar DSM én DTM een meting hebben (onder gebouwen en water ontbreekt de DTM).
    geldig = (dsm < AHN_GEEN) & (dtm < AHN_GEEN)
    ndsm = np.where(geldig, dsm.astype(np.float64) - dtm.astype(np.float64), np.nan)
    info = json.loads(info_pad.read_text(encoding='utf-8')) if info_pad.exists() else {}
    return {'ndsm': ndsm, 'transform': transform, 'info': info}


# AHN-oordeel voor één vlak (geometrie in graden, wordt omgezet naar RD).
def ahn_oordeel(f, ahn):
    uit = ahn_meting(f, ahn)
    # Ronde 6: herkomst bij elk signaal, zodat het dashboard kan tonen hoe oud de AHN
    # is ten opzichte van de luchtfoto. Alleen informatie; geen filter.
    info = (ahn or {}).get('info', {})
    uit.update({'ahn_versie': info.get('ahn_versie', 'onbekend'),
                'ahn_inwinperiode': info.get('inwinperiode_metadata', 'onbekend'),
                'luchtfoto_jaar': JAAR})
    return uit


def ahn_meting(f, ahn):
    p = dr.waarden(D, 'ahn_proef')
    laag, hoog, min_aandeel = p['AHN_MIN_HOOGTE'], p['AHN_MAX_HOOGTE'], p['AHN_MIN_AANDEEL']
    leeg_uit = {'ahn_oordeel': 'geen data', 'ahn_aandeel_begroeiing': None, 'ahn_mediaan_hoogte_m': None, 'ahn_dekking': None}
    if ahn is None:
        return {**leeg_uit, 'ahn_reden': 'Geen AHN-bestanden (download_ahn.py).'}
    naar_rd = Transformer.from_crs(4326, 28992, always_xy=True)
    g = shapely.transform(shape(f['geometry']), lambda c: np.column_stack(naar_rd.transform(c[:, 0], c[:, 1])))
    transform = ahn['transform']
    vorm = ahn['ndsm'].shape if 'ndsm' in ahn else ahn['dsm_ds'].shape
    try:
        win = from_bounds(*g.bounds, transform=transform).round_offsets(op='floor').round_lengths(op='ceil')
        win = win.intersection(Window(0, 0, vorm[1], vorm[0]))
    except rasterio.errors.WindowError:
        return {**leeg_uit, 'ahn_reden': 'Vlak ligt buiten het gedownloade AHN-gebied.'}
    if 'ndsm' in ahn:
        rijen, kolommen = win.toslices()
        stuk = ahn['ndsm'][rijen, kolommen]
    else:
        # Meetronde gemeente: alleen de uitsnede lezen, zelfde berekening als laad_ahn.
        dsm, dtm = ahn['dsm_ds'].read(1, window=win), ahn['dtm_ds'].read(1, window=win)
        geldig = (dsm < AHN_GEEN) & (dtm < AHN_GEEN)
        stuk = np.where(geldig, dsm.astype(np.float64) - dtm.astype(np.float64), np.nan)
    binnen = ~geometry_mask([mapping(g)], out_shape=stuk.shape, transform=rasterio.windows.transform(win, transform),
                            all_touched=False)
    h = stuk[binnen]
    h = h[np.isfinite(h)]
    if h.size == 0:
        return {**leeg_uit, 'ahn_reden': 'Geen geldige AHN-pixels in het vlak (bijv. geen maaiveldmeting).'}
    aandeel = float(((h >= laag) & (h <= hoog)).mean())
    mediaan = float(np.median(h))
    dekking = h.size * 0.25 / g.area if g.area > 0 else 0.0
    oordeel = 'begroeiing aanwezig' if aandeel >= min_aandeel else 'geen begroeiing'
    versie = ahn.get('info', {}).get('ahn_versie', 'AHN4')
    return {'ahn_oordeel': oordeel, 'ahn_aandeel_begroeiing': round(aandeel, 4),
            'ahn_mediaan_hoogte_m': round(mediaan, 2), 'ahn_dekking': round(min(dekking, 1.0), 4),
            'ahn_reden': (f'{versie} nDSM: {aandeel:.0%} van {h.size} geldige pixels tussen {laag:g} en {hoog:g} m, '
                          f'mediaanhoogte {mediaan:.2f} m. "begroeiing aanwezig" vanaf {min_aandeel:.0%} '
                          '(AHN_MIN_AANDEEL, proef). Informatie voor de beoordeling; geen filter (ronde 6).')}


# rijen_eerder (ronde 4): de groenwaarden van hetzelfde vlak in het eerdere jaar,
# alleen voor het informatieveld eerder_groen bij mogelijk verhard.
# ahn (ronde 5): ingelezen AHN (laad_ahn) voor het informatieveld ahn_oordeel.
# schaduw (ronde 9): (pad kleurenfoto, schaduw_v) voor het veld schaduw_aandeel.
def maak_meldingen_groen(bron_pad, rijen, infos, met_cir, rijen_eerder=None, eerder_jaar=None, ahn=None, schaduw=None):
    features = json.loads(Path(bron_pad).read_bytes())['features']
    meldingen = []
    rgb_ds = rasterio.open(schaduw[0]) if schaduw else None
    naar_rd = Transformer.from_crs(4326, 28992, always_xy=True)
    # De rijen staan in dezelfde volgorde als de vlakken, dus we kunnen ze
    # paarsgewijs langslopen.
    for i, (f, rij) in enumerate(zip(features, rijen)):
        typ = beoordeel(rij, met_cir)
        if typ:
            extra = ({'bgt_groen': bgt_groen(f['properties']),
                      **eerder_groen(rijen_eerder[i] if rijen_eerder else None, eerder_jaar),
                      **ahn_oordeel(f, ahn),
                      # Ronde 9: voor de infraroodcheck in voeg_samen.py (NDVI_MEDIAAN_MAX,
                      # SCHADUW_MAX_AANDEEL). Het signaal zelf verandert niet.
                      'ndvi_mediaan': None if rij.get('ndvi_med') is None else round(rij['ndvi_med'], 4),
                      'ndvi_jaar': JAAR,
                      'schaduw_aandeel': (schaduw_aandeel(rgb_ds, shapely.transform(
                          shape(f['geometry']), lambda c: np.column_stack(naar_rd.transform(c[:, 0], c[:, 1]))), schaduw[1])
                          if rgb_ds is not None else None)}
                     if typ == 'mogelijk_verhard' else {'ahn_oordeel': 'n.v.t.'})
            meldingen.append((typ, f, toelichting(rij, met_cir), rij['oppervlakte_m2'],
                              *zeef_groen(rij, typ, met_cir, f['properties']), *ocv_oordeel_groen(rij, typ), extra))
    if rgb_ds is not None:
        rgb_ds.close()
    # Zonder infrarood kan "tegenstrijdig" niet voorkomen, dus dat type laten we dan weg.
    typen = TYPEN if met_cir else {k: v for k, v in TYPEN.items() if k == 'mogelijk_verhard'}
    # G- in plaats van M-, zodat ID's niet botsen na samenvoegen met meldingen.geojson
    return collectie(
        bron_pad, meldingen, typen, 'G',
        {'exg': EXG_DREMPEL, 'ndvi': NDVI_DREMPEL if met_cir else None,
         'laag_aandeel': LAAG_AANDEEL, 'hoog_aandeel': HOOG_AANDEEL,
         'min_pixels': MIN_PIXELS, 'min_dekking': MIN_DEKKING, 'resolutie_m': RESOLUTIE_M},
        infos,
        'Een melding is een signaal en geen vastgestelde fout. Luchtfoto (opname '
        'jan-jun 2026) en BGT kunnen een ander moment beschrijven: schaduw, bomen over '
        'verharding, kale struiken in het voorjaar. Drempels zijn verkennend.')


# ---------------------------------------------------------------------------
# Vergelijking tussen twee jaren
# ---------------------------------------------------------------------------
INDEXEN = ('exg', 'ndvi')


# Vergelijkt per vlak het oude en het nieuwe jaar.
# Het probleem: als het ene jaar in de winter (kale bomen) en het andere in
# de zomer is gefotografeerd, wordt bijna alles "groener". Daarom kijken we
# niet naar het ruwe verschil, maar naar het verschil met wat je zou
# verwachten. De verwachting is: de waarde van vorig jaar plus de gewone
# stijging bij die soort groen (bijv. alle heesters samen).
# Wijkt een vlak daar veel van af, dan is er misschien echt iets veranderd.
def vergelijk(rij_oud, rij_nieuw, jaar_oud, jaar_nieuw):
    """Per vlak: indexen van beide jaren, ruw verschil, verwachting en afwijking."""
    # Alleen vlakken met genoeg pixels, genoeg dekking en metingen in beide jaren.
    bruikbaar = [i for i, r in enumerate(rij_nieuw)
                 if r['n_pixels'] >= MIN_PIXELS and r['dekking'] >= MIN_DEKKING
                 and all(r[f'{x}_aandeel'] is not None and rij_oud[i][f'{x}_aandeel'] is not None for x in INDEXEN)]
    # Mediane verandering van het aandeel groene pixels per soort groen
    # (We gebruiken de mediaan, zodat een paar vlakken die echt veranderd zijn
    # de "gewone" stijging niet verstoren.)
    per_klasse = collections.defaultdict(list)
    for i in bruikbaar:
        per_klasse[rij_nieuw[i]['klasse']].append(i)
    alle = {x: float(np.median([rij_nieuw[i][f'{x}_aandeel'] - rij_oud[i][f'{x}_aandeel'] for i in bruikbaar]))
            for x in INDEXEN}
    stijging = {}
    for k, ids in per_klasse.items():
        # Te weinig vlakken van deze soort? Dan de stijging van alle vlakken samen gebruiken.
        stijging[k] = ({x: float(np.median([rij_nieuw[i][f'{x}_aandeel'] - rij_oud[i][f'{x}_aandeel'] for i in ids]))
                        for x in INDEXEN} if len(ids) >= MIN_KLASSE else dict(alle))

    # OpenCV (alleen met --opencv, ronde 3): dezelfde seizoenscorrectie als bij
    # ExG en NDVI, zodat het OpenCV-oordeel met dezelfde drempel werkt. Alleen
    # bruikbare vlakken met een OpenCV-waarde in beide jaren tellen mee.
    # Telt niet mee voor de meldingen.
    ocv_stijging, ocv_alle = None, None
    if rij_nieuw and 'ocv_aandeel' in rij_nieuw[0]:
        ocv_ok = [i for i in bruikbaar
                  if rij_oud[i].get('ocv_aandeel') is not None and rij_nieuw[i].get('ocv_aandeel') is not None]
        verschil = {i: rij_nieuw[i]['ocv_aandeel'] - rij_oud[i]['ocv_aandeel'] for i in ocv_ok}
        ocv_alle = float(np.median(list(verschil.values()))) if verschil else 0.0
        ocv_klasse = collections.defaultdict(list)
        for i in ocv_ok:
            ocv_klasse[rij_nieuw[i]['klasse']].append(verschil[i])
        ocv_stijging = {k: float(np.median(v)) if len(v) >= MIN_KLASSE else ocv_alle for k, v in ocv_klasse.items()}

    # Nu per vlak een rij maken met alle getallen van beide jaren, het verschil,
    # de verwachting en de afwijking.
    rijen = []
    ok = set(bruikbaar)
    for i, (o, n) in enumerate(zip(rij_oud, rij_nieuw)):
        rij = {k: n[k] for k in ('lokaal_id', 'klasse', 'oppervlakte_m2', 'n_pixels', 'dekking')}
        for x in INDEXEN:
            for maat in ('gem', 'med', 'aandeel'):
                rij[f'{x}_{maat}_{jaar_oud}'] = o.get(f'{x}_{maat}')
                rij[f'{x}_{maat}_{jaar_nieuw}'] = n.get(f'{x}_{maat}')
        rij['bruikbaar'] = i in ok
        for x in INDEXEN:
            # Het ruwe verschil (nieuw min oud), alleen als beide jaren een waarde hebben.
            for maat in ('gem', 'med', 'aandeel'):
                a, b = o.get(f'{x}_{maat}'), n.get(f'{x}_{maat}')
                rij[f'd_{x}_{maat}'] = None if a is None or b is None else b - a
            if i in ok:
                s = stijging[n['klasse']][x]
                # Verwachting begrenzen tussen 0 en 1 (0% en 100%), want een
                # aandeel kan nooit meer dan 100% zijn.
                verwacht = float(np.clip(o[f'{x}_aandeel'] + s, 0, 1))
                rij[f'{x}_stijging_klasse'] = s
                rij[f'{x}_aandeel_verwacht_{jaar_nieuw}'] = verwacht
                rij[f'{x}_afwijking'] = n[f'{x}_aandeel'] - verwacht
            else:
                rij[f'{x}_stijging_klasse'] = rij[f'{x}_aandeel_verwacht_{jaar_nieuw}'] = rij[f'{x}_afwijking'] = None
        # OpenCV-groen (alleen met --opencv): per jaar het aandeel en het ruwe
        # verschil. Achteraan in de rij, zodat de bestaande kolommen gelijk blijven.
        # Het telt niet mee voor de meldingen.
        if 'ocv_aandeel' in n:
            a, b = o.get('ocv_aandeel'), n.get('ocv_aandeel')
            rij[f'ocv_aandeel_{jaar_oud}'] = a
            rij[f'ocv_aandeel_{jaar_nieuw}'] = b
            rij['d_ocv_aandeel'] = None if a is None or b is None else b - a
        # Alleen met schaduwfilter: deel van het vlak dat als schaduw is weggelaten
        # (voor beide jaren hetzelfde, want het filter kijkt naar beide jaren).
        if 'ocv_schaduw' in n:
            rij['ocv_schaduw_weggelaten'] = n['ocv_schaduw']
        # OpenCV-verwachting en -afwijking (ronde 3), achteraan in de rij.
        if ocv_stijging is not None:
            a, b = o.get('ocv_aandeel'), n.get('ocv_aandeel')
            if i in ok and a is not None and b is not None:
                s = ocv_stijging.get(n['klasse'], ocv_alle)
                verwacht = float(np.clip(a + s, 0, 1))
                rij['ocv_stijging_klasse'] = s
                rij[f'ocv_aandeel_verwacht_{jaar_nieuw}'] = verwacht
                rij['ocv_afwijking'] = b - verwacht
            else:
                rij['ocv_stijging_klasse'] = rij[f'ocv_aandeel_verwacht_{jaar_nieuw}'] = rij['ocv_afwijking'] = None
        rijen.append(rij)
    return rijen, stijging


# Beslist per vlak of er een verschilmelding komt. Alleen als beide metingen
# (ExG én NDVI) dezelfde kant op duidelijk afwijken. Dat maakt toevallige
# uitschieters in één van de twee foto's minder belangrijk.
# Met m = MELDING gelden daarnaast de strengere MIN_PIXELS en MIN_DEKKING en de
# meldingswaarde van VERANDERING_DREMPEL (strenge zeef). De verwachting en de
# afwijking zelf blijven die van de signaalberekening.
def beoordeel_verschil(rij, m=None):
    if not rij['bruikbaar']:
        return None
    grens = VERANDERING_DREMPEL
    if m:
        if rij['n_pixels'] < m['MIN_PIXELS'] or rij['dekking'] < m['MIN_DEKKING']:
            return None
        grens = m['VERANDERING_DREMPEL']
    e, n = rij['exg_afwijking'], rij['ndvi_afwijking']
    if e <= -grens and n <= -grens:
        return 'groen_afgenomen'
    if e >= grens and n >= grens:
        return 'groen_toegenomen'
    return None


# Strenge zeef voor een verschilsignaal: (haalt de meldingsdrempels, reden).
def zeef_verschil(rij, typ):
    m = MELDING
    ok = beoordeel_verschil(rij, m) == typ
    if rij['n_pixels'] < m['MIN_PIXELS']:
        return ok, f"{rij['n_pixels']} pixels, minder dan de meldingsdrempel MIN_PIXELS = {m['MIN_PIXELS']}."
    if rij['dekking'] < m['MIN_DEKKING']:
        return ok, f"{min(rij['dekking'], 1):.0%} van het vlak op de foto, minder dan MIN_DEKKING = {m['MIN_DEKKING']:.0%}."
    return ok, (f"Afwijking ExG {rij['exg_afwijking'] * 100:+.0f} pp, NDVI {rij['ndvi_afwijking'] * 100:+.0f} pp; "
                f"voor een melding beide minstens {m['VERANDERING_DREMPEL'] * 100:.0f} pp dezelfde kant op "
                f"(VERANDERING_DREMPEL). {'Gehaald' if ok else 'Niet gehaald'}.")


# Maakt een korte tekst over hoe de bomen erbij stonden in beide jaren
# (kaal of in blad). Die komt in de uitleg, zodat de lezer het seizoen meeweegt.
def conditie_tekst(oud, nieuw):
    return (f"RGB {oud} {CONDITIE[oud]['rgb']}, {nieuw} {CONDITIE[nieuw]['rgb']}; "
            f"infrarood {oud} {CONDITIE[oud]['cir']}, {nieuw} {CONDITIE[nieuw]['cir']}")


# Geeft de namen en uitleg van de verschilmeldingen voor een bepaald jaarpaar.
# Voor 2025-2026 blijven de oude teksten, zodat bestaande meldingen in het
# dashboard niet veranderen. Voor andere paren worden de jaartallen ingevuld.
def typen_verschil(oud, nieuw):
    """Label, ernst en uitleg per jaarpaar.

    "(experimenteel, seizoensgevoelig)" staat alleen in het label bij 2025-2026 (bladloos
    tegenover in blad). Bij de andere paren is het label kaal; de uitleg per paar blijft.
    """
    if (oud, nieuw) == OORSPRONKELIJK_PAAR:
        return TYPEN_VERSCHIL
    cond = conditie_tekst(oud, nieuw)
    return {
        'groen_afgenomen': (
            'Groen afgenomen', TYPEN_VERSCHIL['groen_afgenomen'][1],
            f'Het vlak is in {nieuw} duidelijk minder groen dan verwacht op basis van {oud} en de '
            'mediane verandering van dezelfde soort groen, in RGB (ExG) en infrarood (NDVI). '
            f'Conditie op de foto: {cond}. Er is per soort groen gecorrigeerd, maar seizoen, '
            'schaduw en kleurbalans per vlucht kunnen meespelen. Mogelijk gerooid, verhard of vervangen.'),
        'groen_toegenomen': (
            'Groen toegenomen', TYPEN_VERSCHIL['groen_toegenomen'][1],
            f'Het vlak is in {nieuw} duidelijk groener dan verwacht op basis van {oud} en de '
            'mediane verandering van dezelfde soort groen, in RGB (ExG) en infrarood (NDVI). '
            f'Conditie op de foto: {cond}. Mogelijk nieuw aangeplant, ingezaaid of uitgegroeid; '
            'seizoen, schaduw en kleurbalans per vlucht kunnen meespelen.'),
    }


# Maakt de uitlegtekst bij een verschilmelding, met de getallen van beide
# jaren, de verwachting en de afwijking.
def toelichting_verschil(rij, jaar_oud, jaar_nieuw, p=None):
    delen = []
    for x, naam in (('exg', 'ExG'), ('ndvi', 'NDVI')):
        delen.append(
            f"{naam}: groene pixels {rij[f'{x}_aandeel_{jaar_oud}'] * 100:.0f}% ({jaar_oud}) -> "
            f"{rij[f'{x}_aandeel_{jaar_nieuw}'] * 100:.0f}% ({jaar_nieuw}), verwacht "
            f"{rij[f'{x}_aandeel_verwacht_{jaar_nieuw}'] * 100:.0f}%, afwijking {rij[f'{x}_afwijking'] * 100:+.0f} pp.")
    tekst = (' '.join(delen) + f" Verwachting = {jaar_oud} + mediane verandering van '{rij['klasse']}'. "
             f"{rij['n_pixels']} pixels van {RESOLUTIE_M} m.")
    if (jaar_oud, jaar_nieuw) == OORSPRONKELIJK_PAAR:
        return tekst
    tekst = f'Vergelijking {jaar_oud}-{jaar_nieuw}. ' + tekst
    # Is het vlak pas na het oude jaar in de BGT gezet, dan bestond het toen
    # misschien nog niet. Dan is "groen toegenomen" logisch en geen fout.
    # Daarom zetten we er een waarschuwing bij.
    jaar = registratiejaar(p or {})
    if jaar is not None and jaar > jaar_oud:
        tekst += (f' LET OP: registratiejaar {jaar} is later dan {jaar_oud}; het object bestond '
                  f'in {jaar_oud} mogelijk nog niet (of had een andere vorm).')
    return tekst


# Maakt het bestand met verschilmeldingen voor twee jaren: elk vlak beoordelen,
# uitleg erbij en alles in het vaste formaat via collectie().
def maak_meldingen_verschil(bron_pad, rijen, infos, jaar_oud, jaar_nieuw, prefix, extra=None):
    features = json.loads(Path(bron_pad).read_bytes())['features']
    meldingen = []
    for f, rij in zip(features, rijen):
        typ = beoordeel_verschil(rij)
        if typ:
            meldingen.append((typ, f, toelichting_verschil(rij, jaar_oud, jaar_nieuw, f['properties']),
                              rij['oppervlakte_m2'], *zeef_verschil(rij, typ),
                              *ocv_oordeel_verschil(rij, typ, jaar_oud, jaar_nieuw), {'ahn_oordeel': 'n.v.t.'}))
    # Een waarschuwingstekst voor het hele bestand, met het seizoen erin.
    if (jaar_oud, jaar_nieuw) == OORSPRONKELIJK_PAAR:
        let_op = (f'Een melding is een signaal en geen vastgestelde fout. De luchtfoto\'s van {jaar_oud} '
                  f'en {jaar_nieuw} vallen volgens de metadata allebei in jan-jun, maar {jaar_oud} is '
                  f'bladloos en {jaar_nieuw} in blad opgenomen. Er is gecorrigeerd met de mediane '
                  'verandering per soort groen; seizoen, schaduw en kleurbalans kunnen toch meespelen. '
                  'Drempels zijn verkennend.')
    else:
        let_op = (f'Een melding is een signaal en geen vastgestelde fout. Vergelijking {jaar_oud}-{jaar_nieuw}; '
                  f'conditie op de foto: {conditie_tekst(jaar_oud, jaar_nieuw)}. Er is gecorrigeerd met de '
                  'mediane verandering per soort groen; seizoen, schaduw en kleurbalans per vlucht kunnen '
                  'toch meespelen. Drempels zijn verkennend.')
    # Eigen prefix per jaarpaar (V, W, X), zodat ID's niet botsen met M-, G- en elkaar
    resultaat = collectie(
        bron_pad, meldingen, typen_verschil(jaar_oud, jaar_nieuw), prefix,
        {'exg': EXG_DREMPEL, 'ndvi': NDVI_DREMPEL, 'verandering': VERANDERING_DREMPEL,
         'min_klasse': MIN_KLASSE, 'min_pixels': MIN_PIXELS, 'min_dekking': MIN_DEKKING,
         'resolutie_m': RESOLUTIE_M, 'jaren': [jaar_oud, jaar_nieuw]},
        infos, let_op)
    if extra:
        resultaat['metadata'].update(extra)
    return resultaat


# Berekent voor het hele testgebied (alle pixels, ook buiten de groenvlakken)
# de mediane ExG en NDVI per jaar. Dat geeft een algemeen beeld: is het ene
# jaar als geheel groener dan het andere (bijvoorbeeld door het seizoen)?
def gebied_medianen(paden, jaren):
    """Mediane NDVI en ExG over alle pixels van het testgebied, per jaar."""
    uit = {}
    if GEBIED is not None:
        return {j: {'exg': mediaan_stroken(paden[j, 'rgb'], exg), 'ndvi': mediaan_stroken(paden[j, 'cir'], ndvi)}
                for j in jaren}
    for j in jaren:
        with rasterio.open(paden[j, 'rgb']) as a, rasterio.open(paden[j, 'cir']) as b:
            uit[j] = {'exg': float(np.nanmedian(exg(a.read()))), 'ndvi': float(np.nanmedian(ndvi(b.read())))}
    return uit


# Meetronde gemeente: mediaan over alle pixels, per strook van 1000 rijen, met
# een histogram van 0,0001 breed (de hele foto past niet in het geheugen).
# Alleen informatie (metadata en venster).
def mediaan_stroken(pad, functie, lo=-3.0, hi=3.0, breedte=1e-4):
    n_bins = round((hi - lo) / breedte)
    telling = np.zeros(n_bins, dtype=np.int64)
    with rasterio.open(pad) as ds:
        for y in range(0, ds.height, 1000):
            v = functie(ds.read(window=Window(0, y, ds.width, min(1000, ds.height - y)))).ravel()
            v = v[np.isfinite(v)]
            idx = np.clip(((v - lo) / breedte).astype(np.int64), 0, n_bins - 1)
            telling += np.bincount(idx, minlength=n_bins)
    cum = np.cumsum(telling)
    i = int(np.searchsorted(cum, cum[-1] / 2))
    return float(lo + (i + 0.5) * breedte)


# Schrijft de tabel met per vlak alle getallen naar een CSV-bestand.
# CSV is een simpel tabelbestand dat je in Excel kunt openen. We gebruiken ;
# als scheidingsteken, omdat een Nederlandse Excel dat verwacht.
def schrijf_csv(pad, rijen):
    velden = list(rijen[0].keys())
    with open(pad, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=velden, delimiter=';')
        w.writeheader()
        for r in rijen:
            # Kommagetallen op 4 decimalen, zodat de tabel leesbaar blijft.
            w.writerow({k: (f'{v:.4f}' if isinstance(v, float) else v) for k, v in r.items()})


# Toont per jaar in het venster hoe OpenCV-groen zich verhoudt tot ExG en NDVI:
# het mediane aandeel groen per vlak, voor alle vlakken met genoeg pixels.
# Zo zie je snel of de drie methoden ongeveer hetzelfde zien.
def print_opencv(rij_per_jaar):
    for jaar, rijen in rij_per_jaar.items():
        goed = [r for r in rijen if r['n_pixels'] >= MIN_PIXELS and r['dekking'] >= MIN_DEKKING]
        delen = []
        for x in ('exg', 'ndvi', 'ocv'):
            w = [r[f'{x}_aandeel'] for r in goed if r.get(f'{x}_aandeel') is not None]
            if w:
                delen.append(f'{x.upper()} {np.median(w):.2f}')
        print(f'  {jaar}: mediaan aandeel groen per vlak: ' + ', '.join(delen))


# Het startpunt van de gewone stand (één jaar, 2026). Leest de opties van de
# opdrachtregel en voert dan de drie stappen uit: foto's ophalen, groen per
# vlak berekenen en meldingen maken. Met --vergelijk gaat het door naar
# main_vergelijk().
def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('bestand', help='lokale werkset (GeoJSON, EPSG:4326)')
    parser.add_argument('--uitvoer', default=None,
                        help='standaard dashboard/meldingen_groen.geojson, '
                             'met --vergelijk dashboard/meldingen_groen_verschil.geojson')
    parser.add_argument('--data', default='data', help='map voor de luchtfoto-rasters en de CSV')
    parser.add_argument('--csv', default=None, help='map voor de CSV (standaard --data)')
    parser.add_argument('--gebied', default=None,
                        help='GeoJSON met de gemeentegrens (meetronde gemeente): raster over de gemeente, '
                             'opgeslagen als tegels met .vrt. Standaard het testgebied.')
    parser.add_argument('--zonder-cir', action='store_true', help='alleen RGB gebruiken (geen infraroodcheck, dus meer onterechte meldingen)')
    # AHN6-proef: AHN uit een andere map (bijv. data/ahn6 van download_ahn.py --ahn-bron dataportaal).
    parser.add_argument('--ahn-map', default=None,
                        help='map met de AHN-bestanden en ahn_info.json (standaard <--data>/ahn)')
    parser.add_argument('--vergelijk', type=int, nargs='+', metavar='JAAR',
                        help='vergelijk twee jaren (bijv. --vergelijk 2022 2023) en maak '
                             f'groen_afgenomen/groen_toegenomen; met één jaar wordt met {JAAR} vergeleken. '
                             f'Beschikbaar: {", ".join(map(str, sorted(LAGEN)))}')
    parser.add_argument('--prefix', default=None,
                        help='ID-prefix voor de verschilmeldingen (standaard uit PREFIX_VERSCHIL)')
    # Standaard uit: dan is alles precies zoals voorheen.
    parser.add_argument('--opencv', action='store_true',
                        help='ook het aandeel OpenCV-groen per vlak in de CSV (groen_opencv.py); '
                             'verandert de meldingen niet')
    # --drempels (bestand) en --drempel NAAM=WAARDE, zoals in alle scripts.
    dr.voeg_argumenten_toe(parser)
    args = parser.parse_args()
    stel_drempels_in(dr.laad(args.drempels, args.drempel))
    if args.gebied:
        stel_gebied_in(args.gebied, args.bestand)
    if args.vergelijk:
        return main_vergelijk(args, parser)

    uit = Path(args.uitvoer or 'dashboard/meldingen_groen.geojson')
    csv_pad = Path(args.csv or args.data) / STATS_CSV
    # Veiligheid: nooit een bestaand uitvoerbestand overschrijven.
    for pad in (uit, csv_pad):
        if pad.exists():
            parser.error(f'{pad} bestaat al; verwijder het of kies een andere naam')

    print('Stap 1: luchtfoto 2026 ophalen')
    rgb_pad, rgb_info = download('rgb', args.data)
    cir_pad, cir_info = (None, None)
    if not args.zonder_cir:
        # Ronde 11: lukt de infraroodfoto niet, dan stoppen we. Alleen op de kleurenfoto
        # vervalt de infraroodcheck van ronde 9 en komen er ongemerkt te veel meldingen.
        # Bewust zonder infrarood draaien kan nog met --zonder-cir.
        try:
            cir_pad, cir_info = download('cir', args.data)
        except RuntimeError as e:
            raise SystemExit(f'FOUT: de infraroodfoto van {JAAR} is niet opgehaald, dus er zijn geen meldingen gemaakt.\n  {e}\n'
                             'Probeer het later opnieuw. Bewust alleen op de kleurenfoto draaien kan met --zonder-cir; '
                             'dan is er geen infraroodcheck en zijn er meer onterechte meldingen.')
    met_cir = cir_pad is not None
    # De lange lijst webadressen laten we weg uit de metadata van de meldingen;
    # die staat al in het .json-bestand naast de foto.
    infos = {'rgb': {k: v for k, v in rgb_info.items() if k != 'getmap_urls'}}
    if met_cir:
        infos['cir'] = {k: v for k, v in cir_info.items() if k != 'getmap_urls'}

    print('Stap 2: groenindex per vlak')
    features = json.loads(Path(args.bestand).read_bytes())['features']
    rijen = bereken(features, rgb_pad, cir_pad, ocv=args.opencv)
    csv_pad.parent.mkdir(parents=True, exist_ok=True)
    schrijf_csv(csv_pad, rijen)
    print(f'  {len(rijen)} vlakken -> {csv_pad}')
    if args.opencv:
        print_opencv({JAAR: rijen})

    print('Stap 3: meldingen')
    # Ronde 4, alleen informatie: ExG en NDVI van het eerdere jaar, voor het
    # veld eerder_groen bij mogelijk verhard. Telt niet mee voor de melding.
    eerder_jaar = dr.waarde(D, 'mogelijk_verhard', 'eerder_jaar')
    rijen_eerder = None
    if met_cir:
        try:
            print(f'  eerder jaar {eerder_jaar} (alleen informatie, veld eerder_groen):')
            rijen_eerder = bereken(features, download('rgb', args.data, eerder_jaar)[0],
                                   download('cir', args.data, eerder_jaar)[0])
        except RuntimeError as e:
            print(f'  LET OP: luchtfoto {eerder_jaar} niet gelukt; eerder_groen wordt "geen waarde".\n  {e}')
    # Ronde 5, proef: AHN-hoogte per vlak "mogelijk verhard" (alleen informatie).
    ahn = laad_ahn(args.data, args.ahn_map)
    # Ronde 9: aandeel schaduw per vlak mogelijk verhard (bestaand schaduwfilter, schaduw_v uit drempels.json).
    schaduw = (rgb_pad, lees_drempels(D)['schaduw_v'])
    resultaat = maak_meldingen_groen(args.bestand, rijen, infos, met_cir, rijen_eerder, eerder_jaar, ahn, schaduw)
    if ahn is not None:
        resultaat['metadata']['ahn_proef'] = {
            **{k: v for k, v in ahn['info'].items() if k in ('ahn_versie', 'inwinperiode_metadata', 'opmerking', 'service', 'bbox_rd')},
            'drempels': dr.waarden(D, 'ahn_proef'),
            'uitleg': 'Proef: ahn_oordeel is alleen informatie en telt niet mee voor de meldingen.'}
    uit.parent.mkdir(parents=True, exist_ok=True)
    uit.write_text(json.dumps(resultaat, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(f"  {len(resultaat['features'])} meldingen -> {uit}")
    # Hoeveel signalen halen de strenge meldingsdrempels? (Of ze echt als
    # melding tellen, bepaalt voeg_samen.py met de score per vlak.)
    zeef = collections.Counter(f['properties']['type'] for f in resultaat['features']
                               if f['properties']['haalt_meldingsdrempels'])
    print('  halen de meldingsdrempels: ' + ', '.join(
        f'{t} {zeef.get(t, 0)} van {n}' for t, n in resultaat['metadata']['aantal_per_type'].items()))

    # Test-overzicht: per soort groen hoeveel vlakken gemarkeerd
    # (Zo zie je snel of één soort groen opvallend vaak een melding krijgt.
    # Dat kan wijzen op een drempel die voor die soort niet goed werkt.)
    per_klasse = collections.Counter(r['klasse'] for r in rijen)
    gemarkeerd = collections.defaultdict(collections.Counter)
    klasse_van_id = {r['lokaal_id']: r['klasse'] for r in rijen}
    for f in resultaat['features']:
        gemarkeerd[f['properties']['type']][klasse_van_id[f['properties']['lokaal_id']]] += 1
    typen = list(resultaat['metadata']['typen'])
    print('\n  soort groen               vlakken  ' + '  '.join(f'{t:>24}' for t in typen))
    for k, n in per_klasse.most_common():
        print(f'  {k:<25} {n:7d}  ' + '  '.join(f'{gemarkeerd[t][k]:>24d}' for t in typen))
    # Laten zien hoeveel vlakken zijn overgeslagen, zodat duidelijk is dat
    # "geen melding" niet altijd "in orde" betekent.
    te_klein = sum(r['n_pixels'] < MIN_PIXELS for r in rijen)
    weinig_dekking = sum(r['n_pixels'] >= MIN_PIXELS and r['dekking'] < MIN_DEKKING for r in rijen)
    print(f'\n  {te_klein} vlakken overgeslagen: minder dan {MIN_PIXELS} pixels.')
    print(f'  {weinig_dekking} vlakken overgeslagen: minder dan {MIN_DEKKING:.0%} van het vlak op de foto (randobjecten).')


# Het startpunt van de vergelijkstand (twee jaren). Controleert eerst de
# opgegeven jaren, haalt de foto's van beide jaren op, waarschuwt voor
# verschillen in seizoen of fotosoort, en maakt dan de verschilmeldingen.
def main_vergelijk(args, parser):
    # Eén jaar opgegeven? Dan vergelijken we met 2026.
    jaren = args.vergelijk + [JAAR] if len(args.vergelijk) == 1 else args.vergelijk
    if len(jaren) != 2 or jaren[0] == jaren[1]:
        parser.error('--vergelijk verwacht één of twee verschillende jaren')
    onbekend = [j for j in jaren if j not in LAGEN]
    if onbekend:
        parser.error(f'onbekend jaar {onbekend}; beschikbaar: {sorted(LAGEN)}')
    oud, nieuw = sorted(jaren)
    # De beginletter voor de meldingnummers kiezen en controleren dat die niet
    # al door een ander jaarpaar of script (M, G) wordt gebruikt.
    prefix = args.prefix or PREFIX_VERSCHIL.get((oud, nieuw))
    if not prefix:
        parser.error(f'geen ID-prefix voor {oud}-{nieuw}; geef --prefix of vul PREFIX_VERSCHIL aan')
    gebruikt = {p for paar, p in PREFIX_VERSCHIL.items() if paar != (oud, nieuw)} | {'M', 'G'}
    if prefix in gebruikt:
        parser.error(f'prefix {prefix} is al in gebruik ({sorted(gebruikt)})')
    # 2025-2026 houdt zijn oorspronkelijke bestandsnaam
    standaard = ('dashboard/meldingen_groen_verschil.geojson' if (oud, nieuw) == OORSPRONKELIJK_PAAR
                 else f'dashboard/meldingen_groen_verschil_{oud}_{nieuw}.geojson')
    uit = Path(args.uitvoer or standaard)
    csv_pad = Path(args.csv or args.data) / f'groensignaal_{oud}_{nieuw}.csv'
    for pad in (uit, csv_pad):
        if pad.exists():
            parser.error(f'{pad} bestaat al; verwijder het of kies een andere naam')
    if args.zonder_cir:
        parser.error('--vergelijk gebruikt ExG en NDVI; laat --zonder-cir weg')

    print(f'Stap 1: luchtfoto {oud} en {nieuw} ophalen')
    paden, infos = {}, {}
    for jaar in (oud, nieuw):
        for soort in ('rgb', 'cir'):
            # Geen terugval op alleen RGB: zonder infrarood is de vergelijking niet compleet
            paden[jaar, soort], info = download(soort, args.data, jaar)
            infos[f'{soort}_{jaar}'] = {k: v for k, v in info.items() if k != 'getmap_urls'}
    # Controle: liggen de foto's van beide jaren precies op hetzelfde
    # pixelraster? Anders vergelijken we verkeerde pixels met elkaar.
    for soort in ('rgb', 'cir'):
        with rasterio.open(paden[oud, soort]) as a, rasterio.open(paden[nieuw, soort]) as b:
            if (a.transform, a.shape, a.crs) != (b.transform, b.shape, b.crs):
                raise RuntimeError(f'{soort}: rasters {oud} en {nieuw} liggen niet op hetzelfde grid')
    # Waarschuwingen over het seizoen: zijn de foto's in andere maanden gemaakt?
    # Dat stopt het script niet, maar de gebruiker moet het weten.
    maanden = {}
    for j in (oud, nieuw):
        for soort in ('rgb', 'cir'):
            p = OPNAME[j][soort][0]
            # Alleen maand en dag ("01-01"), zonder jaartal, om te kunnen vergelijken.
            maanden[j, soort] = (p[0][5:], p[1][5:])
            print(f'  opnameperiode {soort} {j} volgens metadata: {p[0]} t/m {p[1]}')
    for soort in ('rgb', 'cir'):
        if maanden[oud, soort] != maanden[nieuw, soort]:
            print(f'  LET OP: {soort} van {oud} en {nieuw} is in verschillende maanden opgenomen.')
    for j in (oud, nieuw):
        if maanden[j, 'rgb'] != maanden[j, 'cir']:
            print(f'  LET OP: in {j} komen RGB en infrarood uit verschillende vluchten (andere periode).')
    # Waarschuwing als het fotoproduct verschilt (bijv. scherpe tegenover 25 cm-foto).
    for soort in ('rgb', 'cir'):
        a, b = LAGEN[oud][soort], LAGEN[nieuw][soort]
        if a[5:] != b[5:]:
            print(f'  LET OP: ander product voor {soort}: {a} tegenover {b} (beide op {RESOLUTIE_M} m opgevraagd).')
    print(f'  conditie op de foto: {conditie_tekst(oud, nieuw)}')
    med = gebied_medianen(paden, (oud, nieuw))
    verschil_gebied = {x: med[nieuw][x] - med[oud][x] for x in INDEXEN}
    print('  mediaan hele gebied: ' + ', '.join(
        f"{x.upper()} {med[oud][x]:.3f} -> {med[nieuw][x]:.3f} ({verschil_gebied[x]:+.3f})" for x in INDEXEN))

    # Schaduwfilter (alleen met --opencv, aan/uit in drempels.json).
    # Het lichtmasker wordt één keer gemaakt uit de kleurenfoto's van beide
    # jaren en daarna voor beide jaren gebruikt, zodat in beide jaren precies
    # dezelfde pixels meetellen. ExG en NDVI gebruiken het niet.
    licht = None
    if args.opencv:
        instelling = lees_drempels(D)
        if instelling['schaduwfilter']:
            from groen_opencv import maak_lichtmasker
            if GEBIED is not None:
                # Meetronde gemeente: per vlak (licht_per_vlak), niet over de hele foto.
                licht = {'oud': rasterio.open(paden[oud, 'rgb']), 'nieuw': rasterio.open(paden[nieuw, 'rgb']),
                         'v': instelling['schaduw_v']}
                print(f"  schaduwfilter OpenCV AAN (V < {instelling['schaduw_v']} in één van beide jaren telt niet mee), "
                      'per vlak berekend (meetronde gemeente)')
            else:
                with rasterio.open(paden[oud, 'rgb']) as a, rasterio.open(paden[nieuw, 'rgb']) as b:
                    licht = maak_lichtmasker(a.read(), b.read(), instelling['schaduw_v'])
                print(f"  schaduwfilter OpenCV AAN (V < {instelling['schaduw_v']} in één van beide jaren telt niet mee): "
                      f'{(1 - licht.mean()) * 100:.1f}% van het gebied weggelaten')
        else:
            print('  schaduwfilter OpenCV UIT')

    print('Stap 2: groenindex per vlak, per jaar')
    features = json.loads(Path(args.bestand).read_bytes())['features']
    # Voor elk jaar apart de groenwaarden per vlak berekenen, daarna vergelijken.
    rij = {j: bereken(features, paden[j, 'rgb'], paden[j, 'cir'], ocv=args.opencv, licht=licht) for j in (oud, nieuw)}
    rijen, stijging = vergelijk(rij[oud], rij[nieuw], oud, nieuw)
    csv_pad.parent.mkdir(parents=True, exist_ok=True)
    schrijf_csv(csv_pad, rijen)
    print(f'  {len(rijen)} vlakken -> {csv_pad}')
    if args.opencv:
        print_opencv(rij)
    print(f'  mediane verandering aandeel groene pixels {oud} -> {nieuw} per soort (ExG / NDVI):')
    for k, s in sorted(stijging.items(), key=lambda kv: kv[0]):
        print(f"    {k:<25} {s['exg']:+.2f} / {s['ndvi']:+.2f}")

    bruikbaar = [r for r in rijen if r['bruikbaar']]
    verschil_vlakken = {x: float(np.median([r[f'd_{x}_aandeel'] for r in bruikbaar])) for x in INDEXEN}
    print('  mediane verandering aandeel groene pixels, alle bruikbare vlakken: ' + ', '.join(
        f'{x.upper()} {verschil_vlakken[x]:+.3f}' for x in INDEXEN))
    # De robuuste spreiding: hoe ver vlakken normaal van de verwachting afwijken.
    # MAD = de mediaan van hoe ver elke waarde van de mediaan ligt. Keer 1,4826
    # maakt het vergelijkbaar met de gewone standaardafwijking (een bekende
    # vaste omrekenfactor). Hiermee is VERANDERING_DREMPEL gekozen.
    for x in INDEXEN:
        a = np.array([r[f'{x}_afwijking'] for r in bruikbaar])
        print(f'  robuuste spreiding afwijking {x.upper()}: {np.median(np.abs(a - np.median(a))) * 1.4826:.3f}')

    print('Stap 3: meldingen')
    # Voor andere jaarparen dan 2025-2026 extra gegevens in de metadata zetten,
    # zodat later te zien is onder welke omstandigheden vergeleken is.
    extra = None
    if (oud, nieuw) != OORSPRONKELIJK_PAAR:
        extra = {
            'jaarpaar': [oud, nieuw],
            'conditie_op_foto': {str(j): CONDITIE[j] for j in (oud, nieuw)},
            'mediaan_gebied': {str(j): med[j] for j in (oud, nieuw)},
            'mediane_verandering_gebied': verschil_gebied,
            'mediane_verandering_aandeel_vlakken': verschil_vlakken,
        }
    resultaat = maak_meldingen_verschil(args.bestand, rijen, infos, oud, nieuw, prefix, extra)
    uit.parent.mkdir(parents=True, exist_ok=True)
    uit.write_text(json.dumps(resultaat, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(f"  {len(resultaat['features'])} meldingen -> {uit}")
    # Hoeveel signalen halen de strenge meldingsdrempels? (Of ze echt als
    # melding tellen, bepaalt voeg_samen.py met de score per vlak.)
    zeef = collections.Counter(f['properties']['type'] for f in resultaat['features']
                               if f['properties']['haalt_meldingsdrempels'])
    print('  halen de meldingsdrempels: ' + ', '.join(
        f'{t} {zeef.get(t, 0)} van {n}' for t, n in resultaat['metadata']['aantal_per_type'].items()))

    # Overzicht per soort groen, net als in de gewone stand.
    per_klasse = collections.Counter(r['klasse'] for r in rijen)
    gemarkeerd = collections.defaultdict(collections.Counter)
    klasse_van_id = {r['lokaal_id']: r['klasse'] for r in rijen}
    for f in resultaat['features']:
        gemarkeerd[f['properties']['type']][klasse_van_id[f['properties']['lokaal_id']]] += 1
    typen = list(resultaat['metadata']['typen'])
    print('\n  soort groen               vlakken  ' + '  '.join(f'{t:>18}' for t in typen))
    for k, n in per_klasse.most_common():
        print(f'  {k:<25} {n:7d}  ' + '  '.join(f'{gemarkeerd[t][k]:>18d}' for t in typen))
    print(f"\n  {sum(not r['bruikbaar'] for r in rijen)} vlakken zonder oordeel "
          f'(minder dan {MIN_PIXELS} pixels of minder dan {MIN_DEKKING:.0%} op de foto).')
    later = [f for f in resultaat['features'] if 'registratiejaar' in f['properties']['toelichting']
             and 'LET OP: registratiejaar' in f['properties']['toelichting']]
    if (oud, nieuw) != OORSPRONKELIJK_PAAR:
        print(f'  {len(later)} meldingen met registratiejaar na {oud} (gemarkeerd in de toelichting).')
    # Gevoeligheidstest: hoeveel meldingen zou je krijgen bij andere drempels?
    # Zo zie je hoe sterk de uitkomst afhangt van de gekozen 0,40.
    print('  gevoeligheid (afgenomen / toegenomen): ' + ', '.join(
        f"{t:.2f} -> {sum(r['exg_afwijking'] <= -t and r['ndvi_afwijking'] <= -t for r in bruikbaar)} / "
        f"{sum(r['exg_afwijking'] >= t and r['ndvi_afwijking'] >= t for r in bruikbaar)}"
        for t in (0.30, 0.40, 0.50, 0.60)))


# main() alleen uitvoeren als je dit bestand zelf start.
if __name__ == '__main__':
    main()
