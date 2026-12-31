"""Writes the redrawn lines into the street map (plan.json) and the model (network.json, phases.csv)."""
import copy, json
import reroute as r; from build import *
r.main()
# order of stations where it changes
STOPS = {"M3": {"baraj3": []}, "M4": {"alsancak": ["ahimesut", "alsancak"], "ahimesut": []}, "M6": {"forum": ["forum6", "forum"]}, "T4": {"ahimesut": ["ahielvan"]}, "M8": {"akpinar": ["ataturksitesi"]}}
order = {}
for l, v in L.items(): ids = [s for s, _ in v["stops"]]; m = STOPS.get(l, {}); order[l] = [x for s in ids for x in m.get(s, [s])]
get = lambda l, a, b: NEW.get((l, a, b)) or (NEW[l, b, a][::-1] if (l, b, a) in NEW else None)
def edge(l, a, b):
    g = get(l, a, b)
    if g: return g, KIND.get((l, a, b)) or KIND[l, b, a], True
    if l == "R":
        for k in ("M5", "M7"):
            g = get(k, a, b)
            if g: return g, KIND.get((k, a, b)) or KIND[k, b, a], True
    return None, None, False
# ---- side-by-side offsets where lines share a street: lanes in units of 1% of a line's width
WID = {l["k"]: l["w"] for l in PL["lines"]}; PAIR = {"M3": ("AX", 1), "M5": ("R", -1), "M7": ("R", 1)}                     # drawn as a pair: the main line at -27, its partner at 50 on the same side of travel
pw = lambda l: 155 if l in PAIR else WID[l] * 100
old_e = {(l["k"], e[0], e[1]): e for l in PL["lines"] for e in l["e"]}
def dirs(g):
    n = len(g); return [(lambda a, b: ((b[0] - a[0]) / (D(a, b) or 1), (b[1] - a[1]) / (D(a, b) or 1)))(g[max(0, i - 1)], g[min(n - 1, i + 1)]) for i in range(n)]
FIN = {}                                                                          # final geometry of the lines the lanes look at, without the partners
for l in PL["lines"]:
    if l["k"] in ("AX", "R"): continue
    st = order.get(l["k"]); es = list(zip(st, st[1:])) if st and l["k"] in {k for k, _, _ in NEW} else [(e[0], e[1]) for e in l["e"]]
    for a, b in es:
        g = get(l["k"], a, b) or ((l["k"], a, b) in OLD or (l["k"], b, a) in OLD) and old(l["k"], a, b)
        if g: FIN[l["k"], a, b] = resample(g, .03)
from scipy.spatial import cKDTree
KEYS = list(FIN); PT = [(p, d, i, j) for i, k in enumerate(KEYS) for j, (p, d) in enumerate(zip(FIN[k], dirs(FIN[k])))]; TREE = cKDTree([p for p, *_ in PT])
def lanes(l, a, b, g):
    """Lane of the line (as drawn from a to b) at each point of g."""
    dr = dirs(g); seen = []
    for p, d in zip(g, dr):
        near = {}
        for q in TREE.query_ball_point(p, .045):
            pt, e, i, _ = PT[q]; k = KEYS[i][0]
            if k == l: continue
            c = d[0] * e[0] + d[1] * e[1]
            if abs(c) < .94: continue
            y = (pt[1] - p[1]) * d[0] - (pt[0] - p[0]) * d[1]; x = abs((pt[0] - p[0]) * d[0] + (pt[1] - p[1]) * d[1])          # y: how far to the left it runs
            if k not in near or x < near[k][1]: near[k] = (y, x, 1 if c > 0 else -1)
        seen.append(near)
    n = len(g); side = [{} for _ in g]
    for k in {k for s in seen for k in s}:                                         # one side for each stretch together
        i = 0
        while i < n:
            if k not in seen[i]: i += 1; continue
            j = i
            while j < n and (k in seen[j] or any(k in s for s in seen[j:j + 4])): j += 1
            ys = [seen[t][k][0] for t in range(i, j) if k in seen[t]]; m = max(ys[:2] + ys[-2:], key=abs)            # the side it leaves or joins on
            if (j - i) >= 5:                                                       # shorter meetings are crossings
                for t in range(i, j): side[t][k] = m if abs(m) > 1e-4 else 1e-4 * (1 if k > l else -1)
            i = j
    o = []
    for s in side:
        q = sorted([(0, l)] + [(y, k) for k, y in s.items()]); tot = sum(pw(k) for _, k in q); x = -tot / 2; v = 0
        for _, k in q:
            if k == l: v = x + pw(k) / 2
            x += pw(k)
        o.append(v)
    w = 5; pad = [o[0]] * w + o + [o[-1]] * w; return [sum(pad[i:i + 2 * w + 1]) / (2 * w + 1) for i in range(n)]
