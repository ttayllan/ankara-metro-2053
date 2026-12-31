"""The whole city in zones, and the choice of every trip between rail, car and bus.

Zones are half-kilometre squares where people live, work or study close together and 1.5 km squares elsewhere. Costs are weighted minutes: walks and waits count double, a change of train or bus
counts 10 minutes (PENALTY in simulate.py), crowded trains count longer, and money is turned into minutes at VALUE lira a minute. Rail is reached on foot, by bus or by car at a park-and-ride station.
zones.c does the sums."""
import csv, ctypes, json, math, os
import numpy as np
from scipy.spatial import cKDTree
import bus, compete as C, model as M, purposes as PU
from stages import stage, key, STORE
import net
A = dict(mu=.10,                       # how strongly people choose between routes, stations and ways to the station that differ by a minute
         walk=bus.WALK, reach=1.6,     # minutes for a straight km on foot; the longest walk to a station in km
         board=(16., 32., 28.),              # extra minutes people count for taking a bus to rail, besides the walk, wait, ride and change: feeder lines, and lines that go on to the centre, whose riders mostly stay on, except at Kızılay (third number), where many lines end; from the fit to today's stations
         value=2.4,                    # lira a minute: about 145 lira an hour, 60% of the average net wage
         fare=28.5, transfer=6.,       # average fare paid, lira: 40 for a full ticket, 20 for students, nothing for the over-65s; and what riders count for a change today, less than the 20 and 12 lira in the tariff,
                                      # because transfers became free on EGO's ring lines in July 2025 and rail riders did not rise
         income=.5,                   # trips a person makes grow with this power of car ownership
         fuel=4.1, people=1.4, detour=1.35,          # lira a km that drivers count: 5.9 for petrol, diesel and LPG cars together, of which people have about 70% in mind; people in a car; road km to a straight km
         parking=(200., .40),          # lira for a stay in a car park in the centre (the city's tariff there: 150 to 2 hours, 200 to 8, 250 beyond), share of drivers who pay there: an assumption
         paid=(4., 6., 70000.),        # where parking is paid: full within so many km of Kızılay, nowhere beyond so many, and less where fewer people live and work within 1 km; Kızılay and Ulus are one tariff zone, suburbs park free
         dolmus=(7., 30.),             # minutes that a dolmuş trip counts more than the formula in compete.py: to or from the centre, where the dolmuş lines run, and between other places
         owners=20.,                   # minutes more that a bus or dolmuş trip counts for people with a car at hand: few of them take the bus, more take rail
         new=(.02, .02, .02, .04, .04),            # share of trips added for every minute that getting about becomes easier than today: work and education half of health and other trips; set so that 10% higher fares take 3% of public transport trips
         newcar=.33,                    # the same for people with a car at hand, against the others: they mostly change how they travel, not how often
         fewer=.15,                     # share of cars that households next to a station give up once rail reaches the whole city, fading to nothing at 1 km
         pay=6.,                        # the plan's restraint on driving by 2053, against today's parking cost: twice as many drivers pay (80% in the centre) and prices are three times today's, 600 lira; the city's roads get no wider
         delay=.8,                     # share of extra traffic delay that buses suffer too
         synced=(6., 3.), every=8., feeder=16., far=6., near=.45,      # the plan's feeder buses, about as good as the best fifth of today's ring lines: minutes of walk and wait, km/h in a straight line and longest trip in km; not for homes within near km of a station
         mode=dict(T=0., F=4., TF=6.), line=dict(M2=(13., 3.), B1=(7., 0.)),       # minutes that light rail, funicular and gondola stops count more than a metro station: none for light rail, as the surveys that compare the two centre on no difference (see README.md); the same for today's stations on single lines, from the fit, today and once the plan is built. Keçiören has direct buses and dolmuş to the centre all around its line, more than the model's formula for dolmuş knows: they turn to feeding rail, and what is left is for its depth. Başkentray has a fare of its own, which goes as the single fare comes in
         pr=dict(reach=15., park=4., informal=20., turnover=1.1, people=1.25))         # to the station by car: longest drive in a straight line, minutes to park and walk in, minutes that parking in the street or being dropped off counts more, cars a day for each space, riders in each car
