// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/ai-media-timeline/src/shots.ts
// Responsibility:   Implements shots.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { CameraMove, Item, Timeline, Track } from "./generated/timeline.js";

export type Aspect = "16:9" | "9:16" | "1:1" | "4:5";

/** Interfejs opisuje ujęcie edytora montażu: plik z Nexus Cloud pokazywany przez `seconds` sekund. */
export interface Shot {
  clipId: string;
  seconds: number;
  caption?: string;
  camera?: CameraMove;
  narration?: string;
}

export interface ShotsOptions {
  aspect?: Aspect;
  transition?: string | null;
  transitionMs?: number;
  title?: string;
  titleMs?: number;
  musicLibraryItemId?: string | null;
}

export const CANVAS_SIZE_BY_ASPECT: Record<Aspect, readonly [number, number]> = {
  "16:9": [1920, 1080],
  "9:16": [1080, 1920],
  "1:1": [1080, 1080],
  "4:5": [1080, 1350],
};
export const DEFAULT_FPS = 30;
export const DEFAULT_TRANSITION_MS = 500;
export const DEFAULT_TITLE_MS = 3000;
export const MUSIC_FADE_OUT_MS = 1000;
/** Podkład schodzi pod lektora do 35% głośności, jak w dotychczasowym montażu. */
export const VOICE_DUCK_DB = Math.round(20 * Math.log10(0.35) * 10) / 10;

const VIDEO_TRACK_ID = "video";
const TITLE_TRACK_ID = "title";
const CAPTION_TRACK_ID = "captions";
const VOICE_TRACK_ID = "voice";
const MUSIC_TRACK_ID = "music";

type NewItem = Pick<Item, "id" | "track" | "start_ms" | "duration_ms" | "source"> &
  Partial<Pick<Item, "effects" | "audio">>;

/** Element ze wszystkimi polami jawnie, tak jak zapisuje go model w Pythonie. */
function item(entry: NewItem): Item {
  return {
    effects: { camera: "none", transition_in: null },
    audio: { gain_db: 0, duck_under_voice_db: 0, fade_in_ms: 0, fade_out_ms: 0 },
    ...entry,
  };
}

function itemEnd(entry: Item): number {
  return entry.start_ms + entry.duration_ms;
}

function shotDuration(shot: Shot, index: number): number {
  const duration = Math.round(shot.seconds * 1000);
  if (!(duration >= 1)) {
    throw new Error(`Ujęcie ${index + 1} musi trwać dłużej niż 0 sekund.`);
  }
  return duration;
}

function videoItems(shots: Shot[], transition: string | null, transitionMs: number): Item[] {
  const items: Item[] = [];
  let endMs = 0;
  let previousMs = 0;
  shots.forEach((shot, index) => {
    const duration = shotDuration(shot, index);
    const overlap =
      transition && index > 0 ? Math.min(transitionMs, Math.floor(previousMs / 2), Math.floor(duration / 2)) : 0;
    const placed = item({
      id: `shot-${index + 1}`,
      track: VIDEO_TRACK_ID,
      start_ms: Math.max(0, endMs - overlap),
      duration_ms: duration,
      source: { kind: "clip", clip_id: shot.clipId },
      effects: {
        camera: shot.camera ?? "none",
        transition_in: transition && overlap ? { id: transition, duration_ms: overlap } : null,
      },
    });
    items.push(placed);
    endMs = itemEnd(placed);
    previousMs = duration;
  });
  return items;
}

function textItems(
  shots: Shot[],
  video: Item[],
  idPrefix: string,
  track: string,
  kind: "text" | "voice_line",
  pick: (shot: Shot) => string | undefined,
): Item[] {
  const items: Item[] = [];
  shots.forEach((shot, index) => {
    const text = (pick(shot) ?? "").trim();
    const placed = video[index];
    if (!text || !placed) return;
    const source = kind === "text" ? { kind, text } : { kind, text, voice: null };
    items.push(
      item({
        id: `${idPrefix}-${index + 1}`,
        track,
        start_ms: placed.start_ms,
        duration_ms: placed.duration_ms,
        source,
      }),
    );
  });
  return items;
}

function titleItems(title: string, titleMs: number, video: Item[]): Item[] {
  const text = title.trim();
  const first = video[0];
  if (!text || !first) return [];
  return [
    item({
      id: "title",
      track: TITLE_TRACK_ID,
      start_ms: 0,
      duration_ms: Math.min(titleMs, first.duration_ms),
      source: { kind: "text", text },
    }),
  ];
}

function musicItems(libraryItemId: string | null, totalMs: number, hasVoice: boolean): Item[] {
  if (!libraryItemId) return [];
  return [
    item({
      id: "music",
      track: MUSIC_TRACK_ID,
      start_ms: 0,
      duration_ms: totalMs,
      source: { kind: "library_item", library_item_id: libraryItemId },
      audio: {
        gain_db: 0,
        duck_under_voice_db: hasVoice ? VOICE_DUCK_DB : 0,
        fade_in_ms: 0,
        fade_out_ms: Math.min(MUSIC_FADE_OUT_MS, Math.floor(totalMs / 2)),
      },
    }),
  ];
}

/**
 * Układa ujęcia jedno po drugim na ścieżce video, a napisy, lektora i podkład na własnych.
 * Przejście nakłada kolejne ujęcia o swój czas, skrócony do połowy krótszego z sąsiadów.
 */
export function shotsToTimeline(shots: Shot[], options: ShotsOptions = {}): Timeline {
  if (shots.length === 0) throw new Error("Film musi mieć co najmniej jedno ujęcie.");
  const [width, height] = CANVAS_SIZE_BY_ASPECT[options.aspect ?? "16:9"];
  const video = videoItems(shots, options.transition ?? null, options.transitionMs ?? DEFAULT_TRANSITION_MS);
  const voice = textItems(shots, video, "voice", VOICE_TRACK_ID, "voice_line", (shot) => shot.narration);
  const totalMs = Math.max(...video.map(itemEnd));
  const layers: [Track, Item[]][] = [
    [{ id: VIDEO_TRACK_ID, kind: "video" }, video],
    [
      { id: TITLE_TRACK_ID, kind: "text" },
      titleItems(options.title ?? "", options.titleMs ?? DEFAULT_TITLE_MS, video),
    ],
    [
      { id: CAPTION_TRACK_ID, kind: "text" },
      textItems(shots, video, "caption", CAPTION_TRACK_ID, "text", (shot) => shot.caption),
    ],
    [{ id: VOICE_TRACK_ID, kind: "audio" }, voice],
    [
      { id: MUSIC_TRACK_ID, kind: "audio" },
      musicItems(options.musicLibraryItemId ?? null, totalMs, voice.length > 0),
    ],
  ];
  const used = layers.filter(([, items]) => items.length > 0);
  return {
    schema_version: 1,
    canvas: { width, height, fps: DEFAULT_FPS, background: "#000000" },
    tracks: used.map(([track]) => track),
    items: used.flatMap(([, items]) => items),
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
