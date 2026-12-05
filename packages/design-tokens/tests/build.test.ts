// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/tests/build.test.ts
// Responsibility:   Implements build.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { mkdtemp, readFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { buildTokens } from "../src/generator/build.ts";
import { COMPAT_DIR, SOURCE_DIR } from "./support/token-set.ts";

describe("buildTokens", () => {
  it("zapisuje wszystkie pliki wyjściowe", async () => {
    const directory = await mkdtemp(join(tmpdir(), "design-tokens-"));
    const written = await buildTokens(SOURCE_DIR, directory, COMPAT_DIR);
    expect(written).toHaveLength(11);
    const css = await readFile(join(directory, "css", "tokens.css"), "utf8");
    expect(css).toBe(await readFile(join(directory, "chromium", "nexus_tokens.css"), "utf8"));
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
