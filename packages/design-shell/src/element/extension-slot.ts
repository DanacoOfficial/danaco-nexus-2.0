// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/element/extension-slot.ts
// Responsibility:   Implements extension-slot.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type TemplateResult } from "lit";
import { iconNames } from "@nexus/design-icons/lit";
import { NxElement } from "@nexus/design-lit";
import {
  activeExtensions,
  appIdFromContext,
  getShellSnapshot,
  invokeExtension,
  navigate,
  pl,
  premiumTarget,
  sendFunnelEvent,
  slotMode,
  subscribeShell,
  type ExtensionDeclaration,
  type Placement,
  type ShellContext,
  type ShellExtension,
} from "../core/index.ts";
import { define } from "./define.ts";

const MAX_TOOLBAR_ITEMS = 3;
const KNOWN_ICONS: ReadonlySet<string> = new Set(iconNames);

interface RunState {
  eventsUrl: string | null;
}

/**
 * Element jest punktem rozszerzenia Premium w Lit: bywa aktywny, bywa zaślepką (`teaser`) albo nie ma potomków
 * (`hidden`). Element stoi w drzewie aplikacji, ale w Free nie ma w nim żadnego węzła.
 */
export class NxExtensionSlot extends NxElement {
  static override properties = {
    point: { type: String },
    placement: { type: String },
    contextType: { type: String, attribute: "context-type" },
    contextId: { type: String, attribute: "context-id" },
    context: { attribute: false },
    declaration: { attribute: false },
    teaserLabel: { type: String, attribute: "teaser-label" },
    headingLevel: { type: Number, attribute: "heading-level" },
    snapshot: { state: true },
    run: { state: true },
  };

  static override projectsContent = false;

  declare point: string;
  declare placement: Placement;
  declare contextType: string;
  declare contextId: string;
  declare context: ShellContext | null;
  declare declaration: ExtensionDeclaration | undefined;
  declare teaserLabel: string;
  declare headingLevel: number;
  declare snapshot: ReturnType<typeof getShellSnapshot>;
  declare run: RunState | null;
  #unsubscribe: (() => void) | null = null;

  constructor() {
    super();
    this.point = "";
    this.placement = "toolbar";
    this.contextType = "";
    this.contextId = "";
    this.context = null;
    this.teaserLabel = pl.extension.premiumBadge;
    this.headingLevel = 2;
    this.snapshot = getShellSnapshot();
    this.run = null;
  }

  override connectedCallback(): void {
    super.connectedCallback();
    this.snapshot = getShellSnapshot();
    this.#unsubscribe = subscribeShell((snapshot) => {
      this.snapshot = snapshot;
    });
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    this.#unsubscribe?.();
    this.#unsubscribe = null;
  }

  #resolved(): ShellContext | null {
    return this.context ?? this.snapshot.context;
  }

  #app(): string | null {
    return this.snapshot.currentApp ?? appIdFromContext(this.#resolved());
  }

  protected override updated(): void {
    const declaration = this.declaration;
    const app = this.#app();
    if (declaration === undefined || app === null) return;
    if (slotMode(this.point, this.#resolved(), declaration) === "teaser") {
      void sendFunnelEvent(app, declaration, "viewed");
    }
  }

  #invoke(entry: ShellExtension): void {
    const context = this.#resolved();
    const app = this.#app();
    if (context === null || app === null) return;
    const resource = { app, type: this.contextType, id: this.contextId };
    const detail = { extensionId: entry.id, point: this.point, context: resource };
    if (!this.emit("nexus-extension-invoke", detail)) return;
    void invokeExtension({ entry, context, resource }).then((result) => {
      if (result.kind === "accepted") this.run = { eventsUrl: result.eventsUrl };
      else if (result.kind === "error") this.run = { eventsUrl: null };
    });
  }

  #activate(declaration: ExtensionDeclaration): void {
    const app = this.#app();
    const target = premiumTarget(this.#resolved(), declaration.id);
    const sent = app === null ? Promise.resolve() : sendFunnelEvent(app, declaration, "activated");
    void sent.then(() => {
      if (target !== null) navigate(target);
    });
  }

  #button(entry: ShellExtension, variant: string): TemplateResult {
    return html`<nx-button
      size="sm"
      variant=${variant}
      icon-start=${KNOWN_ICONS.has(entry.icon) ? entry.icon : nothing}
      @click=${() => {
        this.#invoke(entry);
      }}
      >${entry.label}</nx-button
    >`;
  }

  #items(entries: ShellExtension[]): TemplateResult {
    if (this.placement === "dashboard_card") {
      return html`<div
          class="nx-extension-slot__title"
          role="heading"
          aria-level=${this.headingLevel}
        >
          ${pl.extension.dashboardCardTitle}
        </div>
        ${entries.slice(0, MAX_TOOLBAR_ITEMS).map((entry) => this.#button(entry, "secondary"))}`;
    }
    if (this.placement === "context_menu") {
      return html`<div role="group" aria-label=${pl.extension.separator}>
        <span class="nx-extension-slot__separator" aria-hidden="true"
          >${pl.extension.separator}</span
        >
        ${entries.map(
          (entry) =>
            html`<button
              type="button"
              role="menuitem"
              class="nx-menu__item nx-focusable"
              @click=${() => {
                this.#invoke(entry);
              }}
            >
              ${entry.label}
            </button>`,
        )}
      </div>`;
    }
    const toolbar = this.placement === "toolbar";
    const visible = toolbar ? entries.slice(0, MAX_TOOLBAR_ITEMS) : entries;
    const overflow = toolbar ? entries.slice(MAX_TOOLBAR_ITEMS) : [];
    const items = overflow.map((entry) => ({
      id: entry.id,
      label: entry.label,
      onSelect: () => {
        this.#invoke(entry);
      },
    }));
    return html`${visible.map((entry) => this.#button(entry, toolbar ? "ghost" : "secondary"))}
    ${
      overflow.length > 0
        ? html`<nx-menu label=${pl.extension.more} .items=${items}
            ><nx-button slot="trigger" size="sm" variant="ghost"
              >${pl.extension.more}</nx-button
            ></nx-menu
          >`
        : nothing
    }`;
  }

  #teaser(declaration: ExtensionDeclaration): TemplateResult {
    return html`<nx-button
      size="sm"
      data-testid="trigger"
      @click=${() => {
        this.#activate(declaration);
      }}
      ><span class="nx-extension-teaser"
        >${this.teaserLabel}<span class="nx-badge" data-tone="ai"
          >${pl.extension.premiumBadge}</span
        ></span
      ></nx-button
    >`;
  }

  override render(): TemplateResult | typeof nothing {
    const context = this.#resolved();
    const mode = slotMode(this.point, context, this.declaration);
    if (mode === "hidden") return nothing;
    const declaration = this.declaration;
    return html`<div
        class="nx-extension-slot"
        data-point=${this.point}
        data-placement=${this.placement}
        data-mode=${mode}
      >
        ${
          mode === "teaser" && declaration !== undefined
            ? this.#teaser(declaration)
            : this.#items(activeExtensions(this.point, context))
        }
      </div>
      ${
        this.run === null
          ? nothing
          : html`<nx-extension-result
              closable
              heading-level=${this.headingLevel}
              .eventsUrl=${this.run.eventsUrl}
              @nexus-extension-result-close=${() => {
                this.run = null;
              }}
            ></nx-extension-result>`
      }`;
  }
}

define("nx-extension-slot", NxExtensionSlot);

declare global {
  interface HTMLElementTagNameMap {
    "nx-extension-slot": NxExtensionSlot;
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
