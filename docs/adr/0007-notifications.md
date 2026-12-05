<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/0007-notifications.md -->
<!-- Responsibility:   Documents 0007-notifications.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Powiadomienia w ekosystemie Nexus

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Temat | Powiadomienia; warstwa: Nexus Home i aplikacje Free |
| Zakres | centrum powiadomień w Nexus Home; kanały: w aplikacji, Web Push, FCM (Android), APNs (iOS, macOS), e-mail; jeden proces `notifier` z dzierżawą; źródła: poczta (zdarzenia Stalwarta), kalendarz, czat, zakończone prace Agenta Nexus, płatności oraz pozostałe aplikacje; preferencje użytkownika na kanał i aplikację |
| Repozytorium wykonawcze | `nexus-home` (składnik `home`, kod `home`) — moduł `home_api.notifications` i proces `notifier`; bez nowego repozytorium |
| Podstawa | `docs/architecture/product-vision.md`; `docs/architecture/overview.md`, rozdział „Rozstrzygnięcia wiążące (2026-10-04)” (rozstrzygnięcia wiążące 2026-10-04) oraz rozdziały „Nexus Home jako fundament”, „Wspólne usługi platformy i topologia”, „Kontrakty wspólne”, „Integracje między aplikacjami („naczynia połączone”)” i załączniki od „Uwierzytelnianie między usługami” do „Katalog zdarzeń fundamentu” (koperta, `event_outbox`, `processed_events`, zakresy, katalog zdarzeń fundamentu); `docs/architecture/ecosystem-structure.md`, rozdziały „Usługi wspólne widziane przez użytkownika”, „Naczynia połączone — przepływy między aplikacjami” (przepływ „wszystkie → powiadomienia”) i „Stan ujednolicenia plików” (pozycja „trasy centrum powiadomień”); `docs/adr/0004-shared-data-and-sync.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)” (rejestr zdarzeń); pliki `architektura-<id>.md` 10 aplikacji Free i 9 usług Premium (rejestry zdarzeń) |
| Stan kodu (odczyt) | Nexus AI `main` `1166b63a`; biblioteki w wydaniu `aplikacja/wersje/20261002-170212-526c3a68/.venv`: `pywebpush` 2.5.0, `py_vapid` 1.9.4, `httpx` 0.28.1, `h2` 4.4.1, `pyjwt` 2.15.0, `cryptography` 50.0.1, `redis` 7.4.1, `sse_starlette` 3.4.11, `jinja2` |
| Data | 2026-10-04 |
| Hierarchia przy sprzeczności | `docs/architecture/product-vision.md` — rozstrzygnięcia wiążące (`docs/architecture/overview.md`, rozdział „Rozstrzygnięcia wiążące (2026-10-04)”) — `docs/architecture/overview.md` — ten dokument — `docs/architecture/home.md` |
| Nakład | **36 osobodni**, liczony raz jako temat przekrojowy (plan wykonawczy `overview` (poza repozytorium), rozdział „Tematy przekrojowe (liczone raz, poza sumami składników)”: „nie wliczone do 63 osd `home`”); kroki od „Schemat `notifications`” do „Obciążenie, kontrole `doctor`, runbook, wydanie” |

## Spis treści

1. Streszczenie decyzji
2. Stan wyjściowy (fakty z kodu)
3. Decyzje projektowe
4. Architektura
5. Katalog źródeł i rodzajów powiadomień
6. Kontrakt `notification-previews`
7. Model danych
8. API centrum powiadomień
9. Kanały dostarczania
10. Preferencje, ciche godziny, grupowanie, wycofanie
11. Bezpieczeństwo, RODO, limity
12. Obserwowalność i eksploatacja
13. Kroki wdrożenia
14. Wpływ na aplikacje i usługi
15. Migracja z obecnych mechanizmów
16. Ryzyka i blokady zewnętrzne
17. Niezgodności w innych plikach do poprawy
18. Sprawy do decyzji właściciela

---

## 1. Streszczenie decyzji

| Nr | Decyzja | Skutek |
|---|---|---|
| Decyzja 1 | Powiadomienia są modułem składnika `home` w repozytorium `nexus-home`, nie osobnym repozytorium | 25 repozytoriów bez zmian; centrum powiadomień jest częścią Nexus Home, jak wymaga zlecenie |
| D2 | Jedno wejście: zdarzenie na szynie Valkey Streams (`nexus:events:<id>`) z kopertą zdarzeń (`docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja”); aplikacje nie mają trasy „wyślij powiadomienie” | żadna aplikacja nie wysyła push ani e-maili do klienta samodzielnie |
| Decyzja 3 | Jeden proces `notifier` aktywny naraz: dwie instancje `@1`, `@2` z dzierżawą na blokadzie doradczej PostgreSQL | brak duplikatów, jeden stan cichych godzin i grupowania; przejęcie ≤ 20 s |
| Decyzja 4 | Zdarzenia nie niosą treści; tekst z treścią użytkownika (temat, nadawca, tytuł) `notifier` pobiera z `GET /api/<id>/v1/internal/notification-previews/{object_id}` aplikacji Free tokenem `nexus-home-service` | zgodność z zakazem treści w zdarzeniach; przy braku odpowiedzi w 1 s — tekst bez podglądu |
| Decyzja 5 | `notifier` nie woła żadnego API warstwy 3 (reguła „Free bez AI”); zdarzenia Premium dostają tekst wyłącznie z szablonu i pól `data` | Nexus Home zostaje w warstwie 1 bez dostępu sieciowego do portów 9370–9459 |
| Decyzja 6 | Web Push wyłącznie z pochodzenia Nexus Home (`home.danaco-nexus.pl`, jeden service worker); kliknięcie otwiera adres aplikacji docelowej z rejestru | jedna subskrypcja na przeglądarkę zamiast jednej na poddomenę |
| Decyzja 7 | FCM i APNs bez treści w ładunku: wiadomość danych z `notification_id`, aplikacja natywna pobiera tekst z API Home | serwery Google i Apple nie widzą treści |
| Decyzja 8 | Kanał e-mail przez Stalwart (Submission 587, konto `noreply@danaco-nexus.pl`) z kolejką i szablonami Jinja2 przeniesionymi z Nexus AI (`portal/korespondencja.py`, `szablony_poczty/`) | `nexus-billing`, `nexus-identity` i `nexus-workspace` nie wysyłają wiadomości do klientów (wyjątek: decyzja „Wiadomości z jednorazowym tokenem zostają w `nexus-identity`”) |
| Decyzja 9 | Wiadomości z jednorazowym tokenem (potwierdzenie adresu, reset hasła) zostają w `nexus-identity` | tokeny nigdy nie trafiają na szynę |
| Decyzja 10 | Preferencje dwuwarstwowe: ogólne w `shared_preferences.notifications` (Nexus Home, już zaprojektowane), kanałowe w tabeli modułu; rodzaje bezpieczeństwa i płatności niewyłączalne w kanałach „w aplikacji” i e-mail | jeden ekran preferencji, jedno źródło |
| Decyzja 11 | Prefiks tras `/api/home/v1/notifications/*` (rozstrzygnięcie wiążące „Prefiks tras”) | trasa `/api/notifications/v1/*` z opracowań roboczych i `docs/architecture/one.md` wycofana (pozycja „trasy centrum powiadomień” w `docs/architecture/ecosystem-structure.md`, rozdział „Stan ujednolicenia plików”) |

---

## 2. Stan wyjściowy (fakty z kodu)

| Element | Źródło (tylko odczyt) | Stan | Skutek dla tego rozwiązania |
|---|---|---|---|
| Web Push Nexus AI | `backend/nexus/push_service.py` (`RUN_FINISHED_CHANNEL = "nexus:run-finished"` w. 35, `GONE_STATUSES = frozenset({404, 410})` w. 37, `MAX_FAILURES = 5` w. 38, `endpoint_hash()` w. 49, `ensure_vapid_key()` w. 54, `pywebpush_sender()` w. 86, `send_to_owner()` w. 121, `run_finished_message()` w. 163, `listen_run_finished()` w. 192) | powiadamia tylko o zakończonych przebiegach agenta; klucz VAPID w pliku `settings.vapid_file` (0600) | wzorzec kanału Web Push i obsługi wygasłych subskrypcji przechodzi do `channels/webpush.py`; nasłuch pub/sub wygasa |
| Trasy push | `backend/nexus/api/modules/push.py`: `GET /api/push/klucz`, `POST /api/push/subskrypcje`, `POST /api/push/wypisz`, `POST /api/push/test`; nasłuch startuje w `lifespan` (w. 36) | nasłuch w **każdym** procesie API | przy kilku procesach — powielone powiadomienia; uzasadnienie decyzji „Jeden proces `notifier` aktywny naraz” |
| Model | `backend/nexus/models/push.py`: `push_subscriptions` (`id`, `endpoint_hash` unikalny, `owner_id`, `endpoint`, `p256dh`, `auth`, `name`, `user_agent`, `created_at`, `last_sent_at`, `failures`) | — | migracja wierszy do `notification_devices` (rozdział „Migracja z obecnych mechanizmów”) |
| Klient | `frontend/src/shell/push.ts`, `frontend/public/share-target.js` (obsługa `push` i `notificationclick` w service workerze) | — | wzorzec dla service workera Nexus Home |
| E-maile Nexus AI | `portal/kolejka_poczty.py` (kolejka `poczta_kolejka`, klucz jednoznaczności, ponawianie `_przerwa()`, `_odzyskaj_zawieszone()`), `portal/korespondencja.py` (Jinja2, `StrictUndefined`, `sprawdz_zmienne()`, `zbuduj()`), `portal/szablony_poczty/` (27 par `.html`/`.txt` + `wiadomosci.json`), `platnosci/powiadomienia.py` (dane wiadomości o płatnościach) | e-maile o płatnościach, grupie, logowaniu i koncie zamknięte w monolicie | kanał e-mail `notifier` przejmuje kolejkę, szablony i walidację zmiennych |
| Nexus Mail | `packages/jmap-client/src/web-push.ts` (`WebPushApi`, JMAP `PushSubscription/set`), `apps/web/public/sw.js` (treść „Masz nową pocztę.”), `apps/web/src/client/notifications.ts` | drugi, niezależny kanał push z innym kluczem VAPID | wygaszany (`docs/architecture/mail.md`, decyzja „Push w tle przez `notifier`”) |
| Nexus One | łatka 0013 wyłącza GCM (decyzja architektoniczna Nexus One o wyłączeniu Push API Chromium), decyzja architektoniczna zakazuje połączeń z usługami Google (`docs/architecture/one.md`, rozdziały „Cel i miejsce w ekosystemie” i „Przeglądarka jako klient aplikacji Free”) | Push API w przeglądarce Nexus One nie działa | Nexus One dostaje powiadomienia strumieniem SSE z Home (rozdział „W aplikacji (A)”) |
| Android | `nexus-ai/android` (Capacitor 8) bez wtyczki push i Firebase | brak powiadomień natywnych | FCM budowany od nowa w powłoce `nexus-mobile` (rozstrzygnięcie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”, krok „`nexus-mobile`” z pushem Android) |
| Valkey | `deploy/valkey/valkey.conf.szablon` (`save ""`, `appendonly no`); audyt 06: brak ACL, trzy restarty w trzy dni | pub/sub gubi wiadomości | zdarzenia przez trwałą szynę `danaco-nexus-valkey-events` (AOF); dzierżawa w PostgreSQL, nie w Valkey |

---

## 3. Decyzje projektowe

### 3.1 Umiejscowienie (decyzja „Powiadomienia są modułem składnika `home`”)

