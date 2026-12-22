"""Runs every year and test, checks against the published plan, writes results/."""
import csv, json, os, sys, time
import numpy as np
import model as M

OUT = os.path.join(M.HERE, "results"); os.makedirs(OUT, exist_ok=True)
PUB = json.load(open(os.path.join(M.DATA, "published_lines.json"))); COL = {2025: 0, 2032: 1, 2038: 2, 2046: 3, 2053: 6}
PS = M.rd("published_stations.csv"); POLATLI = {2046: 22, 2053: 26}      # thousand trips a day, estimated separately on the plan page
w = lambda f, rows: csv.writer(open(os.path.join(OUT, f), "w", newline="", encoding="utf-8")).writerows(rows)

def move(ch, tab=M.PHASES):
    """ch: {(line, from): phase or None to leave it out}"""
    return [(l, a, b, ch.get((l, a), p)) for l, a, b, p in tab if ch.get((l, a), p) is not None]

m = M.Model(); R = {y: m.year(y) for y in M.YEARS}; J53 = R[2053]["J"]
# Differences from the counts in 2025 and from the plan in 2053 are corrected, moving from one to the other as the network grows.
G = {2025: 0, **M.P["level_path"]}; J25 = 552e3
def fix(model, y, c25, m25, c53, m53):
    a53 = c53 / m53 if m53 else 0; a25 = c25 / m25 if m25 else a53
    return model * (a25 + (a53 - a25) * G[y])
anchor = lambda y, r=None: fix((r or R[y])["J"] / 1e3, y, 552, J25 / 1e3, 3278 - 26, J53 / 1e3) + POLATLI.get(y, 0)
CAP = dict(G1=70, G2=13)      # the gondolas can carry no more than this (thousand boardings a day)
rows = [("year", "journeys_model_k", "journeys_scaled_to_plan_k", "published_before_k", "residents_reached_model", "km_per_journey", "boardings_per_journey")]
for y in M.YEARS: r = R[y]; rows.append((y, round(r["J"] / 1e3), round(anchor(y)) if y > 2025 else 552, PUB["jour"][COL[y]], round(r["reach"]), round(r["km"], 1), round(sum(r["B"].values()) / r["J"], 2)))
w("years.csv", rows); [print(*x) for x in rows]

L = [("line",) + tuple(f"{k}_{y}_k" for y in M.YEARS for k in ("model", "scaled", "published_before"))]; scaled = {}
for l in PUB["order"]:
    q = [l]; b53 = R[2053]["B"].get(l, 0)
    for y in M.YEARS:
        b = R[y]["B"].get(l, 0); p53 = PUB["rows"][l][6]; e = 26 if l == "B1" else 0
        s = min(fix(b / 1e3, y, PUB["rows"][l][0], R[2025]["B"].get(l, 0) / 1e3, p53 - e, b53 / 1e3) + (POLATLI.get(y, 0) if e else 0), CAP.get(l, 1e9)) if b else 0
        scaled[l, y] = round(s); q += [round(b / 1e3), round(s), PUB["rows"][l][COL[y]]]
    L.append(q)
w("lines.csv", L); [print(*x) for x in L]
E = R[2053]["entries"]; pe = np.array([float(x["entries_per_day_2053"] or 0) for x in PS])
print("station entries 2053, correlation with the published directory: %.2f" % np.corrcoef(E, pe)[0, 1])
w("stations.csv", [("station", "name", "entries_2032", "entries_2038", "entries_2046", "entries_2053", "published_2053")] + [(s, M.NET["stations"][s]["name"], *[round(R[y]["entries"][i]) for y in M.YEARS[1:]], round(pe[i])) for i, s in enumerate(M.SID)])
pk = [("line", *[f"{k}_{y}" for y in M.YEARS[1:] for k in ("busiest_section", "riders_a_day_one_way", "vs_2053")])]
top = lambda r, l: max(((v, a, b) for (q, a, b), v in r["load"].items() if q == l), default=(0, "", ""))
for l in PUB["order"]:
    t53 = top(R[2053], l)[0]; pk.append((l, *sum([[f"{t[1]}-{t[2]}", round(t[0]), round(t[0] / t53, 2) if t53 else ""] for t in (top(R[y], l) for y in M.YEARS[1:])], [])))
w("peak_loads.csv", pk); [print(*x) for x in pk]

