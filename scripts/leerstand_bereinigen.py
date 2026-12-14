#!/usr/bin/env python3
"""Kennzeichnet die Leerstandshinweise aus dem Kataster: Zustand, Gebaeudefunktion, Ruine, Kleinbau.

Es wird nichts entfernt und nichts ueberschrieben, die Ergebnisse liegen in data/bereinigt/.
Jeder Hinweis wird dem ALKIS Gebaeude mit der groessten Ueberdeckung zugeordnet (Dienst alkis_gebaeude, heutiger Stand).

pruefgruppe, in dieser Rangfolge:
  belegt                        Leerstand aus einer Drucksache
  ruine                         Zustand 2200 (verfallen, zerstoert)
  ausserhalb_liegenschaftsplan  Gebaeude liegt auf keinem Flurstueck des Liegenschaftsplans
  kleinbau                      Grundflaeche unter 50 m2
  hinweis                       alle uebrigen

Aufruf aus dem Wurzelordner (braucht geopandas, shapely):
  python3 scripts/leerstand_bereinigen.py
"""
import collections, csv, datetime, json, os, urllib.parse, urllib.request

import geopandas as gpd
import shapely

DIENST = "https://gdi.berlin.de/services/wfs/alkis_gebaeude"
ORDNER = "data/"
ZIEL = "data/bereinigt/"
KLEINBAU_M2 = 50
ABRUF = datetime.date.today().isoformat()


def alkis():
    parameter = {"service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeNames": "alkis_gebaeude:gebaeude",
                 "outputFormat": "application/json", "srsName": "EPSG:25833", "cql_filter": "zus IS NOT NULL"}
    with urllib.request.urlopen(DIENST + "?" + urllib.parse.urlencode(parameter), timeout=300) as antwort:
        daten = gpd.GeoDataFrame.from_features(json.load(antwort)["features"], crs=25833)
    daten.geometry = shapely.make_valid(daten.geometry.values)
    return daten


def zuordnen(hinweise, gebaeude):
    """id -> ALKIS Zeile mit der groessten Ueberdeckung (mindestens zur Haelfte)."""
    treffer = {}
    for objekt, geom in zip(hinweise["id"], hinweise.geometry):
        bestes, wert = None, 0.5
        for i in gebaeude.sindex.query(geom, predicate="intersects"):
            anderes = gebaeude.geometry.iloc[i]
            iou = anderes.intersection(geom).area / anderes.union(geom).area
            if iou > wert:
                bestes, wert = gebaeude.iloc[i], iou
        if bestes is not None:
            treffer[int(objekt)] = bestes
    return treffer


def merkmale(p, a):
    if p["typ"] == "dokumentiert":
        return {"pruefgruppe": "belegt"}
    groesse = p.get("groesse_m2") or 0
    m = {"kleinbau": "ja" if groesse < KLEINBAU_M2 else "nein", "kataster_abruf": ABRUF}
    if a is None:
        m["kataster_zustand"], m["ruine"] = "kein Vermerk mehr", "nein"
    else:
        m["kataster_zustand"] = a["bezzus"]
        m["ruine"] = {2200: "ja", 2300: "teilweise"}.get(int(a["zus"]), "nein")
        funktion = a.get("bezgfk")
        m["kataster_funktion"] = "nicht bekannt" if not funktion or funktion.startswith("Nach Quellenlage") else funktion
        if isinstance(a.get("nam"), str) and a["nam"].strip():
            m["kataster_name"] = a["nam"].strip()
    if m["ruine"] == "ja":
        m["pruefgruppe"] = "ruine"
    elif p.get("eigentum") == "nicht im Liegenschaftsplan":
        m["pruefgruppe"] = "ausserhalb_liegenschaftsplan"
    elif m["kleinbau"] == "ja":
        m["pruefgruppe"] = "kleinbau"
    else:
        m["pruefgruppe"] = "hinweis"
    return m


def main():
    basis = json.load(open(ORDNER + "berlin_leerstand_oeffentlich.geojson"))
    hinweise = gpd.GeoDataFrame.from_features(
        [f for f in basis["features"] if f["properties"]["typ"] == "kataster_hinweis"], crs=4326).to_crs(25833)
    hinweise.geometry = shapely.make_valid(hinweise.geometry.values)
    treffer = zuordnen(hinweise, alkis())

    neu = {f["properties"]["id"]: merkmale(f["properties"], treffer.get(f["properties"]["id"])) for f in basis["features"]}

    os.makedirs(ZIEL, exist_ok=True)
    for quelle, name in ((ORDNER + "berlin_leerstand_oeffentlich.geojson", "berlin_leerstand_oeffentlich.geojson"),
                         (ORDNER + "berlin_leerstand_oeffentlich_tiles.geojson", "berlin_leerstand_oeffentlich_tiles.geojson"),
                         ("data/steckbriefe.geojson", "steckbriefe.geojson")):
        daten = json.load(open(quelle))
        for f in daten["features"]:
            # Kreise fassen mehrere Objekte zusammen und bleiben unveraendert
            if f["properties"].get("darstellung") != "kreis":
                f["properties"].update(neu[f["properties"]["id"]])
        json.dump(daten, open(ZIEL + name, "w"), ensure_ascii=False)

    with open(ZIEL + "pruefliste.csv", "w", newline="", encoding="utf-8-sig") as datei:
        spalten = ["id", "name", "bezirk", "eigentum", "groesse_m2", "pruefgruppe", "kataster_zustand",
                   "kataster_funktion", "kataster_name", "breite", "laenge"]
        tabelle = csv.DictWriter(datei, spalten, delimiter=";", extrasaction="ignore")
        tabelle.writeheader()
        for f in basis["features"]:
            p = f["properties"]
            if p["typ"] != "kataster_hinweis":
                continue
            punkt = shapely.geometry.shape(f["geometry"]).representative_point()
            tabelle.writerow({**p, **neu[p["id"]], "breite": round(punkt.y, 6), "laenge": round(punkt.x, 6)})

    print("zugeordnet:", len(treffer), "von", len(hinweise))
    print(dict(collections.Counter(m["pruefgruppe"] for m in neu.values())))


if __name__ == "__main__":
    main()
