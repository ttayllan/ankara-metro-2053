"""Builds the website repository from the artifacts' files: plan pages, street map in both languages, GeoJSON and the model."""
import json, os, shutil
from paths import REPO as R, WORK as W
M = W + "site/"
# plan pages: the artifact page plus the site's links
NAV = '<style>.sitenav{display:flex;justify-content:flex-end;gap:8px;flex-wrap:wrap;max-width:1200px;margin:0 auto;padding:10px 16px 0;font:500 13px/1 var(--font-body,"IBM Plex Sans",system-ui,sans-serif)}.sitenav a{color:var(--ink);text-decoration:none;border:1px solid var(--rule);background:var(--paper);border-radius:999px;padding:7px 12px}.sitenav a:hover{border-color:var(--accent);color:var(--accent)}</style><nav class="sitenav" aria-label="Site">%s</nav>'
LINKS = {"en": '<a href="map.html">Street map</a><a href="tr.html" lang="tr" hreflang="tr">Türkçe</a>', "tr": '<a href="harita.html">Sokak haritası</a><a href="index.html" lang="en" hreflang="en">English</a>'}
OUT = {"en": "index.html", "tr": "tr.html"}
def to_site(t, lang):
    assert t.startswith("<!doctype html><html><head>") and t.count("<style>.toc{") == 1
    return t.replace("<!doctype html><html><head>", f'<!doctype html><html lang="{lang}"><head>', 1).replace("<style>.toc{", NAV % LINKS[lang] + "<style>.toc{", 1)
def from_site(t, lang):
    a, b = f'<!doctype html><html lang="{lang}"><head>', NAV % LINKS[lang]; assert t.startswith(a) and t.count(b) == 1
    return t.replace(a, "<!doctype html><html><head>", 1).replace(b, "", 1)
def geojson(P):
    Y = ["2025", "2032", "2038", "2046", "2053"]; ME = {m["k"]: m for m in P["meta"]}; xy = lambda x, y: [round(31.9 + x * 2e-5, 5), round(39.4 + y * 2e-5, 5)]; nm = lambda s: P["st"][s][0]
    ST = dict(op=("Operating", "op", ""), uc=("Under construction", "uc", "10 6"), pl=("Planned", "pl", "14 8"), ct=("Contracted", "pl", "14 8"), pr=("Proposed in this plan", "pr", "2 9")); KD = dict(t="mapped railway track", s="suggested, along streets", o="official route, as mapped", f="indicative curve", x="direct between stations")
    F, op, at = [], {}, {}
    for l in P["lines"]:
        k = l["k"]; m = ME[k]; w = 3 if k[0] in "TFG" or k in ("R", "AX") else 5
        for a, b, st, ph, c, _, kd, km in l["e"]:
            x = y = 0; g = []
            for i in range(0, len(c), 2): x += c[i]; y += c[i + 1]; g.append(xy(x, y))
            at.setdefault(a, g[0]); at.setdefault(b, g[-1]); s, code, dash = ST[st]; n = f"{m['b'][0]}: {nm(a)} – {nm(b)}"
            for z in (a, b): op.setdefault(z, {}); op[z][k] = min(ph, op[z].get(k, 9))
            F.append(dict(type="Feature", geometry=dict(type="LineString", coordinates=g), properties={"name": n, "description": f"{m['n'][0]}\n{s} · {Y[ph]}", "fromId": a, "toId": b, "line": k, "badge": m["b"][0], "lineName": m["n"][0], "status": s, "statusCode": code, "opens": Y[ph], "phase": ph, "from": nm(a), "to": nm(b), "km": km, "route": KD[kd], "stroke": m["c"][0], "stroke-width": w, "_umap_options": {"color": m["c"][0], "weight": w, "opacity": 1, "dashArray": dash}}))
    order = list(ME)
    for z, o in op.items():
        if z not in ("gar", "kuyubasi", "esenboga"): o.pop("AX", None)
        o = {k: o[k] for k in sorted(o, key=order.index)}; real = [k for k in o if k not in ("AX", "R")]; v = P["st"][z]; f = min(o.values()); big = len(real) > 1
        F.append(dict(type="Feature", geometry=dict(type="Point", coordinates=at[z]), properties={"name": v[0], "description": " · ".join(f"{ME[k]['b'][0]} {Y[p]}" for k, p in o.items()), "id": z, "station": v[0], "lines": ", ".join(ME[k]["b"][0] for k in o), "lineKeys": list(o), "interchange": big, "opens": Y[f], "phase": f, "lineOpens": {k: Y[p] for k, p in o.items()}, "residents1km2053": v[3][0], "feederArea2053": v[3][1], "entriesPerDay2053": v[3][2], "indicativeName": "i" in v[1], "marker-color": "#16201E" if big else ME[real[0]]["c"][0], "marker-size": "medium" if big else "small"}))
    print("features", len(F), "stations", len(op)); return json.dumps(dict(type="FeatureCollection", name="Ankara Metro 2053", features=F), ensure_ascii=False, separators=(",", ":"))
if __name__ == "__main__":
    for lang, out in OUT.items(): open(R + out, "w", encoding="utf-8").write(to_site(open(W + f"page-{lang}.html", encoding="utf-8").read(), lang))
    os.makedirs(R + "map", exist_ok=True)
    for f in os.listdir(M): shutil.copy(M + f, R + "map/" + f)                       # one script and one set of data for both languages
    open(R + "ankara-metro-2053.geojson", "w", encoding="utf-8").write(geojson(json.load(open(M + "plan.json", encoding="utf-8"))))
    shutil.rmtree(R + "model", ignore_errors=True); shutil.copytree(W + "model", R + "model", ignore=shutil.ignore_patterns("__pycache__", "cache", "*.so", "*.log")); open(R + "model/.gitignore", "w").write("__pycache__/\ncache/\n*.so\n")