| Wariant | Ocena | Powód |
|---|---|---|
| Moduł w `nexus-chat` | odrzucony | powiadomienia poczty, kalendarza i płatności zależałyby od wydań i awarii czatu |
| Osobne repozytorium `nexus-notifications` | odrzucony | 27. składnik spoza listy 26 składników (`docs/architecture/overview.md`, rozdział „Identyfikatory składników”); osobny potok bez zysku — `nexus-home` i tak składa ekosystem |
| **Moduł w `nexus-home`** | **wybrany** | zlecenie umieszcza centrum powiadomień w Nexus Home; preferencje ogólne już leżą w `shared_preferences` Home; porty `notifier` 9202/9203 są w bloku `home` (`docs/architecture/overview.md`, rozdział „Porty produkcji (blok `9200 + 10·n`)”) |

### 3.2 Jedna instancja aktywna (decyzja „Jeden proces `notifier` aktywny naraz”)

| Wariant | Ocena |
|---|---|
| Wiele konsumentów w grupie `home.notifier` | odrzucony: grupowanie w oknie 60 s, ciche godziny i wstrzymane dostawy wymagają jednego stanu czasowego; przy rozproszeniu dwa procesy wysłałyby dwa powiadomienia dla jednej grupy |
| Dzierżawa w Valkey (`SET NX PX`) | odrzucony: Valkey bywał restartowany (audyt 06), a utrata klucza daje dwie aktywne instancje |
| **Blokada doradcza PostgreSQL** `pg_try_advisory_lock(hashtext('home.notifier'))` na stałym połączeniu sesji | **wybrany**: blokada znika razem z połączeniem procesu; zapis wyniku i dzierżawa w tej samej bazie `nexus_home` |

Wydajność jednej instancji: 1000 zdarzeń/s w teście kroku „Obciążenie, kontrole `doctor`, runbook, wydanie” (wysyłka kanałów w puli asyncio do 50 równoległych żądań). Ruch ekosystemu przy obecnej skali jest o rzędy wielkości mniejszy.

### 3.3 Treść i podgląd (decyzje „Zdarzenia nie niosą treści” i „`notifier` nie woła żadnego API warstwy 3”)

| Wariant | Ocena |
|---|---|
| Treść w zdarzeniu (`title`, `subject`) | odrzucony: zakaz `forbidden-fields.json` (`docs/architecture/overview.md`, rozdział „Zdarzenia”); treść trafiałaby do strumieni z retencją 7 dni |
| **Podgląd na żądanie z trasy wewnętrznej aplikacji Free** | **wybrany**: aplikacja sprawdza dostęp w chwili wysyłki (obiekt usunięty albo cudzy — 404, powiadomienie bez treści) |
| Podgląd z usług Premium | odrzucony: wywołanie warstwy 3 przez Nexus Home łamie regułę „Free bez AI” (`docs/architecture/overview.md`, rozdział „Reguła „Free bez AI””, poziom „Sieć i system”) |

### 3.4 Web Push z jednego pochodzenia (decyzja „Web Push wyłącznie z pochodzenia Nexus Home”)

Przy wariancie poddomen (rekomendacja, decyzja właściciela „Adresy aplikacji: poddomeny czy ścieżki”) każda poddomena ma własny zakres service workera. Rejestracja subskrypcji w każdej aplikacji dałaby do 11 subskrypcji na przeglądarkę i 11 powiadomień o tym samym zdarzeniu. Subskrypcję rejestruje wyłącznie Nexus Home; `notificationclick` otwiera `url` aplikacji docelowej (`clients.openWindow` przyjmuje adres innego pochodzenia). W wariancie ścieżek (jedno pochodzenie) rozwiązanie działa bez zmian.

### 3.5 Kanał natywny bez treści (decyzja „FCM i APNs bez treści w ładunku”)

| Wariant | Ocena |
|---|---|
| Powiadomienie z tekstem w ładunku FCM/APNs | odrzucony: treść użytkownika u dostawców spoza Unii; brak możliwości wycofania treści |
| **Wiadomość danych + pobranie tekstu z Home** | **wybrany**: Android — obsługa wiadomości danych w powłoce `nexus-mobile`; iOS — `mutable-content: 1` i rozszerzenie usługi powiadomień, tekst zastępczy „Nowe powiadomienie” przy braku sieci |

---

## 4. Architektura

### 4.1 Przepływ

```mermaid
flowchart LR
  subgraph zrodla["Źródła (event_outbox → XADD)"]
    mail["nexus-mail"]; cal["nexus-calendar"]; chat["nexus-chat"]; inne["cloud, photos, one, contacts, password, wallet"]
    idn["nexus-identity"]; bil["nexus-billing"]; prem["usługi Premium: agent, agents, memory, studio, video, audio, ai, workspace, builder"]
  end
  szyna[("danaco-nexus-valkey-events<br/>nexus:events:&lt;id&gt; (AOF)")]
  zrodla --> szyna
  szyna -->|XREADGROUP home.notifier| n1["notifier@1 (dzierżawa)"]
  n2["notifier@2 (czeka)"] -.->|przejęcie, XAUTOCLAIM| szyna
  n1 -->|GET …/internal/notification-previews| free["API aplikacji Free (port wewnętrzny)"]
  n1 -->|GET /api/identity/v1/internal/accounts/{sub}| idn
  n1 --> db[("nexus_home, schemat notifications")]
  n1 -->|PUBLISH home:notifications:{sub}| v2[("danaco-nexus-valkey")]
  v2 --> api["home-api: /api/home/v1/notifications/stream (SSE)"]
  api --> powloka["powłoka @nexus/design-shell, Nexus One"]
  n1 --> wp["Web Push (RFC 8030/8291/8292)"]
  n1 --> fcm["FCM HTTP v1"]
  n1 --> apns["APNs HTTP/2"]
  n1 --> smtp["Stalwart Submission 587 (noreply@)"]
```

### 4.2 Przetwarzanie zdarzenia (jedna transakcja)

| Krok | Działanie | Wynik przy błędzie |
|---|---|---|
| 1 | `XREADGROUP GROUP home.notifier notifier-<host>-<pid> BLOCK 5000 COUNT 100` na strumieniach z katalogu (rozdział „Katalog źródeł i rodzajów powiadomień”) | ponowienie pętli |
| 2 | walidacja koperty (schemat `nexus-platform/contracts/zdarzenia/<type>.v<n>.json`); `processed_events (group_name='home.notifier', event_id=<id koperty>)` | koperta niezgodna — strumień martwych `nexus:events:dead:home.notifier`, `XACK` |
| 3 | wiersz katalogu `catalog.json` dla `type` (+ warunek na `data`), wyznaczenie odbiorców (`subject` albo pole `data`, rozdział „Katalog źródeł i rodzajów powiadomień”) | brak wiersza — `XACK` bez skutku, licznik `nexus_home_notifier_unrouted_events_total` |
| 4 | stan konta odbiorcy: konto w `deleting` lub nieznane — pominięcie | — |
| 5 | preferencje (rozdział „Preferencje, ciche godziny, grupowanie, wycofanie”) i ciche godziny — lista kanałów i stan dostaw (`queued` albo `held`) | — |
| 6 | podgląd treści, jeżeli wiersz katalogu ma `preview = true` i `preview_mode` konta ≠ `none` (limit 1 s) | timeout, 404, 5xx — tekst z szablonu bez treści |
| 7 | grupowanie (`group_key`, okno 60 s) albo nowy wiersz `notifications`; wiersze `notification_deliveries` | — |
| 8 | `COMMIT`, potem `XACK` | błąd zapisu — bez `XACK`, wpis wraca (`XAUTOCLAIM` po 60 s); po 10 dostarczeniach — strumień martwych |
| 9 | wysyłka dostaw w puli (osobna pętla `dispatch` czytająca `notification_deliveries` `WHERE state='queued' AND next_attempt_at <= now()` z `FOR UPDATE SKIP LOCKED`) | ponawianie według rozdziału „Ponawianie i wygasanie” |

Wycofania (rozdział „Wycofanie”) przechodzą tą samą ścieżką: zamiast nowego powiadomienia ustawiają `read_at` i dokładają dostawy „ciche” zamykające powiadomienie na urządzeniach.

### 4.3 Moduły w `nexus-home`

| Ścieżka | Zawartość |
|---|---|
| `apps/home-api/home_api/notifications/models.py` | modele SQLAlchemy schematu `notifications` (rozdział „Model danych”) |
| `…/notifications/routes.py` | trasy `/api/home/v1/notifications/*` (rozdział „API centrum powiadomień”) |
| `…/notifications/catalog.py` | ładowanie i walidacja `contracts/notifications/catalog.json` |
| `…/notifications/rules.py` | odbiorcy, preferencje, ciche godziny, grupowanie, wycofanie |
| `…/notifications/previews.py` | klient `notification-previews` (token `nexus-home-service`, limit 1 s) |
| `…/notifications/channels/{inapp,webpush,fcm,apns,email}.py` | adaptery kanałów |
| `…/notifications/email/` | `korespondencja.py`, `formaty_poczty.py` przeniesione z Nexus AI; `szablony/` (`.html`, `.txt`, `wiadomosci.json`) |
| `…/notifications/dispatcher.py` | proces `notifier`: `python -m home_api.notifications.dispatcher --instancja 1` |
| `…/notifications/lease.py` | dzierżawa (blokada doradcza) |
| `apps/home-api/migrations/` | migracje Alembic schematu `notifications` |
| `apps/web/src/features/notifications/` | centrum: lista, filtry, preferencje (macierz), urządzenia, ustawienia |
| `apps/web/src/sw/notifications.ts` | obsługa `push` i `notificationclick` w service workerze Nexus Home |
| `contracts/notifications/` | `openapi` (część `openapi/openapi.json`), `catalog.json`, `catalog.schema.json`, `notification-preview.schema.json`, `fixtures/<type>.json`, `tests/preview-contract.test.py` (zestaw zgodności dla aplikacji) |

### 4.4 Procesy, porty, konta

| Element | Produkcja | Przedsionek ekosystemu (`test`) | Przedsionek składnika (`przedsionek`) |
|---|---|---|---|
| Jednostki | `home-notifier@1`, `@2` (szablon `danaco-nexus-home-notifier@.service`) | `danaco-nexus-home-notifier-test@1`, `@2` | `danaco-nexus-home-notifier-przedsionek@1` (jedna instancja) |
| Port (`/health/live`, `/health/ready`, `/metrics`; tylko `127.0.0.1`, poza Caddy) | `@1` 9202, `@2` 9203 | dwa porty z puli 9460–9499 (przydział w `nexus-platform/uslugi/skladniki.json`) | jeden port z puli 9460–9499 |
| API centrum powiadomień | w procesie `danaco-nexus-home` (9200, wewnętrzny 9201) | 9207 / 9208 | 9205 / 9206 |
| Konto systemowe | `nexus-home` (1100) | `nexus-home-test` | `nexus-home-przedsionek` |
| Baza | `nexus_home` (5436), schemat `notifications`, rola `nexus_home_app` | `nexus_home_test` (5434) | `nexus_home_przedsionek` (5434) |
| Valkey szyny | użytkownik `nexus_home` na `danaco-nexus-valkey-events`: `+xreadgroup +xack +xautoclaim +xpending +xinfo +xgroup\|createconsumer` na strumieniach z katalogu, `+xadd` tylko `nexus:events:home` i `nexus:events:dead:home.notifier` | `nexus_home_test` | `nexus_home_przedsionek` |
| Valkey ulotny | użytkownik `nexus_home` na `danaco-nexus-valkey`, kanały `home:notifications:*` | `test:home:notifications:*` | `przedsionek:home:notifications:*` |
| Klient usługi | `nexus-home-service` (`private_key_jwt`; zakresy `nexus.<id>.internal` dla podglądów i `nexus.identity.internal` dla adresu kontaktowego) | zestaw przedsionka | zestaw przedsionka |
| Kolejność startu | PostgreSQL — Valkey szyny — Valkey ulotny — `danaco-nexus-home` — `notifier@1`, `@2` | jak wyżej | jak wyżej |

