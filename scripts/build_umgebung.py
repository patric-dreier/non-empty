"""Baut zwei Deckdatensaetze fuer die Umgebung: Gruenflaechen und Gewaesser, Strassen.
Quellen: Stadtstruktur 2021 differenziert (Umweltatlas) und Detailnetz Strassenabschnitte (Geoportal Berlin), EPSG:25833.
Aufruf: python3 -I scripts/build_umgebung.py struktur.json strassen.json ausgabe_gruen_wasser.geojson ausgabe_strassen.geojson
Strassen sind Linien und werden je Klasse in Flaechen gepuffert (Breite ungefaehr, nur zum Ueberdecken gedacht)."""
import json
import sys

from pyproj import Transformer
from shapely.geometry import mapping, shape
from shapely.geometry.polygon import orient
from shapely.ops import transform

struktur, strassen, aus_gruen, aus_strassen = sys.argv[1:5]
to_4326 = Transformer.from_crs("EPSG:25833", "EPSG:4326", always_xy=True).transform


def raus(g, p, datei_features):
    g = transform(to_4326, g)
    teile = list(g.geoms) if g.geom_type.startswith("Multi") else [g]
    for t in teile:
        if t.is_empty or t.geom_type != "Polygon":
            continue
        if not t.is_valid:
            t = t.buffer(0)
            if t.is_empty or t.geom_type != "Polygon":
                continue
        datei_features.append({"type": "Feature", "properties": p, "geometry": mapping(orient(t, 1.0))})


def schreiben(pfad, features):
    json.dump({"type": "FeatureCollection", "features": features}, open(pfad, "w"), ensure_ascii=False,
              separators=(",", ":"))
    print(pfad, len(features), "Features")


# Gruenflaechen und Gewaesser
ART = {
    "Park / Grünfläche": ("Grünfläche", "Park und Grünfläche"),
    "Wald": ("Grünfläche", "Wald"),
    "Kleingartenanlage": ("Grünfläche", "Kleingartenanlage"),
    "Friedhof": ("Grünfläche", "Friedhof"),
    "Grünland": ("Grünfläche", "Grünland"),
    "Ackerland": ("Grünfläche", "Ackerland"),
    "Gewässer": ("Gewässer", "Gewässer"),
}
out = []
for f in json.load(open(struktur))["features"]:
    n = f["properties"].get("nutzung")
    if n not in ART or not f["geometry"]:
        continue
    g = shape(f["geometry"]).simplify(1.0, preserve_topology=True)
    gruppe, art = ART[n]
    raus(g, {"gruppe": gruppe, "art": art, "bezirk": f["properties"].get("bezirk") or "unbekannt"}, out)
schreiben(aus_gruen, out)

# Strassen: Halbbreite in Metern je Klasse (I Autobahn und Stadtautobahn bis V Nebenstrasse)
HALB = {"I": 12.0, "II": 9.0, "III": 7.0, "IV": 6.0, "V": 4.5}
NUR = {"STRA", "PLAT", "PSTR"}
out = []
for f in json.load(open(strassen))["features"]:
    p = f["properties"]
    if not f["geometry"] or p.get("strassenklasse2") not in NUR or (p.get("verkehrsebene") or 0) < 0:
        continue
    halb = HALB.get(p.get("strassenklasse1"))
    if not halb:
        continue
    g = shape(f["geometry"]).buffer(halb, quad_segs=3)
    raus(g.simplify(0.5), {"klasse": p["strassenklasse1"], "name": p.get("strassenname") or "", "bezirk": p.get("bezirk") or "unbekannt"}, out)
schreiben(aus_strassen, out)
