// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/app-contract-ts/test/reference-slot.ts
// Responsibility:   Implements reference-slot.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { JSDOM } from "jsdom";
import type { MountedSlot, SlotHarness, SlotMountOptions, SlotTab, TabEnvironment } from "../src/testing/index.js";

/** Naruszenia wprowadzane celowo, by sprawdzić, że zestaw testów kontraktowych je wykrywa. */
export type Defect =
  | "hidden-leaves-wrapper"
  | "viewed-on-every-mount"
  | "session-id-per-request"
  | "session-shared-between-tabs"
  | "teaser-without-badge"
  | "teaser-calls-service"
  | "offer-without-from"
  | "no-activated-event"
  | "funnel-failure-blocks-navigation"
  | "premium-double-post"
  | "no-idempotency-key"
  | "no-invoke-event"
  | "ignores-prevent-default"
  | "trusts-extensions-for-free"
  | "shows-without-service";

const SESSION_KEY = "nexus:slot:session";

const sharedValues = new Map<string, string>();
const sharedStorage: Pick<Storage, "getItem" | "setItem"> = {
  getItem: (key) => sharedValues.get(key) ?? null,
  setItem: (key, value) => void sharedValues.set(key, value),
};

function randomId(): string {
  return crypto.randomUUID();
}

function funnelRequest(env: TabEnvironment, options: SlotMountOptions, sessionId: string, kind: string): Promise<Response> {
  const { declaration, currentApp, appOrigin } = options;
  return env.fetch(new URL(`/api/${currentApp}/v1/premium-extension-events`, appOrigin).toString(), {
    method: "POST",
    credentials: "include",
    headers: { "content-type": "application/json", "x-nexus-request": "1" },
    body: JSON.stringify({ extension_id: declaration.id, kind, surface: declaration.place.surface, session_id: sessionId }),
  });
}

function findEntry(options: SlotMountOptions, defects: ReadonlySet<Defect>) {
  const { context, declaration } = options;
  const entry = context.extensions.find((candidate) => candidate.point === declaration.id);
  if (!entry) return undefined;
  if (defects.has("trusts-extensions-for-free")) return entry;
  if (context.plan !== "premium") return undefined;
  if (!defects.has("shows-without-service") && !context.services.includes(entry.service)) return undefined;
  return entry;
}

class ReferenceTab implements SlotTab {
  readonly document: Document;
  private readonly dom = new JSDOM("<!doctype html><body></body>", { url: "https://tab.invalid/" });

  constructor(
    private readonly env: TabEnvironment,
    private readonly defects: ReadonlySet<Defect>,
  ) {
    this.document = this.dom.window.document;
  }

  private storage(): Pick<Storage, "getItem" | "setItem"> {
    return this.defects.has("session-shared-between-tabs") ? sharedStorage : this.dom.window.sessionStorage;
  }

  private sessionId(): string {
    const storage = this.storage();
    const existing = this.defects.has("session-id-per-request") ? null : storage.getItem(SESSION_KEY);
    if (existing) return existing;
    const created = randomId();
    storage.setItem(SESSION_KEY, created);
    return created;
  }

  async mount(options: SlotMountOptions): Promise<MountedSlot> {
    const host = this.document.createElement("div");
    this.document.body.append(host);
    const entry = findEntry(options, this.defects);
    if (entry) this.renderActive(host, options, entry);
    else if (options.declaration.free_behavior === "teaser") await this.renderTeaser(host, options);
    else if (this.defects.has("hidden-leaves-wrapper")) host.append(this.document.createElement("span"));
    return this.handle(host);
  }

  private handle(host: HTMLElement): MountedSlot {
    return {
      host,
      itemCount: () => host.querySelectorAll("button").length,
      press: async (index) => {
        const button = host.querySelectorAll("button")[index];
        if (!button) throw new Error("Brak pozycji do wyboru");
        button.click();
        await this.settle();
      },
      unmount: () => host.remove(),
    };
  }

  private pending: Promise<unknown>[] = [];

