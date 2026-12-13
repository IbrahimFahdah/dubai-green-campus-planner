# Reimagining the Dubai Municipality HQ East Car Park with GPT-6.3 Astra

**Use AI to build the design tool, not to guess the design.**

![Aerial render of the Garden Court concept](docs/images/hero.jpg)

> This is a concept study. It is not a surveyed or approved proposal.

## [Try the planner in your browser](https://ibrahimfahdah.github.io/dubai-green-campus-planner/)

Nothing to install. The first visit downloads Python to your browser, so give it a moment. Options you save stay in that browser. A ZIP exported there builds in Blender and re-opens in the web version; the locally run planner may reject it, because tiny numerical differences between the two change a few parking details.

## The problem with prompting for a layout

You can give AI a map and prompt it again and again for layouts. But results can change from one attempt to the next, miss what you expected, and be hard to analyse.

This experiment takes a different route. Start from a base map, specify the features and measures a designer needs, and have AI build an application around them. The designer then makes the layout, and it is saved as data.

```
Map  →  Planner  →  ZIP  →  Blender  →  Film
```

AI helps build the workflow. People make the design decisions.

## Step 1: Start from the map

The site is the surface car park east of the Dubai Municipality headquarters in Deira. Its outline, the surrounding roads and the neighbouring footprints come from an OpenStreetMap snapshot.

A map does not supply everything. The headquarters massing is estimated from published drawings, and the Block B facade from two photos. The parcel boundary and legal height limit are unverified.

## Step 2: Design in a custom planner

![The planner showing the Garden Court layout in plan](docs/images/planner-plan.jpg)

The planner was built with GPT-6.3 Astra in Codex. In it, a designer can:

- draw and edit buildings, landscape, walkways, bridges and solar canopies
- set floors and parking, and watch the area figures update
- check sun, shade and solar potential using typical Dubai weather data
- save layouts as separate options and reopen them

The planner also rejects some conflicts, such as overlapping buildings or a shape outside the site. It does not judge design quality or code compliance.

![The planner's 3D view](docs/images/planner-3d.jpg)

Because a layout is data, the same layout gives the same geometry and figures every time.

### The worked example: Garden Court

| Measure | Value |
|---|---|
| Mapped site area | 15,779 m² |
| Building footprint | 4,590 m² |
| Estimated gross floor area | 16,428 m² |
| Floor area ratio | 1.04 |
| Landscape share | 34.7% |
| Solar canopy, plan area | 722 m² |
| Estimated solar generation, before local shading | about 196 MWh a year |

The climate and solar results are early screening estimates, not an engineering simulation.

## Step 3: Export one package

Each layout exports as a ZIP of 12 open JSON and GeoJSON files: geometry, land use, parameters, metrics, climate screening and sources. A schema checks the package, and the planner can import it again.

The ZIP is the handover point. Blender has an importer today. Other tools could read the same data with an importer of their own.

## Step 4: Rebuild in Blender

![The model rebuilt in Blender from the ZIP](docs/images/blender-model.jpg)

Python scripts turn the ZIP into an editable Blender scene, then reopen it and check it against the source geometry. No manual modelling is needed for this step.

## Step 5: Render

| Courtyard | Skybridge |
|---|---|
| ![Courtyard with solar canopy](docs/images/courtyard.jpg) | ![Proposed enclosed skybridge](docs/images/skybridge.jpg) |

![Ground-level parking](docs/images/parking.jpg)

For Garden Court, AI-written scripts added materials, people, traffic and camera moves, and Blender rendered a 30-second walkthrough. [Watch the film](output/p7/Garden-Court.mp4).

## What it does not do yet

- **The polished visuals are not automatic.** Any compatible layout can become a basic Blender model, but the detailed scene and film are scripted for Garden Court alone.
- **Options are not scored side by side.** You can save and reopen them, but there is no ranking or comparison view.
- **The skybridge is a proposal.** Access, structure and road clearance are unverified.
- **Parking is illustrative.** Capacity, ramps and street access need proper design.

## Run it yourself

You need Python 3.12, Node 24 and, for the Blender step, Blender 5.2.1. The commands are for Windows PowerShell, from the project root.

The planner needs a weather file that is not included in this repository. Download it first:

```powershell
Invoke-WebRequest -Uri "https://climate.onebuilding.org/WMO_Region_2_Asia/ARE_United_Arab_Emirates/ARE_DU_Dubai.Intl.AP.411940_TMYx.2009-2023.zip" -OutFile data\dubai-tmyx.zip
```

Then set up and start the planner:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r planner-api/requirements.txt
npm.cmd ci --prefix planner-ui
npm.cmd run build --prefix planner-ui
.\.venv\Scripts\python.exe -m uvicorn main:app --app-dir planner-api --host 127.0.0.1 --port 8720
```

Open http://127.0.0.1:8720.

To build a Blender scene, export a ZIP from the planner and run:

```powershell
.\.venv\Scripts\python.exe viz-agent/import_design.py path\to\design.zip --output output\review --preview
```

## The web version

GitHub Pages has no server, so [pages/](pages/) runs the planner's own Python code in the browser with Pyodide. To rebuild it, run `python pages/build.py` and publish `dist-pages/` to the `gh-pages` branch.

## More detail

- [Planner setup, data sources and editing rules](docs/phase-2.md)
- [Package format and Blender handover](docs/phase-4.md)
- [Climate, solar and skybridge notes](docs/p1-p5.md)
- [Scene assets and licences](docs/p6.md)
- [Film shots and limitations](docs/p7.md)

## Credits

- Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), under the ODbL.
- Weather data: Dubai International Airport TMYx from [climate.onebuilding.org](https://climate.onebuilding.org/).
- Scene assets and their sources are listed in [the asset register](viz-agent/assets/p6/sources.json).
