"""Shared helpers: local metric projection, National Spatial Grid, spatial ops, IO."""
import json
import math
import os

import numpy as np
from shapely.geometry import shape, Polygon, mapping
from shapely import contains_xy, prepare

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_OPEN = os.path.join(ROOT, "data", "open_source")
DATA_SIM = os.path.join(ROOT, "data", "simulated")
OUTPUT = os.path.join(ROOT, "output")
WEB_DATA = os.path.join(ROOT, "web", "data")

for _d in (DATA_SIM, OUTPUT, WEB_DATA):
    os.makedirs(_d, exist_ok=True)

# ---------------------------------------------------------------- projection
# Local equirectangular projection centred on Delhi (error < 0.1 % at city
# scale) - avoids heavy GIS dependencies (pyproj / GDAL) on the user's PC.
LON0, LAT0 = 77.10, 28.65
KX = 111320.0 * math.cos(math.radians(LAT0))   # metres per degree lon
KY = 110574.0                                  # metres per degree lat


def to_xy(lon, lat):
    return (np.asarray(lon) - LON0) * KX, (np.asarray(lat) - LAT0) * KY


def to_lonlat(x, y):
    return np.asarray(x) / KX + LON0, np.asarray(y) / KY + LAT0


# ---------------------------------------------------------------- grid
CELL_M = 500.0                       # National Spatial Grid cell size used here
BBOX = (76.83, 28.40, 77.35, 28.89)  # lon_min, lat_min, lon_max, lat_max
X0, Y0 = to_xy(BBOX[0], BBOX[1])
X1, Y1 = to_xy(BBOX[2], BBOX[3])
NCOLS = int(math.ceil((X1 - X0) / CELL_M))
NROWS = int(math.ceil((Y1 - Y0) / CELL_M))


def cell_id(r, c):
    return f"DL500-R{r:03d}C{c:03d}"


def rc_of_xy(x, y):
    c = np.floor((np.asarray(x) - X0) / CELL_M).astype(int)
    r = np.floor((np.asarray(y) - Y0) / CELL_M).astype(int)
    return r, c


def cell_bounds_xy(r, c):
    x = X0 + c * CELL_M
    y = Y0 + r * CELL_M
    return x, y, x + CELL_M, y + CELL_M


def cell_polygon_lonlat(r, c):
    x0, y0, x1, y1 = cell_bounds_xy(r, c)
    lo0, la0 = to_lonlat(x0, y0)
    lo1, la1 = to_lonlat(x1, y1)
    lo0, la0, lo1, la1 = (round(float(v), 6) for v in (lo0, la0, lo1, la1))
    return [[lo0, la0], [lo1, la0], [lo1, la1], [lo0, la1], [lo0, la0]]


# ---------------------------------------------------------------- geometry io
def load_geojson(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_geojson(path, features):
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": features}, f, separators=(",", ":"))


def feature(geom, props):
    return {"type": "Feature", "geometry": geom, "properties": props}


def proj_geom(geom_lonlat):
    """shapely geometry lon/lat -> metric xy"""
    from shapely.ops import transform
    return transform(lambda x, y, z=None: to_xy(x, y), geom_lonlat)


def unproj_geom(geom_xy):
    from shapely.ops import transform
    return transform(lambda x, y, z=None: to_lonlat(x, y), geom_xy)


def geom_to_lonlat_json(geom_xy, nd=6):
    g = mapping(unproj_geom(geom_xy))
    return json.loads(json.dumps(g), parse_float=lambda v: round(float(v), nd))


# ---------------------------------------------------------------- spatial ops
def frac_inside(geom_xy, cx, cy, sub=5):
    """Fraction of each cell (centre cx,cy) inside polygon geom (metric) using
    sub x sub sample points per cell. Vectorised with shapely 2."""
    prepare(geom_xy)
    off = (np.arange(sub) + 0.5) / sub * CELL_M - CELL_M / 2
    ox, oy = np.meshgrid(off, off)
    ox, oy = ox.ravel(), oy.ravel()
    px = (cx[:, None] + ox[None, :]).ravel()
    py = (cy[:, None] + oy[None, :]).ravel()
    inside = contains_xy(geom_xy, px, py).reshape(len(cx), -1)
    return inside.mean(axis=1)


def nearest_dist(cx, cy, px, py, chunk=2000):
    """Distance (m) from each (cx,cy) to nearest of points (px,py) + index."""
    px, py = np.asarray(px, float), np.asarray(py, float)
    d_out = np.empty(len(cx))
    i_out = np.empty(len(cx), dtype=int)
    if len(px) == 0:
        d_out[:] = 1e9
        i_out[:] = -1
        return d_out, i_out
    for s in range(0, len(cx), chunk):
        dx = cx[s:s + chunk, None] - px[None, :]
        dy = cy[s:s + chunk, None] - py[None, :]
        d = np.hypot(dx, dy)
        i_out[s:s + chunk] = d.argmin(axis=1)
        d_out[s:s + chunk] = d.min(axis=1)
    return d_out, i_out


def densify_line(coords_xy, step=50.0):
    """Return sample points every `step` m along a polyline (metric)."""
    pts = []
    for (x0, y0), (x1, y1) in zip(coords_xy[:-1], coords_xy[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(L // step))
        for k in range(n):
            t = k / n
            pts.append((x0 + t * (x1 - x0), y0 + t * (y1 - y0)))
    pts.append(tuple(coords_xy[-1]))
    return np.array(pts)


def line_length_per_cell(lines_xy, attr_vals=None, step=25.0):
    """Approximate length (m) of polylines per grid cell (dict (r,c)->len)
    by dense sampling. lines_xy: list of Nx2 arrays."""
    out = {}
    for k, coords in enumerate(lines_xy):
        pts = densify_line(coords, step)
        r, c = rc_of_xy(pts[:, 0], pts[:, 1])
        for rr, cc in zip(r, c):
            key = (int(rr), int(cc))
            out[key] = out.get(key, 0.0) + step
    return out


def minmax(a, invert=False):
    a = np.asarray(a, float)
    lo, hi = np.nanpercentile(a, 2), np.nanpercentile(a, 98)
    if hi - lo < 1e-9:
        z = np.zeros_like(a)
    else:
        z = np.clip((a - lo) / (hi - lo), 0, 1)
    return 1 - z if invert else z


def classify(score, cuts=(80, 60, 40), labels=("Critical", "High", "Medium", "Low")):
    out = []
    for s in score:
        if s >= cuts[0]:
            out.append(labels[0])
        elif s >= cuts[1]:
            out.append(labels[1])
        elif s >= cuts[2]:
            out.append(labels[2])
        else:
            out.append(labels[3])
    return out


def write_js(name, var, obj):
    """Write data as JS so the dashboard works from file:// (no server, no CORS)."""
    path = os.path.join(WEB_DATA, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"window.{var} = ")
        json.dump(obj, f, separators=(",", ":"))
        f.write(";\n")
    return path
