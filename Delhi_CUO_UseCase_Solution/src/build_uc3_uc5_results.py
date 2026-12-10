"""
Builds docs/UC3_UC5_Layers_to_Results.xlsx: one simple sheet.
Per use case: grid image layer <- PMGS vector layers and attributes; the final image it feeds, with weight;
and the answer the final image gives.
"""
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "UC3_UC5_Layers_to_Results.xlsx")

NAVY = "0F3B5F"
WRAP = Alignment(wrap_text=True, vertical="center")
MID = Alignment(horizontal="center", vertical="center", wrap_text=True)
THIN = Side(style="thin", color="C9D3DD")
BOX = Border(top=THIN, bottom=THIN, left=THIN, right=THIN)
UC_FILL = {"UC5": "0F3B5F", "UC3": "7A3E00"}
FINAL_FILL = {"UC5": "DCEBFA", "UC3": "FDEBD3"}
ANSWER_FILL = "E8F5E9"
NOBUILD = "x 0 to 1"   # multiplier, not a weight

# (final image, answer, [(grid image layer, weight, [(PMGS vector layer, attributes)])])
UC5 = ("UC5  TOD and Metro Influence Zones", [
    ("Development potential\n(score 0-100)", "Where around metro stations there is most room to develop or redevelop", [
        ("Free land (ha)", 0.30, [("Vacant Land, Openland (Land Use Land Cover)", "area_sqm"),
                                  ("DDA Nazul Land", "area_sqm, status"),
                                  ("Delhi Govt. Land", "area_sqm"),
                                  ("Government Waste Land", "area_ha")]),
        ("Room to build (4.0 - present FAR)", 0.25, [("Building (Revenue)", "footprint_sqm, floors"),
                                                      ("Plot <locality> (Revenue)", "plot_area_sqm")]),
        ("Old / weak buildings (%)", 0.20, [("Building (Revenue)", "construction_year, structural_condition")]),
        ("Slum / unauthorised colony share", 0.15, [("Slum Boundary, Unauthorised Colony Boundary", "population, regularised")]),
        ("Station importance", 0.10, [("Metro Station", "daily_ridership, interchange"),
                                      ("RRTS Station", "station_name, corridor")]),
        ("No-build mask", NOBUILD, [("ASI Monuments, ASI Protected Boundaries", "zone"),
                                    ("Ridge, Reserved Forest", "forest_type"),
                                    ("Flood Plain, O Zone", "zone")]),
    ]),
    ("Infra readiness\n(score 0-100)", "Where water, sewer, power and drains can take more people today", [
        ("Water supply (lpcd)", 0.30, [("Underground Reservoir, Overhead Tank", "supply_lpcd, capacity_ml"),
                                       ("Water Pipeline", "length (coverage)"),
                                       ("Building Unit Revenue", "population_est")]),
        ("Sewer coverage (%)", 0.25, [("Sewer Pipe Line", "dia_mm, length")]),
        ("Treatment plant spare capacity", 0.15, [("STP", "spare_capacity_mld")]),
        ("Power spare capacity", 0.15, [("Distribution Transformer, Sub Station", "capacity_kva, peak_load_pct")]),
        ("Drainage condition", 0.15, [("Water Logging Location", "frequency_per_yr"),
                                      ("All agency Storm Drains", "design_capacity_cumecs, silt_pct")]),
    ]),
    ("Connectivity gap\n(score 0-100, high = bigger gap)", "What is missing for the last mile to the station", [
        ("Bus stops within 500 m", 0.25, [("Bus Stop, Bus Shelter, Bus Terminal", "routes")]),
        ("Footpath km per km2", 0.25, [("Footpath, Sidewalk", "width_m, condition, length")]),
        ("Parking, EV chargers, bike docks within 800 m", 0.20, [("Vehicle Parking Area", "capacity"),
                                                                 ("EV Charging Locations", "chargers"),
                                                                 ("Smart Bike, E Scooter Location", "docks")]),
        ("Auto / taxi stands within 800 m", 0.15, [("Taxi Auto Stand", "capacity")]),
        ("Safe road crossings", 0.15, [("Zebra Crossing, Foot Overbridge, Subway", "condition")]),
    ]),
    ("TOD class\n(FINAL ANSWER MAP)",
     "Which squares near metro are:\nA  Ready for TOD redevelopment\nB  High potential, build infra first\nC  Infill / densify\n"
     "D  Saturated, improve access only\nConstrained  No-build\n+ extra floor area possible (lakh m2) and the connectivity works needed", [
        ("Influence zone (500 m / 800 m / 2 km)", "Mask", [("Metro Station and Metro Route, RRTS Station", "station location, status")]),
        ("Development potential", "Rule", [("(final image above)", "")]),
        ("Infra readiness", "Rule", [("(final image above)", "")]),
        ("No-build mask", "Rule", [("(as above)", "")]),
        ("Connectivity gap", "Actions", [("(final image above)", "")]),
    ]),
])

