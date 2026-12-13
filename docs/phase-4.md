# East lot | Planner to Blender

## P1–P5 | 1.6.0

[Schema](../schemas/1.6.0/package.schema.json) keeps the 12 members. The editor stores day of typical year and hour starting in GST. The bridge variant is enclosed_glazed. Plan contacts and unverified attachment fields are unchanged. The visualization document includes the unit sun vector and ordered proposal solids in local east, north and up metres relative to its origin. Each ring is unclosed. Each solid carries its owner ID, layer, floor, kind, color and vertical bounds. The original GeoJSON remains the design reference. Blender hides duplicate masses and verifies the visible detail meshes on reopening. The climate document carries screening results and limitations with the weather source in the manifest.

The planner rebuilds 1.1–1.5 exports without new editor fields for digest comparison. Re-export uses 1.6.0. The [review guide](p1-p5.md) covers views, assumptions and commands. Use --preview for the new package.

## P0 | Landing review

The planner returns bridge_reviews alongside warnings on measurement. Each review belongs to the numbered edit. End cuts are perpendicular to the first and last nonzero route segments. Full-width contact requires the whole cut to lie within 1 mm of the exterior ring. Floor comparisons use equal proposed storeys with floor 1 at local zero. Signed offsets are deck level minus nearest proposed floor. The stone check samples the Block B display model at the endpoint and deck elevation only. Road distances follow the route from its start.

ZIP 1.5.0 carries the review in the existing parameters.json warnings array. No schema or geometry changes. Plan targets remain centerline contacts and object_id remains null. For older 1.5.0 archives the planner also checks the original warning set against the full regenerated digest. Blender checks scene warnings after reopening. See the [P0 report](../output/p0/Garden-Court.json).

## Phase 2B | 1.5.0

[Schema 1.5.0](../schemas/1.5.0/package.schema.json) includes block_b_part components in context with color, base and height. The original block_b envelope remains the bridge target and is hidden in Blender. The 339 visible pieces come from the same polygons as the planner. Validation checks the boundary, opening, required facade elements and roof alignment. Blender triangulates holed frame sections and verifies their areas, vertices and metadata after reopening. Re-import preserves the checksums of older versions. A direct import of 1.4.0 still shows the original envelope.

For a separate isolated review, run Blender in background mode on the imported 1.5.0 scene with --python viz-agent/block_b_review.py. This hides neighboring objects for the render only and writes Block-B-detail.png beside the scene.

## Phase 2B | 1.4.0

[Schema 1.4.0](../schemas/1.4.0/package.schema.json) retains the 1.3.0 fields. The validator now requires the Block B height to match the estimated HQ roof, with assumed set to true and floors null. The source records the user-confirmed height relationship. Blender extrudes both rings, preserving the opening. Earlier 1.3.0 ZIPs retain flat geometry when read directly. Re-export from the updated planner for the revised model.

## Phase 2B | 1.3.0

[Schema 1.3.0](../schemas/1.3.0/package.schema.json) keeps the 12 members and parking fields. Context includes one block_b polygon with ID osm-relation-15081215. The Blender importer triangulates this flat footprint around its inner ring and verifies summed face area. Height and floors stay null. Bridge start and end carry nullable plan_target_id references to an exterior ring within 1 mm. These record centerline contacts only. The planner leaves object_id null and attachment_status unverified. Review deck overlap warnings separately. Road strokes do not encode widths.

The planner reconstructs 1.1.0 and 1.2.0 snapshots with their original context and warning rules for checksum validation. After reopening, current warnings apply and re-export uses 1.3.0. The older examples below describe their original versions.

## Parking update · 1.2.0

Exports now use [1.2.0](../schemas/1.2.0/package.schema.json). Building features carry parking_levels and nullable spaces_per_floor. The importer still accepts 1.1.0 plans and defaults to zero building parking levels. [Garden Court with parking](../output/parking-preview/Garden-Court-Parking.zip) includes one civic parking floor. Vehicle meshes, painted stalls and columns illustrate a possible use of the volume. They are independent of a validated capacity, driveway, circulation layout or ramp design. The visualizer places a sample of cars in fitting perimeter bays. Basement levels are data only.

