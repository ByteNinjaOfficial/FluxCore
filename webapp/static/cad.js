"use strict";
// Loading STEP and IGES files. The app reads the file and sends back an outline;
// a 3D model is cut by a plane, which these controls move.

const CAD_ENDINGS = /\.(stp|step|igs|iges)$/i;
const MOST_CAD_BYTES = 60e6;

class CadImport {
  // onOutline(points, text): points in mm. onProblem(text). onBusy(text).
  constructor({ panel, axis, position, value }, { onOutline, onProblem, onBusy }) {
    Object.assign(this, { panel, axis, position, value, onOutline, onProblem, onBusy, turn: 0 });
    axis.addEventListener("change", () => this.cut());
    position.addEventListener("input", () => this.label());
    position.addEventListener("change", () => this.cut());
  }

  label() { this.value.textContent = `${this.position.value}%`; }
  hide() { this.panel.hidden = true; this.turn++; }

  async load(file) {
    this.hide();
    if (file.size > MOST_CAD_BYTES) { this.onProblem("This file is larger than 60 MB. Export only the part you need."); return; }
    const kind = file.name.match(CAD_ENDINGS)[0].toLowerCase();
    this.position.value = 50;
    await this.ask({ kind, position: 0.5 }, file, `Reading ${file.name}…`);
  }

  cut() { return this.ask({ axis: this.axis.value, position: this.position.value / 100 }, null, "Cutting the model…"); }

  async ask(options, body, busy) {
    const turn = ++this.turn; // a later request replaces an earlier one
    this.onBusy(busy);
    try {
      const reply = await fetch(`/api/tunnel/cad?${new URLSearchParams(options)}`, { method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: body || "" });
      const found = await reply.json();
      if (turn !== this.turn) return;
      if (!reply.ok) throw new Error(found.error);
      this.panel.hidden = found.flat;
      this.axis.value = found.axis;
      this.label();
      this.onOutline(found.points, found.notes.join(" "));
    } catch (error) {
      if (turn === this.turn) this.onProblem(error.message);
    }
  }
}
