"""
Builds docs/UC3_UC5_Layers_to_Results.xlsx:
for UC3 (Built-up Density & Development Potential, proposed) and UC5 (TOD & Metro, built in the demo)
- which PMGS layers / attributes go in,
- which grid result layers come out (the "Map shows" list of the dashboard),
- a matrix of input layer -> result layer.
"""
import os
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

sys.path.insert(0, os.path.dirname(__file__))
from mapping_spec import USE_CASES, ROLE_RANK  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "UC3_UC5_Layers_to_Results.xlsx")

NAVY = "0F3B5F"
HDR_FILL, HDR_FONT = PatternFill("solid", fgColor=NAVY), Font(color="FFFFFF", bold=True)
BAND = PatternFill("solid", fgColor="EEF2F6")
LINE = Border(bottom=Side(style="thin", color="DDE3EA"))
WRAP = Alignment(wrap_text=True, vertical="top")
MID = Alignment(horizontal="center", vertical="center", wrap_text=True)
ROLE_COL = {"Primary": ("0F3B5F", "FFFFFF"), "Support": ("9FC5E8", "0F3B5F"),
            "Constraint": ("E8475F", "FFFFFF"), "Context": ("D9DEE3", "333333")}
# legend swatches: (low colour, high colour); a category gets several colours
GREEN, ORANGE, BLUE = ("E5F5E0", "006D2C"), ("FEE6CE", "A63603"), ("DEEBF7", "08519C")
CATS = ("1A9850", "FEE08B", "F46D43", "9E9AC8")

# ------------------------------------------------------------------ result layers
# code, map name, what it shows, type, unit / range, how it is calculated, legend
UC5_RESULTS = [
    ("T1", "TOD class", "Ready-for-TOD class of each square inside the 2 km zone", "Class", "A / B / C / D / Constrained / Outside",
     "Constrained if no-build multiplier < 0.3; A if Development potential >= 55 and Infra readiness >= 60; "
     "B if Development potential >= 55; C if >= 40; else D", CATS),
    ("T2", "Influence zone", "Walking band from the nearest Metro or RRTS station", "Class", "Intense <= 500 m / Standard 500-800 m / Extended 0.8-2 km / Outside",
     "Distance from square centre to nearest station, cut at 500 m, 800 m and 2 km", CATS),
    ("T3", "Development potential", "How much the square can be developed or redeveloped", "Score", "0 to 100",
     "0.30 free land + 0.25 room to build (4.0 - present FAR) + 0.20 old / poor buildings + 0.15 slum / unauthorised colony share "
     "+ 0.10 station importance (ridership, interchange, RRTS); x no-build multiplier (ASI, Ridge, floodplain)", GREEN),
    ("T4", "Infra readiness", "Whether water, sewer, power and drains can take more people", "Score", "0 to 100",
     "0.30 water supply (lpcd / 150) + 0.25 sewer coverage + 0.15 treatment plant spare capacity + 0.15 transformer spare capacity "
     "+ 0.15 drainage (fewer water-logging spots, less silt)", GREEN),
    ("T5", "Connectivity gap", "What is missing for the last mile to the station", "Score", "0 to 100 (higher = bigger gap)",
     "Shortfall of: 0.25 bus stops in 500 m + 0.25 footpath km per km2 + 0.20 parking, EV chargers, bike docks in 800 m "
     "+ 0.15 auto / taxi stands in 800 m + 0.15 road crossings", ORANGE),
    ("T6", "Extra floor area", "Floor area that TOD rules could add in the square", "Value", "lakh m2",
     "Developable land x TOD FAR 4.0 + 15% of square area x FAR headroom x 0.25", GREEN),
    ("T7", "Developable land", "Land that can be used for a TOD scheme", "Value", "hectare",
     "Vacant + open land (not encroached) + public land (Delhi Govt., DDA Nazul, Govt. waste land) + 30% of area under dilapidated buildings", GREEN),
    ("T8", "Existing FAR", "How built-up the square already is", "Value", "ratio",
     "Sum of (building footprint x floors) / plot area", ORANGE),
    ("T9", "Water supply lpcd", "Water reaching each person", "Value", "litres per person per day",
     "Reservoir supply / people it serves x (0.6 + 0.4 x pipe coverage)", GREEN),
    ("T10", "Distance to station", "Walking distance to nearest station", "Value", "metre",
     "Straight-line distance from square centre to nearest Metro / RRTS station", ("006D2C", "E5F5E0")),
]

