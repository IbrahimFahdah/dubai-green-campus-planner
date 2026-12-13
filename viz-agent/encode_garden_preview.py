"""Encode the single review MP4 and verify its decoded frames."""
from pathlib import Path
import json
import sys
import subprocess
import imageio_ffmpeg
from PIL import Image, ImageChops, ImageStat

parking="--parking" in sys.argv
out=Path(__file__).resolve().parents[1]/"output"/("parking-preview" if parking else "preview")
frames=out/"frames"
video=out/("Garden-Court-Parking.mp4" if parking else "Garden-Court-preview.mp4")
if not all((frames/f"shot-{i:04}.png").is_file() for i in range(1,241)):
    raise RuntimeError("Incomplete preview frames")
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),"-loglevel","error","-y",
                "-framerate","24","-start_number","1","-i",str(frames/"shot-%04d.png"),
                "-frames:v","240","-c:v","libx264","-preset","medium","-crf","16",
                "-pix_fmt","yuv420p","-movflags","+faststart",str(video)],check=True)
stream=imageio_ffmpeg.read_frames(str(video))
meta=next(stream)
assert meta["size"]==(1280,720) and meta["codec"]=="h264"
assert meta["fps"]==24 and abs(meta["duration"]-10)<0.01
changes=[]
for i,buf in enumerate(stream,1):
    pixels=Image.frombytes("RGB",meta["size"],buf).convert("L").resize((320,180))
    assert ImageStat.Stat(pixels).stddev[0]>8,i
    if i>1:
        changes.append(ImageStat.Stat(ImageChops.difference(pixels,prev)).mean[0])
    prev=pixels
assert i==240 and min(changes)>.05
report=dict(frames=i,fps=meta["fps"],seconds=meta["duration"],size=meta["size"],
            codec=meta["codec"],bytes=video.stat().st_size,
            largest_changes=sorted(range(2,241),key=lambda k:changes[k-2],reverse=True)[:4])
print(report)
(out/"check.json").write_text(json.dumps(report,indent=2))
