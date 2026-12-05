// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/side-panel.ts
// Responsibility:   Implements side-panel.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, type TemplateResult } from "lit";
import { inlineStyle } from "../base/inline-style.ts";
import { defineElement, NxElement } from "../base/nx-element.ts";

const RESIZE_STEP = 16;

/**
 * Element jest panelem bocznym z regulacją szerokości: przeciąganie albo strzałki na uchwycie (`role="separator"`). Zmianę zgłasza `nx-resize`, zamknięcie `nx-close`; działania w gnieździe `actions`.
 */
export class NxSidePanel extends NxElement {
  static override properties = {
    heading: { type: String },
    open: { type: Boolean, reflect: true },
    width: { type: Number },
    minWidth: { type: Number, attribute: "min-width" },
    maxWidth: { type: Number, attribute: "max-width" },
  };

  declare heading: string;
  declare open: boolean;
  /** Pole zawiera szerokość w pikselach. */
  declare width: number;
  declare minWidth: number;
  declare maxWidth: number;

  constructor() {
    super();
    this.heading = "";
    this.open = false;
    this.width = 360;
    this.minWidth = 280;
    this.maxWidth = 640;
  }

  #setWidth(next: number): void {
    const clamped = Math.round(Math.min(Math.max(next, this.minWidth), this.maxWidth));
    if (clamped === this.width) return;
    if (this.emit("nx-resize", clamped)) this.width = clamped;
  }

  #onKeyDown(event: KeyboardEvent): void {
    const targets: Record<string, number> = {
      ArrowLeft: this.width + RESIZE_STEP,
      ArrowRight: this.width - RESIZE_STEP,
      Home: this.minWidth,
      End: this.maxWidth,
    };
    const target = targets[event.key];
    if (target === undefined) return;
    event.preventDefault();
    this.#setWidth(target);
  }

  #onPointerDown(event: PointerEvent): void {
    const handle = event.currentTarget as HTMLElement;
    handle.setPointerCapture(event.pointerId);
    const startX = event.clientX;
    const startWidth = this.width;
    const onMove = (move: PointerEvent): void => {
      this.#setWidth(startWidth + (startX - move.clientX));
    };
    const onUp = (): void => {
      handle.removeEventListener("pointermove", onMove);
      handle.removeEventListener("pointerup", onUp);
    };
    handle.addEventListener("pointermove", onMove);
    handle.addEventListener("pointerup", onUp);
  }

  override render(): TemplateResult {
    return html`<aside
      class="nx-side-panel"
      data-open=${this.open ? "true" : "false"}
      ?inert=${!this.open}
      aria-label=${this.heading}
      ${inlineStyle({ "--nx-side-panel-width": `${String(this.width)}px` })}
    >
      <button
        type="button"
        role="separator"
        class="nx-side-panel__resizer"
        aria-orientation="vertical"
        aria-label="Zmień szerokość panelu"
        aria-valuemin=${this.minWidth}
        aria-valuemax=${this.maxWidth}
        aria-valuenow=${this.width}
        @keydown=${(event: KeyboardEvent) => {
          this.#onKeyDown(event);
        }}
        @pointerdown=${(event: PointerEvent) => {
          this.#onPointerDown(event);
        }}
      ></button>
      <header class="nx-side-panel__header">
        <h2 class="nx-side-panel__title">${this.heading}</h2>
        ${this.slotted("actions")}
        <nx-icon-button
          icon="close"
          label="Zamknij panel"
          size="sm"
          @click=${() => {
            this.emit("nx-close");
          }}
        ></nx-icon-button>
      </header>
      <div class="nx-side-panel__content">${this.slotted()}</div>
    </aside>`;
  }
}

defineElement("nx-side-panel", NxSidePanel);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
