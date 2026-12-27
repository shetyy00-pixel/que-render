"""Países de Natural Earth 10m proyectados a píxeles del mapa Equal Earth, con versiones simplificadas."""
import json, pickle, sys, numpy as np
from shapely.geometry import shape, Polygon, MultiPolygon
from shapely.ops import polylabel
sys.path.insert(0, '/home/claude/qt/tools'); import ee
g = json.load(open('/home/claude/gcd/data/ne/ne_10m_admin_0_countries.geojson'))
TOLS = [0.5, 1, 2, 4, 8, 16, 32]
MERGE = {'SOL': 'SOM', 'CYN': 'CYP', 'CNM': 'CYP', 'KAB': 'KAZ'}
feats = {}
for f in g['features']:
    a3 = MERGE.get(f['properties']['ADM0_A3'], f['properties']['ADM0_A3'])
    geom = shape(f['geometry']); ps = list(geom.geoms) if isinstance(geom, MultiPolygon) else [geom]
    if a3 in feats: feats[a3][1].extend(ps)
    else: feats[a3] = [f['properties'] if f['properties']['ADM0_A3'] == a3 else f['properties'], ps]
for a3 in MERGE.values():
    for f in g['features']:
        if f['properties']['ADM0_A3'] == a3: feats[a3][0] = f['properties']
out = {}
for a3, (p, polys) in feats.items():
    pp = []
    for P in polys:
        def prj(cs):
            c = np.asarray(cs, float); x, y = ee.to_px(c[:, 0], c[:, 1]); return np.stack([x, y], 1)
        pp.append(Polygon(prj(P.exterior.coords), [prj(r.coords) for r in P.interiors]).buffer(0))
    pp = [q for q in pp if not q.is_empty]
    if not pp: continue
    main = max(pp, key=lambda q: q.area)
    # grupo principal: polígonos cercanos al principal (evita Alaska/Hawái alejando el encuadre, etc.)
    cl = [q for q in pp if q.distance(main) < 0.25 * max(main.bounds[2] - main.bounds[0], main.bounds[3] - main.bounds[1]) and q.area > main.area * 0.002]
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
    try: lab = polylabel(main if isinstance(main, Polygon) else max(main.geoms, key=lambda z: z.area), tolerance=2)
    except Exception: lab = main.centroid
    iso2 = p.get('ISO_A2_EH') or p.get('ISO_A2')
    out[a3] = {'name_es': p.get('NAME_ES'), 'iso2': (iso2 or '').lower(), 'bbox': np.array(MultiPolygon([q if isinstance(q, Polygon) else max(q.geoms, key=lambda z: z.area) for q in pp]).bounds),
               'mbox': mb, 'label': (lab.x, lab.y), 'simp': simp, 'area_px': sum(q.area for q in pp)}
pickle.dump(out, open('/home/claude/qt/data/geo.pkl', 'wb'))
print(len(out), {k: (out[k]['name_es'], out[k]['iso2']) for k in ['MEX', 'USA', 'VAT', 'SLV', 'FRA', 'NOR']})
