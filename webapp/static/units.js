"use strict";
// Real speeds and sizes. The solver works with ratios, and the flow pattern depends
// only on Re = speed x length / viscosity, so everything is converted here on the page.

// Density in kg/m3 and kinematic viscosity in m2/s, at 20 C and normal pressure.
const FLUIDS = {
  air: { name: "Air, 20 °C", density: 1.204, viscosity: 1.516e-5 },
  water: { name: "Water, 20 °C", density: 998.2, viscosity: 1.004e-6 },
  glycerine: { name: "Glycerine, 20 °C", density: 1261, viscosity: 1.12e-3 },
  custom: { name: "Your own fluid" },
};
const AIR_COMPRESSES_AT = 100; // m/s, about a third of the speed of sound
const START_LENGTH_MM = 10;

const figures = (value, count = 3) => Number(value.toPrecision(count));
const plain = value => (value >= 1e-4 && value < 1e6 ? String(figures(value)) : figures(value).toExponential());

// A value with a suitable prefix, such as 0.00012 N/m as "120 µN/m".
function withUnit(value, unit) {
  if (!value) return `0 ${unit}`;
  const size = Math.abs(value);
  const [scale, prefix] = [[1e3, "k"], [1, ""], [1e-3, "m"], [1e-6, "µ"]].find(([s]) => size >= s) || [1e-9, "n"];
  return `${String(figures(value / scale)).replace("-", "−")} ${prefix}${unit}`;
}

// The fluid and size boxes. A page adds its own speed boxes through `speed`:
//   speed.read() gives the reference speed in m/s, and speed.write(value) sets it.
class RealUnits {
  // sizes: [[id, label], ...] in mm. The first one is the reference length.
  constructor(holder, box, sizes, speed, onChange) {
    Object.assign(this, { box, speed, onChange, editing: false });
    holder.innerHTML = `
      ${sizes.map(([id, label]) => `<label for="${id}">${label} (mm)</label><input id="${id}" type="number" min="0" step="any" value="${START_LENGTH_MM}">`).join("")}
      <label for="real-fluid">Fluid</label>
      <select id="real-fluid">${Object.entries(FLUIDS).map(([key, fluid]) => `<option value="${key}">${fluid.name}</option>`).join("")}</select>
      <div id="real-custom" class="pair" hidden>
        <div><label for="real-density">Density (kg/m³)</label><input id="real-density" type="number" min="0" step="any" value="1000"></div>
        <div><label for="real-viscosity">Viscosity (m²/s)</label><input id="real-viscosity" type="number" min="0" step="any" value="0.00001"></div>
      </div>
      <p class="help" id="real-note" role="status"></p>`;
    const get = id => holder.querySelector(`#${id}`);
    this.length = get(sizes[0][0]);
    this.inputs = Object.fromEntries(["fluid", "custom", "density", "viscosity", "note"].map(name => [name, get(`real-${name}`)]));
    for (const input of holder.querySelectorAll("input, select")) input.addEventListener("input", () => this.changed());
  }

  // The size and fluid now in the form, or null if one is missing.
  basis() {
    const { fluid, density, viscosity } = this.inputs;
    const chosen = fluid.value === "custom" ? { density: Number(density.value), viscosity: Number(viscosity.value) } : FLUIDS[fluid.value];
    const metres = Number(this.length.value) / 1000;
    return metres > 0 && chosen.density > 0 && chosen.viscosity > 0 ? { ...chosen, length: metres } : null;
  }

  // Scales that turn the solver's ratios into real values, for a flow at this Reynolds number.
  scales(reynolds) {
    const basis = this.basis();
    if (!basis) return null;
    const speed = reynolds * basis.viscosity / basis.length, pressure = basis.density * speed ** 2;
    return { speed, pressure, time: basis.length / speed, force: pressure * basis.length / 2 };
  }

  // A real value was typed: work out the Reynolds number.
  changed() {
    this.inputs.custom.hidden = this.inputs.fluid.value !== "custom";
    const basis = this.basis(), speed = this.speed.read();
    this.editing = true;
    if (basis && speed > 0) this.box.value = figures(speed * basis.length / basis.viscosity, 5);
    this.box.dispatchEvent(new Event("input"));
    this.editing = false;
    this.onChange();
  }

  // The Reynolds number changed: keep the size and fluid, and work out the speed.
  follow() {
    const scales = Number(this.box.value) > 0 && this.scales(Number(this.box.value));
    if (!this.editing && scales) this.speed.write(scales.speed);
    this.describe();
  }

  describe() {
    const { note, fluid } = this.inputs, basis = this.basis(), speed = this.speed.read();
    note.classList.remove("alert");
    if (!basis || !(speed > 0)) {
      note.textContent = !basis ? "Size and fluid values must be above zero." : this.speed.missing;
      return;
    }
    const reynolds = speed * basis.length / basis.viscosity, low = Number(this.box.min), high = Number(this.box.max);
    // Allow for the speed being rounded for display.
    if (reynolds > high * 1.005 || reynolds < low * 0.995) {
      const limit = reynolds > high ? high : low, word = reynolds > high ? "at most" : "at least";
      note.classList.add("alert");
      note.textContent = `This is Re ${figures(reynolds).toLocaleString("en")}, outside ${low} to ${high.toLocaleString("en")}. `
        + `Use ${word} ${plain(limit * basis.viscosity / basis.length)} m/s at this size, or ${word} ${plain(1000 * limit * basis.viscosity / speed)} mm at this speed.`;
    } else if (fluid.value === "air" && speed > AIR_COMPRESSES_AT) {
      note.classList.add("alert");
      note.textContent = `Above about ${AIR_COMPRESSES_AT} m/s air starts to compress, which FluxCore leaves out.`;
    } else note.textContent = "Speed, size and fluid set the Reynolds number below.";
  }
}

// A single speed box, for pages with one oncoming speed.
function speedBox(input, onInput) {
  input.addEventListener("input", onInput);
  return { read: () => Number(input.value), write: value => { input.value = plain(value); }, missing: "The speed must be above zero." };
}
