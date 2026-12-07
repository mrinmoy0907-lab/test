"""
Master specification: Use Case  x  Delhi PMGS Layer  x  Attribute.

Single source of truth. `build_mapping_excel.py` turns this into the
Excel deliverable, and the simulated-data generator uses the same
attribute names for the three implemented use cases (UC1, UC5, UC6).

Each layer entry:
  (theme, department, tab, layer, geometry, role, [attributes], grid_indicator)
attribute string format:  "name|type|description"

Role values:
  Primary   - core input, the indicator cannot be computed without it
  Support   - improves / refines the indicator
  Constraint- excludes or penalises grids (no-build, protected, hazard)
  Context   - reference / admin aggregation / validation
"""

GRID_NOTE = ("National Spatial Grid used as analysis unit (500 m x 500 m cells over "
             "NCT Delhi, EPSG:4326 for display / local metric UTM-43N for analysis). "
             "Every layer is intersected / aggregated to grid_id.")

# --------------------------------------------------------------------------
# Common base layers used by every use case
# --------------------------------------------------------------------------
COMMON = [
    ("Analysis Grid", "Urban Sprawl Analysis", "Urban Sprawl Analysis", "25k Grid / 50k Grid / ULB Grid", "Polygon", "Primary",
     ["grid_id|text|Unique National Spatial Grid code",
      "area_sqkm|float|Cell area",
      "district|text|Revenue district (spatial join)",
      "ward_no|text|MCD ward (spatial join)"],
     "Base unit for all scores"),
    ("Admin", "Functional Area (Boundary)", "Functional Area", "MCD WARD BOUNDARY", "Polygon", "Context",
     ["ward_no|text|Ward number", "ward_name|text|Ward name", "zone|text|MCD zone"],
     "Roll-up of grid results to ward"),
    ("Admin", "Revenue", "District Boundary", "District Boundary", "Polygon", "Context",
     ["district_name|text|Revenue district"], "Roll-up to district"),
    ("Population", "Revenue", "Building Units", "Building Unit Revenue", "Point/Polygon", "Primary",
     ["unit_id|text|Unit id", "use_type|text|Residential / Commercial / Mixed",
      "households|int|Households in unit", "population_est|int|Estimated persons"],
     "Grid population & density (persons/ha)"),
]

