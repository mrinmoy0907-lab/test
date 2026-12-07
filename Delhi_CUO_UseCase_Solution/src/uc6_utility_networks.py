"""
UC6 - Utility Networks: Water Supply, Stormwater and Sewerage
Decision question: Which grids have gaps in utility capacity, network coverage or
service delivery, and what network augmentation or operational improvements are
needed to address them?

Per grid: Water Gap Index (WGI), Sewerage Gap Index (SGI), Storm-water Gap
Index (DGI) -> Utility Service Gap Index (USGI) + action list with quantities
and indicative cost; UGR-command and STP-command tables; ward roll-up.
"""
import math
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
import common as C  # noqa: E402
import uc_common as U  # noqa: E402

P = U.CFG["uc6"]


def run():
    print("[UC6] Utility Networks (Water / Sewer / Storm) ...")
    g = U.load_grid()
    n = len(g)
    cx, cy = g["cx"].values, g["cy"].values
    pop = g["population_2026"].values
    area = g["area_sqkm"].values
    built = g["builtup_2025_pct"].values / 100
    has_pop = pop > 100

    # ---------------------------------------------------- WATER
    ugr = U.layer("underground_reservoir.geojson")
    ux, uy = U.pts_xy(ugr)
    cap = np.array([u["properties"]["capacity_ml"] for u in ugr])
    nu = U.weighted_command(cx, cy, ux, uy, cap, alpha=0.3)
    cmd_pop = np.bincount(nu, weights=pop, minlength=len(ugr))
    supply = np.array([u["properties"]["supply_mld"] for u in ugr])
    cmd_lpcd = supply * 1e6 / np.maximum(cmd_pop, 1)
    cov_w = g["water_network_coverage_pct"].values / 100
    # within a command, poorly networked grids receive less (tail-end effect)
    lpcd = cmd_lpcd[nu] * (0.55 + 0.45 * cov_w) * (1 - 0.25 * g["water_pipe_poor_pct"].values / 100)
    g["serving_ugr"] = [ugr[i]["properties"]["ugr_name"] for i in nu]
    g["water_supply_lpcd"] = np.round(lpcd, 0)
    g["water_demand_mld"] = np.round(pop * P["norm_lpcd"] / 1e6, 3)
    g["water_deficit_mld"] = np.round(np.clip(pop * (P["norm_lpcd"] - lpcd) / 1e6, 0, None), 3)
    lp = g["leak_incidents_yr"].values + g["low_pressure_complaints_yr"].values
    comp_w = {"supply_deficit": np.clip((P["norm_lpcd"] - lpcd) / P["norm_lpcd"], 0, 1),
              "coverage_gap": 1 - cov_w,
              "aged_pipes": g["water_pipe_aged30_pct"].values / 100,
              "leaks_pressure": C.minmax(np.log1p(lp / np.maximum(area, 0.05)))}
    g["WGI"] = np.where(has_pop, U.score(comp_w, P["weights_water"]), 0)

    # ---------------------------------------------------- SEWER
    cov_s = g["sewer_coverage_pct"].values / 100
    sew = pop * 135 * 0.8 / 1e6
    stps, near, inflow, oper, over = U.stp_balance(g, sew * cov_s)
    g["serving_stp"] = [stps[i]["properties"]["stp_name"] for i in near]
    g["stp_utilisation_pct"] = np.round(100 * inflow[near] / np.maximum(oper[near], 1e-6), 0)
    g["unsewered_pop"] = np.round(pop * (1 - cov_s)).astype(int)
    bo = g["sewer_blockage_complaints_yr"].values + 2 * g["manhole_overflow_events_yr"].values
    comp_s = {"coverage_gap": 1 - cov_s, "stp_overload": over[near],
              "aged_sewer": g["sewer_aged30_pct"].values / 100, "blockage_overflow": C.minmax(np.log1p(bo / np.maximum(area, 0.05)))}
    g["SGI"] = np.where(has_pop, U.score(comp_s, P["weights_sewer"]), 0)

    # ---------------------------------------------------- STORM WATER
    runoff = (0.3 + 0.6 * built) * P["design_rainfall_mm_hr"] / 3.6e6 * area * 1e6
    eff_cap = g["storm_drain_capacity_cumecs"].values * (1 - g["storm_drain_silt_pct"].values / 100)
    ratio = runoff / np.maximum(eff_cap, 0.05)
    g["runoff_cumecs"] = np.round(runoff, 2)
    g["effective_drain_capacity_cumecs"] = np.round(eff_cap, 2)
    g["capacity_deficit_cumecs"] = np.round(np.clip(runoff - eff_cap, 0, None), 2)
    wl = U.layer("water_logging_locations.geojson")
    wl_idx = U.count_in_grid(g, wl, weight=lambda p: p["depth_cm"] / 90 * p["frequency_per_yr"] * (1 + p["duration_hr"] / 12))
    g["waterlogging_spots"] = U.count_in_grid(g, wl).astype(int)
    comp_d = {"capacity_deficit": C.minmax(np.log1p(ratio)), "waterlogging": C.minmax(np.log1p(wl_idx)),
              "silt": g["storm_drain_silt_pct"].values / 100}
    g["DGI"] = np.where(built > 0.15, U.score(comp_d, P["weights_storm"]), np.round(U.score(comp_d, P["weights_storm"]) * 0.5, 1))

    comp = {"water": g["WGI"].values / 100, "sewer": g["SGI"].values / 100, "storm": g["DGI"].values / 100}
    g["USGI"] = U.score(comp, P["weights_usgi"])
    q = np.percentile(g["USGI"], [95, 85, 60])
    g["gap_class"] = C.classify(g["USGI"].values, cuts=q)
    dom = np.argmax(np.vstack([g["WGI"], g["SGI"], g["DGI"]]), axis=0)
    g["dominant_gap"] = np.array(["Water supply", "Sewerage", "Storm water"])[dom]

    # ---------------------------------------------------- actions & quantities
    uc = P["unit_cost_cr"]
    acts, costs, q_wp, q_rep, q_sw, q_ugr, q_des, q_aug = [], [], [], [], [], [], [], []
    for i in range(n):
        a, c = [], 0.0
        full_net = area[i] * (4 + 22 * built[i])
        new_wp = max(0.0, full_net * 1.2 * (1 - cov_w[i])) if has_pop[i] else 0
        rep = g["water_pipe_length_km"].iat[i] * g["water_pipe_poor_pct"].iat[i] / 100
        new_sw = max(0.0, full_net * (1 - cov_s[i])) if has_pop[i] else 0
        ugr_ml = g["water_deficit_mld"].iat[i] * 0.33            # 8 h storage
        des = g["storm_drain_length_km"].iat[i] if g["storm_drain_silt_pct"].iat[i] > 40 else 0
        aug = g["storm_drain_length_km"].iat[i] * min(1, max(0, ratio[i] - 1) / 3)
        if g["WGI"].iat[i] >= 45:
            if cov_w[i] < 0.8 and new_wp > 0.2:
                a.append(f"Lay new water mains {new_wp:.1f} km"); c += new_wp * uc["water_pipe_km"]
            if g["water_pipe_poor_pct"].iat[i] > 25 and rep > 0.2:
                a.append(f"Replace aged/poor pipes {rep:.1f} km (DMA + NRW reduction)"); c += rep * uc["pipe_replace_km"]
            if lpcd[i] < 120 and ugr_ml > 0.05:
                a.append(f"Augment UGR/OHT storage {ugr_ml:.2f} ML ({g['serving_ugr'].iat[i]})"); c += ugr_ml * uc["ugr_ml"]
            if g["low_pressure_complaints_yr"].iat[i] > 5:
                a.append("Pressure management / booster + bulk flow meters")
        if g["SGI"].iat[i] >= 45:
            if cov_s[i] < 0.75 and new_sw > 0.2:
                a.append(f"Extend sewer network {new_sw:.1f} km + house connections"); c += new_sw * uc["sewer_km"]
            if over[near[i]] > 0.05:
                a.append(f"STP augmentation ({g['serving_stp'].iat[i]} at {g['stp_utilisation_pct'].iat[i]:.0f}% load)")
            if g["sewer_aged30_pct"].iat[i] > 50:
                a.append("CCTV survey + trenchless rehabilitation of old sewers")
            if g["manhole_overflow_events_yr"].iat[i] > 3:
                a.append("Mechanised desilting of sewers / jetting-cum-suction")
        if g["DGI"].iat[i] >= 45:
            if des > 0.1:
                a.append(f"Pre-monsoon desilting {des:.1f} km"); c += des * uc["desilting_km"]
            if aug > 0.1:
                a.append(f"Augment / new storm drains {aug:.1f} km"); c += aug * uc["drain_augment_km"]
            if g["waterlogging_spots"].iat[i] > 0:
                a.append("Water-logging hotspot: pumps + inlet/gully improvement")
            if g["sewage_in_storm_drain"].iat[i] == 1:
                a.append("Remove sewage connections from storm drains")
        acts.append(" | ".join(a))
        costs.append(round(c, 2))
        q_wp.append(round(new_wp, 2)); q_rep.append(round(rep, 2)); q_sw.append(round(new_sw, 2))
        q_ugr.append(round(ugr_ml, 3)); q_des.append(round(des, 2)); q_aug.append(round(aug, 2))
    g["recommended_actions"] = acts
    g["est_cost_cr"] = costs
    g["qty_new_water_main_km"] = q_wp
    g["qty_pipe_replacement_km"] = q_rep
    g["qty_new_sewer_km"] = q_sw
    g["qty_ugr_storage_ml"] = q_ugr
    g["qty_desilting_km"] = q_des
    g["qty_drain_augmentation_km"] = q_aug

    # ---------------------------------------------------- tables
    ugr_t = pd.DataFrame([{"ugr_name": u["properties"]["ugr_name"], "ugr_id": u["properties"]["ugr_id"], "capacity_ml": u["properties"]["capacity_ml"],
                           "supply_mld": u["properties"]["supply_mld"], "supply_hours": u["properties"]["supply_hours"],
                           "command_grids": int((nu == k).sum()), "command_population": int(cmd_pop[k]),
                           "command_lpcd": round(cmd_lpcd[k], 0),
                           "deficit_mld_vs_norm": round(max(0, cmd_pop[k] * P["norm_lpcd"] / 1e6 - supply[k]), 2)} for k, u in enumerate(ugr)])
    ugr_t["status"] = np.where(ugr_t["command_lpcd"] < 100, "Severe deficit", np.where(ugr_t["command_lpcd"] < P["norm_lpcd"], "Deficit", "Adequate"))
    ugr_t = ugr_t.sort_values("command_lpcd").reset_index(drop=True)

    stp_t = pd.DataFrame([{"stp_name": s["properties"]["stp_name"], "operational_capacity_mld": oper[k], "inflow_mld": round(inflow[k], 1),
                           "utilisation_pct": round(100 * inflow[k] / max(oper[k], 1e-6), 0), "command_grids": int((near == k).sum()),
                           "unsewered_pop_in_command": int(g.loc[near == k, "unsewered_pop"].sum())} for k, s in enumerate(stps)])
    stp_t = stp_t.sort_values("utilisation_pct", ascending=False)

    hot = g["gap_class"].isin(["Critical", "High"])
    ward_t = g.groupby("ward_name").agg(population=("population_2026", "sum"), grids=("grid_id", "count"), avg_USGI=("USGI", "mean"),
                                        avg_WGI=("WGI", "mean"), avg_SGI=("SGI", "mean"), avg_DGI=("DGI", "mean"),
                                        critical_high_grids=("gap_class", lambda s: int(s.isin(["Critical", "High"]).sum())),
                                        water_deficit_mld=("water_deficit_mld", "sum"), unsewered_pop=("unsewered_pop", "sum"),
                                        waterlogging_spots=("waterlogging_spots", "sum"), est_cost_cr=("est_cost_cr", "sum")).round(2).reset_index()
    ward_t = ward_t.sort_values("avg_USGI", ascending=False)
    top = g.sort_values("USGI", ascending=False).head(100)[["grid_id", "ward_name", "USGI", "gap_class", "dominant_gap", "WGI", "SGI", "DGI",
                                                           "water_supply_lpcd", "sewer_coverage_pct", "waterlogging_spots", "recommended_actions", "est_cost_cr"]]
    qty = pd.DataFrame([
        ["New water mains (km)", round(g.loc[hot, "qty_new_water_main_km"].sum(), 1)],
        ["Aged pipe replacement (km)", round(g.loc[hot, "qty_pipe_replacement_km"].sum(), 1)],
        ["UGR / OHT storage (ML)", round(g.loc[hot, "qty_ugr_storage_ml"].sum(), 1)],
        ["New sewer network (km)", round(g.loc[hot, "qty_new_sewer_km"].sum(), 1)],
        ["Storm drain desilting (km)", round(g.loc[hot, "qty_desilting_km"].sum(), 1)],
        ["Storm drain augmentation (km)", round(g.loc[hot, "qty_drain_augmentation_km"].sum(), 1)],
        ["Indicative capex (Rs Cr)", round(g.loc[hot, "est_cost_cr"].sum(), 0)],
    ], columns=["Item (Critical + High grids)", "Quantity"])
    summary = pd.DataFrame([
        ["Grids analysed", n], ["Population", int(pop.sum())], ["City avg supply (lpcd, simulated)", round((lpcd * pop).sum() / pop.sum(), 0)],
        ["Population below 100 lpcd", int(pop[lpcd < 100].sum())], ["Unsewered population", int(g["unsewered_pop"].sum())],
        ["Grids with runoff > drain capacity", int((ratio > 1).sum())], ["Critical grids", int((g["gap_class"] == "Critical").sum())],
        ["High grids", int((g["gap_class"] == "High").sum())],
    ], columns=["KPI", "Value"])

    fields = ["grid_id", "ward_name", "lon", "lat", "population_2026", "gap_class", "USGI", "WGI", "SGI", "DGI", "dominant_gap",
              "recommended_actions", "est_cost_cr", "serving_ugr", "water_supply_lpcd", "water_deficit_mld", "water_network_coverage_pct",
              "water_pipe_aged30_pct", "water_pipe_poor_pct", "leak_incidents_yr", "low_pressure_complaints_yr",
              "serving_stp", "stp_utilisation_pct", "sewer_coverage_pct", "unsewered_pop", "sewer_aged30_pct", "sewer_blockage_complaints_yr",
              "manhole_overflow_events_yr", "runoff_cumecs", "effective_drain_capacity_cumecs", "capacity_deficit_cumecs", "storm_drain_silt_pct",
              "waterlogging_spots", "sewage_in_storm_drain", "qty_new_water_main_km", "qty_pipe_replacement_km", "qty_ugr_storage_ml",
              "qty_new_sewer_km", "qty_desilting_km", "qty_drain_augmentation_km"]
    indicators = [
        {"key": "gap_class", "label": "Utility Gap Class", "type": "class"},
        {"key": "USGI", "label": "Utility Service Gap Index (composite)", "type": "score", "weights": P["weights_usgi"], "components": ["WGI", "SGI", "DGI"],
         "component_map": {"water": "WGI", "sewer": "SGI", "storm": "DGI"}},
        {"key": "WGI", "label": "Water Supply Gap Index", "type": "score"},
        {"key": "SGI", "label": "Sewerage Gap Index", "type": "score"},
        {"key": "DGI", "label": "Storm-water Gap Index", "type": "score"},
        {"key": "dominant_gap", "label": "Dominant gap", "type": "category"},
        {"key": "water_supply_lpcd", "label": "Water supply (lpcd)", "type": "num", "palette": "green"},
        {"key": "sewer_coverage_pct", "label": "Sewer coverage %", "type": "num", "palette": "green"},
        {"key": "capacity_deficit_cumecs", "label": "Storm drain capacity deficit (cumecs)", "type": "num"},
        {"key": "serving_ugr", "label": "UGR command area", "type": "category"},
        {"key": "est_cost_cr", "label": "Indicative cost (Rs Cr)", "type": "num"},
    ]
    method = [
        ["Decision question", "Which grids have gaps in utility capacity, network coverage or service delivery, and what network augmentation or operational improvements are needed to address them?"],
        ["Water", f"Each grid -> UGR command (capacity-weighted Voronoi). Command lpcd = UGR supply / command population; grid lpcd adjusted for network coverage and poor pipes. WGI = {P['weights_water']} of supply deficit vs {P['norm_lpcd']} lpcd, coverage gap, pipes >30 yrs, leak + low-pressure complaints density."],
        ["Sewerage", f"SGI = {P['weights_sewer']} of sewer coverage gap, STP overload of serving STP, sewers >30 yrs, blockage/overflow density."],
        ["Storm water", f"Rational method Q = C i A with i = {P['design_rainfall_mm_hr']} mm/hr, C = 0.3 + 0.6 x built-up. Effective capacity = storm drain capacity x (1 - silt %). DGI = {P['weights_storm']} of capacity deficit, water-logging (depth x frequency x duration), silt."],
        ["USGI & class", f"USGI = {P['weights_usgi']}. Class: top 5 % Critical, next 10 % High, next 25 % Medium, rest Low."],
        ["Actions", "Rule engine per sub-sector when its gap index >= 45, with quantities (km / ML) and indicative unit-rate cost from config.json."],
        ["Data", "ALL network inventories and service attributes are SIMULATED for demonstration - replace with DJB / PWD / MCD / I&FC layers."],
    ]
    U.export("UC6", "Utility Networks - Water, Storm, Sewer", g, fields, indicators,
             {"Summary": summary, "Quantities_Cost": qty, "Top100_Grids": top, "UGR_Command": ugr_t, "STP_Command": stp_t, "Ward_Summary": ward_t},
             method, ["underground_reservoir", "water_treatment_plant", "stp", "sewage_pumping_station", "water_logging_locations", "natural_drains", "tube_wells"])
    print(summary.to_string(index=False))
    print(qty.to_string(index=False))
    return g


if __name__ == "__main__":
    run()
