"""Reichert die oeffentlichen Flurstuecke (Liegenschaftsplan) mit Sozialraum-, Foerder- und Planungsdaten an."""
import sys
import geopandas as gpd
import pandas as pd

D = sys.argv[1]
CRS = "EPSG:25833"


def load(name, cols, crs_in=None):
    g = gpd.read_file(f"{D}/{name}")
    if crs_in:
        g = g.set_crs(crs_in, allow_override=True)
    return g.to_crs(CRS)[cols + ["geometry"]]


lp = load("berlin_liegenschaft.geojson", ["fsk", "sch"])
lp["flaeche_m2"] = lp.area.round(0)
pts = lp.copy()
pts["geometry"] = lp.representative_point()


def join(pts, layer, mapping):
    src = layer.rename(columns=mapping)
    j = gpd.sjoin(pts[["geometry"]], src[list(mapping.values()) + ["geometry"]], how="left", predicate="within")
    j = j[~j.index.duplicated(keep="first")]
    return j[list(mapping.values())]


strut = load("src_strut.json", ["bezirk", "nutzung", "ststrname", "typklar"], CRS)


def dominant(lp, layer, cols):
    """Je Flurstueck die Stadtstrukturflaeche mit dem groessten Flaechenanteil (statt nur der Block unter dem Repraesentativpunkt).
    Grosse gemischte Flurstuecke (z.B. Tiergarten mit Teichen) wurden sonst nach einem Zufallspunkt als Gewaesser eingestuft."""
    a = lp[["geometry"]].reset_index().rename(columns={"index": "lid"})
    b = layer[cols + ["geometry"]]
    x = gpd.overlay(a, b, how="intersection", keep_geom_type=True)
    x["a"] = x.area
    x = x.sort_values("a", ascending=False).drop_duplicates("lid").set_index("lid")
    return x[cols]
mss = load("berlin_mss2023.geojson", ["plr_name", "si_v", "di_v"])
ug = load("berlin_umweltgerecht.geojson", ["kategorie"])
em = load("berlin_milieuschutz.geojson", ["gebietsname"])
qm = load("berlin_qm.geojson", ["gebietsname"])
sz = load("berlin_soz_zusammenhalt.geojson", ["gebietsname"])
bfs = load("src_bplan_fs.json", ["planname", "inhalt"], CRS)
biv = load("src_bplan_iv.json", ["planname"], CRS)

st_rp = join(pts, strut, {"bezirk": "bezirk", "nutzung": "nutzung", "ststrname": "strukturtyp", "typklar": "typ_detail"})
st_dom = dominant(lp, strut, ["bezirk", "nutzung", "ststrname", "typklar"]).rename(
    columns={"ststrname": "strukturtyp", "typklar": "typ_detail"})
# Strassen und Flaechen ausserhalb der Bloecke bleiben wie bisher (Repraesentativpunkt ohne Block); sonst gilt der groesste Flaechenanteil
im_block = st_rp["nutzung"].notna()
st = st_rp.copy()
umg = st.index[im_block & st.index.isin(st_dom.index)]
st.loc[umg, st_dom.columns] = st_dom.loc[umg, st_dom.columns].values
print("Nutzung geaendert gegenueber Repraesentativpunkt:", int((st.loc[umg, "nutzung"] != st_rp.loc[umg, "nutzung"]).sum()))
parts = [
    st,
    join(pts, mss, {"plr_name": "planungsraum", "si_v": "mss_status", "di_v": "mss_dynamik"}),
    join(pts, ug, {"kategorie": "umwelt_belastung"}),
    join(pts, em, {"gebietsname": "milieuschutz"}),
    join(pts, qm, {"gebietsname": "quartiersmanagement"}),
    join(pts, sz, {"gebietsname": "sozialer_zusammenhalt"}),
    join(pts, bfs, {"planname": "bplan_festgesetzt", "inhalt": "bplan_inhalt"}),
    join(pts, biv, {"planname": "bplan_im_verfahren"}),
]
out = pd.concat([lp.rename(columns={"sch": "eigentuemer"})] + parts, axis=1)

