# Architektura — Nexus Contacts (`contacts`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `solutions/10-r10.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy okien O1–O3, kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `architektura-contacts.md` (para: `plan-wykonawczy-contacts.md`) |
| Składnik | `contacts` — Nexus Contacts, aplikacja usługowa Free (bez AI) |
| Repozytorium | `nexus-contacts/kod` (repozytorium wewnętrzne aplikacji `nexus-contacts`; w `DanacoGroup/danaco-nexus-2.0` jako `nexus-contacts/` przez git subtree) |
| Pozycja w tabeli składników | `n = 12` (`architektura-nexus.md` rozdz. 0.3); wartości — rozdz. 0 |
| Warstwa | aplikacje Free (warstwa 2): Mail, One, Cloud, Photos, Calendar, Contacts, Password, Wallet, Chat, Search |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `architektura-nexus.md` (rozdz. 0.4 i zał. A): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, protokół usunięcia konta i eksportu, prefiksy tras, katalog błędów RFC 9457, odbiorców i zakresy tokenów, kontrolę stanu i metryki, konwencję środowisk, wersje narzędzi (Python 3.12), punkty rozszerzeń Premium (zał. A.8) i regułę „Free bez AI” (łączniki narzędzi agenta `contacts_*` są w `nexus-agent`). Transport zdarzeń, licznik przestrzeni i kontrakt aplikacji Free opisuje `solutions/04-r04.md`. Kontraktów nie powtarza się tutaj; tabela podaje wartości tego składnika.

| Element | Wartość dla `contacts` |
|---|---|
| Identyfikator kodu, pozycja `n` | `contacts`, 12 |
| Repozytorium | `nexus-contacts/kod` |
| Porty | produkcja 9320 (HTTP) / 9321 (wewnętrzny); przedsionek składnika 9325 / 9326; przedsionek ekosystemu 9327 / 9328; procesy dodatkowe — rozdz. 0.1 |
| Konta, bazy, Valkey | `nexus-contacts`, `nexus-contacts-test`, `nexus-contacts-przedsionek`; bazy `nexus_contacts`, `nexus_contacts_test`, `nexus_contacts_przedsionek`; role `nexus_contacts_app`, `nexus_contacts_migrator`; klucze Valkey `contacts:*` |
| Hosty (wariant poddomen) | `contacts.danaco-nexus.pl`, `contacts.test.danaco-nexus.pl`, `contacts.przedsionek.danaco-nexus.pl` |
| Tokeny | `aud` = `nexus-contacts`; zakres aplikacji `nexus.contacts` (= `nexus.contacts.read` + `nexus.contacts.write`, zał. A.3); zakres wewnętrzny `nexus.contacts.internal` z listą `x-nexus-clients`; klienci `nexus-contacts-web` (BFF), `nexus-contacts-service` |
| Zdarzenia | wydawca `contacts.*` (strumień `nexus:events:contacts`); grupa odbiorcza `contacts.events`; lejek `contacts.premium_extension.viewed` / `.activated` (`POST /api/contacts/v1/premium-extension-events`) |

Architektura i plan są parą (`plan-wykonawczy-contacts.md`); numeracja rozdziałów pochodzi z opracowania źródłowego. Kroki planu mają identyfikatory `contacts.01` …; kroki innych planów zapisuje się `<składnik>.<numer>`, kroki rozwiązań przekrojowych — `r04.R01`, `r04.K01`, `r07.01` … (`architektura-nexus.md` rozdz. 0.5).

### 0.1 Porty składnika

| Przesunięcie | Produkcja | Przedsionek składnika (`-przedsionek`) | Przedsionek ekosystemu (`-test`) | Proces i rola |
|---|---|---|---|---|
| `+0` | 9320 | 9325 | 9327 | aplikacja webowa, `/health/*` |
| `+1` | 9321 | 9326 | 9328 | `api` — port wewnętrzny: `/api/contacts/v1/internal/*`, `/metrics` |
| `+2` | 9322 | z puli 9460–9499 | z puli 9460–9499 | `api` — API publiczne `/api/contacts/v1/*`, `/health/*` |
| `+3` | 9323 | z puli 9460–9499 | z puli 9460–9499 | `worker` — port wewnętrzny: `/health/*`, `/metrics` |

Przesunięcia `+0` i `+1` mają w przedsionkach stałe porty `+5`/`+6` (składnik) i `+7`/`+8` (ekosystem); procesy dodatkowe przedsionków dostają porty z puli 9460–9499 przydzielane w rejestrze składników `nexus-platform/uslugi/skladniki.json` (rozstrzygnięcie 11).

### 0.2 Uzgodnienia z innymi dokumentami

| Sprawa | Ustalenie obowiązujące |
|---|---|
| Usunięcie konta | konsument `identity.account.deleted` w grupie `contacts.events` i potwierdzenie `receipts` (rozstrzygnięcie nr 4) |
| Publikacja zdarzeń `contacts.*` | bez zmian: nadawcą `contacts.*` jest `nexus-contacts`; Mail nie publikuje typów `contacts.*` |
| Przekroczenie przestrzeni (obraz w notatce, zdjęcie kontaktu) | API REST: 429 `limit-planu` (rozstrzygnięcie nr 8) |
| Porty | `+0` web, `+1` wewnętrzny API z `/metrics`, `+2` API publiczne, `+3` worker (tabela 0.1) |
| Dostęp do Stalwarta | BFF: token użytkownika z odbiorcą `nexus-mail` (`resource`, RFC 8707); usługa API: klucz `svc-contacts-api` na koncie wyznaczonym z `sub` (K4); procesy w tle: klucz tylko do odczytu `svc-contacts-indexer` — `architektura-mail.md` rozdz. 4.2 |
| „Ostatnio używane” | `POST /api/contacts/v1/suggestions/usage` wywoływane przez BFF webmaila po wysyłce (`architektura-mail.md` D13, K5); zdarzenie `mail.message.sent` nie powstaje |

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
| Klient kontaktów | `nexus-mail/nexus-mail/packages/jmap-client/src/contacts.ts` (106), klasa `ContactsApi`, funkcja `contactName` | `addressBooks`, `search(text, limit, scan)` (pobiera do 1000 kart i filtruje po stronie klienta — filtr `text` Stalwarta dopasowuje całe słowa i nie sortuje po nazwie, `PROGRESS.md` F8), `save`, `remove`; typ `ContactCard` (RFC 9553: `name`, `emails`, `phones`, `organizations`, `notes`, `updated`); 3 testy |
| Uprawnienia sesji | `docs/plan-f8.md` „Weryfikacja przed kodem” | Stalwart ogłasza `urn:ietf:params:jmap:contacts` i `contacts:parse` (rozbiór vCard po stronie serwera) |
| Panel „Kontakty” | `nexus-mail/nexus-mail/apps/web/src/components/contacts-panel.tsx` (149) + test | wyszukiwanie, dodawanie, usuwanie; bez importu, eksportu, grup i duplikatów |
| Podpowiedzi adresów | `nexus-mail/nexus-mail/apps/web/src/components/mail-app.tsx` funkcja `suggestAddresses` (wiersze 86–97), przekazywana do redaktora jako `suggest` | `ContactsApi.search(text, 10)` → „Imię <adres>” |
| Push | `mail-app.tsx` `COLLABORATION_TYPES` (`ContactCard`, `AddressBook`) | |
| E2E | `nexus-mail/nexus-mail/tests/e2e/contacts.spec.ts` (2 testy: podpowiedź adresata, panel) | |
| CardDAV | `nexus-mail/docs/api.md` (Stalwart: CardDAV), `nexus-mail-server/packages/dns-zone/src/records.ts` (SRV `_carddavs._tcp`) | brak testów CardDAV w repozytoriach Nexus Mail (przeszukane `nexus-mail-server`, `nexus-mail/tests`) |
| Zaufanie filtra spamu | `nexus-mail-server/packages/stalwart-plan/src/plan.ts` `trustContacts: true` | kontakty obniżają ocenę spamu nadawcy — zmiana kontaktów wpływa na pocztę |
| Nexus AI | przeszukane `backend/nexus`, `frontend/src` | brak modułu kontaktów i CardDAV |
| Produkcja | `nexus-ai/deploy/poczta` | Stalwart produkcyjny bez publikacji JMAP/CardDAV (tylko `127.0.0.1:8080`) — kontakty produkcyjne mogą istnieć tylko z dodawania przez Stalwart (np. automatyczne); sprawdzenie w inwentarzu (migracja z Nexusa 1.0 – poza planem 2.0) (2 karty vCard w Nextcloud) |

