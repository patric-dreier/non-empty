# non-Empty

Atlas zu öffentlichen Grundstücken und Leerstand in Berlin. Die Karte zeigt, welche Flurstücke dem Land Berlin, dem Bund und anderen Bundesländern gehören, und welche Gebäude darauf als leerstehend belegt oder gemeldet sind.

Live: <https://non-empty.de> (Englisch: <https://non-empty.de/en>)

## Stand der Daten

Flächen: 11.11.2026. Leerstandshinweise: 03.11.2026.

* 75.092 Flurstücke: Land Berlin 69.667, Bund 5.318, andere Bundesländer 107.
* 292 Leerstandsobjekte (Stand 16.12.2026): 25 in Drucksachen des Abgeordnetenhauses belegt, 267 Hinweise aus dem Liegenschaftskataster (nicht geprüft).

## Datensätze

Von [daten.berlin.de](https://daten.berlin.de), alle unter Datenlizenz Deutschland Zero 2.0:

| Datensatz | Wofür |
|---|---|
| [Liegenschaftsplan](https://daten.berlin.de/datensaetze/liegenschaftsplan-wfs-938c0c01) | Eigentum an Flurstücken |
| [ALKIS Berlin Gebäude](https://daten.berlin.de/datensaetze/alkis-berlin-gebaude-wfs-728b368a) | Leerstandshinweise aus dem Attribut »Zustand« |
| [ALKIS Berlin Bezirke](https://daten.berlin.de/datensaetze/alkis-berlin-bezirke-wfs-ced31d7d) | Bezirksgrenzen |
| [Stadtstruktur (Umweltatlas) ab 2021](https://daten.berlin.de/datensaetze/stadtstruktur-umweltatlas-ab-2021-wfs-8065af3b) | Nutzung je Flurstück |
| [Bebauungsplanverfahren in Berlin](https://daten.berlin.de/datensaetze/bebauungsplanverfahren-in-berlin-wfs-4f574ea7) | Planungsrecht |
| [Sozialer Zusammenhalt und Quartiersmanagement](https://daten.berlin.de/datensaetze/sozialer-zusammenhalt-und-quartiersmanagement-wfs-2173f67d) | Förderkulissen |

In der Aufbereitung zusätzlich geladen, auf der Seite nicht als eigene Aussage gezeigt: [Erhaltungsverordnungsgebiete](https://daten.berlin.de/datensaetze/erhaltungsverordnungsgebiete-172-baugb-wfs-10ea6459), [Monitoring Soziale Stadtentwicklung 2023](https://daten.berlin.de/datensaetze/monitoring-soziale-stadtentwicklung-mss-2023-wfs-078ba40c), [Umweltgerechtigkeit 2023/2024](https://daten.berlin.de/datensaetze/umweltgerechtigkeit-2023-2024-umweltatlas-wfs-2d02ba21).

Weitere Quellen:

* Drucksachen des Abgeordnetenhauses von Berlin 19/19307, 19/24572, 19/24689, 19/26674, 19/26768, 19/27065 (dokumentierter Leerstand).
* Satellitenbild: Mapbox. Kartendaten: Mapbox und OpenStreetMap-Mitwirkende.

## Methode

1. Die Dienste des Geoportals werden abgerufen (`scripts/fetch_sources.sh`).
2. Die Datensätze werden in Python (geopandas, shapely) in ETRS89 / UTM 33N (EPSG:25833) verbunden (`scripts/build_potenzial.py`). Je Flurstück gilt die Nutzung mit dem größten Flächenanteil. Ein Flurstück gilt als von einem Bebauungsplan erfasst, wenn ein innerer Punkt im Plangebiet liegt.
3. Die Ergebnisse liegen als Mapbox Tilesets vor (`scripts/upload_geojson.py`, `scripts/tileset_potenzial_neu.sh`, `scripts/tileset_bezirke.sh`).
4. Die Seite zeichnet zwei Karten übereinander: unten das Satellitenbild, per WebGL in Grau und Blau umgerechnet, darüber nur die eigenen Daten (`style/non-empty-overlay.json`).

### Leerstand

* **Dokumentiert:** aus Drucksachen übernommen und über die Adresse verortet.
* **Hinweis:** Gebäude mit Zustandsvermerk im Kataster. Das ursprüngliche Abrufskript ist nicht erhalten. `scripts/leerstand_aus_alkis.py` baut den Schritt nach und trifft 264 der damals 274 Hinweise. Spätere Korrekturen und Ergänzungen von Hand stehen mit Begründung in `scripts/leerstand_korrekturen.py`.
* Steckbriefe, Kreise und Filterzähler: `scripts/leerstand_kreise_bauen.py`, `scripts/leerstand_eigentum_ergaenzen.py`, `scripts/steckbriefe_dataset.py`.
* Die Datenliste der Seite lädt `data/steckbriefe.geojson` direkt aus diesem Repository, ohne Token.
* **Kennzeichnung:** 34 Ruinen, 1 teilweise zerstörtes Gebäude und 80 Kleinbauten unter 50 m² sind auf der Seite markiert (zusammen 105 Hinweise), nichts ist ausgeblendet. `scripts/leerstand_bereinigen.py` gleicht die Hinweise mit den ALKIS Gebäuden ab, `scripts/kennzeichen_bauen.py` baut daraus den Baustein `quellcode/embeds/26.html`. Ergebnisse liegen lokal in `data/bereinigt/`.

### Grenzen der Daten

* Seit Oktober 2025 enthält der Liegenschaftsplan nur Flächen des Landes Berlin, des Bundes und anderer Bundesländer. Was die Karte nicht zeigt, ist nicht automatisch privat.
* Die Stadtstruktur unterscheidet Flächen erst ab etwa einem Hektar. Die Nutzung eines einzelnen Flurstücks ist eine Näherung.
* Die 292 Objekte sind keine Zählung des Leerstands in Berlin. Nur 6 der 25 dokumentierten Objekte tragen im Kataster einen entsprechenden Vermerk.
* Neun Hinweise liegen auf keinem Flurstück des Liegenschaftsplans.

## Aufbau des Repositorys

| Ordner | Inhalt |
|---|---|
| `web/` | Die Startseite als eigenständige HTML Seite mit Stil |
| `quellcode/` | Karten Code und die einzelnen Bausteine der Seite, lesbar getrennt |
| `scripts/` | Datenabruf, Aufbereitung, Upload, Export der Seite |
| `style/` | Mapbox Style der eigenen Kartenebenen |
| `data/` | Abgeleitete Daten: Leerstandsobjekte, Bezirke, belegte Zuständigkeiten |

Die veröffentlichte Seite ist im Baukasten Divhunt gebaut. `scripts/seite_exportieren.py` holt ihren Quellcode und legt ihn in `web/` und `quellcode/` ab.

## Selbst betreiben

1. In `web/index.html` `DEIN_MAPBOX_TOKEN` durch einen eigenen öffentlichen Mapbox Token ersetzen. `DEINE_UMAMI_ID` leer lassen oder durch eine eigene ersetzen.
2. Die Tilesets gehören zum Konto des Projekts. Für eine eigene Kopie die Daten mit den Skripten neu bauen, ins eigene Mapbox Konto laden und die Kennungen in `style/non-empty-overlay.json` und `web/index.html` anpassen.
3. Lokal starten:

```bash
python3 -m http.server 8000 --directory web
```

Für die Python Skripte: `pip install geopandas pyogrio shapely requests`.

## Werkzeuge und KI

Python, Mapbox GL JS, Mapbox Tiling Service, Divhunt, Figma. Claude (Anthropic) wurde eingesetzt für Datenaufbereitung, Code, Recherche, Textentwürfe und Übersetzung. Die Verantwortung für Inhalt und Daten liegt beim Projekt.

## Lizenzen

* **Code** (`web/`, `quellcode/`, `scripts/`, `style/`): [MIT](LICENSE).
* **Texte, Grafiken, Diagramme und zusammengestellte Daten:** [CC BY 4.0](LICENSE-INHALTE.md), Namensnennung »non-Empty, Patric Dreier«.

Nicht Teil dieser Lizenzen:

* Die Schriften ABC Areal (Dinamo) und GT Alpina Typewriter (Grilli Type) sind lizenzpflichtig und liegen nicht im Repository. Als offener Ersatz liegen in `web/fonts/` Archivo und Courier Prime bei, beide unter der SIL Open Font License (Texte in `web/fonts/Archivo-OFL.txt` und `web/fonts/CourierPrime-OFL.txt`). `web/stil.css` bindet sie per `@font-face` ein und nennt sie in der Schriftkette nach Areal beziehungsweise alpina. Wer die Seite ohne lizenzierte Schriften betreibt, sieht damit Archivo und Courier Prime statt Arial und Courier New.
* Mapbox GL JS, das Satellitenbild und die Mapbox Grundlagen stehen unter den Bedingungen von Mapbox.
* Die Ausgangsdaten stehen unter den oben genannten Lizenzen der jeweiligen Quelle. Zitate aus Literatur gehören ihren Autorinnen und Autoren.

## Kontakt

where@non-empty.de
