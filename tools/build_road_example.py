"""Extract a small real Tehran-area road example from the pinned Natural Earth roads."""
import argparse
import hashlib
import json
from pathlib import Path

SHA256 = "66a0c7b438e92fd124822cc5921cfa11042f48c294ade5e0f03f2c6640fd0248"
ROOT = Path(__file__).resolve().parents[1]
BOUNDS = (51.30, 35.59, 51.52, 35.86)


def build(raw, target):
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError("Unexpected upstream SHA-256; no files were written")
    x0, y0, x1, y1 = BOUNDS
    rows = []
    for feature in json.loads(raw)["features"]:
        g = feature.get("geometry") or {}
        if g.get("type") != "LineString":
            continue
        coords = g["coordinates"]
        if not any(x0 < x < x1 and y0 < y < y1 for x, y in coords):
            continue
        road_type = feature["properties"]["type"]
        rows.append({"type": "Feature", "properties": {"name": road_type, "class": road_type},
                     "geometry": {"type": "LineString",
                                  "coordinates": [[round(x, 5), round(y, 5)] for x, y in coords]}})
    payload = json.dumps({"type": "FeatureCollection", "features": rows}, separators=(",", ":"))
    target.mkdir(parents=True, exist_ok=True)
    (target / "tehran-roads.geojson").write_bytes((payload + "\n").encode())
    (target / "tehran-roads-data.js").write_bytes(("window.TEHRAN_ROADS = " + payload + ";\n").encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Local copy of v5.1.2 geojson/ne_10m_roads.geojson")
    args = parser.parse_args()
    build(args.source.read_bytes(), ROOT / "examples")


if __name__ == "__main__":
    main()
