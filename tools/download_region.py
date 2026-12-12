"""Download one selected area from the official Protomaps archive using go-pmtiles."""
import argparse
from datetime import datetime
import errno
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
LAT = 85.0511287
LIMIT = 15000
BUILDS = "https://build-metadata.protomaps.dev/builds.json"
SOURCE = "https://build.protomaps.com/"


def bounds(points):
    pairs = list(points)
    return [min(p[0] for p in pairs), min(p[1] for p in pairs),
            max(p[0] for p in pairs), max(p[1] for p in pairs)]


def candidate_tiles(boxes, zoom):
    total = 0
    for level in range(zoom + 1):
        n = 2 ** level

        def x(lon):
            return min(n - 1, max(0, math.floor((lon + 180) / 360 * n)))

        def y(lat):
            radians = math.radians(max(-LAT, min(LAT, lat)))
            return min(n - 1, max(0, math.floor((1 - math.asinh(math.tan(radians)) / math.pi) / 2 * n)))

        for w, s, e, h in boxes:
            total += (x(e) - x(w) + 1) * (y(s) - y(h) + 1)
        if total > LIMIT:
            raise ValueError(f"Region exceeds {LIMIT:,} candidate tiles. Select less detail or a smaller region.")
    return total


def validate_bbox(box):
    if not isinstance(box, list) or len(box) != 4 or any(
        type(x) not in (int, float) or not -180 <= x <= 180 for x in box
    ):
        raise ValueError("Invalid area coordinates.")
    w, s, e, n = box
    if not (-180 <= w < e <= 180 and -LAT <= s < n <= LAT):
        raise ValueError("Invalid bounds. Split areas crossing the date line.")
    return box


def region(profile):
    if not isinstance(profile, dict) or type(profile.get("version")) is not int or profile["version"] != 1:
        raise ValueError("Not a version 1 region profile.")
    kind = profile.get("kind")
    zoom = profile.get("maxZoom")
    if type(zoom) is not int or not 1 <= zoom <= 15:
        raise ValueError("Maximum zoom must be between 1 and 15.")
    if kind == "bbox":
        if set(profile) != {"version", "kind", "maxZoom", "bbox"}:
            raise ValueError("Unexpected properties in custom profile.")
        box = validate_bbox(profile["bbox"])
        return "custom-region", zoom, candidate_tiles([box], zoom), box, None
    if kind not in ("country", "city"):
        raise ValueError("Choose city, country, or a custom area.")
    keys = {"version", "kind", "maxZoom", "id"}
    if kind == "city":
        keys.add("radiusKm")
    if set(profile) != keys or not isinstance(profile["id"], str):
        raise ValueError("Invalid bundled location profile.")
    path = ROOT / "data" / ("world.geojson" if kind == "country" else "places.geojson")
    feature = next((f for f in json.loads(path.read_bytes())["features"] if f["id"] == profile["id"]), None)
    if feature is None:
        raise ValueError("Unknown location ID. Generate a fresh profile from region.html.")
    name = re.sub(r"[^a-z0-9]+", "-", feature["properties"]["name"].lower()).strip("-") or kind
    geometry = feature["geometry"]
    if kind == "city":
        radius = profile.get("radiusKm")
        if type(radius) is not int or not 2 <= radius <= 100:
            raise ValueError("City radius must be a whole number between 2 and 100 km.")
        lon, lat = geometry["coordinates"]
        dy = radius / 111
        dx = dy / math.cos(math.radians(lat))
        box = validate_bbox([lon - dx, max(-LAT, lat - dy), lon + dx, min(LAT, lat + dy)])
        return name, zoom, candidate_tiles([box], zoom), box, None
    polygons = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
    return name, zoom, candidate_tiles([bounds(p[0]) for p in polygons], zoom), None, geometry


