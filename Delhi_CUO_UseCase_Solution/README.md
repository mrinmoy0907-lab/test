# Delhi CUO: National Spatial Grid Use-Case Solution

This package uses the Delhi PMGS layer list to deliver three things:

1. **Use case × layer × attribute mapping (Excel)** for all **8 CUO use cases**: `docs/UseCase_Layer_Attribute_Mapping.xlsx`
2. **Simulated Delhi data**: open-source geometry plus simulated department attributes on a **500 m National Spatial Grid** (6,064 cells covering NCT Delhi)
3. **Three working use-case engines** (the most complex ones) with a map dashboard:
   * **UC1: River & Watershed Management** (pollution, wastewater treatment gap, flood risk, groundwater recharge, prioritised projects)
   * **UC5: TOD & Metro Influence Zones** (development potential, infrastructure readiness, multimodal gap, station ranking)
   * **UC6: Utility Networks** (water supply, sewerage and storm-water gaps, with action quantities and indicative cost)

---

## Quick start: Windows company PC (private venv, no admin, no Node.js)

The steps are the same as for the Pushkaralu and Nashik twins:

1. **Python 3.10, 3.11, 3.12 or 3.13 (64-bit).** From python.org choose *Install for me only* (no admin needed) and tick
   *Add python.exe to PATH*, or install it from the company software portal.
   You can also copy a Python folder named `Python313` next to this folder, or run `set DL_PYTHON=C:\path\python.exe` in the same window.
2. Unzip the download, e.g. to `C:\Users\<you>\Delhi_CUO_UseCase_Solution`. Avoid slow OneDrive-synced folders.
3. Double-click **`run.bat`**.
   * The first run creates a private virtual environment `.venv` in this folder and installs
     `numpy, pandas, shapely, openpyxl` into it (~60 MB, 1-3 min). Nothing is installed system-wide.
   * The analysis then runs (~1 min) and the dashboard opens at **http://localhost:8050**.
     Keep the black window open. Closing it stops the dashboard.
   * Packages are reinstalled only when `requirements.txt` changes. Later runs need no internet.
4. `run.bat view` only opens the dashboard with the last results, without re-running the analysis.
   **`OPEN_DASHBOARD.bat`** opens the pre-computed results directly, without Python.

**Behind a company proxy:** if the package download fails, run these in the same window
`set HTTPS_PROXY=http://proxy:8080` and `set HTTP_PROXY=http://proxy:8080`, then run `run.bat` again.
For certificate errors: `.venv\Scripts\python -m pip config set global.cert C:\path\company-ca.pem`.

**Offline install** (no access to PyPI): on any PC with internet and the *same Python version*, run
`download_wheels.bat` (or `py -3.12 -m pip download -r requirements.txt -d wheels --only-binary=:all: --platform win_amd64`).
Copy the `wheels` folder next to `run.bat` on the offline PC. `run.bat` then installs only from that folder.

Manual equivalent of `run.bat`:

```bat
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python src\run_all.py --no-browser
.venv\Scripts\python src\serve.py 8050
```

Linux / macOS: `./run_linux_mac.sh` (or `./run_linux_mac.sh view`)

---

## Folder structure

```
Delhi_CUO_UseCase_Solution/
├── run.bat                     <- one-click: private .venv + run + dashboard on localhost:8050
├── OPEN_DASHBOARD.bat          <- open last results directly (no Python)
├── download_wheels.bat         <- prepare "wheels" folder for an offline PC
├── run_linux_mac.sh
├── config.json                 <- weights, thresholds, unit costs, simulation sizes (edit & re-run)
├── requirements.txt
├── docs/
│   ├── UseCase_Layer_Attribute_Mapping.xlsx   <- DELIVERABLE 1 (6 sheets)
│   ├── explainer/index.html    <- animated explainer deck (open in browser, arrow keys)
│   └── input/                  <- your CUO_USECASE.docx and Delhi_PMGS_Status.xlsx
├── data/
│   ├── open_source/            <- Delhi boundary, 290 MCD wards, railway stations (DataMeet)
│   └── simulated/              <- 27 simulated PMGS layers (GeoJSON) + grid_base.csv
├── src/
│   ├── mapping_spec.py         <- master spec: use case -> layer -> attributes -> indicator
│   ├── build_mapping_excel.py
│   ├── generate_data.py        <- grid + simulated layers (seeded, reproducible)
│   ├── uc1_river_watershed.py
│   ├── uc5_tod_metro.py
│   ├── uc6_utility_networks.py
│   └── run_all.py              <- pipeline
├── output/UC1|UC5|UC6/         <- <UC>_Report.xlsx, grid_results.csv, grid_results.geojson (QGIS)
└── web/index.html              <- dashboard (runs from file://, no server)
```

## Mapping workbook (`docs/UseCase_Layer_Attribute_Mapping.xlsx`)

| Sheet | Content |
|---|---|
| Summary | One row per use case: status, number of PMGS layers needed, split by role |
| Layer x Use Case | 294 individual PMGS layers (grouped by department) × UC1..UC8, marked P / S / C / X |
| UC1 … UC8 | One sheet per use case: role, department, PMGS layer, attributes needed, what it gives per grid cell; then results and data gaps |
| Attribute details | Data type and meaning of every attribute (for data requests) |

Roles: **P** Primary (needed to compute the result), **S** Support (refines it), **C** Constraint (no-build / protected), **X** Context (reporting boundaries).

## Dashboard

* Top tabs: River & Watershed, TOD & Metro, Utility Networks, Layer Mapping.
* Headline numbers across the top; live charts on the right (class split, STP load, drain pollution, station ranking, works needed). Click a bar to zoom the map.
* **Map shows** list on the left picks the indicator. **Weights** sliders re-score every cell live.
* **Click a cell** for its score gauge, components and recommended actions.
* **Layers** button (on the map) toggles department reference layers. **Tables** button opens the sortable detail tables.
* **Layer Mapping** shows the use case × PMGS layer matrix. Click a use case card or a layer row for its attributes.
* Basemap tiles need internet. Without it, choose *No basemap (offline)*. Everything else works offline.
* `docs/explainer/index.html` is a client presentation of the three use cases (arrow keys to move, `f` for full screen).

## Replacing simulated data with real PMGS layers

1. Export each department layer to GeoJSON (EPSG:4326) using the **same attribute names** given in sheet 2/3 of the mapping workbook.
2. Put the files in `data/simulated/` with the same file names (e.g. `stp.geojson`, `water_logging_locations.geojson`, `metro_stations.geojson`, `land_parcels.geojson`, ...).
3. Network layers (pipes, sewers, storm drains, buildings) are used **aggregated to grid** in `grid_base.csv`. Produce that file with an overlay of your line/polygon layers on the grid (QGIS "Sum line lengths" / "Join attributes by location (summary)"). The column names are documented in `generate_data.py`.
4. Run `python src/run_all.py --only uc1 uc5 uc6 web`. This skips the data simulation step.

## Data sources and disclaimer

* **Open data:** NCT Delhi boundary, MCD ward boundaries and railway stations from DataMeet (community open data). Basemap © OpenStreetMap contributors / CARTO.
* **Approximate public alignments:** the Yamuna, the major drains, metro stations and lines, STP and WTP locations, ridge areas and ASI monuments were compiled from publicly known maps. They are **indicative only**.
* **All attribute values are simulated** (seed 42, reproducible) for demonstration. The results show how the method works. They are **not** actual conditions in Delhi.
