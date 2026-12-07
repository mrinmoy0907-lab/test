"""
Builds docs/Pilot_10Day_Plan.xlsx: effort, 10-day plan, prerequisites,
server sizing and the data checklist for the 3 pilot use cases.
"""
import os
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

sys.path.insert(0, os.path.dirname(__file__))
from mapping_spec import USE_CASES, ROLE_RANK  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "Pilot_10Day_Plan.xlsx")

NAVY = "0F3B5F"
HDR_FILL, HDR_FONT = PatternFill("solid", fgColor=NAVY), Font(color="FFFFFF", bold=True)
TOT_FILL = PatternFill("solid", fgColor="EEF2F6")
LINE = Border(bottom=Side(style="thin", color="DDE3EA"))
WRAP = Alignment(wrap_text=True, vertical="top")
OWNER_FILL = {"Dev team": "DCEBFA", "Client IT": "FFF2CC", "Client / Departments": "FDE2E4"}
PILOT = ["UC1", "UC5", "UC6"]
UC_NAME = {"UC1": "River & Watershed", "UC5": "Metro (TOD)", "UC6": "Utilities (Water, Sewer, Storm)"}


def sheet(wb, name, title, sub, head, rows, widths, first=False):
    ws = wb.active if first else wb.create_sheet(name)
    ws.title = name
    ws["A1"], ws["A1"].font = title, Font(bold=True, size=15, color=NAVY)
    ws["A2"], ws["A2"].font = sub, Font(italic=True, color="62717F")
    for c, v in enumerate(head, 1):
        cell = ws.cell(row=4, column=c, value=v)
        cell.fill, cell.font, cell.alignment = HDR_FILL, HDR_FONT, Alignment(vertical="center", wrap_text=True)
    ws.row_dimensions[4].height = 22
    for r in rows:
        ws.append(list(r))
        for c in range(1, len(head) + 1):
            ws.cell(row=ws.max_row, column=c).alignment = WRAP
            ws.cell(row=ws.max_row, column=c).border = LINE
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A5"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    return ws


def bold_row(ws, r, n):
    for c in range(1, n + 1):
        ws.cell(row=r, column=c).font = Font(bold=True)
        ws.cell(row=r, column=c).fill = TOT_FILL


def colour_owner(ws, col):
    for r in range(5, ws.max_row + 1):
        cell = ws.cell(row=r, column=col)
        if cell.value in OWNER_FILL:
            cell.fill = PatternFill("solid", fgColor=OWNER_FILL[cell.value])
            cell.font = Font(bold=True, color="333333")


