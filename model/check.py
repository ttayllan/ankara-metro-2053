"""Checks a day's trains: smallest gap between trains on the same track at every station, and meets on the single track to Elmadağ."""
import sys, collections
import timetable as TB, model as M
TRACK = dict(AX="M3")
def gaps(T, least=1.3):
    dep = {}
    for p, t in T:
        l = p["show"]
        if l[:2] == "TF": continue
        for g in ({"R": ("M5", "M7")}.get(l) or (TRACK.get(l, l),)):
            for a, b, d in zip(p["stops"], p["stops"][1:], p["dep"]): dep.setdefault((g, a, b), []).append((t + d, l, p.get("service", "")))
    bad = collections.Counter(); ex = {}
    for k, v in dep.items():
        v.sort()
        for x, y in zip(v, v[1:]):
            if y[0] - x[0] < least: key = (k[0], x[1:], y[1:]); bad[key] += 1; ex.setdefault(key, (k, round(x[0], 1), round(y[0], 1)))
    return bad, ex
def meets(T):
    seg = [("kayas", "gokceyurt"), ("gokceyurt", "lalahan"), ("lalahan", "hasanoglan"), ("hasanoglan", "elmadag")]; n = 0; tot = 0; out = []
    for a, b in seg:
        E, W = [], []
        for p, t in T:
            if p["show"] == "B1" and a in p["stops"] and b in p["stops"]:
                i, j = p["stops"].index(a), p["stops"].index(b); (E if i < j else W).append((t + p["dep"][min(i, j)], t + p["arr"][max(i, j)]))
        for x in E:
            for y in W:
                if x[0] < y[1] and y[0] < x[1]: out.append((a, b, round(x[0]), round(y[0])))
    return out
if __name__ == "__main__":
    import night
    for y, ph in ((2032, 1), (2038, 2), (2046, 3), (2053, 4)):
        D = TB.trains(TB.PHASES, y, ph, "weekday"); o = __import__("json").load(open("data/night_offsets.json"))
        for k in ("fs", "wk"):
            T, N = night.trains(TB.PHASES, y, ph, k, o["ring"], o["express"], D); b, ex = gaps(sorted(T + [(p, t + 1440) for p, t in D if t < 500], key=lambda x: x[1])); print(y, "night", k, len(N), "too close:", sum(b.values()), [(x, ex[x]) for x in b][:6])
    for y, ph in ((2032, 1), (2038, 2), (2046, 3), (2053, 4)):
        for d in ("weekday", "weekend"):
            T = TB.trains(TB.PHASES, y, ph, d); b, ex = gaps(T); print(y, d, len(T), "too close:", sum(b.values()), {str(k): (v, ex[k]) for k, v in b.most_common(6)}, "meets:", meets(T))
