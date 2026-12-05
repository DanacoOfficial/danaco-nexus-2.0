// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
// Motyw zapisany przez aplikację albo witrynę (klucz nexus-theme: dark, light, system); plik ładowany w head bez wbudowanego skryptu.
(function () {
  var root = document.documentElement;
  var mode = "dark";
  try { var saved = localStorage.getItem("nexus-theme"); if (saved === "light" || saved === "system") mode = saved; } catch { mode = "dark"; }
  var dark = mode === "dark" || (mode === "system" && !matchMedia("(prefers-color-scheme: light)").matches);
  root.classList.toggle("dark", dark);
  try { if (localStorage.getItem("nexus-motion") === "off") root.dataset.motion = "off"; } catch { return; }
})();
