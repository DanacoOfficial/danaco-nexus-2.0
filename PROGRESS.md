# Postęp realizacji

Ostatnia aktualizacja: 2026-09-30 (F4 zamknięta; branding przeglądarki w nakładce).

| Faza | Stan | Uwagi |
|---|---|---|
| F0 Środowisko | ukończona | `docs/research/environment.md`; Chromium 154.0.8037.57 przypięty; podman zainstalowany |
| F1 Research Chromium | ukończona | 10 dokumentów w `docs/research/`; bramka `scripts/verify-research-paths.sh`: 98 ścieżek, 0 brakujących |
| F2 Architektura | ukończona | PRD, TAD (C4), model danych, kontrakty, 6 sekwencji; ADR 0001–0014; bramka `scripts/verify-mermaid.sh`: 17 diagramów, 0 błędów |
| F3 Design system | ukończona | tokeny W3C + 4 motywy; nowy znak w rodzinie Danaco Nexus (ADR-0019, zastępuje 0015), 66 assetów; 16 komponentów Lit+React; 108 testów jedn. (pokrycie ≥ 99% gałęzi), 16 testów Playwright (36 zrzutów, parytet Lit=React, axe); Storybook |
| F4 Account | ukończona | usługa: rejestracja, e-mail, Argon2id, TOTP, kody zapasowe, passkeys, OAuth (Google, Microsoft, Apple, GitHub), SSO organizacji OIDC/SAML z weryfikacją domeny, sesje i urządzenia, JWKS, awatar (Cloud), subskrypcje Stripe, RODO; 83 testy (Testcontainers PostgreSQL, Redis, Mailpit), pokrycie gałęzi 95,36%; portal React: 44 testy (98,98% gałęzi), E2E Playwright 4/4 z axe; OpenAPI 3.1 i generowany klient; ADR-0020, ADR-0021 |
| F5 Sync | nie rozpoczęta | |
| F6 Cloud | nie rozpoczęta | |
| F7 Assistant | nie rozpoczęta | |
| F8 Rdzeń przeglądarki | w toku | `linux_x64_dev` zbudowany; branding nakładki (BRANDING, ikony ADR-0019) — `--version` = „Nexus One 154.0.8037.57” |
| F9 WebUI | nie rozpoczęta | |
| F10 Bezpieczeństwo | nie rozpoczęta | |
| F11 Wydajność | nie rozpoczęta | |
| F12 CI/CD | nie rozpoczęta | |
| F13 Dokumentacja | nie rozpoczęta | |
| F14 Walidacja | nie rozpoczęta | |

## Procesy w tle

| Proces | Log | Uruchomienie |
|---|---|---|
| — | — | — |

## Polecenia Nexus Account

- Usługa: `pnpm --filter @nexus/account-service test` (wymaga podmana: `DOCKER_HOST`, `TESTCONTAINERS_RYUK_DISABLED=true`)
- Portal: `pnpm --filter @nexus/account-portal test`; E2E: `pnpm --filter @nexus/account-service build && cd portal && pnpm build && npx playwright test`
- Kontrakt: `cd service && pnpm build && node dist/openapi.js ../packages/api-client/openapi.json`

## Następny krok

1. F5 Sync: serwer protokołu Chromium Sync w `nexus-account` (protokół z przypiętej wersji, `specifics` jako
   nieprzezroczyste bajty, semantyka `fake_server.cc`, wymuszenie Custom Passphrase dla typów wrażliwych).
2. F8: łatki adresu sync i logowania kontem Nexus (IdentityManager), potem test dwóch profili (bramka F5).
