"""Runs the model for the whole network. Every step is saved and only repeated when something it depends on has changed.

python3 run.py              everything: intervals, years, scenarios, sections, low growth, results/
python3 run.py keep         the same with the intervals in data/timetable.json left as they are
For one upgrade use upgrade.py, which takes well under a minute."""
import json, os, pickle, subprocess, sys, time
import numpy as np
import net, model as M, timetable as TB, simulate as S, plan, choose, night
from model import IX, SID
from stages import stage, key, CORE, LAND, STORE as TMP
from measure import day, nights, supply, CAP, CARS, TERM

OUT = os.path.join(M.HERE, "results"); os.makedirs(OUT, exist_ok=True)
DAY = CORE + ("night.py", "measure.py", "timetable.py"); FLIGHTS = LAND + ("esenboga_flights.json", "night_offsets.json"); SEEN = ("raw", "cover", "mix", "own", "rail", "car", "bus", "faster", "bycar", "why")
dump = lambda n, o: pickle.dump(o, open(os.path.join(TMP, n), "wb")); take = lambda n: pickle.load(open(os.path.join(TMP, n), "rb"))

def intervals(m):
    """Each line's interval in every period and year. A year depends on what is open in it and on the years before."""
    b = None
    for y in M.YEARS[1:]:
        k = key(m.key, net.open_in(y, tt=False), b, code=CORE + ("choose.py", "timetable.py"), data=LAND)
        def make(): choose.settle(m, y, b); return TB.TT[str(y)]
        TB.TT[str(y)] = b = stage(f"intervals-{y}", k, make)
    json.dump(TB.TT, open(os.path.join(M.DATA, "timetable.json"), "w"), indent=0)

def year(m, y):
    """One year: trips, a day's trains and riders, the nights and the costs."""
    k = key(m.key, net.open_in(y), code=DAY, data=FLIGHTS)
    def make():
        full = {}
        if y == 2025: sv, s, Q, parts = m.c["sv"], m.c["s"], m.c["Q"], {}
        else: sv = S.Service(M.PHASES, y); full = m.fit_gondolas(y, sv); s, Q, parts = m.trips(y, sv)
        n = night.Night(sv) if y > 2025 else None; r = day(sv, Q); sup = supply(sv, y, n); r = nights(r, n, Q) if n else dict(r, J0=r["J"])
        return dict(R=r, SUP=sup, D=dict(W=s["W"].sum(), F=s["F"], parts=parts, use=(np.asarray(Q.purpose).sum(1) + np.asarray(Q.purpose).sum(2)) / 2, **{k: s[k] for k in SEEN}), full=full, T=sv.T, RIDE=sv.R, N=sv.N)
    o = stage(f"year-{y}", k, make); m.full[y] = o["full"]; return o, k

class Lazy:
    """A year's service, built only if a step needs it."""
    def __init__(s, y, **kw): s.a = y, kw; s.v = None
    def __call__(s):
        if s.v is None: s.v = S.Service(M.PHASES, s.a[0], **s.a[1])
        return s.v

def scenarios(m, k53):
    sv = Lazy(2053); nt = []; X = {}
    def night_(): nt or nt.append(night.Night(sv())); return nt[0]
    tests = dict(level_low=dict(level="average"), level_high=dict(level="M1"), time_low=dict(theta=.025), time_high=dict(theta=.05), cars_low=dict(cars=1.3), cars_high=dict(cars=1.), feeder_low=dict(feeder=.1, parallel=0., airport=.2, branch=18.8 / 26.3), feeder_high=dict(feeder=.25, parallel=20., airport=.3, branch=35.7 / 26.3), all_high=choose.high(2053), frequency=dict(feeder="today", parallel=0., parkride=0))
    for k, v in tests.items():
        def make(): _, Q, _ = m.trips(2053, sv(), **v); return nights(day(sv(), Q, 1. if k == "all_high" else 2.), night_(), Q)
        X[k] = stage(f"case-{k}", key(k53, v), make)
    def base():
        sl = S.Service(M.PHASES, 2053, slow=2.); full = m.fit_gondolas(2053, sl, feeder="today", parallel=0., parkride=0); _, Q, _ = m.trips(2053, sl, full=full, feeder="today", parallel=0., parkride=0); return day(sl, Q, 2.)
    X["base"] = stage("case-base", key(k53, "slow"), base); return X

def saved():
    """The calibrated model with the gondolas' limits of the last full run."""
    m = plan.Plan(); m.full = dict(take("main.pkl")["model"]["full"]); return m
def move(ch):
    """Phases with some sections moved or left out; ("T6", "") means the whole line."""
    f = lambda l, a, p: ch[l, a] if (l, a) in ch else ch.get((l, ""), p)
    return [(l, a, b, f(l, a, p)) for l, a, b, p in M.PHASES if f(l, a, p) is not None]
TESTS = {"Without M2 north in phase 2": (2038, {("M2", "sehitler"): 3}), "Without T3 and T4 in phase 2": (2038, {("T3", ""): 3, ("T4", ""): 3}), "Without T1 in phase 2": (2038, {("T1", ""): 3}), "T5 in phase 2": (2038, {("T5", ""): 2}), "M7 Batikent-Belediye in phase 2": (2038, {("M7", "batikent"): 2}), "M8 south left in phase 4": (2046, {("M8", "sogutozu"): 4, ("M2", "ilkbahar"): 3, ("F1", "yildizF"): 3}), "M6 without M2 north, 2053": (2053, {("M2", "sehitler"): None})}
def jobs():
    j = []
    for k in json.load(open(os.path.join(M.DATA, "section_costs.json"))):
        l, a = k.split("|"); ch = {(l, a): None}
        if k in ("M5|turgutozal", "M5|umitkoy", "M7|batikent", "M7|belediye"): ch["R", ""] = None
        if k == "M7|belediye": ch["M7", "natoyolu"] = None
        if k == "M5|turgutozal": ch["M5", "seyhsamil"] = None
        if k == "M9|iveosb": ch["M9", "dogantepe9"] = None
        if k == "M6|forum": ch["M6", "karakaya7"] = None
        j.append((k, 2053, ch))
    j.append(("B1P|", 2053, {("B1P", ""): None})); return j + [(n, y, c) for n, (y, c) in TESTS.items()]
