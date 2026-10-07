# Architektura — migracja obecnych klientów, danych i witryny (`migracja`)

| Pole | Wartość |
|---|---|
| Dokument | `architektura-migracja.md` (para: `plan-wykonawczy-migracja.md`) |
| Składnik | `migracja` — skrypty, mapy danych, raporty zgodności i przekierowania przenoszące konta, poświadczenia, płatności, pocztę, pliki, rozmowy i adresy publiczne z Nexus AI, Nexus Mail, Nexus One i `danaco-nexus-pl` do Nexus 2.0; temat r10 |
| Repozytorium | `repozytorium/platforma`, katalog `migrations/` (pakiet `nexus_migracje`, polecenie `nexus-migracje`) |
| Pozycja w tabeli składników | `n = 6` (`architektura-nexus.md` rozdz. 0.3); wartości — rozdz. 0 |
| Warstwa | fundament (warstwa 1): Nexus Home, tożsamość, platforma, płatności, system projektowy, witryna, migracja |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `architektura-nexus.md` (rozdz. 0.4 i zał. A): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, prefiksy tras, odbiorców i zakresy tokenów, konwencję środowisk i ról baz, wersje narzędzi. Migracja nie ma własnej usługi ani danych klientów — zapisuje do składników wyłącznie drogami ich właścicieli (rozdz. 2.5.2). Tabela podaje wartości tego składnika.

| Element | Wartość dla `migracja` |
|---|---|
| Identyfikator, pozycja `n` | `migracja`, 6 (bez identyfikatora usługi; skrypty w `nexus-platform`) |
| Repozytorium | `repozytorium/platforma`, katalog `migrations/` (pakiet `nexus_migracje`, polecenie `nexus-migracje`); bez osobnego repozytorium (`architektura-platforma.md` część W, DW-01) |
| Porty | blok 9260–9269 zarezerwowany, nieużywany |
| Jednostki, konta, bazy | `danaco-nexus-platform-migracja@<krok>.service` (`oneshot`, konto składnika docelowego); schemat `migrations` w bazie `nexus_platform`; role `nexus_<id>_migrator` składników docelowych z prawem zapisu tylko w oknach |
| Tokeny | klient `nexus-platform-migrations-service` (`private_key_jwt`, `client_credentials`) z zakresami `nexus.billing.internal` i `nexus.<id>.internal` składników z trasami importu; `enabled=false` poza oknami i próbami |
| Zdarzenia | `platform.migration_step.completed` (wydawca `nexus-platform`, `source` = `nexus-platform/migracje`) |
| Okna | O1 — tożsamość, płatności, profil (`migracja.18`); O2 — poczta i kalendarze (`migracja.19`); O3 — chmura, AI, strony, witryna (`migracja.20`) |

Numeracja rozdziałów jest wspólna dla pary plików: rozdziały 1, 2, 4.1, 4.3, 5 i 6 są w tym pliku, rozdziały 3, 4.2, 4.4 i 4.5 — w `plan-wykonawczy-migracja.md`. Kroki planu mają identyfikatory `migracja.01` … `migracja.23`; kroki innych planów zapisuje się `<składnik>.<numer>` (`architektura-nexus.md` rozdz. 0.5). Warianty adresów aplikacji (rozstrzygnięcie 18) nazywa się słownie: wariant poddomen (rekomendowany) i wariant ścieżek. Sprawy uzgadniane z właścicielami modeli danych mają oznaczenia R1 … R20 (rozdz. 5.3).

## 1. Rola, zakres Free/Premium i ochrona danych

### 1.1 Rola

Migracja przenosi obecnych klientów do Nexus 2.0 bez ponownej rejestracji i bez nowego hasła: `sub` = `portal_users.id`, skróty Argon2 przenoszone bajtowo, sesje przeglądarkowe przenoszone 1:1, klucze `nxd_` ważne do zakończenia r09. Jest orkiestratorem: zapisuje do składników wyłącznie drogami ich właścicieli (identity — skrypt bazodanowy `migrations/tozsamosc` wspólny z `tozsamosc.10`; billing — trasy `/api/billing/v1/internal/import/*`; Nexus Home — skrypt `migrations/home` rolą `nexus_home_migrator`; aplikacje Free i usługi Premium — trasy `/api/<id>/v1/internal/import/*` albo narzędzia właścicieli), prowadzi trzy okna O1–O3 powiązane z krokami właścicieli, raporty zgodności, przekierowania 301 i komunikację z klientami.

### 1.2 Zakres Free i Premium

| Konto po migracji | Rozmowy, zapisy sesji agenta, wiedza | Pliki | Kredyty |
|---|---|---|---|
| Premium | pełna historia w Agent Nexus i Memory | Nexus Cloud (`Nexus AI/`) | saldo i księga przeniesione |
| Free | tylko odczyt i eksport; nowe przebiegi 402 `wymagany-premium`; po 180 dniach bez Premium usunięcie z zawiadomieniem (sprawa W8) | Nexus Cloud; konto Free nie ma miejsca na pliki — pliki zachowane w stanie `nad_limitem` (odczyt i pobieranie) z banerem propozycji planu, bez automatycznego usuwania | saldo widoczne w Nexus Wallet, używalne po zakupie Premium |
| Właściciel instalacji (`bez_limitu`) | jak Premium | jak Premium | jak Premium |

### 1.3 Bezpieczeństwo i RODO w skrócie

- Źródła wyłącznie tylko do odczytu (`default_transaction_read_only=on`); raporty bez adresów, nazw i treści; zdarzenia `platform.migration_step.completed` bez danych osobowych.
- Klient `nexus-platform-migrations-service` (`private_key_jwt`, `client_credentials`) wyłącznie z zakresami `nexus.billing.internal` i `nexus.<id>.internal` składników z trasami importu, `enabled=false` poza oknami; role `nexus_identity_migrator` i `nexus_home_migrator` z prawem zapisu tylko w oknie O1.
- Punkty cofnięcia (kopie) wyłącznie po zatwierdzeniu właściciela (sprawa W1), z datą usunięcia; bez zatwierdzenia etap korzysta tylko z cofnięcia przed punktem bez powrotu.
- Wygaszenie źródeł (usunięcie tabel) jest nieodwracalne i wymaga decyzji właściciela (W9).

Inwentarz danych źródłowych — rozdział 2.3; co przechodzi, co wydzielić i wygasić — rozdział 2.8.

## 2. Architektura

### 2.1 Cel i miejsce w ekosystemie

Składnik `migracja` przenosi konta, poświadczenia, uprawnienia, płatności, kredyty, ustawienia, pocztę, pliki, kalendarze, rozmowy, wiedzę i adresy publiczne z obecnych systemów (Nexus AI, Nexus Mail, Nexus One, witryna `danaco-nexus-pl`) do składników Nexus 2.0 bez ponownej rejestracji i bez ponownego ustawiania haseł. Nie jest produktem dla klienta: to pakiet skryptów, map danych i konfiguracji przekierowań w repozytorium `nexus-platform`, uruchamiany przez operatora w oknach przełączenia, z trybem próbnym i raportem zgodności.

Podział pracy z właścicielami składników: **migracja jest orkiestratorem**. Skrypty własne `nexus-platform/migracje` piszą wyłącznie tam, gdzie właściciel składnika to przewidział (identity — skrypt bazodanowy z `tozsamosc.10`; Nexus Home — skrypt profilu i ustawień, rozdz. 2.4.8). W pozostałych składnikach migracja wywołuje trasy importu albo narzędzia właściciela w przypiętej wersji (trasy `/api/billing/v1/internal/import/*` `nexus-billing` z `architektura-platnosci.md` część P rozdz. 6 i `nexus-billing-cli shadow-compare`, `nexus-calendar-migrate`, narzędzia `agent-nexus.22`, `memory.15`, `ai.16`, `builder.19`, `workspace.16`, `agents.12`, `occ` w `nexus-cloud`), zbiera ich raporty w jednym formacie (2.6) i pilnuje kolejności, okien, cofnięcia i komunikacji.

Najważniejsze ustalenie inwentarza (rozdz. 2.3): produkcja ma dziś **2 konta klientów portalu i 1 konto właściciela instalacji**, **0 płatnych subskrypcji Stripe**, **0 skrzynek klientów `@nexus.mail.pl`**, **0 kont klientów w Nextcloud**, **0 kont Nexus One**, **0 realnych kont `nexus-mail-accounts`**. Migracja danych jest więc mała, a jej ryzyko leży w adresach (przekierowania, OIDC Nexus One, klienci natywne) i w dwóch magazynach przenoszonych na miejscu (Stalwart, Nextcloud). Skrypty muszą jednak działać dla dowolnej liczby kont, bo do okna przełączenia mogą dojść nowi klienci.

### 2.2 Repozytorium i moduły

Repozytorium `nexus-platform`, katalog `migrations/`. Python **3.12.14** (`.python-version` i `uv.lock` według bramki `architektura-platforma.md` część W, kontrola wersji interpretera; 3.13 bramka odrzuca). Zależności: `sqlalchemy[asyncio]`, `asyncpg`, `httpx`, `jsonschema` — wszystkie obecne w `nexus-ai/backend`; `argon2-cffi` wyłącznie w testach (sprawdzenie, że przeniesiony skrót weryfikuje hasło syntetyczne).

| Ścieżka | Rola |
|---|---|
| `migrations/nexus_migrations/cli.py` | polecenie `nexus-migracje <skrypt> [--proba \| --wykonaj --potwierdz <skrót planu>] [--wyjscie raport.json]`; domyślnie `--proba` |
| `migrations/nexus_migrations/zrodla.py` | połączenia do źródeł wyłącznie tylko do odczytu: PostgreSQL z `default_transaction_read_only=on`, Nextcloud `occ` tylko polecenia odczytu, Stalwart API zarządzania tylko `*/get`, Qdrant tylko `GET`/`scroll` |
| `migrations/nexus_migrations/narzedzia.py` | uruchamianie narzędzi migracji składników (2.5.2) z przypiętej wersji artefaktu (`components.lock.json`), przekazanie trybu (`--proba`/`--dry-run`/`--sprawdz`), odczyt ich raportów i przeliczenie na format 2.6 |
| `migrations/nexus_migrations/raport.py` | raport zgodności (format w 2.6): liczności, sumy kontrolne, rozbieżności, skrót planu |
| `migrations/nexus_migrations/cele.py` | klient tras importu składników docelowych (billing: `/api/billing/v1/internal/import/*` `architektura-platnosci.md` część P rozdz. 6; aplikacje Free i usługi Premium: `/api/<id>/v1/internal/import/*`, jeśli właściciel wybrał trasy) — token `client_credentials` klienta `nexus-platform-migrations-service` (`private_key_jwt`), wsady po 500, odczyt odpowiedzi `{accepted, skipped, errors}` |
| `migrations/nexus_migrations/zdarzenia.py` | publikacja `platform.migration_step.completed` (2.5.3) po każdym przebiegu w trybie `wykonaj`, przez tabelę wychodzącą `nexus_platform.migracje.event_outbox` |
| `migrations/tozsamosc/przenies.py` | skrypt bazodanowy — **wspólny artefakt `tozsamosc.10` i planu migracji**: przeniesienie wierszy z bazy `nexus` do `nexus_identity` i zapis wierszy `event_outbox` identity (`identity.account.created`, `identity.organization.membership_changed`) w tej samej transakcji; rola `nexus_identity_migrator` (konwencja `architektura-platforma.md` część E rozdz. 5.1.1) z prawem zapisu tylko w oknie O1 |
| `migrations/home/przenies.py` | skrypt profilu i ustawień Nexus Home (rozdz. 2.4.8): zapis `account_profile`, `shared_preferences`, `app_settings`, `onboarding_state` rolą `nexus_home_migrator` w oknie O1 |
| `migrations/tozsamosc/sprawdz.py` | kontrola `tozsamosc.10`: liczby wierszy, obecność każdego `refresh_tokens.token_hash` z `oidc_refresh`, suma `sha256` skrótów haseł źródło = cel |
| `migrations/nexus_migrations/skrypty/*.py` | skrypty z tabeli w 4.5 |
| `migrations/mapy/*.json` | mapy odwzorowań: `plany.json` (dwa wpisy: `bez_limitu` → `internal_unlimited`, każdy inny plan → `free`; r14 rozdz. 10.1), `moduly-adresy.json` (moduł Nexus AI → aplikacja i adres), `przekierowania.json` (stary adres → nowy, wiersze aplikacji i hostów), `ustawienia-home.json` (klucze `ustawienia_konta.dane` → `shared_preferences`/`app_settings`, rozdz. 2.4.8), `tozsamosc-usuniecia.json` (kolumny tabel `deletions` i `deletion_receipts` w `nexus_identity` — 2.4.2) |
| `migrations/komunikaty/` | szablony wiadomości do klientów (e-mail HTML i tekst, baner) |
| `migrations/testy/` | testy jednostkowe na danych syntetycznych, test „źródło tylko do odczytu”, test „raport bez treści”, testy schematów zdarzeń |
| `caddy/przekierowania-migracji.caddy` | artefakt generowany z `migrations/mapy/przekierowania.json` i z `adresy-witryny.json` przypiętej wersji witryny (rozdz. 4.3), wersjonowany jak każdy artefakt `nexus-platform`; składany do konfiguracji Caddy renderem z rejestru składników (`architektura-platforma.md` część E rozdz. 5.7, wpis `migracja`) |

### 2.3 Inwentarz danych źródłowych

Metody odczytu (wszystkie 2026-10-03, tylko odczyt):
- **M1** — `sudo -u danaco-nexus psql -h /danaco-projects/danaco-nexus-1.0/nexus/produkcja/dane/run -p 5433 -d <baza>` z `PGOPTIONS='-c default_transaction_read_only=on'`, `count(*)`/`sum`;
- **M2** — `sudo -n find … -type f | wc -l`, `sudo -n du -sb` (bez nazw plików);
- **M3** — `curl GET http://127.0.0.1:6335/collections[/<nazwa>]` (Qdrant);
- **M4** — `docker exec <kontener> psql` z `PGOPTIONS='-c default_transaction_read_only=on'`;
- **M5** — plan Stalwarta `deploy/poczta/konfiguracja.ndjson` + liczba plików haseł w `/danaco/poczta/konfiguracja/hasla` (bez wartości) + `poczta_skrzynki` (M1);
- **M6** — `dig @1.1.1.1`.

#### 2.3.1 Nexus AI — PostgreSQL produkcji, baza `nexus` (13 MB)

