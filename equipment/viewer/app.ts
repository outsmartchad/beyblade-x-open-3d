import { defaultAim } from "../physics/launch.mjs";
import { findEquipment, categories } from "../catalog/search.mjs";
import { lang, setLocale, t } from "./copy.js";
import type {
  Catalog,
  Item,
  Top,
  Options,
  Sample,
  Phase,
  FileRecord,
} from "./types.js";
import type { LabScene } from "./scene.js";

const el = <T extends HTMLElement = HTMLElement>(id: string) =>
  document.getElementById(id) as T;
const all = (q: string) =>
  Array.from(document.querySelectorAll<HTMLElement>(q));
const put = (id: string, s: string) => (el(id).textContent = s);
const press = (b: HTMLElement, state: boolean) =>
  b.setAttribute("aria-pressed", String(state));
function node<K extends keyof HTMLElementTagNameMap>(
  kind: K,
  value = "",
  cls = "",
) {
  const a = document.createElement(kind);
  a.textContent = value;
  if (cls) a.className = cls;
  return a;
}
const button = (id: string) => el<HTMLButtonElement>(id),
  input = (id: string) => el<HTMLInputElement>(id),
  link = (id: string) => el<HTMLAnchorElement>(id);
const select = (id: string) => el<HTMLSelectElement>(id);
const param = new URLSearchParams(location.search);
const num = (key: string, base: number, min: number, max: number) => {
  const s = param.get(key);
  const v = s ? Number(s) : base;
  return Number.isFinite(v) && v >= min && v <= max ? v : base;
};
const f = (n: number) => n.toLocaleString("en-US");
const image = (item: Item) => {
  const img = node("img");
  img.width = img.height = 484;
  img.alt = "";
  img.loading = "lazy";
  img.src = "./images/" + item.slug + ".webp";
  return img;
};
const anchor = (item: Item) => {
  const a = node("a");
  a.href = "?model=" + item.slug + "&lang=" + lang;
  a.dataset.slug = item.slug;
  return a;
};
let data: Catalog,
  tops: Top[],
  item: Item,
  scene: LabScene | undefined,
  viewer: Promise<typeof import("./scene.js")> | undefined;
let category = "",
  shown = 24,
  phase: Phase = "ready",
  current: Sample | undefined,
  request = 0,
  available = false;
let aim = "";
let rate = [0.25, 0.5, 1].includes(Number(param.get("rate")))
  ? Number(param.get("rate"))
  : 1;
const assets = new Map<string, Item>();
const combos = new Map<string, Top>();
const notice = el("toast"),
  dialog = el<HTMLDialogElement>("agent");
let toastTimer = 0;
function toast(s: string) {
  notice.textContent = s;
  notice.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => (notice.hidden = true), 2750);
}
async function copy(s: string) {
  try {
    await navigator.clipboard.writeText(s);
    return true;
  } catch {
    window.prompt(t("copy"), s);
    return false;
  }
}
function stateURL() {
  const url = new URL(location.href);
  url.hash = "";
  url.search = "";
  const q = url.searchParams;
  q.set("model", item.slug);
  q.set("lang", lang);
  if (item.layout) {
    for (const [name, id, base] of [
      ["top", "choice", "rod"],
      ["second", "rival", ""],
      ["rpm", "power", "4800"],
      ["tilt", "tilt", "3"],
    ]) {
      const v = input(id).value;
      if (v !== base) q.set(name, v);
    }
    if (aim && aim !== defaultAim(item.layout)) q.set("aim", aim);
    if (rate !== 1) q.set("rate", String(rate));
    for (const key of ["trail", "cover"])
      if (!input(key).checked) q.set(key, "0");
  }
  return url;
}
// Coalesce rapid slider and library updates. WebKit limits history writes.
let writeAt = -Infinity,
  pending = 0,
  clearHash = false;
