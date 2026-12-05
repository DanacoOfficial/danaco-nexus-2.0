<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/contacts.md -->
<!-- Responsibility:   Documents contacts.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Architektura — Nexus Contacts (`contacts`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `docs/architecture/contacts.md` (para: plan wykonawczy `contacts` (poza repozytorium)) |
| Składnik | `contacts` — Nexus Contacts, aplikacja usługowa Free (bez AI) |
| Repozytorium | `nexus-contacts/kod` (repozytorium wewnętrzne aplikacji `nexus-contacts`; w `repozytorium danaco-nexus-2.0` jako `nexus-contacts/` przez git subtree) |
| Pozycja w tabeli składników | `n = 12` (rozdział „Identyfikatory składników” w `docs/architecture/overview.md`); wartości — rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” |
| Warstwa | aplikacje Free (warstwa 2): Mail, One, Cloud, Photos, Calendar, Contacts, Password, Wallet, Chat, Search |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, protokół usunięcia konta i eksportu, prefiksy tras, katalog błędów RFC 9457, odbiorców i zakresy tokenów, kontrolę stanu i metryki, konwencję środowisk, wersje narzędzi (Python 3.12), punkty rozszerzeń Premium (załącznik „Punkty rozszerzeń Premium”) i regułę „Free bez AI” (łączniki narzędzi agenta `contacts_*` są w `nexus-agent`). Transport zdarzeń, licznik przestrzeni i kontrakt aplikacji Free opisuje `docs/adr/0004-shared-data-and-sync.md`. Kontraktów nie powtarza się tutaj; tabela podaje wartości tego składnika.

| Element | Wartość dla `contacts` |
|---|---|
| Identyfikator kodu, pozycja `n` | `contacts`, 12 |
| Repozytorium | `nexus-contacts/kod` |
| Porty | produkcja 9320 (HTTP) / 9321 (wewnętrzny); przedsionek składnika 9325 / 9326; przedsionek ekosystemu 9327 / 9328; procesy dodatkowe — rozdział „Porty składnika” |
| Konta, bazy, Valkey | `nexus-contacts`, `nexus-contacts-test`, `nexus-contacts-przedsionek`; bazy `nexus_contacts`, `nexus_contacts_test`, `nexus_contacts_przedsionek`; role `nexus_contacts_app`, `nexus_contacts_migrator`; klucze Valkey `contacts:*` |
| Hosty (wariant poddomen) | `contacts.danaco-nexus.pl`, `contacts.test.danaco-nexus.pl`, `contacts.przedsionek.danaco-nexus.pl` |
| Tokeny | `aud` = `nexus-contacts`; zakres aplikacji `nexus.contacts` (= `nexus.contacts.read` + `nexus.contacts.write`, załącznik „Tokeny użytkownika i oświadczenia planu”); zakres wewnętrzny `nexus.contacts.internal` z listą `x-nexus-clients`; klienci `nexus-contacts-web` (BFF), `nexus-contacts-service` |
| Zdarzenia | wydawca `contacts.*` (strumień `nexus:events:contacts`); grupa odbiorcza `contacts.events`; lejek `contacts.premium_extension.viewed` / `.activated` (`POST /api/contacts/v1/premium-extension-events`) |

Architektura i plan są parą (plan wykonawczy `contacts` (poza repozytorium)); numeracja rozdziałów pochodzi z opracowania źródłowego. Kroki planu mają w planie identyfikatory w postaci `<składnik>.<numer>`, zachowane jako klucze; w tym pliku kroki własne i kroki innych planów podaje się tytułem z tabeli kroków właściwego planu, a kroki rozwiązań przekrojowych — od kroku „Schematy” i kroku „Schemat deklaracji premium-extensions.schema.json” do kroku „Schemat notifications” (rozdział „Oznaczenia kroków planów” w `docs/architecture/overview.md`).

### 0.1 Porty składnika

| Przesunięcie | Produkcja | Przedsionek składnika (`-przedsionek`) | Przedsionek ekosystemu (`-test`) | Proces i rola |
|---|---|---|---|---|
| `+0` | 9320 | 9325 | 9327 | aplikacja webowa, `/health/*` |
| `+1` | 9321 | 9326 | 9328 | `api` — port wewnętrzny: `/api/contacts/v1/internal/*`, `/metrics` |
| `+2` | 9322 | z puli 9460–9499 | z puli 9460–9499 | `api` — API publiczne `/api/contacts/v1/*`, `/health/*` |
| `+3` | 9323 | z puli 9460–9499 | z puli 9460–9499 | `worker` — port wewnętrzny: `/health/*`, `/metrics` |

Przesunięcia `+0` i `+1` mają w przedsionkach stałe porty `+5`/`+6` (składnik) i `+7`/`+8` (ekosystem); procesy dodatkowe przedsionków dostają porty z puli 9460–9499 przydzielane w rejestrze składników `nexus-platform/uslugi/skladniki.json` (rozstrzygnięcie „Porty”).

### 0.2 Uzgodnienia z innymi dokumentami

| Sprawa | Ustalenie obowiązujące |
|---|---|
| Usunięcie konta | konsument `identity.account.deleted` w grupie `contacts.events` i potwierdzenie `receipts` (rozstrzygnięcie „Usunięcie konta”) |
| Publikacja zdarzeń `contacts.*` | bez zmian: nadawcą `contacts.*` jest `nexus-contacts`; Mail nie publikuje typów `contacts.*` |
| Przekroczenie przestrzeni (obraz w notatce, zdjęcie kontaktu) | API REST: 429 `limit-planu` (rozstrzygnięcie „Błędy HTTP”) |
| Porty | `+0` web, `+1` wewnętrzny API z `/metrics`, `+2` API publiczne, `+3` worker (tabela w rozdziale „Porty składnika”) |
| Dostęp do Stalwarta | BFF: token użytkownika z odbiorcą `nexus-mail` (`resource`, RFC 8707); usługa API: klucz `svc-contacts-api` na koncie wyznaczonym z `sub` (decyzja „Usługa API w TypeScript (NestJS 11), aplikacja webowa Next.js 16 + React 19 z BFF na @nexus/bff”); procesy w tle: klucz tylko do odczytu `svc-contacts-indexer` — `docs/architecture/mail.md`, rozdział „Protokoły standardowe” |
| „Ostatnio używane” | `POST /api/contacts/v1/suggestions/usage` wywoływane przez BFF webmaila po wysyłce (`docs/architecture/mail.md`, decyzja „Brak zdarzenia `mail.message.sent`”; decyzja o zasilaniu pozycji „ostatnio używane” trasą `POST /api/contacts/v1/suggestions/usage`); zdarzenie `mail.message.sent` nie powstaje |

## 1. Cel i miejsce w ekosystemie

Nexus Contacts to aplikacja Free obszaru „Organizacja”: jedna książka adresowa użytkownika dla całego ekosystemu. Użytkownik Free dostaje:

| Funkcja | Zakres Free |
|---|---|
| Kontakty | karty JSContact: imię i nazwisko, adresy e-mail, telefony, organizacja, adresy, daty, notatka, zdjęcie (do limitu rozmiaru) |
| Książki adresowe i grupy | wiele książek adresowych; grupy (JSContact `kind: group` z `members`) |
| Import i eksport | vCard 3.0 i 4.0 (`.vcf`), CSV (Google Kontakty, Outlook) |
| Duplikaty | wykrywanie kart o tym samym adresie e-mail lub telefonie, scalanie z wyborem pól |
| Podpowiedzi adresów | w Nexus Mail (adresaci), Nexus Calendar (uczestnicy), Nexus Chat (zaproszenia) |
| Synchronizacja | CardDAV dla telefonu i programów (Thunderbird, Apple Kontakty, DAVx5) |

Miejsce w ekosystemie: magazyn w Stalwarcie (`mail`); dostarcza podpowiedzi dla `mail`, `calendar`, `chat`, dokumenty dla `search`.

## 2. Stan wyjściowy (inwentarz, ścieżki sprawdzone 2026-10-03)

| Element | Ścieżka | Fakty |
|---|---|---|
| Klient kontaktów | `nexus-mail/nexus-mail/packages/jmap-client/src/contacts.ts` (106), klasa `ContactsApi`, funkcja `contactName` | `addressBooks`, `search(text, limit, scan)` (pobiera do 1000 kart i filtruje po stronie klienta — filtr `text` Stalwarta dopasowuje całe słowa i nie sortuje po nazwie, `PROGRESS.md`, wiersz o kontaktach), `save`, `remove`; typ `ContactCard` (RFC 9553: `name`, `emails`, `phones`, `organizations`, `notes`, `updated`); 3 testy |
| Uprawnienia sesji | `docs/plan-f8.md` „Weryfikacja przed kodem” | Stalwart ogłasza `urn:ietf:params:jmap:contacts` i `contacts:parse` (rozbiór vCard po stronie serwera) |
| Panel „Kontakty” | `nexus-mail/nexus-mail/apps/web/src/components/contacts-panel.tsx` (149) + test | wyszukiwanie, dodawanie, usuwanie; bez importu, eksportu, grup i duplikatów |
| Podpowiedzi adresów | `nexus-mail/nexus-mail/apps/web/src/components/mail-app.tsx` funkcja `suggestAddresses` (wiersze 86–97), przekazywana do redaktora jako `suggest` | `ContactsApi.search(text, 10)` — „Imię <adres>” |
| Push | `mail-app.tsx` `COLLABORATION_TYPES` (`ContactCard`, `AddressBook`) | |
| E2E | `nexus-mail/nexus-mail/tests/e2e/contacts.spec.ts` (2 testy: podpowiedź adresata, panel) | |
| CardDAV | `nexus-mail/docs/api.md` (Stalwart: CardDAV), `nexus-mail-server/packages/dns-zone/src/records.ts` (SRV `_carddavs._tcp`) | brak testów CardDAV w repozytoriach Nexus Mail (przeszukane `nexus-mail-server`, `nexus-mail/tests`) |
| Zaufanie filtra spamu | `nexus-mail-server/packages/stalwart-plan/src/plan.ts` `trustContacts: true` | kontakty obniżają ocenę spamu nadawcy — zmiana kontaktów wpływa na pocztę |
| Nexus AI | przeszukane `backend/nexus`, `frontend/src` | brak modułu kontaktów i CardDAV |
| Produkcja | `nexus-ai/deploy/poczta` | Stalwart produkcyjny bez publikacji JMAP/CardDAV (tylko `127.0.0.1:<port>`) — kontakty produkcyjne mogą istnieć tylko z dodawania przez Stalwart (na przykład automatyczne); sprawdzenie w inwentarzu (migracja z Nexusa 1.0 – poza planem 2.0) (2 karty vCard w Nextcloud) |

## 3. Rozstrzygnięcia projektowe

| Nr | Decyzja | Uzasadnienie | Odrzucone warianty |
|---|---|---|---|
| Decyzja 1 | Kontakty i grupy wyłącznie w Stalwarcie (JMAP Contacts, RFC 9610; JSContact, RFC 9553) | jeden magazyn, CardDAV i `trustContacts` działają na tych samych danych | baza kontaktów w PostgreSQL — dublowanie i utrata CardDAV |
| Decyzja 2 | Podpowiedzi adresów z indeksu pomocniczego w PostgreSQL (`address_suggestions`), zasilanego zmianami `ContactCard/changes` i zgłoszeniami użycia adresów (`POST /suggestions/usage`, decyzja 5 w tej tabeli) | dziś każde wpisanie znaku pobiera do 1000 kart (`ContactsApi.search`); indeks daje odpowiedź < 50 ms i wspólne API dla Mail, Calendar i Chat | wyszukiwanie przez `ContactCard/query` — filtr Stalwarta dopasowuje tylko całe słowa |
| Decyzja 3 | Grupy = karty `kind: group` z `members` (identyfikatory `uid` kart) | standard JSContact, zgodność z CardDAV (vCard 4 `KIND:group`; Apple używa `X-ADDRESSBOOKSERVER-KIND` — zgodność do sprawdzenia w kroku „Duplikaty” w plan wykonawczy `contacts` (poza repozytorium)) | kategorie (`keywords`) — brak zgodności z grupami Apple |
| Decyzja 4 | Usługa API w TypeScript (NestJS 11), aplikacja webowa Next.js 16 + React 19 z BFF na bibliotece `@nexus/bff` (krok „Publikacja @nexus/bff”, klient `nexus-contacts-web`, prefiks sesji `contacts:`, trasy `/api/contacts/v1/auth/*`, `/api/contacts/v1/jmap/*`, token odbiorcy `nexus-mail` przez `resource`) i trybem offline na `@nexus/sync` (krok „Uogólnienie packages/sync do JmapTypeBackend<T>”, `JmapTypeBackend<ContactCard>`); usługa API sięga do Stalwarta kluczem `svc-contacts-api` (zapis wyłącznie `AddressBook`, `ContactCard`, `Blob`) na koncie wyznaczonym z `sub` tokenu (`GET /api/mail/v1/internal/stalwart-accounts/{sub}`), z kontrolą `myRights` udostępnionych książek | jak calendar (`docs/architecture/calendar.md`, decyzje „Aplikacja webowa mówi JMAP przez własny BFF zbudowany na bibliotece @nexus/bff”, „Usługa API w TypeScript (NestJS 11, pg), aplikacja webowa Next.js 16 + React 19” i „Dostęp usługi API do Stalwarta”); `docs/architecture/mail.md`, decyzja „packages/bff i packages/sync są bibliotekami publikowanymi” i rozdział „Protokoły standardowe” | własna kopia BFF — odrzucona w `docs/architecture/mail.md`, decyzja „packages/bff i packages/sync są bibliotekami publikowanymi”; wymiana tokenu RFC 8693 — zarezerwowana dla usług Premium |
| Decyzja 5 | „Ostatnio używane” zasila trasa `POST /api/contacts/v1/suggestions/usage` `{addresses: [{address, display_name}] (≤ 100), context}` wywoływana przez BFF webmaila po udanym `EmailSubmission/set` tokenem użytkownika (odbiorca `nexus-contacts`, zakres `nexus.contacts.read`; `docs/architecture/mail.md`, decyzja „Brak zdarzenia `mail.message.sent`”); moduł API aktualizuje `address_suggestions` (źródło `recent`, `use_count`, `last_used_at`); błąd lub 503 nie wpływa na wysyłkę | adresy korespondentów nie trafiają na szynę (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Koperta (wiążąca)”); wywołanie synchroniczne nie wymaga dostępu konta usługowego do poczty; jedno API dla Mail i Calendar | zdarzenie `mail.message.sent` + trasa `sent-recipients` — odrzucone: typ nie powstaje (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”), osobny zakres i klient tylko dla jednej funkcji; odczyt „Wysłanych” kluczem usługowym — rozszerza uprawnienia na treść poczty. Ograniczenie: wiadomości wysłane z klientów IMAP/SMTP nie zasilają „ostatnio używanych” |
| Decyzja 6 | Nadawcą zmian `contacts.*` jest proces `worker` repozytorium `nexus-contacts` (moduł `contacts-events`: `ContactCard/changes`, `AddressBook/changes` przez `changes-feed`; dostęp kluczem `svc-contacts-indexer`); zdarzenia własnych operacji API (`contacts.contact.merged`, `contacts.import.completed`, lejek) publikuje proces `api` przez ten sam `event_outbox` — jak `docs/architecture/calendar.md`, decyzja „Jedynym nadawcą `calendar.*` jest proces `worker`” | rejestr `docs/adr/0004-shared-data-and-sync.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)” (`nexus-contacts/worker`); jedno źródło bez duplikatów | moduł `events` `control-plane` (`docs/architecture/mail.md`, decyzja „Zdarzenia ze Stalwarta bez osobnego procesu mostu” — publikuje wyłącznie `mail.*`) |
| Decyzja 7 | Zakres podpowiedzi: `GET /suggestions` przyjmuje **`nexus.contacts.read`** ; token z odbiorcą `nexus-contacts` uzyskują klienci `nexus-mail-web`, `nexus-calendar-web`, `nexus-chat-web` parametrem `resource` (RFC 8707; `docs/architecture/identity.md`, rozdział „Rejestr klientów OIDC (25 repozytoriów)”) | konwencja zakresów `nexus.<id>` / `nexus.<id>.read` (rozstrzygnięcie „Tokeny”); `docs/architecture/chat.md` już wywołuje `/suggestions` z `nexus.contacts.read`; ograniczenie ujawnianych danych zapewnia kształt odpowiedzi (bez telefonów, notatek i pełnych kart), limit `q` i limit żądań, nie osobny zakres | osobny zakres podpowiedzi — trzeci rodzaj zakresu bez potrzeby; `nexus.chat.read` jako zakres wywołania Contacts (`docs/architecture/chat.md` tabela API) — zakres innego serwera zasobów |
| Decyzja 8 | Domyślna książka adresowa zakładana leniwie przy pierwszym żądaniu (jak `docs/architecture/calendar.md`, decyzja „Domyślny kalendarz „Kalendarz”, lista zadań „Zadania” i skrzynka `Notes` zakładane leniwie”); konto Stalwarta zakłada `nexus-mail` po `identity.account.created` bez adresu (`docs/architecture/mail.md`, decyzja „Konto Stalwarta dla każdego konta Nexus Home”) | jak w decyzji o leniwym zakładaniu domyślnego kalendarza | konsumpcja `mail.mailbox.created` (`docs/architecture/mail.md`, decyzja „Zakładanie obiektów domyślnych”) — nie powstaje u użytkownika bez adresu; `mail.account.provisioned` — typ odrzucony w `docs/architecture/mail.md`, decyzja „Zakładanie obiektów domyślnych” |

## 4. Repozytorium `nexus-contacts` i moduły

```
nexus-contacts/
├── apps/
│   ├── web/                    Next.js 16, React 19: lista, karta, edycja, grupy, import/eksport, duplikaty; BFF (/api/contacts/v1/auth/*, /api/contacts/v1/jmap/*); powłoka Nexus Home
│   ├── api/                    NestJS 11: REST /api/contacts/v1/ (port publiczny, w tym POST /suggestions/usage) i trasy usługowe (port wewnętrzny), OpenAPI 3.1, klucz svc-contacts-api (decyzja 4 w tabeli „Rozstrzygnięcia projektowe”)
│   └── worker/                 proces w tle, jedna instancja z dzierżawą w Valkey; moduły:
│                                 contacts-events    — ContactCard/changes, AddressBook/changes (changes-feed, push JMAP, klucz svc-contacts-indexer), publikacja contacts.* (decyzja 6 w tabeli „Rozstrzygnięcia projektowe”), aktualizacja address_suggestions, kandydaci duplikatów
│                                 account-lifecycle  — grupa contacts.events: identity.account.export_requested (część eksportu .vcf), identity.account.deleted (usunięcie danych pomocniczych i potwierdzenie receipts)
│                                 outbox-relay       — przekaźnik event_outbox → nexus:events:contacts
├── packages/
│   ├── contacts-domain/        normalizacja adresów i telefonów (E.164), reguły duplikatów, scalanie kart, odwzorowanie CSV Google/Outlook → JSContact
│   ├── contacts-api-contract/  OpenAPI i typy TS klienta (dla nexus-mail, nexus-calendar, nexus-chat)
│   ├── suggest-client/         lekki klient podpowiedzi z pamięcią podręczną i anulowaniem żądań (dla pól adresatów w Mail, Calendar, Chat)
│   └── migration/              CLI nexus-contacts-migrate: contacts-from-nextcloud (CardDAV Nextcloud → Stalwart), tryb --sprawdz; wywoływane przez skrypt kalendarze-kontakty (migracja.09)
├── extensions/premium.json       deklaracja punktów rozszerzeń (format docs/architecture/overview.md, załącznik „Punkty rozszerzeń Premium”); w artefakcie meta/premium-extensions.json
├── contracts/                  zdarzenia/*.schema.json, oczekiwania/*.json
├── migrations/                   migracje PostgreSQL bazy nexus_contacts (expand / contract / data)
├── nexus-release.toml
├── tests/ (contract, e2e, interop)
├── deploy/
└── docs/adr/                   ADR K1–K8
```

Telefony: normalizacja do E.164 biblioteką `libphonenumber-js` — **do potwierdzenia w kroku „Repozytorium nexus-contacts z szablonu, kontrola jakości” w plan wykonawczy `contacts` (poza repozytorium)** (wersja z rejestru npm; biblioteka nie jest dziś zależnością projektów Nexus).

Zależności pakietowe jak w `nexus-calendar` (`docs/architecture/calendar.md`, rozdział „Repozytorium `nexus-calendar` i moduły”): `@nexus/jmap-client` (krok „Publikacja @nexus/jmap-client w rejestrze pakietów platformy”, `ContactsApi`, `changes-feed`) — krok „Rdzeń API i BFF”; `@nexus/bff` (krok „Publikacja @nexus/bff”) — krok „Rdzeń API i BFF” (BFF i sesja w testach integracyjnych) i krok „Aplikacja webowa”; `@nexus/sync` (krok „Uogólnienie packages/sync do JmapTypeBackend<T>”, `JmapTypeBackend<ContactCard>`) — krok „Aplikacja webowa” (tryb offline); `@nexus/events` (krok „events-ts”) — krok „Zdarzenia contacts.*”; `@nexus/app-contract` (kroki od „nexus-contract check-extensions — warstwy 1 i 2 z listą free-bez-ai.json” do „Zestaw zgodności conformance/service szkieletu usługi”) — krok „Repozytorium nexus-contacts z szablonu, kontrola jakości”; `@nexus/design-react`, `@nexus/design-shell` (kroki „@nexus/design-styles + @nexus/design-react”, „@nexus/design-shell”) — kroki „Aplikacja webowa”, „Punkty rozszerzeń Premium”; `@nexus/identity-client`, `@nexus/entitlements` (kroki „Pakiety klienckie nexus-identity-client”, „Biblioteka @nexus/entitlements”) — krok „Rdzeń API i BFF” (kroki własne w plan wykonawczy `contacts` (poza repozytorium)). Przy opóźnieniu kroku „Publikacja @nexus/bff” albo „Uogólnienie packages/sync do JmapTypeBackend<T>” — przypięta wersja przedpremierowa `0.x`, bez kopii kodu.

## 5. Interfejsy

### 5.1 API REST `/api/contacts/v1/`

Trasy powłoki w BFF (załącznik „Rejestr aplikacji” w `docs/architecture/overview.md`, `docs/adr/0008-design-system-and-navigation.md`, rozdział „Powłoka Nexus Home — kontrakt”): `GET /api/contacts/v1/shell/context`, `PATCH /api/contacts/v1/shell/preferences`, `GET /api/contacts/v1/shell/suggest` (podpowiedzi Nexus Search przez `GET /api/search/v1/internal/accounts/{sub}/suggest`), `GET /api/contacts/v1/shell/avatar`, `POST /api/contacts/v1/auth/logout`; pomocniki `nexus-api-contracts` / `@nexus/api-contracts`; klient `nexus-contacts-service` z zakresami `nexus.home.internal` i `nexus.search.internal`; zależność od kroków „Kontekst powłoki i API wewnętrzne powłoki” i „@nexus/design-shell”.

Konwencje jak w `docs/architecture/calendar.md`, rozdział „API REST `/api/calendar/v1/`” (dwa nasłuchy procesu `api`: publiczny `+2` z `/health/*` i wewnętrzny `+1` z trasami usługowymi i `/metrics`; błędy z katalogu `problemy.json`). Zakresy (decyzja „Zakres podpowiedzi” w tabeli „Rozstrzygnięcia projektowe”, rozstrzygnięcie „Tokeny”): `nexus.contacts.write` (odczyt i zapis), `nexus.contacts.read` (odczyt, w tym podpowiedzi i zgłoszenie użycia dla Mail, Calendar i Chat), wewnętrzny `nexus.contacts.internal` (klient `nexus-search-service`).

| Metoda | Trasa | Opis | Zakres |
|---|---|---|---|
| GET | `/address-books` | książki adresowe (własne i udostępnione) | `nexus.contacts.read` |
| POST / PATCH / DELETE | `/address-books`, `/address-books/{book_id}` | zarządzanie książkami (usunięcie z `confirm=true`) | `nexus.contacts.write` |
| GET | `/contacts` | lista: `cursor`, `limit`, `book_id`, `group_id`, `q` (prefiks imienia, nazwiska, adresu, telefonu — z indeksu), sortowanie `name` | `nexus.contacts.read` |
| GET | `/contacts/{contact_id}` | pełna karta JSContact | `nexus.contacts.read` |
| POST | `/contacts` | nowa karta (`Idempotency-Key`) | `nexus.contacts.write` |
| PATCH | `/contacts/{contact_id}` | częściowa zmiana (JSON Merge Patch — `ContactCard/set` `update`), `If-Match` | `nexus.contacts.write` |
| DELETE | `/contacts/{contact_id}` | usunięcie (usuwa też z `members` grup) | `nexus.contacts.write` |
| GET | `/contacts/{contact_id}/photo` | zdjęcie (blob JMAP) | `nexus.contacts.read` |
| PUT | `/contacts/{contact_id}/photo` | zdjęcie kontaktu (JPEG, PNG, WebP; `CONTACTS_PHOTO_MAX_BYTES`, propozycja 1 MiB; serwer zmniejsza do 512 px i usuwa metadane EXIF); `If-Match` karty; gdy `used + rozmiar > limit` metryki `storage.bytes` (`GET /api/billing/v1/entitlements/{sub}` przez `@nexus/entitlements`) — `429 limit-planu` (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Egzekwowanie”, decyzja o odpowiedzi 429: `limit_name`, `limit`, `used`, `requested`, `manage_url`) | `nexus.contacts.write` |
| DELETE | `/contacts/{contact_id}/photo` | usunięcie zdjęcia (zawsze dozwolone) | `nexus.contacts.write` |
| GET | `/groups` | grupy | `nexus.contacts.read` |
| POST / PATCH / DELETE | `/groups`, `/groups/{group_id}` | grupy (`name`, `members`) | `nexus.contacts.write` |
| POST | `/groups/{group_id}/members` / DELETE `/groups/{group_id}/members/{contact_id}` | członkostwo | `nexus.contacts.write` |
| POST | `/imports` | import `.vcf` (vCard 3/4 przez `ContactCard/parse`) albo `.csv` (`format`: `google`, `outlook`); `202` + `import_id`; opcja `on_duplicate`: `skip`, `merge`, `create` | `nexus.contacts.write` |
| GET | `/imports/{import_id}` | stan importu | `nexus.contacts.read` |
| GET | `/exports.vcf` | eksport (`book_id`, `group_id`) do vCard 4.0 (domyślnie) lub 3.0 (`version=3.0` dla starszych klientów) | `nexus.contacts.read` |
| GET | `/duplicates` | grupy kandydatów duplikatów (powód: ten sam e-mail, ten sam telefon, to samo imię i nazwisko + organizacja) | `nexus.contacts.read` |
| POST | `/duplicates/merge` | scalenie: `{target_id, source_ids[], field_choices}` — karta docelowa zaktualizowana, źródła usunięte, członkostwa grup przeniesione — jedno żądanie JMAP | `nexus.contacts.write` |
| POST | `/duplicates/dismiss` | oznaczenie pary jako różne osoby | `nexus.contacts.write` |
| GET | `/suggestions` | podpowiedzi: `q` (≥ 1 znak), `limit` ≤ 20, `context` (`mail`, `calendar`, `chat`); wynik `[{display_name, address, contact_id, source, group_id}]`, `source`: `contact` albo `recent`; grupy zwracane jako jedna pozycja rozwijana do adresów; dla `context=chat` tylko adresy kont Nexus (pole `nexus_account: true`, sprawdzenie przez `Principal/query` z pamięcią 10 min) | `nexus.contacts.read` |
| POST | `/suggestions/usage` | zgłoszenie użytych adresów po wysyłce `{"addresses": [{"address", "display_name"}] (≤ 100), "context": "mail"\|"calendar"}` — aktualizacja `address_suggestions` (źródło `recent`, `use_count`, `last_used_at`); 204; wywołuje BFF webmaila (`docs/architecture/mail.md`, decyzja „Brak zdarzenia `mail.message.sent`”) | `nexus.contacts.read` |
| POST | `/contacts/from-address` | „Dodaj do kontaktów” z nagłówka wiadomości (`display_name`, `address`); idempotentne po adresie | `nexus.contacts.write` |
| POST | `/premium-extension-events` | zdarzenie lejka `{extension_id, kind: viewed|activated, surface, session_id}` — `contacts.premium_extension.<kind>` (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”); `extension_id` spoza deklaracji — 422 `walidacja` | `nexus.contacts.read` |
| GET | `/sync-info` | adres CardDAV i instrukcja | `nexus.contacts.read` |

Trasy usługowe (port wewnętrzny):

| Metoda | Trasa | Opis | Zakres |
|---|---|---|---|
| GET | `/internal/search-documents?user_id=&since=&cursor=`, `/internal/search-documents/{document_id}?user_id=` | dokumenty indeksu w formacie pakietu `search-contract` (`docs/architecture/search.md`, krok „Pakiet kontraktu dla aplikacji”): `contact:<jmap_id>`, `group:<jmap_id>`; 404/410 dla usuniętych | `nexus.contacts.internal` |
| GET | `/health/live`, `/health/ready?rodzaj=lekka\|ciezka` | kontrola zdrowia `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Kontrakt gotowości i kontrole `doctor`” (rozstrzygnięcie „Kontrola stanu i metryki”): lekka — PostgreSQL, Valkey szyny, JWKS; ciężka — dodatkowo Stalwart, opóźnienie grup `contacts.*`, wiek `event_outbox`, wpisy w strumieniu martwych; `{skladnik: "contacts", wersja, kontrole}`; na porcie usługi każdego procesu | — (Caddy nie wystawia) |

### 5.2 Protokoły standardowe

| Protokół | Kto mówi | Gdzie |
|---|---|---|
| JMAP Contacts (`urn:ietf:params:jmap:contacts`, `contacts:parse`) | aplikacja webowa (BFF), API, proces `worker` | Stalwart |
| JMAP push (SSE przez BFF) | aplikacja webowa | Stalwart (typy `ContactCard`, `AddressBook`) |
| CardDAV (RFC 6352) | Thunderbird, Apple Kontakty, DAVx5 | Stalwart, `/.well-known/carddav` + SRV `_carddavs._tcp` (publikacja: `mail`) |
| vCard 3.0/4.0 (RFC 2426, 6350) | import i eksport | API |

### 5.3 Zdarzenia

Strumień `nexus:events:contacts` (użytkownik ACL Valkey `nexus_contacts`, prawo `XADD` tylko do tego strumienia), publikacja wyłącznie przez `event_outbox` bazy `nexus_contacts` i `outbox-relay` procesu `worker` (decyzja „Nadawcą zmian `contacts.*` jest proces `worker`”). Koperta jak w `docs/architecture/calendar.md`, rozdział „Zdarzenia” (`source` = `nexus-contacts/worker` albo `nexus-contacts/api`, `subject` = `sub`, `data.object_id` = `<accountId>:<id JMAP>`). W `data` bez imion, nazw, adresów, telefonów i nazw grup (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Koperta (wiążąca)”). Wiersze rejestru `nexus-platform/contracts/zdarzenia/registry.json`:

| Typ | Proces logiczny | `data.object_id` | `data` | Konsumenci (grupy) |
|---|---|---|---|---|
| `contacts.contact.created` / `.updated` / `.deleted` | `contacts-events` | `<accountId>:<contactId>` | `address_book_id`, `has_photo` (bool) | `search.indexer` |
| `contacts.contact.merged` | `api` | `<accountId>:<contactId>` (karta docelowa) | `source_ids[]` | `search.indexer` (usunięcie źródeł z indeksu) |
| `contacts.group.created` / `.updated` / `.deleted` | `contacts-events` | `<accountId>:<groupId>` | `address_book_id`, `member_count` | `search.indexer` |
| `contacts.import.completed` | `api` | `import_id` | `accepted`, `merged`, `rejected` | `home.notifier` |
| `contacts.duplicates.detected` | `contacts-events` | — (zdarzenie konta; `subject` = `sub`) | `candidate_groups` (liczba) | `home.notifier` (najwyżej raz na dobę) |
| `contacts.premium_extension.viewed` / `.activated` | `api` | — | `extension_id`, `plan`, `surface`, `session_id`; w `activated` także `target` | `billing.funnel` |

Katalog powiadomień `docs/adr/0007-notifications.md` (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”) nie ma źródeł Contacts w pierwszym wydaniu; `contacts.import.completed` i `contacts.duplicates.detected` są źródłami drugiego wydania. Do tego czasu stan importu pokazuje aplikacja (`GET /imports/{id}`), a liczbę duplikatów — plakietka w widoku „Duplikaty”.

Konsumowane (idempotencja przez `processed_events`):

| Typ | Strumień | Grupa | Działanie |
|---|---|---|---|
| `identity.account.export_requested` | `nexus:events:identity` | `contacts.events` | protokół eksportu `docs/adr/0004-shared-data-and-sync.md`, rozdział „Eksport (rozstrzygnięcie 5)” — rozdział „Cykl życia konta: usuwanie i eksport” |
| `identity.account.deleted` | `nexus:events:identity` | `contacts.events` | usunięcie danych pomocniczych i potwierdzenie `receipts` — rozdział „Cykl życia konta: usuwanie i eksport” |
| `billing.entitlements.changed` | `nexus:events:billing` | `contacts.events` | unieważnienie pamięci limitów `contacts.entries`, `storage.bytes` |

Nie konsumowane: `billing.usage.threshold_reached` (stan licznika z migawki `nexus-billing`), `mail.mailbox.created` (zakładanie leniwe, decyzja „Domyślna książka adresowa zakładana leniwie”).

## 6. Model danych

### 6.1 Magazyn prawdy — Stalwart

| Byt | Obiekt JMAP | Klucz | Pola |
|---|---|---|---|
| Książka adresowa | `AddressBook` | `id` | `name`, `isDefault`, `isSubscribed`, `sortOrder`, `shareWith`, `myRights` |
| Kontakt | `ContactCard` (`kind: individual` lub `org`) | `id`, `uid` | `name` (`full`, `components`), `emails`, `phones`, `organizations`, `addresses`, `anniversaries`, `notes`, `media` (zdjęcie), `updated` |
| Grupa | `ContactCard` `kind: group` | `id`, `uid` | `name`, `members` (`uid` — `true`) |

### 6.2 Dane pomocnicze — PostgreSQL, baza `nexus_contacts`

| Tabela | Klucz | Kolumny | Rola |
|---|---|---|---|
| `jmap_sync_state` | (`user_id`, `data_type`) | `state`, `updated_at` | stan `ContactCard/changes` |
| `address_suggestions` | (`user_id`, `address`) | `display_name`, `contact_id` (null dla `recent`), `source`, `use_count`, `last_used_at`, `search_terms` (`tsvector` + indeks trigramowy `pg_trgm` po imieniu, nazwisku i adresie) | podpowiedzi (decyzja „Podpowiedzi adresów z indeksu pomocniczego w PostgreSQL”); odtwarzalne z JMAP (poza `recent`) |
| `duplicate_candidates` | `id` UUIDv7 | `user_id`, `contact_ids` (tablica posortowana), `reason`, `detected_at` | wyniki wykrywania |
| `duplicate_dismissals` | (`user_id`, `contact_uid_a`, `contact_uid_b`) | `dismissed_at` | pary oznaczone jako różne osoby |
| `imports` | `id` UUIDv7 | `user_id`, `book_id`, `format`, `status`, `accepted`, `merged`, `rejected`, `errors` JSONB, `created_at`, `finished_at` | importy |
| `search_changes` | `id` bigserial | `user_id`, `document_id`, `change`, `changed_at` | dziennik zmian dla indeksatora (7 dni) |
| `event_outbox` | `id` | DDL `docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja” | outbox transakcyjny |
| `processed_events` | (`group_name`, `event_id`) | `processed_at` | idempotencja grupy `contacts.events` |
| `account_lifecycle_runs` | (`kind`, `operation_id`) | `user_id`, `status`, `counts`, `sha256`, `completed_at` | idempotentne usuwanie i eksport, jak w `nexus_calendar` (`docs/architecture/calendar.md`, rozdział „Dane pomocnicze — PostgreSQL, baza `nexus_calendar`”) |

## 7. Zależności 

| Składnik | Kierunek | Interfejs | Wymagane w kroku | Charakter |
|---|---|---|---|---|
| `mail` | korzysta z | Stalwart: JMAP Contacts, CardDAV — plan z katalogiem OIDC (krok „Środowiska planu production, test, przedsionek w stalwart-plan” w plan wykonawczy `mail` (poza repozytorium)) i stos testowy (krok „Stos kontroli jakości”); klucze usługowe `svc-contacts-indexer` i `svc-contacts-api` (decyzja „Usługa API w TypeScript (NestJS 11), aplikacja webowa Next.js 16 + React 19 z BFF na @nexus/bff”), trasa `GET /api/mail/v1/internal/stalwart-accounts/{sub}` (kroki „Środowiska planu production, test, przedsionek w stalwart-plan”, „Konta Stalwarta dla wszystkich kont Nexus Home”); konto Stalwarta bez adresu po `identity.account.created` (krok „Konta Stalwarta dla wszystkich kont Nexus Home”) | kroki „Rdzeń API i BFF”, „Podpowiedzi adresów” w plan wykonawczy `contacts` (poza repozytorium) | twarda |
| `mail` | korzysta z | `@nexus/jmap-client` (`ContactsApi`, `changes-feed`) opublikowany (krok „Publikacja @nexus/jmap-client w rejestrze pakietów platformy”) | krok „Rdzeń API i BFF” | twarda |
| `mail` | korzysta z | biblioteka `@nexus/bff` (krok „Publikacja @nexus/bff”) | kroki „Rdzeń API i BFF”, „Aplikacja webowa” | twarda (zastępczo przypięta wersja `0.x`) |
| `mail` | korzysta z | biblioteka `@nexus/sync` z `JmapTypeBackend<ContactCard>` (krok „Uogólnienie packages/sync do JmapTypeBackend<T>”) | krok „Aplikacja webowa” | miękka (bez niej widoki tylko online; scenariusz offline kroku „Aplikacja webowa” czeka na krok „Uogólnienie packages/sync do JmapTypeBackend<T>”) |
| `mail` | korzysta z | publikacja CardDAV przez Caddy (krok „deploy/”) | krok „Zgodność CardDAV i integracja z Mail” | twarda |
| `mail` | dostarcza dla | panel „Kontakty” gotowy do przejęcia z webmaila; `GET /suggestions`, `POST /suggestions/usage` (decyzja „„Ostatnio używane” zasila trasa `POST /api/contacts/v1/suggestions/usage`”), `POST /contacts/from-address`, pakiet `suggest-client` (zastępuje `suggestAddresses` w `mail-app.tsx`, `docs/architecture/mail.md`, decyzja „Podpowiedzi adresów w webmailu przechodzą na `suggest-client` i `GET /api/contacts/v1/suggestions`”) — krok „Webmail w powłoce Nexus Home” czeka na krok „Aplikacja webowa” (panel) i krok „Podpowiedzi adresów” (podpowiedzi) | kroki „Podpowiedzi adresów”, „Aplikacja webowa” | twarda (dla `docs/architecture/mail.md`) |
| `calendar` | dostarcza dla | `GET /suggestions` (`context=calendar`) | krok „Podpowiedzi adresów” | miękka |
| `chat` | dostarcza dla | `GET /suggestions` (`context=chat`) — zakres `nexus.contacts.read` (decyzja „Zakres podpowiedzi”); kroki `docs/architecture/chat.md` „Moderacja i ochrona przed spamem”, „Aplikacja web w powłoce @nexus/design-shell” | krok „Podpowiedzi adresów” | miękka |
| `search` | dostarcza dla | zdarzenia `contacts.*`, `GET /internal/search-documents*` — krok „Odwzorowania sześciu źródeł” czeka na krok „Zdarzenia contacts.*” | krok „Zdarzenia contacts.*” | miękka |
| `search` | korzysta z | pakiet `search-contract` (krok „Pakiet kontraktu dla aplikacji”) | krok „Zdarzenia contacts.*” | twarda |
| `tozsamosc` | korzysta z | klienci `nexus-contacts-web` (poufny, BFF), `nexus-contacts-service` (`client_credentials`), serwer zasobów `nexus-contacts` (krok „Rejestr klientów i serwerów zasobów w bazie”); `@nexus/identity-client` (krok „Pakiety klienckie nexus-identity-client”); odbiorca `nexus-mail` na liście zasobów `nexus-contacts-web` (`resource`); wpis `contacts` w `deletion_consumers` i część eksportu (krok „Procedura usunięcia konta”) | kroki „Rdzeń API i BFF”, „Cykl życia konta” | twarda |
| `platnosci` | korzysta z | zakresy `nexus.contacts.write`, `nexus.contacts.read` dla klientów Mail, Calendar, Chat; oświadczenia planu (krok „Reguła zakresów i przypadki oświadczeń dla nexus-identity”); `@nexus/entitlements` (krok „Biblioteka @nexus/entitlements”) — limit `contacts.entries`, `storage.bytes` | kroki „Rdzeń API i BFF”, „Punkty rozszerzeń Premium” | twarda |
| `platforma` | korzysta z | miejsce składnika: konto, baza `nexus_contacts` z `pg_trgm`, użytkownik Valkey, Caddy, porty z rozdziału „Kontrakty wspólne, wartości składnika i oznaczenia” (krok „Miejsca dla aplikacji Free i usług Premium (19 składników), wyłącznie własne instancje Nexusa 2.0”); przedsionek repozytorium (krok „Przedsionek repozytorium (środowisko przedsionek)”); kontrakt gotowości (krok „doctor/”) | kroki „Repozytorium nexus-contacts z szablonu, kontrola jakości”, „Rdzeń API i BFF”, „Wydanie” | twarda |
| `platforma` | korzysta z | krok „Szkielet repozytorium” (szablon), kroki od „Artefakt i rejestr” do „Promocja do produkcji wewnętrznej” (artefakt, przedsionek repozytorium, promocja wewnętrzna), kroki od „Budowa główna” do „Promocja publiczna i cofnięcie” (budowa główna, przedsionek ekosystemu, produkcja publiczna) | kroki „Repozytorium nexus-contacts z szablonu, kontrola jakości”, „Wydanie”, „Budowa główna i produkcja publiczna” | twarda |
| `design` | korzysta z | `@nexus/design-react` (krok „@nexus/design-styles + @nexus/design-react”), `@nexus/design-shell` ze slotem punktów rozszerzeń (krok „@nexus/design-shell”) | kroki „Aplikacja webowa”, „Punkty rozszerzeń Premium” | twarda |
| `home` | dostarcza dla | składnik budowy głównej, wpis w rejestrze aplikacji (krok „Rejestr, stan aplikacji i panel startowy”) | krok „Budowa główna i produkcja publiczna” | miękka |
| rozstrzygnięcie „Wspólne dane i synchronizacja” (`docs/adr/0004-shared-data-and-sync.md`) | korzysta z | `@nexus/events` (krok „events-ts”), `check-events` (krok „nexus-contract check-events w kontroli jakości nadawcy i konsumenta”), `changes-feed` (krok „Źródła Stalwarta”), testy konfliktów (krok „Silnik offline @nexus/jmap-sync”), zestawy cyklu życia (kroki „Usunięcie”, „Eksport”) | kroki „Zdarzenia contacts.*”, „Aplikacja webowa”, „Cykl życia konta” | twarda |
| rozstrzygnięcie „Wspólne dane i synchronizacja” (kontrakt aplikacji Free) | korzysta z | kroki od „Schemat deklaracji premium-extensions.schema.json” do „Strażnik wyjścia HTTP” (deklaracja, slot, `check-extensions`, generator E2E, strażnik wyjścia), krok „Zestaw zgodności conformance/service szkieletu usługi” (`conformance/service`), krok „Wpięcie kontraktu w szablon repozytorium” (szablon wpięcia) | kroki „Repozytorium nexus-contacts z szablonu, kontrola jakości”, „Rdzeń API i BFF”, „Punkty rozszerzeń Premium” | twarda |
| rozstrzygnięcie „Powiadomienia w ekosystemie Nexus” (`notifier`) | dostarcza dla | `contacts.import.completed`, `contacts.duplicates.detected` — źródła drugiego wydania `docs/adr/0007-notifications.md` | krok „Zdarzenia contacts.*” | miękka |
| `cloud` | dostarcza dla | wymaganie: CardDAV wyłączony dla nowych kont w instancji Nextclouda (krok „Instancja Nextcloud w nextcloud/ i jednostki w miejscu składnika”), zapis CardDAV zablokowany od startu okna przełączenia migracji: poczta, kalendarze, MX `nexus.mail.pl` (`W-C1`) | krok „Narzędzie migracji packages/migration” | twarda (dla migracji) |
| `agent-nexus` | dostarcza dla | punkty rozszerzeń (rozdział „Punkty rozszerzeń Premium”), API z zakresem agenta — konektor `contacts` w kroku „Konektory danych aplikacji Free” | krok „Punkty rozszerzeń Premium” | miękka |
| `migracja` | dostarcza dla | CLI `nexus-contacts-migrate` dla skryptu `kalendarze-kontakty` (`migracja.09`, okno `migracja.19`); wymagania z plan wykonawczy `contacts` (poza repozytorium), rozdział „Wymagania migracyjne (poza planem 2.0)” | krok „Narzędzie migracji packages/migration” | twarda (dla migracji) |

## 8. Wymagania do planu Stalwarta (realizuje `mail`)

| Wymaganie | Uzasadnienie |
|---|---|
| Publikacja CardDAV (`/.well-known/carddav`) przez Caddy | synchronizacja klientów zewnętrznych |
| Klucz API konta usługowego `svc-contacts-indexer` tylko do odczytu (`AddressBook/get`, `ContactCard/get`, `ContactCard/changes`), `allowedIps` = `127.0.0.1`, plik 0600 przez `LoadCredential` konta `nexus-contacts` (`docs/architecture/mail.md`, decyzje „Zdarzenia ze Stalwarta bez osobnego procesu mostu” i „Konta systemowe jako interfejsy dla innych składników”, krok „Środowiska planu production, test, przedsionek w stalwart-plan”) | indeks podpowiedzi, duplikaty, zdarzenia, eksport |
| Klucz API konta usługowego `svc-contacts-api` z zapisem `AddressBook`, `ContactCard`, `Blob` (`docs/architecture/mail.md`, rozdział „Protokoły standardowe”) | usługa API (decyzja „Usługa API w TypeScript (NestJS 11), aplikacja webowa Next.js 16 + React 19 z BFF na @nexus/bff”) |
| Limit rozmiaru zdjęcia kontaktu w planie (wartość z `nexus-billing`) | przydział Free |
| Moduł `events` `control-plane` nie publikuje zdarzeń dla `AddressBook` i `ContactCard` (decyzja „Nadawcą zmian `contacts.*` jest proces `worker`”, `docs/architecture/mail.md`, decyzja „Zdarzenia ze Stalwarta bez osobnego procesu mostu”) | jeden nadawca `contacts.*` |
| `trustContacts: true` pozostaje (`stalwart-plan/src/plan.ts`) | spójność z dzisiejszym planem; scalanie i import wpływają na filtr spamu — opis w pomocy (`docs/adr/0015-support-and-operations.md`) |

## 9. Tabela przejścia kodu

| Źródło | Miejsce docelowe | Działanie |
|---|---|---|
| `nexus-mail/packages/jmap-client/src/contacts.ts` | zostaje w `@nexus/jmap-client` (właściciel `mail`) | rozszerzenia przez PR do `mail`: `AddressBook/set`, `ContactCard/changes`, `ContactCard/parse`, pola `addresses`, `media`, `members`, `kind`; `search` zostaje dla trybu offline |
| `nexus-mail/apps/web/src/components/contacts-panel.tsx` (+ test) | `nexus-contacts/apps/web` | punkt wyjścia widoku listy |
| `nexus-mail/apps/web/src/components/mail-app.tsx` `suggestAddresses` | zastąpione `suggest-client` — `GET /api/contacts/v1/suggestions` w webmailu (zmienia `docs/architecture/mail.md`, decyzja „Podpowiedzi adresów w webmailu przechodzą na `suggest-client` i `GET /api/contacts/v1/suggestions`”, krok „Webmail w powłoce Nexus Home”) | wydzielić |
| `nexus-mail/tests/e2e/contacts.spec.ts` | test panelu — `nexus-contacts/tests/e2e`; test podpowiedzi adresata zostaje w `nexus-mail` (sprawdza integrację) | rozdzielić |

Do zbudowania od nowa: `apps/api`, `apps/worker`, `packages/contacts-domain`, `packages/migration`, grupy, import i eksport vCard/CSV, wykrywanie i scalanie duplikatów, indeks podpowiedzi zasilany kontaktami i trasą `POST /suggestions/usage`, edycja pełnej karty (adresy, daty, zdjęcie z kontrolą przestrzeni), testy zgodności CardDAV, deklaracja `extensions/premium.json`, konsument usuwania konta, część eksportu `.vcf`. BFF i tryb offline — biblioteki `@nexus/bff`, `@nexus/sync` (kroki „Publikacja @nexus/bff”, „Uogólnienie packages/sync do JmapTypeBackend<T>”), nie kod `nexus-contacts`.

Do wygaszenia: panel „Kontakty” w webmailu (zastąpiony odnośnikiem do Nexus Contacts i okienkiem „Dodaj do kontaktów” w czytniku). W Nexus AI nie ma kodu kontaktów do wygaszenia.

## 10. Punkty rozszerzeń Premium (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”)

Mechanizm jak w `docs/architecture/calendar.md`, rozdział „Punkty rozszerzeń Premium” (komponent `ExtensionSlot` z `@nexus/design-shell`, lejek `POST /api/contacts/v1/premium-extension-events` — `contacts.premium_extension.viewed` / `.activated`, przejście do `{home}/premium?from=<extension_id>`); źródłem prawdy jest `extensions/premium.json` w korzeniu `nexus-contacts`. `data` nie zawiera adresów ani tekstu swobodnego — adresy karty usługa Premium pobiera z API Contacts tokenem z wymiany.

| `id` | `place` (`view`, `placement`, `anchor`, `route`) | `trigger` | `action` | `data` | `required_scopes` | `free_behavior` | Uwagi |
|---|---|---|---|---|---|---|---|
| `contacts.contact.enrich` | `contact_card`, `toolbar`, `header.actions`, `/contacts/:contact_id` | `premium-contacts-contact-enrich` | `enrich` | `contact_id` (`jmap-id`, wymagane) | `nexus.agent`, `nexus.contacts.write`, `nexus.mail.read` | `teaser` | agent proponuje pola (organizacja, stanowisko, telefon) z podpisów wiadomości użytkownika przez API Mail w granicach zgód z rozstrzygnięcia „Pamięć agenta między aplikacjami (Nexus Memory)”; zapis do karty dopiero po akceptacji pól (`PATCH /contacts/{id}`) |
| `contacts.duplicates.resolve_assist` | `duplicates`, `toolbar`, `toolbar.end`, `/contacts/duplicates` | `premium-contacts-duplicates-resolve-assist` | `resolve_assist` | `candidate_group_id` (`uuid`, wymagane) | `nexus.agent`, `nexus.contacts.write` | `hidden` | `candidate_group_id` = wiersz `duplicate_candidates` |
| `contacts.group.suggest` | `groups`, `toolbar`, `toolbar.end`, `/contacts/groups` | `premium-contacts-group-suggest` | `suggest` | `address_book_id` (`jmap-id`) | `nexus.agent`, `nexus.contacts.write` | `hidden` | agent czyta karty przez API |
| `contacts.contact.relationship_brief` | `contact_card`, `side_panel`, `sidebar.end`, `/contacts/:contact_id` | `premium-contacts-contact-relationship-brief` | `relationship_brief` | `contact_id` (`jmap-id`, wymagane) | `nexus.agent`, `nexus.contacts.read`, `nexus.mail.read`, `nexus.calendar.read` | `teaser` | adresy karty agent pobiera z API Contacts, korespondencję i wydarzenia z API Mail i Calendar |

Wspólne pola: `place.surface = "web"`, `user_input: false`, `premium_provider: "agent"`, `status: "planned"`, `title_key` = `premium.<id>`. Wygenerowany test warstwy 4 obejmuje 3 trasy (4 punkty).

Fragment deklaracji:

```json
{
  "schema_version": 1,
  "app": "contacts",
  "extensions": [
    {
      "id": "contacts.contact.enrich",
      "app": "contacts",
      "place": {
        "surface": "web",
        "view": "contact_card",
        "anchor": "header.actions",
        "placement": "toolbar",
        "route": "/contacts/:contact_id",
        "trigger": "premium-contacts-contact-enrich"
      },
      "action": "enrich",
      "title_key": "premium.contacts.contact.enrich",
      "data": [
        {
          "name": "contact_id",
          "type": "jmap-id",
          "required": true
        }
      ],
      "user_input": false,
      "required_scopes": [
        "nexus.agent",
        "nexus.contacts.write",
        "nexus.mail.read"
      ],
      "free_behavior": "teaser",
      "funnel": {
        "viewed": "contacts.premium_extension.viewed",
        "activated": "contacts.premium_extension.activated"
      },
      "premium_provider": "agent",
      "status": "planned"
    }
  ]
}
```

## 11. Bezpieczeństwo i limity Free

| Obszar | Rozwiązanie |
|---|---|
| Uwierzytelnienie i izolacja | jak `docs/architecture/calendar.md`, rozdział „Bezpieczeństwo i limity Free” (klucz `svc-contacts-api` wyłącznie na koncie wyznaczonym z `sub`, kontrola `myRights`); `GET /suggestions` przyjmuje `nexus.contacts.read` (decyzja „Zakres podpowiedzi”); odpowiedź podpowiedzi celowo wąska: bez pełnych kart |
| Wyliczanie kontaktów | `/suggestions` wymaga `q`, zwraca ≤ 20 pozycji, limit 30 żądań/s na użytkownika (pisanie w polu adresata), odpowiedź bez telefonów i notatek |
| Przekroczenie przestrzeni (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Zachowanie aplikacji przy przekroczeniu”) | zapis kart, grup, import vCard bez zdjęć działa przy każdym stanie licznika; zdjęcie kontaktu (`PUT /contacts/{id}/photo` i zdjęcia `PHOTO` w imporcie `.vcf`) — odmowa `429 limit-planu`, gdy `used + rozmiar > limit` metryki `storage.bytes` (`GET /api/billing/v1/entitlements/{sub}` przez `@nexus/entitlements`, pamięć 60 s unieważniana przez `billing.entitlements.changed`); import przy przekroczeniu przyjmuje karty bez zdjęć i raportuje w `GET /imports/{id}` liczbę pominiętych zdjęć (`photos_skipped_quota`); niedostępność `nexus-billing` — zdjęcie przyjęte; usuwanie zawsze dozwolone |
| Import | limity konfiguracji `CONTACTS_IMPORT_MAX_BYTES`, `CONTACTS_IMPORT_MAX_CARDS` (propozycja 10 MiB, 10 000); zdjęcia z URL w vCard (`PHOTO;VALUE=uri`) pomijane — bez pobierania zasobów zewnętrznych (SSRF); CSV: ochrona przed wstrzyknięciem formuł w eksporcie CSV (prefiks `'` dla `=`, `+`, `-`, `@`) |
| Scalanie | jedno żądanie JMAP (`update` + `destroy`), wynik zapisany w dzienniku `contacts.contact.merged`; brak cofnięcia w v1 — okno potwierdzenia z podglądem karty wynikowej |
| Dane w zdarzeniach | bez imion, adresów i telefonów |
| PostgreSQL | `address_suggestions` zawiera adresy i imiona (dane osobowe, w tym adresy korespondentów zgłoszone przez `POST /suggestions/usage`) — szyfrowanie dysku platformy, usuwanie przez konsumenta usuwania konta (rozdział „Cykl życia konta: usuwanie i eksport”), retencja `recent` 365 dni od ostatniego użycia; adresy nie są zapisywane w dziennikach |
| Limity Free | bez limitów liczbowych w kodzie; zajętość wlicza się do przydziału konta Stalwarta (składowa `mail` licznika); wartości z `nexus-billing` |

## 12. Dane do runbooka

| Pozycja | Wartość |
|---|---|
| Jednostki systemd (konwencja `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Konwencje (wiążące dla 26 składników)”) | `contacts-web`, `contacts-api` (dwa nasłuchy), `contacts-worker` (jedna instancja, dzierżawa w Valkey `contacts:worker:lease`), `contacts-migracje` (`oneshot`), `danaco-nexus-contacts.target`; przedsionki `…-test`, `…-przedsionek` |
| Konta i baza | konto `nexus-contacts` (`-test`, `-przedsionek`); baza `nexus_contacts` / rola `nexus_contacts_app` (przedsionki `_test`, `_przedsionek`); użytkownik Valkey `nexus_contacts` z prawem `XADD nexus:events:contacts` |
| Porty (`127.0.0.1`, n = 12; tabela miejsc `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Tabela docelowa: 26 składników”) | według tabeli w rozdziale „Porty składnika”: `+0` 9320 (przedsionki 9325, 9327) — web i BFF, `/health/*`; `+1` 9321 (9326, 9328) — `api`, port wewnętrzny `/api/contacts/v1/internal/*`, `/metrics`; `+2` 9322 — `api` publiczne `/api/contacts/v1/*`, `/health/*`; `+3` 9323 — `worker`: `/health/*`, `/metrics`; `+2` i `+3` przedsionków z puli 9460–9499; nasłuch wyłącznie `127.0.0.1` |
| Magazyny | Stalwart (prawda), PostgreSQL — baza `nexus_contacts` (rozszerzenie `pg_trgm`), Valkey środowiska, instancja szyny `danaco-nexus-valkey-events` |
| Zimny start | PostgreSQL, Valkey, Valkey szyny, Stalwart, JWKS `nexus-identity` — `danaco-nexus-contacts-migracje` — `api` — `worker` (przekaźnik outboksu, nadrabia `ContactCard/changes`) — `web` |
| Skutki awarii | `worker` zatrzymany — podpowiedzi z opóźnieniem (stary indeks), CRUD działa, zdarzenia czekają w `event_outbox`; PostgreSQL niedostępny — `POST /suggestions/usage` 503 (wysyłka poczty działa, zgłoszenie pominięte), a — `/suggestions` przełącza się na `ContactCard/query` z ograniczeniem do 200 kart (tryb awaryjny, metryka `contacts_suggest_fallback_total`); wysyłka poczty nie zależy od Contacts |
| Odtworzenie | `worker --rebuild` (pełny skan `ContactCard/query` kont, odbudowa `address_suggestions` ze źródłem `contact`; `recent` z kopii platformy według automatyzacji zatwierdzonej przez właściciela) |
| Zależności zewnętrzne | brak |
| Kontrole | `GET /health/live`, `GET /health/ready?rodzaj=lekka\|ciezka` (kontrakt `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Kontrakt gotowości i kontrole `doctor`”, rozstrzygnięcie „Kontrola stanu i metryki”) na porcie usługi każdego procesu (`web` 9320, `api` 9322, `worker` 9323; Caddy nie wystawia `/health/*`), odpytywane przez `nexus-doctor`; próby dymne `nexus-release.toml`: logowanie, `GET /api/contacts/v1/suggestions?q=a` = 200, `PROPFIND /.well-known/carddav` = 301/207; metryki `contacts_suggest_latency_seconds` (p95 < 50 ms), `contacts_worker_lag_seconds`, `nexus_events_lag_seconds{group}` |

## 13. Cykl życia konta: usuwanie i eksport (rozstrzygnięcia „Usunięcie konta” i „Eksport danych”)

| Element | Zachowanie `nexus-contacts` |
|---|---|
| Usunięcie — wyzwalacz | zdarzenie `identity.account.deleted` (`subject` = `sub`, `data.deletion_id`) na `nexus:events:identity`, grupa `contacts.events`; koordynator `nexus-identity` (`docs/architecture/identity.md`, krok „Procedura usunięcia konta”) blokuje konto przed publikacją (rozstrzygnięcie wiążące „Usunięcie konta”) |
| Usunięcie — zakres | z `nexus_contacts` wiersze `address_suggestions` (w tym `recent` — dane osobowe korespondentów), `duplicate_candidates`, `duplicate_dismissals`, `imports`, `search_changes`, `jmap_sync_state`, niewysłane wpisy `event_outbox`; sesje BFF `contacts:*`; karty w Stalwarcie znikają z kontem Stalwarta (odbiorca `nexus-mail`, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Co usuwa każdy odbiorca”) |
| Usunięcie — potwierdzenie | po zakończeniu `POST /api/identity/v1/internal/deletions/{sub}/receipts/contacts` (token `nexus-contacts-service`, zakres `nexus.identity.internal`) z `result=deleted` (także dla konta nieznanego), najpóźniej 15 min od zdarzenia; powtórzone zdarzenie z tym samym `deletion_id` — bez drugiego skutku; baza niedostępna — brak `XACK`, zdarzenie wraca do grupy; po usunięciu token tego `sub` — 401 `konto-nieaktywne` |
| Eksport | po `identity.account.export_requested` (grupa `contacts.events`): `address-books/<nazwa książki>.vcf` — vCard 4.0 (RFC 6350) per książka, grupy jako karty `KIND:group` z `MEMBER`, zdjęcia osadzone (`PHOTO:data:`); `manifest.json` z sumami; konto bez kart — część pusta (ZIP z `README.txt`); przesłanie `PUT /api/identity/v1/internal/exports/{id}/parts/contacts` z `Repr-Digest: sha-256=:<base64>:` — 201 (powtórzenie z tym samym skrótem — 200); `.vcf` walidowany przez `vobject` (zestaw z kroku „Eksport”) |
| Dostęp | odczyt kont kluczem usługowym `svc-contacts-indexer` (`docs/architecture/calendar.md`, decyzja „Dostęp procesów w tle”) |

---

## Załącznik 1. Kontrakt wspólny — wiersze dotyczące Nexus Contacts (`docs/adr/0004-shared-data-and-sync.md` i kontrakt aplikacji Free)

**Magazyn prawdy (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Decyzje w skrócie”)**

| Aplikacja (repozytorium) | Byty | Magazyn prawdy | Protokół dostępu klientów | Magazyn pomocniczy (PostgreSQL 5436, baza aplikacji) | Fakty z kodu |
|---|---|---|---|---|---|
| Nexus Contacts (`nexus-contacts`) | karty, książki adresowe, grupy | Stalwart RocksDB | JMAP Contacts (RFC 9610); CardDAV | `jmap_sync_state`, `address_suggestions`, `duplicate_candidates`, `duplicate_dismissals`, `imports`, `search_changes`, `event_outbox`, `processed_events` | `contacts.ts`, rozdział „Model danych” |

**Klienci offline i konflikty (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Reguły offline i konfliktów”)**

| Typ danych | Zapis offline | Wykrycie konfliktu | Rozstrzygnięcie | Ziarnistość scalania |
|---|---|---|---|---|
| kontakty | tak | `ifInState` / `If-Match` | łatka JMAP na `ContactCard`; konflikt tej samej właściwości — późniejszy zapis serwera; scalanie duplikatów tylko na polecenie użytkownika (`contacts.contact.merged`) | właściwość |

**Rejestr typów zdarzeń (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”)** — typy nadawcy `nexus-contacts`, ładunki i konsumenci: tabela w rozdziale „Zdarzenia” (jedno źródło).

**Zachowanie przy przekroczeniu przestrzeni (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Zachowanie aplikacji przy przekroczeniu”)**

| Aplikacja | `warning` | `exceeded` | Kod i komunikat | Skąd aplikacja zna stan |
|---|---|---|---|---|
| Nexus Contacts | — | zapis działa; zdjęcie kontaktu — odmowa | 429 `limit-planu` dla zdjęcia | migawka `GET /api/billing/v1/entitlements/{sub}` przed zapisem zdjęcia |

**Usuwanie konta — zakres danych (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Co usuwa każdy odbiorca”)**

| Dzisiejszy krok w `usun_dane_konta` | Odbiorca (`deletion_consumers`) | Co usuwa w Nexus 2.0 |
|---|---|---|
| — (nowa aplikacja) | `contacts` | `jmap_sync_state`, `address_suggestions`, `duplicate_*`, `imports`, `search_changes` (rozdział „Cykl życia konta: usuwanie i eksport”); karty znikają z kontem Stalwarta (odbiorca `mail`) |

**Wpływ `docs/adr/0004-shared-data-and-sync.md` na aplikację (rozdział „Wpływ na aplikacje i usługi”)**

| Aplikacja | Magazyn prawdy | Publikuje | Konsumuje (grupa `contacts.events`) | Licznik przestrzeni | Offline | Usuwanie / eksport | Kroki w planie aplikacji |
|---|---|---|---|---|---|---|---|
| Contacts | Stalwart | `contacts.*` (`nexus-contacts/worker`, `nexus-contacts/api`) | `identity.account.deleted`, `identity.account.export_requested`, `billing.entitlements.changed` | w składowej `mail`; kontrola przed zapisem zdjęcia | `@nexus/sync` | konsument `identity.account.deleted`; `.vcf` | kroki „Zdarzenia contacts.*”, „Cykl życia konta” |

**Wpływ kontraktu aplikacji Free (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Kontrakt aplikacji Free”)**

| Aplikacja | Backend | Punkty rozszerzeń | Szyna: publikacja / konsumpcja | Licznik przestrzeni | Cykl życia konta | Kontrole jakości | Krok w planie aplikacji |
|---|---|---|---|---|---|---|---|
| Contacts | NestJS — TypeScript | 4 | tak / tak | kontrola przed zapisem zdjęcia, 429 | konsument `identity.account.deleted` + `.vcf` | wszystkie | krok „Punkty rozszerzeń Premium” |

## Załącznik 2. Runbook Nexus Contacts — elementy swoiste (rozstrzygnięcie „Wsparcie i eksploatacja”, `docs/adr/0015-support-and-operations.md`)

Sekcje „Cofnięcie wydania” i „Odtworzenie z kopii” mają treść wspólnego wzoru runbooka z rozstrzygnięcia „Wsparcie i eksploatacja” (kopie wyłącznie w ramach automatyzacji zatwierdzonej przez właściciela).

| Sekcja | Treść |
|---|---|
| Usługi | `contacts-web`, `contacts-api` (dwa nasłuchy), `contacts-worker` (jedna instancja z dzierżawą: `address_suggestions`, duplikaty, publikacja `contacts.*`), `contacts-migracje`, `danaco-nexus-contacts.target` |
| Porty | według tabeli w rozdziale „Porty składnika”: `+0` 9320 (przedsionki 9325, 9327) — web i BFF, `/health/*`; `+1` 9321 (9326, 9328) — `api`, port wewnętrzny `/api/contacts/v1/internal/*`, `/metrics`; `+2` 9322 — `api` publiczne `/api/contacts/v1/*`, `/health/*`; `+3` 9323 — `worker`: `/health/*`, `/metrics`; `+2` i `+3` przedsionków z puli 9460–9499; nasłuch wyłącznie `127.0.0.1` |
| Magazyny | prawda: Stalwart (`AddressBook`, `ContactCard`); pomocnicze: `nexus_contacts` (z `pg_trgm`) |
| Zimny start | PostgreSQL, Valkey, Valkey szyny, Stalwart, JWKS — `-migracje` — `-api` — `-worker` (nadrabia `ContactCard/changes`) — `-web` |
| Rotacja sekretów | sekret klienta `nexus-contacts-web` (BFF), `nexus-contacts-service`; klucze kont usługowych Stalwarta `svc-contacts-indexer` i `svc-contacts-api` |
| Odtworzenie | `worker --rebuild` (źródło `contact`); źródło `recent` nieodtwarzalne bez kopii |
| Swoiste awarie | podpowiedzi wolne (`contacts_suggest_latency_seconds` p95 > 50 ms); PostgreSQL niedostępny — tryb awaryjny `ContactCard/query` (200 kart, `contacts_suggest_fallback_total`), `POST /suggestions/usage` — 503 (wysyłka poczty nie zależy od Contacts) |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
