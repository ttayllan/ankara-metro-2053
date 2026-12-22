"""Ankara Metro 2053: station-to-station ridership model.

Rebuilt in December 2026 from the method described on the plan page, after the original code was lost.
Run `python3 run.py`. See README.md for the method, sources and limits.
"""
import csv, json, math, os
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "data")
KX, KY = 111.32 * math.cos(math.radians(39.93)), 111.0
rd = lambda f: list(csv.DictReader(open(os.path.join(DATA, f), encoding="utf-8")))
NET = json.load(open(os.path.join(DATA, "network.json"), encoding="utf-8"))
SID = list(NET["stations"]); IX = {s: i for i, s in enumerate(SID)}; NS = len(SID)
XY = np.array([[NET["stations"][s]["lon"] * KX, NET["stations"][s]["lat"] * KY] for s in SID])
PHASES = [(r["line"], r["from"], r["to"], int(r["phase"])) for r in rd("phases.csv")]
YEARS = [2025, 2032, 2038, 2046, 2053]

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
    opp=(.30, 1.0, 1.2),                                        # weight of a resident, a job and a student as a destination
    walk_km=1.0, walk_cost=2.4,                   # walking 1 km weighs as much as 27 minutes on trains (time doubled)
    appeal=dict(T1=.6, T5=.6, F1=.6, G1=.35, G2=.35),   # people walk less far to a street tram, funicular or gondola than to a metro or light rail station
    walk_decay=(1.3, .7),                         # trip rate of a resident d km from the station: 1.3 - 0.7 d
    feeder_km=5.0, feeder_share=.8, feeder_rate=(.11, .18),
    parkride_trips=27000, airport_share=.25, airport_pax={2025: 14e6, 2032: 19e6, 2038: 25e6, 2046: 32e6, 2053: 37e6}, airport_extra=1.55,
    reach_power=.5, density_power=.25, clip=(.7, 1.4), change_min=5.0, walk_min=12.0,
    total_2053=3.252e6, level_path={2032: .25, 2038: .47, 2046: .75, 2053: 1.0},                # 2053 total is the plan's assumption (182 trips a resident a year with the Polatlı branch); rates move there from today's
    day_headway=1.3, headway_2025=dict(A=4, M1=5, M2=6, B1=15), beta=.09, spread=.10, draws=16, peak=.12 * 1.17 * 1.19)         # busiest hour, one way: 12% of a direction's riders on a term-time weekday (+17%, +19%)
GONDOLA_CAP = dict(G1=3000, G2=2400)            # passengers an hour each way
COUNTS_2025 = dict(A=104.1e3, M1=323e3, M2=49e3, B1=75.9e3)     # riders a day by service, plan page
PARKRIDE = "koru millikut macunkoy torekent sosb yasm golbasim forum esenbogamerkez kayas natoyolu cubukmerkez beynam kahramankazan elmadag ilkbahar yassit1 dodurga1 karakaya7 alacaatli1 kislali1 akyurt4".split()

# ---- land use ----------------------------------------------------------------------------------
_c = rd("cells.csv"); CD = np.array([r["district"] for r in _c]); CXY = np.array([[float(r["lon"]) * KX, float(r["lat"]) * KY] for r in _c]); CR = np.array([float(r["residents_2025"]) for r in _c])
_w = rd("workplaces.csv"); WXY = np.array([[float(r["lon"]) * KX, float(r["lat"]) * KY] for r in _w]); WW = np.array([float(r["weight"]) for r in _w])
_z = rd("zones.csv")

def landuse(year):
    f = (P["city"][year] - 5.91) / .66
    res, hx, hr = CR.copy(), [], []
    for d in sorted(set(CD)):
        m = CD == d; now = CR[m].sum(); target = now * (1 + P["growth"].get(d, 0) * f); new = 0
        for dd, s, n, early in P["housing"]:
            if dd == d:
                k = n * ((1 if year > 2025 else 0) if early else f); new += k; hx.append(XY[IX[s]]); hr.append(k)
        res[m] *= max(target - new, .5 * now) / now
    xy = np.vstack([CXY, np.array(hx)]); res = np.concatenate([res, hr]); g = res.sum() / CR.sum()
    zone = sum(float(z["people_2025"]) for z in _z if z["kind"] != "students"); poi = P["jobs_2025"] * (1 - P["jobs_local"]) - zone
    jx = np.vstack([xy, WXY, np.array([[float(z["lon"]) * KX, float(z["lat"]) * KY] for z in _z])])
    a, b, c = P["opp"]
    z = [float(q["people_2025"]) * (c * g if q["kind"] == "students" else b * (P["industry_weight"] * (1 + P["industry_growth"] * f) if q["kind"] == "industry" else g)) for q in _z]
    opp = np.concatenate([res * (a + b * P["jobs_2025"] * P["jobs_local"] / CR.sum()), WW / WW.sum() * poi * g * b, z])
    # people for density: residents, jobs and students counted equally, as on the plan page
    dn = np.concatenate([res * (1 + P["jobs_2025"] * P["jobs_local"] / CR.sum()), WW / WW.sum() * poi * g, [float(q["people_2025"]) * g for q in _z]])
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

