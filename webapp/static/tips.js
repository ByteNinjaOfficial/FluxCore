"use strict";
// Short explanations that appear on hover, on keyboard focus, or on a tap.
// Each key is a CSS selector. The explanation belongs to every element it matches.

const SHARED_TIPS = {
  "#status": "What the solver is doing now, or how the last run ended.",
  "#case-name": "The settings of the run in the picture. They can differ from the form until you press Run.",
  "#replay": "Plays the run again, using moments saved while it was solving.",
  "#moment": "Drag to see the flow at any moment of the run.",
  "#run": "Solves the flow with the settings in the form. It replaces any run in progress.",
  "#stop": "Ends the run now and keeps the flow reached so far.",
  "[data-view=speed]": "Colours the flow by speed. Dark is slow, yellow is fast.",
  "[data-view=pressure]": "Colours the flow by pressure. Red is high, blue is low. Pressure differences push the fluid around.",
  "[data-view=streamlines]": "Draws lines that follow the flow at this moment. Closed loops are vortices.",
  ".check": "Shows small bright particles carried along by the calculated velocity. Turn it off to see arrows.",
  "#scale-bar": "The colour scale: which colour stands for which value.",
  "#real-fluid, label[for=real-fluid]": "Sets the density and viscosity. A thicker fluid gives a lower Reynolds number at the same speed.",
  "#real-density, label[for=real-density]": "Mass per cubic metre. It affects the real pressures and forces, but not the flow pattern.",
  "#real-viscosity, label[for=real-viscosity]": "Kinematic viscosity: how strongly the fluid resists shearing, divided by its density.",
  "#reynolds, #reynolds-slider, label[for=reynolds]": "Speed × length ÷ viscosity. Low values give smooth, syrupy flow. High values give thin layers and strong vortices. It alone sets the flow pattern for a given shape.",
  "[data-cells]": "Fills in this common number of cells.",
  "#n-divergence": "The largest imbalance between flow into and out of any cell. It should be tiny, about 10⁻¹² or less. A large value means the result is wrong.",
  "#r-time": "How much real time the time steps cover at your speed and size. It is not how long the computer took.",
  "#benchmark": "Compares this run with published results, when they exist for the same case.",
  "#warnings": "Things that may make this result less reliable.",
  "#save-picture": "Saves the picture now on screen as a PNG file.",
};

const CAVITY_TIPS = {
  "#field": "The flow inside the box. Point at any place to read its speed and pressure below.",
  "#settling": "Fills as the flow settles. It is full when the flow has stopped changing.",
  "#top-label, #bottom-label, #left-label, #right-label": "The speed of this wall in the run shown. Amber means it is moving.",
  "[data-case=standard]": "The classic test: only the top wall moves, at Re 100. It makes one clockwise vortex.",
  "[data-case=re400]": "The same box at a higher Reynolds number. The vortex moves towards the centre.",
  "[data-case=opposite]": "Top and bottom move in opposite directions. They drive one vortex, exactly in the centre.",
  "[data-case=together]": "Top and bottom move the same way. They make two mirror-image vortices.",
  "[data-case=tall]": "A box twice as tall as it is wide. A weak second vortex forms below the first.",
  "[data-case=spin]": "All four walls drive the fluid the same way round, giving one strong vortex.",
  "[data-case=fast]": "A hard case with thin layers near the walls. It has published data, but needs 128 cells for good accuracy.",
  "[data-case=coarse]": "Too few cells on purpose. The curves miss the published points, which shows what grid error looks like.",
  "#walls select, #walls label": "Stationary holds this wall at 0 m/s. Moving slides it along itself and drags the fluid with it.",
  "#walls input": "How fast this wall slides, in metres per second. A stationary wall is always 0.",
  "#box-width, label[for=box-width]": "The real inside width of the box. The Reynolds number uses this length.",
  "#box-height, label[for=box-height]": "The real inside height of the box, from half to twice the width.",
  "#cells, label[for=cells]": "How many grid cells fit across the width. More cells show finer detail, but take much longer.",
  "#n-time": "Time in solver units. In one unit, the fastest wall travels one box width. Longer runs stop early and jump to the steady flow, so this is not how long the real flow takes to settle.",
  "#n-step": "How many small time steps the solver has taken. The jump to the steady flow is not counted.",
  "#n-vortex": "Centre of the main clockwise vortex, as x, y in box widths from the lower left corner.",
  "#r-speed": "The fastest wall. Speeds in the picture and curves are fractions of this one.",
  "#u-line": "Sideways velocity from the bottom to the top of the box, halfway across. Negative means the fluid moves left. This is the curve usually compared with published data.",
  "#v-line": "Upward velocity from left to right, at half height. Positive is rising fluid, negative is sinking fluid.",
  "#history": "How much the velocity still changes per unit of time. It should fall steadily. Below 10⁻⁶ the flow counts as steady. A sudden drop is the jump to the steady flow.",
  "#pin": "Keeps these curves on the plots, so you can compare them with your next run.",
  "#unpin": "Takes the pinned curves off the plots.",
  "#own-component": "Which plot your data belongs to: u, up the middle, or v, across the middle.",
  "[for=own-file], #own-file": "Adds points from your own CSV file, such as Fluent, OpenFOAM or experiment results.",
  "#own-clear": "Takes your data off the plots.",
  "#save-profiles": "Saves both velocity curves as a CSV file with the columns line, position and velocity.",
};