def section(m, k, y, ch):
    """Trips a day in year y with a section left out, or moved to another phase."""
    ph = move(ch); return stage(f"section-{k.replace('|', '-')}", key(m.key, net.open_in(y, ph), m.full.get(y), code=CORE + ("timetable.py",), data=LAND), lambda: float(m.trips(y, S.Service(ph, y))[1].sum()))
def sections(a, b):
    m = saved(); J = jobs()
    for k, y, ch in J[a::b]: section(m, k, y, ch)

def extra(m, k53):
    """Two tests of the timetable itself: M1 and M2 every 2.5 minutes, and all Elmadağ trains going through."""
    def m12():
        TT = json.loads(json.dumps(TB.TT))
        for l in ("M1", "M2"): TB.TT["2053"][l]["peak"] = 2.5
        sv = S.Service(M.PHASES, 2053); r = float(m.trips(2053, sv)[1].sum()), supply(sv, 2053, night.Night(sv)); TB.TT.clear(); TB.TT.update(TT); return r
    def elmadag(): TB.ALL_TO_ELMADAG = True; sv = S.Service(M.PHASES, 2053); r = float(m.trips(2053, sv)[1].sum()), supply(sv, 2053, night.Night(sv)); TB.ALL_TO_ELMADAG = False; return r
    return {f.__name__: stage(f"extra-{f.__name__}", key(k53, f.__name__), f) for f in (m12, elmadag)}

def branch(m):
    """The Polatlı branch on its own, and the high case of earlier years on Ankaray and M1."""
    o = {}; sv = S.Service(M.PHASES, 2053); s, Q, _ = m.trips(2053, sv); r = sv.load(Q); sec, n = plan.sections(sv, r); f = lambda a, b: sec.get(("B1", a, b), np.zeros(72)); hr = lambda v: (v[:-1] + v[1:]).max() * TERM
    st = [x for x, _ in M.NET["lines"]["B1P"]["stops"]]; o["sections"] = {f"{a}-{b}": (f(a, b).sum() + f(b, a).sum(), max(hr(f(a, b)), hr(f(b, a)))) for a, b in zip(st, st[1:])}
    q, z = M.polatli(s, 1.); q = q.view(M.Trips); q.zone = z; r = sv.load(q); o["lines"] = plan.by_line(sv, r); o["changes"] = {SID[i]: float(r["change"][i]) for i in np.argsort(-r["change"])[:8]}; o["trips"] = q.sum()
    _, Qh, _ = m.trips(2053, sv, **choose.high(2053)); sec, _ = plan.sections(sv, sv.load(Qh, dt=4.)); o["high"] = max(hr(sec["B1", st[0], st[1]]), hr(sec["B1", st[1], st[0]]))
    o["early"] = {}
    for y in (2032, 2038, 2046):
        sv = S.Service(M.PHASES, y); _, Qh, _ = m.trips(y, sv, **choose.high(y)); sec, n = plan.sections(sv, sv.load(Qh, dt=4.))
        for l in ("A", "M1", "M2", "T4", "T6", "M3"):
            v = [hr(x) / ((n[k][:-1] + n[k][1:])[(x[:-1] + x[1:]).argmax()] * CAP[l]) for k, x in sec.items() if k[0] == l]
            if v: o["early"][f"{l}|{y}"] = float(max(v))
    return o

def main(keep=False):
    t = time.time(); m = plan.Plan()
    if not keep: intervals(m)
    Y = {y: year(m, y) for y in M.YEARS}; o = {y: v[0] for y, v in Y.items()}; k53 = Y[2053][1]; X = scenarios(m, k53); today = o[2025]["D"]
    dump("main.pkl", dict(R={y: v["R"] for y, v in o.items()}, X=X, SUP={y: v["SUP"] for y, v in o.items()}, D={y: v["D"] for y, v in o.items()}, model=dict(k25=m.k25, perf=m.perf, city=m.c["city"], today={k: today[k] for k in SEEN}, full=m.full, m1rate=m.c["m1rate"], avg=m.c["avg"], peak=S.PEAK, share=m.c["share"], T25=o[2025]["T"], T=o[2053]["T"], RIDE=o[2053]["RIDE"], N=o[2053]["N"])))
    n = os.cpu_count() or 1; ps = [subprocess.Popen([sys.executable, os.path.abspath(__file__), "sections", str(i), str(n)], env=dict(os.environ, OMP_NUM_THREADS="1")) for i in range(n)]
    if any(q.wait() for q in ps): raise SystemExit("a section test failed")
    dump("tests.pkl", {k: (y, section(m, k, y, ch)) for k, y, ch in jobs()}); dump("extra.pkl", extra(m, k53)); dump("branch.pkl", stage("branch", key(*(v[1] for v in Y.values())), lambda: branch(m)))
    for f in ("report.py", "low.py"): subprocess.run([sys.executable, os.path.join(M.HERE, f)], check=True, stdout=open(os.path.join(TMP, f + ".log"), "w"))
    print(f"done in {(time.time() - t) / 60:.1f} minutes", flush=True)

if __name__ == "__main__":
    if sys.argv[1:2] == ["sections"]: sections(int(sys.argv[2]), int(sys.argv[3]))
    else: main(keep="keep" in sys.argv)
