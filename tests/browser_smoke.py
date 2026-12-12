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
        search = page.get_by_role("searchbox")
        search.fill("ایران")
        search.press("Enter")
        expect(page.get_by_role("status")).to_contain_text("Iran")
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
        expect(page.get_by_role("status")).to_contain_text("World overview")
        page.get_by_role("button", name="Zoom in").click()
        assert map_svg.get_attribute("viewBox") != "0 0 360 180"
        search.fill("no-such-country")
        expect(page.get_by_text("No matches")).to_be_visible()
        with page.expect_download() as downloaded:
            page.get_by_role("link", name="Download GeoJSON").click()
        assert json.loads(downloaded.value.path().read_bytes()) == json.loads((root / "data/world.geojson").read_bytes())
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors, errors
        assert urls and all(url.startswith(("file:", "blob:")) for url in urls), urls
        page.close()
    print("PASS: file:// offline, desktop & mobile, Persian search, drag, zoom, reset and matching GeoJSON download")
