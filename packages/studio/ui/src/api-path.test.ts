import { describe, expect, it } from "vitest";
import { STUDIO_API_PREFIX, studioApiPath } from "./index";

describe("studioApiPath", () => {
  it("dopisuje prefiks API modułu", () => {
    expect(studioApiPath("/projects")).toBe(`${STUDIO_API_PREFIX}/projects`);
  });

  it("odrzuca ścieżkę bez ukośnika", () => {
    expect(() => studioApiPath("projects")).toThrow("ukośnika");
  });
});
