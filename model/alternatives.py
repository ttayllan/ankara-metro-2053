"""Tests of other choices against the plan, each on its own with upgrade.py: trips a day in 2053 more or less than the plan. Results in results/alternatives.json.

python3 alternatives.py              all of them, about half a minute each
python3 alternatives.py m9_baspinar  only the named ones"""
import json, os, pickle, subprocess, sys, tempfile
import net
L = net.NET["lines"]
def without(*w):                                        # the plan without these stops: (line, station), the track unchanged
    v = {}
    for l, s in w: v[l] = dict(stops=[x for x in L[l]["stops"] if x[0] != s])
    return v
def without3(l, *s): return {l: dict(stops=[x for x in L[l]["stops"] if x[0] not in s])}
def start(l, s): k0 = dict(L[l]["stops"])[s]; return [[x, round(k - k0, 3)] for x, k in L[l]["stops"] if k >= k0]
def phase(l): return next(p for q, a, b, p in net.PHASES if q == l)
m9 = L["M9"]["stops"]; i = [x for x, _ in m9].index("dogantepe9")
TESTS = dict(m9_baspinar=dict(lines=dict(M9=dict(stops=m9[:i + 1] + [["baspinar9", round(m9[i][1] + 1.03 * net.KM(net.NET["stations"]["dogantepe9"], net.NET["stations"]["baspinar9"]), 3)]], phase=phase("M9")))),          # M9 ends at Başpınar instead of Karapürçek
             t11_goksu=dict(lines=dict(T11=dict(stops=start("T11", "goksu5")))),                                                                  # T11 turns back at Göksu instead of Susuz
             m1_town=dict(remove=["T10"], extend=dict(M1=["end", [["ekim29", 1.772], ["fevzicakmak", 1.883]]])),                                  # M1 on through Yenikent instead of the T10 loop
             m5_fatih=dict(extend=dict(M5=["start", [["fatih", 4.139]]])),                                                                        # M5 on to M1 at Fatih
             no_pursaklar_kuzey=dict(lines=without(("M3", "pursakk")), passing=["hastane7", "kuyubasi", "baraj3", "saray3"]), no_pinarbasi=dict(lines=without(("T11", "pinarbasi11"))),                 # without single stops
             no_satikadin=dict(lines=without(("B1K", "satikadin"))), no_peyami_safa=dict(lines=without(("M5", "peyami5"), ("R", "peyami5"))),
             no_baraj=dict(lines=without(("M3", "baraj3")), passing=["hastane7", "kuyubasi", "pursakg", "saray3"]), no_saray=dict(lines=without(("M3", "saray3")), passing=["siteler", "kuzeyankara", "pursakg", "fuar"]), no_m3_two=dict(lines=without3("M3", "baraj3", "saray3"), passing=["demirb", "gunesevler9", "pursakk", "saraykoy"]),      # M3 without its two added stops, each time with the passing tracks that suit it best
             no_tf2=dict(remove=["TF2"]), no_tf3=dict(remove=["TF3"]), no_tf4=dict(remove=["TF4"]), no_new_gondolas=dict(remove=["TF2", "TF3", "TF4"]),     # without the hill gondolas
             no_walk_links=dict(unlink=["maltepe", "kurtulusa"]),                                                                                # Ankaray without its walking links to Gar and Kurtuluş
             changes_5=dict(change=dict.fromkeys(net.QUICK, 5.)))                                                                                 # five minutes for every change, as at other stations
if __name__ == "__main__":
    f = os.path.join(net.HERE, "results", "alternatives.json"); R = json.load(open(f)) if os.path.exists(f) and sys.argv[1:] else {}; d = tempfile.mkdtemp(); me = [sys.executable, os.path.join(net.HERE, "upgrade.py"), "measure"]
    subprocess.run([*me, d + "/base", "2053"], check=True, stdout=subprocess.DEVNULL); b = pickle.load(open(d + "/base", "rb"))["trips"]
    for n in sys.argv[1:] or TESTS:
        u = dict(TESTS[n], year=2053)
        for l, v in u.get("lines", {}).items(): v.setdefault("phase", phase(l))
        json.dump(u, open(d + "/u.json", "w")); subprocess.run([*me, d + "/new", "2053"], env=dict(os.environ, UPGRADE=d + "/u.json"), check=True, stdout=subprocess.DEVNULL)
        R[n] = pickle.load(open(d + "/new", "rb"))["trips"] - b; print(f"{n:20} {R[n]:+,.0f}", flush=True); json.dump(R, open(f, "w"), indent=1)
