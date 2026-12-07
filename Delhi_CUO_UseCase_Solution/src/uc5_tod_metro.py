"""
UC5 - TOD and Metro Influence Zones
Decision question: Which grids within metro influence zones offer development or
redevelopment potential, and what land-use, infrastructure and multimodal
connectivity interventions are needed to realise this potential?

Per grid:
  MIZ  Metro influence zone (Intense <=500 m / Standard <=800 m / Extended <=2 km / Outside)
  DPI  Development Potential Index (0-100)
  IRI  Infrastructure Readiness Index (0-100, high = ready)
  MCG  Multimodal Connectivity Gap (0-100, high = poor)
  TOD opportunity class + intervention package
Per station: station-area ranking.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
import common as C  # noqa: E402
import uc_common as U  # noqa: E402

P = U.CFG["uc5"]


def run():
    print("[UC5] TOD & Metro Influence Zones ...")
    g = U.load_grid()
    n = len(g)
    cx, cy = g["cx"].values, g["cy"].values
    area_ha = g["area_sqkm"].values * 100

    # ---------------------------------------------------- transit nodes
    ms = U.layer("metro_stations.geojson")
    rr = U.layer("rrts_stations.geojson")
    rail = U.open_layer("railway_stations_delhi.geojson")
    nodes = [{"name": f["properties"]["station_name"], "type": "Metro", "line": f["properties"]["line"],
              "status": f["properties"]["status"], "ridership": f["properties"]["daily_ridership"],
              "interchange": f["properties"]["interchange"], "xy": C.to_xy(*f["geometry"]["coordinates"])} for f in ms]
    nodes += [{"name": f["properties"]["station_name"], "type": "RRTS", "line": f["properties"]["corridor"], "status": f["properties"]["status"],
               "ridership": 40000 if f["properties"]["status"] == "Operational" else 0, "interchange": True,
               "xy": C.to_xy(*f["geometry"]["coordinates"])} for f in rr]
    nx = np.array([v["xy"][0] for v in nodes])
    ny = np.array([v["xy"][1] for v in nodes])
    d, ni = C.nearest_dist(cx, cy, nx, ny)
    d_rail, _ = C.nearest_dist(cx, cy, *U.pts_xy(rail))
    g["nearest_station"] = [nodes[i]["name"] for i in ni]
    g["station_type"] = [nodes[i]["type"] for i in ni]
    g["station_line"] = [nodes[i]["line"] for i in ni]
    g["station_status"] = [nodes[i]["status"] for i in ni]
    g["dist_station_m"] = np.round(d, 0)
    g["dist_railway_station_m"] = np.round(d_rail, 0)
    g["MIZ"] = np.where(d <= P["zone_intense_m"], "Intense (<=500 m)",
               np.where(d <= P["zone_standard_m"], "Standard (500-800 m)",
               np.where(d <= P["zone_extended_m"], "Extended (0.8-2 km)", "Outside")))
    in_zone = d <= P["zone_standard_m"]

    # ---------------------------------------------------- land availability
    parcels = U.layer("land_parcels.geojson")
    public = ("Delhi Govt. Land", "DDA Nazul Land (Land_Record)", "Government Waste Land")
    vac = U.poly_area_in_grid(g, parcels, where=lambda p: p["layer"] in ("Vacant Land", "Openland") and p["status"] != "Encroached")
    pub = U.poly_area_in_grid(g, parcels, where=lambda p: p["layer"] in public and p["status"] != "Encroached")
    g["vacant_land_ha"] = np.round(vac / 1e4, 2)
    g["public_land_ha"] = np.round(pub / 1e4, 2)
    land_ha = (vac + pub) / 1e4 + area_ha * g["bldg_dilapidated_pct"].values / 100 * 0.3    # + redevelopable dilapidated stock
    g["developable_land_ha"] = np.round(land_ha, 2)

    far = g["existing_far"].values
    headroom = np.clip(P["tod_far"] - far, 0, None)
    g["far_headroom"] = np.round(headroom, 2)
    g["additional_bua_lakh_sqm"] = np.round(land_ha * 1e4 * P["tod_far"] / 1e5 + area_ha * 1e4 * 0.15 * headroom * 0.25 / 1e5, 2)

    # constraints
    asi = U.layer("asi_monuments.geojson")
    ax, ay = U.pts_xy(asi)
    d_asi, _ = C.nearest_dist(cx, cy, ax, ay)
    g["dist_asi_m"] = np.round(d_asi, 0)
    ridge = g["ridge_forest_frac"].values
    fp = g["floodplain_frac"].values
    mult = np.ones(n)
    mult = np.where(d_asi <= 300, 0.0, np.where(d_asi <= 600, 0.5, mult))       # prohibited (100 m) & regulated (300 m) + cell half-size
    mult *= (1 - np.clip(ridge * 1.5, 0, 1)) * (1 - np.clip(fp * 1.5, 0, 1))
    g["constraint"] = np.where(d_asi <= 600, "ASI heritage zone", np.where(ridge > 0.3, "Ridge / forest", np.where(fp > 0.3, "Floodplain (O-Zone)", "")))
    g["constraint_multiplier"] = np.round(mult, 2)

    importance = np.array([np.log1p(nodes[i]["ridership"]) + (1.0 if nodes[i]["interchange"] else 0) + (0.5 if nodes[i]["type"] == "RRTS" else 0) for i in ni])
    comp_dpi = {"land_availability": C.minmax(np.log1p(land_ha)), "far_headroom": np.clip(headroom / P["tod_far"], 0, 1),
                "building_age_condition": C.minmax(0.6 * g["bldg_pre1985_pct"].values + 0.4 * g["bldg_dilapidated_pct"].values),
                "slum_redevelopment": np.clip(g["slum_uc_frac"].values * 2, 0, 1), "station_importance": C.minmax(importance)}
    g["DPI"] = np.round(U.score(comp_dpi, P["weights_dpi"]) * mult, 1)

    # ---------------------------------------------------- infrastructure readiness
    ugr = U.layer("underground_reservoir.geojson")
    ux, uy = U.pts_xy(ugr)
    _, nu = C.nearest_dist(cx, cy, ux, uy)
    lpcd_cmd = np.array([u["properties"]["supply_mld"] * 1e6 / max(u["properties"]["command_pop"], 1) for u in ugr])
    lpcd = lpcd_cmd[nu] * (0.6 + 0.4 * g["water_network_coverage_pct"].values / 100)
    g["water_supply_lpcd"] = np.round(lpcd, 0)
    sewered = g["population_2026"].values * 135 * 0.8 / 1e6 * g["sewer_coverage_pct"].values / 100
    stps, near, inflow, oper, over = U.stp_balance(g, sewered)
    stp_head = np.clip(1 - inflow / np.maximum(oper, 1e-6), -1, 1)[near]
    g["stp_headroom_pct"] = np.round(100 * stp_head, 0)
    wl = U.count_in_grid(g, U.layer("water_logging_locations.geojson"))
    comp_iri = {"water_lpcd": np.clip(lpcd / 150, 0, 1), "sewer_coverage": g["sewer_coverage_pct"].values / 100,
                "stp_headroom": np.clip((stp_head + 1) / 2, 0, 1), "power_headroom": np.clip((110 - g["dt_peak_load_pct"].values) / 60, 0, 1),
                "drainage": 1 - C.minmax(np.log1p(wl * 2 + g["storm_drain_silt_pct"].values / 30))}
    g["IRI"] = U.score(comp_iri, P["weights_iri"])

    # ---------------------------------------------------- multimodal connectivity gap
    R5 = 500
    bus = U.count_within(g, U.layer("bus_stops.geojson"), R5)
    ipt = U.count_within(g, U.layer("taxi_auto_stand.geojson"), 800)
    park = U.count_within(g, U.layer("parking_areas.geojson"), 800)
    ev = U.count_within(g, U.layer("ev_charging.geojson"), 800)
    bike = U.count_within(g, U.layer("smart_bike_docks.geojson"), 800)
    g["bus_stops_500m"] = bus.astype(int)
    g["ipt_stands_800m"] = ipt.astype(int)
    g["parking_800m"] = park.astype(int)
    g["ev_chargers_800m"] = ev.astype(int)
    g["bike_docks_800m"] = bike.astype(int)
    fp_density = g["footpath_km"].values / np.maximum(g["area_sqkm"].values, 0.01)
    g["footpath_km_per_sqkm"] = np.round(fp_density, 1)
    comp_mcg = {"bus_access": 1 - np.clip(bus / 6, 0, 1), "ipt_access": 1 - np.clip(ipt / 2, 0, 1),
                "footpath": 1 - np.clip(fp_density / 10, 0, 1), "crossings": 1 - np.clip(g["zebra_crossings"].values / 6, 0, 1),
                "parking_ev_bike": 1 - np.clip((np.minimum(park, 3) + np.minimum(ev, 3) + np.minimum(bike, 2)) / 8, 0, 1)}
    g["MCG"] = U.score(comp_mcg, P["weights_mcg"])

    # ---------------------------------------------------- classification + interventions
    cls, pkg = [], []
    for i in range(n):
        if g["MIZ"].iat[i] == "Outside":
            cls.append("Outside influence zone")
            pkg.append("")
            continue
        dpi, iri, mcg = g["DPI"].iat[i], g["IRI"].iat[i], g["MCG"].iat[i]
        if mult[i] < 0.3:
            c = "Constrained (" + (g["constraint"].iat[i] or "regulatory") + ")"
        elif dpi >= 55 and iri >= 60:
            c = "A - Ready for TOD redevelopment"
        elif dpi >= 55:
            c = "B - High potential, infrastructure first"
        elif dpi >= 40:
            c = "C - Infill / densification"
        else:
            c = "D - Saturated: improve access & public realm"
        cls.append(c)
        acts = []
        if c.startswith(("A", "B", "C")):
            if g["vacant_land_ha"].iat[i] + g["public_land_ha"].iat[i] > 0.5:
                acts.append("LU: Mixed-use TOD scheme on vacant/public land (FAR %.1f)" % P["tod_far"])
            if g["slum_uc_frac"].iat[i] > 0.1:
                acts.append("LU: In-situ slum / UC redevelopment with EWS housing")
            if g["bldg_pre1985_pct"].iat[i] > 50:
                acts.append("LU: Land pooling / amalgamation of old plots")
            if headroom[i] > 2:
                acts.append("LU: Permit TOD FAR uplift with inclusionary housing")
        if lpcd[i] < 135:
            acts.append("INF: Augment UGR / water supply (lpcd %d)" % lpcd[i])
        if g["sewer_coverage_pct"].iat[i] < 70:
            acts.append("INF: Sewer network upgrade")
        if stp_head[i] < 0:
            acts.append("INF: STP capacity augmentation (" + stps[near[i]]["properties"]["stp_name"] + ")")
        if g["dt_peak_load_pct"].iat[i] > 90:
            acts.append("INF: Distribution transformer augmentation")
        if wl[i] > 0:
            acts.append("INF: Storm-drain upgrade (water-logging)")
        if bus[i] < 3:
            acts.append("MM: Feeder bus route + stops")
        if ipt[i] < 1:
            acts.append("MM: IPT / e-rickshaw bay at station")
        if fp_density[i] < 5:
            acts.append("MM: Continuous footpaths / cycle track")
        if g["zebra_crossings"].iat[i] < 3:
            acts.append("MM: Safe crossings (table-top / zebra)")
        if park[i] < 1 and d[i] <= 500:
            acts.append("MM: Park-and-ride / parking management")
        if ev[i] < 1:
            acts.append("MM: EV charging hub")
        pkg.append(" | ".join(acts))
    g["TOD_class"] = cls
    g["intervention_package"] = pkg

    # ---------------------------------------------------- station-area ranking
    srow = []
    for k, v in enumerate(nodes):
        m = (ni == k) & in_zone
        if not m.any():
            continue
        sel = g[m]
        srow.append({"station": v["name"], "type": v["type"], "line": v["line"], "status": v["status"], "interchange": v["interchange"],
                     "daily_ridership": v["ridership"], "grids_in_800m": int(m.sum()), "population_800m": int(sel["population_2026"].sum()),
                     "vacant_land_ha": round(sel["vacant_land_ha"].sum(), 2), "public_land_ha": round(sel["public_land_ha"].sum(), 2),
                     "additional_bua_lakh_sqm": round(sel["additional_bua_lakh_sqm"].sum(), 2),
                     "avg_DPI": round(sel["DPI"].mean(), 1), "avg_IRI": round(sel["IRI"].mean(), 1), "avg_MCG": round(sel["MCG"].mean(), 1),
                     "dominant_class": sel["TOD_class"].mode().iat[0],
                     "constraint": ", ".join(sorted(set(x for x in sel["constraint"] if x))) or "-"})
    st = pd.DataFrame(srow)
    st["TOD_station_score"] = np.round(0.5 * st["avg_DPI"] + 0.2 * st["avg_IRI"] + 0.3 * C.minmax(np.log1p(st["additional_bua_lakh_sqm"])) * 100, 1)
    st = st.sort_values("TOD_station_score", ascending=False).reset_index(drop=True)
    st.insert(0, "rank", np.arange(1, len(st) + 1))

    def need(r):
        out = []
        if r["avg_IRI"] < 55:
            out.append("Infrastructure augmentation")
        if r["avg_MCG"] > 55:
            out.append("Multimodal integration")
        if r["vacant_land_ha"] + r["public_land_ha"] > 5:
            out.append("Public-land led TOD scheme")
        return "; ".join(out) or "Incremental densification"
    st["priority_need"] = st.apply(need, axis=1)

    z = g[in_zone]
    summary = pd.DataFrame([
        ["Stations analysed (Metro + RRTS)", len(nodes)], ["Grids within 800 m of a station", int(in_zone.sum())],
        ["Population within 800 m", int(z["population_2026"].sum())],
        ["Vacant + public land in 800 m zones (ha)", round(z["vacant_land_ha"].sum() + z["public_land_ha"].sum(), 1)],
        ["Additional built-up potential (lakh sqm)", round(z["additional_bua_lakh_sqm"].sum(), 1)],
        ["Class A grids in 800 m (ready)", int((z["TOD_class"].str.startswith("A")).sum())],
        ["Class B grids in 800 m (infra first)", int((z["TOD_class"].str.startswith("B")).sum())],
        ["Constrained grids in 800 m", int((z["TOD_class"].str.startswith("Constrained")).sum())],
    ], columns=["KPI", "Value"])
    cls_t = z.groupby("TOD_class").agg(grids=("grid_id", "count"), population=("population_2026", "sum"),
                                       developable_land_ha=("developable_land_ha", "sum"), avg_DPI=("DPI", "mean"),
                                       avg_IRI=("IRI", "mean"), avg_MCG=("MCG", "mean")).round(1).reset_index()

    fields = ["grid_id", "ward_name", "lon", "lat", "population_2026", "MIZ", "nearest_station", "station_type", "station_line", "station_status",
              "dist_station_m", "TOD_class", "DPI", "IRI", "MCG", "intervention_package", "developable_land_ha", "vacant_land_ha", "public_land_ha",
              "existing_far", "far_headroom", "additional_bua_lakh_sqm", "bldg_pre1985_pct", "bldg_dilapidated_pct", "slum_uc_frac",
              "constraint", "constraint_multiplier", "dist_asi_m", "water_supply_lpcd", "sewer_coverage_pct", "stp_headroom_pct", "dt_peak_load_pct",
              "bus_stops_500m", "ipt_stands_800m", "parking_800m", "ev_chargers_800m", "bike_docks_800m", "footpath_km_per_sqkm", "zebra_crossings",
              "dist_railway_station_m"]
    indicators = [
        {"key": "TOD_class", "label": "TOD Opportunity Class", "type": "category"},
        {"key": "MIZ", "label": "Metro Influence Zone", "type": "category"},
        {"key": "DPI", "label": "Development Potential Index", "type": "score", "palette": "green"},
        {"key": "IRI", "label": "Infrastructure Readiness Index", "type": "score", "palette": "green"},
        {"key": "MCG", "label": "Multimodal Connectivity Gap", "type": "score"},
        {"key": "additional_bua_lakh_sqm", "label": "Additional built-up potential (lakh sqm)", "type": "num", "palette": "green"},
        {"key": "developable_land_ha", "label": "Developable land (ha)", "type": "num", "palette": "green"},
        {"key": "existing_far", "label": "Existing FAR (approx)", "type": "num"},
        {"key": "water_supply_lpcd", "label": "Water supply (lpcd)", "type": "num", "palette": "green"},
        {"key": "dist_station_m", "label": "Distance to station (m)", "type": "num", "palette": "green_rev"},
    ]
    method = [
        ["Decision question", "Which grids within metro influence zones offer development or redevelopment potential, and what land-use, infrastructure and multimodal connectivity interventions are needed to realise this potential?"],
        ["Transit nodes", "Metro stations (all lines incl. Phase IV U/C) + RRTS stations; railway stations (DataMeet open data) as context."],
        ["Influence zones", f"Grid centre distance to nearest station: Intense <= {P['zone_intense_m']} m, Standard <= {P['zone_standard_m']} m, Extended <= {P['zone_extended_m']} m (configurable to the notified MPD-2041 TOD policy)."],
        ["DPI", f"Development Potential = {P['weights_dpi']} of: vacant/open + public (GNCTD/DDA Nazul/waste) land + 30 % of dilapidated stock; FAR headroom vs TOD FAR {P['tod_far']}; pre-1985 & dilapidated buildings; slum/UC share; station ridership/interchange. Multiplied by constraint factor: ASI prohibited/regulated (0 / 0.5), ridge & floodplain."],
        ["IRI", f"Infrastructure Readiness = {P['weights_iri']}: water lpcd (UGR command), sewer coverage, STP headroom (capacity-weighted command), distribution transformer loading, drainage (water-logging & silt)."],
        ["MCG", f"Multimodal Connectivity Gap = {P['weights_mcg']}: bus stops within 500 m, IPT stands, footpath density, zebra crossings, parking/EV/bike-share within 800 m."],
        ["TOD class", "A: DPI>=55 & IRI>=60 ready | B: DPI>=55, IRI<60 infra first | C: DPI 40-55 infill | D: saturated | Constrained: heritage/ecology/floodplain."],
        ["Interventions", "Rule engine composes Land-use (LU), Infrastructure (INF) and Multimodal (MM) actions per grid; station-area ranking aggregates grids within 800 m."],
        ["Data", "Metro station positions approximate (public route maps); ALL attributes SIMULATED for demonstration."],
    ]
    U.export("UC5", "TOD & Metro Influence Zones", g, fields, indicators,
             {"Summary": summary, "Station_Ranking": st, "Class_Summary": cls_t}, method,
             ["metro_routes", "metro_stations", "rrts_stations", "railway_stations", "land_parcels", "asi_monuments", "forest_ridge",
              "bus_stops", "taxi_auto_stand", "parking_areas", "ev_charging", "smart_bike_docks"])
    print(summary.to_string(index=False))
    return g


if __name__ == "__main__":
    run()
