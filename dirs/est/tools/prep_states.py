"""Estados de EE. UU. (Natural Earth 50m admin-1) proyectados igual que geo.pkl. Clave = código postal (TX, CA...)."""
import json, pickle, sys, numpy as np
from shapely.geometry import shape, Polygon, MultiPolygon
from shapely.ops import polylabel
sys.path.insert(0, '/home/claude/qt/tools'); import ee
g = json.load(open('/home/claude/est/data/adm1.geojson'))
TOLS = [0.5, 1, 2, 4, 8, 16, 32]; out = {}
for f in g['features']:
    p = f['properties']
    if p['adm0_a3'] != 'USA': continue
    geom = shape(f['geometry']); ps = list(geom.geoms) if isinstance(geom, MultiPolygon) else [geom]
    pp = []
    for P in ps:
        def prj(cs):
            c = np.asarray(cs, float); lon = c[:, 0].copy(); lon[lon > 0] -= 360 if p['postal'] == 'AK' else 0
            lon = np.where(lon < -180, lon + 360, lon); x, y = ee.to_px(lon, c[:, 1]); return np.stack([x, y], 1)
        q = Polygon(prj(P.exterior.coords), [prj(r.coords) for r in P.interiors]).buffer(0)
        if not q.is_empty: pp.append(q)
    main = max(pp, key=lambda q: q.area)
    cl = [q for q in pp if q.distance(main) < 0.3 * max(main.bounds[2] - main.bounds[0], main.bounds[3] - main.bounds[1]) and q.area > main.area * 0.002]
    mb = np.array(MultiPolygon([q if isinstance(q, Polygon) else max(q.geoms, key=lambda z: z.area) for q in cl]).bounds)
    simp = {}
    for t in TOLS:
        rings = []
        for q in pp:
            qs = q.simplify(t, preserve_topology=True)
            for part in (qs.geoms if hasattr(qs, 'geoms') else [qs]):
                if part.is_empty or part.area < (t * t) * 0.5: continue
                rings.append([np.asarray(part.exterior.coords, np.float32)] + [np.asarray(r.coords, np.float32) for r in part.interiors])
        simp[t] = rings
    lab = polylabel(main if isinstance(main, Polygon) else max(main.geoms, key=lambda z: z.area), tolerance=1)
    out[p['postal']] = {'name_en': p['name'], 'iso2': 'us-' + p['postal'].lower(), 'bbox': np.array(MultiPolygon([q if isinstance(q, Polygon) else max(q.geoms, key=lambda z: z.area) for q in pp]).bounds),
                        'mbox': mb, 'label': (lab.x, lab.y), 'simp': simp, 'area_px': sum(q.area for q in pp)}
pickle.dump(out, open('/home/claude/est/data/states.pkl', 'wb'))
print(len(out), out['AK']['mbox'], out['TX']['mbox'], out['DC']['mbox'], out['HI']['mbox'])
