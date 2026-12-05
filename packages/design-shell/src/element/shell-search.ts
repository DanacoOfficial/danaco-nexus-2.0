// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/element/shell-search.ts
// Responsibility:   Implements shell-search.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type TemplateResult } from "lit";
import { pl } from "../core/index.ts";

export interface SearchState {
  offline: boolean;
  compact: boolean;
  open: boolean;
  hintId: string;
}

export interface SearchCallbacks {
  onOpenChange: (open: boolean) => void;
  onSubmit: (query: string) => void;
}

function renderToggle(
  state: SearchState,
  callbacks: SearchCallbacks,
): TemplateResult | typeof nothing {
  if (!state.compact) return nothing;
  return html`<button
    type="button"
    class="nx-shell__button nx-shell__search-toggle nx-focusable"
    data-search-toggle
    aria-label=${pl.shell.searchOpen}
    aria-expanded=${String(state.open)}
    @click=${() => {
      callbacks.onOpenChange(true);
    }}
  >
    <nx-icon name="search" size="22"></nx-icon>
  </button>`;
}

function renderClose(
  state: SearchState,
  callbacks: SearchCallbacks,
): TemplateResult | typeof nothing {
  if (!state.compact || !state.open) return nothing;
  return html`<button
    type="button"
    class="nx-shell__button nx-focusable"
    aria-label=${pl.shell.searchClose}
    @click=${() => {
      callbacks.onOpenChange(false);
    }}
  >
    <nx-icon name="close" size="20"></nx-icon>
  </button>`;
}

/** Pole wyszukiwania; w układzie wąskim przycisk otwiera pole na całą szerokość paska. */
export function renderSearch(state: SearchState, callbacks: SearchCallbacks): TemplateResult {
  const submit = (event: SubmitEvent): void => {
    event.preventDefault();
    const input = (event.currentTarget as HTMLFormElement).querySelector("input");
    const query = input?.value.trim() ?? "";
    if (query !== "" && !state.offline) callbacks.onSubmit(query);
  };
  return html`${renderToggle(state, callbacks)}
    <form
      class="nx-shell__search"
      role="search"
      @submit=${submit}
      @keydown=${(event: KeyboardEvent) => {
        if (event.key === "Escape" && state.compact) callbacks.onOpenChange(false);
      }}
    >
      <input
        type="search"
        class="nx-shell__search-input nx-focusable"
        name="q"
        aria-label=${pl.shell.searchLabel}
        placeholder=${pl.shell.searchPlaceholder}
        autocomplete="off"
        ?disabled=${state.offline}
        aria-describedby=${state.offline ? state.hintId : nothing}
      />
      ${
        state.offline
          ? html`<span id=${state.hintId} class="nx-visually-hidden"
              >${pl.shell.searchOffline}</span
            >`
          : nothing
      }
      ${renderClose(state, callbacks)}
    </form>`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
