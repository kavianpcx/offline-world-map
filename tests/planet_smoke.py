"""Open real regional and low-zoom global Protomaps archives with networking disabled."""
import os
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright, expect


def run(regional, worldwide):
    root = Path(__file__).resolve().parents[1]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROME_BIN"),
                                    args=["--enable-unsafe-swiftshader", "--use-gl=angle",
                                          "--use-angle=swiftshader"])
        for size in ({"width": 1200, "height": 800}, {"width": 390, "height": 750}):
            page = browser.new_page(viewport=size, offline=True)
            page.set_default_timeout(12000)
            requests, exceptions = [], []
            page.on("request", lambda r: requests.append(r.url))
            page.on("pageerror", lambda e: exceptions.append(str(e)))
            page.goto((root / "planet.html").as_uri())
            status, control = page.get_by_role("status"), page.get_by_label("Open a local Protomaps v4 archive")
            expect(control).to_be_enabled()
            control.set_input_files(regional)
            expect(status).to_contain_text("Regional")
            expect(page.locator("canvas.maplibregl-canvas")).to_be_visible()
            for layer in ("roads", "place-names", "land"):
                page.wait_for_function("(layer) => OfflinePlanet.countVisible(layer) > 0", arg=layer)
            page.get_by_role("button", name="Zoom in").click()
            page.wait_for_function("() => OfflinePlanet.countVisible('buildings') > 0")
            before = page.evaluate("OfflinePlanet.countVisible('roads')")
            assert before > 0
            control.set_input_files({"name": "bad.pmtiles", "mimeType": "application/octet-stream", "buffer": b"bad"})
            expect(status).to_contain_text("Previous map kept")
            assert page.evaluate("OfflinePlanet.countVisible('roads')") > 0
            control.set_input_files(worldwide)
            expect(status).to_contain_text("Worldwide")
            for layer in ("boundaries", "place-names", "land"):
                page.wait_for_function("(layer) => OfflinePlanet.countVisible(layer) > 0", arg=layer)
            expect(page.get_by_role("button", name="Fit archive")).to_be_enabled()
            page.get_by_role("button", name="Fit archive").click()
            assert not exceptions, exceptions
            assert requests and all(u.startswith(("file:", "blob:")) for u in requests), requests
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.close()
        browser.close()
    print("PASS: actual offline regional roads/buildings/labels and global boundary/label tiles on desktop & mobile, zero network.")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: python3 tests/planet_smoke.py regional.pmtiles world-low-zoom.pmtiles")
    run(*(Path(p).resolve() for p in sys.argv[1:]))
