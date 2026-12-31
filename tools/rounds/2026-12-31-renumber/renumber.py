"""Renumbers the light rail lines and gondolas by opening order, official lines before proposed ones within a phase, and closes the gap that M10 left at T6.

    python3 renumber.py page IN OUT       a page: names, the order of rows and lists, and the sentences about numbering
    python3 renumber.py plan IN OUT       the street map's plan.json
    python3 renumber.py model DIR         the model's data, code and results, in place
    python3 renumber.py code FILE...      the page tools, in place

Old to new: T10 T5, T5 T6, T11 T7, T7 T8, T8 T9, T9 T10, T12 T11, T13 T12, T14 T13, TF3 TF2, TF4 TF3, TF2 TF4."""
import json, os, re, sys
MAP = dict(T10="T5", T5="T6", T11="T7", T7="T8", T8="T9", T9="T10", T12="T11", T13="T12", T14="T13", TF3="TF2", TF4="TF3", TF2="TF4")
ORDER = "A M1 M2 M3 AX M4 M5 M6 M7 R M8 M9 M10 B1 B1K B1P T1 T2 T3 T4 T5 T6 T7 T8 T9 T10 T11 T12 T13 F1 TF1 TF2 TF3 TF4".split()
OLD = "T1 T2 T3 T4 T5 T7 T8 T9 T10 T11 T12 T13 T14"; NEW = "T1 T2 T3 T4 T5 T6 T7 T8 T9 T10 T11 T12 T13"
TOKEN = re.compile(r"(?<![A-Za-z0-9_])(TF[234]|T1[0-4]|T[5789])(?![A-Za-z0-9_])")
rank = lambda l: ORDER.index(l) if l in ORDER else 999
def names(t): return TOKEN.sub(lambda m: MAP[m[1]], t)
def code(t):
    """Source and settings: also the names of tests that hold a line's number, and lists of all lines."""
    t = re.sub(r"\bno_tf([234])\b", lambda m: "no_" + MAP["TF" + m[1]].lower(), t); t = re.sub(r"\bt11_goksu\b", "t7_goksu", t)
    assert not re.search(r"(?<![A-Za-z0-9_])T6(?![A-Za-z0-9_])", t.replace("T6 metro", "")), "T6 is in use"
    t = names(t.replace(OLD, "@ALL@")).replace("@ALL@", NEW)
    if 'ROWS = [r.split() for r in """' in t:                                         # lengths.py: the rows of the register, in the page's order
        i = t.index('ROWS = [r.split() for r in """') + len('ROWS = [r.split() for r in """'); j = t.index('"""', i); r = t[i:j].split("|"); at = [n for n, x in enumerate(r) if re.match(r"TF?\d", x.strip())]
        body = [x.strip() for x in r]
        for n, m in zip(at, sorted(at, key=lambda n: rank(body[n].split()[0]))): r[n] = r[n].replace(body[n], body[m], 1)
        t = t[:i] + "|".join(r) + t[j:]
    return t
def close(t, i):
    """Where the bracket at i closes."""
    d, q = 0, None
    while True:
        c = t[i]
        if q:
            if c == "\\": i += 1
            elif c == q: q = None
        elif c in "\"'`": q = c
        elif c in "{[(": d += 1
        elif c in "}])":
            d -= 1
            if not d: return i
        i += 1
def parts(t, i, j):
    """The entries between the brackets at i and j: (start, end) without the commas."""
    out, k, d, q, a = [], i + 1, 0, None, i + 1
    while k < j:
        c = t[k]
        if q:
            if c == "\\": k += 1
            elif c == q: q = None
        elif c in "\"'`": q = c
        elif c in "{[(": d += 1
        elif c in "}])": d -= 1
        elif c == "," and not d: out.append((a, k)); a = k + 1
        k += 1
    if t[a:j].strip(): out.append((a, j))
    return out
def resort(t, start, key):
    """Puts the light rail and gondola entries of a list or an object in order, in the places they hold among the others."""
    i = t.index(start) + len(start); assert t[i] in "{[", start; j = close(t, i); p = parts(t, i, j); s = [t[a:b] for a, b in p]; ids = [key(x) for x in s]
    at = [n for n, l in enumerate(ids) if l and re.match("TF?\\d", l)]; new = sorted(at, key=lambda n: rank(ids[n])); body = [x.strip() for x in s]
    for n, m in zip(at, new): s[n] = s[n].replace(body[n], body[m], 1)
    return t[:i + 1] + ",".join(s) + t[p[-1][1]:]
of_object = lambda x: (re.match(r'\s*"?(\w+)"?\s*:', x) or [0, None])[1]
of_row = lambda x: (re.match(r'\s*\[\s*"(\w+)"', x) or [0, None])[1]
of_item = lambda x: x.strip().strip('"')
def tables(t):
    """Rows of the tables written into the page."""
    def body(m):
        rows = re.findall(r"<tr[^>]*>.*?</tr>", m[2], re.S); ids = [(re.search(r'<span class="badge[^>]*>([^<]+)</span>', r) or [0, ""])[1] for r in rows]; at = [n for n, l in enumerate(ids) if re.match("TF?\\d", l)]
        if len(at) < 3: return m[0]
        gaps = re.split(r"<tr[^>]*>.*?</tr>", m[2], flags=re.S); new = rows[:]
        for n, k in zip(at, sorted(at, key=lambda n: rank(ids[n]))): new[n] = rows[k]
        return m[1] + "".join(g + r for g, r in zip(gaps, new + [""])) + m[3]
    return re.sub(r"(<tbody[^>]*>)(.*?)(</tbody>)", body, t, flags=re.S)
