"""Runs trips through the timetable, train by train, in C (sim.c)."""
import ctypes, os, subprocess
import numpy as np
import model as M, timetable as TB
import purposes as PU

SO = os.path.join(M.HERE, "sim.so"); SRC = os.path.join(M.HERE, "sim.c")
if not os.path.exists(SO) or os.path.getmtime(SO) < os.path.getmtime(SRC):
    subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-shared", "-fPIC", "-o", SO, SRC, "-lm"], check=True)
lib = ctypes.CDLL(SO); NS = M.NS
CHANGE, CAP_WAIT, WALK_LINK = 5.0, 7.5, 7.0
WAIT = float(os.environ.get("WAIT", 4.))               # weight of a minute's wait against a minute on the train. Studies give 1.75-2.5 for the wait alone; the rest stands for what frequent trains bring besides, no timetable to plan around and no fear of missing one,
                                                       # and is set so that twice as many trains bring about 38% more riders in the long run, as in 32 metros of the world (elasticity 0.47)
PENALTY = float(os.environ.get("PENALTY", 10.))        # riders weigh a change as this many extra minutes, on top of the walk and the wait; journey times do not include it
def links(year):
    """Stations joined on foot in a year: from, to, and the minutes between trains (WALK_LINK where none are given), both ways round."""
    import net
    w = [(M.IX[a], M.IX[b], m[0] if m else WALK_LINK) for a, b, *m in (net.LATER if year > 2025 else net.NET["walk_links"])]; w += [(b, a, m) for a, b, m in w]
    return tuple(np.array([x[k] for x in w], t) for k, t in enumerate((np.int32, np.int32, np.float32)))
LINKS = links(2053)

# when trips start is in purposes.py; PEAK scales the rush-hour waves so that today's busiest hour comes out right
PEAK = 1.0
def profile(day, t):
    """Start times of all trips out and back, whatever their purpose."""
    w = PU.OPEN * (PU.WEEKDAY if day == "weekday" else 1 - PU.WEEKDAY); return [sum(v * PU.curve(x[i], t, PEAK) for v, x in zip(w, PU.WAVES[day])) / w.sum() for i in (0, 1)]

def _p(a, t): return a.ctypes.data_as(ctypes.POINTER(t))
def _run(c, t0, skimw=None, flows=None, change=None, walk=None, extra=None):
    """flows: list of (start-time shares, trips by origin and destination). change: minutes to change trains at every station. skimw: sets of weights of the start times, for average times.
    extra: minutes that crowding adds to each hop of each train in riders' eyes."""
    change = np.full(NS, CHANGE, np.float32) if change is None else np.ascontiguousarray(change, np.float32); LA, LB, LT = walk or LINKS
    f, i, d = ctypes.c_float, ctypes.c_int, ctypes.c_double; a32 = lambda x: np.ascontiguousarray(x, np.float32); load = flows is not None; flows = flows or [(0 * t0, np.zeros((NS, NS)))]
    skimw = np.zeros((1, len(t0))) if skimw is None else np.atleast_2d(skimw); nk = len(skimw); ex = a32(np.zeros(max(c["npos"], 1)) if extra is None else extra)
    t0, skimw, pf = a32(t0), a32(skimw), a32(np.array([x for x, _ in flows])); Q = np.ascontiguousarray(np.array([np.asarray(q) for _, q in flows]), float); T, R, W, N, X = (np.zeros((nk, NS, NS)) for _ in range(5)); B, A, F = (np.zeros(max(c["npos"], 1), np.float32) for _ in range(3)); chg = np.zeros(NS); un = np.zeros(1); tot = np.zeros(6)
    lib.sim(i(len(c["dep"])), _p(c["dep"], f), _p(c["arr"], f), _p(c["fr"], i), _p(c["to"], i), _p(c["trip"], i), _p(c["pos"], i), i(c["ntrip"]), i(c["npos"]), i(NS), i(len(LA)), _p(LA, i), _p(LB, i), _p(LT, f), _p(change, f), f(PENALTY), f(CAP_WAIT),
            i(len(t0)), _p(t0, f), i(nk), _p(skimw, f), _p(ex, f), i(len(flows)), _p(pf, f), _p(Q, d), i(int(load)), _p(T, d), _p(R, d), _p(W, d), _p(N, d), _p(X, d), _p(B, f), _p(A, f), _p(F, f), _p(chg, d), _p(un, d), _p(tot, d))
    r = dict(T=T, R=R, W=W, N=N, X=X, board=B, alight=A, first=F, change=chg, unserved=un[0], tot=tot)
    r["on"] = np.cumsum(r["board"].astype(float) - np.concatenate([[0.], r["alight"][:-1]])); return r      # people getting off after connection i leave the train before i + 1

