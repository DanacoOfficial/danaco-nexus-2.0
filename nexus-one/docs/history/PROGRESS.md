# Postęp realizacji

Ostatnia aktualizacja: 2026-10-01 (jedno repozytorium projektu na GitHubie z CI — ADR-0052; logowanie przeglądarki kontem Danaco Nexus przez OIDC — ADR-0050; znak „satelita” — ADR-0046; okno i nowa karta według projektu — ADR-0047; E1 Nexusa na przedsionku; wcześniej decyzje właściciela: integracja z Danaco Nexus — ADR-0042, Android — ADR-0043, ochrona WWW — ADR-0044, klucze CUP i repozytoriów — ADR-0045).

**Zmiana kierunku (ADR-0042):** konto, płatności, chmura i asystent pochodzą z Danaco Nexus. Rejestracja/logowanie/Stripe w `nexus-account`, `nexus-cloud` i brama `nexus-copilot` przestają być kodem produkcyjnym; funkcje konta przechodzą do Nexusa (etapy E1–E5, `docs/architecture/integracja-nexus.md`). Stan faz F4, F6, F7 poniżej opisuje zbudowaną implementację referencyjną.

| Faza | Stan | Uwagi |
|---|---|---|
| F0 Środowisko | ukończona | `docs/research/environment.md`; Chromium 154.0.8037.57 przypięty; podman zainstalowany |
| F1 Research Chromium | ukończona | 10 dokumentów w `docs/research/`; bramka `scripts/verify-research-paths.sh`: 98 ścieżek, 0 brakujących |
| F2 Architektura | ukończona | PRD, TAD (C4), model danych, kontrakty, 6 sekwencji; ADR 0001–0014; bramka `scripts/verify-mermaid.sh`: 17 diagramów, 0 błędów |
| F3 Design system | ukończona | tokeny W3C + 4 motywy; znak „satelita” na gradiencie Laguna (ADR-0046, zastępuje znak z ADR-0019), 66 assetów; projekt okna (ADR-0047); 16 komponentów Lit+React; 108 testów jedn. (pokrycie ≥ 99% gałęzi), 16 testów Playwright (36 zrzutów, parytet Lit=React, axe); Storybook |
| F4 Account | ukończona | usługa: rejestracja, e-mail, Argon2id, TOTP, kody zapasowe, passkeys, OAuth (Google, Microsoft, Apple, GitHub), SSO organizacji OIDC/SAML z weryfikacją domeny, sesje i urządzenia, JWKS, awatar (Cloud), subskrypcje Stripe, RODO; 83 testy (Testcontainers PostgreSQL, Redis, Mailpit), pokrycie gałęzi 95,36%; portal React (w tym zasady przeglądarki organizacji z rozszerzeniami wymuszonymi z CWS): 44 testy (98,98% gałęzi), E2E Playwright 4/4 z axe; OpenAPI 3.1 i generowany klient; ADR-0020, ADR-0021 |
| F5 Sync | ukończona | serwer protokołu Chromium Sync w `nexus-account` (`POST /v1/sync/command`, ADR-0022), poświadczenia przeglądarki i `/oauth2/v4/token` (ADR-0023); bramka: `nexus-one-browser/test/e2e/sync-two-profiles.mjs` — dwa profile `linux_x64_dev` logują się na `chrome://nexus-signin`, zakładka i hasło z profilu A pojawiają się w profilu B (WYNIK POZYTYWNY, 2026-09-30) |
| F6 Cloud | ukończona | przeglądarka (CL-3, ADR-0040): zapis pobrań w `Nexus/Pobrane` i szyfrowana kopia profilu z przywracaniem w panelu Nexus (test `cloud-backup.mjs`); `nexus-cloud`: foldery, upload wieloczęściowy wznawialny, Range, wersje, kosz, linki (hasło, wygaśnięcie), kopie profilu, awatary (API wewnętrzne); SSE-S3 + ClamAV fail-closed (ADR-0024); 32 testy (PostgreSQL, MinIO z KMS, ClamAV — EICAR), pokrycie gałęzi 96,6%; OpenAPI 3.1, klient, obraz, CI |
| F7 Assistant | ukończona | `nexus-copilot` (`@nexus/assistant-service`): brama modeli OpenAI, Anthropic, Gemini, OpenRouter, Ollama (własne adaptery SSE/NDJSON), model zapasowy, klucze użytkownika AES-256-GCM, limity miesięczne z planów, SSE z zapisem odpowiedzi przerwanych, podsumowanie i tłumaczenie, dokumenty PDF/DOCX/HTML; ADR-0025; 35 testów (PostgreSQL + atrapy formatów przewodowych dostawców), pokrycie gałęzi 98,3%; OpenAPI 3.1, klient, obraz, CI |
| F8 Rdzeń przeglądarki | w toku | `linux_x64_dev` zbudowany; profile prywatne, firmowe i rodzinne z zasadami z konta Nexus (łatka 0010, ADR-0037; Account: rodziny, ustawienia dziecka, zasady organizacji, portal; test `family-policy.mjs`: strona spoza listy dozwolonych zablokowana w przeglądarce dziecka — WYNIK POZYTYWNY 2026-09-30); nazwa „Nexus One” w napisach interfejsu wszystkich języków (`scripts/rebrand-strings.py`, ADR-0031); łatka 0005 — panel boczny asystenta (ADR-0028, test `test/e2e/assistant-panel.mjs`); łatka 0004 — tożsamość updatera (ADR-0027); branding nakładki (BRANDING, ikony ADR-0019) — `--version` = „Nexus One 154.0.8037.57”; łatki 0001 (adresy usług z GN) i 0002 (`chrome://nexus-signin`: Lit + Mojo, zasilenie konta `kSync`, fraza synchronizacji, ADR-0026); test bramki F5 `test/e2e/sync-two-profiles.mjs`; alias `nexus://` i logowanie passkey/OAuth — F9 |
| F9 WebUI | w toku | projekt okna ADR-0047 wdrożony (01.10): rama w barwach tokenów (łatka 0014), przypięte Panel Nexus i asystent, rozszerzenia zawsze widoczne, Workspaces w pasku kart, nowa karta z trybami „Zapytaj Nexus”/„Szukaj w sieci”, skrótami, kartą workspace'u i „Dostosuj” (testy newtab, a11y-webui, workspaces, sidebar-shortcuts, native-side-panels — WYNIK POZYTYWNY; FCP 280 ms przy load ~51, pomiar na perf przy wolnym hoście do powtórzenia); panel boczny Nexus `chrome://nexus-sidebar.top-chrome` — historia, chmura, notatki (Markdown z wersjami) i kolekcje (JSON) w Nexus Cloud, skróty Alt+Shift+K/S (łatka 0011, ADR-0038, test `test/e2e/sidebar-panel.mjs`); strona nowej karty `nexus://newtab` (łatka 0008, ADR-0034, FCP 44 ms przy budżecie 300 ms, test `test/e2e/newtab.mjs`); Workspaces (0007); lokalizacja pl/en wszystkich stron Nexus (ADR-0035); alias `nexus://` (łatka 0006, ADR-0029, test `test/e2e/nexus-scheme.mjs`); tryb lokalny asystenta z Ollamą na pętli zwrotnej, bez konta (AS-4, ADR-0030, test `test/e2e/assistant-local.mjs`) |
| F10 Bezpieczeństwo | w toku | `scripts/security-scan.sh` (gitleaks, osv-scanner, govulncheck, semgrep, hadolint, checkov, trivy); DAST OWASP ZAP uwierzytelniony (`scripts/dast/run-zap.mjs`, Account i Assistant: 0 alertów); ustalenia S1–S14 i poprawki (m.in. S14: klient GCM wyłączony — bez połączeń z Google przy starcie, Sync przez odpytywanie z interwałem z serwera, ADR-0041) w `docs/security/przeglad-f10.md`: obrazy bez npm, esbuild ≥ 0.25, HEALTHCHECK serwera aktualizacji, blokada prób hasła linków Cloud |
| F11 Wydajność | ukończona | porównanie 1:1 z Microsoft Edge (`docs/performance/pomiary-f11.md`): budowa `linux_x64_perf` (ThinLTO, PGO) — zimny start 243 ms (Edge 289 ms), FCP nowej karty 40 ms (Edge 420 ms), 10 kart 640 MB PSS (Edge 945 MB); NF-1..NF-3 spełnione; NF-7: 999 żądań/s, p95 9,3 ms |
| F12 CI/CD | w toku | jedno repozytorium projektu `DanacoGroup/nexus-one` na GitHubie (ADR-0052, 01.10); GitHub Actions w `.github/workflows/`: potok na komponent (`nexus-account`, `nexus-cloud`, `nexus-copilot`, `nexus-design-system`, `nexus-infra` — testy z Testcontainers, E2E portalu, budowa, lint, typy, obraz skanowany Trivy przed publikacją w `ghcr.io/danacogroup`) i `security` (semgrep, gitleaks); usługi Node na obrazie distroless `nodejs24-debian13`; Terraform — warstwa wdrożenia na klaster (ADR-0032, `terraform validate` w CI); publikacja wydań w katalogu aktualizacji: `update-server catalog publish/rollout` (walidacja, zapis atomowy); moduł dostawcy chmury po wskazaniu infrastruktury (B8); pakiety deb i rpm `nexus-one` (ADR-0039, łatka 0012; deb zainstalowany w czystym kontenerze Debiana) i potok `release-linux` (runner własny); CRX3 updatera dla Windows i macOS — B1/B2 |
| F13 Dokumentacja | w toku | podręcznik operacyjny `docs/operations/runbook.md` (wdrożenie, sekrety i rotacja kluczy, wydania, kopie zapasowe, monitorowanie); przewodnik użytkownika `docs/user/przewodnik.md`; przewodnik dewelopera `docs/development/przewodnik-dewelopera.md` (nakładka i łatki, WebUI, napisy, budowa, testy) |
| F14 Walidacja | w toku | macierz `docs/validation/walidacja-f14.md`; regresja E2E 2026-09-30 po zmianach panelu Nexus (`newtab`, `workspaces`, `native-side-panels`, `assistant-panel`, `cloud-backup`, `sidebar-panel`, `sidebar-shortcuts`, `nexus-scheme`, `a11y-webui`): wszystkie WYNIK POZYTYWNY; na budowie `linux_x64_perf` (optymalizacje wydania): `newtab`, `workspaces`, `nexus-scheme`, `a11y-webui`, `sidebar-panel`, `sync-two-profiles`, `cloud-backup`, `assistant-panel`, `sidebar-shortcuts` — WYNIK POZYTYWNY; audyt axe stron WebUI (`test/e2e/a11y-webui.mjs`, oba motywy: 0 naruszeń); NF-7 — `scripts/load/run-account-load.mjs`: 999 żądań/s, p95 9,3 ms po optymalizacji logów i weryfikacji tokenów |
| F15 Android | nierozpoczęta | rdzeń + usługi, Google Play i własny APK (ADR-0043); po domknięciu desktopu |
| F16 Funkcje rozszerzone | nierozpoczęta | zakres właściciela z 01.10 (`docs/architecture/funkcje-rozszerzone.md`): karty i okna, AI w menu kontekstowym i przy kursorze, Nexus w wynikach wyszukiwania, agent sterujący przeglądarką (czynności na stronach, głos, automatyzacje, pobieranie i instalacja po potwierdzeniu, porównanie ofert), narzędzia, blokowanie reklam, rozbudowane ustawienia; każda grupa z makietą do akceptacji |

