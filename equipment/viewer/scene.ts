import {
  ACESFilmicToneMapping,
  AmbientLight,
  Box3,
  BufferAttribute,
  BufferGeometry,
  CircleGeometry,
  Color,
  DirectionalLight,
  DynamicDrawUsage,
  Group,
  Line,
  LineBasicMaterial,
  Mesh,
  MeshStandardMaterial,
  OrthographicCamera,
  PMREMGenerator,
  Scene,
  ShaderMaterial,
  Vector3,
  WebGLRenderer,
} from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { World, STEP, rpm, pose, tip } from "../physics/spin.mjs";
import { launchOptions } from "../physics/launch.mjs";
import type { Observer, Options, Phase } from "./types.js";

const up = new Vector3(0, 1, 0);
const vector = (v: number[]) => new Vector3(v[0], v[1], v[2]);
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const coverNames = /^(Canopy|UpperGuard|LidEdge|Flutes|ShootRim|OverArch)__/;
const count = 100;
function makeTrail(tint: number) {
  const g = new BufferGeometry();
  const points = new BufferAttribute(new Float32Array(count * 3), 3).setUsage(
    DynamicDrawUsage,
  );
  const colors = new BufferAttribute(new Float32Array(count * 4), 4);
  const c = new Color(tint);
  for (let i = 0; i < count; i++)
    colors.setXYZW(i, c.r, c.g, c.b, 0.95 * (1 - i / count) ** 1.4);
  g.setAttribute("position", points);
  g.setAttribute("color", colors);
  g.setDrawRange(0, 0);
  const line = new Line(
    g,
    new LineBasicMaterial({
      vertexColors: true,
      transparent: true,
      depthWrite: false,
    }),
  );
  line.frustumCulled = false;
  return line;
}
function makeShadow() {
  return new Mesh(
    new CircleGeometry(1, 32),
    new ShaderMaterial({
      transparent: true,
      depthWrite: false,
      uniforms: { opacity: { value: 0.45 } },
      vertexShader:
        "varying vec2 p; void main(){p=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",
      fragmentShader:
        "varying vec2 p; uniform float opacity;void main(){gl_FragColor=vec4(.018,.020,.024,opacity*pow(max(0.,1.-dot(p,p)),2.));}",
    }),
  );
}
function release(group: Group) {
  group.traverse((obj) => {
    if (!(obj instanceof Mesh)) return;
    obj.geometry.dispose();
    for (const m of Array.isArray(obj.material) ? obj.material : [obj.material])
      m.dispose();
  });
}
type Body = ReturnType<World["launch"]>;
type Track = {
  body: Body;
  mesh: Group;
  shadow: ReturnType<typeof makeShadow>;
  trail: ReturnType<typeof makeTrail>;
};