UC3 = ("UC3  Built-up Density and Development Potential", [
    ("Growth pressure\n(score 0-100)", "Where Delhi is building up fastest", [
        ("Built-up growth 2011 to 2025 (% per year)", 0.35, [("Buildup2011, Buildup2015, Buildup2025 (Urban Sprawl Analysis)", "builtup_pct")]),
        ("Population growth 2001 to 2011", 0.20, [("Population Growth between 2001-2011", "pop_2001, pop_2011, growth_pct")]),
        ("Active construction share", 0.20, [("Under Construction, Vacant Area, Ruins (Revenue)", "status")]),
        ("Unplanned growth share", 0.15, [("Unauthorised Colony Boundary, Slum Boundary", "population, regularised")]),
        ("Built-up intensity", 0.10, [("Buildup index", "ndbi")]),
    ]),
    ("Saturation\n(score 0-100)", "Which areas are already full", [
        ("Built-up share 2025 (%)", 0.30, [("Buildup2025", "builtup_pct")]),
        ("Ground coverage (%)", 0.25, [("Building (Revenue)", "footprint_sqm"), ("Plot <locality>", "plot_area_sqm")]),
        ("FAR used vs allowed", 0.25, [("Building (Revenue)", "footprint_sqm, floors"),
                                       ("Plot <locality>", "plot_area_sqm, land_use")]),
        ("Population density (persons / ha)", 0.20, [("Building Unit Revenue", "population_est, households")]),
    ]),
    ("Development potential\n(score 0-100)", "Where new development can go", [
        ("Developable land (ha)", 0.35, [("Vacant Land, Openland, Cultivation Area (Land Use Land Cover)", "area_sqm"),
                                         ("DDA Nazul Land", "area_sqm, status"),
                                         ("Delhi Govt. Land", "dept, area_sqm"),
                                         ("Allotment (GLIS) - subtracted", "allottee, allot_year")]),
        ("Low built-up share", 0.20, [("Buildup2025", "builtup_pct")]),
        ("Road access", 0.20, [("Road Center Line", "row_m, hierarchy")]),
        ("Water and sewer nearby", 0.15, [("Water Pipeline, Sewer Pipe Line", "dia_mm")]),
        ("Large plots", 0.10, [("Plot <locality>", "plot_area_sqm")]),
        ("No-build mask", NOBUILD, [("Ridge, Reserved Forest", "forest_type"),
                                    ("ASI Protected Boundaries", "zone"),
                                    ("O Zone Boundary, Flood Plain", "zone"),
                                    ("Seismic Boundary (note only)", "seismic_zone")]),
    ]),
    ("Infra deficit\n(score 0-100, high = bigger gap)", "Where roads, pipes and facilities lag behind buildings", [
        ("Road gap (road length vs built-up)", 0.30, [("Road Center Line", "row_m, hierarchy"), ("Buildup2025", "builtup_pct")]),
        ("Water pipe gap", 0.25, [("Water Pipeline", "dia_mm, length")]),
        ("Sewer gap", 0.25, [("Sewer Pipe Line", "dia_mm, length")]),
        ("Social facility gap", 0.20, [("Schools, Health Centre, Hospital, Mohalla Clinic, Anganwadi, Community Centre, Fire, Police",
                                        "facility_type, capacity"),
                                       ("Schools, Double Shift Schools (Education)", "enrolment, shift"),
                                       ("Building Unit Revenue", "population_est")]),
    ]),
    ("Development status\n(FINAL ANSWER MAP)",
     "What each square needs:\nSaturated  Upgrade infra, no more density\nRapid growth - infra lagging  Roads, pipes, facilities first\n"
     "Rapid growth  Plan ahead\nUnderdeveloped  Land pooling / new schemes\nStable  Routine upkeep\nConstrained  Protect", [
        ("Growth pressure", "Rule", [("(final image above)", "")]),
        ("Saturation", "Rule", [("(final image above)", "")]),
        ("Development potential", "Rule", [("(final image above)", "")]),
        ("Infra deficit", "Rule", [("(final image above)", "")]),
        ("No-build mask", "Rule", [("(as above)", "")]),
    ]),
])

RULES = {
    "UC5": "Rule: Constrained if no-build mask < 0.3;  A if Development potential >= 55 and Infra readiness >= 60;  "
           "B if Development potential >= 55;  C if >= 40;  else D.  Only squares inside the 2 km influence zone.",
    "UC3": "Rule: Constrained if no-build mask < 0.3;  Saturated if Saturation >= 70;  Rapid growth - infra lagging if Growth pressure >= 60 "
           "and Infra deficit >= 60;  Rapid growth if Growth pressure >= 60;  Underdeveloped if Development potential >= 55;  else Stable.",
}
STATUS = {"UC5": "Built in the demo dashboard", "UC3": "Proposed (same method as UC5)"}


