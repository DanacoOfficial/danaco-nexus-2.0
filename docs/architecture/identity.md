<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/identity.md -->
<!-- Responsibility:   Documents identity.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Architektura — tożsamość (`tozsamosc`, repozytorium `nexus-identity`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków planu migracji, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `docs/architecture/identity.md` (para: plan wykonawczy `identity` (poza repozytorium)) |
| Składnik | `tozsamosc` (identyfikator techniczny `identity`) — jeden dostawca OIDC całego ekosystemu, konta, sesje, MFA, urządzenia, organizacje, procedury usunięcia i eksportu; temat „Jednolite logowanie i tożsamość” |
| Repozytorium | `nexus-home/kod/konta` |
| Pozycja w tabeli składników | `n = 1` (rozdział „Identyfikatory składników” w `docs/architecture/overview.md`); blok portów 9210–9219 |
| Warstwa | fundament (warstwa 1): Nexus Home, tożsamość, platforma, płatności, system projektowy, witryna, migracja |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”); `nexus-identity` jest właścicielem części z nich (tokeny, zakresy, procedury usunięcia i eksportu — załączniki „Tokeny użytkownika i oświadczenia planu”, „Uwierzytelnianie między usługami”, „Usunięcie konta i eksport danych”), a ten plik opisuje ich realizację. Tabela podaje wartości tego składnika.

| Element | Wartość dla `tozsamosc` |
|---|---|
| Identyfikator kodu, pozycja `n` | `identity`, 1 |
| Repozytorium | `nexus-home/kod/konta` |
| Porty produkcji | 9210 HTTP (OIDC `/.well-known/*`, `/oauth/*`, `/api/identity/v1/*`, `/health/*`), 9211 wewnętrzny (`/api/identity/v1/internal/*`, trasy operatora, `/metrics`); proces roboczy bez portu HTTP |
| Porty przedsionków | przedsionek składnika 9215 / 9216 (własny wystawca `https://identity.przedsionek.danaco-nexus.pl`), przedsionek ekosystemu 9217 / 9218 (wystawca `https://test.danaco-nexus.pl`) |
| Konta, bazy, Valkey | `nexus-identity`, `nexus-identity-test`, `nexus-identity-przedsionek`; bazy `nexus_identity`, `nexus_identity_test`, `nexus_identity_przedsionek`; role `nexus_identity_app`, `nexus_identity_migrator`; klucze `identity:*` |
| Jednostki | `danaco-nexus-identity`, `danaco-nexus-identity-worker`, `danaco-nexus-identity-migracje` (warianty `-test`, `-przedsionek`) |
| Hosty | wystawca `danaco-nexus.pl` (bez zmiany); przedsionek ekosystemu `test.danaco-nexus.pl` |
| Tokeny | wydawca wszystkich tokenów ekosystemu; jako serwer zasobów `aud` = `nexus-identity`, zakresy `nexus.identity` (konto), `nexus.identity.internal` (usługi); klient `nexus-identity-service` |
| Zdarzenia | wydawca `identity.*` (strumień `nexus:events:identity`, katalog z załącznika „Katalog zdarzeń fundamentu” w `docs/architecture/overview.md`); grupa odbiorcza `identity.events` (`billing.entitlements.changed`, `home.preferences.changed`) |

Plik składa się z części: „Rola, zakres Free/Premium i ochrona danych”, „Architektura”, „Rozwiązanie — Jednolite logowanie i tożsamość” (część architektoniczna; całość tematu w `docs/adr/0001-single-sign-on-and-identity.md`), „Rejestr decyzji i sprawy do decyzji właściciela”, „Styki z innymi składnikami”. Część „Plan wykonawczy” i rozdział „Kolejność wdrożenia rozwiązania „Jednolite logowanie i tożsamość”” są w plan wykonawczy `identity` (poza repozytorium). Kroki planu mają identyfikatory `tozsamosc.01` … `tozsamosc.21` (klucze harmonogramu); kroki innych planów zapisuje się tytułami (rozdział „Oznaczenia kroków planów” w `docs/architecture/overview.md`).

## 1. Rola, zakres Free/Premium i ochrona danych

### 1.1 Rola

`nexus-identity` jest jedynym dostawcą tożsamości ekosystemu: wystawca `danaco-nexus.pl` (bez zmiany względem dziś — Nexus One ma go wbudowanego), trasy OIDC `/.well-known/*`, `/oauth/*`, API interakcji logowania i konta `/api/identity/v1/*`, sesja dostawcy `__Host-nexus_id`. Logowanie jednokrotne dla 25 repozytoriów, klientów natywnych (Nexus One, Android, rozszerzenie) i usług serwera (Nextcloud przez `forward_auth` przejściowo, Stalwart jako katalog OIDC, Chromium Sync przez JWKS). Ekrany logowania renderuje Nexus Home (`/zaloguj*`), a `nexus-identity` udostępnia API interakcji.

### 1.2 Zakres Free i Premium

| Obszar | Free | Premium |
|---|---|---|
| Konto, hasło, TOTP, passkey, kody zapasowe | pełne | pełne |
| Logowanie zewnętrzne (Google, Microsoft, Apple, GitHub) | pełne | pełne |
| Urządzenia | limit `home.devices` z katalogu uprawnień (Free 5) | limit z planu |
| Organizacje i SSO organizacji | — | plan Business: organizacja jednej domeny, SSO OIDC/SAML (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” w `docs/architecture/overview.md`) |
| Wymiana tokenu RFC 8693 | brak | tylko dla warstwy 3 i kont Premium |

Oświadczenia o planie (`nexus_plan`, `nexus_active`, `nexus_tier`, `nexus_org`, `nexus_ent_v`) identity kopiuje z migawki `billing.entitlements.changed` — nie decyduje o planie.

### 1.3 Bezpieczeństwo i RODO w skrócie

- `nexus-identity` jest właścicielem procedury usunięcia konta (rozstrzygnięcie „Usunięcie konta”, rozdział „Usunięcie konta — jedna procedura”) i eksportu danych (rozstrzygnięcie „Eksport danych”): `POST /api/identity/v1/me/exports` — `identity.account.export_requested` — części `PUT /api/identity/v1/internal/exports/{id}/parts/{skladnik}` (termin 72 h) — `identity.account.export_ready`, archiwum 7 dni.
- Skróty haseł Argon2id, `needs_rehash` przy zmianie polityki; zdarzenia bez sekretów, skrótów, kodów i tokenów; audyt operatora w `operator_audit` (`platforma`) i `security_events`.

Co tożsamość przejmuje z Nexus AI, `nexus-mail-accounts` i `nexus-account` — rozdział „Co przechodzi, co wydzielić, co zbudować, co wygasić”.

# Architektura

## Cel i miejsce w ekosystemie

`nexus-identity` jest **jedynym** dostawcą OpenID Connect ekosystemu Nexus. Każda aplikacja Free, każda usługa Premium, Nexus Home, serwer Sync Nexus One, Stalwart (Nexus Mail), Nextcloud (Nexus Cloud) i panel operatora uwierzytelniają użytkownika wyłącznie tokenami albo sesją wydaną przez ten składnik, a usługi między sobą — tokenami `client_credentials` z tego składnika. Składnik:

- prowadzi konto (identyfikator `sub`, adres, poświadczenia, czynniki MFA, passkeys, tożsamości zewnętrzne, organizacje i ich SSO);
- wystawia API interakcji logowania (`/api/identity/v1/...`: logowanie, rejestracja, drugi składnik, zgoda, odzyskiwanie hasła, limit urządzeń) i ustawia ciasteczko sesji dostawcy `__Host-nexus_id`; ekrany tych interakcji (`/zaloguj…`) i ekrany zarządzania kontem należą do `nexus-home` (`docs/architecture/home.md`, rozdział „Ekran logowania `/zaloguj`”) i są podawane na hoście wystawcy, więc działają na tym samym pochodzeniu co API;
- wydaje tokeny OAuth 2.1 (kod + PKCE S256, `client_credentials`, wymiana tokenu RFC 8693 dla warstwy 3) podpisane ES256 i publikuje JWKS z rotacją;
- prowadzi sesje przeglądarkowe, urządzenia, rodziny refresh tokenów i ich cofanie oraz dawne klucze urządzeń `nxd_` (tabela `device_keys`, aktywne do ich wygaszenia po rozwiązaniu „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”; nowych kluczy nie wydaje);
- wstawia do tokenów oświadczenia planu (`nexus_plan`, `nexus_active`, `nexus_tier`, `nexus_org`, `nexus_ent_v`) przepisane z migawki uprawnień `nexus-billing` — **mechanika**, nie znaczenie (znaczenie: `docs/architecture/billing.md` część U, załącznik „Tokeny użytkownika i oświadczenia planu” w `docs/architecture/overview.md`);
- rezerwuje miejsce urządzenia w limicie `home.devices` przy logowaniu nowej instalacji;
- jest właścicielem jednej procedury usunięcia konta i zbiera potwierdzenia odbiorców (rozdział „Usunięcie konta — jedna procedura”);
- publikuje zdarzenia `identity.*`.

Składnik nie wywołuje modeli AI (zasada „Free bez AI”, rozdział „Reguła „Free bez AI”” w `docs/architecture/overview.md`) i nie ma własnego interfejsu użytkownika.

## Stan wyjściowy: trzy systemy kont

### Co robi każdy system

| Cecha | Nexus AI (produkcja) | `nexus-mail-accounts` (Nexus Mail) | `nexus-account` (Nexus One) |
|---|---|---|---|
| Ścieżka | kod Nexusa AI 1.0: `backend/nexus/{oidc,api/auth.py,api/oidc.py,portal/konta.py}` | `nexus-mail-accounts/src` (stan z 03.10.2026; repozytorium usunięty później w Nexusie 1.0) | `nexus-one-1/nexus-account/service/src` (linia 1, usunięta 06.10.2026) |
| Stos | Python, FastAPI, SQLAlchemy, PostgreSQL 5433 (`nexus`), Valkey | NestJS + `oidc-provider` (`src/oidc/provider.factory.ts`), Kysely, PostgreSQL, Valkey | NestJS 12 (Fastify), Drizzle, PostgreSQL, Redis |
| Stan wdrożenia | produkcja `danaco-nexus.pl` (commit `1166b63a`), dostawca OIDC działa dla Nexus One (`docs/architektura/NEXUS-ONE-OIDC.md`); na produkcji 2 konta portalu, 0 wierszy w tabelach `oidc_*` (inwentarz migracja z Nexusa 1.0 – poza planem 2.0 rozdz. 2.3.1) | wyłącznie stos deweloperski Nexus Mail, `127.0.0.1:<port>` (README) | jako dostawca kont **niewdrożony** (ADR-0042: konta prowadzi Nexus); na produkcji działa tylko **tryb serwera Sync** (`src/nexus-sync/*`, `sync-main.ts`) weryfikujący tokeny Nexusa przez JWKS |
| Wystawca | `wystawca(settings)` = `DANACO_NEXUS_2_OIDC_WYSTAWCA` albo `DANACO_NEXUS_2_PUBLIC_URL` (`oidc/tokeny.py:37-39`), produkcja `danaco-nexus.pl` | `${PUBLIC_URL}/oidc`; ADR-0008: `https://accounts.danaco-nexus.pl` | własny (`tokens/jwks.controller.ts`, `/.well-known/nexus-configuration`) |
| Logowanie hasłem | tak: administrator (`api/auth.py` `/api/auth/login`, login `settings.admin_username`), klienci portalu (`api/modules/portal.py` `/api/portal/konto/logowanie`), Argon2 | tak, Argon2id, blokada po `LOGIN_MAX_FAILURES`, jednakowa odpowiedź dla nieznanego konta | tak, Argon2id, sprawdzanie wycieków k-anonimowo, blokada 15 min po 10 próbach (`test/auth-flow.test.ts:126`) |
| Sesje przeglądarkowe | dwie: `nexus_session` (tabela `sessions`, `db.py:122`) i `nexus_portal` (`portal_sessions`, `models/portal.py:88`), bezczynność 7 dni (`portal/konta.py:49`) | sesje `oidc-provider` (`oidc_payloads`), urządzenia = sesje (`devices.session_uid`) | `sessions` + ciasteczka `__Host-` z CSRF |
| Klucze urządzeń | `device_tokens` (`nxd_…`, `db.py:139`): Android, Desktop, rozszerzenie, „inne”; `sesja_hash` wiąże klucz z oknem aplikacji; na produkcji 3 aktywne, wszystkie `desktop` właściciela instalacji (migracja z Nexusa 1.0 — poza planem 2.0) | brak | `devices` (nazwa, platforma, wersja klienta) |
| OAuth / OIDC | kod + PKCE S256, `state`, `nonce` obowiązkowe, refresh tylko z `offline_access`, rotacja i unieważnienie rodziny przy ponownym użyciu (`oidc/serwis.py`), RFC 8707 `resource`, RFC 7009 revoke, end-session; brak `/introspect` | pełny `oidc-provider`: kod + PKCE, `client_credentials`, wskaźniki zasobów `urn:nexus:mail`, `urn:nexus:accounts`, `urn:nexus:control-plane`, `urn:nexus:assistant` | własne trasy `v1/auth/*`, `token/refresh`; zgodność Gaia `oauth2/v4/token` dla Chromium |
| Tokeny | access `at+jwt` ES256 15 min; ID 15 min; refresh 30 dni przesuwne; kod 60 s (`oidc/tokeny.py:27-28`, `oidc/serwis.py:26-27`) | access ES256 5 min; rotacja kluczy co 30 dni z publikacją 24 h przed użyciem | access ES256, JWKS z rotacją |
| Klucze podpisu | pliki `<kid>.pem` 0600 w `konfiguracja/oidc-klucze`, najnowszy aktywny od razu, poprzedni w JWKS przez 1 dobę (`oidc/klucze.py:23`) | tabela `signing_keys` (stany `next`/`current`/`retired`, prywatny klucz szyfrowany) | tabela `signing_keys` (szyfrowane) |
| MFA | **brak** | TOTP (ochrona przed powtórzeniem), 10 kodów zapasowych, passkeys jako drugi składnik, MFA wymuszane przez organizację | TOTP, kody zapasowe, passkeys jako drugi składnik |
| Passkeys | **brak** | WebAuthn L3, logowanie passkey-first (`interaction/:uid/passkey`) | WebAuthn L3, logowanie bez hasła (`v1/auth/passkey`) |
| Logowanie zewnętrzne | **brak** | brak (tylko schemat `federation_providers` dla organizacji, bez implementacji przepływu) | Google, Microsoft, Apple, GitHub (`src/oauth/providers.ts:6`) |
| SSO organizacji | **brak** (`oidc/zasady.py` — organizacje „etap E5”, dziś zawsze profil zwykły) | schemat OIDC/SAML, polityki MFA i haseł organizacji | OIDC i SAML 2.0, domena potwierdzona DNS TXT (`organizations/sso.service.ts`) |
| Odzyskiwanie hasła | `/api/portal/konto/odzyskiwanie` (czasowo zdradza istnienie konta — audyt 06) | bez ujawniania istnienia konta | bez ujawniania istnienia konta, limit wysyłek |
| Usunięcie konta | natychmiastowe, `usuwanie_konta.py` + `nexus_one_sync.py` (kolejka do serwera Sync); 409 przy opłacanym planie (`api/modules/portal.py` w. 818–869) | po karencji, z usunięciem skrzynek przez płaszczyznę sterowania (`DELETE /internal/accounts/{sub}`) | po karencji z anulowaniem (`privacy.controller.ts`) |
| Dziennik bezpieczeństwa | brak tabeli; zdarzenia w dziennikach aplikacji; `logowania_urzadzenia` (0 wierszy) | `security_events` | `audit_events` |
| Plan w tokenie | `nexus_plan` = kod planu handlowego (`osobisty`, `pro`, `zespol`, `bez_limitu`) albo `null`; `nexus_active` (`oidc/roszczenia.py:21,56-68`) | brak | własne `subscriptions.plan` ∈ {`free`, `plus`, `business`} |

### Tabele

| System | Tabele kont i logowania (klucze) |
|---|---|
| Nexus AI | `portal_users` (PK `id` UUID, unikalny `email`, `password_hash`, `name`, `company`, `plan`, `active`, `email_confirmed_at`); `portal_sessions` (PK `token_hash`, FK `user_id`); `portal_password_resets` (PK `token_hash`); `portal_email_confirmations` (PK `token_hash`); `sessions` (PK `token_hash`, `owner_id`); `device_tokens` (PK `id`, unikalny `token_hash`, `owner_id`, `kind`, `revoked`, `sesja_hash`); `settings` (`admin_username`, `admin_password_hash`); `oidc_kody` (PK `kod_hash`); `oidc_urzadzenia` (PK `id`); `oidc_rodziny` (PK `id`, FK `urzadzenie_id`); `oidc_refresh` (PK `token_hash`, FK `rodzina_id`); `oidc_hasla_chmury` (PK `id`, bez FK); `nexus_one_usuniecia_sync` (kolejka usunięć, 1 wpis); `portal_zgody`, `logowania_urzadzenia` (0 wierszy) |
| `nexus-mail-accounts` | `organizations` (PK `id`, unikalny `slug`, `mfa_required`, `password_min_length`); `users` (PK `id`, unikalny `lower(email)`, unikalny `lower(mail_address)`, `status` ∈ pending/active/disabled/deletion_scheduled, `roles[]`, `organization_id`); `verification_tokens` (PK `id`, unikalny `token_hash`, `purpose`); `totp_credentials` (PK `user_id`); `backup_codes` (PK `id`); `webauthn_credentials` (PK `id` = credential id); `devices` (PK `id`, unikalny `session_uid`); `oidc_payloads` (PK `id`,`kind`); `signing_keys` (PK `kid`, `state`); `oidc_clients` (PK `client_id`); `federation_providers` (PK `id`); `federated_identities` (PK `provider_id`,`subject`); `security_events` (PK `id` bigserial) — `src/database/migrations.ts` |
| `nexus-account` | `users`, `user_identities` (`provider`, `subject`), `email_tokens`, `totp_factors`, `recovery_codes`, `passkeys` (unikalny `credential_id`, `backup_eligible`, `backup_state`), `devices`, `sessions`, `refresh_tokens` (`family_id`, `replaced_by`), `browser_credentials`, `signing_keys`, `audit_events`, `subscriptions`, `organizations`, `organization_members`, `sso_connections`, `sync_accounts`, `sync_entities`, `data_exports`, `families`, `family_members`, `family_invitations`, `child_settings`, `organization_browser_policies` — `service/src/database/schema.ts` |

### Klienci OIDC dziś

| System | Klienci (źródło) |
|---|---|
| Nexus AI | `nexus-one-desktop` (powrót `<wystawca>/oauth/nexus-one/callback`), `nexus-one-android` (`<wystawca>/oauth/nexus-one/android`) — stały wykaz w `oidc/klienci.py:44-50`; odbiorcy `nexus-api` (zakresy `nexus.assistant`, `nexus.cloud`, `nexus.browser_policy`, `nexus.calendar`) i `nexus-one-sync` (`nexus.sync`) — `oidc/klienci.py:24-29` |
| `nexus-mail-accounts` | `nexus-webmail`, `nexus-account-center`, `nexus-mobile`, `nexus-admin` (publiczni, `authorization_code`+`refresh_token`), `nexus-account-center-service`, `nexus-admin-service` (`client_credentials`, `client_secret_basic`) — `nexus-mail-infra/compose/accounts/clients.json` |
| `nexus-account` | klient przeglądarki Nexus One (dziś wyłącznie u dostawcy Nexus AI, ADR-0050); warstwa Gaia `oauth2/v4/token`, `oauth2/v1/userinfo`, `o/oauth2/revoke` przekazuje do Nexusa (`nexus-sync/gaia-bridge.controller.ts`) |

### Najważniejsze różnice, które trzeba rozstrzygnąć

| Różnica | Rozstrzygnięcie w `nexus-identity` |
|---|---|
| Trzy różne `sub` (UUID Nexus AI, UUID `users.id` Nexus Mail, UUID Nexus One) | `sub` = UUID konta Nexus Home = `portal_users.id` (`docs/architecture/overview.md`, rozdziały „Klucz konta” i „Decyzje architektoniczne (ADR)”, ADR 5; migracja z Nexusa 1.0 – poza planem 2.0 rozdz. 2.4.1). Konta `nexus-mail-accounts` i `nexus-account` nie mają danych produkcyjnych kont (stos deweloperski / tryb Sync) — nie ma czego odwzorowywać poza `sync_accounts` serwera Sync, który już używa `sub` Nexusa (ADR-0050); identyfikator konta przyjmowany w dowolnej wersji UUID (stała `ADMIN_OWNER` ma wersję 0 — wymóg migracji) |
| Dwa rodzaje kont w Nexus AI: administrator instalacji (`ADMIN_OWNER` = `00000000-0000-0000-0000-0000000000a1`, `db.py:39`, logowanie loginem z `settings`) i klienci portalu | jeden model konta; konto właściciela instalacji ma `kind=operator`, kolumnę `login` i niezmieniony `sub` (decyzja „konto właściciela instalacji jako konto `kind=operator`”, migracja z Nexusa 1.0 – poza planem 2.0 D2) |
| Czas życia access tokenu 15 min (Nexus AI) wobec 5 min (Mail) | 15 min dla tokenów użytkownika (bez zmiany dla Nexus One); 5 min dla tokenów usług (załącznik „Uwierzytelnianie między usługami” w `docs/architecture/overview.md`); cofnięcie natychmiastowe przez sprawdzenie rodziny u serwerów zasobów z pamięcią cofnięć (rozdział „Cofanie i jego skutek u serwerów zasobów”) |
| Rotacja kluczy: natychmiastowa (Nexus AI) wobec publikacji 24 h przed użyciem (Mail) | publikacja 24 h przed użyciem — wymóg Stalwarta (ADR-0008 pkt 4: nieznany `kid` pobiera JWKS dopiero po ≥ 300 s) — decyzja „rotacja kluczy ze stanem `next` publikowanym 24 h przed użyciem” |
| Klienci w kodzie (Nexus AI) wobec klientów w bazie (Mail) | rejestr klientów w bazie `clients`, zasiewany plikiem z repozytorium (rozdział „Rejestr klientów OIDC (25 repozytoriów)”) |
| Usunięcie natychmiastowe (Nexus AI) wobec karencji (Mail, One) | usuwanie dwufazowe bez karencji: natychmiastowa blokada i `identity.account.deleted` (żądanie), dane tożsamości usuwane po potwierdzeniach wszystkich składników (`identity.account.purged`) — rozdział „Usunięcie konta — jedna procedura”; karencja — sprawa „usunięcie konta natychmiast czy z karencją” do decyzji właściciela |
| Ekrany logowania: portal Nexus AI (`frontend/src/portal/strony/Konto.tsx`), `interaction` w `nexus-mail-accounts`, ekrany `nexus-account` | jeden zestaw ekranów `/zaloguj…` w `nexus-home` na hoście wystawcy (`docs/architecture/home.md`, rozdział „Ekran logowania `/zaloguj`”) na API interakcji `nexus-identity` (rozdział „API interakcji logowania `/api/identity/v1` (bez tokenu) dla ekranów `/zaloguj…`”) — decyzja „ekrany logowania należą do `nexus-home`” |

### Co przechodzi, co wydzielić, co zbudować, co wygasić

