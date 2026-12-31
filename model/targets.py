"""What it would take to carry more people in 2053: policies on their own and together, against the plan. Run after run.py; writes results/targets.json.

python3 targets.py            all of them, about a minute each
python3 targets.py fares25    only the named ones"""
import json, os, sys
import model as M, net, plan, zones as Z, simulate as S, run
CASES = dict(plan={}, fares25=dict(fare=.75), fares50=dict(fare=.5), parking2=dict(parking=2.), parking3=dict(parking=3.), cars_level=dict(cars=1.), homes50=dict(_near=(.5, .25)), near50=dict(_near=(.5, .5)), near75=dict(_near=(.75, .75)), trains33=dict(_slow=.75), changes3=dict(_changes=3.),
             drive=dict(parking=2., cars=1.), drive_fares=dict(parking=2., cars=1., fare=.75), drive_fares_near=dict(parking=2., cars=1., fare=.75, _near=(.5, .5)), charge_fares=dict(parking=2., fare=.75),
             cars70=dict(cars=.7), parking4=dict(parking=4.), strongest=dict(parking=4., cars=.7, fare=.5, _near=(.75, .75), _slow=.75), strong_no_trains=dict(parking=4., cars=.7, fare=.5),
             everything=dict(parking=2., cars=1., fare=.75, _near=(.5, .5), _slow=.75), low_react=dict(fit="time_low", parking=2., cars=1., fare=.75, _near=(.5, .5), _slow=.75))
def main(names):
    f = os.path.join(M.HERE, "results/targets.json"); m = run.saved(); st = m.state(2053); keep = plan.stage; P0 = (M.P["near_growth"], M.P["near_jobs"])
    plan.stage = lambda n, k, make, quiet=False: make()                          # not saved: the keys do not know about these changes
    for n in names:
        v = dict(CASES[n]); near = v.pop("_near", P0); slow = v.pop("_slow", 1.); ch = v.pop("_changes", None); M.P["near_growth"], M.P["near_jobs"] = near; M._near.clear(); plan._city.clear(); m.was = {}; m._acc = (None,)
        if ch is not None: q = dict(net.QUICK); [net.QUICK.__setitem__(s, ch) for s in M.SID]
        sv = S.Service(M.PHASES, 2053, slow=slow); _, Q, parts = m.trips(2053, sv, passes=4, **v); o = m.last["zone"].sum(0); R = json.load(open(f)) if os.path.exists(f) else {}
        R[n] = dict(trips=float(Q.sum()), car=float(o[2]), bus=float(o[3]), car_km=float(m.last["km"].sum() / Z.A["people"])); json.dump(R, open(f, "w"), indent=1); print(f"{n:20} {Q.sum():12,.0f}  car {o[2]:12,.0f}  bus {o[3]:10,.0f}", flush=True)
        if ch is not None: net.QUICK.clear(); net.QUICK.update(q)
if __name__ == "__main__": main(sys.argv[1:] or CASES)
