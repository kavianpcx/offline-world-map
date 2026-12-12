"""Regenerate the public-domain Natural Earth cities layer."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

URL = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/"
       "geojson/ne_110m_populated_places.geojson")
SHA256 = "a86028b083182b68c7620fc6e1a8a47ee547cb9cd2fb62ccbb78bea786440899"
DATA = Path(__file__).resolve().parents[1] / "data"


def build(raw, target):
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError("Unexpected upstream SHA-256; no files were written")
    out = []
    for f in json.loads(raw)["features"]:
        p = f["properties"]
        name = p["NAME_EN"] or p["NAME"]
        out.append({
            "type": "Feature", "id": str(p["NE_ID"]),
            "properties": {"name": name, "nameFa": p["NAME_FA"] or name,
                           "country": p["ADM0NAME"], "capital": p["ADM0CAP"] == 1},
            "geometry": {"type": "Point", "coordinates": [round(x, 3) for x in f["geometry"]["coordinates"]]},
        })
    payload = json.dumps({"type": "FeatureCollection", "features": out}, separators=(",", ":"), ensure_ascii=False)
    target.mkdir(parents=True, exist_ok=True)
    (target / "places.geojson").write_bytes((payload + "\n").encode())
    (target / "places-data.js").write_bytes(("window.PLACES_DATA = " + payload + ";\n").encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    args = parser.parse_args()
    if args.source:
        raw = args.source.read_bytes()
    else:
        with urlopen(URL, timeout=30) as response:
            raw = response.read(2_000_000)
    build(raw, DATA)


if __name__ == "__main__":
    main()
