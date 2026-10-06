# Przegląd bezpieczeństwa F10

Zakres: repozytoria `nexus-account`, `nexus-cloud`, `nexus-copilot`, `nexus-design-system`, `nexus-infra`,
`nexus-one-browser` (nakładka, bez drzewa Chromium) oraz obrazy kontenerów usług.

## Skany automatyczne

Polecenie: `scripts/security-scan.sh` (wyniki w `logs/security/`, kod wyjścia 1 przy zgłoszeniu o wadze
wysokiej lub krytycznej).

| Narzędzie | Zakres | Próg |
|---|---|---|
| gitleaks | historia git każdego repozytorium; reguły `scripts/gitleaks.toml` (bez danych testowych) | każde wykrycie |
| osv-scanner | `pnpm-lock.yaml` | każda znana podatność |
| govulncheck | serwer aktualizacji (Go), analiza osiągalności | każda osiągalna podatność |
| semgrep | reguły `p/ci`, `p/owasp-top-ten`, `p/typescript`, `p/nodejs`, `p/golang` | ERROR |
| hadolint | wszystkie `Dockerfile` | error |
| checkov | Helm i Dockerfile w `nexus-infra` | każda niespełniona kontrola |
| trivy | obrazy `nexus-cloud`, `nexus-assistant` | HIGH, CRITICAL (z dostępną poprawką) |
| OWASP ZAP (DAST) | `node scripts/dast/run-zap.mjs <account\|assistant>`: usługa uruchomiona lokalnie jak w testach E2E, skan wg kontraktu OpenAPI z tokenem konta testowego (trasy chronione) | ryzyko wysokie |

## Ustalenia i działania

