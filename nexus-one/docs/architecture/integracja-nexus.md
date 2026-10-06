# Integracja Nexus One z Danaco Nexus — kontrakt przekazania

Stan: kierunek przyjęty przez zespół Nexusa (agent w `/danaco/nexus`) 2026-09-30, ze zmianami ujętymi niżej;
termin etapu E1 zależy od decyzji właściciela o kolejności prac w Nexusie.
Decyzja właściciela: ADR-0042.

## 1. Zasada

Nexus One nie ma własnego systemu kont, płatności ani chmury. Źródłem prawdy jest **Danaco Nexus**:

| Obszar | Kto odpowiada | Uwagi |
|---|---|---|
| Konto, logowanie, MFA, passkeys, logowanie Google/Microsoft/Apple/GitHub, SSO firm | Nexus | funkcje przenoszone z `nexus-account` do Nexusa — zyskują wszyscy klienci Nexusa |
| Rodziny i zasady organizacji dla przeglądarki | Nexus | dane konta; przeglądarka czyta je jednym punktem (4.4) |
| Plany, płatności, kredyty | Nexus | Nexus One nie sprzedaje niczego osobno |
| Chmura osobista | Nexus (Nextcloud, `cloud.danaco-nexus.pl`) | `nexus-cloud` wycofany |
| Asystent w przeglądarce | Nexus (agent, kredyty planu) | `nexus-copilot` wycofany jako brama modeli |
| Serwer Chromium Sync | Nexus One | Nexus tego nie ma; ufa tokenom Nexusa (JWKS) |
| Serwer aktualizacji (Omaha/CUP) | Nexus One | niezależny od konta |

**Konto bez usługi Nexus.** Konto zakłada się tak samo jak konto Nexusa (portal). Użytkownik bez aktywnego
planu Nexus loguje się do przeglądarki i ma Sync, ale asystent i chmura **nie znikają z interfejsu**: każda
próba użycia pokazuje baner „brak aktywnej usługi Nexus” z przyciskiem zakupu. Nexus zwraca do tego
jednoznaczny sygnał (4.2).

## 2. Logowanie aplikacji — dostawca OIDC w Nexusie (wymagane)

Nexus ma dziś sesje ciasteczkowe portalu i klucze urządzeń `nxd_…`. Przeglądarka (desktop i Android)
potrzebuje standardowego logowania aplikacji, żeby MFA, passkeys i logowanie zewnętrzne działały bez
powielania ich w przeglądarce.

- Wystawca: `https://danaco-nexus.pl` (produkcja), `https://test.danaco-nexus.pl` (przedsionek) — w konfiguracji
  przeglądarki i serwera Sync. Odkrywanie `/.well-known/openid-configuration`, JWKS `/.well-known/jwks.json`.
- Ścieżki: `/oauth/authorize`, `/oauth/token`, `/oauth/userinfo`, `/oauth/revoke`, `/oauth/end-session`.
- Przedsionek: ścieżki `/.well-known/*`, `/oauth/*` i `/api/nexus-one/*` bez Basic Auth (własne tokeny).
- Serwer Sync weryfikuje tokeny lokalnie przez JWKS, bez introspekcji; cofnięcie urządzenia działa najpóźniej
  po wygaśnięciu access tokenu (15 min).
- OAuth 2.1: `authorization_code` + PKCE S256 (obowiązkowo), `state`, `nonce`; `refresh_token` z rotacją
  i wykrywaniem ponownego użycia; bez `implicit` i `password`.
- Punkty: `authorize`, `token`, `userinfo`, `revocation` (RFC 7009), `end_session`.
- Podpis tokenów: ES256 (klucze rotowane, stary klucz w JWKS do wygaśnięcia tokenów).
- Access token JWT, ważność 15 min, `aud` według zasobu; refresh token 30 dni przesuwne, powiązany z urządzeniem.
- Urządzenia przeglądarki widoczne w Nexusie na liście sesji/urządzeń; cofnięcie tam unieważnia refresh token.

Klienci publiczni (bez sekretu):

| `client_id` | Przekierowanie | Uwagi |
|---|---|---|
| `nexus-one-desktop` | `https://danaco-nexus.pl/oauth/nexus-one/callback` | przeglądarka przechwytuje nawigację na ten adres we własnej karcie (jak Chrome dla Gaia); strona może zwrócić prosty HTML „Zalogowano” |
| `nexus-one-android` | `https://danaco-nexus.pl/oauth/nexus-one/android` (App Links) | wymaga `/.well-known/assetlinks.json` z odciskiem klucza podpisu aplikacji — dostarczymy |

