// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/announcer.ts
// Responsibility:   Implements announcer.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, type TemplateResult } from "lit";
import { defineElement, NxElement } from "../base/nx-element.ts";

let message = "";
const listeners = new Set<() => void>();

/** Wpisuje komunikat do obszaru `aria-live`; pusty tekst go czyści. */
export function announce(text: string): void {
  if (text === message) return;
  message = text;
  for (const listener of listeners) listener();
}

/**
 * Element jest jednym obszarem `status` osadzonym w interfejsie na stałe. Czytnik ekranu zna go od chwili
 * otwarcia strony, więc tekst wpisany później jest ogłaszany niezawodnie (WCAG 4.1.3).
 */
export class NxAnnouncer extends NxElement {
  readonly #listener = (): void => {
    this.requestUpdate();
  };

  override connectedCallback(): void {
    super.connectedCallback();
    listeners.add(this.#listener);
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    listeners.delete(this.#listener);
  }

  override render(): TemplateResult {
    return html`<span role="status" aria-live="polite" class="nx-visually-hidden"
      >${message}</span
    >`;
  }
}

defineElement("nx-announcer", NxAnnouncer);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