| Tabela | Klucz | Liczność | Struktura liczności | Metoda | Właściciel danych | Docelowy składnik |
|---|---|---|---|---|---|---|
| `portal_users` | `id` UUID | 2 | aktywne 2; adres potwierdzony 1; plan `start` 2; skróty `$argon2id$v=19$m=65536,t=3,p=4` 2; adresy w `@nexus.mail.pl` 0 | M1 | klient | `nexus-identity` (`accounts`, `password_credentials`); `company` → `nexus-home` (`account_profile`) |
| `settings` (`admin_username`, `admin_password_hash`) | `key` | 1 konto właściciela instalacji (`ADMIN_OWNER` = `00000000-0000-0000-0000-0000000000a1`, `db.py:39`), skrót argon2id tych samych parametrów | — | M1 | właściciel | `nexus-identity` (`accounts.kind=operator`, `architektura-tozsamosc.md` D7) |
| `sessions` | `token_hash` | 10 | ważne 10; właściciel instalacji 8, konta portalu 2 | M1 | klient | `nexus-identity` (`browser_sessions`, `tozsamosc.10`) |
| `portal_sessions` | `token_hash` | 0 | — | M1 | klient | `nexus-identity` (`browser_sessions`) |
| `device_tokens` | `id`, `token_hash` | 3 | aktywne 3; wszystkie `desktop`, wszystkie właściciela instalacji | M1 | klient | `nexus-identity` (`device_keys`) |
| `oidc_kody`, `oidc_urzadzenia`, `oidc_rodziny`, `oidc_refresh`, `oidc_hasla_chmury` | jak w `models/oidc.py` | 0 / 0 / 0 / 0 / 0 | żaden Nexus One nie logował się na produkcji | M1 | klient | `nexus-identity` (`devices`, `token_families`, `refresh_tokens`, `cloud_app_passwords`) |
| `nexus_one_usuniecia_sync` | `owner_id` | 1 | wpis czeka na ponowienie (audyt 06, `PLAN-NAPRAWY.md` w. 27) | M1 | operator | `nexus-identity` (`deletions` + `deletion_receipts`, odbiorca `one`; `architektura-tozsamosc.md` A.8) |
| `portal_password_resets`, `portal_email_confirmations` | `token_hash` | 0 / 0 | — | M1 | klient | nie migrować (krótkotrwałe) |
| `portal_zgody` | `id` | 0 | rodzaje `rejestracja`, `konto-probne`, `kasa`, `natychmiastowe-wykonanie` (`models/zgody.py:23`) | M1 | klient | `nexus-identity` (zgody regulaminu) / `nexus-billing` (zgody przed kasą, `subscriptions.consents`) — 5.3, R5 |
| `ustawienia_konta` | `owner_id` | 0 | dokument JSON z kluczami `POLA` (`api/modules/konto.py:44–53`) | M1 | klient | `nexus-home` (`shared_preferences`, `app_settings`) |
| `push_subscriptions` | — | 0 | — | M1 | klient | `nexus-home`, centrum powiadomień (`notification_devices`, `solutions/07-r07.md`; `architektura-home.md` rozdz. 2.10); dziś 0 |
| `logowania_urzadzenia` | `id`; unikalny (`owner_id`, `odcisk`) | 0 | — | M1 | klient | `nexus-identity` `security_events` (5.3, R6) |
| `platnosci_plany` | `kod` | 3 | `osobisty`, `pro`, `zespol` (plus `bez_limitu` w kodzie `platnosci/plany.py:178`) | M1 | operator | `nexus-billing` (`plans` z `architektura-nexus.md` zał. A.14; kody źródłowe nie przechodzą) |
| `platnosci_subskrypcje` | `id`; `uzytkownik` (napis) | 23 | klucz w postaci UUID 23/23; konta istniejące 1, właściciel instalacji 1, **osierocone 21**; status `aktywna` 1 (`bez_limitu`), `brak` 22 (`osobisty`); `stripe_customer_id` niepuste 0; `stripe_subscription_id` niepuste 0 | M1 | klient | `nexus-billing` (`customers`, `subscriptions`) |
| `platnosci_faktury`, `platnosci_kupony` | — | 0 / 0 | — | M1 | klient / operator | `nexus-billing` (`invoices`, `coupons`) |
| `platnosci_zdarzenia` | `id` (Stripe) | 1 | — | M1 | operator | `nexus-billing` (`stripe_events`, idempotencja; tylko 90 dni wstecz — `architektura-platnosci.md` część P rozdz. 6) |
| `platnosci_kredyty` | `owner_id` | 81 | konta istniejące 2 (saldo 1 052 651), właściciel instalacji 1 (saldo 59 638), **osierocone 78** (saldo 42 698); suma sald 1 154 987 | M1 | klient | `nexus-billing` (`credit_balances`) |
| `platnosci_kredyty_ruchy` | `id` | 128 | `start` 78, `przebieg` 47, `konto-testowe` 3; suma zmian 1 154 987 = suma sald (księga zgodna) | M1 | klient | `nexus-billing` (`credit_ledger`) |
| `grupy`, `grupy_czlonkowie`, `grupy_zaproszenia` | — | 0 / 0 / 0 | — | M1 | klient | — (dziś 0 wierszy; plan grupowy nie przechodzi, organizacje Business powstają od nowa) |
| `conversations` | `id` | 7 | właściciel instalacji 3, konta portalu 4; z `claude_session_id` 7; incognito 0; właściciele spoza `portal_users` (poza właścicielem instalacji) 0 | M1 | klient | `nexus-agent` (schemat `agent`, `agent-nexus.22`) |
| `messages` | `id` | 274 | — | M1 | klient | `nexus-agent` |
| `runs` / `run_events` / `tool_calls` | `id` | 23 / 1 627 / 64 | przebiegi w toku 0 | M1 | klient | `nexus-agent` (historia, tylko odczyt) |
| `files` | `id` | 33 | 1 885 949 B; `result` 32, `upload` 1; właściciel instalacji 18; `indexed` 0 | M1 | klient | `nexus-cloud` (plik) + `nexus-ai` `ai.attachments` (`ai.16`) |
| `pliki_katalogi`, `agenci_uzytkownika`, `research_*` (4 tabele) | — | 0 | — | M1 | klient | `nexus-cloud`, `nexus-agents` (`agents.12`), `nexus-memory` (`memory.15`) i `nexus-ai` (`ai.16`) |
| `poczta_skrzynki`, `poczta_skrzynki_hasla`, `poczta_skrzynki_nagrobki`, `poczta_kolejka` | — | 0 / 0 / 0 / 0 | żadna skrzynka klienta nie została założona | M1 | klient | `nexus-mail` (control-plane, `mail.13`) |
| `lejek_konta_testowe` / `lejek_zdarzenia` | — | 3 / 0 | — | M1 | operator | `nexus-billing` (`funnel_test_accounts`, `funnel_events`) |
| `portal_content` | `id`, `slug` | 33 | `blog` 5, `dokumentacja` 9, `strona` 5, `wiedza` 14 | M1 | operator | moduł `help` `nexus-platform` (`solutions/15-r15.md` rozdz. 12: `help_items`, 9 pozycji `dokumentacja` → `docs/pomoc/`), adresy w `adresy-witryny.json` (`architektura-witryna.md` rozdz. 5.4) |
| `portal_messages`, `biuro_oczekujace` | — | 0 / 0 | — | M1 | operator | `portal_messages` → `support_tickets` modułu `support` (`solutions/15-r15.md` rozdz. 12, krok `r15.08`); `biuro_oczekujace` → `agent.interactions` z `kind='approval'`, tylko `pending` młodsze niż 7 dni (`agent-nexus.22`) |

Inne bazy klastra: `nexus_przedsionek` (14 MB) i `nexus_test` (12 MB) — dane przedsionka i testów, **nie migrować**; `nexus_audyt` (portal_users 1, sessions 3) — kopia robocza audytu, **nie migrować**; `nexus_one_sync` — **brak tabel** na produkcji; `nexus_one_sync_test` — `sync_accounts` 0, `sync_entities` 0.

#### 2.3.2 Nexus AI — katalogi danych klientów i magazyny

| Magazyn | Ścieżka | Klucz | Liczność | Metoda | Właściciel | Docelowy składnik |
|---|---|---|---|---|---|---|
| pliki rozmów | `produkcja/uzytkownicy/pliki/` | `files.storage_path` | 33 pliki, 1 885 949 B (zgodne z `files`: 33 wiersze, ta sama suma bajtów) | M2 | klient | `nexus-cloud` (+ `ai.attachments`) |
| dane Nextcloud | `produkcja/uzytkownicy/chmura/` | `oc_users.uid` | 97 plików, 74 261 532 B; 1 konto (`admin`, konto instalacji) z `files/` 65 580 287 B: katalogi `Documents`, `Photos`, `Templates`, `Konta` (pusty), `Kopie zapasowe/Klucz aplikacji Android` | M2 | operator | `nexus-cloud` (konto właściciela instalacji — `architektura-cloud.md` M2) |
| konta Nextcloud klientów | `produkcja/uzytkownicy/chmura-konta/` | `nexus-<owner.hex>` (`chmura_konta.py:62–64`) | 0 | M2 | klient | `nexus-cloud` (`uid` = `sub`, `architektura-cloud.md` M4) |
| skrzynki klientów | `produkcja/uzytkownicy/poczta-konta/` | — | 0 | M2 | klient | `nexus-mail` |
| projekty kodu | `produkcja/uzytkownicy/kod/` | katalog projektu | 3 katalogi (2 z `.git`), 56 plików, 54 055 B | M2 | klient | `nexus-workspace` (`workspace.16`) |
| strony klientów | `produkcja/uzytkownicy/strony/` | adres strony | 3 katalogi witryn, 1 plik metadanych (właściciel: konto portalu), 2 398 plików, 245 106 063 B | M2 | klient | `nexus-builder` (`builder.19`) |
| sesje CLI agenta | `produkcja/dane/claude-profil/` | `conversations.claude_session_id` | 40 plików `.jsonl`, 10 903 125 B | M2 | klient | wyłącznie zapisy sesji `.jsonl` jako archiwum rozmów w katalogu danych `nexus-agent` + migawki `reason=migration` w `nexus-memory` (`memory.15`); konfiguracja i poświadczenia kont CLI nie są migrowane |
| katalogi zadań | `produkcja/dane/praca/` | `runs.id` | 14 240 997 B | M2 | operator | nie migrować (dane robocze przebiegów) |
| Nextcloud PostgreSQL | baza `nextcloud` (22 MB) | `oc_*` | `oc_users` 1, `oc_filecache` 119 (66 plików w `files/`), `oc_share` 0, `oc_authtoken` 2, `oc_files_trash` 34, `oc_calendars` 8 (VEVENT; 7 użytkownika, 1 systemowy), `oc_calendarobjects` 11, `oc_addressbooks` 2, `oc_cards` 2, `quota` ustawione 0; konta z plikami: 1 (konto instalacji, plan `internal_unlimited`) | M1 | operator | `nexus-cloud` (baza `nexus_cloud_nextcloud`, `architektura-cloud.md` M1); kalendarze i kontakty → `nexus-calendar`, `nexus-contacts` |
| Qdrant | `127.0.0.1:6335`, `produkcja/dane/qdrant` (512 MB na dysku) | `file_id`, `owner_id` w ładunku | 1 kolekcja `nexus_documents_demo`, 3 punkty; kolekcja produkcyjna `nexus_documents` (`config.py:123`) nie istnieje | M3 | klient | `nexus-memory` (nic do przeniesienia poza demo) |
| Valkey | `produkcja/dane/valkey` | — | 0 B trwałych danych | M2 | operator | nie migrować (stan ulotny) |

#### 2.3.3 Poczta

| Magazyn | Klucz | Liczność | Metoda | Właściciel | Docelowy składnik |
|---|---|---|---|---|---|
| Stalwart 0.16.24 produkcji, RocksDB `/danaco/poczta/dane/` | nazwa konta (`name`, `domainId`) | 11 kont z planu (`konfiguracja.ndjson`, wiersz 4): 7 w `danaco-nexus.pl` (`postmaster`, `abuse`, `dmarc`, `tlsrpt`, `noreply`, `support`, `administrator`), 4 w `nexus.mail.pl` (`postmaster`, `abuse`, `dmarc`, `tlsrpt`); skrzynek klientów 0; magazyn 11 831 920 B; DKIM `r202609` (RSA) i `e202609` (Ed25519) w obu domenach | M5, M2 | operator | `nexus-mail` (ten sam Stalwart z planem Nexus Mail, `architektura-mail.md` D1) |
| poczta OVH dla `nexus.mail.pl` | adres | **NIEZNANE — do sprawdzenia w panelu OVH przez właściciela**: `MX nexus.mail.pl` = `mx1/mx2/mx3.mail.ovh.net` (M6), mimo `TXT v=spf1 ip4:5.39.69.152 -all` | M6 | właściciel | `nexus-mail` (jeśli istnieją skrzynki: IMAP-sync) |
| Nexus Mail `nexus-mail-accounts` (kontener `nexus-mail-postgres`, baza `accounts`) | `users.id` | `users` 0, `devices` 0, `organizations` 0, `oidc_clients` 3 | M4 | — | brak migracji; wygaszenie (`tozsamosc.21`) |
| Nexus Mail bazy `nexus_e2e`, `nexus_e2e_control`, `nexus_e2e_admin` | — | dane testów E2E (np. `users` 359, `mailboxes` 24) | M4 | — | nie migrować |

#### 2.3.4 Nexus One

| Magazyn | Klucz | Liczność | Metoda | Docelowy składnik |
|---|---|---|---|---|
| produkcja drugiego toru (`nexus-one2-produkcja-postgres-1`, baza `account`) | `account.accounts`, `sync.entities` (klucz Sync = `sub` Nexusa, `nexus-token.guard.ts:21,75`) | `accounts` 0, `devices` 0, `sessions` 0, `subscriptions` 0, `sync.entities` 0, `sync.stores` 0; `signing_keys` 1 | M4 | `nexus-one` (Sync) — nic do przeniesienia |
| Sync pierwszego toru produkcji (`127.0.0.1:8960`) | — | nie nasłuchuje (`ss -ltn`); jedyny serwer z trasą `POST /wewnetrzne/konta/:sub/usun` (`internal.controller.ts:23`) | — | `nexus-one` |
| stos deweloperski `nexus-postgres-1` (`account` 48 kont, `sync` 180 encji, `cloud` 22 węzły, `assistant` 13 rozmów) | — | dane deweloperskie | M4 | nie migrować (do potwierdzenia przez właściciela, W11) |

#### 2.3.5 Adresy publiczne (stan na 2026-10-03)

| Host | Co podaje dziś (źródło `deploy/caddy/danaco-nexus.caddy`) |
|---|---|
| `danaco-nexus.pl` | aplikacja i portal (127.0.0.1:8930); OIDC `/.well-known/*`, `/oauth/*`; 7 przekierowań 301 (`/nexus`, `/cennik`, `/zastosowania`, `/kontakt`, `/prywatnosc`, `/regulamin`, `/cookies`), 2 przekierowania 302 (`/cloud`, `/chmura`) |
| `api.danaco-nexus.pl` | `/api/*`, `/nexus-one/*` (Sync 8960 — nieczynny, aktualizacje 8961), `/nexus-one2/*` (8990–8992); reszta 301 na domenę główną |
| `www.danaco-nexus.pl`, `http://api.`, `http://www.` | 301 na `https://danaco-nexus.pl{uri}` |
| `cloud.danaco-nexus.pl` | Nextcloud (8940) z SSO `forward_auth` do `/api/auth/sso` |
| `test.danaco-nexus.pl` | przedsionek (8950) |
| `app.danaco-nexus.pl` | rekord A istnieje (5.39.69.152), blok Caddy tylko w projekcie `rozdzial-app.caddy.projekt` (niewdrożony) |
| `mail.danaco-nexus.pl` | Stalwart (25, 465, 587, 993), PTR IPv4 = `mail.danaco-nexus.pl`, brak AAAA |

Witryna `danaco-nexus-pl` ma mapę 10 przekierowań `/portal/*` (`src/dane/przekierowania.json`) i generator Caddy (`narzedzia/caddy.mjs`); przełączenie domeny (etap 4) cofnięto 29.09.2026 (`przelaczenie-domeny.caddy.projekt`) z powodu niezgodności treści.

### 2.4 Odwzorowanie danych

Kolumna „Pole docelowe” używa wyłącznie nazw tabel i kolumn z modeli właścicieli (`architektura-tozsamosc.md` rozdz. A.5, `architektura-platnosci.md` część P rozdz. 2.5, `architektura-home.md` rozdz. 2.5). Gdzie model właściciela nie ma miejsca na dane źródłowe, wiersz ma oznaczenie **R<n>** i odsyła do tabeli 5.3 (stan uzgodnienia z właścicielem albo decyzja „nie przenosić”).

#### 2.4.1 Założenie `sub = portal_users.id` — **potwierdzone**, z jednym wyjątkiem

| Dowód | Ścieżka |
|---|---|
| Token dostępu: `"sub": str(owner)` | `backend/nexus/oidc/tokeny.py:64` |
| Oświadczenia konta: `"sub": str(owner)`; `owner` to `PortalUser.id` (`session.get(PortalUser, owner)`) | `backend/nexus/oidc/roszczenia.py:52,65,71` |
| Właściciel danych to `portal_users.id` albo `ADMIN_OWNER` | `backend/nexus/db.py:128–131` (komentarz `UserSession.owner_id`) |
| Klucz subskrypcji = `str(uuid)` konta (23/23 wierszy w postaci UUID) | `platnosci/uslugi.py:157–176`, `platnosci/zdarzenia.py:120–131`, M1 |
| Konto Nextcloud = `nexus-` + `owner.hex` | `backend/nexus/chmura_konta.py:62–64` |
| Klucz danych Sync Nexus One = `sub` tokenu Nexusa (małe litery) | `nexus-one-1/nexus-account/service/src/nexus-sync/nexus-token.guard.ts:21,65,75` |
| Właściciel skrzynki w planie Nexus Mail = `owner_subject` | `nexus-mail-server/apps/control-plane/src/database/migrations.ts` (`mailboxes.owner_subject`) |
| Model docelowy: `accounts.id` (= `sub`), `sub` = dzisiejsze `portal_users.id` | `architektura-tozsamosc.md` rozdz. A.4.7, A.5; `architektura-nexus.md` ADR 5 |

Wyjątek: konto właściciela instalacji nie ma wiersza w `portal_users`; jego `sub` to stała `00000000-0000-0000-0000-0000000000a1` (`db.py:39`), a dostawca OIDC już ją wydaje (`oidc/serwis.py:59–60`). Decyzja D2 (zgodna z `architektura-tozsamosc.md` D7): w `nexus-identity` powstaje konto o `id` = tej stałej, `kind=operator`, z zachowaniem właściciela rozmów, plików, kredytów i subskrypcji `bez_limitu`. Wymóg dla `nexus-identity`: identyfikator konta to dowolny UUID w zapisie kanonicznym, bez sprawdzania wersji (stała ma wersję 0; wzorzec Sync `nexus-token.guard.ts:18` ją przyjmuje). Rozstrzyga też pozycję „NIEZNANE” w `architektura-platnosci.md` część P rozdz. 6 (login administratora i `ADMIN_OWNER` → `sub` = ta stała; 5.3, R10).