USE_CASES = {
# ==========================================================================
"UC1": {
 "name": "River and Watershed Management",
 "question": ("How can National Spatial Grids help identify river pollution, gaps in wastewater "
              "treatment, flood risks and groundwater recharge opportunities, and translate these "
              "findings into prioritised projects?"),
 "implemented": True,
 "outputs": [
   ("Pollution Load Index (PLI)", "0-100 per grid: untreated drain discharge x BOD, industrial effluent, dumping near drains, distance to river"),
   ("Wastewater Treatment Gap (MLD)", "Sewage generated (pop x 135 lpcd x 0.8) minus treated capacity of STP command serving the grid; unsewered population"),
   ("Flood Risk Index (FRI)", "Flood boundary level exposure (205-212 m), SAR inundation 2022/23, water-logging frequency, drain capacity deficit, imperviousness"),
   ("Groundwater Recharge Potential (GRP)", "Soil infiltration, open/vacant/green land, existing RWH structures, tubewell extraction stress, imperviousness"),
   ("Watershed Priority Score + Project list", "Weighted composite -> Priority class (Critical/High/Medium/Low) + recommended project type, est. cost & agency"),
 ],
 "layers": [
  ("River & Drains", "I&FC", "Hydrography", "River Center Line", "Line", "Primary",
   ["river_name|text|Yamuna / tributary", "reach_id|text|Reach code (Palla-Wazirabad-Okhla)", "chainage_km|float|Chainage from Palla"],
   "Distance of grid to river (km); river reach the grid drains to"),
  ("River & Drains", "I&FC", "Hydrography", "1976 DMP Natural Drains", "Line", "Primary",
   ["drain_name|text|Najafgarh, Shahdara, Barapullah ...", "drain_class|text|Major / Minor", "catchment_id|text|Drain basin id",
    "outfall_to|text|Yamuna / other drain", "discharge_mld|float|Dry-weather flow", "bod_mgl|float|BOD at outfall (mg/l)",
    "tapped_status|text|Tapped / Partially / Untapped"],
   "Untreated discharge (MLD) and BOD load (kg/day) per grid"),
  ("River & Drains", "Storm Drains", "Storm Drains", "I&FC / PWD / DDA / MCD / NDMC / DSIIDC / Cantt Storm Drains", "Line", "Primary",
   ["drain_id|text|Drain id", "owner_agency|text|I&FC/PWD/MCD/..", "drain_type|text|Pucca / Kutcha / Covered",
    "design_capacity_cumecs|float|Design discharge", "silt_level_pct|float|% section silted",
    "sewage_inflow|bool|Sewage entering storm drain (Y/N)", "length_m|float|Length"],
   "Drain density (km/sqkm), effective capacity, sewage-mixing flag"),
  ("River & Drains", "Water Features", "Water Features", "DRAIN / River Final / YAMUNA CROSS SECTION", "Line", "Support",
   ["chainage|float|Chainage", "bed_level_m|float|Bed level", "hfl_m|float|High flood level"], "River section & HFL for flood depth"),
  ("Wastewater", "Delhi Jal Board", "Utility Sewerage", "STP / Sewerage Treatment Plant Poly", "Point/Polygon", "Primary",
   ["stp_name|text|STP name", "design_capacity_mld|float|Installed capacity", "operational_capacity_mld|float|Working capacity",
    "actual_inflow_mld|float|Average inflow", "effluent_bod_mgl|float|Treated effluent BOD", "effluent_tss_mgl|float|Treated TSS",
    "compliance|text|Compliant / Non-compliant (DPCC norms 10/10)"],
   "Capacity utilisation %, treatment gap MLD, non-compliance"),
  ("Wastewater", "Delhi Jal Board", "Utility Sewerage", "STP Command Area / SPS Command Area", "Polygon", "Primary",
   ["stp_name|text|Serving STP", "served_pop|int|Population served"], "Links each grid to its STP for gap computation"),
  ("Wastewater", "Delhi Jal Board", "Utility Sewerage", "Sewer Pipe Line / Trunk SewerLine", "Line", "Primary",
   ["pipe_id|text|Id", "dia_mm|int|Diameter", "length_m|float|Length", "install_year|int|Year", "condition|text|Good/Fair/Poor"],
   "Sewer network length per grid -> sewer coverage %"),
  ("Wastewater", "Delhi Jal Board", "Utility Sewerage", "Sewage Pumping Station", "Point", "Support",
   ["capacity_mld|float|Pumping capacity", "status|text|Working / Under repair"], "Conveyance bottleneck flag"),
  ("Wastewater", "Delhi Jal Board", "Utility Sewerage", "Proposed DSTPS", "Point", "Support",
   ["proposed_capacity_mld|float|Proposed capacity", "target_year|int|Commissioning"], "Planned gap closure (reduces priority)"),
  ("Wastewater", "Delhi Jal Board", "Utility Sewerage", "Common Effuent Treatment Plant", "Point", "Primary",
   ["cetp_name|text|Name", "capacity_mld|float|Capacity", "inflow_mld|float|Inflow", "industrial_area|text|Area served"],
   "Industrial effluent treatment gap"),
  ("Pollution sources", "DSIIDC", "DSIIDC Plots", "Bawana / Narela / Nangloi / Jhilmil / Patparganj / Badali Industrial areas", "Polygon", "Primary",
   ["plot_no|text|Plot", "industry_category|text|Red / Orange / Green (CPCB)", "effluent_kld|float|Effluent generated", "connected_to_cetp|bool|Y/N"],
   "Industrial effluent load per grid"),
  ("Pollution sources", "Building & Settlements", "Building & Settlements", "INDUSTRY", "Point", "Support",
   ["industry_type|text|Type", "category|text|Red/Orange/Green"], "Non-conforming industry count"),
  ("Pollution sources", "Functional Area (Boundary)", "Functional Area", "SLUM BOUNDARY / UNAUTHORISED COLONY BOUNDARY", "Polygon", "Primary",
   ["colony_name|text|Name", "population|int|Population", "sewer_connected_pct|float|% households connected"],
   "Unsewered population -> untreated sewage"),
  ("Pollution sources", "Append Layers Group", "MCD Solid Waste Sites", "Solid Waste Dumping and Sanitary Landfill", "Point/Polygon", "Support",
   ["site_name|text|Name", "dist_to_drain_m|float|Distance to nearest drain"], "Leachate / dumping into drains risk"),
  ("Flood", "Flood Boundary Data", "Flood Boundary Data", "FloodBoundary Level 205 ... 212", "Polygon", "Primary",
   ["flood_level_m|float|Yamuna water level (m) for which boundary is mapped", "area_sqkm|float|Inundated area"],
   "Lowest flood level at which grid is inundated (exposure class)"),
  ("Flood", "Flood Analysis", "Flood Analysis", "Flood Inundation Area Year 2022 / Flood Inundation Area (2023)", "Polygon", "Primary",
   ["event_date|date|SAR acquisition", "inundated|bool|Y/N"], "Observed inundation fraction of grid"),
  ("Flood", "Flood Analysis", "Flood Analysis", "Sentinel-1 SAR Image 19 Sept 2022 / 12 July 2023", "Raster", "Support",
   ["backscatter_db|float|VV backscatter"], "Validation of inundation"),
  ("Flood", "Flood Analysis", "Flood Analysis", "Water Logging Location Year 2022 / 2023", "Point", "Primary",
   ["location|text|Spot name", "depth_cm|float|Max depth", "duration_hr|float|Duration", "frequency_per_yr|int|Events per monsoon"],
   "Water-logging hotspot count & severity"),
  ("Flood", "PWD Issue Reports", "Grievance", "Water logging", "Point", "Support",
   ["complaint_date|date|Date", "status|text|Open/Closed"], "Citizen-reported logging (validation)"),
  ("Flood", "DAM (Dark Area Mark)", "O Zone Boundary", "Flood Plain / O Zone Boundary", "Polygon", "Constraint",
   ["zone|text|O-Zone / Floodplain"], "Floodplain flag (no-build, restoration zone)"),
  ("Flood", "Irrigation and Flood Control", "Irrigation and Flood Control", "Embankment / Bund / Regulator / Barrage", "Line/Point", "Support",
   ["structure_type|text|Type", "top_level_m|float|Crest level", "condition|text|Condition"], "Protection credit for grid"),
  ("Recharge", "Soil", "Soil", "Delhi Soils", "Polygon", "Primary",
   ["soil_texture|text|Sandy / Loamy / Clay", "hydrologic_group|text|A/B/C/D", "infiltration_mm_hr|float|Infiltration rate"],
   "Infiltration score"),
  ("Recharge", "Land Use Land Cover", "Land Use Land Cover Data", "Openland / Vacant Land / Garden & Parks / BarrenLand / CultivationArea / MarshySwamp", "Polygon", "Primary",
   ["lulc_class|text|Class", "area_sqm|float|Area", "ownership|text|Govt / DDA / Private"], "Pervious & available land (ha) for recharge"),
  ("Recharge", "Urban Sprawl Analysis", "Urban Sprawl Analysis", "Buildup2025 / Buildup index", "Raster/Polygon", "Primary",
   ["builtup_pct|float|% grid built-up"], "Imperviousness (runoff coefficient)"),
  ("Recharge", "Delhi Jal Board", "Utility Water", "Tube Well / I&FC Tubewell 2022", "Point", "Primary",
   ["yield_lpm|float|Yield", "depth_m|float|Depth", "gw_level_mbgl|float|Water level below ground", "status|text|Working/Abandoned"],
   "Extraction stress & depth-to-water"),
  ("Recharge", "Delhi Jal Board", "Utility Water", "Water Harvesting Structure", "Point", "Support",
   ["capacity_cum|float|Capacity", "type|text|Recharge pit / Trench / Well", "functional|bool|Y/N"], "Existing recharge credit"),
  ("Recharge", "NDMC", "NDMC", "Harvesting Pits New / Public Rain Water Harvesting / Water Harvesting Point Bore", "Point", "Support",
   ["capacity_cum|float|Capacity", "functional|bool|Y/N"], "Existing recharge credit (NDMC)"),
  ("Recharge", "I&FC", "Hydrography", "Lake / POND / Tank", "Polygon", "Support",
   ["wb_name|text|Name", "area_ha|float|Area", "status|text|Wet / Dry / Encroached"], "Revival-for-recharge candidates"),
  ("Recharge", "Forest", "Green Cover", "Green Cover April 2026", "Polygon", "Support",
   ["canopy_pct|float|Canopy %"], "Pervious green fraction"),
  ("River & Drains", "I&FC", "Topographic Survey Yamuna River", "DRAIN / BUND / GUIDE BUND / RETAINING WALL / STANDING WATER / Yamuna Cross Section Final / Road & Embankment Level / JJ CLUSTER", "Line/Polygon/Point", "Support",
   ["feature_type|text|Surveyed feature", "level_m|float|Surveyed RL"], "Floodplain micro-topography, encroachment in riverbed"),
  ("River & Drains", "I&FC", "Utility Storm Water", "I&FC Drain / Culvert / ESMINOR Contour / Embankment", "Line", "Support",
   ["drain_id|text|Id", "contour_m|float|Contour value"], "Drain gradient / catchment delineation"),
  ("Flood", "I&FC", "Flood Boundary Data", "FloodBoundary Level 2011 / I&FC Juridiction Boundary", "Polygon", "Support",
   ["flood_level_m|float|Level"], "Historic flood extent"),
  ("River & Drains", "Irrigation and Flood Control", "Irrigation and Flood Control", "Canal / Lake / Dam / Pump Sump Location / RiverBank 2019 / flood Level 208", "Line/Polygon/Point", "Support",
   ["structure_type|text|Type", "capacity_cumecs|float|Pump / canal capacity"], "Flood control assets & canal network"),
  ("Recharge", "Water Features", "Water Features", "Lake / Well / RAINY WELL / Bore Well / Hand Pump / Tube Well / Tubewell 2022 / Culvert / Embankment", "Point/Polygon", "Support",
   ["status|text|Functional / Dry", "depth_m|float|Depth"], "Traditional recharge structures; extraction points"),
  ("Wastewater", "Sewerline", "Sewerline", "Sewage Pumping Station / Sewerage ManHoles / Sewerage Treatment Plant Poly / Trunk Sewer line", "Point/Line/Polygon", "Support",
   ["capacity_mld|float|Capacity"], "Sewer network (alternate source)"),
 ] + COMMON,
 "gaps": [
   "Water quality monitoring stations (DPCC/CPCB) - BOD/COD/DO/FC at Yamuna & drain outfalls (open: CPCB NWMP)",
   "DEM / contours city-wide (only ESMINOR Contour in I&FC) - open: SRTM 30 m / Cartosat CartoDEM (Bhuvan)",
   "Groundwater level time series - open: CGWB India-WRIS",
   "Rainfall IDF - open: IMD gridded rainfall",
 ],
},
# ==========================================================================
"UC2": {
 "name": "Waterbodies and Green-Blue Infrastructure",
 "question": ("Which grids contain degraded waterbodies, pollution sources, insufficient green cover or fragmented "
              "green-blue networks, and what interventions are needed to address these gaps?"),
 "implemented": False,
 "outputs": [
   ("Waterbody Health Index", "Area loss vs baseline, encroachment %, water quality, sewage inflow, dry/wet status"),
   ("Green Deficit (sqm/capita)", "Green + park area per capita vs URDPFI 10-12 sqm/capita"),
   ("Green-Blue Connectivity", "Patch count, nearest-neighbour distance, corridor gaps along drains"),
   ("Intervention list", "Waterbody revival, constructed wetland, riparian buffer, pocket parks, Miyawaki"),
 ],
 "layers": [
  ("Waterbody", "I&FC", "Hydrography", "Lake / POND / Tank / Water Channel / Stream", "Polygon/Line", "Primary",
   ["wb_id|text|Id", "wb_name|text|Name", "area_ha|float|Current area", "area_ha_baseline|float|Revenue record / 2011 area",
    "encroachment_pct|float|Encroached %", "water_status|text|Wet/Seasonal/Dry", "inflow_source|text|Rain/Drain/Sewage",
    "owner|text|DDA/DJB/Revenue/Forest", "revival_status|text|Not started/In progress/Revived"], "Waterbody Health Index"),
  ("Waterbody", "NDMC", "NDMC", "WaterBody", "Polygon", "Primary", ["wb_name|text|Name", "area_ha|float|Area"], "Waterbody Health Index (NDMC)"),
  ("Waterbody", "Land Use Land Cover", "Land Use Land Cover Data", "MarshySwamp", "Polygon", "Support", ["area_sqm|float|Area"], "Wetland extent"),
  ("Waterbody", "Forest", "Green Cover", "Liss_4 Satellite Images 21 Apr 2026", "Raster", "Support", ["ndwi|float|Water index", "ndvi|float|Vegetation index"], "Water spread / greenness change"),
  ("Pollution", "Storm Drains", "Storm Drains", "All agency Storm Drains", "Line", "Primary", ["sewage_inflow|bool|Y/N", "outfall_to|text|Waterbody/River"], "Sewage inflow into waterbody"),
  ("Pollution", "Append Layers Group", "MCD Solid Waste Sites", "Solid Waste Collection Point / C&D Waste Site / Dumping", "Point", "Primary", ["site_type|text|Type", "volume_tpd|float|Waste"], "Dumping within 200 m of waterbody"),
  ("Pollution", "Functional Area (Boundary)", "Functional Area", "SLUM BOUNDARY / UNAUTHORISED COLONY BOUNDARY", "Polygon", "Support", ["sewer_connected_pct|float|%"], "Unsewered catchment of waterbody"),
  ("Green", "Forest", "Green Cover", "Green Cover April 2026", "Polygon", "Primary", ["canopy_pct|float|Canopy %", "green_area_sqm|float|Area"], "Green cover % per grid"),
  ("Green", "Forest", "Forest Data", "Ridge / Reserved Forest / DFW Protected Forest / City Forest / WILD LIFE SANTUARY", "Polygon", "Constraint", ["forest_type|text|Type", "notification|text|Notification yr"], "Protected core patches"),
  ("Green", "Land Use Land Cover", "Land Use Land Cover Data", "Garden & Parks / GolfCourse / PLAYGROUND", "Polygon", "Primary", ["area_sqm|float|Area", "access|text|Public/Restricted"], "Accessible open space per capita"),
  ("Green", "NDMC", "NDMC", "Public Park / Community Park / Garden / Park Near School", "Polygon", "Primary", ["area_sqm|float|Area"], "Accessible open space (NDMC)"),
  ("Green", "Forest", "Forest Data", "Forest Notification 1959 / Forest Notification 1986 / Forest Notification 1988 / Forest Notification 1994 / Forest Notification 1996 / AsolaBhatti Notification Boundary / DFW Unclassified Forest / DFW Plantation / Plantation Area / Nursery Point", "Polygon/Point", "Support", ["notification_year|int|Year", "area_ha|float|Area"], "Notified green patches (core nodes of network)"),
  ("Green", "Forest", "Green Cover", "Plantation Sites", "Polygon/Point", "Support", ["division|text|South/West/DDA", "site_area_ha|float|Area"], "Plantation site locations"),
  ("Green", "Forest", "Plantation Site Monitoring", "DDA Eco Restoration Green Cover / South Division Green Cover / West Division Green Cover / All Site Green Cover", "Polygon", "Support", ["site_area_ha|float|Site area", "green_cover_ha|float|Achieved cover", "survival_pct|float|Survival"], "Plantation performance"),
  ("Green", "Append Layers Group", "Vriksharopan (Forest Plantation)", "Forest Plantation 2026-27", "Polygon", "Support", ["saplings|int|Planted", "survival_pct|float|Survival"], "Planned green addition"),
  ("Opportunity", "Land Use Land Cover", "Land Use Land Cover Data", "Vacant Land / Openland / BarrenLand", "Polygon", "Support", ["area_sqm|float|Area", "ownership|text|Owner"], "Land for pocket park / wetland"),
  ("Opportunity", "Append Layers Group", "Wasteland", "Government Waste Land / Wasteland Identified Through Satellite Imagery", "Polygon", "Support", ["area_ha|float|Area"], "Land for plantation"),
 ] + [c for c in COMMON if c[0] == "Population"],
 "gaps": ["Waterbody water quality (DPCC lake monitoring)", "Delhi Parks & Garden Society park inventory", "Historical waterbody inventory (Revenue / Wetland Authority of Delhi - 1,045 waterbodies)"],
},
# ==========================================================================
"UC3": {
 "name": "Built-up Density and Development Potential",
 "question": ("Which grids show rapid built-up growth, development saturation or underdevelopment, and what land "
              "development, road and infrastructure interventions are needed?"),
 "implemented": False,
 "outputs": [
   ("Built-up growth rate", "(Builtup2025 - Builtup2011)/Builtup2011 per grid; CAGR"),
   ("Saturation index", "Built-up % + ground coverage + avg floors vs MPD permissible FAR"),
   ("Underdevelopment", "Low built-up with good access & no constraints"),
   ("Infra deficit", "Road density, water/sewer coverage vs built-up intensity"),
 ],
 "layers": [
  ("Growth", "Urban Sprawl Analysis", "Urban Sprawl Analysis", "Buildup2011 / Buildup2015 / Buildup2025", "Raster/Polygon", "Primary", ["builtup_pct|float|% built-up in year"], "Growth rate 2011-15-25"),
  ("Growth", "Urban Sprawl Analysis", "Urban Sprawl Analysis", "Buildup index", "Raster", "Primary", ["ndbi|float|Built-up index"], "Built-up intensity"),
  ("Growth", "Urban Sprawl Analysis", "Urban Sprawl Analysis", "Population Growth between 2001-2011", "Polygon", "Primary", ["pop_2001|int|Pop", "pop_2011|int|Pop", "growth_pct|float|Growth"], "Population pressure"),
  ("Growth", "Urban Sprawl Analysis", "Urban Sprawl Analysis", "ULB Boundary Category", "Polygon", "Context", ["ulb_category|text|Urban / Census town / Rural"], "Urbanisation class"),
  ("Buildings", "Revenue", "Building", "Building", "Polygon", "Primary", ["footprint_sqm|float|Footprint", "floors|int|Floors", "use|text|Use", "construction_year|int|Year"], "Ground coverage, approx FAR"),
  ("Buildings", "Revenue", "Building Status", "Occupied / Under Construction / Vacant Area / Ruins", "Polygon", "Primary", ["status|text|Status"], "Active construction (growth front)"),
  ("Buildings", "Revenue", "Building Type", "Apartment / Bunglow / Individual House / Jugghi / Mixed Use ...", "Polygon", "Support", ["building_type|text|Type"], "Typology / redevelopment need"),
  ("Land", "Revenue", "Plots", "Plot <locality>", "Polygon", "Primary", ["plot_no|text|Plot", "plot_area_sqm|float|Area", "land_use|text|MPD use"], "Plot fragmentation, vacant plots"),
  ("Land", "Revenue", "Updated Massavi", "Updated Massavi Khasra", "Polygon", "Support", ["khasra_no|text|Khasra", "owner_type|text|Govt/Private"], "Land pooling / acquisition"),
  ("Land", "DDA Land Records", "Land Records", "DDA Nazul Land (Land_Record)", "Polygon", "Primary", ["area_sqm|float|Area", "status|text|Vacant/Allotted/Encroached"], "Public land bank"),
  ("Land", "Delhi Govt. Land and Buildings", "Delhi Govt. Land and Buildings", "Delhi Govt. Land", "Polygon", "Primary", ["dept|text|Owning dept", "area_sqm|float|Area"], "Public land bank"),
  ("Land", "Land Use Land Cover", "Land Use Land Cover Data", "Vacant Land / Openland / CultivationArea", "Polygon", "Primary", ["area_sqm|float|Area"], "Developable land"),
  ("Land", "GLIS", "Allotment", "Allotment", "Polygon", "Support", ["allottee|text|Allottee", "allot_year|int|Year"], "Committed land"),
  ("Settlement", "Functional Area (Boundary)", "Functional Area", "UNAUTHORISED COLONY BOUNDARY / SLUM BOUNDARY", "Polygon", "Primary", ["regularised|bool|Y/N", "population|int|Pop"], "Unplanned growth"),
  ("Settlement", "Revenue", "village Habitation Laldora", "village Habitation Laldora", "Polygon", "Support", ["village|text|Village"], "Urban village densification"),
  ("Infra", "Road and Transport", "Road", "ROAD CENTER LINE", "Line", "Primary", ["row_m|float|ROW", "hierarchy|text|Arterial/Sub-arterial/Collector/Local"], "Road density vs built-up"),
  ("Infra", "Delhi Jal Board", "Utility Water / Utility Sewerage", "Water Pipeline / Sewer Pipe Line", "Line", "Primary", ["dia_mm|int|Dia"], "Network coverage vs built-up"),
  ("Infra", "Building & Settlements", "Building & Settlements", "SCHOOLS / HEALTH CENTRE / GOVERNMENT HOSPITAL / AAM ADMI MOHALLA CLINIC / CLINIC / ANGANWADI CENTER / COMMUNITY CENTRE / FIRE STATION / POLICE STATION / POST OFFICE / SPORT COMPLEX / NIGHT SHELTER / EWS HOUSING COMPLEX", "Point", "Support", ["facility_type|text|Type", "capacity|int|Capacity / beds / seats"], "Social infra deficit vs MPD norms"),
  ("Infra", "Education", "Education", "Schools / Double Shift Schools / Demised Vacant Plots / University / Delhi Govt ITI / DSEU Institute Details", "Point/Polygon", "Support", ["enrolment|int|Students", "shift|text|Single/Double"], "Education stress & vacant institutional plots"),
  ("Constraint", "Forest", "Forest Data", "Ridge / Reserved Forest", "Polygon", "Constraint", ["forest_type|text|Type"], "No-development"),
  ("Constraint", "ASI", "ASI", "ASI Protected Boundaries", "Polygon", "Constraint", ["zone|text|Prohibited 100m / Regulated 300m"], "Height / construction restriction"),
  ("Constraint", "DAM (Dark Area Mark)", "O Zone Boundary", "O Zone Boundary / Flood Plain", "Polygon", "Constraint", ["zone|text|Zone"], "No-development"),
  ("Constraint", "Seismicity", "Seismicity", "Seismic Boundary", "Polygon", "Constraint", ["seismic_zone|text|Zone IV / microzone class"], "Structural norms / density cap"),
 ] + COMMON,
 "gaps": ["MPD-2041 land-use & permissible FAR zoning", "Building permission data (Online Building Permit System)"],
},
# ==========================================================================
"UC4": {
 "name": "Road Network and Road Density",
 "question": ("Which grids have insufficient road density, missing network links or incomplete planned roads, "
              "and what mobility interventions are needed to address these gaps?"),
 "implemented": False,
 "outputs": [
   ("Road density (km/sqkm)", "By hierarchy vs URDPFI norms"),
   ("Intersection density & dead-end ratio", "Network connectivity (link-node ratio)"),
   ("Missing link / planned road gap", "MPD planned ROW vs built carriageway"),
   ("NMT gap", "Footpath / sidewalk coverage, zebra crossings per km"),
 ],
 "layers": [
  ("Network", "Road and Transport", "Road", "ROAD CENTER LINE / PWD / NHAI / DDA / NDMC / Other", "Line", "Primary",
   ["road_id|text|Id", "road_name|text|Name", "hierarchy|text|Arterial/Sub-arterial/Collector/Local", "owner|text|PWD/NHAI/MCD/DDA/NDMC",
    "row_m|float|Right of way", "carriageway_m|float|Carriageway", "lanes|int|Lanes", "surface|text|Bituminous/CC/Kutcha",
    "condition|text|Good/Fair/Poor", "length_m|float|Length"], "Road density, hierarchy mix"),
  ("Network", "PWD", "PWD Transportation", "Road center line / 70 Sub Divisions PWD Roads ROW / Road Edge", "Line/Polygon", "Primary", ["row_m|float|ROW", "sub_division|text|PWD sub-division"], "ROW adequacy"),
  ("Network", "PWD", "PWD Transportation", "Road Crossing Junction", "Point", "Primary", ["junction_type|text|T/4-arm/Roundabout", "signalised|bool|Y/N"], "Intersection density"),
  ("Network", "I&FC", "Hydrography", "Bridge / Culvert", "Point/Line", "Support", ["span_m|float|Span", "carriageway_m|float|Width"], "Crossings over drains/river (missing-link check)"),
  ("Network", "PWD", "PWD Transportation", "Flyover / Flyover Piers / Bridge / Culvert / Subway / Tunnel / Foot Overbridge / Tollgate", "Line/Point", "Support", ["structure|text|Type", "status|text|Existing/Under construction"], "Grade-separation"),
  ("Network", "NDMC", "NDMC", "Land Parcel Primary / Secondary / Tertiary Road / Road Flyover", "Polygon", "Support", ["area_sqm|float|Area"], "Road area %"),
  ("NMT", "PWD", "PWD Transportation", "Footpath / Sidewalk / Zebra Crossing / Median Strip", "Line/Point", "Primary", ["width_m|float|Width", "condition|text|Condition"], "NMT coverage %"),
  ("Condition", "PWD Issue Reports", "Grievance", "Pothole / Broken Footpath", "Point", "Support", ["complaint_date|date|Date", "status|text|Status"], "Road condition distress"),
  ("Condition", "PWD Issue Reports", "Dark spot", "Dark spot", "Point", "Support", ["reported_on|date|Date"], "Safety / lighting gap"),
  ("Transit", "Road and Transport", "Road", "Bus Stop / BUS SHELTER / Bus Terminal / Bus Depot", "Point", "Support", ["routes|int|Routes served"], "Transit access"),
  ("Transit", "Road and Transport", "Metro", "Metro Station and metro Route", "Point/Line", "Support", ["line|text|Line"], "Feeder road need"),
  ("Context", "Urban Sprawl Analysis", "Urban Sprawl Analysis", "Buildup2025", "Raster", "Support", ["builtup_pct|float|%"], "Demand proxy"),
  ("Constraint", "Forest", "Forest Data", "Ridge / Reserved Forest", "Polygon", "Constraint", ["forest_type|text|Type"], "Link not feasible"),
  ("Constraint", "Irrigation and Flood Control", "Irrigation and Flood Control", "Canal / Drain", "Line", "Constraint", ["width_m|float|Width"], "Barrier - bridge needed"),
 ] + COMMON,
 "gaps": ["MPD-2041 / Zonal Development Plan proposed roads (planned ROW)", "OSM road network (open source) for gap check"],
},
# ==========================================================================
"UC5": {
 "name": "TOD and Metro Influence Zones",
 "question": ("Which grids within metro influence zones offer development or redevelopment potential, and what "
              "land-use, infrastructure and multimodal connectivity interventions are needed to realise this potential?"),
 "implemented": True,
 "outputs": [
   ("Metro Influence Zone (MIZ)", "Grid classified as Intense (<=500 m), Standard (500-800 m), Extended (800-2000 m) per Delhi TOD Policy / MPD-2041"),
   ("Development Potential Index (DPI)", "Vacant/underused land, low current FAR vs permissible 4.0+ under TOD, old/dilapidated buildings, public land"),
   ("Infrastructure Readiness Index (IRI)", "Water lpcd, sewer coverage, drain capacity, power transformer headroom"),
   ("Multimodal Connectivity Gap (MCG)", "Bus stop, feeder, IPT stand, NMT (footpath/zebra), parking, e-mobility within 800 m"),
   ("TOD Opportunity Class + intervention package", "Redevelop / Densify / Infill / Connectivity first / Constrained"),
 ],
 "layers": [
  ("Transit nodes", "Road and Transport", "Metro", "Metro Station and metro Route", "Point/Line", "Primary",
   ["station_id|text|Id", "station_name|text|Name", "line|text|Red/Yellow/Blue/...", "phase|text|I-IV", "status|text|Operational/Under construction",
    "interchange|bool|Y/N", "daily_ridership|int|Avg daily boarding"], "Distance band & ridership weight"),
  ("Transit nodes", "Road and Transport", "RRTS", "RRTS Station", "Point", "Primary", ["station_name|text|Name", "corridor|text|Delhi-Meerut/Alwar/Panipat"], "Regional node"),
  ("Transit nodes", "Open source (DataMeet)", "Railway", "Railway stations (open data)", "Point", "Support", ["code|text|Station code", "name|text|Name"], "Rail node (multimodal hub)"),
  ("Land & Buildings", "Revenue", "Building", "Building", "Polygon", "Primary",
   ["building_id|text|Id", "footprint_sqm|float|Footprint", "floors|int|Floors", "construction_year|int|Year",
    "structural_condition|text|Good/Fair/Dilapidated", "use|text|Residential/Commercial/Mixed/Govt"], "Existing FAR, building age, redevelopment candidates"),
  ("Land & Buildings", "Revenue", "Building Status", "Vacant Area / Ruins / Under Construction", "Polygon", "Primary", ["status|text|Status"], "Vacant & underused area"),
  ("Land & Buildings", "Revenue", "Plots", "Plot <locality>", "Polygon", "Primary", ["plot_area_sqm|float|Area", "land_use|text|Use"], "Amalgamation potential (plots >= 1 ha for TOD scheme)"),
  ("Land & Buildings", "DDA Land Records", "Land Records", "DDA Nazul Land (Land_Record)", "Polygon", "Primary", ["area_sqm|float|Area", "status|text|Vacant/Allotted"], "Public land for TOD"),
  ("Land & Buildings", "Delhi Govt. Land and Buildings", "Delhi Govt. Land and Buildings", "Delhi Govt. Land / Delhi Govt. Buildings", "Polygon", "Primary", ["dept|text|Dept", "area_sqm|float|Area"], "Public land / underutilised govt campus"),
  ("Land & Buildings", "Land Use Land Cover", "Land Use Land Cover Data", "Vacant Land / Openland", "Polygon", "Primary", ["area_sqm|float|Area"], "Vacant land (ha) in MIZ"),
  ("Land & Buildings", "Append Layers Group", "Wasteland", "Government Waste Land", "Polygon", "Support", ["area_ha|float|Area"], "Public land"),
  ("Land & Buildings", "Functional Area (Boundary)", "Functional Area", "SLUM BOUNDARY / UNAUTHORISED COLONY BOUNDARY", "Polygon", "Support", ["population|int|Pop", "regularised|bool|Y/N"], "In-situ redevelopment (PMAY) opportunity"),
  ("Land & Buildings", "Revenue", "village Habitation Laldora", "village Habitation Laldora", "Polygon", "Support", ["village|text|Name"], "Urban village regeneration"),
  ("Infrastructure", "Delhi Jal Board", "Utility Water", "Water Pipeline / Undeground Reservoir / Overhead Tank", "Line/Point", "Primary", ["supply_lpcd|float|Supply", "capacity_ml|float|Storage"], "Water headroom for densification"),
  ("Infrastructure", "Delhi Jal Board", "Utility Sewerage", "Sewer Pipe Line / STP", "Line/Point", "Primary", ["dia_mm|int|Dia", "spare_capacity_mld|float|STP headroom"], "Sewer headroom"),
  ("Infrastructure", "Utility Power", "BYPL / BRPL / TPDDL", "DISTRIBUTION TRANSFORMER / Sub Station", "Point", "Primary", ["capacity_kva|float|Rating", "peak_load_pct|float|Loading"], "Power headroom"),
  ("Infrastructure", "Storm Drains", "Storm Drains", "All agency Storm Drains", "Line", "Support", ["design_capacity_cumecs|float|Capacity"], "Drainage readiness"),
  ("Multimodal", "Road and Transport", "Road", "Bus Stop / BUS SHELTER / Bus Terminal", "Point", "Primary", ["routes|int|Routes"], "Feeder bus access within 500 m"),
  ("Multimodal", "PWD", "PWD Transportation", "Taxi Auto Stand / Vehicle Parking Area", "Point/Polygon", "Primary", ["capacity|int|Bays"], "IPT & park-and-ride"),
  ("Multimodal", "PWD", "PWD Transportation", "Footpath / Sidewalk / Zebra Crossing / Foot Overbridge / Subway", "Line/Point", "Primary", ["width_m|float|Width", "condition|text|Condition"], "Walkability (last mile)"),
  ("Multimodal", "NDMC", "NDMC", "Smart Bike / Smart Cycle Byke / E Scotter Location", "Point", "Support", ["docks|int|Docks"], "Micro-mobility"),
  ("Multimodal", "Road and Transport", "Fuel & Charging Stations", "EV Charging Locations", "Point", "Support", ["chargers|int|Chargers"], "E-mobility readiness"),
  ("Multimodal", "Road and Transport", "Road", "ROAD CENTER LINE", "Line", "Support", ["hierarchy|text|Class"], "Intersection density (walk network)"),
  ("Constraint", "ASI", "ASI", "ASI Protected Boundaries / ASI Monuments", "Polygon/Point", "Constraint", ["zone|text|Prohibited/Regulated"], "Height cap - TOD FAR not usable"),
  ("Constraint", "Forest", "Forest Data", "Ridge / Reserved Forest", "Polygon", "Constraint", ["forest_type|text|Type"], "Excluded"),
  ("Constraint", "DAM (Dark Area Mark)", "O Zone Boundary", "Flood Plain / O Zone", "Polygon", "Constraint", ["zone|text|Zone"], "Excluded"),
  ("Constraint", "Flood Analysis", "Flood Analysis", "Water Logging Location", "Point", "Constraint", ["frequency_per_yr|int|Events"], "Penalty"),
 ] + COMMON,
 "gaps": ["Approved MPD-2041 TOD node boundaries & permissible FAR", "DMRC station-wise ridership (open: DMRC annual report)", "OSM footpath / bus stop network (open source)"],
},
# ==========================================================================
"UC6": {
 "name": "Utility Networks: Water Supply, Stormwater and Sewerage",
 "question": ("Which grids have gaps in utility capacity, network coverage or service delivery, and what network "
              "augmentation or operational improvements are needed to address them?"),
 "implemented": True,
 "outputs": [
   ("Water Supply Gap", "Supply lpcd vs 150 lpcd (MPD) norm, network coverage %, pipe age / condition, NRW, low-pressure complaints"),
   ("Sewerage Gap", "Sewer network coverage %, unsewered population, STP spare capacity, manhole overflow incidents"),
   ("Stormwater Gap", "Runoff (rational method, 50 mm/hr) vs drain capacity, waterlogging frequency, silt %"),
   ("Utility Service Gap Index (USGI) + action", "Composite + recommended action: Lay new network / Replace aged pipes / Augment UGR / De-silt / New drain / Sewer extension"),
 ],
 "layers": [
  ("Water", "Delhi Jal Board", "Utility Water", "Water Pipeline / WaterPipeLine", "Line", "Primary",
   ["pipe_id|text|Id", "dia_mm|int|Diameter", "material|text|CI/DI/MS/HDPE/AC", "install_year|int|Year laid",
    "length_m|float|Length", "pressure_zone|text|Zone", "condition|text|Good/Fair/Poor", "leak_incidents|int|Leaks/yr"],
   "Network length/sqkm, % pipes > 30 yrs, coverage"),
  ("Water", "Delhi Jal Board", "Utility Water", "Undeground Reservoir / Overhead Tank", "Point", "Primary",
   ["ugr_name|text|Name", "capacity_ml|float|Storage ML", "supply_mld|float|Daily supply", "command_pop|int|Population commanded", "supply_hours|float|Hours/day"],
   "Supply lpcd per command"),
  ("Water", "Delhi Jal Board", "DJB Boundary", "DJB Zone Boundary / DJB Division Boundary / ACE Boundary / DJB STP Technical Boundary", "Polygon", "Context", ["djb_zone|text|Zone", "division|text|Division"], "Roll-up to DJB operational unit (who acts)"),
  ("Water", "Delhi Jal Board", "DJB Boundary", "DJB UGR Technical Boundary / DJB WTP Technical Boundary", "Polygon", "Primary", ["ugr_name|text|Serving UGR"], "Grid -> UGR command link"),
  ("Water", "Delhi Jal Board", "Utility Water", "Water Treatment Plant", "Point", "Support", ["capacity_mgd|float|Capacity", "production_mgd|float|Production"], "Source sufficiency"),
  ("Water", "Delhi Jal Board", "Utility Water", "Flow Meter / Pumping Station / Water Pipeline Valve / Water Supply Valve Chamber", "Point", "Support", ["flow_mld|float|Flow", "pressure_m|float|Residual head"], "Pressure / NRW"),
  ("Water", "Delhi Jal Board", "Utility Water", "Tube Well", "Point", "Support", ["yield_lpm|float|Yield", "status|text|Status"], "Local supplementary source"),
  ("Water", "NDMC", "NDMC", "Water Atm / Water Main Sluice Valve / Plot Water Main Connection", "Point", "Support", ["status|text|Status"], "Service points"),
  ("Sewer", "Delhi Jal Board", "Utility Sewerage", "Sewer Pipe Line / Trunk SewerLine", "Line", "Primary",
   ["pipe_id|text|Id", "dia_mm|int|Dia", "install_year|int|Year", "length_m|float|Length", "condition|text|Condition", "blockage_complaints|int|Per year"],
   "Sewer coverage %, aged network %"),
  ("Sewer", "Delhi Jal Board", "Utility Sewerage", "Sewer Manhole / Sewerage ManHoles / Updated Sewer Valve", "Point", "Primary", ["overflow_events|int|Per year", "cover_status|text|Intact/Broken"], "Overflow hotspot"),
  ("Sewer", "Delhi Jal Board", "Utility Sewerage", "STP / STP Command Area / Sewage Pumping Station", "Point/Polygon", "Primary",
   ["design_capacity_mld|float|Capacity", "actual_inflow_mld|float|Inflow"], "Treatment headroom"),
  ("Storm", "Storm Drains", "Storm Drains", "I&FC / PWD / DDA / MCD / NDMC / DSIIDC / Cantt Storm Drains", "Line", "Primary",
   ["drain_id|text|Id", "owner_agency|text|Agency", "design_capacity_cumecs|float|Capacity", "silt_level_pct|float|Silt %", "length_m|float|Length"],
   "Drain density & effective capacity"),
  ("Storm", "Water Features", "Water Features", "Strom Manholes / Strom Water Drain Surface CenterLine", "Point/Line", "Support", ["invert_level_m|float|Invert"], "Network detail"),
  ("Storm", "NDMC", "NDMC", "Rain Water Manhole / Rain Water Outlet Type-I", "Point", "Support", ["status|text|Status"], "Inlet adequacy"),
  ("Storm", "Flood Analysis", "Flood Analysis", "Water Logging Location Year 2022 / 2023", "Point", "Primary", ["depth_cm|float|Depth", "frequency_per_yr|int|Events"], "Service failure evidence"),
  ("Storm", "PWD Issue Reports", "Grievance", "Water logging", "Point", "Support", ["status|text|Status"], "Citizen evidence"),
  ("Storm", "Urban Sprawl Analysis", "Urban Sprawl Analysis", "Buildup2025", "Raster", "Primary", ["builtup_pct|float|%"], "Runoff coefficient"),
  ("Demand", "Functional Area (Boundary)", "Functional Area", "SLUM BOUNDARY / UNAUTHORISED COLONY BOUNDARY", "Polygon", "Primary", ["population|int|Pop", "piped_water_pct|float|%", "sewer_connected_pct|float|%"], "Under-served settlements"),
  ("Power (context)", "Utility Power", "BYPL / BRPL / TPDDL", "DISTRIBUTION TRANSFORMER", "Point", "Context", ["capacity_kva|float|kVA", "peak_load_pct|float|%"], "Pumping power reliability"),
 ] + COMMON,
 "gaps": ["DJB consumer meter / billing data (NRW)", "SCADA pressure logs", "DEM for drain gradients"],
},
# ==========================================================================
"UC7": {
 "name": "Traffic and Parking Management",
 "question": ("Which grids and corridors experience traffic congestion, unsafe traffic conditions or parking shortages, "
              "and what traffic management or infrastructure interventions are needed?"),
 "implemented": False,
 "outputs": [
   ("Congestion Index", "V/C ratio by corridor (volume vs lane capacity), junction delay"),
   ("Safety Risk Index", "Accident blackspots, dark spots, missing zebra/FOB, speed camera coverage"),
   ("Parking Gap", "Demand (commercial floor area, markets, metro) vs supply (bays)"),
   ("Intervention list", "Signal optimisation/ATCS, junction redesign, FOB, parking management, enforcement cameras"),
 ],
 "layers": [
  ("Network", "Road and Transport", "Road", "ROAD CENTER LINE", "Line", "Primary", ["lanes|int|Lanes", "hierarchy|text|Class", "pcu_per_hr|float|Peak volume (gap/simulated)", "avg_speed_kmph|float|Peak speed"], "V/C ratio"),
  ("Network", "PWD", "PWD Transportation", "Road Crossing Junction / Traffic Island", "Point", "Primary", ["junction_type|text|Type", "approach_count|int|Arms"], "Junction delay"),
  ("Control", "Traffic Signals", "Traffic Signals", "TRAFFIC SIGNAL / TrafficSignal / Traffic Light Post", "Point", "Primary", ["signal_id|text|Id", "type|text|Fixed/Adaptive", "status|text|Working/Faulty"], "Signal coverage"),
  ("Control", "CCTV", "CCTV Data", "CCTV / PWD Camera", "Point", "Support", ["camera_type|text|ANPR/Surveillance"], "Enforcement coverage"),
  ("Control", "Building & Settlements", "Building & Settlements", "OVER SPEED CAMERA LOCATION / CCTV LOCATION", "Point", "Support", ["status|text|Status"], "Speed enforcement"),
  ("Safety", "PWD Issue Reports", "Dark spot", "Dark spot", "Point", "Primary", ["reported_on|date|Date"], "Night-time risk"),
  ("Safety", "PWD", "PWD Transportation", "Zebra Crossing / Foot Overbridge / Subway / Footpath", "Point/Line", "Primary", ["condition|text|Condition"], "Pedestrian safety provision"),
  ("Parking", "PWD", "PWD Transportation", "Vehicle Parking Area / Truck Parking / Truck Terminal", "Polygon", "Primary", ["bays|int|Capacity", "type|text|On/Off street"], "Parking supply"),
  ("Parking", "NDMC", "NDMC", "Parking / Boom Barrier Entry / Parking Led Board Neptune / Auto pay Station", "Point", "Primary", ["bays|int|Bays", "occupancy_pct|float|Peak occupancy"], "Parking supply & utilisation"),
  ("Demand", "Land Use Land Cover", "Land Use Land Cover Data", "PermanentMarketArea / Agriculture Mandis", "Polygon", "Primary", ["area_sqm|float|Area"], "Trip / parking demand"),
  ("Demand", "Building & Settlements", "Building & Settlements", "SHOPPING COMPLEX / SCHOOLS / GOVERNMENT HOSPITAL / MARRIAGE CHUNK", "Point", "Primary", ["capacity|int|Capacity"], "Trip attractors"),
  ("Demand", "Road and Transport", "Metro", "Metro Station and metro Route", "Point", "Support", ["daily_ridership|int|Ridership"], "Station-area congestion"),
  ("Transit", "Road and Transport", "Road", "Bus Stop / Bus Terminal / BRTS Corridor", "Point/Line", "Support", ["routes|int|Routes"], "Bus bay conflicts"),
  ("Enforcement", "Functional Area (Boundary)", "Functional Area", "DELHI POLICE STATION BOUNDARY / DELHI POLICE DISTRICT BOUNDARY", "Polygon", "Context", ["ps_name|text|Traffic circle / PS"], "Roll-up to traffic circle (who acts)"),
  ("Grievance", "PWD Issue Reports", "Grievance", "Pothole / Street Light", "Point", "Support", ["status|text|Status"], "Capacity reduction / risk"),
 ] + COMMON,
 "gaps": ["Delhi Traffic Police accident blackspots (open: data.gov.in)", "Traffic volume counts / speed (Google/HERE/ITMS)", "Parking occupancy (MCD parking app)"],
},
# ==========================================================================
"UC8": {
 "name": "Solid Waste, Dumping and Dumpsite Remediation",
 "question": ("Which grids contain recurring waste-dumping locations or major dumpsites, and what waste collection, "
              "enforcement and remediation interventions are needed?"),
 "implemented": False,
 "outputs": [
   ("Dumping Recurrence Index", "Repeat GVP/illegal dumping detected across drone/satellite epochs"),
   ("Collection Coverage Gap", "Bins & dhalao per 1000 pop, distance to FCTS, unserved population"),
   ("Dumpsite Remediation Priority", "Legacy waste (MT), height, proximity to drains/waterbodies/habitation, biomining progress"),
   ("Intervention list", "New bins/dhalao, CCTV enforcement, beautification of GVPs, biomining, C&D processing"),
 ],
 "layers": [
  ("Sites", "Append Layers Group", "MCD Solid Waste Sites", "Solid Waste Dumping and Sanitary Landfill", "Polygon", "Primary", ["site_name|text|Ghazipur/Bhalswa/Okhla", "area_ha|float|Area", "height_m|float|Height", "legacy_waste_mt|float|Legacy waste", "biomined_pct|float|Progress"], "Remediation priority"),
  ("Sites", "Append Layers Group", "MCD Solid Waste Sites", "Solid Waste Collection Point", "Point", "Primary", ["gvp_id|text|Id", "first_detected|date|Date", "recurrence_count|int|Detections", "volume_tpd|float|Waste"], "Recurring dumping hotspot"),
  ("Sites", "Append Layers Group", "MCD Solid Waste Sites", "Construction and Demolition (C&D) Waste Site", "Point", "Primary", ["volume_tpd|float|Waste", "authorised|bool|Y/N"], "C&D dumping"),
  ("Collection", "Append Layers Group", "MCD Solid Waste Sites", "Dustbin Location / Fixed Compactor Transfer Station (FCTS)", "Point", "Primary", ["capacity_tpd|float|Capacity", "status|text|Status"], "Collection coverage"),
  ("Collection", "Building & Settlements", "Building & Settlements", "DHALAO", "Point", "Primary", ["capacity_t|float|Capacity"], "Secondary collection"),
  ("Collection", "NDMC", "NDMC", "DustBins / Double Dustbin / Underground Bins / SS Twinbin / Litterbins / Trolly Data", "Point", "Primary", ["capacity_l|float|Litres"], "Bin density"),
  ("Processing", "NDMC", "NDMC", "Compost Pit / Biogas Plant / C & D Waste", "Point", "Support", ["capacity_tpd|float|Capacity"], "Decentralised processing"),
  ("Detection", "Drone Images", "Drone Images", "Drone Grid / Grid ORI", "Raster", "Primary", ["capture_date|date|Date"], "AI detection of dumping (multi-epoch)"),
  ("Detection", "Append Layers Group", "Wasteland", "Wasteland Identified Through Satellite Imagery", "Polygon", "Support", ["area_ha|float|Area"], "Open-dumping prone land"),
  ("Receptors", "I&FC", "Hydrography", "Lake / POND / Stream / 1976 DMP Natural Drains", "Polygon/Line", "Primary", ["wb_name|text|Name"], "Dumping near water"),
  ("Receptors", "Functional Area (Boundary)", "Functional Area", "SLUM BOUNDARY / UNAUTHORISED COLONY BOUNDARY", "Polygon", "Support", ["population|int|Pop"], "Under-served settlements"),
  ("Demand", "Land Use Land Cover", "Land Use Land Cover Data", "PermanentMarketArea / Agriculture Mandis", "Polygon", "Support", ["area_sqm|float|Area"], "Bulk waste generators"),
  ("Enforcement", "CCTV", "CCTV Data", "CCTV", "Point", "Support", ["camera_type|text|Type"], "Enforcement coverage near GVP"),
  ("Sanitation", "Building & Settlements", "Building & Settlements", "PUBLIC TOILET / JAN SUVIDHA COMPLEX", "Point", "Support", ["seats|int|Seats", "functional|bool|Y/N"], "Open defecation / sanitation gap near GVPs"),
 ] + COMMON,
 "gaps": ["MCD 311 app complaints (garbage)", "Ward-wise waste generation TPD (MCD SWM)"],
},
}