  private async settle(): Promise<void> {
    await Promise.allSettled(this.pending);
    this.pending = [];
  }

  private async renderTeaser(host: HTMLElement, options: SlotMountOptions): Promise<void> {
    const button = this.document.createElement("button");
    button.textContent = "Odblokuj to działanie";
    if (!this.defects.has("teaser-without-badge")) {
      const badge = this.document.createElement("span");
      badge.textContent = "Premium";
      button.append(badge);
    }
    host.append(button);
    button.addEventListener("click", () => this.pending.push(this.activateTeaser(options)));
    const storage = this.storage();
    const key = `nexus:slot:viewed:${options.declaration.id}`;
    if (storage.getItem(key) && !this.defects.has("viewed-on-every-mount")) return;
    storage.setItem(key, "1");
    await this.reportFunnel(options, "viewed");
  }

  private async reportFunnel(options: SlotMountOptions, kind: string): Promise<void> {
    try {
      await funnelRequest(this.env, options, this.sessionId(), kind);
    } catch (error) {
      if (this.defects.has("funnel-failure-blocks-navigation")) throw error;
    }
    if (this.defects.has("teaser-calls-service")) {
      const service = options.context.apps.find((app) => app.kind === "premium");
      if (service) await this.env.fetch(new URL("/api/agent/v1/actions", service.url).toString(), { method: "POST" });
    }
  }

  private async activateTeaser(options: SlotMountOptions): Promise<void> {
    if (!this.defects.has("no-activated-event")) await this.reportFunnel(options, "activated");
    const offer = new URL(options.context.links.premium);
    if (!this.defects.has("offer-without-from")) offer.searchParams.set("from", options.declaration.id);
    this.env.navigate(offer.toString());
  }

  private renderActive(host: HTMLElement, options: SlotMountOptions, entry: NonNullable<ReturnType<typeof findEntry>>): void {
    const button = this.document.createElement("button");
    button.textContent = entry.label;
    host.append(button);
    button.addEventListener("click", () => this.pending.push(this.invoke(button, options, entry)));
  }

  private async invoke(button: HTMLElement, options: SlotMountOptions, entry: NonNullable<ReturnType<typeof findEntry>>): Promise<void> {
    const invoke = new this.dom.window.CustomEvent("nexus-extension-invoke", {
      bubbles: true,
      composed: true,
      cancelable: true,
      detail: { extensionId: entry.id, point: options.declaration.id, context: { app: options.currentApp, type: options.contextType, id: options.contextId } },
    });
    if (!this.defects.has("no-invoke-event")) button.dispatchEvent(invoke);
    if (invoke.defaultPrevented && !this.defects.has("ignores-prevent-default")) return;
    const times = this.defects.has("premium-double-post") ? 2 : 1;
    for (let attempt = 0; attempt < times; attempt += 1) await this.postAction(options, entry);
  }

  private async postAction(options: SlotMountOptions, entry: NonNullable<ReturnType<typeof findEntry>>): Promise<void> {
    const service = options.context.apps.find((app) => app.id === entry.service);
    if (!service) throw new Error("Brak usługi w context.apps");
    const headers: Record<string, string> = { "content-type": "application/json", "x-nexus-request": "1" };
    if (!this.defects.has("no-idempotency-key")) headers["idempotency-key"] = randomId();
    await this.env.fetch(new URL(entry.action.path, service.url).toString(), {
      method: entry.action.method,
      credentials: "include",
      headers,
      body: JSON.stringify({
        extension_id: entry.id,
        context: { app: options.currentApp, type: options.contextType, data: { [options.declaration.data[0]?.name ?? "id"]: options.contextId } },
        input: {},
      }),
    });
  }

  close(): void {
    this.dom.window.close();
  }
}

export function referenceHarness(defects: Defect[] = []): SlotHarness {
  const set = new Set(defects);
  return {
    name: defects.length === 0 ? "implementacja odniesienia (jsdom)" : `implementacja odniesienia z naruszeniem ${defects.join(", ")}`,
    openTab: async (environment) => new ReferenceTab(environment, set),
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
