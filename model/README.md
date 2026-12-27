# Ridership model, Ankara Metro 2053

A station-to-station model of trips on the plan's network in 2025, 2032, 2038, 2046 and 2053, with a detailed timetable and a train-by-train simulation. All ridership figures on the plan pages come from this model.

The first version was lost in November 2026. It was rebuilt in December 2026 and then calibrated with sampled road and bus times and estimated car ownership. The first map of where people live came from the first model and was wrong in places, above all in the centre of Yenikent; it was replaced by one made from mapped buildings.

## Run it

```
pip install numpy scipy            # and gcc for sim.c
python3 upgrade.py --ids           # lines, sections and station ids
python3 upgrade.py --remove T5     # one upgrade against the plan; about 20 seconds
python3 run.py                     # the whole network; about 15 minutes the first time
python3 check.py                   # gaps between trains and meets on single track
```

**One upgrade.** `upgrade.py` tests a single change without touching the data: leave a line or section out, extend a line, insert a stop, change an interval or a phase, or load a new line from a JSON file. It reports trips, riders by line, crowding in the central and high case, trains and costs. It uses the same calculation as the full run, so a section left out gives the same figure in both. It keeps the plan's intervals; a line that would need more trains shows up as over 100% full.

**The whole network.** `run.py` works in saved stages: calibration on 2025, intervals, each year, each scenario and each section on its own. A stage is repeated only when something it depends on has changed, so a change that opens in 2053 leaves 2032–2046 as they are, and a run with nothing changed takes seconds. The saved stages are in `cache/`. Run it when an upgrade is adopted, because lines share riders and every section's value depends on the rest of the network.

| File | What it does |
|---|---|
| `net.py` | network, phases and intervals, with an optional upgrade on top |
| `stages.py` | saved stages |
| `purposes.py` | why people travel: shares, lengths, car use and hours of work, school, university, health and other trips |
| `model.py`, `compete.py` | trips, and the choice between rail, car and bus |
| `plan.py` | calibration to 2025 and the demand of any year |
| `timetable.py`, `night.py` | every train of the day and night |
| `simulate.py`, `sim.c` | puts riders on trains |
| `choose.py` | intervals |
| `measure.py`, `run.py`, `report.py`, `low.py` | a day's figures, the full run and its tables |
| `upgrade.py` | tests one upgrade |
| `alternatives.py` | tests of alternatives named on the plan page |
| `buses.py` | car and bus trips today and in 2053, and the buses the feeders need |

`prepare.py` rebuilds `data/cells.csv` and `data/workplaces.csv` from `data/raw`, and also needs `shapely`.

`results/alternatives.json` holds alternatives tested with `alternatives.py`: M9 ending at Başpınar, T11 turning back at Göksu, M1 on through Yenikent in place of T10, M5 on to Fatih, the network without the stops at Pursaklar Kuzey, Pınarbaşı, Satıkadın, Peyami Safa, Baraj and Saray, Ankaray without its walking links, and the network with five minutes for every change.

## Method

1. **Residents.** 2025 neighbourhood counts, spread inside each neighbourhood over its homes on OpenStreetMap (184,000 buildings, `data/raw/osm_homes.csv.gz`): a block of flats weighs 2, a house 0.3, other buildings 1, and 0.35 a floor where floors are mapped. Residential streets stand in where buildings are missing (6% of residents), and the first model's density map or mapped housing land where streets are missing too (under 1%). To 2053 (`data/growth.csv`) the 62 fastest-growing neighbourhoods keep their pace of 2020–2025, fading to 30% of it, housing projects are added at their sites, and the rest of each district follows its trend: 6.88 million people in all. `data/growth_low.csv` holds the total to TÜİK's projection, about 300,000 fewer.
2. **Destinations.** Each purpose has its own. Work goes to jobs: a third are spread like residents, the rest follow mapped workplaces and the zones in `data/zones.csv`. School trips go where children live, university trips to campuses, health trips to 90 hospital sites, and other trips to shops, services and other homes. Bilkent and Etlik city hospitals follow their own reports (about 49,000 and 44,000 patients, companions and visitors on a weekday, besides staff).
3. **Trips.** A resident makes 1.25 motorised trips a day: 43.5% for work, 10% school, 5% university, 7% health and 34.5% other (`purposes.py`). Trips get fewer the longer they take, at a rate fitted for each purpose to the lengths in Istanbul's survey. Contracted minibuses take 17% of work and 45% of school trips, 12% of all motorised trips as in Ankara's survey, and rail cannot win those. Each purpose has its own hours and its own share of weekdays.
4. **Choice** (`compete.py`). Each trip goes by rail, car, or bus or dolmuş, by a logit on door-to-door minutes, for people with and without a car at hand. Waiting for trains counts double and every change counts as 10 extra minutes (`PENALTY` in `simulate.py`). A London Underground study puts a change at about 5 minutes, another study at 15–18. With 10 the 2053 network has 1.87 boardings a trip, like the 1.77–1.84 of China's five busiest metro networks in 2025; without it, 2.12.
5. **Buses.** Direct buses that duplicate rail become feeders as lines open. Where rail is as quick door to door, a trip by bus then takes 10 minutes more (`parallel` in `compete.py`), half the weight of a change, because some direct buses and dolmuş stay. It phases in like the feeders. The low end keeps today's direct buses, the high end turns all of them into feeders.
6. **Roads.** Minutes per km in six areas, fitted to 40 trips at 08:00 on a weekday (`data/sampled_trips.csv`) and eased to a whole day with TomTom's hourly profile. The mean error on a trip left out of the fit is about 7 minutes.
7. **Catchments.** People within 1 km choose between stations by the walk and by how well each one serves them. Every 10 m that a home or workplace lies above the station counts as a minute more on foot (80 m), from ground heights on a 0.001 degree grid (`data/heights.npz`, from the GMRT terrain grid). 80% of residents 1–5 km away can use feeder buses.
8. **Calibration.** The car constant gives the car 45% of today's motorised trips. The rail constant gives today's rail total, with 20% of riders assumed to arrive by bus or car.
9. **2053 level.** Every station moves in a straight line from its own performance in 2025 to that of today's metro and Ankaray together. The low end uses today's average, the high end M1's.
10. **Changes.** A change takes at least 5 minutes, and 3 at the seven stations in `data/changes.csv`, whose new platforms the plan puts right beside, over or under the old ones. This starts in 2032; today's network keeps 5 everywhere. Stations joined on foot are in `walk_links` in `data/network.json`: 7 minutes between trains, as for the passage from Gar to Maltepe on Ankaray, or the minutes given there, 5 for Ankaray's and Başkentray's stations at Kurtuluş.
11. **Trains.** `timetable.py` builds every train, `simulate.py` and `sim.c` put every trip on the trains that arrive first once changes are counted (a backward scan of the timetable for each destination), `night.py` adds the nights. Travel times and riders are repeated until the intervals stop changing. The Airport Express overtakes M3 only at the four stations in `net.PASSING`, chosen from all sets of four for the shortest waits; a waiting M3 train never holds up the next one. Başkentray's pattern is set by hand: from 2046 a 12-minute cycle of four slots gives a train every 3 minutes between Sincan and Kayaş. Distances between stations are measured on the routes of the street map.

