"""Planned lines on their official routes: station names, order and places, the diagram, the register and the wording. Run after the model's network has the new routes, on en1.html and tr1.html."""
import sys, os, json, re; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import lengths
from paths import WORK as W
NET = json.load(open(W + "model/data/network.json", encoding="utf-8")); S, L = NET["stations"], NET["lines"]
def km(l, a, b, d=1): k = dict(L[l]["stops"][::-1]); return f"{abs(k[a] - k[b]):.{d}f}"
c = lambda *n: "".join(f'<a class="cite" href="#src{x}">[{x}]</a>' for x in n)
num = lambda v: f'<td class="num">{v}</td>'
tr_ = lambda s: s.translate(str.maketrans(",.", ".,"))
K = dict(m5=km("M5", "turgutozal", "umitkoy"), t4a=km("T4", "etimesgut", "ahielvan"), t4=km("T4", "etimesgut", "torekent"), t14=km("T14", "pursakg", "pursakk"), t9=km("T9", "fuar", "yesiltepe4"), t2=km("T2", "etlikm", "mamak"), t7=km("T7", "baglica", "turkuaz"), t1=km("T1", "ybu", "cubukmerkez"), tf2=km("TF2", "ayvali", "kolayli"), tf4=km("TF4", "malazgirt", "dikmentepe"),
         m2=km("M2", "kizilay", "ilkbahar"), tedk=km("M8", "sogutozu", "tedk"), t3=f'{L["T3"]["stops"][-1][1]:.1f}', yass=km("M1", "yasm", "yassit1"), purs=km("M3", "pursakg", "pursakk"), north=km("M2", "sehitler", "forum"), h1=km("M6", "etlikm", "ovacik7"), h2=km("M6", "forum6", "baglum"), h3=km("M2", "dikmen", "ilkbahar"), h4=km("M5", "ehlibeyt", "mamak"), h5=km("M7", "mamak", "natoyolu"), h6=km("M4", "konutkent", "baglica"), h7=km("F1", "kugulu", "sancak"))
gap = min(float(km("M3", a, b, 2)) for a, b in (("pursakg", "pursakk"), ("saraykoy", "saray3"), ("saray3", "fuar"))); assert gap >= 1.35, gap
def fill(E, tr):
    out = []
    for a, b in E:
        for k, v in K.items(): b = b.replace("{" + k + "}", v.replace(".", ",") if tr else v)
        out.append((a, b))
    return out