UC3_RESULTS = [
    ("D1", "Development status", "What kind of area the square is today", "Class",
     "Constrained / Saturated / Rapid growth - infra lagging / Rapid growth / Underdeveloped / Stable",
     "Constrained if no-build multiplier < 0.3; Saturated if Saturation >= 70; Rapid growth - infra lagging if Growth pressure >= 60 "
     "and Infra deficit >= 60; Rapid growth if Growth pressure >= 60; Underdeveloped if Development potential >= 55; else Stable", CATS),
    ("D2", "Built-up 2025", "Share of the square covered by buildings", "Value", "%",
     "builtup_pct of Buildup2025 in the square", ORANGE),
    ("D3", "Built-up growth", "How fast the square is building up", "Value", "% per year",
     "Compound yearly growth of built-up share 2011 -> 2025 (2015 used to show if growth is speeding up)", ORANGE),
    ("D4", "Growth pressure", "Where new building is coming fastest", "Score", "0 to 100",
     "0.35 built-up growth + 0.20 population growth 2001-11 + 0.20 share under construction + 0.15 unauthorised colony / slum share "
     "+ 0.10 built-up index (NDBI)", ORANGE),
    ("D5", "Population density", "People living per hectare", "Value", "persons / ha",
     "Sum of population_est of building units / square area", BLUE),
    ("D6", "Existing FAR", "How much floor area is built on the land", "Value", "ratio",
     "Sum of (building footprint x floors) / plot area", ORANGE),
    ("D7", "Saturation", "How close the square is to its limit", "Score", "0 to 100",
     "0.30 built-up share + 0.25 ground coverage + 0.25 present FAR / permissible FAR + 0.20 population density", ORANGE),
    ("D8", "Development potential", "Where land and services allow new development", "Score", "0 to 100",
     "0.35 developable land + 0.20 low built-up share + 0.20 road access (road length, right of way) + 0.15 water and sewer nearby "
     "+ 0.10 large plots (less fragmented); x no-build multiplier", GREEN),
    ("D9", "Infra deficit", "Where roads and pipes lag behind buildings", "Score", "0 to 100 (higher = bigger gap)",
     "0.30 road length per built-up area below norm + 0.25 water pipe gap + 0.25 sewer gap + 0.20 social facility gap", ORANGE),
    ("D10", "Social facility gap", "Schools, health and community facilities short of norm", "Value", "facilities short",
     "Facilities needed for the population as per Master Plan norms - facilities present (by type); double-shift schools count as stress", ORANGE),
    ("D11", "Developable land", "Land free for new development", "Value", "hectare",
     "Vacant + open + cultivation land + DDA Nazul + Delhi Govt. land - land already allotted (GLIS) - encroached", GREEN),
    ("D12", "Constraint", "Why building is not allowed or limited", "Class", "Ridge / forest, Floodplain (O Zone), ASI zone, Seismic note",
     "Ridge or forest share > 0.3; floodplain share > 0.3; within 300 m of ASI monument (half score up to 600 m); seismic zone shown as a note only", CATS),
]

DERIVED = {
    "T1": "Made from result layers T2 Influence zone, T3 Development potential, T4 Infra readiness\n"
          "+ no-build layers: ASI Monuments, Ridge / Reserved Forest, Flood Plain / O Zone",
    "D1": "Made from result layers D4 Growth pressure, D7 Saturation, D8 Development potential, D9 Infra deficit\n"
          "+ no-build layers: Ridge / Reserved Forest, ASI Protected Boundaries, O Zone / Flood Plain",
}
ACT = "Act"     # used only for the actions shown when a square is clicked
ROLL = "Roll-up"
ALL = "All"

