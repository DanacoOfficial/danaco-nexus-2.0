<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# Architektura — Nexus Mail (`mail`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `docs/architecture/mail.md` (para: plan wykonawczy `mail` (poza repozytorium)) |
| Składnik | `mail` — Nexus Mail, aplikacja usługowa Free (bez AI) |
| Repozytorium | `nexus-mail/kod` (repozytorium wewnętrzne aplikacji `nexus-mail`; w `repozytorium danaco-nexus-2.0` jako `nexus-mail/` przez git subtree) |
| Pozycja w tabeli składników | `n = 7` (`docs/architecture/overview.md`, rozdział „Identyfikatory składników”); wartości — rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” |
| Warstwa | aplikacje Free (warstwa 2): Mail, One, Cloud, Photos, Calendar, Contacts, Password, Wallet, Chat, Search |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, protokół usunięcia konta i eksportu, prefiksy tras, katalog błędów RFC 9457, odbiorców i zakresy tokenów, kontrolę stanu i metryki, konwencję środowisk, wersje narzędzi (Python 3.12), punkty rozszerzeń Premium (załącznik „Punkty rozszerzeń Premium”) i regułę „Free bez AI” (łączniki narzędzi agenta `mail_*` są w `nexus-agent`). Transport zdarzeń, licznik przestrzeni i kontrakt aplikacji Free opisuje `docs/adr/0004-shared-data-and-sync.md`. Kontraktów nie powtarza się tutaj; tabela podaje wartości tego składnika.

| Element | Wartość dla `mail` |
|---|---|
| Identyfikator kodu, pozycja `n` | `mail`, 7 |
| Repozytorium | `nexus-mail/kod` |
| Porty | produkcja 9270 (HTTP) / 9271 (wewnętrzny); przedsionek składnika 9275 / 9276; przedsionek ekosystemu 9277 / 9278; procesy dodatkowe — rozdział „Porty składnika” |
| Konta, bazy, Valkey | `nexus-mail`, `nexus-mail-test`, `nexus-mail-przedsionek`; bazy `nexus_mail`, `nexus_mail_test`, `nexus_mail_przedsionek`; role `nexus_mail_app`, `nexus_mail_migrator`; klucze Valkey `mail:*` |
| Hosty (wariant poddomen) | `mail.danaco-nexus.pl`, `mail.test.danaco-nexus.pl`, `mail.przedsionek.danaco-nexus.pl` |
| Tokeny | `aud` = `nexus-mail`; zakres aplikacji `nexus.mail` (= `nexus.mail.read` + `nexus.mail.write`, załącznik „Tokeny użytkownika i oświadczenia planu”); zakres wewnętrzny `nexus.mail.internal` z listą `x-nexus-clients`; klienci `nexus-mail-web` (BFF webmaila), `nexus-mail-desktop`, `nexus-mail-mobile` (zamrożone do decyzji rozwiązania „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”), `nexus-mail-service` |
| Zdarzenia | wydawca `mail.*` (strumień `nexus:events:mail`); grupa odbiorcza `mail.events`; lejek `mail.premium_extension.viewed` / `.activated` (`POST /api/mail/v1/premium-extension-events`) |

Architektura i plan są parą (plan wykonawczy `mail` (poza repozytorium)); numeracja rozdziałów pochodzi z opracowania źródłowego. Kroki planu mają identyfikatory `mail.01` … (klucze harmonogramu); kroki innych planów zapisuje się tytułami (`docs/architecture/overview.md`, rozdział „Oznaczenia kroków planów”).

### 0.1 Porty składnika

| Przesunięcie | Produkcja | Przedsionek składnika (`-przedsionek`) | Przedsionek ekosystemu (`-test`) | Proces i rola |
|---|---|---|---|---|
| `+0` | 9270 | 9275 | 9277 | webmail i BFF (`danaco-nexus-mail`), `/health/*`; cel Caddy |
| `+1` | 9271 | 9276 | 9278 | `control-plane` — port wewnętrzny: `/api/mail/v1/internal/*`, webhooki Stalwarta, trasy usługowe, `/metrics` |
| `+2` | 9272 | z puli 9460–9499 | z puli 9460–9499 | Stalwart HTTP: JMAP, CalDAV, CardDAV, API zarządzania (tylko pętla zwrotna; JMAP i DAV przez Caddy) |
| `+3` | 9273 | z puli 9460–9499 | z puli 9460–9499 | `control-plane` — API publiczne `/api/mail/v1/*` przez Caddy, `/health/*` |
| `+4` | 9274 | z puli 9460–9499 | z puli 9460–9499 | webmail — port wewnętrzny (`/metrics`) |

Przesunięcia `+0` i `+1` mają w przedsionkach stałe porty `+5`/`+6` (składnik) i `+7`/`+8` (ekosystem); procesy dodatkowe przedsionków dostają porty z puli 9460–9499 przydzielane w rejestrze składników `nexus-platform/uslugi/skladniki.json` (rozstrzygnięcie „Porty”). Przesunięcie `+4` (rezerwa bloku) zajmuje port wewnętrzny drugiego procesu HTTP składnika; wpis w `docs/architecture/overview.md`, rozdział „Porty produkcji (blok `9200 + 10·n`)”.

### 0.2 Uzgodnienia z innymi dokumentami

| Sprawa | Ustalenie obowiązujące |
|---|---|
| Publikacja zdarzeń `mail.*` | moduł `events` w `control-plane` bez osobnego procesu (decyzja „Zdarzenia ze Stalwarta bez osobnego procesu mostu”, `docs/adr/0004-shared-data-and-sync.md`, decyzja „Zdarzenia Stalwarta publikują właściciele typów”); wiersze `event_outbox` i punkt kontrolny w jednej transakcji (`docs/adr/0004-shared-data-and-sync.md`, decyzja „Publikacja wyłącznie przez `event_outbox` w transakcji zmiany”); `source` = `nexus-mail/control-plane` |
| Wycofanie powiadomienia po przeczytaniu | `mail.message.updated` z `seen = true` (decyzja „Push w tle przez `notifier`”; `docs/adr/0004-shared-data-and-sync.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”) |
| `mail.message.sent` | nie powstaje (decyzja „Brak zdarzenia `mail.message.sent`”; `docs/adr/0004-shared-data-and-sync.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”) |
| Porty protokołów pocztowych przedsionków (SMTP, Submission, Submissions, IMAPS) | z puli 9460–9499 (rozstrzygnięcie „Porty”, rejestr `skladniki.json`); produkcja używa portów publicznych 25, 465, 587, 993 |
| Usunięcie konta | konsument `identity.account.deleted` w grupie `mail.events` i potwierdzenie `receipts` (rozstrzygnięcie „Usunięcie konta”, decyzja „Usuwanie konta i eksport według rozstrzygnięć wiążących”) |
| Zdarzenia lejka Premium | `mail.premium_extension.viewed` / `.activated` (rozstrzygnięcie „Punkty Premium w aplikacjach Free”) |

## 1. Cel i miejsce w ekosystemie

Nexus Mail daje każdemu użytkownikowi Nexus Home (Free) **jedną skrzynkę `@nexus.mail.pl`** z dostępem przez webmail w powłoce Nexus Home, przez standardowe programy pocztowe (IMAP, SMTP Submission z hasłami aplikacji) oraz — po decyzji rozwiązania „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” — przez aplikacje natywne. W Free nie ma AI: webmail nie wywołuje Agenta Nexus, modeli ani proxy modeli.

Nexus Mail jest jednocześnie **właścicielem wdrożenia Stalwarta** — jednego serwera, który poza pocztą przechowuje kalendarze, zadania, notatki (Nexus Calendar) i kontakty (Nexus Contacts) przez JMAP, CalDAV i CardDAV — oraz właścicielem bibliotek `@nexus/jmap-client` (z modułem `changes-feed`), `@nexus/bff` i `@nexus/sync`, z których korzystają `nexus-calendar`, `nexus-contacts` i `nexus-search`. Każde konto Nexus Home ma konto Stalwarta od chwili założenia — także bez adresu pocztowego — żeby Calendar i Contacts działały bez skrzynki (decyzja „Konto Stalwarta dla każdego konta Nexus Home”).

Co dostaje użytkownik Free:

| Funkcja | Źródło w istniejącym kodzie |
|---|---|
| Adres `@nexus.mail.pl` zakładany samoobsługowo, sprawdzanie dostępności na żywo, reguły adresów (RFC 5321, nazwy zarezerwowane, homoglify) | `nexus-mail-server/apps/control-plane/src/mailboxes/address-policy.ts`, `nexus-ai/backend/nexus/skrzynki/adresy.py` (propozycje bez polskich znaków) |
| Konto danych w Stalwarcie dla kalendarzy, zadań, notatek i kontaktów od założenia konta Nexus Home, bez obowiązku zakładania adresu | nowe (decyzja „Konto Stalwarta dla każdego konta Nexus Home”); mechanizm zakładania kont `stalwart-client/src/client.ts` (`createUser`), konto przed pierwszym logowaniem OIDC (`tests/integration/oidc-directory.test.ts`) |
| Webmail: lista wirtualna, wątki, wyszukiwanie z operatorami, bezpieczny czytnik HTML z proxy obrazów, redaktor z cofnięciem wysyłki i wysyłką planowaną, załączniki, podpisy, odpowiedź automatyczna, reguły Sieve, skróty klawiszowe, praca offline (IndexedDB) | `nexus-mail/apps/web`, `packages/domain`, `packages/sync` (faza szyfrowania, ADR-0020, ADR-0021, ADR-0003, ADR-0004 w `docs/adr` kodu Nexus Mail 1.0) |
| Odświeżanie na żywo (JMAP push SSE) | `packages/jmap-client/src/push.ts` (opóźnienie 0,3–0,45 s) |
| Podpowiedzi adresatów z książki adresowej i ostatnio używanych | `nexus-contacts` (`docs/architecture/contacts.md`) przez `suggest-client`, `GET /api/contacts/v1/suggestions` i `POST /api/contacts/v1/suggestions/usage` (`docs/architecture/contacts.md`, decyzja „„Ostatnio używane” zasila trasa `POST /api/contacts/v1/suggestions/usage`”); dziś `apps/web/src/components/mail-app.tsx` `suggestAddresses` (wiersz 86) na `ContactsApi.search` |
| Powiadomienia o nowej poczcie w tle | `notifier` (`docs/architecture/chat.md`) zasilany zdarzeniem `mail.message.received`, wycofanie po `mail.message.updated` z `seen = true` |
| Programy pocztowe: IMAP 993, Submission 465/587, hasła aplikacji, autokonfiguracja | `packages/jmap-client/src/app-passwords.ts`, `nexus-ai/deploy/poczta/www/autoconfig` |
| Eksport korespondencji (pobranie albo zapis w Nexus Cloud, folder `/Nexus Mail/`) | `nexus-ai/backend/nexus/skrzynki/eksport.py` (wzorzec) |

## 2. Decyzje wiążące