function updateLocation() {
  clearTimeout(pending);
  const target = stateURL();
  if (!clearHash) target.hash = location.hash;
  if (target.href === location.href) {
    clearHash = false;
    return;
  }
  const elapsed = performance.now() - writeAt;
  if (elapsed < 160) {
    pending = window.setTimeout(updateLocation, Math.ceil(160 - elapsed));
    return;
  }
  try {
    history.replaceState(null, "", target);
    writeAt = performance.now();
  } catch {
    /* Copy link still uses the exact current options. */
  }
  clearHash = false;
}
function sync() {
  updateLocation();
  for (const a of all("[data-slug]")) {
    if (a.dataset.slug === item.slug) a.setAttribute("aria-current", "true");
    else a.removeAttribute("aria-current");
  }
}
const nameOf = (i: Item) => i.code + " · " + i.name;
function options(): Options {
  const picks = [select("choice"), select("rival")]
    .map((s) => combos.get(s.value))
    .filter((r): r is Top => !!r);
  return {
    item,
    tops: picks,
    tilt: +input("tilt").value,
    speed: +input("power").value,
    rate,
    aim: aim || defaultAim(item.layout),
    cover: input("cover").checked,
    trail: input("trail").checked,
  };
}
function configure() {
  const o = options();
  put("powerValue", f(o.speed) + " RPM");
  put("angle", o.tilt + "°");
  link("edit").href = o.tops[0].url + "&lang=" + lang;
  put("mass", o.tops[0].shape.mass + " g");
  put("mass2", o.tops[1] ? o.tops[1].shape.mass + " g" : "");
  for (const b of all("[data-aim]")) press(b, b.dataset.aim === o.aim);
  for (const b of all("[data-rate]")) press(b, Number(b.dataset.rate) === rate);
  if (!current) put("rpm", f(o.speed));
  sync();
}
function changePhase(value: Phase) {
  phase = value;
  const action = {
    ready: "launch",
    spinning: "pause",
    paused: "resume",
    ended: "again",
  }[value];
  put("launchText", t(action));
  document
    .querySelector("#launchIcon")!
    .setAttribute("href", phase === "spinning" ? "#pause" : "#play");
  el("status").dataset.state = value;
  put(
    "status",
    value === "ended" && current
      ? current.state.split(" / ").map(t).join(" / ")
      : t(value),
  );
}
function drawInfo(sample: Sample) {
  current = sample;
  put("clock", sample.time.toFixed(2));
  put("rpm", f(sample.rpm));
  put("rail", String(sample.contacts));
  put("hits", String(sample.hits));
  el("secondMeter").hidden = sample.rpm2 === undefined;
  put("speedLabel", sample.rpm2 === undefined ? "RPM" : "A · RPM");
  if (sample.rpm2 !== undefined) put("rpm2", f(sample.rpm2));
  if (phase === "ended") changePhase(phase);
}
function panel(showFiles: boolean) {
  const files = showFiles || !item.layout;
  button("simTab").hidden = !item.layout;
  press(button("simTab"), !files);
  press(button("fileTab"), files);
  el("sim").hidden = files;
  el("files").hidden = !files;
}
function failed() {
  available = false;
  el("stage").classList.remove("live");
  el("loading").hidden = true;
  el("retry").hidden = false;
  el("tools").hidden = true;
  button("launch").disabled = button("restart").disabled = true;
  el("status").hidden = true;
  panel(true);
  toast(t("offline"));
}
async function loadScene() {
  const own = ++request;
  scene?.pause();
  available = false;
  current = undefined;
  changePhase("ready");
  el("stage").classList.remove("live");
  el("status").hidden = el("tools").hidden = el("retry").hidden = true;
  el("loading").hidden = false;
  button("launch").disabled = button("restart").disabled = true;
  try {
    const lib = await (viewer ??= import("./scene.js"));
    if (own !== request) return;
    scene ??= new lib.LabScene(el<HTMLCanvasElement>("view"), {
      info: drawInfo,
      phase: changePhase,
      fail: failed,
    });
    const initial = options();
    if (!(await scene.set(initial)) || own !== request) return;
    el("stage").classList.add("live");
    el("loading").hidden = true;
    el("status").hidden = !item.layout;
    el("tools").hidden = false;
    const latest = options();
    scene.update(latest);
    if (
      initial.tilt !== latest.tilt ||
      initial.speed !== latest.speed ||
      initial.aim !== latest.aim
    )
      scene.reset();
    button("launch").disabled = button("restart").disabled = false;
    available = true;
  } catch (error) {
    if (own === request) {
      console.warn("Spin Lab", error);
      viewer = undefined;
      failed();
    }
  }
}
function paint() {
  put("code", item.code);
  put(
    "kind",
    t(item.category) +
      (item.status === "announced" ? " · " + t("announced") : ""),
  );
  put("name", item.name);
  el("name").classList.toggle("long", item.name.length > 24);
  document.title = nameOf(item) + " · Spin Lab · 321GoShoot";
  el<HTMLImageElement>("poster").src = "./images/" + item.slug + ".webp";
  el("metrics").hidden = !item.layout;
  el("measure").hidden = !!item.layout;
  el("measure").replaceChildren(
    node("span", "≈ " + item.sizeMm.map(Math.round).join(" × ") + " mm"),
    node("span", f(item.triangles) + " " + t("tri")),
  );
  el("verification").replaceChildren();
  el("spec").replaceChildren();
  const fields = [
    [t("dim"), item.sizeMm.map(Math.round).join(" × ") + " mm"],
    [t("tri"), f(item.triangles)],
    [t("palette"), item.colors.join(" · ")],
  ];
  for (const [title, value] of fields) {
    const d = node("div");
    d.append(node("span", title), node("span", value));
    el("spec").append(d);
  }
  const list = el("format");
  list.replaceChildren();
  for (const [kind, file] of Object.entries(item.files)) {
    const a = node("a", "", "file");
    a.href = source(file)[0];
    a.title = "SHA-256 " + file.sha256;
    const label = kind === "court" ? "JSON" : kind.toUpperCase();
    a.append(
      node("b", label),
      node(
        "span",
        t(kind === "glb" ? "browser" : kind === "usdz" ? "apple" : "court"),
      ),
      node(
        "small",
        file.bytes > 1e5
          ? (file.bytes / 1e6).toFixed(2) + " MB"
          : Math.ceil(file.bytes / 1000) + " KB",
      ),
      node("span", "↓"),
    );
    a.onclick = (e) => {
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      void download(a, item, kind, file);
    };
    list.append(a);
  }
  link("refs").href = data.credit.source + "/equipment";
  el("quick").replaceChildren(
    ...data.assets.slice(0, 4).map((i) => {
      const a = anchor(i),
        caption = node("span", i.code);
      caption.append(node("b", i.name.replace(" Xtreme", "")));
      a.append(image(i), caption);
      return a;
    }),
  );
  configure();
}
function source(file: FileRecord) {
  return [
    "https://huggingface.co/datasets/Vincentso/beyblade-x-open-3d/resolve/" +
      data.revisions.huggingFace +
      "/" +
      file.path +
      "?download=true",
    "https://raw.githubusercontent.com/outsmartchad/beyblade-x-open-3d/" +
      data.revisions.github +
      "/" +
      file.path,
  ];
}
async function download(
  a: HTMLAnchorElement,
  which: Item,
  kind: string,
  file: FileRecord,
) {
  if (a.getAttribute("aria-busy") === "true") return;
  a.setAttribute("aria-busy", "true");
  put("verification", t("checking"));
  try {
    for (const url of source(file)) {
      try {
        const response = await fetch(url, {
          credentials: "omit",
          signal: AbortSignal.timeout(25000),
        });
        if (!response.ok) continue;
        const value = await response.arrayBuffer();
        if (value.byteLength !== file.bytes) continue;
        const hash = Array.from(
          new Uint8Array(await crypto.subtle.digest("SHA-256", value)),
          (v) => v.toString(16).padStart(2, "0"),
        ).join("");
        if (hash !== file.sha256) continue;
        const link = node("a");
        link.href = URL.createObjectURL(
          new Blob([value], { type: "application/octet-stream" }),
        );
        link.download =
          which.slug + (kind === "court" ? "-court.json" : "." + kind);
        document.body.append(link);
        link.click();
        link.remove();
        setTimeout(() => URL.revokeObjectURL(link.href), 60000);
        if (a.isConnected) put("verification", t("saved"));
        return;
      } catch {
        continue;
      }
    }
    if (a.isConnected) put("verification", t("fail"));
  } finally {
    a.removeAttribute("aria-busy");
  }
}

