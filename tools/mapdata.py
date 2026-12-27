"""Entries and walking links on the street map, from the model."""
import json
from paths import WORK as W
D = json.load(open(W + "model/results/for_page.json")); p = W + "site/plan.json"; P = json.load(open(p, encoding="utf-8")); n = 0
for s, v in P["st"].items():
    if s in D["stations"] and v[3][2] != D["stations"][s][2]: v[3][2] = D["stations"][s][2]; n += 1
P["walk"] = [w[:2] for w in json.load(open(W + "model/data/network.json", encoding="utf-8"))["walk_links"]]
open(p, "w", encoding="utf-8").write(json.dumps(P, ensure_ascii=False, separators=(",", ":"))); print("entries changed", n, P["walk"])
