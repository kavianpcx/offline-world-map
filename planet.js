"use strict";
(() => {
  const byId = id => document.getElementById(id);
  const input = byId("archive"), fit = byId("reset"), canvas = byId("map"), status = byId("status");
  const report = (message, failed = false) => {
    status.textContent = message;
    status.toggleAttribute("data-error", failed);
  };
  if (!globalThis.maplibregl || !globalThis.pmtiles) {
    report("Map libraries missing. Run python3 tools/setup_planet_viewer.py once and reload.", true);
    return;
  }
  let map, archive, revision = 0, rendered;
  const archives = new Map();
  // Never construct a network FetchSource: only registered FileSource objects can be read.
  maplibregl.addProtocol("localpm", async (params, abortController) => {
    const m = /^localpm:\/\/(\d+)\/(\d+)\/(\d+)\/(\d+)$/.exec(params.url);
    const src = m && archives.get(m[1]);
    if (!src) throw new Error("Tile request is not for the selected local archive.");
    const tile = await src.getZxy(Number(m[2]), Number(m[3]), Number(m[4]), abortController.signal);
    return {data: tile?.data ?? new ArrayBuffer(0)};
  });
  const chooseBounds = () => {
    if (!map || !archive) return;
    if (archive.full) map.jumpTo({center: [0, 18], zoom: Math.min(1, archive.maxZoom)});
    else map.fitBounds(archive.bounds, {padding: 20, maxZoom: archive.maxZoom, duration: 0});
  };
  fit.addEventListener("click", chooseBounds);
  input.disabled = false;
  report("Choose a local Protomaps v4 .pmtiles file. No uploads.");
  input.addEventListener("change", async () => {
    const file = input.files?.[0];
    if (!file) return;
    const run = ++revision;
    report("Checking local archive…");
    try {
      if (!file.name.toLowerCase().endsWith(".pmtiles") || file.size < 127) throw new Error("Choose a valid .pmtiles archive.");
      const source = new pmtiles.FileSource(file);
      // Unique key even when opening two different versions with the same file name.
      source.getKey = () => "offline-archive-" + run;
      const next = new pmtiles.PMTiles(source);
      const h = await next.getHeader();
      if (h.tileType !== pmtiles.TileType.Mvt || !Number.isInteger(h.minZoom) ||
          h.maxZoom > 24 || h.maxZoom < h.minZoom) throw new Error("Not a compatible vector PMTiles archive.");
      const metadata = await next.getMetadata();
      if (run !== revision) return;
      const ids = new Set((metadata.vector_layers || []).map(x => x.id));
      if (!String(metadata.version || "").startsWith("4.") ||
          !["earth", "water", "roads", "boundaries", "places"].every(x => ids.has(x))) {
        throw new Error("Choose a Protomaps v4 basemap archive with the standard vector layers.");
      }
      const bounds = [[h.minLon, h.minLat], [h.maxLon, h.maxLat]];
      if (bounds.flat().some(v => !Number.isFinite(v)) || h.maxLon <= h.minLon ||
          h.maxLat <= h.minLat || h.minLon < -180 || h.maxLon > 180 ||
          h.minLat < -90 || h.maxLat > 90) throw new Error("Invalid PMTiles geographic bounds.");
      const prepared = {bounds, maxZoom: h.maxZoom, full: h.maxLon - h.minLon > 350};
      const vector = {type: "vector", minzoom: h.minZoom, maxzoom: h.maxZoom, tiles: [
        `localpm://${run}/{z}/{x}/{y}`
      ], bounds: bounds.flat()};
      const style = window.OfflinePlanetStyle(vector);
      style.layers = style.layers.filter(layer => !layer["source-layer"] || ids.has(layer["source-layer"]));
      const prev = map;
      prev?.remove();
      map = null;
      archives.clear();
      archives.set(String(run), next);
      archive = prepared;
      canvas.hidden = false;
      fit.disabled = true;
      byId("about").hidden = false;
      map = new maplibregl.Map({
        container: canvas, style, maxZoom: 20, maxPitch: 0, dragRotate: false,
        attributionControl: false, renderWorldCopies: prepared.full,
      });
      map.addControl(new maplibregl.NavigationControl({showCompass: false}));
      const active = map;
      active.on("error", event => {
        if (map !== active) return;
        report("Could not draw a local tile: " + (event.error?.message || "verification failed"), true);
      });
      active.once("load", () => {
        if (map !== active || run !== revision) return;
        byId("about").hidden = true;
        fit.disabled = false;
        chooseBounds();
        report(`${file.name} · ${prepared.full ? "Worldwide" : "Regional"} · Archive zoom ${h.minZoom}–${h.maxZoom} · Local file`);
      });
      chooseBounds();
      // A read-only count is useful in smoke tests and diagnostics; it never exposes source bytes.
      rendered = layer => active.getLayer(layer) ? active.queryRenderedFeatures({layers: [layer]}).length : 0;
      window.OfflinePlanet = Object.freeze({countVisible: layer => rendered?.(layer) ?? 0});
    } catch (error) {
      if (run !== revision) return;
      if (!map) canvas.hidden = true;
      report((error.message || "Unable to open map.") + (map ? " Previous map kept." : ""), true);
    } finally {
      if (run === revision) input.value = "";
    }
  });
})();