SRC = '<span id="src39"><b>[39]</b> '
EN = [
 # the register's note
 ("its remaining 6.57 km are still longer than the line drawn here, so the official route may bend more.", "the other 6.57 km match the {north} km here. The published lengths of M5's planned section, M6 and M3 also take in track beyond the end stations or to a depot."),
 ("; the others are measured along the lines drawn on the street map.", "; the others are measured along the lines drawn on the street map, where the planned ones follow their official routes " + c(39) + "."),
 # design questions
 ("17.7 km with 9 stations should take about 22–25 minutes.", "{m5} km with 9 stations should take about 18–22 minutes."),
 ("Proposed station names are indicative. Proposed stations sit at the neighbourhood or landmark they are named after; stations on official plans whose sites are not yet published (M4, M6, M3 beyond Pursaklar and the Çubuk light rail) are placed within about 1 km of their namesakes, in the published order; the lines come out within about 10% of the published lengths.",
  "Planned lines and their stations are drawn on the official routes, as OpenStreetMap contributors have mapped them from the projects' environmental reports and published maps " + c(39) + ": Ankaray to Natoyolu, M1 to Yaşamkent, M2, M3, M4 to Devlet Mahallesi, M5 between Turgut Özal and Ümitköy, M6 to Ankara Forum and the Çubuk light rail. Three stops on them are this plan's additions: Pursaklar Güney and Saray on M3 and Yayla on M6. For M5's planned section only the track is mapped, so its stations sit at the points nearest the places they are named after. The planned funicular's route is not mapped either. Proposed stations sit at the neighbourhood or landmark they are named after, and their names are indicative."),
 ("Atapark sits in the middle of its dense neighbourhood, about 1.2 km in a straight line and about 1.5 km on foot from M2's Ovacık station, so it serves the neighbourhood rather than being a change point;", "Atapark sits in the middle of its dense neighbourhood, about 1 km in a straight line from M2's Ovacık and Sanatoryum stations, so it serves the neighbourhood rather than being a change point;"),
 ("On M4, Alsancak and Ahimesut sit at their neighbourhoods in the order Bağlıca – Alsancak – Ahimesut, and the station formerly called Ahi Evran is named Elvan; Ahi Evran is now the Sincan light rail stop in Sincan's Ahi Evran neighbourhood.", "M4's stations follow the official order, Bağlıca – Ahimesut – Alsancak – Elvan. Elvan is the official Ahi Evran, renamed because the Sincan light rail has a stop in Sincan's Ahi Evran neighbourhood."),
 ("and Yaşamkent Siteler 1.3 km beyond Yaşamkent Merkez", "and Yaşamkent Siteler {yass} km beyond Yaşamkent Merkez"),
 ("From there it runs 4.1 km to M4 at Ahimesut, with stops at 30 Ağustos, Şehit Hikmet Özer and Mehmet Akif Ersoy, before going on to Sincan: 19.8 km and 17 stops in about 31 minutes. The part east of Ahimesut adds", "From there it runs {t4a} km to M4 at Elvan, with stops at 30 Ağustos, Şehit Hikmet Özer and Mehmet Akif Ersoy, before going on to Sincan: {t4} km and 17 stops in about 31 minutes. The part east of Elvan adds"),
 ("Pursaklar Güney and Pursaklar Kuzey, 1.8 km apart, instead of one.", "Pursaklar Güney and Pursaklar Kuzey, {purs} km apart, instead of one. The official one is Kuzey."),
 ("M3 has two more stops in its long gaps: Baraj between Kuzey Ankara and Pursaklar Güney, and Saray between Sarayköy and Fuar. Neither is closer than 1.4 km to the next station. They bring 26,000 more residents within 1 km and have 9,300 and 4,126 entries a day. Trains take about 2 minutes longer to the airport for them and are overtaken by the express more often, so together they add about 10,000 trips a day rather than all of those entries. At $50–80 million a station, an assumption, they cost $0.10–0.16 bn, which the totals on this page do not include. They are not in the contracted line either and have to be agreed with the second Pursaklar station.",
  "M3 has one more stop in a long gap: Saray, between Sarayköy and Fuar and about 2 km from each. It brings 11,000 more residents within 1 km, has 4,126 entries a day and adds about 3,300 trips. At $50–80 million, an assumption, it costs $0.05–0.08 bn, which the totals on this page do not include. It is not in the contracted line either and has to be agreed with the second Pursaklar station. A stop at Baraj, between Kuzey Ankara and Pursaklar Güney, was dropped: on the official route it would slow M3 about as much as it helps and add almost no trips."),
 # Elmadağ on its real track
 ('<td class="num">82.77</td><td class="num">35</td><td class="num">93–107</td><td class="num">10</td>', '<td class="num">88.02</td><td class="num">35</td><td class="num">96–109</td><td class="num">11</td>'),
 ('<td class="note">Elmadağ line, Başkentray</td><td class="num">80</td><td class="num">3</td>', '<td class="note">Elmadağ line, Başkentray</td><td class="num">78</td><td class="num">5</td>'),
 ("The five services need 60 trains at peak", "The five services need 61 trains at peak"), ('<td></td><td></td><td></td><td class="num">60</td></tr></tfoot>', '<td></td><td></td><td></td><td class="num">61</td></tr></tfoot>'),
 ("Trains pass at Gökçeyurt and Hasanoğlan, now and then at Lalahan; trains from Elmadağ wait about 9 minutes there in all.", "The existing track is 31.7 km long from Kayaş, as it climbs north to Hasanoğlan before it turns back to Elmadağ. Trains pass at Gökçeyurt and Hasanoğlan on weekdays and mostly at Kayaş and Lalahan at weekends; trains from Elmadağ wait about 7–9 minutes there in all."),
 ("The Elmadağ section needs passing loops at Gökçeyurt, Lalahan and Hasanoğlan,", "The Elmadağ section needs passing loops at Gökçeyurt and Hasanoğlan, besides the one Lalahan has today,"),
 ("An M3 train at peak waits 4 minutes in all on average.", "An M3 train at peak waits 5 minutes in all on average."),
 ("Mimar Sinan and Beylerbeyi: 6.2 km in about 10 minutes", "Mimar Sinan and Beylerbeyi: {t14} km in about 11 minutes"),
 ("(Çankırı Bulvarı), 15.3 km in about 18 minutes", "(Çankırı Bulvarı), {t9} km in about 18 minutes"),
 ("on by Harman to Mamak: 12.0 km in about 30 minutes", "on by Harman to Mamak: {t2} km in about 31 minutes"),
 ("TOKİ homes of Turkuaz: 15.8 km in about 20 minutes", "TOKİ homes of Turkuaz: {t7} km in about 20 minutes"),
 ("comes down to Esertepe (T6): 2.3 km in about 8 minutes", "comes down to Esertepe (T6): {tf2} km in about 7 minutes"),
 ("and its top is 140 m above Ayvalı.", "and its top is about 120 m above Ayvalı."),
 ("Mürsel Uluç to Dikmen Tepe: 1.7 km in about 6 minutes", "Mürsel Uluç to Dikmen Tepe: {tf4} km in about 5 minutes"),
 ("16.4 km as drawn here against 15.84 km in the plan", "{t1} km as drawn here against 15.84 km in the plan"),
 ("this plan's route to İlkbahar is about as long, 15.5 km, but its 13 stations need them revised.", "the line now goes on to İlkbahar, {m2} km with 13 stations, so they need revising."),
 ("M2 and M6 meet at Forum, where the M2 depot is planned; one shared depot would save land and cost.", "M2's depot is planned at Forum, and M6's official end, Ankara Forum, is 0.7 km away: about 12 minutes on foot from train to train. M6's extension to Bağlum calls at M2's Forum, so from phase 4 riders change there without the walk. One shared depot would save land and cost."),
 ("It needs a timed same-platform change with M3 at Yıldırım Beyazıt Ü.,", "The official M3 reaches the university on a branch that leaves the line just before the airport, so its trains reverse at Esenboğa Havalimanı, about 2 minutes with driverless trains. T1 needs a timed same-platform change with M3 at Yıldırım Beyazıt Ü.,"),
 ("A full ring loop runs in 85 minutes", "A full ring loop runs in 84 minutes"),
 ("Ümitköy–the campuses–Ayrancı–Mamak", "Ümitköy–the campuses–Dikmen Vadisi–Mamak"),
 # hills
 ("are 12.6 km apart along the line.", "are {tedk} km apart along the line."),
 ("Stations are kept off hilltops, but Şentepe, Şahintepe, Tuzluçayır and TED Koleji are still 48–62 m down and need", "This plan's own stations are kept off hilltops, but Şentepe, Şahintepe, Tuzluçayır, Çankaya and TED Koleji are still 45–62 m down, and the official sites of Ayvalı and Dikmen are 40–45 m down. They need"),
 ("from a terrain grid with points about 50 m apart,", "from a terrain grid with points about 50–100 m apart,"),
 ("<td>M6 Etlik – Ayvalı – Yayla</td><td>920 → hill of 1,050 → 1,000 m</td>" + num("3.1") + num("4.5%") + "<td>A tunnel under the hill. Ayvalı station sits at its foot, 29 m down; on the hilltop it would be about 116 m down.</td>", "<td>M6 Etlik – Ayvalı – Ovacık</td><td>920 → hill of 1,050 → 1,010 m</td>" + num("{h1}") + num("4.5%") + "<td>A tunnel under the hill. The official Ayvalı station is on its slope, about 45 m down, and Yayla, this plan's extra stop past the top, about 40 m; both need lifts.</td>"),
 ("<td>M6 Forum – Kafkas – Bağlum</td><td>990 → 1,210 → 1,180 m</td>" + num("6.9"), "<td>M6 Ankara Forum – Kafkas – Bağlum</td><td>1,000 → 1,210 → 1,180 m</td>" + num("{h2}")),
 ("<td>970 → 1,120 → 990 m</td>" + num("5.1") + num("4.5%") + "<td>Ufuktepe is on the north slope of its hill, 19 m down; at the top it would be about 79 m down.</td>", "<td>970 → 1,120 → 1,000 m</td>" + num("{north}") + num("4.5%") + "<td>The official Ufuktepe station is high on its hill, about 35 m down, and needs lifts.</td>"),
 ("<td>1,060 → 1,210 → 1,170 m</td>" + num("8.6") + num("4.5%") + "<td>The climb onto the Çankaya hills. Dikmen is 43 m and Malazgirt 38 m down and need lifts.</td>", "<td>1,050 → 1,210 → 1,180 m</td>" + num("{h3}") + num("4.5%") + "<td>The climb onto the Çankaya hills. Dikmen is about 40 m down and needs lifts; Malazgirt and Akpınar are 25–30 m down.</td>"),
 (num("11.0") + num("4.5%") + "<td>Crosses valleys and ridges from side to side, so its stations are 12–50 m down. Tuzluçayır, under Ankaray, is the deepest.</td>", num("{h4}") + num("4.5%") + "<td>Crosses valleys and ridges from side to side, so its stations are 12–50 m down. Çankaya and Tuzluçayır, under Ankaray, are the deepest.</td>"),
 ("<td>900 → 1,000 → 1,050 m</td>" + num("5.5"), "<td>900 → 1,000 → 1,050 m</td>" + num("{h5}")),
 ("<td>870 → 1,200 m</td>" + num("12.6"), "<td>870 → 1,200 m</td>" + num("{tedk}")),
 ("shallow in valleys. Akpınar is 28 m down.", "shallow in valleys. Atatürk Sitesi, under M2's station, is about 25 m down. M8 passes M2's Akpınar 90 m lower, in the valley, so the two lines meet at Atatürk Sitesi instead."),
 ("with Atapark 36 m down, and viaducts", "with Atapark about 35 m down, and viaducts"),
 ("<td>890 → 940 → 900 m</td>" + num("3.6") + num("4.5%") + "<td>Başkent Üniversitesi station is north of the campus, 22 m down; on the hill beside it, it would be about 52 m down.</td>", "<td>890 → 990 → 900 m</td>" + num("{h6}") + num("4.5%") + "<td>The official Başkent Üniversitesi station is south of the campus, about 20 m down. Beyond it the tunnel runs up to about 65 m under the hill.</td>"),
 ("<td>1,010 → 1,130 → 1,070 m</td>" + num("6.2"), "<td>1,030 → 1,010 → 1,130 → 1,060 m</td>" + num("{t14}")),
 ("<td>930 → 1,120 m</td>" + num("4.2"), "<td>930 → 1,120 m</td>" + num("{h7}")),
 ("<td>970 → 1,110 → 950 m</td>" + num("2.3") + num("–") + "<td>Over the hill that M6 passes under, for homes 80–140 m above both lines.</td>", "<td>990 → 1,110 → 950 m</td>" + num("{tf2}") + num("–") + "<td>Over the hill that M6 passes under, for homes up to about 120 m above M6 and 150 m above T6.</td>"),
 ("<td>1,100 → 1,200 → 1,250 m</td>" + num("1.7"), "<td>1,120 → 1,200 → 1,250 m</td>" + num("{tf4}")),
]
TR = [
 ("kalan 6,57 km yine de burada çizilen hattan uzundur, yani resmi güzergâh daha kıvrımlı olabilir.", "kalan 6,57 km buradaki {north} km ile uyuşur. M5'in planlanan kesimi, M6 ve M3 için yayımlanan uzunluklar da uç istasyonların ötesindeki ya da depoya giden hatları içerir."),
 ("; ötekiler sokak haritasında çizilen hatlar boyunca ölçülmüştür.", "; ötekiler sokak haritasında çizilen hatlar boyunca ölçülmüştür, planlanan hatlar orada resmi güzergâhlarını izler " + c(39) + "."),
 ("9 istasyonlu 17,7 km yaklaşık 22–25 dakika sürmelidir.", "9 istasyonlu {m5} km yaklaşık 18–22 dakika sürmelidir."),
 ("Önerilen istasyon adları geçicidir. Önerilen istasyonlar adını aldıkları mahalle ya da yerde; resmi planlardaki ama yeri henüz yayımlanmamış istasyonlar (M4, M6, M3'ün Pursaklar sonrası ve Çubuk hafif raylısı) yayımlanan sırayla, adaşlarına yaklaşık 1 km mesafede yer alır; hatların uzunluğu yayımlanandan en çok yaklaşık %10 farklıdır.",
  "Planlanan hatlar ve istasyonları resmi güzergâhlarında çizilmiştir; güzergâhlar, OpenStreetMap katılımcılarının projelerin ÇED raporlarından ve yayımlanan haritalardan işlediği hallerdir " + c(39) + ": Natoyolu'na Ankaray, Yaşamkent'e M1, M2, M3, Devlet Mahallesi'ne kadar M4, Turgut Özal ile Ümitköy arasında M5, Ankara Forum'a kadar M6 ve Çubuk hafif raylısı. Bu hatlardaki üç durağı bu plan ekler: M3'te Pursaklar Güney ve Saray, M6'da Yayla. M5'in planlanan kesiminde yalnızca hat işlenmiştir; istasyonları, adını aldıkları yerlere hattın en yakın noktalarındadır. Planlanan fünikülerin güzergâhı da haritada yoktur. Önerilen istasyonlar adını aldıkları mahalle ya da yerdedir ve adları geçicidir."),
 ("Atapark yoğun mahallesinin ortasındadır; M2'nin Ovacık istasyonuna kuş uçuşu yaklaşık 1,2 km, yürüyerek yaklaşık 1,5 km uzaklıktadır, bu yüzden", "Atapark yoğun mahallesinin ortasındadır; M2'nin Ovacık ve Sanatoryum istasyonlarına kuş uçuşu yaklaşık 1 km uzaklıktadır, bu yüzden"),
 ("M4'te Alsancak ve Ahimesut kendi mahallelerinde, Bağlıca – Alsancak – Ahimesut sırasıyla yer alır; eskiden Ahi Evran adını taşıyan istasyon Elvan adını alır. Ahi Evran artık Sincan'ın Ahi Evran mahallesindeki hafif raylı durağıdır.", "M4'ün istasyonları resmi sırayı izler: Bağlıca – Ahimesut – Alsancak – Elvan. Elvan, resmi plandaki Ahi Evran'dır; Sincan hafif raylısının Sincan'ın Ahi Evran mahallesinde bir durağı olduğu için adı değiştirilmiştir."),
 ("Yaşamkent Siteler ise Yaşamkent Merkez'in 1,3 km ötesinde", "Yaşamkent Siteler ise Yaşamkent Merkez'in {yass} km ötesinde"),
 ("duraklarıyla 4,1 km sonra M4'ün Ahimesut istasyonuna, ardından Sincan'a gider: 19,8 km, 17 durak, yaklaşık 31 dakika. Ahimesut'un doğusundaki", "duraklarıyla {t4a} km sonra M4'ün Elvan istasyonuna, ardından Sincan'a gider: {t4} km, 17 durak, yaklaşık 31 dakika. Elvan'ın doğusundaki"),
 ("aralarında 1,8 km olan iki istasyonu vardır: Pursaklar Güney ve Pursaklar Kuzey.", "aralarında {purs} km olan iki istasyonu vardır: Pursaklar Güney ve Pursaklar Kuzey. Resmi plandaki istasyon Kuzey'dir."),
 ("M3'ün uzun aralıklarında iki durak daha vardır: Kuzey Ankara ile Pursaklar Güney arasında Baraj, Sarayköy ile Fuar arasında Saray. İkisi de yanındaki istasyona 1,4 km'den yakın değildir. 26.000 kişiyi daha 1 km yakınına getirirler; günlük girişleri 9.300 ve 4.126 olur. Trenler bu duraklar yüzünden havalimanına yaklaşık 2 dakika geç varır ve ekspres onları daha sık geçer; bu yüzden ikisi birlikte günde, girişlerinin tamamını değil, yaklaşık 10.000 yolculuk ekler. İstasyon başına varsayılan 50–80 milyon $ ile 0,10–0,16 milyar $ tutarlar; bu, sayfadaki toplamlara dahil değildir. Sözleşmesi imzalanan hatta onlar da yoktur; ikinci Pursaklar istasyonuyla birlikte üzerinde anlaşılması gerekir.",
  "M3'ün uzun bir aralığında bir durak daha vardır: Sarayköy ile Fuar arasında, ikisine de yaklaşık 2 km uzaklıktaki Saray. 11.000 kişiyi daha 1 km yakınına getirir, günlük girişi 4.126 olur ve yaklaşık 3.300 yolculuk ekler. Varsayılan 50–80 milyon $ ile 0,05–0,08 milyar $ tutar; bu, sayfadaki toplamlara dahil değildir. Sözleşmesi imzalanan hatta o da yoktur; ikinci Pursaklar istasyonuyla birlikte üzerinde anlaşılması gerekir. Kuzey Ankara ile Pursaklar Güney arasındaki Baraj durağı plandan çıkarıldı: resmi güzergâhta M3'ü kazandırdığı kadar yavaşlatır ve neredeyse hiç yolculuk eklemezdi."),
 ('<td class="num">82,77</td><td class="num">35</td><td class="num">93–107</td><td class="num">10</td>', '<td class="num">88,02</td><td class="num">35</td><td class="num">96–109</td><td class="num">11</td>'),
 ('<td class="note">Elmadağ hattı, Başkentray</td><td class="num">80</td><td class="num">3</td>', '<td class="note">Elmadağ hattı, Başkentray</td><td class="num">78</td><td class="num">5</td>'),
 ("Beş hizmet zirvede 60 tren gerektirir", "Beş hizmet zirvede 61 tren gerektirir"), ('<td></td><td></td><td></td><td class="num">60</td></tr></tfoot>', '<td></td><td></td><td></td><td class="num">61</td></tr></tfoot>'),
 ("Trenler Gökçeyurt ve Hasanoğlan'da, ara sıra Lalahan'da karşılaşır; Elmadağ'dan gelenler oralarda toplam yaklaşık 9 dakika bekler.", "Mevcut hat Kayaş'tan sonra 31,7 km'dir, çünkü kuzeye, Hasanoğlan'a tırmanıp Elmadağ'a geri döner. Trenler hafta içi Gökçeyurt ve Hasanoğlan'da, hafta sonu çoğunlukla Kayaş ve Lalahan'da karşılaşır; Elmadağ'dan gelenler oralarda toplam yaklaşık 7–9 dakika bekler."),
 ("Elmadağ kesimi Gökçeyurt, Lalahan ve Hasanoğlan'da bekleme hatları,", "Elmadağ kesimi, Lalahan'da bugün bulunanın yanında, Gökçeyurt ve Hasanoğlan'da bekleme hatları,"),
 ("Zirvede bir M3 treni ortalama toplam 4 dakika bekler.", "Zirvede bir M3 treni ortalama toplam 5 dakika bekler."),
 ("Mimar Sinan ve Beylerbeyi'nde durur: 6,2 km, yaklaşık 10 dakika", "Mimar Sinan ve Beylerbeyi'nde durur: {t14} km, yaklaşık 11 dakika"),
 ("(Çankırı Bulvarı) izler: 15,3 km, yaklaşık 18 dakika", "(Çankırı Bulvarı) izler: {t9} km, yaklaşık 18 dakika"),
 ("Mamak'a varır: 12,0 km, yaklaşık 30 dakika", "Mamak'a varır: {t2} km, yaklaşık 31 dakika"),
 ("TOKİ konutlarına varır: 15,8 km, yaklaşık 20 dakika", "TOKİ konutlarına varır: {t7} km, yaklaşık 20 dakika"),
 ("Esertepe'ye (T6) iner: 2,3 km, yaklaşık 8 dakika", "Esertepe'ye (T6) iner: {tf2} km, yaklaşık 7 dakika"),
 ("tepenin üstü Ayvalı'dan 140 m yüksektir.", "tepenin üstü Ayvalı'dan yaklaşık 120 m yüksektir."),
 ("Dikmen Tepe'ye çıkar: 1,7 km, yaklaşık 6 dakika", "Dikmen Tepe'ye çıkar: {tf4} km, yaklaşık 5 dakika"),
 ("burada çizildiği haliyle 16,4 km'dir", "burada çizildiği haliyle {t1} km'dir"),
 ("bu planın İlkbahar'a giden güzergâhı hemen hemen aynı uzunluktadır (15,5 km), ama 13 istasyonu için revize edilmeleri gerekir.", "hat artık 13 istasyonla {m2} km sonra İlkbahar'a ulaştığı için revize edilmeleri gerekir."),
 ("M2 ve M6, M2 deposunun planlandığı Forum'da buluşur; ortak bir depo arazi ve maliyet tasarrufu sağlar.", "M2'nin deposu Forum'da planlanır; M6'nın resmi son istasyonu Ankara Forum 0,7 km uzaktadır ve trenden trene yürüyerek yaklaşık 12 dakika sürer. M6'nın Bağlum uzatması M2'nin Forum istasyonunda durur; böylece 4. aşamadan itibaren aktarma yürümeden yapılır. Ortak bir depo arazi ve maliyet tasarrufu sağlar."),
 ("Yıldırım Beyazıt Ü.'de M3 ile saatlenmiş, aynı peronda aktarma ister;", "Resmi planda M3 üniversiteye, havalimanından hemen önce ayrılan bir kolla ulaşır; trenler bu yüzden Esenboğa Havalimanı'nda yön değiştirir, bu sürücüsüz trenlerle yaklaşık 2 dakika sürer. T1, Yıldırım Beyazıt Ü.'de M3 ile saatlenmiş, aynı peronda aktarma ister;"),
 ("Halka turu 85 dakika sürer", "Halka turu 84 dakika sürer"),
 ("Ümitköy–yerleşkeler–Ayrancı–Mamak", "Ümitköy–yerleşkeler–Dikmen Vadisi–Mamak"),
 ("arasında hat boyunca 12,6 km vardır.", "arasında hat boyunca {tedk} km vardır."),
 ("İstasyonlar tepelerin üstüne konmaz, ama Şentepe, Şahintepe, Tuzluçayır ve TED Koleji yine de 48–62 m derindedir;", "Bu planın kendi istasyonları tepelerin üstüne konmaz, ama Şentepe, Şahintepe, Tuzluçayır, Çankaya ve TED Koleji yine de 45–62 m, resmi yerleriyle Ayvalı ve Dikmen 40–45 m derindedir;"),
 ("noktaları yaklaşık 50 m aralıklı bir arazi modelinden", "noktaları yaklaşık 50–100 m aralıklı bir arazi modelinden"),
 ("<td>M6 Etlik – Ayvalı – Yayla</td><td>920 → 1.050 m'lik tepe → 1.000 m</td>" + num("3,1") + num("%4,5") + "<td>Tepenin altından tünel. Ayvalı istasyonu tepenin eteğinde, 29 m derindedir; tepede olsaydı yaklaşık 116 m derin olurdu.</td>", "<td>M6 Etlik – Ayvalı – Ovacık</td><td>920 → 1.050 m'lik tepe → 1.010 m</td>" + num("{h1}") + num("%4,5") + "<td>Tepenin altından tünel. Resmi Ayvalı istasyonu yamaçta, yaklaşık 45 m; bu planın tepenin ötesine eklediği Yayla yaklaşık 40 m derindedir. İkisine de asansör gerekir.</td>"),
 ("<td>M6 Forum – Kafkas – Bağlum</td><td>990 → 1.210 → 1.180 m</td>" + num("6,9"), "<td>M6 Ankara Forum – Kafkas – Bağlum</td><td>1.000 → 1.210 → 1.180 m</td>" + num("{h2}")),
 ("<td>970 → 1.120 → 990 m</td>" + num("5,1") + num("%4,5") + "<td>Ufuktepe tepenin kuzey yamacında, 19 m derindedir; tepede yaklaşık 79 m derin olurdu.</td>", "<td>970 → 1.120 → 1.000 m</td>" + num("{north}") + num("%4,5") + "<td>Resmi Ufuktepe istasyonu tepesinin üst kısmında, yaklaşık 35 m derindedir; asansör gerekir.</td>"),
 ("<td>1.060 → 1.210 → 1.170 m</td>" + num("8,6") + num("%4,5") + "<td>Çankaya tepelerine tırmanış. 43 m derindeki Dikmen ile 38 m derindeki Malazgirt'e asansör gerekir.</td>", "<td>1.050 → 1.210 → 1.180 m</td>" + num("{h3}") + num("%4,5") + "<td>Çankaya tepelerine tırmanış. Yaklaşık 40 m derindeki Dikmen'e asansör gerekir; Malazgirt ve Akpınar 25–30 m derindedir.</td>"),
 (num("11,0") + num("%4,5") + "<td>Vadileri ve sırtları enine geçer; istasyonları 12–50 m derindedir. En derini, Ankaray'ın altındaki Tuzluçayır'dır.</td>", num("{h4}") + num("%4,5") + "<td>Vadileri ve sırtları enine geçer; istasyonları 12–50 m derindedir. En derinleri Çankaya ve Ankaray'ın altındaki Tuzluçayır'dır.</td>"),
 ("<td>900 → 1.000 → 1.050 m</td>" + num("5,5"), "<td>900 → 1.000 → 1.050 m</td>" + num("{h5}")),
 ("<td>870 → 1.200 m</td>" + num("12,6"), "<td>870 → 1.200 m</td>" + num("{tedk}")),
 ("vadilerde yükselir. Akpınar 28 m derindedir.", "vadilerde yükselir. M2 istasyonunun altındaki Atatürk Sitesi yaklaşık 25 m derindedir. M8, M2'nin Akpınar istasyonunun 90 m aşağısından, vadiden geçer; iki hat bu yüzden Atatürk Sitesi'nde buluşur."),
 ("(Atapark 36 m derinde)", "(Atapark yaklaşık 35 m derinde)"),
 ("<td>890 → 940 → 900 m</td>" + num("3,6") + num("%4,5") + "<td>Başkent Üniversitesi istasyonu yerleşkenin kuzeyinde, 22 m derindedir; yanındaki tepede yaklaşık 52 m derin olurdu.</td>", "<td>890 → 990 → 900 m</td>" + num("{h6}") + num("%4,5") + "<td>Resmi Başkent Üniversitesi istasyonu yerleşkenin güneyinde, yaklaşık 20 m derindedir. Tünel ondan sonra tepenin en çok yaklaşık 65 m altından geçer.</td>"),
 ("<td>1.010 → 1.130 → 1.070 m</td>" + num("6,2"), "<td>1.030 → 1.010 → 1.130 → 1.060 m</td>" + num("{t14}")),
 ("<td>930 → 1.120 m</td>" + num("4,2"), "<td>930 → 1.120 m</td>" + num("{h7}")),
 ("<td>970 → 1.110 → 950 m</td>" + num("2,3") + num("–") + "<td>M6'nın altından geçtiği tepenin üstünden, iki hattın 80–140 m yukarısındaki evler için.</td>", "<td>990 → 1.110 → 950 m</td>" + num("{tf2}") + num("–") + "<td>M6'nın altından geçtiği tepenin üstünden, M6'nın yaklaşık 120 m, T6'nın 150 m yukarısına kadarki evler için.</td>"),
 ("<td>1.100 → 1.200 → 1.250 m</td>" + num("1,7"), "<td>1.120 → 1.200 → 1.250 m</td>" + num("{tf4}")),
]
HAND_EN = [                                                                      # figures from the new run in sentences that fill.py does not know
 ('every 4, 2, 5 and 5 minutes, on platforms', 'every 4, 2, 4 and 5 minutes, on platforms'),
 ('run pairs every 3, 2.5, 4 and 3 minutes', 'run pairs every 3, 3, 4 and 3 minutes'),
 ('With the trains every 6 minutes that it needs, it brings about 5,400 more trips a day', 'With trains every 7.5 minutes, it brings about 4,400 more trips a day'),
 ('Taken alone, against trains every 6 minutes that turn back', 'Taken alone, against trains every 7.5 minutes that turn back'),
 ('would add only about 1,100 more.</li>', 'would add only about 1,200 more.</li>'),
 ('about 6,000 trips.', 'about 5,100 trips.'),
 ('The second brings about 9,000 trips a day but is not in the contracted line,', 'The second, Güney, brings about 3,100 trips a day but is not in the contracted line,'),
 ('instead of about 131,700 without them', 'instead of about 126,900 without them'),
 ('against $2–4 for the Çubuk light rail', 'against $3–4 for the Çubuk light rail'),
 ('<td class="num">2.69 M</td>', '<td class="num">2.67 M</td>'),
 ('<td class="num">4.00 M</td>', '<td class="num">3.97 M</td>'),
 ('<td class="num">4.78 M</td>', '<td class="num">4.75 M</td>'),
 ('140 km/h would need about 1,500 m and save the Airport Express just over a minute.', '140 km/h would need about 1,500 m and save the Airport Express just over a minute. The official route has one tighter bend there, about 370 m before Sarayköy, where trains slow to about 85 km/h; the margin in the running times covers it.'),
 ('<td class="num">90 a loop</td><td class="num">44</td>', '<td class="num">90 a loop</td><td class="num">43</td>'),
]
HAND_TR = [
 ('<td class="num">tur 90</td><td class="num">44</td>', '<td class="num">tur 90</td><td class="num">43</td>'),
 ('yaklaşık 6.000 yolculuk getirir.', 'yaklaşık 5.100 yolculuk getirir.'),
 ('Çubuk hafif raylısında 2–4 $', 'Çubuk hafif raylısında 3–4 $'),
 ('sırasıyla 4, 2, 5 ve 5 dakikada bir', 'sırasıyla 4, 2, 4 ve 5 dakikada bir'),
 ('sırasıyla 3; 2,5; 4 ve 3 dakikada bir', 'sırasıyla 3, 3, 4 ve 3 dakikada bir'),
 ("Gerektirdiği 6 dakikada bir trenle birlikte, Başpınar'da biten bir hatta göre günde yaklaşık 5.400 yolculuk", "7,5 dakikada bir trenle, Başpınar'da biten bir hatta göre günde yaklaşık 4.400 yolculuk"),
 ('Tek başına, 6 dakikada bir gelip', 'Tek başına, 7,5 dakikada bir gelip'),
 ('uzatılması yalnızca yaklaşık 1.100 yolculuk', 'uzatılması yalnızca yaklaşık 1.200 yolculuk'),
 ('İkincisi günde yaklaşık 9.000 yolculuk getirir,', 'İkincisi, Güney, günde yaklaşık 3.100 yolculuk getirir,'),
 ("günde yaklaşık 131.700 iken 94.600'e iner", "günde yaklaşık 126.900 iken 89.800'e iner"),
 ('<td class="num">2,69 milyon</td>', '<td class="num">2,67 milyon</td>'),
 ('<td class="num">4,00 milyon</td>', '<td class="num">3,97 milyon</td>'),
 ('<td class="num">4,78 milyon</td>', '<td class="num">4,75 milyon</td>'),
 ("ve Havalimanı Ekspresi'ne bir dakikadan biraz fazla kazandırır.", "ve Havalimanı Ekspresi'ne bir dakikadan biraz fazla kazandırır. Resmi güzergâhta orada daha dar bir kurp vardır: Sarayköy'den önce yaklaşık 370 m; trenler orada yaklaşık 85 km/sa'e yavaşlar, sürelerdeki pay bunu karşılar."),
]
XY = {"ahielvan": [40, 1140], "alsancak": [40, 1194], "ahimesut": [40, 1247], "forum6": [860, 400], "akpinar": [1190, 1600], "ataturksitesi": [1160, 1660], "aymy": [1120, 1700], "tedk": [1080, 1740]}
DATA = [
 ('"kuyubasi","kuzeyankara","baraj3","pursakg","pursakk","saraykoy","saray3","fuar","esenboga","ybu"]],', '"kuyubasi","kuzeyankara","pursakg","pursakk","saraykoy","saray3","fuar","esenboga","ybu"]],'), ('"kuyubasi","kuzeyankara","baraj3","pursakg","pursakk","saraykoy","saray3","fuar","esenboga","ybu"],\n', '"kuyubasi","kuzeyankara","pursakg","pursakk","saraykoy","saray3","fuar","esenboga","ybu"],\n'),
 ('["kurtulusa", "kurtulusb"]];', '["kurtulusa", "kurtulusb"], ["forum", "forum6", 1]];'),          # 1: listed as a walk, not drawn, as M6 runs there too
 ('["devletmh","sapka","eryaman","ahielvan","ahimesut","alsancak","baglica","baskentu","konutkent"]', '["devletmh","sapka","eryaman","ahielvan","alsancak","ahimesut","baglica","baskentu","konutkent"]'),
 ('["M6", "pr", ["forum","kanuni7"', '["M6", "pr", ["forum6",[860,390],[890,360],"forum","kanuni7"'), ('"ayvali","yayla","ovacik7","forum"]]', '"ayvali","yayla","ovacik7","forum6"]]'),
 ('[195,1140],"hikmetozer4","mehmetakif4","ahimesut"', '[195,1140],"hikmetozer4","mehmetakif4","ahielvan"'),
 ('"keklik","akpinar",[1160,1690],"ataturksitesi","oran"', '"keklik","akpinar",[1160,1630],"ataturksitesi",[1160,1690],"oran"'),
 ('"gokkusagi",[1070,1540],"akpinar","aymy","tedk",[1080,1760]', '"gokkusagi","ataturksitesi","aymy","tedk",[1080,1760]'),
 ('M4: ["konutkent","baskentu","baglica","alsancak","ahimesut","ahielvan"', 'M4: ["konutkent","baskentu","baglica","ahimesut","alsancak","ahielvan"'),
 ('"ayvali","yayla","ovacik7","forum","kanuni7"', '"ayvali","yayla","ovacik7","forum6","forum","kanuni7"'),
 ('T4: ["etimesgut","agustos4","hikmetozer4","mehmetakif4","ahimesut"', 'T4: ["etimesgut","agustos4","hikmetozer4","mehmetakif4","ahielvan"'),
 ('"cigdem","gokkusagi","akpinar","aymy"', '"cigdem","gokkusagi","ataturksitesi","aymy"'),
 ("LINKS.forEach(([a, b]) => {\n    const [x1, y1]", "LINKS.forEach(([a, b, drawn]) => {\n    if (drawn) return;\n    const [x1, y1]"),
 ('ahimesut: "NW"', 'ahielvan: "NW", ahimesut: "W", alsancak: "W", forum6: "W"'), ('ataturksitesi: "S0"', 'ataturksitesi: "E"'), (' forum: "W"', ' forum: "NW"'),
]
def put(t, a, b, n=1): assert t.count(a) == n, (t.count(a), a[:110]); return t.replace(a, b)
for f, E in (("en1.html", EN + HAND_EN), ("tr1.html", TR + HAND_TR)):
    tr = f[0] == "t"; t = open(W + f, encoding="utf-8").read()
    for a, b in fill(E, tr): t = put(t, a, b)
    i, j = t.index("const LINKS = ["), t.index("const RIDE = {"); d, z = t[i:j], t[j:]                                          # the timetable data further down has its own lists of stations
    for a, b in DATA[:-4]: d = put(d, a, b)
    t = t[:i] + d + z
    for a, b in DATA[-4:]: t = put(t, a, b)
    # names and places of the stations
    i = t.index("const G = {"); j = t.index("\n};", i); g = t[i:j]; seen = set()
    def one(m):
        s = m[1]; seen.add(s)
        if s not in S: return m[0]
        return f'{s}: [{S[s]["lat"]:.4f}, {S[s]["lon"]:.4f}, "{S[s]["name"]}"' if s in MOVED else m[0]
    P0 = json.load(open(W + "m0/data/network.json", encoding="utf-8"))["stations"]; MOVED = {s for s in S if s not in P0 or P0[s] != S[s]}
    g = re.sub(r'(\w+): \[(-?[\d.]+), (-?[\d.]+), "([^"]*)"', one, g); new = [s for s in S if s not in seen and s in MOVED]; assert new == ["forum6"], new
    g = put(g, '"Hasanoğlan", "i"]', '"Hasanoğlan"]')
    g, n = re.subn(r'baraj3: \[[^\]]*\], ', "", g); assert n == 1
    g = g.replace('ovacik7: [', f'forum6: [{S["forum6"]["lat"]:.4f}, {S["forum6"]["lon"]:.4f}, "Ankara Forum"], ovacik7: [', 1); t = t[:i] + g + t[j:]
    i = t.index("const XY = ") + 11; o, k = json.JSONDecoder().raw_decode(t[i:]); o.update(XY); del o["baraj3"]; t = t[:i] + json.dumps(o, separators=(",", ":")) + t[i + k:]
    # line names, notes, register
    t = put(t, "Batıkent – Ümitköy – Ayrancı – Mamak", "Batıkent – Ümitköy – Dikmen Vadisi – Mamak"); t = put(t, "Mamak – Ayrancı – ODTÜ", "Mamak – Dikmen Vadisi – ODTÜ"); t = put(t, "Etimesgut – Ahimesut – Elvankent", "Etimesgut – Elvan – Elvankent")
    t = put(t, "Ovacık – Forum – Bağlum", "Ovacık – Ankara Forum – Bağlum")
    a = re.search(r'kurtulusb: "[^"]*"', t[t.index("const NOTES"):])[0]
    t = put(t, a, a + (', forum: "Ankara Forum\'a (M6) yürüme bağlantısı", forum6: "Forum\'a (M2) yürüme bağlantısı"' if tr else ', forum: "Walking link to Ankara Forum (M6)", forum6: "Walking link to Forum (M2)"'))
    a, b = lengths.sec(t); s = t[a:b]
    s = put(s, '"YHT Gar – Forum"', '"YHT Gar – Ankara Forum"'); m = re.search(r'\["M3", "ct", .*?, [\d.]+, "15"', s)[0]; s = put(s, m, m[:-4] + '"14"'); m = re.search(r'\["M6", "pr", "Forum – Bağlum", [\d.]+, "4"', s)[0]; s = put(s, m, m.replace('"Forum –', '"Ankara Forum –').replace('"4"', '"5"'))
    on, old = ("Resmi güzergâhta ölçülmüş", "Haritada ölçülmüş") if tr else ("Measured on the official route", "Measured on the map"); n = 0; out = []
    for r in s.split("\n"):
        if ('"pl"' in r or '"ct"' in r or 'Natoyolu"' in r and '"uc"' in r) and not r.startswith('  ["F1"'):
            assert old in r, r; r = r.replace(old, on); n += 1
            if '"M2", "pl", "Kızılay' in r: r = r.replace(on, on + ("; yayımlanan 18,52" if tr else "; published 18.52"))
        out.append(r)
    assert n == 9, n; t = t[:a] + "\n".join(out) + t[b:]
    # the source
    m = re.search(r'<span id="src38">.*?</span>', t, re.S)[0]; link = '<a href="https://www.openstreetmap.org/way/%s">%s</a>'
    W_ = [(1071040562, "Dikimevi–Natoyolu"), (1071375162, "Koru–Yaşamkent–Bağlıca"), (1346392204, "Bağlıca–Devlet Mahallesi"), (1071671794, "Şehitler–Forum"), (1071676844, "Kızılay–İlkbahar"), (1456685079, "YHT Gar–Esenboğa"), (1443581368, "Gar–Etlik–Ovacık"), (1455536465, "Ümitköy–Turgut Özal"), (1443787733, "Yıldırım Beyazıt Ü.–Çubuk")]; links = ", ".join(link % w for w in W_)
    t = put(t, m, m + ("\n" + SRC + (f"OpenStreetMap, planlanan hatların resmi güzergâhları: {links}. Bir bölümü kaynak olarak projelerin ÇED dosyalarını gösterir; Dikmen ve Bağlıca hatları yayımlanan haritalardan çizilmiştir.</span>" if tr else f"OpenStreetMap, official routes of the planned lines: {links}. Some name the projects' environmental files as their source; the Dikmen and Bağlıca lines are drawn from published maps.</span>")))
    open(W + f, "w", encoding="utf-8").write(t)
print("official routes on the pages")
