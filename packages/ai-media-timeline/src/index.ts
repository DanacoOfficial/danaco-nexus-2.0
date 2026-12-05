// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/ai-media-timeline/src/index.ts
// Responsibility:   Implements index.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
export type {
  AudioSettings,
  CameraMove,
  Canvas,
  ClipSource,
  Effects,
  Item,
  LibraryItemSource,
  TemplateSource,
  TextSource,
  Timeline,
  Track,
  TrackKind,
  Transition,
  VoiceLineSource,
} from "./generated/timeline.js";
export { isVideo } from "./media.js";
export { ffmpegTime, formatTime, parseTime } from "./time.js";
export {
  CANVAS_SIZE_BY_ASPECT,
  DEFAULT_FPS,
  DEFAULT_TITLE_MS,
  DEFAULT_TRANSITION_MS,
  MUSIC_FADE_OUT_MS,
  VOICE_DUCK_DB,
  shotsToTimeline,
  type Aspect,
  type Shot,
  type ShotsOptions,
} from "./shots.js";
export const TIMELINE_SCHEMA_VERSION = 1;

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
