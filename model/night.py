"""Night services: Ankaray, M1, M2 and the Ring all night on Friday and Saturday, the Airport Express every night, last trains at 01:00 at Kızılay on other nights
and a midnight shift train from the Polatlı branch. Times run past 24:00, so 01:00 is minute 1500."""
import json, math, os
import numpy as np
import model as M, timetable as TB
from model import IX, NS

A = dict(share=.02,             # Friday and Saturday night boardings, share of the lines' average day. Istanbul's M2 reached 2.9% in October 2019 (11,110 a night against 21,580 an hour by day)
         decay=95., home=.85,   # most riders leave before 02:00, most of them going home
         late=.5,               # Sunday to Thursday, 00:00-01:00: against the same hour of a Friday or Saturday night
         air_night=.5,          # rail's share of airport trips when only the express runs, against the day
         check_in=130, exit=40, spread=20,      # leave home 130 minutes before a departure, board 40 minutes after an arrival
         three_shift=.4, shift_night=.5, day_spread=30, shift_spread=15)        # share of zone workers on three shifts; rail's share at the midnight change against the others
FS, WK = 104, 261               # Friday and Saturday nights, other nights a year
P = TB.P; EVERY, EXPRESS, EARLY, EARLY_FROM = 15, 30, 10, 1680          # the express runs every 10 minutes from about 04:00, for the 06:00-08:00 flights

_f = json.load(open(os.path.join(M.DATA, "esenboga_flights.json"), encoding="utf-8")); _m = lambda v: np.array([int(x[:2]) * 60 + int(x[3:]) for x in v], float)
START = ((_m(_f["departures"]) - A["check_in"]) % 1440, (_m(_f["arrivals"]) + A["exit"]) % 1440)       # when airport trips start: towards the airport, from it
def _bell(t, mids, weights, sd):
    t = np.asarray(t, float)[:, None] % 1440; d = (t - np.asarray(mids)[None, :] + 720) % 1440 - 720; return (np.exp(-.5 * (d / sd) ** 2) * np.asarray(weights)[None, :]).sum(1)
def _split(t, kinds, at_night, runs=True):
    """Profiles over the start times t for two directions, and the share of the day's trips that starts between 00:00 and 06:00."""
    g = np.arange(0, 1440, 1.); out, nights = [], []
    for mids, w, sd in kinds:
        v = _bell(g, mids, w, sd); n = v[g < 360].sum() / v.sum(); k = n * at_night / (n * at_night + 1 - n) if runs else 0.; nights.append(k)
        x = _bell(t, mids, w, sd); out.append(x / max(x.sum(), 1e-9) * ((1 - k) if t[0] < 1440 and t[0] >= 360 else 1.))
    return out, nights
def airport(year, t):
    r = (WK * A["air_night"] + FS) / 365; return _split(t, [(s, np.ones(len(s)), A["spread"]) for s in START], r, runs=year >= 2038)      # the express opens in phase 2
def shifts(t):
    s, h = A["three_shift"] / 3, A["shift_night"]
    bell2 = lambda g, mids, w: _bell(g, mids[:1], w[:1], A["day_spread"]) / A["day_spread"] + _bell(g, mids[1:], w[1:], A["shift_spread"]) / A["shift_spread"]
    def two(mids, late):                                       # day workers and the 08:00, 16:00 and 24:00 changes
        w = [1 - A["three_shift"], s, s, s * h]; g = np.arange(0, 1440, 1.); v = bell2(g, mids, w); k = v[g < 360].sum() / v.sum() if late else 0.; x = bell2(t, mids, w); return x / max(x.sum(), 1e-9) * ((1 - k) if 360 <= t[0] < 1440 else 1.), k
    a, b = two([425, 415, 895, 1375], False), two([1060, 492, 972, 12], True); return (a[0], b[0]), (a[1], b[1])

def _at(p, s): return p["arr"][p["stops"].index(s)]
def _pulse(l, st, d, hold=5.):
    """A run that waits at Kızılay for five minutes, so that riders can change between all six directions."""
    p = TB.pattern(l, st[::1 - 2 * d]); i = p["stops"].index("kizilay"); w = hold - (p["dep"][i] - p["arr"][i]); p.update(dir=d, show=l)
    if 0 < i < len(p["stops"]) - 1: p["dep"] = [x + (w if k >= i else 0) for k, x in enumerate(p["dep"])]; p["arr"] = [x + (w if k > i else 0) for k, x in enumerate(p["arr"])]; p["run"] = p["arr"][-1]
    return p
def _cut(p, t, end=1800., least=4):
    """Night trains hand over to the day's trains at 06:00: they end at the last stop reached by then."""
    if t + p["run"] <= end: return p, t
    n = sum(t + a <= end for a in p["arr"]); return (dict(p, stops=p["stops"][:n], km=p["km"][:n], arr=p["arr"][:n], dep=p["dep"][:n], run=p["arr"][n - 1]), t) if n >= least else None

