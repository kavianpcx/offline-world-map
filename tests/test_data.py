import json
from pathlib import Path
import tempfile
import unittest

from tools.build_data import build
from tools.build_places import build as build_places

ROOT = Path(__file__).resolve().parents[1]
RAW = (ROOT / "data/world.geojson").read_bytes()
DATA = json.loads(RAW)


class MapDataTest(unittest.TestCase):
    def test_world_coverage(self):
        features = DATA["features"]
        self.assertEqual(DATA["type"], "FeatureCollection")
        self.assertEqual(len(features), 177)
        self.assertEqual(len({f["id"] for f in features}), 177)
        self.assertTrue({"Africa", "Antarctica", "Asia", "Europe", "North America",
                         "Oceania", "South America"}.issubset(
                            {f["properties"]["continent"] for f in features}))
        self.assertEqual(next(f["properties"]["nameFa"] for f in features
                              if f["properties"]["code"] == "IRN"), "ایران")

    def test_geometry(self):
        for f in DATA["features"]:
            g = f["geometry"]
            self.assertIn(g["type"], ("Polygon", "MultiPolygon"))
            polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
            for poly in polys:
                for ring in poly:
                    self.assertGreaterEqual(len(ring), 4)
                    self.assertEqual(ring[0], ring[-1])
                    self.assertTrue(all(-180 <= lon <= 180 and -90 <= lat <= 90 for lon, lat in ring))

    def test_offline_snapshot_matches_download(self):
        self.assertEqual((ROOT / "data/world-data.js").read_bytes(),
                         b"window.WORLD_DATA = " + RAW.rstrip(b"\n") + b";\n")

    def test_rejects_unpinned_source(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "data"
            with self.assertRaises(ValueError):
                build(b"wrong source", path)
            self.assertFalse(path.exists())

    def test_city_coverage_and_parity(self):
        raw = (ROOT / "data/places.geojson").read_bytes()
        places = json.loads(raw)["features"]
        self.assertEqual(len(places), 243)
        self.assertEqual(len({f["id"] for f in places}), len(places))
        self.assertTrue(all(f["geometry"]["type"] == "Point" for f in places))
        self.assertTrue(all(-180 <= lon <= 180 and -90 <= lat <= 90
                            for lon, lat in (f["geometry"]["coordinates"] for f in places)))
        capital = next(f for f in places if f["properties"]["name"] == "Tehran")
        self.assertEqual(capital["properties"]["nameFa"], "تهران")
        self.assertTrue(capital["properties"]["capital"])
        self.assertEqual((ROOT / "data/places-data.js").read_bytes(),
                         b"window.PLACES_DATA = " + raw.rstrip(b"\n") + b";\n")
        city = next(f for f in places if f["properties"]["name"] == "Los Angeles")
        self.assertEqual(city["properties"]["nameFa"], "لس آنجلس")
        self.assertEqual(city["properties"]["country"], "United States of America")

    def test_city_build_rejects_unpinned_source(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "data"
            with self.assertRaises(ValueError):
                build_places(b"wrong source", path)
            self.assertFalse(path.exists())

    def test_los_angeles_roads_example(self):
        raw = (ROOT / "examples/los-angeles-roads.geojson").read_bytes()
        features = json.loads(raw)["features"]
        self.assertEqual(len(features), 29)
        self.assertTrue({"5", "10", "405"}.issubset({f["properties"]["route"] for f in features}))
        for f in features:
            self.assertEqual(f["geometry"]["type"], "LineString")
            self.assertTrue(any(-118.55 < x < -118.05 and 33.85 < y < 34.20
                                for x, y in f["geometry"]["coordinates"]))
        self.assertEqual((ROOT / "examples/los-angeles-roads-data.js").read_bytes(),
                         b"window.LOS_ANGELES_ROADS = " + raw.rstrip(b"\n") + b";\n")