export class LabScene {
  private scene = new Scene();
  private renderer: WebGLRenderer;
  private camera = new OrthographicCamera(-0.35, 0.35, 0.35, -0.35, 0.001, 15);
  private controls: OrbitControls;
  private world?: World;
  private item?: Group;
  private cache = new Map<string, Group>();
  private tracks: Track[] = [];
  private opts?: Options;
  private state: Phase = "ready";
  private token = 0;
  private last = 0;
  private accumulator = 0;
  private lastReport = 0;
  private frame = 0;
  private bounds = new Box3();
  private mode: "top" | "angle" = "angle";
  private ready = false;
  private focused = true;
  private shadowMaterials = [makeShadow(), makeShadow()];
  private trails = [makeTrail(0xec4a08), makeTrail(0x158cf9)];
  constructor(
    private canvas: HTMLCanvasElement,
    private observer: Observer,
  ) {
    const r = (this.renderer = new WebGLRenderer({
      canvas,
      antialias: true,
      alpha: true,
      powerPreference: "high-performance",
    }));
    r.setPixelRatio(Math.min(devicePixelRatio, 1.9));
    r.setClearColor(0, 0);
    r.toneMapping = ACESFilmicToneMapping;
    r.toneMappingExposure = 0.92;
    const pmrem = new PMREMGenerator(r);
    const room = new RoomEnvironment();
    this.scene.environment = pmrem.fromScene(room, 0.032).texture;
    this.scene.environmentIntensity = 0.68;
    room.dispose();
    pmrem.dispose();
    const key = new DirectionalLight(0xfffbf3, 1.44),
      fill = new DirectionalLight(0xc1dcff, 0.72);
    key.position.set(-2, 3, 2);
    fill.position.set(1, 1.6, -2);
    this.scene.add(new AmbientLight(0xffffff, 0.19), key, fill);
    this.camera.position.set(0.4, 1.25, 1.1);
    const orbit = (this.controls = new OrbitControls(this.camera, canvas));
    orbit.enablePan = false;
    orbit.enableDamping = false;
    orbit.minZoom = 0.5;
    orbit.maxZoom = 6;
    orbit.zoomSpeed = 0.87;
    orbit.rotateSpeed = 0.8;
    orbit.addEventListener("change", () => this.draw());
    canvas.addEventListener("keydown", (e) => {
      if (e.key === "+" || e.key === "=") this.zoom(1.2);
      else if (e.key === "-") this.zoom(1 / 1.2);
      else if (e.key === "Home") this.view("angle");
      else if (e.key.startsWith("Arrow")) {
        const delta =
          e.key === "ArrowLeft" || e.key === "ArrowUp" ? -0.13 : 0.13;
        const axis =
          e.key === "ArrowLeft" || e.key === "ArrowRight"
            ? up
            : new Vector3(1, 0, 0).applyQuaternion(this.camera.quaternion);
        this.camera.position
          .sub(orbit.target)
          .applyAxisAngle(axis, delta)
          .add(orbit.target);
        orbit.update();
      } else return;
      e.preventDefault();
    });
    canvas.addEventListener("webglcontextlost", (e) => {
      e.preventDefault();
      this.pause();
      this.ready = false;
      observer.fail();
    });
    canvas.addEventListener("webglcontextrestored", () => {
      if (this.opts) void this.set(this.opts).catch(() => observer.fail());
    });
    new ResizeObserver(() => this.fit()).observe(canvas);
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) this.pause();
    });
    new IntersectionObserver(
      ([entry]) => {
        this.focused = entry.isIntersecting;
        if (!this.focused) this.pause();
        else this.draw();
      },
      { threshold: 0 },
    ).observe(canvas);
  }
  private draw() {
    if (!this.ready || this.frame || !this.focused) return;
    this.frame = requestAnimationFrame(this.render);
  }
  private render = (stamp: number) => {
    this.frame = 0;
    if (!this.ready || !this.focused) return;
    if (this.state === "spinning" && this.world) {
      const elapsed = Math.max(0, Math.min((stamp - this.last) * 0.001, 0.08));
      this.last = stamp;
      this.accumulator += elapsed * (this.opts?.rate ?? 1);
      const n = Math.floor(this.accumulator / STEP);
      this.accumulator -= n * STEP;
      for (let i = 0; i < n; i++) {
        this.world.step();
        if (this.world.ticks % 8 === 0 && this.opts?.trail)
          for (const track of this.tracks) this.addSample(track);
      }
      this.place();
      const done = this.tracks.every((t) => t.body.state !== "spinning");
      if (done) this.change("ended");
      if (done || stamp - this.lastReport >= 58) {
        this.report();
        this.lastReport = stamp;
      }
      if (!done) this.draw();
    }
    this.renderer.render(this.scene, this.camera);
  };
  private addSample({ body, trail }: Track) {
    if (body.state !== "spinning" || !body.contact) return;
    const p = trail.geometry.attributes.position as BufferAttribute;
    p.array.copyWithin(3, 0, (count - 1) * 3);
    const [x, y, z] = tip(body);
    p.setXYZ(0, x * 0.001, (y + 1.1) * 0.001, z * 0.001);
    p.needsUpdate = true;
    trail.geometry.setDrawRange(
      0,
      Math.min(count, trail.geometry.drawRange.count + 1),
    );
  }
  private place() {
    if (!this.world) return;
    for (const { body, mesh, shadow, trail } of this.tracks) {
      const { x, y, z, position } = pose(body);
      mesh.matrix
        .makeBasis(vector(x), vector(y), vector(z))
        .setPosition(vector(position).multiplyScalar(0.001));
      mesh.matrixWorldNeedsUpdate = true;
      const [px, py, pz] = position;
      const floor = this.world.court.sample(px, pz);
      const separation = Math.max(0, py - floor.height);
      shadow.position.set(
        px * 0.001,
        (floor.height + 0.58) * 0.001,
        pz * 0.001,
      );
      shadow.quaternion.setFromUnitVectors(
        new Vector3(0, 0, 1),
        vector(floor.normal),
      );
      shadow.scale.setScalar(
        0.001 * (body.spec.radius * 1.28 + separation * 0.31),
      );
      shadow.material.uniforms.opacity.value = 0.49 / (1 + separation * 0.08);
      shadow.visible = floor.q < 1;
      trail.visible = !!this.opts?.trail;
    }
  }
  private report() {
    if (!this.world) return;
    const [one, two] = this.tracks.map((t) => t.body);
    this.observer.info({
      time: this.world.ticks * STEP,
      rpm: Math.round(Math.abs(rpm(one))),
      rpm2: two ? Math.round(Math.abs(rpm(two))) : undefined,
      contacts: one.events.rails + (two?.events.rails ?? 0),
      hits: one.events.hits,
      state: this.tracks.find((t) => t.body.state === "spinning")
        ? "spinning"
        : two
          ? one.state + " / " + two.state
          : one.state,
    });
  }
  private change(value: Phase) {
    this.state = value;
    this.observer.phase(value);
  }
  zoom(factor: number) {
    this.camera.zoom = Math.max(0.5, Math.min(6, this.camera.zoom * factor));
    this.camera.updateProjectionMatrix();
    this.draw();
  }
  view(value: "top" | "angle") {
    this.mode = value;
    const center = this.bounds.getCenter(new Vector3());
    this.controls.target.copy(center);
    this.camera.position
      .copy(center)
      .add(
        value === "top"
          ? new Vector3(0, 1, 0.0005)
          : new Vector3(0.51, 1.28, 1.1),
      );
    this.camera.zoom = 1;
    this.controls.update();
    this.fit();
  }
  private fit() {
    if (!this.item) return;
    const { clientWidth: w, clientHeight: h } = this.canvas;
    if (!w || !h) return;
    this.renderer.setSize(w, h, false);
    const size = this.bounds.getSize(new Vector3());
    const projected = new Box3();
    const rot =
      this.mode === "top"
        ? new Vector3(0, 1, 0.0005)
        : new Vector3(0.51, 1.28, 1.1);
    const x = up.clone().cross(rot).normalize(),
      y = rot.clone().cross(x).normalize();
    // Fit the actual projected shape, including long handles and asymmetric courts.
    const center = this.bounds.getCenter(new Vector3()),
      v = new Vector3(),
      p = new Vector3();
    this.item.traverse((obj) => {
      if (!(obj instanceof Mesh)) return;
      const positions = obj.geometry.attributes.position;
      for (let k = 0; k < positions.count; k++) {
        v.fromBufferAttribute(positions, k)
          .applyMatrix4(obj.matrixWorld)
          .sub(center);
        projected.expandByPoint(p.set(v.dot(x), v.dot(y), 0));
      }
    });
    const horizontal = Math.max(projected.max.x, -projected.min.x),
      vertical = Math.max(projected.max.y, -projected.min.y);
    const widthFraction = innerWidth <= 600 ? 0.448 : w < 560 ? 0.395 : 0.423;
    const scale = Math.max(
      horizontal / widthFraction,
      ((vertical / 0.458) * w) / h,
      size.length() * 0.55,
    );
    this.camera.left = -scale / 2;
    this.camera.right = scale / 2;
    this.camera.top = (scale * h) / (2 * w);
    this.camera.bottom = -this.camera.top;
    this.camera.updateProjectionMatrix();
    this.draw();
  }

  private cancel?: AbortController;
  private async model(path: string, signal: AbortSignal) {
    let group = this.cache.get(path);
    if (!group) {
      const res = await fetch(path, { signal });
      if (!res.ok) throw Error("Missing display model");
      const model = (await loader.parseAsync(await res.arrayBuffer(), ""))
        .scene;
      if (signal.aborted) {
        release(model);
        signal.throwIfAborted();
      }
      group = model;
      group.traverse((obj) => {
        if (
          obj instanceof Mesh &&
          obj.material instanceof MeshStandardMaterial
        ) {
          const material = obj.material;
          if (material.transparent) {
            material.depthWrite = false;
            material.forceSinglePass = true;
          }
        }
      });
    }
    this.cache.delete(path);
    this.cache.set(path, group);
    return group.clone(true);
  }
  async set(opts: Options) {
    this.pause();
    this.ready = false;
    this.controls.enabled = false;
    const id = ++this.token;
    this.cancel?.abort();
    const { signal } = (this.cancel = new AbortController());
    const { slug, layout } = opts.item;
    const paths = Array.from(
      new Set([
        "./models/" + slug + ".glb",
        ...(layout ? opts.tops.map((t) => "./tops/" + t.id + ".glb") : []),
      ]),
    );
    const profile = async () => {
      if (!layout) return undefined;
      const reply = await fetch("./courts/" + layout + ".json", { signal });
      if (!reply.ok) throw Error("Missing court");
      const data = await reply.json();
      if (data.layout !== layout || data.units !== "mm")
        throw Error("Wrong court");
      return new World(data);
    };
    try {
      const [groups, world] = await Promise.all([
        Promise.all(paths.map((p) => this.model(p, signal))),
        profile(),
      ]);
      if (id !== this.token) return false;
      const models = new Map(paths.map((p, i) => [p, groups[i]]));
      if (this.item) this.scene.remove(this.item);
      for (const { mesh, shadow, trail } of this.tracks)
        this.scene.remove(mesh, shadow, trail);
      this.item = groups[0];
      this.scene.add(this.item);
      this.bounds.setFromObject(this.item, true);
      this.opts = opts;
      this.world = world;
      this.tracks = [];
      if (world)
        for (const [i, t] of opts.tops.entries()) {
          const mesh = models.get("./tops/" + t.id + ".glb")!.clone(true);
          mesh.matrixAutoUpdate = false;
          const shadow = this.shadowMaterials[i],
            trail = this.trails[i];
          this.scene.add(mesh, shadow, trail);
          const body = world.launch(
            t.shape,
            launchOptions(opts.speed, opts.tilt, i === 1, opts.aim),
          );
          trail.geometry.setDrawRange(0, 0);
          this.tracks.push({ body, mesh, shadow, trail });
        }
      while (this.cache.size > 5) {
        const key = this.cache.keys().next().value!;
        release(this.cache.get(key)!);
        this.cache.delete(key);
      }
      this.update(opts);
      this.ready = true;
      this.controls.enabled = true;
      this.accumulator = 0;
      this.view("angle");
      this.place();
      this.report();
      this.change("ready");
      return true;
    } catch (e) {
      if (id !== this.token) return false;
      this.cancel.abort();
      throw e;
    }
  }
  update(opts: Options) {
    this.opts = opts;
    if (opts.item.layout)
      this.item?.traverse((obj) => {
        if (coverNames.test(obj.name)) obj.visible = opts.cover;
      });
    for (const track of this.tracks) track.trail.visible = opts.trail;
    this.draw();
  }
  reset() {
    if (!this.ready || !this.opts) return;
    this.accumulator = 0;
    if (this.world) {
      const world = (this.world = new World(this.world.court));
      const { tops, tilt, speed } = this.opts;
      for (const [i, t] of this.tracks.entries()) {
        t.body = world.launch(
          tops[i].shape,
          launchOptions(speed, tilt, i === 1, this.opts.aim),
        );
        t.trail.geometry.setDrawRange(0, 0);
      }
      this.place();
      this.report();
    }
    this.change("ready");
    this.draw();
  }
  pause() {
    if (this.state === "spinning") {
      this.change("paused");
      this.report();
    }
  }
  toggle() {
    if (!this.ready || !this.world) return;
    if (this.state === "spinning") return this.pause();
    if (this.state === "ended") this.reset();
    this.last = performance.now();
    this.change("spinning");
    this.draw();
  }
}
