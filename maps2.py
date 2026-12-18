from common import *
from matplotlib.lines import Line2D
from matplotlib.colors import to_rgb
import pandas as pd
from rasterio.warp import reproject, Resampling
a,tf,b=lulc(); T=trechos(); C=captacoes(); H,W=a.shape[1:]
mun=gpd.read_file('mun.geojson').set_crs(CRS); inm=np.load('inmun.npy'); hm=np.load('hm.npy')
hand=np.load('hand.npy'); dist=np.load('dist.npy'); near=np.load('near.npy')
r=rasterio.open(D+'corumbatai_merit_dir_upa_hnd.tif'); upa=np.zeros((H,W),'float32')
reproject(r.read(2).astype('float32'),upa,src_transform=r.transform,src_crs=r.crs,dst_transform=tf,dst_crs=CRS,resampling=Resampling.nearest)
imext=(b.left,b.right,b.bottom,b.top)
RED=(0.78,0.12,0.12); PINK=(0.93,0.78,0.78); BG=np.array([0.96]*3)
def bound(ax): mun.boundary.plot(ax=ax,color='#555555',lw=0.5,ls=(0,(4,2)),zorder=5)
def trib(ax):
    m=(upa>=40)&(dist>60); ys,xs=np.where(m)
    ax.scatter(b.left+(xs+.5)*30,b.top-(ys+.5)*30,s=0.15,c='#7fa7d9',marker='s',lw=0,zorder=2)
def eta(ax,lab=True,fs=6):
    for _,q in C.iterrows():
        ax.plot(q.geometry.x,q.geometry.y,'^',color='k',ms=5,zorder=8,mec='w',mew=0.4)
        if lab:
            n='ETA II' if 'II' in q.nome else 'ETA I'
            ax.annotate(n,(q.geometry.x,q.geometry.y),xytext=(5,4),textcoords='offset points',fontsize=fs,fontweight='bold',zorder=9,bbox=dict(fc='w',ec='none',alpha=.75,pad=.5))
# ---------- 1. avanço em 5 datas (município)
mb=mun.total_bounds; ext=(mb[0]-1500,mb[2]+1500,mb[1]-1500,mb[3]+1500)
fig,axs=plt.subplots(2,3,figsize=(6.3,4.9),dpi=300)
anos=[1985,1995,2005,2015,2025]; tot=[]
for i,y in enumerate(anos):
    ax=axs.flat[i]; u=a[i]==24; w=a[i]==33
    rgb=np.ones((H,W,3))*0.96; rgb[w&inm]=[0.62,0.78,0.92]; rgb[u]=PINK; rgb[u&inm]=RED
    ax.imshow(rgb,extent=imext,interpolation='nearest',zorder=1); trib(ax)
    T.plot(ax=ax,color='#1f4e9c',lw=0.6,zorder=3); bound(ax); eta(ax,lab=(i==4),fs=5.5)
    furniture(ax,ext,scale_km=10,grid=False)
    t=(u&inm).sum()*.09; tot.append(t)
    ax.set_title(f'{y}',fontsize=8,fontweight='bold',pad=2)
    ax.text(0.03,0.975,f'{t:,.0f} ha'.replace(',','.'),transform=ax.transAxes,ha='left',va='top',fontsize=6.5,bbox=dict(fc='w',ec='none',alpha=.85,pad=1),zorder=10)
    if i%3: ax.set_yticklabels([])
    if i<3: ax.set_xticklabels([])
