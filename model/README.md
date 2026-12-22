# Ridership model, Ankara Metro 2053

A station-to-station model of trips on the plan's network in 2025, 2032, 2038, 2046 and 2053.

All ridership figures on the plan pages come from this model.

**This is a rebuild.** The first version was lost in November 2026, before it was saved anywhere. This one was written in December 2026 from the method described on the plan page. The population map of the first version survived inside the street map and is used here.

## Run it

```
pip install numpy scipy
python3 run.py        # about six minutes; writes results/
```

`prepare.py` rebuilds `data/cells.csv` and `data/workplaces.csv` from `data/raw`. It is only needed if the raw data changes, and also needs `shapely`.

To test a change, edit `data/phases.csv` (which phase each section opens in) or `data/network.json` (stops, distances in km, average speeds, peak intervals), then run again.

## Method

1. **Residents.** 2025 neighbourhood counts are spread inside each neighbourhood by the first model's four-class density map, or over mapped residential land where that map has no data. Districts grow to 2053 as on the plan page, with the named housing projects added at their stations.
2. **Destinations.** Residents, jobs and students. A third of jobs are spread like residents; the rest follow mapped workplaces and the zones in `data/zones.csv`.
3. **Catchments.** People within 1 km choose between stations by the walk and by how much each one reaches, and walk less far to a street tram, funicular or gondola. 80% of residents 1–5 km away can use feeder buses.
4. **Trips per resident** rise with what can be reached by rail (power 0.5), with density (power 0.25) and with how rail compares with the car, and fall with the walk.
5. **Rates.** In 2025 each service gets its own factor, so its riders match the counts. Every station then moves in a straight line to one common level in 2053.
6. **Total in 2053.** The level is set so that the network carries 3.28 million trips a day, about 182 per resident a year, between Madrid's and Stockholm's metros. **This total is an assumption, not a result.** The model works out how it spreads over years, lines and stations.
7. **Routes.** Trips take the quickest route, counting waits and 5 minutes for each change. Sixteen draws of waiting times spread riders over similar routes and shared tracks.
8. **Gondolas** carry no more than their capacity; riders they cannot take are dropped or go elsewhere.

All settings are at the top of `model.py`.

## Checks

| | This model | First model |
|---|---|---|
| Residents within 1 km, 2053 | 4.74 M | 4.67 M |
| 2053 with today's buses and trains half as often | 2.27 M trips | 2.21 M |
| Added by the plan's timetable | +0.90 M | +0.89 M |
| Boardings per trip, 2053 | 1.71 | 1.68 |
| Average trip, 2025 (used to set how fast trips fall off with time) | 7.4 km | 7.4 km |
| Average trip, 2053 | 10.6 km | 12.0 km |

Residents near each station correlate 0.97 with the first model, and entries per station 0.88. `results/lines.csv` and `results/stations.csv` show both side by side. The first model's line and station figures are in `data/first_model_*`.

## Limits

- Jobs at industrial zones, hospitals and hubs, and student numbers, in `data/zones.csv` are assumptions, not counts.
- Single stations can be far off, above all at industrial zones.
- The split between M5, M7 and the Ring is approximate, as they share tracks.
- The Polatlı branch is not modelled. The plan page's separate estimate is added from 2046.
- Only the gondolas are held to their capacity. For other lines, compare `results/peak_loads.csv` with the plan page's capacities.
- What a section adds is measured by removing it from the full 2053 network, so lines that share an area can each look weak on their own. Values within about 3,000 trips of zero are noise.

## Sources

- Neighbourhood populations, 2025: TÜİK address-based counts, as listed by [Emlakjet / Endeksa](https://www.emlakjet.com/emlak-piyasasi/demografi/ankara), collected on 23 December 2026.
- Neighbourhood boundaries, land use and workplaces: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, Open Database License (ODbL), from the Overpass API on 23 December 2026. `data/raw/osm_*`, `data/cells.csv` and `data/workplaces.csv` are derived from it and are under the same licence.
- Riders in 2025, network, timetables and growth: the plan page, which lists its own sources.
