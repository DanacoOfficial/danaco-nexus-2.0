<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/0004-shared-data-and-sync.md -->
<!-- Responsibility:   Documents 0004-shared-data-and-sync.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Wspólne dane i synchronizacja

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków migracji, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Klasa dokumentu | rozwiązanie przekrojowe portfolio Nexus (temat „Wspólne dane i synchronizacja”, `docs/architecture/overview.md`, rozdział „Oznaczenia kroków planów”) |
| Zakres | szyna zdarzeń, magazyny prawdy i synchronizacja, licznik przestrzeni, transport usunięcia konta i eksportu, kontrakt aplikacji Free (rozdział „Kontrakt aplikacji Free”) |
| Zlecenie | `docs/architecture/product-vision.md` (właściciel, 2026-10-03) |
| Podstawa | rozstrzygnięcia wiążące (`docs/architecture/overview.md`, rozdział „Rozstrzygnięcia wiążące (2026-10-04)”), `docs/architecture/overview.md` (rozdziały „Wspólne usługi platformy i topologia”, „Model danych użytkownika”, „Kontrakty wspólne”, „Integracje między aplikacjami („naczynia połączone”)”, „Decyzje architektoniczne (ADR)”, „Kontrola zgodności dokumentacji i kodu”, załączniki „Koperta zdarzeń i publikacja”, „Katalog zdarzeń fundamentu”, „Usunięcie konta i eksport danych”, „Punkty rozszerzeń Premium”), `docs/architecture/ecosystem-structure.md`, pliki `architektura-{mail,cloud,photos,calendar,contacts,one,password,wallet,chat,search,platnosci,platforma}.md` |
| Stan kodu | odczyt 2026-10-04: `nexus-ai` `main` `1166b63a`, `nexus-mail` (`packages/jmap-client`, `packages/sync`), `nexus-one-1` (`nexus-account`), `<katalog usług>/valkey` 9.1.2 |
| Miejsce wykonania | `repozytorium/platforma` (`contracts/zdarzenia/`, `contracts/rozszerzenia/`, `pakiety/events-python`, `pakiety/events-ts`, `pakiety/app-contract-python`, `pakiety/app-contract-ts`); kroki od „Schematy” do „nexus:run-finished (pub/sub) → agent.run.completed / agent.run.failed (Streams)” (rozdział „Kroki wdrożenia”) i od „Schemat deklaracji `premium-extensions.schema.json`” do „Potok pakietów kontraktu i szyny” (rozdział „Kontrakt aplikacji Free”) |
| Data | 2026-10-04 |
| Hierarchia przy sprzeczności | `docs/architecture/product-vision.md` — rozstrzygnięcia wiążące — `docs/architecture/overview.md` — ten dokument — `architektura-<id>.md` |

Dokument jest normą transportu zdarzeń, licznika przestrzeni i kontraktu aplikacji Free dla wszystkich składników. Nazwy wycofane (także typy zdarzeń, które nie powstają) wymienia wyłącznie `docs/architecture/overview.md`, rozdział „Kontrola zgodności dokumentacji i kodu”; kontrola jakości `nexus-contract check-events` i kontrola `wycofane-nazwy` odrzucają je w każdym repozytorium.

## Spis treści

1. Decyzje w skrócie
2. Stan wyjściowy (fakty z kodu)
3. Magazyny prawdy
4. Protokoły, klienci offline i konflikty
5. Szyna zdarzeń na Valkey
6. Jeden licznik przestrzeni
7. Usunięcie konta i eksport danych na szynie
8. Interfejsy wynikające z tego rozwiązania (zestawienie)
9. Kroki wdrożenia
10. Wpływ na aplikacje i usługi
11. Zależności
12. Ryzyka
13. Niezgodności w plikach do poprawy
14. Sprawy do decyzji
15. Kontrakt aplikacji Free

---

## 1. Decyzje w skrócie

