"""Puts the redrawn lines, the stations' places and the new lengths into the working folder: model/data and site/plan.json. Run apply.py first."""
import json
from apply import *
X = json.load(open(W + "new_lines.json")); N = json.load(open(REPO + "model/data/network.json", encoding="utf-8")); S = N["stations"]
OPEN = set("kizilay gar akkopru batikent kuyubasi sehitler koru umitkoy eryaman demirb devletmh dikimevi".split()); far = []
S["forum6"] = {"name": "Ankara Forum"}; S["dikmenvadisi"]["name"] = "Dikmen Vadisi"; S["cetinemec"]["name"] = "Çetin Emeç"; S["hastane7"]["name"] = "Hastaneler"
for (l, s), p in POS.items():
    if s in OPEN: continue
    la, lo = ll(p); d = D(xy((S[s]["lat"], S[s]["lon"])), p) if "lat" in S[s] else 0; far.append((round(d, 2), S[s]["name"])); S[s]["lat"], S[s]["lon"] = round(float(la), 5), round(float(lo), 5)
gap = lambda l, a, b: next((abs(k1 - k0) for (s0, k0), (s1, k1) in zip(L[l]["stops"], L[l]["stops"][1:]) if {s0, s1} == {a, b}), None)
for l, v in N["lines"].items():
    ids = order[l]; k = 0.; st = [[ids[0], 0.]]
    for a, b in zip(ids, ids[1:]):
        if l == "AX": i, j = order["M3"].index(a), order["M3"].index(b); d = sum(length(NEW["M3", x, y]) for x, y in zip(order["M3"][i:j], order["M3"][i + 1:j + 1]))
        else: g, _, new = edge(l, a, b); d = length(g) if new else gap(l, a, b)
        k += d; st.append([b, round(float(k), 3)])
    o = v["stops"][-1][1]; v["stops"] = st
    if abs(o - k) > .004: print(l, round(o, 2), "->", round(k, 2))
N["walk_links"] = [w for w in N["walk_links"] if w[0] != "etlik"] + [["etlik", "etlikt", 9], ["forum", "forum6", 12]]; N["lines"]["M3"]["turn_s"] = {"esenboga": 90}
used = {s for v in N["lines"].values() for s, _ in v["stops"]}; gone = set(S) - used; assert gone == {"baraj3"}, gone      # Baraj was dropped: on the official route it added almost no trips
for s in gone: del S[s]
json.dump(N, open(W + "model/data/network.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
p = open(REPO + "model/data/phases.csv", encoding="utf-8").read(); p = p.replace("M6,gar,forum,2", "M6,gar,forum6,2").replace("M6,forum,karakaya7,4", "M6,forum6,karakaya7,4").replace("T4,etimesgut,ahimesut,2", "T4,etimesgut,ahielvan,2").replace("T4,ahimesut,torekent,2", "T4,ahielvan,torekent,2"); open(W + "model/data/phases.csv", "w", encoding="utf-8").write(p)
P = json.load(open(REPO + "map/plan.json", encoding="utf-8")); P["lines"] = X["lines"]
q = lambda s: [round((S[s]["lon"] - 31.9) / 2e-5), round((S[s]["lat"] - 39.4) / 2e-5)]
P["st"]["forum6"] = ["Ankara Forum", "", q("forum6"), [0, 0, 0]]
P["st"]["hasanoglan"][1] = ""                                                              # an existing halt, not a name of this plan
for s in gone: del P["st"][s]
for s in ("dikmenvadisi", "cetinemec", "hastane7"): P["st"][s][0] = S[s]["name"]
for l, s in POS:
    if s not in OPEN: P["st"][s][2] = q(s)
for m in P["meta"]:
    m["n"] = [x.replace("Ayrancı", "Dikmen Vadisi").replace("Ovacık – Forum – Bağlum", "Ovacık – Ankara Forum – Bağlum").replace("Etimesgut – Ahimesut – Elvankent", "Etimesgut – Elvan – Elvankent") for x in m["n"]]
json.dump(P, open(W + "site/plan.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(sorted(set(far))[::-1][:30]); print("map stations without coordinates in the model:", [s for s in P["st"] if s not in S][:9], "| gone", [s for s in P["st"] if s not in used])
