import { randomUUID } from "node:crypto";

export const REQUEST_ID_HEADER = "X-Request-Id";
const PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;

export const newRequestId = (): string => randomUUID();

export const isValidRequestId = (value: unknown): value is string =>
  typeof value === "string" && PATTERN.test(value);

/** Zwraca identyfikator z żądania albo nadaje nowy, gdy brak go lub jest niepoprawny. */
export function resolveRequestId(headers: Record<string, string | undefined>): string {
  const name = Object.keys(headers).find((key) => key.toLowerCase() === REQUEST_ID_HEADER.toLowerCase());
  const candidate = name === undefined ? undefined : headers[name]?.trim().toLowerCase();
  return isValidRequestId(candidate) ? candidate : newRequestId();
}

export const responseHeaders = (requestId: string): Record<string, string> => ({
  [REQUEST_ID_HEADER]: requestId,
});