# --------------------------------------------------------------------------
# One row per individual PMGS layer (layer groups like "A / B / C" are split)
# --------------------------------------------------------------------------
ROLE_RANK = {"Primary": 0, "Constraint": 1, "Support": 2, "Context": 3}


def pmgs_index():
    """{(department, layer): {"geometry", "theme", "uc": {UC: {"role","attributes","indicator"}}}} in spec order."""
    import re
    out, keymap = {}, {}
    for uc, d in USE_CASES.items():
        for theme, dep, tab, layer, geom, role, attrs, ind in d["layers"]:
            for tok in [t.strip() for t in re.split(r"\s*/\s*|\s*\.\.\.\s*", layer) if t.strip()]:
                nk = (re.sub(r"[^a-z0-9]", "", dep.lower()), re.sub(r"[^a-z0-9]", "", tok.lower()))
                key = keymap.setdefault(nk, (dep, tok))
                e = out.setdefault(key, {"geometry": geom, "theme": theme, "uc": {}})
                names = [a.split("|")[0] for a in attrs]
                if uc in e["uc"]:
                    cur = e["uc"][uc]
                    if ROLE_RANK[role] < ROLE_RANK[cur["role"]]:
                        cur["role"] = role
                    cur["attributes"] += [n for n in names if n not in cur["attributes"]]
                else:
                    e["uc"][uc] = {"role": role, "attributes": names, "indicator": ind}
    return out
