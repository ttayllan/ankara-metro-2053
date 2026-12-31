"""Puts the new routes of M9, M10 and T2 on the street map, with Ehlibeyt under Çetin Emeç Bulvarı for M5, M8 and the Ring, and TF2's last span to the moved Esertepe. Reads plan-old.json (the map before this round) and routes.json; writes site/plan.json."""
import json, math, os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "..")); from paths import WORK as W
P = json.load(open(W + "plan-old.json", encoding="utf-8")); G = json.load(open(H + "/routes.json")); N = json.load(open(W + "model/data/network.json", encoding="utf-8")); S = N["stations"]
grid = lambda p: (round((p[1] - 31.9) / 2e-5), round((p[0] - 39.4) / 2e-5)); KX, KY = 85.4, 111.
def pack(g):
    z = [grid(p) for p in g]; z = [z[0]] + [b for a, b in zip(z, z[1:]) if a != b]; f = [*z[0]]
    for u, v in zip(z, z[1:]): f += [v[0] - u[0], v[1] - u[1]]
    return f
def split(line, pts):
    """The line cut at the point nearest to each station, in order."""
    X = [(p[1] * KX, p[0] * KY) for p in line]; out, lo, cuts = [], 0, []
    for q in pts:
        x, y = q[1] * KX, q[0] * KY; best = None
        for i in range(lo, len(X) - 1):
            (a, b), (c, d) = X[i], X[i + 1]; L2 = (c - a) ** 2 + (d - b) ** 2; t = 0 if not L2 else max(0, min(1, ((x - a) * (c - a) + (y - b) * (d - b)) / L2)); e = math.hypot(a + t * (c - a) - x, b + t * (d - b) - y)
            if best is None or e < best[0] - 1e-9: best = (e, i, t)
        assert best[0] < .03, (q, best); cuts.append((best[1], best[2])); lo = best[1]
    at = lambda i, t: [line[i][z] + t * (line[i + 1][z] - line[i][z]) for z in (0, 1)]
    for (i, t), (j, u) in zip(cuts, cuts[1:]): out.append([at(i, t)] + line[i + 1:j + 1] + [at(j, u)])
    return out
def through(line, pts):
    """The line moved sideways near a station, so that it passes exactly through it: by up to a few tens of metres, fading out over 300 m."""
    X = [(p[1] * KX, p[0] * KY) for p in line]; D = [[X[0][0], X[0][1]]]                          # a point at least every 40 m
    for (a, b), (c, d) in zip(X, X[1:]): n = max(1, math.ceil(math.hypot(c - a, d - b) / .04)); D += [[a + (c - a) * k / n, b + (d - b) * k / n] for k in range(1, n + 1)]
    s = [0.]; [s.append(s[-1] + math.dist(u, v)) for u, v in zip(D, D[1:])]; lo = 0; mv = []; at = {0}
    for q in pts:
        Q = (q[1] * KX, q[0] * KY); i = min(range(lo, len(D)), key=lambda k: math.dist(D[k], Q)); mv.append((s[i], Q[0] - D[i][0], Q[1] - D[i][1])); lo = i; at.add(i)
    for k, p in enumerate(D):
        for c, dx, dy in mv:
            r = abs(s[k] - c) / .3
            if r < 1: f = (1 + math.cos(math.pi * r)) / 2; p[0] += dx * f; p[1] += dy * f
    out = [D[0]]                                               # and without the points that a straight line within 1.5 m replaces
    i = 0
    while i < len(D) - 1:
        j = i + 1
        while j + 1 < len(D) and j not in at and all(abs((D[j + 1][0] - D[i][0]) * (D[m][1] - D[i][1]) - (D[j + 1][1] - D[i][1]) * (D[m][0] - D[i][0])) / (math.dist(D[i], D[j + 1]) or 1) < .0015 for m in range(i + 1, j + 1)): j += 1
        out.append(D[j]); i = j
    return [[p[1] / KY, p[0] / KX] for p in out]
def edges(l, phase):
    st = [s for s, _ in N["lines"][l]["stops"]]; km = [k for _, k in N["lines"][l]["stops"]]; p = [pos[s] for s in st]; r = split(through(G[l]["line"], p), p); out = []
    for (a, b, x, y), g in zip(zip(st, st[1:], km, km[1:]), r):
        d = sum(math.hypot((p[0] - q[0]) * KY, (p[1] - q[1]) * KX) for p, q in zip(g, g[1:])); assert abs(d - (y - x)) < .05, (l, a, b, d, y - x); out.append([a, b, "pr", phase, pack(g), 0, "s", round(y - x, 3)])
    return out
