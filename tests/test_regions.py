import json
from pathlib import Path
import tempfile
import unittest

from tools.download_region import ROOT, candidate_tiles, move_no_replace, region, validate_bbox


class RegionTest(unittest.TestCase):
    def profile(self, kind, name, zoom):
        asset = "places" if kind == "city" else "world"
        rows = json.loads((ROOT / "data" / f"{asset}.geojson").read_bytes())["features"]
        location = next(f for f in rows if f["properties"]["name"] == name)
        return {"version":1, "id":location["id"], "kind":kind, "maxZoom":zoom}

    def test_city_uses_a_bounded_distance_around_selected_city(self):
        profile = self.profile("city", "Los Angeles", 12)
        slug, zoom, tiles, box, geometry = region({**profile, "radiusKm":10})
        self.assertEqual((slug, zoom, geometry), ("los-angeles", 12, None))
        self.assertGreater(tiles, 1)
        w, s, e, n = box
        self.assertTrue(w < -118.232 < e and s < 34.049 < n)
        self.assertLessEqual(e-w, .25)

    def test_country_uses_a_polygon(self):
        slug, zoom, count, box, geometry = region(self.profile("country", "Luxembourg", 8))
        self.assertEqual((slug, zoom, box), ("luxembourg",8,None))
        self.assertGreater(count, 1)
        self.assertEqual(geometry["type"], "Polygon")

    def test_caps_and_invalid_profiles(self):
        self.assertRaises(ValueError, candidate_tiles, [[-180,-85,180,85]], 15)
        self.assertRaises(ValueError, region, self.profile("country", "Russia", 15))
        self.assertRaises(ValueError, region, {"version":1, "kind":"bbox", "maxZoom":3,
                                               "bbox":[-1,-1,1,1], "url":"https://example.com"})
        self.assertRaises(ValueError, validate_bbox, [-2,-1,float("nan"),1])
        self.assertRaises(ValueError, validate_bbox, [179,0,-179,1])

    def test_outputs_are_never_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            source, dest = path / "source", path / "dest"
            source.write_bytes(b"expected")
            move_no_replace(source, dest)
            self.assertEqual(dest.read_bytes(), b"expected")
            self.assertRaises(FileExistsError, move_no_replace, source, dest)
