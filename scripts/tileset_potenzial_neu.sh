#!/usr/bin/env bash
# Baut das Potenzial Tileset (Mapbox Tiling Service) mit neuer Datei neu auf.
# 1. Datei als Tileset Quelle hochladen (zeilenweises GeoJSON), 2. Rezept setzen (layer_size 2500, sonst werden bei Zoom 8 bis 11 Flaechen
#    verworfen, Warnung W201), 3. veroeffentlichen und auf das Ergebnis warten.
# Aufruf: scripts/tileset_potenzial_neu.sh DATEI.geojson QUELLEN_ID
# Beispiel: scripts/tileset_potenzial_neu.sh data/raw/berlin_oeffentlich_potenzial.geojson potenzial_v2
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/token_laden.sh"
DATEI="$1"; QUELLE="$2"
T="${MAPBOX_SECRET_TOKEN:?Token fehlt}"
U="patricdreier"
TILESET="$U.vpvlxsxch84i"
LAYER="8lyktq46lyn6rfule1b5"
HERE="$(cd "$(dirname "$0")" && pwd)"
W="$(mktemp -d)"

# altes Rezept sichern
curl -sf "https://api.mapbox.com/tilesets/v1/$TILESET/recipe?access_token=$T" -o "$HERE/../styles/tileset_potenzial_rezept_vorher_$(date +%Y-%m-%d_%H%M%S).json"

python3 -I - "$DATEI" "$W/quelle.ldgeojson" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1]))
with open(sys.argv[2], "w") as f:
    for ft in d["features"]:
        f.write(json.dumps(ft, ensure_ascii=False, separators=(",", ":")) + "\n")
print("Zeilen:", len(d["features"]))
EOF

echo "Quelle $QUELLE hochladen ..."
curl -sf -X POST "https://api.mapbox.com/tilesets/v1/sources/$U/$QUELLE?access_token=$T" -F "file=@$W/quelle.ldgeojson" -o "$W/quelle_antwort.json"
cat "$W/quelle_antwort.json"; echo

cat > "$W/rezept.json" <<EOF
{"version": 1, "layers": {"$LAYER": {"source": "mapbox://tileset-source/$U/$QUELLE", "minzoom": 0, "maxzoom": 12,
  "features": {"simplification": 1}, "tiles": {"layer_size": 2500}}}}
EOF
# Rezept aendern geht nur mit PATCH (PUT wird ohne Fehler ignoriert) und danach immer zuruecklesen
curl -sf -X PATCH "https://api.mapbox.com/tilesets/v1/$TILESET/recipe?access_token=$T" -H "Content-Type: application/json" --data-binary "@$W/rezept.json" -o /dev/null
curl -sf "https://api.mapbox.com/tilesets/v1/$TILESET/recipe?access_token=$T" | grep -q "$QUELLE" && grep -q 2500 "$W/rezept.json" && echo "Rezept gesetzt (geprueft)" || { echo "Rezept NICHT gesetzt"; exit 1; }
curl -sf -X POST "https://api.mapbox.com/tilesets/v1/$TILESET/publish?access_token=$T" -o "$W/publish.json"
cat "$W/publish.json"; echo
JOB="$(python3 -I -c 'import json,sys;print(json.load(open(sys.argv[1]))["jobId"])' "$W/publish.json")"
while true; do
  sleep 10
  curl -sf "https://api.mapbox.com/tilesets/v1/$TILESET/jobs/$JOB?access_token=$T" -o "$W/job.json"
  ST="$(python3 -I -c 'import json,sys;d=json.load(open(sys.argv[1]));print(d["stage"])' "$W/job.json")"
  echo "Job $JOB: $ST"
  case "$ST" in success|failed) break;; esac
done
python3 -I -c 'import json,sys;d=json.load(open(sys.argv[1]));print("Fehler:",d.get("errors"));print("Warnungen:",d.get("warnings"))' "$W/job.json"