## 3. Rozstrzygnięcia projektowe

| Nr | Decyzja | Uzasadnienie | Odrzucone warianty |
|---|---|---|---|
| K1 | Kontakty i grupy wyłącznie w Stalwarcie (JMAP Contacts, RFC 9610; JSContact, RFC 9553) | jeden magazyn, CardDAV i `trustContacts` działają na tych samych danych | baza kontaktów w PostgreSQL — dublowanie i utrata CardDAV |
| K2 | Podpowiedzi adresów z indeksu pomocniczego w PostgreSQL (`address_suggestions`), zasilanego zmianami `ContactCard/changes` i zgłoszeniami użycia adresów (`POST /suggestions/usage`, K5) | dziś każde wpisanie znaku pobiera do 1000 kart (`ContactsApi.search`); indeks daje odpowiedź < 50 ms i wspólne API dla Mail, Calendar i Chat | wyszukiwanie przez `ContactCard/query` — filtr Stalwarta dopasowuje tylko całe słowa |
| K3 | Grupy = karty `kind: group` z `members` (identyfikatory `uid` kart) | standard JSContact, zgodność z CardDAV (vCard 4 `KIND:group`; Apple używa `X-ADDRESSBOOKSERVER-KIND` — zgodność do sprawdzenia w kroku `contacts.07`) | kategorie (`keywords`) — brak zgodności z grupami Apple |
| K4 | Usługa API w TypeScript (NestJS 11), aplikacja webowa Next.js 16 + React 19 z BFF na bibliotece `@nexus/bff` (`mail.16`, klient `nexus-contacts-web`, prefiks sesji `contacts:`, trasy `/api/contacts/v1/auth/*`, `/api/contacts/v1/jmap/*`, token odbiorcy `nexus-mail` przez `resource`) i trybem offline na `@nexus/sync` (`mail.17`, `JmapTypeBackend<ContactCard>`); usługa API sięga do Stalwarta kluczem `svc-contacts-api` (zapis wyłącznie `AddressBook`, `ContactCard`, `Blob`) na koncie wyznaczonym z `sub` tokenu (`GET /api/mail/v1/internal/stalwart-accounts/{sub}`), z kontrolą `myRights` udostępnionych książek | jak calendar (C3, C4, C5); `architektura-mail.md` D18, rozdz. 4.2 | własna kopia BFF — odrzucona w `architektura-mail.md` D18; wymiana tokenu RFC 8693 — zarezerwowana dla usług Premium |
| K5 | „Ostatnio używane” zasila trasa `POST /api/contacts/v1/suggestions/usage` `{addresses: [{address, display_name}] (≤ 100), context}` wywoływana przez BFF webmaila po udanym `EmailSubmission/set` tokenem użytkownika (odbiorca `nexus-contacts`, zakres `nexus.contacts.read`; `architektura-mail.md` D13); moduł API aktualizuje `address_suggestions` (źródło `recent`, `use_count`, `last_used_at`); błąd lub 503 nie wpływa na wysyłkę | adresy korespondentów nie trafiają na szynę (`solutions/04-r04.md` rozdz. 5.4); wywołanie synchroniczne nie wymaga dostępu konta usługowego do poczty; jedno API dla Mail i Calendar | zdarzenie `mail.message.sent` + trasa `sent-recipients` — odrzucone: typ nie powstaje (`solutions/04-r04.md` rozdz. 5.10), osobny zakres i klient tylko dla jednej funkcji; odczyt „Wysłanych” kluczem usługowym — rozszerza uprawnienia na treść poczty. Ograniczenie: wiadomości wysłane z klientów IMAP/SMTP nie zasilają „ostatnio używanych” |
| K6 | Nadawcą zmian `contacts.*` jest proces `worker` repozytorium `nexus-contacts` (moduł `contacts-events`: `ContactCard/changes`, `AddressBook/changes` przez `changes-feed`; dostęp kluczem `svc-contacts-indexer`); zdarzenia własnych operacji API (`contacts.contact.merged`, `contacts.import.completed`, lejek) publikuje proces `api` przez ten sam `event_outbox` — jak `architektura-calendar.md` C9 | rejestr `solutions/04-r04.md` rozdz. 5.10 (`nexus-contacts/worker`); jedno źródło bez duplikatów | moduł `events` `control-plane` (`architektura-mail.md` D11 — publikuje wyłącznie `mail.*`) |
| K7 | Zakres podpowiedzi: `GET /suggestions` przyjmuje **`nexus.contacts.read`** ; token z odbiorcą `nexus-contacts` uzyskują klienci `nexus-mail-web`, `nexus-calendar-web`, `nexus-chat-web` parametrem `resource` (RFC 8707; `architektura-tozsamosc.md` A.4.5) | konwencja zakresów `nexus.<id>` / `nexus.<id>.read` (rozstrzygnięcie 9); `architektura-chat.md` już wywołuje `/suggestions` z `nexus.contacts.read`; ograniczenie ujawnianych danych zapewnia kształt odpowiedzi (bez telefonów, notatek i pełnych kart), limit `q` i limit żądań, nie osobny zakres | osobny zakres podpowiedzi — trzeci rodzaj zakresu bez potrzeby; `nexus.chat.read` jako zakres wywołania Contacts (`architektura-chat.md` tabela API) — zakres innego serwera zasobów |
| K8 | Domyślna książka adresowa zakładana leniwie przy pierwszym żądaniu (jak `architektura-calendar.md` C10); konto Stalwarta zakłada `nexus-mail` po `identity.account.created` bez adresu (`architektura-mail.md` D21) | jak C10 | konsumpcja `mail.mailbox.created` (`architektura-mail.md` D14) — nie powstaje u użytkownika bez adresu; `mail.account.provisioned` — typ odrzucony w `architektura-mail.md` D14 |

