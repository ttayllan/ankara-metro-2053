"""Today's bus network: EGO's routes, stops and departures (data/bus_routes.json.gz), and how long a bus trip takes between all zones and to every rail station.

EGO's timetable gives each route's stops, length, running time and departures; stops are placed with their numbers on OpenStreetMap. Minutes are weighted: walks and waits count double, and
a change of bus counts CHANGE minutes and the fare for it on top. Results are saved, because today's routes do not depend on the plan."""
import ctypes, gzip, json, math, os
import numpy as np
from scipy.spatial import cKDTree
import net
HERE = net.HERE; DATA = net.DATA
KX, KY = 111.32 * math.cos(math.radians(39.93)), 111.0
WALK = 15.5                                # minutes for a straight km: 4.8 km/h and streets that are 24% longer
REACH = .75                                # km from home to a stop
CHANGE = 10.
RUSH = (420, 570, 960, 1170)               # 07:00-09:30 and 16:00-19:30
SPEED = (1.12, .95)                        # running time in the rush hours and at other times against EGO's
CAPWAIT = 10.
def routes():
    """Every direction of every route: stops, minutes from the start at each, and buses an hour in the rush hours and at other times."""
    d = json.load(gzip.open(os.path.join(DATA, "bus_routes.json.gz"), "rt", encoding="utf-8")); S = np.array([[x[1], x[2]] for x in d["stops"]]); o = []
    for r in d["routes"]:
        s = r["stops"]; xy = S[s] * [KX, KY]; k = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
        if k[-1] <= 0: continue
        t = k / k[-1] * r["minutes"]; m = np.array(r["weekday"], float); rush = ((m >= RUSH[0]) & (m < RUSH[1])) | ((m >= RUSH[2]) & (m < RUSH[3])); f = np.array([rush.sum() / 6., ((m >= 540) & (m < 1320) & ~rush).sum() / 9.])
        f = np.maximum(f, [.0, .0]); o.append((r["id"], s, t, f))
        if not r["loop"]: o.append((r["id"] + "R", s[::-1], t[-1] - t[::-1], f))
    return S, o
def waits(R, ns):
    """Minutes of waiting at each place of a route, with all other lines that go the same way for the next ten stops."""
    at = {}
    for r, (_, s, _, f) in enumerate(R):
        for k, x in enumerate(s): at.setdefault(x, []).append((r, k))
    out = []; pos = [{} for _ in R]
    for r, (_, s, _, _) in enumerate(R):
        for k, x in enumerate(s): pos[r].setdefault(x, []).append(k)
    for r, (_, s, _, f) in enumerate(R):
        w = np.zeros((2, len(s)))
        for k, x in enumerate(s):
            ahead = s[k + 1:k + 11]; F = np.zeros(2); seen = {}
            for q, j in at[x]:
                if q == r: continue
                n = sum(any(j < p <= j + 14 for p in pos[q].get(y, ())) for y in ahead) / max(len(ahead), 1); seen[q] = max(seen.get(q, 0), n)
            for q, n in seen.items(): F += R[q][3] * n
            w[:, k] = np.minimum(30. / np.maximum(F + f, .3), CAPWAIT if len(ahead) else CAPWAIT)
        out.append(w)
    return out
_lib = None
def lib():
    global _lib
    if _lib is None:
        import subprocess; so, src = os.path.join(HERE, "citylib.so"), os.path.join(HERE, "zones.c")
        if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src): subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-shared", "-fPIC", "-o", so, src, "-lmvec", "-lm"], check=True)
        _lib = ctypes.CDLL(so)
    return _lib
P = lambda a, t: a.ctypes.data_as(ctypes.POINTER(t))
def csr(n, q): o = np.zeros(n + 1, np.int32); o[1:] = np.cumsum([len(x) for x in q]); return o, np.array([y for x in q for y in x], np.int32)
CENTRE = np.array([[32.8541, 39.9208], [32.8553, 39.9296], [32.8543, 39.9412]]) * [KX, KY]                 # Kızılay, Sıhhiye, Ulus
def replaced(R, XY, rail):
    """Which routes the plan turns into feeders: those into the centre with a rail station within 900 m of at least 70% of their stops outside it. rail: stations open, in km."""
    t = cKDTree(rail); o = []
    for _, s, _, _ in R:
        x = XY[s]; c = np.array([np.hypot(*(x - q).T) for q in CENTRE]).min(0); out = c > 1.; o.append(c.min() <= 1. and (out.sum() < 3 or (t.query(x[out])[0] <= .9).mean() >= .7))
    return np.array(o)
