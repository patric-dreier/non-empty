#!/usr/bin/env bash
# Baut das Bezirke Tileset (patricdreier.bezirke_v1, Quellebene bezirke_v1) per Mapbox Tiling Service aus data/bezirke_v1.geojson.
# Felder: rolle (grenze = Flaeche, name = Namenspunkt), name. Aufruf: scripts/tileset_bezirke.sh
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/token_laden.sh"
T="${MAPBOX_SECRET_TOKEN:?Token fehlt}"; U="patricdreier"; ID="bezirke_v1"; TILESET="$U.$ID"
HERE="$(cd "$(dirname "$0")/.." && pwd)"; W="$(mktemp -d)"
python3 -I - "$HERE/data/bezirke_v1.geojson" "$W/q.ldgeojson" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
with open(sys.argv[2], "w") as f:
    for ft in d["features"]:
        f.write(json.dumps(ft, ensure_ascii=False, separators=(",", ":")) + "\n")
print("Zeilen:", len(d["features"]))
PY
curl -sf -X POST "https://api.mapbox.com/tilesets/v1/sources/$U/$ID?access_token=$T" -F "file=@$W/q.ldgeojson" -o "$W/a.json"; cat "$W/a.json"; echo
cat > "$W/r.json" <<R
{"version":1,"layers":{"$ID":{"source":"mapbox://tileset-source/$U/$ID","minzoom":0,"maxzoom":12,"features":{"simplification":1},"tiles":{"layer_size":2500}}}}
R
# Tileset anlegen (existiert es schon, wird das Rezept per PATCH ersetzt)
if ! curl -sf -X POST "https://api.mapbox.com/tilesets/v1/$TILESET?access_token=$T" -H "Content-Type: application/json" \
     -d "{\"recipe\":$(cat "$W/r.json"),\"name\":\"Bezirke Berlin\"}" -o "$W/c.json"; then
  curl -sf -X PATCH "https://api.mapbox.com/tilesets/v1/$TILESET/recipe?access_token=$T" -H "Content-Type: application/json" --data-binary "@$W/r.json" -o /dev/null
fi
curl -sf "https://api.mapbox.com/tilesets/v1/$TILESET/recipe?access_token=$T" | grep -q "$ID" && echo "Rezept ok" || { echo "Rezept NICHT gesetzt"; exit 1; }
curl -sf -X POST "https://api.mapbox.com/tilesets/v1/$TILESET/publish?access_token=$T" -o "$W/p.json"; cat "$W/p.json"; echo
JOB="$(python3 -I -c 'import json,sys;print(json.load(open(sys.argv[1]))["jobId"])' "$W/p.json")"
while true; do
  sleep 10
  curl -sf "https://api.mapbox.com/tilesets/v1/$TILESET/jobs/$JOB?access_token=$T" -o "$W/j.json"
  ST="$(python3 -I -c 'import json,sys;print(json.load(open(sys.argv[1]))["stage"])' "$W/j.json")"
  echo "Job: $ST"; case "$ST" in success|failed) break;; esac
done
python3 -I -c 'import json,sys;d=json.load(open(sys.argv[1]));print("Fehler:",d.get("errors"));print("Warnungen:",d.get("warnings"))' "$W/j.json"
