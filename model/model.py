"""Ankara Metro 2053: station-to-station ridership model.

Every resident near a station makes a fixed number of motorised trips a day; the model decides where they go and whether they take rail, the car or a bus.
Road, bus and car ownership data are in compete.py. See README.md for the method, sources and limits.
"""
import csv, json, math, os
import numpy as np
import purposes as PU
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.environ.get("MODEL_DATA", os.path.join(HERE, "data"))
KX, KY = 111.32 * math.cos(math.radians(39.93)), 111.0
rd = lambda f: list(csv.DictReader(open(os.path.join(DATA, f), encoding="utf-8")))
from net import NET, PHASES, YEARS
SID = list(NET["stations"]); IX = {s: i for i, s in enumerate(SID)}; NS = len(SID)
XY = np.array([[NET["stations"][s]["lon"] * KX, NET["stations"][s]["lat"] * KY] for s in SID])

# ---- assumptions -------------------------------------------------------------------------------
P = dict(
    city={2025: 5.91, 2032: 6.13, 2038: 6.32, 2046: 6.50, 2053: 6.57},                  # million, plan page
    growth=dict(Akyurt=.73, Gölbaşı=.53, Kahramankazan=.32, Pursaklar=.27, Sincan=.22, Altındağ=.17, Çubuk=.17,
                Etimesgut=.16, Yenimahalle=.12, Mamak=.10),                             # to 2053, others level
    # new housing: district, station, residents, ready by 2032?
    housing=[("Çankaya", "alacaatli1", 30000, 1), ("Çankaya", "dodurga1", 14000, 1), ("Çankaya", "yassit1", 3000, 1), ("Çankaya", "alacaatli2", 3000, 1),
             ("Etimesgut", "yapoyak", 25000, 1), ("Etimesgut", "turkuaz", 16000, 0),
             ("Gölbaşı", "ogulbey", 17000, 0), ("Gölbaşı", "karaoglan", 14500, 0), ("Gölbaşı", "beynam", 11500, 0), ("Gölbaşı", "karsiyakag", 8000, 0), ("Gölbaşı", "universiteler", 7000, 0),
             ("Çubuk", "cubukmerkez", 4000, 0), ("Çubuk", "cubuksanayi", 4000, 0), ("Çubuk", "sunlu", 2000, 0), ("Çubuk", "esenbogamerkez", 2000, 0)],
    industry_growth=.35, industry_weight=.5, jobs_2025=2.1e6, jobs_local=.35,       # share of jobs spread like residents; the rest follows mapped workplaces
    home_visits=.30,                                            # weight of a resident against a job as a destination of trips for other purposes
    walk_km=1.0, walk_cost=2.4,                   # walking 1 km weighs as much as 27 minutes on trains (time doubled)
    climb=.008,                                          # km of walking that a metre of climb counts as
    appeal=dict(T2=.6, T6=.6, T10=.6, F1=.6, TF1=.35, TF2=.35, TF3=.35, TF4=.35),   # people walk less far to a street tram, funicular or gondola than to a metro or light rail station
    walk_decay=(1.3, .7),                         # trip rate of a resident d km from the station: 1.3 - 0.7 d
    feeder_km=5.0, feeder_share=.8, feeder_rate=(None, .18),      # trips a day by feeder bus of a resident 1-5 km away: today's rate (from fed_today) rising to .18 in 2053
    fed_today=.20,                                                # share of today's rail riders who arrive by bus or car
    parkride_trips=27000, airport_share=.25, airport_pax={2025: 14e6, 2032: 19e6, 2038: 25e6, 2046: 32e6, 2053: 37e6}, airport_extra=1.55,
    level_path={2032: .25, 2038: .47, 2046: .75, 2053: 1.0},      # stations move in a straight line over time from their own performance today to that of today's metro and Ankaray together
    polatli=dict(zones=16200, zones_from_branch=.25, residents=dict(polatli=8000, sazpinari=500, temelli=1600)),      # trips a day in 2053, plan page
    beta=.09, term=1.17 * 1.19)                 # beta: how fast night and branch trips fall off with minutes on trains; term: a term-time weekday carries 17% x 19% more than the average day
