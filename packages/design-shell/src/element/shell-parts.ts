// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/element/shell-parts.ts
// Responsibility:   Implements shell-parts.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { html, nothing, type TemplateResult } from "lit";
import {
  accountEntries,
  pl,
  unreadLabel,
  type AccountAction,
  type ShellApp,
  type ShellView,
  type ThemePreference,
} from "../core/index.ts";

export interface SwitcherCallbacks {
  onToggle: () => void;
  onActivate: (app: { id: string; url: string }, event: MouseEvent) => void;
  onRetry: () => void;
}

function appLink(
  app: ShellApp,
  view: ShellView,
  iconUrl: (icon: string) => string,
  onActivate: SwitcherCallbacks["onActivate"],
): TemplateResult {
  const summary =
    app.state === "maintenance" ? (app.maintenance_message ?? pl.shell.maintenance) : app.summary;
  const content = html`<img
      class="nx-shell__app-icon"
      src=${iconUrl(app.icon)}
      alt=""
      width="32"
      height="32"
    />
    <span
      ><span class="nx-shell__app-name">${app.product_name}</span
      ><span class="nx-shell__app-summary">${summary}</span></span
    >`;
  if (app.state === "maintenance") {
    return html`<span class="nx-shell__app" aria-disabled="true">${content}</span>`;
  }
  return html`<a
    class="nx-shell__app nx-focusable"
    href=${app.url}
    aria-current=${app.id === view.currentApp ? "page" : nothing}
    @click=${(event: MouseEvent) => {
      onActivate(app, event);
    }}
    >${content}</a
  >`;
}

function premiumEntry(url: string, onActivate: SwitcherCallbacks["onActivate"]): TemplateResult {
  return html`<a
    class="nx-shell__app nx-focusable"
    href=${url}
    @click=${(event: MouseEvent) => {
      onActivate({ id: "premium", url }, event);
    }}
  >
    <span class="nx-shell__app-icon" aria-hidden="true"
      ><nx-icon name="ai-sparkle" size="32"></nx-icon
    ></span>
    <span
      ><span class="nx-shell__app-name">${pl.shell.premiumEntry}</span
      ><span class="nx-shell__app-summary">${pl.shell.premiumEntryHint}</span></span
    >
  </a>`;
}

export interface SwitcherState {
  open: boolean;
  panelId: string;
  hintId: string;
}

function renderPanel(
  view: ShellView,
  state: SwitcherState,
  iconUrl: (icon: string) => string,
  callbacks: SwitcherCallbacks,
): TemplateResult {
  const premiumUrl = view.links.premium;
  const showEntry = view.premiumEntry && premiumUrl !== undefined;
  const list = (apps: readonly ShellApp[]): TemplateResult[] =>
    apps.map((app) => html`<li>${appLink(app, view, iconUrl, callbacks.onActivate)}</li>`);
  return html`<div
    id=${state.panelId}
    class="nx-shell__panel"
    role="dialog"
    aria-label=${pl.shell.switcherTitle}
  >
    ${
      view.listFailed
        ? html`<div class="nx-shell__problem">
            <p>${pl.shell.mainLoadError}</p>
            <nx-button size="sm" @click=${callbacks.onRetry}>${pl.shell.retry}</nx-button>
          </div>`
        : nothing
    }
    ${
      view.ownApps.length > 0
        ? html`<h2 class="nx-shell__section-title">${pl.shell.switcherOwn}</h2>
            <ul class="nx-shell__list">
              ${list(view.ownApps)}
            </ul>`
        : nothing
    }
    ${
      view.premiumApps.length > 0 || showEntry
        ? html`<h2 class="nx-shell__section-title">${pl.shell.switcherPremium}</h2>
            <ul class="nx-shell__list">
              ${list(view.premiumApps)}
              ${showEntry ? html`<li>${premiumEntry(premiumUrl, callbacks.onActivate)}</li>` : nothing}
            </ul>`
        : nothing
    }
  </div>`;
}

/** Funkcja renderuje przełącznik aplikacji: przycisk i okno `dialog` z sekcjami „Twoje aplikacje” i „Nexus Premium”. */
export function renderSwitcher(
  view: ShellView,
  state: SwitcherState,
  iconUrl: (icon: string) => string,
  callbacks: SwitcherCallbacks,
): TemplateResult {
  const loading = view.status === "loading";
  return html`<div class="nx-shell__switcher">
    <button
      type="button"
      class="nx-shell__button nx-focusable"
      aria-haspopup="dialog"
      aria-expanded=${String(state.open)}
      aria-controls=${state.open ? state.panelId : nothing}
      aria-disabled=${loading ? "true" : nothing}
      aria-describedby=${loading ? state.hintId : nothing}
      aria-label=${pl.shell.switcherButton}
      @click=${() => {
        if (!loading) callbacks.onToggle();
      }}
    >
      <nx-icon name="grid" size="22"></nx-icon>
    </button>
    ${
      loading
        ? html`<span id=${state.hintId} class="nx-visually-hidden"
            >${pl.shell.switcherLoading}</span
          >`
        : nothing
    }
    ${state.open ? renderPanel(view, state, iconUrl, callbacks) : nothing}
  </div>`;
}

export function renderNotifications(view: ShellView, onOpen: () => void): TemplateResult {
  const unread = unreadLabel(view.unreadCount);
  const label = view.offline
    ? pl.shell.notificationsOffline
    : unread === null
      ? pl.shell.notifications
      : pl.shell.notificationsUnread.replace("{count}", unread);
  return html`<button
    type="button"
    class="nx-shell__button nx-focusable"
    aria-label=${label}
    aria-disabled=${view.offline ? "true" : nothing}
    @click=${() => {
      if (!view.offline) onOpen();
    }}
  >
    <nx-icon name="bell" size="22"></nx-icon>
    ${
      unread === null || view.offline
        ? nothing
        : html`<span class="nx-shell__count" aria-hidden="true">${unread}</span>`
    }
  </button>`;
}

export function renderAccount(
  view: ShellView,
  onAction: (action: AccountAction) => void,
  onTheme: (theme: ThemePreference) => void,
): TemplateResult {
  const name = view.user?.name ?? pl.shell.account;
  const label = view.user === null ? pl.shell.account : pl.shell.accountOf.replace("{name}", name);
  return html`<div class="nx-shell__account">
    ${view.offline ? html`<span class="nx-shell__offline">${pl.shell.offlineBadge}</span>` : nothing}
    <nx-menu
      .align=${"end"}
      label=${pl.shell.account}
      .items=${accountEntries(view, onAction, onTheme)}
    >
      <button
        type="button"
        slot="trigger"
        class="nx-shell__button nx-focusable"
        aria-label=${label}
      >
        <nx-avatar size="sm" name=${name} .src=${view.user?.pictureUrl ?? null}></nx-avatar>
      </button>
    </nx-menu>
  </div>`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
