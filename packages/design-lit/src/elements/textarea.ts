// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/textarea.ts
// Responsibility:   Implements textarea.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type TemplateResult } from "lit";
import { describedBy } from "@nexus/design-styles";
import { renderField } from "../base/field.ts";
import { inlineStyle } from "../base/inline-style.ts";
import { defineElement, nextId, NxElement } from "../base/nx-element.ts";
import { attr } from "../base/template.ts";

const WARNING_SHARE = 0.9;

interface CounterState {
  level: "danger" | "warning" | undefined;
  message: string | undefined;
}

/** Funkcja zwraca poziom ostrzeżenia licznika i komunikat po przekroczeniu limitu. */
function counterState(length: number, max: number | undefined, error: string): CounterState {
  const overflow = max === undefined ? 0 : Math.max(0, length - max);
  const level =
    overflow > 0
      ? "danger"
      : max !== undefined && length / max >= WARNING_SHARE
        ? "warning"
        : undefined;
  return { level, message: overflow > 0 ? `Skróć tekst o ${String(overflow)} znaków.` : error };
}

/** Pole wielowierszowe z licznikiem znaków; Ctrl+Enter albo ⌘+Enter zgłasza `nx-submit`. */
export class NxTextarea extends NxElement {
  static override properties = {
    label: { type: String },
    value: { type: String },
    hideLabel: { type: Boolean, attribute: "hide-label" },
    description: { type: String },
    error: { type: String },
    optional: { type: Boolean },
    minRows: { type: Number, attribute: "min-rows" },
    maxRows: { type: Number, attribute: "max-rows" },
    maxLength: { type: Number, attribute: "maxlength" },
    inputId: { type: String, attribute: "input-id" },
    name: { type: String },
    placeholder: { type: String },
    disabled: { type: Boolean },
    readonly: { type: Boolean },
    required: { type: Boolean },
  };

  declare label: string;
  declare value: string;
  declare hideLabel: boolean;
  declare description: string;
  declare error: string;
  declare optional: boolean;
  declare minRows: number;
  declare maxRows: number;
  declare maxLength: number;
  declare inputId: string;
  declare name: string;
  declare placeholder: string;
  declare disabled: boolean;
  declare readonly: boolean;
  declare required: boolean;
  readonly #generatedId = nextId("nx-textarea");

  constructor() {
    super();
    this.label = "";
    this.value = "";
    this.hideLabel = false;
    this.description = "";
    this.error = "";
    this.optional = false;
    this.minRows = 3;
    this.maxRows = 10;
    this.inputId = "";
    this.name = "";
    this.placeholder = "";
    this.disabled = false;
    this.readonly = false;
    this.required = false;
  }

  protected override focusTarget(): HTMLElement | null {
    return this.querySelector<HTMLElement>("textarea");
  }

  protected override updated(): void {
    const area = this.querySelector("textarea");
    if (area && area.value !== this.value) area.value = this.value;
  }

  #counter(id: string, level: CounterState["level"]): TemplateResult {
    const max = this.maxLength;
    return html`<span
      id=${id}
      class="nx-field__counter"
      data-level=${attr(level)}
      aria-live=${this.value.length / max >= WARNING_SHARE ? "polite" : "off"}
      >${this.value.length} / ${max}</span
    >`;
  }

  override render(): TemplateResult {
    const id = this.inputId || this.#generatedId;
    const max = this.maxLength as number | undefined;
    const { level, message } = counterState(this.value.length, max, this.error);
    const counterId = `${id}-counter`;
    const extra = max === undefined ? undefined : counterId;
    const area = html`<textarea
      id=${id}
      class="nx-textarea"
      .value=${this.value}
      rows=${this.minRows}
      ?disabled=${this.disabled}
      ?readonly=${this.readonly}
      ?required=${this.required}
      name=${attr(this.name)}
      placeholder=${attr(this.placeholder)}
      aria-invalid=${message ? "true" : nothing}
      aria-describedby=${attr(describedBy(id, this.description, message, extra))}
      ${inlineStyle({
        "--nx-textarea-min-rows": this.minRows,
        "--nx-textarea-max-rows": this.maxRows,
      })}
      @input=${(event: Event) => {
        this.value = (event.target as HTMLTextAreaElement).value;
        this.emit("nx-change", this.value);
      }}
      @keydown=${(event: KeyboardEvent) => {
        if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) this.emit("nx-submit");
      }}
    ></textarea>`;
    return renderField(
      {
        id,
        label: this.label,
        hideLabel: this.hideLabel,
        optional: this.optional,
        description: this.description,
        error: message,
        labelAside: extra ? this.#counter(counterId, level) : undefined,
      },
      area,
    );
  }
}

defineElement("nx-textarea", NxTextarea);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
