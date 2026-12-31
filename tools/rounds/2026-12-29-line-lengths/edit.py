"""One length for each line in every section: the wording. Run after lengths.py, on en1.html and tr1.html."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import re, lengths
from paths import WORK as W
c = lambda *n: "".join(f'<a class="cite" href="#src{x}">[{x}]</a>' for x in n)
old = lengths.phases(open(W + "old-en.html", encoding="utf-8").read()); assert [round(x) for x in old["all"]] == [36, 56] and old["top"][1] == "2" and round(old["route"], -1) == 570, old
EN = [
 ("Published lengths come from EGO, ABB, the Transport Ministry and press reports of their plans " + c(*range(1, 11)) + ". Sections marked as measured on the map are measured along the lines drawn on the plan's street map, from the middle of one station to the middle of the next. On today's lines the same method gives between the published length and 8% less, because published lengths include the turning tracks beyond the last stations. Today's M1 (46.88 km) is EGO's Kızılay–Koru, Kızılay–Batıkent and Batıkent–OSB-Törekent lines " + c(2) + ".",
  "Every length on this page and on the street map runs along the plan's lines, from the middle of one station to the middle of the next, so a line has the same length in every section. Today's lines follow published distances " + c(1, 2) + "; the others are measured along the lines drawn on the street map. Where EGO, ABB, the Transport Ministry or press reports of their plans give another figure " + c(*range(3, 11)) + ", it stands beside the length as published. Published lengths are mostly longer because they include turning tracks beyond the last stations: today's M1 is 46.88 km with them and 45.06 km between its end stations. EGO's 7.69 km for Şehitler–Forum also includes 1.12 km of depot link " + c(4) + "; its remaining 6.57 km are still longer than the line drawn here, so the official route may bend more."),
 ("Sections under construction show their full cost.", "Costs use the lengths in the table. Sections under construction show their full cost."),
 (", and on planned and proposed lines from the map as measured, so they can add up to a little less than the published length in the register.", ", and on planned and proposed lines from the map as measured. Each line ends at its length in the register."),
 ("; 18.6 km with 9 stations should take", "; 17.7 km with 9 stations should take"),
 ("in the published order and consistent with the published lengths.", "in the published order; the lines come out within about 10% of the published lengths."),
 ("is the Ministry's plan, a 15.84 km line along the Çubuk road, and opens in phase 2.", "is the Ministry's plan for a line along the Çubuk road, 16.4 km as drawn here against 15.84 km in the plan, and opens in phase 2."),
 ("Yaşamkent Siteler about 1.2 km south of Yaşamkent Merkez among", "Yaşamkent Siteler 1.3 km beyond Yaşamkent Merkez among"),
 ("TED Koleji at about 1,200 m are 11 km apart.", "TED Koleji at about 1,200 m are 12.6 km apart along the line."),
 ("Ankaray carries nearly twice as many riders per km as M1", "Ankaray carries about 1.7 times as many riders per km as M1"),
 ('">Karar, Şehitler–Forum 7.69 km and other planned lines</a> and <a', '">Karar, Şehitler–Forum 7.69 km and other planned lines</a>, <a href="https://www.ego.gov.tr/sayfa/2283/m4-hattinin-sehitlerforum-rayli-sistem-uzatma-hatti">EGO, Şehitler–Forum 6.57 km and depot link 1.12 km</a> and <a'),
 # today's table
 ('<td class="num">46.88</td><td class="num">117.9 M</td><td class="num">323,000</td><td class="num">6,890</td>', '<td class="num">45.06</td><td class="num">117.9 M</td><td class="num">323,000</td><td class="num">7,170</td>'),
 ('<td class="num">12.23</td><td class="num">17.9 M</td><td class="num">49,000</td><td class="num">4,010</td>', '<td class="num">12.52</td><td class="num">17.9 M</td><td class="num">49,000</td><td class="num">3,910</td>'),
 ('<td class="num">105.11</td><td class="num">201.5 M</td><td class="num">552,000</td><td class="num">5,250</td>', '<td class="num">103.58</td><td class="num">201.5 M</td><td class="num">552,000</td><td class="num">5,330</td>'),
 # the cost sentence had kept figures from an earlier round; fill.py brings this one up to date from now on
 ("$34–52 bn over 27 years, $1.2–1.9 bn a year on average and up to $1.4–2.1 bn in phases 1 and 2: 27–42% of the 2026 budget", "$36–56 bn over 27 years, $1.3–2.1 bn a year on average and up to $1.4–2.2 bn in phase 2: 29–45% of the 2026 budget"),
 ("which would mean $49–75 bn", "which would mean $52–81 bn"),
]
TR = [
 ("Yayımlanmış uzunluklar EGO, ABB, Ulaştırma ve Altyapı Bakanlığı ve planlarına ilişkin basın haberlerinden alınmıştır " + c(*range(1, 11)) + ". Haritada ölçülmüş diye belirtilen kesimler, planın sokak haritasında çizilen hatlar boyunca, bir istasyonun ortasından ötekinin ortasına ölçülmüştür. Bugünkü hatlarda aynı yöntem yayımlanan uzunluk ile onun %8 altı arasında sonuç verir; çünkü yayımlanan uzunluklar son istasyonların ötesindeki dönüş hatlarını da içerir. Bugünkü M1 (46,88 km), EGO'nun Kızılay–Koru, Kızılay–Batıkent ve Batıkent–OSB-Törekent hatlarıdır " + c(2) + ".",
  "Bu sayfadaki ve sokak haritasındaki bütün uzunluklar planın hatları boyunca, bir istasyonun ortasından ötekinin ortasına ölçülür; böylece bir hat her bölümde aynı uzunluktadır. Bugünkü hatlar yayımlanmış mesafeleri izler " + c(1, 2) + "; ötekiler sokak haritasında çizilen hatlar boyunca ölçülmüştür. EGO, ABB, Ulaştırma ve Altyapı Bakanlığı ya da planlarına ilişkin basın haberleri başka bir değer veriyorsa " + c(*range(3, 11)) + ", bu değer uzunluğun yanında yayımlanan diye belirtilir. Yayımlanan uzunluklar, son istasyonların ötesindeki dönüş hatlarını da içerdiği için çoğunlukla daha uzundur: bugünkü M1 onlarla 46,88 km, uç istasyonları arasında 45,06 km'dir. EGO'nun Şehitler–Forum için verdiği 7,69 km'nin 1,12 km'si de depo bağlantısıdır " + c(4) + "; kalan 6,57 km yine de burada çizilen hattan uzundur, yani resmi güzergâh daha kıvrımlı olabilir."),
 ("Yapımı süren kesimler", "Maliyetler tablodaki uzunluklarla hesaplanmıştır. Yapımı süren kesimler"),
 ("ise haritada ölçüldüğü gibi bırakılmıştır; bu yüzden toplamları listedeki yayımlanmış uzunluktan biraz kısa olabilir.", "ise haritada ölçüldüğü gibi bırakılmıştır. Her hat, listedeki uzunluğunda biter."),
 ("9 istasyonlu 18,6 km yaklaşık", "9 istasyonlu 17,7 km yaklaşık"),
 ("yayımlanan sıra ve uzunluklarla uyumlu olarak adaşlarına yaklaşık 1 km mesafede yer alır.", "yayımlanan sırayla, adaşlarına yaklaşık 1 km mesafede yer alır; hatların uzunluğu yayımlanandan en çok yaklaşık %10 farklıdır."),
 ("Bakanlığın Çubuk yolu boyunca planladığı 15,84 km'lik hattır ve 2. aşamada açılır.", "Bakanlığın Çubuk yolu boyunca planladığı hattır; plandaki 15,84 km'ye karşı burada çizildiği haliyle 16,4 km'dir ve 2. aşamada açılır."),
 ("Yaşamkent Siteler ise Yaşamkent Merkez'in yaklaşık 1,2 km güneyinde, Dodurga", "Yaşamkent Siteler ise Yaşamkent Merkez'in 1,3 km ötesinde, Dodurga"),
 ("m'deki TED Koleji arasında 11 km vardır.", "m'deki TED Koleji arasında hat boyunca 12,6 km vardır."),
 ("Ankaray, km başına M1'in neredeyse iki katı yolcu taşır", "Ankaray, km başına M1'in yaklaşık 1,7 katı yolcu taşır"),
 ('">Karar, Şehitler–Forum 7,69 km ve diğer planlanan hatlar</a> ve <a', '">Karar, Şehitler–Forum 7,69 km ve diğer planlanan hatlar</a>, <a href="https://www.ego.gov.tr/sayfa/2283/m4-hattinin-sehitlerforum-rayli-sistem-uzatma-hatti">EGO, Şehitler–Forum 6,57 km ve depo bağlantısı 1,12 km</a> ve <a'),
 ('<td class="num">46,88</td><td class="num">117,9 milyon</td><td class="num">323.000</td><td class="num">6.890</td>', '<td class="num">45,06</td><td class="num">117,9 milyon</td><td class="num">323.000</td><td class="num">7.170</td>'),
 ('<td class="num">12,23</td><td class="num">17,9 milyon</td><td class="num">49.000</td><td class="num">4.010</td>', '<td class="num">12,52</td><td class="num">17,9 milyon</td><td class="num">49.000</td><td class="num">3.910</td>'),
 ('<td class="num">105,11</td><td class="num">201,5 milyon</td><td class="num">552.000</td><td class="num">5.250</td>', '<td class="num">103,58</td><td class="num">201,5 milyon</td><td class="num">552.000</td><td class="num">5.330</td>'),
 ("27 yılda 34–52 milyar $, yılda ortalama 1,2–1,9 milyar $, 1. ve 2. aşamalarda en çok 1,4–2,1 milyar $: belediye, EGO ve ASKİ'nin 2026 toplam bütçesinin %27–42'si", "27 yılda 36–56 milyar $, yılda ortalama 1,3–2,1 milyar $, 2. aşamada en çok 1,4–2,2 milyar $: belediye, EGO ve ASKİ'nin 2026 toplam bütçesinin %29–45'i"),
 ("bu, 49–75 milyar $ demek olur", "bu, 52–81 milyar $ demek olur"),
]
# the register's length basis: row -> published figure
B = {("A", 1): ("0.78", ""), ("A", 2): ("7.46", ""), ("M1", 0): None, ("M1", 1): ("5.47", ""), ("M2", 1): ("7.69", "depot"), ("M3", 0): ("36.0", "contract"), ("M4", 0): ("16.39", ""), ("M5", 0): ("18.62", ""), ("M6", 0): ("11.20", ""), ("T1", 0): ("15.84", "ministry")}
def basis(t, tr):
    a, b = lengths.sec(t); s = t[a:b]; seen = {}; n = 0
    def one(m):
        nonlocal n
        l = m[1]; q = seen.get(l, 0); seen[l] = q + 1; r = m[0]
        if l == "R": n += 1; assert m[5] == "40"; return r.replace('"40"', '"41"', 1)                       # Peyami Safa was missing from the count
        if (l, q) not in B: return r
        n += 1; v = B[l, q]
        if v is None: x = "Yayımlanmış; dönüş hatlarıyla 46,88" if tr else "Published; 46.88 with turning tracks"
        else:
            k = v[0].replace(".", ",") if tr else v[0]; x = f"Haritada ölçülmüş; yayımlanan {k}" if tr else f"Measured on the map; published {k}"
            x += {"": "", "depot": ", depo bağlantısıyla" if tr else " with a depot link", "contract": ", 2026'da sözleşmesi imzalandı" if tr else ", contracted 2026", "ministry": " (Bakanlık, 2019)" if tr else " (Ministry, 2019)"}[v[1]]
        assert m[7].startswith(('"Published', '"Yayımlanmış')), m[7]; return r.replace(m[7], f'"{x}"', 1)
    s = lengths.RX.sub(one, s); assert n == len(B) + 1, n; return t[:a] + s + t[b:]
for f, E in (("en1.html", EN), ("tr1.html", TR)):
    t = open(W + f, encoding="utf-8").read()
    for x, y in E: assert t.count(x) == 1, (f, t.count(x), x[:90]); t = t.replace(x, y)
    open(W + f, "w", encoding="utf-8").write(basis(t, f[0] == "t"))
print("wording done")