Jedna instancja procesu ma jeden port, dlatego `/health/*` i `/metrics` są na tym samym porcie `127.0.0.1` (proces nie ma API publicznego). `/health/ready?rodzaj=ciezka` zwraca `ok` także dla instancji czekającej na dzierżawę; pole `kontrole` zawiera `dzierzawa: aktywna|oczekuje`.

---

## 5. Katalog źródeł i rodzajów powiadomień

Plik `contracts/notifications/catalog.json` jest jedynym miejscem przypisania zdarzenia do powiadomienia. Wiersz: `type` (+ warunek na `data`), `recipient` (pole koperty lub `data`), `kind` = `<id aplikacji>.<rodzaj>`, `app` (ikona i filtr w centrum), `priority` (`low`, `normal`, `high`, `urgent`), kanały domyślne (A — w aplikacji, P — push: Web Push/FCM/APNs/SSE Nexus One, E — e-mail; **pogrubione** — niewyłączalne), `group_key`, `url` (ścieżka względem `url` aplikacji z `registry/apps.json`), `preview` (czy pobierać podgląd), `template` (szablon tekstu i e-maila), `expires_after`.

Nazwy zdarzeń i pola pochodzą z rejestrów właścicieli (`architektura-<id>.md`, załącznik „Kontrakt wspólny”, `docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu”). Zapis `{object_id}` = `data.object_id` (identyfikator obiektu zdarzenia).

### 5.1 Nexus Mail (`nexus:events:mail`, krok „Zdarzenia i trasy dla innych składników” planu `mail`)

| Zdarzenie | Odbiorca | Rodzaj | Priorytet | Kanały | `group_key` | `url` | Podgląd |
|---|---|---|---|---|---|---|---|
| `mail.message.received` (`mailbox_role = inbox`) | `subject` | `mail.new_message` | normal | A, P (nigdy E) | `mail:inbox` | `/thread/{thread_id}` | tak (nadawca, temat, pierwszy wiersz) |
| `mail.message.updated` (`seen = true`) | `subject` | wycofanie `mail.new_message` dla `{object_id}` | — | — | `mail:inbox` | — | — |
| `mail.mailbox.suspended` | `subject` | `mail.mailbox_suspended` | high | **A**, P, **E** (adres kontaktowy) | `mail:mailbox` | `/settings/mailbox` | nie |
| `mail.mailbox.resumed` | `subject` | `mail.mailbox_resumed` (wycofuje `suspended`) | normal | A, P | `mail:mailbox` | `/settings/mailbox` | nie |
| `mail.mailbox.deletion_scheduled` | `subject` | `mail.mailbox_deletion_scheduled` | urgent | **A**, P, **E** (adres kontaktowy) | `mail:mailbox` | `/settings/mailbox` | nie |
| `mail.delivery.failed` | `subject` | `mail.delivery_failed` | normal | A | `mail:delivery` | `/sent` | nie |
| `mail.sending.throttled` | `subject` | `mail.sending_throttled` | high | A, P | `mail:sending` | `/settings/limits` | nie |
| `mail.quota.exceeded` | `subject` | `mail.quota_exceeded` | urgent | **A**, P, **E** (adres kontaktowy) | `storage:quota` | `{home}/billing` | nie |

Zasada pętli: zdarzenie poczty nigdy nie generuje e-maila na tę samą skrzynkę. E-maile o stanie skrzynki idą na adres kontaktowy konta z `nexus-identity`; gdy adres kontaktowy jest tą skrzynką — tylko A i P.

### 5.2 Nexus Calendar i Nexus Contacts (kroki „Proces worker” planu `calendar` i „Zdarzenia `contacts.*`” planu `contacts`)

| Zdarzenie | Odbiorca | Rodzaj | Priorytet | Kanały | `group_key` | `url` | Podgląd |
|---|---|---|---|---|---|---|---|
| `calendar.event.reminder_due` | `subject` | `calendar.event_reminder` | high (`urgent`, gdy `important = true` — omija ciche godziny) | A, P (E wyłączony domyślnie) | `calendar:{object_id}:{occurrence_start}` | `/event/{object_id}` | tak (tytuł, `starts_at`) |
| `calendar.task.due` | `subject` | `calendar.task_due` | normal | A, P | `calendar:tasks` | `/tasks/{object_id}` | tak |
| `calendar.invitation.received` | `subject` | `calendar.invitation` | normal | A, P | `calendar:invitations` | `/invitations/{event_id}` | tak (tytuł, organizator) |
| `calendar.invitation.replied` | `subject` (organizator) | `calendar.invitation_reply` | low | A | `calendar:replies:{object_id}` | `/event/{object_id}` | tak |
| `calendar.calendar.shared` | `data.grantee_user_id` | `calendar.calendar_shared` | normal | A, P | `calendar:shares` | `/calendars/{object_id}` | tak (nazwa kalendarza) |
| `calendar.import.completed` | `subject` | `calendar.import_completed` | low | A | `calendar:import:{object_id}` | `/import/{object_id}` | nie (`accepted`, `rejected` z `data`) |
| `contacts.import.completed` | `subject` | `contacts.import_completed` | low | A | `contacts:import:{object_id}` | `/import/{object_id}` | nie |
| `contacts.duplicates.detected` | `subject` | `contacts.duplicates` | low | A | `contacts:duplicates` | `/duplicates` | nie; najwyżej raz na dobę (`dedupe_key` z datą) |

Alarmy e-mail Stalwarta (`calendarAlarmsSend`) są wyłączone w planie Stalwarta (`docs/architecture/calendar.md`, decyzja „Przypomnienia dostarcza `notifier`”) — jedno źródło przypomnień.

### 5.3 Nexus Chat (krok „Zdarzenia, rejestr, dokumenty dla Search i podglądy powiadomień” planu `chat`)

| Zdarzenie | Odbiorca | Rodzaj | Priorytet | Kanały | `group_key` | `url` | Podgląd |
|---|---|---|---|---|---|---|---|
| `chat.message.created` | każdy z `data.recipient_ids` | `chat.new_message`; `chat.mention` dla `data.mention_ids`; `chat.request` gdy `data.is_request` | normal (high dla wzmianki) | A, P | `chat:{conversation_id}` | `/c/{conversation_id}` | tak (nazwa rozmowy lub nadawcy, skrót; `recipient_active`) |
| `chat.request.created` | `subject` | `chat.request` | normal | A, P | `chat:requests` | `/requests` | tak |
| `chat.member.added` | `subject` | `chat.added_to_group` | normal | A | `chat:{conversation_id}` | `/c/{conversation_id}` | tak |
| `chat.conversation.read` | `subject` | wycofanie grupy `chat:{conversation_id}` | — | — | — | — | — |
| `chat.message.deleted` | członkowie z nieprzeczytanym powiadomieniem | wycofanie powiadomienia o `{object_id}` | — | — | — | — | — |

Czat filtruje odbiorców (`notify_level`, `muted_until`, blokady) przed publikacją; `notifier` nie zna ustawień rozmów.

### 5.4 Nexus Cloud, Photos, One, Password, Wallet

| Zdarzenie | Odbiorca | Rodzaj | Priorytet | Kanały | `group_key` | `url` | Podgląd |
|---|---|---|---|---|---|---|---|
| `cloud.file.quarantined` | `subject` | `cloud.file_quarantined` | high | A, P, E | `cloud:quarantine` | `/` | nie (tekst bez nazwy pliku) |
| `cloud.share.created` (`share_type = user`) | `data.recipient_user_id` | `cloud.shared_with_you` | normal | A, P | `cloud:shares` | `/shared` | tak (nazwa udostępniającego, nazwa pliku) |
| `photos.upload.completed` | `subject` | `photos.upload_completed` | low | A | `photos:upload:{device_id}` | `/` | nie (`count`, `bytes`) |
| `one.device.registered` | `subject` | `one.device_added` | normal | A | `one:devices` | `{home}/devices` | nie |
| `one.device.removed` | `subject` | `one.device_removed` | normal | A | `one:devices` | `{home}/devices` | nie |
| `one.sync.reset` | `subject` | `one.sync_reset` | high | **A**, P, **E** | `security:sync` | `/sync` | nie |
| `password.vault.passphrase_set` | `subject` | `password.passphrase_set` | normal | A, E | `security:vault` | `/settings` | nie |
| `password.vault.passphrase_changed` | `subject` | `password.passphrase_changed` | urgent | **A**, P, **E** | `security:vault` | `/settings` | nie |
| `password.recovery.envelope_created` | `subject` | `password.recovery_created` | high | **A**, **E** | `security:recovery` | `/settings/recovery` | nie |
| `password.recovery.envelope_used` | `subject` | `password.recovery_used` | urgent | **A**, P, **E** | `security:recovery` | `/settings/recovery` | nie |
| `password.recovery.envelope_invalidated` | `subject` | `password.recovery_invalidated` | high | A, E | `security:recovery` | `/settings/recovery` | nie |
| `password.import.completed` | `subject` | `password.import_completed` | low | A | `password:import` | `/` | nie |
| `password.export.completed` | `subject` | `password.vault_exported` | urgent | **A**, P, **E** | `security:vault` | `/settings` | nie |
| `password.checkup.completed` (`breached > 0`) | `subject` | `password.breach_found` | high | A, P | `password:checkup` | `/checkup` | nie |
| `wallet.pass.event_upcoming` | `subject` | `wallet.pass_event_upcoming` | high | A, P | `wallet:pass:{object_id}` | `/passes/{object_id}` | tak (tytuł przepustki, czas) |
| `wallet.pass.expiring` | `subject` | `wallet.pass_expiring` | normal | A, P | `wallet:pass:{object_id}` | `/passes/{object_id}` | tak |

Udostępnianie zdjęć innym kontom nie istnieje w Free 1.0 (Photos udostępnia linkami, `docs/architecture/photos.md`, rozdział „Zdarzenia”) — `photos.share.*` nie daje powiadomień.

### 5.5 Tożsamość, płatności, Nexus Home (`identity.*`, `billing.*`, `home.*` — `docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu”)

| Zdarzenie | Odbiorca | Rodzaj | Priorytet | Kanały | `group_key` | `url` | Szablon e-mail (z Nexus AI) |
|---|---|---|---|---|---|---|---|
| `identity.session.created` (urządzenie nowe dla konta) | `subject` | `home.new_login` | urgent | **A**, P, **E** | `security:sessions` | `{home}/devices` | `nowe-logowanie` |
| `identity.device.registered` | `subject` | `home.new_device` | high | **A**, P | `security:devices` | `{home}/devices` | — |
| `identity.credentials.changed` | `subject` | `home.credentials_changed` | urgent | **A**, **E** | `security:credentials` | `{home}/security` | `haslo-zmienione` (dla `kind = password`), szablon ogólny dla pozostałych |
| `identity.account.email_changed` | `subject` | `home.email_changed` | urgent | **A**, **E** (nowy adres) | `security:credentials` | `{home}/security` | nowy szablon `adres-zmieniony` |
| `identity.account.export_ready` | `subject` | `home.export_ready` | high | A, E | `home:export` | `{home}/account` | nowy szablon `eksport-gotowy` |
| `identity.account.deleted` | `subject` | — (tylko e-mail, poza centrum) | urgent | **E** | — | — | `konto-usuniete` (adres pobrany przed usunięciem danych modułu, rozdział „Usunięcie konta i eksport”) |
| `billing.payment.failed` (`action_required = false`) | `subject` | `wallet.payment_failed` | urgent | **A**, P, **E** | `billing:payment:{invoice_id}` | `{wallet}/invoices/{invoice_id}` | `platnosc-nieudana` |
| `billing.payment.failed` (`action_required = true`) | `subject` | `wallet.payment_action_required` | urgent | **A**, P, **E** | `billing:payment:{invoice_id}` | `{wallet}/invoices/{invoice_id}` | `platnosc-wymaga-potwierdzenia` |
| `billing.invoice.paid` | `subject` | `wallet.invoice_paid` | normal | A, E | `billing:invoice` | `{wallet}/invoices/{invoice_id}` | `platnosc-przyjeta` |
| `billing.subscription.changed` | `subject` | `wallet.subscription_changed` (wariant szablonu z `status`, `status_before`, `cancel_at_period_end`) | normal | A, E | `billing:plan` | `{home}/billing` | `okres-probny-start`, `plan-aktywny`, `plan-zmieniony`, `plan-wznowiony`, `rezygnacja-przyjeta`, `plan-zakonczony` |
| `billing.renewal.upcoming` | `subject` | `wallet.renewal_upcoming` | normal | A, E | `billing:plan` | `{home}/billing` | `odnowienie-wkrotce` |
| `billing.credits.low` | `subject` | `wallet.credits_low` | normal | A, P, E | `billing:credits` | `{wallet}/plan` | `dostep-konczy-sie` |
| `billing.credits.exhausted` | `subject` | `wallet.credits_exhausted` | high | A, P, E | `billing:credits` | `{wallet}/plan` | `dostep-wyczerpany` |
| `billing.credits.topped_up` (`reason = top_up`) | `subject` | `wallet.credits_topped_up` | low | A, E | `billing:credits` | `{wallet}/plan` | `dostep-przedluzony` |
| `billing.usage.threshold_reached` (`threshold = 80`) | `subject` | `home.storage_warning` | normal | A, E | `storage:quota` | `{home}/billing` | nowy szablon `przestrzen-80` |
| `billing.usage.threshold_reached` (`threshold = 100`) | `subject` | `home.storage_full` | urgent | **A**, P, **E** | `storage:quota` | `{home}/billing` | nowy szablon `przestrzen-100` |

