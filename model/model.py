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
    walk_km=1.0,                                  # "near a station" in the counts of residents
    climb=.008,                                   # km of walking that a metre of climb counts as
    feeder_km=5.0,
    airport_share=.25, airport_pax={2025: 14e6, 2032: 19e6, 2038: 25e6, 2046: 32e6, 2053: 37e6}, airport_extra=1.55,
    near_growth=.25, near_jobs=.25,               # share of each district's new residents, and of the city's new jobs, that settle near a station instead of where the trend puts them
    level_path={2032: .25, 2038: .47, 2046: .75, 2053: 1.0},      # how much of the bus reform and of the change to electric cars is done
    polatli=dict(zones=16200, zones_from_branch=.25, residents=dict(polatli=8000, sazpinari=500, temelli=1600)),      # trips a day in 2053, plan page
    beta=.09, term=1.17 * 1.19)                 # beta: how fast night and branch trips fall off with minutes on trains; term: a term-time weekday carries 17% x 19% more than the average day
GONDOLA_CAP = dict(TF1=3000, TF4=2400, TF2=1800, TF3=2400)            # passengers an hour each way
COUNTS_2025 = dict(A=104.1e3, M1=323e3, M2=49e3, B1=75.9e3)     # riders a day by service, plan page
PARKRIDE = {y: {r["station"]: float(r["spaces"]) for r in rd("parkride.csv") if int(r["year"]) <= y} for y in YEARS}      # spaces at park-and-ride stations

# ---- land use ----------------------------------------------------------------------------------
_c = rd("cells.csv"); CD = np.array([r["district"] for r in _c]); CXY = np.array([[float(r["lon"]) * KX, float(r["lat"]) * KY] for r in _c]); CR = np.array([float(r["residents_2025"]) for r in _c])
_w = rd("workplaces.csv"); WXY = np.array([[float(r["lon"]) * KX, float(r["lat"]) * KY] for r in _w]); WW = np.array([float(r["weight"]) for r in _w])
_z = rd("zones.csv"); BUILT = {2025: 0., 2032: .3, 2038: .55, 2046: .85, 2053: 1.}          # how much of the new business districts (kind "project") is in use
def districts(year): return np.array([float(q["people_2053"] or 0) for q in _z]) * BUILT[year]

CASE = os.environ.get("GROWTH", "growth.csv")                                                # growth_low.csv: the city grows only as far as the official forecast
CN = np.array([r["neighbourhood"] for r in _c])
def grow(f):
    """Uses one of the two growth files; each project in it is spread over seven points."""
    global _g, PROJECTS
    _g = rd(f); PROJECTS = [(r["district"], float(r["lon"]) * KX + a * float(r["radius_km"]), float(r["lat"]) * KY + b * float(r["radius_km"]), r) for r in _g if r["kind"] == "project" for a, b in [(0, 0)] + [(.65 * math.cos(q * math.pi / 3), .65 * math.sin(q * math.pi / 3)) for q in range(6)]]
grow(CASE)
def _factors(year):
    f = np.ones(len(CR)); y = str(year); k = {(r["district"], r["name"]): float(r[y]) / max(float(r["2025"]), 1) for r in _g if r["kind"] == "neighbourhood"}; o = {r["district"]: float(r[y]) / max(float(r["2025"]), 1) for r in _g if r["kind"] == "rest of district"}
    return np.array([k.get((d, n), o.get(d, 1.)) for d, n in zip(CD, CN)])
P["housing"] = [(d,) for d, *_ in PROJECTS]
_near = {}
def _places(year):
    """Residents and where they live, and the points trips go to: homes, mapped workplaces, zones; with the growth of the city, of the industrial zones and the jobs left for mapped workplaces."""
    if year in _near: return _near[year]
    f = (P["city"][year] - 5.91) / .66; res = CR * _factors(year); hx = [(x, y) for _, x, y, _ in PROJECTS]; hr = [float(r[str(year)]) / 7 for *_, r in PROJECTS]
    xy = np.vstack([CXY, np.array(hx)]); res = np.concatenate([res, hr]); g = res.sum() / CR.sum()
    poi = P["jobs_2025"] * (1 - P["jobs_local"]) - sum(float(z["people_2025"]) for z in _z if z["kind"] in ("industry", "staff", "centre"))
    _near[year] = xy, near(year, xy, res), np.vstack([xy, WXY, np.array([[float(z["lon"]) * KX, float(z["lat"]) * KY] for z in _z])]), g, 1 + P["industry_growth"] * f, poi; return _near[year]
DIST = np.concatenate([CD, [d for d, *_ in PROJECTS]])
def lines_at(year):
    """How many lines serve every station that opens by the year."""
    n = np.zeros(NS); import net
    for l in NET["lines"]:
        for s in {s for p in net.pieces(PHASES, YEARS.index(year), l) for s, _ in p}: n[IX[s]] += 1
    return n