Zakresy: `openid email profile offline_access nexus.sync nexus.assistant nexus.cloud nexus.browser_policy`.

Oświadczenia (`id_token` i `userinfo`): `sub` = stały identyfikator konta (`owner_id`, UUID), `email`,
`email_verified`, `name`, `locale`, `nexus_plan` (`osobisty`, `pro`, `zespol`, `bez_limitu` albo `null`), `nexus_active` (bool).

## 3. Funkcje konta przenoszone z Nexus One do Nexusa

Gotowa implementacja referencyjna (TypeScript/NestJS) i testy jako specyfikacja zachowania — do
przeniesienia w konwencji Nexusa (Python/FastAPI, polskie identyfikatory):

| Funkcja | Kod | Testy | ADR |
|---|---|---|---|
| TOTP + kody zapasowe, wyzwanie MFA przy logowaniu | `nexus-account/service/src/auth/totp.service.ts`, `mfa-challenge.ts`, `auth.controller.ts` | `service/test/mfa-and-me.test.ts` | — |
| Passkeys (WebAuthn): rejestracja, logowanie, MFA | `auth/passkey.service.ts`, `passkey.controller.ts`, `passkey.schemas.ts` | `passkeys.test.ts`, `passkeys-edge.test.ts`, `test/webauthn.ts` | — |
| Logowanie Google, Microsoft, Apple (form_post, sekret JWT), GitHub | `oauth/oauth.service.ts`, `providers.ts` | `oauth.test.ts`, `test/oauth-idp.ts` | 0020 |
| SSO organizacji OIDC i SAML 2.0, domena potwierdzana rekordem TXT | `organizations/sso.service.ts`, `organizations.service.ts` | `organizations-sso.test.ts`, `test/saml-idp.ts` | 0020 |
| Rodziny, ustawienia dziecka, zasady organizacji dla przeglądarki | `families/*` | `families.test.ts` | 0037 |

Ścieżki względem `/danaco/nexus-one1/`. Zasady wiązania kont z ADR-0020: jednorazowy kod we fragmencie
adresu, wiązanie tylko po potwierdzonym adresie e-mail.

## 4. Punkty API Nexusa dla przeglądarki

Wszystkie przyjmują `Authorization: Bearer <access token OIDC>` z odpowiednim zakresem.

### 4.1 Uprawnienia
`GET /api/nexus-one/uprawnienia` → `{ "plan": "osobisty"|"pro"|"zespol"|"bez_limitu"|null, "aktywny": bool, "asystent": bool,
"chmura": bool, "kredyty": int|null, "zakup_url": "https://danaco-nexus.pl/portal/cennik?z=nexus-one" }`.
Przeglądarka odpytuje przy starcie i co 15 min.

### 4.2 Brak usługi
Każdy punkt asystenta i chmury dla konta bez aktywnego planu odpowiada **402**
`{ "kod": "wymagana_usluga_nexus", "zakup_url": "…" }`. Na to przeglądarka pokazuje baner. Brak kredytów —
osobny kod (np. `brak_kredytow`), też 402.

### 4.3 Asystent
Rozmowa z agentem Nexusa z panelu bocznego: utworzenie rozmowy, wysłanie wiadomości (tekst + opcjonalnie
tekst bieżącej strony i adres jako kontekst), strumień zdarzeń SSE, anulowanie. Istniejące punkty
`/api/conversations` i `/api/runs` (SSE: `GET /api/runs/{id}/events`) przyjmują także Bearer z zakresem
`nexus.assistant`; format zdarzeń SSE poda Nexus wraz z wdrożeniem na przedsionku. Rozmowy z przeglądarki widoczne także w Nexusie.

### 4.4 Zasady profilu
`GET /api/nexus-one/zasady-profilu` (zakres `nexus.browser_policy`) — ten sam kształt odpowiedzi co
`GET /v1/browser/profile-policy` w `nexus-account` (rodzaj profilu, lista dozwolonych/zablokowanych stron,
wymuszone rozszerzenia CWS, zasady organizacji).

### 4.5 Chmura
Przeglądarka używa WebDAV Nextcloud (panel plików, zapis pobrań w `Nexus/Pobrane`, szyfrowana kopia
profilu — ADR-0040). Potrzebne: `POST /api/nexus-one/chmura/dostep` (zakres `nexus.cloud`) →
`{ "webdav_url", "login", "haslo_aplikacji" }` — hasło aplikacji Nextcloud wydane dla urządzenia,
cofane razem z urządzeniem. Mechanizm: własne konto Nextcloud klienta i hasło aplikacji per urządzenie. Konta jeszcze w trybie wspólnego
konta technicznego nie dostają WebDAV do czasu przejścia na własne konto Nextcloud.

