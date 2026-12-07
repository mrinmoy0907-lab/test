/* Delhi Urban Observatory - National Spatial Grid dashboard (runs from file:// or localhost) */
(function () {
  "use strict";
  const DATA = { UC1: window.DATA_UC1, UC5: window.DATA_UC5, UC6: window.DATA_UC6 };
  const CLASS_COL = { Critical: "#b2182b", High: "#ef6548", Medium: "#fdbb84", Low: "#e4e9ee" };
  const RISK = ["#fff5eb", "#fdd0a2", "#fd8d3c", "#d94801", "#7f2704"];
  const GOOD = ["#f7fcf5", "#c7e9c0", "#74c476", "#238b45", "#00441b"];
  const CAT = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2", "#17becf", "#bcbd22", "#7f7f7f",
               "#393b79", "#ad494a", "#637939", "#8c6d31", "#843c39", "#7b4173", "#3182bd", "#e6550d", "#31a354", "#756bb1"];
  const TOD_COL = { "A - Ready for TOD redevelopment": "#1a9850", "B - High potential, infrastructure first": "#91cf60",
    "C - Infill / densification": "#fee08b", "D - Saturated: improve access & public realm": "#fc8d59",
    "Outside influence zone": "#eeeeee" };
  const GAP_COL = { "Water supply": "#2b8cbe", "Sewerage": "#8c510a", "Storm water": "#6a51a3" };
  const PROJ_COL = {};
  const REF_STYLE = {
    natural_drains: { color: "#8c510a", weight: 3 }, river_center_line: { color: "#0571b0", weight: 5 },
    stp: { color: "#5e3c99", r: 7 }, cetp: { color: "#e66101", r: 6 }, dsiidc_industrial_areas: { color: "#a50f15", fill: 0.15 },
    flood_boundary_levels: { color: "#2b8cbe", fill: 0.05, weight: 1 }, flood_inundation_sar: { color: "#0868ac", fill: 0.25, weight: 1 },
    water_logging_locations: { color: "#08519c", r: 4 }, floodplain_ozone: { color: "#41b6c4", fill: 0.15, weight: 1 },
    water_harvesting_structures: { color: "#238b45", r: 3 }, tube_wells: { color: "#6baed6", r: 2.5 }, solid_waste_sites: { color: "#654321", r: 3 },
    metro_routes: { color: "#444", weight: 4, useProp: "colour" }, metro_stations: { color: "#222", r: 5 }, rrts_stations: { color: "#d7301f", r: 7 },
    railway_stations: { color: "#000", r: 4 }, land_parcels: { color: "#7a0177", fill: 0.35, weight: 1 }, asi_monuments: { color: "#b8860b", r: 7 },
    forest_ridge: { color: "#006d2c", fill: 0.3, weight: 1 }, bus_stops: { color: "#e7298a", r: 2 }, taxi_auto_stand: { color: "#66a61e", r: 3 },
    parking_areas: { color: "#525252", r: 3 }, ev_charging: { color: "#1b9e77", r: 3 }, smart_bike_docks: { color: "#d95f02", r: 3 },
    underground_reservoir: { color: "#2171b5", r: 6 }, water_treatment_plant: { color: "#084594", r: 8 }, sewage_pumping_station: { color: "#807dba", r: 4 }
  };
  // short labels for the indicator list
  const SHORT = { priority_class: "Priority class", WPS: "Priority score", PLI: "Pollution load", TGI: "Treatment gap", FRI: "Flood risk",
    GRP: "Recharge potential", primary_project: "Project type", untreated_sewage_mld: "Untreated sewage", sewer_coverage_pct: "Sewer coverage",
    serving_stp: "STP command", waterlogging_spots: "Water-logging", gw_level_mbgl: "Groundwater depth", TOD_class: "TOD class", MIZ: "Influence zone",
    DPI: "Development potential", IRI: "Infra readiness", MCG: "Connectivity gap", additional_bua_lakh_sqm: "Extra floor area",
    developable_land_ha: "Developable land", existing_far: "Existing FAR", water_supply_lpcd: "Water supply lpcd", dist_station_m: "Distance to station",
    gap_class: "Gap class", USGI: "Utility gap score", WGI: "Water gap", SGI: "Sewer gap", DGI: "Storm-drain gap", dominant_gap: "Dominant gap",
    capacity_deficit_cumecs: "Drain deficit", serving_ugr: "UGR command", est_cost_cr: "Indicative cost" };
  // headline numbers (label, regex on Summary row, unit, divisor, colour)
  const KPI = {
    UC1: [["Untreated sewage", /Untreated sewage/, "MLD", 1, "#d94801"], ["Unsewered people", /Unsewered/, "lakh", 1e5, "#8c510a"],
          ["STPs overloaded", /STPs overloaded/, "of 20", 1, "#5e3c99"], ["Critical cells", /Critical grids/, "", 1, "#b2182b"],
          ["Projects", /Projects identified/, "", 1, "#0f3b5f"], ["Indicative cost", /indicative cost/, "₹ Cr", 1, "#1a9850"]],
    UC5: [["Stations", /Stations analysed/, "", 1, "#0f3b5f"], ["People within 800 m", /Population within/, "lakh", 1e5, "#2b8cbe"],
          ["Vacant + public land", /Vacant/, "ha", 1, "#7a0177"], ["Extra floor area", /Additional built-up/, "lakh m²", 1, "#1a9850"],
          ["Class A cells (ready)", /Class A/, "", 1, "#1a9850"], ["Constrained cells", /Constrained/, "", 1, "#9e9ac8"]],
    UC6: [["Average supply", /avg supply/, "lpcd", 1, "#2b8cbe"], ["Below 100 lpcd", /below 100/, "lakh", 1e5, "#d94801"],
          ["Unsewered people", /Unsewered/, "lakh", 1e5, "#8c510a"], ["Drain overflow cells", /runoff/, "", 1, "#6a51a3"],
          ["Critical cells", /Critical grids/, "", 1, "#b2182b"], ["Indicative cost", /capex/, "₹ Cr", 1, "#1a9850", "Quantities_Cost"]]
  };

  let uc = "UC1", D, F, indKey, weights = {}, override = {}, rects = [], cellsLayer, wardLayer, refOn = {}, refLayerObjs = {}, selected = null, highlight = null;
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const fmt = (v) => v === null || v === undefined || v === "" ? "-" : (typeof v === "number" ? (Math.abs(v) >= 1000 ? v.toLocaleString("en-IN", { maximumFractionDigits: 0 }) : +v.toFixed(2)) : String(v));
  const fmtK = (v) => v >= 100 ? Math.round(v).toLocaleString("en-IN") : (+v.toFixed(1)).toLocaleString("en-IN");

  // ------------------------------------------------------------------ map
  const map = L.map("map", { preferCanvas: true, zoomControl: true }).setView([28.64, 77.12], 11);
  const osm = L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "&copy; OpenStreetMap" });
  const carto = L.tileLayer("https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png", { maxZoom: 19, attribution: "&copy; OpenStreetMap &copy; CARTO" });
  carto.addTo(map);
  window.NSG_MAP = map;
  L.control.layers({ "Light": carto, "OpenStreetMap": osm, "No basemap (offline)": L.layerGroup() }, {}, { position: "topright" }).addTo(map);
  L.control.scale({ imperial: false, position: "bottomright" }).addTo(map);
  const renderer = L.canvas({ padding: 0.3 });
  L.geoJSON(window.BASE_LAYERS.boundary, { style: { color: "#0f3b5f", weight: 2.5, fill: false }, interactive: false }).addTo(map);
  wardLayer = L.geoJSON(window.BASE_LAYERS.wards, { style: { color: "#555", weight: 0.6, fill: false, dashArray: "2,3" }, interactive: false });

  // ------------------------------------------------------------------ helpers
  function val(i, key) { if (override[key]) return override[key][i]; return D.rows[i][F[key]]; }
  function ramp(pal, t) { t = Math.max(0, Math.min(1, t)); const k = Math.min(pal.length - 2, Math.floor(t * (pal.length - 1))); const f = t * (pal.length - 1) - k; return mix(pal[k], pal[k + 1], f); }
  function mix(a, b, f) { const pa = hex(a), pb = hex(b); return "rgb(" + pa.map((x, i) => Math.round(x + (pb[i] - x) * f)).join(",") + ")"; }
  function hex(h) { h = h.replace("#", ""); return [0, 2, 4].map(i => parseInt(h.substr(i, 2), 16)); }
  function percentile(arr, p) { const a = arr.filter(x => x !== null && !isNaN(x)).sort((x, y) => x - y); if (!a.length) return 0; return a[Math.min(a.length - 1, Math.floor(p / 100 * a.length))]; }
  function cellBounds(r, c) {
    const g = D.grid, x0 = g.X0 + c * g.CELL, y0 = g.Y0 + r * g.CELL;
    return [[y0 / g.KY + g.LAT0, x0 / g.KX + g.LON0], [(y0 + g.CELL) / g.KY + g.LAT0, (x0 + g.CELL) / g.KX + g.LON0]];
  }
  const indicator = () => D.indicators.find(x => x.key === indKey);
  const clsInd = () => D.indicators.find(x => x.type === "class");
  function counts(key) { const c = {}; D.rows.forEach((_, i) => { const v = val(i, key); if (v) c[v] = (c[v] || 0) + 1; }); return c; }
  function swatch(ind) {
    if (ind.type === "class") return `linear-gradient(90deg,${Object.values(CLASS_COL).join(",")})`;
    if (ind.type === "category") return `linear-gradient(90deg,${CAT.slice(0, 5).join(",")})`;
    const pal = (ind.palette || "").startsWith("green") ? GOOD : RISK;
    return `linear-gradient(90deg,${(ind.palette === "green_rev" ? [...pal].reverse() : pal).join(",")})`;
  }

  // ------------------------------------------------------------------ colour logic
  let catColors = {}, numRange = [0, 1];
  function prepareScale() {
    const ind = indicator();
    catColors = {};
    if (ind.type === "category") {
      const c = counts(ind.key);
      Object.keys(c).sort((a, b) => c[b] - c[a]).forEach((k, j) => {
        catColors[k] = TOD_COL[k] || GAP_COL[k] || (k.startsWith("Constrained") ? "#9e9ac8" : k.startsWith("Monitor") || k === "Outside" ? "#eeeeee" : CAT[j % CAT.length]);
      });
    } else if (ind.type === "num") {
      const arr = D.rows.map((_, i) => val(i, ind.key));
      numRange = [percentile(arr, 2), percentile(arr, 98)];
    }
  }
  function colorOf(i) {
    const ind = indicator(), v = val(i, ind.key);
    if (ind.type === "class") return CLASS_COL[v] || "#ccc";
    if (ind.type === "category") return catColors[v] || "#eeeeee";
    if (v === null || v === undefined) return "#ddd";
    const pal = (ind.palette || "").startsWith("green") ? GOOD : RISK;
    let t = ind.type === "score" ? v / 100 : (v - numRange[0]) / ((numRange[1] - numRange[0]) || 1);
    if (ind.palette === "green_rev") t = 1 - t;
    return ramp(pal, t);
  }
  function isLow(i) {
    const cls = clsInd();
    if (cls) return val(i, cls.key) === "Low";
    if (F.MIZ !== undefined) return val(i, "MIZ") === "Outside";
    return false;
  }

  // ------------------------------------------------------------------ render map
  function drawCells() {
    if (cellsLayer) map.removeLayer(cellsLayer);
    rects = [];
    cellsLayer = L.layerGroup();
    D.rows.forEach((row, i) => {
      const rc = L.rectangle(cellBounds(row[0], row[1]), { renderer, stroke: false, fillOpacity: 0.8, fillColor: "#ccc" });
      rc.on("click", () => showInfo(i));
      rc.bindTooltip(() => `<b>${esc(val(i, "ward_name"))}</b><br>${esc(SHORT[indKey] || indicator().label)}: <b>${esc(fmt(val(i, indKey)))}</b>`, { sticky: true, opacity: 0.92 });
      rects.push(rc);
      cellsLayer.addLayer(rc);
    });
    cellsLayer.addTo(map);
    recolor();
  }
  function recolor() {
    prepareScale();
    const op = +$("opacity").value, hide = $("hideLow").checked;
    rects.forEach((rc, i) => rc.setStyle({ fillColor: colorOf(i), fillOpacity: hide && isLow(i) ? 0 : op }));
    drawLegend();
  }
  function drawLegend() {
    const ind = indicator(), el = $("legend");
    $("legendTitle").textContent = SHORT[ind.key] || ind.label;
    if (ind.type === "class") {
      const c = counts(ind.key);
      el.innerHTML = Object.entries(CLASS_COL).map(([k, col]) => `<div class="lg-item"><span class="lg-sw" style="background:${col}"></span>${k}<b>${fmt(c[k] || 0)}</b></div>`).join("");
    } else if (ind.type === "category") {
      const c = counts(ind.key);
      el.innerHTML = Object.entries(catColors).slice(0, 12).map(([k, col]) => `<div class="lg-item"><span class="lg-sw" style="background:${col}"></span><span>${esc(k.replace(/ - .*/, "").replace(/^Constrained \((.*)\)$/, "No-build: $1"))}</span><b>${fmt(c[k])}</b></div>`).join("");
    } else {
      const lo = ind.type === "score" ? 0 : numRange[0], hi = ind.type === "score" ? 100 : numRange[1];
      el.innerHTML = `<div class="lg-ramp" style="background:${swatch(ind)}"></div><div class="lg-scale"><span>${fmt(lo)}</span><span>${fmt((lo + hi) / 2)}</span><span>${fmt(hi)}</span></div>`;
    }
  }
  function setupIndicators() {
    $("indicators").innerHTML = D.indicators.map((x, j) => `<button class="ind ${x.key === indKey ? "on" : ""} ${j && x.type !== "score" && D.indicators[j - 1].type === "score" ? "sep" : ""}" data-k="${x.key}" title="${esc(x.label)}"><i style="background:${swatch(x)}"></i>${esc(SHORT[x.key] || x.label)}</button>`).join("");
    $("indicators").querySelectorAll("button").forEach(b => b.onclick = () => { indKey = b.dataset.k; setupIndicators(); recolor(); });
  }

  // ------------------------------------------------------------------ weights
  function setupWeights() {
    const comp = D.indicators.find(x => x.weights);
    if (!comp) { $("weightsCard").hidden = true; return; }
    $("weightsCard").hidden = false;
    weights = Object.assign({}, comp.weights);
    const m = comp.component_map || {};
    $("weights").innerHTML = Object.keys(weights).map(k => `<div class="w-row"><span>${m[k] || k}</span><input type="range" min="0" max="1" step="0.05" value="${weights[k]}" data-k="${k}"><span id="wv_${k}">${weights[k].toFixed(2)}</span></div>`).join("");
    $("weights").querySelectorAll("input").forEach(inp => inp.oninput = () => { weights[inp.dataset.k] = +inp.value; $("wv_" + inp.dataset.k).textContent = (+inp.value).toFixed(2); rescore(comp); });
    $("resetW").onclick = () => { override = {}; setupWeights(); recolor(); renderTable(); refreshSide(); };
  }
  function rescore(comp) {
    const m = comp.component_map || {}, tot = Object.values(weights).reduce((a, b) => a + b, 0) || 1;
    const s = D.rows.map(r => Object.entries(weights).reduce((acc, [k, w]) => acc + w * (r[F[m[k] || k]] || 0), 0) / tot);
    override[comp.key] = s.map(v => +v.toFixed(1));
    const cls = clsInd();
    if (cls) {
      const q95 = percentile(s, 95), q85 = percentile(s, 85), q60 = percentile(s, 60);
      override[cls.key] = s.map(v => v >= q95 ? "Critical" : v >= q85 ? "High" : v >= q60 ? "Medium" : "Low");
    }
    recolor();
    refreshSide();
  }

  // ------------------------------------------------------------------ KPI strip
  function drawKpis() {
    $("kpis").innerHTML = KPI[uc].map(([lab, re, unit, div, col, tbl]) => {
      const row = D.tables[tbl || "Summary"].rows.find(r => re.test(r[0]));
      const v = row ? row[1] / div : 0;
      return `<div class="kpi" style="--c:${col}"><b>${fmtK(v)}<small>${unit}</small></b><span>${lab}</span></div>`;
    }).join("");
  }

  // ------------------------------------------------------------------ charts (right panel)
  function hbars(title, sub, items, opt = {}) {
    const max = opt.max || Math.max(...items.map(x => x.v), 1);
    const id = "c" + Math.random().toString(36).slice(2, 8);
    const h = `<div class="chart" id="${id}"><h4>${title}${sub ? `<small>${sub}</small>` : ""}</h4>` + items.map((x, j) =>
      `<div class="hb ${x.go ? "click" : ""}" data-j="${j}"><span title="${esc(x.l)}">${esc(x.l)}</span><div class="tr"><div class="fl" style="width:${Math.min(100, x.v / max * 100)}%;background:${x.c || "#0f3b5f"}"></div>${opt.ref ? `<div class="ref" style="left:${opt.ref / max * 100}%"></div>` : ""}</div><b>${x.t ?? fmtK(x.v)}</b></div>`).join("") + `</div>`;
    return { h, bind: () => { const el = $(id); if (el) el.querySelectorAll(".hb.click").forEach(r => r.onclick = () => items[+r.dataset.j].go()); } };
  }
  function stacked(title, sub, parts) {
    const tot = parts.reduce((a, p) => a + p.v, 0) || 1;
    return { h: `<div class="chart"><h4>${title}${sub ? `<small>${sub}</small>` : ""}</h4><div class="stack">${parts.map(p => `<div style="flex:${p.v};background:${p.c}" title="${esc(p.l)}: ${p.v}"></div>`).join("")}</div><div class="sleg">${parts.map(p => `<span><i style="background:${p.c}"></i>${esc(p.l)} <b>${fmt(p.v)}</b> <span class="mut">${Math.round(p.v / tot * 100)}%</span></span>`).join("")}</div></div>`, bind: () => {} };
  }
  function classStack(title) {
    const c = counts(clsInd().key);
    return stacked(title, "cells", Object.keys(CLASS_COL).map(k => ({ l: k, v: c[k] || 0, c: CLASS_COL[k] })));
  }
  const tbl = (n) => D.tables[n];
  const goRow = (n, r) => () => zoomToRow(tbl(n).columns, r);
  function scatter() {
    const iD = F.DPI, iI = F.IRI, iC = F.TOD_class, iM = F.MIZ;
    const pts = D.rows.map((r, i) => [r, i]).filter(([r]) => r[iM] && !r[iM].startsWith("Outside") && !r[iM].startsWith("Extended"));
    const W = 330, H = 220, m = 26;
    const x = v => m + v / 100 * (W - m - 6), y = v => H - m - v / 100 * (H - m - 6);
    const dots = pts.map(([r, i]) => `<circle cx="${x(r[iD]).toFixed(1)}" cy="${y(r[iI]).toFixed(1)}" r="3" fill="${TOD_COL[r[iC]] || "#9e9ac8"}" fill-opacity=".85" data-i="${i}"/>`).join("");
    const h = `<div class="chart"><h4>Potential vs readiness<small>cells within 800 m</small></h4><svg class="scat" id="scat" viewBox="0 0 ${W} ${H}">
      <rect x="${x(50)}" y="${y(100)}" width="${x(100) - x(50)}" height="${y(50) - y(100)}" fill="#1a9850" opacity=".07"/>
      <line x1="${x(50)}" x2="${x(50)}" y1="${y(0)}" y2="${y(100)}" stroke="#bbb" stroke-dasharray="3 3"/><line x1="${x(0)}" x2="${x(100)}" y1="${y(50)}" y2="${y(50)}" stroke="#bbb" stroke-dasharray="3 3"/>
      <line x1="${m}" x2="${W - 6}" y1="${y(0)}" y2="${y(0)}" stroke="#999"/><line x1="${m}" x2="${m}" y1="${y(0)}" y2="${y(100)}" stroke="#999"/>
      ${dots}
      <text x="${W - 8}" y="${H - 8}" text-anchor="end">Development potential →</text>
      <text x="12" y="${y(100) + 2}" transform="rotate(-90 12 ${y(100) + 2})" text-anchor="end">Readiness →</text>
      <text x="${x(98)}" y="${y(96)}" text-anchor="end" style="fill:#1a9850;font-weight:600">Ready for TOD</text>
      <text x="${x(98)}" y="${y(4)}" text-anchor="end" style="fill:#d94801;font-weight:600">Fix infra first</text></svg></div>`;
    return { h, bind: () => { const s = $("scat"); if (s) s.onclick = e => { const i = e.target.dataset && e.target.dataset.i; if (i) { const k = +i; map.setView(cellBounds(D.rows[k][0], D.rows[k][1])[0], 14); showInfo(k); } }; } };
  }
  function insights() {
    let parts = [];
    if (uc === "UC1") {
      const stp = tbl("STP_Gap").rows.slice().sort((a, b) => b[8] - a[8]).slice(0, 8);
      const dr = tbl("Drain_Pollution").rows.slice().sort((a, b) => b[10] - a[10]).slice(0, 7);
      const pc = {}; tbl("Projects").rows.forEach(r => { const k = r[2].replace(/ \+.*/, "").replace("network ", ""); pc[k] = (pc[k] || 0) + r[12]; });
      parts = [classStack("Priority class"),
        hbars("STP load", "% of capacity · line = 100%", stp.map(r => ({ l: r[0].replace(" STP", ""), v: r[8], t: Math.round(r[8]) + "%", c: r[8] > 100 ? "#d94801" : "#74c476", go: goRow("STP_Gap", r) })), { ref: 100 }),
        hbars("Drain pollution", "BOD t/day", dr.map(r => ({ l: r[0].replace(/ Drain.*| \(.*\)/, ""), v: r[10], c: /Untapped/i.test(r[5]) ? "#b2182b" : "#fd8d3c", go: goRow("Drain_Pollution", r) }))),
        hbars("Project cost by type", "₹ Cr", Object.entries(pc).sort((a, b) => b[1] - a[1]).map(([k, v]) => ({ l: k, v, c: "#0f3b5f" })))];
    } else if (uc === "UC5") {
      const cs = tbl("Class_Summary").rows;
      const st = tbl("Station_Ranking").rows.slice(0, 10);
      const grp = { A: 0, B: 0, C: 0, D: 0, X: 0 };
      cs.forEach(r => { const k = r[0][0]; grp[k === "C" && r[0].startsWith("Constrained") ? "X" : k] += r[1]; });
      parts = [stacked("TOD class", "cells within 800 m", [{ l: "A ready", v: grp.A, c: "#1a9850" }, { l: "B infra first", v: grp.B, c: "#91cf60" }, { l: "C infill", v: grp.C, c: "#fee08b" }, { l: "D saturated", v: grp.D, c: "#fc8d59" }, { l: "No-build", v: grp.X, c: "#9e9ac8" }]),
        scatter(),
        hbars("Top stations", "TOD score", st.map(r => ({ l: r[1], v: r[17], c: TOD_COL[r[15]] || "#9e9ac8", go: goRow("Station_Ranking", r) })), { max: 100 })];
    } else {
      const dg = counts("dominant_gap");
      const q = tbl("Quantities_Cost").rows.filter(r => /km/.test(r[0]));
      const ug = {}; tbl("UGR_Command").rows.forEach(r => ug[r[9]] = (ug[r[9]] || 0) + 1);
      const stp = tbl("STP_Command").rows.slice().sort((a, b) => b[3] - a[3]).slice(0, 6);
      parts = [classStack("Gap class"),
        stacked("Dominant gap", "cells", Object.keys(GAP_COL).map(k => ({ l: k, v: dg[k] || 0, c: GAP_COL[k] }))),
        hbars("Works needed", "km, Critical + High cells", q.map(r => ({ l: r[0].replace(/ \(km\)/, ""), v: r[1], c: /water|pipe/i.test(r[0]) ? "#2b8cbe" : /sewer/i.test(r[0]) ? "#8c510a" : "#6a51a3" }))),
        stacked("UGR command areas", "by supply status", [{ l: "Severe deficit", v: ug["Severe deficit"] || 0, c: "#b2182b" }, { l: "Deficit", v: ug["Deficit"] || 0, c: "#fd8d3c" }, { l: "Adequate", v: ug["Adequate"] || 0, c: "#74c476" }]),
        hbars("STP load", "% of capacity", stp.map(r => ({ l: r[0].replace(" STP", ""), v: r[3], t: Math.round(r[3]) + "%", c: r[3] > 100 ? "#d94801" : "#74c476", go: goRow("STP_Command", r) })), { ref: 100 })];
    }
    $("info").innerHTML = parts.map(p => p.h).join("");
    parts.forEach(p => p.bind());
  }
  function refreshSide() { if (selected !== null) showInfo(selected); else insights(); }

  // ------------------------------------------------------------------ cell detail
  function gauge(v, col) {
    const a = Math.PI * (1 - Math.max(0, Math.min(100, v)) / 100), cx = 60, cy = 62, r = 50;
    const x = cx + r * Math.cos(a), y = cy - r * Math.sin(a);
    return `<svg viewBox="0 0 120 70"><path d="M10 62 A50 50 0 0 1 110 62" fill="none" stroke="#eef1f4" stroke-width="12" stroke-linecap="round"/>
      <path d="M10 62 A50 50 0 0 1 ${x.toFixed(1)} ${y.toFixed(1)}" fill="none" stroke="${col}" stroke-width="12" stroke-linecap="round"/>
      <text x="60" y="58" text-anchor="middle" font-size="22" font-weight="700" fill="#14212e">${Math.round(v)}</text></svg>`;
  }
  function showInfo(i) {
    selected = i;
    if (highlight) map.removeLayer(highlight);
    highlight = L.rectangle(cellBounds(D.rows[i][0], D.rows[i][1]), { color: "#000", weight: 2.5, fill: false }).addTo(map);
    const scoreInds = D.indicators.filter(x => x.type === "score");
    const comp = D.indicators.find(x => x.weights) || scoreInds[0];
    const subs = scoreInds.filter(x => x !== comp);
    const cls = clsInd() || D.indicators.find(x => x.key === "TOD_class");
    const cv = cls ? String(val(i, cls.key)) : "";
    const bc = CLASS_COL[cv] || TOD_COL[cv] || "#9e9ac8";
    const recKey = ["all_recommendations", "intervention_package", "recommended_actions"].find(k => F[k] !== undefined);
    const recs = recKey ? String(val(i, recKey) || "").split(/ \| |; /).filter(Boolean) : [];
    const cost = F.est_cost_cr !== undefined ? val(i, "est_cost_cr") : null;
    const skip = new Set(["row", "col", recKey]);
    const cv0 = val(i, comp.key) || 0;
    let h = `<div class="chart"><div class="cell-head"><div><h3>${esc(val(i, "ward_name"))}</h3><span class="mut">${esc(val(i, "grid_id"))} · ${fmt(val(i, "population_2026"))} people</span>
      ${cv ? `<span class="badge" style="background:${bc};color:${/Low|Medium|^C|^B|Outside/.test(cv) ? "#333" : "#fff"}">${esc(cv.replace(/ - .*/, ""))}</span>` : ""}</div>
      <button class="lnk" id="closeInfo">Overview</button></div></div>
      <div class="chart"><h4>${esc(SHORT[comp.key] || comp.label)}</h4><div class="gauge">${gauge(cv0, ramp(comp.palette === "green" ? GOOD : RISK, cv0 / 100))}<div>`;
    h += subs.map(s => { const v = val(i, s.key) || 0; return `<div class="hb" style="grid-template-columns:44px 1fr 30px"><span>${s.key}</span><div class="tr"><div class="fl" style="width:${v}%;background:${ramp(s.palette === "green" ? GOOD : RISK, v / 100)}"></div></div><b>${Math.round(v)}</b></div>`; }).join("");
    h += `</div></div></div>`;
    if (recs.length) h += `<div class="chart"><h4>Actions${cost ? `<small>₹ ${fmt(cost)} Cr</small>` : ""}</h4><ul class="acts">${recs.map(r => `<li>${esc(r.replace(/^(LU|INF|MM):\s*/, ""))}</li>`).join("")}</ul></div>`;
    h += `<div class="chart"><details><summary>All ${D.fields.length - 3} attributes</summary><table class="attr">${D.fields.filter(f => !skip.has(f)).map(f => `<tr><td>${esc(f)}</td><td>${esc(fmt(val(i, f)))}</td></tr>`).join("")}</table></details></div>`;
    $("info").innerHTML = h;
    $("closeInfo").onclick = () => { selected = null; if (highlight) { map.removeLayer(highlight); highlight = null; } insights(); };
  }

  // ------------------------------------------------------------------ tables
  let curTable = null, sortCol = null, sortDir = 1;
  function setupTables() {
    const names = Object.keys(D.tables).filter(n => n !== "Summary");
    $("tblTabs").innerHTML = names.map((n, j) => `<button data-t="${n}" class="${j === 0 ? "active" : ""}">${n.replace(/_/g, " ")}</button>`).join("");
    $("tblTabs").querySelectorAll("button").forEach(b => b.onclick = () => { $("tblTabs").querySelectorAll("button").forEach(x => x.classList.remove("active")); b.classList.add("active"); curTable = b.dataset.t; sortCol = null; renderTable(); });
    curTable = names[0]; sortCol = null; renderTable();
  }
  function renderTable() {
    const t = D.tables[curTable]; if (!t) return;
    let rows = t.rows.slice();
    if (sortCol !== null) rows.sort((a, b) => (a[sortCol] > b[sortCol] ? 1 : a[sortCol] < b[sortCol] ? -1 : 0) * sortDir);
    const vis = t.columns.map((c, j) => j).filter(j => !/grid_ids|centroid_/.test(t.columns[j]));
    $("tbl").innerHTML = `<thead><tr>${vis.map(j => `<th data-j="${j}">${esc(t.columns[j].replace(/_/g, " "))}${sortCol === j ? (sortDir > 0 ? " ▲" : " ▼") : ""}</th>`).join("")}</tr></thead><tbody>${rows.map((r, k) => `<tr data-k="${k}">${vis.map(j => `<td title="${esc(r[j])}">${esc(fmt(r[j]))}</td>`).join("")}</tr>`).join("")}</tbody>`;
    $("tbl").querySelectorAll("th").forEach(th => th.onclick = () => { const j = +th.dataset.j; sortDir = sortCol === j ? -sortDir : -1; sortCol = j; renderTable(); });
    $("tbl").querySelectorAll("tbody tr").forEach(tr => tr.onclick = () => zoomToRow(t.columns, rows[+tr.dataset.k]));
  }
  function zoomToRow(cols, r) {
    const get = (c) => r[cols.indexOf(c)];
    const ring = (idxs, pad) => { if (highlight) map.removeLayer(highlight); highlight = L.featureGroup(idxs.map(i => L.rectangle(cellBounds(D.rows[i][0], D.rows[i][1]), { color: "#000", weight: 2, fill: false }))).addTo(map); map.fitBounds(highlight.getBounds().pad(pad)); };
    if (cols.includes("grid_ids")) {
      const ids = new Set(String(get("grid_ids")).split(";"));
      const idxs = D.rows.map((_, i) => i).filter(i => ids.has(val(i, "grid_id")));
      if (idxs.length) { ring(idxs, 0.4); showInfo(idxs[0]); return; }
    }
    if (cols.includes("grid_id")) { const i = D.rows.findIndex((_, k) => val(k, "grid_id") === get("grid_id")); if (i >= 0) { map.setView(cellBounds(D.rows[i][0], D.rows[i][1])[0], 14); showInfo(i); return; } }
    const nameCol = ["station", "stp_name", "ugr_name", "ward_name", "drain_name"].find(c => cols.includes(c));
    if (nameCol === "ward_name") { const idxs = D.rows.map((_, i) => i).filter(i => val(i, "ward_name") === get("ward_name")); if (idxs.length) ring(idxs, 0.3); return; }
    if (nameCol) {
      const keyMap = { station: "station_name", stp_name: "stp_name", ugr_name: "ugr_name", drain_name: "drain_name" };
      for (const lk of Object.keys(window.REF_LAYERS)) {
        const f = window.REF_LAYERS[lk].data.features.find(f => f.properties[keyMap[nameCol]] === get(nameCol));
        if (f) { const gj = L.geoJSON(f); map.fitBounds(gj.getBounds().pad(0.02), { maxZoom: 14 }); L.popup().setLatLng(gj.getBounds().getCenter()).setContent(`<b>${esc(get(nameCol))}</b>`).openOn(map); return; }
      }
    }
    if (cols.includes("centroid_lat")) map.setView([get("centroid_lat"), get("centroid_lon")], 13);
  }

  // ------------------------------------------------------------------ reference layers
  function setupRefLayers() {
    Object.values(refLayerObjs).forEach(l => map.removeLayer(l));
    refLayerObjs = {};
    $("refLayers").innerHTML = D.ref_layers.filter(k => window.REF_LAYERS[k]).map(k => {
      const s = REF_STYLE[k] || { color: "#333" };
      return `<label class="ref-item"><input type="checkbox" data-k="${k}" ${refOn[uc + k] ? "checked" : ""}><span class="ref-dot" style="background:${s.color}"></span>${esc(window.REF_LAYERS[k].label)}<span class="hint">${window.REF_LAYERS[k].data.features.length}</span></label>`;
    }).join("");
    $("refLayers").querySelectorAll("input").forEach(cb => { cb.onchange = () => toggleRef(cb.dataset.k, cb.checked); if (cb.checked) toggleRef(cb.dataset.k, true); });
  }
  function toggleRef(k, on) {
    refOn[uc + k] = on;
    if (!on) { if (refLayerObjs[k]) map.removeLayer(refLayerObjs[k]); return; }
    if (!refLayerObjs[k]) {
      const s = REF_STYLE[k] || { color: "#333", r: 4 };
      refLayerObjs[k] = L.geoJSON(window.REF_LAYERS[k].data, {
        style: f => ({ color: s.useProp ? f.properties[s.useProp] : s.color, weight: s.weight || 1.5, fillOpacity: s.fill || 0, fill: !!s.fill }),
        pointToLayer: (f, ll) => L.circleMarker(ll, { renderer, radius: s.r || 4, color: "#fff", weight: 1, fillColor: s.color, fillOpacity: 0.9 }),
        onEachFeature: (f, l) => l.bindPopup(`<b>${esc(window.REF_LAYERS[k].label)}</b><table class="attr">${Object.entries(f.properties).map(([a, b]) => `<tr><td>${esc(a)}</td><td>${esc(fmt(b))}</td></tr>`).join("")}</table>`)
      });
    }
    refLayerObjs[k].addTo(map);
  }

  // ------------------------------------------------------------------ use-case switch
  function loadUC(name) {
    uc = name; D = DATA[uc]; override = {}; selected = null;
    if (!D) { $("info").innerHTML = `<div class="chart">Data for ${uc} not found. Run run.bat first.</div>`; return; }
    F = {}; D.fields.forEach((f, j) => F[f] = j);
    indKey = D.indicators[0].key;
    if (highlight) { map.removeLayer(highlight); highlight = null; }
    drawKpis(); setupIndicators(); setupWeights(); drawCells(); setupTables(); setupRefLayers(); insights();
  }

  // ------------------------------------------------------------------ mapping view (visual matrix)
  function setupMapping() {
    const M = window.UC_MAPPING, ucs = Object.keys(M), ROLES = ["Primary", "Support", "Constraint", "Context"];
    const RC = { Primary: "#0f3b5f", Support: "#6fa8dc", Constraint: "#e8475f", Context: "#c9d1d9" };
    const lay = {};
    (window.PMGS_INDEX || []).forEach(x => { lay[x.dep + "|" + x.layer] = x; });
    const deps = {};
    Object.values(lay).forEach(x => (deps[x.dep] = deps[x.dep] || []).push(x));
    const links = (d) => deps[d].reduce((a, x) => a + Object.keys(x.by).length, 0) / Math.sqrt(deps[d].length);
    const depOrder = Object.keys(deps).sort((a, b) => links(b) - links(a));
    let selUc = "UC1", selLayer = null;
    const short = (n) => n.replace(/ and /g, " & ").replace(/Utility Networks: .*/, "Utility Networks").replace(/, Dumping.*/, " & Dumpsites");
    function cards() {
      $("ucCards").innerHTML = ucs.map(u => {
        const rc = {}; let n = 0; Object.values(lay).forEach(x => { if (x.by[u]) { rc[x.by[u].role] = (rc[x.by[u].role] || 0) + 1; n++; } });
        return `<button class="ucc ${u === selUc ? "on" : ""}" data-u="${u}">${M[u].implemented ? "<em>Built</em>" : ""}<b>${u}</b><strong>${esc(short(M[u].name))}</strong><div class="mini">${ROLES.map(r => `<div style="flex:${rc[r] || 0};background:${RC[r]}"></div>`).join("")}</div><small>${n} PMGS layers</small></button>`;
      }).join("");
      $("ucCards").querySelectorAll(".ucc").forEach(b => b.onclick = () => { selUc = b.dataset.u; selLayer = null; render(); });
    }
    function matrix() {
      const q = $("mvSearch").value.toLowerCase();
      let body = "";
      depOrder.forEach(d => {
        const rows = deps[d].filter(x => !q || (x.dep + " " + x.layer).toLowerCase().includes(q)).sort((a, b) => Object.keys(b.by).length - Object.keys(a.by).length);
        if (!rows.length) return;
        body += `<tr class="grp"><td colspan="${ucs.length + 1}">${esc(d)}</td></tr>`;
        rows.forEach(x => {
          const k = x.dep + "|" + x.layer;
          body += `<tr data-k="${esc(k)}" class="${k === selLayer ? "sel" : ""}"><td>${esc(x.layer)}</td>${ucs.map(u => `<td class="c ${u === selUc ? "colon" : ""}">${x.by[u] ? `<i class="dot ${x.by[u].role}" title="${u}: ${x.by[u].role}"></i>` : ""}</td>`).join("")}</tr>`;
        });
      });
      $("mvMatrix").innerHTML = `<thead><tr><th style="text-align:left">Layer</th>${ucs.map(u => `<th data-u="${u}" class="${u === selUc ? "on" : ""}">${u}</th>`).join("")}</tr></thead><tbody>${body}</tbody>`;
      $("mvMatrix").querySelectorAll("th[data-u]").forEach(th => th.onclick = () => { selUc = th.dataset.u; selLayer = null; render(); });
      $("mvMatrix").querySelectorAll("tbody tr[data-k]").forEach(tr => tr.onclick = () => { selLayer = tr.dataset.k; render(); });
    }
    function detail() {
      if (selLayer && lay[selLayer]) {
        const x = lay[selLayer];
        $("mvDetail").innerHTML = `<h3>${esc(x.layer)}</h3><div class="mut">${esc(x.dep)} · ${esc(x.geom)}</div>` +
          Object.entries(x.by).map(([u, l]) => `<div class="lyr"><i class="dot ${l.role}"></i> <b>${u} · ${esc(short(M[u].name))}</b><div class="chips">${l.attributes.map(a => `<span>${esc(a)}</span>`).join("")}</div><div class="arrow">→ ${esc(l.indicator)}</div></div>`).join("");
        return;
      }
      const m = M[selUc];
      const by = {}; m.layers.forEach(l => (by[l.role] = by[l.role] || []).push(l));
      $("mvDetail").innerHTML = `<h3>${selUc} · ${esc(short(m.name))}</h3><div class="mut">${m.implemented ? "built in dashboard" : "mapping only"}</div>` +
        ROLES.filter(r => by[r]).map(r => `<div class="ph" style="margin-top:12px"><span><i class="dot ${r}"></i> ${r}</span><span class="mut">${by[r].length}</span></div>` +
          by[r].map(l => `<div class="lyr"><b>${esc(l.layer)}</b> <span class="mut">${esc(l.department)}</span><div class="chips">${l.attributes.map(a => `<span>${esc(a.replace(/ \(.*\)$/, ""))}</span>`).join("")}</div></div>`).join("")).join("");
    }
    function render() { cards(); matrix(); detail(); }
    $("mvSearch").oninput = matrix;
    render();
  }

  // ------------------------------------------------------------------ wiring
  document.querySelectorAll("#tabs button").forEach(b => b.onclick = () => {
    document.querySelectorAll("#tabs button").forEach(x => x.classList.remove("active")); b.classList.add("active");
    if (b.dataset.view === "mapping") { $("mappingView").hidden = false; return; }
    $("mappingView").hidden = true; loadUC(b.dataset.uc); setTimeout(() => map.invalidateSize(), 50);
  });
  $("opacity").oninput = recolor;
  $("hideLow").onchange = recolor;
  $("showWards").onchange = (e) => e.target.checked ? wardLayer.addTo(map) : map.removeLayer(wardLayer);
  $("layersBtn").onclick = () => { $("refPanel").hidden = !$("refPanel").hidden; $("layersBtn").classList.toggle("on", !$("refPanel").hidden); };
  $("tblBtn").onclick = () => { $("bottom").hidden = !$("bottom").hidden; $("tblBtn").classList.toggle("on", !$("bottom").hidden); setTimeout(() => map.invalidateSize(), 60); };
  setupMapping();
  loadUC("UC1");
})();
