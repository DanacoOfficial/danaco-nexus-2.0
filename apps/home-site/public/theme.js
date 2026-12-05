// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/home-site/public/theme.js
// Responsibility:   Implements theme.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Motyw zapisany przez aplikację albo witrynę (klucz nexus-theme: dark, light, system); plik ładowany w head bez wbudowanego skryptu.
(function () {
  var root = document.documentElement;
  var mode = "dark";
  try { var saved = localStorage.getItem("nexus-theme"); if (saved === "light" || saved === "system") mode = saved; } catch { mode = "dark"; }
  var dark = mode === "dark" || (mode === "system" && !matchMedia("(prefers-color-scheme: light)").matches);
  root.classList.toggle("dark", dark);
  try { if (localStorage.getItem("nexus-motion") === "off") root.dataset.motion = "off"; } catch { return; }
})();

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
