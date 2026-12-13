# Garden Court architectural stills

[Courtyard](../output/phase-5a/Garden-Court-starter-Studio-Courtyard.png) · [Aerial](../output/phase-5a/Garden-Court-starter-Studio-Aerial.png) · [Packed Blender file](../output/phase-5a/Garden-Court-starter-Studio.blend) · [Verification](../output/phase-5a/Garden-Court-starter-Studio.json)

## Reproduction

Use the [Phase 4 installation](phase-4.md). From the project root, run the following with Blender 5.2.1 and the original downloaded ZIP.

```powershell
.\.venv\Scripts\python.exe viz-agent/import_design.py "$HOME\Downloads\Garden-Court-starter.zip" --output output/phase-5a --stills
```

Add `--draft` and use a different output directory for 960 × 600 proofs. The Windows drag-and-drop launcher still runs the standard importer. The architectural treatment is specific to scenario d0af314b38c51c7a64f97dc3 because seat placements, canopy framing, service screens and both cameras depend on that placement. Use the regular preview for other layouts. The 1.65 m Courtyard camera and the Aerial camera are in the Views collection.

## Visual assumptions

The original 447 source objects were retained and checked after reopening. The importer hides duplicate original volumes in the presentation where a recessed roof finish is used. The exterior fins, glazing, screens, bench and path details, planting, cover over the proposed deck, sky and light direction are illustrative. The source check covers the original layout, not construction detailing or clearance. The ground plane is simplified and the lighting is artistic. No sun-hours or thermal study is implied. Neighboring buildings remain abstract. Roads have centerline symbols because measured widths were unavailable. HQ geometry is estimated. The bridge still ends 3.7 m from the mapped HQ. No crossing or landing approval is implied.

## Asset register

The scene includes [CC0 assets from Poly Haven](https://polyhaven.com/license). Their files are in viz-agent/assets and packed into the Blender file.

- [Qwantani Afternoon (Pure Sky)](https://polyhaven.com/a/qwantani_afternoon_puresky) · afternoon.hdr, 2K
- [Sandstone Blocks 05](https://polyhaven.com/a/sandstone_blocks_05) · stone.jpg, 2K diffuse
- [Stone Tiles 02](https://polyhaven.com/a/stone_tiles_02) · tiles.jpg, 2K diffuse

Tree meshes, grasses, rosettes and building details were generated in Blender. Vegetation origins fall within the seven proposed planting zones. [Map sources and licensing](phase-2.md) include © OpenStreetMap contributors, ODbL. The sky is an illumination asset, not imagery of Deira.
