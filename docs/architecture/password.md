<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/password.md -->
<!-- Responsibility:   Documents password.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Architektura — Nexus Password (`password`)

| Pole | Wartość |
|---|---|
| Dokument | `docs/architecture/password.md` (para: plan wykonawczy `password` (poza repozytorium)) |
| Składnik | `password` — Nexus Password, aplikacja usługowa Free (bez AI) |
| Repozytorium | `nexus-password/kod` (repozytorium wewnętrzne aplikacji `nexus-password`; w `repozytorium danaco-nexus-2.0` jako `nexus-password/` przez git subtree) |
| Pozycja w tabeli składników | `n = 13` (`docs/architecture/overview.md`, rozdział „Identyfikatory składników”); wartości — rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” |
| Warstwa | aplikacje Free (warstwa 2): Mail, One, Cloud, Photos, Calendar, Contacts, Password, Wallet, Chat, Search |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, protokół usunięcia konta i eksportu, prefiksy tras, katalog błędów RFC 9457, odbiorców i zakresy tokenów, kontrolę stanu i metryki, konwencję środowisk, wersje narzędzi (Python 3.12), punkty rozszerzeń Premium (załącznik „Punkty rozszerzeń Premium” w `docs/architecture/overview.md`) i regułę „Free bez AI” (łączniki narzędzi agenta `password_*` są w `nexus-agent`). Transport zdarzeń, licznik przestrzeni i kontrakt aplikacji Free opisuje `docs/adr/0004-shared-data-and-sync.md`. Kontraktów nie powtarza się tutaj; tabela podaje wartości tego składnika.

| Element | Wartość dla `password` |
|---|---|
| Identyfikator kodu, pozycja `n` | `password`, 13 |
| Repozytorium | `nexus-password/kod` |
| Porty | produkcja 9330 (HTTP) / 9331 (wewnętrzny); przedsionek składnika 9335 / 9336; przedsionek ekosystemu 9337 / 9338; procesy dodatkowe — rozdział „Porty składnika” |
| Konta, bazy, Valkey | `nexus-password`, `nexus-password-test`, `nexus-password-przedsionek`; bazy `nexus_password`, `nexus_password_test`, `nexus_password_przedsionek`; role `nexus_password_app`, `nexus_password_migrator`; klucze Valkey `password:*` |
| Hosty (wariant poddomen) | `password.danaco-nexus.pl`, `password.test.danaco-nexus.pl`, `password.przedsionek.danaco-nexus.pl` |
| Tokeny | `aud` = `nexus-password`; zakres aplikacji `nexus.password` (= `nexus.password.read` + `nexus.password.write`, załącznik „Tokeny użytkownika i oświadczenia planu” w `docs/architecture/overview.md`); zakres wewnętrzny `nexus.password.internal` z listą `x-nexus-clients`; klienci `nexus-password-web` (BFF), `nexus-password-service` |
| Zdarzenia | wydawca `password.*` (strumień `nexus:events:password`); grupa odbiorcza `password.events`; lejek `password.premium_extension.viewed` / `.activated` (`POST /api/password/v1/premium-extension-events`) |

Architektura i plan są parą (plan wykonawczy `password` (poza repozytorium)); numeracja rozdziałów pochodzi z opracowania źródłowego. Kroki planu mają identyfikatory `password.01` …; kroki innych planów zapisuje się `<składnik>.<numer>`, kroki tematów przekrojowych (szyna i dane wspólne, kontrakt aplikacji Free, powiadomienia) mają identyfikatory zapisane w tabelach kroków w `docs/adr/` (`docs/architecture/overview.md`, rozdział „Oznaczenia kroków planów”).

### 0.1 Porty składnika

| Przesunięcie | Produkcja | Przedsionek składnika (`-przedsionek`) | Przedsionek ekosystemu (`-test`) | Proces i rola |
|---|---|---|---|---|
| `+0` | 9330 | 9335 | 9337 | API `/api/password/v1/*` i aplikacja webowa, `/health/*` |
| `+1` | 9331 | 9336 | 9338 | port wewnętrzny: `/api/password/v1/internal/*`, `/metrics` |
| `+2` | 9332 | z puli 9460–9499 | z puli 9460–9499 | `nexus-password-breach` (Go; wołany wyłącznie przez API), `/health/*`, `/metrics` |

Przesunięcia `+0` i `+1` mają w przedsionkach stałe porty `+5`/`+6` (składnik) i `+7`/`+8` (ekosystem); procesy dodatkowe przedsionków dostają porty z puli 9460–9499 przydzielane w rejestrze składników `nexus-platform/uslugi/skladniki.json` (rozstrzygnięcie 11).

### 0.2 Ustalenia wspólne z innymi dokumentami

| Sprawa | Ustalenie |
|---|---|
| Dostęp do danych Sync | BFF Nexus Password (`apps/api`, klient poufny `nexus-password-web`) wywołuje kontrakt REST `nexus-one` `/api/one/v1/sync/*` (`docs/architecture/one.md`, rozdział „Kontrakt danych haseł i passkeys dla Nexus Password”, decyzja „Nexus Password korzysta z kontraktu REST”) serwer–serwer tokenem `aud=nexus-one` uzyskanym parametrem `resource` (RFC 8707); przeglądarka woła wyłącznie własne źródło `password.danaco-nexus.pl`; trasy `nexus-one` nie mają CORS (wymaganie „brak CORS”) |
| Odbiorcy tokenu | `nexus-password` dla `/api/password/v1/*`; `nexus-one` z zakresami `nexus.password.write` / `nexus.password.read` dla `/api/one/v1/sync/*`; oba tokeny trzyma sesja serwerowa BFF |
| Usunięcie konta i eksport | konsument `identity.account.deleted` i `identity.account.export_requested` w grupie `password.events` (rozstrzygnięcia „Usunięcie konta” i „Eksport danych”, załącznik „Usunięcie konta i eksport danych” w `docs/architecture/overview.md`) |
| Zdarzenia Sync | `one.sync.reset` i `one.sync.keys_changed` (wymaganie „zdarzenia po zapisie NIGORI i resecie”) w grupie `password.events` |

## 1. Cel i miejsce w ekosystemie

Nexus Password to menedżer danych logowania użytkownika **do serwisów zewnętrznych** (hasła, notatki do haseł, passkeys), dostępny po założeniu konta Nexus Home w planie Free, bez AI.

Co dostaje użytkownik Free:

| Funkcja | Gdzie | Uwagi |
|---|---|---|
| Sejf haseł zaszyfrowany frazą synchronizacji | Nexus One (natywny menedżer haseł Chromium), aplikacja webowa Nexus Password, aplikacje mobilne (`docs/architecture/ai.md`; opracowanie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”, `docs/adr/0009-mobile-and-desktop-clients.md`) | jedna fraza, jeden magazyn na serwerze Sync |
| Odczyt, dodawanie, edycja, usuwanie, notatki | aplikacja webowa | odszyfrowanie wyłącznie w przeglądarce |
| Generator haseł i fraz | aplikacja webowa, Nexus One (generator Chromium) | lokalny, `crypto.getRandomValues` |
| Kontrola haseł: słabe, powtórzone, stare | aplikacja webowa | lokalnie, bez AI, bez wysyłania haseł |
| Sprawdzenie wycieków (k-anonimowość) | aplikacja webowa | 5 znaków skrótu SHA-1, usługa samodzielnie hostowana |
| Import (CSV Chrome, Bitwarden, 1Password) i eksport | aplikacja webowa | plik przetwarzany lokalnie, nigdy nie trafia na serwer w postaci jawnej |
| Autouzupełnianie | Nexus One (natywnie), Android/iOS (rozdział „Autouzupełnianie”) | — |
| Kod odzyskiwania | aplikacja webowa | koperta kluczy szyfrowana kodem, serwer nie zna kodu |
| Wykaz zapisanych passkeys | aplikacja webowa | metadane (`rp_id`, `user_name`, data), usuwanie |

Miejsce w ekosystemie: Nexus Password jest **widokiem i narzędziami** nad danymi, które Nexus One już synchronizuje (ADR-0005, ADR-0014, ADR-0022 w `nexus-one-1/docs/adr/`). Nie ma drugiego magazynu haseł.

Poza zakresem: hasło do konta Nexus Home, MFA i passkeys logowania do Nexus Home (`tozsamosc`); hasła aplikacji Nextcloud i poświadczenia skrzynek (`cloud`, `mail`); udostępnianie w rodzinie i Grupie (punkt na później, rozdział „Udostępnianie w rodzinie i Grupie — punkt na później”).

## 2. Stan wyjściowy z kodu (sprawdzone ścieżki)

| Obszar | Fakt | Ścieżka |
|---|---|---|
| Menedżer haseł przeglądarki | natywny menedżer Chromium 154 bez łatek Nexusa; żadna z 18 łatek (`patches/series`) nie dotyczy `components/password_manager` | `nexus-one-1/nexus-one-browser/patches/0001…0018`, `nexus-one-1/chromium/src/components/password_manager/` |
| Wymaganie produktu | BR-7 „Menedżer haseł i passkeys zsynchronizowane E2E”, SY-2 „Hasła i dane wrażliwe szyfrowane po stronie klienta” | `nexus-one-1/docs/architecture/prd.md` |
| Plan rozszerzeń Nexus One | „Menedżer haseł z oceną siły — menedżer haseł Chromium (Sync z frazą, ADR-0014) w wyglądzie Nexus” | `nexus-one-1/docs/architecture/funkcje-rozszerzone.md:57` |
| Serwer Sync | protokół Chromium Sync, `POST /v1/sync/command`, NestJS + Fastify + Drizzle + protobufjs, osobny proces `sync-main.ts` | `nexus-one-1/nexus-account/service/src/sync/`, `src/nexus-sync/`, ADR-0005, ADR-0022 |
| Tabele Sync | `sync_accounts(user_id PK, store_birthday, version, keystore_key_encrypted)`, `sync_entities(user_id, id) PK, data_type_id, version, specifics bytea, encrypted bool, client_tag_hash…`, indeks `(user_id, data_type_id, version)` | `nexus-account/service/drizzle-sync/0000_nexus_one_sync.sql` |
| Typy wrażliwe | `SENSITIVE_TYPES = {PASSWORDS 45873, AUTOFILL, AUTOFILL_PROFILE, CONTACT_INFO, WEBAUTHN_CREDENTIAL 895275, WIFI_CONFIGURATION}`; commit bez frazy — „Dane wrażliwe wymagają frazy synchronizacji (Custom Passphrase)”; powrót z `CUSTOM` do Keystore odrzucany | `nexus-account/service/src/sync/sync.service.ts:31–38, 326–344`, `src/sync/protocol.ts:289–338` |
| Uwierzytelnienie Sync | token Nexusa przez JWKS, ES256, `typ: at+jwt`, odbiorca `nexus-one-sync`, zakres `nexus.sync`; `userId` = `sub` konta Nexusa; stałe `SYNC_AUDIENCE`, `SYNC_SCOPE` (`docs/architecture/one.md`, rozdział „Protokół Chromium Sync (serwer `sync-server`)”, zmienia je w macierz odbiorców w kroku „Kontrakt REST dla Nexus Password”) | `nexus-account/service/src/nexus-sync/nexus-token.guard.ts:16–17` |
| Dostawca OIDC Nexusa | zakresy `nexus.sync`, `nexus.assistant`, `nexus.cloud.write`, `nexus.browser_policy`, `nexus.calendar.write`; `AUD_SYNC = "nexus-one-sync"`; klienci `nexus-one-desktop`, `nexus-one-android` | `nexus-ai/backend/nexus/oidc/klienci.py`, `nexus-ai/docs/architektura/NEXUS-ONE-OIDC.md` |
| Wdrożenie Sync | **tylko przedsionek**: `nexus-one-sync-przedsionek.service`, `127.0.0.1:<port>`, wystawca `https://test.danaco-nexus.pl`; brak produkcji | `<katalog jednostek systemd>/nexus-one-sync-przedsionek.service` |
| Kontrola E2E Sync | dwa profile `linux_x64_dev`: zakładka i hasło z profilu A pojawiają się w profilu B — WYNIK POZYTYWNY 2026-09-30 | `nexus-one-browser/test/e2e/sync-two-profiles.mjs`, `nexus-one-1/PROGRESS.md` (F5) |
| Fraza przy logowaniu | WebUI `chrome://nexus-signin`: `CompleteSignIn(passphrase)`, fraza ustawiana na pierwszym urządzeniu | ADR-0026, łatka `0002-nexus-signin-webui.patch` |
| Kryptografia Nigori (Chromium) | scrypt `N=8192, r=8, p=11`, 32 B wyjścia dzielone na `Kenc` 16 B i `Kmac` 16 B; AES-128-CBC z losowym IV; HMAC-SHA256 (nad IV‖szyfrogram przy `kSyncNigoriAuthenticateIV`, inaczej nad szyfrogramem); nazwa klucza `Permute[Kenc,Kmac]("nigori-key")`; metody `PBKDF2_HMAC_SHA1_1003` (stara) i `SCRYPT_8192_8_11` | `chromium/src/components/sync/model/crypto/nigori.cc:41, 148–170, 222–265`, `nigori.h:111–118`, `protocol/nigori_specifics.proto:234–256` |
| Struktura hasła w Sync | `PasswordSpecifics{encrypted=1, client_only_encrypted_data=2 (nigdy w sieci), unencrypted_metadata=3 (pusta przy pełnym szyfrowaniu), encrypted_notes_backup=5}`; `PasswordSpecificsData` z `origin`, `signon_realm`, `username_value`, `password_value`, `notes`, `password_issues` | `chromium/src/components/sync/protocol/password_specifics.proto` |
| Passkeys w Sync | `WebauthnCredentialSpecifics`: `sync_id`, `credential_id`, `rp_id`, `user_id`, `user_name`, klucz prywatny w polach `private_key`/`encrypted` | `chromium/src/components/sync/protocol/webauthn_credential_specifics.proto` |
| Passkeys synchronizowane w Chromium | tworzenie wymaga uwierzytelniacza enklawy Google `wss://enclave.ua5v.com/enclave` (przełącznik `--enclave-url`); ADR-0010 wyłącza usługi Google — bez zamiennika synchronizowane passkeys w Nexus One nie powstają | `chromium/src/device/fido/enclave/constants.cc:20–23`, `nexus-one-1/docs/adr/0010-no-google-services.md` |
| Sprawdzanie wycieków Chromium | `LeakDetectionCheckImpl` pobiera token konta Google (`signin::IdentityManager`, `AccessTokenFetcher`) — w Nexus One bezużyteczne | `chromium/src/components/password_manager/core/browser/leak_detection/leak_detection_check_impl.cc` |
| Udostępnianie haseł w Chromium | typ `PASSWORD_SHARING_INVITATION`, klucze `cross_user_sharing` w Nigori | `protocol/password_sharing_invitation_specifics.proto`, `nigori_specifics.proto` |
| Kopia profilu z frazą | format NXBK1: AES-256-GCM, scrypt z losową solą | `nexus-one-browser/nexus/browser/cloud/backup_crypto.h` (ADR-0040) |
| Passkeys i MFA logowania (Nexus Mail) | `@simplewebauthn/server` 14.0.3, `residentKey: 'required'`, `userVerification: 'required'`; TOTP (`otplib`), kody zapasowe; sekrety w bazie przez `SecretBox` AES-256-GCM z AAD | `nexus-mail/nexus-mail-accounts/src/mfa/webauthn.service.ts:92–165`, `src/mfa/totp.service.ts`, `src/mfa/backup-codes.service.ts`, `src/crypto/secret-box.ts` |
| Passkeys i MFA logowania (Nexus One) | `PasskeyModule` WebAuthn L3, TOTP, kody zapasowe; testy `passkeys.test.ts`, `passkeys-edge.test.ts`, `test/webauthn.ts` | `nexus-account/service/src/auth/passkey.service.ts`, `totp.service.ts`, `docs/architecture/integracja-nexus.md:65` |
| Passkeys i MFA w Nexus AI | **brak** — w `backend/nexus` nie ma WebAuthn ani TOTP (wyszukiwanie `mfa|totp|passkey|webauthn` puste); hasła kont Argon2 (`argon2-cffi`, `api/auth.py`) | `nexus-ai/backend/nexus/api/auth.py:25`, `nexus-ai/backend/nexus/oidc/` |
| Magazyn haseł w Nexus AI | brak modułu haseł w `frontend/src/modules` i `backend/nexus` | — |

Wniosek: Nexus Password nie ma kodu do przeniesienia 1:1, ale ma gotowy, przetestowany magazyn (serwer Sync), gotowy model szyfrowania (Nigori z frazą) i gotowego klienta z autouzupełnianiem (Nexus One). Do zbudowania: BFF, klient webowy formatu Nigori i kontraktu REST Sync (dekodowanie `specifics` według `sync.proto`), narzędzia (generator, kontrola, wycieki, import, eksport), kod odzyskiwania i kontrakt dla klientów mobilnych.

