# Plan wykonawczy — migracja obecnych klientów, danych i witryny (`migracja`)

> **Etap przełączenia (decyzja właściciela 04.10.2026):** cały ten plan wykonuje się dopiero na polecenie właściciela, po testach Nexus 2.0 na `test.danaco-nexus.pl`. Do tego czasu obecny system działa bez zmian, a kroki `migracja.*` są poza harmonogramem i sumą planu głównego (`plan-wykonawczy-nexus.md` rozdz. 7). Dni w tym pliku pochodzą z poprzedniej wersji harmonogramu i zostaną przeliczone przy uruchomieniu etapu.

| Pole | Wartość |
|---|---|
| Dokument | `plan-wykonawczy-migracja.md` (para: `architektura-migracja.md`) |
| Składnik | `migracja` — skrypty, mapy danych, raporty zgodności i przekierowania przenoszące konta, poświadczenia, płatności, pocztę, pliki, rozmowy i adresy publiczne z Nexus AI, Nexus Mail, Nexus One i `danaco-nexus-pl` do Nexus 2.0; temat r10 |
| Repozytorium | `DanacoGroup/nexus-platform`, katalog `migrations/` (pakiet `nexus_migracje`, polecenie `nexus-migracje`); bez osobnego repozytorium (decyzja DW-01) |
| Pozycja w tabeli składników | `n = 6` (`architektura-nexus.md` rozdz. 0.3); wartości — `architektura-migracja.md` rozdz. 0 |
| Warstwa | fundament (warstwa 1): Nexus Home, tożsamość, platforma, płatności, system projektowy, witryna, migracja |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne i oznaczenia

Plan stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `architektura-nexus.md` (rozdz. 0.4 i zał. A); wartości składnika podaje `architektura-migracja.md` rozdz. 0. Numeracja rozdziałów jest wspólna dla pary plików: rozdziały 3, 4.2, 4.4 i 4.5 są w tym pliku, pozostałe — w architekturze. Kroki mają identyfikatory `migracja.01` … `migracja.23`; zależności od innych planów zapisano identyfikatorami ich kroków (`architektura-nexus.md` rozdz. 0.5).

## 1. Plan w skrócie: nakład, kolejność, zależności

| Pozycja | Wartość |
|---|---|
| Nakład | 33 osobodni (`migracja.01`–`migracja.23`, rozdz. 3.1), z rezerwą 15%: 38; skrypt `migrations/tozsamosc` liczony w `tozsamosc.10`, narzędzia składników i ich testy — w planach właścicieli (rozstrzygnięcie 17) |
| Okna | O1 (tożsamość i płatności: `tozsamosc.10`, `platnosci.P18`, profil Home), O2 (poczta i kalendarze: `mail.13`, `calendar.13`, MX `nexus.mail.pl`), O3 (chmura, AI, strony, witryna: `cloud.22`, `agent-nexus.22`, `memory.15`, `ai.16`, `agents.12`, `workspace.16`, `builder.19`, `witryna.17`); rekomendacja: niedziele 03:00–05:00 co 7 dni (W12) |
| Repozytorium | `DanacoGroup/nexus-platform`, katalog `migrations/` |
| Potok wydań | bramka `nexus-platform` (Python 3.12, `.python-version` = `3.12`) → przedsionek składnika `platform` (próba A na danych syntetycznych) → produkcja wewnętrzna → przypięcie w `components.lock.json` → przedsionek ekosystemu (próby A i B) → produkcja; każde okno uruchamia skrypty z przypiętej wersji artefaktu |
| Zależności krytyczne | `tozsamosc` (`tozsamosc.04`, `tozsamosc.05`, `tozsamosc.08`–`tozsamosc.11`, `tozsamosc.16`, `tozsamosc.17`, `tozsamosc.21`), `platnosci` (`platnosci.P04`, `platnosci.P15`, `platnosci.P17`, `platnosci.P18`), `home` (`home.03`, `home.04`, `home.12`), `platforma` (`platforma.E12`, `platforma.E15`, `platforma.E19`, `platforma.E28`; `platforma.W04`, `platforma.W11`, `platforma.W12`), `witryna` (`witryna.09`, `witryna.15`–`witryna.17`), aplikacje Free i usługi Premium (narzędzia migracji), moduły r15 (`r15.08`, `r15.14`) |

## 3. Plan wykonawczy

### 3.1 Kroki

Nakład liczony bez podwójnego liczenia z planami właścicieli: skrypt `migrations/tozsamosc` jest w `tozsamosc.10`, narzędzia składników i ich testy — w planach `tozsamosc`, `platnosci`, `home`, aplikacji Free i usług Premium; tu — orkiestracja, skrypt profilu Nexus Home, raporty, próby i okna.

