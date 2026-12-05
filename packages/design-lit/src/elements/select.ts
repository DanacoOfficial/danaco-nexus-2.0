// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/select.ts
// Responsibility:   Implements select.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type PropertyValues, type TemplateResult } from "lit";
import { describedBy } from "@nexus/design-styles";
import { renderField } from "../base/field.ts";
import { inlineStyle } from "../base/inline-style.ts";
import { defineElement, nextId, NxElement } from "../base/nx-element.ts";
import { ariaTrue, attr, flag, renderIcon, type IconValue } from "../base/template.ts";

export interface SelectOption {
  value: string;
  label: string;
  description?: string;
  icon?: IconValue;
  disabled?: boolean;
}

/** Miejsce w pikselach, którego lista potrzebuje, żeby otworzyć się pod polem. */
const ROOM_FOR_LIST = 220;
const MIN_LIST_HEIGHT = 96;
const EDGE_MARGIN = 8;

interface Placement {
  above: boolean;
  maxHeight: number | null;
}

/** Funkcja zwraca granice najbliższego przodka przycinającego zawartość albo okna. */
function clippingBounds(element: HTMLElement): { top: number; bottom: number } {
  for (let node = element.parentElement; node; node = node.parentElement) {
    const overflow = getComputedStyle(node).overflowY;
    if (overflow === "auto" || overflow === "scroll" || overflow === "hidden") {
      const box = node.getBoundingClientRect();
      return { top: Math.max(0, box.top), bottom: Math.min(window.innerHeight, box.bottom) };
    }
  }
  return { top: 0, bottom: window.innerHeight };
}

/** Lista otwiera się nad polem, gdy pod nim brakuje miejsca, a nad nim jest go więcej. */
function measurePlacement(trigger: HTMLElement): Placement {
  const box = trigger.getBoundingClientRect();
  const bounds = clippingBounds(trigger);
  const below = bounds.bottom - box.bottom - EDGE_MARGIN;
  const above = box.top - bounds.top - EDGE_MARGIN;
  const placeAbove = below < ROOM_FOR_LIST && above > below;
  return { above: placeAbove, maxHeight: Math.max(MIN_LIST_HEIGHT, placeAbove ? above : below) };
}

/** Element jest listą wyboru według wzorca WAI-ARIA combobox + listbox, bez elementu natywnego. */
export class NxSelect extends NxElement {
  static override properties = {
    label: { type: String },
    value: { type: String },
    options: { attribute: false },
    placeholder: { type: String },
    description: { type: String },
    error: { type: String },
    size: { type: String },
    disabled: { type: Boolean },
    hideLabel: { type: Boolean, attribute: "hide-label" },
    open: { state: true },
    active: { state: true },
    placement: { state: true },
  };