## 3. Decyzja architektoniczna: magazyn prawdy

### Warianty

| Kryterium | A. Serwer Chromium Sync jako magazyn prawdy (widok webowy jako klient Sync) | B. Własny sejf E2E (`nexus-password-api`) z synchronizacją do Chromium | C. Dwa magazyny: sejf dla webu i mobilnych, Sync dla Nexus One, scalanie u klienta |
|---|---|---|---|
| Kod istniejący | serwer, szyfrowanie, autouzupełnianie, kontrola E2E — gotowe | tylko wzorce (`SecretBox`, NXBK1) | jak A + B |
| Autouzupełnianie w Nexus One | natywne, bez łatek | wymaga łatki C++ zastępującej `PasswordStoreBackend` w Chromium albo stałego przepisywania haseł do Sync | natywne, ale dane rozjeżdżają się między magazynami |
| Wiedza zerowa | spełniona dziś (ADR-0014, ADR-0022, test na poziomie bazy) | do zbudowania | wymaga dwóch modeli kluczy |
| Konflikty i offline | silnik Chromium (wersje, `CONFLICT`) | do napisania | dwa niezależne mechanizmy plus scalanie |
| Kryptografia | Nigori: scrypt `N=2^13`, AES-128-CBC + HMAC-SHA256 — stała, narzucona przez Chromium | dowolna (Argon2id, AES-256-GCM) | obie |
| Koszt utrzymania przy aktualizacji Chromium | test zgodności `sync.proto` i wektory Nigori w CI `nexus-one` (krok „Fraza synchronizacji” w plan wykonawczy `one` (poza repozytorium)) | łatka C++ na `password_manager` przy każdym wydaniu | najwyższy |
| Klienci mobilni (`docs/architecture/ai.md`; opracowanie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”, `docs/adr/0009-mobile-and-desktop-clients.md`) | implementują Nigori i kontrakt REST `/api/one/v1/sync/*` (rozdział „Kanał dostępu do serwera Sync”) | własne API REST | oba |
| Nakład (szacunek) | 83 osobodni (plan wykonawczy `password` (poza repozytorium), rozdział „Suma nakładu”) | ok. 140–170 osobodni (sejf, API, łatka backendu haseł Chromium, migracja haseł z Sync) | powyżej B |

### Decyzja

**Wariant A.** Magazynem prawdy haseł i passkeys jest serwer Chromium Sync (repozytorium `nexus-one`, katalog `sync-server`, właściciel `docs/architecture/one.md`). Nexus Password:
- w przeglądarce działa jako klient kontraktu REST Sync (`/api/one/v1/sync/*` przez własny BFF), w którym trasy dopuszczają wyłącznie typy `NIGORI`, `PASSWORDS`, `WEBAUTHN_CREDENTIAL` (`docs/architecture/one.md`, rozdział „Kontrakt danych haseł i passkeys dla Nexus Password”, krok „Kontrakt REST dla Nexus Password”; rozdział „Kanał dostępu do serwera Sync”), z własną biblioteką Nigori zgodną bajt w bajt z Chromium;
- nie przechowuje żadnej pozycji sejfu w swojej bazie;
- dodaje usługę `nexus-password-api` (z BFF) wyłącznie na dane niebędące sekretami lub zaszyfrowane po stronie klienta (ustawienia, koperty odzyskiwania, liczniki kontroli, skrót nazwy bieżącego klucza) oraz usługę zakresów skrótów do sprawdzania wycieków.

Uzasadnienie:
1. Wymaganie wiedzy zerowej jest już spełnione i egzekwowane przez serwer (`SENSITIVE_TYPES`, odrzucenie commitów bez `encrypted`, zakaz powrotu do Keystore) — wariant B buduje to drugi raz.
2. Nexus One ma natywne autouzupełnianie i silnik konfliktów Chromium; wariant B wymaga utrzymywania łatki na `components/password_manager` przy każdym wydaniu Chromium (dziś zero łatek w tym obszarze — ADR-0001 model nakładki).
3. Jeden magazyn usuwa problem dwóch prawd (wariant C) i migracji haseł z Sync do sejfu.
4. Słabości A (stały KDF, AES-CBC) mają środki zaradcze bez zmiany formatu (rozdział „Znane słabości wariantu A i środki zaradcze”) i są zgłoszone do zewnętrznego audytu (krok „Model zagrożeń, przygotowanie i obsługa zewnętrznego audytu kryptograficznego”).

Odrzucone:
- **B** — dwukrotny nakład, łatka C++ w najbardziej wrażliwym module przeglądarki, migracja istniejących haseł z Sync, druga implementacja konfliktów. Lepsza kryptografia nie równoważy ryzyka rozjazdu z przeglądarką, która jest głównym miejscem użycia haseł.
- **C** — dwie prawdy, scalanie u klienta bez wiedzy serwera o treści, niejednoznaczne usuwanie.

Warunek ponownej oceny: jeśli zewnętrzny audyt (krok „Model zagrożeń, przygotowanie i obsługa zewnętrznego audytu kryptograficznego”) uzna Nigori za niewystarczający albo przyszłe wydanie Chromium usunie `CUSTOM_PASSPHRASE`, zakłada się ADR o przejściu na wariant B z migracją wykonywaną u klienta.

### 3.1 Kanał dostępu do serwera Sync (decyzja wspólna z `docs/architecture/one.md`: „Nexus Password korzysta z kontraktu REST”)

| Kryterium | R. Kontrakt REST `/api/one/v1/sync/{keys,credentials,credentials:commit,status}` wołany przez BFF (**przyjęty**) | P. Natywny protokół Sync (`/v1/sync/command`) z odbiorcą `nexus-password` (odrzucony) |
|---|---|---|
| Wiedza zerowa | zachowana — trasy przyjmują i zwracają `specifics` bajt w bajt; BFF przekazuje je bez odszyfrowania; `SENSITIVE_TYPES` i test „tylko szyfrogramy w bazie” dla obu kanałów (wymaganie „`SENSITIVE_TYPES` dla obu kanałów”) | zachowana |
| Najmniejsze uprawnienia | typy ograniczone samą trasą — inne typy nieosiągalne konstrukcyjnie; token z samym `nexus.password.*` ma dostęp wyłącznie do tras `/sync/*` (wymagania „odbiorca i zakresy” oraz „odczyt 200, zapis 403”) | filtr typów w rdzeniu protokołu |
| Ścieżki zapisu i konflikty | trasy wywołują `SyncService.commitForTypes`, która pod tą samą blokadą konta wywołuje `commitEntity` — jedna semantyka konfliktu (409 `konflikt` = `CONFLICT` protokołu) | jedna ścieżka |
| Zgodność z rozstrzygnięciami wiążącymi | prefiks `/api/one/v1/`, jeden odbiorca `nexus-one`, `problem+json`, kursor | protokół binarny poza konwencją; odbiorca `nexus-password` przyjmowany przez serwer innego składnika |
| Token w przeglądarce | brak — tokeny w sesji serwerowej BFF, przeglądarka ma ciasteczko `__Host-`; trasy `nexus-one` bez CORS (wymaganie „brak CORS”) | token `nexus-password` w pamięci karty, CORS na serwerze Sync |
| Złożoność klienta webowego i mobilnego | JSON + dekodowanie samych `specifics` (Nigori i definicje z `sync.proto`) | pełny `ClientToServerMessage`, znaczniki postępu, `store_birthday` |

**Decyzja: wariant R** (`docs/architecture/one.md`, decyzja „Nexus Password korzysta z kontraktu REST”, krok „Kontrakt REST dla Nexus Password”). Przeglądarka woła trasy pośrednie BFF `/api/password/v1/sync/*` (rozdział „Dostęp do magazynu prawdy: BFF Nexus Password i kontrakt REST `nexus-one` (właściciel `docs/architecture/one.md`)”), BFF — trasy `GET`/`PUT /api/one/v1/sync/keys`, `GET /api/one/v1/sync/credentials`, `POST /api/one/v1/sync/credentials:commit`, `GET /api/one/v1/sync/status` tokenem `aud=nexus-one` z zakresami `nexus.password.write` / `nexus.password.read`. Klienci natywni (`docs/architecture/ai.md`; opracowanie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”, `docs/adr/0009-mobile-and-desktop-clients.md`) wołają te same trasy własnym tokenem. Wymagania Nexus Password wobec `nexus-one` są przypisane do kroków planu plan wykonawczy `one` (poza repozytorium) w tabeli w `docs/architecture/one.md`, rozdział „Kontrakt danych haseł i passkeys dla Nexus Password”, i przyjęte w całości.

## 4. Repozytorium `nexus-password` i moduły

