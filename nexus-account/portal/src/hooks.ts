import { useCallback, useEffect, useRef, useState } from 'react';
import { ApiError } from './api.ts';

export type Resource<T> =
  | { readonly state: 'loading' }
  | { readonly state: 'error'; readonly code: string }
  | { readonly state: 'ready'; readonly data: T };

const codeOf = (error: unknown) =>
  error instanceof ApiError ? error.problem.code : 'network_error';

/** Dane widoku z jawnymi stanami ładowania i błędu; `reload` ponawia zapytanie. */
export function useResource<T>(load: () => Promise<T>, dependencies: readonly unknown[] = []) {
  const [resource, setResource] = useState<Resource<T>>({ state: 'loading' });
  const loader = useRef(load);
  loader.current = load;
  const [generation, setGeneration] = useState(0);

  useEffect(() => {
    let active = true;
    // Ponowne wczytanie zostawia poprzednie dane na ekranie — widok nie znika, a stan formularzy
    // (np. świeżo pokazane kody zapasowe) nie jest tracony.
    setResource((current) => (current.state === 'ready' ? current : { state: 'loading' }));
    loader.current().then(
      (data) => active && setResource({ state: 'ready', data }),
      (error: unknown) => active && setResource({ state: 'error', code: codeOf(error) }),
    );
    return () => {
      active = false;
    };
  }, [generation, ...dependencies]);

  const reload = useCallback(() => setGeneration((value) => value + 1), []);
  return { resource, reload };
}

/** Akcja formularza: blokada podwójnego wysłania i kod błędu do wyświetlenia. */
export function useAction<A extends unknown[], R>(action: (...args: A) => Promise<R>) {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | undefined>();
  const run = useCallback(
    async (...args: A): Promise<R | undefined> => {
      setPending(true);
      setError(undefined);
      try {
        return await action(...args);
      } catch (caught) {
        setError(codeOf(caught));
        return undefined;
      } finally {
        setPending(false);
      }
    },
    [action],
  );
  return { run, pending, error, setError };
}