| # | Ustalenie | Działanie |
|---|---|---|
| S1 | trivy: 7 × HIGH w obrazach usług (`brace-expansion`, `tar`, `undici`, `ip-address`) — wszystkie w npm dołączonym do obrazu bazowego `node` | npm i corepack usunięte z etapu końcowego obrazów Account, Cloud i Assistant (usługi ich nie używają) |
| S2 | osv: `esbuild` 0.18.20 (GHSA-67mh-4wv8-2f99) przez `@esbuild-kit/core-utils` (drizzle-kit, tylko narzędzia deweloperskie) | nadpisanie pnpm `@esbuild-kit/core-utils>esbuild: ^0.25.0` w trzech repozytoriach usług |
| S3 | checkov CKV_DOCKER_2: brak HEALTHCHECK w obrazie serwera aktualizacji (distroless, bez powłoki) | polecenie `update-server healthcheck` sprawdzające `/health/live`, użyte w `HEALTHCHECK` |
| S4 | gitleaks: hasła kont testowych i klucz fikstury SAML w katalogach testów | fałszywe alarmy — dane wyłącznie testowe; wyłączone regułą ścieżek w `scripts/gitleaks.toml` |
| S8 | semgrep `gcm-no-tag-length`: deszyfrowanie AES-256-GCM bez stałej długości znacznika (Account, Assistant) — obcięta koperta mogłaby zostać zweryfikowana krótszym znacznikiem | `authTagLength: 16` w `createDecipheriv` obu usług |
| S9 | govulncheck: 18 osiągalnych podatności biblioteki standardowej Go 1.26.0 (m.in. `net/url`, `crypto/x509`) w lokalnym toolchainie; obraz budowany na `golang:1.26` miał już 1.26.8 | `toolchain go1.26.8` w `go.mod` — budowa lokalna i CI używają co najmniej wersji z poprawkami |
| S10 | DAST: OWASP ZAP 2.17 (`scripts/dast/run-zap.mjs account`) — import kontraktu OpenAPI (76 adresów), skan pasywny i aktywny lokalnej instancji Account | 0 alertów; raport `logs/security/zap-account.{html,json}` |
| S11 | DAST uwierzytelniony: `scripts/dast/run-zap.mjs assistant` — kontrakt OpenAPI (14 adresów), token konta testowego dołączany do każdego żądania, skan pasywny i aktywny | 0 alertów; raport `logs/security/zap-assistant.{html,json}` |
| S12 | Przegląd ręczny: panel Nexus (ADR-0038) — dokumenty kolekcji są plikami edytowalnymi poza przeglądarką (portal, API), więc ich treść jest niezaufana | handler odrzuca adresy inne niż http/https przy odczycie kolekcji i w `OpenUrl` (brak `javascript:`, `file:`, `chrome:`); token `cloud` tylko w procesie przeglądarki — pobranie pliku przez menedżer pobierania z nagłówkiem `Authorization`; nazwy plików z tytułów bez separatorów ścieżki i znaków sterujących; treść notatek i kolekcji czytana do limitu 4 MiB |
| S13 | Przegląd ręczny: kopia zapasowa profilu (ADR-0040) — plik w Cloud jest czytelny dla serwera (SSE), a fraza synchronizacji chroni dane Sync | archiwum szyfrowane w przeglądarce AES-256-GCM kluczem scrypt (N = 2^15, r = 8, p = 1, sól 16 B, nonce 12 B z CSPRNG); nagłówek NXBK1 jest danymi uwierzytelnianymi AEAD, więc podmiana parametrów nie przechodzi; przy odczycie odrzucane są parametry kosztu ponad N = 2^20, r = 32, p = 16 i pliki ponad 256 MiB (ochrona przed wyczerpaniem pamięci); kopia nie zawiera haseł, ciasteczek, autouzupełniania ani historii; przywracane ustawienia tylko z zamkniętej listy, modyfikowalne i o zgodnym typie; testy formatu w `nexus_unittests` |
| S14 | Log przeglądarki: klient GCM Chromium łączy się z serwerami Google (rejestracja urządzenia, MCS) przy każdym uruchomieniu, także bez logowania do konta — wbrew ADR-0010 | łatka 0013: klient GCM nie startuje (`NexusGcmClient` wyłączona domyślnie, ADR-0041); unieważnienia Sync zastąpione odpytywaniem z interwałem ustalanym przez serwer Nexus |
| S5 | Przegląd ręczny: hasło linku udostępniania Cloud bez limitu prób (Argon2 przy każdej próbie) | licznik błędnych prób w bazie (atomowy, działa przy wielu replikach); od 5. porażki blokada 1 min podwajana do 24 h; blokada sprawdzana przed Argon2 (`429 share_password_locked` z `retryAfter`); poprawne hasło zeruje licznik |
| S6 | Przegląd ręczny: logowanie przeglądarki (`chrome://nexus-signin`) — limity prób | limity egzekwuje Account (`rate-limit/rate-limiter.ts`, użyty w kontrolerze poświadczeń przeglądarki); renderer strony nie ma dostępu do sieci ani tokenów (ADR-0026) |
| S7 | Przegląd ręczny: dostawcy zapasowi asystenta | fallback wyłącznie na modele z kluczem serwerowym, nigdy z kluczem użytkownika (ADR-0025) — dane użytkownika nie trafiają do dostawcy, którego nie wybrał |
| S15 | Przegląd ręczny logowania kontem Danaco Nexus (01.10.2026): Chromium wysyłałby token konta Nexus do Google — tokeny dostępu dla usług Google (m.in. `accountcapabilities-pa`, sprawdzanie wycieków haseł, `chrome.identity`, rejestracja zasad w chmurze), unieważnienie przy wylogowaniu na `accounts.google.com` (LSO) i karta wylogowania Gaia pozostawiająca token w profilu | łatka 0015: tokeny dostępu wyłącznie dla konsumentów usług Nexusa (pozostali dostają błąd bez ruchu sieciowego, test `OAuthTokensTest`); LSO wskazuje warstwę zgodności, która unieważnia token w Nexusie; łatka 0017: wylogowanie usuwa konto i token, bez karty Google (E2E `sync-two-profiles`, ADR-0050) |
| S16 | trivy w CI (01.10.2026): 57 × HIGH/CRITICAL w obrazach usług Node — pakiety Debiana obrazu `node:24-bookworm-slim` (util-linux, perl, ncurses, zlib), nieużywane przez usługi | etap końcowy na `gcr.io/distroless/nodejs24-debian13:nonroot` (bez powłoki i menedżerów pakietów, `USER 65532`); obraz publikowany w `ghcr.io/danacogroup` dopiero po czystym skanie; 2 × HIGH w `libssl3t64` obrazu bazowego — Node.js ma wbudowany OpenSSL 3.5.8 i nie ładuje biblioteki systemowej (`ldd`), wyjątek w `.trivyignore.yaml` do 2026-11-01 |
