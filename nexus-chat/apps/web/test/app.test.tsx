import { renderToStaticMarkup } from "react-dom/server";
import { expect, it } from "vitest";
import { App } from "../src/app.tsx";

it("pokazuje nagłówek, stan połączenia i pusty stan listy rozmów", () => {
  const html = renderToStaticMarkup(<App state="open" />);
  expect(html).toContain("<h1>Rozmowy</h1>");
  expect(html).toContain('role="status">Połączono<');
  expect(html).toContain("Nie masz jeszcze żadnych rozmów.");
});
