import os
from common import *
from rasterio.warp import reproject, Resampling
from rasterio import features
from scipy import ndimage as ndi
import pandas as pd
a,tf,b=lulc(); H,W=a.shape[1:]
# limite municipal público (SGB/CPRM ou IBGE), caminho em MUN_GEOJSON
mun=gpd.read_file(os.environ['MUN_GEOJSON']).to_crs(CRS).geometry.union_all()
gpd.GeoSeries([mun],crs=CRS).to_file('mun.geojson',driver='GeoJSON')
inmun=features.rasterize([(mun,1)],out_shape=(H,W),transform=tf,dtype='uint8')==1
print('area municipio km2',inmun.sum()*0.09/100)
# MERIT hnd -> grade 30 m
r=rasterio.open(D+'corumbatai_merit_dir_upa_hnd.tif')
hm=np.full((H,W),np.nan,'float32')
reproject(r.read(3).astype('float32'),hm,src_transform=r.transform,src_crs=r.crs,dst_transform=tf,dst_crs=CRS,resampling=Resampling.nearest,src_nodata=None)
hand=np.load('hand.npy'); dist=np.load('dist.npy'); near=np.load('near.npy')
u85=a[0]==24; u25=a[4]==24
T=trechos()
t1=near==1
def row(nome,z,mask=inmun):
    z=z&mask; return dict(metodo=nome,varzea_ha=round(z.sum()*.09,1),urb1985_ha=round((z&u85).sum()*.09,1),urb2025_ha=round((z&u25).sum()*.09,1),pct_urb2025=round(100*(z&u25).sum()/max(z.sum(),1),1))
A=(hand<=5)&(dist<=1000)
B=A&(hand>=-1)
C=(hm<=5)&(dist<=1000)
Cfull=(hm<=5)
D2=(hm<=5)&(hm>=0)&(dist<=1000)
rows=[row('A reta, HAND<=5 m, <=1 km (original)',A),row('B reta, descartando HAND<-1 m',B),row('C MERIT hnd<=5 m, <=1 km do Corumbatai',C),row('D MERIT hnd<=5 m, qualquer drenagem do municipio',Cfull),
      row('E interseção B e C',B&C),row('F união B ou C',B|C)]
for L in (2,5,10): rows.append(row(f'MERIT hnd<={L} m, drenagem do municipio',hm<=L))
df=pd.DataFrame(rows); print(df.to_string()); df.to_csv('comp_varzea.csv',index=False)
inter=(B&C&inmun).sum(); uni=((B|C)&inmun).sum(); print('Jaccard B/C',inter/uni, ' concordancia sobre B:',inter/(B&inmun).sum())
# sem trecho 1, municipio
print('trecho1 fora do municipio:',(t1&inmun).sum()==0)
# urbano total no municipio
print('urbano municipio ha',[round(((a[i]==24)&inmun).sum()*.09) for i in range(5)])
print('urbano janela inteira ha',[round((a[i]==24).sum()*.09) for i in range(5)])
# faixas do canal só municipio
for d in (100,500,1000):
    z=(dist<=d)&inmun; print(d,'m: urb85',round((z&u85).sum()*.09,1),'urb25',round((z&u25).sum()*.09,1),'ganho',round(((z&u25)&~u85).sum()*.09,1))
# ganho 500 m por trecho no municipio
z=(dist<=500)&inmun; g=(a[4]==24)&~(a[0]==24)
res=[dict(trecho=k,ganho500_mun_ha=round((z&g&(near==k)).sum()*.09,1)) for k in range(1,55)]
d=pd.DataFrame(res); d.to_csv('ganho_mun_trechos.csv',index=False); print('soma',d.ganho500_mun_ha.sum()); 
print(d.sort_values('ganho500_mun_ha',ascending=False).head(10).to_string())
s=d[(d.trecho>=30)&(d.trecho<=39)].ganho500_mun_ha.sum(); print('30-39',s,s/d.ganho500_mun_ha.sum())
np.save('hm.npy',hm); np.save('inmun.npy',inmun)

# várzea (método da altura em linha reta, sem valores < -1 m) e ganho por trecho, só no município
Bm=(hand<=5)&(hand>=-1)&(dist<=1000)&inmun
rv=[dict(trecho=k,varzea_ha=round((Bm&(near==k)).sum()*.09,1),ganho_ha=round((Bm&(near==k)&u25&~u85).sum()*.09,1)) for k in range(1,55)]
pd.DataFrame(rv).to_csv('varzea_trechos_mun.csv',index=False)
