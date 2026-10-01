import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from 'react';

export type ToastTone = 'neutral' | 'success' | 'warning' | 'danger' | 'info';

export interface ToastMessage {
  readonly id: number;
  readonly text: string;
  readonly tone: ToastTone;
}

interface ToastApi {
  show(text: string, tone?: ToastTone): number;
  dismiss(id: number): void;
}

const ToastContext = createContext<ToastApi | null>(null);

/**
 * Obszar powiadomień (role="status", aria-live="polite"). Komunikaty znikają po `duration` ms;
 * komunikaty o błędach zostają do zamknięcia (WCAG 2.2.1).
 */
export function ToastProvider({
  duration = 5000,
  children,
}: {
  duration?: number;
  children: ReactNode;
}) {
  const [messages, setMessages] = useState<ToastMessage[]>([]);
  const nextId = useRef(0);
  const timers = useRef(new Set<ReturnType<typeof setTimeout>>());

  const dismiss = useCallback((id: number) => {
    setMessages((current) => current.filter((message) => message.id !== id));
  }, []);

  const show = useCallback(
    (text: string, tone: ToastTone = 'neutral') => {
      const id = ++nextId.current;
      setMessages((current) => [...current, { id, text, tone }]);
      if (tone !== 'danger') {
        const timer = setTimeout(() => {
          timers.current.delete(timer);
          dismiss(id);
        }, duration);
        timers.current.add(timer);
      }
      return id;
    },
    [dismiss, duration],
  );

  useEffect(() => {
    const pending = timers.current;
    return () => {
      for (const timer of pending) clearTimeout(timer);
    };
  }, []);

  const api = useMemo(() => ({ show, dismiss }), [show, dismiss]);
  return (
    <ToastContext.Provider value={api}>
      {children}
      <div className="nx-toast-region nx-control" role="status" aria-live="polite">
        {messages.map((message) => (
          <div key={message.id} className="nx-toast" data-tone={message.tone}>
            <span>{message.text}</span>
            <button
              className="nx-button"
              data-variant="ghost"
              data-size="small"
              type="button"
              onClick={() => dismiss(message.id)}
            >
              Zamknij
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast(): ToastApi {
  const api = useContext(ToastContext);
  if (api === null) throw new Error('useToast wymaga <ToastProvider> wyżej w drzewie');
  return api;
}