| Nr | Decyzja | Uzasadnienie (fakty z kodu) | Odrzucone warianty |
|---|---|---|---|
| Decyzja 1 | **Jeden Stalwart** na Nexus 1.0: instancja produkcyjna `@nexus.mail.pl` i `@danaco-nexus.pl` (dziś `poczta`, Stalwart 0.16.24, RocksDB `<katalog serwera poczty>/server/dane`, 11 831 920 B, 11 kont systemowych, 0 skrzynek klientów — inwentarz migracja z Nexusa 1.0 – poza planem 2.0 2.3) zostaje **w miejscu** i przechodzi na plan generowany przez `packages/stalwart-plan` z Nexus Mail. Ręczny plan `nexus-ai/deploy/poczta/konfiguracja.ndjson` + `plan.py` + `zastosuj.sh` wygasa. Zgodne z decyzją decyzja 6 (migracja z Nexusa 1.0 – poza planem 2.0) („adopcja na miejscu”). | Ta sama wersja serwera po obu stronach (`deploy/poczta/README.md`: 0.16.24; `nexus-mail-server/README.md`: 0.16.24; binarium `<katalog serwera poczty>/server/app/0.16.24` z `SHA256SUMS`); plan Nexus Mail jest nadzbiorem (katalog OIDC, webhooki, antyspam, ClamAV milter, DKIM RSA+Ed25519, limity nowych kont — `plan.ts` `buildPlan`); kontrola wdrożenia Stalwarta 9/9 i E2E 20/20 na żywym Stalwarcie. Przejście w miejscu nie przenosi danych. | Nowa instancja z Compose (`nexus-mail-infra/compose`) i przeniesienie skrzynek — odrzucone: druga kopia danych, zmiana portów 25/465/587/993 i ryzyko doręczalności bez korzyści. Pozostawienie `deploy/poczta` — odrzucone: dwa źródła konfiguracji jednego serwera. |
| D2 | Stalwart na produkcji działa jako **jednostka systemd** `danaco-nexus-mail-stalwart` (rejestr `docs/architecture/platform.md`, część E, rozdział „Tabela docelowa: 26 składników”; dziś `poczta`: `<katalog serwera poczty>/server/app/<wersja>`, `ProtectSystem=strict`), konto `nexus-mail`. Compose z `nexus-mail-infra` zostaje wyłącznie stosem testowym kontroli jakości (kontenery, sieć izolowana). | Wszystkie usługi produkcyjne Nexusa to `danaco-nexus-*` w systemd; `docs/architecture/platform.md`, część E, decyzja „Obserwowalność jako jednostki systemd zamiast Docker Compose z `nexus-mail-infra`”. | Docker na produkcji — odrzucony: odrębny model wydań i kopii. |
| Decyzja 3 | **Katalog OIDC Nexus Home** (`nexus-identity`) zamiast `nexus-mail-accounts`: obiekt `Directory` typu `Oidc` w planie (`plan.ts` `directoryOperation`) z parametrami: `issuerUrl` = wystawca identity, `requireAudience` = `nexus-mail`, `requireScopes` = [`nexus.mail.write`], **`claimUsername` = `nexus_mail_account`** (decyzja „Nazwa użytkownika w Stalwarcie = oświadczenie `nexus_mail_account`”, `docs/architecture/identity.md`, rozdział „Stalwart (Nexus Mail) — katalog OIDC”), `claimName` = `name`; katalog przypisany domenom `nexus.mail.pl` i `accounts.nexus.invalid` (`domainsOperation`: `directoryId`). Domena `danaco-nexus.pl` (7 kont: `postmaster`, `abuse`, `dmarc`, `tlsrpt`, `noreply`, `support`, `administrator`) zostaje w katalogu wewnętrznym z logowaniem hasłem. 4 konta systemowe `nexus.mail.pl` (`postmaster`, `abuse`, `dmarc`, `tlsrpt`) zostają kontami odbiorczymi bez logowania hasłem; czyta je operator przez dostęp usługowy (decyzja „Zdarzenia ze Stalwarta bez osobnego procesu mostu”). | Plan już obsługuje katalog na domenę; konto musi istnieć przed pierwszym logowaniem (`tests/integration/oidc-directory.test.ts`, przypadek „maps a token to the pre-created account”); wartość oświadczenia ma postać adresu `<nazwa>@<domena>` i jest odwzorowywana na `x:Account` `name` + `domainId` (ten sam test, wiersze 150–164); w AGPL katalog OIDC przyjmuje tylko `Bearer` (fakty `docs/architecture/identity.md`, rozdział „Stalwart (Nexus Mail) — katalog OIDC”). | Utrzymanie `nexus-mail-accounts` jako drugiego dostawcy — odrzucone (jeden dostawca OIDC — `nexus-identity`). |
| Decyzja 4 | **Nazwa użytkownika w Stalwarcie = oświadczenie `nexus_mail_account`** w tokenie z `aud` `nexus-mail`: adres skrzynki (`accounts.mailbox_address` w `nexus-identity`), a gdy skrzynki nie ma — adres techniczny `u<sub bez myślników>@accounts.nexus.invalid` (decyzja „Konto Stalwarta dla każdego konta Nexus Home”). `nexus-identity` **wydaje token `aud` `nexus-mail` każdemu aktywnemu kontu**. Oświadczenie `nexus_mailbox` zostaje opcjonalne (adres skrzynki do wyświetlania, brak gdy skrzynki nie ma); `email` Nexus Home pozostaje adresem kontaktowym. Realizuje krok „Kontrakty SSO po stronie identity”: wyliczanie `nexus_mail_account` z `mailbox_address` albo `sub`, bez nowej kolumny. | wymaganie z plan wykonawczy `contacts` (poza repozytorium) o działaniu Calendar i Contacts w Free bez skrzynki: Calendar i Contacts działają w Free bez adresu `@nexus.mail.pl` i łączą się ze Stalwartem tokenem z `aud` `nexus-mail` uzyskanym parametrem `resource` (RFC 8707; klienci `nexus-calendar-web`, `nexus-contacts-web` w `docs/architecture/identity.md`, rozdział „Rejestr klientów OIDC (25 repozytoriów)”); bez tokenu dla kont bez skrzynki obie aplikacje nie działałyby. ADR-0022 Nexus Mail rozwiązywał konflikt podmianą `email`; w Nexus Home `email` bywa adresem zewnętrznym. | `claimUsername` = `nexus_mailbox` z odmową tokenu bez skrzynki — odrzucone: łamie wymaganie o działaniu Calendar i Contacts w Free bez skrzynki. `claimUsername` = `sub` — odrzucone: katalog Stalwarta odwzorowuje wartość postaci adresu na nazwę i domenę konta (decyzja „Katalog OIDC Nexus Home”). Podmiana `email` per odbiorca — odrzucona. |
| Decyzja 5 | Stalwart jest **wspólnym magazynem** poczty, kalendarzy, zadań (JSCalendar `Task`), notatek (skrzynka `Notes`, decyzja `docs/architecture/calendar.md` „Notatki = wiadomości w skrzynce IMAP `Notes` konta Stalwarta”) i kontaktów. Wdrożenie, plan, aktualizacje wersji, kopie (wyłącznie w ramach zatwierdzonej automatyzacji właściciela) i wystawienie protokołów należą do `nexus-mail`; `nexus-calendar` i `nexus-contacts` są klientami JMAP/DAV. | kalendarz i kontakty: `CalendarApi`, `ContactsApi`, notatki w `jmap-client` sprawdzone E2E na Stalwarcie (`calendar.spec.ts`, `contacts.spec.ts`, `notes.spec.ts`, `invitations.spec.ts`). | Osobny serwer CalDAV/CardDAV (na przykład Nextcloud) — odrzucony: dwa magazyny i dwa mechanizmy push. |
| Decyzja 6 | Płaszczyzna sterowania (`control-plane`, NestJS) jest **jedynym** zarządcą kont i skrzynek Stalwarta: przejmuje cykl życia z `nexus-ai/backend/nexus/skrzynki/uzgodnienie.py` (wstrzymanie bez uprawnienia, eksport i usunięcie po 30 dniach, lista nowych skrzynek, pomiar zajętości) i zakłada konta danych bez skrzynki (decyzja „Konto Stalwarta dla każdego konta Nexus Home”). Moduł `skrzynki` Nexus AI wygasa. | Dwa uzgodnienia nad jednym Stalwartem wzajemnie by się znosiły (`uslugi.py` `limit_planu`, `uzgodnienie.py`). | — |
| Decyzja 7 | Webmail korzysta z JMAP wyłącznie przez **BFF** (`/jmap/*` z sesją po stronie serwera, ADR-0021). Publiczny host JMAP/DAV wystawia Caddy tylko dla klientów natywnych, programów CalDAV/CardDAV i `nexus-calendar`/`nexus-contacts`, z listą dozwolonych ścieżek. API zarządzania Stalwarta (`x:*`, `/api`, `/admin`, `/login`) nie jest wystawiane. | Dziś Stalwart nie ma nasłuchu HTTPS (`deploy/caddy/poczta.caddy`: „WebUI i JMAP nie są tu wystawione”), zarządzanie na `127.0.0.1:<port>`. | Wystawienie całego nasłuchu HTTP Stalwarta — odrzucone. |
| Decyzja 8 | **Push w tle przez `notifier` (`docs/architecture/chat.md`)**. Webmail nie rejestruje `PushSubscription` w Stalwarcie (`WebPushApi`, `apps/web/public/sw.js`); zostaje push SSE (EventSource JMAP) dla otwartej karty. Wycofanie powiadomienia po przeczytaniu: `mail.message.updated` z `seen = true` (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Koperta (wiążąca)”; typ `mail.message.read` nie powstaje). | `docs/architecture/overview.md`, rozdział „Reguła „Free bez AI”” i załącznik „Kontrakty wspólne — treść pełna”: aplikacja nie wysyła push samodzielnie. | `PushSubscription` Stalwarta na adres backendu — odrzucone (decyzja „Zdarzenia ze Stalwarta bez osobnego procesu mostu”). |
| Decyzja 9 | Konta zewnętrzne (Gmail, Microsoft 365, dowolny IMAP) **nie wchodzą do Free webmaila** w pierwszym wydaniu. | ADR-0023 (konta IMAP tylko w klientach natywnych); faza OAuth Google/Microsoft zablokowane zewnętrznie (`nexus-mail/BLOCKERS.md` (stan z 03.10.2026; plik usunięty później w Nexusie 1.0): CASA, Entra ID). Dzisiejsze konta IMAP użytkowników Nexus AI — wymaganie migracyjne. | Klient IMAP w BFF — odrzucony: przechowywanie cudzych haseł na serwerze w Free. |
| Decyzja 10 | Klienci natywni: `apps/desktop` (Tauri 2) i `apps/mobile` (Expo 57) **zostają w repozytorium `nexus-mail` zamrożeni** (bez nowych funkcji, kontrola jakości dalej obowiązuje) do decyzji rozwiązania „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” (`docs/adr/0009-mobile-and-desktop-clients.md`) o jednym stosie klientów. Identyfikatory klientów OIDC według `docs/architecture/identity.md`: `nexus-mail-desktop`, `nexus-mail-mobile`. | faza klientów natywnych w toku; APK zbudowany i test Maestro zaliczony; sklepy i podpisy zablokowane zewnętrznie. | Usunięcie teraz — odrzucone (utrata zweryfikowanej pracy przed decyzją rozwiązania „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”). |
| Decyzja 11 | **Zdarzenia ze Stalwarta bez osobnego procesu mostu (`docs/adr/0004-shared-data-and-sync.md`, decyzja „Zdarzenia Stalwarta publikują właściciele typów”).** Typy `mail.*` publikuje **moduł `events` płaszczyzny sterowania** (`apps/control-plane/src/events`, `source` = `nexus-mail/control-plane`). Mechanizm: (1) webhooki Stalwarta `message-ingest.ham`, `message-ingest.spam` (już na liście `WEBHOOK_EVENTS`, `plan.ts` wiersze 61–62), `delivery.*`, `queue.*` na `POST /internal/webhooks/stalwart` (podpis HMAC-SHA256, `trace.service.ts`) — zdarzenia MTA i cyklu życia skrzynki zapisywane do `event_outbox` w transakcji webhooka lub operacji; (2) przegląd `Email/changes` i `Mailbox/changes` modułem **`changes-feed`** z `@nexus/jmap-client`, wyzwalany webhookiem `message-ingest.*`, sygnałem budzenia od BFF po zapisie przez webmaila (pub/sub `mail:wake:<accountId>` w instancji ogólnej Valkey — dozwolone wewnątrz aplikacji, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Architektura”) i co 15 min dla kont aktywnych w ostatniej dobie; (3) wiersze `event_outbox` i nowy stan `jmap_change_state` zapisywane w jednej transakcji, publikację wykonuje przekaźnik `OutboxRelay` z `@nexus/events` (`docs/adr/0004-shared-data-and-sync.md`, decyzja „Publikacja wyłącznie przez `event_outbox` w transakcji zmiany” i rozdział „Źródła zdarzeń z magazynów, które nie publikują same”); (4) skrzynka `Notes` i jej podfoldery oraz typy `Calendar*`, `AddressBook`, `ContactCard` pomijane (wymaganie z plan wykonawczy `contacts` (poza repozytorium) o pomijaniu skrzynki `Notes` i typów kalendarza i kontaktów w przeglądzie zmian). Dostęp do cudzych kont: klucz API Stalwarta konta usługowego `svc-mail-events` tylko do odczytu (`Email/get`, `Email/changes`, `Mailbox/get`, `Mailbox/changes`, `Thread/get`), `allowedIps` = `127.0.0.1`. Subskrypcje JMAP push dla budzenia przeglądu utrzymują wyłącznie procesy `docs/architecture/calendar.md` (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Źródła zdarzeń z magazynów, które nie publikują same”). | Klucz administracyjny już dziś wykonuje JMAP na cudzych kontach (`stalwart-client/src/client.ts` `destroyEmailsBefore`: `Email/query`, `Email/set` z `accountId` konta klienta; test `retention`); klucze mają `permissions` i `allowedIps` (`createAppPassword`, wiersz 404). Jeden nadawca strumienia `nexus:events:mail` = jeden użytkownik ACL `nexus_mail` (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Instancje i środowiska”). Moduł `changes-feed` w pakiecie daje `docs/architecture/calendar.md` ten sam mechanizm bez kopiowania kodu. | Osobny proces `mail-events-bridge` — odrzucony (`docs/adr/0004-shared-data-and-sync.md`, decyzja „Zdarzenia Stalwarta publikują właściciele typów”): dodatkowa jednostka bez korzyści przy ruchu jednego serwera. `bus.publish` z punktem kontrolnym zapisywanym po `XADD` — odrzucone (`docs/adr/0004-shared-data-and-sync.md`, decyzja „Publikacja wyłącznie przez `event_outbox` w transakcji zmiany”: duplikat albo utrata zdarzenia przy awarii). Publikacja `calendar.*`/`contacts.*` przez Mail — odrzucona (`docs/architecture/calendar.md`, decyzja „Jedynym nadawcą `calendar.*` jest proces `worker` repozytorium `nexus-calendar`”, `docs/architecture/contacts.md`, decyzja „Nadawcą zmian `contacts.*` jest proces `worker` repozytorium `nexus-contacts`”). `PushSubscription` Stalwarta na adres backendu — odrzucone: Stalwart wysyła wtedy tylko `StateChange` bez treści zmian. |
| Decyzja 12 | **Licznik przestrzeni: Mail mierzy i raportuje składową `mail`** do `nexus-billing` (`docs/adr/0004-shared-data-and-sync.md`, decyzje „Jeden licznik przestrzeni” i „Publikacja wyłącznie przez `event_outbox` w transakcji zmiany”): `PUT /api/billing/v1/internal/entitlements/{sub}/usage/storage.bytes` z `{"component": "mail", "value", "measured_at"}` (`docs/architecture/billing.md`, część U, rozdział „Trasy dla usług”), zakres `nexus.billing.internal`, klient `report_usage` z `@nexus/entitlements` (krok „Biblioteka @nexus/entitlements”); pomiar starszy niż zapisany — 409 `konflikt`, odrzucany bez ponowienia. `value` = suma `usedDiskQuota` (`x:Account`) wszystkich kont Stalwarta użytkownika — także konta bez skrzynki (kalendarze, kontakty, notatki, jeżeli `usedDiskQuota` je obejmuje — pomiar w krokach „Środowiska planu production, test, przedsionek w stalwart-plan” i „Licznik”). Kwota Stalwarta (bezpiecznik, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Egzekwowanie”): wariant (a) `maxDiskQuota` = limit `storage.bytes`, wariant (b) `maxDiskQuota` = limit `mail.bytes`; nazwa metryki raportu ze zmiennej `DANACO_NEXUS_2_MAIL_USAGE_METRIC` (domyślnie `storage.bytes`) do decyzji właściciela (`docs/architecture/billing.md`, część U, sprawa „Limit poczty w Free”). Załącznik dodawany przez webmail: rezerwacja `POST /api/billing/v1/entitlements/{sub}/reservations` `{metric, amount, ttl_s}` przed przesłaniem blobu, `commit` po zapisie (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Egzekwowanie”); odmowa rezerwacji (429 `limit-planu`) — BFF zwraca 429 `limit-planu` (`docs/adr/0004-shared-data-and-sync.md`, decyzja „Przekroczenie przestrzeni”). | Poświadczenia API zarządzania Stalwartem ma wyłącznie `nexus-mail` (właściciel magazynu raportuje jego zużycie, `docs/adr/0004-shared-data-and-sync.md`, decyzja „Jeden licznik przestrzeni”); pomiar już jest w kodzie (`x:Account` `usedDiskQuota`, `uslugi.py` `odswiez_uzycie`; `GET /v1/mailboxes/{id}/quota` w `mailboxes.controller.ts` w. 56–59). | Raport do `nexus-cloud` (`…/storage-usage/users/{sub}/sources/mail`) — odrzucony: magazynem licznika jest `nexus-billing` (`docs/adr/0004-shared-data-and-sync.md`, decyzja „Jeden licznik przestrzeni”). Zdarzenie `mail.usage.measured` — odrzucone (`docs/adr/0004-shared-data-and-sync.md`, decyzja „Jeden licznik przestrzeni”). Blokada załączników po zdarzeniu progu zużycia — odrzucona; egzekwuje rezerwacja. |
| Decyzja 13 | **Brak zdarzenia `mail.message.sent`.** Podpowiedzi „ostatnio używane” zasila jeden mechanizm `docs/architecture/contacts.md`, decyzja „„Ostatnio używane” zasila trasa `POST /api/contacts/v1/suggestions/usage`”: BFF webmaila po udanym `EmailSubmission/set` wywołuje tokenem użytkownika (odbiorca `nexus-contacts`, zakres `nexus.contacts.read`, parametr `resource` RFC 8707 — `docs/architecture/contacts.md`, decyzja „Zakres podpowiedzi: `GET /suggestions` przyjmuje `nexus.contacts.read`”) `POST /api/contacts/v1/suggestions/usage` `{"addresses": [{"address","display_name"}] (≤ 100), "context": "mail"}`; błąd lub 503 nie wpływa na wysyłkę (zapis w dzienniku bez adresów, metryka `mail_suggestions_usage_failed_total`). | Adresy korespondentów są treścią zakazaną w zdarzeniach (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Koperta (wiążąca)”, `forbidden-fields.json`); wywołanie synchroniczne tokenem użytkownika nie wymaga dostępu kontem usługowym do „Wysłanych”; `docs/architecture/contacts.md`, decyzja „„Ostatnio używane” zasila trasa `POST /api/contacts/v1/suggestions/usage`” nie konsumuje `mail.message.sent`. | `mail.message.sent` + `GET /api/mail/v1/sent-recipients/{id}` — odrzucone: dwa mechanizmy dla jednej funkcji (typ na liście „nie powstają”, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”). Odczyt „Wysłanych” przez `nexus-contacts` kontem usługowym (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Koperta (wiążąca)”) — odrzucony przez `docs/architecture/contacts.md`, decyzja „„Ostatnio używane” zasila trasa `POST /api/contacts/v1/suggestions/usage`”: rozszerza uprawnienia konta usługowego na treść poczty. |
| Decyzja 14 | **Zakładanie obiektów domyślnych:** przy zakładaniu konta Stalwarta (decyzja „Konto Stalwarta dla każdego konta Nexus Home”) `control-plane` tworzy w nim skrzynkę `Notes` (wymaganie `docs/architecture/calendar.md`, rozdział „Wymagania do planu Stalwarta (realizuje `mail`)”; `docs/architecture/calendar.md` zakłada ją dodatkowo leniwie — decyzja „Domyślny kalendarz „Kalendarz”, lista zadań „Zadania” i skrzynka `Notes` zakładane leniwie i idempotentnie”, operacja idempotentna). Kalendarz „Kalendarz”, listę „Zadania” i książkę adresową domyślną zakładają **leniwie** `nexus-calendar` i `nexus-contacts` przy pierwszym żądaniu (`docs/architecture/calendar.md`, decyzja „Domyślny kalendarz „Kalendarz”, lista zadań „Zadania” i skrzynka `Notes` zakładane leniwie i idempotentnie”, `docs/architecture/contacts.md`, decyzja „Domyślna książka adresowa zakładana leniwie przy pierwszym żądaniu”). Zdarzenie `mail.mailbox.created` ogłasza wyłącznie założenie adresu pocztowego; jego konsumentami są `search.indexer` i `home.events`. | `docs/architecture/calendar.md`, decyzja „Domyślny kalendarz „Kalendarz”, lista zadań „Zadania” i skrzynka `Notes` zakładane leniwie i idempotentnie”, i `docs/architecture/contacts.md`, decyzja „Domyślna książka adresowa zakładana leniwie przy pierwszym żądaniu”: odporność na kolejność zdarzeń i brak zależności od zdarzenia; konto Stalwarta istnieje wcześniej niż skrzynka (wymaganie z plan wykonawczy `contacts` (poza repozytorium) o działaniu Calendar i Contacts w Free bez skrzynki). | Konsumpcja `mail.mailbox.created` przez `calendar.provisioning` i `contacts.provisioning` — odrzucona: sprzeczna z `docs/architecture/calendar.md`, decyzja „Domyślny kalendarz „Kalendarz”, lista zadań „Zadania” i skrzynka `Notes` zakładane leniwie i idempotentnie” (konto bez skrzynki nie dostałoby kalendarza). `mail.account.provisioned` — nie powstaje. |
| Decyzja 15 | **Kontrola zdrowia: kontrakt platformy `docs/architecture/platform.md`, część E, rozdział „Kontrakt gotowości i kontrole `doctor`”** (rozstrzygnięcie „Kontrola stanu i metryki”) — `GET /health/live` i `GET /health/ready?rodzaj=lekka\|ciezka` (kształt `{"skladnik","wersja","kontrole":[…]}`, 503 gdy którakolwiek kontrola `ok=false`) na porcie usługi każdego procesu (Caddy nie wystawia `/health/*`), `/metrics` na porcie wewnętrznym (rozstrzygnięcie wiążące „Kontrola stanu i metryki”); kontrole obowiązkowe z obowiązku „Szkielet usługi” (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Składniki kontraktu”): baza, Stalwart `/health/live/ready`, JWKS, połączenie z szyną, opóźnienie konsumentów (`nexus_events_lag_seconds` > 300 s ostrzeżenie, > 1800 s błąd), wiek `event_outbox` (> 30 min błąd), wpisy w `nexus:events:dead:mail.events` (> 0 ostrzeżenie). Trasy `/api/mail/v1/internal/*` nie są wystawiane przez Caddy. Dotychczasowe `/health/ready` `control-plane` przechodzi pod tę nazwę. | `nexus-doctor` (krok „doctor/” planu `nexus-platform`) odpytuje ten kontrakt; jedna konwencja dla 26 składników. | Trasy zdrowia na porcie wewnętrznym — odrzucone (rozstrzygnięcie wiążące „Kontrola stanu i metryki”). |
| Decyzja 16 | **Porty, konta, bazy i jednostki z rejestru `nexus-platform/uslugi/skladniki.json`** (pozycja `n = 7`, blok 9270–9279, rozdział „Porty składnika”): produkcja 9270–9274, przedsionek składnika 9275/9276, przedsionek ekosystemu 9277/9278, procesy dodatkowe przedsionków i protokoły pocztowe ich Stalwartów z puli 9460–9499; konto `nexus-mail` (`nexus-mail-przedsionek`, `nexus-mail-test`); baza `nexus_mail` / rola `nexus_mail_app` (przedsionek `nexus_mail_przedsionek`, przedsionek ekosystemu `nexus_mail_test`, klaster 5434); użytkownik Valkey `nexus_mail` (instancja ogólna i szyna, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Instancje i środowiska”). Plik `dev-ports.json` (12080, 12110, 12143, 13001, 13002, 12525…) obowiązuje wyłącznie w kontenerach stosu testowego, w sieci izolowanej bez publikacji portów na hoście. | Rejestr `uslugi/skladniki.json` jest jedynym źródłem portów (`docs/architecture/platform.md`, część E, zasada przewodnia „jeden rejestr składników”); blok `9200 + 10·n` — rozstrzygnięcie wiążące „Porty”. | Porty 8960–8963 i blok `10000 + 10·n` — odrzucone (zakres 8930–8999 zajęty, rozstrzygnięcie „Porty”). |
| Decyzja 17 | **Usuwanie konta i eksport według rozstrzygnięć wiążących „Usunięcie konta” i „Eksport danych”.** Usunięcie: `control-plane` konsumuje `identity.account.deleted` w grupie `mail.events` (strumień `nexus:events:identity`; konto jest już zablokowane przez `nexus-identity`); skutek: usunięcie wszystkich kont Stalwarta użytkownika (poczta, kalendarze, zadania, kontakty, notatki — `docs/adr/0004-shared-data-and-sync.md`, rozdział „Co usuwa każdy odbiorca”), wierszy `nexus_mail` i haseł aplikacji; skrót adresu zostaje w `released_address_hashes`; po zakończeniu potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/mail` `{"deletion_id", "result": "deleted"}` (`Idempotency-Key` = `deletion_id`) tokenem klienta `nexus-mail-service` (`aud` `nexus-identity`, zakres `nexus.identity.internal`), najpóźniej 15 min od zdarzenia; ponowione zdarzenie z tym samym `deletion_id` nie wywołuje drugiego skutku (tabela `account_deletions`), konto nieznane — to samo potwierdzenie `deleted` (`docs/architecture/overview.md`, załącznik „Usunięcie konta i eksport danych”). Eksport: grupa `mail.events` konsumuje `identity.account.export_requested` `{export_id, deadline}` — część `mail` (`mbox` per folder bez `Notes`, `.sieve`, JSON ustawień) przesyłana `PUT /api/identity/v1/internal/exports/{id}/parts/mail` (`Content-Type: application/zip`, `Repr-Digest: sha-256=:<base64>:` RFC 9530; 201, powtórzenie z tym samym skrótem — 200), konto bez skrzynki — część pusta (ZIP z plikiem `README.txt`); po komplecie części `nexus-identity` publikuje `identity.account.export_ready`. Usunięcie **samej skrzynki** (bez konta) zostaje w Mail (`DELETE /api/mail/v1/mailbox`, karencja 30 dni); po nim konto Stalwarta wraca do adresu technicznego (decyzja „Konto Stalwarta dla każdego konta Nexus Home”), dane kalendarza i kontaktów zostają. | Protokół z potwierdzeniami zastępuje jednokrokowe `usun_dane_konta` (`nexus-ai/backend/nexus/usuwanie_konta.py`, kroki „skrzynki”, „poczta”); audyt 06 (błędy 14–15) wymaga potwierdzenia i ponawiania bez porzucenia — zapewnia je trwałość grupy konsumentów (`XACK` dopiero po potwierdzeniu) i koordynator `nexus-identity` oczekujący na komplet potwierdzeń. | Odbiorca HTTP doręczeń `nexus-identity` z odpowiedzią 204/202 — odrzucony (rozstrzygnięcie wiążące „Usunięcie konta”: konsumpcja zdarzenia). Zdarzenia potwierdzeń na szynie — odrzucone: potwierdzenie jest wywołaniem HTTP. |
| Decyzja 18 | **`packages/bff` i `packages/sync` są bibliotekami publikowanymi**: `@nexus/bff` (OIDC z PKCE, sesja serwerowa, CSP, CSRF, proxy JMAP) dla `nexus-calendar`, `nexus-contacts` i `nexus-password` (`docs/architecture/calendar.md`, decyzja „Aplikacja webowa mówi JMAP przez własny BFF zbudowany na bibliotece `@nexus/bff`”, `docs/architecture/contacts.md`, decyzja „Usługa API w TypeScript (NestJS 11), aplikacja webowa Next.js 16 + React 19 z BFF na bibliotece `@nexus/bff`”, `docs/architecture/password.md`, rozdział „Dostęp do magazynu prawdy: BFF Nexus Password i kontrakt REST `nexus-one` (właściciel `docs/architecture/one.md`)”); `@nexus/sync` z interfejsem `JmapTypeBackend<T>` (`get`, `changes`, `set`, `query`) i wywołaniem zwrotnym `onConflict(kind: "interactive" \| "background")` dla `Email`, `Mailbox`, `CalendarEvent`, `ContactCard` i notatek (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Reguły offline i konfliktów”, krok „Silnik offline @nexus/jmap-sync”). Dziś pakiety są prywatne: `@nexus-mail/bff` (`packages/bff/package.json`, `private: true`), `SyncEngine` zależy od `MailBackend` (`packages/sync/src/engine.ts` wiersz 18). Nazwy w rejestrze pakietów: `@nexus/jmap-client`, `@nexus/bff`, `@nexus/sync` (zakres `@nexus` w rejestrze Verdaccio `danaco-nexus-npm`, `docs/architecture/overview.md`, załącznik „Rejestr pakietów”, `docs/architecture/design.md`, decyzja „Rejestr pakietów: Verdaccio na serwerze”). | `docs/architecture/calendar.md` nie kopiuje kodu, tylko przypina wersję pakietu. | Kopia kodu BFF w `nexus-calendar` — odrzucona (dwie implementacje sesji). |
| Decyzja 19 | **Podpowiedzi adresów w webmailu przechodzą na `suggest-client` i `GET /api/contacts/v1/suggestions`** (`docs/architecture/contacts.md`, krok „Podpowiedzi adresów”), a zgłaszanie użytych adresów — na `POST /api/contacts/v1/suggestions/usage` z BFF (decyzja „Brak zdarzenia `mail.message.sent`”, wymaganie z plan wykonawczy `contacts` (poza repozytorium) o zgłaszaniu użytych adresów z BFF); `suggestAddresses` na `ContactsApi.search` (`mail-app.tsx` wiersze 86, 121, 542) usunięty. Gdy `nexus-contacts` jest niedostępny, pole adresata działa bez podpowiedzi, a wysyłka bez zgłoszenia użycia. | Dziś każdy znak pobiera do 1000 kart (`docs/architecture/contacts.md`, decyzja „Podpowiedzi adresów z indeksu pomocniczego w PostgreSQL (`address_suggestions`)”); jedno API podpowiedzi dla Mail, Calendar i Chat. | Zachowanie `ContactsApi.search` — odrzucone (`docs/architecture/contacts.md`, decyzja „Podpowiedzi adresów z indeksu pomocniczego w PostgreSQL (`address_suggestions`)”). |
| Decyzja 20 | **Konta systemowe jako interfejsy dla innych składników**: `noreply@danaco-nexus.pl` — Submission 587 z hasłem z katalogu wewnętrznego dla kanału e-mail `notifier` (`docs/architecture/chat.md`, krok „E-mail” rozwiązania „Powiadomienia w ekosystemie Nexus”), limity wysyłki konta podniesione do 1000/h i 5000/d (parametr `production.json`, wartość do zatwierdzenia przez właściciela), nagłówek `Auto-Submitted: auto-generated` nadaje `notifier`; `support@danaco-nexus.pl` — odczyt i oznaczanie flag przez JMAP dla importu zgłoszeń modułu `support` (`nexus-platform`, `docs/adr/0015-support-and-operations.md`, krok „Moduł support”) kluczem API konta usługowego `svc-support-import` ograniczonym do konta `support` i `allowedIps` = `127.0.0.1`; wysyłka odpowiedzi z `support@` przez Submission. | Konta istnieją w planie (`konfiguracja.ndjson` wiersz 4); `notifier` i moduł `support` nie mogą dostać klucza administracyjnego. | Nowy nadawca `powiadomienia@nexus.mail.pl` (wariant `docs/architecture/chat.md`) — odrzucony: wymaga DNS i reputacji drugiej domeny dla tej samej roli; `noreply@` ma już DKIM `r202609`/`e202609`. |
| Decyzja 21 | **Konto Stalwarta dla każdego konta Nexus Home (wymaganie z plan wykonawczy `contacts` (poza repozytorium) o działaniu Calendar i Contacts w Free bez skrzynki).** Grupa `mail.events` konsumuje `identity.account.created` (także z `method = migration` — konta przeniesione w oknie przełączenia migracji (poczta, kalendarze, MX `nexus.mail.pl`)) i wywołuje idempotentne `PUT /api/mail/v1/internal/stalwart-accounts/{sub}`: `x:Account` o nazwie `u<sub bez myślników>` w domenie technicznej **`accounts.nexus.invalid`** (TLD `.invalid` nigdy nie rozwiązuje się w DNS — RFC 6761 6.4 — więc z internetu nie da się do niej wysłać poczty), rola `account-without-mailbox` z `disabledPermissions` ∋ `emailSend`, `emailReceive`, `calendarSchedulingSend`, `calendarAlarmsSend` (nazwy z `SUSPENDED_PERMISSIONS`, `stalwart-client/src/client.ts` wiersze 7–19), kwota według decyzji „Licznik przestrzeni: Mail mierzy i raportuje składową `mail`”, skrzynka `Notes` (decyzja „Zakładanie obiektów domyślnych”), wiersz `stalwart_accounts`. Założenie skrzynki (`POST /api/mail/v1/mailbox`) **zmienia nazwę i domenę tego samego konta** (`x:Account/set` `update`: `name` = część lokalna, `domainId` = `nexus.mail.pl`, rola domyślna) — identyfikator konta Stalwarta i dane kalendarza, kontaktów i notatek zostają; `nexus-identity` dostaje `mailbox_address` (`PUT /api/identity/v1/internal/accounts/{sub}/mailbox`), więc `nexus_mail_account` w kolejnym tokenie wskazuje nowy adres; BFF odświeża token od razu po 201. Usunięcie skrzynki przywraca nazwę techniczną. Programy CalDAV/CardDAV kont bez skrzynki logują się adresem technicznym i hasłem aplikacji (`GET /api/mail/v1/client-settings` podaje login). **NIEZNANE — do sprawdzenia w kroku „Środowiska planu production, test, przedsionek w stalwart-plan”** (raport `raport-krok-3.json`): (1) czy Stalwart 0.16.24 przyjmuje domenę `accounts.nexus.invalid`; (2) czy `x:Account/set` zmienia `name` i `domainId` bez utraty danych i haseł aplikacji. Warianty zapasowe: (1) domena `accounts.danaco-nexus.pl` bez rekordów MX i A, z odrzuceniem `RCPT TO` dla tej domeny w planie; (2) adres skrzynki jako alias konta (`aliases: [{name, domainId: "nexus.mail.pl", enabled: true}]` — pole istnieje w `stalwart-client/src/client.ts` wiersz 38) i tożsamość JMAP `Identity` z tym adresem, `nexus_mail_account` pozostaje adresem technicznym. | Calendar i Contacts są aplikacjami Free niezależnymi od adresu pocztowego (zlecenie: organizacja w Free); jedno konto Stalwarta na użytkownika upraszcza usuwanie, licznik i katalog OIDC. Liczba kont = liczba kont Nexus Home; konto bez skrzynki nie ma kolejki wysyłki ani filtrów MTA. | Konto Stalwarta zakładane dopiero przy `POST /mailbox` — odrzucone: łamie wymaganie o działaniu Calendar i Contacts w Free bez skrzynki. Drugie konto Stalwarta dla poczty obok konta danych — odrzucone: dwa konta jednego użytkownika, kalendarz i poczta w różnych `accountId` (zaproszenia iTIP wymagają adresu w tym samym koncie). Zakładanie konta przez `nexus-calendar` — odrzucone: klucz administracyjny Stalwarta ma tylko `control-plane` (decyzje „Płaszczyzna sterowania jako jedyny zarządca kont i skrzynek” i „Webmail korzysta z JMAP wyłącznie przez BFF”). |

Skutek decyzji „Konto Stalwarta dla każdego konta Nexus Home” dla `docs/architecture/calendar.md` (do przyjęcia w `docs/architecture/calendar.md`): konto bez skrzynki nie wysyła zaproszeń iMIP do osób spoza Nexusa (`calendarSchedulingSend` wyłączone); `nexus-calendar` pokazuje przy zapraszaniu gości zewnętrznych komunikat z odnośnikiem do założenia adresu (`/mail/welcome`).

## 3. Repozytorium `nexus-mail` i moduły

Repozytorium `nexus-mail` (organizacja `DanacoGroup`) powstaje z połączenia monorepo `nexus-mail/nexus-mail` (klienci i pakiety) i `nexus-mail/nexus-mail-server` (plan i płaszczyzna sterowania). Oba są pnpm (`pnpm@12.4.2`, Node ≥ 24, TypeScript 6.0.3, Vitest 5, Playwright) — scalenie nie zmienia narzędzi. Zakładane z szablonu repozytorium platformy (krok „Szkielet repozytorium”) z wpiętym kontraktem `docs/adr/0004-shared-data-and-sync.md` (krok „Wpięcie kontraktu w szablon repozytorium”).

```
nexus-mail/
├── nexus-release.toml       deklaracja składnika dla potoku `docs/architecture/platform.md` część W (P.5)
├── extensions/premium.json    deklaracja punktów rozszerzeń Premium (format z załącznika „Punkty rozszerzeń Premium” w `docs/architecture/overview.md`)
├── apps/
│   ├── web/                 webmail: Next.js 16.3.7, React 19.3; BFF (route handlers) pod /api/mail/v1/: auth/*, jmap/*, me, render, image-proxy;
│   │                        po EmailSubmission/set: POST /api/contacts/v1/suggestions/usage (decyzja „Brak zdarzenia `mail.message.sent`”), sygnał mail:wake:<accountId> (decyzja „Zdarzenia ze Stalwarta bez osobnego procesu mostu”); rezerwacja załączników (decyzja „Licznik przestrzeni: Mail mierzy i raportuje składową `mail`”)
│   ├── control-plane/       NestJS: API publiczne /api/mail/v1/ (nasłuch +3), trasy usługowe i wewnętrzne (nasłuch +1): /api/mail/v1/internal/*, webhooki Stalwarta,
│   │                        konsument zdarzenia usunięcia konta, search-documents, notification-previews; moduły: public-api, stalwart-accounts, lifecycle, entitlements,
│   │                        usage, exports, account-lifecycle, events (changes-feed + webhooki → event_outbox), outbox, premium-prompts, health
│   ├── desktop/             Tauri 2 (zamrożony do decyzji rozwiązania „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”)
│   └── mobile/              Expo 57, klient OIDC `nexus-mail-mobile` (zamrożony do decyzji rozwiązania „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”)
├── packages/
│   ├── jmap-client/         @nexus/jmap-client — biblioteka publikowana (Mail, Calendar, Contacts, Notes, Push, AppPasswords, WebPush, changes-feed)
│   ├── bff/                 @nexus/bff — biblioteka publikowana (OIDC z PKCE, sesja serwerowa, CSP, CSRF, proxy JMAP)
│   ├── sync/                @nexus/sync — biblioteka publikowana (SyncEngine z JmapTypeBackend<T>, onConflict, IndexedDB, kolejka offline, łatki)
│   ├── domain/              logika poczty bez I/O: compose, html, search, sieve (wewnętrzny)
│   ├── stalwart-plan/       generator planu NDJSON Stalwarta + środowiska (produkcja, test, przedsionek)
│   ├── stalwart-client/     klient API zarządzania Stalwarta (JMAP x:*)
│   └── dns-zone/            generator i weryfikator rekordów DNS domen poczty
├── deploy/
│   ├── systemd/             szablony jednostek danaco-nexus-mail-* (rejestr platformy, część E 5.3), renderowane przez platformę
│   ├── caddy/               nexus-mail.caddy: webmail i BFF (+0), /api/mail/v1/* poza trasami BFF (+3), publiczne JMAP/DAV z listą dozwolonych, mail., mta-sts., autoconfig., nexus.mail.pl
│   ├── www/                 mta-sts/, autoconfig/, nexus-mail-pl/ (z nexus-ai/deploy/poczta/www)
│   └── environments/        parametry planu: production.json, test.json, przedsionek.json (bez sekretów)
├── tests/
│   ├── e2e/                 Playwright na żywym stosie (dziś 15 plików *.spec.ts w nexus-mail/tests/e2e) + wygenerowany premium-free-guard.spec.ts
│   ├── integration/         kontrola serwera: mail-server, oidc-directory, control-plane, quarantine, retention, events, stalwart-permissions, stalwart-accounts
│   ├── contract/            testy kontraktowe: zdarzenia (rejestr `docs/adr/0004-shared-data-and-sync.md`), search-documents (`docs/architecture/search.md`), notification-previews (`docs/adr/0007-notifications.md`), konsument usunięcia (`docs/architecture/identity.md`, rozdział „Usunięcie konta — jedna procedura”),
│   │                        część eksportu (krok „Eksport” w `docs/adr/0004-shared-data-and-sync.md`), konsument @nexus/*
│   ├── migration/           próba przejścia w miejscu (krok „Próba przejścia w miejscu na przedsionku”)
│   ├── stack/               stos kontroli z nexus-mail-infra/compose (bez assistant)
│   └── perf/                skrzynka 10 000 wiadomości
└── tools/dev-stack.sh     stos testowy: Stalwart na portach dev-ports.json w kontenerach, DNS stref testowych, SMTP sink, ClamAV milter
```

Uzasadnienie technologii: wszystkie elementy mają działający kod i testy (ponad 470 testów jednostkowych monorepo, 132 jednostkowe i kontrola integracyjna płaszczyzny sterowania, E2E 20/20); zmiana stosu nie daje korzyści. Moduł `events` w TypeScript korzysta z `@nexus/jmap-client` (`changes-feed`) i biblioteki szyny `@nexus/events` (krok „events-ts” w `docs/adr/0004-shared-data-and-sync.md`). Usuwane z repozytorium: `apps/account-center` (ustawienia poczty — `apps/web`, decyzja 9 `docs/architecture/home.md`; reszta — Nexus Home), `apps/admin` ( — panel operatora `nexus-platform`, krok „Przeniesienie funkcji poczty z nexus-mail-admin”), `packages/design-system` i `packages/brand` ( — `nexus-design`, krok „Migracja Nexus Mail” planu `nexus-design`), panel i trasa asystenta.

Moduł `changes-feed` (`packages/jmap-client/src/changes-feed.ts`, publikowany w `@nexus/jmap-client` od wersji 1.1.0): `createChangesFeed({client, accountId, dataTypes, filter, loadState, onChanges})` — `runOnce` (pętla `*/changes` od stanu z `loadState` do `hasMoreChanges = false`, wynik `{created, updated, destroyed, newState}` przekazywany do `onChanges`, który w jednej transakcji zapisuje wiersze `event_outbox` i nowy stan), obsługa `cannotCalculateChanges` (pełna lista `*/query` i porównanie z `known_mailboxes`), `filter` pomijający skrzynkę `Notes` z podfolderami dla typu `Email`. Budzenie należy do wywołującego: `control-plane` (webhook, sygnał BFF, przegląd okresowy) oraz procesy `worker` `docs/architecture/calendar.md` i `docs/architecture/contacts.md` (subskrypcja push).

## 4. Interfejsy

### 4.1 API REST `/api/mail/v1/`

Trasy powłoki w BFF (załącznik „Rejestr aplikacji”, `docs/adr/0008-design-system-and-navigation.md`, rozdział „Powłoka Nexus Home — kontrakt”): `GET /api/mail/v1/shell/context`, `PATCH /api/mail/v1/shell/preferences`, `GET /api/mail/v1/shell/suggest` (podpowiedzi Nexus Search przez `GET /api/search/v1/internal/accounts/{sub}/suggest`), `GET /api/mail/v1/shell/avatar`, `POST /api/mail/v1/auth/logout`; pomocniki `nexus-api-contracts` / `@nexus/api-contracts`; klient `nexus-mail-service` z zakresami `nexus.home.internal` i `nexus.search.internal`; zależność od kroków „Kontekst powłoki i API wewnętrzne powłoki” (plan `nexus-home`) i „@nexus/design-shell” (plan `nexus-design`).

Obsługuje `apps/control-plane` za Caddy (nasłuch publiczny +3). Uwierzytelnienie: token dostępu Nexus Home (ES256, JWKS `nexus-identity`, weryfikacja przez `@nexus/identity-client` — krok „Pakiety klienckie nexus-identity-client (Python) i @nexus/identity-client (TS)”), `sub` = właściciel. Błędy RFC 9457 z katalogu `nexus-platform/contracts/problemy.json` (`danaco-nexus.pl/problemy/<kod>`, `docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”), stronicowanie `cursor`/`limit`, czasy ISO 8601 UTC. Identyfikatory skrzynek = identyfikatory kont Stalwarta; nowe byty (eksporty, hasła aplikacji) — UUIDv7. Trasy usługowe (oznaczone „usługa”) działają **wyłącznie na nasłuchu wewnętrznym +1** (`127.0.0.1`, poza Caddy) i przyjmują tylko tokeny `client_credentials`; Caddy dodatkowo zwraca 404 dla ich ścieżek (test w kroku „deploy/”). Prefiks `/api/mail/v1/` według rozstrzygnięcia wiążącego „Prefiks tras”; trasy BFF webmaila (`/api/mail/v1/auth/*`, `jmap/*`, `me`, `render`, `image-proxy`) obsługuje proces webmaila (+0), pozostałe — `control-plane` (+3).

