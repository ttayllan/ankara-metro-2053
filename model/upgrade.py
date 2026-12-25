"""Tests one upgrade against the plan: trips, riders by line, crowding, trains and costs. Nothing in data/ is changed.

python3 upgrade.py --remove T5                                    without a line, or a section: "M5|umitkoy"
python3 upgrade.py --extend "M5 start: Fatih@39.957,32.572"       more stations before the first (start) or after the last (end); existing stations by id, several with ;
python3 upgrade.py --insert "M7 after natoyolu: Peyami Safa@39.92,32.95"
python3 upgrade.py --every M1=2.5 T8=3/5/10/7.5                   minutes between trains: peak, or peak/day/evening/weekend
python3 upgrade.py --phase T5=2 --year 2038
python3 upgrade.py --change kizilay=3                             minutes to change trains at a station
python3 upgrade.py --file my.json                                 anything net.apply() takes, such as a new line
Options: --year 2053, --cost 0.4 0.6 (billion $, low and high), --ids (list lines, sections and station ids)

The calibration and the plan it is compared with are saved, so each test only works out the upgrade itself."""
import argparse, json, os, pickle, re, subprocess, sys, tempfile, time

def measure(out, year):
    import net, model as M, plan, simulate as S, choose, measure as D
    from stages import stage, key, CORE, LAND, STORE
    m = plan.Plan(); k = key(m.key, net.open_in(year), code=CORE + ("measure.py", "night.py", "timetable.py", "choose.py"), data=LAND)
    def make():
        sv = S.Service(M.PHASES, year); f = os.path.join(STORE, f"gondolas-{year}.pkl")
        u = json.load(open(os.environ["UPGRADE"], encoding="utf-8")) if os.environ.get("UPGRADE") else {}
        gondola = any(k.split("|")[0] in M.GONDOLA_CAP for w in ("extend", "insert", "lines", "remove", "every") for k in u.get(w, []))
        if u and not gondola and os.path.exists(f): full = m.full[year] = pickle.load(open(f, "rb"))             # the same limits as in the plan, unless a gondola itself changes
        else: full = m.fit_gondolas(year, sv); u or pickle.dump(full, open(f, "wb"))
        Q = m.trips(year, sv)[1]; r = D.day(sv, Q, 3.); h = D.day(sv, m.trips(year, sv, **choose.high(year))[1], 3.); s = D.supply(sv, year)
        return dict(trips=float(Q.sum()), change=float(r["tot"][5]), lines={l: float(v) for l, v in r["B"].items()}, stations={x: float(r["entries"][i]) for x, i in M.IX.items()}, peak={l: (v["load"], v["capacity"], v["at"]) for l, v in r["peak"].items()}, high={l: v["load"] / v["capacity"] for l, v in h["peak"].items()}, trains=s["trains"], run=s["run"], fleet=s["fleet"])
    pickle.dump(stage(f"base-{year}", k, make, quiet=True) if not os.environ.get("UPGRADE") else make(), open(out, "wb"))

def spot(x, u, S):
    """A station: an id that exists, or Name@lat,lon."""
    x = x.strip()
    if "@" not in x:
        if x not in S: raise SystemExit(f"No station {x}; use an id from --ids or Name@lat,lon")
        return x, S[x]
    n, p = x.split("@"); i = "new" + re.sub(r"\W", "", n.lower()); la, lo = map(float, p.split(",")); u.setdefault("stations", {})[i] = dict(name=n.strip(), lat=la, lon=lo); return i, u["stations"][i]