| Źródło (ścieżka) | Działanie | Miejsce docelowe |
|---|---|---|
| `nexus-ai/backend/nexus/oidc/serwis.py` (kody, rodziny, rotacja, urządzenia, `sprzataj`) | **przechodzi** | `nexus-identity/apps/api/src/nexus_identity/oauth/grants.py`, `families.py` |
| `oidc/tokeny.py` (podpis, weryfikacja, `wymagaj_tokenu`) | **przechodzi**; zależność FastAPI `wymagaj_tokenu` **wydzielić** do pakietu klienckiego | `apps/api/src/nexus_identity/tokens/`; pakiet `nexus-identity-client` (Python), który dostarcza weryfikację do biblioteki wspólnej `nexus-platform/pakiety/api-python` (`docs/architecture/overview.md`, załącznik „Kontrakty wspólne — treść pełna”) |
| `oidc/klucze.py` (magazyn PEM, rotacja, blokada pliku) | **przechodzi** ze zmianą stanów kluczy (`next`/`current`/`retired`) | `apps/api/src/nexus_identity/keys/store.py` |
| `oidc/klienci.py` (stały wykaz, `odbiorcy`) | **zastąpić** rejestrem w bazie; logika `odbiorcy` przechodzi | `apps/api/src/nexus_identity/clients/` |
| `oidc/roszczenia.py` (`plan_i_aktywnosc`, `roszczenia_konta`) | `plan_i_aktywnosc` **wydzielić** do `nexus-billing/entitlements/engine.py` (`docs/architecture/billing.md`, część U, rozdział „Przechodzi / wydzielić / zbudować / wygasić”); `roszczenia_konta` **przepisać** na odczyt migawki uprawnień | `apps/api/src/nexus_identity/claims/` |
| `oidc/usluga.py` (402 `wymagana_usluga_nexus`) | **wydzielić** do biblioteki `nexus-entitlements` (odmowę 402 wydają serwery zasobów, typ `wymagany-premium` — załącznik „Katalog typów błędów (RFC 9457)” w `docs/architecture/overview.md`) | poza identity |
| `oidc/zasady.py` (zasady profilu przeglądarki) | **wydzielić** do `nexus-one` — dane organizacji z API identity | poza identity |
| `oidc/chmura.py`, tabela `oidc_hasla_chmury` (hasła aplikacji Nextcloud urządzeń) | **wydzielić** do `nexus-cloud` (tabela `nexus_cloud.app_passwords` — migracja z Nexusa 1.0 – poza planem 2.0 rozdz. 2.4.2) sterowanego zdarzeniami `identity.device.revoked`, `identity.session.revoked`, `identity.credentials.changed` | poza identity |
| `api/oidc.py` (trasy `/.well-known/*`, `/oauth/*`) | **przechodzi** | `apps/api/src/nexus_identity/api/oauth.py` |
| `api/auth.py` (logowanie administratora, `LoginThrottle`, `device_session`, `require_session`, konto próbne `/gosc`, `/sso` dla `forward_auth`, `/me`) | logowanie i licznik **przechodzą** (logowanie wyłącznie adresem e-mail; login administratora z `settings.admin_username` zastępuje adres konta operatora — sprawa migracja z Nexusa 1.0 – poza planem 2.0); `require_session` i `device_session` **wydzielić** do pakietu klienckiego; `/sso` **przechodzi** jako `/api/identity/v1/sso/forward-auth` (trasa przejściowa) | `apps/api/src/nexus_identity/login/`, `apps/api/src/nexus_identity/forward_auth/` |
| `portal/konta.py` (rejestracja, polityka haseł, sesje, odzyskiwanie, potwierdzenie adresu, usunięcie) | **przechodzi** | `apps/api/src/nexus_identity/accounts/`, `recovery/` |
| `frontend/src/portal/strony/Konto.tsx` w. 187–440 (widoki logowania, rejestracji, odzyskiwania, nowego hasła, potwierdzenia adresu), `konto.test.tsx` | **przechodzi do `nexus-home`** jako specyfikacja ekranów `/zaloguj…` (`docs/architecture/home.md`, rozdział „Ekran logowania `/zaloguj`”; krok „Ekran /zaloguj”); `nexus-identity` dostarcza wyłącznie API interakcji | `nexus-home/nexus-home-app/apps/home-web` (wejście `auth`) |
| `api/modules/portal.py` trasy `/api/portal/konto/*` (wiersze 660–949) | **przechodzi** pod `/api/identity/v1/...`; stare trasy po oknie przełączenia migracji (tożsamość, płatności, profil Home) — 410 z `Location` ekranu `/zaloguj` | `apps/api/src/nexus_identity/api/` |
| `api/modules/konto.py` (`/api/konto/haslo`, `/sesje`, `/sesje/zakoncz-pozostale`) | części tożsamościowe **przechodzą**; profil, `company` i preferencje (w tym język i strefa czasowa) zostają w `nexus-home` (`docs/architecture/home.md`) | `apps/api/src/nexus_identity/api/me.py` |
| `api/modules/urzadzenia.py` (`/api/urzadzenia`) | lista i cofanie **przechodzą**; wydawanie nowych kluczy `nxd_` **wygasić** w oknie przełączenia migracji (tożsamość, płatności, profil Home); istniejące klucze działają do wygaszenia po rozwiązaniu „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” (rozdział „Warunki wygaszenia `nexus-mail-accounts`, `nexus-account` i kluczy `nxd_`” w plan wykonawczy `identity` (poza repozytorium)) albo do 90 dni bez użycia | `apps/api/src/nexus_identity/devices/` |
| `models/oidc.py`, `models/portal.py` (konta i sesje), `db.py` (`UserSession`, `DeviceToken`) | schemat **przechodzi** do bazy `nexus_identity` (nazwy angielskie, decyzja „nazwy tabel nowej bazy po angielsku”); dane przenosi skrypt bazodanowy `nexus-platform/migrations/tozsamosc` w oknie przełączenia migracji (tożsamość, płatności, profil Home) (krok „Skrypt nexus-platform/migrations/tozsamosc/{przenies,sprawdz}.py”) | `migrations/` (Alembic); skrypt `nexus-platform/migrations/tozsamosc/{przenies,sprawdz}.py` (wspólny artefakt tego kroku i planu migracji) |
| `usuwanie_konta.py` | część sterująca **przechodzi** jako procedura usunięcia; kasowanie danych aplikacji (rozmowy, pliki, strony, chmura, skrzynki) **wydzielić** do odbiorców usunięcia w aplikacjach i usługach | `apps/api/src/nexus_identity/deletion/` |
| `nexus_one_sync.py`, `kontrole/usuwanie_sync.py` (łatka audytu) | **zastąpić** ogólnym mechanizmem potwierdzeń (rozdział „Usunięcie konta — jedna procedura”); serwer Sync jest odbiorcą `one`; wpis kolejki `nexus_one_usuniecia_sync` przenosi skrypt `migrations/tozsamosc` jako wiersz `deletion_receipts` odbiorcy `one` | `apps/api/src/nexus_identity/deletion/` |
| `docs/architektura/NEXUS-ONE-OIDC.md` | **przechodzi** jako dokumentacja kontraktu | `docs/kontrakt-oidc.md` |
| `backend/tests/test_oidc.py` (41 testów), `test_portal.py`, `test_konto.py`, `test_izolacja_kont.py`, `test_konto_probne.py`, `test_usuwanie_konta.py`, `test_nexus_one.py`, `test_nexus_one_sync.py` (części tożsamościowe) | **przechodzą** jako testy regresji | `tests/` |
| `nexus-mail-accounts/src/mfa/{totp,backup-codes,webauthn}.service.ts`, `test/integration/passkeys.test.ts`, `services.test.ts` (TOTP) | **specyfikacja zachowania** — implementacja od nowa w Pythonie, przypadki testowe przenoszone 1:1 | `apps/api/src/nexus_identity/mfa/`, `passkeys/` |
| `nexus-mail-accounts/src/oidc/signing-keys.service.ts`, `test/integration/key-rotation.test.ts` | specyfikacja rotacji z publikacją z wyprzedzeniem | `apps/api/src/nexus_identity/keys/` |
| `nexus-account/service/src/oauth/*`, `test/oauth.test.ts`, `test/oauth-idp.ts` | specyfikacja logowania Google/Microsoft/Apple/GitHub | `apps/api/src/nexus_identity/external/` |
| `nexus-account/service/src/organizations/*`, `test/organizations-sso.test.ts`, `test/saml-idp.ts` | specyfikacja organizacji i SSO OIDC/SAML | `apps/api/src/nexus_identity/organizations/`, `sso/` |
| `nexus-account/service/src/auth/{totp,passkey}.service.ts`, `mfa-challenge.ts`, `test/mfa-and-me.test.ts`, `passkeys*.test.ts`, `privacy.test.ts` | specyfikacja MFA, passkeys, wyzwań, usunięcia | jak wyżej |
| **Zbudować od nowa** | — | rejestr klientów i serwerów zasobów w bazie; `client_credentials` z `private_key_jwt`; wymiana tokenu RFC 8693; `/oauth/introspect`; dziennik `security_events`; skrzynka nadawcza zdarzeń `identity.*`; klient uprawnień `nexus-billing` z pamięcią podręczną i rezerwacją `home.devices`; procedura usunięcia z doręczeniami i potwierdzeniami; tokeny aplikacji natywnych (RFC 8252); trasy operatora `/api/identity/v1/internal/admin/*`; projekcja `home.preferences.changed`; skrypt `migrations/tozsamosc`; SSO do Nextcloud przez OIDC; katalog OIDC Stalwarta produkcji |
| **Wygasić** | — | trasy `/api/auth/login`, `/api/portal/konto/*` w Nexus AI (okno przełączenia migracji (tożsamość, płatności, profil Home), krok „Skrypt nexus-platform/migrations/tozsamosc/{przenies,sprawdz}.py”); wydawanie `nxd_` (to samo okno); klucze `nxd_` po rozwiązaniu „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” (warunek „wygaszenie kluczy `nxd_`” w plan wykonawczy `identity` (poza repozytorium)); `nexus-mail-accounts` (krok „Wygaszenie nexus-mail-accounts i funkcji kont nexus-account”); funkcje kont w `nexus-account` (ten sam krok) — tryb serwera Sync zostaje w `nexus-one` |

## Repozytorium i moduły

Repozytorium `nexus-home/kod/konta`. Stos: Python 3.12 (jak produkcja Nexus AI, audyt 06 „CI na innym Pythonie”; wersja z załącznika „Wersje narzędzi” w `docs/architecture/overview.md`), FastAPI, SQLAlchemy 2 async, Alembic, PostgreSQL (baza `nexus_identity`, rola `nexus_identity_app`, przedsionek `nexus_identity_test`, przedsionek repozytorium `nexus_identity_przedsionek`), Valkey (użytkownik ACL `nexus_identity`: liczniki, pamięć uprawnień, wyzwania, lista cofnięć). Brak interfejsu użytkownika w repozytorium: ekrany `/zaloguj…` buduje `nexus-home` (`docs/architecture/home.md`, rozdział „Ekran logowania `/zaloguj`”). Uzasadnienie stosu: kod produkcyjny dostawcy jest w Pythonie i działa dla Nexus One; przepisanie na NestJS (stos `nexus-mail-accounts`) zerwałoby ciągłość produkcji (decyzja „`nexus-identity` w Pythonie/FastAPI na kodzie Nexus AI”).

```
nexus-identity/
├── apps/api/src/nexus_identity/
│   ├── app.py                 # fabryka FastAPI: router publiczny (port 9210) i wewnętrzny (port 9211)
│   ├── config.py              # ustawienia (zmienne DANACO_NEXUS_2_IDENTITY_*), walidacja przy starcie
│   ├── db.py, models/         # SQLAlchemy: konta, poświadczenia, sesje, urządzenia, klienci, zdarzenia
│   ├── accounts/              # rejestracja, konta próbne, adres, stany konta, projekcja preferencji z Nexus Home
│   ├── login/                 # hasło (Argon2), licznik prób (Valkey), wyzwanie MFA, sesja __Host-nexus_id
│   ├── interactions/          # API interakcji dla ekranów /zaloguj… (stan, kroki, zgoda, kontynuacja)
│   ├── mfa/                   # TOTP (RFC 6238), kody zapasowe
│   ├── passkeys/              # WebAuthn L3: rejestracja, logowanie bez hasła, drugi składnik
│   ├── external/              # Google, Microsoft, Apple (OIDC), GitHub (OAuth 2 + API adresów)
│   ├── organizations/         # organizacje, członkowie, domena (DNS TXT), polityki MFA i haseł
│   ├── sso/                   # SSO organizacji: OIDC i SAML 2.0
│   ├── oauth/                 # authorize, token, revoke, introspect, end-session, token-exchange; PKCE; rodziny
│   ├── tokens/                # JWT ES256 (access, ID, tokeny usług, tokeny wymienione), weryfikacja
│   ├── keys/                  # magazyn kluczy ES256, stany next/current/retired, JWKS
│   ├── clients/               # rejestr klientów i serwerów zasobów, private_key_jwt, zgody
│   ├── claims/                # oświadczenia konta i planu; klient nexus-billing; pamięć podręczna
│   ├── devices/               # urządzenia OIDC, klucze nxd_ (device_keys), limit home.devices, lista i cofanie
│   ├── recovery/              # odzyskiwanie hasła, zmiana adresu, potwierdzenie adresu
│   ├── deletion/              # procedura usunięcia, doręczenia, potwierdzenia (receipts), ponawianie
│   ├── admin/                 # trasy operatora /api/identity/v1/internal/admin/* (disable, enable, revoke-sessions, mfa/reset, rejestr, klucze)
│   ├── events/                # skrzynka nadawcza identity.*, wysyłka na szynę (rozwiązanie „Wspólne dane i synchronizacja” w `docs/adr/0004-shared-data-and-sync.md`), odbiór billing.* i home.*
│   ├── security_log/          # dziennik security_events
│   ├── forward_auth/          # przejściowy forward_auth dla Nextcloud
│   ├── health/                # /health/live, /health/ready, /api/identity/v1/internal/queues* (`docs/architecture/overview.md`, załącznik „Kontrola stanu, metryki i trasy operacyjne”)
│   ├── api/                   # routery: oauth.py, identity.py, interactions.py, me.py, organizations.py, internal.py, admin.py
│   └── worker.py              # proces roboczy: skrzynka nadawcza, doręczenia usunięć, rotacja kluczy, sprzątanie
├── packages/nexus-identity-client/   # Python: weryfikacja JWT z JWKS, lista cofnięć, introspekcja (nxd_)
├── packages/identity-client-ts/      # TypeScript (@nexus/identity-client) dla backendów Node
├── config/clients/                   # zasiew rejestru: clients.json, resources.json, deletion-consumers.json
├── migrations/                # Alembic
├── tests/                     # pytest: jednostkowe, integracyjne (PostgreSQL, Valkey), kontraktowe
├── tests/e2e/                 # Playwright na ekranach /zaloguj z artefaktu nexus-home: logowanie, MFA, passkeys (wirtualny uwierzytelniacz), Nexus One
├── deploy/                    # plik domeny Apple, wpis rejestru składników (`docs/architecture/platform.md` część E)
├── openapi/openapi.json       # opis API generowany z kodu (`docs/architecture/overview.md`, załącznik „Adresy, format, opis”)
└── docs/                      # kontrakt OIDC, kontrakty SSO, procedura usunięcia, runbook kluczy
```

Skrypt przeniesienia danych nie leży w tym repozytorium: `nexus-platform/migrations/tozsamosc/{przenies,sprawdz}.py` (migracja z Nexusa 1.0 — poza planem 2.0) powstaje w kroku „Skrypt nexus-platform/migrations/tozsamosc/{przenies,sprawdz}.py”, a uruchamia go krok „Okno przełączenia migracji: tożsamość, płatności, profil Home” w tym oknie. Fragment Caddy dla identity jest generowany z rejestru `skladniki.json`, nie z repozytorium składnika.

Usługi systemd (`docs/architecture/overview.md`, załącznik „Konwencja środowisk”; `docs/architecture/platform.md`, część E, rozdział „Tabela docelowa: 26 składników”): `danaco-nexus-identity` (API, uvicorn; HTTP `127.0.0.1:<port>`, wewnętrzny `127.0.0.1:<port>` z `/metrics`), `danaco-nexus-identity-worker` (proces roboczy), warianty `-test` i `-przedsionek`. Konta systemowe `nexus-identity`, `nexus-identity-test`, `nexus-identity-przedsionek`; sekrety w `<srod>/identity/sekrety/` (`docs/architecture/platform.md`, część E, rozdział „Sekrety: miejsca i rotacja”).

## Interfejsy

### Trasy OIDC/OAuth (bez prefiksu `/api`, port publiczny 9210)

Ścieżki zostają pod `/oauth/…` jak dziś — Nexus One ma je w konfiguracji (`DANACO_NEXUS_2_TOKEN_URL` domyślnie `<DANACO_NEXUS_2_ISSUER>/oauth/…`, `nexus-sync/config.ts`; ADR-0050 pkt 1). Decyzja „Trasy OAuth pod `/oauth/…`”. Caddy kieruje do identity: `/.well-known/openid-configuration`, `/.well-known/oauth-authorization-server`, `/.well-known/jwks.json`, `/.well-known/apple-developer-domain-association.txt`, `/oauth/*`, `/api/identity/v1/*` (wpis `identity` w `nexus-platform/uslugi/skladniki.json`, render z rozdziału „Caddy: jedno źródło konfiguracji” w `docs/architecture/platform.md`, część E). Na tym samym hoście `/zaloguj*` kieruje do plików `nexus-home`.

| Metoda | Ścieżka | Opis | Stan |
|---|---|---|---|
| GET | `/.well-known/openid-configuration` | odkrywanie OIDC: `issuer`, punkty, `scopes_supported` (katalog `docs/architecture/billing.md` część U, bez zakresów `nexus.<id>.internal`), `claims_supported` (w tym `nexus_plan`, `nexus_active`, `nexus_tier`, `nexus_org`, `nexus_ent_v`, `amr`, `acr`), `code_challenge_methods_supported=["S256"]`, `grant_types_supported` (`authorization_code`, `refresh_token`, `client_credentials`, `urn:ietf:params:oauth:grant-type:token-exchange`), `token_endpoint_auth_methods_supported` (`none`, `private_key_jwt`, `client_secret_basic` — tylko Nextcloud, decyzja „`nexus-cloud-web` z `client_secret_basic`”), `token_endpoint_auth_signing_alg_values_supported=["ES256"]`, `authorization_response_iss_parameter_supported=true` | jest; rozszerzyć |
| GET | `/.well-known/oauth-authorization-server` | RFC 8414, ta sama treść | nowe |
| GET | `/.well-known/jwks.json` | klucze `current` + `next` + `retired` w okresie retencji; `Cache-Control: max-age=300` | jest; zmienić stany |
| GET | `/oauth/authorize` | `response_type=code`, PKCE S256, `state`, `nonce` (obowiązkowe dla `openid`), `redirect_uri` dokładnie z rejestru, `scope`, `resource` (RFC 8707), `prompt` (`none`, `login`, `consent`, `create`), `max_age`, `acr_values` (`urn:nexus:acr:mfa`), `login_hint`, `device_id` (identyfikator instalacji klienta natywnego), `device_name`; bez sesji, z `prompt=login` albo `prompt=create` — `302 /zaloguj?interakcja=<id>` (ekran `nexus-home`) | jest; rozszerzyć |
| POST | `/oauth/token` | `authorization_code`, `refresh_token`, `client_credentials` (tylko klienci usług), `urn:ietf:params:oauth:grant-type:token-exchange` (tylko klienci z `nexus.identity.internal`, załącznik „Uwierzytelnianie między usługami” w `docs/architecture/overview.md`); uwierzytelnienie klienta poufnego `private_key_jwt` (RFC 7523, `client_assertion` ES256, `jti` jednorazowy, `aud` = adres `/oauth/token`); opcjonalnie `resource`, `scope` (zawężenie); błędy RFC 6749 §5.2; 429 po 30 nieudanych wymianach / 15 min z adresu | jest; dodać `client_credentials`, wymianę i `private_key_jwt` |
| GET, POST | `/oauth/userinfo` | Bearer z `openid`; oświadczenia według zakresów; CORS dla pochodzeń aplikacji z rejestru (`docs/architecture/design.md`, rozdział „Adresy aplikacji — decyzja”) | jest; dodać CORS |
| POST | `/oauth/revoke` | RFC 7009; refresh albo access token; unieważnia rodzinę | jest |
| POST | `/oauth/introspect` | RFC 7662; wyłącznie klienci usług z zakresem `nexus.identity.internal`; zwraca `active`, `sub`, `client_id`, `scope`, `aud`, `exp`, `sid`, `token_type` (`access_token`/`nxd`); dla klucza `nxd_` (`token_type_hint=nxd`): `active` dopóki wiersz `device_keys` nie jest cofnięty i konto aktywne, dodatkowo `device_id` | nowe |
| GET, POST | `/oauth/end-session` | `id_token_hint`, `post_logout_redirect_uri` (z rejestru), `state`; kończy sesję przeglądarkową `__Host-nexus_id` i rodziny klientów webowych tej sesji | jest; rozszerzyć |
| GET | `/oauth/nexus-one/callback`, `/oauth/nexus-one/android` | strony zapasowe „Zalogowano” Nexus One | jest |

### API interakcji logowania `/api/identity/v1` (bez tokenu) dla ekranów `/zaloguj…`

Ekrany interakcji (`/zaloguj?interakcja=<id>` z widokiem wybieranym przez krok interakcji — logowanie, rejestracja, MFA, konfiguracja MFA, zgoda, limit urządzeń — oraz `/zaloguj/potwierdzenie`, `/zaloguj/odzyskiwanie`, `/zaloguj/nowe-haslo`) projektuje i buduje `nexus-home` (`docs/architecture/home.md`, rozdział „Ekran logowania `/zaloguj`”, aplikacja `apps/login`, krok „Ekran /zaloguj”); Caddy podaje je na hoście wystawcy (`danaco-nexus.pl/zaloguj`, przedsionek `https://test.danaco-nexus.pl/zaloguj`). `nexus-identity` odpowiada za kontrakt poniżej i za trzy adresy, które sam generuje:

| Adres generowany przez identity | Kiedy |
|---|---|
| `{issuer}/zaloguj?interakcja=<id>` | `302` z `/oauth/authorize` bez ważnej sesji; krok interakcji: `password` (`prompt=login` albo brak `prompt`) albo `register` (`prompt=create`) — ekran wybiera widok z `GET /api/identity/v1/interactions/{id}` (`docs/architecture/home.md`, rozdział „Widoki, wejścia i wywołania `nexus-identity`”) |
| `{issuer}/zaloguj/potwierdzenie?token=<t>` | odnośnik w wiadomości potwierdzającej adres (rejestracja, zmiana adresu) |
| `{issuer}/zaloguj/nowe-haslo?token=<t>` | odnośnik w wiadomości resetu hasła |
| `{issuer}/zaloguj?blad=<kod>` | interakcja wygasła, przerwana, nieznany dostawca; `kod` ∈ {`interakcja_wygasla`, `interakcja_przerwana`, `dostawca_niedostepny`, `limit_urzadzen`} |
| `{issuer}/zaloguj?wylogowano=1` | `end-session` bez `post_logout_redirect_uri` |

Ochrona: ciasteczko `__Host-nexus_id` (HttpOnly, Secure, `SameSite=Lax`, ścieżka `/`, bez `Domain`) ustawia wyłącznie `nexus-identity`; każde `POST`/`DELETE` wymaga nagłówka `X-Nexus-Request: 1` i zgodnego `Origin` (`docs/architecture/overview.md`, załącznik „Adresy, format, opis”); każde `POST` tworzące zasób przyjmuje `Idempotency-Key` (`docs/architecture/overview.md`, załącznik „Idempotencja (`Idempotency-Key`)”; obowiązkowy dla rejestracji). Odpowiedzi sukcesu kroków logowania niosą `{"next": "<krok>"}` albo `{"redirect_to": "<adres kontynuacji>"}` (wymóg `docs/architecture/home.md`, rozdział „Ekran logowania `/zaloguj`”).

| Metoda | Ścieżka API | Opis |
|---|---|---|
| POST | `/api/identity/v1/registrations` | rejestracja `{interaction_id, email, password, display_name, locale, accept_terms}` (polityka: min. 12 znaków, `portal/konta.py:44`; captcha — sprawa „dostawca captcha przy rejestracji i resecie”); `signup_context` (`{plan, tier, app, source}`) identity bierze z parametru `nexus_signup` interakcji (`/oauth/authorize`) i zapisuje w `identity.account.created` |
| POST | `/api/identity/v1/registrations/verify` | potwierdzenie adresu tokenem z wiadomości |
| POST | `/api/identity/v1/registrations/verify/resend` | ponowna wysyłka (jednakowa odpowiedź) |
| POST | `/api/identity/v1/trial-accounts` | konto próbne `kind='trial'` (dziś `/api/auth/gosc`, `auth.py:522`; ścieżka `/wyprobuj` zakłada konto dopiero po kliknięciu „Zacznij”); limit na adres IP |
| GET | `/api/identity/v1/interactions/{id}` | stan interakcji: klient (`client_id`, nazwa), `prompt`, żądane zakresy, wymagane kroki (`password`, `mfa`, `enroll_mfa`, `consent`, `device_limit`), pola captcha |
| POST | `/api/identity/v1/sessions` | logowanie `{interaction_id, email, password}`; odpowiedź `200 {"redirect_to"}` albo `200 {"next":"mfa","challenge_id","methods":[...]}`; zawsze dwie weryfikacje Argon2 (audyt 06) |
| POST | `/api/identity/v1/sessions/mfa/totp` | drugi składnik TOTP do wyzwania |
| POST | `/api/identity/v1/sessions/mfa/recovery-code` | drugi składnik kodem zapasowym |
| POST | `/api/identity/v1/sessions/mfa/passkey/options` | opcje WebAuthn dla wyzwania (tylko gdy konto ma passkey) |
| POST | `/api/identity/v1/sessions/mfa/passkey` | drugi składnik passkey |
| POST | `/api/identity/v1/sessions/passkey/options` | logowanie bez hasła: opcje dla poświadczeń odkrywalnych |
| POST | `/api/identity/v1/sessions/passkey` | logowanie bez hasła: asercja |
| POST | `/api/identity/v1/sessions/mfa/enroll/totp` | rejestracja TOTP w trakcie logowania (organizacja z `mfa_required`, klient z `nexus.platform`) |
| GET | `/api/identity/v1/sessions/current` | bieżąca sesja przeglądarkowa (konto, metody, `auth_time`, `amr`) |
| DELETE | `/api/identity/v1/sessions/current` | wylogowanie przeglądarki (kończy rodziny klientów webowych tej sesji) |
| POST | `/api/identity/v1/interactions/{id}/consent` | zgoda na zakresy |
| POST | `/api/identity/v1/interactions/{id}/continue` | dokończenie interakcji po zalogowaniu: przecięcie zakresów, rezerwacja `home.devices` dla nowej instalacji; `200 {"redirect_to"}` albo `429` problem `limit-planu` (`limit_name=home.devices`, `limit`, `used`, `requested`, `unit`, `plan`, `upgrade_url`; dodatkowo `devices` — lista aktywnych urządzeń do cofnięcia) |
| POST | `/api/identity/v1/interactions/{id}/devices/{device_id}/revoke` | cofnięcie urządzenia z ekranu limitu (sesja `__Host-nexus_id` z tej interakcji); potem ekran ponawia `continue` |
| POST | `/api/identity/v1/interactions/{id}/abort` | przerwanie (powrót `error=access_denied`) |
| GET | `/api/identity/v1/external/providers` | włączeni dostawcy zewnętrzni |
| GET | `/api/identity/v1/external/{provider}/start` | `provider` ∈ {`google`, `microsoft`, `apple`, `github`}; PKCE, `state`, `nonce` |
| GET, POST | `/api/identity/v1/external/{provider}/callback` | powrót (POST dla Apple `form_post`) |
| POST | `/api/identity/v1/sso/discover` | wykrycie SSO organizacji po domenie adresu |
| GET | `/api/identity/v1/sso/{connection_id}/start` | start SSO organizacji |
| GET | `/api/identity/v1/sso/{connection_id}/oidc/callback` | powrót OIDC organizacji |
| POST | `/api/identity/v1/sso/{connection_id}/saml/acs` | SAML 2.0 ACS |
| GET | `/api/identity/v1/sso/{connection_id}/saml/metadata` | metadane SP |
| POST | `/api/identity/v1/password-resets` | żądanie resetu; odpowiedź przed wysyłką poczty (`BackgroundTasks`, audyt 06) |
| POST | `/api/identity/v1/password-resets/complete` | nowe hasło tokenem; pole `sign_out_everywhere` (bool, domyślnie `true`) — użytkownik wybiera, czy zakończyć wszystkie sesje, rodziny i klucze `nxd_` (decyzja właściciela 04.10.2026) |
| POST | `/api/identity/v1/email-changes/confirm` | potwierdzenie nowego adresu |
| GET | `/api/identity/v1/deletions/{deletion_id}` | stan procedury usunięcia dla wylogowanego klienta (`status` ∈ {`requested`, `delivering`, `completed`}, `requested_at`, `completed_at`; bez danych osobowych; identyfikator zna tylko właściciel konta) |

