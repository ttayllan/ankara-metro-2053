"""Detailed timetables: run times station by station, every train of the day, fleet and train-km.

Times are minutes after midnight. Trains leave on a clock-face pattern counted at the middle of each line, so that the peak
timetable is in force in the middle of the line, not only at its ends."""
import csv, itertools, json, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.environ.get("MODEL_DATA", os.path.join(HERE, "data"))
from net import NET, PHASES, TT, OFF, PASSING, pieces
ACC, MARGIN = 1.0, 1.08
P = lambda h, m=0: h * 60 + m
OPEN, CLOSE = P(6), P(24)
WEEKDAY = [(P(4), P(7), "evening"), (P(7), P(9, 30), "peak"), (P(9, 30), P(16), "day"), (P(16), P(19, 30), "peak"), (P(19, 30), P(22), "day"), (P(22), P(27), "evening")]
WEEKEND = [(P(4), P(8), "evening"), (P(8), P(22), "weekend"), (P(22), P(27), "evening")]
PERIODS = ("peak", "day", "evening", "weekend")
LAYOVER = dict(B1=5, A=2, F1=2, T1=3, T2=3, T3=2, T4=2, T6=3, M10=2, T8=3, T9=3, T10=3, T5=2, T7=3, T11=3, T12=3, T13=3)       # shortest turn at each end in minutes, 4 for other lines, none for cabins

FIFTH = True                                                    # a fifth Başkentray train in each 12-minute cycle at peak
ALL_TO_ELMADAG = False                                          # test: every train goes through, as if the line had two tracks

def seg(l, km, v):
    f = NET["lines"][l].get("fixed_average_kmh")
    if f: return km / f * 60
    v /= 3.6; d = km * 1000; t = d / v + v / ACC if d >= v * v / ACC else 2 * math.sqrt(d / ACC)
    return t * MARGIN / 60

KUYUBASI = dict(map(tuple, NET["lines"]["M3"]["stops"]))["kuyubasi"] + .01
def pattern(l, stops):
    """Arrival and departure minutes after the start at each stop of a run over the given (station, km) list."""
    L = NET["lines"][l]; a = d = 0.; arr, dep = [0.], [0.]; ids = [s for s, _ in stops]
    for k in range(1, len(stops)):
        v = L["top_kmh"]
        if l in ("M3", "AX"):                                  # 100 km/h inside Kuyubaşı, 120 beyond
            v = 100 if max(stops[k][1], stops[k - 1][1]) <= KUYUBASI else 120
        a = d + seg(l, abs(stops[k][1] - stops[k - 1][1]), v); d = a + (L["stop_s"] + L.get("turn_s", {}).get(stops[k][0], 0)) / 60; arr.append(a); dep.append(d)      # turn_s: M3 reverses at the airport on its way to the university
    return dict(line=l, stops=ids, km=[abs(k - stops[0][1]) for _, k in stops], arr=arr, dep=dep, run=arr[-1])

def turn_shift(run, h, lay):
    """Offset of the return direction at the middle of the line so that trains turn at both ends with the fewest trains."""
    n = math.ceil((2 * run + 2 * lay) / h - 1e-6); return (run + (n * h - 2 * run) / 2) % h

def grid(periods, H, shift=0.):
    """Clock-face times: in each period, multiples of the interval plus a shift (one number, or one for each period)."""
    out = []; sh = shift if isinstance(shift, dict) else {p: shift for p in H}
    for a, b, p in periods:
        h = H[p]
        if h: out += [t for t in np.arange(math.ceil((a - sh[p]) / h) * h + sh[p], b - 1e-6, h) if a - 1e-6 <= t]
    r = []
    for t in sorted(out):                                      # keep at least 60% of the shorter interval, and 1.5 minutes, when the pattern changes
        if r and t - r[-1] < min(max(.6 * min(H[p] for p in H if H[p]), 1.5), min(H[p] for p in H if H[p]) - 1e-6): continue
        r.append(t)
    return r

