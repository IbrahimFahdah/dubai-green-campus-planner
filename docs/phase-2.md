# Phase 2 | Deira study planner

[Open the local planner](http://127.0.0.1:8720) · [Baseline screenshot](../planner-ui/overview.png)

## Run locally

From the project root in PowerShell with Python 3.12 and Node 24, build the UI before starting FastAPI. One localhost service serves both the API and production build. No external tile server or key is needed.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r planner-api/requirements.txt
npm.cmd ci --prefix planner-ui
npm.cmd run build --prefix planner-ui
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_deira.py -v
.\.venv\Scripts\python.exe -m uvicorn main:app --app-dir planner-api --host 127.0.0.1 --port 8720
```

For the browser test in another PowerShell window, set CHROME_PATH to a local Chromium executable. The following path was used on the development machine.

```powershell
$env:CHROME_PATH="$HOME\AppData\Local\ms-playwright\chromium_headless_shell-1194\chrome-win\headless_shell.exe"
node planner-ui/check.mjs
```

The browser test starts in Garden Court and tests drawing on the blank site. Its intentional out-of-bounds edit returns HTTP 422. To test disk persistence, start a test server with DEIRA_OPTIONS_DIR pointing to a disposable folder and set TEST_OPTION_SAVE=1 for the browser test. Set PLANNER_URL to the test server URL if using a different port.

## How to use

- The east lot is the sole study area. Click mapped features for source details. Internal parking routes are removed from the design map. The source snapshot retains them.
- Choose a proposal tool, click vertices in 2D and finish. For bridges start inside the selected lot and end at or outside the HQ or Block B outline. Review any access warnings in the sidebar. Numeric edits apply on blur or Enter. Select an item to redraw, move in projected metres, rotate clockwise, scale, or change dimensions. Use Undo to revert.
- Click 3D to inspect proposals and the [estimated HQ model](hq-references.md). Toggle Nearby heights to show neighboring buildings with OSM heights. These start flat to avoid obstructing the lot. See the [3D preview](../planner-ui/hq-3d.png).
- Under **Design option**, enter a new option name and click **Save option**. Each save creates a separate dated JSON file under `design-options/` on the planner computer. Select a saved name to reopen it. The browser remembers the last selected option. Unsaved changes are temporary. Back up this folder separately since Git ignores it.
- GET /api/options returns the library and the editable starter. POST /api/options validates the proposal before writing a new snapshot. Metrics are recalculated on load. These files are local working designs, separate from the future export contract. Historical synthetic fixtures remain isolated.

## Block B height in 3D

The user confirmed that DM Block B matches the HQ height. Select **3D** and **View Block B** to inspect the [photo-based model](hq-references.md). Recenter restores the plan. The 3D view shows both buildings at the same estimated roof height (30.98 m), independent of Nearby heights. The opening is modeled as a full-depth void for display. Its actual depth and the floor elevations remain unknown.

## Garden Court

Select a building in 2D, 3D or the item list and set **Parking levels**. The lowest floors, starting at ground, become parking within the existing envelope. **Floors** still represents the total storey count. The optional **Spaces per deck** field is a proposed capacity input. Total supply adds every building's levels times its spaces per deck, plus surface and basement inputs. Missing counts for any active component keep supply unknown. The preview needs a minimum average storey pitch of 2.4 m to fit the model assets. This is a display constraint only.

The revised starter assigns the ground floor of Civic services to parking and leaves two civic floors above it. Above-ground parking accounts for 2,064 m² of the 16,428 m² gross estimate, leaving 14,364 m² for other uses. Gross floor area and FAR here are geometric totals including podium parking. No assumption has been made about regulatory exclusions. The dark blue-gray band in 3D represents the parking floors. Existing saves keep their original program unless you change and save a new option.

The editable proposal follows the long northern edge of the east lot. The five-storey municipal wing is closest to HQ. A three-storey civic wing frames the other side of the gardens. A two-storey innovation pavilion faces the main promenade. Four pedestrian routes and three PV canopies organize access. The planting shapes are proposed areas. No climate benefits have been simulated. One potential basement and zero surface spaces are design choices. Supply, access and feasibility need study. The [Phase 2B bridge study](hq-references.md) reaches DM Block B across 19b Street in plan only. The deck reaches the Block B envelope. No doorway or landing level is verified. Earlier options retain their original endpoints. Select **Blank site** to draw independently.

## Source register and checks

The user selected [OSM way 680619106](https://www.openstreetmap.org/way/680619106) immediately east of [HQ way 23978061](https://www.openstreetmap.org/way/23978061). [Dubai Municipality](https://www.dm.gov.ae/contact/dubai-municipality-head-office/) identifies the head office at Building 20, Baniyas Road, Al Rigga. The [municipal Makani manual](https://stgportalnew.dm.gov.ae/wp-content/uploads/2017/05/Makani-Public-Web-Service-Access.pdf#page=3) contains a coordinate example at 25.2646373 N, 55.312168 E, about 5.3 m outside that OSM footprint. It is a documentation example only. The application does not move the outline to fit it.

The [source snapshot](../data/deira-osm.json) was retrieved on 13 December 2026 from the [OSM map API](https://api.openstreetmap.org/api/0.6/map.json?bbox=55.307,25.260,55.318,25.269). © OpenStreetMap contributors, distributed under [ODbL](https://www.openstreetmap.org/copyright). SHA-256 9801FD021E3E28C446CAE83CFDAE9D514E0F475B050BFC44CDE61D10F06423E2. Preserve its bytes and feature versions. Treat refreshes as reviewed changes. No source geometry is generated if the snapshot is missing.

Manually inspected [Esri World Imagery](https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer) tiles at zoom 18, columns 171348–171350, rows 112047–112048. They show parking east of the HQ and neighboring roads. Acquisition date and positional error unknown. Imagery is excluded from the app. No cadastral or survey evidence has been supplied. The lot and building 436235114 share an edge of about 33.5 m with zero area overlap. The HQ and lot footprints are roughly 24 m apart at their closest points. Neither distance establishes bridge feasibility.

The API filters valid OSM ways within 310 m of the east lot. Road, aisle and path segments outside the lot remain visible and checked. The reader includes one reviewed building relation for DM Block B. Each feature keeps its source ID, edit timestamp and version. Road widths, rights of way and permitted heights require evidence.

## Measurement and editing rules

GET /api/context returns WGS84 GeoJSON. POST /api/measure transforms drawn coordinates into EPSG:32640 and returns accepted footprints and metrics together. The east parking outline measures approximately 15,779 m² on this snapshot. This is neither a surveyed area nor a developable area. Estimated GFA sums footprint times user-entered floors. FAR divides estimated GFA by mapped area. Landscape percentage uses the same denominator. PV area is plan projection. Proposed parking equals user-entered surface supply plus levels times spaces per level. Missing inputs remain unknown.

New drawing controls initialize with editable design defaults only after explicit drawing. Buildings start at 12 m and three floors, PV at 4 m, walkways at 2 m wide and bridges at 4 m wide with deck Z of 8 m. The 3D preview uses a thin display slab for elevated elements. These are proposal parameters, never claims about existing conditions or permitted clearances.

The API blocks outside footprints, unintended plan overlaps, building conflicts and ground proposals crossing fixed road centerlines. It warns on mapped aisles and footways and on bridge crossings. Canopies can cover planting or walking routes. Bridges may span ground proposals. Z separation, structures, access, widths, actual landing permissions and compliance remain unverified. A rejected change preserves the previously accepted plan. The field checks establish geometric consistency only.
