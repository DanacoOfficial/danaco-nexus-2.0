// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/react/extension-slot.tsx
// Responsibility:   Implements extension-slot.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useRef, useState, useSyncExternalStore } from "react";
import {
  activeExtensions,
  appIdFromContext,
  dispatchShellEvent,
  getShellSnapshot,
  invokeExtension,
  pl,
  slotMode,
  subscribeShell,
  type ExtensionDeclaration,
  type Placement,
  type ShellContext,
  type ShellExtension,
} from "../core/index.ts";
import { ExtensionResultPanel } from "./extension-result.tsx";
import { ActiveItems, Teaser } from "./slot-items.tsx";

export interface ExtensionSlotProps {
  /** Pole zawiera `id` wpisu z `extensions/premium.json` aplikacji. */
  point: string;
  placement: Placement;
  contextType: string;
  contextId: string;
  /** Domyślnie pole przyjmuje kontekst powłoki z magazynu `@nexus/design-shell/core`. */
  context?: ShellContext | null;
  /** Wpis deklaracji; z niego pochodzi tryb `teaser` albo brak węzła. */
  declaration?: ExtensionDeclaration;
  /** Pole zawiera tekst zaślepki w trybie `teaser`. */
  teaserLabel?: string;
  /** Poziom nagłówka karty i panelu wyniku (`aria-level`); domyślnie 2, bo strona ma już nagłówek 1. */
  headingLevel?: number;
}

function useSnapshot() {
  return useSyncExternalStore(subscribeShell, getShellSnapshot, getShellSnapshot);
}

interface Invocation {
  host: React.RefObject<HTMLDivElement | null>;
  eventsUrl: string | null | undefined;
  run: (entry: ShellExtension) => void;
  clear: () => void;
}

/** Hook wykonuje działanie: zgłasza zdarzenie `nexus-extension-invoke`, potem wysyła jedno żądanie do usługi i
/** pokazuje panel wyniku. */
function useInvocation(
  props: ExtensionSlotProps,
  context: ShellContext | null,
  app: string | null,
): Invocation {
  const host = useRef<HTMLDivElement>(null);
  const [eventsUrl, setEventsUrl] = useState<string | null | undefined>(undefined);
  const run = (entry: ShellExtension): void => {
    if (context === null || app === null) return;
    const resource = { app, type: props.contextType, id: props.contextId };
    const detail = { extensionId: entry.id, point: props.point, context: resource };
    if (
      dispatchShellEvent(host.current ?? document, "nexus-extension-invoke", detail)
        .defaultPrevented
    )
      return;
    void invokeExtension({ entry, context, resource }).then((result) => {
      if (result.kind === "accepted") setEventsUrl(result.eventsUrl);
      else if (result.kind === "error") setEventsUrl(null);
    });
  };
  return {
    host,
    eventsUrl,
    run,
    clear: () => {
      setEventsUrl(undefined);
    },
  };
}

/**
 * Komponent jest punktem rozszerzenia Premium: dla konta z usługą bywa aktywny, w innym razie jest zaślepką
 * (`teaser`) albo nie tworzy węzła w drzewie (`hidden`). W Free nic nie trafia do DOM ani nie wywołuje usług Premium.
 */
export function ExtensionSlot(props: ExtensionSlotProps) {
  const { point, placement, declaration, teaserLabel, headingLevel = 2 } = props;
  const snapshot = useSnapshot();
  const resolved = props.context ?? snapshot.context;
  const app = snapshot.currentApp ?? appIdFromContext(resolved);
  const invocation = useInvocation(props, resolved, app);
  const mode = slotMode(point, resolved, declaration);
  if (mode === "hidden") return null;

  return (
    <>
      <div
        ref={invocation.host}
        className="nx-extension-slot"
        data-point={point}
        data-placement={placement}
        data-mode={mode}
      >
        {mode === "teaser" && declaration !== undefined ? (
          <Teaser
            declaration={declaration}
            label={teaserLabel ?? pl.extension.premiumBadge}
            context={resolved}
            app={app}
          />
        ) : (
          <ActiveItems
            placement={placement}
            entries={activeExtensions(point, resolved)}
            onRun={invocation.run}
            headingLevel={headingLevel}
          />
        )}
      </div>
      {invocation.eventsUrl === undefined ? null : (
        <ExtensionResultPanel
          eventsUrl={invocation.eventsUrl}
          headingLevel={headingLevel}
          onClose={invocation.clear}
        />
      )}
    </>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
