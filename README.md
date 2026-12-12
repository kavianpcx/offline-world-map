# Offline World Map

An **MIT-licensed** map viewer and reusable offline GeoJSON, with no API key or map service at runtime. The bundled Natural Earth data is public domain. **No Google Maps content is included.**

| Layer | Included | Scale / detail |
| --- | --- | --- |
| [Countries and territories](data/world.geojson) | 177 polygon features | Global overview, Natural Earth 1:110m |
| [Cities and towns](data/places.geojson) | 243 searchable points, including Los Angeles | Selected populated places, Natural Earth 1:110m |
| [Los Angeles road example](examples/los-angeles-roads.geojson) | 29 real Natural Earth road features | Small 1:10m regional example; not a street network |
| Custom overlay | Your local GeoJSON file | Detail depends on the data you supply |

## Detailed world map: roads, cities, and boundaries

The optional **Detailed map** viewer opens a **local Protomaps v4 vector PMTiles** archive. A full planet archive is worldwide in Web Mercator (roughly ±85° latitude); a regional archive shows only its selected region. The same viewer works with either. On its map you can inspect cities and towns, road lines and names where mapped, administrative boundaries, water, and buildings/POIs where present and zoomed in. The archive is not included in GitHub.

1. Extract the complete [project ZIP](https://github.com/kavianpcx/offline-world-map/archive/refs/heads/main.zip). In that folder, run this once while online to fetch and verify pinned local copies of [MapLibre GL JS](https://github.com/maplibre/maplibre-gl-js) and [PMTiles](https://github.com/protomaps/PMTiles):
   ```bash
   python3 tools/setup_planet_viewer.py
   ```
2. Get the full version 4 PMTiles from the official [Protomaps builds page](https://maps.protomaps.com/builds/) and compare its BLAKE3 hash against the one listed there (`b3sum your-file.pmtiles`). It is large: the December 12, 2026 build was about **140 GB (131 GiB)** and contained zoom levels 0–15. Sizes and current URLs change; a filesystem with large-file support and enough storage is required. Or get a smaller worldwide file with only overview zooms, or a full-detail extract for the area you need, using the [official PMTiles CLI](https://docs.protomaps.com/pmtiles/cli#extract):
   ```bash
   # Copy a current v4 archive URL from the builds page.
   PLANET_URL='https://build.protomaps.com/YYYYMMDD.pmtiles'
   pmtiles extract "$PLANET_URL" world-overview.pmtiles --maxzoom=2
   pmtiles extract "$PLANET_URL" los-angeles.pmtiles --bbox=-118.282,34.027,-118.217,34.075 --maxzoom=15
   ```
   These commands download only the tile ranges needed from the archive, not the entire planet. The first is worldwide but far too coarse for street use; the second has regional street detail only. If you have the full file locally, use its path in place of `$PLANET_URL` to extract without internet. See [official download details](https://docs.protomaps.com/basemaps/downloads).
3. Open **planet.html** (or **Open detailed map** from the overview), choose your trusted local `.pmtiles` and use the zoom or **Fit archive** controls. No API key, server, or internet is needed now. The viewer reads visible tile ranges from the selected file instead of loading the whole file into memory. Requires a recent WebGL-enabled browser; labels use system fonts and some scripts or characters may render differently. Use **index.html** for the lightweight built-in overview without any setup.

The rendered vector tiles are a [selection of map layers and properties](https://docs.protomaps.com/basemaps/layers), not every record in OpenStreetMap or every street on Earth. Data coverage and names depend on the snapshot and location. **No built-in directions, street-address search, or Google Maps data.** Data is from OpenStreetMap/Natural Earth as packaged by Protomaps; keep [OpenStreetMap attribution and ODbL notices](https://www.openstreetmap.org/copyright).

### Download only one city or country

Open **[Download a region](region.html)**. Search a bundled **city** (and choose its approximate radius), select a **country or territory**, or enter a **custom bounding box** for a city or area that is not listed. Pick a detail level and **Save download profile**. The browser only creates a small `region.json`; no map files or tracking requests leave this page.

Install the [official PMTiles CLI](https://docs.protomaps.com/pmtiles/cli). Put the profile in the extracted project folder and run:

```bash
python3 tools/download_region.py region.json
```

If the build listing is unavailable, choose a current v4 build date from the official listing and add `--build YYYYMMDD`.

On Windows use `py -3` if `python3` isn't available. If the CLI is not on PATH, pass `--pmtiles /path/to/pmtiles` (quote paths containing spaces). Use `--plan-only` for an offline preview, or `--out my-area.pmtiles` to choose a new output file. The command gets the current official Protomaps v4 build and downloads just the selected ranges. Open the resulting `.pmtiles` in **planet.html**. It works offline after the download and one-time viewer setup.

Country mode uses the bundled, simplified Natural Earth country boundary, not a rectangular cutout; tile edges can include neighbors and overseas territories can make a download larger. Cities use a box that extends approximately the selected radius from the center. A conservative 15,000 candidate-tile guard blocks large regions at high detail; lower the detail or select a smaller custom area. Candidate tile counts are not file-size estimates. Areas crossing the date line can be downloaded as two custom boxes if needed.

### Raw worldwide data for app developers

If you need to process *all recorded OSM features and available tags* rather than the display subset, get the separate official [Planet OSM PBF snapshot and matching checksum](https://planet.openstreetmap.org/pbf/). This is a raw OSM database export, not a file the viewer can open. It includes OSM-mapped nodes, ways, relations and tags at that point in time, not features nobody mapped. Use an OSM-aware import pipeline (such as osmium or Planetiler) and plan disk space for processing/indexes as well as the download. Routing, geocoding, address search or custom styles need their own data-processing pipeline; a PBF or PMTiles file alone does not provide those services.

## Open it offline

1. [Download the ZIP](https://github.com/kavianpcx/offline-world-map/archive/refs/heads/main.zip) and extract the **whole** archive.
2. Open **index.html**. Search `لس آنجلس` or `Los Angeles`, toggle cities, select a country, or drag and zoom.
3. Click **Try Los Angeles roads** to see a genuine sample of Los Angeles, California, USA, including mapped portions of I-5, I-10, and I-405. The **LA road GeoJSON** link downloads that layer without internet. To use your own roads, areas or pins, select **Import local GeoJSON**. Nothing in that file is uploaded. You can try it with [the illustrative three-geometry file](examples/sample.geojson).

## Reuse it in an app

**Use the data independently:** Bundle [world.geojson](https://raw.githubusercontent.com/kavianpcx/offline-world-map/main/data/world.geojson) and/or [places.geojson](https://raw.githubusercontent.com/kavianpcx/offline-world-map/main/data/places.geojson) in your app. Both are [RFC 7946](https://datatracker.ietf.org/doc/html/rfc7946) FeatureCollections; coordinate order is **longitude, latitude**. Countries have `name`, `nameFa`, Natural Earth `code` (not always ISO), and `continent`. Cities have `name`, `nameFa`, `country`, and `capital`; some Persian names fall back to English.

**Use the viewer:** Keep its bundled scripts and assets together (for example in Android WebView local assets). From your own JavaScript loaded **after** `viewer.js`, pass a parsed object:

```js
const result = window.OfflineWorldMap.setOverlay({
  type: "Feature",
  properties: { name: "My delivery hub" },
  geometry: { type: "Point", coordinates: [-118.243, 34.052] }
}, { label: "Delivery hubs", fit: true });
console.log(result); // { features: 1, positions: 1 }
window.OfflineWorldMap.clearOverlay();
```

Each successful import replaces the previous custom overlay. Supported geometries: Point, LineString, Polygon and their Multi variants. Each import is limited to 4 MiB from the file picker, 3,000 features, 6,000 drawable shapes and 60,000 positions. Use WGS 84, and split antimeridian-crossing lines or polygons before import. GeometryCollection, raster tiles, PBF, routing, live traffic, place lookup and street addresses are not supported. The bundled overview uses an equirectangular projection; it is not intended for precise navigation.

**Need more detail?** Get a regional [Geofabrik OpenStreetMap extract](https://download.geofabrik.de/) or use [Planet OSM](https://planet.openstreetmap.org/) for large installations. Convert the layers you need to a bounded WGS 84 GeoJSON file with a GIS tool. For larger regions and street-level coverage, use an offline tile renderer and a locally packaged vector tile archive instead of feeding this viewer a planet dump. If using OSM, preserve attribution and comply with the [ODbL](https://www.openstreetmap.org/copyright). No OSM data or Google data is bundled here.

## Data provenance and tests

[Made with Natural Earth](https://www.naturalearthdata.com/), [public-domain data](https://www.naturalearthdata.com/about/terms-of-use/) from [v5.1.2](https://github.com/nvkelso/natural-earth-vector/tree/v5.1.2). Countries and places use reduced attributes and 3-decimal coordinate rounding. The road example selects lines with a vertex in the Los Angeles-area box listed in `tools/build_road_example.py` and retains those lines at 5 decimals. It is not complete street-level coverage. Upstream files are checked against SHA-256 before building. Boundaries reflect upstream cartographic choices. [Google’s terms prohibit bulk downloads and rehosting](https://cloud.google.com/maps-platform/terms), so this is not Google Maps data.

```bash
python3 tools/build_data.py
python3 tools/build_places.py
# For the optional sample rebuild, download v5.1.2 geojson/ne_10m_roads.geojson separately:
python3 tools/build_road_example.py /path/to/ne_10m_roads.geojson
python3 -m unittest discover -s tests -v
node --test tests/test_geo.js
```

The Chromium smoke tests open `file://` with networking disabled. Install Python Playwright and its Chromium, then run `python3 tests/browser_smoke.py` for the lightweight viewer. For the detailed viewer, run `python3 tests/planet_smoke.py los-angeles.pmtiles world-overview.pmtiles` after installing the assets and extracting the two archives as above. The smoke test confirms rendered roads, buildings and place labels in the high-detail region, plus global boundaries and labels at overview zoom. Use `CHROME_BIN` to point at an already installed Chromium.

## فارسی

کد نمایشگر متن‌بازه و مجوز MIT داره. داده‌های Natural Earth در مالکیت عمومی هستن و نقشه از گوگل دانلود نشده.

ZIP رو کامل استخراج کن و `index.html` رو باز کن. مرز کشورها، ۲۴۳ شهر و نقطهٔ جمعیتی و یه نمونهٔ واقعی از جاده‌های اطراف لس‌آنجلس، کالیفرنیا، آمریکا بدون اینترنت نمایش داده می‌شن. نقشه خیابون‌ها و مسیریابی کل دنیا رو نداره. برای نقشهٔ پرجزئیات جهانی، طبق بخش **Detailed world map** فایل کامل Protomaps رو یک‌بار جداگانه بگیر، بعد در `planet.html` آفلاین بازش کن. خودِ فایل حجیم داخل GitHub نیست. برای نمایش جاده‌ها یا نقاط پروژهٔ خودت، فایل GeoJSON محلی رو از **Import local GeoJSON** انتخاب کن. راهنمای ساخت با داده‌های دقیق‌تر OpenStreetMap هم بالاتر هست.

اگر فقط شهر یا کشور خاصی رو می‌خوای، **Download a region** رو باز کن، محدوده و جزئیات رو انتخاب کن و پروفایل رو ذخیره کن. دستور بالا فقط همون محدوده رو دانلود می‌کنه؛ بعد نقشه رو آفلاین در `planet.html` باز کن.
