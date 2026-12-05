// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/button.ts
// Responsibility:   Implements button.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type TemplateResult } from "lit";
import { ariaKeyshortcuts, type Shortcut } from "@nexus/design-styles";
import { defineElement, NxElement } from "../base/nx-element.ts";
import {
  ariaTrue,
  flag,
  kbd,
  renderIcon,
  shortcutConverter,
  spinner,
  tristateConverter,
  type ControlSize,
  type IconValue,
} from "../base/template.ts";

export type ButtonVariant = "primary" | "secondary" | "ghost" | "danger" | "ai";

/** Kliknięcie przycisku wyłączonego albo ładującego jest ignorowane, a nie tylko wyszarzone. */
function guardClick(inert: boolean, event: Event): void {
  if (!inert) return;
  event.preventDefault();
  event.stopPropagation();
}

class NxButtonBase extends NxElement {
  declare variant: ButtonVariant;
  declare size: ControlSize;
  declare shortcut: Shortcut | undefined;
  declare loading: boolean;
  declare disabled: boolean;
  declare disabledReason: string;

  protected override focusTarget(): HTMLElement | null {
    return this.querySelector<HTMLElement>("button");
  }
}

/** Element jest przyciskiem z ikonami, skrótem, stanem ładowania i powodem wyłączenia (`disabled-reason`). */
export class NxButton extends NxButtonBase {
  static override properties = {
    variant: { type: String, reflect: true },
    size: { type: String, reflect: true },
    iconStart: { attribute: "icon-start" },
    iconEnd: { attribute: "icon-end" },
    shortcut: { converter: shortcutConverter },
    loading: { type: Boolean, reflect: true },
    loadingLabel: { type: String, attribute: "loading-label" },
    disabled: { type: Boolean, reflect: true },
    disabledReason: { type: String, attribute: "disabled-reason" },
    fullWidth: { type: Boolean, attribute: "full-width" },
    type: { type: String },
  };

  declare iconStart: IconValue;
  declare iconEnd: IconValue;
  declare loadingLabel: string;
  declare fullWidth: boolean;
  declare type: "button" | "submit";

  constructor() {
    super();
    this.variant = "secondary";
    this.size = "md";
    this.loading = false;
    this.loadingLabel = "";
    this.disabled = false;
    this.disabledReason = "";
    this.fullWidth = false;
    this.type = "button";
  }

  #leading(): unknown {
    if (this.loading) return spinner();
    if (!this.iconStart) return nothing;
    return html`<span class="nx-button__icon">${renderIcon(this.iconStart)}</span>`;
  }

  #shortcutHint(): unknown {
    if (!this.shortcut || this.loading) return nothing;
    const plain = this.variant === "secondary" || this.variant === "ghost";
    return kbd(this.shortcut, plain ? "default" : "on-accent");
  }

  #label(): unknown {
    return this.loading && this.loadingLabel ? this.loadingLabel : this.slotted();
  }

  override render(): TemplateResult {
    const softDisabled = this.disabled && this.disabledReason !== "";
    const inert = this.disabled || this.loading;
    const button = html`<button
      type=${this.type}
      class="nx-button nx-focusable nx-pressable nx-transition"
      data-variant=${this.variant}
      data-size=${this.size}
      data-full-width=${flag(this.fullWidth)}
      ?disabled=${this.disabled && !softDisabled}
      aria-disabled=${ariaTrue(inert)}
      aria-busy=${ariaTrue(this.loading)}
      aria-keyshortcuts=${this.shortcut ? ariaKeyshortcuts(this.shortcut) : nothing}
      @click=${(event: Event) => {
        guardClick(inert, event);
      }}
    >
      ${this.#leading()}<span>${this.#label()}</span>${this.#shortcutHint()}${
        this.iconEnd
          ? html`<span class="nx-button__icon">${renderIcon(this.iconEnd)}</span>`
          : nothing
      }
    </button>`;
    return this.disabledReason
      ? html`<nx-tooltip content=${this.disabledReason}>${button}</nx-tooltip>`
      : button;
  }
}

/** Przycisk z samą ikoną; `label` jest nazwą dostępną i treścią dymka. */
export class NxIconButton extends NxButtonBase {
  static override properties = {
    icon: {},
    label: { type: String },
    pressed: { converter: tristateConverter },
    expanded: { converter: tristateConverter },
    controls: { type: String },
    tooltipSide: { type: String, attribute: "tooltip-side" },
    hideTooltip: { type: Boolean, attribute: "hide-tooltip" },
    variant: { type: String, reflect: true },
    size: { type: String, reflect: true },
    shortcut: { converter: shortcutConverter },
    loading: { type: Boolean, reflect: true },
    disabled: { type: Boolean, reflect: true },
    disabledReason: { type: String, attribute: "disabled-reason" },
  };

  declare icon: IconValue;
  declare label: string;
  declare pressed: boolean | undefined;
  /** Stan rozwinięcia sterowanej sekcji (`aria-expanded`); brak atrybutu oznacza „nie dotyczy”. */
  declare expanded: boolean | undefined;
  /** Pole zawiera identyfikator sterowanej sekcji (`aria-controls`). */
  declare controls: string;
  declare tooltipSide: "top" | "right" | "bottom" | "left";
  declare hideTooltip: boolean;

  constructor() {
    super();
    this.label = "";
    this.controls = "";
    this.tooltipSide = "top";
    this.hideTooltip = false;
    this.variant = "ghost";
    this.size = "md";
    this.loading = false;
    this.disabled = false;
    this.disabledReason = "";
  }

  override render(): TemplateResult {
    const inert = this.disabled || this.loading;
    const button = html`<button
      type="button"
      class="nx-icon-button nx-focusable nx-pressable nx-transition nx-touch-target"
      data-variant=${this.variant}
      data-size=${this.size}
      data-pressed=${this.pressed === undefined ? nothing : String(this.pressed)}
      aria-label=${this.label}
      aria-pressed=${this.pressed === undefined ? nothing : String(this.pressed)}
      aria-expanded=${this.expanded === undefined ? nothing : String(this.expanded)}
      aria-controls=${this.controls || nothing}
      aria-busy=${ariaTrue(this.loading)}
      aria-disabled=${ariaTrue(inert)}
      ?disabled=${this.disabled}
      aria-keyshortcuts=${this.shortcut ? ariaKeyshortcuts(this.shortcut) : nothing}
      @click=${(event: Event) => {
        guardClick(inert, event);
      }}
    >
      ${
        this.loading
          ? spinner()
          : html`<span class="nx-icon-button__icon"
              >${renderIcon(this.icon)}${this.slotted()}</span
            >`
      }
    </button>`;
    if (this.hideTooltip) return button;
    return html`<nx-tooltip
      content=${this.disabledReason || this.label}
      side=${this.tooltipSide}
      .shortcut=${this.shortcut}
      >${button}</nx-tooltip
    >`;
  }
}

defineElement("nx-button", NxButton);
defineElement("nx-icon-button", NxIconButton);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
