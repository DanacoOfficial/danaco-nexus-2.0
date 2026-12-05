// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/react/switcher.tsx
// Responsibility:   Implements switcher.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useCallback, useEffect, useId, useRef, useState } from "react";
import { Button } from "@nexus/design-react";
import { IconAiSparkle, IconGrid } from "@nexus/design-icons/react";
import {
  defaultAppIconUrl,
  listenDismiss,
  pl,
  trapTab,
  type ShellApp,
  type ShellView,
} from "../core/index.ts";

export interface SwitcherProps {
  view: ShellView;
  iconUrl?: ((icon: string) => string) | undefined;
  onSwitch: (app: { id: string; url: string }) => boolean;
  onRetry: () => void;
  navigateTo: (url: string) => void;
}

interface AppLinkProps {
  app: ShellApp;
  current: boolean;
  iconUrl: (icon: string) => string;
  onActivate: (app: { id: string; url: string }, event: React.MouseEvent) => void;
}

function AppLink({ app, current, iconUrl, onActivate }: AppLinkProps) {
  const content = (
    <>
      <img className="nx-shell__app-icon" src={iconUrl(app.icon)} alt="" width={32} height={32} />
      <span>
        <span className="nx-shell__app-name">{app.product_name}</span>
        <span className="nx-shell__app-summary">
          {app.state === "maintenance"
            ? (app.maintenance_message ?? pl.shell.maintenance)
            : app.summary}
        </span>
      </span>
    </>
  );
  if (app.state === "maintenance") {
    return (
      <span className="nx-shell__app" aria-disabled="true">
        {content}
      </span>
    );
  }
  return (
    <a
      className="nx-shell__app nx-focusable"
      href={app.url}
      aria-current={current ? "page" : undefined}
      onClick={(event) => {
        onActivate(app, event);
      }}
    >
      {content}
    </a>
  );
}

function PremiumEntry({
  url,
  onActivate,
}: {
  url: string;
  onActivate: (event: React.MouseEvent) => void;
}) {
  return (
    <a className="nx-shell__app nx-focusable" href={url} onClick={onActivate}>
      <span className="nx-shell__app-icon" aria-hidden="true">
        <IconAiSparkle size={32} />
      </span>
      <span>
        <span className="nx-shell__app-name">{pl.shell.premiumEntry}</span>
        <span className="nx-shell__app-summary">{pl.shell.premiumEntryHint}</span>
      </span>
    </a>
  );
}

interface Activate {
  (app: { id: string; url: string }, event: React.MouseEvent): void;
}

function AppList({
  apps,
  view,
  iconUrl,
  onActivate,
}: {
  apps: readonly ShellApp[];
  view: ShellView;
  iconUrl: (icon: string) => string;
  onActivate: Activate;
}) {
  return (
    <>
      {apps.map((app) => (
        <li key={app.id}>
          <AppLink
            app={app}
            current={app.id === view.currentApp}
            iconUrl={iconUrl}
            onActivate={onActivate}
          />
        </li>
      ))}
    </>
  );
}

interface PanelProps {
  id: string;
  view: ShellView;
  iconUrl: (icon: string) => string;
  onActivate: Activate;
  onRetry: () => void;
}

function SwitcherPanel({ id, view, iconUrl, onActivate, onRetry }: PanelProps) {
  const premiumUrl = view.links.premium;
  const showPremiumEntry = view.premiumEntry && premiumUrl !== undefined;
  return (
    <div id={id} className="nx-shell__panel" role="dialog" aria-label={pl.shell.switcherTitle}>
      {view.listFailed ? (
        <div className="nx-shell__problem">
          <p>{pl.shell.mainLoadError}</p>
          <Button size="sm" onClick={onRetry}>
            {pl.shell.retry}
          </Button>
        </div>
      ) : null}
      {view.ownApps.length > 0 ? (
        <>
          <h2 className="nx-shell__section-title">{pl.shell.switcherOwn}</h2>
          <ul className="nx-shell__list">
            <AppList apps={view.ownApps} view={view} iconUrl={iconUrl} onActivate={onActivate} />
          </ul>
        </>
      ) : null}
      {view.premiumApps.length > 0 || showPremiumEntry ? (
        <>
          <h2 className="nx-shell__section-title">{pl.shell.switcherPremium}</h2>
          <ul className="nx-shell__list">
            <AppList
              apps={view.premiumApps}
              view={view}
              iconUrl={iconUrl}
              onActivate={onActivate}
            />
            {showPremiumEntry ? (
              <li>
                <PremiumEntry
                  url={premiumUrl}
                  onActivate={(event) => {
                    onActivate({ id: "premium", url: premiumUrl }, event);
                  }}
                />
              </li>
            ) : null}
          </ul>
        </>
      ) : null}
    </div>
  );
}

interface ButtonProps {
  open: boolean;
  loading: boolean;
  panelId: string;
  hintId: string;
  buttonRef: React.RefObject<HTMLButtonElement | null>;
  onToggle: () => void;
}

function SwitcherButton({ open, loading, panelId, hintId, buttonRef, onToggle }: ButtonProps) {
  return (
    <>
      <button
        ref={buttonRef}
        type="button"
        className="nx-shell__button nx-focusable"
        aria-haspopup="dialog"
        aria-expanded={open}
        aria-controls={open ? panelId : undefined}
        aria-disabled={loading || undefined}
        aria-describedby={loading ? hintId : undefined}
        aria-label={pl.shell.switcherButton}
        onClick={() => {
          if (!loading) onToggle();
        }}
      >
        <IconGrid size={22} />
      </button>
      {loading ? (
        <span id={hintId} className="nx-visually-hidden">
          {pl.shell.switcherLoading}
        </span>
      ) : null}
    </>
  );
}

/** Zamykanie okna po Esc i kliknięciu poza nim; po zamknięciu fokus wraca na przycisk. */
function useSwitcherWindow(open: boolean, close: () => void) {
  const root = useRef<HTMLDivElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    const container = root.current;
    if (!open || container === null) return;
    container.querySelector<HTMLElement>(".nx-shell__panel a, .nx-shell__panel button")?.focus();
    return listenDismiss(container, () => {
      close();
      button.current?.focus();
    });
  }, [open, close]);
  return { root, button };
}

/** Komponent renderuje przełącznik aplikacji: przycisk z oknem `dialog` i sekcje „Twoje aplikacje” i „Nexus Premium”. */
export function AppSwitcher({
  view,
  iconUrl = defaultAppIconUrl,
  onSwitch,
  onRetry,
  navigateTo,
}: SwitcherProps) {
  const [open, setOpen] = useState(false);
  const panelId = useId();
  const hintId = useId();
  const loading = view.status === "loading";
  const close = useCallback(() => {
    setOpen(false);
  }, []);
  const { root, button } = useSwitcherWindow(open, close);

  const activate: Activate = (app, event) => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.button !== 0) return;
    event.preventDefault();
    setOpen(false);
    if (onSwitch({ id: app.id, url: app.url })) navigateTo(app.url);
  };

  return (
    <div
      className="nx-shell__switcher"
      ref={root}
      onKeyDown={(event) => {
        if (open && root.current !== null) trapTab(event.nativeEvent, root.current);
      }}
    >
      <SwitcherButton
        open={open}
        loading={loading}
        panelId={panelId}
        hintId={hintId}
        buttonRef={button}
        onToggle={() => {
          setOpen((value) => !value);
        }}
      />
      {open ? (
        <SwitcherPanel
          id={panelId}
          view={view}
          iconUrl={iconUrl}
          onActivate={activate}
          onRetry={onRetry}
        />
      ) : null}
    </div>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
