// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/react/shell-actions.ts
// Responsibility:   Implements shell-actions.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useCallback, useEffect, useState } from "react";
import {
  pl,
  safeNavigationUrl,
  searchTarget,
  SHELL_EVENT,
  type AccountAction,
  type BannerProps,
  type ThemePreference,
} from "../core/index.ts";
import type { ShellController } from "./use-shell.ts";

const NOTICE_MS = 6000;

/** Krótki komunikat w pasku (`role="status"`), który sam znika. */
export function useNotice(): [string, (text: string) => void] {
  const [notice, setNotice] = useState("");
  useEffect(() => {
    if (notice === "") return;
    const timer = setTimeout(() => {
      setNotice("");
    }, NOTICE_MS);
    return () => {
      clearTimeout(timer);
    };
  }, [notice]);
  return [notice, setNotice];
}

/** Menu konta: pozycje przechodzą pod adresy z kontekstu, wylogowanie i motyw idą przez źródło danych. */
export function useAccountActions(shell: ShellController, notify: (text: string) => void) {
  const { view, emit, dataSource, navigateTo } = shell;
  const onAction = useCallback(
    (action: AccountAction): void => {
      if (!emit(SHELL_EVENT.accountAction, { action })) return;
      if (action !== "logout") {
        const url = safeNavigationUrl(view.links[action]);
        if (url !== null) navigateTo(url);
        return;
      }
      void dataSource.logout().then((result) => {
        if (result.ok) navigateTo(result.redirectUrl);
        else
          notify(result.reason === "offline" ? pl.account.logoutOffline : pl.account.logoutFailed);
      });
    },
    [emit, dataSource, navigateTo, notify, view.links],
  );
  const onTheme = useCallback(
    (theme: ThemePreference): void => {
      emit(SHELL_EVENT.themeChange, { theme }, false);
      void shell.applyThemeChoice(theme).then((saved) => {
        if (!saved) notify(pl.account.themeSaveFailed);
      });
    },
    [emit, shell, notify],
  );
  return { onAction, onTheme };
}

/** Hook zwraca pozostałe działania paska: wyszukiwanie, powiadomienia, Agenta, banery planu. */
export function useBarActions(shell: ShellController) {
  const { view, emit, navigateTo } = shell;
  const submitSearch = (query: string): void => {
    if (!emit(SHELL_EVENT.searchSubmit, { query })) return;
    const target = searchTarget(view.searchUrl, query);
    if (target !== null) navigateTo(target);
  };
  const openNotifications = (): void => {
    if (!emit(SHELL_EVENT.notificationsOpen, {})) return;
    const url = safeNavigationUrl(view.links.notifications);
    if (url !== null) navigateTo(url);
  };
  const openAgent = (): void => {
    const agent = view.context?.apps.find((app) => app.id === "agent");
    const from = `shell:${view.currentApp}`;
    const allowed = emit(SHELL_EVENT.agentOpen, { extensionId: "shell.bar.agent", from });
    if (allowed && agent !== undefined) navigateTo(`${agent.url}?from=${encodeURIComponent(from)}`);
  };
  const upgrade = (banner: BannerProps): void => {
    const { problemType, reason, service, actionUrl } = banner;
    if (
      emit(SHELL_EVENT.premiumUpgrade, { problemType, reason, service, url: actionUrl }) &&
      actionUrl !== null
    ) {
      navigateTo(actionUrl);
    }
  };
  const dismiss = (banner: BannerProps): void => {
    const { problemType, reason, service } = banner;
    emit(SHELL_EVENT.premiumDismiss, { problemType, reason, service }, false);
  };
  return { submitSearch, openNotifications, openAgent, upgrade, dismiss };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