UC5_FEEDS = {
    "Metro Station and metro Route": ["T1", "T2", "T3", "T10"],
    "RRTS Station": ["T1", "T2", "T3", "T10"],
    "Railway stations (open data)": [ACT],
    "Building": ["T1", "T3", "T6", "T7", "T8"],
    "Vacant Area / Ruins / Under Construction": ["T1", "T3", "T6", "T7"],
    "Plot <locality>": ["T3", "T6", "T8"],
    "DDA Nazul Land (Land_Record)": ["T1", "T3", "T6", "T7"],
    "Delhi Govt. Land / Delhi Govt. Buildings": ["T1", "T3", "T6", "T7"],
    "Vacant Land / Openland": ["T1", "T3", "T6", "T7"],
    "Government Waste Land": ["T1", "T3", "T6", "T7"],
    "SLUM BOUNDARY / UNAUTHORISED COLONY BOUNDARY": ["T1", "T3", ACT],
    "village Habitation Laldora": [ACT],
    "Water Pipeline / Undeground Reservoir / Overhead Tank": ["T1", "T4", "T9"],
    "Sewer Pipe Line / STP": ["T1", "T4"],
    "DISTRIBUTION TRANSFORMER / Sub Station": ["T1", "T4"],
    "All agency Storm Drains": ["T1", "T4"],
    "Bus Stop / BUS SHELTER / Bus Terminal": ["T5"],
    "Taxi Auto Stand / Vehicle Parking Area": ["T5"],
    "Footpath / Sidewalk / Zebra Crossing / Foot Overbridge / Subway": ["T5"],
    "Smart Bike / Smart Cycle Byke / E Scotter Location": ["T5"],
    "EV Charging Locations": ["T5"],
    "ROAD CENTER LINE": ["T5"],
    "ASI Protected Boundaries / ASI Monuments": ["T1", "T3"],
    "Ridge / Reserved Forest": ["T1", "T3"],
    "Flood Plain / O Zone": ["T1", "T3"],
    "Water Logging Location": ["T1", "T4"],
    "25k Grid / 50k Grid / ULB Grid": [ALL],
    "MCD WARD BOUNDARY": [ROLL],
    "District Boundary": [ROLL],
    "Building Unit Revenue": ["T1", "T4", "T9"],
}

UC3_FEEDS = {
    "Buildup2011 / Buildup2015 / Buildup2025": ["D1", "D2", "D3", "D4", "D7", "D8", "D9"],
    "Buildup index": ["D1", "D4"],
    "Population Growth between 2001-2011": ["D1", "D4"],
    "ULB Boundary Category": [ROLL],
    "Building": ["D1", "D6", "D7"],
    "Occupied / Under Construction / Vacant Area / Ruins": ["D1", "D4", "D11"],
    "Apartment / Bunglow / Individual House / Jugghi / Mixed Use ...": [ACT],
    "Plot <locality>": ["D1", "D6", "D7", "D8"],
    "Updated Massavi Khasra": [ACT],
    "DDA Nazul Land (Land_Record)": ["D1", "D8", "D11"],
    "Delhi Govt. Land": ["D1", "D8", "D11"],
    "Vacant Land / Openland / CultivationArea": ["D1", "D8", "D11"],
    "Allotment": ["D1", "D8", "D11"],
    "UNAUTHORISED COLONY BOUNDARY / SLUM BOUNDARY": ["D1", "D4", ACT],
    "village Habitation Laldora": [ACT],
    "ROAD CENTER LINE": ["D1", "D8", "D9"],
    "Water Pipeline / Sewer Pipe Line": ["D1", "D8", "D9"],
    "SCHOOLS / HEALTH CENTRE / GOVERNMENT HOSPITAL / AAM ADMI MOHALLA CLINIC / CLINIC / ANGANWADI CENTER / COMMUNITY CENTRE / FIRE STATION / POLICE STATION / POST OFFICE / SPORT COMPLEX / NIGHT SHELTER / EWS HOUSING COMPLEX": ["D1", "D9", "D10"],
    "Schools / Double Shift Schools / Demised Vacant Plots / University / Delhi Govt ITI / DSEU Institute Details": ["D10", ACT],
    "Ridge / Reserved Forest": ["D1", "D8", "D12"],
    "ASI Protected Boundaries": ["D1", "D8", "D12"],
    "O Zone Boundary / Flood Plain": ["D1", "D8", "D12"],
    "Seismic Boundary": ["D12"],
    "25k Grid / 50k Grid / ULB Grid": [ALL],
    "MCD WARD BOUNDARY": [ROLL],
    "District Boundary": [ROLL],
    "Building Unit Revenue": ["D1", "D5", "D7", "D9", "D10"],
}