#### 2.4.2 Konta, poświadczenia, sesje, urządzenia → `nexus-identity` (model `architektura-tozsamosc.md` rozdz. A.5)

Wykonanie: skrypt bazodanowy `migrations/tozsamosc/przenies.py` (autor `tozsamosc.10`) w oknie O1, `migracja.18` (zatrzymanie zapisu w dostawcy OIDC Nexus AI, 503 dla `/oauth/token`, przeniesienie, przełączenie ruchu `/.well-known/*`, `/oauth/*` i `/zaloguj*` na `nexus-identity`; okno ≤ 5 min). Do okna O1 `nexus-identity` działa wyłącznie na przedsionkach z własną bazą, a produkcję obsługuje dostawca OIDC Nexus AI (`architektura-tozsamosc.md` D23); w O1 przenoszone są dane, logika jest już w `nexus-identity`. Nazwy tabel źródłowych polskie, docelowych angielskie (`architektura-tozsamosc.md` D9).

Tabele docelowe tego rozdziału są przyjęte w `architektura-tozsamosc.md` (A.5, A.6, `tozsamosc.10`, D24, D34): skrypt bazodanowy bez API importu identity, sesje przenoszone bez unieważniania, klucze `nxd_` ważne do warunku B.4 W7, ekrany `/zaloguj*`, ciasteczko `__Host-nexus_id`. Nazwy ciasteczka i tabel usunięć skrypt i tak sprawdza maszynowo przed oknem wobec przypiętej wersji `nexus-identity`.

**`accounts`**

| Pole źródłowe | Pole docelowe | Przekształcenie |
|---|---|---|
| `portal_users.id` | `accounts.id` (= `sub`) | bez zmiany |
| `portal_users.email` | `accounts.email` | bez zmiany zapisu; unikalność po `lower(email)` (indeks `architektura-tozsamosc.md` A.5); kolizja po `lower` → konto odrzucone z powodem `kolizja-adresu` (dziś 0) |
| `portal_users.email_confirmed_at` | `accounts.email_verified_at` | bez zmiany; `NULL` → konto działa, baner potwierdzenia (jak dziś) |
| `portal_users.name` | `accounts.display_name` | bez zmiany |
| `portal_users.company` | — (nie w identity) | → `nexus_home.account_profile.company` (2.4.8); `architektura-tozsamosc.md` rozdz. A.5 nie ma `company` |
| `portal_users.plan` (`start`, `gosc`) | `accounts.kind` | `gosc` → `trial` (`architektura-tozsamosc.md` rozdz. A.5: `regular`/`trial`/`operator`); pozostałe → `regular`; plan handlowy nie jest przenoszony do identity — wynika z `nexus-billing` (r02) |
| `portal_users.active` | `accounts.status` | `true` → `active`, `false` → `disabled` z `disabled_reason='operator'` |
| `portal_users.created_at`, `updated_at`, `last_login_at` | `accounts.created_at`, `updated_at`, `last_login_at` | bez zmiany |
| — | `accounts.locale`, `accounts.time_zone` | `pl`, `Europe/Warsaw` — kopia wartości `shared_preferences` Nexus Home, które są źródłem (`architektura-home.md` rozdz. 2.6; R7 zamknięte) |
| `poczta_skrzynki.adres` (skrzynka konta) | `accounts.mailbox_address` | gdy konto ma skrzynkę (dziś 0) |
| `settings.admin_username` | — | `architektura-tozsamosc.md` rozdz. A.5 nie ma kolumny loginu; konto operatora loguje się adresem e-mail: `accounts.email` operatora uzupełnia właściciel **przed O1** (W3, warunek wejścia O1); `admin_username` trafia do raportu jako `legacy_reference` tylko w `nexus-billing.customers` (`architektura-platnosci.md` część P rozdz. 6) |
| stała `ADMIN_OWNER` | `accounts.id`, `kind='operator'`, `status='active'` | 2.4.1, D2 |

**`password_credentials`**

| Pole źródłowe | Pole docelowe | Przekształcenie |
|---|---|---|
| `portal_users.password_hash`, `settings.admin_password_hash` | `password_credentials(account_id, hash)` | skrót przenoszony **bajtowo** (PHC `$argon2id$v=19$m=65536,t=3,p=4$…`, zgodny z `argon2-cffi` `PasswordHasher` — `api/auth.py:44`); bez resetu hasła |
| `portal_users.updated_at` | `password_credentials.changed_at` | brak osobnej daty zmiany hasła w źródle — przyjęta data ostatniej zmiany konta |
| — | `password_credentials.needs_rehash` | `true`, gdy parametry PHC różne od polityki identity; podniesienie przy pierwszym logowaniu |

**`browser_sessions`** — decyzja D5: **sesje przenoszone** 1:1 (`tozsamosc.10`): bez unieważniania dawnych sesji i bez zdarzeń `identity.session.revoked` z `reason=migration`; klucze `nxd_` ważne do warunku wygaszenia B.4 W7.

| Pole źródłowe | Pole docelowe | Przekształcenie |
|---|---|---|
| `sessions.token_hash`, `portal_sessions.token_hash` | `browser_sessions.token_hash` | bez zmiany (SHA-256 wartości ciasteczka) |
| — | `browser_sessions.id` | nowy UUID; mapa `token_hash` → `id` w `migracje.mapowania` (potrzebna dla `device_keys.session_hash` → sesji) |
| `sessions.owner_id`, `portal_sessions.user_id` | `browser_sessions.account_id` | bez zmiany |
| `created_at`, `expires_at`, `last_seen_at`, `ip_address` | te same kolumny | bez zmiany |
| `sessions.user_agent` | `browser_sessions.user_agent` | bez zmiany; `portal_sessions` nie ma tej kolumny → pusty napis |
| — | `amr`, `acr`, `auth_time`, `idle_expires_at` | `['pwd']`, `urn:nexus:acr:pwd`, `created_at`, `last_seen_at + 7 dni` (`architektura-tozsamosc.md` rozdz. A.6.1) |
| wiersze z `expires_at < okno` | — | nie przenoszone (raport: liczba wygasłych) |
| sesje aplikacji Nexus AI jako klienta `nexus-ai-web` (`tozsamosc.09`) | — | nie przenoszone: po O1 Nexus AI zakłada własne sesje aplikacji; sesje przeglądarkowe dostawcy sprzed okna mają `legacy_cookie` (`architektura-tozsamosc.md` A.5, D34) |

Ciągłość ciasteczka: od okna O1 dostawcą jest `nexus-identity` z ciasteczkiem **`__Host-nexus_id`** (`architektura-tozsamosc.md` A.6.2, D27). Sesje założone wcześniej mają ciasteczko `nexus_session` (domena z `cookie_domain`) albo `nexus_portal`; `nexus-identity` przyjmuje te dwie nazwy do wygaśnięcia sesji (najdłużej 30 dni) i przy pierwszym żądaniu ustawia `__Host-nexus_id` z tą samą sesją (`architektura-tozsamosc.md` D34; R2 zamknięte). Skrypt i test nie zaszywają nazwy: `migracja.05` czyta ją z `nexus-identity/openapi.json` przypiętej wersji (`components.securitySchemes`, schemat `cookie`), a raport kroku podaje nazwę użytą w teście.

**`device_keys`** — decyzja D5: **klucze `nxd_` zachowane do zakończenia r09** (warunek wygaszenia `architektura-tozsamosc.md` rozdz. B.4 W7); klucz nieużywany przez 90 dni wygasa (liczone od `last_seen_at`, `architektura-tozsamosc.md` A.6.1); tabela `device_keys` nie ma osobnej kolumny terminu.

| Pole źródłowe (`device_tokens`) | Pole docelowe (`device_keys`) | Przekształcenie |
|---|---|---|
| `id` | `id` | bez zmiany |
| `token_hash` | `token_hash` | bez zmiany (SHA-256 klucza) |
| `owner_id` | `account_id` | bez zmiany |
| `name` | `name` | bez zmiany |
| `kind` (`android`, `desktop`, `rozszerzenie`, `inne`) | `kind` (`android`, `desktop`, `extension`, `other`) | słownik w `mapy/` |
| `created_at`, `last_used_at` | `created_at`, `last_seen_at` | bez zmiany wartości |
| `revoked` | `revoked_at`, `revoke_reason` | `true` → `revoked_at` = chwila okna, `revoke_reason='legacy_revoked'`; `false` → `NULL` |
| `sesja_hash` | `session_hash` | bez zmiany (`architektura-tozsamosc.md` A.5) |

Wygaszenie kluczy `nxd_` następuje według warunku `architektura-tozsamosc.md` rozdz. B.4: wszystkie klienci r09 na tokenach natywnych i `select count(*) from device_keys where revoked_at is null and last_seen_at > now - interval '30 days'` = 0. Do tego czasu `/api/*` na `danaco-nexus.pl` i `api.danaco-nexus.pl` jest podawane przez proxy (bez przekierowań, 4.3 B).

**OIDC, usunięcia, zdarzenia bezpieczeństwa**

| Pole źródłowe | Pole docelowe | Przekształcenie |
|---|---|---|
| `oidc_urzadzenia` | `devices(id, account_id, client_id, name, platform, created_at, last_seen_at, revoked_at)` + `installation_id` | 1:1 (dziś 0 wierszy) |
| `oidc_rodziny` | `token_families` | 1:1; `id` zachowany (= `sid` w tokenach Nexus One) |
| `oidc_refresh` | `refresh_tokens` | skróty bajtowo, żeby Nexus One nie wymagał ponownego logowania (kryterium `tozsamosc.10`) |
| `oidc_kody` | — | nie przenosić (TTL 60 s, `architektura-tozsamosc.md` rozdz. A.6.1) |
| `oidc_hasla_chmury` | `cloud_app_passwords` (przejściowo w identity, `architektura-tozsamosc.md` rozdz. A.5) | 1:1 (dziś 0); wydzielenie do `nexus-cloud` po przejściu Nextcloud na OIDC (`tozsamosc.17`, `cloud.22`) |
| `nexus_one_usuniecia_sync` (`owner_id`, `proby`, `ostatni_blad`, `nastepna_at`) | `deletions(account_id = owner_id, reason='user', status='requested')` + `deletion_receipts(deletion_id, consumer='one', publish_attempts=0, next_attempt_at = okno, last_error = ostatni_blad, confirmed_at = NULL)` (`architektura-tozsamosc.md` A.5, A.8.2) | 1 wpis; liczba prób zerowana; potwierdzeniem jest wyłącznie `receipts/one` (naprawa audytu 06); nazwy tabeli i kolumn skrypt bierze z `mapy/tozsamosc-usuniecia.json`, a `migracja.13` sprawdza je wobec schematu przypiętej wersji `nexus-identity` |
| `portal_zgody` (rodzaje `rejestracja`, `konto-probne`) | brak tabeli w `architektura-tozsamosc.md` rozdz. A.5 | **R5**: dowód akceptacji regulaminu przy rejestracji (`accept_terms`) bez tabeli historii; dziś 0 wierszy — skrypt blokuje okno przy > 0 do decyzji (`tozsamosc`, r13) |
| `portal_zgody` (rodzaje `kasa`, `natychmiastowe-wykonanie`) | `subscriptions.consents` (`architektura-platnosci.md` część P rozdz. 2.5) | 1:1 do subskrypcji konta (dziś 0) |
| `logowania_urzadzenia` (`owner_id`, `odcisk`, `pierwsze_at`, `ostatnie_at`) | `security_events(account_id, type='login_device_seen', details={"odcisk"}, created_at = pierwsze_at)` | **R6**: typ zdarzenia do wpisania w słownik `security_events` (`architektura-tozsamosc.md` A.5); dziś 0 — nie blokuje |

Klienci OIDC (dziś w kodzie, `oidc/klienci.py:42–48`) → tabela `clients` w `nexus-identity`; źródło prawdy to `clients/clients.json` (`architektura-tozsamosc.md` A.4.5), więc migracja **sprawdza**, a nie zapisuje:

| `client_id` | Nazwa | `redirect_uri` | Zakresy | Uwagi |
|---|---|---|---|---|
| `nexus-one-desktop` | Nexus One | `https://danaco-nexus.pl/oauth/nexus-one/callback` | `openid email profile offline_access nexus.sync nexus.cloud nexus.calendar nexus.browser_policy` (+ `nexus.assistant` → `nexus.agent` tylko Premium) | adres powrotu bez zmian (przeglądarka ma go wbudowanego, ADR-0050) |
| `nexus-one-android` | Nexus One na Androida | `https://danaco-nexus.pl/oauth/nexus-one/android` | jak wyżej | bez zmian |

Zakresy: aliasy według `architektura-nexus.md` zał. A.3 (`nexus.sync` ≡ `nexus.one.sync`, `nexus.browser_policy` ≡ `nexus.one.policy`, `nexus.assistant` ≡ `nexus.agent`) przez okres przejściowy co najmniej 180 dni; odbiorca `nexus-one-sync` przyjmowany przez Sync obok `nexus-one`. Wystawca `https://danaco-nexus.pl` zostaje bez zmiany (D4; `architektura-tozsamosc.md` rozdz. A.4.7, `architektura-design.md` rozdz. 4.3, `architektura-nexus.md` rozdz. 7.4).

#### 2.4.3 Subskrypcje Stripe, kredyty, lejek → `nexus-billing` (model `architektura-platnosci.md` część P rozdz. 2.5, kontrakt `architektura-platnosci.md` część P rozdz. 6)

Wykonanie (zgodnie z `architektura-platnosci.md` część P rozdz. 6): skrypt `platnosci` (`nexus_migrations/cele.py`) woła **trasy importu `nexus-billing`** `/api/billing/v1/internal/import/*` na porcie wewnętrznym tokenem `client_credentials` klienta `nexus-platform-migrations-service` z zakresem `nexus.billing.internal` (klient `enabled=true` tylko w oknie O1 i w próbach); wsady do 500 rekordów, idempotencja po kluczu źródła, odpowiedź `{accepted, skipped, errors: [{source_id, reason}]}`. Tryb cienia `nexus-billing-cli shadow-compare` (`platnosci.P15`) kończy się przed oknem, przełączenie (`platnosci.P18`) wykonuje `migracja.18` w oknie O1. Migracja nie pisze do bazy `nexus_billing` sama i nie zna klucza Stripe (`architektura-platnosci.md` część P U8).

Istnienie konta w `nexus-identity` (warunek importu) skrypt `platnosci` sprawdza **odczytem `nexus_identity.accounts` rolą migracji identity w tym samym oknie O1**, po przeniesieniu kont — bez zakresu OIDC identity. Rekord, którego `sub` nie ma w `accounts`, nie jest wysyłany (raport „osierocone”).

| Pole źródłowe | Trasa importu | Pole docelowe | Przekształcenie |
|---|---|---|---|
| `platnosci_subskrypcje.uzytkownik` | `POST /api/billing/v1/internal/import/subscriptions` | `account_sub`, `stripe_customers.legacy_reference` | UUID → `sub` bez zmiany, **pod warunkiem istnienia konta w `nexus_identity.accounts`**; nieistniejące (dziś 21) → raport „osierocone”, bez importu (R9); e-mail → `portal_users.id` po adresie; login administratora i `ADMIN_OWNER` → `00000000-0000-0000-0000-0000000000a1` (R10); nierozpoznane → raport |
| `stripe_customer_id` | jw. | `stripe_customers.stripe_customer_id` | 1:1 (dziś 0 niepustych); konflikt dwóch kont na jednym kliencie → raport |
| `stripe_subscription_id`, `okres`, `okres_od`, `okres_do`, `anuluj_na_koniec`, `kupon`, `zdarzenie_at` | jw. | `subscriptions.stripe_subscription_id`, `period`, `current_period_start`, `current_period_end`, `cancel_at_period_end`, `coupon_code`, `last_event_at` | 1:1 (tylko subskrypcja właściciela instalacji) |
| `plan_kod` | jw. | `subscriptions.plan_code` | przez `mapy/plany.json`: `bez_limitu` → `internal_unlimited`; każdy inny plan i stan → konto `free` bez wiersza subskrypcji (brak płacących klientów, `architektura-nexus.md` zał. A.14) |
| `status` | jw. | `subscriptions.status` | `aktywna`→`active` dla subskrypcji właściciela instalacji; pozostałe stany nie tworzą wiersza (`skipped` z powodem — konto Free) |
| subskrypcja właściciela instalacji (`bez_limitu`, `aktywna`) | jw., `source='operator'` | `subscriptions(account_sub = …a1, plan_code='internal_unlimited', status='active', stripe_subscription_id = NULL)` | plan wewnętrzny; `nexus_plan=premium`, `nexus_tier=internal_unlimited` |
| `platnosci_kredyty` (`owner_id`, `saldo`, `przydzielone`, `zuzyte`) | `POST /api/billing/v1/internal/import/credit-opening-balances` | `credit_balances(billing_account_sub, balance, granted, used)` + jeden wpis `credit_ledger` `reason='opening_balance'`, `ref_type='migration'`, `delta = balance` | dla kont istniejących; pole `source_balance_after_last` = ostatnie `saldo_po` w źródle; osierocone (dziś 78, saldo 42 698) — raport, bez importu |
| `platnosci_kredyty_ruchy` (wiersze kont istniejących) | `POST /api/billing/v1/internal/import/credit-ledger-history` | `credit_ledger_history` (tylko odczyt; widoczna w `GET /api/billing/v1/credits/ledger`) | klucz `(source='nexus-ai', source_id = id)`; `powod` bez tłumaczenia (napis źródła), `klucz_stripe` → `stripe_key`, `run_id` → `run_id`, `saldo_po` → `balance_after`; bez wpływu na saldo |
| `platnosci_faktury` | trasa `/api/billing/v1/internal/import/invoices` dopisywana w `nexus-billing` przed oknem, gdy > 0 | `invoices` | dziś 0 |
| `platnosci_kupony` | jw. (gdy > 0) | `coupons` | dziś 0 |
| `platnosci_zdarzenia` (ostatnie 90 dni) | `POST /api/billing/v1/internal/import/stripe-events` | `stripe_events(id, type, status, received_at, processed_at)` | dziś 1 wiersz — rozpoznawanie duplikatów po przełączeniu adresu webhooka |
| `lejek_konta_testowe`, `lejek_zdarzenia` (+ źródła wejścia, parametry marży) | `POST /api/billing/v1/internal/import/funnel` | `funnel_*`, `margin_parameters` | `konto_id` → `account_sub` (dziś 3 / 0) |