GONDOLA_CAP = dict(TF1=3000, TF2=2400, TF3=1800, TF4=2400)            # passengers an hour each way
COUNTS_2025 = dict(A=104.1e3, M1=323e3, M2=49e3, B1=75.9e3)     # riders a day by service, plan page
PARKRIDE = "koru millikut macunkoy torekent sosb yasm golbasim forum esenbogamerkez kayas natoyolu cubukmerkez beynam kahramankazan elmadag ilkbahar yassit1 dodurga1 karakaya7 alacaatli1 kislali1 akyurt4".split()

# ---- land use ----------------------------------------------------------------------------------
_c = rd("cells.csv"); CD = np.array([r["district"] for r in _c]); CXY = np.array([[float(r["lon"]) * KX, float(r["lat"]) * KY] for r in _c]); CR = np.array([float(r["residents_2025"]) for r in _c])
_w = rd("workplaces.csv"); WXY = np.array([[float(r["lon"]) * KX, float(r["lat"]) * KY] for r in _w]); WW = np.array([float(r["weight"]) for r in _w])
_z = rd("zones.csv")

CASE = os.environ.get("GROWTH", "growth.csv")                                                # growth_low.csv: the city grows only as far as the official forecast
_g = rd(CASE); CN = np.array([r["neighbourhood"] for r in _c])
def _factors(year):
    f = np.ones(len(CR)); y = str(year); k = {(r["district"], r["name"]): float(r[y]) / max(float(r["2025"]), 1) for r in _g if r["kind"] == "neighbourhood"}; o = {r["district"]: float(r[y]) / max(float(r["2025"]), 1) for r in _g if r["kind"] == "rest of district"}
    return np.array([k.get((d, n), o.get(d, 1.)) for d, n in zip(CD, CN)])
# each project is spread over seven points
PROJECTS = [(r["district"], float(r["lon"]) * KX + a * float(r["radius_km"]), float(r["lat"]) * KY + b * float(r["radius_km"]), r) for r in _g if r["kind"] == "project" for a, b in [(0, 0)] + [(.65 * math.cos(q * math.pi / 3), .65 * math.sin(q * math.pi / 3)) for q in range(6)]]
P["housing"] = [(d,) for d, *_ in PROJECTS]
def _places(year):
    """Residents and where they live, and the points trips go to: homes, mapped workplaces, zones; with the growth of the city, of the industrial zones and the jobs left for mapped workplaces."""
    f = (P["city"][year] - 5.91) / .66; res = CR * _factors(year); hx = [(x, y) for _, x, y, _ in PROJECTS]; hr = [float(r[str(year)]) / 7 for *_, r in PROJECTS]
    xy = np.vstack([CXY, np.array(hx)]); res = np.concatenate([res, hr]); g = res.sum() / CR.sum()
    poi = P["jobs_2025"] * (1 - P["jobs_local"]) - sum(float(z["people_2025"]) for z in _z if z["kind"] in ("industry", "staff", "centre"))
    return xy, res, np.vstack([xy, WXY, np.array([[float(z["lon"]) * KX, float(z["lat"]) * KY] for z in _z])]), g, 1 + P["industry_growth"] * f, poi
def attract(year):
    """What each point draws of the trips for work, school, university, health and other, each adding up to 1."""
    xy, res, jx, g, ind, poi = _places(year); v = np.array([float(q["people_2025"]) for q in _z]); z = lambda **k: np.array([k.get(q["kind"], 0.) for q in _z]) * v; w, none = WW / WW.sum() * poi * g, np.zeros(len(WW))
    A = [np.r_[res * P["jobs_2025"] * P["jobs_local"] / CR.sum(), w, z(industry=P["industry_weight"] * ind, staff=g, centre=g)], np.r_[res, none, 0 * v], np.r_[0 * res, none, z(students=1.)], np.r_[0 * res, none, z(health=1.)], np.r_[res * P["home_visits"], w, z(centre=g, hub=g)]]
    return np.array([a / a.sum() for a in A])
