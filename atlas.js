const $ = (id) => document.getElementById(id);
const format = (n) => Math.round(n).toLocaleString("en-US");
const map = $("map"),
  slider = $("scrub"),
  plate = $("plate"),
  tilted = $("tilted");
const W = 2700,
  H = 1900;
const approaches = [
  "Grimone & Gap",
  "Grimone & Gap",
  "Grenoble & Aiton",
  "Grenoble & Aiton",
  "Grenoble & Gap",
  "Grenoble & Gap",
];
const passes = [
  "Montgenèvre",
  "Traversette",
  "Clapier",
  "Mont Cenis",
  "Montgenèvre",
  "Traversette",
];
let atlas,
  pilot,
  passages,
  readers,
  route,
  index = 1,
  cursor = 0,
  sample = 0;
let zoom = 1,
  cx = W / 2,
  cy = H / 2,
  scale = 1,
  inspecting = false,
  tilt = false,
  depths;
const clamp = (x, a, b) => Math.max(a, Math.min(x, b));
const metric = (value, title) => `<div class="num">${value}<span class="sub">${title}</span></div>`;
const maximum = (path) => path.reduce((high, p, i) => (p[3] > path[high][3] ? i : high), 0);
const routePoint = ({ easting, northing }) => [
  (easting - atlas.left) / 100,
  (atlas.top - northing) / 100,
];
const projectY = (x, y) =>
  tilt
    ? 180 +
      y * 0.84 -
      depths[(clamp(Math.round(y), 0, H - 1) * W + clamp(Math.round(x), 0, W - 1)) * 4] * 0.58
    : y;

