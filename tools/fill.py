"""Puts the model's results into the plan pages: en1.html and tr1.html -> page-en.html and page-tr.html. Every block is first rebuilt from the old results and has to match the page before the new one goes in."""
import csv, json, os, re, subprocess, sys
from paths import WORK as W
ORDER = "A M1 M2 M3 AX M4 M5 M6 M7 R M8 M9 M10 B1 T1 T2 T3 T4 T5 T6 T7 T8 T9 T10 T11 T12 T13 F1 TF1 TF4 TF2 TF3".split(); CAB = ("TF1", "TF4", "TF2", "TF3"); YEARS = ("2032", "2038", "2046", "2053")
KMS = 'import json, net; print(json.dumps({str(y): sum(p[-1][1] - p[0][1] for l in net.NET["lines"] if l not in ("AX", "R", "B1P") for p in net.pieces(net.PHASES, k, l)) for k, y in enumerate(net.YEARS)}))'          # km of track with trains, each once, without the Polatlı branch
def load(d):
    o = json.load(open(d + "/results/for_page.json", encoding="utf-8")); o["alt"] = json.load(open(d + "/results/alternatives.json")); o["buses"] = json.load(open(d + "/results/buses.json")); o["lowg"] = json.load(open(d + "/results/low_growth.json")); o["TT"] = json.load(open(d + "/data/timetable.json"))
    o["st"] = {r["station"]: r for r in csv.DictReader(open(d + "/results/stations.csv", encoding="utf-8"))}; o["net"] = json.load(open(d + "/data/network.json", encoding="utf-8")); f = d + "/results/boardings.json"; o["brd"] = json.load(open(f)) if os.path.exists(f) else None; f = d + "/results/noplan.json"
    if os.path.exists(d + "/results/backcast.json"): o["backcast"] = json.load(open(d + "/results/backcast.json")); o["km"] = json.loads(subprocess.run([sys.executable, "-c", KMS], cwd=d, check=True, capture_output=True, text=True).stdout)
    if os.path.exists(f): o["np"] = json.load(open(f)); o["free"] = o["np"]["free"]; o["reach12"] = o["np"]["reach12"] / 1e6 + .08                                  # and the Polatlı branch
    return o
J = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
class N:
    """Numbers as each page writes them."""
    def __init__(s, lang): s.tr = lang == "tr"
    def sw(s, t): return t.translate(str.maketrans(",.", ".,")) if s.tr else t
    def i(s, v): return s.sw(f"{round(v):,}")
    def f(s, v, d=1): return s.sw(f"{v:,.{d}f}")
    def g(s, v): return s.sw(f"{v:g}")
    def half(s, h): return s.g(h / 2 if h / 2 * 100 % 1 < 1e-9 else round(h / 2, 1))                                  # minutes between trains where two lines share a track
    def pp(s, a, b): return f"%{a}–{b}" if s.tr else f"{a}–{b}%"
    def p(s, a): return f"%{a}" if s.tr else f"{a}%"
def span(t, a, b, after=0): i = t.index(a, after) + len(a); return i, t.index(b, i)
def full(D, l):                                                      # the busiest hour against the capacity the page gives
    v = D["peak"][l]; c = v["capacity"]; return int(100 * v["load"] / c + .5), int(100 * v["high"] / c + .5)

def swap(t, pairs):
    """All replacements in one pass, longest first, so that none touches the result of another."""
    m = {}
    for a, b in pairs:
        if a in m and m[a] != b: raise SystemExit(f"two new values for {a!r}: {m[a]!r}, {b!r}")
        m[a] = b
    miss = [a for a in m if a not in t]
    if miss: raise SystemExit("not on the page: " + " | ".join(miss))
    if not m: return t
    rx = re.compile("|".join((r"(?<![\d.,])" if a[0].isdigit() else "") + re.escape(a) + (r"(?!\d|[.,]\d)" if a[-1].isdigit() else "") for a in sorted(m, key=len, reverse=True))); return rx.sub(lambda x: m[x.group(0)], t)
def cells(row): return re.findall(r"<td[^>]*>.*?</td>", row, re.S)
def rows(t, start, f):
    """Runs f over the table rows of the first <tbody> after start: f(label, cells) returns new cells or None."""
    a, b = span(t, "<tbody>", "</tbody>", t.index(start)); out = []
    for r in re.findall(r"<tr.*?</tr>", t[a:b], re.S):
        c = cells(r); n = f(re.sub(r"<[^>]+>", "", c[0]), c[:]); out.append((r, r if n is None else r.replace("".join(c), "".join(n)) if "".join(c) in r else 1 / 0))
    for x, y in out: assert t[a:b].count(x) == 1; t = t[:a] + t[a:b].replace(x, y) + t[b:]; b += len(y) - len(x)
    return t