Rodzaje płatności mają prefiks `wallet` (ikona i filtr Nexus Wallet), bo Wallet jest widokiem finansów klienta; nadawcą zdarzeń jest `nexus-billing` (`docs/architecture/wallet.md`, rozdział „Powiadomienia”).

### 5.6 Usługi Premium (tylko kontrakt zdarzenia; `notifier` nie zależy od kodu warstwy 3)

Teksty wyłącznie z szablonu i pól `data`, bez podglądu (decyzja „`notifier` nie woła żadnego API warstwy 3”). Zdarzenie dla konta, które nie ma `nexus_plan = premium`, jest przetwarzane normalnie (na przykład przypomnienia o usunięciu danych po utracie Premium).

| Zdarzenie | Rodzaj | Priorytet | Kanały | `group_key` | `url` |
|---|---|---|---|---|---|
| `agent.run.completed` | `agent.run_completed` | normal | A, P | `agent:{conversation_id}` | `{agent}/c/{conversation_id}` |
| `agent.run.failed` | `agent.run_failed` | normal | A, P | `agent:{conversation_id}` | `{agent}/c/{conversation_id}` |
| `agent.task.completed`, `agent.task.failed` | `agent.task_finished` | normal | A, P | `agent:task:{task_id}` | `{agent}/tasks/{task_id}` |
| `agent.interaction.requested` | `agent.approval_requested` | high | A, P | `agent:interaction:{interaction_id}` | `{agent}/interactions/{interaction_id}` |
| `agent.interaction.resolved` | wycofanie `agent.approval_requested` | — | — | — | — |
| `agents.automation_run.failed`, `agents.automation.paused`, `agents.browser_task.confirmation_requested` | `agents.automation` | high | A, P | `agents:{object_id}` | `{agents}/automations/{object_id}` |
| `memory.grant.requested` | `memory.grant_requested` | high | A, P | `memory:grants` | `{memory}/grants` |
| `memory.export.completed`, `memory.export.failed` | `memory.export` | normal | A, E | `memory:export` | `{memory}/exports` |
| `memory.tenant.retained`, `memory.tenant.purge_scheduled` (`days_left` 30, 14, 1), `memory.tenant.purged` | `memory.retention` | high | **A**, **E** | `memory:retention` | `{home}/billing` |
| `studio.render.completed/failed`, `video.render.completed/failed`, `audio.speech.*`, `audio.transcript.*`, `audio.composition.*`, `audio.music.*`, `ai.job.completed/failed`, `ai.research.completed` | `<id>.job_finished` | normal | A, P | `<id>:{object_id}` | adres usługi z rejestru |
| `workspace.member.added`, `workspace.member.removed`, `workspace.team.owner_transferred`, `workspace.team.dissolved` | `workspace.membership` | normal | A, E | `workspace:{workspace_id}` | `{workspace}/w/{workspace_id}` |
| `workspace.invitation.sent` (gdy `data.invitee_sub` ≠ `null`) | `workspace.invitation` | normal | A, E | `workspace:invitations` | `{home}/organization/join?invitation={invitation_id}` |

Szablony `grupa-nowy-zalozyciel`, `grupa-opuszczona`, `zaproszenie-do-grupy` przechodzą do wierszy `workspace.*`. Przypomnienia o usunięciu danych Premium (dni 0, 60, 76, 89) wynikają ze zdarzeń usług (`memory.tenant.*` i odpowiedniki usług twórczych); `notifier` nie liczy terminów sam.

### 5.7 Szablony Nexus AI poza `notifier`

| Szablon | Miejsce docelowe | Powód |
|---|---|---|
| `potwierdzenie-adresu`, `reset-hasla` | `nexus-identity` (własna kolejka wysyłki) | jednorazowy token w treści (decyzja „Wiadomości z jednorazowym tokenem zostają w `nexus-identity`”) |
| `kontakt-potwierdzenie`, `kontakt-zespol` | moduł `support` w `nexus-platform` (rozstrzygnięcie „Wsparcie i eksploatacja”) | odpowiedź na formularz bez konta |
| `zmiana-dokumentow` | moduł `support` w `nexus-platform` (rozstrzygnięcie „Wsparcie i eksploatacja”), wysyłka zbiorcza z obowiązku prawnego | dotyczy wszystkich kont, poza preferencjami |
| `pierwsze-zadanie` | wygaszony; wdrożenie konta pokazuje panel Nexus Home (`onboarding_state`) | brak wiadomości marketingowych w kanale powiadomień |
| `strony-wycofanie` | wiersz katalogu po zdarzeniu `nexus-builder` o wycofaniu publikacji (nazwa do dopisania w `docs/architecture/builder.md`, rozdz. 17) | — |

Test pokrycia (krok „Pełny katalog źródeł”): każdy typ w rejestrze `nexus-platform/contracts/zdarzenia/` z konsumentem `home.notifier` ma wiersz w `catalog.json` i odwrotnie.

---

## 6. Kontrakt `notification-previews`

| Element | Wartość |
|---|---|
| Trasa | `GET /api/<id>/v1/internal/notification-previews/{object_id}?user_id=<sub>&kind=<kind>` na porcie wewnętrznym aplikacji (`9201 + 10·n`), poza Caddy |
| Token | `client_credentials` klienta `nexus-home-service`, `aud` = `nexus-<id>`, zakres `nexus.<id>.internal`; trasa ma `x-nexus-clients: [nexus-home-service]` (`docs/architecture/overview.md`, załącznik „Uwierzytelnianie między usługami”) |
| Autoryzacja | aplikacja sprawdza, czy `sub` ma dziś dostęp do obiektu; brak dostępu, obiekt usunięty albo w koszu — `404 nie-znaleziono` |
| Czas | p95 ≤ 300 ms; `notifier` czeka najwyżej 1 s |
| Pamięć | `Cache-Control: no-store`; `notifier` zapisuje `title`/`body` tylko przy `preview_mode = content`, przy `sender` tylko `actor.display_name` |
| Dostawcy w Free 1.0 | `mail`, `calendar`, `chat`, `cloud` (tylko `cloud.shared_with_you`), `wallet` |
| Błąd | `5xx`, przekroczenie czasu, niezgodność schematu — powiadomienie bez podglądu; licznik `nexus_home_notifier_preview_failures_total{app}` |

Schemat odpowiedzi `200` (`contracts/notifications/notification-preview.schema.json`):

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "danaco-nexus.pl/schematy/powiadomienia/notification-preview.schema.json",
  "type": "object",
  "additionalProperties": false,
  "required": ["object_id", "sub", "actor", "title", "generated_at"],
  "properties": {
    "object_id": { "type": "string", "minLength": 1, "maxLength": 256 },
    "sub": { "type": "string", "format": "uuid" },
    "actor": {
      "type": ["object", "null"],
      "additionalProperties": false,
      "required": ["display_name"],
      "properties": {
        "sub": { "type": ["string", "null"], "format": "uuid" },
        "display_name": { "type": "string", "maxLength": 80 }
      }
    },
    "title": { "type": "string", "maxLength": 120 },
    "body": { "type": ["string", "null"], "maxLength": 120 },
    "starts_at": { "type": ["string", "null"], "format": "date-time" },
    "recipient_active": { "type": "boolean" },
    "sensitive": { "type": "boolean" },
    "generated_at": { "type": "string", "format": "date-time" }
  }
}
```

Pola: `title` — temat wiadomości, nazwa rozmowy, tytuł wydarzenia, zadania lub przepustki; `body` — jeden wiersz tekstu bez znaczników; `recipient_active` — odbiorca ma otwarte połączenie z aplikacją (czat: `chat:presence:{sub}`), wtedy push jest pomijany; `sensitive` — treść nie trafia na ekran blokady (poczta OpenPGP/S/MIME, rozmowy szyfrowane). Limity liczone w znakach Unicode. Zestaw zgodności `contracts/notifications/tests/preview-contract.test.py` uruchamia kontrola jakości każdego dostawcy (schemat, limit 120, `404` dla cudzego `sub`, `401` bez tokenu, `403` dla klienta spoza listy).

---

## 7. Model danych

Baza `nexus_home`, schemat `notifications`; migracje Alembic w `apps/home-api/migrations/`. Preferencje ogólne zostają w `shared_preferences.notifications` (model Nexus Home, `docs/architecture/home.md`, rozdział „Synchronizacja ustawień”) i nie są tu powielane. `processed_events` i `event_outbox` są wspólne dla procesów Nexus Home (schemat `app`, `docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja”).

| Tabela | Klucz | Kolumny | Indeksy i ograniczenia |
|---|---|---|---|
| `notification_devices` | `id` uuid (UUIDv7) | `sub` uuid not null, `channel` (`webpush`, `fcm`, `apns`, `sse_one`), `endpoint_hash` char(64), `endpoint_enc` bytea (adres Web Push albo token FCM/APNs szyfrowany AES-GCM kluczem z `LoadCredential`), `p256dh`, `auth` (tylko `webpush`), `client_id` (na przykład `nexus-home-web`, `nexus-mobile-android`), `apns_topic`, `apns_environment` (`production`/`sandbox`), `label` varchar(100), `user_agent` varchar(300), `created_at`, `last_seen_at`, `last_success_at`, `failures` smallint, `disabled_at`, `disabled_reason` | `UNIQUE (endpoint_hash)`; `(sub) WHERE disabled_at IS NULL`; limit 20 aktywnych urządzeń na konto |
| `notification_settings` | `sub` | `preview_mode` (`none`, `sender`, `content`; domyślnie `sender`), `email_digest` (`off`, `daily`; domyślnie `off`), `paused_until` timestamptz, `version` bigint, `updated_at` | check na wartości wyliczeniowe |
| `notification_channel_preferences` | `(sub, app, kind, channel)` | `enabled` bool, `updated_at` | wiersz tylko, gdy różni się od katalogu; `kind = '*'` = cała aplikacja; zapis odrzucony dla rodzaju niewyłączalnego w danym kanale (`422 walidacja`) |
| `notifications` | `id` uuid (UUIDv7) | `sub`, `app`, `kind`, `priority`, `event_id` uuid, `dedupe_key` varchar(200), `group_key` varchar(200), `count` int, `title` varchar(120), `body` varchar(120) null, `actor_name` varchar(80) null, `url` varchar(512), `object_id` varchar(256), `created_at`, `updated_at`, `seen_at`, `read_at`, `archived_at`, `expires_at` | `UNIQUE (sub, dedupe_key)`; `(sub, created_at DESC)`; `(sub) WHERE read_at IS NULL AND archived_at IS NULL`; `(sub, group_key) WHERE read_at IS NULL` |
| `notification_deliveries` | `id` uuid | `notification_id`, `device_id` null, `channel` (`inapp`, `webpush`, `fcm`, `apns`, `email`), `kind_of_delivery` (`show`, `close`), `state` (`queued`, `held`, `sending`, `sent`, `failed`, `dropped`), `attempts`, `next_attempt_at`, `last_status` int, `last_error` varchar(200) bez treści, `sent_at` | `(state, next_attempt_at)`; `(notification_id)` |
| `notification_email_queue` | `delivery_id` | `to_address`, `template`, `variables` jsonb (czyszczone po wysyłce), `message_id`, `created_at` | — |

