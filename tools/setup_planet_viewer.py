"""Download and verify the pinned browser libraries once. The viewer then runs offline."""
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
ASSETS = {
    "maplibre-gl.js": ("maplibre-gl@5.15.0/dist/maplibre-gl.js", "29f5c00792a339ae89dc3e10271c3ccd8ae6ec9be9440f3e2e401686b8ca7e5d"),
    "maplibre-gl.css": ("maplibre-gl@5.15.0/dist/maplibre-gl.css", "1dae8925ee5906e442f0fd7028dded2884381b9acd7a780e5270025e09fc7c5e"),
    "pmtiles.js": ("pmtiles@4.4.0/dist/pmtiles.js", "4aa8f046955d77116fc1c9bb71bc49d174654342af8f1284aa34c625c71fd676"),
}


def main():
    vendor = ROOT / "vendor"
    vendor.mkdir(exist_ok=True)
    for name, (path, expected) in ASSETS.items():
        dest = vendor / name
        if dest.is_file() and sha256(dest.read_bytes()).hexdigest() == expected:
            continue
        with urlopen(f"https://cdn.jsdelivr.net/npm/{path}", timeout=30) as response:
            data = response.read(2_000_001)
        if len(data) > 2_000_000 or sha256(data).hexdigest() != expected:
            raise SystemExit(f"Integrity verification failed for {name}.")
        stage = dest.with_suffix(".tmp")
        stage.write_bytes(data)
        stage.replace(dest)
    print("Verified local browser assets. Open planet.html, then choose a local Protomaps archive.")


if __name__ == "__main__":
    main()
