"""T4 from Etimesgut to Havadurağı with a stop at Türkkızılayı, and pairs of vehicles on T5: the schematic, the lists and the texts of en1.html and tr1.html, and the drawn line in the street map's plan.json. Runs before lengths.py and fill.py, which put in the lengths and figures."""
import gzip, json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", ".."))
from paths import WORK as W
import fill, routes as R
from fill import N
A, D = fill.load(W + "m0"), fill.load(W + "model"); S = D["net"]["stations"]; T4 = [s for s, _ in D["net"]["lines"]["T4"]["stops"]]; KM = dict(D["net"]["lines"]["T4"]["stops"]); NEW = "turkkizilayi"
J = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
def swap(t, a, b, n=1): assert t.count(a) == n, (t.count(a), a[:140]); return t.replace(a, b)
def li(t, a, new): t, k = re.subn(r"<li>" + re.escape(a) + r"(?:(?!</li>).)*</li>", lambda m: f"<li>{new}</li>", t, flags=re.S); assert k == 1, (k, a); return t
def page(t, en, run):
    n = N("en" if en else "tr")
    # lines and stations
    t = swap(t, 'name: "Sincan light rail: Etimesgut – Elvan –' if en else 'name: "Sincan hafif raylı: Etimesgut – Elvan –', 'name: "Sincan light rail: Havadurağı – Etimesgut – Elvan –' if en else 'name: "Sincan hafif raylı: Havadurağı – Etimesgut – Elvan –')
    a = '  havaduragi: [39.9419, 32.6882, "Havadurağı"],'; v = S[NEW]; t = swap(t, a, f'{a} {NEW}: [{v["lat"]:.4f}, {v["lon"]:.4f}, "{v["name"]}", "i"],')
    t = swap(t, '"etimesgut":[225,990],', f'"etimesgut":[225,990],"{NEW}":[268,1020],')
    t = swap(t, '\n  ["T4", "pr", ["etimesgut",', f'\n  ["T4", "pr", ["havaduragi",[290,1020],"{NEW}",[255,1020],"etimesgut",')
    t = swap(t, '\n  T4: ["etimesgut",', f'\n  T4: ["havaduragi","{NEW}","etimesgut",')
    t = swap(t, 'T4: ["etimesgut", "torekent"]', 'T4: ["havaduragi", "torekent"]'); t = swap(t, '"T4|etimesgut": [258, 1016]', '"T4|havaduragi": [257, 1092]'); t = swap(t, "const FORCE = {", f'const FORCE = {{ {NEW}: "S0",')
    # register
    t = swap(t, '\n  ["T4", "pr", "Etimesgut – OSB-Törekent", 19.194, "13",', '\n  ["T4", "pr", "Havadurağı – OSB-Törekent", 19.194, "14",')
    t = swap(t, '"T4":"Sincan light rail: Etimesgut – OSB' if en else '"T4":"Sincan hafif raylısı: Etimesgut – OSB', '"T4":"Sincan light rail: Havadurağı – OSB' if en else '"T4":"Sincan hafif raylısı: Havadurağı – OSB')
    # texts
    x = D["sections"]["T4|havaduragi"]; lo, hi = (round(v) for v in x["per"]); per = f"{lo}–{hi}" if lo != hi else str(lo); add, km, ext, mi = n.i(x["trips"]), n.f(KM["torekent"], 1), n.f(KM["etimesgut"], 1), round(run)
    old = re.search(r"(?:east of Elvan adds|doğusundaki kesim günde) .*?</li>", t, re.S)[0][:-5]
    if en: t = li(t, "The Sincan light rail (T4)", f"The Sincan light rail (T4) starts at Havadurağı, on Başkentray, M5 and the Ring. It follows Türkkızılayı and İstasyon streets, south of the railway, to Etimesgut station, then runs {n.f(KM['ahielvan'] - KM['etimesgut'], 1)} km to M4 at Elvan, with stops at 30 Ağustos, Şehit Hikmet Özer and Mehmet Akif Ersoy, before going on to Sincan: {km} km and {len(T4)} stops in about {mi} minutes. The {ext} km between Etimesgut and Havadurağı take riders from the west to M5 and the Ring without using Başkentray where it is fullest; they add {add} trips a day at ${per} of construction per extra trip. Everything {old}")
    else: t = li(t, "Sincan hafif raylısı (T4)", f"Sincan hafif raylısı (T4), Başkentray, M5 ve Halka üzerindeki Havadurağı'ndan başlar. Demiryolunun güneyinde Türkkızılayı ve İstasyon caddelerini izleyerek Etimesgut istasyonuna, oradan 30 Ağustos, Şehit Hikmet Özer ve Mehmet Akif Ersoy duraklarıyla {n.f(KM['ahielvan'] - KM['etimesgut'], 1)} km sonra M4'ün Elvan istasyonuna, ardından Sincan'a gider: {km} km, {len(T4)} durak, yaklaşık {mi} dakika. Etimesgut ile Havadurağı arasındaki {ext} km, batıdan gelenleri Başkentray'ın en dolu kesimini kullanmadan M5'e ve Halka'ya ulaştırır; günde {add} yolculuk ekler ve yeni yolculuk başına yapım maliyeti {per} $'dır. Elvan'ın {old}")
    # Havadurağı is now the third busiest interchange: the old figures, for fill.py
    t = swap(t, "<tr><td>Havadurağı</td><td>" + ("M5, Ring, B1" if en else "M5, Halka, B1"), "<tr><td>Havadurağı</td><td>" + ("M5, Ring, B1, T4" if en else "M5, Halka, B1, T4")); c = lambda s: n.i(A["changes"][s])
    t = swap(t, f"{c('siteler')} at Siteler and {c('batikent')} at Batıkent" if en else f"Siteler'de {c('siteler')}, Batıkent'te {c('batikent')}", f"{c('siteler')} at Siteler and {c('havaduragi')} at Havadurağı" if en else f"Siteler'de {c('siteler')}, Havadurağı'nda {c('havaduragi')}")
    t = swap(t, f"Gar, Siteler and Batıkent handle {c('gar')}, {c('siteler')} and {c('batikent')}" if en else f"Gar, Siteler ve Batıkent günde {c('gar')}, {c('siteler')} ve {c('batikent')}", f"Gar, Siteler and Havadurağı handle {c('gar')}, {c('siteler')} and {c('havaduragi')}" if en else f"Gar, Siteler ve Havadurağı günde {c('gar')}, {c('siteler')} ve {c('havaduragi')}")
    return swap(t, "M9, T3 and T4 run every 3 minutes at peak" if en else "M9, T3 ve T4 zirvede 3", "M9, T3, T4 and T5 run every 3 minutes at peak" if en else "M9, T3, T4 ve T5 zirvede 3")
