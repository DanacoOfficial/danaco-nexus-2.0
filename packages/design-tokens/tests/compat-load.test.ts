// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/tests/compat-load.test.ts
// Responsibility:   Implements compat-load.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { cp, mkdtemp, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { loadCompatLayers } from "../src/generator/compat.ts";
import { COMPAT_DIR } from "./support/token-set.ts";

async function compatWith(name: string, content: string): Promise<string> {
  const directory = await mkdtemp(join(tmpdir(), "design-compat-"));
  await cp(COMPAT_DIR, directory, { recursive: true });
  await writeFile(join(directory, `${name}.json`), content);
  return directory;
}

describe("validation-failed map zgodności", () => {
  it("odrzuca mapę, która nie jest obiektem", async () => {
    await expect(loadCompatLayers(await compatWith("nexus-ai", "[]"))).rejects.toThrow(
      "oczekiwano obiektu",
    );
    await expect(loadCompatLayers(await compatWith("nexus-ai", "null"))).rejects.toThrow(
      "oczekiwano obiektu",
    );
  });

  it("odrzuca starą nazwę bez przedrostka -- albo już z przedrostkiem --nx-", async () => {
    const plain = await compatWith("nexus-ai", '{"fg": "--nx-fg"}');
    await expect(loadCompatLayers(plain)).rejects.toThrow("nie jest starą nazwą");
    const current = await compatWith("nexus-mail", '{"--nx-fg": "--nx-fg"}');
    await expect(loadCompatLayers(current)).rejects.toThrow("nie jest starą nazwą");
  });

  it("odrzuca cel spoza zmiennych --nx-*", async () => {
    await expect(
      loadCompatLayers(await compatWith("nexus-ai", '{"--fg": "--ink"}')),
    ).rejects.toThrow("musi wskazywać zmienną --nx-*");
    await expect(loadCompatLayers(await compatWith("nexus-ai", '{"--fg": 3}'))).rejects.toThrow(
      "musi wskazywać zmienną --nx-*",
    );
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
