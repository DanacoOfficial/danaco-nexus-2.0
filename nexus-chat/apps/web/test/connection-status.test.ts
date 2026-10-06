import { expect, it } from "vitest";
import { statusLabel } from "../src/connection-status.ts";

it("opisuje każdy stan połączenia po polsku", () => {
  expect(statusLabel("connecting")).toBe("Łączenie z czatem…");
  expect(statusLabel("open")).toBe("Połączono");
  expect(statusLabel("closed")).toBe("Brak połączenia z czatem");
});
