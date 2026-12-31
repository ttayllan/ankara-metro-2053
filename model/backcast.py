"""Tests against the past: what the model gives for two openings on today's city, against EGO's riders, for three strengths of people's reaction to time. Writes results/backcast.json.

2014  M1 went on from Kızılay to Koru and from Batıkent to Törekent (EGO's M2 and M3)
2023  the Keçiören line went on from AKM to Kızılay"""
import json, os
import numpy as np
import model as M, net, plan, simulate as S, run
OLD = [p for p in net.PHASES if p[3] == 0]
def cut(**w):                                                      # today's network with some lines shorter or gone
    o = []
    for l, a, b, p in net.PHASES:
        if p == 0 and l in w:
            if w[l]: o.append((l, *w[l], 0))
        elif p == 0: o.append((l, a, b, p))
    return o + [x for x in net.PHASES if x[3] > 0]
NETS = dict(today=cut(), to_akm=cut(M2=("akm", "sehitler")), y2017=cut(M2=("akm", "sehitler"), B1=None), y2016=cut(M2=None, B1=None), y2013=cut(M1=("batikent", "kizilay"), M2=None, B1=None))
KEC = ["sehitler", "dutluk", "kuyubasi", "mecidiye", "belediye", "meteoroloji", "diskapi", "aski"]
if __name__ == "__main__":
    m = run.saved(); R = {}
    for fit in ("base", "time_low", "time_high"):
        for n, ph in NETS.items():
            sv = S.Service(ph, 2025); st = m.c["state"].copy(); st.load = {}; _, Q, _ = m.trips(2025, sv, start=st, passes=3, fit=fit); q = np.asarray(Q); e = (q.sum(0) + q.sum(1)) / 2
            R[f"{fit}|{n}"] = dict(trips=float(q.sum()), kec=float(e[[M.IX[s] for s in KEC]].sum())); print(fit, n, {k: round(v) for k, v in R[f"{fit}|{n}"].items()}, flush=True)
        g = lambda a, b, k="trips": R[f"{fit}|{a}"][k] / R[f"{fit}|{b}"][k]
        print(fit, "2014 opening x%.2f   Keçiören stations, line on to Kızılay x%.2f   Keçiören opening x%.3f" % (g("y2016", "y2013"), g("today", "to_akm", "kec"), g("y2017", "y2016")), flush=True)
    json.dump(R, open(os.path.join(M.HERE, "results/backcast.json"), "w"), indent=1)
