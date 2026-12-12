/* Small RFC 7946 layer adapter. No HTML, file access, or network calls. */
((root) => {
  "use strict";
  const limits = Object.freeze({bytes: 4 * 1024 * 1024, features: 3000, positions: 60000, marks: 6000});
  const project = ([lon, lat]) => [+(lon + 180).toFixed(6), +(90 - lat).toFixed(6)];

  function prepare(input) {
    if (!input || input.crs || !["FeatureCollection", "Feature"].includes(input.type)) {
      throw new Error("Expected an RFC 7946 Feature or FeatureCollection (WGS 84).");
    }
    const items = input.type === "FeatureCollection" ? input.features : [input];
    if (!Array.isArray(items) || items.length === 0 || items.length > limits.features) {
      throw new Error("Choose a non-empty GeoJSON file with at most 3,000 features.");
    }
    const marks = [], bounds = [Infinity, Infinity, -Infinity, -Infinity];
    let positions = 0;
    const position = p => {
      if (!Array.isArray(p) || (p.length < 2 || p.length > 3) || !p.every(Number.isFinite) ||
          Math.abs(p[0]) > 180 || Math.abs(p[1]) > 90) {
        throw new Error("Invalid coordinates; use [longitude, latitude] in degrees.");
      }
      if (++positions > limits.positions) throw new Error("Layer exceeds 60,000 positions.");
      const [x, y] = project(p);
      bounds[0] = Math.min(bounds[0], x); bounds[1] = Math.min(bounds[1], y);
      bounds[2] = Math.max(bounds[2], x); bounds[3] = Math.max(bounds[3], y);
      return [x, y];
    };
    const each = (value, fn, min = 1) => {
      if (!Array.isArray(value) || value.length < min) throw new Error("Invalid or empty geometry.");
      for (const element of value) fn(element);
    };
    const line = (value, closed = false) => {
      const out = [];
      each(value, p => out.push(position(p)), closed ? 4 : 2);
      if (closed && (value[0][0] !== value.at(-1)[0] || value[0][1] !== value.at(-1)[1])) {
        throw new Error("Polygon rings must be closed.");
      }
      return out.map(([x, y], i) => (i ? "L" : "M") + x + " " + y).join(" ") + (closed ? "Z" : "");
    };
    const push = mark => {
      if (marks.length >= limits.marks) throw new Error("Layer exceeds 6,000 drawable shapes.");
      marks.push(mark);
    };
    for (const feature of items) {
      if (feature?.type !== "Feature") throw new Error("Invalid GeoJSON feature.");
      const name = typeof feature.properties?.name === "string" ? feature.properties.name.slice(0, 160) : "";
      const point = coords => push({kind: "point", xy: position(coords), name});
      const road = coords => push({kind: "line", d: line(coords), name});
      const area = coords => {
        const rings = [];
        each(coords, r => rings.push(line(r, true)));
        push({kind: "area", d: rings.join(" "), name});
      };
      const g = feature.geometry;
      switch (g?.type) {
        case "Point": point(g.coordinates); break;
        case "MultiPoint": each(g.coordinates, point); break;
        case "LineString": road(g.coordinates); break;
        case "MultiLineString": each(g.coordinates, road); break;
        case "Polygon": area(g.coordinates); break;
        case "MultiPolygon": each(g.coordinates, area); break;
        default: throw new Error("Unsupported geometry. Use points, lines, or polygons (including Multi types).");
      }
    }
    return {marks, bounds, features: items.length, positions};
  }

  root.OfflineWorldGeo = Object.freeze({project, prepare, limits});
})(typeof window !== "undefined" ? window : globalThis);
