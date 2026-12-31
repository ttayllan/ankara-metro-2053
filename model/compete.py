"""What rail competes with: driving times and bus times fitted to 40 sampled weekday trips, car ownership by district, and the choice between the three."""
import csv, json, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); KX, KY = 111.32 * np.cos(np.radians(39.93)), 111.0
CENTRE = np.array([32.8541 * KX, 39.9208 * KY])                    # Kızılay
A = dict(theta=.035,                       # how strongly people react to a minute door to door
         wait=2.0, walk=12.0,              # minutes waiting count double; walking to and from rail
         beta=.055,                        # how fast trips fall off with the cost of getting there; gives car trips of 32 minutes on average, as in the household survey (31.6)
         trips=1.25, car_share=.45,        # motorised trips a resident a day; share of them by car today
         bus=(23.9, 1.93, 5.0),            # bus or dolmuş: minutes door to door, minutes a straight-line km, minutes waiting
         parallel=10.,                     # minutes added to a bus trip once direct buses that duplicate rail feed it instead; a change to another bus would cost 20, but some direct buses and dolmuş stay
         start=2.0, park=(1.0, 8.0),       # minutes to reach the car, and to park and walk where few or many people are around
         hh=2.9,                           # people in a household
         growth={2025: 1., 2032: 1.05, 2038: 1.09, 2046: 1.12, 2053: 1.15},          # cars per person against 2025 if nothing holds them back
         held={2025: 1., 2032: 1.011, 2038: 1.028, 2046: 1.042, 2053: 1.059})          # the plan: a limit on ownership keeps cars per person at today's level; these make up for the fewer cars near stations
# cars per 1,000 people, relative to each other: estimates from TÜİK's 2023 household status by district; scaled so that the city matches the province's 367
OWN = dict(Çankaya=500, Yenimahalle=430, Etimesgut=410, Gölbaşı=400, Keçiören=320, Pursaklar=300, Sincan=290, Mamak=280, Altındağ=230, Akyurt=330, Çubuk=330, Kahramankazan=340, Elmadağ=310)
CITY = 367.
K = [0., 0.]                               # constants of rail and car against the bus, set by calibrate()
BETA = [A["beta"]] * 5                      # how fast trips for each purpose fall off with the cost of getting there; set by calibrate() so that their lengths compare as in the survey

ZONES = ["centre", "north", "east", "south", "west", "outer"]
def zones(p):
    x, y = (p - CENTRE).T; r = np.hypot(x, y); core = r < 4; north = ~core & (y > 0) & (x > -5.5) & (x < 6) & (r < 13); east = ~core & (x >= 0) & ~north & (r < 13)
    south = ~core & (y <= 0) & (x < 0) & (x > -6) & (r < 13); west = ~core & (x <= -5.5) & (r < 19) & ~south
    return np.stack([core, north, east, south, west, ~(core | north | east | south | west)], 1).astype(np.float32)
def lengths(a, b, n=24):
    """Straight-line km in each zone for all pairs a x b, plus one for the fixed minutes; and the distance."""
    out = np.zeros((len(a), len(b), 7), np.float32); d = np.hypot(a[:, None, 0] - b[None, :, 0], a[:, None, 1] - b[None, :, 1])
    for u in (np.arange(n) + .5) / n: out[..., :6] += (zones((a[:, None] * (1 - u) + b[None] * u).reshape(-1, 2)) / n).reshape(len(a), len(b), 6)
    out[..., :6] *= d[..., None]; out[..., 6] = 1; return out, d
