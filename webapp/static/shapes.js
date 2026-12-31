"use strict";
// Getting an outline from the user: a drawing pad and a file reader.

const PAD_POINTS = 160; // a drawn outline is thinned to this many points
const PAD_SMOOTHING = 3;

// Two numbers a row, split by spaces, commas, semicolons or tabs. Titles are skipped.
function readOutline(text) {
  const rows = text.trim().split(/\r?\n/).map(row => row.trim()).filter(Boolean).map(row => row.split(/[\s,;]+/).map(Number));
  const start = rows.findIndex(row => row.length >= 2 && row.slice(0, 2).every(Number.isFinite));
  const points = start < 0 ? [] : rows.slice(start).map(row => row.slice(0, 2));
  if (points.length < 3 || points.some(p => p.length < 2 || !p.every(Number.isFinite))) {
    throw new Error("This file could not be read. It needs two columns of numbers, x and y, in order around the edge.");
  }
  return points;
}

// Points at equal steps along a drawn line, with the hand's shake averaged out.
function tidyDrawing(points) {
  const closed = [...points, points[0]], along = [0];
  for (let k = 1; k < closed.length; k++) along.push(along[k - 1] + Math.hypot(closed[k][0] - closed[k - 1][0], closed[k][1] - closed[k - 1][1]));
  let k = 1;
  const even = Array.from({ length: PAD_POINTS }, (_, n) => {
    const place = n / PAD_POINTS * along.at(-1);
    while (along[k] < place) k++;
    const part = (place - along[k - 1]) / (along[k] - along[k - 1] || 1);
    return closed[k].map((c, axis) => closed[k - 1][axis] + part * (c - closed[k - 1][axis]));
  });
  return even.map((_, n) => [0, 1].map(axis => {
    let sum = 0;
    for (let s = -PAD_SMOOTHING; s <= PAD_SMOOTHING; s++) sum += even[(n + s + PAD_POINTS) % PAD_POINTS][axis];
    return sum / (2 * PAD_SMOOTHING + 1);
  }));
}

class Pad {
  // onChange(points) receives the outline with y pointing up, or null when cleared.
  constructor(canvas, onChange) {
    Object.assign(this, { canvas, onChange, outline: null, line: null });
    const at = event => [event.offsetX, event.offsetY];
    canvas.addEventListener("pointerdown", event => { canvas.setPointerCapture(event.pointerId); this.line = [at(event)]; this.draw(); });
    canvas.addEventListener("pointermove", event => { if (this.line) { this.line.push(at(event)); this.draw(); } });
    canvas.addEventListener("pointerup", () => this.finish());
    canvas.addEventListener("pointercancel", () => { this.line = null; this.draw(); });
  }

  finish() {
    const line = this.line;
    this.line = null;
    if (line && line.length > 5) this.set(tidyDrawing(line).map(([x, y]) => [x, -y]));
    else this.draw();
  }

  set(outline) { this.outline = outline; this.draw(); this.onChange(outline); }

  draw() {
    const { canvas } = this, w = canvas.clientWidth, h = canvas.clientHeight, ratio = window.devicePixelRatio || 1;
    if (!w) return;
    canvas.width = w * ratio;
    canvas.height = h * ratio;
    const ctx = canvas.getContext("2d");
    ctx.scale(ratio, ratio);
    let points = this.line;
    if (!points && this.outline) {
      // Fit the finished outline to the pad.
      const range = axis => [Math.min(...this.outline.map(p => p[axis])), Math.max(...this.outline.map(p => p[axis]))];
      const [x0, x1] = range(0), [y0, y1] = range(1), size = Math.min(0.85 * w / (x1 - x0 || 1), 0.85 * h / (y1 - y0 || 1));
      points = this.outline.map(([x, y]) => [w / 2 + (x - (x0 + x1) / 2) * size, h / 2 - (y - (y0 + y1) / 2) * size]);
    }
    if (!points) return;
    ctx.beginPath();
    points.forEach(p => ctx.lineTo(...p));
    if (!this.line) { ctx.closePath(); ctx.fillStyle = "#dbe9eb"; ctx.fill(); }
    ctx.strokeStyle = "#0a666e";
    ctx.lineWidth = 2;
    ctx.stroke();
  }
}
