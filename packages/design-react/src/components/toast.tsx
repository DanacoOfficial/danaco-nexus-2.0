// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/toast.tsx
// Responsibility:   Implements toast.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import {
  IconClose,
  IconStatusError,
  IconStatusInfo,
  IconStatusSuccess,
  IconStatusWarning,
} from "@nexus/design-icons/react";
import { tokenMs } from "../types.ts";
import { Button, IconButton } from "./button.tsx";
import { Progress, Spinner } from "./progress.tsx";

export type ToastVariant = "success" | "error" | "warning" | "info" | "progress" | "undo";

export interface ToastAction {
  label: string;
  onSelect: () => void;
}

export interface ToastOptions {
  id?: string;
  variant: ToastVariant;
  title: string;
  description?: string;
  progress?: { value?: number; label?: string };
  actions?: readonly ToastAction[];
  /** `null` zostawia dymek do ręcznego zamknięcia; brak wartości bierze czas z tokenu wariantu. */
  durationMs?: number | null;
}

export interface ToastData extends ToastOptions {
  id: string;
}

export interface ToastApi {
  show: (options: ToastOptions) => string;
  update: (id: string, options: Partial<ToastOptions>) => void;
  dismiss: (id: string) => void;
}

const ToastContext = createContext<ToastApi | null>(null);

/** Token czasu widoczności wariantu; `null` oznacza dymek do ręcznego zamknięcia. */
const DURATION_TOKEN: Record<ToastVariant, string | null> = {
  success: "--nx-delay-toast",
  error: null,
  warning: "--nx-delay-toast-long",
  info: "--nx-delay-toast",
  progress: null,
  undo: "--nx-delay-toast-long",
};

const ICON: Record<ToastVariant, ReactNode> = {
  success: <IconStatusSuccess size={20} />,
  error: <IconStatusError size={20} />,
  warning: <IconStatusWarning size={20} />,
  info: <IconStatusInfo size={20} />,
  progress: <Spinner size="md" tone="ai" />,
  undo: <IconStatusInfo size={20} />,
};

export function useToast(): ToastApi {
  const api = useContext(ToastContext);
  if (!api) throw new Error("useToast wymaga ToastProvider w drzewie aplikacji.");
  return api;
}

interface PauseHandlers {
  onPointerEnter: () => void;
  onPointerLeave: () => void;
  onFocusCapture: () => void;
  onBlurCapture: () => void;
}

/** Odliczanie do zamknięcia dymku; wskazanie kursorem i fokus je wstrzymują. */
function useAutoDismiss(toast: ToastData, onDismiss: (id: string) => void): PauseHandlers {
  const [paused, setPaused] = useState(false);
  const token = DURATION_TOKEN[toast.variant];
  const duration =
    toast.durationMs === undefined ? (token ? tokenMs(token) : null) : toast.durationMs;

  useEffect(() => {
    if (paused || duration === null) return;
    const timer = setTimeout(() => {
      onDismiss(toast.id);
    }, duration);
    return () => {
      clearTimeout(timer);
    };
  }, [duration, onDismiss, paused, toast.id]);

  const pause = () => {
    setPaused(true);
  };
  const resume = () => {
    setPaused(false);
  };
  return {
    onPointerEnter: pause,
    onPointerLeave: resume,
    onFocusCapture: pause,
    onBlurCapture: resume,
  };
}

function ToastBody({ toast }: { toast: ToastData }) {
  return (
    <div className="nx-toast__body">
      <p className="nx-toast__title">{toast.title}</p>
      {toast.description ? <p className="nx-toast__description">{toast.description}</p> : null}
      {toast.variant === "progress" ? (
        <Progress value={toast.progress?.value} tone="ai" valueText={toast.progress?.label} />
      ) : null}
      {toast.actions?.length ? (
        <div className="nx-toast__actions">
          {toast.actions.map((action) => (
            <Button key={action.label} variant="ghost" size="sm" onClick={action.onSelect}>
              {action.label}
            </Button>
          ))}
        </div>
      ) : null}
    </div>
  );
}

function ToastItem({ toast, onDismiss }: { toast: ToastData; onDismiss: (id: string) => void }) {
  const pause = useAutoDismiss(toast, onDismiss);
  const isError = toast.variant === "error";
  return (
    <div
      className="nx-toast"
      data-variant={toast.variant}
      role={isError ? "alert" : "status"}
      aria-live={isError ? "assertive" : "polite"}
      onKeyDown={(event) => {
        if (event.key === "Escape") onDismiss(toast.id);
      }}
      {...pause}
    >
      <span className="nx-toast__icon">{ICON[toast.variant]}</span>
      <ToastBody toast={toast} />
      <IconButton
        icon={<IconClose size={16} />}
        label="Zamknij powiadomienie"
        size="sm"
        hideTooltip
        onClick={() => {
          onDismiss(toast.id);
        }}
      />
    </div>
  );
}

export interface ToastRegionProps {
  toasts: readonly ToastData[];
  onDismiss: (id: string) => void;
}

/** Region powiadomień; istnieje w drzewie przed pierwszym dymkiem, więc czytniki ekranu go znają. */
export function ToastRegion({ toasts, onDismiss }: ToastRegionProps) {
  return (
    <div role="region" aria-label="Powiadomienia" className="nx-toast-region">
      {toasts.map((toast) => (
        <ToastItem key={toast.id} toast={toast} onDismiss={onDismiss} />
      ))}
    </div>
  );
}

export interface ToastProviderProps {
  children: ReactNode;
  /** Ile dymków widać naraz; starsze są usuwane. */
  max?: number;
}

export function ToastProvider({ children, max = 3 }: ToastProviderProps) {
  const [toasts, setToasts] = useState<ToastData[]>([]);
  const counter = useRef(0);

  const dismiss = useCallback((id: string) => {
    setToasts((list) => list.filter((toast) => toast.id !== id));
  }, []);

  const api = useMemo<ToastApi>(
    () => ({
      show: (options) => {
        counter.current += 1;
        const id = options.id ?? `toast-${String(counter.current)}`;
        setToasts((list) =>
          [...list.filter((toast) => toast.id !== id), { ...options, id }].slice(-max),
        );
        return id;
      },
      update: (id, options) => {
        setToasts((list) =>
          list.map((toast) => (toast.id === id ? { ...toast, ...options } : toast)),
        );
      },
      dismiss,
    }),
    [dismiss, max],
  );

  return (
    <ToastContext.Provider value={api}>
      {children}
      <ToastRegion toasts={toasts} onDismiss={dismiss} />
    </ToastContext.Provider>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
