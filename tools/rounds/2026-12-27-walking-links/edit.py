"""Puts the two walking links on both plan pages. python3 edit.py -> en1.html, tr1.html"""
import re
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
from paths import WORK as W
for lang in ("en", "tr"):
    s = open(W + f"old-{lang}.html", encoding="utf-8").read()
    def r(a, b, n=1):
        global s
        assert s.count(a) == n, (lang, a[:70], s.count(a)); s = s.replace(a, b)
    r('const LINKS = [["sentepe", "sentepeGM"], ["etlik", "etlikt"]];', 'const LINKS = [["sentepe", "sentepeGM"], ["etlik", "etlikt"], ["gar", "maltepe"], ["kurtulusa", "kurtulusb"]];')
    for k, old, new in (("anadolu", (1162, 1120), (1130, 1120)), ("maltepe", (1212, 1120), (1190, 1120)), ("demirtepe", (1256, 1120), (1250, 1120)), ("kurtulusa", (1420, 1060), (1412, 1060)), ("kurtulusb", (1380, 990), (1412, 990)), ("kolej", (1340, 1060), (1340, 1060)), ("cebeci", (1460, 990), (1482, 990))):
        r(f'"{k}":[{old[0]},{old[1]}]', f'"{k}":[{new[0]},{new[1]}]')
    f0 = s.index("const FORCE"); f1 = s.index("\n  const DIRCODE", f0); F = s[f0:f1]
    for k, old, new in (("maltepe", "rdl", "S0"), ("kurtulusa", "rdl", "S0"), ("kurtulusb", "S", "N0")):
        assert F.count(f'{k}: "{old}"') == 1, (k, F.count(f'{k}: "{old}"')); F = F.replace(f'{k}: "{old}"', f'{k}: "{new}"')
    s = s[:f0] + F + s[f1:]
    # long links are drawn thinner than the short ones
    r('stroke: "var(--ink)", "stroke-width": 12, "stroke-linecap": "round" }, g);', 'stroke: "var(--ink)", "stroke-width": Math.hypot(x2 - x1, y2 - y1) > 40 ? 7.5 : 12, "stroke-linecap": "round" }, g);')
    r('stroke: "var(--paper)", "stroke-width": 6.5, "stroke-linecap": "round" }, g);', 'stroke: "var(--paper)", "stroke-width": Math.hypot(x2 - x1, y2 - y1) > 40 ? 3.2 : 6.5, "stroke-linecap": "round" }, g);')
    key = {"en": ("Interchange", "Walking link"), "tr": ("Aktarma", "Yürüyüş bağlantısı")}[lang]
    m = re.search(r'\n( *)<span><svg width="16" height="16" aria-hidden="true"><circle[^>]*/></svg>([^<]*)</span>', s); print(lang, m.group(2))
    s = s[:m.end()] + f'\n{m.group(1)}<span><svg width="40" height="12" aria-hidden="true"><line x1="4" y1="6" x2="36" y2="6" stroke="currentColor" stroke-width="7.5" stroke-linecap="round"/><line x1="4" y1="6" x2="36" y2="6" stroke="var(--paper)" stroke-width="3.2" stroke-linecap="round"/></svg>{key[1]}</span>' + s[m.end():]
    T = {
     "en": [("          <li>Gar: M2, M3, M6, the Airport Express, Başkentray and YHT trains under one concourse.</li>\n", "          <li>Gar–Maltepe: the underground passage from the railway station to GMK Bulvarı already joins Gar to Ankaray at Maltepe, about 400 m on foot <a class=\"cite\" href=\"#src37\">[37]</a>. It should stay open as long as trains run, with lifts and clear signs.</li>\n          <li>Kurtuluş: Ankaray's and Başkentray's stations are about 110 m apart in a straight line and 2–3 minutes on foot <a class=\"cite\" href=\"#src38\">[38]</a>. A covered, signed way between them would make them one interchange.</li>\n"),
            ("It only works if the short passages are designed in before these stations are built.</p>", "It only works if the short passages are designed in before these stations are built. The two walking links are counted too, at 7 minutes between trains at Gar–Maltepe and 5 at Kurtuluş. Together they bring @LINK@ trips a day in 2053 and take riders off M1 and M2.</p>"),
            ("or 3 at the seven stations built for short changes, and waiting counts double.", "3 at the seven stations built for short changes or 7 between Gar and Maltepe, and waiting counts double."),
            ('gar: "YHT high-speed trains"', 'gar: "YHT high-speed trains; walking link to Maltepe (Ankaray)", maltepe: "Walking link to Gar", kurtulusa: "Walking link to Başkentray", kurtulusb: "Walking link to Ankaray"'),
            ],
     "tr": [("          <li>Gar: M2, M3, M6, Havalimanı Ekspresi, Başkentray ve YHT tek bir hol altında.</li>\n", "          <li>Gar–Maltepe: tren garından GMK Bulvarı'na çıkan yeraltı geçidi, Gar'ı bugün de Maltepe'de Ankaray'a bağlıyor; yürüyerek yaklaşık 400 m <a class=\"cite\" href=\"#src37\">[37]</a>. Trenler çalıştığı sürece açık kalmalı, asansörlü ve iyi yönlendirilmiş olmalı.</li>\n          <li>Kurtuluş: Ankaray ve Başkentray istasyonları kuş uçuşu yaklaşık 110 m, yürüyerek 2–3 dakika uzaklıkta <a class=\"cite\" href=\"#src38\">[38]</a>. Aralarında üstü kapalı, yönlendirilmiş bir yol onları tek bir aktarma noktası yapar.</li>\n"),
            ("Bunun için kısa geçişlerin istasyonlar yapılmadan önce projeye girmesi gerekir.</p>", "Bunun için kısa geçişlerin istasyonlar yapılmadan önce projeye girmesi gerekir. İki yürüyüş bağlantısı da hesaptadır: trenler arası Gar–Maltepe'de 7, Kurtuluş'ta 5 dakika. İkisi birlikte 2053'te günde @LINK@ yolculuk getirir ve M1 ile M2'nin yükünü hafifletir.</p>"),
            ("(kısa aktarma için yapılan yedi istasyonda 3) eklenir, bekleme iki kat sayılır.", "(kısa aktarma için yapılan yedi istasyonda 3, Gar ile Maltepe arasında 7) eklenir, bekleme iki kat sayılır."),
            ('gar: "YHT yüksek hızlı trenler"', 'gar: "YHT yüksek hızlı trenler; Maltepe\'ye (Ankaray) yürüyüş bağlantısı", maltepe: "Gar\'a yürüyüş bağlantısı", kurtulusa: "Başkentray\'a yürüyüş bağlantısı", kurtulusb: "Ankaray\'a yürüyüş bağlantısı"'),
            ]}[lang]
    for a, b in T[:1]: r(a, a + b)
    for a, b in T[1:]: r(a, b)
    m = re.search(r'\n      <span id="src36">.*?</span>(?=\n)', s); assert m
    S = {"en": ("Ankara Metropolitan Municipality, the underground market street between the railway station and GMK Bulvarı", "May 2014; about 230 m, beside Maltepe station", "Yeni Ankara, changes between Başkentray and the city's lines", "December 2026"),
         "tr": ("Ankara Büyükşehir Belediyesi, Tren Garı ile GMK Bulvarı arasındaki yeraltı çarşısı", "Mayıs 2014; yaklaşık 230 m, Maltepe istasyonunun yanında", "Yeni Ankara, Başkentray ile kent içi hatlar arasında aktarma", "Aralık 2026")}[lang]
    s = s[:m.end()] + f'\n      <span id="src37"><b>[37]</b> <a href="https://www.ankara.bel.tr/haberler/tandogan-yeralti-carsisina-yepyeni-gorunum-6039">{S[0]}</a> ({S[1]}).</span>\n      <span id="src38"><b>[38]</b> <a href="https://www.yeniankara.com.tr/ankara/baskentraydan-metroya-2-dakikada-gecis-dogru-duragi-secen-zaman-kazaniyor-193893">{S[2]}</a> ({S[3]}).</span>' + s[m.end():]
    # the directory marks changes on foot
    walk = {"en": "walk", "tr": "yürüme"}[lang]
    r(f'      if (id === "sihhiye") extra.push(`<span class="sub">{walk}</span>`);\n', "")
    r('      const extra = [];\n', f'      const extra = [];\n      if (id === "sihhiye" || LINKS.some(x => x.includes(id))) extra.push(`<span class="sub">{walk}</span>`);\n')
    open(W + f"{lang}1.html", "w", encoding="utf-8").write(s)
