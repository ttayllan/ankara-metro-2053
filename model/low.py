"""2053 with growth held to the official forecast (growth_low.csv) against the plan's forecast: trips a day and boardings by line. Run after run.py main."""
import json, os, subprocess, sys
import model as M
from stages import stage, key, CORE, LAND
import net
if len(sys.argv) > 1:
    import run, simulate as S, plan
    import pickle; m = run.saved(); sv = S.Service(M.PHASES, 2053); s, Q, _ = m.trips(2053, sv, start=run.take("state53.pkl"), passes=3); json.dump(dict(trips=float(Q.sum()), lines={k: float(v) for k, v in plan.by_line(sv, sv.load(Q)).items()}), open(sys.argv[1], "w"))
else:
    o = {}
    for k in ("growth", "growth_low"):
        def make(): f = os.path.join(M.HERE, "cache", f"low_{k}.json"); subprocess.run([sys.executable, __file__, f], env=dict(os.environ, GROWTH=k + ".csv"), check=True); return json.load(open(f))
        o[k] = stage(f"low-{k}", key(k, net.open_in(2053), code=CORE + ("timetable.py", "low.py"), data=LAND), make)
    F = json.load(open(os.path.join(M.HERE, "results", "for_page.json"))); a, b = o["growth"], o["growth_low"]; d = sorted((b["lines"][l] / a["lines"][l] - 1, l) for l in a["lines"] if l[0] == "T" and l[:2] != "TF")[:4]
    print(a["trips"], b["trips"], {l: round(100 * (b["lines"][l] / v - 1), 1) for l, v in a["lines"].items()})
    json.dump(dict(trips=F["trips"][6] + b["trips"] - a["trips"], lines=b["lines"], worst_en=", ".join(f"{l} {-100 * v:.0f}%" for v, l in d), worst_tr=", ".join(f"{l} %{-100 * v:.0f}" for v, l in d)), open(os.path.join(M.HERE, "results", "low_growth.json"), "w"))
