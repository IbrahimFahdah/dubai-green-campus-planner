const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";

let handle;

async function start(saved) {
  const { loadPyodide } = await import(PYODIDE + "pyodide.mjs");
  const py = await loadPyodide({ indexURL: PYODIDE });
  await py.loadPackage(["shapely", "pyproj", "pydantic", "jsonschema"]);
  const archive = await (await fetch("app.zip")).arrayBuffer();
  py.unpackArchive(archive, "zip", { extractDir: "/app" });
  py.globals.set("saved_json", JSON.stringify(saved));
  py.runPython(`
import json, sys
from pathlib import Path
sys.path[:0] = ["/app/browser", "/app/planner-api", "/app"]
folder = Path("/app/design-options")
folder.mkdir(exist_ok=True)
for row in json.loads(saved_json):
    (folder / (row["id"] + ".json")).write_text(json.dumps(row), encoding="utf8")
import bridge
`);
  handle = py.pyimport("bridge").handle;
}

let started;
onmessage = async ({ data }) => {
  if (data.init) {
    started = start(data.init).then(
      () => postMessage({ ready: true }),
      (error) => postMessage({ failed: String(error) }),
    );
    return;
  }
  await started;
  try {
    const result = handle(data.method, data.path, data.body ? new Uint8Array(data.body) : null);
    const [status, mime, filename, bytes] = result.toJs();
    result.destroy();
    const headers = { "Content-Type": mime };
    if (filename) headers["Content-Disposition"] = filename;
    const saved =
      data.path === "/api/options" && data.method === "POST" && status === 201
        ? JSON.parse(new TextDecoder().decode(bytes))
        : undefined;
    postMessage({ id: data.id, status, headers, body: bytes, saved });
  } catch (error) {
    postMessage({
      id: data.id,
      status: 500,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ detail: String(error) }),
    });
  }
};
