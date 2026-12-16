#!/usr/bin/env python3
"""Korrekturen und Ergaenzungen der Leerstandsobjekte vom 16.12.2026. Mehrfach ausfuehrbar, Ids bleiben stabil.

Entfernt:   26, 27, 35 (Haus der Statistik: Sanierung laut BIM am 17.12.2025 abgeschlossen, Kataster noch nicht nachgefuehrt)
Geaendert:  24 (Haus A, Ausbau laeuft), 39, 161, 175 (jetzt durch Drs. 19/24689 belegt),
            91, 92, 173, 232, 239 (bleiben Hinweis, stehen zusaetzlich in der Leerstandsliste der BIM, Stand 23.10.2023)
Neu:        293 bis 296, Umrisse aus ALKIS Gebaeude
Danach:     leerstand_kreise_bauen.py, leerstand_eigentum_ergaenzen.py, steckbriefe_dataset.py --nur-datei,
            leerstand_bereinigen.py, kennzeichen_bauen.py, kontakt_bauen.py, Upload von ..._tiles_v3.geojson
Braucht geopandas, shapely, requests."""
import json
import geopandas as gpd
import requests
from shapely.geometry import mapping, shape
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

ORDNER = "data/"
WFS = "https://gdi.berlin.de/services/wfs/alkis_gebaeude"
WEG = {26, 27, 35}
D1 = {"quelle": "Drs. 19/24689", "quelldatum": "2026-01-22", "typ": "dokumentiert", "konfidenz": "A", "kataster_bestaetigt": "ja"}
BIM = {"quelle": "ALKIS Zustand, abgerufen 2026-11-03, und Leerstandsliste der BIM, Hauptausschuss 19/1211 vom 23.10.2023"}
AENDERN = {
    24: {"nachnutzung": "Sanierung oder Prüfung",
         "quelle": "ALKIS Zustand, abgerufen 2026-11-03. Haus A wird laut hausderstatistik.org bis Ende 2026 für Kunst, Soziales und Bildung ausgebaut"},
    39: {**D1, "leerstand_dauer": "über 5 Jahre"},
    161: {**D1, "leerstand_dauer": "über 5 Jahre"},
    175: {**D1, "leerstand_seit": "2024-08", "leerstand_dauer": "unter 5 Jahre"},
    91: BIM, 92: BIM, 173: BIM, 232: BIM, 239: BIM,
}
NEU = [
    (293, "Baerwaldstraße 64 bis 67, Baerwaldbad", "Friedrichshain-Kreuzberg", "Land Berlin", "2017", "über 5 Jahre", "Sanierung oder Prüfung",
     "Drs. 19/24689", "2026-01-22", (391600, 5817180, 391760, 5817320), ["DEBE02YY400001bR", "DEBE02YY400001x3"]),
    (294, "Klandorfer Straße 19 und 21", "Marzahn-Hellersdorf", "Land Berlin", "unbekannt", "über 5 Jahre", "Vorhaltefläche für eine Straße",
     "Drs. 19/24689", "2026-01-22", (403000, 5825690, 403120, 5825760), ["Klandorfer Straße 19", "Klandorfer Straße 21"]),
    (295, "Glambecker Ring 56", "Marzahn-Hellersdorf", "Land Berlin", "unbekannt", "über 5 Jahre", "Vorhaltefläche für eine Schule",
     "Drs. 19/24689", "2026-01-22", (403590, 5823600, 403650, 5823660), ["Glambecker Ring 56"]),
    (296, "Körnerstraße 52, Stadtbad Steglitz", "Steglitz-Zehlendorf", "nicht im Liegenschaftsplan", "unbekannt", "unbekannt",
     "Vergabe oder Interessenbekundung", "Drs. 19/24572", "2025-12-19", (386380, 5813330, 386520, 5813520),
     ["DEBE06YYB000062M", "DEBE06YYB000081Z", "DEBE06YYB00008wJ", "DEBE06YYB0000fMP", "DEBE06YYB0000T7Q"]),
]


def klasse(m):
    return "über 2000 m²" if m > 2000 else "500 bis 2000 m²" if m >= 500 else "100 bis 500 m²" if m >= 100 else "unter 100 m²"


def umrisse(box, wahl):
    r = requests.get(WFS, params={"service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeNames": "alkis_gebaeude:gebaeude",
                                  "outputFormat": "application/json", "srsName": "EPSG:25833", "bbox": ",".join(map(str, box)) + ",EPSG:25833"}, timeout=90)
    treffer = [f for f in r.json()["features"] if f["properties"]["uuid"] in wahl or f["properties"]["namlag"] in wahl]
    assert len(treffer) == len(wahl), (wahl, len(treffer))
    teile = []
    for f in treffer:
        g = shape(f["geometry"])
        teile += list(g.geoms) if g.geom_type == "MultiPolygon" else [g]
    return teile


def main():
    neu_basis, neu_tiles = [], []
    for nr, name, bezirk, eig, seit, dauer, nach, quelle, stand, box, wahl in NEU:
        teile = umrisse(box, wahl)
        m2 = round(sum(t.area for t in teile))
        wgs = [orient(t) for t in gpd.GeoSeries(teile, crs=25833).to_crs(4326)]
        p = {"name": name, "typ": "dokumentiert", "eigentum": eig, "bezirk": bezirk, "groesse_m2": m2, "groesse_klasse": klasse(m2),
             "leerstand": "ja", "leerstand_seit": seit, "leerstand_dauer": dauer, "nachnutzung": nach, "position": "ALKIS-Gebäude",
             "quelle": quelle, "quelldatum": stand, "konfidenz": "A", "oeffentlich": "ja", "id": nr, "kataster_bestaetigt": "nein"}
        punkt = max(wgs, key=lambda t: t.area).representative_point()
        neu_basis.append({"type": "Feature", "properties": dict(p), "geometry": mapping(unary_union(wgs))})
        neu_tiles.append({"type": "Feature", "properties": dict(p, darstellung="punkt"), "geometry": mapping(punkt)})
        neu_tiles += [{"type": "Feature", "properties": dict(p, darstellung="flaeche"), "geometry": mapping(t)} for t in wgs]
        print(nr, name, m2, "m2,", len(wgs), "Umrisse")
    ids_neu = {n[0] for n in NEU}
    for datei, dazu in (("berlin_leerstand_oeffentlich.geojson", neu_basis), ("berlin_leerstand_oeffentlich_tiles.geojson", neu_tiles)):
        d = json.load(open(ORDNER + datei))
        d["features"] = [f for f in d["features"] if f["properties"].get("id") not in WEG | ids_neu]
        for f in d["features"]:
            f["properties"].update(AENDERN.get(f["properties"].get("id"), {}))
        d["features"] += dazu
        json.dump(d, open(ORDNER + datei, "w"), ensure_ascii=False)
        print(datei, len(d["features"]))


if __name__ == "__main__":
    main()
