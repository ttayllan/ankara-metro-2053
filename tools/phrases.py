"""Phrases on the plan pages that carry the model's figures. strings(D, lang) gives them in a fixed order; fill.py swaps the old ones for the new."""
from fill import N, ORDER, full
CB = {"1": (7.7962, 11.8246), "24": (28.01688, 43.7628)}                                 # construction cost of phase 1 and of phases 2-4, billion $
def per(trips, lo, hi, d=0): f = lambda v: v * 1e9 * .0725 / (trips * 365); return f(lo), f(hi)
def ek(n):
    """The Turkish possessive ending of a number: %22'si, %16'sı."""
    n = int(n)
    if n % 10: return " i si ü ü i sı si i u".split(" ")[n % 10]
    if n % 100: return " u si u ı si ı i i ı".split(" ")[n // 10 % 10]
    return "ü" if n else "ı"
def names(l, tr): return {"B1": "Başkentray", "R": "Halka" if tr else "the Ring"}.get(l, l)
def strings(D, lang, km):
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
        v = pk[l]; g = D["loop"].get(l, v); cap = {"AX": 5000}.get(l, g["capacity"])
        if l != "TF1": o.append(f'{i(g["load"])}–{i(g["high"])} ({pp(round(100 * g["load"] / cap), round(100 * g["high"] / cap))})')
    F = {l: full(D, l) for l in ORDER}
    s(f'then: {f(D["all_high"] / 1e6, 2)} {Mi} trips a day in 2053'.replace("then: ", ""), f'günde {f(D["all_high"] / 1e6, 2)} {Mi} yolculuk, aralığın üst ucu')
    s(f'Başkentray is {F["B1"][0]}% full between', f'arasında %{F["B1"][0]} doludur')
    a, m = pk["A"], pk["M1"]
    s(f'{i(a["years"][1])} an hour on Ankaray in 2032 and {i(m["years"][2])} on M1 in 2038, against {i(a["load"])} and {i(m["load"])} in 2053', f'Ankaray 2032\'de saatte {i(a["years"][1])}, M1 2038\'de {i(m["years"][2])} yolcu; 2053\'te bu değerler {i(a["load"])} ve {i(m["load"])} olur')
    e = D["branch"]["early"]; P = lambda x: round(100 * e[x]); hi = sorted(((v[1], l) for l, v in F.items() if l not in ("B1", "M3") and not l.startswith("TF")), reverse=True)[:3]; mid = sorted(((v[0], l) for l, v in F.items() if not l.startswith("TF")), reverse=True)[:4]
    s(f'Başkentray ({F["B1"][1]}%) and M3 ({F["M3"][1]}%), whose tracks take no more trains; ' + "{} ({}%), {} ({}%) and {} ({}%) come next".format(*(x for v, l in hi for x in (names(l, 0), v))), f'Başkentray (%{F["B1"][1]}) ve M3 (%{F["M3"][1]}) dışında')
    if tr: o.append("Ardından {} (%{}), {} (%{}) ve {} (%{}) gelir.".format(*(x for v, l in hi for x in (names(l, 1), v))))
    s(f'the fullest lines are {names(mid[0][1], 0)} ({mid[0][0]}%) and {names(mid[1][1], 0)} ({mid[1][0]}%)', f'en dolu hatlar {names(mid[0][1], 1)} (%{mid[0][0]}) ve {names(mid[1][1], 1)} (%{mid[1][0]}) olur')
    s(f'reaches {P("A|2032")}% of its capacity in 2032 and {P("A|2038")}% in 2038, M1 {P("M1|2032")}% in 2032 and M3 {P("M3|2038")}% in 2038', "kapasitesinin %{}'{}na, 2038'de %{}'{}na, M1 2032'de %{}'{}ne, M3 2038'de %{}'{}ne".format(*(x for z_ in ("A|2032", "A|2038", "M1|2032", "M3|2038") for x in (P(z_), ek(P(z_))))))
    s(f'bring about {i(round(-D["alt"]["no_walk_links"], -2))} trips a day in 2053, and Kızılay handles {i(round(D["changes"]["kizilay"], -2))} changes', f'günde yaklaşık {i(round(-D["alt"]["no_walk_links"], -2))} yolculuk getirir; Kızılay')
    # supply
    S = D["supply"]["2053"]; sm = D["summer"]; m12 = D["extra"]["m12"]
    s(f'{S["n"] - 3}</td></tr></tfoot>', f'{S["n"] - 3}</td></tr></tfoot>')
    for y in ("2032", "2038", "2046", "2053"): v = D["supply"][y]; s(f'{v["n"]} trains, {i(v["cars"])} cars', f'{v["n"]} tren, {i(v["cars"])} vagon')
    s(f'needs about {i(round(sm["fleet"], -1))} cars at peak instead of {i(S["cars"])} and saves about ${round(sm["saving"] / 1e6)} million', f'zirvede {i(S["cars"])} yerine yaklaşık {i(round(sm["fleet"], -1))} vagon gerekir ve işletme maliyetinden yılda yaklaşık {round(sm["saving"] / 1e6)} milyon $')
    s(f'needs {S["n"]} trains and {i(S["cars"])} cars at peak in 2053, and costs about ${f(S["run"] / 1e9, 2)} bn a year to run plus ${f(S["fleet"] / 1e9, 2)} bn', f'zirvede {S["n"]} tren ve {i(S["cars"])} vagon gerektirir; işletme maliyeti yılda yaklaşık {f(S["run"] / 1e9, 2)} milyar $, filo maliyeti {f(S["fleet"] / 1e9, 2)} milyar $')
    s(f'would need {m12["n"]} trains and about ${f((m12["run"] + m12["fleet"]) / 1e9, 2)} bn a year more, for about {i(m12["trips"])} more', f'çalıştırmak {m12["n"]} tren ve yılda yaklaşık {f((m12["run"] + m12["fleet"]) / 1e9, 2)} milyar $ fazlası ister; karşılığında günde yaklaşık {i(m12["trips"])} yolculuk')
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
    s(f'gives {B("2053")} boardings a trip in 2053, against {B("2025")} today', f'biniş 2053\'te {B("2053")}, bugün {B("2025")} olur')
    w5, w3 = D["why"]["2025"], D["why"]["2053"]
    for a_, b_ in zip(w5, w3): o.append(f'<td class="num">{p(round(100 * a_))}</td><td class="num">{p(round(100 * b_))}</td></tr>')
    bw = D["station_why"]["bilkenth"] if "bilkenth" in D["station_why"] else None
    # car
    c5, c3 = D["compete"]["2025"], D["compete"]["2053"]; ch = D["buses"]["change"]; wd = round(100 * c3["bycar"]); R = lambda v: round(100 * v)
    s(f'about {R(ch["cars"])}% more cars in 2053 but about {R(ch["car"])}% more car trips, against {R(ch["car_without"])}% more if there were no rail, because {wd}% of rail riders', f'yaklaşık %{R(ch["cars"])} daha fazla otomobil olur, ama otomobil yolculukları yaklaşık %{R(ch["car"])} artar; raylı sistem olmasaydı artış %{R(ch["car_without"])} olurdu. Çünkü raylı yolcuların %{wd}')
    s(f'on {R(c5["faster"])}% of rail trips today and {R(c3["faster"])}% in 2053, when a rail trip takes {round(c3["rail"])} minutes, counting waits twice, against {round(c3["car"])} by car and {round(c3["bus"])} by bus', f'bugün raylı yolculukların %{R(c5["faster"])}\'{ek(R(c5["faster"]))}n{"da" if ek(R(c5["faster"]))[-1] in "ıu" else "de"}, 2053\'te %{R(c3["faster"])}\'{ek(R(c3["faster"]))}n{"da" if ek(R(c3["faster"]))[-1] in "ıu" else "de"} daha hızlıdır; 2053\'te bir raylı yolculuk, bekleme iki kat sayılarak, {round(c3["rail"])} dakika sürer, otomobille {round(c3["car"])}, otobüsle {round(c3["bus"])} dakika')
    if not tr: o.append(f'Of those trips rail carries {R(c3["share"][0])}%, the car {R(c3["share"][1])}% and buses {R(c3["share"][2])}%')
    else: o.append(f'Bu yolculukların %{R(c3["share"][0])}\'i raylı sistemle, %{R(c3["share"][1])}\'i otomobille, %{R(c3["share"][2])}\'i otobüsle')
    bd = lambda c: f(D["board"][c] * 365 / 1e6, 2)
    s(f'average {f(q["2053"]["km"], 1)} km, against {f(q["2025"]["km"], 1)} km today, and {B("2053")} boardings, so counting every boarding gives {bd(6)} billion a year ({bd(7)}–{bd(8)} billion), at {i(dens(6))} boardings per km a day on metro and light rail and {i(db(6))} on Başkentray ({i(dens(4))} and {i(db(4))} with', f'bugünkü {f(q["2025"]["km"], 1)} km\'ye karşı ortalama {f(q["2053"]["km"], 1)} km ve {B("2053")} biniştir; her biniş sayılırsa yılda {bd(6)} milyar biniş ({bd(7)}–{bd(8)} milyar) eder; km başına günde metro ve hafif raylıda {i(dens(6))}, Başkentray\'da {i(db(6))} biniş (bugünkü tarifelerle {i(dens(4))} ve {i(db(4))})')
    e_ = D["perf"]
    s(f'M1 carries {f(e_["M1"], 1)} times what the model expects and Ankaray {f(e_["A"], 1)}, but the Keçiören line {f(e_["M2"], 1)} and Başkentray {f(e_["B1"], 1)}', f'M1 modelin beklediğinin {f(e_["M1"], 1)} katını, Ankaray {f(e_["A"], 1)} katını, Keçiören hattı ise {f(e_["M2"], 1)}, Başkentray {f(e_["B1"], 1)} katını')
    s(f'{f(e_["metro"], 2)} times the model\'s average', f'ortalamasının {f(e_["metro"], 2)} katı')
    y_ = lambda c: round(T[c] * 365 / 6.88e6)
    s(f'gives {i(C * 365 / 1e6)} million trips a year in 2053, {y_(6)} per resident ({y_(7)}–{y_(8)})', f'yılda {i(C * 365 / 1e6)} milyon yolculuk, kişi başına {y_(6)} eder ({y_(7)}–{y_(8)})')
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
    s(f'+{f((T[5] - T[4]) / 1e6, 3)} M trips a day', f'+{f((T[5] - T[4]) / 1e6, 3)} milyon yolculuk'); s(f'+{f((T[6] - T[5]) / 1e6, 3)} M trips a day', f'+{f((T[6] - T[5]) / 1e6, 3)} milyon yolculuk')
    s(f'{f(D["buses"]["reform"] / 1e6, 3)} M of them from direct buses', f'bunun {f(D["buses"]["reform"] / 1e6, 3)} milyonu')
    s(f'which adds {i(-D["alt"]["changes_5"])} trips a day', f'günde {i(-D["alt"]["changes_5"])} yolculuk ekler. Bunun')
    w4 = D["within45"]; s(f'about {f(w4[1] / 1e6, 1)} million residents, jobs and students within 45 minutes, against {f(w4[0] / 1e6, 1)} million', f'45 dakikada yaklaşık {f(w4[1] / 1e6, 1)} milyon sakin, iş ve öğrenciye ulaşılır; bugün {f(w4[0] / 1e6, 1)} milyon')
    s(f'Riders.</b> {f(C / 1e6, 3)} million trips a day and {i(C * 365 / 1e6)} million a year in 2053, {f(C / T[0], 1)} times today; {f(T[2] / 1e6, 3)} million', f'2053\'te günde {f(C / 1e6, 3)} milyon, yılda {i(C * 365 / 1e6)} milyon yolculuk, bugünün {f(C / T[0], 1)} katı; 2038\'de bile günde {f(T[2] / 1e6, 3)} milyon')
    nw = (C - T[0]) * 1.19 / 1e6
    s(f'{wd}% of rail riders in 2053 would drive if there were no rail; the figures here take {wd}–30% of the new trips. That is {f(nw * c3["bycar"], 2)}–{f(nw * .3, 2)} million', f'yolcularının %{wd}\'{ek(wd)}, raylı sistem olmasa otomobil kullanırdı; buradaki rakamlar yeni yolculukların %{wd}–30\'unu alır. Bu, her hafta içi günü {f(nw * c3["bycar"], 2)}–{f(nw * .3, 2)} milyon')
    p1, p2 = per(T[1] - T[0], *CB["1"]), per(C - T[1], *CB["24"])
    s(f'Phase 1 costs ${f(p1[0], 2)}–{f(p1[1], 2)} to build per extra trip, phases 2–4 ${f(p2[0], 2)}–{f(p2[1], 2)}.', f'yolculuk başına {f(p1[0], 2)}–{f(p1[1], 2)} $, 2–4. aşamalar {f(p2[0], 2)}–{f(p2[1], 2)} $'); s(f'against ${f(p2[0], 2)}–{f(p2[1], 2)} for phases', f'bütünü için bu {f(p2[0], 2)}–{f(p2[1], 2)} $')
    s(f'its low end is {i(T[7] * 365 / 1e6)} million', f'alt ucu yılda {i(T[7] * 365 / 1e6)} milyon'); o.append(D["lowg"]["worst_en" if not tr else "worst_tr"])
    s(f'${f(S["run"] / 1e9, 2)} bn a year against', f'Yılda {f(S["run"] / 1e9, 2)} milyar $ maliyete')
    # sections with their cost per extra trip
    def z(kk): v = sec[kk]; lo, hi = (round(x) for x in v["per"]); return i(v["trips"]), (f"{lo}–{hi} $" if tr else f"${lo}–{hi}") if lo != hi else (f"{lo} $" if tr else f"${lo}")
    Z = {kk: z(kk) for kk in sec if sec[kk]["cost"] and sec[kk]["trips"] > 500}
    A = lambda kk, en, t_: s(en.format(*Z[kk]), t_.format(*Z[kk]))
    A("A|odtum", "to ODTÜ Merkez {0} trips a day at {1} of", "ODTÜ Merkez ucu günde {0} yolculuk (yeni yolculuk başına {1} yapım"); A("M8|iveosb", "north of Söğütözü {0} at {1}", "kuzeyi {0} ({1})"); A("A|natoyolu", "Ankaray to Kayaş {0} at {1}", "Kayaş ucu {0} ({1})"); A("M4|devletmh", "to TUSAŞ {0} at {1}", "TUSAŞ kesimi {0} ({1})"); A("M1|dodurga1", "M1 to Dodurga {0} at {1}", "Dodurga ucu {0} ({1})"); A("M2|ilkbahar", "to Kırkkonaklar {0} at {1}", "Kırkkonaklar ucu {0} ({1})")
    A("M6|karakaya7", "Bağlum, adds {0} at {1}", "Bağlum {0} yolculuk ekler ({1})"); A("T9|", "Akyurt adds {0} at {1}", "kişi olduğunda {0} ({1})"); A("T8|", "Gölbaşı {0} at {1}", "sürdürürse {0} ({1})"); A("T7|", "Yapracık {0} at {1}", "dolarsa {0} ({1})"); A("T1|", "official plan, {0} at {1}", "olan Çubuk {0} ({1})")
    s(f'carry {k("T2")} and {k("T6")} boardings a day but add only {Z["T2|"][0]} and {Z["T6|"][0]} new', f'günde {k("T2")} ve {k("T6")} biniş taşır, ama yalnızca {Z["T2|"][0]} ve {Z["T6|"][0]} yeni')
    A("T11|", "The whole line adds {0} trips a day at {1} of", "Hattın tamamı günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti {1}'dır"); A("T11|susuz11", "alone add {0} at {1} and", "10,6 km {0} yolculuk ekler, yolculuk başına {1}'a mal olur"); A("T6|kuyubasi", "add {0} trips a day at {1} of construction per extra trip. The closed", "yeni yolculuk başına {1} yapım maliyetiyle günde {0} yolculuk")
    # riders by line and station
    E = lambda x: i(D["stations"][x][2]); h = lambda l: f'{i(D["loop"].get(l, pk[l])["load"])}–{i(D["loop"].get(l, pk[l])["high"])}'
    b3 = sorted((l for l in r if l != "AX"), key=lambda l: -r[l][6])[:3]; s(f'{names(b3[0], 0)}, {names(b3[1], 0)} and {names(b3[2], 0)} are the busiest lines, with {k(b3[0])}, {k(b3[1])} and {k(b3[2])} boardings a day. M1 peaks between Batıkent and Ostim, at {h("M1")} passengers', f'günde {k(b3[0])}, {k(b3[1])} ve {k(b3[2])} binişle {names(b3[0], 1)}, {names(b3[1], 1)} ve {names(b3[2], 1)}\'dir. M1\'in en yoğun kesimi Batıkent – Ostim arasıdır: okul dönemi hafta içi bir günde saatte {h("M1")} yolcu')
    s(f'the Ring together carry {i(sum(r[l][6] for l in ("M5", "M7", "R")) * 1000)}, and most between Ostim OSB and İvedik OSB ({h("M7")} an hour). Ankaray carries {k("A")}. The light rail lines in Sincan and Altındağ carry {k("T4")} and {k("T3")} a day', f'Halka birlikte {i(sum(r[l][6] for l in ("M5", "M7", "R")) * 1000)} biniş taşır; en yoğun kesim Ostim OSB – İvedik OSB arasıdır (saatte {h("M7")}). Ankaray {k("A")} biniş taşır. Sincan ve Altındağ hafif raylıları yoğun konutlardan geçerek günde {k("T4")} ve {k("T3")} biniş')
    s(f'Karapürçek {E("karapurcek9")}, Güneşevler–Solfasol {E("gunesevler9")}, Osmanlı {E("osmanliL")}', f'Karapürçek {E("karapurcek9")}, Güneşevler–Solfasol {E("gunesevler9")}, Osmanlı {E("osmanliL")}')
    s(f'trams carry {k("T2")} (Etlik–Mamak) and {k("T6")} (Ehlibeyt–Bademlik). M3 carries {k("M3")} and the Airport Express {k("AX")}; Esenboğa station has {E("esenboga")} entries a day. The Çayyolu light rail carries {k("T5")}, the Gölbaşı light rail {k("T8")}, the Yapracık light rail {k("T7")}, the Çubuk light rail {k("T1")} and the Akyurt light rail {k("T9")}.', f'tramvaylar {k("T2")} (Etlik–Mamak) ve {k("T6")} (Ehlibeyt–Bademlik) biniş taşır. M3 {k("M3")}, Havalimanı Ekspresi {k("AX")} biniş taşır; Esenboğa istasyonunda günde {E("esenboga")} giriş olur. Çayyolu hafif raylısı {k("T5")}, Gölbaşı {k("T8")}, Yapracık {k("T7")}, Çubuk {k("T1")}, Akyurt hafif raylısı {k("T9")} biniş')
    o.append(i(T[0])); o.append(i(sec["M6|karakaya7"]["trips"])); o.append(f'{i(T[1])}'); o.append(f'{i(T[2])}'); o.append(f'{i(T[3])}'); o.append(f'{i(C)}')
    c = D["changes"]; g_ = lambda x: i(c[x])
    s(f'{g_("gar")} a day at Gar, {g_("siteler")} at Siteler and {g_("batikent")} at Batıkent', f'günde Gar\'da {g_("gar")}, Siteler\'de {g_("siteler")}, Batıkent\'te {g_("batikent")}'); s(f'Gar, Siteler and Batıkent handle {g_("gar")}, {g_("siteler")} and {g_("batikent")}', f'Gar, Siteler ve Batıkent günde {g_("gar")}, {g_("siteler")} ve {g_("batikent")}')
    hs = lambda x, a_: round(100 * D["station_why"][x][a_] / sum(D["station_why"][x])); bi, et = "bsh", "etlik"
    s(f'In 2053 {hs(bi, 3)}% of the {E(bi)} entries a day at Bilkent Şehir Hastanesi station are for health and {hs(bi, 0)}% for work. Etlik\'s M6 station has {E(et)} entries, {hs(et, 3)}% of them', f'günlük {E(bi)} girişin %{hs(bi, 3)}\'i sağlık, %{hs(bi, 0)}\'i iş içindir. Etlik\'in M6 istasyonunda {E(et)} giriş olur; bunların %{hs(et, 3)}')
    s(f'have {E("baraj3")} and {E("saray3")} entries a day', f'günlük girişleri {E("baraj3")} ve {E("saray3")} olur')
    A("M1|torekent", "it adds {0} trips a day at {1} of", "günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti {1}'dır. Kazan"); A("T10|", "It adds {0} trips a day at about {1} of", "Günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti yaklaşık {1}'dır. Bunun")
    A("M7|natoyolu", "phase 3 and adds {0} trips a day at {1} of", "açılır ve günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti {1}'dır."); A("M5|seyhsamil", "Şeyh Şamil, and adds {0} trips a day at {1} of", "açılır ve günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti {1}'dır. M1'e")
    A("M9|iveosb", "as a whole adds {0} at {1} of", "bütünü {0} yolculuk ekler (yeni yolculuk başına {1} yapım"); A("M9|dogantepe9", "the section adds {0} at {1}", "bu kesim {0} yolculuk ekler ({1})"); A("T4|etimesgut", "east of Ahimesut adds {0} trips a day at {1} of", "doğusundaki kesim günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti {1}'dır")
    A("T12|", "It adds {0} trips a day at {1} of construction per extra trip. The valley", "Hat günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti {1}'dır"); A("T13|", "It adds {0} trips a day at {1} of construction per extra trip. Going", "Günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti {1}'dır. Hattı"); A("T14|", "It adds {0} trips a day at {1} of construction per extra trip. Closing", "Günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti {1}'dır. Halkayı")
    A("TF1|sentepeG", "This adds {0} trips a day at {1} of", "Bu kesim günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti {1}'dır")
    for l, en, t_ in (("TF2", "The gondola adds {0} trips a day at about {1} of construction per extra trip and opens in phase 3", "Teleferik günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti yaklaşık {1} olur. 3."), ("TF3", "adds {0} trips a day at about {1} of", "günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti yaklaşık {1} olur. 2."), ("TF4", "The gondola adds {0} trips a day at about {1} of construction per extra trip and opens in phase 2", "Teleferik günde {0} yolculuk ekler; yeni yolculuk başına yapım maliyeti yaklaşık {1} olur. M2")):
        v = sec[l + "|"]; a_, b_ = per(v["trips"], *v["cost"]); s(en.format(i(round(v["trips"], -2)), f"${f(a_, 1)}–{f(b_, 1)}"), t_.format(i(round(v["trips"], -2)), f"{f(a_, 1)}–{f(b_, 1)} $"))
    g = -D["tests"]["Without M2 north in phase 2"][1], -D["tests"]["M6 without M2 north, 2053"][1]
    s(f'adds {i(g[0])} trips a day in 2038 and {i(g[1])} in 2053', f'2038\'de günde {i(g[0])}, yakınından M9\'un geçtiği 2053\'te ise {i(g[1])} yolculuk')
    s(f'with {k("T5")} boardings a day', f'günde {k("T5")} biniş. Koru')
    return [x for x in o if x is not None]
