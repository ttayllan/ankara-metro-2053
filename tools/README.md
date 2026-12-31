# Tools for the plan pages

These scripts put the model's results into the two plan pages and the street map, and build the website from them.

They work in a folder beside the repository, `ankara-metro-work` (set `WORK` for another place). The commands run from the repository's own folder.

1. `python3 tools/start.py` fills that folder: the pages without the site's links, the street map's files, the model as it is (`m0`) and a copy to change (`model`).
2. Change `model/` there and run it (see `model/README.md`). Text or layout changes go into `en1.html` and `tr1.html`.
3. `python3 tools/lengths.py` puts each line's length from the model's network into the register, the ridership table, the section costs and the street map. After step 4, `python3 tools/lengths.py check` stops if two places give different lengths.
4. `python3 tools/fill.py` writes `page-en.html` and `page-tr.html`. It first rebuilds each figure and table from the old results and stops if one does not match the page, so nothing is replaced by guesswork.
5. `python3 tools/mapdata.py` puts the stations' residents, entries and park-and-ride spaces and the walking links into the street map's `plan.json`.
6. `python3 tools/website.py` writes the pages, the map, the GeoJSON file and the model into the repository.

| File | What it does |
|---|---|
| `phrases.py` | Every sentence and table cell with a figure from the model, in English and Turkish. When the wording of such a sentence changes on the page, it changes here too. |
| `prose.py` | Whole passages that explain the model or rest on several of its results: how it works, cars, park-and-ride, what the plan brings, its weak pieces |
| `single.py` | Sentences with single values that no other tool writes: intervals quoted in the texts, results of `alternatives.py`, residents near a few lines, value for money |
| `lengths.py` | One length for every line, wherever a length is written, and the construction costs that follow from it |
| `ttd.py` | The 2053 timetable of every line, in the form the pages read |
| `routes.py` | Drawing lines: cuts a mapped track at stations, finds the shortest way along streets and rounds it to curves of a given radius |
| `depths.py` | How deep a metro line's stations would be on a track that keeps to 4.5% |
| `paths.py` | Where the repository and the working folder are |
| `view/` | Pictures of the diagram and the street map, and a check for script errors (Node with Playwright; the map also needs Leaflet's files, in `LEAFLET`) |
| `rounds/` | The one-off text and layout changes of past rounds, kept as examples. They fit the pages as they were then. |

On 31 December 2026 the light rail lines and gondolas got new numbers, in opening order (`rounds/2026-12-31-renumber`). Rounds before that date use the old ones: T5–T14 and TF2–TF4 meant other lines.

The model needs Python 3 with NumPy and SciPy, and gcc.

`map/plan.json` holds the drawn lines. The scripts that first drew them are lost, but `routes.py` can draw new ones: `rounds/2026-12-29-official-routes` shows how. It keeps the planned lines' official tracks and stations as OpenStreetMap had them in December 2026 and the existing railway to Elmadağ (`official.json`) and the streets around the places it redrew (`streets.json.gz`, from the Overpass API).
