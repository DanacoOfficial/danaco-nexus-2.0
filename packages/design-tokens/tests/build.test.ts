import { mkdtemp, readFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { buildTokens } from "../src/generator/build.ts";
import { SOURCE_DIR } from "./support/token-set.ts";

describe("buildTokens", () => {
  it("zapisuje wszystkie pliki wyjściowe", async () => {
    const directory = await mkdtemp(join(tmpdir(), "design-tokens-"));
    const written = await buildTokens(SOURCE_DIR, directory);
    expect(written).toHaveLength(9);
    const css = await readFile(join(directory, "css", "tokens.css"), "utf8");
    expect(css).toBe(await readFile(join(directory, "chromium", "nexus_tokens.css"), "utf8"));
  });
});