Tekst `title` bez podglądu pochodzi z szablonu (na przykład „Nowa wiadomość”, „Przypomnienie z kalendarza”). Retencja: `notifications` przeczytane 90 dni, nieprzeczytane 180 dni; `notification_deliveries` 30 dni; `notification_email_queue.variables` usuwane po wysyłce; urządzenia wyłączone usuwane po 30 dniach. Sprzątanie wykonuje pętla `notifier` co godzinę.

---

## 8. API centrum powiadomień

Prefiks `/api/home/v1/notifications`, port HTTP Nexus Home (9200), sesja BFF `__Host-nexus_home_session` albo token `aud = nexus-home` z zakresem `nexus.home` (klienci natywni). Błędy RFC 9457 (`docs/architecture/overview.md`, rozdział „Błędy (RFC 9457, `application/problem+json`)”), kursor `limit` ≤ 200, zmiany stanu z przeglądarki z `X-Nexus-Request: 1` i `Origin` z rejestru.

| Metoda | Trasa | Opis | Odpowiedź |
|---|---|---|---|
| GET | `/api/home/v1/notifications?cursor=&limit=&app=&unread=` | lista w centrum | `{items:[{id, app, kind, priority, title, body, actor_name, count, url, created_at, read_at}], next_cursor}` |
| GET | `/api/home/v1/notifications/{id}` | jedno powiadomienie; czyta je aplikacja natywna po wiadomości danych FCM/APNs | 200 / 404 (cudze) |
| GET | `/api/home/v1/notifications/unread-count?app=` | licznik | `{count, by_app:{…}}` |
| POST | `/api/home/v1/notifications/{id}/read` | przeczytane; zamyka powiadomienie na innych urządzeniach (dostawy `close`) | 204 |
| POST | `/api/home/v1/notifications/read-all` | treść `{app?, before?}` | 204 |
| DELETE | `/api/home/v1/notifications/{id}` | archiwizacja | 204 |
| GET | `/api/home/v1/notifications/stream` | SSE: zdarzenia `notification` (`{id, app, title, url}`) i `unread` (`{count}`); `Last-Event-ID`; podtrzymanie co 25 s; nagłówek `X-Nexus-Client` (na przykład `nexus-one-desktop`) | `text/event-stream` |
| GET | `/api/home/v1/notifications/webpush/public-key` | klucz publiczny VAPID | `{key}` |
| POST | `/api/home/v1/notifications/devices` | rejestracja: Web Push `{channel:"webpush", endpoint, keys:{p256dh, auth}, label}` albo natywna `{channel:"fcm"\|"apns", token, apns_topic?, apns_environment?, label}`; idempotentna po `endpoint_hash` | 201 `{id}` / 429 `limit-planu` (`limit_name = notifications.devices`) |
| GET | `/api/home/v1/notifications/devices` | lista bez adresów i tokenów | `{items}` |
| DELETE | `/api/home/v1/notifications/devices/{id}` | wyłączenie (także przy wylogowaniu aplikacji natywnej) | 204 |
| POST | `/api/home/v1/notifications/devices/{id}/test` | powiadomienie próbne; najwyżej 5 na godzinę | 202 / 429 `zbyt-wiele-zadan` |
| GET | `/api/home/v1/notifications/catalog` | rodzaje na aplikację: nazwa, opis po polsku, kanały domyślne, flaga niewyłączalności | 200 |
| GET, PUT | `/api/home/v1/notifications/preferences` | macierz aplikacja × rodzaj × kanał; `ETag`/`If-Match` (412 `warunek-niespelniony`); włączenie aplikacji i rodzaju zapisuje `shared_preferences.notifications` przez moduł `preferences` (zdarzenie `home.preferences.changed`), kanały — `notification_channel_preferences` | 200 / 412 / 422 |
| GET, PUT | `/api/home/v1/notifications/settings` | `preview_mode`, `email_digest`, `paused_until` | 200 |

Dla powłoki w innych aplikacjach (poddomeny): licznik początkowy przychodzi w `GET /api/<id>/v1/shell/context` (pole `unread_count`, `docs/architecture/design.md`), który BFF aplikacji składa z `GET /api/home/v1/internal/accounts/{sub}/shell-context`; Nexus Home liczy go z `notifications`. Na żywo powłoka otwiera `GET https://home.danaco-nexus.pl/api/home/v1/notifications/stream` z `credentials: "include"` — CORS dopuszcza wyłącznie pochodzenia z `registry/apps.json` (`Access-Control-Allow-Credentials: true`), ciasteczko sesji Home jest tej samej witryny (`SameSite=Lax`). Gdy SSE się nie połączy, powłoka odświeża kontekst co 60 s. Odnośnik `links.notifications` w kontekście powłoki = `{home}/notifications`.

Aplikacje Free i usługi Premium nie mają trasy zapisu powiadomień — jedynym wejściem jest szyna.

---

## 9. Kanały dostarczania

### 9.1 W aplikacji (A)

Wiersz `notifications` + `PUBLISH home:notifications:{sub}` na `danaco-nexus-valkey`; proces `danaco-nexus-home` subskrybuje wzorzec i przekazuje do otwartych strumieni SSE tego konta. Utrata wiadomości pub/sub (restart Valkey) nie gubi powiadomienia — klient po ponownym połączeniu pobiera listę od `Last-Event-ID`. Nexus One (bez Push API, rozdział „Stan wyjściowy (fakty z kodu)”) korzysta z tego samego strumienia z nagłówkiem `X-Nexus-Client: nexus-one-desktop` i pokazuje powiadomienie systemowe przeglądarki; takie połączenie nie oznacza „aktywnej karty aplikacji” przy pomijaniu push (wymaganie `docs/architecture/one.md`, rozdział „Przeglądarka jako klient aplikacji Free”).

### 9.2 Web Push (P)

| Element | Ustalenie |
|---|---|
| Protokół | RFC 8030, szyfrowanie RFC 8291 (`aes128gcm`), VAPID RFC 8292 przez `pywebpush` 2.5.0 (`webpush()` w `asyncio.to_thread`, jak `pywebpush_sender()` dziś) |
| Klucz | dzisiejszy klucz VAPID Nexus AI (plik `settings.vapid_file`) przeniesiony do `aplikacja/srodowiska/produkcja/home/sekrety/vapid.pem` (`LoadCredential`), bez zmiany — przeniesione subskrypcje zostają ważne; `sub` VAPID = `mailto:noreply@danaco-nexus.pl` |
| Ładunek | JSON ≤ 3 KB: `{id, app, title, body?, url, tag, renotify, icon}`; przy `preview_mode = none` lub `sensitive` — tylko tekst szablonu |
| Nagłówki | `TTL` z `expires_after` (domyślnie 86 400 s), `Urgency` (`high` dla `high`/`urgent`, `normal` pozostałe), `Topic` = skrót `group_key` (≤ 32 znaki base64url) |
| Service worker | jeden, w Nexus Home (`apps/web/src/sw/notifications.ts`); `push` — `showNotification` z `tag`; `close` — `getNotifications({tag})` + `close()`; `notificationclick` — `clients.openWindow(url)` i `POST …/{id}/read` |
| Pomijanie przy aktywności | `recipient_active` z podglądu albo otwarty strumień SSE z kartą tej aplikacji (pole `active_app` przy otwarciu `stream`) — push pominięty, A zostaje |

### 9.3 FCM (Android)

| Element | Ustalenie |
|---|---|
| Interfejs | FCM HTTP v1 `POST https://fcm.googleapis.com/v1/projects/{project_id}/messages:send` przez `httpx` 0.28.1 |
| Uwierzytelnienie | token OAuth 2.0 konta usługowego Firebase: JWT RS256 podpisany `pyjwt` 2.15.0 (`cryptography`) wymieniany w `https://oauth2.googleapis.com/token`; pamięć tokenu do 5 min przed wygaśnięciem; plik konta usługowego w `sekrety/fcm.json` (0600) |
| Wiadomość | wyłącznie `data`: `notification_id`, `group_key`, `action` (`show`/`close`); `android.priority` = `HIGH` dla `high`/`urgent`, inaczej `NORMAL`; `android.collapse_key` = skrót `group_key`; `android.ttl` |
| Odpowiedzi | `200` — `sent`; `404` z `UNREGISTERED` albo `400` `INVALID_ARGUMENT` dla tokenu — urządzenie wyłączone; `429`/`503` — ponowienie po `Retry-After` |
| Klient | powłoka `nexus-mobile` (rozstrzygnięcie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”, krok „`nexus-mobile`” z pushem Android): `push.register()` — `POST /api/home/v1/notifications/devices`; `push.onMessage()` — `GET /api/home/v1/notifications/{id}` — powiadomienie lokalne z głębokim łączem `url` |

### 9.4 APNs (iOS, macOS)

| Element | Ustalenie |
|---|---|
| Interfejs | HTTP/2 `POST https://api.push.apple.com/3/device/{token}` (`api.sandbox.push.apple.com` dla `apns_environment = sandbox`) przez `httpx.AsyncClient(http2=True)` (`h2` 4.4.1) |
| Uwierzytelnienie | JWT ES256 (`pyjwt`) z kluczem `.p8`, `kid` = Key ID, `iss` = Team ID; odnawiany co 50 min |
| Ładunek | `{"aps":{"alert":{"title":"Nexus","body":"Nowe powiadomienie"},"mutable-content":1,"thread-id":<skrót group_key>},"notification_id":…}`; rozszerzenie usługi powiadomień w `nexus-mobile` podmienia tekst po `GET /api/home/v1/notifications/{id}`; zamknięcie — `apns-push-type: background` z `content-available: 1` |
| Nagłówki | `apns-topic`, `apns-push-type`, `apns-priority` (10 dla `high`/`urgent`, 5 pozostałe), `apns-collapse-id`, `apns-expiration` |
| Odpowiedzi | `410 Unregistered`, `400 BadDeviceToken` — urządzenie wyłączone; `429 TooManyRequests` — ponowienie |

### 9.5 E-mail (E)

| Element | Ustalenie |
|---|---|
| Wysyłka | Submission 587 (STARTTLS) do Stalwarta, konto `noreply@danaco-nexus.pl` (`docs/architecture/mail.md`, decyzja „Konta systemowe jako interfejsy dla innych składników”; limit konta 1000/h i 5000/d do zatwierdzenia przez właściciela), `smtplib` w wątku (wzorzec `_polacz_smtp`), hasło w `sekrety/smtp-noreply` |
| Adresat | adres kontaktowy konta: `GET /api/identity/v1/internal/accounts/{sub}` (klient `nexus-home-service`), pamięć 10 min, unieważniana przez `identity.account.email_changed` |
| Nagłówki | `Auto-Submitted: auto-generated`, `List-Unsubscribe: <{home}/notifications/preferences>` i `List-Unsubscribe-Post` dla rodzajów wyłączalnych, `Message-ID` z `delivery_id` |
| Szablony | Jinja2 z `StrictUndefined`, pary `.html`/`.txt`, walidacja zmiennych przez `wiadomosci.json` (przeniesione z `portal/korespondencja.py`); nowe szablony z rozdziału „Katalog źródeł i rodzajów powiadomień”; teksty po polsku, linki do `{home}` |
| Kolejka | `notification_email_queue` z kluczem `delivery_id`, ponawianie jak w rozdziale „Ponawianie i wygasanie”, zmienne czyszczone po wysyłce |
| Zestawienie dzienne | przy `email_digest = daily` nieprzeczytane rodzaje wyłączalne o 07:00 czasu konta jedną wiadomością |
| Ochrona domeny | SPF, DKIM, DMARC `danaco-nexus.pl` (krok „Bezpieczeństwo poczty” planu `mail`); kontrola `DKIM=pass` w teście kroku „E-mail” |

