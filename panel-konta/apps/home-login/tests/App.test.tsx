import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { App } from "../src/app/App";

describe("App", () => {
  it("wyświetla nagłówek strony", () => {
    render(<App />);
    expect(screen.getByRole("heading", { level: 1, name: "Logowanie do Nexusa" })).toBeTruthy();
  });
});
