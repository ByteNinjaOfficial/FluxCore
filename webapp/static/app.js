"use strict";
// Connects the page to the solver: sends the case, polls for results, redraws.

const STANDARD = { reynolds: 100, cells: 32, width: 1, height: 1, top: 1, bottom: 0, left: 0, right: 0 };
const STATUS = {
  running: "Solving…", converged: "Converged: the flow is steady.", stopped: "Stopped before the flow was steady.",
  unstable: "The solution became unstable.", "not converged": "Reached the step limit before the flow was steady.",
};
const POLL_MS = 400;
const $ = id => document.getElementById(id);
const form = $("case-form");
let report = null, view = "speed", solvedCase = { ...STANDARD };
const ownData = { u: null, v: null };

const readCase = () => Object.fromEntries([...new FormData(form)].map(([name, value]) => [name, value === "" ? null : Number(value)]));

function fillForm(values) {
  for (const [name, value] of Object.entries(values)) form.elements[name].value = value;
}

async function send(path, body) {
  const reply = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const answer = await reply.json();
  if (!reply.ok) throw new Error(answer.error);
}

function profileSeries(component, flow) {
  const line = flow[`${component}_line`], found = flow.benchmark && flow.benchmark[component], own = ownData[component];
  const parts = [{ position: line.position, value: line.value, colour: BLUE, kind: "line", label: "FluxCore" }];
  if (found) {
    const pick = suspect => found.position.map((p, k) => [p, found.value[k]]).filter((_, k) => found.suspect[k] === suspect);
    const add = (pairs, rest) => pairs.length && parts.push({ position: pairs.map(p => p[0]), value: pairs.map(p => p[1]), ...rest });
    add(pick(false), { colour: INK, kind: "circle", label: "Ghia et al. (1982)" });
    add(pick(true), { colour: ORANGE, kind: "cross", label: "suspected misprint" });
  }
  if (own) parts.push({ ...own, colour: "#2b7a4b", kind: "cross", label: "your data" });
  return parts;
}

function draw() {
  $("field-caption").textContent = FIELD_CAPTIONS[view];
  if (!report || !report.flow) return;
  const { flow } = report;
  drawField($("field"), flow, view);
  drawChart($("u-line"), profileSeries("u", flow).map(s => ({ ...s, x: s.value, y: s.position })), { xLabel: "u", yLabel: "y" });
  drawChart($("v-line"), profileSeries("v", flow).map(s => ({ ...s, x: s.position, y: s.value })), { xLabel: "x", yLabel: "v" });
  const history = report.history.filter(row => row[1] > 0);
  if (history.length > 1) {
    drawChart($("history"), [{ x: history.map(r => r[0]), y: history.map(r => r[1]), colour: BLUE, kind: "line" }],
      { xLabel: "time", yLabel: "change", logY: true });
  }
}

function describe() {
  const { status, flow } = report;
  $("status").textContent = status === "failed" ? `The run failed: ${report.message}` : STATUS[status] || "";
  $("run").textContent = status === "running" ? "Restart" : "Run";
  $("stop").disabled = status !== "running";
  if (!flow) return;
  $("n-time").textContent = report.time.toFixed(1);
  $("n-step").textContent = report.step.toLocaleString("en");
  $("n-change").textContent = report.change.toExponential(1);
  $("n-divergence").textContent = report.divergence.toExponential(1);
  $("n-vortex").textContent = flow.vortex ? `x = ${flow.vortex[0].toFixed(3)}, y = ${flow.vortex[1].toFixed(3)}` : "none";
  $("save-profiles").disabled = $("save-picture").disabled = false;
  const percent = c => (100 * flow.benchmark.errors[c].max).toFixed(1);
  $("benchmark").textContent = !flow.benchmark
    ? "No benchmark for this case. Published data covers the standard cavity at Re = 100, 400 and 1000."
    : status !== "converged" ? "The benchmark points apply to the steady flow, so the lines will move towards them."
    : `Largest difference from Ghia et al.: ${percent("u")}% of the lid speed in u and ${percent("v")}% in v`
      + (flow.benchmark.v.suspect.includes(true) ? ", leaving out one suspected misprint." : ".");
}

async function poll() {
  try {
    const reply = await fetch("api/state");
    const next = await reply.json();
    if (next.status !== "idle") {
      const changed = !report || next.run !== report.run || next.step !== report.step || next.status !== report.status;
      report = next;
      if (changed) { describe(); draw(); }
    }
  } catch {
    $("status").textContent = "Lost contact with FluxCore. Start it again with: python -m webapp";
  }
  setTimeout(poll, POLL_MS);
}

function download(name, address) {
  const link = document.createElement("a");
  link.href = address;
  link.download = name;
  link.click();
}

const fileName = ending => `fluxcore_re${solvedCase.reynolds}_n${solvedCase.cells}_${ending}`;

function saveProfiles() {
  const rows = ["line,position,velocity"];
  for (const c of ["u", "v"]) {
    const line = report.flow[`${c}_line`];
    line.position.forEach((p, k) => rows.push(`${c},${p},${line.value[k]}`));
  }
  const address = URL.createObjectURL(new Blob([rows.join("\n") + "\n"], { type: "text/csv" }));
  download(fileName("profiles.csv"), address);
  setTimeout(() => URL.revokeObjectURL(address), 1000);
}

function parsePoints(text) {
  const points = text.trim().split(/\r?\n/).map(row => row.split(/[,;\t]/).slice(0, 2).map(cell => cell.trim() === "" ? NaN : Number(cell)));
  if (points.length && points[0].some(Number.isNaN)) points.shift();
  if (!points.length || points.some(p => p.length < 2 || !p.every(Number.isFinite))) {
    throw new Error("This file could not be read. It needs two columns of numbers: position, velocity.");
  }
  return { position: points.map(p => p[0]), value: points.map(p => p[1]) };
}

form.addEventListener("submit", async event => {
  event.preventDefault();
  $("error").textContent = "";
  const values = readCase();
  try {
    await send("api/start", values);
    solvedCase = values;
  } catch (error) {
    $("error").textContent = error.message;
  }
});
$("stop").addEventListener("click", () => send("api/stop", {}).catch(error => { $("error").textContent = error.message; }));
$("reset").addEventListener("click", () => fillForm(STANDARD));
document.querySelectorAll("[data-reynolds]").forEach(button =>
  button.addEventListener("click", () => fillForm({ reynolds: button.dataset.reynolds })));
document.querySelectorAll("[data-view]").forEach(button => button.addEventListener("click", () => {
  view = button.dataset.view;
  document.querySelectorAll("[data-view]").forEach(b => b.setAttribute("aria-pressed", b === button));
  draw();
}));
$("save-profiles").addEventListener("click", saveProfiles);
$("save-picture").addEventListener("click", () => download(fileName(`${view}.png`), $("field").toDataURL()));
$("own-file").addEventListener("change", async event => {
  const file = event.target.files[0];
  if (!file) return;
  try {
    const component = $("own-component").value;
    ownData[component] = parsePoints(await file.text());
    $("own-message").textContent = `Showing ${ownData[component].position.length} points on the ${component} plot.`;
    draw();
  } catch (error) {
    $("own-message").textContent = error.message;
  }
  event.target.value = "";
});
$("own-clear").addEventListener("click", () => {
  ownData.u = ownData.v = null;
  $("own-message").textContent = "";
  draw();
});
window.addEventListener("resize", draw);
draw();
poll();