## 4. Repozytorium `nexus-contacts` i moduły

```
nexus-contacts/
├── apps/
│   ├── web/                    Next.js 16, React 19: lista, karta, edycja, grupy, import/eksport, duplikaty; BFF (/api/contacts/v1/auth/*, /api/contacts/v1/jmap/*); powłoka Nexus Home
│   ├── api/                    NestJS 11: REST /api/contacts/v1/ (port publiczny, w tym POST /suggestions/usage) i trasy usługowe (port wewnętrzny), OpenAPI 3.1, klucz svc-contacts-api (K4)
│   └── worker/                 proces w tle, jedna instancja z dzierżawą w Valkey; moduły:
│                                 contacts-events    — ContactCard/changes, AddressBook/changes (changes-feed, push JMAP, klucz svc-contacts-indexer), publikacja contacts.* (K6), aktualizacja address_suggestions, kandydaci duplikatów
│                                 account-lifecycle  — grupa contacts.events: identity.account.export_requested (część eksportu .vcf), identity.account.deleted (usunięcie danych pomocniczych i potwierdzenie receipts)
│                                 outbox-relay       — przekaźnik event_outbox → nexus:events:contacts
├── packages/
│   ├── contacts-domain/        normalizacja adresów i telefonów (E.164), reguły duplikatów, scalanie kart, odwzorowanie CSV Google/Outlook → JSContact
│   ├── contacts-api-contract/  OpenAPI i typy TS klienta (dla nexus-mail, nexus-calendar, nexus-chat)
│   ├── suggest-client/         lekki klient podpowiedzi z pamięcią podręczną i anulowaniem żądań (dla pól adresatów w Mail, Calendar, Chat)
│   └── migration/              CLI nexus-contacts-migrate: contacts-from-nextcloud (CardDAV Nextcloud → Stalwart), tryb --sprawdz; wywoływane przez skrypt kalendarze-kontakty (migracja.09)
├── extensions/premium.json       deklaracja punktów rozszerzeń (format architektura-nexus.md zał. A.8); w artefakcie meta/premium-extensions.json
├── contracts/                  zdarzenia/*.schema.json, oczekiwania/*.json
├── migrations/                   migracje PostgreSQL bazy nexus_contacts (expand / contract / data)
├── nexus-release.toml
├── tests/ (contract, e2e, interop)
├── deploy/
└── docs/adr/                   ADR K1–K8
```

Telefony: normalizacja do E.164 biblioteką `libphonenumber-js` — **do potwierdzenia w kroku `contacts.01`** (wersja z rejestru npm; biblioteka nie jest dziś zależnością projektów Nexus).

Zależności pakietowe jak w `nexus-calendar` (`architektura-calendar.md` rozdz. 4): `@nexus/jmap-client` (`mail.07`, `ContactsApi`, `changes-feed`) — `contacts.02`; `@nexus/bff` (`mail.16`) — `contacts.02` (BFF i sesja w testach integracyjnych) i `contacts.06`; `@nexus/sync` (`mail.17`, `JmapTypeBackend<ContactCard>`) — `contacts.06` (tryb offline); `@nexus/events` (`r04.R05`) — `contacts.08`; `@nexus/app-contract` (`r04.K03`–`r04.K07`) — `contacts.01`; `@nexus/design-react`, `@nexus/design-shell` (`design.06`, `design.10`) — `contacts.06`, `contacts.09`; `@nexus/identity-client`, `@nexus/entitlements` (`tozsamosc.07`, `platnosci.U08`) — `contacts.02`. Przy opóźnieniu `mail.16` albo `mail.17` — przypięta wersja przedpremierowa `0.x`, bez kopii kodu.

## 5. Interfejsy

### 5.1 API REST `/api/contacts/v1/`

Trasy powłoki w BFF (zał. A.9, `solutions/08-r08.md` rozdz. 5): `GET /api/contacts/v1/shell/context`, `PATCH /api/contacts/v1/shell/preferences`, `GET /api/contacts/v1/shell/suggest` (podpowiedzi Nexus Search przez `GET /api/search/v1/internal/accounts/{sub}/suggest`), `GET /api/contacts/v1/shell/avatar`, `POST /api/contacts/v1/auth/logout`; pomocniki `nexus-api-contracts` / `@nexus/api-contracts`; klient `nexus-contacts-service` z zakresami `nexus.home.internal` i `nexus.search.internal`; zależność `home.15`, `design.10`.

Konwencje jak w `architektura-calendar.md` rozdz. 5.1 (dwa nasłuchy procesu `api`: publiczny `+2` z `/health/*` i wewnętrzny `+1` z trasami usługowymi i `/metrics`; błędy z katalogu `problemy.json`). Zakresy (K7, rozstrzygnięcie 9): `nexus.contacts.write` (odczyt i zapis), `nexus.contacts.read` (odczyt, w tym podpowiedzi i zgłoszenie użycia dla Mail, Calendar i Chat), wewnętrzny `nexus.contacts.internal` (klient `nexus-search-service`).

