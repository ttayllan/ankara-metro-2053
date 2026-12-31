"""One length for every line, from the model's network, wherever a length is written: the register and the build order, the ridership table, the costs and the street map.

python3 tools/lengths.py           writes them into en1.html, tr1.html, the street map's plan.json and model/data/section_costs.json
python3 tools/lengths.py check     compares every place on page-en.html, page-tr.html and the map, and stops if two differ

A length runs along the plan's line from the middle of one station to the middle of the next. An official length that differs is only quoted in the register's "length basis" column."""
import csv, json, re, sys
from paths import WORK as W
# the rows of SEC on the pages, in order: line in the model, from, to, and the stations where the price per km changes; None: no track of its own; no stations: the whole line
ROWS = [r.split() for r in """A asti dikimevi|A sogutozu asti|A dikimevi natoyolu|A natoyolu kayas|A sogutozu odtum|M1 koru torekent|M1 koru yasm|M1 torekent yk1|M1 yasm dodurga1|M2 kizilay sehitler|M2 sehitler forum|M2 kizilay ilkbahar|M2 ilkbahar kirkkonaklar
|M3 gar ybu kuyubasi|AX|M4 konutkent devletmh|M4 devletmh tusas atamh|M5 turgutozal umitkoy|M5 seyhsamil turgutozal|M5 umitkoy mamak|M6 gar forum6|M6 forum6 END|M7 batikent belediye|M7 belediye natoyolu|M7 natoyolu yenibayindir|M7 batikent sincan|R|M8 iveosb sogutozu|M8 sogutozu END
|M9 iveosb END sehitler dogantepe9|M10 START END|B1 sincan kayas|B1 sincan START|B1 kayas END|B1P START END|B1K START END|T1 START END|T2 START END|T3 START END|T4 START END|T5 START END|T6 START END|T7 eryaman END|T7 START eryaman|T8 START END|T9 START END|T10 START END|T11 START END|T12 START END|T13 START END
|F1 kugulu yildizF|F1 yildizF END|TF1 START sentepeG|TF1 sentepeG END|TF2 START END|TF3 START END|TF4 START END""".replace("\n", "").split("|")]
UNIT = dict(T=(.100, .150), M=(.065, .095), L=(.030, .050), S=(.025, .045), R=(.006, .014), C=(.015, .030), K=(.075, .100), H=(.0875, .125)); FIXED = dict(F=(.05, .10), X=(0, 0), J=(.45, .75))              # as on the pages, billion $
YEARS = {"1": 6, "2": 6, "3": 8, "4": 7}                        # years in each phase
net = lambda: json.load(open(W + "model/data/network.json", encoding="utf-8"))["lines"]
def total(L, l): return sum(L[x]["stops"][-1][1] for x in ((l, "B1K", "B1P") if l == "B1" else (l,)))
def rows(L):
    """(line on the page, km, km of each price or None) for each row."""
    out = []
    for l, *s in ROWS:
        p = "B1" if l in ("B1K", "B1P") else l
        if not s: out.append((p, 0, None)); continue
        st = L[l]["stops"]; at = {}
        for k, v in st: at.setdefault(k, v)
        at.update(START=0., END=st[-1][1]); a, b = at[s[0]], at[s[1]]; cut = None
        if len(s) > 2: e = [a, *(at[x] for x in s[2:]), b]; cut = [round(abs(y - x), 3) for x, y in zip(e, e[1:])]
        out.append((p, round(abs(b - a), 3), cut))
    return out
RX = re.compile(r'\n  \["(\w+)", "(\w+)", ("(?:[^"\\]|\\.)*"), ([\d.]+), "(\d+)", "(\w+)", ("(?:[^"\\]|\\.)*")(?:, ("\w"|\[\[.*?\]\]))?\],')
def sec(t): i = t.index("const SEC = ["); return i, t.index("\n];", i) + 1
def costs(t):
    """Each row's line, km, phase and cost, from a page."""
    a, b = sec(t); out = []
    for l, s, n, km, k, ph, basis, u in RX.findall(t[a:b]):
        u = json.loads(u) if u else None; km = float(km)
        out.append((l, km, ph, None if not u else FIXED[u] if isinstance(u, str) and u in FIXED else tuple(sum(q * UNIT[w][z] for q, w in ([[km, u]] if isinstance(u, str) else u)) for z in (0, 1))))
    assert len(out) == len(ROWS), (len(out), len(ROWS)); return out
def phases(t):
    """Construction cost, billion $: phase 1, phases 2-4, all, the dearest phase a year; and km of new route, without the upgraded railways to Elmadağ and Polatlı."""
    f = lambda P: tuple(sum(c[z] for *_, p, c in costs(t) if c and p in P) for z in (0, 1)); y = max((tuple(v / n for v in f(p)), p) for p, n in YEARS.items())
    return {"1": f("1"), "24": f("234"), "all": f("1234"), "top": y, "route": sum(km for (l, *s), (_, km, p, c) in zip(ROWS, costs(t)) if c and l != "B1P" and s[:1] != ["kayas"])}
