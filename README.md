# Offline World Map

An **MIT-licensed** map viewer and reusable offline GeoJSON, with no API key, map service, or external runtime dependencies. The bundled Natural Earth data is public domain. **No Google Maps content is included.**

| Layer | Included | Scale / detail |
| --- | --- | --- |
| [Countries and territories](data/world.geojson) | 177 polygon features | Global overview, Natural Earth 1:110m |
| [Cities and towns](data/places.geojson) | 243 searchable points, including Los Angeles | Selected populated places, Natural Earth 1:110m |
| [Los Angeles road example](examples/los-angeles-roads.geojson) | 29 real Natural Earth road features | Small 1:10m regional example; not a street network |
| Custom overlay | Your local GeoJSON file | Detail depends on the data you supply |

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

The optional Chromium smoke test opens `file://` with networking disabled. Install Python Playwright and its Chromium, then run `python3 tests/browser_smoke.py`. Use `CHROME_BIN` to point at an already installed Chromium.

## فارسی

کد نمایشگر متن‌بازه و مجوز MIT داره. داده‌های Natural Earth در مالکیت عمومی هستن و نقشه از گوگل دانلود نشده.

ZIP رو کامل استخراج کن و `index.html` رو باز کن. مرز کشورها، ۲۴۳ شهر و نقطهٔ جمعیتی و یه نمونهٔ واقعی از جاده‌های اطراف لس‌آنجلس، کالیفرنیا، آمریکا بدون اینترنت نمایش داده می‌شن. نقشه خیابون‌ها و مسیریابی کل دنیا رو نداره. برای نمایش جاده‌ها یا نقاط پروژهٔ خودت، فایل GeoJSON محلی رو از **Import local GeoJSON** انتخاب کن. راهنمای ساخت با داده‌های دقیق‌تر OpenStreetMap هم بالاتر هست.
