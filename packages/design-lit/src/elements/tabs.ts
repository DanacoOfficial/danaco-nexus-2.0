// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/tabs.ts
// Responsibility:   Implements tabs.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type TemplateResult } from "lit";
import { defineElement, nextId, NxElement } from "../base/nx-element.ts";
import { renderIcon, type IconValue } from "../base/template.ts";

export interface TabItem {
  value: string;
  label: string;
  count?: number;
  icon?: IconValue;
  disabled?: boolean;
}

/** Zakładki według wzorca WAI-ARIA tablist, tab i tabpanel; panel to treść elementu. */
export class NxTabs extends NxElement {
  static override properties = {
    label: { type: String },
    items: { attribute: false },
    value: { type: String },
    activation: { type: String },
  };

  declare label: string;
  declare items: readonly TabItem[];
  declare value: string;
  declare activation: "automatic" | "manual";
  readonly #id = nextId("nx-tabs");

  constructor() {
    super();
    this.label = "";
    this.items = [];
    this.value = "";
    this.activation = "automatic";
  }

  #select(value: string): void {
    if (this.emit("nx-change", value)) this.value = value;
  }

  #move(direction: 1 | -1): void {
    const enabled = this.items.filter((item) => !item.disabled);
    const current = enabled.findIndex((item) => item.value === this.value);
    const next = enabled[(current + direction + enabled.length) % enabled.length];
    if (!next) return;
    this.querySelector<HTMLElement>(`[id="${this.#id}-${next.value}"]`)?.focus();
    if (this.activation === "automatic") this.#select(next.value);
  }

  #onKeyDown(event: KeyboardEvent, item: TabItem): void {
    if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
      event.preventDefault();
      this.#move(event.key === "ArrowRight" ? 1 : -1);
    } else if (this.activation === "manual" && (event.key === "Enter" || event.key === " ")) {
      event.preventDefault();
      this.#select(item.value);
    }
  }

  #tab(item: TabItem): TemplateResult {
    const selected = item.value === this.value;
    const id = this.#id;
    return html`<button
      id="${id}-${item.value}"
      type="button"
      role="tab"
      class="nx-tabs__tab nx-focusable nx-transition"
      aria-selected=${String(selected)}
      aria-controls=${selected && this.#panel().length > 0 ? `${id}-${item.value}-panel` : nothing}
      tabindex=${selected ? "0" : "-1"}
      ?disabled=${item.disabled === true}
      @click=${() => {
        this.#select(item.value);
      }}
      @keydown=${(event: KeyboardEvent) => {
        this.#onKeyDown(event, item);
      }}
    >
      ${renderIcon(item.icon)}${item.label}${
        item.count === undefined
          ? nothing
          : html`<nx-badge tone=${selected ? "accent" : "neutral"}>${item.count}</nx-badge>`
      }
    </button>`;
  }

  /** Treść panelu aktywnej zakładki pochodzi z gniazda `panel-<wartość>`, a gdy go brak, z gniazda domyślnego. */
  #panel(): Node[] {
    return this.hasSlotted(`panel-${this.value}`)
      ? this.slotted(`panel-${this.value}`)
      : this.hasSlotted()
        ? this.slotted()
        : [];
  }

  override render(): TemplateResult {
    const id = this.#id;
    return html`<div class="nx-tabs">
      <div role="tablist" aria-label=${this.label} class="nx-tabs__list">
        ${this.items.map((item) => this.#tab(item))}
      </div>
      ${
        this.#panel().length > 0
          ? html`<div
              id="${id}-${this.value}-panel"
              role="tabpanel"
              aria-labelledby="${id}-${this.value}"
              tabindex="0"
            >
              ${this.#panel()}
            </div>`
          : nothing
      }
    </div>`;
  }
}

defineElement("nx-tabs", NxTabs);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
