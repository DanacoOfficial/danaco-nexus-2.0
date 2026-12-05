// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/home-site/src/scripts/hero-variants.js
// Responsibility:   Implements hero-variants.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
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
        main.textContent = variants[index].primary;
        sub.textContent = variants[index].secondary;
        delete main.dataset.changing;
        delete sub.dataset.changing;
      }, FADE_MS);
    }, INTERVAL_MS);
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
