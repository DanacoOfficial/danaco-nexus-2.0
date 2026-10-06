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
