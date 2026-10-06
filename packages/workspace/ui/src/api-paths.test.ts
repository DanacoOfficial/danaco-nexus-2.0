import { describe, expect, it } from "vitest";
import { WORKSPACE_API_PREFIX, workspaceApiPath } from "./api-paths";

describe("workspaceApiPath", () => {
  it("dokłada prefiks API modułu workspace", () => {
    expect(workspaceApiPath("/workspaces")).toBe(`${WORKSPACE_API_PREFIX}/workspaces`);
  });

  it("odrzuca ścieżkę bez początkowego ukośnika", () => {
    expect(() => workspaceApiPath("workspaces")).toThrow("ukośnika");
  });
});
