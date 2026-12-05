// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/tests/raster.test.ts
// Responsibility:   Implements raster.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { mkdtemp, readFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { writeAssets } from "../src/generator/write.js";
import { bimiSvg } from "../src/render/bimi.js";
import { encodeIcns } from "../src/raster/icns.js";
import { encodeIco } from "../src/raster/ico.js";
import { pngSize, renderPng } from "../src/raster/png.js";
import { colorSymbolSvg } from "../src/render/symbol.js";
import { markById } from "../src/marks/index.js";

const svg = colorSymbolSvg(markById("home"));
const png = (width: number): Buffer => renderPng(svg, width);

describe("rastry", () => {
  it("renderPng odrzuca szerokość niecałkowitą i niedodatnią", () => {
    expect(() => renderPng(svg, 0)).toThrow("dodatnią liczbą całkowitą");
    expect(() => renderPng(svg, 1.5)).toThrow("dodatnią liczbą całkowitą");
  });

  it("pngSize odrzuca dane niebędące PNG", () => {
    expect(() => pngSize(Buffer.from("tekst, nie obraz, za krótki?"))).toThrow(
      "To nie jest plik PNG",
    );
  });

  it("ICO: odrzuca pustą listę i obraz większy niż 256 px, 256 zapisuje jako 0", () => {
    expect(() => encodeIco([])).toThrow("co najmniej jednego");
    expect(() => encodeIco([png(257)])).toThrow("przekracza 256 px");
    const ico = encodeIco([png(256), png(32)]);
    expect(ico.readUInt8(6)).toBe(0);
    expect(ico.readUInt8(22)).toBe(32);
  });

  it("ICNS: odrzuca pustą listę i niezgodny rozmiar", () => {
    expect(() => encodeIcns([])).toThrow("co najmniej jednego");
    expect(() => encodeIcns([{ type: "ic07", png: png(64) }])).toThrow("wymaga");
    expect(
      encodeIcns([{ type: "ic07", png: png(128) }])
        .subarray(0, 4)
        .toString(),
    ).toBe("icns");
  });

  it("BIMI odrzuca znak z glifem z kresek", () => {
    expect(() => bimiSvg(markById("home"))).toThrow("nie nadaje się do BIMI");
  });

  it("writeAssets zapisuje zasoby i manifest", { timeout: 60_000 }, async () => {
    const directory = await mkdtemp(join(tmpdir(), "brand-"));
    const count = await writeAssets(directory);
    expect(count).toBeGreaterThan(22);
    const manifest: unknown = JSON.parse(await readFile(join(directory, "manifest.json"), "utf8"));
    expect(manifest).toMatchObject({ version: "0.1.0" });
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
