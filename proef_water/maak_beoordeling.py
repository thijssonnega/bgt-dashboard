# Haalt per te beoordelen vlak de foto's van alle jaren op (buiten de repo) voor de
# beoordelingspagina, in willekeurige volgorde. De pagina zelf bevat geen oordeel;
# de koppeling nummer -> vlak staat in uitvoer_testgebied/sleutel_beoordeling.csv.
import csv,json,random,os,sys,urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HIER=Path(__file__).resolve().parent;sys.path[:0]=[str(HIER),str(HIER.parent)]
import ijk_breed_water as ij,meet_water as mw,shapely
from haal_water import open_url
from groensignaal import LAGEN,SERVICE
O=ij.W+'pagina/';os.makedirs(O+'f',exist_ok=True)
R=[r for r in csv.DictReader(open(mw.UIT/'water_per_vlak.csv'),delimiter=';') if r['uitkomst'] in('kandidaat','water in 2025 en 2026','nooit water','wisselend')]
R.sort(key=lambda r:r['lokaal_id']);random.Random(20261229).shuffle(R)
P={p['lokaal_id']:s for p,s in ij.lees('waterdeel')};I=[];K=[];J=[]
for n,r in enumerate(R,1):
    s=P[r['lokaal_id']];z=s.intersection(mw.FOTO);g=max(getattr(z,'geoms',[z]),key=lambda q:q.area);x0,y0,x1,y1=g.bounds;e=max(x1-x0,y1-y0)
    cap=min(120,max(40,5*float(r['breedte_m'])));m=e+8<=cap;c=g.centroid if m else g.representative_point();z=max(24,min(e+8,cap));a,b=c.x-z/2,c.y+z/2
    k=shapely.box(a,b-z,a+z,b).buffer(1);d=''.join('M'+'L'.join(f'{(X-a)/z*100:.2f} {(b-Y)/z*100:.2f}' for X,Y in ring.coords)+'Z' for q in getattr(s,'geoms',[s]) for ring in(q.exterior,*q.interiors) if ring.intersects(k))
    I.append({'n':n,'z':round(z),'heel':m,'b':round(float(r['breedte_m']),1),'d':d});K.append({'nr':n,'lokaal_id':r['lokaal_id'],'uitkomst':r['uitkomst']})
    for j in mw.JAREN:
        for t in('rgb','cir'):J.append((f'{O}f/{n:02d}_{j}_{t}.jpg',SERVICE[t]+'?'+urllib.parse.urlencode({'SERVICE':'WMS','VERSION':'1.3.0','REQUEST':'GetMap','LAYERS':LAGEN[j][t],'STYLES':'','CRS':'EPSG:28992','BBOX':f'{a},{b-z},{a+z},{b}','WIDTH':640,'HEIGHT':640,'FORMAT':'image/jpeg'})))
def h(q):
    d=open_url(q[1]);assert d[:2]==b'\xff\xd8',d[:200];open(q[0],'wb').write(d);return len(d)
with ThreadPoolExecutor(8) as e:print(len(J),sum(e.map(h,J))/1e6,'MB')
json.dump(I,open(O+'items.json','w'))
with open(mw.UIT/'sleutel_beoordeling.csv','w',newline='') as f:w=csv.DictWriter(f,['nr','lokaal_id','uitkomst'],delimiter=';');w.writeheader();w.writerows(K)
print([(i['n'],i['z'],i['heel'],len(i['d'])) for i in I])
# Per vlak een vel: rijen 2022-2026, links RGB, rechts infrarood. Daarna de pagina.
from PIL import Image
os.makedirs(O+'v',exist_ok=True)
for i in I:
    v=Image.new('RGB',(1280,3200))
    for a,j in enumerate(mw.JAREN):
        for b,t in enumerate(('rgb','cir')):v.paste(Image.open(f"{O}f/{i['n']:02d}_{j}_{t}.jpg"),(b*640,a*640))
    v.save(f"{O}v/{i['n']:02d}.jpg",quality=88)
open(O+'index.html','w').write((HIER/'pagina_sjabloon.html').read_text().replace('/*ITEMS*/[]',json.dumps(I)))
