export const PROTOCOL_VERSION = 1;

export const EVENT_KINDS = [
  "message.sent",
  "message.edited",
  "message.deleted",
  "member.added",
  "member.removed",
  "conversation.updated",
  "receipt.updated",
] as const;

export type EventKind = (typeof EVENT_KINDS)[number];
export type PresenceState = "online" | "away" | "offline";
export type ResyncReason = "stream_trimmed" | "stream_lost";

export interface Frame<Type extends string, Data> {
  v: typeof PROTOCOL_VERSION;
  type: Type;
  id?: string;
  data: Data;
}

export type TypingFrame = Frame<"typing", { conversation_id: string; state: string }>;
export type ReadyFrame = Frame<
  "ready",
  { connection_id: string; session_resumed: boolean; heartbeat_s: number }
>;
export type AckFrame = Frame<"ack", { client_msg_id: string; message_id: string; seq: number }>;
export type EventFrame = Frame<
  "event",
  { stream_id: string; kind: EventKind; conversation_id: string; seq: number; payload: unknown }
>;
export type PresenceFrame = Frame<
  "presence",
  { user_id: string; state: PresenceState; last_seen_at: string | null }
>;
export type PongFrame = Frame<"pong", Record<string, never>>;
export type ResyncRequiredFrame = Frame<"resync_required", { reason: ResyncReason }>;
export type ErrorFrame = Frame<"error", { code: string; detail: string }>;

export type ServerFrame =
  | ReadyFrame
  | AckFrame
  | EventFrame
  | PresenceFrame
  | PongFrame
  | ResyncRequiredFrame
  | ErrorFrame
  | TypingFrame;

export const SERVER_FRAME_TYPES: ReadonlySet<string> = new Set([
  "ready",
  "ack",
  "event",
  "presence",
  "pong",
  "resync_required",
  "error",
  "typing",
]);
