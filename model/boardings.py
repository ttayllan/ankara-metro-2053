"""Boardings by line and station on an average day in 2053, nights included: results/boardings.csv and boardings.json. Run it after run.py.

A rider boards once at the start and once more at every change, so a line's stations add up to the line's boardings, and all lines to all boardings."""
import csv, json, os
import numpy as np
import model as M, simulate as S, night, run
from model import IX, NET

def main(y=2053):
    m = run.saved(); sv = S.Service(M.PHASES, y); Q = m.trips(y, sv)[1]; B = {}
    def add(trains, con, r, w):
        for k, (p, t) in enumerate(trains):
            a = con["row"][k]
            for q, s in enumerate(p["stops"][:-1]):
                v = float(r["board"][a + q])
                if v: B[p["show"], s] = B.get((p["show"], s), 0.) + w * v
    for d in ("weekday", "weekend"): add(sv.trains[d], sv.con[d], sv.load(Q, d, 1.), S.SHARE[d])
    n = night.Night(sv); daily = {}                                                            # the nights as in night.Night.riders: riders until 01:00 are already in the day's counts
    for (l, s), v in B.items(): daily[l] = daily.get(l, 0) + v
    G = n.general(Q, daily); late = np.where(n.t0 < 1500, n.when, 0); FS, WK = night.FS / 365, night.WK / 365
    for kind, flows, w in (("fs", [(n.when, G)], FS), ("wk", [(late * night.A["late"], G)], -FS), ("fs", n.special(Q, "fs"), FS), ("wk", n.special(Q, "wk"), WK)): add(n.all[kind], n.con[kind], n.load(kind, flows), w)
    P = json.load(open(os.path.join(run.OUT, "for_page.json"), encoding="utf-8")); out = {l: {} for l in P["order"]}
    for l, v in NET["lines"].items():
        o = out[{"B1K": "B1", "B1P": "B1"}.get(l, l)]
        for s, _ in v["stops"]: o.setdefault(s, max(0, round(B.get(({"B1K": "B1", "B1P": "B1"}.get(l, l), s), 0.))))
    for l, v in out.items():
        a, b = sum(v.values()) / 1000, P["rows"][l][6]
        if abs(a - b) > .1 + .0005 * b: raise SystemExit(f"{l}: its stations add up to {a:.1f} thousand boardings, the line has {b}")
    json.dump(out, open(os.path.join(run.OUT, "boardings.json"), "w"), separators=(",", ":"))
    with open(os.path.join(run.OUT, "boardings.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["line", "station", "name", "boardings_a_day_2053"]); w.writerows([l, s, NET["stations"][s]["name"], v] for l, o in out.items() for s, v in o.items())
    print("boardings a day", sum(sum(v.values()) for v in out.values()), "| largest gap to a line's total:", max((round(abs(sum(v.values()) / 1000 - P["rows"][l][6]), 2), l) for l, v in out.items()), "thousand")
if __name__ == "__main__": main()
