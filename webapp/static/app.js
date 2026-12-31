"use strict";
// Connects the page to the solver: sends the case, asks for results, redraws.

const STANDARD = { reynolds: 100, cells: 32, width: 1, height: 1, top: 1, bottom: 0, left: 0, right: 0 };
const CASES = {
  standard: { name: "Standard cavity", values: {} },
  re400: { name: "Faster flow, Re 400", values: { reynolds: 400, cells: 64 } },
  opposite: { name: "Opposite walls", values: { bottom: -1 } },
  together: { name: "Walls moving together", values: { bottom: 1 } },
  tall: { name: "Tall box", values: { height: 2 } },
  spin: { name: "Four walls spinning", values: { bottom: -1, left: 1, right: -1 } },
  fast: { name: "Fast flow, Re 3200", values: { reynolds: 3200, cells: 64 } },
  coarse: { name: "Grid too coarse, Re 1000", values: { reynolds: 1000, cells: 16 } },
};
const STATUS = {
  running: "Solving", converged: "Steady flow reached", stopped: "Stopped before steady",
  unstable: "The solution became unstable", "not converged": "Step limit reached before steady",
};
const STEADY_EXPONENT = -6; // the solver stops when the change falls below 10^-6
const POLL_MS = 350;
const TEAL = "#0a666e", PIN = "#7b8d94", OWN = "#7a3b9a", SUSPECT = "#b4541a", INK = "#16262d";
const $ = id => document.getElementById(id);
const form = $("case-form");
const followReynolds = linkReynolds($("reynolds"), $("reynolds-slider"));
const markPreset = linkPresets($("cells"));
const walls = new WallInputs($("walls"), () => units.changed());
const units = new RealUnits($("real"), $("reynolds"), [["box-width", "Box width"], ["box-height", "Box height"]], walls, () => describeUnits());
let report = null, pinned = null;
const ownData = { u: null, v: null };

const signed = (value, digits) => (Math.abs(value) < 0.5 * 10 ** -digits ? 0 : value).toFixed(digits).replace("-", "−");
const stage = new Stage($("box"), $("field"), $("tracers"), at => {
  $("probe").textContent = at
    ? `x ${at.x.toFixed(2)}, y ${at.y.toFixed(2)}: speed ${Math.hypot(at.u, at.v).toFixed(3)}, u ${signed(at.u, 3)}, v ${signed(at.v, 3)}, pressure ${signed(at.p, 3)}${realProbe(at)}`
    : "Point at the flow to read its values.";
});

const charts = {
  u: new LineChart($("u-line"), $("u-read"), { xLabel: "u", yLabel: "y", along: "y", read: (u, y) => `y ${y.toFixed(2)}, u ${signed(u, 3)}` }),
  v: new LineChart($("v-line"), $("v-read"), { xLabel: "x", yLabel: "v", read: (x, v) => `x ${x.toFixed(2)}, v ${signed(v, 3)}` }),
  history: new LineChart($("history"), $("history-read"), { xLabel: "flow time", yLabel: "change", logY: true, read: (time, change) => `time ${time.toFixed(1)}, ${minus(change.toExponential(1))}` }),
};
const replay = new Replay({ button: $("replay"), slider: $("moment"), output: $("moment-time") }, (flow, time) => {
  stage.show(flow || report.flow, report.case);
  $("status").textContent = flow ? `Replay at flow time ${time.toFixed(1)}` : STATUS[report.status];
});

// The solver's case: the box is 1 wide, and the fastest wall has speed 1.
function readCase() {
  const number = id => ($(id).value === "" ? null : Number($(id).value));
  const width = number("box-width"), height = number("box-height");
  return { reynolds: number("reynolds"), cells: number("cells"), width: 1, height: width > 0 && height > 0 ? figures(height / width, 6) : null, ...walls.ratios() };
}

function updateForm() {
  followReynolds();
  markPreset();
  units.follow();
  const now = readCase();
  document.querySelectorAll("[data-case]").forEach(button => {
    const wanted = { ...STANDARD, ...CASES[button.dataset.case].values };
    button.setAttribute("aria-pressed", Object.keys(wanted).every(name => wanted[name] === now[name]));
  });
}

