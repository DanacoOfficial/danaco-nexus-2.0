// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/element/nexus-shell.ts
// Responsibility:   Implements nexus-shell.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { PropertyValues, TemplateResult } from "lit";
import { NxElement } from "@nexus/design-lit";
import {
  buildShellView,
  createShellDataSource,
  defaultAppIconUrl,
  isBannerProblem,
  isCompactViewport,
  listenDismiss,
  matchesSearchShortcut,
  navigate,
  PROBLEM_EVENT,
  pl,
  publishShell,
  safeNavigationUrl,
  searchTarget,
  SHELL_EVENT,
  trapTab,
  viewOverrides,
  watchCompact,
  type AccountAction,
  type ProblemDetails,
  type ShellContext,
  type ShellDataSource,
  type ShellLinks,
  type ShellState,
  type ShellStatus,
  type ShellView,
  type ThemePreference,
} from "../core/index.ts";
import {
  applyReducedMotion,
  applyTheme,
  broadcastTheme,
  watchSystemTheme,
  watchThemeBroadcast,
} from "../theme/index.ts";
import "./banners.ts";
import { define, nextId } from "./define.ts";
import { EMPTY_STATE, nullableNumber, NOTICE_MS } from "./shell-state.ts";
import { renderShell, type ShellUi } from "./shell-template.ts";

/** Element jest paskiem górnym Nexusa (Lit): ma ten sam kontrakt, logikę danych i teksty co `<NexusShell>` w React. */
export class NexusShellElement extends NxElement {
  static override properties = {
    currentApp: { type: String, attribute: "current-app" },
    context: { attribute: false },
    dataSource: { attribute: false },
    unreadCount: { attribute: "unread-count", converter: { fromAttribute: nullableNumber } },
    theme: { type: String },
    status: { type: String },
    problem: { attribute: false },
    searchUrl: { type: String, attribute: "search-url" },
    searchShortcut: { type: String, attribute: "search-shortcut" },
    mainId: { type: String, attribute: "main-id" },
    links: { attribute: false },
    compact: { type: Boolean },
    appIconUrl: { attribute: false },
    allowLocalhost: { type: Boolean, attribute: "allow-localhost" },
    state: { state: true },
    localTheme: { state: true },
    reported: { state: true },
    switcherOpen: { state: true },
    searchOpen: { state: true },
    viewportCompact: { state: true },
    notice: { state: true },
  };

  declare currentApp: string;
  declare context: ShellContext | null | undefined;
  declare dataSource: ShellDataSource | undefined;
  declare unreadCount: number | null | undefined;
  declare theme: ThemePreference | undefined;
  declare status: ShellStatus | undefined;
  declare problem: ProblemDetails | null | undefined;
  declare searchUrl: string | undefined;
  declare searchShortcut: string;
  declare mainId: string;
  declare links: Partial<ShellLinks> | undefined;
  declare compact: boolean;
  declare appIconUrl: (icon: string) => string;
  declare allowLocalhost: boolean;
  declare state: ShellState;
  declare localTheme: ThemePreference | null;
  declare reported: ProblemDetails | null;
  declare switcherOpen: boolean;
  declare searchOpen: boolean;
  declare viewportCompact: boolean;
  declare notice: string;

