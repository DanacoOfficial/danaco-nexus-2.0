// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/ai-media-timeline/src/shots.test.ts
// Responsibility:   Implements shots.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import cases from "../../../contracts/schemas/ai/media-timeline/shot-mapping-cases.json";
import type { CameraMove } from "./generated/timeline.js";
import {
  CANVAS_SIZE_BY_ASPECT,
  VOICE_DUCK_DB,
  shotsToTimeline,
  type Aspect,
  type Shot,
  type ShotsOptions,
} from "./shots.js";

interface CaseShot {
  clip_id: string;
  seconds: number;
  caption?: string;
  camera?: CameraMove;
  narration?: string;
}

interface CaseOptions {
  aspect?: Aspect;
  transition?: string;
  transition_ms?: number;
  title?: string;
  music_library_item_id?: string;
}

function toShot(entry: CaseShot): Shot {
  return {
    clipId: entry.clip_id,
    seconds: entry.seconds,
    ...(entry.caption !== undefined && { caption: entry.caption }),
    ...(entry.camera !== undefined && { camera: entry.camera }),
    ...(entry.narration !== undefined && { narration: entry.narration }),
  };
}

function toOptions(options: CaseOptions): ShotsOptions {
  return {
    ...(options.aspect && { aspect: options.aspect }),
    ...(options.transition && { transition: options.transition }),
    ...(options.transition_ms !== undefined && { transitionMs: options.transition_ms }),
    ...(options.title !== undefined && { title: options.title }),
    ...(options.music_library_item_id && { musicLibraryItemId: options.music_library_item_id }),
  };
}

describe("odwzorowanie ujęć zgodne z modelem w Pythonie", () => {
  it.each(cases.map((entry) => [entry.name, entry] as const))("%s", (_name, entry) => {
    const shots = (entry.shots as CaseShot[]).map(toShot);
    expect(shotsToTimeline(shots, toOptions(entry.options as CaseOptions))).toEqual(entry.expected);
  });
});

describe("shotsToTimeline", () => {
  const two: Shot[] = [
    { clipId: "a", seconds: 4, caption: "Pierwsze" },
    { clipId: "b", seconds: 3.5, narration: "Drugie" },
  ];

  it("układa ujęcia jedno po drugim", () => {
    const video = shotsToTimeline(two).items.filter((entry) => entry.track === "video");
    expect(video.map((entry) => [entry.start_ms, entry.duration_ms])).toEqual([
      [0, 4000],
      [4000, 3500],
    ]);
  });

  it("przejście nakłada ujęcia", () => {
    const video = shotsToTimeline(two, { transition: "fade" }).items.filter((entry) => entry.track === "video");
    expect(video[1]?.start_ms).toBe(3500);
    expect(video[1]?.effects?.transition_in).toEqual({ id: "fade", duration_ms: 500 });
    expect(video[0]?.effects?.transition_in).toBeNull();
  });

  it("skraca przejście do połowy krótszego ujęcia", () => {
    const shots: Shot[] = [
      { clipId: "a", seconds: 4 },
      { clipId: "b", seconds: 0.6 },
    ];
    const second = shotsToTimeline(shots, { transition: "fade", transitionMs: 2000 }).items[1];
    expect(second?.effects?.transition_in?.duration_ms).toBe(300);
  });

  it.each(Object.entries(CANVAS_SIZE_BY_ASPECT))("kadr %s daje płótno %s", (aspect, size) => {
    const { canvas } = shotsToTimeline(two, { aspect: aspect as Aspect });
    expect([canvas.width, canvas.height]).toEqual(size);
  });

  it("pomija puste napisy i lektora", () => {
    const timeline = shotsToTimeline([{ clipId: "a", seconds: 2, caption: " ", narration: "\n" }]);
    expect(timeline.tracks.map((track) => track.id)).toEqual(["video"]);
  });

  it("podkład ścisza się pod lektorem tylko wtedy, gdy lektor jest", () => {
    const withVoice = shotsToTimeline(two, { musicLibraryItemId: "m" }).items.at(-1);
    const without = shotsToTimeline([{ clipId: "a", seconds: 2 }], { musicLibraryItemId: "m" }).items.at(-1);
    expect(withVoice?.audio?.duck_under_voice_db).toBe(VOICE_DUCK_DB);
    expect(without?.audio?.duck_under_voice_db).toBe(0);
  });

  it("ścisza podkład o około 35% głośności", () => {
    expect(VOICE_DUCK_DB).toBe(-9.1);
  });

  it("tytuł trwa najwyżej tyle co pierwsze ujęcie", () => {
    const short = shotsToTimeline([{ clipId: "a", seconds: 2 }], { title: "Tytuł" }).items[1];
    const long = shotsToTimeline([{ clipId: "a", seconds: 10 }], { title: "Tytuł" }).items[1];
    expect([short?.duration_ms, long?.duration_ms]).toEqual([2000, 3000]);
  });

  it("odrzuca pustą listę ujęć", () => {
    expect(() => shotsToTimeline([])).toThrow("co najmniej jedno ujęcie");
  });

  it("odrzuca ujęcie bez czasu trwania", () => {
    expect(() => shotsToTimeline([{ clipId: "a", seconds: 1 }, { clipId: "b", seconds: 0 }])).toThrow("Ujęcie 2");
    expect(() => shotsToTimeline([{ clipId: "a", seconds: Number.NaN }])).toThrow("Ujęcie 1");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
