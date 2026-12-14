#!/usr/bin/env python3
"""Baut data/bezirke_v1.geojson aus data/raw/src_bezirke.json (12 Bezirke).
Je Bezirk eine Grenzfläche (rolle=grenze) und ein Namenspunkt (rolle=name, am Ort mit größtem Abstand zum Rand).
Außenringe gegen den Uhrzeigersinn, Löcher im Uhrzeigersinn (RFC 7946). Nur Standardbibliothek.
Upload: python3 scripts/upload_geojson.py data/bezirke_v1.geojson bezirke_v1"""
import json, math, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def area(r):
    return sum(r[i][0]*r[(i+1) % len(r)][1] - r[(i+1) % len(r)][0]*r[i][1] for i in range(len(r))) / 2

def orient(r, ccw):
    return r if (area(r) > 0) == ccw else r[::-1]

def pip(x, y, ring):
    ein = False; j = len(ring)-1
    for i in range(len(ring)):
        xi, yi, xj, yj = ring[i][0], ring[i][1], ring[j][0], ring[j][1]
        if (yi > y) != (yj > y) and x < (xj-xi)*(y-yi)/(yj-yi+1e-18)+xi: ein = not ein
        j = i
    return ein

def segdist(px, py, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    t = 0 if dx == dy == 0 else max(0, min(1, ((px-a[0])*dx+(py-a[1])*dy)/(dx*dx+dy*dy)))
    return math.hypot(px-(a[0]+t*dx), (py-(a[1]+t*dy))*1.6)

def label(poly):
    ring = poly[0][::max(1, len(poly[0])//400)]
    xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
    best = (-1, None); n = 40
    for i in range(n+1):
        for j in range(n+1):
            x = min(xs)+(max(xs)-min(xs))*i/n; y = min(ys)+(max(ys)-min(ys))*j/n
            if not pip(x, y, poly[0]): continue
            dm = min(segdist(x, y, ring[k], ring[(k+1) % len(ring)]) for k in range(len(ring)))
            if dm > best[0]: best = (dm, [round(x, 6), round(y, 6)])
    return best[1]

src = json.load(open(os.path.join(ROOT, "data/raw/src_bezirke.json"), encoding="utf-8"))
out = []
for f in src["features"]:
    name = f["properties"]["namgem"]
    polys = f["geometry"]["coordinates"]
    new = []
    for poly in polys:
        new.append([orient(poly[0], True)] + [orient(h, False) for h in poly[1:]])
    out.append({"type": "Feature", "properties": {"rolle": "grenze", "name": name},
                "geometry": {"type": "MultiPolygon", "coordinates": new}})
    groesstes = max(new, key=lambda p: abs(area(p[0])))
    out.append({"type": "Feature", "properties": {"rolle": "name", "name": name},
                "geometry": {"type": "Point", "coordinates": label(groesstes)}})
p = os.path.join(ROOT, "data/bezirke_v1.geojson")
json.dump({"type": "FeatureCollection", "features": out}, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(p, os.path.getsize(p), "Bytes,", len(out), "Features")
for f in out:
    if f["properties"]["rolle"] == "name": print(f["properties"]["name"], f["geometry"]["coordinates"])