| Metoda | Trasa | Opis | Zakres |
|---|---|---|---|
| GET | `/api/mail/v1/mailbox` | skrzynka użytkownika: adres, stan (`active`, `suspended`, `deleting`), kwota, zużycie, koniec okresu ochronnego wysyłki nowego konta (14 dni); 404 `nie-znaleziono` gdy konto ma tylko adres techniczny (decyzja „Konto Stalwarta dla każdego konta Nexus Home”) | `nexus.mail.read` |
| GET | `/api/mail/v1/mailbox/availability?local_part=` | dostępność nazwy i do 8 propozycji (`adresy.py` `alternatywy`) | `nexus.mail.write` |
| POST | `/api/mail/v1/mailbox` | założenie skrzynki: rezerwacja `mail.mailboxes` (`POST /api/billing/v1/entitlements/{sub}/reservations`, Free: limit 1) — odmowa 429 `limit-planu` (`docs/architecture/billing.md`, część U, rozdział „Odpowiedzi 402 i pokrewne (`application/problem+json`)”); zmiana nazwy konta Stalwarta z technicznej na `<local_part>@nexus.mail.pl` (decyzja „Konto Stalwarta dla każdego konta Nexus Home”); `PUT /api/identity/v1/internal/accounts/{sub}/mailbox`; `commit` rezerwacji; `mail.mailbox.created`; odpowiedź 201 z `{"mailbox", "token_refresh_required": true}` | `nexus.mail.write` |
| DELETE | `/api/mail/v1/mailbox` | zlecenie usunięcia skrzynki: stan `deleting`, karencja 30 dni, eksport przed skasowaniem; po karencji konto Stalwarta wraca do adresu technicznego (dane kalendarza i kontaktów zostają) | `nexus.mail.write` |
| POST | `/api/mail/v1/mailbox/restore` | cofnięcie zlecenia usunięcia w karencji | `nexus.mail.write` |
| GET | `/api/mail/v1/mailbox/aliases` | aliasy skrzynki | `nexus.mail.read` |
| PUT | `/api/mail/v1/mailbox/aliases` | ustawienie aliasów (limit z API uprawnień, klucz `mail.aliases`) | `nexus.mail.write` |
| GET | `/api/mail/v1/app-passwords` | hasła aplikacji (etykieta, data; bez treści) — także dla konta bez skrzynki (CalDAV, CardDAV) | `nexus.mail.read` |
| POST | `/api/mail/v1/app-passwords` | nowe hasło aplikacji (`x:AppPassword`); treść zwracana raz | `nexus.mail.write` |
| DELETE | `/api/mail/v1/app-passwords/{id}` | odwołanie hasła aplikacji | `nexus.mail.write` |
| POST | `/api/mail/v1/exports` | eksport korespondencji: `{"destination": "download" \| "cloud", "folders": [...]}`; `cloud` — zapis trasą usługową `docs/architecture/cloud.md` do `/Nexus Mail/eksport-<RRRR-MM-DD>.zip` | `nexus.mail.write` |
| GET | `/api/mail/v1/exports/{id}` | stan eksportu, identyfikator pliku w Nexus Cloud (`file_id` z odpowiedzi `docs/architecture/cloud.md`) albo adres pobrania | `nexus.mail.read` |
| GET | `/api/mail/v1/exports/{id}/download` | archiwum ZIP (`mbox` per folder, `.eml`), strumieniowo; ważne 7 dni | `nexus.mail.read` |
| GET | `/api/mail/v1/usage` | zajętość kont Stalwarta użytkownika w bajtach, czas pomiaru, stan licznika `storage.bytes` (`used`, `limit`, składowe — z `GET /api/billing/v1/entitlements/{sub}`, `docs/architecture/billing.md` część U 2.6.2) | `nexus.mail.read` |
| GET | `/api/mail/v1/unread` | liczba nieprzeczytanych w Odebranych (plakietka powłoki Nexus Home); 0 dla konta bez skrzynki | `nexus.mail.read` |
| GET | `/api/mail/v1/client-settings` | ustawienia programów pocztowych: hosty, porty, metody, login (`nexus_mail_account`); dla konta bez skrzynki wyłącznie CalDAV i CardDAV | `nexus.mail.read` |
| POST | `/api/mail/v1/premium-extension-events` | zdarzenie lejka z punktu rozszerzenia (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”): `{"extension_id","kind":"viewed"\|"activated","surface","session_id"}` — `mail.premium_extension.<kind>`; `extension_id` spoza `extensions/premium.json` — 422 `walidacja` | `nexus.mail.read` |
| GET | `/api/mail/v1/internal/notification-previews/{object_id}?user_id=&kind=` | podgląd dla `notifier` według kontraktu `docs/adr/0007-notifications.md`: `data.object_id` = `data.object_id` zdarzenia (`<accountId>:<emailId>`), `kind` = `mail.new_message`; odpowiedź zgodna ze schematem `notification-preview.schema.json`: `actor.display_name` = nazwa nadawcy z `From` (≤ 80), `title` = temat (≤ 120, ucięty na granicy słowa), `body` = pierwszy wiersz treści tekstowej (≤ 120), `sensitive = true` i `body = null` dla OpenPGP/S/MIME, `generated_at`; 404 gdy wiadomość usunięta, w `Notes` albo `user_id` nie jest właścicielem; `Cache-Control: no-store`; p95 ≤ 300 ms; decyzję o wyświetleniu treści podejmuje `notifier` (`preview_mode`) | usługa: klient `nexus-home-service`, zakres **`nexus.mail.internal`** |
| GET | `/api/mail/v1/internal/search-documents/{id}?user_id=` | dokument `SearchDocument` `docs/architecture/search.md` (`schema_version` 1): `id` = `<accountId>:<emailId>`, `source` = `mail`, `kind` = `message`, `title` = temat, `body_text` ≤ 16 000 znaków (`text/plain` albo HTML po oczyszczeniu `packages/domain` html), `people` (nadawca, odbiorcy ≤ 50), `facets` (`mailbox_ids`, `has_attachment`, `thread_id`), `acl` (skrzynki współdzielone ADR-0030), `source_version` = stan JMAP, `sensitivity` = `metadata_only` dla OpenPGP/S/MIME, `deep_link` `/mail/message/<id>`; 404/410 — indeksator usuwa wpis | usługa: klient `nexus-search-service`, zakres `nexus.mail.internal` (`docs/architecture/search.md`) |
| GET | `/api/mail/v1/internal/search-documents?user_id=&cursor=&limit=` | lista do pełnej reindeksacji, ≤ 500 na stronę, kursor = stan `Email/changes` | jak wyżej |

Trasy BFF webmaila (`apps/web`, nasłuch +0, sesja cookie, bez tokenu w przeglądarce): `GET /api/mail/v1/auth/login`, `GET /api/mail/v1/auth/callback` (adres powrotu klienta `nexus-mail-web`, `docs/architecture/identity.md`, rozdział „Rejestr klientów OIDC (25 repozytoriów)”), `POST /api/mail/v1/auth/logout`, `GET|POST /api/mail/v1/jmap/*` (proxy JMAP, sesja JMAP pod `/api/mail/v1/jmap/session`; przy `…/jmap/upload` rezerwacja przez trasę wewnętrzną `control-plane`), `POST /api/mail/v1/render` (sanityzacja HTML), `GET /api/mail/v1/image-proxy` (obrazy zdalne), `GET /api/mail/v1/me`. Dzisiejsze trasy `/auth/*`, `/jmap/*`, `/.well-known/jmap`, `/api/render`, `/api/image-proxy`, `/api/me` przechodzą pod te nazwy (ścieżki `/jmap/*` i `/.well-known/jmap` na hoście poczty należą do Stalwarta, rozdział „Protokoły standardowe”); trasa `POST /api/assistant/{task}` wygasa. Wywołania wychodzące BFF: `GET /api/contacts/v1/suggestions` (przez `suggest-client`) i `POST /api/contacts/v1/suggestions/usage` (decyzja „Brak zdarzenia `mail.message.sent`”) tokenem użytkownika z `resource=nexus-contacts`.

