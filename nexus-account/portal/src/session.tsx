import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import { createApi, csrfToken, memoryTokenStore, type Api } from './api.ts';

export type SessionStatus = 'restoring' | 'authenticated' | 'anonymous';

interface Session {
  readonly api: Api;
  readonly status: SessionStatus;
  signedIn(accessToken: string): void;
  signOut(): Promise<void>;
  endSession(): void;
}

const SessionContext = createContext<Session | null>(null);

/**
 * Stan logowania portalu. Po odświeżeniu strony sesję przywraca refresh token z ciasteczka
 * HttpOnly (jeśli istnieje ciasteczko CSRF — znak, że portal był zalogowany w tej przeglądarce).
 */
export function SessionProvider({ api: provided, children }: { api?: Api; children: ReactNode }) {
  const [tokens] = useState(memoryTokenStore);
  const api = useMemo(() => provided ?? createApi(tokens), [provided, tokens]);
  const [status, setStatus] = useState<SessionStatus>(() =>
    csrfToken() === undefined ? 'anonymous' : 'restoring',
  );

  useEffect(() => {
    if (status !== 'restoring') return;
    let active = true;
    void api.refresh().then((restored) => {
      if (active) setStatus(restored ? 'authenticated' : 'anonymous');
    });
    return () => {
      active = false;
    };
  }, [api, status]);

  const signedIn = useCallback(
    (accessToken: string) => {
      api.setToken(accessToken);
      setStatus('authenticated');
    },
    [api],
  );

  /** Zakończenie sesji po stronie portalu, gdy serwer już ją unieważnił (np. po usunięciu konta). */
  const endSession = useCallback(() => {
    api.setToken(undefined);
    setStatus('anonymous');
  }, [api]);

  const signOut = useCallback(async () => {
    const csrf = csrfToken();
    await api.fetch('/v1/auth/logout', {
      method: 'POST',
      headers: {
        'content-type': 'application/json',
        ...(csrf === undefined ? {} : { 'x-csrf-token': csrf }),
      },
      body: '{}',
    });
    endSession();
  }, [api, endSession]);

  const value = useMemo(
    () => ({ api, status, signedIn, signOut, endSession }),
    [api, status, signedIn, signOut, endSession],
  );
  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession(): Session {
  const context = useContext(SessionContext);
  if (context === null) throw new Error('useSession wymaga SessionProvider');
  return context;
}
