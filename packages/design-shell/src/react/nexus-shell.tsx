// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/react/nexus-shell.tsx
// Responsibility:   Implements nexus-shell.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useEffect, useState } from "react";
import { IconAgent } from "@nexus/design-icons/react";
import {
  defaultAppIconUrl,
  focusMain,
  isBannerProblem,
  isCompactViewport,
  pl,
  SHELL_EVENT,
  watchCompact,
} from "../core/index.ts";
import { AccountMenu, NotificationsButton } from "./account.tsx";
import { PlanLimitBanner, PremiumRequiredBanner } from "./banners.tsx";
import type { NexusShellProps } from "./props.ts";
import { ShellSearch } from "./search.tsx";
import { useAccountActions, useBarActions, useNotice } from "./shell-actions.ts";
import { AppSwitcher } from "./switcher.tsx";
import { useShell, type ShellController } from "./use-shell.ts";

function useCompact(forced: boolean | undefined): boolean {
  const [compact, setCompact] = useState(isCompactViewport);
  useEffect(() => watchCompact(setCompact), []);
  return forced ?? compact;
}

type BarActions = ReturnType<typeof useBarActions>;

function Banners({ shell, actions }: { shell: ShellController; actions: BarActions }) {
  const { view } = shell;
  if (view.problem === null || !isBannerProblem(view.problem)) return null;
  const shared = {
    problem: view.problem,
    context: view.context,
    onUpgrade: actions.upgrade,
    onDismiss: actions.dismiss,
  };
  return (
    <>
      <PremiumRequiredBanner {...shared} />
      <PlanLimitBanner {...shared} />
    </>
  );
}

interface ClusterProps {
  props: NexusShellProps;
  shell: ShellController;
  actions: BarActions;
  account: ReturnType<typeof useAccountActions>;
}

/** Komponent renderuje prawą stronę paska: działania aplikacji, Agenta, powiadomienia i konto. */
function BarCluster({ props, shell, actions, account }: ClusterProps) {
  const { view } = shell;
  const agent = (
    <button
      type="button"
      className="nx-shell__button nx-shell__agent nx-focusable"
      data-point="shell.bar.agent"
      aria-label={pl.shell.agent}
      onClick={actions.openAgent}
    >
      <IconAgent size={22} />
    </button>
  );
  return (
    <div className="nx-shell__actions">
      {props.actions}
      {view.agentVisible ? (props.agentSlot ?? agent) : null}
      <NotificationsButton
        count={view.unreadCount}
        offline={view.offline}
        onOpen={actions.openNotifications}
      />
      <AccountMenu view={view} onAction={account.onAction} onTheme={account.onTheme} />
    </div>
  );
}

function SkipLink({ mainId }: { mainId: string }) {
  return (
    <a
      className="nx-shell__skip nx-focusable"
      href={`#${mainId}`}
      onClick={(event) => {
        event.preventDefault();
        focusMain(document, mainId);
      }}
    >
      {pl.shell.skipToContent}
    </a>
  );
}

function Brand({
  name,
  icon,
  iconUrl,
}: {
  name: string;
  icon: string | null;
  iconUrl: (icon: string) => string;
}) {
  return (
    <span className="nx-shell__brand">
      {icon === null ? null : (
        <img className="nx-shell__brand-mark" src={iconUrl(icon)} alt="" width={24} height={24} />
      )}
      <span className="nx-shell__brand-name">{name}</span>
    </span>
  );
}

/** Pasek górny Nexusa (React): kontrakt `design.md` (rozdział „Powłoka nawigacji — kontrakt”). */
export function NexusShell(props: NexusShellProps) {
  const shell = useShell(props);
  const { view, emit, navigateTo } = shell;
  const compact = useCompact(props.compact);
  const [searchOpen, setSearchOpen] = useState(false);
  const [notice, notify] = useNotice();
  const account = useAccountActions(shell, notify);
  const actions = useBarActions(shell);
  const mainId = props.mainId ?? "content";
  const iconUrl = props.appIconUrl ?? defaultAppIconUrl;

  return (
    <header
      ref={shell.root}
      className="nx-shell"
      aria-label={pl.shell.barLabel}
      data-status={view.status}
      data-app={view.currentApp}
      data-compact={compact}
      data-search-open={searchOpen}
    >
      <SkipLink mainId={mainId} />
      <div className="nx-shell__bar">
        <AppSwitcher
          view={view}
          iconUrl={iconUrl}
          navigateTo={navigateTo}
          onRetry={() => void shell.dataSource.loadContext()}
          onSwitch={(app) =>
            emit(SHELL_EVENT.appSwitch, { from: view.currentApp, to: app.id, url: app.url })
          }
        />
        <Brand name={view.productName} icon={view.currentIcon} iconUrl={iconUrl} />
        <ShellSearch
          offline={view.offline}
          compact={compact}
          shortcut={props.searchShortcut ?? "/"}
          open={searchOpen}
          onOpenChange={setSearchOpen}
          onSubmit={actions.submitSearch}
        />
        <BarCluster props={props} shell={shell} actions={actions} account={account} />
        <div className="nx-shell__notice" role="status">
          {notice}
        </div>
      </div>
      <Banners shell={shell} actions={actions} />
    </header>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