def lines_of(text, width):
    return sum(max(1, -(-len(t) // width)) for t in str(text).split("\n"))


def main():
    wb = Workbook()
    ws = wb.active
    ws.title = "UC3 & UC5"
    ws["A1"], ws["A1"].font = "UC3 and UC5: grid image layers, the data behind them, and the final answer map", Font(bold=True, size=15, color=NAVY)
    ws["A2"] = ("Every image is on the 500 m grid (25k Grid / ULB Grid: grid_id). Each grid image is scaled 0 to 1 across Delhi, multiplied by its "
                "weight and added up to make the final image. Weights are suggested starting values; if a layer's data is missing, drop it and the "
                "other weights rescale to 100%.")
    ws["A2"].font, ws["A2"].alignment = Font(italic=True, color="62717F"), WRAP
    ws.merge_cells("A2:G2")
    ws.row_dimensions[2].height = 32

    row = 4
    for key, (title, groups) in (("UC5", UC5), ("UC3", UC3)):
        ws.cell(row=row, column=1, value=f"{title}   ({STATUS[key]})").font = Font(bold=True, size=13, color="FFFFFF")
        for c in range(1, 8):
            ws.cell(row=row, column=c).fill = PatternFill("solid", fgColor=UC_FILL[key])
        ws.row_dimensions[row].height = 24
        row += 1
        for c, h in enumerate(["#", "Grid image layer", "Made from: PMGS vector layer", "Attributes used", "Weight", "Final image", "Answer from final image"], 1):
            cell = ws.cell(row=row, column=c, value=h)
            cell.font, cell.alignment, cell.border = Font(bold=True, color=NAVY), MID, BOX
            cell.fill = PatternFill("solid", fgColor="EEF2F6")
        row += 1
        n = 0
        for final, answer, comps in groups:
            g0 = row
            is_final_answer = "FINAL ANSWER" in final
            for name, w, srcs in comps:
                n += 1
                ws.cell(row=row, column=1, value=n)
                ws.cell(row=row, column=2, value=name).font = Font(bold=True)
                ws.cell(row=row, column=3, value="\n".join(s for s, _ in srcs))
                ws.cell(row=row, column=4, value="\n".join(a for _, a in srcs))
                wc = ws.cell(row=row, column=5, value=w)
                if isinstance(w, float):
                    wc.number_format = "0%"
                    wc.font = Font(bold=True, color=NAVY, size=12)
                else:
                    wc.font = Font(italic=True, color="7F8C8D")
                lines = max(lines_of(name, 32), sum(lines_of(x, 50) for x, _ in srcs), sum(lines_of(y, 32) for _, y in srcs))
                ws.row_dimensions[row].height = max(18, 15 * lines)
                for c in range(1, 8):
                    ws.cell(row=row, column=c).border = BOX
                    ws.cell(row=row, column=c).alignment = MID if c in (1, 5) else WRAP
                row += 1
            need = 15 * lines_of(answer, 44) + 6
            have = sum(ws.row_dimensions[r].height for r in range(g0, row))
            if need > have:
                for r in range(g0, row):
                    ws.row_dimensions[r].height += (need - have) / (row - g0)
            ws.merge_cells(start_row=g0, start_column=6, end_row=row - 1, end_column=6)
            ws.merge_cells(start_row=g0, start_column=7, end_row=row - 1, end_column=7)
            f = ws.cell(row=g0, column=6, value=final)
            f.font = Font(bold=True, size=12, color=NAVY if not is_final_answer else "FFFFFF")
            f.fill = PatternFill("solid", fgColor=FINAL_FILL[key] if not is_final_answer else UC_FILL[key])
            f.alignment = MID
            a = ws.cell(row=g0, column=7, value=answer)
            a.fill, a.alignment = PatternFill("solid", fgColor=ANSWER_FILL), WRAP
            a.font = Font(bold=is_final_answer)
            if not is_final_answer:
                ws.append([])
                tot = ws.cell(row=row, column=5, value=f"=SUM(E{g0}:E{row - 1})")
                tot.number_format, tot.font, tot.alignment = "0%", Font(bold=True), MID
                ws.cell(row=row, column=4, value="Total weight").alignment = Alignment(horizontal="right")
                ws.cell(row=row, column=4).font = Font(italic=True, color="62717F")
                row += 1
        ws.cell(row=row, column=2, value=RULES[key]).font = Font(bold=True, color=UC_FILL[key])
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=7)
        ws.cell(row=row, column=2).alignment = WRAP
        ws.row_dimensions[row].height = 32
        row += 3

    for col, w in zip("ABCDEFG", [5, 34, 52, 34, 10, 24, 46]):
        ws.column_dimensions[col].width = w
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    wb.save(OUT)
    print(f"[OK] {OUT}")


if __name__ == "__main__":
    main()
