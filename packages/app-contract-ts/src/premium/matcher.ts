// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/app-contract-ts/src/premium/matcher.ts
// Responsibility:   Implements matcher.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { posix } from "node:path";
import { readFileSync } from "node:fs";
import { Ajv2020 } from "ajv/dist/2020.js";
import { loadJson } from "../contracts-data.js";

export interface Target {
  id: string;
  host: string;
  base_path: string;
  api_prefix: string;
}

export interface TargetsDocument {
  schema_version: 1;
  actions_path: string;
  targets: Target[];
}

function normalizedPath(path: string): string {
  let decoded: string;
  try {
    decoded = decodeURIComponent(path);
  } catch {
    decoded = path;
  }
  const normalized = posix.normalize(decoded === "" ? "/" : decoded);
  return normalized.startsWith("/") ? normalized : `/${normalized}`;
}

function isUnder(path: string, prefix: string): boolean {
  const base = prefix.replace(/\/$/, "");
  return path === base || path.startsWith(`${base}/`);
}

export class EgressTargets {
  readonly targets: readonly Target[];

  constructor(document: unknown) {
    const validate = new Ajv2020({ allErrors: true, strict: false }).compile(
      loadJson("extensions/premium-targets.schema.json") as object,
    );
    if (!validate(document)) {
      const first = validate.errors?.[0];
      throw new Error(`premium-targets.json niezgodny ze schematem: ${first?.instancePath ?? ""} ${first?.message ?? ""}`.trim());
    }
    this.targets = (document as TargetsDocument).targets;
  }

  find(url: string): Target | undefined {
    const parsed = URL.parse(url);
    if (parsed === null) {
      return undefined;
    }
    const host = parsed.hostname.toLowerCase();
    const path = normalizedPath(parsed.pathname);
    return (
      this.targets.find((target) => isUnder(path, target.api_prefix)) ??
      this.targets.find((target) => host === target.host && (target.base_path === "" || isUnder(path, target.base_path)))
    );
  }
}

export function loadTargets(path: string): EgressTargets {
  return new EgressTargets(JSON.parse(readFileSync(path, "utf-8")));
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
