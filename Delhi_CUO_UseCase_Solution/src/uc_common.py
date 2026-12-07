"""Helpers shared by the use-case engines (load grid / layers, aggregate, export)."""
import json
import os

import numpy as np
import pandas as pd
from shapely.geometry import shape
from shapely import contains_xy, prepare

import common as C

CFG = json.load(open(os.path.join(C.ROOT, "config.json"), encoding="utf-8"))


def load_grid():
    g = pd.read_csv(os.path.join(C.DATA_SIM, "grid_base.csv"), dtype={"ward_no": str})
    g["cx"] = C.X0 + (g["col"] + 0.5) * C.CELL_M
    g["cy"] = C.Y0 + (g["row"] + 0.5) * C.CELL_M
    g["min_flood_level_m"] = pd.to_numeric(g["min_flood_level_m"], errors="coerce")
    return g


def layer(name):
    return C.load_geojson(os.path.join(C.DATA_SIM, name))["features"]


def open_layer(name):
    return C.load_geojson(os.path.join(C.DATA_OPEN, name))["features"]


def pts_xy(feats):
    xy = np.array([C.to_xy(*f["geometry"]["coordinates"][:2]) for f in feats]) if feats else np.zeros((0, 2))
    return xy[:, 0], xy[:, 1]


def grid_index(g):
    return {(int(r), int(c)): i for i, (r, c) in enumerate(zip(g["row"], g["col"]))}


def count_in_grid(g, feats, weight=None, where=None):
    """Sum of weight (or count) of point features falling in each grid."""
    idx = grid_index(g)
    out = np.zeros(len(g))
    for f in feats:
        p = f["properties"]
        if where and not where(p):
            continue
        x, y = C.to_xy(*f["geometry"]["coordinates"][:2])
        r, c = C.rc_of_xy(x, y)
        i = idx.get((int(r), int(c)))
        if i is not None:
            out[i] += (weight(p) if weight else 1)
    return out


def count_within(g, feats, radius, weight=None, where=None):
    """Sum of weight of point features within `radius` m of each grid centre."""
    sel = [f for f in feats if (where is None or where(f["properties"]))]
    if not sel:
        return np.zeros(len(g))
    px, py = pts_xy(sel)
    w = np.array([weight(f["properties"]) if weight else 1.0 for f in sel])
    cx, cy = g["cx"].values, g["cy"].values
    out = np.zeros(len(g))
    for s in range(0, len(g), 1500):
        d = np.hypot(cx[s:s + 1500, None] - px[None, :], cy[s:s + 1500, None] - py[None, :])
        out[s:s + 1500] = ((d <= radius) * w[None, :]).sum(axis=1)
    return out


def poly_frac(g, feats, where=None, sub=4):
    """Fraction of each grid covered by the union of polygon features."""
    from shapely.ops import unary_union
    geoms = [C.proj_geom(shape(f["geometry"])) for f in feats if (where is None or where(f["properties"]))]
    if not geoms:
        return np.zeros(len(g))
    u = unary_union(geoms)
    return C.frac_inside(u, g["cx"].values, g["cy"].values, sub=sub)


def poly_area_in_grid(g, feats, where=None, value=lambda p: p.get("area_sqm", 0)):
    """Assign polygon (parcel) value to grid of its centroid."""
    idx = grid_index(g)
    out = np.zeros(len(g))
    for f in feats:
        p = f["properties"]
        if where and not where(p):
            continue
        ring = np.array(f["geometry"]["coordinates"][0])
        x, y = C.to_xy(ring[:, 0].mean(), ring[:, 1].mean())
        r, c = C.rc_of_xy(x, y)
        i = idx.get((int(r), int(c)))
        if i is not None:
            out[i] += value(p)
    return out


def score(components, weights):
    """Weighted sum of 0-1 components -> 0-100."""
    tot = sum(weights.values())
    s = sum(components[k] * w for k, w in weights.items()) / tot
    return np.round(100 * s, 1)


def connected_clusters(g, mask):
    """4-neighbour connected components of grids where mask is True."""
    idx = grid_index(g)
    rows, cols = g["row"].values, g["col"].values
    lab = -np.ones(len(g), dtype=int)
    cur = 0
    for start in np.where(mask)[0]:
        if lab[start] >= 0:
            continue
        stack = [start]
        lab[start] = cur
        while stack:
            i = stack.pop()
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                j = idx.get((int(rows[i] + dr), int(cols[i] + dc)))
                if j is not None and mask[j] and lab[j] < 0:
                    lab[j] = cur
                    stack.append(j)
        cur += 1
    return lab