// Orthographic oblique plate. Paint north to south so nearer ridges obscure distant slopes.
async function prepareRelief() {
  const depth = new Image();
  depth.src = "data/depth.png";
  await depth.decode();
  tilted.width = W;
  tilted.height = H;
  const ctx = tilted.getContext("2d", { willReadFrequently: true });
  ctx.filter = "blur(1.8px)";
  ctx.drawImage(depth, 0, 0);
  ctx.filter = "none";
  depths = ctx.getImageData(0, 0, W, H).data;
  ctx.drawImage(plate, 0, 0, W, H);
  const colors = ctx.getImageData(0, 0, W, H);
  const output = ctx.createImageData(W, H),
    out = new Uint32Array(output.data.buffer),
    src = new Uint32Array(colors.data.buffer);
  const line = new Int32Array(W);
  line.fill(-1);
  for (let y = 0; y < H; y++)
    for (let x = 0; x < W; x++) {
      const p = y * W + x,
        row = Math.round(180 + y * 0.84 - depths[4 * p] * 0.58);
      for (let r = y === 0 ? row : Math.min(line[x] + 1, row); r <= row; r++)
        out[r * W + x] = src[p];
      line[x] = row;
    }
  // The sides of the plate are a diagrammatic cutaway, not extrapolated heights.
  for (let x = 0; x < W; x++) for (let y = line[x] + 1; y < 1790; y++) out[y * W + x] = 0xff7a9087;
  ctx.putImageData(output, 0, 0);
}
function drawMap() {
  const w = map.clientWidth,
    h = map.clientHeight;
  if (!w || !route) return;
  scale = Math.min(w / (tilt ? W : 2640), h / (tilt ? H : 1720)) * zoom;
  const constrain = (center, span, size) =>
    span >= size ? size / 2 : clamp(center, span / 2, size - span / 2);
  cx = constrain(cx, w / scale, W);
  cy = constrain(cy, h / scale, H);
  const ox = w / 2 - cx * scale,
    oy = h / 2 - cy * scale;
  $("world").style.transform = `translate(${ox}px,${oy}px) scale(${scale})`;
  const xy = ([x, y]) => [+(ox + x * scale).toFixed(1), +(oy + projectY(x, y) * scale).toFixed(1)];
  const line = (path) => path.map(xy).join(" ");
  let svg = "";
  const small = w < 650;
  const label = (p, text, dx, dy, kind = "") => {
    const [x, y] = xy(p);
    return `<text text-anchor="${dx < 0 ? "end" : dx > 0 ? "start" : "middle"}" class="map-label ${kind}" x="${x + dx}" y="${y + dy}">${text}</text>`;
  };
  const dot = (p, r, fill, stroke, sw = 1.6) => {
    const [x, y] = xy(p);
    return `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${stroke}" stroke-width="${sw}"/>`;
  };
  const path = (points, color, width, dash = "none") =>
    `<polyline fill="none" stroke-linecap="round" stroke-linejoin="round" points="${points}" stroke="${color}" stroke-width="${width}" stroke-dasharray="${dash}"/>`;
  if (!small && !inspecting) {
    svg +=
      label([890, 465], "D A U P H I N É", 0, 0, "region") +
      label([2350, 1100], "P I E D M O N T", 0, 0, "region");
  }
  for (const other of atlas.routes)
    if (other !== route) {
      const points = line(other.path);
      svg += path(points, "#fff9e2a0", 3.7) + path(points, "#324c43", 1.8, "5 5");
    }
  const active = line(route.path);
  svg += path(active, "#fff6e1", small ? 4.5 : 6) + path(active, "#b42e0c", small ? 2.6 : 3.8);
  const selected = pilot.routes[index],
    peak = routePoint(selected.samples[0]);
  for (const [name, p] of Object.entries(atlas.nodes)) {
    if (inspecting || (name.startsWith("Col") && name !== "Col de Grimone")) continue;
    if (small && zoom < 1.6 && ["Susa", "Col de Grimone", "Aiton"].includes(name)) continue;
    if (zoom > 1.2 && Math.hypot(p[0] - peak[0], p[1] - peak[1]) * scale < 70) continue;
    const start = name.startsWith("Livron");
    svg += dot(p, start ? 5 : 3.4, "#fff9e8", "#1f332b");
    svg += label(
      p,
      start && small ? "Livron" : name,
      name === "Turin" ? -9 : start ? 0 : 6,
      start ? -13 : name === "Gap" || name === "Col de Grimone" ? 20 : -9,
    );
  }
  svg += dot(route.path.at(-1), 4.5, "#b42e0c", "#fff5df");
  if (zoom > 3)
    for (const s of selected.samples) svg += dot(routePoint(s), 3.5, "#fff5df", "#ac3415");
  const current = sample === null ? route.path[cursor] : routePoint(selected.samples[sample]);
  if (inspecting && sample !== null) {
    const s = selected.samples[sample];
    const targets = pilot.locations.map(([easting, northing]) => routePoint({ easting, northing }));
    const classification = (i) =>
      s.comparison.includes(i) ? "#ac2b0e" : s.clear.includes(i) ? "#935307" : "#24443c";
    for (const [i, p] of targets.entries())
      if (!s.clear.includes(i)) svg += path(line([current, p]), "#1f39366b", 0.85);
    for (const i of s.clear)
      svg += path(
        line([current, targets[i]]),
        classification(i),
        2.5,
        s.comparison.includes(i) ? "none" : "5 4",
      );
    for (const [i, p] of targets.entries())
      svg += dot(p, s.clear.includes(i) ? 5 : 3.5, classification(i), "#fff8df", 1.5);
  }
  if (!inspecting) svg += dot(peak, 5, "#b42e0c", "#fff5df");
  svg += label(peak, passes[index], -12, -14, "pass");
  svg += dot(current, 11, "#fffcdfb0", "#8f280e", 1.3) + dot(current, 6, "#a72a0e", "#fff8dc", 2.4);
  $("overlay").innerHTML = svg;
  const km = [1, 2, 5, 10, 20, 50, 100].find((k) => k * 10 * scale > 50) || 100;
  $("scale").style.width = `${km * 10 * scale}px`;
  $("scale").textContent = km + " km";
  $("home").disabled = zoom === 1 && !tilt;
  $("zoomIn").disabled = zoom >= 16;
  $("zoomOut").disabled = zoom <= 1;
}
function locate() {
  const [x, y] =
    sample === null ? route.path[cursor] : routePoint(pilot.routes[index].samples[sample]);
  cx = x;
  cy = projectY(x, y);
  drawMap();
}
function sightlines(active) {
  inspecting = active;
  map.classList.toggle("inspecting", active);
  $("sightlines").setAttribute("aria-pressed", active);
  $("sightlines").textContent = active ? "Return to the route" : "Map the 33 sightlines";
  $("legend").textContent = active
    ? "Red: both grids · dashed: first grid only"
    : "Model paths · not known tracks";
  if (active) {
    tilt = false;
    plate.hidden = false;
    tilted.hidden = true;
    $("tilt").setAttribute("aria-pressed", false);
    if (sample === null) return setSample(0);
    const [x, y] = routePoint(pilot.routes[index].samples[sample]);
    cx = (x + 2630) / 2;
    cy = (y + 880) / 2;
    const base = Math.min(map.clientWidth / 2640, map.clientHeight / 1720);
    zoom = Math.max(
      1,
      Math.min(map.clientWidth / (2820 - x), map.clientHeight / (Math.abs(y - 880) + 520)) / base,
    );
    drawMap();
  }
}
function reset() {
  sightlines(false);
  zoom = 1;
  cx = W / 2;
  cy = H / 2;
  drawMap();
}
function profile() {
  const p = route.path,
    km = sample === null ? p[cursor][2] : p[maximum(p)][2] + sample,
    elevation = sample === null ? p[cursor][3] : pilot.routes[index].samples[sample].height,
    total = p.at(-1)[2];
  const x = (d) => (1000 * d) / total,
    y = (h) => 88 - (82 * h) / 3100;
  const plot = $("plot").firstElementChild;
  plot.setAttribute("viewBox", "0 0 1000 90");
  const d = p.map(([, , dist, h]) => `${x(dist).toFixed(2)},${y(h).toFixed(2)}`).join(" ");
  plot.innerHTML = `<path d="M0 88 V${y(p[0][3])} L${d} V88Z" fill="#bdd0bd"/><polyline points="${d}" stroke="#254c41" stroke-width="1.3" fill="none" vector-effect="non-scaling-stroke"/><path d="M${x(km)} 4V88" stroke="#a1381b" stroke-width="1.6" vector-effect="non-scaling-stroke"/><circle cx="${x(km)}" cy="${y(elevation)}" r="5" stroke="#faf7ee" stroke-width="2" fill="#a1381b"/>`;
  slider.value = Math.round(km * 10);
  const position = `${km.toFixed(1)} km · ${format(elevation)} m`;
  $("position").textContent = position;
  slider.setAttribute("aria-valuetext", position + " elevation");
}
function setSample(k) {
  sample = k;
  $("expedition").href = `expedition.html?route=${index}&km=${k}`;
  const test = pilot.routes[index];
  const s = test.samples[k],
    p = route.path;
  const km = p[maximum(p)][2] + k;
  cursor = p.reduce(
    (best, v, i) => (Math.abs(v[2] - km) < Math.abs(p[best][2] - km) ? i : best),
    0,
  );
  $("steps")
    .querySelectorAll("button")
    .forEach((b, i) => b.setAttribute("aria-pressed", i === k));
  const overlap = s.comparison.filter((i) => s.clear.includes(i));
  const result = s.visible
    ? `${s.visible} lines clear the first grid, all across suspect dips. A second test with Copernicus terrain keeps ${overlap.length} of them.`
    : "Both models block all sampled views. That leaves nearby viewpoints and other parts of the plain untested.";
  $("results").innerHTML =
    `<strong>${overlap.length} / ${pilot.targets}</strong> clear in both models<div class="marks" aria-hidden="true">${pilot.locations.map((_, i) => `<i class="${overlap.includes(i) ? "clear" : s.clear.includes(i) ? "flag" : ""}"></i>`).join("")}</div><p>${result}</p>`;
  $("method").textContent =
    `The path reaches its highest sampled point ${Math.abs(test.offsetM).toLocaleString("en-US")} m ${test.offsetM < 0 ? "before" : "after"} the mapped pass node. ${pilot.method}`;
  profile();
  if (inspecting) sightlines(true);
  else if (zoom > 1) locate();
  else drawMap();
}
function choose(i) {
  sightlines(false);
  index = i;
  route = atlas.routes[i];
  $("route").value = i;
  const p = route.path;
  slider.max = Math.ceil(p.at(-1)[2] * 10);
  $("pass").textContent = passes[i];
  $("via").textContent = "via " + approaches[i];
  $("numbers").innerHTML =
    metric(format(p.at(-1)[2]) + " km", "Path length") +
    metric(format(p[maximum(p)][3]) + " m", "Model high");
  zoom = 1;
  setSample(0);
}
function show(tab) {
  for (const button of document.querySelectorAll("[data-tab]")) {
    const active = button.dataset.tab === tab;
    button.setAttribute("aria-pressed", active);
    $(button.dataset.tab).hidden = !active;
  }
  $("notes").scrollTop = 0;
  window.scrollTo(0, 0);
  drawMap();
}
function readEpisode(id) {
  const episode = passages.find((e) => e.id === id);
  $("episode").value = id;
  const question = document.createElement("p");
  question.textContent = episode.question;
  $("accounts").replaceChildren(question);
  for (const who of ["Polybius", "Livy"]) {
    const data = episode[who.toLowerCase()],
      article = document.createElement("article");
    article.innerHTML =
      '<h3></h3><blockquote></blockquote><a target="_blank" rel="noopener"></a><p></p>';
    article.firstChild.textContent = `${who} · ${data.ref}`;
    article.querySelector("blockquote").textContent = data.quote;
    const link = article.querySelector("a");
    link.href = data.url;
    link.textContent = `Source lines ${data.lines} ↗`;
    article.lastChild.textContent =
      "Translated by " + (who === "Livy" ? "D. Spillan and C. R. Edmonds" : "E. S. Shuckburgh");
    $("accounts").append(article);
  }
}
function readTrial(i) {
  const r = readers[i];
  $("readers")
    .querySelectorAll("button")
    .forEach((b, n) => b.setAttribute("aria-pressed", i === n));
  $("evidence").innerHTML = '<div class="label"></div>';
  $("evidence").firstChild.textContent =
    `${(r.ms / 1000).toFixed(1)} s · ${r.lengths.every((n) => n <= 220) ? "Format passed" : "Claim too long"}`;
  r.quotes.forEach(({ line, quote }, j) => {
    const block = document.createElement("blockquote");
    block.textContent = quote;
    const ref = document.createElement("p");
    ref.textContent = `${j ? "Viewpoint" : "Timing"} · ${r.author}, line ${line} · ${r.lengths[j]} characters in claim`;
    $("evidence").append(block, ref);
  });
}
async function start() {
  [atlas, pilot, passages, readers] = await Promise.all(
    ["routes", "visibility", "passages", "trial"].map(async (name) => {
      const res = await fetch(`data/${name}.json`);
      if (!res.ok) throw Error(name);
      return res.json();
    }),
  );
  await plate.decode();
  atlas.routes.forEach((_, i) =>
    $("route").add(new Option(`${passes[i]} via ${approaches[i]}`, i)),
  );
  passages.forEach((p, i) => $("episode").add(new Option(`${i + 1}. ${p.title}`, p.id)));
  for (let i = 0; i <= 5; i++) {
    const b = document.createElement("button");
    b.textContent = i ? `+${i}` : "High";
    b.setAttribute("aria-label", i ? `${i} km onward` : "Highest point");
    b.onclick = () => setSample(i);
    $("steps").append(b);
  }
  readers.forEach((r, i) => {
    const b = document.createElement("button");
    b.textContent = r.author + " · " + r.reader;
    b.onclick = () => readTrial(i);
    $("readers").append(b);
  });
  // Only exact source matches are exported to the public trial record (check.py).
  const exact = readers.flatMap((r) => r.quotes).length;
  const passed = readers.filter(
    (r) => r.quotes.length === 2 && r.lengths.every((n) => n <= 220),
  ).length;
  $("audit").innerHTML =
    metric(`${exact}/${2 * readers.length}`, "Exact quotes") +
    metric(`${passed}/${readers.length}`, "Format passed") +
    metric("39 s", "Trial");
  $("route").onchange = (e) => choose(+e.target.value);
  $("episode").onchange = (e) => readEpisode(e.target.value);
  document.querySelectorAll("[data-tab],[data-open]").forEach(
    (b) =>
      (b.onclick = () => {
        const tab = b.dataset.tab || b.dataset.open;
        if (b.dataset.open) readEpisode("view");
        show(tab);
        if (b.dataset.open) document.querySelector(`[data-tab="${tab}"]`).focus();
      }),
  );
  $("sightlines").onclick = () => {
    if (inspecting) reset();
    else sightlines(true);
    if (innerWidth <= 830) window.scrollTo(0, 0);
  };
  slider.oninput = () => {
    if (inspecting) reset();
    const km = +slider.value / 10;
    cursor = route.path.reduce(
      (best, v, i) => (Math.abs(v[2] - km) < Math.abs(route.path[best][2] - km) ? i : best),
      0,
    );
    const requested = slider.value;
    sample = null;
    profile();
    slider.value = requested;
    if (zoom > 1) locate();
    else drawMap();
  };
  $("focus").onclick = () => {
    sightlines(false);
    if (innerWidth <= 830) window.scrollTo(0, 0);
    if (sample === null) setSample(0);
    zoom = 9;
    locate();
  };
  $("zoomIn").onclick = () => {
    zoom = Math.min(16, zoom * 1.7);
    locate();
  };
  $("zoomOut").onclick = () => {
    zoom = Math.max(1, zoom / 1.7);
    drawMap();
  };
  $("home").onclick = () => {
    if (tilt) toggleTilt();
    reset();
  };
  async function toggleTilt() {
    if (inspecting) reset();
    if (!depths) await prepareRelief();
    tilt = !tilt;
    plate.hidden = tilt;
    tilted.hidden = !tilt;
    $("tilt").setAttribute("aria-pressed", tilt);
    if (zoom > 1) locate();
    else drawMap();
  }
  $("tilt").onclick = toggleTilt;
  let drag;
  map.onpointerdown = (e) => {
    if (e.target.closest("button,a")) return;
    map.setPointerCapture(e.pointerId);
    drag = [e.clientX, e.clientY, cx, cy];
  };
  map.onpointermove = (e) => {
    if (!drag) return;
    cx = drag[2] - (e.clientX - drag[0]) / scale;
    cy = drag[3] - (e.clientY - drag[1]) / scale;
    drawMap();
  };
  map.onlostpointercapture = () => {
    drag = null;
  };
  map.onpointerup = (e) => {
    if (!drag) return;
    const moved = Math.hypot(e.clientX - drag[0], e.clientY - drag[1]);
    drag = null;
    if (moved > 5) return;
    const rect = map.getBoundingClientRect(),
      px = cx + (e.clientX - rect.left - rect.width / 2) / scale,
      py = cy + (e.clientY - rect.top - rect.height / 2) / scale;
    let best = 13 / scale,
      pick = index;
    for (const i of [index, ...atlas.routes.keys()])
      for (const [x, y] of atlas.routes[i].path) {
        const d = Math.hypot(px - x, py - projectY(x, y));
        if (d < best) {
          best = d;
          pick = i;
        }
      }
    if (pick !== index) choose(pick);
  };
  const params = new URLSearchParams(location.search);
  const pathId = Number(params.get("route") ?? 1);
  const station = Number(params.get("km"));
  choose([0, 1, 2, 3, 4, 5].includes(pathId) ? pathId : 1);
  if ([1, 2, 3, 4, 5].includes(station)) setSample(station);
  readEpisode("view");
  readTrial(0);
  show("atlas");
  new ResizeObserver(drawMap).observe(map);
  $("loading").hidden = true;
}
start().catch((err) => {
  console.error(err);
  $("loading").textContent =
    "Could not load atlas data. Serve the repository over HTTP and reload.";
});