def landuse(year):
    """Homes and residents, the points trips go to, how much each draws of all trips, and the people around each (residents, jobs and students counted alike)."""
    xy, res, jx, g, ind, poi = _places(year); A = attract(year); opp = PU.SHARE @ A * res.sum()
    dn = np.concatenate([res * (1 + P["jobs_2025"] * P["jobs_local"] / CR.sum()), WW / WW.sum() * poi * g, [float(q["people_2025"]) * g * (.5 if q["kind"] == "health" else 1.) for q in _z]])
    return xy, res, jx, opp, dn

APPEAL = np.zeros(NS)
def set_appeal(full={}):
    """A station is as attractive as its best line; full lowers a line that has run out of room."""
    global APPEAL; APPEAL = np.zeros(NS)
    for l, v in NET["lines"].items():
        for s, _ in v["stops"]: APPEAL[IX[s]] = max(APPEAL[IX[s]], P["appeal"].get(l, 1.) * full.get(l, 1.))
set_appeal()

def room(full):
    """Stops served only by a full line lose the riders it cannot take."""
    f = np.zeros(NS)
    for l, v in NET["lines"].items():
        for s, _ in v["stops"]: f[IX[s]] = max(f[IX[s]], full.get(l, 1.))
    return f

_hz = np.load(os.path.join(DATA, "heights.npz"))
def height(p):
    """Metres above sea level at each point, from a grid with a step of 0.001 degrees."""
    H = _hz["height"]; i = ((p[:, 1] / KY - _hz["lat0"]) / .001).round().astype(int); j = ((p[:, 0] / KX - _hz["lon0"]) / .001).round().astype(int); return H[np.clip(i, 0, H.shape[0] - 1), np.clip(j, 0, H.shape[1] - 1)].astype(float)

def pairs(pts, S, rad):
    """All point-station pairs within rad km: point index, station index, and the walk in km, where every 10 m that the point lies above the station counts as another 80 m (a minute)."""
    t = cKDTree(S); q = t.query_ball_point(pts, rad); n = np.array([len(x) for x in q]); a = np.repeat(np.arange(len(pts)), n)
    b = np.fromiter((y for x in q for y in x), int, n.sum()); return a, b, np.hypot(*(pts[a] - S[b]).T) + P["climb"] * np.maximum(0, height(pts)[a] - height(S)[b])

def nearest(op, year):
    """Residents within 1 km, all counted at their nearest station."""
    xy, res = landuse(year)[:2]; o = np.where(op)[0]; d, j = cKDTree(XY[o]).query(xy); W = np.zeros(NS); m = d <= P["walk_km"]; np.add.at(W, o[j[m]], res[m]); return W

# ---- demand on a timetable ---------------------------------------------------------------------
def opened(phases, ph):
    """Stations open in phase ph. The Polatlı branch is left out: its trips are added from the plan page's own estimate."""
    op = np.zeros(NS, bool)
    for l, a, b, p in phases:
        if p > ph or l == "B1P": continue
        ids = [s for s, _ in NET["lines"][l]["stops"]]; i, j = (0, len(ids) - 1) if not a else sorted((ids.index(a), ids.index(b))); op[[IX[s] for s in ids[i:j + 1]]] = True
    return op

