"""Residents, entries, park-and-ride spaces and walking links on the street map, from the model."""
import json
from paths import WORK as W
POLATLI = "sazpinari turkobasi malikoy temelli poyraz yenidogan polatli".split()                          # these stations have their own count of residents
D = json.load(open(W + "model/results/for_page.json")); p = W + "site/plan.json"; P = json.load(open(p, encoding="utf-8")); n = 0
for s, v in P["st"].items():
    if s not in D["stations"]: continue
    r = D["stations"][s]; new = [*(v[3][:2] if s in POLATLI else r[:2]), r[2]]; n += new != v[3]; v[3] = new
P["walk"] = [w[:2] for w in json.load(open(W + "model/data/network.json", encoding="utf-8"))["walk_links"]]
P["park"] = {k: [v["spaces"], v["year"]] for k, v in D["parkride"].items()}
open(p, "w", encoding="utf-8").write(json.dumps(P, ensure_ascii=False, separators=(",", ":"))); print("stations changed", n, P["walk"])