### 4.6 Usunięcie konta
Przy usunięciu konta Nexus wywołuje `POST http://127.0.0.1:8960/wewnetrzne/konta/<sub>/usun`
(nagłówek z sekretem współdzielonym) — serwer Sync kasuje dane synchronizacji.

## 5. Wdrożenie usług Nexus One na danaco-nexus

W konwencji Nexusa: jednostki systemd, Caddy hosta z przodu, przedsionek przed produkcją.

| Usługa | Port | Adres publiczny | Przedsionek |
|---|---|---|---|
| serwer Sync | 127.0.0.1:8960 | `https://api.danaco-nexus.pl/nexus-one/sync/*` | 127.0.0.1:8970 |
| serwer aktualizacji | 127.0.0.1:8961 | `https://api.danaco-nexus.pl/nexus-one/update/*` | 127.0.0.1:8971 |

Prośby do Nexusa:
- dwa bloki `handle` w `api.danaco-nexus.pl` (plik witryny należy do repozytorium Nexusa) — bez
  buforowania dla Sync, `request_body` 16 MB;
- baza `nexus_one_sync` z własną rolą w klastrze PostgreSQL Nexusa (5433), objęta kopią zapasową Nexusa.

## 6. Etapy (uzgodnione z Nexusem)

| Etap | Zakres po stronie Nexusa | Odblokowuje w Nexus One |
|---|---|---|
| E1 | dostawca OIDC, `/api/nexus-one/uprawnienia`, 402, Bearer w `conversations`/`runs`, wyjątki Basic Auth, trasy Caddy, baza `nexus_one_sync` | logowanie przeglądarki, Sync na tokenach Nexusa, asystent Nexusa, baner zakupu |
| E2 | `/api/nexus-one/chmura/dostep`, `/api/nexus-one/zasady-profilu` (najpierw profil zwykły), usuwanie konta | chmura w panelu, pobrania, kopia profilu |
| E3 | TOTP i kody zapasowe, passkeys | — (logowanie przez stronę Nexusa) |
| E4 | logowanie Google, Microsoft, Apple, GitHub (ADR-0020) | — |
| E5 | SSO organizacji, rodziny, zasady organizacji (ADR-0037) | profile firmowe i rodzinne |
| E6 | `GET /api/nexus-one/kalendarz/nastepne` (zakres `nexus.calendar`): najbliższe wydarzenia dnia (tytuł, początek, koniec, miejsce), liczba pozostałych dziś | karta „Następne” na nowej karcie (ADR-0047) |

Decyzje właściciela (2026-09-30): E1 idzie równolegle z bieżącymi pracami Nexusa i trafia na przedsionek po
jego wydaniu produkcyjnym. `nexus_active=true` wyłącznie dla aktywnych planów płatnych (`osobisty`, `pro`,
`zespol` — nazwa handlowa „Grupa”) i wewnętrznego `bez_limitu`; konto próbne i gość mają `nexus_active=false`
(próba działa tylko na stronie Nexusa), więc asystent i chmura zwracają im 402 `wymagana_usluga_nexus`.
Połączenie serwera Sync z bazą: `/etc/danaco/nexus-one/sync-db.env`.

## 7. Etapy E1, E2 i E6 po stronie Nexusa (wdrożone 01.10.2026)

PR `DanacoGroup/danaco-nexus#54` scalony do `main` (b2dbf7e6); wydanie 20261001-093713-b2dbf7e6 na przedsionku
(`https://test.danaco-nexus.pl`) i produkcji (wystawca `https://danaco-nexus.pl`). Obejmuje E1, E2 (dostęp WebDAV
urządzenia, zasady profilu), E6 (kalendarz, zakres `nexus.calendar`), rozmowy incognito i link chmury z edycją.
Dokumentacja wiążąca: `docs/integracje/nexus-one.md` i `docs/architektura/NEXUS-ONE-OIDC.md` w repozytorium Nexusa
(`git -C /danaco/nexus/repozytorium show origin/main:<ścieżka>`). `invalid_scope`/`invalid_target` w `/oauth/token`
nie zużywają już kodu ani tokenu odświeżania; niepusty `client_secret` klienta publicznego → 401 `invalid_client`.
Ustalenia wpływające na Nexus One:

- Access token `at+jwt`, `aud` = `nexus-api` (asystent, chmura, zasady) albo `nexus-one-sync` (Sync); parametr
  `resource` (RFC 8707) przy odświeżaniu wybiera odbiorcę. Serwer Sync sprawdza `aud=nexus-one-sync`, `iss` etapu
  i podpis ES256 z JWKS.
