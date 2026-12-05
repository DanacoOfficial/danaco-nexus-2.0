// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/badge.ts
// Responsibility:   Implements badge.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type TemplateResult } from "lit";
import { defineElement, NxElement } from "../base/nx-element.ts";
import { renderIcon, spinner, type IconValue, type Tone } from "../base/template.ts";

const MAX_COUNT = 99;

/** Plakietka statusu; z `count` jest licznikiem (powyżej 99 pokazuje „99+”). */
export class NxBadge extends NxElement {
  static override properties = {
    tone: { type: String },
    icon: {},
    dot: { type: Boolean },
    count: { type: Number },
    loading: { type: Boolean },
  };

  declare tone: Tone;
  declare icon: IconValue;
  declare dot: boolean;
  declare count: number | undefined;
  declare loading: boolean;

  constructor() {
    super();
    this.tone = "neutral";
    this.dot = false;
    this.loading = false;
  }

  override render(): TemplateResult {
    if (this.count !== undefined) {
      return html`<span class="nx-badge" data-count=""
        >${this.count > MAX_COUNT ? `${String(MAX_COUNT)}+` : this.count}</span
      >`;
    }
    const showDot = this.dot && !this.icon && !this.loading;
    return html`<span class="nx-badge" data-tone=${this.tone}
      >${this.loading ? spinner() : renderIcon(this.icon)}${
        showDot ? html`<span class="nx-badge__dot"></span>` : nothing
      }${this.slotted()}</span
    >`;
  }
}

/** Element jest etykietą interaktywną: filtrem z możliwością usunięcia (`nx-remove`). */
export class NxTag extends NxElement {
  static override properties = {
    label: { type: String },
    icon: {},
    active: { type: Boolean },
    pressable: { type: Boolean },
    removable: { type: Boolean },
    removeLabel: { type: String, attribute: "remove-label" },
    disabled: { type: Boolean },
  };

  declare label: string;
  declare icon: IconValue;
  declare active: boolean;
  declare pressable: boolean;
  declare removable: boolean;
  declare removeLabel: string;
  declare disabled: boolean;

  constructor() {
    super();
    this.label = "";
    this.active = false;
    this.pressable = false;
    this.removable = false;
    this.removeLabel = "";
    this.disabled = false;
  }

  #remove(): void {
    this.emit("nx-remove");
  }

  override render(): TemplateResult {
    return html`<span class="nx-tag" data-active=${this.active ? "true" : nothing}>
      <button
        type="button"
        class="nx-tag__button nx-focusable"
        aria-pressed=${this.pressable ? String(this.active) : nothing}
        ?disabled=${this.disabled}
        @click=${() => {
          this.emit("nx-press");
        }}
        @keydown=${(event: KeyboardEvent) => {
          if (event.key === "Backspace" && this.removable) this.#remove();
        }}
      >
        ${renderIcon(this.icon, 14)}${this.label}
      </button>
      ${
        this.removable
          ? html`<nx-icon-button
              icon="close"
              label=${this.removeLabel || `Usuń: ${this.label}`}
              size="sm"
              hide-tooltip
              ?disabled=${this.disabled}
              @click=${() => {
                this.#remove();
              }}
            ></nx-icon-button>`
          : nothing
      }
    </span>`;
  }
}

defineElement("nx-badge", NxBadge);
defineElement("nx-tag", NxTag);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
