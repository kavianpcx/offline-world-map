"use strict";
const assert = require("node:assert/strict");
const test = require("node:test");
const fs = require("node:fs");
const path = require("node:path");
require("../geo.js");
const {prepare, project, limits} = globalThis.OfflineWorldGeo;
const f = (type, coordinates) => ({type:"Feature", properties:{name:"ok"}, geometry:{type,coordinates}});
test("real projection, sample geometry types and tight bounds", () => {
  assert.deepEqual(project([-118, 34]), [62, 56]);
  const data = JSON.parse(fs.readFileSync(path.join(__dirname, "../examples/sample.geojson"), "utf8"));
  const layer = prepare(data);
  assert.deepEqual(layer.marks.map(m => m.kind), ["area", "line", "point"]);
  assert.equal(layer.features, 3);
  assert.ok(layer.bounds[2] - layer.bounds[0] < .05);
});
test("multi-geometries and polygon holes", () => {
  const pos = [0,0], line = [pos,[1,1]], ring = [pos,[1,0],[1,1],pos];
  assert.equal(prepare(f("MultiPoint", [pos,pos])).marks.length, 2);
  assert.equal(prepare(f("MultiLineString", [line,line])).marks.length, 2);
  const a = prepare(f("MultiPolygon", [[ring,ring],[ring]])).marks;
  assert.equal(a.length, 2);
  assert.equal(a[0].d.match(/Z/g).length, 2);
});
test("malformed coordinates, rings, CRS and geometry are rejected", () => {
  for (const bad of [null, {}, f("Point",[200,0]), f("Point",["0",0]), f("Point",[0,0,Infinity]),
                     f("LineString",[[0,0]]), f("Polygon",[[[0,0],[1,1],[2,2],[3,3]]]),
                     f("GeometryCollection",[]), {...f("Point",[0,0]), crs:{}}]) {
    assert.throws(() => prepare(bad));
  }
});
test("large overlays fail before rendering", () => {
  assert.throws(() => prepare(f("MultiPoint", Array(limits.marks + 1).fill([0,0]))), /drawable shapes/);
  assert.throws(() => prepare(f("LineString", Array(limits.positions + 1).fill([0,0]))), /positions/);
  assert.throws(() => prepare({type:"FeatureCollection", features:Array(limits.features+1).fill(f("Point",[0,0]))}),
                /3,000 features/);
});
