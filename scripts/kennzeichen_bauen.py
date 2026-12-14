#!/usr/bin/env python3
"""Baut das Embed, das Ruinen und Kleinbauten kennzeichnet: Karten Popup, gestrichelte Kontur, Daten fuer die Liste.

Eingabe:  data/bereinigt/steckbriefe.geojson   (scripts/leerstand_bereinigen.py)
Ausgabe:  data/bereinigt/embed_kennzeichnung.html   Text eines neuen Embeds fuer Divhunt (Limit 20.000 Zeichen)
Aufruf:   python3 scripts/kennzeichen_bauen.py      (nur Standardbibliothek)

Die Datenliste (Embed »Daten zum Leerstand«) liest window.neKennzeichen.kurz(id) und .zeilen(id).
"""
import json

EN = {
    "nicht bekannt": "not known",
    "Gebäude für Wirtschaft oder Gewerbe": "Commercial or industrial building",
    "Gebäude für kulturelle Zwecke": "Cultural building",
    "Freizeit- und Vergnügungsstätte": "Leisure facility",
    "Hochschulgebäude (Fachhochschule, Universität)": "University building",
    "Allgemein bildende Schule": "General school",
    "Berufsbildende Schule": "Vocational school",
    "Wohnhaus": "House", "Wohngebäude": "Residential building",
    "Lagerhalle, Lagerschuppen, Lagerhaus": "Warehouse",
    "Garage": "Garage", "Schuppen": "Shed", "Kiosk": "Kiosk", "Museum": "Museum", "Stall": "Stable",
    "Kinderkrippe, Kindergarten, Kindertagesstätte": "Day nursery",
    "Gebäude für Sportzwecke": "Sports building", "Sport-, Turnhalle": "Sports hall",
    "Land- und forstwirtschaftliches Betriebsgebäude": "Farm or forestry building",
    "Bürogebäude": "Office building", "Verwaltungsgebäude": "Administrative building",
    "Umformer": "Transformer building",
    "Gebäude für Gewerbe und Industrie": "Commercial or industrial building",
    "Sonstiges Gebäude für Gewerbe und Industrie": "Other commercial or industrial building",
    "Gebäude für öffentliche Zwecke": "Public building",
    "Theater, Oper": "Theatre or opera house", "Stellwerk, Blockstelle": "Signal box",
    "Polizei": "Police building", "Wohngebäude mit Handel und Dienstleistungen": "Residential with shops and services",
    "Justizvollzugsanstalt": "Prison", "Gericht": "Court", "Kühlhaus": "Cold store", "Fabrik": "Factory",
    "Gemischt genutztes Gebäude mit Wohnen": "Mixed use with housing", "Gebäude im Freibad": "Building at an outdoor pool",
    "Veranstaltungsgebäude": "Event building", "Gebäude für Vorratshaltung": "Storage building",
    "Gebäude für soziale Zwecke": "Social facility", "Trauerhalle": "Funeral hall", "Kapelle": "Chapel",
    "Gebäude zur Versorgung": "Utility building", "Gebäude zur Elektrizitätsversorgung": "Power supply building",
    "Gaststätte, Restaurant": "Restaurant", "Hotel, Motel, Pension": "Hotel or guest house",
    "Gebäude für Handel und Dienstleistungen": "Retail and services building",
    "Studenten-, Schülerwohnheim": "Student residence", "Jugendherberge": "Youth hostel",
    "Wohngebäude mit Gemeinbedarf": "Residential with community use", "Feuerwehr": "Fire station",
}

