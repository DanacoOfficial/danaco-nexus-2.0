// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/agent-web/src/api/problem.ts
// Responsibility:   Implements problem.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

/** Interfejs opisuje problem RFC 9457 zwracany przez API Nexus Agent. */
export interface Problem {
  status: number;
  code: string;
  title: string;
  detail: string;
  retryAfterSeconds: number | undefined;
}

/** Klasa reprezentuje błąd żądania do API i przechowuje odczytany opis problemu. */
export class ApiError extends Error {
  readonly problem: Problem;

  constructor(problem: Problem) {
    super(problem.detail || problem.title);
    this.name = "ApiError";
    this.problem = problem;
  }

  get status(): number {
    return this.problem.status;
  }
}

const FALLBACK_DETAIL: Readonly<Record<number, string>> = {
  401: "Sesja wygasła. Zaloguj się ponownie.",
  403: "Brak uprawnień do tej operacji.",
  404: "Nie znaleziono elementu.",
  409: "Element został zmieniony w międzyczasie. Odśwież widok.",
  413: "Plik jest za duży.",
  429: "Za dużo żądań. Spróbuj ponownie za chwilę.",
  503: "Usługa jest chwilowo niedostępna. Spróbuj ponownie za chwilę.",
};

function codeFromType(type: unknown): string {
  if (typeof type !== "string" || type === "") return "unknown";
  const tail = type.split("/").pop();
  return tail === undefined || tail === "" ? "unknown" : tail;
}

function text(value: unknown): string {
  return typeof value === "string" ? value : "";
}

/** Funkcja odczytuje problem z odpowiedzi; treść inna niż JSON daje opis zastępczy według statusu. */
export async function readProblem(response: Response): Promise<Problem> {
  let body: Record<string, unknown> = {};
  try {
    const parsed: unknown = await response.json();
    if (parsed !== null && typeof parsed === "object") body = parsed as Record<string, unknown>;
  } catch {
    body = {};
  }
  const retry = body["retry_after_seconds"];
  const detail = text(body["detail"]) || FALLBACK_DETAIL[response.status] || "Operacja nie powiodła się.";
  return {
    status: response.status,
    code: codeFromType(body["type"]),
    title: text(body["title"]) || "Błąd",
    detail,
    retryAfterSeconds: typeof retry === "number" ? retry : undefined,
  };
}

/** Funkcja zwraca komunikat błędu do pokazania użytkownikowi. */
export function messageOf(error: unknown): string {
  if (error instanceof ApiError) return error.problem.detail;
  if (error instanceof TypeError) return "Brak połączenia z serwerem. Sprawdź sieć i spróbuj ponownie.";
  return "Operacja nie powiodła się.";
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