def intervals(l, year, slow=1.):
    if year == 2025:
        if l == "B1": return dict(peak=11, day=15, evening=20, weekend=20)                  # every 10 minutes 07:00-09:00 and 12 minutes 15:30-18:30; 15 in the day, 20 at weekends, 30 after 21:30
        h = dict(A=4, M1=5, M2=6)[l]; return dict(peak=h, day=h, evening=h, weekend=h)
    e = TT[str(year)].get(l) or TT["2053"][l]
    return {p: e[p] * slow for p in PERIODS}

def trains(phases, year, ph, day="weekday", slow=1., night=False):
    """Every run of the day: list of (pattern, start minute, line shown to riders)."""
    per = WEEKDAY if day == "weekday" else WEEKEND; T = []; cut = {}
    def add(p, t):
        """Trains run from 06:00 along the whole line: one that would have left its first stop earlier starts at a later stop."""
        if t > CLOSE + 1e-6: return
        if t < OPEN - 1e-6:
            k = next((k for k, d in enumerate(p["dep"]) if t + d >= OPEN - 1e-6), 99)
            if k > len(p["stops"]) - 4: return
            if (id(p), k) not in cut:
                d = p["dep"][k]; q = dict(p); q.update(stops=p["stops"][k:], km=[x - p["km"][k] for x in p["km"][k:]], arr=[0.] + [x - d for x in p["arr"][k + 1:]], dep=[x - d for x in p["dep"][k:]], run=p["run"] - d, cut=d, base=p); cut[id(p), k] = q
            q = cut[id(p), k]; p, t = q, t + q["cut"]
        T.append((p, t))
    def both(l, st, H, show=None):
        run = pattern(l, st)["run"]; o = OFF.get(str(year), {}).get(l, {}); at = lambda q, k: o[q][k] if q in o else 0.
        shift = ({q: at(q, 0) for q in H}, {q: turn_shift(run, h, LAYOVER.get(l, 4)) + at(q, 1) for q, h in H.items()}) if l[:2] != "TF" else (0., 0.)
        for k, s in enumerate((st, st[::-1])):
            p = pattern(l, s); p["dir"] = k; p["show"] = show or l; m = p["run"] / 2
            for t in grid(per, H, shift[k]):
                add(p, t - m)
    pc = {l: pieces(phases, ph, l) for l in NET["lines"]}; st = {l: v[0] if v else [] for l, v in pc.items()}
    ring = bool(st["R"]) and len(st["R"]) == len(NET["lines"]["R"]["stops"])
    for l in NET["lines"]:
        if not st[l] or l in ("B1", "B1K", "B1P", "R", "AX"): continue
        if l in ("M5", "M7") and ring: continue
        if l == "M3" and st["AX"]: continue
        for x in pc[l]: both(l, x, intervals(l, year, slow))
    if st["AX"]:                                               # M3 and the express share tracks: M3 waits where it is overtaken
        H3, HX = intervals("M3", year, slow), intervals("AX", year, slow); off = {q: overtaking(H3[q], HX[q]) for q in H3}
        whole = st["M3"] and any(x == "kuyubasi" for x, _ in st["M3"]); base = {}
        for d in (0, 1):
            x = pattern("AX", st["AX"][::1 - 2 * d]); x["dir"] = d; x["show"] = "AX"; rx = x["arr"][x["stops"].index("kuyubasi")]; ex = []
            for a, b, q in per: ex += [t + (off[q][d][1] if off[q][d] else 0) - rx for t in np.arange(math.ceil(a / HX[q]) * HX[q], b - 1e-6, HX[q])]
            for t in ex: add(x, t)
            if not whole: continue
            m = pattern("M3", st["M3"][::1 - 2 * d]); m["dir"] = d; m["show"] = "M3"; rm = m["arr"][m["stops"].index("kuyubasi")]
            pa, pd = express_times(m, x, d)
            for t in grid(per, H3):
                t -= rm
                if OPEN - m["run"] <= t <= CLOSE + 1e-6: add(held(m, t, ex, pa, pd, base) or m, t)
        if not whole:
            for y in pc["M3"]: both("M3", y, H3)
    if ring:                                                   # M5, M7 and the Ring interleave at Batıkent and Mamak
        H = intervals("R", year, slow); rs = st["R"]; ids = [s for s, _ in rs]; n = len(ids); pairs = {}
        def ring(h):
            """Ring trains both ways round for trains every h minutes. They wait a little at Mamak and Batıkent, so that a loop lasts a whole number of intervals and trains stay evenly spaced: 90 minutes, or 88 for a train every 4."""
            loop = next((v for v in (90, 88) if abs(v / h - round(v / h)) < 1e-6), 90)
            if loop not in pairs:
                pairs[loop] = pattern("R", rs), pattern("R", rs[::-1])
                for d, p in enumerate(pairs[loop]):
                    p["dir"] = d; p["show"] = "R"; p["loop"] = loop; p["ring"] = d; wait = (loop - p["run"]) / 2; i = p["stops"].index("mamak"); p["dep"][i] = p["arr"][i] + wait
                    for k in range(i + 1, n): p["arr"][k] += wait - .5; p["dep"][k] += wait - .5
                    p["run"] = p["arr"][-1]
            return pairs[loop]
        line = np.unique([t for (a, b, q) in per for t in np.arange(math.ceil(a / H[q]) * H[q], b - 1e-6, H[q])])
        for d in (0, 1):
            for (a, b, q) in per:
                for t in np.arange(math.ceil((a) / H[q]) * H[q], b - 1e-6, H[q]) + H[q] / 2:
                    if np.abs(line - t).min() >= 1.4: add(ring(H[q])[d], t)                       # no ring train right beside an M5 or M7 train when the pattern changes
        for l in ("M5", "M7"):
            HL = intervals(l, year, slow)
            for d, s in enumerate((st[l], st[l][::-1])):
                p = pattern(l, s); q = [x for x, _ in s]; i, j = q.index("batikent"), q.index("mamak"); first = min(i, j); p["dir"] = d; p["show"] = l; seen = set()
                for (a, b, k) in per:
                    cw, cc = ring(HL[k]); r = cw if (l == "M7") == (q[first] == "batikent") else cc                     # the ring train that runs the same way
                    base = 0. if q[first] == "batikent" else r["dep"][r["stops"].index("mamak")]
                    for t in np.arange(math.ceil((a) / HL[k]) * HL[k], b - 1e-6, HL[k]):
                        if round(t, 4) not in seen: seen.add(round(t, 4)); add(p, round(t, 4) + base - p["dep"][first])
    if st["B1"]:
        full = st["B1"]; ids = [s for s, _ in full]; a, z = ids.index("sincan"), ids.index("kayas"); H = intervals("B1", year, slow)
        core = full[a:z + 1]; sv = []
        if year == 2025: sv = [(core, dict.fromkeys(PERIODS, 0.))]
        else:
            west = full[:z + 1]; east = full[a:]
            kk = st["B1K"]; ka = full[ids.index("sosb"):z + 1]
            s1 = west if a > 0 else core; s2 = east if len(full) - 1 > z else core
            if kk:
                km0 = dict(full)["sosb"]; s3 = [(s, km0 - k) for s, k in kk[::-1]] + ka[1:]
            else: s3 = core
            # until Elmadağ and Polatlı open: three services a third of a cycle apart, one of them from Yenikent.
            # Then a train a quarter of the 12-minute cycle: Yenikent-Kayaş, Kahramankazan-Kayaş, Yenikent-Elmadağ, and Polatlı-Kayaş and Temelli-Kayaş in turn.
            # At peak a fifth train, Sincan-Kayaş, makes that a train every 2.4 minutes on the busiest section.
            four = len(full) - 1 > z or bool(st["B1P"])
            at = lambda a, b: {k: b if k == "peak" and FIFTH else a for k in PERIODS}
            sv = [(s1, at(0., 0.)), (s3, at(1 / 4, 1 / 5)), (full, at(2 / 4, 3 / 5))] + ([(core, dict(peak=2 / 5))] if FIFTH else []) if four else [(s3, at(0., 0.)), (s1, at(1 / 3, 1 / 3)), (s2, at(2 / 3, 2 / 3))]
        far = len(full) - 1 > z and year > 2025                                              # Elmadağ, single track: every second train goes through, the others turn at Kayaş
        east, meet = [], {}
        for s, o_ in sv:
            through = far and s[-1][0] == full[-1][0]; name = f"{s[0][0]}-{s[-1][0]}"
            for d in (0, 1):
                slots = []; y = s[::1 - 2 * d]; short = [q for q in s if q[0] in dict(west)][::1 - 2 * d] if through else y
                for b0, b1, k in per:
                    if k not in o_: continue
                    P1 = {}; o = o_[k]
                    for q, u in (("full", y), ("short", short)):
                        p = pattern("B1", u); p["dir"] = d; p["show"] = "B1"; p["service"] = name if q == "full" else f"{s[0][0]}-kayas"; P1[q] = p
                    for n, t in enumerate(np.arange(math.ceil(b0 / H[k]) * H[k] + o * H[k] + d, b1 + o * H[k] + d - 1e-6, H[k])):
                        p = P1["full" if not through or ALL_TO_ELMADAG or round((t - o * H[k] - d) / H[k]) % 2 == 0 else "short"]; i = p["stops"].index("sincan"); u = t - (p["arr"][i] if d else p["dep"][i] if i else 0)
                        if through and not ALL_TO_ELMADAG:
                            if d == 0 and p is P1["full"]: east.append(u + p["dep"][p["stops"].index("kayas")])
                            if d == 1: slots.append((t, H[k], P1)); continue
                        add(p, u)
                if through and d == 1 and not ALL_TO_ELMADAG:                               # choose which slots come from Elmadağ: as many as possible, then the least waiting
                    best = [((0, 0), None, None)]; run = []
                    for n, (t, h, P1) in enumerate(slots):
                        q = wait_for(P1["full"], t - P1["full"]["arr"][P1["full"]["stops"].index("sincan")], east, full[z:], meet); run.append(q); j = next((j for j in range(n - 1, -1, -1) if t - slots[j][0] >= 1.9 * h - .01), -1)
                        take = best[j + 1][0]; b = (best[n][0], best[n][1], best[n][2])
                        if q is not None: w = sum(q[0].get("holds", {}).values()); c = (take[0] + 1 - w / 100, take[1] + w); b = (c, n, j + 1) if c > best[n][0] else b
                        best.append(b)
                    pick = set(); m = len(slots)
                    while m > 0 and best[m][1] is not None:
                        pick.add(best[m][1]); m = best[m][2]
                    for n, (t, h, P1) in enumerate(slots):
                        if n in pick: add(*run[n])
                        else: add(P1["short"], t - P1["short"]["arr"][P1["short"]["stops"].index("sincan")])
        if year > 2025 and four:                                                            # the fourth slot; without the branch these trains start at Sincan
            b = st["B1P"] and NET["lines"]["B1P"]["stops"]; km0 = dict(full)["sincan"]; s = [(q, km0 - k) for q, k in b[::-1]] + core[1:] if b else core
            short = [x for x in s if x[0] not in ("polatli", "yenidogan", "poyraz")]
            for d in (0, 1):
                P2 = []
                for u, name in ((s, "polatli-kayas" if b else "sincan-kayas"), (short, "temelli-kayas" if b else "sincan-kayas")): p = pattern("B1", u[::1 - 2 * d]); p["dir"] = d; p["show"] = "B1"; p["service"] = name; P2.append(p)
                for b0, b1, k in per:
                    last = .8 if k == "peak" and FIFTH else .75
                    for q in np.arange(math.ceil(b0 / H[k]) * H[k] + last * H[k] + d, b1 + last * H[k] + d - 1e-6, H[k]):
                        p = P2[round((q - d) / H[k] - last) % 2]; i = p["stops"].index("sincan"); add(p, q - (p["arr"][i] if d else p["dep"][i]))
    return sorted(T, key=lambda x: x[1])