def spec(a):
    import net
    u = json.load(open(a.file, encoding="utf-8")) if a.file else {}; S, L = net.NET["stations"], net.NET["lines"]
    if a.remove: u["remove"] = a.remove
    for x in a.phase or []: k, p = x.split("="); u.setdefault("phase", {})[k] = int(p)
    for x in a.every or []: k, h = x.split("="); h = [float(v) for v in h.split("/")]; u.setdefault("every", {})[k] = h[0] if len(h) == 1 else dict(zip(("peak", "day", "evening", "weekend"), h))
    for x in a.extend or []:
        h, r = x.split(":", 1); l, end = h.split(); at = S[L[l]["stops"][0 if end == "start" else -1][0]]; new = []
        for y in r.split(";"): i, p = spot(y, u, S); new.append([i, round(net.KM(at, p) * 1.15, 3)]); at = p                    # tracks are about 15% longer than the straight line
        u.setdefault("extend", {})[l] = [end, new]
    for x in a.insert or []: h, r = x.split(":", 1); l, _, after = h.split(); i, _ = spot(r, u, S); u.setdefault("insert", {}).setdefault(l, []).append([i, after])
    for x in a.change or []: k, v = x.split("="); u.setdefault("change", {})[k] = float(v)
    u["year"] = a.year; return u

if __name__ == "__main__":
    if sys.argv[1:2] == ["measure"]: measure(sys.argv[2], int(sys.argv[3])); sys.exit()
    q = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for o in ("remove", "phase", "every", "extend", "insert", "change"): q.add_argument("--" + o, nargs="+")
    q.add_argument("--file"); q.add_argument("--year", type=int, default=2053); q.add_argument("--cost", nargs=2, type=float); q.add_argument("--ids", action="store_true"); q.add_argument("--json"); a = q.parse_args(); t = time.time()
    if a.ids:
        import net
        for l, v in net.NET["lines"].items(): print(l, "| sections:", ", ".join(f"{l}|{x} (phase {p})" for k, x, _, p in net.PHASES if k == l), "\n  ", ", ".join(s for s, _ in v["stops"]))
        sys.exit()
    u = spec(a); d = tempfile.mkdtemp(); json.dump(u, open(d + "/u.json", "w")); me = [sys.executable, os.path.abspath(__file__), "measure"]
    for n, e in (("base", {}), ("new", dict(UPGRADE=d + "/u.json"))):
        r = subprocess.run([*me, f"{d}/{n}", str(a.year)], env=dict(os.environ, **e), stdout=subprocess.DEVNULL)
        if r.returncode: sys.exit("The test failed.")
    b, w = (pickle.load(open(f"{d}/{n}", "rb")) for n in ("base", "new")); dt = w["trips"] - b["trips"]; f = lambda v: f"{v:,.0f}"; s = lambda v: f"{v:+,.0f}"
    print(f"{a.year}: {json.dumps(u, ensure_ascii=False)}\n\nTrips a day      {f(b['trips'])} -> {f(w['trips'])}  ({s(dt)})\nBoardings a trip {b['change']:.2f} -> {w['change']:.2f}")
    print(f"Trains at peak   {sum(b['trains'].values())} -> {sum(w['trains'].values())}\nRunning cost     {(w['run'] - b['run']) / 1e6:+.0f} m $ a year, fleet {(w['fleet'] - b['fleet']) / 1e6:+.0f} m $ a year")
    if a.cost and dt > 0: print("Building         $" + "-".join(f"{c * 1e9 * .0725 / (dt * 365):.1f}" for c in a.cost) + " per extra trip")
    print("\nline   boardings a day              busiest hour, % full     high case")
    for l in dict.fromkeys([*b["lines"], *w["lines"]]):
        x, y = b["lines"].get(l, 0), w["lines"].get(l, 0)
        if abs(y - x) < max(1000, .01 * x): continue
        z = lambda r: f"{100 * r['peak'][l][0] / r['peak'][l][1]:.0f}" if l in r["peak"] else "-"; h = lambda r: f"{100 * r['high'][l]:.0f}" if l in r["high"] else "-"
        print(f"{l:4} {f(x):>9} -> {f(y):>9} ({s(y - x):>8})   {z(b):>4} -> {z(w):>4}            {h(b):>4} -> {h(w):>4}")
    new = [k for k in u.get("stations", {})]
    if new: print("\nRiders entering a day: " + ", ".join(f"{u['stations'][k]['name']} {f(w['stations'][k])}" for k in new))
    print(f"\n{time.time() - t:.0f} seconds")
    if a.json: json.dump(dict(upgrade=u, plan=b, tested=w), open(a.json, "w"), indent=1, ensure_ascii=False)