| Metoda | Trasa | Opis | Zakres |
|---|---|---|---|
| GET | `/address-books` | książki adresowe (własne i udostępnione) | `nexus.contacts.read` |
| POST / PATCH / DELETE | `/address-books`, `/address-books/{book_id}` | zarządzanie książkami (usunięcie z `confirm=true`) | `nexus.contacts.write` |
| GET | `/contacts` | lista: `cursor`, `limit`, `book_id`, `group_id`, `q` (prefiks imienia, nazwiska, adresu, telefonu — z indeksu), sortowanie `name` | `nexus.contacts.read` |
| GET | `/contacts/{contact_id}` | pełna karta JSContact | `nexus.contacts.read` |
| POST | `/contacts` | nowa karta (`Idempotency-Key`) | `nexus.contacts.write` |
| PATCH | `/contacts/{contact_id}` | częściowa zmiana (JSON Merge Patch → `ContactCard/set` `update`), `If-Match` | `nexus.contacts.write` |
| DELETE | `/contacts/{contact_id}` | usunięcie (usuwa też z `members` grup) | `nexus.contacts.write` |
| GET | `/contacts/{contact_id}/photo` | zdjęcie (blob JMAP) | `nexus.contacts.read` |
| PUT | `/contacts/{contact_id}/photo` | zdjęcie kontaktu (JPEG, PNG, WebP; `CONTACTS_PHOTO_MAX_BYTES`, propozycja 1 MiB; serwer zmniejsza do 512 px i usuwa metadane EXIF); `If-Match` karty; gdy `used + rozmiar > limit` metryki `storage.bytes` (`GET /api/billing/v1/entitlements/{sub}` przez `@nexus/entitlements`) → `429 limit-planu` (`solutions/04-r04.md` rozdz. 6.3, D15: `limit_name`, `limit`, `used`, `requested`, `manage_url`) | `nexus.contacts.write` |
| DELETE | `/contacts/{contact_id}/photo` | usunięcie zdjęcia (zawsze dozwolone) | `nexus.contacts.write` |
| GET | `/groups` | grupy | `nexus.contacts.read` |
| POST / PATCH / DELETE | `/groups`, `/groups/{group_id}` | grupy (`name`, `members`) | `nexus.contacts.write` |
| POST | `/groups/{group_id}/members` / DELETE `/groups/{group_id}/members/{contact_id}` | członkostwo | `nexus.contacts.write` |
| POST | `/imports` | import `.vcf` (vCard 3/4 przez `ContactCard/parse`) albo `.csv` (`format`: `google`, `outlook`); `202` + `import_id`; opcja `on_duplicate`: `skip`, `merge`, `create` | `nexus.contacts.write` |
| GET | `/imports/{import_id}` | stan importu | `nexus.contacts.read` |
| GET | `/exports.vcf` | eksport (`book_id`, `group_id`) do vCard 4.0 (domyślnie) lub 3.0 (`version=3.0` dla starszych klientów) | `nexus.contacts.read` |
| GET | `/duplicates` | grupy kandydatów duplikatów (powód: ten sam e-mail, ten sam telefon, to samo imię i nazwisko + organizacja) | `nexus.contacts.read` |
| POST | `/duplicates/merge` | scalenie: `{target_id, source_ids[], field_choices}` → karta docelowa zaktualizowana, źródła usunięte, członkostwa grup przeniesione — jedno żądanie JMAP | `nexus.contacts.write` |
| POST | `/duplicates/dismiss` | oznaczenie pary jako różne osoby | `nexus.contacts.write` |
| GET | `/suggestions` | podpowiedzi: `q` (≥ 1 znak), `limit` ≤ 20, `context` (`mail`, `calendar`, `chat`); wynik `[{display_name, address, contact_id, source, group_id}]`, `source`: `contact` albo `recent`; grupy zwracane jako jedna pozycja rozwijana do adresów; dla `context=chat` tylko adresy kont Nexus (pole `nexus_account: true`, sprawdzenie przez `Principal/query` z pamięcią 10 min) | `nexus.contacts.read` |
| POST | `/suggestions/usage` | zgłoszenie użytych adresów po wysyłce `{"addresses": [{"address", "display_name"}] (≤ 100), "context": "mail"\|"calendar"}` → aktualizacja `address_suggestions` (źródło `recent`, `use_count`, `last_used_at`); 204; wywołuje BFF webmaila (`architektura-mail.md` D13) | `nexus.contacts.read` |
| POST | `/contacts/from-address` | „Dodaj do kontaktów” z nagłówka wiadomości (`display_name`, `address`); idempotentne po adresie | `nexus.contacts.write` |
| POST | `/premium-extension-events` | zdarzenie lejka `{extension_id, kind: viewed|activated, surface, session_id}` → `contacts.premium_extension.<kind>` (`architektura-nexus.md` zał. A.8); `extension_id` spoza deklaracji → 422 `walidacja` | `nexus.contacts.read` |
| GET | `/sync-info` | adres CardDAV i instrukcja | `nexus.contacts.read` |

Trasy usługowe (port wewnętrzny):

| Metoda | Trasa | Opis | Zakres |
|---|---|---|---|
| GET | `/internal/search-documents?user_id=&since=&cursor=`, `/internal/search-documents/{document_id}?user_id=` | dokumenty indeksu w formacie pakietu `search-contract` (`architektura-search.md`, `search.08`): `contact:<jmap_id>`, `group:<jmap_id>`; 404/410 dla usuniętych | `nexus.contacts.internal` |
| GET | `/health/live`, `/health/ready?rodzaj=lekka\|ciezka` | kontrola zdrowia `architektura-platforma.md` część E 6.3 (rozstrzygnięcie 10): lekka — PostgreSQL, Valkey szyny, JWKS; ciężka — dodatkowo Stalwart, opóźnienie grup `contacts.*`, wiek `event_outbox`, wpisy w strumieniu martwych; `{skladnik: "contacts", wersja, kontrole}`; na porcie usługi każdego procesu | — (Caddy nie wystawia) |

### 5.2 Protokoły standardowe

| Protokół | Kto mówi | Gdzie |
|---|---|---|
| JMAP Contacts (`urn:ietf:params:jmap:contacts`, `contacts:parse`) | aplikacja webowa (BFF), API, proces `worker` | Stalwart |
| JMAP push (SSE przez BFF) | aplikacja webowa | Stalwart (typy `ContactCard`, `AddressBook`) |
| CardDAV (RFC 6352) | Thunderbird, Apple Kontakty, DAVx5 | Stalwart, `/.well-known/carddav` + SRV `_carddavs._tcp` (publikacja: `mail`) |
| vCard 3.0/4.0 (RFC 2426, 6350) | import i eksport | API |

### 5.3 Zdarzenia

Strumień `nexus:events:contacts` (użytkownik ACL Valkey `nexus_contacts`, prawo `XADD` tylko do tego strumienia), publikacja wyłącznie przez `event_outbox` bazy `nexus_contacts` i `outbox-relay` procesu `worker` (K6). Koperta jak w `architektura-calendar.md` rozdz. 5.3 (`source` = `nexus-contacts/worker` albo `nexus-contacts/api`, `subject` = `sub`, `data.object_id` = `<accountId>:<id JMAP>`). W `data` bez imion, nazw, adresów, telefonów i nazw grup (`solutions/04-r04.md` rozdz. 5.4). Wiersze rejestru `nexus-platform/contracts/zdarzenia/registry.json`:

| Typ | Proces logiczny | `data.object_id` | `data` | Konsumenci (grupy) |
|---|---|---|---|---|
| `contacts.contact.created` / `.updated` / `.deleted` | `contacts-events` | `<accountId>:<contactId>` | `address_book_id`, `has_photo` (bool) | `search.indexer` |
| `contacts.contact.merged` | `api` | `<accountId>:<contactId>` (karta docelowa) | `source_ids[]` | `search.indexer` (usunięcie źródeł z indeksu) |
| `contacts.group.created` / `.updated` / `.deleted` | `contacts-events` | `<accountId>:<groupId>` | `address_book_id`, `member_count` | `search.indexer` |
| `contacts.import.completed` | `api` | `import_id` | `accepted`, `merged`, `rejected` | `home.notifier` |
| `contacts.duplicates.detected` | `contacts-events` | — (zdarzenie konta; `subject` = `sub`) | `candidate_groups` (liczba) | `home.notifier` (najwyżej raz na dobę) |
| `contacts.premium_extension.viewed` / `.activated` | `api` | — | `extension_id`, `plan`, `surface`, `session_id`; w `activated` także `target` | `billing.funnel` |

Katalog powiadomień `solutions/07-r07.md` nie ma źródeł Contacts w pierwszym wydaniu; `contacts.import.completed` i `contacts.duplicates.detected` są źródłami drugiego wydania. Do tego czasu stan importu pokazuje aplikacja (`GET /imports/{id}`), a liczbę duplikatów — plakietka w widoku „Duplikaty”.

Konsumowane (idempotencja przez `processed_events`):

| Typ | Strumień | Grupa | Działanie |
|---|---|---|---|
| `identity.account.export_requested` | `nexus:events:identity` | `contacts.events` | protokół eksportu `solutions/04-r04.md` rozdz. 7.3 — rozdz. 13 |
| `identity.account.deleted` | `nexus:events:identity` | `contacts.events` | usunięcie danych pomocniczych i potwierdzenie `receipts` — rozdz. 13 |
| `billing.entitlements.changed` | `nexus:events:billing` | `contacts.events` | unieważnienie pamięci limitów `contacts.entries`, `storage.bytes` |

