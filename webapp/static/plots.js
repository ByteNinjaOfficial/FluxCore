"use strict";
// Drawing only: every function reads the data it is given and paints a canvas.

const INK = "#17222e", QUIET = "#566473", GRID = "#e1e6eb", BLUE = "#1f5fa8", ORANGE = "#c4501b";
const VIRIDIS = [[68, 1, 84], [59, 82, 139], [33, 145, 140], [94, 201, 98], [253, 231, 37]];
const BLUE_RED = [[5, 48, 97], [67, 147, 195], [247, 247, 247], [214, 96, 77], [103, 0, 31]];
const PRESSURE_LIMIT = 0.12;

function colour(map, fraction) {
  const at = Math.min(Math.max(fraction, 0), 1) * (map.length - 1);
  const i = Math.min(Math.floor(at), map.length - 2);
  return map[i].map((c, k) => c + (at - i) * (map[i + 1][k] - c));
}

// Match the canvas to its size on screen, so lines stay sharp.
function prepare(canvas, aspect) {
  const scale = window.devicePixelRatio || 1, w = canvas.clientWidth, h = Math.round(w * aspect);
  canvas.width = w * scale;
  canvas.height = h * scale;
  canvas.style.height = `${h}px`;
  const ctx = canvas.getContext("2d");
  ctx.scale(scale, scale);
  ctx.fillStyle = "#fff";
  ctx.fillRect(0, 0, w, h);
  ctx.font = "12px 'Segoe UI', system-ui, sans-serif";
  return { ctx, w, h };
}

// One pixel per cell, enlarged smoothly. Row 0 is the bottom of the box.
function paintCells(ctx, box, nx, ny, valueAt, map) {
  const small = document.createElement("canvas");
  small.width = nx;
  small.height = ny;
  const pixels = small.getContext("2d"), image = pixels.createImageData(nx, ny);
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const at = 4 * ((ny - 1 - j) * nx + i), rgb = colour(map, valueAt(j, i));
    image.data.set([...rgb, 255], at);
  }
  pixels.putImageData(image, 0, 0);
  ctx.imageSmoothingEnabled = true;
  ctx.drawImage(small, box.x, box.y, box.w, box.h);
}

function drawArrows(ctx, box, flow) {
  const gap = Math.max(1, Math.round(Math.max(flow.nx, flow.ny) / 18));
  const longest = 2.2 * gap * box.w / flow.nx;
  ctx.strokeStyle = "#fff";
  ctx.lineWidth = 1.2;
  ctx.beginPath();
  for (let j = gap >> 1; j < flow.ny; j += gap) for (let i = gap >> 1; i < flow.nx; i += gap) {
    const dx = flow.u[j][i] * longest, dy = -flow.v[j][i] * longest, size = Math.hypot(dx, dy);
    if (size < 1.5) continue;
    const x = box.x + (i + 0.5) / flow.nx * box.w, y = box.y + box.h - (j + 0.5) / flow.ny * box.h;
    const tipX = x + dx, tipY = y + dy, head = Math.min(4, size / 2), angle = Math.atan2(dy, dx);
    ctx.moveTo(x, y);
    ctx.lineTo(tipX, tipY);
    for (const turn of [2.6, -2.6]) {
      ctx.moveTo(tipX, tipY);
      ctx.lineTo(tipX + head * Math.cos(angle + turn), tipY + head * Math.sin(angle + turn));
    }
  }
  ctx.stroke();
}

// Contour line by marching over cells: join the points where the edges cross the level.
function drawContour(ctx, box, values, level) {
  const ny = values.length - 1, nx = values[0].length - 1;
  const X = i => box.x + i / nx * box.w, Y = j => box.y + box.h - j / ny * box.h;
  ctx.beginPath();
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const a = values[j][i], b = values[j][i + 1], c = values[j + 1][i + 1], d = values[j + 1][i];
    const points = [];
    const cross = (p, q) => (p - level) / (p - q);
    if (a > level !== b > level) points.push([X(i + cross(a, b)), Y(j)]);
    if (b > level !== c > level) points.push([X(i + 1), Y(j + cross(b, c))]);
    if (d > level !== c > level) points.push([X(i + cross(d, c)), Y(j + 1)]);
    if (a > level !== d > level) points.push([X(i), Y(j + cross(a, d))]);
    for (let k = 0; k + 1 < points.length; k += 2) {
      ctx.moveTo(...points[k]);
      ctx.lineTo(...points[k + 1]);
    }
  }
  ctx.stroke();
}

function drawStreamlines(ctx, box, psi) {
  let low = 0, high = 0;
  for (const row of psi) for (const value of row) { low = Math.min(low, value); high = Math.max(high, value); }
  const strongest = Math.max(-low, high);
  if (!strongest) return;
  // Even steps show the main vortices; the small levels reveal weak corner ones.
  const levels = [1e-5, 1e-4, 1e-3, 5e-3];
  for (let k = 1; k < 11; k++) levels.push(strongest * k / 11);
  ctx.lineWidth = 1.2;
  for (const level of levels) {
    ctx.strokeStyle = BLUE;
    if (-level > low) drawContour(ctx, box, psi, -level);
    ctx.strokeStyle = ORANGE;
    if (level < high) drawContour(ctx, box, psi, level);
  }
}

function drawScale(ctx, box, map, labels) {
  const y = box.y + box.h + 14;
  for (let k = 0; k < box.w; k++) {
    ctx.fillStyle = `rgb(${colour(map, k / box.w).join(",")})`;
    ctx.fillRect(box.x + k, y, 1.5, 10);
  }
  ctx.fillStyle = QUIET;
  labels.forEach((label, k) => {
    ctx.textAlign = ["left", "center", "right"][k];
    ctx.fillText(label, box.x + box.w * k / 2, y + 25);
  });
}

