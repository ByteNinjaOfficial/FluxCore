"use strict";
// Connects the wind tunnel page to the solver.

const STANDARD = { shape: "circle", naca: "0012", angle: 0, reynolds: 100, cells: 24, duration: 60 };
const CASES = {
  cylinder: { name: "Vortex street", values: { duration: 80 }, icon: "M26 16A10 10 0 1 1 6 16A10 10 0 1 1 26 16z" },
  steady: { name: "Slow flow, Re 40", values: { reynolds: 40, duration: 30 }, icon: "M26 16A10 10 0 1 1 6 16A10 10 0 1 1 26 16z" },
  square: { name: "Square block", values: { shape: "square", duration: 80 }, icon: "M7 7h18v18H7z" },
  aerofoil: { name: "Aerofoil at 5°", values: { shape: "naca", angle: 5, reynolds: 500, cells: 48, duration: 15 }, icon: "M2 14C4 10 12 11 30 18C16 18 4 18 2 14z" },
  stall: { name: "Stalled aerofoil, 25°", values: { shape: "naca", angle: 25, reynolds: 500, cells: 48, duration: 30 }, icon: "M3 8C7 5 14 11 28 25C15 18 3 13 3 8z" },
};
const STATUS = { running: "Solving", finished: "Run finished", stopped: "Stopped early", unstable: "The solution became unstable" };
const SHAPE_NAMES = { circle: "Cylinder", square: "Square", ellipse: "Ellipse", custom: "Your shape" };
const QUANTITIES = { drag: ["drag", 3], lift: ["lift", 3], swing: ["lift swing", 3], strouhal: ["Strouhal number", 3] };
const POLL_MS = 400;
const TOP_SPEED = 1.5, PRESSURE_RANGE = 0.6, SPIN_RANGE = 4, LINES = 26;
const TEAL = "#0a666e";
const $ = id => document.getElementById(id);
const form = $("case-form");
const followReynolds = linkReynolds($("reynolds"), $("reynolds-slider"));
const markPreset = linkPresets($("cells"));
const units = new RealUnits($("real"), $("reynolds"), [["body-length", "Body length"]], speedBox($("real-speed"), () => units.changed()), () => describeUnits());
let report = null, outline = null;

const signed = (value, digits) => (Math.abs(value) < 0.5 * 10 ** -digits ? 0 : value).toFixed(digits).replace("-", "−");
const TUNNEL_VIEWS = {
  speed: {
    caption: "Speed as a multiple of the oncoming speed.", map: VIRIDIS, ends: ["0", `${TOP_SPEED}`],
    paint: (ctx, box, flow) => paintCells(ctx, box, flow, (j, i) => Math.hypot(flow.u[j][i], flow.v[j][i]) / TOP_SPEED, VIRIDIS),
  },
  pressure: {
    caption: "Pressure above or below the outlet, p / (ρU²). Red pushes, blue pulls. Values past the ends are capped.",
    pale: true, map: BLUE_RED, ends: [`−${PRESSURE_RANGE}`, `+${PRESSURE_RANGE}`],
    paint: (ctx, box, flow) => paintCells(ctx, box, flow, (j, i) => (flow.p[j][i] / PRESSURE_RANGE + 1) / 2, BLUE_RED),
  },
  vorticity: {
    caption: "How fast the air spins: red anticlockwise, blue clockwise. Values past the ends are capped.",
    pale: true, map: BLUE_RED, ends: [`−${SPIN_RANGE}`, `+${SPIN_RANGE}`],
    paint: (ctx, box, flow) => paintCells(ctx, box, flow, (j, i) => (flow.w[j][i] / SPIN_RANGE + 1) / 2, BLUE_RED),
  },
  streamlines: {
    caption: "Lines follow the flow at this moment. Where they crowd together, the air is faster.",
    paint: (ctx, box, flow) => {
      ctx.strokeStyle = CLOCKWISE;
      ctx.lineWidth = 1.3;
      for (let k = 0; k < LINES; k++) drawContour(ctx, box, flow.psi, flow.height * ((k + 0.5) / LINES - 0.5));
    },
  },
};

