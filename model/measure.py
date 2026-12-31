"""What a day on the network looks like: riders by line and section, crowding, nights, trains and costs."""
import numpy as np
import model as M, timetable as TB, simulate as S, plan, choose, night
TERM = M.P["term"]; CAP = {l: v["train_capacity"] for l, v in M.NET["lines"].items()}; CARS = {l: v["cars"] for l, v in M.NET["lines"].items()}
LOOPS = {"M5": "R", "M7": "R"}
def day(sv, Q, dt=1.):
    """A full average day (85% weekday and 15% weekend pattern) plus the crowding of a term-time weekday."""
    r = {d: sv.load(Q, d, dt) for d in ("weekday", "weekend")}; B = {d: plan.by_line(sv, r[d], d) for d in r}; lines = B["weekday"]
    mix = lambda f: S.SHARE["weekday"] * f("weekday") + S.SHARE["weekend"] * f("weekend")
    out = dict(J=Q.sum(), B={l: mix(lambda d: B[d].get(l, 0)) for l in lines}, change=mix(lambda d: r[d]["change"]), tot=mix(lambda d: r[d]["tot"] / r[d]["tot"][0]), entries=(Q.sum(0) + Q.sum(1)) / 2, unserved=mix(lambda d: r[d]["unserved"]) / Q.sum())
    o, n = plan.sections(sv, r["weekday"]); hr = lambda v: v[:-1] + v[1:]; pk = {}
    for (l, a, b), v in o.items():
        w = hr(v) * TERM; h = int(w.argmax()); c = hr(n[l, a, b])[h] * CAP[l]
        if w[h] > pk.get(l, dict(load=0))["load"]: pk[l] = dict(load=w[h], at=(a, b), time=h * 30, capacity=c, hours=[float(x) for x in hr(v)[::2][:27] * TERM], room=[float(x) for x in hr(n[l, a, b])[::2][:27] * CAP[l]])
    for l, v in pk.items(): a, b = v["at"]; z = np.zeros(72); v["back"] = [float(x) for x in hr(o.get((l, b, a), z))[::2][:27] * TERM]           # the same section the other way
    out["peak"] = pk; best = {}
    for (l, a, b), v in o.items():                                                            # sections M5 or M7 share with the Ring
        if l in LOOPS and ("R", a, b) in o:
            w = hr(v + o["R", a, b]) * TERM; h = int(w.argmax())
            if w[h] > best.get(l, (0,))[0]: best[l] = (w[h], (a, b), h * 30, hr(n[l, a, b])[h] * CAP[l] + hr(n["R", a, b])[h] * CAP["R"])
    out["loop"] = best; c = sv.con["weekday"]; tr = []; bh = np.zeros(32)
    for k, (p, t) in enumerate(sv.trains["weekday"]):
        a = c["row"][k]; m = len(p["stops"]); x = r["weekday"]["on"][a:a + m - 1]; tr.append((p["show"], x.max() * TERM / CAP[p["show"]]))
        for q in range(m - 1): bh[int((t + p["dep"][q]) // 60)] += r["weekday"]["board"][a + q]
    out["trains"] = tr; out["by_hour"] = bh * 1.19; on = sum(np.dot(r["weekday"]["on"][c["row"][k]:c["row"][k] + len(p["stops"]) - 1], np.abs(np.diff(p["km"]))) for k, (p, t) in enumerate(sv.trains["weekday"])); out["km"] = on / Q.sum()
    return out

def nights(out, n, Q):
    """Adds the night riders to an average day."""
    r = n.riders(Q, dict(out["B"])); out["night"] = r; out["J0"] = out["J"]; out["J"] += r["extra"]; out["change"] = out["change"] + r["change"]; out["entries"] = out["entries"] + r["entries"]
    for l, v in r["lines"].items(): out["B"][l] = out["B"].get(l, 0) + v
    return out

def supply(sv, y, n=None):
    """Trains, train-km and yearly cost of a year's timetable."""
    f = TB.fleet(sv.trains["weekday"], y); km = {}
    for d, days in (("weekday", 250), ("weekend", 115)):
        for p, t in sv.trains[d]:
            if p["show"] not in M.GONDOLA_CAP: km[p["show"]] = km.get(p["show"], 0) + p["km"][-1] * days
    nk = {}
    for k, w in (("fs", night.FS), ("wk", night.WK)) if n else ():
        for p, t in n.new[k]: nk[p["show"]] = nk.get(p["show"], 0) + p["km"][-1] * w
    for l, v in nk.items(): km[l] += v
    cars = {l: f[l] * CARS[l] for l in f}; ck = {l: km[l] * CARS[l] for l in km}
    return dict(night=sum(v * (CARS[l] * choose.CARKM + choose.TRAINKM) for l, v in nk.items()), trains=f, cars=cars, train_km=km, car_km=ck, run=sum(ck.values()) * choose.CARKM + sum(km.values()) * choose.TRAINKM, fleet=sum(cars.values()) * choose.CARYEAR)