## Limits

- Building sizes are mostly unmapped, so tower blocks next to small houses are understated.
- Single lines fit 2025 poorly: see `perf` in `results/for_page.json`.
- Car ownership by district is an estimate from TÜİK's household status data, not a count.
- The sampled public transport times cover EGO's buses, not dolmuş.
- The trips a resident makes, the car's share and the share of riders who arrive by bus or car are assumptions.
- Jobs at industrial zones and hubs, student numbers, and visits to hospitals other than the two city hospitals, in `data/zones.csv`, are assumptions.
- Purposes come from Istanbul in 2006, because Ankara's survey is not published by purpose. How the contracted minibuses' 12% divides between work and school is an assumption.
- Without the contracted minibuses, 2053 would have about 115,000 more trips a day.
- The Polatlı branch is estimated from jobs and residents and then run through the simulation.
- The short changes are a design target, not a measured time. At Gar, Sincan, Eryaman YHT and Batıkent they also depend on new stairs and escalators to platforms that exist today.
- What a section adds is measured by removing it from the full 2053 network. Values within about 3,000 trips of zero are noise.

## Sources

- EGO's buses, routes, riders and km in 2026: [EGO, buses 2013–2026](https://s.ankara.bel.tr/s3/abb/2026/08/24/3a216467-e44e-414f-b3f1-498cdef4f486.pdf).
- Purposes: [Plan Bleu, Urban mobility in Istanbul](https://planbleu.org/sites/default/files/publications/istanbul_final_report.pdf) (2006 survey); [Samsun transport master plan, 2021](https://samsun.bel.tr/uploads/documents/ukome-kararlari/2021-8-ukome-karar-ekleri.pdf) (car use by purpose); Ankara's 2013 survey, quoted in [Ulvi](https://dergipark.org.tr/en/download/article-file/731134) (contracted minibuses).
- Hospitals: [Bilkent, 2025](https://ankarasehir.saglik.gov.tr/TR-1414580/bilkent-sehir-hastanemizde-2025-te-yaklasik-7-milyon-poliklinik-hizmeti-verildi.html), [Etlik, 2023](https://www.iletisim.gov.tr/turkce/yerel_basin/detay/ankara-etlik-sehir-hastanesine-1-yilda-5-milyondan-fazla-basvuru-oldu); other sites from OpenStreetMap.
- Neighbourhood populations by year: [Nüfusune](https://www.nufusune.com/), from TÜİK.
- Changes: [Guo and Wilson, 2011](https://brt.cl/wp-content/uploads/2011/05/Guo-y-Wilson-2011-Londres.pdf), [Transfer penalties in multimodal public transport networks](https://www.researchgate.net/publication/322598299_Transfer_penalties_in_multimodal_public_transport_networks), [China Association of Metros, 2025](https://infosharingp2-oss.camet.org.cn/resources/manual/2026/03/31/789660015317061.pdf).
- Neighbourhood populations, 2025: TÜİK address-based counts, as listed by [Emlakjet / Endeksa](https://www.emlakjet.com/emlak-piyasasi/demografi/ankara), collected on 23 December 2026.
- Neighbourhood boundaries, homes, streets, land use, workplaces and the platforms being built for Başkentray at Sincan OSB, Yenikent-1 and Yenikent-2: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, Open Database License (ODbL). `data/raw/osm_*`, `data/cells.csv` and `data/workplaces.csv` are derived from it and are under the same licence.
- Traffic by hour: [TomTom Traffic Index, Ankara 2025](https://www.tomtom.com/traffic-index/city/ankara).
- Household status by district: TÜİK 2023, via [Bizim Ankara](https://www.bizimankara.com.tr/ilk-kez-aciklandi-en-yuksek-sosyo-ekonomik-seviye-cankayada).
- Riders in 2025, network and growth: the plan page, which lists its own sources.