| Nr | Decyzja | Uzasadnienie | Odrzucone warianty |
|---|---|---|---|
| Decyzja 1 | **Jeden byt — jeden magazyn prawdy — jeden właściciel zapisu.** Stalwart (`nexus-mail`): poczta, kalendarze, zadania, notatki, kontakty. Nextcloud (`nexus-cloud`): pliki, oryginały zdjęć, załączniki czatu, PDF Wallet, kopie profilu One, wyniki usług Premium. Serwer Chromium Sync (`nexus-one`): zakładki, historia, karty, hasła, passkeys. PostgreSQL (baza na składnik): konto, preferencje, płatności, uprawnienia, licznik, czat, przepustki, agent, pamięć. | magazyny już działają produkcyjnie (Stalwart `@nexus.mail.pl`, Nextcloud z kontami klientów, Sync dla Nexus One); decyzja architektoniczna o bazach na składnik w `docs/architecture/overview.md` — bez złączeń między bazami | drugi magazyn kalendarza (dziś CalDAV Nextclouda) — przechodzi do Stalwarta; drugi magazyn notatek (łatka 0011 Nexus One) — przechodzi do `nexus-calendar` |
| D2 | **Klienci Nexus mówią protokołem właściciela magazynu**: JMAP (poczta, kalendarz, zadania, notatki, kontakty), WebDAV i REST (pliki), Chromium Sync (przeglądarka), REST z `ETag` (pozostałe). Protokoły standardowe dla klientów zewnętrznych: IMAP, SMTP, CalDAV, CardDAV, WebDAV. | jeden klient `@nexus/jmap-client` obsługuje trzy aplikacje; zgodność z Apple, Thunderbird, DAVx⁵, klientem desktop Nextcloud | własne REST nad Stalwartem dla każdej aplikacji (powielenie stanu i synchronizacji) |
| Decyzja 3 | **Klient offline: kopia serwera rozstrzyga**, operacje lokalne nakładane w kolejności na świeży stan, operacja na obiekcie usuniętym odrzucana; ziarnistość — właściwość (JMAP), dokument (notatki), encja (Sync), wiadomość (czat). Uogólnienie `SyncEngine` z `nexus-mail/packages/sync` na wszystkie typy JMAP. | reguła już działa w kodzie poczty (`engine.ts`); jeden silnik dla web, Capacitor i Tauri (rozstrzygnięcie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”) | CRDT dla notatek (zbędna złożoność przy jednym edytorze na raz i zgodności z IMAP Apple) |
| Decyzja 4 | **Szyna zdarzeń między składnikami = Valkey Streams z grupami konsumentów**; pub/sub tylko jako sygnał budzenia wewnątrz jednej aplikacji. | trwałość (AOF), przejmowanie wpisów (`XAUTOCLAIM`), odtworzenie od `0`, wiele procesów bez duplikatów; Valkey już działa (9.1.2); dzisiejszy `push_service.py` gubi zdarzenia na pub/sub | pub/sub (gubi zdarzenia), PostgreSQL `LISTEN/NOTIFY` (wiąże składniki z jedną bazą), NATS JetStream i Kafka (nowa usługa przy skali jednego serwera) |
| Decyzja 5 | **Osobna instancja szyny** `danaco-nexus-valkey-events` z AOF i `noeviction`, gniazdo uniksowe, ACL z rejestru typów; druga instancja `danaco-nexus-valkey-events-przedsionki` dla środowisk `test` i `przedsionek`. | instancja ogólna ma `save ""`, `appendonly no`, `volatile-lru` (`deploy/valkey/valkey.conf.szablon` w. 15–18) — nie nadaje się na trwałą szynę | wspólna instancja z pamięcią podręczną |
| Decyzja 6 | **Koperta zdarzeń** (rozstrzygnięcie wiążące „Koperta zdarzeń”) — osiem pól: `id` (UUIDv7), `type`, `source` = `nexus-<repo>/<proces>`, `subject`, `time`, `data_version`, `request_id`, `data`; `additionalProperties: false`. Identyfikator obiektu w `data.object_id`; `traceparent` jako drugie pole wpisu strumienia, nie w kopercie. | koperta dokładnie jak w rozstrzygnięciu wiążącym „Koperta zdarzeń” (`docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja”) | pola `object_id`, `traceparent` w kopercie (wycofane, `docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja”) |
| Decyzja 7 | **Publikacja wyłącznie przez `event_outbox`** w transakcji zmiany (rozstrzygnięcie wiążące „Tabela wychodząca”); źródła bez własnej transakcji (Stalwart, Nextcloud) zapisują punkt kontrolny źródła w tej samej transakcji co wiersz `event_outbox`. | co najmniej raz bez utraty przy awarii szyny; jedna droga publikacji dla 25 repozytoriów | `bus.publish` bez outboksu z punktem kontrolnym po `XADD` (`docs/architecture/mail.md`, decyzja o publikacji zdarzeń poczty) — przy awarii między `XADD` a zapisem punktu daje duplikat, przy awarii przed `XADD` traci zdarzenie, jeżeli punkt zapisano wcześniej |
| Decyzja 8 | **Nazwę typu ustala nadawca** (właściciel strumienia); konsumenci przejmują ją bez zmian. Jeden rejestr typów w `nexus-platform/contracts/zdarzenia/registry.json`; kontrola jakości odrzuca publikację typu spoza rejestru. | jeden nadawca na strumień (ACL); 25 repozytoriów bez sporów o nazwy | nazwy ustalane przez konsumentów (`mail.message.read` — wycofane, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”) |
| Decyzja 9 | **Zdarzenia Stalwarta publikują właściciele typów**: `mail.*` — moduł `events` procesu `control-plane` (`nexus-mail`); `calendar.*` — moduł `calendar-events` procesu `worker` (`nexus-calendar`); `contacts.*` — moduł `contacts-events` procesu `worker` (`nexus-contacts`). Wspólny mechanizm przeglądu `*/changes` w module `changes-feed` pakietu `@nexus/jmap-client`. | jeden nadawca na typ; bez osobnej jednostki mostu | osobny proces mostu zdarzeń poczty |
| Decyzja 10 | **Jeden licznik przestrzeni** `storage.bytes` w `nexus-billing` (`usage_counters`), składowe raportują właściciele magazynów: `cloud` (całe konto Nextcloud) i `mail` (konto Stalwarta, jeżeli właściciel nie wydzieli `mail.bytes`). Limit egzekwują magazyny: kwota dynamiczna Nextclouda, bezpiecznik Stalwarta, rezerwacje dla zapisów poza Nextcloudem. | decyzja architektoniczna o jednym liczniku przestrzeni w `docs/architecture/overview.md`; naprawa audytu 06 nr 58 (pliki wynikowe Premium w limicie przez Cloud) | licznik w `nexus-cloud` (`storage_usage`, wycofany); składowa `chat` (załączniki są w przekazie `nexus-chat` poza licznikiem); składowa `agent_files` (pliki Premium leżą w Cloud — `docs/architecture/overview.md`, rozdział „Magazyny prawdy”) |
| Decyzja 11 | **Przekroczenie przestrzeni**: REST — `429 limit-planu` (rozstrzygnięcie wiążące „Błędy HTTP”) z `limit_name=storage.bytes`; WebDAV Nextclouda — `507` protokołu; SMTP — odroczenie 4xx. | jeden katalog błędów (`docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”) | kod 507 w REST |
| Decyzja 12 | **Usunięcie konta i eksport** idą szyną według rozstrzygnięć wiążących „Usunięcie konta” i „Eksport danych”: konsument `identity.account.deleted` w grupie `<id>.events` + `receipts`; konsument `identity.account.export_requested` + `parts`. To rozwiązanie dostarcza moduł `account_lifecycle` biblioteki i zestawy zgodności. | jedna procedura dla 22 odbiorców; potwierdzenie wyłącznie trasą `receipts` (audyt 06: „usuwanie danych Sync trafia do złej usługi” i „usuwanie danych Sync porzucane po 40 próbach”, `docs/architecture/overview.md`, załącznik „Mapa błędów audytu 06 na składniki i kroki”) | doręczenie usunięcia wywołaniem HTTP z potwierdzeniem odpowiedzią; eksport koordynowany przez Nexus Home |
| Decyzja 13 | **Środowisko w nazwie strumienia**: produkcja `nexus:events:<id>`; w instancji przedsionków `test:nexus:events:<id>` i `przedsionek:nexus:events:<id>` (prefiksy kluczy z `docs/architecture/platform.md`, rozdział „Konwencja środowisk”). Przedsionek składnika nie dostaje zdarzeń fundamentu z innych środowisk; testy wstrzykują je poleceniem `nexus-events emit` z przykładów rejestru. | izolacja środowisk (`docs/architecture/overview.md`, rozdział „Granice zaufania i zasady”: token przedsionka odrzucany przez produkcję); jedna instancja przedsionków jak w platformie | osobna instancja na każde środowisko składnika (25 × 2 instancji) |

---

## 2. Stan wyjściowy (fakty z kodu)

| Fakt | Źródło | Skutek w tym rozwiązaniu |
|---|---|---|
| Stalwart 0.16.24, magazyn RocksDB `<katalog serwera poczty>/server/dane/` | `nexus-ai/deploy/poczta/config.json` | magazyn prawdy poczty, kalendarzy, zadań, notatek, kontaktów; dostęp tylko protokołami, nigdy przez pliki |
| Kalendarz Nexus AI to dziś CalDAV Nextclouda | `nexus-ai/backend/nexus/calendar.py`, `usuwanie_konta.py::_usun_kalendarze` | przeniesienie do Stalwarta narzędziem `nexus-calendar-migrate` (krok „Narzędzie migracji `packages/migration`” planu `calendar`, okno przełączenia poczty, kalendarzy i MX, rozstrzygnięcie „Start bez migracji danych z Nexusa 1.0”) |
| Klient JMAP (Mail, Calendars, Contacts, Quotas, Blob), push przez EventSource z tokenem w nagłówku | `nexus-mail/nexus-mail/packages/jmap-client/src/{client,mail,calendars,contacts,notes,push}.ts` | jeden klient dla Mail, Calendar, Contacts; wzorzec budzenia przeglądu `*/changes` |
| Zadania to obiekty `@type: Task` w JMAP Calendars; notatki to wiadomości w skrzynce `Notes` z UUID w nagłówku `X-Universally-Unique-Identifier` | `calendars.ts`, `notes.ts`, ADR-0015, `docs/architecture/calendar.md` (decyzja „Notatki = wiadomości w skrzynce IMAP `Notes` konta Stalwarta”) | klucz notatki = UUID (identyfikator JMAP jest zmienny) |
| Silnik offline: IndexedDB, łańcuchy stanu JMAP, kolejka operacji, „kopia serwera rozstrzyga”; dziś tylko poczta (`MailBackend`) | `packages/sync/src/{engine,indexeddb,patch,store}.ts` | uogólnienie na `JmapTypeBackend<T>` (rozdział „Protokoły, klienci offline i konflikty”) |
| Webhooki Stalwarta do płaszczyzny sterowania: `queue.*`, `delivery.*`, `message-ingest.*` z podpisem | `nexus-mail-server/packages/stalwart-plan/src/plan.ts` (`WEBHOOK_EVENTS`) | wyzwalacz przeglądu `Email/changes` i źródło zdarzeń MTA |
| Nextcloud 34 na FrankenPHP; aplikacja `webhook_listeners` obecna w instalacji, niewłączona | `nexus-ai/deploy/chmura/README.md`, `docs/architecture/cloud.md` (wykaz aplikacji) | źródło zdarzeń plików (krok „Most Nextclouda i zdarzenia `cloud.*`” planu `cloud`) |
| Zajętość Nextcloud przez WebDAV `quota-used-bytes`; limit `occ user:setting <uid> files quota` | `chmura_konta.py`, `cloud_service.py::quota` | pomiar składowej `cloud` i kwota dynamiczna |
| Skrzynka Stalwart: `maxDiskQuota`, `usedDiskQuota` przez API `x:Account`; limit skrzynki = cała przestrzeń planu | `skrzynki/klient.py`, `skrzynki/uslugi.py::limit_planu` | pomiar składowej `mail`; zasada „poczta przychodząca nie znika po cichu” |
| Zalążek jednego licznika: `zajete_miejsce` = pliki + skrzynki | `nexus-ai/backend/nexus/api/files.py` | uogólnienie w `nexus-billing` (`usage_counters`) |
| Serwer Sync: `sync_accounts`, `sync_entities` (protobuf), typy wrażliwe tylko zaszyfrowane frazą (Nigori), odpowiedź `CONFLICT` | `nexus-one-1/nexus-account/service/src/database/schema.ts`, `src/sync/sync.service.ts` | magazyn prawdy przeglądarki; serwer nie zna treści haseł |
| Valkey: gniazdo uniksowe, `save ""`, `appendonly no`, `maxmemory 768mb`, `volatile-lru` | `nexus-ai/deploy/valkey/valkey.conf.szablon` w. 15–18 | instancja ogólna nie nadaje się na szynę (decyzja „Osobna instancja szyny”) |
| Zdarzenia Nexus AI na pub/sub (`nexus:run:<id>`, `nexus:queue`, `nexus:run-finished`), źródło prawdy `run_events` | `nexus-ai/backend/nexus/events.py` | pub/sub zostaje jako sygnał budzenia wewnątrz `nexus-agent` |
| `push_service.py` subskrybuje `nexus:run-finished`; zdarzenia z czasu przerwy giną; przy dwóch procesach API dwa powiadomienia | `nexus-ai/backend/nexus/push_service.py` | dowód dla decyzji „Szyna zdarzeń między składnikami = Valkey Streams z grupami konsumentów”; zastępuje go `agent.run.completed` w grupie `home.notifier` (krok „nexus:run-finished (pub/sub) → agent.run.completed / agent.run.failed (Streams)”) |
| Usunięcie konta: jedna funkcja `usun_dane_konta`, błąd kroku tylko w dzienniku | `nexus-ai/backend/nexus/usuwanie_konta.py` | procedura `nexus-identity` z potwierdzeniami (rozdział „Usunięcie konta i eksport danych na szynie”) |
| Eksport: `GET /api/konto/eksport` (profil, preferencje, spis rozmów), skrzynka do ZIP z `.eml` | `api/modules/konto.py`, `skrzynki/eksport.py` | procedura części (rozdział „Usunięcie konta i eksport danych na szynie”) |

---

## 3. Magazyny prawdy

### 3.1 Mapa

| Aplikacja (repozytorium) | Byty | Magazyn prawdy | Protokół klientów | Dane pomocnicze w bazie składnika (PostgreSQL 5436) |
|---|---|---|---|---|
| Nexus Home (`nexus-home`) | profil, preferencje wspólne, ustawienia aplikacji, powiadomienia | `nexus_home` | REST | `event_outbox`, `processed_events`, schemat `notifications` (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”) |
| tożsamość (`nexus-identity`) | konto, poświadczenia, sesje, urządzenia, organizacje, usunięcia, eksporty | `nexus_identity` | OIDC, REST | `deletion_consumers`, `deletion_receipts`, `event_outbox` |
| płatności (`nexus-billing`) | subskrypcje, faktury, kredyty, uprawnienia, licznik przestrzeni | `nexus_billing` + Stripe | REST | `usage_counters`, `limit_reservations`, `event_outbox` |
| Nexus Mail (`nexus-mail`) | wiadomości, foldery, tożsamości nadawcy, Sieve | Stalwart (RocksDB) | JMAP Mail, IMAP, SMTP Submission | `mailboxes`, `jmap_change_state`, nagrobki adresów, `event_outbox`, `processed_events` |
| Nexus Calendar (`nexus-calendar`) | wydarzenia, zadania, notatki | Stalwart (konto użytkownika) | JMAP Calendars, JMAP Mail (skrzynka `Notes`), REST notatek dla panelu Nexus One, CalDAV, IMAP `Notes` | `jmap_sync_state`, `reminder_schedule`, `note_index`, `task_lists`, `public_links`, `imports`, `search_changes`, `event_outbox`, `processed_events` |
| Nexus Contacts (`nexus-contacts`) | karty, książki adresowe, grupy | Stalwart | JMAP Contacts (RFC 9610), CardDAV | `jmap_sync_state`, `address_suggestions`, `duplicate_candidates`, `imports`, `search_changes`, `event_outbox`, `processed_events` |
| Nexus Cloud (`nexus-cloud`) | pliki, foldery, udziały, wersje, kosz | Nextcloud (`uid` = `sub`) | WebDAV, REST | `cloud_accounts`, `upload_sessions`, `scan_incidents`, `device_webdav_credentials`, `event_outbox`, `processed_events` |
| Nexus Photos (`nexus-photos`) | oryginały, albumy, udziały | oryginały: Nextcloud `/Zdjęcia`; albumy i indeks: `nexus_photos` | REST (oryginały przez trasy usługowe Cloud) | `photos`, `albums`, `album_items`, `shares`, `renditions`, `upload_intents`, `event_outbox` |
| Nexus One (`nexus-one`) | zakładki, historia, karty, ustawienia, hasła, passkeys | serwer Chromium Sync, baza `nexus_one` | Chromium Sync; REST `/api/one/v1/sync/*` dla Nexus Password | `devices_cache`, `account_lifecycle_runs`, `event_outbox`, `processed_events` |
| Nexus Password (`nexus-password`) | widok i zarządzanie hasłami i passkeys | dane w Sync (zaszyfrowane po stronie klienta) | REST `nexus-one` | `nexus_password`: `user_settings`, `recovery_envelopes`, `checkup_snapshots`, `transfer_log`, `agent_shares` |
| Nexus Wallet (`nexus-wallet`) | przepustki, przypomnienia; widok płatności | `nexus_wallet`; PDF w Cloud `/Wallet/`; płatności w `nexus-billing` | REST | `wallet_passes`, `wallet_pass_reminders`, `wallet_preferences`, `event_outbox`, `processed_events` |
| Nexus Chat (`nexus-chat`) | rozmowy, członkowie, wiadomości | `nexus_chat`; załączniki w przekazie `nexus-chat` (7 dni, bez licznika miejsca) | REST + WebSocket | Valkey ogólny: `chat:inbox:{sub}`, `chat:presence:*`; `event_outbox`, `processed_events` |
| Nexus Search (`nexus-search`) | indeks przekrojowy | brak — magazyn pochodny `nexus_search` | REST | dokumenty indeksu, `index_failures`, `processed_events` |
| usługi Premium | rozmowy, przebiegi, pamięć, projekty | `nexus_agent`, `nexus_memory` + Qdrant, bazy usług; pliki wynikowe w Cloud `Nexus/<usługa>/` | REST, SSE | według rozdziałów prywatności plików `architektura-<id>.md` usług Premium |

Magazyny pochodne (odtwarzalne z magazynów prawdy): indeks Nexus Search, licznik przestrzeni, miniatury Photos, `note_index`, `address_suggestions`. Reguła odtworzenia: indeks Search — pełne przeindeksowanie przez `search-documents`; licznik — `POST /api/cloud/v1/internal/users/{sub}/reconcile` i pomiar Stalwarta; miniatury — ponowne generowanie z oryginałów.

### 3.2 Valkey — podział ról

| Rola | Instancja | Trwałość | Kto używa |
|---|---|---|---|
| szyna zdarzeń między składnikami (Streams) | `danaco-nexus-valkey-events` (produkcja), `danaco-nexus-valkey-events-przedsionki` (`test`, `przedsionek`) | AOF `everysec`, `noeviction` | wszystkie składniki przez bibliotekę szyny |
| pamięć podręczna, sesje BFF, limity zapytań, blokady, sygnały budzenia, strumienie lokalne aplikacji (`chat:inbox:*`) | `danaco-nexus-valkey`, `danaco-nexus-valkey-przedsionki` (`docs/architecture/platform.md`, rozdział „Konwencja środowisk”) | według platformy | aplikacje z prefiksem `<id>:` |

Zasada: w instancji bez trwałości nie leży nic, czego utrata zmienia stan użytkownika. `chat:inbox:{sub}` jest dozwolony w instancji ogólnej, bo źródłem prawdy jest `nexus_chat`, a utrata strumienia kończy się komunikatem `resync_required`.

---

## 4. Protokoły, klienci offline i konflikty

### 4.1 Protokoły na typ danych

| Typ danych | Klienci Nexus (web, Capacitor, Tauri — rozstrzygnięcie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”) | Klienci zewnętrzni | Powiadomienie klienta o zmianie | Synchronizacja przyrostowa |
|---|---|---|---|---|
| poczta | JMAP Mail (`@nexus/jmap-client`) | IMAP4rev2, SMTP Submission, POP3 | JMAP push (EventSource), w tle `notifier` | `Email/changes`, `Mailbox/changes` z łańcuchem stanu |
| wydarzenia, zadania | JMAP Calendars (`CalendarEvent`, `Task`) | CalDAV (VEVENT, VTODO) | JMAP push | `CalendarEvent/changes`; CalDAV `sync-collection` |
| notatki | JMAP Mail (skrzynka `Notes`); REST `/api/calendar/v1/notes` dla panelu Nexus One | IMAP folder `Notes` (Apple, Thunderbird) | JMAP push | `Email/changes` skrzynki `Notes`; klucz = UUID |
| kontakty | JMAP Contacts | CardDAV | JMAP push | `ContactCard/changes`; CardDAV `sync-collection` |
| pliki | WebDAV + REST `nexus-cloud` | WebDAV, klient desktop Nextcloud | szyna — `home.notifier`; w otwartej aplikacji odświeżenie po zdarzeniu | `PROPFIND` z `ETag` |
| zdjęcia | REST `nexus-photos` | WebDAV (folder `/Zdjęcia`) | szyna — `home.notifier` | REST z kursorem |
| zakładki, historia, karty | Chromium Sync | — | protokół Sync | `GetUpdates` z `progress_marker` |
| hasła, passkeys | Chromium Sync (zaszyfrowane); widok Nexus Password przez REST `nexus-one` | eksport CSV po odszyfrowaniu u klienta | protokół Sync | jak wyżej |
| przepustki Wallet | REST `nexus-wallet` | — | szyna — `home.notifier` | REST z `ETag` |
| czat | REST + WebSocket `nexus-chat` | — | WebSocket; w tle `notifier` | `GET /api/chat/v1/conversations/{id}/messages?after_seq=` |
| konto, preferencje | REST `nexus-home`, pakiet `@nexus/preferences-client` | — | `home.preferences.changed` | `version` + `If-Match` |
| płatności (widok Wallet, ekran planu) | REST (odczyt z `nexus-billing`) | — | szyna `billing.*` — unieważnienie pamięci | brak (zawsze z serwera) |

### 4.2 Reguły offline i konfliktów

Reguła ogólna dla każdego klienta offline ekosystemu (z `SyncEngine`): kopia serwera rozstrzyga; niepotwierdzone operacje lokalne nakładane na świeżą kopię w kolejności wykonania; operacja na obiekcie usuniętym na serwerze odrzucana. Każda operacja ma identyfikator klienta (`op-<czas>-<numer>`) i licznik prób (`maxAttempts` = 5); po wyczerpaniu prób obiekt jest przeładowany z serwera, a użytkownik dostaje komunikat „Nie udało się zapisać zmiany. Pokazujemy aktualną wersję z serwera.”

| Typ danych | Zapis offline | Wykrycie konfliktu | Rozstrzygnięcie | Ziarnistość |
|---|---|---|---|---|
| poczta (flagi, foldery, usunięcie) | tak | `Email/set` — `notFound` albo nowy stan | serwer rozstrzyga, łatki lokalne nakładane ponownie | właściwość (`keywords/$seen`) |
| wysyłka poczty | tak, do lokalnej skrzynki nadawczej | — | wysyłka tylko online; `EmailSubmission/set` z identyfikatorem klienta — bez podwójnej wysyłki | całość |
| wydarzenia, zadania | tak | JMAP `ifInState`; CalDAV `If-Match` — 412 | łatka nakładana na świeży obiekt; ta sama właściwość po obu stronach — wygrywa późniejszy `updated` serwera; **usunięcie wygrywa z edycją** | właściwość |
| notatki — edytor | — | 412 przy `PUT /api/calendar/v1/notes/{note_id}` z `If-Match` albo nowy stan JMAP | okno z trzema wyborami: „Zachowaj moją”, „Weź z serwera”, „Zapisz jako nową notatkę”; treść zostaje w edytorze do wyboru | dokument |
| notatki — bez użytkownika (kolejka offline, IMAP) | tak | jak wyżej | automatycznie „Zapisz jako nową notatkę”: nowy UUID, tytuł „<tytuł> (kopia z <urządzenie>, <data>)”, znacznik „Konflikt” | dokument |
| kontakty | tak | `ifInState` / `If-Match` | łatka na `ContactCard`; ta sama właściwość — późniejszy zapis serwera; scalanie duplikatów tylko na polecenie (`contacts.contact.merged`) | właściwość |
| pliki | klient desktop Nextcloud: tak; web: nie | `If-Match` — 412 | zachowane obie wersje (plik konfliktowy według konwencji klienta Nextcloud); poprzednia wersja w wersjach Nextclouda, gdy plan je obejmuje (decyzja właściciela „Wersje plików w Free”) | plik |
| zdjęcia | kolejka przesyłania urządzenia | SHA-256 oryginału (`upload_intents`) | oryginały niezmienne — duplikat pomijany; albumy: późniejszy zapis wygrywa | plik / pole |
| zakładki, historia, karty | tak (Chromium) | `version` encji — `CONFLICT` | reguły klienta Chromium | encja |
| hasła, passkeys | tak (Chromium) | jak wyżej | scalenie wyłącznie u klienta (serwer nie zna treści); dwie zmiany tego samego wpisu — nowsze `date_password_modified` | encja |
| przepustki Wallet | nie (odczyt z pamięci klienta) | `If-Match` — 412 | klient pobiera świeży zasób i ponawia zmianę pola | pole |
| czat | tak — skrzynka nadawcza z `client_msg_id` (UUIDv7) | `UNIQUE (sender_id, client_msg_id)` | serwer nadaje `seq`; ponowne wysłanie zwraca istniejącą wiadomość; edycja — późniejsza wygrywa | wiadomość |
| preferencje | kolejka `@nexus/preferences-client` | `If-Match` — 412 | scalanie per klucz; ostatni zapis wygrywa | klucz |
| płatności | nie | — | wyłącznie online | — |

Konflikt w REST zwraca `409 konflikt` (`state`) albo `412 warunek-niespelniony` przy `If-Match` — według katalogu `docs/architecture/overview.md`, rozdział „Błędy (RFC 9457, `application/problem+json`)”.

### 4.3 Uogólnienie silnika offline (`nexus-mail/packages/sync`)

| Element | Ustalenie |
|---|---|
| Interfejs | `JmapTypeBackend<T>` z metodami `get(ids)`, `changes(sinceState)`, `set(create, update, destroy, ifInState)`, `query(filter, sort, position)`; implementacje: `Email`, `Mailbox`, `CalendarEvent`, `Task`, `ContactCard`, `AddressBook`, `Note` (klucz UUID z nagłówka) |
| Magazyn lokalny | osobna przestrzeń IndexedDB na typ i konto: `nexus-sync/<accountId>/<typ>`; w Capacitor i Tauri ta sama IndexedDB widoku web |
| Konflikt | wywołanie zwrotne `onConflict(kind: "interactive" \| "background", local, server)`; notatki: `interactive` otwiera okno Calendar, `background` tworzy kopię |
| Pakiet | `@nexus/jmap-sync` (zmiana nazwy `packages/sync` przy przeniesieniu do `nexus-mail`), publikowany w Verdaccio razem z `@nexus/jmap-client` |
| Właściciel | `nexus-mail` (kroki „Publikacja @nexus/jmap-client w rejestrze pakietów platformy” i „Uogólnienie packages/sync do JmapTypeBackend<T>” planu `mail`); `nexus-calendar` i `nexus-contacts` dostarczają implementacje typów (kroki „Notatki” planu `calendar` i „Zdarzenia contacts.* i dokumenty wyszukiwania” planu `contacts`) |
| Testy | `engine.test.ts` rozszerzone o: konflikt tej samej właściwości, usunięcie kontra edycja, notatka zmieniona przez IMAP Apple z tym samym UUID rozpoznana jako ta sama, kolejka po 5 nieudanych próbach przeładowuje obiekt (krok „Silnik offline @nexus/jmap-sync” w rozdziale „Kroki wdrożenia”) |

---

## 5. Szyna zdarzeń na Valkey

### 5.1 Architektura

```mermaid
flowchart LR
  subgraph N["składnik-nadawca (np. nexus-cloud)"]
    T["transakcja zmiany<br/>+ INSERT event_outbox"] --> R["przekaźnik outboksu<br/>(wątek tła procesu worker)"]
  end
  subgraph V["danaco-nexus-valkey-events (AOF, noeviction)"]
    S1["nexus:events:cloud"]
    S2["nexus:events:identity"]
    D["nexus:events:dead:&lt;grupa&gt;"]
  end
  R -->|XADD envelope, traceparent| S1
  S1 -->|XREADGROUP| G1["grupa search.indexer"]
  S1 -->|XREADGROUP| G2["grupa photos.ingest"]
  S2 -->|XREADGROUP| G3["grupa cloud.events"]
  G1 --> K["konsument: skutek + processed_events<br/>w jednej transakcji → XACK"]
  K -.->|10 nieudanych dostarczeń| D
```

### 5.2 Instancje i środowiska

| Ustawienie | Produkcja | `test` i `przedsionek` |
|---|---|---|
| jednostka | `valkey-events` | `valkey-events-przedsionki` |
| konto | `nexus-platform` | `nexus-platform-test` |
| gniazdo | `<gniazdo lokalne>/produkcja/valkey-events.sock` (0770, grupa `danaco-nexus-gniazda-produkcja`) | `<gniazdo lokalne>/przedsionki/valkey-events.sock` |
| dane | `<katalog środowisk>/production/nexus-home/data/valkey-events/` | `<katalog środowisk>/staging/nexus-home/data/valkey-events/` |
| `port` | `0` (tylko gniazdo) | `0` |
| `appendonly` / `appendfsync` | `yes` / `everysec` | `yes` / `everysec` |
| `maxmemory` / polityka | 1536 MB / `noeviction` (szacunek: 7 dni × 200 tysięcy zdarzeń/dobę × ≤ 1 KiB ≈ 1,4 GB; weryfikacja metryką `nexus_events_stream_bytes`) | 384 MB / `noeviction` |
| ACL | `user default off`; użytkownik `nexus_<id>` | `nexus_<id>_test`, `nexus_<id>_przedsionek` |
| prefiks strumieni | `nexus:events:<id>` | `test:nexus:events:<id>`, `przedsionek:nexus:events:<id>` |
| limity jednostki | `MemoryMax=2G`, `TasksMax=64` | `MemoryMax=512M`, `TasksMax=64` |

Biblioteka szyny bierze prefiks z `DANACO_NEXUS_2_SRODOWISKO` (`produkcja` — brak prefiksu), więc kod składnika jest identyczny we wszystkich środowiskach. Przedsionek składnika sprawdza konsumentów zdarzeniami wstrzykniętymi `nexus-events emit --plik contracts/zdarzenia/fixtures/valid/<typ>.json` (konto `nexus-<id>-przedsionek`, tylko instancja przedsionków).

Uprawnienia ACL generuje `nexus-events acl --rejestr contracts/zdarzenia/registry.json --srodowisko <srod>` do `users.acl` renderowanego przez `nexus-platform uslugi/renderuj.py`:

```
user nexus_cloud on #<skrót hasła> resetkeys resetchannels -@all
  +xadd ~nexus:events:cloud
  +xreadgroup +xack +xautoclaim +xpending +xinfo|stream +xinfo|groups +xgroup|create +xgroup|createconsumer
  ~nexus:events:identity ~nexus:events:billing ~nexus:events:home ~nexus:events:platform
  +xadd ~nexus:events:dead:cloud.events ~nexus:events:dead:cloud.provisioning ~nexus:events:dead:cloud.storage
  +set ~nexus:dedup:cloud.*
```

Lista strumieni do odczytu wynika z kolumny „Konsumenci” rejestru (rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”): użytkownik dostaje odczyt tylko strumieni, w których jego grupy mają typy do konsumpcji.

### 5.3 Strumienie i grupy konsumentów

| Element | Wzorzec | Przykład |
|---|---|---|
| strumień nadawcy | `nexus:events:<id>` (`<id>` = identyfikator kodu, `docs/architecture/overview.md`, rozdział „Identyfikatory składników”) | `nexus:events:mail`, `nexus:events:identity`, `nexus:events:billing` |
| grupa konsumentów | `<id>.<rola>`; rola domyślna `events` | `search.indexer`, `home.notifier` |
| konsument w grupie | `<host>-<pid>` | `ns341156-41522` |
| strumień martwych | `nexus:events:dead:<grupa>` | `nexus:events:dead:search.indexer` |
| deduplikacja bez bazy | `nexus:dedup:<grupa>:<id koperty>` | — |

Zamknięta lista grup (pole `groups` rejestru):

| Grupa | Składnik (użytkownik ACL) | Proces | Rola |
|---|---|---|---|
| `<id>.events` dla 26 składników z backendem (`home`, `identity`, `billing`, `platform`, 10 aplikacji Free, 9 usług Premium) | ten sam `<id>` | `worker` składnika (albo `api`, gdy składnik nie ma procesu tła) | `identity.*` (w tym usunięcie i eksport), `billing.*`, `home.preferences.changed`, `home.settings.changed`, `platform.*` i typy innych składników potrzebne składnikowi |
| `home.notifier` | `home` | `danaco-nexus-home-notifier@1`, `@2` (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”) | powiadomienia |
| `search.indexer` | `search` | indeksator `nexus-search` | indeks przekrojowy (rozstrzygnięcie „Wyszukiwanie przekrojowe (Nexus Search)”) |
| `photos.ingest` | `photos` | `worker` `nexus-photos` | indeksowanie zdjęć po `cloud.file.*` |
| `cloud.provisioning` | `cloud` | `worker` `nexus-cloud` | konto Nextcloud po `identity.account.created` |
| `cloud.storage` | `cloud` | `worker` `nexus-cloud` | kwota dynamiczna |
| `password.events` | `password` | `api` `nexus-password` | zmiany kluczy i haseł w Sync |
| `billing.funnel` | `billing` | moduł `funnel` (rozstrzygnięcie „Cennik i lejek”) | lejek |
| `platform.audit` | `platform` | panel operatora | dziennik audytu |
| `memory.indexer` | `memory` | `worker` `nexus-memory` | indeks semantyczny (tylko konta Premium ze zgodą `indexed`; rozstrzygnięcie „Pamięć agenta między aplikacjami (Nexus Memory)”) |
| `agents.automations` | `agents` | `worker` `nexus-agents` | automatyzacje na zdarzeniach (tylko konta Premium; `docs/architecture/ecosystem-structure.md`, pozycja „automatyzacje na zdarzeniach aplikacji”) |

Grupy `calendar.provisioning` i `contacts.provisioning` nie powstają: domyślne kalendarz, lista zadań, książka adresowa i skrzynka `Notes` są zakładane leniwie i idempotentnie przy pierwszym żądaniu (`docs/architecture/calendar.md`, decyzja „Domyślny kalendarz, lista zadań i skrzynka `Notes` zakładane leniwie i idempotentnie przy pierwszym żądaniu użytkownika”; `docs/architecture/mail.md`, decyzja „Zakładanie obiektów domyślnych”). Grupa `memory.indexer` i `agents.automations` odrzucają zdarzenia kont bez Premium (sprawdzenie migawki uprawnień) przed jakimkolwiek przetwarzaniem — reguła „Free bez AI” obejmuje także szynę.

Konsument czyta kilka strumieni jednym wywołaniem: `XREADGROUP GROUP search.indexer ns341156-41522 COUNT 100 BLOCK 5000 STREAMS nexus:events:mail nexus:events:cloud … > >`. Grupy zakłada biblioteka przy starcie (`XGROUP CREATE <strumień> <grupa> 0 MKSTREAM`; `BUSYGROUP` pomijany). Nowa grupa zaczyna od `0` (odtworzenie 7 dni retencji).

### 5.4 Koperta (wiążąca)

Plik `nexus-platform/contracts/zdarzenia/envelope.schema.json`. Wpis strumienia ma pole `envelope` (koperta jako JSON UTF-8, ≤ 8 KiB) i opcjonalne pole `traceparent` (W3C Trace Context; rozstrzygnięcie „Obserwowalność ekosystemu Nexus”).

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "danaco-nexus.pl/schematy/zdarzenia/envelope.schema.json",
  "title": "Koperta zdarzenia Nexus",
  "type": "object",
  "additionalProperties": false,
  "required": ["id", "type", "source", "subject", "time", "data_version", "request_id", "data"],
  "properties": {
    "id": { "type": "string", "format": "uuid", "description": "UUIDv7 nadany przez wydawcę; klucz idempotencji odbiorcy" },
    "type": { "type": "string", "pattern": "^[a-z][a-z0-9]*\\.[a-z][a-z0-9_]*\\.[a-z][a-z0-9_]*$" },
    "source": { "type": "string", "pattern": "^nexus-[a-z0-9-]+/[a-z0-9-]+$", "description": "nexus-<repozytorium>/<rola procesu z rejestru składników>" },
    "subject": { "type": ["string", "null"], "format": "uuid", "description": "sub konta; null dla zdarzeń bez konta (platform.*)" },
    "time": { "type": "string", "format": "date-time", "pattern": "Z$" },
    "data_version": { "type": "integer", "minimum": 1 },
    "request_id": { "type": ["string", "null"], "format": "uuid" },
    "data": { "type": "object", "description": "według contracts/zdarzenia/<type>.v<data_version>.json" }
  }
}
```

Przykład:

```json
{
  "id": "0192f4c3-7a10-7c2e-9b41-6d3f2a8e1c05",
  "type": "cloud.file.created",
  "source": "nexus-cloud/worker",
  "subject": "3b9d6f0e-1f7c-4c55-a0d2-9c1e7b5a4f21",
  "time": "2026-10-03T18:40:12.481Z",
  "data_version": 1,
  "request_id": null,
  "data": { "object_id": "48211", "node_type": "file", "size_bytes": 48211, "mime_type": "image/jpeg", "parent_id": "3310", "etag": "6512ab" }
}
```

| Zasada | Ustalenie |
|---|---|
| Treść | `data` zawiera tylko identyfikatory i metadane potrzebne konsumentom. Lista pól zakazanych `contracts/zdarzenia/forbidden-fields.json`: `body`, `subject_line`, `title`, `name`, `filename`, `path`, `organizer_address`, `participant_address`, `recipients`, `from`, `to`, `cc`, `email` (poza `identity.account.*`), `barcode_value`, `member_number`, `password`, `token`, `gps_lat`, `gps_lon`, `card_number`. Konsument potrzebujący treści pobiera ją z API właściciela tokenem usługi: Search — `GET /api/<id>/v1/internal/search-documents/{id}`, `notifier` — `GET /api/<id>/v1/internal/notification-previews/{id}` |
| Identyfikator obiektu | `data.object_id` (napis ≤ 256: UUID, `<accountId>:<jmapId>`, `fileid` Nextclouda, UUID notatki); pole obowiązkowe dla typów z `object_id_required = true` w rejestrze |
| Kolejność | gwarantowana w obrębie strumienia jednego nadawcy (silniej niż wymóg załącznika „Koperta zdarzeń i publikacja” w `docs/architecture/overview.md`: jeden `subject` i `type`); między strumieniami — brak; konsument porównuje `time` i stan z API |
| Zmiana schematu | zgodna (nowe pole opcjonalne) — bez zmiany `data_version`; niezgodna — `data_version + 1`, wydawca publikuje obie wersje przez 90 dni jako dwa wpisy z różnym `id`; konsument przetwarza najwyższą znaną wersję (metryka `nexus_events_unknown_version_total`) |
| Zmiana koperty | po wydaniu `@nexus/events` 1.0.0 (krok „Potok pakietów kontraktu i szyny”) — nowa wersja główna pakietu i 90 dni podwójnej publikacji (decyzja architektoniczna „Szyna zdarzeń na Valkey Streams z kopertą i `event_outbox`” w `docs/architecture/overview.md`) |

### 5.5 Publikacja: `event_outbox`

DDL jeden w 25 repozytoriach (rozstrzygnięcie wiążące „Tabela wychodząca”, `docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja”), schemat `app` bazy składnika, wzorcowa migracja Alembic w `nexus-api-contracts` i Drizzle w `@nexus/api-contracts`:

```sql
CREATE TABLE event_outbox (
  id            uuid        PRIMARY KEY,           -- = envelope.id (UUIDv7)
  stream        text        NOT NULL,              -- nexus:events:<id> (z prefiksem środowiska)
  envelope      jsonb       NOT NULL,
  attempts      integer     NOT NULL DEFAULT 0,
  last_error    text,
  created_at    timestamptz NOT NULL DEFAULT now(),
  published_at  timestamptz
);
CREATE INDEX event_outbox_pending ON event_outbox (created_at) WHERE published_at IS NULL;
```

| Element | Ustalenie |
|---|---|
| Przekaźnik | wątek tła procesu `worker` (albo `api`): `SELECT … WHERE published_at IS NULL ORDER BY created_at LIMIT 100 FOR UPDATE SKIP LOCKED` — `XADD <stream> MINID ~ <teraz − 7 dni> * envelope <json> [traceparent <tp>]` — `published_at = now`; przy błędzie `attempts + 1`, `last_error` bez treści danych; budzenie po `COMMIT` przez `pg_notify('event_outbox', '')` w tej samej bazie i co 1 s |
| Retencja | wiersze opublikowane usuwane po 7 dniach (zadanie biblioteki raz na godzinę) |
| Przerwa szyny | wiersze czekają; ponawianie co 1–30 s wykładniczo; brak przejścia na pub/sub |
| Kontrola | `nexus-doctor`: najstarszy wiersz z `published_at IS NULL` > 5 min — ostrzeżenie, > 30 min — błąd; metryka `nexus_events_outbox_oldest_seconds` |

### 5.6 Konsumpcja i idempotencja

| Element | Ustalenie |
|---|---|
| Tabela odbiorcy | `processed_events (group_name text, event_id uuid, processed_at timestamptz NOT NULL DEFAULT now, PRIMARY KEY (group_name, event_id))`; kolumna `event_id` przechowuje `id` koperty; wstawienie w tej samej transakcji co skutek; konflikt klucza — `XACK` bez skutku; czyszczenie po 8 dniach |
| Konsument bez bazy (`home.notifier` korzysta z bazy `nexus_home`, więc ten tryb dotyczy tylko procesów pomocniczych) | `SET nexus:dedup:<grupa>:<id> 1 NX EX 691200` przed skutkiem |
| Potwierdzenie | `XACK` dopiero po trwałym skutku |
| Ponowienie | `XAUTOCLAIM <strumień> <grupa> <konsument> 60000 0-0 COUNT 100` co 30 s |
| Zdarzenia trujące | po 10 dostarczeniach (licznik z `XPENDING`) wpis do `nexus:events:dead:<grupa>` (`envelope`, `error`, `group`, `failed_at`), potem `XACK`; metryka `nexus_events_dead_total{group}`, alert (rozstrzygnięcie „Obserwowalność ekosystemu Nexus”) |
| Ponowne przetworzenie | `nexus-events requeue --grupa <grupa> [--id <id>]` (konto operatora, dziennik `platform.audit`) |
| Zdarzenia ponawiane z założenia | `identity.account.deleted` ponawiane przez `nexus-identity` z tym samym `data.deletion_id` i nowym `id` — odbiorca idempotentny po `deletion_id` (rozdział „Usunięcie”) |

### 5.7 Retencja

| Element | Wartość |
|---|---|
| `nexus:events:<id>` | 7 dni (`MINID ~`) i dodatkowo `MAXLEN ~ 2000000` |
| `nexus:events:dead:<grupa>` | 30 dni, przegląd operatora w panelu (rozstrzygnięcie „Wsparcie i eksploatacja”) |
| `event_outbox` / `processed_events` | 7 / 8 dni |
| odtworzenie dłuższe niż 7 dni | przez API aplikacji (pełne przeindeksowanie Search przez `search-documents`, uzgodnienie licznika przez `reconcile`), nigdy przez szynę |

### 5.8 Źródła zdarzeń z magazynów, które nie publikują same

| Magazyn | Nadawca (`source`) | Mechanizm | Typy | Krok |
|---|---|---|---|---|
| Stalwart — wiadomości | `nexus-mail/control-plane`, moduł `events` | wyzwalacze: webhook `message-ingest.ham`/`.spam` na `POST /api/mail/v1/internal/webhooks/stalwart` (HMAC-SHA256), sygnał BFF po zapisie przez webmail (pub/sub `mail:wake:<accountId>` w instancji ogólnej), przegląd co 15 min kont aktywnych w ostatniej dobie; przegląd `Email/changes`, `Mailbox/changes` modułem `changes-feed`; **wiersze `event_outbox` i nowy stan w `jmap_change_state` w jednej transakcji**; pomija skrzynkę `Notes` z podfolderami i typy `Calendar*`, `AddressBook`, `ContactCard` | `mail.message.*` | kroki „Zdarzenia i trasy dla innych składników” i „Konta Stalwarta dla wszystkich kont Nexus Home” planu `mail` |
| Stalwart — skrzynki i MTA | `nexus-mail/control-plane` | operacje własne (`POST /api/mail/v1/mailbox`, karencja) i webhooki `queue.*`, `delivery.*`; `event_outbox` w transakcji operacji lub odbioru webhooka | `mail.mailbox.*`, `mail.delivery.failed`, `mail.sending.throttled`, `mail.quota.exceeded`, `mail.message.quarantined` | krok „Zdarzenia i trasy dla innych składników” planu `mail` |
| Stalwart — kalendarz, zadania, notatki | `nexus-calendar/worker`, moduł `calendar-events` (zmiany) i `reminders` (przypomnienia) | JMAP push (EventSource) dla kont aktywnych w 30 dniach + przegląd co 60 s; `*/changes` od stanu w `jmap_sync_state`; stan i `event_outbox` w jednej transakcji | `calendar.*` | krok „Proces worker” planu `calendar` |
| Stalwart — kontakty | `nexus-contacts/worker`, moduł `contacts-events` | jak wyżej dla `ContactCard`, `AddressBook` | `contacts.*` | kroki „Podpowiedzi adresów” i „Zdarzenia `contacts.*`” planu `contacts` |
| Nextcloud | `nexus-cloud/api` (odbiór) i `nexus-cloud/worker` (przekaźnik) | `webhook_listeners` (`NodeCreatedEvent`, `NodeWrittenEvent`, `NodeRenamedEvent`, `NodeDeletedEvent`, `NodeRestoredEvent`) — `POST /api/cloud/v1/internal/nextcloud-events` (sekret z pliku 0600, tylko pętla zwrotna) — `event_outbox`; zapas: API aktywności co 30 s od `activity_id` | `cloud.file.*`, `cloud.folder.created` | krok „Most Nextclouda i zdarzenia `cloud.*`” planu `cloud` |
| Chromium Sync | `nexus-one/sync` | `event_outbox` w transakcji `Commit` i operacji REST `/api/one/v1/sync/*` | `one.*` | krok „Baza `nexus_one`, `event_outbox` i publikacja `one.*`” planu `one` |

Obciążenie Stalwarta: subskrypcje EventSource utrzymują wyłącznie procesy `worker` Calendar i Contacts. Pomiar w kroku „Źródła Stalwarta”; przy przekroczeniu 2 000 połączeń na proces lub 50 % rdzenia Stalwarta — tryb wyłącznie przeglądu co 60 s (przypomnienia nie opóźniają się, bo `reminder_schedule` jest liczony z wyprzedzeniem 14 dni).

### 5.9 Rejestr typów — schemat

Pliki `nexus-platform/contracts/zdarzenia/registry.json` (schemat `registry.schema.json`) i `contracts/zdarzenia/<type>.v<N>.json`. Wpis typu:

| Pole | Opis |
|---|---|
| `type` | `<id>.<obiekt>.<czynność>` |
| `owner` | identyfikator kodu nadawcy, równy prefiksowi `type` |
| `source` | dozwolone wartości `nexus-<repo>/<proces>` |
| `data_version`, `data_schema` | bieżąca wersja i plik schematu |
| `object_id_required` | czy `data.object_id` jest obowiązkowe |
| `consumers` | lista grup z pola `groups` |
| `status` | `active`, `proposed` (zgłoszony przez konsumenta, czeka na właściciela), `deprecated` (okres podwójnej publikacji) |
| `defined_in` | plik i rozdział właściciela (na przykład `docs/architecture/mail.md`, rozdział „Zdarzenia”) |

Pole `groups` wiąże grupę z identyfikatorem składnika (użytkownik ACL). Kontrola jakości nadawcy (`nexus-contract check-events`) odrzuca publikację typu spoza rejestru albo z `source` spoza listy; kontrola jakości konsumenta odrzuca grupę czytającą typ, na którego liście konsumentów jej nie ma; schemat `data` z polem z listy zakazanej — błąd.

### 5.10 Rejestr typów — stan na 2026-10-04 (nazwy nadawców)

Pola `data` — w pliku właściciela (kolumna „Źródło”). Typy fundamentu są wpisami referencyjnymi z `docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu”.

**Fundament**

| Typy | Nadawca | Główni konsumenci (grupy) | Źródło |
|---|---|---|---|
| `identity.account.created`, `.updated`, `.email_changed`, `.email_verified`, `.disabled`, `.enabled` | `nexus-identity/api` | `<id>.events` aplikacji, `cloud.provisioning`, `billing.funnel`, `search.indexer` | `docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu” |
| `identity.account.deleted`, `identity.account.purged` | `nexus-identity/worker` | `<id>.events` wszystkich 22 odbiorców; `purged`: `platform.audit`, `search.indexer`, `memory.events` | rozstrzygnięcie wiążące „Usunięcie konta” |
| `identity.account.export_requested`, `identity.account.export_ready` | `nexus-identity/worker` | `<id>.events` składników z `required_parts`; `ready`: `home.notifier` | rozstrzygnięcie wiążące „Eksport danych” |
| `identity.credentials.changed`, `identity.session.created`, `identity.session.revoked`, `identity.device.registered`, `identity.device.revoked` | `nexus-identity/api` | aplikacje z sesją BFF, `one.events`, `mail.events`, `cloud.events`, `password.events`, `home.notifier` | `docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu” |
| `identity.organization.membership_changed`, `identity.organization.sso_changed`, `identity.signing_key.rotated` | `nexus-identity/api` | `cloud.events`, `workspace.events`, `one.events`, `mail.events` | `docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu” |
| `billing.entitlements.changed` | `nexus-billing/worker` | `<id>.events` wszystkich składników, `cloud.storage` | rozstrzygnięcie wiążące „Uprawnienia Free/Premium” |
| `billing.usage.threshold_reached` | `nexus-billing/worker` | `home.notifier`, `mail.events`, `photos.events`, `chat.events`, `one.events` | `docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu” |
| `billing.usage.changed` (**proposed**) | `nexus-billing/worker` | `cloud.storage` | wniosek tego rozwiązania do `nexus-billing` (rozdział „Sprawy do decyzji”, sprawa „Zdarzenie `billing.usage.changed`”) |
| `billing.subscription.changed`, `billing.credits.low`, `.exhausted`, `.topped_up`, `billing.invoice.issued`, `.paid`, `billing.payment.failed`, `billing.renewal.upcoming` | `nexus-billing/worker`, `nexus-billing/webhooks` | `wallet.events`, `home.notifier`, `billing.funnel`, `workspace.events` | `docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu” |
| `platform.release.*`, `platform.ecosystem.*`, `platform.component.rolled_back`, `platform.doctor.*`, `platform.operator_role.changed`, `platform.migration_step.completed` | `nexus-platform/api` | `home.events`, `one.events`, `platform.audit` | `docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu” |
| `home.preferences.changed`, `home.settings.changed`, `home.profile.changed`, `home.onboarding.completed` | `nexus-home/api` | `<id>.events` aplikacji; `identity.events` (`locale`, `zoneinfo`); `billing.funnel` | `docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu” |

**Aplikacje Free**

| Typy | Nadawca | Główni konsumenci | Źródło |
|---|---|---|---|
| `mail.mailbox.created`, `.suspended`, `.resumed`, `.deletion_scheduled`, `.deleted` | `nexus-mail/control-plane` | `search.indexer`, `home.notifier`, `home.events` | `docs/architecture/mail.md`, rozdział „Zdarzenia” |
| `mail.message.received`, `.updated` (z polem `seen`), `.deleted`, `.quarantined` | `nexus-mail/control-plane` | `home.notifier` (`received` z `mailbox_role=inbox`; wycofanie powiadomienia po `updated` z `seen=true`), `search.indexer` | jak wyżej |
| `mail.delivery.failed`, `mail.sending.throttled`, `mail.quota.exceeded` | `nexus-mail/control-plane` | `home.notifier`, `platform.audit` | jak wyżej |
| `one.device.registered`, `.removed`; `one.sync.reset`, `.keys_changed`; `one.credentials.changed`; `one.history.changed` | `nexus-one/sync` | `home.notifier`, `password.events`; `history.changed` — tylko przy decyzji właściciela „Historia Nexus One w Search” wariant (b) | `docs/architecture/one.md`, rozdział „Zdarzenia” |
| `cloud.account.provisioned`; `cloud.file.created`, `.updated`, `.moved`, `.deleted`, `.restored`, `.purged` (pole `node_type` ∈ {`file`, `folder`}); `cloud.folder.created`; `cloud.file.quarantined`; `cloud.share.created`, `.deleted` | `nexus-cloud/worker` | `search.indexer`, `photos.ingest`, `chat.events`, `home.notifier`, `platform.audit` | `docs/architecture/cloud.md`, rozdział „Zdarzenia” |
| `photos.photo.created`, `.updated`, `.deleted`; `photos.album.created`, `.updated`, `.deleted`; `photos.share.created`, `.deleted`; `photos.upload.completed` | `nexus-photos/worker` | `search.indexer`, `home.notifier`, `platform.audit` | `docs/architecture/photos.md` |
| `calendar.event.created`, `.updated`, `.deleted`, `.reminder_due`; `calendar.task.created`, `.updated`, `.completed`, `.deleted`, `.due`; `calendar.note.created`, `calendar.note.updated`, `calendar.note.deleted`; `calendar.calendar.shared`, `.unshared`; `calendar.invitation.received`, `.replied`; `calendar.import.completed` | `nexus-calendar/worker` | `search.indexer`, `home.notifier` | `docs/architecture/calendar.md`, rozdział „Zdarzenia” |
| `contacts.contact.created`, `.updated`, `.deleted`, `.merged`; `contacts.group.created`, `.updated`, `.deleted`; `contacts.import.completed`; `contacts.duplicates.detected` | `nexus-contacts/worker` | `search.indexer`, `home.notifier` | `docs/architecture/contacts.md`, rozdział „Zdarzenia” |
| `password.vault.passphrase_set`, `.passphrase_changed`; `password.recovery.envelope_created`, `.envelope_used`, `.envelope_invalidated`; `password.import.completed`, `password.export.completed`; `password.checkup.completed` | `nexus-password/api` | `home.notifier` | `docs/architecture/password.md`, rozdział „Zdarzenia” |
| `wallet.pass.created`, `.updated`, `.deleted`, `.event_upcoming`, `.expiring` | `nexus-wallet/api` | `home.notifier`; `search.indexer` tylko przy decyzji właściciela „Przepustki Wallet w Nexus Search” wariant (b) | `docs/architecture/wallet.md`, rozdział „Zdarzenia” |
| `chat.conversation.created`, `.read`; `chat.member.added`, `.removed`; `chat.message.created`, `.edited`, `.deleted`; `chat.request.created`; `chat.report.created` | `nexus-chat/api` | `search.indexer`, `home.notifier`, `platform.audit` | `docs/architecture/chat.md` 1.5.4 |
| `search.document.indexed`, `.deleted`; `search.source.disabled`; `search.web.limit_reached` | `nexus-search/indexer`, `nexus-search/api` | `memory.indexer` (tylko Premium), `billing.funnel` | `docs/architecture/search.md` |
| `<id>.premium_extension.viewed`, `.activated` (10 aplikacji i Nexus Home) | `nexus-<id>/api` | `billing.funnel` | rozstrzygnięcie wiążące „Punkty Premium w aplikacjach Free” |

**Usługi Premium (wpisy referencyjne)**: `agent.run.completed`, `agent.run.failed`, `agent.task.*`, `agent.interaction.requested` (`home.notifier`; zastępuje pub/sub `nexus:run-finished`), `memory.grant.*`, `memory.tenant.*`, zdarzenia `agents.*`, `video.render.*`, `audio.speech.*`, `audio.transcript.*`, `audio.composition.*`, `audio.music.*` — nazwy, pola i konsumenci według rozdziałów „Zdarzenia” plików `architektura-<id>.md` usług Premium.

**Typy, które nie powstają**, wymienia `docs/architecture/overview.md`, rozdział „Kontrola zgodności dokumentacji i kodu” (wiersze „Usunięcie i eksport konta”, „Zdarzenia fundamentu”, „Zdarzenia aplikacji”); kontrola jakości `check-events` odrzuca je, a krok „Rejestr typów” sprawdza, że rejestr ich nie zawiera.

### 5.11 Biblioteka szyny

Kod w `nexus-platform/pakiety/events-python` (pakiet `nexus-events`, moduł `nexus_events`) i `nexus-platform/pakiety/events-ts` (pakiet `@nexus/events`); budowa koperty i weryfikacja schematów z `nexus-api-contracts` / `@nexus/api-contracts` (bez dublowania).

| Funkcja | Python | TypeScript |
|---|---|---|
| koperta z walidacją rejestru | `build_event(type, subject, data, request_id=None, data_version=1)` | `buildEvent({ type, subject, data, requestId, dataVersion })` |
| zapis w transakcji | `await outbox.add(session, envelope)` (SQLAlchemy) | `outbox.add(tx, envelope)` (Drizzle, `pg`) |
| przekaźnik | `OutboxRelay(database_url, valkey_socket).run` | `new OutboxRelay(db, valkeySocket).run` |
| konsument | `Consumer(group, streams, handler)`; `handler(envelope, session)` w transakcji z `processed_events` | `new Consumer({ group, streams, handler })` |
| cykl życia konta | `account_lifecycle.on_deleted(handler)`, `on_export_requested(builder)`; wysyłka `receipts` i `parts` klientem `nexus-identity-client` | `accountLifecycle.onDeleted(...)`, `onExportRequested(...)` |
| polecenia operatora | `nexus-events tail <strumień>`, `pending --grupa`, `requeue`, `emit --plik` (tylko instancja przedsionków), `acl --rejestr` | — |
| kontrola gotowości | wkład do `/health/ready?rodzaj=ciezka`: połączenie z szyną, wiek outboksu, opóźnienie grup składnika | jak wyżej |
| metryki (`/metrics` na porcie wewnętrznym) | `nexus_events_published_total{type}`, `nexus_events_consumed_total{group,type}`, `nexus_events_pending{group}`, `nexus_events_dead_total{group}`, `nexus_events_lag_seconds{group}`, `nexus_events_outbox_oldest_seconds`, `nexus_events_stream_bytes{stream}` | jak wyżej |

Nazwy metryk biblioteki mają prefiks `nexus_events_` i etykietę `skladnik` zamiast prefiksu `nexus_<id>_` — biblioteka jest wspólna; wyjątek zgłoszony do rozstrzygnięcia „Obserwowalność ekosystemu Nexus” (rozdział „Sprawy do decyzji”, sprawa „Prefiks metryk biblioteki szyny”).

---

## 6. Jeden licznik przestrzeni

### 6.1 Model

Jeden licznik = metryka `storage.bytes` w `nexus-billing` (`usage_counters` z kluczem `sub`, `metric`, `component`). Limit z katalogu uprawnień (`tiers.yaml`; Free: `storage.bytes` = 0, `mail.bytes` = 52 428 800 B, `wallet.files_bytes` = 10 485 760 B — `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów”). To rozwiązanie ustala składowe, pomiar i egzekwowanie; wartości limitów należą do `nexus-billing`.

| Składowa | Raportuje | Obejmuje | Pomiar | Częstość |
|---|---|---|---|---|
| `cloud` | `nexus-cloud/worker` (krok „Składowa `cloud` licznika” planu `cloud`) | całe konto Nextcloud: pliki, oryginały Photos (`/Zdjęcia`), kopie załączników czatu zapisane przez odbiorcę (`/Nexus Chat/Zapisane/`), PDF Wallet (`/Wallet/`), załączniki zapisane z poczty (`/Nexus Mail/`), kopie profilu One (`/Kopie zapasowe/Nexus One`), wyniki usług Premium (`Nexus/<usługa>/`); kosz i wersje według pomiaru z kroku „Kwota dynamiczna Nextclouda” planu `cloud` | WebDAV `PROPFIND` `quota-used-bytes` | po `cloud.file.*` (zbiorczo 30 s na konto), gdy zmiana ≥ 1 MB; uzgodnienie co 15 min |
| `mail` | `nexus-mail/control-plane` (krok „Zdarzenia i trasy dla innych składników” planu `mail`) | konto Stalwarta: poczta i — jeżeli `usedDiskQuota` je obejmuje — kalendarze, zadania, kontakty, notatki (pomiar w kroku „Licznik”) | `x:Account` `usedDiskQuota` | co 1 h i po `mail.message.received` z odstępem ≥ 5 min, gdy zmiana ≥ 1 MB |

Wariant poczty (decyzja właściciela „Poczta w Free”; rekomendacja `docs/architecture/overview.md`, rozdział „Sprawy do decyzji właściciela”, sprawa „Limity Free”: osobna metryka): (a) `mail` jest składową `storage.bytes`; (b) `nexus-mail` raportuje do metryki `mail.bytes` z własnym limitem. Kod nie zmienia się poza zmienną `DANACO_NEXUS_2_MAIL_USAGE_METRIC` (`storage.bytes` albo `mail.bytes`).

Nie są liczone: Chromium Sync (zakładki, historia, hasła — odcięcie haseł przy pełnej przestrzeni zagrażałoby bezpieczeństwu), wiadomości tekstowe czatu, przepustki bez PDF, indeks Search, miniatury Photos (metryka `nexus_photos_renditions_bytes`), `event_outbox`, archiwa eksportu (7 dni, magazyn `nexus-identity`).

### 6.2 Interfejsy

| Trasa | Kto woła | Treść |
|---|---|---|
| `PUT /api/billing/v1/internal/entitlements/{sub}/usage/storage.bytes` | `nexus-cloud-service`, `nexus-mail-service` (zakres `nexus.billing.internal`) | `{ "component": "cloud", "value": 31457280, "measured_at": "2026-10-04T08:00:00Z" }`; pomiar starszy niż zapisany — `409 konflikt` |
| `POST /api/billing/v1/internal/entitlements/{sub}/reservations` (+ `/{id}/commit`, `DELETE /{id}`) | zapisy omijające kwotę Nextclouda: załącznik wysyłany przez API `nexus-mail`, obraz notatki (`nexus-calendar`), zdjęcie kontaktu (`nexus-contacts`) | `{ "metric": "storage.bytes", "amount": 5242880, "ttl_s": 900 }` z `Idempotency-Key`; brak miejsca — `429 limit-planu` |
| `GET /api/billing/v1/entitlements/{sub}` | każdy składnik (port wewnętrzny) | migawka z `usage.storage.bytes` (`used`, `limit`, `components`, `reserved`) |
| `GET /api/billing/v1/entitlements/me/usage` | Nexus Home, aplikacje (token użytkownika, `nexus.billing`) | suma, limit, stan, składowe |
| `GET /api/cloud/v1/quota` | Nexus Home, Photos, moduł web Cloud | rozbicie składowej `cloud` na `used_by_source` (pliki, zdjęcia, czat, Wallet, Mail, kopie One, Premium, kosz, wersje) |
| `GET /api/cloud/v1/internal/users/{sub}/quota` | Wallet, Chat, usługi Premium przed zapisem do Cloud | `available_bytes`, `state`, `limit_bytes` |
| `POST /api/cloud/v1/internal/users/{sub}/reconcile` | panel operatora, `nexus-billing` | ponowny pomiar i kwota |

Biblioteki: `report_usage` i `reserve` w `nexus-entitlements` / `@nexus/entitlements` (właściciel `nexus-billing`). Wartości limitów nigdy w kodzie aplikacji — kontrola jakości: `rg -n "52428800|50 \* 1024" src` = 0.

### 6.3 Egzekwowanie

| Element | Zasada |
|---|---|
| kwota Nextclouda (twarda) | `nexus-cloud` (krok „Kwota dynamiczna Nextclouda” planu `cloud`, grupa `cloud.storage`): `quota = max(0, limit − Σ składowych innych niż cloud − aktywne rezerwacje storage.bytes)`; `occ user:setting <uid> files quota "<bajty> B"` po `billing.entitlements.changed` i `billing.usage.changed`, nie częściej niż raz na 60 s na konto; uzgodnienie co 15 min. Każda droga zapisu do Nextclouda (WebDAV, klient desktop, trasy usługowe Chat, Wallet, Photos, usługi Premium) respektuje ten sam limit |
| bezpiecznik Stalwarta | wariant (a): `maxDiskQuota = limit storage.bytes` — poczta przychodząca nie jest odrzucana z powodu plików (zasada z `skrzynki/uslugi.py::limit_planu`); wariant (b): `maxDiskQuota = limit mail.bytes` |
| suma ponad limit | możliwa tylko przez pocztę przychodzącą w wariancie (a); licznik w stanie `exceeded`, kwota Nextclouda = 0 — pliki można tylko usuwać |
| organizacje | licznik zawsze per `sub`; organizacja Business nie łączy miejsca kont; dysku organizacji nie ma — każde konto ma własny dysk, a pliki zapisane przez gościa na cudzym dysku liczą się do miejsca właściciela dysku (`docs/architecture/cloud.md`, rozdział „Dysk użytkownika i goście”) |

Stany (progi z `nexus-billing`, zdarzenie `billing.usage.threshold_reached` przy 80 i 100 %):

| Stan | Warunek | Skutek |
|---|---|---|
| `ok` | `used < 80 % limit` | brak |
| `warning` | `80 % ≤ used < 100 %` | jedno powiadomienie na przejście (`home.notifier`), pasek w Nexus Home |
| `exceeded` | `used ≥ limit` | zachowanie aplikacji według 6.4; powiadomienie |

### 6.4 Zachowanie aplikacji przy przekroczeniu

Odpowiedź REST: `429 limit-planu` z `limit_name`, `limit`, `used`, `requested`, `unit`, `plan`, `upgrade_url` (pole `upgrade_url` wskazuje `/home/storage`, bo Premium nie jest „więcej GB”). Komunikat interfejsu: „Przestrzeń konta jest pełna. Usuń niepotrzebne pliki albo zdjęcia, żeby zapisać nowe.” z odnośnikiem „Zarządzaj przestrzenią”.

| Aplikacja | `warning` | `exceeded` | Odpowiedź |
|---|---|---|---|
| Nexus Mail | baner w skrzynce | odbiór działa do bezpiecznika; wysyłka bez załączników działa; dodanie załącznika odrzucone (rezerwacja); po bezpieczniku Stalwart odracza przyjęcie kodem 4xx (nigdy 5xx — test na przedsionku) | 429 dla załącznika; SMTP 452 |
| Nexus Cloud | baner | przesyłanie, kopiowanie, przywracanie z kosza — odmowa; pobieranie, usuwanie, przenoszenie, udostępnianie — działają | WebDAV 507; REST 429 |
| Nexus Photos | baner w osi czasu | kopia zdjęć z urządzeń wstrzymana („Wstrzymano — brak miejsca”), przesyłanie ręczne odrzucone; przeglądanie i usuwanie działają | 429 (z odpowiedzi Cloud) |
| Nexus Calendar | — | wydarzenia, zadania, notatki tekstowe działają; obraz w notatce — odmowa | 429 dla obrazu |
| Nexus Contacts | — | karty działają; zdjęcie kontaktu — odmowa | 429 dla zdjęcia |
| Nexus Chat | baner w rozmowie | wiadomości tekstowe działają; załącznik — odmowa | 429 |
| Nexus Wallet | — | przepustki działają; import PDF — odmowa | 429 |
| Nexus One | — | Sync bez zmian; kopia profilu do Cloud wstrzymana, ręczna po potwierdzeniu | 429 dla kopii |
| Nexus Password, Nexus Search | — | bez zmian | — |
| Nexus Home | pasek przestrzeni z rozbiciem | strona „Przestrzeń” (`/home/storage`): największe pozycje per aplikacja z odnośnikami | — |
| usługi Premium | — | zapis wyniku do Cloud odrzucony; przebieg kończy się prośbą o zwolnienie miejsca (wynik nie ginie po cichu — `agent.interaction.requested`) | 429 |

---

## 7. Usunięcie konta i eksport danych na szynie

To rozwiązanie dostarcza transport, moduł `account_lifecycle` biblioteki i zestawy zgodności; właścicielem procedur jest `nexus-identity` (`docs/architecture/overview.md`, rozdział „Cykl życia konta”), procedura RODO — rozstrzygnięcie „Bezpieczeństwo i RODO ekosystemu Nexus”.

### 7.1 Usunięcie (rozstrzygnięcie wiążące „Usunięcie konta”)

```mermaid
sequenceDiagram
  participant H as Nexus Home (BFF)
  participant I as nexus-identity
  participant G as nexus-agent, nexus-agents
  participant B as szyna nexus:events:identity
  participant A as odbiorca (np. nexus-cloud, grupa cloud.events)
  H->>I: POST /api/identity/v1/me/deletion (świeże uwierzytelnienie, USUWAM)
  I->>G: POST /api/agent/v1/internal/accounts/{sub}/stop-runs
  G-->>I: 200 albo 409 konflikt (runs_in_progress → procedura przerwana)
  I->>I: transakcja: status=deleting, cofnięcie sesji i kluczy, deletion_receipts, event_outbox
  I->>B: identity.account.deleted {deletion_id, reason, requested_at, required_consumers}
  B->>A: XREADGROUP cloud.events
  A->>A: usunięcie danych + processed_events (jedna transakcja albo zadanie z kontrolą)
  A->>I: POST /api/identity/v1/internal/deletions/{sub}/receipts/cloud {deletion_id, result: deleted}
  I->>I: brak kompletu po 24 h → ponowna publikacja z tym samym deletion_id
  I->>B: identity.account.purged (po komplecie)
```

Wymagania dla każdego odbiorcy (zestaw `conformance/account-deletion`, krok „Usunięcie”):

| Nr | Wymaganie |
|---|---|
| 1 | konsument w grupie `<id>.events`; obsługa przez `account_lifecycle.on_deleted`; idempotencja po `data.deletion_id` (tabela `<id>`-owa `account_lifecycle_runs` z `deletion_id`, `status`, `counts`) |
| 2 | usuwa wszystkie dane `subject` z magazynu prawdy i danych pomocniczych (tabela 7.2); potwierdza dopiero po trwałym usunięciu: `POST /api/identity/v1/internal/deletions/{sub}/receipts/{skladnik}` z `{"deletion_id": "…", "result": "deleted", "counts": {…}}`, token `nexus-<id>-service`, zakres `nexus.identity.internal`, `Idempotency-Key` = `deletion_id` |
| 3 | konto nieznane składnikowi — potwierdzenie `result: deleted` z `counts` zerowymi po sprawdzeniu braku danych własnym zapytaniem |
| 4 | magazyn niedostępny — brak potwierdzenia i brak `XACK` (wpis wróci przez `XAUTOCLAIM`); błąd w dzienniku z `request_id` |
| 5 | od chwili `identity.account.deleted` tokeny tego `sub` dostają `401 konto-nieaktywne` (sprawdzenie stanu konta w `nexus-identity-client`, pamięć ≤ 60 s) |
| 6 | dane rozliczeniowe zostają w `nexus-billing` (anonimizacja według `docs/architecture/billing.md`) |
| 7 | składniki bez danych konta (`search.indexer` jako dodatkowe sprzątanie po `identity.account.purged`) nie są na liście `deletion_consumers` |

### 7.2 Co usuwa każdy odbiorca

| Odbiorca | Zakres usunięcia | Zastępuje krok `usun_dane_konta` |
|---|---|---|
| `mail` | konto Stalwarta (poczta, a z nim kalendarze, zadania, kontakty, notatki), `mailboxes`, hasła aplikacji, `jmap_change_state`; nagrobek adresu (SHA-256) zostaje | `_usun_skrzynki`, `_usun_poczte` |
| `calendar` | `jmap_sync_state`, `reminder_schedule`, `note_index`, `task_lists`, `public_links`, `imports`, `search_changes` (dane w Stalwarcie usuwa `mail`) | `_usun_kalendarze` (CalDAV Nextcloud znika po migracji) |
| `contacts` | `jmap_sync_state`, `address_suggestions`, `duplicate_*`, `imports`, `search_changes` | — |
| `cloud` | konto Nextcloud (z oryginałami zdjęć, załącznikami czatu, PDF Wallet, kopiami One, wynikami Premium), hasła aplikacji, wiersze `nexus_cloud` | „chmura” (`occ user:delete`), hasła chmury Nexus One |
| `photos` | `photos`, `albums`, `album_items`, `shares`, `renditions` (pliki miniatur), `upload_intents` | — |
| `one` | `sync_entities`, `sync_accounts`, `devices_cache` | `nexus_one_sync.zglos_usuniecie` |
| `password` | `user_settings`, `recovery_envelopes`, `checkup_snapshots`, `transfer_log`, `agent_shares` (hasła znikają z danymi Sync) | — |
| `wallet` | `wallet_passes`, `wallet_pass_reminders`, `wallet_preferences`, klucz `wallet:summary:{sub}` | — |
| `chat` | wiadomości użytkownika (w rozmowach grupowych nagrobek „Konto usunięte”), członkostwa, ustawienia, blokady, kursory | — |
| `search` | dokumenty indeksu i ustawienia | — |
| `home` | profil, preferencje, ustawienia aplikacji, powiadomienia, urządzenia push | ustawienia konta |
| `billing` | anonimizacja klienta Stripe, migawki, liczniki, rezerwacje; faktury i księga zostają | — |
| usługi Premium (9) | według rozdziałów prywatności plików `architektura-<id>.md` usług Premium | „indeks wektorowy”, „strony”, „projekty”, rozmowy, przebiegi |

### 7.3 Eksport (rozstrzygnięcie wiążące „Eksport danych”)

| Krok | Przebieg |
|---|---|
| 1 | Nexus Home — `POST /api/identity/v1/me/exports` — `identity.account.export_requested` (`export_id`, `deadline` = +72 h, `required_parts`) |
| 2 | składnik z `required_parts` (grupa `<id>.events`, `account_lifecycle.on_export_requested`) buduje część i wysyła `PUT /api/identity/v1/internal/exports/{export_id}/parts/{skladnik}` (`Content-Type: application/zip`, `Repr-Digest: sha-256=:<base64>:`, zakres `nexus.identity.internal`); `201` = przyjęta; powtórzenie z tym samym skrótem — `200`; inny skrót po `201` — `409 konflikt` |
| 3 | składnik bez danych wysyła część z samym `manifest.json` `{"empty": true}` |
| 4 | po komplecie `identity.account.export_ready` — `home.notifier`; archiwum 7 dni, poza licznikiem przestrzeni |

Formaty części:

| Składnik | Zawartość | Formaty |
|---|---|---|
| `mail` | wiadomości per folder (bez `Notes`), reguły, odpowiedź urlopowa | `mbox` (RFC 4155) per folder, `.sieve`, `settings.json` |
| `calendar` | kalendarze, zadania, notatki | `.ics` (VEVENT + VTODO) per kalendarz; notatki `.html` i `.txt` |
| `contacts` | książki adresowe | `.vcf` (vCard 4.0) per książka; grupy jako `KIND:group` |
| `cloud` | pliki własne (z `/Nexus Chat/Zapisane/`, `/Wallet/`, `/Zdjęcia`) | drzewo plików + `manifest.json` (ścieżka, rozmiar, `sha256`, daty) |
| `photos` | albumy | `albums.json` (album — ścieżki w części `cloud`, ulubione, ukryte) |
| `one` | zakładki, historia, lista czytelnicza | `bookmarks.html` (Netscape), `history.json`, `README.txt` |
| `password` | ustawienia sejfu bez haseł | `settings.json`, `README.txt` z instrukcją eksportu CSV w Nexus Password (odszyfrowanie lokalne) |
| `wallet` | przepustki | `passes.json` |
| `chat` | rozmowy i wiadomości | `conversations.json`, załączniki jako odwołania do części `cloud`; zakres wiadomości innych osób — rozstrzygnięcie „Bezpieczeństwo i RODO ekosystemu Nexus” |
| `search` | ustawienia, zapisane wyszukiwania | `settings.json` |

---

## 8. Interfejsy wynikające z tego rozwiązania (zestawienie)

| Interfejs | Właściciel | Port | Klienci (`x-nexus-clients`) |
|---|---|---|---|
| strumień `nexus:events:<id>` (`XADD` tylko właściciel) | każdy składnik | gniazdo szyny | grupy z rejestru |
| `GET /api/<id>/v1/internal/search-documents/{id}`, `…/search-documents?user_id=&since=&cursor=` | aplikacje Free z danymi w indeksie | wewnętrzny `+1` | `nexus-search-service` (zakres `nexus.<id>.internal`) |
| `GET /api/<id>/v1/internal/notification-previews/{id}` | aplikacje Free, usługi Premium | wewnętrzny `+1` | `nexus-home-service` (`notifier`) |
| `POST /api/cloud/v1/internal/nextcloud-events` | `nexus-cloud` | wewnętrzny 9291 | Nextcloud (sekret, pętla zwrotna) |
| `POST /api/mail/v1/internal/webhooks/stalwart` | `nexus-mail` | wewnętrzny 9271 | Stalwart (HMAC-SHA256) |
| `PUT /api/billing/v1/internal/entitlements/{sub}/usage/{metric}` | `nexus-billing` | 9231 | `nexus-cloud-service`, `nexus-mail-service` |
| `POST /api/billing/v1/internal/entitlements/{sub}/reservations` | `nexus-billing` | 9231 | `nexus-mail-service`, `nexus-calendar-service`, `nexus-contacts-service`, `nexus-photos-service`, `nexus-chat-service` |
| `GET /api/cloud/v1/internal/users/{sub}/quota`, `POST /api/cloud/v1/internal/users/{sub}/files` | `nexus-cloud` | 9291 | `nexus-wallet-service`, `nexus-chat-service`, `nexus-photos-service`, `nexus-mail-service`, `nexus-one-service`, usługi Premium |
| `POST /api/identity/v1/internal/deletions/{sub}/receipts/{skladnik}` | `nexus-identity` | 9211 | 22 odbiorców |
| `PUT /api/identity/v1/internal/exports/{export_id}/parts/{skladnik}` | `nexus-identity` | 9211 | składniki z danymi konta |
| `GET /api/calendar/v1/notes`, `PUT /api/calendar/v1/notes/{note_id}` (`If-Match`) | `nexus-calendar` | 9310 | panel boczny Nexus One (token użytkownika, `nexus.calendar.write`) |
| `GET/PUT /api/one/v1/sync/keys`, `GET /api/one/v1/sync/credentials?type=`, `POST /api/one/v1/sync/reset` | `nexus-one` | 9280 | Nexus Password (odbiorca `nexus-one`) |
| `/health/ready?rodzaj=ciezka` (wkład szyny) | każdy składnik | port usługi | `nexus-doctor` |

---

## 9. Kroki wdrożenia

Miejsce: `repozytorium/platforma`. Zależności zapisano identyfikatorami kroków planów (`<składnik>.<numer>`, `docs/architecture/overview.md`, rozdział „Oznaczenia kroków planów”). Wydanie: pakiety `nexus-events` i `@nexus/events` przechodzą kontrolę jakości `nexus-platform`, przedsionek składnika (zestawy zgodności na usłudze wzorcowej FastAPI i NestJS) i kanał `wewnetrzna`; publikacja do Verdaccio (<adres rejestru npm>) i indeksu PEP 503 (<adres prywatnego indeksu pakietów>).

| Nr | Krok | Kryterium ukończenia (maszynowe) | Zależność | Osd |
|---|---|---|---|---|
| `r04.R01` | Schematy: `envelope.schema.json` (8 pól, rozdział „Koperta (wiążąca)”), `registry.schema.json`, `forbidden-fields.json`; `fixtures/valid`, `fixtures/invalid` | `pytest` z `jsonschema` i `ajv validate` przyjmują wszystkie `valid/*`, odrzucają wszystkie `invalid/*` (≥ 20, w tym koperta z `event_id`, `source` bez `/<proces>`, pole `object_id` poza `data`); przykład z `docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja” przyjęty | kroki „`nexus-platform/contracts/`” i „Repozytorium `nexus-platform`, pakiet `nexus_wydania`” planu `platforma` | 2 |
| `r04.R02` | Rejestr typów (rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”) i schematy `data` ok. 130 typów aplikacji Free i fundamentu (nazwy z plików właścicieli) | test: każdy typ ma schemat, `owner` = prefiks, ≥ 1 konsument z `groups`; żaden schemat nie zawiera pola zakazanego; 0 typów wycofanych z `docs/architecture/overview.md`, rozdział „Kontrola zgodności dokumentacji i kodu”; `rg -n "mail\.message\.read\|event_outbox\|home\.export\.requested" contracts/` = 0 | krok „Schematy” | 4 |
| `r04.R03` | Instancje szyny (rozdział „Instancje i środowiska”): szablon `valkey-events.service.szablon`, wpis w `uslugi/skladniki.json`, render `users.acl` z rejestru (`nexus-events acl`), kontrola `doctor` „szyna zdarzeń” | `valkey-cli -s …/produkcja/valkey-events.sock CONFIG GET appendonly` = `yes`, `maxmemory-policy` = `noeviction`, `port` = `0`; `nexus_mail` — `NOPERM` przy `XADD nexus:events:cloud`; `nexus_cloud_test` — `NOPERM` przy `XADD nexus:events:cloud`; `nexus-platform uslugi/renderuj.py --sprawdz` kod 0; `nexus-doctor --kontrola "szyna zdarzeń"` = `OK` w `produkcja`, `test`, `przedsionek` | krok „Valkey z ACL na środowisko” planu `platforma` i krok „Rejestr typów” | 2 |
| `r04.R04` | `events-python` (`nexus-events`): outbox, przekaźnik z `pg_notify`, konsument (`XAUTOCLAIM`, martwe, deduplikacja), prefiks środowiska, `account_lifecycle`, polecenia operatora, metryki | testy na prawdziwym Valkey 9.1.2 i PostgreSQL 18 (instancje próbne CI na porcie 5435 i gnieździe CI): zabicie konsumenta przed `XACK` — wpis przejęty ≤ 90 s; 10 błędów — `nexus:events:dead:<grupa>`; podwójne dostarczenie — jeden skutek; restart Valkey z AOF — 0 utraconych z 10 000; przerwa szyny 5 min — 0 utraconych, outbox opróżniony ≤ 60 s po powrocie; pokrycie ≥ 90 % | kroki „Schematy” i „Instancje szyny” oraz krok „`nexus-platform/contracts/`” planu `platforma` | 7 |
| `r04.R05` | `events-ts` (`@nexus/events`, klient `iovalkey` przez gniazdo) z tym samym zestawem testów | zestaw kroku „events-python” zielony; test krzyżowy: zdarzenie z Pythona odebrane w TS i odwrotnie, koperty bajtowo zgodne ze schematem | krok „events-python” | 5 |
| `r04.R06` | `nexus-contract check-events` w kontroli jakości nadawcy i konsumenta | repozytorium testowe: typ spoza rejestru — kod 1; `source` spoza listy — kod 1; grupa bez wpisu konsumenta — kod 1; grupa spoza `groups` — kod 1; schemat z polem zakazanym — kod 1; zgodne — 0 | kroki „Rejestr typów” i „events-python” | 2 |
| `r04.R07` | Źródła Stalwarta (rozdział „Źródła zdarzeń z magazynów, które nie publikują same”): specyfikacja dla kroków „Zdarzenia i trasy dla innych składników” planu `mail`, „Proces worker” planu `calendar` i „Zdarzenia `contacts.*`” planu `contacts`, moduł `changes-feed` w `@nexus/jmap-client`, test przekrojowy i pomiar obciążenia | przedsionek ekosystemu: doręczenie wiadomości — `mail.message.received` w `test:nexus:events:mail` ≤ 10 s z `source = nexus-mail/control-plane`; zmiana wydarzenia przez CalDAV — `calendar.event.updated` ≤ 60 s; zmiana notatki przez IMAP — `calendar.note.updated` ≤ 60 s i 0 zdarzeń `mail.message.*` dla `Notes`; zabicie `control-plane` między zapisem a `XADD` — 0 utraconych, 0 podwójnych skutków u `search.indexer`; 2 000 subskrypcji EventSource — CPU Stalwarta < 50 % rdzenia | kroki „Zdarzenia i trasy dla innych składników” planu `mail`, „Proces worker” planu `calendar` i „Zdarzenia `contacts.*`” planu `contacts` | 2 |
| `r04.R08` | Źródło Nextclouda: specyfikacja i test przekrojowy | przesłanie pliku WebDAV — `cloud.file.created` ≤ 10 s; usunięcie folderu — `cloud.file.deleted` z `node_type=folder`; wyłączony `webhook_listeners` — te same typy z API aktywności ≤ 30 s | krok „Most Nextclouda i zdarzenia `cloud.*`” planu `cloud` | 1 |
| `r04.R09` | Licznik (rozdział „Jeden licznik przestrzeni”): zestaw `conformance/storage`, pomiar zakresu `usedDiskQuota` (kalendarz, notatki) i `quota-used-bytes` (kosz, wersje); wynik wpisany do `README.md` `nexus-cloud` i `nexus-mail` | konto Personal Standard 100 MB: poczta 30 MB — składowa `mail` = 30 MB ± 1 % ≤ 70 min; kwota Nextclouda ≤ 70 MB ≤ 2 min od `billing.usage.changed`; przesłanie 25 MB przez WebDAV — 507; to samo przez `POST /api/cloud/v1/internal/users/{sub}/files` — `429 limit-planu` zgodne z `problemy.json`; 80 % — dokładnie jedno `billing.usage.threshold_reached`; rezerwacja obrazu notatki ponad limit — 429; SMTP po bezpieczniku — 452, nie 5xx | kroki „Rezerwacje limitów i liczniki” i „Treść i wyzwalacze `billing.entitlements.changed`” planu `platnosci`, kroki „Składowa `cloud` licznika” i „Kwota dynamiczna Nextclouda” planu `cloud` oraz krok „Zdarzenia i trasy dla innych składników” planu `mail` | 2 |
| `r04.R10` | Usunięcie: moduł `account_lifecycle.on_deleted`, zestaw `conformance/account-deletion` | aplikacja wzorcowa: `identity.account.deleted` — zapytania kontrolne zwracają 0 wierszy, `receipts` wywołane raz z `result=deleted`; ponowna publikacja z tym samym `deletion_id` — 0 nowych skutków, `receipts` powtórzone; konto nieznane — `receipts` z zerowymi `counts`; magazyn niedostępny — brak `receipts` i brak `XACK`; token usuwanego `sub` — `401 konto-nieaktywne` | kroki „events-python” i „events-ts” oraz krok „Procedura usunięcia konta” planu `tozsamosc` | 3 |
| `r04.R11` | Eksport: `account_lifecycle.on_export_requested`, formaty części, zestaw `conformance/account-export` | część wysłana `PUT …/parts/{skladnik}` z poprawnym `Repr-Digest` — `201`; powtórka — `200`; inny skrót — `409`; walidacja formatów (`mailbox.mbox`, `icalendar`, `vobject`, parser HTML dla `bookmarks.html`); część pusta z `{"empty": true}`; 1 GB ≤ 30 min | krok „Usunięcie” oraz krok „Procedura usunięcia konta” planu `tozsamosc` (trasy eksportu) | 4 |
| `r04.R12` | Silnik offline `@nexus/jmap-sync`: interfejs `JmapTypeBackend<T>`, testy konfliktów (rozdział „Uogólnienie silnika offline (`nexus-mail/packages/sync`)”) | `engine.test.ts`: konflikt tej samej właściwości, usunięcie kontra edycja, notatka `interactive` (okno z trzema wyborami — test komponentu Calendar), `background` (nowy UUID, tytuł z dopiskiem), notatka z IMAP Apple z tym samym UUID rozpoznana; 5 nieudanych prób — przeładowanie | krok „Uogólnienie packages/sync do JmapTypeBackend<T>” planu `mail` i krok „Notatki” planu `calendar` | 3 |
| `r04.R13` | `nexus:run-finished` (pub/sub) — `agent.run.completed` / `agent.run.failed` (Streams) — wymaganie dla `nexus-agent` | test przekrojowy: restart `home.notifier` w chwili zakończenia przebiegu — powiadomienie dostarczone po starcie, dokładnie jedno przy dwóch instancjach `notifier` | krok „Zdarzenia `agent.*`” planu `agent-nexus` | 0,5 |
| | **Razem w tym rozwiązaniu** | | | **37,5** |

Kolejność: kroki od „Schematy” do „`nexus-contract check-events` w kontroli jakości nadawcy i konsumenta” w etapie „Fundament techniczny” (warunek kamienia „Fundament techniczny”); kroki „Usunięcie” i „Eksport” przed kamieniem „Ekosystem na przedsionku, kontrakt Free 1.0” (wydanie `@nexus/events@1.0.0` w kroku „Potok pakietów kontraktu i szyny”); kroki od „Źródła Stalwarta” do „Licznik” oraz krok „Silnik offline @nexus/jmap-sync” w etapie „Aplikacje Free” razem z falą 1–2 aplikacji. Nakład kontraktu aplikacji Free (kroki od „Schemat deklaracji `premium-extensions.schema.json`” do „Potok pakietów kontraktu i szyny”) — 18 osd (rozdział „Kroki wdrożenia kontraktu”); razem temat tego rozwiązania = 55,5 osd (plan wykonawczy `overview` (poza repozytorium), rozdział „Tematy przekrojowe (liczone raz, poza sumami składników)”).

Nakład po stronie aplikacji (publikacja, konsumenci, odbiorca usunięcia, części eksportu, pomiar) jest w planach składników (rozdział „Wpływ na aplikacje i usługi”) i nie jest tu liczony. Instancja szyny jest liczona tutaj (krok „Instancje szyny”), nie w `platforma`.

---

## 10. Wpływ na aplikacje i usługi

| Składnik | Magazyn prawdy | Publikuje (`source`) | Konsumuje (grupa) | Licznik | Offline | Krok w planie składnika |
|---|---|---|---|---|---|---|
| `nexus-home` | `nexus_home` | `home.*` (`nexus-home/api`) | `identity.*`, `billing.*`, `platform.release.promoted` (`home.events`); typy powiadomień (`home.notifier`) | pasek i strona przestrzeni | `@nexus/preferences-client` | `home` (moduły `account`, `events`), rozstrzygnięcie „Powiadomienia w ekosystemie Nexus” |
| `nexus-identity` | `nexus_identity` | `identity.*` (`api`, `worker`) | `billing.entitlements.changed`, `home.preferences.changed` (`identity.events`) | — | — | `tozsamosc` (kroki „Model docelowy” i „Procedura usunięcia konta”) |
| `nexus-billing` | `nexus_billing` | `billing.*` (`worker`, `webhooks`) | `identity.*` (`billing.events`), lejek (`billing.funnel`) | właściciel licznika; `billing.usage.changed` | — | `platnosci` (uprawnienia i licznik) |
| `nexus-mail` | Stalwart | `mail.*` (`control-plane`) | `identity.*`, `billing.*`, `platform.migration_step.completed` (`mail.events`) | składowa `mail`, bezpiecznik, rezerwacje załączników | `@nexus/jmap-sync` (właściciel) | `mail` (kroki „Zdarzenia i trasy dla innych składników”, „Publikacja @nexus/jmap-client w rejestrze pakietów platformy”, „Uogólnienie packages/sync do JmapTypeBackend<T>”, „Konta Stalwarta dla wszystkich kont Nexus Home”) |
| `nexus-calendar` | Stalwart | `calendar.*` (`worker`) | `identity.*`, `billing.*`, `home.preferences.changed` (`calendar.events`) | rezerwacja obrazu notatki | `@nexus/jmap-sync`; okno konfliktu notatek | `calendar` (kroki „Notatki”, „Proces worker”, „Cykl życia konta”) |
| `nexus-contacts` | Stalwart | `contacts.*` (`worker`) | `identity.*`, `billing.*` (`contacts.events`) | rezerwacja zdjęcia | `@nexus/jmap-sync` | `contacts` (kroki „Podpowiedzi adresów”, „Zdarzenia `contacts.*`”, „Cykl życia konta”) |
| `nexus-cloud` | Nextcloud | `cloud.*` (`worker`) | `identity.account.created` (`cloud.provisioning`); `billing.entitlements.changed`, `billing.usage.changed` (`cloud.storage`); `identity.*` (`cloud.events`) | składowa `cloud`, kwota dynamiczna, `GET /quota` | klient desktop Nextcloud | `cloud` (kroki „Składowa `cloud` licznika”, „Kwota dynamiczna Nextclouda”, „Most Nextclouda i zdarzenia `cloud.*`”, „Cykl życia konta”) |
| `nexus-photos` | Nextcloud + `nexus_photos` | `photos.*` (`worker`) | `cloud.file.*` (`photos.ingest`), `identity.*`, `billing.usage.threshold_reached` (`photos.events`) | w składowej `cloud` | kolejka przesyłania | `photos` (kroki „Zdarzenia `photos.*` i dokumenty Search”, „Cykl życia konta”) |
| `nexus-one` | Chromium Sync | `one.*` (`sync`) | `identity.*`, `platform.release.promoted`, `platform.ecosystem.promoted` (`one.events`) | nieliczony; kopia profilu w `cloud` | Chromium | `one` (kroki „Baza `nexus_one`, `event_outbox` i publikacja `one.*`”, „Cykl życia konta”) |
| `nexus-password` | Sync + `nexus_password` | `password.*` (`api`) | `one.sync.reset`, `one.sync.keys_changed`, `one.credentials.changed` (`password.events`); `identity.*` (`password.events`) | nieliczony | Chromium | `password` (krok „Wpięcie kontraktu”) |
| `nexus-wallet` | `nexus_wallet` | `wallet.pass.*` (`api`) | `billing.*`, `identity.*` (`wallet.events`) | PDF w `cloud` | brak zapisu offline | `wallet` (krok „Zdarzenia i cykl życia konta”) |
| `nexus-chat` | `nexus_chat` + Cloud | `chat.*` (`api`) | `identity.*`, `billing.*` (`chat.events`) | załączniki w przekazie (7 dni), kopie odbiorcy w `cloud` | `client_msg_id` | `chat` (kroki „Zdarzenia, rejestr, dokumenty dla Search i podglądy powiadomień”, „Cykl życia konta”) |
| `nexus-search` | indeks pochodny | `search.*` (`indexer`, `api`) | wszystkie typy z grupą `search.indexer`; `identity.*` (`search.events`) | nieliczony | — | `search` (kroki „Indeksator”, „Cykl życia konta”) |
| `nexus-agent` | `nexus_agent` | `agent.*` (`worker`) | `identity.*`, `billing.*` (`agent.events`) | wyniki w `cloud` | — | `agent-nexus` (zdarzenia przebiegów, `stop-runs`) |
| `nexus-memory` | `nexus_memory` + Qdrant | `memory.*` | `search.document.*` (`memory.indexer`, tylko Premium ze zgodą) | — | — | `memory` (rozstrzygnięcie „Pamięć agenta między aplikacjami (Nexus Memory)”) |
| `nexus-agents` | `nexus_agents` | `agents.*` | typy aplikacji wybrane w automatyzacjach (`agents.automations`, tylko Premium) | — | — | `agents` |
| pozostałe usługi Premium | bazy własne + Cloud | `<id>.*` | `identity.*`, `billing.*` (`<id>.events`) | wyniki w `cloud` | — | plany usług Premium |
| `nexus-platform` | — | `platform.*` | `platform.audit`; instancje szyny, `doctor`, panel (martwe wpisy, opóźnienia grup) | — | — | krok „Instancje szyny”; panel operatora (rozstrzygnięcie „Wsparcie i eksploatacja”) |

Wpływ na usługi serwera: dwie nowe jednostki (`danaco-nexus-valkey-events`, `danaco-nexus-valkey-events-przedsionki`) w zimnym starcie przed wszystkimi składnikami (`danaco-nexus-2-postgres-production` — `danaco-nexus-valkey`, `danaco-nexus-valkey-events` — `danaco-nexus-identity` — …); Nextcloud z włączonym `webhook_listeners`; Stalwart z kluczem usługowym tylko do odczytu `svc-mail-events` (`allowedIps` = `127.0.0.1`) dla modułu `events` i procesów `worker` Calendar i Contacts.

---

## 11. Zależności

| Składnik | Kierunek | Interfejs | Kroki tego rozwiązania | Charakter |
|---|---|---|---|---|
| `platforma` (część „Potok repozytoriów i wydań”) | korzysta z | repozytorium `nexus-platform`, wspólna kontrola jakości, szablon repozytorium, rejestr pakietów, testy kontraktowe w budowie głównej | kroki „Schematy”, „`nexus-contract check-events` w kontroli jakości nadawcy i konsumenta”, „Wpięcie kontraktu w szablon repozytorium” i „Potok pakietów kontraktu i szyny” | twarda |
| `platforma` (część „Usługi serwera, środowiska, panel operatora”) | korzysta z | Valkey z ACL (krok „Valkey z ACL na środowisko” planu `platforma`), katalog gniazd wspólnych, `doctor`, rejestr składników | krok „Instancje szyny” | twarda |
| kontrakty wspólne (kroki „`nexus-platform/contracts/`” i „Schemat rejestru aplikacji” planu `platforma`) | korzysta z | `contracts/`, `nexus-api-contracts`, `@nexus/api-contracts`, katalog problemów | kroki „Schematy” i „events-python” | twarda |
| `platnosci` | korzysta z | `usage_counters`, rezerwacje, `billing.usage.threshold_reached`, `billing.usage.changed` (wniosek), `nexus-entitlements` | krok „Licznik” | twarda |
| `tozsamosc` | korzysta z | `identity.account.deleted`, `identity.account.purged`, `export_*`, `receipts`, `parts`, klienci usług, `nexus-identity-client` | kroki „Usunięcie” i „Eksport” | twarda |
| `mail` | dostarcza dla / korzysta z | moduł `events`, `changes-feed`, `@nexus/jmap-sync`, składowa `mail` / szyna, specyfikacja konfliktów | kroki „Źródła Stalwarta”, „Licznik” i „Silnik offline @nexus/jmap-sync” | twarda |
| `calendar`, `contacts` | dostarcza dla | moduły zdarzeń procesów `worker`, okno konfliktu notatek | kroki „Źródła Stalwarta” i „Silnik offline @nexus/jmap-sync” | twarda |
| `cloud` | dostarcza dla | most Nextclouda, pomiar, kwota dynamiczna | kroki „Źródło Nextclouda” i „Licznik” | twarda |
| `home` (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”, `notifier`) | konsument | grupa `home.notifier` | — | miękka |
| `search` (rozstrzygnięcie „Wyszukiwanie przekrojowe (Nexus Search)”) | konsument | grupa `search.indexer` | — | miękka |
| `agent-nexus` | dostarcza dla | `agent.run.*`, `stop-runs` | krok „nexus:run-finished (pub/sub) → agent.run.completed / agent.run.failed (Streams)” | miękka |
| r12 | korzysta z | metryki `nexus_events_*`, `traceparent` w wpisie strumienia, alerty martwych wpisów | — | miękka |
| r13 | korzysta z | protokół usunięcia i eksportu, lista pól zakazanych | kroki „Usunięcie” i „Eksport” | twarda |

---

## 12. Ryzyka

| Ryzyko | Skutek | Ograniczenie |
|---|---|---|
| Nazwy wycofane wracają do plików albo kodu przed wydaniem `@nexus/events@1.0.0` | czerwone `check-events` w 25 repozytoriach; po kroku „Potok pakietów kontraktu i szyny” zmiana = nowa wersja główna i 90 dni podwójnej publikacji | kontrola dokumentacji z `docs/architecture/overview.md`, rozdział „Kontrola zgodności dokumentacji i kodu” i kontrola jakości `check-events`; kontrola rejestru w kroku „Rejestr typów” |
| Utrata zasilania między `XADD` a `fsync` AOF (≤ 1 s) | zdarzenia opublikowane, ale nieutrwalone w szynie | `published_at` ustawiane po `XADD`; przy restarcie instancji po awarii przekaźnik ponownie publikuje wiersze z ostatnich 5 s (`published_at > now − 5 s`), konsumenci odrzucają duplikaty przez `processed_events` |
| Pamięć szyny rośnie szybciej niż szacunek | `XADD` odrzucony (`noeviction`) | outbox trzyma zdarzenia; alert przy 70 % `maxmemory`; skrócenie `MAXLEN` tylko decyzją operatora |
| Subskrypcje JMAP push obciążają Stalwart | opóźnienia `calendar.*`, `contacts.*` | ograniczenie do kont aktywnych 30 dni, tryb samego przeglądu (rozdział „Źródła zdarzeń z magazynów, które nie publikują same”), pomiar w kroku „Źródła Stalwarta” |
| `webhook_listeners` niestabilne w Nextcloud 34 | opóźnienie zdarzeń plików i kwoty | wariant API aktywności (≤ 30 s), uzgodnienie licznika co 15 min |
| `usedDiskQuota` nie obejmuje kalendarzy, kontaktów, notatek | część danych poza licznikiem | dane małe; zapis w opisie planu Free (rozstrzygnięcie „Cennik i lejek”) po pomiarze w kroku „Licznik” |
| Kwota Nextclouda opóźniona o ≤ 2 min po zmianie poczty | chwilowe przekroczenie limitu | stan `exceeded` i kwota 0 po przeliczeniu; okno konfigurowalne |
| `nexus-billing` nie przyjmie `billing.usage.changed` | kwota przeliczana tylko co 15 min | uzgodnienie cykliczne działa bez zdarzenia |
| Brak kopii zapasowych szyny i baz (decyzja właściciela „Kopie zapasowe”) | po utracie dysku: utrata 7 dni historii strumieni | szyna nie jest magazynem prawdy — odtworzenie z magazynów (pełne przeindeksowanie, `reconcile`); kopie wyłącznie w ramach automatyzacji zatwierdzonej przez właściciela |
| Konsument Premium (`memory.indexer`, `agents.automations`) przetworzy zdarzenie konta Free | naruszenie „Free bez AI” | sprawdzenie migawki uprawnień przed skutkiem; test E2E „konto Free → 0 wierszy w `memory`” w kroku „Usunięcie” zestawu przekrojowego |

Blokady zewnętrzne: brak — wszystkie kroki wykonalne na danaco-nexus. Zależność od zgody właściciela: instalacja Verdaccio (`docs/architecture/overview.md`, rozdział „Sprawy do decyzji właściciela”, sprawa „Instalacja Verdaccio (`danaco-nexus-npm`) przez straż pakietów”) dla publikacji `@nexus/events`.

---

## 13. Stan ujednolicenia plików

Niezgodności wykryte przy opracowaniu tego rozwiązania (publikacja z pominięciem `event_outbox` w `docs/architecture/mail.md`, nazwy zdarzeń lejka `clicked`/`dismissed`, `source` bez procesu, grupy `calendar.provisioning` i `contacts.provisioning`, raportowanie składowych licznika przez składniki inne niż `nexus-cloud` i `nexus-mail`, trasy `receipts` i `parts` opisane jako wycofane, nakład tematu w planie głównym) naniesiono w plikach składników 2026-10-04. Stan utrzymują: kontrola dokumentacji z `docs/architecture/overview.md`, rozdział „Kontrola zgodności dokumentacji i kodu”, krok „Rejestr typów” (rejestr bez typów wycofanych) i kontrola jakości `check-events` w każdym repozytorium.

---

## 14. Sprawy do decyzji

| Nr | Sprawa | Warianty | Rekomendacja | Kto | Blokuje |
|---|---|---|---|---|---|
| 1 | Pola `object_id`, `traceparent` | rozstrzygnięte: `data.object_id` i pole `traceparent` wpisu strumienia (`docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja”) | — | — | — |
| 2 | Zdarzenie `billing.usage.changed` (`metric`, `component`, `used`, `limit`) | przyjąć jako 14. typ `billing.*` / nie przyjmować | przyjąć — kwota Nextclouda reaguje ≤ 2 min zamiast ≤ 15 min | `platnosci` | krok „Kwota dynamiczna Nextclouda” planu `cloud` i krok „Licznik” |
| 3 | Poczta w Free (decyzja właściciela „Poczta w Free”) | składowa `mail` / metryka `mail.bytes` | **rozstrzygnięte 04.10.2026:** w Free osobna metryka `mail.bytes` 50 MB; w planach płatnych składowa `mail` licznika `storage.bytes` | właściciel | `tiers.yaml`, `DANACO_NEXUS_2_MAIL_USAGE_METRIC` (`docs/architecture/overview.md`, rozdział „Sprawy do decyzji właściciela”, sprawa „Limity Free”) |
| 4 | Wersje plików w Free (decyzja właściciela „Wersje plików w Free”) | tak / nie | tak | właściciel | pomiar `quota-used-bytes` w kroku „Kwota dynamiczna Nextclouda” planu `cloud` |
| 5 | Prefiks metryk biblioteki szyny | `nexus_events_*` z etykietą `skladnik` / `nexus_<id>_events_*` | `nexus_events_*` — jedna biblioteka, jeden pulpit Grafany | `docs/adr/0012-observability.md` (`platforma`) | krok „events-python” |
| 6 | Historia Nexus One w Nexus Search (decyzja właściciela „Historia Nexus One w Search”) | lokalnie / indeks serwerowy za zgodą | lokalnie; `one.history.changed` pozostaje `proposed` | właściciel | krok „Indeks historii dla Nexus Search za zgodą” planu `one` |
| 7 | Przepustki Wallet w Nexus Search (decyzja właściciela „Przepustki Wallet w Nexus Search”) | poza indeksem / bez kodów i numerów | poza indeksem w pierwszym wydaniu | właściciel | krok „Dokumenty dla Nexus Search” planu `wallet` |
| 8 | Historia wersji notatek (O-21) | brak w pierwszym wydaniu / wersje w Stalwarcie | brak | właściciel | `calendar` |
| 9 | Kopie zapasowe magazynów prawdy (decyzja właściciela „Kopie zapasowe”) | brak / automatyzacja właściciela (RocksDB Stalwarta przy wstrzymaniu zapisu, bazy, pliki Nextcloud) | decyzja wyłącznie właściciela przed oknami przełączenia migracji: poczty, kalendarzy i MX oraz chmury, AI, stron i witryny | właściciel | okna migracji (rozstrzygnięcie „Start bez migracji danych z Nexusa 1.0”) |

---

## 15. Kontrakt aplikacji Free

Kontrakt obowiązuje 10 repozytoriów aplikacji Free i `nexus-home` (punkty panelu startowego). Sprawdza go kontrola jakości każdego repozytorium poleceniami pakietu kontraktu (rozdział „Pakiet kontraktu”); wersję 1.0 wydaje krok „Potok pakietów kontraktu i szyny”, po którym zmiana niezgodna wymaga nowej wersji głównej i 90 dni podwójnej publikacji (`docs/architecture/overview.md`, decyzja architektoniczna „Szyna zdarzeń na Valkey Streams z kopertą i `event_outbox`”).

### 15.1 Składniki kontraktu

| Nr | Obowiązek aplikacji | Norma | Sprawdzenie |
|---|---|---|---|
| 1 | Deklaracja punktów rozszerzeń Premium w `extensions/premium.json` | `docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”; schemat `nexus-platform/contracts/rozszerzenia/premium-extensions.schema.json` | `nexus-contract validate-manifest` (kroki „Schemat deklaracji `premium-extensions.schema.json`” i „nexus-contract validate-manifest, build-registry i --catalog”) |
| 2 | Wyłącznie komponent `ExtensionSlot` (React) albo `nx-extension-slot` (Lit) z `@nexus/design-shell` w miejscu punktu; brak importów kodu warstwy 3 i adresów usług Premium | `docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”; `docs/architecture/design.md` (krok „@nexus/design-shell” planu `design`) | `nexus-contract check-extensions` (krok „nexus-contract check-extensions”), testy slotu (krok „Specyfikacja zachowania slotu i testy kontraktowe slotu”) |
| 3 | Lejek: `<id>.premium_extension.viewed` i `.activated` przez własną trasę `POST /api/<id>/v1/premium-extension-events` (`{extension_id, kind, surface, session_id}`) | `docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”; rozstrzygnięcie wiążące „Punkty Premium w aplikacjach Free” | `check-events` (krok „nexus-contract check-events w kontroli jakości nadawcy i konsumenta”), test E2E warstwy 4 (krok „Generator testu E2E warstwy 4”) |
| 4 | Publikacja zdarzeń przez `event_outbox`, konsumpcja w grupie `<id>.events` z `processed_events` | rozdział „Szyna zdarzeń na Valkey” | `check-events`, zestaw `conformance/service` (krok „Zestaw zgodności `conformance/service` szkieletu usługi”) |
| 5 | Składowe licznika przestrzeni i odpowiedź `429 limit-planu` | rozdział „Jeden licznik przestrzeni” | zestaw `conformance/storage` (krok „Licznik”) |
| 6 | Odbiorca `identity.account.deleted` z `receipts` i część eksportu z `parts` | rozdział „Usunięcie konta i eksport danych na szynie”; `docs/architecture/overview.md`, załącznik „Usunięcie konta i eksport danych” | zestawy `conformance/account-deletion`, `conformance/account-export` (kroki „Usunięcie” i „Eksport”) |
| 7 | Szkielet usługi: trasy `/api/<id>/v1/…` i `/api/<id>/v1/internal/…` na porcie wewnętrznym, `/health/live`, `/health/ready`, `/metrics` na porcie `+1`, błędy z załącznika „Katalog typów błędów (RFC 9457)”, BFF z ciasteczkiem `__Host-`, uprawnienia przez `nexus-entitlements` | `docs/architecture/overview.md`, załączniki od „Konwencje API” do „Uwierzytelnianie między usługami” oraz rozdziały „Ustalenia” (w rozdziale „Tożsamość: jeden dostawca OIDC”) i „Granice zaufania i zasady” | zestaw `conformance/service` (krok „Zestaw zgodności `conformance/service` szkieletu usługi”), kontrakt gotowości (krok „`doctor/`” planu `platforma`) |

### 15.2 Pięć warstw ochrony „Free bez AI”

| Warstwa | Co sprawdza | Narzędzie | Skutek naruszenia |
|---|---|---|---|
| 1. Zależności | brak pakietów warstwy 3 (`@nexus/agent-embed`, `@nexus/sse-client`, `nexus-agent-client` i pakietów z listy `nexus-platform/contracts/free-bez-ai.json`) w manifestach i zamkach pakietów | `nexus-contract check-extensions --warstwa zaleznosci` | kontrola jakości czerwona |
| 2. Kod | brak adresów hostów i tras warstwy 3 (`/api/agent/`, `/api/ai/`, `/api/memory/` … — lista z rejestru aplikacji `kind=premium`) w kodzie źródłowym i w zbudowanych paczkach | `nexus-contract check-extensions --warstwa kod` | kontrola jakości czerwona |
| 3. Deklaracja i budowa główna | deklaracja zgodna ze schematem; `status: active` tylko z rejestracją dostawcy; `premium_provider` równy składnikowi rejestrującemu | `nexus-contract validate-manifest`, `build-registry` w budowie głównej | budowa główna czerwona |
| 4. Przeglądarka | konto Free: 0 żądań do hostów i tras warstwy 3; slot `hidden` bez węzła DOM, `teaser` z zaślepką i jednym `viewed` na sesję; konto Premium: kliknięcie wysyła `POST {agent}/api/agent/v1/actions` do BFF Agenta (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”) | wygenerowany test Playwright `premium-free-guard.spec.ts` z pomocnikiem `loginAsFreeUser` | kontrola jakości czerwona |
| 5. Serwer | proces aplikacji Free nie wysyła żądań do hostów i tras warstwy 3 | strażnik wyjścia `DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD=fail` dla `httpx` i `undici`/`fetch` (moduł `premium` pakietu kontraktu) | wyjątek, licznik `nexus_app_contract_egress_violations_total`, alert |

### 15.3 Wymagania dla usług Premium jako dostawców działań

Usługa Premium rejestruje działania w `extensions.json` (`extension_id`, `action` z `method`, `path` = `/api/<id usługi>/v1/…`, `kind`, `requires`); budowa główna odrzuca rejestrację bez deklaracji aplikacji i deklarację `active` bez rejestracji. Działania z `premium_provider = agent` obsługuje `nexus-agent` (`docs/architecture/agent-nexus.md`, rozdział „Punkty rozszerzeń w aplikacjach Free”, krok „Rejestracja działań Agenta dla deklaracji aplikacji Free i Nexus Home z `premium_provider = agent`” planu `agent-nexus`); pozostałe usługi rejestrują wyłącznie działania z `premium_provider` równym ich identyfikatorowi.

### 15.4 Pakiet kontraktu

| Element | Ustalenie |
|---|---|
| Miejsce | `nexus-platform/pakiety/app-contract-python` (`nexus-app-contract`) i `pakiety/app-contract-ts` (`@nexus/app-contract`); schematy w `nexus-platform/contracts/rozszerzenia/` |
| Zawartość | polecenia `nexus-contract validate-manifest`, `build-registry`, `check-extensions`, `check-events` (z pakietu szyny); moduł `premium` (strażnik wyjścia); `testing/` (generator E2E, `loginAsFreeUser`, testy slotu); `conformance/service` |
| Wersjonowanie | jedna wersja z `@nexus/events` i `nexus-events` (pole `version` pakietów w `umowy/packages`); semver; zmiana niezgodna — nowa wersja główna i 90 dni podwójnej obsługi |
| Publikacja | Verdaccio `<adres rejestru npm>` (`@nexus/*`) i indeks PEP 503 `<adres prywatnego indeksu pakietów>` (`nexus-*`), kanał `wewnetrzna` |
| Przypięcie | każde repozytorium przypina wersję w zamku pakietów; budowa główna (`nexus-wydania ekosystem sprawdz`) odrzuca dwa składniki z różną wersją główną pakietu kontraktu |

### 15.5 Kroki wdrożenia kontraktu

Miejsce: `repozytorium/platforma`; wykonuje zespół kontraktu razem z krokami od „Schematy” do „nexus:run-finished (pub/sub) → agent.run.completed / agent.run.failed (Streams)”.

| Nr | Krok | Kryterium ukończenia (maszynowe) | Zależność | Osd |
|---|---|---|---|---|
| `r04.K01` | Schemat deklaracji `premium-extensions.schema.json` (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”) i generator listy celów `premium-targets.json` z rejestru aplikacji | walidacja `fixtures/` (≥ 15 przypadków); deklaracje 10 aplikacji i `home.dashboard.agent` jako pliki wzorcowe — przyjęte; plik z polami spoza schematu — odrzucony z komunikatem wskazującym załącznik „Punkty rozszerzeń Premium” | kroki „Schematy”, „`nexus-platform/contracts/`” i „Schemat rejestru aplikacji” planu `platforma` | 1,5 |
| `r04.K02` | Specyfikacja zachowania slotu i testy kontraktowe slotu w `testing/` (implementację komponentów `ExtensionSlot` i `nx-extension-slot` wykonuje krok „@nexus/design-shell” planu `design`) | testy w galerii `nexus-design`: Free `hidden` — brak węzła DOM; `teaser` — zaślepka i jedno `viewed` na sesję; kliknięcie zaślepki — `activated` i przejście na `{home}/premium?from=<extension_id>`; Premium — dokładnie jedno `POST {agent}/api/agent/v1/actions`; Free — 0 żądań poza własnym BFF | krok „Schemat deklaracji `premium-extensions.schema.json`” | 1,5 |
| `r04.K03` | `nexus-contract check-extensions` — warstwy 1 i 2 z listą `free-bez-ai.json` | repozytorium wzorcowe z 4 naruszeniami — kod 1 i 4 wykryte naruszenia; repozytorium czyste — kod 0; czas dla repozytorium wielkości `nexus-mail` ≤ 60 s | krok „Schemat deklaracji `premium-extensions.schema.json`” i krok „Przypadki Free bez AI dla scenariusza E2E przedsionka ekosystemu” planu `platnosci` | 2 |
| `r04.K04` | Generator testu E2E warstwy 4 (`premium-free-guard.spec.ts`) i pomocnik `loginAsFreeUser` | test wygenerowany dla aplikacji wzorcowej: zielony dla zgodnej, czerwony po dodaniu do slotu żądania do `/api/agent/v1/actions` z konta Free | kroki „Specyfikacja zachowania slotu i testy kontraktowe slotu” i „nexus-contract check-extensions” oraz krok „Rejestr klientów i serwerów zasobów w bazie” planu `tozsamosc` | 3 |
| `r04.K05` | Strażnik wyjścia HTTP (warstwa 5) dla `httpx` i `undici`/`fetch` | wywołanie trasy `/api/agent/v1/…` z serwera aplikacji wzorcowej przy `DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD=fail` — wyjątek i licznik naruszeń = 1; przy `warn` — wpis w dzienniku i licznik | krok „Schemat deklaracji `premium-extensions.schema.json`” | 2 |
| `r04.K06` | `nexus-contract validate-manifest`, `build-registry` (budowa główna) i `--catalog` (cennik i lejek `docs/adr/0014-pricing-and-funnel.md`) | scalenie 11 deklaracji wzorcowych: duplikat `id` — kod 1; `active` bez rejestracji dostawcy — kod 1; rejestracja z nieistniejącym `extension_id` — kod 1; `funnel` spoza rejestru zdarzeń — kod 1; wynik zgodny ze schematem `registry/extensions.json` | krok „Schemat deklaracji `premium-extensions.schema.json`”, krok „Budowa główna” planu `platforma` i krok „Punkty styku i odpowiedzi 402” (rozstrzygnięcie „Cennik i lejek”) | 1,5 |
| `r04.K07` | Zestaw zgodności `conformance/service` szkieletu usługi (rozdział „Składniki kontraktu”, obowiązki 4 i 7) w Pythonie i TypeScripcie | zestaw zielony na usłudze wzorcowej FastAPI i NestJS; trasa spoza `/health/live`, `/health/ready` — 404; `/metrics` na porcie `+0` — 404; trasa wewnętrzna bez klienta z listy `x-nexus-clients` — 403 | kroki „events-python” i „events-ts”, krok „`doctor/`” planu `platforma` i krok „Pakiety klienckie `nexus-identity-client` (Python) i `@nexus/identity-client` (TS)” planu `tozsamosc` | 3 |
| `r04.K08` | Wpięcie kontraktu w szablon repozytorium: kroki kontroli jakości (`check-events`, `check-extensions`, `conformance/*`, zadanie `free-no-ai`), plik `extensions/premium.json`, katalog `meta/` w artefakcie | nowe repozytorium z szablonu przechodzi kontrolę jakości bez zmian; usunięcie `extensions/premium.json` — kontrola jakości czerwona | kroki od „nexus-contract check-extensions” do „Zestaw zgodności `conformance/service` szkieletu usługi”, krok „Szkielet repozytorium” planu `platforma` i krok „Przypadki Free bez AI dla scenariusza E2E przedsionka ekosystemu” planu `platnosci` | 1,5 |
| `r04.K09` | Potok pakietów kontraktu i szyny: wspólna wersja, publikacja npm i kół, test zgodności wstecznej schematów, kontrola wersji głównej w budowie głównej; wydanie 1.0.0 | `npm view @nexus/events@1.0.0 --registry=http://<adres rejestru npm>/` i `npm view @nexus/app-contract@1.0.0 …` zwracają wersję; `uv pip install --index-url http://<adres prywatnego indeksu pakietów>/simple nexus-events==1.0.0` w czystym środowisku kod 0; zmiana nazwy typu bez wersji głównej — kontrola jakości czerwona; dwa składniki z różną wersją główną w `components.lock.json` — `ekosystem sprawdz` kod 1 | kroki „Schematy”, „Usunięcie” i „Eksport” oraz kroki „Wspólna kontrola jakości”, „Artefakt i rejestr” i „Budowa główna” planu `platforma` | 2 |
| | **Razem kontrakt** | | | **18** |

Nakład po stronie aplikacji (wpięcie slotu, deklaracja, trasa lejka, testy) jest w krokach planów aplikacji Free. Implementacja komponentów slotu jest w kroku „@nexus/design-shell” planu `design` i nie jest tu liczona.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
