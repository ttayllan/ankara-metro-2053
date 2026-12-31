"""Drawing lines on the street map: cutting a mapped track at stations, the shortest way along streets, and curves of a given radius.

Points are (x, y) in km; xy() and ll() turn latitude and longitude into them and back."""
import gzip, json, math, heapq, numpy as np
from paths import WORK as W
KX, KY = 85.4, 111.0
xy = lambda p: (p[1] * KX, p[0] * KY); ll = lambda q: (q[1] / KY, q[0] / KX)
D = lambda a, b: math.hypot(a[0] - b[0], a[1] - b[1])
def length(g): return sum(D(a, b) for a, b in zip(g, g[1:]))
def chain(g): c = [0.]; [c.append(c[-1] + D(a, b)) for a, b in zip(g, g[1:])]; return c
def at(g, s):
    c = chain(g); s = max(0, min(c[-1], s))
    for i in range(len(g) - 1):
        if c[i + 1] >= s: u = (s - c[i]) / ((c[i + 1] - c[i]) or 1); return (g[i][0] + u * (g[i + 1][0] - g[i][0]), g[i][1] + u * (g[i + 1][1] - g[i][1]))
    return g[-1]
def proj(g, p):
    best = (9e9, 0); s = 0
    for a, b in zip(g, g[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy); u = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (L * L or 1))); d = math.hypot(a[0] + u * dx - p[0], a[1] + u * dy - p[1])
        if d < best[0]: best = (d, s + u * L)
        s += L
    return best
def cut(g, a, b):
    if a > b: return cut(g, b, a)[::-1]
    c = chain(g); return [at(g, a)] + [p for p, s in zip(g, c) if a + .002 < s < b - .002] + [at(g, b)]
def resample(g, step=.025): n = max(2, int(round(length(g) / step))); L = length(g); return [at(g, L * i / n) for i in range(n + 1)]
def simplify(g, tol=.004):
    """Douglas-Peucker, tol in km."""
    if len(g) < 3: return g
    a, b = g[0], g[-1]; dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1e-9; m, k = 0, 0
    for i in range(1, len(g) - 1):
        d = abs((g[i][0] - a[0]) * dy - (g[i][1] - a[1]) * dx) / L
        if d > m: m, k = d, i
    return [a, b] if m < tol else simplify(g[:k + 1], tol)[:-1] + simplify(g[k:], tol)
def radius(g, h=.05):
    """Smallest curve radius in metres, measured over 2h."""
    r = resample(g, .025); k = max(1, int(h / .025)); m = 9e9; w = 0
    for i in range(k, len(r) - k):
        a, b, c = r[i - k], r[i], r[i + k]; A = abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) / 2
        if A > 1e-9:
            R = D(a, b) * D(b, c) * D(a, c) / (4 * A)
            if R < m: m, w = R, i / len(r)
    return m * 1000, w
_hz = np.load(W + "model/data/heights.npz"); H, LA, LO = _hz["height"].astype(float), float(_hz["lat0"]), float(_hz["lon0"])
def height(q):
    la, lo = ll(q); y, x = (la - LA) / .001, (lo - LO) / .001; i, j = int(y), int(x); u, v = y - i, x - j
    if not (0 <= i < H.shape[0] - 1 and 0 <= j < H.shape[1] - 1): return float("nan")
    return (1 - u) * ((1 - v) * H[i, j] + v * H[i, j + 1]) + u * ((1 - v) * H[i + 1, j] + v * H[i + 1, j + 1])
def grade(g, over=.2):
    """Steepest ground slope over a stretch, %."""
    L = length(g); n = int(L / .05); z = [height(at(g, .05 * i)) for i in range(n + 1)]; k = int(over / .05); return max((abs(z[i + k] - z[i]) / over / 10 for i in range(len(z) - k)), default=0)
class Streets:
    def __init__(s, f):
        s.E = {}
        for w in json.load(gzip.open(f)):
            q = [xy(p) for p in w]
            for a, b in zip(q, q[1:]):
                if a != b: d = D(a, b); s.E.setdefault(a, {})[b] = d; s.E.setdefault(b, {})[a] = d
        s.N = list(s.E); from scipy.spatial import cKDTree; s.T = cKDTree(np.array(s.N))
    def near(s, p, r=.25, n=6): d, i = s.T.query(p, n); return [(float(a), s.N[k]) for a, k in zip(d, i) if a < r] or [(float(d[0]), s.N[i[0]])]
    def route(s, a, b, turn=.15, hill=0., maxg=6., off=3.):
        """Shortest way along streets from a to b; turn: km a right angle costs; hill: extra weight of slopes above maxg %."""
        A, B = s.near(a), {n: d for d, n in s.near(b)}; Q = []; best = {}; k = 0
        for d, n in A: heapq.heappush(Q, (off * d + D(n, b), off * d, k, n, None, (None, n))); k += 1
        while Q:
            f, c, _, n, pr, path = heapq.heappop(Q)
            if n == "end":
                g = []; 
                while path: g.append(path[1]); path = path[0]
                return [a] + g[1:][::-1] + [b]
            if best.get((n, pr), 9e9) <= c: continue
            best[n, pr] = c
            if n in B: heapq.heappush(Q, (c + off * B[n], c + off * B[n], k, "end", n, (path, "end"))); k += 1
            for m, d in s.E[n].items():
                if m == pr: continue
                w = d
                if pr is not None:
                    u, v = (n[0] - pr[0], n[1] - pr[1]), (m[0] - n[0], m[1] - n[1]); an = abs(math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])); w += turn * (an / (math.pi / 2)) ** 1.5
                if hill:
                    gr = abs(height(m) - height(n)) / max(d, .06) / 10; w += hill * d * max(0, gr - maxg)
                if best.get((m, n), 9e9) > c + w: heapq.heappush(Q, (c + w + D(m, b), c + w, k, m, n, (path, m))); k += 1
def smooth(g, R, fixed=(), ends=.0, step=.02, most=.12):
    """Rounds a line until its curves have a radius of R metres; it still passes through the fixed points. ends: km at both ends left as they are."""
    r = np.array(resample(g, step)); n = len(r); base = r.copy(); s = np.arange(n) * step; out = r
    F = [(int(round(proj([tuple(p) for p in base], q)[1] / step)), np.array(q)) for q in fixed]
    for sig in [0, .02, .03, .04, .06, .08, .1, .13, .16, .2, .25, .3]:
        if sig:
            k = np.exp(-.5 * ((s[:, None] - s[None, :]) / sig) ** 2); pad = 2 * base[0] - base[1:min(n, int(3 * sig / step) + 1)][::-1], 2 * base[-1] - base[-min(n, int(3 * sig / step) + 1):-1][::-1]
            q = np.vstack([pad[0], base, pad[1]]); m = len(pad[0]); t = (np.arange(len(q)) - m) * step; k = np.exp(-.5 * ((s[:, None] - t[None, :]) / sig) ** 2); out = k @ q / k.sum(1, keepdims=True)
        else: out = base.copy()
        dis = np.zeros_like(out); pts = [(0, base[0])] + F + [(n - 1, base[-1])]
        for (i, p), (j, q) in zip(pts, pts[1:]):
            if j <= i: continue
            u = np.linspace(0, 1, j - i + 1); w = u * u * (3 - 2 * u); dis[i:j + 1] = (1 - w)[:, None] * (p - out[i]) + w[:, None] * (q - out[j])
        out = out + dis; g2 = [tuple(p) for p in out]
        if radius(g2)[0] >= R: break
    return g2