The [parking video](../output/parking-preview/Garden-Court-Parking.mp4) uses the reviewed layout's camera path. Reproduce the packed scene with the command below, then run garden_preview.py in Blender background mode on the resulting .blend with output/parking-preview/frames following --. Use an empty frame folder for a fresh render. Run viz-agent/encode_garden_preview.py --parking in a Python environment with Pillow and imageio-ffmpeg. The standard drag-and-drop launcher creates the model and still for other designs. It does not automatically plan a video route for arbitrary edited buildings.

```powershell
.\.venv\Scripts\python.exe viz-agent/import_design.py output/parking-preview/Garden-Court-Parking.zip --output output/parking-preview --stills
```

## Use the handoff

1. Open [the planner](http://127.0.0.1:8720) and select a design. Finish any active drawing. Export includes all accepted edits currently visible. Save option separately to retain a named planner copy.
2. Select **Export to Visualizer**. Keep the downloaded ZIP intact.
3. In Windows File Explorer drag the ZIP onto [Import Design.cmd](../viz-agent/Import%20Design.cmd). A new folder alongside the ZIP contains an editable Blender file, a preview, a verification report and a log. Open the .blend file in Blender. Site and HQ outline meshes and program duplicates are hidden for presentation. The Outliner retains them.
4. To edit a ZIP in the planner, choose **Import ZIP**. The planner validates and reconstructs the option against its current east-lot map, then recalculates its metrics. Choose **Save option** to keep it in the library. If the source snapshot has changed, review the mismatch before attempting a migration.

[Saved Test layout](../output/phase-4/Test.zip) · [Blender scene](../output/phase-4/Test.blend) · [Preview](../output/phase-4/Test.png) · [Report](../output/phase-4/Test.json)

## Local setup and verification

Use [Phase 2 setup](phase-2.md) to build and start the planner. For standalone import use Python 3.12 with the root requirements and Blender 5.2.1 LTS. The launcher looks for the project virtual environment and then the bundled Python with .planner-deps. No planner service is required for Blender import. The CLI accepts --blender for a custom executable and --output for a separate folder. Reusing an output stem on the CLI replaces the earlier generated files.

```powershell
.\.venv\Scripts\python.exe contract.py output/phase-4/Test.zip
.\.venv\Scripts\python.exe viz-agent/import_design.py output/phase-4/Test.zip --output output/review --preview
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_deira.py -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_transfer.py -v
node planner-ui/check.mjs
```

## Package 1.1.0

[Schema](../schemas/1.1.0/package.schema.json) retains the 12 JSON/GeoJSON members. The old 1.0.0 validator remains available. The east-lot workflow requires 1.1.0. POST /api/export freezes an option as a distinct content-derived scenario at revision 1. POST /api/import reads raw ZIP bytes. The editor inputs in parameters.json preserve original vertices, transformations, labels, parking assumptions and warnings. SHA-256 detects content changes and is not a digital signature. Re-import checks a regenerated snapshot. ZIP upload limit is 8 MiB, with 64 MiB maximum total uncompressed size.

OSM centerlines retain their geometry with null widths. Render strokes are separate cartographic symbols. Split ways have indexed suffixes. Unknown neighbor heights remain flat. The HQ is an estimated assembly of the same components used by MapLibre. Level bridge study endpoints have explicit coordinates and deck elevations with nullable anchors. Do not interpret the 3.7 m HQ gap or road crossing as approved engineering. The preview lighting is illustrative. Climate results are empty.

The Blender worker uses local east, north and up metres. It reopens the saved scene and checks IDs, vertices, footprint areas, metadata and route alignments. Coordinate tolerance is 1 mm. Footprint tolerance is the larger of 0.01 m² or 0.01 percent. Ground paths and bridge surfaces use flat-end width buffers, as in the planner. The current importer rejects holed or multipart proposal surfaces and non-level decks. This is editable concept massing. Photorealistic visualization and walkthrough production remain separate work.
