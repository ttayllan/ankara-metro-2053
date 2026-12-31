"""Times the light rail lines to meet the lines they feed. Intervals come from choose.py; here each line's trains are moved by some minutes, out and back separately and in every
period, so that riders wait least when they change. Lines whose riders mostly change to one metro line can also take its interval, or half or double it: trains that keep step meet
every time. What counts is every rider's whole trip on the timetable, so a better meeting at one end is weighed against a worse one elsewhere. Results in data/offsets.json."""
import json, os
import numpy as np
import net, model as M, timetable as TB, simulate as S, choose, plan
STEP = dict(T1="M3", T10="M3", T13="M3", T8="M4", T11="M5")                      # the metro line whose interval a line can take
EASY = (2.5, 3, 4, 4.5, 5, 6, 7.5, 9, 10)                                       # intervals a line can take from the metro
PARTS = 5                                                                      # places tried within an interval
WORTH = choose.WAIT / S.WAIT                                                   # $ a weighted minute, the yardstick of choose.py
T0 = {"weekday": np.arange(360, 1412, 8.), "weekend": np.arange(360, 1412, 8.)}
WIN = dict(peak=((420, 570), (960, 1170)), day=((570, 960), (1170, 1320)), evening=((360, 420), (1320, 1440)))
lines = lambda y: [l for l in M.NET["lines"] if l[0] == "T" and l[:2] != "TF" and net.pieces(M.PHASES, M.YEARS.index(y), l)]

def windows(day):
    """Weights of the start times: morning peak, evening peak, day, evening; and how much of the trips out and back starts in each."""
    t = T0[day] + 4; fo, fr = S.profile(day, t); inside = lambda w: (t >= w[0]) & (t < w[1])
    k = [np.ones(len(t), bool)] if day == "weekend" else [inside(WIN["peak"][0]), inside(WIN["peak"][1]), inside(WIN["day"][0]) | inside(WIN["day"][1]), inside(WIN["evening"][0]) | inside(WIN["evening"][1])]
    return np.array([(fo + fr) / 2 * x for x in k]), [(float((fo * x).sum()), float((fr * x).sum())) for x in k]

class Score:
    """Yearly $ of a timetable, by period: riders' weighted minutes and running costs."""
    def __init__(s, y, Q, sv):
        s.y, s.Q, s.sv, s.w = y, np.asarray(Q), sv, {d: windows(d) for d in S.SHARE}
    def minutes(s):
        o = {}
        for d in S.SHARE:
            w, part = s.w[d]; T = TB.trains(M.PHASES, s.y, s.sv.ph, d); q = S._run(TB.connections(T, M.IX), T0[d], w, change=s.sv.change, walk=s.sv.walk); n = np.maximum(q["W"], 1e-12); T_, R, N = q["T"] / n, q["R"] / n, q["N"] / n
            c = 2 * T_ - R + (S.WAIT - 2) * np.maximum(T_ - R - float(np.median(s.sv.change)) * N, 0) + S.PENALTY * N; c = np.where(q["W"] > 0, np.minimum(c, 400), 0); days = choose.WE * S.SHARE["weekend"] * 3.5 if d == "weekend" else choose.WD * 1.19
            for k, (a, b) in enumerate(part):
                p = "weekend" if d == "weekend" else ("peak", "peak", "day", "evening")[k]; o[p] = o.get(p, 0) + float(((a * s.Q + b * s.Q.T) / 2 * c[k]).sum()) * days
            if d == "weekday": s.f = TB.fleet(T, s.y)
        return o
    def cost(s, l):
        L = M.NET["lines"][l]; km = sum(x[-1][1] - x[0][1] for x in net.pieces(M.PHASES, s.sv.ph, l)); h = TB.TT[str(s.y)][l]
        c = {p: 2 * km * 60 / h[p] * choose.HOURS[p] * (choose.WE if p == "weekend" else 365 if p == "evening" else choose.WD) * (choose.CARKM * L["cars"] + choose.TRAINKM) for p in TB.PERIODS}; c["peak"] += s.f.get(l, 0) * L["cars"] * choose.CARYEAR; return c
    def __call__(s, l): m = s.minutes(); c = s.cost(l); return {p: -m[p] * WORTH - c[p] for p in TB.PERIODS}

