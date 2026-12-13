"""Build the static GitHub Pages version of the planner into dist-pages/."""
import shutil
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "pages"
OUT = ROOT / "dist-pages"
BASE = "/dubai-green-campus-planner/"

npm = shutil.which("npm.cmd") or shutil.which("npm")
subprocess.run([npm, "run", "build", "--", "--base=" + BASE, "--outDir", str(OUT), "--emptyOutDir"],
               cwd=ROOT / "planner-ui", check=True)

# The 3D cast is requested from the domain root. Project pages live in a subfolder.
for script in (OUT / "assets").glob("*.js"):
    text = script.read_text("utf8")
    if '/garden-cast.glb' in text:
        script.write_text(text.replace('/garden-cast.glb', BASE + 'garden-cast.glb'), "utf8")

with ZipFile(OUT / "app.zip", "w", ZIP_DEFLATED) as archive:
    files = [*(ROOT / "planner-api").glob("*.py"), ROOT / "contract.py", *(ROOT / "schemas").rglob("*.json"),
             ROOT / "data/deira-osm.json", ROOT / "data/dubai-tmyx.zip"]
    for file in files:
        archive.write(file, file.relative_to(ROOT).as_posix())
    archive.write(HERE / "bridge.py", "browser/bridge.py")
    archive.write(HERE / "fastapi_stub.py", "browser/fastapi/__init__.py")
    archive.writestr("browser/fastapi/staticfiles.py", "class StaticFiles:\n    def __init__(self, **_): pass\n")

for name in ("shim.js", "worker.js"):
    shutil.copy(HERE / name, OUT / name)
page = OUT / "index.html"
html = page.read_text("utf8")
assert "<head>" in html
page.write_text(html.replace("<head>", '<head>\n<script src="shim.js"></script>', 1), "utf8")
(OUT / ".nojekyll").write_text("")
print("Built", OUT)
