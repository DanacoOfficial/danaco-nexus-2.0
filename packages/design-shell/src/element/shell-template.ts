// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/element/shell-template.ts
// Responsibility:   Implements shell-template.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type TemplateResult } from "lit";
import {
  focusMain,
  isBannerProblem,
  pl,
  type AccountAction,
  type ShellView,
  type ThemePreference,
} from "../core/index.ts";
import { renderAccount, renderNotifications, renderSwitcher } from "./shell-parts.ts";
import { renderSearch } from "./shell-search.ts";

/** Wszystko, czego szablon paska potrzebuje od elementu: stan, węzły slotów i wywołania zwrotne. */
export interface ShellUi {
  view: ShellView;
  compact: boolean;
  searchOpen: boolean;
  switcherOpen: boolean;
  notice: string;
  mainId: string;
  ids: { panel: string; hint: string; search: string };
  iconUrl: (icon: string) => string;
  actionNodes: Node[];
  agentNodes: Node[];
  onKeydown: (event: KeyboardEvent) => void;
  onToggleSwitcher: () => void;
  onActivateApp: (app: { id: string; url: string }, event: MouseEvent) => void;
  onRetry: () => void;
  onSearchOpenChange: (open: boolean) => void;
  onSearch: (query: string) => void;
  onNotifications: () => void;
  onAgent: () => void;
  onAccountAction: (action: AccountAction) => void;
  onTheme: (theme: ThemePreference) => void;
}

function renderBrand(ui: ShellUi): TemplateResult {
  const { view } = ui;
  const mark =
    view.currentIcon === null
      ? nothing
      : html`<img
          class="nx-shell__brand-mark"
          src=${ui.iconUrl(view.currentIcon)}
          alt=""
          width="24"
          height="24"
        />`;
  return html`<span class="nx-shell__brand"
    >${mark}<span class="nx-shell__brand-name">${view.productName}</span></span
  >`;
}

function renderAgent(ui: ShellUi): TemplateResult | typeof nothing {
  if (!ui.view.agentVisible) return nothing;
  if (ui.agentNodes.length > 0) return html`${ui.agentNodes}`;
  return html`<button
    type="button"
    class="nx-shell__button nx-shell__agent nx-focusable"
    data-point="shell.bar.agent"
    aria-label=${pl.shell.agent}
    @click=${ui.onAgent}
  >
    <nx-icon name="agent" size="22"></nx-icon>
  </button>`;
}

function renderCluster(ui: ShellUi): TemplateResult {
  return html`<div class="nx-shell__actions">
    ${ui.actionNodes} ${renderAgent(ui)} ${renderNotifications(ui.view, ui.onNotifications)}
    ${renderAccount(ui.view, ui.onAccountAction, ui.onTheme)}
  </div>`;
}

function renderBanners(view: ShellView): TemplateResult | typeof nothing {
  if (view.problem === null || !isBannerProblem(view.problem)) return nothing;
  return html`<nx-premium-required
      .problem=${view.problem}
      .context=${view.context}
    ></nx-premium-required>
    <nx-plan-limit .problem=${view.problem} .context=${view.context}></nx-plan-limit>`;
}

/** Funkcja renderuje pasek górny: odnośnik do treści, pasek z przełącznikiem, wyszukiwaniem i kontem oraz banery
/** planu. */
export function renderShell(ui: ShellUi): TemplateResult {
  const { view } = ui;
  const search = {
    offline: view.offline,
    compact: ui.compact,
    open: ui.searchOpen,
    hintId: ui.ids.search,
  };
  return html`<header
    class="nx-shell"
    aria-label=${pl.shell.barLabel}
    data-status=${view.status}
    data-app=${view.currentApp}
    data-compact=${String(ui.compact)}
    data-search-open=${String(ui.searchOpen)}
    @keydown=${ui.onKeydown}
  >
    <a
      class="nx-shell__skip nx-focusable"
      href=${`#${ui.mainId}`}
      @click=${(event: Event) => {
        event.preventDefault();
        focusMain(document, ui.mainId);
      }}
      >${pl.shell.skipToContent}</a
    >
    <div class="nx-shell__bar">
      ${renderSwitcher(
        view,
        { open: ui.switcherOpen, panelId: ui.ids.panel, hintId: ui.ids.hint },
        ui.iconUrl,
        { onToggle: ui.onToggleSwitcher, onActivate: ui.onActivateApp, onRetry: ui.onRetry },
      )}
      ${renderBrand(ui)}
      ${renderSearch(search, { onOpenChange: ui.onSearchOpenChange, onSubmit: ui.onSearch })}
      ${renderCluster(ui)}
      <div class="nx-shell__notice" role="status">${ui.notice}</div>
    </div>
    ${renderBanners(view)}
  </header>`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
