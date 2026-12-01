"""Location map in UTM 41N. GeoNames town centres and published plateau reference."""
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen

import sys
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[1]
forward = Transformer.from_crs(4326, 32641, always_xy=True)
inverse = Transformer.from_crs(32641, 4326, always_xy=True)
sites = [('Салехард', 66.60955, 66.53373), ('Харп', 65.80806, 66.80139),
         ('Плато Рай‑Из', 65.492833, 66.954139)]
local = "--arrival" in sys.argv
if local:
    sites = [sites[0], ("Аэропорт Салехард",66.611,66.5908)]
x, y = forward.transform(*( (66.61,66.562) if local else (65.99,66.75)))
extent = [x-41000, x+41000, y-35000, y+35000]
if local:
    extent = [x-8100,x+8100,y-6400,y+6400]
zoom = 13 if local else 11
xx, yy = np.meshgrid(np.linspace(*extent[:2], 1480), np.linspace(extent[3], extent[2], 1240))
lon, lat = inverse.transform(xx, yy)
def sample_tiles(service, level):
    world = 256 * 2**level
    px = ((lon+180)/360*world).astype(int)
    py = ((1-np.arcsinh(np.tan(np.radians(lat)))/np.pi)*world/2).astype(int)
    tiles = [(i,j) for i in range(px.min()//256, px.max()//256+1)
             for j in range(py.min()//256, py.max()//256+1)]

    def tile(pair):
        i,j = pair
        url = f'https://services.arcgisonline.com/arcgis/rest/services/{service}/MapServer/tile/{level}/{j}/{i}?blankTile=false'
        with urlopen(url, timeout=30) as resp:
            return pair, np.asarray(Image.open(BytesIO(resp.read())).convert('RGB'))

    bg = np.empty((*xx.shape, 3), dtype=np.uint8)
    with ThreadPoolExecutor(8) as pool:
        for (i,j), img in pool.map(tile, tiles):
            mask = (px//256 == i) & (py//256 == j)
            bg[mask] = img[py[mask]%256, px[mask]%256]
    return bg

shade = sample_tiles('Elevation/World_Hillshade', zoom).mean(axis=2)
tint = sample_tiles('World_Shaded_Relief', 9).astype(float)
# Retain the hydrographic tint whilst adding fine terrain shadows.
bg = np.clip(tint * .46 + 255 * .54 - (255-shade[:,:,None])*1.9, 0, 255).astype('uint8')
fig = plt.figure(figsize=(10,7), dpi=200)
ax = fig.add_axes([.02,.08,.72,.84])
ax.imshow(bg, extent=extent, alpha=.86)
for name,lon,lat in sites:
    a,b = forward.transform(lon,lat)
    marker,color = ('^','#933f21') if name.startswith(('Плато','Аэропорт')) else ('o','#164f67')
    ax.scatter(a,b, marker=marker, s=60, color=color, edgecolor='white')
    ax.annotate(name,(a,b),xytext=(0,10),textcoords='offset points',ha='center',weight='bold',bbox=dict(facecolor='white',alpha=.8,edgecolor='none',pad=2))
# Direction of true north at arrow origin.
unit=(extent[1]-extent[0])/82000
nx,ny = extent[1]-6000*unit,extent[3]-11500*unit
lon,lat = inverse.transform(nx,ny)
ex,ey = forward.transform(lon,lat+.045*unit)
ax.annotate('',(ex,ey),(nx,ny),arrowprops=dict(arrowstyle='-|>',lw=2))
ax.text(ex,ey+900*unit,'С',ha='center')
sx,sy=extent[0]+3000*unit,extent[2]+3500*unit
ax.plot([sx,sx+(2000 if local else 10000)],[sy,sy],color='black',lw=3)
ax.text(sx,sy+1200*unit,'2 км' if local else '10 км')
ax.text(.99,.012,'Подложка: Эсри · отмывка рельефа',transform=ax.transAxes,ha='right',fontsize=6)
ax.set_axis_off()
fig.text(.76,.75,'Условные\nобозначения',weight='bold',fontsize=13)
fig.text(.76,.64,'●  Населенный пункт',color='#164f67',fontsize=10)
fig.text(.76,.54,'▲  Аэропорт' if local else '▲  Точка на плато',color='#933f21',fontsize=10)
fig.text(.76,.35,'Место сбора и рейс\nтрансфера назначает\nоператор выпуска.' if local else 'Границы участка\nи маршрут подъезда\nтребуют документов.',fontsize=10)
fig.text(.03,.055,'ГеоНеймс · точка 1493197. Аэропорт: база «Наши аэропорты», SLY. Срез 01.12.2026.' if local else 'ГеоНеймс · точки 1493197 и 1503726. Плато: журнал «Почвоведение», 2023. Срез 01.12.2026.',fontsize=8)
fig.savefig(ROOT/'outputs/maps'/('arrival.png' if local else 'access.png'))
