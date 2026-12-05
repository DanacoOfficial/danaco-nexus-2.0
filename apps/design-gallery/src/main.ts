// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/src/main.ts
// Responsibility:   Implements main.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import "./main.css";

const THEMES = new Set(["light", "dark", "amoled"]);

function applyTheme(value: string): void {
  const root = document.documentElement;
  if (THEMES.has(value)) {
    root.dataset["theme"] = value;
  } else {
    delete root.dataset["theme"];
  }
}

const select = document.querySelector<HTMLSelectElement>("#theme-select");
select?.addEventListener("change", () => {
  applyTheme(select.value);
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