# range of the reach test
rg = {}
for pw in (.35, .65):
    q = M.Model(power=pw); z = q.year(2053)["J"]; rg[pw] = {y: round(q.year(y)["J"] / 1e3) for y in M.YEARS[1:]}
print("reach power 0.35 / 0.65:", rg)

# what each section adds, and tests of the build order
base = {y: R[y]["J"] for y in M.YEARS}; COST = {("M1", "dodurga1"): (.25, .37), ("M1", "torekent"): (.19, .29), ("M2", "sehitler"): (.77, 1.15), ("M2", "kizilay"): None, ("M2", "ilkbahar"): (.51, .77), ("M4", "devletmh"): (1.0, 1.5), ("M5", "turgutozal"): (1.86, 2.79), ("M5", "umitkoy"): (3.03, 4.55),
  ("M6", "gar"): (1.12, 1.68), ("M6", "forum"): (.6, .9), ("M7", "batikent"): (1.65, 2.48), ("M7", "belediye"): (1.51, 2.27), ("M7", "sincan"): (1.52, 2.28), ("M8", "iveosb"): (1.34, 2.01), ("M8", "sogutozu"): (1.09, 1.6), ("M9", "iveosb"): (1.53, 2.23), ("B1K", ""): (.81, 1.46), ("B1", "kayas"): (.18, .43),
  ("A", "odtum"): (.4, .59), ("A", "natoyolu"): (.43, .64), ("T1", ""): (.48, .79), ("T2", ""): (.38, .64), ("T3", ""): (.56, .93), ("T4", ""): (.3, .5), ("T5", ""): (.5, .83), ("T6", ""): (.6, 1.0), ("T7", ""): (.43, .72), ("T8", ""): (.78, 1.3), ("T9", ""): (.39, .65), ("F1", "kugulu"): (.1, .16)}
sec = [("line", "from", "trips_a_day_lost_without_it_2053", "build_cost_per_extra_trip_low_usd", "high_usd")]
for k, c in COST.items():
    if not c: continue
    ch = {k: None}
    if k in {("M5", "turgutozal"), ("M5", "umitkoy"), ("M7", "batikent"), ("M7", "belediye")}: ch["R", ""] = None      # no ring without a full loop
    d = (base[2053] - m.year(2053, phases=move(ch))["J"]) * 3278e3 / J53
    sec.append((*k, int(round(d, -2)), *([round(x * 1e9 * .0725 / (d * 365), 1) for x in c] if d > 500 else ["", ""])))
w("sections.csv", sec); [print(*x) for x in sec]
T = {"T4 Cayyolu light rail in phase 2": (2038, {("T4", ""): 2}), "M1 to Dodurga in phase 2": (2038, {("M1", "dodurga1"): 2}), "T4 and M1 Dodurga in phase 2": (2038, {("T4", ""): 2, ("M1", "dodurga1"): 2}), "M7 Batikent-Belediye in phase 2": (2038, {("M7", "batikent"): 2}),
     "Without M2 north in phase 2": (2038, {("M2", "sehitler"): 3}), "Without T3 and T5 in phase 2": (2038, {("T3", ""): 3, ("T5", ""): 3}), "M8 south left in phase 4": (2046, {("M8", "sogutozu"): 4, ("M2", "ilkbahar"): 3, ("F1", "yildizF"): 3}), "T8 Golbasi light rail in phase 3": (2046, {("T8", ""): 3})}
tests = [("test", "year", "change_in_trips_a_day_k", "M1_peak_vs_2053")]
for n, (y, ch) in T.items():
    r = m.year(y, phases=move(ch)); tests.append((n, y, round(fix((r["J"] - base[y]) / 1e3, y, 552, J25 / 1e3, 3252, J53 / 1e3)), round(top(r, "M1")[0] / top(R[2053], "M1")[0], 2)))
w("tests.csv", tests); [print(*x) for x in tests]
json.dump(dict(journeys={y: round(anchor(y)) for y in M.YEARS[1:]}, lines={l: {y: scaled[l, y] for y in M.YEARS[1:]} for l in PUB["order"]}, reach={y: round(R[y]["reach"] * 4.67e6 / R[2053]["reach"]) if y > 2025 else 0 for y in M.YEARS}, range=rg), open(os.path.join(OUT, "for_page.json"), "w"), indent=1)
