#!/usr/bin/env bash
# Prueft, ob ein Tileset wirklich Kacheln liefert. Aufruf: MAPBOX_TOKEN=pk_oder_sk... scripts/check_tileset.sh patricdreier.xxxx [z x y]
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/token_laden.sh"
ID="$1"; Z="${2:-10}"; X="${3:-549}"; Y="${4:-335}"   # Standard: Berlin Mitte
T="${MAPBOX_TOKEN:-${MAPBOX_SECRET_TOKEN:?Token fehlt}}"
curl -s "https://api.mapbox.com/v4/$ID.json?access_token=$T" | python3 -c "import json,sys; d=json.load(sys.stdin); print('Antwort:', d.get('message') or {'name':d.get('name'),'bounds':d.get('bounds'),'layer':[v['id'] for v in d.get('vector_layers',[])]})"
echo -n "Kachel $Z/$X/$Y: "; curl -s -o /dev/null -w "%{http_code} %{size_download} Bytes\n" "https://api.mapbox.com/v4/$ID/$Z/$X/$Y.mvt?access_token=$T"
echo "(200 = ok. 404 direkt nach dem Upload heisst oft nur: noch in Verarbeitung, nach einigen Minuten erneut pruefen.)"
