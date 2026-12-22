"""Runs every year, scenario and test, and writes results/. Takes several minutes."""
import csv, json, os
import numpy as np
import model as M

OUT = os.path.join(M.HERE, "results"); os.makedirs(OUT, exist_ok=True)
OLD = json.load(open(os.path.join(M.DATA, "first_model_lines.json"))); LINES = OLD["order"]; OS = M.rd("first_model_stations.csv")
POLATLI = {2046: 22, 2053: 26}      # Polatlı branch, thousand trips a day: estimated separately on the plan page
def w(f, rows): csv.writer(open(os.path.join(OUT, f), "w", newline="", encoding="utf-8")).writerows(rows)
def move(ch, tab=M.PHASES): return [(l, a, b, ch.get((l, a), p)) for l, a, b, p in tab if ch.get((l, a), p) is not None]
def peak(r):
    """Busiest hour one way on each line's busiest section. Ring trains share the load of M5 and M7."""
    L = r["load"]; o = {}
    for (l, a, b), v in L.items():
        v += L.get(("R", a, b), 0) if l in ("M5", "M7") else 0
        if v > o.get(l, (0,))[0]: o[l] = (v, a, b)
    return {l: (round(v * M.P["peak"]), a, b) for l, (v, a, b) in o.items()}

m = M.Model(); R = {y: m.year(y) for y in M.YEARS}; C = R[2053]
TESTS = dict(reach_low=dict(power=.35), reach_high=dict(power=.65), level_low=dict(level=95 / 110), level_high=dict(level=125 / 110), feeder_low=dict(feeder=.14, airport=.2), feeder_high=dict(feeder=.25, airport=.3))
X = {k: m.year(2053, **v) for k, v in TESTS.items()}
S = dict(base=m.year(2053, slow=2., feeder=.11, parkride=0), frequency=m.year(2053, feeder=.11, parkride=0), all_high=m.year(2053, power=.65, level=125 / 110, feeder=.25, airport=.3))
def rng(f):
    c = f(C); lo = sum((c - f(X[k + "_low"])) ** 2 for k in ("reach", "level", "feeder")) ** .5; hi = sum((f(X[k + "_high"]) - c) ** 2 for k in ("reach", "level", "feeder")) ** .5
    return c - lo, c + hi
J = lambda r: r["J"] / 1e3; B = lambda l: (lambda r: r["B"].get(l, 0) / 1e3)
pol = lambda y: POLATLI.get(y, 0)
jour = [round(J(R[y]) + pol(y)) for y in M.YEARS[:4]] + [round(J(S["base"]) + 9), round(J(S["frequency"]) + 24), round(J(C) + 26)] + [round(v + e) for v, e in zip(rng(J), (19, 36))]
rows = {}
for l in LINES:
    e = [0, 0, 0, 22, 9, 24, 26, 19, 36] if l == "B1" else [0] * 9
    v = [B(l)(R[y]) for y in M.YEARS[:4]] + [B(l)(S["base"]), B(l)(S["frequency"]), B(l)(C)] + list(rng(B(l))); rows[l] = [round(a + b) for a, b in zip(v, e)]