UC5_ACTIONS = ("Mixed-use TOD scheme on vacant / public land; in-situ slum redevelopment; land pooling of old plots; FAR uplift with "
               "inclusionary housing; water reservoir, sewer, treatment plant, transformer and storm-drain upgrades; feeder bus, "
               "auto / e-rickshaw bay, footpaths, safe crossings, park-and-ride, EV hub")
UC3_ACTIONS = ("Land pooling (Khasra ownership); regularise and upgrade unauthorised colonies; plan urban village (Lal Dora) densification; "
               "widen or add roads; extend water and sewer lines; put schools / clinics on demised vacant plots; cap density in high "
               "seismic zones; protect Ridge, floodplain and ASI areas")


def write_title(ws, text, sub):
    ws["A1"], ws["A1"].font = text, Font(bold=True, size=15, color=NAVY)
    ws["A2"], ws["A2"].font = sub, Font(italic=True, color="62717F")


def header(ws, row, values, height=30):
    for c, v in enumerate(values, 1):
        cell = ws.cell(row=row, column=c, value=v)
        cell.fill, cell.font, cell.alignment = HDR_FILL, HDR_FONT, MID
    ws.row_dimensions[row].height = height


def widths(ws, ws_widths):
    for i, w in enumerate(ws_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def results_sheet(wb, name, uc_label, status, results, feeds, actions):
    ws = wb.create_sheet(name)
    write_title(ws, f"{uc_label}: result layers on the 500 m grid", status)
    header(ws, 4, ["Code", "Map shows", "Legend", "", "What it shows", "Type", "Unit / range", "How it is calculated", "Comes from (PMGS layers)"])
    ws.merge_cells("C4:D4")
    for code, nm, what, typ, unit, how, pal in results:
        src = DERIVED.get(code) or "\n".join(lay for lay, f in feeds.items() if code in f)
        ws.append([code, nm, "", "", what, typ, unit, how, src])
        r = ws.max_row
        cols = pal if len(pal) > 2 else pal
        if len(cols) == 2:
            ws.cell(row=r, column=3).fill = PatternFill("solid", fgColor=cols[0])
            ws.cell(row=r, column=4).fill = PatternFill("solid", fgColor=cols[1])
        else:
            ws.cell(row=r, column=3).fill = PatternFill("solid", fgColor=cols[0])
            ws.cell(row=r, column=4).fill = PatternFill("solid", fgColor=cols[2])
        for c in range(1, 10):
            cell = ws.cell(row=r, column=c)
            cell.border = LINE
            if c not in (3, 4):
                cell.alignment = WRAP
        ws.cell(row=r, column=2).font = Font(bold=True, size=12, color=NAVY)
        ws.cell(row=r, column=1).font = Font(bold=True, color="62717F")
    ws.append([])
    ws.append(["", "Click a square", "", "", "Score gauge, the parts behind each score, and suggested actions:", "", "", actions])
    r = ws.max_row
    ws.cell(row=r, column=2).font = Font(bold=True, color=NAVY)
    ws.merge_cells(start_row=r, start_column=8, end_row=r, end_column=9)
    for c in (5, 8):
        ws.cell(row=r, column=c).alignment = WRAP
    ws.row_dimensions[r].height = 60
    ws.append(["", "Roll-up", "", "", "Every result is also summed or averaged to ward and district, and to each station area (UC5).", "", "", ""])
    ws.cell(row=ws.max_row, column=2).font = Font(bold=True, color=NAVY)
    ws.append(["", "Legend", "", "", "Two colours = low to high. Class layers use one colour per class (first and third shown).", "", "", ""])
    ws.cell(row=ws.max_row, column=2).font = Font(bold=True, color=NAVY)
    widths(ws, [6, 22, 4, 4, 34, 8, 22, 70, 46])
    ws.freeze_panes = "C5"


def inputs_sheet(wb, name, uc, uc_label, results, feeds):
    ws = wb.create_sheet(name)
    write_title(ws, f"{uc_label}: PMGS layers and attributes needed",
                "Primary: result cannot be made without it. Support: refines it. Constraint: no-build or limits. Context: boundaries.")
    header(ws, 4, ["Role", "Department", "PMGS layer", "Attributes needed", "Gives (per grid square)", "Feeds result layers"])
    nm = {c: n for c, n, *_ in results}
    for e in sorted(USE_CASES[uc]["layers"], key=lambda e: ROLE_RANK[e[5]]):
        theme, dep, tab, layer, geom, role, attrs, ind = e
        f = feeds[layer]
        out = []
        for c in f:
            out.append({ALL: "Base for all results", ROLL: "Ward / district roll-up", ACT: "Suggested actions"}.get(c, f"{c} {nm.get(c, '')}"))
        ws.append([role, dep, layer.replace(" / ", "\n"), ", ".join(a.split("|")[0] for a in attrs), ind, "\n".join(out)])
        r = ws.max_row
        fill, fc = ROLE_COL[role]
        ws.cell(row=r, column=1).fill, ws.cell(row=r, column=1).font = PatternFill("solid", fgColor=fill), Font(bold=True, color=fc)
        for c in range(1, 7):
            ws.cell(row=r, column=c).border = LINE
            ws.cell(row=r, column=c).alignment = WRAP if c > 1 else MID
    gaps = USE_CASES[uc]["gaps"]
    if gaps:
        ws.append([])
        ws.append(["", "Needed but not in the PMGS list"])
        ws.cell(row=ws.max_row, column=2).font = Font(bold=True, color="C0392B")
        for g in gaps:
            ws.append(["", g])
    widths(ws, [11, 22, 40, 44, 36, 34])
    ws.freeze_panes = "A5"


def matrix_sheet(wb, name, uc, uc_label, results, feeds):
    ws = wb.create_sheet(name)
    write_title(ws, f"{uc_label}: input layer x result layer", "A dot means the layer is used to make that result layer.")
    codes = [c for c, *_ in results]
    header(ws, 4, ["Role", "PMGS layer"] + [f"{c}\n{n}" for c, n, *_ in results] + ["Actions"], 58)
    for e in sorted(USE_CASES[uc]["layers"], key=lambda e: ROLE_RANK[e[5]]):
        layer, role = e[3], e[5]
        f = feeds[layer]
        short = layer if len(layer) < 60 else layer[:57] + "..."
        ws.append([role, short] + [("●" if (c in f or ALL in f) else "") for c in codes] + ["●" if ACT in f else ""])
        r = ws.max_row
        fill, fc = ROLE_COL[role]
        ws.cell(row=r, column=1).fill, ws.cell(row=r, column=1).font = PatternFill("solid", fgColor=fill), Font(bold=True, color=fc)
        for c in range(1, len(codes) + 4):
            ws.cell(row=r, column=c).border = LINE
            if c > 2:
                ws.cell(row=r, column=c).alignment = MID
                ws.cell(row=r, column=c).font = Font(color=NAVY, bold=True)
        if ROLL in f or ALL in f:
            for c in range(1, len(codes) + 4):
                if c > 1:
                    ws.cell(row=r, column=c).fill = BAND
    ws.append([])
    ws.append(["", "Layers used"] + [f"=COUNTIF({get_column_letter(3 + i)}5:{get_column_letter(3 + i)}{ws.max_row - 1},\"●\")"
                                     for i in range(len(codes))])
    for c in range(2, len(codes) + 3):
        ws.cell(row=ws.max_row, column=c).font = Font(bold=True)
        ws.cell(row=ws.max_row, column=c).alignment = MID
    widths(ws, [11, 46] + [12] * len(codes) + [9])
    ws.freeze_panes = "C5"


def main():
    for uc, feeds in (("UC3", UC3_FEEDS), ("UC5", UC5_FEEDS)):
        missing = [e[3] for e in USE_CASES[uc]["layers"] if e[3] not in feeds]
        assert not missing, f"{uc} layers without a feed: {missing}"

    wb = Workbook()
    ws = wb.active
    ws.title = "Read me"
    write_title(ws, "UC3 and UC5: from PMGS layers to grid result layers",
                "Each use case has three sheets: Results (what the map shows), Inputs (layers and attributes), Matrix (which input makes which result).")
    header(ws, 4, ["Use case", "Question", "Status", "PMGS layers", "Result layers on map"])
    for uc, res, st in (("UC3", UC3_RESULTS, "Proposed design (not yet built)"), ("UC5", UC5_RESULTS, "Built in the demo dashboard")):
        d = USE_CASES[uc]
        ws.append([f"{uc} {d['name']}", d["question"], st, len(d["layers"]), "\n".join(f"{c}  {n}" for c, n, *_ in res)])
        r = ws.max_row
        for c in range(1, 6):
            ws.cell(row=r, column=c).alignment, ws.cell(row=r, column=c).border = WRAP, LINE
        ws.cell(row=r, column=3).font = Font(bold=True, color="1A9850" if uc == "UC5" else "B35806")
    ws.append([])
    notes = [
        "All results are on the 500 m National Spatial Grid. Scores run 0 to 100.",
        "Score = weighted sum of parts, each part first put on a 0 to 1 scale across Delhi (2nd to 98th percentile). Weights shown are starting values and can be changed.",
        "If a part's data is missing, that part is dropped and the other weights are rescaled to 100%.",
        "UC5 formulas are as built in the demo. UC3 formulas are the proposed design and follow the same method.",
        "Permissible FAR for UC3 Saturation needs the MPD-2041 zoning layer (not in the PMGS list); until then a default by plot land use is used.",
    ]
    for t in notes:
        ws.append(["", t])
        ws.merge_cells(start_row=ws.max_row, start_column=2, end_row=ws.max_row, end_column=5)
        ws.cell(row=ws.max_row, column=2).alignment = WRAP
        ws.row_dimensions[ws.max_row].height = 30
    widths(ws, [30, 60, 22, 11, 34])

    results_sheet(wb, "UC5 Results", "UC5 TOD and Metro", "Built in the demo dashboard: these are the layers under 'Map shows'.",
                  UC5_RESULTS, UC5_FEEDS, UC5_ACTIONS)
    inputs_sheet(wb, "UC5 Inputs", "UC5", "UC5 TOD and Metro", UC5_RESULTS, UC5_FEEDS)
    matrix_sheet(wb, "UC5 Matrix", "UC5", "UC5 TOD and Metro", UC5_RESULTS, UC5_FEEDS)
    results_sheet(wb, "UC3 Results", "UC3 Built-up Density and Development Potential",
                  "Proposed design: same 500 m grid, same scoring method as UC5.", UC3_RESULTS, UC3_FEEDS, UC3_ACTIONS)
    inputs_sheet(wb, "UC3 Inputs", "UC3", "UC3 Built-up Density and Development Potential", UC3_RESULTS, UC3_FEEDS)
    matrix_sheet(wb, "UC3 Matrix", "UC3", "UC3 Built-up Density and Development Potential", UC3_RESULTS, UC3_FEEDS)

    for s in wb.worksheets:
        s.page_setup.orientation = "landscape"
        s.page_setup.fitToWidth, s.page_setup.fitToHeight = 1, 0
        s.sheet_properties.pageSetUpPr.fitToPage = True
    wb.save(OUT)
    print(f"[OK] {OUT}")


if __name__ == "__main__":
    main()