Trasy wewnętrzne (nasłuch +1 procesu `control-plane`, bez Caddy):

| Metoda | Trasa | Wywołujący | Opis |
|---|---|---|---|
| GET, POST | `/api/mail/v1/internal/queues`, `/api/mail/v1/internal/queues/{kolejka}/items…` | panel operatora | kontrakt kolejek `docs/architecture/platform.md` część E: kolejka wychodząca Stalwarta, eksporty, `event_outbox` |
| POST | `/internal/webhooks/stalwart` | Stalwart | podpis HMAC-SHA256 (dziś `trace.service.ts`) |
| GET | `/api/mail/v1/internal/stalwart-accounts/{sub}` | usługi API Calendar i Contacts (klienci `nexus-calendar-service`, `nexus-contacts-service`, zakres `nexus.mail.internal`) | `{stalwart_account_id, login_address, kind}`; 404 dla konta bez wiersza `stalwart_accounts`; odpowiedź w pamięci podręcznej klienta ≤ 5 min |
| PUT | `/api/mail/v1/internal/stalwart-accounts/{sub}` | konsument `mail.events`, skrypt „Skrypt poczta” (krok planu migracji; klient `nexus-platform-migrations-service`, zakres `nexus.mail.internal`) | idempotentne zapewnienie konta Stalwarta (decyzja „Konto Stalwarta dla każdego konta Nexus Home”): 201 założone, 200 istnieje; konto `deleting`/usunięte w `nexus-identity` — 409 `konflikt` |
| POST | `/api/mail/v1/internal/share-drafts` | Nexus Home — przekazanie plików z ekranu udostępniania (krok „Organizacja Business i udostępnianie” planu `nexus-home`, klient `nexus-home-service`, zakres `nexus.mail.internal`) | `multipart/form-data`: pole `sub` i 1–10 plików (suma ≤ limit załączników skrzynki, domyślnie 25 MB); szkic w roli `drafts` skrzynki konta (`Blob/upload` + `Email/set` kluczem usługowym na koncie z `stalwart_accounts`); 201 `{draft_id, compose_url}` z `compose_url` = `https://mail.danaco-nexus.pl/compose?draft=<draft_id>`; 404 `nie-znaleziono` dla konta bez skrzynki (`kind = technical`); 413 `za-duze`; 429 `limit-planu` przy braku miejsca |
| POST | `/api/mail/v1/internal/upload-reservations` | BFF webmaila (sekret procesu z `LoadCredential`, tylko pętla zwrotna) | `{sub, bytes}` — rezerwacja `storage.bytes` w `nexus-billing`; 201 `{reservation_id}`; odmowa — 429 `limit-planu` |
| POST | `/api/mail/v1/internal/upload-reservations/{id}/commit`, `DELETE /api/mail/v1/internal/upload-reservations/{id}` | BFF webmaila | zatwierdzenie po udanym `/jmap/upload`, zwolnienie po błędzie |

API operatora `control-plane` `/v1/*` (domeny, DKIM, listy, organizacje, kwarantanna, retencja, ślad wiadomości, audyt — `apps/control-plane/openapi.json`) zostaje bez zmian jako API wewnętrzne dla panelu operatora `nexus-platform` (30 tras `/api/operator/v1/mail/…`, krok „Przeniesienie funkcji poczty z nexus-mail-admin”; token usługowy, nagłówek `x-nexus-actor`) na nasłuchu +1. Trasy samoobsługowe `/v1/me/domains` i `/v1/me/lists` są w Free wyłączone konfiguracją (`SELF_SERVICE_MAX_DOMAINS=0`, `SELF_SERVICE_MAX_LISTS=0` w `config.ts`).

Wywołania wychodzące `control-plane` (klient usługowy `nexus-mail-service`, `client_credentials`):

| Wywołanie | Właściciel | Stan | Wymaganie |
|---|---|---|---|
| zapis adresu skrzynki `PUT /api/identity/v1/internal/accounts/{sub}/mailbox` (409 przy zajętym adresie) | `tozsamosc` | jest (zakres `nexus.identity.internal`, klient `nexus-mail-service`); wartość `null` przy usunięciu skrzynki | krok „Kontrakty SSO po stronie identity” (wyliczanie `nexus_mail_account` i `aud` `nexus-mail` dla kont bez skrzynki, decyzja „Nazwa użytkownika w Stalwarcie = oświadczenie `nexus_mail_account`”) |
| odczyt profilu `GET /api/identity/v1/internal/accounts/{sub}` (`name`, `locale`, `status`, `nexus_mailbox`) | `tozsamosc` | jest (`nexus.identity.internal`) | brak |
| potwierdzenie usunięcia `POST /api/identity/v1/internal/deletions/{sub}/receipts/mail` | `tozsamosc` | jest (`docs/architecture/identity.md`, rozdział „Reguły potwierdzeń”; zakres `nexus.identity.internal`) | wpis `mail` na liście składników usuwania (krok „Procedura usunięcia konta”), klient usługi `nexus-mail-service` |
| uprawnienia `GET /api/billing/v1/entitlements/{sub}` (`mail.mailboxes`, `mail.aliases`, limit `storage.bytes`) | `platnosci` | krok „API uprawnień”, biblioteka `@nexus/entitlements` (krok „Biblioteka @nexus/entitlements”) | brak |
| rezerwacje `POST /api/billing/v1/entitlements/{sub}/reservations`, `…/{id}/commit`, `DELETE …/{id}` (`mail.mailboxes`, `storage.bytes`) | `platnosci` | krok „Rezerwacje limitów i liczniki”, zakres `nexus.billing.internal` | brak |
| raport zużycia `PUT /api/billing/v1/internal/entitlements/{sub}/usage/storage.bytes` `{component: "mail", value, measured_at}` | `platnosci` | krok „Rezerwacje limitów i liczniki”, zakres `nexus.billing.internal` | brak |
| część eksportu konta `PUT /api/identity/v1/internal/exports/{id}/parts/mail` | `tozsamosc` | jest (rozstrzygnięcie wiążące „Eksport danych”; zakres `nexus.identity.internal`) | brak |
| zapis archiwum eksportu skrzynki w Nexus Cloud `POST /api/cloud/v1/internal/users/{sub}/files` z nagłówkami `X-Target-Path: eksport-<RRRR-MM-DD>.zip` (względem korzenia `/Nexus Mail/`), `Content-Length`, `X-Content-Sha256`, `X-Conflict: rename` | `cloud` | jest w `docs/architecture/cloud.md` (rozdział „Trasy usługowe i wewnętrzne (token usługowy, port wewnętrzny)”, krok „Trasy usługowe dla aplikacji”; zakres `nexus.cloud.internal`, `aud` `nexus-cloud`): 201 `{file_id, path, etag, size_bytes, sha256}`; 413 rozmiar; 507 brak miejsca (rezerwacja `docs/architecture/cloud.md` przed odczytem treści); 422 `walidacja` (plik zainfekowany); 503 `usluga-niedostepna` | przy 507/503 archiwum zostaje do pobrania przez `GET /api/mail/v1/exports/{id}/download` |

### 4.2 Protokoły standardowe

| Protokół | Nasłuch Stalwarta | Wystawienie publiczne | Uwierzytelnienie |
|---|---|---|---|
| SMTP (MX) | `smtp` [::]:25 | `mail.danaco-nexus.pl`, MX obu domen | — (przekazywanie tylko po zalogowaniu); domena `accounts.nexus.invalid` bez MX |
| Submission | `submission` [::]:587 STARTTLS, `submissions` [::]:465 TLS | jak wyżej | hasło aplikacji (konta ze skrzynką); `noreply@`, `support@` — hasło katalogu wewnętrznego; konta bez skrzynki — `emailSend` wyłączone |
| IMAP | `imaptls` [::]:993 | jak wyżej | hasło aplikacji |
| JMAP (RFC 8620/8621, calendars, contacts, tasks, Sieve RFC 9661) | `http` 127.0.0.1:<port> (dziś 8080) | Caddy, host `mail.danaco-nexus.pl`: wyłącznie `/.well-known/jmap`, `/jmap/*`; webmail przez BFF | token Nexus Home z `aud` `nexus-mail` (katalog OIDC, `nexus_mail_account`) (także tokeny klientów `nexus-calendar-web`, `nexus-contacts-web` z `resource=nexus-mail`, RFC 8707) |
| CalDAV, CardDAV (RFC 4791, 6352, 6638) | `http` 127.0.0.1:<port> | Caddy: `/dav/*`, `/.well-known/caldav`, `/.well-known/carddav`; rekordy SRV `_caldavs._tcp`, `_carddavs._tcp` (`dns-zone/src/records.ts`) | token albo hasło aplikacji (login = `nexus_mail_account`) |
| ManageSieve | nie wystawiany | — | Sieve wyłącznie przez JMAP |
| POP3 | nie wystawiany | — | — |
| API zarządzania (`x:*`) | 127.0.0.1:<port> | **nigdy**; `control-plane` kluczem administracyjnym; moduł `events`, procesy `docs/architecture/calendar.md` i `docs/architecture/contacts.md` oraz moduł `support` kluczami usługowymi tylko do odczytu (decyzje „Zdarzenia ze Stalwarta bez osobnego procesu mostu” i „Konta systemowe jako interfejsy dla innych składników”, rozdział „Protokoły standardowe”) | klucz API z `allowedIps` = `127.0.0.1` |

Lista nasłuchów odpowiada dzisiejszemu `reconcile NetworkListener` z `deploy/poczta` (25, 587, 465, 993, HTTP lokalnie); plan Nexus Mail dostaje środowisko `production` z tą listą zamiast domyślnego kompletu z `plan.ts` (`LISTENERS`). Zmiana portu HTTP 8080 — 9272 następuje razem ze zmianą jednostki (krok „Miejsca dla aplikacji Free i usług Premium (19 składników)” planu `nexus-platform`) w kroku „Przełączenie produkcji w oknie przełączenia migracji (poczta, kalendarze, MX nexus.mail.pl)”.

Ustalenia planu Stalwarta wymagane przez `docs/architecture/calendar.md` (rozdział „Wymagania do planu Stalwarta (realizuje `mail`)”), `docs/architecture/contacts.md` (rozdział „Wymagania do planu Stalwarta (realizuje `mail`)”) i decyzję „Konto Stalwarta dla każdego konta Nexus Home” — wszystkie są kryteriami kroku „Środowiska planu production, test, przedsionek w stalwart-plan”:

| Wymaganie | Ustawienie w planie | Sprawdzenie |
|---|---|---|
| `calendarAlarmsSend` odebrane kontom Nexus (`docs/architecture/calendar.md`, decyzja „Przypomnienia dostarcza `notifier`”) | rola domyślna kont `nexus.mail.pl` i rola `account-without-mailbox` z `disabledPermissions` ∋ `calendarAlarmsSend` (uprawnienie istnieje: `stalwart-client/src/client.ts` `SUSPENDED_PERMISSIONS`) | test integracyjny: wydarzenie z alarmem e-mail `-PT1M` — po 2 min 0 wiadomości w SMTP sink |
| `CalendarScheduling.autoAddInvitations = false` jawnie (`docs/architecture/calendar.md`, decyzja „Zaproszenia: planowanie Stalwarta (iTIP wewnętrzny, iMIP do adresów zewnętrznych)”) | obiekt w planie | `plan.test.ts`: wartość obecna; test: zaproszenie z zewnątrz nie tworzy wydarzenia, tworzy `CalendarEventNotification` |
| skrzynka `Notes` przy zakładaniu konta Stalwarta | `control-plane` `StalwartAccountsService.ensure`: `Mailbox/set` `Notes` przed zatwierdzeniem wiersza `stalwart_accounts` (decyzja „Zakładanie obiektów domyślnych”) | test: nowe konto (także bez skrzynki) ma skrzynkę `Notes` |
| konto Stalwarta dla konta Nexus Home bez skrzynki (wymaganie z plan wykonawczy `contacts` (poza repozytorium) o działaniu Calendar i Contacts w Free bez skrzynki, decyzja „Konto Stalwarta dla każdego konta Nexus Home”) | domena `accounts.nexus.invalid` z katalogiem OIDC; rola `account-without-mailbox` (`emailSend`, `emailReceive`, `calendarSchedulingSend`, `calendarAlarmsSend` wyłączone) | test `stalwart-accounts`: token z `nexus_mail_account` = `u<sub>@accounts.nexus.invalid` otwiera sesję JMAP; `CalendarEvent/set` 201; `EmailSubmission/set` — `forbidden`; SMTP z zewnątrz na adres techniczny — 550 (wariant zapasowy domeny) albo brak trasy |
| zmiana nazwy konta przy założeniu skrzynki (decyzja „Konto Stalwarta dla każdego konta Nexus Home”) | `x:Account/set` `update` `name`, `domainId`, `permissions` `Inherit` | test: konto z 3 wydarzeniami, 2 kartami i 1 notatką — po zmianie nazwy ten sam `accountId`, 3/2/1 obiekty, hasło aplikacji CardDAV działa, token z nowym `nexus_mail_account` otwiera sesję; wynik albo wariant zapasowy (alias) w raporcie kroku „Środowiska planu production, test, przedsionek w stalwart-plan” |
| konto usługowe tylko do odczytu dla procesów `docs/architecture/calendar.md` (decyzja „Dostęp procesów w tle (przypomnienia, śledzenie zmian, dokumenty wyszukiwania, eksport konta) bez tokenu użytkownika”) | klucze API kont usługowych `svc-calendar-reminders` (`CalendarEvent/get`, `CalendarEvent/changes`, `Calendar/get`, `CalendarEventNotification/get`, `CalendarEventNotification/changes`, `Email/get`, `Email/changes` dla skrzynki `Notes`) i `svc-contacts-indexer` (`ContactCard/get`, `ContactCard/changes`, `AddressBook/get`), `allowedIps` = `127.0.0.1` — ten sam mechanizm co `svc-mail-events` (decyzja „Zdarzenia ze Stalwarta bez osobnego procesu mostu”); wariant (a) z `docs/architecture/calendar.md`, decyzja „Dostęp procesów w tle (przypomnienia, śledzenie zmian, dokumenty wyszukiwania, eksport konta) bez tokenu użytkownika” | test `stalwart-permissions`: klucz usługowy czyta `CalendarEvent/changes` konta B; `CalendarEvent/set` — `forbidden`; żądanie z adresu innego niż 127.0.0.1 — 401 |
| klucze zapisu dla usług API Calendar i Contacts (`docs/architecture/calendar.md`, decyzja „Dostęp usługi API do Stalwarta: klucz API konta usługowego `svc-calendar-api`”, `docs/architecture/contacts.md`, decyzja „Usługa API w TypeScript (NestJS 11), aplikacja webowa Next.js 16 + React 19 z BFF na bibliotece `@nexus/bff`”) | `svc-calendar-api` (`Calendar/*`, `CalendarEvent/*`, `CalendarEventNotification/*`, `Principal/get`, `Mailbox/get`, `Mailbox/set`, `Email/get`, `Email/set`, `Email/import`, `Blob/*`; zapis poczty ograniczony w kodzie API do skrzynki `Notes`) i `svc-contacts-api` (`AddressBook/*`, `ContactCard/*`, `Blob/*`); bez `EmailSubmission/*`, `Identity/*`, `x:*`; `allowedIps` = `127.0.0.1`; konto docelowe API wyznacza z `sub` tokenu przez `GET /api/mail/v1/internal/stalwart-accounts/{sub}` | test `stalwart-permissions`: `svc-contacts-api` — `CalendarEvent/set` `forbidden`; `svc-calendar-api` — `EmailSubmission/set` `forbidden`; żądanie z adresu innego niż 127.0.0.1 — 401 |
| katalog OIDC przyjmuje tokeny klientów `nexus-calendar-web` i `nexus-contacts-web` (`docs/architecture/identity.md`, rozdział „Rejestr klientów OIDC (25 repozytoriów)”: odbiorca `nexus-mail` przez `resource`, RFC 8707) | `requireAudience` = `nexus-mail`, `requireScopes` = [`nexus.mail.write`, `nexus.calendar.write`, `nexus.contacts.write`]; token niesie `nexus_mail_account` (krok „Kontrakty SSO po stronie identity”) | test `oidc-directory`: token `nexus-calendar-web` z `nexus.calendar.write` przyjęty; token z samym `nexus.mail.read` — 401; **NIEZNANE — do sprawdzenia w kroku „Środowiska planu production, test, przedsionek w stalwart-plan”**: czy `requireScopes` Stalwarta 0.16.24 przy kilku wartościach oznacza „wszystkie” czy „dowolna”; przy „wszystkie” wariant zapasowy: `requireScopes` puste, dostęp ogranicza `requireAudience` (odbiorcę `nexus-mail` dostają wyłącznie klienci, którym rejestr `nexus-identity` go przypisuje) |
| limit rozmiaru zdjęcia kontaktu (wartość z rozwiązania „Model uprawnień Free/Premium”) | limit rozmiaru obiektu JMAP `ContactCard` / blobu w planie (parametr `production.json`, domyślnie 256 KiB do decyzji rozwiązania „Model uprawnień Free/Premium”) | test: karta ze zdjęciem 1 MiB — odrzucona; 200 KiB — przyjęta |
| `trustContacts` dla kart z importu | `trustContacts: true` zostaje (`plan.ts` wiersz 416); karty z importu `docs/architecture/contacts.md` oznaczane właściwością JSContact `nexus:source = import`; **NIEZNANE — do sprawdzenia w kroku „Środowiska planu production, test, przedsionek w stalwart-plan”**: czy Stalwart 0.16.24 pozwala wyłączyć z zaufania karty z wybraną właściwością; jeśli nie — zostaje `true`, a import pokazuje ostrzeżenie (pomoc, `docs/adr/0015-support-and-operations.md`) | test: nadawca z karty importowanej — wynik filtra zapisany w raporcie kroku „Środowiska planu production, test, przedsionek w stalwart-plan” |
| publikacja JMAP, CalDAV, CardDAV, IMAP | Caddy (krok „deploy/”) | krok „deploy/” |

### 4.3 Zdarzenia (`docs/architecture/overview.md`, załączniki „Koperta zdarzeń i publikacja” i „Katalog zdarzeń fundamentu”; `docs/adr/0004-shared-data-and-sync.md`, rozdział „Szyna zdarzeń na Valkey”)

Koperta z załącznika „Koperta zdarzeń i publikacja” w `docs/architecture/overview.md` z polami opcjonalnymi `data.object_id`, `traceparent` (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Koperta (wiążąca)”): `id` (UUIDv7), `type`, `data_version`, `source` = `nexus-mail/control-plane`, `subject` (`sub` właściciela konta Stalwarta z `stalwart_accounts.subject`), `time` (RFC 3339 UTC z `Z`), `request_id` (UUID żądania albo `null` dla webhooków i przeglądu zmian), `data.object_id` (gdy rejestr ma `object_id_required = true`), `traceparent` (W3C), `data`. Wpis strumienia `nexus:events:mail` ma jedno pole `envelope` (≤ 8 KiB). Żadne zdarzenie nie niesie treści, tematu, nazw załączników ani adresów korespondentów (`forbidden-fields.json`). Schematy `data`: `nexus-platform/contracts/zdarzenia/<type>.v1.json`, typy w `contracts/zdarzenia/registry.json` — dopisywane PR do pakietu kontraktu w kroku „Zdarzenia i trasy dla innych składników”; publikacja typu spoza rejestru zatrzymuje kontrolę jakości (`nexus-contract check-events`, krok „nexus-contract check-events w kontroli jakości nadawcy i konsumenta” w `docs/adr/0004-shared-data-and-sync.md`).

Ścieżki publikacji w `control-plane`: (a) **`event_outbox`** w transakcji operacji API, webhooka lub zadania cyklu życia (przekaźnik `OutboxRelay` z `@nexus/events`, `FOR UPDATE SKIP LOCKED`, czyszczenie po 7 dniach) — typy `mail.mailbox.*`, `mail.delivery.failed`, `mail.sending.throttled`, `mail.quota.exceeded`, `mail.premium_extension.*`; (b) **`event_outbox` razem z punktem kontrolnym `jmap_change_state`** w jednej transakcji modułu `events` (`changes-feed`) — typy `mail.message.*` (`docs/adr/0004-shared-data-and-sync.md`, decyzja „Publikacja wyłącznie przez `event_outbox` w transakcji zmiany” i rozdział „Źródła zdarzeń z magazynów, które nie publikują same”). Obie ścieżki publikuje ten sam przekaźnik.

Publikowane:

| `type` | Wyzwalacz | `data.object_id` | `data` (v1) | Konsumenci (grupy) |
|---|---|---|---|---|
| `mail.mailbox.created` | `POST /mailbox` po zmianie nazwy konta Stalwarta i zapisie adresu w `nexus-identity` | id skrzynki | `address` (własny adres użytkownika), `probation_until` | `search.indexer`, `home.events` |
| `mail.mailbox.suspended` | brak uprawnienia, operator, nadużycie | id skrzynki | `reason` (`entitlement`, `operator`, `abuse`) | `home.notifier`, `home.events` |
| `mail.mailbox.resumed` | przywrócenie uprawnienia | id skrzynki | — | `home.notifier`, `home.events` |
| `mail.mailbox.deletion_scheduled` | `DELETE /mailbox` | id skrzynki | `delete_after` | `home.notifier` |
| `mail.mailbox.deleted` | koniec karencji | id skrzynki | `export_file_id` (identyfikator pliku w Cloud albo `null`) | `search.indexer` |
| `mail.message.received` | webhook `message-ingest.ham`/`.spam` + `Email/changes` (`created`, poza rolami `sent`, `drafts` i skrzynką `Notes`) | `<accountId>:<emailId>` | `mailbox_id`, `mailbox_role` (`inbox`, `junk`, `archive`, `trash`, `other`), `thread_id`, `size_bytes`, `has_attachments` | `home.notifier` (tylko `mailbox_role = inbox`), `search.indexer` |
| `mail.message.updated` | `Email/changes` (`updated`) | `<accountId>:<emailId>` | `mailbox_id`, `keywords_changed`, `mailboxes_changed`, `seen` | `search.indexer`, `home.notifier` (wycofanie powiadomienia przy `seen = true`) |
| `mail.message.deleted` | `Email/changes` (`destroyed`) | `<accountId>:<emailId>` | `mailbox_id` (ostatni znany z `jmap_change_state.known_mailboxes`, może być `null`) | `search.indexer` |
| `mail.message.quarantined` | webhook `message-ingest.spam` | `<accountId>:<emailId>` | `spam_score` | `home.events` |
| `mail.delivery.failed` | webhook `delivery.dsn-perm-fail`, `delivery.failed` dla nadawcy z naszej domeny | `queue_id` | `status` | `home.notifier` |
| `mail.sending.throttled` | webhook `queue.rate-limit-exceeded` | id skrzynki | `limit` (`hour`, `day`, `probation`) | `home.notifier`, `platform.audit` |
| `mail.quota.exceeded` | webhook `queue.quota-exceeded` | id skrzynki | `used_bytes`, `quota_bytes` | `home.notifier` |
| `mail.premium_extension.viewed` / `.activated` | `POST /api/mail/v1/premium-extension-events` | — | `extension_id`, `plan`, `surface`, `session_id`; w `activated` także `target` (`offer`, `service`) — `docs/architecture/billing.md` część U | `billing.funnel` |


