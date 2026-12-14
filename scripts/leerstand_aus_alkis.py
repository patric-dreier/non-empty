#!/usr/bin/env python3
"""Leitet die Leerstandshinweise aus dem ALKIS Gebaeudeattribut »Zustand« her.

Nachbau des urspruenglichen Schritts (dessen Skript nicht erhalten ist), geschrieben am 14.12.2026.
Regel: Zustand 2000 (in ungenutztem Zustand), 2200 (verfallen, zerstoert) oder 2300 (teilweise zerstoert),
und mehr als ein Zehntel der Grundflaeche liegt auf einem Flurstueck des Liegenschaftsplans.
Vergleich mit data/berlin_leerstand_oeffentlich.geojson (Stand 03.11.2026): 264 der 274 Hinweise stimmen ueberein.
Die uebrigen lassen sich mit dieser Regel nicht herleiten, neun davon liegen auf keinem Flurstueck des Liegenschaftsplans.
Der Dienst liefert den heutigen Stand, spaetere Aufrufe koennen abweichen.

Aufruf nach scripts/fetch_sources.sh, aus dem Wurzelordner (braucht geopandas, pyogrio, shapely):
  python3 scripts/leerstand_aus_alkis.py
"""
import io, urllib.parse, urllib.request

import geopandas as gpd
import shapely

DIENST = "https://gdi.berlin.de/services/wfs/alkis_gebaeude"
ZUSTAENDE = [2000, 2200, 2300]
MINDESTANTEIL = 0.1


def gebaeude_mit_zustand():
    parameter = {"service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeNames": "alkis_gebaeude:gebaeude",
                 "outputFormat": "application/json", "srsName": "EPSG:25833", "cql_filter": "zus IS NOT NULL"}
    with urllib.request.urlopen(DIENST + "?" + urllib.parse.urlencode(parameter), timeout=300) as antwort:
        daten = gpd.read_file(io.BytesIO(antwort.read()))
    return daten.set_crs(25833, allow_override=True)


def main():
    gebaeude = gebaeude_mit_zustand()
    gebaeude = gebaeude[gebaeude["zus"].isin(ZUSTAENDE)].reset_index(drop=True)
    gebaeude.geometry = shapely.make_valid(gebaeude.geometry.values)

    flurstuecke = gpd.read_file("data/raw/berlin_liegenschaft.geojson").to_crs(25833)
    flurstuecke.geometry = shapely.make_valid(flurstuecke.geometry.values)

    anteil = {}
    for f, g in zip(*gebaeude.sindex.query(flurstuecke.geometry, predicate="intersects")):
        flaeche = gebaeude.geometry.iloc[g].intersection(flurstuecke.geometry.iloc[f]).area
        anteil[g] = anteil.get(g, 0) + flaeche

    auswahl = [g for g, flaeche in anteil.items() if flaeche / gebaeude.geometry.iloc[g].area > MINDESTANTEIL]
    ergebnis = gebaeude.iloc[sorted(auswahl)][["uuid", "zus", "bezzus", "bezgfk", "geometry"]].to_crs(4326)
    ergebnis.to_file("data/leerstand_hinweise_alkis.geojson", driver="GeoJSON")
    print(len(ergebnis), "Gebaeude nach data/leerstand_hinweise_alkis.geojson")


if __name__ == "__main__":
    main()
