# Ridership model, Ankara Metro 2053

A station-to-station model of trips on the plan's network in 2025, 2032, 2038, 2046 and 2053.

**This is a rebuild.** The first version of the model was lost in November 2026, before it was saved anywhere. This one was written in December 2026 from the method described on the plan page, with population and land-use data collected again. It is close to the first version but not identical, and the plan page's 2053 figures still come from the first one.

## Run it

```
pip install numpy scipy
python3 run.py        # a few minutes; writes results/
```

`prepare.py` rebuilds `data/cells.csv` and `data/workplaces.csv` from `data/raw`. It is only needed if the raw data changes, and also needs `shapely`.

To test a change, edit `data/phases.csv` (which phase each section opens in) or `data/network.json` (stops, distances in km, average speeds, peak intervals), then run again.

## Method

1. **Residents.** 2025 neighbourhood counts are spread over mapped residential land on a 200 m grid. Districts grow to 2053 as on the plan page, with the named housing projects added at their stations.
2. **Destinations.** Residents, jobs and students. A third of jobs are spread like residents; the rest follow mapped workplaces and the zones in `data/zones.csv`.
3. **Catchments.** People within 1 km go to the nearest station, and make more trips the closer they live. 80% of residents 1–5 km away can use feeder buses.
4. **Trips per resident** rise with what can be reached by rail (power 0.5), with density (power 0.25) and with how rail compares with the car.
5. **Rates.** In 2025 each service gets its own factor, so its riders match the counts. New and existing stations then move towards one common level in 2053, at which the network averages 110% of M1's rate today.
6. **Routes.** Trips take the quickest route, counting waits and 5 minutes for each change. Sixteen draws of waiting times spread riders over similar routes and shared tracks.

All settings are at the top of `model.py`.

## How well it matches

| | Model | Plan page |
|---|---|---|
| Trips a day, 2053 | 3.35 M | 3.28 M |
| Residents within 1 km, 2053 | 4.71 M | 4.67 M |
| Boardings per trip, 2053 | 1.68 | 1.68 |
| Average trip, 2025 | 7.5 km | 7.4 km |
| Average trip, 2053 | 10.6 km | 12.0 km |

- The 2025 riders of each service are fitted, so they match by design. The average trip in 2025 was used to set how quickly trips fall off with time.
- The 2053 total was not fitted. Some workplace weights were adjusted while comparing with the plan page, so this is not a fully independent check.
- Station entries in 2053 correlate 0.83 with the plan's station directory. Single stations can be far off.
- `results/` also has figures scaled so that 2025 matches the counts and 2053 matches the plan. Use those next to the plan page.

## Limits

- Jobs at the industrial zones, hospitals, hubs and universities in `data/zones.csv` are assumptions, not counts.
- The split between M5, M7 and the Ring is approximate, and the model puts more riders on the Ring and fewer on M7 than the plan page.
- The Altındağ light rail (T3) and the Etlik–Mamak tram (T2) come out well below the plan page.
- The Polatlı branch is not modelled. The plan page's separate estimate is added from 2046.
- Capacity does not limit riders, except for the gondolas in the scaled figures.
- What a section adds is measured by removing it from the full 2053 network, so lines that share an area can each look weak on their own.

## Sources

- Neighbourhood populations, 2025: TÜİK address-based counts, as listed by [Emlakjet / Endeksa](https://www.emlakjet.com/emlak-piyasasi/demografi/ankara), collected on 23 December 2026.
- Neighbourhood boundaries, land use and workplaces: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, Open Database License (ODbL), from the Overpass API on 23 December 2026. `data/raw/osm_*`, `data/cells.csv` and `data/workplaces.csv` are derived from it and are under the same licence.
- Riders in 2025, network, timetables and growth: the plan page, which lists its own sources.