| Nr | Zakres | Zależność od kroków innych składników | Kryterium ukończenia (maszynowe) | Osobodni |
|---|---|---|---|---|
| `migracja.01` | Szkielet `nexus-platform/migracje`: CLI, `zrodla.py` (tylko odczyt), `narzedzia.py`, `raport.py`, `przebiegi`, `event_outbox`, testy; Python 3.12.14 | `platforma.W03`, `platforma.W04` (repozytorium `nexus-platform` z bramką) | `pytest migracje -q` zielone (≥ 30 testów); `test_zrodlo_tylko_odczyt` (INSERT → SQLSTATE 25006); `test_raport_bez_tresci` (0 dopasowań wzorca adresu e-mail w raportach); kontrola wersji interpretera bramki zielona (`python --version` = 3.12.14); bramka `nexus-platform` zielona | 2 |
| `migracja.02` | Skrypt `inwentarz` (wszystkie źródła z rozdz. 2.3) | krok `migracja.01` | na produkcji kod wyjścia 0, raport przechodzi `jsonschema`; liczności równe tabelom 2.3 albo różnica opisana w raporcie | 2 |
| `migracja.03` | Generator danych syntetycznych o kształcie z inwentarza (konta, sesje, klucze `nxd_`, rozmowy, pliki, kredyty, ustawienia, konta Nextcloud z plikami, skrzynki) | krok `migracja.02` | `nexus-migracje syntetyczne --wg raport-inwentarz.json` tworzy bazę przedsionka z licznościami ×10; test porównuje liczności | 1,5 |
| `migracja.04` | Raport zgodności i E2E dla wspólnego skryptu `migrations/tozsamosc/przenies.py` + `sprawdz.py` (autor skryptu: `tozsamosc.10`): konta, `password_credentials`, konto operatora, organizacje i członkostwo z wierszami `event_outbox` (2.4.2, 2.4.9); mapa `ustawienia` kont dla kroków `migracja.07`, `migracja.23` | `tozsamosc.04` (model A.5), `tozsamosc.10` (skrypt); `platforma.E12` (rola `nexus_identity_migrator`) | `sprawdz.py` na przedsionku: konta źródło = `accounts`, `sha256` skrótów źródło = cel; wiersze `event_outbox` `identity.account.created` z `method=migration` = liczba kont; E2E Playwright: logowanie kontem zmigrowanym starym hasłem → `id_token.sub` = `portal_users.id`; konto operatora → `sub` = `…a1`, `kind=operator`; drugie wykonanie: 0 nowych wierszy | 1 |
| `migracja.05` | Raport i E2E sesji i urządzeń: `sessions` + `portal_sessions` → `browser_sessions`, `device_tokens` → `device_keys`, `oidc_*` → `devices`/`token_families`/`refresh_tokens`, kolejka usunięć Sync → `deletions` + `deletion_receipts` | krok `migracja.04`; `tozsamosc.10`; `architektura-tozsamosc.md` D34 (dawne ciasteczka), D27 (nazwa ciasteczka) | `sprawdz.py`: ważne sesje źródło = `browser_sessions`; aktywne klucze źródło = `device_keys` z `revoked_at IS NULL`; każdy `refresh_tokens.token_hash` z `oidc_refresh` obecny; liczba zdarzeń `identity.session.revoked` z `reason=migration` = 0; brak kolumny `compat_until` w `device_keys` (`information_schema.columns`); E2E: przeglądarka testowa z ciasteczkiem `nexus_portal` sprzed okna → `GET /api/identity/v1/sessions/current` 200 bez ponownego logowania i ustawione ciasteczko dostawcy o nazwie z `openapi.json` przypiętej wersji (dziś `__Host-nexus_id`); `curl -H 'Authorization: Bearer nxd_<klucz testowy>' /api/conversations` → 200 po oknie i po O1 + 31 dni na przedsionku z przesuniętym zegarem (klucz ważny do warunku `architektura-tozsamosc.md` rozdz. B.4 W7); wpis kolejki: potwierdzeniem jest tylko `receipts/one` (test) | 0,5 |
| `migracja.06` | Klienci OIDC i test Nexus One (sprawdzenie `clients.json` `nexus-identity` wobec `oidc/klienci.py`; klient `nexus-platform-migrations-service` bez zakresów identity) | `tozsamosc.05` | `nexus-migracje klienci-oidc --proba`: 2 klienci Nexus One, `redirect_uri` identyczne; `nexus-platform-migrations-service` ma dokładnie zakresy `nexus.billing.internal` i `nexus.<id>.internal` (0 zakresów `nexus.identity.internal`), `enabled=false`; `/.well-known/openid-configuration` z `nexus-identity` ma `issuer = https://danaco-nexus.pl`; przepływ PKCE dla `nexus-one-desktop` na przedsionku → token przyjęty przez Sync przedsionka (`nexus-token.guard.ts`) | 0,5 |
| `migracja.07` | Skrypt `platnosci`: trasy importu `architektura-platnosci.md` część P rozdz. 6 (`cele.py`), sprawdzenie istnienia kont rolą migracji identity, `shadow-compare`, `stripe-metadata`; raport zgodności 2.4.3; mapa `plany.json` | `platnosci.P04` (trasy importu), `platnosci.P15` (7 dni cienia), `platnosci.P17` (wydanie), `platnosci.P18`; `solutions/14-r14.md`: `plany.json` | raport: subskrypcje kont istniejących (stan ≠ `brak`) źródło = cel; `GET /api/billing/v1/internal/import/summary` zgodny z raportem; dla każdego konta `saldo` = `credit_balances.balance` = `Σ credit_ledger.delta`; jeden wpis `opening_balance` na konto; ruchy kont istniejących = wiersze `credit_ledger_history`; osierocone wykazane licznością i sumą; trasy importu z `dry_run` → 0 błędów; `shadow-compare` = 0 różnic; test webhooka Stripe w trybie testowym na nowy adres → 200 i brak podwójnego skutku dla zdarzenia już w `stripe_events` | 1 |
| `migracja.08` | Skrypt `chmura`: mapa `owner_id` → `sub`, raport przed/po, stan `nad_limitem`, pliki rozmów do `Nexus AI/`, orkiestracja `cloud.22` | `architektura-cloud.md` `cloud.22` | liczba plików i suma bajtów `files/` każdego konta przed = po; `occ user:list` bez `admin` z plikami klienta; `sha256` 33 plików rozmów zgodne; E2E: konto Free z plikami — wysyłka pliku → 507, pobieranie → 200, baner propozycji planu; logowanie do Nexus Cloud sesją `nexus-identity` → 200 | 1,5 |
| `migracja.09` | Skrypt `kalendarze-kontakty`: wywołanie `nexus-calendar-migrate` (CalDAV/CardDAV → JMAP, notatki) | `architektura-calendar.md` `calendar.13` | liczba obiektów VEVENT i vCard źródło = cel; zbiór `UID` identyczny; zapis CalDAV Nextcloud po oknie → 403 | 1 |
| `migracja.10` | Skrypt `poczta` (adopcja Stalwarta przez plan Nexus Mail, rejestracja domen, DKIM, skrzynek; IMAP-sync dla OVH, jeśli dotyczy) | `architektura-mail.md` `mail.10` (próba), `mail.13` (przełączenie) | `GET /v1/domains` → 2 domeny `verified`; liczba kont Stalwarta = `mailboxes` + konta usługowe; dla każdej skrzynki liczba wiadomości IMAP (`STATUS … (MESSAGES)`) przed = po; E2E: wysyłka z konta testowego na zewnętrzną skrzynkę → `dkim=pass spf=pass dmarc=pass`; odbiór z zewnątrz na `@nexus.mail.pl` po zmianie MX | 3 |
| `migracja.11` | Skrypt `agent-i-pamiec`: orkiestracja `agent-nexus.22`, `memory.15`, `ai.16`, `agents.12`; reguła Free (tylko odczyt i eksport) | `architektura-agent-nexus.md` `agent-nexus.22`, `architektura-memory.md` `memory.15`, `architektura-ai.md` `ai.16`, `architektura-agents.md` `agents.12` | liczności 7/274/23/40 (według inwentarza w oknie) źródło = cel; E2E: konto Premium widzi przeniesioną rozmowę i kontynuuje ją nowym przebiegiem na Agent SDK z historią z `messages`; raport narzędzia: z `claude-profil` przeniesione wyłącznie pliki `.jsonl` (0 plików konfiguracji i poświadczeń kont CLI); konto Free → 402 z `type …/wymagany-premium` przy nowym przebiegu, 200 dla odczytu rozmowy i eksportu ZIP | 1,5 |
| `migracja.12` | Skrypt `strony-i-kod`: orkiestracja `builder.19`, `workspace.16` | `architektura-builder.md` `builder.19`, `architektura-workspace.md` `workspace.16` | `sha256` drzew zgodne; `git fsck` 0 błędów dla projektów z historią; strona klienta pod nowym adresem hostingu: ten sam `sha256` HTML co przed | 1 |
| `migracja.13` | Skrypty `nexus-one` i `nexus-mail-konta` (warunki blokujące) oraz kontrola celu kolejki usunięć Sync | `architektura-tozsamosc.md` rozdz. B.4 W6; `tozsamosc.16` (procedura usunięcia) | inwentarz: 0 kont w obu (inaczej kod wyjścia 3 i okno zablokowane); `nexus-migracje nexus-one --sprawdz-schemat`: tabela i kolumny z `mapy/tozsamosc-usuniecia.json` istnieją w schemacie przypiętej wersji `nexus-identity` (`information_schema.columns`), a odbiorca `consumer='one'` jest w `deletion_consumers` — inaczej kod wyjścia 3 | 1 |
| `migracja.14` | Skrypt `przekierowania` i artefakt `caddy/przekierowania-migracji.caddy` (kolumna „Nowy adres” rozwijana z `urls.<etap>.json`; wiersze witryny z `adresy-witryny.json`) | decyzja właściciela (rozstrzygnięcie 18, decyzja D2 — najpóźniej dzień 30); `platforma.K02` (`urls.<etap>.json`); `witryna.09`, `witryna.15` (`adresy-witryny.json`); `platforma.W12` (wydanie); `platforma.E15` (składanie Caddy) | `caddy validate` 0; generacja dla obu wariantów `urls.production.json` (poddomeny, ścieżki) daje dwa artefakty różniące się wyłącznie adresami docelowymi (test `test_tylko_adresy_zalezne_od_wariantu`); 0 adresów docelowych zapisanych w mapie na sztywno (każdy cel B/D zaczyna się od symbolu `{home}`, `{wystawca}`, `{app:<id>}` albo `{hosting:builder}`); `nexus-migracje przekierowania sprawdz --host https://test.danaco-nexus.pl`: 100% wierszy tabeli 4.3 z oczekiwanym kodem (301/308/brak), dokładnie 1 skok, `Location` zgodny, zapytanie zachowane; 0 celów spoza `adresy-witryny.json` dla wierszy witryny | 2,5 |
| `migracja.15` | Komunikaty do klientów (szablony, lista odbiorców ze źródła zamrożona w O1, baner) | `home.07`: miejsce banera w Nexus Home | testy renderu szablonów; kontrola odnośników (wszystkie → 200 na przedsionku); wysyłka próbna do skrzynki testowej → `dkim=pass` | 1,5 |
| `migracja.16` | Próba A na przedsionku ekosystemu (dane syntetyczne): przebieg okna O1 i cofnięcie każdego etapu przed O1; zakres O2 i O3 powtarzany na przedsionku ekosystemu przed tymi oknami po gotowości ich narzędzi (`plan-wykonawczy-nexus.md` rozdz. 12, P8) | kroki `migracja.01`–`migracja.07`, `migracja.13`–`migracja.15`, `migracja.23`; `platforma.W11` (przedsionek ekosystemu); dla O2: `migracja.09`, `migracja.10`; dla O3: `migracja.08`, `migracja.11`, `migracja.12` | wszystkie raporty zgodności 100%; E2E logowania, poczty (wysyła i odbiera w strefie testowej), chmury, agenta zielone; po cofnięciu testy dymne starego systemu zielone | 2 |
| `migracja.17` | Próba B na kopii produkcji w przedsionku ekosystemu — **tylko po zatwierdzeniu P-C5** (dotyczy też „przebiegu próbnego na kopii przedsionka” `tozsamosc.10`) | krok `migracja.16` | jak w kroku `migracja.16`, na danych z kopii; kopia usunięta po próbie (wpis w `punkty_cofniecia.usunac_po`, kontrola `find` = 0) | 1,5 |
| `migracja.18` | Okno O1 (4.2.1): `tozsamosc.10` (z przełączeniem Nexus AI na klienta `nexus-ai-web`, `tozsamosc.09`) + `migracja.04`, `migracja.05`, `migracja.06`, `migracja.13`, `migracja.23` + `platnosci.P18` (`migracja.07`) + przekierowania konta | krok `migracja.16` (krok `migracja.17`, jeśli zatwierdzona); `tozsamosc.11` (wydanie identity); `platnosci.P15` (7 dni cienia), `platnosci.P17` (wydanie); `home.12`; `platforma.W12` | raporty kroków `migracja.04`–`migracja.07`, `migracja.13`, `migracja.23`: 100%; okno identity ≤ 5 min (dziennik); E2E logowania kontem zmigrowanym na produkcji; Nexus One: `/.well-known/openid-configuration` bez zmian (`issuer`, `jwks_uri`); webhook Nexus AI → 410; **licznik zdarzeń `identity.account.created` z `method=migration` opublikowanych w oknie = liczba kont przeniesionych z raportu kroku `migracja.04`** (zapytanie do dziennika szyny zdarzeń, `solutions/04-r04.md`, po `type` i `data.method`); dla każdego skryptu okna jedno `platform.migration_step.completed` z `window="O1"`, `compliant=true` i `report_sha256` równym `sha256` raportu zapisanego w `migracje.przebiegi`; klient `nexus-platform-migrations-service` po oknie `enabled=false` | 1 |
| `migracja.19` | Okno O2: `mail.13`, `calendar.13`, `migracja.09`, `migracja.10`, MX `nexus.mail.pl` | krok `migracja.18` + blokady Z1–Z3 usunięte | raporty kroków `migracja.09`–`migracja.10`: 100%; poczta odbiera (z zewnątrz → `@nexus.mail.pl` i `@danaco-nexus.pl`) i wysyła (`dkim=pass`); `dig MX nexus.mail.pl @1.1.1.1` → `mail.danaco-nexus.pl` | 1 |
| `migracja.20` | Okno O3: `cloud.22`, `agent-nexus.22`, `memory.15`, `ai.16`, `builder.19`, `workspace.16`, `agents.12`; `migracja.08`, `migracja.11`, `migracja.12`; witryna = `witryna.17` (tylko z `akceptacja.json`) | krok `migracja.19`; `witryna.16` i akceptacja właściciela | raporty kroków `migracja.08`, `migracja.11`, `migracja.12`: 100%; przekierowania 100% (`sprawdz` na produkcji); `curl -sI https://danaco-nexus.pl/` → 200 z nagłówkiem CSP wpisu `website`; Lighthouse SEO witryny ≥ 95 | 1,5 |
| `migracja.21` | Podwójne działanie i obserwacja 14 dni: `nexus-migracje uzgodnij` raz na dobę | kroki `migracja.18`–`migracja.20` | 14 kolejnych raportów dobowych bez rozbieżności; 0 błędów 5xx z tras `/api/*` podawanych przez proxy w dziennikach Caddy | 2 |
| `migracja.22` | Wygaszenie: źródła w trybie tylko do odczytu, potem usunięcie po decyzji W9; klucze `nxd_` po warunku `architektura-tozsamosc.md` rozdz. B.4 | krok `migracja.21`; `r09.12` (klienci natywni) dla `nxd_` | `REVOKE INSERT, UPDATE, DELETE` na tabelach źródłowych potwierdzone zapytaniem `has_table_privilege` = false; `nexus-mail-accounts` wyłączony (`systemctl is-active` → inactive); trasy `/api/*` Nexus AI po warunku `architektura-tozsamosc.md` rozdz. B.4 → 410 (`curl`) | 1,5 |
| `migracja.23` | Skrypt `profil-i-ustawienia`: `company` → `account_profile`, `ustawienia_konta` → `shared_preferences`/`app_settings` (mapa `ustawienia-home.json`), `onboarding_state` | `home.04` (profil i preferencje); `platforma.E12` (rola `nexus_home_migrator`) | skrypt `migrations/home/przenies.py` rolą `nexus_home_migrator`; liczba kont z `account_profile` = liczba kont; dla każdego klucza `POLA` obecnego w źródle wartość w celu zgodna z mapą (test na danych syntetycznych z wszystkimi kluczami); `GET /api/home/v1/preferences` konta zmigrowanego → `theme` jak źródło | 1 |
| | **Razem** | | | **33** (z rezerwą 15%: **38**) |

