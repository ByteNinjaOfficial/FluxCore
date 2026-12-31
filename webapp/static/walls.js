"use strict";
// The four walls of the cavity. Each is stationary, or slides along itself at a speed in m/s.
// The solver needs ratios, so the fastest wall counts as 1.

const WALLS = ["top", "bottom", "left", "right"];
const WAYS = { top: ["right", "left"], bottom: ["right", "left"], left: ["up", "down"], right: ["up", "down"] };
const wallName = wall => `${wall[0].toUpperCase()}${wall.slice(1)} wall`;

class WallInputs {
  // onInput runs when the person changes a wall.
  constructor(holder, onInput) {
    this.exact = Object.fromEntries(WALLS.map(wall => [wall, 0])); // ratios, free of display rounding
    this.missing = "Every wall is stationary. Set at least one to moving.";
    holder.innerHTML = WALLS.map(wall => `
      <div class="wall-row" role="group" aria-label="${wallName(wall)}">
        <label for="${wall}-motion">${wallName(wall)}</label>
        <select id="${wall}-motion">
          <option value="0">Stationary</option>
          <option value="1">Moving ${WAYS[wall][0]}</option>
          <option value="-1">Moving ${WAYS[wall][1]}</option>
        </select>
        <input id="${wall}-speed" type="number" min="0" step="any" aria-label="${wallName(wall)} speed in metres per second"><span>m/s</span>
      </div>`).join("");
    this.rows = Object.fromEntries(WALLS.map(wall => [wall, { motion: holder.querySelector(`#${wall}-motion`), speed: holder.querySelector(`#${wall}-speed`) }]));
    const changed = () => {
      const fastest = this.read();
      for (const wall of WALLS) this.exact[wall] = fastest ? figures(this.velocity(wall) / fastest, 4) : 0;
      onInput();
    };
    for (const { motion, speed } of Object.values(this.rows)) {
      motion.addEventListener("input", () => {
        // A wall that starts to move takes the speed of the fastest one, as a first value.
        if (motion.value !== "0" && !(Number(speed.value) > 0)) speed.value = plain(this.read() || this.last || 1);
        this.tidy();
        changed();
      });
      speed.addEventListener("input", changed);
    }
  }

  // Speed of one wall in m/s. Positive is right or up.
  velocity(wall) {
    const { motion, speed } = this.rows[wall];
    return Number(motion.value) * Number(speed.value);
  }

  // The fastest wall, in m/s. This is the reference speed.
  read() { return Math.max(...WALLS.map(wall => Math.abs(this.velocity(wall)))); }

  // Scale every moving wall so that the fastest one has this speed.
  write(fastest) {
    this.set(this.exact, fastest);
  }

  // ratios: speed of each wall as a fraction of the fastest one.
  set(ratios, fastest) {
    this.last = fastest;
    this.exact = Object.fromEntries(WALLS.map(wall => [wall, ratios[wall]]));
    for (const wall of WALLS) {
      this.rows[wall].motion.value = Math.sign(ratios[wall]);
      this.rows[wall].speed.value = ratios[wall] ? plain(Math.abs(ratios[wall]) * fastest) : 0;
    }
    this.tidy();
  }

  ratios() { return { ...this.exact }; }

  // A stationary wall always shows 0 and cannot be typed in.
  tidy() {
    for (const { motion, speed } of Object.values(this.rows)) {
      speed.disabled = motion.value === "0";
      if (speed.disabled) speed.value = 0;
    }
  }
}