const stage = new Stage($("box"), $("field"), $("tracers"), at => {
  $("probe").textContent = at
    ? `x ${signed(at.x + stage.flow.x0, 2)}, y ${signed(at.y + stage.flow.y0, 2)}: speed ${Math.hypot(at.u, at.v).toFixed(2)}, u ${signed(at.u, 2)}, v ${signed(at.v, 2)}, pressure ${signed(at.p, 2)}${realProbe(at)}`
    : "Point at the flow to read its values.";
}, TUNNEL_VIEWS);
const forceChart = (name, label) => new LineChart($(`${name}-line`), $(`${name}-read`),
  { xLabel: "flow time", yLabel: label, read: (time, value) => `time ${time.toFixed(1)}, ${signed(value, 3)}` });
const charts = { drag: forceChart("drag", "drag"), lift: forceChart("lift", "lift") };
const replay = new Replay({ button: $("replay"), slider: $("moment"), output: $("moment-time") }, (flow, time) => {
  stage.show(flow || report.flow, null);
  $("status").textContent = flow ? `Replay at flow time ${time.toFixed(1)}` : STATUS[report.status];
}, { keys: ["u", "v", "p", "w", "psi"], even: true });
const pad = new Pad($("pad"), points => {
  outline = points;
  $("outline-message").textContent = `${points.length} points. The longest side counts as one body length.`;
  noteChanges();
});

// Longest side of an outline, the one that counts as the body length.
const longestSide = points => Math.max(...[0, 1].map(axis => Math.max(...points.map(p => p[axis])) - Math.min(...points.map(p => p[axis]))));

const outlineText = text => { $("outline-message").textContent = text; };
const cad = new CadImport({ panel: $("cut-part"), axis: $("cut-axis"), position: $("cut-position"), value: $("cut-value") }, {
  onBusy: outlineText,
  onProblem: outlineText,
  onOutline: (points, notes) => {
    pad.set(points);
    // CAD files carry real sizes, so the body length follows from the outline.
    const size = longestSide(points);
    $("body-length").value = plain(size);
    units.changed();
    outlineText(`Longest side ${plain(size)} mm, from the file. ${notes}`);
  },
});

function reshape(change) {
  if (!outline) return;
  const text = $("outline-message").textContent;
  pad.set(outline.map(change));
  outlineText(text);
}

function readCase() {
  const values = Object.fromEntries(new FormData(form));
  for (const name of ["angle", "reynolds", "cells", "duration"]) values[name] = values[name] === "" ? null : Number(values[name]);
  if (values.shape === "custom") values.outline = outline || [];
  return values;
}

const sameCase = (a, b) => Object.keys(STANDARD).every(name => a[name] === b[name] || (name === "naca" && a.shape !== "naca"));

function updateForm() {
  followReynolds();
  markPreset();
  units.follow();
  const now = readCase();
  $("naca-part").hidden = now.shape !== "naca";
  $("custom-part").hidden = now.shape !== "custom";
  if (now.shape === "custom") pad.draw();
  $("angle-value").textContent = `${signed(now.angle, 0)}°`;
  document.querySelectorAll("[data-case]").forEach(button => {
    button.setAttribute("aria-pressed", sameCase({ ...STANDARD, ...CASES[button.dataset.case].values }, now));
  });
}

function noteChanges() {
  updateForm();
  const now = readCase(), solved = report && report.case;
  const changed = solved && (!sameCase(solved, now) || (now.shape === "custom" && JSON.stringify(solved.outline) !== JSON.stringify(now.outline)));
  $("message").textContent = changed ? "Settings changed. Run to see the new flow." : "";
}

function fillForm(values) {
  for (const name of Object.keys(STANDARD)) form.elements[name].value = values[name];
  if (values.outline && values.outline.length) pad.set(values.outline);
  updateForm();
}

