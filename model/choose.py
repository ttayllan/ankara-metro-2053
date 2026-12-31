"""Chooses each line's interval in each period: shorter waits and the trips they bring against running costs and trains, within capacity in the high case."""
import json, os, sys
import numpy as np
import model as M, timetable as TB, simulate as S, plan
WAIT = 10 / 60 + 1.2 * .06          # $ a rider-minute of waiting: $10 an hour, and 6% of trips lost per minute at $1.20 each (from the model)
CARKM, TRAINKM, CARYEAR = 3., 2., 227000.       # $ a car-km and a train-km (3.50 a car-km in a 4-car train); $ a year for a car
CAND = [2, 2.5, 3, 4, 5, 6, 7.5, 10, 12, 15, 20]
WD, WE = 250, 115                   # weekdays and other days a year
HOURS = dict(peak=6., day=9., evening=3., weekend=14.)
PER = dict(peak=[*range(14, 19), *range(32, 39)], day=[*range(19, 32), *range(39, 44)], evening=[12, 13, *range(44, 50)])
WEP = [*range(16, 44)]
LOOP = ("M5", "M7", "R")
EXPRESS = dict(peak=(5, 10), day=(6, 12), evening=(7.5, 15), weekend=(7.5, 15))        # M3 and Airport Express stay as planned: pairs that need passing tracks at the same four stations only
TODAY = {"A": 4, "M1": 5, "M2": 6}
OFTEN = dict(M9=dict(peak=3, day=5, evening=7.5, weekend=5), T2=dict(peak=4, day=4, evening=7.5, weekend=5), T3=dict(peak=3, day=4, evening=7.5, weekend=5), T4=dict(peak=3, day=3, evening=7.5, weekend=4), T5=dict(peak=3, day=3, evening=6, weekend=4),          # set by hand as the longest intervals: lines through dense housing and the old centre, where shorter waits draw many more riders than WAIT counts
             T1=dict(peak=5, day=6, evening=7.5, weekend=7.5), T10=dict(peak=5, day=6, evening=7.5, weekend=7.5), T8=dict(peak=6, day=6, evening=7.5, weekend=7.5))          # lines that nearly all riders reach from one metro line, M3 or M4: a pair of vehicles meets every train of it
LAPS = {2053: dict(peak=4, day=4, evening=7.5, weekend=7.5)}          # M5, M7 and the Ring by year, set by hand: every 2 minutes on the loop they share brings about 29,000 more trips a day than every 2.25
def longest(l, p):                                                   # no line runs less often than today, city lines at least every 7.5 minutes, outer lines every 10
    return OFTEN[l][p] if l in OFTEN else TODAY.get(l) or (7.5 if p == "peak" or l[0] == "M" or l in ("R", "T3", "T4", "T5", "T7", "F1") else 10)