// Show a case in the form, keeping the box width and fluid that are there.
function fillForm(values) {
  $("reynolds").value = values.reynolds;
  $("cells").value = values.cells;
  $("box-height").value = plain($("box-width").value * values.height / values.width);
  const scales = units.scales(values.reynolds);
  walls.set(values, scales ? scales.speed : 1);
  updateForm();
}

function noteChanges() {
  updateForm();
  const now = readCase(), solved = report && report.case;
  const changed = solved && Object.keys(solved).some(name => solved[name] !== now[name]);
  $("message").textContent = changed ? "Settings changed. Run to see the new flow." : "";
}

async function send(path, body) {
  const reply = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const answer = await reply.json();
  if (!reply.ok) throw new Error(answer.error);
}

async function run() {
  $("message").textContent = "";
  try {
    await send("/api/start", readCase());
  } catch (error) {
    $("message").textContent = error.message;
  }
}

const caseLabel = c => `Re ${c.reynolds}, ${c.cells} cells`;

function profileSeries(component, flow) {
  const line = flow[`${component}_line`], found = flow.benchmark && flow.benchmark[component], own = ownData[component];
  const parts = [];
  if (pinned) parts.push({ ...pinned[component], colour: PIN, kind: "dashed", label: `Pinned: ${pinned.label}` });
  parts.push({ ...line, colour: TEAL, kind: "line", label: "This run", main: true });
  if (found) {
    const pick = suspect => found.position.map((p, k) => [p, found.value[k]]).filter((_, k) => found.suspect[k] === suspect);
    const add = (pairs, rest) => pairs.length && parts.push({ position: pairs.map(p => p[0]), value: pairs.map(p => p[1]), ...rest });
    add(pick(false), { colour: INK, kind: "circle", label: "Ghia et al. (1982)" });
    add(pick(true), { colour: SUSPECT, kind: "cross", label: "Suspected misprint" });
  }
  if (own) parts.push({ ...own, colour: OWN, kind: "cross", label: "Your data" });
  return parts;
}

function drawCharts() {
  if (!report || !report.flow) return;
  charts.u.set(profileSeries("u", report.flow).map(s => ({ ...s, x: s.value, y: s.position })));
  charts.v.set(profileSeries("v", report.flow).map(s => ({ ...s, x: s.position, y: s.value })));
  const history = report.history.filter(row => row[1] > 0);
  if (history.length > 1) {
    charts.history.set([{ x: history.map(r => r[0]), y: history.map(r => r[1]), colour: TEAL, kind: "line", main: true }]);
  }
}

function benchmarkText(status, flow) {
  if (!flow.benchmark) return "No published data for this case. It exists for the standard cavity at Re 100, 400, 1000, 3200 and 5000.";
  if (status !== "converged") return "The published points are for steady flow. Watch the curves move towards them.";
  const percent = c => (100 * flow.benchmark.errors[c].max).toFixed(1);
  const note = ["u", "v"].some(c => flow.benchmark[c].suspect.includes(true)) ? " One suspected misprint is left out." : "";
  return `Within ${percent("u")}% of the wall speed for u and ${percent("v")}% for v, compared with Ghia et al. (1982).${note}`;
}

// The same point in real units, for the flow that was solved.
function realProbe(at) {
  const scales = report && units.scales(report.case.reynolds);
  return scales ? ` (${withUnit(Math.hypot(at.u, at.v) * scales.speed, "m/s")}, ${withUnit(at.p * scales.pressure, "Pa")})` : "";
}

function describeUnits() {
  const scales = report && report.flow && units.scales(report.case.reynolds);
  for (const wall of WALLS) {
    const ratio = report ? report.case[wall] : 0;
    $(`${wall}-label`).textContent = ratio && scales ? `${plain(Math.abs(ratio) * scales.speed)} m/s` : ratio ? "moving" : "still";
    $(`${wall}-label`).classList.toggle("moving", Boolean(ratio));
  }
  $("r-speed").textContent = scales ? withUnit(scales.speed, "m/s") : "–";
  $("r-time").textContent = scales ? withUnit(report.time * scales.time, "s") : "–";
}

