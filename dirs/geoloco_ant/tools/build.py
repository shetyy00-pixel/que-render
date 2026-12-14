# Prepara geometría (km, proyección acimutal equivalente de Lambert) y datos de países.
import json, pickle, numpy as np
from shapely.geometry import shape, Polygon, MultiPolygon
from shapely.ops import unary_union
R = 6371.0072
def laea(lon, lat, lon0, lat0):
    lon=np.radians(lon); lat=np.radians(lat); l0=np.radians(lon0); p0=np.radians(lat0)
    k=np.sqrt(2/(1+np.sin(p0)*np.sin(lat)+np.cos(p0)*np.cos(lat)*np.cos(lon-l0)))
    x=R*k*np.cos(lat)*np.sin(lon-l0)
    y=R*k*(np.cos(p0)*np.sin(lat)-np.sin(p0)*np.cos(lat)*np.cos(lon-l0))
    return x, y
def proj_geom(g, lon0, lat0, south=False):
    polys = [g] if g.geom_type=='Polygon' else list(g.geoms)
    out=[]
    for p in polys:
        rings=[]
        for ring in [p.exterior]+list(p.interiors):
            a=np.asarray(ring.coords)
            x,y=laea(a[:,0],a[:,1],lon0,lat0)
            if south: y=-y   # vista desde el polo sur: 0º arriba
            rings.append(np.c_[x,y])
        q=Polygon(rings[0],rings[1:]).buffer(0)
        if not q.is_empty: out.append(q)
    return unary_union(out)

GJ=json.load(open('/home/claude/geo/dl/ne10_gh.geojson'))
C=json.load(open('/home/claude/geo/data/countries.json'))
iso_alias={'FRA':'FRA','NOR':'NOR'}
feat={}
for f in GJ['features']:
    p=f['properties']
    for k in ('ADM0_A3','ISO_A3','ISO_A3_EH','SOV_A3','GU_A3'):
        v=p.get(k)
        if v and v not in feat: feat[v]=f
# fondo: todo el mundo en vista polar sur (solo hemisferio sur y algo más)
land=[]; borders=[]
from shapely.geometry import box
clipbox=box(-180,-90,180,-5)
for f in GJ['features']:
    g=shape(f['geometry']).buffer(0).intersection(clipbox)
    if g.is_empty: continue
    pg=proj_geom(g,0,-90,south=False)
    # orientación: vista desde abajo; la península antártica hacia arriba-izquierda
    pg=pg.simplify(1.5)
    land.append((f['properties']['ADM0_A3'],pg))
ant=[g for k,g in land if k=='ATA'][0]
print('Antártida NE área (km2):',round(ant.area))
out={'land':land,'ant':ant,'countries':{}}
for c in C:
    f=feat.get(c['iso'])
    if f is None:
        print('SIN FORMA',c['iso'],c['es']); continue
    g=shape(f['geometry']).buffer(0)
    polys=[g] if g.geom_type=='Polygon' else list(g.geoms)
    # quitar el antimeridiano: desplazar longitudes al rango del polígono principal
    main=max(polys,key=lambda p:p.area)
    mlon=main.centroid.x
    fixed=[]
    for p in polys:
        a=np.asarray(p.exterior.coords).copy()
        if a[:,0].mean()-mlon>180: a[:,0]-=360
        elif a[:,0].mean()-mlon<-180: a[:,0]+=360
        fixed.append(Polygon(a,[np.asarray(i.coords) for i in p.interiors]))
    ml0,mp0=main.centroid.x,main.centroid.y
    pm=proj_geom(main,ml0,mp0)
    thr=max(1500,1.3*np.sqrt(pm.area))
    if c['iso']=='USA': thr=5000
    keep=[]
    for p in fixed:
        pp=proj_geom(p,ml0,mp0)
        if pp.is_empty: continue
        d=pp.centroid.distance(pm.centroid)
        if d<=thr or p is main: keep.append(p)
    g2=unary_union(keep)
    lon0,lat0=g2.centroid.x,g2.centroid.y
    pg=proj_geom(g2,lon0,lat0)
    tol=max(0.3,np.sqrt(pg.area)/600)
    pg=pg.simplify(tol)
    # centrar en el punto representativo de la mayor parte
    out['countries'][c['iso']]=dict(geom=pg,lon0=lon0,lat0=lat0)
pickle.dump(out,open('/home/claude/geoloco_ant/data/geo.pkl','wb'))
print('países con forma',len(out['countries']))
