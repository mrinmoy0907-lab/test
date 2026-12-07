"""
Builds docs/UseCase_Layer_Attribute_Mapping.xlsx from mapping_spec.py
and the Delhi PMGS layer list (docs/input/Delhi_PMGS_Status.xlsx).
"""
import os
import re
import sys

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

sys.path.insert(0, os.path.dirname(__file__))
from mapping_spec import USE_CASES, GRID_NOTE  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PMGS = os.path.join(ROOT, "docs", "input", "Delhi_PMGS_Status.xlsx")
OUT = os.path.join(ROOT, "docs", "UseCase_Layer_Attribute_Mapping.xlsx")

HDR_FILL = PatternFill("solid", fgColor="1F4E78")
HDR_FONT = Font(color="FFFFFF", bold=True)
ROLE_FILL = {"Primary": "C6EFCE", "Support": "DDEBF7", "Constraint": "F8CBAD", "Context": "EDEDED"}
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")


def norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def read_pmgs():
    """Flatten the PMGS hierarchical sheet into (dept, tab, layer, sublayer)."""
    rows = []
    if not os.path.exists(PMGS):
        return rows
    ws = load_workbook(PMGS, read_only=True).worksheets[0]
    dep = tab = layer = None
    for i, r in enumerate(ws.iter_rows(values_only=True)):
        if i < 2:
            continue
        r = list(r) + [None] * 6
        if r[1]:
            dep = str(r[1]).strip()
        if r[2]:
            tab = str(r[2]).strip()
        if r[3] and str(r[3]).strip() != "None":
            layer = str(r[3]).strip()
        sub = str(r[4]).strip() if r[4] else ""
        if r[3] or r[4]:
            rows.append((dep, tab, layer, sub))
    return rows


def layer_tokens(entry):
    layer_str = entry[3]
    return [norm(t) for t in re.split(r"\s*/\s*|\s*\.\.\.\s*", layer_str) if t.strip()]


def match(pm, entry):
    """Does PMGS row `pm` belong to mapping entry?"""
    dep, tab, layer, sub = pm
    e_theme, e_dep, e_tab, e_layer = entry[:4]
    nl = norm(layer)
    tabs = [norm(t) for t in e_tab.split("/")]
    dep_ok = norm(dep) == norm(e_dep) or norm(tab) in tabs or norm(e_dep) in norm(dep)
    if not dep_ok:
        return False
    toks = layer_tokens(entry)
    if "allagencystormdrains" in toks or "ifcpwdddamcdndmcdsiidccantstormdrains" in "".join(toks):
        return norm(dep) == "stormdrains"
    if norm(e_dep) == "stormdrains" and norm(dep) == "stormdrains":
        return True
    if any(t.startswith("plot") and "locality" in t for t in toks):
        return nl.startswith("plot")
    if "floodboundarylevel205" in "".join(toks) and nl.startswith("floodboundarylevel"):
        return True
    if "industrialarea" in "".join(toks) and "industrialarea" in nl:
        return True
    if norm(dep) == "droneimages" and norm(e_dep) == "droneimages":
        return True
    if sub and norm(tab) in tabs and any(t == nl for t in toks):
        return True
    for t in toks:
        if not t:
            continue
        if t == nl or (len(t) > 5 and t in nl) or (len(nl) > 9 and nl in t):
            return True
    return False


def style_header(ws, ncol, row=1):
    for c in range(1, ncol + 1):
        cell = ws.cell(row=row, column=c)
        cell.fill, cell.font, cell.alignment, cell.border = HDR_FILL, HDR_FONT, Alignment(wrap_text=True, vertical="center"), BORDER


