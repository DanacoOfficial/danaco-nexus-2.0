// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/base/field.ts
// Responsibility:   Implements field.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type TemplateResult } from "lit";
import { cx } from "@nexus/design-styles";
import { renderIcon, type Renderable } from "./template.ts";

export interface FieldParts {
  /** Identyfikator kontrolki, którą opisuje pole. */
  id: string;
  label: string;
  hideLabel?: boolean | undefined;
  optional?: boolean | undefined;
  description?: string | undefined;
  error?: string | undefined;
  /** Pole zawiera dodatek po prawej w wierszu etykiety, na przykład licznik znaków. */
  labelAside?: Renderable;
  width?: "full" | "auto" | undefined;
  className?: string | undefined;
}

/** Funkcja renderuje oprawę pola formularza: etykietę, znacznik „opcjonalne”, opis i komunikat błędu. */
export function renderField(parts: FieldParts, control: Renderable): TemplateResult {
  const { id, label, hideLabel = false, optional = false, description, error, labelAside } = parts;
  const aside =
    labelAside ?? (optional ? html`<span class="nx-field__optional">opcjonalne</span>` : nothing);
  return html`<div class=${cx("nx-field", parts.className)} data-width=${parts.width ?? "full"}>
    <div class=${cx("nx-field__header", hideLabel && "nx-visually-hidden")}>
      <label class="nx-field__label" for=${id}>${label}</label>${aside}
    </div>
    ${control}
    ${
      description
        ? html`<p id="${id}-description" class="nx-field__description">${description}</p>`
        : nothing
    }
    ${
      error
        ? html`<p id="${id}-error" class="nx-field__error">
            ${renderIcon("status-error", 14)}${error}
          </p>`
        : nothing
    }
  </div>`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
