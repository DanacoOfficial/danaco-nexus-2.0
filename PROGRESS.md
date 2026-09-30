# Postęp realizacji

Ostatnia aktualizacja: 2026-09-30 (profile rodzinne w przeglądarce potwierdzone E2E; synchronizacja haseł; audyt axe stron WebUI; DAST uwierzytelniony; F14 w toku).

| Faza | Stan | Uwagi |
|---|---|---|
| F0 Środowisko | ukończona | `docs/research/environment.md`; Chromium 154.0.8037.57 przypięty; podman zainstalowany |
| F1 Research Chromium | ukończona | 10 dokumentów w `docs/research/`; bramka `scripts/verify-research-paths.sh`: 98 ścieżek, 0 brakujących |
| F2 Architektura | ukończona | PRD, TAD (C4), model danych, kontrakty, 6 sekwencji; ADR 0001–0014; bramka `scripts/verify-mermaid.sh`: 17 diagramów, 0 błędów |
| F3 Design system | ukończona | tokeny W3C + 4 motywy; nowy znak w rodzinie Danaco Nexus (ADR-0019, zastępuje 0015), 66 assetów; 16 komponentów Lit+React; 108 testów jedn. (pokrycie ≥ 99% gałęzi), 16 testów Playwright (36 zrzutów, parytet Lit=React, axe); Storybook |
| F4 Account | ukończona | usługa: rejestracja, e-mail, Argon2id, TOTP, kody zapasowe, passkeys, OAuth (Google, Microsoft, Apple, GitHub), SSO organizacji OIDC/SAML z weryfikacją domeny, sesje i urządzenia, JWKS, awatar (Cloud), subskrypcje Stripe, RODO; 83 testy (Testcontainers PostgreSQL, Redis, Mailpit), pokrycie gałęzi 95,36%; portal React (w tym zasady przeglądarki organizacji z rozszerzeniami wymuszonymi z CWS): 44 testy (98,98% gałęzi), E2E Playwright 4/4 z axe; OpenAPI 3.1 i generowany klient; ADR-0020, ADR-0021 |
| F5 Sync | ukończona | serwer protokołu Chromium Sync w `nexus-account` (`POST /v1/sync/command`, ADR-0022), poświadczenia przeglądarki i `/oauth2/v4/token` (ADR-0023); bramka: `nexus-one-browser/test/e2e/sync-two-profiles.mjs` — dwa profile `linux_x64_dev` logują się na `chrome://nexus-signin`, zakładka i hasło z profilu A pojawiają się w profilu B (WYNIK POZYTYWNY, 2026-09-30) |
| F6 Cloud | ukończona | przeglądarka (CL-3, ADR-0040): zapis pobrań w `Nexus/Pobrane` i szyfrowana kopia profilu z przywracaniem w panelu Nexus (test `cloud-backup.mjs`); `nexus-cloud`: foldery, upload wieloczęściowy wznawialny, Range, wersje, kosz, linki (hasło, wygaśnięcie), kopie profilu, awatary (API wewnętrzne); SSE-S3 + ClamAV fail-closed (ADR-0024); 32 testy (PostgreSQL, MinIO z KMS, ClamAV — EICAR), pokrycie gałęzi 96,6%; OpenAPI 3.1, klient, obraz, CI |
| F7 Assistant | ukończona | `nexus-copilot` (`@nexus/assistant-service`): brama modeli OpenAI, Anthropic, Gemini, OpenRouter, Ollama (własne adaptery SSE/NDJSON), model zapasowy, klucze użytkownika AES-256-GCM, limity miesięczne z planów, SSE z zapisem odpowiedzi przerwanych, podsumowanie i tłumaczenie, dokumenty PDF/DOCX/HTML; ADR-0025; 35 testów (PostgreSQL + atrapy formatów przewodowych dostawców), pokrycie gałęzi 98,3%; OpenAPI 3.1, klient, obraz, CI |
| F8 Rdzeń przeglądarki | w toku | `linux_x64_dev` zbudowany; profile prywatne, firmowe i rodzinne z zasadami z konta Nexus (łatka 0010, ADR-0037; Account: rodziny, ustawienia dziecka, zasady organizacji, portal; test `family-policy.mjs`: strona spoza listy dozwolonych zablokowana w przeglądarce dziecka — WYNIK POZYTYWNY 2026-09-30); nazwa „Nexus One” w napisach interfejsu wszystkich języków (`scripts/rebrand-strings.py`, ADR-0031); łatka 0005 — panel boczny asystenta (ADR-0028, test `test/e2e/assistant-panel.mjs`); łatka 0004 — tożsamość updatera (ADR-0027); branding nakładki (BRANDING, ikony ADR-0019) — `--version` = „Nexus One 154.0.8037.57”; łatki 0001 (adresy usług z GN) i 0002 (`chrome://nexus-signin`: Lit + Mojo, zasilenie konta `kSync`, fraza synchronizacji, ADR-0026); test bramki F5 `test/e2e/sync-two-profiles.mjs`; alias `nexus://` i logowanie passkey/OAuth — F9 |
| F9 WebUI | w toku | panel boczny Nexus `chrome://nexus-sidebar.top-chrome` — historia, chmura, notatki (Markdown z wersjami) i kolekcje (JSON) w Nexus Cloud, skróty Alt+Shift+K/S (łatka 0011, ADR-0038, test `test/e2e/sidebar-panel.mjs`); strona nowej karty `nexus://newtab` (łatka 0008, ADR-0034, FCP 44 ms przy budżecie 300 ms, test `test/e2e/newtab.mjs`); Workspaces (0007); lokalizacja pl/en wszystkich stron Nexus (ADR-0035); alias `nexus://` (łatka 0006, ADR-0029, test `test/e2e/nexus-scheme.mjs`); tryb lokalny asystenta z Ollamą na pętli zwrotnej, bez konta (AS-4, ADR-0030, test `test/e2e/assistant-local.mjs`) |
| F10 Bezpieczeństwo | w toku | `scripts/security-scan.sh` (gitleaks, osv-scanner, govulncheck, semgrep, hadolint, checkov, trivy); DAST OWASP ZAP uwierzytelniony (`scripts/dast/run-zap.mjs`, Account i Assistant: 0 alertów); ustalenia S1–S14 i poprawki (m.in. S14: klient GCM wyłączony — bez połączeń z Google przy starcie, Sync przez odpytywanie z interwałem z serwera, ADR-0041) w `docs/security/przeglad-f10.md`: obrazy bez npm, esbuild ≥ 0.25, HEALTHCHECK serwera aktualizacji, blokada prób hasła linków Cloud |
| F11 Wydajność | w toku | `test/e2e/perf-metrics.mjs` (NF-1..NF-3); wyniki `docs/performance/pomiary-f11.md`: porównanie 1:1 z Microsoft Edge na nieobciążonym hoście: zimny start 520 ms (Edge 295 ms, budżet 2000 ms), FCP nowej karty 80 ms (Edge 420 ms, budżet 300 ms), 10 kart 1004 MB PSS wobec 952 MB Edge — NF-3 niespełnione w budowie deweloperskiej, pomiar na budowie `linux_x64_perf` (ThinLTO, PGO) w toku |
| F12 CI/CD | w toku | CI repozytoriów usług i `nexus-infra`; Terraform — warstwa wdrożenia na klaster (ADR-0032, `terraform validate` w CI); publikacja wydań w katalogu aktualizacji: `update-server catalog publish/rollout` (walidacja, zapis atomowy); moduł dostawcy chmury po wskazaniu infrastruktury (B8); pakiety deb i rpm `nexus-one` (ADR-0039, łatka 0012; deb zainstalowany w czystym kontenerze Debiana) i potok `release-linux` (runner własny); CRX3 updatera dla Windows i macOS — B1/B2 |
| F13 Dokumentacja | w toku | podręcznik operacyjny `docs/operations/runbook.md` (wdrożenie, sekrety i rotacja kluczy, wydania, kopie zapasowe, monitorowanie); przewodnik użytkownika `docs/user/przewodnik.md`; przewodnik dewelopera `docs/development/przewodnik-dewelopera.md` (nakładka i łatki, WebUI, napisy, budowa, testy) |
| F14 Walidacja | w toku | macierz `docs/validation/walidacja-f14.md`; regresja E2E 2026-09-30 po zmianach panelu Nexus (`newtab`, `workspaces`, `native-side-panels`, `assistant-panel`, `cloud-backup`, `sidebar-panel`, `sidebar-shortcuts`, `nexus-scheme`, `a11y-webui`): wszystkie WYNIK POZYTYWNY; audyt axe stron WebUI (`test/e2e/a11y-webui.mjs`, oba motywy: 0 naruszeń); NF-7 — `scripts/load/run-account-load.mjs`: 999 żądań/s, p95 9,3 ms po optymalizacji logów i weryfikacji tokenów |

