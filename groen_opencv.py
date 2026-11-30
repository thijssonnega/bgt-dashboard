# =============================================================================
# WAT DOET DIT BESTAND?
# Hierin staat één functie: maak_groenmasker. Die bekijkt een luchtfoto en
# zegt per pixel of die groen is of niet. Het is dezelfde methode als in
# groen_verandering.py (DMG 1 en DMG 2) van ons team, met dezelfde grenzen.
# Zo kunnen we die methode in groensignaal.py gebruiken, naast ExG en NDVI.
#
# WAT GAAT ERIN?
# - Een kleurenfoto als array (een tabel met getallen) in de vorm waarin
#   rasterio hem inleest: eerst de 3 kleurbanden (rood, groen, blauw), dan de
#   rijen en kolommen. Dus de vorm (3, hoogte, breedte), getallen 0 t/m 255.
#
# WAT KOMT ERUIT?
# - Een masker: een tabel van (hoogte, breedte) met per pixel True (groen)
#   of False (niet groen).
#
# Daarnaast staat hier maak_lichtmasker: het schaduwfilter uit dmg2_vlekken.py.
# Dat zegt per pixel of die in twee jaren allebei licht genoeg is (geen schaduw).
#
# Vereist: opencv-python (import cv2) en numpy.
# =============================================================================
import cv2
import numpy as np

# HSV-grenzen, precies gelijk aan groen_verandering.py en dmg2_vlekken.py,
# zodat de uitkomsten met het DMG-werk te vergelijken zijn.
# HSV beschrijft een kleur met drie getallen:
#   H = kleurtint (in OpenCV van 0 tot 180; groen ligt rond 60),
#   S = hoe fel de kleur is (0 = grijs, 255 = heel fel),
#   V = hoe licht de pixel is (0 = zwart, 255 = heel licht).
# Een pixel telt als groen als H tussen 30 en 95 ligt, S minstens 25 is en
# V minstens 20. Waarom precies deze waarden: navragen bij het DMG-team
# (ze komen uit DMG 1).
ONDERGRENS = np.array([30, 25, 20])
BOVENGRENS = np.array([95, 255, 255])

# Grootte van het filter dat losse groene puntjes weghaalt, zoals in DMG 1.
# Let op: bij de PDOK-foto's in dit project is een pixel 25 x 25 cm, dus
# 3 x 3 pixels is ongeveer 75 x 75 cm. Kleinere groene plekjes vallen weg.
KERNEL_MASKER = 3


# Maakt van een kleurenfoto een groenmasker: per pixel True (groen) of
# False (niet groen). Nodig om per BGT-vlak te kunnen tellen welk deel van
# de pixels groen is volgens de OpenCV-methode.
#
# Belangrijk: geef altijd de héle foto mee, niet alleen de pixels van één
# vlak. Het ruisfilter kijkt namelijk naar de buren van elke pixel, en die
# moeten er dan wel zijn.
def maak_groenmasker(rgb, kernel=KERNEL_MASKER):
    # rasterio geeft de foto als (banden, hoogte, breedte); OpenCV wil
    # (hoogte, breedte, banden). Daarom draaien we de volgorde om.
    # ascontiguousarray zet de getallen daarna netjes achter elkaar in het
    # geheugen, want OpenCV kan niet met een alleen-omgedraaide tabel werken.
    foto = np.ascontiguousarray(np.transpose(rgb, (1, 2, 0)), dtype=np.uint8)

    # Omzetten naar HSV. Let op: we gebruiken RGB2HSV en niet BGR2HSV zoals
    # in groen_verandering.py. Dat komt doordat cv2.imread kleuren inleest
    # als blauw-groen-rood, terwijl rasterio ze inleest als rood-groen-blauw.
    # Met de juiste omzetting krijgt elke pixel dus precies dezelfde HSV-
    # waarde als in het DMG-script.
    hsv = cv2.cvtColor(foto, cv2.COLOR_RGB2HSV)

    # Alle pixels tussen de onder- en bovengrens worden 255 (groen), de rest 0.
    masker = cv2.inRange(hsv, ONDERGRENS, BOVENGRENS)

    # Ruis weghalen met een "opening": eerst krimpen alle groene plekjes een
    # beetje, daarna groeien ze weer aan. Losse groene puntjes die kleiner
    # zijn dan het filter verdwijnen daardoor helemaal; grote plekken blijven.
    if kernel > 1:
        masker = cv2.morphologyEx(masker, cv2.MORPH_OPEN, np.ones((kernel, kernel), np.uint8))

    # Van 0/255 naar False/True, zodat je makkelijk kunt tellen:
    # het gemiddelde van een True/False-tabel is direct het aandeel groen.
    return masker > 0


# Standaardgrens voor het schaduwfilter, gelijk aan SCHADUW_V in
# dmg2_vlekken.py. Een pixel met V (helderheid) onder 60 telt als schaduw.
# In dit project wordt de waarde gelezen uit drempels.json; deze is de
# reservewaarde. Waarom precies 60: navragen bij het DMG-team.
SCHADUW_V = 60


# Het schaduwfilter uit dmg2_vlekken.py. Geeft per pixel True als die in
# beide jaren licht genoeg is, en False als hij in minstens één jaar in de
# schaduw ligt. Nodig omdat schaduw per opname anders valt (andere maand,
# ander uur). Een pixel die in het ene jaar in de schaduw ligt, lijkt dan
# "niet groen" terwijl er niets is veranderd.
# Beide foto's moeten precies dezelfde plek en hetzelfde formaat hebben.
def maak_lichtmasker(rgb_oud, rgb_nieuw, v_grens=SCHADUW_V):
    licht = None
    for rgb in (rgb_oud, rgb_nieuw):
        # Zelfde omzetting als in maak_groenmasker: volgorde omdraaien en
        # naar HSV. Kanaal 2 is V, de helderheid.
        foto = np.ascontiguousarray(np.transpose(rgb, (1, 2, 0)), dtype=np.uint8)
        v = cv2.cvtColor(foto, cv2.COLOR_RGB2HSV)[..., 2]
        dit_jaar = v >= v_grens
        # Alleen licht als het in álle jaren licht is (de & betekent "en").
        licht = dit_jaar if licht is None else licht & dit_jaar
    return licht