Skrypt `migrations/tozsamosc/{przenies,sprawdz}.py` jest wspólnym artefaktem liczonym w `tozsamosc.10`; plan migracji wykonuje na nim raport zgodności, E2E i mapowanie organizacji (kroki `migracja.04`–`migracja.06`, razem 2 osobodni). Podział nakładu na kamienie planu całości: `migracja.01`–`migracja.20` i `migracja.23` — 29,5 osobodnia; `migracja.21`–`migracja.22` (po O3) — 3,5 osobodnia.

### 3.2 Ryzyka

| Ryzyko | Skutek | Ograniczenie |
|---|---|---|
| Przybywa kont i danych między inwentarzem a oknem | raport niezgodny w oknie | `--potwierdz <skrót planu>` wymusza próbę tuż przed wykonaniem; inwentarz T-7, T-1, T-0 |
| Klienci natywne (Android, Nexus Desktop, rozszerzenie) mają zapisane `danaco-nexus.pl` i klucz `nxd_` | utrata dostępu po przełączeniu | brak przekierowań dla `/api/*` (proxy); klucze `nxd_` ważne do zakończenia r09 (`architektura-tozsamosc.md` rozdz. B.4); wygaszenie dopiero przy 0 aktywnych w 30 dni |
| Nexus One ma wbudowanego wystawcę i adresy powrotu | przeglądarka przestaje logować | wystawca, `/.well-known/*`, `/oauth/*` bez zmian i bez przekierowań (identity na hoście `danaco-nexus.pl` w obu wariantach adresów — `architektura-design.md` rozdz. 4.3) |
| Adopcja Stalwarta zmienia obiekty planu (nasłuchy, limity, DKIM) | przerwa w poczcie | plan Nexus Mail na przedsionku z `apply --dry-run` wobec eksportu planu produkcji (`mail.10`); okno O2; P-C2 |
| `MX nexus.mail.pl` na OVH — nieznane skrzynki | utrata poczty klientów OVH | blokada Z2: inwentarz OVH przez właściciela przed O2; przy skrzynkach — `imapsync` i 48 h podwójnego odbioru |
| Wspólne konto Stripe z innymi produktami | przypisanie cudzych zdarzeń | filtr `metadata.nexus_sub` / `uzytkownik` i `client_reference_id` w postaci UUID (`architektura-platnosci.md` część P rozdz. 6: zdarzenia obce → `skipped`) |
| Przełączenie domeny witryny z niepełną treścią (powtórka Z31) | utrata treści i pozycji | warunek: raport porównania 1:1 i `akceptacja.json` właściciela przed O3 (`architektura-witryna.md` rozdz. 11; pamięć właściciela „Rozdział witryny tylko 1:1”) |
| Decyzja właściciela: ścieżki zamiast poddomen | inne adresy docelowe | zmienia się wyłącznie `urls.production.json` (wariant ścieżek podany w 4.3); mapa, generator, test i wiersze witryny bez zmian |
| Przebieg agenta w toku w chwili okna | niespójna historia | warunek wejścia `runs` w toku = 0; wstrzymanie przyjmowania nowych przebiegów na czas O3 |
| Kolejka usunięć Sync uznaje 404 za sukces (audyt 06) | dane usuniętego konta zostają | krok `migracja.05`: potwierdzeniem jest tylko `receipts/one`, wpis przeniesiony do `deletion_receipts` |
| Narzędzia usług Premium bez trybu próbnego albo raportu w formacie 2.6 | brak raportu zgodności 100% | wymóg 2.5.2 w kryteriach kroków usług Premium (R11); bez trybu próbnego okno O3 nie startuje |

