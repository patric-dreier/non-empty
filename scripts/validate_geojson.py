"""Prueft GeoJSON Dateien gegen die Mapbox Regeln. Aufruf: python3 -I validate_geojson.py datei.geojson [...]"""
import json
import re
import sys
from collections import Counter

from shapely.geometry import shape

NAME_OK = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def ring_sum(c):
    return sum((c[i + 1][0] - c[i][0]) * (c[i + 1][1] + c[i][1]) for i in range(len(c) - 1))


def check(path):
    issues = Counter()
    examples = {}

    def flag(key, ex=None):
        issues[key] += 1
        examples.setdefault(key, ex)

    d = json.load(open(path))
    if d.get("type") != "FeatureCollection":
        print(path, "KEIN FeatureCollection")
        return
    feats = d["features"]
    types = Counter()
    nonnull = Counter()
    for i, f in enumerate(feats):
        g = f.get("geometry")
        if not g or not g.get("coordinates"):
            flag("leere Geometrie (Feature has no vertices)", i)
            continue
        t = g["type"]
        types[t] += 1
        if t == "GeometryCollection":
            flag("GeometryCollection", i)
            continue
        polys = {"Polygon": [g["coordinates"]], "MultiPolygon": g["coordinates"]}.get(t, [])
        for poly in polys:
            for r_i, ring in enumerate(poly):
                if len(ring) < 4:
                    flag("Ring mit weniger als 4 Punkten", i)
                elif ring[0] != ring[-1]:
                    flag("Ring nicht geschlossen", i)
                else:
                    cw = ring_sum(ring) > 0
                    if (r_i == 0 and cw) or (r_i > 0 and not cw):
                        flag("Ringrichtung falsch (Aussen muss gegen den Uhrzeigersinn)", i)
        if t in ("LineString",) and len(g["coordinates"]) < 2:
            flag("Linie mit weniger als 2 Punkten", i)
        try:
            s = shape(g)
            if not s.is_valid:
                flag("ungueltige Geometrie (Selbstueberschneidung o. ae.)", i)
            minx, miny, maxx, maxy = s.bounds
            if minx < -180 or maxx > 180 or miny < -85.0511 or maxy > 85.0511:
                flag("ausserhalb Web Mercator Bereich", i)
            if (maxx - minx) > 1.0 or (maxy - miny) > 1.0:
                flag("Feature spannt ueber mehr als 1 Grad (zu gross, in Teile zerlegen)", i)
        except Exception as e:
            flag("Geometriefehler " + str(e)[:40], i)
        for k, v in (f.get("properties") or {}).items():
            if not NAME_OK.match(k):
                flag("Attributname unzulaessig: " + k, i)
            if isinstance(v, (dict, list)):
                flag("Attribut ist Objekt/Array: " + k, i)
            if v is not None:
                nonnull[k] += 1
    allprops = {k for f in feats for k in (f.get("properties") or {})}
    for k in allprops:
        if nonnull[k] == 0:
            flag("Attribut nur null (wird verworfen): " + k)
    ids = [f.get("id") for f in feats if f.get("id") is not None]
    if len(ids) != len(set(ids)):
        flag("doppelte Feature IDs")
    status = "OK" if not issues else "PROBLEME"
    print(f"\n{path}: {len(feats)} Features, Typen {dict(types)} -> {status}")
    for k, v in issues.items():
        print(f"   {v:>6}x  {k}   (Beispiel Index {examples[k]})")


for p in sys.argv[1:]:
    check(p)
