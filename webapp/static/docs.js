"use strict";
// Marks the section being read in the contents list, and adds copy buttons to code.

const links = new Map([...document.querySelectorAll(".contents a")].map(link => [link.hash.slice(1), link]));
const sections = [...document.querySelectorAll(".manual section")];

function markSection() {
  const line = window.innerHeight * 0.3;
  const atEnd = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2;
  const current = atEnd ? sections.at(-1) : sections.findLast(s => s.getBoundingClientRect().top <= line) || sections[0];
  for (const [id, link] of links) {
    if (id === current.id) link.setAttribute("aria-current", "true");
    else link.removeAttribute("aria-current");
  }
}

window.addEventListener("scroll", markSection, { passive: true });
window.addEventListener("resize", markSection);
markSection();

for (const block of document.querySelectorAll("pre")) {
  const button = document.createElement("button"), holder = document.createElement("div");
  button.type = "button";
  button.textContent = "Copy";
  holder.className = "code";
  block.replaceWith(holder);
  holder.append(block, button);
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(block.textContent);
      button.textContent = "Copied";
    } catch {
      button.textContent = "Select and copy by hand";
    }
    setTimeout(() => { button.textContent = "Copy"; }, 1600);
  });
}
