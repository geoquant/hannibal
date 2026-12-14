import { mountain } from "./mountain.js";
const $ = (id) => document.getElementById(id),
  fmt = (n) => n.toLocaleString("en-US");
const map = $("map"),
  ctx = map.getContext("2d"),
  region = new Image();
const thresholds = [null, 50, 100, 150, 200];
let data,
  routes,
  vicinity,
  matches = [],
  selected,
  renderer,
  reveal = false,
  flat = false;
const active = (id) => $(id).getAttribute("aria-pressed") === "true";
const json = async (name) => {
  const response = await fetch("data/" + name + ".json");
  if (!response.ok) throw Error(name);
  return response.json();
};
const point = (p) => [
  (p[0] * 100 + routes.left - data.left) / 300,
  (data.top - routes.top + p[1] * 100) / 300,
];
const pos = (s) => [(s.x + 0.5) / 10, (s.y + 0.5) / 10];
function overview() {
  ctx.drawImage(region, 0, 0, map.width, map.height);
  ctx.fillStyle = "#07151639";
  ctx.fillRect(0, 0, map.width, map.height);
  if (reveal) {
    let closest = Infinity;
    for (const route of routes.routes) {
      ctx.beginPath();
      let prev;
      for (const p of route.path) {
        const [x, y] = point(p);
        ctx.lineTo(x, y);
        if (selected && prev) {
          const [u, v] = pos(selected),
            dx = x - prev[0],
            dy = y - prev[1];
          const t = Math.min(
            1,
            Math.max(0, ((u - prev[0]) * dx + (v - prev[1]) * dy) / (dx * dx + dy * dy || 1)),
          );
          closest = Math.min(closest, 0.3 * Math.hypot(u - prev[0] - dx * t, v - prev[1] - dy * t));
        }
        prev = [x, y];
      }
      ctx.lineWidth = 4.5;
      ctx.strokeStyle = "#cff8fa";
      ctx.stroke();
    }
    $("routeNote").textContent = selected
      ? `${closest.toFixed(1)} km to nearest model path · straight line, not trail distance`
      : "Pale lines show the model paths.";
  }
  $("routeNote").hidden = !reveal;
  for (const s of matches) {
    const [x, y] = pos(s);
    ctx.beginPath();
    ctx.arc(x, y, matches.length > 100 ? 3 : 8, 0, 2 * Math.PI);
    ctx.fillStyle = "#ffbd50";
    ctx.fill();
  }
  if (selected) {
    ctx.beginPath();
    ctx.arc(...pos(selected), 15, 0, 2 * Math.PI);
    ctx.lineWidth = 4;
    ctx.strokeStyle = "#fffce5";
    ctx.stroke();
  }
}
function display(site, animate = true) {
  selected = site;
  $("prev").disabled = $("next").disabled = matches.length < 2;
  const index = matches.indexOf(site);
  const details = site && vicinity.sites[site.id];
  $("tag").textContent = site
    ? `Patch ${String(site.id + 1).padStart(4, "0")}`
    : "No surviving patch";
  $("coords").textContent = site
    ? details
      ? `${details.lat.toFixed(3)}° N · ${details.lon.toFixed(3)}° E`
      : `${data.left + site.x * 30 + 15} E · ${data.top - site.y * 30 - 15} N · EPSG:3064`
    : "Try relaxing one assumption";
  $("step").textContent = site
    ? `${fmt(index + 1)} of ${fmt(matches.length)} · ${site.clear.length}/33 clear`
    : "No match";
  $("summary").textContent = site
    ? `${(site.cells * 0.09).toFixed(1)} ha  ·  ${fmt(site.alt)} m  ·  Water ${(site.water / 1000).toFixed(1)} km`
    : "No patch fits all filters";
  const subset = matches.filter((s) => s.clear.length).length;
  $("conclusion").textContent = site
    ? details
      ? `No sightline from this centre or any of ${details.tested} nearby positions. Did the army need a view from camp?`
      : `${fmt(subset)} of ${fmt(matches.length)} centres have a clear line to at least one point near Turin. These are terrain matches, not identified camps.`
    : "No patch meets these assumptions. That tests the filters, not whether the crossing happened.";
  overview();
  renderer?.fly(site, matches, animate);
}
function filter() {
  const ha = +$("area").value,
    saddle = thresholds[+$("relief").value];
  $("areaText").textContent = ha + " ha";
  $("area").setAttribute("aria-valuetext", ha + " hectares");
  $("people").textContent = `${fmt(ha * 1000)} people at 10 m² each, before animals or supplies.`;
  $("reliefText").textContent = saddle === null ? "Off" : `±${saddle} m`;
  $("relief").setAttribute("aria-valuetext", $("reliefText").textContent);
  matches = data.sites.filter(
    (s) =>
      s.cells * 900 >= ha * 10000 &&
      (saddle === null || (s.saddle !== null && s.saddle >= saddle)) &&
      (!$("water").checked || s.water <= 1000) &&
      (!$("view").checked || s.clear.length > 0),
  );
  $("count").textContent = fmt(matches.length);
  $("denom").textContent = "/ " + fmt(data.sites.length);
  display(matches.includes(selected) ? selected : matches[0]);
}
function fallback(message) {
  flat = true;
  renderer = null;
  $("viewport").classList.add("flat");
  $("hint").textContent = message;
  $("status").hidden = true;
  overview();
}
async function start() {
  region.src = "data/highlands.webp";
  const [screen, overlay, follow, readers] = await Promise.all([
    json("camps"),
    json("routes"),
    json("vicinity"),
    json("camp-readings"),
    region.decode(),
  ]);
  data = screen;
  routes = overlay;
  vicinity = follow;
  data.sites.forEach((s, i) => (s.id = i));
  const stats = data.stats;
  $("funnel").textContent =
    `We scanned ${fmt(stats.cells)} projected 30 m cells without the pass locations. ${fmt(stats.elevation)} lie between 1,600 and 3,200 m. ${fmt(stats.gentle)} also slope at most 10°. Removing modern built surfaces, permanent water, snow, ice and herbaceous wetlands leaves ${fmt(stats.eligible)}. Grouping edge neighbours and excluding patches smaller than 3 ha or touching the boundary leaves ${fmt(stats.retained)}.`;
  for (const r of readers) {
    const row = document.createElement("div");
    row.textContent = `Reader ${r.reader} · ${r.topic}: ${r.answer} · ${r.exact ? "exact" : "whitespace changed"}`;
    const q = document.createElement("q");
    q.textContent = r.quote;
    row.append(q);
    $("readings").append(row);
  }
  for (const id of ["area", "relief", "water", "view"]) $(id).oninput = filter;
  $("defaults").onclick = () => {
    $("area").value = 20;
    $("relief").value = 2;
    $("water").checked = $("view").checked = false;
    selected = undefined;
    filter();
  };
  for (const [id, delta] of [
    ["prev", -1],
    ["next", 1],
  ])
    $(id).onclick = () =>
      display(matches[(matches.indexOf(selected) + delta + matches.length) % matches.length]);
  $("reveal").onclick = () => {
    reveal = !reveal;
    renderer?.reveal(reveal, selected, matches);
    $("reveal").setAttribute("aria-pressed", reveal);
    $("reveal").textContent = reveal ? "Hide routes" : "Reveal routes";
    overview();
  };
  map.onclick = (e) => {
    if (!matches.length) return;
    const r = map.getBoundingClientRect();
    const scale = Math.min(r.width / map.width, r.height / map.height);
    const x = (e.clientX - r.left - r.width / 2) / scale + map.width / 2,
      y = (e.clientY - r.top - r.height / 2) / scale + map.height / 2;
    const d = (s) => Math.hypot(s.x / 10 - x, s.y / 10 - y);
    display(matches.reduce((a, b) => (d(a) < d(b) ? a : b)));
  };
  $("closer").onclick = () => renderer?.zoom(0.72);
  $("further").onclick = () => renderer?.zoom(1.38);
  $("north").onclick = () => renderer?.orbit(0, 2);
  $("reset").onclick = () => renderer?.reset(selected, matches);
  $("vertical").onclick = () => {
    const on = !active("vertical");
    $("vertical").setAttribute("aria-pressed", on);
    $("vertical").textContent = on ? "Height ×1.35" : "Height ×1";
    renderer?.vertical(on ? 1.35 : 1);
  };
  $("lines").onclick = () => {
    const on = !active("lines");
    $("lines").setAttribute("aria-pressed", on);
    renderer?.lines(on);
  };
  filter();
  $("terrain").addEventListener("webglcontextlost", () => fallback("Context lost · overview only"));
  try {
    renderer = await mountain(
      $("terrain"),
      selected ?? data.sites[0],
      matches,
      routes.routes.map((route) => route.path.map(point)),
    );
    renderer.reveal(reveal, selected, matches);
    renderer.lines(active("lines"));
    renderer.vertical(active("vertical") ? 1.35 : 1);
    if (!selected) renderer.fly(null, []);
    if (flat) return;
    $("status").hidden = true;
  } catch (error) {
    console.warn(error);
    fallback("WebGL unavailable · overview only");
  }
}
$("method").onclick = $("notes").onclick = () => $("evidence").showModal();
$("close").onclick = () => $("evidence").close();
start().catch((e) => {
  console.error(e);
  $("status").textContent = "Could not load terrain data. Start the atlas with python3 serve.py.";
});
