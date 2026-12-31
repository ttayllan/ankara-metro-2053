"""The plan against no plan: 2053 with today's rail, buses and parking and no restraint on driving, and what fewer cars near stations and the restraint each bring. Run after run.py; writes results/noplan.json."""
import json, os
import numpy as np
import model as M, plan, zones as Z, simulate as S, run, compete as C
GAIN = {}
def look(m, Q, y=2053, name=None, cars=None):
    o, st = m.last, m.end; v = o["zone"].sum(0); w = Z.rush_share(); c = plan.city(y, cars); GAIN[name] = o["comp"], c
    return dict(owned=float((c.pop * -np.log(1 - np.minimum(c.own[4], .999)) / 2.9).sum()), rail=float(Q.sum()), car=float(v[2]), bus=float(v[3]), residents=float(c.pop.sum()), car_km=float(o["km"].sum() / Z.A["people"]), rush_km=(o["km"][0] / Z.A["people"]).tolist(), minutes=st.m.tolist(), cars=float((c.own[4] * c.pop).sum() / c.pop.sum()))
def main():
    global M_BETA
    m = run.saved(); m.use(); M_BETA = plan.C.BETA[:]; sv = S.Service(M.PHASES, 2053); o = dict(plan=look(m, m.trips(2053, sv, passes=2)[1], name="plan")); st = m.state(2053); o["no_restraint"] = look(m, m.trips(2053, sv, passes=4, restraint=0.)[1], name="no_restraint")
    o["no_feeding"] = look(m, m.trips(2053, sv, passes=4, restraint=0., parallel=0.)[1], name="no_feeding")                    # the dolmuş and buses left beside rail run on to the centre as today
    o["same_cars"] = look(m, m.trips(2053, sv, passes=4, cars=C.A["growth"][2053])[1], cars=C.A["growth"][2053])                                # no limit on car ownership
    f = Z.A["fewer"]; Z.A["fewer"] = 0.; plan._city.clear(); m.was = {}; keep = plan.stage; plan.stage = lambda n, k, make, quiet=False: make()                          # not saved: the key does not know about this change
    start = m.states[2025]; o["no_plan"] = look(m, m.trips(2053, m.sv25, start=start, passes=8, feeder="today", cars=C.A["growth"][2053])[1], name="no_plan", cars=C.A["growth"][2053]); Z.A["fewer"] = f; plan._city.clear(); m.was = {}; plan.stage = keep
    o["today"] = look(m, m.trips(2025, m.sv25, passes=1)[1], 2025); 
    for k in ("plan", "no_restraint", "no_feeding"):                                                    # what getting about costs less than without the plan: weighted minutes a trip, and million hours a year
        (u, c), (v, _) = GAIN[k], GAIN["no_plan"]; g = np.log(np.maximum(u, 1e-300) / np.maximum(v, 1e-300)) / np.array(M_BETA)[:, None, None]; w = np.stack([c.O * c.own, c.O * (1 - c.own)], 2); ok = (u > 0) & (v > 0); o[k]["gain"] = float((g * w)[ok].sum() / w[ok].sum()); o[k]["hours"] = float((g * w)[ok].sum() * 365 / 60 / 1e6)
    for k, v in o.items(): print(k, {x: round(y, 3) if y < 10 else round(y) for x, y in v.items() if isinstance(y, float)}, "minutes a km, rush", np.round(v["minutes"][0][:6], 2))
    xy, res = M.landuse(2053)[:2]; from scipy.spatial import cKDTree; d = cKDTree(M.XY[M.opened(M.PHASES, 4)]).query(xy)[0]; o["reach12"] = float(res[d <= 1.2].sum()); o["free"] = plan.C.fit()[1][:6].tolist()
    json.dump(o, open(os.path.join(M.HERE, "results/noplan.json"), "w"), indent=1)
if __name__ == "__main__": main()
