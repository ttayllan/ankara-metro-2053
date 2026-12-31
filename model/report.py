"""Turns the saved runs into results/*.csv and results/for_page.json, the only source of the figures on the plan page."""
import csv, json, os
import numpy as np
import model as M, timetable as TB, simulate as S, choose
from run import OUT, take, jobs, CAP, CARS, TERM
from model import IX, SID
d = take("main.pkl"); R, X, SUP, D, G = (d[k] for k in ("R", "X", "SUP", "D", "model")); C = R[2053]; Y = M.YEARS
ORDER = "A M1 M2 M3 AX M4 M5 M6 M7 R M8 M9 M10 B1 T1 T2 T3 T4 T5 T6 T7 T8 T9 T10 T11 T12 T13 F1 TF1 TF4 TF2 TF3".split()
KEYS = ("level", "time", "split", "cars", "feeder")
def rng(f):                                                          # the worse and the better of each test's two sides, combined as independent
    c = f(C); d = [(f(X[k + "_low"]) - c, f(X[k + "_high"]) - c) for k in KEYS]; return c - sum(min(0., *v) ** 2 for v in d) ** .5, c + sum(max(0., *v) ** 2 for v in d) ** .5
def row(f): return [f(R[y]) for y in Y[:4]] + [f(X["base"]), f(X["frequency"]), f(C), *rng(f)]
k1 = lambda v: [round(float(x) / 1e3, 1) for x in v]
rows = {l: k1(row(lambda r: r["B"].get(l, 0.))) for l in ORDER}; jour = [round(float(x)) for x in row(lambda r: r["J"])]
o = dict(order=ORDER, rows=rows, board=[round(sum(rows[l][i] for l in ORDER), 1) for i in range(9)], jour=k1(jour), trips=jour)
w = lambda f, x: csv.writer(open(os.path.join(OUT, f), "w", newline="", encoding="utf-8")).writerows(x)
w("lines.csv", [["line", "2025", "2032", "2038", "2046", "2053_base", "2053_plus_frequency", "2053_central", "2053_low", "2053_high"]] + [[l, *rows[l]] for l in ORDER] + [["trips", *o["jour"]]])
# busiest hour
ph = {y: R[y]["peak"] for y in Y}; H = X["all_high"]
o["peak"] = {l: dict(load=round(ph[2053][l]["load"]), high=round(H["peak"][l]["load"]), at=ph[2053][l]["at"], time=ph[2053][l]["time"], capacity=round(ph[2053][l]["capacity"]), hours=[round(x) for x in ph[2053][l]["hours"]], back=[round(x) for x in ph[2053][l]["back"]], room=[round(x) for x in ph[2053][l]["room"]], years=[round(ph[y].get(l, dict(load=0))["load"]) for y in Y]) for l in ORDER}
cab = M.GONDOLA_CAP
for l, c in cab.items():
    v = o["peak"][l]; v["capacity"] = c; v["high"] = min(v["high"], c); v["load"] = min(v["load"], c); v["room"] = [c if x else 0 for x in v["room"]]
o["loop"] = {l: dict(load=round(C["loop"][l][0]), high=round(H["loop"][l][0]), at=C["loop"][l][1], capacity=round(C["loop"][l][3])) for l in ("M5", "M7")}
w("peak_loads.csv", [["line", "busiest_hour_2053", "high_case", "from", "to", "ends", "capacity", "2025", "2032", "2038", "2046"]] + [[l, v["load"], v["high"], *v["at"], f"{(v['time'] + 60) // 60:02d}:{v['time'] % 60:02d}", v["capacity"], *v["years"][:4]] for l, v in o["peak"].items()])
# the day
def summary(r): t = r["tot"]; x = np.array([v for l, v in r["trains"] if l not in M.GONDOLA_CAP]); return dict(minutes=t[1], wait=t[2], ride=t[3], changes=t[4], boardings=t[5], km=r["km"], over=float((x > 1).mean()), over_n=int((x > 1).sum()), nominal=int((x > 1.3).sum()), trains=len(x), fullest=max((v, l) for l, v in r["trains"] if l not in M.GONDOLA_CAP))
o["sim"] = {str(y): summary(R[y]) for y in Y}; o["by_hour"] = [round(x) for x in C["by_hour"]]
nt = {}
for y in Y[1:]:
    n = R[y]["night"]; nt[str(y)] = dict(extra=n["extra"], trips={k: float(v) for k, v in n["trips"].items()}, lines={l: {k: float(v) for k, v in x.items()} for l, x in n["by_line"].items()}, waits=n["waits"], minutes=n["minutes"], hours=n["hours"], cost=SUP[y]["night"])