_fit = None
def fit():
    """Minutes a km in each zone at 08:00, on empty roads and averaged over a weekday's trips with TomTom's hourly profile."""
    global _fit
    if _fit is not None: return _fit
    from scipy.optimize import lsq_linear
    st = json.load(open(os.path.join(HERE, "data/network.json"), encoding="utf-8"))["stations"]; st.setdefault("pursaklar", dict(lat=40.039, lon=32.8998)); st.setdefault("mayis19", dict(lat=39.98832, lon=32.85241)); q = lambda s: np.array([[st[s]["lon"] * KX, st[s]["lat"] * KY]])
    r = list(csv.DictReader(open(os.path.join(HERE, "data/sampled_trips.csv"), encoding="utf-8"))); X = np.array([lengths(q(x["origin"]), q(x["destination"]), 60)[0][0, 0] for x in r]); o = []
    for c, pr in (("car_peak_min", 2.5), ("car_free_min", 1.7)):
        t = np.array([float(x[c]) for x in r]); o.append(lsq_linear(np.vstack([X / np.sqrt(t)[:, None], np.eye(7) * .3]), np.r_[np.sqrt(t), .3 * np.array([pr] * 6 + [4.])], bounds=(.8, 15)).x)
    tom = np.array([927, 1165, 1520, 1306, 1121, 1125, 1164, 1181, 1257, 1296, 1393, 1679, 1709, 1318, 1059, 1013, 991, 924.])       # seconds for 10 km, 06:00-23:00 on weekdays, 2025 (TomTom)
    use = np.array([2, 7, 10, 6, 4.5, 4.5, 5, 5.5, 6, 7, 8, 11, 9.5, 5.5, 3.5, 2.5, 1.7, .8]); w = ((tom * use).sum() / use.sum() - 755) / (1520 - 755)
    _fit = o[0], o[1], o[1] + w * (o[0] - o[1]); return _fit
_store = {}
def between(key, a, b):
    """Minutes driving, and straight-line km, for all pairs."""
    if key not in _store: L, d = lengths(a, b); _store[key] = (L @ fit()[2].astype(np.float32), d)
    return _store[key]