LOOPS_E = ("kayas", "gokceyurt", "lalahan", "hasanoglan"); LE = [0, 2, 3, 4, 6]; GAP = .5
OPTS = sorted([x for x in itertools.product(range(16), repeat=4) if sum(x) <= 15], key=sum)
def wait_for(p, u, east, tail, memo):
    """A westbound train from Elmadağ with the waits it needs at Kayaş and the loops to miss every eastbound train on the single track: (run, start)."""
    c = pattern("B1", tail); n = len(tail) - 1; E = [(e, e + c["arr"][-1]) for e in east if abs(e - u - p["dep"][n]) < 90]
    for y in OPTS:
        ok = True
        for k in range(len(LOOPS_E)):
            q = u - sum(y[:k + 1]); a, b = q + p["dep"][n - LE[k + 1]], q + p["arr"][n - LE[k]]
            if any(e + c["dep"][LE[k]] < b + GAP and a < e + c["arr"][LE[k + 1]] + GAP for e, _ in E): ok = False; break
        if ok: break
    else: return None
    if not sum(y): return p, u
    if (id(p), y) not in memo:
        d, a = list(p["dep"]), list(p["arr"]); h = {}
        for s, w in zip(LOOPS_E, y):
            if w: i = p["stops"].index(s); d[i:] = [v + w for v in d[i:]]; a[i + 1:] = [v + w for v in a[i + 1:]]; h[s] = float(w)
        memo[id(p), y] = dict(p, dep=d, arr=a, run=a[-1], holds=h)
    q = memo[id(p), y]; return q, u - sum(y)

