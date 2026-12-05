<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0004-portals-react-tailwind.md -->
<!-- Responsibility:   Documents 0004-portals-react-tailwind.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0004: Portale webowe w React + Tailwind CSS ze wspólnymi tokenami

- Status: przyjęta
- Data: 2026-09-29

## Kontekst i problem

Potrzebne są portale: panel Nexus Account, webowy Nexus Cloud, webowy asystent AI, dokumentacja design systemu.

## Wynik decyzji

- React 19 + TypeScript `strict`, budowa Vite, routing React Router, zapytania TanStack Query.
- Tailwind CSS 4 z motywem mapowanym na CSS custom properties z tokenów Nexus Design System
  (`@theme` odwołuje się do `var(--nx-…)`); przełączanie motywu atrybutem `data-theme` na `<html>`.
- Komponenty React z pakietu `@nexus/react` (ten sam kontrakt wizualny co `@nexus/lit`).
- Klient API generowany z OpenAPI usług (`openapi-typescript` + `openapi-fetch`) — bez ręcznie pisanych klientów.
- Portal Account, Cloud i asystenta to jedna aplikacja `nexus-account/portal` z sekcjami, uwierzytelniona
  jednym logowaniem (jeden origin → brak CORS i współdzielenie ciasteczka sesji z flagami `Secure; HttpOnly; SameSite=Strict`).

### Konsekwencje pozytywne

- Jeden design w przeglądarce i w portalach dzięki tokenom.
- Kontrakt API sprawdzany przez kompilator TypeScript po każdej zmianie OpenAPI.

### Konsekwencje negatywne

- Dwie biblioteki komponentów (Lit i React) — testy wizualne porównują oba warianty tego samego komponentu.

## Porównanie wariantów

| Kryterium | React + Tailwind | Lit wszędzie | Next.js (SSR) |
|---|---|---|---|
| Ekosystem formularzy i dostępności | bogaty | ograniczony | bogaty |
| SSR | niepotrzebny (panel za logowaniem) | — | zwiększa powierzchnię ataku i złożoność wdrożenia |
| Ścisłe CSP z nonce | tak (statyczne pliki, nonce z Nginx) | tak | wymaga konfiguracji serwera Node |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
