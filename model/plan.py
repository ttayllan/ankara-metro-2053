"""The fit to today's riders and the trips of any year.

python3 plan.py local     works out again where jobs, students and visitors are that the maps miss, from the boardings at today's stations: data/local.json (about five minutes)"""
import csv, json, math, os, pickle, sys
import numpy as np
import model as M, simulate as S, compete as C, zones as Z, purposes as PU
import net
from model import NS, IX, P
from stages import stage, key, CORE, LAND, STORE

RAIL = sum(M.COUNTS_2025.values())                         # riders a day by rail today, counted where a trip starts
KM = 10.5                                                  # mean length of a trip in a straight line, km
LEVEL = dict(central=0., low=.11, high=-.11, trains=-.17)               # low and high: rail is 10% less or more popular than the central estimate, about the miss on the 2014 openings (backcast.py); trains are sized for 15% more
THETA = C.A["theta"]
KEEP = .5                                                  # how much of what is special about today's stations is left in 2053
VARIANTS = dict(time_low=dict(theta=.028), time_high=dict(theta=.042), split_low=dict(car_share=.50), split_high=dict(car_share=.40))        # the same fit if people react 20% less or more to time, which keeps the 2014 openings within what happened, and if the car's share today is higher or lower
GROUPS = dict(metro="M1", ankaray="A", kecioren="M2")
COUNTS = [(r["station"].split("+"), GROUPS[r["line"]], int(r["boardings_a_day"])) for r in csv.DictReader(open(os.path.join(M.DATA, "station_counts_2025.csv"), encoding="utf-8"))]
COUNTS = [r for r in COUNTS if r[0] != ["sogutozu"]] + [(["sogutozu"], "M1", sum(r[2] for r in COUNTS if r[0] == ["sogutozu"]))]          # Söğütözü's two entrances are one station here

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

def first(sv, Q):
    """Riders by line and station where they start a trip, on an average day."""
    e = {}
    for d in S.SHARE:
        r = sv.load(Q, d, 4.); con = sv.con[d]
        for k, (p, t) in enumerate(sv.trains[d]):
            a = con["row"][k]
            for x, v in zip(p["stops"], r["first"][a:a + len(p["stops"])]): e[p["show"], x] = e.get((p["show"], x), 0) + S.SHARE[d] * float(v)
    return e
def against(e):
    """Boardings counted and modelled at every station with a count."""
    return np.array([[v, sum(e.get((l, q), 0) for q in s) + (e.get(("M2", "akm"), 0) if s == ["akm"] else 0)] for s, l, v in COUNTS])

_zones = None
def zones():
    global _zones
    if _zones is None: _zones = Z.Zones()
    return _zones
_city = {}
def city(y, cars=None):
    k = y, cars
    if k not in _city: _city[k] = Z.City(zones(), y, cars)
    return _city[k]

def options(y, feeder=1., reform=1., transfer=None, parallel=20., parking=1., fare=1., fuel=1., level="central", spaces=None, restraint=1.):
    """What a year has besides trains. feeder "today": today's buses, fares for a change and car parks; a number: how good the plan's feeder buses are (0.5: 20 minutes worse). reform: how much of the direct
    buses that rail duplicates goes. parallel: minutes on top for the buses and dolmuş left beside rail, where rail is quicker: dolmuş lines feed the stations instead from the day a line opens, so staying on them to the end costs a change, 20."""
    today = y == 2025 or feeder == "today"; path = P["level_path"].get(y, 0.)
    return dict(restraint=0. if today else restraint, pay=1. if today else 1 + (Z.A["pay"] - 1) * restraint * path, penalty=S.PENALTY, transfer=(Z.A["transfer"] if today else 0.) if transfer is None else transfer, feeders=0. if today else feeder, parallel=0. if today else parallel, reform=0. if today else reform * path, parking=parking, fare=fare, fuel=fuel, rail=LEVEL[level], spaces=M.PARKRIDE[2025 if today else y] if spaces is None else spaces)

class State:
    """What a year's trips settle to: how full the places at destinations and the car parks are, how fast the roads are, how full the trains and cabins are."""
    def __init__(s): s.bal = np.ones((5, zones().n)); s.m = Z.minutes_a_km()[0].copy(); s.shadow = np.zeros(NS); s.price = {}; s.load = {}
    def copy(s): o = State.__new__(State); o.bal, o.m, o.shadow, o.price, o.load = s.bal.copy(), s.m.copy(), s.shadow.copy(), dict(s.price), s.load; return o