pos = {**G["M9"]["st"], **G["M10"]["st"], **G["T2"]["st"], "ehlibeyt": G["ehlibeyt"]}                                                                   # an interchange with a line that stays keeps its place, so that both still meet there
for x in P["lines"]:
    if x["k"] not in ("M9", "T6", "T2", "TF2"):
        for s in {s for e in x["e"] for s in e[:2]} & set(pos) - {"ehlibeyt"}: v = P["st"][s][2]; pos[s] = [39.4 + v[1] * 2e-5, 31.9 + v[0] * 2e-5]
line = {l["k"]: l for l in P["lines"]}; i = P["lines"].index(line["M9"]); line["M9"]["e"] = edges("M9", 3); line["T2"]["e"] = edges("T2", 2); P["lines"].remove(line["T6"]); P["lines"].insert(i + 1, dict(k="M10", e=edges("M10", 3), w=1.))
def edge(l, a, b, g):
    e = next(e for x in P["lines"] if x["k"] == l for e in x["e"] if {e[0], e[1]} == {a, b}); g = g[::-1] if e[0] == b else g; o = e[5]; e[4] = pack(g); n = len(e[4]) // 2; e[5] = [o[len(o) // 2]] * n if isinstance(o, list) else o
for l in ("M5", "R"): edge(l, "yuzuncuyil", "ehlibeyt", G["at_ehlibeyt"]["M5"][0]); edge(l, "ehlibeyt", "sokullu", G["at_ehlibeyt"]["M5"][1])
edge("M8", "balgat", "ehlibeyt", G["at_ehlibeyt"]["M8"][0]); edge("M8", "ehlibeyt", "taurus", G["at_ehlibeyt"]["M8"][1])
edge("TF2", "yukesertepe", "kolayli", [[S["yukesertepe"]["lat"], S["yukesertepe"]["lon"]], pos["kolayli"]])
used = {s for l in P["lines"] for e in l["e"] for s in e[:2]}; old = P["st"]; st = {}
for s in [*old, *[s for s in pos if s not in old]]:
    if s not in used: print("gone:", s, old[s][0]); continue
    if s in pos: st[s] = [S[s]["name"], old.get(s, ["", "i"])[1], list(grid(pos[s])), old.get(s, [0, 0, 0, [0, 0, 0]])[3]]; d = 0 if s not in old else 2e-5 * math.hypot((st[s][2][0] - old[s][2][0]) * KX, (st[s][2][1] - old[s][2][1]) * KY) * 1000; print("new:" if s not in old else "", S[s]["name"] if s not in old or d > 25 else "", round(d) if d > 25 else "", end=" ")
    else: st[s] = old[s]
st["etlik"][1] = st["etlik"][1].replace("n", ""); P["st"] = st; M = {m["k"]: m for m in P["meta"]}; z = M["T6"]; P["meta"].remove(z); P["meta"].insert([m["k"] for m in P["meta"]].index("M9") + 1, z)
z.update(k="M10", b=["M10", "M10"], n=["Ehlibeyt – Millî Kütüphane – Beşevler – Akköprü – Gülhane – İncirli – Kuyubaşı – Bademlik"] * 2, s=["Light metro", "Hafif metro"])
M["M9"]["n"] = ["İvedik OSB – Şentepe Doğu – Şehitler – Kuzey Ankara – Doğantepe – Karapürçek"] * 2; M["T2"]["n"] = ["Etlik–Mamak tram: Etlik – Gülhane – Dışkapı – Ulus – Demirlibahçe – Hüseyingazi – Mamak", "Etlik–Mamak tramvayı: Etlik – Gülhane – Dışkapı – Ulus – Demirlibahçe – Hüseyingazi – Mamak"]
print(); open(W + "site/plan.json", "w", encoding="utf-8").write(json.dumps(P, ensure_ascii=False, separators=(",", ":"))); print({l: round(sum(e[7] for x in P["lines"] if x["k"] == l for e in x["e"]), 3) for l in ("M9", "M10", "T2", "TF2")})
