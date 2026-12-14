#!/usr/bin/env python3
"""Laedt eine GeoJSON Datei als Tileset hoch und wartet auf das Ergebnis.
Aufruf: MAPBOX_SECRET_TOKEN=sk... python3 scripts/upload_geojson.py DATEI TILESET_ID [NAME]
Vorher: pip install requests boto3 ; Datei mit scripts/validate_geojson.py pruefen."""
import os, subprocess, sys, time
import boto3, requests

USER = os.environ.get("MAPBOX_USERNAME", "patricdreier")
def _schluesselbund():
    r = subprocess.run(["security", "find-generic-password", "-a", "patricdreier", "-s", "mapbox-secret-token", "-w"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return ""
    v = r.stdout.strip()
    if len(v) % 2 == 0 and all(c in "0123456789abcdefABCDEF" for c in v) and not v.startswith("sk."):
        v = bytes.fromhex(v).decode("utf-8", "ignore")
    return "".join(v.split()).strip('"')


TOKEN = os.environ.get("MAPBOX_SECRET_TOKEN") or _schluesselbund() or sys.exit("MAPBOX_SECRET_TOKEN fehlt")
path, tid = sys.argv[1], sys.argv[2]
name = (sys.argv[3] if len(sys.argv) > 3 else tid)[:64]
base = f"https://api.mapbox.com/uploads/v1/{USER}"
cred = requests.post(f"{base}/credentials?access_token={TOKEN}", timeout=60).json()
s3 = boto3.client("s3", region_name="us-east-1", aws_access_key_id=cred["accessKeyId"],
                  aws_secret_access_key=cred["secretAccessKey"], aws_session_token=cred["sessionToken"])
s3.upload_file(path, cred["bucket"], cred["key"])
up = requests.post(f"{base}?access_token={TOKEN}", json={"url": cred["url"], "tileset": f"{USER}.{tid}", "name": name}, timeout=60).json()
print("Upload", up.get("id"), "gestartet")
while True:
    st = requests.get(f"{base}/{up['id']}?access_token={TOKEN}", timeout=60).json()
    if st.get("complete") or st.get("error"):
        print("Ergebnis:", st.get("error") or "fertig", "| Tileset", f"{USER}.{tid}")
        break
    time.sleep(5)
print("Jetzt PRUEFEN: scripts/check_tileset.sh", f"{USER}.{tid}")
