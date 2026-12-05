<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           packages/billing-client-ts/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# @nexus/billing-client

## Cel
Klient TypeScript tras klienta `nexus-billing` (`/api/billing/v1/...`, `architektura-platnosci.md`, rozdział „Trasy klienta”) dla BFF Nexus Home (krok „Plan i płatności w panelu konta”, moduł `plan`) i BFF Nexus Wallet (tylko trasy `GET`). Typy powstają z `spec/billing-client.openapi.json`; pakiet dodaje transport z nagłówkami `Authorization`, `X-Request-Id` i `Idempotency-Key` (UUID w każdym `POST`, ten sam klucz przy ponowieniu) oraz błąd `BillingApiError` z problemem RFC 9457.

## Kto korzysta
BFF Nexus Home, BFF Nexus Wallet, testy kontraktowe tych składników (podścieżka `@nexus/billing-client/testing` z atrapą `createFakeBilling`).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `spec/billing-client.openapi.json` | opis 17 tras klienta (OpenAPI 3.1); źródło typów | danaco-official | tak |
| `scripts/` | generowanie `src/generated/schema.ts` poleceniem `pnpm generate` | danaco-official | tak |
| `src/generated/schema.ts` | typy wygenerowane ze specyfikacji; nie edytować ręcznie | `pnpm generate` | tak |
| `src/client.ts`, `src/transport.ts`, `src/errors.ts`, `src/types.ts` | klient, transport, błędy, typy | danaco-official | tak |
| `src/testing/` | atrapa `nexus-billing` do testów BFF: token testowy, dane przykładowe, zapis wywołań, powtórzenia idempotentne | danaco-official | tak |
| `tests/` | vitest: każda trasa klienta, błędy, idempotencja, zgodność typów ze specyfikacją, kontrakt BFF Home | danaco-official | tak |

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

Specyfikacja opisuje wyłącznie trasy klienta z rozdziału „Trasy klienta”; trasy uprawnień (`entitlements/me*`) należą do części „Model uprawnień Free/Premium”, a trasy usług (`/internal/`) nie są częścią pakietu. Pełny `openapi/openapi.json` składnika powstaje w krokach „Paczka kontraktowa dla usług Premium” i „Subskrypcje: Checkout” — przy jego publikacji specyfikacja klienta ma pozostać jego podzbiorem.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
