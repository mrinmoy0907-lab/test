"""
One-click pipeline (called by run.bat):
  1. Use-case x layer x attribute mapping Excel
  2. National Spatial Grid + simulated Delhi layers
  3. UC1 River & Watershed, UC5 TOD & Metro, UC6 Utility Networks
  4. Web dashboard data  ->  web/index.html (opens from file://, no server)
"""
import argparse
import json
import os
import sys
import time
import webbrowser

sys.path.insert(0, os.path.dirname(__file__))
import common as C  # noqa: E402


def build_web_layers():
    names = {
        "natural_drains": "1976 DMP Natural Drains", "river_center_line": "River Yamuna", "stp": "STP (DJB)", "cetp": "CETP",
        "dsiidc_industrial_areas": "DSIIDC Industrial Areas", "flood_boundary_levels": "Flood Boundary Levels 205-212 m",
        "flood_inundation_sar": "Flood Inundation (SAR 2022/2023)", "water_logging_locations": "Water Logging Locations",
        "floodplain_ozone": "Floodplain / O-Zone", "water_harvesting_structures": "Water Harvesting Structures", "tube_wells": "Tube Wells",
        "solid_waste_sites": "Solid Waste Sites / GVP", "metro_routes": "Metro Routes", "metro_stations": "Metro Stations",
        "rrts_stations": "RRTS Stations", "land_parcels": "Vacant / Govt / DDA land parcels", "asi_monuments": "ASI Monuments",
        "forest_ridge": "Ridge / Forest", "bus_stops": "Bus Stops", "taxi_auto_stand": "Taxi / Auto Stands", "parking_areas": "Parking Areas",
        "ev_charging": "EV Charging", "smart_bike_docks": "Smart Bike / E-scooter", "underground_reservoir": "UGR (DJB)",
        "water_treatment_plant": "Water Treatment Plants", "sewage_pumping_station": "Sewage Pumping Stations",
    }
    layers = {}
    for k, label in names.items():
        p = os.path.join(C.DATA_SIM, k + ".geojson")
        if os.path.exists(p):
            layers[k] = {"label": label, "data": C.load_geojson(p)}
    layers["railway_stations"] = {"label": "Railway Stations (DataMeet open data)",
                                  "data": C.load_geojson(os.path.join(C.DATA_OPEN, "railway_stations_delhi.geojson"))}
    C.write_js("layers.js", "REF_LAYERS", layers)
    base = {"boundary": C.load_geojson(os.path.join(C.DATA_OPEN, "delhi_boundary.geojson")),
            "wards": C.load_geojson(os.path.join(C.DATA_OPEN, "delhi_wards.geojson"))}
    C.write_js("base.js", "BASE_LAYERS", base)

    from mapping_spec import USE_CASES
    m = {uc: {"name": d["name"], "question": d["question"], "implemented": d["implemented"],
              "outputs": d["outputs"], "gaps": d["gaps"],
              "layers": [{"theme": e[0], "department": e[1], "tab": e[2], "layer": e[3], "geometry": e[4], "role": e[5],
                          "attributes": [a.split("|")[0] + " (" + a.split("|")[1] + ")" for a in e[6]], "indicator": e[7]} for e in d["layers"]]}
         for uc, d in USE_CASES.items()}
    C.write_js("mapping.js", "UC_MAPPING", m)
    from mapping_spec import pmgs_index
    C.write_js("pmgs.js", "PMGS_INDEX", [{"dep": d, "layer": l, "geom": e["geometry"], "by": e["uc"]}
                                         for (d, l), e in pmgs_index().items()])
    print("   -> web/data/layers.js, base.js, mapping.js, pmgs.js")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--only", nargs="*", help="subset of: mapping data uc1 uc5 uc6 web")
    a = ap.parse_args()
    steps = a.only or ["mapping", "data", "uc1", "uc5", "uc6", "web"]
    t0 = time.time()
    print("=" * 70)
    print(" Delhi CUO - National Spatial Grid Use-Case Engine")
    print("=" * 70)
    if "mapping" in steps:
        import build_mapping_excel
        print("[STEP 1] Use-case x layer x attribute mapping")
        build_mapping_excel.main()
    if "data" in steps:
        import generate_data
        generate_data.main()
    if "uc1" in steps:
        import uc1_river_watershed
        uc1_river_watershed.run()
    if "uc5" in steps:
        import uc5_tod_metro
        uc5_tod_metro.run()
    if "uc6" in steps:
        import uc6_utility_networks
        uc6_utility_networks.run()
    if "web" in steps:
        print("[STEP 4] Dashboard data")
        build_web_layers()
    print(f"\nDONE in {time.time() - t0:.0f} s")
    print("  Excel mapping : docs/UseCase_Layer_Attribute_Mapping.xlsx")
    print("  Reports       : output/UC1, output/UC5, output/UC6 (Excel / CSV / GeoJSON for QGIS)")
    print("  Dashboard     : web/index.html")
    if not a.no_browser:
        from pathlib import Path
        webbrowser.open(Path(C.ROOT, "web", "index.html").resolve().as_uri())


if __name__ == "__main__":
    main()