Schemat ładunku `nexus-platform/contracts/zdarzenia/mail.message.received.v1.json`:

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "danaco-nexus.pl/schematy/zdarzenia/mail.message.received.v1.json",
  "type": "object",
  "additionalProperties": false,
  "required": ["mailbox_id", "mailbox_role", "thread_id", "size_bytes", "has_attachments"],
  "properties": {
    "mailbox_id": { "type": "string", "maxLength": 64 },
    "mailbox_role": { "enum": ["inbox", "junk", "archive", "trash", "other"] },
    "thread_id": { "type": "string", "maxLength": 64 },
    "size_bytes": { "type": "integer", "minimum": 0 },
    "has_attachments": { "type": "boolean" }
  }
}
```

Konsumowane — jedna grupa **`mail.events`** (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Strumienie i grupy konsumentów”), użytkownik Valkey szyny `nexus_mail` z prawami `+xreadgroup +xack +xautoclaim +xpending +xinfo +xgroup|createconsumer` do strumieni z tabeli i `+xadd` do `nexus:events:dead:mail.events` (lista generowana z rejestru, `nexus-events acl --rejestr`); deduplikacja `processed_events` w tej samej transakcji co skutek (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Konsumpcja i idempotencja”):

| Typ | Strumień | Działanie |
|---|---|---|
| `identity.account.created` | `nexus:events:identity` | `PUT /api/mail/v1/internal/stalwart-accounts/{sub}` — konto Stalwarta z adresem technicznym, skrzynka `Notes`, kwota (decyzja „Konto Stalwarta dla każdego konta Nexus Home”) |
| `identity.account.updated` | `nexus:events:identity` | aktualizacja `description` konta Stalwarta i nazwy w tożsamości wysyłki JMAP (`Identity/set` `name`) przy zmianie `name` |
| `identity.credentials.changed`, `identity.device.revoked` | `nexus:events:identity` | odwołanie haseł aplikacji urządzenia (`revokeAppPassword`) albo wszystkich przy zmianie poświadczeń |
| `identity.session.revoked` | `nexus:events:identity` | usunięcie sesji BFF `nexus:mail:session:<sid>` |
| `billing.entitlements.changed` | `nexus:events:billing` | przeliczenie uprawnień: wstrzymanie albo wznowienie skrzynki, `setQuota` = nowy limit (decyzja „Licznik przestrzeni: Mail mierzy i raportuje składową `mail`”); dobowe uzgodnienie (wzorzec `uzgodnienie.py`) zostaje jako bieg zapasowy |
| `identity.account.deleted` | `nexus:events:identity` | usunięcie kont Stalwarta, wierszy `nexus_mail` i haseł aplikacji, potwierdzenie `receipts/mail` (decyzja „Usuwanie konta i eksport według rozstrzygnięć wiążących”) |
| `identity.account.export_requested` | `nexus:events:identity` | część eksportu `mail` (decyzja „Usuwanie konta i eksport według rozstrzygnięć wiążących”) |

Stan przekroczenia przestrzeni nie jest konsumowany — egzekwuje go rezerwacja (decyzja „Licznik przestrzeni: Mail mierzy i raportuje składową `mail`”).

### 4.4 Zakresy OIDC, odbiorcy i klienci

| Zakres / oświadczenie | Odbiorca (`aud`) | Do czego |
|---|---|---|
| `nexus.mail.write` | `nexus-mail` | odczyt i zapis: API `/api/mail/v1/`, JMAP i DAV w Stalwarcie |
| `nexus.mail.read` | `nexus-mail` | tylko odczyt (powłoka Nexus Home: plakietka, karta; zdarzenia lejka) |
| oświadczenie `nexus_mail_account` | `nexus-mail` | `claimUsername` katalogu OIDC Stalwarta: adres skrzynki albo adres techniczny (decyzja „Nazwa użytkownika w Stalwarcie = oświadczenie `nexus_mail_account`”, krok „Kontrakty SSO po stronie identity”) |
| oświadczenie `nexus_mailbox` (opcjonalne) | `nexus-mail` | adres skrzynki do wyświetlania (`docs/architecture/identity.md`, decyzja „Oświadczenie `nexus_mail_account`”) |
| `nexus.calendar.write`, `nexus.contacts.write` (klienci `nexus-calendar-web`, `nexus-contacts-web`, `resource=nexus-mail`) | `nexus-mail` | dostęp Calendar i Contacts do JMAP/DAV tego samego serwera (rozdział „Protokoły standardowe”) |
| `nexus.contacts.read` (parametr `resource=nexus-contacts`) | `nexus-contacts` | BFF webmaila: `GET /suggestions`, `POST /suggestions/usage` (`docs/architecture/contacts.md`, decyzja „Zakres podpowiedzi: `GET /suggestions` przyjmuje `nexus.contacts.read`”) |
| `nexus.mail.internal` | `nexus-mail` | trasy wewnętrzne Mail, lista `x-nexus-clients`: `nexus-search-service` (`search-documents`, `docs/architecture/search.md`), `nexus-home-service` (`notification-previews` dla `notifier`, `docs/adr/0007-notifications.md`; `share-drafts` dla ekranu udostępniania, krok „Organizacja Business i udostępnianie” planu `nexus-home`), `nexus-platform-migrations-service` (`PUT stalwart-accounts`, decyzja „Konto Stalwarta dla każdego konta Nexus Home”), `nexus-calendar-service` i `nexus-contacts-service` (`GET stalwart-accounts`) |
| `nexus.identity.internal` | `nexus-identity` | klient `nexus-mail-service`: profil, zapis adresu skrzynki, potwierdzenia usunięcia |
| `nexus.billing.internal` | `nexus-billing` | klient `nexus-mail-service`: uprawnienia, rezerwacje, raport składowej `mail` (decyzja „Licznik przestrzeni: Mail mierzy i raportuje składową `mail`”) |
| `nexus.cloud.internal` | `nexus-cloud` | klient `nexus-mail-service`: zapis archiwum eksportu w korzeniu `/Nexus Mail/` (`docs/architecture/cloud.md`, rozdział „Trasy usługowe i wewnętrzne (token usługowy, port wewnętrzny)”) |

Klienci OIDC Nexus Mail w rejestrze `nexus-identity` (`docs/architecture/identity.md`, rozdział „Rejestr klientów OIDC (25 repozytoriów)”): `nexus-mail-web` — poufny BFF (tokeny po stronie serwera, ADR-0021; adres powrotu `{mail}/api/mail/v1/auth/callback`; zakresy `nexus.mail` i `nexus.contacts.read`, odbiorcy `nexus-mail` i `nexus-contacts`), `nexus-mail-desktop` (publiczny, pętla zwrotna RFC 8252), `nexus-mail-mobile` (publiczny, `pl.danaco.nexus.mail:/oauth/callback`), `nexus-mail-service` (poufny, `client_credentials`). Webmail i klienci natywni nigdy nie żądają `nexus.agent` (kontrola `nexus-contract check-extensions`, krok „nexus-contract check-extensions” w `docs/adr/0004-shared-data-and-sync.md`).

## 5. Model danych

### 5.1 Magazyny prawdy

| Dane | Magazyn | Uwagi |
|---|---|---|
| treść poczty, foldery, wątki, flagi, Sieve, odpowiedź automatyczna, tożsamości wysyłki, hasła aplikacji, kalendarze, zadania, notatki, kontakty | Stalwart, RocksDB `<katalog serwera poczty>/server/dane` (po kroku „Miejsca dla aplikacji Free i usług Premium (19 składników)” planu `nexus-platform`: katalog `dane/` składnika `mail` w układzie platformy) | jedyna kopia treści; baza Nexusa nie trzyma treści (zasada z `skrzynki/model.py`) |
| konta Stalwarta użytkowników, skrzynki, domeny, klucze DKIM (części publiczne), aliasy (odbicie), listy, organizacje, audyt, ślad wiadomości, `event_outbox`, punkty kontrolne JMAP, eksporty, przetworzone zdarzenia, usunięcia kont | PostgreSQL, baza `nexus_mail`, rola `nexus_mail_app` (klaster `danaco-nexus-2-postgres-production`, port 5436; przedsionki `nexus_mail_przedsionek` i `nexus_mail_test` w klastrze 5434) | migracje tylko do przodu (`database/migrations.ts`), faza `expand`/`contract` deklarowana w `nexus-release.toml` (`docs/architecture/platform.md`, część W, rozdział „Migracje baz: expand/contract”) |
| uprawnienia, limity, licznik `storage.bytes`, rezerwacje | `nexus-billing` (`usage_counters`, `limit_reservations` — `docs/architecture/billing.md`, część U, rozdziały „Liczniki zużycia” i „Model danych (wspólny z `platnosci`, baza `nexus_billing`)”), oświadczenia tokenu `nexus_plan`, `nexus_active` | Nexus Mail nie zaszywa wartości limitów; raportuje składową `mail` (decyzja „Licznik przestrzeni: Mail mierzy i raportuje składową `mail`”) |
| adres skrzynki (`mailbox_address`) | `nexus-identity` `accounts` | źródło `nexus_mailbox` i `nexus_mail_account` (decyzja „Nazwa użytkownika w Stalwarcie = oświadczenie `nexus_mail_account`”) |
| sesje webmaila, sygnały budzenia `mail:wake:*` | Valkey ogólny `danaco-nexus-valkey`, użytkownik `nexus_mail`, prefiks `nexus:mail:` (ADR-0021) | |
| strumień zdarzeń | Valkey szyny `danaco-nexus-valkey-events` (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Instancje i środowiska”), strumień `nexus:events:mail` | |
| replika offline | IndexedDB przeglądarki (`@nexus/sync`) | kopia robocza klienta, nie magazyn prawdy |

### 5.2 PostgreSQL `nexus_mail`

Tabele istniejące (`nexus-mail-server/apps/control-plane/src/database/migrations.ts`, migracje `0001`–`0004`) przechodzą bez zmian: `organizations` (id uuid PK), `domains` (name PK, `kind` system/customer), `dkim_keys` (id PK, `UNIQUE(domain, selector)`, etapy pending/active/retiring/retired), `mailboxes` (id PK = id konta Stalwarta, `address` UNIQUE, `owner_subject`, `kind` user/shared, `legal_hold`, `probation_until`), `released_addresses` (address PK, `reusable_after`), `audit_log` (bigserial), `message_trace` (bigserial, indeksy po `at`, `message_id`, `sender`, `recipient`), `list_owners`, `domain_owners`, `shared_mailbox_grants` (PK `mailbox_id, member_id`).

Nowe migracje (wszystkie w fazie `expand`):

| Migracja | Tabela / zmiana | Klucze i kolumny | Pochodzenie |
|---|---|---|---|
| `0005_mailbox_lifecycle` | `mailboxes` + kolumny | `state` (`active`, `suspended`, `deleting`), `suspended_at`, `delete_after`, `last_error` | `poczta_skrzynki` (`stan`, `wstrzymana_at`, `blad`) |
| `0006_released_address_hashes` | `released_address_hashes` | `address_sha256` bytea PK, `released_at` timestamptz; adres usuniętej skrzynki `@nexus.mail.pl` nie wraca do puli; kontrola dostępności sprawdza `released_addresses` i tę tabelę (nazwa zgodna z migracja z Nexusa 1.0 – poza planem 2.0 2.4.4) | `poczta_skrzynki_nagrobki` (SHA-256), `NagrobekAdresu` |
| `0007_app_passwords` | `app_passwords` | `id` uuid PK, `stalwart_account_id` FK — `stalwart_accounts` ON DELETE CASCADE, `stalwart_id`, `label`, `device_id` (z `nexus-identity`, NULL), `created_at` | `poczta_skrzynki_hasla` |
| `0008_exports` | `mailbox_exports` | `id` uuid PK, `mailbox_id` FK, `destination` (`download`, `cloud`, `account_export`), `account_export_id` uuid NULL, `requested_at`, `completed_at`, `cloud_file_id`, `local_path`, `expires_at`, `size_bytes`, `sha256`, `state`, `attempts`, `last_error` | `poczta_skrzynki.eksport_*` |
| `0009_event_outbox` | `event_outbox` — **DDL z rozdziału „Publikacja: `event_outbox`” w `docs/adr/0004-shared-data-and-sync.md` bez zmian**: `id` uuid PK (= `envelope.id`), `stream` text NOT NULL, `envelope` jsonb NOT NULL, `created_at` timestamptz NOT NULL DEFAULT now, `published_at` timestamptz, `attempts` integer NOT NULL DEFAULT 0, `last_error` text; indeks `event_outbox_pending ON event_outbox (created_at) WHERE published_at IS NULL` | przekaźnik w `control-plane`, czyszczenie po 7 dniach; kontrola `doctor`: najstarszy nieopublikowany > 5 min ostrzeżenie, > 30 min błąd | rozstrzygnięcie wiążące „Tabela wychodząca” |
| `0010_jmap_change_state` | `jmap_change_state` | PK `(account_id, data_type)`, `state`, `checked_at`, `dirty_at` (ustawiane webhookiem `message-ingest.*` i sygnałem BFF), `last_activity_at`, `known_mailboxes` jsonb (ostatnie `mailbox_id` do `mail.message.deleted`); zapis w jednej transakcji z wierszami `event_outbox` | moduł `events` (decyzja „Zdarzenia ze Stalwarta bez osobnego procesu mostu”) |
| `0011_processed_events` | `processed_events` | `group_name` text, `event_id` uuid, `processed_at` timestamptz, PK `(group_name, event_id)`; czyszczenie po 8 dniach | `docs/adr/0004-shared-data-and-sync.md`, rozdział „Konsumpcja i idempotencja” |
| `0012_account_deletions` | `account_deletions` | `deletion_id` uuid PK, `subject` uuid, `received_at`, `completed_at`, `result` (`deleted`), `counts` jsonb, `confirmed_at` (odpowiedź trasy `receipts`), `attempts`, `last_error`; ponowne zdarzenie z tym samym `deletion_id` — bez skutku i bez drugiego potwierdzenia | `docs/architecture/identity.md`, rozdział „Reguły potwierdzeń” (idempotencja) |
| `0013_stalwart_accounts` | `stalwart_accounts` | `subject` uuid PK (= `sub`), `stalwart_account_id` text UNIQUE, `login_address` text UNIQUE (`u<sub>@accounts.nexus.invalid` albo adres skrzynki), `kind` (`technical`, `mailbox`), `quota_bytes`, `used_bytes`, `measured_at` (znacznik raportu do `nexus-billing`, 409 dla starszych), `created_at`, `last_error`; `mailboxes.id` = `stalwart_accounts.stalwart_account_id` dla skrzynek użytkowników | nowe (decyzja „Konto Stalwarta dla każdego konta Nexus Home”); pomiar z `poczta_skrzynki.limit_bajtow`, `uzyte_bajty`, `pomiar_at` |

Kwota konta jest ustawiana w Stalwarcie (`stalwart-client` `setQuota`) i odbijana w `stalwart_accounts.quota_bytes`. Aliasy są w Stalwarcie (adresy konta), w PostgreSQL tylko do kontroli limitu i audytu. Domeny: `danaco-nexus.pl` i `nexus.mail.pl` jako `kind = system` (`SYSTEM_DOMAINS`), `accounts.nexus.invalid` jako nowy rodzaj `kind = technical` (bez DKIM, bez rekordów DNS); domeny własne klientów poza Free.

### 5.3 Limit Free i raport zużycia

| Wartość | Źródło | Zachowanie |
|---|---|---|
| liczba skrzynek | API uprawnień, cecha `mail.mailboxes` (Free = 1, zlecenie) | `POST /mailbox` rezerwuje `mail.mailboxes` (`amount` 1) przed zmianą nazwy konta, `commit` po zapisie w `nexus-identity`, zwolnienie przy błędzie; dziś stała `SELF_SERVICE_MAX_MAILBOXES`/`NEW_ACCOUNT_MAX_MAILBOXES` (`config.ts`) zastąpiona rezerwacją (`@nexus/entitlements`, krok „Rezerwacje limitów i liczniki”, 8); odmowa — 429 `limit-planu` z `limit_name` = `mail.mailboxes` |
| konto Stalwarta bez skrzynki | jedno na konto Nexus Home, poza limitem `mail.mailboxes` (decyzja „Konto Stalwarta dla każdego konta Nexus Home”) | nie wysyła i nie odbiera poczty; dane liczone w składowej `mail` |
| aliasy | cecha `mail.aliases` | dziś `SELF_SERVICE_MAX_ALIASES` = 10; wartość Free ustala rozwiązanie „Model uprawnień Free/Premium” (rekomendacja: 0 — ochrona przed nadużyciem darmowej domeny) |
| kwota konta Stalwarta | Free: limit `mail.bytes` 50 MB z załącznikami; plany płatne: poczta w miejscu planu (`storage.bytes`, składowa `mail`) — decyzja właściciela 04.10.2026 (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) | poczta przychodząca dochodzi do bezpiecznika Stalwarta, a po nim Stalwart odracza przyjęcie kodem 4xx (wymaganie `docs/adr/0004-shared-data-and-sync.md`, rozdział „Zachowanie aplikacji przy przekroczeniu”, test w kroku „Przedsionek repozytorium”); zmiana wariantu = zmiana `DANACO_NEXUS_2_MAIL_USAGE_METRIC` i odczytywanej cechy, bez zmiany kodu |
| raport zużycia | `PUT /api/billing/v1/internal/entitlements/{sub}/usage/storage.bytes` `{"component": "mail", "value", "measured_at"}` (decyzja „Licznik przestrzeni: Mail mierzy i raportuje składową `mail`”) | `value` = suma `usedDiskQuota` (`x:Account`) kont użytkownika (Free: jedno); wysyłany co 1 h oraz po `mail.message.received` z odstępem ≥ 5 min na konto, gdy zmiana ≥ 1 MB (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Model”); 409 `konflikt` — pomiar odrzucony bez ponowienia; zapis `stalwart_accounts.used_bytes`, `measured_at` |
| załącznik przy pełnej przestrzeni | rezerwacja `storage.bytes` przez `POST /api/mail/v1/internal/upload-reservations` przed `/jmap/upload` | odmowa — 429 `limit-planu` (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Egzekwowanie”) z `limit_name`, `limit`, `used`, `requested`, `manage_url` = `/home/storage`; wysyłanie bez załączników i odbiór działają (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Zachowanie aplikacji przy przekroczeniu”) |
| zakres `usedDiskQuota` | Stalwart 0.16.24 | **NIEZNANE — do sprawdzenia w kroku „Środowiska planu production, test, przedsionek w stalwart-plan”** (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Model”, krok „Licznik”): czy obejmuje kalendarze, kontakty i notatki; test: zapis notatki 1 MB i porównanie `usedDiskQuota` przed i po; wynik wpisany do `docs/adr/0004-shared-data-and-sync.md`, rozdział „Model” |

## 6. Zależności

| Składnik | Kierunek | Interfejs | Wymagane w kroku | Charakter |
|---|---|---|---|---|
| `tozsamosc` | korzysta z | OIDC Nexus Home: wystawca, JWKS ES256, `@nexus/identity-client` (krok „Pakiety klienckie nexus-identity-client (Python) i @nexus/identity-client (TS)”), rejestr klientów `nexus-mail-web`, `nexus-mail-desktop`, `nexus-mail-mobile`, `nexus-mail-service` (krok „Rejestr klientów i serwerów zasobów w bazie”), odbiorca `nexus-mail`, oświadczenia `nexus_mail_account` i `nexus_mailbox` (krok „Kontrakty SSO po stronie identity”), identity na przedsionku (krok „Identity na przedsionku ekosystemu z własną bazą”) | kroki „Przełączenie BFF webmaila, klientów natywnych (konfiguracja) i weryfikacji tokenów control-plane na OIDC Nexus Home”, „Środowiska planu production, test, przedsionek w stalwart-plan” i „Konta Stalwarta dla wszystkich kont Nexus Home” | twarda |
| `tozsamosc` | korzysta z | `PUT /api/identity/v1/internal/accounts/{sub}/mailbox`, `GET /api/identity/v1/internal/accounts/{sub}`, zdarzenia `identity.account.created`, `.updated`, `identity.device.revoked`, `identity.credentials.changed`, `identity.session.revoked` (outbox z kroku „Model docelowy”); wymiana tokenów RFC 8693 (sprawa „Wymiana tokenów RFC 8693 dla Agenta Nexus i usług Premium” w `docs/architecture/identity.md`) | kroki „control-plane”, „Konta Stalwarta dla wszystkich kont Nexus Home” i „Środowiska planu production, test, przedsionek w stalwart-plan” | twarda |
| `tozsamosc` | korzysta z | procedura usunięcia i eksportu (zdarzenia, potwierdzenia `receipts`, części eksportu, wpis `mail` w `deletion-consumers.json` — kroki „Rejestr klientów i serwerów zasobów w bazie” i „Procedura usunięcia konta”) | krok „Cykl życia konta” | twarda |
| `tozsamosc` | korzysta z | przeniesienie danych do `nexus_identity` i `mailbox_address` dla kont skrzynek (krok „Skrypt nexus-platform/migrations/tozsamosc/{przenies,sprawdz}.py”); wygaszenie `nexus-mail-accounts` (krok „Wygaszenie nexus-mail-accounts i funkcji kont nexus-account”) | kroki „Przełączenie produkcji w oknie przełączenia migracji (poczta, kalendarze, MX nexus.mail.pl)” i „Wygaszenie” | twarda |
| `platnosci` (`docs/architecture/billing.md` część U, repozytorium `nexus-billing`) | korzysta z | API uprawnień `GET /api/billing/v1/entitlements/{sub}` (krok „API uprawnień”), rezerwacje i licznik `PUT …/usage/storage.bytes` (krok „Rezerwacje limitów i liczniki”), `billing.entitlements.changed` (krok „Treść i wyzwalacze billing.entitlements.changed”), `@nexus/entitlements` dla NestJS (krok „Biblioteka @nexus/entitlements”), kontrola jakości „Free bez AI” (krok „Przypadki „Free bez AI” dla scenariusza E2E przedsionka ekosystemu”) | kroki „control-plane”, „Zdarzenia i trasy dla innych składników”, „Webmail w powłoce Nexus Home” i „Kontrakt punktów rozszerzeń Premium” | twarda |
| `platnosci` | korzysta z | `event_outbox` i publikacja `billing.*` (krok „Zdarzenia, integracja z entitlements i usuwanie konta”) | krok „control-plane” | twarda |
| `platforma` (`docs/architecture/platform.md` część W) | korzysta z | wspólna kontrola jakości (krok „Wspólna kontrola jakości”), runnery (krok „Runnery własne GitHuba”), szablon repozytorium (krok „Szkielet repozytorium”), artefakt, rejestr i publikacja pakietów (krok „Artefakt i rejestr”), przedsionek repozytorium (krok „Przedsionek repozytorium”), promocja do produkcji wewnętrznej (krok „Promocja do produkcji wewnętrznej”), budowa główna i `components.lock.json` (krok „Budowa główna”), przedsionek ekosystemu (krok „Przedsionek ekosystemu”), promocja publiczna i cofnięcie (krok „Promocja publiczna i cofnięcie”) | kroki „Założenie repozytorium nexus-mail z szablonu platformy”, „Publikacja @nexus/jmap-client w rejestrze pakietów platformy”, „Stos kontroli jakości”, „Przedsionek repozytorium”, „Wydanie: przedsionek repozytorium → produkcja wewnętrzna”, „Publikacja @nexus/bff” i „Etapy po produkcji wewnętrznej” | twarda |
| `platforma` (`docs/architecture/platform.md` część E) | korzysta z | klaster PostgreSQL przedsionka 5434 (krok „Klaster PostgreSQL przedsionków 5434 i role per składnik i środowisko (konwencja środowisk)”), Valkey z ACL i instancja szyny (krok „Valkey z ACL na środowisko”), plik Caddy na składnik (krok „Caddy: jedno źródło”), sekrety `LoadCredential` (krok „Sekrety”), `doctor` i kontrakt gotowości (krok „doctor/”), przedsionek repozytorium na żądanie (krok „Przedsionek repozytorium (środowisko przedsionek)”), miejsce `mail` w rejestrze i przeniesienie jednostki Stalwarta (krok „Miejsca dla aplikacji Free i usług Premium (19 składników)”) | kroki „Przedsionek repozytorium”, „deploy/” i „Przełączenie produkcji w oknie przełączenia migracji (poczta, kalendarze, MX nexus.mail.pl)” | twarda |
| `platforma` (`docs/architecture/platform.md` część E) | dostarcza dla | API operatora `/v1/*` dla panelu (krok „Panel operatora — API”) | krok „control-plane” | twarda (dla platformy) |
| `design` | korzysta z | `@nexus/design-react` (krok „@nexus/design-styles + @nexus/design-react”), `@nexus/design-shell` z komponentem slotu Premium (krok „@nexus/design-shell”), wydanie 1.0.0 pakietów (krok „Wydanie 1.0.0”), migracja Nexus Mail na `nexus-tokens` (krok „Migracja Nexus Mail”) | kroki „Webmail w powłoce Nexus Home” i „Kontrakt punktów rozszerzeń Premium” | twarda |
| `home` | korzysta z / dostarcza dla | rejestr aplikacji i panel startowy (krok „Rejestr, stan aplikacji i panel startowy”), przypięcie w budowie głównej (krok „Wydanie” planu `nexus-home`) / `GET /api/mail/v1/mailbox`, `/unread`, zdarzenia `mail.mailbox.*` | kroki „Webmail w powłoce Nexus Home” i „Etapy po produkcji wewnętrznej” | twarda (krok „Etapy po produkcji wewnętrznej”), miękka (krok „Webmail w powłoce Nexus Home”) |
| `migracja` | korzysta z / dostarcza dla | generator danych syntetycznych (krok „Dane syntetyczne”), skrypt kont (krok „Skrypt kont”) / plan, `control-plane` i `PUT /api/mail/v1/internal/stalwart-accounts/{sub}` dla skryptu `poczta` (krok „Skrypt poczta”), próba A (`migracja.16`), okno przełączenia migracji (poczta, kalendarze, MX `nexus.mail.pl`) | kroki „Próba przejścia w miejscu na przedsionku”, „Przełączenie produkcji w oknie przełączenia migracji (poczta, kalendarze, MX nexus.mail.pl)” i „Konta Stalwarta dla wszystkich kont Nexus Home” | twarda |
| `r04` (`docs/adr/0004-shared-data-and-sync.md`) | korzysta z | schematy i rejestr (kroki „Schematy” i „Rejestr typów”), instancja szyny (krok „Instancje szyny”), biblioteka `@nexus/events` (krok „events-ts”), `check-events` (krok „nexus-contract check-events w kontroli jakości nadawcy i konsumenta”), zestaw usuwania i eksportu (kroki „Usunięcie” i „Eksport”), specyfikacja testów `sync` (krok „Silnik offline @nexus/jmap-sync”), slot (krok „Specyfikacja zachowania slotu i testy kontraktowe slotu”), `check-extensions` (krok „nexus-contract check-extensions”), generator E2E (krok „Generator testu E2E warstwy 4”), strażnik wyjścia (krok „Strażnik wyjścia HTTP (warstwa 5)”), zestaw `conformance/service` (krok „Zestaw zgodności conformance/service”), szablon wpięcia (krok „Wpięcie kontraktu w szablon repozytorium”) | kroki „Założenie repozytorium nexus-mail z szablonu platformy”, „Zdarzenia i trasy dla innych składników”, „Uogólnienie packages/sync do JmapTypeBackend<T>”, „Kontrakt punktów rozszerzeń Premium” i „Cykl życia konta” | twarda |
| `r04` (`docs/adr/0004-shared-data-and-sync.md`) | dostarcza dla | implementacja źródła `mail.*` i modułu `changes-feed` do testu kroku „Źródła Stalwarta”, raport składowej `mail` do testu kroku „Licznik” (oba w `docs/adr/0004-shared-data-and-sync.md`) | krok „Zdarzenia i trasy dla innych składników” | twarda (dla `docs/adr/0004-shared-data-and-sync.md`) |
| `calendar` (`docs/architecture/calendar.md`) | dostarcza dla | Stalwart z planem i wymaganiami `docs/architecture/calendar.md`, rozdział „Wymagania do planu Stalwarta (realizuje `mail`)” (krok „Środowiska planu production, test, przedsionek w stalwart-plan”), `@nexus/jmap-client` (krok „Publikacja @nexus/jmap-client w rejestrze pakietów platformy”) z `changes-feed` (krok „Zdarzenia i trasy dla innych składników”), `@nexus/bff` (krok „Publikacja @nexus/bff”), `@nexus/sync` (krok „Uogólnienie packages/sync do JmapTypeBackend<T>”), publikacja JMAP/CalDAV (krok „deploy/”), konto Stalwarta dla każdego konta Nexus Home (krok „Konta Stalwarta dla wszystkich kont Nexus Home”), filtr z wymagania o pomijaniu skrzynki `Notes` i typów kalendarza i kontaktów (krok „Zdarzenia i trasy dla innych składników”) | kroki „Środowiska planu production, test, przedsionek w stalwart-plan”, „Zdarzenia i trasy dla innych składników”, „Publikacja @nexus/jmap-client w rejestrze pakietów platformy”, „deploy/”, „Publikacja @nexus/bff”, „Uogólnienie packages/sync do JmapTypeBackend<T>” i „Konta Stalwarta dla wszystkich kont Nexus Home” | twarda (dla `docs/architecture/calendar.md`) |
| `calendar` (`docs/architecture/calendar.md`) | korzysta z | panele Kalendarz/Zadania/Notatki gotowe w `nexus-calendar` (krok „Aplikacja webowa” planu `nexus-calendar`) | krok „Webmail w powłoce Nexus Home” | miękka |
| `contacts` (`docs/architecture/contacts.md`) | dostarcza dla | Stalwart (krok „Środowiska planu production, test, przedsionek w stalwart-plan”), `@nexus/jmap-client` (krok „Publikacja @nexus/jmap-client w rejestrze pakietów platformy”) z `changes-feed` (krok „Zdarzenia i trasy dla innych składników”), `@nexus/bff` (krok „Publikacja @nexus/bff”), publikacja CardDAV (krok „deploy/”), konto Stalwarta bez skrzynki (krok „Konta Stalwarta dla wszystkich kont Nexus Home”), wywołanie `POST /suggestions/usage` z BFF (krok „Webmail w powłoce Nexus Home”) | kroki „Środowiska planu production, test, przedsionek w stalwart-plan”, „Zdarzenia i trasy dla innych składników”, „Webmail w powłoce Nexus Home”, „Publikacja @nexus/jmap-client w rejestrze pakietów platformy”, „deploy/”, „Publikacja @nexus/bff” i „Konta Stalwarta dla wszystkich kont Nexus Home” | twarda (dla `docs/architecture/calendar.md`) |
| `contacts` (`docs/architecture/contacts.md`) | korzysta z | `suggest-client`, `GET /api/contacts/v1/suggestions`, `POST /api/contacts/v1/suggestions/usage` (krok „Podpowiedzi adresów” planu `nexus-contacts`), panel „Kontakty” (krok „Aplikacja webowa” planu `nexus-contacts`), PR integracyjny (krok „Zgodność CardDAV i integracja z Mail”) | krok „Webmail w powłoce Nexus Home” | miękka |
| `search` (`docs/architecture/search.md`) | dostarcza dla | `search-documents` (pojedynczy i lista), zdarzenia `mail.message.*`, `mail.mailbox.*` | krok „Zdarzenia i trasy dla innych składników” | miękka |
| `search` (`docs/architecture/search.md`) | korzysta z | pakiet kontraktu `search-contract` (krok „Pakiet kontraktu dla aplikacji”) | krok „Zdarzenia i trasy dla innych składników” | twarda |
| `notifier` (`docs/architecture/chat.md`, w `nexus-home`) | dostarcza dla | zdarzenia `mail.message.received`, `.updated` (`seen`), `mail.mailbox.*`, `mail.delivery.failed`, `mail.sending.throttled`, `mail.quota.exceeded`; `notification-previews` (zakres `nexus.mail.internal`) | krok „Zdarzenia i trasy dla innych składników” | miękka |
| `notifier` (`docs/architecture/chat.md`) | korzysta z | schemat kontraktu `notification-preview.schema.json` i test zgodności dostawcy (krok „Kontrakt notification-previews” rozwiązania „Powiadomienia w ekosystemie Nexus”) | krok „Zdarzenia i trasy dla innych składników” | miękka |
| `notifier` (`docs/architecture/chat.md`) | dostarcza dla | Submission z konta `noreply@danaco-nexus.pl` dla kanału e-mail (krok „E-mail” rozwiązania „Powiadomienia w ekosystemie Nexus”) | kroki „deploy/” i „Przełączenie produkcji w oknie przełączenia migracji (poczta, kalendarze, MX nexus.mail.pl)” | miękka |
| `cloud` (`docs/architecture/cloud.md`) | korzysta z | trasa usługowa zapisu `POST /api/cloud/v1/internal/users/{sub}/files`, korzeń `/Nexus Mail/` (krok „Trasy usługowe dla aplikacji” planu `nexus-cloud`) | krok „control-plane” | miękka (bez niej eksport tylko do pobrania) |
| `r15` (`docs/adr/0015-support-and-operations.md`, moduł `support` w `nexus-platform`) | dostarcza dla | dostęp JMAP do `support@` dla importu zgłoszeń (krok „Moduł support”); runbook (załącznik „Runbook Nexus Mail — elementy swoiste”) | kroki „deploy/” i „Przełączenie produkcji w oknie przełączenia migracji (poczta, kalendarze, MX nexus.mail.pl)” | miękka |
| `agent-nexus` (`docs/architecture/agent-nexus.md`) | dostarcza dla | punkty rozszerzeń Premium (rozdział „Punkty rozszerzeń Premium”), JMAP tokenem z wymiany dla konektora poczty (krok „Konektory danych aplikacji Free”), slot w webmailu dla wygaszenia `nexus-mail-copilot` (krok „Wygaszenie nexus-mail-copilot”) | kroki „Wygaszenie” i „Kontrakt punktów rozszerzeń Premium” | miękka |
| `one` (`docs/architecture/one.md`) | dostarcza dla | `mailto:` i skrót do webmaila w Nexus One | — | miękka |

## 7. Tabela przejścia kodu

Wszystkie ścieżki źródłowe sprawdzone 2026-10-03 (istnienie pliku lub katalogu). Przedrostek `nexus-mail/…` = katalog `aplikacja/…` kodu Nexus Mail 1.0 (dokumenty `docs/…` = katalog `docs/…` tego kodu), `nexus-ai/…` = kod Nexusa AI 1.0.

### 7.1 Co przechodzi

| Ścieżka źródłowa | Miejsce docelowe w `nexus-mail` | Zakres zmian |
|---|---|---|
| `nexus-mail/nexus-mail/apps/web` | `apps/web` | OIDC Nexus Home, powłoka `nexus-design`, ekran zakładania adresu, sloty Premium z `@nexus/design-shell`, `suggest-client` i `POST /suggestions/usage`, rezerwacja załączników, sygnał `mail:wake`; bez panelu asystenta, bez rejestracji Web Push w Stalwarcie, bez paneli Kalendarz/Zadania/Notatki (`agenda-panel.tsx`, `tasks-panel.tsx`, `notes-panel.tsx` — `docs/architecture/calendar.md`) |
| `nexus-mail/nexus-mail/packages/jmap-client` | `packages/jmap-client` — `@nexus/jmap-client` (dziś `@nexus-mail/jmap-client`, `private: true`) | publikacja, stabilne API, nowy moduł `changes-feed` (decyzja „Zdarzenia ze Stalwarta bez osobnego procesu mostu”); bez zmian logiki pozostałych modułów |
| `nexus-mail/nexus-mail/packages/bff` | `packages/bff` — `@nexus/bff` (dziś `@nexus-mail/bff`, `private: true`) | publikacja; konfiguracja wystawcy Nexus Home, odbiorca `nexus-mail`, proxy JMAP dla `docs/architecture/calendar.md` i `docs/architecture/contacts.md` (token z `resource=nexus-mail`) |
| `nexus-mail/nexus-mail/packages/sync` | `packages/sync` — `@nexus/sync` | `MailBackend` (`engine.ts` wiersz 18) uogólniony do `JmapTypeBackend<T>`; IndexedDB z przestrzenią na typ; `onConflict` |
| `nexus-mail/nexus-mail/packages/domain` | `packages/domain` | bez zmian (wewnętrzny) |
| `nexus-mail/nexus-mail/apps/desktop`, `apps/mobile` | `apps/desktop`, `apps/mobile` | zamrożone do decyzji rozwiązania „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”; `clientId` `nexus-mail-desktop`, `nexus-mail-mobile` i wystawca Nexus Home |
| `nexus-mail/nexus-mail/tests/e2e` (15 plików `*.spec.ts`), `tests/integration`, `tests/perf` | `tests/e2e`, `tests/integration`, `tests/perf` | usunięte: `assistant.spec.ts`, `admin.spec.ts`, `account-center.spec.ts` (zastąpiony scenariuszem zakładania w webmailu); `calendar`, `notes`, `invitations` przechodzą do `docs/architecture/calendar.md` po przejęciu paneli; `contacts.spec.ts` zostaje ze scenariuszem „suggests a recipient” na nowym API; lista scenariuszy w `docs/testy-e2e.md` kodu Nexus Mail 1.0 przenoszona do `tests/e2e/README.md` |
| `nexus-mail/nexus-mail-server/apps/control-plane` | `apps/control-plane` | nowe moduły: `public-api`, `stalwart-accounts`, `entitlements`, `lifecycle`, `account-lifecycle`, `events`, `outbox`, `usage`, `exports`, `search-documents`, `notification-previews`, `premium-prompts`, `upload-reservations`, `health` (kontrakt `docs/architecture/platform.md` część E); drugi nasłuch wewnętrzny |
| `nexus-mail/nexus-mail-server/packages/stalwart-plan`, `stalwart-client`, `dns-zone` | `packages/…` | środowiska `production`, `test`, `przedsionek`; domena techniczna i rola `account-without-mailbox` (decyzja „Konto Stalwarta dla każdego konta Nexus Home”); role i klucze usługowe (decyzje „Zdarzenia ze Stalwarta bez osobnego procesu mostu” i „Konta systemowe jako interfejsy dla innych składników”); ustawienia dla Calendar i Contacts (rozdział „Protokoły standardowe”); `claimUsername` = `nexus_mail_account` |
| `nexus-mail/nexus-mail-server/tests/integration` (`mail-server`, `oidc-directory`, `control-plane`, `quarantine`, `retention`) | `tests/integration` | wystawca OIDC Nexus Home w stosie testowym; nowe `events`, `stalwart-permissions`, `stalwart-accounts` |
| `nexus-mail/nexus-mail-server/scripts/dev-stack.sh`, `stalwart/environments/dev-ports.json` | `scripts/`, `deploy/environments/` | porty `dev-ports.json` tylko w sieci izolowanej kontenerów, bez publikacji na hoście (decyzja „Porty, konta, bazy i jednostki z rejestru `nexus-platform/uslugi/skladniki.json`”, wymaganie z plan wykonawczy `contacts` (poza repozytorium) o portach stosu testowego w sieci izolowanej) |
| `nexus-mail/nexus-mail-infra/compose` (bez `compose.assistant.yaml`) | `tests/stack` | stos kontroli jakości |
| `nexus-ai/deploy/poczta/config.json` | `deploy/environments/production.json` (magazyn) | bez zmian (`{"@type": "RocksDb", "path": …}`) |
| `nexus-ai/deploy/poczta/www/{mta-sts,autoconfig,nexus-mail-pl}` | `deploy/www/` | MTA-STS `mode: testing` — `enforce` (krok „Bezpieczeństwo poczty”) |
| `nexus-ai/deploy/caddy/poczta.caddy` | `deploy/caddy/nexus-mail.caddy` | ścieżki JMAP/DAV z listą dozwolonych (decyzja „Webmail korzysta z JMAP wyłącznie przez BFF”), `/api/mail/v1/*` tylko na nasłuch +3, trasy usługowe i `/api/mail/v1/internal/*` — 404; bez `mta-sts.nexus.mail.pl`, `autoconfig.nexus.mail.pl` (krok „Caddy: nazwy bez DNS i nagłówki” planu `nexus-platform`) |
| `nexus-ai/deploy/dns/nexus.mail.pl.json`, `danaco-nexus.pl.json` (rekordy poczty) | dane wejściowe `deploy/environments/production.json` dla `dns-zone` | jedno źródło rekordów: `dns-zone` (weryfikacja `GET /v1/domains/{name}/dns`) |

### 7.2 Co wydzielić (specyfikacja zachowania, kod przepisany w TypeScript)

| Ścieżka źródłowa | Co wydzielić | Miejsce docelowe |
|---|---|---|
| `nexus-ai/backend/nexus/skrzynki/uzgodnienie.py` (`PracaSkrzynek`, `uzgodnij`, `_po_karencji`, `wykonaj_zlecone_eksporty`) | cykl życia: dokończenie lub cofnięcie zakładania, wstrzymanie bez uprawnienia (najstarsze skrzynki zostają czynne), 30 dni karencji, eksport przed skasowaniem z ponawianiem, lista nowych skrzynek i `ReloadLookupStores`, idempotencja z polem błędu | `apps/control-plane/src/lifecycle` |
| `nexus-ai/backend/nexus/skrzynki/uslugi.py` (`limit_planu`, `odswiez_uzycie`) | kwota = limit planu, pomiar `usedDiskQuota` | `apps/control-plane/src/usage` (raport `PUT …/usage/storage.bytes` do `nexus-billing`) |
| `nexus-ai/backend/nexus/skrzynki/adresy.py` (`nazwa_skrzynki`, `propozycja`, `alternatywy`, `bez_polskich_znakow`) | propozycje adresu z nazwy wyświetlanej | `apps/control-plane/src/mailboxes/address-suggestions.ts` |
| `nexus-ai/backend/nexus/skrzynki/eksport.py` (`archiwum_skrzynki`) | eksport folderów do archiwum | `apps/control-plane/src/exports` (JMAP `Email/query` + blob zamiast IMAP; ten sam kod buduje część `mail` eksportu konta) |
| `nexus-ai/backend/nexus/skrzynki/powitanie.py` (`tresc_powitania`) | wiadomość powitalna po założeniu | `apps/control-plane/src/lifecycle/welcome.ts` (JMAP `Email/import`) |
| `nexus-ai/backend/nexus/skrzynki/model.py` (`NagrobekAdresu`) | zasada „adres nigdy nie wraca do puli” zapisana skrótem | migracja `0006_released_address_hashes` |
| `nexus-ai/backend/nexus/skrzynki/klient.py` (`KlientStalwart.zaloz_konto`, `ustaw_limit`, wiersze 20–22: `name` = część lokalna, adres z `domainId`) | kształt `x:Account` i wymagane właściwości przy zakładaniu | `apps/control-plane/src/stalwart-accounts` (decyzja „Konto Stalwarta dla każdego konta Nexus Home”) |
| `nexus-ai/backend/nexus/usuwanie_konta.py` (`_usun_skrzynki`, `_usun_poczte`) | usunięcie kont Stalwarta użytkownika | `apps/control-plane/src/account-lifecycle` (konsument `identity.account.deleted`, `docs/architecture/identity.md`, rozdział „Usunięcie konta — jedna procedura”) |
| `nexus-ai/deploy/poczta/konfiguracja.ndjson` + `README.md` | parametry produkcji: DKIM `r202609`/`e202609`, trasa `mx` `v4Only` do PTR IPv6, limity 100/h, 400/d, nowe 30/d, `maxRecipients` 100, `maxMessageSize` 50 MiB, `defaultHostname` `mail.danaco-nexus.pl`, tracer `<katalog serwera poczty>/server/logi`, 11 kont systemowych | `deploy/environments/production.json` + test zgodności planu (krok „Środowiska planu production, test, przedsionek w stalwart-plan”) |
| `nexus-mail/nexus-mail/apps/account-center/src` | ekran wyboru adresu z dostępnością na żywo i walidacją; ustawienia poczty (decyzja 9 `docs/architecture/home.md`) | `apps/web` (pierwsze wejście bez skrzynki, ustawienia) i karta w `nexus-home` przez `/api/mail/v1/mailbox` |
| `nexus-mail/nexus-mail/apps/web/src/components/mail-app.tsx` (`suggestAddresses`) | — (zastąpione) | `suggest-client` z `nexus-contacts` (decyzja „Podpowiedzi adresów w webmailu przechodzą na `suggest-client` i `GET /api/contacts/v1/suggestions`”) |

### 7.3 Co zbudować od nowa

| Element | Miejsce |
|---|---|
| publiczne API `/api/mail/v1/` z weryfikacją tokenów Nexus Home, drugi nasłuch wewnętrzny z trasami usługowymi | `apps/control-plane/src/public-api` |
| konta Stalwarta dla wszystkich kont Nexus Home: domena techniczna, rola, zmiana nazwy przy skrzynce, trasa zapewnienia (decyzja „Konto Stalwarta dla każdego konta Nexus Home”) | `apps/control-plane/src/stalwart-accounts` |
| klient API uprawnień, rezerwacje `mail.mailboxes` i `storage.bytes`, konsument `billing.entitlements.changed` | `apps/control-plane/src/entitlements`, `upload-reservations` |
| moduł zdarzeń: webhooki — `event_outbox`, przegląd `*/changes` z punktami kontrolnymi, sygnały budzenia, publikacja do Valkey Streams | `apps/control-plane/src/events`, `outbox` |
| moduł `changes-feed` w pakiecie dla `docs/architecture/mail.md` i `docs/architecture/calendar.md` | `packages/jmap-client/src/changes-feed.ts` |
| konsument zdarzenia usunięcia konta (`docs/architecture/identity.md`, rozdział „Usunięcie konta — jedna procedura”) i część eksportu, zgodność z `conformance/account-deletion`, `account-export` | `apps/control-plane/src/account-lifecycle` |
| pomiar i raport zużycia do `nexus-billing` | `apps/control-plane/src/usage` |
| dokumenty do indeksu `docs/architecture/search.md`, podglądy dla `notifier` według `docs/adr/0007-notifications.md` | `apps/control-plane/src/search-documents`, `notification-previews` |
| `extensions/premium.json`, sloty `@nexus/design-shell` w webmailu, trasa lejka `premium-extension-events` | korzeń repozytorium, `apps/web`, `apps/control-plane/src/premium-prompts` |
| `JmapTypeBackend<T>` i implementacje dla typów `docs/architecture/calendar.md` | `packages/sync` |
| środowiska planu, role i klucze usługowe, test zgodności z `konfiguracja.ndjson` | `packages/stalwart-plan`, `deploy/environments` |
| szablony jednostek, `nexus-mail.caddy`, skrypt instalacji, `nexus-release.toml` | `deploy/`, korzeń repozytorium |

### 7.4 Co wygasić

| Element | Ścieżka | Los |
|---|---|---|
| `nexus-mail-accounts` | `nexus-mail/nexus-mail-accounts` (`src/mfa`, `oidc`, `registration`, `captcha`, `security-log`, `migrations`) | wygaszony przez krok „Wygaszenie nexus-mail-accounts i funkcji kont nexus-account”; MFA, passkeys, captcha, dziennik bezpieczeństwa i testy jako specyfikacja dla `nexus-identity` (`docs/architecture/identity.md`, rozdział „Repozytorium i moduły”); repozytorium tylko do odczytu po kroku „Przełączenie BFF webmaila, klientów natywnych (konfiguracja) i weryfikacji tokenów control-plane na OIDC Nexus Home” |
| `nexus-mail-copilot` | `nexus-mail/nexus-mail-copilot` (`apps/assistant`, `packages/model-gateway`) | wygaszony bez następcy w Free; wygaszenie prowadzi krok „Wygaszenie nexus-mail-copilot”, korpus testów wstrzyknięć przechodzi do konektorów (krok „Konektory danych aplikacji Free”) |
| `nexus-mail-admin` | `nexus-mail/nexus-mail-admin` (`apps/admin-api`, `packages/rbac`) + `nexus-mail/nexus-mail/apps/admin` | przeniesiony do `nexus-platform` (`operator/api`, RBAC 1:1 — krok „Przeniesienie funkcji poczty z nexus-mail-admin”); Nexus Mail dostarcza API `/v1/*` |
| `nexus-mail-infra` | `nexus-mail/nexus-mail-infra` (`compose`, `helm`, `terraform`, `backup`, `compose/observability/alerts.yml`) | wygaszony jako repozytorium; `compose/` (bez `assistant`) — `nexus-mail/tests/stack`; obserwowalność i alerty `MailPortDown`, `CertificateExpiresSoon` — `nexus-platform/obserwowalnosc` (krok „Obserwowalność (wpięcie)” planu `nexus-platform`); `terraform/dns.tf` — wzorzec dla `dns-zone`; `helm`, `terraform`, `backup` nie przechodzą (`docs/architecture/platform.md`, część E, decyzja „`helm/`, `terraform/`, `backup/` z `nexus-mail-infra` nie przechodzą”; kopie wyłącznie w automatyzacji właściciela) |
| `packages/design-system`, `packages/brand` | `nexus-mail/nexus-mail/packages/…` | wkład do `nexus-design` (kroki „Migracja Nexus Mail” i „Wygaszenie” planu `nexus-design`); BIMI `svg/bimi.svg` — `nexus-brand` |
| panel i trasa asystenta | `apps/web/src/components/assistant-panel.tsx`, `apps/web/src/app/api/assistant/[task]/route.ts` | usunięte (Free bez AI) |
| rejestracja Web Push w Stalwarcie w webmailu | `apps/web/public/sw.js`, wywołanie `enableNotifications` | usunięte z webmaila (decyzja „Push w tle przez `notifier`”); `WebPushApi` zostaje w bibliotece |
| podpowiedzi adresów z `ContactsApi.search` | `apps/web/src/components/mail-app.tsx` (`suggestAddresses`) | usunięte (decyzja „Podpowiedzi adresów w webmailu przechodzą na `suggest-client` i `GET /api/contacts/v1/suggestions`”) |
| moduł skrzynek Nexus AI | `nexus-ai/backend/nexus/skrzynki/*.py`, `backend/nexus/api/modules/skrzynki.py` (`/api/poczta/skrzynki`), testy `backend/tests/test_skrzynki*.py`, `skrzynki_pomoc.py` | wyłączony przed przełączeniem katalogu (krok „Przełączenie produkcji w oknie przełączenia migracji (poczta, kalendarze, MX nexus.mail.pl)”), usunięty przy rozpadzie `nexus-ai` |
| moduł Poczta Nexus AI (klient IMAP kont dowolnych, „Oczekujące”) | `nexus-ai/backend/nexus/api/modules/poczta.py`, `backend/nexus/mail.py`, `frontend/src/modules/poczta/*`, `backend/tests/test_biuro_poczta.py` | interfejs wygasa (zastępuje go webmail); narzędzia agenta `backend/nexus/tools/poczta.py` (`mail_list`, `mail_search`, `mail_read`, `mail_draft`, `mail_send`), `backend/nexus/oczekujace.py` i `POST /api/poczta/odpowiedz-z-nexusem` przechodzą do `agent-nexus` (`docs/architecture/agent-nexus.md` wiersze 253–257, krok „Konektory danych aplikacji Free”) na JMAP przez `@nexus/jmap-client` |
| ręczny plan i wdrożenie Stalwarta | `nexus-ai/deploy/poczta/{konfiguracja.ndjson,plan.py,zastosuj.sh}`, `backend/tests/test_poczta_stalwart.py`, `test_poczta_certyfikat.py` | zastąpione planem Nexus Mail i `deploy/` (krok „Przełączenie produkcji w oknie przełączenia migracji (poczta, kalendarze, MX nexus.mail.pl)”); `zastosuj.sh` zostaje punktem cofnięcia okna przełączenia migracji (poczta, kalendarze, MX `nexus.mail.pl`) (migracja z Nexusa 1.0 — poza planem 2.0) do końca obserwacji 14 dni |

## 8. Punkty rozszerzeń Premium (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”)

Każdy punkt jest renderowany wyłącznie przez komponent `ExtensionSlot` z `@nexus/design-shell` (krok „@nexus/design-shell” planu `nexus-design`); aplikacja nie ma własnego komponentu. W Free slot nie wykonuje żadnego żądania do usług Premium; decyzja zapada w powłoce na podstawie kontekstu powłoki z BFF gospodarza (`plan`, `services`). `hidden` — slot nie tworzy węzła DOM i nie wysyła zdarzenia lejka. `teaser` — zaślepka z `data-testid` = `place.trigger`; pokazanie (raz na sesję i punkt) i użycie idą wyłącznie do własnego API (`POST /api/mail/v1/premium-extension-events`, `kind` `viewed` / `activated`) i publikują `mail.premium_extension.viewed` / `.activated`; użycie w Free kończy się przejściem do `{home}/premium?from=<extension_id>`. Usługa Premium dostaje wyłącznie identyfikatory z `data` (bez tekstu swobodnego); wskazówkę użytkownika (`user_input: true`) zbiera panel Agenta w powłoce, nie webmail; treść pobiera usługa Premium przez JMAP tokenem z wymiany (RFC 8693, krok „Wymiana tokenu RFC 8693”). Zasada z dzisiejszego `poczta.py` zostaje: Agent przygotowuje wyłącznie szkic, wysyła zawsze użytkownik.

| `id` | `place` (`view`, `placement`, `anchor`) | `action` | `data` | `user_input` | `required_scopes` | `free_behavior` | Uwagi |
|---|---|---|---|---|---|---|---|
| `mail.compose.draft_assist` | `compose`, `toolbar`, `toolbar.after-attachments` | `draft_assist` | `draft_id` (`jmap-id`, wymagane), `thread_id` (`jmap-id`) | tak | `nexus.agent`, `nexus.mail.write` | `teaser` | — |
| `mail.thread.summarize` | `thread`, `toolbar`, `header.actions` | `summarize` | `thread_id` (`jmap-id`, wymagane) | nie | `nexus.agent`, `nexus.mail.read` | `teaser` | — |
| `mail.message.reply_draft` | `message`, `toolbar`, `reply.menu` | `reply_draft` | `email_id` (`jmap-id`, wymagane) | tak | `nexus.agent`, `nexus.mail.write` | `teaser` | następca `POST /api/poczta/odpowiedz-z-nexusem` |
| `mail.message.extract_actions` | `message`, `context_menu`, `header.more` | `extract_actions` | `email_id` (`jmap-id`, wymagane) | nie | `nexus.agent`, `nexus.mail.read`, `nexus.calendar.write` | `hidden` | wynik: szkic wydarzenia lub zadania w Nexus Calendar do zatwierdzenia |
| `mail.inbox.prioritize` | `inbox`, `toolbar`, `toolbar.view-switch` | `prioritize` | `mailbox_id` (`jmap-id`, wymagane), `period_start` (`iso-date`), `period_end` (`iso-date`) | nie | `nexus.agent`, `nexus.mail.read` | `hidden` | — |

Identyfikatory punktów należą do aplikacji; usługa `agent-nexus` rejestruje je w swoim `extensions.json` jako `extension_id` (`docs/architecture/agent-nexus.md`, rozdział „Katalog działań Agenta w aplikacjach Free”, krok „Kontrakt punktów rozszerzeń Premium” po stronie aplikacji).

Deklaracja `extensions/premium.json` (korzeń repozytorium; w artefakcie `meta/premium-extensions.json`; schemat `nexus-platform/contracts/rozszerzenia/premium-extensions.schema.json`):

```json
{
  "schema_version": 1,
  "app": "mail",
  "extensions": [
    {
      "id": "mail.compose.draft_assist",
      "app": "mail",
      "place": {
        "surface": "web",
        "view": "compose",
        "anchor": "toolbar.after-attachments",
        "placement": "toolbar",
        "route": "/mail/compose",
        "trigger": "premium-mail-compose-draft-assist"
      },
      "action": "draft_assist",
      "title_key": "premium.mail.compose.draft_assist",
      "data": [
        {
          "name": "draft_id",
          "type": "jmap-id",
          "required": true
        },
        {
          "name": "thread_id",
          "type": "jmap-id",
          "required": false
        }
      ],
      "user_input": true,
      "required_scopes": [
        "nexus.agent",
        "nexus.mail.write"
      ],
      "free_behavior": "teaser",
      "funnel": {
        "viewed": "mail.premium_extension.viewed",
        "activated": "mail.premium_extension.activated"
      },
      "premium_provider": "agent",
      "status": "planned"
    },
    {
      "id": "mail.thread.summarize",
      "app": "mail",
      "place": {
        "surface": "web",
        "view": "thread",
        "anchor": "header.actions",
        "placement": "toolbar",
        "route": "/mail/thread/e2e-thread",
        "trigger": "premium-mail-thread-summarize"
      },
      "action": "summarize",
      "title_key": "premium.mail.thread.summarize",
      "data": [
        {
          "name": "thread_id",
          "type": "jmap-id",
          "required": true
        }
      ],
      "user_input": false,
      "required_scopes": [
        "nexus.agent",
        "nexus.mail.read"
      ],
      "free_behavior": "teaser",
      "funnel": {
        "viewed": "mail.premium_extension.viewed",
        "activated": "mail.premium_extension.activated"
      },
      "premium_provider": "agent",
      "status": "planned"
    },
    {
      "id": "mail.message.reply_draft",
      "app": "mail",
      "place": {
        "surface": "web",
        "view": "message",
        "anchor": "reply.menu",
        "placement": "toolbar",
        "route": "/mail/message/e2e-message",
        "trigger": "premium-mail-message-reply-draft"
      },
      "action": "reply_draft",
      "title_key": "premium.mail.message.reply_draft",
      "data": [
        {
          "name": "email_id",
          "type": "jmap-id",
          "required": true
        }
      ],
      "user_input": true,
      "required_scopes": [
        "nexus.agent",
        "nexus.mail.write"
      ],
      "free_behavior": "teaser",
      "funnel": {
        "viewed": "mail.premium_extension.viewed",
        "activated": "mail.premium_extension.activated"
      },
      "premium_provider": "agent",
      "status": "planned"
    },
    {
      "id": "mail.message.extract_actions",
      "app": "mail",
      "place": {
        "surface": "web",
        "view": "message",
        "anchor": "header.more",
        "placement": "context_menu",
        "route": "/mail/message/e2e-message",
        "trigger": "premium-mail-message-extract-actions"
      },
      "action": "extract_actions",
      "title_key": "premium.mail.message.extract_actions",
      "data": [
        {
          "name": "email_id",
          "type": "jmap-id",
          "required": true
        }
      ],
      "user_input": false,
      "required_scopes": [
        "nexus.agent",
        "nexus.mail.read",
        "nexus.calendar.write"
      ],
      "free_behavior": "hidden",
      "funnel": {
        "viewed": "mail.premium_extension.viewed",
        "activated": "mail.premium_extension.activated"
      },
      "premium_provider": "agent",
      "status": "planned"
    },
    {
      "id": "mail.inbox.prioritize",
      "app": "mail",
      "place": {
        "surface": "web",
        "view": "inbox",
        "anchor": "toolbar.view-switch",
        "placement": "toolbar",
        "route": "/mail/inbox",
        "trigger": "premium-mail-inbox-prioritize"
      },
      "action": "prioritize",
      "title_key": "premium.mail.inbox.prioritize",
      "data": [
        {
          "name": "mailbox_id",
          "type": "jmap-id",
          "required": true
        },
        {
          "name": "period_start",
          "type": "iso-date",
          "required": false
        },
        {
          "name": "period_end",
          "type": "iso-date",
          "required": false
        }
      ],
      "user_input": false,
      "required_scopes": [
        "nexus.agent",
        "nexus.mail.read"
      ],
      "free_behavior": "hidden",
      "funnel": {
        "viewed": "mail.premium_extension.viewed",
        "activated": "mail.premium_extension.activated"
      },
      "premium_provider": "agent",
      "status": "planned"
    }
  ]
}
```

Trasy `/mail/thread/e2e-thread` i `/mail/message/e2e-message` są aliasami danych startowych ładowanych z `nexus-release.toml [fixtures]` na przedsionku (wątek i wiadomość konta testowego), wymaganymi przez generowany test `premium-free-guard.spec.ts` (krok „Generator testu E2E warstwy 4” w `docs/adr/0004-shared-data-and-sync.md`). Przy wariancie ścieżek (rozstrzygnięcie „Poddomeny czy ścieżki dla aplikacji”) zmienia się wyłącznie pole `route`.

## 9. Bezpieczeństwo i limity Free

| Obszar | Rozwiązanie | Źródło / stan |
|---|---|---|
| SPF | `v=spf1 ip4:5.39.69.152 -all` dla `nexus.mail.pl` i `danaco-nexus.pl`, `v=spf1 a -all` dla nazwy HELO `mail.` | `nexus-ai/deploy/dns/*.json` (stan wdrożony w etapie w3b) |
| MX `nexus.mail.pl` | dziś `mx1/mx2/mx3.mail.ovh.net` mimo SPF serwera (migracja z Nexusa 1.0 — poza planem 2.0) — przełączenie na `mail.danaco-nexus.pl` w oknie przełączenia migracji (poczta, kalendarze, MX `nexus.mail.pl`) | ryzyko zewnętrzne P.4 |
| DKIM | RSA-SHA256 i Ed25519 na domenę; rotacja w `control-plane` (`POST /v1/domains/{name}/dkim/rotate`, codzienne `…/advance`); selektory `r202609`, `e202609` rejestrowane jako aktywne bez generowania nowych kluczy (migracja z Nexusa 1.0 — poza planem 2.0); rotacja po oknie przełączenia migracji (poczta, kalendarze, MX `nexus.mail.pl`) | `dkim.ts`, `konfiguracja.ndjson` wiersz 5 |
| MTA-STS, TLS-RPT | polityka `mta-sts.<domena>/.well-known/mta-sts.txt`, rekord `_smtp._tls` | dziś `mode: testing` — `enforce` w kroku „Bezpieczeństwo poczty” |
| TLS | certyfikat `mail.danaco-nexus.pl` z Caddy kopiowany do Stalwarta (`danaco-nexus-mail-stalwart-cert`), kontrola ≥ 21 dni ważności na 25/465/587/993; kontrola `doctor` „certyfikat poczty” (< 14 dni = czerwona, `docs/architecture/platform.md` część E 6.3) | `deploy/poczta/README.md` |
| Antyspam i antywirus | filtr Stalwarta z regułami przypiętymi (`spamFilterRulesUrl` v3.0.2), progi `scoreSpam`/`scoreReject`, greylisting, ClamAV jako milter, kwarantanna w Junk | `plan.ts` `spamOperation`, `milterOperation`; ADR-0029 |
| Limity wysyłki | 100 adresatów/h i 400/d na konto, 30/d na koncie młodszym niż 14 dni (okres ochronny), `maxRecipients` 100, wiadomość ≤ 50 MiB, `452 4.4.5` przy przekroczeniu; `noreply@` 1000/h i 5000/d (decyzja „Konta systemowe jako interfejsy dla innych składników”) | `konfiguracja.ndjson` wiersze 7–10; `plan.ts` `throttleOperation` |
| Okres próbny nowych skrzynek | **14 dni** (`PROBATION_DAYS` w `config.ts`) zamiast dzisiejszych 72 h — darmowa samoobsługowa skrzynka jest celem spamerów; wysyłka po weryfikacji konta Nexus Home (captcha przy rejestracji w `tozsamosc`) | decyzja tego dokumentu; wartość konfigurowalna |
| Konta bez skrzynki | domena `accounts.nexus.invalid` bez MX (RFC 6761), rola `account-without-mailbox` z wyłączonymi `emailSend`, `emailReceive`, `calendarSchedulingSend`, `calendarAlarmsSend`; brak wpisu w `message_trace` i w limitach wysyłki | decyzja „Konto Stalwarta dla każdego konta Nexus Home” |
| Limity tworzenia | dzienny limit zakładania skrzynek per IP i per sesja w Valkey | `control-plane` (faza control-plane) |
| Nadużycia | zdarzenie `mail.sending.throttled`, wstrzymanie przez operatora (`PUT /v1/mailboxes/{id}/suspended`), `security.abuse-ban`, `security.authentication-ban` z webhooków | `WEBHOOK_EVENTS` w `plan.ts` |
| Adresy | nazwy zarezerwowane (`postmaster`, `abuse`, role), homoglify, adres usuniętej skrzynki nie wraca do puli; część lokalna zaczynająca się od `u` + 32 znaki szesnastkowe zarezerwowana dla adresów technicznych | `address-policy.ts`, `NagrobekAdresu`, decyzja „Konto Stalwarta dla każdego konta Nexus Home” |
| Izolacja kont | cudza skrzynka odpowiada 404 (`setAliasesForSelf`: „as if it did not exist”); od przyjęcia doręczenia usunięcia token tego `sub` — 401 `konto-nieaktywne` (`docs/architecture/identity.md`, rozdział „Przebieg”, krok 3); trasy usługowe sprawdzają, że `user_id` jest właścicielem obiektu (cudzy — 404) | `mailboxes.service.ts` |
| Trasy usługowe | wyłącznie nasłuch wewnętrzny +1 (`127.0.0.1`), token `client_credentials` z właściwym zakresem; Caddy 404 dla ich ścieżek jako druga warstwa | rozdział „API REST `/api/mail/v1/`”, krok „deploy/” |
| Klucze usługowe Stalwarta | `svc-mail-events`, `svc-calendar-reminders`, `svc-contacts-indexer`, `svc-support-import`: tylko odczyt (i flagi dla `support`); `svc-calendar-api`, `svc-contacts-api`: zapis wyłącznie typów kalendarza, notatek i kontaktów (rozdział „Protokoły standardowe”); `allowedIps` = `127.0.0.1`, pliki 0600 przez `LoadCredential` konta składnika-użytkownika | decyzje „Zdarzenia ze Stalwarta bez osobnego procesu mostu” i „Konta systemowe jako interfejsy dla innych składników”, test `stalwart-permissions` |
| HTML i obrazy | sanityzacja i proxy obrazów z ochroną przed DNS rebinding | ADR-0020, faza kontroli jakości (CodeQL) |
| Webhooki | HMAC-SHA256 `X-Signature`, porównanie w czasie stałym | `trace.service.ts` |
| API zarządzania | tylko pętla zwrotna (port 9272, dziś 8080), klucz administracyjny wyłącznie w `control-plane`; administrator logowany tylko z pętli zwrotnej | `deploy/poczta/README.md` wiersz 4 |
| Sekrety | klucze DKIM, klucze API Stalwarta, `WEBHOOK_SECRET`, sekrety klientów OIDC, sekret tras `upload-reservations` — pliki 0600 w katalogu `sekrety/` składnika (krok „Sekrety” planu `nexus-platform`, `LoadCredential`), nigdy w repozytorium | `config.ts` (walidacja przy starcie, `docs/adr/0004-shared-data-and-sync.md`, obowiązek walidacji konfiguracji) |
| Free bez AI | `nexus-contract check-extensions` (warstwa 3), wygenerowany `premium-free-guard.spec.ts` (warstwa 4), strażnik wyjścia `DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD=fail` (warstwa 5), zadanie `free-no-ai` (warstwy 1–2, krok „Przypadki „Free bez AI” dla scenariusza E2E przedsionka ekosystemu”) | `docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Kontrakt aplikacji Free” |
| Skany | gitleaks, osv-scanner, Semgrep, CodeQL, Trivy, testssl, ZAP, test open relay — w kontroli jakości repozytorium | faza kontroli jakości (raporty `docs/security/skany/` kodu Nexus Mail 1.0) |

## 10. Dane do runbooka

| Pozycja | Wartość |
|---|---|
| Usługi produkcyjne (nazwy z rejestru `docs/architecture/platform.md` część E 5.3) | `mail` (webmail + BFF), `mail-control` (control-plane z modułem `events`), `mail-stalwart` (Stalwart; dziś `poczta`) |
| Przedsionki | ten sam zestaw z przyrostkiem `-test` (przedsionek ekosystemu, konto `nexus-mail-test`) i `-przedsionek` (przedsionek składnika na żądanie, konto `nexus-mail-przedsionek`) |
| Zadania okresowe | `mail-stalwart-cert/.timer/.path` (dziś `danaco-poczta-cert`), `mail-stalwart-logi/.timer` (dziś `danaco-poczta-logi`, 30 dni dzienników); w `control-plane` harmonogram wewnętrzny: DKIM `advance` co dobę, koniec okresów próbnych co 1 h, cykl życia skrzynek co dobę, raport zużycia co 1 h, uzgodnienie uprawnień co dobę, przegląd `*/changes` kont aktywnych w ostatniej dobie co 15 min, czyszczenie `event_outbox` (7 dni) i `processed_events` (8 dni) |
| Porty (blok `n = 7`, tabela 0.1) | produkcja: 9270 webmail i BFF (Caddy), 9271 `control-plane` — port wewnętrzny (`/api/mail/v1/internal/*`, webhooki Stalwarta, trasy usługowe, API operatora, `/metrics`), 9272 Stalwart HTTP (JMAP, DAV, zarządzanie; dziś 8080 do okna przełączenia migracji (poczta, kalendarze, MX `nexus.mail.pl`)), 9273 `control-plane` — API publiczne `/api/mail/v1/*` przez Caddy, 9274 webmail — `/metrics`; przedsionek składnika 9275 (+0) i 9276 (+1), przedsionek ekosystemu 9277 i 9278; pozostałe procesy przedsionków (Stalwart HTTP, API publiczne `control-plane`, `/metrics` webmaila) oraz SMTP, Submission, Submissions i IMAPS ich Stalwartów — z puli 9460–9499 (rejestr `skladniki.json`) |
| Porty publiczne | 25, 465, 587, 993 (Stalwart produkcji); 443 przez Caddy (`mail.danaco-nexus.pl`, `mta-sts.danaco-nexus.pl`, `autoconfig.danaco-nexus.pl`, `nexus.mail.pl`; wariant adresów — rozstrzygnięcie 18) |
| Magazyny | RocksDB `<katalog serwera poczty>/server/dane` (po kroku „Miejsca dla aplikacji Free i usług Premium (19 składników)” planu `nexus-platform`: katalog `dane/` składnika, konto `nexus-mail`), konfiguracja `<katalog serwera poczty>/server/konfiguracja` — `konfiguracja/` składnika, sekrety — `sekrety/` (0600, `LoadCredential`), dzienniki `<katalog serwera poczty>/server/logi`; PostgreSQL `nexus_mail` (5436), Valkey `danaco-nexus-valkey` (sesje BFF, sygnały `mail:wake:*`, użytkownik `nexus_mail`), Valkey szyny `danaco-nexus-valkey-events` (`nexus:events:mail`, grupa `mail.events`, użytkownik `nexus_mail`) |
| Zimny start | `danaco-nexus-2-postgres-production` — `danaco-nexus-valkey`, `danaco-nexus-valkey-events` — `danaco-nexus-identity` (Stalwart pobiera discovery OIDC przy starcie — `docs/architecture/identity.md`, rozdział „Stalwart (Nexus Mail) — katalog OIDC”) — `danaco-nexus-mail-stalwart` (gotowość `GET 127.0.0.1:<port>/health/live/ready`) — `danaco-nexus-mail-control` (migracje `expand` przy wdrożeniu, nie przy starcie; `GET 127.0.0.1:<port>/health/ready`; moduł `events` nadrabia `*/changes` od punktów kontrolnych, konsument `mail.events` od ostatniego `XACK`) — `danaco-nexus-mail` — przeładowanie Caddy |
| Zastosowanie planu | `pnpm --filter stalwart-plan cli render --env production` — `stalwart-cli apply` kluczem administracyjnym; po zmianie sesji SMTP akcja `ReloadSettings`, po zmianie list `ReloadLookupStores` (ustalenia o wdrożeniu Stalwarta w `nexus-mail/PROGRESS.md`, stan z 03.10.2026; plik usunięty później w Nexusie 1.0); osobna czynność wydania (P.5) |
| Kontrole zdrowia | `/health/ready` dwóch procesów (`control-plane`, webmail; kontrakt `docs/architecture/platform.md` część E, `doctor`), Stalwart `/health/live/ready`, porty 25/465/587/993 podają certyfikat ważny ≥ 21 dni, `dns-zone verify` dla obu domen, metryki szyny `nexus_events_pending{group="mail.events"}`, `nexus_events_lag_seconds{group="mail.events"}`, `nexus_events_outbox_oldest_seconds` < 300, `nexus_events_dead_total{group="mail.events"}` = 0 |
| Objawy i reakcje | moduł `events` nie publikuje — brak `mail.message.*` (powiadomienia i indeks opóźnione, poczta działa) — restart `danaco-nexus-mail-control`, przegląd nadrabia od punktu kontrolnego; Valkey szyny niedostępny — `event_outbox` rośnie, `mail.message.*` czekają (punkt kontrolny nie przesuwa się), po powrocie publikacja; `control-plane` niedostępny — poczta i IMAP działają, nie działają zakładanie skrzynek i kont Stalwarta (konsument nadrobi `identity.account.created`), API, webhooki (Stalwart ponawia webhooki), doręczenia usunięcia (`nexus-identity` ponawia bez limitu) |
| Zależności zewnętrzne | strefy DNS `nexus.mail.pl` i `danaco-nexus.pl` (OVH), MX `nexus.mail.pl` dziś na OVH, PTR IPv4/IPv6 adresu 5.39.69.152 (OVH), Let's Encrypt / ZeroSSL przez Caddy, reguły antyspamu (pobierane z przypiętego wydania), sygnatury ClamAV (`freshclam`) |
| Awaria | upadek jednostki — `OnFailure=danaco-powiadom@%n.service` (jak dziś); poczta przychodząca w czasie awarii jest ponawiana przez nadawców do 5 dni (RFC 5321) |
| Kopie | wyłącznie w ramach automatyzacji zatwierdzonej przez właściciela (rozwiązanie „Wsparcie i eksploatacja”); zakres do zatwierdzenia: RocksDB przy wstrzymaniu zapisu, baza `nexus_mail`, konfiguracja składnika; migawka przed oknem przełączenia migracji (poczta, kalendarze, MX `nexus.mail.pl`) to punkt przełączenia okna poczty (migracja z Nexusa 1.0 – poza planem 2.0) (wymaga zatwierdzenia właściciela) |

---

## Załącznik — Kontrakt wspólny — wiersze dotyczące Nexus Mail (`docs/adr/0004-shared-data-and-sync.md` i kontrakt aplikacji Free)

**Magazyn prawdy (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Mapa”)**

| Aplikacja (repozytorium) | Byty | Magazyn prawdy | Protokół dostępu klientów | Magazyn pomocniczy (PostgreSQL 5436, baza aplikacji) | Fakty z kodu |
|---|---|---|---|---|---|
| Nexus Mail (`nexus-mail`) | wiadomości, foldery, tożsamości nadawcy, reguły Sieve, odpowiedź urlopowa; w tym samym koncie Stalwarta kalendarze, zadania, notatki i kontakty (decyzja „Stalwart jest wspólnym magazynem poczty, kalendarzy, zadań, notatek i kontaktów”) | Stalwart RocksDB `<katalog serwera poczty>/server/dane/` | JMAP, Submission 465/587, IMAP 993, CalDAV, CardDAV | `mailboxes`, `stalwart_accounts`, `released_address_hashes`, `jmap_change_state`, `event_outbox`, `processed_events` | `deploy/poczta/config.json`, `skrzynki/uslugi.py`, ADR-0002, decyzje „Zdarzenia ze Stalwarta bez osobnego procesu mostu” i „Konto Stalwarta dla każdego konta Nexus Home” |

**Klienci offline i konflikty (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Reguły offline i konfliktów”)**

| Typ danych | Zapis offline | Wykrycie konfliktu | Rozstrzygnięcie | Ziarnistość scalania |
|---|---|---|---|---|
| poczta (flagi, foldery, usunięcie) | tak (kolejka `SyncEngine`) | `Email/set` — `notFound` / nowy stan | serwer rozstrzyga, łatki lokalne nakładane ponownie | właściwość (łatka JMAP `keywords/$seen`) |
| wysyłka poczty | tak, do skrzynki nadawczej lokalnej | — | wysyłka dopiero online, `EmailSubmission` z identyfikatorem klienta (bez podwójnej wysyłki) | całość |

**Rejestr typów zdarzeń (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”)** — typy nadawcy `nexus-mail/control-plane`, ładunki i konsumenci: tabela w rozdziale „Zdarzenia” (jedno źródło).

**Zachowanie przy przekroczeniu przestrzeni (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Zachowanie aplikacji przy przekroczeniu”)**

| Aplikacja | `warning` | `exceeded` | Kod i komunikat | Skąd aplikacja zna stan |
|---|---|---|---|---|
| Nexus Mail | baner w skrzynce | odbiór poczty działa do bezpiecznika Stalwarta; wysyłanie bez załączników działa; dodanie załącznika (rezerwacja) — odmowa; po osiągnięciu bezpiecznika Stalwart odracza przyjęcie kodem tymczasowym 4xx (nadawca ponawia) — wymaganie: nie 5xx, test na przedsionku (`queue.quota-exceeded` w `WEBHOOK_EVENTS`, zdarzenie `mail.quota.exceeded`) | 429 `limit-planu` dla załącznika | rezerwacja (decyzja „Licznik przestrzeni: Mail mierzy i raportuje składową `mail`”); stan licznika z `GET /api/billing/v1/entitlements/{sub}` (`GET /api/mail/v1/usage`) |

**Usuwanie konta — zakres danych (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Co usuwa każdy odbiorca”)**

| Dzisiejszy krok w `usun_dane_konta` | Odbiorca (`deletion_consumers`) | Co usuwa w Nexus 2.0 |
|---|---|---|
| „skrzynki” (`_usun_skrzynki`, Stalwart `x:Account`) i „poczta” (`_usun_poczte`) | `mail` | konta Stalwarta użytkownika (poczta, a z nimi kalendarze, zadania, kontakty, notatki w tym samym koncie), `mailboxes`, `stalwart_accounts`, hasła aplikacji, `jmap_change_state`; skrót adresu w `released_address_hashes` zostaje |

**Wpływ `docs/adr/0004-shared-data-and-sync.md` na aplikację (rozdział „Wpływ na aplikacje i usługi”)**

| Aplikacja | Magazyn prawdy | Publikuje | Konsumuje (grupa `mail.events`) | Licznik przestrzeni | Offline | Usuwanie / eksport | Kroki w planie aplikacji |
|---|---|---|---|---|---|---|---|
| Mail | Stalwart | `mail.*` z modułu `events` `control-plane` przez `event_outbox` (decyzja „Zdarzenia ze Stalwarta bez osobnego procesu mostu”) | `identity.account.created`, `.updated`, `.deleted`, `.export_requested`, `identity.credentials.changed`, `identity.device.revoked`, `identity.session.revoked`, `billing.entitlements.changed` | raportuje składową `mail` (decyzja „Licznik przestrzeni: Mail mierzy i raportuje składową `mail`”); bezpiecznik Stalwarta; rezerwacja załączników | `SyncEngine` (jest) | konsument `identity.account.deleted`; część eksportu `mail` (mbox, Sieve, ustawienia) | kroki „Zdarzenia i trasy dla innych składników”, „Cykl życia konta” i „Konta Stalwarta dla wszystkich kont Nexus Home” |

**Wpływ kontraktu aplikacji Free (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Kontrakt aplikacji Free”)**

| Aplikacja | Backend | Punkty rozszerzeń | Szyna: publikacja / konsumpcja | Licznik przestrzeni | Cykl życia konta | Kontrole jakości | Krok w planie aplikacji |
|---|---|---|---|---|---|---|---|
| Mail | NestJS (`control-plane`), Next.js (BFF) — TypeScript | 5 | tak / tak | raport składowej `mail`, rezerwacja załącznika | konsument `identity.account.deleted` + część eksportu | wszystkie | krok „Kontrakt punktów rozszerzeń Premium” |

## Załącznik — Runbook Nexus Mail — elementy swoiste (rozwiązanie „Wsparcie i eksploatacja”, `docs/adr/0015-support-and-operations.md`)

Sekcje „Cofnięcie wydania” i „Odtworzenie z kopii” mają treść wspólnego wzoru runbooka rozwiązania „Wsparcie i eksploatacja” (kopie wyłącznie w ramach automatyzacji zatwierdzonej przez właściciela).

| Sekcja | Treść |
|---|---|
| Usługi | `mail` (webmail + BFF), `mail-control` (`control-plane`: API `/api/mail/v1/`, webhooki Stalwarta, cykl życia skrzynek, raport zużycia, harmonogram DKIM), `mail-stalwart` (Stalwart; dziś `poczta`); zadania `mail-stalwart-cert/.timer/.path` (dziś `danaco-poczta-cert`), `mail-stalwart-logi/.timer` (dziś `danaco-poczta-logi`, 30 dni dzienników) |
| Porty | według tabeli 0.1: webmail 9270 (Caddy), `control-plane` 9271 (wewnętrzny, `/metrics`) i 9273 (API przez Caddy), Stalwart HTTP 9272 (dziś 8080 do okna przełączenia migracji (poczta, kalendarze, MX `nexus.mail.pl`)), webmail `/metrics` 9274; porty protokołów pocztowych przedsionków — z puli 9460–9499; publiczne 25, 465, 587, 993 (Stalwart produkcji) i 443 (Caddy) |
| Magazyny | RocksDB `<katalog serwera poczty>/server/dane` (prawda: poczta, kalendarze, zadania, notatki, kontakty; po kroku „Miejsca dla aplikacji Free i usług Premium (19 składników)” planu `nexus-platform` katalog `dane/` składnika), konfiguracja i sekrety (0600, `LoadCredential`), dzienniki; PostgreSQL `nexus_mail`; Valkey ulotny (sesje BFF, użytkownik `nexus_mail`); Valkey szyny (`nexus:events:mail`) |
| Zimny start | PostgreSQL — Valkey, Valkey szyny — `danaco-nexus-identity` — `danaco-nexus-mail-stalwart` (`127.0.0.1:<port>/health/live/ready`) — `danaco-nexus-mail-control` (`9273/health/ready`) (moduł `events` nadrabia `*/changes` od punktów kontrolnych) — `danaco-nexus-mail` — przeładowanie Caddy; przed Calendar i Contacts |
| Rotacja sekretów | klucze DKIM — rotacja dwuetapowa w `control-plane` (aktywacja dopiero po weryfikacji rekordu DNS); klucz API zarządzania Stalwarta (tylko pętla zwrotna); klucze kont usługowych `svc-mail-events`, `svc-calendar-reminders`, `svc-contacts-indexer`, `svc-support-import` (tylko odczyt) oraz `svc-calendar-api`, `svc-contacts-api` (zapis typów kalendarza i kontaktów), `allowedIps` = `127.0.0.1`; sekret podpisu webhooków; tokeny usług (`client_credentials`); sekret klienta `nexus-mail-web` (BFF); hasła kont systemowych (`noreply@` dla `notifier`, `support@` dla rozwiązania „Wsparcie i eksploatacja”) — każda wymiana `sekrety.py rotuj mail <nazwa>` pod blokadą promocji |
| Zastosowanie planu | `pnpm --filter stalwart-plan cli render --env production` — `stalwart-cli apply --dry-run` (lista zmian w raporcie) — zastosowanie i `ReloadSettings` / `ReloadLookupStores` (rozdział „Dane do runbooka”) |
| Swoiste awarie | moduł `events` stoi — brak `mail.message.*` (powiadomienia i indeks opóźnione, poczta działa) — restart `danaco-nexus-mail-control`, przegląd nadrabia od punktu kontrolnego; `control-plane` niedostępny — poczta i IMAP działają, nie działają zakładanie skrzynek, API i webhooki (Stalwart ponawia); kolejka wychodząca rośnie (limity 100/h, 400/d, okres ochronny nowego konta — `mail.sending.throttled`); reputacja IP i PTR (blokady zewnętrzne `nexus-mail/BLOCKERS.md`); skrzynka `suspended` po utracie uprawnienia |
| Zależności | Stalwart, PostgreSQL, Valkey, Valkey szyny, `nexus-identity` (katalog OIDC), Nexus Cloud (eksport do `/Nexus Mail/`) |
