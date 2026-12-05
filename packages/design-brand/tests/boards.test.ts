// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/tests/boards.test.ts
// Responsibility:   Implements boards.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { mkdtemp, readdir } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import {
  boardAssets,
  directionBoardSvg,
  directionMark,
} from "../src/generator/direction-boards.js";
import { writeBoards } from "../src/generator/boards.js";
import { MARKS, markById } from "../src/marks/index.js";
import { pngSize } from "../src/raster/png.js";

describe("plansze kierunków", { timeout: 60_000 }, () => {
  it("kierunek 1 maluje wszystkie kafle w Aurora, kierunek 3 zostawia znaki bez zmian", () => {
    expect(directionMark(markById("mail"), 1, "light").tile.id).toBe("aurora");
    expect(directionMark(markById("mail"), 3, "light")).toBe(markById("mail"));
  });

  it("kierunek 2 daje kafel Cream w jasnym i Night w ciemnym motywie, glif w barwie rodziny", () => {
    const light = directionMark(markById("mail"), 2, "light");
    const dark = directionMark(markById("mail"), 2, "dark");
    expect(light.tile.id).toBe("cream");
    expect(dark.tile.id).toBe("night");
    expect(light.glyphPaint).toEqual(markById("mail").tile);
    expect(directionMark(markById("home"), 2, "dark").glyphPaint).toMatchObject({ id: "aurora" });
    expect(directionMark(markById("ai"), 2, "dark").glyphPaint).toMatchObject({ id: "aurora" });
  });

  it("plansza zawiera wiersz dla każdego znaku w czterech rozmiarach", () => {
    const svg = directionBoardSvg(2, "light");
    expect(svg.match(/<image /g)).toHaveLength(MARKS.length * 4);
    for (const mark of MARKS) {
      expect(svg).toContain(mark.productName);
    }
  });

  it("zapisuje sześć plansz PNG", async () => {
    expect(boardAssets(MARKS.slice(0, 2))).toHaveLength(6);
    const directory = await mkdtemp(join(tmpdir(), "boards-"));
    expect(await writeBoards(directory)).toBe(6);
    const files = await readdir(join(directory, "boards"));
    expect(files).toHaveLength(6);
    const [first] = boardAssets(MARKS.slice(0, 1));
    expect(pngSize(Buffer.from(first?.content ?? "")).width).toBe(1000);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
