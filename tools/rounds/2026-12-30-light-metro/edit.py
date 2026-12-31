"""The round's page changes: M10 (the T6 tram as a light metro), the new M9 and T2, and TF2's new end, on the schematic, in the lists and tables, and in the texts. Runs on en1.html and tr1.html after lengths.py and before fill.py, which puts in the new figures; the figures written here are the old ones, except where D is used."""
import json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", ".."))
from paths import WORK as W
import fill, texts
from fill import N, full
A, D = fill.load(W + "m0"), fill.load(W + "model"); L = D["net"]["lines"]; S = D["net"]["stations"]; H53 = D["TT"]["2053"]; STOPS = lambda l: [s for s, _ in L[l]["stops"]]
LINE = dict(M9=STOPS("M9"), M10=STOPS("M10"), T2=STOPS("T2"))
GONE = "akdenizcd anitmeydani bentderesi dalgic dumlupinar etlikt hacibayram karsiyakam9 mayis19 tepebasi varlik yukaribahceli".split()
# the schematic: every line runs level, upright or at 45 degrees
XYN = dict(ivedikkoy=[625, 610], avcilar9=[680, 610], sentepeG=[755, 595], kubilay9=[782, 595], esertepe9=[920, 480], atapark9=[990, 480], kuscagiz9=[1068, 508], yesiltepe9=[1284, 580], yesiloz9=[1325, 580], yildiztepe9=[1370, 580], orhank9=[1590, 645], feridun9=[1645, 645], besik9=[1700, 645],
           iskitler=[1096, 844], gulhane=[1110, 750], etlikmeydani=[1077, 717], tevfiksaglam=[1043, 683], anitkabir=[1070, 1162], bahceli6=[1070, 1141], mayis6=[1022, 585], tepe6=[1084, 585], meteoroloji=[1190, 766], yakacik=[1156, 630],
           kasalar=[1000, 750], asagieglence=[1055, 750], ziraat=[1160, 780], cankiri2=[1250, 810], ulusM=[1340, 870], denizciler=[1382, 885], hamamonu=[1415, 885], ulucanlar=[1488, 885])
PATH = dict(M9=["iveosb", [610, 610], "ivedikkoy", "avcilar9", [767, 610], "kubilay9", "yayla", [897, 480], "esertepe9", "atapark9", [1040, 480], "kuscagiz9", "sehitler", "adnanm9", [1198, 550], [1228, 580], "kuzeyankara", "yesiltepe9", "yesiloz9", "yildiztepe9", "dogantepe9", [1500, 580], [1565, 645], "orhank9", "feridun9", "besik9", [1725, 645], "karapurcek9"],
            M10=["ehlibeyt", "oguzlar6", [1032, 1248], "nasuhakar", "millikut", "anitkabir", "bahceli6", "besevler", "gaziu", "hipodrom", "akkopru", "iskitler", [1110, 830], "gulhane", "etlikmeydani", "tevfiksaglam", "incirli", [970, 610], "kolayli", [970, 595], [980, 585], "mayis6", "tepe6", [1095, 585], [1140, 630], "yakacik", "kuyubasi", "adnanm9", "kosk6", "bademlik6"],
            T2=["etlikm", [960, 750], "kasalar", "asagieglence", "gulhane", [1130, 750], "ziraat", "diskapi", "cankiri2", [1280, 810], "ulusM", [1355, 885], "denizciler", "hamamonu", "ulucanlar", [1490, 885], "demirb", "gulveren", "dirilis", [1620, 855], "mebs", [1685, 855], "huseyingazi", [1675, 895], "harman", [1675, 965], "mamak"])
LABEL = dict(kubilayG="W", cobanogluG="W", sentepeG="NWs", kubilay9="SEs", sentepe="NW", gulhane="NE", kasalar="N0", asagieglence="S0", ivedikkoy="N0", avcilar9="N0", iskitler="E", etlikmeydani="W", tevfiksaglam="W", mayis6="N0", tepe6="N0", esertepe9="N0", atapark9="N0",
             cankiri2="N0", denizciler="S0", hamamonu="N0", ulucanlar="N0", besik9="N0s", yesiloz9="S0", yesiltepe9="N0", kuzeyankara="SEs")               # where the names stand
J = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
for l, p in PATH.items(): assert [x for x in p if isinstance(x, str)] == LINE[l], l
def swap(t, a, b, n=1): assert t.count(a) == n, (t.count(a), a[:140]); return t.replace(a, b)
def rx(t, a, b, n=1): t, k = re.subn(a, lambda m: b(m) if callable(b) else b, t, flags=re.S); assert k == n, (k, a[:120]); return t
def obj(t, a, f):
    """Changes the JSON value that follows a."""
    i = t.index(a) + len(a); o, k = json.JSONDecoder().raw_decode(t[i:]); return t[:i] + J(f(o)) + t[i + k:]
def after(o, k, new):
    v = o.pop(new); r = {}
    for q, x in o.items():
        r[q] = x
        if q == k: r[new] = v
    return r
def move(t, start, fin, row):
    """In t[start:fin], the piece that row(line) matches for M10 goes behind M9's."""
    i = t.index(start); j = t.index(fin, i); s = t[i:j]; m = re.search(row("M10"), s, re.S)[0]; s = s.replace(m, "", 1); k = re.search(row("M9"), s, re.S)[0]; return t[:i] + s.replace(k, k + m, 1) + t[j:]
def data(t, en):
    tr = not en
    # lines
    t = rx(t, r'(\n  M9:  \{ badge: "M9", name: )"[^"]+"', lambda m: m[1] + '"İvedik OSB – Şentepe Doğu – Şehitler – Kuzey Ankara – Doğantepe – Karapürçek"')
    t = rx(t, r'(\n  T2:  \{ badge: "T2", name: )"[^"]+"', lambda m: m[1] + ('"Etlik–Mamak tram: Etlik – Gülhane – Dışkapı – Ulus – Demirlibahçe – Hüseyingazi – Mamak"' if en else '"Etlik–Mamak tramvayı: Etlik – Gülhane – Dışkapı – Ulus – Demirlibahçe – Hüseyingazi – Mamak"'))
    t = rx(t, r'\n  M10:  \{[^\n]+', f'\n  M10: {{ badge: "M10", name: "Ehlibeyt – Millî Kütüphane – Beşevler – Akköprü – Gülhane – İncirli – Kuyubaşı – Bademlik", short: "{"Light metro" if en else "Hafif metro"}", color: "--l-t7" }},')
    t = move(t, "const LINES = {", "\n};", lambda l: rf"\n  {l}:[^\n]+")
    # stations
    i = t.index("const G = {"); j = t.index("\n};", i); g = t[i:j]
    for s in GONE: g = rx(g, rf'(?<![\w])\s*{s}: \[[^\]]*\],?', "")
    for l in LINE:
        for s in [*LINE[l], "ehlibeyt", "kolayli"]:
            v = S[s]; q = f'{s}: [{v["lat"]:.4f}, {v["lon"]:.4f}, '
            if re.search(rf"(?<!\w){s}: \[", g): g = rx(g, rf"(?<!\w){s}: \[[\d.]+, [\d.]+, ", q)
            else: g = g.rstrip().rstrip(",") + f',\n  {q}"{v["name"]}", "{"in" if s == "ulusM" else "i"}"]'
    g = swap(g, '"Etlik Şehir Hastanesi", "n"]', '"Etlik Şehir Hastanesi"]'); t = t[:i] + g + t[j:]
    t = obj(t, "const XY = ", lambda o: {**{k: v for k, v in o.items() if k not in GONE}, **XYN})
    t = swap(t, 'const LINKS = [["sentepe", "sentepeGM"], ["etlik", "etlikt"],', 'const LINKS = [["sentepe", "sentepeGM"], ["kubilay9", "sentepeG"], ["ulus", "ulusM"],')
    for l, p in PATH.items(): t = rx(t, rf'\n  \["{l}", "pr", \[.*?\]\](?=,\n)', f'\n  ["{l}", "pr", {J(p)}]')
    for l, s in LINE.items(): t = rx(t, rf'\n  {l}: \["[^\n]+\],', f"\n  {l}: {J(s)},")
    i = t.index("const ORDER = {"); t = t[:i] + move(t[i:], "const ORDER = {", "\n};", lambda l: rf"\n  {l}: \[[^\n]+")
    t = swap(t, ' eryaman: "YHT', ' kubilay9: "Walking link to Şentepe Teleferik (TF1), 4 minutes", sentepeG: "Walking link to Şentepe Doğu (M9), 4 minutes", ulus: "Walking link to Ulus on the tram (T2), 6 minutes", ulusM: "Walking link to Ulus on M1, 6 minutes", eryaman: "YHT' if en else ' kubilay9: "Şentepe Teleferik\'e (TF1) yürüyüş bağlantısı, 4 dakika", sentepeG: "Şentepe Doğu\'ya (M9) yürüyüş bağlantısı, 4 dakika", ulus: "Tramvayın (T2) Ulus durağına yürüyüş bağlantısı, 6 dakika", ulusM: "M1\'in Ulus istasyonuna yürüyüş bağlantısı, 6 dakika", eryaman: "YHT')
    # drawing: order, badges, labels
    t = swap(t, '"T2", "M10", "T4", "T5", "M4"', '"T2", "T4", "T5", "M4"'); t = swap(t, '"M6", "M9", "A", "M8"', '"M6", "M9", "M10", "A", "M8"')
    t = swap(t, '"T2|etlikm": [1247, 793]', '"T2|etlikm": [1264, 838]'); t = swap(t, '"TF1|yenimahalle": [734, 616]', '"TF1|yenimahalle": [755, 442]')
    i = t.index("const FORCE = {"); j = t.index("};", i); t = t[:i] + re.sub(rf'(?<!\w)(?:{"|".join(GONE)}): "\w+",? ?', "", t[i:j]) + t[j:]
    for k, v in LABEL.items(): i = t.index("const FORCE = {"); j = t.index("};", i); t = t[:i] + re.sub(rf'(?<!\w){k}: "\w+",? ?', "", t[i:j]).replace("const FORCE = {", f'const FORCE = {{ {k}: "{v}",', 1) + t[j:]
    # register
    n = lambda l, *shared: str(len(LINE[l]) - len(shared)); own = dict(M9=n("M9", "iveosb", "yayla", "sehitler", "kuzeyankara", "yildiztepe9", "karapurcek9"), M10=n("M10", "ehlibeyt", "millikut", "besevler", "hipodrom", "akkopru", "gulhane", "incirli", "kuyubasi", "adnanm9"), T2=n("T2", "etlikm", "diskapi", "demirb", "huseyingazi", "mamak"))
    for l, k in own.items(): t = rx(t, rf'(\n  \["{l}", "pr", "[^"]+", [\d.]+, )"\d+"', lambda m: f'{m[1]}"{k}"')
    t = rx(t, r'(\n  \["TF1", "pr", "Şentepe Teleferik – Yükseltepe", [\d.]+, )"2"', lambda m: m[1] + '"3"'); t = rx(t, r'(\n  \["M10", [^\n]+)"L"\]', lambda m: m[1] + '"K"]')
    t = rx(t, r'(\n  \["M9", [^\n]+)\[\[[\d.]+, ?"M"\], \[[\d.]+, ?"T"\]\]\]', lambda m: m[1] + '[[0, "H"], [0, "M"], [0, "H"]]]')
    t = rx(t, r'(\n  \["A", "(?:uc|pr)", "(?:Dikimevi|Natoyolu|Söğütözü – ODTÜ)[^\n]+)"T"\]', lambda m: m[1] + '"K"]', 3)
    t = swap(t, "const UNIT = { T: [100, 150],", "const UNIT = { T: [100, 150], K: [75, 100], H: [87.5, 125],"); t = swap(t, "T tunnelled metro, M tunnel", "T tunnelled metro, K tunnelled light metro with 90 m stations, H tunnelled metro with 90 m stations, M tunnel")
    t = rx(t, r'(\n  \["R", "pr", ")[^"]+"', lambda m: m[1] + ('Ring trains on M5 and M7"' if en else 'M5 ve M7 üzerinde halka trenleri"'))                # its interval is in the timetable
    # figures by line: M10 behind M9
    t = obj(t, "const RL=", lambda o: {**o, "order": [x for x in fill.ORDER]}); assert t.count("const REGN = ") == 1; t = obj(t, "const REGN = ", lambda o: {**o, "M10": "Light metro: Ehlibeyt – Bademlik" if en else "Hafif metro: Ehlibeyt – Bademlik"})
    for k in ("const TTD = ", "const SIMH = "): t = obj(t, k, lambda o: after(o, "M9", "M10"))
    t = swap(t, '"M8", "M9"]; window.LRT = ["T1", "T2", "T3", "T4", "T5", "M10", "T7"', '"M8", "M9", "M10"]; window.LRT = ["T1", "T2", "T3", "T4", "T5", "T7"'); t = swap(t, "10 + 14 + 1 + 5", "11 + 13 + 1 + 5"); t = t.replace("Ankaray, M1–M9", "Ankaray, M1–M10")
    # tables: M10's row behind M9's, with the light metro's trains (its old interval and running time are still for fill.py)
    row = lambda l: rf'\s*<tr><td><span class="badge(?: sm)?" style="[^"]*">{l}</span></td>(?:(?!</tr>).)*</tr>'; f = N("en" if en else "tr")
    for a in ("(nominal)</th>", "Summer peak" if en else "Yaz zirvesi", "Peak interval and trains by phase" if en else "Aşamalara göre zirve"): i = t.index(a); t = t[:i] + move(t[i:], "<tbody>", "</tbody>", row)
    m = re.search(row("M10"), t[t.index("(nominal)</th>"):], re.S)[0]; c = fill.cells(m); w = c[:]; w[1:5] = [f'<td class="nw">3 {"cars" if en else "vagon"}, 90 m</td>', '<td class="num nw">680 (924)</td>', "<td>90 m</td>", '<td class="num">80</td>']; w[6] = fill.num(f.i(round(60 / A["TT"]["2053"]["M10"]["peak"] * 680, -2))); t = swap(t, m, m.replace("".join(c), "".join(w)))
    m = re.search(row("M9"), t[t.index("(nominal)</th>"):], re.S)[0]; t = swap(t, m, swap(m, "<td>150 m</td>", "<td>90 m</td>"))                     # M9 keeps its 75 m trains
    t = swap(t, '<td class="num">90 a loop</td><td class="num">43</td>' if en else '<td class="num">tur 90</td><td class="num">43</td>', '<td class="num">88 a loop</td><td class="num">44</td>' if en else '<td class="num">tur 88</td><td class="num">44</td>')
    return order(chart(t, en), en)
