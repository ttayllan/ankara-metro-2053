"""What the plan means for cars and buses: car and bus trips today and in 2053, and how many buses the feeders need. Run after run.py; writes results/buses.json.

EGO's figures are its own for 2026 (see README). A feeder route serves up to 10,000 residents 1-5 km from a station; stations with fewer than 1,000 share a neighbour's."""
import json, math, os, pickle
import numpy as np
import model as M, compete as C, plan, zones, bus
from scipy.spatial import cKDTree
EGO = dict(fleet=1999, out=1594, routes=418, age=13, riders=980000, km=418000, new=540)
SPEED, REST, EVERY, SPARE = 18., 6., 8., 1.15                      # km/h with stops, minutes at the ends of a round trip, minutes between buses at peak, buses for each one in service
def main():
    a = json.load(open(os.path.join(M.HERE, "results/for_page.json"))); D = pickle.load(open(os.path.join(M.HERE, "cache/main.pkl"), "rb"))["D"]; o = dict(ego=EGO); per = zones.A["people"]
    for y, rail in ((2025, a["trips"][0]), (2053, a["trips"][6])):
        d = D[y]["modes"]; drive = float(D[y]["bycar"][0]); n = d["residents"]
        o[str(y)] = dict(residents=n, trips=d["rail"] + d["car"] + d["bus"] + d["servis"], rail=rail, would_drive=drive, car=d["car"], car_without=d["car"] + rail * drive, bus=d["bus"] + d["servis"], cars=n * C.A["growth"][y], car_km=sum(map(sum, d["car_km"])), to_rail=d["bus_in"], from_rail=d["bus_out"], parkride=d["parkride"])
    A, B = o["2025"], o["2053"]; o["change"] = {k: B[k] / A[k] - 1 for k in ("cars", "car", "bus", "residents", "car_km")}; o["change"]["car_without"] = B["car_without"] / A["car"] - 1
    op = M.opened(M.PHASES, M.YEARS.index(2053)); xy, res, *_ = M.landuse(2053); s = np.where(op)[0]; q, j = cKDTree(M.XY[s]).query(xy); k = (q > M.P["walk_km"]) & (q <= M.P["feeder_km"]); F = np.bincount(j[k], res[k], len(s)); r = 0; fleet = 0.
    for i in np.where(F > 1000)[0]:
        z = k & (j == i); L = 1.3 * float(np.average(q[z], weights=res[z]) + np.sqrt(np.cov(q[z], aweights=res[z]) if z.sum() > 1 else 0)); n = math.ceil(F[i] / 10000); r += n; fleet += n * max(1, math.ceil((2 * L / SPEED * 60 + REST) / EVERY))
    import run, simulate as S; r_ = run.saved(); sv = S.Service(M.PHASES, 2053); o["reform"] = float(r_.trips(2053, sv, passes=1)[1].sum() - r_.trips(2053, sv, passes=1, reform=0., parallel=0.)[1].sum())
    S_, R = bus.routes(); gone = bus.replaced(R, S_ * [bus.KX, bus.KY], M.XY[op]); n = {}
    for (i, _, _, f), g in zip(R, gone):
        if not i.endswith("R"): n[i] = (bool(g), float(f @ [6, 9]))
    o["routes"] = dict(all=len(n), replaced=sum(g for g, _ in n.values()), departures=sum(v for _, v in n.values()), gone=sum(v for g, v in n.values() if g))
    o["feeder"] = dict(residents=float(F.sum()), routes=r, out=fleet, fleet=round(fleet * SPARE), every=EVERY); json.dump(o, open(os.path.join(M.HERE, "results/buses.json"), "w"), indent=1); print(json.dumps(o, indent=1))
if __name__ == "__main__": main()
