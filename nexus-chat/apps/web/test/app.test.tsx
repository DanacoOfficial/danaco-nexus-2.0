// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { renderToStaticMarkup } from "react-dom/server";
import { expect, it } from "vitest";
import { App } from "../src/app.tsx";

it("pokazuje nagłówek, stan połączenia i pusty stan listy rozmów", () => {
  const html = renderToStaticMarkup(<App state="open" />);
  expect(html).toContain("<h1>Rozmowy</h1>");
  expect(html).toContain('role="status">Połączono<');
  expect(html).toContain("Nie masz jeszcze żadnych rozmów.");
});
