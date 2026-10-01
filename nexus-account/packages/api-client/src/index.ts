import createFetchClient, { type ClientOptions } from 'openapi-fetch';
import type { components, paths } from './schema.js';

export type { components, paths };
export type Schemas = components['schemas'];

/** Klient HTTP typowany ścieżkami i schematami z `openapi.json` usługi (generowane `pnpm generate`). */
export function createAccountClient(options: ClientOptions) {
  return createFetchClient<paths>(options);
}

export type AccountClient = ReturnType<typeof createAccountClient>;
