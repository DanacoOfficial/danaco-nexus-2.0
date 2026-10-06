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
