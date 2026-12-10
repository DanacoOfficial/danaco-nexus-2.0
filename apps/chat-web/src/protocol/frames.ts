// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/protocol/frames.ts
// Responsibility:   Implements frames.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
export const PROTOCOL_VERSION = 1;
export const MAX_CLIENT_FRAME_BYTES = 64 * 1024;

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

export interface TypingData {
  conversation_id: string;
  state: string;
  /** Pole podaje piszące konto w ramkach serwera; klient go nie wysyła. */
  user_id?: string;
}

export type HelloFrame = Frame<
  "hello",
  { resume_from?: string; client: { name: string; version: string }; token?: string }
>;
export type SendFrame = Frame<
  "send",
  {
    conversation_id: string;
    client_msg_id: string;
    body: string;
    reply_to_id?: string;
    attachment_ids?: string[];
    mentions?: string[];
  }
>;
export type ReadFrame = Frame<"read", { conversation_id: string; seq: number }>;
export type PingFrame = Frame<"ping", Record<string, never>>;
export type ReauthFrame = Frame<"reauth", { token: string }>;
export type TypingFrame = Frame<"typing", TypingData>;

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

export type ClientFrame =
  | HelloFrame
  | SendFrame
  | ReadFrame
  | PingFrame
  | ReauthFrame
  | TypingFrame;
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

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