def cut(R, XY, rail, near=.4):
    """Direct routes that rail does not replace but covers for most of the way in: they end at the first station from which at least 60% of the stops left outside the centre lie within 900 m of rail."""
    t = cKDTree(rail); o = []
    for i, s, tm, f in R:
        x = XY[s]; c = np.array([np.hypot(*(x - q).T) for q in CENTRE]).min(0); d = t.query(x)[0]; far = c > 1.
        if c.min() <= 1. and c.max() > 2.5:
            m = int(c.argmin()); best = None; ends = []                                       # both sides of the centre, each from its outer end
            for side in (range(0, m + 1), range(len(s) - 1, m - 1, -1)):
                side = list(side); k = next((n for n, j in enumerate(side) if n >= 3 and d[j] < near and c[j] > 2.5 and (d[[q for q in side[n:] if far[q]]] <= .9).mean() >= .6), None)
                if k is not None: ends.append((sorted(side[:k + 1]), side))
            if ends:
                for keep, _ in ends: o.append((i, [s[j] for j in keep], tm[keep] - tm[keep[0]], f))
                rest = [side for side in (list(range(0, m + 1)), list(range(m, len(s)))) if sorted(side) not in [sorted(x) for _, x in ends] and len(side) > 3]
                for side in rest: o.append((i, [s[j] for j in side], tm[side] - tm[side[0]], f))
                continue
        o.append((i, s, tm, f))
    return o
def matrices(Z, half, ST, rounds=3, fare=0., rail=None):
    """Weighted minutes by bus between all zones, and from every zone to every station on one bus, in the rush hours and at other times: by feeder lines, which stay out of the centre, and by all lines.
    Z: zone middles in km; half: half a zone's width; ST: stations in km; rail: open stations that direct buses give way to."""
    f, i = ctypes.c_float, ctypes.c_int; S, R = routes(); XY = S * [KX, KY]
    if rail is not None: gone = replaced(R, XY, rail); R = cut([(a, s, t, f_) for (a, s, t, f_), g in zip(R, gone) if not g], XY, rail)
    W = waits(R, len(S)); t = cKDTree(XY); n = len(Z); D, one = [], []; ring = [min(np.hypot(*(XY[r[1]] - c).T).min() for c in CENTRE) > 1. for r in R]
    q = [t.query_ball_point(p, REACH + h) for p, h in zip(Z, half)]; zo, zs = csr(n, q); zw = np.array([WALK * max(.12, np.hypot(*(XY[k] - Z[a])) - max(0, h - .25)) for a, (x, h) in enumerate(zip(q, half)) for k in x], np.float32)
    q = t.query_ball_point(XY, .3); fo, fs = csr(len(XY), q); fw = np.array([WALK * np.hypot(*(XY[k] - XY[a])) for a, x in enumerate(q) for k in x], np.float32)
    q = t.query_ball_point(ST, .35); oo, os_ = csr(len(ST), q); ow = np.array([WALK * max(.08, np.hypot(*(XY[k] - ST[a]))) for a, x in enumerate(q) for k in x], np.float32)
    rs = np.r_[0, np.cumsum([len(r[1]) for r in R])].astype(np.int32); st = np.concatenate([r[1] for r in R]).astype(np.int32)
    for d in (0, 1):
        use = [r for r in range(len(R)) if R[r][3][d] > 0]; tm = np.concatenate([r[2] * SPEED[d] for r in R]).astype(np.float32); wt = np.concatenate([w[d] if R[k][3][d] > 0 else np.full(len(w[d]), 1e6) for k, w in enumerate(W)]).astype(np.float32)
        A, B = np.zeros((n, n), np.float32), np.zeros((n, len(ST)), np.float32); lib().buses(i(n), i(len(XY)), i(len(R)), P(rs, i), P(st, i), P(tm, f), P(wt, f), P(zo, i), P(zs, i), P(zw, f), P(fo, i), P(fs, i), P(fw, f), i(len(ST)), P(oo, i), P(os_, i), P(ow, f), f(CHANGE + fare), i(rounds), P(A, f), P(B, f)); D.append(A)
        G, wr = np.zeros_like(B), np.concatenate([w[d] if R[k][3][d] > 0 and ring[k] else np.full(len(w[d]), 1e6) for k, w in enumerate(W)]).astype(np.float32); lib().buses(i(n), i(len(XY)), i(len(R)), P(rs, i), P(st, i), P(tm, f), P(wr, f), P(zo, i), P(zs, i), P(zw, f), P(fo, i), P(fs, i), P(fw, f), i(len(ST)), P(oo, i), P(os_, i), P(ow, f), f(0.), i(1), P(np.zeros_like(A), f), P(G, f)); one.append([G, B])
    return D, one