Niezmienniki po imporcie (`architektura-platnosci.md` część P rozdz. 6): dla każdego konta `credit_balances.balance = Σ credit_ledger.delta` (= wpis `opening_balance`); `Σ opening_balance` = `Σ saldo` kont istniejących w źródle; dla każdego konta `saldo` źródła = ostatnie `saldo_po` w źródle (spójność księgi źródła sprawdza skrypt przed wysłaniem; niespójne konto → blokada okna z powodem `ksiega-niespojna`).

Metadane obiektów Stripe (`architektura-platnosci.md` część P D9): `metadata.nexus_sub` = `sub`, `metadata.nexus_source` = `nexus-billing`; na subskrypcji także `nexus_plan_code`, `nexus_period`, `nexus_org_id`. Zapis wykonuje `nexus-billing` na wywołanie `POST /api/billing/v1/internal/import/stripe-metadata` (`dry_run: true` w próbie, `false` w O1 po imporcie; `Idempotency-Key: nexus-migracja-<obiekt>`); odpowiedź bez danych osobowych (identyfikator Stripe, `sub`, wynik); dziś 0 obiektów. Dawne klucze `uzytkownik` zostają do końca subskrypcji (odczyt w okresie przejściowym: `nexus_sub`, potem `uzytkownik`). Filtr zdarzeń obcych produktów (wspólne konto Stripe): brak `metadata.nexus_sub` i `client_reference_id` niebędący UUID → `skipped` (`nexus-billing`).

Raport zgodności płatności (`nexus-migracje platnosci` składa go z `GET /api/billing/v1/internal/import/summary` i z własnego odczytu źródła): `liczba subskrypcji kont istniejących ze stanem ≠ brak (źródło) = subscriptions (cel)`; `skipped` z powodem `none` = liczba subskrypcji `brak` kont istniejących; dla każdego konta `saldo (źródło) = credit_balances.balance (cel)`; jeden wpis `opening_balance` na konto; liczba ruchów kont istniejących w źródle = wiersze `credit_ledger_history`; `sha256` posortowanych `(source_id, delta)` źródło = cel; osierocone wykazane licznością i sumą; `shadow-compare` = 0 różnic (warunek `platnosci.P18`).

#### 2.4.4 Skrzynki `@nexus.mail.pl` i `@danaco-nexus.pl` → jeden Stalwart z planem Nexus Mail

Stalwart produkcji ma tę samą wersję (0.16.24) co plan Nexus Mail (`nexus-mail-server/README.md`), więc rekomendacja (D6, zgodna z `architektura-mail.md` D1): **adopcja na miejscu** — produkcyjny Stalwart i jego RocksDB zostają, a zarządzanie przejmuje `nexus-mail` (plan NDJSON z `packages/stalwart-plan` + control-plane). Dane wiadomości nie są kopiowane. IMAP-sync (`imapsync`) tylko dla skrzynek spoza tego serwera (OVH, jeśli istnieją). Wykonanie przełączenia: `mail.13` w oknie O2 (`migracja.19`); migracja dostarcza okno, inwentarz, raport i DNS.

| Źródło | Cel | Przekształcenie |
|---|---|---|
| Stalwart `Domain` (`danaco-nexus.pl`, `nexus.mail.pl`) | control-plane `domains(name, verified_at, …)` + plan Nexus Mail | `POST /v1/domains` z flagą adopcji (bez generowania nowych kluczy); obie domeny jako `SYSTEM_DOMAINS` |
| Stalwart `DkimSignature` `r202609`, `e202609` (pliki `/danaco/poczta/konfiguracja/dkim/<domena>/<selektor>.key`) | control-plane `dkim_keys(domain, selector, stage='active', …)` | rejestracja istniejących kluczy jako aktywnych; rotacja dopiero przez `POST /v1/domains/{name}/dkim/rotate` po oknie (rekordy DNS bez zmian w oknie) |
| Stalwart `Account` (11 kont systemowych) | control-plane `mailboxes(id, address, domain, kind, owner_subject)` | `kind='shared'` dla `postmaster`, `abuse`, `dmarc`, `tlsrpt`, `support`; `noreply` i `administrator` jako konta usługowe planu (bez `owner_subject`) |
| `poczta_skrzynki` (`owner_id`, `adres`, `stalwart_id`, `limit_bajtow`, `stan`, `wstrzymana_at`) | `mailboxes(owner_subject = owner_id, address, quota = limit_bajtow, suspended)` + `nexus_identity.accounts.mailbox_address` | 1:1 (dziś 0) |
| `poczta_skrzynki_hasla` (`stalwart_id`, `etykieta`) | hasła aplikacji Stalwarta zostają w Stalwarcie; wpis w `nexus_mail.app_passwords` | 1:1 (dziś 0); przed przełączeniem katalogu Stalwarta na OIDC każde konto IMAP ma hasło aplikacji (`architektura-tozsamosc.md` rozdz. B.3) |
| `poczta_skrzynki_nagrobki.skrot` | `released_address_hashes(address_sha256, released_at)` | tabela `architektura-mail.md` migracja `0006`; kontrola dostępności sprawdza `released_addresses` i `released_address_hashes` (dziś 0 wierszy) |
| aliasy | `PUT /v1/mailboxes/{id}/aliases` | dziś brak aliasów w planie produkcji |
| skrzynki OVH `@nexus.mail.pl` (jeśli są) | nowe skrzynki w control-plane + `imapsync` z OVH | wymaga haseł klientów albo dostępu administratora OVH — blokada zewnętrzna Z2 |
| DNS `nexus.mail.pl` | `MX 10 mail.danaco-nexus.pl`, `_dmarc`, `mta-sts.`, `autoconfig.`, rekordy DKIM | `deploy/dns/ustaw-dns.py --strefa nexus.mail.pl --etap w3b` (wariant A z `EGZEKWOWANIE-POCZTY.md`) przeniesiony do `nexus-platform/dns/`; **punkt bez powrotu P4** |

Logowanie do poczty: hasło skrzynki pozostaje w Stalwarcie do czasu przełączenia katalogu na OIDC; webmail Nexus Mail loguje przez OIDC (`nexus-identity` jako katalog OIDC Stalwarta — `architektura-tozsamosc.md` rozdz. A.7.2, `aud` `nexus-mail`, `nexus_mailbox`). Konta klientów (gdy powstaną) — bez zmiany hasła.

#### 2.4.5 Pliki Nextcloud → Nexus Cloud (limit Free (bez miejsca na pliki; `architektura-nexus.md` zał. A.14))

Nexus Cloud zostaje na tej samej instancji Nextcloud (`architektura-cloud.md` M1), więc pliki nie są kopiowane — zmieniają się: nazwa bazy, przypisanie konta do `sub`, limit i logowanie. Wykonanie: `cloud.22` (`architektura-cloud.md`) w oknie O3 (`migracja.20`); skrypt migracji `chmura` dostarcza mapę `owner_id` → `sub`, raport przed/po i stan `nad_limitem`.

| Źródło | Cel | Przekształcenie |
|---|---|---|
| baza `nextcloud`, rola instancji | `nexus_cloud_nextcloud`, rola `nexus_cloud_nextcloud_app` | `ALTER DATABASE … RENAME` i `dbname` w `config.php` (`architektura-cloud.md` M1) |
| konto Nextcloud `nexus-<owner.hex>` (dziś 0) | konto `uid` = `sub` (`architektura-cloud.md` M4) | `occ files:transfer-ownership` z mapowaniem `owner_id` → `sub` (mechanizm już używany: `chmura_konta.py:195–197`); stare konto usuwane po sprawdzeniu liczby plików i bajtów |
| folder `/Konta/<owner>` konta `admin` (dziś pusty) | konto `uid` = `sub` właściciela folderu | `occ files:transfer-ownership --path=Konta/<owner>` |
| konto `admin` (65 580 287 B) | konto `uid` = `00000000-0000-0000-0000-0000000000a1` (właściciel instalacji) | `occ files:transfer-ownership admin <sub>` (`architektura-cloud.md` M2), po założeniu konta operatora w identity (O1); pliki przykładowe Nextcloud — decyzja właściciela; `Kopie zapasowe/Klucz aplikacji Android` — sprawa W5 |
| `files` + `produkcja/uzytkownicy/pliki/<xx>/…` (33 pliki) | folder `Nexus AI/` konta w Nexus Cloud + `ai.attachments` (`ai.16`) | zapis przez WebDAV jako właściciel konta; `sha256` z `files.sha256` sprawdzany po zapisie; `files.id` → `nc_fileid` w `migracje.mapowania` dla odnośników z rozmów |
| `oc_preferences.quota` | `quota` = limit planu | Free: 0 (bez plików); plany płatne: miejsce planu z `architektura-nexus.md` zał. A.14 |

Zasady dla kont Free z plikami (Free nie ma miejsca na pliki), rekomendacja D8:

| Sytuacja | Zachowanie |
|---|---|
| konto bez plików | kwota 0, wejście do Nexus Cloud pokazuje baner z propozycją planu Personal Standard |
| konto z plikami w chwili migracji | konto w stanie `nad_limitem`: odczyt, pobieranie, udostępnianie i usuwanie działają; zapis nowych plików zablokowany (natywny limit Nextcloud: `quota` < zajętość; 507 w API); e-mail i baner w Nexus Cloud z zajętością i dwiema drogami: pobrać i usunąć pliki albo wybrać plan z miejscem (Personal Standard 100 MB i wyższe) |
| po 90 dniach w stanie `nad_limitem` | **żadnego automatycznego usuwania**; przypomnienie co 30 dni; decyzja o ewentualnej retencji należy do właściciela (sprawa W6) |
| kosz i wersje | nie wliczane do limitu przez pierwsze 30 dni (kosz Nextcloud czyści się sam: `trashbin_retention_obligation`), potem wliczane |
| konto właściciela instalacji | plan `internal_unlimited` — bez limitu |

Kalendarze i kontakty Nextcloud (CalDAV/CardDAV, `oc_calendars` 8, obiekty VEVENT 11, `oc_cards` 2) → `nexus-calendar` / `nexus-contacts` (JMAP na Stalwarcie): narzędzie `nexus-calendar-migrate` (`architektura-calendar.md`, `calendar.13`) wywoływane przez skrypt `kalendarze-kontakty` (`migracja.09`) w oknie O2; `UID` obiektów zachowany; zapis CalDAV/CardDAV Nextcloud zablokowany od O2 (`architektura-calendar.md` W-C1). Dziś wszystkie należą do konta `admin` (7 kalendarzy użytkownika, 1 systemowy) — właściciel wskazuje, czy są jego (sprawa W7).

#### 2.4.6 Rozmowy, pliki i wiedza → Agent Nexus / Nexus AI / Nexus Memory

Wykonanie: narzędzia usług Premium (`agent-nexus.22`, `memory.15`, `ai.16`, `agents.12`) w oknie O3, wywoływane przez skrypt `agent-i-pamiec` (`migracja.11`) z mapą kont z O1.

| Źródło | Cel | Przekształcenie | Narzędzie |
|---|---|---|---|
| `conversations` (`id`, `owner_id`, `title`, `meta`, `incognito`, `claude_session_id`, daty) | schemat `agent` (`architektura-agent-nexus.md`) | `owner_id` → `user_id` (= `sub`, bez zmiany wartości); `incognito=true` → nie migrować (znika z założenia); `meta.mode='code'` → `code_sessions` w `nexus-workspace` (`workspace.16`) | `agent-nexus.22` |
| `messages` (`content` bloki Messages API, `kind`, `role`, `run_id`, `meta`) | schemat `agent` | 1:1, kolejność po `id`; `content` bez zmian | `agent-nexus.22` |
| `runs`, `run_events`, `tool_calls` | schemat `agent` (historia, tylko odczyt) | `status` `starting`/`running` w chwili okna musi być 0 (warunek wejścia); `strona` → `site` | `agent-nexus.22` |
| `biuro_oczekujace` | `agent.interactions` (`kind='approval'`) | tylko `pending` młodsze niż 7 dni (dziś 0) | `agent-nexus.22` |
| `files` (`conversation_id`, `run_id`, `origin`) | plik w Nexus Cloud (2.4.5) + `ai.attachments`; pliki z `indexed=true` → `memory.items` `subtype=file` ze `source.cloud_path` | powiązanie zamiast kopii treści (dziś `indexed` = 0) | `ai.16`, `memory.15` |
| `produkcja/dane/claude-profil/**` (sesje CLI, 40 plików) | archiwum rozmów w katalogu danych `nexus-agent` + migawka `reason=migration` w `nexus-memory` | przenoszone wyłącznie pliki `.jsonl`, przypisane do rozmowy przez `claude_session_id`; konfiguracja, poświadczenia i pula kont CLI nie przechodzą do Nexusa 2.0; przebieg w przeniesionej rozmowie startuje na Agent SDK z historią z `messages` | `agent-nexus.22`, `memory.15` |
| `research_collections`, `research_sources`, `research_notes` | `memory.items` (`kind=project`, `kind=document`) + `memory.sources` | 1:1 (dziś 0) | `memory.15` |
| `research_reports` | `ai.research_reports` | z `conversation_id` po odwzorowaniu rozmów (dziś 0) | `ai.16` |
| Qdrant `nexus_documents` (nie istnieje), `nexus_documents_demo` (3 punkty) | kolekcje najemców `nexus-memory` | nic do przeniesienia; demo nie migrować | `memory.15` |
| `agenci_uzytkownika` | definicje `scope=user` w `nexus-agents` | 1:1 (dziś 0) | `agents.12` |
| `kod/` (3 katalogi) | projekty `personal` właściciela w `nexus-workspace` (katalogi po UUID) | historia `git` zachowana, suma sha256 drzewa | `workspace.16` |
| `strony/` (3 witryny, metadane `.meta/<adres>.json`) | `builder.sites`, `site_files`, `site_versions`, `deployments` | strony bez `owner_id` → `ADMIN_OWNER`; adres `/s/<adres>` → 301 na host hostingu `nexus-builder` (4.3 B) | `builder.19` |

Zasady dla klientów z planem i bez (rekomendacja D9; Free nie ma AI — zlecenie; zgodne z `architektura-agent-nexus.md` „Dane do migracji”):

| Konto | Rozmowy, zapisy sesji agenta, wiedza | Pliki rozmów | Kredyty |
|---|---|---|---|
| Premium (`nexus_plan=premium`) | pełna historia w Agent Nexus i Memory od pierwszego logowania | w Nexus Cloud (`Nexus AI/`) i powiązane z rozmowami | saldo i księga przeniesione, aktywne |
| Free (dziś: 2 konta portalu, plan `start`, bez opłaconej subskrypcji) | rozmowy **tylko do odczytu i eksportu**, bez nowych przebiegów (402 `wymagany-premium`, `architektura-agent-nexus.md`); pamięć bez dostępu agenta; eksport w Nexus Home (ZIP: JSON rozmów + Markdown) — eksport nie jest funkcją AI; pełny dostęp natychmiast po zakupie Premium; po 180 dniach bez Premium usunięcie z zawiadomieniem 30 i 7 dni wcześniej (termin — sprawa W8) | w Nexus Cloud (pliki są danymi klienta, wliczane do limitu planu; w Free stan `nad_limitem`) | saldo przeniesione, widoczne w Nexus Wallet, używalne po zakupie Premium (`architektura-platnosci.md` część P, `solutions/14-r14.md`) |
| właściciel instalacji (`bez_limitu`) | jak Premium | jak Premium | jak Premium |

