import { describe, expect, it } from "vitest";
import { AUDIO_API_PREFIX, audioApiPath } from "./index";

describe("audioApiPath", () => {
  it("dopisuje prefiks API modułu", () => {
    expect(audioApiPath("/projects")).toBe(`${AUDIO_API_PREFIX}/projects`);
  });

  it("odrzuca ścieżkę bez ukośnika", () => {
    expect(() => audioApiPath("projects")).toThrow("ukośnika");
  });
});
