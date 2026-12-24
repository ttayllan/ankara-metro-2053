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
         use=.75, hh=2.9,                  # chance that a household's car is free for a trip; people in a household
         growth={2025: 1., 2032: 1.05, 2038: 1.09, 2046: 1.12, 2053: 1.15})          # cars per person against 2025
# cars per 1,000 people, relative to each other: estimates from TÜİK's 2023 household status by district; scaled so that the city matches the province's 367
OWN = dict(Çankaya=500, Yenimahalle=430, Etimesgut=410, Gölbaşı=400, Keçiören=320, Pursaklar=300, Sincan=290, Mamak=280, Altındağ=230, Akyurt=330, Çubuk=330, Kahramankazan=340, Elmadağ=310)
CITY = 367.
K = [0., 0.]                               # constants of rail and car against the bus, set by calibrate()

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
    st = json.load(open(os.path.join(HERE, "data/network.json"), encoding="utf-8"))["stations"]; st.setdefault("pursaklar", dict(lat=40.039, lon=32.8998)); q = lambda s: np.array([[st[s]["lon"] * KX, st[s]["lat"] * KY]])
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
def owners(year, district, cxy, cres, xy, housing, growth=None):
    """Chance that a car is at hand for a trip, at every cell; new housing counts as 10% above its district."""
    c = cars_per_1000(district, cxy, cres); s = c[0] / OWN[district[0]] if district[0] != "Çankaya" else c.mean() / 400; new = np.array([OWN[d] * 1.1 * s for d, *_ in housing]); c = np.r_[c, new][:len(xy)] * (A["growth"][year] if growth is None else growth)
    return A["use"] * (1 - np.exp(-c / 1000 * A["hh"]))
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

def calibrate(sv, rail_trips):
    """Car constant from the car's share of the city's motorised trips today, rail constant from the trips of people who walk to rail."""
    import model as M; from simulate import PENALTY
    xy, res, jx, opp, dn = M.landuse(2025); gx, cell = grid(2025, xy, jx, opp); gw = np.bincount(cell, opp, len(gx)); own = owners(2025, M.CD, M.CXY, M.CR, xy, M.P["housing"]); i = np.floor(xy - xy.min(0)).astype(int); u, h = np.unique(i[:, 0] * 10000 + i[:, 1], return_inverse=True)
    hw = np.bincount(h, res, len(u)); keep = hw > 0; hx = (xy.min(0) + np.stack([u // 10000, u % 10000], 1) + .5)[keep]; ow = (np.bincount(h, res * own, len(u))[keep] / hw[keep])[:, None]; hw = hw[keep]; d, km = between("homes", hx, gx)
    def share():
        _, sc, sb, cost = choice(np.full_like(d, 1e4), d + A["start"] + park(0.) + 1., bus(km), ow); p = np.exp(-A["beta"] * cost) * gw; p /= p.sum(1, keepdims=True); w = hw / hw.sum()
        return w @ (p * sc).sum(1), dict(car=(w @ (p * sc * (d + 4)).sum(1)) / (w @ (p * sc).sum(1)), bus=(w @ (p * sb * (bus(km) - A["bus"][2])).sum(1)) / (w @ (p * sb).sum(1)), km=w @ (p * km).sum(1))
    from scipy.optimize import brentq
    def by_car(v): K[1] = v; return share()[0] - A["car_share"]
    K[1] = brentq(by_car, -5., 5., xtol=1e-5)
    def by_rail(v): K[0] = v; return M.demand(2025, sv.op, sv.T, sv.R, None, sv.N * PENALTY)["raw"].sum() / rail_trips - 1
    K[0] = brentq(by_rail, -5., 5., xtol=1e-5); s = M.demand(2025, sv.op, sv.T, sv.R, None, sv.N * PENALTY)
    return s, share()[1]