### 3.3 Blokady zewnętrzne

| Id | Blokada | Kto | Wpływ |
|---|---|---|---|
| Z1 | DNS strefy `nexus.mail.pl` (OVH): MX → `mail.danaco-nexus.pl`, `_dmarc` z `rua`, `mta-sts.`, `autoconfig.`, rekordy DKIM `r202609`/`e202609` | właściciel (poświadczenia `/etc/danaco/ovh.env`, operacja przez `ustaw-dns.py`) | O2 |
| Z2 | Wykaz skrzynek `@nexus.mail.pl` w usłudze poczty OVH (MX Plan) i decyzja o ich losie | właściciel (panel OVH) | O2; przy skrzynkach — hasła albo dostęp administratora do `imapsync` |
| Z3 | PTR IPv6 dla adresu poczty (dziś brak AAAA; trasa `mx` `v4Only`) | właściciel (OVH) | nie blokuje O2; blokuje wysyłkę po IPv6 |
| Z4 | Stripe: zmiana adresu webhooka na `nexus-billing` (`/api/billing/v1/webhooks/stripe`), sekret podpisu | właściciel (panel Stripe) | O1 (`platnosci.P18`; dziś 0 klientów Stripe — wpływ tylko na nowe zakupy) |
| Z5 | DNS dla poddomen z decyzji adresów (`home.`, `<id>.`, `<id>.test.`) i certyfikaty (HTTP-01 na nazwę — `architektura-platforma.md` część E, sprawa 6) | właściciel | krok `migracja.14`, `migracja.O01` (`home.`), O2 (`mail.` — istnieje), O3 (pozostałe) |
| Z6 | Nowe wersje klientów natywnych w sklepach (Google Play, Microsoft Store) | `solutions/09-r09.md`, konta sklepów właściciela | krok `migracja.22` (wygaszenie `nxd_`), bez terminu narzuconego przez migrację |