const TUNNEL_TIPS = {
  "#field": "The flow around the body, moving from left to right. Point at any place to read its speed and pressure below.",
  "#settling": "How much of the chosen flow time has been solved.",
  "[data-view=vorticity]": "Colours the flow by spin. Red turns anticlockwise, blue clockwise. The best view of the wake.",
  "[data-case=cylinder]": "A cylinder at Re 100. Vortices leave from alternate sides and push it up and down.",
  "[data-case=steady]": "A cylinder at Re 40. The wake stays steady, with two still vortices behind it.",
  "[data-case=square]": "A square block. Its sharp corners fix where the flow leaves the surface.",
  "[data-case=aerofoil]": "A NACA 0012 aerofoil tilted by 5°. Low pressure above and high pressure below give lift.",
  "[data-case=stall]": "The same aerofoil at 25°. The flow leaves the upper surface, which is stall.",
  "#shape, label[for=shape]": "The body placed in the stream. Choose Your own shape to load a CAD file or draw one.",
  "#naca, label[for=naca]": "Four digits: maximum camber, its position, then thickness in two digits. 0012 is symmetric and 12% thick.",
  "#pad": "Draw one closed outline with the mouse or a finger. A loaded shape also appears here.",
  "[for=outline-file], #outline-file": "Opens a STEP or IGES model, or a text file of x, y points around the edge.",
  "#pad-clear": "Removes this shape so you can start again.",
  "#pad-turn": "Turns the shape a quarter turn anticlockwise. The air comes from the left, so the front should point left.",
  "#pad-mirror": "Swaps the front and back of the shape.",
  "#cut-axis, label[for=cut-axis]": "The model is 3D, and this solver is 2D. Choose the direction to cut across. For a wing, use the span.",
  "#cut-position, label[for=cut-position]": "Where along that direction to cut, from one end (0%) to the other (100%).",
  "#angle, label[for=angle]": "Tilt of the body against the stream. Positive angles lift the front edge.",
  "#real-speed, label[for=real-speed]": "Speed of the air or fluid far ahead of the body.",
  "#body-length, label[for=body-length]": "The real size of the body: diameter, chord, or longest side. A CAD file fills this in.",
  "#cells, label[for=cells]": "How many grid cells fit along the body. More cells follow the shape and wake better, but take much longer.",
  "#duration, label[for=duration]": "How long to run. In one unit, the stream travels one body length. A swinging wake needs a long run.",
  "#n-drag": "Force along the stream, divided by ½ρU²L. It is averaged over the last part of the run.",
  "#n-lift": "Force across the stream, divided by ½ρU²L. Positive is up. It is averaged over the last part of the run.",
  "#n-swing": "How far the lift moves above and below its middle value as vortices leave the body.",
  "#n-strouhal": "How often vortices leave: frequency × length ÷ speed. It says none if the wake is steady or the run is too short.",
  "#n-time": "Time in solver units. In one unit, the stream travels one body length.",
  "#r-speed": "The real speed of the stream. Speeds in the picture are multiples of this one.",
  "#r-drag": "Real drag force on each metre of the body's width, into the screen.",
  "#r-lift": "Real lift force on each metre of the body's width, into the screen.",
  "#r-shedding": "How many times per second a pair of vortices leaves the body, at your speed and size.",
  "#drag-line": "Drag through the run. The jump at the start is the flow being switched on. Trust the level it settles to.",
  "#lift-line": "Lift through the run. A regular wave means vortices are leaving from alternate sides. A flat line means a steady wake.",
  "#save-forces": "Saves the drag and lift history as a CSV file with the columns time, drag_coefficient and lift_coefficient.",
};

