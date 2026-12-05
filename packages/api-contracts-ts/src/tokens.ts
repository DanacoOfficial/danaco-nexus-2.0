// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/src/tokens.ts
// Responsibility:   Implements tokens.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { decodeProtectedHeader, errors, importJWK, jwtVerify, type JWK } from "jose";
import { getJson, type JsonObject } from "./http-transport.js";
import { ProblemError } from "./problems.js";
import { expandScopes } from "./scopes.js";

export const ALGORITHMS = ["ES256"];
export const JWKS_TTL_MS = 300_000;
export const ACCESS_TOKEN_TYPE = "at+jwt";

export interface TokenClaims {
  sub: string;
  clientId: string | null;
  audience: readonly string[];
  scopes: ReadonlySet<string>;
  raw: Record<string, unknown>;
}

export type JwksFetch = (url: string) => Promise<JsonObject>;

/** Pamięć podręczna JWKS; odświeża po TTL albo gdy brakuje `kid` (rotacja kluczy). */
export class JwksCache {
  private keys = new Map<string, JWK>();
  private loadedAt: number | null = null;

  constructor(
    private readonly url: string,
    private readonly fetchJwks: JwksFetch = getJson,
    private readonly ttlMs: number = JWKS_TTL_MS,
    private readonly clock: () => number = Date.now,
  ) {}

  private async refresh(): Promise<void> {
    const document = await this.fetchJwks(this.url);
    const keys = (document["keys"] as JWK[] | undefined) ?? [];
    this.keys = new Map(keys.flatMap((key) => (key.kid === undefined ? [] : [[key.kid, key] as const])));
    this.loadedAt = this.clock();
  }

  async keyFor(kid: string): Promise<JWK | undefined> {
    const expired = this.loadedAt === null || this.clock() - this.loadedAt > this.ttlMs;
    if (expired || !this.keys.has(kid)) await this.refresh();
    return this.keys.get(kid);
  }
}

const tokenInvalid = (detail: string): ProblemError =>
  new ProblemError("authentication-required", detail, { reason: "token_invalid" });

export interface TokenVerifierOptions {
  issuer: string;
  audience: string;
  jwks: JwksCache;
  leewaySeconds?: number;
}

export class TokenVerifier {
  constructor(private readonly options: TokenVerifierOptions) {}

  async verify(token: string): Promise<TokenClaims> {
    try {
      const header = decodeProtectedHeader(token);
      if (String(header.typ ?? "").toLowerCase() !== ACCESS_TOKEN_TYPE) {
        throw tokenInvalid("Nieprawidłowy typ tokenu.");
      }
      const jwk = await this.options.jwks.keyFor(header.kid ?? "");
      if (jwk === undefined) throw tokenInvalid("Nieznany klucz podpisu tokenu.");
      const { payload } = await jwtVerify(token, await importJWK(jwk, "ES256"), {
        algorithms: ALGORITHMS,
        issuer: this.options.issuer,
        audience: this.options.audience,
        clockTolerance: this.options.leewaySeconds ?? 0,
        requiredClaims: ["exp", "iat", "sub", "aud", "iss"],
      });
      return claimsFrom(payload as Record<string, unknown>);
    } catch (error) {
      if (error instanceof ProblemError) throw error;
      if (error instanceof errors.JOSEError || error instanceof TypeError) {
        throw tokenInvalid("Token jest nieważny albo wygasł.");
      }
      throw error;
    }
  }
}

function claimsFrom(claims: Record<string, unknown>): TokenClaims {
  const audience = claims["aud"];
  return {
    sub: String(claims["sub"]),
    clientId: typeof claims["client_id"] === "string" ? claims["client_id"] : null,
    audience: typeof audience === "string" ? [audience] : (audience as string[]),
    scopes: expandScopes(String(claims["scope"] ?? "").split(/\s+/).filter(Boolean)),
    raw: claims,
  };
}

export function requireScope(claims: TokenClaims, scope: string): void {
  if (!claims.scopes.has(scope)) {
    throw new ProblemError("forbidden", "Ta operacja wymaga uprawnienia, którego nie ma Twój token.", {
      required_scope: scope,
      reason: "scope",
    });
  }
}

export function bearerToken(authorization: string | null | undefined): string {
  const match = /^bearer\s+(\S+)\s*$/i.exec(authorization ?? "");
  if (match?.[1] === undefined) {
    throw new ProblemError("authentication-required", "Zaloguj się, aby kontynuować.", { reason: "session_missing" });
  }
  return match[1];
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