FINE, COARSE, DENSE = .5, 1.5, 700.    # zone sizes in km; people and jobs per square km that make fine zones
AR = 6

class Zones:
    """The zones, the same in every year: where homes and destinations lie, and road km between zones."""
    def __init__(z):
        keep = {k: M.P.get(k) for k in ("near_growth", "near_jobs", "maps_only")}; M.P.update(near_growth=0., near_jobs=0., maps_only=1); M._near.clear(); M.grow("growth.csv"); xy, res, jx, opp, dn = M.landuse(2053); r0 = M.landuse(2025)[1]; M.P.update(keep); M._near.clear(); M.grow(M.CASE)          # the same squares whatever the network and the growth
        z.jx = jx; nh = len(xy); b = np.floor(jx / COARSE).astype(int); u, c = np.unique(b, axis=0, return_inverse=True); c = c.ravel()
        dens = np.bincount(c, dn, len(u)) / COARSE ** 2; fine = dens[c] > DENSE; k = np.c_[fine, np.where(fine[:, None], np.floor(jx / FINE), b)].astype(int); u, c = np.unique(k, axis=0, return_inverse=True); z.of = c.ravel(); z.n = len(u); z.nh = nh
        z.half = np.where(u[:, 0] == 1, FINE, COARSE) / 2; w = np.r_[res + .5 * r0, 0 * dn[nh:]] + dn * .5 + 1e-6; W = np.bincount(z.of, w, z.n); z.xy = np.stack([np.bincount(z.of, w * jx[:, d], z.n) / W for d in (0, 1)], 1)
        z.zone = C.zones(z.xy); z.key = net.digest(z.xy.tobytes(), z.half.tobytes())
        f = os.path.join(STORE, f"km-{z.key}.npy")
        if not os.path.exists(f):
            L = np.zeros((z.n, z.n, AR), np.uint16)
            for i in range(0, z.n, 200): l, _ = C.lengths(z.xy[i:i + 200], z.xy); L[i:i + 200] = np.round(l[..., :AR] * 100)
            i = np.arange(z.n); L[i, i] = np.round(C.zones(z.xy) * (z.half * .9 * 100)[:, None]); np.save(f + f".{os.getpid()}.npy", L); os.replace(f + f".{os.getpid()}.npy", f)
        z.L = np.load(f, mmap_mode="r")
    def km(z, i): return np.asarray(z.L[i]).sum(-1) * .01

_buses = {}
def buses(z, year=2025, reform=0.):
    """Weighted minutes between zones by bus or dolmuş, and to every station on one bus, for the two periods, without fares. reform: how far the plan's bus reform has gone: direct routes that rail duplicates are gone at 1."""
    if reform:
        a, one = buses(z); b, two = _table(z, year); return (a + reform * (b.astype(np.float32) - a)).round().clip(0, 65535).astype(np.uint16), one + reform * (np.minimum(two, 1e4) - np.minimum(one, 1e4))
    return _table(z, 2025)
