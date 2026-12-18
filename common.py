import numpy as np, rasterio, geopandas as gpd, json
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from shapely.geometry import shape, Point
import os
D=os.environ.get('DADOS','dados')+'/'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':7,'axes.linewidth':0.5})
CRS='EPSG:31983'
def lulc():
    r=rasterio.open(D+'corumbatai_lulc_5anos_30m.tif'); return r.read(), r.transform, r.bounds
def trechos():
    g=gpd.read_file(D+'corumbatai_trechos_54.geojson').set_crs(4326).to_crs(CRS); return g
def captacoes():
    g=gpd.read_file(D+'corumbatai_captacoes.geojson').set_crs(4326).to_crs(CRS); return g
def furniture(ax, ext, scale_km=5, grid=True):
    ax.set_xlim(ext[0],ext[1]); ax.set_ylim(ext[2],ext[3]); ax.set_aspect('equal')
    ax.ticklabel_format(style='plain'); ax.tick_params(length=2,width=0.4,labelsize=5.5,pad=1)
    ax.xaxis.set_major_formatter(lambda v,p: f'{v/1000:.0f}'); ax.yaxis.set_major_formatter(lambda v,p: f'{v/1000:.0f}')
    if grid: ax.grid(True,lw=0.25,color='#bbbbbb',ls=':')
    x0=ext[0]+(ext[1]-ext[0])*0.06; y0=ext[2]+(ext[3]-ext[2])*0.05
    L=scale_km*1000
    ax.add_patch(Rectangle((x0,y0),L/2,(ext[3]-ext[2])*0.012,fc='k',ec='k',lw=0.4,zorder=9))
    ax.add_patch(Rectangle((x0+L/2,y0),L/2,(ext[3]-ext[2])*0.012,fc='w',ec='k',lw=0.4,zorder=9))
    ax.text(x0,y0+(ext[3]-ext[2])*0.02,'0',fontsize=5.5,zorder=9,ha='center'); ax.text(x0+L,y0+(ext[3]-ext[2])*0.02,f'{scale_km} km',fontsize=5.5,zorder=9,ha='center')
    nx=ext[1]-(ext[1]-ext[0])*0.07; ny=ext[3]-(ext[3]-ext[2])*0.14
    ax.annotate('',xy=(nx,ny+(ext[3]-ext[2])*0.07),xytext=(nx,ny-(ext[3]-ext[2])*0.01),arrowprops=dict(arrowstyle='-|>,head_width=0.18,head_length=0.35',color='k',lw=0.9),zorder=9); ax.text(nx,ny-(ext[3]-ext[2])*0.025,'N',ha='center',va='top',fontsize=7,fontweight='bold',zorder=9); ax.set_xlabel(''); ax.set_ylabel('')
