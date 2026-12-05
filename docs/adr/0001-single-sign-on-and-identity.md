<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/0001-single-sign-on-and-identity.md -->
<!-- Responsibility:   Documents 0001-single-sign-on-and-identity.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Jednolite logowanie i tożsamość

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków migracji, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Temat | jeden dostawca OIDC Nexus Home: OAuth 2.1, PKCE, ES256, JWKS; sesje przeglądarkowe, klucze urządzeń, tokeny aplikacji natywnych; MFA, passkeys, logowanie zewnętrzne, SSO organizacji; lista urządzeń i cofanie; SSO do Nextcloud i katalog OIDC Stalwarta; unieważnianie przy zmianie hasła (audyt 06); wygaszenie `nexus-mail-accounts` i kont `nexus-account` |
| Warstwa | fundament |
| Składnik wykonujący | `tozsamosc` — repozytorium `nexus-home/kod/konta` (identyfikator techniczny `identity`, `n = 1`, porty 9210–9219) |
| Dokumenty źródłowe | `docs/architecture/product-vision.md`; `docs/architecture/overview.md`, rozdziały „Rozstrzygnięcia wiążące (2026-10-04)”, „Tożsamość: jeden dostawca OIDC”, „Kontrakty wspólne”, „Decyzje architektoniczne (ADR)”, „Kontrola zgodności dokumentacji i kodu” i „Sprawy do decyzji właściciela”; `docs/architecture/ecosystem-structure.md`, rozdziały „Ścieżki użytkownika” i „Stan ujednolicenia plików”; plan wykonawczy `overview` (poza repozytorium), rozdziały „Stan dokumentów i ustalenia obowiązujące”, „Etapy wykonania”, „Kolejność składników i harmonogram”, „Ścieżka krytyczna”, „Potok repozytoriów” i „Obecny system i start bez migracji”; `docs/architecture/identity.md`; plan wykonawczy `identity` (poza repozytorium); `docs/architecture/mail.md`, decyzje „Katalog OIDC Nexus Home”, „Nazwa użytkownika w Stalwarcie = oświadczenie `nexus_mail_account`” i „Konto Stalwarta dla każdego konta Nexus Home”; `docs/architecture/memory.md` (punkt decyzji zgód); `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”; audyt `materialy/audyt/06-audyt-2026-10-03/` |
| Stan kodu źródłowego | `nexus-ai` `main` `1166b63a` (odczyt 2026-10-04); `nexus-one-1`; `nexus-mail/nexus-mail-accounts` |
| Data | 2026-10-04 |
| Relacja do `docs/architecture/identity.md` | ten dokument jest rozwiązaniem gotowym do wdrożenia: przyjmuje architekturę składnika, rozstrzyga sprawy, które składnik zostawił otwarte (brak źródła definicji oświadczenia adresu pocztowego, zgłoszony w `docs/architecture/overview.md`; uzgodnienie „oświadczenia adresu pocztowego” z `docs/architecture/ecosystem-structure.md`), i podaje stan ujednolicenia plików składnika z rozstrzygnięciami wiążącymi (rozdział „Stan ujednolicenia plików składników”) |

## Spis treści

1. Problem i wynik
2. Stan wyjściowy
3. Decyzje projektowe
4. Architektura
5. Interfejsy
6. Tokeny, zakresy i oświadczenia
7. Sesje, urządzenia, aplikacje natywne i cofanie
8. MFA, passkeys, logowanie zewnętrzne, SSO organizacji
9. SSO do Nextcloud, Stalwarta i Chromium Sync
10. Unieważnianie przy zmianie hasła i innych zdarzeniach bezpieczeństwa
11. Zdarzenia `identity.*`
12. Model danych
13. Usunięcie konta i eksport — styk z tożsamością
14. Migracja i okno przełączenia tożsamości, płatności i profilu Home
15. Wygaszenie `nexus-mail-accounts` i kont `nexus-account`
16. Wpływ na aplikacje i usługi
17. Stan ujednolicenia plików składników
18. Kroki wdrożenia, etapy dla klienta, nakład
19. Ryzyka
20. Sprawy do decyzji właściciela

---

## 1. Problem i wynik

| Dziś | Po wdrożeniu tego rozwiązania |
|---|---|
| Trzy systemy kont: dostawca OIDC Nexus AI (produkcja, bez MFA), `nexus-mail-accounts` (MFA i passkeys, tylko stos deweloperski, wystawca `accounts.danaco-nexus.pl`), `nexus-account` (pełny zestaw funkcji, na produkcji działa tylko serwer Sync) | Jeden dostawca: `nexus-identity`, wystawca `danaco-nexus.pl` (bez zmiany) |
| Dwie sesje w Nexus AI: `nexus_session` (administrator) i `nexus_portal` (klienci) | Jedna sesja dostawcy `__Host-nexus_id`; każda aplikacja ma własną sesję BFF zdobytą bez ponownego logowania |
| Usługi uwierzytelniają się sekretami współdzielonymi (`X-Nexus-Sekret` chmury, sekret HMAC usuwania Sync, `X-Nexus-One-Sekret`) | Klient `nexus-<id>-service`, `client_credentials` + `private_key_jwt`, token 5 min |
| Zmiana hasła nie cofa kluczy urządzeń bez sesji (audyt 06, ŚREDNI) | Zmiana hasła cofa wszystko poza bieżącym oknem lub urządzeniem; reset hasła cofa wszystko (rozdział „Unieważnianie przy zmianie hasła i innych zdarzeniach bezpieczeństwa”) |
| Brak MFA, passkeys, logowania Google/Microsoft/Apple/GitHub i SSO organizacji w produkcji | Wszystkie metody w `nexus-identity`, wspólne dla 10 aplikacji Free i 9 usług Premium |
| Nextcloud przez `forward_auth` z sekretem; Stalwart produkcji z katalogiem wewnętrznym i hasłami skrzynek | Nextcloud jako klient OIDC (`user_oidc`); Stalwart z katalogiem OIDC (`claimUsername` = `nexus_mail_account`) |

Kryterium całości: jedno konto Nexus Home otwiera Nexus Home, 10 aplikacji Free i — przy `nexus_plan=premium` — 9 usług Premium bez ponownego logowania; po oknie przełączenia tożsamości, płatności i profilu Home nikt nie loguje się ponownie; `nexus-mail-accounts` i funkcje kont `nexus-account` są zarchiwizowane (warunki wygaszenia, rozdział „Wygaszenie `nexus-mail-accounts` i kont `nexus-account`”).

---

## 2. Stan wyjściowy

### 2.1 Co dziś działa i co z tego bierzemy

| Element | Nexus AI (`backend/nexus/…`) | `nexus-mail-accounts` (`src/…`) | `nexus-account` (`service/src/…`) | W `nexus-identity` |
|---|---|---|---|---|
| Dostawca OIDC, kod + PKCE S256, rodziny refresh z wykrywaniem ponownego użycia | `oidc/serwis.py` (kod 60 s, refresh 30 dni — `TTL_KODU`, `TTL_ODSWIEZANIA`), `api/oidc.py` | `oidc/` (`oidc-provider`) | `tokens/`, `oauth/` | kod Nexus AI **przechodzi** z historią |
| Podpis ES256, JWKS | `oidc/tokeny.py` (access i ID 15 min), `oidc/klucze.py` (klucz aktywny od razu) | `signing_keys` ze stanami `next/current/retired` | `signing_keys` | kod Nexus AI + stany kluczy z `nexus-mail-accounts` (publikacja 24 h przed użyciem) |
| Hasła Argon2, licznik prób | `api/auth.py` (`LoginThrottle`), `portal/konta.py` | Argon2id, blokada po `LOGIN_MAX_FAILURES` | Argon2id, blokada 15 min po 10 próbach | kod Nexus AI + licznik w Valkey (audyt 06) |
| MFA (TOTP, kody zapasowe) | brak | `mfa/` | `auth/totp*` | implementacja w Pythonie; testy obu źródeł jako specyfikacja |
| Passkeys (WebAuthn L3) | brak | `mfa/webauthn*` | `auth/passkey*` | jak wyżej |
| Google, Microsoft, Apple, GitHub | brak | brak | `oauth/providers.ts` | jak wyżej |
| Organizacje, SSO OIDC/SAML, domena DNS TXT | brak (`oidc/zasady.py` — etap organizacji i SSO) | schemat bez przepływu | `organizations/sso.service.ts` | jak wyżej |
| Klucze urządzeń `nxd_` | `device_tokens` (3 aktywne, wszystkie właściciela instalacji) | — | — | przeniesione 1:1, bez wydawania nowych |
| Sync Chromium | — | — | `nexus-sync/*` (JWKS Nexusa) | zostaje w `nexus-one` jako serwer zasobów |

Dane produkcyjne do przeniesienia (migracja z Nexusa 1.0 — poza planem 2.0): 2 konta portalu + konto właściciela instalacji (`sub` `00000000-0000-0000-0000-0000000000a1`), 0 wierszy `oidc_*`, 3 klucze `nxd_`, 1 wpis kolejki `nexus_one_usuniecia_sync`. `nexus-mail-accounts` i `nexus-account` nie mają kont produkcyjnych.

### 2.2 Błędy audytu 06 w zakresie tego rozwiązania

| Nr | Błąd (waga) | Gdzie naprawiany |
|---|---|---|
| 1 | Czas odpowiedzi logowania zdradza istnienie konta (ŚREDNI) | krok „Naprawy audytu 06 — 7 błędów logowania i sesji” |
| 2 | Licznik prób tylko po adresie IP (ŚREDNI) | krok „Naprawy audytu 06 — 7 błędów logowania i sesji” |
| 3 | Zmiana hasła nie unieważnia kluczy urządzeń; klucz bez terminu i bez limitu (ŚREDNI) | kroki „Naprawy audytu 06 — 7 błędów logowania i sesji”, „Tokeny aplikacji natywnych” i rozdział „Unieważnianie przy zmianie hasła i innych zdarzeniach bezpieczeństwa” |
| 4 | Odzyskiwanie hasła zdradza istnienie konta (NISKI) | krok „Naprawy audytu 06 — 7 błędów logowania i sesji” |
| 5 | Słownik licznika rośnie bez ograniczeń (NISKI) | krok „Naprawy audytu 06 — 7 błędów logowania i sesji” |
| 6 | Usunięcie konta kasuje rekord przed danymi i sesjami (ŚREDNI) | kroki „Naprawy audytu 06 — 7 błędów logowania i sesji”, „Procedura usunięcia konta” |
| 7 | `/api/auth/me` dla konta bez rekordu zwraca dane administratora (NISKI) | krok „Naprawy audytu 06 — 7 błędów logowania i sesji” |
| 8 | Usunięcie konta bez zatrzymania przebiegów agenta (NISKI) | krok „Procedura usunięcia konta” |
| 9 | Usuwanie danych Sync do niewłaściwej usługi, 404 jako sukces (WYSOKI) | krok „Procedura usunięcia konta” |
| 10 | Porzucenie usunięcia Sync po 40 próbach (ŚREDNI) | krok „Procedura usunięcia konta” |
| — | Przedsionek bez izolacji (to samo konto, superużytkownik PostgreSQL, Valkey bez hasła) (WYSOKI) | krok „Repozytorium `nexus-identity`” (konta `nexus-identity-test`, `nexus-identity-przedsionek`, osobne role, ACL Valkey) |
| — | Test dymny bez logowania (ŚREDNI) | krok „Wydanie” planu `tozsamosc` (`smoke.login` w manifeście artefaktu) |

---

## 3. Decyzje projektowe

| Nr | Decyzja | Uzasadnienie | Odrzucone warianty |
|---|---|---|---|
| 1 | `nexus-identity` w Pythonie 3.12 / FastAPI / SQLAlchemy 2 / Alembic / PostgreSQL 18 / Valkey, na kodzie Nexus AI | kod jest produkcyjny dla Nexus One (ADR-0050); ten sam stos co pozostałe backendy Pythona; zmiana stosu zrywa ciągłość | `nexus-mail-accounts` (NestJS + `oidc-provider`) jako baza — wymagałby przeniesienia Nexus One na nowego dostawcę i nowe skróty tokenów |
| 2 | Wystawca `danaco-nexus.pl`, trasy `/.well-known/*` i `/oauth/*` bez zmian | wbudowane w Nexus One (`DANACO_NEXUS_2_ISSUER`, `nexus-sync/config.ts`); zmiana wystawcy wylogowałaby przeglądarki | `accounts.danaco-nexus.pl` (ADR-0008 Nexus Mail) — tylko jako przyszła migracja z podwójnym JWKS (sprawa „Docelowy wystawca”) |
| 3 | OAuth 2.1: wyłącznie kod + PKCE S256; bez implicit i hasła; `iss` w odpowiedzi (RFC 9207); `resource` (RFC 8707); revoke (RFC 7009); introspect (RFC 7662, tylko usługi); metadane (RFC 8414); aplikacje natywne (RFC 8252); `private_key_jwt` (RFC 7523); wymiana tokenu (RFC 8693, tylko warstwa 3) | wymóg tematu; spójne z kodem dzisiejszym | — |
| 4 | Rotacja kluczy ES256: klucz `next` w JWKS ≥ 24 h przed pierwszym podpisem; `retired` w JWKS 24 h po wycofaniu; rotacja planowa co 90 dni | Stalwart pobiera JWKS dla nieznanego `kid` dopiero po ≥ 300 s; 24 h pokrywa pamięć JWKS wszystkich serwerów zasobów i 15 min życia tokenu | podpis nowym kluczem od razu (dzisiejsze `oidc/klucze.py`) |
| 5 | Ekrany `/zaloguj*` buduje `nexus-home`, podaje Caddy na hoście wystawcy; `nexus-identity` nie ma interfejsu, tylko API interakcji i ciasteczko `__Host-nexus_id` | jeden system interfejsu konta; to samo pochodzenie dla ciasteczka i API; zgodne z `docs/architecture/home.md` 2.8 | ekrany w `nexus-identity` (`/logowanie…`, wersja 2) |
| 6 | Każda aplikacja przeglądarkowa jest poufnym klientem BFF `nexus-<id>-web` z `private_key_jwt`; tokeny tylko w backendzie; brak publicznych klientów SPA | tokeny poza magazynem przeglądarki (XSS); jednolite cofanie przez `identity.session.revoked` | klienci SPA z tokenami w pamięci przeglądarki |
| 7 | Zakresy wewnętrzne: jeden `nexus.<id>.internal` na serwer zasobów; najmniejsze uprawnienie przez listę `x-nexus-clients` przy każdej trasie OpenAPI (klient spoza listy — `403 brak-uprawnien`, `reason=client_not_allowed`) | rozstrzygnięcie wiążące „Tokeny”; jedna reguła sprawdzana biblioteką `nexus-identity-client` | zakresy drobne `nexus.<id>.internal` (wycofane) |
| 8 | **Oświadczenie konta pocztowego: `nexus_mail_account`** (adres skrzynki albo adres techniczny `u<sub bez myślników>@accounts.nexus.invalid`) w każdym tokenie z `aud` `nexus-mail`; `nexus_mailbox` (adres skrzynki, tylko gdy istnieje) zostaje oświadczeniem do wyświetlania; token z `aud` `nexus-mail` dostaje **każde aktywne konto** | zamyka sprawę braku źródła definicji oświadczenia adresu pocztowego (`docs/architecture/overview.md`) i uzgodnienie „oświadczenia adresu pocztowego” (`docs/architecture/ecosystem-structure.md`). Calendar i Contacts działają w Free bez skrzynki i łączą się ze Stalwartem tym samym kontem (`docs/architecture/mail.md`, decyzje „Nazwa użytkownika w Stalwarcie = oświadczenie `nexus_mail_account`” i „Konto Stalwarta dla każdego konta Nexus Home”); identity wylicza wartość z `accounts.mailbox_address` albo `sub` — bez nowej kolumny | `claimUsername` = `nexus_mailbox` z odmową `invalid_target` bez skrzynki — łamie działanie Calendar/Contacts w Free |
| 9 | Zakres aplikacji `nexus.<id>` w tokenie użytkownika obejmuje zakresy wąskie: dla `aud` danej aplikacji identity wypisuje w `scope` także `nexus.<id>.read` i `nexus.<id>.write`; wymiana tokenu (warstwa 3) daje wyłącznie zakres wąski z decyzji zgody | Stalwart (`requireScopes` = [`nexus.mail.write`], `docs/architecture/mail.md`, decyzja „Katalog OIDC Nexus Home”) przyjmuje wtedy tokeny użytkownika i tokeny wymienione bez względu na to, czy lista oznacza „wszystkie”, czy „dowolny”; katalog zakresów `nexus-entitlements` bez zmian | osobny zestaw zakresów dla Stalwarta |
| 10 | Limit urządzeń: przekroczenie `home.devices` — `429 limit-planu` (problem+json z `limit_name=home.devices`, `limit`, `used`, `requested`, `upgrade_url`, `devices`) | rozstrzygnięcie wiążące „Błędy HTTP” (`limit-planu` = 429); w plikach składnika jest 402 — do poprawy (rozdział „Stan ujednolicenia plików składników”) | 402 |
| 11 | Wymiana tokenu: przed wydaniem identity woła punkt decyzji zgód `POST /api/memory/v1/internal/grants/authorize`; token zawiera `act.sub`, `run_id`, `grant_id`; do wydania `nexus-memory` — decyzja z tabeli `consents` | `docs/architecture/overview.md` 10.3 i ADR 9; Memory jest jedynym wystawcą zgód | zgody w identity na stałe |
| 12 | Klucze `nxd_`: przeniesione 1:1, ważne do wygaszenia (warunek wygaszenia kluczy `nxd_`), **wygasają po 90 dniach bez użycia**; identity nie wydaje nowych | audyt 06 pkt 3 („termin ważności odnawiany przy użyciu, np. 90 dni bezczynności”); dziś wszystkie 3 klucze należą do właściciela instalacji | klucze bez terminu do wygaszenia kluczy `nxd_` |
| 13 | Zmiana hasła cofa: sesje przeglądarkowe, rodziny tokenów (BFF i natywne), klucze `nxd_`, hasła aplikacji Nextcloud i Stalwarta — wszystko poza bieżącym oknem/urządzeniem; reset hasła cofa wszystko (rozdział „Unieważnianie przy zmianie hasła i innych zdarzeniach bezpieczeństwa”) | audyt 06 pkt 3; rekomendacja w sprawie „Cofanie przy zmianie hasła” | cofanie tylko kluczy z sesją okna (dzisiejsze zachowanie z commita `29a007c1`) |
| 14 | Plan w tokenie przepisywany z migawki `nexus-billing` bez przeliczania (`nexus_plan`, `nexus_active`, `nexus_tier`, `nexus_org`, `nexus_ent_v`); przy braku migawki ≤ 24 h: `free`, `nexus_active` z danych konta | jedno źródło prawdy o planie (rozstrzygnięcie wiążące „Uprawnienia Free/Premium”); Nexus One działa dalej dla kont Free przy awarii billing | logika planu w identity (dzisiejsze `oidc/roszczenia.py`) |
| 15 | Identity od pierwszego wydania na własnej bazie `nexus_identity`; dane w oknie przełączenia tożsamości, płatności i profilu Home skryptem bazodanowym `nexus-platform/migrations/tozsamosc` (skróty 1:1) | 2 konta i 0 rodzin OIDC na produkcji; faza „na tabelach Nexus AI” wymagałaby stałej roli z dostępem do cudzej bazy | faza „w miejscu”; API importu `/api/identity/v1/internal/import/*` |
| 16 | Biblioteki Pythona dla MFA, WebAuthn i SAML wybierane w kroku „Repozytorium `nexus-identity`” po sprawdzeniu w zainstalowanej wersji; kandydaci: `pyotp` (TOTP), `webauthn` (py_webauthn), `pysaml2` albo `python3-saml`; OIDC dostawców zewnętrznych na `authlib` albo `httpx` + weryfikacja `joserfc`/`jwcrypto` | zakaz dopisywania nieweryfikowanych zależności; wybór zapisany w rejestrze decyzji repozytorium i przypięty w `uv.lock` | własna implementacja WebAuthn/SAML |
| 17 | Serwer Sync Nexus One przechodzi na `@nexus/identity-client` (JWKS + lista cofnięć `identity:cofniete:<sid>`) w kroku `one`, który przenosi go na tokeny usług (warunek wygaszenia: tryb serwera Sync przeniesiony do `nexus-one`) | cofnięcie natychmiastowe zamiast ≤ 15 min; ten sam pakiet co w pozostałych aplikacjach | zostawienie samego JWKS (`nexus-token.guard.ts`) — dopuszczalne do czasu kroku `one` |

---

## 4. Architektura

### 4.1 Miejsce w ekosystemie

```mermaid
flowchart LR
  subgraph Klienci
    B[Przeglądarka]
    N1[Nexus One desktop / Android]
    NA[Aplikacje natywne<br/>Nexus AI, Nexus Mail]
  end
  subgraph Host wystawcy danaco-nexus.pl
    Z["/zaloguj* (pliki nexus-home)"]
    I["nexus-identity<br/>/.well-known, /oauth, /api/identity/v1<br/>127.0.0.1:<port>"]
    II["port wewnętrzny 9211<br/>/api/identity/v1/internal, /metrics"]
  end
  subgraph Aplikacje
    BFF["BFF aplikacji<br/>nexus-<id>-web"]
    SVC["usługi<br/>nexus-<id>-service"]
  end
  BL[nexus-billing<br/>migawka uprawnień]
  MEM[nexus-memory<br/>punkt decyzji zgód]
  AG[nexus-agent<br/>stop-runs]
  ST[Stalwart<br/>katalog OIDC]
  NC[Nextcloud<br/>user_oidc]
  SY[Serwer Sync<br/>nexus-one]
  V[(Valkey<br/>identity:*)]
  P[(PostgreSQL<br/>nexus_identity)]
  B --> Z --> I
  B --> BFF -->|kod + PKCE, private_key_jwt| I
  N1 -->|kod + PKCE, RFC 8252| I
  NA -->|kod + PKCE, RFC 8252| I
  SVC -->|client_credentials| I
  SVC --> II
  I --> P
  I --> V
  II -->|entitlements, reservations, usage| BL
  BL -->|billing.entitlements.changed| I
  I -->|grants/authorize przy wymianie| MEM
  I -->|stop-runs przy usuwaniu| AG
  ST -->|JWKS| I
  NC -->|discovery, token| I
  SY -->|JWKS, Gaia → /oauth| I
```

### 4.2 Repozytorium `nexus-identity`

| Katalog | Odpowiedzialność | Źródło |
|---|---|---|
| `apps/api/src/nexus_identity/oauth/` | `authorize`, `token`, `revoke`, `introspect`, `end-session`, wymiana tokenu, rodziny | `oidc/serwis.py`, `api/oidc.py` (przechodzą) |
| `tokens/`, `keys/` | JWT ES256, weryfikacja, magazyn kluczy ze stanami `next`/`current`/`retired` | `oidc/tokeny.py`, `oidc/klucze.py` (przechodzą ze zmianą stanów) |
| `clients/` | rejestr klientów i serwerów zasobów, `private_key_jwt`, `client_assertion_jti` | nowe; zastępuje stały wykaz `oidc/klienci.py` |
| `claims/` | oświadczenia konta i planu, klient `nexus-billing`, `nexus_mail_account` | `oidc/roszczenia.py` (przepisany na migawkę) |
| `accounts/`, `login/`, `recovery/`, `interactions/` | rejestracja, konta próbne, hasło, licznik prób, wyzwania MFA, odzyskiwanie, API ekranów `/zaloguj` | `portal/konta.py`, `api/auth.py`, `api/modules/portal.py` w. 660–949 |
| `mfa/`, `passkeys/`, `external/`, `organizations/`, `sso/` | TOTP, kody zapasowe, WebAuthn, Google/Microsoft/Apple/GitHub, organizacje, SSO OIDC/SAML | nowe; specyfikacja z testów `nexus-mail-accounts` i `nexus-account` |
| `devices/` | urządzenia OIDC, `device_keys`, limit `home.devices`, lista i cofanie | `api/modules/urzadzenia.py`, `oidc/serwis.py:_urzadzenie` |
| `deletion/`, `exports/` | procedura usunięcia i eksportu (koordynacja, potwierdzenia, części) | `usuwanie_konta.py` (część sterująca) |
| `admin/` | trasy operatora `/api/identity/v1/internal/admin/*` | nowe |
| `events/`, `security_log/` | `event_outbox`, odbiór `billing.*` i `home.preferences.changed`, `security_events` | nowe |
| `forward_auth/` | przejściowe SSO Nextcloud | `api/auth.py` `/sso` |
| `worker.py` | przekaźnik `event_outbox`, ponowienia usunięć, rotacja kluczy, sprzątanie, wygasanie `nxd_` po 90 dniach | `oidc/serwis.py:sprzataj` + nowe |
| `packages/nexus-identity-client`, `packages/identity-client-ts` | weryfikacja JWT z JWKS, lista cofnięć, `x-nexus-clients`, token usługi z pamięcią, introspekcja `nxd_` | `oidc/tokeny.py:wymagaj_tokenu`, `api/auth.py:require_session`, `device_session` (wydzielone) |
| `clients/clients.json`, `resources.json`, `deletion-consumers.json` | zasiew rejestru (źródło prawdy, wczytywane przy migracji) | nowe |

### 4.3 Procesy, porty, środowiska

| Element | Produkcja | Przedsionek składnika | Przedsionek ekosystemu |
|---|---|---|---|
| Jednostki systemd | `danaco-nexus-identity`, `danaco-nexus-identity-worker` | `danaco-nexus-identity-przedsionek`, `danaco-nexus-identity-worker-przedsionek` | `danaco-nexus-identity-test`, `danaco-nexus-identity-worker-test` |
| Konto systemowe | `nexus-identity` (UID 1101) | `nexus-identity-przedsionek` (UID 1301) | `nexus-identity-test` (UID 1201) |
| Port API / wewnętrzny | 9210 / 9211 | 9215 / 9216 | 9217 / 9218 |
| Baza | `nexus_identity` (role `nexus_identity_app`, `nexus_identity_migrator`) na 5436 | `nexus_identity_przedsionek` na 5434 | `nexus_identity_test` na 5434 |
| Valkey | użytkownik ACL `nexus_identity`, prefiks `identity:` | osobna instancja z hasłem, prefiks `przedsionek:identity:` | `test:identity:` |
| Wystawca | `danaco-nexus.pl` | `https://identity.przedsionek.danaco-nexus.pl` | `https://test.danaco-nexus.pl` |
| Klucze podpisu | `<srod>/identity/sekrety/oidc-klucze/<kid>.pem` (0600, katalog 0700) + `<kid>.state` | osobne | osobne |
| Kolejność startu | identity przed Stalwartem (`After=identity` w jednostce Stalwarta) — Stalwart pobiera discovery przy starcie | — | — |

Caddy (z rejestru `nexus-platform/uslugi/skladniki.json`, polecenie `nexus-platform caddy renderuj`): `/.well-known/openid-configuration`, `/.well-known/oauth-authorization-server`, `/.well-known/jwks.json`, `/.well-known/apple-developer-domain-association.txt`, `/oauth/*`, `/api/identity/v1/*` — 127.0.0.1:<port>; `/zaloguj*` — pliki `nexus-home`; port 9211 nie jest publikowany. Nagłówki: `Cache-Control: no-store` dla `/oauth/*` i `/api/identity/v1/*`, HSTS także na odpowiedziach 401.

---

## 5. Interfejsy

Pełna specyfikacja tras: `docs/architecture/identity.md` A.4. Poniżej obowiązujący zakres z poprawkami z rozdziału „Decyzje projektowe”.

### 5.1 Protokół OIDC/OAuth (port 9210, bez prefiksu `/api`)

| Metoda | Ścieżka | Zmiana względem dziś |
|---|---|---|
| GET | `/.well-known/openid-configuration` | dopisać `client_credentials`, `token-exchange`, `private_key_jwt`, `introspection_endpoint`, `claims_supported` (`nexus_plan`, `nexus_active`, `nexus_tier`, `nexus_org`, `nexus_ent_v`, `nexus_mail_account`, `nexus_mailbox`, `amr`, `acr`), `authorization_response_iss_parameter_supported=true` |
| GET | `/.well-known/oauth-authorization-server` | nowe (RFC 8414) |
| GET | `/.well-known/jwks.json` | klucze `next` + `current` + `retired`; `Cache-Control: max-age=300` |
| GET | `/oauth/authorize` | `prompt` ∈ {`none`, `login`, `consent`, `create`}, `max_age`, `acr_values=urn:nexus:acr:mfa`, `resource`, `device_id`, `device_name`; brak sesji — `302 /zaloguj?interakcja=<id>` (`prompt=create` — `/zaloguj/rejestracja?interakcja=<id>`) |
| POST | `/oauth/token` | dopisać `client_credentials`, `urn:ietf:params:oauth:grant-type:token-exchange`, uwierzytelnienie `private_key_jwt` (wyjątek `client_secret_basic` tylko `nexus-cloud-web`) |
| GET, POST | `/oauth/userinfo` | CORS dla pochodzeń z rejestru aplikacji |
| POST | `/oauth/revoke` | bez zmian (RFC 7009, unieważnia rodzinę) |
| POST | `/oauth/introspect` | nowe; wyłącznie tokeny usług z `nexus.identity.internal`, klient na liście `x-nexus-clients` (`nexus-ai-service`, `nexus-mail-service`); `token_type_hint=nxd` dla kluczy urządzeń |
| GET, POST | `/oauth/end-session` | kończy `__Host-nexus_id` i rodziny klientów BFF tej sesji |
| GET | `/oauth/nexus-one/callback`, `/oauth/nexus-one/android` | bez zmian |

Błędy tras `/oauth/*`: RFC 6749 §5.2 (wymóg protokołu); pozostałe trasy: RFC 9457.

### 5.2 API interakcji dla ekranów `/zaloguj*` (sesja `__Host-nexus_id`, `X-Nexus-Request: 1` + `Origin` dla `POST`/`DELETE`)

| Grupa | Trasy |
|---|---|
| Interakcja | `GET /api/identity/v1/interactions/{id}` (kroki: `password`, `mfa`, `enroll_mfa`, `consent`, `device_limit`); `POST …/{id}/consent`, `…/{id}/continue`, `…/{id}/abort`, `…/{id}/devices/{device_id}/revoke` |
| Rejestracja | `POST /api/identity/v1/registrations` (`Idempotency-Key` obowiązkowy; `source` — `signup_context`), `…/registrations/verify`, `…/registrations/verify/resend`, `POST /api/identity/v1/trial-accounts` |
| Logowanie | `POST /api/identity/v1/sessions` (hasło; zawsze dwie weryfikacje Argon2), `…/sessions/mfa/totp`, `…/sessions/mfa/recovery-code`, `…/sessions/mfa/passkey/options`, `…/sessions/mfa/passkey`, `…/sessions/passkey/options`, `…/sessions/passkey`, `…/sessions/mfa/enroll/totp`; `GET`/`DELETE /api/identity/v1/sessions/current` |
| Zewnętrzni i SSO | `GET /api/identity/v1/external/providers`, `GET …/external/{provider}/start`, `GET|POST …/external/{provider}/callback`; `POST /api/identity/v1/sso/discover`, `GET …/sso/{connection_id}/start`, `GET …/sso/{connection_id}/oidc/callback`, `POST …/sso/{connection_id}/saml/acs`, `GET …/sso/{connection_id}/saml/metadata` |
| Odzyskiwanie | `POST /api/identity/v1/password-resets` (odpowiedź przed wysyłką poczty), `…/password-resets/complete`, `POST /api/identity/v1/email-changes/confirm` |
| Stan usunięcia | `GET /api/identity/v1/deletions/{deletion_id}` |

Odpowiedź kroku: `200 {"next": "<krok>", …}` albo `200 {"redirect_to": "<adres>"}`. Limit urządzeń na `continue`: `429` problem+json `limit-planu` (decyzja „Limit urządzeń”).

### 5.3 API konta `/api/identity/v1/me*` (Bearer, `aud` `nexus-identity`, zakres `nexus.identity`; wywołuje BFF Nexus Home)

| Obszar | Trasy | Świeże uwierzytelnienie (`auth_time` ≤ 600 s) |
|---|---|---|
| Tożsamość | `GET`, `PATCH /api/identity/v1/me` (`locale`, `time_zone`, `company` — `422`; właścicielem jest Nexus Home) | — |
| Hasło, adres | `POST /me/password`, `POST /me/email` | tak |
| MFA | `GET /me/mfa`; `POST /me/mfa/totp`, `POST /me/mfa/totp/confirm`, `DELETE /me/mfa/totp`, `POST /me/mfa/recovery-codes` | tak (poza `GET` i `confirm`) |
| Passkeys | `GET /me/passkeys`, `POST /me/passkeys/options`, `POST /me/passkeys`, `PATCH`/`DELETE /me/passkeys/{id}` | tak dla `options` i `DELETE` |
| Konta zewnętrzne | `GET /me/external-identities`, `GET …/{provider}/link`, `DELETE …/{provider}` (`409 konflikt`, gdy to jedyna metoda logowania) | tak dla `link` i `DELETE` |
| Sesje | `GET /me/sessions`, `DELETE /me/sessions/{id}`, `POST /me/sessions/revoke-others` | — |
| Urządzenia | `GET /me/devices` (lista łączna `devices` + `device_keys`: `id`, `kind`, `credential_type`, `name`, `client_id`, `created_at`, `last_seen_at`, `counts_to_limit`), `PATCH`/`DELETE /me/devices/{id}` | — |
| Zgody | `GET /me/consents`, `DELETE /me/consents/{client_id}` | — |
| Dziennik | `GET /me/security-events?limit=&cursor=` | — |
| Eksport, usunięcie | `POST /me/exports`, `POST /me/deletion` (`USUWAM`, `Idempotency-Key`), `GET /me/deletion` | tak |

Brak świeżego uwierzytelnienia — `401 wymagane-logowanie` z `reason=reauthentication`, `max_age: 600`, `login_url`; klient ponawia przez `/oauth/authorize?prompt=login&max_age=600`.

### 5.4 Organizacje (`aud` `nexus-identity`, zakres `nexus.identity`)

`GET|POST /api/identity/v1/organizations`; `GET|PATCH|DELETE …/organizations/{id}`; `PUT …/{id}/domain`, `POST …/{id}/domain/verify`; `GET|POST …/{id}/members`, `PATCH|DELETE …/{id}/members/{sub}`; `GET|POST …/{id}/sso`, `PATCH|DELETE …/{id}/sso/{connection_id}`. Organizacje wyłącznie dla kont planu Business z tej samej domeny (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”); zaproszenia do przestrzeni — `nexus-workspace`.

### 5.5 API wewnętrzne (port 9211, token usługi `aud` `nexus-identity`, zakres `nexus.identity.internal`, lista `x-nexus-clients`)

| Metoda | Ścieżka | `x-nexus-clients` |
|---|---|---|
| GET | `/api/identity/v1/internal/accounts/{sub}` | każdy `nexus-<id>-service`, `nexus-platform-service` |
| POST | `/api/identity/v1/internal/accounts/lookup` (do 100 adresów) | `nexus-mail-service`, `nexus-contacts-service` |
| PUT | `/api/identity/v1/internal/accounts/{sub}/mailbox` (adres albo `null`; `409 konflikt` przy zajętym) | `nexus-mail-service` |
| POST | `/api/identity/v1/internal/deletions/{sub}/receipts/{skladnik}` | `service_client_id` odbiorcy z `deletion_consumers` |
| PUT | `/api/identity/v1/internal/exports/{id}/parts/{skladnik}` | `service_client_id` odbiorcy |
| POST | `/oauth/token` z `grant_type=…token-exchange` | `nexus-agent-service`, `nexus-memory-service`, `nexus-agents-service` |
| POST | `/oauth/introspect` | `nexus-ai-service`, `nexus-mail-service` |
| `*` | `/api/identity/v1/internal/admin/*` (nagłówek `X-Nexus-Operator`, treść `{"reason"}`) | `nexus-platform-service` |
| GET, POST | `/api/identity/v1/internal/queues*` (`deletion_receipts`, `event_outbox`) | `nexus-platform-service` |
| GET | `/health/live`, `/health/ready?rodzaj=lekka|ciezka` (port HTTP usługi), `/metrics` (9211) | bez tokenu; nagłówki proxy — 403 |

Trasy operatora: `GET …/admin/accounts?q=`, `GET …/admin/accounts/{sub}?include=devices,security_events,mfa`, `POST …/{sub}/disable`, `…/enable`, `…/revoke-sessions`, `…/mfa/reset`, `PUT …/{sub}/mailbox-address`, `POST …/{sub}/deletion`, `GET …/{sub}/security-events`, `GET …/admin/deletions?status=delivering&older_than=`, `GET|PUT …/admin/clients[/{client_id}]`, `POST …/admin/signing-keys/rotate`. Operator nie zresetuje własnego MFA ani nie zablokuje własnego konta (`403`).

### 5.6 Trasy, które identity wywołuje

| Trasa | Składnik | Token (`client_id`, `aud`, zakres) | Kiedy |
|---|---|---|---|
| `GET /api/billing/v1/entitlements/{sub}` (port wewnętrzny 9231, `If-None-Match`) | `nexus-billing` | `nexus-identity-service`, `nexus-billing`, `nexus.billing.internal` | brak migawki w Valkey (TTL 300 s) |
| `POST /api/billing/v1/internal/entitlements/lookups` | `nexus-billing` | jak wyżej | rozgrzewanie po starcie, kontrola po oknie przełączenia tożsamości, płatności i profilu Home |
| `POST /api/billing/v1/internal/entitlements/{sub}/reservations`, `…/{id}/commit`, `DELETE …/{id}` | `nexus-billing` | jak wyżej | nowa instalacja (`home.devices`) |
| `PUT /api/billing/v1/internal/entitlements/{sub}/usage/home.devices` | `nexus-billing` | jak wyżej | po cofnięciu urządzenia lub klucza |
| `GET /api/billing/v1/internal/org-subscriptions/{org_id}` | `nexus-billing` | jak wyżej | rozwiązanie organizacji |
| `GET /api/home/v1/internal/accounts/{sub}/preferences` | `nexus-home` | `nexus-identity-service`, `nexus-home`, `nexus.home.internal` | brak kopii `locale`/`time_zone` |
| `GET /api/platform/v1/internal/operator-roles/{sub}` | `nexus-platform` | `nexus-identity-service`, `nexus-platform`, `nexus.platform.internal` | zakres `nexus.platform` przy `/authorize`, wymianie kodu i odświeżeniu |
| `POST /api/memory/v1/internal/grants/authorize` | `nexus-memory` | `nexus-identity-service`, `nexus-memory`, `nexus.memory.internal` | każda wymiana tokenu (decyzja „Wymiana tokenu”) |
| `POST /api/agent/v1/internal/accounts/{sub}/stop-runs` | `nexus-agent` | `nexus-identity-service`, `nexus-agent`, `nexus.agent.internal` | usunięcie konta |
| `GET /api/cloud/v1/internal/accounts/{sub}` | `nexus-cloud` | `nexus-identity-service`, `nexus-cloud`, `nexus.cloud.internal` | przejściowy `forward_auth` |

---

## 6. Tokeny, zakresy i oświadczenia

### 6.1 Rodzaje tokenów i czasy życia

| Element | Czas | Uwagi |
|---|---|---|
| Kod autoryzacji | 60 s, jednorazowy | ponowne użycie unieważnia rodzinę (`reason=code_reuse`) |
| Access token użytkownika (`typ` `at+jwt`) | 15 min | bez zmiany dla Nexus One i Sync |
| ID token | 15 min | `aud` = `client_id`, `azp`, `nonce`, `auth_time`, `sid`, `amr`, `acr` |
| Refresh — klienci natywni i Nexus One | 30 dni przesuwne, rotacja przy każdym użyciu | wiązany z `devices` |
| Refresh — klienci BFF `*-web` | 24 h przesuwne, nie dłużej niż sesja `__Host-nexus_id` | wylogowanie u dostawcy kończy wszystkie aplikacje webowe |
| Refresh — `nexus-platform-operator` | 8 h bezwzględnie | panel tylko przez tunel SSH (`docs/architecture/platform.md`, rozdział „Sieć prywatna i dostępność panelu operatora”, krok „Dostęp do panelu operatora”) |
| Token usługi | 5 min, bez refresh, jeden `aud` | `sub` = `client_id` |
| Token wymieniony | ≤ 5 min i ≤ `exp` tokenu podmiotu | `act.sub`, `run_id`, `grant_id` |
| Sesja `__Host-nexus_id` | 30 dni bezwzględnie, 7 dni bezczynności | jak dziś `portal/konta.py:46-49` |
| Świeże uwierzytelnienie | 600 s | — |
| Wyzwanie MFA | 5 min, 5 błędów | — |
| Interakcja `/authorize` | 15 min | — |
| Klucz `nxd_` | do cofnięcia, 90 dni bez użycia albo warunek wygaszenia kluczy `nxd_` | decyzja „Klucze `nxd_`” |

### 6.2 Access token użytkownika — oświadczenia

| Oświadczenie | Źródło | Uwagi |
|---|---|---|
| `iss`, `sub`, `aud`, `client_id`, `scope`, `sid`, `jti`, `iat`, `exp`, `auth_time` | identity | `sub` = `accounts.id` = dzisiejsze `portal_users.id`; `sid` = `token_families.id` |
| `acr` | identity | `urn:nexus:acr:pwd` albo `urn:nexus:acr:mfa` |
| `amr` (RFC 8176) | identity | hasło `[pwd]`; + TOTP/kod `[pwd, otp, mfa]`; + passkey `[pwd, hwk, mfa]`; passkey z UV `[hwk, user, mfa]`; zewnętrzni i SSO `[fed]` |
| `nexus_plan`, `nexus_active`, `nexus_tier`, `nexus_org`, `nexus_ent_v` | migawka `nexus-billing` (decyzja „Plan w tokenie przepisywany z migawki `nexus-billing` bez przeliczania”) | `nexus_plan` ∈ {`free`, `premium`} dopiero po wydaniu Nexus One czytającej `nexus_tier` (dziś kod planu handlowego) |
| `nexus_mail_account` | identity: `accounts.mailbox_address` albo `u<sub bez myślników>@accounts.nexus.invalid` | tylko gdy `aud` zawiera `nexus-mail`; każde aktywne konto (decyzja „Oświadczenie konta pocztowego: `nexus_mail_account`”) |
| `nexus_mailbox` | `accounts.mailbox_address` | tylko gdy `aud` zawiera `nexus-mail` i skrzynka istnieje |

### 6.3 Zakresy

| Rodzaj | Wartości | Reguła przyznania |
|---|---|---|
| Standardowe | `openid`, `profile`, `email`, `offline_access` | `offline_access` warunkiem refresh tokenu |
| Fundament | `nexus.home`, `nexus.identity`, `nexus.billing`; `nexus.platform` (operator) | `nexus.platform` tylko przy `amr` z `mfa`/`hwk` i wpisie `operator_roles` (bez pamięci podręcznej) |
| Aplikacje Free | `nexus.<id>` (`nexus.mail`, `nexus.one`, `nexus.cloud`, `nexus.photos`, `nexus.calendar`, `nexus.contacts`, `nexus.password`, `nexus.wallet`, `nexus.chat`, `nexus.search`); wąskie `nexus.<id>.read`, `nexus.<id>.write`; Nexus One: `nexus.one.sync`, `nexus.one.policy` | dla `nexus_active=true`; identity rozwija `nexus.<id>` o wąskie w tokenie z `aud` `nexus-<id>` (decyzja „Zakres aplikacji w tokenie użytkownika obejmuje zakresy wąskie”) |
| Premium | `nexus.agent`, `nexus.ai`, `nexus.memory`, `nexus.workspace`, `nexus.builder`, `nexus.studio`, `nexus.video`, `nexus.audio`, `nexus.agents` | tylko `nexus_plan=premium` |
| Wewnętrzne | `nexus.<id>.internal` | tylko tokeny usług; w żądaniu klienta użytkownika — `invalid_scope` |
| Aliasy przejściowe (≥ 180 dni) | `nexus.sync` ≡ `nexus.one.sync`, `nexus.browser_policy` ≡ `nexus.one.policy`, `nexus.assistant` ≡ `nexus.agent`; `aud` `nexus-one-sync` i `nexus-api` | do wygaśnięcia ostatniej wersji Nexus One, która ich żąda |

Wzór: `zakresy_tokenu = żądane ∩ allowed_scopes(klient) ∩ dozwolone(nexus_plan, nexus_active)`; liczony przy `/authorize`, wymianie kodu i **każdym odświeżeniu** — spadek planu zawęża zakres następnego access tokenu bez wylogowania. Katalog `dozwolone` jest w bibliotece `nexus-entitlements` (właściciel: `platnosci`, część „Model uprawnień Free/Premium”; temat: rozstrzygnięcie „Model uprawnień Free/Premium”).

### 6.4 Wymiana tokenu RFC 8693 (warstwa 3)

| Element | Wartość |
|---|---|
| Żądanie | `POST /oauth/token`, `grant_type=urn:ietf:params:oauth:grant-type:token-exchange`, `subject_token` (access token użytkownika z `nexus.agent`), `actor_token` (token usługi Premium), `audience=nexus-<id aplikacji Free>`, `scope=nexus.<id>.read|write` |
| Warunki | migawka `nexus_plan=premium` ∧ `nexus_active=true` (inaczej `400 invalid_target`); `POST /api/memory/v1/internal/grants/authorize` — `allow` (inaczej `400 invalid_scope`); klient aktora na liście `x-nexus-clients` (inaczej `400 unauthorized_client`); `audience` wyłącznie aplikacji Free |
| Wynik | token z `aud` aplikacji, zakresem wąskim, `act: {"sub": "<client_id usługi>"}`, `run_id`, `grant_id`; dla `aud` `nexus-mail` także `nexus_mail_account` |
| Dziennik | `security_events` `token.exchanged` (`act.sub`, `audience`, `scope`, `grant_id`) |

### 6.5 Rejestr klientów

Źródło prawdy: `nexus-identity/config/clients/clients.json` (upsert po `client_id` przy migracji; zmiana przez PR; kontrola gotowości „rejestr zgodny z zasiewem”). Osobny zestaw kluczy i wystawca dla `test` i `przedsionek`; `client_id` bez zmian.

| Rodzaj | `client_id` | Liczba | Zasady |
|---|---|---|---|
| BFF aplikacji | `nexus-<id>-web` dla `home`, `mail`, `cloud` (Nextcloud `user_oidc`), `photos`, `calendar`, `contacts`, `password`, `wallet`, `chat`, `search`, `agent`, `ai`, `memory`, `workspace`, `builder`, `studio`, `video`, `audio`, `agents` | 19 | poufny, `private_key_jwt` (wyjątek `nexus-cloud-web`: `client_secret_basic`, sprawdzić `private_key_jwt` w zainstalowanej wersji `user_oidc`); powrót `{<id>}/api/<id>/v1/auth/callback`; `first_party=true` (bez ekranu zgody) |
| Panel operatora | `nexus-platform-operator` | 1 | `acr_values=urn:nexus:acr:mfa`; powrót `http://127.0.0.1:<port>/api/platform/v1/operator/auth/callback` (tunel SSH) |
| Natywne | `nexus-one-desktop`, `nexus-one-android`, powłoki `nexus-home-android`, `nexus-home-ios` (`danaco-nexus.pl/oauth/native/callback`), `nexus-home-desktop` (pętla zwrotna), `nexus-ai-extension` (`chrome.identity`); przejściowo do kroku wygaszenia starych klientów (rozstrzygnięcie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”): `nexus-mail-desktop`, `nexus-mail-mobile`, `nexus-ai-android`, `nexus-ai-desktop` | 10 (6 po kroku wygaszenia starych klientów) | publiczne, PKCE, `counts_to_device_limit=true`; stos powłok według `docs/adr/0009-mobile-and-desktop-clients.md` |
| Usługi | `nexus-<id>-service` dla 22 repozytoriów z backendem + `nexus-platform-pipeline-service`, `nexus-platform-migrations-service` (`enabled=false` poza oknami przełączenia migracji) | 24 + `nexus-platform-service` | `client_credentials`, `private_key_jwt`, klucz w `<srod>/<id>/sekrety/oidc-klient.pem` (0600), dwa klucze aktywne przy rotacji |

---

## 7. Sesje, urządzenia, aplikacje natywne i cofanie

### 7.1 Logowanie przeglądarkowe (aplikacja z BFF)

```mermaid
sequenceDiagram
    participant U as Przeglądarka
    participant A as BFF aplikacji (np. nexus-mail-web)
    participant H as /zaloguj (pliki nexus-home)
    participant I as nexus-identity
    participant B as nexus-billing
    U->>A: wejście bez sesji aplikacji
    A->>U: 302 /oauth/authorize (PKCE S256, state, nonce, scope openid nexus.mail, prompt=none przy cichej próbie)
    U->>I: /oauth/authorize
    alt brak __Host-nexus_id
        I->>U: 302 /zaloguj?interakcja=<id>
        U->>H: GET /zaloguj?interakcja=<id>
        H->>I: GET /api/identity/v1/interactions/<id>
        H->>I: POST /api/identity/v1/sessions → {"next":"mfa"}
        H->>I: POST /api/identity/v1/sessions/mfa/totp (Set-Cookie __Host-nexus_id)
        H->>I: POST /api/identity/v1/interactions/<id>/continue → {"redirect_to"}
    end
    I->>B: GET /api/billing/v1/entitlements/{sub} (gdy brak w Valkey)
    I->>U: 302 redirect_uri?code&state&iss
    U->>A: /api/mail/v1/auth/callback?code
    A->>I: POST /oauth/token (code_verifier, client_assertion ES256)
    I->>A: access (aud nexus-mail, nexus_mail_account), id_token, refresh (rodzina związana z sesją)
    A->>U: Set-Cookie __Host-nexus_mail_session
```

Przejście między aplikacjami: BFF drugiej aplikacji wykonuje `/oauth/authorize` z `prompt=none`; przy aktywnej `__Host-nexus_id` wraca od razu z kodem (E2E „Home → Mail bez ekranu logowania”, `docs/architecture/ecosystem-structure.md`, rozdział „Rejestracja → Nexus Home → pierwsze uruchomienie aplikacji”, krok 8).

### 7.2 Aplikacje natywne

| Element | Ustalenie |
|---|---|
| Przepływ | kod + PKCE przez przeglądarkę systemową (RFC 8252): pętla zwrotna `http://127.0.0.1:<dowolny port>/oauth/callback` (desktop), App Links / schemat prywatny (Android, Expo), `chrome.identity` (rozszerzenie) |
| Instalacja | parametr `device_id` (identyfikator instalacji) i `device_name`; para (`account_id`, `client_id`, `installation_id`) = jedno urządzenie; ponowne logowanie tej samej instalacji kończy jej poprzednią rodzinę i nie zajmuje nowego miejsca |
| Limit `home.devices` | Free 5, Premium 10 (wartości do decyzji właściciela, `docs/architecture/billing.md`, sprawa „Liczba urządzeń Free / Premium”); liczą się urządzenia klientów z `counts_to_device_limit=true` i aktywne `device_keys`; sesje przeglądarkowe i BFF się nie liczą |
| Rezerwacja | przy `continue` (albo `/authorize` z sesją) dla nowej instalacji: `POST …/entitlements/{sub}/reservations {feature:"home.devices", amount:1, ttl_s:900}`, `Idempotency-Key: identity:<interaction_id>`; przekroczenie — krok `device_limit`, `429 limit-planu` z listą `devices` do cofnięcia; klient natywny po rezygnacji dostaje `error=access_denied&error_description=device_limit` |
| Zatwierdzenie | przy wymianie kodu: wiersz `devices` + rodzina, potem `…/reservations/{id}/commit`; `409` (rezerwacja wygasła) — `invalid_grant` |
| Zwolnienie | po cofnięciu worker wysyła `PUT …/usage/home.devices {value, measured_at}` |
| Billing niedostępny | znane urządzenie loguje się; nowe — `503 usluga-niedostepna` (`dependency=billing`), w OAuth `temporarily_unavailable`; limit nie jest omijany |

### 7.3 Klucze `nxd_`

| Etap | Działanie |
|---|---|
| W oknie przełączenia | `device_tokens` — `device_keys` 1:1 (skrót SHA-256 bajtowo, `sesja_hash` — `session_hash`) |
| Po oknie przełączenia | weryfikacja w Nexus AI przez `POST /oauth/introspect` (`token_type_hint=nxd`, klient `nexus-ai-service`, pamięć 60 s) albo przez `nexus-identity-client`; `active:false` dla klucza cofniętego, wygasłego lub konta nieaktywnego |
| Wygasanie | worker co godzinę cofa klucze z `last_seen_at` starszym niż 90 dni (`identity.device.revoked`, `reason=retired`) |
| Nowe klucze | nie powstają; trasa wydawania `nxd_` w Nexus AI zwraca `410` od okna przełączenia |
| Wygaszenie kluczy `nxd_` | wydane klienty (rozstrzygnięcie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”) na kod + PKCE i 30 dni bez użycia kluczy — cofnięcie pozostałych, usunięcie obsługi `token_type_hint=nxd` w następnym wydaniu |

### 7.4 Cofanie i jego skutek u serwerów zasobów

| Serwer zasobów | Sprawdzanie | Czas do skutku |
|---|---|---|
| Aplikacje na `nexus-identity-client` / `@nexus/identity-client` | podpis z JWKS + `identity:cofniete:<sid>` w Valkey (zapis przy każdym unieważnieniu, TTL 15 min; składniki mają ACL tylko do odczytu tego prefiksu) | natychmiast |
| BFF aplikacji | jak wyżej + usunięcie własnej sesji po `identity.session.revoked` (`session_id`) | natychmiast |
| Serwer Sync Nexus One | dziś tylko JWKS; po decyzji „Serwer Sync Nexus One przechodzi na `@nexus/identity-client`” — jak aplikacje | dziś ≤ 15 min, docelowo natychmiast |
| Stalwart (katalog OIDC) | tylko JWKS | ≤ 15 min; hasła aplikacji cofa `nexus-mail` po zdarzeniu |
| Nextcloud | sesja `user_oidc` + hasła aplikacji | hasła aplikacji po zdarzeniu; sesja webowa do wylogowania zwrotnego (sprawa „Wylogowanie zwrotne (back-channel logout) do Nextcloud i Stalwarta” z `docs/architecture/identity.md`) |
| Klucze `nxd_` | introspekcja, pamięć 60 s | ≤ 60 s |

---

## 8. MFA, passkeys, logowanie zewnętrzne, SSO organizacji

| Funkcja | Zachowanie | Specyfikacja (testy przenoszone 1:1) |
|---|---|---|
| TOTP (RFC 6238) | sekret szyfrowany AES-GCM kluczem z pliku 0600 (`DANACO_NEXUS_2_IDENTITY_DATA_KEY_FILE`, dane powiązane `tabela:kolumna:id`); ochrona przed ponownym użyciem kroku (`last_used_step`); potwierdzenie kodem wydaje 10 kodów zapasowych; wyłączenie kończy pozostałe sesje | `nexus-account/test/mfa-and-me.test.ts:46-165`; `nexus-mail-accounts/test/integration/services.test.ts:190,257` |
| Kody zapasowe | 10, Argon2id, jednorazowe; regeneracja unieważnia stare | jak wyżej |
| Wymuszenie MFA | organizacja z `mfa_required`; klient `nexus-platform-operator` — krok `enroll_mfa` w interakcji | `organizations-sso.test.ts` |
| Passkeys (WebAuthn L3) | RP ID `danaco-nexus.pl`, origin = host wystawcy (`DANACO_NEXUS_2_IDENTITY_WEBAUTHN_ORIGINS`); logowanie bez hasła z poświadczeniami odkrywalnymi i `userVerification=required`; drugi składnik; odrzucenie cofniętego licznika; wyzwanie jednorazowe 5 min | `nexus-account/test/passkeys.test.ts:53-210`; `nexus-mail-accounts/test/integration/passkeys.test.ts:37-174` |
| Google, Apple | OIDC z `state`, `nonce`, PKCE; Apple `form_post`, `client_secret` jako JWT ES256 (rotacja co 5 mies.), plik domeny Apple; adres przekaźnika `privaterelay.appleid.com` nie łączy się z istniejącym kontem po adresie | `nexus-account/test/oauth.test.ts`, `oauth-idp.ts` |
| Microsoft | punkt `common`, walidacja wystawcy z `tid`; identyfikator = `tid:oid` | jak wyżej |
| GitHub | OAuth 2 + API adresów (tylko główny potwierdzony adres) | jak wyżej |
| Łączenie kont | tylko przy potwierdzonym adresie u dostawcy; konto z MFA wymaga drugiego składnika; dostawca bez kompletu konfiguracji jest wyłączony | `oauth.test.ts:219` |
| SSO organizacji | OIDC i SAML 2.0 po domenie potwierdzonej rekordem DNS TXT; wykrycie po domenie adresu (`POST /sso/discover`); polityki `mfa_required`, `password_min_length`; zdarzenia `identity.organization.membership_changed`, `identity.organization.sso_changed` | `organizations-sso.test.ts:86-304`, `saml-idp.ts` |

Zakres Free/Premium: wszystkie metody logowania są w Free (bez AI); SSO organizacji — plan Business.

---

## 9. SSO do Nextcloud, Stalwarta i Chromium Sync

### 9.1 Nextcloud (Nexus Cloud)

| Etap | Kontrakt |
|---|---|
| Dziś | Caddy `forward_auth` — `GET /api/auth/sso` Nexus AI, nagłówek `X-Nexus-User`, sekret z `<katalog konfiguracji serwera>/caddy/chmura-sso-sekret*` |
| Od okna przełączenia (przejściowo) | `GET /api/identity/v1/sso/forward-auth` na 127.0.0.1:<port> (nie publikowana); ciasteczko domeny nadrzędnej `nexus_id_cloud` (HttpOnly, Secure, `Domain=danaco-nexus.pl`, osobny token związany z `browser_sessions.id`); odpowiedź `204` + `X-Nexus-User` (uid z `GET /api/cloud/v1/internal/accounts/{sub}`) albo `302 {home}/api/home/v1/auth/login?return_to=…` |
| Docelowo (krok „Kontrakty SSO po stronie identity”) | `user_oidc` jako klient `nexus-cloud-web`: discovery `{issuer}/.well-known/openid-configuration`, identyfikator = `sub`, zakres `nexus.cloud`, wylogowanie przez `end_session_endpoint`; klienci WebDAV — hasła aplikacji wydawane przez `nexus-cloud` po okazaniu tokenu z `aud` `nexus-cloud`; Login Flow v2 dla programów Nextcloud; `nexus_id_cloud` i `forward_auth` usunięte |
| Zdarzenia dla `nexus-cloud` | `identity.device.revoked`, `identity.session.revoked`, `identity.credentials.changed` — cofnięcie haseł aplikacji; `identity.account.deleted` — usunięcie konta Nextcloud i `receipts/cloud` |

### 9.2 Stalwart (Nexus Mail) — katalog OIDC

| Element | Wartość (plan `stalwart-plan`, `Directory` typu `Oidc`) |
|---|---|
| `issuerUrl` | wystawca identity danego środowiska |
| `requireAudience` | `nexus-mail` |
| `requireScopes` | [`nexus.mail.write`] (`docs/architecture/mail.md`, decyzja „Katalog OIDC Nexus Home”); działa dzięki decyzji „Zakres aplikacji w tokenie użytkownika obejmuje zakresy wąskie”; jeśli test kroku „Środowiska planu `production`, `test`, `przedsionek` w `stalwart-plan`” wykaże semantykę „dowolny” — [`nexus.mail.read`, `nexus.mail.write`] |
| `claimUsername` | `nexus_mail_account` (decyzja „Oświadczenie konta pocztowego: `nexus_mail_account`”) |
| `claimName` | `name` |
| Domeny katalogu | `nexus.mail.pl` i techniczna `accounts.nexus.invalid` (konta bez skrzynki); `danaco-nexus.pl` zostaje w katalogu wewnętrznym |
| Obowiązki identity | `nexus_mail_account` w każdym tokenie z `aud` `nexus-mail` dla aktywnego konta; `PUT /api/identity/v1/internal/accounts/{sub}/mailbox` (adres albo `null`); publikacja `next` 24 h przed podpisem; `identity.signing_key.rotated` |
| IMAP/SMTP zewnętrzni | hasła aplikacji Stalwarta zakładane przez `nexus-mail` tokenem użytkownika; OAUTHBEARER/XOAUTH2 z tokenem identity |
| Przełączenie produkcji | dopiero po migracji haseł aplikacji (okno przełączenia poczty, kalendarzy i MX, krok przełączenia produkcji poczty); do tego czasu katalog wewnętrzny |

### 9.3 Chromium Sync (Nexus One)

| Element | Wartość |
|---|---|
| Weryfikacja | JWKS `{issuer}/.well-known/jwks.json`, `audience` ∈ {`nexus-one-sync`, `nexus-one`}, `ES256`, zakres `nexus.sync` albo `nexus.one.sync` |
| Warstwa Gaia | serwer Sync przekazuje `oauth2/v4/token`, `oauth2/v1/userinfo`, `o/oauth2/revoke` do `/oauth/token`, `/oauth/userinfo`, `/oauth/revoke`; przy niedostępności identity odpowiada Chromium `503 temporarily_unavailable` — przeglądarki ponawiają bez wylogowania (ADR-0050 pkt 5) |
| Klienci | `nexus-one-desktop`, `nexus-one-android`, powroty bez zmian |
| Usuwanie | serwer Sync jest odbiorcą `one` w `deletion_consumers`; do przejścia na tokeny usług — dzisiejsza trasa z sekretem `<srod>/identity/sekrety/one-sync-sekret`; tor produkcji do decyzji (sprawa „Serwer Sync produkcji jako odbiorca usunięć”) |

---

## 10. Unieważnianie przy zmianie hasła i innych zdarzeniach bezpieczeństwa

Jedna funkcja `revoke_account_credentials(account_id, scope, keep)` w `nexus-identity`; jedna transakcja: zmiana w bazie + wpisy `event_outbox`; po zatwierdzeniu — wpisy `identity:cofniete:<sid>` w Valkey i pomiar `home.devices`.

| Zdarzenie wyzwalające | Sesje `__Host-nexus_id` | Rodziny BFF | Rodziny natywne (Nexus One, aplikacje) | Klucze `nxd_` | Hasła aplikacji Nextcloud i Stalwarta | Zdarzenia |
|---|---|---|---|---|---|---|
| Zmiana hasła (`POST /me/password`, świeże uwierzytelnienie) | wszystkie poza bieżącą | wszystkie poza związanymi z bieżącą sesją | wszystkie poza bieżącym urządzeniem (gdy zmiana z aplikacji natywnej) | wszystkie poza bieżącym (gdy zmiana z klucza) | wszystkie (przez zdarzenie) | `identity.credentials.changed` (`kind=password`, `action=changed`, `revoked_sessions`, `revoked_device_keys`), `identity.session.revoked` (`reason=password`), `identity.device.revoked` (`reason=password`) |
| Reset hasła (`POST /password-resets/complete`) | wszystkie | wszystkie | wszystkie | wszystkie | wszystkie | jak wyżej |
| Wyłączenie TOTP, usunięcie passkey, odłączenie konta zewnętrznego | wszystkie poza bieżącą | poza bieżącą sesją | bez zmian | bez zmian | bez zmian | `identity.credentials.changed` |
| Reset MFA przez operatora | wszystkie | wszystkie | wszystkie | wszystkie | bez zmian | `identity.credentials.changed` (`action=reset`), `identity.session.revoked` |
| Blokada konta (`disable`) | wszystkie | wszystkie | wszystkie | wszystkie | wszystkie | `identity.account.disabled` + `session.revoked` + `device.revoked` (`reason=disabled`) |
| „Wyloguj wszędzie” (`revoke-others`, operator `revoke-sessions`) | wszystkie poza bieżącą / wszystkie | jak wyżej | wszystkie | bez zmian | bez zmian | `identity.session.revoked` (`reason=revoked`) |
| Cofnięcie urządzenia z listy | — | — | rodzina urządzenia | klucz | hasła urządzenia | `identity.device.revoked` (`reason=revoked`) |
| Ponowne użycie refresh tokenu lub kodu | — | rodzina | rodzina | — | — | `identity.session.revoked` (`reason=reuse` / `code_reuse`) |
| Żądanie usunięcia konta | wszystkie | wszystkie | wszystkie | wszystkie | wszystkie | `identity.account.deleted` + `session.revoked` + `device.revoked` (`reason=deleted`) |

Dodatkowo przy zmianie i resecie hasła: wiadomość e-mail do właściciela konta z listą cofniętych urządzeń; wpis `security_events` `password.changed`; na ekranie Nexus Home lista cofniętych urządzeń (wymóg audytu 06). Weryfikacja tokenu i sesji zawsze sprawdza `konto_aktywne` — `401 konto-nieaktywne` z `reason` ∈ {`deleted`, `disabled`, `pending_deletion`} (audyt 06 pkt 7).

Testy wymagane (kroki „Naprawy audytu 06 — 7 błędów logowania i sesji” i „Tokeny aplikacji natywnych”): `tests/test_portal.py::test_zmiana_hasla_cofa_klucze_okien_i_klucze_innych_urzadzen`, `::test_zmiana_hasla_kluczem_urzadzenia_zostawia_tylko_ten_klucz`, `::test_nowe_haslo_administratora_cofa_jego_klucze_urzadzen`; `tests/test_cofanie.py::test_zmiana_hasla_cofa_rodziny_natywne_poza_biezacym_urzadzeniem`, `::test_reset_hasla_cofa_wszystko`, `::test_cofniecie_zapisuje_sid_w_valkey_przed_odpowiedzia`, `::test_credentials_changed_niesie_liczby_cofniec_bez_sekretow`; E2E na przedsionku: klucz rozszerzenia — zmiana hasła — żądanie z kluczem `401` (≤ 60 s), Nexus One — zmiana hasła w Nexus Home — odświeżenie Sync `invalid_grant`.

---

## 11. Zdarzenia `identity.*`

Koperta (rozstrzygnięcie wiążące „Koperta zdarzeń”): `id` (UUIDv7), `type`, `source` = `nexus-identity/<proces>`, `subject` (`sub` albo `null`), `time`, `data_version`, `request_id`, `data`. Publikacja przez `event_outbox` w transakcji zmiany, przekaźnik `XADD nexus:events:identity`; kolejność w obrębie `subject` i `type`; schematy `nexus-platform/contracts/zdarzenia/identity.*.v1.json`. W `data` brak sekretów, skrótów, kodów, tokenów i powodu operatora.

| `type` | `data` (v1) | Główni odbiorcy |
|---|---|---|
| `identity.account.created` | `kind`, `email`, `email_verified`, `locale`, `method`, `organization_id`, `signup_context` | `home`, `billing`, `mail` (konto Stalwarta, decyzja „Konto Stalwarta dla każdego konta Nexus Home”), `cloud`, `migracja` |
| `identity.account.updated` | `changed`, nowe wartości | `home`, aplikacje z kopią nazwy |
| `identity.account.email_changed`, `identity.account.email_verified` | `email`, `email_verified` | `home`, `billing` (`nexus_active`) |
| `identity.account.disabled`, `identity.account.enabled` | `reason`, `by` | `billing`, `platform` |
| `identity.credentials.changed` | `kind`, `action`, `provider`, `revoked_sessions`, `revoked_device_keys` | `mail`, `cloud` (hasła aplikacji), `home` (powiadomienie) |
| `identity.session.created`, `identity.session.revoked` | `session_id`/`family_id`, `client_id`, `auth_methods`/`reason`, `device_id` | BFF wszystkich aplikacji |
| `identity.device.registered`, `identity.device.revoked` | `device_id`, `client_id`, `kind`, `name`/`reason`, `platform` | `home` (lista, powiadomienie), `cloud`, `mail`, `one` |
| `identity.account.deleted` | `deletion_id`, `reason`, `requested_at`, `required_consumers`, `mailbox_address`, `organization_ids` | 22 odbiorców z `deletion_consumers` |
| `identity.account.purged` | `deletion_id`, `purged_at`, `receipts` | `platform` (dziennik), `billing` |
| `identity.account.export_requested`, `identity.account.export_ready` | `export_id`, `required_parts`, `deadline_at` / `ready_at`, `expires_at`, `parts` | składniki z częścią eksportu, `home` |
| `identity.organization.membership_changed` | `organization_id`, `account`, `role` (albo `null`), `by` | `billing` (projekcja `org_roles`), `workspace` |
| `identity.organization.sso_changed` | `organization_id`, `connection_id`, `protocol`, `enabled` | `one` (zasady profilu), `platform` |
| `identity.signing_key.rotated` | `published_kid`, `current_kid`, `retiring_kid`, `activates_at` | `mail` (Stalwart), `platform` |

Przyjmowane: `billing.entitlements.changed` (migawka bez dodatkowego odczytu; starsza `version` pomijana), `home.preferences.changed` (kopia `locale`, `time_zone`).

---

## 12. Model danych (baza `nexus_identity`)

Pełny model: `docs/architecture/identity.md` A.5. Zasady: nazwy po angielsku; `timestamptz` UTC; w bazie tylko skróty tokenów, kodów i kluczy (SHA-256); hasła i kody zapasowe Argon2id (format PHC, przenoszony bajtowo); sekrety TOTP i ustawienia SSO szyfrowane AES-GCM.

| Grupa | Tabele (klucz główny) |
|---|---|
| Konto | `accounts` (`id` = `sub`; unikalny `lower(email)`, unikalny `lower(mailbox_address)`; `kind` ∈ {`regular`, `trial`, `operator`}; `status` ∈ {`pending`, `active`, `disabled`, `deleting`, `deleted`}; kopia `locale`, `time_zone`, `preferences_version`) |
| Poświadczenia | `password_credentials` (`account_id`), `totp_factors` (`account_id`), `recovery_codes` (`id`), `passkeys` (`id`, unikalny `credential_id`), `external_identities` (`provider`, `subject`) |
| Organizacje | `organizations` (`id` = `nexus_org`), `organization_members` (`organization_id`, `account_id`), `sso_connections` (`id`) |
| Sesje i OAuth | `browser_sessions` (`id`, unikalny `token_hash`, `legacy_cookie`), `login_challenges`, `interactions`, `authorization_codes` (`code_hash`), `token_families` (`id` = `sid`), `refresh_tokens` (`token_hash`), `consents` (`account_id`, `client_id`), `verification_tokens` (`token_hash`) |
| Urządzenia | `devices` (`id`; unikalny aktywny (`account_id`, `client_id`, `installation_id`)), `device_keys` (`id` = `device_tokens.id`, unikalny `token_hash`, `last_seen_at`, `revoked_at`, `revoke_reason`) |
| Rejestr | `clients` (`client_id`), `client_assertion_jti` (`client_id`, `jti`), `resources` (`audience`) |
| Plan | `entitlement_snapshots` (`account_id`: `plan`, `active`, `tier`, `org_id`, `version`, `state`, `paid_state`, `devices_limit`, `fetched_at`) |
| Usunięcie i eksport | `deletion_consumers` (`consumer`), `deletions` (`id` = `deletion_id`), `deletion_receipts` (`deletion_id`, `consumer`: `publish_attempts`, `next_attempt_at`, `last_error`, `confirmed_at`, `result`), `exports` i `export_parts` (`export_id`, `component`: `bytes`, `sha256`, `stored_at`) |
| Dzienniki i kontrakty | `security_events` (`id` bigserial; retencja 400 dni — sprawa „Retencja dziennika `security_events`” z `docs/architecture/identity.md`), `idempotency_keys` (24 h), `event_outbox` (`id`, `stream`, `envelope`, `attempts`, `last_error`, `created_at`, `published_at`; indeks `event_outbox_pending`), `processed_events` (`group_name`, `event_id`) |

Poza bazą: klucze podpisu (pliki `<kid>.pem` + `<kid>.state`); w Valkey: liczniki prób (`identity:proby:*`, bez zakładania wpisu przy sprawdzeniu), wyzwania WebAuthn, lista cofnięć `identity:cofniete:<sid>`, pamięć migawek `identity:uprawnienia:<sub>` (TTL 300 s).

Konto usunięte zostaje jako `status=deleted` bez danych osobowych — `sub` nigdy nie wraca.

---

## 13. Usunięcie konta i eksport — styk z tożsamością

Procedura według rozstrzygnięć 4 i 5 (pełny opis: `docs/architecture/identity.md` A.8):

| Krok | Działanie |
|---|---|
| 1 | `POST /api/identity/v1/me/deletion` (świeże uwierzytelnienie, `USUWAM`, `Idempotency-Key`); konto z własną opłacaną subskrypcją — `409 konflikt` (`conflict=state`) do decyzji w sprawie „Usunięcie konta natychmiast czy z karencją; los opłacanej subskrypcji” |
| 2 | `POST /api/agent/v1/internal/accounts/{sub}/stop-runs` (do 20 s); `409` — procedura przerwana, konto bez zmian, klient dostaje `409 konflikt` (`conflict=runs_in_progress`, `running_runs`, `retry_after_seconds`) |
| 3 | jedna transakcja: `status=deleting`, cofnięcie wszystkiego (rozdział „Unieważnianie przy zmianie hasła i innych zdarzeniach bezpieczeństwa”), `deletions`, `deletion_receipts` dla odbiorców z `enabled_from` ≤ `requested_at`, `identity.account.deleted` w `event_outbox`; odpowiedź `202 {"deletion_id","status","status_url"}` |
| 4 | odbiorcy usuwają dane i potwierdzają `POST /api/identity/v1/internal/deletions/{sub}/receipts/{skladnik}` `{"deletion_id","result":"deleted"}` (także dla nieznanego konta); kod odpowiedzi doręczenia nie jest potwierdzeniem |
| 5 | ponowna publikacja dla odbiorców bez potwierdzenia: 1 min, 5 min, 30 min, 2 h, 8 h, potem co 24 h bez limitu; `doctor` ostrzega po 6 h, błąd po 48 h; ręczne porzucenie wyłącznie `discard` kolejki z wpisem `operator_audit` |
| 6 | po komplecie: usunięcie danych tożsamości + `status=deleted` + `identity.account.purged` w jednej transakcji |

Eksport: `POST /api/identity/v1/me/exports` — `identity.account.export_requested` — części `PUT /api/identity/v1/internal/exports/{id}/parts/{skladnik}` (termin 72 h) — `identity.account.export_ready`; archiwum 7 dni. Identity dostarcza własną część (konto, metody logowania bez sekretów, urządzenia, dziennik bezpieczeństwa).

Okres przejściowy: monolit Nexus AI jest odbiorcą `ai` (także w imieniu `agent`, `memory`, `workspace`, `builder`, `studio`, `home` do ich wydzielenia); serwer Sync — `one`; Nextcloud — `cloud` (dziś `_usun_chmure`).

---

## 14. Migracja i okno przełączenia tożsamości, płatności i profilu Home

| Element | Ustalenie |
|---|---|
| Skrypt | `nexus-platform/migrations/tozsamosc/{przenies,sprawdz}.py`, rola `nexus_identity_migrator` (`SELECT` na `nexus`, `INSERT` na `nexus_identity`), ważna tylko w oknie; uruchamia `migracja` (krok uruchamiający skrypt przeniesienia kont) |
| Odwzorowanie | `portal_users` + konto operatora — `accounts` + `password_credentials` (`company` — `nexus-home`); `sessions` + `portal_sessions` — `browser_sessions` (`legacy_cookie`); `oidc_urzadzenia`/`oidc_rodziny`/`oidc_refresh` — `devices`/`token_families`/`refresh_tokens`; `device_tokens` — `device_keys`; `grupy` — `organizations` (`kind=group`) + `organization_members`; `portal_zgody`: zgody kasy — `subscriptions.consents` (`nexus-billing`), zgody regulaminu (dziś 0) blokują okno przy > 0 (R5 migracja z Nexusa 1.0 – poza planem 2.0); `nexus_one_usuniecia_sync` — `deletions` + `deletion_receipts` (`one`); `portal_users.active=false` — `status=disabled`; `identity.account.created` (`method=migration`) przez `event_outbox`; bez `identity.session.revoked` |
| Ciasteczka | pierwsze żądanie z `nexus_session`/`nexus_portal` bez `__Host-nexus_id` dostaje `__Host-nexus_id` z tą samą wartością, dawne ciasteczko `Max-Age=0`; obsługa do końca okna przełączenia + 30 dni |
| Caddy | `/.well-known/*`, `/oauth/*`, `/api/identity/v1/*` — identity; `/api/auth/login`, `/api/portal/konto/*` w Nexus AI — `410` z `Location: /zaloguj` |
| Blokada zapisu | ≤ 5 min (`/oauth/token` — 503; Chromium ponawia) |
| Warunki wejścia | krok „Nexus AI jako klient OIDC `nexus-ai-web`” na produkcji; krok „Wydanie” planu `tozsamosc`; próby A i B na przedsionku z pomiarem czasu (`migracja.16`, `migracja.17`) |
| Cofnięcie | Caddy wraca do Nexus AI, baza `nexus` nietknięta (skrypt tylko czyta źródło); po pierwszych zmianach kont w `nexus_identity` (okno przełączenia + ok. 1 h) — `nexus-migracje tozsamosc --odwrotnie` |
| Kryterium | `sprawdz.py`: liczby wierszy źródło = cel, wszystkie `refresh_tokens.token_hash` obecne, suma `sha256` skrótów haseł zgodna; E2E: konto przeniesione loguje się starym hasłem — `id_token.sub` = `portal_users.id`; Nexus One odświeża token bez logowania; klucz `nxd_` — introspekcja `active:true`; `doctor --skladnik tozsamosc` — 0 |

---

## 15. Wygaszenie `nexus-mail-accounts` i kont `nexus-account`

| Nr | Warunek | Sprawdzenie maszynowe |
|---|---|---|
| Warunek 1 | Klienci Nexus Mail zarejestrowani w identity; E2E Nexus Mail na identity | `nexus-mail/tests/e2e` z `OIDC_ISSUER` = identity przedsionka: 20/20 `passed` |
| Warunek 2 | Plan Stalwarta wskazuje identity (`issuerUrl`, `requireAudience` `nexus-mail`, `requireScopes`, `claimUsername` `nexus_mail_account`) | `nexus-mail-server/tests/integration/oidc-directory.test.ts` zielony z identity jako wystawcą, w tym przypadek konta bez skrzynki (`u<sub>@accounts.nexus.invalid`) i tokenu wymienionego |
| Warunek 3 | Role `domain-admin`, `support`, `auditor` i `mail:admin` przeniesione do `operator_roles` w `nexus-platform`; płaszczyzna sterowania wołana przez `nexus-mail-service` | lista kontrolna `nexus-identity/docs/wygaszenie.md`, wszystkie pozycje z odnośnikiem do zielonego testu |
| Warunek 4 | Funkcje `nexus-account` (MFA, passkeys, dostawcy, SSO, eksport, usunięcie) mają odpowiedniki z testami (kroki od „MFA” do „Procedura usunięcia konta” planu `tozsamosc`); rodziny i zasady profilu dzieci — `nexus-one` + rozstrzygnięcie „Model uprawnień Free/Premium”; subskrypcje — `nexus-billing`; awatar — `nexus-home` | odpowiedniki przypadków `nexus-account/service/test/{oauth,organizations-sso,passkeys,mfa-and-me,privacy}.test.ts` w `docs/wygaszenie.md` |
| Warunek 5 | Tryb serwera Sync (`nexus-sync/*`, `sync-main.ts`) przeniesiony do `nexus-one`; potwierdza usunięcia jako `one` | E2E Sync `nexus-one` zielone; w teście dymnym `deletion_receipts` (`one`) z `confirmed_at` |
| Warunek 6 | Brak danych produkcyjnych w obu systemach | skrypty `migracja` (`nexus-mail-konta`, `nexus-one`): konta = 0; wynik niezerowy — rozszerzenie `migrations/tozsamosc` przed wygaszeniem |
| Warunek 7 | Klucze `nxd_`: klienci (rozstrzygnięcie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”) w kanale `stable` i 30 dni bez użycia | `select count(*) from device_keys where revoked_at is null and last_seen_at > now() - interval '30 days'` — 0 |

Po spełnieniu warunków 1–6 z powyższej tabeli: README obu repozytoriów z adnotacją „wygaszone”, `gh repo archive` po decyzji właściciela (nieodwracalne dla zapisu — do zgłoszenia przed wykonaniem). Część `nexus-account` niebędąca kontami (serwer Sync) żyje dalej w `nexus-one`.

---

## 16. Wpływ na aplikacje i usługi

| Składnik | Co musi zrobić dla tego rozwiązania | Krok w planie składnika |
|---|---|---|
| `home` | ekrany `/zaloguj*` na API interakcji (w tym krok `device_limit` z odpowiedzią 429), BFF `nexus-home-web`, ekrany konta (hasło, MFA, passkeys, urządzenia, sesje, zgody, dziennik, eksport, usunięcie), lista cofniętych urządzeń po zmianie hasła, `home.preferences.changed`, odbiorca usunięcia (`receipts/home`) | kroki „Ekran `/zaloguj`” (ekrany), „Bezpieczeństwo i urządzenia”, „Eksport i usunięcie konta” planu `home` |
| `platnosci` | migawka `GET /api/billing/v1/entitlements/{sub}`, `lookups`, rezerwacje i pomiar `home.devices`, `billing.entitlements.changed` z `version`, `free_snapshot`, katalog zakresów `nexus-entitlements`, odbiorca `membership_changed`, `receipts/billing` | kroki planu `platnosci`: „Silnik migawki dla stanów konta i subskrypcji”, od „API 2.6 + fragment `openapi/openapi.json`; `entitlements/callers.py`” do „Biblioteka `nexus-entitlements`”, „Reguła zakresów i przypadki oświadczeń dla `nexus-identity`”, „Rezerwacja `home.devices` w `nexus-identity`”; „Zdarzenia, integracja z `entitlements` i usuwanie konta”, „Organizacje Business” |
| `platforma` | szablon i kontrola jakości, konta/role/ACL Valkey (odczyt `identity:cofniete:*` dla każdego składnika), Caddy z `skladniki.json`, `GET /api/platform/v1/internal/operator-roles/{sub}`, panel na trasach `…/internal/admin/*`, rola `nexus_identity_migrator`, `After=` dla Stalwarta | kroki planu `platforma`: „Klaster PostgreSQL przedsionków 5434 i role per składnik i środowisko”, „Caddy”, „Panel operatora — API”, „Usługi per składnik fundamentu”, od „Runnery własne GitHuba” do „Promocja do produkcji wewnętrznej” |
| `design` | komponenty `@nexus/design-react/auth` dla ekranów `/zaloguj` | krok „Komponenty ekranów logowania i MFA `@nexus/design-react/auth`” planu `design` |
| `witryna` | przyciski „Zaloguj”, „Załóż konto” — `{home}/api/home/v1/auth/login[?screen=register&…]` | krok „Wezwania do działania” planu `witryna` |
| `migracja` | uruchomienie skryptu w oknie przełączenia tożsamości, płatności i profilu Home, raport zgodności, mapa przekierowań na `/zaloguj` | kroki migracji (skrypt przeniesienia kont, raport zgodności, mapa przekierowań) |
| `mail` | `nexus-mail-web`, `-desktop`, `-mobile`, `-service`; katalog OIDC Stalwarta (`nexus_mail_account`); konto Stalwarta dla każdego `identity.account.created`; `PUT …/accounts/{sub}/mailbox`; cofanie haseł aplikacji po `credentials.changed`/`device.revoked`; `receipts/mail` | kroki planu `mail`: „Środowiska planu `production`, `test`, `przedsionek` w `stalwart-plan`”, „Zdarzenia i trasy dla innych składników”, krok przełączenia produkcji poczty |
| `one` | aliasy zakresów i `aud` przez ≥ 180 dni; odczyt `nexus_tier` przed zmianą `nexus_plan`; serwer Sync jako odbiorca `one` i na `@nexus/identity-client` (decyzja „Serwer Sync Nexus One przechodzi na `@nexus/identity-client`”); `nexus-one-service` zamiast sekretu HMAC; zasady profilu z danych organizacji (`oidc/zasady.py` — `nexus-one`) | plan `one` (Sync; warunek wygaszenia: tryb serwera Sync przeniesiony do `nexus-one`) |
| `cloud` | `user_oidc` (`nexus-cloud-web`), hasła aplikacji (`oidc/chmura.py` — `nexus_cloud.app_passwords`), wylogowanie zwrotne (sprawa „Wylogowanie zwrotne (back-channel logout) do Nextcloud i Stalwarta”), `GET /api/cloud/v1/internal/accounts/{sub}`, `receipts/cloud` | kroki planu `cloud`: „Logowanie do Nextcloud przez `user_oidc` z klientem `nexus-cloud-web`; wyłączenie `user_saml`”, „Trasy usługowe dla aplikacji” |
| `photos`, `calendar`, `contacts`, `password`, `wallet`, `chat`, `search` | klient BFF `nexus-<id>-web` i `nexus-<id>-service`, `@nexus/identity-client`, odbiorca usunięcia i części eksportu; `password` — `max_age=600` przy odblokowaniu sejfu; `calendar`, `contacts` — token `aud` `nexus-mail` z `nexus_mail_account` | krok „logowanie i szkielet” każdego planu |
| `agent-nexus` | `POST /api/agent/v1/internal/accounts/{sub}/stop-runs`; klient `nexus-agent-service` z prawem wymiany tokenu; odbiorca `receipts/agent` | plan `agent-nexus` |
| `memory` | `POST /api/memory/v1/internal/grants/authorize` (prefiks do poprawy z `/api/memory/v1/…`); klient `nexus-memory-service` z prawem wymiany | plan `memory` |
| `ai` | do wydzielenia: monolit jako klient `nexus-ai-web` (krok „Nexus AI jako klient OIDC `nexus-ai-web`”); introspekcja `nxd_`; klienci natywni (rozstrzygnięcie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”) | krok „Nexus AI jako klient OIDC `nexus-ai-web`” planu `tozsamosc`, plan `ai` |
| `workspace`, `builder`, `studio`, `video`, `audio`, `agents` | BFF i klient usługi, odbiorca usunięcia i eksportu; `agents` — prawo wymiany tokenu | krok szkieletu każdego planu |

Nakład pracy w innych składnikach jest w ich planach; tu nie jest liczony ponownie.

---

## 17. Stan ujednolicenia plików składników

Ustalenia tego dokumentu są naniesione w `docs/architecture/identity.md`, plan wykonawczy `identity` (poza repozytorium), `docs/architecture/memory.md`, `docs/architecture/overview.md` i `docs/architecture/ecosystem-structure.md` (2026-10-04):

| Sprawa | Wersja obowiązująca w plikach składników |
|---|---|
| limit urządzeń | `429 limit-planu` (rozstrzygnięcie wiążące „Błędy HTTP”); test `::test_nowa_instalacja_ponad_limit_429_limit_planu` |
| konto Stalwarta | `nexus_mail_account` dla każdego aktywnego konta, `nexus_mailbox` opcjonalne (decyzja „Oświadczenie konta pocztowego: `nexus_mail_account`”); `requireScopes` = [`nexus.mail.write`] z rozwijaniem zakresu aplikacji (decyzja „Zakres aplikacji w tokenie użytkownika obejmuje zakresy wąskie”) |
| środowiska | przyrostki `-test` i `-przedsionek` (rozstrzygnięcie wiążące „Środowiska”) |
| zakresy usług | jeden zakres `nexus.<id>.internal` na serwer zasobów + listy `x-nexus-clients` (rozdział „API wewnętrzne”) |
| `event_outbox` | kolumny `id`, `stream`, `envelope`, `attempts`, `last_error`, `created_at`, `published_at` (rozstrzygnięcie wiążące „Tabela wychodząca”) |
| baza od początku | identity od kroku „Repozytorium `nexus-identity`” na `nexus_identity`, bez fazy „w miejscu” (decyzja „Identity od pierwszego wydania na własnej bazie `nexus_identity`”) |
| punkt decyzji zgód | `POST /api/memory/v1/internal/grants/authorize`, oświadczenia `run_id`, `grant_id` (decyzja „Wymiana tokenu”) |
| usunięcie konta w Memory | konsument `identity.account.deleted` + `receipts/memory` |
| klucze `nxd_` | wygasanie po 90 dniach bez użycia (decyzja „Klucze `nxd_`”) |
| potwierdzenie usunięcia | `deletion_receipts.confirmed_at` niepuste, kod odpowiedzi doręczenia nie jest potwierdzeniem (rozstrzygnięcie wiążące „Usunięcie konta”) |

Zgodność sprawdza kontrola jakości repozytorium listą nazw wycofanych (`docs/architecture/overview.md`, rozdział „Kontrola zgodności dokumentacji i kodu”).

---

## 18. Kroki wdrożenia, etapy dla klienta, nakład

Kroki, zależności, kryteria ukończenia i nakład prowadzi wyłącznie plan wykonawczy `identity` (poza repozytorium) (kroki od „Repozytorium `nexus-identity`” do „Wygaszenie `nexus-mail-accounts` i funkcji kont `nexus-account`”, **94 osd**). Plan zawiera ustalenia tego rozwiązania: `nexus_mail_account` i token `aud` `nexus-mail` dla kont bez skrzynki (krok „Kontrakty SSO po stronie identity”), wygasanie kluczy `nxd_` po 90 dniach bez użycia (krok „Tokeny aplikacji natywnych”), punkt decyzji zgód w wymianie tokenu (krok „Wymiana tokenu RFC 8693”).

| Rozdział tego dokumentu | Kroki planu |
|---|---|
| naprawy audytu 06 | kroki „Naprawy audytu 06 — 7 błędów logowania i sesji”, „Procedura usunięcia konta”, „Tokeny aplikacji natywnych” |
| architektura, interfejsy, rejestr klientów | kroki „Repozytorium `nexus-identity`”, „Przeniesienie kodu bez zmiany zachowania”, „Model docelowy”, „Rejestr klientów i serwerów zasobów w bazie”, „Pakiety klienckie `nexus-identity-client`” |
| tokeny i oświadczenia planu | kroki „Rejestr klientów i serwerów zasobów w bazie”, „Oświadczenia planu”, „Wymiana tokenu RFC 8693” |
| sesje, urządzenia, aplikacje natywne | kroki „Przeniesienie kodu bez zmiany zachowania”, „Tokeny aplikacji natywnych” |
| MFA, passkeys, dostawcy, SSO organizacji | kroki od „MFA” do „Organizacje Business i SSO organizacji” |
| SSO do Nextcloud, Stalwarta i Sync | krok „Kontrakty SSO po stronie identity” |
| unieważnianie | kroki „Naprawy audytu 06 — 7 błędów logowania i sesji”, „Tokeny aplikacji natywnych” |
| usunięcie konta i eksport | krok „Procedura usunięcia konta” |
| migracja i okno przełączenia tożsamości, płatności i profilu Home | kroki od „Identity na przedsionku ekosystemu z własną bazą” do „Wydanie” (plan `tozsamosc`); krok migracji uruchamiający skrypt przeniesienia kont |
| wygaszenie | krok „Wygaszenie `nexus-mail-accounts` i funkcji kont `nexus-account`” |
| panel operatora | krok „Trasy operatora `/api/identity/v1/internal/admin/*`” |

Etapy dla klienta (dni — harmonogram plan wykonawczy `overview` (poza repozytorium), wariant zalecany):

| Etap | Kroki | Dni | Efekt |
|---|---|---|---|
| Wydzielenie | kroki od „Repozytorium `nexus-identity`” do „Nexus AI jako klient OIDC `nexus-ai-web`” | 24,5–66,5 | brak zmian widocznych; logowanie przez `/zaloguj` na przedsionku |
| Jedno logowanie | kroki „Skrypt `nexus-platform/migrations/tozsamosc/{przenies,sprawdz}.py`” i „Wydanie” + okno przełączenia tożsamości, płatności i profilu Home | 41,5–103 | Nexus AI i portal przez `/zaloguj`; dane w `nexus_identity`; nikt nie loguje się ponownie |
| Bezpieczeństwo konta | kroki „MFA” i „Passkeys” | 41,5–57,5 | TOTP, kody zapasowe, passkeys |
| Zewnętrzni i firmy | kroki „Dostawcy zewnętrzni Google, Microsoft, Apple, GitHub” i „Organizacje Business i SSO organizacji” | 33,5–63,5 | Google, Microsoft, Apple, GitHub; SSO organizacji |
| Spójność ekosystemu | kroki od „Procedura usunięcia konta” do „Wymiana tokenu RFC 8693” | 27,5–95 | usuwanie we wszystkich aplikacjach; Nextcloud i Stalwart na OIDC; natywne z limitem urządzeń; panel z MFA; Agent Nexus przez wymianę tokenu |
| Wygaszenie | krok „Wygaszenie `nexus-mail-accounts` i funkcji kont `nexus-account`” (+ warunek wygaszenia kluczy `nxd_` po rozstrzygnięciu „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”) | 159,5–161,5 | jeden system kont |

Nakład pracy w innych składnikach (rozdział „Wpływ na aplikacje i usługi”) jest w ich planach.

---

## 19. Ryzyka

| Ryzyko | Skutek | Środek zaradczy |
|---|---|---|
| Okno przełączenia tożsamości, płatności i profilu Home przerwie logowanie Nexus One | wylogowane przeglądarki | wystawca, ścieżki, klucze i skróty refresh bez zmian; Chromium ponawia przy 503; próby A i B z pomiarem; cofnięcie okna przełączenia |
| Stalwart nie przyjmie domeny `accounts.nexus.invalid` albo zmiany nazwy konta (`docs/architecture/mail.md`, decyzja „Konto Stalwarta dla każdego konta Nexus Home”, NIEZNANE) | Calendar/Contacts bez skrzynki nie działają | wariant zapasowy z `docs/architecture/mail.md`: domena `accounts.danaco-nexus.pl` bez MX albo alias; identity wylicza `nexus_mail_account` z jednej funkcji — zmiana jednej linii konfiguracji `DANACO_NEXUS_2_IDENTITY_MAIL_TECHNICAL_DOMAIN` |
| Semantyka `requireScopes` Stalwarta | odrzucone tokeny | decyzja „Zakres aplikacji w tokenie użytkownika obejmuje zakresy wąskie” pokrywa oba warianty; test `test_stalwart_oidc.py` w kroku „Kontrakty SSO po stronie identity” |
| Zmiana znaczenia `nexus_plan` | Nexus One pokazuje zły plan albo odrzuca konto | `nexus_tier` od kroku „Oświadczenia planu”; zmiana `nexus_plan` dopiero po wydaniu Nexus One czytającej `nexus_tier` |
| Cofnięcie rodzin natywnych przy zmianie hasła | użytkownik musi zalogować się ponownie w Nexus One i aplikacjach | zamierzone (audyt 06); komunikat na ekranie zmiany hasła z listą urządzeń, które wymagają ponownego logowania |
| Odcięcie operatora (konto właściciela bez MFA) | brak dostępu do panelu | krok „Trasy operatora `/api/identity/v1/internal/admin/*`” wymaga TOTP i passkey na koncie operatora przed przełączeniem panelu; kody zapasowe dla właściciela poza systemem |
| Klucze dostawców zewnętrznych (Google, Microsoft Entra, Apple Developer — płatne, GitHub) | krok „Dostawcy zewnętrzni Google, Microsoft, Apple, GitHub” bez przedsionka | sprawa „Konta deweloperskie Google Cloud, Microsoft Entra, Apple Developer, GitHub OAuth App”; dostawca bez kompletu konfiguracji wyłączony; ostrzeżenie gotowości 30 dni przed wygaśnięciem `client_secret` Apple |
| Serwer Sync produkcji bez trasy usuwania (drugi tor) | usunięcia `one` czekają | wpisy nie są porzucane; błąd gotowości po 48 h; sprawa „Serwer Sync produkcji jako odbiorca usunięć” |
| Przełączenie katalogu Stalwarta produkcji | klienci IMAP tracą logowanie hasłem | tylko po migracji haseł aplikacji w oknie przełączenia poczty, kalendarzy i MX |
| Biblioteki WebAuthn/SAML w Pythonie | luka albo brak funkcji | decyzja „Biblioteki Pythona dla MFA, WebAuthn i SAML”; testy przeniesione z dwóch implementacji referencyjnych jako kontrola jakości |
| Brak kopii zapasowych (sprawa właściciela 8 w `docs/architecture/overview.md`) | utrata danych kont przy awarii w oknie przełączenia | punkt cofnięcia okna przełączenia wyłącznie w ramach automatyzacji zatwierdzonej przez właściciela (plan wykonawczy `overview` (poza repozytorium), decyzja decyzja 30 — brak źródła definicji) |
| Niespójność plików składników (rozdział „Stan ujednolicenia plików składników”) | wykonawcy wdrożą różne warianty | pusty wynik kontroli dokumentacji z `docs/architecture/overview.md`, rozdział „Kontrola zgodności dokumentacji i kodu”, przed startem kroku „Rejestr klientów i serwerów zasobów w bazie” (warunek wejścia „pusty wynik kontroli dokumentacji” w plan wykonawczy `overview` (poza repozytorium), rozdział „Stan ujednolicenia dokumentów” — brak źródła definicji tego warunku) |

---

## 20. Sprawy do decyzji właściciela

| Nr | Sprawa | Rekomendacja | Blokuje |
|---|---|---|---|
| Sprawa 1 | Cofanie przy zmianie hasła: wszystkie klucze urządzeń i rodziny natywne poza bieżącym (zmiana świadomej decyzji z commita `29a007c1`) | tak, cofać; reset hasła cofa wszystko | krok „Naprawy audytu 06 — 7 błędów logowania i sesji” |
| S3 | Usunięcie konta natychmiast czy z karencją; los opłacanej subskrypcji | karencja 14 dni z blokadą logowania i anulowaniem; do decyzji — natychmiast i `409` przy opłacanym planie | krok „Procedura usunięcia konta” |
| Sprawa 6 | Dostawca captcha przy rejestracji i resecie | Turnstile (wymaga konta i klucza) | krok „Rejestr klientów i serwerów zasobów w bazie” (ekran rejestracji) |
| Sprawa 8 | Serwer Sync produkcji jako odbiorca usunięć | tor, który zostaje w `nexus-one`; adres w `deletion_consumers` | krok „Procedura usunięcia konta” |
| Sprawa 9 | Konta deweloperskie Google Cloud, Microsoft Entra, Apple Developer, GitHub OAuth App | założyć przed krokiem „Dostawcy zewnętrzni Google, Microsoft, Apple, GitHub” | krok „Dostawcy zewnętrzni Google, Microsoft, Apple, GitHub” |
| Sprawa 10 | Docelowy wystawca | zostawić `danaco-nexus.pl` | — |
| Sprawa 12 | Wartości `home.devices` (Free 5, Premium 10) | zgodnie z `docs/architecture/billing.md`, sprawa „Liczba urządzeń Free / Premium” | krok „Rejestr klientów i serwerów zasobów w bazie” (wartości w `tiers.yaml`) |
| — | Adresy aplikacji: poddomeny czy ścieżki (rozstrzygnięcie wiążące „Poddomeny czy ścieżki dla aplikacji”) | poddomeny; wpływ na to rozwiązanie: wyłącznie `redirect_uris` w `clients.json` i lista pochodzeń CORS/CSRF | rejestr klientów (krok „Rejestr klientów i serwerów zasobów w bazie”); decyzja D2 najpóźniej w dniu 30 (brak źródła definicji D2) |
| — | Archiwizacja repozytoriów `nexus-mail-accounts` i kont `nexus-account` na GitHubie | po spełnieniu warunek 1–warunek 6 | krok „Wygaszenie `nexus-mail-accounts` i funkcji kont `nexus-account`” |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