def trains(phases, year, ph, kind, ring=(0., 0.), express=0., day=None):
    """All trains that run between midnight and 06:00: kind 'fs' (Friday, Saturday) or 'wk' (other nights). Includes evening trains still on their way."""
    day = day if day is not None else TB.trains(phases, year, ph, "weekday"); T = [(p, t) for p, t in day if t + p["run"] > 1440]; N = []
    pc = {l: TB.pieces(phases, ph, l) for l in TB.NET["lines"]}
    for l in ("A", "M1", "M2"):
        st = max(pc[l], key=len)
        for d in (0, 1):
            p = _pulse(l, st, d); last = max(t + _at(q, "kizilay") for q, t in T if q["show"] == l and q["dir"] == d and "kizilay" in q["stops"]); end = 1770 if kind == "fs" else 1500
            for k in np.arange(1440, end + 1, EVERY):
                if k > last + 5: N.append((p, k - _at(p, "kizilay")))
    if kind == "fs" and pc["R"] and len(pc["R"][0]) == len(TB.NET["lines"]["R"]["stops"]):
        for d in (0, 1):
            p = next(q for q, t in day if q["show"] == "R" and q["dir"] == d and "cut" not in q); last = max(t for q, t in T if q["show"] == "R" and q["dir"] == d)
            for t in np.arange(1440 + ring[d], 1800, EVERY):
                if t > last + 5: N.append((p, t))
    if pc["AX"]:
        for d in (0, 1):                                       # until 04:00 both directions meet at Kuyubaşı, so one track is enough and the other can be maintained
            p = TB.pattern("AX", pc["AX"][0][::1 - 2 * d]); p.update(dir=d, show="AX"); last = max(t + _at(q, "kuyubasi") for q, t in T if q["show"] == "AX" and q["dir"] == d)
            for k in [*np.arange(1440 + express, EARLY_FROM, EXPRESS), *np.arange(EARLY_FROM + express % EARLY, 1800, EARLY)]:
                if k > last + 7: N.append((p, k - _at(p, "kuyubasi")))
    if pc["B1P"]:
        p = next(q for q, t in day if q.get("service") == "polatli-kayas" and q["dir"] == 0 and "cut" not in q); N.append((p, 1455.))
    N = [x for x in (_cut(p, t) for p, t in N) if x]; return sorted(T + N, key=lambda x: x[1]), N

