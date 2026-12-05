// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/react/account.tsx
// Responsibility:   Implements account.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { Avatar, Menu } from "@nexus/design-react";
import { IconBell } from "@nexus/design-icons/react";
import {
  accountEntries,
  pl,
  unreadLabel,
  type AccountAction,
  type ShellView,
  type ThemePreference,
} from "../core/index.ts";

export interface AccountMenuProps {
  view: ShellView;
  onAction: (action: AccountAction) => void;
  onTheme: (theme: ThemePreference) => void;
}

/** Komponent renderuje przycisk konta z awatarem lub inicjałami, znacznikiem „Bez połączenia” i menu. */
export function AccountMenu({ view, onAction, onTheme }: AccountMenuProps) {
  const name = view.user?.name ?? pl.shell.account;
  return (
    <div className="nx-shell__account">
      {view.offline ? <span className="nx-shell__offline">{pl.shell.offlineBadge}</span> : null}
      <Menu
        align="end"
        label={pl.shell.account}
        items={accountEntries(view, onAction, onTheme)}
        trigger={
          <button
            type="button"
            className="nx-shell__button nx-focusable"
            aria-label={
              view.user === null ? pl.shell.account : pl.shell.accountOf.replace("{name}", name)
            }
          >
            <Avatar name={name} src={view.user?.pictureUrl ?? null} size="sm" />
          </button>
        }
      />
    </div>
  );
}

export interface NotificationsProps {
  count: number | null;
  offline: boolean;
  onOpen: () => void;
}

export function NotificationsButton({ count, offline, onOpen }: NotificationsProps) {
  const unread = unreadLabel(count);
  const label = offline
    ? pl.shell.notificationsOffline
    : unread === null
      ? pl.shell.notifications
      : pl.shell.notificationsUnread.replace("{count}", unread);
  return (
    <button
      type="button"
      className="nx-shell__button nx-focusable"
      aria-label={label}
      aria-disabled={offline || undefined}
      onClick={() => {
        if (!offline) onOpen();
      }}
    >
      <IconBell size={22} />
      {unread === null || offline ? null : (
        <span className="nx-shell__count" aria-hidden="true">
          {unread}
        </span>
      )}
    </button>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
