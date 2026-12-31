"""The network, its phases and its intervals, with an optional upgrade on top.

An upgrade is a small change to test: a dict (or, for a subprocess, a JSON file named in the UPGRADE variable) with any of
  stations  {id: {name, lat, lon}}                          new stations
  extend    {line: [end or start, [[id, km from the stop before], ...]]}
  insert    {line: [[id, id of the stop before it], ...]}    extra stops on an existing line
  lines     {line: {stops, cars, train_capacity, ...}}       whole new lines, in the form of data/network.json, or new stops for an old one
  remove    ["T6", "M5|umitkoy"]                             a line, or the section that starts at that station in data/phases.csv
  phase     {"T6": 2, "M5|umitkoy": 4}
  change    {"gar": 3}                                       minutes between trains at a station
  links     [["gar", "maltepe", 7]]                          stations joined on foot, and the minutes between trains
  unlink    ["maltepe"]                                      no walking link at these stations
  passing   ["demirb", ...]                                 M3 stations where the express can overtake
  retime    ["T1", "T10"]                                    light rail lines timed again, as the trains they meet move (upgrade.py)
  trains    {"T5": {"cars": 2, "train_capacity": 525}}       longer or shorter trains on a line
  untimed   true                                            light rail trains not moved to meet the metro
  every     {"M1": 2.5, "T9": {"peak": 3, "day": 5}}         minutes between trains (one number: at peak)
"""
import csv, hashlib, json, math, os
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.environ.get("MODEL_DATA", os.path.join(HERE, "data"))
YEARS = [2025, 2032, 2038, 2046, 2053]
NET = json.load(open(os.path.join(DATA, "network.json"), encoding="utf-8"))
PHASES = [(r["line"], r["from"], r["to"], int(r["phase"])) for r in csv.DictReader(open(os.path.join(DATA, "phases.csv"), encoding="utf-8"))]      # includes the Polatlı branch
TT = json.load(open(os.path.join(DATA, "timetable.json"), encoding="utf-8"))          # intervals for each year, line and period, chosen by choose.py
_f = os.path.join(DATA, "offsets.json"); OFF = json.load(open(_f, encoding="utf-8")) if os.path.exists(_f) else {}        # minutes by which light rail trains are moved to meet other lines: {year: {line: {period: [out, back]}}}, chosen by align.py
QUICK = dict.fromkeys(NET["stations"], 3.)                      # minutes between trains in the plan: every interchange gets passages for 3; today's network has simulate.CHANGE. data/changes.csv lists the seven that matter most
SEVEN = [r["station"] for r in csv.DictReader(open(os.path.join(DATA, "changes.csv"), encoding="utf-8"))]
LATER = list(NET["walk_links"])                                  # stations joined on foot after 2025; an upgrade changes these and leaves today's network, and so the calibration, alone
PASSING = {"siteler", "kuzeyankara", "pursakg", "saray3"}        # M3 stations with passing tracks: four that serve every pair of intervals M3 and the express run from 2038 to 2053; the best set would shorten an M3 train's wait by about 20 seconds and add about 200 trips a day
KM = lambda a, b: math.hypot((a["lon"] - b["lon"]) * 111.32 * math.cos(math.radians(39.93)), (a["lat"] - b["lat"]) * 111.0)