def fleet(T, year, skip=("TF1", "TF4", "TF2", "TF3")):
    """Trains needed line by line: a train that ends a run takes the next departure from the same end after its shortest turn."""
    by = {}
    for p, t in T:
        l = p["show"]
        if l not in skip: by.setdefault(l, []).append((t, t + p["run"], p["stops"][0], p["stops"][-1], p.get("loop") and p["loop"] - p.get("cut", 0), p.get("ring", id(p.get("base", p)))))
    out = {}
    for l, v in by.items():
        lay = LAYOVER.get(l, 4); free = {}; n = 0
        for t, e, a, b, loop, q in sorted(v):
            c = free.setdefault((q if loop else a, 0), []); k = min(range(len(c)), key=lambda i: c[i]) if c else None
            if k is not None and c[k] <= t + 1e-3: c.pop(k)
            else: n += 1
            free.setdefault((q if loop else b, 0), []).append(t + loop if loop else e + lay)
        out[l] = n
    return out

def in_service(T, minute):
    o = {}
    for p, t in T:
        if t <= minute < t + p["run"]: o[p["show"]] = o.get(p["show"], 0) + 1
    return o

def connections(T, IX):
    """Arrays for the simulator. Ring trains that finish a loop when another is due to leave carry on as the same train."""
    dep, arr, fr, to, tr, pos, ln = [], [], [], [], [], [], []; n = 0; npos = 0; nxt = {}
    full = lambda p, t: (p.get("ring", id(p.get("base", p))), round(t - p.get("cut", 0), 3)); starts = {full(p, t): k for k, (p, t) in enumerate(T) if p.get("loop")}; ident = list(range(len(T)))
    row = {}; order = []; done = set()
    for k, (p, t) in enumerate(T):                             # runs of one train are laid out next to each other
        if k in done: continue
        q = k
        while q is not None:
            done.add(q); order.append(q); p2, t2 = T[q]; nx = starts.get((p2.get("ring", id(p2.get("base", p2))), round(t2 - p2.get("cut", 0) + p2["loop"], 3))) if p2.get("loop") else None
            if nx is not None: ident[nx] = ident[q]
            q = nx
    for k in order:
        p, t = T[k]; s = [IX[x] for x in p["stops"]]; m = len(s) - 1; row[k] = npos
        dep += [t + x for x in p["dep"][:-1]]; arr += [t + x for x in p["arr"][1:]]; fr += s[:-1]; to += s[1:]; tr += [ident[k]] * m; pos += range(npos, npos + m); ln += [k] * m; npos += m + 1
    A = lambda x, d: np.array(x, d); o = np.argsort(A(dep, np.float32), kind="stable")
    return dict(dep=A(dep, np.float32)[o], arr=A(arr, np.float32)[o], fr=A(fr, np.int32)[o], to=A(to, np.int32)[o], trip=A(tr, np.int32)[o], pos=A(pos, np.int32)[o], run=A(ln, np.int32)[o], npos=npos, row=row, ntrip=len(T))