function filter() {
  const q = input("search").value;
  const list = findEquipment(data.assets, q, category) as Item[];
  for (const b of all("[data-category]"))
    press(b, b.dataset.category === category);
  const grid = el("collection");
  grid.replaceChildren(
    ...list.slice(0, shown).map((i) => {
      const a = anchor(i),
        art = node("span", "", "art");
      a.className = "tile";
      art.append(image(i));
      a.append(
        art,
        node("span", i.code + " · " + t(i.category), "meta"),
        node("b", i.name),
      );
      return a;
    }),
  );
  button("more").hidden = list.length <= shown;
  put(
    "result",
    list.length
      ? Math.min(shown, list.length) + " / " + list.length
      : t("empty"),
  );
  sync();
}
function localize(l: string) {
  setLocale(l);
  for (const a of all("[data-t]")) a.textContent = t(a.dataset.t!);
  for (const a of all("[data-label]")) {
    a.title = t(a.dataset.label!);
    a.setAttribute("aria-label", a.title);
  }
  for (const a of all("[data-lang]")) press(a, a.dataset.lang === lang);
  input("search").placeholder = t("search");
  for (const id of ["archive", "studio"]) link(id).search = "?lang=" + lang;
  el("filters").replaceChildren(
    ...["", ...categories].map((k) => {
      const b = node("button", t(k || "all"));
      b.dataset.category = k;
      b.append(node("small", String(data.counts[k || "total"])));
      b.onclick = () => {
        category = k;
        shown = 24;
        filter();
      };
      return b;
    }),
  );
  paint();
  filter();
  changePhase(phase);
}
function choose(newItem: Item) {
  item = newItem;
  aim = "";
  panel(!item.layout);
  paint();
  void loadScene();
}
function openAgent() {
  const opts = options();
  const top = Object.fromEntries(new URL(opts.tops[0].url).searchParams);
  const second = opts.tops[1]
    ? Object.fromEntries(new URL(opts.tops[1].url).searchParams)
    : undefined;
  const action = item.layout
    ? " Download the court JSON as well. Run simulate_spin with " +
      JSON.stringify({
        stadium: item.slug,
        combo: top,
        second,
        aim: opts.aim,
        launchRpm: opts.speed,
        tilt: opts.tilt,
        seconds: 4,
      }) +
      " and report estimated RPM, rail contacts and collisions."
    : "";
  put(
    "prompt",
    "Use the 321GoShoot MCP server to get_equipment for " +
      item.slug +
      ". Save its verified GLB with download_equipment." +
      action +
      " Include the CC BY 4.0 credit.",
  );
  scene?.pause();
  put("copy", t("copy"));
  dialog.showModal();
}
async function start() {
  const read = async (path: string) => {
    const response = await fetch(path);
    if (!response.ok) throw Error("Missing index");
    return response.json();
  };
  [data, tops] = await Promise.all([
    read("./gear.json"),
    read("./tops/index.json"),
  ]);
  for (const a of data.assets) assets.set(a.slug, a);
  for (const c of tops) {
    combos.set(c.id, c);
    for (const id of ["choice", "rival"])
      select(id).add(new Option(c.label, c.id));
  }
  for (const [id, key] of [
    ["choice", "top"],
    ["rival", "second"],
  ]) {
    const v = param.get(key);
    if (v && combos.has(v)) select(id).value = v;
    select(id).onchange = () => {
      configure();
      void loadScene();
    };
  }
  input("power").value = String(num("rpm", 4800, 1000, 14000));
  input("tilt").value = String(num("tilt", 3, -20, 20));
  for (const id of ["cover", "trail"]) {
    input(id).checked = param.get(id) !== "0";
    input(id).onchange = () => {
      configure();
      if (available) scene?.update(options());
    };
  }
  for (const id of ["power", "tilt"])
    input(id).oninput = () => {
      configure();
      if (available) {
        scene?.update(options());
        scene?.reset();
      }
    };
  if (["bank", "inside", "drop"].includes(param.get("aim") ?? ""))
    aim = param.get("aim")!;
  for (const b of all("[data-aim]"))
    b.onclick = () => {
      aim = b.dataset.aim!;
      configure();
      if (available) {
        scene?.update(options());
        scene?.reset();
      }
    };
  for (const b of all("[data-rate]"))
    b.onclick = () => {
      rate = Number(b.dataset.rate);
      configure();
      if (available) scene?.update(options());
    };
  for (const b of all("[data-lang]"))
    b.onclick = () => localize(b.dataset.lang!);
  for (const b of all("[data-agent]")) b.onclick = openAgent;
  const selected = param.get("model");
  item = assets.get(selected || "") ?? data.assets[0];
  localize(lang);
  panel(!item.layout || param.get("tab") === "files");
  void loadScene();
  if (selected && !assets.has(selected)) {
    input("search").value = selected;
    filter();
    el("library").scrollIntoView();
  }
  input("search").oninput = () => {
    shown = 24;
    filter();
  };
  button("more").onclick = () => {
    const n = shown;
    shown += 24;
    filter();
    all(".tile")[n]?.focus({ preventScroll: true });
  };
  for (const id of ["collection", "quick"])
    el(id).onclick = (e) => {
      const a = (e.target as Element).closest<HTMLAnchorElement>(
        "a[data-slug]",
      );
      if (!a || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      clearHash = true;
      choose(assets.get(a.dataset.slug!)!);
      el("name").focus({ preventScroll: true });
      window.scrollTo(0, 0);
    };
  button("simTab").onclick = () => panel(false);
  button("fileTab").onclick = () => panel(true);
  button("launch").onclick = () => {
    scene?.toggle();
    if (phase === "spinning" && el("stage").getBoundingClientRect().top < 0)
      el("stage").scrollIntoView({ block: "start" });
  };
  button("restart").onclick = () => scene?.reset();
  button("retry").onclick = () => {
    panel(!item.layout);
    void loadScene();
  };
  button("plus").onclick = () => scene?.zoom(1.22);
  button("minus").onclick = () => scene?.zoom(1 / 1.22);
  button("top").onclick = () => scene?.view("top");
  button("camera").onclick = () => scene?.view("angle");
  button("share").onclick = async () => {
    if (await copy(stateURL().toString())) toast(t("copied"));
  };
  button("copy").onclick = async () => {
    if (await copy(el("prompt").textContent!)) put("copy", t("copied"));
  };
  if (location.hash === "#library" || location.hash === "#method")
    el(location.hash.slice(1)).scrollIntoView();
}
start().catch((err) => {
  console.warn("Failed to load the catalog", err);
  el("loading").hidden = true;
  button("retry").hidden = false;
  button("retry").onclick = () => location.reload();
});