def _table(z, year):
    rail = None if year == 2025 else M.XY[M.opened(M.PHASES, M.YEARS.index(year))]; k = net.digest(z.key, [M.SID, M.XY.round(3).tolist()], net.files("bus_routes.json.gz", "bus.py", "zones.c"), A["dolmus"], A["transfer"] / A["value"], [] if rail is None else rail.round(3).tolist())
    if k not in _buses:
        f = os.path.join(STORE, f"bus-{k}.npz")
        if not os.path.exists(f):
            D, one = bus.matrices(z.xy, z.half, M.XY, fare=A["transfer"] / A["value"], rail=rail); X = z.xy; km = np.hypot(X[:, None, 0] - X[None, :, 0], X[:, None, 1] - X[None, :, 1]).astype(np.float32); np.fill_diagonal(km, z.half * .9)
            out = []; mid = np.array([np.hypot(*(X - q).T) for q in bus.CENTRE]).min(0) < 1.5; far = np.where(mid[:, None] | mid[None], *A["dolmus"]).astype(np.float32)
            for p in (0, 1): g = (C.bus(km) + far + 8.) * (1.05 if p == 0 else .97); b = -np.logaddexp(-.08 * np.minimum(D[p], 1e4), -.08 * g) / .08; out.append(np.clip(np.round(b * 100), 0, 65535).astype(np.uint16))       # the better of the two counts most
            np.savez(f + f".{os.getpid()}.npz", B=np.array(out), one=np.array(one)); os.replace(f + f".{os.getpid()}.npz", f)
        r = np.load(f); _buses[k] = r["B"], r["one"]
    return _buses[k]

# ---- what a year's trips depend on ----------------------------------------------------------------
HOURS = np.array([927, 1165, 1520, 1306, 1121, 1125, 1164, 1181, 1257, 1296, 1393, 1679, 1709, 1318, 1059, 1013, 991, 924.])          # seconds for 10 km, 06:00-23:00 on weekdays, 2025 (TomTom); 755 on empty roads
SHARE = np.array([2, 7, 10, 6, 4.5, 4.5, 5, 5.5, 6, 7, 8, 11, 9.5, 5.5, 3.5, 2.5, 1.7, .8]); RUSHH = np.array([0, 1, 1, .5, 0, 0, 0, 0, 0, 0, 1, 1, 1, .5, 0, 0, 0, 0])
BACK = 2.2                             # delay grows with the 2.2th power of traffic
ROADS = np.array([[0., 0., 0., 0., 0., .15], [0., .10, .10, .10, .10, .25]])       # more road room by 2053: centre, north, east, south, west, outer; with the plan's restraint on driving and without
def minutes_a_km():
    """Today's minutes a straight km in six areas and the fixed minutes of a car trip: rush hours, other times, empty roads."""
    p8, free, _ = C.fit(); w = lambda h: ((HOURS - 755) * SHARE * h).sum() / (SHARE * h).sum() / (1520 - 755); return np.array([free + w(RUSHH) * (p8 - free), free + w(1 - RUSHH) * .93 * (p8 - free)], np.float32), np.asarray(free, np.float32)      # weekends are a little quieter than weekdays outside the rush hours
def rush_share():
    """Share of each purpose's trips in a week that start in the rush hours."""
    t = np.arange(0, 1440, 5.); r = ((t >= bus.RUSH[0]) & (t < bus.RUSH[1])) | ((t >= bus.RUSH[2]) & (t < bus.RUSH[3])); return np.array([PU.WEEKDAY[p] * np.mean([PU.curve(x, t)[r].sum() for x in PU.WAVES["weekday"][p]]) for p in range(5)])
DOM = np.array([0, 0, 0, 1, 1], np.int32)              # the period that decides where people go: rush hours for work and education
FIXED = (0, 1, 2, 3)                   # purposes whose destinations have a fixed number of places: jobs, schools, universities, hospitals

def fewer(year, xy, jx, at):
    """Cars per person near stations against what they would be without the new lines: the closer the station and the more of the city's destinations rail reaches, the fewer."""
    def share(y):
        o = M.XY[M.opened(M.PHASES, M.YEARS.index(y))]; t = cKDTree(o); return 1 - A["fewer"] * np.clip(1 - t.query(xy)[0], 0, 1) * float((PU.SHARE @ at)[t.query(jx)[0] <= 1.].sum())
    return share(year) / share(2025)