def express_times(m, x, d):
    """Express arrival and departure minutes at every M3 stop (passing times where it does not stop), nan where it does not run."""
    k0 = dict(map(tuple, NET["lines"]["AX"]["stops"])); q = np.array([k for _, k in NET["lines"]["M3"]["stops"] if _ in m["stops"]]); q = q if d == 0 else k0["esenboga"] - q[::-1]
    f = lambda v: np.where((q < -1e-6) | (q > k0["esenboga"] + 1e-6), np.nan, np.interp(q, x["km"], v)); return f(x["arr"]), f(x["dep"])

def held(m, t, ex, pa, pd, memo=None, gap=1.25, hold=1.0):
    """An M3 run with the waits it needs to let express trains past, at stations with passing tracks; None where trains would be closer than the gap."""
    n = len(m["stops"]); delay = 0.; w = {}; c = np.where(~np.isnan(pa))[0]; k0, k1 = c[0], c[-1]
    for e in sorted(ex):
        if e + pd[k0] <= t + m["dep"][k0] + delay:                                          # the express is ahead at the first shared station
            if t + m["dep"][k0] + delay - e - pd[k0] < gap: return None
            continue
        if e + pd[k0] - (t + m["dep"][k0] + delay) < gap: return None
        for k in range(k0 + 1, k1 + 1):
            if e + pa[k] < t + m["arr"][k] + delay + gap:                                    # caught up before station k: wait at the last passing tracks before it
                j = k - 1
                while j > k0 and (m["stops"][j] not in PASSING or e + pa[j] < t + m["arr"][j] + delay + hold): j -= 1
                if j <= k0: return None
                if k == k1 and pa[k] + e >= t + m["arr"][k] + delay - .01 and m["stops"][k] in ("esenboga", "gar") and False: break
                h = max(e + pd[j] + hold - (t + m["dep"][j] + delay), 0); w[j] = w.get(j, 0) + h; delay += h; break
    if not w: return m
    key = (m["dir"],) + tuple((k, round(v, 2)) for k, v in w.items())
    if memo is not None and key in memo: return memo[key]
    p = dict(m); a, d = np.zeros(n), np.zeros(n)
    for k, v in w.items(): d[k:] += v; a[k + 1:] += v
    p["arr"] = [q + x for q, x in zip(m["arr"], a)]; p["dep"] = [q + x for q, x in zip(m["dep"], d)]; p["run"] = p["arr"][-1]; p["holds"] = {m["stops"][k]: v for k, v in w.items()}
    if memo is not None: memo[key] = p
    return p

