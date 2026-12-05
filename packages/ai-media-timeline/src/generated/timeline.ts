// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/ai-media-timeline/src/generated/timeline.ts
// Responsibility:   Implements timeline.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Plik generowany poleceniem `pnpm generate` z contracts/schemas/ai/media-timeline/timeline-1.json; nie edytować ręcznie.

/**
 * This interface was referenced by `Timeline`'s JSON-Schema
 * via the `definition` "TrackKind".
 */
export type TrackKind = "video" | "overlay" | "text" | "audio";
export type CameraMove = "zoom_in" | "zoom_out" | "pan_left" | "pan_right" | "none";
/**
 * This interface was referenced by `Timeline`'s JSON-Schema
 * via the `definition` "CameraMove".
 */
export type CameraMove1 = "zoom_in" | "zoom_out" | "pan_left" | "pan_right" | "none";

export interface Timeline {
  schema_version: 1;
  canvas: Canvas;
  /**
   * @maxItems 32
   */
  tracks: Track[];
  /**
   * @maxItems 5000
   */
  items: Item[];
}
/**
 * This interface was referenced by `Timeline`'s JSON-Schema
 * via the `definition` "Canvas".
 */
export interface Canvas {
  width: number;
  height: number;
  fps: number;
  background?: string;
}
/**
 * This interface was referenced by `Timeline`'s JSON-Schema
 * via the `definition` "Track".
 */
export interface Track {
  id: string;
  kind: TrackKind;
}
/**
 * This interface was referenced by `Timeline`'s JSON-Schema
 * via the `definition` "Item".
 */
export interface Item {
  id: string;
  track: string;
  start_ms: number;
  duration_ms: number;
  source: ClipSource | TemplateSource | TextSource | VoiceLineSource | LibraryItemSource;
  effects?: Effects;
  audio?: AudioSettings;
}
/**
 * This interface was referenced by `Timeline`'s JSON-Schema
 * via the `definition` "ClipSource".
 */
export interface ClipSource {
  kind: "clip";
  clip_id: string;
}
/**
 * This interface was referenced by `Timeline`'s JSON-Schema
 * via the `definition` "TemplateSource".
 */
export interface TemplateSource {
  kind: "template";
  template_id: string;
  params?: {
    [k: string]: string | number | boolean;
  };
}
/**
 * This interface was referenced by `Timeline`'s JSON-Schema
 * via the `definition` "TextSource".
 */
export interface TextSource {
  kind: "text";
  text: string;
}
/**
 * This interface was referenced by `Timeline`'s JSON-Schema
 * via the `definition` "VoiceLineSource".
 */
export interface VoiceLineSource {
  kind: "voice_line";
  text: string;
  voice?: string | null;
}
/**
 * This interface was referenced by `Timeline`'s JSON-Schema
 * via the `definition` "LibraryItemSource".
 */
export interface LibraryItemSource {
  kind: "library_item";
  library_item_id: string;
}
/**
 * This interface was referenced by `Timeline`'s JSON-Schema
 * via the `definition` "Effects".
 */
export interface Effects {
  camera?: CameraMove;
  transition_in?: Transition | null;
}
/**
 * This interface was referenced by `Timeline`'s JSON-Schema
 * via the `definition` "Transition".
 */
export interface Transition {
  id: string;
  duration_ms: number;
}
/**
 * This interface was referenced by `Timeline`'s JSON-Schema
 * via the `definition` "AudioSettings".
 */
export interface AudioSettings {
  gain_db?: number;
  duck_under_voice_db?: number;
  fade_in_ms?: number;
  fade_out_ms?: number;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
