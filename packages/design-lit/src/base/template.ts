// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/base/template.ts
// Responsibility:   Implements template.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type TemplateResult } from "lit";
import { iconNames } from "@nexus/design-icons/lit";
import { shortcutLabel, type Shortcut } from "@nexus/design-styles";

/** Wszystko, co szablon potrafi narysować: tekst, wynik `html`, węzeł albo lista. */
export type Renderable = unknown;

/** Wartość jest nazwą ikony z `@nexus/design-icons` albo dowolną treścią. */
export type IconValue = Renderable;

/** Wartość atrybutu albo jego brak: pusty tekst i `null` usuwają atrybut. */
export function attr(value: string | number | null | undefined): string | typeof nothing {
  return value === undefined || value === null || value === "" ? nothing : String(value);
}

/** Funkcja zwraca atrybut znacznikowy (`data-open=""`), który występuje tylko przy spełnionym warunku. */
export function flag(condition: boolean): "" | typeof nothing {
  return condition ? "" : nothing;
}

/** Funkcja zwraca atrybut ARIA o wartości `true`, który występuje tylko przy spełnionym warunku. */
export function ariaTrue(condition: boolean): "true" | typeof nothing {
  return condition ? "true" : nothing;
}

const ICON_NAMES: ReadonlySet<string> = new Set(iconNames);

/** Ikona z nazwy; wartości inne niż nazwa ikony są rysowane bez zmian. */
export function renderIcon(icon: IconValue, size = 16): Renderable {
  if (typeof icon === "string" && ICON_NAMES.has(icon)) {
    return html`<nx-icon name=${icon} size=${size}></nx-icon>`;
  }
  return icon === undefined || icon === null || icon === "" ? nothing : icon;
}

/** Konwerter zamienia atrybut z klawiszami rozdzielonymi przecinkami (`keys="Ctrl,K"`) na listę. */
export const shortcutConverter = {
  fromAttribute: (value: string | null): Shortcut | undefined =>
    value === null || value === "" ? undefined : value.split(",").map((key) => key.trim()),
  toAttribute: (value: Shortcut | undefined): string | null => value?.join(",") ?? null,
};

/** Atrybut logiczny z trzecim stanem „nie dotyczy”: brak atrybutu to `undefined`. */
export const tristateConverter = {
  fromAttribute: (value: string | null): boolean | undefined =>
    value === null ? undefined : value !== "false",
  toAttribute: (value: boolean | undefined): string | null =>
    value === undefined ? null : String(value),
};

export function spinner(
  size: "sm" | "md" = "sm",
  tone: "current" | "ai" = "current",
  label?: string,
): TemplateResult {
  return html`<span
    class="nx-spinner"
    data-size=${size}
    data-tone=${tone}
    role=${label ? "status" : nothing}
    aria-label=${attr(label)}
    aria-hidden=${label ? nothing : "true"}
  ></span>`;
}

export function kbd(
  keys: Shortcut,
  variant: "default" | "inverse" | "on-accent" = "default",
): TemplateResult {
  return html`<span class="nx-kbd" data-variant=${variant}
    >${keys.map((key) => html`<kbd class="nx-kbd__key">${shortcutLabel(key)}</kbd>`)}</span
  >`;
}

export type ControlSize = "sm" | "md" | "lg";
export type Tone = "neutral" | "accent" | "success" | "warning" | "danger" | "info" | "ai";

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