Nie konsumowane: `billing.usage.threshold_reached` (stan licznika z migawki `nexus-billing`), `mail.mailbox.created` (zakładanie leniwe, K8).

## 6. Model danych

### 6.1 Magazyn prawdy — Stalwart

| Byt | Obiekt JMAP | Klucz | Pola |
|---|---|---|---|
| Książka adresowa | `AddressBook` | `id` | `name`, `isDefault`, `isSubscribed`, `sortOrder`, `shareWith`, `myRights` |
| Kontakt | `ContactCard` (`kind: individual` lub `org`) | `id`, `uid` | `name` (`full`, `components`), `emails`, `phones`, `organizations`, `addresses`, `anniversaries`, `notes`, `media` (zdjęcie), `updated` |
| Grupa | `ContactCard` `kind: group` | `id`, `uid` | `name`, `members` (`uid` → `true`) |

### 6.2 Dane pomocnicze — PostgreSQL, baza `nexus_contacts`

| Tabela | Klucz | Kolumny | Rola |
|---|---|---|---|
| `jmap_sync_state` | (`user_id`, `data_type`) | `state`, `updated_at` | stan `ContactCard/changes` |
| `address_suggestions` | (`user_id`, `address`) | `display_name`, `contact_id` (null dla `recent`), `source`, `use_count`, `last_used_at`, `search_terms` (`tsvector` + indeks trigramowy `pg_trgm` po imieniu, nazwisku i adresie) | podpowiedzi (K2); odtwarzalne z JMAP (poza `recent`) |
| `duplicate_candidates` | `id` UUIDv7 | `user_id`, `contact_ids` (tablica posortowana), `reason`, `detected_at` | wyniki wykrywania |
| `duplicate_dismissals` | (`user_id`, `contact_uid_a`, `contact_uid_b`) | `dismissed_at` | pary oznaczone jako różne osoby |
| `imports` | `id` UUIDv7 | `user_id`, `book_id`, `format`, `status`, `accepted`, `merged`, `rejected`, `errors` JSONB, `created_at`, `finished_at` | importy |
| `search_changes` | `id` bigserial | `user_id`, `document_id`, `change`, `changed_at` | dziennik zmian dla indeksatora (7 dni) |
| `event_outbox` | `id` | DDL `architektura-nexus.md` zał. A.5 | outbox transakcyjny |
| `processed_events` | (`group_name`, `event_id`) | `processed_at` | idempotencja grupy `contacts.events` |
| `account_lifecycle_runs` | (`kind`, `operation_id`) | `user_id`, `status`, `counts`, `sha256`, `completed_at` | idempotentne usuwanie i eksport, jak w `nexus_calendar` (`architektura-calendar.md` rozdz. 6.2) |

## 7. Zależności 

| Składnik | Kierunek | Interfejs | Wymagane w kroku | Charakter |
|---|---|---|---|---|
| `mail` | korzysta z | Stalwart: JMAP Contacts, CardDAV — plan z katalogiem OIDC (`mail.03`) i stos testowy (`mail.08`); klucze usługowe `svc-contacts-indexer` i `svc-contacts-api` (K4), trasa `GET /api/mail/v1/internal/stalwart-accounts/{sub}` (`mail.03`, `mail.21`); konto Stalwarta bez adresu po `identity.account.created` (`mail.21`) | `contacts.02`, `contacts.05` | twarda |
| `mail` | korzysta z | `@nexus/jmap-client` (`ContactsApi`, `changes-feed`) opublikowany (`mail.07`) | `contacts.02` | twarda |
| `mail` | korzysta z | biblioteka `@nexus/bff` (`mail.16`) | `contacts.02`, `contacts.06` | twarda (zastępczo przypięta wersja `0.x`) |
| `mail` | korzysta z | biblioteka `@nexus/sync` z `JmapTypeBackend<ContactCard>` (`mail.17`) | `contacts.06` | miękka (bez niej widoki tylko online; scenariusz offline kroku 6 czeka na `mail.17`) |
| `mail` | korzysta z | publikacja CardDAV przez Caddy (`mail.12`) | `contacts.10` | twarda |
| `mail` | dostarcza dla | panel „Kontakty” gotowy do przejęcia z webmaila; `GET /suggestions`, `POST /suggestions/usage` (K5), `POST /contacts/from-address`, pakiet `suggest-client` (zastępuje `suggestAddresses` w `mail-app.tsx`, `architektura-mail.md` D19) — `mail.06` czeka na `contacts.06` (panel) i `contacts.05` (podpowiedzi) | `contacts.05`, `contacts.06` | twarda (dla `architektura-mail.md`) |
| `calendar` | dostarcza dla | `GET /suggestions` (`context=calendar`) | `contacts.05` | miękka |
| `chat` | dostarcza dla | `GET /suggestions` (`context=chat`) — zakres `nexus.contacts.read` (K7); kroki `architektura-chat.md` `chat.10`, `chat.13` | `contacts.05` | miękka |
| `search` | dostarcza dla | zdarzenia `contacts.*`, `GET /internal/search-documents*` — `search.09` czeka na `contacts.08` | `contacts.08` | miękka |
| `search` | korzysta z | pakiet `search-contract` (`search.08`) | `contacts.08` | twarda |
| `tozsamosc` | korzysta z | klienci `nexus-contacts-web` (poufny, BFF), `nexus-contacts-service` (`client_credentials`), serwer zasobów `nexus-contacts` (`tozsamosc.05`); `@nexus/identity-client` (`tozsamosc.07`); odbiorca `nexus-mail` na liście zasobów `nexus-contacts-web` (`resource`); wpis `contacts` w `deletion_consumers` i część eksportu (`tozsamosc.16`) | `contacts.02`, `contacts.13` | twarda |
| `platnosci` | korzysta z | zakresy `nexus.contacts.write`, `nexus.contacts.read` dla klientów Mail, Calendar, Chat; oświadczenia planu (`platnosci.U09`); `@nexus/entitlements` (`platnosci.U08`) — limit `contacts.entries`, `storage.bytes` | `contacts.02`, `contacts.09` | twarda |
| `platforma` | korzysta z | miejsce składnika: konto, baza `nexus_contacts` z `pg_trgm`, użytkownik Valkey, Caddy, porty z rozdz. 12 (`platforma.E24`); przedsionek repozytorium (`platforma.E22`); kontrakt gotowości (`platforma.E17`) | `contacts.01`, `contacts.02`, `contacts.11` | twarda |
| `platforma` | korzysta z | `platforma.W06` (szablon), `platforma.W07`–`platforma.W09` (artefakt, przedsionek repozytorium, promocja wewnętrzna), `platforma.W10`–`platforma.W12` (budowa główna, przedsionek ekosystemu, produkcja publiczna) | `contacts.01`, `contacts.11`, `contacts.14` | twarda |
| `design` | korzysta z | `@nexus/design-react` (`design.06`), `@nexus/design-shell` ze slotem punktów rozszerzeń (`design.10`) | `contacts.06`, `contacts.09` | twarda |
| `home` | dostarcza dla | składnik budowy głównej, wpis w rejestrze aplikacji (`home.07`) | `contacts.14` | miękka |
| r04 (`solutions/04-r04.md`) | korzysta z | `@nexus/events` (`r04.R05`), `check-events` (`r04.R06`), `changes-feed` (`r04.R07`), testy konfliktów (`r04.R12`), zestawy cyklu życia (`r04.R10`, `r04.R11`) | `contacts.08`, `contacts.06`, `contacts.13` | twarda |
| r04 (kontrakt aplikacji Free) | korzysta z | `r04.K01`–`r04.K05` (deklaracja, slot, `check-extensions`, generator E2E, strażnik wyjścia), `r04.K07` (`conformance/service`), `r04.K08` (szablon wpięcia) | `contacts.01`, `contacts.02`, `contacts.09` | twarda |
| `r07` (`notifier`) | dostarcza dla | `contacts.import.completed`, `contacts.duplicates.detected` — źródła drugiego wydania `solutions/07-r07.md` | `contacts.08` | miękka |
| `cloud` | dostarcza dla | wymaganie: CardDAV wyłączony dla nowych kont w instancji Nextclouda (`cloud.03`), zapis CardDAV zablokowany od O2 (W-C1) | `contacts.12` | twarda (dla migracji) |
| `agent-nexus` | dostarcza dla | punkty rozszerzeń (rozdz. 10), API z zakresem agenta — konektor `contacts` w `agent-nexus.13` | `contacts.09` | miękka |
| `migracja` | dostarcza dla | CLI `nexus-contacts-migrate` dla skryptu `kalendarze-kontakty` (`migracja.09`, okno `migracja.19`); wymagania z `plan-wykonawczy-contacts.md` rozdz. 3 | `contacts.12` | twarda (dla migracji) |