class Plan:
    def __init__(m):
        sv = S.Service(M.PHASES, 2025); g = stage("calibration", key(sv.signature(), code=CORE, data=LAND), lambda: m.fit(sv)); m.c = g; S.PEAK = g["peak"]; m.perf = g["perf"]; m.v0 = g["v0"]; m.special = np.ones(NS)
        for s, v in g["special"].items(): m.special[IX[s]] = v
        g["state"].shadow = np.array([g["shade"].get(s, 0.) for s in M.SID]); m.states = {2025: g["state"]}; m.use(); m.key = g["key"] = net.digest([g["special"], g["peak"], g["perf"]]); m.sv25 = sv
    def use(m, fit="base"): C.A["theta"] = VARIANTS.get(fit, {}).get("theta", THETA); C.K[:], C.BETA[:] = m.perf[fit]

    # ---- fit to 2025 ----
    def settle(m, sv, st, n, load=True):
        """Constants for rail and car, and how fast trips fall off with the cost of getting there, so that 2025 has today's rail trips, car share and trip lengths."""
        c, opt = city(2025), options(2025); opt["price"] = np.zeros(NS); acc = Z.access(c, sv.op, 2025, opt)
        for it in range(n):
            o = Z.run(c, sv.cost, acc, Z.parkride(c, opt["spaces"], 2025, st.m, st.shadow, sv.op), st.m, st.bal, 2025, opt); v = o["zone"].sum(0); m.after(c, o, st, opt, traffic=False)
            C.K[0] += .95 * math.log((v[0] + v[1]) / RAIL); C.K[1] += 1.3 * math.log(v[2] / (c.total * C.A["car_share"])); km = o["stat"][:, 1] / o["stat"][:, 0]; tgt = PU.KM / (PU.KM @ PU.SHARE) * KM
            for p in range(5): C.BETA[p] *= (km[p] / tgt[p]) ** .8
            if load and it in (n // 3, 2 * n // 3): st.load = m.loads(sv, m.table(o, 2025, None)); sv.crowd(st.load)
        return o
    def fit(m, sv):
        M._near.clear(); _city.clear(); st = State(); C.K[:] = [0., -2.6]; C.BETA[:] = [.026, .07, .032, .037, .04]; m.special = np.ones(NS); o = m.settle(sv, st, 12)
        for _ in range(6):                                                                       # rush hours: the busiest hour takes 12% of a direction's day
            Q = m.table(o, 2025, None); a, _ = sections(sv, sv.load(Q, "weekday", 4.)); tot = {}
            for (l, x, y), v in a.items(): h = (v[:-1] + v[1:]).max(); tot.setdefault(l, []).append((h, h / v.sum()))
            share = sum(max(v)[0] * max(v)[1] for v in tot.values()) / sum(max(v)[0] for v in tot.values()); S.PEAK *= (.12 / share) ** 1.2
            if abs(share - .12) < .0005: break
        e = first(sv, Q); a = against(e); b1 = M.COUNTS_2025["B1"] / sum(v for (l, s), v in e.items() if l == "B1"); perf = {C.A["theta"]: (tuple(C.K), tuple(C.BETA))}; base = C.A["theta"]; v0 = o["km"]; sp = {}
        lines = {l: float(a[[k for k, r in enumerate(COUNTS) if r[1] == l]].sum(0) @ [0, 1] / a[[k for k, r in enumerate(COUNTS) if r[1] == l]].sum(0)[0]) for l in GROUPS.values()}; lines["B1"] = float(1 / b1)
        q0 = o["Q"].sum(0) + o["QP"].sum(0); g = np.ones(NS); seen = {s for r, _, _ in COUNTS for s in r}                # what is special about today's stations: boardings counted against the model's
        for _ in range(30):
            q = q0 * g[:, None] * g[None]; en = (q.sum(0) + q.sum(1)) / 2
            for r in {tuple(r) for r, _, _ in COUNTS}:
                k = [i for i, x in enumerate(COUNTS) if tuple(x[0]) == r]; share = a[k, 0].sum() / max(a[k, 1].sum(), 1.); want = np.clip(share, .5, 2.) * sum((q0.sum(0) + q0.sum(1))[IX[s]] / 2 for s in r)
                for s in r: g[IX[s]] *= (want / sum(en[IX[x]] for x in r)) ** .5
            for s in np.where(sv.op)[0]:
                if M.SID[s] not in seen: g[s] *= (np.clip(b1, .5, 2.) * (q0.sum(0) + q0.sum(1))[s] / 2 / max(en[s], 1e-9)) ** .5
        lr = np.log(np.maximum(a[:, 1], 1) / a[:, 0]); err = float(np.exp(np.sqrt(np.average(lr ** 2, weights=np.sqrt(a[:, 0]))))); z = o["zone"].sum(0); c = city(2025)
        out = dict(peak=S.PEAK, state=st, shade={s: float(v) for s, v in zip(M.SID, st.shadow) if v}, v0=v0, special={M.SID[i]: float(g[i]) for i in np.where(sv.op)[0]}, lines=lines, error=err, stations=[(r[0], r[1], r[2], float(x)) for r, x in zip(COUNTS, a[:, 1])], bus=[float(o["busin"].sum()), float(o["busout"].sum())], bycar=float(o["QP"].sum()), walk=[float(o["walkin"].sum()), float(o["walkout"].sum())], km=(o["stat"][:, 1] / o["stat"][:, 0]).tolist(), car_minutes=float(o["stat"][:, 3].sum() / o["stat"][:, 2].sum()), share={l: max(v)[1] for l, v in tot.items()})
        perf = dict(base=perf[base])
        for n, v in VARIANTS.items():
            keep = {k: C.A[k] for k in v}; C.A.update(v); C.K[:], C.BETA[:] = perf["base"]; m.settle(sv, st.copy(), 9, load=False); perf[n] = (tuple(C.K), tuple(C.BETA)); C.A.update(keep)
        C.K[:], C.BETA[:] = perf["base"]; out["perf"] = perf; return out

    # ---- one pass and what follows from it ----
    def today(m, y, fit="base", cars=None):
        """How easy getting about would be on today's rail, buses, roads and prices for the year's homes and destinations: what the number of trips is measured against."""
        k = y, fit, cars; m.was = getattr(m, "was", {})
        if k not in m.was:
            def make():
                m.use(fit); c, st, opt = city(y, cars), m.c["state"], options(2025)
                if st.load and getattr(m.sv25, "on", None) is not st.load: m.sv25.crowd(st.load, st.price); m.sv25.on = st.load
                return np.float32(Z.run(c, m.sv25.cost, Z.access(c, m.sv25.op, 2025, opt), Z.parkride(c, opt["spaces"], 2025, st.m, st.shadow, m.sv25.op), st.m, st.bal, 2025, opt)["comp"])
            m.was[k] = stage(f"today-{y}-{fit}-{cars}", key(m.key, k, net.open_in(y), code=CORE, data=LAND), make, quiet=True)
        return m.was[k]
    def table(m, o, y, extra=None):
        """Trips from home (rows) to destination (columns) by rail, with what is special about today's stations."""
        g = m.special ** (1 - (1 - KEEP) * P["level_path"].get(y, 0.)); QP = (o["Q"] + o["QP"]) * (g[:, None] * g[None])[None]; Q = QP.sum(0)
        if extra is not None: Q = Q + extra
        Q = Q.view(M.Trips); Q.purpose = QP; r = o["rush"]; Q.rush = r[:, 0] / np.maximum(r.sum(1), 1e-9) / Z.rush_share(); return Q
    def loads(m, sv, Q, dt=5.): return {d: sections(sv, sv.load(Q, d, dt), d)[0] for d in S.SHARE}
    def after(m, c, o, st, opt, traffic=True, damp=.6):
        """Moves a year's state towards what one pass gives."""
        T = c.A * o["stat"][:, :1]; a = o["att"]
        for p in Z.FIXED: st.bal[p] *= np.where(a[p] > 0, T[p] / np.maximum(a[p], 1e-9), 1.) ** .8; st.bal[p] /= np.average(st.bal[p], weights=T[p] + 1e-12)
        if opt["spaces"]: st.shadow = Z.fill_up(c, o, opt["spaces"], st.shadow)
        if traffic:
            m0, free = Z.minutes_a_km(); path = np.clip((c.year - 2025) / 28, 0, 1); room = 1 + (Z.ROADS[0] if opt.get("restraint") else Z.ROADS[1]) * path; r = (o["km"] / m.v0 / room[None]) ** Z.BACK; new = m0.copy(); new[:, :6] = free[None, :6] + (m0[:, :6] - free[None, :6]) * r; st.m = (st.m + damp * (new - st.m)).astype(np.float32)
    def cabins(m, st, L):
        """Riders a full gondola cannot take go elsewhere: minutes on top at its stations until the busiest hour fits."""
        for l, cap in M.GONDOLA_CAP.items():
            q = max([(v[:-1] + v[1:]).max() for (x, _, _), v in L["weekday"].items() if x == l], default=0) * P["term"] / cap
            if q > 0: st.price[l] = float(np.clip(st.price.get(l, 0.) + 4 * math.log(max(q, .2)), 0, 60))
    def solve(m, y, sv, st, n, crowd=True, fit="base", cars=None, branch=None, airport=None, **kw):
        """n passes for a year, each on the roads, trains and car parks that the one before left behind."""
        m.use(fit); opt = options(y, **kw); c = city(y, cars); st = st.copy(); opt["ref"] = m.today(y, fit, cars)
        if crowd and st.load and getattr(sv, "on", None) is not st.load: sv.crowd(st.load, st.price); sv.on = st.load
        ex, parts, Z_ = None, {}, None
        for it in range(n):
            k = (sv.op.tobytes(), y, opt["transfer"], opt["feeders"], opt["reform"], cars)
            if getattr(m, "_acc", (None,))[0] != k: m._acc = k, Z.access(c, sv.op, y, opt)
            o = Z.run(c, sv.cost, m._acc[1], Z.parkride(c, opt["spaces"], y, st.m, st.shadow, sv.op), st.m, st.bal, y, opt); Q = m.table(o, y); raw, back = np.asarray(Q).sum(1), np.asarray(Q).sum(0); ex = np.zeros((NS, NS)); parts = dict(walk=float(o["walkin"].sum()), feeder=float(o["busin"].sum()), parkride=float(o["QP"].sum())); e = IX["esenboga"]
            if sv.op[e] and y > 2025: t = P["airport_pax"][y] / 365 * (airport or P["airport_share"]) * P["airport_extra"]; w = raw * np.exp(-.01 * np.where(np.isfinite(sv.T[e]), sv.T[e], 0)) * sv.op; w[e] = 0; ex[:, e] += t * w / w.sum(); parts["airport"] = t
            b = {2046: 22.3 / 26.3, 2053: 1.}.get(y, 0) if branch is None else branch; Z_ = None
            if b and any(p["stops"][0] == "polatli" for p, _ in sv.trains["weekday"]): q, Z_ = M.polatli(dict(raw=raw, O=back, op=sv.op, branch_T=sv.T), b); ex += q; parts["polatli"] = float(q.sum())
            Q = m.table(o, y, ex); Q.zone = Z_; m.last = o; m.after(c, o, st, opt)
            if crowd and it < n - 1:
                L = m.loads(sv, Q); st.load = L if not st.load else {d: {k: .5 * (v + st.load[d].get(k, v)) for k, v in L[d].items()} for d in L}; m.cabins(st, L); sv.crowd(st.load, st.price); sv.on = st.load
        m.use(); return o, Q, parts, st, opt, c

    def state(m, y, sv=None):
        """The settled state of a year of the plan; every year starts from the one before."""
        f = os.path.join(STORE, f"plan-state-{y}.pkl")
        if y not in m.states and os.environ.get("UPGRADE"):                                  # an upgrade starts from the plan's own settled year
            st = pickle.load(open(f, "rb")); new = np.zeros(NS)
            for s, v in st.shadow.items():
                if s in IX: new[IX[s]] = v
            st.shadow = new; m.states[y] = st
        if y not in m.states:
            k = key(m.key, net.open_in(y), code=CORE + ("timetable.py",), data=LAND)
            def make():
                before = m.state(M.YEARS[M.YEARS.index(y) - 1]).copy(); before.load = {}; before.shadow = np.minimum(before.shadow, 10); return m.solve(y, sv or S.Service(M.PHASES, y), before, 6)[3]
            m.states[y] = stage(f"state-{y}", k, make); st = m.states[y].copy(); st.shadow = {s: float(v) for s, v in zip(M.SID, st.shadow) if v}; pickle.dump(st, open(f, "wb"))
        return m.states[y]

    def trips(m, y, sv, level="central", passes=2, start=None, **kw):
        """A year's trips on a timetable: what homes and destinations give (s), the trip table and its parts."""
        o, Q, parts, st, opt, c = m.solve(y, sv, start or m.state(y), passes, level=level, **kw); m.end = st; return m.seen(y, sv, o, Q, c), Q, parts

    def seen(m, y, sv, o, Q, c):
        """Figures about the trips near stations and in the whole city."""
        z = c.z; W, F = M.nearest(sv.op, y), np.zeros(NS); w = np.where(sv.op)[0]; from scipy.spatial import cKDTree
        d, j = cKDTree(M.XY[w]).query(c.xy); k = (d > P["walk_km"]) & (d <= P["feeder_km"]); np.add.at(F, w[j[k]], c.res[k]); near = np.bincount(z.of[:len(c.xy)], c.res * (d <= P["walk_km"]), z.n) / np.maximum(c.pop, 1e-9)
        v = o["zone"]; r = v[:, 0] + v[:, 1]; t = v.sum(0); tr = t[0] + t[1]; n = (v[:, :4] * near[:, None]).sum(0); taxi = float((c.pop * near).sum() * C.A["trips"] * (PU.SHARE @ PU.SERVIS)); tot = n.sum() + taxi; one = np.ones(NS)
        dj, _ = cKDTree(M.XY[w]).query(c.jx); q = Q.purpose
        return dict(year=y, op=sv.op, W=W, F=F, raw=np.asarray(Q).sum(1), O=np.asarray(Q).sum(0), cover=one * float(c.opp[dj <= P["walk_km"]].sum()), mix=[one * float(x) for x in ((n[0] + n[1]) / tot, n[2] / tot, (n[3] + taxi) / tot)], own=one * float((r * c.own[4]).sum() / tr), rail=one * t[4] / tr, car=one * t[5] / tr, bus=one * t[6] / tr, faster=one * t[7] / tr, bycar=one * t[8] / tr, why=[x.sum(1) / np.maximum(q.sum(0).sum(1), 1e-300) for x in q],
                    modes=dict(rail=float(tr), car=float(t[2]), bus=float(t[3]), servis=float(c.pop.sum() * C.A["trips"] * (PU.SHARE @ PU.SERVIS)), parkride=float(t[1]), bus_in=float(o["busin"].sum()), bus_out=float(o["busout"].sum()), walk_in=float(o["walkin"].sum()), walk_out=float(o["walkout"].sum()), car_km=(o["km"] / Z.A["people"]).tolist(), residents=float(c.pop.sum()), new=float(o["fresh"][0]), km=float(t[9] / tr)), cars=o["QP"].sum(0).sum(1) / 2 / Z.A["pr"]["people"])

def local(rounds=14):
    """Where jobs, students and visitors are that the maps miss: at stations with more boardings than the model gives, places within about 1 km get more of them, and the other way round, between half and four times what the maps show."""
    f = os.path.join(M.DATA, "local.json"); m = Plan.__new__(Plan); m.special = np.ones(NS); m.v0 = 1.; sv = S.Service(M.PHASES, 2025); st = State(); C.K[:] = [0., -2.6]; C.BETA[:] = [.026, .07, .032, .037, .04]; names = [r[0][0] if len(r[0]) == 1 else None for r in COUNTS]; v = {}
    if os.path.exists(f): os.remove(f)
    M._near.clear(); _city.clear(); o = m.settle(sv, st, 6, load=False)
    for it in range(rounds):
        Q = m.table(o, 2025); a = against(first(sv, Q)); q = np.asarray(Q)
        for r in {tuple(r[0]) for r in COUNTS}:
            k = [i for i, x in enumerate(COUNTS) if tuple(x[0]) == r]; i = [IX[s] for s in r]; dst, hm = q[:, i].sum(), q[i].sum(); g = (a[k, 0].sum() / max(a[k, 1].sum(), 1)) ** (.6 * dst / (dst + hm) * (1.6 if dst > hm else .6))
            for s in r: v[s] = float(np.clip(v.get(s, 1.) * g, .5, 4.))
        json.dump({s: round(x, 3) for s, x in sorted(v.items())}, open(f, "w"), indent=0); M._near.clear(); _city.clear(); o = m.settle(sv, st, 2, load=False)
        lr = np.log(a[:, 1] / a[:, 0]); print(it, "typical miss x%.2f" % np.exp(np.sqrt(np.average(lr ** 2, weights=np.sqrt(a[:, 0])))), "to stations: on foot %d, by bus %d, by car %d; from stations by bus %d" % (o["walkin"].sum(), o["busin"].sum(), o["QP"].sum(), o["busout"].sum()), flush=True)
if __name__ == "__main__" and sys.argv[1:] == ["local"]: local()
