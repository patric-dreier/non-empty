#!/usr/bin/env python3
"""Holt den Quellcode der veroeffentlichten Seite non-empty.de und legt ihn in web/ und quellcode/ ab.

Die Seite ist in Divhunt gebaut. Dieses Skript liest nur, was der Browser ohnehin bekommt (HTML, Seitenbaum, CSS),
und entfernt dabei Karten Token, Statistik Kennung und die lizenzpflichtigen Schriften.
Nur Standardbibliothek. Aufruf aus dem Wurzelordner: python3 scripts/seite_exportieren.py
"""
import html, json, pathlib, re, urllib.request

SEITE = "https://non-empty.de/"
WURZEL = pathlib.Path(__file__).resolve().parent.parent
LEER = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


def holen(url):
    anfrage = urllib.request.Request(url, headers={"User-Agent": "non-empty-export"})
    return urllib.request.urlopen(anfrage, timeout=60).read().decode("utf-8")


def bereinigen(text):
    text = re.sub(r"\b[pst]k\.ey[A-Za-z0-9._-]+", "DEIN_MAPBOX_TOKEN", text)
    text = re.sub(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", "DEINE_UMAMI_ID", text)
    text = re.sub(r"('data-code', ')[A-Za-z0-9]{20,}", r"\1DEINE_PIRSCH_ID", text)
    return text


def main():
    seite = holen(SEITE)
    buendel = holen(re.search(r'src="(https://divhunt-site\.b-cdn\.net/w/\d+/\d+/2\.js)"', seite).group(1))
    core = holen(re.search(r'href="(https://divhunt-site\.b-cdn\.net/w/\d+/\d+/core\.css)"', seite).group(1))

    start = re.search(r"components\.tags\.ItemsArrayAdd\(", buendel).end()
    eintraege, _ = json.JSONDecoder().raw_decode(buendel, start)
    kinder = {}
    for e in eintraege:
        kinder.setdefault(e[3], []).append(e)

    quellcode = WURZEL / "quellcode"
    (quellcode / "embeds").mkdir(parents=True, exist_ok=True)
    for alt in (quellcode / "embeds").glob("*.html"):
        alt.unlink()
    zaehler = [0]

    def sprache(feld):
        werte = feld.get("DE") or feld.get("EN") or {}
        return werte.get("1", "")

    def bauen(e):
        _id, _, tag, _, _, _, texte, attribute, klassen = e[:9]
        inhalt = sprache(texte or {})
        if tag == "embed":
            zaehler[0] += 1
            code = bereinigen(inhalt)
            (quellcode / "embeds" / f"{zaehler[0]:02d}.html").write_text(code.rstrip() + "\n", encoding="utf-8")
            return f'<div class="t{_id} dh-embed">{code}</div>'
        attrs = dict((attribute or {}).get("1", {}))
        # Divhunt vergibt je Element zusaetzlich die Klasse t<Nummer>, daran haengen Lage und Groesse
        attrs["class"] = " ".join([f"t{_id}"] + (klassen or {}).get("1", []))
        a = "".join(f' {k}="{html.escape(str(v), quote=True)}"' for k, v in attrs.items())
        unter = sorted(kinder.get(_id, []), key=lambda k: k[12])
        if tag == "body":
            return "\n".join(bauen(k) for k in unter)
        if tag in LEER:
            return f"<{tag}{a}>"
        return f"<{tag}{a}>{html.escape(inhalt, quote=False)}{''.join(bauen(k) for k in unter)}</{tag}>"

    koerper = next(e for e in eintraege if e[2] == "body")
    baum = bauen(koerper)

    (WURZEL / "web").mkdir(exist_ok=True)
    (WURZEL / "web" / "stil.css").write_text(re.sub(r"@font-face\s*\{[^}]*\}", "", core), encoding="utf-8")

    # Eigener Code am Ende der Seite: Stil, Satellitenfilter, die zwei Karten Container und das Karten Skript
    anfang = seite.rindex("<style", 0, seite.index("#ne-sat, #ne-karte"))
    ende = seite.index("</script>", seite.index("new mapboxgl.Map", anfang)) + len("</script>")
    karte = bereinigen(seite[anfang:ende])
    (quellcode / "karte.html").write_text(karte.strip() + "\n", encoding="utf-8")

    seite_neu = f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>non/Empty</title>
<link rel="stylesheet" href="https://api.mapbox.com/mapbox-gl-js/v3.9.0/mapbox-gl.css">
<script src="https://api.mapbox.com/mapbox-gl-js/v3.9.0/mapbox-gl.js"></script>
<link rel="stylesheet" href="stil.css">
</head>
<body>
<main>
{baum}
</main>
{karte}
</body>
</html>
"""
    (WURZEL / "web" / "index.html").write_text(seite_neu, encoding="utf-8")
    print(f"{len(eintraege)} Elemente, {zaehler[0]} Embeds, {len(core)} Zeichen CSS, Karte {len(karte)} Zeichen")


if __name__ == "__main__":
    main()