VORLAGE = r"""<style>
/* Kennzeichnung Ruine und Kleinbau im Karten Popup und in der Datenliste */
.ne-pop-kennz{margin:0 0 8px;line-height:1.25}
.ne-pop-kennz__m{font-weight:700}
.ne-pop-kennz__l{display:block}
.ne-daten__kennz{display:block;overflow:hidden;text-overflow:ellipsis;font-weight:400;font-size:13px}
/* Gekennzeichnete Zeilen duerfen zweizeilig sein, die feste Zeilenhoehe gilt fuer sie nicht */
main .ne-daten__zeile:has(.ne-daten__kennz){height:auto;padding:2px 0}
</style>
<script>
(function () {
  // Gebaut mit scripts/kennzeichen_bauen.py aus den Kataster Angaben (ALKIS Gebaeude). Nichts wird entfernt, nur gekennzeichnet.
  // A = je Gebaeudeart [deutsch, englisch, Objekt Ids], R = Ruinen, TZ = teilweise zerstoert, KL = Kleinbauten unter 50 m2
  __DATEN__
  // o = je Objekt Id [Ruine (1 ja, 2 teilweise), Kleinbau, Gebaeudeart]
  var K = { f: [], o: {} };
  A.forEach(function (a, n) { K.f.push([a[0], a[1]]); a[2].split(' ').forEach(function (i) { K.o[i] = [0, 0, n]; }); });
  [[R, 0, 1], [TZ, 0, 2], [KL, 1, 1]].forEach(function (x) { x[0].split(' ').forEach(function (i) { if (K.o[i]) K.o[i][x[1]] = x[2]; }); });
  var en = /^[/]en([/]|$)/.test(location.pathname) || (document.documentElement.lang || '').toLowerCase().indexOf('en') === 0;
  function T(de, e) { return en ? e : de; }
  function daten(id) {
    var o = K.o[String(id)];
    return o ? { ruine: o[0], klein: o[1], art: K.f[o[2]][en ? 1 : 0] } : null;
  }
  function kurz(id) {
    var d = daten(id), t = [];
    if (!d) return '';
    if (d.ruine === 1) t.push(T('Ruine', 'Ruin'));
    if (d.ruine === 2) t.push(T('teilweise zerstört', 'partly destroyed'));
    if (d.klein) t.push(T('Kleinbau', 'Small building'));
    return t.join(', ');
  }
  function lang(id) {
    var d = daten(id), t = [];
    if (!d) return '';
    if (d.ruine === 1) t.push(T('Ruine, laut Kataster verfallen oder zerstört', 'Ruin, listed as derelict or destroyed'));
    if (d.ruine === 2) t.push(T('laut Kataster teilweise zerstört', 'Listed as partly destroyed'));
    if (d.klein) t.push(T('Kleinbau unter 50 m²', 'Small building under 50 m²'));
    return t.join('. ');
  }
  function zeilen(id) {
    var d = daten(id);
    if (!d) return [];
    return [[T('Kennzeichnung', 'Marked as'), lang(id)], [T('Gebäudeart laut Kataster', 'Building type in the land register'), d.art]];
  }
  window.neKennzeichen = { daten: daten, kurz: kurz, zeilen: zeilen };
  function el(tag, klasse, text) { var e = document.createElement(tag); if (klasse) e.className = klasse; if (text !== undefined) e.textContent = text; return e; }
  function popupZeile(id) {
    var z = el('div', 'ne-pop-kennz');
    if (lang(id)) z.appendChild(el('span', 'ne-pop-kennz__m', lang(id)));
    z.appendChild(el('span', 'ne-pop-kennz__l', T('Gebäudeart: ', 'Building type: ') + daten(id).art));
    return z;
  }

  // Karte: gestrichelte Kontur um Ruinen und Kleinbauten. Sie folgt dem Leerstand Filter.
  var VORBILD = 'g1-leerstand-gebaeude-flaeche', EBENE = 'g2b-leerstand-kennzeichnung', PUNKTE = 'g3-leerstand-hinweis-punkt';
  var markiert = Object.keys(K.o).filter(function (i) { return K.o[i][0] || K.o[i][1]; }).map(Number);
  var MEINE = ['all', ['==', ['get', 'darstellung'], 'flaeche'], ['in', ['to-number', ['get', 'id']], ['literal', markiert]]];
  var stand = '';
  function ebene(m) {
    if (!m.getLayer(VORBILD)) return;
    if (!m.getLayer(EBENE)) {
      stand = '';
      m.addLayer({ id: EBENE, type: 'line', source: m.getLayer(VORBILD).source, 'source-layer': 'leerstand_oeff_v1', minzoom: 13, filter: MEINE,
        paint: { 'line-color': '#000000', 'line-width': 2, 'line-dasharray': [2, 1.5] } }, m.getLayer(PUNKTE) ? PUNKTE : undefined);
    }
    var f = m.getFilter(VORBILD), sicht = m.getLayoutProperty(VORBILD, 'visibility') || 'visible';
    var neu = JSON.stringify([f, sicht]);
    if (neu === stand) return;
    stand = neu;
    m.setFilter(EBENE, f ? ['all', f, MEINE] : MEINE);
    m.setLayoutProperty(EBENE, 'visibility', sicht);
  }

  // Welche Objekte stehen im Popup? Wie beim Kontakt: beim Klick die Objekte unter dem Zeiger merken.
  var ids = [];
  function idsBei(m, e) {
    var L = [VORBILD, PUNKTE].filter(function (i) { return m.getLayer(i); });
    var f = m.queryRenderedFeatures(e.point, { layers: L })[0];
    if (!f) return [];
    if (f.layer.id === VORBILD) return [String(f.properties.id)];
    return String(f.properties.objekte || '').split(',').filter(Boolean);
  }
  function verbinde() {
    var m = window.neMap;
    if (!m) return false;
    if (m._neKennz) return true;
    m._neKennz = true;
    m.on('click', function (e) { ids = idsBei(m, e); });
    m.on('idle', function () { ebene(m); });
    m.on('styledata', function () { if (m.getLayer(EBENE)) ebene(m); });
    try { ebene(m); } catch (e) {}
    return true;
  }
  if (!verbinde()) {
    window.addEventListener('ne-karte-bereit', verbinde);
    var n = 0, t = setInterval(function () { if (verbinde() || n++ > 60) clearInterval(t); }, 500);
  }
  var KOPF = /^(Öffentliche Fläche|Public area|Leerstandsobjekte|Vacant properties|[0-9]+ Leerstandsobjekte auf einem Flurstück|[0-9]+ vacant properties on one parcel)$/;
  function ergaenze(wurzel) {
    if (!wurzel.querySelectorAll) return;
    var titel = [].filter.call(wurzel.querySelectorAll('.ne-pop-titel'), function (x) { return !KOPF.test(x.textContent.replace(/\s+/g, ' ').trim()); });
    if (!titel.length || titel.some(function (x) { return x.getAttribute('data-kennz'); })) return;
    titel.forEach(function (x) { x.setAttribute('data-kennz', '1'); });
    // Nur bei eindeutiger Zuordnung, sonst lieber keine Zeile als eine falsche
    if (titel.length !== ids.length) return;
    titel.forEach(function (x, i) {
      if (!daten(ids[i])) return;
      var ref = x.nextSibling;
      if (ref && ref.classList && ref.classList.contains('ne-pop-mehr')) ref = ref.nextSibling;
      x.parentNode.insertBefore(popupZeile(ids[i]), ref);
    });
  }
  new MutationObserver(function (liste) {
    liste.forEach(function (x) { [].forEach.call(x.addedNodes, function (n) { if (n.nodeType === 1) ergaenze(n); }); });
  }).observe(document.body, { childList: true, subtree: true });
})();
</script>
"""


