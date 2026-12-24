"""Runs trips through the timetable, train by train, in C (sim.c)."""
import ctypes, os, subprocess
import numpy as np
import model as M, timetable as TB

SO = os.path.join(M.HERE, "sim.so"); SRC = os.path.join(M.HERE, "sim.c")
if not os.path.exists(SO) or os.path.getmtime(SO) < os.path.getmtime(SRC):
    subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-shared", "-fPIC", "-o", SO, SRC, "-lm"], check=True)
lib = ctypes.CDLL(SO); NS = M.NS
CHANGE, CAP_WAIT, WALK_LINK = 5.0, 7.5, 7.0
PENALTY = float(os.environ.get("PENALTY", 10.))        # riders weigh a change as this many extra minutes, on top of the walk and the wait; journey times do not include it
LA = np.array([M.IX[a] for a, b in M.NET["walk_links"]] + [M.IX[b] for a, b in M.NET["walk_links"]], np.int32); LB = np.array([M.IX[b] for a, b in M.NET["walk_links"]] + [M.IX[a] for a, b in M.NET["walk_links"]], np.int32); LT = np.full(len(LA), WALK_LINK, np.float32)

# when trips start: (share, middle of the wave, spread in minutes); PEAK scales the two rush-hour waves
PEAK = 1.0
WAVES = dict(weekday=(((.46, 465, 42, 1), (.12, 570, 60, 0), (.34, 810, 170, 0), (.08, 1110, 80, 0)), ((.05, 510, 60, 0), (.36, 900, 140, 0), (.46, 1070, 55, 1), (.13, 1230, 80, 0))),
             weekend=(((.55, 780, 150, 0), (.45, 960, 170, 0)), ((.45, 1000, 150, 0), (.55, 1140, 130, 0))))
def profile(day, t):
    out = []
    for w in WAVES[day]:
        rush = sum(a for a, _, _, r in w if r) * PEAK; rest = sum(a for a, _, _, r in w if not r)
        v = sum(a * (PEAK if r else (1 - rush) / rest) * np.exp(-.5 * ((t - m) / s) ** 2) / s for a, m, s, r in w); v = np.where(t > 1418, 0, v); out.append(v / v.sum())
    return out

def _p(a, t): return a.ctypes.data_as(ctypes.POINTER(t))
def _run(c, t0, skimw=None, flows=None):
    """flows: list of (start-time shares, trips by origin and destination)."""
    f, i, d = ctypes.c_float, ctypes.c_int, ctypes.c_double; a32 = lambda x: np.ascontiguousarray(x, np.float32); load = flows is not None; flows = flows or [(0 * t0, np.zeros((NS, NS)))]
    t0, skimw, pf = a32(t0), a32(0 * t0 if skimw is None else skimw), a32(np.array([x for x, _ in flows])); Q = np.ascontiguousarray(np.array([np.asarray(q) for _, q in flows]), float); T, R, W, N = (np.zeros((NS, NS)) for _ in range(4)); B, A, F = (np.zeros(max(c["npos"], 1), np.float32) for _ in range(3)); chg = np.zeros(NS); un = np.zeros(1); tot = np.zeros(6)
    lib.sim(i(len(c["dep"])), _p(c["dep"], f), _p(c["arr"], f), _p(c["fr"], i), _p(c["to"], i), _p(c["trip"], i), _p(c["pos"], i), i(c["ntrip"]), i(c["npos"]), i(NS), i(len(LA)), _p(LA, i), _p(LB, i), _p(LT, f), f(CHANGE), f(PENALTY), f(CAP_WAIT),
            i(len(t0)), _p(t0, f), _p(skimw, f), i(len(flows)), _p(pf, f), _p(Q, d), i(int(load)), _p(T, d), _p(R, d), _p(W, d), _p(N, d), _p(B, f), _p(A, f), _p(F, f), _p(chg, d), _p(un, d), _p(tot, d))
    r = dict(T=T, R=R, W=W, N=N, board=B, alight=A, first=F, change=chg, unserved=un[0], tot=tot)
    r["on"] = np.cumsum(r["board"].astype(float) - np.concatenate([[0.], r["alight"][:-1]])); return r      # people getting off after connection i leave the train before i + 1

SHARE = dict(weekday=1.19 * 5 / 7, weekend=1 - 1.19 * 5 / 7)              # of a week's trips
class Service:
    """One year's timetable: trains, connections and average travel times."""
    def __init__(s, phases, year, ph=None, slow=1., dt=6., days=("weekday", "weekend")):
        s.year, s.ph, s.phases = year, M.YEARS.index(year) if ph is None else ph, phases; s.op = M.opened(phases, s.ph)
        s.trains = {d: TB.trains(phases, year, s.ph, d, slow) for d in days}; s.con = {d: TB.connections(v, M.IX) for d, v in s.trains.items()}
        T, R, W, N = 0., 0., 0., 0.; t0 = np.arange(360, 1412, dt)
        for d in days:
            fo, fr = profile(d, t0 + dt / 2); w = (fo + fr) / 2 * SHARE[d]; q = _run(s.con[d], t0, w); T, R, W, N = T + q["T"], R + q["R"], W + q["W"], N + q["N"]
        ok = W > .5 * sum(SHARE[d] for d in days) * .5; s.T = np.where(ok, T / np.maximum(W, 1e-9), np.inf); s.R, s.N = (np.where(ok, v / np.maximum(W, 1e-9), 0) for v in (R, N))
    def signature(s):
        """What the year's trains are, whatever code made them."""
        import net
        return net.digest([M.SID[i] for i in np.where(s.op)[0]], M.XY[s.op].tobytes(), *(s.con[d][k].tobytes() for d in s.con for k in ("dep", "arr", "trip", "pos")), *([M.SID[i] for i in s.con[d]["fr"]] for d in s.con))
    def load(s, Q, day="weekday", dt=2.):
        """Put a day's trips on the trains. Q: trips from home to destination on an average day. Airport trips follow the flights and zone workers their shifts;
        those that start between midnight and 06:00 are left to night.py."""
        import night
        t0 = np.arange(360, 1420, dt); fo, fr = profile(day, t0 + dt / 2); Z = getattr(Q, "zone", None); Q = np.asarray(Q); fl = []; e = M.IX["esenboga"]
        if s.op[e] and s.year > 2025:
            X = np.zeros_like(Q); X[:, e] = Q[:, e]; Q = Q - X; (to, back), _ = night.airport(s.year, t0 + dt / 2); fl += [(to, X / 2), (back, X.T / 2)]
        if Z is not None: Q = Q - Z; (to, back), _ = night.shifts(t0 + dt / 2); fl += [(to, Z / 2), (back, Z.T / 2)]
        return _run(s.con[day], t0, flows=[(fo, Q / 2), (fr, Q.T / 2)] + fl)
