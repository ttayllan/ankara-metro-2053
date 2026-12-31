"""Phrases on the plan pages that carry the model's figures; passages that explain the model are in prose.py. strings(D, lang, km, CB) gives them in a fixed order; fill.py swaps the old ones for the new."""
from fill import N, ORDER, full
def per(trips, lo, hi, d=0): f = lambda v: v * 1e9 * .0725 / (trips * 365); return f(lo), f(hi)
def ek(n):
    """The Turkish possessive ending of a number: %22'si, %16'sı."""
    n = int(n)
    if n % 10: return " i si ü ü i sı si i u".split(" ")[n % 10]
    if n % 100: return " u si u ı si ı i i ı".split(" ")[n // 10 % 10]
    return "ü" if n else "ı"
def names(l, tr): return {"A": "Ankaray", "B1": "Başkentray", "R": "Halka" if tr else "the Ring"}.get(l, l)
def strings(D, lang, km, CB):
    """km: each line's length; CB: construction costs and km of new route (lengths.phases)."""
    n = N(lang); tr = lang == "tr"; i, f, p, pp = n.i, n.f, n.p, n.pp; o = []; T = D["trips"]; r = D["rows"]; pk = D["peak"]; sec = D["sections"]; C = T[6]; Mi = "milyon" if tr else "million"; M = "milyon" if tr else "M"
    def s(en, turkish): o.append(turkish if tr else en)
    k = lambda l, c=6: i(r[l][c] * 1000); d1 = lambda v: f(v, 1).rstrip("0").rstrip(".,") if False else f(v, 1)
    # key figures
    o.append(f'day: "{f(C / 1e6, 3)} {M}", wkday: "{f(C * 1.19 / 1e6, 3)} {M}", year: "{i(C * 365 / 1e6)} {M}", range: "{i(T[7] * 365 / 1e6)}–{i(T[8] * 365 / 1e6)} {M}"')
    lr = [l for l in ORDER if not l.startswith(("F", "TF")) and l != "B1"]; K = sum(km[l] for l in lr); dens = lambda c: round(sum(r[l][c] for l in lr) * 1000 / K, -1); db = lambda c: round(r["B1"][c] * 1000 / km["B1"], -1)
    o.append(f'perkm: "{i(dens(6))}"')
    # tables of years and of the 2053 estimate
    for y, c in ((2032, 1), (2038, 2), (2046, 3), (2053, 6)): o.append(f'<td class="num">{f(T[c] / 1e6, 3)} {M}</td>')
    W = lambda a, sg="": f'<td class="num">{sg}{f(a / 1e6, 3)} {M}</td><td class="num">{sg}{f(a * 1.19 / 1e6, 3)} {M}</td><td class="num">{sg}{i(a * 365 / 1e6)} {M}</td>'
    o += [W(T[4]), W(T[5] - T[4], "+"), W(T[6] - T[5], "+"), W(T[6])]
    o.append(f'{f(T[7] / 1e6, 3)}–{f(T[8] / 1e6, 3)} {M}'); o.append(f'{f(T[7] * 1.19 / 1e6, 3)}–{f(T[8] * 1.19 / 1e6, 3)} {M}'); o.append(f'<td class="num">{i(T[7] * 365 / 1e6)}–{i(T[8] * 365 / 1e6)} {M}</td>')
    # trains
    for l in ORDER:
        v = pk[l]; g = D["loop"].get(l, v); cap = round(6 * D["net"]["lines"]["AX"]["train_capacity"], -2) if l == "AX" else g["capacity"]
        if l != "TF1": o.append(f'{i(g["load"])}–{i(g["high"])} ({pp(round(100 * g["load"] / cap), round(100 * g["high"] / cap))})')
    F = {l: full(D, l) for l in ORDER}
    kz = round(D["changes"]["kizilay"], -2); more = round(kz + D["alt"]["kizilay_changes"], -2); wl = i(round(-D["alt"]["no_walk_links"], -2))
    s(f'bring about {wl} trips a day in 2053, and Kızılay handles {i(kz)} changes a day instead of about {i(more)} without them', f"günde yaklaşık {wl} yolculuk getirir; Kızılay'daki aktarmalar da onlar olmadığında günde yaklaşık {i(more)} iken {i(kz)}'e iner")
    # supply
    S = D["supply"]["2053"]; sm = D["summer"]
    s(f'{S["n"] - 3}</td></tr></tfoot>', f'{S["n"] - 3}</td></tr></tfoot>')
    for y in ("2032", "2038", "2046", "2053"): v = D["supply"][y]; s(f'{v["n"]} trains, {i(v["cars"])} cars', f'{v["n"]} tren, {i(v["cars"])} vagon')
    s(f'needs about {i(round(sm["fleet"], -1))} cars at peak instead of {i(S["cars"])} and saves about ${round(sm["saving"] / 1e6)} million', f'zirvede {i(S["cars"])} yerine yaklaşık {i(round(sm["fleet"], -1))} vagon gerekir ve işletme maliyetinden yılda yaklaşık {round(sm["saving"] / 1e6)} milyon $')
    s(f'needs {S["n"]} trains and {i(S["cars"])} cars at peak in 2053, and costs about ${f(S["run"] / 1e9, 2)} bn a year to run plus ${f(S["fleet"] / 1e9, 2)} bn', f'zirvede {S["n"]} tren ve {i(S["cars"])} vagon gerektirir; işletme maliyeti yılda yaklaşık {f(S["run"] / 1e9, 2)} milyar $, filo maliyeti {f(S["fleet"] / 1e9, 2)} milyar $')
    s(f'for about {i(D["extra"]["elmadag"]["trips"])} more trips', f'günde yaklaşık {i(D["extra"]["elmadag"]["trips"])} yolculuk ekler')
    # Polatlı branch
    b = D["branch"]; L = b["lines"]; oth = sorted(((v, l) for l, v in L.items() if l != "B1"), reverse=True); x = b["sections"]["sincan-sazpinari"]
    s(f'make {i(L["B1"])} boardings on Başkentray and {i(sum(v for v, _ in oth))} on other lines', f'Başkentray\'da {i(L["B1"])}, öteki hatlarda, çoğu Sincan ve Eryaman YHT\'de aktarma yapanlarla, {i(sum(v for v, _ in oth))} biniş')
    o.append("(" + ", ".join(f"{l} {i(v)}" for v, l in oth[:4]) + ")")
    s(f'carries {i(round(x[0], -2))} a day in both directions and {i(x[1])} in the busiest hour one way ({i(b["high"])} in the high case): {round(100 * x[1] / 5525)}–{round(100 * b["high"] / 5525)}% of', f'iki yönde günde {i(round(x[0], -2))}, en yoğun saatte tek yönde {i(x[1])} yolcu (yüksek durumda {i(b["high"])}) taşır')
    if tr: o.append(f'oranı %{round(100 * x[1] / 5525)}–{round(100 * b["high"] / 5525)}')
    # growth, demand
    lg = D["lowg"]["trips"] / 1e6
    s(f'rail carries {f(lg, 2)} million trips a day in 2053 instead of {f(C / 1e6, 2)} million', f'günde {f(C / 1e6, 2)} milyon yerine {f(lg, 2)} milyon yolculuk taşır.'); s(f'rail carries {f(lg, 2)} million trips a day instead of {f(C / 1e6, 2)} million', f'günde {f(C / 1e6, 2)} milyon yerine {f(lg, 2)} milyon yolculuk taşır ve')
    q = D["sim"]; B = lambda y: f(q[y]["boardings"], 2)
    w5, w3 = D["why"]["2025"], D["why"]["2053"]
    for a_, b_ in zip(w5, w3): o.append(f'<td class="num">{p(round(100 * a_))}</td><td class="num">{p(round(100 * b_))}</td></tr>')
    bw = D["station_why"]["bilkenth"] if "bilkenth" in D["station_why"] else None
    # car
    bd = lambda c: f(D["board"][c] * 365 / 1e6, 2)
    s(f'average {f(q["2053"]["km"], 1)} km, against {f(q["2025"]["km"], 1)} km today, and {B("2053")} boardings, so counting every boarding gives {bd(6)} billion a year ({bd(7)}–{bd(8)} billion), at {i(dens(6))} boardings per km a day on metro and light rail and {i(db(6))} on Başkentray ({i(dens(4))} and {i(db(4))} with', f'bugünkü {f(q["2025"]["km"], 1)} km\'ye karşı ortalama {f(q["2053"]["km"], 1)} km ve {B("2053")} biniştir; her biniş sayılırsa yılda {bd(6)} milyar biniş ({bd(7)}–{bd(8)} milyar) eder; km başına günde metro ve hafif raylıda {i(dens(6))}, Başkentray\'da {i(db(6))} biniş (bugünkü tarifelerle {i(dens(4))} ve {i(db(4))})')
    # riders
    s(f'from {i(T[0])} journeys a day to {i(T[1])} in 2032, {i(T[2])} in 2038, {i(T[3])} in 2046 and {i(C)} in 2053', None if tr else "") if not tr else None
    tot = sum(D["changes"].values()); c_ = f(q["2053"]["changes"], 2)
    s(f'{i(tot)} a day, {c_} per journey', f'günde {i(tot)}, yolculuk başına {c_}')
    s(f'{c_} changes per journey, with', f'Yolculuk başına {c_} aktarma')
    for y in ("2025", "2032", "2038", "2046", "2053"):
        v = q[y]; o.append(f'<tr><td>{y}</td><td class="num">{i(T[{"2025": 0, "2032": 1, "2038": 2, "2046": 3, "2053": 6}[y]])}</td><td class="num">{i(v["trains"])}</td><td class="num">{f(v["minutes"], 1)}</td><td class="num">{f(v["wait"], 1)}</td><td class="num">{f(v["km"], 1)}</td><td class="num">{f(v["changes"], 2)}</td><td class="num">{i(v["over_n"])}</td><td class="num">{i(v["nominal"])}</td></tr>')
    v = q["2053"]
    s(f'takes {f(v["minutes"], 1)} minutes from platform to platform, {f(v["wait"], 1)} of them waiting for the first train. {i(v["over_n"])} of the {i(v["trains"])} trains are fuller than the comfortable load at some point; the fullest, on {v["fullest"][1]}, reaches {round(100 * v["fullest"][0])}% of it. {i(v["nominal"])} trains', f'perondan perona {f(v["minutes"], 1)} dakika sürer; bunun {f(v["wait"], 1)} dakikası ilk treni beklemektir. {i(v["trains"])} trenden {i(v["over_n"])} tanesi bir noktada rahat doluluğu aşar; en dolusu {v["fullest"][1]} hattında bunun %{round(100 * v["fullest"][0])}')
    if tr: o.append(f'{i(v["nominal"])} tren işletmecilerin')
    s(f'each of the {i(v["trains"])} trains of a 2053 weekday', f'günün {i(v["trains"])} treninin')
    # nights
    nt = D["night"]["2053"]; NL = nt["lines"]; hrs = nt["hours"]; city = ("A", "M1", "M2", "R"); early = sum(sum(hrs[l][:2]) for l in city) / sum(sum(hrs[l][:6]) for l in city); tn = nt["trips"]; fs = tn["fs"] + tn["fs2"]
    for l in ("A", "M1", "M2", "R", "AX", "B1"): v = NL[l]; o.append(("fs", l, i(v["fs"]), p(round(100 * v["fs_full"])), i(v["wk"])))
    s(f'carries {i(fs)} trips in 2053, {round(100 * early)}% of the boardings', f'gecesi {i(fs)} yolculuk yapılır; dört kent içi hattaki binişlerin %{round(100 * early)}')
    s(f'add {i(nt["extra"])} a day', f'günde {i(nt["extra"])} yolculuk katar')
    s(f'carries {i(NL["AX"]["wk"])} riders on an ordinary night and {i(NL["AX"]["fs"])} on Fridays', f'sıradan bir gecede {i(NL["AX"]["wk"])}, kent içi hatların onu beslediği cuma ve cumartesi gecelerinde {i(NL["AX"]["fs"])}')
    s(f'cost about ${round(nt["cost"] / 1e6)} million a year to run', f'yılda yaklaşık {round(nt["cost"] / 1e6)} milyon $ tutar')
    # levers
    s(f'+{f((T[5] - T[4]) / 1e6, 3)} M trips a day', f'+{f((T[5] - T[4]) / 1e6, 3)} milyon yolculuk')
    w4 = D["within45"]; s(f'about {f(w4[1] / 1e6, 1)} million residents, jobs and students within 45 minutes, against {f(w4[0] / 1e6, 1)} million', f'45 dakikada yaklaşık {f(w4[1] / 1e6, 1)} milyon sakin, iş ve öğrenciye ulaşılır; bugün {f(w4[0] / 1e6, 1)} milyon')
    s(f'Riders.</b> {f(C / 1e6, 3)} million trips a day and {i(C * 365 / 1e6)} million a year in 2053, {f(C / T[0], 1)} times today; {f(T[2] / 1e6, 3)} million', f'2053\'te günde {f(C / 1e6, 3)} milyon, yılda {i(C * 365 / 1e6)} milyon yolculuk, bugünün {f(C / T[0], 1)} katı; 2038\'de bile günde {f(T[2] / 1e6, 3)} milyon')
    p1, p2 = per(T[1] - T[0], *CB["1"]), per(C - T[1], *CB["24"])
    s(f'Phase 1 costs ${f(p1[0], 2)}–{f(p1[1], 2)} to build per extra trip, phases 2–4 ${f(p2[0], 2)}–{f(p2[1], 2)}.', f'yolculuk başına {f(p1[0], 2)}–{f(p1[1], 2)} $, 2–4. aşamalar {f(p2[0], 2)}–{f(p2[1], 2)} $'); s(f'against ${f(p2[0], 2)}–{f(p2[1], 2)} for phases', f'bütünü için bu {f(p2[0], 2)}–{f(p2[1], 2)} $')
    a_, t_, y_ph = CB["all"], *CB["top"]; bud = 205 / 41                                       # the 2026 budgets of ABB, EGO and ASKİ: 205 billion lira, about $5.0 bn
    v = [f"{x:.0f}" for x in a_] + [f(x / 27, 1) for x in a_] + [f(x, 1) for x in t_] + [f"{100 * x / bud:.0f}" for x in t_] + [f"{1.45 * x:.0f}" for x in a_]
    s('${}–{} bn over 27 years, ${}–{} bn a year on average and up to ${}–{} bn in phase {}: {}–{}% of the 2026 budget'.format(*v[:6], y_ph, *v[6:8]), '27 yılda {}–{} milyar $, yılda ortalama {}–{} milyar $, {}. aşamada en çok {}–{} milyar $: belediye, EGO ve ASKİ\'nin 2026 toplam bütçesinin %{}–{}\'{}'.format(*v[:4], y_ph, *v[4:8], ek(v[7])))
    s(f'which would mean ${v[8]}–{v[9]} bn', f'bu, {v[8]}–{v[9]} milyar $ demek olur'); s(f'{i(round(CB["route"], -1))} km of new route', f'{i(round(CB["route"], -1))} km yeni güzergâh')
    s(f'its low end is {i(T[7] * 365 / 1e6)} million', f'alt ucu yılda {i(T[7] * 365 / 1e6)} milyon'); o.append(D["lowg"]["worst_en" if not tr else "worst_tr"])
    s(f'${f(S["run"] / 1e9, 2)} bn a year against', f'Yılda {f(S["run"] / 1e9, 2)} milyar $ maliyete')
    # sections with their cost per extra trip
    def z(kk): v = sec[kk]; lo, hi = (round(x) for x in v["per"]); return i(v["trips"]), (f"{lo}–{hi} $" if tr else f"${lo}–{hi}") if lo != hi else (f"{lo} $" if tr else f"${lo}")
    Z = {kk: z(kk) for kk in sec if sec[kk]["cost"] and sec[kk]["trips"] > 500}
    A = lambda kk, en, t_: s(en.format(*Z[kk]), t_.format(*Z[kk])) if kk in Z else o.append(0)                          # 0: a section that one of the two models does not have
    A("A|odtum", "to ODTÜ Merkez {0} trips a day at {1} of", "ODTÜ Merkez ucu günde {0} yolculuk (yeni yolculuk başına {1} yapım"); A("M8|iveosb", "north of Söğütözü {0} at {1}", "kuzeyi {0} ({1})"); A("A|natoyolu", "Ankaray to Kayaş {0} at {1}", "Kayaş ucu {0} ({1})"); A("M4|devletmh", "to TUSAŞ {0} at {1}", "TUSAŞ kesimi {0} ({1})"); A("M1|dodurga1", "M1 to Dodurga {0} at {1}", "Dodurga ucu {0} ({1})"); A("M2|ilkbahar", "to Kırkkonaklar {0} at {1}", "Kırkkonaklar ucu {0} ({1})")
    A("M6|karakaya7", "Bağlum, adds {0} at {1}", "Bağlum {0} yolculuk ekler ({1})"); A("T10|", "Akyurt adds {0} at {1}", "kişi olduğunda {0} ({1})"); A("T9|", "Gölbaşı {0} at {1}", "sürdürürse {0} ({1})"); A("T8|", "Yapracık {0} at {1}", "dolarsa {0} ({1})"); A("T1|", "official plan, {0} at {1}", "olan Çubuk {0} ({1})")
    s(f'carries {k("T2")} boardings a day but adds only {Z["T2|"][0]} new', f'günde {k("T2")} biniş taşır, ama yalnızca {Z["T2|"][0]} yeni'); s(f'carries {k("M10")} boardings a day, one of', f'Hat günde {k("M10")} biniş taşır; km başına')
    A("M10|", "network, and adds {0} trips a day at {1} of", "değerlerinden birine ulaşır ve günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti {1}'dır"); s(f'İskitler station has {i(D["stations"]["iskitler" if "iskitler" in D["stations"] else "varlik"][2])} entries a day', f'İskitler istasyonunun günlük girişi {i(D["stations"]["iskitler" if "iskitler" in D["stations"] else "varlik"][2])} olur')
    A("T7|", "The whole line adds {0} trips a day at {1} of", "Hattın tamamı günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti {1}'dır"); A("T7|susuz11", "alone add {0} at {1} and", "10,6 km {0} yolculuk ekler, yolculuk başına {1}'a mal olur"); A("M10|kuyubasi", "add {0} trips a day at {1} of construction per extra trip. The closed", "yeni yolculuk başına {1} yapım maliyetiyle günde {0} yolculuk")
    # riders by line and station
    E = lambda x: i(D["stations"][x][2]); h = lambda l: f'{i(D["loop"].get(l, pk[l])["load"])}–{i(D["loop"].get(l, pk[l])["high"])}'
    b3 = sorted((l for l in r if l != "AX"), key=lambda l: -r[l][6])[:3]; s(f'{names(b3[0], 0)}, {names(b3[1], 0)} and {names(b3[2], 0)} are the busiest lines, with {k(b3[0])}, {k(b3[1])} and {k(b3[2])} boardings a day. M1 peaks between Batıkent and Ostim, at {h("M1")} passengers', f'günde {k(b3[0])}, {k(b3[1])} ve {k(b3[2])} binişle {names(b3[0], 1)}, {names(b3[1], 1)} ve {names(b3[2], 1)}\'dir. M1\'in en yoğun kesimi Batıkent – Ostim arasıdır: okul dönemi hafta içi bir günde saatte {h("M1")} yolcu')
    s(f'the Ring together carry {i(sum(r[l][6] for l in ("M5", "M7", "R")) * 1000)}, and most between Ostim OSB and İvedik OSB ({h("M7")} an hour). Ankaray carries {k("A")}. The light rail lines in Sincan and Altındağ carry {k("T4")} and {k("T3")} a day', f'Halka birlikte {i(sum(r[l][6] for l in ("M5", "M7", "R")) * 1000)} biniş taşır; en yoğun kesim Ostim OSB – İvedik OSB arasıdır (saatte {h("M7")}). Ankaray {k("A")} biniş taşır. Sincan ve Altındağ hafif raylıları yoğun konutlardan geçerek günde {k("T4")} ve {k("T3")} biniş')
    s(f'Karapürçek {E("karapurcek9")}, Güneşevler–Solfasol {E("gunesevler9")}, Osmanlı {E("osmanliL")}', f'Karapürçek {E("karapurcek9")}, Güneşevler–Solfasol {E("gunesevler9")}, Osmanlı {E("osmanliL")}')
    s(f'The Etlik–Mamak tram carries {k("T2")} and the M10 light metro {k("M10")}. M3 carries {k("M3")} and the Airport Express {k("AX")}; Esenboğa station has {E("esenboga")} entries a day. The Çayyolu light rail carries {k("T6")}, the Gölbaşı light rail {k("T9")}, the Yapracık light rail {k("T8")}, the Çubuk light rail {k("T1")} and the Akyurt light rail {k("T10")}.', f'Etlik–Mamak tramvayı {k("T2")}, M10 hafif metrosu {k("M10")} biniş taşır. M3 {k("M3")}, Havalimanı Ekspresi {k("AX")} biniş taşır; Esenboğa istasyonunda günde {E("esenboga")} giriş olur. Çayyolu hafif raylısı {k("T6")}, Gölbaşı {k("T9")}, Yapracık {k("T8")}, Çubuk {k("T1")}, Akyurt hafif raylısı {k("T10")} biniş')
    o.append(i(T[0])); o.append(i(sec["M6|karakaya7"]["trips"])); o.append(f'{i(T[1])}'); o.append(f'{i(T[2])}'); o.append(f'{i(T[3])}'); o.append(f'{i(C)}')
    c = D["changes"]; g_ = lambda x: i(c[x])
    s(f'{g_("gar")} a day at Gar, {g_("siteler")} at Siteler and {g_("havaduragi")} at Havadurağı', f'günde Gar\'da {g_("gar")}, Siteler\'de {g_("siteler")}, Havadurağı\'nda {g_("havaduragi")}'); s(f'Gar, Siteler and Havadurağı handle {g_("gar")}, {g_("siteler")} and {g_("havaduragi")}', f'Gar, Siteler ve Havadurağı günde {g_("gar")}, {g_("siteler")} ve {g_("havaduragi")}')
    hs = lambda x, a_: round(100 * D["station_why"][x][a_] / sum(D["station_why"][x])); bi, et = "bsh", "etlik"
    s(f'In 2053 {hs(bi, 3)}% of the {E(bi)} entries a day at Bilkent Şehir Hastanesi station are for health and {hs(bi, 0)}% for work. Etlik\'s M6 station has {E(et)} entries, {hs(et, 3)}% of them', f'günlük {E(bi)} girişin %{hs(bi, 3)}\'{ek(hs(bi, 3))} sağlık, %{hs(bi, 0)}\'{ek(hs(bi, 0))} iş içindir. Etlik\'in M6 istasyonunda {E(et)} giriş olur; bunların %{hs(et, 3)}\'{ek(hs(et, 3))} sağlık')
    s(f'has {E("saray3")} entries a day', f'günlük girişi {E("saray3")} olur')
    A("M1|torekent", "it adds {0} trips a day at {1} of", "günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti {1}'dır. Kazan"); A("T5|", "It adds {0} trips a day at about {1} of", "Günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti yaklaşık {1}'dır. Bunun")
    A("M7|natoyolu", "phase 3 and adds {0} trips a day at {1} of", "açılır ve günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti {1}'dır."); A("M5|seyhsamil", "Şeyh Şamil, and adds {0} trips a day at {1} of", "açılır ve günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti {1}'dır. M1'e")
    A("M9|iveosb", "as a whole adds {0} at {1} of", "bütünü {0} yolculuk ekler (yeni yolculuk başına {1} yapım"); A("M9|dogantepe9", "the section adds {0} at {1}", "bu kesim {0} yolculuk ekler ({1})"); A("T4|havaduragi", "is fullest; they add {0} trips a day at {1} of", "ulaştırır; günde {0} yolculuk ekler ve yeni yolculuk başına yapım maliyeti {1}'dır"); A("T4|etimesgut", "east of Elvan adds {0} trips a day at {1} of", "doğusundaki kesim günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti {1}'dır")
    A("T11|", "It adds {0} trips a day at {1} of construction per extra trip. The valley", "Hat günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti {1}'dır"); A("T12|", "It adds {0} trips a day at {1} of construction per extra trip. Going", "Günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti {1}'dır. Hattı"); A("T13|", "It adds {0} trips a day at {1} of construction per extra trip. Closing", "Günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti {1}'dır. Halkayı")
    A("TF1|sentepeG", "This adds {0} trips a day at {1} of", "Bu kesim günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti {1}'dır")
    for l, en, t_ in (("TF4", "The gondola adds {0} trips a day at about {1} of construction per extra trip and opens in phase 3", "Teleferik günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti yaklaşık {1} olur. 3."), ("TF2", "adds {0} trips a day at about {1} of", "günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti yaklaşık {1} olur. 2."), ("TF3", "The gondola adds {0} trips a day at about {1} of construction per extra trip and opens in phase 2", "Teleferik günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti yaklaşık {1} olur. M2")):
        v = sec[l + "|"]; a_, b_ = per(v["trips"], *v["cost"]); s(en.format(i(round(v["trips"], -2)), f"${f(a_, 1)}–{f(b_, 1)}"), t_.format(i(round(v["trips"], -2)), f"{f(a_, 1)}–{f(b_, 1)} $"))
    g = -D["tests"]["Without M2 north in phase 2"][1], -D["tests"]["M6 without M2 north, 2053"][1]
    s(f'adds {i(g[0])} trips a day in 2038 and {i(g[1])} in 2053', f'2038\'de günde {i(g[0])}, yakınından M9\'un geçtiği 2053\'te ise {i(g[1])} yolculuk')
    s(f'with {k("T6")} boardings a day', f'günde {k("T6")} biniş. Koru')
    return [x for x in o if x is not None]
