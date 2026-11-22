// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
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
