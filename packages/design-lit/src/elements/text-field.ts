// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/text-field.ts
// Responsibility:   Implements text-field.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type TemplateResult } from "lit";
import { describedBy } from "@nexus/design-styles";
import { renderField } from "../base/field.ts";
import { defineElement, nextId, NxElement } from "../base/nx-element.ts";
import { attr, flag, renderIcon, type IconValue, type Renderable } from "../base/template.ts";

/** Interfejs opisuje atrybuty przekazywane wprost do natywnego `<input>` (menedżery haseł, klawiatury mobilne). */
export interface InputAttributes {
  autocomplete?: string | undefined;
  inputMode?: string | undefined;
  enterKeyHint?: string | undefined;
  autoCapitalize?: string | undefined;
  autoCorrect?: string | undefined;
  spellCheck?: string | undefined;
  maxlength?: string | undefined;
  pattern?: string | undefined;
}

/**
 * Element jest polem jednowierszowym. Natywny `<input>` leży w drzewie światła, a `autocomplete`,
 * `inputmode` i `enterkeyhint` trafiają bezpośrednio do niego.
 */
export class NxTextField extends NxElement {
  static override properties = {
    label: { type: String },
    value: { type: String },
    hideLabel: { type: Boolean, attribute: "hide-label" },
    description: { type: String },
    error: { type: String },
    optional: { type: Boolean },
    iconStart: { attribute: "icon-start" },
    clearable: { type: Boolean },
    size: { type: String },
    type: { type: String },
    code: { type: Boolean },
    extraDescribedBy: { type: String, attribute: "extra-described-by" },
    inputId: { type: String, attribute: "input-id" },
    readonly: { type: Boolean },
    disabled: { type: Boolean },
    required: { type: Boolean },
    name: { type: String },
    placeholder: { type: String },
    autocomplete: { type: String },
    inputMode: { type: String, attribute: "inputmode" },
    enterKeyHint: { type: String, attribute: "enterkeyhint" },
    autoCapitalize: { type: String, attribute: "autocapitalize" },
    autoCorrect: { type: String, attribute: "autocorrect" },
    spellCheck: { type: String, attribute: "spellcheck" },
    maxlength: { type: String },
    pattern: { type: String },
  };

  declare label: string;
  declare value: string;
  declare hideLabel: boolean;
  declare description: string;
  declare error: string;
  declare optional: boolean;
  declare iconStart: IconValue;
  declare clearable: boolean;
  declare size: "sm" | "md" | "lg";
  declare type: "text" | "email" | "url" | "tel" | "number" | "search" | "password";
  declare code: boolean;
  declare extraDescribedBy: string;
  declare inputId: string;
  declare readonly: boolean;
  declare disabled: boolean;
  declare required: boolean;
  declare name: string;
  declare placeholder: string;
  declare autocomplete: string | undefined;
  declare inputMode: string;
  declare enterKeyHint: string;
  declare autoCapitalize: string;
  declare autoCorrect: string | undefined;
  declare spellCheck: string | undefined;
  declare maxlength: string | undefined;
  declare pattern: string | undefined;
  readonly #generatedId = nextId("nx-input");

  constructor() {
    super();
    this.label = "";
    this.value = "";
    this.hideLabel = false;
    this.description = "";
    this.error = "";
    this.optional = false;
    this.clearable = false;
    this.size = "md";
    this.type = "text";
    this.code = false;
    this.extraDescribedBy = "";
    this.inputId = "";
    this.readonly = false;
    this.disabled = false;
    this.required = false;
    this.name = "";
    this.placeholder = "";
  }

  protected get controlId(): string {
    return this.inputId || this.#generatedId;
  }