### API `/api/identity/v1/me` — konto zalogowanego (Bearer z `aud` `nexus-identity` i zakresem `nexus.identity`)

Ekrany korzystające z tych tras projektuje `docs/architecture/home.md` (BFF Nexus Home woła je tokenem klienta `nexus-home-web`). Operacje wrażliwe (oznaczone *) wymagają świeżego uwierzytelnienia: `auth_time` ≤ 600 s (`docs/architecture/overview.md`, załącznik „Adresy, format, opis”), inaczej `401` z `type` `danaco-nexus.pl/problemy/wymagane-logowanie`, rozszerzenia `max_age: 600` i `login_url`; klient ponawia przez `/oauth/authorize?prompt=login&max_age=600`.

| Metoda | Ścieżka | Opis |
|---|---|---|
| GET | `/api/identity/v1/me` | tożsamość: `sub`, `email`, `email_verified`, `display_name`, `kind`, `status`, `locale` i `time_zone` (kopia z Nexus Home, tylko do odczytu), `organization_ids` |
| PATCH | `/api/identity/v1/me` | zmiana `display_name`; pola `locale`, `time_zone`, `company` odrzucane `422` (właściciel: `nexus-home`) |
| POST | `/api/identity/v1/me/password` * | zmiana hasła; pole `sign_out_other_devices` (bool, domyślnie `true`) — użytkownik wybiera, czy cofnąć sesje, rodziny i klucze `nxd_` poza bieżącym (decyzja właściciela 04.10.2026) |
| POST | `/api/identity/v1/me/email` * | zmiana adresu (wysyłka potwierdzenia na nowy) |
| GET | `/api/identity/v1/me/mfa` | stan: TOTP, liczba kodów zapasowych, passkeys |
| POST | `/api/identity/v1/me/mfa/totp` * | rozpoczęcie: sekret i `otpauth://` |
| POST | `/api/identity/v1/me/mfa/totp/confirm` | potwierdzenie kodem; wydaje 10 kodów zapasowych |
| DELETE | `/api/identity/v1/me/mfa/totp` * | wyłączenie; kończy pozostałe sesje |
| POST | `/api/identity/v1/me/mfa/recovery-codes` * | nowy komplet 10 kodów (stare unieważnione) |
| GET | `/api/identity/v1/me/passkeys` | lista |
| POST | `/api/identity/v1/me/passkeys/options` * | opcje rejestracji |
| POST | `/api/identity/v1/me/passkeys` | rejestracja |
| PATCH | `/api/identity/v1/me/passkeys/{id}` | zmiana nazwy |
| DELETE | `/api/identity/v1/me/passkeys/{id}` * | usunięcie |
| GET | `/api/identity/v1/me/external-identities` | połączone konta zewnętrzne |
| GET | `/api/identity/v1/me/external-identities/{provider}/link` * | start łączenia |
| DELETE | `/api/identity/v1/me/external-identities/{provider}` * | odłączenie (odmowa `409 konflikt`, gdy to jedyna metoda logowania) |
| GET | `/api/identity/v1/me/sessions` | sesje przeglądarkowe |
| DELETE | `/api/identity/v1/me/sessions/{id}` | zakończenie sesji |
| POST | `/api/identity/v1/me/sessions/revoke-others` | zakończenie pozostałych |
| GET | `/api/identity/v1/me/devices` | lista łączna: urządzenia OIDC (Nexus One, aplikacje natywne) i klucze `nxd_` (`device_keys`); pola `id`, `kind` (`desktop`/`android`/`ios`/`extension`/`other`), `credential_type` (`oidc`/`device_key`), `name`, `client_id`, `created_at`, `last_seen_at`, `counts_to_limit` (bool) |
| PATCH | `/api/identity/v1/me/devices/{id}` | zmiana nazwy |
| DELETE | `/api/identity/v1/me/devices/{id}` | cofnięcie: rodziny albo klucz od razu nieważne, pomiar `home.devices` do `nexus-billing`, zdarzenie `identity.device.revoked` |
| GET | `/api/identity/v1/me/consents` | zgody dla klientów spoza pierwszej strony |
| DELETE | `/api/identity/v1/me/consents/{client_id}` | cofnięcie zgody i rodzin klienta |
| GET | `/api/identity/v1/me/security-events` | dziennik bezpieczeństwa konta, w tym historia logowań (`type` `login.*`; kursor `limit`/`cursor`, `docs/architecture/overview.md`, załącznik „Paginacja, filtrowanie, sortowanie”) |
| POST | `/api/identity/v1/me/exports` * | zlecenie eksportu danych całego konta (`docs/architecture/overview.md`, załącznik „Usunięcie konta i eksport danych”): `202 {"export_id","status":"requested"}`, publikacja `identity.account.export_requested`; limit 1 na 24 h |
| GET | `/api/identity/v1/me/exports/{export_id}` | stan eksportu: `status` ∈ {`requested`, `collecting`, `ready`, `failed`}, `parts` (`component`, `status`), `download_url` (po `ready`), `expires_at` |
| POST | `/api/identity/v1/me/deletion` * | usunięcie konta (`Idempotency-Key` obowiązkowy; słowo `USUWAM`, `portal/konta.py:50`); `202 {"deletion_id","status":"requested","status_url"}` po transakcji blokady (rozdział „Przebieg”, kroki przebiegu 1–3); `409` typ `konflikt` (`conflict=runs_in_progress`) z `running_runs` i `retry_after_seconds` (przebiegi agenta nie zatrzymały się, rozdział „Kontrakt zatrzymania przebiegów `nexus-agent` i `nexus-agents`”); `409` typ `konflikt` z `conflict=active_subscription` (opłacany plan — zachowanie dzisiejsze, `portal.py` w. 818–869; decyzja „usunięcie konta z własną opłacaną subskrypcją → `409 konflikt`”) |
| GET | `/api/identity/v1/me/deletion` | stan procedury przed jej startem (brak procedury — `404`); po starcie konto nie ma już tokenów — stan pod `/api/identity/v1/deletions/{deletion_id}` |

### API organizacji (publiczne), API wewnętrzne, trasy operatora i trasy operacyjne

**Organizacje** (token użytkownika, `aud` `nexus-identity`, zakres `nexus.identity`; dane i członkostwo w identity; organizacje wyłącznie dla kont planu Business z tej samej zweryfikowanej domeny (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”, `docs/architecture/billing.md` część U, rozdział „Organizacje Business”); zaproszenia — `nexus-workspace`):

| Metoda | Ścieżka | Kto | Opis |
|---|---|---|---|
| GET, POST | `/api/identity/v1/organizations` | konto | lista organizacji konta; założenie (`kind=business`) wyłącznie przez konto z planem `business` (inaczej `402 wymagany-premium`, `reason=plan_not_business`), z domeną adresu zakładającego (zweryfikowana DNS TXT przed dołączeniem innych kont; jedna organizacja na domenę — `409 konflikt`); zakładający dostaje rolę `owner` — `identity.organization.membership_changed` (`role=owner`) |
| GET, PATCH | `/api/identity/v1/organizations/{id}` | członek / admin | dane, polityki (`mfa_required`, `password_min_length`) |
| DELETE | `/api/identity/v1/organizations/{id}` | właściciel | rozwiązanie; dla każdego członka `identity.organization.membership_changed` z `role=null` w jednej transakcji |
| PUT | `/api/identity/v1/organizations/{id}/domain` | admin | domena; zwraca token DNS TXT |
| POST | `/api/identity/v1/organizations/{id}/domain/verify` | admin | sprawdzenie rekordu TXT |
| GET | `/api/identity/v1/organizations/{id}/members` | admin | członkowie |
| POST | `/api/identity/v1/organizations/{id}/members` | admin | dodanie istniejącego konta z planem `business` (migawka `tier=business`) i adresem w zweryfikowanej domenie organizacji — inaczej `402 wymagany-premium` (`plan_not_business`) albo `422 walidacja` (`code=domain_mismatch`); `identity.organization.membership_changed` (`role`) |
| PATCH | `/api/identity/v1/organizations/{id}/members/{sub}` | admin / właściciel | zmiana roli (`owner`, `admin`, `member`); przekazanie właściciela = dwie zmiany ról w jednej transakcji, dwa zdarzenia `membership_changed` |
| DELETE | `/api/identity/v1/organizations/{id}/members/{sub}` | admin / sam członek | usunięcie; ochrona ostatniego właściciela; `membership_changed` z `role=null` |
| GET, POST | `/api/identity/v1/organizations/{id}/sso` | admin | połączenia SSO (OIDC, SAML); `identity.organization.sso_changed` |
| PATCH, DELETE | `/api/identity/v1/organizations/{id}/sso/{connection_id}` | admin | zmiana, wyłączenie; `identity.organization.sso_changed` |

**API wewnętrzne** (`docs/architecture/overview.md`, załącznik „Adresy, format, opis”, część „Trasy wewnętrzne”) — prefiks `/api/identity/v1/internal/`, port `127.0.0.1:<port>`, Caddy go nie publikuje; uwierzytelnienie tokenem `client_credentials` (`aud` `nexus-identity`) z zakresem z kolumny „Zakres”, klient z listy `x-nexus-clients` trasy (kolumna „Kto woła”, rozdział „Zakresy wewnętrzne obsługiwane przez identity”); żądanie z nagłówkami proxy (`X-Forwarded-For`, `Forwarded`, `Via`) — 403.

| Metoda | Ścieżka | Zakres | Kto woła | Opis |
|---|---|---|---|---|
| GET | `/api/identity/v1/internal/accounts/{sub}` | `nexus.identity.internal` | `nexus-home-service`, `nexus-billing-service`, `nexus-mail-service`, `nexus-search-service`, `nexus-platform-service` i pozostałe `nexus-<id>-service` | minimalny profil: `sub`, `email`, `email_verified`, `display_name`, `locale`, `time_zone`, `kind`, `status`, `mailbox_address`, `organization_ids` |
| POST | `/api/identity/v1/internal/accounts/lookup` | `nexus.identity.internal` | `nexus-mail-service`, `nexus-contacts-service` | `{emails:[…]}` — `[{email, sub}]` (do 100 adresów; nieznane pomijane) |
| PUT | `/api/identity/v1/internal/accounts/{sub}/mailbox` | `nexus.identity.internal` | `nexus-mail-service` | adres skrzynki `@nexus.mail.pl` (oświadczenie `nexus_mailbox`); `409 konflikt` przy zajętym adresie |
| POST | `/api/identity/v1/internal/deletions/{sub}/receipts/{skladnik}` | `nexus.identity.internal` | odbiorca usunięcia z `deletion_consumers` | `{"deletion_id","result":"deleted"}`, `Idempotency-Key` = `deletion_id`; `client_id` tokenu musi równać się `deletion_consumers.service_client_id` odbiorcy `{skladnik}`, inaczej `403 brak-uprawnien`; nieznany `deletion_id` — `404` (rozdział „Reguły potwierdzeń”) |
| PUT | `/api/identity/v1/internal/exports/{export_id}/parts/{skladnik}` | `nexus.identity.internal` | składnik z `required_parts` eksportu | część eksportu jako archiwum ZIP (`Content-Type: application/zip`, nagłówek `Repr-Digest` RFC 9530); `201` = przyjęte, ponowny zapis tej samej części — `200` z tym samym skrótem albo `409 konflikt` przy innym skrócie; część pusta = ZIP z plikiem `README.txt`; `client_id` tokenu musi równać się `deletion_consumers.service_client_id` składnika; po terminie `deadline` — `409 konflikt` (`conflict=state`), a archiwum powstaje z wykazem brakujących części i alertem operatora (`docs/architecture/overview.md`, załącznik „Usunięcie konta i eksport danych”) |

**Trasy operatora** (`docs/architecture/overview.md`, załącznik „Uwierzytelnianie między usługami”) — prefiks `/api/identity/v1/internal/admin/`, port `127.0.0.1:<port>`; wyłącznie klient `nexus-platform-service`, zakres `nexus.identity.internal`; nagłówek `X-Nexus-Operator: <sub operatora>` obowiązkowy (brak — `422 walidacja`), treść `{"reason": "<powód>"}` dla operacji zmieniających; RBAC (`accounts.lock`, `accounts.unlock` — nazwy uprawnień panelu) wykonuje panel operatora (`docs/architecture/platform.md`, część E, rozdział „Trasy panelu operatora (`danaco-nexus-platform`, port 9220)”); każda operacja zapisuje `security_events` z `operator_sub` i `reason`.

| Metoda | Ścieżka | Opis |
|---|---|---|
| GET | `/api/identity/v1/internal/admin/accounts?q=&limit=&cursor=` | wyszukiwanie po adresie, `sub`, skrzynce (znaki `%`, `_` dosłownie) |
| GET | `/api/identity/v1/internal/admin/accounts/{sub}?include=devices,security_events,mfa` | profil jak trasa wewnętrzna + opcjonalnie urządzenia, ostatnie logowania, stan MFA (bez sekretów) |
| POST | `/api/identity/v1/internal/admin/accounts/{sub}/disable` | `status=disabled`, `disabled_reason` ∈ {`operator`, `abuse`}; cofnięcie sesji, rodzin i kluczy `nxd_`; `identity.account.disabled` |
| POST | `/api/identity/v1/internal/admin/accounts/{sub}/enable` | `status=active`; `identity.account.enabled` |
| POST | `/api/identity/v1/internal/admin/accounts/{sub}/revoke-sessions` | wylogowanie wszędzie; `identity.session.revoked` (`reason=revoked`) |
| POST | `/api/identity/v1/internal/admin/accounts/{sub}/mfa/reset` | usunięcie TOTP, kodów zapasowych i (`include_passkeys=true`) passkeys; cofnięcie sesji; `identity.credentials.changed` (`kind=totp`, `action=reset`); operator nie może zresetować własnego MFA (`403`) |
| PUT | `/api/identity/v1/internal/admin/accounts/{sub}/mailbox-address` | ręczna korekta adresu skrzynki (wsparcie; zwykła ścieżka — trasa wewnętrzna `nexus-mail-service`) |
| POST | `/api/identity/v1/internal/admin/accounts/{sub}/deletion` | usunięcie przez operatora (`reason=operator`), dalej jak w rozdziale „Usunięcie konta — jedna procedura” |
| GET | `/api/identity/v1/internal/admin/accounts/{sub}/security-events` | dziennik konta |
| GET | `/api/identity/v1/internal/admin/deletions?status=delivering&older_than=` | procedury z niepotwierdzonymi odbiorcami (`deletion_receipts` bez `confirmed_at`) |
| GET, PUT | `/api/identity/v1/internal/admin/clients[/{client_id}]` | rejestr klientów; zmiana wymaga też zmiany pliku zasiewu (rozbieżność — kontrola gotowości „rejestr klientów zgodny z zasiewem”) |
| POST | `/api/identity/v1/internal/admin/signing-keys/rotate` | ręczna rotacja (tworzy klucz `next`) |

**Trasy operacyjne** (`docs/architecture/overview.md`, załącznik „Kontrola stanu, metryki i trasy operacyjne”):

| Metoda | Ścieżka | Port | Uwierzytelnienie | Opis |
|---|---|---|---|---|
| GET | `/health/live` | 9210 (`127.0.0.1`) | brak; nagłówki proxy — 403 | `200 {"status": "ok"}` (systemd, `doctor`) |
| GET | `/health/ready?rodzaj=lekka\|ciezka` | 9210 | jak wyżej | `200\|503 {"skladnik":"tozsamosc","wersja","kontrole":[{"nazwa","ok","ostrzezenie","szczegoly"}]}`; kontrole lekkie: baza, Valkey, klucz `current` i `next` obecne, skrzynka nadawcza < 5 min opóźnienia; ciężkie: najstarsze niepotwierdzone usunięcie (> 6 h ostrzeżenie, > 48 h błąd), odbiorca z `last_status=404`, ważność `client_secret` Apple, zgodność rejestru klientów z zasiewem, użycie wartości zastępczej planu; `smoke.ready` potoku (`docs/architecture/platform.md`, część W, rozdział „Przedsionek repozytorium”) |
| GET, POST | `/api/identity/v1/internal/queues`, `/api/identity/v1/internal/queues/{kolejka}/items`, `…/{id}/retry`, `…/{id}/discard` | 9211 | `nexus-platform-service`, zakres `nexus.identity.internal`; bez tokenu — 401 | kolejki `deletion_receipts` (potwierdzenia usunięć) i `event_outbox` (kształt z rozdziału „Kontrakt kolejek (dla panelu operatora)” w `docs/architecture/platform.md`, część E) |
| GET | `/metrics` | 9211 | brak | metryki Prometheus (rozwiązanie „Obserwowalność ekosystemu Nexus”) |
| GET | `/api/identity/v1/sso/forward-auth` | 9210 (wywołuje wyłącznie Caddy jako `forward_auth`; trasa nie jest publikowana) | ciasteczko `nexus_id_cloud` | przejściowe SSO do Nextcloud (rozdział „Nextcloud (Nexus Cloud)”); następca `/api/auth/sso`; prefiks `sso` do rejestru prefiksów `trasy.json` jako trasa `nexus-identity` (`docs/architecture/overview.md`, załącznik „Adresy, format, opis”) |