def main():
    wb = Workbook()

    # ---------------- 1. Effort ----------------
    effort = [
        ("Server setup: Ubuntu, Python environment, Nginx web server, password protection", 8, "Day 1"),
        ("Load real PMGS layers, link column names to the code's config, bring every layer onto the 500 m grid", 16, "Day 2-3"),
        ("Run River & Watershed on real data and check results", 16, "Day 4-5"),
        ("Run Metro (TOD) on real data and check results", 8, "Day 6"),
        ("Run Utilities on real data and check results", 8, "Day 7"),
        ("Adjust weights and ratios for data that is missing; calibrate thresholds", 8, "Day 8"),
        ("Refresh dashboard with real results, deploy on server, testing", 8, "Day 9"),
        ("Walkthrough with departments, fixes, 2-page user guide", 8, "Day 10"),
    ]
    ws = sheet(wb, "Effort", "Delhi CUO pilot: development effort",
               "1 developer x 10 working days x 8 hours. Layer/attribute matching is already done before Day 1.",
               ["Work", "Man-hours", "When"], effort, [86, 12, 12], first=True)
    ws.append(["Total", "=SUM(B5:B%d)" % ws.max_row, "10 days"])
    bold_row(ws, ws.max_row, 3)
    ws.append(["Buffer", 0, ""])
    ws.append(["If data problems appear, scope is trimmed (fewer layers or a use case moves to phase 2) rather than days added.", "", ""])
    ws.merge_cells(start_row=ws.max_row, start_column=1, end_row=ws.max_row, end_column=3)
    ws.cell(row=ws.max_row, column=1).font = Font(italic=True, color="62717F")
    for r in range(5, ws.max_row + 1):
        ws.cell(row=r, column=2).alignment = Alignment(horizontal="center", vertical="top")

    # ---------------- 2. 10-day plan ----------------
    plan = [
        ("Day 1", "Server setup",
         "Install Ubuntu packages, Python 3.11 virtual environment and libraries (GeoPandas, Shapely, Rasterio, openpyxl). "
         "Install Nginx, set password protection and HTTPS (if certificate is given). Copy solution code, run it once on simulated data to confirm the server works.",
         "Server running the demo; login page works", 8),
        ("Day 2", "Load real layers (1)",
         "Copy the received PMGS files to the server. Check coordinate system and convert to UTM 43N where needed. "
         "Fill the column-name config (PMGS attribute name -> name used in the code) from the matching sheet.",
         "All received layers open correctly; config file filled", 8),
        ("Day 3", "Load real layers (2)",
         "Run the grid step: summarise every layer onto the 500 m grid (counts, lengths, areas, sums per square). "
         "Produce a data check report: layers loaded, empty attributes, squares with no data.",
         "Grid table with real values; data check report", 8),
        ("Day 4", "River & Watershed (1)",
         "Run sewage load, treatment plant overload and river pollution steps on real data. Compare plant inflows and capacities with DJB figures.",
         "Pollution and plant overload maps", 8),
        ("Day 5", "River & Watershed (2)",
         "Run flood risk and recharge potential. Check flood squares against known water-logging spots and past flood areas.",
         "Flood risk and recharge maps", 8),
        ("Day 6", "Metro (TOD)",
         "Build 500 m / 800 m / 2 km walking zones from real station locations. Run Potential, Readiness, Access gap and the no-build check (ASI, Ridge, floodplain).",
         "Station-area classes A/B/C/D and no-build areas", 8),
        ("Day 7", "Utilities",
         "Run water supply per person, reservoir shortfall, sewer gap and drainage gap on real network data.",
         "Water, sewer and drainage gap maps", 8),
        ("Day 8", "Adjust and calibrate",
         "For every score part whose data is missing: drop it (weights rescale to 100%) or replace with an agreed ratio. "
         "Tune class thresholds so the results match ground knowledge. Record every change in a short change note.",
         "Final weights and thresholds; change note", 8),
        ("Day 9", "Dashboard and deploy",
         "Regenerate dashboard data files, publish on the server, test on Chrome/Edge from client network, fix display issues.",
         "Dashboard live on server", 8),
        ("Day 10", "Walkthrough and handover",
         "Show results to department nodal officers, note corrections and fix small ones the same day. Write 2-page user guide (how to open, read and refresh).",
         "Pilot handed over; user guide; list of open points", 8),
    ]
    ws = sheet(wb, "10-day plan", "10-day plan: what the dev team does each day",
               "One developer, 8 hours a day.",
               ["Day", "Task", "Dev team work (in detail)", "Output at end of day", "Hours"], plan, [9, 22, 80, 34, 8])
    ws.append(["", "Total", "", "", "=SUM(E5:E%d)" % ws.max_row])
    bold_row(ws, ws.max_row, 5)

    # ---------------- 3. Prerequisites ----------------
    pre = [
        ("Data", "Matching sheet complete: which PMGS layers and attributes are available, with their actual column names", "Client / Departments", "Before Day 1"),
        ("Data", "PMGS layers for the 3 use cases (see 'Data checklist' sheet) as Shapefile, GeoPackage, GeoJSON or File Geodatabase; not PDF or scanned maps", "Client / Departments", "Before Day 2"),
        ("Data", "Coordinate system stated for each layer (WGS84 / EPSG:4326 or UTM 43N / EPSG:32643 preferred)", "Client / Departments", "Before Day 2"),
        ("Data", "Population per ward or per block (Census 2011 or latest projection)", "Client / Departments", "Before Day 2"),
        ("Data", "Ward and district boundaries; 500 m National Spatial Grid for Delhi (dev team can generate the grid if not given)", "Client / Departments", "Before Day 2"),
        ("Data", "Permission / NDA to use the data on the pilot server", "Client / Departments", "Before Day 1"),
        ("Server", "Server or VM as per 'Server sizing' sheet, with Ubuntu 22.04 LTS installed", "Client IT", "Before Day 1"),
        ("Server", "Admin (sudo) access for the developer; remote access by VPN / SSH if work is off-site", "Client IT", "Before Day 1"),
        ("Server", "Internet on the server for installing software on Day 1 (or an approved offline package mirror)", "Client IT", "Day 1"),
        ("Server", "Port 443 (HTTPS) open on the office network; an IP or internal domain name; SSL certificate if HTTPS is required", "Client IT", "Before Day 9"),
        ("People", "One nodal officer each from DJB, I&FC, PWD, DDA, Transport and Power to answer data queries within 1 working day", "Client / Departments", "Day 1 to 10"),
        ("People", "Nodal officers available for a 2-hour walkthrough", "Client / Departments", "Day 10"),
        ("People", "One person who can approve changes to weights and ratios", "Client / Departments", "Day 8"),
        ("Dev team", "1 GIS / Python developer, full time for 10 working days", "Dev team", "Day 1 to 10"),
        ("Dev team", "Solution code and mapping Excel (already built)", "Dev team", "Before Day 1"),
    ]
    ws = sheet(wb, "Prerequisites", "Prerequisites before the 10 days start",
               "If an item marked 'Before Day 1' or 'Before Day 2' is late, the plan slips by the same number of days.",
               ["Area", "What is needed", "Provided by", "Needed by"], pre, [12, 92, 22, 16])
    colour_owner(ws, 3)

    # ---------------- 4. Server sizing ----------------
    size = [
        ("CPU", "8 cores", "4 cores", "Grid and scoring steps use all cores; 4 cores roughly doubles run time"),
        ("RAM", "32 GB", "16 GB", "16 GB works if large layers such as building footprints are loaded zone by zone"),
        ("Disk", "1 TB SSD", "500 GB SSD", "Vector data for 3 use cases is usually under 50 GB; rest is working space and raw files"),
        ("Backup", "2 TB external disk or NAS", "1 TB", "Daily copy of data and results"),
        ("GPU", "Not needed", "Not needed", ""),
        ("Operating system", "Ubuntu 22.04 LTS", "Ubuntu 22.04 LTS", "A VM on State Data Centre / MeghRaj or a high-end desktop both work"),
        ("Users at the same time", "Up to 20", "Up to 10", "Dashboard is static files served by Nginx, so load is light"),
        ("Full Delhi re-run time", "About 15 to 30 minutes", "About 1 hour", "Depends on real data size"),
    ]
    ws = sheet(wb, "Server sizing", "Tentative server sizing for the pilot",
               "One machine or VM. File-based setup: no database server is needed for the pilot.",
               ["Item", "Recommended", "Minimum", "Note"], size, [24, 26, 20, 70])
    ws.append([])
    ws.append(["Software (all open source)"])
    ws.cell(row=ws.max_row, column=1).font = Font(bold=True, color=NAVY)
    for item, use in [("Python 3.11", "Runs the analysis"),
                      ("GeoPandas, Shapely, Rasterio, NumPy, pandas", "Spatial processing and scoring"),
                      ("Nginx", "Serves the dashboard; password protection and HTTPS"),
                      ("Chrome or Edge", "Users open the dashboard; nothing to install on user PCs")]:
        ws.append([item, use])
        ws.merge_cells(start_row=ws.max_row, start_column=2, end_row=ws.max_row, end_column=4)

    # ---------------- 5. Data checklist ----------------
    rows = []
    for uc in PILOT:
        for e in sorted(USE_CASES[uc]["layers"], key=lambda e: ROLE_RANK[e[5]]):
            theme, dep, tab, layer, geom, role, attrs, ind = e
            rows.append((UC_NAME[uc], role, dep, layer, ", ".join(a.split("|")[0] for a in attrs),
                         "Must have" if role == "Primary" else "Good to have", "", ""))
    ws = sheet(wb, "Data checklist", "Data checklist for the 3 pilot use cases",
               "Primary layers are needed for the result; others refine it. Fill the last two columns during matching.",
               ["Use case", "Role", "Department", "PMGS layer", "Attributes needed", "Priority", "Available? (Y / N / Partial)", "Format received"],
               rows, [20, 11, 16, 38, 56, 14, 16, 16])
    for r in range(5, ws.max_row + 1):
        if ws.cell(row=r, column=6).value == "Must have":
            ws.cell(row=r, column=6).font = Font(bold=True, color="C0392B")
    ws.auto_filter.ref = f"A4:H{ws.max_row}"

    # ---------------- 6. Not in pilot ----------------
    out = [("Other 5 use cases", "Phase 2"),
           ("User roles and separate logins per department", "Phase 2"),
           ("Automatic data refresh from departments", "Phase 2"),
           ("PDF / Excel report export from the dashboard", "Phase 2"),
           ("Database server (PostGIS) and map server (GeoServer)", "Phase 2, when users and data grow"),
           ("Processing raw satellite imagery", "Use already processed outputs in the pilot"),
           ("Security audit", "Before production go-live")]
    sheet(wb, "Not in pilot", "Kept out of the 10-day pilot", "", ["Item", "When"], out, [60, 44])

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    wb.save(OUT)
    print(f"[OK] {OUT}  ({len(rows)} checklist rows)")


if __name__ == "__main__":
    main()
