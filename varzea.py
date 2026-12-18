from common import *
from scipy import ndimage as ndi
from rasterio import features
import pandas as pd
a,tf,b=lulc(); T=trechos(); H,W=a.shape[1:]
dem=rasterio.open(D+'dem.tif').read(1).astype('float32')
dem_s=ndi.median_filter(dem,size=3)
lab=np.zeros((H,W),dtype=np.int16)
for _,r in T.iterrows():
    m=features.rasterize([(r.geometry,1)],out_shape=(H,W),transform=tf,dtype='uint8'); lab[m==1]=int(r.trecho)
chan=lab>0
dist,(ii,jj)=ndi.distance_transform_edt(~chan,sampling=30,return_indices=True)
near=lab[ii,jj]
# cota do canal: mediana móvel ao longo do rio (suaviza ruído do DEM) -> usa mínimo local em 5 px de raio no canal
ch_el=np.where(chan,dem_s,np.nan)
# suavização: mínimo na vizinhança 7x7 dos pixels de canal
minf=ndi.minimum_filter(np.where(chan,dem_s,9999),size=7); minf[minf>9000]=np.nan
ref=minf[ii,jj]
# se o pixel mais próximo não tem min (borda), fallback
hand=dem_s-ref
np.save('hand.npy',hand); np.save('near.npy',near); np.save('dist.npy',dist)
print('HAND pctis dentro de 300 m:',np.nanpercentile(hand[dist<=300],[5,25,50,75,95]))
u85=a[0]==24; u25=a[4]==24; wat=a[4]==33
rows=[]
for lim in (2,5,10):
    for dmax in (300,1000):
        z=(hand<=lim)&(dist<=dmax)
        rows.append(dict(HAND_max_m=lim,dist_max_m=dmax,varzea_ha=round(z.sum()*0.09,1),urb1985_ha=round((z&u85).sum()*0.09,1),urb2025_ha=round((z&u25).sum()*0.09,1),agua2025_ha=round((z&wat).sum()*0.09,1)))
df=pd.DataFrame(rows); print(df.to_string()); df.to_csv('varzea_resumo.csv',index=False)
z=(hand<=5)&(dist<=1000)
r2=[]
for k in range(1,55):
    s=z&(near==k); r2.append(dict(trecho=k,varzea_ha=round(s.sum()*0.09,1),urb1985=round((s&u85).sum()*0.09,1),urb2025=round((s&u25).sum()*0.09,1)))
d2=pd.DataFrame(r2); d2['ganho_ha']=d2.urb2025-d2.urb1985; d2.to_csv('varzea_trechos.csv',index=False)
print(d2.sort_values('ganho_ha',ascending=False).head(8).to_string()); print(d2[['varzea_ha','urb1985','urb2025','ganho_ha']].sum())
