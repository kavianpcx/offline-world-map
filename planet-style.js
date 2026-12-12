/* Protomaps v4 vector source/layer IDs: https://docs.protomaps.com/basemaps/layers */
"use strict";
((root) => {
  function planetStyle(source) {
    const layer = (id, type, src, options) => ({
      id, type, source: "planet", "source-layer": src, ...options,
    });
    const text = ["coalesce", ["get", "name:en"], ["get", "name"], ""];
    const roads = ["in", ["get", "kind_detail"], ["literal", ["motorway", "trunk", "primary"]]];
    return {
      version: 8,
      sources: {planet: source},
      // MapLibre >=5.11 draws glyphs from installed fonts when glyphs is omitted.
      layers: [
        {id: "background", type: "background", paint: {"background-color": "#ccdfea"}},
        layer("land", "fill", "earth", {paint: {"fill-color": "#f0eee3"}}),
        layer("land-use", "fill", "landuse", {minzoom: 8, paint: {"fill-color": "#d3e2c7", "fill-opacity": .55}}),
        layer("water", "fill", "water", {paint: {"fill-color": "#a7cddf"}}),
        layer("water-lines", "line", "water", {filter: ["==", ["geometry-type"], "LineString"], paint: {"line-color": "#89b9d1", "line-width": 1.3}}),
        layer("boundaries", "line", "boundaries", {paint: {"line-color": "#8f746f", "line-dasharray": [3, 2],
          "line-width": ["interpolate", ["linear"], ["zoom"], 0, .45, 10, 1.3, 16, 1.7]}}),
        layer("buildings", "fill", "buildings", {minzoom: 12, paint: {"fill-color": "#d0bfae", "fill-outline-color": "#b7a795"}}),
        layer("roads-outline", "line", "roads", {layout: {"line-cap": "round", "line-join": "round"},
          paint: {"line-color": ["case", roads, "#d29655", "#c5bab1"],
            "line-width": ["interpolate", ["linear"], ["zoom"], 5, .8, 11, 2.3, 17, 7]}}),
        layer("roads", "line", "roads", {layout: {"line-cap": "round", "line-join": "round"},
          paint: {"line-color": ["case", roads, "#f7d19a", "#fffdf1"],
            "line-width": ["interpolate", ["linear"], ["zoom"], 5, .45, 11, 1.45, 17, 5.3]}}),
        layer("road-names", "symbol", "roads", {minzoom: 11,
          layout: {"symbol-placement": "line", "text-field": text, "text-font": ["Arial"], "text-size": 10},
          paint: {"text-color": "#614d3c", "text-halo-color": "#fffdf5", "text-halo-width": 1}}),
        layer("places", "circle", "places", {
          filter: ["match", ["get", "kind"], ["country", "region"], false, true],
          paint: {"circle-radius": ["interpolate", ["linear"], ["zoom"], 0, 1.3, 11, 2.4],
            "circle-color": "#345272", "circle-stroke-color": "#fbf9ed", "circle-stroke-width": 1}}),
        layer("place-names", "symbol", "places", {
          layout: {"text-field": text, "text-font": ["Arial"], "text-size": ["interpolate", ["linear"], ["zoom"], 0, 10, 10, 14],
            "text-offset": [0,.45], "text-anchor": "top", "symbol-sort-key": ["coalesce", ["get", "min_zoom"], 10]},
          paint: {"text-color": "#263b4b", "text-halo-color": "#fffdf5", "text-halo-width": 1.2}}),
        layer("pois", "circle", "pois", {minzoom: 14, paint: {"circle-radius": 2.5, "circle-color": "#825899",
          "circle-stroke-color": "#fff", "circle-stroke-width": .6}}),
      ],
    };
  }
  root.OfflinePlanetStyle = planetStyle;
})(typeof window !== "undefined" ? window : globalThis);