def archive_url(date=None):
    if date:
        if not re.fullmatch(r"[0-9]{8}", date):
            raise ValueError("Build date must be YYYYMMDD.")
        datetime.strptime(date, "%Y%m%d")
        return f"{SOURCE}{date}.pmtiles"
    request = Request(BUILDS, headers={
        "Accept": "application/json",
        "User-Agent": "OfflineWorldMap/1.0 (+https://github.com/kavianpcx/offline-world-map)",
    })
    try:
        with urlopen(request, timeout=30) as response:
            rows = json.loads(response.read(2_000_000))
    except (URLError, ValueError, UnicodeError) as err:
        raise ValueError("Could not read the official build listing. See "
                         "https://maps.protomaps.com/builds/ and rerun with --build YYYYMMDD.") from err
    if not isinstance(rows, list):
        raise ValueError("Unexpected official build listing. Select a current v4 date with --build YYYYMMDD.")
    names = [row["key"] for row in rows
             if isinstance(row, dict) and str(row.get("version", "")).startswith("4.")
             and re.fullmatch(r"[0-9]{8}\.pmtiles", str(row.get("key", "")))]
    if not names:
        raise ValueError("Official listing contains no current Protomaps v4 build.")
    return SOURCE + max(names)


def move_no_replace(source, dest):
    try:
        os.link(source, dest)
    except OSError as err:
        if err.errno not in (errno.EPERM, errno.ENOTSUP, errno.EXDEV, errno.ENOSYS):
            raise
        # Some filesystems disallow hard links. Exclusive creation still prevents overwrite.
        opened = False
        try:
            with dest.open("xb") as target, source.open("rb") as stream:
                opened = True
                shutil.copyfileobj(stream, target)
        except BaseException:
            if opened:
                dest.unlink(missing_ok=True)
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    parser.add_argument("--out", type=Path, help="Output file; existing files are never replaced")
    parser.add_argument("--build", metavar="YYYYMMDD", help="Use a known Protomaps v4 build date instead of the latest")
    parser.add_argument("--pmtiles", default="pmtiles", help="Path to installed official go-pmtiles executable")
    parser.add_argument("--plan-only", action="store_true", help="Validate and preview without network or download")
    args = parser.parse_args()
    try:
        with args.profile.open("rb") as stream:
            raw = stream.read(16385)
        if len(raw) > 16384:
            raise ValueError("Region profile must be 16 KiB or smaller.")
        name, zoom, count, box, geometry = region(json.loads(raw))
        dest = args.out or Path(f"{name}-z{zoom}.pmtiles")
        if dest.suffix.lower() != ".pmtiles" or dest.exists() or dest.is_symlink() or not dest.parent.is_dir():
            raise ValueError("Choose a new .pmtiles output in an existing folder.")
        print(f"Output: {dest} · zoom 0–{zoom} · up to {count:,} candidate tiles", flush=True)
        if args.plan_only:
            return 0
        if not shutil.which(args.pmtiles):
            raise ValueError("Install the official PMTiles CLI, or supply --pmtiles /path/to/pmtiles.")
        url = archive_url(args.build)
        print(f"Source: {url}", flush=True)
        with TemporaryDirectory(prefix="map-region-", dir=dest.parent) as tmp:
            archive = Path(tmp) / "region.pmtiles"
            if geometry is None:
                selector = "--bbox=" + ",".join(f"{n:.8f}" for n in box)
            else:
                boundary = Path(tmp) / "boundary.geojson"
                boundary.write_text(json.dumps(geometry), encoding="utf-8")
                selector = f"--region={boundary}"
            subprocess.run([args.pmtiles, "extract", url, str(archive), selector, f"--maxzoom={zoom}",
                            "--download-threads=2", "--overfetch=0"], check=True)
            with archive.open("rb") as stream:
                header = stream.read(127)
            if len(header) != 127 or header[:8] != b"PMTiles\x03":
                raise ValueError("Extraction did not produce PMTiles v3.")
            move_no_replace(archive, dest)
        print(f"Done. Open {dest} in planet.html.")
        return 0
    except (OSError, ValueError, UnicodeError, subprocess.CalledProcessError) as err:
        print(f"Download did not complete: {err}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