def pairs(pts, S, rad):
    """All point-station pairs within rad km: point index, station index, distance."""
    t = cKDTree(S); q = t.query_ball_point(pts, rad); n = np.array([len(x) for x in q]); a = np.repeat(np.arange(len(pts)), n)
    b = np.fromiter((y for x in q for y in x), int, n.sum()); return a, b, np.hypot(*(pts[a] - S[b]).T)

def catchments(op, year, access=None, power=.5):
    """Residents, trip-weighted residents, feeder residents, destinations and density at every open station.
    People within 1 km choose between stations by walking time and by how much each station reaches (access)."""
    xy, res, jx, opp, dn = landuse(year); o = np.where(op)[0]; S = XY[o]; acc = APPEAL[o] * (np.ones(len(o)) if access is None else np.maximum(access[o], 1e-9))
    def split(pts):
        a, b, d = pairs(pts, S, P["walk_km"]); u = acc[b] * np.exp(-P["walk_cost"] * d); t = np.bincount(a, u, len(pts)); return a, b, d, u / t[a], t > 0
    W, E, F, O, dens = (np.zeros(NS) for _ in range(5))
    a, b, d, sh, near = split(xy); np.add.at(W, o[b], res[a] * sh); 
    # trips follow the best station near each person, whichever one they use: a second, slower line never lowers them
    rate = (P["walk_decay"][0] - P["walk_decay"][1] * d) * (np.ones(len(d)) if access is None else (np.maximum(access[o], 1e-9)[b]) ** power); top = np.zeros(len(xy)); np.maximum.at(top, a, rate)
    np.add.at(E, o[b], res[a] * sh * top[a] / (1. if access is None else np.maximum(access[o], 1e-9)[b] ** power))
    dq, j = cKDTree(S).query(xy); m = ~near & (dq <= P["feeder_km"]); np.add.at(F, o[j[m]], res[m])
    a, b, d, sh, _ = split(jx); np.add.at(O, o[b], opp[a] * sh * (P["walk_decay"][0] - P["walk_decay"][1] * d)); np.add.at(dens, o[b], dn[a])
    return W, F, O, dens, E

def nearest(op, year):
    """Residents within 1 km, all counted at their nearest station."""
    xy, res = landuse(year)[:2]; o = np.where(op)[0]; d, j = cKDTree(XY[o]).query(xy); W = np.zeros(NS); m = d <= P["walk_km"]; np.add.at(W, o[j[m]], res[m]); return W

# ---- network -----------------------------------------------------------------------------------
def edges(phases, ph):
    out = []
    for l, a, b, p in phases:
        if p > ph: continue
        st = NET["lines"][l]["stops"]; ids = [s for s, _ in st]
        i, j = (0, len(st) - 1) if not a else sorted((ids.index(a), ids.index(b)))
        out += [(l, st[k][0], st[k + 1][0], abs(st[k + 1][1] - st[k][1])) for k in range(i, j)]
    return out

