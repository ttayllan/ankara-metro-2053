"""How deep the stations of a metro line would be: the track that stays closest to the ground at 4.5%, level through stations.

python3 tools/depths.py M2 M6         depth, ground height and gaps at every station of these lines
python3 tools/depths.py M2 dikmen ilkbahar    between two stations

Reads the routes from the street map's plan.json and ground heights from the model's data/heights.npz (0.001 degrees, about 100 m). A metre or two either way means nothing; tens of metres do."""
import json, math, sys
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
from paths import WORK as W
KX, KY, STEP = 85.4, 111.0, .025                             # km a degree near Ankara, and km between points
_z = np.load(W + "model/data/heights.npz"); H, LA, LO = _z["height"].astype(float), float(_z["lat0"]), float(_z["lon0"])
def ground(la, lo):
    y, x = (la - LA) / .001, (lo - LO) / .001; i, j = int(y), int(x); u, v = y - i, x - j; return (1 - u) * ((1 - v) * H[i, j] + v * H[i, j + 1]) + u * ((1 - v) * H[i + 1, j] + v * H[i + 1, j + 1])
def route(l, plan=None):
    """Points every 25 m along a line, and the index of each station."""
    P = json.load(open(plan or W + "site/plan.json", encoding="utf-8")); E = [e for x in P["lines"] if x["k"] == l for e in x["e"]]; Q, at, k = [], {}, 0.
    for e in E:
        x = y = 0; g = []
        for i in range(0, len(e[4]), 2): x += e[4][i]; y += e[4][i + 1]; g.append((39.4 + y * 2e-5, 31.9 + x * 2e-5))
        s = [0.]; [s.append(s[-1] + math.hypot((a[0] - b[0]) * KY, (a[1] - b[1]) * KX)) for a, b in zip(g, g[1:])]; n = max(2, round(s[-1] / STEP)); la, lo = np.array(g).T; t = np.linspace(0, s[-1], n + 1)
        at.setdefault(e[0], len(Q)); Q += list(zip(np.interp(t, s, la), np.interp(t, s, lo)))[:-1]; at[e[1]] = len(Q); last = g[-1]
    Q.append(last); return Q, at
def depth(l, grade=.045, cover=15., plan=None, up=3., stop=12.):
    """Station: (metres below ground, ground height, km from the line's first station). The track lies about `cover` m down where the ground allows; viaducts are possible, at `up` times the weight; a station counts `stop` times as much as open track."""
    Q, at = route(l, plan); g = np.array([ground(*q) for q in Q]); n = len(g); w = np.ones(n)                                    # minimise w*(p + 3m) with track = ground - cover - p + m
    st = np.array(sorted(set(at.values()))); w[st] = stop
    c = np.r_[w, up * w]; R, C, V, b = [], [], [], []
    def row(i, j, lim):                                      # |track j - track i| <= lim
        for s in (1, -1):
            k = len(b); R.extend([k] * 4); C.extend([j, i, n + j, n + i]); V.extend([-s, s, s, -s]); b.append(lim - s * (g[j] - g[i]))
    flat = np.zeros(n, bool)
    for s in st: flat[max(0, s - 3):s + 3] = True
    for i in range(n - 1): row(i, i + 1, 0. if flat[i] else grade * STEP * 1000)
    r = linprog(c, A_ub=coo_matrix((V, (R, C)), shape=(len(b), 2 * n)).tocsr(), b_ub=b, bounds=(0, None), method="highs"); x = r.x; d = cover + x[:n] - x[n:]
    return {s: (float(d[i]), float(g[i]), i * STEP) for s, i in at.items()}, d, g, at
if __name__ == "__main__":
    S = json.load(open(W + "model/data/network.json", encoding="utf-8"))["stations"]; a = sys.argv[1:]; part = len(a) == 3 and a[1] in S
    for l in a[:1] if part else a:
        D, d, g, at = depth(l); ids = list(D)
        if part: i, j = sorted((ids.index(a[1]), ids.index(a[2]))); ids = ids[i:j + 1]; print(l, f"ground {g[at[ids[0]]:at[ids[-1]] + 1].min():.0f}-{g[at[ids[0]]:at[ids[-1]] + 1].max():.0f} m, {(at[ids[-1]] - at[ids[0]]) * STEP:.1f} km, highest viaduct {max(0, -d[at[ids[0]]:at[ids[-1]] + 1].min()):.0f} m")
        for s in ids: print(f"{l:4}{S[s]['name']:28}{D[s][0]:5.0f} m down   ground {D[s][1]:5.0f}   km {D[s][2]:.2f}")
