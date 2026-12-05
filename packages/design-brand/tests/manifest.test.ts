// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/tests/manifest.test.ts
// Responsibility:   Implements manifest.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { allAssets } from "../src/generator/plan.js";
import { buildManifest } from "../src/generator/manifest.js";
import { MARKS } from "../src/marks/index.js";

const REGISTRY_IDS = [
  "home",
  "mail",
  "one",
  "cloud",
  "photos",
  "calendar",
  "contacts",
  "password",
  "wallet",
  "chat",
  "search",
  "agent",
  "ai",
  "memory",
  "workspace",
  "builder",
  "studio",
  "video",
  "audio",
  "agents",
];

const REQUIRED_PER_MARK = [
  "symbol.svg",
  "symbol-16.svg",
  "symbol-mono.svg",
  "lockup-light.svg",
  "lockup-dark.svg",
  "favicon.svg",
  "favicon.ico",
  "pwa/",
  "ios/",
  "android/",
  "macos/",
  "windows/",
  "store/",
];

describe("manifest.json", { timeout: 60_000 }, () => {
  const assets = allAssets();
  const manifest = buildManifest(assets);

  it("zawiera 22 identyfikatory z kompletem plików", () => {
    expect(Object.keys(manifest.marks)).toHaveLength(22);
    for (const mark of MARKS) {
      const paths = manifest.marks[mark.id]?.files.map((file) => file.path) ?? [];
      for (const required of REQUIRED_PER_MARK) {
        expect(
          paths.some((path) => path.startsWith(`assets/${mark.id}/${required}`)),
          `${mark.id}: brak ${required}`,
        ).toBe(true);
      }
    }
  });

  it("zawiera BIMI wyłącznie dla Nexus Mail", () => {
    const withBimi = Object.keys(manifest.marks).filter((id) =>
      manifest.marks[id]?.files.some((file) => file.path.endsWith("/bimi.svg")),
    );
    expect(withBimi).toEqual(["mail"]);
  });

  it("wskazuje icons/app/<id>.svg dla każdego identyfikatora rejestru", () => {
    for (const id of REGISTRY_IDS) {
      expect(manifest.icons[id]).toBe(`icons/app/${id}.svg`);
      expect(manifest.marks[id]?.files.some((file) => file.path === `icons/app/${id}.svg`)).toBe(
        true,
      );
    }
  });

  it("ma sumy SHA-256 i jest deterministyczny", () => {
    const again = buildManifest(assets);
    expect(JSON.stringify(again)).toBe(JSON.stringify(manifest));
    for (const entry of Object.values(manifest.marks)) {
      for (const file of entry.files) {
        expect(file.sha256).toMatch(/^[0-9a-f]{64}$/);
      }
    }
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
