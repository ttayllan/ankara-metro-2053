"""The plan's own lines around the official station sites: each keeps its drawn route and is led along streets to the moved station."""
from build import *
ST = Streets(os.path.join(HERE, "streets.json.gz"))
def through(l, a, s, b, R, keepa=.9, keepb=.9, to=None, via=(), via2=(), turn=.15, hill=0., most=None):
    """Rebuilds a-s-b (a or b may be None) through the new point of s."""
    P = to
    left = right = []; mid = [P]
    if a:
        g = old(l, a, s); c = max(0, length(g) - keepa); left = cut(g, 0, c) if c > .03 else [g[0]]; q = [left[-1], *map(xy, via), P]; r = []
        for u, v in zip(q, q[1:]): r += ST.route(u, v, turn=turn, hill=hill)[1:]
        left = left + r
    if b:
        g = old(l, s, b); c = min(length(g), keepb); right = cut(g, c, length(g)) if length(g) - c > .03 else [g[-1]]; q = [P, *map(xy, via2), right[0]]; r = []
        for u, v in zip(q, q[1:]): r += ST.route(u, v, turn=turn, hill=hill)[1:]
        right = r[:-1] + right
    full = (left or [P]) + right; sm = smooth(full, R, fixed=[P] if a and b else []); s0 = proj(sm, P)[1]
    if a: NEW[l, a, s] = cut(sm, 0, s0) if b else sm; KIND[l, a, s] = "s"
    if b: NEW[l, s, b] = cut(sm, s0, length(sm)) if a else sm; KIND[l, s, b] = "s"
    for k in ([(l, a, s)] if a else []) + ([(l, s, b)] if b else []):
        show(*k)
P = POS
def show(l, a, b, before=None):
    g = NEW[l, a, b]; o = before or ((l, a, b) in OLD or (l, b, a) in OLD) and old(l, a, b)
    print(l, a, b, "km", round(length(o), 2) if o else "-", "->", round(length(g), 2), "R", round(radius(g)[0]), "ground slope", round(grade(o), 1) if o else "-", "->", round(grade(g), 1), "height", round(height(g[0])), round(height(g[-1])))
def poly(l, stops, pts, R, kind="f", tail=None):
    """A smooth curve through control points (lat, lon); stops: [(id, point)] on it, each an exact point of the curve."""
    q = [xy(p) if isinstance(p[0], float) and p[0] < 100 and p[1] < 100 and abs(p[0] - 40) < 1 else p for p in pts]; sm = smooth(q, R, fixed=[p for _, p in stops[1:-1]]); s = [0.] + [proj(sm, p)[1] for _, p in stops[1:-1]] + [length(sm)]
    for (a, _), (b, _), u, v in zip(stops, stops[1:], s, s[1:]): NEW[l, a, b] = cut(sm, u, v); KIND[l, a, b] = kind; show(l, a, b)
def streets(l, a, b, p, q, R, turn=.15, hill=0., via=(), kind="s"):
    v = [p, *map(xy, via), q]; r = [p]
    for u, w in zip(v, v[1:]): r += ST.route(u, w, turn=turn, hill=hill)[1:]
    NEW[l, a, b] = smooth(r, R); KIND[l, a, b] = kind; show(l, a, b)
