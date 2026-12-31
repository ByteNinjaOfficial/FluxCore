"use strict";
// The flow picture: colours, contours, arrows, walls and moving tracer particles.
// It only reads the flow it is given.

const VIRIDIS = [[68, 1, 84], [59, 82, 139], [33, 145, 140], [94, 201, 98], [253, 231, 37]];
const BLUE_RED = [[24, 78, 140], [110, 168, 208], [240, 242, 242], [226, 140, 104], [158, 42, 36]];
const PRESSURE_LIMIT = 0.12;
const WALL_BAND = 14; // drawn thickness of the walls, in pixels
const TALLEST = 620, SHORTEST = 300; // limits for the height of the flow picture, in pixels
const OTHER_CONTENT = 400; // height the page needs above and below the picture
const PARTICLES = 700;
const SECONDS_PER_UNIT_TIME = 1.6; // how long one unit of flow time lasts on screen
const CLOCKWISE = "#8fd6db", ANTICLOCKWISE = "#f4ae78", STILL_WALL = "#7f9aa2", MOVING_WALL = "#f2a93b";

function colour(map, fraction) {
  const at = Math.min(Math.max(fraction, 0), 1) * (map.length - 1);
  const i = Math.min(Math.floor(at), map.length - 2);
  return map[i].map((c, k) => c + (at - i) * (map[i + 1][k] - c));
}

function sizeCanvas(canvas, w, h) {
  const ratio = window.devicePixelRatio || 1;
  canvas.width = Math.round(w * ratio);
  canvas.height = Math.round(h * ratio);
  canvas.style.width = `${w}px`;
  canvas.style.height = `${h}px`;
  const ctx = canvas.getContext("2d");
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
  return ctx;
}

// One pixel per cell, enlarged smoothly. Row 0 is the bottom of the box.
function paintCells(ctx, box, flow, valueAt, map) {
  const small = document.createElement("canvas");
  small.width = flow.nx;
  small.height = flow.ny;
  const pixels = small.getContext("2d"), image = pixels.createImageData(flow.nx, flow.ny);
  for (let j = 0; j < flow.ny; j++) for (let i = 0; i < flow.nx; i++) {
    image.data.set([...colour(map, valueAt(j, i)), 255], 4 * ((flow.ny - 1 - j) * flow.nx + i));
  }
  pixels.putImageData(image, 0, 0);
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = "high";
  ctx.drawImage(small, box.x, box.y, box.w, box.h);
}

function drawArrows(ctx, box, flow, ink) {
  const gap = Math.max(1, Math.round(Math.max(flow.nx, flow.ny) / 18));
  const longest = 2.2 * gap * box.w / flow.nx;
  ctx.strokeStyle = ink;
  ctx.lineWidth = 1.2;
  ctx.beginPath();
  for (let j = gap >> 1; j < flow.ny; j += gap) for (let i = gap >> 1; i < flow.nx; i += gap) {
    const dx = flow.u[j][i] * longest, dy = -flow.v[j][i] * longest, size = Math.hypot(dx, dy);
    if (size < 1.5) continue;
    const x = box.x + (i + 0.5) / flow.nx * box.w, y = box.y + box.h - (j + 0.5) / flow.ny * box.h;
    const head = Math.min(4, size / 2), angle = Math.atan2(dy, dx);
    ctx.moveTo(x, y);
    ctx.lineTo(x + dx, y + dy);
    for (const turn of [2.6, -2.6]) {
      ctx.moveTo(x + dx, y + dy);
      ctx.lineTo(x + dx + head * Math.cos(angle + turn), y + dy + head * Math.sin(angle + turn));
    }
  }
  ctx.stroke();
}

// Contour line by marching over cells: join the points where the edges cross the level.
function drawContour(ctx, box, values, level) {
  const ny = values.length - 1, nx = values[0].length - 1;
  const X = i => box.x + i / nx * box.w, Y = j => box.y + box.h - j / ny * box.h;
  const cross = (p, q) => (p - level) / (p - q);
  ctx.beginPath();
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const a = values[j][i], b = values[j][i + 1], c = values[j + 1][i + 1], d = values[j + 1][i];
    const points = [];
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
  const levels = [1e-5, 1e-4, 1e-3, 5e-3, ...Array.from({ length: 10 }, (_, k) => strongest * (k + 1) / 11)];
  ctx.lineWidth = 1.3;
  for (const level of levels) {
    ctx.strokeStyle = CLOCKWISE;
    if (-level > low) drawContour(ctx, box, psi, -level);
    ctx.strokeStyle = ANTICLOCKWISE;
    if (level < high) drawContour(ctx, box, psi, level);
  }
}