from functools import lru_cache
@lru_cache(None)
def overtaking(h3, hx):
    """Best offset of the express behind M3 at Kuyubaşı for each direction, and where M3 is overtaken: always at stations in PASSING."""
    out = []
    for d in (0, 1):
        m = pattern("M3", list(map(tuple, NET["lines"]["M3"]["stops"]))[::1 - 2 * d]); x = pattern("AX", list(map(tuple, NET["lines"]["AX"]["stops"]))[::1 - 2 * d]); m["dir"] = d
        pa, pd = express_times(m, x, d); q = m["arr"][m["stops"].index("kuyubasi")]; rx = x["arr"][1]; best = None
        for off in np.arange(0, h3, .25):
            ex = [n * hx + off - rx for n in range(-6, 12)]; W = [held(m, n * h3 - q, ex, pa, pd) for n in range(round(hx * 2))]
            if any(v is None for v in W): continue
            pl = {}
            for v in W:
                for s, t in v.get("holds", {}).items(): pl[s] = max(pl.get(s, 0), t)
            D = [n * h3 + np.array(v["dep"]) for n, v in enumerate(W)]
            if min((b - a).min() for a, b in zip(D, D[1:])) < 1.5: continue                        # an M3 train that waits must not hold up the next one
            c = (round(sum(sum(v.get("holds", {}).values()) for v in W), 3), off)
            if best is None or c < best[0]: best = (c, float(off), {k: round(float(v), 1) for k, v in pl.items()})
        out.append(best)
    return out