def head(p, brg, d): t = math.radians(brg); return (p[0] + d * math.sin(t), p[1] + d * math.cos(t))
def main():
    e = lambda l, a, b: old(l, a, b)[-1]                                                                        # where line l stops at b
    through("A", None, "natoyolu", "uregilmb", 250, keepb=.8, to=P["A", "natoyolu"])
    through("M1", "yassit1", "yasm", None, 250, keepa=.8, to=P["M1", "yasm"])
    through("M2", None, "ilkbahar", "sancak", 250, keepb=1.0, to=P["M2", "ilkbahar"])
    through("M5", "sokullu", "dikmenvadisi", "cinnah", 250, keepa=9, keepb=9, to=P["M2", "dikmenvadisi"])
    # M5 beyond Turgut Özal starts from the end of the official track
    t = T["m2m3"]; k = proj(t, P["M5", "turgutozal"])[1]; c = e("M5", "turgutozal", "cakir5"); poly("M5", [("turgutozal", P["M5", "turgutozal"]), ("cakir5", c)], cut(t, k, max(0, k - .45)) + [c], 250)
    q = P["M5", "umitkoy"]; g = old("M5", "umitkoy", "beysukent"); t0 = cut(t, proj(t, q)[1], proj(t, q)[1] + .12); poly("M5", [("umitkoy", q), ("beysukent", g[-1])], t0 + cut(g, .55, length(g)), 250, "s")
    # M6 beyond Ankara Forum: past M2's Forum station, so the two lines meet there
    f = P["M2", "forum"]; g = old("M6", "forum", "kanuni7"); j = proj(g, xy((40.0185, 32.8455)))[1]
    poly("M6", [("forum6", P["M6", "forum6"]), ("forum", f), ("kanuni7", g[-1])], [P["M6", "forum6"], head(P["M6", "forum6"], 12, .12), head(f, 250, .2), f, head(f, 68, .25)] + cut(g, max(j, 1.5), length(g)), 250, "s")
    a, b = e("M7", "pamuklar", "etlikm"), None; q = P["M6", "etlikm"]; w = old("M7", "etlikm", "incirli")[-1]
    poly("M7", [("pamuklar", old("M7", "pamuklar", "etlikm")[0]), ("etlikm", q), ("incirli", w)], [old("M7", "pamuklar", "etlikm")[0], head(q, 275, .12), q, head(q, 80, .12), w], 300)
    through("M7", "aydinlikevler", "siteler", "onder", 250, to=P["M3", "siteler"], keepa=1.0, keepb=.8)
    q = P["A", "natoyolu"]; d = old("M7", "duralialic", "natoyolu")[0]; y = old("M7", "natoyolu", "yesilbayir")
    poly("M7", [("duralialic", d), ("natoyolu", q), ("yesilbayir", y[-1])], [d, head(d, 172, .35), head(q, 325, .15), q, head(q, 145, .15)] + cut(y, 1.1, length(y)), 250)
    # M8 keeps its route along Konya Yolu and meets M2 at Atatürk Sitesi, its valley stop at Akpınar lies 90 m below M2's
    q = P["M2", "ataturksitesi"]; g = old("M8", "gokkusagi", "akpinar") + old("M8", "akpinar", "aymy")[1:]; s = proj(g, q)[1]
    poly("M8", [("gokkusagi", g[0]), ("ataturksitesi", q), ("aymy", g[-1])], cut(g, 0, s - .7) + [head(q, 5, .12), q, head(q, 190, .12)] + cut(g, s + .6, length(g)), 250, "s")
    q = P["M6", "ovacik7"]; g, h = old("M9", "yukseltepe9", "ovacik7"), old("M9", "ovacik7", "atapark9")
    poly("M9", [("yukseltepe9", g[0]), ("ovacik7", q), ("atapark9", h[-1])], [g[0], (40.0126, 32.8100), (40.0070, 32.8160), head(q, 285, .15), q, head(q, 95, .15), (40.0052, 32.8335), (40.0085, 32.8420), h[-1]], 300)
    q = P["M3", "kuzeyankara"]; g, h = old("M9", "adnanm9", "kuzeyankara"), old("M9", "kuzeyankara", "yesiltepe9")
    poly("M9", [("adnanm9", g[0]), ("kuzeyankara", q), ("yesiltepe9", h[-1])], [g[0], (40.0035, 32.8815), (40.0076, 32.8855), head(q, 250, .13), q, head(q, 80, .13), (40.0088, 32.8948), (40.0048, 32.8965), h[-1]], 250)
    # light rail
    through("T3", "seyfid", "siteler", "ulubey", 60, to=P["M3", "siteler"], keepa=9, keepb=.8)
    through("T3", "yildiztepe9", "gunesevler9", "seyfid", 60, to=P["M3", "gunesevler9"], keepa=9, keepb=.6, hill=4, turn=.08)
    streets("T9", "fuar", "altinova9", P["M3", "fuar"], e("T9", "fuar", "altinova9"), 60, turn=.3)
    through("T7", None, "baglica", "yenibaglica", 60, to=P["M4", "baglica"], keepb=.6)
    through("T2", None, "etlikm", "kasalar", 60, to=P["M6", "etlikm"], keepb=9)
    streets("T14", "pursakg", "yunusemre14", P["M3", "pursakg"], e("T14", "pursakg", "yunusemre14"), 50, hill=1)
    streets("T14", "beylerbeyi14", "pursakk", old("T14", "beylerbeyi14", "pursakk")[0], P["M3", "pursakk"], 50, hill=.3)
    q = P["M4", "ahielvan"]; a, b = old("T4", "mehmetakif4", "ahimesut")[0], old("T4", "ahimesut", "elvankentL")[-1]
    streets("T4", "mehmetakif4", "ahielvan", a, q, 50); streets("T4", "ahielvan", "elvankentL", q, b, 50)
    # this plan's extra M6 stop, on the 1.9 km between Ayvalı and Ovacık, past the hilltop
    g = NEW.pop(("M6", "ayvali", "ovacik7")); KIND.pop(("M6", "ayvali", "ovacik7")); m = 1.05; P["M6", "yayla"] = at(g, m)
    NEW["M6", "ayvali", "yayla"], NEW["M6", "yayla", "ovacik7"] = cut(g, 0, m), cut(g, m, length(g)); KIND["M6", "ayvali", "yayla"] = KIND["M6", "yayla", "ovacik7"] = "o"
    # Çubuk light rail starts beside the metro station; the funicular and the gondolas start at the new station points
    t = T["cubuk"]; g = old("T1", "ybu", "esenbogamerkez"); NEW["T1", "ybu", "esenbogamerkez"] = cut(t, 0, proj(t, g[-1])[1]); KIND["T1", "ybu", "esenbogamerkez"] = "o"; show("T1", "ybu", "esenbogamerkez"); print("   T1 off its track at Esenboğa Merkez", proj(t, g[-1])[0])
    g = old("F1", "kugulu", "atakule"); poly("F1", [("kugulu", P["M2", "kugulu"]), ("atakule", g[-1])], [P["M2", "kugulu"]] + cut(g, .5, length(g)), 200)
    for l, a, b, p in (("TF2", "ayvali", "yaylatepe", P["M6", "ayvali"]), ("TF4", "malazgirt", "murseluluc", P["M2", "malazgirt"])): NEW[l, a, b] = [p, old(l, a, b)[-1]]; KIND[l, a, b] = "x"; show(l, a, b)
if __name__ == "__main__":
    main()