def pull(xy, year):
    """How strongly new building is drawn to a place: 1 at a station, fading to nothing at 1 km, a little more where lines meet; half for stations that have just opened."""
    if year == 2025: return np.zeros(len(xy))
    n = lines_at(year); old = lines_at(YEARS[YEARS.index(year) - 1]) > 0; o = np.where(n > 0)[0]; d, j = cKDTree(XY[o]).query(xy); return np.clip(1 - d, 0, 1) * np.sqrt(n[o])[j] * np.where(old[o], 1., .5)[j]
def near(year, xy, res):
    """Moves part of each district's growth since 2025 to homes near stations. Districts keep their totals, and no place grows by more than half."""
    r0 = np.concatenate([CR, np.zeros(len(res) - len(CR))]); up = np.maximum(res - r0, 0); p = pull(xy, year); out = res.copy()
    if year == 2025 or not P["near_growth"]: return out
    for d in np.unique(DIST):
        k = DIST == d; move = P["near_growth"] * up[k]; w = p[k] * res[k]
        if w.sum() <= 0: continue
        add = np.minimum(move.sum() * w / w.sum(), .5 * res[k]); out[k] += add - move * add.sum() / max(move.sum(), 1e-9)
    return out
def attract(year):
    """What each point draws of the trips for work, school, university, health and other, each adding up to 1."""
    xy, res, jx, g, ind, poi = _places(year); v = np.array([float(q["people_2025"]) for q in _z]); z = lambda **k: np.array([k.get(q["kind"], 0.) for q in _z]) * v; w, none = WW / WW.sum() * poi * g, np.zeros(len(WW))
    work = np.r_[res * P["jobs_2025"] * P["jobs_local"] / CR.sum(), w, z(industry=P["industry_weight"] * ind, staff=g, centre=g)] * local(jx); work[-len(_z):] += districts(year)
    if year > 2025: new = (1 - 1 / g) * P["near_jobs"]; q = pull(jx, year) * work ** .5; work = work * (1 - new) + new * work.sum() * q / q.sum()
    A = [work, np.r_[res, none, 0 * v], np.r_[0 * res, none, z(students=1.)], np.r_[0 * res, none, z(health=1.)], np.r_[res * P["home_visits"], w, z(centre=g, hub=g)] * local(jx)]
    A[2] = A[2] * local(jx); A[4][-len(_z):] += districts(year); return np.array([a / a.sum() for a in A])
_local = {}
def local(p):
    """How many more jobs, students and visitors a place has than the maps show, from the boardings at today's stations (data/local.json, written by the calibration)."""
    f = os.path.join(DATA, "local.json")
    if P.get("maps_only") or not os.path.exists(f): return np.ones(len(p))
    v = json.load(open(f)); S_ = np.array([XY[IX[s]] for s in v]); m = np.log(np.array(list(v.values()))); out = np.ones(len(p))
    for i in range(0, len(p), 5000): w = np.exp(-(np.hypot(p[i:i + 5000, None, 0] - S_[None, :, 0], p[i:i + 5000, None, 1] - S_[None, :, 1]) / .6) ** 2); out[i:i + 5000] = np.exp((w * m[None]).sum(1) / np.maximum(w.sum(1), .35))
    return out
def landuse(year):
    """Homes and residents, the points trips go to, how much each draws of all trips, and the people around each (residents, jobs and students counted alike)."""
    xy, res, jx, g, ind, poi = _places(year); A = attract(year); opp = PU.SHARE @ A * res.sum()
    dn = np.concatenate([res * (1 + P["jobs_2025"] * P["jobs_local"] / CR.sum()), WW / WW.sum() * poi * g, np.array([float(q["people_2025"]) * g * (.5 if q["kind"] == "health" else 1.) for q in _z]) + districts(year)])
    return xy, res, jx, opp, dn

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

# ---- trips that zones.py does not make -----------------------------------------------------------
def opened(phases, ph):
    """Stations open in phase ph. The Polatlı branch is left out: its trips are added from the plan page's own estimate."""
    op = np.zeros(NS, bool)
    for l, a, b, p in phases:
        if p > ph or l == "B1P": continue
        ids = [s for s, _ in NET["lines"][l]["stops"]]; i, j = (0, len(ids) - 1) if not a else sorted((ids.index(a), ids.index(b))); op[[IX[s] for s in ids[i:j + 1]]] = True
    return op

BRANCH = [s for s, _ in NET["lines"]["B1P"]["stops"]]
class Trips(np.ndarray):
    """A trip table that remembers its trips by purpose, how much more of them fall in the rush hours than of all trips, and which of them are commutes to the industrial zones on the Polatlı branch."""
    zone = None; purpose = None; rush = None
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
