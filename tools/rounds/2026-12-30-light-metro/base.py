"""Starts the round: the live pages and the old results under the new name of the line, so that fill.py can match them. T6, the Ehlibeyt–Bademlik tram, becomes M10.
Reads page-*.html and mtrue (the old model); writes old-*.html and m0."""
import json, os, re, shutil, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); from paths import WORK as W
T6 = re.compile(r"(?<![A-Za-z0-9])T6(?![0-9A-Za-z])")
def after(o, k, new):                                                       # the same keys with "new" (already in o) moved to stand after k
    v = o.pop(new); r = {}
    for q, x in o.items():
        r[q] = x
        if q == k: r[new] = v
    return r
def model():
    shutil.rmtree(W + "m0", ignore_errors=True); shutil.copytree(W + "mtrue", W + "m0")
    for d in ("results", "data"):
        for f in os.listdir(W + "m0/" + d):
            p = W + f"m0/{d}/{f}"
            if f.endswith((".json", ".csv")) and "first_model" not in f and "bus_routes" not in f:
                t = open(p, encoding="utf-8").read()
                if T6.search(t): open(p, "w", encoding="utf-8").write(T6.sub("M10", t))
    p = W + "m0/data/network.json"; N = json.load(open(p, encoding="utf-8")); N["lines"] = after(N["lines"], "M9", "M10"); N["lines"]["M10"].update(cars=3, train_capacity=680); json.dump(N, open(p, "w", encoding="utf-8"), ensure_ascii=False)
def page(t):
    t = T6.sub("M10", t)                                                    # badges, tables and data; the texts are rewritten by edit.py
    a = t.index("const SEC = ["); b = t.index("\n];", a); s = t[a:b]; row = re.search(r'\n  \["M10", .*', s)[0]; s = s.replace(row, ""); m9 = re.search(r'\n  \["M9", .*', s)[0]; s = s.replace(m9, m9 + row, 1); t = t[:a] + s + t[b:]
    return t
if __name__ == "__main__":
    model()
    for l in ("en", "tr"): open(W + f"old-{l}.html", "w", encoding="utf-8").write(page(open(f"/tmp/live-{l}.html", encoding="utf-8").read()))
    print("ready")