FLAECHE = {
    "Brachfläche, Mischbestand aus Wiesen, Gebüschen und Bäumen": 3,
    "Brachfläche, wiesenartiger Vegetationsbestand": 3,
    "Brachfläche, vegetationsfrei": 3,
    "Baustelle": 2,
    "Gemeinbedarfs- und Sondernutzung": 2,
    "Mischnutzung": 1,
    "Gewerbe- und Industrienutzung, großflächiger Einzelhandel": 1,
    "Kerngebietsnutzung": 1,
    "Wohnnutzung": 1,
    "Verkehrsfläche (ohne Straßen)": 1,
    "Stadtplatz / Promenade": 1,
}
out["p_flaeche"] = out["nutzung"].map(FLAECHE).fillna(0).astype(int)
out["p_sozial"] = out["mss_status"].map({"niedrig": 1, "sehr niedrig": 2}).fillna(0).astype(int) + \
    out["umwelt_belastung"].isin(["dreifach", "vierfach", "fünffach"]).astype(int)
out["p_foerderung"] = (out["quartiersmanagement"].notna() | out["sozialer_zusammenhalt"].notna()).astype(int) + \
    out["milieuschutz"].notna().astype(int)
out["potenzial"] = out["p_flaeche"] + out["p_sozial"] + out["p_foerderung"]
# Strassenland und Flaechen ausserhalb der Stadtstrukturbloecke sind kein Entwicklungspotenzial
out["strasse_oder_ohne_block"] = out["nutzung"].isna()
out.loc[out["strasse_oder_ohne_block"], "potenzial"] = 0
out["potenzial_klasse"] = pd.cut(out["potenzial"], [-1, 0, 2, 4, 99],
                                 labels=["keins", "gering", "mittel", "hoch"]).astype(str)

out = out.to_crs("EPSG:4326")
out["geometry"] = out.geometry.simplify(0.000005, preserve_topology=True)
# leere Geometrien entfernen, Aussenring gegen den Uhrzeigersinn (Mapbox Datenregeln)
import shapely
from shapely.geometry import MultiPolygon, Polygon, GeometryCollection


def nur_flaechen(g):
    """Ungueltige Ringe (Schleifen nach dem Vereinfachen) reparieren und nur Polygone behalten."""
    g = shapely.make_valid(g)
    if isinstance(g, (Polygon, MultiPolygon)):
        return g
    if isinstance(g, GeometryCollection):
        teile = [x for x in g.geoms if isinstance(x, (Polygon, MultiPolygon)) and not x.is_empty]
        polys = [p for t in teile for p in (t.geoms if isinstance(t, MultiPolygon) else [t])]
        return MultiPolygon(polys) if polys else Polygon()
    return Polygon()


# erst auf die Schreibgenauigkeit (6 Nachkommastellen) runden, dann reparieren: sonst entstehen beim Schreiben wieder Schleifen und leere Ringe
out["geometry"] = shapely.set_precision(out.geometry.values, 1e-6)
out["geometry"] = out.geometry.apply(nur_flaechen)
leer = out.geometry.isna() | out.geometry.is_empty | (out.geometry.area < 1e-13)
print("Leere Geometrien entfernt:", int(leer.sum()))
out = out[~leer].copy()
from shapely.geometry.polygon import orient


def orient_geom(g):
    if isinstance(g, Polygon):
        return orient(g, 1.0)
    if isinstance(g, MultiPolygon):
        return MultiPolygon([orient(p, 1.0) for p in g.geoms])
    return g


out["geometry"] = out.geometry.apply(orient_geom)
out.to_file(f"{D}/berlin_oeffentlich_potenzial.geojson", driver="GeoJSON", COORDINATE_PRECISION=6)

print(out["eigentuemer"].value_counts())
print(out["potenzial_klasse"].value_counts())
print(pd.crosstab(out["eigentuemer"], out["potenzial_klasse"]))
print("Strasse/ohne Block:", int(out["strasse_oder_ohne_block"].sum()))
print(out.sort_values("potenzial", ascending=False)[["eigentuemer", "bezirk", "nutzung", "planungsraum", "mss_status", "quartiersmanagement", "milieuschutz", "flaeche_m2", "potenzial"]].head(12).to_string())
