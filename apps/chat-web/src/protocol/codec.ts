// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/protocol/codec.ts
// Responsibility:   Implements codec.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import {
  MAX_CLIENT_FRAME_BYTES,
  PROTOCOL_VERSION,
  SERVER_FRAME_TYPES,
  type ClientFrame,
  type ServerFrame,
} from "./frames.ts";

export class ProtocolError extends Error {}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function parseJson(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    throw new ProtocolError("Ramka nie jest poprawnym JSON.");
  }
}

export function encodeFrame(frame: ClientFrame): string {
  const text = JSON.stringify(frame);
  if (new TextEncoder().encode(text).length > MAX_CLIENT_FRAME_BYTES) {
    throw new ProtocolError("Ramka przekracza dopuszczalny rozmiar 64 KiB.");
  }
  return text;
}

/** Sprawdza kopertę (wersję, typ, obecność danych); pól danych poszczególnych typów nie waliduje. */
export function decodeFrame(text: string): ServerFrame {
  const parsed = parseJson(text);
  if (!isRecord(parsed) || parsed["v"] !== PROTOCOL_VERSION) {
    throw new ProtocolError("Nieobsługiwana wersja protokołu.");
  }
  const type = parsed["type"];
  if (typeof type !== "string" || !SERVER_FRAME_TYPES.has(type)) {
    throw new ProtocolError("Nieznany typ ramki.");
  }
  if (!isRecord(parsed["data"])) {
    throw new ProtocolError("Ramka nie zawiera danych.");
  }
  return parsed as unknown as ServerFrame;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
