const INTERVAL_MS = 6000;
const FADE_MS = 280;

const container = document.querySelector("[data-hero-variants]");
const main = container?.querySelector("[data-hero-main]");
const sub = container?.querySelector("[data-hero-sub]");

function readVariants() {
  try { return JSON.parse(container.dataset.heroVariants); } catch { return []; }
}

const motionOff = () => document.documentElement.dataset.motion === "off" || matchMedia("(prefers-reduced-motion: reduce)").matches;

if (main && sub) {
  const variants = readVariants();
  let index = 0;
  if (variants.length > 1) {
    setInterval(() => {
      if (motionOff() || document.hidden) return;
      index = (index + 1) % variants.length;
      main.dataset.changing = "";
      sub.dataset.changing = "";
      setTimeout(() => {
        main.textContent = variants[index].glowny;
        sub.textContent = variants[index].pomocniczy;
        delete main.dataset.changing;
        delete sub.dataset.changing;
      }, FADE_MS);
    }, INTERVAL_MS);
  }
}
