// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/toggles.ts
// Responsibility:   Implements toggles.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type TemplateResult } from "lit";
import { defineElement, nextId, NxElement } from "../base/nx-element.ts";
import { ariaTrue, attr, renderIcon, spinner } from "../base/template.ts";

export interface CheckboxChangeDetail {
  checked: boolean;
}

export interface SwitchChangeDetail {
  checked: boolean;
  /** Przełącznik pokazuje zapisywanie, dopóki obietnica się nie rozstrzygnie. */
  waitUntil: (pending: Promise<unknown>) => void;
}

/** Pole wyboru ze stanem mieszanym (`mixed`); `nx-change` można anulować, by sterować polem z zewnątrz. */
export class NxCheckbox extends NxElement {
  static override properties = {
    checked: { type: Boolean, reflect: true },
    mixed: { type: Boolean, reflect: true },
    label: { type: String },
    accessibleName: { type: String, attribute: "accessible-name" },
    description: { type: String },
    disabled: { type: Boolean },
    error: { type: String },
    invalid: { type: Boolean },
    describedBy: { type: String, attribute: "described-by" },
  };

  declare checked: boolean;
  declare mixed: boolean;
  declare label: string;
  declare accessibleName: string;
  declare description: string;
  declare disabled: boolean;
  declare error: string;
  declare invalid: boolean;
  declare describedBy: string;
  readonly #id = nextId("nx-checkbox");

  constructor() {
    super();
    this.checked = false;
    this.mixed = false;
    this.label = "";
    this.accessibleName = "";
    this.description = "";
    this.disabled = false;
    this.error = "";
    this.invalid = false;
    this.describedBy = "";
  }

  protected override focusTarget(): HTMLElement | null {
    return this.querySelector<HTMLElement>("button");
  }

  #toggle(): void {
    const next = this.mixed || !this.checked;
    const detail: CheckboxChangeDetail = { checked: next };
    if (!this.emit("nx-change", detail)) return;
    this.checked = next;
    this.mixed = false;
  }

  #describedIds(id: string): string {
    const ids = [this.description ? `${id}-description` : null, this.describedBy || null];
    return ids.filter(Boolean).join(" ");
  }

  #glyph(): unknown {
    if (this.mixed) return renderIcon("minus", 12);
    return this.checked ? renderIcon("check", 12) : nothing;
  }

  override render(): TemplateResult {
    const id = this.#id;
    const hasLabel = this.label !== "" || this.hasSlotted();
    return html`<div class="nx-checkbox">
      <div class="nx-checkbox__row">
        <button
          type="button"
          id=${id}
          role="checkbox"
          class="nx-checkbox__box nx-focusable nx-transition nx-touch-target"
          aria-checked=${this.mixed ? "mixed" : String(this.checked)}
          aria-label=${hasLabel ? nothing : attr(this.accessibleName)}
          aria-labelledby=${hasLabel ? `${id}-label` : nothing}
          aria-describedby=${attr(this.#describedIds(id))}
          aria-invalid=${ariaTrue(this.error !== "" || this.invalid)}
          ?disabled=${this.disabled}
          @click=${() => {
            this.#toggle();
          }}
        >
          ${this.#glyph()}
        </button>
        ${
          hasLabel
            ? html`<label id="${id}-label" for=${id} class="nx-checkbox__label"
                >${this.label}${this.slotted()}</label
              >`
            : nothing
        }
      </div>
      ${
        this.description
          ? html`<p id="${id}-description" class="nx-checkbox__description">${this.description}</p>`
          : nothing
      }
      ${this.error ? html`<p class="nx-checkbox__error">${this.error}</p>` : nothing}
    </div>`;
  }
}

/** Element jest przełącznikiem ustawienia działającego natychmiast; zapis jest asynchroniczny przez `waitUntil`. */
export class NxSwitch extends NxElement {
  static override properties = {
    checked: { type: Boolean, reflect: true },
    label: { type: String },
    description: { type: String },
    disabled: { type: Boolean },
    saving: { state: true },
  };

  declare checked: boolean;
  declare label: string;
  declare description: string;
  declare disabled: boolean;
  declare saving: boolean;
  readonly #id = nextId("nx-switch");

  constructor() {
    super();
    this.checked = false;
    this.label = "";
    this.description = "";
    this.disabled = false;
    this.saving = false;
  }

  protected override focusTarget(): HTMLElement | null {
    return this.querySelector<HTMLElement>("button");
  }

  #toggle(): void {
    if (this.disabled || this.saving) return;
    const next = !this.checked;
    const pending: Promise<unknown>[] = [];
    const detail: SwitchChangeDetail = {
      checked: next,
      waitUntil: (promise) => pending.push(promise),
    };
    if (!this.emit("nx-change", detail)) return;
    this.checked = next;
    if (pending.length === 0) return;
    this.saving = true;
    void Promise.allSettled(pending).then(() => {
      this.saving = false;
    });
  }

  override render(): TemplateResult {
    const id = this.#id;
    return html`<div class="nx-switch">
      <span class="nx-switch__text">
        <label id="${id}-label" for=${id} class="nx-switch__label">${this.label}</label>
        ${
          this.description
            ? html`<span id="${id}-description" class="nx-switch__description"
                >${this.description}</span
              >`
            : nothing
        }
      </span>
      <button
        type="button"
        id=${id}
        role="switch"
        class="nx-switch__track nx-focusable nx-transition nx-touch-target"
        aria-checked=${String(this.checked)}
        aria-labelledby="${id}-label"
        aria-describedby=${this.description ? `${id}-description` : nothing}
        aria-busy=${ariaTrue(this.saving)}
        ?disabled=${this.disabled}
        @click=${() => {
          this.#toggle();
        }}
      >
        <span class="nx-switch__thumb">${this.saving ? spinner() : nothing}</span>
      </button>
    </div>`;
  }
}

defineElement("nx-checkbox", NxCheckbox);
defineElement("nx-switch", NxSwitch);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