NIGHT = ("A", "M1", "M2", "R")
class Night:
    """One year's nights: trains, travel times and riders."""
    def __init__(s, sv, ring=None, express=None):
        import simulate as S
        s.S, s.sv, s.year, s.op = S, sv, sv.year, sv.op; s.t0 = np.arange(1440, 1800, 2.); o = json.load(open(os.path.join(M.DATA, "night_offsets.json"))) if ring is None else dict(ring=ring, express=express)
        s.all, s.new, s.con, s.T = {}, {}, {}, {}; w = np.exp(-(s.t0 - 1440) / A["decay"]); s.when = w / w.sum(); day = sv.trains["weekday"]
        for kind in ("fs", "wk"):
            T, N = trains(sv.phases, sv.year, sv.ph, kind, o["ring"], o["express"], day); s.new[kind] = N; s.all[kind] = sorted(T + [(p, t + 1440) for p, t in day if t < 500], key=lambda x: x[1]); s.con[kind] = TB.connections(s.all[kind], IX)
            q = S._run(s.con[kind], s.t0, skimw=s.when, change=sv.change); W = q["W"][0]; s.T[kind] = np.where(W > .6, q["T"][0] / np.maximum(W, 1e-9), np.inf)
        s.lines = {q for k in s.new for q in (p["show"] for p, _ in s.new[k])}; s.on = np.zeros(NS, bool)
        for p, _ in s.new["fs"]:
            if p["show"] in NIGHT: s.on[[IX[x] for x in p["stops"]]] = True
    def load(s, kind, flows):
        import plan
        r = s.S._run(s.con[kind], s.t0, flows=flows, change=s.sv.change); f = type("V", (), dict(con={kind: s.con[kind]}, trains={kind: s.all[kind]}))(); r["lines"] = plan.by_line(f, r, kind)
        c = s.con[kind]; r["fullest"] = {}; r["hours"] = {}
        for k, (p, t) in enumerate(s.all[kind]):
            a = c["row"][k]; n = len(p["stops"]) - 1; x = r["on"][a:a + n].max(); l = p["show"]; r["fullest"][l] = max(r["fullest"].get(l, 0), x)
            h = r["hours"].setdefault(l, np.zeros(8))
            for q in range(n): h[min(int((t + p["dep"][q] - 1440) // 60), 7) if t + p["dep"][q] >= 1440 else 7] += r["board"][a + q]
        return r
    def general(s, Q, daily):
        """Riders of Friday and Saturday nights: mostly home from where people are during the day; scaled to the share of the lines' daily boardings."""
        Q = np.asarray(Q); T = s.T["fs"]; g = np.where(np.isfinite(T), np.exp(-M.P["beta"] * np.where(np.isfinite(T), T, 0)), 0); D = s.sv.T; d = np.where(np.isfinite(D), np.exp(-M.P["beta"] * np.where(np.isfinite(D), D, 0)), 0)
        W = (A["home"] * Q.T + (1 - A["home"]) * Q) * np.minimum(g / np.maximum(d, 1e-9), 1.) * s.on[:, None] * s.on[None, :]; np.fill_diagonal(W, 0); e = IX["esenboga"]; W[e] = 0; W[:, e] = 0
        r = s.load("fs", [(s.when, W)]); k = A["share"] * sum(daily.get(l, 0) for l in NIGHT) / sum(r["lines"].get(l, 0) for l in NIGHT); return W * k
    def special(s, Q, kind):
        """Airport trips and workers of the midnight change."""
        Z = getattr(Q, "zone", None); Q = np.asarray(Q); e = IX["esenboga"]; fl = []
        if "AX" in s.lines:
            (to, back), (a, b) = airport(s.year, s.t0); f = (1. if kind == "fs" else A["air_night"]) / ((WK * A["air_night"] + FS) / 365); v = Q[:, e] / 2 * f; M_ = np.zeros((NS, NS)); hub = [IX["gar"], IX["kuyubasi"]]
            for i in np.where(v > 0)[0]:
                j = i if kind == "fs" and s.on[i] and np.isfinite(s.T["fs"][i, e]) else hub[int(s.sv.T[i, hub[1]] < s.sv.T[i, hub[0]])]; M_[j, e] += v[i]
            fl += [(to, M_ * a), (back, M_.T * b)]
        if Z is not None:
            (to, back), (a, b) = shifts(s.t0); B = Z.T / 2 * b; ok = np.isfinite(s.T[kind]); B2 = np.where(ok, B, 0)
            for i, j in zip(*np.where((B > 0) & ~ok)): B2[i, IX["sincan"]] += B[i, j]         # homes off the shift train's route: buses meet it at Sincan
            fl += [(back, B2)]
        return fl or [(s.when, np.zeros((NS, NS)))]
    def riders(s, Q, daily):
        """Everything the nights add to an average day, and what a night looks like."""
        G = s.general(Q, daily); late = np.where(s.t0 < 1500, s.when, 0); r = dict(fs=s.load("fs", [(s.when, G)]), wk=s.load("wk", [(late * A["late"], G)]), fs2=s.load("fs", s.special(Q, "fs")), wk2=s.load("wk", s.special(Q, "wk")))
        n = {k: v["tot"][0] for k, v in r.items()}; L = set().union(*(v["lines"] for v in r.values())); add = lambda f: (FS * (f(r["fs"]) - f(r["wk"]) + f(r["fs2"])) + WK * f(r["wk2"])) / 365      # riders until 01:00 are already in today's counts
        S = np.zeros(NS); o = G.sum(1) / 2 + G.sum(0) / 2; S += FS * o * (1 - n["wk"] / max(n["fs"], 1e-9)) / 365
        cap = lambda l: M.NET["lines"][l]["train_capacity"]; both = lambda a, b, l: r[a]["lines"].get(l, 0) + r[b]["lines"].get(l, 0)
        return dict(extra=FS * (n["fs"] - n["wk"]) / 365, lines={l: add(lambda v: v["lines"].get(l, 0)) for l in L}, change=add(lambda v: v["change"]), entries=S, trips=n, unserved={k: v["unserved"] for k, v in r.items()},
                    by_line={l: dict(fs=both("fs", "fs2", l), wk=both("wk", "wk2", l), fs_full=(r["fs"]["fullest"].get(l, 0) + r["fs2"]["fullest"].get(l, 0)) / cap(l), wk_full=(r["wk"]["fullest"].get(l, 0) + r["wk2"]["fullest"].get(l, 0)) / cap(l)) for l in L},
                    hours={l: [float(x) for x in r["fs"]["hours"].get(l, np.zeros(8)) + r["fs2"]["hours"].get(l, np.zeros(8))] for l in L}, waits={k: float(v["tot"][2] / v["tot"][0]) if v["tot"][0] else 0 for k, v in r.items()}, minutes={k: float(v["tot"][1] / v["tot"][0]) if v["tot"][0] else 0 for k, v in r.items()})

def choose_offsets(sv, Q, daily):
    """Ring and express departures at night that give riders the shortest trips."""
    best = None
    for ex in range(0, 30, 5):
        n = Night(sv, (0., 0.), float(ex)); v = [n.load(k, n.special(Q, k))["tot"] for k in ("fs", "wk")]; c = sum(w * x[1] for w, x in zip((FS, WK), v)); best = min(best or (9e99, 0), (c, ex))
    ex = float(best[1]); off = []
    for d in (0, 1):
        b = None
        for x in range(0, 15, 3):
            o = (off + [float(x)] + [0., 0.])[:2]; n = Night(sv, tuple(o), ex); G = n.general(Q, daily); t = n.load("fs", [(n.when, G)])["tot"]; b = min(b or (9e99, 0), (t[1] / t[0], x))
        off.append(float(b[1]))
    json.dump(dict(ring=off, express=ex), open(os.path.join(M.DATA, "night_offsets.json"), "w")); return off, ex
