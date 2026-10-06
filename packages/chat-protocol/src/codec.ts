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
