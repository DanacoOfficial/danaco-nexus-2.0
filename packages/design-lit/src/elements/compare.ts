// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/compare.ts
// Responsibility:   Implements compare.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type TemplateResult } from "lit";
import { inlineStyle } from "../base/inline-style.ts";
import { defineElement, NxElement } from "../base/nx-element.ts";
import { renderIcon } from "../base/template.ts";

const KEY_STEP = 0.05;

const clamp = (value: number): number => Math.min(1, Math.max(0, value));

/**
 * Element jest porównaniem przed i po. Uchwyt jest suwakiem: strzałki przesuwają o 5%, Home i End do krańców.
 * Bez `position` element prowadzi własny stan; zmianę zgłasza `nx-position-change`.
 */
export class NxBeforeAfterCompare extends NxElement {
  static override properties = {
    beforeUrl: { type: String, attribute: "before-url" },
    afterUrl: { type: String, attribute: "after-url" },
    beforeAlt: { type: String, attribute: "before-alt" },
    afterAlt: { type: String, attribute: "after-alt" },
    position: { type: Number },
    resultOnly: { type: Boolean, attribute: "result-only" },
    height: { type: String },
  };

  declare beforeUrl: string;
  declare afterUrl: string;
  declare beforeAlt: string;
  declare afterAlt: string;
  /** 0–1. */
  declare position: number;
  /** Tylko wynik: uchwyt i obraz „przed” są ukryte. */
  declare resultOnly: boolean;
  declare height: string;

  constructor() {
    super();
    this.beforeUrl = "";
    this.afterUrl = "";
    this.beforeAlt = "";
    this.afterAlt = "";
    this.position = 0.5;
    this.resultOnly = false;
    this.height = "";
  }

  #update(value: number): void {
    const next = clamp(value);
    if (this.emit("nx-position-change", next)) this.position = next;
  }

  #fromPointer(event: PointerEvent): void {
    const area = this.querySelector<HTMLElement>(".nx-compare");
    const box = area?.getBoundingClientRect();
    if (box && box.width > 0) this.#update((event.clientX - box.left) / box.width);
  }

  #onKeyDown(event: KeyboardEvent): void {
    const targets: Record<string, number> = {
      ArrowLeft: this.position - KEY_STEP,
      ArrowRight: this.position + KEY_STEP,
      Home: 0,
      End: 1,
    };
    const target = targets[event.key];
    if (target === undefined) return;
    event.preventDefault();
    this.#update(target);
  }

  #handle(percent: number): TemplateResult {
    return html`<div
      role="slider"
      tabindex="0"
      class="nx-compare__handle"
      aria-label="Podział porównania"
      aria-valuemin="0"
      aria-valuemax="100"
      aria-valuenow=${percent}
      aria-valuetext="${percent}%: po lewej przed, po prawej po"
      ${inlineStyle({ "inset-inline-start": `${String(percent)}%` })}
      @keydown=${(event: KeyboardEvent) => {
        this.#onKeyDown(event);
      }}
      @pointerdown=${(event: PointerEvent) => {
        (event.currentTarget as HTMLElement).setPointerCapture(event.pointerId);
        this.#fromPointer(event);
      }}
      @pointermove=${(event: PointerEvent) => {
        if ((event.currentTarget as HTMLElement).hasPointerCapture(event.pointerId)) {
          this.#fromPointer(event);
        }
      }}
    >
      <span class="nx-compare__line"></span>
      <span class="nx-compare__knob">${renderIcon("compare", 20)}</span>
    </div>`;
  }

  override render(): TemplateResult {
    const percent = Math.round(this.position * 100);
    return html`<div
      class="nx-compare"
      ${inlineStyle({ "--nx-compare-height": this.height || null })}
    >
      <img class="nx-compare__image" src=${this.afterUrl} alt=${this.afterAlt} />
      ${
        this.resultOnly
          ? nothing
          : html`<img
              class="nx-compare__image"
              src=${this.beforeUrl}
              alt=${this.beforeAlt}
              ${inlineStyle({ "clip-path": `inset(0 ${String(100 - percent)}% 0 0)` })}
            />`
      }
      <span class="nx-compare__badge" data-side="before"
        ><nx-badge tone="neutral">Przed</nx-badge></span
      >
      <span class="nx-compare__badge" data-side="after"><nx-badge tone="ai">Po</nx-badge></span>
      ${this.resultOnly ? nothing : this.#handle(percent)}
    </div>`;
  }
}

defineElement("nx-before-after-compare", NxBeforeAfterCompare);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
