// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/elements/dialog.ts
// Responsibility:   Implements dialog.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type PropertyValues, type TemplateResult } from "lit";
import { ModalSync } from "../base/modal.ts";
import { defineElement, nextId, NxElement } from "../base/nx-element.ts";
import { attr, renderIcon, type IconValue } from "../base/template.ts";

export type DialogVariant = "confirm" | "form" | "destructive" | "preview";

export interface DialogConfirmDetail {
  /** Przycisk potwierdzenia pokazuje wysyłanie, dopóki obietnica się nie rozstrzygnie. */
  waitUntil: (pending: Promise<unknown>) => void;
}

/**
 * Okno dialogowe na natywnym `<dialog>`: zasłona, pułapka fokusu i Esc pochodzą od przeglądarki.
 * Zamknięcie zgłasza `nx-open-change` (można anulować); `nx-confirm` zgłasza potwierdzenie.
 */
export class NxDialog extends NxElement {
  static override properties = {
    open: { type: Boolean, reflect: true },
    variant: { type: String },
    heading: { type: String },
    description: { type: String },
    icon: {},
    confirmable: { type: Boolean },
    confirmLabel: { type: String, attribute: "confirm-label" },
    cancelLabel: { type: String, attribute: "cancel-label" },
    confirmPhrase: { type: String, attribute: "confirm-phrase" },
    dirty: { type: Boolean },
    footerHint: { type: String, attribute: "footer-hint" },
    phrase: { state: true },
    sending: { state: true },
  };

  declare open: boolean;
  declare variant: DialogVariant;
  declare heading: string;
  declare description: string;
  declare icon: IconValue;
  declare confirmable: boolean;
  declare confirmLabel: string;
  declare cancelLabel: string;
  declare confirmPhrase: string;
  declare dirty: boolean;
  declare footerHint: string;
  declare phrase: string;
  declare sending: boolean;
  readonly #id = nextId("nx-dialog");
  readonly #modal = new ModalSync();

  constructor() {
    super();
    this.open = false;
    this.variant = "confirm";
    this.heading = "";
    this.description = "";
    this.confirmable = false;
    this.confirmLabel = "Potwierdź";
    this.cancelLabel = "Anuluj";
    this.confirmPhrase = "";
    this.dirty = false;
    this.footerHint = "";
    this.phrase = "";
    this.sending = false;
  }

  protected override updated(changed: PropertyValues): void {
    if (changed.has("open")) {
      this.#modal.sync(this.querySelector<HTMLDialogElement>("dialog.nx-dialog"), this.open);
    }
  }

  get #blocked(): boolean {
    return (
      this.confirmPhrase !== "" &&
      this.phrase.trim().toLowerCase() !== this.confirmPhrase.toLowerCase()
    );
  }

  #close(): void {
    this.phrase = "";
    if (this.emit("nx-open-change", false)) this.open = false;
  }

  #confirm(): void {
    const pending: Promise<unknown>[] = [];
    const detail: DialogConfirmDetail = { waitUntil: (promise) => pending.push(promise) };
    this.emit("nx-confirm", detail);
    if (pending.length === 0) return;
    this.sending = true;
    void Promise.allSettled(pending).then(() => {
      this.sending = false;
    });
  }

  #onClick(event: Event): void {
    const backdrop = (this.variant === "confirm" || this.variant === "preview") && !this.dirty;
    if (backdrop && event.target === event.currentTarget) this.#close();
  }

  #onKeyDown(event: KeyboardEvent): void {
    const submit = event.key === "Enter" && (event.ctrlKey || event.metaKey);
    if (this.variant === "form" && submit && !this.#blocked && this.confirmable) this.#confirm();
  }

  #header(): TemplateResult {
    return html`<div class="nx-dialog__header">
      <div class="nx-dialog__heading">
        ${this.icon ? html`<span class="nx-dialog__icon">${renderIcon(this.icon, 20)}</span>` : nothing}
        <h2 id="${this.#id}-title" class="nx-dialog__title">${this.heading}</h2>
      </div>
      <nx-icon-button
        icon="close"
        label="Zamknij"
        size="sm"
        @click=${() => {
          this.#close();
        }}
      ></nx-icon-button>
    </div>`;
  }

  #body(): TemplateResult {
    const hasDescription = this.description !== "" || this.hasSlotted("description");
    return html`<div class="nx-dialog__body">
      ${
        hasDescription
          ? html`<div id="${this.#id}-description" class="nx-dialog__description">
              ${this.description}${this.slotted("description")}
            </div>`
          : nothing
      }
      ${this.slotted()}
      ${
        this.confirmPhrase
          ? html`<nx-text-field
              label=${`Wpisz „${this.confirmPhrase}”, aby potwierdzić`}
              .value=${this.phrase}
              autocomplete="off"
              data-autofocus=""
              @nx-change=${(event: CustomEvent<string>) => {
                event.stopPropagation();
                this.phrase = event.detail;
              }}
            ></nx-text-field>`
          : nothing
      }
    </div>`;
  }

  #footer(): TemplateResult {
    const destructive = this.variant === "destructive";
    const reason = this.#blocked ? `Wpisz „${this.confirmPhrase}”, aby odblokować.` : "";
    return html`<div class="nx-dialog__footer">
      <span class="nx-dialog__hint">${this.footerHint}${this.slotted("footer-hint")}</span>
      <span class="nx-dialog__actions">
        <nx-button
          variant="secondary"
          ?disabled=${this.sending}
          data-autofocus=${destructive ? "" : nothing}
          @click=${() => {
            this.#close();
          }}
          >${this.cancelLabel}</nx-button
        >
        <nx-button
          variant=${destructive ? "danger" : "primary"}
          ?loading=${this.sending}
          ?disabled=${this.#blocked}
          disabled-reason=${attr(reason)}
          data-autofocus=${this.variant === "confirm" ? "" : nothing}
          @click=${() => {
            this.#confirm();
          }}
          >${this.confirmLabel}</nx-button
        >
      </span>
    </div>`;
  }

  override render(): TemplateResult {
    const alert = this.variant === "confirm" || this.variant === "destructive";
    return html`<dialog
      class="nx-dialog"
      data-variant=${this.variant}
      role=${alert ? "alertdialog" : nothing}
      aria-labelledby="${this.#id}-title"
      aria-describedby=${
        this.description || this.hasSlotted("description") ? `${this.#id}-description` : nothing
      }
      @cancel=${(event: Event) => {
        event.preventDefault();
        this.#close();
      }}
      @click=${(event: Event) => {
        this.#onClick(event);
      }}
      @keydown=${(event: KeyboardEvent) => {
        this.#onKeyDown(event);
      }}
    >
      <div class="nx-dialog__panel">
        ${this.#header()}${this.#body()}${this.confirmable ? this.#footer() : nothing}
      </div>
    </dialog>`;
  }
}

defineElement("nx-dialog", NxDialog);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
