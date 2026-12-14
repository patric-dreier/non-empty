#!/usr/bin/env bash
# Holt alle Rohdaten aus den Berliner WFS Diensten nach data/raw (dauert einige Minuten, Liegenschaftsplan ca. 70 MB).
set -euo pipefail
cd "$(dirname "$0")/../data/raw"
B="https://gdi.berlin.de/services/wfs"
get() { # Datei Dienst Layer EPSG
  echo "-> $1"
  curl -sf --retry 2 -m 290 "$B/$2?service=WFS&version=2.0.0&request=GetFeature&typeNames=$3&outputFormat=application/json&srsName=EPSG:$4" -o "$1"
}
get berlin_liegenschaft.geojson   liegenschaftsplan               liegenschaftsplan:liegenschaftsplan                         4326
get berlin_milieuschutz.geojson   erhaltungsverordnungsgebiete    erhaltungsverordnungsgebiete:erhaltgeb_em                   4326
get berlin_qm.geojson             sozialer_zusammenhalt           sozialer_zusammenhalt:a_quartiersmanagementgebiete          4326
get berlin_soz_zusammenhalt.geojson sozialer_zusammenhalt         sozialer_zusammenhalt:b_sozialer_zusammenhalt               4326
get berlin_mss2023.geojson        mss_2023                        mss_2023:mss2023_indizes_542                                4326
get berlin_umweltgerecht.geojson  ua_umweltgerechtigkeit2023      ua_umweltgerechtigkeit2023:z_gesamt_umwelt2023              4326
get src_bezirke.json              alkis_bezirke                   alkis_bezirke:bezirksgrenzen                                4326
get src_strut.json                ua_stadtstruktur_2021           ua_stadtstruktur_2021:b_stadtstruktur_differenziert_2021    25833
get src_bplan_fs.json             bplan                           bplan:b_bp_fs                                               25833
get src_bplan_iv.json             bplan                           bplan:a_bp_iv                                               25833
echo "fertig"