## 8. Wymagania do planu Stalwarta (realizuje `mail`)

| Wymaganie | Uzasadnienie |
|---|---|
| Publikacja CardDAV (`/.well-known/carddav`) przez Caddy | synchronizacja klientów zewnętrznych |
| Klucz API konta usługowego `svc-contacts-indexer` tylko do odczytu (`AddressBook/get`, `ContactCard/get`, `ContactCard/changes`), `allowedIps` = `127.0.0.1`, plik 0600 przez `LoadCredential` konta `nexus-contacts` (`architektura-mail.md` D11, D20, krok `mail.03`) | indeks podpowiedzi, duplikaty, zdarzenia, eksport |
| Klucz API konta usługowego `svc-contacts-api` z zapisem `AddressBook`, `ContactCard`, `Blob` (`architektura-mail.md` rozdz. 4.2) | usługa API (K4) |
| Limit rozmiaru zdjęcia kontaktu w planie (wartość z `nexus-billing`) | przydział Free |
| Moduł `events` `control-plane` nie publikuje zdarzeń dla `AddressBook` i `ContactCard` (K6, `architektura-mail.md` D11) | jeden nadawca `contacts.*` |
| `trustContacts: true` pozostaje (`stalwart-plan/src/plan.ts`) | spójność z dzisiejszym planem; scalanie i import wpływają na filtr spamu — opis w pomocy (`solutions/15-r15.md`) |

## 9. Tabela przejścia kodu

| Źródło | Miejsce docelowe | Działanie |
|---|---|---|
| `nexus-mail/packages/jmap-client/src/contacts.ts` | zostaje w `@nexus/jmap-client` (właściciel `mail`) | rozszerzenia przez PR do `mail`: `AddressBook/set`, `ContactCard/changes`, `ContactCard/parse`, pola `addresses`, `media`, `members`, `kind`; `search` zostaje dla trybu offline |
| `nexus-mail/apps/web/src/components/contacts-panel.tsx` (+ test) | `nexus-contacts/apps/web` | punkt wyjścia widoku listy |
| `nexus-mail/apps/web/src/components/mail-app.tsx` `suggestAddresses` | zastąpione `suggest-client` → `GET /api/contacts/v1/suggestions` w webmailu (zmienia `architektura-mail.md`, D19, `mail.06`) | wydzielić |
| `nexus-mail/tests/e2e/contacts.spec.ts` | test panelu → `nexus-contacts/tests/e2e`; test podpowiedzi adresata zostaje w `nexus-mail` (sprawdza integrację) | rozdzielić |

Do zbudowania od nowa: `apps/api`, `apps/worker`, `packages/contacts-domain`, `packages/migration`, grupy, import i eksport vCard/CSV, wykrywanie i scalanie duplikatów, indeks podpowiedzi zasilany kontaktami i trasą `POST /suggestions/usage`, edycja pełnej karty (adresy, daty, zdjęcie z kontrolą przestrzeni), testy zgodności CardDAV, deklaracja `extensions/premium.json`, konsument usuwania konta, część eksportu `.vcf`. BFF i tryb offline — biblioteki `@nexus/bff`, `@nexus/sync` (`mail.16`, `mail.17`), nie kod `nexus-contacts`.

Do wygaszenia: panel „Kontakty” w webmailu (zastąpiony odnośnikiem do Nexus Contacts i okienkiem „Dodaj do kontaktów” w czytniku). W Nexus AI nie ma kodu kontaktów do wygaszenia.

## 10. Punkty rozszerzeń Premium (`architektura-nexus.md` zał. A.8)

Mechanizm jak w `architektura-calendar.md` rozdz. 11 (komponent `ExtensionSlot` z `@nexus/design-shell`, lejek `POST /api/contacts/v1/premium-extension-events` → `contacts.premium_extension.viewed` / `.activated`, przejście do `{home}/premium?from=<extension_id>`); źródłem prawdy jest `extensions/premium.json` w korzeniu `nexus-contacts`. `data` nie zawiera adresów ani tekstu swobodnego — adresy karty usługa Premium pobiera z API Contacts tokenem z wymiany.