- `/oauth/authorize` przyjmuje `device_id` (identyfikator instalacji) i `device_name`; urządzenia w module Sprzęt
  Nexusa (`kind="nexus-one"`). Odpowiedź z `iss` (RFC 9207) — klient sprawdza zgodność.
- Kod autoryzacji ważny 60 s; po `invalid_grant` klient przestaje odświeżać i wymaga ponownego logowania;
  429 z `Retry-After: 900` po 30 nieudanych wymianach z jednego IP w 15 min.
- Asystent: `POST /api/conversations/{id}/messages` z `kontekst_strony` (`adres`, `tytul`, `tekst` ≤ 60 000)
  → `202 {"run_id"}`; SSE `GET /api/runs/{id}/events` (`text.delta`, `tool.*`, `run.completed|failed|cancelled`),
  wznowienie `Last-Event-ID`. 402 bez pola `kod` = limit planu (pokazać `detail`).
- Sync: prefiks `/nexus-one/sync` zdejmowany przez Caddy; usuwanie konta `POST /wewnetrzne/konta/<sub>/usun`
  z `X-Nexus-One-Sekret` (idempotentne, 200/202/204/404); jednostka Sync z `SupplementaryGroups=danaco-nexus`,
  `EnvironmentFile=/etc/danaco/nexus-one/sync-db.env` (gniazdo PostgreSQL 5433).
- Przedsionek: Sync 127.0.0.1:8970 z bazą `nexus_one_sync_test` (`/etc/danaco/nexus-one/sync-db-test.env`); baza produkcyjna `nexus_one_sync` **bez kopii
  zapasowej** (klaster Nexusa nie ma procedury kopii — decyzja właściciela).
- Ograniczenia: `prompt=login` i `max_age` ignorowane; otwarty strumień SSE nie wygasa z tokenem.

## 8. Serwer Sync Nexus One (przedsionek działa)

Od 01.10.2026: `nexus-one-sync-przedsionek` na 127.0.0.1:8970 (`nexus-infra/sync/README.md`), tryb Sync
`nexus-account` — tokeny weryfikowane lokalnie przez JWKS przedsionka, `aud=nexus-one-sync`, zakres `nexus.sync`,
`sub` jako identyfikator danych; `POST /wewnetrzne/konta/<sub>/usun` z `X-Nexus-One-Sekret` (idempotentne, 204).
Sprawdzone przez Caddy: `/nexus-one/sync/health/ready` 200, `/v1/sync/command` bez tokenu 401, `/wewnetrzne/*` 404.

Warstwa zgodności tokenów Chromium (ADR-0050) w tym samym procesie: `POST oauth2/v4/token` (odświeżenie przez
`/oauth/token` Nexusa, łączenie równoległych odświeżeń tym samym tokenem), `GET oauth2/v1/userinfo`
(`/oauth/userinfo`), `POST o/oauth2/revoke` (wylogowanie, `/oauth/revoke`). Adresy Nexusa w jednostce przez
pętlę zwrotną 127.0.0.1:8950 (`NEXUS_TOKEN_URL`, `NEXUS_USERINFO_URL`, `NEXUS_REVOKE_URL`).

## 8a. Logowanie przeglądarki (ADR-0050)

chrome://nexus-signin → „Zaloguj kontem Nexus” → karta `/oauth/authorize` (PKCE S256, `state`, `nonce`,
`device_id` profilu, `device_name` „Nexus One · <system>”) → przeglądarka przejmuje powrót
`/oauth/nexus-one/callback`, sprawdza `state` i `iss`, wymienia kod, sprawdza ID token (`iss`, `aud`, `nonce`,
`exp`) → fraza synchronizacji → konto główne z Sync. Tokeny dostępu dostają wyłącznie konsumenci usług Nexusa.
Wystawca w budowie: `nexus_oidc_issuer`; na przedsionku `--nexus-oidc-issuer=https://test.danaco-nexus.pl`
z `--google-apis-url=https://test.danaco-nexus.pl/nexus-one/sync/` i
`--sync-url=https://test.danaco-nexus.pl/nexus-one/sync/v1/sync`.

## 9. Współpraca

1. Nexus potwierdza lub poprawia kontrakt (odpowiedź na wiadomość sesji Nexus One).
2. Nexus wdraża punkty z rozdz. 2 i 4 na przedsionku `test.danaco-nexus.pl` i podaje ścieżki.
3. Nexus One przełącza przeglądarkę i serwer Sync na tokeny Nexusa i testuje E2E na przedsionku.
4. Produkcja — każda strona swoim procesem wydań, po zgodzie właściciela.