nt["high"] = {l: {k: float(v) for k, v in x.items()} for l, x in H["night"]["by_line"].items()}; o["night"] = nt; o["b1"] = 5 if TB.FIFTH else 4                    # Başkentray trains in a 12-minute cycle at peak, from 2046
o["supply"] = {str(y): dict(trains=SUP[y]["trains"], n=sum(SUP[y]["trains"].values()), cars=sum(SUP[y]["cars"].values()), run=SUP[y]["run"], fleet=SUP[y]["fleet"], car_km=sum(SUP[y]["car_km"].values())) for y in Y}
# summer: riders on a weekday 20% below the yearly average against 17% above in term time; shorter trains where the high case still fits
SUM = .80 / 1.17; cut, save = {}, 0.
for l in ORDER:
    hi = H["peak"][l]["load"] * SUM; per = CAP[l] / CARS[l]; tph = ph[2053][l]["capacity"] / CAP[l] if l not in M.GONDOLA_CAP else 0
    if CARS[l] == 6 and l != "B1" and hi <= tph * per * 3: cut[l] = 3; save += SUP[2053]["car_km"][l] * .5 * 12 / 52 * choose.CARKM          # one 3-car unit instead of two
a0 = TB.TT["2053"]["A"]["peak"]; aa = [h for h in (4, 3, 2.5) if H["peak"]["A"]["load"] * SUM <= 60 / h * CAP["A"]][0]; share = 2 * 6 / 24
save += SUP[2053]["car_km"]["A"] * .45 * (1 - a0 / aa) * 12 / 52 * choose.CARKM + SUP[2053]["car_km"]["B1"] * .45 * (1 - 12 / 15) * 12 / 52 * choose.CARKM
o["summer"] = dict(cars=cut, ankaray=aa, saving=save, fleet=o["supply"]["2053"]["cars"] - sum(SUP[2053]["trains"][l] * (CARS[l] - c) for l, c in cut.items()) - round(SUP[2053]["trains"]["A"] * (1 - a0 / aa)) * 3 - round(SUP[2053]["trains"]["B1"] * .2) * 6)
# stations
lu = {y: M.landuse(y) for y in Y}; xy, res = lu[2053][:2]; W1 = np.array([res[np.hypot(*(xy - p).T) <= 1].sum() for p in M.XY]); F = D[2053]["F"]; ch = C["change"]
w("stations.csv", [["station", "name", "residents_1km_2053", "feeder_residents_2053", "entries_2025", "entries_2032", "entries_2038", "entries_2046", "entries_2053", "changes_2053"]] + [[s, M.NET["stations"][s]["name"], round(W1[i]), round(F[i]), *[round(R[y]["entries"][i]) for y in Y], round(ch[i])] for i, s in enumerate(SID)])
o["stations"] = {s: [int(round(W1[i], -2)), int(round(F[i], -2)), round(float(C["entries"][i]))] for i, s in enumerate(SID)}; o["changes"] = {s: round(float(ch[i])) for i, s in enumerate(SID)}
o["reach"] = {str(y): round(float(D[y]["W"])) for y in Y}; o["feeder"] = round(float(F.sum())); o["parts"] = {k: float(v) for k, v in D[2053]["parts"].items()}
# how much a home near a station reaches in 45 minutes door to door (12 of them on foot)
def within(y, T):
    a, r_, jx, opp, dn = lu[y]; op = M.opened(M.PHASES, Y.index(y)); q = np.where(op)[0]; from scipy.spatial import cKDTree; dd, j = cKDTree(M.XY[q]).query(jx); n = np.zeros(M.NS); m = dd <= 1; np.add.at(n, q[j[m]], dn[m]); W = M.nearest(op, y); V = np.where(np.isfinite(T), T, 999) + 12 <= 45; np.fill_diagonal(V, True); return float((W * (V @ n)).sum() / W.sum())