async function send(call, body) {
  const reply = await fetch(`/api/tunnel/${call}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const answer = await reply.json();
  if (!reply.ok) throw new Error(answer.error);
}

async function run() {
  $("message").textContent = "";
  if (form.elements.shape.value === "custom" && !outline) {
    $("message").textContent = "Draw a shape or load a file first.";
    return;
  }
  try {
    await send("start", readCase());
  } catch (error) {
    $("message").textContent = error.message;
  }
}

function publishedText({ published, summary, status, time, case: solved }) {
  if (!published) return "No published data is stored for this case. It exists for the cylinder at Re 20, 40 and 100, and NACA 0012 at 0° (Re 1000, 2000, 5000 and 10,000) or 10° (Re 1000).";
  const parts = Object.entries(published.values).map(([key, [low, high]]) => {
    const [name, digits] = QUANTITIES[key], range = low === high ? `${low}` : `${low} to ${high}`;
    const ours = summary && summary[key] !== null ? summary[key].toFixed(digits) : "none yet";
    return `${name} ${range} (here ${ours})`;
  });
  const early = status === "running" || time < solved.duration ? " Wait for the run to finish before comparing." : "";
  return `Published: ${parts.join(", ")}.${early} Source: ${published.source}.`;
}

// The same point in real units, for the flow that was solved.
function realProbe(at) {
  const scales = report && units.scales(report.case.reynolds);
  return scales ? ` (${withUnit(Math.hypot(at.u, at.v) * scales.speed, "m/s")}, ${withUnit(at.p * scales.pressure, "Pa")})` : "";
}

function describeUnits() {
  const scales = report && report.flow && units.scales(report.case.reynolds), summary = report && report.summary;
  const show = (id, value, unit) => { $(id).textContent = scales && value !== null ? withUnit(value, unit) : "–"; };
  show("r-speed", scales && scales.speed, "m/s");
  show("r-time", scales && report.time * scales.time, "s");
  show("r-drag", scales && summary ? summary.drag * scales.force : null, "N/m");
  show("r-lift", scales && summary ? summary.lift * scales.force : null, "N/m");
  if (summary && summary.strouhal === null) $("r-shedding").textContent = "none";
  else show("r-shedding", scales && summary ? summary.strouhal / scales.time : null, "Hz");
}

function describe() {
  const { status, flow, summary, case: solved } = report, name = solved.shape === "naca" ? `NACA ${solved.naca}` : SHAPE_NAMES[solved.shape];
  const left = report.seconds_left;
  $("status").textContent = status === "failed" ? `The run failed: ${report.message}`
    : status === "running" && left > 3 ? `Solving, about ${left < 90 ? `${Math.ceil(left / 5) * 5} seconds` : `${Math.round(left / 60)} minutes`} left` : STATUS[status];
  $("case-name").textContent = `${name} at ${signed(solved.angle, 0)}°, Re ${solved.reynolds}, ${solved.cells} cells`;
  $("run").textContent = status === "running" ? "Restart" : "Run";
  $("stop").disabled = status !== "running";
  $("warnings").replaceChildren(...(report.warnings || []).map(text => Object.assign(document.createElement("li"), { textContent: text })));
  if (!flow) return;
  const done = Math.min(100, 100 * report.time / solved.duration);
  $("settling").firstElementChild.style.width = `${done}%`;
  $("settling").setAttribute("aria-valuenow", Math.round(done));
  $("n-time").textContent = report.time.toFixed(1);
  const power = document.createElement("sup");
  power.textContent = report.divergence ? minus(Math.round(Math.log10(report.divergence))) : "";
  $("n-divergence").replaceChildren(report.divergence ? "about 10" : "0", power);
  if (summary) {
    $("n-drag").textContent = signed(summary.drag, 3);
    $("n-lift").textContent = signed(summary.lift, 3);
    $("n-swing").textContent = `±${summary.swing.toFixed(3)}`;
    $("n-strouhal").textContent = summary.strouhal === null ? "none" : summary.strouhal.toFixed(3);
  }
  describeUnits();
  $("benchmark").textContent = publishedText(report);
  $("save-forces").disabled = $("save-picture").disabled = false;
}

function drawCharts() {
  if (!report || !report.forces || report.forces.length < 3) return;
  const time = report.forces.map(row => row[0]);
  ["drag", "lift"].forEach((name, k) => charts[name].set([{ x: time, y: report.forces.map(row => row[k + 1]), colour: TEAL, kind: "line", main: true }]));
}

async function poll() {
  try {
    const next = await (await fetch(`/api/tunnel/state?seen=${report ? report.version : ""}`)).json();
    if (!next.unchanged && next.status !== "idle") {
      if (!report) fillForm(next.case);
      report = next;
      if (report.status === "running") replay.clear();
      describe();
      if (report.flow) { stage.show(report.flow, null); drawCharts(); }
      if (report.status !== "running") {
        const recording = await (await fetch("/api/tunnel/replay")).json();
        if (recording) replay.load(recording);
      }
    }
  } catch {
    $("status").textContent = "FluxCore is not running. Start it again, then reload this page.";
  }
  setTimeout(poll, POLL_MS);
}

function download(name, address) {
  Object.assign(document.createElement("a"), { href: address, download: name }).click();
}

const fileName = ending => `fluxcore_${report.case.shape}_re${report.case.reynolds}_${ending}`;

function chooseView(view) {
  document.querySelectorAll("[data-view]").forEach(b => b.setAttribute("aria-pressed", b.dataset.view === view));
  $("caption").textContent = TUNNEL_VIEWS[view].caption;
  drawScale($("scale-bar"), view, TUNNEL_VIEWS);
  stage.setView(view);
}

function setMotion(on) { $("motion").checked = on; stage.setMotion(on); }

function openCase(key) { fillForm({ ...STANDARD, ...CASES[key].values }); return run(); }

for (const [key, { name, icon }] of Object.entries(CASES)) {
  const button = document.createElement("button"), svg = document.createElementNS("http://www.w3.org/2000/svg", "svg"), path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  svg.setAttribute("viewBox", "0 0 32 32");
  svg.setAttribute("aria-hidden", "true");
  for (const [attribute, value] of Object.entries({ d: icon, fill: "#dbe9eb", stroke: "#51646c" })) path.setAttribute(attribute, value);
  svg.append(path);
  button.type = "button";
  button.dataset.case = key;
  button.append(svg, name);
  button.addEventListener("click", () => openCase(key));
  $("cases").append(button);
}
form.addEventListener("submit", event => { event.preventDefault(); run(); });
for (const input of form.elements) if (input.name) input.addEventListener("input", noteChanges);
$("stop").addEventListener("click", () => send("stop", {}).catch(error => { $("message").textContent = error.message; }));
document.querySelectorAll("[data-view]").forEach(button => button.addEventListener("click", () => chooseView(button.dataset.view)));
$("motion").addEventListener("change", event => setMotion(event.target.checked));
$("pad-turn").addEventListener("click", () => reshape(([x, y]) => [-y, x]));
$("pad-mirror").addEventListener("click", () => reshape(([x, y]) => [-x, y]));
$("pad-clear").addEventListener("click", () => { cad.hide(); outline = pad.outline = null; pad.draw(); $("outline-message").textContent = ""; });
$("outline-file").addEventListener("change", async event => {
  const file = event.target.files[0];
  if (!file) return;
  try {
    if (CAD_ENDINGS.test(file.name)) await cad.load(file);
    else { cad.hide(); pad.set(readOutline(await file.text())); }
  } catch (error) {
    $("outline-message").textContent = error.message;
  }
  event.target.value = "";
});
$("save-forces").addEventListener("click", () => {
  const rows = ["time,drag_coefficient,lift_coefficient", ...report.forces.map(row => row.join(","))];
  const address = URL.createObjectURL(new Blob([rows.join("\n") + "\n"], { type: "text/csv" }));
  download(fileName("forces.csv"), address);
  setTimeout(() => URL.revokeObjectURL(address), 1000);
});
$("save-picture").addEventListener("click", () => download(fileName(`${stage.view}.png`), stage.picture()));
window.addEventListener("resize", () => { stage.resize(); drawCharts(); pad.draw(); });
document.fonts.addEventListener("loadingdone", () => { drawScale($("scale-bar"), stage.view, TUNNEL_VIEWS); drawCharts(); });

// Even oncoming flow, shown before the first result.
function emptyTunnel() {
  const fill = value => [[value, value], [value, value]];
  return { nx: 2, ny: 2, width: 7.5, height: 3.2, x0: -1.75, y0: -1.6, u: fill(1), v: fill(0), p: fill(0), w: fill(0), psi: [[-1.6, -1.6], [1.6, 1.6]] };
}

async function begin() {
  updateForm();
  $("run").disabled = false; // off in the page until this script can handle it
  stage.show(emptyTunnel(), null);
  chooseView("speed");
  setMotion(!window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  // The docs link here with ?case=name. Otherwise show the last run, or start the first case.
  const asked = new URLSearchParams(location.search).get("case");
  if (Object.hasOwn(CASES, asked)) {
    history.replaceState(null, "", "/tunnel");
    await openCase(asked);
  } else {
    const state = await (await fetch("/api/tunnel/state")).json();
    if (state.status === "idle") await openCase("cylinder");
  }
  poll();
}
begin();