SAY = {True: [("Line numbers follow the opening order, except for T10 to T14, which were added last: by phase, and within a phase planned lines come before those proposed here.", "Line numbers follow the opening order: by phase, and within a phase planned lines come before those proposed here."),
              (" The light metro M10 takes the place of a tram first proposed as T6, so there is no T6.", ""), (" It was added last, so its number does not follow the opening order.", ""), (" Like T10, the line was numbered last.", ""),
              ("T12, T13 and T14 open in phase 4 and are numbered in the order they were added.", "T12, T13 and T14 open in phase 4.")],
       False: [("Hat numaraları, en son eklenen T10–T14 dışında açılış sırasını izler: önce aşama,", "Hat numaraları açılış sırasını izler: önce aşama,"), (" En son eklendiği için numarası açılış sırasına uymaz.", ""), (" Hat, T10 gibi en son numaralanmıştır.", ""),
               ("T12, T13 ve T14 4. aşamada açılır ve eklendikleri sırayla numaralanmıştır.", "T12, T13 ve T14 4. aşamada açılır.")]}
def page(t):
    en = "Line numbers follow the opening order" in t
    for a, b in SAY[en]: assert t.count(a) == 1, (t.count(a), a); t = t.replace(a, b)
    if not en: t, n = re.subn(r" [^.<]*T6[^.<]*\.(?=</p>)", "", t, count=1); assert n == 1
    assert not re.search(r"(?<![A-Za-z0-9_])T6(?![A-Za-z0-9_])", t); t = tables(names(t)).replace("TF4–TF3", "TF2–TF4")                                   # a range keeps its ends
    for s, k in (("const LINES = ", of_object), ("const ORDER = ", of_object), ("const SEC = ", of_row), ("const BRD = ", of_object), ('const RL={"order":', of_item), ('"rows":', of_object), ("const REGN = ", of_object), ("const SPAN = ", of_object), ("const TTD = ", of_object), ("const SIMH = ", of_object), ("window.LRT = ", of_item), ("window.CAB = ", of_item)):
        assert t.count(s) == 1, (s, t.count(s)); t = resort(t, s, k)
    return t
def tree(x):
    """Data: keys and values that name a line, with the lines' own tables in order."""
    if isinstance(x, dict):
        v = {names(k): tree(y) for k, y in x.items()}
        if sum(bool(re.match(r"TF?\d+(\||$)", k)) for k in v) > 2: keys = list(v); at = [k for k in keys if re.match(r"TF?\d+(\||$)", k)]; new = iter(sorted(at, key=lambda k: rank(k.split("|")[0]))); keys = [next(new) if k in at else k for k in keys]; v = {k: v[k] for k in keys}
        return v
    if isinstance(x, list):
        v = [tree(y) for y in x]
        if sum(isinstance(y, str) and bool(re.fullmatch(r"TF?\d+", y)) for y in v) > 5: at = [n for n, y in enumerate(v) if isinstance(y, str) and re.fullmatch(r"TF?\d+", y)]; new = sorted((v[n] for n in at), key=rank); v = [new[at.index(n)] if n in at else y for n, y in enumerate(v)]
        return v
    return names(x) if isinstance(x, str) else x
def plan(d):
    d = tree(d)
    for k in ("lines", "meta"):
        q = "k" if isinstance(d[k][0], dict) else None; at = [n for n, x in enumerate(d[k]) if re.match(r"TF?\d", x[q] if q else x)]; new = sorted((d[k][n] for n in at), key=lambda x: rank(x[q] if q else x))
        for n, x in zip(at, new): d[k][n] = x
    return d
def like(raw, x):
    """JSON written the way the file was."""
    for kw in (dict(indent=1), dict(indent=0), dict(indent=2), {}, dict(separators=(",", ":"))):
        for ascii in (False, True):
            if json.dumps(json.loads(raw), ensure_ascii=ascii, **kw) == raw.rstrip("\n"): return json.dumps(x, ensure_ascii=ascii, **kw) + "\n" * (len(raw) - len(raw.rstrip("\n")))
    raise SystemExit("unknown JSON layout")
def rows(raw):
    """A CSV whose first column is the line: names changed, light rail rows in order."""
    L = raw.split("\n"); out = [names(x) for x in L]; at = [n for n, x in enumerate(out) if re.match(r"TF?\d+[,|]", x)]; new = sorted((out[n] for n in at), key=lambda x: rank(re.split("[,|]", x)[0]))
    for n, x in zip(at, new): out[n] = x
    return "\n".join(out)
def model(d):
    for f in sorted(os.listdir(d)):
        if f.endswith((".py", ".md")): p = os.path.join(d, f); s = open(p, encoding="utf-8").read(); open(p, "w", encoding="utf-8").write(code(s))
    for q in ("data", "results"):
        for f in sorted(os.listdir(os.path.join(d, q))):
            p = os.path.join(d, q, f)
            if f.startswith("first_model") or not f.endswith((".json", ".csv")): continue                     # the first model keeps the numbers it had
            raw = open(p, encoding="utf-8").read()
            if not TOKEN.search(raw) and "no_tf" not in raw: continue
            if f == "alternatives.json": x = json.loads(code(raw))
            elif f.endswith(".json"): x = tree(json.loads(raw))
            open(p, "w", encoding="utf-8").write(rows(raw) if f.endswith(".csv") else like(raw, x))
if __name__ == "__main__":
    what, a = sys.argv[1], sys.argv[2:]
    if what == "page": t = page(open(a[0], encoding="utf-8").read()); open(a[1], "w", encoding="utf-8").write(t)
    if what == "plan": raw = open(a[0], encoding="utf-8").read(); open(a[1], "w", encoding="utf-8").write(like(raw, plan(json.loads(raw))))
    if what == "model": model(a[0])
    if what == "code":
        for p in a: s = open(p, encoding="utf-8").read(); open(p, "w", encoding="utf-8").write(code(s))