### 3.4 Wydanie

Skrypty i artefakt Caddy są częścią `nexus-platform`: bramka jakości (Python 3.12.14, lint, typy, testy z kroku `migracja.01`, gitleaks, osv) → przedsionek repozytorium (próba A na danych syntetycznych) → produkcja wewnętrzna (artefakt `nexus-platform` w wersji `<RRRRMMDD>-<GGMMSS>-<commit>`) → budowa `nexus-home` przypina wersję w `components.lock.json` → przedsionek ekosystemu (próby A i B) → produkcja publiczna. Każde okno uruchamia skrypty i narzędzia składników z przypiętych wersji artefaktów, nie z kopii roboczych (`przebiegi.wersja_artefaktu`). Cofnięcie przekierowań = poprzednia wersja artefaktu `nexus-platform` (bez kopii pliku Caddy).

---

## 4. Okna, komunikacja i skrypty migracji

### 4.2 Kolejność, okna, podwójne działanie, punkty bez powrotu, cofnięcie

Kolejność zależności: `nexus-identity` → `nexus-billing` → `nexus-home` (profil i ustawienia) → (`nexus-mail`, `nexus-calendar`, `nexus-contacts`) → (`nexus-cloud`, `nexus-one`) → (`nexus-agent`, `nexus-ai`, `nexus-memory`, `nexus-agents`, `nexus-workspace`, `nexus-builder`) → witryna.

```mermaid
flowchart LR
  W["tozsamosc.01–11: identity na przedsionkach,<br/>wydanie do produkcji wewnętrznej"] --> P["Próba A / B<br/>przedsionek ekosystemu"]
  C["platnosci.P15: cień 7 dni"] --> O1
  P --> O1["O1: tozsamosc.10 + platnosci.P18<br/>+ profil Home, przekierowania konta"]
  O1 --> O2["O2: mail.13, calendar.13,<br/>MX nexus.mail.pl"]
  O2 --> O3["O3: cloud.22, agent-nexus.22, memory.15,<br/>ai.16, builder.19, workspace.16,<br/>witryna.17"]
  O3 --> D["podwójne działanie 14 dni<br/>uzgodnienie dobowe"]
  D --> X["wygaszenie źródeł;<br/>nxd_ po r09"]
```

#### 4.2.1 Okna powiązane z krokami planów właścicieli (jedno okno = jeden wpis w `plan-wykonawczy-nexus.md`)

Kroki innych planów podano identyfikatorami z planów właścicieli; powiązanie okien z harmonogramem całości — `plan-wykonawczy-nexus.md`.

| Okno | Kroki migracji | Kroki innych planów wykonywane w tym oknie | Warunki wejścia (kroki zakończone przed oknem) |
|---|---|---|---|
| O1 | `migracja.18` (wykonanie `migracja.04`–`migracja.07`, `migracja.13`, `migracja.23`; przekierowania konta z `migracja.14`) | **`tozsamosc.10`** (przeniesienie danych identity, przełączenie Nexus AI na klienta `nexus-ai-web` — `tozsamosc.09`), **`platnosci.P18`** (przełączenie Stripe: import końcowy, `nexus_sub`, adres webhooka) | `tozsamosc.11` (wydanie identity do produkcji wewnętrznej); `platnosci.P15` (cień 7 dni, 0 różnic), `platnosci.P17` (wydanie); `home.12` (`/organization/join`, `POST /share-target` — cele tabeli 4.3 B) i wdrożenie Nexus Home; `platforma.W12` (promocja publiczna i cofnięcie) |
| O2 | `migracja.19` (wykonanie `migracja.09`, `migracja.10`) | **`mail.13`** (przełączenie produkcji poczty), **`calendar.13`** | O1 zamknięte; Z1–Z3; `mail.10` (próba adopcji) |
| O3 | `migracja.20` (wykonanie `migracja.08`, `migracja.11`, `migracja.12`; przekierowania aplikacji i witryny z `migracja.14`) | **`cloud.22`**, **`agent-nexus.22`**, `memory.15`, `ai.16`, `agents.12`, `workspace.16`, `builder.19`, **`witryna.17`** (akceptacja `akceptacja.json` i przełączenie witryny) | `witryna.16` (porównanie 1:1 przekazane) i akceptacja właściciela; `platforma.E15` (Caddy z jednego źródła) |
| po O3 | `migracja.21`, `migracja.22` | wygaszenie `nexus-mail-accounts` i kont `nexus-account` (`tozsamosc.21`); wygaszenie `nxd_` według warunku B.4 W7 | 14 dni zgodnych raportów `uzgodnij`; `r09.12` |

Poza oknami: `tozsamosc.01`–`tozsamosc.11` przechodzą zwykłym wydaniem do produkcji wewnętrznej przed O1; do okna `nexus-identity` działa wyłącznie na przedsionkach, a produkcję obsługuje dostawca OIDC Nexus AI (`architektura-tozsamosc.md` D23) — bez przerwy dla Nexus One. `platnosci.P15` (tryb cienia 7 dni) kończy się przed O1.