class City:
    """Zones with a year's residents, cars and destinations, whatever the rail network."""
    def __init__(c, z, year, cars=None):
        xy, res, jx, opp, dn = M.landuse(year); c.z, c.year = z, year; n, h = z.n, len(xy); at = M.attract(year); c.res, c.xy, c.jx = res, xy, jx; c.pop = np.bincount(z.of[:h], res, n); own = C.owners(year, M.CD, M.CXY, M.CR, xy, M.P["housing"], cars, fewer(year, xy, jx, at))
        c.opp = PU.SHARE @ at; o = np.bincount(z.of[:h], res * own, n) / np.maximum(c.pop, 1e-9); c.O = np.array([PU.SHARE[p] * (1 - PU.SERVIS[p]) * c.pop * C.A["trips"] for p in range(5)], np.float32); c.own = np.array([o * k for k in PU.CAR], np.float32)
        c.A = np.array([np.bincount(z.of, a, n) for a in at]); c.dens = np.bincount(z.of, dn, n); t = cKDTree(z.xy); w = c.dens; c.around = np.array([w[q].sum() for q in t.query_ball_point(z.xy, 1.)]) * np.minimum(1, np.pi / np.maximum(z.half * 2, 1.) ** 2); c.total = c.pop.sum() * C.A["trips"]
        q = np.where(c.pop > 0, np.maximum(o, .05), 1.) ** A["income"]; c.O = (c.O * (q / np.average(q, weights=np.maximum(c.pop, 1e-9)))[None]).astype(np.float32)

_depth = {}
def comfort(year):
    """Weighted minutes between the street and the platform, twice what they take, and for lines that people like less: by station, for its best line."""
    if not _depth: _depth.update({(r["station"], r["line"]): float(r["metres"]) for r in csv.DictReader(open(os.path.join(M.DATA, "depths.csv")))})
    e = np.full(M.NS, 99.); ph = M.YEARS.index(year); old = {l: {s for p in net.pieces(net.PHASES, 0, l) for s, _ in p} for l in A["line"]}
    for l in net.NET["lines"]:
        k = l.rstrip("0123456789KP"); on = [s for p in net.pieces(net.PHASES, ph, l) for s, _ in p]
        for s in on: q = _depth.get((s, l), 0. if k in ("T", "B", "F", "TF") else 15.); e[M.IX[s]] = min(e[M.IX[s]], 2 * (.7 + q / 20) + A["mode"].get(k, 0.) + (A["line"][l][0] + (A["line"][l][1] - A["line"][l][0]) * M.P["level_path"].get(year, 0.) if l in A["line"] and s in old.get(l, ()) else 0.))
    return e
def top(E, B, K):
    """The K best stations of every zone. E: exp(-mu cost) by zone and station, B: the part of it that is by bus."""
    q = np.argpartition(-E, K - 1, axis=1)[:, :K]; e = np.take_along_axis(E, q, 1); return q.astype(np.int32), e.astype(np.float32), np.where(e > 0, np.take_along_axis(B, q, 1) / np.maximum(e, 1e-300), 0).astype(np.float32)
def access(c, op, year, opt):
    """Ways between homes and stations, and between stations and destinations, on foot and by bus."""
    z = c.z; mu = A["mu"]; o = np.where(op)[0]; S = M.XY[o]; add = comfort(year)[o]; one = buses(z, year, opt["reform"])[1].mean(0)[:, :, o]; hub = np.hypot(*(S - bus.CENTRE[0]).T) < .5; one = np.minimum(one[0] + A["board"][0], one[1] + np.where(hub, A["board"][2], A["board"][1])); out = []
    d = np.hypot(z.xy[:, None, 0] - S[None, :, 0], z.xy[:, None, 1] - S[None, :, 1]); walk1 = np.maximum(d.min(1), 0); change = opt["penalty"] + opt["transfer"] / A["value"]; f = opt["feeders"]
    for side, (pts, w, of) in enumerate(((c.xy, c.res, z.of[:len(c.xy)]), (c.jx, c.opp, z.of))):
        a, b, q = M.pairs(pts, S, A["reach"]); W = np.maximum(np.bincount(of, w, z.n), 1e-12); E = np.zeros((z.n, len(o))); np.add.at(E, (of[a], b), w[a] * np.exp(-mu * (2 * A["walk"] * q + add[b]))); E /= W[:, None]
        by = np.minimum(one, 1e4)
        if f: plan = A["board"][0] + 2 * A["synced"][0] + 2 * (A["every"] / 2 if side == 0 else A["synced"][1]) + d / A["feeder"] * 60; by = np.minimum(by, np.where((d <= A["far"]) & (walk1[:, None] > A["near"]), plan + (1 - f) * 40, 1e4))
        B = np.exp(-mu * np.minimum(by + change + add[None], 1e4)) * (by < 9e3); i, e, s = top(E + B, B, KA); out.append((o[i].astype(np.int32), e, s))
    return out