SHARE = dict(weekday=1.19 * 5 / 7, weekend=1 - 1.19 * 5 / 7)              # of a week's trips
RUSH = (420, 570, 960, 1170)                                               # 07:00-09:30 and 16:00-19:30
rush = lambda t: ((t >= RUSH[0]) & (t < RUSH[1])) | ((t >= RUSH[2]) & (t < RUSH[3]))
SEATS, DENSE = .22, .11                                                    # share of a train's comfortable capacity that sits; how much longer a minute feels for every standing passenger per square metre (4 at the comfortable capacity)
def feel(x):
    """How much longer a minute feels on a train that is x full against its comfortable capacity."""
    return DENSE * 4 * np.clip((x - SEATS) / (1 - SEATS), 0, 1.5)
class Service:
    """One year's timetable: trains, connections and average travel times in the rush hours and at other times."""
    def __init__(s, phases, year, ph=None, slow=1., dt=6., days=("weekday", "weekend"), crowd=None):
        s.year, s.ph, s.phases, s.dt = year, M.YEARS.index(year) if ph is None else ph, phases, dt; s.op = M.opened(phases, s.ph)
        s.trains = {d: TB.trains(phases, year, s.ph, d, slow) for d in days}; s.con = {d: TB.connections(v, M.IX) for d, v in s.trains.items()}; s.extra = {}
        import net
        s.change = np.full(NS, CHANGE, np.float32); s.walk = links(year)
        if year > 2025:                                                                       # stations built or rebuilt for short changes
            for x, v in net.QUICK.items(): s.change[M.IX[x]] = v
        if crowd: s.crowd(crowd)
        else: s.skim()
    def skim(s):
        T, R, W, N, X = 0., 0., 0., 0., 0.; t0 = np.arange(360, 1412, s.dt); t = t0 + s.dt / 2
        for d in s.con:
            fo, fr = profile(d, t); w = (fo + fr) / 2 * SHARE[d]; k = rush(t) if d == "weekday" else 0 * t; q = _run(s.con[d], t0, np.array([w * k, w * (1 - k)]), change=s.change, walk=s.walk, extra=s.extra.get(d)); T, R, W, N, X = T + q["T"], R + q["R"], W + q["W"], N + q["N"], X + q["X"]
        full = W.sum(0).max(); ok = W.sum(0) > .25 * full; V = np.maximum(W, 1e-9); a = W.sum(0); V0 = np.maximum(a, 1e-9); s.T = np.where(ok, T.sum(0) / V0, np.inf); s.R, s.N, s.X = (np.where(ok, v.sum(0) / V0, 0) for v in (R, N, X))
        few = W < .25 * W.max((1, 2), keepdims=True); mean = lambda v: np.where(few, v.sum(0) / V0, v / V); wait = np.maximum(mean(T) - mean(R) - float(np.median(s.change)) * mean(N), 0); s.cost = np.where(ok, 2 * mean(T) - mean(R) + (WAIT - 2) * wait + PENALTY * mean(N) + mean(X), np.inf)       # weighted minutes: walks count double, waits WAIT times, changes PENALTY each, crowding on top
        for q in (0, 1): np.fill_diagonal(s.cost[q], np.inf)
    def crowd(s, load, price={}):
        """Times that take account of full trains. load: riders by day, line and section in every half hour of an average weekday or weekend day. price: minutes that waiting for a place in a gondola's cabins adds to a ride from end to end."""
        from measure import CAP
        for d, tr in s.trains.items():
            L = load.get(d)
            if not L: continue
            n = {}; w = 1.19 if d == "weekday" else SHARE["weekend"] * 3.5; e = np.zeros(s.con[d]["npos"], np.float32); row = s.con[d]["row"]
            for k, (p, t) in enumerate(tr):
                st = p["stops"]
                for q in range(len(st) - 1): h = int((t + p["dep"][q]) // 30); v = n.setdefault((p["show"], st[q], st[q + 1]), np.zeros(74)); v[h] += 1
            x = {}
            for key, v in n.items():
                l = L.get(key)
                if l is not None: l = np.r_[l, 0, 0]; sm = lambda a: a + .5 * (np.r_[0, a[:-1]] + np.r_[a[1:], 0]); x[key] = feel(w * sm(l) / np.maximum(sm(v), .25) / CAP[key[0]])
            for k, (p, t) in enumerate(tr):
                st, a = p["stops"], row[k]
                for q in range(len(st) - 1):
                    v = x.get((p["show"], st[q], st[q + 1]))
                    if p["show"] in M.GONDOLA_CAP: e[a + q] = price.get(p["show"], 0.) * (p["arr"][q + 1] - p["arr"][q]) / max(p["arr"][-1], 1e-6); continue
                    if v is not None: e[a + q] = v[int((t + p["dep"][q]) // 30)] * (p["arr"][q + 1] - p["dep"][q] + .4)
            s.extra[d] = e
        s.skim()
    def signature(s):
        """What the year's trains and walking links are, whatever code made them."""
        import net
        return net.digest([M.SID[i] for i in np.where(s.op)[0]], M.XY[s.op].tobytes(), *(s.con[d][k].tobytes() for d in s.con for k in ("dep", "arr", "trip", "pos")), sorted([M.SID[x], M.SID[y], float(m)] for x, y, m in zip(*s.walk) if s.op[x] and s.op[y]), *([M.SID[i] for i in s.con[d]["fr"]] for d in s.con))
    def load(s, Q, day="weekday", dt=2.):
        """Put a day's trips on the trains. Q: trips from home to destination on an average day. Airport trips follow the flights and zone workers their shifts;
        those that start between midnight and 06:00 are left to night.py."""
        import night
        t0 = np.arange(360, 1420, dt); tm = t0 + dt / 2; fo, fr = profile(day, tm); Z, QP, rs = getattr(Q, "zone", None), getattr(Q, "purpose", None), getattr(Q, "rush", None); Q = np.asarray(Q); fl = []; e = M.IX["esenboga"]
        if s.op[e] and s.year > 2025:
            X = np.zeros_like(Q); X[:, e] = Q[:, e]; Q = Q - X; (to, back), _ = night.airport(s.year, tm); fl += [(to, X / 2), (back, X.T / 2)]
        if Z is not None: Q = Q - Z; (to, back), _ = night.shifts(tm); fl += [(to, Z / 2), (back, Z.T / 2)]
        if QP is not None:                                                                    # each purpose at its own hours; more work and less leisure on a weekday
            for p in range(len(QP)):
                q = QP[p].copy()
                if s.op[e] and s.year > 2025: q[:, e] = 0
                Q = Q - q; k = (PU.WEEKDAY[p] if day == "weekday" else 1 - PU.WEEKDAY[p]) / SHARE[day]; a, b = (PU.curve(x, tm, PEAK) for x in PU.WAVES[day][p])
                if rs is not None and day == "weekday":                                         # rail takes more of the trips in the rush hours, when the roads are full
                    r = rush(tm); own = (a[r].sum() + b[r].sum()) / 2; new = min(.97, own * rs[p]); a, b = (v * np.where(r, new / own, (1 - new) / (1 - own)) for v in (a, b)); a, b = a / a.sum(), b / b.sum()
                if k > 0: fl += [(a, q * k / 2), (b, q.T * k / 2)]
            Q = np.where(np.abs(Q) < 1e-9, 0, Q)
        return _run(s.con[day], t0, flows=[(fo, Q / 2), (fr, Q.T / 2)] + fl, change=s.change, walk=s.walk, extra=s.extra.get(day))
