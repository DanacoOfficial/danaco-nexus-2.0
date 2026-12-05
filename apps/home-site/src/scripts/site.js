// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/home-site/src/scripts/site.js
// Responsibility:   Implements site.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
const root = document.documentElement;
const THEME_KEY = "nexus-theme";
const MOTION_KEY = "nexus-motion";

function storeValue(key, value) {
  try { localStorage.setItem(key, value); } catch (error) { console.warn("Zapis ustawienia strony nie powiódł się", error.name); }
}

function initMenu() {
  const toggle = document.querySelector("[data-menu-toggle]");
  const menu = document.getElementById("mobile-menu");
  if (!toggle || !menu) return;
  const close = () => { menu.hidden = true; toggle.setAttribute("aria-expanded", "false"); };
  toggle.addEventListener("click", () => {
    const open = toggle.getAttribute("aria-expanded") === "true";
    toggle.setAttribute("aria-expanded", String(!open));
    menu.hidden = open;
  });
  menu.addEventListener("click", (event) => { if (event.target.closest("a")) close(); });
  addEventListener("keydown", (event) => { if (event.key === "Escape" && !menu.hidden) { close(); toggle.focus(); } });
  matchMedia("(min-width: 768px)").addEventListener("change", (event) => { if (event.matches) close(); });
}

function initTheme() {
  const buttons = document.querySelectorAll("[data-theme-mode]");
  const lightSystem = matchMedia("(prefers-color-scheme: light)");
  let mode = "dark";
  try { const saved = localStorage.getItem(THEME_KEY); if (saved === "light" || saved === "system") mode = saved; } catch { mode = "dark"; }
  const apply = () => {
    const dark = mode === "dark" || (mode === "system" && !lightSystem.matches);
    root.classList.toggle("dark", dark);
    document.querySelectorAll("[data-logo]").forEach((logo) => { logo.src = logo.src.replace(/on-(dark|light)/, dark ? "on-dark" : "on-light"); });
    buttons.forEach((button) => button.setAttribute("aria-pressed", String(button.dataset.themeMode === mode)));
  };
  buttons.forEach((button) => button.addEventListener("click", () => { mode = button.dataset.themeMode; storeValue(THEME_KEY, mode); apply(); }));
  lightSystem.addEventListener("change", () => { if (mode === "system") apply(); });
  apply();
}

function initMotion() {
  const button = document.querySelector("[data-motion-toggle]");
  if (!button) return;
  const sync = () => button.setAttribute("aria-pressed", String(root.dataset.motion === "off"));
  button.addEventListener("click", () => {
    if (root.dataset.motion === "off") { delete root.dataset.motion; storeValue(MOTION_KEY, "on"); } else { root.dataset.motion = "off"; storeValue(MOTION_KEY, "off"); }
    sync();
  });
  sync();
}

initMenu();
initTheme();
initMotion();

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
