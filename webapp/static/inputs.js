"use strict";
// Helpers for the number boxes. The first keeps the Reynolds number and its slider in step. The slider is logarithmic,
// so 10 to 100 gets as much room as 1000 to 10,000.

const twoFigures = value => Number(value.toPrecision(2));

// Returns a function that moves the slider to the number in the box.
function linkReynolds(box, slider) {
  const low = Math.log10(box.min), high = Math.log10(box.max);
  Object.assign(slider, { min: low, max: high, step: 0.005 });
  slider.addEventListener("input", () => {
    box.value = twoFigures(10 ** slider.value);
    box.dispatchEvent(new Event("input"));
  });
  const follow = () => {
    const value = Number(box.value);
    if (value > 0 && value !== twoFigures(10 ** slider.value)) slider.value = Math.log10(value);
    slider.setAttribute("aria-valuetext", box.value);
  };
  return follow;
}

// Buttons that put a common number of cells in the box. Returns a function that marks the one in use.
function linkPresets(box) {
  const buttons = [...document.querySelectorAll("[data-cells]")];
  for (const button of buttons) button.addEventListener("click", () => {
    box.value = button.dataset.cells;
    box.dispatchEvent(new Event("input"));
  });
  return () => buttons.forEach(button => button.setAttribute("aria-pressed", button.dataset.cells === box.value));
}