#### 2.4.7 Nexus One i `nexus-mail-accounts`

| Źródło | Liczność | Odwzorowanie |
|---|---|---|
| `nexus-account` produkcja (konta, urządzenia, Sync) | 0 | nic do przeniesienia; skrypt `nexus-one` potwierdza 0 przed oknem i blokuje okno, jeśli > 0 (wtedy: konto → istniejące `sub` po adresie e-mail tylko za zgodą konta, `sync.entities` bez zmian, bo kluczem jest już `sub`; `architektura-nexus.md` ADR 5) |
| `nexus-mail-accounts` (`users`) | 0 | nic do przeniesienia; ten sam warunek blokujący (`architektura-tozsamosc.md` rozdz. B.4 W6); przy > 0: `users.password_hash` (Argon2) → `password_credentials`, `totp_credentials` → `totp_factors`, `organizations` → `nexus_identity.organizations` — tym samym skryptem bazodanowym `migrations/tozsamosc` i rolą migracji identity w oknie O1 (rozszerzenie `przenies.py` o źródło `nexus-mail-accounts`, nowe `sub` dla kont bez odpowiednika w `portal_users`); bez zakresu OIDC i bez trasy importu identity (5.3, R3) |
| klienci OIDC `nexus-mail-accounts` (`oidc_clients` 3) | 3 | nie przenosić; aplikacje Nexus Mail rejestruje `nexus-identity` w `clients.json` (`architektura-tozsamosc.md` A.4.5) |

#### 2.4.8 Profil i ustawienia → `nexus-home` (model `architektura-home.md` rozdz. 2.5, mapa kluczy 2.6.1)

Wykonanie: skrypt `profil-i-ustawienia` (`migracja.23`) w oknie O1, po przeniesieniu kont; zapis skryptem `migrations/home/przenies.py` rolą `nexus_home_migrator` z prawem zapisu tylko w oknie (wzór drogi identity; `architektura-home.md` rozdz. 2.5; R8 zamknięte).

| Pole źródłowe | Pole docelowe | Przekształcenie |
|---|---|---|
| `portal_users.company` | `account_profile.company` | bez zmiany (limit 200 znaków jak `models/portal.py`) |
| — | `account_profile.created_at`, `updated_at` | `portal_users.created_at`, `updated_at` |
| `ustawienia_konta.dane.motyw` (`system`, `dark`, `light`; domyślnie `dark`) | `shared_preferences.theme` | wartości te same; brak wpisu → `dark` (dzisiejsza wartość domyślna, `architektura-home.md` 2.6.4 — klient nie widzi zmiany wyglądu) |
| `ustawienia_konta.dane.ograniczony_ruch` | `shared_preferences.reduced_motion` | bez zmiany |
| `ustawienia_konta.dane.modul_startowy` (domyślnie `chat`) | `shared_preferences.start_app` | przez `mapy/moduly-adresy.json` (np. `poczta` → `mail`, `kalendarz` → `calendar`, `cloud` → `cloud`); moduł Premium (`chat`, `kod`, `strony`, …) przy koncie Free → `home` (w Free start tylko z aplikacji Free) |
| `ustawienia_konta.dane.wysylka` | `app_settings(app_id='ai').settings.send_key` | `enter`/`ctrl-enter` bez zmiany |
| `ustawienia_konta.dane.glos` | `app_settings(app_id='ai').settings.voice` | bez zmiany; obowiązuje `architektura-home.md` rozdz. 2.6.1 i `ai.16` — `memory.15` tego ustawienia nie przenosi |
| — | `shared_preferences.version`, `updated_by` | `1`, `migration` |
| `ustawienia_konta.updated_at` | `shared_preferences.updated_at` | bez zmiany |
| — | `onboarding_state.stage` | `completed` dla kont zmigrowanych (konto nie jest nowe) |

Dziś `ustawienia_konta` = 0 wierszy, więc dla 3 kont powstają wartości domyślne Nexus Home; skrypt i tak obsługuje każdy klucz `POLA`.

#### 2.4.9 Grupy — bez migracji

Tabele `grupy`, `grupy_czlonkowie`, `grupy_zaproszenia` mają dziś 0 wierszy, a plan grupowy z miejscami nie istnieje w ofercie Nexus 2.0 (`architektura-nexus.md` zał. A.14). Organizacje Business powstają od nowa w `nexus-identity` po weryfikacji domeny (`architektura-tozsamosc.md` A.4.4). Skrypt `przenies.py` sprawdza w oknie O1, że tabele są puste; wiersz w którejkolwiek → raport i blokada okna z powodem `grupy-niepuste` (decyzja właściciela przed migracją). Odsyłacze `/portal/grupa?zaproszenie=` → 301 na ofertę planu Business w Nexus Home.

### 2.5 Interfejsy

#### 2.5.1 Polecenia (CLI)

| Polecenie | Wejście | Wyjście |
|---|---|---|
| `nexus-migracje inwentarz` | konfiguracja źródeł (`/etc/danaco/nexus-platform/migracje.env`, 0600) | `raport-inwentarz-<znacznik>.json` (liczności i sumy, bez treści) |
| `nexus-migracje <skrypt> --proba` | jak wyżej + konfiguracja celu | raport zgodności „co by się stało”, skrót planu (`sha256` listy operacji) |
| `nexus-migracje <skrypt> --wykonaj --potwierdz <skrót>` | skrót z próby (wykonanie odmawia przy innym skrócie — dane źródła zmieniły się od próby) | raport zgodności po wykonaniu |
| `nexus-migracje uzgodnij` | źródło i cel | raport różnic dobowych w okresie podwójnego działania |
| `nexus-migracje przekierowania generuj` / `sprawdz --host <adres>` | `mapy/przekierowania.json` + `adresy-witryny.json` z przypiętej wersji `nexus-website` | `caddy/przekierowania-migracji.caddy`; raport sprawdzenia (status, liczba skoków, `Location`) |

#### 2.5.2 Droga zapisu do składników docelowych

Każdy składnik ma jedną drogę zapisu, ustaloną przez właściciela (identity i Nexus Home — skrypt bazodanowy rolą `_migrator` w oknie; billing — trasy importu `architektura-platnosci.md` część P rozdz. 6; aplikacje Free i usługi Premium — trasy importu `/api/<id>/v1/internal/import/*` z zakresem `nexus.<id>.internal` albo narzędzie właściciela):

| Składnik | Droga zapisu | Tryb próbny | Uwierzytelnienie | Źródło ustalenia |
|---|---|---|---|---|
| `nexus-identity` | skrypt bazodanowy `nexus-platform/migrations/tozsamosc/przenies.py` + `sprawdz.py` (wspólny artefakt `tozsamosc.10` i planu migracji) | `--proba` w transakcji wycofywanej na końcu | rola `nexus_identity_migrator` (konwencja `architektura-platforma.md` część E rozdz. 5.1.1; INSERT do tabel A.5 i `event_outbox`, SELECT `accounts`), prawo zapisu nadawane przed O1, odbierane po O1; **bez klienta OIDC i bez zakresu identity** | `tozsamosc.10`, `architektura-tozsamosc.md` D24 |
| `nexus-billing` | trasy `/api/billing/v1/internal/import/{subscriptions,credit-opening-balances,credit-ledger-history,stripe-events,org-subscriptions,funnel,stripe-metadata}`, `GET …/summary`; `nexus-billing-cli shadow-compare` (konto usług billing) | parametr `dry_run` we wszystkich trasach importu (`architektura-platnosci.md` część P rozdz. 6) i `GET …/summary` | klient `nexus-platform-migrations-service` (`client_credentials`, `private_key_jwt`), zakres `nexus.billing.internal` | `architektura-platnosci.md` część P rozdz. 6; `platnosci.P04`, `platnosci.P15`, `platnosci.P17`, `platnosci.P18`; `architektura-nexus.md` zał. A.4 |
| `nexus-home` | skrypt `nexus-platform/migrations/home/przenies.py` (tabele `account_profile`, `shared_preferences`, `app_settings`, `onboarding_state`) | `--proba` w transakcji wycofywanej na końcu | rola `nexus_home_migrator` z prawem zapisu tylko w oknie O1 | `architektura-home.md` rozdz. 2.5 |
| `nexus-mail` | control-plane `POST /v1/domains` (adopcja), `POST /v1/mailboxes`, `PUT /v1/mailboxes/{id}/aliases`; `apply --dry-run` planu | `apply --dry-run`, `imapsync --dry` | token usługowy control-plane (`SERVICE_TOKENS` → klient `nexus-mail-control-plane`, `architektura-tozsamosc.md` rozdz. A.4.5) | `mail.10`, `mail.13` |
| `nexus-cloud` | `occ files:transfer-ownership`, `occ user:setting … quota`, WebDAV jako właściciel konta | `occ … --dry-run` tam, gdzie polecenie go ma; inaczej raport przed | konto usług instancji Nextcloud | `architektura-cloud.md` M1–M4, `cloud.22` |
| `nexus-calendar`, `nexus-contacts` | `nexus-calendar-migrate` (CalDAV/CardDAV → Stalwart; notatki) | `--sprawdz` | konto usługowe migracji ważne tylko w O2 | `architektura-calendar.md`, `calendar.13` |
| `nexus-agent`, `nexus-ai`, `nexus-memory`, `nexus-agents`, `nexus-workspace`, `nexus-builder` | narzędzia `agent-nexus.22`, `ai.16`, `memory.15`, `agents.12`, `workspace.16`, `builder.19` (skrypty `nexus-platform/migrations/<id>`, CLI składnika albo trasy `/api/<id>/v1/internal/import/*` — według planu właściciela) | tryb próbny każdego narzędzia (wymóg migracji: `--proba` z raportem JSON) | trasy importu: klient `nexus-platform-migrations-service` z `nexus.<id>.internal`; CLI — według właściciela | `architektura-agent-nexus.md` … `architektura-builder.md` |

Klient OIDC migracji (rejestr `architektura-tozsamosc.md` rozdz. A.4.5, nazwa według konwencji `architektura-nexus.md` zał. A.4): **`nexus-platform-migrations-service`**, `private_key_jwt`, `client_credentials`. Zakresy (`architektura-nexus.md` zał. A.4): wyłącznie `nexus.billing.internal` oraz zakresy importu `nexus.<id>.internal` dla składników, których właściciele wybrali trasy importu (`cloud`, `agent`, `memory`, `workspace`, `builder`). **Żadnego zakresu `nexus.identity.internal`**: dane tożsamości przenosi skrypt bazodanowy rolą migracji, istnienie kont skrypt `platnosci` sprawdza tą samą rolą w oknie O1, a listę odbiorców komunikatów bierze z mapy kont okna O1 (4.4). Klient migracji tożsamości nie istnieje (`architektura-tozsamosc.md` D20). Klient jest `enabled=false` poza oknami i próbami (przełącza operator przez panel; kontrola po każdym oknie: `GET /api/identity/v1/internal/admin/clients/nexus-platform-migrations-service` → `enabled=false`; `doctor` ostrzega, gdy klient jest włączony dłużej niż 6 h).

Wspólny wymóg dla narzędzi składników: wyjście JSON w formacie raportu 2.6 albo przeliczalne na niego (`zrodlo`, `cel`, `sumy`, `rozbieznosci`, `pominiete`), kod wyjścia 0 tylko przy zgodności 100%, ponowne uruchomienie bez zmian stanu (idempotencja).

#### 2.5.3 Zdarzenia (koperta `architektura-nexus.md` zał. A.5)

| `type` | `source` | Kiedy | `data` |
|---|---|---|---|
| `identity.account.created` | `nexus-identity` | w oknie O1, dla każdego przeniesionego konta — wiersz `event_outbox` zapisuje `przenies.py` w transakcji przeniesienia, publikuje worker identity | według `architektura-tozsamosc.md` rozdz. A.4.6 i `architektura-nexus.md` zał. A.6: `kind` (`regular`/`trial`/`operator`), `email`, `email_verified`, `locale`, **`method = "migration"`**, `organization_id`; bez `zrodlo` i `nexus_ai_id` (`sub` = dawny identyfikator). **To zdarzenie jest ogłoszeniem konta zmigrowanego** — licznik `identity.account.created` z `method=migration` jest miarą `migracja.18` |
| `billing.entitlements.changed` | `nexus-billing` | po imporcie, dla kont z subskrypcją | jeden schemat z `architektura-nexus.md` zał. A.6: `org_id`, `previous`, `changed_features`, `reason = "migration"` (wartość słownika `reason`) |
| **`platform.migration_step.completed`** | `nexus-platform` (`migrations`) | po każdym przebiegu skryptu w trybie `wykonaj` (nie po próbie) | według `architektura-nexus.md` zał. A.6: `script` (nazwa skryptu z 4.5, np. `tozsamosc`, `platnosci`), `report_sha256` (`sha256` pliku raportu zgodności 2.6), `compliant` (bool: `zgodnosc_licznosci_procent = 100` i `rozbieznosci = []`), `window` (`O1`/`O2`/`O3` albo `null` dla `uzgodnij` i `inwentarz`); bez danych osobowych i bez identyfikatorów kont. Konsument: panel operatora (`architektura-platforma.md` część E, widok okien migracji) |

Nie powstaje osobne zdarzenie konta migracji: gotowość konta ogłasza `identity.account.created` z `method=migration`, gotowość danych — `platform.migration_step.completed`. `identity.session.revoked` z `reason=migration` nie jest publikowane dla sesji przeniesionych (kryterium `migracja.05`: 0 takich zdarzeń).

Testy schematów: `migrations/testy/test_zdarzenia.py` sprawdza każde zdarzenie wobec `nexus-platform/contracts/zdarzenia/<type>.v1.json` (`architektura-nexus.md` zał. A.5); `platform.migration_step.completed` — tylko cztery pola `data` (schemat z `additionalProperties: false`), bez adresów e-mail.

### 2.6 Model danych składnika

Baza `nexus_platform`, schemat `migrations` (rola `nexus_platform_app`):

| Tabela | Klucz | Kolumny |
|---|---|---|
| `przebiegi` | `id` UUID | `skrypt`, `tryb` (`proba`/`wykonaj`), `skrot_planu`, `okno` (`O1`–`O3` albo `NULL`), `rozpoczety_at`, `zakonczony_at`, `wynik` (`zgodny`/`niezgodny`/`blad`), `raport` JSONB, `operator`, `wersja_artefaktu` |
| `mapowania` | (`rodzaj`, `id_zrodla`) | `id_celu`, `przebieg_id`, `utworzone_at` — rejestr idempotencji (np. `file` → `nc_fileid`, `session` → `browser_sessions.id`) |
| `punkty_cofniecia` | `id` | `nazwa` (P-C1 … P-C5), `zatwierdzony_przez`, `zatwierdzony_at`, `sciezka`, `sha256`, `usunac_po` |
| `okna` | `id` | `nazwa` (O1–O3), `kroki_powiazane` (np. `["tozsamosc.10", "platnosci.P18"]`), `plan_od`, `plan_do`, `start_at`, `koniec_at`, `stan` |
| `event_outbox` | `id` UUID (= `id` koperty) | `stream`, `envelope` JSONB, `attempts`, `last_error`, `created_at`, `published_at` (rozstrzygnięcie 2) |

Format raportu zgodności (`raport.py`):
```json
{
  "skrypt": "tozsamosc", "tryb": "proba", "skrot_planu": "sha256:…",
  "okno": "O1", "wersja_artefaktu": "20261101-030000-abcdef12",
  "zrodlo": {"portal_users": 2, "settings.admin": 1, "sessions_wazne": 10, "device_tokens": 3},
  "cel": {"accounts": 3, "password_credentials": 3, "browser_sessions": 10, "device_keys": 3},
  "sumy": {"sha256_skrotow_hasel_zrodlo": "…", "sha256_skrotow_hasel_cel": "…"},
  "rozbieznosci": [], "pominiete": {"osierocone": 0, "wygasle_sesje": 0},
  "zgodnosc_licznosci_procent": 100.0
}
```
Raport nie zawiera adresów e-mail, nazw, treści ani tytułów — tylko liczności, identyfikatory techniczne w sumach kontrolnych i powody odrzuceń (test `test_raport_bez_tresci`).

### 2.7 Zależności

