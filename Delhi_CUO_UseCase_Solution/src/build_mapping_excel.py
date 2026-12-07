"""
Builds docs/UseCase_Layer_Attribute_Mapping.xlsx from mapping_spec.py.

Kept deliberately simple:
  Summary            one row per use case
  Layer x Use Case   one row per PMGS layer, one column per use case (role letter)
  UC1 ... UC8        one sheet per use case: layer -> attributes needed -> what it gives
  Attribute details  data type and meaning of every attribute (reference)
"""
import os
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

sys.path.insert(0, os.path.dirname(__file__))
from mapping_spec import USE_CASES, ROLE_RANK, pmgs_index  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "UseCase_Layer_Attribute_Mapping.xlsx")

NAVY = "0F3B5F"
ROLE = {  # letter, fill, font colour
    "Primary": ("P", "0F3B5F", "FFFFFF"), "Support": ("S", "9FC5E8", "0F3B5F"),
    "Constraint": ("C", "E8475F", "FFFFFF"), "Context": ("X", "D9DEE3", "333333")}
HDR_FILL, HDR_FONT = PatternFill("solid", fgColor=NAVY), Font(color="FFFFFF", bold=True)
BAND = PatternFill("solid", fgColor="EEF2F6")
LINE = Border(bottom=Side(style="thin", color="DDE3EA"))
WRAP = Alignment(wrap_text=True, vertical="top")
MID = Alignment(horizontal="center", vertical="center")


def header(ws, row, values, height=22):
    for c, v in enumerate(values, 1):
        cell = ws.cell(row=row, column=c, value=v)
        cell.fill, cell.font, cell.alignment = HDR_FILL, HDR_FONT, Alignment(vertical="center", wrap_text=True)
    ws.row_dimensions[row].height = height


def title(ws, text, sub=None):
    ws["A1"] = text
    ws["A1"].font = Font(bold=True, size=15, color=NAVY)
    if sub:
        ws["A2"] = sub
        ws["A2"].font = Font(italic=True, color="62717F")


def legend(ws, row, col=1):
    ws.cell(row=row, column=col, value="Role:").font = Font(bold=True)
    for j, (name, (letter, fill, fc)) in enumerate(ROLE.items()):
        c = ws.cell(row=row, column=col + 1 + j, value=f"{letter} = {name}")
        c.fill, c.font, c.alignment = PatternFill("solid", fgColor=fill), Font(color=fc, bold=True), MID


def role_cell(cell, role):
    letter, fill, fc = ROLE[role]
    cell.value, cell.fill, cell.font, cell.alignment = letter, PatternFill("solid", fgColor=fill), Font(color=fc, bold=True), MID


