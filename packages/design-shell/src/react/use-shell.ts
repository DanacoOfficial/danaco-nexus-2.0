// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/react/use-shell.ts
// Responsibility:   Implements use-shell.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  buildShellView,
  createShellDataSource,
  dispatchShellEvent,
  isBannerProblem,
  PROBLEM_EVENT,
  publishShell,
  SHELL_EVENT,
  viewOverrides,
  type ProblemDetails,
  type ShellDataSource,
  type ShellEventDetails,
  type ShellEventName,
  type ShellState,
  type ShellView,
  type ThemePreference,
} from "../core/index.ts";
import { navigate } from "../core/dom.ts";
import {
  applyReducedMotion,
  applyTheme,
  broadcastTheme,
  watchSystemTheme,
  watchThemeBroadcast,
} from "../theme/index.ts";
import type { NexusShellProps } from "./props.ts";

const HANDLER_NAMES: Readonly<Record<ShellEventName, keyof NexusShellProps | null>> = {
  "nexus-app-switch": "onAppSwitch",
  "nexus-search-submit": "onSearchSubmit",
  "nexus-notifications-open": "onNotificationsOpen",
  "nexus-account-action": "onAccountAction",
  "nexus-theme-change": "onThemeChange",
  "nexus-premium-upgrade": "onPremiumUpgrade",
  "nexus-premium-dismiss": "onPremiumDismiss",
  "nexus-agent-open": "onAgentOpen",
  "nexus-extension-invoke": null,
  "nexus-session-expired": "onSessionExpired",
  "nexus-shell-error": "onShellError",
};

const STATIC_STATE: ShellState = {
  status: "loading",
  context: null,
  cached: null,
  problem: null,
  sessionExpired: null,
  fetchedAt: null,
};

export type Emit = <Name extends ShellEventName>(
  name: Name,
  detail: ShellEventDetails[Name],
  cancelable?: boolean,
) => boolean;

export interface ShellController {
  view: ShellView;
  dataSource: ShellDataSource;
  root: React.RefObject<HTMLElement | null>;
  /** Wysyła zdarzenie i wywołuje funkcję zwrotną; zwraca `true`, gdy zachowanie domyślne ma się wykonać. */
  emit: Emit;
  applyThemeChoice: (theme: ThemePreference) => Promise<boolean>;
  navigateTo: (url: string) => void;
}

function useDataSourceState(source: ShellDataSource | undefined): ShellState {
  const [state, setState] = useState<ShellState>(() => source?.getState() ?? STATIC_STATE);
  useEffect(() => {
    if (source === undefined) return;
    setState(source.getState());
    const stop = source.subscribe(setState);
    void source.loadContext();
    return stop;
  }, [source]);
  return source === undefined ? STATIC_STATE : state;
}

function useReportedProblem(prop: ProblemDetails | null | undefined): ProblemDetails | null {
  const [reported, setReported] = useState<ProblemDetails | null>(null);
  useEffect(() => {
    const listener = (event: Event): void => {
      const problem = (event as CustomEvent<ProblemDetails>).detail;
      if (isBannerProblem(problem)) setReported(problem);
    };
    window.addEventListener(PROBLEM_EVENT, listener);
    return () => {
      window.removeEventListener(PROBLEM_EVENT, listener);
    };
  }, []);
  return prop ?? reported;
}

function useEmit(props: NexusShellProps, root: React.RefObject<HTMLElement | null>): Emit {
  const propsRef = useRef(props);
  propsRef.current = props;
  return useCallback(
    (name, detail, cancelable = true) => {
      const event = dispatchShellEvent(root.current ?? document, name, detail, cancelable);
      const handlerName = HANDLER_NAMES[name];
      const handler =
        handlerName === null
          ? undefined
          : (propsRef.current[handlerName] as ((d: unknown, e: Event) => void) | undefined);
      handler?.(detail, event);
      return !event.defaultPrevented;
    },
    [root],
  );
}

function useThemeSync(
  view: ShellView,
  localTheme: ThemePreference | null,
  setLocal: (theme: ThemePreference) => void,
): void {
  useEffect(() => {
    applyTheme(view.theme);
    if (view.context !== null) applyReducedMotion(view.context.preferences.reduced_motion);
  }, [view.theme, view.context]);
  useEffect(() => watchSystemTheme(() => localTheme ?? view.theme), [localTheme, view.theme]);
  useEffect(
    () =>
      watchThemeBroadcast((theme) => {
        setLocal(theme);
        applyTheme(theme);
      }),
    [setLocal],
  );
}

/** Zgłasza `nexus-session-expired` i `nexus-shell-error` raz na zmianę stanu źródła danych. */
function useStateEvents(state: ShellState, emit: Emit): void {
  const announced = useRef<string | null>(null);
  useEffect(() => {
    if (state.sessionExpired === null) announced.current = null;
    else if (announced.current !== state.sessionExpired) {
      announced.current = state.sessionExpired;
      emit(SHELL_EVENT.sessionExpired, { source: state.sessionExpired }, false);
    }
  }, [state.sessionExpired, emit]);
  const lastStatus = useRef<string | null>(null);
  useEffect(() => {
    const failing = state.status === "error" || state.status === "offline";
    if (!failing || state.sessionExpired !== null) lastStatus.current = null;
    else if (lastStatus.current !== state.status) {
      lastStatus.current = state.status;
      emit(SHELL_EVENT.shellError, { source: "context", problem: state.problem }, false);
    }
  }, [state.status, state.problem, state.sessionExpired, emit]);
}

/** Hook zawiera wspólną logikę paska React: dane, widok, motyw, zdarzenia. */
export function useShell(props: NexusShellProps): ShellController {
  const { currentApp } = props;
  const allowLocalhost = props.allowLocalhost === true;
  const dataSource = useMemo(
    () => props.dataSource ?? createShellDataSource({ currentApp, allowLocalhost }),
    [props.dataSource, currentApp, allowLocalhost],
  );
  const state = useDataSourceState(props.dataSource);
  const [localTheme, setLocalTheme] = useState<ThemePreference | null>(null);
  const problem = useReportedProblem(props.problem);
  const root = useRef<HTMLElement | null>(null);
  const emit = useEmit(props, root);

  const view = useMemo(
    () =>
      buildShellView(
        currentApp,
        state,
        viewOverrides(state, { ...props, localTheme, problem, allowLocalhost }),
      ),
    [currentApp, state, props, localTheme, problem, allowLocalhost],
  );

  useEffect(() => {
    publishShell({ currentApp, context: view.context });
  }, [currentApp, view.context]);
  useThemeSync(view, localTheme, setLocalTheme);
  useStateEvents(state, emit);

  const applyThemeChoice = useCallback(
    async (theme: ThemePreference): Promise<boolean> => {
      setLocalTheme(theme);
      applyTheme(theme);
      broadcastTheme(theme);
      const result = await dataSource.savePreferences({ theme });
      return result.ok || result.reason === "expired";
    },
    [dataSource],
  );

  return { view, dataSource, root, emit, applyThemeChoice, navigateTo: navigate };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