def demand(year, op, T, RIDE, cars=None, changing=0., parallel=None):
    """Trips by station pair before the performance factor. T: average minutes station to station with the wait, RIDE: without it, from the timetable. cars: growth in car ownership since 2025. changing: extra minutes riders count for their changes. parallel: minutes the bus reform adds where buses duplicate rail."""
    import compete as C
    xy, res, jx, opp, dn = landuse(year); o = np.where(op)[0]; S = XY[o]; n = len(o); gx, cell = C.grid(year, xy, jx, opp); theta, wait = C.A["theta"], C.A["wait"]
    T = np.where(op[:, None] & op[None, :], T, np.inf); np.fill_diagonal(T, 0); To = T[np.ix_(o, o)]; ok = np.isfinite(To); t0 = np.where(ok, To, 0)
    rail = np.where(ok, t0 + (wait - 1) * np.maximum(t0 - np.where(ok, RIDE[np.ix_(o, o)], 0), 0) + (changing * np.ones((NS, NS)))[np.ix_(o, o)] + C.A["walk"], np.inf); np.fill_diagonal(rail, np.inf)       # waiting counts double
    drive, km = C.between("stations", XY, XY); door = rail - (changing * np.ones((NS, NS)))[np.ix_(o, o)] if np.ndim(changing) else rail; drive, km = drive[np.ix_(o, o)], km[np.ix_(o, o)]; own = C.owners(year, CD, CXY, CR, xy, P["housing"], cars)
    a, b, q = pairs(xy, S, P["walk_km"]); w = res[a] * np.exp(-P["walk_cost"] * q); ow = (np.bincount(b, w * own[a], n) / np.maximum(np.bincount(b, w, n), 1e-9))[:, None]
    aj, bj, qj = pairs(jx, S, P["walk_km"]); dens = np.bincount(bj, dn[aj], n); car = drive + C.A["start"] + C.park(dens)[None]; bus = C.bus(km); now = C.reform(door, bus, (C.A["parallel"] if parallel is None else parallel) * P["level_path"].get(year, 0.))        # bus: today's buses, now: after the reform
    pc = [C.choice(rail, car, now, ow * k) for k in PU.CAR]; f = [np.exp(-v * c[3]) for v, c in zip(C.BETA, pc)]; use = np.minimum(1., P["walk_decay"][0] - P["walk_decay"][1] * qj); app = APPEAL[o]; r = np.ones(n); att = attract(year)
    du, ku = C.between(("city", year), XY, gx); du, ku = du[o], ku[o]; far = [np.exp(-v * C.choice(np.full_like(du, 1e4), du + C.A["start"] + C.park(0.) + .5, C.bus(ku), ow * k)[3]) for v, k in zip(C.BETA, PU.CAR)]
    for _ in range(3):                                           # destinations within 1 km of a station are shared between stations like homes are; the rest of the city is out of rail's reach
        u = app[bj] * r[bj] * np.exp(-P["walk_cost"] * qj); part = u / np.bincount(aj, u, len(jx))[aj] * use; O, y, x = [], [], []
        for p in range(len(att)):
            sh = part * att[p][aj]; Op = np.bincount(bj, sh, n); left = att[p].copy(); np.subtract.at(left, aj, sh); den = f[p] @ Op + far[p] @ np.bincount(cell, np.maximum(left, 0), len(gx))
            O.append(Op); y.append(f[p] * Op[None] / den[:, None]); x.append(PU.OPEN[p] * y[p] * pc[p][0])                          # y: of a resident's trips for the purpose, those to each station; x: of all trips, those by rail
        X = sum(x); r = X.sum(1)
    acc = app * r; u = acc[b] * np.exp(-P["walk_cost"] * q); t = np.bincount(a, u, len(xy)); sh = u / t[a]; full = lambda v: np.bincount(o, v, NS); W = full(np.bincount(b, res[a] * sh, n))
    rate = (P["walk_decay"][0] - P["walk_decay"][1] * q) * r[b]; top = np.zeros(len(xy)); np.maximum.at(top, a, rate); raw = full(np.bincount(b, res[a] * sh * top[a], n)) * C.A["trips"]      # a second, slower line never lowers a person's trips
    dq, j = cKDTree(S).query(xy); m = (t == 0) & (dq <= P["feeder_km"]); F = full(np.bincount(j[m], res[m], n)); pr = np.zeros((len(x), NS, NS)); pr[np.ix_(range(len(x)), o, o)] = np.array(x) / np.maximum(r, 1e-300)[None, :, None]
    R_ = np.maximum(r, 1e-300); at = lambda v: full((X * np.where(np.isfinite(v), v, 0)).sum(1) / R_); Y = sum(s * v for s, v in zip(PU.SHARE, y)).sum(1); mix = [full(sum(PU.OPEN[p] * (y[p] * pc[p][i]).sum(1) + (PU.SHARE[p] * PU.SERVIS[p] * y[p].sum(1) if i == 2 else 0) for p in range(len(x))) / Y) for i in range(3)]
    return dict(year=year, op=op, W=W, F=F, O=full(sum(s * v for s, v in zip(PU.SHARE, O))), dens=full(dens), A=full(r), pr=pr, raw=raw, T=T, cover=full(Y), mix=mix, own=full(ow[:, 0]), rail=at(door), car=at(np.broadcast_to(car, X.shape)), bus=at(bus), faster=at((door < car) * 1.),
                bycar=full(sum((v * C.bycar(rail, car, bus, ow * k)).sum(1) for v, k in zip(x, PU.CAR)) / R_), why=[full(v.sum(1) / R_) for v in x])