_grid = {}
def grid(year, xy, jx, opp):
    """The whole city's destinations on a 1 km grid: middles of the squares and each destination's square."""
    if year not in _grid:
        lo = np.minimum(xy.min(0), jx.min(0)) - .5; i = np.floor(jx - lo).astype(int); u, c = np.unique(i[:, 0] * 10000 + i[:, 1], return_inverse=True); _grid[year] = (lo + np.stack([u // 10000, u % 10000], 1) + .5, c)
    return _grid[year]
def cars_per_1000(district, xy, res):
    c = np.array([OWN[x] for x in district], float); x, y = (xy - CENTRE).T; c = np.where((np.asarray(district) == "Çankaya") & ((x < -7.5) | (y < -6.5)), c * 1.25, c)       # Çayyolu, Yaşamkent, Oran and İncek: more cars than the rest of Çankaya
    return c * CITY / ((c * res).sum() / res.sum())
def owners(year, district, cxy, cres, xy, housing, growth=None, fewer=1.):
    """Chance that a household has a car, at every cell; new housing counts as 10% above its district. Whether it is free for a trip depends on the purpose."""
    c = cars_per_1000(district, cxy, cres); s = c[0] / OWN[district[0]] if district[0] != "Çankaya" else c.mean() / 400; new = np.array([OWN[d] * 1.1 * s for d, *_ in housing]); c = np.r_[c, new][:len(xy)] * (A["held"][year] if growth is None else growth) * fewer
    return 1 - np.exp(-c / 1000 * A["hh"])
def park(dens): a, b = A["park"]; return a + b * np.clip(np.asarray(dens) / 150000, 0, 1)
def bus(km): a, b, w = A["bus"]; return a + b * km + w * A["wait"]
def reform(rail, bus, minutes):
    """Bus minutes after the reform: the whole addition where rail is at least 5 minutes quicker than the bus, none where it is 5 or more slower."""
    return bus + minutes * np.clip(np.where(np.isfinite(rail), bus - rail, -99) / 10 + .5, 0, 1)
def choice(rail, car, bus, own):
    """Shares of rail, car and bus, and the combined cost in minutes, for people who have a car at hand with chance own."""
    t = A["theta"]; r, c, b = np.exp(-t * rail - K[0]), np.exp(-t * car - K[1]), np.exp(-t * bus); s1, s0 = r + c + b, r + b
    return own * r / s1 + (1 - own) * r / s0, own * c / s1, own * b / s1 + (1 - own) * b / s0, -(own * np.log(s1) + (1 - own) * np.log(s0)) / t

def bycar(rail, car, bus, own):
    """Of the people who take rail, the share who would drive if there were none."""
    t = A["theta"]; r, c, b = np.exp(-t * rail - K[0]), np.exp(-t * car - K[1]), np.exp(-t * bus); u = own * r / (r + c + b); return u * c / (c + b) / np.maximum(u + (1 - own) * r / (r + b), 1e-300)

def city(year, name="homes"):
    """The whole city without rail: a function giving, for a purpose's destinations, distance decay and car constant, the car's share, and mean minutes and km."""
    import model as M
    xy, res, jx, opp, dn = M.landuse(year); gx, cell = grid(year, xy, jx, opp); own = owners(year, M.CD, M.CXY, M.CR, xy, M.P["housing"]); i = np.floor(xy - xy.min(0)).astype(int); u, h = np.unique(i[:, 0] * 10000 + i[:, 1], return_inverse=True)
    hw = np.bincount(h, res, len(u)); keep = hw > 0; hx = (xy.min(0) + np.stack([u // 10000, u % 10000], 1) + .5)[keep]; ow = (np.bincount(h, res * own, len(u))[keep] / hw[keep])[:, None]; n = hw.sum(); w = hw[keep] / n; d, km = between((name, year), hx, gx); on = lambda a: np.bincount(cell, a, len(gx))
    car, by = d + A["start"] + park(0.) + 1., bus(km)
    d, km, car, by, ow = (np.asarray(v, np.float32) for v in (d, km, car, by, ow)); none = np.float32(1e4); last = {}
    def look(gw, beta, free):
        k = (A["theta"], K[1], free)
        if last.get(free, (0,))[0] != k: last[free] = (k, [np.asarray(v, np.float32) for v in choice(none, car, by, ow * np.float32(free))[1:]])
        sc, sb, cost = last[free][1]; p = np.exp(np.float32(-beta) * cost) * gw.astype(np.float32); p /= p.sum(1, keepdims=True); c, b = w @ (p * sc).sum(1), w @ (p * sb).sum(1)
        return dict(share=float(c), bus_share=float(b), km=float(w @ (p * km).sum(1)), car=float(w @ (p * sc * (d + 4)).sum(1) / max(c, 1e-9)), bus=float(w @ (p * sb * (by - A["bus"][2])).sum(1) / max(b, 1e-9)))
    return look, on, float(n), M.attract(year), opp

def calibrate(sv, rail_trips):
    """The car constant from the car's share of today's motorised trips, each purpose's distance decay from its length against the average trip, the rail constant from the trips of people who walk to rail."""
    import model as M, purposes as PU; from simulate import PENALTY; from scipy.optimize import brentq
    look, on, n, att, opp = city(2025); gw = [on(a) for a in att]; every = on(opp); N = range(len(gw))
    def alike(v): K[1] = v; return look(every, A["beta"], .75)["share"] - A["car_share"]
    K[1] = brentq(alike, -5., 5., xtol=1e-4); km = look(every, A["beta"], .75)["km"] * PU.lengths()                  # all trips alike give the average length: car trips of 32 minutes, as in the household survey
    def by_car(v): K[1] = v; return sum(PU.OPEN[p] * look(gw[p], BETA[p], PU.CAR[p])["share"] for p in N) - A["car_share"]
    for _ in range(3):
        K[1] = brentq(by_car, -9., 9., xtol=1e-3)
        for p in N: f = lambda v: look(gw[p], v, PU.CAR[p])["km"] - km[p]; lo, hi = .005, .25; BETA[p] = lo if f(lo) < 0 else hi if f(hi) > 0 else brentq(f, lo, hi, xtol=1e-4)
    K[1] = brentq(by_car, -9., 9., xtol=1e-4)
    def by_rail(v): K[0] = v; return M.demand(2025, sv.op, sv.T, sv.R, None, sv.N * PENALTY)["raw"].sum() / rail_trips - 1
    K[0] = brentq(by_rail, -5., 5., xtol=1e-4); s = M.demand(2025, sv.op, sv.T, sv.R, None, sv.N * PENALTY); L = [look(gw[p], BETA[p], PU.CAR[p]) for p in N]; cs = np.array([x["share"] for x in L]) * PU.OPEN; bs = np.array([x["bus_share"] for x in L]) * PU.OPEN
    return s, dict(car=float(cs @ [x["car"] for x in L] / cs.sum()), bus=float(bs @ [x["bus"] for x in L] / bs.sum()), km=float(PU.SHARE @ [x["km"] for x in L]), lengths=[x["km"] for x in L], shares=[float(v) for v in cs / PU.SHARE])