class Net:
    def __init__(s, ed, head, rng=None, wait=True):
        s.plat = {}; r, c, v, km = [], [], [], []
        def pf(l, q): return s.plat.setdefault((l, q), 2 * NS + len(s.plat))
        def add(a, b, t, k=0.): r.append(a); c.append(b); v.append(max(t, 1e-3)); km.append(k)
        j = {l: (1 + rng.uniform(-1, 1) * P["spread"] if rng is not None else 1) for l in sorted({e[0] for e in ed})}
        for l, a, b, k in ed:
            t = k / NET["lines"][l]["kmh"] * 60 * j[l]; add(pf(l, a), pf(l, b), t, k); add(pf(l, b), pf(l, a), t, k)
        for (l, q), n in list(s.plat.items()):
            w = min(head[l] / 2, 7.5) if wait else 0
            add(IX[q], n, 2 * w * rng.random() if rng is not None else w); add(n, NS + IX[q], .01)
        if ("B1K", "sosb") in s.plat and ("B1", "sosb") in s.plat:            # through trains
            a, b = s.plat["B1K", "sosb"], s.plat["B1", "sosb"]; add(a, b, .01); add(b, a, .01)
        for q in range(NS): add(NS + q, q, P["change_min"])
        for a, b in NET["walk_links"]: add(NS + IX[a], IX[b], 7); add(NS + IX[b], IX[a], 7)
        s.M = 2 * NS + len(s.plat); s.G = csr_matrix((v, (r, c)), shape=(s.M, s.M)); s.km = dict(((a, b), k) for a, b, k in zip(r, c, km) if k)
        s.D, s.pred = dijkstra(s.G, indices=np.arange(NS), return_predecessors=True); s.T = s.D[:, NS:2 * NS]
    def assign(s, Q):
        """Load trips onto shortest paths. Returns boardings, first boardings, link loads, change volumes."""
        inv = {n: k for k, n in s.plat.items()}; B, F1, L = {}, {}, {}; C = np.zeros(NS); pk = 0.
        for i in range(NS):
            if Q[i].sum() <= 0: continue
            fl = np.zeros(s.M); fl[NS:2 * NS] = Q[i]; pr = s.pred[i]
            for n in np.argsort(-np.where(np.isfinite(s.D[i]), s.D[i], -1)):
                f = fl[n]
                if f <= 0 or n == i: continue
                p = pr[n]
                if p < 0: continue
                fl[p] += f
                if n >= 2 * NS:
                    l = inv[n][0]
                    if p < NS:
                        B[l] = B.get(l, 0) + f
                        if p == i: F1[l] = F1.get(l, 0) + f
                    elif p >= 2 * NS and (p, n) in s.km:
                        L[l, inv[p][1], inv[n][1]] = L.get((l, inv[p][1], inv[n][1]), 0) + f; pk += f * s.km[p, n]
                elif n < NS and p >= NS and p < 2 * NS: C[n] += f
        return B, F1, L, C, pk

def run(year, phases=PHASES, ph=None, base=None, power=None, slow=1.):
    """Reach, catchments and unscaled trips for one year. slow = 2 doubles the time between trains."""
    ph = YEARS.index(year) if ph is None else ph; ed = edges(phases, ph); pw = power or P["reach_power"]
    head = P["headway_2025"] if year == 2025 else {l: v["peak_headway_min"] * P["day_headway"] * slow for l, v in NET["lines"].items()}
    op = np.zeros(NS, bool)
    for l, a, b, _ in ed: op[IX[a]] = op[IX[b]] = True
    n0 = Net(ed, head); nw = Net(ed, head, wait=False)
    f = np.where(np.isfinite(n0.T), np.exp(-P["beta"] * np.where(np.isfinite(n0.T), n0.T, 0)), 0); np.fill_diagonal(f, 0)
    A = None
    for _ in range(3): W, F, O, dens, E = catchments(op, year, A, pw); A = f @ O
    pr = f * O[None, :] / np.maximum(A[:, None], 1e-9)
    dkm = np.hypot(XY[:, None, 0] - XY[None, :, 0], XY[:, None, 1] - XY[None, :, 1]) * 1.32
    park = 2 + 10 * np.clip(dens / 150000, 0, 1); car = 3 + dkm / np.clip(20 + dkm, 20, 45) * 60 + park[None, :]
    T0 = np.where(np.isfinite(n0.T), n0.T, 0); rail = T0 + P["walk_min"]
    ratio = (pr * car / rail).sum(1); nowait = (pr * (np.where(np.isfinite(nw.T), nw.T, 0) + P["walk_min"])).sum(1) / np.maximum((pr * rail).sum(1), 1e-9)
    b = base or dict(A=(W * A).sum() / W.sum(), dens=(W * dens).sum() / W.sum(), ratio=(W * ratio).sum() / W.sum(), nowait=(W * nowait).sum() / W.sum())
    lo, hi = P["clip"]; q = lambda x: np.clip(x, lo, hi)
    raw = E * np.where(op, (A / b["A"]) ** pw * q((np.maximum(dens, 1) / b["dens"]) ** P["density_power"]) * q(ratio / b["ratio"]) * nowait / b["nowait"], 0)
    return dict(year=year, ed=ed, op=op, W=W, F=F, O=O, dens=dens, A=A, pr=pr, raw=raw, base=b, head=head, f=f, net=n0, ratio=ratio)