KA, KP = 6, 8
def parkride(c, spaces, year, m, shadow, op):
    """Ways to stations by car. spaces: {station: number} of the park-and-ride stations; at other stations people are dropped off or park in the street, which counts `informal` minutes more.
    shadow: minutes that keep each car park from overflowing; the rest parks in the street."""
    z = c.z; o = np.where(op)[0]; S = M.XY[o]; k = (z.key, year, op.tobytes(), json.dumps(spaces, sort_keys=True), np.asarray(m).tobytes(), carkm(year))
    if getattr(c, "_pr", (None,))[0] != k:
        L, d = C.lengths(z.xy, S); near = c.around[cKDTree(z.xy).query(S)[1]]; formal = np.array([M.SID[s] in spaces for s in o]); extra = np.where(formal, 1.5 * A["pr"]["park"], A["pr"]["informal"] + 1.5 * C.park(near)); c._pr = k, L @ m.mean(0) + 2 * C.A["start"] + d * carkm(year) + extra[None] + comfort(year)[o], d, formal
        E = np.where((d <= A["pr"]["reach"]) & (d > .8), np.exp(-A["mu"] * c._pr[1]), 0); q = np.argpartition(-E, KP - 1, 1)[:, :KP]; c._pr = k, q, np.take_along_axis(E, q, 1), formal       # the same stations for a zone however full their car parks are
    _, q, E, formal = c._pr; sh = np.where(formal, np.minimum(shadow[o], A["pr"]["informal"]), 0); return o[q].astype(np.int32), (E * np.exp(-A["mu"] * sh[q])).astype(np.float32)
def fill_up(c, o, spaces, shadow):
    """The shadow minutes at which every car park is just full, given the last pass: riders by car from every zone move to other stations, or partly give up, as car parks fill."""
    k, q, E, formal = c._pr; mu = A["mu"]; op = np.where(np.frombuffer(k[2], bool))[0]; n = len(op); z = o["zone"][:, 1]; use = z > 0; z, q, E = z[use], q[use], E[use]; seen = o["QP"].sum(0).sum(1)[op]; sh = np.where(formal, np.minimum(shadow[op], A["pr"]["informal"]), 0); g = np.ones(n)
    at = lambda v: np.bincount(q.ravel(), v.ravel(), n)
    for _ in range(40): w = E * np.exp(-mu * sh[q]) * g[q]; r = at(w * (z / np.maximum(w.sum(1), 1e-300))[:, None]); g = np.clip(g * (np.maximum(seen, 1.) / np.maximum(r, 1.)) ** .7, .05, 20)
    first = np.maximum((E * np.exp(-mu * sh[q]) * g[q]).sum(1), 1e-300); cap = np.full(n, 1e12); f = np.where(formal)[0]; cap[f] = [spaces[M.SID[op[i]]] * A["pr"]["turnover"] * 2 * A["pr"]["people"] for i in f]; s = sh.copy()
    for _ in range(200): w = E * np.exp(-mu * s[q]) * g[q]; t = np.maximum(w.sum(1), 1e-300); r = at(w * (z * (t / first) ** .6 / t)[:, None]); s = np.where(formal, np.clip(s + 4 * np.log(np.maximum(r, 1.) / cap), 0, A["pr"]["informal"]), 0)
    new = np.zeros_like(shadow); new[op] = .4 * sh + .6 * s; return new
