"""
STEP 2 - Build the National Spatial Grid for NCT Delhi and generate SIMULATED
department layers (attribute names follow docs/UseCase_Layer_Attribute_Mapping.xlsx).

Open data used : Delhi boundary + MCD wards + railway stations (DataMeet)
Simulated      : all attribute values (capacities, flows, complaints, ages, ...)
                 and the locations of minor features. Seeded => reproducible.

Outputs  data/simulated/*.geojson  (one file per PMGS layer)
         data/simulated/grid_base.csv (layers already aggregated to grid,
         e.g. pipe-network length by age class - the way a GIS overlay of the
         PMGS line layers with the grid would deliver them)
"""
import csv
import json
import math
import os
import sys

import numpy as np
from shapely.geometry import shape, Point, LineString, Polygon
from shapely.ops import unary_union
from shapely import contains_xy, prepare

sys.path.insert(0, os.path.dirname(__file__))
import common as C  # noqa: E402
import reference_geography as R  # noqa: E402

CFG = json.load(open(os.path.join(C.ROOT, "config.json"), encoding="utf-8"))
SEED = CFG.get("random_seed", 42)
rng = np.random.default_rng(SEED)


# ------------------------------------------------------------------ helpers
def smooth_noise(cx, cy, n=10, amp=1.0):
    """Smooth random field (bilinear upsampled coarse noise), mean 0."""
    g = rng.normal(0, 1, (n + 1, n + 1))
    u = (cx - C.X0) / (C.X1 - C.X0) * n
    v = (cy - C.Y0) / (C.Y1 - C.Y0) * n
    i = np.clip(np.floor(u).astype(int), 0, n - 1)
    j = np.clip(np.floor(v).astype(int), 0, n - 1)
    fu, fv = u - i, v - j
    val = (g[j, i] * (1 - fu) * (1 - fv) + g[j, i + 1] * fu * (1 - fv) +
           g[j + 1, i] * (1 - fu) * fv + g[j + 1, i + 1] * fu * fv)
    return val * amp


def line_xy(coords):
    x, y = C.to_xy([p[0] for p in coords], [p[1] for p in coords])
    return np.column_stack([x, y])


def ellipse_xy(lon, lat, rx, ry, n=48, jitter=0.12):
    cx, cy = C.to_xy(lon, lat)
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    k = 1 + rng.uniform(-jitter, jitter, n)
    return Polygon(np.column_stack([cx + rx * k * np.cos(t), cy + ry * k * np.sin(t)]))


def pt_json(x, y):
    lo, la = C.to_lonlat(x, y)
    return {"type": "Point", "coordinates": [round(float(lo), 6), round(float(la), 6)]}


def save(name, feats):
    C.save_geojson(os.path.join(C.DATA_SIM, name), feats)
    print(f"   - {name:45s} {len(feats):6d} features")


def weighted_sample(weights, n):
    p = np.asarray(weights, float)
    p = np.clip(p, 0, None)
    p = p / p.sum()
    return rng.choice(len(p), size=n, p=p)


def jitter_in_cell(cx, cy, idx):
    return (cx[idx] + rng.uniform(-C.CELL_M / 2, C.CELL_M / 2, len(idx)),
            cy[idx] + rng.uniform(-C.CELL_M / 2, C.CELL_M / 2, len(idx)))


