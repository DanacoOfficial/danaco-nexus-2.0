// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/indicators.ts
// Responsibility:   Implements indicators.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type TemplateResult } from "lit";
import { defineElement, NxElement } from "../base/nx-element.ts";
import { inlineStyle } from "../base/inline-style.ts";
import { attr, spinner } from "../base/template.ts";

/** Wskaźnik ładowania; bez `label` jest dekoracyjny (`aria-hidden`). */
export class NxSpinner extends NxElement {
  static override properties = {
    size: { type: String },
    tone: { type: String },
    label: { type: String },
  };

  declare size: "sm" | "md";
  declare tone: "current" | "ai";
  declare label: string;

  constructor() {
    super();
    this.size = "sm";
    this.tone = "current";
    this.label = "";
  }

  override render(): TemplateResult {
    return spinner(this.size, this.tone, this.label);
  }
}

/** Pasek postępu; bez `value` postęp jest nieokreślony. */
export class NxProgress extends NxElement {
  static override properties = {
    value: { type: Number },
    tone: { type: String },
    label: { type: String },
    valueText: { type: String, attribute: "value-text" },
  };

  declare value: number | undefined;
  declare tone: "default" | "ai" | "success" | "danger";
  declare label: string;
  declare valueText: string | undefined;

  constructor() {
    super();
    this.tone = "default";
    this.label = "";
  }

  override render(): TemplateResult {
    const percent =
      this.value === undefined ? undefined : Math.round(Math.min(Math.max(this.value, 0), 1) * 100);
    return html`<div class="nx-progress" data-tone=${this.tone}>
      ${this.label ? html`<span class="nx-progress__label">${this.label}</span>` : nothing}
      <div
        class="nx-progress__track"
        role="progressbar"
        aria-valuemin="0"
        aria-valuemax="100"
        aria-valuenow=${attr(percent)}
        aria-valuetext=${attr(this.valueText)}
        aria-label=${this.label || (this.valueText ?? "Postęp")}
      >
        ${
          percent === undefined
            ? html`<span class="nx-progress__bar" data-indeterminate=""></span>`
            : html`<span
                class="nx-progress__bar"
                ${inlineStyle({ "inline-size": `${String(percent)}%` })}
              ></span>`
        }
      </div>
    </div>`;
  }
}

const RING_STROKE = 3;

/** Element jest pierścieniem postępu 0–1 w rozmiarach 16, 20 i 24 px. */
export class NxProgressRing extends NxElement {
  static override properties = {
    value: { type: Number },
    size: { type: Number },
    label: { type: String },
  };

  declare value: number;
  declare size: 16 | 20 | 24;
  declare label: string;

  constructor() {
    super();
    this.value = 0;
    this.size = 20;
    this.label = "";
  }

  override render(): TemplateResult {
    const size = this.size;
    const part = Math.min(Math.max(this.value, 0), 1);
    const radius = (size - RING_STROKE) / 2;
    const circumference = 2 * Math.PI * radius;
    const center = size / 2;
    return html`<svg
      class="nx-progress-ring"
      width=${size}
      height=${size}
      viewBox="0 0 ${size} ${size}"
      role="progressbar"
      aria-valuemin="0"
      aria-valuemax="100"
      aria-valuenow=${Math.round(part * 100)}
      aria-label=${this.label}
    >
      <circle
        class="nx-progress-ring__track"
        cx=${center}
        cy=${center}
        r=${radius}
        fill="none"
        stroke-width=${RING_STROKE}
      />
      <circle
        class="nx-progress-ring__value"
        cx=${center}
        cy=${center}
        r=${radius}
        fill="none"
        stroke-width=${RING_STROKE}
        stroke-linecap="round"
        stroke-dasharray="${circumference * part} ${circumference}"
        transform="rotate(-90 ${center} ${center})"
      />
    </svg>`;
  }
}

const LINE_WIDTHS = ["92%", "76%", "84%", "60%"] as const;

/** Szkielet treści; ukryty dla czytników, wczytywanie ogłasza region nadrzędny. */
export class NxSkeleton extends NxElement {
  static override properties = {
    shape: { type: String },
    width: { type: String },
    height: { type: String },
    lines: { type: Number },
  };

  declare shape: "text" | "circle" | "rect";
  declare width: string | undefined;
  declare height: string | undefined;
  declare lines: number;

  constructor() {
    super();
    this.shape = "text";
    this.lines = 1;
  }

  #dimensions(width: string | undefined): Record<string, string | undefined> {
    return { "inline-size": width, "block-size": this.height };
  }

  override render(): TemplateResult {
    if (this.shape === "text" && this.lines > 1) {
      return html`<div class="nx-skeleton-lines" aria-hidden="true">
        ${Array.from({ length: this.lines }, (_, index) => {
          const width = this.width ?? LINE_WIDTHS[index % LINE_WIDTHS.length];
          return html`<span class="nx-skeleton" ${inlineStyle(this.#dimensions(width))}></span>`;
        })}
      </div>`;
    }
    return html`<span
      class="nx-skeleton"
      aria-hidden="true"
      data-shape=${this.shape}
      ${inlineStyle(this.#dimensions(this.width))}
    ></span>`;
  }
}

defineElement("nx-spinner", NxSpinner);
defineElement("nx-progress", NxProgress);
defineElement("nx-progress-ring", NxProgressRing);
defineElement("nx-skeleton", NxSkeleton);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
