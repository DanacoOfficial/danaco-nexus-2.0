# @nexus/billing-client

## Cel
Klient TypeScript tras klienta `nexus-billing` (`/api/billing/v1/...`, `architektura-platnosci.md` rozdz. 2.4.1) dla BFF Nexus Home (`home.09`, moduł `plan`) i BFF Nexus Wallet (tylko trasy `GET`). Typy powstają z `spec/billing-client.openapi.json`; pakiet dodaje transport z nagłówkami `Authorization`, `X-Request-Id` i `Idempotency-Key` (UUID w każdym `POST`, ten sam klucz przy ponowieniu) oraz błąd `BillingApiError` z problemem RFC 9457.

## Kto korzysta
BFF Nexus Home, BFF Nexus Wallet, testy kontraktowe tych składników (podścieżka `@nexus/billing-client/testing` z atrapą `createFakeBilling`).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `spec/billing-client.openapi.json` | opis 17 tras klienta (OpenAPI 3.1); źródło typów | `platnosci.P13` | tak |
| `scripts/` | generowanie `src/generated/schema.ts` poleceniem `pnpm generate` | `platnosci.P13` | tak |
| `src/generated/schema.ts` | typy wygenerowane ze specyfikacji; nie edytować ręcznie | `pnpm generate` | tak |
| `src/client.ts`, `src/transport.ts`, `src/errors.ts`, `src/types.ts` | klient, transport, błędy, typy | `platnosci.P13` | tak |
| `src/testing/` | atrapa `nexus-billing` do testów BFF: token testowy, dane przykładowe, zapis wywołań, powtórzenia idempotentne | `platnosci.P13` | tak |
| `tests/` | vitest: każda trasa 2.4.1, błędy, idempotencja, zgodność typów ze specyfikacją, kontrakt BFF Home | `platnosci.P13` | tak |

## Sprzątanie
`dist/` i `coverage/` są tworzone przez budowę i ignorowane przez git.

## Użycie
```ts
import { createBillingClient } from "@nexus/billing-client";

const billing = createBillingClient({
  baseUrl: "http://127.0.0.1:9230",
  getToken: () => userAccessToken, // token użytkownika z aud=nexus-billing
});
const session = await billing.createCheckoutSession({
  tier: "premium",
  period: "year",
  accept_terms: true,
  immediate_performance: true,
});
```

Specyfikacja opisuje wyłącznie trasy klienta z rozdz. 2.4.1; trasy uprawnień (`entitlements/me*`) należą do części U, a trasy usług (`/internal/`) nie są częścią pakietu. Pełny `openapi/openapi.json` składnika powstaje w `platnosci.P08`/`P09` — przy jego publikacji specyfikacja klienta ma pozostać jego podzbiorem.
