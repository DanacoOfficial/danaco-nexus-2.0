// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/src/problems.ts
// Responsibility:   Implements problems.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { loadJson } from "./contracts-data.js";

export const PROBLEM_MEDIA_TYPE = "application/problem+json";
const COMMON_FIELDS = ["type", "title", "status", "detail", "instance", "request_id"] as const;

interface ExtensionSpec {
  required?: boolean;
  internal_only?: boolean;
  enum?: unknown[];
}
interface ProblemEntry {
  type: string;
  status: number;
  title: string;
  extensions: Record<string, ExtensionSpec>;
}
interface ProblemCatalogFile {
  type_base_url: string;
  types: ProblemEntry[];
}

export class UnknownProblemType extends Error {}

export function problemCatalog(): Map<string, ProblemEntry> {
  return new Map(loadJson<ProblemCatalogFile>("problems.json").types.map((e) => [e.type, e]));
}

export const typeUrl = (code: string): string =>
  loadJson<ProblemCatalogFile>("problems.json").type_base_url + code;

function checkExtensions(entry: ProblemEntry, extensions: Record<string, unknown>, internal: boolean): void {
  for (const [name, value] of Object.entries(extensions)) {
    const spec = entry.extensions[name];
    if (spec === undefined || (spec.internal_only === true && !internal)) {
      throw new Error(`rozszerzenie '${name}' niedozwolone dla typu '${entry.type}'`);
    }
    if (spec.enum !== undefined && !spec.enum.includes(value)) {
      throw new Error(`wartość '${String(value)}' pola '${name}' spoza ${JSON.stringify(spec.enum)}`);
    }
  }
  const missing = Object.entries(entry.extensions)
    .filter(([name, spec]) => spec.required === true && !(name in extensions))
    .map(([name]) => name);
  if (missing.length > 0) {
    throw new Error(`brak wymaganych rozszerzeń typu '${entry.type}': ${missing.join(", ")}`);
  }
}

export interface ProblemOptions {
  internal?: boolean;
}

/** Błąd domenowy mapowany na problem+json; `instance` i `request_id` dodaje warstwa HTTP. */
export class ProblemError extends Error {
  readonly status: number;
  readonly extensions: Record<string, unknown>;

  constructor(
    readonly code: string,
    detail: string,
    extensions: Record<string, unknown> = {},
    options: ProblemOptions = {},
  ) {
    super(detail);
    const entry = problemCatalog().get(code);
    if (entry === undefined) throw new UnknownProblemType(code);
    checkExtensions(entry, extensions, options.internal === true);
    this.status = entry.status;
    this.extensions = { ...extensions };
  }

  document(instance: string, requestId: string | null): Record<string, unknown> {
    const entry = problemCatalog().get(this.code) as ProblemEntry;
    return {
      type: typeUrl(this.code),
      title: entry.title,
      status: this.status,
      detail: this.message,
      instance,
      request_id: requestId,
      ...this.extensions,
    };
  }

  headers(): Record<string, string> {
    const headers: Record<string, string> = { "Content-Type": PROBLEM_MEDIA_TYPE };
    const delay = this.extensions["retry_after_seconds"];
    if (delay !== undefined) headers["Retry-After"] = String(delay);
    return headers;
  }
}

/** Odpowiedź 500 bez treści wyjątku; pełny wyjątek trafia wyłącznie do dziennika z `request_id`. */
export const internalError = (): ProblemError =>
  new ProblemError("internal-error", "Coś poszło nie tak po naszej stronie. Spróbuj ponownie za chwilę.");

/** Zwraca naruszenia kontraktu problem+json (pusta lista, gdy dokument jest poprawny). */
export function checkProblemDocument(document: Record<string, unknown>): string[] {
  const issues = COMMON_FIELDS.filter((field) => !(field in document)).map((f) => `brak pola ${f}`);
  const url = String(document["type"] ?? "");
  const base = loadJson<ProblemCatalogFile>("problems.json").type_base_url;
  const entry = url.startsWith(base) ? problemCatalog().get(url.slice(base.length)) : undefined;
  if (entry === undefined) return [...issues, `typ spoza katalogu: ${url}`];
  if (document["status"] !== entry.status) issues.push(`status ${String(document["status"])} zamiast ${entry.status}`);
  if (document["title"] !== entry.title) issues.push("title różni się od katalogu");
  if (!document["request_id"]) issues.push("pusty request_id");
  return issues;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