ax=axs.flat[5]; ax.axis('off')
h=[Line2D([0],[0],marker='s',ls='',color=RED,label='Área urbana no município',ms=6),Line2D([0],[0],marker='s',ls='',color=PINK,label='Área urbana de outros municípios',ms=6),
Line2D([0],[0],marker='s',ls='',color=(0.62,0.78,0.92),label='Água (classe 33)',ms=6),Line2D([0],[0],color='#1f4e9c',lw=1.2,label='Rio Corumbataí (54 trechos)'),
Line2D([0],[0],color='#7fa7d9',lw=1.2,label='Afluentes (drenagem ≥ 40 km²)'),Line2D([0],[0],color='#555555',lw=.8,ls='--',label='Limite municipal (aprox.)'),Line2D([0],[0],marker='^',ls='',color='k',label='Captações (posição aprox.)',ms=5)]
ax.legend(handles=h,loc='upper left',fontsize=5.3,frameon=False,bbox_to_anchor=(-0.02,1.0))
ax.text(0,0.28,f'Área urbana do município:\n{tot[0]:,.0f} ha (1985) → {tot[4]:,.0f} ha (2025)\n+{100*(tot[4]/tot[0]-1):.0f}%'.replace(',','.'),fontsize=7,fontweight='bold',transform=ax.transAxes,va='top')
ax.text(0,0.06,'Fonte: MapBiomas Coleção 11 (30 m).\nSIRGAS 2000 / UTM 23S, eixos em km.',fontsize=5.5,transform=ax.transAxes,va='top')
plt.subplots_adjust(wspace=0.04,hspace=0.1,left=0.06,right=0.99,top=0.96,bottom=0.05); fig.savefig('fig_avanco.png',dpi=300); plt.close()
print('totais mun',tot)
# ---------- 2. trechos (ganho em 500 m, só no município)
d=pd.read_csv('ganho_mun_trechos.csv').set_index('trecho').ganho500_mun_ha
cls=[0,2,5,10,25,1e9]; cols=['#fee5d9','#fcbba1','#fb6a4a','#de2d26','#7f0000']; labs=['< 2','2–5','5–10','10–25','> 25']
fig=plt.figure(figsize=(6.3,8.4),dpi=300); ax=fig.add_axes([0.07,0.04,0.55,0.93]); axb=fig.add_axes([0.72,0.075,0.26,0.865])
ext=(T.total_bounds[0]-3500,T.total_bounds[2]+3800,T.total_bounds[1]-3200,T.total_bounds[3]+1200)
u85=a[0]==24; u25=a[4]==24
rgb=np.ones((H,W,3))*0.96; rgb[u25]=[0.82,0.82,0.82]; rgb[u85]=[0.55,0.55,0.55]
ax.imshow(rgb,extent=imext,interpolation='nearest'); bound(ax)
for _,q in T.iterrows():
    k=int(q.trecho); g=d[k]; c=[cc for lo,hi,cc in zip(cls[:-1],cls[1:],cols) if lo<=g<hi][0]
    out=q.geometry.centroid; xs,ys=q.geometry.xy
    if k==1: ax.plot(xs,ys,color='#555555',lw=2.2,ls=(0,(2,1)),zorder=3)
    else: ax.plot(xs,ys,color=c,lw=2.6,solid_capstyle='butt',zorder=3)
    p=q.geometry.interpolate(0.5,normalized=True)
    ax.text(p.x+330,p.y,str(k),fontsize=4.5,zorder=5,va='center',bbox=dict(boxstyle='round,pad=0.08',fc='w',ec='none',alpha=.75))