| Okno | Termin (rekomendacja) | Przerwa dla klientów | Tryb podwójnego działania |
|---|---|---|---|
| O1 | niedziela 03:00–05:00 czasu polskiego najbliższa dniowi 102–103 harmonogramu (`plan-wykonawczy-nexus.md` 7.2) | `/oauth/token` 503 przez ≤ 5 min (Chromium ponawia — ADR-0050 pkt 5); zakupy wstrzymane do zakończenia `platnosci.P18` (strona „prace serwisowe” dla `/api/billing/v1/checkout-sessions`) | `nexus-identity` na własnej bazie jedynym źródłem kont i sesji; aplikacja Nexus AI działa dalej jako klient `nexus-ai-web` (`tozsamosc.09`) i przyjmuje `nxd_` przez `nexus-identity-client`; stare tabele kont tylko do odczytu |
| O2 | niedziela 03:00–05:00 najbliższa dniowi 127,5–128,5 harmonogramu (co najmniej 7 dni kalendarzowych po O1, W12) | wysyłka i IMAP ok. 15 min; odbiór kolejkowany przez serwery nadawców | Stalwart jeden (na miejscu); przez 48 h od zmiany MX OVH nadal odbiera — `imapsync` co 15 min z OVH do Stalwarta (tylko gdy Z2 wykaże skrzynki) |
| O3 | niedziela 03:00–05:00 najbliższa dniowi 154,5–156 harmonogramu (co najmniej 7 dni kalendarzowych po O2) | moduły AI i chmura ok. 60 min; przyjmowanie przebiegów agenta wstrzymane | Nexus AI w trybie tylko do odczytu dla rozmów przez 14 dni (odczyt starej historii przez proxy), zapis w `nexus-agent` |

Punkty bez powrotu (po nich cofnięcie wymaga osobnej operacji odwrotnej, nie tylko przełączenia ruchu):

| Id | Punkt | Kiedy | Dlaczego bez powrotu |
|---|---|---|---|
| P1 | pierwsze zmiany kont w `nexus_identity` (nowe konto, zmiana hasła, nowe urządzenie) po O1 | O1 + ok. 1 h | stara baza nie zna tych zmian; cofnięcie po P1 wymaga skryptu odwrotnego `tozsamosc --odwrotnie` (eksport zmian z `nexus_identity` do tabel kont bazy `nexus`, z których korzysta dostawca OIDC Nexus AI) — przygotowany i sprawdzony w próbie A |
| P2 | pierwsze zakupy przez webhook `nexus-billing` | po Z4 (`platnosci.P18`) | zdarzenia Stripe trafiają tylko do nowej księgi; cofnięcie = odtworzenie zdarzeń z `stripe_events` w starym punkcie webhooka |
| P3 | zastosowanie planu Nexus Mail na produkcyjnym Stalwarcie | O2 (`mail.13`) | plan zmienia obiekty konfiguracji w RocksDB; cofnięcie tylko z P-C2 |
| P4 | zmiana MX `nexus.mail.pl` z OVH | O2 | poczta odebrana po zmianie jest tylko w Stalwarcie; powrót MX możliwy, ale bez przeniesienia tej poczty do OVH |
| P5 | zapis pierwszych rozmów i plików w `nexus-agent`/`nexus-cloud` po O3 | O3 + ok. 1 h | Nexus AI jest już tylko do odczytu |
| P6 | wygaszenie źródeł (krok `migracja.22`) | O3 + 28 dni kalendarzowych i decyzja W9 | usunięcie tabel źródłowych jest nieodwracalne |

Cofnięcie na każdym etapie:

| Etap | Przed punktem bez powrotu | Po punkcie bez powrotu |
|---|---|---|
| O1 | ruch `/.well-known/*`, `/oauth/*`, `/zaloguj*` z powrotem do dostawcy OIDC Nexus AI (poprzednia wersja artefaktu Caddy), Nexus AI z powrotem na własne logowanie; tabele kont z powrotem do zapisu (`GRANT`); sesje i klucze działają (te same skróty w obu miejscach); `nexus-billing`: adres webhooka z powrotem na Nexus AI (Z4), punkt Nexus AI z 410 na 200 | `tozsamosc --odwrotnie`, potem jak obok; P2 — zdarzenia z `stripe_events` odtwarzane w Nexus AI; Nexus One: brak zmian (wystawca i JWKS te same) |
| O2 | przywrócenie planu Stalwarta z repozytorium `nexus-ai/deploy/poczta` (`zastosuj.sh` — `architektura-mail.md` zachowuje go jako punkt cofnięcia do końca obserwacji) | P3: przywrócenie P-C2 (zatrzymany Stalwart, podmiana katalogu `/danaco/poczta/dane`); P4: przywrócenie MX OVH (`ustaw-dns.py` poprzedni etap), poczta z okresu zostaje w Stalwarcie i jest udostępniana klientom przez IMAP |
| O3 | Caddy: poprzednia wersja artefaktu (moduły wracają do Nexus AI); Nexus AI z powrotem do zapisu; konta Nextcloud: przywrócenie `quota` z raportu kroku `migracja.08` (`occ user:setting … quota`) | P5: eksport nowych rozmów z `nexus-agent` do formatu `conversations`/`messages` (`agent-i-pamiec --odwrotnie`, wymóg do `agent-nexus.22`); baza `nexus_cloud_nextcloud` — z P-C3 |
| witryna (`witryna.17`) | Caddy: poprzednia wersja artefaktu (portal aplikacji podaje wszystkie dawne strony); cofnięcie produkcji publicznej przez budowę `nexus-home` z poprzednim przypięciem (`architektura-witryna.md` rozdz. 10.4); przekierowania z `Cache-Control: no-cache` przez pierwsze 4 tygodnie | — |

Punkty cofnięcia — **każdy wymaga zatwierdzenia właściciela** (zasada: kopie tylko w zatwierdzonej automatyzacji albo jako punkt cofnięcia w planie). Bez zatwierdzenia dany etap korzysta wyłącznie z cofnięcia „przed punktem bez powrotu” z tabeli wyżej, a odpowiedni punkt bez powrotu nie jest przekraczany do czasu decyzji.

