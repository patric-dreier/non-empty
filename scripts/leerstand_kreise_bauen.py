#!/usr/bin/env python3
"""Erzeugt aus den Leerstandsobjekten die Kreis Punkte fuer die Karte: ein Kreis je Flurstueck (mehrere Objekte auf demselben
Flurstueck bekommen einen gemeinsamen Kreis), Objekte ohne Flurstueck im Liegenschaftsplan bekommen je einen eigenen Kreis.
Jeder Kreis traegt Zaehler je Filterkombination (Groesse x Dauer x Nachnutzung), damit die Seite exakt filtern kann:
ein Kreis bleibt sichtbar, solange mindestens ein Objekt darin die Filter besteht.
Schluessel c<G><D><N>: G = g (ueber 2.000 m2), m (500 bis 2.000), k (kleiner oder unbekannt); D = 5 (ueber 5 Jahre) oder x (sonst);
N = v (Vergabe), s (Sanierung), z (Zwischennutzung), i (keine Angabe), a (anderes).
Aufruf: python3 scripts/leerstand_kreise_bauen.py  (braucht geopandas, pyogrio, shapely)
Eingabe: data/berlin_leerstand_oeffentlich_tiles.geojson, data/raw/berlin_liegenschaft.geojson
Ausgabe: data/berlin_leerstand_oeffentlich_tiles_v2.geojson (alte Objekte unveraendert plus Kreise, darstellung = kreis)"""
import json, sys
from collections import defaultdict
import geopandas as gpd
from shapely.geometry import shape, Point, mapping

ORDNER = "data/"
EIN = ORDNER + "berlin_leerstand_oeffentlich_tiles.geojson"
AUS = ORDNER + "berlin_leerstand_oeffentlich_tiles_v2.geojson"

d = json.load(open(EIN))
feats = d["features"]
alt = [f for f in feats if f["properties"].get("darstellung") != "kreis"]
objekte = {}   # id -> Eigenschaften und Punkt
formen = defaultdict(list)   # id -> Geometrien (Gebaeudeumriss oder Punkt) fuer die Ausdehnung des Kreises
for f in alt:
    p = f["properties"]
    g = shape(f["geometry"])
    formen[p["id"]].append(g)
    pt = g if f["geometry"]["type"] == "Point" else g.representative_point()
    if p["id"] not in objekte or f["geometry"]["type"] == "Point":
        objekte[p["id"]] = (p, pt)
print("Objekte:", len(objekte))

pts = gpd.GeoDataFrame([{"id": i, "geometry": pt} for i, (p, pt) in objekte.items()], crs=4326).to_crs(25833)
parz = gpd.read_file("data/raw/berlin_liegenschaft.geojson").set_crs(4326, allow_override=True).to_crs(25833)
j = gpd.sjoin(pts, parz[["fsk", "geometry"]], how="left", predicate="within").drop_duplicates("id")
fsk = dict(zip(j["id"], j["fsk"]))

gruppen = defaultdict(list)
for i in objekte:
    schluessel = fsk.get(i) if isinstance(fsk.get(i), str) else "einzeln-%s" % i
    gruppen[schluessel].append(i)

def kombi(p):
    m2 = p.get("groesse_m2")
    g = "g" if (m2 or 0) > 2000 else "m" if (m2 or 0) >= 500 else "k"
    dd = "5" if p.get("leerstand_dauer") == "über 5 Jahre" else "x"
    n = {"Vergabe oder Interessenbekundung": "v", "Sanierung oder Prüfung": "s", "Zwischennutzung": "z", "Keine bekannt": "i"}.get(p.get("nachnutzung"), "a")
    return "c" + g + dd + n

import math
def meter(lon, lat, x, y):   # grobe Entfernung in m (Berlin)
    return math.hypot((x - lon) * 111320 * math.cos(math.radians(lat)), (y - lat) * 110540)

kreise = []
for nr, (schl, ids) in enumerate(sorted(gruppen.items(), key=lambda kv: min(kv[1])), start=1):
    ps = [objekte[i] for i in ids]
    x = sum(pt.x for _, pt in ps) / len(ps)
    y = sum(pt.y for _, pt in ps) / len(ps)
    radius = 0
    for i in ids:
        for g in formen[i]:
            koords = list(g.exterior.coords) if g.geom_type == "Polygon" else [(g.x, g.y)]
            radius = max([radius] + [meter(x, y, a, b) for a, b in koords])
    skala = round(min(4.0, max(1.0, (radius + 15) / 90)), 2)   # 90 m Radius entsprechen dem Kreis aus dem Figma Frame
    zaehler = defaultdict(int)
    for p, _ in ps:
        zaehler[kombi(p)] += 1
    eig = {
        "darstellung": "kreis", "gruppe": nr, "anzahl": len(ids), "skala": skala,
        "typ": "dokumentiert" if any(p.get("typ") == "dokumentiert" for p, _ in ps) else "kataster_hinweis",
        "bezirk": ps[0][0].get("bezirk") or "", "fsk": schl if not schl.startswith("einzeln") else "",
        "objekte": ",".join(str(i) for i in sorted(ids)),
    }
    eig.update(zaehler)
    kreise.append({"type": "Feature", "properties": eig, "geometry": {"type": "Point", "coordinates": [round(x, 6), round(y, 6)]}})
out = kreise
print("Kreise:", len(out), "davon mit mehreren Objekten:", sum(1 for f in out if f["properties"]["anzahl"] > 1))
json.dump({"type": "FeatureCollection", "features": alt + out}, open(AUS, "w"), ensure_ascii=False)
print("geschrieben:", AUS)
