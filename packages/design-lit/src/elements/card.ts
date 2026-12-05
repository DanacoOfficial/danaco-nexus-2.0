// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/card.ts
// Responsibility:   Implements card.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type TemplateResult } from "lit";
import { cx } from "@nexus/design-styles";
import { defineElement, NxElement } from "../base/nx-element.ts";
import { flag } from "../base/template.ts";

/**
 * Element jest wspólną powierzchnią treści. Z `href` jest odsyłaczem, z `pressable` przyciskiem (`nx-press`),
 * w pozostałych przypadkach zwykłym blokiem. Nagłówek i stopka leżą w gniazdach `header` i `footer`.
 */
export class NxCard extends NxElement {
  static override properties = {
    href: { type: String },
    pressable: { type: Boolean },
    selected: { type: Boolean },
    interactive: { type: Boolean },
  };

  declare href: string;
  declare pressable: boolean;
  declare selected: boolean;
  declare interactive: boolean | undefined;

  constructor() {
    super();
    this.href = "";
    this.pressable = false;
    this.selected = false;
  }

  protected override focusTarget(): HTMLElement | null {
    return this.querySelector<HTMLElement>("a, button");
  }

  override render(): TemplateResult {
    const clickable = this.interactive ?? (this.pressable || this.href !== "");
    const className = cx("nx-card", clickable && "nx-focusable");
    const inner = html`<div class="nx-card__inner">
      ${this.slotted("header")}${this.slotted()}${this.slotted("footer")}
    </div>`;
    if (this.href) {
      return html`<a
        class=${className}
        href=${this.href}
        aria-current=${this.selected ? "true" : nothing}
        data-selected=${this.selected ? "true" : nothing}
        data-interactive=${flag(clickable)}
        >${inner}</a
      >`;
    }
    if (this.pressable) {
      return html`<button
        type="button"
        class=${className}
        aria-pressed=${String(this.selected)}
        data-selected=${this.selected ? "true" : nothing}
        data-interactive=${flag(clickable)}
        @click=${() => {
          this.emit("nx-press");
        }}
      >
        ${inner}
      </button>`;
    }
    return html`<div
      class=${className}
      data-selected=${this.selected ? "true" : nothing}
      data-interactive=${flag(clickable)}
    >
      ${inner}
    </div>`;
  }
}

defineElement("nx-card", NxCard);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
