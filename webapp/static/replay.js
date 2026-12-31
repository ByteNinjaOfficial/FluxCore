"use strict";
// Plays a finished run back from rest, using the frames the solver kept.

const REPLAY_SECONDS = 9;

const blend = (a, b, part) => a.map((row, j) => row.map((value, i) => value + part * (b[j][i] - value)));

class Replay {
  // onShow(flow, time) draws a moment of the replay; flow is null at the end of the run.
  constructor({ button, slider, output }, onShow) {
    Object.assign(this, { button, slider, output, onShow, run: null, playing: false });
    button.addEventListener("click", () => (this.playing ? this.pause() : this.play()));
    slider.addEventListener("input", () => { this.pause(); this.show(Number(slider.value)); });
    this.clear();
  }

  clear() {
    this.pause();
    this.run = null;
    this.button.disabled = this.slider.disabled = true;
    this.moveToEnd(1);
    this.output.textContent = "";
  }

  load(run) {
    this.run = run;
    this.button.disabled = this.slider.disabled = false;
    this.moveToEnd(run.frames.at(-1).time);
    this.label(this.end);
  }

  // The limit goes first: a slider cuts off any value above its current limit.
  moveToEnd(time) {
    this.end = time;
    this.slider.max = time;
    this.slider.value = time;
  }

  label(time) {
    this.output.textContent = `${time.toFixed(1)} of ${this.end.toFixed(1)}`;
    this.slider.setAttribute("aria-valuetext", `Flow time ${time.toFixed(1)}`);
  }

  flowAt(time) {
    const { frames, ...shape } = this.run;
    const next = Math.max(1, frames.findIndex(f => f.time >= time)), a = frames[next - 1], b = frames[next];
    const part = Math.min(1, (time - a.time) / (b.time - a.time));
    return { ...shape, ...Object.fromEntries(["u", "v", "p", "psi"].map(key => [key, blend(a[key], b[key], part)])) };
  }

  show(time) {
    this.label(time);
    this.onShow(time >= this.end ? null : this.flowAt(time), time);
  }

  play() {
    // Most of the change happens early, so time runs slowly at first and then speeds up.
    const from = Number(this.slider.value) >= this.end ? 0 : Math.sqrt(this.slider.value / this.end);
    const start = performance.now() - from * REPLAY_SECONDS * 1000;
    this.playing = true;
    this.button.textContent = "Pause";
    const tick = now => {
      if (!this.playing) return;
      const done = Math.min(1, Math.max(0, now - start) / (REPLAY_SECONDS * 1000)), time = this.end * done ** 2;
      this.slider.value = time;
      this.show(done === 1 ? this.end : time);
      if (done === 1) this.pause();
      else requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }

  pause() {
    this.playing = false;
    this.button.textContent = "Replay";
  }
}
