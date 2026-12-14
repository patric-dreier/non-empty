#!/usr/bin/env python3
"""Ergaenzt die Kreise im Leerstand Tileset um Zaehler je Eigentuemer, damit der Eigentuemerfilter im Leerstandsmenue exakt filtern kann.
Neue Schluessel c<G><D><N><E> (G, D, N wie in leerstand_kreise_bauen.py), E = b (Land Berlin), n (Bund), l (anderes Bundesland), u (nicht im Liegenschaftsplan).
Die alten Schluessel c<G><D><N> bleiben erhalten. Zusaetzlich eigentuemer = Liste der Eigentuemer Buchstaben im Kreis (zum Beispiel "bn").
Eingabe: data/berlin_leerstand_oeffentlich_tiles_v2.geojson, Ausgabe: ..._v3.geojson. Nur Standardbibliothek.
Danach: scripts/upload_geojson.py"""
import json
from collections import defaultdict
O = "data/"
d = json.load(open(O + "berlin_leerstand_oeffentlich_tiles_v2.geojson"))
feats = d["features"]
obj = {}
for f in feats:
    p = f["properties"]
    if p.get("darstellung") == "kreis":
        continue
    if p["id"] not in obj or f["geometry"]["type"] == "Point":
        obj[p["id"]] = p
def kombi(p):
    m2 = p.get("groesse_m2")
    g = "g" if (m2 or 0) > 2000 else "m" if (m2 or 0) >= 500 else "k"
    dd = "5" if p.get("leerstand_dauer") == "über 5 Jahre" else "x"
    n = {"Vergabe oder Interessenbekundung": "v", "Sanierung oder Prüfung": "s", "Zwischennutzung": "z", "Keine bekannt": "i"}.get(p.get("nachnutzung"), "a")
    return "c" + g + dd + n
E = {"Land Berlin": "b", "Bund": "n", "Anderes Bundesland": "l"}
n_kreise = 0
for f in feats:
    p = f["properties"]
    if p.get("darstellung") != "kreis":
        continue
    z = defaultdict(int)
    for i in p["objekte"].split(","):
        q = obj[int(i)]
        z[kombi(q) + E.get(q.get("eigentum"), "u")] += 1
    p.update(z)
    p["eigentuemer"] = "".join(sorted({k[-1] for k in z}))
    n_kreise += 1
json.dump(d, open(O + "berlin_leerstand_oeffentlich_tiles_v3.geojson", "w"), ensure_ascii=False)
print("Kreise ergaenzt:", n_kreise)
