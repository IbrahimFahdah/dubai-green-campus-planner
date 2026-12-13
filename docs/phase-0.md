# Phase 0 | Design package 1.0.0

## Run locally

From the repository root with Python 3.12 in PowerShell, use the supplied ZIP or regenerate it with the optional fixture command. No database, web server or Blender installation is needed.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe sample_fixture.py
.\.venv\Scripts\python.exe contract.py sample-data/synthetic.zip
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_contract.py -v
```

The fixture command replaces only the synthetic ZIP. Validation exits nonzero on errors. Tests exercise both reader modules directly.

## Architecture and proposed interfaces

The brief identifies a surface car park beside Municipality HQ in Deira as the study target. The two applications share a versioned file format. Neither needs the other service running. The only implemented API is Python. Each reader exposes `load(path)` returning the validated document dictionary and a Shapely geometry dictionary keyed by stable ID.

| Location | Responsibility |
| --- | --- |
| planner-ui/ | Reserved for React, TypeScript, MapLibre and Three.js |
| planner-api/reader.py | Project display geometry into metric coordinates. Future FastAPI modules handle site import, editing, deterministic geometry, climate screening, scoring and export |
| viz-agent/reader.py | Translate metric geometry to a local origin. Future worker preflights packages before headless Blender and FFmpeg |
| contract.py and schemas/ | Bundle with each service. Validate independently of any running planner |
| sample-data/ and tests/ | Synthetic ZIP and contract tests |
| docs/ | Decisions and open questions |

Proposed future HTTP routes use JSON unless stated otherwise. POST /sites/import returns a site ID and provenance. POST /scenarios creates alternatives. PATCH /scenarios/{id} accepts edits against a revision. GET /scenarios/{id} returns layers, assumptions, constraints and metrics. POST /scenarios/{id}/exports freezes a revision as application/zip. POST /renders accepts that ZIP and returns a job ID. GET /renders/{id} reports status and artifacts. Reject invalid input with 422 and stale edits with 409. Keep AI suggestions auditable and separate from deterministic results.

Proposed later commands from each component directory are `npm run dev`, `python -m uvicorn main:app --reload` and `python worker.py ../sample-data/synthetic.zip` respectively. These entry points are intentionally pending.

## Contract rules

[Draft 2020-12 schema](../schemas/1.0.0/package.schema.json) validates one object keyed by exact root filenames, with UTF-8 JSON values decoded from the ZIP. Only the 12 required members and optional opaque massing.glb are accepted. The test reader caps uncompressed size at 64 MiB. GLB contents are ignored and cannot replace required geometry. Optional terrain and licensed asset metadata need a versioned extension. Reject unknown versions. Publish schema changes in a new version directory with fixtures and tests. Never modify a frozen revision. Preserve IDs across edits and increment revision on freeze.

| Member | Meaning |
| --- | --- |
| manifest.json | Scenario, revision, timestamps, synthetic flag, CRS, units and source register. Null uncertainty means unknown |
| site.geojson | One site polygon |
| context.geojson | One HQ footprint, optional neighboring masses and surrounding fixed road centerlines |
| roads.geojson | At least one fixed study road centerline with full width. Include each road once across both layers |
| buildings.geojson | Proposed footprints, base, total height, floor count and material hints |
| landuse.geojson | Program polygons with use and operating environment |
| landscape.geojson | Planting zones and canopy or shade footprints with vertical extents for structures |
| connections.geojson | Paths or ordered bridge centerlines, full widths, landing IDs, positions and deck levels |
| parameters.json | Separate contextual and regulatory heights, evidence reference, parking strategy and assumptions |
| metrics.json | Calculation status and named values with units, method, source and assumption flag |
| climate.json | Analysis status, weather reference, limitations and traceable results |
| visualization.json | Local origin, axes and mandatory conceptual label |

FeatureCollections use 2D WGS84 [longitude, latitude] degrees (OGC:CRS84). MapLibre can project these to Web Mercator for display. Compute in WGS84 / UTM 40N (EPSG:32640) with longitude first. Local X and Y subtract the projected visualization origin from easting and northing. Z increases upward in metres from a shared, arbitrary ground plane at zero. No geodetic elevation is implied. Surface and deck levels are absolute in that frame. Top equals base_z_m plus height_m. Storeys do not determine height. Interpolate deck levels by distance along the alignment.

Feature IDs are globally unique. Each feature references a source and marks assumptions. Empty proposed layers are allowed for baseline use. Never infer absent features. Bridge ends must coincide with the first and last vertices and their respective mass boundaries within 1 mm in the metric frame. Deck levels must fall within the mass envelopes. This tolerance tests serialization only. Physical clearances, accessible routes, coverage, setbacks, overlaps and engineering feasibility require later checks.

## Evidence and unresolved risks

- The fixture uses an arbitrary UTM grid starting at (500000, 2800000) m. Every feature is assumed. No actual parcel area, location, measured HQ height or legal entitlement follows from it.
- Verify boundaries, ownership, development rights, HQ dimensions, setbacks, road rights, access, security, attachments and permits against sourced evidence. Retain capture dates and positional uncertainty. A source ID alone cannot establish authority. Unknown legal height stays null and unverified.
- Parking demand and replacement requirements are unknown. Basement options depend on utilities, groundwater, access, structure and cost.
- Weather source, periods, thresholds and model fidelity remain open. Neither shade nor a visual demonstrates comfort. No performance results were generated.
- Check Blender dependency isolation, asset licensing, compute and resolution later. A separate Python preflight process can keep native GIS dependencies outside Blender.
- The execution plan defers real import and map work beyond this gate despite the spec's initial milestone. Its 30-second target fits the 30–45 second range. Preserve both the seasonal comparison and climate-adaptive workspace views when defining Phase 5 shots. Climate screening is scheduled for Phase 3.