BRANCH = [s for s, _ in NET["lines"]["B1P"]["stops"]]
class Trips(np.ndarray):
    """A trip table that remembers its trips by purpose, and which of them are commutes to the industrial zones on the Polatlı branch."""
    zone = None; purpose = None
    def sum(s, *a, **k): return np.asarray(s).sum(*a, **k)

def polatli(s, k):
    """The Polatlı branch's round trips from home, thousand a day of the plan page's estimate turned into station pairs."""
    Q = np.zeros((NS, NS)); T = s["branch_T"]; z = P["polatli"]; near = np.exp(-P["beta"] * np.where(np.isfinite(T), T, 999))
    zones = {"turkobasi": .5, "malikoy": .5}
    homes = s["raw"] * s["op"]                                                                 # zone workers from the city side
    for a, v in zones.items():
        w = homes * near[:, IX[a]]; Q[:, IX[a]] += z["zones"] * v * (1 - z["zones_from_branch"]) * w / w.sum()
        for h, u in (("polatli", .8), ("temelli", .2)): Q[IX[h], IX[a]] += z["zones"] * v * z["zones_from_branch"] * u
    Z = Q.copy()
    for h, v in z["residents"].items(): w = s["O"] * near[IX[h]] ** .5 * s["op"]; Q[IX[h]] += v * w / w.sum()
    return Q * k, Z * k

def trips(s, k, feeder=None, parkride=None, airport=None, branch=None):
    """Trips from home (rows) to their destination (columns); half travel out, half back."""
    y = s["year"]; P0 = (s["raw"] + (s["F"] * P["feeder_share"] * P["feeder_rate"][0] if y == 2025 else 0)) * k; parts = dict(walk=P0.sum())
    if y > 2025:
        lo, hi = P["feeder_rate"]; fd = s["F"] * P["feeder_share"] * (lo if feeder == "today" else lo + ((feeder or hi) - lo) * P["level_path"][y]); pr_ = np.zeros(NS); o = [IX[x] for x in PARKRIDE if s["op"][IX[x]]]; pr_[o] = (P["parkride_trips"] if parkride is None else parkride) / len(PARKRIDE)
        P0 = P0 + fd + pr_; parts.update(feeder=fd.sum(), parkride=pr_.sum())
    QP = P0[None, :, None] * s["pr"]; Q = QP.sum(0); e = IX["esenboga"]
    if s["op"][e] and y > 2025:
        t = P["airport_pax"][y] / 365 * (airport or P["airport_share"]) * P["airport_extra"]; w = P0 * np.exp(-.01 * np.where(np.isfinite(s["T"][e]), s["T"][e], 0)) * s["op"]; w[e] = 0
        Q[:, e] += t * w / w.sum(); parts["airport"] = t
    Z = None
    if branch: q, Z = polatli(s, branch); Q += q; parts["polatli"] = q.sum()
    Q = Q.view(Trips); Q.zone = Z; Q.purpose = QP; return Q, parts