def main():
    print("[STEP 2] Building National Spatial Grid + simulated layers ...")
    # -------------------------------------------------------------- grid
    bnd = shape(C.load_geojson(os.path.join(C.DATA_OPEN, "delhi_boundary.geojson"))["features"][0]["geometry"])
    bnd_xy = C.proj_geom(bnd)
    rr, cc = np.meshgrid(np.arange(C.NROWS), np.arange(C.NCOLS), indexing="ij")
    rr, cc = rr.ravel(), cc.ravel()
    cx = C.X0 + (cc + 0.5) * C.CELL_M
    cy = C.Y0 + (rr + 0.5) * C.CELL_M
    frac = C.frac_inside(bnd_xy, cx, cy, sub=4)
    keep = frac >= 0.15
    rr, cc, cx, cy, frac = rr[keep], cc[keep], cx[keep], cy[keep], frac[keep]
    N = len(rr)
    gid = np.array([C.cell_id(a, b) for a, b in zip(rr, cc)])
    lon, lat = C.to_lonlat(cx, cy)
    area_sqkm = frac * (C.CELL_M / 1000) ** 2
    print(f"   grid: {N} cells of {int(C.CELL_M)} m  ({area_sqkm.sum():.0f} sq km)")

    # wards
    wards = C.load_geojson(os.path.join(C.DATA_OPEN, "delhi_wards.geojson"))["features"]
    ward_no = np.array([""] * N, dtype=object)
    ward_nm = np.array([""] * N, dtype=object)
    wc = []
    for w in wards:
        g = C.proj_geom(shape(w["geometry"]))
        prepare(g)
        m = contains_xy(g, cx, cy)
        wno = str(w["properties"].get("Ward_No") or "")
        wnm = str(w["properties"].get("Ward_Name") or wno or "Unnamed")
        ward_no[m] = wno
        ward_nm[m] = wnm
        wc.append((g.centroid.x, g.centroid.y, wno, wnm))
    miss = np.where(ward_no == "")[0]
    if len(miss):
        d, i = C.nearest_dist(cx[miss], cy[miss], [w[0] for w in wc], [w[1] for w in wc])
        ward_no[miss] = [wc[k][2] for k in i]
        ward_nm[miss] = [wc[k][3] for k in i]

    # -------------------------------------------------------------- reference geometry
    yam = line_xy(R.YAMUNA)
    yam_line = LineString(yam)
    yam_pts = C.densify_line(yam, 50)
    d_river, _ = C.nearest_dist(cx, cy, yam_pts[:, 0], yam_pts[:, 1])

    drains = []
    for name, cls, outfall, coords in R.DRAINS:
        drains.append((name, cls, outfall, line_xy(coords)))
    dpts = np.vstack([C.densify_line(d[3], 50) for d in drains])
    d_drain, _ = C.nearest_dist(cx, cy, dpts[:, 0], dpts[:, 1])

    ridge_polys = [(n, ellipse_xy(lo, la, rx, ry)) for n, lo, la, rx, ry in R.RIDGE]
    ridge_union = unary_union([p for _, p in ridge_polys]).intersection(bnd_xy)
    ridge_frac = C.frac_inside(ridge_union, cx, cy)

    # floodplain / O-zone: variable-width buffer around Yamuna
    fp = yam_line.buffer(1700, cap_style=2).intersection(bnd_xy)
    fp_frac = C.frac_inside(fp, cx, cy)

    # airport & cantonment (low density, large govt land)
    airport = ellipse_xy(77.100, 28.556, 2600, 1800, jitter=0.05)
    cantt = ellipse_xy(77.140, 28.590, 2200, 1600, jitter=0.08)
    air_frac = C.frac_inside(airport, cx, cy)
    cantt_frac = C.frac_inside(cantt, cx, cy)

    # -------------------------------------------------------------- base surfaces
    u = np.zeros(N)
    for lo, la, w, s in R.CORES:
        x0, y0 = C.to_xy(lo, la)
        u = np.maximum(u, w * np.exp(-((cx - x0) ** 2 + (cy - y0) ** 2) / (2 * (s * 1000) ** 2)))
    u = u + smooth_noise(cx, cy, 14, 0.10) + 0.10
    u = np.clip(u, 0, 1)
    u *= (1 - 0.95 * ridge_frac) * (1 - 0.85 * fp_frac) * (1 - 0.9 * air_frac) * (1 - 0.6 * cantt_frac)

    builtup_2025 = np.clip(100 * (0.06 + 0.92 * u ** 0.8) + rng.normal(0, 4, N), 1, 98)
    growth = np.clip(0.55 * (1 - u) * (u > 0.08) + smooth_noise(cx, cy, 8, 0.08), 0.0, 0.75)
    builtup_2011 = np.clip(builtup_2025 * (1 - growth), 0.5, 97)
    builtup_2015 = builtup_2011 + (builtup_2025 - builtup_2011) * rng.uniform(0.35, 0.6, N)

    pop_density = np.clip(30 + 520 * u ** 1.3 + smooth_noise(cx, cy, 16, 40) + rng.normal(0, 15, N), 2, 900)  # persons/ha
    pop = pop_density * area_sqkm * 100
    pop *= CFG["population_total_2026"] / pop.sum()
    pop = np.round(pop).astype(int)

    # soil (Delhi Soils) - rule based zoning
    njf_x, njf_y = C.to_xy(76.95, 28.575)  # Najafgarh jheel clay basin
    d_njf = np.hypot(cx - njf_x, cy - njf_y)
    soil = np.where(ridge_frac > 0.3, "Rocky / gravelly (Quartzite ridge)",
           np.where(d_river < 2500, "Sandy (Yamuna newer alluvium)",
           np.where(d_njf < 7000, "Clay loam (Najafgarh basin)", "Loam / sandy loam (older alluvium)")))
    infil_base = {"Rocky / gravelly (Quartzite ridge)": 9, "Sandy (Yamuna newer alluvium)": 32,
                  "Clay loam (Najafgarh basin)": 6, "Loam / sandy loam (older alluvium)": 16}
    hsg = {"Rocky / gravelly (Quartzite ridge)": "C", "Sandy (Yamuna newer alluvium)": "A",
           "Clay loam (Najafgarh basin)": "D", "Loam / sandy loam (older alluvium)": "B"}
    infiltration = np.array([infil_base[s] for s in soil]) * rng.uniform(0.8, 1.2, N)
    hydro_group = np.array([hsg[s] for s in soil])

    green_cover = np.clip(100 - builtup_2025 - rng.uniform(5, 25, N), 2, 95)
    green_cover = np.where(ridge_frac > 0.3, np.clip(70 + 25 * ridge_frac, 0, 95), green_cover)

    # groundwater depth (mbgl): deep in south, shallow near river
    south = np.clip((28.62 - lat) / 0.2, 0, 1)
    gw_level = np.clip(6 + 45 * south ** 1.2 + 14 * (d_river > 3000) + 8 * u + rng.normal(0, 3, N), 2, 70)
    gw_level = np.where(d_river < 1500, np.clip(gw_level * 0.35, 2, 10), gw_level)

    # -------------------------------------------------------------- settlements (slum / UC)
    sl_feats, slum_poly = [], []
    w_sl = (u > 0.15) * (u < 0.85) * (1 - ridge_frac) * (1 - air_frac) * (0.4 + (d_drain < 1200) + 0.6 * (lat > 28.65))
    for k, i in enumerate(weighted_sample(w_sl, CFG["n_slum_uc"])):
        typ = "SLUM BOUNDARY (JJ Cluster)" if rng.random() < 0.45 else "UNAUTHORISED COLONY BOUNDARY"
        rad = rng.uniform(120, 260) if typ.startswith("SLUM") else rng.uniform(200, 550)
        poly = ellipse_xy(*C.to_lonlat(cx[i] + rng.uniform(-200, 200), cy[i] + rng.uniform(-200, 200)), rad, rad * rng.uniform(0.6, 1.2), n=14, jitter=0.25)
        area = poly.area
        dens = rng.uniform(900, 1800) if typ.startswith("SLUM") else rng.uniform(350, 700)
        props = {"id": f"SET{k+1:04d}", "layer": typ,
                 "colony_name": f"{'JJ Cluster' if typ.startswith('SLUM') else 'Colony'} {ward_nm[i].title()} {k+1}",
                 "population": int(area / 1e4 * dens),
                 "sewer_connected_pct": round(float(rng.uniform(0, 45) if typ.startswith("SLUM") else rng.uniform(10, 85)), 1),
                 "piped_water_pct": round(float(rng.uniform(20, 70) if typ.startswith("SLUM") else rng.uniform(40, 95)), 1),
                 "regularised": bool(rng.random() < (0.05 if typ.startswith("SLUM") else 0.35))}
        slum_poly.append((poly, props))
        sl_feats.append(C.feature(C.geom_to_lonlat_json(poly), props))
    slum_union = unary_union([p for p, _ in slum_poly])
    slum_frac = C.frac_inside(slum_union, cx, cy)

    # -------------------------------------------------------------- network inventory per grid (aggregated)
    planned = np.clip(u * 1.1 - 0.6 * slum_frac + smooth_noise(cx, cy, 12, 0.15), 0, 1)
    sewer_cov = np.clip(100 * (0.15 + 0.9 * planned) - 50 * slum_frac + rng.normal(0, 8, N), 0, 100)
    water_cov = np.clip(sewer_cov + rng.uniform(5, 30, N), 0, 100)
    network_density = 4 + 22 * u                          # km/sqkm full-coverage network
    sewer_len = network_density * area_sqkm * sewer_cov / 100
    water_len = network_density * 1.2 * area_sqkm * water_cov / 100
    age_core = np.clip(1 - np.hypot(cx - C.to_xy(77.22, 28.64)[0], cy - C.to_xy(77.22, 28.64)[1]) / 18000, 0, 1)
    water_aged = np.clip(15 + 55 * age_core + rng.normal(0, 10, N), 0, 95)
    sewer_aged = np.clip(10 + 60 * age_core + rng.normal(0, 10, N), 0, 95)
    water_poor = np.clip(water_aged * rng.uniform(0.3, 0.7, N), 0, 90)
    leak_inc = rng.poisson(np.maximum(0.1, water_len * (0.4 + water_aged / 60)))
    low_press = rng.poisson(np.maximum(0.1, pop / 4000 * (0.5 + (1 - water_cov / 100) * 2)))
    blockage = rng.poisson(np.maximum(0.1, sewer_len * (0.3 + sewer_aged / 50)))
    mh_overflow = rng.poisson(np.maximum(0.05, blockage * 0.4))

    sd_len = (1.5 + 6 * u) * area_sqkm * np.clip(planned + 0.3, 0, 1) + rng.uniform(0, 0.3, N)
    sd_cap = sd_len * rng.uniform(1.6, 4.5, N) * (1 + 2 * (d_drain < 800))   # cumecs
    sd_silt = np.clip(rng.normal(35, 15, N) + 20 * slum_frac, 0, 90)
    sewage_in_sd = (sewer_cov < 60) & (rng.random(N) < 0.6)

    # power
    dt_count = rng.poisson(np.maximum(0.5, pop / 1500))
    dt_load = np.clip(55 + 35 * u + rng.normal(0, 10, N), 20, 130)

    # buildings
    avg_floors = np.clip(1.2 + 3.2 * u + rng.normal(0, 0.5, N), 1, 9)
    ground_cov = np.clip(builtup_2025 * rng.uniform(0.55, 0.8, N), 1, 90)
    existing_far = ground_cov / 100 * avg_floors
    pre1985 = np.clip(10 + 60 * age_core + rng.normal(0, 10, N), 0, 95)
    dilap = np.clip(pre1985 * rng.uniform(0.15, 0.45, N) + 25 * slum_frac, 0, 90)

    # mobility micro-infra (aggregated from PWD Transportation layers)
    footpath_km = np.clip(area_sqkm * (0.5 + 9 * planned) * rng.uniform(0.5, 1.2, N), 0, None)
    zebra = rng.poisson(np.maximum(0.05, 6 * planned * area_sqkm * 4))
    intersections = rng.poisson(np.maximum(0.5, 120 * u * area_sqkm))

    # -------------------------------------------------------------- feature layers
    print("   writing simulated layers ...")
    # Yamuna & drains
    save("river_center_line.geojson", [C.feature(C.geom_to_lonlat_json(yam_line),
         {"layer": "River Center Line", "river_name": "Yamuna", "reach_id": "Palla-Okhla-Jaitpur", "length_km": round(yam_line.length / 1000, 1)})])
    dfeats = []
    drain_attr = []
    for k, (name, cls, outfall, xy) in enumerate(drains):
        L = LineString(xy).length
        q = float(rng.uniform(250, 600) if cls == "Major" else rng.uniform(15, 120))
        if name.startswith("Najafgarh"):
            q = 650.0
        bod = float(rng.uniform(40, 110))
        tapped = rng.choice(["Untapped", "Partially tapped", "Tapped"], p=[0.35, 0.45, 0.2])
        props = {"layer": "1976 DMP Natural Drains", "drain_id": f"DR{k+1:02d}", "drain_name": name, "drain_class": cls,
                 "outfall_to": outfall, "discharge_mld": round(q, 1), "bod_mgl": round(bod, 1), "tapped_status": str(tapped),
                 "length_km": round(L / 1000, 1)}
        drain_attr.append(props)
        dfeats.append(C.feature(C.geom_to_lonlat_json(LineString(xy)), props))
    save("natural_drains.geojson", dfeats)

    # floodplain + flood boundary levels + SAR inundation
    save("floodplain_ozone.geojson", [C.feature(C.geom_to_lonlat_json(fp.simplify(30)), {"layer": "Flood Plain / O Zone Boundary", "zone": "O-Zone (River Zone)"})])
    fb = []
    widths = {205: 250, 206: 450, 207: 700, 208: 1000, 209: 1350, 210: 1800, 211: 2400, 212: 3100}
    flood_level = np.full(N, np.nan)
    for lvl in sorted(widths, reverse=True):
        poly = yam_line.buffer(widths[lvl], cap_style=2)
        if lvl >= 209:   # backflow along lower Najafgarh & Shahdara drains
            poly = poly.union(LineString(drains[0][3][-4:]).buffer(widths[lvl] * 0.25)).union(LineString(drains[2][3]).buffer(widths[lvl] * 0.18))
        poly = poly.intersection(bnd_xy)
        f = C.frac_inside(poly, cx, cy, sub=3)
        flood_level = np.where(f > 0.3, lvl, flood_level)
        fb.append(C.feature(C.geom_to_lonlat_json(poly.simplify(40)), {"layer": f"FloodBoundary Level {lvl}", "flood_level_m": lvl,
                                                                     "area_sqkm": round(poly.area / 1e6, 1)}))
    save("flood_boundary_levels.geojson", fb)
    sar = []
    sar_frac = {}
    for yr, w in ((2022, 750), (2023, 1150)):
        poly = yam_line.buffer(w, cap_style=2)
        for _ in range(6 if yr == 2023 else 3):  # pockets inland
            i = rng.integers(N)
            if d_river[i] < 5000:
                poly = poly.union(Point(cx[i], cy[i]).buffer(rng.uniform(300, 800)))
        poly = poly.intersection(bnd_xy)
        sar_frac[yr] = C.frac_inside(poly, cx, cy, sub=3)
        sar.append(C.feature(C.geom_to_lonlat_json(poly.simplify(40)), {"layer": f"Flood Inundation Area {yr} (Sentinel-1 SAR)", "event_year": yr,
                                                                      "event_date": "2022-09-19" if yr == 2022 else "2023-07-12"}))
    save("flood_inundation_sar.geojson", sar)

    # water logging locations (2022 / 2023)
    runoff_q = (0.3 + 0.6 * builtup_2025 / 100) * 50 / 3.6e6 * area_sqkm * 1e6   # cumecs at 50 mm/hr
    drain_ratio = runoff_q / np.maximum(sd_cap * (1 - sd_silt / 100), 0.05)
    w_wl = np.clip(drain_ratio, 0, 6) * (builtup_2025 / 100) * (1 + (d_drain < 600)) * (pop > 0)
    wl_feats = []
    wl_idx = weighted_sample(w_wl, CFG["n_waterlogging"])
    x, y = jitter_in_cell(cx, cy, wl_idx)
    for k in range(len(wl_idx)):
        years = rng.choice(["2022", "2023", "2022,2023"], p=[0.3, 0.3, 0.4])
        wl_feats.append(C.feature(pt_json(x[k], y[k]), {"layer": "Water Logging Location", "wl_id": f"WL{k+1:04d}",
            "location": f"Spot near {ward_nm[wl_idx[k]].title()}", "years": str(years), "depth_cm": int(rng.integers(15, 90)),
            "duration_hr": round(float(rng.uniform(1, 12)), 1), "frequency_per_yr": int(rng.integers(1, 9))}))
    save("water_logging_locations.geojson", wl_feats)

    # STPs
    stp_feats = []
    for k, (name, lo, la) in enumerate(R.STPS):
        design = float(rng.choice([10, 20, 30, 45, 70, 95, 120, 150])) if name != "Okhla STP" else 564.0
        if name in ("Coronation Pillar STP", "Rithala STP", "Keshopur STP"):
            design = float(rng.choice([180, 250]))
        oper = design * float(rng.uniform(0.7, 1.0))
        bod = float(rng.uniform(6, 28))
        stp_feats.append(C.feature({"type": "Point", "coordinates": [lo, la]}, {"layer": "STP", "stp_id": f"STP{k+1:02d}", "stp_name": name,
            "design_capacity_mld": round(design, 1), "operational_capacity_mld": round(oper, 1), "technology": str(rng.choice(["ASP", "SBR", "MBBR", "Extended Aeration"])),
            "effluent_bod_mgl": round(bod, 1), "effluent_tss_mgl": round(bod * rng.uniform(0.8, 1.5), 1),
            "compliance": "Compliant" if bod <= 10 else "Non-compliant"}))
    save("stp.geojson", stp_feats)
    prop_stp = []
    for k in range(5):  # Proposed decentralised STPs
        i = weighted_sample((sewer_cov < 40) * pop, 1)[0]
        prop_stp.append(C.feature(pt_json(cx[i], cy[i]), {"layer": "Proposed DSTPS", "proposed_capacity_mld": float(rng.choice([2, 5, 10])), "target_year": int(rng.choice([2027, 2028]))}))
    save("proposed_dstp.geojson", prop_stp)

    # SPS
    sps = []
    for k, i in enumerate(weighted_sample(sewer_len, 60)):
        sps.append(C.feature(pt_json(cx[i], cy[i]), {"layer": "Sewage Pumping Station", "sps_id": f"SPS{k+1:03d}", "capacity_mld": round(float(rng.uniform(2, 40)), 1),
                                                    "status": str(rng.choice(["Working", "Working", "Working", "Under repair"]))}))
    save("sewage_pumping_station.geojson", sps)

    # industrial areas + CETPs
    ind_feats, cetp_feats, ind_polys = [], [], []
    for k, (name, lo, la, rad) in enumerate(R.INDUSTRIAL):
        poly = ellipse_xy(lo, la, rad, rad * 0.8, n=20, jitter=0.1)
        red = float(rng.uniform(0.1, 0.4))
        props = {"layer": "DSIIDC Industrial Area", "ia_name": name, "industry_red_pct": round(red * 100, 1),
                 "effluent_kld": round(float(poly.area / 1e4 * rng.uniform(20, 60)), 0), "connected_to_cetp_pct": round(float(rng.uniform(30, 90)), 1)}
        ind_polys.append((poly, props))
        ind_feats.append(C.feature(C.geom_to_lonlat_json(poly), props))
        cap = props["effluent_kld"] / 1000 * rng.uniform(0.6, 1.1)
        cetp_feats.append(C.feature({"type": "Point", "coordinates": [lo + 0.004, la - 0.003]}, {"layer": "Common Effluent Treatment Plant",
            "cetp_name": f"CETP {name.replace(' Industrial Area', '')}", "capacity_mld": round(float(cap), 2),
            "inflow_mld": round(float(props["effluent_kld"] / 1000 * props["connected_to_cetp_pct"] / 100), 2), "industrial_area": name}))
    save("dsiidc_industrial_areas.geojson", ind_feats)
    save("cetp.geojson", cetp_feats)

    # solid waste dumping / GVP
    dump = []
    for name, lo, la, area, h in R.DUMPSITES:
        dump.append(C.feature({"type": "Point", "coordinates": [lo, la]}, {"layer": "Solid Waste Dumping and Sanitary Landfill", "site_name": name,
            "site_type": "Landfill", "area_ha": area, "height_m": h, "legacy_waste_mt": round(float(area * h * 0.9 * 1e4 / 1e6 * 1e6 / 1e3), 0)}))
    w_gvp = pop * (1 + 2 * slum_frac) * (1 + (d_drain < 400))
    gi = weighted_sample(w_gvp, CFG["n_gvp"])
    x, y = jitter_in_cell(cx, cy, gi)
    for k in range(len(gi)):
        dump.append(C.feature(pt_json(x[k], y[k]), {"layer": "Solid Waste Collection Point / GVP", "site_name": f"GVP-{k+1:04d}",
            "site_type": "Garbage Vulnerable Point", "volume_tpd": round(float(rng.uniform(0.2, 5)), 1), "recurrence_count": int(rng.integers(1, 12))}))
    save("solid_waste_sites.geojson", dump)

    # tube wells & RWH
    tw = []
    ti = weighted_sample(pop * (gw_level < 50) + 1, CFG["n_tubewells"])
    x, y = jitter_in_cell(cx, cy, ti)
    for k in range(len(ti)):
        i = ti[k]
        tw.append(C.feature(pt_json(x[k], y[k]), {"layer": "Tube Well", "tw_id": f"TW{k+1:04d}", "yield_lpm": int(rng.integers(150, 900)),
            "depth_m": int(gw_level[i] + rng.integers(20, 80)), "gw_level_mbgl": round(float(gw_level[i] + rng.normal(0, 2)), 1),
            "status": str(rng.choice(["Working", "Working", "Working", "Abandoned"]))}))
    save("tube_wells.geojson", tw)
    rwh = []
    ri = weighted_sample(planned * pop + 1, CFG["n_rwh"])
    x, y = jitter_in_cell(cx, cy, ri)
    for k in range(len(ri)):
        rwh.append(C.feature(pt_json(x[k], y[k]), {"layer": "Water Harvesting Structure", "rwh_id": f"RWH{k+1:04d}",
            "type": str(rng.choice(["Recharge pit", "Recharge shaft", "Recharge trench", "Recharge well"])),
            "capacity_cum": int(rng.integers(10, 300)), "functional": bool(rng.random() < 0.7)}))
    save("water_harvesting_structures.geojson", rwh)

    # WTP, UGR
    wtp_list = [("Wazirabad WTP", 77.230, 28.715, 134), ("Chandrawal WTP", 77.222, 28.680, 90), ("Haiderpur WTP", 77.150, 28.725, 216),
                ("Sonia Vihar WTP", 77.256, 28.735, 140), ("Bhagirathi WTP", 77.265, 28.695, 110), ("Bawana WTP", 77.050, 28.800, 20),
                ("Nangloi WTP", 77.040, 28.680, 40), ("Okhla WTP", 77.280, 28.545, 20), ("Dwarka WTP", 77.040, 28.570, 50)]
    save("water_treatment_plant.geojson", [C.feature({"type": "Point", "coordinates": [lo, la]}, {"layer": "Water Treatment Plant", "wtp_name": n,
          "capacity_mgd": c, "production_mgd": round(c * float(rng.uniform(0.8, 1.05)), 0)}) for n, lo, la, c in wtp_list])
    ugr = []
    ui = weighted_sample(pop, CFG["n_ugr"])
    x, y = jitter_in_cell(cx, cy, ui)
    for k in range(len(ui)):
        ugr.append(C.feature(pt_json(x[k], y[k]), {"layer": "Undeground Reservoir", "ugr_id": f"UGR{k+1:03d}", "ugr_name": f"UGR {ward_nm[ui[k]].title()}",
            "capacity_ml": round(float(rng.uniform(5, 40)), 1), "supply_mld": 0.0, "supply_hours": round(float(rng.uniform(2, 10)), 1)}))
    # supply_mld proportional to capacity with random efficiency -> lpcd varies
    ugr_xy = np.array([C.to_xy(*f["geometry"]["coordinates"]) for f in ugr])
    ucap = np.array([f["properties"]["capacity_ml"] for f in ugr])
    kk = (ucap / ucap.mean()) ** 0.3
    dmat = np.hypot(cx[:, None] - ugr_xy[None, :, 0], cy[:, None] - ugr_xy[None, :, 1]) / kk[None, :]
    near_ugr = dmat.argmin(axis=1)   # capacity-weighted command (same rule as UC6)
    cmd_pop = np.bincount(near_ugr, weights=pop, minlength=len(ugr))
    for k, f in enumerate(ugr):
        lpcd = float(np.clip(rng.normal(150, 50), 50, 280))
        f["properties"]["command_pop"] = int(cmd_pop[k])
        f["properties"]["supply_mld"] = round(cmd_pop[k] * lpcd / 1e6, 2)
    save("underground_reservoir.geojson", ugr)

    # ASI, ridge
    save("asi_monuments.geojson", [C.feature({"type": "Point", "coordinates": [lo, la]}, {"layer": "ASI Monuments", "name": n,
          "prohibited_m": 100, "regulated_m": 300}) for n, lo, la in R.ASI])
    save("forest_ridge.geojson", [C.feature(C.geom_to_lonlat_json(p.intersection(bnd_xy)), {"layer": "Ridge / Reserved Forest", "name": n})
                                  for n, p in ridge_polys])

    # land parcels (vacant / govt / DDA nazul / waste land)
    parcels = []
    w_p = (1 - ridge_frac) * (1 - fp_frac * 0.7) * (0.3 + (1 - u)) * (1 - air_frac)
    pi = weighted_sample(w_p, CFG["n_land_parcels"])
    x, y = jitter_in_cell(cx, cy, pi)
    for k in range(len(pi)):
        layer = rng.choice(["Vacant Land", "Delhi Govt. Land", "DDA Nazul Land (Land_Record)", "Government Waste Land", "Openland"],
                           p=[0.32, 0.2, 0.2, 0.13, 0.15])
        a = float(np.clip(rng.lognormal(10.0, 0.9), 2000, 160000))  # sqm
        s = math.sqrt(a)
        poly = Polygon([(x[k] - s / 2, y[k] - s / 2), (x[k] + s / 2, y[k] - s / 2), (x[k] + s / 2, y[k] + s / 2), (x[k] - s / 2, y[k] + s / 2)])
        parcels.append(C.feature(C.geom_to_lonlat_json(poly), {"layer": str(layer), "parcel_id": f"LP{k+1:04d}", "area_sqm": round(a, 0),
            "ownership": {"Vacant Land": str(rng.choice(["Private", "DDA", "MCD"])), "Delhi Govt. Land": "GNCTD", "DDA Nazul Land (Land_Record)": "DDA",
                          "Government Waste Land": "Revenue", "Openland": str(rng.choice(["DDA", "Private"]))}[str(layer)],
            "status": str(rng.choice(["Vacant", "Vacant", "Encroached", "Under litigation", "Allotted - unbuilt"]))}))
    save("land_parcels.geojson", parcels)

    # transit: metro, RRTS, bus, IPT, parking, EV, bike
    ms, routes, seen = [], [], {}
    for line, col, phase, stns in R.METRO:
        routes.append(C.feature({"type": "LineString", "coordinates": [[s[1], s[2]] for s in stns]}, {"layer": "Metro Route", "line": line, "colour": col, "phase": phase}))
        for s in stns:
            key = s[0]
            if key in seen:
                seen[key]["properties"]["interchange"] = True
                seen[key]["properties"]["line"] += f", {line}"
                continue
            uc = "(Phase IV" in line or "U/C" in line
            f = C.feature({"type": "Point", "coordinates": [s[1], s[2]]}, {"layer": "Metro Station", "station_name": s[0], "line": line,
                          "phase": phase, "status": "Under construction" if uc else "Operational", "interchange": False,
                          "daily_ridership": 0 if uc else int(rng.lognormal(9.7, 0.6))})
            seen[key] = f
            ms.append(f)
    for f in ms:
        if f["properties"]["interchange"]:
            f["properties"]["daily_ridership"] = int(f["properties"]["daily_ridership"] * 2.5)
        f["properties"]["station_id"] = f"MS{ms.index(f)+1:03d}"
    save("metro_stations.geojson", ms)
    save("metro_routes.geojson", routes)
    save("rrts_stations.geojson", [C.feature({"type": "Point", "coordinates": [lo, la]}, {"layer": "RRTS Station", "station_name": n, "corridor": cor,
          "status": "Proposed" if "proposed" in n else "Operational"}) for n, lo, la, cor in R.RRTS])

    def pts(name, layer, n, weight, attrs):
        idx = weighted_sample(weight, n)
        x, y = jitter_in_cell(cx, cy, idx)
        fs = [C.feature(pt_json(x[k], y[k]), dict({"layer": layer}, **{a: f() for a, f in attrs.items()})) for k in range(n)]
        save(name, fs)
    pts("bus_stops.geojson", "Bus Stop", CFG["n_bus_stops"], pop * (0.3 + planned), {"routes": lambda: int(rng.integers(1, 14))})
    pts("taxi_auto_stand.geojson", "Taxi Auto Stand", 320, pop * planned, {"capacity": lambda: int(rng.integers(5, 40))})
    pts("parking_areas.geojson", "Vehicle Parking Area", 420, pop * u ** 2 + 1, {"capacity": lambda: int(rng.integers(20, 400)),
        "type": lambda: str(rng.choice(["Off-street", "On-street", "Multi-level"]))})
    pts("ev_charging.geojson", "EV Charging Locations", 450, pop * planned ** 2 + 1, {"chargers": lambda: int(rng.integers(1, 12))})
    pts("smart_bike_docks.geojson", "Smart Bike / E-Scooter", 180, (lat < 28.65) * (lat > 28.54) * u ** 3 + 0.0001, {"docks": lambda: int(rng.integers(5, 25))})

    # -------------------------------------------------------------- grid base table
    cols = {
        "grid_id": gid, "row": rr, "col": cc, "lon": np.round(lon, 5), "lat": np.round(lat, 5), "area_sqkm": np.round(area_sqkm, 4),
        "ward_no": ward_no, "ward_name": ward_nm,
        "population_2026": pop, "pop_density_pph": np.round(pop / np.maximum(area_sqkm * 100, 0.01), 1),
        "builtup_2011_pct": np.round(builtup_2011, 1), "builtup_2015_pct": np.round(builtup_2015, 1), "builtup_2025_pct": np.round(builtup_2025, 1),
        "green_cover_pct": np.round(green_cover, 1), "soil_texture": soil, "hydrologic_group": hydro_group,
        "infiltration_mm_hr": np.round(infiltration, 1), "gw_level_mbgl": np.round(gw_level, 1),
        "ridge_forest_frac": np.round(ridge_frac, 2), "floodplain_frac": np.round(fp_frac, 2), "slum_uc_frac": np.round(slum_frac, 2),
        "min_flood_level_m": np.where(np.isnan(flood_level), "", flood_level.astype(object)),
        "sar_inundated_2022_frac": np.round(sar_frac[2022], 2), "sar_inundated_2023_frac": np.round(sar_frac[2023], 2),
        "dist_river_m": np.round(d_river, 0), "dist_major_drain_m": np.round(d_drain, 0),
        "water_network_coverage_pct": np.round(water_cov, 1), "water_pipe_length_km": np.round(water_len, 2),
        "water_pipe_aged30_pct": np.round(water_aged, 1), "water_pipe_poor_pct": np.round(water_poor, 1),
        "leak_incidents_yr": leak_inc, "low_pressure_complaints_yr": low_press,
        "sewer_coverage_pct": np.round(sewer_cov, 1), "sewer_length_km": np.round(sewer_len, 2), "sewer_aged30_pct": np.round(sewer_aged, 1),
        "sewer_blockage_complaints_yr": blockage, "manhole_overflow_events_yr": mh_overflow,
        "storm_drain_length_km": np.round(sd_len, 2), "storm_drain_capacity_cumecs": np.round(sd_cap, 2), "storm_drain_silt_pct": np.round(sd_silt, 1),
        "sewage_in_storm_drain": sewage_in_sd.astype(int),
        "dt_count": dt_count, "dt_peak_load_pct": np.round(dt_load, 1),
        "avg_floors": np.round(avg_floors, 1), "ground_coverage_pct": np.round(ground_cov, 1), "existing_far": np.round(existing_far, 2),
        "bldg_pre1985_pct": np.round(pre1985, 1), "bldg_dilapidated_pct": np.round(dilap, 1),
        "footpath_km": np.round(footpath_km, 2), "zebra_crossings": zebra, "intersections": intersections,
    }
    path = os.path.join(C.DATA_SIM, "grid_base.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        keys = list(cols)
        w.writerow(keys)
        for i in range(N):
            w.writerow([cols[k][i] for k in keys])
    print(f"   - grid_base.csv  ({N} grids x {len(cols)} attributes)")
    print("[STEP 2] done.")


if __name__ == "__main__":
    main()
