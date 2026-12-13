import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import ml, { Map as MapGL, GeoJSONSource } from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import "./style.css";
import type { Solid } from "./Studio";
const Studio = React.lazy(() => import("./Studio"));

type XY = [number, number];
type Edit = {
  id: string;
  label?: string | null;
  kind: string;
  points: XY[];
  east: number;
  north: number;
  angle: number;
  factor: number;
  width: number;
  height: number;
  floors: number;
  parking_levels: number;
  spaces_per_floor: number | null;
};
type Plan = {
  day?: number;
  hour?: number;
  lot: number;
  edits: Edit[];
  levels: number;
  surface: number | null;
  per_level: number | null;
};
type Result = {
  campus?: {
    parts: Solid[];
    overlay: any[];
    bays: Record<string, number>;
    climate: {
      sun: number[];
      altitude: number;
      temperature: number;
      humidity: number;
      wind: number;
      ghi: number;
      monthly: number[];
      annual_ghi: number;
      pv_area: number;
      pv_kwh: number;
      paths: number | null;
      gardens: number | null;
    };
  };
  features: any[];
  metrics: Record<string, number | null>;
  warnings: string[];
  bridge_reviews?: { number: number; checks: Record<string, string> }[];
};
type Option = { id: string; name: string; plan: Plan; saved?: string };
const lastOption = "deira.east.last-option";
function remember(id: string) {
  try {
    localStorage.setItem(lastOption, id);
  } catch {
    /* Files still persist on disk. */
  }
}
const threeLayers = [
  "block-b-height",
  "mapped-height",
  "hq-massing",
  "massing",
  "parking-deck",
];
const tools: Record<string, string> = {
  building: "Building",
  green: "Landscape",
  path: "Walkway",
  bridge: "Bridge",
  canopy: "PV canopy",
};
const colors: Record<string, string> = {
  building: "#bf6846",
  green: "#4c9b57",
  path: "#ecaf39",
  bridge: "#a8559b",
  canopy: "#4558bc",
};
const number = (n: number | null, d = 0) =>
  n === null ? "—" : n.toLocaleString("en-US", { maximumFractionDigits: d });
