"""Wording that follows from the new figures: which lines are busiest and fullest, Turkish endings, and the walking links. python3 post.py -> page-en.html, page-tr.html"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
from paths import WORK as W
from fill import *
import re
def main(model="model"):
    A, D = load(W + "m0"), load(W + model); C = D["changes"]; e = D["branch"]["early"]; P = lambda x: round(100 * e[x]); F = {l: full(D, l) for l in ORDER}; F0 = {l: full(A, l) for l in ORDER}
    rest = sorted(((v[1], l) for l, v in F.items() if l not in ("B1", "M3") and l not in CAB), reverse=True); mid = sorted(((v[0], l) for l, v in F.items() if l not in CAB), reverse=True); print(rest[:5], mid[:5])
    low = sorted((v[2], s) for s, v in D["stations"].items() if 0 < v[2] < 1000 and s != "sazpinari"); print([D["net"]["stations"].get(s, {}).get("name", s) for _, s in low])
    link = round(-D["alt"]["no_walk_links"], -2); print("links", link, {k: round(v) for k, v in D["alt"].items()})
    assert mid[0][1] == "B1" and {mid[2][1], mid[3][1]} == {"M8", "T9"} and mid[2][0] == mid[3][0]
    for lang in ("en", "tr"):
        n = N(lang); t = open(W + f"page-{lang}.html", encoding="utf-8").read(); tr = lang == "tr"
        def r(a, b, k=1):
            nonlocal t
            assert t.count(a) == k, (lang, a, t.count(a)); t = t.replace(a, b)
        c3 = [n.i(C[x]) for x in ("gar", "siteler", "kizilay", "batikent")]; b, m1, m2, a = (n.i(D["rows"][l][6] * 1000) for l in ("B1", "M1", "M2", "A")); L = lambda l: dict(R="Halka" if tr else "the Ring").get(l, l)
        if not tr:
            r(f'Başkentray ({F0["B1"][1]}%) and M3 ({F0["M3"][1]}%), whose tracks take no more trains; M8 (100%), A (99%) and the Ring (98%) come next', f'Başkentray ({F["B1"][1]}%) and M3 ({F["M3"][1]}%), whose tracks take no more trains; {L(rest[0][1])} ({rest[0][0]}%), {L(rest[1][1])} ({rest[1][0]}%) and {L(rest[2][1])} ({rest[2][0]}%) come next')
            r("the fullest lines are M3 (93%), B1 (92%) and M8 (87%)", f'the fullest lines are Başkentray ({mid[0][0]}%) and {mid[1][1]} ({mid[1][0]}%), ahead of M8 and T9 ({mid[2][0]}%)')
            r("reaches 90% of its capacity in 2032 and 95% in 2038, and M3 96% in 2038", f'reaches {P("A|2032")}% of its capacity in 2032 and {P("A|2038")}% in 2038, M1 {P("M1|2032")}% in 2032 and M3 {P("M3|2038")}% in 2038')
            r("runs every 2.5 minutes at peak; its signalling", "runs every 2 minutes at peak; its signalling"); r("runs every 2.5 minutes at peak, with signalling", "runs every 2 minutes at peak, with signalling"); r("run pairs every 3, 3, 4 and 3 minutes", "run pairs every 3, 2.5, 4 and 3 minutes")
            r(f"M1 and M2 are the busiest lines, with {m1} and {m2} boardings a day.", f"Başkentray, M1 and M2 are the busiest lines, with {b}, {m1} and {m2} boardings a day."); r(f"Başkentray carries {b} and Ankaray {a}.", f"Ankaray carries {a}.")
            r(f"{c3[1]} at Siteler and {c3[2]} at Kızılay", f"{c3[1]} at Siteler and {c3[3]} at Batıkent"); r(f"Gar, Siteler and Kızılay handle {c3[0]}, {c3[1]} and {c3[2]}", f"Gar, Siteler and Batıkent handle {c3[0]}, {c3[1]} and {c3[3]}")
            r("<td>M2, M3, Airport Express, M6, B1</td>", "<td>M2, M3, Airport Express, M6, B1, A on foot</td>"); r("as if it were 43 minutes quicker", "as if it were 42 minutes quicker"); r("changes to the metro at eleven stations", "changes to the metro at twelve stations")
            r("MSB Lojmanları, Yıldırımbeyazıt, ASELSAN,", "MSB Lojmanları, ASELSAN, Yıldırımbeyazıt,"); r("Together they bring @LINK@ trips a day in 2053 and take riders off M1 and M2.", f"Together they bring about {n.i(link)} trips a day in 2053, and Kızılay handles {n.i(round(C['kizilay'], -2))} changes a day instead of about {n.i(round(A['changes']['kizilay'], -2))} without them.")
        else:
            r(f'Başkentray (%{F0["B1"][1]}) ve M3 (%{F0["M3"][1]}) dışında', f'Başkentray (%{F["B1"][1]}) ve M3 (%{F["M3"][1]}) dışında'); r("Ardından M8 (%100), A (%99) ve Halka (%98) gelir.", f'Ardından {L(rest[0][1])} (%{rest[0][0]}), {L(rest[1][1])} (%{rest[1][0]}) ve {L(rest[2][1])} (%{rest[2][0]}) gelir.')
            r("en dolu hatlar M3 (%93), B1 (%92) ve M8 (%87) olur", f'en dolu hatlar Başkentray (%{mid[0][0]}) ve {mid[1][1]} (%{mid[1][0]}) olur; ardından M8 ve T9 (%{mid[2][0]}) gelir')
            v = tuple(P(x) for x in ("A|2032", "A|2038", "M1|2032", "M3|2038")); assert v == (90, 99, 102, 113), v
            r("Ankaray 2032'de kapasitesinin %90'ına, 2038'de %95'ine, M3 2038'de %96'sına ulaşır", "Ankaray 2032'de kapasitesinin %90'ına, 2038'de %99'una, M1 2032'de %102'sine, M3 2038'de %113'üne ulaşır")
            r("zirvede 2,5 dakikada bir çalışır; sinyalizasyonu", "zirvede 2 dakikada bir çalışır; sinyalizasyonu"); r("zirvede 2,5 dakikada bir çalışsın", "zirvede 2 dakikada bir çalışsın"); r("sırasıyla 3, 3, 4 ve 3 dakikada bir", "sırasıyla 3; 2,5; 4 ve 3 dakikada bir")
            r(f"en yoğun hatlar günde {m1} ve {m2} binişle M1 ve M2'dir.", f"en yoğun hatlar günde {b}, {m1} ve {m2} binişle Başkentray, M1 ve M2'dir."); r(f"Başkentray {b}, Ankaray {a} biniş taşır.", f"Ankaray {a} biniş taşır.")
            r(f"günde Gar'de {c3[0]}, Siteler'da {c3[1]}, Kızılay'da {c3[2]}", f"günde Gar'da {c3[0]}, Siteler'de {c3[1]}, Batıkent'te {c3[3]}"); r(f"Gar, Siteler ve Kızılay günde {c3[0]}, {c3[1]} ve {c3[2]}", f"Gar, Siteler ve Batıkent günde {c3[0]}, {c3[1]} ve {c3[3]}")
            r("<td>M2, M3, Havalimanı Ekspresi, M6, B1</td>", "<td>M2, M3, Havalimanı Ekspresi, M6, B1, yürüyerek A</td>"); r("43 dakika daha hızlıymış gibi", "42 dakika daha hızlıymış gibi"); r("on bir istasyonda metroyla", "on iki istasyonda metroyla")
            r("%20'inde, 2053'te %16'inde", "%20'sinde, 2053'te %16'sında"); t = t.replace("%22'ü", "%22'si"); f = round(100 * D["sim"]["2053"]["fullest"][0]); assert f == 233, f; r("%233'sine", "%233'üne")
            r("MSB Lojmanları, Yıldırımbeyazıt, ASELSAN,", "MSB Lojmanları, ASELSAN, Yıldırımbeyazıt,"); r("İkisi birlikte 2053'te günde @LINK@ yolculuk getirir ve M1 ile M2'nin yükünü hafifletir.", f"İkisi birlikte 2053'te günde yaklaşık {n.i(link)} yolculuk getirir; Kızılay'daki aktarmalar da onlar olmadığında günde yaklaşık {n.i(round(A['changes']['kizilay'], -2))} iken {n.i(round(C['kizilay'], -2))}'e iner.")
        q = D["alt"]; assert (round(-q["m9_baspinar"], -2), round(-q["no_m3_two"], -3), round(-q["no_pursaklar_kuzey"], -3), round(q["m5_fatih"], -2), round(-q["no_pinarbasi"], -3)) == (5400, 10000, 9000, 1100, 6000), q
        if not tr: r("it brings about 6,000 more trips a day than an end", "it brings about 5,400 more trips a day than an end"); r("together they add about 9,000 trips a day rather", "together they add about 10,000 trips a day rather")
        else: r("günde yaklaşık 6 bin yolculuk daha getirir", "günde yaklaşık 5.400 yolculuk daha getirir"); r("tamamını değil, yaklaşık 9.000 yolculuk ekler", "tamamını değil, yaklaşık 10.000 yolculuk ekler")
        assert "@L" not in t and "~" not in re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S), re.findall("@L.{20}", t)
        open(W + f"page-{lang}.html", "w", encoding="utf-8").write(t)
if __name__ == "__main__": import sys; main(*sys.argv[1:])
