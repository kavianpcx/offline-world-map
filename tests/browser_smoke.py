"""Open the exact repo viewer via file:// with the browser offline."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROME_BIN"))
    for viewport in ({"width": 1200, "height": 800}, {"width": 375, "height": 720}):
        page = browser.new_page(viewport=viewport, offline=True)
        urls, errors = [], []
        page.on("request", lambda r: urls.append(r.url))
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.goto((root / "index.html").as_uri())
        expect(page.locator("#land path")).to_have_count(177)
        expect(page.locator("#places circle")).to_have_count(243)
        city_toggle = page.get_by_role("checkbox", name="Cities")
        city_toggle.uncheck()
        expect(page.locator("#places")).to_have_attribute("display", "none")
        search = page.get_by_role("searchbox")
        search.fill("ایران")
        search.press("Enter")
        expect(page.locator("#status")).to_contain_text("Iran")
        expect(page.locator("#land path.selected")).to_have_count(1)
        map_svg = page.locator("#map")
        zoomed = map_svg.get_attribute("viewBox")
        assert zoomed != "0 0 360 180"
        box = map_svg.bounding_box()
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.mouse.down()
        page.mouse.move(box["x"] + box["width"] / 2 + 35, box["y"] + box["height"] / 2 + 12, steps=4)
        page.mouse.up()
        assert map_svg.get_attribute("viewBox") != zoomed
        page.get_by_role("button", name="Reset").click()
        expect(map_svg).to_have_attribute("viewBox", "0 0 360 180")
        expect(page.locator("#status")).to_contain_text("World overview")
        search.fill("لس آنجلس")
        search.press("Enter")
        expect(page.locator("#status")).to_contain_text("Los Angeles")
        expect(city_toggle).to_be_checked()
        expect(page.locator("#places circle.selected")).to_have_count(1)
        page.get_by_role("button", name="Zoom in").click()
        assert map_svg.get_attribute("viewBox") != "0 0 360 180"
        search.fill("no-such-country")
        expect(page.get_by_text("No matches")).to_be_visible()
        with page.expect_download() as downloaded:
            page.get_by_role("link", name="Country GeoJSON").click()
        assert json.loads(downloaded.value.path().read_bytes()) == json.loads((root / "data/world.geojson").read_bytes())
        with page.expect_download() as downloaded:
            page.get_by_role("link", name="City GeoJSON").click()
        assert json.loads(downloaded.value.path().read_bytes()) == json.loads((root / "data/places.geojson").read_bytes())
        with page.expect_download() as downloaded:
            page.get_by_role("link", name="LA road GeoJSON").click()
        assert downloaded.value.suggested_filename == "los-angeles-roads.geojson"
        assert json.loads(downloaded.value.path().read_bytes()) == json.loads(
            (root / "examples/los-angeles-roads.geojson").read_bytes()
        )
        page.get_by_role("button", name="Try Los Angeles roads").click()
        expect(page.locator("#overlay-status")).to_contain_text("Los Angeles, USA")
        expect(page.locator("#overlay .line")).to_have_count(29)
        expect(page.locator("#overlay title").filter(has_text="I-405").first).to_have_count(1)
        x, y, width, height = map(float, map_svg.get_attribute("viewBox").split())
        assert 0 < width < 2 and x < 61.768 < x + width and y < 55.951 < y + height
        layer_input = page.get_by_label("Import local GeoJSON")
        layer_input.set_input_files(root / "examples/sample.geojson")
        expect(page.locator("#overlay-status")).to_contain_text("sample.geojson: 3 features")
        expect(page.locator("#overlay .area")).to_have_count(1)
        expect(page.locator("#overlay .line")).to_have_count(1)
        expect(page.locator("#overlay .point")).to_have_count(1)
        assert float(map_svg.get_attribute("viewBox").split()[2]) < 0.1
        layer_input.set_input_files({"name": "invalid.geojson", "mimeType": "application/geo+json", "buffer": b"{"})
        expect(page.locator("#overlay-status")).to_contain_text("Previous layer kept")
        expect(page.locator("#overlay .line")).to_have_count(1)
        page.get_by_role("button", name="Clear layer").click()
        expect(page.locator("#overlay > *")).to_have_count(0)
        out = page.evaluate("""() => OfflineWorldMap.setOverlay({
          type: 'Feature', properties: {name: '<img src=x>'},
          geometry: {type: 'Point', coordinates:[-118.243,34.052]}
        }, {fit: false, label:'Developer layer'})""")
        assert out == {"features": 1, "positions": 1}
        expect(page.locator("#overlay title")).to_have_text("<img src=x>")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors, errors
        assert urls and all(url.startswith(("file:", "blob:")) for url in urls), urls
        page.close()
    print("PASS: file:// offline, desktop & mobile, country and city searches, three matching downloads, local imports, safe error/clear, and developer API")
