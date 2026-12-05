// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/src/service-auth.ts
// Responsibility:   Implements service-auth.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { randomUUID } from "node:crypto";
import { importPKCS8, SignJWT } from "jose";
import { postForm, type JsonObject } from "./http-transport.js";
import { audienceFor, internalScope } from "./scopes.js";

export const ASSERTION_TYPE = "urn:ietf:params:oauth:client-assertion-type:jwt-bearer";
export const ASSERTION_LIFETIME_SECONDS = 60;
export const CACHE_MARGIN_SECONDS = 60;

export type FormTransport = (url: string, form: Record<string, string>) => Promise<JsonObject>;

export class ServiceTokenError extends Error {}

export interface ServiceTokenClientOptions {
  clientId: string;
  privateKeyPem: string;
  keyId: string;
  tokenUrl: string;
  transport?: FormTransport;
  clock?: () => number;
}

/** Pobiera i pamięta tokeny usługi: jeden na odbiorcę, do 60 s przed wygaśnięciem. */
export class ServiceTokenClient {
  private readonly cache = new Map<string, { value: string; expiresAt: number }>();
  private readonly transport: FormTransport;
  private readonly clock: () => number;

  constructor(private readonly options: ServiceTokenClientOptions) {
    this.transport = options.transport ?? postForm;
    this.clock = options.clock ?? (() => Date.now() / 1000);
  }

  async buildAssertion(): Promise<string> {
    const now = Math.floor(this.clock());
    const key = await importPKCS8(this.options.privateKeyPem, "ES256");
    return new SignJWT({})
      .setProtectedHeader({ alg: "ES256", kid: this.options.keyId })
      .setIssuer(this.options.clientId)
      .setSubject(this.options.clientId)
      .setAudience(this.options.tokenUrl)
      .setIssuedAt(now)
      .setExpirationTime(now + ASSERTION_LIFETIME_SECONDS)
      .setJti(randomUUID())
      .sign(key);
  }

  async tokenFor(serviceId: string): Promise<string> {
    const cached = this.cache.get(serviceId);
    if (cached !== undefined && this.clock() < cached.expiresAt - CACHE_MARGIN_SECONDS) return cached.value;
    const response = await this.transport(this.options.tokenUrl, {
      grant_type: "client_credentials",
      client_assertion_type: ASSERTION_TYPE,
      client_assertion: await this.buildAssertion(),
      scope: internalScope(serviceId),
      resource: audienceFor(serviceId),
    });
    const token = response["access_token"];
    const lifetime = response["expires_in"];
    if (typeof token !== "string" || typeof lifetime !== "number") {
      throw new ServiceTokenError("odpowiedź punktu tokenów bez access_token albo expires_in");
    }
    this.cache.set(serviceId, { value: token, expiresAt: this.clock() + lifetime });
    return token;
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
