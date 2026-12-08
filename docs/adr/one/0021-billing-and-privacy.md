<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0021-billing-and-privacy.md -->
<!-- Responsibility:   Documents 0021-billing-and-privacy.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0021: Subskrypcje (Stripe) i obsługa praw RODO w Nexus Account

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

Zlecenie wymaga planów z limitami, integracji płatności przez interfejs dostawcy oraz eksportu i usunięcia danych.
Konto dostawcy płatności jest zasobem zewnętrznym (BLOCKERS.md, blokada „Płatności”).

## Rozważone opcje (płatności)

| Kryterium | Stripe Checkout + Portal | własny formularz kart (Stripe Elements) | Paddle (merchant of record) |
|---|---|---|---|
| Zakres PCI DSS po stronie Nexus | SAQ A (brak danych kart) | SAQ A-EP | SAQ A |
| Obsługa VAT UE | Stripe Tax | Stripe Tax | wbudowana |
| Zmiana i anulowanie planu bez własnego UI | tak (Customer Portal) | nie | tak |
| SDK wymagany w usłudze | nie (REST) | nie | nie |

## Decyzja

- **Stripe Checkout + Customer Portal**, wywoływane przez REST (bez SDK). Stan planu zmienia wyłącznie webhook:
  podpis HMAC-SHA256 z surowej treści, tolerancja 5 minut, idempotencja po `event.id` (Redis, 7 dni).
  Bez `STRIPE_SECRET_KEY` i `STRIPE_WEBHOOK_SECRET` zakup zwraca `503 billing_disabled`, a konta działają w planie
  przypisanym przez SSO lub ręcznie.
- **Limity planów** (`subscriptions/plans.ts`) są jednym źródłem dla Cloud, Assistant i Account; plan jest w access
  tokenie, więc zmiana obowiązuje od następnego odświeżenia tokenu (≤ 10 minut).
- **Eksport (RODO art. 15 i 20):** archiwum JSON w gzip bez sekretów (hashe haseł, klucze, tokeny), ważne 7 dni,
  limit 3 eksportów na dobę, powiadomienie e-mailem. Dane Sync i Cloud dołączają usługi synchronizacji (F5) i chmury.
- **Usunięcie (art. 17):** 30 dni karencji, zakończenie wszystkich sesji, anulowanie po ponownym logowaniu.
  Konto bez hasła potwierdza usunięcie sesją nie starszą niż 10 minut. Trwałe usunięcie wykonuje CronJob
  `purge-deleted-accounts` (kaskada kluczy obcych); zdarzenia audytu zostają bez identyfikatora użytkownika.

## Konsekwencje

- Nexus nie przetwarza danych kart; zmiana dostawcy płatności dotyczy wyłącznie `BillingService`.
- Plan w tokenie może być nieaktualny do 10 minut po zmianie subskrypcji — akceptowalne dla limitów miękkich;
  limity twarde (miejsce w Cloud) usługi sprawdzają przy zapisie.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
