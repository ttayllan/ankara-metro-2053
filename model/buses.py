"""What the plan means for cars and buses: car and bus trips today and in 2053, and how many buses the feeders need. Run after run.py; writes results/buses.json.

EGO's figures are its own for 2026 (see README). A feeder route serves up to 10,000 residents 1-5 km from a station; stations with fewer than 1,000 share a neighbour's."""
import json, math, os, pickle
import numpy as np
import model as M, compete as C, plan
from scipy.spatial import cKDTree
EGO = dict(fleet=1999, out=1594, routes=418, age=13, riders=980000, km=418000, new=540)
SPEED, REST, EVERY, SPARE = 18., 6., 8., 1.15                      # km/h with stops, minutes at the ends of a round trip, minutes between buses at peak, buses for each one in service
def city(y):
    """Shares of car and bus among the motorised trips of all residents if there were no rail, and the residents."""
    xy, res, jx, opp, dn = M.landuse(y); gx, cell = C.grid(y, xy, jx, opp); gw = np.bincount(cell, opp, len(gx)); own = C.owners(y, M.CD, M.CXY, M.CR, xy, M.P["housing"])
    i = np.floor(xy - xy.min(0)).astype(int); u, h = np.unique(i[:, 0] * 10000 + i[:, 1], return_inverse=True); hw = np.bincount(h, res, len(u)); k = hw > 0; hx = (xy.min(0) + np.stack([u // 10000, u % 10000], 1) + .5)[k]
    ow = (np.bincount(h, res * own, len(u))[k] / hw[k])[:, None]; hw = hw[k]; d, km = C.between(("bus table", y), hx, gx); _, sc, sb, cost = C.choice(np.full_like(d, 1e4), d + C.A["start"] + C.park(0.) + 1., C.bus(km), ow)
    p = np.exp(-C.A["beta"] * cost) * gw; p /= p.sum(1, keepdims=True); w = hw / hw.sum(); return float(w @ (p * sc).sum(1)), float(w @ (p * sb).sum(1)), float(hw.sum())
def main():
    m = plan.Plan(); m.use(C.A["theta"]); a = json.load(open(os.path.join(M.HERE, "results/for_page.json"))); D = pickle.load(open(os.path.join(M.HERE, "cache/main.pkl"), "rb"))["D"]; o = dict(ego=EGO)
    for y, rail in ((2025, a["trips"][0]), (2053, a["trips"][6])):
        c, b, n = city(y); d = D[y]; drive = float((d["raw"] * d["bycar"]).sum() / d["raw"].sum()); t = n * C.A["trips"]
        o[str(y)] = dict(residents=n, trips=t, rail=rail, would_drive=drive, car=c * t - rail * drive, car_without=c * t, bus=b * t - rail * (1 - drive), cars=n * C.A["growth"][y])
    A, B = o["2025"], o["2053"]; o["change"] = {k: B[k] / A[k] - 1 for k in ("cars", "car", "bus", "residents")}; o["change"]["car_without"] = B["car_without"] / A["car"] - 1
    op = M.opened(M.PHASES, M.YEARS.index(2053)); xy, res, *_ = M.landuse(2053); s = np.where(op)[0]; q, j = cKDTree(M.XY[s]).query(xy); k = (q > M.P["walk_km"]) & (q <= M.P["feeder_km"]); F = np.bincount(j[k], res[k], len(s)); r = 0; fleet = 0.
    for i in np.where(F > 1000)[0]:
        z = k & (j == i); L = 1.3 * float(np.average(q[z], weights=res[z]) + np.sqrt(np.cov(q[z], aweights=res[z]) if z.sum() > 1 else 0)); n = math.ceil(F[i] / 10000); r += n; fleet += n * max(1, math.ceil((2 * L / SPEED * 60 + REST) / EVERY))
    import run, simulate as S; r_ = run.saved(); sv = S.Service(M.PHASES, 2053); o["reform"] = float(r_.trips(2053, sv)[1].sum() - r_.trips(2053, sv, parallel=0.)[1].sum())
    o["feeder"] = dict(residents=float(F.sum()), routes=r, out=fleet, fleet=round(fleet * SPARE), every=EVERY); json.dump(o, open(os.path.join(M.HERE, "results/buses.json"), "w"), indent=1); print(json.dumps(o, indent=1))
if __name__ == "__main__": main()
