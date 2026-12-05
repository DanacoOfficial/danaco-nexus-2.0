// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/empty-state.ts
// Responsibility:   Implements empty-state.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type TemplateResult } from "lit";
import { defineElement, NxElement } from "../base/nx-element.ts";
import { renderIcon, type IconValue } from "../base/template.ts";

export type EmptyStateVariant = "empty" | "no-results" | "error" | "first-run";

export interface EmptyStateAction {
  label: string;
  icon?: IconValue;
  onSelect?: () => void;
}

type ActionKind = "primary" | "secondary" | "ai";

const DEFAULT_ICON: Record<EmptyStateVariant, string> = {
  empty: "folder",
  "no-results": "search",
  error: "status-error",
  "first-run": "ai-sparkle",
};

/** Pusty stan zawsze z następnym krokiem; działania zgłaszają też `nx-action` z rodzajem. */
export class NxEmptyState extends NxElement {
  static override properties = {
    variant: { type: String },
    icon: {},
    heading: { type: String },
    description: { type: String },
    headingLevel: { type: Number, attribute: "heading-level" },
    primaryAction: { attribute: false },
    secondaryAction: { attribute: false },
    aiAction: { attribute: false },
  };

  declare variant: EmptyStateVariant;
  declare icon: IconValue;
  declare heading: string;
  declare description: string;
  declare headingLevel: 2 | 3 | 4;
  declare primaryAction: EmptyStateAction | undefined;
  declare secondaryAction: EmptyStateAction | undefined;
  declare aiAction: EmptyStateAction | undefined;

  constructor() {
    super();
    this.variant = "empty";
    this.heading = "";
    this.description = "";
    this.headingLevel = 3;
  }

  #select(kind: ActionKind, action: EmptyStateAction): void {
    action.onSelect?.();
    this.emit("nx-action", kind);
  }

  #button(kind: ActionKind, action: EmptyStateAction | undefined): TemplateResult | typeof nothing {
    if (!action) return nothing;
    const variant = kind === "ai" ? "ai" : kind;
    const icon = action.icon ?? (kind === "ai" ? "ai-sparkle" : undefined);
    return html`<nx-button
      variant=${variant}
      .iconStart=${icon}
      @click=${() => {
        this.#select(kind, action);
      }}
      >${action.label}</nx-button
    >`;
  }

  #heading(): TemplateResult {
    const text = this.heading;
    if (this.headingLevel === 2) return html`<h2 class="nx-empty-state__title">${text}</h2>`;
    if (this.headingLevel === 4) return html`<h4 class="nx-empty-state__title">${text}</h4>`;
    return html`<h3 class="nx-empty-state__title">${text}</h3>`;
  }

  override render(): TemplateResult {
    const hasActions = this.primaryAction ?? this.secondaryAction ?? this.aiAction;
    return html`<div
      class="nx-empty-state"
      data-variant=${this.variant}
      role=${this.variant === "error" ? "alert" : nothing}
    >
      <span class="nx-empty-state__icon"
        >${renderIcon(this.icon || DEFAULT_ICON[this.variant], 24)}</span
      >
      ${this.#heading()}
      ${
        this.description
          ? html`<p class="nx-empty-state__description">${this.description}</p>`
          : nothing
      }
      ${
        hasActions
          ? html`<div class="nx-empty-state__actions">
              ${this.#button("primary", this.primaryAction)}${this.#button(
                "secondary",
                this.secondaryAction,
              )}${this.#button("ai", this.aiAction)}
            </div>`
          : nothing
      }
    </div>`;
  }
}

defineElement("nx-empty-state", NxEmptyState);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
