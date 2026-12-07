/* Delhi CUO - National Spatial Grid dashboard (no server needed) */
(function () {
  "use strict";
  const DATA = { UC1: window.DATA_UC1, UC5: window.DATA_UC5, UC6: window.DATA_UC6 };
  const CLASS_COL = { Critical: "#b2182b", High: "#ef6548", Medium: "#fdbb84", Low: "#e9edf1" };
  const RISK = ["#fff5eb", "#fdd0a2", "#fd8d3c", "#d94801", "#7f2704"];
  const GOOD = ["#f7fcf5", "#c7e9c0", "#74c476", "#238b45", "#00441b"];
  const CAT = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2", "#17becf", "#bcbd22", "#7f7f7f",
               "#393b79", "#ad494a", "#637939", "#8c6d31", "#843c39", "#7b4173", "#3182bd", "#e6550d", "#31a354", "#756bb1"];
  const TOD_COL = { "A - Ready for TOD redevelopment": "#1a9850", "B - High potential, infrastructure first": "#91cf60",
    "C - Infill / densification": "#fee08b", "D - Saturated: improve access & public realm": "#fc8d59",
    "Outside influence zone": "#eeeeee" };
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

  let uc = "UC1", D, F, indKey, weights = {}, override = {}, rects = [], cellsLayer, wardLayer, refOn = {}, refLayerObjs = {}, selected = null, highlight = null;

  // ------------------------------------------------------------------ map
  const map = L.map("map", { preferCanvas: true, zoomControl: true }).setView([28.64, 77.12], 11);
  const osm = L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "&copy; OpenStreetMap" });
  const carto = L.tileLayer("https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png", { maxZoom: 19, attribution: "&copy; OpenStreetMap &copy; CARTO" });
  carto.addTo(map);
  window.NSG_MAP = map;
  L.control.layers({ "Light (CARTO)": carto, "OpenStreetMap": osm, "No basemap (offline)": L.layerGroup() }, {}, { position: "topright" }).addTo(map);
  L.control.scale({ imperial: false }).addTo(map);
  const renderer = L.canvas({ padding: 0.3 });
  L.geoJSON(window.BASE_LAYERS.boundary, { style: { color: "#1f4e78", weight: 2.5, fill: false }, interactive: false }).addTo(map);
  wardLayer = L.geoJSON(window.BASE_LAYERS.wards, { style: { color: "#555", weight: 0.6, fill: false, dashArray: "2,3" }, interactive: false });

  // ------------------------------------------------------------------ helpers
  const $ = (id) => document.getElementById(id);
  const fmt = (v) => v === null || v === undefined || v === "" ? "-" : (typeof v === "number" ? (Math.abs(v) >= 1000 ? v.toLocaleString("en-IN", { maximumFractionDigits: 0 }) : +v.toFixed(2)) : String(v));
  function val(i, key) { if (override[key]) return override[key][i]; return D.rows[i][F[key]]; }
  function ramp(pal, t) { t = Math.max(0, Math.min(1, t)); const k = Math.min(pal.length - 2, Math.floor(t * (pal.length - 1))); const f = t * (pal.length - 1) - k; return mix(pal[k], pal[k + 1], f); }
  function mix(a, b, f) { const pa = hex(a), pb = hex(b); return "rgb(" + pa.map((x, i) => Math.round(x + (pb[i] - x) * f)).join(",") + ")"; }
  function hex(h) { h = h.replace("#", ""); return [0, 2, 4].map(i => parseInt(h.substr(i, 2), 16)); }
  function percentile(arr, p) { const a = arr.filter(x => x !== null && !isNaN(x)).sort((x, y) => x - y); if (!a.length) return 0; return a[Math.min(a.length - 1, Math.floor(p / 100 * a.length))]; }
  function cellBounds(r, c) {
    const g = D.grid, x0 = g.X0 + c * g.CELL, y0 = g.Y0 + r * g.CELL;
    return [[y0 / g.KY + g.LAT0, x0 / g.KX + g.LON0], [(y0 + g.CELL) / g.KY + g.LAT0, (x0 + g.CELL) / g.KX + g.LON0]];
  }
  function indicator() { return D.indicators.find(x => x.key === indKey); }

  // ------------------------------------------------------------------ colour logic
  let catColors = {}, numRange = [0, 1];
  function prepareScale() {
    const ind = indicator();
    catColors = {};
    if (ind.type === "category") {
      const counts = {};
      D.rows.forEach((_, i) => { const v = val(i, ind.key); if (v) counts[v] = (counts[v] || 0) + 1; });
      Object.keys(counts).sort((a, b) => counts[b] - counts[a]).forEach((k, j) => {
        catColors[k] = TOD_COL[k] || (k.startsWith("Constrained") ? "#9e9ac8" : k.startsWith("Monitor") ? "#eeeeee" : k === "Outside" ? "#eeeeee" : CAT[j % CAT.length]);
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
    const cls = D.indicators.find(x => x.type === "class");
    if (cls) return val(i, cls.key) === "Low";
    if (F.MIZ !== undefined) return val(i, "MIZ") === "Outside";
    return false;
  }

  // ------------------------------------------------------------------ render
  function drawCells() {
    if (cellsLayer) map.removeLayer(cellsLayer);
    rects = [];
    cellsLayer = L.layerGroup();
    D.rows.forEach((row, i) => {
      const rc = L.rectangle(cellBounds(row[0], row[1]), { renderer, stroke: false, fillOpacity: 0.75, fillColor: "#ccc" });
      rc.on("click", () => showInfo(i));
      rc.bindTooltip(() => tooltip(i), { sticky: true, opacity: 0.9 });
      rects.push(rc);
      cellsLayer.addLayer(rc);
    });
    cellsLayer.addTo(map);
    recolor();
  }
  function tooltip(i) {
    const ind = indicator();
    return `<b>${val(i, "grid_id")}</b><br>${val(i, "ward_name")}<br>${ind.label}: <b>${fmt(val(i, ind.key))}</b>`;
  }
  function recolor() {
    prepareScale();
    const op = +$("opacity").value, hide = $("hideLow").checked;
    rects.forEach((rc, i) => {
      const h = hide && isLow(i);
      rc.setStyle({ fillColor: colorOf(i), fillOpacity: h ? 0 : op });
    });
    drawLegend();
  }
  function drawLegend() {
    const ind = indicator(), el = $("legend");
    if (ind.type === "class") {
      el.innerHTML = Object.entries(CLASS_COL).map(([k, c]) => `<div class="lg-item"><span class="lg-sw" style="background:${c}"></span>${k} <span class="hint">(${D.rows.filter((_, i) => val(i, ind.key) === k).length})</span></div>`).join("");
    } else if (ind.type === "category") {
      el.innerHTML = Object.entries(catColors).slice(0, 22).map(([k, c]) => `<div class="lg-item"><span class="lg-sw" style="background:${c}"></span>${k}</div>`).join("");
    } else {
      const pal = (ind.palette || "").startsWith("green") ? GOOD : RISK;
      const lo = ind.type === "score" ? 0 : numRange[0], hi = ind.type === "score" ? 100 : numRange[1];
      const p = ind.palette === "green_rev" ? [...pal].reverse() : pal;
      el.innerHTML = `<div class="lg-ramp" style="background:linear-gradient(90deg,${p.join(",")})"></div><div class="lg-scale"><span>${fmt(lo)}</span><span>${fmt((lo + hi) / 2)}</span><span>${fmt(hi)}</span></div>`;
    }
  }

  // ------------------------------------------------------------------ weights (live re-scoring)
  function setupWeights() {
    const comp = D.indicators.find(x => x.weights);
    if (!comp) { $("weightsCard").hidden = true; return; }
    $("weightsCard").hidden = false;
    weights = Object.assign({}, comp.weights);
    const map_ = comp.component_map || {};
    $("weights").innerHTML = Object.keys(weights).map(k => `<div class="w-row"><span>${map_[k] || k}</span><input type="range" min="0" max="1" step="0.05" value="${weights[k]}" data-k="${k}"><span id="wv_${k}">${weights[k].toFixed(2)}</span></div>`).join("");
    $("weights").querySelectorAll("input").forEach(inp => inp.oninput = () => { weights[inp.dataset.k] = +inp.value; $("wv_" + inp.dataset.k).textContent = (+inp.value).toFixed(2); rescore(comp); });
    $("resetW").onclick = () => { override = {}; setupWeights(); recolor(); renderTable(); };
  }
  function rescore(comp) {
    const map_ = comp.component_map || {}, tot = Object.values(weights).reduce((a, b) => a + b, 0) || 1;
    const s = D.rows.map(r => Object.entries(weights).reduce((acc, [k, w]) => acc + w * (r[F[map_[k] || k]] || 0), 0) / tot);
    override[comp.key] = s.map(v => +v.toFixed(1));
    const cls = D.indicators.find(x => x.type === "class");
    if (cls) {
      const q95 = percentile(s, 95), q85 = percentile(s, 85), q60 = percentile(s, 60);
      override[cls.key] = s.map(v => v >= q95 ? "Critical" : v >= q85 ? "High" : v >= q60 ? "Medium" : "Low");
    }
    recolor();
    if (selected !== null) showInfo(selected);
  }

  // ------------------------------------------------------------------ info panel
  function showInfo(i) {
    selected = i;
    if (highlight) map.removeLayer(highlight);
    highlight = L.rectangle(cellBounds(D.rows[i][0], D.rows[i][1]), { color: "#000", weight: 2.5, fill: false }).addTo(map);
    const scoreInds = D.indicators.filter(x => x.type === "score");
    const cls = D.indicators.find(x => x.type === "class" || x.key === "TOD_class");
    const cv = cls ? val(i, cls.key) : "";
    const bc = CLASS_COL[cv] || TOD_COL[cv] || "#666";
    const recKey = ["all_recommendations", "intervention_package", "recommended_actions"].find(k => F[k] !== undefined);
    const recs = recKey ? (val(i, recKey) || "").split(" | ").filter(Boolean) : [];
    const skip = new Set(["row", "col", recKey]);
    let h = `<div class="card"><h3>${val(i, "grid_id")}</h3><div>${val(i, "ward_name")} &middot; pop ${fmt(val(i, "population_2026"))}</div>`;
    if (cls) h += `<div style="margin-top:6px"><span class="badge" style="background:${bc};color:${["Low", "Medium"].includes(cv) || cv.startsWith("C") ? "#333" : "#fff"}">${cv}</span></div>`;
    h += `</div><div class="card"><div class="lbl">Index components</div>`;
    scoreInds.forEach(s => { const v = val(i, s.key) || 0; const pal = s.palette === "green" ? GOOD : RISK; h += `<div class="bar"><span>${s.key}</span><div class="track"><div class="fill" style="width:${v}%;background:${ramp(pal, v / 100)}"></div></div><b>${fmt(v)}</b></div>`; });
    h += `</div>`;
    if (recs.length) h += `<div class="card"><div class="lbl">Recommended interventions</div><ul class="recs">${recs.map(r => `<li>${r}</li>`).join("")}</ul></div>`;
    h += `<div class="card"><div class="lbl">All attributes</div><table class="attr">${D.fields.filter(f => !skip.has(f)).map(f => `<tr><td>${f}</td><td>${fmt(val(i, f))}</td></tr>`).join("")}</table></div>`;
    $("info").innerHTML = h;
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
    $("tbl").innerHTML = `<thead><tr>${t.columns.map((c, j) => `<th data-j="${j}">${c}${sortCol === j ? (sortDir > 0 ? " ▲" : " ▼") : ""}</th>`).join("")}</tr></thead><tbody>${rows.map((r, k) => `<tr data-k="${k}">${r.map(v => `<td title="${String(v ?? "").replace(/"/g, "'")}">${fmt(v)}</td>`).join("")}</tr>`).join("")}</tbody>`;
    $("tbl").querySelectorAll("th").forEach(th => th.onclick = () => { const j = +th.dataset.j; sortDir = sortCol === j ? -sortDir : -1; sortCol = j; renderTable(); });
    $("tbl").querySelectorAll("tbody tr").forEach(tr => tr.onclick = () => zoomToRow(t.columns, rows[+tr.dataset.k]));
  }
  function zoomToRow(cols, r) {
    const get = (c) => r[cols.indexOf(c)];
    if (cols.includes("grid_ids")) {
      const ids = new Set(String(get("grid_ids")).split(";"));
      const idxs = D.rows.map((_, i) => i).filter(i => ids.has(val(i, "grid_id")));
      if (idxs.length) {
        if (highlight) map.removeLayer(highlight);
        highlight = L.featureGroup(idxs.map(i => L.rectangle(cellBounds(D.rows[i][0], D.rows[i][1]), { color: "#000", weight: 2, fill: false }))).addTo(map);
        map.fitBounds(highlight.getBounds().pad(0.4)); showInfo(idxs[0]); return;
      }
    }
    if (cols.includes("grid_id")) { const i = D.rows.findIndex((_, k) => val(k, "grid_id") === get("grid_id")); if (i >= 0) { map.setView(cellBounds(D.rows[i][0], D.rows[i][1])[0], 14); showInfo(i); return; } }
    const nameCol = ["station", "stp_name", "ugr_name", "ward_name", "drain_name"].find(c => cols.includes(c));
    if (nameCol === "ward_name") {
      const idxs = D.rows.map((_, i) => i).filter(i => val(i, "ward_name") === get("ward_name"));
      if (idxs.length) { if (highlight) map.removeLayer(highlight); highlight = L.featureGroup(idxs.map(i => L.rectangle(cellBounds(D.rows[i][0], D.rows[i][1]), { color: "#000", weight: 2, fill: false }))).addTo(map); map.fitBounds(highlight.getBounds().pad(0.3)); }
      return;
    }
    if (nameCol) {
      const keyMap = { station: "station_name", stp_name: "stp_name", ugr_name: "ugr_name", drain_name: "drain_name" };
      for (const lk of Object.keys(window.REF_LAYERS)) {
        const f = window.REF_LAYERS[lk].data.features.find(f => f.properties[keyMap[nameCol]] === get(nameCol));
        if (f) { const gj = L.geoJSON(f); map.fitBounds(gj.getBounds().pad(0.02), { maxZoom: 14 }); L.popup().setLatLng(gj.getBounds().getCenter()).setContent(`<b>${get(nameCol)}</b>`).openOn(map); return; }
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
      return `<label class="ref-item"><input type="checkbox" data-k="${k}" ${refOn[uc + k] ? "checked" : ""}><span class="ref-dot" style="background:${s.color}"></span>${window.REF_LAYERS[k].label} <span class="hint">(${window.REF_LAYERS[k].data.features.length})</span></label>`;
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
        onEachFeature: (f, l) => l.bindPopup(`<b>${window.REF_LAYERS[k].label}</b><table class="attr">${Object.entries(f.properties).map(([a, b]) => `<tr><td>${a}</td><td>${fmt(b)}</td></tr>`).join("")}</table>`)
      });
    }
    refLayerObjs[k].addTo(map);
  }

  // ------------------------------------------------------------------ use-case switch
  function loadUC(name) {
    uc = name; D = DATA[uc]; override = {}; selected = null;
    if (!D) { alert("Data for " + uc + " not found. Run RUN_SOLUTION.bat first."); return; }
    F = {}; D.fields.forEach((f, j) => F[f] = j);
    const M = window.UC_MAPPING[uc];
    $("question").textContent = M ? M.question : D.title;
    const s = D.tables.Summary;
    $("kpis").innerHTML = `<div class="lbl">Key results</div>` + (s ? s.rows.map(r => `<div class="kpi"><span>${r[0]}</span><b>${fmt(r[1])}</b></div>`).join("") : "");
    $("indicator").innerHTML = D.indicators.map(x => `<option value="${x.key}">${x.label}</option>`).join("");
    indKey = D.indicators[0].key;
    $("info").innerHTML = `<div class="info-empty">Click a grid cell on the map to see its attributes, index components and recommended interventions.</div>`;
    if (highlight) { map.removeLayer(highlight); highlight = null; }
    setupWeights(); drawCells(); setupTables(); setupRefLayers();
  }

  // ------------------------------------------------------------------ mapping view
  function setupMapping() {
    const M = window.UC_MAPPING;
    $("mvUc").innerHTML = Object.keys(M).map(k => `<option value="${k}">${k} - ${M[k].name}${M[k].implemented ? "  (implemented)" : ""}</option>`).join("") + `<option value="ALL">All use cases</option>`;
    const render = () => {
      const k = $("mvUc").value, q = $("mvSearch").value.toLowerCase();
      const ucs = k === "ALL" ? Object.keys(M) : [k];
      if (k !== "ALL") {
        const m = M[k];
        $("mvInfo").innerHTML = `<b>${k} - ${m.name}</b><br>${m.question}<br><b>Outputs:</b> ${m.outputs.map(o => o[0]).join(" &middot; ")}<br><b>Data gaps:</b> ${m.gaps.join("; ")}`;
      } else $("mvInfo").innerHTML = "All 8 use cases - layer requirements";
      const rows = [];
      ucs.forEach(u => M[u].layers.forEach(l => {
        const txt = (l.department + l.layer + l.tab + l.attributes.join(" ") + l.indicator + l.theme).toLowerCase();
        if (!q || txt.includes(q)) rows.push([u, l.theme, l.department, l.tab, l.layer, l.geometry, `<span class="role ${l.role}">${l.role}</span>`, l.attributes.join(", "), l.indicator]);
      }));
      $("mvTable").innerHTML = `<thead><tr>${["UC", "Theme", "Department", "Tab", "Layer", "Geometry", "Role", "Attributes", "Grid indicator"].map(h => `<th>${h}</th>`).join("")}</tr></thead><tbody>${rows.map(r => `<tr>${r.map(v => `<td>${v}</td>`).join("")}</tr>`).join("")}</tbody>`;
    };
    $("mvUc").onchange = render; $("mvSearch").oninput = render; render();
  }

  // ------------------------------------------------------------------ wiring
  document.querySelectorAll("#tabs button").forEach(b => b.onclick = () => {
    document.querySelectorAll("#tabs button").forEach(x => x.classList.remove("active")); b.classList.add("active");
    if (b.dataset.view === "mapping") { $("mappingView").hidden = false; return; }
    $("mappingView").hidden = true; loadUC(b.dataset.uc); setTimeout(() => map.invalidateSize(), 50);
  });
  $("indicator").onchange = (e) => { indKey = e.target.value; recolor(); };
  $("opacity").oninput = recolor;
  $("hideLow").onchange = recolor;
  $("showWards").onchange = (e) => e.target.checked ? wardLayer.addTo(map) : map.removeLayer(wardLayer);
  setupMapping();
  loadUC("UC1");
})();
