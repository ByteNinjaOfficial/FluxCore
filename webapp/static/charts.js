"use strict";
// Line charts. Drawing only: the data is read, never changed.

const CHART = { ink: "#16262d", quiet: "#51646c", grid: "#dfe6e8", font: "13px Bahnschrift, 'Segoe UI', sans-serif" };

function niceTicks(low, high) {
  const rough = (high - low) / 5, power = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 5, 10].map(k => k * power).find(s => s >= rough);
  const ticks = [];
  for (let k = Math.ceil(low / step - 1e-9); k * step <= high + 1e-9 * step; k++) ticks.push(+(k * step).toPrecision(8));
  return ticks;
}

const powerOfTen = n => `10${[...String(n)].map(c => (c === "-" ? "⁻" : "⁰¹²³⁴⁵⁶⁷⁸⁹"[c])).join("")}`;

const DASHES = { line: [], dashed: [6, 4] };

function drawMarker(ctx, kind, x, y) {
  ctx.beginPath();
  if (kind === "circle") ctx.arc(x, y, 3.6, 0, 2 * Math.PI);
  else { ctx.moveTo(x - 4, y - 4); ctx.lineTo(x + 4, y + 4); ctx.moveTo(x - 4, y + 4); ctx.lineTo(x + 4, y - 4); }
  ctx.stroke();
}

// series: [{x, y, colour, kind: "line" | "dashed" | "circle" | "cross", label}]
function drawChart(canvas, series, { xLabel, yLabel, logY = false }) {
  const legend = series.filter(s => s.label), w = canvas.clientWidth, h = Math.round(w * 0.68) + 19 * legend.length;
  const ratio = window.devicePixelRatio || 1;
  canvas.width = Math.round(w * ratio);
  canvas.height = Math.round(h * ratio);
  canvas.style.height = `${h}px`;
  const ctx = canvas.getContext("2d");
  ctx.scale(ratio, ratio);
  ctx.font = CHART.font;
  const area = { x: 50, y: 14 + 19 * legend.length, r: w - 14, b: h - 42 };
  const range = values => {
    const low = Math.min(...values), high = Math.max(...values), pad = (high - low || 1) * 0.05;
    return [low - pad, high + pad];
  };
  const toY = value => (logY ? Math.log10(value) : value), minus = value => String(value).replace("-", "−");
  const [x0, x1] = range(series.flatMap(s => s.x)), [y0, y1] = range(series.flatMap(s => s.y).map(toY));
  const X = v => area.x + (v - x0) / (x1 - x0) * (area.r - area.x);
  const Y = v => area.b - (toY(v) - y0) / (y1 - y0) * (area.b - area.y);
  const rule = (...ends) => { ctx.beginPath(); ctx.moveTo(ends[0], ends[1]); ctx.lineTo(ends[2], ends[3]); ctx.stroke(); };
  ctx.strokeStyle = CHART.grid;
  ctx.fillStyle = CHART.quiet;
  ctx.textAlign = "center";
  for (const tick of niceTicks(x0, x1)) { rule(X(tick), area.y, X(tick), area.b); ctx.fillText(minus(tick), X(tick), area.b + 17); }
  ctx.textAlign = "right";
  for (const tick of niceTicks(y0, y1)) {
    if (logY && !Number.isInteger(tick)) continue;
    const y = Y(logY ? 10 ** tick : tick);
    rule(area.x, y, area.r, y);
    ctx.fillText(logY ? `${powerOfTen(tick)}` : minus(tick), area.x - 7, y + 4);
  }
  ctx.fillStyle = CHART.ink;
  ctx.textAlign = "center";
  ctx.fillText(xLabel, (area.x + area.r) / 2, h - 8);
  ctx.save();
  ctx.translate(12, (area.y + area.b) / 2);
  ctx.rotate(-Math.PI / 2);
  ctx.fillText(yLabel, 0, 0);
  ctx.restore();
  const style = s => { ctx.strokeStyle = s.colour; ctx.lineWidth = s.kind in DASHES ? 2 : 1.5; ctx.setLineDash(DASHES[s.kind] || []); };
  for (const s of series) {
    style(s);
    if (s.kind in DASHES) {
      ctx.beginPath();
      s.x.forEach((x, k) => ctx.lineTo(X(x), Y(s.y[k])));
      ctx.stroke();
    } else s.x.forEach((x, k) => drawMarker(ctx, s.kind, X(x), Y(s.y[k])));
  }
  ctx.textAlign = "left";
  legend.forEach((s, k) => {
    const y = 14 + 19 * k;
    style(s);
    if (s.kind in DASHES) rule(area.x, y, area.x + 20, y);
    else drawMarker(ctx, s.kind, area.x + 10, y);
    ctx.fillText(s.label, area.x + 28, y + 4);
  });
  ctx.setLineDash([]);
}