| Id | Co | Kiedy | Rozmiar (dziś) | Miejsce | Usunięcie | Zatwierdzenie |
|---|---|---|---|---|---|---|
| P-C1 | zrzut logiczny bazy `nexus` (`pg_dump -Fc`) | tuż przed O1 | ok. 13 MB | `/danaco/nexus/aplikacja/kopie/<data>-migracja/nexus.dump` (0600) | po P6 | **wymagane — właściciel** |
| P-C2 | migawka magazynu Stalwarta (`/danaco/poczta/dane` przy zatrzymanym serwerze) i eksport planu | tuż przed P3 | ok. 12 MB | jak wyżej, `stalwart-dane.tar.zst` | O2 + 28 dni | **wymagane — właściciel** (ten sam punkt wskazuje `architektura-mail.md`) |
| P-C3 | zrzut bazy `nextcloud` (`pg_dump -Fc`) | tuż przed O3 | ok. 22 MB | jak wyżej, `nextcloud.dump` | O3 + 28 dni | **wymagane — właściciel** |
| P-C4 | eksport stanu Stripe (lista klientów i subskrypcji z `metadata.nexus_sub`/`uzytkownik`; odczyt przez `nexus-billing`, bo migracja nie zna klucza Stripe — `architektura-platnosci.md` część P U8) | tuż przed O1 | dziś 0 obiektów | jak wyżej, JSON | po P6 | **wymagane — właściciel** (pominięty, gdy 0 obiektów) |
| P-C5 | kopia danych produkcji do przedsionka ekosystemu na próbę B i na przebieg próbny `tozsamosc.10` (bazy `nexus`, `nextcloud`, drzewa `uzytkownicy/`) | T-3 | ok. 380 MB | baza `nexus_przedsionek_migracja`, katalog przedsionka | po próbie B (ten sam dzień) | **wymagane — właściciel**; bez zgody tylko próba A na danych syntetycznych (dotyczy też `tozsamosc.10`) |

### 4.4 Komunikacja do klientów

T0 = dzień okna O1; zapowiedzi O2 i O3 liczone od dnia każdego okna (`solutions/10-r10.md` D-r10-13). Kanały: e-mail z `noreply@danaco-nexus.pl` (Stalwart produkcji, DKIM `r202609`/`e202609`), baner w aplikacji (dziś portal, potem Nexus Home), strona stanu `status.danaco-nexus.pl` (moduł `status`, `solutions/15-r15.md`), odpowiedzi `support@danaco-nexus.pl`. Web Push pominięty (`push_subscriptions` = 0). Odbiorcy: konta aktywne ze źródła z rodzajem odpowiadającym `kind=regular` (dziś 2 konta portalu; konto operatora poza listą; konta `trial` pominięte). Migracja nie ma zakresu identity, więc skrypt `komunikaty` czyta listę i adresy ze źródła tylko do odczytu (`portal_users`, stan zamrożony w O1 i zapisany jako identyfikatory w `migracje.mapowania`, rodzaj `account`), co obejmuje wszystkie wysyłki migracji od T0 − 14 do T0 + 14 — źródło istnieje do P6 (T0 + 28). Zmiana adresu e-mail w `nexus-identity` po O1 (dziś 2 konta) nie zmienia adresu wysyłki migracji — ryzyko przyjęte. Przypomnienia późniejsze należą do właścicieli danych: o usunięciu danych AI kont Free — `nexus-agent` (retencja `architektura-agent-nexus.md`), o wygaszeniu `nxd_` — `nexus-identity` (`tozsamosc.17`).

| Kiedy | Kanał | Treść kluczowa |
|---|---|---|
| T0 − 14 dni | e-mail + baner | Nexus staje się ekosystemem z kontem Nexus Home; **logowanie bez zmian** (ten sam adres e-mail i hasło, zalogowane przeglądarki zostają zalogowane); nowe adresy aplikacji (`home.danaco-nexus.pl`, `mail.`, `cloud.`, `ai.` …) z przekierowaniem starych; terminy trzech okien prac; co dostaje konto Free (Mail `@nexus.mail.pl` z 50 MB poczty, One, Calendar, Contacts, Password, Wallet, Chat, Search; Cloud i Photos od planu Personal Standard); **asystent AI w planach z Agentem Nexus** |
| T0 − 3 dni | e-mail | przypomnienie okna O1 i godzin; aplikacje na telefonie i komputerze działają dalej bez zmian; nowa wersja przyjdzie z aktualizacją i wtedy wystarczy zalogować się w niej raz |
| T0 (O1) | strona stanu + baner | prace w toku (kilka minut przerwy w logowaniu, zakupy wstrzymane), przewidywany koniec |
| T0 + 1 dzień | e-mail | przełączenie zakończone; konto i plan bez zmian; lista nowych adresów; jeżeli przeglądarka poprosi o logowanie — to samo hasło |
| dzień okna O2 (z zapowiedziami O2 − 14 i O2 − 3) | e-mail (tylko konta ze skrzynką `@nexus.mail.pl`, dziś 0) | poczta działa bez zmian ustawień IMAP/SMTP (`mail.danaco-nexus.pl`), webmail pod `https://mail.danaco-nexus.pl/` |
| dzień okna O3 (z zapowiedziami O3 − 14 i O3 − 3) | e-mail | **Nexus Cloud: pliki od planu Personal Standard (Free bez miejsca na pliki)**; dla kont Free z plikami — zajętość, co działa (odczyt, pobieranie), co zablokowane (nowe pliki) i dwie drogi; dla kont Free z rozmowami — rozmowy zachowane do odczytu i eksportu, nowe rozmowy z asystentem w Nexus Premium, termin usunięcia (sprawa W8) |
| O3 + 150, + 166 i + 179 dni | powiadomienie i e-mail przez `notifier` (zdarzenia przechowania usług Premium, np. `memory.tenant.purge_scheduled`; oś `solutions/13-r13.md` rozdz. 9.4, termin 180 dni — decyzja D24) | przypomnienie eksportu i termin usunięcia (30, 14 i 1 dzień przed) |
| po wydaniu klientów r09 i przed wygaszeniem `nxd_` (krok `migracja.22`) | e-mail (konta z aktywnymi kluczami urządzeń) — wysyła `nexus-identity` (`tozsamosc.18`), treść dostarcza migracja | zaktualizuj aplikację na telefonie i komputerze; stara wersja przestanie łączyć się z kontem w dniu D (data z `r09.12`) |

Treść wiadomości: po polsku, bez nazw technicznych, z przyciskiem „Zaloguj się do Nexus Home” (`{home}/api/home/v1/auth/login`, rozwinięcie z `urls.production.json` jak w 4.3; w wariancie poddomen: `https://home.danaco-nexus.pl/api/home/v1/auth/login`) i odnośnikiem do pomocy (`https://danaco-nexus.pl/pomoc`); stopka z podstawą prawną (informacja o zmianie usługi wg regulaminu) — tekst prawny ustala właściciel (sprawa W10).

