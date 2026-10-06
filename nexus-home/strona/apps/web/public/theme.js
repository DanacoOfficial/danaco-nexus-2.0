// Motyw zapisany przez aplikację albo witrynę (klucz nexus-theme: dark, light, system); plik ładowany w head bez wbudowanego skryptu.
(function () {
  var root = document.documentElement;
  var mode = "dark";
  try { var saved = localStorage.getItem("nexus-theme"); if (saved === "light" || saved === "system") mode = saved; } catch { mode = "dark"; }
  var dark = mode === "dark" || (mode === "system" && !matchMedia("(prefers-color-scheme: light)").matches);
  root.classList.toggle("dark", dark);
  try { if (localStorage.getItem("nexus-motion") === "off") root.dataset.motion = "off"; } catch { return; }
})();