def raw(l, g, own):
    """Points every 30 m with the line's offset; own: its lane inside its pair and the line whose lanes it follows. Positive is left of travel."""
    q = resample(g, .03); return q, [x + own[0] for x in (lanes(own[1], None, None, q) if own[1] else [0] * len(q))]
def write(a, b, st, ph, kind, g, q, o):
    keep = {0, len(q) - 1} | set(simplify_i(q, .003)) | {i for i in range(1, len(q) - 1) if abs(o[i] - o[i - 1]) > 1.5 or abs(o[i + 1] - o[i]) > 1.5}; keep = sorted(keep); c = []; px = py = 0
    for i in keep: la, lo = ll(q[i]); x, y = round((lo - 31.9) / 2e-5), round((la - 39.4) / 2e-5); c += [x - px, y - py]; px, py = x, y
    O2 = [round(o[i]) for i in keep]; return [a, b, st, ph, c, O2 if any(O2) else 0, kind, round(length(g), 3)]
def ends(e): return (e[5][0], e[5][-1]) if e[5] else (0, 0)
def simplify_i(g, tol, lo=0, hi=None):
    hi = len(g) - 1 if hi is None else hi
    if hi - lo < 2: return [lo, hi]
    a, b = g[lo], g[hi]; dx, dy = b[0] - a[0], b[1] - a[1]; Q = math.hypot(dx, dy) or 1e-9; m = k = 0
    for i in range(lo + 1, hi):
        d = abs((g[i][0] - a[0]) * dy - (g[i][1] - a[1]) * dx) / Q
        if d > m: m, k = d, i
    return [lo, hi] if m < tol else simplify_i(g, tol, lo, k)[:-1] + simplify_i(g, tol, k, hi)
if __name__ == "__main__":
    P2 = copy.deepcopy(PL)
    for ln in P2["lines"]:
        l = ln["k"]; want = [(e[0], e[1]) for e in ln["e"]]; R_ = []
        if l in STOPS: st = order[l]; want = list(zip(st, st[1:]))
        for a, b in want:
            e = old_e.get((l, a, b))
            if l == "AX":
                st = order["M3"]; i, j = st.index(a), st.index(b); g = [p for u, v in zip(st[i:j], st[i + 1:j + 1]) for p in NEW["M3", u, v]]; R_.append([a, b, e[2], e[3], "o", g, *raw("AX", g, (50, None))]); continue
            g, kind, new = edge(l, a, b)
            if not new: R_.append(copy.deepcopy(e)); continue
            m = STOPS.get(l, {}); q = e or next(x for x in ln["e"] if (x[1] in {b, *(s for s, n in m.items() if b in n)} if b != "forum" else x[0] == "forum"))
            k = ("M5" if get("M5", a, b) else "M7") if l == "R" else l; own = ((50 if (k, a, b) in NEW else -50) if l == "R" else -27 if l in PAIR else 0, k); R_.append([a, b, q[2], q[3], kind, g, *raw(l, g, own)])
        for u, v in zip(R_, R_[1:] + ([R_[0]] if l == "R" else [])):                # offsets run on through a station
            nu, nv = isinstance(u[4], str), isinstance(v[4], str)
            if u[1] != v[0] or not (nu or nv): continue
            x = u[7][-1] if nu else ends(u)[1]; y = v[7][0] if nv else ends(v)[0]; m = (x + y) / 2 if nu and nv else (y if nu else x); n = 6
            if nu: d = m - x; k = min(n, len(u[7]) // 2); u[7][-k - 1:] = [o + d * i / k for i, o in enumerate(u[7][-k - 1:])]
            if nv: d = m - y; k = min(n, len(v[7]) // 2); v[7][:k + 1] = [o + d * (1 - i / k) for i, o in enumerate(v[7][:k + 1])]
        ln["e"] = [write(*x) if isinstance(x[4], str) else x for x in R_]
    json.dump({"lines": P2["lines"], "order": order}, open(W + "new_lines.json", "w"))
    for ln in P2["lines"]:
        for e in ln["e"]:
            if (ln["k"], e[0], e[1]) not in old_e: print("new edge", ln["k"], e[:4], e[6:])
            if e[5] and edge(ln["k"], e[0], e[1])[2]: print(ln["k"], e[0], e[1], "offsets", e[5][0], min(e[5]), max(e[5]), e[5][-1])
