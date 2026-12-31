"""Official alignments of the planned sections, and the plan's own lines rerouted to the official station sites."""
import os, sys; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "..")]
import json
from paths import REPO, WORK as W
from routes import *
OFF = json.load(open(os.path.join(HERE, "official.json"), encoding="utf-8"))                                                   # tracks and stations as mapped in OpenStreetMap, December 2026
T = {k: [xy(p) for p in v] for k, v in OFF["tracks"].items()}
NET = json.load(open(REPO + "model/data/network.json", encoding="utf-8")); S = NET["stations"]; L = NET["lines"]
PL = json.load(open(REPO + "map/plan.json", encoding="utf-8"))
def dec(c):
    x = y = 0; g = []
    for i in range(0, len(c), 2): x += c[i]; y += c[i + 1]; g.append(xy((39.4 + y * 2e-5, 31.9 + x * 2e-5)))
    return g
OLD = {(l["k"], e[0], e[1]): dec(e[4]) for l in PL["lines"] for e in l["e"]}
def old(l, a, b): return OLD[l, a, b] if (l, a, b) in OLD else OLD[l, b, a][::-1]
O = {n: (la, lo) for n, la, lo in OFF["stations"]}
OV = [(la, lo) for n, la, lo in OFF["stations"] if n == "Ovacık"]                          # two stations share the name: M2's and M6's
NEW, POS, KIND = {}, {}, {}                                                      # geometry by line and pair of stations; each line's point at a station; kind of route
def official(l, path, stops, rad=None):
    """Cuts a track at the stations: stops [(id, lat-lon or None for the path's end)]"""
    s = [0. if p == "start" else length(path) if p == "end" else proj(path, xy(p))[1] for _, p in stops]; assert all(a < b for a, b in zip(s, s[1:])), (l, stops, s)
    for (a, _), (b, _), u, v in zip(stops, stops[1:], s, s[1:]): NEW[l, a, b] = cut(path, u, v); KIND[l, a, b] = "o"; POS[l, a] = at(path, u); POS[l, b] = at(path, v)
    for (i, p), u in zip(stops, s):
        if not isinstance(p, str): d = D(at(path, u), xy(p)) * 1000; d > 60 and print("  ", l, i, "station", round(d), "m from the track")