### 9.6 Ponawianie i wygasanie

`next_attempt_at`: 30 s, 2 min, 10 min, 1 h, 6 h; po 5 próbach `failed`. `Retry-After` dostawcy ma pierwszeństwo. `expires_at` powiadomienia przerywa ponawianie (`dropped`). Pięć kolejnych błędów urządzenia (wzorzec `MAX_FAILURES`) — urządzenie wyłączone. Awaria jednego kanału nie wstrzymuje pozostałych.

---

## 10. Preferencje, ciche godziny, grupowanie, wycofanie

### 10.1 Preferencje

| Warstwa | Miejsce | Zawartość |
|---|---|---|
| ogólne | `shared_preferences.notifications` (Nexus Home): `{"enabled": bool, "quiet_hours": {"from":"22:00","to":"07:00"} \| null, "apps": {"<app_id>": {"enabled": bool, "categories": {"<rodzaj>": bool}}}}` | klucze `categories` = rodzaje z `catalog.json` bez prefiksu aplikacji (na przykład `new_message`); walidacja zapisu względem katalogu |
| kanałowe | `notification_channel_preferences` | kanał × aplikacja × rodzaj |
| konta | `notification_settings` | podgląd treści, zestawienie, wstrzymanie |

Kolejność: rodzaj niewyłączalny (kanały pogrubione w rozdziale „Katalog źródeł i rodzajów powiadomień”) — zawsze; `enabled = false` albo `paused_until` w przyszłości — tylko A; aplikacja lub rodzaj wyłączony — brak powiadomienia; kanał wyłączony — brak dostawy w tym kanale.

### 10.2 Ciche godziny

Przedział `quiet_hours` w strefie `shared_preferences.time_zone`. W przedziale: A działa, P i E w stanie `held`; po końcu przedziału jedna dostawa na `group_key` z licznikiem. Priorytet `urgent` omija ciche godziny.

### 10.3 Grupowanie

Kolejne zdarzenie z tym samym `group_key` w ciągu 60 s od ostatniej zmiany nieprzeczytanego powiadomienia zwiększa `count` i aktualizuje tekst („3 nowe wiadomości od Anny”); push z tym samym `tag`/`collapse_key`/`apns-collapse-id` zastępuje poprzedni na urządzeniu.

### 10.4 Wycofanie

| Wyzwalacz | Skutek |
|---|---|
| `mail.message.updated` (`seen = true`), `chat.conversation.read`, `chat.message.deleted`, `agent.interaction.resolved`, `mail.mailbox.resumed` | `read_at` w powiązanym powiadomieniu, dostawy `close` na urządzenia |
| `POST …/{id}/read` na dowolnym urządzeniu | jak wyżej |
| `expires_at` | powiadomienie znika z listy nieprzeczytanych, dostawy oczekujące `dropped` |

---

## 11. Bezpieczeństwo, RODO, limity

### 11.1 Ochrona danych

| Zagrożenie | Środek | Kryterium |
|---|---|---|
| treść użytkownika na szynie | zakaz treści w zdarzeniach; podgląd na żądanie | `nexus-contract check-events` w kontrolach jakości wydawców; test kroku „Kontrakt `notification-previews`” |
| treść u Google/Apple | FCM/APNs bez treści (decyzja „FCM i APNs bez treści w ładunku”) | test ładunku z kroku „FCM i APNs”: tylko pola dozwolone |
| wyciek tokenów urządzeń | `endpoint_enc` szyfrowane, API zwraca listę bez adresów, dzienniki z `endpoint_hash` | test z kroku „Kanał A, API `/api/home/v1/notifications/*`, SSE przez BFF”: odpowiedź `GET /devices` bez pól `endpoint`, `token` |
| podszycie pod kanał | trasy wewnętrzne podglądów tylko port wewnętrzny + token z listą `x-nexus-clients` | test zgodności podglądów: klient spoza listy — `403 brak-uprawnien` (`client_not_allowed`) |
| dostęp do cudzych powiadomień | każde zapytanie filtrowane `sub`; cudze `id` — `404` | test izolacji z kroku „Kanał A, API `/api/home/v1/notifications/*`, SSE przez BFF” |
| nadużycie e-maila | brak trasy wysyłki dla aplikacji; limit konta `noreply@`; `Auto-Submitted` | test z kroku „E-mail” |
| Free bez AI | Nexus Home bez dostępu do portów 9370–9459 (`IPAddressDeny=` w jednostce), brak klientów API warstwy 3 w zależnościach | kontrola `doctor` „konto usługi Free nie ma dostępu do gniazd i baz Premium”; kontrola jakości `free` (lista `free-bez-ai.json`) zielona |

### 11.2 Usunięcie konta i eksport

