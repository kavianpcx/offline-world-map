# Offline World Map

This viewer is open-source under the [MIT License](LICENSE). The bundled Natural Earth data is public domain.

A reusable vector map of the world for offline apps. It includes a global country-boundary layer with **177 country and territory features**, plus a browser viewer with zoom, drag, and English/Persian search. It doesn't call a maps API, require a server, or include third-party fonts or JavaScript packages.

## Open the map

1. [Download the project ZIP](https://github.com/kavianpcx/offline-world-map/archive/refs/heads/main.zip) and extract the whole folder.
2. Open **index.html** in a browser. Keep the files together. No internet is needed after download.

Use the search field to find a country, or click it on the map. Use the +/− controls to zoom, drag to pan, and Reset to go back to the full world view.

## Use it in your app

Download [world.geojson](https://raw.githubusercontent.com/kavianpcx/offline-world-map/main/data/world.geojson) and bundle it as a local asset. It is an RFC 7946-style GeoJSON FeatureCollection using WGS 84 longitude/latitude pairs. Each feature has a stable Natural Earth ID within this pinned snapshot, along with `name`, `nameFa`, `code` (Natural Earth ADM0_A3, not always an ISO code), and `continent`. There are Polygon and MultiPolygon geometries.

- **Web or desktop:** render the GeoJSON in a local layer with the library you already use, or reuse this project's dependency-free SVG viewer.
- **Android:** keep the GeoJSON under `app/src/main/assets/` and load it with your map renderer, or bundle the entire viewer in local WebView assets. APK packaging is up to the host app.

This is a low-detail **1:110 million overview**, not a street map. It doesn't include street names, addresses, businesses, traffic, routing, satellite imagery, or every small island. Boundaries reflect the upstream dataset's cartographic choices. For more boundary detail use Natural Earth's 1:50m or 1:10m layers. For roads or street-level map sources, use appropriate [OpenStreetMap extracts](https://download.geofabrik.de/) or [Planet OSM](https://planet.openstreetmap.org/) under the [ODbL](https://www.openstreetmap.org/copyright); those are separate datasets, not included. Do not bulk-download the public OSM tile service.

## Source and build

Made with [Natural Earth](https://www.naturalearthdata.com/), pinned to [v5.1.2](https://github.com/nvkelso/natural-earth-vector/tree/v5.1.2) and verified with SHA-256; properties are reduced and coordinates are rounded to three decimal places. Natural Earth's [data is public domain](https://www.naturalearthdata.com/about/terms-of-use/). The viewer, tests, and build scripts are MIT-licensed. There is **no data from Google Maps**; [its platform terms](https://cloud.google.com/maps-platform/terms) prohibit bulk downloads and rehosting.

```bash
python3 tools/build_data.py  # downloads the pinned source only when rebuilding
python3 -m unittest discover -s tests -v
```

Optional browser smoke test with Playwright for Python and a Chromium install:
`python3 tests/browser_smoke.py`. Use `CHROME_BIN` to specify your Chromium executable if needed.

## فارسی

کد نمایشگر متن‌بازه و مجوز MIT داره. داده‌های Natural Earth در مالکیت عمومی هستن.

فایل ZIP رو دانلود و کامل استخراج کن، بعد `index.html` رو باز کن. نقشه و جست‌وجوی فارسی/انگلیسی بدون اینترنت و بدون کلید API کار می‌کنن. برای استفاده توی اپ خودت، `data/world.geojson` رو به‌عنوان فایل محلی همراه اپ بگذار. این نسخه مرز کشورها رو در مقیاس جهانی نشون می‌ده، نه خیابون، آدرس یا مسیریابی. داده‌ها از Natural Earth هستن، نه Google Maps.