def street():
    """The extension along the streets, with curves of about 50 m at the station and wider ones elsewhere."""
    P = json.load(open(W + "site/plan.json", encoding="utf-8")); L = next(l for l in P["lines"] if l["k"] == "T4"); e = L["e"][0]; assert e[:2] == ["etimesgut", "agustos4"]
    q, x, y = [], *e[4][:2]; q.append((x, y))
    for dx, dy in zip(e[4][2::2], e[4][3::2]): x += dx; y += dy; q.append((x, y))
    ll = [(39.4 + y * 2e-5, 31.9 + x * 2e-5) for x, y in q]; et = ll[0]; hv = tuple(S["havaduragi"][k] for k in ("lat", "lon"))
    r = R.Streets(H + "/streets.json.gz").route(R.xy(et), R.xy(hv), turn=.05); k = next(i for i, p in enumerate(r) if R.ll(p)[1] > 32.6803)
    s = R.smooth([R.xy(p) for p in ll][::-1] + r[1:k] + [R.xy(p) for p in ((39.9436, 32.6822), (39.9429, 32.6846), (39.9423, 32.6868), hv)], 60, fixed=[R.xy(et)], step=.02)
    a, b = R.proj(s, R.xy(et))[1], R.proj(s, R.xy((S[NEW]["lat"], S[NEW]["lon"])))[1]; print("curve radius %.0f m, slope %.1f%%" % (R.radius(s, .04)[0], R.grade(R.cut(s, a, R.length(s)))), [round(v, 3) for v in (a, b - a, R.length(s) - b)])
    grid = lambda p: (round((p[1] - 31.9) / 2e-5), round((p[0] - 39.4) / 2e-5))
    def pack(g):
        z = [grid(R.ll(p)) for p in R.simplify(g, .002)]; f = [*z[0]]
        for u, v in zip(z, z[1:]): f += [v[0] - u[0], v[1] - u[1]]
        return f
    e[4] = pack(R.cut(s, 0, a)[::-1]); edge = lambda f, t, g: [f, t, "pr", 2, pack(g[::-1]), 0, "s", 0]
    L["e"][0:1] = [edge("havaduragi", NEW, R.cut(s, b, R.length(s))), edge(NEW, "etimesgut", R.cut(s, a, b)), e]
    P["st"][NEW] = [S[NEW]["name"], "i", list(grid((S[NEW]["lat"], S[NEW]["lon"]))), [0, 0, 0]]; open(W + "site/plan.json", "w", encoding="utf-8").write(J(P))
if __name__ == "__main__":
    import subprocess
    run = float(subprocess.run([sys.executable, "-c", 'import net, timetable as T; print(T.pattern("T4", net.NET["lines"]["T4"]["stops"])["run"])'], cwd=W + "model", capture_output=True, text=True, check=True).stdout)
    for l in ("en", "tr"): p = W + l + "1.html"; t = open(p, encoding="utf-8").read(); open(p, "w", encoding="utf-8").write(page(t, l == "en", run))
    street(); print("pages and map edited; T4 takes", round(run, 1), "minutes")
