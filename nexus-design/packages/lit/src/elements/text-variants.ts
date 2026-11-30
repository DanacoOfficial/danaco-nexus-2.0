// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { html, type TemplateResult } from "lit";
import { defineElement } from "../base/nx-element.ts";
import { NxTextField, type InputAttributes } from "./text-field.ts";

const NON_DIGITS = /\D/g;

/** Pole hasła z przyciskiem „Pokaż hasło”. Wklejanie jest dozwolone. */
export class NxPasswordField extends NxTextField {
  static override properties = { ...NxTextField.properties, visible: { state: true } };

  declare visible: boolean;

  constructor() {
    super();
    this.visible = false;
    this.type = "password";
  }

  protected override inputType(): string {
    return this.visible ? "text" : "password";
  }

  protected override inputAttributes(): InputAttributes {
    return {
      ...super.inputAttributes(),
      autocomplete: this.autocomplete ?? "current-password",
      autoCapitalize: "off",
      autoCorrect: "off",
      spellCheck: "false",
    };
  }

  protected override endAction(): TemplateResult {
    return html`<nx-icon-button
      icon=${this.visible ? "eye-off" : "eye"}
      label=${this.visible ? "Ukryj hasło" : "Pokaż hasło"}
      .pressed=${this.visible}
      size="sm"
      @click=${() => {
        this.visible = !this.visible;
      }}
    ></nx-icon-button>`;
  }
}

/** Pole kodu jednorazowego: same cyfry, podpowiedź `one-time-code`, wklejanie kodu ze spacjami. */
export class NxOneTimeCodeField extends NxTextField {
  static override properties = { ...NxTextField.properties, length: { type: Number } };

  declare length: number;

  constructor() {
    super();
    this.length = 6;
  }

  protected override isCode(): boolean {
    return true;
  }

  protected override fieldClass(): string {
    return "nx-one-time-code";
  }

  protected override sanitize(value: string): string {
    return value.replace(NON_DIGITS, "").slice(0, this.length);
  }

  protected override inputAttributes(): InputAttributes {
    return {
      autocomplete: "one-time-code",
      inputMode: "numeric",
      enterKeyHint: "done",
      autoCapitalize: undefined,
      autoCorrect: undefined,
      spellCheck: "false",
      maxlength: String(this.length),
      pattern: `[0-9]{${String(this.length)}}`,
    };
  }
}

defineElement("nx-password-field", NxPasswordField);
defineElement("nx-one-time-code-field", NxOneTimeCodeField);