  readonly #ids = {
    panel: nextId("nx-shell-panel"),
    hint: nextId("nx-shell-hint"),
    search: nextId("nx-shell-search"),
  };
  #cleanups: (() => void)[] = [];
  #unsubscribe: (() => void) | null = null;
  #fallback: ShellDataSource | null = null;
  #noticeTimer: ReturnType<typeof setTimeout> | undefined;
  #lastFailure: string | null = null;
  #lastExpired: string | null = null;

  constructor() {
    super();
    this.currentApp = "";
    this.searchShortcut = "/";
    this.mainId = "content";
    this.compact = false;
    this.appIconUrl = defaultAppIconUrl;
    this.allowLocalhost = false;
    this.state = EMPTY_STATE;
    this.localTheme = null;
    this.reported = null;
    this.switcherOpen = false;
    this.searchOpen = false;
    this.viewportCompact = isCompactViewport();
    this.notice = "";
  }

  static override projectsContent = true;

  override connectedCallback(): void {
    super.connectedCallback();
    const onProblem = (event: Event): void => {
      const problem = (event as CustomEvent<ProblemDetails>).detail;
      if (isBannerProblem(problem)) this.reported = problem;
    };
    window.addEventListener(PROBLEM_EVENT, onProblem);
    const onKey = (event: KeyboardEvent): void => {
      if (!matchesSearchShortcut(event, this.searchShortcut)) return;
      event.preventDefault();
      if (this.#compact()) this.searchOpen = true;
      void this.updateComplete.then(() => {
        this.querySelector<HTMLInputElement>(".nx-shell__search-input")?.focus();
      });
    };
    document.addEventListener("keydown", onKey);
    this.#cleanups = [
      () => {
        window.removeEventListener(PROBLEM_EVENT, onProblem);
      },
      () => {
        document.removeEventListener("keydown", onKey);
      },
      watchCompact((compact) => {
        this.viewportCompact = compact;
      }),
      watchSystemTheme(() => this.localTheme ?? this.#view().theme),
      watchThemeBroadcast((theme) => {
        this.localTheme = theme;
        applyTheme(theme);
      }),
    ];
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    for (const cleanup of this.#cleanups.splice(0)) cleanup();
    this.#unsubscribe?.();
    this.#unsubscribe = null;
    clearTimeout(this.#noticeTimer);
  }

  #compact(): boolean {
    return this.compact || this.viewportCompact;
  }

  #source(): ShellDataSource {
    if (this.dataSource !== undefined) return this.dataSource;
    this.#fallback ??= createShellDataSource({
      currentApp: this.currentApp,
      allowLocalhost: this.allowLocalhost,
    });
    return this.#fallback;
  }

  #view(): ShellView {
    const state = this.dataSource === undefined ? EMPTY_STATE : this.state;
    return buildShellView(
      this.currentApp,
      state,
      viewOverrides(state, {
        context: this.context,
        unreadCount: this.unreadCount,
        status: this.status,
        searchUrl: this.searchUrl,
        links: this.links,
        theme: this.theme,
        localTheme: this.localTheme,
        problem: this.problem ?? this.reported,
        allowLocalhost: this.allowLocalhost,
      }),
    );
  }

  protected override willUpdate(changed: PropertyValues): void {
    if (!changed.has("dataSource")) return;
    this.#unsubscribe?.();
    this.#unsubscribe = null;
    const source = this.dataSource;
    if (source === undefined) return;
    this.state = source.getState();
    this.#unsubscribe = source.subscribe((state) => {
      this.state = state;
    });
    void source.loadContext();
  }

  protected override updated(): void {
    const view = this.#view();
    publishShell({ currentApp: this.currentApp, context: view.context });
    applyTheme(view.theme);
    if (view.context !== null) applyReducedMotion(view.context.preferences.reduced_motion);
    this.#announceState();
    this.#bindSwitcherDismiss();
  }

  #announceState(): void {
    const { state } = this;
    if (state.sessionExpired === null) this.#lastExpired = null;
    else if (this.#lastExpired !== state.sessionExpired) {
      this.#lastExpired = state.sessionExpired;
      this.emit(SHELL_EVENT.sessionExpired, { source: state.sessionExpired });
    }
    const failing =
      (state.status === "error" || state.status === "offline") && state.sessionExpired === null;
    if (!failing) this.#lastFailure = null;
    else if (this.#lastFailure !== state.status) {
      this.#lastFailure = state.status;
      this.emit(SHELL_EVENT.shellError, { source: "context", problem: state.problem });
    }
  }

  #dismissSwitcher: (() => void) | null = null;

  #bindSwitcherDismiss(): void {
    this.#dismissSwitcher?.();
    this.#dismissSwitcher = null;
    const container = this.querySelector<HTMLElement>(".nx-shell__switcher");
    if (!this.switcherOpen || container === null) return;
    this.#dismissSwitcher = listenDismiss(container, () => {
      this.#closeSwitcher(true);
    });
    container.querySelector<HTMLElement>(".nx-shell__panel a, .nx-shell__panel button")?.focus();
  }

  #closeSwitcher(restoreFocus: boolean): void {
    this.switcherOpen = false;
    if (restoreFocus) {
      void this.updateComplete.then(() => {
        this.querySelector<HTMLElement>(".nx-shell__switcher > button")?.focus();
      });
    }
  }

  /** Otwarcie pola w układzie wąskim przenosi fokus do pola, zamknięcie wraca na przycisk. */
  #setSearchOpen(open: boolean): void {
    this.searchOpen = open;
    void this.updateComplete.then(() => {
      const target = open ? ".nx-shell__search-input" : "[data-search-toggle]";
      this.querySelector<HTMLElement>(target)?.focus();
    });
  }

  #notify(text: string): void {
    this.notice = text;
    clearTimeout(this.#noticeTimer);
    this.#noticeTimer = setTimeout(() => {
      this.notice = "";
    }, NOTICE_MS);
  }

  #onAction(action: AccountAction, view: ShellView): void {
    if (!this.emit(SHELL_EVENT.accountAction, { action })) return;
    if (action !== "logout") {
      const url = safeNavigationUrl(view.links[action]);
      if (url !== null) navigate(url);
      return;
    }
    void this.#source()
      .logout()
      .then((result) => {
        if (result.ok) navigate(result.redirectUrl);
        else
          this.#notify(
            result.reason === "offline" ? pl.account.logoutOffline : pl.account.logoutFailed,
          );
      });
  }

  #onTheme(theme: ThemePreference): void {
    this.emit(SHELL_EVENT.themeChange, { theme });
    this.localTheme = theme;
    applyTheme(theme);
    broadcastTheme(theme);
    void this.#source()
      .savePreferences({ theme })
      .then((saved) => {
        if (!saved.ok && saved.reason !== "expired") this.#notify(pl.account.themeSaveFailed);
      });
  }

  #activateApp(app: { id: string; url: string }, event: MouseEvent, view: ShellView): void {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.button !== 0) return;
    event.preventDefault();
    this.#closeSwitcher(false);
    if (this.emit(SHELL_EVENT.appSwitch, { from: view.currentApp, to: app.id, url: app.url })) {
      navigate(app.url);
    }
  }

  #openAgent(view: ShellView): void {
    const agent = view.context?.apps.find((app) => app.id === "agent");
    const from = `shell:${view.currentApp}`;
    if (
      this.emit(SHELL_EVENT.agentOpen, { extensionId: "shell.bar.agent", from }) &&
      agent !== undefined
    ) {
      navigate(`${agent.url}?from=${encodeURIComponent(from)}`);
    }
  }

  /** Obiekt zawiera stan i wywołania zwrotne dla szablonu paska. */
  #ui(view: ShellView): ShellUi {
    return {
      view,
      compact: this.#compact(),
      searchOpen: this.searchOpen,
      switcherOpen: this.switcherOpen,
      notice: this.notice,
      mainId: this.mainId,
      ids: this.#ids,
      iconUrl: this.appIconUrl,
      actionNodes: this.slotted("actions"),
      agentNodes: this.hasSlotted("agent") ? this.slotted("agent") : [],
      onKeydown: (event) => {
        const panel = this.querySelector<HTMLElement>(".nx-shell__switcher");
        if (this.switcherOpen && panel !== null) trapTab(event, panel);
      },
      onToggleSwitcher: () => {
        this.switcherOpen = !this.switcherOpen;
      },
      onActivateApp: (app, event) => {
        this.#activateApp(app, event, view);
      },
      onRetry: () => {
        void this.#source().loadContext();
      },
      onSearchOpenChange: (open) => {
        this.#setSearchOpen(open);
      },
      onSearch: (query) => {
        if (!this.emit(SHELL_EVENT.searchSubmit, { query })) return;
        const target = searchTarget(view.searchUrl, query);
        if (target !== null) navigate(target);
      },
      onNotifications: () => {
        if (!this.emit(SHELL_EVENT.notificationsOpen, {})) return;
        const url = safeNavigationUrl(view.links.notifications);
        if (url !== null) navigate(url);
      },
      onAgent: () => {
        this.#openAgent(view);
      },
      onAccountAction: (action) => {
        this.#onAction(action, view);
      },
      onTheme: (theme) => {
        this.#onTheme(theme);
      },
    };
  }

  override render(): TemplateResult {
    return renderShell(this.#ui(this.#view()));
  }
}

define("nexus-shell", NexusShellElement);

declare global {
  interface HTMLElementTagNameMap {
    "nexus-shell": NexusShellElement;
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
