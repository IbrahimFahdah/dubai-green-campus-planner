"""Run from the repository root with a Phase 0 synthetic ZIP."""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageStat
from shapely.geometry import box

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from contract import features, require, TOLERANCE_M
from reader import load


def prepare(path):
    data, shapes = load(path)
    require(data["manifest.json"]["synthetic"], "Synthetic packages only")
    items = []
    for f in features(data):
        key, p = f["id"], f["properties"]
        g, kind = shapes[key], p["kind"]
        if kind == "program":
            continue
        if kind in ("road", "bridge"):
            require(len(g.coords) == 2, "Smoke test requires straight lines")
            (x,y), (a,b) = g.coords
            half = p["width_m"]/2
            if kind == "bridge":
                require(a > x and abs(b-y) < .001 and p["variant"] == "enclosed",
                        "Expected eastbound enclosed bridge")
                top = p["start"]["deck_z_m"]
                require(top == p["end"]["deck_z_m"], "Expected level bridge")
                z = [top-.4, top]
            else:
                require(b > y and abs(a-x) < .001, "Expected northbound road")
                top = p["surface_z_m"]
                z = [top-.08, top]
            g = g.buffer(half, cap_style="flat")
        elif kind in ("building", "headquarters", "solar_canopy"):
            base = p["base_z_m"]
            z = [base, base+p["height_m"]]
        else:
            require(kind in ("site","planting"), "Unsupported fixture feature")
            z = [-.08,0] if kind == "site" else [0,.08]
        rect = box(*g.bounds)
        require(not g.interiors and g.boundary.hausdorff_distance(rect.boundary) < TOLERANCE_M,
                "Expected axis-aligned fixture rectangles")
        x,y,a,b = rect.bounds
        items.append(dict(id=key, props=p, ring=[[x,y],[a,y],[a,b],[x,b]], z=z))
    require(sorted(i["props"]["kind"] for i in items) ==
            sorted(["building","headquarters","site","planting","bridge","road","solar_canopy"]),
            "Expected Phase 0 smoke fixture layers")
    return items, data["visualization.json"]["label"], shapes


def verify(items, shapes, actual):
    require(set(actual) == {i["id"] for i in items}, "Scene ID mismatch")
    errors = []
    for item in items:
        key, p = item["id"], item["props"]
        vertices = actual[key]
        expected = [(x,y,z) for z in item["z"] for x,y in item["ring"]]
        errors.extend(math.dist(v,w) for v,w in zip(vertices,expected,strict=True))
        if p["kind"] == "bridge":
            for pair, xy, name in zip([(4,7),(5,6)], shapes[key].coords, ["start","end"]):
                midpoint = [sum(vertices[j][k] for j in pair)/2 for k in range(3)]
                errors.append(math.dist(midpoint, (*xy, p[name]["deck_z_m"])))
    require(max(errors) <= TOLERANCE_M, "Mesh or landing mismatch")
    return max(errors)


def label_image(path, label):
    with Image.open(path) as im:
        img = im.convert("RGB")
    scale = img.width // 640
    draw = ImageDraw.Draw(img)
    draw.rectangle((0,img.height-25*scale,img.width,img.height),fill="#132b35")
    font = ImageFont.truetype("arial.ttf", 12*scale) if os.name == "nt" else ImageFont.load_default(12*scale)
    draw.text((img.width/2,img.height-13*scale), label, anchor="mm", font=font, fill="white")
    img.save(path)


def video_check(path):
    stream = imageio_ffmpeg.read_frames(str(path))
    meta = next(stream)
    require(meta["size"] == (640,360) and meta["fps"] == 12 and
            abs(meta["duration"]-5) < .01 and meta["codec"] == "h264", str(meta))
    count = 0
    for frame in stream:
        img = Image.frombytes("RGB", (640,360), frame).crop((0,0,640,335)).convert("L")
        require(ImageStat.Stat(img).stddev[0] > 5, "Blank frame")
        if not count:
            first = img
        count += 1
    require(count == 60 and ImageStat.Stat(ImageChops.difference(first,img)).mean[0] > 2,
            "Incomplete or stationary animation")
    return count


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("package", type=Path)
    parser.add_argument("--blender", default=shutil.which("blender") or
                        r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
    parser.add_argument("--output", type=Path, default=Path("output/phase-1"))
    args = parser.parse_args()
    start = time.perf_counter()
    items, label, shapes = prepare(args.package)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        folder = Path(tmp)
        (folder/"objects.json").write_text(json.dumps(items))
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        with (out/"blender.log").open("w") as log:
            subprocess.run([args.blender,"-b","--factory-startup","--python-exit-code","1",
                            "--python",str(Path(__file__).with_name("scene.py")),"--",str(folder)],
                           check=True, stdout=log, stderr=subprocess.STDOUT, env=env)
        error = verify(items, shapes, json.loads((folder/"mesh.json").read_text()))
        report = json.loads((folder/"timing.json").read_text())
        for path in folder.glob("*.png"):
            label_image(path, label)
        with Image.open(folder/"still.png") as still:
            require(still.size == (1280,720) and ImageStat.Stat(still.crop((0,0,1280,670))).stddev[0]>5,
                    "Invalid still")
        subprocess.run([ffmpeg,"-loglevel","error","-framerate","12","-start_number","1",
                        "-i",str(folder/"frame_%04d.png"),"-c:v","libx264","-pix_fmt","yuv420p",
                        "-crf","17","-movflags","+faststart",str(folder/"smoke.mp4")], check=True)
        report.update(frames=video_check(folder/"smoke.mp4"), max_error_m=error,
                      total_seconds=time.perf_counter()-start, device="Cycles CPU")
        for name in ["still.png","smoke.mp4"]:
            (folder/name).replace(out/name)
        (out/"report.json").write_text(json.dumps(report,indent=2))
        print(report)


if __name__ == "__main__":
    main()