def finish(s, k, extras=True, seed=1, feeder=None, parkride=None, airport=None):
    """Trips, matrix and loads for a run with rate factor k per station."""
    P0 = s["raw"] * k; y = s["year"]; parts = dict(walk=P0.sum())
    if extras and y > 2025:
        fd = s["F"] * P["feeder_share"] * (feeder if feeder is not None else P["feeder_rate"][0] + (P["feeder_rate"][1] - P["feeder_rate"][0]) * P["level_path"][y]); pr_ = np.zeros(NS); o = [IX[x] for x in PARKRIDE if s["op"][IX[x]]]; pr_[o] = (P["parkride_trips"] if parkride is None else parkride) / len(PARKRIDE)
        P0 = P0 + fd + pr_; parts.update(feeder=fd.sum(), parkride=pr_.sum())
    Q = P0[:, None] * s["pr"]
    e = IX["esenboga"]
    if s["op"][e] and y > 2025:
        t = P["airport_pax"][y] / 365 * (airport or P["airport_share"]) * P["airport_extra"]; w = P0 * np.exp(-.01 * np.where(np.isfinite(s["net"].T[e]), s["net"].T[e], 0)) * s["op"]; w[e] = 0
        Q[:, e] += t * w / w.sum(); parts["airport"] = t
    Q = (Q + Q.T) / 2; rng = np.random.default_rng(seed); B, F1, L, C, pk = {}, {}, {}, np.zeros(NS), 0.
    for _ in range(P["draws"]):
        b, f1, l, c, p = Net(s["ed"], s["head"], rng).assign(Q)
        for D, d in ((B, b), (F1, f1), (L, l)):
            for q, v in d.items(): D[q] = D.get(q, 0) + v / P["draws"]
        C += c / P["draws"]; pk += p / P["draws"]
    if "B1K" in B: B["B1"] = B.get("B1", 0) + B.pop("B1K")
    return dict(J=Q.sum(), Q=Q, entries=Q.sum(1), B=B, first=F1, load=L, change=C, km=pk / Q.sum(), parts=parts, reach=s["W"].sum(), feeder_people=s["F"])

def calibrate():
    """2025: one rate factor per service so first boardings match the counts. 2053: one level for every station."""
    s = run(2025); grp = {}
    for l in ("B1", "M2", "A", "M1"):
        for a, b, _ in [(a, b, k) for q, a, b, k in s["ed"] if q == l]: grp.setdefault(IX[a], set()).add(l); grp.setdefault(IX[b], set()).add(l)
    kl = dict(A=1., M1=1., M2=1., B1=1.); k = np.zeros(NS)
    for it in range(40):
        for i, g in grp.items(): k[i] = np.exp(np.mean([math.log(kl[x]) for x in g]))
        if it == 0: k *= sum(COUNTS_2025.values()) / (s["raw"] * k).sum(); kl = {x: v * k.max() for x, v in kl.items()}
        r = finish(s, k); d = {l: COUNTS_2025[l] / r["first"].get(l, 1) for l in kl}
        kl = {l: kl[l] * d[l] ** .8 for l in kl}
        if max(abs(v - 1) for v in d.values()) < .003: break
    near = nearest(s["op"], 2025); m1 = [i for i, g in grp.items() if "M1" in g]
    rate = COUNTS_2025["M1"] / near[m1].sum(); avg = sum(COUNTS_2025.values()) / near.sum()      # riders per resident whose nearest station is on M1; all stations
    return s, r, k, kl, rate, avg

class Model:
    def __init__(m, phases=PHASES):
        m.phases = phases; m.s25, m.r25, m.k25, m.kl, m.m1rate, m.avg25 = calibrate(); m.base = m.s25["base"]
        s = run(2053, phases=PHASES, base=m.base); x = finish(s, np.zeros(NS))["J"]      # feeder, park-and-ride and airport trips
        m.K = (P["total_2053"] - x) / s["raw"].sum(); m.level = m.K * s["raw"].sum() / s["W"].sum() / m.m1rate
    def year(m, y, phases=None, ph=None, seed=1, power=None, level=1., slow=1., **kw):
        """level scales the 2053 rate; kw goes to finish (feeder, parkride, airport)."""
        if y == 2025: return m.r25
        g = P["level_path"][y]; kn = np.where(m.k25 > 0, m.k25, m.new()); set_appeal(); full = {}
        for _ in range(9):                                                  # riders a full gondola cannot take go elsewhere
            s = run(y, phases=phases or m.phases, ph=ph, base=m.base, power=power, slow=slow); r = finish(s, (kn + g * (m.K * level - kn)) * room(full), seed=seed, **kw); over = False
            for l, c in GONDOLA_CAP.items():
                q = max([v for (a, _, _), v in r["load"].items() if a == l], default=0) * P["peak"] / c
                if q > 1.01: full[l] = full.get(l, 1.) / q ** 1.1; over = True
            if not over: break
            set_appeal(full)
        set_appeal(); return r
    def new(m): return (m.s25["raw"] * m.k25).sum() / m.s25["raw"].sum()