## Procesy w tle

| Proces | Log | Uruchomienie |
|---|---|---|
| — | — | — |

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

Prace nad funkcjami wstrzymane decyzją właściciela 01.10.2026 (po scaleniu repozytorium i naprawie CI). Punkty
poniżej opisują stan w chwili wstrzymania. Nexus wdrożył E1, E2 i E6 na przedsionku i produkcji (01.10); działający
`nexus-one-sync-przedsionek` to wydanie 20261001-073038-c063a4f — bez warstwy `o/oauth2/revoke` (kod w repozytorium,
wdrożenie: `nexus-infra/sync/README.md`).

1. Integracja z Nexusem (ADR-0042), E1 jest na przedsionku `test.danaco-nexus.pl`; serwer Sync działa na 127.0.0.1:8970
   (`nexus-one-sync-przedsionek`, 01.10). Logowanie przeglądarki kontem Nexus (ADR-0050, łatki 0015–0017) gotowe:
   `nexus_unittests` 32/32, E2E `sync-two-profiles.mjs` na dublecie OIDC — WYNIK POZYTYWNY 01.10 (odmowa zgody, dwa
   profile, restart ze zrotowanym tokenem bez ponownego użycia, unieważnienie przy wylogowaniu). Test na żywo
   `staging-signin.mjs` na koncie testowym przedsionka: na budowie `linux_x64_dev` strona logowania Nexusa wywołuje
   DCHECK Blink (`compositor_animations.cc:561`, upstream, tylko `dcheck_always_on`) — powtórka na `linux_x64_perf`.
   Testy E2E `assistant-panel`, `cloud-backup`, `family-policy`, `sidebar-panel`, `extension-cws` opierają się na
   wycofywanych usługach Nexus One — do przepisania na API Nexusa razem z E2–E6.
   Dalej: asystent na `/api/conversations` + SSE z odpowiedzią w polu nowej karty i banerem 402, awatar, kredyty.
2. Windows (B1 rozwiązywalne na serwerze: MSVC + SDK w `/danaco/programy/kod/msvc`, maszyna testowa Windows 11): `gclient sync` z `target_os win`, wariant `win_x64_dev`, tożsamość instalacji odrębna od `nexus-one2`, test na maszynie Windows.
3. Pomiar NF-2 (FCP nowej karty) na `linux_x64_perf` przy wolnym hoście.
3. Lista blokad z otwartych źródeł + opcja Google Safe Browsing (ADR-0044); BR-8 z kluczem CUP v1 (ADR-0045).
4. Po E2: „Szukaj w Cloud”, karty Notatka i Cloud; po E6: karta „Następne”; pogoda po decyzji o źródle.
5. F16 — makiety grup funkcji rozszerzonych do akceptacji (najpierw te bez zależności od E1: karty i okna, ustawienia, blokowanie reklam, „Tryb AI” Google w omniboksie do wyłączenia).
6. F15 Android po desktopie.
