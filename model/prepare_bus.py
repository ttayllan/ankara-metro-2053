"""Builds data/bus_routes.json.gz from EGO's timetable and the bus stops on OpenStreetMap (only needed if the raw data changes).

Seven stops in ten are mapped with their EGO numbers. The others, most of them in Etimesgut, Yaşamkent and Bağlıca, are placed among the homes of the neighbourhood that EGO names for them, or between
the stops before and after; stops named after a metro station are placed at the station."""
import csv, gzip, json, math, os, re, unicodedata
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data"); KX, KY = 111.32 * math.cos(math.radians(39.93)), 111.0
def norm(s):
    s = s.replace("İ", "i").replace("I", "ı").lower().replace("ı", "i"); s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)); return re.sub(r"[^a-z0-9]", "", s)
E = json.load(gzip.open(D + "/raw/ego_routes.json.gz", "rt", encoding="utf-8")); at = {int(r["number"]): np.array([float(r["lon"]) * KX, float(r["lat"]) * KY]) for r in csv.DictReader(gzip.open(D + "/raw/osm_bus_stops.csv.gz", "rt"))}
info = {int(k): v for k, v in E["stops"].items()}; ST = json.load(open(D + "/network.json", encoding="utf-8"))["stations"]; stations = {norm(v["name"]): np.array([v["lon"] * KX, v["lat"] * KY]) for v in ST.values()}
stations |= {"eryaman12etap": stations["eryaman12"], "torekent": stations["osbtorekent"], "osbtorekent": stations["osbtorekent"], "tarimbakanligi": stations["tarimbakanligidanistay"]}
cells = {}
for r in csv.DictReader(open(D + "/cells.csv", encoding="utf-8")): cells.setdefault((norm(r["district"]), norm(r["neighbourhood"])), []).append((float(r["lon"]) * KX, float(r["lat"]) * KY, float(r["residents_2025"])))
byname = {}
for (d, m), v in cells.items(): byname.setdefault(m, []).append((sum(x[2] for x in v), d))
def place(k):
    """The neighbourhood of a stop from its address."""
    a = info[k][1]; m = re.match(r"\s*(.*?)\s*Mh\b", a); d = norm(re.split(r"[. ]", a.strip())[-1].split("/")[0]) if a.strip("- ") else ""
    if not m: return None
    q = norm(m[1]); return (d, q) if (d, q) in cells else (max(byname[q])[1], q) if q in byname else None
R = [r for r in E["routes"] if r["weekday"] and len(r["stops"]) > 2]; how = dict(map=0, station=0, neighbourhood=0, between=0); want = {}
for r in R:
    for s in r["stops"]:
        if s in at: how["map"] += 1; continue
        m = re.match(r"(.*?)\s*(METRO|BANL)", info[s][0]); x = stations.get(norm(m[1])) if m else None
        if x is not None: at[s] = x; how["station"] += 1; continue
        p = place(s)
        if p and s not in want: want[s] = p
rng = np.random.default_rng(1)
for p in sorted(set(want.values())):
    ids = [s for s in want if want[s] == p]; c = np.array(cells[p]); n = min(len(ids), len(c)); X = c[:, :2]; w = c[:, 2] + 1; C = X[[w.argmax()]]
    while len(C) < n: d = ((X[:, None] - C[None]) ** 2).sum(-1).min(1); C = np.vstack([C, X[(d * w).argmax()]])                # spread over the homes
    for _ in range(10): j = ((X[:, None] - C[None]) ** 2).sum(-1).argmin(1); C = np.array([np.average(X[j == q], axis=0, weights=w[j == q]) if (j == q).any() else C[q] for q in range(len(C))])
    free = list(range(len(C))); last = None
    for r in R:                                                                                                                     # stops that follow each other on a route lie next to each other
        for s in r["stops"]:
            if s in at: last = at[s]; continue
            if want.get(s) != p: continue
            if not free: free = list(range(len(C)))
            q = min(free, key=lambda q: ((C[q] - last) ** 2).sum()) if last is not None else free[0]; free.remove(q); at[s] = last = C[q]
out, use = [], {}
for r in R:
    s = [x for x in r["stops"] if x in at]; how["between"] += sum(x not in at for x in r["stops"]); how["neighbourhood"] += sum(x in want for x in r["stops"]); s = [x for k, x in enumerate(s) if not k or x != s[k - 1]]
    for _ in range(3):                                                          # stops far from those around them have a wrong number on the map
        X = np.array([at[x] for x in s]); far = [np.hypot(*(X[q] - np.median(X[max(0, q - 4):q + 5], axis=0))) > max(4., .12 * r["km"]) for q in range(len(s))]; how["far off"] = how.get("far off", 0) + sum(far); s = [x for x, f in zip(s, far) if not f]
        if len(s) < 3 or not any(far): break
    k = 1
    while k < len(s) - 1:                                                       # a stop far off the line between its neighbours is a wrong number on the map
        x, y, z = (at[s[q]] for q in (k - 1, k, k + 1)); off = np.hypot(*(y - x)) + np.hypot(*(z - y)) - np.hypot(*(z - x))
        if off > 3: how["off the line"] = how.get("off the line", 0) + 1; s.pop(k); k = max(1, k - 1)
        else: k += 1
    if len(s) < 3: continue
    loop = "-" not in r["id"] and np.hypot(*(at[s[0]] - at[s[-1]])) < 1.2; q = [use.setdefault(x, len(use)) for x in s]; out.append(dict(id=r["id"], stops=q, minutes=r["minutes"], km=r["km"], weekday=r["weekday"], loop=bool(loop)))
json.dump(dict(stops=[[k, round(float(at[k][0] / KX), 6), round(float(at[k][1] / KY), 6)] for k in use], routes=out), gzip.open(D + "/bus_routes.json.gz", "wt", encoding="utf-8"), separators=(",", ":"))
U = [at[k] for k in use]; ln = sorted((float(sum(np.hypot(*(U[a] - U[b])) for a, b in zip(r["stops"], r["stops"][1:])) / r["km"]), r["id"]) for r in out if r["km"])
print(len(out), "routes,", sum(not r["loop"] for r in out), "both ways,", sum(len(r["weekday"]) * (1 if r["loop"] else 2) for r in out), "services a weekday; places:", how); print("drawn length against EGO's:", ln[:6], ln[len(ln) // 2], ln[-12:])