def widths(ws, ws_widths):
    for i, w in enumerate(ws_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def main():
    pm_rows = read_pmgs()
    wb = Workbook()

    # ---------------- Sheet 1 : Overview ----------------
    ws = wb.active
    ws.title = "1_Overview"
    ws["A1"] = "Delhi CUO - Use Case x Layer x Attribute Mapping (National Spatial Grid approach)"
    ws["A1"].font = Font(bold=True, size=14, color="1F4E78")
    ws["A2"] = GRID_NOTE
    ws["A3"] = ("Role legend:  Primary = core input  |  Support = refines indicator  |  "
                "Constraint = excludes/penalises grid  |  Context = admin / validation")
    hdr = ["UC", "Use Case", "Decision Question", "Key Outputs / Outcomes", "No. of layer groups mapped",
           "Implemented in this package?"]
    ws.append([])
    ws.append(hdr)
    style_header(ws, len(hdr), row=5)
    for uc, d in USE_CASES.items():
        outs = "\n".join(f"- {o[0]}" for o in d["outputs"])
        ws.append([uc, d["name"], d["question"], outs, len(d["layers"]),
                   "YES - working model with simulated data" if d["implemented"] else "Mapping only"])
    for row in ws.iter_rows(min_row=6, max_row=ws.max_row):
        for c in row:
            c.alignment, c.border = WRAP, BORDER
            if row[5].value and row[5].value.startswith("YES"):
                c.fill = PatternFill("solid", fgColor="E2EFDA")
    widths(ws, [6, 32, 60, 60, 14, 24])
    ws.freeze_panes = "A6"

    # ---------------- Sheet 2 : Long mapping ----------------
    ws = wb.create_sheet("2_UC_Layer_Attributes")
    hdr = ["UC", "Use Case", "Analysis Theme", "Department", "Tab", "Layer (as in PMGS list)", "Geometry",
           "Role", "Attributes required (name : type : description)", "Grid-level indicator derived",
           "Matching PMGS layers found", "Data source in this package"]
    ws.append(hdr)
    style_header(ws, len(hdr))
    for uc, d in USE_CASES.items():
        for e in d["layers"]:
            theme, dep, tab, layer, geom, role, attrs, ind = e
            attr_txt = "\n".join(" : ".join(a.split("|")) for a in attrs)
            hits = sorted({p[2] if not p[3] else f"{p[2]} > {p[3]}" for p in pm_rows if match(p, e)})
            src = ("Simulated (attributes) on open-source geometry" if d["implemented"] else "-")
            if "Open source" in dep:
                src = "Open data (DataMeet railways)"
            ws.append([uc, d["name"], theme, dep, tab, layer, geom, role, attr_txt, ind,
                       "; ".join(hits[:12]) + (" ..." if len(hits) > 12 else "") if hits else "(group / derived)", src])
            r = ws.max_row
            for c in range(1, len(hdr) + 1):
                cell = ws.cell(row=r, column=c)
                cell.alignment, cell.border = WRAP, BORDER
            ws.cell(row=r, column=8).fill = PatternFill("solid", fgColor=ROLE_FILL.get(role, "FFFFFF"))
    widths(ws, [6, 22, 16, 20, 20, 34, 12, 11, 55, 36, 40, 22])
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = ws.dimensions

    # ---------------- Sheet 3 : Attribute dictionary ----------------
    ws = wb.create_sheet("3_Attribute_Dictionary")
    hdr = ["UC", "Department", "Layer", "Attribute", "Data type", "Description", "Role of layer"]
    ws.append(hdr)
    style_header(ws, len(hdr))
    for uc, d in USE_CASES.items():
        for e in d["layers"]:
            for a in e[6]:
                n, t, desc = (a.split("|") + ["", ""])[:3]
                ws.append([uc, e[1], e[3], n, t, desc, e[5]])
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment, c.border = WRAP, BORDER
    widths(ws, [6, 26, 40, 24, 10, 50, 11])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    # ---------------- Sheet 4 : PMGS layer x UC matrix ----------------
    ws = wb.create_sheet("4_PMGS_Layer_x_UC_Matrix")
    ucs = list(USE_CASES)
    hdr = ["#", "Department", "Tab", "Layer", "Sub Layer"] + [f"{u}\n{USE_CASES[u]['name'][:22]}" for u in ucs] + ["Used in # UCs"]
    ws.append(hdr)
    style_header(ws, len(hdr))
    ws.row_dimensions[1].height = 45
    for i, p in enumerate(pm_rows, 1):
        vals = []
        for u in ucs:
            roles = [e[5] for e in USE_CASES[u]["layers"] if match(p, e)]
            role = ""
            for pr in ("Primary", "Constraint", "Support", "Context"):
                if pr in roles:
                    role = pr
                    break
            vals.append(role)
        ws.append([i, p[0], p[1], p[2], p[3]] + vals + [sum(1 for v in vals if v)])
        r = ws.max_row
        for j, v in enumerate(vals):
            cell = ws.cell(row=r, column=6 + j)
            if v:
                cell.fill = PatternFill("solid", fgColor=ROLE_FILL[v])
            cell.alignment = Alignment(horizontal="center")
    widths(ws, [5, 24, 24, 40, 30] + [13] * len(ucs) + [9])
    ws.freeze_panes = "F2"
    ws.auto_filter.ref = ws.dimensions

    # ---------------- Sheet 5 : Outputs ----------------
    ws = wb.create_sheet("5_Outputs_Indicators")
    hdr = ["UC", "Use Case", "Output / Indicator", "Computation logic (grid level)"]
    ws.append(hdr)
    style_header(ws, len(hdr))
    for uc, d in USE_CASES.items():
        for o in d["outputs"]:
            ws.append([uc, d["name"], o[0], o[1]])
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment, c.border = WRAP, BORDER
    widths(ws, [6, 30, 36, 90])

    # ---------------- Sheet 6 : Data gaps ----------------
    ws = wb.create_sheet("6_Data_Gaps")
    hdr = ["UC", "Use Case", "Layer / data NOT in PMGS list but needed", "Suggested open source / owner"]
    ws.append(hdr)
    style_header(ws, len(hdr))
    for uc, d in USE_CASES.items():
        for g in d["gaps"]:
            parts = g.split(" - ", 1)
            ws.append([uc, d["name"], parts[0], parts[1] if len(parts) > 1 else "Concerned department"])
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment, c.border = WRAP, BORDER
    widths(ws, [6, 30, 60, 50])

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    wb.save(OUT)
    used = sum(1 for p in pm_rows if any(match(p, e) for d in USE_CASES.values() for e in d["layers"]))
    print(f"[OK] Mapping Excel -> {OUT}  (PMGS rows: {len(pm_rows)}, mapped to >=1 UC: {used})")


if __name__ == "__main__":
    main()
