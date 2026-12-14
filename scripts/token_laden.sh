# Wird von den Skripten per "source" geladen. Holt MAPBOX_SECRET_TOKEN aus dem macOS Schluesselbund, falls nicht gesetzt.
# Einmalig speichern (Token wird versteckt abgefragt): security add-generic-password -a patricdreier -s mapbox-secret-token -U -w
# Der Schluesselbund liefert Werte mit Zeilenumbruechen als Hex zurueck; das wird hier zurueckgewandelt und bereinigt.
if [ -z "${MAPBOX_SECRET_TOKEN:-}" ]; then
  _roh="$(security find-generic-password -a patricdreier -s mapbox-secret-token -w 2>/dev/null || true)"
  if [[ "$_roh" =~ ^[0-9a-fA-F]+$ ]] && (( ${#_roh} % 2 == 0 )) && [[ "$_roh" != sk.* ]]; then
    _roh="$(printf '%s' "$_roh" | xxd -r -p)"
  fi
  MAPBOX_SECRET_TOKEN="$(printf '%s' "$_roh" | tr -d '[:space:]"')"
  export MAPBOX_SECRET_TOKEN
  unset _roh
fi
