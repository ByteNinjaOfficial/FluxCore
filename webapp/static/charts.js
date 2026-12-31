"use strict";
// Line charts with a readout under the pointer. The data is read, never changed.

const CHART = { ink: "#16262d", quiet: "#51646c", grid: "#dfe6e8", size: 13, height: 0.5, legendRow: 18 };
const DASHES = { line: [], dashed: [6, 4] };
const minus = value => String(value).replace("-", "−");
const chartFont = size => `500 ${size}px Barlow, sans-serif`;

function niceTicks(low, high, most) {
  const rough = (high - low) / most, power = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 5, 10].map(k => k * power).find(s => s >= rough);
  const ticks = [];
  for (let k = Math.ceil(low / step - 1e-9); k * step <= high + 1e-9 * step; k++) ticks.push(+(k * step).toPrecision(8));
  return ticks;
}

function drawMarker(ctx, kind, x, y) {
  ctx.beginPath();
  if (kind === "circle") ctx.arc(x, y, 3.4, 0, 2 * Math.PI);
  else { ctx.moveTo(x - 4, y - 4); ctx.lineTo(x + 4, y + 4); ctx.moveTo(x - 4, y + 4); ctx.lineTo(x + 4, y - 4); }
  ctx.stroke();
}

class LineChart {
  // along: the axis the pointer is followed on. read(x, y): text for the readout.
  constructor(canvas, readout, { xLabel, yLabel, along = "x", logY = false, read }) {
    Object.assign(this, { canvas, readout, xLabel, yLabel, along, logY, read, series: null, pointed: null });
    canvas.addEventListener("pointermove", event => this.point(event));
    canvas.addEventListener("pointerdown", event => this.point(event));
    canvas.addEventListener("pointerleave", () => { this.pointed = null; this.readout.textContent = ""; this.draw(); });
  }

  // series: [{x, y, colour, kind: "line" | "dashed" | "circle" | "cross", label, main}]
  set(series) { this.series = series; this.pointed = null; this.readout.textContent = ""; this.draw(); }

  point(event) {
    const main = this.series && this.series.find(s => s.main);
    if (!main) return;
    const place = this.along === "x" ? event.offsetX : event.offsetY, values = main[this.along];
    const at = this.along === "x" ? this.X : this.Y;
    let best = 0;
    values.forEach((value, k) => { if (Math.abs(at(value) - place) < Math.abs(at(values[best]) - place)) best = k; });
    this.pointed = { x: main.x[best], y: main.y[best] };
    this.readout.textContent = this.read(this.pointed.x, this.pointed.y);
    this.draw();
  }

  draw() {
    if (!this.series) return;
    const { canvas, series, logY } = this, legend = series.filter(s => s.label);
    const w = canvas.clientWidth, h = Math.round(w * CHART.height) + 30 + CHART.legendRow * legend.length;
    const ratio = window.devicePixelRatio || 1;
    canvas.width = Math.round(w * ratio);
    canvas.height = Math.round(h * ratio);
    canvas.style.height = `${h}px`;
    const ctx = canvas.getContext("2d");
    ctx.scale(ratio, ratio);
    ctx.font = chartFont(CHART.size);
    const area = { x: 48, y: 12 + CHART.legendRow * legend.length, r: w - 12, b: h - 38 };
    const range = values => {
      const low = Math.min(...values), high = Math.max(...values), pad = (high - low || 1) * 0.06;
      return [low - pad, high + pad];
    };
    const toY = value => (logY ? Math.log10(value) : value);
    const [x0, x1] = range(series.flatMap(s => s.x)), [y0, y1] = range(series.flatMap(s => s.y).map(toY));
    const X = this.X = v => area.x + (v - x0) / (x1 - x0) * (area.r - area.x);
    const Y = this.Y = v => area.b - (toY(v) - y0) / (y1 - y0) * (area.b - area.y);
    const rule = (a, b, c, d) => { ctx.beginPath(); ctx.moveTo(a, b); ctx.lineTo(c, d); ctx.stroke(); };
    ctx.strokeStyle = CHART.grid;
    ctx.fillStyle = CHART.quiet;
    ctx.textAlign = "center";
    for (const tick of niceTicks(x0, x1, 5)) { rule(X(tick), area.y, X(tick), area.b); ctx.fillText(minus(tick), X(tick), area.b + 16); }
    ctx.textAlign = "right";
    for (const tick of niceTicks(y0, y1, 6)) {
      if (logY && !Number.isInteger(tick)) continue;
      const y = Y(logY ? 10 ** tick : tick);
      rule(area.x, y, area.r, y);
      if (logY) this.drawPower(ctx, tick, area.x - 7, y + 5);
      else ctx.fillText(minus(tick), area.x - 7, y + 4);
    }
    ctx.fillStyle = CHART.ink;
    ctx.textAlign = "center";
    ctx.fillText(this.xLabel, (area.x + area.r) / 2, h - 6);
    ctx.save();
    ctx.translate(11, (area.y + area.b) / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText(this.yLabel, 0, 0);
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
      const y = 10 + CHART.legendRow * k;
      style(s);
      if (s.kind in DASHES) rule(area.x, y, area.x + 20, y);
      else drawMarker(ctx, s.kind, area.x + 10, y);
      ctx.fillText(s.label, area.x + 28, y + 4);
    });
    ctx.setLineDash([]);
    if (this.pointed) this.drawPointed(ctx, area);
  }

  // 10 with a raised exponent, ending at x.
  drawPower(ctx, exponent, x, y) {
    ctx.font = chartFont(CHART.size - 3);
    const raised = minus(exponent), width = ctx.measureText(raised).width;
    ctx.fillText(raised, x, y - 5);
    ctx.font = chartFont(CHART.size);
    ctx.fillText("10", x - width - 1, y);
  }

  drawPointed(ctx, area) {
    const x = this.X(this.pointed.x), y = this.Y(this.pointed.y);
    ctx.strokeStyle = CHART.quiet;
    ctx.lineWidth = 1;
    ctx.beginPath();
    if (this.along === "x") { ctx.moveTo(x, area.y); ctx.lineTo(x, area.b); } else { ctx.moveTo(area.x, y); ctx.lineTo(area.r, y); }
    ctx.stroke();
    ctx.fillStyle = "#0a666e";
    ctx.beginPath();
    ctx.arc(x, y, 5, 0, 2 * Math.PI);
    ctx.fill();
  }
}
