"""Rebuild the map's public-domain snapshot from a pinned Natural Earth release."""
import argparse
import hashlib
import json
from pathlib import Path
import urllib.request

URL = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/"
       "geojson/ne_110m_admin_0_countries.geojson")
SHA256 = "6866c877d39cba9c357620878839b336d569f8c662d3cfab4cb1dbe2d39c977f"
ROOT = Path(__file__).resolve().parents[1]


def round_coords(value):
    return [round_coords(v) for v in value] if isinstance(value, list) else round(value, 3)


def build(raw, target):
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError("Unexpected upstream SHA-256; no files were written")
    features = []
    for feature in json.loads(raw)["features"]:
        p = feature["properties"]
        g = feature["geometry"]
        features.append({
            "type": "Feature",
            "id": str(p["NE_ID"]),
            "properties": {"name": p["ADMIN"], "nameFa": p.get("NAME_FA") or p["ADMIN"],
                           "code": p["ADM0_A3"], "continent": p["CONTINENT"]},
            "geometry": {"type": g["type"], "coordinates": round_coords(g["coordinates"])},
        })
    payload = json.dumps({"type": "FeatureCollection", "features": features},
                         separators=(",", ":"), ensure_ascii=True)
    target.mkdir(exist_ok=True, parents=True)
    (target / "world.geojson").write_bytes((payload + "\n").encode())
    (target / "world-data.js").write_bytes(("window.WORLD_DATA = " + payload + ";\n").encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="Local copy of the exact pinned upstream GeoJSON")
    args = parser.parse_args()
    if args.source:
        raw = args.source.read_bytes()
    else:
        with urllib.request.urlopen(URL, timeout=30) as response:
            raw = response.read(2_000_000)
    build(raw, ROOT / "data")


if __name__ == "__main__":
    main()
