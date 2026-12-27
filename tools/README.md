# Tools for the plan pages

These scripts put the model's results into the two plan pages and the street map, and build the website from them.

They work in a folder beside the repository, `ankara-metro-work` (set `WORK` for another place). The commands run from the repository's own folder.

1. `python3 tools/start.py` fills that folder: the pages without the site's links, the street map's files, the model as it is (`m0`) and a copy to change (`model`).
2. Change `model/` there and run it (see `model/README.md`). Text or layout changes go into `en1.html` and `tr1.html`.
3. `python3 tools/fill.py` writes `page-en.html` and `page-tr.html`. It first rebuilds each figure and table from the old results and stops if one does not match the page, so nothing is replaced by guesswork.
4. `python3 tools/mapdata.py` puts the station entries and walking links into the street map's `plan.json`.
5. `python3 tools/website.py` writes the pages, the map, the GeoJSON file and the model into the repository.

| File | What it does |
|---|---|
| `phrases.py` | Every sentence and table cell with a figure from the model, in English and Turkish. When the wording of such a sentence changes on the page, it changes here too. |
| `ttd.py` | The 2053 timetable of every line, in the form the pages read |
| `paths.py` | Where the repository and the working folder are |
| `view/` | Pictures of the diagram and the street map, and a check for script errors (Node with Playwright; the map also needs Leaflet's files, in `LEAFLET`) |
| `rounds/` | The one-off text and layout changes of past rounds, kept as examples. They fit the pages as they were then. |

The model needs Python 3 with NumPy and SciPy, and gcc.

The scripts that drew the lines along the streets are not here. Their result is `map/plan.json`, so moving a line or adding one means editing that file or drawing the route again.