def study(sv, Q, Qh):
    """Riders boarding and the busiest section's hourly load, by line and period, on a term-time day."""
    out = {}; T = M.P["term"]; TW = S.SHARE["weekend"] * 7 / 2 * 1.17
    for name, q in (("c", Q), ("h", Qh)):
        for day in ("weekday", "weekend"):
            r = sv.load(q, day, 3.); o, n = plan.sections(sv, r, day); con = sv.con[day]; k = T if day == "weekday" else TW
            for (l, a, b), v in o.items():
                for p, w in (PER.items() if day == "weekday" else [("weekend", WEP)]):
                    hr = max((v[i] + v[i + 1]) for i in w if i + 1 in w) * k; d = out.setdefault(l, {}).setdefault(p, dict(c=0, h=0, N=0, at=None))
                    if hr > d[name]: d[name] = hr; d["at"] = (a, b)
            if name == "c":
                for i, (p, t) in enumerate(sv.trains[day]):
                    a = con["row"][i]
                    for q_, x in zip(p["dep"], r["board"][a:a + len(p["stops"])]):
                        z = int((t + q_) // 30); pe = "weekend" if day == "weekend" and z in WEP else "evening" if z in PER["evening"] or day == "weekend" else "peak" if z in PER["peak"] else "day"
                        out[p["show"]].setdefault(pe, dict(c=0, h=0, N=0))["N"] += x * (1.19 if day == "weekday" else S.SHARE["weekend"] * 3.5) * (WD if day == "weekday" else WE)
    return out

def net(l, p, h, d):
    """Yearly net benefit in $ of running line l every h minutes in period p."""
    L = M.NET["lines"][l]; km = L["stops"][-1][1]; days = WE if p == "weekend" else WD; w = min(h / 2, 7.5)
    if p == "evening": days = 365
    c = 2 * km * 60 / h * HOURS[p] * days * (CARKM * L["cars"] + TRAINKM)
    if p == "peak": st = [tuple(x) for x in L["stops"]]; run = TB.pattern(l, st)["run"]; c += np.ceil((2 * run + 2 * TB.LAYOVER.get(l, 4)) / h) * L["cars"] * CARYEAR
    return -d["N"] * w * WAIT - c

def decide(st, before=None, y=None):
    """Intervals for one year. st: study(). Day, evening and weekend trains never run more often than at peak, and no line runs less often than in an earlier year (before)."""
    lim = lambda l, p: min(longest(l, p), before[l][p] if before and l in before else 99)
    out = {l: {} for l in st if l not in M.GONDOLA_CAP and l != "B1"}; get = lambda l, p: st[l].get(p) or dict(c=0, h=0, N=0)
    fits = lambda l, p, h: 60 / h * M.NET["lines"][l]["train_capacity"] * 1.01 >= get(l, p)["h"]              # 1% over is within the error of the count
    for p in TB.PERIODS:
        floor = lambda l: (2.5 if l[0] == "T" else 2) if p == "peak" else out[l]["peak"] if p == "day" else out[l]["day"]
        for l in out:
            if (l in LOOP and "R" in out) or (l in ("M3", "AX") and "AX" in out): continue
            c = [h for h in sorted({*CAND, *OFTEN.get(l, {}).values()}) if h <= lim(l, p) and h >= floor(l)] or [lim(l, p)]; ok = [h for h in c if fits(l, p, h)] or [min(c)]
            out[l][p] = max(ok, key=lambda h: net(l, p, h, get(l, p)))
        if "R" in out and y in LAPS:
            for l in LOOP: out[l][p] = LAPS[y][p]
        elif "R" in out:
            c = [h for h in (3, 3.75, 4.5, 5, 6, 7.5, 9, 10) if h >= floor("R") and h <= min(lim(l, p) for l in LOOP) and all(fits(l, p, h) for l in LOOP)]; h = max(c, key=lambda h: sum(net(l, p, h, get(l, p)) for l in LOOP))
            for l in LOOP: out[l][p] = h
        if "AX" in out:
            out["M3"][p], out["AX"][p] = EXPRESS[p]
    return out

B1 = dict(B1=dict(peak=12, day=12, evening=20, weekend=15), B1K=dict(peak=12, day=12, evening=20, weekend=15), B1P=dict(peak=24, day=24, evening=40, weekend=30), **{l: dict.fromkeys(TB.PERIODS, 1) for l in M.GONDOLA_CAP})
def high(y): return dict(level="trains", airport=.3, branch=35.7 / 26.3 * {2046: 22.3 / 26.3, 2053: 1.}.get(y, 0))      # the high case trains are sized for: rail 15% more popular than the central estimate, more airport and zone trips

def settle(m, y, before=None, rounds=5):
    """Timetable and demand of one year, repeated until the intervals stop changing. A line that keeps switching between two intervals gets the shorter one."""
    seen = []; st = m.state(M.YEARS[M.YEARS.index(y) - 1]).copy(); st.load = {}; st.shadow = np.minimum(st.shadow, 10)
    for it in range(rounds):
        sv = S.Service(M.PHASES, y); Q = m.trips(y, sv, start=st, passes=3 if not it else 2)[1]; st = m.end
        d = decide(study(sv, Q, m.trips(y, sv, start=st, passes=1, crowd=False, **high(y))[1]), before, y); d.update(B1); old = TB.TT[str(y)]; ch = [l for l in d if old.get(l) != d[l]]
        if ch and d in seen: d = {l: {p: min(v, old[l][p]) for p, v in d[l].items()} for l in d}; ch = []
        seen.append(old); TB.TT[str(y)] = d; print(y, "round", it + 1, "changed", ch, flush=True)
        if not ch: break
    return st

if __name__ == "__main__":
    import run; run.intervals(plan.Plan())
    for y in TB.TT: print(y, {l: list(v.values()) for l, v in TB.TT[y].items()})