end = lambda l, a, b: old(l, a, b)[-1]                                            # where an existing line's track stops at its station
# Ankaray: already on the mapped track; stations move to their official sites
A = [p for a, b in [("dikimevi", "abidinpasa"), ("abidinpasa", "asikveysel"), ("asikveysel", "tuzlucayir"), ("tuzlucayir", "gzd"), ("gzd", "fahri"), ("fahri", "cengizhan"), ("cengizhan", "aksemsettin")] for p in old("A", a, b)] + old("A", "aksemsettin", "natoyolu")
official("A", A, [("dikimevi", "start"), ("abidinpasa", O["Abidin Paşa"]), ("asikveysel", O["Aşık Veysel"]), ("tuzlucayir", O["Tuzluçayır"]), ("gzd", O["General Zeki Doğan"]), ("fahri", O["Fahri Korutürk"]), ("cengizhan", O["Cengizhan"]), ("aksemsettin", O["Akşemsettin"]), ("natoyolu", O["Natoyolu"])])
# M1 and M4: Koru - Konutkent, then the Yaşamkent and Bağlıca branches
K = T["koru-makas"]; koru = old("M1", "cayyolu", "koru")[-1]
official("M1", [koru] + K + T["yasamkent"][::-1], [("koru", "start"), ("konutkent", O["Konutkent"]), ("yasg", O["Yaşamkent Giriş"]), ("yasm", O["Yaşamkent Merkez"])])
dm = old("M4", "devletmh", "guzelkent")[0]
official("M4", T["baglica"] + T["baglica-devlet"] + [dm], [("konutkent", O["Konutkent"]), ("baskentu", O["Başkent Üniversitesi"]), ("baglica", O["Bağlıca"]), ("ahimesut", O["Ahi Mesut"]), ("alsancak", O["Alsancak"]), ("ahielvan", O["Ahi Evran"]), ("eryaman", O["Eryaman YHT"]), ("sapka", O["Şapka Devrimi"]), ("devletmh", "end")])
# M2: Forum - Şehitler and Kızılay - İlkbahar
sh = old("M2", "sehitler", "dutluk")[0]; kz = old("M2", "adliye", "kizilay")[-1]; ov2, ov6 = (max(OV, key=lambda p: p[1]), min(OV, key=lambda p: p[1]))
official("M2", T["kecioren"] + [sh], [("forum", O["Forum"]), ("ovacik", ov2), ("ufuktepe", O["Ufuktepe"]), ("sanatoryum", O["Sanatoryum"]), ("sehitler", "end")])
official("M2", [kz] + T["dikmen"][::-1], [("kizilay", "start"), ("esat", O["Esat"]), ("kugulu", O["Kuğulu"]), ("dikmenvadisi", O["Dikmen Vadisi"]), ("cetinemec", O["Çetin Emeç"]), ("ovecler", O["Öveçler"]), ("dikmen", O["Dikmen"]), ("malazgirt", O["Malazgirt"]), ("keklik", O["Keklik Pınarı"]), ("akpinar", O["Akpınar"]), ("ataturksitesi", O["Atatürk Sitesi"]), ("oran", O["Oran Sitesi"]), ("trt", O["TRT"]), ("ilkbahar", O["İlkbahar Mahallesi"])])
# M3: the main line to the airport, with this plan's extra stops where they fall on it, and the university branch, reached by reversing at the airport
m3 = T["esb1"] + T["esb2"]; near = lambda s: (S[s]["lat"], S[s]["lon"])
official("M3", m3, [("gar", O["YHT Garı"]), ("hastane7", O["Hastaneler"]), ("demirb", O["Demirlibahçe"]), ("siteler", O["Siteler"]), ("gunesevler9", O["Güneşevler-Solfasol"]), ("kuyubasi", O["Kuyubaşı"]), ("kuzeyankara", O["Kuzey Ankara"]), ("pursakg", (40.0312, 32.9037)), ("pursakk", O["Pursaklar"]), ("saraykoy", O["Sarayköy"]), ("saray3", near("saray3")), ("fuar", O["Fuar"]), ("esenboga", O["Esenboğa"])])
b = T["esb3"][::-1]; j = proj(m3, b[0])[1]; e = proj(m3, xy(O["Esenboğa"]))[1]; u = proj(b, xy(O["Üniversite"]))[1]
NEW["M3", "esenboga", "ybu"] = cut(m3, e, j) + cut(b, .03, u); KIND["M3", "esenboga", "ybu"] = "o"; POS["M3", "ybu"] = at(b, u)
# Başkentray to Elmadağ: the existing single track, which climbs north to Hasanoğlan and comes back south by Lalabel
official("B1", T["elmadag"], [("kayas", "start"), ("mavigol", near("mavigol")), ("gokceyurt", near("gokceyurt")), ("lalahan", (39.97063, 33.11713)), ("hasanoglan", (39.98217, 33.16388)), ("roketsan", near("roketsan")), ("elmadag", "end")])
for k in list(KIND):
    if k[0] == "B1": KIND[k] = "t"
# M5: Turgut Özal - Ümitköy. The project names the stations but no mapped sites, so they sit at the nearest point of the official track; İnönü by the crossover next to it
official("M5", T["m2m3"], [("turgutozal", near("turgutozal")), ("c1940", near("c1940")), ("batikent", near("batikent")), ("inonu", (39.9535, 32.7172)), ("sasmaz", near("sasmaz")), ("havaduragi", near("havaduragi")), ("msblojman", near("msblojman")), ("mitmsb", near("mitmsb")), ("umitkoy", near("umitkoy"))])
# M6: Gar - Ankara Forum
official("M6", T["etlik"][::-1], [("gar", O["YHT Garı"]), ("abb", O["Ankara Büyükşehir Belediyesi"]), ("akkopru", O["Ankamall"]), ("etlik", O["Etlik Şehir Hastanesi"]), ("antares", O["Antares"]), ("etlikm", O["Etlik"]), ("ayvali", O["Ayvalı"]), ("ovacik7", ov6), ("forum6", O["Ankara Forum"])])
if __name__ == "__main__":
    print({l: round(sum(length(g) for k, g in NEW.items() if k[0] == l), 2) for l in dict.fromkeys(k[0] for k in NEW)})
    for (l, a, b), g in NEW.items(): print(l, a, b, round(length(g), 2), "R", round(radius(g)[0]), "| before", round(length(old(l, a, b)), 2) if (l, a, b) in OLD or (l, b, a) in OLD else "-")