def rl(t): i = t.index("const RL=") + 9; j = t.index(";\n", i); return i, j, json.loads(t[i:j])
def put(t, L):
    a, b = sec(t); new = iter(rows(L))
    def one(m):
        l, km, cut = next(new); assert l == m[1]; u = m[8]
        if cut: v = json.loads(u); assert len(v) == len(cut); u = json.dumps([[q, w] for q, (_, w) in zip(cut, v)])
        return f'\n  ["{m[1]}", "{m[2]}", {m[3]}, {km:g}, "{m[5]}", "{m[6]}", {m[7]}' + (f", {u}" if u else "") + "],"
    s = RX.sub(one, t[a:b]); assert next(new, None) is None; t = t[:a] + s + t[b:]; i, j, o = rl(t)
    o["km"] = {l: 0 if l in ("AX", "R") else round(total(L, l), 3) for l in o["km"]}; o["sk"] = {l: round(total(L, l), 3) for l in o["sk"]}; t = t[:i] + json.dumps(o, ensure_ascii=False, separators=(",", ":")) + t[j:]
    i = t.index("const GAP = ") + 12; j = t.index(";\n", i); g = {}                                          # the directory's distances between stations; where two lines differ by a few metres, the first line's
    for l in json.loads(t[t.index("const SPAN = ") + 13:t.index(";\n", t.index("const SPAN = "))]):
        st = L[l]["stops"]
        for (a, x), (b, y) in zip(st, st[1:]):
            if f"{b}>{a}" not in g: g.setdefault(f"{a}>{b}", round(y - x, 3))
    return t[:i] + json.dumps(g, separators=(",", ":")) + t[j:]
def gaps(L, k):
    g = {}
    for l in ((k, "B1K", "B1P") if k == "B1" else (k,)):
        st = L[l]["stops"]
        for (a, x), (b, y) in zip(st, st[1:]): g[a, b] = g[b, a] = round(y - x, 3)
    return g
def main():
    L = net()
    for f in ("en1.html", "tr1.html"): t = open(W + f, encoding="utf-8").read(); open(W + f, "w", encoding="utf-8").write(put(t, L))
    p = W + "site/plan.json"; P = json.load(open(p, encoding="utf-8")); n = 0
    for l in P["lines"]:
        g = gaps(L, l["k"])
        for e in l["e"]: n += e[7] != g[e[0], e[1]]; e[7] = g[e[0], e[1]]
    open(p, "w", encoding="utf-8").write(json.dumps(P, ensure_ascii=False, separators=(",", ":"))); print("lengths changed on the map:", n)
    # the model's cost of each section that is a row of the register
    q = W + "model/data/section_costs.json"; C = json.load(open(q)); c = costs(open(W + "en1.html", encoding="utf-8").read()); ends = {(r["line"], r["from"], r["to"]) for r in csv.DictReader(open(W + "model/data/phases.csv", encoding="utf-8"))}; key = {}
    for (l, *s), v in zip(ROWS, c):
        if s and v[3]:
            x, y = (L[l]["stops"][0 if e == "START" else -1][0] if e in ("START", "END") else e for e in s[:2])
            if (l, "", "") in ends and s[:2] == ["START", "END"]: key[l + "|"] = v[3]
            for f, g in ((x, y), (y, x)):
                if (l, f, g) in ends: key[f"{l}|{f}"] = v[3]
    for k in C:
        if k in key and max(abs(x - y) for x, y in zip(C[k], key[k])) > .0101: print("cost", k, C[k], "->", [round(x + 1e-9, 2) for x in key[k]]); C[k] = [round(x + 1e-9, 2) for x in key[k]]
    json.dump(C, open(q, "w"))
def check():
    L = net(); bad = []; P = json.load(open(W + "site/plan.json", encoding="utf-8")); M = {}
    for l in P["lines"]: M[l["k"]] = M.get(l["k"], 0) + sum(e[7] for e in l["e"])                 # Başkentray is drawn in three parts
    for f in ("page-en.html", "page-tr.html"):
        t = open(W + f, encoding="utf-8").read(); o = rl(t)[2]; s = {}
        for l, km, *_ in costs(t): s[l] = s.get(l, 0) + km
        for l in o["km"]:
            k = total(L, l); v = dict(register=None if l in ("AX", "R") else s[l], ridership=o["km"][l] or o["sk"][l], map=M.get(l)); bad += [(f, l, k, n, x) for n, x in v.items() if x is not None and abs(x - k) > .0031]
        bad += [(f, a, x, y) for a, x, (_, y, _) in zip(ROWS, (c[1] for c in costs(t)), rows(L)) if abs(x - y) > .0011]
    if bad: raise SystemExit("different lengths: " + "\n".join(map(str, bad)))
    print("every line has one length in the register, the ridership table and the street map")
if __name__ == "__main__": check() if sys.argv[1:] == ["check"] else main()
