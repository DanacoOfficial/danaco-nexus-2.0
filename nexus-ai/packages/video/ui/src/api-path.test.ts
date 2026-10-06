import { describe, expect, it } from "vitest";
import { VIDEO_API_PREFIX, videoApiPath } from "./index";

describe("videoApiPath", () => {
  it("dopisuje prefiks API modułu", () => {
    expect(videoApiPath("/projects")).toBe(`${VIDEO_API_PREFIX}/projects`);
  });

  it("odrzuca ścieżkę bez ukośnika", () => {
    expect(() => videoApiPath("projects")).toThrow("ukośnika");
  });
});