## Procesy w tle

| Proces | Log | Uruchomienie |
|---|---|---|
| budowa pomiarowa `linux_x64_perf` (NF-3, B10) | `logs/build-perf.log` | `NEXUS_GN_ARGS=nexus_cup_public_key=… scripts/build.sh linux_x64_perf chrome` (testowy klucz CUP `logs/perf-cup.pem`, poza repozytorium) |

## Polecenia Nexus Account

- Usługa: `pnpm --filter @nexus/account-service test` (wymaga podmana: `DOCKER_HOST`, `TESTCONTAINERS_RYUK_DISABLED=true`)
- Portal: `pnpm --filter @nexus/account-portal test`; E2E: `pnpm --filter @nexus/account-service build && cd portal && pnpm build && npx playwright test`
- Kontrakt: `cd service && pnpm build && node dist/openapi.js ../packages/api-client/openapi.json`

## Polecenia Nexus Assistant

- `cd nexus-copilot && pnpm install && pnpm build && pnpm lint && pnpm typecheck && pnpm test` (podman jak wyżej)

## Polecenia Nexus Cloud

- `cd nexus-cloud && pnpm install && pnpm build && pnpm lint && pnpm typecheck && pnpm test` (podman jak wyżej)
- Kontrakt: `node service/dist/openapi.js packages/api-client/openapi.json`

## Do przeglądu w F10 (bezpieczeństwo)

Punkty przeniesione do `docs/security/przeglad-f10.md` (S5–S7).

## Następny krok

1. ADR-0010 — ekran wyboru wyszukiwarki we wszystkich regionach: łatka 0009 (ADR-0036, test `search-choice.mjs`);
   podpowiedzi omniboksu domyślnie wyłączone (0009); do zrobienia: lista blokad Nexus zamiast Safe Browsing Google, sprawdzanie pisowni online, UMA i Variations.
2. F8: rodzaj profilu widoczny w interfejsie przeglądarki (menu profilu, strona ustawień).
3. F9: pozostałe strony (Settings z sekcjami Nexus, Cloud), logowanie passkey/OAuth przez portal.
4. F12: moduł dostawcy chmury (po wskazaniu infrastruktury, B8), publikacja katalogu wydań z CI.
