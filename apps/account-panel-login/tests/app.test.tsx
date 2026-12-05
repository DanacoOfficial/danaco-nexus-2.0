// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { App } from "../src/app/app";

describe("App", () => {
  it("wyświetla nagłówek strony", () => {
    render(<App />);
    expect(screen.getByRole("heading", { level: 1, name: "Logowanie do Nexusa" })).toBeTruthy();
  });
});