const VIEWS = {
  speed: {
    caption: "Speed as a fraction of the reference speed.",
    map: VIRIDIS, ends: ["0", "1"],
    paint: (ctx, box, flow) => paintCells(ctx, box, flow, (j, i) => Math.hypot(flow.u[j][i], flow.v[j][i]), VIRIDIS),
  },
  pressure: {
    caption: "Relative pressure, p / (ρU²). Values past the ends of the scale are capped.",
    pale: true, map: BLUE_RED, ends: [`−${PRESSURE_LIMIT}`, `+${PRESSURE_LIMIT}`],
    paint: (ctx, box, flow) => paintCells(ctx, box, flow, (j, i) => (flow.p[j][i] / PRESSURE_LIMIT + 1) / 2, BLUE_RED),
  },
  streamlines: {
    caption: "Blue lines turn clockwise, orange lines anticlockwise. Lines are unevenly spaced so that weak vortices show.",
    paint: (ctx, box, flow) => drawStreamlines(ctx, box, flow.psi),
  },
};

// Straight ticks on still walls; amber dashes that travel along moving walls.
function drawWalls(ctx, box, speeds, seconds) {
  const { x, y, w, h } = box, band = WALL_BAND;
  const walls = [
    [speeds.top, x, y - band / 2, x + w, y - band / 2], [speeds.bottom, x, y + h + band / 2, x + w, y + h + band / 2],
    [speeds.left, x - band / 2, y + h, x - band / 2, y], [speeds.right, x + w + band / 2, y + h, x + w + band / 2, y]];
  for (const [speed, ...line] of walls) {
    ctx.beginPath();
    ctx.moveTo(line[0], line[1]);
    ctx.lineTo(line[2], line[3]);
    ctx.lineWidth = speed ? 6 : 4;
    ctx.strokeStyle = speed ? MOVING_WALL : STILL_WALL;
    ctx.setLineDash(speed ? [18, 8] : []);
    ctx.lineDashOffset = speed ? -(seconds * speed * w / SECONDS_PER_UNIT_TIME) % 26 : 0;
    ctx.stroke();
  }
  ctx.setLineDash([]);
}

// A solid body: flow.outline holds its points, measured from flow.x0 and flow.y0.
function drawBody(ctx, box, flow) {
  if (!flow.outline) return;
  ctx.beginPath();
  for (const [x, y] of flow.outline) {
    ctx.lineTo(box.x + (x - flow.x0) / flow.width * box.w, box.y + box.h - (y - flow.y0) / flow.height * box.h);
  }
  ctx.closePath();
  ctx.fillStyle = "#e4f1f2";
  ctx.fill();
  ctx.strokeStyle = "#12303a";
  ctx.lineWidth = 1.5;
  ctx.stroke();
}

class Stage {
  // views: the ways to paint a flow. The wall speeds may be null when there are no walls.
  constructor(holder, field, tracers, onProbe, views = VIEWS) {
    Object.assign(this, { holder, field, tracers, onProbe, views, flow: null, view: "speed", motion: true });
    this.speeds = { top: 0, bottom: 0, left: 0, right: 0 };
    this.particles = [];
    this.lastFrame = null;
    field.addEventListener("pointermove", event => this.probe(event));
    field.addEventListener("pointerdown", event => this.probe(event));
    field.addEventListener("pointerleave", () => onProbe(null));
    requestAnimationFrame(now => this.frame(now));
  }

  show(flow, speeds) {
    const reshaped = !this.flow || flow.width !== this.flow.width || flow.height !== this.flow.height;
    this.flow = flow;
    this.speeds = speeds;
    if (reshaped) this.resize();
    else this.paint();
  }

  setView(view) { this.view = view; this.paint(); }
  setMotion(motion) { this.motion = motion; this.clearTracers(); this.paint(); }

  resize() {
    if (!this.flow) return;
    const { width, height } = this.flow;
    const room = this.holder.parentElement.clientWidth - 2 * this.sideWidth();
    const tallest = Math.min(TALLEST, Math.max(SHORTEST, window.innerHeight - OTHER_CONTENT));
    const w = Math.max(120, Math.min(room - 2 * WALL_BAND, tallest * width / height));
    this.box = { x: WALL_BAND, y: WALL_BAND, w, h: w * height / width };
    const outer = [w + 2 * WALL_BAND, this.box.h + 2 * WALL_BAND];
    this.ctx = sizeCanvas(this.field, ...outer);
    this.over = sizeCanvas(this.tracers, ...outer);
    this.outer = outer;
    this.particles = Array.from({ length: PARTICLES }, () => this.newParticle());
    this.paint();
  }

  sideWidth() {
    const style = getComputedStyle(this.holder.parentElement);
    return (parseFloat(style.gridTemplateColumns) || 0) + (parseFloat(style.columnGap) || 0);
  }

  paint() {
    if (!this.flow) return;
    const { ctx, box, flow } = this;
    ctx.clearRect(0, 0, ...this.outer);
    this.views[this.view].paint(ctx, box, flow);
    if (!this.motion) {
      drawArrows(ctx, box, flow, this.ink());
      if (this.speeds) drawWalls(ctx, box, this.speeds, 0);
    }
    drawBody(ctx, box, flow);
  }

  // Dark marks on pale pictures, white marks on dark ones.
  ink() { return this.views[this.view].pale ? "#16262d" : "#ffffff"; }