hd = ["2025", "2032", "2038", "2046", "2053_base", "2053_plus_frequency", "2053_central", "2053_low", "2053_high"]
w("lines.csv", [["line", *hd, "first_model_2053_central"]] + [[l, *rows[l], OLD["rows"][l][6]] for l in LINES] + [["trips", *jour, 3278]])
for l in LINES: print(l, rows[l], OLD["rows"][l][6])
print("trips", jour, OLD["jour"])
xy = {y: M.landuse(y)[:2] for y in M.YEARS}
W1 = np.array([xy[2053][1][np.hypot(*(xy[2053][0] - p).T) <= 1].sum() for p in M.XY]); near = {}
for y in M.YEARS: near[y] = R[y]["reach"]
print("residents within 1 km", {y: round(v) for y, v in near.items()}, "km per trip", {y: round(R[y]["km"], 1) for y in M.YEARS}, "boardings per trip", round(sum(C["B"].values()) / C["J"], 2), "level", round(m.level, 2), "average/M1 today", round(m.avg25 / m.m1rate, 2), {k: round(v) for k, v in C["parts"].items()})
P = {y: peak(R[y]) for y in M.YEARS}; H = peak(S["all_high"])
w("peak_loads.csv", [["line", "busiest_hour_2053", "high_case", "from", "to", "2032", "2038", "2046"]] + [[l, P[2053][l][0], H[l][0], *P[2053][l][1:], *[P[y].get(l, (0,))[0] for y in (2032, 2038, 2046)]] for l in LINES])
for l in LINES: print("peak", l, P[2053][l], H[l][0], [P[y].get(l, (0,))[0] for y in (2032, 2038, 2046)])
old = {x["station"]: x for x in OS}; N = M.NET["stations"]
F1 = C["feeder_people"]
w("stations.csv", [["station", "name", "residents_1km_2053", "feeder_residents_2053", "entries_2032", "entries_2038", "entries_2046", "entries_2053", "changes_2053", "first_model_entries_2053"]] + [[s, N[s]["name"], round(W1[i]), round(F1[i]), *[round(R[y]["entries"][i]) for y in M.YEARS[1:]], round(C["change"][i]), old.get(s, {}).get("entries_per_day_2053", "")] for i, s in enumerate(M.SID)])
e = np.array([float(old.get(s, {}).get("entries_per_day_2053") or 0) for s in M.SID]); r1 = np.array([float(old.get(s, {}).get("walk_residents") or 0) for s in M.SID]); ok = e > 0
print("correlation with the first model: entries %.2f, residents %.2f" % (np.corrcoef(C["entries"][ok], e[ok])[0, 1], np.corrcoef(W1[ok], r1[ok])[0, 1]))
print("changes", round(C["change"].sum()), [(N[M.SID[i]]["name"], round(C["change"][i])) for i in np.argsort(-C["change"])[:14]])

COST = json.load(open(os.path.join(M.DATA, "section_costs.json"))); base = {y: R[y]["J"] for y in M.YEARS}
sec = [["line", "from", "trips_a_day_lost_without_it_2053", "build_cost_per_extra_trip_low_usd", "high_usd"]]
for k, c in COST.items():
    l, a = k.split("|"); ch = {(l, a): None}
    if k in ("M5|turgutozal", "M5|umitkoy", "M7|batikent", "M7|belediye"): ch["R", ""] = None
    d = base[2053] - m.year(2053, phases=move(ch))["J"]; sec.append([l, a, int(round(d, -2)), *([round(x * 1e9 * .0725 / (d * 365), 1) for x in c] if d > 500 else ["", ""])])
w("sections.csv", sec); [print(*x) for x in sec]
T = {"Without M2 north in phase 2": (2038, {("M2", "sehitler"): 3}), "Without T2 and T3 in phase 2": (2038, {("T2", ""): 3, ("T3", ""): 3}), "T4 in phase 2": (2038, {("T4", ""): 2}), "M7 Batikent-Belediye in phase 2": (2038, {("M7", "batikent"): 2}), "M8 south left in phase 4": (2046, {("M8", "sogutozu"): 4, ("M2", "ilkbahar"): 3, ("F1", "yildizF"): 3}), "M6 without M2 north, 2053": (2053, {("M2", "sehitler"): None})}
tests = [["test", "year", "change_in_trips_a_day_k"]] + [[n, y, round((m.year(y, phases=move(ch))["J"] - base[y]) / 1e3)] for n, (y, ch) in T.items()]
w("tests.csv", tests); [print(*x) for x in tests]
json.dump(dict(rows=rows, board=[sum(rows[l][i] for l in LINES) for i in range(9)], jour=jour, reach={y: round(v) for y, v in near.items()}, feeder=round(F1.sum()), peak={l: [P[2053][l][0], H[l][0], *P[2053][l][1:]] for l in LINES}, peak_years={l: [P[y].get(l, (0,))[0] for y in M.YEARS[1:]] for l in LINES},
  stations={s: [round(W1[i], -2), round(F1[i], -2), round(C["entries"][i], -2)] for i, s in enumerate(M.SID)}, changes={s: round(C["change"][i]) for i, s in enumerate(M.SID)}, per_trip=sum(C["B"].values()) / C["J"], km=[R[y]["km"] for y in M.YEARS], parts=C["parts"]), open(os.path.join(OUT, "for_page.json"), "w"), indent=0)
