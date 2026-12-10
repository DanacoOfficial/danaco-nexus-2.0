// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/src/client.ts
// Responsibility:   Implements client.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { JmapMethodError, JmapNetworkError, JmapRequestError } from './errors.ts';
import { CAPABILITIES, type Id, type Session } from './types.ts';

/** Authorization header of every request; `forceRefresh` is set after a 401. */
export type AuthorizationProvider = (forceRefresh: boolean) => Promise<string>;

/** Bearer authorization from an access-token source. */
export function bearer(token: (forceRefresh: boolean) => Promise<string>): AuthorizationProvider {
  return async (forceRefresh) => `Bearer ${await token(forceRefresh)}`;
}

export interface JmapClientOptions {
  /** Session resource, for example `https://mail.danaco-nexus.pl/.well-known/jmap`. */
  sessionUrl: string;
  /**
   * Omitted when a same-origin backend adds credentials itself (the webmail BFF, ADR-0021); a 401 is
   * then final instead of triggering a token refresh.
   */
  authorization?: AuthorizationProvider;
  /** Extra headers on every request, for example the webmail's CSRF marker `x-requested-with`. */
  headers?: Record<string, string>;
  fetch?: typeof fetch;
  timeoutMs?: number;
  /** Serve every session URL from the origin of `sessionUrl` (loopback development, local proxies). */
  sameOrigin?: boolean;
  /** Path prefix put before every rebased session URL (the webmail intermediary lives under `/bff`). */
  sameOriginPrefix?: string;
}

export type Invocation = [name: string, args: Record<string, unknown>, callId: string];

interface ResponseBody {
  methodResponses: Invocation[];
  sessionState: string;
  createdIds?: Record<Id, Id>;
}

/** Result reference (RFC 8620 §3.7): feeds a value from an earlier call of the same request. */
export interface ResultReference {
  resultOf: string;
  name: string;
  path: string;
}

export class MethodCall<Result> {
  private response: Invocation | undefined;

  constructor(
    readonly name: string,
    readonly callId: string,
  ) {}

  /** A reference to a JSON pointer inside this call's result, for use as `#argument` of a later call. */
  ref(path: string): ResultReference {
    return { resultOf: this.callId, name: this.name, path };
  }

  settle(response: Invocation | undefined): void {
    this.response = response;
  }

  /** The typed result; throws the method error the server answered for this call. */
  result(): Result {
    const response = this.response;
    if (!response) throw new JmapMethodError(this.name, 'noResponse', 'the server did not answer this call');
    const [name, args] = response;
    if (name === 'error') {
      throw new JmapMethodError(
        this.name,
        typeof args['type'] === 'string' ? args['type'] : 'serverFail',
        typeof args['description'] === 'string' ? args['description'] : null,
      );
    }
    return args as Result;
  }
}

/** Several method calls sent in one HTTP request and answered in order. */
export class Batch {
  private readonly calls: { invocation: Invocation; call: MethodCall<unknown> }[] = [];
  private readonly using = new Set<string>([CAPABILITIES.core]);

  constructor(private readonly client: JmapClient) {}

  call<Result>(
    name: string,
    args: Record<string, unknown>,
    capabilities: readonly string[] = [CAPABILITIES.mail],
  ): MethodCall<Result> {
    for (const capability of capabilities) this.using.add(capability);
    const callId = `c${this.calls.length}`;
    const call = new MethodCall<Result>(name, callId);
    this.calls.push({ invocation: [name, args, callId], call: call });
    return call;
  }

  async send(): Promise<Record<Id, Id>> {
    const body = await this.client.post({
      using: [...this.using],
      methodCalls: this.calls.map((entry) => entry.invocation),
    });
    // One call can yield several responses with its id: `onSuccessUpdateEmail` of EmailSubmission/set
    // appends an implicit Email/set (RFC 8621 §7.5). The call's own answer is the first one.
    const byId = new Map<string, Invocation>();
    for (const response of body.methodResponses) if (!byId.has(response[2])) byId.set(response[2], response);
    for (const entry of this.calls) entry.call.settle(byId.get(entry.call.callId));
    return body.createdIds ?? {};
  }
}

/** Resolves `{accountId}`, `{blobId}` and similar variables of the session URL templates (RFC 6570 level 1). */
export function expandTemplate(template: string, values: Record<string, string>): string {
  return template.replace(/\{([a-zA-Z]+)\}/g, (match, key: string) =>
    key in values ? encodeURIComponent(values[key] ?? '') : match,
  );
}

/** JMAP client of the web, desktop and mobile apps, without a cache (synchronisation: `@nexus/mail-sync`). */
export class JmapClient {
  private readonly fetchImpl: typeof fetch;
  private readonly timeoutMs: number;
  private session: Session | null = null;
  private active = 0;
  private readonly waiting: (() => void)[] = [];

  constructor(private readonly options: JmapClientOptions) {
    this.fetchImpl = options.fetch ?? ((input, init) => fetch(input, init));
    this.timeoutMs = options.timeoutMs ?? 30_000;
  }