const TIP_DELAY_MS = 350;
const TIP_GAP = 8;

class Tips {
  constructor(tips) {
    this.text = new Map();
    this.bubble = document.createElement("div");
    this.bubble.id = "tip";
    this.bubble.hidden = true;
    this.bubble.setAttribute("aria-hidden", "true"); // screen readers get aria-description instead
    document.body.append(this.bubble);
    for (const [selector, text] of Object.entries(tips)) for (const found of document.querySelectorAll(selector)) this.add(found, text);
    document.addEventListener("pointerover", event => this.pointed(event));
    document.addEventListener("focusin", event => { if (event.target.matches(":focus-visible")) this.plan(this.owner(event.target), 0); });
    document.addEventListener("focusout", () => this.hide());
    document.addEventListener("keydown", event => { if (event.key === "Escape") this.hide(); });
    document.documentElement.addEventListener("pointerleave", () => this.hide());
    window.addEventListener("scroll", () => this.hide(), { passive: true, capture: true });
  }

  add(element, text) {
    // A result is explained over its name and value, and a plot over its title too.
    const area = element.closest("dl > div, figure") || element;
    this.text.set(area, text);
    if (area !== element || element.matches("p, ul")) area.classList.add("explained");
    element.setAttribute("aria-description", text);
  }

  owner(element) {
    while (element && !this.text.has(element)) element = element.parentElement;
    return element;
  }

  pointed(event) {
    const owner = this.owner(event.target);
    if (owner !== this.wanted) this.plan(owner, event.pointerType === "touch" ? 0 : TIP_DELAY_MS);
  }

  plan(owner, delay) {
    this.hide();
    this.wanted = owner;
    if (owner) this.timer = setTimeout(() => this.show(owner), delay);
  }

  show(owner) {
    this.bubble.textContent = this.text.get(owner);
    this.bubble.hidden = false;
    // Above the element, so that it does not cover the values being read. Below if there is no room.
    const at = owner.getBoundingClientRect(), size = this.bubble.getBoundingClientRect();
    const above = at.top - size.height - TIP_GAP;
    const top = above >= TIP_GAP ? above : Math.min(at.bottom + TIP_GAP, innerHeight - size.height - TIP_GAP);
    const left = Math.min(at.left, document.documentElement.clientWidth - size.width - TIP_GAP);
    this.bubble.style.top = `${top}px`;
    this.bubble.style.left = `${Math.max(TIP_GAP, left)}px`;
  }

  hide() {
    clearTimeout(this.timer);
    this.wanted = null;
    this.bubble.hidden = true;
  }
}

new Tips({ ...SHARED_TIPS, ...(document.getElementById("walls") ? CAVITY_TIPS : TUNNEL_TIPS) });
