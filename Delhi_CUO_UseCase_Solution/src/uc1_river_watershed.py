"""
UC1 - River and Watershed Management
Decision question: How can National Spatial Grids help identify river pollution,
gaps in wastewater treatment, flood risks and groundwater recharge opportunities,
and translate these findings into prioritised projects?

Indices per 500 m grid (0-100):
  PLI  Pollution Load Index
  TGI  Treatment Gap Index (+ untreated sewage MLD)
  FRI  Flood Risk Index
  GRP  Groundwater Recharge Potential
  WPS  Watershed Priority Score  -> Priority class -> Project type -> Project clusters
"""
import math
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
import common as C  # noqa: E402
import uc_common as U  # noqa: E402

P = U.CFG["uc1"]
FLOOD_SCORE = {205: 1.0, 206: 0.93, 207: 0.86, 208: 0.79, 209: 0.65, 210: 0.5, 211: 0.4, 212: 0.3}


def run():
    print("[UC1] River & Watershed Management ...")
    g = U.load_grid()
    n = len(g)
    cx, cy = g["cx"].values, g["cy"].values
    area_m2 = g["area_sqkm"].values * 1e6
    built = g["builtup_2025_pct"].values / 100

    # ---------------------------------------------------- wastewater balance
    sew_gen = g["population_2026"].values * P["sewage_lpcd"] * P["return_factor"] / 1e6        # MLD
    cov = g["sewer_coverage_pct"].values / 100
    sewered = sew_gen * cov
    unsewered = sew_gen - sewered

    stps, near, inflow, oper, over = U.stp_balance(g, sewered)
    eff_bod = np.array([s["properties"]["effluent_bod_mgl"] for s in stps])
    g["serving_stp"] = [stps[i]["properties"]["stp_name"] for i in near]
    g["sewage_generated_mld"] = np.round(sew_gen, 3)
    g["unsewered_sewage_mld"] = np.round(unsewered, 3)
    bypass = sewered * over[near]
    untreated = unsewered + bypass
    g["untreated_sewage_mld"] = np.round(untreated, 3)
    treated = sewered - bypass
    bod_load = untreated * P["raw_sewage_bod_mgl"] + treated * eff_bod[near]     # kg/day
    g["bod_load_kg_day"] = np.round(bod_load, 1)
    g["unsewered_pop"] = np.round(g["population_2026"].values * (1 - cov)).astype(int)

    # ---------------------------------------------------- industrial effluent
    ind = U.layer("dsiidc_industrial_areas.geojson")
    cetp = {c["properties"]["industrial_area"]: c["properties"] for c in U.layer("cetp.geojson")}
    ind_load = np.zeros(n)
    for f in ind:
        p = f["properties"]
        fr = U.poly_frac(g, [f])
        ce = cetp.get(p["ia_name"], {})
        untreated_kld = p["effluent_kld"] * (1 - p["connected_to_cetp_pct"] / 100) + \
            max(0.0, ce.get("inflow_mld", 0) - ce.get("capacity_mld", 0)) * 1000
        tot = fr.sum()
        if tot > 0:
            ind_load += fr / tot * untreated_kld
    g["industrial_untreated_kld"] = np.round(ind_load, 1)

    # ---------------------------------------------------- dumping near drains
    drains = U.layer("natural_drains.geojson")
    dpts = np.vstack([C.densify_line(np.column_stack(C.to_xy(*np.array(d["geometry"]["coordinates"]).T)), 50) for d in drains])
    sw = [f for f in U.layer("solid_waste_sites.geojson") if f["properties"]["site_type"] == "Garbage Vulnerable Point"]
    px, py = U.pts_xy(sw)
    dd, _ = C.nearest_dist(px, py, dpts[:, 0], dpts[:, 1])
    near_drain = [f for f, d in zip(sw, dd) if d <= 300]
    dump = U.count_in_grid(g, near_drain, weight=lambda p: p["volume_tpd"] * p["recurrence_count"])
    g["gvp_near_drain_index"] = np.round(dump, 1)

    pathway = 0.6 * np.exp(-g["dist_major_drain_m"].values / 1000) + 0.4 * np.exp(-g["dist_river_m"].values / 2000) \
        + 0.2 * g["sewage_in_storm_drain"].values
    comp_pli = {"untreated_bod": C.minmax(np.log1p(bod_load)), "industrial": C.minmax(np.log1p(ind_load)),
                "dumping_near_drain": C.minmax(np.log1p(dump)), "pathway": np.clip(pathway, 0, 1)}
    g["PLI"] = U.score(comp_pli, P["weights_pli"])

    # ---------------------------------------------------- treatment gap
    g["TGI"] = np.round(100 * (0.6 * C.minmax(np.log1p(untreated)) + 0.4 * (1 - cov) * (g["population_2026"].values > 50)), 1)

    # ---------------------------------------------------- flood risk
    fl = g["min_flood_level_m"].values
    expo = np.array([FLOOD_SCORE.get(int(v), 0) if not np.isnan(v) else 0 for v in fl])
    sar = np.maximum(g["sar_inundated_2023_frac"].values, 0.8 * g["sar_inundated_2022_frac"].values)
    wl = U.layer("water_logging_locations.geojson")
    wl_idx = U.count_in_grid(g, wl, weight=lambda p: p["depth_cm"] / 90 * p["frequency_per_yr"])
    g["waterlogging_spots"] = U.count_in_grid(g, wl).astype(int)
    runoff = (0.3 + 0.6 * built) * P["design_rainfall_mm_hr"] / 3.6e6 * area_m2       # cumecs
    eff_cap = g["storm_drain_capacity_cumecs"].values * (1 - g["storm_drain_silt_pct"].values / 100)
    ratio = runoff / np.maximum(eff_cap, 0.05)
    g["runoff_to_drain_capacity"] = np.round(ratio, 2)
    comp_fri = {"flood_level_exposure": expo, "sar_observed": np.clip(sar, 0, 1), "waterlogging": C.minmax(np.log1p(wl_idx)),
                "drain_deficit": C.minmax(np.log1p(ratio)), "imperviousness": built}
    g["FRI"] = U.score(comp_fri, P["weights_fri"])

    # ---------------------------------------------------- recharge potential
    parcels = U.layer("land_parcels.geojson")
    open_land = U.poly_area_in_grid(g, parcels, where=lambda p: p["layer"] in ("Vacant Land", "Openland", "Government Waste Land", "Delhi Govt. Land"))
    g["open_vacant_land_ha"] = np.round(open_land / 1e4, 2)
    tw = U.layer("tube_wells.geojson")
    extraction = U.count_in_grid(g, tw, weight=lambda p: p["yield_lpm"], where=lambda p: p["status"] == "Working")
    g["tubewell_count"] = U.count_in_grid(g, tw, where=lambda p: p["status"] == "Working").astype(int)
    rwh = U.layer("water_harvesting_structures.geojson")
    rwh_cap = U.count_in_grid(g, rwh, weight=lambda p: p["capacity_cum"], where=lambda p: p["functional"])
    g["rwh_functional"] = U.count_in_grid(g, rwh, where=lambda p: p["functional"]).astype(int)
    comp_grp = {"infiltration": C.minmax(g["infiltration_mm_hr"].values),
                "pervious_open_land": 0.6 * (1 - built) + 0.4 * C.minmax(np.log1p(open_land)),
                "gw_depth_stress": C.minmax(g["gw_level_mbgl"].values),
                "extraction": C.minmax(np.log1p(extraction)), "rwh_gap": 1 - C.minmax(np.log1p(rwh_cap))}
    grp = U.score(comp_grp, P["weights_grp"])
    # contamination guard: within 1 km of landfill or industrial area -> recharge not advised
    lf = [f for f in U.layer("solid_waste_sites.geojson") if f["properties"]["site_type"] == "Landfill"]
    lfx, lfy = U.pts_xy(lf)
    d_lf, _ = C.nearest_dist(cx, cy, lfx, lfy)
    ind_frac = U.poly_frac(g, ind)
    contaminated = (d_lf < 1500) | (ind_frac > 0.2)
    g["recharge_contamination_risk"] = contaminated.astype(int)
    g["GRP"] = np.where(contaminated, np.round(grp * 0.4, 1), grp)

    # ---------------------------------------------------- composite priority
    comp = {"PLI": g["PLI"].values / 100, "FRI": g["FRI"].values / 100, "TGI": g["TGI"].values / 100, "GRP": g["GRP"].values / 100}
    g["WPS"] = U.score(comp, P["weights_priority"])
    q = np.percentile(g["WPS"], [95, 85, 60])
    g["priority_class"] = C.classify(g["WPS"].values, cuts=q)

    # ---------------------------------------------------- project recommendations
    uc = P["unit_cost_cr"]
    rec_primary, rec_all, rec_agency, rec_cost = [], [], [], []
    for i, r in g.iterrows():
        cand = []
        req_sewer_km = r["area_sqkm"] * (4 + 18 * r["builtup_2025_pct"] / 100) * (1 - r["sewer_coverage_pct"] / 100)
        if r["TGI"] >= 55 and r["sewer_coverage_pct"] < 65 and r["population_2026"] > 500:
            cand.append((r["TGI"], "Sewer network extension + house connections", "DJB", req_sewer_km * uc["sewer_km"]))
        if over[near[i]] > 0.08 and r["TGI"] >= 45:
            cand.append((r["TGI"] * 0.95, f"STP augmentation ({r['serving_stp']}) / decentralised STP", "DJB", bypass[i] * uc["stp_mld"]))
        if r["PLI"] >= 55 and r["dist_major_drain_m"] < 600:
            cand.append((r["PLI"], "Drain interception & trapping + screens at outfall", "DJB / I&FC", 0.5 * uc["interceptor_km"]))
        if comp_pli["industrial"][i] > 0.6:
            cand.append((r["PLI"] * 0.9, "CETP upgradation / ZLD + online effluent monitoring", "DSIIDC / DPCC", ind_load[i] / 1000 * uc["cetp_mld"]))
        if comp_pli["dumping_near_drain"][i] > 0.6:
            cand.append((r["PLI"] * 0.85, "GVP elimination + drain-side SWM enforcement", "MCD", 0.2))
        if r["FRI"] >= 55 and (comp_fri["waterlogging"][i] > 0.4 or comp_fri["drain_deficit"][i] > 0.6):
            cand.append((r["FRI"], "Storm drain de-silting & capacity augmentation", "PWD / MCD / I&FC",
                         r["storm_drain_length_km"] * uc["desilting_km"] + max(0, r["runoff_to_drain_capacity"] - 1) * 0.5 * uc["drain_augment_km"]))
        if r["FRI"] >= 50 and not math.isnan(r["min_flood_level_m"]) and r["min_flood_level_m"] <= 208:
            cand.append((r["FRI"] * 0.97, "Floodplain regulation, embankment strengthening & early warning", "I&FC / DDA", 1.0))
        if r["GRP"] >= 60:
            cand.append((r["GRP"] * 0.9, "Groundwater recharge (recharge shafts / RWH / waterbody revival)", "DJB / CGWA / DDA",
                         math.ceil(r["area_sqkm"] * 8) * uc["recharge_shaft"]))
        cand.sort(key=lambda t: -t[0])
        if cand:
            rec_primary.append(cand[0][1].split(" (")[0] if cand[0][1].startswith("STP") else cand[0][1])
            rec_all.append(" | ".join(c[1] for c in cand))
            rec_agency.append(cand[0][2])
            rec_cost.append(round(sum(c[3] for c in cand), 2))
        else:
            rec_primary.append("Monitor / no major intervention")
            rec_all.append("")
            rec_agency.append("-")
            rec_cost.append(0.0)
    g["primary_project"] = rec_primary
    g["all_recommendations"] = rec_all
    g["lead_agency"] = rec_agency
    g["est_cost_cr"] = rec_cost

    # ---------------------------------------------------- project clusters
    hot = g["priority_class"].isin(["Critical", "High"]).values & (g["primary_project"] != "Monitor / no major intervention").values
    projects = []
    for ptype in sorted(set(g.loc[hot, "primary_project"])):
        m = hot & (g["primary_project"] == ptype).values
        lab = U.connected_clusters(g, m)
        for L in range(lab.max() + 1):
            sel = g[lab == L]
            if sel.empty:
                continue
            projects.append({"project_type": ptype, "lead_agency": sel["lead_agency"].iloc[0], "grids": len(sel),
                             "area_sqkm": round(sel["area_sqkm"].sum(), 2), "population_benefited": int(sel["population_2026"].sum()),
                             "wards": ", ".join(sorted(set(sel["ward_name"].astype(str)))[:6]),
                             "avg_WPS": round(sel["WPS"].mean(), 1), "max_WPS": round(sel["WPS"].max(), 1),
                             "untreated_sewage_mld": round(sel["untreated_sewage_mld"].sum(), 2),
                             "waterlogging_spots": int(sel["waterlogging_spots"].sum()),
                             "est_cost_cr": round(sel["est_cost_cr"].sum(), 2),
                             "centroid_lon": round(sel["lon"].mean(), 5), "centroid_lat": round(sel["lat"].mean(), 5),
                             "grid_ids": ";".join(sel["grid_id"].head(40))})
    pj = pd.DataFrame(projects)
    pj["rank_score"] = pj["avg_WPS"] * np.log1p(pj["grids"]) * np.log10(pj["population_benefited"] + 10)
    pj = pj.sort_values("rank_score", ascending=False).reset_index(drop=True)
    pj.insert(0, "rank", np.arange(1, len(pj) + 1))
    pj.insert(1, "project_id", [f"UC1-P{i:03d}" for i in pj["rank"]])
    g["project_id"] = ""
    for _, p in pj.iterrows():
        g.loc[g["grid_id"].isin(p["grid_ids"].split(";")), "project_id"] = p["project_id"]
    pj = pj.drop(columns=["rank_score"])

    # ---------------------------------------------------- STP / drain / ward tables
    stp_t = pd.DataFrame([{**{k: s["properties"][k] for k in ("stp_name", "design_capacity_mld", "operational_capacity_mld", "effluent_bod_mgl", "compliance")},
                           "command_grids": int((near == k).sum()), "command_population": int(g.loc[near == k, "population_2026"].sum()),
                           "sewage_received_mld": round(inflow[k], 1), "utilisation_pct": round(100 * inflow[k] / max(oper[k], 1e-6), 1),
                           "bypass_untreated_mld": round(max(0, inflow[k] - oper[k]), 1),
                           "unsewered_sewage_in_command_mld": round(unsewered[near == k].sum(), 1)} for k, s in enumerate(stps)])
    stp_t["recommendation"] = np.where(stp_t["utilisation_pct"] > 100, "Augment capacity / divert to nearby STP",
                              np.where(stp_t["compliance"] == "Non-compliant", "Upgrade to 10/10 effluent norms", "Increase sewer connections to use spare capacity"))
    stp_t = stp_t.sort_values("bypass_untreated_mld", ascending=False)

    drain_rows = []
    for d in drains:
        p = d["properties"]
        pts = np.column_stack(C.to_xy(*np.array(d["geometry"]["coordinates"]).T))
        sp = C.densify_line(pts, 100)
        dmin, _ = C.nearest_dist(cx, cy, sp[:, 0], sp[:, 1])
        m = dmin < 600
        drain_rows.append({"drain_name": p["drain_name"], "drain_class": p["drain_class"], "outfall_to": p["outfall_to"],
                           "discharge_mld": p["discharge_mld"], "bod_mgl": p["bod_mgl"], "tapped_status": p["tapped_status"],
                           "grids_within_600m": int(m.sum()), "untreated_sewage_from_corridor_mld": round(untreated[m].sum(), 1),
                           "gvp_near_drain_index": round(dump[m].sum(), 1), "avg_PLI_corridor": round(g.loc[m, "PLI"].mean(), 1) if m.any() else 0,
                           "bod_load_t_day": round(p["discharge_mld"] * p["bod_mgl"] / 1000, 1)})
    dr_t = pd.DataFrame(drain_rows).sort_values("bod_load_t_day", ascending=False)
    dr_t["recommendation"] = np.where(dr_t["tapped_status"] != "Tapped", "Complete interceptor / trap remaining outfalls", "Monitor & desilt")

    ward_t = g.groupby("ward_name").agg(population=("population_2026", "sum"), grids=("grid_id", "count"),
                                        avg_WPS=("WPS", "mean"), critical_grids=("priority_class", lambda s: int((s == "Critical").sum())),
                                        untreated_sewage_mld=("untreated_sewage_mld", "sum"), waterlogging_spots=("waterlogging_spots", "sum"),
                                        avg_PLI=("PLI", "mean"), avg_FRI=("FRI", "mean"), avg_GRP=("GRP", "mean"),
                                        est_cost_cr=("est_cost_cr", "sum")).round(2).reset_index().sort_values("avg_WPS", ascending=False)

    summary = pd.DataFrame([
        ["Grids analysed (500 m)", n], ["Population (simulated, 2026)", int(g["population_2026"].sum())],
        ["Sewage generated (MLD)", round(sew_gen.sum(), 0)], ["Untreated sewage reaching drains (MLD)", round(untreated.sum(), 0)],
        ["Unsewered population", int(g["unsewered_pop"].sum())], ["STPs overloaded (>100 %)", int((stp_t["utilisation_pct"] > 100).sum())],
        ["Critical grids", int((g["priority_class"] == "Critical").sum())], ["High grids", int((g["priority_class"] == "High").sum())],
        ["Projects identified (clusters)", len(pj)], ["Total indicative cost of Critical+High grids (Rs Cr)", round(g.loc[hot, "est_cost_cr"].sum(), 0)],
    ], columns=["KPI", "Value"])

    fields = ["grid_id", "ward_name", "lon", "lat", "population_2026", "priority_class", "WPS", "PLI", "TGI", "FRI", "GRP",
              "primary_project", "lead_agency", "est_cost_cr", "project_id", "sewage_generated_mld", "untreated_sewage_mld",
              "bod_load_kg_day", "unsewered_pop", "sewer_coverage_pct", "serving_stp", "industrial_untreated_kld", "gvp_near_drain_index",
              "dist_river_m", "dist_major_drain_m", "min_flood_level_m", "sar_inundated_2023_frac", "waterlogging_spots",
              "runoff_to_drain_capacity", "builtup_2025_pct", "soil_texture", "infiltration_mm_hr", "gw_level_mbgl",
              "open_vacant_land_ha", "tubewell_count", "rwh_functional", "recharge_contamination_risk", "all_recommendations"]
    indicators = [
        {"key": "priority_class", "label": "Watershed Priority Class", "type": "class"},
        {"key": "WPS", "label": "Watershed Priority Score (composite)", "type": "score", "weights": P["weights_priority"], "components": ["PLI", "FRI", "TGI", "GRP"]},
        {"key": "PLI", "label": "Pollution Load Index", "type": "score"},
        {"key": "TGI", "label": "Wastewater Treatment Gap Index", "type": "score"},
        {"key": "FRI", "label": "Flood Risk Index", "type": "score"},
        {"key": "GRP", "label": "Groundwater Recharge Potential", "type": "score", "palette": "green"},
        {"key": "primary_project", "label": "Recommended primary project", "type": "category"},
        {"key": "untreated_sewage_mld", "label": "Untreated sewage (MLD)", "type": "num"},
        {"key": "sewer_coverage_pct", "label": "Sewer coverage %", "type": "num", "palette": "green"},
        {"key": "serving_stp", "label": "STP command area", "type": "category"},
        {"key": "waterlogging_spots", "label": "Water-logging spots", "type": "num"},
        {"key": "gw_level_mbgl", "label": "Groundwater depth (m bgl)", "type": "num"},
    ]
    method = [
        ["Decision question", "How can National Spatial Grids help identify river pollution, gaps in wastewater treatment, flood risks and groundwater recharge opportunities, and translate these findings into prioritised projects?"],
        ["Analysis unit", "500 m x 500 m National Spatial Grid over NCT Delhi (6,000+ cells). All layers aggregated to grid_id."],
        ["Sewage balance", f"Sewage = population x {P['sewage_lpcd']} lpcd x {P['return_factor']}. Sewered share = sewer coverage %. Each grid is assigned to its STP command (nearest STP). STP inflow > operational capacity => proportional bypass (untreated)."],
        ["PLI", f"Pollution Load Index = weighted {P['weights_pli']} of: untreated BOD load (kg/day), untreated industrial effluent (DSIIDC area x non-CETP share + CETP overload), garbage points within 300 m of a drain, pathway (proximity to drain / river, sewage in storm drain)."],
        ["TGI", "Treatment Gap Index = 0.6 x normalised untreated sewage MLD + 0.4 x unsewered share."],
        ["FRI", f"Flood Risk Index = weighted {P['weights_fri']} of: lowest Yamuna flood level (205-212 m) inundating the grid, SAR observed inundation 2022/2023, water-logging spots (depth x frequency), rational-method runoff ({P['design_rainfall_mm_hr']} mm/hr) vs effective storm drain capacity (net of silt), imperviousness."],
        ["GRP", f"Groundwater Recharge Potential = weighted {P['weights_grp']} of soil infiltration, pervious + vacant/open land, depth to water, tubewell extraction, gap in functional RWH. Reduced by 60 % within 1.5 km of landfill or in industrial areas (contamination guard)."],
        ["WPS & class", f"WPS = {P['weights_priority']}. Class by percentile: top 5 % Critical, next 10 % High, next 25 % Medium, rest Low."],
        ["Projects", "Rule engine assigns intervention(s) per grid; contiguous Critical/High grids with the same primary project are merged into a project (connected components), ranked by avg WPS x size x population. Costs are indicative unit-rate estimates (config.json)."],
        ["Data", "Geometry: DataMeet open boundary/wards; Yamuna, drains, STP locations approximate from public maps. ALL attribute values are SIMULATED for demonstration - replace data/simulated/* with PMGS department layers."],
    ]
    U.export("UC1", "River & Watershed Management", g, fields, indicators,
             {"Summary": summary, "Projects": pj, "STP_Gap": stp_t, "Drain_Pollution": dr_t, "Ward_Summary": ward_t},
             method, ["natural_drains", "river_center_line", "stp", "cetp", "dsiidc_industrial_areas", "flood_boundary_levels",
                      "flood_inundation_sar", "water_logging_locations", "floodplain_ozone", "water_harvesting_structures", "tube_wells", "solid_waste_sites"])
    print(summary.to_string(index=False))
    return g


if __name__ == "__main__":
    run()