def widths(ws, ws_widths):
    for i, w in enumerate(ws_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def short(name):
    return name.replace("Utility Networks: Water Supply, Stormwater and Sewerage", "Utility Networks (Water, Sewer, Storm)")


def main():
    ucs = list(USE_CASES)
    ix = pmgs_index()
    wb = Workbook()

    # ---------------- Summary ----------------
    ws = wb.active
    ws.title = "Summary"
    title(ws, "Delhi CUO: which PMGS layers each use case needs",
          "Every layer is summarised to the 500 m National Spatial Grid. Details per use case are on sheets UC1 to UC8.")
    header(ws, 4, ["UC", "Use case", "Status", "PMGS layers needed", "Primary", "Support", "Constraint", "Context"])
    for uc, d in USE_CASES.items():
        n = {r: 0 for r in ROLE}
        layers = [(k, e["uc"][uc]["role"]) for k, e in ix.items() if uc in e["uc"]]
        for _, r in layers:
            n[r] += 1
        ws.append([uc, short(d["name"]), "Built (dashboard)" if d["implemented"] else "Mapped", len(layers),
                   n["Primary"], n["Support"], n["Constraint"], n["Context"]])
        r = ws.max_row
        for c in range(1, 9):
            ws.cell(row=r, column=c).border = LINE
            ws.cell(row=r, column=c).alignment = Alignment(vertical="center", horizontal="center" if c > 2 else "left")
        if d["implemented"]:
            ws.cell(row=r, column=3).font = Font(bold=True, color="1A9850")
        for j, role in enumerate(ROLE, 5):
            ws.cell(row=r, column=j).font = Font(color=ROLE[role][1] if role != "Context" else "62717F", bold=True)
        ws.row_dimensions[r].height = 20
    ws.append([])
    ws.append(["", "How to read", "Primary: the result cannot be computed without it.  Support: refines the result.  "
               "Constraint: marks no-build or protected areas.  Context: boundaries used for reporting."])
    ws.cell(row=ws.max_row, column=2).font = Font(bold=True)
    ws.merge_cells(start_row=ws.max_row, start_column=3, end_row=ws.max_row, end_column=8)
    ws.cell(row=ws.max_row, column=3).alignment = WRAP
    ws.row_dimensions[ws.max_row].height = 32
    widths(ws, [6, 44, 18, 12, 10, 10, 11, 10])
    ws.freeze_panes = "A5"

    # ---------------- Layer x Use Case ----------------
    ws = wb.create_sheet("Layer x Use Case")
    title(ws, "PMGS layer x use case", f"{len(ix)} PMGS layers used by at least one use case, grouped by department.")
    legend(ws, 3, 3)
    header(ws, 5, ["Department", "PMGS layer", "Geometry"] + [f"{u}\n{short(USE_CASES[u]['name'])[:18]}" for u in ucs] + ["Used in"], 44)
    deps = {}
    for (dep, lay), e in ix.items():
        deps.setdefault(dep, []).append((lay, e))
    for dep in sorted(deps, key=lambda d: -sum(len(e["uc"]) for _, e in deps[d]) / len(deps[d]) ** 0.5):
        ws.append([dep])
        r = ws.max_row
        for c in range(1, len(ucs) + 5):
            ws.cell(row=r, column=c).fill = BAND
        ws.cell(row=r, column=1).font = Font(bold=True, color=NAVY)
        for lay, e in sorted(deps[dep], key=lambda x: (-len(x[1]["uc"]), x[0])):
            ws.append(["", lay, e["geometry"]] + [""] * len(ucs) + [len(e["uc"])])
            r = ws.max_row
            for j, u in enumerate(ucs):
                if u in e["uc"]:
                    role_cell(ws.cell(row=r, column=4 + j), e["uc"][u]["role"])
            for c in range(1, len(ucs) + 5):
                ws.cell(row=r, column=c).border = LINE
            ws.cell(row=r, column=len(ucs) + 4).alignment = MID
    widths(ws, [26, 40, 13] + [11] * len(ucs) + [8])
    ws.freeze_panes = "D6"

    # ---------------- One sheet per use case ----------------
    for uc, d in USE_CASES.items():
        ws = wb.create_sheet(uc)
        title(ws, f"{uc}  {short(d['name'])}" + ("   (built)" if d["implemented"] else ""), d["question"])
        ws.merge_cells("A2:E2")
        ws["A2"].alignment = WRAP
        ws.row_dimensions[2].height = 32
        legend(ws, 3)
        header(ws, 5, ["Role", "Department", "PMGS layer", "Attributes needed", "Gives (per grid cell)"])
        for e in sorted(d["layers"], key=lambda e: ROLE_RANK[e[5]]):
            theme, dep, tab, layer, geom, role, attrs, ind = e
            ws.append(["", dep, layer.replace(" / ", "\n"), ", ".join(a.split("|")[0] for a in attrs), ind])
            r = ws.max_row
            role_cell(ws.cell(row=r, column=1), role)
            for c in range(2, 6):
                ws.cell(row=r, column=c).alignment, ws.cell(row=r, column=c).border = WRAP, LINE
            ws.cell(row=r, column=1).border = LINE
        ws.append([])
        ws.append(["", "Results", ""])
        ws.cell(row=ws.max_row, column=2).font = Font(bold=True, color=NAVY)
        for name, logic in d["outputs"]:
            ws.append(["", name, "", logic])
            ws.cell(row=ws.max_row, column=4).alignment = WRAP
            ws.cell(row=ws.max_row, column=2).alignment = WRAP
        if d["gaps"]:
            ws.append([])
            ws.append(["", "Needed but not in PMGS list", ""])
            ws.cell(row=ws.max_row, column=2).font = Font(bold=True, color="E8475F")
            for g in d["gaps"]:
                ws.append(["", g])
        widths(ws, [7, 24, 34, 62, 40])
        ws.freeze_panes = "A6"

    # ---------------- Attribute details (reference) ----------------
    ws = wb.create_sheet("Attribute details")
    title(ws, "Attribute details", "Data type and meaning of each attribute, for data requests to departments.")
    header(ws, 4, ["UC", "Department", "PMGS layer", "Attribute", "Type", "Meaning"])
    for uc, d in USE_CASES.items():
        for e in d["layers"]:
            for a in e[6]:
                n, t, desc = (a.split("|") + ["", ""])[:3]
                ws.append([uc, e[1], e[3], n, t, desc])
                for c in range(1, 7):
                    ws.cell(row=ws.max_row, column=c).border = LINE
    widths(ws, [6, 24, 36, 26, 9, 60])
    ws.freeze_panes = "A5"
    ws.auto_filter.ref = f"A4:F{ws.max_row}"

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    wb.save(OUT)
    print(f"[OK] Mapping Excel -> {OUT}  ({len(ix)} PMGS layers x {len(ucs)} use cases)")


if __name__ == "__main__":
    main()
