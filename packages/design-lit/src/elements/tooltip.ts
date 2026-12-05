// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/tooltip.ts
// Responsibility:   Implements tooltip.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type TemplateResult } from "lit";
import { tokenMs, type Shortcut } from "@nexus/design-styles";
import { defineElement, nextId, NxElement } from "../base/nx-element.ts";
import { kbd, shortcutConverter } from "../base/template.ts";

/** Kolejny dymek w ciągu `--nx-delay-tooltip-skip` od zamknięcia poprzedniego pojawia się bez zwłoki. */
let lastClosedAt = 0;

const FOCUSABLE = "button, a[href], input, textarea, select, [tabindex]";

/** Element jest dymkiem podpowiedzi wokół jednego elementu: `<nx-tooltip content="…"><button>…</button></nx-tooltip>`. */
export class NxTooltip extends NxElement {
  static override properties = {
    content: { type: String },
    shortcut: { converter: shortcutConverter },
    side: { type: String },
    delayMs: { type: Number, attribute: "delay-ms" },
    open: { state: true },
  };

  declare content: string;
  declare shortcut: Shortcut | undefined;
  declare side: "top" | "right" | "bottom" | "left";
  declare delayMs: number | undefined;
  declare open: boolean;
  readonly #id = nextId("nx-tooltip");
  #timer: ReturnType<typeof setTimeout> | null = null;

  constructor() {
    super();
    this.content = "";
    this.side = "top";
    this.open = false;
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    this.#clearTimer();
  }

  #clearTimer(): void {
    if (this.#timer) clearTimeout(this.#timer);
    this.#timer = null;
  }

  #show(immediate: boolean): void {
    const skipWindow = tokenMs("--nx-delay-tooltip-skip") ?? 0;
    const recent = Date.now() - lastClosedAt < skipWindow;
    const delay = immediate || recent ? 0 : (this.delayMs ?? tokenMs("--nx-delay-tooltip") ?? 0);
    this.#clearTimer();
    if (delay <= 0) {
      this.open = true;
      return;
    }
    this.#timer = setTimeout(() => {
      this.open = true;
    }, delay);
  }

  #hide(): void {
    this.#clearTimer();
    if (this.open) lastClosedAt = Date.now();
    this.open = false;
  }

  override updated(): void {
    const anchor = this.querySelector(".nx-tooltip-anchor");
    const target = anchor?.querySelector(FOCUSABLE) ?? anchor?.firstElementChild;
    if (!target) return;
    if (this.open) target.setAttribute("aria-describedby", this.#id);
    else target.removeAttribute("aria-describedby");
  }

  override render(): TemplateResult {
    return html`<span
      class="nx-tooltip-anchor"
      @pointerenter=${() => {
        this.#show(false);
      }}
      @pointerleave=${() => {
        this.#hide();
      }}
      @focusin=${() => {
        this.#show(true);
      }}
      @focusout=${() => {
        this.#hide();
      }}
      @keydown=${(event: KeyboardEvent) => {
        if (event.key === "Escape") this.#hide();
      }}
    >
      ${this.slotted()}${
        this.open
          ? html`<span id=${this.#id} role="tooltip" class="nx-tooltip" data-side=${this.side}
              ><span class="nx-tooltip__content"
                >${this.content}${this.shortcut ? kbd(this.shortcut, "inverse") : nothing}</span
              ></span
            >`
          : nothing
      }
    </span>`;
  }
}

defineElement("nx-tooltip", NxTooltip);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
