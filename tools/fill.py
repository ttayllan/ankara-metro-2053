"""Puts the model's results into the plan pages: en1.html and tr1.html -> page-en.html and page-tr.html. Every block is first rebuilt from the old results and has to match the page before the new one goes in."""
import csv, json, re, subprocess, sys
from paths import WORK as W
ORDER = "A M1 M2 M3 AX M4 M5 M6 M7 R M8 M9 B1 T1 T2 T3 T4 T5 T6 T7 T8 T9 T10 T11 T12 T13 T14 F1 TF1 TF2 TF3 TF4".split(); CAB = ("TF1", "TF2", "TF3", "TF4"); YEARS = ("2032", "2038", "2046", "2053")
def load(d):
    o = json.load(open(d + "/results/for_page.json", encoding="utf-8")); o["alt"] = json.load(open(d + "/results/alternatives.json")); o["buses"] = json.load(open(d + "/results/buses.json")); o["lowg"] = json.load(open(d + "/results/low_growth.json")); o["TT"] = json.load(open(d + "/data/timetable.json"))
    o["st"] = {r["station"]: r for r in csv.DictReader(open(d + "/results/stations.csv", encoding="utf-8"))}; o["net"] = json.load(open(d + "/data/network.json", encoding="utf-8")); return o
J = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
class N:
    """Numbers as each page writes them."""
    def __init__(s, lang): s.tr = lang == "tr"
    def sw(s, t): return t.translate(str.maketrans(",.", ".,")) if s.tr else t
    def i(s, v): return s.sw(f"{round(v):,}")
    def f(s, v, d=1): return s.sw(f"{v:,.{d}f}")
    def g(s, v): return s.sw(f"{v:g}")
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
    import phrases
    A, B = load(W + "m0"), load(W + "model"); src = open(W + "old-en.html", encoding="utf-8").read(); a, b = span(src, "const RL=", ";\n"); km = json.loads(src[a:b])["km"]
    old_ttd, new_ttd = (json.loads(subprocess.run([sys.executable, __file__.replace("fill.py", "ttd.py"), W + d], check=True, capture_output=True, text=True).stdout) for d in ("m0", "model"))
    for lang in ("en", "tr"):
        n = N(lang); tr = lang == "tr"; t = open(W + f"{lang}1.html", encoding="utf-8").read(); mi = "dk" if tr else "min"; lab = {}
        for l, x in re.findall(r"\n  (\w+): +\{ badge: \"([^\"]+)\"", t): lab[x] = l
        # phrases
        qa, qb = phrases.strings(A, lang, km), phrases.strings(B, lang, km); assert len(qa) == len(qb), (len(qa), len(qb)); k = t.index("const LINES = {"); j0, j1 = span(t, "const RIDE = {", "};\n"); key = [q for q in zip(qa, qb) if isinstance(q[0], str) and q[0].startswith(("day:", "perkm:"))]; head, mid, ride, end = t[:k], t[k:j0], t[j0:j1], t[j1:]
        for x, y in key: assert ride.count(x) == 1, x; ride = ride.replace(x, y)
        t = swap(head, [(x, y) for x, y in zip(qa, qb) if isinstance(x, str) and x != y and (x, y) not in key]) + mid + ride + end                 # only the text and the key figures; the data below has its own step
        # data
        def put(a, b, old, new, t):
            i, j = span(t, a, b); assert json.loads(t[i:j]) == old, a; return t[:i] + J(new) + t[j:]
        i, j = span(t, "const RL=", ";\n"); o = json.loads(t[i:j]); assert o["rows"] == A["rows"]; o.update(rows=B["rows"], board=B["board"], jour=B["jour"]); t = t[:i] + J(o) + t[j:]
        i, j = span(t, "const STN = ", ";\n"); o = json.loads(t[i:j]); assert all(v[2] == A["stations"][s][2] for s, v in o.items()); t = t[:i] + J({s: v[:2] + [B["stations"][s][2]] for s, v in o.items()}) + t[j:]
        sim = lambda D: {l: dict(h=v["hours"][5:25], c=v["room"][5:25], at=v["at"], t=v["time"], v=v["load"], k=v["capacity"]) for l, v in D["peak"].items()}
        i, j = span(t, "const SIMH = ", ", SIMALL = "); o = json.loads(t[i:j]); sa, sb = sim(A), sim(B); bad = [l for l in o if o[l] != sa[l]]; print(lang, "SIMH differs", bad, [k for l in bad for k in o[l] if o[l][k] != sa[l][k]]); t = t[:i] + J({l: sb[l] for l in o}) + t[j:]
        i, j = span(t, "SIMALL = ", ", TTX"); assert json.loads(t[i:j]) == A["by_hour"][5:25]; t = t[:i] + "[" + ", ".join(map(str, B["by_hour"][5:25])) + "]" + t[j:]
        i = t.index("const TTD = ") + 12; o, k = json.JSONDecoder().raw_decode(t[i:]); ch = [l for l in o if old_ttd[l] != new_ttd[l]]; print(lang, "new timetables", ch); t = t[:i] + J({l: new_ttd[l] if l in ch else v for l, v in o.items()}) + t[i + k:]
        # peak interval and capacity in the table of trains
        def cap(L, c):
            l = lab[L]; x, y = (D["TT"]["2053"].get(l, {}).get("peak") for D in (A, B))
            if x == y or l not in A["TT"]["2053"]: return None
            k = A["net"]["lines"][l]["train_capacity"]; f = lambda h: [num(f"{n.g(h)} {mi}"), num(n.i(round(60 / h * k, -2)))]; assert c[5:7] == f(x), (l, c[5:7], f(x)); c[5:7] = f(y); return c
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
            if l == "A" and A["summer"]["ankaray"] != B["summer"]["ankaray"]: c[5] = ma(B["summer"]["ankaray"])
            return c
        first = "Summer peak" if not tr else "Yaz zirvesi"; t = rows(t, first, day)
        def phase(L, c):
            l = lab[L]
            for q, y in enumerate(YEARS):
                s = lambda D: D["supply"][y]["trains"].get(l) and num(f'{n.g(D["TT"][y][l]["peak"])} {mi} ({D["supply"][y]["trains"][l]})')
                if s(A) != s(B) and l not in ("R",): assert c[q + 1] == s(A), (l, y, c[q + 1], s(A)); c[q + 1] = s(B)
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
        i, j = span(t, "<tbody>", "</tbody>", t.index("Changes a day, 2053 central" if not tr else "Günlük aktarma")); R = re.findall(r"<tr>.*?</tr>", t[i:j]); ta, tb = top(A), top(B); assert [cells(r)[2] for r in R] == [num(n.i(A["changes"][s])) for s in ta], (R[:2]); old = dict(zip(ta, R)); nr = []
        for s in tb:
            if s not in old: print("NEW in the interchange table:", s, B["changes"][s], B["net"]["stations"][s]["name"]); nr.append(f'<tr><td>{B["net"]["stations"][s]["name"]}</td><td>@LINES-{s}@</td>{num(n.i(B["changes"][s]))}</tr>'); continue
            nr.append(old[s].replace(num(n.i(A["changes"][s])), num(n.i(B["changes"][s]))))
        t = t[:i] + "".join(nr) + t[j:]
        open(W + f"page-{lang}.html", "w", encoding="utf-8").write(t); print(lang, "phrases changed", sum(x != y for x, y in zip(qa, qb)), "of", len(qa))
if __name__ == "__main__": main()
