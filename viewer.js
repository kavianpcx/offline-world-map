(() => {
  "use strict";
  const get = id => document.getElementById(id);
  const map = get("map"), land = get("land"), status = get("status");
  const search = get("country"), matches = get("matches");
  const world = window.WORLD_DATA?.features;
  const cities = window.PLACES_DATA?.features;
  const geo = window.OfflineWorldGeo;
  if (!Array.isArray(world) || !world.length || !Array.isArray(cities) || !geo) {
    status.textContent = "Local data missing. Extract the entire project folder and reopen index.html.";
    return;
  }
  const layers = get("overlay"), cityLayer = get("places"), live = get("overlay-status");
  const fileInput = get("overlay-file"), clear = get("clear-overlay");
  const toggle = get("toggle-places");
  const registerDownload = (id, value) => {
    get(id).href = URL.createObjectURL(new Blob([JSON.stringify(value) + "\n"],
      {type: "application/geo+json"}));
  };
  registerDownload("download", window.WORLD_DATA);
  registerDownload("download-places", window.PLACES_DATA);
  registerDownload("download-la-roads", window.LOS_ANGELES_ROADS);
  const svg = (tag, attrs, parent) => {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
    parent.append(node);
    return node;
  };
  const full = () => ({ x: 0, y: 0, w: 360, h: 180 });
  let view = full(), selected, pan, suppressClick = false, importVersion = 0;
  const clamp = (n, low, high) => Math.min(high, Math.max(low, n));
  const redraw = () => {
    view.x = clamp(view.x, 0, 360 - view.w);
    view.y = clamp(view.y, 0, 180 - view.h);
    map.setAttribute("viewBox", [view.x, view.y, view.w, view.h].join(" "));
    const r = view.w / 360;
    for (const mark of cityLayer.children) mark.setAttribute("r", r * 1.03);
    for (const mark of layers.querySelectorAll("circle")) mark.setAttribute("r", r * 2.2);
  };
  const zoom = factor => {
    const w = clamp(view.w * factor, 0.06, 360), h = w / 2;
    view = { x: view.x + (view.w - w) / 2, y: view.y + (view.h - h) / 2, w, h };
    redraw();
  };
  for (let x = 30; x < 360; x += 30) svg("path", { d: `M${x} 0v180` }, get("grid"));
  for (let y = 30; y < 180; y += 30) svg("path", { d: `M0 ${y}h360` }, get("grid"));
  const pathData = polygons => polygons.flatMap(poly => poly.map(ring =>
    ring.map(([lon, lat], index) => `${index ? "L" : "M"}${lon + 180},${90 - lat}`).join("") + "Z"
  )).join("");
  const features = new Map();
  const defaultStatus = `${world.length} country and territory features · World overview`;
  for (const feature of world) {
    const p = feature.properties;
    const polygons = feature.geometry.type === "Polygon"
      ? [feature.geometry.coordinates] : feature.geometry.coordinates;
    // Largest ring for useful focus, rather than a transoceanic bounding box.
    const main = polygons.reduce((a, b) => a[0].length >= b[0].length ? a : b)[0];
    const path = svg("path", {d: pathData(polygons), "fill-rule": "evenodd", "data-id": feature.id}, land);
    svg("title", {}, path).textContent = p.name;
    features.set(feature.id, { path, main, p, type: "Country / territory" });
  }
  for (const feature of cities) {
    const p = feature.properties;
    const point = feature.geometry.coordinates;
    const [cx, cy] = geo.project(point);
    const path = svg("circle", {cx, cy, r: 1.03, "class": p.capital ? "capital" : "",
      "data-id": "city:" + feature.id}, cityLayer);
    svg("title", {}, path).textContent = p.name + " · " + p.country;
    features.set("city:" + feature.id, {path, main: [point], p, type: "City"});
  }
  function focusBounds([left, top, right, bottom], minWidth = 24) {
    const w = clamp(Math.max(right - left, 2 * (bottom - top)) * 1.3, minWidth, 360);
    view = { x: (left + right - w) / 2, y: (top + bottom - w / 2) / 2, w, h: w / 2 };
    redraw();
  }
  toggle.addEventListener("change", () => {
    if (toggle.checked) cityLayer.removeAttribute("display");
    else cityLayer.setAttribute("display", "none");
  });
  status.textContent = defaultStatus;
  function show(entry, focus) {
    selected?.path.classList.remove("selected");
    selected = entry;
    entry.path.classList.add("selected");
    if (entry.type === "City" && !toggle.checked) {
      toggle.checked = true; cityLayer.removeAttribute("display");
    }
    status.textContent = `${entry.p.name} · ${entry.p.nameFa} · ${entry.p.continent || entry.p.country}`;
    if (focus) {
      const xs = entry.main.map(([lon]) => lon + 180), ys = entry.main.map(([, lat]) => 90 - lat);
      const left = Math.min(...xs), right = Math.max(...xs);
      const top = Math.min(...ys), bottom = Math.max(...ys);
      focusBounds([left, top, right, bottom], entry.type === "City" ? 6 : 24);
    }
  }
  function searchEntries(q) {
    const norm = s => s.toLowerCase().replaceAll("ي", "ی").replaceAll("ك", "ک");
    return [...features.values()].filter(({p}) => [p.name, p.nameFa, p.code]
      .some(label => label && norm(label).includes(norm(q)))).slice(0, 12);
  }
  search.addEventListener("input", () => {
    matches.replaceChildren();
    const q = search.value.trim();
    matches.hidden = !q;
    if (!q) return;
    const found = searchEntries(q);
    if (!found.length) {
      const li = document.createElement("li"); li.textContent = "No matches"; matches.append(li);
    }
    for (const entry of found) {
      const li = document.createElement("li"), button = document.createElement("button");
      button.type = "button";
      button.textContent = `${entry.p.name} · ${entry.p.nameFa} (${entry.type})`;
      button.addEventListener("click", () => choose(entry));
      li.append(button); matches.append(li);
    }
  });
  const choose = entry => {
    show(entry, true); matches.hidden = true; search.value = entry.p.name; search.focus();
  };
  search.addEventListener("keydown", event => {
    if (event.key === "Escape") matches.hidden = true;
    if (event.key === "Enter" && !matches.hidden) matches.querySelector("button")?.click();
  });
  get("plus").addEventListener("click", () => zoom(0.7));
  get("minus").addEventListener("click", () => zoom(1 / 0.7));
  get("reset").addEventListener("click", () => {
    selected?.path.classList.remove("selected");
    selected = null; view = full(); redraw();
    search.value = ""; matches.hidden = true; status.textContent = defaultStatus;
  });
  function report(message, isError = false) {
    live.textContent = message;
    live.dataset.error = String(isError);
  }
  function setOverlay(input, options = {}) {
    const layer = geo.prepare(input);
    const next = document.createDocumentFragment();
    for (const mark of layer.marks) {
      const node = mark.kind === "point"
        ? svg("circle", {cx: mark.xy[0], cy: mark.xy[1], r: 2.2, "class": "point"}, next)
        : svg("path", {d: mark.d, "fill-rule": "evenodd", "class": mark.kind}, next);
      if (mark.name) svg("title", {}, node).textContent = mark.name;
    }
    ++importVersion;
    layers.replaceChildren(next);
    clear.disabled = false;
    const label = typeof options.label === "string" ? options.label.slice(0, 100) : "Custom layer";
    report(`${label}: ${layer.features} features`);
    if (options.fit !== false) focusBounds(layer.bounds, 0.06);
    else redraw();
    return {features: layer.features, positions: layer.positions};
  }
  function clearOverlay() {
    ++importVersion;
    layers.replaceChildren();
    fileInput.value = "";
    clear.disabled = true;
    report("No custom layer");
  }
  window.OfflineWorldMap = Object.freeze({setOverlay, clearOverlay});
  clear.addEventListener("click", clearOverlay);
  get("sample-overlay").addEventListener("click", () => {
    fileInput.value = "";
    setOverlay(window.LOS_ANGELES_ROADS, {label: "Natural Earth · Los Angeles, USA road sample"});
  });
  fileInput.addEventListener("change", async () => {
    const file = fileInput.files?.[0];
    if (!file) return;
    const version = ++importVersion;
    try {
      if (file.size > geo.limits.bytes) throw new Error("File must be 4 MiB or smaller.");
      const text = await file.text();
      if (version !== importVersion) return;
      let input;
      try { input = JSON.parse(text); }
      catch { throw new Error("The selected file is not valid JSON."); }
      setOverlay(input, {label: file.name});
    } catch (error) {
      if (version !== importVersion) return;
      report(error.message + (layers.childElementCount ? " Previous layer kept." : ""), true);
      fileInput.value = "";
    }
  });
  map.addEventListener("pointerdown", event => {
    if (!event.isPrimary || event.button !== 0) return;
    pan = { id: event.pointerId, x: event.clientX, y: event.clientY, view: {...view}, dragging: false };
    suppressClick = false;
  });
  map.addEventListener("pointermove", event => {
    if (!pan || pan.id !== event.pointerId) return;
    const dx = event.clientX - pan.x, dy = event.clientY - pan.y;
    if (!pan.dragging && Math.hypot(dx, dy) < 5) return;
    if (!pan.dragging) map.setPointerCapture(event.pointerId);
    pan.dragging = suppressClick = true;
    map.classList.add("dragging");
    const scale = pan.view.w / map.clientWidth;
    view.x = pan.view.x - dx * scale; view.y = pan.view.y - dy * scale;
    redraw();
  });
  for (const event of ["pointerup", "pointercancel", "lostpointercapture", "pointerleave"])
    map.addEventListener(event, e => {
      if (pan?.id !== e.pointerId || (event === "pointerleave" && pan.dragging)) return;
      pan = null; map.classList.remove("dragging");
    });
  map.addEventListener("click", event => {
    if (suppressClick) { suppressClick = false; return; }
    const entry = features.get(event.target.closest("[data-id]")?.dataset.id);
    if (entry) show(entry, false);
  });
})();