def main():
    objekte = [f["properties"] for f in json.load(open("data/bereinigt/steckbriefe.geojson"))["features"]]
    arten, je = [], {}
    for p in objekte:
        if p["typ"] != "kataster_hinweis":
            continue
        art = p.get("kataster_funktion") or "nicht bekannt"
        if art not in arten:
            arten.append(art)
        je[str(p["id"])] = [{"ja": 1, "teilweise": 2}.get(p["ruine"], 0), 1 if p["kleinbau"] == "ja" else 0, arten.index(art)]
    fehlt = [a for a in arten if a not in EN]
    if fehlt:
        raise SystemExit("Ohne englischen Namen: " + ", ".join(fehlt))
    q = lambda t: json.dumps(t, ensure_ascii=False)
    ids = lambda bed: " ".join(i for i, v in je.items() if bed(v))
    zeilen = ",\n    ".join("[%s,%s,%s]" % (q(a), q(EN[a]), q(ids(lambda v: v[2] == n))) for n, a in enumerate(arten))
    daten = "var A = [\n    %s\n  ];\n  var R = %s;\n  var TZ = %s;\n  var KL = %s;" % (
        zeilen, q(ids(lambda v: v[0] == 1)), q(ids(lambda v: v[0] == 2)), q(ids(lambda v: v[1] == 1)))
    text = VORLAGE.replace("__DATEN__", daten)
    open("data/bereinigt/embed_kennzeichnung.html", "w").write(text)
    print(len(je), "Objekte,", sum(1 for v in je.values() if v[0] or v[1]), "gekennzeichnet,", len(text), "Zeichen")


if __name__ == "__main__":
    main()