function describe() {
  const { status, flow, case: solved } = report;
  $("status").textContent = status === "failed" ? `The run failed: ${report.message}` : report.jumping ? "Finding the steady flow" : STATUS[status];
  $("case-name").textContent = `${caseLabel(solved)}, box 1 × ${figures(solved.height / solved.width)}`;
  $("run").textContent = status === "running" ? "Restart" : "Run";
  $("stop").disabled = status !== "running";
  $("warnings").replaceChildren(...(report.warnings || []).map(text => Object.assign(document.createElement("li"), { textContent: text })));
  if (!flow) return;
  const done = status === "converged" ? 100 : Math.min(99, Math.max(0, 100 * Math.log10(report.change) / STEADY_EXPONENT));
  $("settling").firstElementChild.style.width = `${done}%`;
  $("settling").setAttribute("aria-valuenow", Math.round(done));
  $("n-time").textContent = report.time.toFixed(1);
  describeUnits();
  $("n-step").textContent = report.step.toLocaleString("en");
  const power = document.createElement("sup");
  power.textContent = report.divergence ? minus(Math.round(Math.log10(report.divergence))) : "";
  $("n-divergence").replaceChildren(report.divergence ? "about 10" : "0", power);
  $("n-vortex").textContent = flow.vortex ? `${flow.vortex[0].toFixed(3)}, ${flow.vortex[1].toFixed(3)}` : "none";
  $("benchmark").textContent = benchmarkText(status, flow);
  for (const id of ["save-profiles", "save-picture", "pin"]) $(id).disabled = false;
}

async function poll() {
  try {
    const next = await (await fetch(`/api/state?seen=${report ? report.version : ""}`)).json();
    if (!next.unchanged && next.status !== "idle") {
      if (!report) fillForm(next.case);
      report = next;
      describe();
      if (report.status === "running") replay.clear();
      if (report.flow) { stage.show(report.flow, report.case); drawCharts(); }
      if (report.status !== "running") {
        const recording = await (await fetch("/api/replay")).json();
        if (recording) replay.load(recording);
      }
    }
  } catch {
    $("status").textContent = "FluxCore is not running. Start it again, then reload this page.";
  }
  setTimeout(poll, POLL_MS);
}

function download(name, address) {
  const link = document.createElement("a");
  link.href = address;
  link.download = name;
  link.click();
}

const fileName = ending => `fluxcore_re${report.case.reynolds}_n${report.case.cells}_${ending}`;

function saveProfiles() {
  const rows = ["line,position,velocity"];
  for (const c of ["u", "v"]) {
    const line = report.flow[`${c}_line`];
    line.position.forEach((p, k) => rows.push(`${c},${p},${line.value[k]}`));
  }
  const address = URL.createObjectURL(new Blob([rows.join("\n") + "\n"], { type: "text/csv" }));
  download(fileName("curves.csv"), address);
  setTimeout(() => URL.revokeObjectURL(address), 1000);
}

function parsePoints(text) {
  const points = text.trim().split(/\r?\n/).map(row => row.split(/[,;\t]/).slice(0, 2).map(cell => (cell.trim() === "" ? NaN : Number(cell))));
  if (points[0].some(Number.isNaN)) points.shift();
  if (!points.length || points.some(p => p.length < 2 || !p.every(Number.isFinite))) {
    throw new Error("This file could not be read. It needs two columns of numbers: position, velocity.");
  }
  return { position: points.map(p => p[0]), value: points.map(p => p[1]) };
}

function chooseView(view) {
  document.querySelectorAll("[data-view]").forEach(b => b.setAttribute("aria-pressed", b.dataset.view === view));
  $("caption").textContent = VIEWS[view].caption;
  drawScale($("scale-bar"), view);
  stage.setView(view);
}

function setMotion(on) {
  $("motion").checked = on;
  stage.setMotion(on);
}

