"use strict";
// Plays a finished run back from rest, using the frames the solver kept.

const REPLAY_SECONDS = 9;
const AT_END = 0.999; // the browser may round the slider to just below its end

const blend = (a, b, part) => a.map((row, j) => row.map((value, i) => value + part * (b[j][i] - value)));

class Replay {
  // onShow(flow, time) draws a moment of the replay; flow is null at the end of the run.
  // keys: the fields to blend. even: play at a steady pace instead of slowly at first.
  constructor({ button, slider, output }, onShow, { keys = ["u", "v", "p", "psi"], even = false } = {}) {
    Object.assign(this, { button, slider, output, onShow, keys, start: 0, pace: even ? 1 : 2, run: null, playing: false });
    button.addEventListener("click", () => (this.playing ? this.pause() : this.play()));
    slider.addEventListener("input", () => { this.pause(); this.show(Number(slider.value)); });
    this.clear();
  }

  clear() {
    this.pause();
    this.run = null;
    this.button.disabled = this.slider.disabled = true;
    this.setRange(0, 1);
    this.output.textContent = "";
  }

  load(run) {
    this.run = run;
    this.button.disabled = this.slider.disabled = false;
    this.setRange(run.frames[0].time, run.frames.at(-1).time);
    this.label(this.end);
  }

  // The limit goes first: a slider cuts off any value above its current limit.
  setRange(start, end) {
    Object.assign(this, { start, end });
    this.slider.min = start;
    this.slider.max = end;
    this.slider.value = end;
  }

  label(time) {
    this.output.textContent = `${time.toFixed(1)} of ${this.end.toFixed(1)}`;
    this.slider.setAttribute("aria-valuetext", `Flow time ${time.toFixed(1)}`);
  }

  flowAt(time) {
    const { frames, ...shape } = this.run;
    const next = Math.max(1, frames.findIndex(f => f.time >= time)), a = frames[next - 1], b = frames[next];
    const part = Math.min(1, (time - a.time) / (b.time - a.time));
    return { ...shape, ...Object.fromEntries(this.keys.map(key => [key, blend(a[key], b[key], part)])) };
  }

  show(time) {
    this.label(time);
    this.onShow(time - this.start > AT_END * (this.end - this.start) ? null : this.flowAt(time), time);
  }

  play() {
    // From rest, most of the change happens early, so that replay starts slowly.
    const length = this.end - this.start, value = Number(this.slider.value);
    const part = (value - this.start) / length, from = part > AT_END ? 0 : part ** (1 / this.pace);
    const began = performance.now() - from * REPLAY_SECONDS * 1000;
    this.playing = true;
    this.button.textContent = "Pause";
    const tick = now => {
      if (!this.playing) return;
      const done = Math.min(1, Math.max(0, now - began) / (REPLAY_SECONDS * 1000)), time = this.start + length * done ** this.pace;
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