def order(t, en):
    """The build order lists each phase's official sections first and then those proposed here, each group with its length and cost."""
    i = t.index("      secs.map(x => `<tr><td>${badge(x[0])}</td>"); j = t.index("\n", i); old = t[i:j]; assert old.endswith('.join(""));')
    row = old.strip()[len("secs.map("):-len(').join(""));')]
    names = ("Official: under construction, contracted or planned", "Proposed in this plan") if en else ("Resmi: yapımı süren, ihale edilen ya da planlanan", "Bu planda önerilen")
    t = t[:i] + "      " + f"""[[{json.dumps(names[0], ensure_ascii=False)}, secs.filter(x => x[1] !== "pr")], [{json.dumps(names[1], ensure_ascii=False)}, secs.filter(x => x[1] === "pr")]].filter(g => g[1].length).map(([name, v]) => `<tr class="subhead"><td colspan="3">${{name}}</td><td class="num">${{km2(v.reduce((q, x) => q + x[3], 0))}}</td><td class="num">${{money(v.reduce((q, x) => addC(q, cost(x)), [0, 0]))}}</td></tr>` + v.map({row}).join("")).join(""));""" + t[j:]
    t = swap(t, "tr.phasehead .when {", "tr.subhead td { font-weight: 600; font-size: 13px; background: color-mix(in srgb, var(--ink) 2%, transparent); }\ntr.phasehead .when {")
    a, b = ("Every section not yet operating, by phase, with the cost basis described under the line register.", " Within a phase, official sections come first, then those proposed here.") if en else ("maliyet esası hat listesinin altında açıklanmıştır.", " Her aşamada önce resmi kesimler, sonra bu planda önerilenler gelir.")
    return swap(t, a, a + b)