  declare label: string;
  declare value: string | null;
  declare options: readonly SelectOption[];
  declare placeholder: string;
  declare description: string;
  declare error: string;
  declare size: "sm" | "md" | "lg";
  declare disabled: boolean;
  declare hideLabel: boolean;
  declare open: boolean;
  declare active: number;
  declare placement: Placement;
  readonly #id = nextId("nx-select");
  readonly #onPointerDown = (event: MouseEvent): void => {
    if (event.target instanceof Node && !this.contains(event.target)) this.open = false;
  };

  constructor() {
    super();
    this.label = "";
    this.value = null;
    this.options = [];
    this.placeholder = "Wybierz";
    this.description = "";
    this.error = "";
    this.size = "md";
    this.disabled = false;
    this.hideLabel = false;
    this.open = false;
    this.active = 0;
    this.placement = { above: false, maxHeight: null };
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    document.removeEventListener("mousedown", this.#onPointerDown);
  }

  protected override focusTarget(): HTMLElement | null {
    return this.querySelector<HTMLElement>("button");
  }

  protected override willUpdate(changed: PropertyValues): void {
    if (!changed.has("open")) return;
    const trigger = this.querySelector<HTMLElement>(".nx-select__trigger");
    if (this.open && trigger) this.placement = measurePlacement(trigger);
  }

  protected override updated(changed: PropertyValues): void {
    if (!changed.has("open")) return;
    if (this.open) document.addEventListener("mousedown", this.#onPointerDown);
    else document.removeEventListener("mousedown", this.#onPointerDown);
  }

  #setOpen(open: boolean): void {
    if (open) {
      this.active = Math.max(
        0,
        this.options.findIndex((option) => option.value === this.value),
      );
    }
    this.open = open;
  }

  #choose(index: number): void {
    const option = this.options[index];
    if (!option || option.disabled) return;
    this.value = option.value;
    this.emit("nx-change", option.value);
    this.open = false;
    this.focusTarget()?.focus();
  }

  #moveActive(delta: number): void {
    const enabled = this.options.flatMap((option, index) => (option.disabled ? [] : [index]));
    const position = enabled.indexOf(this.active);
    this.active = enabled[(position + delta + enabled.length) % enabled.length] ?? this.active;
  }

  #onOpenKey(event: KeyboardEvent, activating: boolean): void {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      this.#moveActive(event.key === "ArrowDown" ? 1 : -1);
    } else if (activating) {
      event.preventDefault();
      this.#choose(this.active);
    } else if (event.key === "Escape") {
      event.preventDefault();
      this.open = false;
      this.focusTarget()?.focus();
    } else if (event.key.length === 1) {
      this.#jumpToLetter(event.key.toLowerCase());
    }
  }

  #jumpToLetter(letter: string): void {
    const found = this.options.findIndex(
      (option) => !option.disabled && option.label.toLowerCase().startsWith(letter),
    );
    if (found >= 0) this.active = found;
  }

  #onKeyDown(event: KeyboardEvent): void {
    if (this.disabled) return;
    const activating = event.key === "Enter" || event.key === " ";
    if (this.open) {
      this.#onOpenKey(event, activating);
    } else if (activating || event.key === "ArrowDown") {
      event.preventDefault();
      this.#setOpen(true);
    }
  }

  #listbox(): TemplateResult {
    const id = this.#id;
    const maxHeight = this.placement.maxHeight;
    return html`<ul
      id="${id}-listbox"
      role="listbox"
      aria-label=${this.label}
      tabindex="-1"
      class="nx-select__listbox"
      data-placement=${this.placement.above ? "top" : "bottom"}
      ${inlineStyle({ "--nx-select-max-height": maxHeight === null ? null : `${String(maxHeight)}px` })}
    >
      ${this.options.map((option, index) => this.#option(option, index))}
    </ul>`;
  }

  #option(option: SelectOption, index: number): TemplateResult {
    const selected = option.value === this.value;
    return html`<li
      id="${this.#id}-option-${index}"
      role="option"
      class="nx-select__option"
      aria-selected=${String(selected)}
      aria-disabled=${ariaTrue(option.disabled === true)}
      data-active=${index === this.active && !option.disabled ? "true" : nothing}
      @mouseenter=${() => {
        if (!option.disabled) this.active = index;
      }}
      @mousedown=${(event: Event) => {
        event.preventDefault();
      }}
      @click=${() => {
        this.#choose(index);
      }}
    >
      ${
        option.icon
          ? html`<span class="nx-select__option-icon">${renderIcon(option.icon)}</span>`
          : nothing
      }
      <span class="nx-select__option-text">
        <span class="nx-select__option-label">${option.label}</span>
        ${
          option.description
            ? html`<span class="nx-select__option-description">${option.description}</span>`
            : nothing
        }
      </span>
      ${selected ? html`<span class="nx-select__check">${renderIcon("check", 16)}</span>` : nothing}
    </li>`;
  }

  #trigger(): TemplateResult {
    const id = this.#id;
    const selected = this.options.find((option) => option.value === this.value);
    return html`<button
      type="button"
      id=${id}
      role="combobox"
      class="nx-select__trigger nx-focusable nx-transition"
      data-size=${this.size}
      aria-expanded=${String(this.open)}
      aria-haspopup="listbox"
      aria-controls=${this.open ? `${id}-listbox` : nothing}
      aria-activedescendant=${this.open ? `${id}-option-${String(this.active)}` : nothing}
      aria-invalid=${ariaTrue(this.error !== "")}
      aria-describedby=${attr(describedBy(id, this.description, this.error))}
      ?disabled=${this.disabled}
      @click=${() => {
        this.#setOpen(!this.open);
      }}
      @keydown=${(event: KeyboardEvent) => {
        this.#onKeyDown(event);
      }}
    >
      <span class="nx-select__value" data-placeholder=${flag(!selected)}
        >${selected?.label ?? this.placeholder}</span
      >
      <span class="nx-select__chevron">${renderIcon("chevron-down", 16)}</span>
    </button>`;
  }

  override render(): TemplateResult {
    const control = html`<div class="nx-select">
      ${this.#trigger()}${this.open ? this.#listbox() : nothing}
    </div>`;
    return renderField(
      {
        id: this.#id,
        label: this.label,
        hideLabel: this.hideLabel,
        description: this.description,
        error: this.error,
      },
      control,
    );
  }
}

defineElement("nx-select", NxSelect);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
