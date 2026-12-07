# Delhi CUO: National Spatial Grid Use-Case Solution

This package uses the Delhi PMGS layer list to deliver three things:

1. **Use case × layer × attribute mapping (Excel)** for all **8 CUO use cases**: `docs/UseCase_Layer_Attribute_Mapping.xlsx`
2. **Simulated Delhi data**: open-source geometry plus simulated department attributes on a **500 m National Spatial Grid** (6,064 cells covering NCT Delhi)
3. **Three working use-case engines** (the most complex ones) with a map dashboard:
   * **UC1: River & Watershed Management** (pollution, wastewater treatment gap, flood risk, groundwater recharge, prioritised projects)
   * **UC5: TOD & Metro Influence Zones** (development potential, infrastructure readiness, multimodal gap, station ranking)
   * **UC6: Utility Networks** (water supply, sewerage and storm-water gaps, with action quantities and indicative cost)

---

## Quick start (Windows), hindi mein

1. ZIP ko PC par kisi folder mein **Extract** karein (e.g. `D:\Delhi_CUO_UseCase_Solution`).
2. **`RUN_SOLUTION.bat`** par double-click karein.
   * Pehli baar: `.venv` banega aur `numpy, pandas, shapely, openpyxl` install honge (internet chahiye, ~2-3 min).
   * Phir pipeline chalegi (~1 min) aur browser mein **dashboard** khul jayega.
3. Results dobara dekhne ke liye sirf **`OPEN_DASHBOARD.bat`** chalayein (Python ki zarurat nahi).

> Python nahi hai? https://www.python.org/downloads/ se Python 3.9+ install karein aur **"Add python.exe to PATH"** tick karein.
> ZIP mein results pehle se compute kiye hue hain, isliye Python ke bina bhi `OPEN_DASHBOARD.bat` kaam karega.

Linux / macOS: `./run_linux_mac.sh`

---

## Folder structure

```
Delhi_CUO_UseCase_Solution/
├── RUN_SOLUTION.bat            <- one-click: setup + run + open dashboard
├── OPEN_DASHBOARD.bat          <- open last results only
├── run_linux_mac.sh
├── config.json                 <- weights, thresholds, unit costs, simulation sizes (edit & re-run)
├── requirements.txt
├── docs/
│   ├── UseCase_Layer_Attribute_Mapping.xlsx   <- DELIVERABLE 1 (6 sheets)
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
| 1_Overview | 8 use cases, decision question, key outputs, which ones are implemented |
| 2_UC_Layer_Attributes | For every use case: Theme, Department, Tab, Layer, Geometry, **Role** (Primary / Support / Constraint / Context), **attributes required (name : type : description)**, grid-level indicator derived, matching PMGS layers |
| 3_Attribute_Dictionary | One row per attribute |
| 4_PMGS_Layer_x_UC_Matrix | All 843 PMGS rows × UC1..UC8, with the role colour-coded |
| 5_Outputs_Indicators | Output indicators and the computation logic for each use case |
| 6_Data_Gaps | Data needed but not in the PMGS list, with suggested open sources |

## Dashboard

* Choose a use case from the top tabs, then pick the **indicator** to show on the map (class, composite, components, raw metrics).
* **Composite weights** sliders re-score every grid live (WPS for UC1, USGI for UC6).
* **Click a grid** to see its index components, recommended interventions and all attributes.
* Bottom tables (Projects, STP Gap, Drain Pollution, Station Ranking, UGR Command, Ward Summary, ...) are sortable. Click a row to zoom to it.
* Reference layers (drains, STPs, flood levels, metro, land parcels, ...) can be toggled on and off.
* The **Layer Mapping (8 UCs)** tab has a searchable view of the mapping workbook.
* Basemap tiles need internet. Without it, choose *No basemap (offline)*. Everything else works offline.

## Replacing simulated data with real PMGS layers

1. Export each department layer to GeoJSON (EPSG:4326) using the **same attribute names** given in sheet 2/3 of the mapping workbook.
2. Put the files in `data/simulated/` with the same file names (e.g. `stp.geojson`, `water_logging_locations.geojson`, `metro_stations.geojson`, `land_parcels.geojson`, ...).
3. Network layers (pipes, sewers, storm drains, buildings) are used **aggregated to grid** in `grid_base.csv`. Produce that file with an overlay of your line/polygon layers on the grid (QGIS "Sum line lengths" / "Join attributes by location (summary)"). The column names are documented in `generate_data.py`.
4. Run `python src/run_all.py --only uc1 uc5 uc6 web`. This skips the data simulation step.

## Data sources and disclaimer

* **Open data:** NCT Delhi boundary, MCD ward boundaries and railway stations from DataMeet (community open data). Basemap © OpenStreetMap contributors / CARTO.
* **Approximate public alignments:** the Yamuna, the major drains, metro stations and lines, STP and WTP locations, ridge areas and ASI monuments were compiled from publicly known maps. They are **indicative only**.
* **All attribute values are simulated** (seed 42, reproducible) for demonstration. The results show how the method works. They are **not** actual conditions in Delhi.
