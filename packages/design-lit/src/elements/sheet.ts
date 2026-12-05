// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/sheet.ts
// Responsibility:   Implements sheet.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type PropertyValues, type TemplateResult } from "lit";
import { inlineStyle } from "../base/inline-style.ts";
import { ModalSync } from "../base/modal.ts";
import { defineElement, nextId, NxElement } from "../base/nx-element.ts";

export type SheetSide = "right" | "left" | "bottom";

/** Element jest panelem wysuwanym (szufladą) na natywnym `<dialog>`; stopka leży w gnieździe `footer`. */
export class NxSheet extends NxElement {
  static override properties = {
    open: { type: Boolean, reflect: true },
    heading: { type: String },
    side: { type: String },
    width: { type: String },
  };

  declare open: boolean;
  declare heading: string;
  declare side: SheetSide;
  declare width: string;
  readonly #id = nextId("nx-sheet");
  readonly #modal = new ModalSync();

  constructor() {
    super();
    this.open = false;
    this.heading = "";
    this.side = "right";
    this.width = "";
  }

  protected override updated(changed: PropertyValues): void {
    if (changed.has("open")) {
      this.#modal.sync(this.querySelector<HTMLDialogElement>("dialog.nx-sheet"), this.open);
    }
  }

  #close(): void {
    if (this.emit("nx-open-change", false)) this.open = false;
  }

  override render(): TemplateResult {
    return html`<dialog
      class="nx-sheet"
      data-side=${this.side}
      aria-labelledby="${this.#id}-title"
      ${inlineStyle({ "--nx-sheet-width": this.width || null })}
      @cancel=${(event: Event) => {
        event.preventDefault();
        this.#close();
      }}
      @click=${(event: Event) => {
        if (event.target === event.currentTarget) this.#close();
      }}
    >
      <div class="nx-sheet__panel">
        <div class="nx-sheet__header">
          <h2 id="${this.#id}-title" class="nx-sheet__title">${this.heading}</h2>
          <nx-icon-button
            icon="close"
            label="Zamknij panel"
            size="sm"
            @click=${() => {
              this.#close();
            }}
          ></nx-icon-button>
        </div>
        <div class="nx-sheet__body">${this.slotted()}</div>
        ${
          this.hasSlotted("footer")
            ? html`<div class="nx-sheet__footer">${this.slotted("footer")}</div>`
            : nothing
        }
      </div>
    </dialog>`;
  }
}

defineElement("nx-sheet", NxSheet);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
