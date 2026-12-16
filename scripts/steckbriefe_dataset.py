#!/usr/bin/env python3
"""Baut die Steckbriefe der 292 Leerstandsobjekte (Leerstand Tileset plus Angaben des Flurstuecks) und schreibt sie in ein Mapbox Dataset,
aus dem die Daten Ansicht der Seite sie laedt. Mehrfach ausfuehrbar: das Dataset wird mit gleichem Namen wiederverwendet, Objekte ueberschrieben.
Aufruf (venv mit geopandas, requests): python3 scripts/steckbriefe_dataset.py [DATASET_ID]
Eingabe: data/berlin_leerstand_oeffentlich_tiles.geojson, data/raw/berlin_oeffentlich_potenzial.geojson
Ausgabe: data/steckbriefe.geojson (Kopie) und das Dataset non-empty-steckbriefe."""
import json, os, subprocess, sys
import geopandas as gpd
import requests
from shapely.geometry import shape

USER = "patricdreier"
NAME = "non-empty-steckbriefe"

def token():
    r = subprocess.run(["security", "find-generic-password", "-a", "patricdreier", "-s", "mapbox-secret-token", "-w"], capture_output=True, text=True)
    v = r.stdout.strip()
    if len(v) % 2 == 0 and all(c in "0123456789abcdefABCDEF" for c in v) and not v.startswith("sk."):
        v = bytes.fromhex(v).decode("utf-8", "ignore")
    return "".join(v.split()).strip('"')

def datum(s):
    p = (s or "").split("-")
    return ".".join(reversed(p)) if len(p) == 3 else s

tiles = json.load(open("data/berlin_leerstand_oeffentlich_tiles.geojson"))
rows = []
for f in tiles["features"]:
    p = f["properties"]
    if p.get("darstellung") != "punkt":
        continue
    rows.append(dict(p, geometry=shape(f["geometry"])))
obj = gpd.GeoDataFrame(rows, crs=4326)
print("Objekte:", len(obj))

parz = gpd.read_file("data/raw/berlin_oeffentlich_potenzial.geojson")
cols = ["fsk", "flaeche_m2", "nutzung", "planungsraum", "quartiersmanagement", "sozialer_zusammenhalt", "bplan_festgesetzt", "bplan_im_verfahren", "geometry"]
j = gpd.sjoin(obj, parz[cols], how="left", predicate="within").drop_duplicates("id")
print("ohne Flurstueck:", int(j["fsk"].isna().sum()))

features = []
for _, r in j.iterrows():
    def s(k):
        v = r.get(k)
        return None if v is None or (isinstance(v, float) and v != v) else v
    dok = r["typ"] == "dokumentiert"
    seit = s("leerstand_seit")
    zusatz = (s("quelle") or "").split("abgerufen 2026-11-03", 1)
    zusatz = zusatz[1] if not dok and len(zusatz) > 1 else ""
    if dok:
        quelle = "Drucksache %s des Abgeordnetenhauses von Berlin, Stand %s." % ((s("quelle") or "").replace("Drs. ", ""), datum(s("quelldatum")))
    else:
        quelle = "Gebäude und Eigentum laut Liegenschaftskataster (abgerufen %s). Leerstand ist ein Hinweis aus dem Zustandsvermerk, nicht geprüft." % datum(s("quelldatum"))
        if zusatz.startswith(", und "):
            quelle += " Auch genannt in der " + zusatz[6:] + "."
        elif zusatz.startswith(". "):
            quelle += " " + zusatz[2:] + "."
    if seit and len(seit) == 4:   # nur das Jahr bekannt: die Liste zeigt Monat und Jahr, deshalb steht es in der Quelle
        quelle += " Leer seit %s." % seit
        seit = None
    bplan = ("%s, festgesetzt" % s("bplan_festgesetzt")) if s("bplan_festgesetzt") else (("%s, im Verfahren" % s("bplan_im_verfahren")) if s("bplan_im_verfahren") else None)
    foerder = s("quartiersmanagement") or s("sozialer_zusammenhalt")
    props = {
        "id": int(r["id"]), "name": s("name"), "typ": s("typ"), "beleg": "Drucksache" if dok else "Kataster",
        "eigentum": s("eigentum"), "bezirk": s("bezirk"),
        "groesse_m2": int(r["groesse_m2"]) if s("groesse_m2") else None,
        "seit": seit if seit and seit != "unbekannt" else None,
        "dauer": s("leerstand_dauer") if s("leerstand_dauer") != "unbekannt" else None,
        "nachnutzung": s("nachnutzung") if s("nachnutzung") != "Keine bekannt" else None,
        "konfidenz": s("konfidenz"),
        "lage": "Adresspunkt" if s("position") == "Adresspunkt" else "Gebäudeumriss aus dem Kataster",
        "quelle": quelle,
        "fsk": (s("fsk") or "").rstrip("_") or None,
        "fl_m2": int(r["flaeche_m2"]) if s("flaeche_m2") else None,
        "nutzung": s("nutzung"), "bplan": bplan, "foerder": foerder, "plr": s("planungsraum"),
    }
    props = {k: v for k, v in props.items() if v is not None}
    features.append({"type": "Feature", "id": str(int(r["id"])), "properties": props,
                     "geometry": {"type": "Point", "coordinates": [round(r.geometry.x, 6), round(r.geometry.y, 6)]}})
os.makedirs("data", exist_ok=True)
json.dump({"type": "FeatureCollection", "features": features}, open("data/steckbriefe.geojson", "w"), ensure_ascii=False)
print("Steckbriefe:", len(features), "Bytes:", os.path.getsize("data/steckbriefe.geojson"))

if "--nur-datei" in sys.argv:   # die Seite laedt die Datei aus dem Repository, das Dataset wird nicht mehr gebraucht
    sys.exit()
T = token()
base = "https://api.mapbox.com/datasets/v1/%s" % USER
ds = sys.argv[1] if len(sys.argv) > 1 else None
if not ds:
    liste = requests.get(base, params={"access_token": T}).json()
    ds = next((d["id"] for d in liste if d["name"] == NAME), None)
if not ds:
    ds = requests.post(base, params={"access_token": T}, json={"name": NAME, "description": "Steckbriefe der Leerstandsobjekte fuer die Daten Ansicht"}).json()["id"]
    print("Dataset angelegt:", ds)
else:
    print("Dataset:", ds)
fehler = 0
for f in features:
    r = requests.put("%s/%s/features/%s" % (base, ds, f["id"]), params={"access_token": T}, json=f)
    if r.status_code != 200:
        fehler += 1
        print("Fehler", f["id"], r.status_code, r.text[:120])
print("geschrieben:", len(features) - fehler, "Fehler:", fehler)
