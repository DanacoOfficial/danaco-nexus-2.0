// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/theme-boot.js
// Responsibility:   Implements theme-boot.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/*
 * Skrypt motywu uruchamiany przed pierwszym malowaniem (zewnętrzny plik zgodny z script-src 'self').
 * Czyta nexus:preferences z localStorage i ustawia data-theme oraz data-reduced-motion. Przy
 * błędzie dostępu do magazynu zostaje motyw systemu. Zachowuje te same reguły co src/theme/index.ts.
 */
(function () {
  var root = document.documentElement;
  try {
    var raw = localStorage.getItem("nexus:preferences");
    var preferences = raw === null ? null : JSON.parse(raw);
    var theme = preferences && preferences.theme;
    if (theme === "light" || theme === "dark") root.setAttribute("data-theme", theme);
    if (preferences && typeof preferences.reduced_motion === "boolean") {
      root.setAttribute("data-reduced-motion", String(preferences.reduced_motion));
    }
  } catch (error) {
    root.removeAttribute("data-theme");
  }
})();

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
