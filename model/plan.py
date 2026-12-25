"""Calibration to 2025 and the demand of any year."""
import math, os, csv
import numpy as np
import model as M, simulate as S, compete as C
import net
from model import NS, IX, P
from stages import stage, key, CORE, LAND

def by_line(sv, r, day="weekday", key="board"):
    o = {}; c = sv.con[day]
    for k, (p, t) in enumerate(sv.trains[day]): a = c["row"][k]; o[p["show"]] = o.get(p["show"], 0) + float(r[key][a:a + len(p["stops"])].sum())
    return o

def sections(sv, r, day="weekday"):
    """Riders by line, direction-of-travel section and half hour of departure: {(line, a, b): [half hours from midnight]}, and trains likewise."""
    o, n = {}, {}; c = sv.con[day]
    for k, (p, t) in enumerate(sv.trains[day]):
        a = c["row"][k]; on = r["on"][a:a + len(p["stops"]) - 1]
        for q in range(len(p["stops"]) - 1):
            key = (p["show"], p["stops"][q], p["stops"][q + 1]); h = int((t + p["dep"][q]) // 30)
            if key not in o: o[key] = np.zeros(72); n[key] = np.zeros(72)
            o[key][h] += on[q]; n[key][h] += 1
    return o, n

def match(sv):
    """Constants that make the model give today's rail trips in total, and how much each service carries against them."""
    n = sum(M.COUNTS_2025.values()); s, city = C.calibrate(sv, n * (1 - P["fed_today"])); P["feeder_rate"] = (n * P["fed_today"] / (s["F"].sum() * P["feeder_share"]), P["feeder_rate"][1])
    Q, _ = M.trips(s, np.ones(NS)); F = {d: by_line(sv, sv.load(Q, d), d, "first") for d in S.SHARE}; f = {l: sum(S.SHARE[d] * F[d].get(l, 0) for d in F) for l in M.COUNTS_2025}; e = ("M1", "M2", "A")
    return s, city, dict(metro=sum(M.COUNTS_2025[l] for l in e) / sum(f[l] for l in e), **{l: M.COUNTS_2025[l] / f[l] for l in f})

def calibrate(sv):
    """2025: one rate factor per service so first boardings match the counts, and rush-hour waves so the busiest hour takes 12% of a direction's day."""
    s, city, perf = match(sv); grp = {}
    for l in ("B1", "M2", "A", "M1"):
        for p, _ in sv.trains["weekday"]:
            if p["show"] == l:
                for x in p["stops"]: grp.setdefault(IX[x], set()).add(l)
    kl = dict.fromkeys(M.COUNTS_2025, 1.); k = np.zeros(NS)
    for it in range(40):
        for i, g in grp.items(): k[i] = math.exp(np.mean([math.log(kl[x]) for x in g]))
        if it == 0: k *= 1.
        Q, _ = M.trips(s, k); r = {d: sv.load(Q, d) for d in ("weekday", "weekend")}; F = [by_line(sv, r[d], d, "first") for d in r]
        d = {l: M.COUNTS_2025[l] / (S.SHARE["weekday"] * F[0].get(l, 0) + S.SHARE["weekend"] * F[1].get(l, 0)) for l in kl}; kl = {l: kl[l] * d[l] ** .85 for l in kl}
        o, _ = sections(sv, r["weekday"]); tot = {}
        for (l, a, b), v in o.items(): h = (v[:-1] + v[1:]).max(); tot.setdefault(l, []).append((h, h / v.sum()))
        share = sum(max(v)[0] * max(v)[1] for v in tot.values()) / sum(max(v)[0] for v in tot.values())        # busiest section of each line, weighted by riders
        S.PEAK *= (.12 / share) ** 1.2
        if max(abs(v - 1) for v in d.values()) < .002 and abs(share - .12) < .0005: break
    near = M.nearest(s["op"], 2025); m1 = [i for i, g in grp.items() if "M1" in g]
    return dict(perf=perf, city=city, K=tuple(C.K), beta=tuple(C.BETA), sv=sv, s=s, k=k, r=r, Q=Q, m1rate=M.COUNTS_2025["M1"] / near[m1].sum(), avg=sum(M.COUNTS_2025.values()) / near.sum(), peak=S.PEAK, share={l: max(v)[1] for l, v in tot.items()}, its=it)

THETA = (.025, .05)
class Plan:
    """perf: riders today against the model, for each service and for the metro and Ankaray together. Stations move from their own to the metro and Ankaray's by 2053."""
    def __init__(m):
        sv = S.Service(M.PHASES, 2025); g = stage("calibration", key(sv.signature(), code=CORE, data=LAND), lambda: m.fit(sv)); m.c = g; m.perf = g["perf"]; m.full = {}; S.PEAK = g["peak"]
        m.k25 = np.zeros(NS)
        for s, v in g["k"].items(): m.k25[IX[s]] = v
        m.use(C.A["theta"]); g["sv"] = sv; g["s"] = M.demand(2025, sv.op, sv.T, sv.R, None, sv.N * S.PENALTY); g["Q"], _ = M.trips(g["s"], m.k25); m.key = g["key"] = net.digest([g["k"], g["peak"], g["perf"]])
    @staticmethod
    def fit(sv):
        c = calibrate(sv); perf = {C.A["theta"]: (c["K"], P["feeder_rate"], c["perf"], c["beta"])}; base = C.A["theta"]
        for t in THETA: C.A["theta"] = t; p = match(sv)[2]; perf[t] = (tuple(C.K), P["feeder_rate"], p, tuple(C.BETA))                       # the same calibration if people react less or more to time
        C.A["theta"] = base; return dict({k: c[k] for k in ("city", "m1rate", "avg", "peak", "share", "its")}, k={M.SID[i]: float(v) for i, v in enumerate(c["k"]) if v > 0}, perf=perf)
    def use(m, theta): C.A["theta"] = theta; C.K[:], P["feeder_rate"], m.now, C.BETA[:] = m.perf[theta]
    def trips(m, y, sv, level="metro", theta=None, cars=None, branch=None, full=None, parallel=None, **kw):
        """level: whose performance the network reaches in 2053: metro (metro and Ankaray today), average (all rail today) or M1."""
        base = C.A["theta"]; m.use(theta or base); full = m.full.get(y, {}) if full is None else full
        M.set_appeal(full); s = M.demand(y, sv.op, sv.T, sv.R, cars, sv.N * S.PENALTY, parallel); M.set_appeal(); s["branch_T"] = sv.T; g = P["level_path"][y]; kn = np.where(m.k25 > 0, m.k25, 1.); to = 1. if level == "average" else m.now[level]
        if branch is None: branch = {2046: 22.3 / 26.3, 2053: 1.}.get(y, 0) if any(p["stops"][0] == "polatli" for p, _ in sv.trains["weekday"]) else 0
        Q, parts = M.trips(s, (kn + g * (to - kn)) * M.room(full), branch=branch, **kw); m.use(base); return s, Q, parts

    def fit_gondolas(m, y, sv, **kw):
        """Riders a full gondola cannot take go elsewhere: lowers its appeal until the busiest hour fits."""
        full = {}; best = None
        for _ in range(12):
            _, Q, _ = m.trips(y, sv, full=full, **kw); o, _ = sections(sv, sv.load(Q, dt=5.)); over = False
            for l, c in M.GONDOLA_CAP.items():
                q = max([(v[:-1] + v[1:]).max() for (a, _, _), v in o.items() if a == l], default=0) * P["term"] / c
                if q > 1.005 or (l in full and q < .985 and full[l] < 1): full[l] = min(1., full.get(l, 1.) / q ** .8); over = True
            if not over: break
        if not kw: m.full[y] = full
        return full