// A small drawing of the box, with an arrow on each moving wall.
function caseIcon(values) {
  const { width, height, ...walls } = { ...STANDARD, ...values };
  const h = 20 * height / Math.max(width, height), w = 20 * width / Math.max(width, height), x = (32 - w) / 2, y = (32 - h) / 2;
  const make = (tag, attributes) => {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
    return node;
  };
  const svg = make("svg", { viewBox: "0 0 32 32", "aria-hidden": "true" });
  svg.append(make("rect", { x, y, width: w, height: h, fill: "#dbe9eb", stroke: "#51646c" }));
  const ends = { top: [x, y, x + w, y], bottom: [x, y + h, x + w, y + h], left: [x, y + h, x, y], right: [x + w, y + h, x + w, y] };
  for (const wall of WALLS) {
    if (!walls[wall]) continue;
    const [a, b, c, d] = walls[wall] > 0 ? ends[wall] : [...ends[wall].slice(2), ...ends[wall].slice(0, 2)];
    const angle = Math.atan2(d - b, c - a) * 180 / Math.PI;
    svg.append(make("line", { x1: a, y1: b, x2: c, y2: d, stroke: "#c47a08", "stroke-width": 2.5 }));
    svg.append(make("path", { d: "M0-4.5 6 0 0 4.5z", fill: "#c47a08", transform: `translate(${c - 0.5 * (c - a) / 20} ${d - 0.5 * (d - b) / 20}) rotate(${angle})` }));
  }
  return svg;
}

function openCase(key) {
  fillForm({ ...STANDARD, ...CASES[key].values });
  return run();
}

for (const [key, { name, values }] of Object.entries(CASES)) {
  const button = document.createElement("button");
  button.type = "button";
  button.dataset.case = key;
  button.append(caseIcon(values), name);
  button.addEventListener("click", () => openCase(key));
  $("cases").append(button);
}
form.addEventListener("submit", event => { event.preventDefault(); run(); });
for (const id of ["reynolds", "cells"]) $(id).addEventListener("input", noteChanges);
$("stop").addEventListener("click", () => send("/api/stop", {}).catch(error => { $("message").textContent = error.message; }));
document.querySelectorAll("[data-view]").forEach(button => button.addEventListener("click", () => chooseView(button.dataset.view)));
$("motion").addEventListener("change", event => setMotion(event.target.checked));
$("save-profiles").addEventListener("click", saveProfiles);
$("save-picture").addEventListener("click", () => download(fileName(`${stage.view}.png`), stage.picture()));
$("pin").addEventListener("click", () => {
  pinned = { u: report.flow.u_line, v: report.flow.v_line, label: caseLabel(report.case) };
  $("unpin").disabled = false;
  drawCharts();
});
$("unpin").addEventListener("click", () => { pinned = null; $("unpin").disabled = true; drawCharts(); });
$("own-file").addEventListener("change", async event => {
  const file = event.target.files[0];
  if (!file) return;
  try {
    const component = $("own-component").value;
    ownData[component] = parsePoints(await file.text());
    $("own-message").textContent = `${ownData[component].position.length} points added to the ${component} plot.`;
    $("own-clear").disabled = false;
    drawCharts();
  } catch (error) {
    $("own-message").textContent = error.message;
  }
  event.target.value = "";
});
$("own-clear").addEventListener("click", () => {
  ownData.u = ownData.v = null;
  $("own-message").textContent = "";
  $("own-clear").disabled = true;
  drawCharts();
});
window.addEventListener("resize", () => { stage.resize(); drawCharts(); });
document.fonts.addEventListener("loadingdone", () => { drawScale($("scale-bar"), stage.view); drawCharts(); });

async function begin() {
  fillForm(STANDARD);
  $("run").disabled = false; // off in the page until this script can handle it
  stage.show(flowAtRest(STANDARD), { ...STANDARD, top: 0 });
  chooseView("speed");
  setMotion(!window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  // The docs link here with ?case=name. Otherwise show the last run, or the standard case.
  const asked = new URLSearchParams(location.search).get("case");
  if (Object.hasOwn(CASES, asked)) {
    history.replaceState(null, "", "/");
    await openCase(asked);
  } else {
    const state = await (await fetch("/api/state")).json();
    if (state.status === "idle") await run();
  }
  poll();
}
begin();
