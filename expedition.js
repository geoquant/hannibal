const $ = (id) => document.getElementById(id);
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const lens = $("lens"),
  look = $("look"),
  stage = $("stage"),
  pass = $("passChoice");
let approach = 1,
  station = 0,
  target = 4,
  record,
  pilot,
  pan = 0,
  pitch = 0,
  scale = 1,
  generation = 0;
const state = $("sceneState");
async function json(name) {
  const res = await fetch("data/" + name + ".json");
  if (!res.ok) throw Error("Missing " + name);
  return res.json();
}
function button(parent, text, description, click) {
  const b = document.createElement("button");
  b.textContent = text;
  b.setAttribute("aria-label", description);
  b.onclick = click;
  parent.append(b);
  return b;
}
function render() {
  if (!record) return;
  const w = look.clientWidth,
    h = look.clientHeight;
  scale = Math.max(w / 106, h / 50) * (lens.getAttribute("aria-pressed") === "true" ? 2 : 1);
  const half = w / (2 * scale),
    vh = h / (2 * scale);
  pan = clamp(pan, -90 + half, 90 - half);
  pitch = clamp(pitch, -50 + vh, 40 - vh);
  stage.style.width = `${180 * scale}px`;
  stage.style.height = `${90 * scale}px`;
  stage.style.transform = `translate(${w / 2 - (90 + pan) * scale}px,${h / 2 - (40 - pitch) * scale}px)`;
  const view = record.centre + pan;
  const tick = w < 600 ? 10 : 5;
  $("bearing").replaceChildren();
  for (let a = Math.ceil((view - half) / tick) * tick; a <= view + half; a += tick) {
    const s = document.createElement("span");
    s.style.left = `${w / 2 + (a - view) * scale}px`;
    s.textContent = ((a + 360) % 360) + "°";
    $("bearing").append(s);
  }
}
function recenter() {
  if (!record) return;
  pan = record.targets[target].bearing - record.centre;
  pitch = record.targets[target].angle + 2;
  render();
}
function profile(r) {
  const high = Math.max(record.eye, ...r.section.map((v) => v[1])) + 100,
    low = Math.min(0, ...r.section.map((v) => v[1])) - 35;
  const point = (x, z) => `${x * 1000},${158 - (148 * (z - low)) / (high - low)}`;
  const line = r.section.map((v) => point(...v)).join(" ");
  const sight = point(0, record.eye) + " " + point(1, r.section.at(-1)[1]);
  const cut = $("cut");
  cut.setAttribute("viewBox", "0 0 1000 165");
  cut.setAttribute("preserveAspectRatio", "none");
  cut.innerHTML = `<polygon points="0,158 ${line} 1000,158" fill="#b6ccbb"/><polyline points="${line}" stroke="#305f4e" stroke-width="1.6" vector-effect="non-scaling-stroke" fill="none"/><polyline points="${sight}" stroke="#ae3419" stroke-width="2" vector-effect="non-scaling-stroke"/>`;
  const obstruction =
    r.obstruction < 1
      ? "less than a metre"
      : Math.round(r.obstruction).toLocaleString("en-US") + " m";
  $("explain").textContent = r.clear
    ? "The red line clears every sampled terrain point. This is a possible sightline to a single point, not proof of an open view across the plain."
    : `The highest obstruction rises ${obstruction} above the red sightline. ` +
      (r.obstruction < 1
        ? "This difference is too small to trust at this terrain resolution."
        : "The marker shows where to look, not a visible landmark.");
}
function select(i) {
  target = i;
  const r = record.targets[i];
  for (const [j, b] of Array.from($("targets").children).entries())
    b.setAttribute("aria-pressed", i === j);
  $("pins").replaceChildren();
  record.targets.forEach((t, n) => {
    const dot = document.createElement("div");
    dot.className = "pin" + (t.clear ? " clear" : "") + (n === i ? " selected" : "");
    dot.style.left = `${(90 + t.bearing - record.centre) / 1.8}%`;
    dot.style.top = `${(40 - t.angle) / 0.9}%`;
    if (n === i) {
      const label = document.createElement("span");
      label.textContent = `Point ${i + 1} · ${r.clear ? "Clear" : "Blocked"}`;
      dot.append(label);
    }
    $("pins").append(dot);
  });
  $("target").textContent = `Point ${i + 1} · Po plain`;
  $("verdict").textContent = r.clear ? "Clear" : "Blocked";
  $("sectionMeta").textContent =
    `${r.km.toFixed(1)} km away · Grid bearing ${r.bearing.toFixed(1)}°`;
  profile(r);
  recenter();
}
function populate() {
  const slot = +pass.value;
  const name = pass.selectedOptions[0].textContent;
  $("title").textContent = name;
  const h = pilot.routes[slot].samples[station].comparisonHeight;
  const diff = h - pilot.routes[slot].samples[0].comparisonHeight;
  $("drop").textContent = station
    ? `${Math.abs(Math.round(diff))} m ${diff < 0 ? "lower" : "higher"}`
    : "Start";
  $("altitude").textContent =
    `${Math.round(h).toLocaleString("en-US")} m · ${station ? `+${station} km onward` : "Model high point"}`;
  const count = record.targets.filter((t) => t.clear).length;
  $("finding").textContent =
    `${count} of 33 ground points clear the modern terrain from here. Choose a numbered point near Turin to inspect the line of sight.`;
  $("targets").replaceChildren();
  record.targets.forEach((t, n) => {
    const [x, y] = pilot.locations[n];
    const b = button($("targets"), n + 1, `Point ${n + 1}, ${t.clear ? "clear" : "blocked"}`, () =>
      select(n),
    );
    b.style.gridColumn = 1 + (x - 381000) / 5000;
    b.style.gridRow = 1 + (5007000 - y) / 5000;
    b.className = t.clear ? "clear" : "";
  });
  document
    .querySelectorAll(".stations button")
    .forEach((b, n) => b.setAttribute("aria-pressed", station === n));
  select(target);
  stage.hidden = false;
  state.hidden = true;
  if (approach % 4 !== slot) approach = slot;
  $("back").href = `./?route=${approach}&km=${station}`;
  history.replaceState(null, "", `?route=${approach}&km=${station}${location.hash}`);
}
async function move(next) {
  const id = ++generation,
    path = `views/${pass.value}-${next}`;
  state.hidden = false;
  state.textContent = "Loading view…";
  look.setAttribute("aria-busy", "true");
  try {
    const frame = new Image();
    frame.src = `data/${path}.webp`;
    frame.id = "scene";
    frame.alt = "Terrain illustration looking toward the Po plain";
    frame.draggable = false;
    const [data] = await Promise.all([json(path), frame.decode()]);
    if (id !== generation) return;
    $("scene").replaceWith(frame);
    station = next;
    record = data;
    populate();
  } catch (err) {
    if (id !== generation) return;
    console.error(err);
    stage.hidden = true;
    state.textContent = "This view could not load. Choose another station or reload.";
  } finally {
    if (id === generation) look.setAttribute("aria-busy", "false");
  }
}
function audit(offsets, reviews) {
  const offset = (v, dir) => (v ? `${Math.abs(v)} m ${dir[v > 0 ? 1 : 0]}` : "");
  offsets.forEach((cell) => {
    const title =
      [offset(cell.east, ["west", "east"]), offset(cell.north, ["south", "north"])]
        .filter(Boolean)
        .join(", ") || "Model high point";
    const b = button(
      $("offsets"),
      cell.clear.length,
      `${title}: ${cell.clear.length} clear`,
      () => {
        for (const item of $("offsets").children) item.setAttribute("aria-pressed", item === b);
        $("shift").textContent =
          `${title} · ${cell.clear.length}/33 clear` +
          (cell.clear.length ? ` (points ${cell.clear.map((x) => x + 1).join(", ")})` : "") +
          ". This grid tests nearby positions, not a walking path.";
      },
    );
    b.style.setProperty("--tone", cell.clear.length * 0.09);
    if (!cell.east && !cell.north) b.click();
  });
  reviews.forEach((review, i) => {
    const el = document.createElement("details");
    const heading = document.createElement("summary");
    heading.textContent = [
      "Viewpoint vs pass",
      "Shared routes",
      "Samples vs the whole plain",
      "Independence of the grids",
    ][i];
    el.append(heading);
    const note = (t) => {
      const p = document.createElement("p");
      p.textContent = t;
      el.append(p);
    };
    note("Evidence: " + review.excerpt);
    note("Question: " + review.question);
    review.readers.forEach(({ ms, quote }, j) =>
      note(
        `Reader ${"AB"[j]} · ${(ms / 1000).toFixed(1)} s · ${review.excerpt.includes(quote) ? "From evidence" : "From question"}: “${quote}”`,
      ),
    );
    $("reviews").append(el);
  });
}
async function start() {
  const q = new URLSearchParams(location.search);
  const route = Number(q.get("route") ?? 1),
    initial = Number(q.get("km") ?? 0);
  approach = [0, 1, 2, 3, 4, 5].includes(route) ? route : 1;
  pass.value = String(approach % 4);
  const [p, offsets, reviews] = await Promise.all(["visibility", "offsets", "review"].map(json));
  pilot = p;
  for (let i = 0; i <= 5; i++)
    button(
      document.querySelector(".stations"),
      i ? `+${i} km` : "High",
      i ? `${i} km onward` : "Highest point",
      () => move(i),
    );
  pass.onchange = () => move(0);
  $("reset").onclick = recenter;
  for (const id of ["lens", "labels"])
    $(id).onclick = () => {
      const active = $(id).getAttribute("aria-pressed") !== "true";
      $(id).setAttribute("aria-pressed", active);
      if (id === "labels") $("pins").hidden = !active;
      else render();
    };
  let drag;
  look.onpointerdown = (e) => {
    if (e.target.closest("button")) return;
    look.setPointerCapture(e.pointerId);
    drag = [e.clientX, e.clientY, pan, pitch];
  };
  look.onpointermove = (e) => {
    if (!drag) return;
    pan = drag[2] - (e.clientX - drag[0]) / scale;
    pitch = drag[3] + (e.clientY - drag[1]) / scale;
    render();
  };
  look.onlostpointercapture = () => (drag = null);
  look.onkeydown = (e) => {
    const change = { ArrowRight: [5, 0], ArrowLeft: [-5, 0], ArrowUp: [0, 5], ArrowDown: [0, -5] }[
      e.key
    ];
    if (!change) return;
    e.preventDefault();
    pan += change[0];
    pitch += change[1];
    render();
  };
  new ResizeObserver(render).observe(look);
  audit(offsets, reviews);
  await move([0, 1, 2, 3, 4, 5].includes(initial) ? initial : 0);
}
start().catch((error) => {
  console.error(error);
  state.textContent = "Unable to load the expedition data.";
});