### 4.5 Skrypty w `nexus-platform/migracje`

| Skrypt | Wejście (źródło, tylko odczyt) | Wyjście (cel) | Idempotencja | Tryb próbny | Raport zgodności |
|---|---|---|---|---|---|
| `inwentarz` | wszystkie źródła 2.3 | raport JSON | brak zapisu | jedyny tryb | liczności i sumy z 2.3 |
| `syntetyczne` | raport inwentarza | bazy przedsionka ekosystemu | odtwarza od zera (`--zeruj`) | — | liczności ×N |
| `tozsamosc` (`przenies.py` + `sprawdz.py`; kroki `migracja.04`–`migracja.05`) | `portal_users`, `settings`, `sessions`, `portal_sessions`, `device_tokens`, `oidc_*`, `nexus_one_usuniecia_sync`, `grupy*`, `logowania_urzadzenia` | `nexus_identity`: `accounts`, `password_credentials`, `browser_sessions`, `device_keys`, `devices`, `token_families`, `refresh_tokens`, `cloud_app_passwords`, `organizations`, `organization_members`, `event_outbox` (`identity.account.created`, `identity.organization.membership_changed`), `deletions`, `deletion_receipts`, `security_events` | `INSERT … ON CONFLICT (klucz) DO NOTHING`, różnica pól istniejącego wiersza → rozbieżność | tak (transakcja wycofywana) | konta, poświadczenia, sesje ważne, klucze aktywne, rodziny i refresh: źródło = cel; `sha256` skrótów haseł i `token_hash` źródło = cel; konta pominięte z powodem |
| `tozsamosc --odwrotnie` | `nexus_identity` (zmiany po O1) | tabele kont bazy `nexus` (dostawca OIDC Nexus AI) | po `id`, `updated_at` | tak | liczba zmienionych kont, sesji, kluczy |
| `klienci-oidc` | `oidc/klienci.py` (wykaz w kodzie) | — (sprawdzenie `clients.json` `nexus-identity`) | brak zapisu | jedyny tryb | 2 klienci, `redirect_uri` identyczne |
| `platnosci` | `platnosci_*`, `lejek_*`, `grupy*`; `nexus_identity.accounts` (istnienie kont, rola migracji identity w O1) | `nexus-billing` przez trasy `/api/billing/v1/internal/import/*` (`architektura-platnosci.md` część P rozdz. 6) i `stripe-metadata` | trasy `nexus-billing` idempotentne po kluczu źródła (drugi wsad → `skipped`) | tak (`dry_run` tras importu, `GET …/summary`) | subskrypcje kont istniejących; saldo = `credit_balances.balance` = `Σ credit_ledger.delta`; wpis `opening_balance` na konto; ruchy = `credit_ledger_history`; spójność księgi źródła; osierocone (liczność, suma); `shadow-compare` = 0 |
| `profil-i-ustawienia` (krok `migracja.23`) | `portal_users.company`, `ustawienia_konta` | `nexus_home` (rola `nexus_home_migrator`): `account_profile`, `shared_preferences`, `app_settings`, `onboarding_state` | po `sub` (i `app_id`) | tak | konta z profilem = konta; klucze `POLA` zgodne z mapą |
| `chmura` | `oc_*` (odczyt), `uzytkownicy/chmura-konta`, `files` + `uzytkownicy/pliki` | `nexus-cloud` przez `cloud.22` (`occ`), pliki rozmów przez WebDAV | po `uid`, po `files.id` w `mapowania` | tak | liczba plików i bajtów `files/` na konto przed = po; `sha256` plików rozmów; konta `nad_limitem` (liczność) |
| `kalendarze-kontakty` | CalDAV/CardDAV Nextcloud | `nexus-calendar-migrate` → JMAP | po `UID` | tak (`--sprawdz`) | obiekty i zbiór `UID` źródło = cel |
| `poczta` | Stalwart `*/get`, `poczta_skrzynki*`, (OVH IMAP) | control-plane, plan Nexus Mail | po `address` i `domain`; `imapsync` po `Message-ID` | tak (`apply --dry-run`, `imapsync --dry`) | domeny, skrzynki, klucze DKIM; liczba wiadomości na skrzynkę przed = po |
| `agent-i-pamiec` | `conversations`, `messages`, `runs*`, `tool_calls`, `biuro_oczekujace`, `research_*`, `agenci_uzytkownika`, `files`, `claude-profil` | narzędzia `agent-nexus.22`, `memory.15`, `ai.16`, `agents.12` | narzędzia usług Premium (po `id`) | tak (wymóg R11) | rozmowy, wiadomości, przebiegi, zapisy sesji `.jsonl` źródło = cel; `sha256` treści wiadomości per rozmowa; 0 plików konfiguracji i poświadczeń kont CLI w katalogu danych `nexus-agent` |
| `agent-i-pamiec --odwrotnie` | `nexus-agent` (nowe po O3) | `conversations`, `messages` | po `id` | tak | liczba przeniesionych |
| `strony-i-kod` | `uzytkownicy/strony`, `uzytkownicy/kod`, rozmowy `meta.mode='code'` | `builder.19`, `workspace.16` | narzędzia usług Premium | tak | `sha256` drzew; `git fsck` |
| `nexus-one` | `nexus-account` (produkcja) | — | brak zapisu | jedyny tryb | konta Nexus One = 0 (warunek) |
| `nexus-mail-konta` | `nexus-mail-accounts` `users` | — (albo `nexus-identity` przy > 0, R3) | po `users.id` | tak | konta = 0 (warunek) |
| `przekierowania` | `mapy/przekierowania.json`, `adresy-witryny.json` | `caddy/przekierowania-migracji.caddy` | generacja deterministyczna (te same pliki → ta sama treść) | `sprawdz` na przedsionku | 100% wierszy z oczekiwanym kodem i jednym skokiem |
| `uzgodnij` | źródło i cel | raport dobowy | brak zapisu | jedyny tryb | rozbieżności = 0 |
| `komunikaty` | `portal_users` (tylko odczyt; lista kont zamrożona w O1 w `mapowania`), szablony | wysyłka przez Stalwart | po (`konto`, `szablon`) w `mapowania` — jedna wiadomość na konto | tak (render do katalogu, bez wysyłki) | wysłane = odbiorcy; odrzucone przez serwer (liczność) |

---