num = lambda v: f'<td class="num">{v}</td>'
def main():
    import lengths, phrases, prose, single
    A, B = load(W + "m0"), load(W + "model"); read = lambda f: (lambda s: (lengths.rl(s)[2]["km"], lengths.phases(s)))(open(W + f, encoding="utf-8").read()); was, now = read("old-en.html"), read("en1.html")          # lengths and construction costs
    old_ttd, new_ttd = (json.loads(subprocess.run([sys.executable, __file__.replace("fill.py", "ttd.py"), W + d], check=True, capture_output=True, text=True).stdout) for d in ("m0", "model"))
    RUN = 'import json, net, timetable as T; print(json.dumps({l: (T.pattern(l, v["stops"])["run"], v["stops"][-1][1]) for l, v in net.NET["lines"].items()}))'            # minutes and km from end to end
    old_run, new_run = (json.loads(subprocess.run([sys.executable, "-c", RUN], cwd=W + d, check=True, capture_output=True, text=True).stdout) for d in ("m0", "model"))
    qn = [single.near(W + d) for d in ("m0", "model")]
    for lang in ("en", "tr"):
        n = N(lang); tr = lang == "tr"; t = open(W + f"{lang}1.html", encoding="utf-8").read(); mi = "dk" if tr else "min"; lab = {}
        for l, x in re.findall(r"\n  (\w+): +\{ badge: \"([^\"]+)\"", t): lab[x] = l
        # phrases
        qa, qb = phrases.strings(A, lang, *was), phrases.strings(B, lang, *now); assert len(qa) == len(qb), (len(qa), len(qb)); k = t.index("const LINES = {"); j0, j1 = span(t, "const RIDE = {", "};\n"); key = [q for q in zip(qa, qb) if isinstance(q[0], str) and q[0].startswith(("day:", "perkm:"))] + [tuple(f'catch: "{n.f(single.reach(D)[3] / 1e6, 2)} {"milyon" if tr else "M"}"' for D in (A, B))]; sing = list(zip(single.strings(A, lang, qn[0], was[1]["all"]), single.strings(B, lang, qn[1], now[1]["all"]))); head, mid, ride, end = t[:k], t[k:j0], t[j0:j1], t[j1:]
        for x, y in key: assert ride.count(x) == 1, x; ride = ride.replace(x, y)
        t = swap(head, [(x, y) for x, y in zip(qa, qb) if isinstance(x, str) and x != y and (x, y) not in key] + [(x, y) for x, y in sing if x != y]) + mid + ride + end                 # only the text and the key figures; the data below has its own step
        if "np" in A:                                                                 # whole passages; the round that wrote them put them in by itself
            for x, y in zip(prose.blocks(A, lang).values(), prose.blocks(B, lang).values()):
                for x_, y_ in zip(x.split("|"), y.split("|")): assert x_ in t, x_[:120]; t = t.replace(x_, y_)
        # data
        def put(a, b, old, new, t):
            i, j = span(t, a, b); assert json.loads(t[i:j]) == old, a; return t[:i] + J(new) + t[j:]
        i, j = span(t, "const RL=", ";\n"); o = json.loads(t[i:j]); assert o["rows"] == A["rows"]; o.update(rows=B["rows"], board=B["board"], jour=B["jour"]); t = t[:i] + J(o) + t[j:]
        i, j = span(t, "const STN = ", ";\n"); o = json.loads(t[i:j]); assert all(v[2] == A["stations"][s][2] for s, v in o.items()); own = {s for s, v in o.items() if v[:2] != A["stations"][s][:2]}; assert len(own) == 7, own                       # the Polatlı branch has its own count of residents
        t = t[:i] + J({s: (o[s][:2] if s in own else v[:2]) + [v[2]] for s, v in sorted(B["stations"].items(), key=lambda x: list(o).index(x[0]) if x[0] in o else 999)}) + t[j:]
        i, j = span(t, "const BRD = ", ";\n"); assert json.loads(t[i:j]) == (A["brd"] or B["brd"]); t = t[:i] + J(B["brd"]) + t[j:]                    # boardings by line and station; the model of the round that added them had none before
        prk = lambda D: {**{k: [v["spaces"], v["year"]] for k, v in D["parkride"].items()}, "polatli": [0, 2046]}; t = put("const PRK = ", ";", prk(A), prk(B), t)
        sim = lambda D: {l: dict(h=v["hours"][5:25], c=v["room"][5:25], at=v["at"], t=v["time"], v=v["load"], k=v["capacity"], **({"r": v["back"][5:25]} if "back" in v else {})) for l, v in D["peak"].items()}
        i, j = span(t, "const SIMH = ", ", SIMALL = "); o = json.loads(t[i:j]); sa, sb = sim(A), sim(B); bad = [l for l in o if o[l] != sa[l]]; print(lang, "SIMH differs", bad, [k for l in bad for k in o[l] if o[l][k] != sa[l][k]]); t = t[:i] + J({l: sb[l] for l in o}) + t[j:]
        i, j = span(t, "SIMALL = ", ", TTX"); assert json.loads(t[i:j]) == A["by_hour"][5:25]; t = t[:i] + "[" + ", ".join(map(str, B["by_hour"][5:25])) + "]" + t[j:]
        i = t.index("const TTD = ") + 12; o, k = json.JSONDecoder().raw_decode(t[i:]); ch = [l for l in o if old_ttd[l] != new_ttd[l]]; print(lang, "new timetables", ch); t = t[:i] + J({l: new_ttd[l] for l in o}) + t[i + k:]
        # peak interval and capacity in the table of trains
        def cap(L, c):
            l = lab[L]; x, y = (D["TT"]["2053"].get(l, {}).get("peak") for D in (A, B))
            if l not in ("R", "B1"):                                                  # end to end and average speed; the Ring's lap and Başkentray's services are set by hand
                p, q = (run[l] for run in (old_run, new_run)); f = lambda v: [num(round(v[0])), num(round(60 * v[1] / v[0]))]
                assert c[8:10] == f(p), (l, c[8:10], f(p)); c[8:10] = f(q)
            ca, cb = (D["net"]["lines"][l] for D in (A, B)); ka, kb = ca["train_capacity"], cb["train_capacity"]
            if ca["cars"] != cb["cars"]:                                              # shorter trains
                rack = l == "AX"; f = lambda v: (f'{v["cars"]} vagon, bagaj raflı, {25 * v["cars"]} m' if tr else f'{v["cars"]} cars with luggage racks, {25 * v["cars"]} m') if rack else (f'{v["cars"]} vagon, {25 * v["cars"]} m' if tr else f'{v["cars"]} cars, {25 * v["cars"]} m') if l[0] in "MR" else {1: "1 hafif raylı araç, yaklaşık 35 m" if tr else "1 light rail vehicle, about 35 m", 2: "2 bağlı hafif raylı araç, yaklaşık 70 m" if tr else "2 coupled light rail vehicles, about 70 m"}[v["cars"]]
                z = lambda v: n.i(v["train_capacity"]) + (f' ({n.i({6: 1610, 4: 1070 if rack else 1075, 3: 805}[v["cars"]])})' if l[0] in "MR" or rack else ""); w = lambda v: [f'<td class="nw">{f(v)}</td>', f'<td class="num nw">{z(v)}</td>']
                assert c[1:3] == w(ca), (l, c[1:3], w(ca)); c[1:3] = w(cb)
            if l == "B1" and A.get("b1", 4) != B["b1"]:                               # a fifth train in the 12-minute cycle
                f = lambda k: [num(f"{n.g(12 / k)} {mi}"), num(n.i(round(5 * k * ca["train_capacity"], -2)))]; assert c[5:7] == f(A.get("b1", 4)), c[5:7]; c[5:7] = f(B["b1"]); return c
            if (x == y and ka == kb and l not in ("M5", "M7", "R")) or l not in A["TT"]["2053"]: return c
            if l in ("M5", "M7", "R"):                                                # they share the loop
                z = lambda v: n.i(round(v, -2))
                def f(h, D):
                    a5, a7 = (D["net"]["lines"][q]["train_capacity"] for q in ("M5", "M7"))
                    m5, m7 = 60 / h * a5, 60 / h * a7
                    if l == "R" and a5 == a7: return [num(f"her yönde {n.g(h)} dk" if tr else f"{n.g(h)} min each way"), num(f"her yönde {z(m7)}, M5 ya da M7 ile {z(2 * m7)}" if tr else f"{z(m7)} each way, {z(2 * m7)} with M5 or M7")]
                    if l == "R": return [num(f"her yönde {n.g(h)} dk" if tr else f"{n.g(h)} min each way"), num(f"her yönde {z(m7)}, M7 ile {z(2 * m7)}, M5 ile {z(m5 + m7)}" if tr else f"{z(m7)} each way, {z(2 * m7)} with M7, {z(m5 + m7)} with M5")]
                    v = m5 if l == "M5" else m7; return [num(f"{n.g(h)} dk, döngüde {n.half(h)}" if tr else f"{n.g(h)} min, {n.half(h)} on the loop"), num(f"döngüde {z(v + m7)}, dışında {z(v)}" if tr else f"{z(v + m7)} on the loop, {z(v)} off it")]
                assert c[5:7] == f(x, A), (l, c[5:7], f(x, A)); c[5:7] = f(y, B); return c
            f = lambda h, k: [num(f"{n.g(h)} {mi}"), num(n.i(round(60 / h * k, -2)))]; assert c[5:7] == f(x, ka), (l, c[5:7], f(x, ka)); c[5:7] = f(y, kb); return c
        t = rows(t, "(nominal)</th>", cap)
        # intervals
        h53a, h53b = A["TT"]["2053"], B["TT"]["2053"]; ma = lambda v: num(f"{n.g(v)} {mi}")
        def day(L, c):
            l = lab[L]
            for q, k in enumerate(("peak", "day", "evening", "weekend")):
                if l not in h53a: continue
                x, y = h53a[l][k], h53b[l][k]
                if x != y: assert c[q + 1] == ma(x), (l, k, c[q + 1]); c[q + 1] = ma(y)
            x, y = (D["supply"]["2053"]["trains"].get(l) for D in (A, B))
            if x != y: assert c[7] == num(x), (l, c[7]); c[7] = num(y)
            if l == "B1" and A.get("b1", 4) != B["b1"]: assert c[1] == ma(12 / A.get("b1", 4)), c[1]; c[1] = ma(12 / B["b1"])
            if l[0] in "MR" and l != "R" or l == "AX":                                # shorter trains in summer
                f = lambda D: num(f'{D["summer"]["cars"][l]} {"vagon" if tr else "cars"}' if l in D["summer"]["cars"] else "aynı" if tr else "same"); assert re.sub("<[^>]+>", "", c[5]) == re.sub("<[^>]+>", "", f(A)), (l, c[5], f(A)); c[5] = f(B)
            if l == "A" and A["summer"]["ankaray"] != B["summer"]["ankaray"]: c[5] = ma(B["summer"]["ankaray"])
            return c
        first = "Summer peak" if not tr else "Yaz zirvesi"; t = rows(t, first, day)
        def phase(L, c):
            l = lab[L]
            for q, y in enumerate(YEARS):                                             # Başkentray's intervals are for one of its three or four slots
                s = lambda D: D["supply"][y]["trains"].get(l) and num(f'{n.g(D["TT"][y][l]["peak"] / ({"2046": D.get("b1", 4), "2053": D.get("b1", 4)}.get(y, 3) if l == "B1" else 1))} {mi} ({D["supply"][y]["trains"][l]})')
                if s(A) != s(B): assert c[q + 1] == s(A), (l, y, c[q + 1], s(A)); c[q + 1] = s(B)
            return c
        t = rows(t, "Peak interval and trains by phase" if not tr else "Aşamalara göre zirve", phase)
        # nights
        qa_, qb_ = ({x[1]: x[2:] for x in q if isinstance(x, tuple)} for q in (qa, qb))
        def night(L, c):
            l = lab[L]; o = list(qa_[l]); assert [re.sub("<[^>]+>", "", c[k]) for k in (3, 4, 6)] == o, (l, c, o)
            for k, v in zip((3, 4, 6), qb_[l]): c[k] = num(v)
            return c
        t = rows(t, "Riders a night, Fri–Sat" if not tr else "Gecelik yolcu, cuma", night)
        # busiest interchanges
        def top(D): return [s for s, v in sorted(D["changes"].items(), key=lambda x: -x[1])[:12]]
        at = lambda s: ", ".join({"AX": "Havalimanı Ekspresi" if tr else "Airport Express", "R": "Halka" if tr else "Ring"}.get(l, l) for l in ORDER if any(x[0] == s for x in B["net"]["lines"][l]["stops"]))
        i, j = span(t, "<tbody>", "</tbody>", t.index("Changes a day, 2053 central" if not tr else "Günlük aktarma")); R = re.findall(r"<tr>.*?</tr>", t[i:j]); ta, tb = top(A), top(B); assert [cells(r)[2] for r in R] == [num(n.i(A["changes"][s])) for s in ta], (R[:2]); old = dict(zip(ta, R)); nr = []
        for s in tb:
            if s not in old: print("NEW in the interchange table:", s, B["changes"][s], B["net"]["stations"][s]["name"]); nr.append(f'<tr><td>{B["net"]["stations"][s]["name"]}</td><td>{at(s)}</td>{num(n.i(B["changes"][s]))}</tr>'); continue
            nr.append(old[s].replace(num(n.i(A["changes"][s])), num(n.i(B["changes"][s]))))
        t = t[:i] + "".join(nr) + t[j:]
        gone = [x for x in [*qb, *(y for _, y in sing)] if isinstance(x, str) and not x.startswith(("day:", "perkm:", "catch:")) and x not in t]; assert not gone, ("not on the new page", gone)
        open(W + f"page-{lang}.html", "w", encoding="utf-8").write(t); print(lang, "phrases changed", sum(x != y for x, y in zip(qa, qb)), "of", len(qa))
if __name__ == "__main__": main()