```
nexus-password/
├── extensions/premium.json        deklaracja punktów rozszerzeń Premium (format z `docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”)
├── apps/
│   ├── web/                     aplikacja webowa (React 19, TypeScript, Vite) osadzona w powłoce Nexus Home
│   │   ├── src/vault/           odblokowanie frazą, wykaz, szczegóły, edycja, notatki
│   │   ├── src/generator/       generator haseł i fraz
│   │   ├── src/checkup/         kontrola: słabe, powtórzone, stare, wycieki
│   │   ├── src/transfer/        import i eksport
│   │   ├── src/passkeys/        wykaz i usuwanie passkeys
│   │   ├── src/recovery/        kod odzyskiwania, zmiana frazy, wykrycie zmiany klucza
│   │   └── src/premium/         kotwice `ExtensionSlot` z `@nexus/design-shell` (krok „`@nexus/design-shell`” w plan wykonawczy `design` (poza repozytorium)) dla punktów z deklaracji
│   ├── api/                     `nexus-password-api`: NestJS + Fastify + Drizzle (PostgreSQL); szkielet usługi z `docs/adr/0004-shared-data-and-sync.md`
│   │   ├── src/bff/             `@nexus/bff`: logowanie OIDC, sesja `__Host-`, CSRF, proxy `/api/password/v1/sync/*` → `/api/one/v1/sync/*`, kontekst powłoki
│   │   ├── src/account-lifecycle/  konsument `identity.account.deleted` (grupa `password.events`), `delete_user_data`, `export_user_data`
│   │   ├── src/events/          konsument grupy `password.events`: `identity.account.deleted` (wyzwalacz usunięcia), `identity.credentials.changed`, `identity.account.export_requested`, `one.sync.reset`, `one.sync.keys_changed` (wymaganie „zdarzenia po zapisie NIGORI i resecie”)
│   │   └── src/agent-shares/    udziały dla Agenta Nexus (domeny wskazane przez użytkownika, rozdział „Punkty rozszerzeń Premium”)
│   └── breach-range/            `nexus-password-breach`: Go, zakresy skrótów SHA-1 z pliku indeksowanego
├── packages/
│   ├── nigori-crypto/           Nigori: scrypt, AES-128-CBC, HMAC-SHA256, nazwa klucza, pęk kluczy (keybag)
│   ├── sync-client/             klient tras `/api/password/v1/sync/*`: dekodowanie i kodowanie `specifics` typów `NIGORI`, `PASSWORDS`, `WEBAUTHN_CREDENTIAL`
│   ├── password-model/          mapowanie PasswordSpecificsData i WebauthnCredentialSpecifics na model aplikacji
│   ├── password-checkup/        ocena siły (zxcvbn-ts), wykrywanie powtórzeń, klient k-anonimowości
│   └── password-transfer/       parsery CSV Chrome, Bitwarden (CSV, JSON), 1Password (CSV, 1PUX); eksport
├── tests/vectors/               wektory Nigori i Sync wygenerowane z Chromium 154 (JSON), wspólne dla web, mobilnych i CI `nexus-one`
├── tests/contract/one-sync/     zestaw testów kontraktu dostępu do Sync uruchamiany w CI `nexus-one` (krok „Testy kontraktu dostępu do Sync po stronie Nexus Password”, kryterium kroku „Kontrakt REST dla Nexus Password”)
├── tests/e2e/                    Playwright: aplikacja webowa; scenariusze z Nexus One (wzorzec `sync-two-profiles.mjs`)
├── deploy/                      szablony jednostek systemd, skrypty wydań wg `nexus-ai/deploy/wydania`
└── docs/adr/                    decyzje repozytorium (pierwsza: magazyn prawdy = Sync, dostęp przez BFF i kontrakt REST `nexus-one`)
```

| Moduł | Technologia | Uzasadnienie z istniejącego kodu |
|---|---|---|
| `apps/web` | React 19, TypeScript, Vite | ten sam stos co `nexus-ai/frontend` (React ^19.3.0) i `nexus-mail/apps/web` (React 19.3.0); komponenty z `nexus-design` |
| `packages/sync-client` | TypeScript, `fetch`, protobufjs; definicje `PasswordSpecifics`, `WebauthnCredentialSpecifics`, `NigoriSpecifics`, `EncryptedData` z przypiętego `sync.proto` | `nexus-account/service/src/sync/protocol.ts` używa protobufjs (^8.8.0) i tych samych definicji (ADR-0022) |
| `apps/api` (BFF) | `@nexus/bff` (krok „Publikacja `@nexus/bff`” w plan wykonawczy `mail` (poza repozytorium)): OIDC z PKCE, sesja serwerowa, CSRF, CSP | ta sama biblioteka co BFF Mail, Calendar i Contacts |
| `packages/nigori-crypto` | WebCrypto (AES-CBC, HMAC-SHA256, AES-GCM, HKDF) + scrypt z biblioteki `@noble/hashes` | WebCrypto nie ma scrypt; wersję i obecność argon2id/scrypt w `@noble/hashes` potwierdzić w kroku „`packages/nigori-crypto` i `test-vectors/nigori.json`” |
| `packages/password-checkup` | `@zxcvbn-ts/core` + słownik polski | ocena siły bez AI, lokalnie |
| `apps/api` | NestJS 12 + Fastify 5 + Drizzle + `jose`; `@nexus/events`, `@nexus/app-contract` (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Pakiet kontraktu”) | ten sam stos co serwer Sync (`nexus-account/service/package.json`) — wspólne wzorce strażnika JWKS i `problem+json` (`src/common/problem.ts`) |
| `apps/breach-range` | Go | jedyna usługa z dużym plikiem danych odczytywanym przez `mmap` i wyszukiwanie binarne; Go już w `nexus-one/nexus-infra/update-server` |

## 5. Interfejsy

### 5.1 Dostęp do magazynu prawdy: BFF Nexus Password i kontrakt REST `nexus-one` (właściciel `docs/architecture/one.md`)

Aplikacja webowa woła trasy pośrednie BFF `/api/password/v1/sync/*` na własnym źródle (ciasteczko sesji `__Host-nexus_password_session`, nagłówek `X-Nexus-Request` i kontrola `Origin` (`docs/architecture/overview.md`, rozdział „Bezpieczeństwo i RODO”)). BFF przekazuje treść żądania i odpowiedzi bez zmian do `/api/one/v1/sync/*` tokenem `aud=nexus-one` z sesji serwerowej, z nagłówkami `If-Match`, `Idempotency-Key` i `X-Request-Id`; błędy `problem+json` wracają bez zmian. BFF nie ma klucza sejfu, nie zapisuje `specifics` i nie umieszcza treści żądań w dziennikach. Klienci natywni wołają `nexus-one` bezpośrednio własnym tokenem (rozdział „Autouzupełnianie”). Trasy `nexus-one` kończą w `SyncService.commitEntity` pod tą samą blokadą konta co protokół przeglądarki, więc reguły E2E (`SENSITIVE_TYPES`, zakaz zejścia z `CUSTOM_PASSPHRASE`) i semantyka konfliktów są wspólne.

| Operacja | Trasa BFF — trasa `nexus-one` | Użycie w Nexus Password | Zakres tokenu `nexus-one` | Zachowanie serwera | Krok |
|---|---|---|---|---|---|
| odczyt pęku kluczy | `GET /api/password/v1/sync/keys` — `GET /api/one/v1/sync/keys` | pobranie węzła `NIGORI` (`passphrase_type`, `keybag`, `kdf_method`, `kdf_salt`) przy odblokowaniu | `nexus.password.write`, `nexus.password.read` | 409 `konflikt` z `conflict=passphrase_required`, gdy konto nie ma `CUSTOM_PASSPHRASE` | „Kontrakt REST dla Nexus Password” |
| odczyt pozycji | `GET /api/password/v1/sync/credentials` — `GET /api/one/v1/sync/credentials?type=passwords\|passkeys&since=<version>&cursor=&limit=` | pobranie encji przy odblokowaniu, przy powrocie do karty i co 60 s przy odblokowanym sejfie (brak powiadomień push, ADR-0041) | jak wyżej | `limit` ≤ 200, kursor podpisany; inny `type` — 422 `walidacja` | „Kontrakt REST dla Nexus Password” |
| zapis pozycji | `POST /api/password/v1/sync/credentials:commit` — `POST /api/one/v1/sync/credentials:commit` | zapis, edycja, usunięcie (`deleted=true`), zapis `password_issues` po kontroli; ≤ 100 encji, zapis atomowy | `nexus.password.write` | 409 `konflikt` z `conflicts[]` bez zapisu żadnej encji — scalanie u klienta (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Reguły offline i konfliktów”); 422 `walidacja` (`ciphertext_required`, `type_not_allowed`); `nexus.password.read` — 403 | „Kontrakt REST dla Nexus Password” |
| zmiana pęku kluczy | `PUT /api/password/v1/sync/keys` — `PUT /api/one/v1/sync/keys` z `If-Match` | ustawienie frazy na koncie bez frazy, zmiana frazy, odzyskanie kodem (rozdział „Zmiana frazy i odzyskiwanie dostępu”); nowy `keybag` zawiera wszystkie poprzednie klucze | `nexus.password.write` + `acr=urn:nexus:acr:mfa`, `auth_time` ≤ 300 s (wymaganie „`PUT /sync/keys` ze świeżym MFA”) | 412 `warunek-niespelniony` przy niezgodnej wersji; 422 `walidacja` (`kdf_not_allowed`, `passphrase_downgrade`); 401 `wymagane-logowanie` z `fresh_mfa_required`; publikacja `one.sync.keys_changed` | „Kontrakt REST dla Nexus Password” |
| stan | `GET /api/password/v1/sync/status` — `GET /api/one/v1/sync/status` | ekran stanu sejfu (liczby encji, `passphrase_type`, data ostatniego zapisu) | `nexus.password.read` i zakresy zapisu | — | „API `/api/one/v1`” |
| reset | brak trasy BFF | reset wyłącznie z Nexus One albo z Nexus Home (`POST /api/one/v1/sync/reset`, `nexus.one.write`, świeże MFA) | — | 403 `brak-uprawnien` dla tokenu z samym `nexus.password*` (wymaganie „reset ze świeżym MFA”) | „API `/api/one/v1`” |

Świeże uwierzytelnienie: 401 z `fresh_mfa_required` od `nexus-one` BFF zamienia na 401 `wymagane-logowanie` z `reason=mfa`, `max_age=300` i `login_url` = `/api/password/v1/auth/login?max_age=300&acr_values=urn:nexus:acr:mfa&return_to=<widok>` (`docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”); po powrocie sesja ma nowy token i klient ponawia żądanie z tym samym `Idempotency-Key`.

Stany szczególne obsługiwane przez `packages/sync-client`:

| Stan | Rozpoznanie | Reakcja klienta |
|---|---|---|
| reset Sync na innym urządzeniu | 409 `conflict=passphrase_required` z `GET /sync/keys` albo puste `credentials` po `one.sync.reset` | usunięcie odszyfrowanych pozycji z pamięci, ponowne pobranie od zera; brak węzła z frazą — widok „Ustaw frazę synchronizacji”; koperty odzyskiwania unieważnia serwer po `one.sync.reset` |
| konflikt zapisu | 409 `konflikt` z bieżącą encją | porównanie pól po odszyfrowaniu; zmiana różnych pól — scalenie automatyczne; ta sama właściwość — okno wyboru „Zachowaj moją” / „Weź z serwera” |
| konto usunięte | 401 `konto-nieaktywne` (wpis `sync_account_tombstones`, `docs/architecture/one.md` 3.1) | wylogowanie i komunikat „Konto zostało usunięte” |
| serwer Sync niedostępny | 503 `usluga-niedostepna` z BFF | komunikat „Synchronizacja jest chwilowo niedostępna. Spróbuj ponownie za chwilę.”; odszyfrowane pozycje zostają w pamięci karty do blokady |
| token bez zakresu zapisu | 403 przy `credentials:commit` i `PUT /sync/keys` | widok tylko do odczytu (klienci z `nexus.password.read`) |

Wymagania wobec `docs/architecture/one.md` — rozdział „Wymagania wobec `docs/architecture/one.md` (kontrakt dostępu do Sync)”.

### 5.2 API REST `/api/password/v1/` (`nexus-password-api`)

Zasada: API nie przyjmuje i nie zwraca żadnej jawnej treści sejfu (hasło, nazwa użytkownika, adres serwisu, notatka, klucz passkey, fraza, kod odzyskiwania). Wszystkie pola sekretne są szyfrogramami wytworzonymi u klienta. Przeglądarka uwierzytelnia się sesją BFF (ciasteczko `__Host-nexus_password_session`); BFF sprawdza token `aud=nexus-password` z sesji (obowiązek uwierzytelnienia tokenem `aud`, `docs/adr/0004-shared-data-and-sync.md`); kolumna „Zakres” podaje zakres tego tokenu. Prefiks `/api/password/v1/` (rozstrzygnięcie 6).

| Metoda | Trasa | Opis | Zakres |
|---|---|---|---|
| GET | `/api/password/v1/auth/login`, `/api/password/v1/auth/callback` | logowanie OIDC klienta `nexus-password-web` (kod + PKCE); parametry `max_age`, `acr_values`, `return_to` dla świeżego uwierzytelnienia | — |
| POST | `/api/password/v1/auth/logout` | wylogowanie, usunięcie sesji serwerowej | sesja |
| GET | `/api/password/v1/me` | `sub`, nazwa, `auth_time`, `amr` z bieżącego tokenu (do decyzji o ponownym uwierzytelnieniu) | sesja |
| GET | `/api/password/v1/shell/context` | kontekst powłoki z `GET /api/home/v1/internal/accounts/{sub}/shell-context` (załącznik „Rejestr aplikacji” w `docs/architecture/overview.md`) | sesja |
| PATCH | `/api/password/v1/shell/preferences` | zmiana preferencji powłoki przekazywana do Nexus Home (załącznik „Rejestr aplikacji” w `docs/architecture/overview.md`) | sesja |
| GET | `/api/password/v1/shell/suggest`, `/api/password/v1/shell/avatar` | podpowiedzi pola wyszukiwania powłoki (przez `GET /api/search/v1/internal/accounts/{sub}/suggest`, `nexus.search.internal`) i awatar konta (`docs/adr/0008-design-system-and-navigation.md`, rozdział „Powłoka Nexus Home — kontrakt”) | sesja |
| GET, PUT, POST | `/api/password/v1/sync/keys`, `/sync/credentials`, `/sync/credentials:commit`, `/sync/status` | proxy do `/api/one/v1/sync/*` (rozdział „Dostęp do magazynu prawdy: BFF Nexus Password i kontrakt REST `nexus-one` (właściciel `docs/architecture/one.md`)”) | token `nexus-one` z sesji |
| GET | `/api/password/v1/settings` | ustawienia: sprawdzanie wycieków włączone, domyślne parametry generatora, czas blokady | `nexus.password.read` |
| PUT | `/api/password/v1/settings` | zapis ustawień (`If-Match`) | `nexus.password.write` |
| GET | `/api/password/v1/recovery-envelopes` | metadane kopert (id, `key_name_hash`, `state`, `created_at`, `revoked_at`) | `nexus.password.read` |
| GET | `/api/password/v1/recovery-envelopes/{id}` | koperta (szyfrogram) — po świeżym uwierzytelnieniu z MFA (`auth_time` ≤ 300 s, `amr` z drugim składnikiem; inaczej 401 z `WWW-Authenticate: Bearer error="insufficient_user_authentication", max_age=300` — RFC 9470) | `nexus.password.write` |
| POST | `/api/password/v1/recovery-envelopes` | zapis nowej koperty (szyfrogram + parametry); poprzednia oznaczana `revoked` (`replaced`) | `nexus.password.write` |
| DELETE | `/api/password/v1/recovery-envelopes/{id}` | unieważnienie koperty | `nexus.password.write` |
| POST | `/api/password/v1/vault-events` | zgłoszenie klienta o ustawieniu lub zmianie frazy wykonanej przez niego albo wykrytej przy odblokowaniu: `{"kind":"passphrase_set"\|"passphrase_changed","key_name_hash","key_version","client_kind","kdf_method"}`; idempotentne po `key_name_hash` (tabela `vault_key_state`); skutek: koperta `stale`, zdarzenie `password.vault.*` — uzupełnia `one.sync.keys_changed` (rozdział „Zmiana frazy i odzyskiwanie dostępu”) | `nexus.password.write` |
| POST | `/api/password/v1/checkup-snapshots` | zapis liczników ostatniej kontroli (bez adresów i nazw) | `nexus.password.write` |
| GET | `/api/password/v1/checkup-snapshots/latest` | ostatnie liczniki | `nexus.password.read` |
| GET | `/api/password/v1/breach/range/{prefix}` | k-anonimowość: `prefix` = 5 znaków szesnastkowych SHA-1; odpowiedź: sufiksy (35 znaków) z liczbą wystąpień, wypełniona do stałej liczby wierszy | `nexus.password.read` |
| POST | `/api/password/v1/transfer-log` | wpis o imporcie lub eksporcie: format, liczba pozycji (do zdarzenia i powiadomienia bezpieczeństwa) | `nexus.password.write` |
| POST | `/api/password/v1/premium-extension-events` | zdarzenie lejka (załącznik „Punkty rozszerzeń Premium” w `docs/architecture/overview.md`): `{extension_id, kind: "viewed"\|"activated", surface, session_id}` — `password.premium_extension.viewed` / `.activated` w `event_outbox`; `extension_id` spoza `extensions/premium.json` — 422 `walidacja` | `nexus.password.write` |
| POST | `/api/password/v1/agent-shares` | utworzenie udziału dla Agenta Nexus po oknie zgody: `{"extension_id":"password.audit.change_plan","domains":[…],"categories":{…}}`, ważność 24 h (rozdział „Punkty rozszerzeń Premium”); konto bez Premium — 402 `wymagany-premium` | `nexus.password.write` |
| GET | `/api/password/v1/agent-shares/{id}` | odczyt udziału przez usługę Premium tokenem z wymiany (krok „Wymiana tokenu RFC 8693” w plan wykonawczy `identity` (poza repozytorium), `act.sub` usługi `nexus-agent`): domeny wskazane przez użytkownika, kody kategorii; nigdy nazwy użytkowników, hasła, notatki | `nexus.password.agent_shares` (wyłącznie) |
| DELETE | `/api/password/v1/agent-shares/{id}` | cofnięcie udziału przed upływem 24 h | `nexus.password.write` |

Trasy wewnętrzne (tylko `127.0.0.1`, nigdy w Caddy; `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Kontrakt gotowości i kontrole `doctor`”, rozstrzygnięcie „Kontrola stanu i metryki”):

| Port | Trasa | Uwierzytelnienie | Opis |
|---|---|---|---|
| 9330 | `GET /health/live` | brak | `200 {"status":"ok"}`; jednostka systemd czeka na 200 w `ExecStartPost` |
| 9330 | `GET /health/ready?rodzaj=lekka\|ciezka` | brak | kształt `docs/architecture/platform.md` część E 6.3 (`skladnik: "password"`, `kontrole[]`); kontrole: `baza` (PostgreSQL), `szyna` (Valkey szyny), `jwks` (wiek pamięci JWKS), `opoznienie-konsumentow` (`nexus_events_lag_seconds{group="password.events"}` > 300 s — ostrzeżenie, > 1800 s — `ok=false`), `wiek-outboksu` (> 30 min — `ok=false`), `martwe-zdarzenia` (wpisy w `nexus:events:dead:password.events` > 0 — ostrzeżenie), `indeks-wyciekow` (`nexus-password-breach` `ready` = 200); tylko w `ciezka`: `serwer-sync` (osiągalność `sync-server` `/health/live` — **ostrzeżenie**, nie `ok=false`: bez Sync działają trasy niezwiązane z sejfem, a trasy `/sync/*` zwracają 503 `usluga-niedostepna`) |
| 9332 | `GET /health/live`, `GET /health/ready` | brak | `nexus-password-breach`; `ready` = 200 po weryfikacji SHA-256 indeksu z `manifest.json` |
| 9331 | `GET /metrics` | brak | Prometheus (`docs/adr/0004-shared-data-and-sync.md`, obowiązek metryk): `http_requests_total{route,method,status}`, `http_request_duration_seconds`, metryki szyny; bez prefiksów SHA-1 i `sub` w etykietach |

Konwencje według `docs/architecture/overview.md`, rozdział „Reguła „Free bez AI””, i załącznik „Kontrakty wspólne — treść pełna”, oraz `docs/adr/0004-shared-data-and-sync.md`, rozdział „Wymagania dla usług Premium jako dostawców działań”: błędy z katalogu `nexus-platform/contracts/problemy.json` (S3), kursor `{items, next_cursor}` podpisany HMAC, UUIDv7, znaczniki RFC 3339 UTC z `Z`. Ograniczenie częstości: `breach/range` 60 zapytań/min na `sub`, koperty 10/h na `sub`, `agent-shares` 20/dobę na `sub`, `vault-events` 30/h na `sub`.

### 5.3 Zdarzenia (szyna `docs/adr/0004-shared-data-and-sync.md`)

Koperta (rozstrzygnięcie 1, schemat `nexus-platform/contracts/zdarzenia/envelope.schema.json`): `id` (UUIDv7), `type`, `data_version`, `source` = `nexus-password/api`, `subject` (`sub` konta), `time`, `request_id`, opcjonalnie `data.object_id` i `traceparent`. Strumień nadawcy: `nexus:events:password`. Publikacja wyłącznie przez `event_outbox` (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Publikacja: `event_outbox`”, decyzja 19) w tej samej transakcji co zmiana danych, przekaźnik `OutboxRelay` z `@nexus/events` (krok „`events-ts`” w `docs/adr/0004-shared-data-and-sync.md`). Użytkownik ACL Valkey szyny: `nexus-password` z `XADD` do `nexus:events:password` i odczytem `nexus:events:identity`, `nexus:events:one` w grupie `password.events`.

Zasada treści: `data` nie zawiera adresów serwisów, domen, nazw użytkowników, haseł, notatek, `rp_id`, fraz, kodów odzyskiwania, prefiksów SHA-1 ani identyfikatorów pozycji sejfu. Kontrola maszynowa: lista `contracts/zdarzenia/forbidden-fields.json` (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Koperta (wiążąca)”) i `nexus-contract check-events` (krok „`nexus-contract check-events` w kontroli jakości nadawcy i konsumenta” w `docs/adr/0004-shared-data-and-sync.md`) oraz własny test schematów z listą dodatkową (`url`, `origin`, `domain`, `username`, `note`, `passphrase`, `recovery_code`, `sha1_prefix`, `rp_id`, `item_id`) w kroku „apps/api (nexus-password-api)”.

Publikowane — wpisy do `nexus-platform/contracts/zdarzenia/registry.json` (schemat `docs/adr/0004-shared-data-and-sync.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”; PR do pakietu kontraktu w kroku „Wpięcie kontraktu docs/adr/0004-shared-data-and-sync.md”):

| `type` | `data.object_id` (`object_id_required`) | `data` (pola) | `consumers` | `status` | `defined_in` |
|---|---|---|---|---|---|
| `password.vault.passphrase_set` | — (false) | `client_kind` (`browser`, `password_web`, `mobile`), `kdf_method` (`scrypt_8192_8_11`) | `home.notifier` | active | `docs/architecture/password.md` 5.3 |
| `password.vault.passphrase_changed` | — (false) | `key_version` (liczba kluczy w pęku; `null`, gdy zmianę zgłosiło `one.sync.keys_changed` — serwer Sync nie zna zawartości pęku), `client_kind`, `kdf_method` | `home.notifier` | active | `docs/architecture/password.md` 5.3 |
| `password.recovery.envelope_created` | `envelope_id` (true) | `replaced_envelope_id` (uuid albo `null`) | `home.notifier` | active | `docs/architecture/password.md` 5.3 |
| `password.recovery.envelope_used` | `envelope_id` (true) | `used_at` | `home.notifier` | active | `docs/architecture/password.md` 5.3 |
| `password.recovery.envelope_invalidated` | `envelope_id` (true) | `reason` (`sync_cleared`, `keys_changed`, `replaced`, `user_revoked`) | `home.notifier` | active | `docs/architecture/password.md` 5.3 |
| `password.import.completed` | `transfer_id` (true) | `source_format` (`chrome_csv`, `bitwarden_csv`, `bitwarden_json`, `onepassword_csv`, `onepassword_1pux`), `item_count`, `skipped_count` | `home.notifier` | active | `docs/architecture/password.md` 5.3 |
| `password.export.completed` | `transfer_id` (true) | `format` (`chrome_csv`, `nexus_encrypted`), `item_count` | `home.notifier` | active | `docs/architecture/password.md` 5.3 |
| `password.checkup.completed` | `snapshot_id` (true) | `total`, `weak`, `reused`, `breached`, `older_than_365d` (int) | `home.notifier` (reguła: powiadomienie tylko przy `breached > 0`) | active | `docs/architecture/password.md` 5.3 |
| `password.premium_extension.viewed` / `.activated` | — (false) | `extension_id`, `kind`, `surface`, `session_id` | `billing.funnel` | active | `docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium” |

Przykład wpisu rejestru:

```json
{
  "type": "password.recovery.envelope_used",
  "owner": "password",
  "source": "nexus-password/api",
  "data_version": 1,
  "data_schema": "contracts/zdarzenia/password.recovery.envelope_used.v1.json",
  "object_id_required": true,
  "consumers": ["home.notifier"],
  "status": "active",
  "defined_in": "`docs/architecture/password.md` 5.3"
}
```

Konsumowane (grupa `password.events`, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Strumienie i grupy konsumentów”; idempotencja przez `processed_events`, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Konsumpcja i idempotencja”):

| Zdarzenie | Strumień | Reakcja |
|---|---|---|
| `identity.account.deleted` | `nexus:events:identity` | `delete_user_data(subject)` idempotentnie po `deletion_id`; potwierdzenie `receipts` (tabela niżej) |
| `identity.credentials.changed` | `nexus:events:identity` | cofnięcie aktywnych `agent_shares` konta (`revoked_at`, powód `credentials_changed`); sejf bez zmian (hasło konta Nexus Home nie jest kluczem sejfu) |
| `identity.account.export_requested` | `nexus:events:identity` | `export_user_data(subject, writer)`: część `password` (rozdział „Część eksportu konta”) — `PUT /api/identity/v1/internal/exports/{id}/parts/password` (`Content-Type: application/zip`, `Repr-Digest: sha-256=:<base64>:`, token usługi `nexus-password-service`); 201 przy przyjęciu, 200 przy powtórzeniu z tym samym skrótem |
| `one.sync.reset` | `nexus:events:one` (`docs/architecture/one.md` 3.4) | wszystkie aktywne i nieaktualne koperty — `revoked`, `revoke_reason = sync_cleared`; `vault_key_state` usunięty; `password.recovery.envelope_invalidated` dla każdej koperty |
| `one.sync.keys_changed` (wymaganie „zdarzenia po zapisie NIGORI i resecie”) | `nexus:events:one` | `data.key_name_hash` ≠ `vault_key_state.key_name_hash` — aktualizacja `vault_key_state` (źródło `one_event`), koperta aktywna — `stale` i `password.recovery.envelope_invalidated` (`keys_changed`); publikacja `password.vault.passphrase_set` (gdy wcześniej brak klucza) albo `password.vault.passphrase_changed`; ten sam `key_name_hash` zgłoszony wcześniej przez `vault-events` — brak drugiego zdarzenia |

Usuwanie danych konta — konsument `identity.account.deleted` (rozstrzygnięcie 4):

| Element | Realizacja w `nexus-password-api` |
|---|---|
| wyzwalacz | zdarzenie `identity.account.deleted` w grupie `password.events` (strumień `nexus:events:identity`, `docs/architecture/overview.md`, załącznik „Usunięcie konta i eksport danych”) |
| skutek | w jednej transakcji: usunięcie wierszy `subject` ze wszystkich tabel schematu `password` (rozdział „Baza `nexus-password-api` (PostgreSQL, schemat `password`)”) i wpis w `account_deletions(deletion_id PK, subject_hash, counts jsonb, completed_at)` (wiersz bez `sub`, tylko SHA-256 do sprawdzenia idempotencji); potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/password` z `{"deletion_id", "result": "deleted"}` (czas typowy < 1 s — dane to kilobajty); niedostępna baza — brak `XACK`, zdarzenie wraca do grupy; konto nieznane — to samo potwierdzenie `result=deleted` |
| po usunięciu | każde żądanie z tokenem tego `sub` — 401 `konto-nieaktywne`; dane sejfu (encje Sync) usuwa `nexus-one` jako osobny odbiorca (`nexus-one` w `deletion_components`, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Co usuwa każdy odbiorca”) |


Nie konsumowane: `one.device.registered` (nie dotyczy sejfu), `billing.entitlements.changed` (plan czytany z oświadczeń tokenu `nexus_plan`, `nexus_active`).

#### 5.3.1 Rodzaje powiadomień `password.*` (katalog `docs/adr/0007-notifications.md` tabela 3.4, krok „Pełny katalog źródeł” w `docs/adr/0007-notifications.md`; grupa `home.notifier`)

| Zdarzenie | Odbiorca | Rodzaj powiadomienia | Priorytet | Kanały domyślne | `group_key` | Tekst (szablon, bez treści sejfu) |
|---|---|---|---|---|---|---|
| `password.recovery.envelope_used` | `subject` | `security.password_recovery_used` | **urgent** (omija ciche godziny) | w aplikacji, push, e-mail (niewyłączalny) | `security:password` | „Użyto kodu odzyskiwania Nexus Password. Jeśli to nie Ty, zmień hasło konta i frazę synchronizacji.” |
| `password.vault.passphrase_set` | `subject` | `security.password_passphrase_set` | urgent | w aplikacji, e-mail (niewyłączalny) | `security:password` | „Ustawiono frazę synchronizacji haseł.” |
| `password.vault.passphrase_changed` | `subject` | `security.password_passphrase_changed` | urgent | w aplikacji, e-mail (niewyłączalny) | `security:password` | „Zmieniono frazę synchronizacji haseł. Na pozostałych urządzeniach podaj nową frazę.” |
| `password.export.completed` | `subject` | `security.password_exported` | high | w aplikacji, e-mail (niewyłączalny) | `security:password` | „Wyeksportowano {item_count} haseł ({format}). Usuń plik po imporcie.” |
| `password.checkup.completed` (tylko `breached > 0`) | `subject` | `password.breached_found` | high | w aplikacji, push | `password:checkup` | „{breached} haseł występuje w znanych wyciekach. Zmień je w Nexus Password.” |
| `password.recovery.envelope_invalidated` | `subject` | `password.recovery_invalidated` | normal | w aplikacji, e-mail | `password:recovery` | „Kod odzyskiwania Nexus Password przestał działać. Utwórz nowy.” |
| `password.recovery.envelope_created` | `subject` | `password.recovery_created` | normal | w aplikacji | `password:recovery` | „Utworzono nowy kod odzyskiwania.” |
| `password.import.completed` | `subject` | `password.import_completed` | normal | w aplikacji | `password:transfer` | „Zaimportowano {item_count} haseł, pominięto {skipped_count}.” |

Odnośnik powiadomienia: `https://password.danaco-nexus.pl/checkup` albo `https://password.danaco-nexus.pl/recovery` (trasy aplikacji); bez parametrów identyfikujących pozycje.

### 5.4 Zakresy OIDC i odbiorcy

| Zakres | Odbiorca (`aud`) | Klient | Uprawnia do |
|---|---|---|---|
| `nexus.password.write` | `nexus-password` (`/api/password/v1/`) i `nexus-one` (trasy `/api/one/v1/sync/*`, `docs/architecture/one.md` 3.2) — dwa tokeny uzyskiwane parametrem `resource` | `nexus-password-web` (`docs/architecture/identity.md` A.4.5: poufny BFF, kod + PKCE, refresh token w sesji serwerowej, `max_age=600` przy odblokowaniu, `max_age=300` i `acr_values` z MFA przed zmianą frazy i odczytem koperty), klienci natywni (`docs/architecture/ai.md`; opracowanie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”, `docs/adr/0009-mobile-and-desktop-clients.md`) | odczyt i zapis haseł, passkeys i pęku kluczy przez kontrakt REST `nexus-one`; API Nexus Password |
| `nexus.password.read` | `nexus-password`, `nexus-one` | usługa autouzupełniania w aplikacjach mobilnych (kroki „`nexus-mobile`” w `docs/adr/0009-mobile-and-desktop-clients.md`: Android i iOS) | `GET /api/one/v1/sync/{keys,credentials,status}`; odczytowe trasy API, `breach/range` |
| `nexus.password.agent_shares` | `nexus-password` | token z wymiany (krok „Wymiana tokenu RFC 8693” w plan wykonawczy `identity` (poza repozytorium)) wydawany usłudze `nexus-agent` wyłącznie dla konta Premium, `act.sub` = usługa | wyłącznie `GET /api/password/v1/agent-shares/{id}` |
| `nexus.password.internal` | `nexus-password` | klienci usługowi wołający trasy wewnętrzne Nexus Password (dziś żaden; usunięcie konta przychodzi zdarzeniem) | `/api/password/v1/internal/*` |

Agent Nexus nigdy nie dostaje `nexus.password.write` ani `nexus.password.read` (`docs/architecture/billing.md`, część „Model uprawnień Free/Premium”; reguła wymiany tokenu — krok „Wymiana tokenu RFC 8693” w plan wykonawczy `identity` (poza repozytorium)).

Wymagania do `docs/architecture/identity.md` (krok „Rejestr klientów i serwerów zasobów w bazie” w plan wykonawczy `identity` (poza repozytorium), rejestr `clients.json`/`resources.json`): klient poufny `nexus-password-web` z serwerami zasobów `nexus-password` i `nexus-one` (parametr `resource`, RFC 8707); klient usługi `nexus-password-service` z zakresem `nexus.home.internal` (kontekst powłoki); serwer zasobów `nexus-password` z zakresami `nexus.password.write`, `nexus.password.read`, `nexus.password.agent_shares`, `nexus.password.internal`; serwer zasobów `nexus-one` przyjmuje zakresy `nexus.password.write`, `nexus.password.read` wyłącznie na trasach `/api/one/v1/sync/*` (`docs/architecture/one.md`, rozdział „Kontrakt danych haseł i passkeys dla Nexus Password”); oświadczenia `auth_time` i `amr` (RFC 8176) w access tokenie (krok „MFA” w plan wykonawczy `identity` (poza repozytorium)). Dopisanie do `ZAKRESY` i mapy odbiorców w obecnym `nexus-ai/backend/nexus/oidc/klienci.py` przechodzi do `nexus-identity`.

## 6. Model danych

### 6.1 Magazyn prawdy (serwer Sync, właściciel `docs/architecture/one.md` — bez zmian schematu)

| Tabela | Klucz | Co zawiera dla Nexus Password |
|---|---|---|
| `sync_accounts` | `user_id` (= `sub` Nexus Home) | `store_birthday`, licznik wersji, szyfrowany klucz Keystore (nieużywany dla typów wrażliwych) |
| `sync_entities` | `(user_id, id)`; `id` = `<numer_pola_typu>_<id>` | `data_type_id` 45873 (hasło), 895275 (passkey), 47745 (Nigori); `specifics` jako nieprzezroczyste bajty z polem `encrypted`; `client_tag_hash`; `deleted`; `version` |
| `sync_account_tombstones` (nowa, `docs/architecture/one.md` 3.1) | `user_id` | znacznik konta usuniętego — Sync odrzuca token konta (401 `konto-nieaktywne`) zamiast zakładać konto ponownie |

### 6.2 Model pozycji po odszyfrowaniu (tylko w pamięci klienta, `packages/password-model`)

| Pole aplikacji | Źródło w `PasswordSpecificsData` |
|---|---|
| `url` | `origin` |
| `realm` | `signon_realm` |
| `username` | `username_value` |
| `password` | `password_value` |
| `notes` | `notes.note[]` (`unique_display_name`, `value`, `hide_by_default`) |
| `createdAt`, `modifiedAt`, `lastUsedAt` | `date_created`, `date_password_modified_windows_epoch_micros`, `date_last_used` |
| `issues` | `password_issues` (leaked, reused, weak, phished) — zapisywane przez aplikację webową po kontroli, żeby Nexus One pokazywał te same ostrzeżenia |

Passkey: `rp_id`, `user_name`, `user_display_name`, `creation_time`, `last_used_time_windows_epoch_micros`; klucz prywatny nigdy nie jest odczytywany przez aplikację webową.

### 6.3 Baza `nexus-password-api` (PostgreSQL, schemat `password`)

| Tabela | Klucz | Kolumny |
|---|---|---|
| `user_settings` | `user_id` (uuid, `sub`) | `breach_check_enabled bool`, `generator_defaults jsonb` (długość, klasy znaków, fraza/hasło), `lock_after_seconds int`, `updated_at` |
| `vault_key_state` | `user_id` | `key_name_hash bytea` (SHA-256 nazwy bieżącego klucza Nigori), `key_version int` (liczba kluczy w pęku), `kdf_method`, `source` (`one_event`, `client_report`), `observed_at` — do idempotencji `password.vault.*` z dwóch źródeł |
| `recovery_envelopes` | `id` (UUIDv7) | `user_id`, `key_name_hash` (SHA-256 nazwy klucza Nigori), `kdf` (`hkdf-sha256`), `kdf_salt bytea`, `aead` (`aes-256-gcm`), `nonce bytea`, `ciphertext bytea`, `format_version smallint`, `state` (`active`, `stale`, `revoked`), `revoke_reason` (`sync_cleared`, `keys_changed`, `replaced`, `user_revoked`, `used`), `created_at`, `revoked_at`; indeks częściowy unikalny `(user_id) WHERE state = 'active'` (1 aktywna koperta) |
| `checkup_snapshots` | `id` (UUIDv7) | `user_id`, `computed_at`, `total`, `weak`, `reused`, `breached`, `older_than_365d` (int), `weakness_codes jsonb` (liczniki kodów `short`, `common`, `sequence`, `reused_n`), `schema_version`; indeks `(user_id, computed_at DESC)`; przechowywane 10 ostatnich na użytkownika |
| `transfer_log` | `id` (UUIDv7) | `user_id`, `direction` (`import`/`export`), `format`, `item_count`, `skipped_count`, `created_at` |
| `agent_shares` | `id` (UUIDv7) | `user_id`, `extension_id` (`password.audit.change_plan`), `domains text[]` (≤ 50, wyłącznie domeny rejestrowalne zaznaczone przez użytkownika, walidacja PSL), `categories jsonb` (domena — kod kategorii), `created_at`, `expires_at` (+24 h), `revoked_at`, `revoke_reason` (`user`, `credentials_changed`), `read_at` |
| `event_outbox` | `id` (uuid = `envelope.id`) | DDL z `docs/adr/0004-shared-data-and-sync.md`, rozdział „Publikacja: `event_outbox`”, bez zmian: `stream`, `envelope jsonb`, `created_at`, `published_at`, `attempts`, `last_error`; indeks `event_outbox_pending` |
| `processed_events` | `(group_name, event_id)` | DDL z `docs/adr/0004-shared-data-and-sync.md`, rozdział „Konsumpcja i idempotencja”: `processed_at`; `group_name` = `password.events`; czyszczenie po 8 dniach |
| `account_deletions` | `deletion_id` | `subject_hash bytea`, `counts jsonb`, `completed_at` — bez `sub`; przechowywane 90 dni dla idempotencji ponowień koordynatora |

Wszystkie tabele z danymi konta mają `user_id` z indeksem — wymóg `delete_user_data` i testu `data-presence` (krok „Dostosowanie 10 aplikacji Free do kontraktu prywatności” w `docs/adr/0013-security-and-gdpr.md`); `event_outbox` usuwane po `envelope->>'subject'`. Brak kolumn z jawną treścią sejfu; test schematu w kroku „apps/api (nexus-password-api)” odrzuca kolumny o nazwach z listy zakazanej (`password`, `username`, `url`, `origin`, `note`, `passphrase`, `recovery_code`).

### 6.4 Dane usługi `nexus-password-breach`

| Plik | Format |
|---|---|
| `hashes.bin` | posortowane 20-bajtowe skróty SHA-1 + 4-bajtowa liczba wystąpień |
| `index.bin` | 2^20 przesunięć (po jednym na 5-znakowy prefiks) |
| `manifest.json` | źródło, data pobrania, liczba skrótów, SHA-256 plików |

Źródło: zbiór Pwned Passwords (Have I Been Pwned, licencja CC BY 4.0), pobierany przez API zakresów; rozmiar i czas pobrania — do pomiaru w kroku „Sprawdzanie wycieków”.

### 6.5 Część eksportu konta (protokół `docs/adr/0004-shared-data-and-sync.md`, rozdział „Eksport (rozstrzygnięcie wiążące „Eksport danych”)”)

Wyzwalacz: `identity.account.export_requested` `{export_id, deadline}` w grupie `password.events`. Część to archiwum ZIP przesyłane strumieniowo `PUT /api/identity/v1/internal/exports/{id}/parts/password` (`Content-Type: application/zip`, `Repr-Digest: sha-256=:<base64>:` — RFC 9530, token usługi `nexus-password-service`); 201 przy przyjęciu, 200 przy powtórzeniu z tym samym skrótem. Home składa ZIP `password/...`; brak odpowiedzi do `deadline` — ponowne `identity.account.export_requested` dla brakującej części.

| Plik w części `password/` | Zawartość | Uzasadnienie |
|---|---|---|
| `README.txt` | instrukcja po polsku: sejf jest zaszyfrowany frazą znaną tylko użytkownikowi; eksport haseł wykonuje się w aplikacji Nexus Password (Ustawienia — Eksport, CSV albo `nexus_encrypted`); adres aplikacji | serwer nie ma klucza (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Eksport (rozstrzygnięcie wiążące „Eksport danych”)”) |
| `settings.json` | `user_settings` bez pól technicznych | dane osobowe przechowywane przez Nexus Password |
| `history.json` | `transfer_log`, `checkup_snapshots` (liczniki), metadane kopert (`id`, `created_at`, `state`) bez szyfrogramów, aktywne i wygasłe `agent_shares` (domeny wskazane przez użytkownika, daty) | jak wyżej; szyfrogram koperty bez kodu jest bezużyteczny, a ułatwiałby atak na kod poza systemem |

Część zawsze zawiera `README.txt` (`docs/architecture/overview.md`, załącznik „Usunięcie konta i eksport danych”). Zaszyfrowane encje sejfu trafiają do eksportu wyłącznie przez część `one` (`docs/architecture/one.md` 3.7: `README.txt`, `devices.json`, `sync-summary.json`) — Nexus Password ich nie dubluje. Zestaw zgodności: `conformance/account-export` (krok „Eksport” w `docs/adr/0004-shared-data-and-sync.md`).

## 7. Zależności

| Składnik | Kierunek | Interfejs | Kroki Nexus Password | Charakter |
|---|---|---|---|---|
| `one` | korzysta z | kontrakt REST `/api/one/v1/sync/*` dla BFF i klientów natywnych: macierz zakres × trasa, typy ograniczone trasą, brak CORS, odrzucenie PBKDF2, test „tylko szyfrogramy” (wymagania „odbiorca i zakresy”, „odczyt 200, zapis 403”, „odrzucenie PBKDF2”, „`SENSITIVE_TYPES` dla obu kanałów”, „brak CORS” — krok „Kontrakt REST dla Nexus Password”); `GET /sync/status` i blokada resetu (wymagania „odczyt 200, zapis 403” i „reset ze świeżym MFA” — krok „API `/api/one/v1`”) | „BFF i dostęp do Sync”, „Testy kontraktu dostępu do Sync po stronie Nexus Password”, „Kod odzyskiwania, ustawienie i zmiana frazy”, „apps/api (nexus-password-api)” | twarda |
| `one` | korzysta z | `PUT /sync/keys` ze świeżym MFA (wymaganie „`PUT /sync/keys` ze świeżym MFA”) i zdarzenie `one.sync.keys_changed` (wymaganie „zdarzenia po zapisie NIGORI i resecie”) — krok „Kontrakt REST dla Nexus Password”; `one.sync.reset` — krok „API `/api/one/v1`” | „Kod odzyskiwania, ustawienie i zmiana frazy”, „apps/api (nexus-password-api)” | twarda |
| `one` | korzysta z | jednostki serwera Sync na platformie (krok „Jednostki, konto i porty na platformie” w plan wykonawczy `one` (poza repozytorium)), pierwsze wydanie `sync-server` do kanału `wewnetrzna` i na przedsionek ekosystemu (krok „Pierwsze wydanie serwera Sync do produkcji wewnętrznej”; wymaganie „serwer Sync na platformie i w kanale `wewnetrzna`”), potok wszystkich artefaktów do produkcji publicznej (krok „Potok wszystkich artefaktów do produkcji publicznej”) | „E2E synchronizacji Nexus One ↔ aplikacja webowa”, „Wydanie do produkcji wewnętrznej”, „Budowa główna i produkcja publiczna” | twarda |
| `one` | korzysta z | przeglądarka z logowaniem Nexus Home i konsumentami tokenów (krok „Przeglądarka”), siła frazy w `chrome://nexus-signin` (wymaganie „siła frazy w `chrome://nexus-signin`”, kroki „Przeglądarka” i „Fraza synchronizacji”), zestaw E2E na przedsionku ekosystemu (krok „Przepisanie testów E2E na przedsionek ekosystemu Nexus 2.0”) | „E2E synchronizacji Nexus One ↔ aplikacja webowa” | twarda |
| `one` | dostarcza dla | biblioteka `nigori-crypto` i wektory `test-vectors/` (cel `nexus_sync_vectors_unittests`, `password-vectors.lock`, wymaganie „wektory `nexus-password/test-vectors` w CI `nexus-one`” — kroki „Fraza synchronizacji” i „Aktualizacja do bieżącego Chromium Stable i procedura wydania upstream”); zestaw `contract-tests/one-sync` (kryterium kroku „Kontrakt REST dla Nexus Password”) | „`packages/nigori-crypto` i `test-vectors/nigori.json`”, „Testy kontraktu dostępu do Sync po stronie Nexus Password” | twarda dla kroków „Kontrakt REST dla Nexus Password” i „Fraza synchronizacji” |
| `tozsamosc` | korzysta z | klient poufny `nexus-password-web` (odbiorcy `nexus-password`, `nexus-one`), serwer zasobów `nexus-password`, zakresy z rozdziału „Zakresy OIDC i odbiorcy”, klient usługi `nexus-password-service` (`private_key_jwt`) — krok „Rejestr klientów i serwerów zasobów w bazie”; pakiety klienckie — krok „Pakiety klienckie `nexus-identity-client`”; `auth_time`, `amr`, `acr` — krok „MFA” | „Szkielet repozytorium nexus-password z szablonu”, „BFF i dostęp do Sync”, „Aplikacja webowa: sejf”, „Kod odzyskiwania, ustawienie i zmiana frazy” | twarda |
| `tozsamosc` | korzysta z | koordynator usunięcia i eksportu (`deletion_consumers`, `required_parts`, trasy `receipts` i `parts`) — krok „Procedura usunięcia konta” | „Wpięcie kontraktu docs/adr/0004-shared-data-and-sync.md” | twarda |
| `tozsamosc` | korzysta z | wymiana tokenu dla `nexus.password.agent_shares` (warstwa 3) — krok „Wymiana tokenu RFC 8693” | „Punkty rozszerzeń Premium” | miękka (bez niej `password.audit.change_plan` pozostaje `planned`) |
| `tozsamosc` | dostarcza dla | rozgraniczenie passkeys (rozdział „Rozgraniczenie passkeys: `tozsamosc` a Nexus Password”): Nexus Password nie przechowuje kluczy logowania do Nexus Home i nie czyta tabeli `passkeys` `nexus-identity` | — | miękka |
| `home` | korzysta z | kontekst powłoki `GET /api/home/v1/internal/accounts/{sub}/shell-context` (zakres `nexus.home.internal`) dla trasy `GET /api/password/v1/shell/context` | „Aplikacja webowa: sejf” | twarda |
| `mail` | korzysta z | biblioteka `@nexus/bff` (OIDC z PKCE, sesja serwerowa, CSRF) — krok „Publikacja `@nexus/bff`” | „Aplikacja webowa: sejf” | twarda |
| `platnosci` | korzysta z | oświadczenia `nexus_plan`, `nexus_active` w tokenie (sloty Premium bez wywołań sieciowych) — krok „Reguła zakresów i przypadki oświadczeń dla `nexus-identity`”; lejek `password.premium_extension.viewed` / `.activated` (grupa `billing.funnel`) | „Punkty rozszerzeń Premium” | miękka |
| `platforma` | korzysta z | szablon repozytorium i kontrola jakości, przedsionek repozytorium, promocja do `wewnetrzna`, budowa główna i promocja publiczna (`docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”); konto `nexus-password`, baza `nexus_password`, użytkownik Valkey, plik Caddy, porty z rozdziału „Porty składnika”, `nexus-doctor` i kontrakt gotowości (`docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”) | „Szkielet repozytorium nexus-password z szablonu”, „apps/api (nexus-password-api)”, „Wydanie do produkcji wewnętrznej”, „Budowa główna i produkcja publiczna” | twarda |
| `design` | korzysta z | `@nexus/design-react` (krok „`@nexus/design-styles` + `@nexus/design-react`” w plan wykonawczy `design` (poza repozytorium)), `@nexus/design-shell` z powłoką i komponentem `ExtensionSlot` (krok „`@nexus/design-shell`”) | „Szkielet repozytorium nexus-password z szablonu”, „Aplikacja webowa: sejf”, „Punkty rozszerzeń Premium” | twarda |
| opracowanie „Wspólne dane i synchronizacja” i kontrakt aplikacji Free (`docs/adr/0004-shared-data-and-sync.md`) | korzysta z | `@nexus/events` (krok „`events-ts`”), rejestr typów i `check-events` (kroki „Rejestr typów” i „`nexus-contract check-events` w kontroli jakości nadawcy i konsumenta”), zestawy `conformance/account-deletion`, `conformance/account-export` (kroki „Usunięcie” i „Eksport”), schemat deklaracji i `check-extensions`, generator testu warstwy 4, strażnik wyjścia HTTP, `conformance/service`, szablon wpięcia (kroki kontraktu aplikacji Free od „Schemat deklaracji `premium-extensions.schema.json`” do „Wpięcie kontraktu w szablon repozytorium”) | „Szkielet repozytorium nexus-password z szablonu”, „apps/api (nexus-password-api)”, „Punkty rozszerzeń Premium”, „Wpięcie kontraktu docs/adr/0004-shared-data-and-sync.md” | twarda |
| `notifier` (`docs/adr/0007-notifications.md`, grupa `home.notifier`) | dostarcza dla | zdarzenia `password.*` z katalogiem rodzajów (rozdział „Rodzaje powiadomień `password.*`”) — krok „Pełny katalog źródeł” | „Wpięcie kontraktu docs/adr/0004-shared-data-and-sync.md” | miękka |
| `search` (`docs/architecture/search.md`) | dostarcza dla | **brak dokumentów**; wykluczenie `password` w indeksatorze i kontrakcie (`docs/architecture/search.md`, decyzja „wyłączenia z indeksu”) | „Wyłączenie z Search” | twarda (zakaz) |
| `witryna` | dostarcza dla | opis Nexus Password w ofercie Free | „Budowa główna i produkcja publiczna” | miękka |
| `agent-nexus` | dostarcza dla | działania z `extensions/premium.json` na metadanych i odczyt `GET /api/password/v1/agent-shares/{id}` (rozdział „Punkty rozszerzeń Premium”) | „Punkty rozszerzeń Premium” | miękka |
| `ai` (klienci natywni, `docs/architecture/ai.md`; opracowanie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”, `docs/adr/0009-mobile-and-desktop-clients.md`) | dostarcza dla | wymagania autouzupełniania mobilnego (kontrakt REST `nexus-one`) i wektory testowe (rozdział „Autouzupełnianie”) — kroki „`nexus-mobile`” (Android i iOS) | „Wymagania i wektory dla klientów natywnych” | twarda dla klientów natywnych |
| bezpieczeństwo (`docs/adr/0013-security-and-gdpr.md`) | dostarcza dla | model zagrożeń aplikacji (rozdział „Model zagrożeń aplikacji”), `docs/bezpieczenstwo/zagrozenia.md` — krok „Model zagrożeń i ASVS L2 w składnikach” | „Model zagrożeń, przygotowanie i obsługa zewnętrznego audytu kryptograficznego” | twarda dla kroku „Model zagrożeń i ASVS L2 w składnikach” |

## 8. Bezpieczeństwo, kryptografia i limity Free

### 8.1 Przepływ kluczy (wiedza zerowa)

```mermaid
sequenceDiagram
  participant U as Użytkownik
  participant W as Aplikacja webowa (pamięć karty)
  participant B as BFF nexus-password (apps/api)
  participant I as nexus-identity
  participant S as Serwer Sync (nexus-one, sync-server)
  U->>W: otwarcie password.danaco-nexus.pl
  W->>B: GET /api/password/v1/auth/login
  B->>I: kod autoryzacji + PKCE, klient nexus-password-web
  I-->>B: tokeny aud nexus-password i aud nexus-one (resource, RFC 8707), auth_time, amr
  B-->>W: ciasteczko __Host-nexus_password_session (sesja serwerowa)
  W->>B: GET /api/password/v1/sync/keys, GET /api/password/v1/sync/credentials
  B->>S: GET /api/one/v1/sync/keys, /credentials (token aud nexus-one, nexus.password.write)
  S-->>W: węzeł Nigori (passphrase_type, sól, metoda SCRYPT_8192_8_11, keybag) i encje (szyfrogramy) przez BFF bez zmian
  U->>W: fraza synchronizacji
  W->>W: scrypt(fraza, sól, N=8192, r=8, p=11) → Kenc ‖ Kmac
  W->>W: odszyfrowanie pęku kluczy → klucze wszystkich wersji (nazwa klucza = wersja)
  W->>W: odszyfrowanie encji: weryfikacja HMAC-SHA256 → AES-128-CBC
  W->>B: POST /api/password/v1/sync/credentials:commit (encja zaszyfrowana bieżącym kluczem)
  B->>S: POST /api/one/v1/sync/credentials:commit
  W->>B: ustawienia, liczniki, koperty (szyfrogramy), skrót nazwy klucza, prefiksy SHA-1
```

Zasady:
- fraza i klucze `Kenc`, `Kmac` istnieją wyłącznie w pamięci karty: obiekty `CryptoKey` nieeksportowalne (`extractable: false`) po imporcie surowych bajtów, które są następnie zerowane; nigdy `localStorage`, `IndexedDB`, `sessionStorage` ani service worker; kursory Sync — także tylko w pamięci;
- blokada po bezczynności (domyślnie 15 min, `lock_after_seconds`) i przy ukryciu karty dłużej niż 5 min: usunięcie kluczy i odszyfrowanych pozycji z pamięci;
- tokeny `aud=nexus-password` i `aud=nexus-one` nie trafiają do przeglądarki — trzyma je sesja serwerowa BFF (`@nexus/bff`); przeglądarka ma ciasteczko `__Host-nexus_password_session` (`HttpOnly`, `Secure`, `SameSite=Strict`); czas życia access tokenu według `docs/architecture/identity.md` (≤ 15 min), odświeżanie po stronie BFF;
- BFF widzi to samo co serwer Sync (szyfrogramy w przelocie) i nie zapisuje ich;
- serwer Sync widzi: liczbę encji, wersje, czasy, `client_tag_hash`, rozmiary szyfrogramów, nazwy kluczy (`key_name`); nie widzi: adresów, nazw, haseł, notatek, kluczy passkeys;
- `nexus-password-api` widzi: ustawienia, liczniki kontroli, koperty (szyfrogramy), SHA-256 nazwy bieżącego klucza, prefiksy SHA-1 (5 znaków).

### 8.2 Algorytmy

| Warstwa | Algorytm | Parametry | Źródło |
|---|---|---|---|
| KDF frazy synchronizacji | scrypt | `N=8192, r=8, p=11`, 32 B, sól losowa z węzła Nigori (`custom_passphrase_key_derivation_salt`) | `nigori.cc:157–169` — narzucone przez Chromium |
| Szyfrowanie encji | AES-128-CBC, losowy IV 16 B | `Kenc` 16 B | `nigori.cc:245–256` |
| Uwierzytelnienie | HMAC-SHA256 (encrypt-then-MAC) | `Kmac` 16 B; nad IV‖szyfrogram (flaga `kSyncNigoriAuthenticateIV`) albo nad szyfrogramem — biblioteka weryfikuje oba warianty, zapisuje wariant z IV | `nigori.cc:258–262` |
| Wersjonowanie kluczy | nazwa klucza `Base64(AES-CBC(Kenc, IV=0, "nigori-key") ‖ HMAC)`; `EncryptedData.key_name`; pęk kluczy `encryption_keybag` zawiera wszystkie dotychczasowe klucze; `key_version` = liczba kluczy w pęku | — | `nigori.cc:222–237` |
| Skrót nazwy klucza | SHA-256(`key_name`) | identyfikuje bieżący klucz w `nexus-password-api` i w `one.sync.keys_changed` bez ujawniania nazwy | nowe |
| Koperta odzyskiwania | kod odzyskiwania 256 bitów (`crypto.getRandomValues`), zapis Base32 w 13 grupach; KEK = HKDF-SHA256(kod, sól 32 B, info `"nexus-password-recovery-v1"`); AES-256-GCM, nonce 12 B, AAD = `sub ‖ key_name_hash ‖ format_version` | kod ma pełną entropię — wolny KDF niepotrzebny | nowe |
| Zawartość koperty | `Kenc ‖ Kmac` bieżącego klucza Nigori + nazwa klucza | — | nowe |
| Eksport zaszyfrowany (`nexus_encrypted`) | Argon2id (`m=64 MiB, t=3, p=1`) z hasła eksportu, AES-256-GCM, nagłówek JSON jako AAD (wzorzec NXBK1) | — | wzorzec `backup_crypto.h` |
| Sprawdzanie wycieków | SHA-1 hasła (wymóg zbioru), wysyłany 5-znakowy prefiks | odpowiedź wypełniona do stałej liczby wierszy | nowe |
| Generator | `crypto.getRandomValues` z odrzucaniem wartości poza zakresem (bez obciążenia modulo) | domyślnie 20 znaków; fraza 5 słów z polskiej listy | nowe |

### 8.3 Zmiana frazy i odzyskiwanie dostępu

| Sytuacja | Przebieg | Skutek |
|---|---|---|
| Ustawienie pierwszej frazy w webie (konto Sync bez frazy albo bez węzła Nigori) | świeże uwierzytelnienie z MFA (token z `max_age=300`, `amr` z drugim składnikiem) — klient wyprowadza klucz z nowej soli — `PUT /api/password/v1/sync/keys` z węzłem `NIGORI` (`CUSTOM_PASSPHRASE`, scrypt) — `POST /api/password/v1/vault-events` `passphrase_set` | `password.vault.passphrase_set`; propozycja utworzenia kodu odzyskiwania od razu |
| Zmiana frazy w webie (zna starą) | świeże uwierzytelnienie z MFA — klient wyprowadza nowy klucz z nową solą, dopisuje go do pęku kluczy, szyfruje pęk nowym kluczem, wysyła `PUT /api/password/v1/sync/keys` z `If-Match` bieżącej wersji (412 `warunek-niespelniony` przy równoległej zmianie z innego urządzenia — ponowne pobranie i powtórzenie); nowe zapisy encji używają nowego klucza; stare encje odczytywalne z pęku; `vault-events` `passphrase_changed`; `one.sync.keys_changed` (wymaganie „zdarzenia po zapisie NIGORI i resecie”) niesie ten sam `key_name_hash` — bez drugiego zdarzenia; koperta — `stale`, interfejs prosi o nowy kod odzyskiwania | Nexus One prosi o nową frazę (stan „wymagana fraza” Chromium); zgodność potwierdza E2E kroku „Kod odzyskiwania, ustawienie i zmiana frazy” |
| Zmiana frazy w przeglądarce Nexus One | `COMMIT` węzła Nigori protokołem przeglądarki — `one.sync.keys_changed` (wymaganie „zdarzenia po zapisie NIGORI i resecie”) — `password.vault.passphrase_changed` w ≤ 2 s; dodatkowo przy odblokowaniu webu klient porównuje SHA-256 bieżącej nazwy klucza z `key_name_hash` koperty i `vault_key_state` (kontrola zapasowa przy opóźnieniu szyny), różnica — `vault-events` `passphrase_changed` | koperta `stale`, powiadomienie |
| Utrata frazy, jest kod odzyskiwania | świeże uwierzytelnienie z MFA — pobranie koperty — odszyfrowanie kodem — klucze Nigori — ustawienie nowej frazy jak wyżej — nowa koperta i nowy kod, stara unieważniona (`used`) | dane zachowane; zdarzenie `password.recovery.envelope_used` (powiadomienie `urgent`) |
| Utrata frazy, brak kodu, urządzenie z Nexus One ma dane lokalnie | reset synchronizacji w Nexus One (`CLEAR_SERVER_DATA`, odbiorca `nexus-one`, świeże MFA — `docs/architecture/one.md` 3.1) albo w Nexus Home (`POST /api/one/v1/sync/reset`, zakres `nexus.one.write`, `Nexus-Confirm: reset-sync`, świeże MFA — krok „API `/api/one/v1`”), nowa fraza, ponowne wysłanie z lokalnego magazynu haseł przeglądarki | dane zachowane z urządzenia; reset czyści **wszystkie** typy Sync (zakładki, historia wracają z urządzenia); `one.sync.reset` — koperty `revoked` (`sync_cleared`) |
| Utrata frazy, brak kodu i urządzeń | brak odzyskania — konsekwencja wiedzy zerowej (ADR-0014) | komunikat w interfejsie przy ustawianiu frazy; propozycja utworzenia kodu odzyskiwania od razu |

Wymóg świeżego MFA przy zapisie `NIGORI` egzekwuje serwer `nexus-one` (wymaganie „`PUT /sync/keys` ze świeżym MFA”: 401 `fresh_mfa_required`); BFF prowadzi wtedy ponowne uwierzytelnienie (rozdział „Dostęp do magazynu prawdy: BFF Nexus Password i kontrakt REST `nexus-one` (właściciel `docs/architecture/one.md`)”). Wymagania jakości frazy (aplikacja webowa i WebUI `chrome://nexus-signin`, łatka 0002 — krok „Fraza synchronizacji”; wymaganie „siła frazy w `chrome://nexus-signin`”): co najmniej 12 znaków i wynik zxcvbn ≥ 3 — kompensuje niski koszt scrypt `N=2^13`.

### 8.4 Znane słabości wariantu A i środki zaradcze

| Słabość | Skutek | Środek |
|---|---|---|
| scrypt `N=2^13` (32 MiB, stały w protokole) | przy kradzieży bazy Sync atak słownikowy na frazę tańszy niż przy Argon2id | wymóg siły frazy (wymaganie „siła frazy w `chrome://nexus-signin`”); serwer nie wydaje węzła Nigori bez tokenu użytkownika; ograniczenia częstości; ADR na później: nowa metoda KDF wymaga łatki Chromium i zmiany `nigori_specifics.proto` — decyzja po audycie |
| AES-128-CBC + HMAC-SHA256 | konstrukcja encrypt-then-MAC poprawna; 128-bitowy klucz wystarczający | weryfikacja MAC w stałym czasie przed odszyfrowaniem (WebCrypto `verify`) |
| `client_tag_hash` liczony z danych pozycji (`password_manager::GetClientTag`) | serwer może próbować dopasować popularne serwisy i znany adres e-mail (wyciek metadanych o istnieniu konta) | opisane w modelu zagrożeń; pomiar w kroku „`packages/nigori-crypto` i `test-vectors/nigori.json`” (czy znacznik zawiera nazwę użytkownika); bez zmian w protokole w etapie 1 |
| Aplikacja webowa ładowana z serwera | złośliwy lub podmieniony kod JS może przechwycić frazę | osobne źródło (origin) `password.danaco-nexus.pl` niezależnie od wariantu adresów (`docs/architecture/design.md`, decyzja „Adresy”; rozdział „Osobne źródło aplikacji webowej (wymaganie do `docs/architecture/design.md` i `docs/architecture/ecosystem-structure.md`)”); CSP `script-src 'self'` bez `unsafe-inline`, `connect-src 'self'`, Trusted Types, SRI, niezmienne artefakty z publikowanym SHA-256; zalecenie: użytkownicy Nexus One korzystają z natywnego menedżera |
| Przejęcie sesji BFF | dostęp do szyfrogramów sejfu i API Nexus Password na czas sesji | ciasteczko `__Host-` (`HttpOnly`, `SameSite=Strict`), CSRF; token `nexus-one` wyłącznie po stronie serwera, zakresy `nexus.password.*` ograniczone do tras `/sync/*` (wymaganie „odbiorca i zakresy”), brak resetu (wymaganie „reset ze świeżym MFA”); szyfrogramy bez frazy bezużyteczne |

#### 8.4.1 Osobne źródło aplikacji webowej (wymaganie do `docs/architecture/design.md` i `docs/architecture/ecosystem-structure.md`)

| Element | Wymaganie | Stan w innych opracowaniach | Zmiana |
|---|---|---|---|
| Adres produkcji | aplikacja webowa i API wyłącznie pod `https://password.danaco-nexus.pl` (`/` — artefakt statyczny, prefiks API — `nexus-password-api`); **także przy wariancie ścieżek** (`docs/architecture/design.md`, decyzja 8) | `docs/architecture/design.md` rekomenduje poddomeny (decyzja 8, wariant C) — zgodne; `docs/architecture/platform.md` część E 5.3 wiersz 13 — host `password.danaco-nexus.pl` (zgodne); `docs/architecture/ecosystem-structure.md` podaje w wariancie ścieżek `danaco-nexus.pl/password` | `docs/architecture/ecosystem-structure.md`: w kolumnie „wariant ścieżek” dla Nexus Password wpisać `password.danaco-nexus.pl` z uwagą „wyjątek bezpieczeństwa — osobne źródło”; `danaco-nexus.pl/password` — 308 na poddomenę |
| Przedsionki | przedsionek ekosystemu `https://password.test.danaco-nexus.pl`, przedsionek repozytorium `https://password.przedsionek.danaco-nexus.pl` (wzorzec `docs/architecture/platform.md` część W 2.6.4) | `docs/architecture/platform.md` część W, `docs/architecture/platform.md` część E krok 22 — zgodne | — |
| Plik Caddy | `nexus-password.caddy`: host `password.danaco-nexus.pl`, `reverse_proxy` prefiksu API — 127.0.0.1:<port>; reszta — `file_server` z katalogu artefaktu | `docs/architecture/platform.md` część E 5.3 (wiersz 13): host i prefiks `/api/password/v1/*` zgodne | — |
| Dostęp do Sync | wyłącznie przez BFF na tym samym źródle; trasy `nexus-one` bez CORS (wymaganie „brak CORS”) | `docs/architecture/one.md` 3.2 — zgodne | — |
| Powód | inne aplikacje Nexus Home (te same `same-site`) nie mogą wykonywać skryptu w źródle, w którym w pamięci jest fraza; `localStorage`, service worker i CSP są przypisane do źródła | — | test: odpowiedź `danaco-nexus.pl/password/` = 308; nagłówki CSP i `Cross-Origin-Opener-Policy: same-origin` na `password.danaco-nexus.pl` (kroki „Aplikacja webowa: sejf” i „Wydanie do produkcji wewnętrznej”) |
| Osadzanie | powłoka Nexus Home nie osadza aplikacji w `iframe` innego źródła; przełącznik aplikacji otwiera `password.danaco-nexus.pl` jako pełną nawigację; `frame-ancestors 'none'` | wymaganie do `@nexus/design-shell` (krok „`@nexus/design-shell`” w plan wykonawczy `design` (poza repozytorium)) | test nagłówka `frame-ancestors` |

### 8.5 Autouzupełnianie (wymaganie dla klientów natywnych, `docs/architecture/ai.md`; opracowanie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”, `docs/adr/0009-mobile-and-desktop-clients.md`)

| Platforma | Mechanizm | Wymaganie |
|---|---|---|
| Nexus One (Linux, Windows) | natywny menedżer haseł Chromium | bez zmian; dane z Sync |
| Nexus One Android (faza Androida, krok „Android” w plan wykonawczy `one` (poza repozytorium)) | natywny menedżer haseł Chromium Android | zależne od kroku „Android” |
| Android (aplikacje i inne przeglądarki) | `AutofillService` (Android Autofill Framework) i `CredentialProviderService` (Credential Manager, Android 14+) | moduł natywny (Kotlin) w powłoce mobilnej (krok „`nexus-mobile`” (Android) w `docs/adr/0009-mobile-and-desktop-clients.md`, możliwość `passwords.autofill`): Nigori zgodne z `test-vectors/`, klient kontraktu REST `GET /api/one/v1/sync/{keys,credentials}` (dekodowanie `specifics` kodem generowanym `protoc` z plików `.proto` przypiętej wersji Chromium); odbiorca `nexus-one`, zakres `nexus.password.read`; dopasowanie aplikacji przez Digital Asset Links; klucze w Android Keystore odblokowywane biometrią |
| iOS | rozszerzenie `ASCredentialProviderViewController` (AutoFill Credential Provider) | moduł natywny (Swift) w powłoce iOS (krok „`nexus-mobile`” (iOS) w `docs/adr/0009-mobile-and-desktop-clients.md`), te same wektory i ten sam kontrakt; limit pamięci rozszerzenia — scrypt 32 MiB mieści się, do pomiaru |
| Przeglądarki inne niż Nexus One | poza etapem 1 | punkt na później (rozszerzenie MV3 z kontraktem REST) |

Wspólne kryterium dla klientów natywnych: przejście 100% wektorów `test-vectors/nigori.json` i `test-vectors/sync-passwords.json` (w tym zapisane odpowiedzi `GET /api/one/v1/sync/credentials`) w implementacji natywnej.

### 8.6 Model zagrożeń aplikacji (wejście do `docs/adr/0013-security-and-gdpr.md`)

| STRIDE | Zagrożenie | Zasób | Środek | Test |
|---|---|---|---|---|
| S | przejęcie konta Nexus Home | szyfrogramy, możliwość usunięcia | MFA w `nexus-identity`; świeże uwierzytelnienie z MFA (`auth_time` ≤ 300 s, `amr` z drugim składnikiem) dla kopert, zmiany frazy i resetu; powiadomienia `password.*` (`urgent` dla użycia kodu i zmiany frazy); cofnięcie `agent_shares` po `identity.credentials.changed` | E2E: koperta bez `auth_time` ≤ 300 s albo bez drugiego składnika — 401 |
| S | phishing autouzupełniania w aplikacjach mobilnych | hasła | dopasowanie domeny/aplikacji (Digital Asset Links, Associated Domains) | test kroków „`nexus-mobile`” (Android i iOS) w `docs/adr/0009-mobile-and-desktop-clients.md` |
| T | serwer podmienia lub cofa encje | integralność | HMAC każdej encji; wersje encji; brak ochrony przed cofnięciem całego stanu — ryzyko zaakceptowane, opisane | wektory: zmieniony bajt — odrzucenie |
| T | złośliwy kod aplikacji webowej | fraza | osobne źródło, CSP, Trusted Types, SRI, niezmienne artefakty | test nagłówków w kontroli jakości; skan ZAP |
| R | zaprzeczenie eksportu lub użycia kodu | ślad | `transfer_log`, zdarzenia, `audit_log` platformy | test API |
| I | kradzież bazy Sync | frazy (atak słownikowy) | wymóg siły frazy; scrypt | test walidacji frazy |
| I | prefiks SHA-1 i rozmiar odpowiedzi | hasło | 5 znaków prefiksu; wypełnienie odpowiedzi; usługa własna (bez podmiotu trzeciego) | test: stała liczba wierszy |
| I | wyciek przez dzienniki, zdarzenia, metryki | treść sejfu | zakaz pól treści w zdarzeniach (`forbidden-fields.json`, `check-events`), filtr dzienników; brak treści w API | test schematu zdarzeń; gitleaks; test „brak sekretów w dziennikach” |
| I | schowek | hasło | czyszczenie schowka po 30 s | E2E |
| I | plik importu | hasła jawne | parsowanie lokalne; brak wysyłki pliku; zerowanie bufora | E2E: brak żądania sieciowego z treścią pliku |
| I | eksport CSV otwierany w arkuszu | wstrzyknięcie formuł | poprzedzenie `=`, `+`, `-`, `@` apostrofem | test jednostkowy |
| I | Agent Nexus | sejf | brak zakresu `nexus.password.write` i `nexus.password.read` dla agenta; punkty Premium tylko na licznikach (`data` typu `integer`) i domenach wskazanych przez użytkownika (`agent_shares`, 24 h, zakres `nexus.password.agent_shares` z wymiany) | test wymiany tokenu (krok „Wymiana tokenu RFC 8693” w plan wykonawczy `identity` (poza repozytorium)); test kroku „Punkty rozszerzeń Premium”: `data` i odpowiedź `agent-shares` bez pól spoza listy |
| I | inna aplikacja Nexus Home w tym samym źródle | fraza w pamięci karty | osobne źródło `password.danaco-nexus.pl`, `frame-ancestors 'none'`, COOP (rozdział „Osobne źródło aplikacji webowej (wymaganie do `docs/architecture/design.md` i `docs/architecture/ecosystem-structure.md`)”) | test 308 z `danaco-nexus.pl/password/`, test nagłówków |
| I | wyciek tokenu `nexus-one` z sesji BFF | szyfrogramy sejfu | token tylko po stronie serwera; zakresy `nexus.password.*` ograniczone do tras `/sync/*` (wymaganie „odbiorca i zakresy”); krótki czas życia; wiedza zerowa | test kroku „Kontrakt REST dla Nexus Password” (wymaganie „odbiorca i zakresy”): token `nexus.password.write` — `GET /api/one/v1/devices` 403 |
| D | reset synchronizacji przez napastnika | dostępność | `POST /api/one/v1/sync/reset` i `CLEAR_SERVER_DATA` z zakresem `nexus.password*` — 403 (wymaganie „reset ze świeżym MFA”); reset tylko z Nexus One lub Nexus Home ze świeżym MFA (kroki „API `/api/one/v1`” i „Kontrakt REST dla Nexus Password”); BFF nie ma trasy resetu; dane lokalne urządzeń | testy kryteriów kroków „API `/api/one/v1`” i „Kontrakt REST dla Nexus Password”; „Testy kontraktu dostępu do Sync po stronie Nexus Password” |
| D | zalew `breach/range` | dostępność | limit częstości, pamięć podręczna odpowiedzi | test obciążeniowy |
| E | token Nexus Password otwiera inne dane `nexus-one` | historia, zakładki, urządzenia | macierz zakres × trasa (wymagania „odbiorca i zakresy” oraz „odczyt 200, zapis 403”): token z samym `nexus.password.*` ma dostęp wyłącznie do `/sync/{keys,credentials,credentials:commit,status}`; inny `type` — 422; `/v1/sync/command` — 403 | test kroków „Kontrakt REST dla Nexus Password” i „Testy kontraktu dostępu do Sync po stronie Nexus Password” (`/api/one/v1/devices` tokenem z `nexus.password.write` — 403, `credentials:commit` zakładki — 422) |

### 8.7 Limity Free

| Limit | Wartość | Gdzie egzekwowany |
|---|---|---|
| Liczba haseł i passkeys | bez limitu w Free (dane rzędu kilobajtów; nie wliczane do miejsca planu — `docs/adr/0004-shared-data-and-sync.md`, rozdział „Wpływ na aplikacje i usługi”: „nieliczony”) | — |
| Rozmiar encji | ograniczenie serwera Sync (`docs/architecture/one.md`, cecha `one.sync.max_bytes`) | `nexus-one` |
| Sprawdzanie wycieków | 60 zapytań/min na użytkownika | `nexus-password-api` |
| Koperty odzyskiwania | 1 aktywna na użytkownika | `nexus-password-api` |

Limity wartościowe nie są zaszywane w kodzie — pochodzą z konfiguracji i `nexus-billing` (`docs/architecture/billing.md` część U).

## 9. Punkty rozszerzeń Premium (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”)

Zasada: Agent Nexus nigdy nie otrzymuje hasła, nazwy użytkownika, notatki, klucza passkey, frazy, kodu odzyskiwania ani skrótu hasła. Dane dla agenta powstają u klienta jako liczniki albo jako lista domen **wskazanych przez użytkownika** w oknie zgody. W kotwicy aplikacja umieszcza wyłącznie komponent `ExtensionSlot` z `@nexus/design-shell` (krok „`@nexus/design-shell`” w plan wykonawczy `design` (poza repozytorium)); widoczność ustala powłoka z kontekstu powłoki bez wywołania sieciowego z kodu aplikacji; w Free `hidden` nie tworzy węzła DOM, `teaser` renderuje zaślepkę z `data-testid` = `place.trigger`. Lejek: `POST /api/password/v1/premium-extension-events` z `kind: "viewed"` przy pokazaniu zaślepki i `kind: "activated"` przy kliknięciu, potem przejście do `{home}/premium?from=<extension_id>`. Serwer `nexus-password-api` nigdy nie wywołuje usług Premium. Źródłem prawdy jest `extensions/premium.json` w korzeniu `nexus-password` (w artefakcie `meta/premium-extensions.json`).

| `id` | `place` (`view`, `placement`, `anchor`, `route`) | `action` | `data` | `required_scopes` | `free_behavior` | Uzasadnienie |
|---|---|---|---|---|---|---|
| `password.audit.explain` | `checkup`, `toolbar`, `checkup.summary.actions`, `/checkup` | `explain` | liczniki ostatniej kontroli (`total`, `weak`, `reused`, `breached`, `older_than_365d`) i liczniki kodów słabości (`code_short`, `code_common`, `code_sequence`, `code_reused_n`), typ `integer` | `nexus.agent` | `teaser` | agent tłumaczy ryzyko i kolejność działań na liczbach; żadna informacja nie pozwala odtworzyć hasła ani ustalić serwisu |
| `password.audit.change_plan` | `checkup`, `toolbar`, `checkup.results.actions`, `/checkup` | `change_plan` | `share_id` (`uuid`, wymagane) | `nexus.agent`, `nexus.password.agent_shares` | `hidden` | agent czyta `GET /api/password/v1/agent-shares/{id}` tokenem z wymiany (krok „Wymiana tokenu RFC 8693” w plan wykonawczy `identity` (poza repozytorium)): domeny **zaznaczone ręcznie** przez użytkownika w oknie zgody (domyślnie nic) i kod problemu na domenę; bez nazw użytkowników i haseł; udział wygasa po 24 h, wpis `vault.agent_share_created` w `audit_log` |
| `password.generator.site_rules` | `generator`, `side_panel`, `generator.options.site`, `/generator` | `site_rules` | brak; `user_input: true` — adres serwisu użytkownik wpisuje w panelu Agenta powłoki | `nexus.agent` | `hidden` | agent podaje wymagania serwisu co do haseł; hasło nadal generuje lokalny generator; adres nie pochodzi z sejfu |

Wspólne pola: `place.surface = "web"`, `premium_provider: "agent"`, `status: "planned"`, `title_key` = `premium.<id>`. Domeny dla `change_plan` nie idą przez slot (`data` przyjmuje wyłącznie identyfikatory i parametry), tylko przez udział `agent_shares` tworzony po jawnej zgodzie (w Free trasa zwraca 402 `wymagany-premium`). Agent nie dostaje zakresu `nexus.password.read` ani `nexus.password.write`; trasa `agent-shares/{id}` przyjmuje wyłącznie token z wymiany z zakresem `nexus.password.agent_shares` i `act.sub` usługi `nexus-agent`, sprawdza `sub` właściciela udziału i zwraca wyłącznie `domains` i `categories`.

Deklaracja:

```json
{
  "schema_version": 1,
  "app": "password",
  "extensions": [
    {
      "id": "password.audit.explain",
      "app": "password",
      "place": {
        "surface": "web",
        "view": "checkup",
        "anchor": "checkup.summary.actions",
        "placement": "toolbar",
        "route": "/checkup",
        "trigger": "premium-password-audit-explain"
      },
      "action": "explain",
      "title_key": "premium.password.audit.explain",
      "data": [
        {
          "name": "total",
          "type": "integer",
          "required": true
        },
        {
          "name": "weak",
          "type": "integer",
          "required": true
        },
        {
          "name": "reused",
          "type": "integer",
          "required": true
        },
        {
          "name": "breached",
          "type": "integer",
          "required": true
        },
        {
          "name": "older_than_365d",
          "type": "integer",
          "required": true
        },
        {
          "name": "code_short",
          "type": "integer",
          "required": true
        },
        {
          "name": "code_common",
          "type": "integer",
          "required": true
        },
        {
          "name": "code_sequence",
          "type": "integer",
          "required": true
        },
        {
          "name": "code_reused_n",
          "type": "integer",
          "required": true
        }
      ],
      "user_input": false,
      "required_scopes": [
        "nexus.agent"
      ],
      "free_behavior": "teaser",
      "funnel": {
        "viewed": "password.premium_extension.viewed",
        "activated": "password.premium_extension.activated"
      },
      "premium_provider": "agent",
      "status": "planned"
    },
    {
      "id": "password.audit.change_plan",
      "app": "password",
      "place": {
        "surface": "web",
        "view": "checkup",
        "anchor": "checkup.results.actions",
        "placement": "toolbar",
        "route": "/checkup",
        "trigger": "premium-password-audit-change-plan"
      },
      "action": "change_plan",
      "title_key": "premium.password.audit.change_plan",
      "data": [
        {
          "name": "share_id",
          "type": "uuid",
          "required": true
        }
      ],
      "user_input": false,
      "required_scopes": [
        "nexus.agent",
        "nexus.password.agent_shares"
      ],
      "free_behavior": "hidden",
      "funnel": {
        "viewed": "password.premium_extension.viewed",
        "activated": "password.premium_extension.activated"
      },
      "premium_provider": "agent",
      "status": "planned"
    },
    {
      "id": "password.generator.site_rules",
      "app": "password",
      "place": {
        "surface": "web",
        "view": "generator",
        "anchor": "generator.options.site",
        "placement": "side_panel",
        "route": "/generator",
        "trigger": "premium-password-generator-site-rules"
      },
      "action": "site_rules",
      "title_key": "premium.password.generator.site_rules",
      "data": [],
      "user_input": true,
      "required_scopes": [
        "nexus.agent"
      ],
      "free_behavior": "hidden",
      "funnel": {
        "viewed": "password.premium_extension.viewed",
        "activated": "password.premium_extension.activated"
      },
      "premium_provider": "agent",
      "status": "planned"
    }
  ]
}
```

Kontrole: `nexus-contract check-extensions` (warstwa 3, krok „`nexus-contract check-extensions` — warstwy 1 i 2 z listą `free-bez-ai.json`” w `docs/adr/0004-shared-data-and-sync.md`), test E2E warstwy 4 `premium-free-guard.spec.ts` generowany z deklaracji (krok „Generator testu E2E warstwy 4 (`premium-free-guard.spec.ts`) i pomocnik `loginAsFreeUser`”), strażnik wyjścia HTTP warstwy 5 w testach `apps/api` z `DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD=fail` (krok „Strażnik wyjścia HTTP (warstwa 5) dla `httpx` i `undici`/`fetch`”), warstwy 1–2 w zadaniu `free-no-ai` (`docs/architecture/billing.md` część U).

Odrzucone punkty rozszerzeń:

| Proponowany punkt | Powód odrzucenia |
|---|---|
| podsumowanie pozycji lub notatki przez agenta | wymaga przekazania treści sejfu |
| autouzupełnianie, logowanie albo „prośba o poświadczenie” wykonywane przez agenta | agent musiałby znać hasło; logowanie wykonuje użytkownik natywnym autouzupełnianiem Nexus One; sprzeczne z zakazem odczytu pól hasła przez agenta w przeglądarce (`docs/adr/0013-security-and-gdpr.md`, granica zaufania „serwer → przeglądarka Nexus One”) |
| pomoc agenta przy imporcie pliku | plik importu zawiera hasła jawne |
| ocena siły hasła przez model | ocena lokalna (zxcvbn) wystarcza, a przekazanie hasła łamie zasadę |

## 10. Tabela przejścia kodu i wymagań

### 10.1 Kod i wzorce

| Źródło | Miejsce docelowe | Rodzaj |
|---|---|---|
| `nexus-one-1/nexus-account/service/src/sync/protocol.ts` (definicje `sync.proto`, `DataTypeId`, `PassphraseType`, `specificsInfo`) | `nexus-password/packages/sync-client` — wzorzec kodowania i dekodowania `specifics`; kod serwera pozostaje w `nexus-one/sync-server` (`docs/architecture/one.md`) | wzorzec (kopia definicji `sync.proto`, `password_specifics.proto`, `nigori_specifics.proto`, `encryption.proto`, `webauthn_credential_specifics.proto` z przypiętej wersji Chromium, ten sam test zgodności) |
| `nexus-account/service/test/sync.test.ts` | `packages/sync-client` testy integracyjne (odczyt, zapis, konflikt, reset) z `sync-server` w Testcontainers | wzorzec |
| `chromium/src/components/sync/model/crypto/nigori.cc`, `nigori_unittest.cc` | `packages/nigori-crypto` + `test-vectors/nigori.json` | implementacja od nowa w TypeScript, wektory generowane z Chromium |
| `nexus-one-browser/test/e2e/sync-two-profiles.mjs`, `harness.mjs` | `nexus-password/tests/e2e/one-web-sync.mjs` | wzorzec E2E |
| `nexus-one-browser/nexus/browser/cloud/backup_crypto.h` (NXBK1) | format eksportu `nexus_encrypted` | wzorzec (nagłówek jako AAD) |
| `nexus-mail-accounts/src/crypto/secret-box.ts` (AES-256-GCM z AAD, wersja w szyfrogramie) | koperty odzyskiwania (po stronie klienta) | wzorzec |
| `nexus-account/service/src/nexus-sync/nexus-token.guard.ts` | `apps/api` strażnik JWKS (przez `@nexus/identity-client`, krok „Pakiety klienckie `nexus-identity-client`” w plan wykonawczy `identity` (poza repozytorium)) | wzorzec |
| `nexus-account/service/src/common/problem.ts` | `apps/api` błędy RFC 9457 (katalog `problemy.json`, `docs/adr/0004-shared-data-and-sync.md` S3) | wzorzec |
| `nexus-ai/backend/nexus/oidc/klienci.py` (`ZAKRESY`, mapa odbiorców) | `nexus-identity`: dopisanie zakresów z rozdziału „Zakresy OIDC i odbiorcy”, klient `nexus-password-web`, serwer zasobów `nexus-password` | wymaganie wobec kroku „Rejestr klientów i serwerów zasobów w bazie” |
| wzorce szkieletu z `docs/adr/0004-shared-data-and-sync.md`, rozdział „Wymagania dla usług Premium jako dostawców działań” (wszystkie obowiązki szkieletu usługi) | `apps/api` przez pakiet `@nexus/app-contract` | wymaganie wobec kroku „Zestaw zgodności `conformance/service` szkieletu usługi” |

### 10.2 Wymagania wobec `docs/architecture/one.md` (kontrakt dostępu do Sync)

Wiążąca jest tabela wymagań Nexus Password wobec `nexus-one` w `docs/architecture/one.md`, rozdział „Kontrakt danych haseł i passkeys dla Nexus Password” (kroki planu plan wykonawczy `one` (poza repozytorium)): serwer Sync na platformie, w kanale `wewnetrzna` i na produkcji publicznej (kroki „Jednostki, konto i porty na platformie”, „Pierwsze wydanie serwera Sync do produkcji wewnętrznej”, „Potok wszystkich artefaktów do produkcji publicznej”); odbiorca `nexus-one` z zakresami `nexus.password*` ograniczonymi do tras `/sync/*` (kroki „API `/api/one/v1`” i „Kontrakt REST dla Nexus Password”); `PUT /sync/keys` ze świeżym MFA i zakazem zejścia z `CUSTOM_PASSPHRASE` (krok „Kontrakt REST dla Nexus Password”); reset tylko ze świeżym MFA i `nexus.one.write` (kroki „API `/api/one/v1`” i „Kontrakt REST dla Nexus Password”); odrzucenie PBKDF2; `one.sync.keys_changed` i `one.sync.reset` w transakcji zmiany (krok „Kontrakt REST dla Nexus Password”); siła frazy w `chrome://nexus-signin` (kroki „Przeglądarka” i „Fraza synchronizacji”); `SENSITIVE_TYPES` dla obu kanałów; brak CORS — wywołania z BFF i klientów natywnych (krok „Kontrakt REST dla Nexus Password”); wektory `nexus-password/test-vectors` w CI `nexus-one` (kroki „Fraza synchronizacji” i „Aktualizacja do bieżącego Chromium Stable i procedura wydania upstream”); test passkeys bez domeny bezpieczeństwa (krok „Kontrakt REST dla Nexus Password”). Test passkeys na encjach `WEBAUTHN_CREDENTIAL` z Chromium 154 wykonuje dodatkowo krok „Passkeys: wykaz i usuwanie”; wynik zasila decyzję w rozdziale „Passkeys przechowywane — stan i decyzja na później”.

### 10.3 Rozgraniczenie passkeys: `tozsamosc` a Nexus Password

| Cecha | Passkeys logowania (`tozsamosc`) | Passkeys przechowywane (Nexus Password) |
|---|---|---|
| Strona ufająca (RP) | domena Nexus Home (`WEBAUTHN_RP_ID` konfiguracji `nexus-identity`) | serwisy zewnętrzne (`rp_id` w `WebauthnCredentialSpecifics`) |
| Co serwer przechowuje | klucz publiczny, licznik, transporty (tabela `passkeys` w `nexus-identity`, krok „Passkeys” w plan wykonawczy `identity` (poza repozytorium)) | szyfrogram całej encji (klucz prywatny zaszyfrowany u klienta) |
| Kto weryfikuje podpis | `nexus-identity` (`@simplewebauthn/server`) | serwis zewnętrzny |
| Źródło kodu | `nexus-mail-accounts/src/mfa/webauthn.service.ts`, `nexus-account/service/src/auth/passkey.service.ts` (specyfikacja zachowania) | Chromium `WEBAUTHN_CREDENTIAL` |
| Zarządzanie w interfejsie | Nexus Home — Bezpieczeństwo konta | Nexus Password — Passkeys |
| Odzyskiwanie | procedury konta `nexus-identity` (MFA, kody zapasowe) | fraza synchronizacji / kod odzyskiwania Nexus Password |

Reguła: Nexus Password nie wyświetla ani nie usuwa passkeys logowania do Nexus Home i nie wywołuje API WebAuthn `nexus-identity`; `nexus-identity` nie czyta encji `WEBAUTHN_CREDENTIAL`. Passkey do Nexus Home zapisany przypadkiem w sejfie (RP = domena Nexus Home) jest oznaczany w wykazie ostrzeżeniem: logowanie do Nexus Home nie może zależeć od odblokowania sejfu.

### 10.4 Co wydzielić, zbudować od nowa, wygasić

| Kategoria | Pozycje |
|---|---|
| Wydzielić | nic z istniejącego kodu nie przechodzi do `nexus-password` 1:1; serwer Sync zostaje w `nexus-one` (`sync-server`, krok „Wydzielenie serwera Sync z `nexus-account`” w plan wykonawczy `one` (poza repozytorium)) |
| Zbudować od nowa | BFF (`apps/api/src/bff`), `nigori-crypto`, `sync-client`, `password-model`, `password-checkup`, `password-transfer`, `apps/web`, `apps/api`, `apps/breach-range`, `test-vectors`, `contract-tests/one-sync`, E2E |
| Wygasić | nic w Nexus Password; po stronie `tozsamosc`: `nexus-account` jako system kont (bez części Sync) i `nexus-mail-accounts` — passkeys logowania przechodzą do `tozsamosc` |

## 11. Passkeys przechowywane — stan i decyzja na później

Stan: `WEBAUTHN_CREDENTIAL` jest typem wrażliwym w serwerze Sync, ale Chromium tworzy synchronizowane passkeys przez uwierzytelniacz enklawy Google (`device/fido/enclave/constants.cc`, `kEnclaveUrl`), a Nexus One wyłącza usługi Google (ADR-0010). W etapie 1 Nexus Password **wyświetla i usuwa** passkeys obecne w Sync oraz pokazuje passkeys jako „przechowywane na urządzeniu” (platformowe i klucze sprzętowe nie trafiają do Sync).

NIEZNANE — do decyzji (ADR w `nexus-password` po audycie, nie w etapie 1; po stronie `docs/architecture/one.md` — sprawa passkeys synchronizowanych):

| Wariant | Opis | Nakład | Ocena |
|---|---|---|---|
| 1 | własna usługa enklawy Nexus zgodna z protokołem `device/fido/enclave` (adres przez `--enclave-url`/łatkę) | bardzo wysoki; wymaga środowiska zaufanego wykonania | odrzucić na teraz |
| 2 | łatka Nexus One: lokalny uwierzytelniacz zapisujący klucz prywatny w `WEBAUTHN_CREDENTIAL` zaszyfrowany kluczem pochodnym z pęku Nigori; Android `CredentialProviderService`, iOS `ASCredentialProviderViewController` | wysoki (łatka C++ + moduły natywne) | **rekomendacja** — jeden magazyn, wiedza zerowa zachowana; `docs/architecture/one.md` wersji 2 przyjmuje ją jako wariant (b) sprawy passkeys po ADR |
| 3 | tylko passkeys platformowe i sprzętowe, bez synchronizacji | zerowy | stan etapu 1 (`docs/architecture/one.md`, wariant (a) sprawy passkeys) |
| 4 | propozycja `docs/architecture/one.md` wersji 1: Nexus Password jako własny dostawca poświadczeń z osobnym magazynem passkeys, `WEBAUTHN_CREDENTIAL` tylko do odczytu metadanych i usuwania | wysoki; drugi magazyn obok Sync | odrzucone — łamie decyzję 3 (jeden magazyn prawdy); `docs/architecture/one.md` wersji 2 wycofało propozycję |

Wejście do decyzji: wynik testu passkeys w kroku „Passkeys: wykaz i usuwanie” (czy klucz prywatny w `encrypted_data` wymaga klucza domeny bezpieczeństwa — pola 9/12/19 `webauthn_credential_specifics.proto:188–200`, `docs/architecture/one.md` 3.1 — czy wystarcza klucz Nigori).

## 12. Udostępnianie w rodzinie i Grupie — punkt na później

Chromium ma typ `PASSWORD_SHARING_INVITATION` i klucze `cross_user_sharing` w Nigori (`nigori_specifics.proto`). Kierunek: udostępnienie pozycji członkowi organizacji Business przez zaproszenie zaszyfrowane kluczem publicznym odbiorcy, z wykazem odbiorców z `nexus-identity` (rodziny) i `nexus-billing` (Grupa). Wymaga rozszerzenia dozwolonych typów kontraktu `/api/one/v1/sync/credentials` o `PASSWORD_SHARING_INVITATION` (`docs/architecture/one.md` 3.2) i API wykazu kluczy publicznych odbiorców. Nie wchodzi do planu wykonawczego etapu 1.

## 13. Wyłączenie z Nexus Search (decyzja jawna)

**Nexus Password nie jest indeksowany przez Nexus Search — ani w Free, ani w Premium.**

| Element | Ustalenie |
|---|---|
| Endpoint `search-documents` | nie istnieje w `/api/password/v1/` |
| Zdarzenia zmian dla indeksatora | nie są publikowane (zdarzenia `password.*` nie niosą identyfikatorów pozycji) |
| Indeksator `docs/architecture/search.md` | decyzja „wyłączenia z indeksu” w `docs/architecture/search.md` („`password`, `wallet` — wyłączone z indeksu”), tabela źródeł `docs/architecture/search.md`: `password` — brak dokumentów; grupa `search.indexer` nie czyta `nexus:events:password` (rejestr `docs/adr/0004-shared-data-and-sync.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”: żaden typ `password.*` nie ma konsumenta `search.indexer`); test kontraktowy w `nexus-search` (krok „Pakiet kontraktu dla aplikacji” w plan wykonawczy `search` (poza repozytorium)) i w `nexus-password` (krok „Wyłączenie z Search”) |
| Kontrola jakości `nexus-contract check-events` | wpis rejestru z `search.indexer` jako konsumentem typu `password.*` — kod 1 (krok „Wyłączenie z Search”) |
| Wyszukiwarka powłoki Nexus Home | może pokazać wyłącznie skrót „Otwórz Nexus Password”; wyszukiwanie w sejfie tylko lokalnie w aplikacji, po odblokowaniu |
| Nexus Memory i Agent Nexus | brak dostępu do sejfu (rozdział „Punkty rozszerzeń Premium”) |

Uzasadnienie: serwer nie zna treści (wiedza zerowa), więc nie ma czego indeksować bez złamania tej zasady; nawet indeks metadanych (domeny) ujawniałby, w których serwisach użytkownik ma konta.

## 14. Dane do runbooka

| Pozycja | Wartość |
|---|---|
| Usługi (konwencja `docs/architecture/platform.md` część E 5.1) | `password` (Node.js, `apps/api` — API, konsument usunięcia i konsumenci szyny), `password-breach` (Go, `apps/breach-range`), `password-breach-update` (raz w miesiącu: pobranie zbioru, budowa `hashes.bin`/`index.bin`, przełączenie przez `rename`), `password-migracje` (`Type=oneshot`, wołana przez promocję); `danaco-nexus-password.target` z `PartOf=`; przedsionek ekosystemu — przyrostek `-test`, przedsionek składnika — `-przedsionek` |
| Konta systemowe | `nexus-password` (UID 1113), `nexus-password-test` (1213), `nexus-password-przedsionek` (1313) — zakresy `docs/architecture/platform.md` część E 5.1 (n = 13) |
| Porty (`docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Konwencje (wiążące dla 26 składników)”, n = 13; tylko `127.0.0.1`) | według rozdziału „Porty składnika”: `+0` 9330 — API i BFF `/api/password/v1/*`, `/health/*`; `+1` 9331 — port wewnętrzny `/api/password/v1/internal/*`, `/metrics`; `+2` 9332 — `nexus-password-breach` (Go; wołany wyłącznie przez API); nasłuch wyłącznie `127.0.0.1`; Caddy kieruje ruch tylko na port `+0` |
| Aplikacja webowa | statyczny artefakt podawany przez Caddy (`<katalog konfiguracji Caddy>/witryny/nexus-password.caddy`) pod `password.danaco-nexus.pl`, `password.test.danaco-nexus.pl`, `password.przedsionek.danaco-nexus.pl` (rozdział „Osobne źródło aplikacji webowej (wymaganie do `docs/architecture/design.md` i `docs/architecture/ecosystem-structure.md`)”) |
| Kontrola zdrowia | `curl -fsS 127.0.0.1:<port>/health/live`; `curl -fsS '127.0.0.1:<port>/health/ready?rodzaj=ciezka'`; `curl -fsS 127.0.0.1:<port>/health/ready`; platforma: `nexus-doctor` — `GET 127.0.0.1:<port>/health/ready?rodzaj=lekka` (`docs/architecture/platform.md` część E 6.3); test dymny potoku: `smoke.health` = `/health/ready` w `nexus-release.toml` |
| Magazyny | PostgreSQL produkcji (5436), baza `nexus_password`, rola `nexus_password_app`, migracje rolą `nexus_password_migrator`; przedsionek ekosystemu `nexus_password_test` (klaster 5434), przedsionek repozytorium `nexus_password_przedsionek`; Valkey szyny — użytkownik ACL `nexus-password` (`XADD nexus:events:password`, odczyt `nexus:events:identity`, `nexus:events:one`, grupa `password.events`); pliki `hashes.bin`, `index.bin` w katalogu danych usługi (rozmiar do pomiaru); dane sejfu — w serwerze Sync (`nexus-one`) |
| Sekrety | klucz HMAC kursorów, klucz prywatny klienta usługi `klucz-uslugi.pem` (`nexus-password-service`, `private_key_jwt` — `docs/architecture/platform.md` część E 5.5), hasło Valkey — `LoadCredential=` z `<katalog sekretów>/` (`docs/architecture/platform.md` część E 5.1); klucz szyfrowania sesji BFF; brak kluczy kryptograficznych sejfu na serwerze |
| Zależności | `nexus-identity` (JWKS, logowanie BFF, klient usługi, koordynator usunięcia i eksportu), serwer Sync `nexus-one` (`/api/one/v1/sync/*` wołane przez BFF), `nexus-home` (kontekst powłoki), Valkey szyny (`docs/adr/0004-shared-data-and-sync.md`) |
| Zimny start | PostgreSQL — Valkey szyny — `nexus-identity` — `danaco-nexus-password-migracje` — `danaco-nexus-password-breach` (wczytanie indeksu, `ready` po weryfikacji SHA-256 z `manifest.json`) — `danaco-nexus-password` (`/health/ready` 200) — Caddy; serwer Sync nie jest warunkiem startu API (kontrola `serwer-sync` daje tylko ostrzeżenie; aplikacja webowa pokazuje stan „Synchronizacja jest chwilowo niedostępna”) |
| Zależności zewnętrzne | pobranie zbioru Pwned Passwords (tylko timer aktualizacji; brak w ścieżce żądań użytkownika) |
| Metryki | liczby żądań, czasy, błędy według trasy; metryki szyny (`nexus_events_*`); nigdy prefiksów SHA-1 ani `sub` w etykietach |

---

## Załącznik 1. Kontrakt wspólny — wiersze dotyczące Nexus Password (`docs/adr/0004-shared-data-and-sync.md` i kontrakt aplikacji Free)

**Magazyn prawdy (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Mapa”)**

| Aplikacja (repozytorium) | Byty | Magazyn prawdy | Protokół dostępu klientów | Magazyn pomocniczy (PostgreSQL 5436, baza aplikacji) | Fakty z kodu |
|---|---|---|---|---|---|
| Nexus Password (`nexus-password`) | hasła, passkeys | serwer Chromium Sync (`nexus-one`), typy `PASSWORDS`, `WEBAUTHN_CREDENTIAL` — **zaszyfrowane po stronie klienta** (Nigori) | REST `nexus-one` `/api/one/v1/sync/*` przez BFF Nexus Password; widok webowy odszyfrowuje lokalnie | `user_settings`, `vault_key_state`, `recovery_envelopes`, `checkup_snapshots`, `transfer_log`, `agent_shares`, `event_outbox`, `processed_events`, `account_deletions`; usługa `nexus-password-breach` (plik skrótów, dane publiczne) | `SENSITIVE_TYPES`, rozdział „Model danych” |

**Klienci offline i konflikty (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Reguły offline i konfliktów”)**

| Typ danych | Zapis offline | Wykrycie konfliktu | Rozstrzygnięcie | Ziarnistość scalania |
|---|---|---|---|---|
| hasła, passkeys | tak (Nexus One) | `base_version` encji, 409 `konflikt` | scalenie **wyłącznie u klienta**; dwie zmiany tego samego pola — nowsze `date_password_modified` albo wybór użytkownika | encja |

**Rejestr typów zdarzeń (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”)** — typy nadawcy `nexus-password`, ładunki i konsumenci: tabela w rozdziale „Zdarzenia (szyna `docs/adr/0004-shared-data-and-sync.md`)” (jedno źródło).

**Zachowanie przy przekroczeniu przestrzeni (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Zachowanie aplikacji przy przekroczeniu”)**

| Aplikacja | `warning` | `exceeded` | Kod i komunikat | Skąd aplikacja zna stan |
|---|---|---|---|---|
| Nexus Password | — | bez zmian (celowo — bezpieczeństwo; dane nieliczone) | — | — |

**Usuwanie konta — zakres danych (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Co usuwa każdy odbiorca”)**

| Dzisiejszy krok w `usun_dane_konta` | Odbiorca (`deletion_consumers`) | Co usuwa w Nexus 2.0 |
|---|---|---|
| — (nowa aplikacja) | `password` | tabele schematu `password` (rozdział „Baza `nexus-password-api` (PostgreSQL, schemat `password`)”); encje sejfu usuwa odbiorca `one` razem z danymi Sync |

**Wpływ `docs/adr/0004-shared-data-and-sync.md` na aplikację (rozdział „Wpływ na aplikacje i usługi”)**

| Aplikacja | Magazyn prawdy | Publikuje | Konsumuje (grupa `password.events`) | Licznik przestrzeni | Offline | Usuwanie / eksport | Kroki w planie aplikacji |
|---|---|---|---|---|---|---|---|
| Password | Chromium Sync (zaszyfrowane) + `nexus-password-api` | `password.*` (`nexus-password/api`) | `identity.account.deleted`, `identity.account.export_requested`, `identity.credentials.changed`, `one.sync.reset`, `one.sync.keys_changed` | nieliczony | Nexus One | konsument `identity.account.deleted`; `README.txt`, `settings.json`, `history.json` | „apps/api (nexus-password-api)”, „Wpięcie kontraktu docs/adr/0004-shared-data-and-sync.md” |

**Wpływ kontraktu aplikacji Free (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Kontrakt aplikacji Free”)**

| Aplikacja | Backend | Punkty rozszerzeń | Szyna: publikacja / konsumpcja | Licznik przestrzeni | Cykl życia konta | Kontrole jakości | Krok w planie aplikacji |
|---|---|---|---|---|---|---|---|
| Password | NestJS — TypeScript; Go dla `nexus-password-breach` | 3 | tak / tak | nieliczony | konsument `identity.account.deleted` + część eksportu | wszystkie | „Punkty rozszerzeń Premium” |

## Załącznik 2. Runbook Nexus Password — elementy swoiste (`docs/adr/0015-support-and-operations.md`)

Sekcje „Cofnięcie wydania” i „Odtworzenie z kopii” mają treść wspólnego wzoru runbooka z opracowania „Wsparcie i eksploatacja” (`docs/adr/0015-support-and-operations.md`) (kopie wyłącznie w ramach automatyzacji zatwierdzonej przez właściciela).

| Sekcja | Treść |
|---|---|
| Usługi | `password` (NestJS, `apps/api` — API i BFF), `password-breach` (Go, `apps/breach-range`), `password-breach-update` (raz w miesiącu: pobranie zbioru, budowa `hashes.bin`/`index.bin`, przełączenie przez `rename`), `password-migracje`, `danaco-nexus-password.target`; aplikacja webowa to statyczny artefakt podawany przez Caddy z osobnego pochodzenia `password.danaco-nexus.pl` — **bez jednostki** |
| Porty | według rozdziału „Porty składnika”: `+0` 9330 — API i BFF `/api/password/v1/*`, `/health/*`; `+1` 9331 — port wewnętrzny `/api/password/v1/internal/*`, `/metrics`; `+2` 9332 — `nexus-password-breach` (Go; wołany wyłącznie przez API); nasłuch wyłącznie `127.0.0.1`; Caddy kieruje ruch tylko na port `+0` |
| Magazyny | PostgreSQL `nexus_password` (ustawienia, koperty, liczniki, `transfer_log`, `agent_shares`); pliki indeksu wycieków w katalogu danych usługi; **sejf — w serwerze Sync `nexus-one`** |
| Zimny start | PostgreSQL — Valkey szyny — `nexus-identity` — `-migracje` — `-breach` (wczytanie indeksu, gotowy po weryfikacji SHA-256 z `manifest.json`) — `danaco-nexus-password` (`9330/health/ready`) — Caddy; serwer Sync nie jest warunkiem startu API (aplikacja webowa pokazuje „synchronizacja niedostępna”) |
| Rotacja sekretów | klucz HMAC kursorów, klucz sesji BFF, klucz klienta usługi `nexus-password-service`, hasło Valkey; klucze szyfrowania sejfu są po stronie użytkownika — operator ich nie ma i nie rotuje |
| Swoiste awarie | użytkownik stracił frazę i kod — runbook nie przewiduje odzyskania treści przez operatora (wiedza zerowa, rozdział „Zmiana frazy i odzyskiwanie dostępu”); zgłoszenia kategorii `bezpieczeństwo` zawsze co najmniej `wysoki`; brak aktualizacji zbioru Pwned Passwords — aktywny ostatni poprawny zbiór |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