def export(uc, title, g, fields, indicators, extra_tables, method_rows, ref_layers):
    """Write output/<uc>/ (GeoJSON, CSV, Excel) and web/data/<uc>.js"""
    out_dir = os.path.join(C.OUTPUT, uc)
    os.makedirs(out_dir, exist_ok=True)
    df = g[fields].copy()
    df.to_csv(os.path.join(out_dir, f"{uc}_grid_results.csv"), index=False)

    feats = []
    for rec, r, c in zip(df.to_dict("records"), g["row"], g["col"]):
        rec = {k: (None if isinstance(v, float) and np.isnan(v) else v) for k, v in rec.items()}
        feats.append(C.feature({"type": "Polygon", "coordinates": [C.cell_polygon_lonlat(int(r), int(c))]}, rec))
    C.save_geojson(os.path.join(out_dir, f"{uc}_grid_results.geojson"), feats)

    xlsx = os.path.join(out_dir, f"{uc}_Report.xlsx")
    with pd.ExcelWriter(xlsx, engine="openpyxl") as xw:
        pd.DataFrame(method_rows, columns=["Item", "Description"]).to_excel(xw, sheet_name="Methodology", index=False)
        for name, t in extra_tables.items():
            t.to_excel(xw, sheet_name=name[:31], index=False)
        df.to_excel(xw, sheet_name="Grid_Results", index=False)
    _beautify(xlsx)

    # web payload (compact)
    payload = {
        "uc": uc, "title": title,
        "grid": {"X0": C.X0, "Y0": C.Y0, "CELL": C.CELL_M, "LON0": C.LON0, "LAT0": C.LAT0, "KX": C.KX, "KY": C.KY},
        "fields": ["row", "col"] + fields,
        "rows": [[int(r), int(c)] + [_js(v) for v in rec] for r, c, rec in zip(g["row"], g["col"], df.itertuples(index=False))],
        "indicators": indicators,
        "tables": {k: {"columns": list(t.columns), "rows": [[_js(v) for v in r] for r in t.head(300).itertuples(index=False)]}
                   for k, t in extra_tables.items()},
        "method": method_rows,
        "ref_layers": ref_layers,
    }
    C.write_js(f"{uc.lower()}.js", f"DATA_{uc}", payload)
    print(f"   -> output/{uc}/ (CSV, GeoJSON, Excel)  + web/data/{uc.lower()}.js")


def _js(v):
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating, float)):
        return None if np.isnan(v) else round(float(v), 3)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    return v


def _beautify(path):
    from openpyxl import load_workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    wb = load_workbook(path)
    for ws in wb.worksheets:
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="1F4E78")
            c.alignment = Alignment(wrap_text=True, vertical="center")
        for col in ws.columns:
            L = max(len(str(c.value)) if c.value is not None else 0 for c in list(col)[:200])
            ws.column_dimensions[col[0].column_letter].width = min(max(10, L + 2), 70 if ws.title == "Methodology" else 40)
        if ws.title == "Methodology":
            for row in ws.iter_rows(min_row=2):
                for c in row:
                    c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = "A2"
    wb.save(path)


def weighted_command(cx, cy, px, py, capacity, alpha=0.5):
    """Capacity-weighted Voronoi (power-like) command areas: a big plant
    commands a proportionally larger area - closer to how trunk networks
    route flow than plain nearest-plant assignment."""
    cap = np.asarray(capacity, float)
    k = (cap / cap.mean()) ** alpha
    best = np.full(len(cx), np.inf)
    idx = np.zeros(len(cx), dtype=int)
    for j in range(len(px)):
        d = np.hypot(cx - px[j], cy - py[j]) / k[j]
        m = d < best
        best[m] = d[m]
        idx[m] = j
    return idx


def stp_balance(g, sewered):
    """Assign grids to STP commands and compute plant inflow / bypass."""
    stps = layer("stp.geojson")
    sx, sy = pts_xy(stps)
    oper = np.array([s["properties"]["operational_capacity_mld"] for s in stps])
    near = weighted_command(g["cx"].values, g["cy"].values, sx, sy, oper)
    inflow = np.bincount(near, weights=sewered, minlength=len(stps)) * 1.08   # + infiltration
    over = np.clip(1 - oper / np.maximum(inflow, 1e-6), 0, 1)
    return stps, near, inflow, oper, over
