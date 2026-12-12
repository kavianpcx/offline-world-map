"""Browser profile test, optionally save the exact city and country profiles for real extraction."""
import json
import os
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
output = Path(sys.argv[1]) if len(sys.argv) > 1 else None
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROME_BIN"))
    for width in (1200, 390):
        page = browser.new_page(viewport={"width": width, "height": 800}, offline=True)
        urls, errors = [], []
        page.on("request", lambda r: urls.append(r.url))
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto((root / "region.html").as_uri())
        submit = page.get_by_role("button", name="Save download profile")
        kind, query, zoom = (page.locator(f"#{name}") for name in ("kind", "query", "zoom"))

        def save_profile(name):
            with page.expect_download() as downloaded:
                submit.click()
            assert downloaded.value.suggested_filename == "region.json"
            raw = downloaded.value.path().read_bytes()
            if output and width == 1200:
                (output / (name + ".json")).write_bytes(raw)
            return json.loads(raw)

        query.fill("لس آنجلس")
        page.locator("#radius").fill("10")
        expect(submit).to_be_enabled()
        assert save_profile("city") == {"version":1, "kind":"city", "id":"1159151569",
                                        "radiusKm":10, "maxZoom":12}
        kind.select_option("country")
        query.fill("Luxembourg")
        zoom.select_option("8")
        expect(submit).to_be_enabled()
        assert save_profile("country")["kind"] == "country"
        query.fill("Russia")
        zoom.select_option("15")
        expect(submit).to_be_disabled()
        expect(page.get_by_role("status")).to_contain_text("too large")
        kind.select_option("custom")
        for field, value in {"west":"10", "south":"44", "east":"9", "north":"46"}.items():
            page.locator(f"#{field}").fill(value)
        expect(submit).to_be_disabled()
        page.locator("#east").fill("10.03")
        page.locator("#north").fill("44.04")
        expect(submit).to_be_enabled()
        assert save_profile("custom")["bbox"] == [10,44,10.03,44.04]
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors, errors
        assert urls and all(url.startswith(("file:", "blob:")) for url in urls), urls
        page.close()
    print("PASS: file:// offline city/country/custom profiles, large-region warning, mobile layout")