def carkm(year, fuel=1.): return A["fuel"] * A["detour"] / A["people"] / A["value"] * fuel * (1 - .30 * M.P["level_path"].get(year, 0.))          # electric cars: 30% cheaper to run by 2053
P_ = lambda a, t: a.ctypes.data_as(ctypes.POINTER(t))
def paid(c):
    """How far parking is paid for in every zone, 0 to 1."""
    near, far, dense = A["paid"]; d = np.hypot(*(c.z.xy - bus.CENTRE[0]).T); return np.clip((far - d) / (far - near), 0, 1) * np.clip(c.around / dense, 0, 1)
def run(c, sk, acc, pr, m, bal, year, opt):
    """One pass. sk: weighted minutes between stations in the two periods (inf where there is no way)."""
    z = c.z; n, ns = z.n, M.NS; f32 = lambda x: np.ascontiguousarray(x, np.float32); f, i, d = ctypes.c_float, ctypes.c_int, ctypes.c_double; T = f32(np.where(np.isfinite(sk), np.exp(-A["mu"] * np.where(np.isfinite(sk), sk, 0)), 0)); B, _ = buses(z, year, opt["reform"]); m0, _ = minutes_a_km()
    park = C.park(c.around); money = opt["parking"] * A["parking"][0] / 2 / A["people"] * A["parking"][1] * opt.get("pay", 1.) * paid(c) / A["value"]; carx = f32(np.tile(2 * C.A["start"] + 1.5 * park + money, (2, 1))); fare = opt["fare"] * A["fare"] / A["value"]
    ref = opt.get("ref"); ref = None if ref is None else f32(ref); beta, sig = f32(C.BETA), f32(rush_share()); AA = f32(c.A * bal); o = dict(Q=np.zeros((5, ns, ns)), QP=np.zeros((5, ns, ns)), att=np.zeros((5, n)), rush=np.zeros((5, 2)), km=np.zeros((2, AR)), zone=np.zeros((n, 12)), walkin=np.zeros(ns), walkout=np.zeros(ns), busin=np.zeros(ns), busout=np.zeros(ns), stat=np.zeros((5, 4)), comp=np.zeros((5, n, 2)), fresh=np.zeros(1)); (hs, hc, hb), (es, ec, eb) = acc
    if not hasattr(z, "mem"): z.mem = np.ascontiguousarray(z.L)
    bus.lib().choose(i(n), i(ns), i(KA), i(KP), P_(hs, i), P_(hc, f), P_(hb, f), P_(es, i), P_(ec, f), P_(eb, f), P_(pr[0], i), P_(pr[1], f), P_(T, f), z.mem.ctypes.data_as(ctypes.c_void_p), P_(f32(m), f), P_(m0, f), B.ctypes.data_as(ctypes.c_void_p), f(A["delay"]), f(fare), P_(carx, f), f(carkm(year, opt["fuel"])),
                      f(C.A["theta"]), f(A["mu"]), f(C.K[0] + C.A["theta"] * fare + opt.get("rail", 0.)), f(C.K[1]), f(opt["parallel"]), f(A["owners"]), P_(f32(c.A), f), None if ref is None else P_(ref, f), P_(f32(np.array(A["new"]) / np.array(C.BETA)), f), P_(f32(np.array(A["new"]) * A["newcar"] / np.array(C.BETA)), f), i(5), P_(c.O, f), P_(c.own, f), P_(AA, f), P_(beta, f), P_(sig, f), P_(DOM, i),
                      *(P_(o[k], d) for k in ("Q", "QP", "att", "rush", "km", "zone", "walkin", "walkout", "busin", "busout", "stat", "comp", "fresh"))); return o