  /** Metoda zwraca wartości wymuszane przez odmiany pola (hasło, kod jednorazowy); domyślnie są to atrybuty elementu. */
  protected inputAttributes(): InputAttributes {
    return {
      autocomplete: this.autocomplete,
      inputMode: this.inputMode,
      enterKeyHint: this.enterKeyHint,
      autoCapitalize: this.autoCapitalize,
      autoCorrect: this.autoCorrect,
      spellCheck: this.spellCheck,
      maxlength: this.maxlength,
      pattern: this.pattern,
    };
  }

  protected inputType(): string {
    return this.type;
  }

  /** Metoda zwraca dodatkową kontrolkę po prawej stronie pola (na przykład przycisk „Pokaż hasło”). */
  protected endAction(): Renderable {
    return nothing;
  }

  protected isCode(): boolean {
    return this.code;
  }

  protected fieldClass(): string {
    return "";
  }

  /** Metoda przekształca wpisywaną wartość przed zapisaniem (na przykład zostawia same cyfry). */
  protected sanitize(value: string): string {
    return value;
  }

  protected override focusTarget(): HTMLElement | null {
    return this.querySelector<HTMLElement>("input");
  }

  protected setValue(value: string): void {
    this.value = value;
    this.emit("nx-change", value);
  }

  protected override updated(): void {
    const input = this.querySelector("input");
    if (input && input.value !== this.value) input.value = this.value;
  }

  #onInput(event: Event): void {
    const input = event.target as HTMLInputElement;
    const next = this.sanitize(input.value);
    if (next !== input.value) input.value = next;
    this.setValue(next);
  }

  #trailing(canClear: boolean): TemplateResult {
    const action = this.endAction();
    return html`${
      canClear
        ? html`<span class="nx-input__action"
            ><nx-icon-button
              icon="close"
              label=${`Wyczyść: ${this.label}`}
              size="sm"
              @click=${() => {
                this.setValue("");
              }}
            ></nx-icon-button
          ></span>`
        : nothing
    }${action === nothing ? nothing : html`<span class="nx-input__action">${action}</span>`}`;
  }

  #input(attrs: InputAttributes): TemplateResult {
    const id = this.controlId;
    return html`<input
      id=${id}
      type=${this.inputType()}
      class="nx-input__control"
      .value=${this.value}
      ?readonly=${this.readonly}
      ?disabled=${this.disabled}
      ?required=${this.required}
      name=${attr(this.name)}
      placeholder=${attr(this.placeholder)}
      autocomplete=${attr(attrs.autocomplete)}
      inputmode=${attr(attrs.inputMode)}
      enterkeyhint=${attr(attrs.enterKeyHint)}
      autocapitalize=${attr(attrs.autoCapitalize)}
      autocorrect=${attr(attrs.autoCorrect)}
      spellcheck=${attr(attrs.spellCheck)}
      maxlength=${attr(attrs.maxlength)}
      pattern=${attr(attrs.pattern)}
      aria-invalid=${this.error ? "true" : nothing}
      aria-describedby=${attr(
        describedBy(id, this.description, this.error, this.extraDescribedBy || undefined),
      )}
      data-code=${flag(this.isCode())}
      @input=${(event: Event) => {
        this.#onInput(event);
      }}
    />`;
  }

  override render(): TemplateResult {
    const canClear = this.clearable && this.value !== "" && !this.readonly && !this.disabled;
    const frame = html`<div
      class="nx-input"
      data-size=${this.size}
      data-invalid=${this.error ? "true" : nothing}
      data-readonly=${this.readonly ? "true" : nothing}
      data-disabled=${this.disabled ? "true" : nothing}
    >
      ${
        this.iconStart
          ? html`<span class="nx-input__icon">${renderIcon(this.iconStart, 16)}</span>`
          : nothing
      }${this.#input(this.inputAttributes())}${this.#trailing(canClear)}
    </div>`;
    return renderField(
      {
        id: this.controlId,
        label: this.label,
        hideLabel: this.hideLabel,
        optional: this.optional,
        description: this.description,
        error: this.error,
        className: this.fieldClass(),
      },
      frame,
    );
  }
}

defineElement("nx-text-field", NxTextField);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
