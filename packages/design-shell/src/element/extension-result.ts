// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/element/extension-result.ts
// Responsibility:   Implements extension-result.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type PropertyValues, type TemplateResult } from "lit";
import { NxElement } from "@nexus/design-lit";
import { openResultStream, pl, type ResultSourceFactory, type ResultState } from "../core/index.ts";
import { define } from "./define.ts";

/** Panel wyników działania punktu rozszerzenia: tekst napływa strumieniem SSE z `events-url`. */
export class NxExtensionResult extends NxElement {
  static override properties = {
    eventsUrl: { type: String, attribute: "events-url" },
    heading: { type: String },
    headingLevel: { type: Number, attribute: "heading-level" },
    closable: { type: Boolean },
    sourceFactory: { attribute: false },
    result: { state: true },
  };

  static override projectsContent = false;

  declare eventsUrl: string | null;
  declare heading: string;
  declare headingLevel: number;
  declare closable: boolean;
  declare sourceFactory: ResultSourceFactory | undefined;
  declare result: ResultState;
  #stop: (() => void) | null = null;

  constructor() {
    super();
    this.eventsUrl = null;
    this.heading = pl.extension.resultTitle;
    this.headingLevel = 2;
    this.closable = false;
    this.result = { status: "running", text: "" };
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    this.#stop?.();
    this.#stop = null;
  }

  protected override willUpdate(changed: PropertyValues): void {
    if (!changed.has("eventsUrl") && !changed.has("sourceFactory") && this.#stop !== null) return;
    this.#stop?.();
    if (this.eventsUrl === null) {
      this.result = { status: "failed", text: "" };
      this.#stop = () => undefined;
      return;
    }
    this.result = { status: "running", text: "" };
    this.#stop = openResultStream(
      this.eventsUrl,
      (state) => {
        this.result = state;
      },
      this.sourceFactory,
    );
  }

  override render(): TemplateResult {
    const { status, text } = this.result;
    const label =
      status === "running"
        ? pl.extension.resultRunning
        : status === "done"
          ? pl.extension.resultDone
          : pl.extension.resultFailed;
    return html`<section
      class="nx-extension-result"
      aria-label=${this.heading}
      data-status=${status}
    >
      <div class="nx-extension-result__header">
        <div class="nx-extension-result__title" role="heading" aria-level=${this.headingLevel}>
          ${this.heading}
        </div>
        ${
          this.closable
            ? html`<nx-icon-button
                size="sm"
                icon="close"
                label=${pl.extension.resultClose}
                @click=${() => {
                  this.emit("nexus-extension-result-close");
                }}
              ></nx-icon-button>`
            : nothing
        }
      </div>
      <div aria-live="polite">
        ${
          status === "running"
            ? html`<p class="nx-extension-result__text"><nx-spinner></nx-spinner> ${label}</p>`
            : nothing
        }
        ${status === "failed" ? html`<p class="nx-extension-result__text">${label}</p>` : nothing}
        ${text === "" ? nothing : html`<p class="nx-extension-result__text">${text}</p>`}
      </div>
    </section>`;
  }
}

define("nx-extension-result", NxExtensionResult);

declare global {
  interface HTMLElementTagNameMap {
    "nx-extension-result": NxExtensionResult;
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