const empty = (): Plan => ({
  lot: 680619106,
  edits: [],
  levels: 0,
  surface: null,
  per_level: null,
});
const collection = (features: any[]) => ({
  type: "FeatureCollection" as const,
  features,
});
function fit(map: MapGL, features: any[], lot: number) {
  const b = new ml.LngLatBounds();
  for (const f of features.filter((f) => [lot, 23978061].includes(f.id)))
    for (const p of f.geometry.coordinates[0]) b.extend(p);
  map.fitBounds(b, {
    padding: { top: 112, left: 85, right: 85, bottom: 120 },
    duration: 0,
    maxZoom: 18,
    bearing: 0,
    pitch: 0,
  });
}
function setup(map: MapGL, features: any[], hqModel: any[], blockModel: any[]) {
  map.addSource("block-model", {
    type: "geojson",
    data: collection(blockModel),
    tolerance: 0,
    maxzoom: 20,
  });
  map.addSource("hq-model", { type: "geojson", data: collection(hqModel) });
  for (const id of ["osm", "selection", "proposal", "draft"])
    map.addSource(id, {
      type: "geojson",
      data: collection(id === "osm" ? features : []),
    });
  function layer(
    id: string,
    source: string,
    type: string,
    paint: any,
    filter?: any,
  ) {
    map.addLayer({
      id,
      type,
      source,
      paint,
      ...(filter ? { filter } : {}),
    } as any);
  }
  const kind = ["get", "kind"];
  const is = (...ks: string[]) => ["in", kind, ["literal", ks]];
  const match = (c: Record<string, string>) => [
    "match",
    kind,
    ...Object.entries(c).flat(),
    "#afbcb7",
  ];
  layer(
    "areas",
    "osm",
    "fill",
    {
      "fill-color": match({
        park: "#c4d8b6",
        parking: "#e0ded2",
        lot: "#dddace",
      }),
      "fill-outline-color": "#b7bdb1",
    },
    is("lot", "park", "parking"),
  );
  layer("study", "selection", "fill", {
    "fill-color": "#84d5ad",
    "fill-opacity": 0.57,
  });
  layer(
    "buildings",
    "osm",
    "fill",
    {
      "fill-color": match({
        hq: "#145b57",
        block_b: "#39857d",
        context: "#cdd3cc",
      }),
      "fill-outline-color": "#939e97",
    },
    is("hq", "block_b", "context"),
  );
  const width = [
    "match",
    ["get", "road"],
    ["primary", "trunk", "secondary"],
    7,
    ["service", "residential"],
    3,
    4,
  ];
  layer(
    "edges",
    "osm",
    "line",
    { "line-color": "#c0c6be", "line-width": ["+", width, 2] },
    is("road"),
  );
  layer(
    "roads",
    "osm",
    "line",
    { "line-color": "#ffffff", "line-width": width },
    is("road"),
  );
  layer(
    "aisles",
    "osm",
    "line",
    { "line-color": "#769b8c", "line-width": 1.35, "line-dasharray": [4, 3] },
    is("aisle"),
  );
  layer(
    "walks",
    "osm",
    "line",
    { "line-color": "#b59b75", "line-width": 1.6, "line-dasharray": [2, 2] },
    is("walk"),
  );
  layer("boundary", "selection", "line", {
    "line-color": "#087459",
    "line-width": 3,
  });
  layer("plan", "proposal", "fill", {
    "fill-color": match(colors),
    "fill-opacity": 0.92,
    "fill-outline-color": "#324e44",
  });
  layer(
    "mapped-height",
    "osm",
    "fill-extrusion",
    {
      "fill-extrusion-color": "#b4beb8",
      "fill-extrusion-height": ["get", "height"],
      "fill-extrusion-opacity": 0.8,
    },
    ["all", is("context"), [">", ["get", "height"], 0]],
  );
  layer("block-b-height", "block-model", "fill-extrusion", {
    "fill-extrusion-color": ["get", "color"],
    "fill-extrusion-base": ["get", "base"],
    "fill-extrusion-height": ["get", "top"],
  });
  layer("hq-massing", "hq-model", "fill-extrusion", {
    "fill-extrusion-color": ["get", "color"],
    "fill-extrusion-base": ["get", "base"],
    "fill-extrusion-height": ["get", "top"],
  });
  layer(
    "parking-deck",
    "proposal",
    "fill-extrusion",
    {
      "fill-extrusion-color": "#345363",
      "fill-extrusion-height": ["get", "podium_height"],
    },
    ["all", is("building"), [">", ["get", "podium_height"], 0]],
  );
  layer(
    "massing",
    "proposal",
    "fill-extrusion",
    {
      "fill-extrusion-color": match(colors),
      "fill-extrusion-height": ["get", "height"],
      "fill-extrusion-base": [
        "case",
        is("bridge", "canopy"),
        ["max", 0, ["-", ["get", "height"], 0.25]],
        ["get", "podium_height"],
      ],
    },
    [
      "all",
      is("building", "bridge", "canopy"),
      ["<", ["get", "podium_height"], ["get", "height"]],
    ],
  );
  layer("drawing", "draft", "line", {
    "line-color": "#192f32",
    "line-width": 2,
    "line-dasharray": [3, 2],
  });
  layer(
    "vertices",
    "draft",
    "circle",
    {
      "circle-radius": 5,
      "circle-color": "#fff",
      "circle-stroke-color": "#153c37",
      "circle-stroke-width": 2,
    },
    ["==", ["geometry-type"], "Point"],
  );
  map.addSource("detail", {
    type: "geojson",
    data: collection([]),
    tolerance: 0,
    maxzoom: 20,
  });
  layer("detail", "detail", "fill", {
    "fill-color": ["get", "color"],
    "fill-opacity": ["case", ["==", ["get", "layer"], "Shadows"], 0.58, 0.94],
  });
  for (const id of threeLayers) map.setLayoutProperty(id, "visibility", "none");
  const used = new Set<string>();
  for (const f of features) {
    const p = f.properties;
    if (
      p.kind === "road" &&
      [
        "Baniyas Road",
        "Al Maktoum Road",
        "Omar Bin Al Khattab Street",
      ].includes(p.name)
    ) {
      if (used.has(p.name)) continue;
      const coords = features
        .filter(
          (q) => q.properties.name === p.name && q.properties.kind === "road",
        )
        .flatMap((q) =>
          q.geometry.type === "MultiLineString"
            ? q.geometry.coordinates.flat()
            : q.geometry.coordinates,
        );
      const distance = ([x, y]: XY) => Math.hypot(x - 55.3123, y - 25.26445);
      const point = coords.sort((a, b) => distance(a) - distance(b))[0];
      const el = document.createElement("span");
      el.className = "roadTag";
      el.textContent = p.name;
      new ml.Marker({ element: el }).setLngLat(point).addTo(map);
      used.add(p.name);
    }
  }
}
function App() {
  const [studio, setStudio] = useState(false),
    [scene, setScene] = useState<Solid[]>([]);
  const [hidden, setHidden] = useState<string[]>(["Shadows"]),
    [floor, setFloor] = useState(0);
  const [panel, setPanel] = useState(false);
  const map = useRef<MapGL | null>(null),
    container = useRef<HTMLDivElement>(null);
  const [base, setBase] = useState<any[]>([]),
    [plan, setPlan] = useState(empty()),
    [result, setResult] = useState<Result>();
  const [tool, setTool] = useState(""),
    [pts, setPts] = useState<XY[]>([]),
    [selected, setSelected] = useState(""),
    [three, setThree] = useState(false);
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false),
    [info, setInfo] = useState<any>(),
    [history, setHistory] = useState<Plan[]>([]);
  const [source, setSource] = useState(false),
    [replace, setReplace] = useState("");
  const block = base.find((f) => f.properties.kind === "block_b");
  const [neighbors, setNeighbors] = useState(false);
  const [options, setOptions] = useState<Option[]>([]);
  const [current, setCurrent] = useState<Option>();
  const [name, setName] = useState("");
  const [notice, setNotice] = useState("");
  const [unreadable, setUnreadable] = useState(0);
  const dirty =
    !!result &&
    (!current || JSON.stringify(plan) !== JSON.stringify(current.plan));
  useEffect(() => {
    if (!dirty && !pts.length) return;
    const guard = (e: BeforeUnloadEvent) => {
      e.preventDefault();
      e.returnValue = true;
    };
    window.addEventListener("beforeunload", guard);
    return () => window.removeEventListener("beforeunload", guard);
  }, [dirty, pts.length]);
  const active = plan.edits.find((e) => e.id === selected);
  const inspector = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (selected) inspector.current?.scrollIntoView({ block: "nearest" });
  }, [selected]);
  const click = useRef<(p: XY, f: any) => void>(() => {});
  click.current = (point, f) => {
    if (tool) {
      setPts((v) => [...v, point]);
      setError("");
      return;
    }
    if (f?.source === "proposal") {
      setSelected(f.properties.designId);
      setInfo(null);
    } else {
      setInfo(base.find((q) => q.id === f?.id));
      setSelected("");
    }
  };
  async function commit(next: Plan, select = selected, record = true) {
    if (busy) return false;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const r = await fetch("/api/measure", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(next),
      });
      const data = await r.json();
      if (!r.ok)
        throw Error(
          typeof data.detail === "string"
            ? data.detail
            : "Check dimensions and whole-number counts.",
        );
      if (record) setHistory((v) => [...v.slice(-49), plan]);
      setPlan(next);
      setResult(data);
      setSelected(select);
      setTool("");
      setPts([]);
      setInfo(null);
      return true;
    } catch (e) {
      setError(String(e));
      return false;
    } finally {
      setBusy(false);
    }
  }
  async function openOption(option: Option) {
    if (
      dirty &&
      !window.confirm("Discard unsaved edits and open " + option.name + "?")
    )
      return;
    if (await commit(option.plan, "", false)) {
      setHistory([]);
      setCurrent(option);
      setName("");
      remember(option.id);
    }
  }
  const zipInput = useRef<HTMLInputElement>(null);
  async function exportDesign() {
    if (busy || tool || !plan.edits.length) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const title = name.trim() || current?.name || "Deira";
      const response = await fetch("/api/export", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: title, plan }),
      });
      if (!response.ok) throw Error((await response.json()).detail);
      const url = URL.createObjectURL(await response.blob());
      const link = document.createElement("a");
      link.href = url;
      link.download =
        (title.replace(/[^\p{L}\p{N}_-]+/gu, "-").slice(0, 75) || "Deira") +
        ".zip";
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 60000);
      setNotice("Visualizer ZIP ready · " + link.download);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  async function importDesign(file: File) {
    if (busy || tool) return;
    if (
      dirty &&
      !window.confirm("Replace unsaved edits with the imported plan?")
    )
      return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const r = await fetch("/api/import", {
        method: "POST",
        body: file,
        headers: { "Content-Type": "application/zip" },
      });
      const data = await r.json();
      if (!r.ok) throw Error(data.detail);
      if (await commit(data.plan, "", false)) {
        setCurrent(undefined);
        setHistory([]);
        setName(data.name);
        setNotice(
          "Imported " + data.name + ". Save option to keep a local copy.",
        );
      }
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  async function saveOption() {
    if (!name.trim() || busy || tool) return;
    setBusy(true);
    setNotice("");
    setError("");
    try {
      const r = await fetch("/api/options", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: name.trim(), plan }),
      });
      const data = await r.json();
      if (!r.ok)
        throw Error(
          typeof data.detail === "string"
            ? data.detail
            : "Could not save this option.",
        );
      setOptions((v) => [v[0], v[1], data, ...v.slice(2)]);
      setCurrent(data);
      setPlan(data.plan);
      remember(data.id);
      setName("");
      setNotice("Saved to design-options · " + data.name);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  useEffect(() => {
    const m = (map.current = new ml.Map({
      container: container.current!,
      style: {
        version: 8,
        sources: {},
        layers: [
          {
            id: "land",
            type: "background",
            paint: { "background-color": "#eeeee6" },
          },
        ],
      },
      center: [55.3125, 25.2644],
      zoom: 16,
      attributionControl: false,
      maxZoom: 21,
      maxPitch: 68,
      minZoom: 14,
    }));
    m.addControl(new ml.NavigationControl(), "bottom-right");
    m.addControl(new ml.ScaleControl({ unit: "metric" }), "bottom-left");
    m.doubleClickZoom.disable();
    m.on("zoom", () => {
      m.getContainer().classList.toggle("detail-view", m.getZoom() > 18.5);
    });
    m.on("load", async () => {
      try {
        const response = await fetch("/api/context");
        if (!response.ok) throw Error("Context unavailable");
        const { features, hqModel, blockModel, scene } = await response.json();
        setScene(scene || []);
        setup(m, features, hqModel, blockModel);
        setBase(features);
        const library = await fetch("/api/options", { cache: "no-store" });
        if (!library.ok) throw Error("Design options unavailable");
        const { starter, saved, unreadable } = await library.json();
        const choices: Option[] = [
          { id: "garden", name: "Garden Court · starter", plan: starter },
          { id: "blank", name: "Blank site", plan: empty() },
          ...saved,
        ];
        setOptions(choices);
        setUnreadable(unreadable);
        let last = null;
        try {
          last = localStorage.getItem(lastOption);
        } catch {}
        await openOption(choices.find((o) => o.id === last) ?? choices[0]);
      } catch (e) {
        setError("Real context unavailable. " + String(e));
      }
    });
    m.on("click", (e) => {
      const hits = m
        .queryRenderedFeatures(e.point)
        .filter((f) =>
          ["proposal", "osm", "selection", "hq-model", "block-model"].includes(
            f.source,
          ),
        );
      click.current(
        e.lngLat.toArray() as XY,
        hits[0]?.source === "block-model"
          ? { id: 15081215 }
          : hits[0]?.source === "hq-model"
            ? { id: 23978061 }
            : hits[0],
      );
    });
    const resize = new ResizeObserver(() => m.resize());
    resize.observe(container.current!);
    return () => {
      resize.disconnect();
      m.remove();
    };
  }, []);
  useEffect(() => {
    if (!base.length) return;
    const m = map.current!,
      lot = base.find((f) => f.id === plan.lot);
    (m.getSource("selection") as GeoJSONSource).setData(collection([lot]));
    fit(m, base, plan.lot);
    setThree(false);
    const markers = [lot, base.find((f) => f.id === 23978061), block]
      .filter(Boolean)
      .map((f) => {
        const bounds = new ml.LngLatBounds();
        f.geometry.coordinates[0].forEach((p: XY) => bounds.extend(p));
        const el = document.createElement("div");
        el.className = "mapTag " + (f === lot ? "lot" : "hq");
        el.textContent =
          f === lot
            ? "Study area"
            : f.id === 15081215
              ? "DM Block B"
              : "Dubai Municipality HQ";
        return new ml.Marker({ element: el })
          .setLngLat(
            f.id === 15081215
              ? [
                  bounds.getCenter().lng,
                  bounds.getNorth() * 0.75 + bounds.getSouth() * 0.25,
                ]
              : bounds.getCenter(),
          )
          .addTo(m);
      });
    return () => {
      markers.forEach((x) => x.remove());
    };
  }, [base, plan.lot]);
  useEffect(() => {
    if (!base.length) return;
    const m = map.current!;
    (m.getSource("proposal") as GeoJSONSource).setData(
      collection(
        (result?.features ?? []).map((f) => ({
          ...f,
          properties: { ...f.properties, designId: f.id },
        })),
      ),
    );
    m.getCanvas().style.cursor = tool ? "crosshair" : "grab";
    const drawings: any[] = pts.map((p) => ({
      type: "Feature",
      properties: {},
      geometry: { type: "Point", coordinates: p },
    }));
    if (pts.length > 1)
      drawings.push({
        type: "Feature",
        properties: {},
        geometry: { type: "LineString", coordinates: pts },
      });
    (m.getSource("draft") as GeoJSONSource).setData(collection(drawings));
    // Show elevated decks only once when the 3D surfaces are visible.
    m.setFilter(
      "plan",
      three
        ? ["!", ["in", ["get", "kind"], ["literal", ["bridge", "canopy"]]]]
        : null,
    );
    m.setFilter("buildings", [
      "in",
      ["get", "kind"],
      ["literal", three ? ["hq", "context"] : ["hq", "block_b", "context"]],
    ]);
    for (const id of threeLayers) {
      const visible = three && (id !== "mapped-height" || neighbors);
      m.setLayoutProperty(id, "visibility", visible ? "visible" : "none");
    }
  }, [result, base, pts, tool, three, neighbors]);
  useEffect(() => {
    if (!base.length) return;
    const data = result?.campus?.overlay || [];
    (map.current!.getSource("detail") as GeoJSONSource).setData(
      collection(
        three || tool
          ? []
          : data.filter((f) => !hidden.includes(f.properties.layer)),
      ),
    );
  }, [base, result, hidden, three, tool]);
  useEffect(() => {
    if (tool) setStudio(false);
  }, [tool]);
  function view(v: boolean) {
    setStudio(false);
    setThree(v);
    map.current?.easeTo({
      pitch: v ? 48 : 0,
      bearing: v ? 32 : 0,
      duration: 500,
    });
  }
  const linear = ["path", "bridge"].includes(tool);
  function finish() {
    const edit: Edit = {
      id: crypto.randomUUID(),
      kind: tool,
      points: pts,
      east: 0,
      north: 0,
      angle: 0,
      factor: 1,
      width: tool === "bridge" ? 4 : 2,
      height: tool === "bridge" ? 8 : tool === "canopy" ? 4 : 12,
      floors: 3,
      parking_levels: 0,
      spaces_per_floor: null,
    };
    if (replace) {
      commit(
        {
          ...plan,
          edits: plan.edits.map((e) =>
            e.id === replace
              ? { ...e, points: pts, east: 0, north: 0, angle: 0, factor: 1 }
              : e,
          ),
        },
        replace,
      );
    } else commit({ ...plan, edits: [...plan.edits, edit] }, edit.id);
  }
  function field(label: string, key: keyof Edit) {
    return (
      <label key={key}>
        {label}
        <input
          type="number"
          key={String(active![key]) + error}
          defaultValue={active![key] === null ? "" : Number(active![key])}
          placeholder={key === "spaces_per_floor" ? "Unknown" : undefined}
          step="any"
          onKeyDown={(e) => {
            if (e.key === "Enter") e.currentTarget.blur();
          }}
          onBlur={(e) => {
            const val =
              key === "spaces_per_floor" && e.target.value === ""
                ? null
                : e.target.valueAsNumber;
            if (
              (val !== null && !Number.isFinite(val)) ||
              val === active![key]
            ) {
              e.target.value = String(active![key] ?? "");
              return;
            }
            commit({
              ...plan,
              edits: plan.edits.map((q) =>
                q === active ? { ...q, [key]: val } : q,
              ),
            });
          }}
        />
      </label>
    );
  }
  const metric = result?.metrics,
    chosen = result?.features.find((f) => f.id === selected)?.properties;
  const model = result?.campus,
    c = model?.climate;
  const day = plan.day ?? 172,
    hour = plan.hour ?? 14;
  const date = new Date(Date.UTC(2025, 0, day));
  const month = date.getUTCMonth();
  const maxFloor = Math.max(
    1,
    ...plan.edits.filter((e) => e.kind === "building").map((e) => e.floors),
  );
  return (
    <>
      <header>
        <span className="mark">◩</span>
        <b>Green Campus</b>
        <span className="sub">DEIRA / DUBAI</span>
        <button onClick={() => setSource(!source)}>Data sources ↗</button>
      </header>
      <main>
        <section
          className={
            "viewport " +
            (tool ? "drawing" : "") +
            (plan.edits.length ? " edited" : "")
          }
        >
          <div className="canvas" ref={container} />
          {studio && model && (
            <React.Suspense fallback={<p>Loading campus…</p>}>
              <Studio
                parts={model.parts}
                context={scene}
                sun={model.climate.sun}
                hidden={hidden}
                floor={floor}
              />
            </React.Suspense>
          )}
          <div className="toolbar">
            <button
              className={!studio && !three ? "on" : ""}
              onClick={() => view(false)}
            >
              2D
            </button>
            <button
              className={!studio && three ? "on" : ""}
              onClick={() => view(true)}
            >
              3D
            </button>
            {model && (
              <>
                <button
                  className={studio ? "on" : ""}
                  disabled={!!tool}
                  onClick={() => {
                    setStudio(true);
                    setPanel(true);
                    document.querySelector("aside")?.scrollTo(0, 0);
                  }}
                >
                  Explore 3D
                </button>
                <button
                  aria-expanded={panel}
                  onClick={() => {
                    setPanel(!panel);
                    document.querySelector("aside")?.scrollTo(0, 0);
                  }}
                >
                  Layers & sun
                </button>
              </>
            )}
            {!studio && three && block && (
              <button
                onClick={() => {
                  const bounds = new ml.LngLatBounds();
                  block.geometry.coordinates[0].forEach((p: XY) =>
                    bounds.extend(p),
                  );
                  map.current?.easeTo({
                    center: bounds.getCenter(),
                    zoom:
                      19.08 +
                      Math.log2(
                        Math.min(
                          map.current.getContainer().clientWidth / 1024,
                          map.current.getContainer().clientHeight / 692,
                        ),
                      ),
                    bearing: -94,
                    pitch: 64,
                    offset: [0, map.current.getContainer().clientHeight * 0.18],
                    duration: 650,
                  });
                }}
              >
                View Block B
              </button>
            )}
            {!studio && three && (
              <button
                aria-pressed={neighbors}
                className={neighbors ? "on" : ""}
                onClick={() => setNeighbors(!neighbors)}
              >
                Nearby heights
              </button>
            )}
            <button
              onClick={() => {
                fit(map.current!, base, plan.lot);
                setStudio(false);
                setThree(false);
              }}
              disabled={!base.length}
            >
              Recenter
            </button>
          </div>
          <div className="legend" hidden={studio}>
            <b>Map key</b>
            <span>━ Road</span>
            <span style={{ color: "#696241" }}>┅ Footway</span>
            <span style={{ color: "#227761" }}>┅ Parking aisle</span>
          </div>
          <a
            className="credit"
            href="https://www.openstreetmap.org/copyright"
            target="_blank"
          >
            © OpenStreetMap contributors · ODbL
          </a>
          {source && (
            <article>
              <button onClick={() => setSource(false)}>Close ×</button>
              <h2>Source register</h2>
              <p>
                OpenStreetMap snapshot · 13 Dec 2026 · UTM 40N measurements.
                Community mapping, positional uncertainty unknown. Select a map
                feature for its OSM record and edit date.
              </p>
              <p>
                <a
                  href="https://www.dm.gov.ae/contact/dubai-municipality-head-office/"
                  target="_blank"
                >
                  Municipality HQ
                </a>{" "}
                · 20 Baniyas Road. The{" "}
                <a
                  href="https://stgportalnew.dm.gov.ae/wp-content/uploads/2017/05/Makani-Public-Web-Service-Access.pdf#page=3"
                  target="_blank"
                >
                  Makani example point
                </a>{" "}
                is about 5.3 m outside the OSM footprint. The eastern lot shares
                an edge with mapped building 436235114. Check survey and title
                before relying on boundaries.
              </p>
              <p>
                The user identified DM Block B and confirmed that it matches HQ
                in height. Its outline and opening follow{" "}
                <a
                  href="https://www.openstreetmap.org/relation/15081215"
                  target="_blank"
                >
                  OSM relation 15081215
                </a>
                . No floor elevations or bridge attachment have been verified.
              </p>
              <p>
                The HQ preview uses the{" "}
                <a
                  href="https://modularsa.com/wp-content/uploads/2021/01/The_Architecture_of_the_United_Arab_Emirates.pdf#page=64"
                  target="_blank"
                >
                  1979 plans and sections
                </a>{" "}
                scaled to the mapped outline. Its height and details are
                approximate and excluded from calculations. Road strokes are
                symbolic. Internal routes are omitted for redesign. Ownership,
                rights of way, setbacks, parking demand and bridge approvals are
                unknown. Proposed dimensions are editable design inputs. No
                compliance assessment.
              </p>
            </article>
          )}
        </section>
        <aside>
          {model && c && panel && (
            <div className="analysis">
              <small>Design layers · Concept</small>
              <div className="switches">
                {[
                  "Architecture",
                  "Bridge",
                  "Landscape",
                  "Parking",
                  "Solar",
                  ...(studio ? ["Context", "People", "Traffic"] : ["Shadows"]),
                ].map((k) => (
                  <label key={k}>
                    <input
                      type="checkbox"
                      checked={!hidden.includes(k)}
                      onChange={() =>
                        setHidden(
                          hidden.includes(k)
                            ? hidden.filter((s) => s !== k)
                            : [...hidden, k],
                        )
                      }
                    />
                    {k}
                  </label>
                ))}
              </div>
              {studio && (
                <label>
                  Show through floor
                  <select
                    value={floor}
                    onChange={(e) => setFloor(+e.target.value)}
                  >
                    <option value="0">All floors</option>
                    {Array.from({ length: maxFloor }, (_, i) => (
                      <option key={i} value={i + 1}>
                        Floor {i + 1}
                      </option>
                    ))}
                  </select>
                </label>
              )}
              <p>
                {studio
                  ? "Use Parking to isolate the podium."
                  : "Use 2D for overlays or Explore 3D for detailed geometry."}{" "}
                Layer visibility is for review only.
              </p>
              {Object.entries(model.bays).map(([id, n]) => (
                <p key={id}>
                  <b>
                    {plan.edits.find((e) => e.id === id)?.label || id} · {n}{" "}
                    ground bays drawn
                  </b>
                  <br />
                  Teal marks pedestrian routes, gold marks access lanes and
                  orange reserves ramp space. Capacity, grades and street access
                  unverified.
                </p>
              ))}
              <hr />
              <small>Dubai · Solar screening</small>
              <div className="fields">
                <label>
                  Typical date
                  <input
                    type="date"
                    min="2025-01-01"
                    max="2025-12-31"
                    disabled={busy}
                    value={date.toISOString().slice(0, 10)}
                    onChange={(e) => {
                      if (e.target.validity.valid && e.target.value)
                        commit({
                          ...plan,
                          day:
                            1 +
                            (e.target.valueAsNumber - Date.UTC(2025, 0, 1)) /
                              86400000,
                        });
                    }}
                  />
                </label>
                <label>
                  Dubai time
                  <select
                    value={hour}
                    disabled={busy}
                    onChange={(e) => commit({ ...plan, hour: +e.target.value })}
                  >
                    {Array.from({ length: 24 }, (_, i) => (
                      <option key={i} value={i}>
                        {String(i).padStart(2, "0")}:30 GST
                      </option>
                    ))}
                  </select>
                </label>
              </div>
              <div className="readings">
                <div>
                  Path shade<b>{c.paths == null ? "—" : c.paths + "%"}</b>
                </div>
                <div>
                  Garden shade<b>{c.gardens == null ? "—" : c.gardens + "%"}</b>
                </div>
                <div>
                  PV modules<b>{c.pv_area} m²</b>
                </div>
                <div>
                  PV estimate<b>{c.pv_kwh.toLocaleString()} kWh/yr</b>
                </div>
              </div>
              <p>
                Sun {c.altitude}° · {c.temperature} °C · {c.humidity}% RH ·{" "}
                {c.wind} m/s
                <br />
                Global horizontal irradiation {c.ghi} Wh/m² this hour. Annual{" "}
                {c.annual_ghi} kWh/m² × module area × 20% efficiency × 0.80
                performance ratio, before local shading.
              </p>
              <b>
                Potential shaded hours · {c.monthly[month]} in{" "}
                {date.toLocaleString("en", { month: "long", timeZone: "UTC" })}
              </b>
              <div className="months">
                {c.monthly.map((n, i) => (
                  <button
                    key={i}
                    disabled={busy}
                    title={n + " hours"}
                    onClick={() =>
                      commit({
                        ...plan,
                        day:
                          1 +
                          (Date.UTC(2025, i, 21) - Date.UTC(2025, 0, 1)) /
                            86400000,
                      })
                    }
                  >
                    <i
                      style={{
                        height: Math.max(2, n / 6),
                        background: i === month ? "#cb8132" : "#26735c",
                      }}
                    />
                    {"JFMAMJJASOND"[i]}
                  </button>
                ))}
              </div>
              <p>
                08–18 GST · 18–30 °C · RH ≤70% · wind ≤6 m/s. Assumes shade
                throughout. Local radiant heat and airflow remain unknown.
              </p>
              <p>
                <a
                  href="https://climate.onebuilding.org/WMO_Region_2_Asia/ARE_United_Arab_Emirates/index.html"
                  target="_blank"
                >
                  Dubai Airport TMYx 2009–2023
                </a>{" "}
                · 2025 is a calendar index only. Ground shade uses estimated
                massing and opaque crowns.
              </p>
              <hr />
            </div>
          )}
          <small>01 / STUDY AREA</small>
          <h1>Dubai Municipality</h1>
          <b>East of HQ</b>
          <p>
            <a
              target="_blank"
              href={"https://www.openstreetmap.org/way/" + plan.lot}
            >
              OSM {plan.lot} ↗
            </a>{" "}
            · Parking outline only
          </p>
          <div className="alert">
            {!block && base.length > 0 && (
              <a href="http://127.0.0.1:8722">Open the Block B planner</a>
            )}
            {block &&
              "Block B uses the estimated HQ height and facade proportions from two supplied photos. "}
            Parcel and legal height unverified.{" "}
            {three
              ? "HQ · 7 storeys, estimated massing from published sections."
              : "A mapped building borders this lot."}
          </div>
          {info && (
            <p>
              <a
                href={
                  "https://www.openstreetmap.org/" +
                  (info.properties.osm_type || "way") +
                  "/" +
                  info.id
                }
                target="_blank"
              >
                {info.properties.name ||
                  info.properties.road ||
                  info.properties.kind}{" "}
                · {info.id} ↗
              </a>
              <br />
              Edited {info.properties.edited.slice(0, 10)}{" "}
              {info.properties.height
                ? " · " + info.properties.height + " m"
                : ""}
            </p>
          )}
          <hr />
          <small>DESIGN OPTION {dirty && "· UNSAVED"}</small>
          <fieldset
            disabled={busy || !!tool || !options.length}
            className="options"
          >
            <select
              aria-label="Design option"
              value={current?.id ?? ""}
              onChange={(e) =>
                openOption(options.find((o) => o.id === e.target.value)!)
              }
            >
              {!current && (
                <option value="" disabled>
                  Imported layout
                </option>
              )}
              {options.map((o) => (
                <option key={o.id} value={o.id}>
                  {o.name}
                  {o.saved ? " · " + new Date(o.saved).toLocaleString() : ""}
                </option>
              ))}
            </select>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                saveOption();
              }}
            >
              <input
                aria-label="Option name"
                placeholder="New option name"
                value={name}
                maxLength={80}
                onChange={(e) => setName(e.target.value)}
              />
              <button className="on" disabled={!name.trim() || !result}>
                Save option
              </button>
            </form>
            <div className="transfer">
              <button
                className="on"
                disabled={!plan.edits.length || !result}
                onClick={exportDesign}
              >
                Export to Visualizer
              </button>
              <button onClick={() => zipInput.current?.click()}>
                Import ZIP
              </button>
              <input
                type="file"
                hidden
                ref={zipInput}
                accept=".zip"
                aria-label="Planner ZIP"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  e.target.value = "";
                  if (file) importDesign(file);
                }}
              />
            </div>
          </fieldset>
          {error && (
            <div role="alert" className="alert">
              {error}
            </div>
          )}
          {notice && <p role="status">{notice}</p>}
          {!!unreadable && <p>{unreadable} option files could not be read.</p>}
          {result?.bridge_reviews?.map(({ number, checks }) => (
            <details key={number} className="landing">
              <summary>Bridge {number} · Access unverified</summary>
              <dl>
                {Object.entries(checks).map(([label, text]) => (
                  <div key={label}>
                    <dt>{label}</dt>
                    <dd>{text}</dd>
                  </div>
                ))}
              </dl>
            </details>
          ))}
          {current?.id === "garden" && !dirty && (
            <p>
              Garden Court · Civic services has one ground-level parking deck
              and two civic floors. Basement feasibility remains open.
            </p>
          )}
          <hr />
          <small>02 / PROPOSAL</small>
          <fieldset disabled={!result || busy}>
            <div className="tools">
              {Object.entries(tools).map(([k, v]) => (
                <button
                  key={k}
                  className={k === tool ? "on" : ""}
                  onClick={() => {
                    setReplace("");
                    setTool(k);
                    setPts([]);
                    setSelected("");
                    setError("");
                    setInfo(null);
                    view(false);
                  }}
                >
                  <i style={{ background: colors[k] }} />
                  {v}
                </button>
              ))}
            </div>
            {tool ? (
              <>
                <p>
                  Click {linear ? "route points" : "corners"} on the map
                  {tool === "bridge"
                    ? ", starting inside the site and ending at or outside the HQ or Block B outline"
                    : ""}
                  . {pts.length} selected. New dimensions are proposal defaults.
                </p>
                <button
                  className="on"
                  disabled={pts.length < (linear ? 2 : 3)}
                  onClick={finish}
                >
                  Finish
                </button>{" "}
                <button
                  disabled={!pts.length}
                  onClick={() => setPts(pts.slice(0, -1))}
                >
                  Back
                </button>{" "}
                <button
                  onClick={() => {
                    setTool("");
                    setPts([]);
                    setError("");
                  }}
                >
                  Cancel
                </button>
              </>
            ) : !plan.edits.length ? (
              <p>
                Draw anywhere inside the lot, including across existing parking
                routes.
              </p>
            ) : null}
            <div className="items">
              {plan.edits.map((e, i) => (
                <button
                  className={"row " + (selected === e.id ? "on" : "")}
                  key={e.id}
                  onClick={() => {
                    setSelected(e.id);
                    setTool("");
                    setPts([]);
                  }}
                >
                  <i style={{ background: colors[e.kind] }} />
                  {e.label || tools[e.kind] + " " + (i + 1)}
                  {e.parking_levels > 0 ? " · P" + e.parking_levels : ""} ·{" "}
                  {number(result!.features[i].properties.area, 1)} m²
                </button>
              ))}
            </div>
            {active && chosen && (
              <div key={active.id} ref={inspector}>
                <p>
                  <b>{active.label || tools[active.kind]}</b>
                </p>
                <div className="fields">
                  {field("East Δ (m)", "east")}
                  {field("North Δ (m)", "north")}
                  {field("Rotation (°)", "angle")}
                  {field("Scale ×", "factor")}
                  {["building", "canopy", "bridge"].includes(active.kind) &&
                    field(
                      active.kind === "bridge" ? "Deck Z (m)" : "Height (m)",
                      "height",
                    )}
                  {active.kind === "building" && field("Floors", "floors")}
                  {active.kind === "building" && (
                    <>
                      <label>
                        Parking levels
                        <select
                          aria-label="Parking levels"
                          value={active.parking_levels}
                          onChange={(e) => {
                            const n = Number(e.target.value);
                            commit({
                              ...plan,
                              edits: plan.edits.map((q) =>
                                q === active
                                  ? {
                                      ...q,
                                      parking_levels: n,
                                      spaces_per_floor: n
                                        ? q.spaces_per_floor
                                        : null,
                                    }
                                  : q,
                              ),
                            });
                          }}
                        >
                          {Array.from({ length: active.floors + 1 }, (_, n) => (
                            <option key={n} value={n}>
                              {n === 0
                                ? "None"
                                : n === 1
                                  ? "1 · Ground"
                                  : n + " · From ground"}
                            </option>
                          ))}
                        </select>
                      </label>
                      {active.parking_levels > 0 &&
                        field("Spaces per deck", "spaces_per_floor")}
                    </>
                  )}
                  {chosen.length && field("Width (m)", "width")}
                </div>
                {active?.kind === "building" && (
                  <p>
                    Parking occupies the lowest floors within the total height.{" "}
                    {active.floors - active.parking_levels} floors remain for
                    other uses.
                  </p>
                )}
                {chosen.length && (
                  <p>Route length {number(chosen.length, 1)} m</p>
                )}
                <button
                  onClick={() => {
                    setReplace(active.id);
                    setTool(active.kind);
                    setPts([]);
                    setSelected("");
                    setError("");
                    view(false);
                  }}
                >
                  Redraw
                </button>{" "}
                <button
                  onClick={() =>
                    commit(
                      {
                        ...plan,
                        edits: plan.edits.filter((e) => e !== active),
                      },
                      "",
                    )
                  }
                >
                  Remove
                </button>
              </div>
            )}
            {!!history.length && !tool && (
              <button
                onClick={() => {
                  commit(history.at(-1)!, "", false);
                  setHistory(history.slice(0, -1));
                }}
              >
                Undo
              </button>
            )}
            <hr />
            <small>03 / PARKING CONCEPT</small>
            <p>
              Building parking · {number(metric?.podium_area ?? null)} m²
              included in GFA. Other uses ·{" "}
              {number(metric?.program_area ?? null)} m². Select a building to
              assign parking levels.
            </p>
            <div className="fields">
              <label>
                Basements
                <select
                  value={plan.levels}
                  onChange={(e) => commit({ ...plan, levels: +e.target.value })}
                >
                  {[0, 1, 2].map((n) => (
                    <option key={n}>{n}</option>
                  ))}
                </select>
              </label>
              {(["surface", "per_level"] as const).map((k) =>
                k === "per_level" && !plan.levels ? null : (
                  <label key={k}>
                    {k === "surface" ? "Surface spaces" : "Per basement"}
                    <input
                      type="number"
                      min="0"
                      placeholder="Unknown"
                      key={String(plan[k]) + error}
                      defaultValue={plan[k] ?? ""}
                      onKeyDown={(e) => {
                        if (e.key === "Enter") e.currentTarget.blur();
                      }}
                      onBlur={(e) =>
                        commit({
                          ...plan,
                          [k]: e.target.value === "" ? null : +e.target.value,
                        })
                      }
                    />
                  </label>
                ),
              )}
            </div>
            <p>
              Proposed supply <b>{number(metric?.parking ?? null)}</b> ·
              Feasibility unknown
            </p>
          </fieldset>
          {!!result?.warnings.length && (
            <div className="alert">
              {result.warnings.map((w) => (
                <p key={w}>{w}</p>
              ))}
            </div>
          )}
        </aside>
      </main>
      <footer>
        {Object.entries({
          area: "Mapped area",
          footprint: "Footprint",
          gfa: "Est. GFA",
          far: "FAR",
          landscape: "Landscape",
          solar: "PV canopy",
        }).map(([key, label]) => (
          <div key={key}>
            <small>{label}</small>
            <strong>
              {metric
                ? number(
                    metric[key],
                    key === "far" ? 3 : key === "landscape" ? 1 : 0,
                  )
                : "—"}{" "}
              <em>{key === "landscape" ? "%" : key === "far" ? "" : "m²"}</em>
            </strong>
          </div>
        ))}
      </footer>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