eta(ax); furniture(ax,ext,scale_km=5)
ax.set_xlabel('Leste (km)',fontsize=6); ax.set_ylabel('Norte (km)',fontsize=6)
hh=[Line2D([0],[0],color=c,lw=3,label=l+' ha') for c,l in zip(cols,labs)]+[Line2D([0],[0],color='#555555',lw=2,ls=':',label='T1 (fora do município)'),Line2D([0],[0],marker='s',ls='',color=(0.55,0.55,0.55),label='Urbano em 1985',ms=5),Line2D([0],[0],marker='s',ls='',color=(0.82,0.82,0.82),label='Urbano acrescido até 2025',ms=5)]
ax.legend(handles=hh,title='Ganho urbano em 500 m\ndo trecho, 1985–2025',fontsize=5.5,title_fontsize=5.5,loc='center left',bbox_to_anchor=(0.0,0.62),frameon=True,framealpha=.92,edgecolor='#999999')
ks=np.arange(1,55); vals=np.array([d[k] for k in ks]); cc=[[c for lo,hi,c in zip(cls[:-1],cls[1:],cols) if lo<=v<hi][0] for v in vals]
cc[0]='#999999'; axb.barh(ks,vals,color=cc,height=.8); axb.set_ylim(54.7,0.3); axb.set_yticks([1]+list(range(5,55,5))); axb.tick_params(labelsize=5.5)
axb.set_xlabel('Ganho (ha) em 500 m, município',fontsize=6); axb.set_ylabel('Trecho (1 = norte)',fontsize=6); axb.spines[['top','right']].set_visible(False)
s=d.loc[30:39].sum(); axb.text(0.98,0.5,f'Trechos 30–39:\n{s:.0f} ha de {d.sum():.0f} ha\n({100*s/d.sum():.0f}%)',transform=axb.transAxes,ha='right',va='center',fontsize=6,fontweight='bold')
fig.savefig('fig_trechos.png',dpi=300); plt.close()
# ---------- 3. várzea: comparação de métodos
A=(hand<=5)&(hand>=-1)&(dist<=1000); Cm=(hm<=5)&(dist<=1000)
both=A&Cm; onlyA=A&~Cm; onlyC=Cm&~A; uni=A|Cm
ext=(227500,241500,7508500,7532500)
rgb=np.ones((H,W,3))*0.97
rgb[onlyA]=[0.68,0.82,0.93]; rgb[onlyC]=[0.62,0.85,0.72]; rgb[both]=[0.25,0.45,0.78]
rgb[u25&~u85]=[0.95,0.60,0.20]; rgb[u85]=[0.55,0.55,0.55]
gain_v=u25&~u85&uni; rgb[gain_v]=[0.85,0.1,0.55]
fig=plt.figure(figsize=(6.3,8.6),dpi=300); ax=fig.add_axes([0.1,0.20,0.88,0.78])
ax.imshow(rgb,extent=imext,interpolation='nearest'); trib(ax); T.plot(ax=ax,color='#1f4e9c',lw=0.6); bound(ax)
ax.contour(np.linspace(b.left+15,b.right-15,W),np.linspace(b.top-15,b.bottom+15,H),gain_v.astype(float),levels=[0.5],colors='k',linewidths=0.3)
eta(ax); furniture(ax,ext,scale_km=5); ax.set_xlabel('Leste (km, SIRGAS 2000 / UTM 23S)',fontsize=6); ax.set_ylabel('Norte (km)',fontsize=6)
ha=lambda m: (m&inm).sum()*.09
hh=[Line2D([0],[0],marker='s',ls='',color=(0.25,0.45,0.78),label=f'Várzea provável pelos dois métodos ({ha(both):,.0f} ha)'.replace(',','.'),ms=5),
Line2D([0],[0],marker='s',ls='',color=(0.68,0.82,0.93),label=f'Só pela altura sobre o canal em linha reta ({ha(onlyA):,.0f} ha)'.replace(',','.'),ms=5),
Line2D([0],[0],marker='s',ls='',color=(0.62,0.85,0.72),label=f'Só pelo HAND de drenagem (MERIT) ({ha(onlyC):,.0f} ha)'.replace(',','.'),ms=5),
Line2D([0],[0],marker='s',ls='',color=(0.55,0.55,0.55),label='Urbano em 1985',ms=5),Line2D([0],[0],marker='s',ls='',color=(0.95,0.60,0.20),label='Urbano acrescido até 2025',ms=5),
Line2D([0],[0],marker='s',ls='',color=(0.85,0.1,0.55),label=f'Urbano acrescido dentro de qualquer várzea ({ha(gain_v):,.0f} ha)'.replace(',','.'),ms=5),
Line2D([0],[0],color='#1f4e9c',lw=1,label='Rio Corumbataí'),Line2D([0],[0],color='#7fa7d9',lw=1,label='Afluentes (≥ 40 km²)')]
fig.legend(handles=hh,title='Várzea provável até 1 km do canal e 5 m de altura (áreas dentro do município)',fontsize=5.8,title_fontsize=6,loc='lower center',ncol=2,frameon=False,bbox_to_anchor=(0.5,0.005)); fig.savefig('fig_varzea.png',dpi=300); plt.close()
print({k:round(ha(v),1) for k,v in dict(both=both,onlyA=onlyA,onlyC=onlyC,gain=gain_v).items()})