  // The still picture with its walls, for saving.
  picture() {
    const copy = document.createElement("canvas");
    copy.width = this.field.width;
    copy.height = this.field.height;
    const ctx = copy.getContext("2d");
    ctx.fillStyle = "#12303a";
    ctx.fillRect(0, 0, copy.width, copy.height);
    ctx.drawImage(this.field, 0, 0);
    const ratio = copy.width / this.outer[0];
    ctx.scale(ratio, ratio);
    if (this.speeds) drawWalls(ctx, this.box, this.speeds, 0);
    if (this.motion && this.view !== "streamlines") drawArrows(ctx, this.box, this.flow, this.ink());
    drawBody(ctx, this.box, this.flow);
    return copy.toDataURL();
  }

  newParticle() {
    return { x: Math.random() * this.flow.width, y: Math.random() * this.flow.height, life: 1 + Math.random() * 5 };
  }

  velocityAt(x, y) {
    const { nx, ny, width, height, u, v } = this.flow;
    const at = Math.min(Math.max(x / width * nx - 0.5, 0), nx - 1), up = Math.min(Math.max(y / height * ny - 0.5, 0), ny - 1);
    const i = Math.min(Math.floor(at), nx - 2), j = Math.min(Math.floor(up), ny - 2), a = at - i, b = up - j;
    const mix = f => (1 - b) * ((1 - a) * f[j][i] + a * f[j][i + 1]) + b * ((1 - a) * f[j + 1][i] + a * f[j + 1][i + 1]);
    return [mix(u), mix(v)];
  }

  clearTracers() { if (this.over) this.over.clearRect(0, 0, ...this.outer); }

  frame(now) {
    requestAnimationFrame(next => this.frame(next));
    const seconds = this.lastFrame === null ? 0 : Math.min((now - this.lastFrame) / 1000, 0.05);
    this.lastFrame = now;
    if (!this.flow || !this.motion) return;
    const { over: ctx, box, flow } = this, flowTime = seconds / SECONDS_PER_UNIT_TIME;
    // Fade old tracks instead of erasing them, so each particle leaves a tail.
    ctx.globalCompositeOperation = "destination-out";
    ctx.fillStyle = `rgba(0, 0, 0, ${Math.min(1, seconds * 5)})`;
    ctx.fillRect(box.x, box.y, box.w, box.h);
    ctx.globalCompositeOperation = "source-over";
    const X = x => box.x + x / flow.width * box.w, Y = y => box.y + box.h - y / flow.height * box.h;
    ctx.strokeStyle = this.views[this.view].pale ? "rgba(22, 38, 45, 0.75)" : "rgba(255, 255, 255, 0.85)";
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    this.particles.forEach((p, k) => {
      const [u, v] = this.velocityAt(p.x, p.y), x = p.x + u * flowTime, y = p.y + v * flowTime;
      p.life -= seconds;
      if (p.life <= 0 || x <= 0 || y <= 0 || x >= flow.width || y >= flow.height) {
        this.particles[k] = this.newParticle();
        return;
      }
      ctx.moveTo(X(p.x), Y(p.y));
      ctx.lineTo(X(x), Y(y));
      p.x = x;
      p.y = y;
    });
    ctx.stroke();
    this.repaintWalls(ctx, now / 1000);
  }

  repaintWalls(ctx, seconds) {
    const [w, h] = this.outer, b = WALL_BAND;
    ctx.clearRect(0, 0, w, b);
    ctx.clearRect(0, h - b, w, b);
    ctx.clearRect(0, 0, b, h);
    ctx.clearRect(w - b, 0, b, h);
    if (this.speeds) drawWalls(ctx, this.box, this.speeds, seconds);
    drawBody(ctx, this.box, this.flow);
  }

  probe(event) {
    if (!this.flow) return;
    const { box, flow } = this, x = (event.offsetX - box.x) / box.w, y = 1 - (event.offsetY - box.y) / box.h;
    if (x < 0 || x >= 1 || y < 0 || y >= 1) { this.onProbe(null); return; }
    const i = Math.floor(x * flow.nx), j = Math.floor(y * flow.ny);
    this.onProbe({ x: x * flow.width, y: y * flow.height, u: flow.u[j][i], v: flow.v[j][i], p: flow.p[j][i] });
  }
}

// Fluid at rest, shown before the first result so the page does not jump.
function flowAtRest({ width, height }) {
  const zeros = (rows, columns) => Array.from({ length: rows }, () => new Array(columns).fill(0));
  return { nx: 2, ny: 2, width, height, u: zeros(2, 2), v: zeros(2, 2), p: zeros(2, 2), psi: zeros(3, 3) };
}

function drawScale(canvas, view, views = VIEWS) {
  const { map, ends } = views[view];
  canvas.hidden = !map;
  if (!map) return;
  const w = 224, ctx = sizeCanvas(canvas, w, 35);
  for (let k = 0; k < w; k++) {
    ctx.fillStyle = `rgb(${colour(map, k / (w - 1)).join(",")})`;
    ctx.fillRect(k, 0, 1.5, 12);
  }
  ctx.fillStyle = "#e4f1f2";
  ctx.font = "500 14px Barlow, sans-serif";
  ctx.fillText(ends[0], 0, 29);
  ctx.textAlign = "right";
  ctx.fillText(ends[1], w, 29);
}