def options(l, y, st, before):
    """Intervals to try for a line: its own, and those in step with the metro line it feeds."""
    now = TB.TT[str(y)][l]; cap = M.NET["lines"][l]["train_capacity"]; lim = lambda p: min(choose.longest(l, p), before[l][p] if before and l in before else 99)
    fits = lambda p, h: 60 / h * cap * 1.01 >= (st.get(l, {}).get(p) or dict(h=0))["h"]; own = {}
    for p in TB.PERIODS:
        c = [h for h in sorted({now[p], *choose.CAND}) if h <= now[p] and (h >= 2.5 or h == now[p]) and (fits(p, h) or h <= 2.5)]; own[p] = max(c)
    out = [own]; m = TB.TT[str(y)].get(STEP.get(l))
    if m:
        v = {p: sorted((h for h in (m[p] / 2, m[p], m[p] * 2) if h in EASY and (p == "peak" or h >= now["peak"]) and h <= lim(p) and fits(p, h)), reverse=True) for p in TB.PERIODS}
        for k in range(2):
            x = {p: (v[p][min(k, len(v[p]) - 1)] if v[p] else own[p]) for p in TB.PERIODS}
            if x not in out: out.append(x)
    return out

def place(score, l, y, sets):
    """The best interval and places for one line."""
    tt, of = TB.TT[str(y)], net.OFF.setdefault(str(y), {}); best = {}
    def go(h, o): tt[l] = dict(h); of[l] = {p: [round(v, 2) for v in o[p]] for p in o}; return score(l)
    for h in sets:
        zero = {p: [0., 0.] for p in h}; base = go(h, zero); top = [{p: (base[p], 0.) for p in h} for _ in (0, 1)]
        for k in (0, 1):
            for j in range(1, PARTS):
                o = {p: [h[p] * j / PARTS * (k == 0), h[p] * j / PARTS * (k == 1)] for p in h}; r = go(h, o)
                for p in h: top[k][p] = max(top[k][p], (r[p], h[p] * j / PARTS))
        o = {p: [top[0][p][1], top[1][p][1]] for p in h}; both = go(h, o)
        for p in h:
            one = max((both[p], o[p]), (top[0][p][0], [o[p][0], 0.]), (top[1][p][0], [0., o[p][1]]), (base[p], [0., 0.]), key=lambda v: v[0])
            if p not in best or one[0] > best[p][0] + 2e4: best[p] = (one[0], h[p], one[1])
    # by day no more often than at peak, in the evening and at weekends no more often than by day
    H = {p: best[p][1] for p in TB.PERIODS}; H["day"] = max(H["day"], H["peak"]); tt[l] = H; of[l] = {p: [round(v, 2) for v in best[p][2]] for p in TB.PERIODS}

def align(m, y, st, before=None, only=None):
    """Times every light rail line of a year, or only some and leaves the others as they are. A line that outgrows its trains as better changes bring riders gets more of them."""
    first = {l: dict(TB.TT[str(y)][l]) for l in lines(y)}
    if only is None: net.OFF[str(y)] = {}
    for it in range(3):
        sv = S.Service(M.PHASES, y); Q = m.trips(y, sv, start=st, passes=2)[1]; st = m.end; load = choose.study(sv, Q, m.trips(y, sv, start=st, passes=1, crowd=False, **choose.high(y))[1]); print(y, "trips", round(float(Q.sum())), {l: round(sum(v["N"] for v in load[l].values()) / 365) for l in lines(y)}, flush=True)
        full = [l for l in lines(y) if any(60 / TB.TT[str(y)][l][p] * M.NET["lines"][l]["train_capacity"] * 1.01 < v["h"] for p, v in load[l].items() if p in TB.PERIODS)]
        if it and not full: break
        score = Score(y, Q, sv)
        for l in (full if it else only or lines(y)):
            place(score, l, y, options(l, y, load, before)); print(y, l, TB.TT[str(y)][l], net.OFF[str(y)][l], "" if TB.TT[str(y)][l] == first[l] else f"was {first[l]}", flush=True)
    return TB.TT[str(y)], net.OFF[str(y)]
