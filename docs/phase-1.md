# Phase 1 | Blender smoke test

## Reproduce

From the repository root, use Python 3.12 and Blender 5.2.1 LTS. The launcher uses Blender on PATH or the standard Blender 5.2 Windows install. Pass `--blender "path/to/blender.exe"` to override. FFmpeg is supplied by imageio-ffmpeg. GIS dependencies run in the calling Python environment, outside Blender.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r viz-agent/requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Run the complete smoke test with one command.

```powershell
.\.venv\Scripts\python.exe viz-agent/smoke.py sample-data/synthetic.zip
```

The default [output directory](../output/phase-1/) contains the labeled [still](../output/phase-1/still.png), [video](../output/phase-1/smoke.mp4), [timings](../output/phase-1/report.json) and Blender log. Use `--output path` to keep another run. Check the exit code. On failure the log may describe a newer attempt than the last successful media. Intermediate frames are temporary.

## What the command proves

1. The existing reader checks the ZIP and converts the fixture into local metres. The launcher passes temporary JSON into an empty headless Blender scene. No editing or external asset downloads are required.
2. The importer creates seven physical objects from source geometry. The office program polygon is metadata. The road uses the full 12 m width. The bridge spans (70, 30, 8) to (110, 30, 8) m in local coordinates. Its deck top follows the package. Both building masses sit at local Z zero and rise 12 m and 20 m respectively.
3. Cycles renders a 1280 × 720 still and a five-second orbit at 640 × 360, 12 fps. The camera keeps the primary meshes in frame. Pillow adds the package disclaimer and FFmpeg encodes H.264.
4. The launcher compares world-space corner coordinates and deck end midpoints against source-derived values within 1 mm. It decodes all 60 frames and checks size, timing, codec, contrast and motion. Unit tests independently check known fixture dimensions and rejection of shifted vertices.

## Boundaries

This is a technical demonstration for the supplied synthetic fixture only. Rectangular footprints, a straight northbound road, a level eastbound enclosed bridge, fixed detail placement and a fixture-specific camera are intentional constraints. Illustrative details include the 0.4 m deck thickness, enclosure, facade trim, trees, canopy supports, markings and model base. Only the primary meshes enter the geometry check. The preview uses simplified opaque glazing and low sample counts. It establishes no real-world clearance, structural feasibility, site dimensions or permission. The scene is generated in memory. No production renderer, planner UI or site acquisition is included.