| `id` | `place` (`view`, `placement`, `anchor`, `route`) | `trigger` | `action` | `data` | `required_scopes` | `free_behavior` | Uwagi |
|---|---|---|---|---|---|---|---|
| `contacts.contact.enrich` | `contact_card`, `toolbar`, `header.actions`, `/contacts/:contact_id` | `premium-contacts-contact-enrich` | `enrich` | `contact_id` (`jmap-id`, wymagane) | `nexus.agent`, `nexus.contacts.write`, `nexus.mail.read` | `teaser` | agent proponuje pola (organizacja, stanowisko, telefon) z podpisów wiadomości użytkownika przez API Mail w granicach zgód r05; zapis do karty dopiero po akceptacji pól (`PATCH /contacts/{id}`) |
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
| Uwierzytelnienie i izolacja | jak `architektura-calendar.md` rozdz. 12 (klucz `svc-contacts-api` wyłącznie na koncie wyznaczonym z `sub`, kontrola `myRights`); `GET /suggestions` przyjmuje `nexus.contacts.read` (K7); odpowiedź podpowiedzi celowo wąska: bez pełnych kart |
| Wyliczanie kontaktów | `/suggestions` wymaga `q`, zwraca ≤ 20 pozycji, limit 30 żądań/s na użytkownika (pisanie w polu adresata), odpowiedź bez telefonów i notatek |
| Przekroczenie przestrzeni (`solutions/04-r04.md` rozdz. 6.4, D15) | zapis kart, grup, import vCard bez zdjęć działa przy każdym stanie licznika; zdjęcie kontaktu (`PUT /contacts/{id}/photo` i zdjęcia `PHOTO` w imporcie `.vcf`) — odmowa `429 limit-planu`, gdy `used + rozmiar > limit` metryki `storage.bytes` (`GET /api/billing/v1/entitlements/{sub}` przez `@nexus/entitlements`, pamięć 60 s unieważniana przez `billing.entitlements.changed`); import przy przekroczeniu przyjmuje karty bez zdjęć i raportuje w `GET /imports/{id}` liczbę pominiętych zdjęć (`photos_skipped_quota`); niedostępność `nexus-billing` → zdjęcie przyjęte; usuwanie zawsze dozwolone |
| Import | limity konfiguracji `CONTACTS_IMPORT_MAX_BYTES`, `CONTACTS_IMPORT_MAX_CARDS` (propozycja 10 MiB, 10 000); zdjęcia z URL w vCard (`PHOTO;VALUE=uri`) pomijane — bez pobierania zasobów zewnętrznych (SSRF); CSV: ochrona przed wstrzyknięciem formuł w eksporcie CSV (prefiks `'` dla `=`, `+`, `-`, `@`) |
| Scalanie | jedno żądanie JMAP (`update` + `destroy`), wynik zapisany w dzienniku `contacts.contact.merged`; brak cofnięcia w v1 — okno potwierdzenia z podglądem karty wynikowej |
| Dane w zdarzeniach | bez imion, adresów i telefonów |
| PostgreSQL | `address_suggestions` zawiera adresy i imiona (dane osobowe, w tym adresy korespondentów zgłoszone przez `POST /suggestions/usage`) — szyfrowanie dysku platformy, usuwanie przez konsumenta usuwania konta (rozdz. 13), retencja `recent` 365 dni od ostatniego użycia; adresy nie są zapisywane w dziennikach |
| Limity Free | bez limitów liczbowych w kodzie; zajętość wlicza się do przydziału konta Stalwarta (składowa `mail` licznika); wartości z `nexus-billing` |

## 12. Dane do runbooka

| Pozycja | Wartość |
|---|---|
| Jednostki systemd (konwencja `architektura-platforma.md` część E 5.1) | `danaco-nexus-contacts-web.service`, `danaco-nexus-contacts-api.service` (dwa nasłuchy), `danaco-nexus-contacts-worker.service` (jedna instancja, dzierżawa w Valkey `contacts:worker:lease`), `danaco-nexus-contacts-migracje.service` (`oneshot`), `danaco-nexus-contacts.target`; przedsionki `…-test`, `…-przedsionek` |
| Konta i baza | konto `nexus-contacts` (`-test`, `-przedsionek`); baza `nexus_contacts` / rola `nexus_contacts_app` (przedsionki `_test`, `_przedsionek`); użytkownik Valkey `nexus_contacts` z prawem `XADD nexus:events:contacts` |
| Porty (`127.0.0.1`, n = 12; tabela miejsc `architektura-platforma.md` część E 5.3) | według tabeli 0.1: `+0` 9320 (przedsionki 9325, 9327) — web i BFF, `/health/*`; `+1` 9321 (9326, 9328) — `api`, port wewnętrzny `/api/contacts/v1/internal/*`, `/metrics`; `+2` 9322 — `api` publiczne `/api/contacts/v1/*`, `/health/*`; `+3` 9323 — `worker`: `/health/*`, `/metrics`; `+2` i `+3` przedsionków z puli 9460–9499; nasłuch wyłącznie `127.0.0.1` |
| Magazyny | Stalwart (prawda), PostgreSQL — baza `nexus_contacts` (rozszerzenie `pg_trgm`), Valkey środowiska, instancja szyny `danaco-nexus-valkey-events` |
| Zimny start | PostgreSQL, Valkey, Valkey szyny, Stalwart, JWKS `nexus-identity` → `danaco-nexus-contacts-migracje` → `api` → `worker` (przekaźnik outboksu, nadrabia `ContactCard/changes`) → `web` |
| Skutki awarii | `worker` zatrzymany → podpowiedzi z opóźnieniem (stary indeks), CRUD działa, zdarzenia czekają w `event_outbox`; PostgreSQL niedostępny → `POST /suggestions/usage` 503 (wysyłka poczty działa, zgłoszenie pominięte), a → `/suggestions` przełącza się na `ContactCard/query` z ograniczeniem do 200 kart (tryb awaryjny, metryka `contacts_suggest_fallback_total`); wysyłka poczty nie zależy od Contacts |
| Odtworzenie | `worker --rebuild` (pełny skan `ContactCard/query` kont, odbudowa `address_suggestions` ze źródłem `contact`; `recent` z kopii platformy według automatyzacji zatwierdzonej przez właściciela) |
| Zależności zewnętrzne | brak |
| Kontrole | `GET /health/live`, `GET /health/ready?rodzaj=lekka\|ciezka` (kontrakt `architektura-platforma.md` część E 6.3, rozstrzygnięcie 10) na porcie usługi każdego procesu (`web` 9320, `api` 9322, `worker` 9323; Caddy nie wystawia `/health/*`), odpytywane przez `nexus-doctor`; próby dymne `nexus-release.toml`: logowanie, `GET /api/contacts/v1/suggestions?q=a` = 200, `PROPFIND /.well-known/carddav` = 301/207; metryki `contacts_suggest_latency_seconds` (p95 < 50 ms), `contacts_worker_lag_seconds`, `nexus_events_lag_seconds{group}` |

## 13. Cykl życia konta: usuwanie i eksport (rozstrzygnięcia 4 i 5)

| Element | Zachowanie `nexus-contacts` |
|---|---|
| Usunięcie — wyzwalacz | zdarzenie `identity.account.deleted` (`subject` = `sub`, `data.deletion_id`) na `nexus:events:identity`, grupa `contacts.events`; koordynator `nexus-identity` (`architektura-tozsamosc.md` A.8, krok `tozsamosc.16`) blokuje konto przed publikacją (rozstrzygnięcie wiążące nr 4) |
| Usunięcie — zakres | z `nexus_contacts` wiersze `address_suggestions` (w tym `recent` — dane osobowe korespondentów), `duplicate_candidates`, `duplicate_dismissals`, `imports`, `search_changes`, `jmap_sync_state`, niewysłane wpisy `event_outbox`; sesje BFF `contacts:*`; karty w Stalwarcie znikają z kontem Stalwarta (odbiorca `nexus-mail`, `solutions/04-r04.md` rozdz. 7.2) |
| Usunięcie — potwierdzenie | po zakończeniu `POST /api/identity/v1/internal/deletions/{sub}/receipts/contacts` (token `nexus-contacts-service`, zakres `nexus.identity.internal`) z `result=deleted` (także dla konta nieznanego), najpóźniej 15 min od zdarzenia; powtórzone zdarzenie z tym samym `deletion_id` → bez drugiego skutku; baza niedostępna → brak `XACK`, zdarzenie wraca do grupy; po usunięciu token tego `sub` → 401 `konto-nieaktywne` |
| Eksport | po `identity.account.export_requested` (grupa `contacts.events`): `address-books/<nazwa książki>.vcf` — vCard 4.0 (RFC 6350) per książka, grupy jako karty `KIND:group` z `MEMBER`, zdjęcia osadzone (`PHOTO:data:`); `manifest.json` z sumami; konto bez kart → część pusta (ZIP z `README.txt`); przesłanie `PUT /api/identity/v1/internal/exports/{id}/parts/contacts` z `Repr-Digest: sha-256=:<base64>:` → 201 (powtórzenie z tym samym skrótem → 200); `.vcf` walidowany przez `vobject` (zestaw `r04.R11`) |
| Dostęp | odczyt kont kluczem usługowym `svc-contacts-indexer` (C6) |

