# Bepaalt de grens voor water op ALLEEN brede wateren (>=5 m) plus bekende wegen en groen.
# De uitkomst is met de hand overgenomen in grenzen_water.json (vastgelegd).
import os,json,glob,numpy as np,rasterio,shapely
from shapely.geometry import shape,mapping,box
from rasterio.features import rasterize
from rasterio.warp import reproject,Resampling
from pathlib import Path
W=os.environ.get('WATER_DATA',str(Path.home()/'bgt_water_data'))+'/';D=str(Path(__file__).resolve().parent.parent/'data')+'/'
JR=range(2022,2027);H,B=2470,4005;T=rasterio.transform.from_origin(131031.75,449593,.25,.25)
def lees(c):return [(f['properties'],shape(f['geometry'])) for f in json.load(open(W+c+'_ruw.json')) if f['properties']['eind_registratie'] is None and f['properties']['termination_date'] is None]
def ras(gs,v=None):
    gs=[g for g in gs if not g.is_empty]
    return rasterize([(mapping(g),i+1 if v else 1) for i,g in enumerate(gs)],out_shape=(H,B),transform=T,dtype='int32')
def ahn(c):
    r=rasterio.open(W+f'ahn_{c}.tif');a=r.read(1).astype('float32');a[a>1e30]=np.nan;o=np.full((H,B),np.nan,'float32')
    reproject(a,o,src_transform=r.transform,src_crs=28992,dst_transform=T,dst_crs=28992,src_nodata=np.nan,dst_nodata=np.nan,resampling=Resampling.nearest);return o
def breedte(s):
    d=s.length**2-16*s.area;return (s.length-d**.5)/4 if d>0 else s.area**.5
dsm,dtm=ahn('dsm'),ahn('dtm')
from scipy import ndimage as nd
ix=nd.distance_transform_edt(np.isnan(dtm),return_distances=False,return_indices=True);gr=dtm[tuple(ix)]
hoog=np.nan_to_num(dsm-gr)>2
np.save(W+'hoog.npy',hoog)
wd=lees('waterdeel');UIT=('38da51','7593c6','8059d8')
wb=[(p['lokaal_id'].split('.')[1][:6],s) for p,s in wd if breedte(s)>=5 and s.intersects(box(131031.75,448975.5,132033,449593))]
wb=[(k,s) for k,s in wb if k not in UIT]
if __name__=='__main__':
    0 and print('hoog in wd',[(k,round(hoog[ras([s.buffer(-2)])>0].mean(),3)) for k,s in wb])
    brug=ras([s for p,s in lees('overbruggingsdeel')])>0
    weg=ras([s.buffer(-.5) for p,s in lees('wegdeel') if p['relatieve_hoogteligging']==0 and p.get('fysiek_voorkomen') in('gesloten verharding','open verharding')])>0
    gro=ras([s.buffer(-.5) for p,s in lees('begroeidterreindeel') if p['relatieve_hoogteligging']==0])>0
    wat=ras([s.buffer(-2) for k,s in wb],1)
    ruim=nd.binary_dilation(hoog,iterations=8)
    wat[ruim|brug]=0;gro&=~ruim;weg&=~ruim&~brug&(ras([s for p,s in wd])==0);gro&=~brug&(ras([s for p,s in wd])==0)
    bl=(np.arange(H)[:,None]//20)*1000+np.arange(B)[None]//20
    def med(m,X):  # mediaan per blok, min 100 pixels
        k=bl[m];o=np.argsort(k,kind='stable');k=k[o];u,s,n=np.unique(k,return_index=True,return_counts=True)
        V=[x[m][o] for x in X];ok=n>=100
        return u[ok],np.array([[np.median(v[a:a+c]) for v in V] for a,c in zip(s[ok],n[ok])])
    E={}
    for j in JR:
        r=rasterio.open(glob.glob(f'{D}luchtfoto_{j}_*_rgb.tif')[0]).read().astype('float32');c=rasterio.open(glob.glob(f'{D}luchtfoto_{j}_*_cir.tif')[0]).read().astype('float32')
        X=[c[0],(c[0]-c[1])/np.maximum(c[0]+c[1],1),r.max(0)]
        A=[med(wat==i+1,X)[1] for i in range(len(wb))];w=np.vstack(A);v=med(weg,X)[1];g=med(gro,X)[1];n=np.vstack([v,g])
        def youden(w,n,k):
            t=np.arange(20,200,1.) if k!=1 else np.arange(-.7,.6,.01)
            s=np.array([(w[:,k]<=x).mean()+(n[:,k]<=x).mean()*-1 for x in t]);b=np.flatnonzero(s>=s.max()-1e-9);return float(t[b[len(b)//2]]),s.max()+1
        print(f'\n{j} blokken water',[len(a) for a in A],'weg',len(v),'groen',len(g))
        for k,nm in enumerate(('NIR','NDVI','V')):
            q=lambda a:np.round(np.percentile(a[:,k],[2.5,25,50,75,97.5]),2);t,s=youden(w,n,k)
            print(f'  {nm:5} water',q(w),'weg',q(v),'groen',q(g),f'| T={t:.2f} J+1={s:.3f} water goed {(w[:,k]<=t).mean():.3f} weg als water {(v[:,k]<=t).mean():.3f} groen als water {(g[:,k]<=t).mean():.3f}')
        t=youden(w,n,0)[0]
        lo=[(k,round(float((a[:,0]<=youden(np.vstack([x for x in A if x is not a]),n,0)[0]).mean()),3)) for (k,_),a in zip(wb,A) if len(a)]
        print('  weg-1-water-uit NIR, aandeel goed:',lo)
        # begroeid/verhard op NDVI, alleen blokken boven NIR-grens
        V,G=v[v[:,0]>t],g[g[:,0]>t];tt=np.arange(-.3,.5,.01);y=np.array([(V[:,1]<=x).mean()+(G[:,1]>x).mean() for x in tt]);b=np.flatnonzero(y>=y.max()-1e-9);x=float(tt[b[len(b)//2]])
        print(f'  begroeid-grens NDVI {x:.2f}: verhard goed {(V[:,1]<=x).mean():.3f} groen goed {(G[:,1]>x).mean():.3f}; NDVI water p99 {np.percentile(w[w[:,0]<=t][:,1],99):.2f}')
        E[j]={'nir_water_max':t,'ndvi_begroeid_min':round(x,2),'ndvi_water_max':round(float(np.percentile(w[w[:,0]<=t][:,1],99)),2)}
    print(E);json.dump(E,open(W+'ijking_voorstel.json','w'))
