"use strict";
(() => {
  const get = id => document.getElementById(id);
  const kind = get("kind"), query = get("query"), matches = get("match"), zoom = get("zoom");
  const button = get("save-profile"), status = get("region-summary");
  const cities = globalThis.PLACES_DATA?.features || [], countries = globalThis.WORLD_DATA?.features || [];
  const LIMIT = 15000, L = 85.0511287;
  const normalize = s => s.toLowerCase().replaceAll("ي", "ی").replaceAll("ك", "ک")
    .replace(/[\u200c\s]+/g, " ").trim();
  const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
  let chosen, profile;
  function bounds(positions) {
    return positions.reduce(([w,s,e,n], [x,y]) =>
      [Math.min(w,x), Math.min(s,y), Math.max(e,x), Math.max(n,y)],
      [Infinity,Infinity,-Infinity,-Infinity]);
  }
  function count(boxes, zoom) {
    let count = 0;
    for (let z = 0; z <= zoom; z++) {
      const n = 2 ** z;
      const x = l => clamp(Math.floor((l + 180) / 360 * n), 0, n - 1);
      const y = l => {
        const lat = clamp(l, -L, L) * Math.PI / 180;
        return clamp(Math.floor((1 - Math.asinh(Math.tan(lat)) / Math.PI) / 2 * n), 0, n - 1);
      };
      for (const [w,s,e,h] of boxes) count += (x(e) - x(w) + 1) * (y(s) - y(h) + 1);
      if (count > LIMIT) break;
    }
    return count;
  }
  function populate() {
    const source = kind.value === "city" ? cities : countries;
    const q = normalize(query.value);
    const found = source.filter(f => [f.properties.name, f.properties.nameFa, f.properties.code || "",
      f.properties.country || ""].some(name => normalize(name).includes(q))).slice(0, 25);
    matches.replaceChildren();
    for (const f of found) {
      const p = f.properties;
      matches.add(new Option([p.name, p.nameFa !== p.name ? p.nameFa : "", p.country || ""].filter(Boolean).join(" · "), f.id));
    }
    chosen = found;
    if (!found.length) matches.add(new Option("No matches", ""));
    update();
  }
  function update() {
    const type = kind.value, z = Number(zoom.value);
    profile = null;
    button.disabled = true;
    status.removeAttribute("data-error");
    get("find").hidden = type === "custom";
    get("radius-row").hidden = type !== "city";
    get("coordinates").hidden = type !== "custom";
    try {
      let boxes;
      if (type === "custom") {
        const bbox = ["west","south","east","north"].map(x => get(x).valueAsNumber);
        const [w,s,e,n] = bbox;
        if (!bbox.every(Number.isFinite) || !(w >= -180 && w < e && e <= 180 && s >= -L && s < n && n <= L)) {
          throw Error("Enter west < east and south < north within ±180° longitude and ±85.05° latitude. Split areas crossing the date line.");
        }
        boxes = [bbox]; profile = {version:1, kind:"bbox", bbox, maxZoom:z};
      } else {
        const found = chosen?.find(f => f.id === matches.value);
        if (!found) throw Error("No matching region. Try another name, or use custom bounds.");
        if (type === "city") {
          const [lon,lat] = found.geometry.coordinates, radius = get("radius").valueAsNumber;
          if (!Number.isInteger(radius) || radius < 2 || radius > 100) throw Error("Enter a whole radius between 2 and 100 km.");
          const dy = radius / 111, dx = dy / Math.cos(lat * Math.PI / 180);
          const bbox = [lon-dx, Math.max(-L,lat-dy), lon+dx, Math.min(L,lat+dy)];
          if (bbox[0] < -180 || bbox[2] > 180 || bbox[1] >= bbox[3]) throw Error("This city needs custom bounds split across the date line.");
          boxes = [bbox]; profile = {version:1, kind:"city", id:found.id, radiusKm:radius, maxZoom:z};
        } else {
          const g = found.geometry;
          boxes = (g.type === "Polygon" ? [g.coordinates] : g.coordinates).map(p => bounds(p[0]));
          profile = {version:1, kind:"country", id:found.id, maxZoom:z};
        }
      }
      const tiles = count(boxes, z);
      if (tiles > LIMIT) throw Error("Region too large at this detail. Lower the detail or select a smaller area.");
      const box = bounds(boxes.flatMap(([w,s,e,n])=>[[w,s],[e,n]]));
      status.textContent = `West, south, east, north: ${box.map(n=>n.toFixed(3)).join(", ")} · Up to ${tiles.toLocaleString("en")} candidate tiles across zoom 0–${z}. File size varies.`;
      button.disabled = false;
    } catch (error) {
      profile = null;
      status.textContent = error.message;
      status.setAttribute("data-error", "");
    }
  }
  get("region-form").addEventListener("submit", event => {
    event.preventDefault();
    if (!profile) return;
    const url = URL.createObjectURL(new Blob([JSON.stringify(profile, null, 2) + "\n"], { type:"application/json" }));
    const anchor = Object.assign(document.createElement("a"), { href:url, download:"region.json" });
    anchor.click();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  });
  kind.addEventListener("change", () => {
    query.value = "";
    zoom.value = kind.value === "country" ? "8" : "12";
    populate();
  });
  query.addEventListener("input", populate);
  for (const elm of [matches, get("radius"), zoom, ...["west","south","east","north"].map(get)]) {
    elm.addEventListener("input", update);
    elm.addEventListener("change", update);
  }
  query.value = "Los Angeles";
  populate();
})();
