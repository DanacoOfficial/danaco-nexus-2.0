// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/react/slot-items.tsx
// Responsibility:   Implements slot-items.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { Button, Menu, type MenuEntry } from "@nexus/design-react";
import { Icon, iconNames } from "@nexus/design-icons/react";
import {
  navigate,
  pl,
  premiumTarget,
  sendFunnelEvent,
  type ExtensionDeclaration,
  type Placement,
  type ShellContext,
  type ShellExtension,
} from "../core/index.ts";
import { useEffect } from "react";

const MAX_TOOLBAR_ITEMS = 3;
const KNOWN_ICONS: ReadonlySet<string> = new Set(iconNames);

type Run = (entry: ShellExtension) => void;

function ActionButton({
  entry,
  variant,
  onRun,
}: {
  entry: ShellExtension;
  variant: "ghost" | "secondary";
  onRun: Run;
}) {
  return (
    <Button
      size="sm"
      variant={variant}
      iconStart={KNOWN_ICONS.has(entry.icon) ? <Icon name={entry.icon} size={18} /> : undefined}
      onClick={() => {
        onRun(entry);
      }}
    >
      {entry.label}
    </Button>
  );
}

function DashboardCardItems({
  entries,
  onRun,
  headingLevel,
}: {
  entries: ShellExtension[];
  onRun: Run;
  headingLevel: number;
}) {
  return (
    <>
      <div className="nx-extension-slot__title" role="heading" aria-level={headingLevel}>
        {pl.extension.dashboardCardTitle}
      </div>
      {entries.slice(0, MAX_TOOLBAR_ITEMS).map((entry) => (
        <ActionButton key={entry.id} entry={entry} variant="secondary" onRun={onRun} />
      ))}
    </>
  );
}

function ContextMenuItems({ entries, onRun }: { entries: ShellExtension[]; onRun: Run }) {
  return (
    <div role="group" aria-label={pl.extension.separator}>
      <span className="nx-extension-slot__separator" aria-hidden="true">
        {pl.extension.separator}
      </span>
      {entries.map((entry) => (
        <button
          key={entry.id}
          type="button"
          role="menuitem"
          className="nx-menu__item nx-focusable"
          onClick={() => {
            onRun(entry);
          }}
        >
          {entry.label}
        </button>
      ))}
    </div>
  );
}

function ButtonItems({
  placement,
  entries,
  onRun,
}: {
  placement: Placement;
  entries: ShellExtension[];
  onRun: Run;
}) {
  const toolbar = placement === "toolbar";
  const visible = toolbar ? entries.slice(0, MAX_TOOLBAR_ITEMS) : entries;
  const overflow = toolbar ? entries.slice(MAX_TOOLBAR_ITEMS) : [];
  const items: MenuEntry[] = overflow.map((entry) => ({
    id: entry.id,
    label: entry.label,
    onSelect: () => {
      onRun(entry);
    },
  }));
  return (
    <>
      {visible.map((entry) => (
        <ActionButton
          key={entry.id}
          entry={entry}
          variant={toolbar ? "ghost" : "secondary"}
          onRun={onRun}
        />
      ))}
      {overflow.length > 0 ? (
        <Menu
          label={pl.extension.more}
          items={items}
          trigger={
            <Button size="sm" variant="ghost">
              {pl.extension.more}
            </Button>
          }
        />
      ) : null}
    </>
  );
}

export interface ActiveItemsProps {
  placement: Placement;
  entries: ShellExtension[];
  onRun: Run;
  headingLevel: number;
}

/** Komponent renderuje działania aktywnego punktu w układzie zależnym od `placement`. */
export function ActiveItems({ placement, entries, onRun, headingLevel }: ActiveItemsProps) {
  if (placement === "dashboard_card") {
    return <DashboardCardItems entries={entries} onRun={onRun} headingLevel={headingLevel} />;
  }
  if (placement === "context_menu") return <ContextMenuItems entries={entries} onRun={onRun} />;
  return <ButtonItems placement={placement} entries={entries} onRun={onRun} />;
}

interface TeaserProps {
  declaration: ExtensionDeclaration;
  label: string;
  context: ShellContext | null;
  app: string | null;
}

/** Komponent jest zaślepką Free: przyciskiem z odznaką Premium; lejek `viewed` i `activated` idzie do BFF aplikacji. */
export function Teaser({ declaration, label, context, app }: TeaserProps) {
  useEffect(() => {
    if (app !== null) void sendFunnelEvent(app, declaration, "viewed");
  }, [app, declaration]);
  const activate = (): void => {
    const target = premiumTarget(context, declaration.id);
    const sent = app === null ? Promise.resolve() : sendFunnelEvent(app, declaration, "activated");
    void sent.then(() => {
      if (target !== null) navigate(target);
    });
  };
  return (
    <Button size="sm" variant="secondary" data-testid="trigger" onClick={activate}>
      <span className="nx-extension-teaser">
        {label}
        <span className="nx-badge" data-tone="ai">
          {pl.extension.premiumBadge}
        </span>
      </span>
    </Button>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