| Proces | Działanie w module |
|---|---|
| `identity.account.deleted` (grupa `home.notifier` i `home.events`) | `notifier`: natychmiast wyłącza urządzenia, porzuca dostawy `queued`/`held`, pomija kolejne zdarzenia tego `sub`, wysyła jeden e-mail `konto-usuniete` na adres pobrany w tej chwili; moduł `account` Nexus Home usuwa wszystkie wiersze schematu `notifications` dla `sub` w jednej transakcji po wysłaniu tego e-maila (≤ 1 h) i dopiero wtedy wysyła potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/home` (jedno potwierdzenie składnika `home`) |
| `identity.account.export_requested` | część `home` (`PUT /api/identity/v1/internal/exports/{export_id}/parts/home`) zawiera `notifications/preferences.json` (preferencje kanałów, ustawienia), `notifications/devices.json` (bez adresów i tokenów), `notifications/history.json` (90 dni) |

### 11.3 Limity

| Limit | Wartość | Odpowiedź |
|---|---|---|
| aktywne urządzenia powiadomień na konto | 20 (stała modułu `notifications.devices`, poza katalogiem planów — nie jest cechą Free/Premium) | `429 limit-planu` |
| powiadomienia próbne | 5 na godzinę | `429 zbyt-wiele-zadan` |
| połączenia SSE na konto | 10 | najstarsze zamykane |
| powiadomienia push na konto | 120 na godzinę (ponad limit — tylko A, licznik `nexus_home_notifier_throttled_total`) | — |

---

## 12. Obserwowalność i eksploatacja

| Element | Ustalenie |
|---|---|
| Metryki (`/metrics` na 9202/9203) | `nexus_home_notifier_events_total{type,result}`, `nexus_home_notifier_lag_seconds` (wiek najstarszego nieodczytanego wpisu grupy `home.notifier`), `nexus_home_notifier_deliveries_total{channel,state}`, `nexus_home_notifier_delivery_duration_seconds{channel}` (od `time` koperty do `sent`), `nexus_home_notifier_preview_failures_total{app}`, `nexus_home_notifier_lease_active` (0/1), `nexus_home_notifier_dead_events_total`, `nexus_home_notifier_devices_disabled_total{channel,reason}` |
| Dzienniki | JSON z `request_id` koperty, `event_id`, `notification_id`, `delivery_id`, bez treści i adresów |
| Kontrole `doctor` | `notifier-dzierzawa` (dokładnie jedna instancja z `lease_active = 1`), `notifier-opoznienie` (> 60 s ostrzeżenie, > 300 s błąd), `notifier-martwe` (strumień `nexus:events:dead:home.notifier` niepusty — ostrzeżenie), `notifier-email` (kolejka `queued` starsza niż 30 min — błąd) |
| SLO | 99 % powiadomień A w ≤ 5 s od `time` zdarzenia; 99 % dostaw P przekazanych dostawcy w ≤ 30 s (poza cichymi godzinami) |
| Panel operatora | kolejka `notifier-dostawy` przez `/api/home/v1/internal/queues*` (klient `nexus-platform-service`): podgląd stanów, `retry`, `discard` |
| Runbook (rozstrzygnięcie „Wsparcie i eksploatacja”) | zimny start (rozdział „Procesy, porty, konta”), rotacja kluczy (VAPID — zmiana unieważnia subskrypcje, tylko po decyzji; FCM, APNs, hasło `noreply@` — bez przerwy), przejęcie ręczne (`systemctl restart danaco-nexus-home-notifier@1`), opróżnienie strumienia martwych po naprawie (`nexus-events dead replay --group home.notifier`) |

---

## 13. Kroki wdrożenia

Zapis kroków jak w plan wykonawczy `overview` (poza repozytorium), załącznik „Oznaczenia kroków” (`<składnik>.<nn>`, `platforma.E<nn>`/`W<nn>`, `platnosci.P<nn>`/`U<nn>`, `r04.R<nn>`, `r09.<nn>`). Wydanie razem z `nexus-home` przez jego przedsionek do produkcji wewnętrznej, potem budowa główna.

| Nr | Krok | Kryterium ukończenia (maszynowe) | Zależności | Osd |
|---|---|---|---|---|
| `r07.01` | Schemat `notifications`: modele, migracje, sprzątanie retencji | `alembic upgrade head` — `downgrade -1` — `upgrade head` bez błędów na `nexus_home_przedsionek`; testy ograniczeń `UNIQUE (sub, dedupe_key)`, `UNIQUE (endpoint_hash)`; `pytest tests/notifications/test_retention.py` (wiersze starsze niż próg usunięte, młodsze zostają) | kroki „Szkielet repozytorium `nexus-home/kod`” i „Model danych i migracje” planu `home` | 2 |
| `r07.02` | Konsument szyny z dzierżawą, strumień martwych, jednostki `danaco-nexus-home-notifier@.service` | `pytest tests/notifications/test_lease.py`: dwie instancje, `kill -9` aktywnej — druga przejmuje ≤ 20 s; 10 000 zdarzeń z przerwą w połowie — dokładnie 10 000 powiadomień; ponowny `XADD` tego samego `id` — brak drugiego; koperta niezgodna — wpis w `nexus:events:dead:home.notifier`; `XADD nexus:events:mail` użytkownikiem `nexus_home` — `NOPERM`; restart Valkey szyny — wznowienie od ostatniego `XACK`; `systemd-analyze verify` zielone | krok „Schemat `notifications`”, kroki „Instancje szyny” i „events-python” rozstrzygnięcia „Wspólne dane i synchronizacja” oraz kroki „Valkey z ACL na środowisko” i „Usługi per składnik fundamentu” planu `platforma` | 4 |
| `r07.03` | Reguły: odbiorcy, preferencje, ciche godziny, grupowanie, wycofanie | `pytest tests/notifications/test_rules.py` ≥ 60 przypadków tabelarycznych: aplikacja wyłączona — brak dostaw poza niewyłączalnymi; kanał wyłączony — brak dostawy; ciche godziny w `Europe/Warsaw` i `America/New_York` — `held` i jedna dostawa po przedziale; `urgent` omija; 10 zdarzeń w 60 s z tym samym `group_key` — jedno powiadomienie `count = 10`; wycofanie po `mail.message.updated` (`seen`) — `read_at` i dostawa `close` | krok „Konsument szyny z dzierżawą” i krok „Preferencje wspólne” planu `home` | 4 |
| `r07.04` | Kanał A, API `/api/home/v1/notifications/*`, SSE przez BFF, usunięcie konta i część eksportu | `pytest tests/notifications/test_api.py` (wszystkie trasy z rozdziału „API centrum powiadomień”; cudze `id` — 404; `GET /devices` bez adresów); SSE dostarcza powiadomienie ≤ 1 s; żądanie bez sesji BFF albo z obcym `Origin` — 401 / 403; `identity.account.deleted` — 0 aktywnych urządzeń w ≤ 60 s i 0 wierszy schematu po potwierdzeniu `receipts/home`; część eksportu zgodna z zestawem `conformance/account-export` | krok „Reguły”, kroki „Uwierzytelnianie BFF” i „Eksport i usunięcie konta” planu `home`, krok „Procedura usunięcia konta” planu `tozsamosc` oraz kroki „Usunięcie” i „Eksport” rozstrzygnięcia „Wspólne dane i synchronizacja” | 3 |
| `r07.05` | Web Push i service worker Nexus Home | adapter przeniesiony z `push_service.py`; test z lokalną atrapą usługi push (201, 404, 410, 429 z `Retry-After`, 500) — stany `sent`, wyłączenie urządzenia, ponowienie; Playwright w Chromium na przedsionku składnika z prawdziwą subskrypcją — `self.registration.getNotifications()` zwraca powiadomienie, kliknięcie otwiera `url` innej poddomeny | krok „Kanał A, API `/api/home/v1/notifications/*`, SSE przez BFF” i krok „@nexus/design-shell” planu `design` | 3 |
| `r07.06` | E-mail: przeniesienie `korespondencja.py`, `formaty_poczty.py`, szablonów; kolejka | `pytest tests/notifications/test_email.py` z lokalnym serwerem SMTP (`aiosmtpd` tylko w zależnościach deweloperskich): wersja HTML i tekstowa, `Auto-Submitted`, błąd SMTP — ponowienie, `variables` puste po wysyłce, `mail.message.received` nigdy w kolejce; `StrictUndefined`: brak zmiennej — test czerwony; na przedsionku wiadomość odebrana przez JMAP na skrzynce testowej z `dkim=pass` w `Authentication-Results` | krok „Reguły” oraz kroki „Środowiska planu `production`, `test`, `przedsionek` w `stalwart-plan`”, „Bezpieczeństwo poczty” i „`deploy/`” planu `mail` | 3 |
| `r07.07` | FCM i APNs | adaptery z testami na nagranych odpowiedziach (200, `UNREGISTERED`, `410 Unregistered`, `400 BadDeviceToken`, 429); test ładunku: brak pól poza `notification_id`, `group_key`, `action` i tekstem zastępczym; dostawa na emulator Android 15 (`danaco-srodowisko android`) z powłoką `nexus-mobile` po udostępnieniu projektu Firebase; APNs — test na środowisku `sandbox` po udostępnieniu klucza `.p8` | krok „Reguły” oraz kroki „`nexus-mobile`” (Android i iOS) rozstrzygnięcia „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” | 4 |
| `r07.08` | Centrum powiadomień w interfejsie Nexus Home | widoki `{home}/notifications` (lista, filtr aplikacji, przeczytane, archiwum), `{home}/notifications/preferences` (macierz), urządzenia, ustawienia; stany ładowania, pusty, błędu, bez połączenia; `playwright test e2e/notifications` (8 scenariuszy); `axe` bez naruszeń A i AA; licznik w powłoce aktualizowany przez SSE w Nexus Mail na przedsionku ekosystemu | krok „Kanał A, API `/api/home/v1/notifications/*`, SSE przez BFF”, kroki „`@nexus/design-styles` + `@nexus/design-react`” i „@nexus/design-shell” planu `design` oraz krok „Kontekst powłoki i API wewnętrzne powłoki” planu `home` | 4 |
| `r07.09` | Pełny katalog źródeł (rozdział „Katalog źródeł i rodzajów powiadomień”) | `catalog.json` zgodny z `catalog.schema.json`; `pytest tests/notifications/test_sources.py`: dla każdego wiersza przykład z `fixtures/` — oczekiwany rodzaj, odbiorcy, priorytet, kanały, `group_key`, `url`, tekst; test pokrycia: różnica między typami rejestru z konsumentem `home.notifier` a wierszami katalogu = 0; zdarzenia Premium jako przykłady bez zależności od kodu warstwy 3 | krok „Reguły”, kroki planów aplikacji: „Zdarzenia i trasy dla innych składników” (`mail`), „Baza `nexus_one`, `event_outbox` i publikacja `one.*`” (`one`), „Most Nextclouda i zdarzenia `cloud.*`” i „Skan antywirusowy” (`cloud`), „Zdarzenia `photos.*` i dokumenty Search” (`photos`), „Proces worker” (`calendar`), „Zdarzenia `contacts.*`” (`contacts`), „`apps/api` (`nexus-password-api`)” (`password`), „Zdarzenia i cykl życia konta” i „Przypomnienia przepustek i powiadomienia” (`wallet`), „Zdarzenia, rejestr, dokumenty dla Search i podglądy powiadomień” (`chat`), „Model docelowy” (`tozsamosc`), „Zdarzenia, integracja z `entitlements` i usuwanie konta” i „Treść i wyzwalacze `billing.entitlements.changed`” (`platnosci`) oraz krok „Rejestr typów” rozstrzygnięcia „Wspólne dane i synchronizacja” | 5 |
| `r07.10` | Kontrakt `notification-previews` | schemat i zestaw zgodności w `contracts/notifications/`; klient z limitem 1 s; atrapa dostawcy: odpowiedź po 2 s — powiadomienie bez podglądu; 404 — bez podglądu; `body` > 120 znaków — odrzucone; zestaw wydany jako pakiet dla kontroli jakości dostawców (uruchamiają go kroki „Zdarzenia i trasy dla innych składników” planu `mail`, „Proces worker” planu `calendar`, „Zdarzenia, rejestr, dokumenty dla Search i podglądy powiadomień” planu `chat`, „Kosz, wersje, udostępnianie” planu `cloud` i „Przypomnienia przepustek i powiadomienia” planu `wallet` — dostawca po kontrakcie, decyzja planu głównego „Zależności wzajemne w planach rozstrzygnięte dostawca przed odbiorcą”) | krok „Reguły” | 1 |
| `r07.11` | Wygaszenie kanałów dotychczasowych | `rg -n "PushSubscription/set" nexus-mail/apps/web` — 0 i brak `apps/web/public/sw.js` (krok „Webmail w powłoce Nexus Home” planu `mail`); trasy `/api/push/*` monolitu odpowiadają `410 wersja-wycofana` z `successor` = `/api/home/v1/notifications/devices`; kanał `nexus:run-finished` bez subskrybentów (`PUBSUB NUMSUB` = 0); `rg -n "powiadomienia\." nexus-billing` bez wywołań wysyłki | krok „Pełny katalog źródeł”, krok „Webmail w powłoce Nexus Home” planu `mail`, okno przełączenia migracji: tożsamość, płatności i profil Home (`migracja.18` — przeniesienie urządzeń i klucza VAPID, rozdział „Migracja z obecnych mechanizmów”) | 1 |
| `r07.12` | Obciążenie, kontrole `doctor`, runbook, wydanie | `k6`: 1000 zdarzeń/s przez 5 min — p95 od `time` koperty do zapisu dostawy < 2 s, `nexus_home_notifier_lag_seconds` wraca do 0 w ≤ 30 s; kontrole `notifier-dzierzawa`, `notifier-opoznienie`, `notifier-martwe`, `notifier-email` zielone na przedsionku ekosystemu; wpis jednostek i portów 9202/9203 oraz portów przedsionków w `skladniki.json` (test `testy/test_rejestr.py`); wydanie w wersji `nexus-home` przez kroki „Przedsionek repozytorium” — „Promocja do produkcji wewnętrznej” — „Budowa główna” — „Przedsionek ekosystemu `test.danaco-nexus.pl`” planu `platforma` | krok „Wygaszenie kanałów dotychczasowych”, kroki „`doctor/`” i „Obserwowalność (wpięcie)” planu `platforma` oraz krok „Wydanie” planu `home` | 2 |

**Suma: 36 osobodni.** Ścieżka krytyczna tematu: „Schemat `notifications`” — „Konsument szyny z dzierżawą” — „Reguły” — „Kanał A, API `/api/home/v1/notifications/*`, SSE przez BFF” — „Pełny katalog źródeł” — „Wygaszenie kanałów dotychczasowych” — „Obciążenie, kontrole `doctor`, runbook, wydanie” (21 osd); kroki od „Web Push i service worker Nexus Home” do „Centrum powiadomień w interfejsie Nexus Home” i krok „Kontrakt `notification-previews`” równolegle po krokach „Reguły” i „Kanał A, API `/api/home/v1/notifications/*`, SSE przez BFF”. Okno w harmonogramie całości: dni 29,5–130 (plan wykonawczy `overview` (poza repozytorium), wariant zalecany; krok „FCM i APNs” po klientach natywnych — kroku „`nexus-mobile`” (iOS)), jedno stanowisko. Krok „FCM i APNs” może zostać zakończony później niż reszta (blokada zewnętrzna) — wydanie Free nie czeka na kanał natywny.

---

## 14. Wpływ na aplikacje i usługi

| Składnik | Co dostarcza lub zmienia | Czego nie robi | Krok |
|---|---|---|---|
| `nexus-home` | moduł `notifications`, proces `notifier`, centrum w interfejsie, service worker, zestaw zgodności podglądów; dopisanie tabel schematu `notifications` do modelu `docs/architecture/home.md`, rozdział „Model danych” i jednostek do kroku „Wydanie” planu `home` | — | kroki od „Schemat `notifications`” do „Obciążenie, kontrole `doctor`, runbook, wydanie” |
| `nexus-identity` | publikuje `identity.session.created`, `identity.device.registered`, `identity.credentials.changed`, `identity.account.email_changed`, `identity.account.export_ready`, `identity.account.deleted`; trasa `GET /api/identity/v1/internal/accounts/{sub}` dla `nexus-home-service`; zostawia u siebie e-maile z tokenem (`potwierdzenie-adresu`, `reset-hasla`) | nie wysyła powiadomień bezpieczeństwa e-mailem | krok „Model docelowy” planu `tozsamosc` |
| `nexus-billing` | publikuje `billing.*` z polami potrzebnymi szablonom (`docs/architecture/overview.md`, załącznik „Katalog zdarzeń fundamentu”); `platnosci/powiadomienia.py` — `events/payloads.py` | nie wysyła poczty (`docs/architecture/billing.md`, decyzja „Wiadomości o płatnościach wysyła notifier”) | kroki „Zdarzenia, integracja z `entitlements` i usuwanie konta” i „Treść i wyzwalacze `billing.entitlements.changed`” planu `platnosci` |
| `nexus-design` | dzwonek z licznikiem i strumieniem SSE w `@nexus/design-shell`, `links.notifications` = `{home}/notifications` | — | krok „@nexus/design-shell” planu `design` |
| `nexus-platform` | instancja szyny i ACL, wpisy `skladniki.json`, kontrole `doctor`, alerty; moduł `support` przejmuje szablony `kontakt-*`, `zmiana-dokumentow` | — | kroki „Valkey z ACL na środowisko”, „`doctor/`”, „Obserwowalność (wpięcie)” i „Usługi per składnik fundamentu” planu `platforma` |
| Nexus Mail | `mail.*` (rozdział „Nexus Mail”); `GET /api/mail/v1/internal/notification-previews/{object_id}`; konto `noreply@`; usunięcie `WebPushApi`, `public/sw.js`, `enableNotifications` z webmaila | nie rejestruje `PushSubscription` w Stalwarcie | kroki „Zdarzenia i trasy dla innych składników”, „Webmail w powłoce Nexus Home” i „`deploy/`” planu `mail` |
| Nexus One | `one.device.*`, `one.sync.reset`; WebUI i panel boczny: licznik i powiadomienia systemowe z SSE Home (`X-Nexus-Client: nexus-one-desktop`) | brak Web Push (GCM wyłączony) | kroki „Baza `nexus_one`, `event_outbox` i publikacja `one.*`” i „Centrum powiadomień w przeglądarce” planu `one` |
| Nexus Cloud | `cloud.file.quarantined` (bez ścieżki i nazwy), `cloud.share.created` (`share_type = user`), podgląd dla udostępnień | nie wysyła ostrzeżeń o przestrzeni (robi to `billing.usage.threshold_reached`) | kroki „Kosz, wersje, udostępnianie”, „Skan antywirusowy” i „Most Nextclouda i zdarzenia `cloud.*`” planu `cloud` |
| Nexus Photos | `photos.upload.completed` | — | krok „Zdarzenia `photos.*` i dokumenty Search” planu `photos` |
| Nexus Calendar | `calendar.*` (rozdział „Nexus Calendar i Nexus Contacts”), podgląd (tytuł, `starts_at`), pole `important` w przypomnieniu, alarmy e-mail Stalwarta wyłączone | brak własnego service workera powiadomień | krok „Proces worker” planu `calendar` |
| Nexus Contacts | `contacts.import.completed`, `contacts.duplicates.detected` | — | krok „Zdarzenia `contacts.*`” planu `contacts` |
| Nexus Password | `password.*` (rozdział „Nexus Cloud, Photos, One, Password, Wallet”) | nie wysyła powiadomień bezpieczeństwa sam | krok „`apps/api` (`nexus-password-api`)” planu `password` |
| Nexus Wallet | `wallet.pass.event_upcoming`, `wallet.pass.expiring`, podgląd przepustki; adresy docelowe `/invoices/{id}`, `/plan`, `/passes/{id}` | nie publikuje zdarzeń płatności | kroki „Zdarzenia i cykl życia konta” i „Przypomnienia przepustek i powiadomienia” planu `wallet` |
| Nexus Chat | `chat.*` (rozdział „Nexus Chat”) z filtrem odbiorców, podgląd z `recipient_active` | nie wysyła push | krok „Zdarzenia, rejestr, dokumenty dla Search i podglądy powiadomień” planu `chat` |
| Nexus Search | brak źródeł | — | — |
| Usługi Premium | publikują zdarzenia z rozdziału „Usługi Premium” **bez tytułów i treści** w `data` (stan ujednolicenia w rozdziale „Stan ujednolicenia innych plików”); zadania w tle z `presentation = task` kończą się powiadomieniem | nie wołają API powiadomień | plany usług Premium |
| Klienci natywni (rozstrzygnięcie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”) | `nexus-mobile`: rejestracja tokenu po logowaniu i przy zmianie, usunięcie przy wylogowaniu, pobranie tekstu po wiadomości danych, rozszerzenie usługi powiadomień iOS, głębokie łącza | brak własnych subskrypcji u dostawców push poza tym API | kroki „`nexus-mobile`” (Android i iOS) |

---

## 15. Migracja z obecnych mechanizmów

| Dane dziś | Docelowo | Kiedy | Kryterium |
|---|---|---|---|
| plik klucza VAPID Nexus AI (`settings.vapid_file`) | `sekrety/vapid.pem` Nexus Home bez zmiany klucza | okno przełączenia migracji: tożsamość, płatności i profil Home (migracja z Nexusa 1.0 — poza planem 2.0) | publiczny klucz z `GET …/webpush/public-key` równy dzisiejszemu z `GET /api/push/klucz` |
| `push_subscriptions` (`owner_id` — `sub`, `endpoint`, `p256dh`, `auth`, `name` — `label`, `user_agent`, `failures`) | `notification_devices` (`channel = webpush`, `client_id = nexus-home-web`) | okno przełączenia migracji: tożsamość, płatności i profil Home, po migracji kont | liczba aktywnych wierszy równa; próbne powiadomienie na koncie testowym dochodzi |
| service worker obecnej aplikacji (`share-target.js`) | do czasu ponownej subskrypcji z pochodzenia Nexus Home stara subskrypcja dalej trafia do starego service workera, który pokazuje powiadomienie i przy kliknięciu przechodzi do `url`; Nexus Home po pierwszym wejściu proponuje subskrypcję na nowym pochodzeniu i usuwa starą (`DELETE …/devices/{id}`) | 180 dni od okna przełączenia migracji: tożsamość, płatności i profil Home | po 180 dniach wiersze `client_id = nexus-ai-legacy` wyłączone |
| `poczta_kolejka` w stanie `czeka` | opróżniona przed przełączeniem, bez przenoszenia | przed oknem przełączenia migracji: tożsamość, płatności i profil Home | `stan()` kolejki zwraca 0 oczekujących |
| szablony `szablony_poczty/` | `notifications/email/szablony/` (z podziałem rozdziału „Szablony Nexus AI poza `notifier`”) | krok „E-mail” | każdy przeniesiony szablon ma test renderu z przykładem z `wiadomosci.json` |
| subskrypcje JMAP `PushSubscription` (stos deweloperski Nexus Mail) | usunięte bez przenoszenia | krok „Webmail w powłoce Nexus Home” planu `mail` | `PushSubscription/get` — pusta lista |
| kanał `nexus:run-finished` | `agent.run.completed` / `agent.run.failed` na szynie (krok „nexus:run-finished (pub/sub) → agent.run.completed / agent.run.failed (Streams)” rozstrzygnięcia „Wspólne dane i synchronizacja”) | po wydaniu `nexus-agent` | krok „Wygaszenie kanałów dotychczasowych” |

---

## 16. Ryzyka i blokady zewnętrzne

| Ryzyko | Skutek | Środek |
|---|---|---|
| brak projektu Firebase i konta Apple Developer (blokady właściciela, `docs/architecture/ai.md` 816–817) | brak powiadomień natywnych | Web Push i SSE działają niezależnie; krok „FCM i APNs” domykany po udostępnieniu zasobów |
| Safari na iOS obsługuje Web Push tylko dla zainstalowanej PWA | brak push w samej przeglądarce iOS | komunikat w ustawieniach urządzeń; aplikacja `nexus-mobile` z APNs |
| reputacja nadawcy `danaco-nexus.pl` (PTR, DKIM — `BLOCKERS.md` Nexus Mail) | e-maile w spamie | kontrola `dkim=pass` w kroku „E-mail”; DMARC przed wydaniem |
| szyna `danaco-nexus-valkey-events` nie gotowa (kroki „Instancje szyny” rozstrzygnięcia „Wspólne dane i synchronizacja” i „Valkey z ACL na środowisko” planu `platforma`) | brak wejścia dla `notifier` | warunek rozpoczęcia kroku „Konsument szyny z dzierżawą” |
| rozbieżne nazwy i pola zdarzeń u wydawców (rozdział „Stan ujednolicenia innych plików”) | czerwony test pokrycia kroku „Pełny katalog źródeł” | poprawki przed wydaniem pakietu kontraktu 1.0.0 (krok „Potok pakietów kontraktu i szyny” rozstrzygnięcia „Wspólne dane i synchronizacja”) |
| obciążenie przy dużych grupach czatu (49 odbiorców na wiadomość) | opóźnienie dostaw | grupowanie 60 s, limit 120 push/h na konto, test `k6` w kroku „Obciążenie, kontrole `doctor`, runbook, wydanie” |
| zmiana wariantu adresów (decyzja właściciela „Adresy aplikacji: poddomeny czy ścieżki”) | inne pochodzenie service workera | rozwiązanie działa w obu wariantach; przy ścieżkach CORS niepotrzebny |
| stare subskrypcje Web Push na dawnym pochodzeniu | podwójne powiadomienia w okresie przejściowym | `dedupe` po `endpoint_hash` nie pomaga (różne adresy) — po pierwszej subskrypcji na nowym pochodzeniu stara jest usuwana (rozdział „Migracja z obecnych mechanizmów”) |

---

## 17. Stan ujednolicenia innych plików

Ustalenia tego rozwiązania są naniesione w plikach składników (2026-10-04):

| Sprawa | Wersja obowiązująca | Pliki |
|---|---|---|
| trasy centrum powiadomień | `/api/home/v1/notifications/*` (w tym `unread-count`, `stream`) | `docs/architecture/one.md`, plan wykonawczy `one` (poza repozytorium), `docs/architecture/ecosystem-structure.md`, `docs/adr/0009-mobile-and-desktop-clients.md` |
| podgląd powiadomienia | `GET /api/<id>/v1/internal/notification-previews/{object_id}?user_id=&kind=`, klient `nexus-home-service`, zakres `nexus.<id>.internal`, `x-nexus-clients: [nexus-home-service]` | `docs/architecture/mail.md`, `docs/architecture/calendar.md`, `docs/architecture/wallet.md`, `docs/architecture/chat.md`, `docs/architecture/cloud.md` |
| zdarzenia bez treści | `cloud.file.quarantined` bez ścieżki; `agent.run.completed` bez tytułu (z `incognito`); `workspace.invitation.sent` z `invitee_sub` bez adresu i odsyłacza (sprawa „Zaproszenia do przestrzeni Workspace dla adresów bez konta Nexus”) | `docs/architecture/cloud.md`, `docs/architecture/agent-nexus.md`, `docs/architecture/workspace.md`, `docs/architecture/memory.md` |
| eksport konta usług Premium | `identity.account.export_requested` — `PUT /api/identity/v1/internal/exports/{export_id}/parts/{skladnik}` (rozstrzygnięcie wiążące „Eksport danych”) | `docs/architecture/memory.md`, `docs/architecture/agents.md` |
| wycofanie publikacji strony | `builder.site.unpublished` (`site_id`, `reason`) z konsumentem `home.notifier` | `docs/architecture/builder.md` |
| model i trasy Nexus Home | schemat `notifications` w `nexus_home`; trasy `{home}/notifications`, `{home}/notifications/preferences` | `docs/architecture/home.md` |
| odnośnik w powłoce | `links.notifications` = `{home}/notifications` | `docs/architecture/design.md` |
| rodzaje powiadomień płatności | `wallet.*` (rozdział „Tożsamość, płatności, Nexus Home”) | `docs/architecture/wallet.md` |
| rodzaje podglądów Calendar | `calendar.event_reminder`, `calendar.task_due`, `calendar.invitation`, `calendar.calendar_shared` | `docs/architecture/calendar.md` |

---

## 18. Sprawy do decyzji właściciela

| Nr | Sprawa | Warianty | Rekomendacja |
|---|---|---|---|
| Sprawa 1 | Zaproszenia do przestrzeni Workspace dla adresów bez konta Nexus | (a) zapraszający kopiuje odsyłacz `/workspace/zaproszenie#token=<token>` z odpowiedzi `POST …/invitations` i przekazuje sam; (b) wyjątek w `forbidden-fields.json` dla pola `invitee_email` w jednym typie zdarzenia i e-mail z `notifier` | (a) w pierwszym wydaniu — bez danych osobowych na szynie |
| Sprawa 2 | Limity konta `noreply@danaco-nexus.pl` | 1000/h i 5000/d (`docs/architecture/mail.md`, decyzja „Konta systemowe jako interfejsy dla innych składników”) albo inne | 1000/h, 5000/d; przegląd po miesiącu ruchu |
| Sprawa 3 | Domyślny tryb podglądu treści | `sender` (nazwa nadawcy, bez tematu) albo `content` | `sender` — temat i treść tylko po włączeniu przez użytkownika |
| Sprawa 4 | Własna usługa push dla Nexus One zamiast GCM (sprawa „Powiadomienia przy zamkniętej przeglądarce” w `docs/architecture/one.md`) | SSE z Home (obecny wybór) albo własny serwer push w przeglądarce | SSE; własna usługa push dopiero przy wersji Android przeglądarki |

---

*Temat: powiadomienia. Wykonawca: składnik `home` (`nexus-home`). Nakład 36 osd liczony raz w plan wykonawczy `overview` (poza repozytorium), rozdział „Tematy przekrojowe (liczone raz, poza sumami składników)”.*

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