| Od | Czego migracja potrzebuje | Krok właściciela |
|---|---|---|
| `tozsamosc` | model A.5 (`accounts`, `password_credentials`, `browser_sessions` z `legacy_cookie`, `device_keys`, `deletions`, `deletion_receipts`), przyjmowanie UUID dowolnej wersji, przyjmowanie dawnych ciasteczek (D34), rejestr klientów z `nexus-platform-migrations-service` (tylko zakresy billing i usług z trasami importu), trasa `forward_auth`, skrypt `migrations/tozsamosc`, wydanie przed O1 | `tozsamosc.04`, `tozsamosc.05`, `tozsamosc.08`–`tozsamosc.11`, `tozsamosc.16`, `tozsamosc.17` |
| `platnosci` część P | trasy importu rozdz. 6 z `dry_run`, `shadow-compare`, wydanie; przełączenie webhooka w O1 (wykonuje `migracja.18`) | `platnosci.P04`, `platnosci.P15`, `platnosci.P17`, `platnosci.P18` |
| `home` | model 2.5, rola `nexus_home_migrator`, trasy BFF `auth/login` (w tym `screen=register`), trasy ekranów (`/account`, `/devices`, `/settings`, `/billing`, `/premium`, `/organization/join`), `POST /share-target`, miejsce banera | `home.03`, `home.04`, `home.07`, `home.12` |
| `solutions/14-r14.md` | `mapy/plany.json`: dwa wpisy (`bez_limitu` → `internal_unlimited`, pozostałe → `free`) | — |
| `platnosci` część U | aliasy zakresów (`nexus.assistant` → `nexus.agent`), reguła 402 dla danych AI kont Free | — |
| właściciel (rozstrzygnięcie 18) | decyzja adresów (wariant poddomen — rekomendacja); pliki `urls.production.json` / `urls.preview.json` (wzorce `platforma.K02`), z których generowana jest kolumna „Nowy adres” tabeli 4.3 | najpóźniej dzień 30 harmonogramu (`plan-wykonawczy-nexus.md` D2) |
| `witryna` | `adresy-witryny.json` w każdej wersji witryny, porównanie treści 1:1, `akceptacja.json` i przełączenie | `witryna.09`, `witryna.15`–`witryna.17` |
| `platforma` część E | role baz według konwencji 5.1.1 (`nexus_<id>_app`, `nexus_<id>_migrator`), jednostka `danaco-nexus-platform-migracja@<krok>.service` (rejestr, wiersz `migracja`), Caddy z jednego źródła z kolejnością `identity` → `home` → `platform` → `one` → `migracja` → `website`, polecenie `uslugi migruj`, strona „prace serwisowe”, panel operatora (widok `migracje.przebiegi`) | `platforma.E12`, `platforma.E15`, `platforma.E19`, `platforma.E28` |
| `platforma` część W | repozytorium `nexus-platform`, bramka (Python 3.12.14), przedsionek ekosystemu, promocja publiczna i cofnięcie | `platforma.W04`, `platforma.W11`, `platforma.W12` |
| `mail` | adopcja Stalwarta (próba i przełączenie) | `mail.10`, `mail.13` |
| `cloud`, `calendar`, `contacts` | przełączenie Nextcloud; `nexus-calendar-migrate` | `cloud.22`, `calendar.13` |
| usługi Premium | narzędzia migracji z trybem próbnym i raportem 2.6; wersje klientów natywnych przed wygaszeniem `nxd_` | `agent-nexus.22`, `ai.16`, `memory.15`, `agents.12`, `workspace.16`, `builder.19`, `r09.12` |
| `platforma`, moduły r15 | migracja `portal_messages` i `portal_content` do modułów `support` i `help` | `r15.08`, `r15.14` |

### 2.8 Przechodzi / wydzielić / zbudować / wygasić

| Rodzaj | Źródło → miejsce docelowe |
|---|---|
| przechodzi | `danaco-nexus-pl/narzedzia/caddy.mjs` (generator `redir`) → wzorzec `nexus_migrations/skrypty/przekierowania.py`; `danaco-nexus-pl/src/dane/przekierowania.json` (10 wpisów) → zastąpione przez `adresy-witryny.json` witryny (`architektura-witryna.md` rozdz. 5.4) i `migrations/mapy/przekierowania.json`; `deploy/caddy/danaco-nexus.caddy` w. 131–141 (9 przekierowań) → ta sama mapa; `deploy/dns/ustaw-dns.py` i `danaco-nexus.pl.json` → `nexus-platform/dns/`; `chmura_konta.py` (`files:transfer-ownership`, `user:add`) → wzorzec dla `cloud.22` |
| wydzielić | logika kluczy subskrypcji (`platnosci/zdarzenia.py:_wlasciciel_konta`) — normalizacja kluczy → reguła tras importu `architektura-platnosci.md` część P rozdz. 6 (`account_sub`); `usuwanie_konta.py` kolejność usuwania → wzorzec raportu „osierocone”; `api/modules/konto.py` `POLA` → `mapy/ustawienia-home.json` |
| zbudować od nowa | pakiet `nexus_migracje` (CLI, źródła tylko do odczytu, raporty, uruchamianie narzędzi składników), `migrations/tozsamosc/{przenies,sprawdz}.py`, `uzgodnij`, szablony komunikatów, mapa modułów na aplikacje i adresy |
| wygasić (po punktach bez powrotu) | tabele kont, sesji, OIDC, płatności i rozmów w bazie `nexus` (stan tylko do odczytu, potem usunięcie — decyzja W9); `nexus-mail-accounts` (baza `accounts`, `tozsamosc.21`); `nexus-account` drugiego toru jako dostawca kont (Sync zostaje w `nexus-one`); trasy `/portal/konto*`, `/zaloguj`, `/wyprobuj` w aplikacji; klucze `nxd_` po warunku `architektura-tozsamosc.md` rozdz. B.4 W7; poczta OVH dla `nexus.mail.pl` |

### 2.9 Bezpieczeństwo i limity

- Źródła wyłącznie tylko do odczytu (`default_transaction_read_only=on`, test SQLSTATE 25006 przy próbie `INSERT`); zapis do celu wyłącznie drogami z 2.5.2; uprawnienia zapisu ról `nexus_identity_migrator` i `nexus_home_migrator` do tabel danych odbierane po oknie (kontrola: `SELECT has_table_privilege('nexus_identity_migrator', 'nexus_identity.app.accounts', 'INSERT')` = false poza oknem; rola jako właściciel schematu zostaje dla migracji schematu Alembic); klient `nexus-platform-migrations-service` `enabled=false` poza oknem, wyłącznie z `nexus.billing.internal` i `nexus.<id>.internal`.
- Skróty haseł nie opuszczają serwera, nie trafiają do raportów ani dzienników (raport ma tylko `sha256` z połączonych skrótów); zdarzenia bez skrótów, tokenów i adresów (`architektura-nexus.md` zał. A.5).
- Sekrety (klucz prywatny klienta `nexus-platform-migrations-service`, klucz API Stalwarta) w `/etc/danaco/nexus-platform/migracje.env` i pliku klucza (0600, root), nigdy w repozytorium; klucze Stripe zostają w sekretach `nexus-billing` (`platnosci.P14`) — migracja ich nie czyta.
- Izolacja kont: import odrzuca rekord, którego `owner_id` nie istnieje w `nexus-identity` (raport „osierocone”).
- Wykonanie tylko z próbą o tym samym skrócie planu (`--potwierdz`), co chroni przed migracją danych zmienionych po próbie.
- Limity: wsady po 500 rekordów; pliki strumieniowo; okno O3 ogranicza przepustowość WebDAV do 50 MB/s (245 MB stron + 1,9 MB plików — kilka sekund).
- Punkty cofnięcia (kopie) tylko po zatwierdzeniu właściciela (rozdz. 4.2), w `kopie/<data>-migracja/` z wpisem w `OPIS.md`, z datą usunięcia.

---

## 4. Rozwiązanie r10 — migracja obecnych klientów i danych

### 4.1 Zasady

1. **Bez ponownej rejestracji i bez nowego hasła**: `sub` = `portal_users.id` (potwierdzone, 2.4.1), skróty Argon2 przenoszone bajtowo, sesje przeglądarkowe i klucze `nxd_` przenoszone.
2. **Źródła nietknięte do punktu bez powrotu**: migracja czyta źródła tylko do odczytu i pisze do nowych baz; cofnięcie do P1 polega na przełączeniu ruchu i połączeń z powrotem, bez odtwarzania danych.
3. **Magazyny na miejscu** (Stalwart, Nextcloud) zmieniają się tylko w oknach i tylko z punktem cofnięcia zatwierdzonym przez właściciela.
4. **Adresy techniczne bez przekierowań**: `/api/*`, `/oauth/*`, `/.well-known/*`, Sync i aktualizacje Nexus One są podawane przez proxy (przekierowanie gubi nagłówek `Authorization` i ciało `POST`). Przekierowania 301 dotyczą wyłącznie stron oglądanych w przeglądarce; formularze i `POST` dostają 308.
5. **Free bez AI**: dane AI kont Free tylko do odczytu i eksportu; nowe przebiegi po zakupie Premium.
6. **Każdy krok ma tryb próbny i raport zgodności**; wykonanie bez zgodnego skrótu próby jest odrzucane.
7. **Jedno okno na jedną zmianę**: okna migracji są tymi samymi oknami, w których właściciele składników przełączają produkcję (4.2.1); plan główny nie planuje osobnych okien.

### 4.3 Przekierowania 301 — pełna tabela

Wariant adresów: **poddomeny** — rekomendacja `architektura-nexus.md` rozdz. 7.4 i 19 (decyzja właściciela, rozstrzygnięcie 18; termin: najpóźniej dzień 30 harmonogramu — `plan-wykonawczy-nexus.md` D2). Wiążące w obu wariantach: witryna zawsze pod `https://danaco-nexus.pl/`, wystawca OIDC i ekran logowania `/zaloguj` na `danaco-nexus.pl`, Nexus Home nigdy pod `/` domeny głównej.

**Kolumna „Nowy adres” jest generowana z `urls.<etap>.json`** (pliki `urls.production.json` i `urls.preview.json`, wzorce `platforma.K02` — jedyne miejsce zmiany adresów). Mapa `migrations/mapy/przekierowania.json` zapisuje cele wyłącznie symbolami, a generator `nexus-migracje przekierowania generuj --urls urls.<etap>.json` rozwija je przy budowie artefaktu:

| Symbol w mapie | Klucz w `urls.<etap>.json` | Poddomeny, produkcja | Ścieżki, produkcja | Przedsionek ekosystemu (poddomeny) |
|---|---|---|---|---|
| `{wystawca}` | `issuer` | `https://danaco-nexus.pl` | `https://danaco-nexus.pl` | `https://test.danaco-nexus.pl` |
| `{witryna}` | `website` | `https://danaco-nexus.pl` | `https://danaco-nexus.pl` | `https://test.danaco-nexus.pl` |
| `{home}` | `apps.home` | `https://home.danaco-nexus.pl` | `https://danaco-nexus.pl/home` | `https://home.test.danaco-nexus.pl` |
| `{app:<id>}` (np. `{app:ai}`, `{app:mail}`) | `apps.<id>` | `https://<id>.danaco-nexus.pl` | `https://danaco-nexus.pl/<id>` (także usługi Premium — bez prefiksu `/premium/`) | `https://<id>.test.danaco-nexus.pl` |
| `{hosting:builder}` | `hosting.builder` | domena hostingu stron `nexus-builder` (`architektura-builder.md`) | jw. | jw. dla przedsionka |

Klucze `issuer`, `website`, `apps.<id>`, `hosting.builder` są polami schematu `urls.schema.json` (`platforma.K02`); test `test_symbole_zgodne_ze_schematem_urls` czyta schemat z przypiętej wersji `nexus-platform`. Tabele B i D poniżej podają cel symbolem i — dla czytelności — jego rozwinięcie w wariancie poddomen. Wszystkie przekierowania zachowują zapytanie (`{?query}`), chyba że wiersz mówi inaczej. Kolumna „Okno” mówi, od kiedy wiersz działa na produkcji.

Ścieżki ekranów Nexus Home według tras SPA (`architektura-home.md` decyzja 23): `/account`, `/security`, `/devices`, `/settings`, `/billing`, `/premium`, `/support`, `/notifications`, `/organization/join`; `POST /share-target` (308) należy do Nexus Home (`home.12`: `POST /share-target`, `GET /share/{id}`, dostarczenie do Cloud i Mail). Logowanie i rejestracja: ekran logowania Nexus Home podawany na hoście wystawcy pod `/zaloguj` (`architektura-home.md` rozdz. 2.8); trasy BFF `GET /api/home/v1/auth/login` i `GET /api/home/v1/auth/login?screen=register` (te same, w które celuje witryna, `architektura-witryna.md` rozdz. 7.1). Rejestracja to ekran `/zaloguj?interakcja=<id>` z krokiem `register` (`architektura-tozsamosc.md` A.4.1). Tabela kieruje `/wyprobuj` na trasę BFF `auth/login?screen=register`, która zawsze startuje `/oauth/authorize` z `prompt=create`.

**A. Domena główna — witryna i portal treści** (wiersze generowane z `adresy-witryny.json` przypiętej wersji `nexus-website`, `architektura-witryna.md` rozdz. 5.4; wartości według `architektura-witryna.md` rozdz. 5.4.1 — obowiązuje `architektura-witryna.md` D2; okno: O3 = `witryna.17`)

| Stary adres | Nowy adres | Kod | Źródło reguły / uwagi |
|---|---|---|---|
| `/` | `/` (strona ekosystemu) | — | treść zmienia się, adres nie |
| `/portal` | `/` | 301 | `architektura-witryna.md` rozdz. 5.4.1 |
| `/portal/oferta` | `/premium` | 301 | `architektura-witryna.md` rozdz. 5.4.1 |
| `/portal/funkcje` | `/premium/ai` | 301 | `architektura-witryna.md` rozdz. 5.4.1 |
| `/portal/zastosowania`, `/zastosowania` | `/premium#zastosowania` | 301 | `architektura-witryna.md` rozdz. 5.4.1; `/zastosowania` dziś 301 do `/portal/zastosowania` (dzisiejszy `deploy/caddy/danaco-nexus.caddy`) — jeden skok zamiast dwóch |
| `/portal/narzedzia` | `/premium/agent/narzedzia` | 301 | `architektura-witryna.md` rozdz. 5.4.1 |
| `/portal/cennik`, `/portal/kontakt`, `/portal/prywatnosc`, `/portal/regulamin`, `/portal/cookies` | `/cennik`, `/kontakt`, `/prywatnosc`, `/regulamin`, `/cookies` | 301 | `architektura-witryna.md` rozdz. 5.4.1 |
| `/portal/szukaj` | `/pomoc/szukaj` | 301 | `architektura-witryna.md` rozdz. 5.3 (wyszukiwarka treści witryny; nie Nexus Search) |
| `/portal/blog` | `/blog` | 301 | `architektura-witryna.md` D2 |
| `/portal/blog/<adres>` | `/blog/<adres>` | 301 | `architektura-witryna.md` D2; ten sam `<adres>` |
| `/portal/wiedza`, `/portal/wiedza/<adres>` | `/wiedza`, `/wiedza/<adres>` | 301 | `architektura-witryna.md` D2 |
| `/portal/dokumentacja` | `/pomoc` | 301 | `architektura-witryna.md` D2 |
| `/portal/dokumentacja/<adres>` | `/pomoc/<aplikacja>/<adres>` | 301 | `architektura-witryna.md` D2; `<aplikacja>` z pola `aplikacja` pozycji eksportu (9 dzisiejszych pozycji → `ai`; przydział potwierdza r15) — wiersze per pozycja z `adresy-witryny.json` |
| `/portal/s/<adres>` | `/strony/<adres>` | 301 | `architektura-witryna.md` D2; `/s/` zostaje dla stron klientów (wiersz B) |
| `/portal/rss.xml`, `/portal/atom.xml` | `/blog/rss.xml`, `/blog/atom.xml` | 301 | `architektura-witryna.md` D2; `id`/`guid` wpisów bez zmian |
| `/nexus` | `/premium` | 301 | dziś `redir /nexus /` (dzisiejszy `deploy/caddy/danaco-nexus.caddy`) — cel zmieniony, nadal jeden skok |
| `/start` | `/` | 301 | `przekierowania.json` (`/nexus`) |
| `/cennik`, `/kontakt`, `/prywatnosc`, `/regulamin`, `/cookies` | bez zmiany (strony witryny) | — | dzisiejsze 301 do `/portal/*` (dzisiejszy `deploy/caddy/danaco-nexus.caddy`) **usunąć** w O3, inaczej pętla |
| `/index.html`, `/<ścieżka>/`, `/<ścieżka>.html` | ścieżka kanoniczna | 301 | reguła we wpisie witryny w rejestrze składników (`architektura-witryna.md` rozdz. 10.3), nie w mapie migracji |

**B. Domena główna — aplikacja Nexus AI → aplikacje Nexus 2.0** (mapa `mapy/przekierowania.json`; cel jako symbol, w nawiasie rozwinięcie w wariancie poddomen)

