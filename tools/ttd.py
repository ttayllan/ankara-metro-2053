"""The page's timetable data for 2053, from the model's trains. python3 ttd.py MODEL_DIR -> json on stdout"""
import json, os, sys
sys.path.insert(0, sys.argv[1]); os.chdir(sys.argv[1])
import model as M, simulate as S, night
sv = S.Service(M.PHASES, 2053); nt = night.Night(sv); ORDER = "A M1 M2 M3 AX M4 M5 M6 M7 R M8 M9 B1 T1 T2 T3 T4 T5 T6 T7 T8 T9 T10 T11 T12 T13 T14 F1 TF2 TF3 TF4".split()
q = lambda v: int(round(float(v) * 10 + 1e-7)); out = {}
days = dict(wd=sv.trains["weekday"], we=sv.trains["weekend"], fs=nt.new["fs"], wk=nt.new["wk"])
for l in ORDER:
    P, L, D = [], [], {}
    for d, T in days.items():
        run = {}
        for p, t in sorted((x for x in T if x[0]["show"] == l), key=lambda x: x[1]):
            k = (p["dir"], tuple(p["stops"]), tuple(map(q, p["arr"])), tuple(map(q, p["dep"]))); run.setdefault(k, []).append(q(t))
        D[d] = {}
        for k, st in run.items():
            if k not in P: P.append(k)
            if list(k[1]) not in L: L.append(list(k[1]))
            e = [st[0]]
            for a, b in zip(st, st[1:]):
                if len(e) > 1 and e[-2] == b - a: e[-1] += 1
                else: e += [b - a, 1]
            D[d][str(P.index(k))] = e
    out[l] = dict(l=L, p=[dict(r=r, s=L.index(list(s)), a=list(a), d=list(d)) for r, s, a, d in P], **D)
json.dump(out, sys.stdout, ensure_ascii=False, separators=(",", ":"))