Błędy: RFC 9457 z `request_id` (katalog z załącznika „Katalog typów błędów (RFC 9457)” w `docs/architecture/overview.md`). Trasy `/oauth/*` zwracają błędy RFC 6749 (wymóg protokołu, `docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”) — odstępstwo zapisane jako decyzja „błędy `/oauth/*` w formacie RFC 6749, a nie RFC 9457”.

### Rejestr klientów OIDC (25 repozytoriów)

Rejestr leży w tabeli `clients`; źródłem prawdy jest plik `clients/clients.json` w `nexus-identity`, wczytywany przy migracji (upsert po `client_id`). Adresy powrotu podane względem wystawcy (`{issuer}`) albo adresu aplikacji z rejestru aplikacji (`{<id>}`, pliki `urls.production.json` / `urls.preview.json`, załącznik „Rejestr aplikacji” w `docs/architecture/overview.md`; wariant adresów — rozwiązanie „System projektowy i nawigacja między aplikacjami”, sprawa właściciela); rejestr przechowuje pełne adresy po złożeniu z pliku etapu. Zakresy użytkownika według `nexus.<id>` (załącznik „Tokeny użytkownika i oświadczenia planu” w `docs/architecture/overview.md`, katalog `docs/architecture/billing.md` część U); `aud` = `nexus-<id>` serwera zasobów (tabela `resources`).

Zasady klientów (`docs/architecture/overview.md`, rozdział „Tożsamość: jeden dostawca OIDC” i załącznik „Uwierzytelnianie między usługami”):
- Każda aplikacja przeglądarkowa z backendem jest **poufnym klientem BFF** `nexus-<id>-web`: tokeny trzyma backend aplikacji, przeglądarka ma tylko ciasteczko `__Host-` aplikacji; powrót `{<id>}/api/<id>/v1/auth/callback`; po wylogowaniu `{<id>}/`. Publicznych klientów SPA nie ma; `nexus-billing-web` nie powstaje (billing nie ma interfejsu — `docs/architecture/billing.md`, część P, decyzja „ekrany płatności wyłącznie w `nexus-home`”; ekran planu w `nexus-home/nexus-home-app/apps/home-web/src/features/plan/`).
- Każdy składnik z backendem ma klienta usługi `nexus-<id>-service` (`client_credentials`, token 5 min, bez refresh); role o innych zakresach — `nexus-<id>-<rola>-service`; zakresy wyłącznie `nexus.<id>.internal` (rozdział „Zakresy wewnętrzne obsługiwane przez identity”, `docs/architecture/overview.md`, załącznik „Uwierzytelnianie między usługami”).
- Uwierzytelnienie klientów poufnych: `private_key_jwt`, klucz prywatny ES256 w `<srod>/<id>/sekrety/oidc-klient.pem` (0600), klucz publiczny w rejestrze (`jwks` w `clients.json`), dwa aktywne klucze przy rotacji. Wyjątek: `nexus-cloud-web` (decyzja „`nexus-cloud-web` z `client_secret_basic`”).
- Osobny zestaw klientów i kluczy dla przedsionka (załącznik „Uwierzytelnianie między usługami” w `docs/architecture/overview.md`); `client_id` bez zmian, inny wystawca.

**Klienci użytkownika (logowanie)**

| Repozytorium | `client_id` | Typ | Przepływy | Powrót | Zakresy żądane | `aud` |
|---|---|---|---|---|---|---|
| `nexus-home` | `nexus-home-web` | poufny BFF (`docs/architecture/home.md`, rozdział „Klienci OIDC i zakresy”), `private_key_jwt` | kod+PKCE, refresh (`offline_access`), `prompt=create` dla rejestracji | `{home}/api/home/v1/auth/callback`; po wylogowaniu `{home}/` | `openid profile email offline_access nexus.home.read nexus.home.write nexus.identity.read nexus.identity.write nexus.billing.read nexus.billing.write` | `nexus-home`, `nexus-identity`, `nexus-billing` (przez `resource`, RFC 8707) |
| `nexus-home` (`nexus-mobile`) | `nexus-home-android` | publiczny natywny (powłoka Capacitor, `docs/adr/0009-mobile-and-desktop-clients.md`, rozdział „Tożsamość i tokeny w klientach natywnych”) | kod+PKCE, refresh, App Links; tokeny na odbiorcę przez `resource=nexus-<id>` (RFC 8707) | `danaco-nexus.pl/oauth/native/callback` | `openid profile email offline_access` + zakresy aplikacji Free; zakresy usług Premium tylko przy `nexus_plan=premium` | odbiorcy z `resource` |
| `nexus-home` (`nexus-mobile`) | `nexus-home-ios` | publiczny natywny (powłoka iOS) | jak wyżej, Universal Links | `danaco-nexus.pl/oauth/native/callback` | jak wyżej | jak wyżej |
| `nexus-home` (`nexus-desktop`) | `nexus-home-desktop` | publiczny natywny (Tauri 2) | kod+PKCE, refresh, pętla zwrotna RFC 8252 | `http://127.0.0.1/oauth/callback` (port dowolny) | jak wyżej | jak wyżej |
| `nexus-identity` | — (dostawca; API interakcji działa na sesji `__Host-nexus_id`) | — | — | — | — | `nexus-identity` |
| `nexus-billing` | — (brak interfejsu; ekran „Plan i płatności” w `nexus-home`, token `nexus-home-web` z `aud` `nexus-billing`) | — | — | — | — | `nexus-billing` |
| `nexus-design` | — (biblioteka) | — | — | — | — | — |
| `nexus-website` | — (przyciski prowadzą do `{home}/api/home/v1/auth/login` i `{home}/api/home/v1/auth/login?screen=register`, `docs/architecture/home.md`, rozdział „Parametry z witryny i walidacja `return_to`”) | — | — | — | — | — |
| `nexus-platform` | `nexus-platform-operator` | poufny BFF panelu, `private_key_jwt`; `acr_values=urn:nexus:acr:mfa` wymagane | kod+PKCE, refresh 8 h | `{operator}/api/platform/v1/operator/auth/callback` (adres panelu, rozdział „Panel operatora: model RBAC” w `docs/architecture/platform.md`, część E) | `openid profile nexus.platform` | `nexus-platform` (panel operatora; API wewnętrzne platformy chroni zakres `nexus.platform.internal`, decyzja „panel operatora: klient `nexus-platform-operator`”) |
| `nexus-mail` | `nexus-mail-web` | poufny BFF (webmail) | kod+PKCE, refresh | `{mail}/api/mail/v1/auth/callback` | `openid profile email offline_access nexus.mail nexus.contacts.read` | `nexus-mail` (Stalwart JMAP/DAV, control-plane), `nexus-contacts` (podpowiedzi adresatów, `docs/architecture/contacts.md`) |
| `nexus-mail` | `nexus-mail-desktop` | publiczny natywny (Tauri 2), przejściowy do kroku „Wygaszenie” (w `docs/adr/0009-mobile-and-desktop-clients.md`) | kod+PKCE, pętla zwrotna RFC 8252 | `http://127.0.0.1/oauth/callback` (port dowolny) | jak wyżej | `nexus-mail` |
| `nexus-mail` | `nexus-mail-mobile` | publiczny natywny (Expo), przejściowy do kroku „Wygaszenie” (w `docs/adr/0009-mobile-and-desktop-clients.md`) | kod+PKCE, schemat prywatny | `pl.danaco.nexus.mail:/oauth/callback` | jak wyżej | `nexus-mail` |
| `nexus-one` | `nexus-one-desktop` | publiczny natywny | kod+PKCE, refresh | `{issuer}/oauth/nexus-one/callback` (bez zmian) | `openid profile email offline_access nexus.one nexus.one.sync nexus.one.policy nexus.cloud nexus.calendar nexus.search.read nexus.home.read`; aliasy w żądaniu min. 180 dni: `nexus.sync` — `nexus.one.sync`, `nexus.browser_policy` — `nexus.one.policy`, `nexus.assistant` — `nexus.agent` (załącznik „Tokeny użytkownika i oświadczenia planu” w `docs/architecture/overview.md`); `nexus.agent` tylko przy Premium | `nexus-one` (+ `nexus-one-sync` w okresie przejściowym), `nexus-cloud`, `nexus-calendar`, `nexus-search`, `nexus-home`, `nexus-billing` (stan przestrzeni), `nexus-agent` |
| `nexus-one` | `nexus-one-android` | publiczny natywny | kod+PKCE, refresh | `{issuer}/oauth/nexus-one/android` (bez zmian) | jak wyżej | jak wyżej |
| `nexus-cloud` | `nexus-cloud-web` | poufny (Nextcloud `user_oidc`), `client_secret_basic` (decyzja „`nexus-cloud-web` z `client_secret_basic`”) | kod+PKCE | `{cloud}/apps/user_oidc/code` | `openid profile email nexus.cloud` | `nexus-cloud` |
| `nexus-photos` | `nexus-photos-web` | poufny BFF | kod+PKCE, refresh | `{photos}/api/photos/v1/auth/callback` | `openid profile nexus.photos nexus.cloud` | `nexus-photos`, `nexus-cloud` |
| `nexus-calendar` | `nexus-calendar-web` | poufny BFF | kod+PKCE, refresh | `{calendar}/api/calendar/v1/auth/callback` | `openid profile nexus.calendar nexus.contacts.read` | `nexus-calendar`, `nexus-mail` (JMAP kalendarze, notatki), `nexus-contacts` (podpowiedzi uczestników) |
| `nexus-contacts` | `nexus-contacts-web` | poufny BFF | kod+PKCE, refresh | `{contacts}/api/contacts/v1/auth/callback` | `openid profile nexus.contacts` | `nexus-contacts`, `nexus-mail` (JMAP kontakty) |
| `nexus-password` | `nexus-password-web` | poufny BFF | kod+PKCE, refresh; `max_age=600` przy odblokowaniu sejfu | `{password}/api/password/v1/auth/callback` | `openid profile nexus.password` | `nexus-password`, `nexus-one` (kontrakt `/api/one/v1/sync/*`, `docs/architecture/one.md` 3.2) |
| `nexus-wallet` | `nexus-wallet-web` | poufny BFF | kod+PKCE, refresh | `{wallet}/api/wallet/v1/auth/callback` | `openid profile nexus.wallet nexus.billing` | `nexus-wallet`, `nexus-billing` |
| `nexus-chat` | `nexus-chat-web` | poufny BFF | kod+PKCE, refresh | `{chat}/api/chat/v1/auth/callback` | `openid profile nexus.chat nexus.contacts.read` | `nexus-chat`, `nexus-contacts` (podpowiedzi rozmówców) |
| `nexus-search` | `nexus-search-web` | poufny BFF | kod+PKCE, refresh | `{search}/api/search/v1/auth/callback` | `openid profile nexus.search` | `nexus-search` |
| `nexus-agent` | `nexus-agent-web` | poufny BFF | kod+PKCE, refresh | `{agent}/api/agent/v1/auth/callback` | `openid profile offline_access nexus.agent` | `nexus-agent` |
| `nexus-ai` | `nexus-ai-web` | poufny BFF (backend FastAPI Nexus AI; w okresie przejściowym monolit) | kod+PKCE, refresh | `{ai}/api/ai/v1/auth/callback` (w monolicie przejściowo `danaco-nexus.pl/api/auth/oidc/callback`) | `openid profile email offline_access nexus.ai nexus.agent` | `nexus-ai`, `nexus-agent` |
| `nexus-ai` | `nexus-ai-android` | publiczny natywny (Capacitor), przejściowy do kroku „Wygaszenie” (w `docs/adr/0009-mobile-and-desktop-clients.md`) | kod+PKCE, refresh, App Links | `danaco-nexus.pl/oauth/android/callback` | `openid profile offline_access nexus.ai nexus.agent` | `nexus-ai`, `nexus-agent` |
| `nexus-ai` | `nexus-ai-desktop` | publiczny natywny (Electron), przejściowy do kroku „Wygaszenie” (w `docs/adr/0009-mobile-and-desktop-clients.md`) | kod+PKCE, pętla zwrotna | `http://127.0.0.1/oauth/callback` | jak wyżej | jak wyżej |
| `nexus-ai` | `nexus-ai-extension` | publiczny (rozszerzenie) | kod+PKCE, `chrome.identity` | `https://<id rozszerzenia>.chromiumapp.org/` | `openid nexus.ai` | `nexus-ai` |
| `nexus-memory` | `nexus-memory-web` | poufny BFF | kod+PKCE, refresh | `{memory}/api/memory/v1/auth/callback` | `openid profile nexus.memory` | `nexus-memory` |
| `nexus-workspace` | `nexus-workspace-web` | poufny BFF | kod+PKCE, refresh | `{workspace}/api/workspace/v1/auth/callback` | `openid profile nexus.workspace` | `nexus-workspace` |
| `nexus-builder` | `nexus-builder-web` | poufny BFF | kod+PKCE, refresh | `{builder}/api/builder/v1/auth/callback` | `openid profile nexus.builder` | `nexus-builder` |
| `nexus-studio` | `nexus-studio-web` | poufny BFF | kod+PKCE, refresh | `{studio}/api/studio/v1/auth/callback` | `openid profile nexus.studio` | `nexus-studio` |
| `nexus-video` | `nexus-video-web` | poufny BFF | kod+PKCE, refresh | `{video}/api/video/v1/auth/callback` | `openid profile nexus.video` | `nexus-video` |
| `nexus-audio` | `nexus-audio-web` | poufny BFF | kod+PKCE, refresh | `{audio}/api/audio/v1/auth/callback` | `openid profile nexus.audio` | `nexus-audio` |
| `nexus-agents` | `nexus-agents-web` | poufny BFF | kod+PKCE, refresh | `{agents}/api/agents/v1/auth/callback` | `openid profile nexus.agents` | `nexus-agents` |

**Klienci usług (`client_credentials`, `private_key_jwt`, token 5 min)** — jeden zakres wewnętrzny na usługę docelową (załącznik „Uwierzytelnianie między usługami” w `docs/architecture/overview.md`); o dostępie do konkretnej trasy decyduje lista `x-nexus-clients` w OpenAPI usługi docelowej (rozdział „Zakresy wewnętrzne obsługiwane przez identity”). Oznaczenie **P** = zestaw podstawowy każdego składnika z danymi konta: `nexus.identity.internal` (odczyt konta, potwierdzenie usunięcia, część eksportu), `nexus.billing.internal` (uprawnienia, rezerwacje, liczniki), `nexus.home.internal` (preferencje, kontekst powłoki, ustawienia aplikacji). Warstwa 3 = `nexus-agent`, `nexus-ai`, `nexus-memory`, `nexus-workspace`, `nexus-builder`, `nexus-studio`, `nexus-video`, `nexus-audio`, `nexus-agents`.

| Repozytorium | `client_id` | Zakresy wewnętrzne | `aud` |
|---|---|---|---|
| `nexus-home` | `nexus-home-service` | `nexus.identity.internal`, `nexus.billing.internal`, `nexus.platform.internal` (odczyt wydań), `nexus.<id>.internal` aplikacji (podglądy powiadomień) | `nexus-identity`, `nexus-billing`, `nexus-platform`, `nexus-<id>` |
| `nexus-identity` | `nexus-identity-service` | `nexus.billing.internal` (migawki, `home.devices`), `nexus.home.internal` (preferencje), `nexus.agent.internal` i `nexus.agents.internal` (zatrzymanie przebiegów, rozdział „Kontrakt zatrzymania przebiegów `nexus-agent` i `nexus-agents`”), `nexus.memory.internal` (zgody przy wymianie tokenu), `nexus.platform.internal` (role operatora) | `nexus-billing`, `nexus-home`, `nexus-agent`, `nexus-agents`, `nexus-memory`, `nexus-platform` |
| `nexus-billing` | `nexus-billing-service` (proces API, worker i polecenie `nexus-billing-cli`) | `nexus.identity.internal` | `nexus-identity` |
| `nexus-platform` | `nexus-platform-service` (panel operatora) | `nexus.identity.internal`, `nexus.billing.internal`, `nexus.home.internal` (przerwa techniczna), `nexus.platform.internal`, `nexus.<id>.internal` składników z kolejką trwałą | `nexus-identity`, `nexus-billing`, `nexus-home`, `nexus-platform`, `nexus-<id>` |
| `nexus-platform` | `nexus-platform-pipeline-service` (potok) | `nexus.home.internal` (schematy ustawień), `nexus.platform.internal` (zapis wydań) | `nexus-home`, `nexus-platform` |
| `nexus-platform` | `nexus-platform-migrations-service` (migracje; `enabled=false` poza oknami przełączenia migracji, włącza `migracja`) | `nexus.billing.internal`, `nexus.<id>.internal` aplikacji Free i usług Premium (trasy importu); bez `nexus.identity.internal` — dane tożsamości przenosi skrypt bazodanowy (krok „Skrypt nexus-platform/migrations/tozsamosc/{przenies,sprawdz}.py”) | `nexus-billing`, `nexus-<id>` |
| `nexus-mail` | `nexus-mail-service` (BFF webmaila i warstwa sterująca) | **P** (w tym `PUT …/accounts/{sub}/mailbox` i `/oauth/introspect` dla klientów IMAP z tokenem) | `nexus-identity`, `nexus-billing`, `nexus-home` |
| `nexus-one` | `nexus-one-service` (serwer Sync i konta Sync; zastępuje sekret HMAC) | **P** | jak wyżej |
| `nexus-cloud`, `nexus-photos`, `nexus-calendar`, `nexus-contacts`, `nexus-password`, `nexus-wallet`, `nexus-chat` | `nexus-<id>-service` | **P** | jak wyżej |
| `nexus-search` | `nexus-search-service` (API i indeksator) | **P**, `nexus.<id>.internal` aplikacji i usług Premium (dokumenty wyszukiwania) | jak wyżej + `nexus-<id>` |
| `nexus-agent`, `nexus-ai`, `nexus-builder`, `nexus-studio`, `nexus-video`, `nexus-audio`, `nexus-agents` | `nexus-<id>-service` | **P**, `nexus.memory.internal` (sprawdzenie zgód); `nexus-ai-service` dodatkowo `/oauth/introspect` (klucze `nxd_`) w ramach `nexus.identity.internal` | jak wyżej + `nexus-memory` |
| `nexus-memory` | `nexus-memory-service` | **P** | jak wyżej |
| `nexus-workspace` | `nexus-workspace-service` | **P**, `nexus.memory.internal`, `nexus.<id>.internal` usług Premium (sprawdzenie dostępu do zasobów); organizacje Business z `nexus-identity` | jak wyżej + `nexus-memory`, `nexus-<id>` |
| `nexus-design`, `nexus-website` | — (brak backendu z danymi konta) | — | — |

Razem: 30 klientów użytkownika (w tym 9 natywnych — 4 przejściowe do kroku „Wygaszenie” w `docs/adr/0009-mobile-and-desktop-clients.md` — i 1 rozszerzenie) i 25 klientów usług (22 klienci `nexus-<id>-service` dla 22 repozytoriów z backendem i 3 klienci ról `nexus-platform`) — 55 wpisów rejestru; po kroku „Wygaszenie” w `docs/adr/0009-mobile-and-desktop-clients.md` 26 klientów użytkownika i 51 wpisów; `nexus-design` i `nexus-website` bez klientów.

Reguły rejestru: dokładne porównanie `redirect_uri` (wyjątek: port pętli zwrotnej dla klientów natywnych, RFC 8252 §7.3); klient publiczny z niepustym `client_secret` — `401 invalid_client` (jak dziś, `NEXUS-ONE-OIDC.md`); klienci pierwszej strony (`first_party=true`, wszyscy z tabel powyżej) bez ekranu zgody; zakres spoza `allowed_scopes` — `invalid_scope`; zakres `nexus.<id>.internal` w żądaniu klienta użytkownika — `invalid_scope`; `client_credentials` tylko dla klienta z `grant_types` zawierającym ten przepływ; `client_assertion` z `jti` użytym ponownie — `invalid_client`; klient z `enabled=false` — `invalid_client`. Jeśli rozwiązanie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” wybierze jedną powłokę natywną Nexus Home, klienci natywni aplikacji zostają zastąpieni jednym klientem `nexus-home-android` / `nexus-home-desktop` — zmiana wyłącznie danych rejestru; klientów natywnych Agenta Nexus dopisuje rozwiązanie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” tym samym wzorcem.

### Zdarzenia `identity.*`

Koperta wspólna (`docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja”): `id` (UUID), `type`, `data_version` (1), `source` = `nexus-identity/<proces>`, `subject` = `sub` konta (albo `null`), `time` (RFC 3339 UTC), `request_id`, `data`. Zapis w tabeli `event_outbox` w tej samej transakcji co zmiana; wysyłka na szynę (transport z rozwiązania „Wspólne dane i synchronizacja”) przez `danaco-nexus-identity-worker`; dostarczanie co najmniej raz, kolejność w obrębie `subject` i `type`. Schematy: `nexus-platform/contracts/zdarzenia/identity.*.v1.json`. Nazwy i pola — katalog z załącznika „Katalog zdarzeń fundamentu” w `docs/architecture/overview.md`.

| `type` | Kiedy | `data` (v1) |
|---|---|---|
| `identity.account.created` | rejestracja, pierwsze logowanie zewnętrzne lub SSO, konto próbne, migracja (skrypt okna przełączenia migracji (tożsamość, płatności, profil Home) publikuje przez skrzynkę nadawczą) | `kind` ∈ {`regular`, `trial`, `operator`}, `email`, `email_verified`, `locale`, `method` ∈ {`password`, `google`, `microsoft`, `apple`, `github`, `sso`, `migration`}, `organization_id` (albo `null`), `signup_context` (`{plan, app, tier, source}` albo `null`); pola `is_trial` nie ma — rodzaj konta niesie `kind` |
| `identity.account.updated` | zmiana nazwy wyświetlanej; zmiana kopii `locale`/`time_zone` po `home.preferences.changed` | `changed` (lista z `name`, `locale`, `time_zone`), nowe wartości tych pól |
| `identity.account.email_changed` | potwierdzona zmiana adresu | `email`, `email_verified` |
| `identity.account.email_verified` | potwierdzenie adresu | `email` |
| `identity.account.disabled` | blokada przez operatora (`/admin/accounts/{sub}/disable`) lub organizację | `reason` ∈ {`operator`, `organization`, `abuse`}, `by` (`sub` operatora albo `null`) |
| `identity.account.enabled` | odblokowanie | `by` |
| `identity.credentials.changed` | hasło, TOTP, kody zapasowe, passkey, tożsamość zewnętrzna, reset MFA przez operatora | `kind` ∈ {`password`, `totp`, `recovery_codes`, `passkey`, `external_identity`}, `action` ∈ {`added`, `removed`, `changed`, `reset`}, `provider` (dla `external_identity`, inaczej `null`), `revoked_sessions` (liczba), `revoked_device_keys` (liczba) |
| `identity.session.created` | nowa sesja przeglądarkowa lub rodzina tokenów | `session_id` albo `family_id`, `client_id` (`null` dla sesji `__Host-nexus_id`), `auth_methods` (= `amr`), `device_id` |
| `identity.session.revoked` | wylogowanie, cofnięcie, ponowne użycie tokenu lub kodu, zmiana hasła, blokada, usunięcie | `session_id` albo `family_id`, `client_id`, `reason` ∈ {`logout`, `revoked`, `reuse`, `code_reuse`, `password`, `disabled`, `new_login`, `deleted`, `migration`}, `device_id`; wartość `migration` zostaje w schemacie, przy migracji sesje przechodzą 1:1 bez cofania |
| `identity.device.registered` | pierwsze logowanie instalacji klienta natywnego | `device_id`, `client_id`, `kind` ∈ {`oidc`, `device_key`}, `name`, `platform` (`desktop`/`android`/`ios`/`extension`); `kind=device_key` tylko dla kluczy przeniesionych skryptem — identity nie wydaje nowych `nxd_` |
| `identity.device.revoked` | cofnięcie z listy, zmiana hasła, blokada, usunięcie konta, wygaszenie `nxd_` | `device_id`, `client_id`, `kind`, `reason` ∈ {`revoked`, `password`, `disabled`, `deleted`, `retired`} |
| `identity.account.deleted` | **żądanie usunięcia** (rozstrzygnięcie „Usunięcie konta”): po zatrzymaniu przebiegów agenta, w jednej transakcji z `status=deleting`, cofnięciem sesji, rodzin i kluczy oraz wierszami `deletion_receipts` (rozdział „Przebieg”, krok 3) | `deletion_id`, `reason` ∈ {`user`, `operator`, `trial_expired`}, `requested_at`, `required_consumers` (lista identyfikatorów składników), `mailbox_address` (albo `null`), `organization_ids` |
| `identity.account.purged` | wszyscy wymagani odbiorcy potwierdzili przez `receipts`, a identity usunęło własne dane tożsamości (rozdział „Przebieg”, krok 6) | `deletion_id`, `purged_at`, `confirmed` (lista `{consumer, confirmed_at}`) |
| `identity.account.export_requested` | `POST /api/identity/v1/me/exports` (rozstrzygnięcie „Eksport danych”) | `export_id`, `deadline` (= chwila żądania + 72 h), `required_parts` (lista identyfikatorów składników) |
| `identity.account.export_ready` | wszystkie części zapisane `PUT /api/identity/v1/internal/exports/{id}/parts/{skladnik}`, archiwum złożone | `export_id`, `size_bytes`, `download_expires_at` (+ 7 dni) |
| `identity.organization.membership_changed` | dodanie, zmiana roli, usunięcie członka, założenie (właściciel) i rozwiązanie organizacji (każdy członek z `role=null`) | `organization_id`, `account` (`sub`), `role` ∈ {`owner`, `admin`, `member`} albo `null`, `by` (`subject` = `account`) |
| `identity.organization.sso_changed` | połączenie SSO dodane, zmienione, wyłączone | `organization_id`, `connection_id`, `protocol` ∈ {`oidc`, `saml`}, `enabled` (`subject` = `null`) |
| `identity.signing_key.rotated` | klucz `next` opublikowany albo `current` zmieniony | `published_kid`, `current_kid`, `retiring_kid`, `activates_at` (`subject` = `null`) |

Zdarzenia przyjmowane przez identity: `billing.entitlements.changed` (migawka, rozdział „Skąd identity bierze plan i preferencje oraz jak je odświeża”; gdy członek organizacji traci `tier=business` — usunięcie członkostwa i `identity.organization.membership_changed` z `role=null`, ostatni `owner` — rola dla najstarszego `admin`, bez niego organizacja zawieszona), `home.preferences.changed` (kopia `locale` i `time_zone`, rozdział „Skąd identity bierze plan i preferencje oraz jak je odświeża”). Identity jest też odbiorcą własnego `identity.account.export_requested` (część eksportu tożsamości, `docs/adr/0013-security-and-gdpr.md`). Zdarzenia nie zawierają sekretów, skrótów haseł, kodów, tokenów ani powodu operatora (powód zostaje w `operator_audit` platformy, `docs/architecture/platform.md` część E, i w `security_events`). Zmiany członkostwa w organizacji niesie jedno zdarzenie `identity.organization.membership_changed`; osobnych zdarzeń założenia, usunięcia, dodania i usunięcia członka ani zmiany roli nie ma.

### Oświadczenia i zakresy — mechanika wydawania

| Element | Mechanika |
|---|---|
| Wystawca `iss` | `wystawca(settings)` jak dziś (`oidc/tokeny.py:37-39`): `DANACO_NEXUS_2_IDENTITY_ISSUER` (przemianowane z `DANACO_NEXUS_2_OIDC_WYSTAWCA`), produkcja `danaco-nexus.pl`, przedsionek `https://test.danaco-nexus.pl`. Zmiana wystawcy tylko z okresem podwójnego JWKS (sprawa „Docelowy wystawca”) |
| Podpis | ES256, nagłówek `kid`, `typ` `at+jwt` (access), `JWT` (ID) |
| `sub` | tokeny użytkownika: UUID konta = `accounts.id` = dzisiejsze `portal_users.id` (administrator: `00000000-0000-0000-0000-0000000000a1`, dowolna wersja UUID przyjmowana); tokeny usług: `sub` = `client_id` (`docs/architecture/overview.md`, załącznik „Uwierzytelnianie między usługami”) |
| Access token użytkownika | `iss`, `sub`, `aud` (serwery zasobów z zakresów lub z `resource`), `client_id`, `scope`, `sid` (rodzina), `jti`, `iat`, `exp` (15 min), `auth_time`, `acr` (`urn:nexus:acr:pwd` / `urn:nexus:acr:mfa`), `amr`, `nexus_plan`, `nexus_active`, `nexus_tier`, `nexus_org`, `nexus_ent_v`; dla `aud` `nexus-mail` dodatkowo `nexus_mail_account` (adres skrzynki albo `u<sub bez myślników>@accounts.nexus.invalid`) i — gdy konto ma skrzynkę — `nexus_mailbox` (decyzja „oświadczenie `nexus_mail_account`”, załącznik „Tokeny użytkownika i oświadczenia planu” w `docs/architecture/overview.md`) |
| `amr` (RFC 8176) | hasło — [`pwd`]; hasło + TOTP lub kod zapasowy — [`pwd`, `otp`, `mfa`]; hasło + passkey — [`pwd`, `hwk`, `mfa`]; passkey z weryfikacją użytkownika — [`hwk`, `user`, `mfa`]; dostawca zewnętrzny — [`fed`]; SSO organizacji — [`fed`]; `acr=urn:nexus:acr:mfa`, gdy `amr` zawiera `mfa` |
| Token usługi | `sub`=`client_id`, `client_id`, `scope` (tylko `nexus.<id>.internal`), `aud` (jeden odbiorca), `iat`, `exp` (5 min), `jti`; bez oświadczeń planu (`docs/architecture/overview.md`, załącznik „Uwierzytelnianie między usługami”) |
| Token wymieniony (RFC 8693) | `grant_type=urn:ietf:params:oauth:grant-type:token-exchange`, `subject_token` = access token użytkownika z zakresem `nexus.agent`, `actor_token` = token klienta usługi warstwy 3, `audience` = `nexus-<id aplikacji Free>`, `scope` = zakres wąski (na przykład `nexus.mail.read`). Wynik: token użytkownika z tym `aud`, zakresem wąskim i `act: {"sub": "<client_id usługi>"}`, `exp` ≤ `exp` tokenu podmiotu. Warunki (`docs/architecture/overview.md`, załącznik „Uwierzytelnianie między usługami”): migawka konta `nexus_plan=premium` i `nexus_active=true` — inaczej `400 invalid_target`; zgoda użytkownika (rozwiązanie „Pamięć agenta między aplikacjami (Nexus Memory)”) na zakres — inaczej `400 invalid_scope`; klient z `nexus.identity.internal` — inaczej `400 unauthorized_client`. Zgodę sprawdza identity wywołaniem `POST /api/memory/v1/internal/grants/authorize` (`nexus-memory`, punkt decyzji zgód rozwiązania „Pamięć agenta między aplikacjami (Nexus Memory)”, `docs/architecture/memory.md`); odpowiedź daje `grant_id`, a token wynikowy niesie `act.sub`, `run_id` (z żądania usługi) i `grant_id`. Do wydania tej trasy w `nexus-memory` identity sprawdza tabelę `consents` (wiersz zakresu wąskiego). Każda wymiana — `security_events` (`token.exchanged`, `act.sub`, `audience`, `scope`, `grant_id`) |
| ID token | jak dziś (`aud` = `client_id`, `azp`, `nonce`, `auth_time`, `sid`) + `amr`, `acr` i oświadczenia konta według zakresów (`email`, `email_verified`, `name`, `locale`, `zoneinfo` — dwa ostatnie z kopii preferencji Nexus Home) + oświadczenia planu |
| Oświadczenia planu | **przepisywane bez przeliczania** z migawki uprawnień `nexus-billing` (rozdział „Skąd identity bierze plan i preferencje oraz jak je odświeża”): `nexus_plan` — `plan`, `nexus_active` — `active`, `nexus_tier` — `tier`, `nexus_org` — `org_id` (jawny `null`), `nexus_ent_v` — `version`. Znaczenie wartości — `docs/architecture/overview.md`, załącznik „Tokeny użytkownika i oświadczenia planu”. Zmiana względem dziś: `nexus_plan` przestaje być kodem planu handlowego (`roszczenia.py:67`); kod handlowy w `nexus_tier`; przełączenie po wydaniu Nexus One czytającej `nexus_tier` (decyzja „`nexus_plan` zmienia wartości na `free`/`premium`”, krok „Migracja oświadczeń bez zrywania Nexus One”, drugi etap) |
| Przyznawanie zakresów użytkownika | `zakresy_tokenu = żądane ∩ allowed_scopes(klient) ∩ dozwolone(nexus_plan)`; `dozwolone` z katalogu `docs/architecture/billing.md` część U (biblioteka `nexus-entitlements`, wersjonowany katalog); liczone przy `/authorize`, przy wymianie kodu i **przy każdym odświeżeniu** — spadek planu zawęża zakres kolejnego access tokenu bez wylogowania (rozdział „Oświadczenia w tokenie” w `docs/architecture/billing.md`, część U) |
| Zakres `nexus.platform` | przyznawany wyłącznie klientowi `nexus-platform-operator` i wyłącznie gdy: (1) sesja ma `amr` z `mfa` albo `hwk` — inaczej interakcja wymaga kroku `mfa`, a konto bez czynnika MFA dostaje krok `enroll_mfa`; (2) `nexus-platform` potwierdza wpis w `operator_roles`: `GET /api/platform/v1/internal/operator-roles/{sub}` (token `nexus-identity-service`, zakres `nexus.platform.internal`) — `200` = przyznać, `404` = zakres pominięty (panel odpowie 403). Sprawdzenie bez pamięci podręcznej przy `/authorize`, wymianie kodu i każdym odświeżeniu; rola nie trafia do tokenu (rozdział „Panel operatora: model RBAC” w `docs/architecture/platform.md`, część E). Brak `mfa`/`hwk` w tokenie — panel zwraca `401 …/problemy/wymagane-logowanie` (załącznik „Katalog typów błędów (RFC 9457)” w `docs/architecture/overview.md`) |
| Zakresy usług | wyłącznie z `allowed_scopes` klienta usługi (rozdział „Zakresy wewnętrzne obsługiwane przez identity”), bez reguły planu |
| Zawężenie `scope`, `resource` | jak dziś: kontrola na zakresie rodziny przed rotacją, odrzucone odświeżenie nie zużywa tokenu (`NEXUS-ONE-OIDC.md`); token z `aud` `nexus-mail` dostaje każde aktywne konto, także bez skrzynki (Calendar i Contacts w Free) |

### Skąd identity bierze plan i preferencje oraz jak je odświeża

| Krok | Opis |
|---|---|
| Źródło planu | `nexus-billing`, moduł `entitlements` (`docs/architecture/billing.md` część U): `GET /api/billing/v1/entitlements/{sub}` na porcie wewnętrznym billing (`127.0.0.1:<port>`); token `client_credentials` klienta `nexus-identity-service`, `aud` `nexus-billing`, zakres `nexus.billing.internal`; nagłówki `X-Request-Id`, `If-None-Match: "<sub>:<version>"`. Odpowiedź 200 — migawka: `sub`, `plan` (`free`/`premium`), `active` (bool), `tier`, `org_id` (UUID albo `null`), `version` (rośnie), `state`, `paid_state`, `source`, `services`, `limits`, `usage`, `upgrade_url`; identity używa `plan`, `active`, `tier`, `org_id`, `version`, `state`, `paid_state`, `limits["home.devices"]`; `304` = migawka bez zmian; `404` = konto nieznane billing (konto świeże — „Wartość zastępcza”) |
| Wsad | `POST /api/billing/v1/internal/entitlements/lookups` `{subs:[…]}` (≤ 500) — rozgrzewanie pamięci po starcie i kontrola po oknie przełączenia migracji (tożsamość, płatności, profil Home) |
| Pamięć podręczna 1 | Valkey `identity:uprawnienia:<sub>` (JSON z `version`), TTL 300 s |
| Pamięć podręczna 2 | tabela `entitlement_snapshots` (ostatnia znana migawka, `fetched_at`) — używana, gdy `nexus-billing` nie odpowiada |
| Unieważnianie | zdarzenie `billing.entitlements.changed` (`subject`=`sub`; `data` = pełny stan według załącznika „Katalog zdarzeń fundamentu” w `docs/architecture/overview.md`: `plan`, `active`, `tier`, `org_id`, `version`, `state`, `paid_state`, `source`, `services`, `limits`, `previous`, `changed_features`, `reason`, `effective_at`): worker zapisuje migawkę z `data` bez dodatkowego odczytu i nadpisuje klucz Valkey; zdarzenie z `version` ≤ zapamiętanej pomijane (idempotencja, kolejność) |
| Skutek dla tokenów | nowy access token (najpóźniej po 15 min — odświeżenie) niesie nowe oświadczenia; aplikacje wymuszają odświeżenie po zdarzeniu (biblioteka `nexus-entitlements`, rozdział „Biblioteki klienckie” w `docs/architecture/billing.md`, część U); decyzje o usługach Premium podejmują serwery zasobów przez API uprawnień, nie przez introspekcję (rozdział „Oświadczenia w tokenie” w `docs/architecture/billing.md`, część U) |
| Wartość zastępcza | migawka nie starsza niż 24 h — jej wartości; starsza, brak albo `404` — `nexus_plan=free`, `nexus_tier=free`, `nexus_org` z członkostwa w identity albo `null`, `nexus_ent_v=0`, a `nexus_active` liczone z danych konta w identity: `status=active` ∧ `email_verified_at IS NOT NULL` ∧ `kind≠trial` (`docs/architecture/overview.md`, załącznik „Tokeny użytkownika i oświadczenia planu”, ostatni akapit; ta sama funkcja `free_snapshot(status, kind, email_verified)` z biblioteki `nexus-entitlements`); metryka `nexus_identity_billing_fallback_total`, kontrola gotowości „wartość zastępcza planu” (decyzja „Przy niedostępności `nexus-billing` dłużej niż 24 h”) |
| Konta próbne i operator | `kind=trial` — migawka z billing (`free`, `nexus_active=false`, `tier=free` — `docs/architecture/overview.md`, załącznik „Tokeny użytkownika i oświadczenia planu”); bez wyjątków w identity. Konto `operator` — według billing (plan wewnętrzny, `docs/architecture/billing.md`, sprawa „Konto właściciela instalacji (`ADMIN_OWNER`, plan `bez_limitu`) w Nexus Home”) |
| Preferencje `locale`, `time_zone` | jedno źródło: `shared_preferences` w Nexus Home. Identity przyjmuje `home.preferences.changed` (`data.version`, `data.preferences.language`, `data.preferences.time_zone`) i zapisuje kopię w `accounts.locale`, `accounts.time_zone`, `accounts.preferences_version` (zdarzenie ze starszą `version` pominięte); przy braku kopii (nowe konto przed pierwszym zdarzeniem) — odczyt `GET /api/home/v1/internal/accounts/{sub}/preferences` (zakres `nexus.home.internal`), a przy niedostępności Home — `locale=pl-PL`, `zoneinfo=Europe/Warsaw` bez zapisu. Kopia służy wyłącznie oświadczeniom `locale` i `zoneinfo`; zapis tylko przez Nexus Home |

### Zakresy wewnętrzne obsługiwane przez identity

Identity jako serwer zasobów przyjmuje jeden zakres wewnętrzny `nexus.identity.internal`; która usługa może wywołać którą trasę, rozstrzyga lista `x-nexus-clients` trasy w OpenAPI (`docs/architecture/overview.md`, załącznik „Uwierzytelnianie między usługami”). Klient spoza listy dostaje `403 brak-uprawnien` z `reason=client_not_allowed`.

| Trasa `nexus-identity` (port 9211, o ile nie podano inaczej) | Klienci dopuszczeni (`x-nexus-clients`) |
|---|---|
| `GET /api/identity/v1/internal/accounts/{sub}`, `POST /api/identity/v1/internal/accounts/lookup` | `nexus-home-service`, `nexus-billing-service`, `nexus-mail-service`, `nexus-search-service`, `nexus-platform-service` i każdy `nexus-<id>-service` z rozdziału „Rejestr klientów OIDC (25 repozytoriów)” |
| `PUT /api/identity/v1/internal/accounts/{sub}/mailbox` | wyłącznie `nexus-mail-service` |
| `POST /api/identity/v1/internal/deletions/{sub}/receipts/{skladnik}` | klient z `deletion_consumers.service_client_id` danego odbiorcy |
| `PUT /api/identity/v1/internal/exports/{export_id}/parts/{skladnik}` | klient z `deletion_consumers.service_client_id` danego składnika (odbiorcy eksportu = odbiorcy usunięcia) |
| `POST /oauth/token` z `grant_type=urn:ietf:params:oauth:grant-type:token-exchange` (port 9210) | klienci warstwy 3 z rejestru: `nexus-agent-service`, `nexus-ai-service`, `nexus-memory-service`, `nexus-workspace-service`, `nexus-builder-service`, `nexus-studio-service`, `nexus-video-service`, `nexus-audio-service`, `nexus-agents-service` |
| `POST /oauth/introspect` (port 9210) | `nexus-ai-service` (klucze `nxd_`), `nexus-mail-service` (klienci IMAP z tokenem) |
| `/api/identity/v1/internal/admin/*` (rozdział „API organizacji (publiczne), API wewnętrzne, trasy operatora i trasy operacyjne”) | wyłącznie `nexus-platform-service` (z nagłówkiem `X-Nexus-Operator`) |
| `/api/identity/v1/internal/queues*` | wyłącznie `nexus-platform-service` |

Trasy innych składników, które woła klient `nexus-identity-service`:

| Usługa docelowa (zakres) | Trasa | Cel |
|---|---|---|
| `nexus-billing` (`nexus.billing.internal`) | `GET /api/billing/v1/entitlements/{sub}`, `POST /api/billing/v1/internal/entitlements/lookups` | migawka planu (rozdział „Skąd identity bierze plan i preferencje oraz jak je odświeża”) |
| `nexus-billing` (`nexus.billing.internal`) | `POST /api/billing/v1/internal/entitlements/{sub}/reservations`, `POST …/reservations/{id}/commit`, `DELETE …/reservations/{id}`, `PUT /api/billing/v1/internal/entitlements/{sub}/usage/home.devices` | limit `home.devices` (rozdział „Urządzenia, limit `home.devices`, tokeny aplikacji natywnych i klucze `nxd_`”) |
| `nexus-home` (`nexus.home.internal`) | `GET /api/home/v1/internal/accounts/{sub}/preferences` | uzupełnienie kopii `locale` i `time_zone` |
| `nexus-agent` (`nexus.agent.internal`) | `POST /api/agent/v1/internal/accounts/{sub}/stop-runs` | zatrzymanie przebiegów przed usunięciem (rozdział „Kontrakt zatrzymania przebiegów `nexus-agent` i `nexus-agents`”) |
| `nexus-agents` (`nexus.agents.internal`) | `POST /api/agents/v1/internal/accounts/{sub}/stop-runs` | zatrzymanie automatyzacji i zadań w przeglądarce przed usunięciem (rozdział „Kontrakt zatrzymania przebiegów `nexus-agent` i `nexus-agents`”) |
| `nexus-memory` (`nexus.memory.internal`) | `POST /api/memory/v1/internal/grants/authorize` | zgoda na zakres wąski przy wymianie tokenu (rozdział „Oświadczenia i zakresy — mechanika wydawania”) |
| `nexus-platform` (`nexus.platform.internal`) | `GET /api/platform/v1/internal/operator-roles/{sub}` | przyznanie zakresu `nexus.platform` (rozdział „Oświadczenia i zakresy — mechanika wydawania”) |

## Model danych (baza `nexus_identity`)

Nazwy tabel po angielsku (decyzja „Nazwy tabel nowej bazy po angielsku”); odwzorowanie z tabel Nexus AI — (migracja z Nexusa 1.0 – poza planem 2.0) rozdz. 2.4.2. Wszystkie znaczniki czasu `timestamptz` UTC. W bazie wyłącznie skróty tokenów, kluczy i kodów (SHA-256); hasła i kody zapasowe — Argon2id (skróty przenoszone bajtowo w formacie PHC); sekrety TOTP i ustawienia SSO — szyfrowane kluczem z pliku 0600 (`DANACO_NEXUS_2_IDENTITY_DATA_KEY_FILE`, AES-GCM z danymi powiązanymi `tabela:kolumna:id`, wzorzec `nexus-mail-accounts/src/crypto/secret-box.ts`).

| Tabela | Klucz główny | Klucze obce / unikalne | Kolumny |
|---|---|---|---|
| `accounts` | `id` UUID (= `sub`; dowolna wersja UUID) | unikalny indeks `lower(email)` (gdy niepusty); unikalny `lower(mailbox_address)` | `email` (zapis oryginalny), `email_verified_at`, `display_name`, `locale`, `time_zone`, `preferences_version` (trzy ostatnie — kopia z `home.preferences.changed`, rozdział „Skąd identity bierze plan i preferencje oraz jak je odświeża”), `kind` (`regular`/`trial`/`operator`), `status` (`pending`/`active`/`disabled`/`deleting`/`deleted`), `disabled_reason`, `mailbox_address`, `created_at`, `updated_at`, `last_login_at`, `deleted_at`. Bez `email_normalized`, `login`, `company` (`company` — `nexus-home` `account_profile.company`; login operatora — adres e-mail konta operatora) |
| `password_credentials` | `account_id` | FK `accounts.id` ON DELETE CASCADE | `hash` (PHC), `algorithm` (`argon2id`), `params` (na przykład `m=65536,t=3,p=4`), `changed_at`, `needs_rehash` |
| `totp_factors` | `account_id` | FK `accounts.id` CASCADE | `secret_encrypted`, `confirmed_at`, `last_used_step`, `created_at` |
| `recovery_codes` | `id` UUID | FK `account_id`; indeks `account_id` | `code_hash`, `used_at`, `created_at` |
| `passkeys` | `id` UUID | FK `account_id`; unikalny `credential_id` | `public_key` (COSE), `sign_count`, `transports[]`, `backup_eligible`, `backup_state`, `aaguid`, `name`, `user_handle`, `created_at`, `last_used_at` |
| `external_identities` | (`provider`, `subject`) | FK `account_id`; unikalny (`account_id`, `provider`) | `email_at_link`, `email_verified_at_link`, `created_at`, `last_login_at` (Microsoft: `subject` = `tid:oid`) |
| `organizations` | `id` UUID (= `org_id`, `nexus_org`) | unikalny `slug`; unikalny `verified_domain` | `name`, `kind` (`business`), `domain_verification_token`, `domain_verified_at`, `mfa_required`, `password_min_length`, `created_at`, `deleted_at`. Bez `billing_group_id` — `nexus-billing` kluczuje po `organizations.id` (`docs/architecture/billing.md` część P) |
| `organization_members` | (`organization_id`, `account_id`) | FK obie | `role` (`owner`/`admin`/`member`), `created_at`, `updated_at` |
| `sso_connections` | `id` UUID | FK `organization_id` | `protocol` (`oidc`/`saml`), `name`, `email_domains[]`, `settings_encrypted`, `enabled`, `created_at` |
| `browser_sessions` | `id` UUID | unikalny `token_hash`; FK `account_id` | `amr[]`, `acr`, `auth_time`, `created_at`, `expires_at`, `idle_expires_at`, `last_seen_at`, `ip_address`, `user_agent`, `legacy_cookie` (`nexus_session`/`nexus_portal`/`null` — sesje przeniesione w oknie przełączenia migracji (tożsamość, płatności, profil Home)), `revoked_at`, `revoke_reason` |
| `login_challenges` | `id` UUID | FK `account_id` | `methods[]`, `failures`, `interaction_id`, `expires_at` (5 min), `consumed_at` |
| `interactions` | `id` UUID | FK `client_id` | parametry `/authorize` (zakres, `redirect_uri`, `state`, `nonce`, `code_challenge`, `resource[]`, `prompt`, `max_age`, `acr_values`, `device_id`, `device_name`), `browser_session_id`, `billing_reservation_id`, `signup_context` jsonb, `expires_at` (15 min) |
| `clients` | `client_id` text | — | `repository`, `name`, `type` (`public`/`confidential`), `token_endpoint_auth_method` (`none`/`private_key_jwt`/`client_secret_basic`), `jwks` (klucze publiczne) lub `secret_hash`, `redirect_uris[]`, `post_logout_redirect_uris[]`, `allowed_scopes[]`, `grant_types[]`, `first_party`, `native`, `counts_to_device_limit`, `refresh_ttl_s`, `loopback_redirect`, `required_acr`, `enabled`, `updated_at` |
| `client_assertion_jti` | (`client_id`, `jti`) | — | `expires_at` (ochrona przed powtórzeniem `private_key_jwt`; sprzątanie co godzinę) |
| `resources` | `audience` text | — | `scopes[]`, `description` |
| `consents` | (`account_id`, `client_id`) | FK obie | `scopes[]`, `granted_at`, `revoked_at` (dziś `portal_zgody`) |
| `authorization_codes` | `code_hash` | FK `client_id`; indeks `account_id`, `expires_at` | `redirect_uri`, `scope`, `resource[]`, `nonce`, `code_challenge`, `device_id`, `device_name`, `billing_reservation_id`, `auth_time`, `acr`, `amr[]`, `browser_session_id`, `created_at`, `expires_at`, `used_at`, `family_id` |
| `devices` | `id` UUID | FK `account_id`, `client_id`; unikalny (`account_id`, `client_id`, `installation_id`) gdy `revoked_at IS NULL` | instalacje klientów OIDC: `installation_id`, `kind` (`desktop`/`android`/`ios`/`extension`), `name`, `platform`, `counts_to_limit`, `created_at`, `last_seen_at`, `revoked_at`, `revoke_reason` (dziś `oidc_urzadzenia`) |
| `device_keys` | `id` UUID (= `device_tokens.id`) | FK `account_id`; unikalny `token_hash` | dawne klucze `nxd_` przeniesione 1:1 z `device_tokens`: `token_hash` (SHA-256 bajtowo), `session_hash` (dziś `sesja_hash`), `kind` (`desktop`/`android`/`extension`/`other`), `name`, `counts_to_limit`, `created_at`, `last_seen_at`, `revoked_at`, `revoke_reason`. Bez `legacy_token_hash` i `compat_until` — klucz ważny do cofnięcia, 90 dni bez użycia (`last_seen_at`, rozdział „Czasy życia”) albo wygaszenia `nxd_` po wydaniach rozwiązania „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” (plan wykonawczy `identity` (poza repozytorium), rozdział „Warunki wygaszenia `nexus-mail-accounts`, `nexus-account` i kluczy `nxd_`”, warunek 7); nowych wierszy nie przybywa |
| `token_families` | `id` UUID (= `sid`) | FK `account_id`, `device_id` (CASCADE), `browser_session_id` (SET NULL) | `client_id`, `scope`, `auth_time`, `acr`, `amr[]`, `created_at`, `revoked_at`, `revoke_reason` (dziś `oidc_rodziny`) |
| `refresh_tokens` | `token_hash` | FK `family_id` CASCADE; indeks `expires_at` | `created_at`, `expires_at`, `used_at` (dziś `oidc_refresh`, skróty bajtowo) |
| `verification_tokens` | `token_hash` | FK `account_id` | `purpose` (`email_verification`/`password_reset`/`email_change`), `new_email`, `expires_at`, `used_at` |
| `security_events` | `id` bigserial | FK `account_id` SET NULL; indeks (`account_id`, `created_at`), indeks (`type`, `created_at`) | `type` (`login.success`, `login.failure`, `login.mfa_failure`, `login.blocked`, `password.changed`, `mfa.*`, `passkey.*`, `device.*`, `session.*`, `token.exchanged`, `admin.*`, `deletion.*`), `method` (`password`/`passkey`/`external`/`sso`/`null`), `client_id`, `device_id`, `operator_sub`, `ip_address`, `user_agent`, `details` jsonb (w tym `reason` operatora), `created_at`. Zastępuje tabelę `logowania_urzadzenia` Nexus AI |
| `entitlement_snapshots` | `account_id` | FK `accounts.id` CASCADE | `plan`, `active`, `tier`, `org_id`, `version`, `state`, `paid_state`, `devices_limit`, `fetched_at` |
| `deletion_consumers` | `consumer` text (identyfikator składnika) | — | `service_client_id` (`nexus-<id>-service` — jedyny uprawniony do `receipts/{skladnik}` i `parts/{skladnik}`), `required`, `enabled_from`, `enabled` |
| `deletions` | `id` UUID (= `deletion_id`) | unikalny `account_id` (bez FK — rekord konta zostaje jako `deleted`) | `reason` (`user`/`operator`/`trial_expired`), `status` (`requested`/`delivering`/`completed`), `requested_at`, `runs_stopped_at`, `identity_deleted_at`, `completed_at`, `request_id`, `mailbox_address` (kopia do koperty), `organization_ids[]` |
| `deletion_receipts` | (`deletion_id`, `consumer`) | FK `deletion_id`, `consumer` | `publish_attempts`, `next_attempt_at` (ponowna publikacja `identity.account.deleted` dla odbiorcy bez potwierdzenia), `last_error`, `confirmed_at`, `result` (`deleted`) |
| `idempotency_keys` | (`principal`, `method_path`, `key`) | — | `request_hash`, `response_status`, `response_body`, `created_at` (24 h; `docs/architecture/overview.md`, załącznik „Idempotencja (`Idempotency-Key`)”) |
| `event_outbox` | `id` UUID (= `envelope.id`, UUIDv7) | indeks `created_at` gdy `published_at IS NULL` | `stream` (`nexus:events:identity`), `envelope` jsonb (pełna koperta), `attempts`, `last_error`, `created_at`, `published_at` — DDL wspólny z załącznika „Koperta zdarzeń i publikacja” w `docs/architecture/overview.md` |
| `processed_events` | (`group_name`, `event_id`) | — | `processed_at` — deduplikacja grupy `identity.events`, DDL wspólny z załącznika „Koperta zdarzeń i publikacja” w `docs/architecture/overview.md` |

Konto usunięte zostaje jako rekord `status=deleted` bez danych osobowych (`email`, `display_name`, `mailbox_address`, `locale`, `time_zone` = `NULL`), żeby `sub` nigdy nie został użyty ponownie i żeby potwierdzenia odbiorców miały do czego się odnieść (decyzja „Usunięte konto zostaje jako rekord `deleted` bez danych osobowych”). Usunięte w tej samej transakcji (rozdział „Przebieg”, krok 6): `password_credentials`, czynniki, passkeys, tożsamości zewnętrzne, członkostwa, zgody, urządzenia, `device_keys`, rodziny, refresh tokeny, sesje, tokeny weryfikacyjne, `entitlement_snapshots`; `security_events` zostają z `account_id = NULL` przez okres retencji (sprawa „Retencja dziennika `security_events`”).

Klucze podpisu nie są w bazie: pliki `<kid>.pem` 0600 w `<srod>/identity/sekrety/oidc-klucze/` (katalog 0700, rozdział „Sekrety: miejsca i rotacja” w `docs/architecture/platform.md`, część E), stan klucza w pliku `<kid>.state` (`next`/`current`/`retired` + znaczniki czasu). Liczniki prób logowania, wyzwania WebAuthn, lista cofnięć i pamięć uprawnień — Valkey (użytkownik ACL `nexus_identity`, prefiks `identity:`; przedsionek osobna instancja i hasło, audyt 06 „przedsionek bez izolacji”).

Rola migracji: `nexus_identity_migrator` (konwencja `nexus_<id>_migrator`, załącznik „Konwencja środowisk” w `docs/architecture/overview.md`) — właściciel schematu `nexus_identity` (migracje Alembic przy wdrożeniu); na czas okna przełączenia migracji (tożsamość, płatności, profil Home) dostaje dodatkowo `SELECT` na tabelach źródłowych bazy `nexus` dla skryptu `migrations/tozsamosc`. Uprawnienie do bazy `nexus` nadaje platforma przed oknem przełączenia migracji (tożsamość, płatności, profil Home) i odbiera po nim (`docs/architecture/platform.md` część E, migracja z Nexusa 1.0 – poza planem 2.0).

## Sesje, tokeny i cofanie

### Czasy życia

| Element | Czas | Źródło / uzasadnienie |
|---|---|---|
| Kod autoryzacji | 60 s, jednorazowy; ponowne użycie unieważnia rodzinę | `oidc/serwis.py:26` |
| Access token użytkownika | 15 min | `oidc/tokeny.py:27`; Nexus One i Sync bez zmian |
| Token usługi | 5 min, bez refresh | `docs/architecture/overview.md`, załącznik „Uwierzytelnianie między usługami” |
| Token wymieniony (RFC 8693) | ≤ 5 min i nie dłużej niż token podmiotu | ograniczenie działania w imieniu konta |
| ID token | 15 min | `oidc/tokeny.py:28` |
| Refresh — klienci natywni i Nexus One | 30 dni przesuwne, rotacja przy każdym użyciu | `oidc/serwis.py:27` |
| Refresh — klienci BFF (`*-web`) | 24 h przesuwne, nie dłużej niż sesja przeglądarkowa `__Host-nexus_id`, z którą rodzina jest związana (`token_families.browser_session_id`) | decyzja „Refresh tokeny klientów BFF 24 h przesuwne, związane z sesją `__Host-nexus_id`” |
| Refresh — `nexus-platform-operator` | 8 h bezwzględnie | panel operatora: krótsze okno po kradzieży sesji |
| Sesja przeglądarkowa identity | 30 dni bezwzględnie, 7 dni bezczynności | `portal/konta.py:46-49` (`DANACO_NEXUS_2_PORTAL_SESSION_DAYS`, `BEZCZYNNOSC`) |
| Świeże uwierzytelnienie | 600 s od `auth_time` | `docs/architecture/overview.md`, załącznik „Adresy, format, opis” |
| Wyzwanie MFA | 5 min, unieważnione po 5 błędach | `nexus-account/test/mfa-and-me.test.ts:95` |
| Interakcja `/authorize` | 15 min | ADR-0050 pkt 2 (czas próby po stronie przeglądarki) |
| Rezerwacja `home.devices` | 900 s; zatwierdzana przy wymianie kodu | `ttl_s` maks. — rozdział „Trasy dla usług” w `docs/architecture/billing.md`, część U |
| Token resetu hasła | 60 min | `token_odzyskiwania(..., minuty)` — wartość z konfiguracji |
| Klucz urządzenia `nxd_` (`device_keys`) | 90 dni bez użycia (termin odnawiany przy każdym użyciu, `last_seen_at`) | audyt 06 pkt 3; wcześniej kończy go cofnięcie przez użytkownika, zmiana hasła, blokada albo wygaszenie `nxd_` po wydaniach rozwiązania „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” (plan wykonawczy `identity` (poza repozytorium), rozdział „Warunki wygaszenia `nexus-mail-accounts`, `nexus-account` i kluczy `nxd_`”, warunek 7); `docs/adr/0001-single-sign-on-and-identity.md` decyzja 12 |

### Sesje przeglądarkowe

Ciasteczko `__Host-nexus_id` (HttpOnly, Secure, SameSite=Lax, ścieżka `/`, bez `Domain`) na pochodzeniu wystawcy `danaco-nexus.pl` — nazwa wspólna z `docs/architecture/home.md`, rozdział „Ekran logowania `/zaloguj`”. Jedna tabela `browser_sessions` zastępuje `sessions` (administrator) i `portal_sessions` (klienci). W oknie przełączenia migracji (tożsamość, płatności, profil Home) skrypt `migrations/tozsamosc` przenosi te sesje **1:1** (skrót tokenu bez zmiany, `legacy_cookie` = nazwa dawnego ciasteczka; bez zdarzeń `identity.session.revoked`). Przeglądarka ma jeszcze dawne ciasteczko (`nexus_session` albo `nexus_portal`): pierwsze żądanie do `/oauth/authorize` lub `/api/identity/v1/*` z dawnym ciasteczkiem i bez `__Host-nexus_id` znajduje sesję po skrócie, ustawia `__Host-nexus_id` z tą samą wartością i kasuje dawne ciasteczko (`Max-Age=0`); obsługa dawnych nazw kończy się wraz z wygaśnięciem ostatniej przeniesionej sesji (najpóźniej 30 dni po oknie przełączenia migracji (tożsamość, płatności, profil Home), życie bezwzględne sesji) — kontrola gotowości „sesje z dawnym ciasteczkiem” po tym terminie przełącza na ostrzeżenie, a kod obsługi usuwa wydanie następne.

Ekrany `/zaloguj…` (nexus-home) zakładają sesję wywołaniami API interakcji; każda aplikacja (BFF) uzyskuje tokeny przez `/oauth/authorize` z tą sesją bez ponownego logowania (`prompt=none` dla cichego odnowienia), a własną sesję trzyma we własnym ciasteczku `__Host-` (na przykład `__Host-nexus_home_session`, `docs/architecture/home.md`). Wylogowanie (`DELETE /api/identity/v1/sessions/current`, `/oauth/end-session`) unieważnia sesję i wszystkie rodziny klientów BFF z nią związane i publikuje `identity.session.revoked` — BFF usuwają własne sesje po `session_id` (`docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu”); rodzin klientów natywnych nie dotyka. Ciasteczko domeny nadrzędnej dla Nextcloud — `nexus_id_cloud` (rozdział „Nextcloud (Nexus Cloud)”) — tylko do przełączenia Nextcloud na OIDC (krok „Kontrakty SSO po stronie identity”).

### Urządzenia, limit `home.devices`, tokeny aplikacji natywnych i klucze `nxd_`

- **Aplikacje natywne** (Nexus One, Android, Desktop, Tauri, Expo) logują się kodem + PKCE przez przeglądarkę systemową (RFC 8252) z parametrem `device_id` (identyfikator instalacji) i dostają rodzinę refresh tokenów związaną z urządzeniem (`devices`); ponowne logowanie tej samej instalacji kończy jej poprzednią rodzinę (`oidc/serwis.py:_urzadzenie`) i nie zajmuje nowego miejsca.
- **Limit `home.devices`** (`docs/architecture/billing.md`, część U, rozdział „Katalog uprawnień”: klucz cechy `home.devices`; wartości Free i Premium w `tiers.yaml`, sprawa „Liczba urządzeń Free / Premium” w `docs/architecture/billing.md`, część o modelu uprawnień Free/Premium). Liczą się urządzenia klientów z `counts_to_device_limit=true` (klienci natywni z rozdziału „Rejestr klientów OIDC (25 repozytoriów)”, w tym `nexus-one-*`) i aktywne `device_keys`; sesje przeglądarkowe i klienci BFF się nie liczą.
  1. Przy `POST /api/identity/v1/interactions/{id}/continue` (albo przy `/oauth/authorize` z ważną sesją), gdy para (`account_id`, `client_id`, `device_id`) nie ma aktywnego urządzenia: `POST /api/billing/v1/internal/entitlements/{sub}/reservations` w `nexus-billing` `{feature:"home.devices", amount:1, ttl_s:900}` z nagłówkiem `Idempotency-Key: identity:<interaction_id>` (token `nexus-identity-service`, zakres `nexus.billing.internal`); `reservation_id` zapisany w `interactions` i `authorization_codes`.
  2. Odpowiedź `429 limit-planu` — interakcja przechodzi do kroku `device_limit`: ekran `/zaloguj` pokazuje listę aktywnych urządzeń z `devices` odpowiedzi API (429 problem+json `limit-planu`: `limit_name=home.devices`, `limit`, `used`, `requested=1`, `unit`, `plan`, `upgrade_url`, `devices`); cofnięcie urządzenia `POST /api/identity/v1/interactions/{id}/devices/{device_id}/revoke`, potem ponowienie kroku 1. Klient natywny, którego użytkownik zrezygnował, dostaje `error=access_denied&error_description=device_limit`.
  3. Wymiana kodu (`/oauth/token`): utworzenie wiersza `devices` i rodziny, potem `POST /api/billing/v1/internal/entitlements/{sub}/reservations/{id}/commit`; zdarzenie `identity.device.registered`. Błąd zatwierdzenia (`409` rezerwacja wygasła) — `invalid_grant`, urządzenie nie powstaje.
  4. Cofnięcie (użytkownik, zmiana hasła, blokada, operator, wygaszenie `nxd_`): po zatwierdzeniu transakcji worker wysyła pomiar `PUT /api/billing/v1/internal/entitlements/{sub}/usage/home.devices {value:<liczba aktywnych urządzeń i kluczy liczonych do limitu>, measured_at}` (zakres `nexus.billing.internal`) — zwolnienie miejsca bez osobnej trasy; `409` (pomiar starszy) pomijany.
  5. Niedostępność `nexus-billing` przy rezerwacji: logowanie **przechodzi** dla urządzenia już znanego; nowe urządzenie dostaje `503 usluga-niedostepna` (`dependency=billing`) i `temporarily_unavailable` w OAuth — limit nie jest omijany.
- **Klucze `nxd_`**: w oknie przełączenia migracji (tożsamość, płatności, profil Home) klucze z `device_tokens` przechodzą 1:1 do `device_keys` (skrót bajtowo) i działają dalej, dopóki są używane — wygasają po 90 dniach bez użycia (rozdział „Czasy życia”); `nexus-identity` **nie wydaje** nowych kluczy. Klucz sprawdza backend Nexus AI przez `POST /oauth/introspect` z `token_type_hint=nxd` (klient `nexus-ai-service`, pamięć 60 s) albo przez `nexus-identity-client`; odpowiedź `active`, `sub`, `token_type=nxd`, `device_id`; klucz cofnięty albo konto nieaktywne — `active:false`. Nowe wersje klientów natywnych (rozwiązanie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”) logują się kodem + PKCE i cofają swój klucz. Wygaszenie `nxd_` — warunek 7 (plan wykonawczy `identity` (poza repozytorium), rozdział „Warunki wygaszenia `nexus-mail-accounts`, `nexus-account` i kluczy `nxd_`”).

### Cofanie i jego skutek u serwerów zasobów

| Serwer zasobów | Sposób sprawdzania | Czas do skutku cofnięcia |
|---|---|---|
| Aplikacje na `nexus-identity-client` / bibliotece `api-python`/`api-ts` | podpis z JWKS + sprawdzenie `sid` w Valkey `identity:cofniete:<sid>` (zapis przy każdym unieważnieniu, TTL 15 min; odczyt przez użytkownika ACL składnika z prawem tylko do odczytu klucza `identity:cofniete:*` — `docs/architecture/platform.md` część E) | natychmiast |
| BFF aplikacji | jak wyżej + usunięcie własnej sesji po `identity.session.revoked` | natychmiast |
| Serwer Sync Nexus One | tylko JWKS (`nexus-token.guard.ts`) | ≤ 15 min (jak dziś, `NEXUS-ONE-OIDC.md`) |
| Stalwart (katalog OIDC) | tylko JWKS | ≤ 15 min; hasła aplikacji cofa `nexus-mail` po `identity.device.revoked` / `identity.credentials.changed` |
| Nextcloud | sesja `user_oidc` + hasła aplikacji | hasła aplikacji cofane po zdarzeniu (dziś `oidc/chmura.py`); sesja webowa do wygaśnięcia sesji Nextcloud (wylogowanie zwrotne — sprawa „Wylogowanie zwrotne (back-channel logout) do Nextcloud i Stalwarta”) |
| Klucze `nxd_` (Nexus AI) | introspekcja z pamięcią 60 s | ≤ 60 s |

## SSO do Nextcloud, Stalwarta i Chromium Sync — kontrakty

Implementacje po stronie aplikacji należą do planów `nexus-cloud`, `nexus-mail` i `nexus-one` (`docs/architecture/cloud.md`, `docs/architecture/mail.md`, `docs/architecture/one.md`). Tu kontrakt dostawcy.

### Nextcloud (Nexus Cloud)

| Etap | Kontrakt |
|---|---|
| Przejściowo (od okna przełączenia migracji: tożsamość, płatności, profil Home) | ta sama umowa pod `GET /api/identity/v1/sso/forward-auth` na `127.0.0.1:<port>` (migracja z Nexusa 1.0 — poza planem 2.0): wejście = ciasteczko sesji dostawcy + nagłówek `X-Forwarded-Uri`; wyjście `204` + `X-Nexus-User` (uid z `nexus-cloud`: `GET /api/cloud/v1/internal/accounts/{sub}` — trasa `docs/architecture/cloud.md`, token `nexus-identity-service`, zakres `nexus.cloud.internal`) albo `204` bez nagłówka albo `302` na `{home}/api/home/v1/auth/login?return_to=<adres chmury>` (start logowania w Nexus Home, który kończy się na ekranie `/zaloguj`, `docs/architecture/home.md`, rozdział „Ekran logowania `/zaloguj`”). Ponieważ `__Host-nexus_id` nie trafia do `cloud.danaco-nexus.pl`, do przełączenia na OIDC identity utrzymuje dodatkowo ciasteczko domeny nadrzędnej `nexus_id_cloud` (HttpOnly, Secure, `Domain=danaco-nexus.pl`, wartość = odrębny token sesji powiązany z `browser_sessions.id`) — wyjątek przejściowy z `docs/architecture/design.md` (rozdział „Adresy aplikacji — decyzja”), usuwany w kroku „Kontrakty SSO po stronie identity” |
| Docelowo | Nextcloud jako klient poufny `nexus-cloud-web` (aplikacja `user_oidc`): `discovery` = `{issuer}/.well-known/openid-configuration`, oświadczenie identyfikatora użytkownika = `sub`, `email`, `name`; zakres `nexus.cloud` wymagany; wylogowanie przez `end_session_endpoint`. Klienci WebDAV (Nexus One, aplikacje natywne): hasła aplikacji wydawane przez `nexus-cloud` po okazaniu access tokenu z `aud` `nexus-cloud` (dziś `POST /api/nexus-one/chmura/dostep`) |
| Zdarzenia dla `nexus-cloud` | `identity.device.revoked`, `identity.session.revoked`, `identity.credentials.changed` — cofnięcie haseł aplikacji urządzenia; zdarzenie `identity.account.deleted` — usunięcie konta Nextcloud i potwierdzenie `receipts/cloud` (rozdział „Usunięcie konta — jedna procedura”) |

### Stalwart (Nexus Mail) — katalog OIDC

| Element | Kontrakt |
|---|---|
| Fakty Stalwarta 0.16.24 | ADR-0008 Nexus Mail, test `nexus-mail-server/tests/integration/oidc-directory.test.ts`: w AGPL jeden katalog domyślny dla wszystkich logowań; katalog OIDC przyjmuje tylko `Bearer`, JWT z JWKS, wymagane `aud`, zakresy z `scope`, tolerancja 60 s; logowanie hasłem Basic odrzucane; klucze API i hasła aplikacji sprawdzane przed katalogiem; nieznany `kid` — ponowne pobranie JWKS dopiero po ≥ 300 s; discovery pobierane przy starcie — identity musi być osiągalny przed Stalwartem |
| Stan produkcji | Stalwart Nexus AI (`deploy/poczta/konfiguracja.ndjson`) ma katalog wewnętrzny i konta zakładane przez Nexus AI; brak OIDC |
| Plan Stalwarta (`stalwart-plan`, `Directory` typu `Oidc`) | `issuerUrl` = wystawca identity; `requireAudience` = `nexus-mail`; `requireScopes` = [`nexus.mail.write`] (dziś w ADR-0008 `mail` — zmiana w planie Nexus Mail, decyzja „Zakres wymagany przez Stalwarta `nexus.mail.write` zamiast `mail`”; token z zakresem aplikacji `nexus.mail` ma w `scope` także `nexus.mail.write`, tokeny wymienione dla Calendar i Contacts niosą ten zakres wąski); `claimUsername` = `nexus_mail_account`; `claimName` = `name` |
| Obowiązek identity | `nexus_mail_account` w każdym access tokenie z `aud` `nexus-mail` dla aktywnego konta: `accounts.mailbox_address` (ustawiany przez `nexus-mail-service` trasą `PUT /api/identity/v1/internal/accounts/{sub}/mailbox`, wartość albo `null`), a bez skrzynki adres techniczny `u<sub bez myślników>@accounts.nexus.invalid`; `nexus_mailbox` tylko przy skrzynce; konto Stalwarta zakłada `nexus-mail` po `identity.account.created` (`docs/architecture/mail.md`, decyzja „Konto Stalwarta dla każdego konta Nexus Home”); publikacja klucza `next` w JWKS ≥ 24 h przed podpisem (decyzja „Rotacja kluczy ze stanem `next` publikowanym 24 h przed użyciem”); zdarzenie `identity.signing_key.rotated` |
| Klienci IMAP/SMTP zewnętrzni | hasła aplikacji Stalwarta zakładane przez `nexus-mail` tokenem użytkownika; OAUTHBEARER/XOAUTH2 z tokenem identity |
| Przełączenie katalogu produkcyjnego | wymaga, by każde konto skrzynki miało `mailbox_address` w identity i hasło aplikacji dla klientów IMAP (dziś logują się hasłem skrzynki) — krok migracji rozwiązania „Start bez migracji danych z Nexusa 1.0” (migracja z Nexusa 1.0 — poza planem 2.0) i plan `nexus-mail` |

### Chromium Sync Nexus One (JWKS)

| Element | Kontrakt (stan dziś utrzymany) |
|---|---|
| Weryfikacja | `jwtVerify` z JWKS `{issuer}/.well-known/jwks.json`, `issuer` = `DANACO_NEXUS_2_ISSUER`, `audience` = `nexus-one-sync` (w okresie przejściowym także `nexus-one`, `docs/architecture/overview.md`, załącznik „Tokeny użytkownika i oświadczenia planu”), `algorithms` = [`ES256`], zakres `nexus.sync` albo `nexus.one.sync` (`nexus-sync/nexus-token.guard.ts:56-69`) |
| Warstwa Gaia | serwer Sync przekazuje do identity `POST /oauth/token` (`grant_type`, `refresh_token`, `client_id`), `GET /oauth/userinfo`, `POST /oauth/revoke` (`gaia-bridge.controller.ts`); identity przy niedostępności — serwer Sync odpowiada Chromium 503 `temporarily_unavailable` (ADR-0050 pkt 5) — to umożliwia okno przełączenia migracji (tożsamość, płatności, profil Home) bez wylogowania przeglądarek |
| Ścieżki i klienci | bez zmian: `/oauth/*`, `nexus-one-desktop`, `nexus-one-android` |
| Oświadczenia czytane przez przeglądarkę | `sub`, `email`, `name`, `nexus_plan`, `nexus_active` (`oidc_tokens.cc:137`); zmiana wartości `nexus_plan` na `free`/`premium` wymaga wydania przeglądarki czytającej `nexus_tier` do wyświetlania planu (decyzja „`nexus_plan` zmienia wartości na `free`/`premium`”, krok „Migracja oświadczeń bez zrywania Nexus One”, styk z `nexus-one`) |
| Usunięcie danych | serwer Sync (`one`) jest odbiorcą usunięcia (rozdział „Usunięcie konta — jedna procedura”): zdarzenie `identity.account.deleted` — usunięcie danych Sync i potwierdzenie `receipts/one` tokenem `nexus-one-service`; do czasu przejścia `one` na tokeny usług — dzisiejsza trasa `POST /wewnetrzne/konta/{sub}/usun` z sekretem `<srod>/identity/sekrety/one-sync-sekret` (`internal.controller.ts:23-35`); dziś ten punkt ma tylko serwer pierwszego toru, a na produkcji działa drugi tor bez tej trasy (`PLAN-NAPRAWY.md`, sekcja „Wykonane”) — sprawa „Docelowy serwer Sync produkcji dla usuwania danych” |

## Usunięcie konta — jedna procedura (kontrakt: załącznik „Usunięcie konta i eksport danych” w `docs/architecture/overview.md`)

### Przebieg

| Krok | Działanie | Trwałość i zdarzenia |
|---|---|---|
| 1 | Żądanie: Nexus Home — `POST /api/identity/v1/me/deletion` (świeże uwierzytelnienie ≤ 600 s — inaczej `401 wymagane-logowanie` z `reason=reauthentication`, słowo `USUWAM`, `Idempotency-Key`), operator (`POST /api/identity/v1/internal/admin/accounts/{sub}/deletion`) albo sprzątanie kont próbnych (`reason=trial_expired`, dziś `usun_wygasle_konta_probne`). Warunek wstępny dla `reason=user`: migawka uprawnień bez własnej opłacanej subskrypcji (`paid_state` ∈ {`active`, `grace`} z `source=own`) — inaczej `409 konflikt` (`conflict=state`), jak dziś (decyzja „usunięcie konta z własną opłacaną subskrypcją — `409 konflikt`”) | brak zmian przy odmowie |
| 2 | Zatrzymanie przebiegów (rozdział „Kontrakt zatrzymania przebiegów `nexus-agent` i `nexus-agents`”): synchronicznie `POST /api/agent/v1/internal/accounts/{sub}/stop-runs` i `POST /api/agents/v1/internal/accounts/{sub}/stop-runs`, równolegle, do 20 s | przy `409` od którejkolwiek usługi: procedura przerwana, konto **bez zmian**, odpowiedź `409 konflikt` z `conflict=runs_in_progress`, `running_runs` i `retry_after_seconds` (audyt 06 błąd 8); sprzątanie kont próbnych przechodzi do następnego konta |
| 3 | **Jedna transakcja**: `accounts.status=deleting`; cofnięcie sesji, rodzin, refresh tokenów, kodów, urządzeń i `device_keys`; wiersz `deletions` (`status=requested`, `runs_stopped_at`); wiersz `deletion_receipts` dla każdego odbiorcy z `deletion_consumers` (`required=true`, `enabled_from` ≤ `requested_at`); w `event_outbox`: `identity.account.deleted` (= żądanie usunięcia; `deletion_id`, `reason`, `requested_at`, `required_consumers`, `mailbox_address`, `organization_ids`), `identity.session.revoked` (`reason=deleted`) dla każdej sesji i rodziny, `identity.device.revoked` (`reason=deleted`) | konto natychmiast nieaktywne: każda weryfikacja — `401 konto-nieaktywne` (`reason=pending_deletion`); `nexus-billing` odmawia nowych rezerwacji i anuluje subskrypcje; odpowiedź klientowi `202 {"deletion_id","status":"requested","status_url":"/api/identity/v1/me/deletion"}` |
| 4 | Wpisy `identity:cofniete:<sid>` w Valkey dla wszystkich rodzin | natychmiastowe odcięcie aplikacji |
| 5 | Każdy odbiorca przyjmuje `identity.account.deleted` z szyny (rozwiązanie „Wspólne dane i synchronizacja”) w swojej grupie odbiorców, usuwa dane konta i potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/{skladnik}` z `{"deletion_id","result":"deleted"}` (zakres `nexus.identity.internal`, `Idempotency-Key`); identity zapisuje `confirmed_at` w `deletion_receipts` | ponawianie według rozdziału „Reguły potwierdzeń” |
| 6 | Po komplecie potwierdzeń: usunięcie danych tożsamości (rozdział „Model danych (baza `nexus_identity`)”, akapit o koncie usuniętym) w jednej transakcji z `accounts.status=deleted`, `deleted_at`, `deletions.status=completed`, `completed_at`; w `event_outbox`: `identity.account.purged`; pomiar `home.devices` = 0 | koniec procedury; naprawa audytu 06 błąd 6: rekord i dane tożsamości znikają razem, po danych składników |

### Reguły potwierdzeń

| Reguła | Wartość |
|---|---|
| Potwierdzenie | wyłącznie `POST /api/identity/v1/internal/deletions/{sub}/receipts/{skladnik}` z `{"deletion_id","result":"deleted"}`; także dla konta, którego odbiorca nie zna (`result":"deleted"` bez danych do usunięcia); `client_id` tokenu musi równać się `deletion_consumers.service_client_id` (inaczej `403 brak-uprawnien`); odpowiedź `204`. Kod odpowiedzi doręczenia nie jest potwierdzeniem (audyt 06 błąd 14: 404 z niewłaściwej usługi uznane za sukces) |
| Ponawianie | identity ponownie publikuje `identity.account.deleted` dla odbiorców bez potwierdzenia: odstępy 1 min, 5 min, 30 min, 2 h, 8 h, potem co 24 h **bez limitu prób** — wpis nigdy nie jest porzucany (audyt 06 błąd 15: porzucenie po 40 próbach); ręczne porzucenie wyłącznie operacją `discard` kolejki (`/api/identity/v1/internal/queues/deletion_receipts/items/{id}/discard`) z wpisem `operator_audit` (rozdział „Kontrakt kolejek (dla panelu operatora)” w `docs/architecture/platform.md`, część E) |
| Kontrola wieku | kontrola gotowości `ciezka` „usunięcia kont” (`/health/ready?rodzaj=ciezka`, zbierana przez `doctor`): najstarszy niepotwierdzony wpis > 6 h — ostrzeżenie, > 48 h — **błąd**; metryka `nexus_identity_deletion_oldest_pending_seconds`; kolejka `deletion_receipts` widoczna w panelu (rozdział „Kontrakt kolejek (dla panelu operatora)” w `docs/architecture/platform.md`, część E) |
| Idempotencja | odbiorca deduplikuje po `id` koperty i `deletion_id` (`processed_events`); ponowne potwierdzenie `receipts` — odpowiedź zapisana (`Idempotent-Replayed: true`) |
| Lista odbiorców | `deletion_consumers` zasiewana z `clients/deletion-consumers.json`, 22 odbiorców: `home`, `billing` (anonimizacja klienta Stripe z zachowaniem faktur i księgi, `usuwanie_konta.py:8-11`), `platform` (moduł `support`: anonimizacja zgłoszeń, decyzja „moduł `support` jest odbiorcą usunięcia konta i częścią eksportu” w `docs/adr/0015-support-and-operations.md`), `mail`, `one`, `cloud`, `photos`, `calendar`, `contacts`, `password`, `wallet`, `chat`, `search`, `agent`, `ai`, `memory`, `workspace`, `builder`, `studio`, `video`, `audio`, `agents`; poza listą: `design`, `website` (brak danych konta), `identity` (właściciel); `platform` dodatkowo zapisuje `identity.account.deleted` i `identity.account.purged` w dzienniku audytu; nowy odbiorca dostaje `enabled_from` — procedury sprzed tej daty go nie wymagają |
| Okres przejściowy | dopóki Nexus AI jest monolitem: odbiorca `ai` (monolit: `usun_dane_konta` bez rekordu konta, także w imieniu `agent`, `memory`, `workspace`, `builder`, `studio`, `home` do czasu ich wydzielenia) przyjmuje zdarzenie i potwierdza `receipts/ai`; `one` (serwer Sync), `cloud` (dziś `_usun_chmure` w Nexus AI), `billing` (po wydzieleniu `nexus-billing`); pozostali włączani `enabled_from` przy pierwszym wydaniu |
| Wpis Sync z Nexus AI | kolejka `nexus_one_usuniecia_sync` (1 wpis) przechodzi w oknie przełączenia migracji (tożsamość, płatności, profil Home) skryptem `migrations/tozsamosc` jako `deletions` (`status=requested`) + `deletion_receipts` odbiorcy `one` z wyzerowaną liczbą prób |

### Kontrakt zatrzymania przebiegów `nexus-agent` i `nexus-agents`

| Element | Kontrakt |
|---|---|
| Wywołanie | `POST /api/agent/v1/internal/accounts/{sub}/stop-runs` na porcie wewnętrznym `nexus-agent` (token `nexus-identity-service`, `aud` `nexus-agent`, zakres `nexus.agent.internal`) i `POST /api/agents/v1/internal/accounts/{sub}/stop-runs` na porcie wewnętrznym `nexus-agents` (`aud` `nexus-agents`, zakres `nexus.agents.internal`); nagłówek `X-Request-Id`; ten sam kształt odpowiedzi |
| Semantyka | usługa blokuje przyjmowanie nowych przebiegów (w `nexus-agents`: automatyzacji i zadań w przeglądarce) konta, anuluje przebiegi `starting` od razu, ustawia żądanie anulowania trwających i czeka na ich zamknięcie (do 20 s); przy `409` blokada nowych przebiegów zostaje zdjęta (konto bez zmian) |
| Odpowiedzi | `200 {"stopped": n, "running": 0}` — można usuwać; `409` problem+json `konflikt` (`conflict=runs_in_progress`) z `running_runs` (lista identyfikatorów) i `retry_after_seconds` — przebiegi nie zamknęły się w czasie; `404` niedozwolone (konto bez przebiegów — `200 {"stopped":0,"running":0}`) |
| Usunięcie danych | `agent` i `agents` są odbiorcami z rozdziału „Reguły potwierdzeń”: usuwają dane przebiegów po zdarzeniu `identity.account.deleted` i potwierdzają `receipts/agent` i `receipts/agents` (`docs/architecture/overview.md`, załącznik „Mapa błędów audytu 06 na składniki i kroki”, audyt 06 błąd 8) |
| Okres przejściowy | w monolicie Nexus AI: funkcja `zatrzymaj_przebiegi_konta` z łatki 08 audytu 06 (`usuwanie_konta.py`), wystawiona przez endpoint wewnętrzny Nexus AI o tym samym kształcie |
| Test kontraktu | `nexus-identity/tests/test_usuwanie_konta.py::test_usuniecie_konta_najpierw_zatrzymuje_trwajace_zadanie` (dublet testowy usługi agenta zwracający 409 — konto zostaje `active`, brak `identity.account.deleted` w `event_outbox`, klient dostaje 409 `konflikt` (`conflict=runs_in_progress`) z `running_runs`) |

## Zależności

| Od | Co | Rodzaj |
|---|---|---|
| `nexus-billing` (`docs/architecture/billing.md` część U, `docs/architecture/billing.md` część P) | `GET /api/billing/v1/entitlements/{sub}`, `POST /api/billing/v1/internal/entitlements/lookups`, `POST /api/billing/v1/internal/entitlements/{sub}/reservations` (+ `commit`), `PUT /api/billing/v1/internal/entitlements/{sub}/usage/home.devices`, `GET /api/billing/v1/internal/org-subscriptions/{org_id}`, zdarzenie `billing.entitlements.changed`; potwierdzenie usunięcia `receipts/billing` | twarda (z rezerwą migawki); dla nowych urządzeń — twarda |
| Biblioteka `nexus-entitlements` (`docs/architecture/billing.md` część U) | katalog zakresów i funkcja `dozwolone(nexus_plan)`, `free_snapshot`, format 402 | twarda (pakiet) |
| `nexus-home` (`docs/architecture/home.md`) | ekrany `/zaloguj…` (krok „Ekran /zaloguj”) na API interakcji (rozdział „API interakcji logowania `/api/identity/v1` (bez tokenu) dla ekranów `/zaloguj…`”); zdarzenie `home.preferences.changed` i `GET /api/home/v1/internal/accounts/{sub}/preferences`; potwierdzenie usunięcia `receipts/home` | twarda dla kroku „Nexus AI jako klient OIDC nexus-ai-web (BFF)” (logowanie przez ekrany) |
| `nexus-platform` (`docs/architecture/platform.md` część E) | `GET /api/platform/v1/internal/operator-roles/{sub}`, jednostki, PostgreSQL (w tym rola `nexus_identity_migrator`), Valkey (ACL), Caddy z rejestru `skladniki.json`, sekrety, kontrakt gotowości i kolejek, `doctor` | twarda |
| `nexus-platform` (`docs/architecture/platform.md` część W) | szablon repozytorium i kontroli jakości, rejestr produkcji wewnętrznej, `components.lock.json` | twarda |
| `nexus-platform/migracje` (migracja z Nexusa 1.0 — poza planem 2.0) | uruchomienie skryptu `migrations/tozsamosc` w oknie przełączenia migracji (krok „Okno przełączenia migracji: tożsamość, płatności, profil Home”), raport zgodności | twarda dla przełączenia produkcji |
| Kontrakty wspólne (`nexus-platform/kontrakty`, biblioteki `api-python`, `api-ts`; `docs/architecture/overview.md`, załącznik „Kontrakty wspólne — treść pełna”) | koperta zdarzeń, katalog problemów, `Idempotency-Key`, `X-Request-Id`, `trasy.json` | twarda |
| Szyna zdarzeń (`docs/adr/0004-shared-data-and-sync.md`) | transport `event_outbox` | miękka (skrzynka nadawcza buforuje) |
| `nexus-agent`, `nexus-agents` (`docs/architecture/agent-nexus.md`, `docs/architecture/agents.md`) | `stop-runs` przy usuwaniu | twarda dla usuwania |
| `nexus-memory` — punkt decyzji zgód rozwiązania „Pamięć agenta między aplikacjami (Nexus Memory)” (`docs/architecture/memory.md`) | `POST /api/memory/v1/internal/grants/authorize` przy wymianie tokenu | twarda dla kroku „Wymiana tokenu RFC 8693” (do czasu wydania: tabela `consents`) |
| Odbiorcy usunięcia (22 składniki z rozdziału „Reguły potwierdzeń”) | odbiór `identity.account.deleted` i potwierdzenia `receipts/{skladnik}` | twarda dla `identity.account.purged` |
| Zewnętrzne | konsola Google Cloud, Microsoft Entra, Apple Developer, GitHub OAuth Apps; DNS (TXT organizacji, `apple-developer-domain-association`) | blokady zewnętrzne (plan wykonawczy `identity` (poza repozytorium), rozdział „Ryzyka i blokady zewnętrzne”) |

## Bezpieczeństwo i limity

| Obszar | Ustalenie |
|---|---|
| Wyliczanie kont | logowanie zawsze dwie weryfikacje Argon2 (skrót zastępczy), odzyskiwanie i rejestracja z jednakową odpowiedzią i wysyłką po odpowiedzi (audyt 06) |
| Licznik prób | Valkey, okno 15 min: 10 nieudanych prób na konto (także nieistniejące), po adresie IP z grupowaniem IPv6 do /64; `/oauth/token` 30 nieudanych wymian / 15 min z adresu — 429 `Retry-After: 900` (stan dziś); sprawdzenie nie zakłada wpisu (audyt 06 „słownik rośnie”); odpowiedź `429 zbyt-wiele-zadan` z `limit_scope` ∈ {`ip`, `login`} (załącznik „Katalog typów błędów (RFC 9457)” w `docs/architecture/overview.md`) |
| Blokada konta po próbach | po 10 nieudanych próbach: 15 min (zachowanie `nexus-account`, `auth-flow.test.ts:126`), jednakowa odpowiedź |
| Zmiana hasła / reset | cofa sesje przeglądarkowe, rodziny i klucze `nxd_` poza bieżącym oknem/urządzeniem; reset cofa wszystko (sprawa „zmiana hasła a klucze urządzeń”) |
| Konto bez rekordu, zablokowane, usuwane | weryfikacja tokenu i sesji zawsze przez `konto_aktywne` — `401 konto-nieaktywne` z `reason` ∈ {`deleted`, `disabled`, `pending_deletion`} (audyt 06 błąd 7; załącznik „Katalog typów błędów (RFC 9457)” w `docs/architecture/overview.md`) |
| MFA wymuszone | organizacja z `mfa_required` i klient `nexus-platform-operator` — rejestracja TOTP w trakcie logowania; łączenie konta zewnętrznego z istniejącym kontem wymaga MFA konta, jeśli je ma |
| Operator | zakres `nexus.platform` tylko z `amr` `mfa`/`hwk` i wpisem `operator_roles` (rozdział „Oświadczenia i zakresy — mechanika wydawania”); trasy `/api/identity/v1/internal/admin/*` wyłącznie tokenem `nexus-platform-service` z `nexus.identity.internal` i nagłówkiem `X-Nexus-Operator`; każda operacja w `security_events` z `operator_sub` i `reason` |
| Passkeys | weryfikacja origin (lista `DANACO_NEXUS_2_IDENTITY_WEBAUTHN_ORIGINS` = host wystawcy, na którym działa `/zaloguj`), RP ID `danaco-nexus.pl`, wymagane `userVerification=required` dla logowania bez hasła, odrzucenie cofniętego licznika (gdy `sign_count` > 0), wyzwanie jednorazowe 5 min |
| Dostawcy zewnętrzni | tylko HTTPS w produkcji; `state`, `nonce`, PKCE; łączenie z istniejącym kontem tylko przy potwierdzonym adresie u dostawcy; Apple i Microsoft włączane wyłącznie z kompletem konfiguracji (`oauth.test.ts:219`) |
| Klienci usług | `private_key_jwt` z `jti` jednorazowym (`client_assertion_jti`), `exp` asercji ≤ 5 min; zakresy `nexus.<id>.internal` nigdy w tokenach użytkownika; token przedsionka odrzucany przez produkcję (inny wystawca i klucze); klient spoza `x-nexus-clients` trasy — `403 brak-uprawnien` |
| Wymiana tokenu | wyłącznie dla klientów warstwy 3 z listy `x-nexus-clients` (rozdział „Zakresy wewnętrzne obsługiwane przez identity”), konta Premium i zakresu ze zgodą; `aud` wyłącznie aplikacji Free; każda wymiana w `security_events` |
| Izolacja | cudze zasoby — 404 (organizacje, urządzenia, sesje); API wewnętrzne, trasy operatora i operacyjne tylko na `127.0.0.1:<port>`, odrzucenie nagłówków proxy |
| Przedsionek | osobne konto systemowe, baza `nexus_identity_test`, Valkey przedsionka z hasłem, osobny katalog kluczy i wystawca (audyt 06) |
| Nagłówki | `Cache-Control: no-store` dla `/oauth/*` i `/api/identity/v1/*`, HSTS także na 401 (audyt 06 „nagłówki”); CSP ekranów `/zaloguj` ustawia Caddy dla plików `nexus-home` (`docs/architecture/home.md`) |
| Dzienniki | maskowanie `code`, `id_token_hint`, `client_assertion`, `subject_token`, `actor_token`, tokenów w adresach (stan dziś); dziennik bezpieczeństwa w `security_events`, retencja 400 dni (sprawa „retencja dziennika `security_events`”) |
| Limity zasobów | jednostki z `MemoryMax`, `TasksMax` (domyślne API 1G/2G/512, worker 2G/4G/1024 — rozdział „Usługi wspólne (w posiadaniu `platforma`)” w `docs/architecture/platform.md`, część E) |

---

# Rozwiązanie — Jednolite logowanie i tożsamość

Wymagania `docs/adr/0013-security-and-gdpr.md`: `auth_time` ≤ 600 s dla działań z rozdziału „Katalog działań rejestrowanych (minimum)” (dekorator z `nexus-security`) i wpisy `audit_log` tożsamości (w `docs/adr/0013-security-and-gdpr.md` wiersz kroków dla składnika `tozsamosc`: „`auth_time` ≤ 600 s … wpisy `audit_log` tożsamości”); w procedurze usunięcia `notify_address` szyfrowany `nexus_security.crypto` i e-mail potwierdzenia po `identity.account.purged`, `sid` w access tokenie dla list odrzuceń w składnikach (w tym samym rozdziale wiersz kroków dla składnika `tozsamosc`: „uzupełnienia: `stop-runs`, `notify_address`, `sid`”).

## Problem

Ekosystem ma dziś trzy systemy kont (rozdział „Stan wyjściowy: trzy systemy kont”): produkcyjny dostawca OIDC Nexus AI bez MFA, passkeys i logowania zewnętrznego; `nexus-mail-accounts` z MFA i passkeys, ale tylko w stosie deweloperskim, z własnym wystawcą `accounts.danaco-nexus.pl`; `nexus-account` z pełnym zestawem funkcji (MFA, passkeys, Google/Microsoft/Apple/GitHub, SSO organizacji), z którego na produkcji działa wyłącznie serwer Sync. Usługi rozmawiają ze sobą sekretami współdzielonymi (HMAC usuwania Sync, `X-Nexus-Sekret` chmury). Klient Nexus Home ma mieć **jedno** konto, które otwiera wszystkie 10 aplikacji Free i — przy planie Premium — 9 usług Premium.

## Rozwiązanie

| Obszar | Rozwiązanie |
|---|---|
| Jeden dostawca | `nexus-identity`, kod produkcyjny Nexus AI (`backend/nexus/oidc`, `api/auth.py`, `api/oidc.py`, `portal/konta.py`) jako rdzeń; wystawca bez zmian (`danaco-nexus.pl`); `sub` = `portal_users.id` |
| Protokół | OAuth 2.1: wyłącznie kod autoryzacji z PKCE S256, bez implicit i hasła; `state`, `nonce`; `iss` w odpowiedzi (RFC 9207); RFC 8707 `resource`; RFC 7009 revoke; RFC 7662 introspect; RFC 8414 metadane; RFC 8252 aplikacje natywne; RFC 7523 `private_key_jwt`; RFC 8693 wymiana tokenu (tylko warstwa 3, konto Premium, zgoda z rozwiązania „Pamięć agenta między aplikacjami (Nexus Memory)”) |
| Podpis | ES256, JWKS `/.well-known/jwks.json`; rotacja: klucz `next` w JWKS 24 h przed użyciem, `retired` 24 h po wycofaniu (dłużej niż 15 min życia tokenu i 300 s pamięci JWKS Stalwarta) |
| Ekrany logowania | jeden zestaw `/zaloguj…` w `nexus-home` (logowanie, rejestracja, drugi składnik, zgoda, odzyskiwanie, limit urządzeń) na hoście wystawcy, na API interakcji `nexus-identity`; witryna i aplikacje prowadzą do nich przez przepływ OIDC |
| Sesje przeglądarkowe | jedno ciasteczko dostawcy `__Host-nexus_id` i tabela `browser_sessions` zamiast `nexus_session` + `nexus_portal` (sesje przeniesione 1:1, bez ponownego logowania); 30 dni / 7 dni bezczynności; aplikacje (BFF) dostają tokeny bez ponownego logowania i trzymają je po stronie serwera |
| Usługi między sobą | klient `nexus-<id>-service` na składnik, `client_credentials` + `private_key_jwt`, token 5 min, jeden zakres `nexus.<id>.internal` na usługę docelową z listą klientów trasy `x-nexus-clients`; koniec sekretów współdzielonych |
| Urządzenia i limit | urządzenia klientów natywnych i dawne klucze na jednej liście; limit `home.devices` rezerwowany w `nexus-billing` (`POST /api/billing/v1/internal/entitlements/{sub}/reservations`) przy logowaniu nowej instalacji (`429 limit-planu` z listą do cofnięcia), zwalniany pomiarem po cofnięciu |
| Dawne klucze urządzeń | `nxd_` przeniesione 1:1 do `device_keys`, ważne do wygaszenia po rozwiązaniu „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” (warunek „wygaszenie kluczy `nxd_`” w plan wykonawczy `identity` (poza repozytorium)) i wygasające po 90 dniach bez użycia; nowych kluczy identity nie wydaje |
| Tokeny aplikacji natywnych | kod + PKCE w przeglądarce systemowej, rodziny refresh tokenów 30 dni z rotacją i wykrywaniem ponownego użycia |
| Odświeżanie | rodziny tokenów: ponowne użycie zużytego tokenu albo kodu unieważnia całą rodzinę (stan dziś, `oidc/serwis.py`) |
| MFA | TOTP z ochroną przed powtórzeniem, 10 kodów zapasowych, wyzwanie 5 min / 5 błędów; wymuszanie przez organizację i dla panelu operatora; `amr`/`acr` w tokenach; świeże uwierzytelnienie operacji wrażliwych 600 s |
| Passkeys | WebAuthn L3: logowanie bez hasła i drugi składnik |
| Logowanie zewnętrzne | Google, Microsoft, Apple (OIDC), GitHub (OAuth 2 + API adresów); łączenie z kontem tylko przy potwierdzonym adresie i z MFA konta |
| SSO organizacji | OIDC i SAML 2.0 po potwierdzonej domenie (DNS TXT), polityki MFA i długości haseł; zdarzenia `identity.organization.membership_changed` i `identity.organization.sso_changed` jako jedyne źródło członkostwa dla `nexus-billing` i `nexus-workspace` |
| Operator | zakres `nexus.platform` tylko z MFA i wpisem `operator_roles`; blokada (`disable`), odblokowanie (`enable`), reset MFA i wylogowanie przez trasy `/api/identity/v1/internal/admin/*` (zakres `nexus.identity.internal`, wyłącznie `nexus-platform-service`) |
| SSO do Nextcloud | `forward_auth` na identity (`/api/identity/v1/sso/forward-auth`, ciasteczko `nexus_id_cloud`) w pierwszym wdrożeniu; Nextcloud jako klient OIDC (`nexus-cloud-web`) + hasła aplikacji urządzeń po zakończeniu wdrożenia |
| SSO do Stalwarta | katalog domyślny OIDC: `aud` `nexus-mail`, zakres `nexus.mail.write`, nazwa użytkownika z `nexus_mail_account` (także konta bez skrzynki) |
| Chromium Sync | bez zmian kontraktu JWKS (`aud` `nexus-one-sync` i `nexus-one`, `nexus.sync`/`nexus.one.sync`); warstwa Gaia w serwerze Sync |
| Unieważnianie przy zmianie hasła | wybór użytkownika (decyzja właściciela 04.10.2026): pole wyboru „Wyloguj pozostałe urządzenia” przy zmianie hasła i „Wyloguj wszystkie urządzenia” przy resecie hasła, oba domyślnie zaznaczone; zaznaczone — cofnięcie sesji przeglądarkowych, rodzin tokenów i kluczy `nxd_` (przy zmianie poza bieżącym); odznaczone — urządzenia zostają zalogowane; zdarzenie `identity.credentials.changed` z polem `signed_out_devices` |
| Usunięcie konta | jedna procedura w identity: zatrzymanie przebiegów `nexus-agent` i `nexus-agents`, jedna transakcja blokady z `identity.account.deleted` i wierszami `deletion_receipts`, 22 odbiorców usuwa dane i potwierdza `receipts` (ponawianie bez porzucania), usunięcie danych tożsamości po komplecie, `identity.account.purged` (rozdział „Usunięcie konta — jedna procedura”) |
| Plan w tokenie | mechanika z rozdziałów „Oświadczenia i zakresy — mechanika wydawania” i „Skąd identity bierze plan i preferencje oraz jak je odświeża” (oświadczenia przepisane z migawki `GET /api/billing/v1/entitlements/{sub}`); znaczenie w rozwiązaniu „Model uprawnień Free/Premium” i w załączniku „Tokeny użytkownika i oświadczenia planu” w `docs/architecture/overview.md` |
| Preferencje | `locale`, `zoneinfo` w tokenie z kopii `home.preferences.changed`; jedno źródło — Nexus Home |
| Migracja | skrypt bazodanowy `nexus-platform/migrations/tozsamosc` w oknie przełączenia migracji (tożsamość, płatności, profil Home), skróty haseł, sesji, refresh tokenów i kluczy bajtowo, nikt nie loguje się ponownie |
| Wygaszenie | `nexus-mail-accounts` i funkcje kont `nexus-account` po warunkach 1–6 z rozdziału „Warunki wygaszenia `nexus-mail-accounts`, `nexus-account` i kluczy `nxd_`” (plan wykonawczy `identity` (poza repozytorium)); klucze `nxd_` po warunku „wygaszenie kluczy `nxd_`” |

## Przepływ logowania (aplikacja webowa z BFF)

```mermaid
sequenceDiagram
    participant U as Przeglądarka
    participant A as Backend aplikacji (BFF, np. Nexus Mail)
    participant H as Ekrany /zaloguj (pliki nexus-home na hoście wystawcy)
    participant I as nexus-identity (/oauth, /api/identity/v1)
    participant B as nexus-billing (entitlements)
    U->>A: otwarcie aplikacji (brak sesji aplikacji)
    A->>U: 302 /oauth/authorize (PKCE S256, state, nonce, scope openid nexus.mail)
    U->>I: /oauth/authorize
    alt brak sesji __Host-nexus_id
        I->>U: 302 /zaloguj?interakcja=<id>
        U->>H: GET /zaloguj?interakcja=<id>
        H->>I: GET /api/identity/v1/interactions/<id>
        H->>I: POST /api/identity/v1/sessions (hasło) → wyzwanie MFA
        H->>I: POST /api/identity/v1/sessions/mfa/totp (Set-Cookie __Host-nexus_id)
        H->>I: POST /api/identity/v1/interactions/<id>/continue
        I->>H: 200 redirect_to
    end
    I->>B: GET /api/billing/v1/entitlements/{sub} (pamięć 300 s, migawka)
    I->>U: 302 redirect_uri?code&state&iss
    U->>A: /api/mail/v1/auth/callback?code
    A->>I: POST /oauth/token (code, code_verifier, private_key_jwt)
    I->>A: access (ES256, aud nexus-mail, scope, nexus_plan...), id_token, refresh (rodzina)
    A->>U: ciasteczko __Host- aplikacji (tokeny zostają w BFF)
```

# Rejestr decyzji i sprawy do decyzji właściciela

## Rejestr decyzji przyjętych w zadaniu

| Nr | Decyzja | Uzasadnienie | Odwracalna |
|---|---|---|---|
| Decyzja 1 | `nexus-identity` w Pythonie/FastAPI na kodzie Nexus AI; `nexus-mail-accounts` i `nexus-account` (NestJS) tylko jako specyfikacja zachowania | ciągłość produkcji dla Nexus One; jeden stos backendu fundamentu (`docs/architecture/overview.md`, rozdział „Rozstrzygnięcia wiążące (2026-10-04)”) | tak (przed krokiem „Skrypt nexus-platform/migrations/tozsamosc/{przenies,sprawdz}.py”) |
| D2 | Trasy OAuth pod `/oauth/…` (nie `/authorize`, `/token` w katalogu głównym) — odstępstwo od nazw tras ze zlecenia (`/authorize`, `/token`, `/userinfo`, `/revoke`, `/introspect`) | Nexus One ma ścieżki w konfiguracji i w kodzie (ADR-0050, `nexus-sync/config.ts`); punkty publikuje `/.well-known/openid-configuration` | tak |
| Decyzja 3 | Błędy `/oauth/*` w formacie RFC 6749 §5.2, a nie RFC 9457 | wymóg protokołu; trasy `/api/identity/v1/*` i `/health/*` w RFC 9457 (załącznik „Katalog typów błędów (RFC 9457)” w `docs/architecture/overview.md`) — odstępstwo dotyczy wyłącznie tras protokołu | nie dotyczy |
| Decyzja 4 | Rotacja kluczy ze stanem `next` publikowanym 24 h przed użyciem (zmiana względem `oidc/klucze.py`, gdzie najnowszy klucz podpisuje od razu) | Stalwart pobiera JWKS dla nieznanego `kid` dopiero po ≥ 300 s (ADR-0008 pkt 4) | tak |
| Decyzja 5 | `nexus_plan` zmienia wartości z kodu planu handlowego (`roszczenia.py`) na `free`/`premium`; kod handlowy w `nexus_tier`; zmiana na produkcji dopiero po wydaniu Nexus One czytającej `nexus_tier` | załącznik „Tokeny użytkownika i oświadczenia planu” w `docs/architecture/overview.md`, krok „Migracja oświadczeń bez zrywania Nexus One”; Nexus One czyta `nexus_plan` (`oidc_tokens.cc:137`) | tak |
| Decyzja 6 | Oświadczenie `nexus_mail_account` (adres skrzynki albo `u<sub bez myślników>@accounts.nexus.invalid`) w każdym tokenie z `aud` `nexus-mail`; `nexus_mailbox` tylko do wyświetlania, gdy skrzynka istnieje | Stalwart mapuje konto po `claimUsername`; adres logowania (`email`) różni się od adresu skrzynki (ADR-0022 Nexus Mail, kolumna `mail_address`); konta bez skrzynki korzystają z Calendar i Contacts na Stalwarcie (`docs/adr/0001-single-sign-on-and-identity.md` decyzja 8, `docs/architecture/mail.md`, decyzja „nazwa użytkownika w Stalwarcie = oświadczenie `nexus_mail_account`”); przyjęte w załączniku „Tokeny użytkownika i oświadczenia planu” w `docs/architecture/overview.md` | tak |
| Decyzja 7 | Konto właściciela instalacji (`ADMIN_OWNER` …`a1`) jako konto `kind=operator` z niezmienionym `sub`; logowanie adresem e-mail konta operatora (login `settings.admin_username` wygasa, sprawa migracja z Nexusa 1.0 – poza planem 2.0) | zachowanie danych i tokenów administratora, (migracja z Nexusa 1.0 – poza planem 2.0) decyzja 2 | tak |
| Decyzja 8 | Przy niedostępności `nexus-billing` dłużej niż 24 h (wiek migawki) albo braku migawki: `nexus_plan=free`, `nexus_tier=free`, `nexus_active` z danych konta w identity (załącznik „Tokeny użytkownika i oświadczenia planu” w `docs/architecture/overview.md`) | domknięcie dostępu Premium bez odcinania kont Free od Nexus One | tak |
| Decyzja 9 | Nazwy tabel nowej bazy po angielsku (dziś polskie: `oidc_kody`, `oidc_rodziny`…), odwzorowanie w (migracja z Nexusa 1.0 – poza planem 2.0) rozdz. 2.4.2 | nazwy techniczne w kodzie po angielsku (`docs/architecture/overview.md`, rozdział „Rozstrzygnięcia wiążące (2026-10-04)”) | tak (przed krokiem „Skrypt nexus-platform/migrations/tozsamosc/{przenies,sprawdz}.py”) |
| Decyzja 10 | Usunięte konto zostaje jako rekord `deleted` bez danych osobowych | `sub` nie może wrócić; potwierdzenia odbiorców odnoszą się do konta | tak |
| Decyzja 11 | Refresh tokeny klientów BFF 24 h przesuwne, związane z sesją `__Host-nexus_id`; natywne 30 dni; panel operatora 8 h | ograniczenie skutku kradzieży; wylogowanie u dostawcy kończy sesje wszystkich aplikacji webowych | tak |
| Decyzja 12 | Zakres wymagany przez Stalwarta `nexus.mail.write` zamiast `mail` (ADR-0008 Nexus Mail); przy przyznaniu zakresu aplikacji `nexus.<id>` identity wypisuje w `scope` także `nexus.<id>.read` i `nexus.<id>.write` | reguła nazw zakresów `nexus.<id>` (załącznik „Tokeny użytkownika i oświadczenia planu” w `docs/architecture/overview.md`); Stalwart przyjmuje wtedy tokeny użytkownika i tokeny wymienione jednym warunkiem (`docs/adr/0001-single-sign-on-and-identity.md` decyzja 9) | tak |
| Decyzja 13 | Potwierdzenie usunięcia wyłącznie trasą `receipts` (rozstrzygnięcie „Usunięcie konta”); `identity.account.deleted` trafia na szynę, a identity ponawia publikację dla odbiorców bez potwierdzenia | szyna „co najmniej raz” nie daje wydawcy potwierdzenia wykonania, więc potwierdzeniem jest jawne wywołanie odbiorcy, a nie kod odpowiedzi doręczenia | tak |
| Decyzja 14 | `oidc/chmura.py` (hasła aplikacji Nextcloud) i `oidc/zasady.py` (zasady profilu przeglądarki) wydzielane do `nexus-cloud` i `nexus-one`; `plan_i_aktywnosc` do `nexus-billing` | to logika aplikacji i uprawnień, nie tożsamości | tak |
| Decyzja 15 | Ekrany logowania, rejestracji, MFA, zgody, odzyskiwania i limitu urządzeń należą do `nexus-home` (`/zaloguj…` na hoście wystawcy, `docs/architecture/home.md`, rozdział „Ekran logowania `/zaloguj`”); `nexus-identity` nie ma interfejsu, dostarcza API interakcji i ciasteczko `__Host-nexus_id`; `/oauth/authorize` bez sesji — `302 /zaloguj?interakcja=<id>` | jeden system interfejsu konta; to samo pochodzenie dla ciasteczka i API | tak |
| Decyzja 16 | Wszystkie aplikacje przeglądarkowe jako poufni klienci BFF (`nexus-<id>-web`, `private_key_jwt`), żadnych publicznych klientów SPA | tokeny poza magazynem przeglądarki (`docs/architecture/overview.md`, rozdział „Tożsamość: jeden dostawca OIDC”) | tak |
| Decyzja 17 | Klient usługi `nexus-<id>-service` dla 22 repozytoriów z backendem i klienci ról `nexus-platform-service`, `nexus-platform-pipeline-service`, `nexus-platform-migrations-service` | załącznik „Uwierzytelnianie między usługami” w `docs/architecture/overview.md` | tak |
| Decyzja 18 | Zakresy usługowe: jeden zakres `nexus.<id>.internal` na usługę docelową; dostęp do trasy rozstrzyga lista `x-nexus-clients` w OpenAPI (rozdział „Zakresy wewnętrzne obsługiwane przez identity”). Trasy identity dopisane do załącznika „Uwierzytelnianie między usługami” w `docs/architecture/overview.md`: `PUT …/accounts/{sub}/mailbox`, `POST /oauth/introspect`; trasa platformy `GET /api/platform/v1/internal/operator-roles/{sub}` | jedna konwencja zakresów w ekosystemie; najmniejsze uprawnienie bez mnożenia zakresów | tak |
| Decyzja 19 | Panel operatora: klient `nexus-platform-operator`, `aud` `nexus-platform`, zakres `nexus.platform` (tylko z MFA i rolą w `operator_roles`); API wewnętrzne platformy przyjmuje wyłącznie tokeny usług z zakresem `nexus.platform.internal` | zakres użytkownika `nexus.platform` nie otwiera tras wewnętrznych — te wymagają tokenu `client_credentials` z listy `x-nexus-clients` | tak |
| Decyzja 20 | Klient migracji tożsamości nie istnieje; `nexus-platform-migrations-service` nie ma zakresu `nexus.identity.internal` | dane tożsamości przenosi skrypt bazodanowy (krok „Skrypt nexus-platform/migrations/tozsamosc/{przenies,sprawdz}.py”) | tak |
| Decyzja 21 | Plan z `GET /api/billing/v1/entitlements/{sub}`, wsad `POST /api/billing/v1/internal/entitlements/lookups`, rezerwacje `POST /api/billing/v1/internal/entitlements/{sub}/reservations`, pomiar `PUT /api/billing/v1/internal/entitlements/{sub}/usage/{metric}` | jedna przestrzeń tras uprawnień (`docs/architecture/billing.md` część U) | tak |
| Decyzja 22 | Zdarzenia organizacji publikuje wyłącznie `nexus-identity`: `identity.organization.membership_changed` (także przy założeniu — `owner` — i rozwiązaniu — `role=null` dla każdego członka) i `identity.organization.sso_changed` | jeden wydawca na fakt; katalog z załącznika „Katalog zdarzeń fundamentu” w `docs/architecture/overview.md` | tak |
| Decyzja 23 | Identity od początku na własnej bazie `nexus_identity`; dane przechodzą w oknie przełączenia migracji (tożsamość, płatności, profil Home) skryptem; identity przed oknem przełączenia migracji działa tylko na przedsionku z własną bazą | produkcja ma 2 konta portalu i 0 rodzin OIDC (migracja z Nexusa 1.0 — poza planem 2.0); faza pośrednia na tabelach bazy `nexus` wymagałaby roli z dostępem do cudzej bazy na stałe (`docs/architecture/overview.md`, rozdział „Rozstrzygnięcia wiążące (2026-10-04)”) | tak (przed krokiem „Skrypt nexus-platform/migrations/tozsamosc/{przenies,sprawdz}.py”) |
| Decyzja 24 | Przeniesienie danych skryptem bazodanowym `nexus-platform/migrations/tozsamosc` rolą `nexus_identity_migrator` w oknie przełączenia migracji (tożsamość, płatności, profil Home); API importu tożsamości nie powstaje | jedno miejsce odpowiedzialności za model danych, bez tras migracyjnych w produkcyjnym API | tak |
| Decyzja 25 | Sesje przeglądarkowe, rodziny i refresh tokeny przenoszone 1:1 (bez masowego cofnięcia i bez zdarzeń `identity.session.revoked`); klucze `nxd_` w `device_keys` aktywne do wygaszenia po wydaniu rozwiązania „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” (warunek wygaszenia: wydanie klientów natywnych z tokenami OIDC), najdłużej 90 dni bez użycia | nikt nie loguje się ponownie; klienci natywni bez nowej wersji działają do wydań rozwiązania „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” | tak |
| Decyzja 26 | API wewnętrzne pod `/api/identity/v1/internal/…`, trasy operatora pod `/api/identity/v1/internal/admin/…`, oba na porcie 9211; `/health/*` na 9210, `/metrics` na 9211 | konwencja tras i portów z rozdziału „Adresy, format, opis” załącznika w `docs/architecture/overview.md` | tak |
| Decyzja 27 | Ciasteczko dostawcy `__Host-nexus_id`, przejściowe ciasteczko chmury `nexus_id_cloud`; `forward_auth` pod `/api/identity/v1/sso/forward-auth` (prefiks `sso` w `trasy.json` identity); `/health/live`, `/health/ready` bez tokenu | (migracja z Nexusa 1.0 – poza planem 2.0) rozdz. 4.3 C; `docs/architecture/home.md`, rozdział „Ekran logowania `/zaloguj`” | tak |
| Decyzja 28 | Oświadczenia planu przepisywane z migawki bez przeliczania w identity; znaczenie `nexus_active` według załącznika „Tokeny użytkownika i oświadczenia planu” w `docs/architecture/overview.md` | jedna reguła w silniku `nexus-billing` | tak |
| Decyzja 29 | `nexus-cloud-web` (Nextcloud `user_oidc`) z `client_secret_basic` — wyjątek od `private_key_jwt` | `user_oidc` konfiguruje się sekretem klienta; obsługę `private_key_jwt` sprawdza krok „Kontrakty SSO po stronie identity” w zainstalowanej wersji (przy obsłudze — przejście na `private_key_jwt`) | tak |
| Decyzja 30 | Typy problemów z katalogu w załączniku „Katalog typów błędów (RFC 9457)” w `docs/architecture/overview.md`: `wymagane-logowanie` (401; `reason=reauthentication`, `max_age`, `login_url` przy świeżym uwierzytelnieniu), `konto-nieaktywne` (401, `reason` ∈ {`deleted`, `disabled`, `pending_deletion`}), `limit-planu` (429, także dla `home.devices`), `zbyt-wiele-zadan` (429, `limit_scope`), `konflikt` (409, `conflict` ∈ {`runs_in_progress`, `active_subscription`, `state`}), `brak-uprawnien` (403), `usluga-niedostepna` (503) | jeden katalog 19 typów ekosystemu | tak |
| Decyzja 31 | Świeże uwierzytelnienie operacji wrażliwych: `auth_time` ≤ 600 s | rozdział „Adresy, format, opis” załącznika w `docs/architecture/overview.md` | tak |
| Decyzja 32 | Usunięcie konta z własną opłacaną subskrypcją — `409 konflikt` (`conflict=active_subscription`), jak dziś | zachowanie `portal.py` w. 818–869 oczekiwane przez Nexus Home; inaczej anulowanie subskrypcji przez billing w trakcie usuwania — sprawa „Usunięcie konta natychmiast (dziś) czy z karencją” | tak |
| Decyzja 33 | Usuwanie w dwóch krokach: transakcja blokady (`status=deleting`, cofnięcia, `deletion_receipts`, `identity.account.deleted`) i transakcja końcowa po komplecie potwierdzeń (dane tożsamości, `status=deleted`, `identity.account.purged`) | `nexus-billing` dostaje żądanie przed usunięciem danych tożsamości (odmowa rezerwacji, anulowanie subskrypcji); konto nigdy nie zostaje „bez rekordu z działającą sesją” (audyt 06 błąd 6) | tak |
| Decyzja 34 | Dawne ciasteczka `nexus_session`/`nexus_portal` zamieniane na `__Host-nexus_id` przy pierwszym żądaniu po oknie przełączenia migracji (tożsamość, płatności, profil Home), do wygaśnięcia ostatniej przeniesionej sesji | warunek przeniesienia sesji 1:1 przy zmianie nazwy ciasteczka | tak |
| Decyzja 35 | Przed transakcją blokady identity zatrzymuje przebiegi w `nexus-agent` i w `nexus-agents` (automatyzacje, zadania w przeglądarce) — ten sam kontrakt `stop-runs` (rozdział „Kontrakt zatrzymania przebiegów `nexus-agent` i `nexus-agents`”) | obie usługi wykonują działania w imieniu konta; trwające działanie po blokadzie konta zapisałoby dane po ich usunięciu | tak |
| Decyzja 36 | Operator nie może zresetować własnego MFA ani wyłączyć własnego konta (`403`) | ochrona przed przejęciem panelu po kradzieży sesji operatora | tak |

## Sprawy do decyzji właściciela

| Nr | Sprawa | Rekomendacja |
|---|---|---|
| Sprawa 1 | Czy zmiana hasła ma cofać klucze urządzeń bez sesji (rozszerzenie, klucz wklejony) — zmiana świadomej decyzji z commita `29a007c1` i testu `test_portal.py:691-715` (audyt 06) | **rozstrzygnięte 04.10.2026 (właściciel):** decyduje użytkownik — pole wyboru przy zmianie i resecie hasła, domyślnie zaznaczone (wylogowanie); bez wyboru stałego po stronie systemu |
| Sprawa 2 | Czy konto właściciela instalacji (`operator`) dostaje `nexus_plan=premium` bez subskrypcji | według `nexus-billing` (plan wewnętrzny, `docs/architecture/billing.md`, sprawa „Konto właściciela instalacji (`ADMIN_OWNER`, plan `bez_limitu`) w Nexus Home”), bez wyjątku w identity |
| S3 | Usunięcie konta natychmiast (dziś) czy z karencją (Nexus Mail, Nexus One: anulowanie w karencji); czy usunięcie z opłacaną subskrypcją ma być odrzucane (decyzja „Usunięcie konta z własną opłacaną subskrypcją → `409 konflikt`”) czy anulować subskrypcję | karencja 14 dni z blokadą logowania i możliwością anulowania; dane usuwane po karencji tą samą procedurą — wymaga zmiany regulaminu; do czasu decyzji — natychmiast i 409 przy opłacanym planie |
| S4 | Retencja dziennika `security_events` | 400 dni; po usunięciu konta wpisy z `account_id = NULL` przez 400 dni |
| Sprawa 5 | Wymiana tokenów RFC 8693 dla Agenta Nexus i usług Premium | przyjęte w załączniku „Uwierzytelnianie między usługami” w `docs/architecture/overview.md`; identity dostarcza w kroku „Wymiana tokenu RFC 8693”; zgody rozwiązania „Pamięć agenta między aplikacjami (Nexus Memory)” w `nexus-memory` |
| Sprawa 6 | Dostawca captcha przy rejestracji i resecie (Turnstile, hCaptcha) | Turnstile — wymaga konta u dostawcy i klucza |
| Sprawa 7 | Wylogowanie zwrotne (back-channel logout) do Nextcloud i Stalwarta | tak dla Nextcloud (`user_oidc`), krok w planie `nexus-cloud` |
| Sprawa 8 | Docelowy serwer Sync produkcji dla usuwania danych (tor pierwszy czy dodanie odbiorcy `identity.account.deleted` z potwierdzeniem `receipts/one` w torze drugim, port 8991) — otwarte w `PLAN-NAPRAWY.md` | dodać trasę w torze, który zostaje w `nexus-one`; adres w `deletion_consumers` |
| Sprawa 9 | Konta deweloperskie Google Cloud, Microsoft Entra, Apple Developer (płatne), GitHub OAuth App — zakłada właściciel | założyć przed krokiem „Dostawcy zewnętrzni Google, Microsoft, Apple, GitHub” |
| Sprawa 10 | Docelowy wystawca (na przykład `https://konto.danaco-nexus.pl`) — wynik rozwiązania „System projektowy i nawigacja między aplikacjami” | zostawić `danaco-nexus.pl`; zmiana tylko z okresem podwójnego JWKS |
| Sprawa 11 | Nexus One dla kont Free (`nexus_active=true` dla każdego potwierdzonego konta) | wpuścić konta Free do Nexus One (przeglądarka jest aplikacją Free); wybór zmienia wyłącznie silnik `nexus-billing`, identity bez zmian (decyzja „Oświadczenia planu przepisywane z migawki bez przeliczania w identity”) |
| Sprawa 12 | Wartość limitu `home.devices` (`docs/architecture/billing.md`, część o modelu uprawnień Free/Premium, sprawa „Liczba urządzeń Free / Premium”) i termin wygaszenia kluczy `nxd_` (warunek wygaszenia w decyzji o kluczach `nxd_` w `device_keys`), jeśli wydania rozwiązania „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” się opóźnią | wartość według katalogu uprawnień (Free 5); `nxd_` wygaszać dopiero po 30 dniach bez użycia — bez sztywnej daty |

# Styki z innymi składnikami

| Z kim | Co `tozsamosc` oddaje | Czego oczekuje |
|---|---|---|
| `docs/architecture/home.md` (Nexus Home) | API interakcji logowania `/api/identity/v1` (bez tokenu) dla ekranów `/zaloguj…` (`prompt=create`, adresy z wiadomości `/zaloguj/potwierdzenie`, `/zaloguj/nowe-haslo`, ciasteczko `__Host-nexus_id`); API `/api/identity/v1/me/*` (świeże uwierzytelnienie 600 s, typ `wymagane-logowanie`), stan usunięcia (`/api/identity/v1/deletions/{id}`), eksport (`/api/identity/v1/me/exports`), lista urządzeń z limitem; klienci `nexus-home-web` (powrót `/api/home/v1/auth/callback`) i `nexus-home-service` | ekrany `/zaloguj…` (krok „Ekran /zaloguj” w planie `nexus-home`) przed krokiem „Nexus AI jako klient OIDC nexus-ai-web (BFF)”; zdarzenie `home.preferences.changed` i trasa `GET /api/home/v1/internal/accounts/{sub}/preferences`; `company` w `account_profile`; potwierdzenie usunięcia `receipts/home` i część eksportu `parts/home`; konsument `identity.session.revoked` po `session_id` |
| `docs/architecture/billing.md` część U (uprawnienia, rozwiązanie „Model uprawnień Free/Premium”) | mechanika: przecięcie zakresów przy `/authorize`, wymianie i odświeżeniu; przepisanie oświadczeń z migawki; rezerwacja `home.devices`; pomiar `usage`; wymiana tokenu tylko dla Premium | katalog zakresów i `dozwolone(nexus_plan)` w `nexus-entitlements`, `free_snapshot`, trasy `GET /api/billing/v1/entitlements/{sub}`, `POST …/lookups`, `POST …/{sub}/reservations`, `PUT …/{sub}/usage/{metric}`; wspólne przypadki testowe `claims.json` (kroki „Reguła zakresów i przypadki oświadczeń dla nexus-identity” w planie `nexus-billing` i „Oświadczenia planu” w planie `nexus-identity`); konsumpcja `identity.organization.membership_changed` |
| `docs/architecture/billing.md` część P (billing) | `sub`, zdarzenia `identity.account.created`/`deleted`/`purged`, `identity.organization.membership_changed` (jeden wydawca), klient `nexus-billing-service` | `billing.entitlements.changed` z pełną migawką i `version`; potwierdzenie usunięcia `receipts/billing`; utrata planu `business` w migawce wyzwala usunięcie członkostwa w identity |
| `docs/architecture/design.md` (system projektowy) | wymagania ekranów (pola z `autocomplete`, stany ładowania i błędu, problem `limit-planu` z listą urządzeń) przekazywane przez Nexus Home | komponenty `@nexus/design-react/auth` dla ekranów `/zaloguj` (krok „Komponenty ekranów logowania i MFA @nexus/design-react/auth” na kształcie API interakcji z kroku „Rejestr klientów i serwerów zasobów w bazie”) |
| `docs/architecture/platform.md` część E (platforma) | wpis rejestru składnika (porty 9210/9211), trasy Caddy w `skladniki.json` (`/.well-known/*` z `oauth-authorization-server` i plikiem Apple, `/oauth/*`, `/api/identity/v1/*`), kontrakt gotowości i kolejek (`deletion_receipts`, `event_outbox`), trasy operatora `/api/identity/v1/internal/admin/*`, zakres `nexus.platform`, zdarzenia `identity.account.disabled`/`enabled` | trasa `GET /api/platform/v1/internal/operator-roles/{sub}` (zakres `nexus.platform.internal`); panel wywołuje identity tokenem `nexus-platform-service`; rola `nexus_identity_migrator` z `SELECT` na bazie `nexus` w oknie przełączenia migracji (tożsamość, płatności, profil Home); ACL Valkey dający składnikom odczyt `identity:cofniete:*`; kolejność startu (identity przed Stalwartem) |
| `docs/architecture/platform.md` część W (potok) | artefakt i testy dymne z logowaniem; kontrola jakości z `oasdiff` i schematami zdarzeń; pakiety `nexus-identity-client` i `@nexus/identity-client` | szablon kontroli jakości, rejestr produkcji wewnętrznej i pakietów, `components.lock.json`, zestaw klientów i kluczy przedsionka; `smoke.ready` = `/health/ready` |
| (migracja z Nexusa 1.0 – poza planem 2.0) (migracja) | skrypt `nexus-platform/migrations/tozsamosc/{przenies,sprawdz}.py` (krok „Skrypt nexus-platform/migrations/tozsamosc/{przenies,sprawdz}.py”) i runbook przełączenia Caddy; model z rozdziału „Model danych (baza `nexus_identity`)” (`password_credentials`, `device_keys`, `browser_sessions`, `security_events`, `kind='trial'`, `organizations` bez `billing_group_id`); przyjmowanie UUID dowolnej wersji | uruchomienie skryptu w oknie przełączenia migracji (tożsamość, płatności, profil Home) po kroku „Wydanie: przedsionek repozytorium — produkcja wewnętrzna”; raport zgodności i E2E (kroki planu migracji „Skrypt kont”, „Skrypt chmura” i „Dane syntetyczne”); `portal_users.active=false` — `status=disabled`; pola `identity.account.created` według rozdziału „Zdarzenia `identity.*`” (`kind`, `method=migration`); brak zdarzeń `identity.session.revoked` przy migracji |
| `docs/architecture/overview.md` (kontrakty wspólne) | zdarzenia `identity.*` zgodne z załącznikiem „Katalog zdarzeń fundamentu”; rejestr klientów (rozdział „Rejestr klientów OIDC (25 repozytoriów)”, 55 wpisów; 51 po kroku „Wygaszenie” w `docs/adr/0009-mobile-and-desktop-clients.md`); trasy wewnętrzne identity (rozdział „Zakresy wewnętrzne obsługiwane przez identity”); procedury usunięcia i eksportu (rozdział „Usunięcie konta — jedna procedura”, załącznik „Usunięcie konta i eksport danych”); odstępstwa: decyzja „Trasy OAuth pod `/oauth/…`” i decyzja „Błędy `/oauth/*` w formacie RFC 6749 §5.2, a nie RFC 9457” | konwencje załączników „Adresy, format, opis”, „Katalog typów błędów (RFC 9457)”, „Tokeny użytkownika i oświadczenia planu”, „Uwierzytelnianie między usługami”, „Koperta zdarzeń i publikacja” oraz „Konwencja środowisk” w `docs/architecture/overview.md` bez zmian w trakcie wykonania; każda zmiana kontraktu przez kontrolę zgodności (`oasdiff`, schematy zdarzeń) |
| Aplikacje Free (`docs/architecture/mail.md`, `docs/architecture/one.md`, `docs/architecture/cloud.md` i pozostałe) | kontrakty załącznika „Usunięcie konta i eksport danych”, rejestr klientów (`-web` BFF, `-service`), zdarzenia, pakiet `nexus-identity-client`, kontrakt potwierdzenia usunięcia (`receipts`) i części eksportu (`parts`), tokeny wymienione z `act.sub` | katalog OIDC Stalwarta, `user_oidc` w Nextcloud, odbiorcy `identity.account.deleted` potwierdzający `receipts/{skladnik}` (także dla nieznanego konta), trasa usuwania w serwerze Sync (sprawa „Docelowy serwer Sync produkcji dla usuwania danych”), `PUT /api/identity/v1/internal/accounts/{sub}/mailbox` z `nexus-mail`, transport szyny (`docs/adr/0004-shared-data-and-sync.md`) |
| Usługi Premium (`docs/architecture/agent-nexus.md`, `docs/architecture/agents.md`, `docs/architecture/memory.md`, `docs/architecture/ai.md` i pozostałe; `docs/adr/0005-agent-memory-across-apps.md`, `docs/adr/0009-mobile-and-desktop-clients.md`, `docs/adr/0013-security-and-gdpr.md`) | kontrakt `stop-runs` (rozdział „Kontrakt zatrzymania przebiegów `nexus-agent` i `nexus-agents`”), klienci natywni, wymiana tokenu (krok „Wymiana tokenu RFC 8693”), sprawdzanie kluczy `nxd_` przez introspekcję | `POST /api/agent/v1/internal/accounts/{sub}/stop-runs` i `POST /api/agents/v1/internal/accounts/{sub}/stop-runs` (`409 konflikt` z `conflict=runs_in_progress` i `running_runs`), odbiorcy usunięcia i eksportu na trasach `receipts` i `parts`, `POST /api/memory/v1/internal/grants/authorize` dla wymiany tokenu, wydania klientów rozwiązania „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” (warunek wygaszenia kluczy `nxd_`), procedura RODO całości (rozwiązanie „Bezpieczeństwo i RODO ekosystemu Nexus”) korzystająca z rozdziału „Usunięcie konta — jedna procedura” |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