| Stary adres | Nowy adres | Kod | Okno | Uwagi |
|---|---|---|---|---|
| `/zaloguj`, `/zaloguj?next=…` | bez zmiany adresu — ekran logowania Nexus Home na hoście wystawcy (`{wystawca}/zaloguj`) | — | O1 | `/zaloguj` jest ekranem Nexus Home, nie celem przekierowania; wejście bez `interakcja` ekran przekazuje do `{home}/api/home/v1/auth/login`, a `next` z dawnej aplikacji zamienia na `return_to` tylko po walidacji Nexus Home (ścieżki starej aplikacji odrzucane) |
| `/wyprobuj` | `{home}/api/home/v1/auth/login?screen=register&plan=free&source=witryna-wyprobuj` (`https://home.danaco-nexus.pl/…`) | 301 | O1 | konto Free zamiast konta próbnego; trasa BFF Nexus Home z parametrami `architektura-witryna.md` rozdz. 7.1 (`plan`, `source`); drugi skok: `/oauth/authorize?prompt=create` → ekran `/zaloguj?interakcja=<id>` z krokiem `register` |
| `/portal/konto?token=…` (odzyskiwanie hasła) | `{wystawca}/zaloguj/nowe-haslo` | 301 | O1 | ekran Nexus Home (`architektura-tozsamosc.md` A.4.1); zapytanie **odrzucane** — tokeny odzyskiwania nie są przenoszone (0 wierszy, ważność 60 min), ekran pokazuje „odnośnik wygasł” i wysyła nowy |
| `/portal/konto?potwierdzenie=…` | `{wystawca}/zaloguj/potwierdzenie` | 301 | O1 | jw.; token potwierdzenia nieprzenoszony (0 wierszy), ekran oferuje ponowne wysłanie |
| `/portal/konto` (bez zapytania z tokenem) | `{home}/account` (`https://home.danaco-nexus.pl/account`) | 301 | O1 | trasa SPA Nexus Home |
| `/portal/panel`, `/m/mozliwosci`, `/?widok=panel` | `{home}/` | 301 | O1 | panel startowy `architektura-home.md` rozdz. 2.7; `@panel` w `przelaczenie-domeny.caddy.projekt` |
| `/portal/admin` | — | 404 | O1 | panel operatora poza adresem publicznym starej aplikacji (`platforma.E34` — tunel SSH) |
| `/portal/grupa`, `/portal/grupa?zaproszenie=…` | `{home}/organization/join` | 301 | O1 | `home.12`; `grupy_zaproszenia` = 0; nowe zaproszenia wydaje `nexus-workspace` (`workspace.16`); zapytanie odrzucane (dawny token zaproszenia nieważny) |
| `/m/urzadzenia` | `{home}/devices` | 301 | O1 | trasa SPA Nexus Home |
| `/m/ustawienia` | `{home}/settings` | 301 | O1 | trasa SPA Nexus Home |
| `/m/platnosci`, `/m/plan` | `{home}/billing` | 301 | O1 | `architektura-home.md` decyzja 23; fragment `#zaproszenie=` przeglądarka przenosi sama |
| `/m/poczta` | `{app:mail}/` (`https://mail.danaco-nexus.pl/`) | 301 | O2 | webmail Nexus Mail (`architektura-design.md` rozdz. 4.3: `mail.` przejmuje webmail) |
| `/m/kalendarz` | `{app:calendar}/` | 301 | O2 | |
| `/m/cloud`, `/cloud`, `/chmura` | `{app:cloud}/` (`https://cloud.danaco-nexus.pl/`) | 301 | O3 | `/cloud`, `/chmura` dziś 302 (dzisiejszy `deploy/caddy/danaco-nexus.caddy`) |
| `/m/pliki` | `{app:cloud}/` | 301 | O3 | pliki rozmów w folderze `Nexus AI/`; ścieżka folderu w interfejsie Nexus Cloud — `architektura-cloud.md` |
| `/czat` | `{app:ai}/` | 301 | O3 | Premium; konto Free — odczyt historii i eksport, nowe przebiegi 402 |
| `/c/<id>` | `{app:ai}/c/<id>` | 301 | O3 | ten sam `id` rozmowy (2.4.6); ścieżka w aplikacji — `architektura-ai.md` (R11) |
| `/m/tlumacz`, `/m/research`, `/m/deep-research` | `{app:ai}/` | 301 | O3 | tłumacz i tryb badawczy w Nexus AI (`architektura-ai.md`, `ai.16`) |
| `/m/wiedza` | `{app:memory}/` | 301 | O3 | Premium |
| `/m/kod` | `{app:workspace}/` | 301 | O3 | Premium |
| `/m/strony` | `{app:builder}/` | 301 | O3 | Premium |
| `/m/obrazy`, `/m/studio`, `/m/wycinanie` | `{app:studio}/` | 301 | O3 | Premium; wideo i audio rozdziela `nexus-studio` odsyłaczami do `{app:video}`/`{app:audio}` |
| `/m/agenci` | `{app:agents}/` | 301 | O3 | Premium |
| `/m/<inny>` | `{home}/` | 301 | O3 | moduł nieznany (dziś komunikat „Ten moduł nie jest…”) |
| `/share-target` (POST) | `{home}/share-target` | **308** | O1 | trasa Nexus Home (`home.12`, limit 10/h na konto), która dostarcza udostępnioną treść do Cloud, Mail albo — w Premium — do rozmowy; 301 zamieniłby POST na GET |
| `/s/<adres>`, `/s/<adres>/*` | `https://<adres>.{hosting:builder}/` | 301 | po `builder.19` | `architektura-builder.md` „Dane do migracji”: trwałe 301 na host hostingu; do `builder.19` — proxy jak dziś |
| `/pobierz/*` | bez zmiany | — | — | pliki klientów natywnych i aktualizacje; 301 dopiero, gdy klienci r09 mają nowy adres aktualizacji; strona `/pobierz` należy do witryny (`architektura-witryna.md` rozdz. 5.2) |
| `/api/*` | bez zmiany (proxy do aplikacji Nexus AI, potem do składników) | — | — | `Authorization` i `POST` nie przeżywają przekierowania; klucze `nxd_` do zakończenia r09; po `migracja.22` → 410 dla tras wygaszonych |
| `/marka/e-mail/*` | bez zmiany | — | — | obrazy w wysłanych wiadomościach (wersjonowane, `immutable`) |
| `/assets/*`, `/sw.js`, `/workbox-*`, `/manifest.webmanifest`, `/icons/*`, `/screenshots/*`, `/og.png` | bez zmiany przez okres zgodności | — | — | stary service worker musi pobrać nową wersję, która się wyrejestrowuje i przechodzi do `{home}/` (pamięć właściciela: „service worker trzyma starą wersję”); zarezerwowane w witrynie (`architektura-witryna.md` rozdz. 5.2) |

**C. OIDC i SSO — bez przekierowań (proxy do `nexus-identity` na `{wystawca}` = `danaco-nexus.pl`)**

| Adres | Zachowanie |
|---|---|
| `/.well-known/openid-configuration`, `/.well-known/oauth-authorization-server`, `/.well-known/jwks.json` | ten sam adres, odpowiada `nexus-identity`; `issuer = https://danaco-nexus.pl` (`architektura-tozsamosc.md` rozdz. A.4.1) |
| `/oauth/authorize`, `/oauth/token`, `/oauth/userinfo`, `/oauth/revoke`, `/oauth/introspect`, `/oauth/end-session` | ten sam adres, `nexus-identity` |
| `/oauth/nexus-one/callback`, `/oauth/nexus-one/android` | ten sam adres (adresy powrotu klientów `nexus-one-desktop`, `nexus-one-android`) |
| `/api/identity/v1/*` | ten sam adres, `nexus-identity` (API interakcji logowania i konta, `architektura-tozsamosc.md` rozdz. A.4.2–A.4.4) |
| `/zaloguj*` | ten sam adres, pliki punktu wejścia logowania z artefaktu `nexus-home` (fragment `nexus-home` hosta wystawcy, `architektura-platforma.md` część E rozdz. 5.3) |
| `/api/auth/sso` (`forward_auth` chmury) | zmiana w konfiguracji Caddy bloku `{app:cloud}`, nie przekierowanie: `forward_auth` → `nexus-identity` **`GET /api/identity/v1/sso/forward-auth`** na `127.0.0.1:9210` (`architektura-tozsamosc.md` rozdz. A.7.1, D27 — trasa nie jest publikowana, Caddy woła ją bezpośrednio); od O1; stara trasa `/api/auth/sso` w Nexus AI → 410 po O1; po przejściu Nextcloud na `user_oidc` (`tozsamosc.16`, klient `nexus-cloud-web`) `forward_auth` usuwany (`cloud.22`) |

**D. Pozostałe hosty**

| Stary adres | Nowy adres | Kod | Uwagi |
|---|---|---|---|
| `https://www.danaco-nexus.pl/*`, `http://www.…/*` | `{witryna}{uri}` (`https://danaco-nexus.pl{uri}`) | 301 | bez zmiany |
| `https://api.danaco-nexus.pl/api/*` | bez zmiany (proxy) | — | integracje i klienci natywni z `nxd_`; 308 dopiero po `migracja.22` (`architektura-design.md` rozdz. 4.3 przewiduje 301/308 dla `api.`) |
| `https://api.danaco-nexus.pl/nexus-one/*`, `/nexus-one2/*` | bez zmiany (proxy do `nexus-one`) | — | Sync i aktualizacje Nexus One (`architektura-design.md` rozdz. 4.3: pod obecnymi ścieżkami do czasu migracji klienta); ścieżki `/wewnetrzne/*` → 404 jak dziś |
| `https://api.danaco-nexus.pl/<inne>`, `http://api.…/*` | `{witryna}{uri}` | 301 | bez zmiany |
| `https://cloud.danaco-nexus.pl/*` | bez zmiany w wariancie poddomen (`{app:cloud}` = ten host); w wariancie ścieżek host zostaje dla WebDAV i klientów synchronizacji, strony interfejsu → `{app:cloud}{uri}` 301 | — / 301 | klienci synchronizacji Nextcloud (`/remote.php/*`, `/ocs/*`, `/login/v2/*`) działają dalej w obu wariantach |
| `https://app.danaco-nexus.pl/*` | `{home}/` | 301 | dziś niewdrożony; rekord A istnieje; `architektura-design.md` rozdz. 4.3: `app.` → przekierowanie na nowe hosty |
| `https://test.danaco-nexus.pl` | przedsionek ekosystemu (witryna i OIDC przedsionka) | — | bez zmiany |

**Wariant ścieżek** — zmienia się wyłącznie plik `urls.production.json` (tabela symboli wyżej): `{home}` = `https://danaco-nexus.pl/home`, `{app:<id>}` = `https://danaco-nexus.pl/<id>` dla aplikacji Free i usług Premium (bez `/premium/`; identyfikatory nie kolidują z prefiksami witryny `/aplikacje`, `/premium`, `/nexus-home`, `/cennik`, `/kontakt`, `/pomoc`, `/blog`, `/wiedza`, `/strony`, `/problemy`, `/pobierz` — `architektura-witryna.md` rozdz. 5.2). Mapa, generator, test i wiersze witryny bez zmian; dodatkowo generator dopisuje do bloku `danaco-nexus.pl` kolejność `handle` tras aplikacji przed witryną (`platforma.E15`).

Artefakt Caddy w `nexus-platform` (fragment generowany dla wariantu poddomen z `urls.production.json`, importowany w bloku `danaco-nexus.pl` przed obsługą witryny, która jest obsługą domyślną — kolejność `identity` → `home` → `platform` → `one` → `migracja` → `website`, `architektura-platforma.md` część E rozdz. 5.3; fragment wierszy D w blokach `api.` i `app.`):

```caddy
# Wygenerowano: nexus-migracje przekierowania generuj --urls urls.production.json
# (migrations/mapy/przekierowania.json + adresy-witryny.json).
(nexus-przekierowania-migracji) {
	@post_share {
		method POST
		path /share-target
	}
	redir @post_share https://home.danaco-nexus.pl/share-target 308
	redir /wyprobuj "https://home.danaco-nexus.pl/api/home/v1/auth/login?screen=register&plan=free&source=witryna-wyprobuj" 301
	@reset {
		path /portal/konto
		query token=*
	}
	@potwierdzenie {
		path /portal/konto
		query potwierdzenie=*
	}
	route /portal/konto {
		redir @reset https://danaco-nexus.pl/zaloguj/nowe-haslo 301
		redir @potwierdzenie https://danaco-nexus.pl/zaloguj/potwierdzenie 301
		redir https://home.danaco-nexus.pl/account 301
	}
	redir /m/ustawienia https://home.danaco-nexus.pl/settings 301
	redir /m/platnosci https://home.danaco-nexus.pl/billing 301
	redir /m/poczta https://mail.danaco-nexus.pl/ 301
	redir /czat https://ai.danaco-nexus.pl/ 301
	@rozmowa path_regexp rozmowa ^/c/([0-9a-f-]{36})$
	redir @rozmowa https://ai.danaco-nexus.pl/c/{re.rozmowa.1} 301
	redir /portal/blog /blog 301
	@wpis path_regexp wpis ^/portal/blog/([a-z0-9-]+)$
	redir @wpis /blog/{re.wpis.1} 301
	# … pozostałe wiersze tabel A (z adresy-witryny.json) i B w tej samej postaci, z wariantem z ukośnikiem na końcu;
	# wiersze z kolumną „Okno” włączane flagą okna (O1, O2, O3) w zmiennej generatora; /zaloguj bez reguły (wiersz C)
	@przekierowanie_naglowek path /portal* /wyprobuj /czat /c/* /m/* /nexus /start /cloud /chmura
	header @przekierowanie_naglowek Cache-Control "no-cache"
}
```
`Cache-Control: no-cache` przez pierwsze 4 tygodnie (cofnięcie działa od razu), potem generator przestaje go dodawać. Wiersze z zachowaniem zapytania używają `{?query}` (Caddy dokleja bieżące zapytanie); wiersze „zapytanie odrzucane” mają stały adres. Reguły z dopasowaniem zapytania (`@reset`, `@potwierdzenie`) i reguła ogólna `/portal/konto` są w jednym bloku `route`, który wykonuje dyrektywy w kolejności zapisu (poza `route` Caddy sortuje dyrektywy sam).

Test (`nexus-migracje przekierowania sprawdz --urls urls.<etap>.json`): dla każdego wiersza żądanie bez podążania za przekierowaniem; oczekiwany kod, `Location` równy kolumnie „Nowy adres” po rozwinięciu symboli z tego samego pliku `urls.<etap>.json` (z zachowanym albo odrzuconym zapytaniem według wiersza), cel odpowiada 200 (albo 302 do `{wystawca}/oauth/authorize` dla tras BFF Nexus Home) po dokładnie jednym skoku; dla `/wyprobuj` drugi skok prowadzi do `{wystawca}/oauth/authorize` z `prompt=create`, a trzeci — do ekranu `{wystawca}/zaloguj?interakcja=`; dla wierszy „bez zmiany” — kod różny od 3xx; dla `/zaloguj` — 200 z pliku `nexus-home` (bez 3xx); dla `/oauth/token` i `/api/*` — brak 3xx także przy `POST`; wiersze witryny — cel obecny w `adresy-witryny.json` (`architektura-witryna.md` rozdz. 5.4).

## 5. Rejestr decyzji, sprawy do decyzji właściciela, tabela rozstrzygnięć

### 5.1 Decyzje przyjęte w zadaniu