---

## Załącznik 1. Kontrakt wspólny — wiersze dotyczące Nexus Contacts (`solutions/04-r04.md` i kontrakt aplikacji Free)

**Magazyn prawdy (`solutions/04-r04.md` rozdz. 1)**

| Aplikacja (repozytorium) | Byty | Magazyn prawdy | Protokół dostępu klientów | Magazyn pomocniczy (PostgreSQL 5436, baza aplikacji) | Fakty z kodu |
|---|---|---|---|---|---|
| Nexus Contacts (`nexus-contacts`) | karty, książki adresowe, grupy | Stalwart RocksDB | JMAP Contacts (RFC 9610); CardDAV | `jmap_sync_state`, `address_suggestions`, `duplicate_candidates`, `duplicate_dismissals`, `imports`, `search_changes`, `event_outbox`, `processed_events` | `contacts.ts`, rozdz. 6 |

**Klienci offline i konflikty (`solutions/04-r04.md` rozdz. 4.2)**

| Typ danych | Zapis offline | Wykrycie konfliktu | Rozstrzygnięcie | Ziarnistość scalania |
|---|---|---|---|---|
| kontakty | tak | `ifInState` / `If-Match` | łatka JMAP na `ContactCard`; konflikt tej samej właściwości → późniejszy zapis serwera; scalanie duplikatów tylko na polecenie użytkownika (`contacts.contact.merged`) | właściwość |

**Rejestr typów zdarzeń (`solutions/04-r04.md` rozdz. 5.10)** — typy nadawcy `nexus-contacts`, ładunki i konsumenci: tabela w rozdz. 5.3 (jedno źródło).

**Zachowanie przy przekroczeniu przestrzeni (`solutions/04-r04.md` rozdz. 6.4)**

| Aplikacja | `warning` | `exceeded` | Kod i komunikat | Skąd aplikacja zna stan |
|---|---|---|---|---|
| Nexus Contacts | — | zapis działa; zdjęcie kontaktu — odmowa | 429 `limit-planu` dla zdjęcia | migawka `GET /api/billing/v1/entitlements/{sub}` przed zapisem zdjęcia |

**Usuwanie konta — zakres danych (`solutions/04-r04.md` rozdz. 7.2)**

| Dzisiejszy krok w `usun_dane_konta` | Odbiorca (`deletion_consumers`) | Co usuwa w Nexus 2.0 |
|---|---|---|
| — (nowa aplikacja) | `contacts` | `jmap_sync_state`, `address_suggestions`, `duplicate_*`, `imports`, `search_changes` (rozdz. 13); karty znikają z kontem Stalwarta (odbiorca `mail`) |

**Wpływ `solutions/04-r04.md` na aplikację (rozdz. 10)**

| Aplikacja | Magazyn prawdy | Publikuje | Konsumuje (grupa `contacts.events`) | Licznik przestrzeni | Offline | Usuwanie / eksport | Kroki w planie aplikacji |
|---|---|---|---|---|---|---|---|
| Contacts | Stalwart | `contacts.*` (`nexus-contacts/worker`, `nexus-contacts/api`) | `identity.account.deleted`, `identity.account.export_requested`, `billing.entitlements.changed` | w składowej `mail`; kontrola przed zapisem zdjęcia | `@nexus/sync` | konsument `identity.account.deleted`; `.vcf` | `contacts.08`, `contacts.13` |

**Wpływ kontraktu aplikacji Free (`solutions/04-r04.md` rozdz. 15)**

| Aplikacja | Backend | Punkty rozszerzeń | Szyna: publikacja / konsumpcja | Licznik przestrzeni | Cykl życia konta | Kontrole w bramce | Krok w planie aplikacji |
|---|---|---|---|---|---|---|---|
| Contacts | NestJS — TypeScript | 4 | tak / tak | kontrola przed zapisem zdjęcia, 429 | konsument `identity.account.deleted` + `.vcf` | wszystkie | `contacts.09` |

## Załącznik 2. Runbook Nexus Contacts — elementy swoiste (r15, `solutions/15-r15.md`)

Sekcje „Cofnięcie wydania” i „Odtworzenie z kopii” mają treść wspólnego wzoru runbooka r15 (kopie wyłącznie w ramach automatyzacji zatwierdzonej przez właściciela).

| Sekcja | Treść |
|---|---|
| Usługi | `danaco-nexus-contacts-web.service`, `danaco-nexus-contacts-api.service` (dwa nasłuchy), `danaco-nexus-contacts-worker.service` (jedna instancja z dzierżawą: `address_suggestions`, duplikaty, publikacja `contacts.*`), `danaco-nexus-contacts-migracje.service`, `danaco-nexus-contacts.target` |
| Porty | według tabeli 0.1: `+0` 9320 (przedsionki 9325, 9327) — web i BFF, `/health/*`; `+1` 9321 (9326, 9328) — `api`, port wewnętrzny `/api/contacts/v1/internal/*`, `/metrics`; `+2` 9322 — `api` publiczne `/api/contacts/v1/*`, `/health/*`; `+3` 9323 — `worker`: `/health/*`, `/metrics`; `+2` i `+3` przedsionków z puli 9460–9499; nasłuch wyłącznie `127.0.0.1` |
| Magazyny | prawda: Stalwart (`AddressBook`, `ContactCard`); pomocnicze: `nexus_contacts` (z `pg_trgm`) |
| Zimny start | PostgreSQL, Valkey, Valkey szyny, Stalwart, JWKS → `-migracje` → `-api` → `-worker` (nadrabia `ContactCard/changes`) → `-web` |
| Rotacja sekretów | sekret klienta `nexus-contacts-web` (BFF), `nexus-contacts-service`; klucze kont usługowych Stalwarta `svc-contacts-indexer` i `svc-contacts-api` |
| Odtworzenie | `worker --rebuild` (źródło `contact`); źródło `recent` nieodtwarzalne bez kopii |
| Swoiste awarie | podpowiedzi wolne (`contacts_suggest_latency_seconds` p95 > 50 ms); PostgreSQL niedostępny → tryb awaryjny `ContactCard/query` (200 kart, `contacts_suggest_fallback_total`), `POST /suggestions/usage` → 503 (wysyłka poczty nie zależy od Contacts) |
