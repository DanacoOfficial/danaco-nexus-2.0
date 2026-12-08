<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/calendar.md -->
<!-- Responsibility:   Documents calendar.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Architektura — Nexus Calendar (`calendar`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `docs/architecture/calendar.md` (para: plan wykonawczy `calendar` (poza repozytorium)) |
| Składnik | `calendar` — Nexus Calendar, aplikacja usługowa Free (bez AI) |
| Repozytorium | `nexus-calendar/kod` (repozytorium wewnętrzne aplikacji `nexus-calendar`; w `repozytorium danaco-nexus-2.0` jako `nexus-calendar/` przez git subtree) |
| Pozycja w tabeli składników | `n = 11` (`docs/architecture/overview.md`, rozdział „Identyfikatory składników”); wartości — rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” |
| Warstwa | aplikacje Free (warstwa 2): Mail, One, Cloud, Photos, Calendar, Contacts, Password, Wallet, Chat, Search |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, protokół usunięcia konta i eksportu, prefiksy tras, katalog błędów RFC 9457, odbiorców i zakresy tokenów, kontrolę stanu i metryki, konwencję środowisk, wersje narzędzi (Python 3.12), punkty rozszerzeń Premium (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”) i regułę „Free bez AI” (łączniki narzędzi agenta `calendar_*` są w `nexus-agent`). Transport zdarzeń, licznik przestrzeni i kontrakt aplikacji Free opisuje `docs/adr/0004-shared-data-and-sync.md`. Kontraktów nie powtarza się tutaj; tabela podaje wartości tego składnika.

| Element | Wartość dla `calendar` |
|---|---|
| Identyfikator kodu, pozycja `n` | `calendar`, 11 |
| Repozytorium | `nexus-calendar/kod` |
| Porty | produkcja 9310 (HTTP) / 9311 (wewnętrzny); przedsionek składnika 9315 / 9316; przedsionek ekosystemu 9317 / 9318; procesy dodatkowe — rozdział „Porty składnika” |
| Konta, bazy, Valkey | `nexus-calendar`, `nexus-calendar-test`, `nexus-calendar-przedsionek`; bazy `nexus_calendar`, `nexus_calendar_test`, `nexus_calendar_przedsionek`; role `nexus_calendar_app`, `nexus_calendar_migrator`; klucze Valkey `calendar:*` |
| Hosty (wariant poddomen) | `calendar.danaco-nexus.pl`, `calendar.test.danaco-nexus.pl`, `calendar.przedsionek.danaco-nexus.pl` |
| Tokeny | `aud` = `nexus-calendar`; zakres aplikacji `nexus.calendar` (= `nexus.calendar.read` + `nexus.calendar.write`, `docs/architecture/overview.md`, załącznik „Tokeny użytkownika i oświadczenia planu”); zakres wewnętrzny `nexus.calendar.internal` z listą `x-nexus-clients`; klienci `nexus-calendar-web` (BFF), `nexus-calendar-service` |
| Zdarzenia | wydawca `calendar.*` (strumień `nexus:events:calendar`); grupa odbiorcza `calendar.events`; lejek `calendar.premium_extension.viewed` / `calendar.premium_extension.activated` (`POST /api/calendar/v1/premium-extension-events`) |

Architektura i plan są parą (plan wykonawczy `calendar` (poza repozytorium)); numeracja rozdziałów pochodzi z opracowania źródłowego. Kroki planu mają identyfikatory `calendar.01` …; kroki innych planów zapisuje się `<składnik>.<numer>`, kroki rozwiązań przekrojowych — `r04.R01`, `r04.K01`, `r07.01` … (`docs/architecture/overview.md`, rozdział „Oznaczenia kroków planów”).

### 0.1 Porty składnika

| Przesunięcie | Produkcja | Przedsionek składnika (`-przedsionek`) | Przedsionek ekosystemu (`-test`) | Proces i rola |
|---|---|---|---|---|
| `+0` | 9310 | 9315 | 9317 | aplikacja webowa (`/calendar/*`, BFF), `/health/*` |
| `+1` | 9311 | 9316 | 9318 | `api` — port wewnętrzny: `/api/calendar/v1/internal/*`, `/metrics` |
| `+2` | 9312 | z puli 9460–9499 | z puli 9460–9499 | `api` — API publiczne `/api/calendar/v1/*`, `/health/*` |
| `+3` | 9313 | z puli 9460–9499 | z puli 9460–9499 | `worker` — port wewnętrzny: `/health/*`, `/metrics` |

Przesunięcia `+0` i `+1` mają w przedsionkach stałe porty `+5`/`+6` (składnik) i `+7`/`+8` (ekosystem); procesy dodatkowe przedsionków dostają porty z puli 9460–9499 przydzielane w rejestrze składników `nexus-platform/uslugi/skladniki.json` (rozstrzygnięcie „Porty”).

### 0.2 Uzgodnienia z innymi dokumentami

| Sprawa | Ustalenie obowiązujące |
|---|---|
| Usunięcie konta | konsument `identity.account.deleted` w grupie `calendar.events` i potwierdzenie `receipts` (rozstrzygnięcie „Usunięcie konta”) |
| Publikacja zdarzeń `calendar.*` | bez zmian: nadawcą `calendar.*` jest `nexus-calendar`; Mail nie publikuje typów `calendar.*` |
| Przekroczenie przestrzeni (obraz w notatce, zdjęcie kontaktu) | API REST: 429 `limit-planu` (rozstrzygnięcie „Błędy HTTP”) |
| Porty | `+0` web, `+1` wewnętrzny API z `/metrics`, `+2` API publiczne, `+3` worker (tabela w rozdziale „Porty składnika”) |
| Dostęp do Stalwarta | BFF aplikacji webowej: token użytkownika z odbiorcą `nexus-mail` (`resource`, RFC 8707); usługa API: klucz `svc-calendar-api` na koncie wyznaczonym z `sub` (decyzja „Dostęp usługi API do Stalwarta kluczem konta usługowego”); procesy w tle: klucz tylko do odczytu `svc-calendar-reminders` (decyzja „Dostęp procesów w tle bez tokenu użytkownika”) — `docs/architecture/mail.md`, rozdział „Protokoły standardowe” |

## 1. Cel i miejsce w ekosystemie

Nexus Calendar to aplikacja obszaru „Organizacja” Nexus Home (Free): kalendarz, zadania i notatki (Nexus Notes nie jest osobną aplikacją — `docs/architecture/overview.md`, rozdział „Identyfikatory składników”). Użytkownik Free po założeniu konta dostaje:

| Funkcja | Zakres Free |
|---|---|
| Kalendarze | wiele kalendarzy, kolory, widoki dzień, tydzień, miesiąc, agenda; wydarzenia całodniowe i z godziną, strefy czasowe, powtórzenia (RRULE), wyjątki serii |
| Udostępnianie | udostępnienie kalendarza innemu kontu Nexus (odczyt albo zapis), odnośnik publiczny tylko do odczytu (ICS), sprawdzanie wolny/zajęty |
| Zaproszenia | wysyłka zaproszeń do kont Nexus (wewnętrznie) i do adresów zewnętrznych (iMIP przez Stalwart), odpowiedzi Przyjmij/Odrzuć/Może, lista zaproszeń przychodzących |
| Zadania | zadania z terminem i stanem (JSCalendar `Task`), w listach zadań; synchronizacja z klientami CalDAV |
| Notatki | notatki Markdown z folderami; te same notatki w panelu bocznym Nexus One, w Apple Notatki i w klientach IMAP (folder `Notes`) |
| Przypomnienia | przypomnienia wydarzeń i terminów zadań dostarczane przez centrum powiadomień Nexus Home (Web Push, aplikacje natywne, e-mail) |
| Synchronizacja | CalDAV dla telefonu i programów (Thunderbird, Apple Kalendarz i Przypomnienia, DAVx5) |
| Import i eksport | import plików `.ics`, eksport kalendarza do `.ics` |

Miejsce w ekosystemie: korzysta z Nexus Mail (Stalwart, `jmap-client`), tożsamości (`nexus-identity`), powłoki (`nexus-design`), platformy (`nexus-platform`); dostarcza danych Nexus Search (dokumenty indeksu), centrum powiadomień (przypomnienia), Nexus One (notatki panelu bocznego, karta „Następne” nowej karty) i Nexus Contacts (uczestnicy z książki adresowej — kierunek odwrotny: Calendar czyta podpowiedzi z Contacts).

## 2. Stan wyjściowy (inwentarz, ścieżki sprawdzone 2026-10-03)

### 2.1 Nexus Mail: kalendarz i kontakty (kod Nexus Mail 1.0)

| Element | Ścieżka | Fakty |
|---|---|---|
| Klient kalendarza i zadań | `nexus-mail/packages/jmap-client/src/calendars.ts` (196 wierszy), klasa `CalendarApi` | metody `calendars`, `events(after, before, calendarId)` z `expandRecurrences: true` (serwer rozwija powtórzenia), `tasks` (filtr `@type: Task` po stronie klienta, skan do 1000 obiektów), `save(event, id, invite)` z `sendSchedulingMessages`, `update` (częściowa aktualizacja), `respond` (iTIP REPLY przez `participants/<id>/participationStatus`), `remove`; 3 testy w `calendars.test.ts` |
| Zgodność Stalwarta z JSCalendar | jak wyżej, komentarze w typie `CalendarEvent` | Stalwart 0.16.24 realizuje JSCalendar 2.0: jedno `recurrenceRule` (odrzuca `recurrenceRules` z RFC 8984), uczestnicy przez `calendarAddress` i `organizerCalendarAddress` (ignoruje `sendTo`); odwołanie `/created/*/id` w tej samej paczce odrzucane (`invalidResultReference`) — `docs/plan-f8.md` |
| Zadania | `docs/plan-f8.md` sekcja „Zadania”; `PROGRESS.md`, wiersz o kalendarzu i kontaktach | sesja nie ogłasza `urn:ietf:params:jmap:tasks`, ale `CalendarEvent/set` przyjmuje `@type: Task` z `due` i `progress`; zmiana stanu tylko częściową aktualizacją |
| Notatki | `nexus-mail/packages/jmap-client/src/notes.ts` (119 wierszy), klasa `NotesApi`, stała `NOTES_MAILBOX = 'Notes'` | notatka = wiadomość `text/plain` w skrzynce `Notes` (zakładanej przy pierwszym użyciu), `subject` = tytuł; edycja = nowa wiadomość + `destroy` poprzedniej w jednym żądaniu (identyfikator JMAP zmienia się przy każdej edycji) |
| Rozbieżność dokumentacji | `docs/adr/0015-notatki.md` | ADR-0015 przyjmuje notatki jako pliki `*.note.html` w JMAP FileNode; kod (`notes.ts`, `tests/e2e/notes.spec.ts`) realizuje wariant folderu IMAP `Notes`. Model domenowy `packages/domain/notes` z ADR-0015 nie istnieje (`packages/domain/src`: `compose`, `html`, `search`, `sieve`) |
| Rozbieżność dokumentacji | `docs/adr/0002-protokoly-klientow-jmap.md` | ADR-0002 zakłada zadania jako VTODO przez CalDAV i klienta `packages/jmap-client/caldav`; katalog nie istnieje, zadania idą przez JMAP `Task` (sprawdzone E2E) |
| Rozbieżność dokumentacji | `docs/plan-f8.md` krok 2 | rozwijanie RRULE i iTIP w `packages/domain` — niezrealizowane; rozwija serwer (`expandRecurrences`), iTIP obsługuje Stalwart |
| Panele webmaila | `nexus-mail/apps/web/src/components/agenda-panel.tsx` (217), `tasks-panel.tsx` (149), `notes-panel.tsx` (136), testy `*.test.tsx`; montowane w `mail-app.tsx` | Next.js 16.3.7, React 19.3.0; panel „Kalendarz” (tydzień, dodawanie, usuwanie, przyciski „Przyjmij”/„Odrzuć”), „Zadania”, „Notatki” jako okna dialogowe webmaila |
| Push | `mail-app.tsx` stała `COLLABORATION_TYPES = ['CalendarEvent', 'Calendar', 'ContactCard', 'AddressBook']`; `packages/jmap-client/src/push.ts` | SSE z BFF odświeża panele po zmianie z innego urządzenia (JMAP push, opóźnienie 0,3–0,45 s) |
| BFF | `docs/adr/0021-uwierzytelnianie-klientow-web.md`, `nexus-mail/packages/bff/src`, `apps/web/src/app/jmap/[[...path]]` | sesja w ciasteczku `__Host-nm_session`, tokeny w Valkey (AES-256-GCM), proxy JMAP pod tą samą domeną, CSRF przez `X-Requested-With: nexus` |
| E2E | `nexus-mail/tests/e2e/calendar.spec.ts` (3 testy), `invitations.spec.ts` (1), `notes.spec.ts` (1) | na żywym Stalwarcie; zaproszenie do konta na tym samym serwerze z `CalendarEventNotification` i odpowiedzią do organizatora (`BLOCKERS.md`: rozwiązane 2026-09-30) |
| Plan Stalwarta | `nexus-mail-server/packages/stalwart-plan/src/plan.ts`; `packages/stalwart-client/src/client.ts` `SUSPENDED_PERMISSIONS` (`calendarAlarmsSend`, `calendarSchedulingSend`) | plan nie konfiguruje planowania kalendarza (wartości domyślne Stalwarta: `autoAddInvitations` = false, wymóg DMARC); webhook Stalwarta przesyła wyłącznie zdarzenia kolejki, dostarczenia i SMTP (`WEBHOOK_EVENTS`) |
| DNS | `nexus-mail-server/packages/dns-zone/src/records.ts` | rekordy SRV `_caldavs._tcp`, `_carddavs._tcp` i TXT `path=/.well-known/caldav` |

### 2.2 Nexus AI (kod Nexusa AI 1.0)

| Element | Ścieżka | Fakty |
|---|---|---|
| API modułu | `backend/nexus/api/modules/kalendarz.py` (234), prefiks `/api/kalendarz` | `GET /kalendarze`, `GET/POST /wydarzenia`, `PATCH/DELETE /wydarzenia/{calendar_id}/{name}`, `GET /oczekujace`, `POST /oczekujace/{id}/zatwierdz` i `/odrzuc` (usunięcia proponowane przez agenta, rodzaj `kalendarz_usun` w `oczekujace`), `POST /zaplanuj` (rozmowa z agentem), `GET /synchronizacja` (adres CalDAV, tylko Pro i Grupa) |
| Klient CalDAV | `backend/nexus/calendar.py` (539), klasa `CalendarClient` | CalDAV Nextcloud (`/remote.php/dav/calendars/<user>/`), `icalendar`, `defusedxml`; identyfikator wydarzenia `<kalendarz>/<plik>.ics`; izolacja kont przedrostkiem kolekcji `konto-<owner>-` w koncie technicznym (`przedrostek_konta`) albo własne konto Nextcloud klienta z planem z synchronizacją (`chmura_konta.konto_chmury`); tylko VEVENT (bez VTODO); strefa `kalendarz_timezone = "Europe/Warsaw"` (`config.py:234`) |
| Narzędzia agenta | `backend/nexus/tools/kalendarz.py` (191): `calendar_list`, `calendar_create`, `calendar_update`, `calendar_delete` | |
| Nexus One | `backend/nexus/api/modules/nexus_one.py` `GET /api/nexus-one/kalendarz/nastepne` (zakres `nexus.calendar.write`, plan płatny wymagany przez `wymagaj_uslugi`) | do 3 wydarzeń dnia + `pozostale_dzis`; karta „Następne” nowej karty (`nexus-one-1/docs/architecture/integracja-nexus.md`, etap integracji z API Nexusa) |
| Zakresy OIDC | `backend/nexus/oidc/klienci.py` `ZAKRESY` | istnieje `nexus.calendar.write` (odbiorca `nexus-api`) |
| Usunięcie konta | `backend/nexus/usuwanie_konta.py:233` `_usun_kalendarze` | kasuje kalendarze konta w Nextcloud |
| Interfejs | `frontend/src/modules/kalendarz/` (`KalendarzPage.tsx` 637, `EventDialog.tsx` 294, `grid.ts` 148, `PanelBoczny.tsx` 155, `api.ts` 73, `index.tsx` 14) | React 19 + Vite 8; siatka tygodnia i miesiąca, okno wydarzenia, kolumna boczna z podpowiedziami dla agenta |
| Testy | `backend/tests/test_biuro_kalendarz.py` (10 testów) | |

### 2.3 Nexus One (linia 1, dziś `<katalog repozytoriów>/nexus-one`)

| Element | Ścieżka | Fakty |
|---|---|---|
| Łatka panelu | `nexus-one-browser/patches/0011-nexus-sidebar-panel.patch` (329 wierszy) | rejestracja wpisu panelu, akcji, skrótów `Alt+Shift+K/S`, konsumenta OAuth `kNexusCloud` |
| Decyzja | `docs/adr/0038-sidebar-modules.md` | notatki = pliki Markdown w folderze `Nexus/Notatki` w Nexus Cloud, zapis = nowa wersja pliku |
| Kod notatek | `nexus-one-browser/nexus/browser/ui/webui/sidebar/nexus_sidebar_page_handler.cc` (`ListNotes`, `ReadNote`, `SaveNote`; stałe `kRootFolder = "Nexus"`, `kNotesFolder = "Notatki"`, `kNoteExtension = ".md"`, `kMaxBodyBytes = 4 MiB`), interfejs `nexus_sidebar.mojom` (wiersze 99–104), interfejs WebUI `nexus/browser/resources/sidebar/sidebar_app.ts` | wywołania `v1/nodes/...` usługi `nexus-cloud` — wycofanej przez `docs/adr/0042-danaco-nexus-integration.md`; łatka 0011 wymaga przełączenia na API Nexusa (`PROGRESS.md`: test `sidebar-panel` opiera się na wycofywanych usługach); brak operacji usunięcia notatki w Mojo |
| Integracja | `docs/architecture/integracja-nexus.md` 4.5 | po przełączeniu: WebDAV Nextcloud konta klienta (`POST /api/nexus-one/chmura/dostep`) |

Wniosek: produkcyjny magazyn notatek panelu nie istnieje jeszcze w Nextcloud Nexusa (przełączenie na chmurę Nexusa nieukończone); jeżeli wejdzie przed `nexus-calendar`, notatki będą w Nextcloud w `Nexus/Notatki/*.md` konta klienta. Migracja obejmuje oba przypadki (rozdział „Migracja notatek z panelu Nexus One”).

## 3. Rozstrzygnięcia projektowe

| Nr | Decyzja | Uzasadnienie | Odrzucone warianty |
|---|---|---|---|
| Decyzja 1 | Zadania = JSCalendar `Task` w kalendarzach Stalwarta przez JMAP (`CalendarEvent/*` z `@type: Task`); CalDAV VTODO wyłącznie dla klientów zewnętrznych | działa i ma E2E (`calendar.spec.ts`, test „adds, completes and removes a task”); jeden kanał klienta | VTODO przez CalDAV w kliencie Nexus (ADR-0002) — drugi protokół w kliencie, klient `caldav` nigdy nie powstał |
| Decyzja 2 | Notatki = wiadomości w skrzynce IMAP `Notes` konta Stalwarta (wariant zrealizowany w `notes.ts`), z trwałym identyfikatorem w nagłówku `X-Universally-Unique-Identifier` i oznaczeniem `X-Uniform-Type-Identifier: com.apple.mail-note`; treść `multipart/alternative`: `text/plain` (źródło Markdown) + `text/html` (render sanityzowany) | jeden magazyn z pocztą i kalendarzem; zgodność z Apple Notatki i z klientami IMAP; trwały identyfikator dla API i Nexus One mimo niezmienności wiadomości JMAP | FileNode `*.note.html` (ADR-0015) — niezrealizowany, brak zgodności z Apple Notatki; Markdown w Nextcloud (ADR-0038 Nexus One) — drugi magazyn, sprzeczny z `docs/architecture/overview.md`, rozdział „Identyfikatory składników”. Nowe ADR w `nexus-calendar` zastępuje ADR-0015 Nexus Mail |
| Decyzja 3 | Aplikacja webowa mówi JMAP przez własny BFF zbudowany na bibliotece `@nexus/bff` (`docs/architecture/mail.md`, decyzja „`packages/bff` i `packages/sync` są bibliotekami publikowanymi”, krok „Publikacja @nexus/bff”: `createBff({issuer, clientId, audience, scopes})`, sesja serwerowa w Valkey z prefiksem `calendar:`, CSP, CSRF, proxy JMAP z tokenem odbiorcy `nexus-mail` uzyskanym parametrem `resource`, RFC 8707), z push SSE i repliką IndexedDB z biblioteki `@nexus/sync` (`docs/architecture/mail.md`, krok „Uogólnienie packages/sync do JmapTypeBackend<T>”: `SyncEngine` z `JmapTypeBackend<T>` dla `CalendarEvent` i notatek, kolejka offline, reguły konfliktów z kroku „Silnik offline @nexus/jmap-sync”); REST `/api/calendar/v1/` obsługuje klientów zewnętrznych wobec aplikacji (Nexus One, Home, Mail, Search, aplikacje natywne) i funkcje serwerowe (przypomnienia, odnośniki publiczne, import, dokumenty wyszukiwania) | kod paneli i `jmap-client` już tak działa; brak dublowania synchronizacji; jedna implementacja sesji i jeden silnik offline w ekosystemie (`docs/architecture/mail.md`, decyzja „`packages/bff` i `packages/sync` są bibliotekami publikowanymi”: „`docs/architecture/calendar.md` nie kopiuje kodu, tylko przypina wersję pakietu”) | wyłącznie REST — utrata push i synchronizacji przyrostowej, przepisywanie działających paneli; własna kopia kodu BFF w `nexus-calendar` — odrzucona w `docs/architecture/mail.md`, decyzja „`packages/bff` i `packages/sync` są bibliotekami publikowanymi” (dwie implementacje sesji) |
| Decyzja 4 | Usługa API w TypeScript (NestJS 11, `pg`), aplikacja webowa Next.js 16 + React 19 | ten sam stos co `nexus-mail-server/apps/control-plane` (NestJS 11, `pg`) i webmail; bezpośrednie użycie `@nexus/jmap-client` | FastAPI (stos Nexus AI) — wymagałby drugiego klienta JMAP w Pythonie |
| Decyzja 5 | Dostęp usługi API do Stalwarta: klucz API konta usługowego `svc-calendar-api` z prawem zapisu ograniczonym do typów kalendarza, zadań i notatek (`docs/architecture/mail.md`, rozdział „Protokoły standardowe”), `allowedIps` = `127.0.0.1`; konto docelowe API wyznacza z `sub` zweryfikowanego tokenu (`GET /api/mail/v1/internal/stalwart-accounts/{sub}`, pamięć podręczna ≤ 5 min), a przed operacją na cudzym kalendarzu sprawdza `myRights` udostępnienia | Stalwart jest wspólnym magazynem (`docs/architecture/mail.md`, decyzja „Stalwart jest wspólnym magazynem”), a Calendar — właścicielem swoich typów; brak haseł użytkowników; ten sam mechanizm co w decyzji „Dostęp procesów w tle bez tokenu użytkownika” | wymiana tokenu RFC 8693 — zarezerwowana dla usług Premium (`docs/architecture/overview.md`, załącznik „Uwierzytelnianie między usługami”, krok „Wymiana tokenu RFC 8693” planu tożsamości); przekazywanie tokenu klienta wprost do Stalwarta (zła wartość `aud`) |
| Decyzja 6 | Dostęp procesów w tle (przypomnienia, śledzenie zmian, dokumenty wyszukiwania, eksport konta) bez tokenu użytkownika — **rozstrzygnięte przez `docs/architecture/mail.md` (decyzje „Zdarzenia ze Stalwarta bez osobnego procesu mostu” i „Konta systemowe jako interfejsy dla innych składników”, krok „Środowiska planu production, test, przedsionek w stalwart-plan”, wariant (a))**: klucze API kont usługowych Stalwarta tylko do odczytu, ten sam mechanizm co `svc-mail-events`: `svc-calendar-reminders` (`Calendar/get`, `CalendarEvent/get`, `CalendarEvent/changes`, `Email/get` i `Email/changes` dla skrzynki `Notes`) dla procesu `worker` `nexus-calendar` oraz `svc-contacts-indexer` (`AddressBook/get`, `ContactCard/get`, `ContactCard/changes`) dla procesu `worker` `nexus-contacts`; `allowedIps` = `127.0.0.1`; pliki 0600 przez `LoadCredential` konta składnika (`nexus-calendar`, `nexus-contacts`); test `stalwart-permissions` w `nexus-mail`; klucz `svc-calendar-reminders` obejmuje także `CalendarEventNotification/get` i `/changes` (zaproszenia przychodzące). Zapis (migracja, eksport) nie idzie tymi kluczami: eksport tylko czyta, migracja ma osobne konto usługowe z prawem zapisu aktywne wyłącznie w drugim oknie przełączenia migracji (poczta, kalendarze i MX `nexus.mail.pl`) (rozdział „Wymagania do planu Stalwarta (realizuje `mail`)”) | klucz tylko do odczytu, związany z adresem pętli zwrotnej, bez haseł użytkowników; zmiany z Thunderbirda i Apple wykrywane bez otwierania aplikacji | (b) przechowywany token odświeżania z `offline_access` — wygasa po wylogowaniu, rozszerza przechowywane sekrety; (c) przetwarzanie tylko obiektów zapisanych przez API — gubi zmiany z klientów CalDAV/CardDAV |
| Decyzja 7 | Przypomnienia dostarcza `notifier` (rozwiązanie „Powiadomienia w ekosystemie Nexus”) na podstawie zdarzeń `calendar.event.reminder_due` i `calendar.task.due` (nazwy z rejestru `docs/adr/0004-shared-data-and-sync.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”, i katalogu `docs/adr/0007-notifications.md`); wysyłka alarmów e-mail przez Stalwart (`calendarAlarmsSend`) wyłączona dla kont Nexus w planie Stalwarta | jeden kanał powiadomień i preferencje użytkownika (`docs/architecture/overview.md`, rozdział „Reguła „Free bez AI”” i załącznik „Kontrakty wspólne — treść pełna”) | podwójne powiadomienia (Stalwart + notifier) |
| Decyzja 8 | Zaproszenia: planowanie Stalwarta (iTIP wewnętrzny, iMIP do adresów zewnętrznych); `autoAddInvitations` zostaje `false`, zaproszenia przychodzące czytane z `CalendarEventNotification` i pokazywane do decyzji | bezpieczeństwo (brak automatycznego dopisywania od niezweryfikowanych nadawców) | `autoAddInvitations: true` — ryzyko spamu kalendarzowego |
| Decyzja 9 | Jedynym nadawcą `calendar.*` jest proces `worker` repozytorium `nexus-calendar` (moduły `calendar-events`, `reminders`) i proces `api`; zmiany danych wykrywa wyłącznie śledzenie `*/changes` JMAP, niezależnie od kanału zapisu (API, aplikacja webowa, Thunderbird, Apple, webmail); API nie publikuje zdarzeń zmian danych, tylko zdarzenia własnych operacji (`calendar.import.completed`, `calendar.calendar.shared`, `calendar.calendar.unshared`, `calendar.premium_extension.*`) przez ten sam `event_outbox` | jedno źródło bez duplikatów; ACL szyny `docs/adr/0004-shared-data-and-sync.md`, rozdział „Instancje i środowiska” (prawo `XADD` tylko do `nexus:events:calendar`); rejestr `docs/adr/0004-shared-data-and-sync.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”, wskazuje nadawcę `nexus-calendar`, `docs/adr/0004-shared-data-and-sync.md`, decyzja „Zdarzenia Stalwarta publikują właściciele typów” — przegląd `*/changes` w `nexus-calendar` (krok „Proces worker”) | moduł `events` `control-plane` (`docs/architecture/mail.md`, decyzja „Zdarzenia ze Stalwarta bez osobnego procesu mostu” — publikuje wyłącznie `mail.*`) — nadawca spoza właściciela typu, brak prawa zapisu do strumienia; publikacja przez API i przez śledzenie zmian jednocześnie — duplikaty |
| Decyzja 10 | Domyślny kalendarz „Kalendarz”, lista zadań „Zadania” i skrzynka `Notes` zakładane leniwie i idempotentnie przy pierwszym żądaniu użytkownika do API albo aplikacji (`Calendar/get` — brak — `Calendar/set`; `Mailbox/query` po nazwie — brak — `Mailbox/set`), z blokadą doradczą Valkey `calendar:provision:<sub>` na 30 s. Konto Stalwarta istnieje wcześniej — zakłada je `nexus-mail` po `identity.account.created` bez adresu (`docs/architecture/mail.md`, decyzja „Konto Stalwarta dla każdego konta Nexus Home”, krok „Konta Stalwarta dla wszystkich kont Nexus Home”); gdy żądanie wyprzedzi założenie konta (brak wiersza `stalwart_accounts`), API odpowiada `503 usluga-niedostepna` z `retry_after_seconds: 5` i `dependency: "mail"` (katalog `docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”), a aplikacja webowa pokazuje „Przygotowujemy kalendarz…” i ponawia | jeden mechanizm dla wszystkich kont, także bez adresu e-mail; odporne na kolejność zdarzeń i na utratę zdarzenia | konsumpcja `mail.mailbox.created` (`docs/architecture/mail.md`, decyzja „Zakładanie obiektów domyślnych”, grupa `calendar.provisioning`) — zdarzenie nie powstaje u użytkownika bez adresu, więc i tak potrzebne byłoby zakładanie leniwe; dwa mechanizmy dla jednego skutku. Konsumpcja `mail.account.provisioned` — typ odrzucony w `docs/architecture/mail.md`, decyzja „Zakładanie obiektów domyślnych” |

## 4. Repozytorium `nexus-calendar` i moduły

```
nexus-calendar/
├── apps/
│   ├── web/                    Next.js 16, React 19: widoki kalendarza, zadań i notatek, BFF (/api/calendar/v1/auth/*, /api/calendar/v1/jmap/*), osadzenie w powłoce Nexus Home
│   ├── api/                    NestJS 11: REST /api/calendar/v1/ (port publiczny przez Caddy) i trasy usługowe (port wewnętrzny), OpenAPI 3.1, weryfikacja tokenów (JWKS nexus-identity), klucz usługowy Stalwarta (decyzja „Dostęp usługi API do Stalwarta kluczem konta usługowego”), problem+json
│   └── worker/                 proces w tle, jedna instancja z dzierżawą w Valkey; moduły:
│                                 calendar-events    — śledzenie zmian JMAP (CalendarEvent/changes, Calendar/changes, Email/changes w Notes) wyzwalane push JMAP, publikacja calendar.* (decyzja „Jedyny nadawca zdarzeń `calendar.*`”)
│                                 reminders          — harmonogram przypomnień, calendar.event.reminder_due, calendar.task.due
│                                 account-lifecycle  — grupa calendar.events: identity.account.export_requested (część eksportu .ics, .md, notes.json), identity.account.deleted (usunięcie danych pomocniczych i potwierdzenie receipts)
│                                 outbox-relay       — przekaźnik event_outbox → nexus:events:calendar (biblioteka @nexus/events, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Biblioteka szyny”)
├── packages/
│   ├── calendar-domain/        model wydarzenia i zadania (typy JSCalendar 2.0 Stalwarta), obliczanie wystąpień alertów, edycja „to wystąpienie / ta i następne / cała seria”, konwersja ICS ↔ JSCalendar przez CalendarEvent/parse
│   ├── notes-domain/           model notatki, budowa i rozbiór wiadomości notatki (nagłówki Apple, Markdown ↔ HTML, obrazy cid:, sanityzacja), testy round-trip
│   ├── calendar-api-contract/  schemat OpenAPI i typy TS klienta REST (publikowany pakiet dla nexus-one, nexus-home, nexus-mail)
│   └── migration/              narzędzie migracji (CLI nexus-calendar-migrate): CalDAV Nextcloud → Stalwart, notatki panelu (Nextcloud WebDAV / nexus-cloud) → Notes; tryb --sprawdz; wywoływane przez skrypt kalendarze-kontakty (migracja.09)
├── extensions/premium.json       deklaracja punktów rozszerzeń Premium (format docs/architecture/overview.md, załącznik „Punkty rozszerzeń Premium”); w artefakcie meta/premium-extensions.json
├── contracts/                  zdarzenia/calendar.*.v1.json (schematy data typów calendar.*), oczekiwania/*.json (szablon `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”, rozdział „Szablon (`repozytorium/wydania/repository-template/`)”)
├── migrations/                   migracje PostgreSQL bazy nexus_calendar z nagłówkiem fazy expand / contract / data (`docs/architecture/platform.md` część W)
├── nexus-release.toml          deklaracja składnika dla potoku platformy (część W): rodzaje service + web, próby dymne, kontrakty, migracje
├── tests/
│   ├── contract/               nagrane odpowiedzi Stalwarta 0.16.24 (JMAP), testy kontraktu REST, zestawy zgodności `docs/adr/0004-shared-data-and-sync.md` (conformance/service, account-deletion, account-export), test podglądów `docs/architecture/chat.md` (preview-contract)
│   ├── e2e/                    Playwright na żywym Stalwarcie (przeniesione calendar/invitations/notes.spec.ts), premium-free-guard.spec.ts generowany z extensions/premium.json
│   └── interop/                CalDAV: Thunderbird (maszyna linux), DAVx5 (maszyna android), Apple (urządzenie zewnętrzne)
├── deploy/                     jednostki systemd (konwencja `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Konwencje (wiążące dla 26 składników)”), fragment Caddy nexus-calendar.caddy
└── docs/adr/                   ADR aplikacji (rozstrzygnięcia projektowe z rozdziału „Rozstrzygnięcia projektowe”)
```

Katalogi `contracts/`, `migrations/` i plik `nexus-release.toml` wynikają z szablonu repozytorium składowego `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”, rozdział „Szablon (`repozytorium/wydania/repository-template/`)”; `extensions/premium.json` i kroki kontroli jakości `nexus-contract check-events`, `nexus-contract check-extensions` — z szablonu wpięcia kontraktu `docs/adr/0004-shared-data-and-sync.md` (krok „Wpięcie kontraktu w szablon repozytorium”).

Zależności pakietowe (wersje przypięte dokładnie, aktualizacja przez PR z kontrolą jakości):

| Pakiet | Właściciel, krok | Użycie w `nexus-calendar` | Krok `calendar`, w którym jest potrzebny |
|---|---|---|---|
| `@nexus/jmap-client` | `docs/architecture/mail.md`, krok „Publikacja @nexus/jmap-client w rejestrze pakietów platformy” | `CalendarApi`, `NotesApi`, `push`, moduł `changes-feed` (`docs/adr/0004-shared-data-and-sync.md`, decyzja „Zdarzenia Stalwarta publikują właściciele typów”) w `api` i `worker` | krok „ADR rozstrzygnięć projektowych, wersje bibliotek, kontrakt OpenAPI 3.1” |
| `@nexus/bff` | `docs/architecture/mail.md`, krok „Publikacja @nexus/bff” | BFF aplikacji webowej (`apps/web`, trasy `/api/calendar/v1/auth/*`, `/api/calendar/v1/jmap/*`): `createBff({issuer, clientId: "nexus-calendar-web", audience: "nexus-calendar", scopes})`, sesja w Valkey z prefiksem `calendar:`, proxy JMAP z tokenem odbiorcy `nexus-mail` (`resource`, RFC 8707) | krok „Rdzeń API i BFF” (BFF i sesja w testach integracyjnych), krok „Aplikacja webowa” (aplikacja webowa) |
| `@nexus/sync` | `docs/architecture/mail.md`, krok „Uogólnienie packages/sync do JmapTypeBackend<T>” | tryb offline aplikacji webowej: `SyncEngine` z `JmapTypeBackend<CalendarEvent>` i backendem notatek, IndexedDB z przestrzenią na typ, kolejka offline; konflikty notatek według `docs/adr/0004-shared-data-and-sync.md`, decyzja „Klient offline: kopia serwera rozstrzyga” (`onConflict("interactive")` w edytorze, `onConflict("background")` przy odtwarzaniu kolejki) | krok „Aplikacja webowa” |
| `@nexus/events` | `docs/adr/0004-shared-data-and-sync.md`, krok „events-ts” | outbox, przekaźnik, konsumenci grup | krok „Proces worker” |
| `@nexus/app-contract` | `docs/adr/0004-shared-data-and-sync.md`, kroki „nexus-contract check-extensions”, „Generator testu E2E warstwy 4 i pomocnik loginAsFreeUser”, „Strażnik wyjścia HTTP (warstwa 5)” i „Zestaw zgodności conformance/service szkieletu usługi” | CLI `nexus-contract`, zestawy `conformance/*`, strażnik wyjścia HTTP, generator testu warstwy 4 | krok „Repozytorium nexus-calendar z szablonu” |
| `@nexus/design-shell`, `@nexus/design-react` | `docs/architecture/design.md`, kroki „@nexus/design-shell” i „@nexus/design-styles + @nexus/design-react” | powłoka Nexus Home, komponent slotu punktów rozszerzeń, komponenty i tokeny | kroki „Aplikacja webowa” i „Punkty rozszerzeń Premium” |
| `@nexus/identity-client`, `@nexus/entitlements` | `docs/architecture/identity.md`, krok „Pakiety klienckie nexus-identity-client”; `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, krok „Biblioteka @nexus/entitlements” | weryfikacja JWT; odczyt limitu i zużycia `storage.bytes` przed zapisem obrazu (rozdział „Bezpieczeństwo i limity Free”) | kroki „Rdzeń API i BFF” i „Notatki” |

Gdy kroki „Publikacja @nexus/bff” albo „Uogólnienie packages/sync do JmapTypeBackend<T>” planu `mail` nie są gotowe na starcie kroków „Rdzeń API i BFF” lub „Aplikacja webowa”, `nexus-calendar` przypina wersję przedpremierową pakietu z rejestru (`0.x`), nie kopiuje kodu (`docs/architecture/mail.md`, decyzja „`packages/bff` i `packages/sync` są bibliotekami publikowanymi”). Nowe biblioteki do potwierdzenia w kroku „Repozytorium nexus-calendar z szablonu” planu (wersje z rejestru npm): renderer Markdown i sanityzator HTML po stronie serwera (dziś webmail sanityzuje HTML według ADR-0020 — użyć tej samej biblioteki).

## 5. Interfejsy

### 5.1 API REST `/api/calendar/v1/`

Trasy powłoki w BFF (`docs/architecture/overview.md`, załącznik „Rejestr aplikacji”, `docs/adr/0008-design-system-and-navigation.md`, rozdział „Powłoka Nexus Home — kontrakt”): `GET /api/calendar/v1/shell/context`, `PATCH /api/calendar/v1/shell/preferences`, `GET /api/calendar/v1/shell/suggest` (podpowiedzi Nexus Search przez `GET /api/search/v1/internal/accounts/{sub}/suggest`), `GET /api/calendar/v1/shell/avatar`, `POST /api/calendar/v1/auth/logout`; pomocniki `nexus-api-contracts` / `@nexus/api-contracts`; klient `nexus-calendar-service` z zakresami `nexus.home.internal` i `nexus.search.internal`; zależność od kroków „Kontekst powłoki i API wewnętrzne powłoki” planu `home` i „@nexus/design-shell” planu `design`.

Konwencje z `docs/architecture/overview.md`, rozdział „Reguła „Free bez AI”” i załącznik „Kontrakty wspólne — treść pełna”, i szkieletu usługi `docs/adr/0004-shared-data-and-sync.md`, rozdział „Wymagania dla usług Premium jako dostawców działań” (wszystkie obowiązki szkieletu usługi): JSON, błędy RFC 9457 z `type` = `danaco-nexus.pl/problemy/<kod>`, kursor (`cursor`, `limit` domyślnie 50, ≤ 200, odpowiedź `{items, next_cursor}`), czasy ISO 8601 UTC z `Z` (wydarzenia dodatkowo z `time_zone` IANA i czasem lokalnym), identyfikatory bytów JMAP = identyfikatory Stalwarta, identyfikatory notatek i bytów PostgreSQL = UUIDv7. Zmiany z kontrolą współbieżności: `ETag`/`If-Match` (dla JMAP: stan obiektu z `updated`; dla notatek: identyfikator blobu wiadomości). Zakresy (rozstrzygnięcie „Tokeny”): `nexus.calendar.write` (odczyt i zapis), `nexus.calendar.read` (odczyt), wewnętrzny `nexus.calendar.internal` (klienci `nexus-search-service` — `search-documents`, `nexus-home-service` — `notification-previews`, kontrakt `docs/adr/0007-notifications.md`); brak zakresu dla `/public/*`.

Dwa nasłuchy procesu `api` (tabela w rozdziale „Porty składnika”): port publiczny `+2` — trasy z tokenem użytkownika przez Caddy i `/health/*` (Caddy ich nie wystawia); port wewnętrzny `+1` (`127.0.0.1`, poza Caddy) — trasy usługowe `/api/calendar/v1/internal/*` i `/metrics`; token usługowy jest drugą warstwą, nie jedyną.

| Metoda | Trasa | Opis | Zakres |
|---|---|---|---|
| GET | `/calendars` | kalendarze i listy zadań konta (własne i udostępnione), z prawami | `nexus.calendar.read` |
| POST | `/calendars` | nowy kalendarz (`name`, `color`, `kind`: `events` albo `tasks`) | `nexus.calendar.write` |
| PATCH | `/calendars/{calendar_id}` | nazwa, kolor, widoczność, domyślny | `nexus.calendar.write` |
| DELETE | `/calendars/{calendar_id}` | usunięcie kalendarza z zawartością (wymaga `confirm=true`) | `nexus.calendar.write` |
| GET | `/calendars/{calendar_id}/shares` | lista udostępnień (`shareWith` JMAP) | `nexus.calendar.read` |
| PUT | `/calendars/{calendar_id}/shares/{principal}` | udostępnienie kontu Nexus (`principal` = adres e-mail konta, rozwiązywany przez `Principal/query`), prawa `read`/`write` | `nexus.calendar.write` |
| DELETE | `/calendars/{calendar_id}/shares/{principal}` | cofnięcie udostępnienia | `nexus.calendar.write` |
| POST | `/calendars/{calendar_id}/public-links` | odnośnik publiczny ICS tylko do odczytu; odpowiedź zawiera adres z tokenem (pokazany raz) | `nexus.calendar.write` |
| DELETE | `/public-links/{link_id}` | unieważnienie odnośnika | `nexus.calendar.write` |
| GET | `/public/{token}.ics` | kanał ICS kalendarza (bez uwierzytelnienia, limit żądań) | — |
| GET | `/calendars/{calendar_id}/export.ics` | eksport kalendarza do ICS | `nexus.calendar.read` |
| POST | `/imports` | import pliku `.ics` (multipart) do wskazanego kalendarza; odpowiedź `202` z `import_id` | `nexus.calendar.write` |
| GET | `/imports/{import_id}` | stan importu (liczba przyjętych, pominiętych, błędy) | `nexus.calendar.read` |
| GET | `/events` | wydarzenia w przedziale `after`–`before` (rozwinięte wystąpienia), filtr `calendar_id`, `q` (tytuł) | `nexus.calendar.read` |
| GET | `/events/{event_id}` | wydarzenie (z `recurrence_id` dla wystąpienia) | `nexus.calendar.read` |
| POST | `/events` | nowe wydarzenie; `invite: true` wysyła zaproszenia (`sendSchedulingMessages`) | `nexus.calendar.write` |
| PATCH | `/events/{event_id}` | zmiana; `scope`: `occurrence`, `following`, `series`; `If-Match` | `nexus.calendar.write` |
| DELETE | `/events/{event_id}` | usunięcie (`scope` jak wyżej); organizator z uczestnikami — iTIP CANCEL | `nexus.calendar.write` |
| POST | `/events/{event_id}/rsvp` | odpowiedź na zaproszenie: `accepted`, `declined`, `tentative` | `nexus.calendar.write` |
| GET | `/invitations` | zaproszenia przychodzące (`CalendarEventNotification`) | `nexus.calendar.read` |
| POST | `/invitations/{notification_id}/dismiss` | odrzucenie powiadomienia bez odpowiedzi | `nexus.calendar.write` |
| GET | `/availability` | wolny/zajęty kont Nexus (`principals:availability`) dla listy adresów i przedziału | `nexus.calendar.read` |
| GET | `/upcoming` | najbliższe wydarzenia z godziną do końca dnia lokalnego (`limit` ≤ 10, domyślnie 3) i `remaining_today`; następca `GET /api/nexus-one/kalendarz/nastepne` | `nexus.calendar.read` |
| GET | `/tasks` | zadania: filtr `status` (`open`, `completed`), `due_before`, `list_id`; sortowanie: otwarte, potem termin | `nexus.calendar.read` |
| POST | `/tasks` | nowe zadanie (`title`, `due`, `time_zone`, `list_id`, `description`) | `nexus.calendar.write` |
| PATCH | `/tasks/{task_id}` | zmiana, w tym `progress`; zawsze częściowa aktualizacja JMAP | `nexus.calendar.write` |
| DELETE | `/tasks/{task_id}` | usunięcie | `nexus.calendar.write` |
| GET/POST/PUT/DELETE | `/notes…` | notatki — rozdział „API notatek — kontrakt dla Nexus One (`docs/architecture/one.md`, krok „Notatki panelu bocznego przez API nexus-calendar”) i Nexus Home” (w tym obrazy notatek) | `nexus.calendar.write` / `.read` |
| POST | `/premium-extension-events` | zdarzenie lejka `{extension_id, kind: viewed|activated, surface, session_id}` — `calendar.premium_extension.<kind>` (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”); `extension_id` spoza `extensions/premium.json` — `422 walidacja` | `nexus.calendar.read` |
| GET | `/sync-info` | adresy CalDAV (`/.well-known/caldav`, serwer, login) i odnośnik do haseł aplikacji (wydaje `mail`/`tozsamosc`) | `nexus.calendar.read` |

Trasy usługowe (port wewnętrzny, token `client_credentials` z `nexus-identity`; parametr `user_id` = `sub` właściciela danych):

| Metoda | Trasa | Opis | Zakres |
|---|---|---|---|
| GET | `/internal/search-documents?user_id=&since=&cursor=` | lista dokumentów konta od `since` (dziennik `search_changes`, 7 dni) albo pełna lista do przeindeksowania (bez `since`) | `nexus.calendar.internal` |
| GET | `/internal/search-documents/{document_id}?user_id=` | dokument indeksu w formacie pakietu `search-contract` (`docs/architecture/search.md`, krok „Pakiet kontraktu dla aplikacji”): `event:<jmap_id>`, `task:<jmap_id>`, `note:<uuid>`; wydarzenie powtarzalne jako jeden dokument; 404 albo 410, gdy element nie istnieje lub użytkownik stracił dostęp | `nexus.calendar.internal` |
| GET | `/internal/notification-previews/{object_id}?user_id=&kind=` | podgląd według kontraktu `docs/adr/0007-notifications.md` (schemat `notification-preview.schema.json`): `data.object_id` = `data.object_id` koperty zdarzenia; `kind` ∈ `event_reminder` (`calendar.event.reminder_due`), `task_due` (`calendar.task.due`), `invitation` (`calendar.invitation.received`), `calendar_shared` (`calendar.calendar.shared`). Odpowiedź 200: `{subject_id, user_id, actor, title, body, starts_at, sensitive, generated_at}` — `title` = tytuł wydarzenia lub zadania albo nazwa udostępnionego kalendarza (≤ 120 znaków Unicode, przycięty), `body` = `null` (bez opisu, miejsca i uczestników), `starts_at` = najbliższe wystąpienie ≥ teraz − 1 h (dla zadania: `due`), `actor` = organizator zaproszenia albo właściciel udostępnionego kalendarza (`display_name` ≤ 80, `user_id` dla konta Nexus), `sensitive` = `false`; `Cache-Control: no-store`; p95 ≤ 300 ms; brak dostępu `user_id` albo obiekt usunięty — `404 nie-znaleziono` (`notifier` wysyła wtedy tekst bez podglądu). Decyzję, czy podgląd pobrać (`preview_mode`), podejmuje `notifier` | `nexus.calendar.internal` (klient `nexus-home-service`) |
| GET | `/health/live`, `/health/ready?rodzaj=lekka\|ciezka` | kontrola zdrowia według `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Kontrakt gotowości i kontrole `doctor`” (rozstrzygnięcie „Kontrola stanu i metryki”): `live` — proces odpowiada, bez zależności; `ready` lekka — PostgreSQL, Valkey szyny, JWKS; `ready` ciężka — dodatkowo Stalwart `/health/live/ready`, opóźnienie konsumentów (`nexus_events_lag_seconds` > 300 s ostrzeżenie, > 1800 s `ok=false`), wiek najstarszego wpisu `event_outbox` (> 30 min `ok=false`), wpisy w `nexus:events:dead:calendar.*` (> 0 ostrzeżenie); odpowiedź `{skladnik: "calendar", wersja, kontrole: [...]}`, 503 przy `ok=false`; na porcie usługi każdego procesu | — (Caddy nie wystawia) |

Odpowiedzi błędów — wyłącznie typy katalogu `nexus-platform/contracts/problemy.json` (`docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”): `nie-znaleziono` (404, także dla cudzych bytów — 404 zamiast 403), `warunek-niespelniony` (412 z `current_etag`), `walidacja` (422), `za-duze` (413 z `max_bytes`), `typ-nieobslugiwany` (415), `brak-uprawnien` (403), `konto-nieaktywne` (401 po usunięciu konta), `limit-planu` (429 — obraz w notatce, rozdział „Bezpieczeństwo i limity Free”; rozszerzenia `limit_name`, `limit`, `used`, `requested`, `manage_url` według `docs/adr/0004-shared-data-and-sync.md` rozdział „Egzekwowanie” i decyzja 15), `usluga-niedostepna` (503 z `dependency: "mail"` przy niedostępnym Stalwarcie), `zbyt-wiele-zadan` (429 z `retry_after_seconds`), `klucz-idempotencji-uzyty` (422). `402 wymagany-premium` nie występuje — punkty rozszerzeń w Free nie wywołują sieci (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Kontrakt aplikacji Free”, podrozdział 15.2.1).

### 5.2 Protokoły standardowe

| Protokół | Kto mówi | Gdzie | Uwagi |
|---|---|---|---|
| JMAP Calendars (`urn:ietf:params:jmap:calendars`, `calendars:parse`, `principals`, `principals:availability`) | aplikacja webowa przez BFF, usługa API, proces `worker` | Stalwart (publikacja: `mail`) | JSCalendar 2.0 w wersji Stalwarta 0.16.24 |
| JMAP Mail (`urn:ietf:params:jmap:mail`) — tylko skrzynka `Notes` | jak wyżej | Stalwart | notatki |
| JMAP push (SSE przez BFF; WebSocket RFC 8887 w aplikacjach natywnych) | aplikacja webowa | Stalwart | typy `CalendarEvent`, `Calendar`, `Email` (filtr skrzynki `Notes` po stronie klienta) |
| CalDAV (RFC 4791, 6638 planowanie) | Thunderbird, Apple Kalendarz i Przypomnienia, DAVx5 | Stalwart, `/.well-known/caldav` + SRV `_caldavs._tcp` | hasła aplikacji albo OAUTHBEARER (ADR-0008 Nexus Mail — `tozsamosc`); `nexus-calendar` nie implementuje CalDAV, testuje zgodność |
| IMAP (folder `Notes`) | Apple Notatki, klienci IMAP | Stalwart | notatki |
| iTIP/iMIP (RFC 5546, 6047) | Stalwart | wewnętrznie i SMTP | |
| ICS (RFC 5545) | import, eksport, odnośniki publiczne | usługa API | |

### 5.3 Zdarzenia (`docs/architecture/overview.md`, załączniki „Koperta zdarzeń i publikacja” i „Katalog zdarzeń fundamentu”; `docs/adr/0004-shared-data-and-sync.md`, rozdział „Szyna zdarzeń na Valkey”)

Strumień nadawcy: `nexus:events:calendar` (użytkownik ACL Valkey `nexus_calendar` z prawem `XADD` wyłącznie do tego strumienia — `docs/adr/0004-shared-data-and-sync.md`, rozdział „Instancje i środowiska”, krok „Instancje szyny”). Publikacja wyłącznie przez tabelę `event_outbox` w bazie `nexus_calendar` (DDL `docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja”) i przekaźnik `outbox-relay` procesu `worker`. Koperta `docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja”, z polami opcjonalnymi (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Koperta (wiążąca)”): `source` = `nexus-calendar/worker` (moduły `calendar-events`, `reminders`) albo `nexus-calendar/api` (operacje API; rozstrzygnięcie „Koperta zdarzeń”), `subject` = `sub` właściciela danych, `data.object_id` = `<accountId>:<id JMAP>` dla bytów Stalwarta albo UUID notatki, `request_id` = `X-Request-Id` żądania API albo `null` dla zmian wykrytych w tle, `traceparent` przenoszony z żądania. Zasada treści: identyfikatory i metadane; **bez** tytułów, opisów, miejsc, uczestników, adresów, nazw kalendarzy i folderów, treści notatek (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Koperta (wiążąca)”, lista `forbidden-fields.json`). Typy dopisywane do `nexus-platform/contracts/zdarzenia/registry.json` przez PR (wpisy poniżej są gotowymi wierszami rejestru); schematy `data` w `contracts/zdarzenia/<type>.v1.json`.

Publikowane:

| Typ | Proces logiczny | `data.object_id` | `data` | Konsumenci (grupy, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Strumienie i grupy konsumentów”) |
|---|---|---|---|---|
| `calendar.event.created` / `calendar.event.updated` / `calendar.event.deleted` | `calendar-events` | `<accountId>:<eventId>` | `calendar_id`, `start`, `end`, `recurring` (bool) | `search.indexer`, `agents.triggers` (wyzwalacze `docs/architecture/agents.md`) |
| `calendar.event.reminder_due` | `reminders` | `<accountId>:<eventId>` | `occurrence_start`, `alert_id`, `fire_at`, `location_present` (bool), `important` (bool; JSCalendar `priority` 1–4 — wymaganie `docs/architecture/chat.md`) | `home.notifier` |
| `calendar.task.created` / `calendar.task.updated` / `calendar.task.completed` / `calendar.task.deleted` | `calendar-events` | `<accountId>:<taskId>` | `list_id`, `due`, `progress` | `search.indexer` |
| `calendar.task.due` | `reminders` | `<accountId>:<taskId>` | `due`, `fire_at`, `alert_id` (`null`, gdy zadanie bez alertu — wtedy `fire_at` = `due`) | `home.notifier` |
| `calendar.note.created` / `calendar.note.updated` / `calendar.note.deleted` | `calendar-events` | UUID notatki (trwały identyfikator z nagłówka `X-Universally-Unique-Identifier`, rozdział „Model danych notatki”) | `size_bytes`, `has_images` (bool) | `search.indexer` |
| `calendar.calendar.shared` / `calendar.calendar.unshared` | `api` | `<accountId>:<calendarId>` | `grantee_user_id`, `rights` (`read`, `write`; dla `.unshared` brak) | `home.notifier` (odbiorca udostępnienia), `search.indexer` (przeliczenie `acl` — `docs/architecture/search.md` tabela źródeł) |
| `calendar.invitation.received` | `calendar-events` | `<accountId>:<notificationId>` (`CalendarEventNotification`) | `event_id`, `start` | `home.notifier` |
| `calendar.invitation.replied` | `calendar-events` | `<accountId>:<eventId>` | `status` (`accepted`, `declined`, `tentative`), `participant_user_id` (`sub` konta Nexus odpowiadającego albo `null` dla uczestnika zewnętrznego) | `home.notifier` (organizator) |
| `calendar.import.completed` | `api` | `import_id` | `accepted`, `rejected` | `home.notifier` |
| `calendar.premium_extension.viewed` / `calendar.premium_extension.activated` | `api` | — | `extension_id`, `plan`, `surface`, `session_id`; w `activated` także `target` | `billing.funnel` (rozstrzygnięcie „Punkty Premium w aplikacjach Free”) |

Wpisy rejestru `docs/adr/0004-shared-data-and-sync.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”, dla `calendar.*` odpowiadają tej tabeli: `calendar.note.*` niesie `size_bytes` i `has_images` (bez nazwy folderu — treść użytkownika), `calendar.invitation.received` ma `data.object_id` = `<accountId>:<notificationId>`, `calendar.event.reminder_due` niesie `important` i `location_present` (podgląd pobiera `notifier` po `data.object_id` i `kind`).

Konsumowane (grupy w formacie `<id>.<rola>`, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Strumienie i grupy konsumentów”; idempotencja przez `processed_events` w bazie `nexus_calendar`, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Konsumpcja i idempotencja”):

| Typ | Strumień źródła | Grupa | Działanie |
|---|---|---|---|
| `identity.account.export_requested` `{export_id, deadline}` | `nexus:events:identity` | `calendar.events` | protokół eksportu `docs/adr/0004-shared-data-and-sync.md`, rozdział „Eksport (rozstrzygnięcie wiążące „Eksport danych”)” — rozdział „Cykl życia konta: usuwanie i eksport” |
| `identity.account.deleted` | `nexus:events:identity` | `calendar.events` | usunięcie danych pomocniczych funkcją `delete_user_data` i potwierdzenie `receipts` — rozdział „Cykl życia konta: usuwanie i eksport” |
| `billing.entitlements.changed` | `nexus:events:billing` | `calendar.events` | unieważnienie pamięci podręcznej limitów (`calendar.calendars`, `storage.bytes`) w `nexus-entitlements` |

Nie konsumowane: `billing.usage.threshold_reached` (stan licznika z migawki `GET /api/billing/v1/entitlements/{sub}`, rozdział „Bezpieczeństwo i limity Free”), `mail.mailbox.created` (zakładanie leniwe — decyzja „Domyślny kalendarz, lista zadań i skrzynka `Notes` zakładane leniwie”).

Wykrywanie zmian (moduł `calendar-events`, decyzja „Jedyny nadawca zdarzeń `calendar.*`”, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Źródła zdarzeń z magazynów, które nie publikują same” i decyzja „Osobna instancja szyny `danaco-nexus-valkey-events`”): moduł `changes-feed` z `@nexus/jmap-client` na `CalendarEvent/changes`, `CalendarEventNotification/changes` i `Email/changes` (skrzynka `Notes` i jej podfoldery, filtr `mailboxIds`); budzenie — subskrypcja push JMAP (`eventSourceUrl`, typy `CalendarEvent`, `CalendarEventNotification`, `Email`) dla kont aktywnych w ostatnich 30 dniach, odpytywanie co 60 s i po każdym zerwaniu połączenia (przy > 2000 połączeń na proces — wyłącznie odpytywanie, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Źródła zdarzeń z magazynów, które nie publikują same”). Dostęp do kont kluczem usługowym `svc-calendar-reminders` (decyzja „Dostęp procesów w tle bez tokenu użytkownika”). Stan `jmap_sync_state` zapisywany w tej samej transakcji co wpisy `event_outbox`.

## 6. Model danych

### 6.1 Magazyn prawdy — Stalwart (konto użytkownika)

| Byt | Obiekt JMAP | Klucz | Pola używane przez Nexus Calendar |
|---|---|---|---|
| Kalendarz / lista zadań | `Calendar` | `id` (Stalwart) | `name`, `color`, `isDefault`, `isSubscribed`, `isVisible`, `sortOrder`, `shareWith`, `myRights`; rodzaj listy zadań rozpoznawany po nazwie i właściwości `x` — **NIEZNANE — do decyzji**: Stalwart 0.16 nie ogłasza osobnego typu listy zadań; warianty: (a) zadania w dowolnym kalendarzu, listy = kalendarze z oznaczeniem w PostgreSQL (`task_lists`), (b) jeden kalendarz „Zadania”; rekomendacja (a) |
| Wydarzenie | `CalendarEvent` `@type: Event` | `id`, `uid` | `calendarIds`, `title`, `description`, `start`, `timeZone`, `duration`, `showWithoutTime`, `locations`, `recurrenceRule`, `recurrenceOverrides`, `participants` (`calendarAddress`, `roles`, `participationStatus`, `expectReply`), `organizerCalendarAddress`, `alerts` |
| Zadanie | `CalendarEvent` `@type: Task` | `id`, `uid` | `title`, `description`, `due`, `timeZone`, `progress`, `alerts` |
| Zaproszenie przychodzące | `CalendarEventNotification` | `id` | `event`, `changedBy`, `created` |
| Notatka | `Email` w `Mailbox` `Notes` (i podfolderach `Notes/<folder>`) | nagłówek `X-Universally-Unique-Identifier` (UUID), `id` JMAP zmienny | rozdział „Model danych notatki” |

### 6.2 Dane pomocnicze — PostgreSQL, baza `nexus_calendar` (klaster PostgreSQL platformy)

| Tabela | Klucz | Kolumny | Rola |
|---|---|---|---|
| `jmap_sync_state` | (`user_id`, `data_type`) | `state`, `updated_at` | ostatni przetworzony stan `CalendarEvent/changes`, `Email/changes` (Notes) |
| `reminder_schedule` | `id` UUIDv7; unikalny (`user_id`, `data.object_id`, `occurrence_start`, `alert_id`) | `user_id`, `object_kind` (`event`/`task`), `data.object_id`, `occurrence_start`, `fire_at`, `status` (`pending`, `published`, `cancelled`), `published_at` | harmonogram przypomnień, horyzont 14 dni, indeks (`status`, `fire_at`) |
| `public_links` | `id` UUIDv7; unikalny `token_hash` | `user_id`, `calendar_id`, `token_hash` (SHA-256), `created_at`, `revoked_at`, `last_used_at` | odnośniki ICS tylko do odczytu |
| `task_lists` | (`user_id`, `calendar_id`) | `created_at` | oznaczenie kalendarzy jako list zadań (wariant (a) z 1.6.1) |
| `imports` | `id` UUIDv7 | `user_id`, `calendar_id`, `status`, `accepted`, `rejected`, `errors` JSONB, `created_at`, `finished_at` | importy ICS (plik tymczasowy w `$TMPDIR` usługi, usuwany po imporcie) |
| `note_index` | (`user_id`, `note_uuid`) | `jmap_email_id`, `folder`, `updated_at`, `blob_id` | odwzorowanie trwałego UUID notatki na bieżący identyfikator JMAP (pamięć podręczna; odtwarzalna z nagłówków) |
| `search_changes` | `id` bigserial | `user_id`, `document_id`, `change` (`upsert`/`delete`), `changed_at` | dziennik zmian dla `GET /internal/search-documents` (retencja 7 dni) |
| `event_outbox` | `id` uuid (= `envelope.id`) | `stream`, `envelope` jsonb, `created_at`, `published_at`, `attempts`, `last_error`; indeks częściowy `event_outbox_pending` | outbox transakcyjny — DDL `docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja”; wpisy opublikowane usuwane po 7 dniach |
| `processed_events` | (`group_name`, `event_id`) | `processed_at` | idempotencja grupy `calendar.events` (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Konsumpcja i idempotencja”), czyszczenie po 8 dniach |
| `account_lifecycle_runs` | (`kind`, `operation_id`) | `kind` (`deletion`, `export`), `operation_id` (`deletion_id` albo `export_id`), `user_id`, `status`, `counts` jsonb, `sha256`, `completed_at` | wynik operacji cyklu życia konta; powtórne zdarzenie z tym samym `deletion_id` — bez ponownego skutku, powtórne `identity.account.export_requested` z tym samym `export_id` — ta sama część z tym samym skrótem (rozstrzygnięcia „Usunięcie konta” i „Eksport danych”); wiersz bez danych osobowych (`user_id` zastąpiony skrótem SHA-256 po usunięciu), usuwany po 30 dniach |

Harmonogram `reminder_schedule` prowadzi moduł `reminders` procesu `worker` (jednostka `danaco-nexus-calendar-worker`). Stan licznika przestrzeni czytany z `nexus-billing` (rozdział „Bezpieczeństwo i limity Free”).

## 7. Zależności 

Kolumna „Wymagane w kroku” podaje krok `calendar`, w którym interfejs jest potrzebny (kierunek „korzysta z”) albo dostarczany (kierunek „dostarcza dla”); krok drugiej strony — w kolumnie „Interfejs”.

| Składnik | Kierunek | Interfejs | Wymagane w kroku | Charakter |
|---|---|---|---|---|
| `mail` | korzysta z | Stalwart z planem Nexus Mail i katalogiem OIDC na stosie testowym i przedsionku (kroki „Środowiska planu production, test, przedsionek w stalwart-plan” i „Stos kontroli jakości”); wymagania z 1.8 w planie; klucze usługowe `svc-calendar-reminders` (decyzja „Dostęp procesów w tle bez tokenu użytkownika”) i `svc-calendar-api` (decyzja „Dostęp usługi API do Stalwarta kluczem konta usługowego”), trasa `GET /api/mail/v1/internal/stalwart-accounts/{sub}` (kroki „Środowiska planu production, test, przedsionek w stalwart-plan” i „Konta Stalwarta dla wszystkich kont Nexus Home”) | kroki „Rdzeń API i BFF” i „Proces worker” | twarda |
| `mail` | korzysta z | konto Stalwarta zakładane po `identity.account.created` bez adresu, ze skrzynką `Notes` (`docs/architecture/mail.md`, decyzja „Konto Stalwarta dla każdego konta Nexus Home”, krok „Konta Stalwarta dla wszystkich kont Nexus Home”) | krok „Rdzeń API i BFF” | twarda |
| `mail` | korzysta z | pakiet `@nexus/jmap-client` (`CalendarApi`, `NotesApi`, `push`, `changes-feed`) opublikowany w rejestrze (krok „Publikacja @nexus/jmap-client w rejestrze pakietów platformy”) | krok „ADR rozstrzygnięć projektowych, wersje bibliotek, kontrakt OpenAPI 3.1” | twarda |
| `mail` | korzysta z | biblioteka `@nexus/bff` (`createBff`, sesja serwerowa, proxy JMAP z tokenem `resource=nexus-mail` — krok „Publikacja @nexus/bff”) | kroki „Rdzeń API i BFF” i „Aplikacja webowa” | twarda (zastępczo przypięta wersja `0.x` pakietu, bez kopii kodu) |
| `mail` | korzysta z | biblioteka `@nexus/sync` (`SyncEngine` z `JmapTypeBackend<T>`, tryb offline — krok „Uogólnienie packages/sync do JmapTypeBackend<T>”) | krok „Aplikacja webowa” | miękka (bez niej aplikacja działa wyłącznie online; kryterium trybu offline w kroku „Aplikacja webowa” czeka na krok „Uogólnienie packages/sync do JmapTypeBackend<T>”) |
| `mail` | korzysta z | publikacja JMAP, CalDAV, IMAP przez Caddy z listą dozwolonych ścieżek (krok „deploy/” planu `mail`) | krok „Zgodność CalDAV z klientami zewnętrznymi” | twarda |
| `mail` | dostarcza dla | panele Kalendarz, Zadania, Notatki gotowe do przejęcia z webmaila (krok „Webmail w powłoce Nexus Home” planu `mail` czeka na ten krok) | krok „Aplikacja webowa” | twarda (dla `docs/architecture/mail.md`) |
| `mail` | korzysta z | moduł `events` `control-plane` pomija obiekty kalendarza i skrzynkę `Notes` (`docs/architecture/mail.md`, decyzja „Zdarzenia ze Stalwarta bez osobnego procesu mostu”, krok „Zdarzenia i trasy dla innych składników”) | krok „Proces worker” | twarda (inaczej duplikaty `mail.message.*` dla notatek) |
| `tozsamosc` | korzysta z | rejestr klientów i serwerów zasobów: `nexus-calendar-web` (poufny, BFF), `nexus-calendar-service` (`client_credentials`), odbiorca `nexus-calendar` (krok „Rejestr klientów i serwerów zasobów w bazie”); pakiet `@nexus/identity-client` z weryfikacją JWT (krok „Pakiety klienckie nexus-identity-client”); odbiorca `nexus-mail` na liście zasobów klienta `nexus-calendar-web` (`resource`, RFC 8707); wpis `calendar` w `deletion_consumers` i eksport części `calendar` (krok „Procedura usunięcia konta”) | kroki „Rdzeń API i BFF” i „Cykl życia konta” | twarda |
| `platnosci` | korzysta z | zakresy `nexus.calendar.write`, `nexus.calendar.read`, usługowe `nexus.calendar.internal`; oświadczenia planu w tokenie (krok „Reguła zakresów i przypadki oświadczeń dla nexus-identity”); `nexus-entitlements` (krok „Biblioteka @nexus/entitlements”) — limit i zużycie `storage.bytes` | kroki „Rdzeń API i BFF”, „Notatki” i „Punkty rozszerzeń Premium” | twarda |
| `platforma` | korzysta z | miejsce składnika: konto, baza `nexus_calendar`, użytkownik Valkey, plik Caddy, porty z 1.13 (krok „Miejsca dla aplikacji Free i usług Premium” planu platformy); przedsionek repozytorium na żądanie (krok „Przedsionek repozytorium (środowisko przedsionek)” planu platformy); `doctor` i kontrakt gotowości `/api/calendar/v1/internal/*` (krok „doctor/” planu platformy) | kroki „Repozytorium nexus-calendar z szablonu”, „Rdzeń API i BFF” i „Wydanie” | twarda |
| `platforma` | korzysta z | szablon repozytorium (krok „Szkielet repozytorium”), artefakt i rejestr (krok „Artefakt i rejestr”), przedsionek repozytorium (krok „Przedsionek repozytorium”), promocja do produkcji wewnętrznej (krok „Promocja do produkcji wewnętrznej”), budowa główna (krok „Budowa główna”), przedsionek ekosystemu (krok „Przedsionek ekosystemu test.danaco-nexus.pl”), promocja publiczna i cofnięcie (krok „Promocja publiczna i cofnięcie”) planu platformy | kroki „Repozytorium nexus-calendar z szablonu”, „Wydanie” i „Budowa główna i produkcja publiczna” | twarda |
| `design` | korzysta z | `@nexus/design-react` (krok „@nexus/design-styles + @nexus/design-react”), `@nexus/design-shell` ze slotem punktów rozszerzeń (krok „@nexus/design-shell”) | kroki „Aplikacja webowa” i „Punkty rozszerzeń Premium” | twarda |
| `home` | dostarcza dla | składnik budowy głównej, wpis w rejestrze aplikacji, `GET /upcoming` dla panelu startowego (krok „Rejestr, stan aplikacji i panel startowy”) | kroki „Rdzeń API i BFF” i „Budowa główna i produkcja publiczna” | miękka |
| `contacts` | korzysta z | `GET /api/contacts/v1/suggestions` (uczestnicy wydarzeń, krok „Podpowiedzi adresów” planu `contacts`) | krok „Aplikacja webowa” | miękka |
| `one` | dostarcza dla | API notatek (rozdział „API notatek — kontrakt dla Nexus One (`docs/architecture/one.md`, krok „Notatki panelu bocznego przez API nexus-calendar”) i Nexus Home”) — krok „Notatki panelu bocznego przez API nexus-calendar” czeka na krok „Notatki” (kod) i krok „Kontrakt dla Nexus One i Nexus Home” (pakiet kontraktu); wydanie tego kroku na produkcję czeka na krok „Wydanie” | kroki „Notatki”, „Kontrakt dla Nexus One i Nexus Home” i „Wydanie” | twarda (dla `docs/architecture/one.md`) |
| `one` | dostarcza dla | `GET /upcoming` (następca `/api/nexus-one/kalendarz/nastepne`) — krok „Chmura i kalendarz w przeglądarce na API aplikacji Free” planu `one` czeka na krok „Rdzeń API i BFF” | krok „Rdzeń API i BFF” | twarda (dla `docs/architecture/one.md`) |
| `one` | korzysta z | klient API notatek w łatce 0011 (krok „Notatki panelu bocznego przez API nexus-calendar” planu `one`) | krok „Narzędzie migracji packages/migration” (migracja notatek po wydaniu tego kroku planu `one`) | twarda |
| `search` | dostarcza dla | zdarzenia `calendar.*`, `GET /internal/search-documents*` — krok „Odwzorowania sześciu źródeł” planu `search` czeka na krok „Dokumenty wyszukiwania” | krok „Dokumenty wyszukiwania” | miękka |
| `search` | korzysta z | pakiet `search-contract` (schemat dokumentu, testy kontraktowe — krok „Pakiet kontraktu dla aplikacji”) | krok „Dokumenty wyszukiwania” | twarda |
| rozwiązanie „Powiadomienia w ekosystemie Nexus” (`notifier`) | dostarcza dla | `calendar.event.reminder_due`, `calendar.task.due`, `calendar.invitation.*`, `calendar.calendar.shared`, `GET /internal/notification-previews/{object_id}` — kroki „Pełny katalog źródeł” i „Kontrakt notification-previews” czekają na krok „Proces worker” | krok „Proces worker” | miękka |
| rozwiązanie „Powiadomienia w ekosystemie Nexus” (`notifier`) | korzysta z | schemat i test zgodności kontraktu podglądów `contracts/notifications/` (krok „Kontrakt notification-previews”) | krok „Proces worker” | twarda |
| rozwiązanie „Wspólne dane i synchronizacja” (`docs/adr/0004-shared-data-and-sync.md`) | korzysta z | biblioteka szyny `@nexus/events` (krok „events-ts”), kontrola rejestru `check-events` (krok „nexus-contract check-events”), specyfikacja `changes-feed` (krok „Źródła Stalwarta”), testy konfliktów `@nexus/sync` (krok „Silnik offline @nexus/jmap-sync”), zestawy usuwania i eksportu (kroki „Usunięcie” i „Eksport”) | kroki „Proces worker”, „Aplikacja webowa” i „Cykl życia konta” | twarda |
| rozwiązanie „Wspólne dane i synchronizacja” (kontrakt aplikacji Free) | korzysta z | schemat `extensions/premium.json` (krok „Schemat deklaracji premium-extensions.schema.json”), zachowanie slotu (krok „Specyfikacja zachowania slotu i testy kontraktowe slotu”), `check-extensions` (krok „nexus-contract check-extensions”), generator E2E (krok „Generator testu E2E warstwy 4 i pomocnik loginAsFreeUser”), strażnik wyjścia (krok „Strażnik wyjścia HTTP (warstwa 5)”), `conformance/service` (krok „Zestaw zgodności conformance/service szkieletu usługi”), szablon wpięcia (krok „Wpięcie kontraktu w szablon repozytorium”) | kroki „Repozytorium nexus-calendar z szablonu”, „Rdzeń API i BFF” i „Punkty rozszerzeń Premium” | twarda |
| `cloud` | dostarcza dla | wymaganie: CalDAV/CardDAV wyłączone dla nowych kont w instancji Nextclouda (krok „Instancja Nextcloud w nextcloud/ i jednostki w miejscu składnika”); zapis CalDAV/CardDAV Nextclouda zablokowany od drugiego okna przełączenia migracji, wyłączenie po oknie przełączenia jako czynność po kroku „Przełączenie z Nexus AI i wygaszenia” planu `cloud` (wymaganie migracyjne dla Cloud) | krok „Narzędzie migracji packages/migration” | twarda (dla migracji) |
| `agent-nexus` | dostarcza dla | punkty rozszerzeń Premium (rozdział „Punkty rozszerzeń Premium”), API REST z zakresem agenta zamiast narzędzi CalDAV — konektor `calendar` w kroku „Konektory danych aplikacji Free” planu `nexus-agent` | kroki „Punkty rozszerzeń Premium” i „Wygaszenie kalendarza Nexus AI” | miękka |
| `migracja` | dostarcza dla | narzędzie `nexus-calendar-migrate` wywoływane przez skrypt `kalendarze-kontakty` (`migracja.09`) w drugim oknie przełączenia migracji (poczta, kalendarze i MX `nexus.mail.pl`) (`migracja.19`); mapa kont `portal_users` — `sub` (`migracja.04`) | krok „Narzędzie migracji packages/migration” | twarda (dla migracji) |

## 8. Wymagania do planu Stalwarta (realizuje `mail`)

| Wymaganie | Uzasadnienie |
|---|---|
| Publikacja JMAP i CalDAV (`/.well-known/caldav`, `/dav/cal/…`) przez Caddy pod adresem według rozstrzygnięcia „Poddomeny czy ścieżki dla aplikacji”; dziś produkcyjny Stalwart (`nexus-ai/deploy/poczta/konfiguracja.ndjson`) ma tylko nasłuch HTTP `127.0.0.1:<port>` (zarządzanie), a `deploy/caddy/poczta.caddy` stwierdza brak HTTPS JMAP | CalDAV dla klientów zewnętrznych |
| Uprawnienie `calendarAlarmsSend` odebrane rolom kont Nexus (decyzja „Przypomnienia dostarcza `notifier`”) | brak podwójnych przypomnień |
| `CalendarScheduling.autoAddInvitations = false` jawnie w planie | decyzja „Zaproszenia przez planowanie Stalwarta”, kontrola dryfu konfiguracji |
| Klucz API konta usługowego `svc-calendar-reminders` tylko do odczytu (`Calendar/get`, `CalendarEvent/get`, `CalendarEvent/changes`, `CalendarEventNotification/get`, `CalendarEventNotification/changes`, `Email/get`, `Email/changes` dla skrzynki `Notes`), `allowedIps` = `127.0.0.1`, plik 0600 przez `LoadCredential` konta `nexus-calendar` (`docs/architecture/mail.md`, decyzje „Zdarzenia ze Stalwarta bez osobnego procesu mostu” i „Konta systemowe jako interfejsy dla innych składników”, krok „Środowiska planu production, test, przedsionek w stalwart-plan”) | przetwarzanie w tle (decyzja „Dostęp procesów w tle bez tokenu użytkownika”, rozstrzygnięte) |
| Klucz API konta usługowego `svc-calendar-api` z zapisem typów kalendarza, zadań i notatek (`docs/architecture/mail.md`, rozdział „Protokoły standardowe”) | usługa API (decyzja „Dostęp usługi API do Stalwarta kluczem konta usługowego”) |
| Katalog OIDC przyjmuje tokeny klienta `nexus-calendar-web` z odbiorcą `nexus-mail` (`resource`, RFC 8707) | BFF aplikacji webowej (decyzja „Aplikacja webowa przez własny BFF na `@nexus/bff`”) |
| Skrzynka `Notes` tworzona przy zakładaniu konta (rola specjalna nie istnieje — zwykła skrzynka); niezależnie od tego `nexus-calendar` zakłada ją leniwie (decyzja „Domyślny kalendarz, lista zadań i skrzynka `Notes` zakładane leniwie”) | brak wyścigu przy pierwszym zapisie z dwóch klientów |
| Konto Stalwarta (principal) dla każdego konta Nexus Home, także bez adresu `@nexus.mail.pl`: grupa `mail.events` (konsument `identity.account.created`) zakłada je w kroku „Konta Stalwarta dla wszystkich kont Nexus Home” z adresem technicznym (`docs/architecture/mail.md`, decyzja „Konto Stalwarta dla każdego konta Nexus Home”), ze skrzynką `Notes` i kwotą `maxDiskQuota` z API uprawnień; `POST /api/mail/v1/mailbox` zmienia nazwę konta na adres skrzynki i publikuje `mail.mailbox.created` | Free dostaje Calendar i Contacts bez zakładania adresu pocztowego; jedno konto Stalwarta na użytkownika (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Co usuwa każdy odbiorca”: usunięcie konta Stalwarta usuwa kalendarze, kontakty, notatki) |
| Moduł `events` `control-plane` nie publikuje `mail.message.*` dla wiadomości w skrzynce `Notes` i jej podfolderach ani zdarzeń dla typów `Calendar*`, `AddressBook`, `ContactCard` | decyzja „Jedyny nadawca zdarzeń `calendar.*`”; filtr zdarzeń kalendarza (plan wykonawczy `contacts` (poza repozytorium)) |
| Konto usługowe do migracji z prawem zapisu kalendarzy i kontaktów, aktywne wyłącznie w drugim oknie przełączenia migracji (poczta, kalendarze i MX `nexus.mail.pl`) (`migracja.19`) i unieważniane po nim | narzędzie `nexus-calendar-migrate` zapisuje surowe ICS przez CalDAV `PUT` do kont użytkowników |
| Pomiar `usedDiskQuota` obejmuje kalendarze, kontakty i notatki (sprawdzenie w kroku „Licznik” rozwiązania „Wspólne dane i synchronizacja”) | jeden licznik przestrzeni; wynik wpływa na odmowę 429 (rozdział „Bezpieczeństwo i limity Free”) |

## 9. Tabela przejścia kodu

| Źródło | Miejsce docelowe | Działanie |
|---|---|---|
| `nexus-mail/packages/jmap-client/src/calendars.ts`, `notes.ts` | zostają w `@nexus/jmap-client` (właściciel `mail`) | rozszerzenia przez PR do `mail`: `Calendar/set`, `shareWith`, `CalendarEventNotification/get`, `Principal/query`, `principals:availability`, `CalendarEvent/parse`, `alerts`, `recurrenceOverrides`; `NotesApi`: nagłówki Apple, `multipart/alternative`, wyszukiwanie po nagłówku UUID |
| `nexus-mail/apps/web/src/components/agenda-panel.tsx`, `tasks-panel.tsx`, `notes-panel.tsx` (+ testy) | `nexus-calendar/apps/web` | przenieść jako punkt wyjścia widoków; w webmailu zostaje tylko wyświetlanie zaproszenia w czytniku i odnośnik do Nexus Calendar (decyzja `docs/architecture/mail.md`) |
| `nexus-mail/apps/web/src/components/mail-app.tsx` (montowanie paneli, `COLLABORATION_TYPES`) | `nexus-calendar/apps/web` (obsługa push) | wydzielić |
| `nexus-mail/packages/bff` (sesja `__Host-nm_session`, proxy JMAP, CSRF) | zostaje w `nexus-mail` jako `@nexus/bff` (`docs/architecture/mail.md`, krok „Publikacja @nexus/bff”) | `nexus-calendar` przypina wersję pakietu; konfiguracja klienta `nexus-calendar-web` w `apps/web` |
| `nexus-mail/packages/sync` (`SyncEngine`, IndexedDB) | zostaje w `nexus-mail` jako `@nexus/sync` (`docs/architecture/mail.md`, krok „Uogólnienie packages/sync do JmapTypeBackend<T>”) | `nexus-calendar` przypina wersję pakietu; tryb offline widoków i edytora notatek |
| `nexus-mail/tests/e2e/calendar.spec.ts`, `invitations.spec.ts`, `notes.spec.ts` | `nexus-calendar/tests/e2e` | przenieść, przepisać na interfejs aplikacji |
| `nexus-mail/docs/plan-f8.md`, `BLOCKERS.md` (zaproszenia) | `nexus-calendar/docs/adr` | wiedza o odchyleniach Stalwarta od RFC 8984 jako ADR |
| `nexus-ai/frontend/src/modules/kalendarz/grid.ts` | `nexus-calendar/packages/calendar-domain` (siatka miesiąca i tygodnia) | przenieść logikę dat (bez API) |
| `nexus-ai/frontend/src/modules/kalendarz/EventDialog.tsx`, `KalendarzPage.tsx` | `nexus-calendar/apps/web` | wzorzec interfejsu (formularz wydarzenia z przypomnieniem i RRULE); komponenty przepisać na `@nexus/design` |
| `nexus-ai/frontend/src/modules/kalendarz/PanelBoczny.tsx` (podpowiedzi dla agenta) | punkt rozszerzenia `calendar.week.plan_assist` (Premium) | treść interfejsu do `agent-nexus` |
| `nexus-ai/backend/nexus/api/modules/kalendarz.py` `/zaplanuj`, `/oczekujace*` | `agent-nexus` | przenosi `agent-nexus`; w Free brak |
| `nexus-ai/backend/nexus/tools/kalendarz.py` | `agent-nexus` (narzędzia na `/api/calendar/v1/`) | przepisuje `agent-nexus` |
| `nexus-ai/backend/nexus/api/modules/nexus_one.py` `kalendarz_nastepne`, `nastepne_wydarzenia` | `GET /api/calendar/v1/upcoming` | zbudować od nowa w TS (logika wyboru: bez całodniowych, przycięcie do końca dnia) |
| `nexus-ai/backend/nexus/calendar.py` (`CalendarClient`) | `nexus-calendar/packages/migration` | wyłącznie wzorzec czytania CalDAV Nextcloud dla migracji (PROPFIND, REPORT, przedrostek `konto-<owner>-`); narzędzie migracji pobiera surowe ICS bez rozwijania (`<C:expand>` niedozwolone przy migracji) |
| `nexus-ai/backend/nexus/usuwanie_konta.py` `_usun_kalendarze` | procedura usuwania konta (rozstrzygnięcie „Usunięcie konta”) | zastąpione usunięciem konta Stalwarta przez odbiorcę `mail` i konsumentem `identity.account.deleted` (grupa `calendar.events`) dla danych pomocniczych (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Co usuwa każdy odbiorca”) |
| `nexus-one-1/nexus-one-browser/nexus/browser/ui/webui/sidebar/nexus_sidebar_page_handler.cc` (`ListNotes`, `ReadNote`, `SaveNote`) | bez przenoszenia — zmienia `one` (`docs/architecture/one.md`) na klienta `/api/calendar/v1/notes` | kontrakt z rozdziału „API notatek — kontrakt dla Nexus One (`docs/architecture/one.md`, krok „Notatki panelu bocznego przez API nexus-calendar”) i Nexus Home” |

Do zbudowania od nowa: usługa `apps/api` (cała), proces `apps/worker` (moduły `calendar-events`, `reminders`, `account-lifecycle`, `outbox-relay`), `packages/notes-domain` (format wiadomości notatki, obrazy), udostępnianie i odnośniki publiczne, import/eksport ICS, edycja wystąpień serii (`recurrenceOverrides`), widoki dzień/miesiąc/agenda, listy zadań, foldery notatek, edytor Markdown, `packages/migration`, testy zgodności CalDAV, deklaracja `extensions/premium.json`, trasy `notification-previews`, `premium-extension-events` i konsument `identity.account.deleted` (grupa `calendar.events`), część eksportu konta. Nie budujemy: BFF (biblioteka `@nexus/bff`, krok „Publikacja @nexus/bff”) ani silnika offline (biblioteka `@nexus/sync`, krok „Uogólnienie packages/sync do JmapTypeBackend<T>”) — tylko konfiguracja typów `CalendarEvent` i notatek (backendy `JmapTypeBackend<T>` dostarcza `docs/architecture/mail.md` w kroku „Uogólnienie packages/sync do JmapTypeBackend<T>”) i obsługa konfliktu notatek w interfejsie.

Do wygaszenia (po migracji): `nexus-ai` `api/modules/kalendarz.py`, `calendar.py`, `tools/kalendarz.py`, `frontend/src/modules/kalendarz/`, `tests/test_biuro_kalendarz.py`, trasa `/api/nexus-one/kalendarz/nastepne`; kalendarze w Nextcloud (konto techniczne z przedrostkami i konta klientów) — usunięcie po oknie przełączenia, dostęp CalDAV Nextcloud (`/remote.php/dav/calendars`) najpierw tylko do odczytu, potem zablokowany w Caddy (kolejność w plan wykonawczy `calendar` (poza repozytorium), rozdział „Wymagania migracyjne (poza planem 2.0)”, wymaganie migracji notatek dla `docs/architecture/cloud.md`); panele „Kalendarz”, „Zadania”, „Notatki” w webmailu; ADR-0015 Nexus Mail (zastąpione ADR z decyzji „Notatki jako wiadomości w skrzynce `Notes`”).

Runbook (`docs/adr/0015-support-and-operations.md`): procesy w tle działają w `danaco-nexus-calendar-worker` (rozdział „Dane do runbooka”); osobnej jednostki przypomnień nie ma.

## 10. Notatki (Nexus Notes w Nexus Calendar)

### 10.1 Model danych notatki

Magazyn: skrzynka `Notes` konta Stalwarta; folder notatek = podskrzynka `Notes/<nazwa>` (Apple Notatki pokazuje podfoldery IMAP jako foldery).

| Pole API | Zapis w wiadomości | Reguła |
|---|---|---|
| `id` | nagłówek `X-Universally-Unique-Identifier: <UUID>` | UUIDv7 nadawany przy utworzeniu; notatki z Apple mają UUID Apple (v4) — przyjmowany bez zmian; brak nagłówka (notatka z innego klienta IMAP) — API nadaje UUID przy pierwszej edycji, do tego czasu `id` = `jmap:<emailId>` |
| `title` | `Subject` | 1–300 znaków; pusty — pierwszy wiersz treści |
| `body_markdown` | część `text/plain; charset=utf-8` | źródło prawdy dla notatek zapisanych przez Nexus; maks. 4 MiB (zgodne z `kMaxBodyBytes` Nexus One) |
| — | część `text/html` | render Markdown, sanityzowany (polityka ADR-0020 Nexus Mail), dla Apple Notatki |
| `source_format` | — (wyliczane) | `markdown`, gdy jest część `text/plain` zapisana przez Nexus (nagłówek `X-Nexus-Note-Format: markdown`); `html`, gdy notatkę ostatnio zmienił klient Apple (tylko HTML) — API zwraca wtedy Markdown otrzymany konwersją HTML — Markdown i `source_format: "html"` |
| `folder` | skrzynka nadrzędna | `null` = `Notes` |
| — | `X-Uniform-Type-Identifier: com.apple.mail-note` | oznaczenie notatki dla Apple |
| `created_at` | nagłówek `X-Mail-Created-Date` (Apple) albo `Date` pierwszej wersji | |
| `updated_at` | `receivedAt` bieżącej wiadomości | |
| `etag` | `blobId` bieżącej wiadomości | `If-Match` przy zapisie |
| `images[]` | części `image/png`, `image/jpeg`, `image/webp`, `image/gif` z nagłówkiem `Content-ID` w `multipart/related` (struktura: `multipart/related` — `multipart/alternative` + obrazy) | odwołanie w Markdown `![opis](cid:<content_id>)`, w HTML `<img src="cid:…">` (format Apple Notatki); limit obrazu `CALENDAR_NOTE_IMAGE_MAX_BYTES` (propozycja 5 MiB), limit całej wiadomości 25 MiB; obrazy liczone do przestrzeni konta przez `usedDiskQuota` Stalwarta (składowa `mail` licznika, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Model”) |

Edycja: wiadomości JMAP są niezmienne, więc zapis = `Email/set` z `create` (nowa wiadomość z tym samym UUID) i `destroy` poprzedniej w jednym żądaniu (wzorzec `NotesApi.save`); kontrola współbieżności przez porównanie `blobId` przed zapisem. Historia wersji (ADR-0038 Nexus One dawał wersje Nextcloud) w v1 **nie jest prowadzona** — **NIEZNANE — do decyzji właściciela**: (a) bez historii (rekomendacja: zgodność z Apple, brak zaśmiecania skrzynki), (b) poprzednie wersje w ukrytej skrzynce `Notes/.versions` z retencją 30 dni (widoczna w Apple jako folder).

### 10.2 API notatek — kontrakt dla Nexus One (`docs/architecture/one.md`, krok „Notatki panelu bocznego przez API nexus-calendar”) i Nexus Home

| Metoda | Trasa | Opis | Zakres |
|---|---|---|---|
| GET | `/notes` | lista: `cursor`, `limit` (≤ 200, domyślnie 50), `folder`, `q` (tytuł, dopasowanie prefiksu słów); sortowanie `updated_at` malejąco; elementy bez treści (`id`, `title`, `folder`, `updated_at`, `etag`, `preview` 200 znaków) | `nexus.calendar.read` |
| GET | `/notes/{note_id}` | pełna notatka (`body_markdown`, `source_format`) | `nexus.calendar.read` |
| POST | `/notes` | nowa notatka `{title, body_markdown, folder}`; nagłówek `Idempotency-Key` (UUID) obowiązkowy — powtórzenie zwraca tę samą notatkę; `201` + `Location` + `ETag` | `nexus.calendar.write` |
| PUT | `/notes/{note_id}` | zapis pełnej treści; `If-Match` obowiązkowy; `412 warunek-niespelniony` z `current_etag` w treści błędu | `nexus.calendar.write` |
| DELETE | `/notes/{note_id}` | usunięcie (wiadomość do usunięcia trwałego w Stalwarcie; kosz notatek — brak w v1); `If-Match` opcjonalny | `nexus.calendar.write` |
| GET | `/notes/folders` | foldery notatek | `nexus.calendar.read` |
| POST | `/notes/folders` / DELETE `/notes/folders/{name}` | zarządzanie folderami (usunięcie tylko pustego) | `nexus.calendar.write` |
| GET | `/notes/changes` | `since=<state>` — `{created[], updated[], deleted[], state, has_more}`; stan zbyt stary — `409 konflikt` z `conflict: "state_expired"` — pełne przeładowanie listy | `nexus.calendar.read` |
| POST | `/notes/{note_id}/images` | dodanie obrazu (multipart, jeden plik); `If-Match` notatki obowiązkowy; odpowiedź `201 {image_id, content_id, etag}` (nowy `etag` notatki); gdy `used + rozmiar > limit` metryki `storage.bytes` (odczyt `GET /api/billing/v1/entitlements/{sub}` przez `nexus-entitlements`, rozdział „Bezpieczeństwo i limity Free”) — `429 limit-planu` (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Egzekwowanie”: `limit_name: "storage.bytes"`, `limit`, `used`, `requested`, `manage_url: "/home/storage"`); typ spoza listy — `415 typ-nieobslugiwany`; rozmiar ponad limit obrazu — `413 za-duze` | `nexus.calendar.write` |
| GET | `/notes/{note_id}/images/{image_id}` | obraz (`Content-Type` z części, `Cache-Control: private`, `Content-Disposition: inline`, `X-Content-Type-Options: nosniff`) | `nexus.calendar.read` |
| DELETE | `/notes/{note_id}/images/{image_id}` | usunięcie obrazu (zawsze dozwolone, także przy `exceeded`) | `nexus.calendar.write` |

Schemat `Note` (JSON):

```json
{
  "id": "0192f0c4-7b1e-7c3a-9a51-3f6f0d0e2a11",
  "title": "Lista zakupów",
  "body_markdown": "- mleko\n- chleb",
  "source_format": "markdown",
  "folder": null,
  "created_at": "2026-10-03T18:00:00Z",
  "updated_at": "2026-10-03T18:05:12Z",
  "etag": "\"Gb5f1c0d2e…\""
}
```

Odwzorowanie interfejsu Mojo `nexus_sidebar.mojom` na API (zmiana po stronie `docs/architecture/one.md`):

| Mojo (dziś: `nexus-cloud` `v1/nodes`) | API `nexus-calendar` |
|---|---|
| `ListNotes` | `GET /notes?limit=200` (z kursorem, gdy `next_cursor`) |
| `ReadNote(note_id)` | `GET /notes/{note_id}` — `body_markdown` |
| `SaveNote(null, title, text)` | `POST /notes` z `Idempotency-Key` |
| `SaveNote(note_id, title, text)` | `PUT /notes/{note_id}` z `If-Match` (przechowywany `etag`); przy `412` panel pokazuje konflikt i zachowuje treść w formularzu (zachowanie jak dziś przy `scan_unavailable`) |
| brak | `DELETE /notes/{note_id}` (nowa metoda Mojo `DeleteNote`, `docs/architecture/one.md`, rozdział „Przeglądarka jako klient aplikacji Free”) |

Token: proces przeglądarki pobiera token z odbiorcą `nexus-calendar` i zakresem `nexus.calendar.write` przez konsumenta `nexus_calendar` (`docs/architecture/one.md`, rozdział „Zakresy OIDC i odbiorcy”). Notatki są funkcją Free: brak odpowiedzi 402 (różnica wobec dzisiejszego `wymagaj_uslugi` w `nexus_one.py`). Kontrakt publikowany jako OpenAPI w pakiecie `calendar-api-contract`; zgodność sprawdza test kontraktowy w obu repozytoriach.

### 10.3 Interfejs notatek

| Element | Opis |
|---|---|
| Miejsce | sekcja „Notatki” aplikacji Nexus Calendar (trzecia zakładka obok „Kalendarz” i „Zadania”), w powłoce Nexus Home |
| Lista | kolumna z folderami i listą notatek (tytuł, podgląd, data zmiany), wyszukiwanie po tytule i treści wczytanych notatek (pełne wyszukiwanie — Nexus Search) |
| Edytor | Markdown z podglądem (przełącznik „Edycja” / „Podgląd”), zapis automatyczny po 2 s bezczynności i przy opuszczeniu notatki, wskaźnik stanu („Zapisano”, „Zapisywanie…”, „Konflikt — notatka zmieniona na innym urządzeniu”) |
| Konflikt | przy zapisie interaktywnym (412) okno z dwiema wersjami i wyborem „Zachowaj moją” / „Weź z serwera” / „Zapisz jako nową notatkę”; konflikt wykryty bez użytkownika (odtwarzanie kolejki offline, równoległy zapis z IMAP Apple/Thunderbird) — automatycznie nowa notatka z nowym UUID i tytułem „<tytuł> (kopia z <urządzenie>, <data>)” oraz oznaczenie na liście (`docs/adr/0004-shared-data-and-sync.md`, decyzja „Klient offline: kopia serwera rozstrzyga”, test kroku „Silnik offline @nexus/jmap-sync”) |
| Stany | pusty („Brak notatek. Utwórz pierwszą notatkę.”), ładowanie (szkielet listy), błąd (komunikat i „Spróbuj ponownie”), tryb offline (replika IndexedDB i kolejka zapisów z `@nexus/sync`, krok „Uogólnienie packages/sync do JmapTypeBackend<T>”; wskaźnik „Bez połączenia — zmiany zostaną zapisane po powrocie sieci”) |
| Notatki z Apple | etykieta „Edytowana w Apple Notatki” przy `source_format: "html"`; zapis z Nexusa zamienia notatkę na Markdown (z ostrzeżeniem, że formatowanie Apple może się uprościć) |
| Obrazy | wklejenie albo przeciągnięcie obrazu do edytora — `POST /notes/{id}/images`; przy 429 `limit-planu` komunikat „Obraz nie zmieści się w przestrzeni konta. Zwolnij miejsce w Nexus Home i spróbuj ponownie.” z odnośnikiem „Zarządzaj przestrzenią” (`manage_url`); tekst notatki zapisuje się dalej (zapis tekstu nie jest blokowany przy `exceeded` — `docs/adr/0004-shared-data-and-sync.md`, rozdział „Zachowanie aplikacji przy przekroczeniu”, wiersz Nexus Calendar); baner przestrzeni wyświetla powłoka Nexus Home (stan `warning` i `exceeded`, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Model”) |
| Dostępność | WCAG 2.2 AA (`docs/architecture/design.md`); skróty: `N` nowa notatka, `/` wyszukiwanie, `Ctrl+S` zapis natychmiastowy |
| Premium | sloty punktu `calendar.note_editor.toolbar` z działaniami `calendar.note.summarize`, `calendar.note.extract_tasks` (rozdział „Punkty rozszerzeń Premium”) |

### 10.4 Migracja notatek z panelu Nexus One

| Źródło | Stan | Przeniesienie |
|---|---|---|
| Nextcloud Nexusa, konto klienta, `Nexus/Notatki/*.md` (po wdrożeniu przejścia na chmurę Nexusa, łatka 0011) | możliwe na produkcji, jeżeli przejście wejdzie przed `nexus-calendar` | `packages/migration notes-from-nextcloud`: WebDAV `PROPFIND` folderu, dla każdego pliku: tytuł z nazwy pliku (bez `.md`, jak `TitleFromFileName`), treść = `body_markdown`, `created_at` z `creationdate` / `getlastmodified`; zapis `POST /notes` z `Idempotency-Key` = UUIDv5(identyfikator pliku Nextcloud) — powtórne uruchomienie nie dubluje |
| `nexus-cloud` (S3, `v1/nodes`) z Nexus One | wycofany (ADR-0042), wyłącznie środowiska deweloperskie i testowe | bez migracji; potwierdzenie liczbą 0 notatek produkcyjnych w kroku „Narzędzie migracji packages/migration” |
| Webmail Nexus Mail (`Notes`) | ten sam magazyn | bez migracji; nadanie UUID przy pierwszej edycji |

Kolejność: (1) wdrożenie API notatek na produkcji wewnętrznej (krok „Wydanie”), (2) wydanie Nexus One z łatką 0011 przełączoną na API (krok „Notatki panelu bocznego przez API nexus-calendar” planu `one`; warunek wydania na produkcję: krok „Wydanie”; `docs/architecture/one.md`, kamień migracji notatek: migracja notatek według tej kolejności), (3) migracja plików dla kont z notatkami (krok „Narzędzie migracji packages/migration” — polecenie `nexus-calendar-migrate notes-from-nextcloud`, uruchamiane przez skrypt `kalendarze-kontakty`, `migracja.09`, w trzecim oknie przełączenia migracji (chmura, AI, strony i witryna) `migracja.20` razem z chmurą, bo źródłem jest Nextcloud konta klienta), (4) pliki w Nextcloud zostają tylko do odczytu przez okno przełączenia (30 dni), potem przeniesienie do kosza Nextcloud (`migracja.22`). Kontrola: liczba plików `.md` w `Nexus/Notatki` = liczba notatek z `Idempotency-Key` migracji na konto. Notatki z obrazami osadzonymi w Markdown jako odnośniki do plików Nextcloud (`![](…)`) — odnośnik zostaje tekstem; obrazów nie przenosi się (panel boczny nie obsługiwał osadzania — `nexus_sidebar_page_handler.cc` zapisuje tylko tekst).

## 11. Punkty rozszerzeń Premium (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”)

W kotwicy widoku stoi wyłącznie komponent `ExtensionSlot` z `@nexus/design-shell` (krok „@nexus/design-shell” planu `design`); uprawnienie sprawdza powłoka na podstawie kontekstu z BFF gospodarza (`plan`, `services`) bez wywołania sieciowego z kodu aplikacji. W Free: `hidden` — slot nie tworzy węzła DOM i nie wysyła zdarzenia lejka; `teaser` — zaślepka z `data-testid` = `place.trigger`; pokazanie (raz na sesję i punkt) i użycie idą do własnego API (`POST /api/calendar/v1/premium-extension-events`, `kind` `viewed` / `activated`), użycie prowadzi do `{home}/premium?from=<extension_id>`. W Premium powłoka wywołuje `POST /api/agent/v1/actions`; serwer `nexus-calendar` nigdy nie wywołuje usług Premium. Źródłem prawdy jest `extensions/premium.json` w korzeniu repozytorium (w artefakcie `meta/premium-extensions.json`, schemat `nexus-platform/contracts/rozszerzenia/premium-extensions.schema.json`). Zgodność sprawdza `nexus-contract check-extensions` (warstwa 3), zadanie `free-no-ai` (warstwy 1–2), wygenerowany `premium-free-guard.spec.ts` na przedsionku repozytorium (warstwa 4) i strażnik wyjścia `DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD=fail` (warstwa 5). Pole `data` dopuszcza wyłącznie typy `uuid`, `jmap-id`, `iso-date`, `enum`, `integer`; treść usługa Premium pobiera przez API `nexus-calendar` tokenem z wymiany (RFC 8693, krok „Wymiana tokenu RFC 8693” planu tożsamości).

| `id` | `place` (`view`, `placement`, `anchor`, `route`) | `trigger` | `action` | `data` | `user_input` | `required_scopes` | `free_behavior` | Uwagi |
|---|---|---|---|---|---|---|---|---|
| `calendar.event.schedule_assist` | `event_editor`, `toolbar`, `participants.after-list`, `/calendar/events/:event_id/edit` | `premium-calendar-event-schedule-assist` | `schedule_assist` | `event_id` (`jmap-id`, wymagane), `range_start` (`iso-date`, wymagane), `range_end` (`iso-date`, wymagane), `duration_minutes` (`integer`, wymagane) | nie | `nexus.agent`, `nexus.calendar.write` | `teaser` | punkt aktywny po pierwszym zapisie wydarzenia (szkic bez wysyłki zaproszeń); agent czyta uczestników i wolny/zajęty przez `/availability` |
| `calendar.week.plan_assist` | `week`, `toolbar`, `toolbar.end`, `/calendar/week/:date` | `premium-calendar-week-plan-assist` | `plan_assist` | `week_start` (`iso-date`, wymagane) | tak | `nexus.agent`, `nexus.calendar.write` | `hidden` | następca „Zaplanuj z Nexusem” (`kalendarz.py` `POST /zaplanuj`); prośbę wpisuje użytkownik w panelu Agenta powłoki |
| `calendar.event.prepare_brief` | `event_details`, `toolbar`, `header.actions`, `/calendar/events/:event_id` | `premium-calendar-event-prepare-brief` | `prepare_brief` | `event_id` (`jmap-id`, wymagane) | nie | `nexus.agent`, `nexus.calendar.read` | `hidden` | — |
| `calendar.task.plan_day` | `tasks`, `toolbar`, `toolbar.end`, `/calendar/tasks` | `premium-calendar-task-plan-day` | `plan_day` | `day` (`iso-date`, wymagane) | nie | `nexus.agent`, `nexus.calendar.write` | `teaser` | agent pobiera otwarte zadania z terminem ≤ 7 dni i wydarzenia dnia przez API |
| `calendar.note.summarize` | `note_editor`, `toolbar`, `toolbar.end`, `/calendar/notes/:note_id` | `premium-calendar-note-summarize` | `summarize` | `note_id` (`uuid`, wymagane) | nie | `nexus.agent`, `nexus.calendar.read` | `teaser` | — |
| `calendar.note.extract_tasks` | `note_editor`, `toolbar`, `toolbar.end`, `/calendar/notes/:note_id` | `premium-calendar-note-extract-tasks` | `extract_tasks` | `note_id` (`uuid`, wymagane), `list_id` (`jmap-id`) | nie | `nexus.agent`, `nexus.calendar.write` | `hidden` | — |
| `calendar.event.delete_approval` | `week`, `toolbar`, `banner.top`, `/calendar/week/:date` | `premium-calendar-event-delete-approval` | `delete_approval` | `event_id` (`jmap-id`, wymagane) | nie | `nexus.agent`, `nexus.calendar.write` | `hidden` | panel dostawcy pokazuje propozycję agenta; usunięcie wykonuje aplikacja (`DELETE /events/{id}`) po decyzji użytkownika (następca `kalendarz.py` `/oczekujace`) |

Wspólne pola: `place.surface = "web"`, `premium_provider: "agent"`, `status: "planned"`, `title_key` = `premium.<id>`.

Fragment deklaracji:

```json
{
  "schema_version": 1,
  "app": "calendar",
  "extensions": [
    {
      "id": "calendar.note.summarize",
      "app": "calendar",
      "place": {
        "surface": "web",
        "view": "note_editor",
        "anchor": "toolbar.end",
        "placement": "toolbar",
        "route": "/calendar/notes/:note_id",
        "trigger": "premium-calendar-note-summarize"
      },
      "action": "summarize",
      "title_key": "premium.calendar.note.summarize",
      "data": [
        {
          "name": "note_id",
          "type": "uuid",
          "required": true
        }
      ],
      "user_input": false,
      "required_scopes": [
        "nexus.agent",
        "nexus.calendar.read"
      ],
      "free_behavior": "teaser",
      "funnel": {
        "viewed": "calendar.premium_extension.viewed",
        "activated": "calendar.premium_extension.activated"
      },
      "premium_provider": "agent",
      "status": "planned"
    }
  ]
}
```

## 12. Bezpieczeństwo i limity Free

| Obszar | Rozwiązanie |
|---|---|
| Uwierzytelnienie | tokeny `nexus-identity` (ES256, JWKS z pamięcią podręczną 10 min), sprawdzenie `aud`, `scope`, `sub`; aplikacja webowa — BFF (ADR-0021): tokeny poza JavaScriptem strony, CSRF `X-Requested-With: nexus` + `Origin` |
| Izolacja kont | żądania BFF idą do Stalwarta tokenem użytkownika (ACL Stalwarta); usługa API używa klucza `svc-calendar-api` wyłącznie na koncie wyznaczonym z `sub` tokenu i sprawdza `myRights` przed operacją na udostępnionym kalendarzu (decyzja „Dostęp usługi API do Stalwarta kluczem konta usługowego”); byt cudzy — 404; zapytania PostgreSQL zawsze z `user_id = sub` |
| Odnośniki publiczne | token 256 bitów, w bazie tylko SHA-256, unieważnialny, bez uczestników i opisów w kanale ICS (tylko tytuł, czas, miejsce — wybór użytkownika „tylko wolny/zajęty” albo „szczegóły”), limit 60 żądań/min na token |
| Import ICS | limit rozmiaru i liczby obiektów (klucze konfiguracji `CALENDAR_IMPORT_MAX_BYTES`, `CALENDAR_IMPORT_MAX_OBJECTS`, propozycja 10 MiB i 5000), rozbiór przez `CalendarEvent/parse` Stalwarta, bez pobierania zasobów zewnętrznych (`ATTACH` z URL pomijane) |
| Notatki | sanityzacja HTML przy zapisie i odczycie (Apple może zapisać dowolny HTML); Markdown renderowany bez surowego HTML; CSP aplikacji `connect-src 'self'` |
| Zaproszenia | `autoAddInvitations = false`; zaproszenia zewnętrzne tylko do decyzji użytkownika; limit wysyłki zaproszeń przez limity SMTP Stalwarta (`mail`) |
| Dane w zdarzeniach | wyłącznie identyfikatory i metadane (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Koperta (wiążąca)”): bez tytułów, opisów, miejsc, uczestników, adresów, nazw kalendarzy i folderów, treści notatek; test kontroli jakości: schematy ładunków `contracts/zdarzenia/*.schema.json` z `additionalProperties: false` i test negatywny „ładunek z polem `title` → odrzucony” |
| Podglądy powiadomień | `GET /internal/notification-previews/{object_id}` tylko na porcie wewnętrznym, tylko token klienta `nexus-home-service` z zakresem `nexus.calendar.internal` (kontrakt `docs/adr/0007-notifications.md`), `user_id` z parametru porównany z właścicielem obiektu albo odbiorcą udostępnienia (brak dostępu — 404); `title` przycięty do 120 znaków Unicode, `body` = `null`; odpowiedź bez opisu, miejsca i uczestników; `Cache-Control: no-store`; dziennik dostępu z `request_id` bez treści; test zgodności `contracts/notifications/tests/preview-contract.test` (krok „Kontrakt notification-previews”) w kontroli jakości |
| Przekroczenie przestrzeni (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Zachowanie aplikacji przy przekroczeniu”, decyzja 15) | zapis wydarzeń, zadań i tekstu notatek działa przy każdym stanie licznika (dane małe, chroni je bezpiecznik Stalwarta `maxDiskQuota`); obraz w notatce — odmowa `429 limit-planu` (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Egzekwowanie”: `limit_name`, `limit`, `used`, `requested`, `manage_url`), gdy `used + rozmiar > limit` metryki `storage.bytes` z `GET /api/billing/v1/entitlements/{sub}` (biblioteka `nexus-entitlements`, `platnosci.U08`; pamięć podręczna 60 s, unieważniana przez `billing.entitlements.changed`); niedostępność `nexus-billing` — obraz przyjmowany (błąd licznika nie blokuje pracy; metryka `calendar_storage_check_unavailable_total`); usuwanie obrazów i notatek zawsze dozwolone; import ICS przy przekroczeniu — dozwolony (bez załączników `ATTACH`). `nexus-calendar` nie raportuje zużycia — dane kalendarza są w składowej `mail` licznika (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Model”, pomiar `usedDiskQuota` — krok „Zdarzenia i trasy dla innych składników” planu `mail`, sprawdzenie w kroku „Licznik” rozwiązania „Wspólne dane i synchronizacja”) |
| Limity Free | brak limitów liczbowych w kodzie; zajętość kalendarzy i notatek wlicza się do przydziału konta Stalwarta (`quota`), składowa `mail` licznika; liczba kalendarzy `calendar.calendars` (`docs/architecture/billing.md`, część „Model uprawnień Free/Premium”: 10, do decyzji właściciela) czytana z API uprawnień `nexus-billing` (krok „API uprawnień” planu płatności), przekroczenie — `429 limit-planu` (`docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”) według kontraktu banerów (krok „Kontrakt banerów z docs/architecture/design.md” planu płatności) |
| Dziennik | JSON z `request_id`, bez treści wydarzeń i notatek (`docs/adr/0012-observability.md`) |

## 13. Dane do runbooka

| Pozycja | Wartość |
|---|---|
| Jednostki systemd (konwencja `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Konwencje (wiążące dla 26 składników)”) | `calendar-web` (Next.js, BFF), `calendar-api` (NestJS, dwa nasłuchy), `calendar-worker` (proces w tle, jedna instancja z dzierżawą w Valkey `calendar:worker:lease`), `calendar-migracje` (`Type=oneshot`, rola `nexus_calendar_migrator`, wołana przez promocję), wspólny `danaco-nexus-calendar.target` (`PartOf=`); przedsionek ekosystemu `…-test`, przedsionek składnika `…-przedsionek` |
| Konta i baza | konto `nexus-calendar` (`-test`, `-przedsionek`); baza `nexus_calendar` / rola `nexus_calendar_app` (przedsionki `nexus_calendar_test`, `nexus_calendar_przedsionek`); użytkownik Valkey `nexus_calendar` z prawem `XADD nexus:events:calendar` i odczytu grup z rozdziału „Zdarzenia” |
| Porty (`127.0.0.1`, n = 11; tabela miejsc `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Tabela docelowa: 26 składników”) | według tabeli w rozdziale „Porty składnika”: `+0` 9310 (przedsionki 9315, 9317) — aplikacja webowa i BFF, `/health/*`; `+1` 9311 (9316, 9318) — `api`, port wewnętrzny: `/api/calendar/v1/internal/*`, `/metrics`; `+2` 9312 — `api`, API publiczne `/api/calendar/v1/*`, `/health/*`; `+3` 9313 — `worker`: `/health/*`, `/metrics`; `+2` i `+3` przedsionków z puli 9460–9499; Caddy kieruje ruch na `+0` i `+2` |
| Magazyny | Stalwart (prawda), PostgreSQL klastra platformy — baza `nexus_calendar`, Valkey środowiska (sesje BFF, dzierżawa `worker`) i instancja szyny `danaco-nexus-valkey-events` (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Instancje i środowiska”) |
| Zimny start | PostgreSQL, Valkey, Valkey szyny, Stalwart, `nexus-identity` (JWKS) — `danaco-nexus-calendar-migracje` — `api` (`/health/ready?rodzaj=lekka`: PostgreSQL, Valkey szyny, JWKS; `rodzaj=ciezka` dodatkowo Stalwart) — `worker` (przejmuje dzierżawę, przekaźnik wysyła zaległe `event_outbox`, nadrabia zmiany od `jmap_sync_state`, grupy konsumentów czytają od ostatniego `XACK`) — `web` |
| Skutki awarii | Stalwart niedostępny — `503 usluga-niedostepna` (`dependency: "mail"`), aplikacja webowa w trybie offline z repliki `@nexus/sync`; PostgreSQL niedostępny — działa CRUD przez JMAP, nie działają przypomnienia, odnośniki publiczne, importy, zdarzenia (zaległe zmiany nadrobione z `*/changes` po powrocie); szyna niedostępna — zdarzenia czekają w `event_outbox`, przypomnienia opóźnione (kontrola `doctor`: wiek najstarszego wpisu > 5 min ostrzeżenie, > 30 min błąd); `nexus-billing` niedostępny — obrazy w notatkach przyjmowane |
| Odtworzenie bazy pomocniczej | `worker --rebuild` (przelicza harmonogram 14 dni i `note_index` z JMAP); `public_links` nie są odtwarzalne — w kopii platformy (zakres kopii wyłącznie według automatyzacji zatwierdzonej przez właściciela, rozwiązanie „Wsparcie i eksploatacja”) |
| Zależności zewnętrzne | brak poza serwerem (iMIP do domen zewnętrznych wychodzi przez SMTP Stalwarta — `mail`) |
| Kontrole | `GET /health/live`, `GET /health/ready?rodzaj=lekka\|ciezka` (kontrakt `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Kontrakt gotowości i kontrole `doctor`”, rozstrzygnięcie „Kontrola stanu i metryki”) na porcie usługi każdego procesu (`web` 9310, `api` 9312, `worker` 9313; Caddy nie wystawia `/health/*`), odpytywane przez `nexus-doctor` (`platforma.E17`); próby dymne w `nexus-release.toml` (logowanie kontem testowym, `GET /api/calendar/v1/upcoming` = 200, `PROPFIND /.well-known/caldav` = 207 lub 301); metryki: `calendar_reminders_lag_seconds`, `calendar_jmap_errors_total`, `nexus_events_published_total{type}`, `nexus_events_pending{group}`, `calendar_storage_check_unavailable_total` |

## 14. Cykl życia konta: usuwanie i eksport (rozstrzygnięcia „Usunięcie konta” i „Eksport danych”)

| Element | Zachowanie `nexus-calendar` |
|---|---|
| Usunięcie — wyzwalacz | zdarzenie `identity.account.deleted` (`subject` = `sub`, `data.deletion_id`) na `nexus:events:identity`, grupa `calendar.events`; koordynator `nexus-identity` (`docs/architecture/identity.md`, rozdział „Usunięcie konta — jedna procedura”, krok „Procedura usunięcia konta”) blokuje konto przed publikacją (rozstrzygnięcie wiążące „Usunięcie konta”) |
| Usunięcie — zakres | dane pomocnicze `subject` z bazy `nexus_calendar`: `reminder_schedule`, `public_links` (natychmiast — kanał ICS zwraca 404), `task_lists`, `imports`, `note_index`, `search_changes`, `jmap_sync_state`, niewysłane wpisy `event_outbox` tego użytkownika; zatrzymanie subskrypcji push JMAP konta; sesje BFF `calendar:*` tego `sub` w Valkey. Dane w Stalwarcie (kalendarze, wydarzenia, zadania, notatki) usuwa odbiorca `nexus-mail` razem z kontem Stalwarta (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Co usuwa każdy odbiorca”) — `nexus-calendar` ich nie kasuje osobno |
| Usunięcie — potwierdzenie | po zakończeniu `POST /api/identity/v1/internal/deletions/{sub}/receipts/calendar` (token `nexus-calendar-service`, zakres `nexus.identity.internal`) z `result=deleted` (także dla konta nieznanego), najpóźniej 15 min od zdarzenia; powtórzone zdarzenie z tym samym `deletion_id` — bez drugiego skutku; baza niedostępna — brak `XACK`, zdarzenie wraca do grupy; po usunięciu token tego `sub` — 401 `konto-nieaktywne` |
| Usunięcie — po usunięciu | żądania z tokenem tego `sub` — `401 konto-nieaktywne` z `reason: "deleted"` (`docs/architecture/overview.md`, załączniki „Katalog typów błędów (RFC 9457)” i „Usunięcie konta i eksport danych”) |
| Eksport — wyzwalacz | `identity.account.export_requested` `{export_id, deadline}` na `nexus:events:identity`, grupa `calendar.events` (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Eksport (rozstrzygnięcie wiążące „Eksport danych”)”, krok 1); powtórzenie z tym samym `export_id` (część brakująca) — ta sama część |
| Eksport — zawartość części `calendar` (format wiążący `docs/adr/0004-shared-data-and-sync.md`, rozdział „Eksport (rozstrzygnięcie wiążące „Eksport danych”)”) | `calendars/<nazwa kalendarza>.ics` — iCalendar RFC 5545 z VEVENT i VTODO kalendarza (z `RRULE`, `EXDATE`, wyjątkami serii `RECURRENCE-ID`, `VALARM`), budowany z JSCalendar przez `CalendarEvent/get` i konwersję `calendar-domain`; `notes/<folder>/<tytuł>.md` — źródło Markdown (dla notatek z `source_format: "html"` — Markdown z konwersji HTML — Markdown, jak w API); `notes/notes.json` — `[{id (UUID), title, folder, path, created_at, updated_at, source_format}]`; obrazy notatek w `notes/<folder>/<tytuł>.files/<content_id>.<rozszerzenie>` z odwołaniami względnymi w `.md`; `manifest.json` (ścieżka, rozmiar, `sha256`, `updated_at`); konto bez danych — część pusta (ZIP z `README.txt`, `docs/architecture/overview.md`, załącznik „Usunięcie konta i eksport danych”) |
| Eksport — nazwy plików | z tytułu: usunięte znaki `/ \ : * ? " < > \|` i sterujące, przycięcie do 120 znaków UTF-8, pusty tytuł — `bez-tytulu`, kolizje — przyrostek ` (2)`, ` (3)` |
| Eksport — przesłanie | strumieniowo `PUT /api/identity/v1/internal/exports/{id}/parts/calendar` (token usługi `nexus-calendar-service`, `Content-Type: application/zip`, nagłówek `Repr-Digest: sha-256=:<base64>:` RFC 9530) — **201** przy przyjęciu, **200** przy powtórzeniu z tym samym skrótem (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Eksport (rozstrzygnięcie wiążące „Eksport danych”)”, krok 2); plik roboczy w `$TMPDIR` usługi, usuwany po przesłaniu |
| Eksport — dostęp do danych | odczyt kont kluczem usługowym `svc-calendar-reminders` (decyzja „Dostęp procesów w tle bez tokenu użytkownika”) — bez sesji użytkownika |
| Zgodność | zestawy `conformance/account-deletion` (krok „Usunięcie”) i `conformance/account-export` (krok „Eksport”) w kontroli jakości; `.ics` walidowany przez `icalendar` (krok „Eksport” rozwiązania „Wspólne dane i synchronizacja”); funkcje szkieletu usługi `delete_user_data(subject) -> counts`, `export_user_data(subject, writer) -> formats` z `@nexus/app-contract` |

---

## Załącznik 1. Kontrakt wspólny — wiersze dotyczące Nexus Calendar (`docs/adr/0004-shared-data-and-sync.md` i kontrakt aplikacji Free)

**Magazyn prawdy (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Mapa”)**

| Aplikacja (repozytorium) | Byty | Magazyn prawdy | Protokół dostępu klientów | Magazyn pomocniczy (PostgreSQL 5436, baza aplikacji) | Fakty z kodu |
|---|---|---|---|---|---|
| Nexus Calendar (`nexus-calendar`) — kalendarz, zadania, notatki | wydarzenia, zadania (`@type: Task`), notatki (`Email` w skrzynce `Notes`, UUID w nagłówku) | Stalwart RocksDB (konto użytkownika) | JMAP Calendars, JMAP Mail (notatki), REST notatek dla Nexus One; CalDAV i IMAP `Notes` dla klientów zewnętrznych | `jmap_sync_state`, `reminder_schedule`, `note_index`, `task_lists`, `public_links`, `imports`, `search_changes`, `event_outbox`, `processed_events` | `calendars.ts`, `notes.ts`, rozdział „Model danych” |

**Klienci offline i konflikty (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Reguły offline i konfliktów”)**

| Typ danych | Zapis offline | Wykrycie konfliktu | Rozstrzygnięcie | Ziarnistość scalania |
|---|---|---|---|---|
| wydarzenia, zadania | tak | JMAP `ifInState` / CalDAV `If-Match` — 412 | łatka JMAP nakładana na świeży obiekt; ta sama właściwość zmieniona po obu stronach — wygrywa późniejszy `updated` serwera; usunięcie wygrywa z edycją | właściwość |
| notatki — zapis interaktywny (edytor) | — | 412 przy `PUT /notes/{note_id}` z `If-Match` albo nowy stan JMAP | okno wyboru (rozdział „Interfejs notatek”): „Zachowaj moją”, „Weź z serwera”, „Zapisz jako nową notatkę” | dokument |
| notatki — zapis bez użytkownika (kolejka offline, klient IMAP) | tak | jak wyżej | automatycznie „Zapisz jako nową notatkę” z nowym UUID i oznaczeniem „Konflikt” | dokument |

**Rejestr typów zdarzeń (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”)** — typy nadawcy `nexus-calendar`, ładunki i konsumenci: tabela w rozdziale „Zdarzenia” (jedno źródło).

**Zachowanie przy przekroczeniu przestrzeni (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Zachowanie aplikacji przy przekroczeniu”)**

| Aplikacja | `warning` | `exceeded` | Kod i komunikat | Skąd aplikacja zna stan |
|---|---|---|---|---|
| Nexus Calendar (kalendarz, zadania, notatki) | — | zapis działa (dane małe, chroni je bezpiecznik Stalwarta); obraz w notatce — odmowa | 429 `limit-planu` dla obrazu | migawka `GET /api/billing/v1/entitlements/{sub}` (`nexus-entitlements`) przed zapisem obrazu |

**Usuwanie konta — zakres danych (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Co usuwa każdy odbiorca”)**

| Dzisiejszy krok w `usun_dane_konta` | Odbiorca (`deletion_consumers`) | Co usuwa w Nexus 2.0 |
|---|---|---|
| „kalendarz” (`_usun_kalendarze`, CalDAV Nextcloud) | `calendar` | dane w Stalwarcie znikają z kontem (odbiorca `mail`); `nexus-calendar` usuwa `jmap_sync_state`, `reminder_schedule`, `note_index`, `task_lists`, `public_links`, `imports`, `search_changes` (rozdział „Cykl życia konta: usuwanie i eksport”) |

**Wpływ `docs/adr/0004-shared-data-and-sync.md` na aplikację (rozdział „Wpływ na aplikacje i usługi”)**

| Aplikacja | Magazyn prawdy | Publikuje | Konsumuje (grupa `calendar.events`) | Licznik przestrzeni | Offline | Usuwanie / eksport | Kroki w planie aplikacji |
|---|---|---|---|---|---|---|---|
| Calendar | Stalwart | `calendar.*` (`nexus-calendar/worker`, `nexus-calendar/api`) | `identity.account.deleted`, `identity.account.export_requested`, `billing.entitlements.changed` | w składowej `mail`; kontrola przed zapisem obrazu notatki | `@nexus/sync`; okno konfliktu notatek | konsument `identity.account.deleted`; część `.ics`, `.md`, `notes.json` | kroki „Proces worker” i „Cykl życia konta” |

**Wpływ kontraktu aplikacji Free (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Kontrakt aplikacji Free”)**

| Aplikacja | Backend | Punkty rozszerzeń | Szyna: publikacja / konsumpcja | Licznik przestrzeni | Cykl życia konta | Kontrole jakości | Krok w planie aplikacji |
|---|---|---|---|---|---|---|---|
| Calendar | NestJS — TypeScript | 7 | tak / tak | kontrola przed zapisem obrazu, 429 | konsument `identity.account.deleted` + część eksportu | wszystkie | krok „Punkty rozszerzeń Premium” |

## Załącznik 2. Runbook Nexus Calendar — elementy swoiste (rozwiązanie „Wsparcie i eksploatacja”, `docs/adr/0015-support-and-operations.md`)

Sekcje „Cofnięcie wydania” i „Odtworzenie z kopii” mają treść wspólnego wzoru runbooka z rozwiązania „Wsparcie i eksploatacja” (kopie wyłącznie w ramach automatyzacji zatwierdzonej przez właściciela).

| Sekcja | Treść |
|---|---|
| Usługi | `calendar-web` (Next.js, BFF), `calendar-api` (NestJS, dwa nasłuchy), `calendar-worker` (jedna instancja z dzierżawą `calendar:worker:lease`: `calendar-events`, `reminders`, `outbox-relay`), `calendar-migracje` (`oneshot`), `danaco-nexus-calendar.target` |
| Porty | według tabeli w rozdziale „Porty składnika”: `+0` 9310 (9315, 9317) — web i BFF; `+1` 9311 (9316, 9318) — `api` wewnętrzny, `/metrics`; `+2` 9312 — `api` publiczne; `+3` 9313 — `worker`; `+2`, `+3` przedsionków z puli 9460–9499; nasłuch wyłącznie `127.0.0.1` |
| Magazyny | prawda: Stalwart (`Calendar`, `CalendarEvent`, skrzynka `Notes`); pomocnicze: `nexus_calendar` (`reminder_schedule`, `public_links`, `note_index`, `jmap_sync_state`, `task_lists`) |
| Zimny start | PostgreSQL, Valkey, Valkey szyny, Stalwart, JWKS — `-migracje` — `-api` (`ready`: JWKS, Stalwart `/.well-known/jmap`, PostgreSQL, Valkey szyny) — `-worker` (przejmuje dzierżawę, wysyła zaległy outbox, nadrabia od `jmap_sync_state`) — `-web` |
| Rotacja sekretów | sekret klienta `nexus-calendar-web` (BFF), `nexus-calendar-service`; klucze kont usługowych Stalwarta `svc-calendar-reminders` (decyzja „Dostęp procesów w tle bez tokenu użytkownika”) i `svc-calendar-api` (decyzja „Dostęp usługi API do Stalwarta kluczem konta usługowego”) |
| Odtworzenie bazy pomocniczej | `worker --rebuild` (harmonogram 14 dni, `note_index`); `public_links` nieodtwarzalne bez kopii — użytkownicy tworzą odnośniki ponownie |
| Swoiste awarie | przypomnienia nie wychodzą (dzierżawa, Valkey, `calendar_reminders_lag_seconds`); zaproszenia iMIP odrzucane (DNS i reputacja — Mail); Stalwart niedostępny — 503 `usluga-niedostepna` (`dependency: "mail"`), web w trybie offline z repliki |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
