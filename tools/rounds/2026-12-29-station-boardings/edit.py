"""The station directory shows boardings of each line at each station instead of the station's entries. Run after the model's boardings.py, on en1.html and tr1.html."""
import sys, os, json; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from paths import WORK as W
B = json.load(open(W + "model/results/boardings.json", encoding="utf-8")); J = json.dumps(B, separators=(",", ":"))
def both(loc, tip, unit): return [
 ('${STN[id] ? STN[id][2].toLocaleString("%s") : "–"}</td>' % loc, '${items.findIndex(x => x[0] === id) < i || (own !== code && !i) ? "–" : BRD[own][id].toLocaleString("%s")}</td>' % loc),                  # a loop's closing stop and a branch's junction are counted where they are first listed
 ('<td class="num">${fmtP(STN[id] && STN[id][1])}</td><td class="num">${items', '<td class="num">${fmtP(STN[id] && STN[id][1])}</td><td class="num" title="%s ${STN[id][2].toLocaleString("%s")}">${items' % (tip, loc)),
 ('CUM[code][CUM[code].length - 1])} km</span>', 'CUM[code][CUM[code].length - 1])} km · ${(Math.round((/^B1/.test(code) ? items.reduce((t, x, i) => t + (i || code === "B1" ? BRD.B1[x[0]] : 0), 0) : RL.rows[code][6] * 1000) / 100) * 100).toLocaleString("%s")} %s</span>' % (loc, unit))]
EN = both("en-US", "Journeys that start at this station, all lines:", "boardings a day") + [
 ('<th class="num">Entries/day</th>', '<th class="num" title="People getting on this line here on an average day in 2053">Boardings/day</th>'),
 ("The station directory lists residents, feeder area and entries for every station.", "The station directory lists residents, feeder area and boardings for every station."),
 ("Entries are journeys starting at the station on an average 2053 day, including feeder-bus, park-and-ride and airport riders (central estimate).",
  "Boardings are the people who get on this line at the station on an average 2053 day, nights included (central estimate): those who start there, on foot, by feeder bus, park-and-ride or from a flight, and those who change from another line. A station on several lines has a figure for each, and a line's figures add up to its boardings in the ridership table; a dash marks a stop already counted, where a loop closes or a branch begins. Entries, the journeys that start at a station, are on the street map."),
]
TR = both("tr-TR", "Bu istasyonda başlayan yolculuklar, bütün hatlar:", "biniş/gün") + [
 ('<th class="num">Giriş/gün</th>', '<th class="num" title="2053\'te ortalama bir günde burada bu hatta binenler">Biniş/gün</th>'),
 ("İstasyon listesi her istasyonun nüfusunu, besleme alanını ve giriş sayısını verir.", "İstasyon listesi her istasyonun nüfusunu, besleme alanını ve biniş sayısını verir."),
 ("Giriş, ortalama bir 2053 gününde istasyondan başlayan yolculuklardır; besleyici otobüs, park et devam et ve havalimanı yolcularını da içerir (orta tahmin).",
  "Biniş, ortalama bir 2053 gününde, gece dahil, istasyonda bu hatta binenlerdir (orta tahmin): yolculuğuna yürüyerek, besleyici otobüsle, park et devam et ile ya da uçaktan inerek orada başlayanlar ve başka hattan aktarma yapanlar. Birden çok hattın geçtiği istasyonda her hattın kendi sayısı vardır; bir hattın sayıları yolcu tablosundaki binişine eşittir; çizgi, halkanın kapandığı ya da kolun ayrıldığı yerde zaten sayılmış durağı gösterir. Girişler, yani istasyonda başlayan yolculuklar sokak haritasındadır."),
]
for f, E in (("en1.html", EN), ("tr1.html", TR)):
    t = open(W + f, encoding="utf-8").read(); assert "const BRD" not in t
    for x, y in E: assert t.count(x) == 1, (f, t.count(x), x[:90]); t = t.replace(x, y)
    i = t.index("const STN = "); t = t[:i] + "const BRD = " + J + ";\n" + t[i:]; open(W + f, "w", encoding="utf-8").write(t)
print("station boardings on the pages")