| Nr | Decyzja | Uzasadnienie |
|---|---|---|
| D1 | `sub` = `portal_users.id` potwierdzone; brak potrzeby mapowania identyfikatorów | dowody 2.4.1 |
| D2 | konto właściciela instalacji przenoszone z `id = 00000000-0000-0000-0000-0000000000a1`, `kind=operator`; `nexus-identity` nie sprawdza wersji UUID | jest właścicielem 3 rozmów, 18 plików, 8 sesji, 3 kluczy urządzeń, kredytów i subskrypcji `bez_limitu`; zgodne z `architektura-tozsamosc.md` D7 |
| D3 | skróty Argon2 przenoszone bajtowo do `password_credentials.hash`, podnoszenie parametrów przy logowaniu (`needs_rehash`) | bez ponownego ustawiania hasła; parametry `m=65536,t=3,p=4` jednolite (M1) |
| D4 | wystawca OIDC `https://danaco-nexus.pl`, `/.well-known/*` i `/oauth/*` bez zmian i bez przekierowań | Nexus One ma wystawcę i adresy powrotu wbudowane; podwójny JWKS niepotrzebny (`architektura-tozsamosc.md` S10, `architektura-design.md` rozdz. 4.3) |
| D5 | sesje przeglądarkowe przenoszone do `browser_sessions` (`tozsamosc.10`); klucze `nxd_` zachowane do zakończenia r09 (`architektura-tozsamosc.md` rozdz. B.4 W7), najdłużej 90 dni bez użycia (decyzja 12 `solutions/01-r01.md`) | jedna decyzja z właścicielem modelu (`architektura-tozsamosc.md` D24, D34); unieważnienie sesji kosztowałoby klientów logowanie, a termin 30 dni nie ma pokrycia w terminach r09 |
| D6 | Stalwart produkcji adoptowany na miejscu przez plan Nexus Mail; IMAP-sync tylko dla OVH | ta sama wersja 0.16.24; brak kopiowania wiadomości; zgodne z `architektura-mail.md` D1 |
| D7 | konta osierocone (21 subskrypcji, 78 sald kredytów) nie są przenoszone, tylko wykazane w raporcie | brak konta w `portal_users`; kredyty usuniętych kont nie mają właściciela |
| D8 | konta Free z plikami (Free bez miejsca na pliki): zapis zablokowany, odczyt i pobieranie działają, baner z propozycją planu, bez automatycznego usuwania | dane klienta nie giną przez zmianę planu |
| D9 | dane AI kont Free tylko do odczytu i eksportu, nowe przebiegi 402; pełny dostęp po zakupie Premium | Free bez AI (zlecenie), bez utraty danych; zgodne z `architektura-agent-nexus.md` |
| D10 | `/api/*`, `/pobierz/*`, `/marka/e-mail/*` bez przekierowań; `POST /share-target` → 308; `/s/*` → 301 dopiero po `builder.19` | nagłówek `Authorization` i ciało `POST` nie przeżywają 301; adresy stron klientów według `architektura-builder.md` |
| D11 | tabela 4.3 liczona na wariancie poddomen, wariant ścieżek jako zmiana wartości w `urls.production.json` | rekomendacja `architektura-nexus.md` rozdz. 19 i `architektura-design.md` rozdz. 4.3; izolacja pochodzeń; decyzja należy do właściciela (rozstrzygnięcie 18) |
| D12 | próba A zawsze na danych syntetycznych; próba B (i próba `tozsamosc.10` na kopii) tylko po zatwierdzeniu P-C5 | zasada właściciela o kopiach |
| D13 | migracja jest orkiestratorem: zapis do składników wyłącznie drogami właścicieli (2.5.2); własne skrypty zapisu tylko `migrations/tozsamosc` (`tozsamosc.10`) i `migrations/home` (rola `nexus_home_migrator`) | jedno miejsce odpowiedzialności za model danych |
| D14 | okna O1–O3 są oknami przełączeń właścicieli (`tozsamosc.10`, `platnosci.P18`, `mail.13`, `calendar.13`, `cloud.22`, `agent-nexus.22`, `witryna.17`) — bez osobnych okien migracji | brak podwójnych okien w planie głównym |
| D15 | ustawienia `wysylka` i `glos` → `app_settings[ai]` w Nexus Home (`architektura-home.md` rozdz. 2.6.1, `architektura-ai.md` `ai.16`) | jedno źródło ustawień interfejsu; `memory.15` tego ustawienia nie przenosi |
| D16 | Nextcloud: `uid` = `sub`, konto `admin` → konto właściciela instalacji (`architektura-cloud.md` M2, M4) | zgodność z właścicielem składnika `nexus-cloud` |
| D17 | migracja nie ma zakresu `nexus.identity.internal`; identity — skrypt bazodanowy rolą migracji (wspólny artefakt `tozsamosc.10`); klient `nexus-platform-migrations-service` wyłącznie z `nexus.billing.internal` i `nexus.<id>.internal`, `enabled=false` poza oknami | jedna droga zapisu na składnik; mniejsza powierzchnia uprawnień klienta usługi (`architektura-tozsamosc.md` D20) |
| D18 | billing przez trasy importu `architektura-platnosci.md` część P rozdz. 6: bilans otwarcia `opening_balance` + `credit_ledger_history` (zamiast przepisania ruchów do `credit_ledger` i wpisu `migration`), `stripe_customers`, metadane `nexus_sub` | właściciel modelu (`architektura-platnosci.md` część P rozdz. 6, U8) |
| D19 | zdarzenie migracji `platform.migration_step.completed` (`script`, `report_sha256`, `compliant`, `window`); konto zmigrowane ogłasza `identity.account.created` z `method=migration`; członkostwo Grup — `identity.organization.membership_changed`, oba z `event_outbox` identity zapisywanych przez skrypt w transakcji przeniesienia | zdarzenie o kroku nie niesie danych konta |
| D20 | cele przekierowań zapisane symbolami rozwijanymi z `urls.<etap>.json`; `/zaloguj` bez przekierowania; `/wyprobuj` na trasę BFF `auth/login?screen=register`; `POST /share-target` → Nexus Home | `home.12`; artefakt Caddy niezależny od wariantu adresów |

### 5.2 Sprawy do decyzji właściciela

| Nr | Sprawa | Warianty | Rekomendacja |
|---|---|---|---|
| W1 | zatwierdzenie punktów cofnięcia P-C1 … P-C5 (4.2) | każdy osobno: tak / nie | P-C1, P-C2, P-C3 — tak (małe, krótka retencja); P-C4 — tylko gdy > 0 obiektów Stripe; P-C5 — tak, jeśli liczba kont przed oknem > 10 |
| W2 | charakter 2 kont portalu (klienci czy konta własne/testowe) | — | ustala właściciel; od tego zależy wysyłka komunikatów |
| W3 | adres e-mail konta właściciela instalacji w `nexus-identity` (dziś tylko login; `architektura-tozsamosc.md` rozdz. A.5 nie ma loginu) — **warunek wejścia O1** | — | adres w domenie `danaco-nexus.pl` |
| W4 | skrzynki `@nexus.mail.pl` w OVH (Z2): istnieją czy nie; los poczty OVH | przenieść (`imapsync`) / zamknąć | inwentarz w panelu OVH przed O2 |
| W5 | `Kopie zapasowe/Klucz aplikacji Android` w koncie `admin` Nextcloud | zostawić / przenieść do magazynu sekretów | przenieść do magazynu sekretów poza chmurą użytkową (r09, r13) |
| W6 | retencja plików kont Free w stanie `nad_limitem` | bez usuwania / usunięcie po N dniach z zawiadomieniem | bez usuwania, przypomnienia co 30 dni |
| W7 | właściciel 8 kalendarzy i 2 książek adresowych konta `admin` Nextcloud | konto właściciela instalacji / usunąć | konto właściciela instalacji |
| W8 | termin przechowywania danych AI kont Free | 90 / 180 / 365 dni | 180 dni |
| W9 | usunięcie tabel źródłowych (P6) | po 28 dniach / później / archiwum w ramach zatwierdzonej automatyzacji kopii | po 28 dniach od O3, po 14 dniach zgodnych raportów |
| W10 | tekst prawny komunikatu o zmianie usługi | — | zgodnie z regulaminem (`solutions/13-r13.md`) |
| W11 | dane stosów deweloperskich (`nexus-postgres-1`: 48 kont, 180 encji Sync; `nexus_e2e*`) | nie migrować / przejrzeć | nie migrować |
| W12 | terminy okien O1–O3 | — | niedziele 03:00–05:00 czasu polskiego, co 7 dni |
| W13 | wariant adresów (rozstrzygnięcie 18) — tabela 4.3 przyjmuje poddomeny | poddomeny / ścieżki | poddomeny (`architektura-nexus.md` rozdz. 19); przy ścieżkach — zmiana wartości w `urls.production.json` |
| W14 | pliki przykładowe Nextcloud w koncie `admin` (`Documents`, `Photos`, `Templates`) | usunąć / przenieść do konta właściciela | decyzja właściciela (`architektura-cloud.md` M2) |

### 5.3 Sprawy uzgadniane z właścicielami modeli danych

| Nr | Sprawa | Ustalenie | Stan | Blokuje |
|---|---|---|---|---|
| R1 | Droga importu identity | skrypt bazodanowy `migrations/tozsamosc` (wspólny artefakt `tozsamosc.10`), bez API importu identity | zamknięte — `architektura-tozsamosc.md` D24 | — |
| R2 | Ciągłość sesji przeglądarkowych | sesje przenoszone; `nexus-identity` przyjmuje dawne ciasteczka `nexus_session`/`nexus_portal` i ustawia `__Host-nexus_id` | zamknięte — `architektura-tozsamosc.md` D34, A.5 (`legacy_cookie`) | — |
| R3 | Konta spoza Nexus AI (`nexus-mail-accounts`, `nexus-account`) | dziś 0 — warunek blokujący; przy > 0 rozszerzenie skryptu `migrations/tozsamosc` o te źródła; bez zakresu `nexus.identity.internal` | zamknięte — `architektura-tozsamosc.md` D20, B.4 W6 | — (dziś 0) |
| R4 | Pole metody założenia w `identity.account.created` | `method = "migration"` | zamknięte — `architektura-nexus.md` zał. A.6 | — |
| R5 | Zgody `portal_zgody` | zgody kasy → `subscriptions.consents` (`architektura-platnosci.md` część P rozdz. 2.5); zgody regulaminu przy rejestracji — `accept_terms` bez tabeli historii w `nexus-identity` | otwarte dla zgód regulaminu: tabela historii akceptacji w `nexus-identity` albo decyzja „nie przenosić” (`tozsamosc`, `solutions/13-r13.md`); dziś 0 wierszy | O1 tylko przy > 0 |
| R6 | `logowania_urzadzenia` | `security_events.type = 'login_device_seen'` | otwarte — typ do słownika `security_events` (`architektura-tozsamosc.md` A.5); dziś 0 | — |
| R7 | Właściciel `locale`/`time_zone` | źródłem jest Nexus Home (`shared_preferences`), identity trzyma kopię | zamknięte — `architektura-home.md` rozdz. 2.6 | — |
| R8 | Droga zapisu profilu i ustawień Nexus Home; miejsce ustawienia `glos` | skrypt `migrations/home/przenies.py` rolą `nexus_home_migrator` w oknie O1; `glos` → `app_settings[ai].voice` | zamknięte w tym dokumencie (rozdz. 2.4.8, 2.5.2); `memory.15` nie przenosi `glos` | — |
| R9 | Import billing: konta nieistniejące, tryb próbny tras | konto musi istnieć w `nexus_identity.accounts` (osierocone → raport); `dry_run` we wszystkich trasach importu | zamknięte — `architektura-platnosci.md` część P rozdz. 6 | — |
| R10 | `ADMIN_OWNER` w billing | `account_sub = 00000000-0000-0000-0000-0000000000a1` | zamknięte — `architektura-platnosci.md` część P rozdz. 6 | — |
| R11 | Narzędzia migracji usług Premium | tryb próbny i raport w formacie 2.6, kod wyjścia 0 tylko przy zgodności; trasy `/c/<id>` i `/share-target` w `nexus-ai` | kryteria kroków `agent-nexus.22`, `memory.15`, `ai.16`, `agents.12`, `workspace.16`, `builder.19` w planach usług Premium | O3 |
| R12 | Adresy aplikacji | poddomeny (rekomendacja); cele przekierowań jako symbole rozwijane z `urls.<etap>.json` | otwarte — decyzja właściciela (rozstrzygnięcie 18, `plan-wykonawczy-nexus.md` D2, najpóźniej dzień 30) | `migracja.14` |
| R13 | `/portal/blog|wiedza|dokumentacja` | 301 na `/blog`, `/wiedza`, `/pomoc` | zamknięte — `architektura-witryna.md` D2, rozdz. 5.4.1 | — |
| R14 | Trasa `forward_auth` | `GET /api/identity/v1/sso/forward-auth` na `127.0.0.1:9210`; blok `cloud.` Caddy (`platforma.E15`) | zamknięte — `architektura-tozsamosc.md` A.7.1, D27 | — |
| R15 | Kolejka usunięć Sync | `deletions` + `deletion_receipts(consumer = 'one')` | zamknięte — `architektura-tozsamosc.md` A.5, A.8 | — |
| R16 | Nazwa roli migracji identity | `nexus_identity_migrator` (konwencja `nexus_<id>_migrator`) | zamknięte — `architektura-tozsamosc.md` A.5, `architektura-nexus.md` zał. A.12 | — |
| R17 | Sesje, klucze `nxd_`, droga importu | sesje do `browser_sessions` bez `identity.session.revoked`; `device_keys` aktywne do warunku B.4 W7; skrypt bazodanowy | zamknięte — `tozsamosc.10`, `architektura-tozsamosc.md` A.5, B.4 | — |
| R18 | Ciasteczko dostawcy i ścieżki ekranów logowania | `__Host-nexus_id`; ekran `/zaloguj?interakcja=<id>` (krok `register` dla rejestracji), `/zaloguj/nowe-haslo`, `/zaloguj/potwierdzenie` | zamknięte — `architektura-tozsamosc.md` A.4.1, D27; `architektura-home.md` rozdz. 2.8 | — |
| R19 | Numery kroków w powiązaniach okien | identyfikatory `<składnik>.<numer>` w tabeli 4.2.1 planu migracji | zamknięte — wszystkie numery wskazują kroki w obecnych planach właścicieli | — |
| R20 | Nakład migracji w planie całości | 33 osobodni (z rezerwą 15%: 38); skrypt `migrations/tozsamosc` liczony w `tozsamosc.10` | do zastosowania w `plan-wykonawczy-nexus.md` | — |

---

## 6. Styki

| Z kim | Migracja oddaje | Migracja oczekuje |
|---|---|---|
| `home` | odwzorowanie profilu i ustawień (2.4.8) i skrypt `migrations/home`, mapa `ustawienia-home.json`, wiersze B tabeli 4.3 kierujące do Home, miejsce banera | model 2.5, rola `nexus_home_migrator`, tabela tras interfejsu (decyzja 23), trasy BFF `auth/login` i `auth/login?screen=register` |
| `tozsamosc` | wspólny skrypt `migrations/tozsamosc/{przenies,sprawdz}.py` (autor `tozsamosc.10`, raport i E2E `migracja.04`–`migracja.06`), odwzorowanie na A.5 (2.4.2), organizacje i członkostwo z `event_outbox` (2.4.9), okno O1 i komunikacja | model A.5, rola `nexus_identity_migrator`, dawne ciasteczka (D34), trasa `/api/identity/v1/sso/forward-auth`, klient `nexus-platform-migrations-service` bez zakresów identity; sprawy R5, R6 |
| `platnosci` część U | stan planów po migracji (Free/Premium na konto) | aliasy zakresów, reguła 402 dla nowych przebiegów kont Free z historią |
| `platnosci` część P | okno O1 dla `platnosci.P18`, mapa `plany.json` (z r14), skrypt `platnosci` wołający trasy rozdz. 6, sprawdzenie istnienia kont w identity, raport zgodności | trasy `/api/billing/v1/internal/import/*` z `dry_run` (`platnosci.P04`), `shadow-compare` (`platnosci.P15`), wydanie (`platnosci.P17`), model 2.5 (`org_roles`), metadane `nexus_sub`, adres webhooka (Z4) |
| `design` (`solutions/08-r08.md`) | tabela 4.3 w wariancie poddomen i wariant ścieżek | decyzja adresów (rozstrzygnięcie 18) |
| `witryna` | generator i test przekierowań czytające `adresy-witryny.json`, przełączenie Caddy w O3 jako część `witryna.17`, warunek `akceptacja.json` | `adresy-witryny.json` w każdej wersji, porównanie treści 1:1, usunięcie 301 `/cennik` itd. z Caddy aplikacji w O3 |
| `platforma` część E | uprawnienia zapisu ról `_migrator` na czas okien, jednostka `danaco-nexus-platform-migracja@<krok>.service`, fragment Caddy przekierowań | panel operatora z widokiem `migracje.przebiegi` i zdarzeń `platform.migration_step.completed` (`platforma.E19`), role baz (`platforma.E12`), strona „prace serwisowe”, blok `cloud.` z `forward_auth`, Caddy z jednego źródła (`platforma.E15`) |
| `platforma` część W | skrypty i artefakt Caddy jako część `nexus-platform` (Python 3.12.14) | przedsionek ekosystemu, wydanie artefaktu, przypięcie w `components.lock.json` |
| `platforma`, moduły r15 | dane `portal_messages` i `portal_content` do przeniesienia | `r15.08` (zgłoszenia), `r15.14` (pomoc), strona stanu (komunikaty okien) |
| `architektura-nexus.md` | zdarzenia 2.5.3 (`platform.migration_step.completed`, `identity.account.created` z `method=migration`), potwierdzenie `sub` (D1, D2), nakład 33 / 38 (R20) | koperta zdarzeń, katalog zakresów wewnętrznych, schemat `urls.<etap>.json` z kluczami `issuer`, `website`, `apps.<id>`, `hosting.builder` (`platforma.K02`) |
| aplikacje Free (`mail`, `cloud`, `calendar`, `contacts`, `one`) | inwentarz, okna O2/O3, raporty, mapa `owner_id` → `sub`, zasady plików kont Free (D8), DNS `nexus.mail.pl`, komunikaty | `mail.10`, `mail.13`, `cloud.22`, `calendar.13`, `mapy/plany.json` (r14), strona stanu (r15) |
| usługi Premium (`agent`, `ai`, `memory`, `agents`, `workspace`, `builder`; r09, r13) | okno O3, mapa kont, zasady Free/Premium (D9), wymóg trybu próbnego (R11), termin wygaszenia `nxd_` zależny od r09 | `agent-nexus.22`, `memory.15`, `ai.16`, `agents.12`, `workspace.16`, `builder.19`, wersje klientów natywnych (`r09.12`), trasy `/c/<id>` i `/share-target` w Nexus AI |