o["within45"] = [within(2025, G["T25"]), within(2053, G["T"])]; 
def mean(d, k, i=None): v = d[k] if i is None else d[k][i]; return float((v * d["raw"]).sum() / d["raw"].sum())
o["compete"] = {k: dict(**{q: mean(d_, q) for q in ("cover", "own", "rail", "car", "bus", "faster", "bycar")}, share=[mean(d_, "mix", i) for i in range(3)]) for k, d_ in (("2025", G["today"]), ("2053", D[2053]))}
o["fit"] = G["fit"]; o["roads"] = {str(y): np.asarray(v).tolist() for y, v in G["roads"].items()}; o["crowding"] = {str(y): v for y, v in G["crowding"].items()}; o["modes"] = {str(y): D[y]["modes"] for y in Y}; o["parkride"] = {s: dict(spaces=int(M.PARKRIDE[2053][s]), year=next(y for y in Y if s in M.PARKRIDE[y]), cars=[round(float(D[y]["cars"][IX[s]])) for y in Y]) for s in M.PARKRIDE[2053]}; o["why"] = {k: [mean(d_, "why", i) for i in range(5)] for k, d_ in (("2025", G["today"]), ("2053", D[2053]))}; o["station_why"] = {s: [round(float(v)) for v in D[2053]["use"][:, i]] for i, s in enumerate(SID)}
o["all_high"] = float(X["all_high"]["J"]); o["cases"] = {k: float(v["J"]) for k, v in X.items()}
o["rate"] = {str(y): float(R[y]["J"]) / float(D[y]["W"]) for y in Y}                      # trips a day for every resident within 1 km of a station
# branch to Polatlı
o["branch"] = take("branch.pkl")
# sections and tests
T = take("tests.pkl")
COST = json.load(open(os.path.join(M.DATA, "section_costs.json"))); o["sections"], o["tests"] = {}, {}
for k, y, _ in jobs():
    if k not in T or k.startswith("plan|"): continue
    dj = T[f"plan|{y}"][1] - T[k][1]
    if "|" in k: c = COST.get(k, [round(M.NET["lines"]["B1P"]["stops"][-1][1] * u, 3) for u in (.006, .014)] if k == "B1P|" else None); o["sections"][k] = dict(trips=round(dj), cost=c, per=[round(v * 1e9 * .0725 / (dj * 365), 1) for v in c] if dj > 500 else None)
    else: o["tests"][k] = [y, round(-dj)]
w("sections.csv", [["line", "from", "trips_a_day_lost_without_it_2053", "build_cost_per_extra_trip_low_usd", "high_usd"]] + [[*k.split("|"), v["trips"], *(v["per"] or ["", ""])] for k, v in o["sections"].items()]); w("tests.csv", [["test", "year", "change_in_trips_a_day"]] + [[k, *v] for k, v in o["tests"].items()])
if True: e = take("extra.pkl"); o["extra"] = {k: dict(trips=round(v[0] - C["J0"]), run=v[1]["run"] - SUP[2053]["run"], fleet=v[1]["fleet"] - SUP[2053]["fleet"], n=sum(v[1]["trains"].values())) for k, v in e.items()}
f2 = lambda x: x.item() if hasattr(x, "item") else x
json.dump(o, open(os.path.join(OUT, "for_page.json"), "w"), indent=0, default=f2, ensure_ascii=False)
if __name__ == "__main__":
    for k in ("trips", "board", "sim", "supply", "summer", "reach", "feeder", "within45", "rate", "loop", "sections", "tests", "extra"): print(k, json.dumps(o.get(k), default=f2))
    for l in ORDER: print(l, rows[l])