def chart(t, en):
    """The riders-by-hour chart shows a line's busiest section both ways: filled bars for the busier way, outlined ones for the other."""
    t = swap(t, '<div class="simchart" id="simChart">', '<div class="keys" id="simKey"></div>\n    <div class="simchart" id="simChart">')
    t = swap(t, "c = all ? null : d.c, W = 720, H = 250, L = 52, B = 26, T = 12, top = Math.max(...v, ...(c || [0]));", "c = all ? null : d.c, r = all ? null : d.r, W = Math.max(300, Math.min(720, $(\"simChart\").clientWidth - 26)), H = 250, L = 52, B = 26, T = 12, top = Math.max(...v, ...(c || [0]), ...(r || [0])), ab = all ? [] : d.at.map(x => stn(sel.value, x)), col = all ? \"var(--accent)\" : `var(${LINES[sel.value].color})`;")
    i = t.index("    v.forEach((q, i) => { const h = (i + 5) % 24; s += `<rect"); j = t.index("\n", i)
    t = swap(t, '<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${all ? TTX.all', '<svg style="min-width:0" viewBox="0 0 ${W} ${H}" role="img" aria-label="${all ? TTX.all')           # the whole day fits a phone
    t = swap(t, 'sel.onchange = chart; sel.value = "M1"; chart();', 'sel.onchange = chart; addEventListener("resize", chart); sel.value = "M1"; chart();'); i = t.index("    v.forEach((q, i) => { const h = (i + 5) % 24; s += `<rect"); j = t.index("\n", i)
    t = t[:i] + """    const thin = w < 20, bw = r ? (w - (thin ? 3 : 5)) / 2 : w - 4, sw = thin ? 1 : 1.5, hm2 = h => String(h).padStart(2, "0") + ":00";
    v.forEach((q, i) => { const h = (i + 5) % 24, x = L + i * w + (r && thin ? 1 : 2), tip = `<title>${hm2(h)}–${hm2((h + 1) % 24)}${r ? ` · ${TTX.way.replace("{b}", ab[1])}: ${nf(q)} · ${TTX.way.replace("{b}", ab[0])}: ${nf(r[i])}` : `: ${nf(q)}`}${c ? ` / ${nf(c[i])}` : ""}</title>`;
      s += `<rect x="${x}" y="${y(q)}" width="${bw}" height="${Math.max(0, H - B - y(q))}" rx="2" fill="${col}">${tip}</rect>`;
      if (r) s += `<rect x="${x + bw + 1 + sw / 2}" y="${y(r[i]) + sw / 2}" width="${bw - sw}" height="${Math.max(0, H - B - y(r[i]) - sw / 2)}" rx="${thin ? 1 : 2}" fill="${col}" fill-opacity=".22" stroke="${col}" stroke-width="${sw}">${tip}</rect>`;
      if (i % 2) s += `<text x="${L + i * w + w / 2}" y="${H - 8}" text-anchor="middle">${String(h).padStart(2, "0")}</text>`; });""" + t[j:]
    t = swap(t, '    $("simCap").textContent = all ?', """    $("simKey").innerHTML = r ? [[1, ab[1]], [0, ab[0]]].map(([f, b]) => `<span><svg width="14" height="14" aria-hidden="true"><rect x="1" y="1" width="12" height="12" rx="2" fill="${col}" fill-opacity="${f ? 1 : .22}" stroke="${col}" stroke-width="1.5"/></svg>${TTX.way.replace("{b}", b)}</span>`).join("") + `<span><svg width="18" height="14" aria-hidden="true"><path d="M1 7H17" stroke="var(--ink)" stroke-width="2"/></svg>${TTX.room}</span>` : "";
    $("simCap").textContent = all ?""")
    t = swap(t, '"cap": "Bars: riders an hour on the line\'s busiest section, {a} – {b}, towards {b}. Line: comfortable capacity of the trains that run. The busiest hour starts at {t}: {v} riders, {p}% of capacity."' if en else '"cap": "Sütunlar: hattın en yoğun kesiminde ({a} – {b}, {b} yönü) saatlik yolcu. Çizgi: çalışan trenlerin rahat kapasitesi. En yoğun saat {t}\'de başlar: {v} yolcu, kapasitenin %{p}\'i."',
             '"way": "towards {b}", "room": "comfortable capacity one way", "cap": "Riders an hour on the line\'s busiest section, {a} – {b}, each way. The busiest hour starts at {t}, towards {b}: {v} riders, {p}% of capacity."' if en else '"way": "{b} yönü", "room": "tek yönde rahat kapasite", "cap": "Hattın en yoğun kesiminde ({a} – {b}) her yöndeki saatlik yolcu. En yoğun saat {t}\'de, {b} yönünde başlar: {v} yolcu, kapasitenin %{p}\'i."')
    return t
def li(t, a, new): return rx(t, r"<li>" + re.escape(a) + r"(?:(?!</li>).)*</li>", lambda m: f"<li>{new}</li>")
def words(t, en):
    T = texts.get(A, D, en); B = t.index("const LINES = {"); h, d = t[:B], t[B:]
    for a, new in T["li"]: h = li(h, a, new)
    for a, b in T["swap"]: h = swap(h, a, b)
    for a, b in T["data"]: d = swap(d, a, b)
    i = h.index('<span id="src48">'); j = h.index("</span>\n", i) + 8; h = h[:j] + "".join(f'      <span id="src{k}"><b>[{k}]</b> {x}</span>\n' for k, x in T["src"]) + h[j:]
    return h + d
if __name__ == "__main__":
    for l in ("en", "tr"): p = W + l + "1.html"; t = open(p, encoding="utf-8").read(); open(p, "w", encoding="utf-8").write(words(data(t, l == "en"), l == "en"))
    print("pages edited")