const FIELD_CAPTIONS = {
  speed: "Speed as a fraction of the reference speed, with flow direction.",
  pressure: "Relative pressure, p / (ρU²). Values beyond the scale are capped.",
  streamlines: "Blue turns clockwise, orange anticlockwise. Line spacing is uneven, to show weak vortices.",
};

function drawField(canvas, flow, view) {
  const margin = 8, footer = 46;
  const tall = flow.height / flow.width, width = canvas.clientWidth;
  const boxWidth = Math.min(width - 2 * margin, (width * 1.1) / tall);
  const { ctx } = prepare(canvas, (boxWidth * tall + margin + footer) / width);
  const box = { x: (width - boxWidth) / 2, y: margin, w: boxWidth, h: boxWidth * tall };
  if (view === "speed") {
    paintCells(ctx, box, flow.nx, flow.ny, (j, i) => Math.hypot(flow.u[j][i], flow.v[j][i]), VIRIDIS);
    drawArrows(ctx, box, flow);
    drawScale(ctx, box, VIRIDIS, ["0", "0.5", "1"]);
  } else if (view === "pressure") {
    paintCells(ctx, box, flow.nx, flow.ny, (j, i) => (flow.p[j][i] / PRESSURE_LIMIT + 1) / 2, BLUE_RED);
    drawScale(ctx, box, BLUE_RED, [`−${PRESSURE_LIMIT}`, "0", `${PRESSURE_LIMIT}`]);
  } else {
    drawStreamlines(ctx, box, flow.psi);
  }
  ctx.strokeStyle = INK;
  ctx.lineWidth = 1.5;
  ctx.strokeRect(box.x, box.y, box.w, box.h);
}

function niceTicks(low, high) {
  const rough = (high - low) / 5, power = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 5, 10].map(k => k * power).find(s => s >= rough);
  const ticks = [];
  for (let k = Math.ceil(low / step - 1e-9); k * step <= high + 1e-9 * step; k++) ticks.push(+(k * step).toPrecision(8));
  return ticks;
}

// series: [{x, y, colour, kind: "line" | "circle" | "cross", label}]
function drawChart(canvas, series, { xLabel, yLabel, logY = false }) {
  const { ctx, w, h } = prepare(canvas, 1);
  const legend = series.filter(s => s.label);
  const area = { x: 52, y: 10 + 18 * legend.length, r: w - 12, b: h - 40 };
  const all = key => series.flatMap(s => s[key]);
  const range = values => {
    const low = Math.min(...values), high = Math.max(...values), pad = (high - low || 1) * 0.04;
    return [low - pad, high + pad];
  };
  const toY = value => (logY ? Math.log10(value) : value);
  const [x0, x1] = range(all("x")), [y0, y1] = range(all("y").map(toY));
  const X = v => area.x + (v - x0) / (x1 - x0) * (area.r - area.x);
  const Y = v => area.b - (toY(v) - y0) / (y1 - y0) * (area.b - area.y);
  ctx.strokeStyle = GRID;
  ctx.fillStyle = QUIET;
  ctx.lineWidth = 1;
  ctx.textAlign = "center";
  for (const tick of niceTicks(x0, x1)) {
    ctx.strokeRect(X(tick), area.y, 0, area.b - area.y);
    ctx.fillText(String(tick).replace("-", "−"), X(tick), area.b + 16);
  }
  ctx.textAlign = "right";
  for (const tick of niceTicks(y0, y1)) {
    if (logY && !Number.isInteger(tick)) continue;
    const at = logY ? 10 ** tick : tick;
    ctx.strokeRect(area.x, Y(at), area.r - area.x, 0);
    ctx.fillText(logY ? `1e${tick}` : String(tick).replace("-", "−"), area.x - 6, Y(at) + 4);
  }
  ctx.fillStyle = INK;
  ctx.textAlign = "center";
  ctx.fillText(xLabel, (area.x + area.r) / 2, h - 6);
  ctx.save();
  ctx.translate(12, (area.y + area.b) / 2);
  ctx.rotate(-Math.PI / 2);
  ctx.fillText(yLabel, 0, 0);
  ctx.restore();
  const mark = (kind, x, y) => {
    ctx.beginPath();
    if (kind === "circle") ctx.arc(x, y, 3.5, 0, 2 * Math.PI);
    else { ctx.moveTo(x - 4, y - 4); ctx.lineTo(x + 4, y + 4); ctx.moveTo(x - 4, y + 4); ctx.lineTo(x + 4, y - 4); }
    ctx.stroke();
  };
  for (const s of series) {
    ctx.strokeStyle = s.colour;
    ctx.lineWidth = s.kind === "line" ? 2 : 1.4;
    if (s.kind === "line") {
      ctx.beginPath();
      s.x.forEach((x, k) => ctx.lineTo(X(x), Y(s.y[k])));
      ctx.stroke();
    } else s.x.forEach((x, k) => mark(s.kind, X(x), Y(s.y[k])));
  }
  ctx.textAlign = "left";
  legend.forEach((s, k) => {
    const y = 10 + 18 * k;
    ctx.strokeStyle = s.colour;
    ctx.lineWidth = s.kind === "line" ? 2 : 1.4;
    if (s.kind === "line") ctx.strokeRect(area.x, y, 18, 0);
    else mark(s.kind, area.x + 9, y);
    ctx.fillStyle = INK;
    ctx.fillText(s.label, area.x + 26, y + 4);
  });
}
