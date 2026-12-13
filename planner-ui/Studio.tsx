import { useEffect, useRef, useState } from "react";
import * as T from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import staging from "./cast.json";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

type XY = [number, number];
export type Solid = {
  ring: XY[];
  holes?: XY[][];
  color: string;
  layer: string;
  kind: string;
  low: number;
  high: number;
  floor: number;
};
type Props = {
  parts: Solid[];
  context: Solid[];
  sun: number[];
  hidden: string[];
  floor: number;
};
const vectors = (r: XY[]) => r.map(([x, y]) => new T.Vector2(x, y));

export default function Studio({ parts, context, sun, hidden, floor }: Props) {
  const host = useRef<HTMLDivElement>(null);
  const [view, setView] = useState("Campus");
  const [cast, setCast] = useState<T.Group>();
  const [failed, setFailed] = useState(false);
  const anchors = parts.filter((p) =>
    ["floor", "deck", "bench", "paving"].includes(p.kind),
  );
  const registered =
    staging.anchors.length === anchors.length &&
    staging.anchors.every(
      (p, i) =>
        p.low === anchors[i].low &&
        p.high === anchors[i].high &&
        p.kind === anchors[i].kind &&
        JSON.stringify(p.ring) === JSON.stringify(anchors[i].ring),
    );
  useEffect(() => {
    if (!registered) return;
    let active = true;
    new GLTFLoader().load(
      "/garden-cast.glb",
      ({ scene }) => {
        if (!active) return;
        scene.rotation.x = Math.PI / 2;
        setCast(scene);
        setFailed(false);
      },
      undefined,
      () => {
        if (active) setFailed(true);
      },
    );
    return () => {
      active = false;
    };
  }, [registered]);
  const walking = view === "Walk" || view === "Inside";
  const cameraState = useRef<
    { eye: T.Vector3; target: T.Vector3; view: string } | undefined
  >(undefined);
  const has = (kind: string) => parts.some((p) => p.kind === kind);
  useEffect(() => {
    const box = host.current!;
    const renderer = new T.WebGLRenderer({
      antialias: true,
      preserveDrawingBuffer: true,
    });
    renderer.setPixelRatio(Math.min(devicePixelRatio, 1.6));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = T.PCFSoftShadowMap;
    box.appendChild(renderer.domElement);
    const scene = new T.Scene();
    scene.background = new T.Color(sun[2] > 0 ? 0xdcebee : 0x263b50);
    scene.fog = new T.Fog(scene.background, 190, 440);
    const camera = new T.PerspectiveCamera(48, 1, 0.06, 900);
    camera.up.set(0, 0, 1);
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.maxPolarAngle = Math.PI * 0.499;
    controls.maxDistance = 390;
    const deck = parts.find((p) => p.kind === "deck");
    const pads = parts.filter((p) => p.kind === "landing");
    const center = (p: Solid) =>
      new T.Box2().setFromPoints(vectors(p.ring)).getCenter(new T.Vector2());
    let eye = new T.Vector3(98, -142, 117),
      target = new T.Vector3(-5, 5, 3);
    if (view === "Street" && registered) {
      eye.set(-53, 35, 5.5);
      target.set(-42, 56, 7);
    } else if (view === "Garden" && registered) {
      eye.set(-36.7, -25.1, 1.48);
      target.set(-36.55, -29.35, 0.94);
    } else if (view === "Bridge" && deck) {
      const p = center(deck);
      target.set(p.x, p.y, deck.high + 1.5);
      eye.copy(target).add(new T.Vector3(-7, -26, 8));
    } else if (view === "Inside" && deck && pads.length >= 2) {
      const a = center(pads[0]),
        b = center(pads[1]);
      eye.set(a.x, a.y, deck.high + 1.65);
      target.set(b.x, b.y, eye.z);
    } else if (view === "Walk") {
      const path = parts.find((p) => p.kind === "paving");
      if (path) {
        const a = center(path);
        eye.set(a.x, a.y, 1.68);
        target.set(a.x + 12, a.y - 4, 1.68);
      }
    } else if (view === "Parking") {
      const lanes = parts.filter((p) => p.layer === "Parking");
      if (lanes.length) {
        const bounds = new T.Box2().setFromPoints(
          lanes.flatMap((p) => vectors(p.ring)),
        );
        const a = bounds.getCenter(new T.Vector2());
        target.set(a.x, a.y, 0);
        eye
          .copy(target)
          .add(
            new T.Vector3(
              -6,
              -12,
              1.22 * bounds.getSize(new T.Vector2()).length(),
            ),
          );
      }
    }
    if (cameraState.current?.view === view) {
      eye = cameraState.current.eye;
      target = cameraState.current.target;
    }
    camera.position.copy(eye);
    controls.target.copy(target);
    controls.update();
    controls.enabled = !walking;
    const groups = new Map<string, { p: Solid; items: T.BufferGeometry[] }>();
    if (registered && cast && view !== "Parking") {
      const figures = cast.clone();
      figures.traverse((o) => {
        if (!(o instanceof T.Mesh)) return;
        const layer = o.userData.displayLayer;
        o.visible =
          layer === "Traffic"
            ? !hidden.includes("Traffic") && !hidden.includes("Context")
            : !hidden.includes("People") && !hidden.includes(layer);
        o.castShadow = true;
        o.receiveShadow = true;
      });
      scene.add(figures);
      if (!hidden.includes("Traffic") && !hidden.includes("Context")) {
        const strip = new T.ShapeGeometry(
          new T.Shape(vectors(staging.asphalt as XY[])),
        );
        strip.translate(0, 0, 0.008);
        const road = new T.Mesh(
          strip,
          new T.MeshStandardMaterial({ color: 0x62686b }),
        );
        road.receiveShadow = true;
        scene.add(road);
      }
    }
    for (const p of [...context, ...parts]) {
      if (
        hidden.includes(p.layer) ||
        (floor && p.floor > floor) ||
        (view === "Parking" &&
          ["Architecture", "Solar", "Bridge"].includes(p.layer)) ||
        (view === "Parking" && p.floor > (floor || 1))
      )
        continue;
      const shape = new T.Shape(vectors(p.ring));
      shape.holes = (p.holes || []).map((h) => new T.Path(vectors(h)));
      const g = new T.ExtrudeGeometry(shape, {
        depth: p.high - p.low,
        bevelEnabled: false,
      });
      g.translate(0, 0, p.low);
      const key = p.color + p.kind;
      if (!groups.has(key)) groups.set(key, { p, items: [] });
      groups.get(key)!.items.push(g);
    }
    for (const { p, items } of groups.values()) {
      const glass = p.kind === "glass";
      const mat = new T.MeshStandardMaterial({
        color: p.color,
        roughness: glass ? 0.2 : 0.79,
        metalness: glass ? 0.18 : 0,
        transparent: glass,
        opacity: glass ? 0.34 : 1,
        depthWrite: !glass,
        side: T.DoubleSide,
        emissive: p.kind === "light" ? 0xffda87 : 0,
      });
      const mesh = new T.Mesh(mergeGeometries(items), mat);
      mesh.castShadow = !glass;
      mesh.receiveShadow = true;
      scene.add(mesh);
      items.forEach((g) => g.dispose());
    }
    const ground = new T.Mesh(
      new T.PlaneGeometry(1400, 1400),
      new T.MeshStandardMaterial({ color: 0xe2ded1 }),
    );
    ground.position.z = -0.145;
    ground.receiveShadow = true;
    scene.add(ground);
    scene.add(
      new T.HemisphereLight(0xfffcf3, 0xc5d3d0, sun[2] > 0 ? 1.85 : 0.46),
    );
    const light = new T.DirectionalLight(0xffecd5, sun[2] > 0 ? 2.15 : 0);
    light.position.fromArray(sun).multiplyScalar(230);
    light.castShadow = true;
    Object.assign(light.shadow.camera, {
      left: -115,
      right: 115,
      top: 115,
      bottom: -115,
      near: 1,
      far: 490,
    });
    light.shadow.camera.updateProjectionMatrix();
    light.shadow.mapSize.set(2048, 2048);
    light.shadow.normalBias = 0.08;
    light.shadow.bias = -0.00018;
    scene.add(light);
    const render = () => renderer.render(scene, camera);
    const resize = new ResizeObserver(() => {
      const w = box.clientWidth,
        h = box.clientHeight;
      if (!w || !h) return;
      renderer.setSize(w, h);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      render();
    });
    resize.observe(box);
    controls.addEventListener("change", render);
    function turn(e: PointerEvent) {
      if (!walking || !e.buttons) return;
      const dir = camera.getWorldDirection(new T.Vector3());
      const yaw = Math.atan2(dir.y, dir.x) - e.movementX * 0.005;
      const pitch = T.MathUtils.clamp(
        Math.asin(dir.z) - e.movementY * 0.005,
        -1.38,
        1.38,
      );
      camera.lookAt(
        camera.position
          .clone()
          .add(new T.Vector3(Math.cos(yaw), Math.sin(yaw), Math.tan(pitch))),
      );
      render();
    }
    function move(e: KeyboardEvent) {
      if (
        !walking ||
        !["w", "a", "s", "d"].includes(e.key.toLowerCase()) ||
        /INPUT|SELECT/.test((e.target as HTMLElement).tagName)
      )
        return;
      const dir = camera.getWorldDirection(new T.Vector3());
      dir.z = 0;
      dir
        .normalize()
        .applyAxisAngle(
          camera.up,
          Math.PI * 0.5 * "wasd".indexOf(e.key.toLowerCase()),
        );
      camera.position.addScaledVector(dir, e.shiftKey ? 1 : 0.34);
      render();
    }
    renderer.domElement.addEventListener("pointermove", turn);
    window.addEventListener("keydown", move);
    return () => {
      cameraState.current = {
        eye: camera.position.clone(),
        target: walking
          ? camera.position
              .clone()
              .add(camera.getWorldDirection(new T.Vector3()))
          : controls.target.clone(),
        view,
      };
      resize.disconnect();
      controls.dispose();
      window.removeEventListener("keydown", move);
      scene.traverse((obj) => {
        if (obj instanceof T.Mesh) {
          obj.geometry.dispose();
          obj.material.dispose();
        }
      });
      light.shadow.dispose();
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, [parts, context, sun, hidden, floor, view, cast, registered]);
  return (
    <div className="studio">
      <div ref={host} className="canvas" />
      <div className="presets">
        {[
          "Campus",
          ...(has("deck") ? ["Bridge"] : []),
          ...(parts.filter((p) => p.kind === "landing").length >= 2
            ? ["Inside"]
            : []),
          "Walk",
          ...(registered ? ["Street", "Garden"] : []),
          ...(has("aisle") ? ["Parking"] : []),
        ].map((name) => (
          <button
            key={name}
            className={name === view ? "on" : ""}
            onClick={() => {
              cameraState.current = undefined;
              setView(name);
            }}
          >
            {name}
          </button>
        ))}
      </div>
      <div className="hint">
        {walking
          ? "Drag to look · WASD to move · Free camera, no collision checks"
          : "Drag to orbit · Right drag to pan · Scroll to zoom"}
        <br />
        Concept only · Portals proposed · Access unverified
        <br />
        {!registered
          ? "Cast hidden for changed layout"
          : failed
            ? "Cast unavailable"
            : cast
              ? "Posed people · Illustrative traffic"
              : "Loading people and traffic…"}
      </div>
    </div>
  );
}
