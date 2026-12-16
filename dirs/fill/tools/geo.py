# Build projected geometry (km) for the Alaska short.
import json, math, numpy as np, pickle
from shapely.geometry import shape, Polygon, MultiPolygon
from shapely.ops import unary_union
D='/home/claude/fill/data/geo'
R=6371.0088
def laea(lon,lat,lon0,lat0):
    l=np.radians(np.asarray(lon)-lon0); p=np.radians(lat); p0=math.radians(lat0)
    k=np.sqrt(2/(1+math.sin(p0)*np.sin(p)+math.cos(p0)*np.cos(p)*np.cos(l)))
    x=R*k*np.cos(p)*np.sin(l); y=R*k*(math.cos(p0)*np.sin(p)-math.sin(p0)*np.cos(p)*np.cos(l))
    return x,y
W0=(-128.0,58.0)   # world projection centre (Alaska + Canada + USA in one equal-area view)
def rings(geom):
    gs=[geom] if geom.geom_type=='Polygon' else list(geom.geoms)
    return [np.asarray(g.exterior.coords) for g in gs]
def proj_geom(geom,c,wrap=False):
    out=[]
    for r in rings(geom):
        lon=r[:,0].copy()
        if wrap: lon=np.where(lon<0,lon+360,lon)
        x,y=laea(lon,r[:,1],*c); out.append(np.c_[x,y])
    return out
def area(rs): return sum(0.5*abs(np.dot(r[:-1,0],r[1:,1])-np.dot(r[1:,0],r[:-1,1])) for r in rs)
c0=json.load(open(f'{D}/ne_10m_admin_0_countries.geojson'))
A0={f['properties']['ADM0_A3']:shape(f['geometry']) for f in c0['features']}
a1=json.load(open(f'{D}/ne_10m_admin_1_states_provinces.geojson'))
out={}
# Alaska and lower-48 states, Canada provinces in world projection
st=[f for f in a1['features'] if f['properties']['adm0_a3']=='USA']
ak=[shape(f['geometry']) for f in st if f['properties']['postal']=='AK'][0]
out['AK']=proj_geom(ak,W0)
out['L48']={f['properties']['postal']:proj_geom(shape(f['geometry']),W0) for f in st if f['properties']['postal'] not in ('AK','HI')}
out['CAN']=proj_geom(A0['CAN'],W0)
# Chukotka etc. for context is in the texture. Russia in world projection (for the Bering approach)
out['RUS_W']=proj_geom(A0['RUS'],W0,wrap=True)
def sel(geom,box):
    gs=[geom] if geom.geom_type=='Polygon' else list(geom.geoms)
    return MultiPolygon([g for g in gs if box[0]<=g.centroid.x<=box[2] and box[1]<=g.centroid.y<=box[3]])
crim=[shape(f['geometry']) for f in a1['features'] if f['properties']['adm0_a3']=='RUS' and f['properties']['name'] in ('Crimea','Sevastopol')]
eu={'DEU':A0['DEU'],'GBR':sel(A0['GBR'],(-9,49,2,61)),'ESP':sel(A0['ESP'],(-10,35,5,44.5)),
    'FRA':sel(A0['FRA'],(-6,41,10,51.5)),'UKR':unary_union([A0['UKR']]+crim),'VAT':A0['VAT'],'RUS':A0['RUS']}
own={}
for k,g in eu.items():
    wrap=k=='RUS'
    c=(100.0,62.0) if k=='RUS' else (g.centroid.x,g.centroid.y)
    own[k]=proj_geom(g,c,wrap)
# European Russia: admin-1 subjects west of the Urals (5 federal districts), no Crimea/Sevastopol
eur=[]
for f in a1['features']:
    p=f['properties']
    if p['adm0_a3']!='RUS' or p['name'] in ('Crimea','Sevastopol'): continue
    g=shape(f['geometry'])
    if g.centroid.x<58.5: eur.append(g)
own['RUS_EU']=proj_geom(unary_union(eur),(100.0,62.0),True)
out['own']=own
for k,v in own.items(): print(k,round(area(v)))
print('AK',round(area(out['AK'])),'CAN',round(area(out['CAN'])),'L48',round(sum(area(v) for v in out['L48'].values())))
x=np.concatenate(out['AK']); print('AK bbox',x.min(0),x.max(0))
pickle.dump(out,open('/home/claude/fill/data/geo.pkl','wb'))
