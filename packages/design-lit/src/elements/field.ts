// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/field.ts
// Responsibility:   Implements field.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { type TemplateResult } from "lit";
import { renderField } from "../base/field.ts";
import { defineElement, NxElement } from "../base/nx-element.ts";

/** Oprawa dowolnej kontrolki: etykieta, opis i błąd; kontrolka w treści, `control-id` to jej `id`. */
export class NxField extends NxElement {
  static override properties = {
    controlId: { type: String, attribute: "control-id" },
    label: { type: String },
    hideLabel: { type: Boolean, attribute: "hide-label" },
    optional: { type: Boolean },
    description: { type: String },
    error: { type: String },
    width: { type: String },
  };

  declare controlId: string;
  declare label: string;
  declare hideLabel: boolean;
  declare optional: boolean;
  declare description: string;
  declare error: string;
  declare width: "full" | "auto";

  constructor() {
    super();
    this.controlId = "";
    this.label = "";
    this.hideLabel = false;
    this.optional = false;
    this.description = "";
    this.error = "";
    this.width = "full";
  }

  override render(): TemplateResult {
    const aside = this.hasSlotted("label-aside") ? this.slotted("label-aside") : undefined;
    return renderField(
      {
        id: this.controlId,
        label: this.label,
        hideLabel: this.hideLabel,
        optional: this.optional,
        description: this.description,
        error: this.error,
        labelAside: aside,
        width: this.width,
      },
      this.slotted(),
    );
  }
}

defineElement("nx-field", NxField);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