def apply(u, year=2053):
    """Puts an upgrade on the network; everything it adds opens in the phase of the given year."""
    S, L = NET["stations"], NET["lines"]; ph = YEARS.index(year)
    S.update(u.get("stations", {}))
    for l, v in u.get("lines", {}).items():                                         # a new line, or a new version of an old one
        v = dict(v); p = v.pop("phase", ph); L[l] = {**L.get(l, {}), **v}; PHASES[:] = [x for x in PHASES if x[0] != l] + [(l, "", "", p)]
    for l, v in u.get("trains", {}).items(): L[l].update(v)
    for l, (end, new) in u.get("extend", {}).items():
        st = L[l]["stops"]
        if end == "end":
            old, k = st[-1]; add = []
            for s, d in new: k = round(k + d, 3); add.append([s, k])
            PHASES.append((l, old, add[-1][0], ph)); st += add
        else:
            old = st[0][0]; n = round(sum(d for _, d in new), 3); k = n; add = []
            for s, d in new: k = round(k - d, 3); add.append([s, k])
            L[l]["stops"] = add[::-1] + [[s, round(q + n, 3)] for s, q in st]; PHASES.append((l, add[-1][0], old, ph))
        for i, (q, a, b, p) in enumerate(PHASES):                                  # rows for a whole line now end where the old line ended
            if q == l and not a: PHASES[i] = (l, st[0][0] if end == "end" else old, old if end == "end" else st[-1][0], p)
    for l, new in u.get("insert", {}).items():
        for s, after in new:
            st = L[l]["stops"]; i = [x for x, _ in st].index(after); (a, ka), (b, kb) = st[i], st[i + 1]; x, y = KM(S[a], S[s]), KM(S[s], S[b])
            st.insert(i + 1, [s, round(ka + (kb - ka) * x / (x + y), 3)])
    for s in u.get("stations", {}): QUICK.setdefault(s, 3.)
    QUICK.update(u.get("change", {})); LATER[:] = [w for w in LATER if not set(w[:2]) & set(u.get("unlink", []))] + u.get("links", [])
    if u.get("passing"): PASSING.clear(); PASSING.update(u["passing"])
    if u.get("untimed"): OFF.clear()
    match = lambda k: [i for i, (l, a, b, p) in enumerate(PHASES) if l == k.split("|")[0] and ("|" not in k or a == k.split("|")[1])]
    for k in [*u.get("remove", []), *u.get("phase", {})]:
        if not match(k): raise SystemExit(f"No section {k}. Sections: " + ", ".join(sorted({l + ("|" + a if a else "") for l, a, b, p in PHASES})))
    for k, p in u.get("phase", {}).items():
        for i in match(k): PHASES[i] = PHASES[i][:3] + (p,)
    gone = {i for k in u.get("remove", []) for i in match(k)}; PHASES[:] = [x for i, x in enumerate(PHASES) if i not in gone]
    for l in L:                                                                      # new lines run like an outer tram until choose.py finds their intervals or the upgrade sets them
        if l not in TT["2053"]: TT["2053"][l] = dict(peak=5, day=7.5, evening=10, weekend=7.5)
    for l, h in u.get("every", {}).items():
        for y in TT:
            if l in TT[y]: TT[y][l] = {**TT[y][l], **(h if isinstance(h, dict) else dict(peak=h))}

if os.environ.get("UPGRADE"): u = json.load(open(os.environ["UPGRADE"], encoding="utf-8")); apply(u, u.get("year", 2053))

def pieces(phases, ph, l):
    """The parts of a line open in phase ph, each a list of (station, km)."""
    st = [(s, k) for s, k in NET["lines"][l]["stops"]]; ids = [s for s, _ in st]; on = [False] * (len(st) - 1)
    for q, a, b, p in phases:
        if q != l or p > ph: continue
        i, j = (0, len(st) - 1) if not a else sorted((ids.index(a), ids.index(b))); on[i:j] = [True] * (j - i)
    out, k = [], 0
    while k < len(on):
        if on[k]:
            e = k
            while e < len(on) and on[e]: e += 1
            out.append(st[k:e + 1]); k = e
        k += 1
    return out

def digest(*x):
    h = hashlib.sha1()
    for v in x: h.update(v if isinstance(v, bytes) else json.dumps(v, sort_keys=True, default=str).encode())
    return h.hexdigest()[:16]
def files(*names):
    """Contents of code or data files, for a stage's key."""
    return [hashlib.sha1(open(os.path.join(DATA if n.endswith((".csv", ".json", ".npz", ".gz")) else HERE, n), "rb").read()).hexdigest() for n in names]
def open_in(year, phases=None, tt=True):
    """Everything about the network that a year's results depend on: what is open, where it runs and how often."""
    ph = YEARS.index(year); phases = PHASES if phases is None else phases; L = {}
    for l, v in NET["lines"].items():
        p = pieces(phases, ph, l)
        if p: L[l] = [p, {k: x for k, x in v.items() if k != "stops"}, (TT.get(str(year), {}).get(l) or TT["2053"].get(l)) if tt and year > 2025 else None]
        if p and tt and OFF.get(str(year), {}).get(l): L[l].append(OFF[str(year)][l])
    ids = {s for v in L.values() for p in v[0] for s, _ in p}
    return [L, {s: [NET["stations"][s]["lat"], NET["stations"][s]["lon"]] for s in sorted(ids)}, [w for w in (LATER if year > 2025 else NET["walk_links"]) if w[0] in ids and w[1] in ids], [{s: QUICK[s] for s in sorted(ids & set(QUICK))}, sorted(PASSING)] if year > 2025 else []]