  /** Sends one authenticated request; on 401 retries once with a refreshed token. */
  async authorizedFetch(url: string, init: RequestInit = {}, refreshed = false): Promise<Response> {
    const provider = this.options.authorization;
    const credentials = provider ? { authorization: await provider(refreshed) } : {};
    let response: Response;
    try {
      response = await this.fetchImpl(url, {
        ...init,
        headers: {
          ...this.options.headers,
          ...(init.headers as Record<string, string> | undefined),
          ...credentials,
        },
        signal: init.signal ?? AbortSignal.timeout(this.timeoutMs),
      });
    } catch (error) {
      throw new JmapNetworkError(error);
    }
    if (response.status === 401 && provider && !refreshed) return this.authorizedFetch(url, init, true);
    return response;
  }

  private static async failure(response: Response): Promise<JmapRequestError> {
    const text = await response.text().catch(() => '');
    let problem: { type?: unknown; detail?: unknown } = {};
    try {
      problem = JSON.parse(text) as typeof problem;
    } catch {
      problem = {};
    }
    return new JmapRequestError(
      response.status,
      typeof problem.type === 'string' ? problem.type : `http${response.status}`,
      typeof problem.detail === 'string' ? problem.detail : null,
    );
  }

  /** Moves an advertised URL (or URL template) onto the session origin when `sameOrigin` is set. */
  private rebase(url: string): string {
    if (!this.options.sameOrigin) return url;
    const origin = new URL(this.options.sessionUrl).origin;
    return url.replace(/^[a-z][a-z0-9+.-]*:\/\/[^/]+/i, `${origin}${this.options.sameOriginPrefix ?? ''}`);
  }

  async connect(force = false): Promise<Session> {
    if (this.session && !force) return this.session;
    const response = await this.authorizedFetch(this.options.sessionUrl, { method: 'GET' });
    if (!response.ok) throw await JmapClient.failure(response);
    const session = (await response.json()) as Session;
    this.session = {
      ...session,
      apiUrl: this.rebase(session.apiUrl),
      uploadUrl: this.rebase(session.uploadUrl),
      downloadUrl: this.rebase(session.downloadUrl),
      eventSourceUrl: this.rebase(session.eventSourceUrl),
    };
    return this.session;
  }

  /** Primary account for a capability (mail by default). */
  async accountId(capability: string = CAPABILITIES.mail): Promise<Id> {
    const session = await this.connect();
    const id = session.primaryAccounts[capability];
    if (!id) throw new JmapRequestError(403, 'accountNotFound', `no account supports ${capability}`);
    return id;
  }

  /**
   * Every account of the session offering a capability — the user's own first, then accounts shared
   * with the user (delegated mailboxes, `isPersonal: false`).
   */
  async accounts(
    capability: string = CAPABILITIES.mail,
  ): Promise<{ id: Id; name: string; personal: boolean }[]> {
    const session = await this.connect();
    return Object.entries(session.accounts)
      .filter(([, account]) => capability in account.accountCapabilities)
      .map(([id, account]) => ({ id, name: account.name, personal: account.isPersonal }))
      .sort((a, b) => Number(b.personal) - Number(a.personal) || a.name.localeCompare(b.name));
  }

  private async limited<T>(limit: number, task: () => Promise<T>): Promise<T> {
    while (this.active >= Math.max(1, limit)) {
      await new Promise<void>((resolve) => this.waiting.push(resolve));
    }
    this.active += 1;
    try {
      return await task();
    } finally {
      this.active -= 1;
      this.waiting.shift()?.();
    }
  }

  async post(body: { using: string[]; methodCalls: Invocation[] }): Promise<ResponseBody> {
    const session = await this.connect();
    // Beyond maxConcurrentRequests Stalwart answers 400.
    const limit = session.capabilities[CAPABILITIES.core].maxConcurrentRequests;
    const result = await this.limited(limit, async () => {
      const response = await this.authorizedFetch(session.apiUrl, {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify(body),
      });
      if (!response.ok) throw await JmapClient.failure(response);
      return (await response.json()) as ResponseBody;
    });
    // A changed session state means capabilities or accounts changed; the next call reloads it.
    if (result.sessionState !== session.state) this.session = null;
    return result;
  }

  batch(): Batch {
    return new Batch(this);
  }

  /** One method call in its own request. */
  async call<Result>(
    name: string,
    args: Record<string, unknown>,
    capabilities?: readonly string[],
  ): Promise<Result> {
    const batch = this.batch();
    const call = batch.call<Result>(name, args, capabilities);
    await batch.send();
    return call.result();
  }

  async upload(
    accountId: Id,
    data: Blob | Uint8Array,
    type: string,
    signal?: AbortSignal,
  ): Promise<{ blobId: Id; type: string; size: number }> {
    const session = await this.connect();
    const response = await this.authorizedFetch(expandTemplate(session.uploadUrl, { accountId }), {
      method: 'POST',
      headers: { 'content-type': type },
      body: data as BodyInit,
      ...(signal ? { signal } : {}),
    });
    if (!response.ok) throw await JmapClient.failure(response);
    return (await response.json()) as { blobId: Id; type: string; size: number };
  }

  async downloadUrl(accountId: Id, blobId: Id, name: string, type: string): Promise<string> {
    const session = await this.connect();
    return expandTemplate(session.downloadUrl, { accountId, blobId, name, type });
  }

  async download(accountId: Id, blobId: Id, name: string, type: string): Promise<Response> {
    const response = await this.authorizedFetch(await this.downloadUrl(accountId, blobId, name, type));
    if (!response.ok) throw await JmapClient.failure(response);
    return response;
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
