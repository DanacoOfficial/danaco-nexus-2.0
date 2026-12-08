<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/chat.md -->
<!-- Responsibility:   Documents chat.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Architektura — Nexus Chat (`chat`)

| Pole | Wartość |
|---|---|
| Dokument | `docs/architecture/chat.md` (para: plan wykonawczy `chat` (poza repozytorium)) |
| Składnik | `chat` — Nexus Chat, aplikacja usługowa Free (bez AI) |
| Repozytorium | `nexus-chat/kod` (repozytorium wewnętrzne aplikacji `nexus-chat`; w `repozytorium danaco-nexus-2.0` jako `nexus-chat/` przez git subtree) |
| Pozycja w tabeli składników | `n = 15` (rozdział „Identyfikatory składników” w `docs/architecture/overview.md`); wartości — rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” |
| Warstwa | aplikacje Free (warstwa 2): Mail, One, Cloud, Photos, Calendar, Contacts, Password, Wallet, Chat, Search |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, protokół usunięcia konta i eksportu, prefiksy tras, katalog błędów RFC 9457, odbiorców i zakresy tokenów, kontrolę stanu i metryki, konwencję środowisk, wersje narzędzi (Python 3.12), punkty rozszerzeń Premium (załącznik „Punkty rozszerzeń Premium”) i regułę „Free bez AI” (łączniki narzędzi agenta `chat_*` są w `nexus-agent`). Transport zdarzeń, licznik przestrzeni i kontrakt aplikacji Free opisuje `docs/adr/0004-shared-data-and-sync.md`. Kontraktów nie powtarza się tutaj; tabela podaje wartości tego składnika.

| Element | Wartość dla `chat` |
|---|---|
| Identyfikator kodu, pozycja `n` | `chat`, 15 |
| Repozytorium | `nexus-chat/kod` |
| Porty | produkcja 9350 (HTTP) / 9351 (wewnętrzny); przedsionek składnika 9355 / 9356; przedsionek ekosystemu 9357 / 9358; procesy dodatkowe — rozdział „Porty składnika” |
| Konta, bazy, Valkey | `nexus-chat`, `nexus-chat-test`, `nexus-chat-przedsionek`; bazy `nexus_chat`, `nexus_chat_test`, `nexus_chat_przedsionek`; role `nexus_chat_app`, `nexus_chat_migrator`; klucze Valkey `chat:*` |
| Hosty (wariant poddomen) | `chat.danaco-nexus.pl`, `chat.test.danaco-nexus.pl`, `chat.przedsionek.danaco-nexus.pl` |
| Tokeny | `aud` = `nexus-chat`; zakres aplikacji `nexus.chat` (= `nexus.chat.read` + `nexus.chat.write`, załącznik „Tokeny użytkownika i oświadczenia planu”); zakres wewnętrzny `nexus.chat.internal` z listą `x-nexus-clients`; klienci `nexus-chat-web` (BFF), `nexus-chat-service` |
| Zdarzenia | wydawca `chat.*` (strumień `nexus:events:chat`); grupa odbiorcza `chat.events`; lejek `chat.premium_extension.viewed` / `.activated` (`POST /api/chat/v1/premium-extension-events`) |

Architektura i plan są parą (plan wykonawczy `chat` (poza repozytorium)). Kroki planu mają identyfikatory `chat.01` …; kroki innych planów zapisuje się `<składnik>.<numer>`, kroki rozwiązań przekrojowych — krok „Schematy: envelope.schema.json, registry.schema.json, forbidden-fields.json”, krok „Schemat deklaracji premium-extensions.schema.json”, krok „Schemat notifications” … (rozdział „Oznaczenia kroków planów” w `docs/architecture/overview.md`).

### 0.1 Porty składnika

| Przesunięcie | Produkcja | Przedsionek składnika (`-przedsionek`) | Przedsionek ekosystemu (`-test`) | Proces i rola |
|---|---|---|---|---|
| `+0` | 9350 | 9355 | 9357 | instancja `@1`: API, BFF i WebSocket, `/health/*` |
| `+1` | 9351 | 9356 | 9358 | instancja `@1` — port wewnętrzny: `/api/chat/v1/internal/*`, `/metrics` |
| `+2` | 9352 | — | — | instancja `@2`: API, BFF i WebSocket, `/health/*` (tylko produkcja) |
| `+3` | 9353 | — | — | instancja `@2` — port wewnętrzny, `/metrics` (tylko produkcja) |

Przedsionki działają na jednej instancji (`@1`); druga instancja istnieje tylko na produkcji (rozstrzygnięcie 11).

### 0.2 Ustalenia wspólne z innymi dokumentami

| Sprawa | Ustalenie |
|---|---|
| Magazyn załączników | **przekaz** w katalogu danych `nexus-chat` (`nexus-chat/<srod>/dane/przekaz/`): plik czeka na pobranie przez odbiorców najwyżej 7 dni, potem jest usuwany; nie trafia do Nexus Cloud nadawcy i nie liczy się do miejsca planu; rozmiar pliku według `chat.attachment_max_bytes` (Free 10 MB, plany płatne 100 MB — `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”); odbiorca zapisuje plik na urządzeniu albo — gdy ma miejsce w planie — w swoim Nexus Cloud (rozdział „Załączniki — decyzja: przekaz z urządzenia na urządzenie (decyzja właściciela 04.10.2026)”) |
| Usunięcie konta i eksport | konsument `identity.account.deleted` i `identity.account.export_requested` w grupie `chat.events` (rozstrzygnięcia wiążące „Usunięcie konta” i „Eksport danych”, załącznik „Usunięcie konta i eksport danych”) |
| Grupa konsumentów | jedna grupa `chat.events` |
| Zgłoszenia nadużyć | kolejka i rozstrzygnięcia w panelu operatora przez trasy wewnętrzne czatu (`docs/adr/0015-support-and-operations.md`, rozdziały „Wejścia i przebieg” i „API panelu operatora”); zdarzenie `chat.report.created` dla grupy `platform.support` |
| Powiadomienia | katalog `docs/adr/0007-notifications.md`, rozdział „Nexus Chat” (rodzaje `chat.*`, adresy `{chat}/c/{conversation_id}`, `{chat}/requests`) |
| Indeks Nexus Search | dokumenty z grupą uprawnień `chat:conversation:<id>` i trasą `search-acl-groups` (`docs/architecture/search.md`, rozdział „Kontrakt aplikacji źródłowej (implementuje każda aplikacja z tabeli 10.4)”) |

## 1. Cel i miejsce w ekosystemie

Nexus Chat daje każdemu kontu Nexus Home (Free) komunikator tekstowy między kontami Nexus:

| Co dostaje użytkownik Free | Zakres |
|---|---|
| Rozmowy 1:1 | z dowolnym kontem Nexus znalezionym po dokładnym adresie albo z Nexus Contacts; nieznajomy trafia do „próśb o rozmowę” |
| Rozmowy grupowe | do limitu członków z API uprawnień (`chat.group_members` = 50, `docs/architecture/ecosystem-structure.md`, rozdział „Limity Free”), role: właściciel, administrator, członek |
| Załączniki | przekaz z urządzenia na urządzenie: plik do 10 MB w Free (100 MB w planach płatnych) przesłany przez czat czeka na odbiorców najwyżej 7 dni i nie zajmuje miejsca w chmurze; odbiorca pobiera go wyłącznie przez czat (kontrola członkostwa) i zapisuje na urządzeniu albo — gdy ma miejsce w planie — w swoim Nexus Cloud (rozdział „Załączniki — decyzja: przekaz z urządzenia na urządzenie (decyzja właściciela 04.10.2026)”) |
| Potwierdzenia odczytu | kursor odczytu na członka; możliwość wyłączenia (wtedy nie widzi się też cudzych) |
| Obecność | „dostępny” i „ostatnio widziany” tylko dla osób ze wspólną rozmową; możliwość ukrycia |
| Wyszukiwanie | przez Nexus Search (indeks przekrojowy `docs/architecture/search.md`), z uprawnieniem wynikającym z członkostwa |
| Powiadomienia | przez centrum powiadomień Nexus Home (`docs/adr/0007-notifications.md`), z wyciszaniem rozmów i poziomem „wszystkie / wzmianki / brak” |

Czat **nie zawiera AI**: żadnych podpowiedzi odpowiedzi, streszczeń, tłumaczeń ani filtrów opartych na modelach. Funkcje te są punktami rozszerzeń Premium (rozdział „Punkty rozszerzeń Premium”), nieaktywnymi w Free.

## 2. Decyzja: własna usługa czy gotowy serwer czatu

**Kryteria** (waga w nawiasie, w kolejności kolumn tabeli): jedna tożsamość OIDC Nexus Home bez drugiej bazy kont (5); załączniki bez zajmowania miejsca w chmurze (decyzja właściciela 04.10.2026) (4); zdarzenia na szynę `docs/adr/0004-shared-data-and-sync.md` i indeks Nexus Search `docs/architecture/search.md` (4); punkty rozszerzeń Premium po stronie serwera (3); koszt utrzymania na jednym serwerze Nexus 1.0, zgodność ze stosem zespołu (Python, FastAPI, PostgreSQL, Valkey) i ze strażą pakietów (4); dojrzałość protokołu i gotowe klienty (2); licencja (2); federacja z innymi serwerami (0 — poza zakresem Free: rozmowy między kontami Nexus; bez własnej kolumny).

| Wariant | Opis | Tożsamość OIDC | Załączniki bez miejsca w chmurze | Zdarzenia i indeks Search | Punkty Premium | Koszt utrzymania i stos | Dojrzałość protokołu i klienty | Licencja | Ocena |
|---|---|---|---|---|---|---|---|---|---|
| A. Własna usługa `nexus-chat` (FastAPI, WebSocket, Valkey, PostgreSQL) | protokół własny opisany w rozdziale „Interfejsy”; wzorce z `pulpit.py`, `events.py` | pełne: JWKS `nexus-identity`, `sub` = użytkownik | pełne: przekaz w katalogu danych czatu z terminem 7 dni, skan `clamd`, bez licznika miejsca | pełne: zdarzenia w kopercie `docs/adr/0004-shared-data-and-sync.md`, `search-documents` | pełne | ten sam stos co Nexus AI, bez nowych pakietów systemowych | trzeba zbudować klienta web i moduł natywny (`docs/architecture/ai.md`, rozwiązanie `docs/adr/0009-mobile-and-desktop-clients.md`) | własna | **wybrany** |
| B. Matrix Synapse | serwer Matrix (Python, PostgreSQL), delegacja logowania do OIDC | częściowe: Synapse prowadzi własną tabelę użytkowników i urządzeń, mapowanie `sub` — `@user:domena` | brak: własne repozytorium mediów, osobny limit, trzeba moduł zastępczy | częściowe: zdarzenia trzeba wyciągać przez Application Service API, przeszukiwanie własne | częściowe: przez boty Application Service | ciężki proces, model zdarzeń DAG i rozwiązywanie stanu pod federację, której nie potrzebujemy; nowy pakiet do zatwierdzenia przez właściciela | dojrzały protokół, klienty Element, domyślne E2E w rozmowach prywatnych | AGPL-3.0 od 2023 (Element) | odrzucony |
| C. Matrix Dendrite / pochodne (Conduit) | lżejsze serwery Matrix | jak B | jak B | jak B | jak B | lżejsze, ale rozwój spowolniony (Dendrite w trybie utrzymania), mniejsza zgodność ze specyfikacją | jak B, słabsze | AGPL / Apache | odrzucony |
| D. XMPP ejabberd | Erlang, MUC, MAM (archiwum), push XEP-0357, OMEMO | częściowe: uwierzytelnienie zewnętrzne przez skrypt lub OAuth, własne JID i rostery | brak: HTTP Upload XEP-0363 na własny magazyn | częściowe: hooki modułów w Erlangu | częściowe | nowy język i środowisko uruchomieniowe (Erlang/OTP) poza kompetencjami i katalogiem programów; nowy pakiet | dojrzały, rozproszone klienty o różnej jakości | GPL-2.0 | odrzucony |

Uzasadnienie wyboru A: warianty B–D rozwiązują federację i otwarty ekosystem klientów, których Free nie potrzebuje, a każdy z nich dubluje to, co ekosystem już ma z jednego źródła: konta (OIDC Nexus Home), limity (licznik `docs/adr/0004-shared-data-and-sync.md`), zdarzenia (szyna `docs/adr/0004-shared-data-and-sync.md`), wyszukiwanie (`docs/architecture/search.md`), powiadomienia (`docs/adr/0007-notifications.md`). Integracja dowolnego z nich wymaga mostów w każdym z tych punktów — szacunkowo więcej pracy niż sama usługa A (plan wykonawczy `chat` (poza repozytorium): ok. 60 osobodni), a dokłada drugi model danych do kopii, retencji i protokołu usuwania konta (załącznik „Usunięcie konta i eksport danych”, `docs/adr/0013-security-and-gdpr.md`). Ścieżka odwrotu: protokół własny ma kopertę z numerem wersji (`v`), więc ewentualny most do Matrix w przyszłości (federacja dla organizacji) jest dodatkiem, nie przebudową.

## 3. Decyzja: szyfrowanie end-to-end

**Decyzja: pierwsze wydanie Nexus Chat jest bez szyfrowania end-to-end.** Wiadomości są szyfrowane w transmisji (TLS 1.3 do Caddy, gniazda uniksowe lub pętla zwrotna wewnątrz serwera) i przechowywane w PostgreSQL po stronie serwera. Szyfrowanie dysku z danymi PostgreSQL: NIEZNANE — do decyzji w `docs/adr/0013-security-and-gdpr.md` (stan dysku serwera nie wynika z kodu repozytoriów).

| Wariant | Skutek dla Search | Skutek dla Premium | Skutek dla moderacji i historii | Nakład | Decyzja |
|---|---|---|---|---|---|
| Bez E2E (wybrany) | serwerowy indeks `docs/architecture/search.md` działa: `chat.message.created` — pobranie treści przez `search-documents` — indeks z listą uprawnionych członków | `chat.thread.summarize`, `chat.message.translate` działają po stronie serwera dla konta Premium, po zgodzie (zakres `nexus.agent`, dziennik dostępu agenta — `docs/architecture/memory.md`) | zgłoszenie nadużycia zawiera treść zgłoszonych wiadomości z serwera; nowe urządzenie widzi pełną historię bez kopii kluczy | w planie | **wybrany** |
| E2E dla wszystkich rozmów (MLS RFC 9420 albo Olm/Megolm) | serwer nie ma treści: wyszukiwanie tylko lokalne na urządzeniu, Nexus Search widzi wyłącznie metadane (rozmowa, nadawca, czas) | punkty Premium muszą działać po stronie klienta (agent dostaje treść od klienta po jawnej zgodzie na każdą rozmowę); Agent Nexus nie ma pamięci rozmów czatu | zgłoszenie wymaga przesłania treści przez zgłaszającego (podpisane franking), historia na nowym urządzeniu wymaga kopii kluczy chronionej hasłem; podgląd w powiadomieniu tylko po odszyfrowaniu na urządzeniu | +40–60 osobodni (biblioteka MLS w Rust/WASM dla web i natywnych, kopie kluczy, weryfikacja urządzeń) | odrzucony dla pierwszego wydania |
| Opcjonalne „rozmowy szyfrowane” 1:1 (MLS), obok zwykłych | rozmowy szyfrowane wyłączone z Nexus Search (`docs/architecture/search.md`: dokument `metadata_only`) i z punktów Premium; zwykłe jak w wariancie „Bez E2E” | jak w zdaniu obok | jak w wariancie „E2E dla wszystkich rozmów” dla rozmów szyfrowanych; `notification-previews` zwraca dla nich wyłącznie nadawcę | ok. 30 osobodni (tylko 1:1, bez grup) | NIEZNANE — do decyzji właściciela; rekomendacja: drugi etap po wydaniu, jako funkcja Free (bezpieczeństwo nie jest płatne), z typem rozmowy `kind = direct_encrypted` przewidzianym już teraz w modelu danych |

Komunikacja do użytkownika (tekst w ustawieniach i w polityce prywatności, `docs/adr/0013-security-and-gdpr.md`): „Wiadomości są szyfrowane podczas przesyłania i przechowywane na serwerach Nexus. Nie są szyfrowane end-to-end.” Bez sformułowań sugerujących E2E.

## 4. Repozytorium `nexus-chat` i moduły

Technologie z uzasadnieniem: Python 3.12 + FastAPI + SQLAlchemy 2 (async) + `redis` (klient Valkey) — ten sam stos co `nexus-ai/backend/pyproject.toml` i usługi fundamentu, ten sam wzorzec WebSocket co `pulpit.py`; szkielet usługi z `nexus-app-contract` (wszystkie obowiązki szkieletu usługi), biblioteka szyny `nexus-events` (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Biblioteka szyny”), BFF według wzorca `home-api` (moduł `auth`, `docs/architecture/home.md`); React + TypeScript + Vite dla aplikacji web `chat.danaco-nexus.pl` w powłoce `@nexus/design-shell` (stos `nexus-ai/frontend`); migracje schematu przez Alembic (nowa baza, wersjonowane migracje zamiast `create_all` z dopisywaniem kolumn w `nexus-ai/backend/nexus/db.py:305-311`).

```
nexus-chat/
├── README.md
├── extensions/premium.json         deklaracja punktów rozszerzeń Premium (załącznik „Punkty rozszerzeń Premium”)
├── apps/api/
│   ├── pyproject.toml, uv.lock
│   ├── alembic/                    migracje schematu nexus_chat (expand / data / contract — `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”)
│   └── nexus_chat/
│       ├── app.py                  FastAPI: REST i BFF /api/chat/v1/, WebSocket /api/chat/v1/ws, /health/* (port +0)
│       ├── internal_app.py         port wewnętrzny +1: /api/chat/v1/internal/* (search-documents, search-acl-groups,
│       │                           notification-previews, reports), /metrics
│       ├── bff/                    logowanie OIDC (kod + PKCE, private_key_jwt), sesja w Valkey, ciasteczko __Host-nexus_chat_session, kontekst powłoki
│       ├── config.py               ustawienia ze zmiennych środowiskowych i plików *_FILE (walidacja konfiguracji przy starcie)
│       ├── auth.py                 weryfikacja tokenów przez nexus-identity-client (JWKS), zakresy, tokeny usług
│       ├── db.py, models.py        tabele z rozdziału „Model danych”
│       ├── conversations.py        rozmowy, członkostwo, prośby o rozmowę
│       ├── messages.py             wysyłka (numeracja sekwencyjna), edycja, usuwanie, historia
│       ├── gateway/
│       │   ├── protocol.py         koperta i typy ramek (rozdział „Protokół brokera WebSocket”), walidacja pydantic
│       │   ├── connection.py       cykl życia połączenia, heartbeat, przeciwciśnienie
│       │   ├── fanout.py           Valkey (instancja ulotna): pub/sub budzenia i strumienie skrzynek
│       │   └── presence.py         obecność i „pisze…”
│       ├── receipts.py             kursory odczytu i dostarczenia
│       ├── attachments/
│       │   ├── service.py          przekaz: przyjęcie, skan, pobranie, zapis kopii w Cloud odbiorcy, wygaszenie po 7 dniach (rozdział „Załączniki — decyzja: przekaz z urządzenia na urządzenie (decyzja właściciela 04.10.2026)”)
│       │   └── cloud_client.py     klient tras usługowych nexus-cloud /api/cloud/v1/internal/* (`docs/architecture/cloud.md`, rozdział „Trasy usługowe i wewnętrzne (token usługowy, port wewnętrzny)”)
│       ├── moderation.py           blokady, zgłoszenia, rozstrzygnięcia operatora, sankcje, limity antyspamowe
│       ├── events/
│       │   ├── outbox.py           event_outbox (DDL `docs/adr/0004-shared-data-and-sync.md`, rozdział „Publikacja: event_outbox”) i przekaźnik
│       │   └── consumers.py        grupa chat.events (identity.*, billing.entitlements.changed, billing.usage.threshold_reached, cloud.file.*)
│       ├── lifecycle.py            konsument usunięcia konta i część eksportu (załącznik „Usunięcie konta i eksport danych”)
│       ├── premium_extensions.py   POST /premium-extension-events → chat.premium_extension.viewed/.activated
│       ├── search_documents.py     dokumenty i grupy uprawnień dla indeksu `docs/architecture/search.md`
│       ├── previews.py             podglądy dla centrum powiadomień (kontrakt `docs/adr/0007-notifications.md`)
│       └── retention.py            zadania okresowe: nagrobki, strumienie, zgłoszenia, sankcje
├── apps/web/                            aplikacja web chat.danaco-nexus.pl w powłoce @nexus/design-shell
│   └── src/ (conversations, thread, composer, members, settings, premium, protocol-client)
├── packages/chat-protocol/         @nexus/chat-protocol: typy ramek i klient WebSocket ze wznowieniem (web i klienci natywni)
├── tests/ (unit, api, gateway, contract, e2e Playwright, load k6)
├── deploy/ (szablony systemd, wartości przedsionków; trasy Caddy z rejestru składników)
├── openapi/openapi.json          opis API generowany z kodu (`docs/adr/0004-shared-data-and-sync.md`, obowiązek opisu API)
└── docs/ (protokół, runbook.md według wzoru `docs/adr/0015-support-and-operations.md`)
```

## 5. Interfejsy

### 5.1 API REST `/api/chat/v1/`

Format według `docs/architecture/overview.md`, załącznik „Konwencje API”: JSON, błędy RFC 9457 z załącznika „Katalog typów błędów (RFC 9457)”, kursor (`limit`, `cursor`, odpowiedź `{items, next_cursor}`), czas RFC 3339 UTC z `Z`, identyfikatory UUIDv7. Trasy poniżej są względne wobec `/api/chat/v1/`. Przeglądarka uwierzytelnia się sesją BFF (ciasteczko `__Host-nexus_chat_session`, `X-Nexus-Request` i kontrola `Origin` — `docs/architecture/overview.md`, rozdział „Bezpieczeństwo i RODO”); kolumna „Zakres” podaje zakres tokenu `aud=nexus-chat` z sesji albo tokenu klienta natywnego.

| Metoda | Trasa | Opis | Zakres |
|---|---|---|---|
| GET | `/auth/login`, `/auth/callback` | logowanie klienta poufnego `nexus-chat-web` (kod + PKCE, zasoby `nexus-chat` i `nexus-contacts`) | — |
| POST | `/auth/logout` | wylogowanie, usunięcie sesji serwerowej | sesja |
| GET | `/me` | `sub`, nazwa, `auth_time` | sesja |
| GET | `/shell/context`, PATCH `/shell/preferences`, GET `/shell/suggest`, GET `/shell/avatar` | kontekst powłoki i preferencje (załącznik „Rejestr aplikacji”, `GET /api/home/v1/internal/accounts/{sub}/shell-context`); podpowiedzi pola wyszukiwania (przez `GET /api/search/v1/internal/accounts/{sub}/suggest`, `nexus.search.internal`); awatar konta | sesja |
| GET | `/conversations?cursor&limit&updated_since` | lista rozmów z liczbą nieprzeczytanych i ostatnią wiadomością | `nexus.chat.read` |
| POST | `/conversations` | utworzenie: `direct` (pobierz albo utwórz po `direct_key`) lub `group` (tytuł, członkowie) | `nexus.chat.write` |
| GET | `/conversations/{id}` | szczegóły rozmowy (członek) | `nexus.chat.read` |
| PATCH | `/conversations/{id}` | tytuł, obraz grupy (właściciel, administrator); `If-Match` — 412 `warunek-niespelniony` | `nexus.chat.write` |
| DELETE | `/conversations/{id}` | ukrycie dla siebie; dla właściciela grupy — zamknięcie grupy | `nexus.chat.write` |
| GET | `/conversations/{id}/members` | członkowie z rolami i stanem | `nexus.chat.read` |
| POST | `/conversations/{id}/members` | dodanie członków (grupa); ponad limit `chat.group_members` — 429 `limit-planu` | `nexus.chat.write` |
| PATCH | `/conversations/{id}/members/{user_id}` | zmiana roli | `nexus.chat.write` |
| DELETE | `/conversations/{id}/members/{user_id}` | usunięcie członka albo wyjście (`user_id` = własny) | `nexus.chat.write` |
| PATCH | `/conversations/{id}/membership` | własne ustawienia: `muted_until`, `notify_level`, archiwum | `nexus.chat.write` |
| POST | `/conversations/{id}/request/accept`, `/request/decline` | decyzja o prośbie o rozmowę od nieznajomego | `nexus.chat.write` |
| GET | `/conversations/{id}/messages?before_seq&after_seq&limit` | historia według numeru sekwencyjnego | `nexus.chat.read` |
| POST | `/conversations/{id}/messages` | wysłanie (`client_msg_id` = idempotencja, `body`, `reply_to_id`, `attachment_ids`, `mentions`) | `nexus.chat.write` |
| PATCH | `/messages/{id}` | edycja w oknie czasu z konfiguracji (domyślnie 15 min) | `nexus.chat.write` |
| DELETE | `/messages/{id}?scope=me\|all` | usunięcie u siebie albo u wszystkich (nadawca; administrator grupy dla `all`) | `nexus.chat.write` |
| POST | `/conversations/{id}/read` | przesunięcie kursora odczytu (`seq`) | `nexus.chat.write` |
| POST | `/attachments` | przesłanie pliku z urządzenia (`Content-Length` obowiązkowy, `X-Content-Sha256` opcjonalny): kontrola `chat.attachment_max_bytes` (pojedynczy plik; przekroczenie — 429 `limit-planu` z propozycją planu) — zapis strumieniowy do przekazu z równoległym skanem `clamd` (`zINSTREAM`) — wiersz `chat_attachments` (`state = stored`, `expires_at` = +7 dni) | `nexus.chat.write` |
| GET | `/attachments/{id}` | pobranie z przekazu z kontrolą członkostwa, strumieniowo z obsługą `Range`; po pobraniu przez wszystkich odbiorców albo po 7 dniach plik znika (`state = expired`) — 404 `nie-znaleziono` z komunikatem „Plik nie jest już dostępny” | `nexus.chat.read` |
| POST | `/attachments/{id}/save` | „Zapisz w Nexus Cloud”: kopia z przekazu do `/Nexus Chat/Zapisane/` odbiorcy trasą usługową `POST /api/cloud/v1/internal/users/{recipient_sub}/files` (miejsce planu odbiorcy; w Free i przy braku miejsca 429 `limit-planu` z banerem propozycji planu — wtedy zapis na urządzeniu) | `nexus.chat.write` |
| GET | `/users/lookup?address=` | dokładny adres — `sub`, nazwa, awatar przez `POST /api/identity/v1/internal/accounts/lookup`; bez wyszukiwania częściowego, limit zapytań | `nexus.chat.read` |
| GET | `/suggestions?q=` | podpowiedzi z Nexus Contacts: BFF przekazuje token `aud=nexus-contacts` z sesji do `GET /api/contacts/v1/suggestions?context=chat` (`docs/architecture/contacts.md`, rozdział „API REST /api/contacts/v1/”) | sesja (`nexus.contacts.read`) |
| GET, POST, DELETE | `/blocks`, `/blocks/{user_id}` | blokowanie użytkowników | `nexus.chat.write` |
| POST | `/reports` | zgłoszenie nadużycia (`conversation_id`, `message_ids`, `reason`, `comment`) | `nexus.chat.write` |
| GET, PUT | `/settings` | potwierdzenia odczytu, widoczność obecności, kto może pisać | `nexus.chat.write` |
| POST | `/premium-extension-events` | zdarzenie lejka (załącznik „Punkty rozszerzeń Premium”): `{extension_id, kind: "viewed"\|"activated", surface, session_id}` — `chat.premium_extension.viewed` / `.activated` w `event_outbox`; `extension_id` spoza deklaracji — 422 `walidacja` | `nexus.chat.write` |
| GET | `/ws` | WebSocket brokera (rozdział „Protokół brokera WebSocket”) | sesja albo token klienta natywnego |

Kontrola stanu na porcie usługi (`+0`, `+2`): `GET /health/live`, `GET /health/ready?rodzaj=lekka|ciezka` (rozstrzygnięcie 10) — odpowiedź `{skladnik, wersja, kontrole: [{nazwa, ok, ostrzezenie, szczegoly}]}`; kontrole: `postgres`, `valkey` (ulotny), `valkey-events` (szyna), `jwks`, `nexus-cloud` (przy `ok=false` odmowa samych załączników, dlatego ostrzeżenie), `outbox` (najstarszy nieopublikowany wpis > 30 min — `ok=false`), `opoznienie-konsumentow` grupy `chat.events` (> 300 s ostrzeżenie, > 1800 s `ok=false`), `martwe-zdarzenia` (> 0 — ostrzeżenie); 503, gdy którakolwiek `ok=false`. Caddy nie wystawia `/health/*`.

Trasy na porcie wewnętrznym (`+1`, `+3`; tylko `127.0.0.1`, nigdy w Caddy). Zakres `nexus.chat.internal` z listą `x-nexus-clients` na trasie:

| Metoda | Trasa | Opis | Klient |
|---|---|---|---|
| GET | `/api/chat/v1/internal/search-documents/{message_id}?user_id=` | dokument indeksu w formacie `search-contract` (`docs/architecture/search.md` 3.3): treść, rozmowa, nadawca, czas; `user_id` = autor; `acl.groups` = `chat:conversation:<id>` | `nexus-search-service` |
| GET | `/api/chat/v1/internal/search-documents?user_id=&cursor=` | pełna reindeksacja (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Retencja”) | `nexus-search-service` |
| GET | `/api/chat/v1/internal/search-acl-groups?user_id=` i `?cursor=&limit=` | grupy `chat:conversation:<id>` z aktywnymi członkami (`docs/architecture/search.md` 3.3.4) | `nexus-search-service` |
| GET | `/api/chat/v1/internal/notification-previews/{message_id}?user_id=` | podgląd dla centrum powiadomień (kontrakt `docs/adr/0007-notifications.md`): nadawca, początek treści ≤ 120 znaków, `recipient_active` | `nexus-home-service` |
| GET | `/api/chat/v1/internal/reports?state=&cursor=`, `/api/chat/v1/internal/reports/{id}` | kolejka zgłoszeń i zgłoszenie z kopią zgłoszonych wiadomości (`evidence`) | `nexus-platform-service` (panel operatora, `docs/adr/0015-support-and-operations.md`, rozdział „API panelu operatora”, nagłówek `X-Nexus-Operator`) |
| POST | `/api/chat/v1/internal/reports/{id}/resolution` | `{decision, powod, until?}`; `decision` ∈ {`dismiss`, `remove_content`, `mute`, `suspend`}; `mute`/`suspend` zakłada wiersz `chat_sanctions` | `nexus-platform-service` |
| GET | `/metrics` | Prometheus | sieć wewnętrzna |

### 5.2 Protokół brokera WebSocket

Koperta (JSON, jeden obiekt na ramkę): `{"v": 1, "type": "<typ>", "id": "<id korelacji klienta, opcjonalny>", "data": {…}}`. Maksymalny rozmiar ramki od klienta 64 KiB (załączniki idą przez REST, nie przez gniazdo — inaczej niż `MAX_MESSAGE_BYTES = 16 MiB` w `pulpit.py`, gdzie przez gniazdo płyną zrzuty ekranu).

| Kierunek | Typ | Dane | Uwagi |
|---|---|---|---|
| klient — serwer | `hello` | `resume_from` (identyfikator wpisu strumienia skrzynki), `client` (nazwa, wersja); klient natywny dodatkowo `token` | pierwsza ramka, limit 10 s (wzorzec `AUTH_TIMEOUT_SECONDS`); przeglądarka jest uwierzytelniona ciasteczkiem sesji BFF przy `Upgrade` (kontrola `Origin`); token nigdy w adresie URL |
| serwer — klient | `ready` | `connection_id`, `session_resumed: bool`, `heartbeat_s: 25` | po `hello` |
| klient — serwer | `send` | `conversation_id`, `client_msg_id`, `body`, `reply_to_id`, `attachment_ids`, `mentions` | ta sama funkcja co POST `/messages` |
| serwer — klient | `ack` | `client_msg_id`, `message_id`, `seq` | potwierdzenie zapisu w PostgreSQL |
| serwer — klient | `event` | `stream_id`, `kind` (`message.sent`, `message.edited`, `message.deleted`, `member.added`, `member.removed`, `conversation.updated`, `receipt.updated`), `conversation_id`, `seq`, `payload` | każde zdarzenie z `stream_id` do wznowienia; nazwy `kind` są lokalne dla protokołu i nie są typami szyny `docs/adr/0004-shared-data-and-sync.md` |
| klient — serwer | `read` | `conversation_id`, `seq` | kursor odczytu |
| obie strony | `typing` | `conversation_id`, `state` | ulotne, bez zapisu i bez wznowienia |
| serwer — klient | `presence` | `user_id`, `state` (`online`, `away`, `offline`), `last_seen_at` | tylko dla osób ze wspólną rozmową i włączoną widocznością |
| klient — serwer | `ping` / serwer — klient `pong` | — | co 25 s; brak `ping` przez 60 s — zamknięcie 4408 |
| klient — serwer | `reauth` | `token` | tylko klient natywny: odświeżenie tokenu przed wygaśnięciem (w przeglądarce tokeny odświeża BFF); serwer co 60 s sprawdza ważność sesji (pakiet `nexus-identity-client`: wpis `identity:cofniete:<sid>`, `docs/architecture/identity.md` krok 7) i reaguje na `identity.session.revoked` / `identity.device.revoked` (wzorzec `REVALIDATE_SECONDS`) |
| serwer — klient | `resync_required` | `reason` (`stream_trimmed`, `stream_lost`) | klient przechodzi na synchronizację REST |
| serwer — klient | `error` | `code`, `detail` | błąd ramki, połączenie zostaje |

Kody zamknięcia: `4401` brak sesji albo nieważny token (jak w `pulpit.py`), `4403` konto zawieszone w czacie albo w trakcie usuwania, `4408` brak `ping`, `4413` za duża ramka, `4429` przekroczony limit ramek, `1013` przeciążenie (przepełniona kolejka wysyłki), `1012` restart procesu (klient łączy się ponownie natychmiast, z losowym opóźnieniem 0–2 s).

### 5.3 Wiele procesów, Valkey jako szyna procesów brokera, wznowienie, numeracja

Dwie instancje Valkey o różnej roli (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Valkey — podział ról”, `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Usługi wspólne (w posiadaniu platforma)”):

| Instancja | Jednostka | Trwałość | Użytkownik ACL czatu | Co leży | Uzasadnienie |
|---|---|---|---|---|---|
| ulotna (pamięć podręczna, pub/sub, limity) | `danaco-nexus-valkey` (obecna, `save ""`, `appendonly no`, ACL z rejestru, krok „Valkey z ACL na środowisko”) | brak | `nexus_chat`: klucze `~chat:*`, kanały `&chat.*`, `+@all -@admin -@dangerous` (konwencja `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Repozytorium i moduły nexus-platform (część eksploatacyjna)”) | `chat:inbox:{sub}`, kanały `chat.wake.{sub}`, `chat:presence:{sub}`, `chat:typing:{conversation_id}`, `chat:rl:{sub}:{rodzaj}` | strumienie skrzynek są **odtwarzalne** z PostgreSQL (`resync_required` + REST); `docs/adr/0004-shared-data-and-sync.md`, rozdział „Valkey — podział ról” dopuszcza na tej instancji dane, których utrata nie zmienia stanu użytkownika |
| szyna zdarzeń między aplikacjami | `danaco-nexus-valkey-events` (nowa, AOF `everysec`, `noeviction`, tylko gniazdo — `docs/adr/0004-shared-data-and-sync.md`, rozdział „Instancje i środowiska”, krok „Instancje szyny”) | AOF | `nexus_chat` (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Instancje i środowiska” v2 przyjmuje konwencję `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”): `+xadd` do `nexus:events:chat` i `nexus:events:dead:chat.events`; `+xreadgroup +xack +xautoclaim +xpending +xinfo +xgroup\|createconsumer` do strumieni czytanych przez grupę `chat.events` (rozdział „Zdarzenia publikowane i konsumowane”); lista generowana `nexus-events acl --rejestr` | `nexus:events:chat` (publikacja), grupa `chat.events` na `nexus:events:identity`, `nexus:events:billing`, `nexus:events:cloud` | zdarzenia muszą przetrwać restart (Search, centrum powiadomień, cykl życia konta) |

```
klient A ──WS──┐                                  ┌──WS── klient B (proces 2)
               ▼                                  │
   danaco-nexus-chat@1 ──INSERT + seq + event_outbox─► PostgreSQL nexus_chat (prawda)
               │                                          │
               │                                          └─ przekaźnik outboksu ─XADD─► nexus:events:chat (valkey-events)
               ├─XADD chat:inbox:{sub} (każdy członek, MAXLEN ~ 2000, czas życia 7 dni)      (valkey ulotny)
               └─PUBLISH chat.wake.{sub} ─────► danaco-nexus-chat@2 ──XREAD od ostatniego stream_id──► klient B
```

| Mechanizm | Rozwiązanie | Uzasadnienie |
|---|---|---|
| Numeracja sekwencyjna | w jednej transakcji: `UPDATE chat_conversations SET last_seq = last_seq + 1 WHERE id = :id RETURNING last_seq`, potem `INSERT chat_messages(seq = last_seq)` i `INSERT event_outbox` (`chat.message.created`); unikalność `(conversation_id, seq)` | numeracja bez luk i bez powtórzeń w obrębie rozmowy; blokada wiersza rozmowy szereguje tylko wiadomości tej samej rozmowy; zdarzenie nie zginie przy awarii po zatwierdzeniu (outbox `docs/adr/0004-shared-data-and-sync.md`, rozdział „Publikacja: event_outbox”) |
| Idempotencja | unikalność `(sender_id, client_msg_id)`; ponowne `send` po zerwaniu zwraca ten sam `ack` | brak duplikatów przy ponowieniu z kolejki offline klienta (reguła `docs/adr/0004-shared-data-and-sync.md`, rozdział „Reguły offline i konfliktów”, dla czatu) |
| Rozsyłanie na żywo | po zatwierdzeniu transakcji: `XADD chat:inbox:{sub}` dla każdego aktywnego członka (potok Valkey) i `PUBLISH chat.wake.{sub}` | proces trzymający połączenie odbiorcy budzi się z pub/sub (wzorzec `events.py`) i czyta strumień od ostatniego wysłanego `stream_id`; pub/sub wewnątrz aplikacji dopuszcza `docs/adr/0004-shared-data-and-sync.md`, rozdział „Architektura” |
| Wznowienie | klient pamięta ostatni `stream_id`; `hello.resume_from` — proces czyta `XRANGE` od tego miejsca; gdy wpis został przycięty albo strumień zniknął po restarcie Valkey — `resync_required` i REST `GET /conversations?updated_since=` + `GET /messages?after_seq=` | Valkey ulotny nie jest źródłem prawdy (restarty z audytu 06); utrata strumienia kosztuje jedną synchronizację REST, nie utratę wiadomości |
| Wykrywanie luk | klient pilnuje ciągłości `seq` w każdej rozmowie; luka — `GET /messages?after_seq=` | druga, niezależna gwarancja kompletności |
| Wiele urządzeń | każde połączenie czyta ten sam strumień skrzynki z własnym `stream_id`; nowe połączenie tego samego urządzenia nie zamyka innych urządzeń | inaczej niż `CLOSE_REPLACED` w `pulpit.py`, gdzie jeden komputer = jedno połączenie |
| Przeciwciśnienie | kolejka wysyłki na połączenie do 1000 ramek; przepełnienie — zamknięcie `1013`, klient wznawia od `stream_id` | wolny klient nie zatrzymuje procesu |
| Rozkład obciążenia | Caddy `reverse_proxy` na instancje `danaco-nexus-chat@1..N`, `lb_policy least_conn`, kontrola zdrowia `/health/ready`; bez sesji przyklejonych | stan połączenia odtwarzalny z Valkey i PostgreSQL |
| Restart procesu | `SIGTERM` — ramka zamknięcia `1012` do wszystkich klientów, opróżnienie kolejek do 5 s | wydanie bez utraty zdarzeń |
| Brak Valkey ulotnego | broker WebSocket przechodzi na odpytywanie `GET /messages?after_seq` co 2 s przez klienta (`resync_required` z `reason = stream_lost`); zapis wiadomości działa | wzorzec zapasowego odpytywania z `events.py` |
| Brak Valkey szyny | zapis wiadomości działa, zdarzenia czekają w `event_outbox` (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Architektura”); `/health/ready` zgłasza degradację, nie awarię | brak cichego przejścia na pub/sub (`docs/adr/0004-shared-data-and-sync.md`) |

### 5.4 Zdarzenia publikowane i konsumowane (szyna `docs/adr/0004-shared-data-and-sync.md`)

Koperta (rozstrzygnięcie 1): `id` (UUIDv7), `type`, `source`, `subject`, `time`, `data_version`, `request_id`, `data`; identyfikator obiektu w `data.object_id`. `source` = `nexus-chat/api` (wzorzec `^nexus-[a-z0-9-]+/[a-z0-9-]+$`; zdarzenia zadań okresowych: `nexus-chat/retention`). Publikacja wyłącznie przez `event_outbox` w transakcji zmiany (DDL `docs/adr/0004-shared-data-and-sync.md`, rozdział „Publikacja: event_outbox”), strumień `nexus:events:chat`. Zdarzenia nie niosą treści wiadomości, tytułów rozmów, nazw plików ani adresów. Każdy typ zostaje wpisany do rejestru `nexus-platform/contracts/zdarzenia/registry.json` (krok „Zdarzenia, rejestr, dokumenty dla Search i podglądy powiadomień”) z `content_class` i listą grup konsumentów.

**Publikowane**:

| Typ | `subject` / `data.object_id` | `data` | `content_class` | Konsumenci (grupy) | Krok |
|---|---|---|---|---|---|
| `chat.conversation.created` | twórca / `conversation_id` | `kind`, `member_ids[]` | `ids` | `search.indexer` | krok „Zdarzenia, rejestr, dokumenty dla Search i podglądy powiadomień” |
| `chat.member.added` | dodany / `conversation_id` | `added_by`, `role` | `ids` | `search.indexer`, `home.notifier` | krok „Zdarzenia, rejestr, dokumenty dla Search i podglądy powiadomień” |
| `chat.member.removed` | usunięty / `conversation_id` | `reason` (`left`, `removed`, `account_deleted`) | `ids` | `search.indexer` | krok „Zdarzenia, rejestr, dokumenty dla Search i podglądy powiadomień” |
| `chat.conversation.read` | czytający / `conversation_id` | `seq` (nowy `last_read_seq`) | `ids` | `home.notifier` (wycofanie powiadomień) | krok „Odczyt, obecność, pisze…” — najwyżej raz na 5 s na parę (użytkownik, rozmowa), tylko gdy istnieje nieprzeczytane powiadomienie (znacznik `chat:notified:{sub}:{conversation_id}`) |
| `chat.message.created` | nadawca / `message_id` | `conversation_id`, `seq`, `kind` (`text`, `attachment`), `has_attachments`, `recipient_ids[]` (aktywni członkowie bez nadawcy, bez wyciszonych do `muted_until`, bez `notify_level = none`, bez blokujących nadawcę), `mention_ids[]` (tylko odbiorcy z `notify_level` ≠ `none`), `is_request` (bool) | `ids` | `home.notifier`, `search.indexer` | krok „API wiadomości i numeracja”; przy limicie grupy 50 lista ≤ 49 UUID (ok. 1,9 KiB) mieści się w limicie koperty 8 KiB; podniesienie limitu powyżej 150 wymaga przeniesienia listy do trasy podglądu |
| `chat.message.edited` | nadawca / `message_id` | `conversation_id`, `seq` | `ids` | `search.indexer` | krok „API wiadomości i numeracja” |
| `chat.message.deleted` | nadawca / `message_id` | `conversation_id`, `scope` (`all`) | `ids` | `search.indexer`, `home.notifier` (wycofanie niewyświetlonego powiadomienia) | krok „API wiadomości i numeracja” |
| `chat.request.created` | adresat / `conversation_id` | `from_user_id` | `ids` | `home.notifier` | krok „API rozmów i członków” |
| `chat.report.created` | zgłaszający / `report_id` | `reason` | `ids` | `platform.support` (kolejka zgłoszeń, `docs/adr/0015-support-and-operations.md`, rozdział „Wejścia i przebieg”) | krok „Moderacja i ochrona przed spamem” |
| `chat.premium_extension.viewed` / `.activated` | użytkownik / — | `extension_id`, `kind`, `surface`, `session_id` | `ids` | `billing.funnel` | krok „Punkty rozszerzeń Premium” |

**Konsumowane** (grupa `chat.events`; idempotencja przez `processed_events`, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Konsumpcja i idempotencja”):

| Typ | Strumień | Grupa | Reakcja |
|---|---|---|---|
| `identity.account.deleted` | `nexus:events:identity` | `chat.events` | procedura z rozdziału „Usuwanie konta”, potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/chat` ≤ 15 min |
| `identity.account.export_requested` | `nexus:events:identity` | `chat.events` | część eksportu (rozdział „Eksport danych”), `PUT /api/identity/v1/internal/exports/{export_id}/parts/chat` |
| `identity.session.revoked`, `identity.device.revoked` | `nexus:events:identity` | `chat.events` | zamknięcie połączeń tej sesji lub urządzenia kodem 4401 w ≤ 60 s |
| `identity.account.disabled` | `nexus:events:identity` | `chat.events` | zamknięcie wszystkich połączeń konta (4403), odrzucanie żądań do czasu `identity.account.enabled` |
| `billing.entitlements.changed` | `nexus:events:billing` | `chat.events` | odświeżenie limitów (`chat.group_members`, `chat.attachment_max_bytes`) w pamięci podręcznej biblioteki `nexus-entitlements` (krok „Biblioteka nexus-entitlements”) |

Koordynatorem usunięcia jest `nexus-identity`: publikuje `identity.account.deleted` (konto zablokowane), składnik usuwa dane jako konsument w swojej grupie `chat.events` i potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/chat`; po komplecie potwierdzeń `nexus-identity` publikuje `identity.account.purged` (rozstrzygnięcie 4). Pliki załączników usuwa `nexus-cloud` razem z kontem Nextcloud nadawcy.

### 5.5 Zakresy OIDC i klienci

| Klient | Rodzaj | Zakresy | Odbiorcy | Do czego |
|---|---|---|---|---|
| `nexus-chat-web` | poufny BFF (`docs/architecture/identity.md` A.4.5) | `openid profile nexus.chat nexus.contacts.read` | `nexus-chat`, `nexus-contacts` | aplikacja web; podpowiedzi rozmówców |
| klienci natywni (`docs/architecture/ai.md`, rozwiązanie `docs/adr/0009-mobile-and-desktop-clients.md`) | publiczni, PKCE | `nexus.chat` | `nexus-chat` | REST i WebSocket z tokenem w `hello` |
| `nexus-chat-service` | usługa, `client_credentials`, `private_key_jwt` | `nexus.identity.internal` (lookup kont, potwierdzenia usunięcia, części eksportu), `nexus.billing.internal` (migawka uprawnień), `nexus.cloud.internal` (zapis kopii w `/Nexus Chat/Zapisane/` odbiorcy`), `nexus.home.internal` (kontekst powłoki) | `nexus-identity`, `nexus-billing`, `nexus-cloud`, `nexus-home` | wywołania usługowe |
| `nexus-search-service`, `nexus-home-service`, `nexus-platform-service` | usługi | `nexus.chat.internal` (lista `x-nexus-clients` na trasie) | `nexus-chat` | trasy wewnętrzne z rozdziału „API REST /api/chat/v1/” |

Aplikacja nigdy nie żąda `nexus.agent` (`check-extensions`, zadanie `free-no-ai`).

## 6. Model danych

Magazyn prawdy: PostgreSQL (klaster produkcji `danaco-nexus-2-postgres-production`, port 5436; przedsionki klaster 5434 — `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Usługi wspólne (w posiadaniu platforma)”), baza `nexus_chat`, role `nexus_chat_app` i `nexus_chat_migrator` bez superużytkownika (krok „Klaster PostgreSQL przedsionków 5434 i role per składnik i środowisko (konwencja środowisk)”, wniosek z audytu 06). Załączniki: przekaz w katalogu danych z terminem 7 dni (rozdział „Załączniki — decyzja: przekaz z urządzenia na urządzenie (decyzja właściciela 04.10.2026)”). Valkey: wyłącznie dostarczanie, obecność, limity (rozdział „Klucze Valkey”).

| Tabela | Klucz | Kolumny | Indeksy i ograniczenia |
|---|---|---|---|
| `chat_conversations` | `id` UUIDv7 | `kind` (`direct`, `group`; zarezerwowane `direct_encrypted` — rozdział „Decyzja: szyfrowanie end-to-end”, wariant „Opcjonalne „rozmowy szyfrowane” 1:1 (MLS), obok zwykłych”), `title`, `avatar_attachment_id`, `created_by`, `created_at`, `last_seq` bigint, `last_message_at`, `direct_key` (posortowana para `sub` dla `direct`), `closed_at`, `version` (ETag) | `UNIQUE (direct_key)`; indeks `(last_message_at)` |
| `chat_members` | `(conversation_id, user_id)` | `role` (`owner`, `admin`, `member`), `state` (`active`, `request`, `left`, `removed`), `joined_at`, `left_at`, `first_visible_seq` (historia widoczna od dołączenia), `muted_until`, `notify_level` (`all`, `mentions`, `none`), `archived_at`, `hidden_at` | indeks `(user_id, state)` |
| `chat_messages` | `id` UUIDv7 | `conversation_id`, `seq` bigint, `sender_id`, `client_msg_id` UUID, `kind` (`text`, `attachment`, `system`), `body` (do 4000 znaków), `reply_to_id`, `mentions` uuid[], `created_at`, `edited_at`, `deleted_at` (nagrobek: `body` czyszczone przy usunięciu), `sender_deleted` bool (konto usunięte) | `UNIQUE (conversation_id, seq)`, `UNIQUE (sender_id, client_msg_id)` |
| `chat_attachments` | `id` UUIDv7 | `message_id`, `owner_id`, `storage_key` (ścieżka w przekazie), `name`, `mime`, `size_bytes`, `sha256`, `state` (`stored`, `attached`, `expired`, `deleted`), `expires_at`, `downloaded_by` uuid[], `created_at`, `deleted_at` | indeks `(state, expires_at)` dla wygaszania; indeks `message_id` |
| `chat_read_cursors` | `(conversation_id, user_id)` | `last_read_seq`, `last_delivered_seq`, `updated_at` | — |
| `chat_user_settings` | `user_id` | `read_receipts` bool, `presence_visible` bool, `last_seen_visible` bool, `who_can_message` (`contacts_and_requests`, `contacts_only`) | — |
| `chat_blocks` | `(blocker_id, blocked_id)` | `created_at` | indeks `(blocked_id)` |
| `chat_reports` | `id` UUIDv7 | `reporter_id` (NULL po usunięciu konta zgłaszającego), `reported_user_id`, `conversation_id`, `message_ids` uuid[], `reason` (`spam`, `harassment`, `illegal`, `other`), `comment`, `evidence` jsonb (kopia zgłoszonych wiadomości w chwili zgłoszenia), `state` (`open`, `actioned`, `dismissed`), `created_at`, `resolved_by`, `resolved_at` | indeks `(state, created_at)` |
| `chat_sanctions` | `id` UUIDv7 | `user_id`, `kind` (`mute`, `suspend`), `until`, `reason`, `report_id`, `created_by` (`sub` operatora z `X-Nexus-Operator`), `created_at` | indeks `(user_id, until)` |
| `chat_lifecycle_runs` | `(kind, run_id)` | `kind` (`deletion`, `export`), `run_id` (`deletion_id` / `export_id`), `user_id`, `state`, `counts` jsonb, `completed_at` | — (idempotentne potwierdzenia, załącznik „Usunięcie konta i eksport danych”) |
| `event_outbox` | `id` | DDL `docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja” bez zmian (`stream`, `envelope`, `created_at`, `published_at`, `attempts`, `last_error`) | `event_outbox_pending` |
| `processed_events` | `(group_name, event_id)` | `processed_at` (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Konsumpcja i idempotencja”) | czyszczenie po 8 dniach |

Liczba nieprzeczytanych: `count(*) FROM chat_messages WHERE conversation_id = :c AND seq > :last_read_seq AND sender_id <> :me AND deleted_at IS NULL` po indeksie `(conversation_id, seq)`.

### 6.1 Załączniki — decyzja: przekaz z urządzenia na urządzenie (decyzja właściciela 04.10.2026)

| Wariant | Opis | Ocena |
|---|---|---|
| Nexus Cloud nadawcy | plik zapisywany w `/Nexus Chat/` konta Nextcloud nadawcy | odrzucony 04.10.2026: konto Free nie ma miejsca na pliki, a załącznik nie powinien zajmować miejsca w chmurze |
| **Przekaz** | plik przesłany z urządzenia nadawcy czeka w katalogu danych `nexus-chat` na pobranie przez odbiorców (najwyżej 7 dni), skan `clamd`, bez licznika miejsca; odbiorca zapisuje plik na urządzeniu albo w swoim Nexus Cloud | **wybrany** — decyzja właściciela: „to nie jest wysyłane z chmury do chmury, tylko z urządzenia na urządzenie” |

Limit: pojedynczy plik do `chat.attachment_max_bytes` (Free 10 MB, plany płatne 100 MB; `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”); liczba plików nie jest limitowana planem (ochrona przed nadużyciem: 60 plików na godzinę na konto, 429 `zbyt-wiele-zadan`).

Przebieg:

| Nr | Działanie | Odpowiedź przy błędzie |
|---|---|---|
| 1 | klient: `POST /api/chat/v1/attachments` z `Content-Length`; `nexus-chat` sprawdza `chat.attachment_max_bytes` z `nexus-entitlements` | 429 `limit-planu` (`limit_name=chat.attachment_max_bytes`, `upgrade_url`) — baner z propozycją planu |
| 2 | zapis strumieniowy do `przekaz/<yyyy>/<mm>/<attachment_id>` (pliki 0600, właściciel `nexus-chat`) z równoległym skanem `clamd` (`zINSTREAM`, ten sam demon co `nexus-cloud`) | plik zainfekowany — 422 `walidacja` („Plik zawiera złośliwe oprogramowanie”), plik usunięty od razu; `clamd` niedostępny — 503 `usluga-niedostepna` z `Retry-After: 30` — wiadomości tekstowe działają |
| 3 | wiersz `chat_attachments` (`state = stored`, `expires_at` = teraz + 7 dni) | — |
| 4 | wysłanie wiadomości z `attachment_ids` — `state = attached` | — |
| 5 | odbiorca: `GET /api/chat/v1/attachments/{id}` — kontrola członkostwa — strumień z przekazu (`Range`); zapis `downloaded_by` | stan `expired` albo `deleted` — 404 „Plik nie jest już dostępny”; nie-członek — 404 |
| 6 | „Zapisz w Nexus Cloud” u odbiorcy: `POST /api/chat/v1/attachments/{id}/save` | kopia trasą usługową Cloud do `/Nexus Chat/Zapisane/` odbiorcy; w Free albo bez miejsca 429 `limit-planu` z propozycją planu (aplikacja proponuje zapis na urządzeniu) |
| 7 | wygaszenie: proces roboczy `nexus-chat` co 15 min usuwa pliki, które pobrali wszyscy aktywni odbiorcy, i wszystkie po `expires_at` — `state = expired`; usunięcie wiadomości u wszystkich — plik usunięty od razu | — |

Załącznik nie należy do żadnego magazynu konta: usunięcie konta nadawcy usuwa jego pliki z przekazu (konsument `identity.account.deleted`, krok 3 procedury rozdz. 7); eksport konta zawiera wyłącznie pliki jeszcze obecne w przekazu (część `chat`). Kopie zapisane przez odbiorcę należą do odbiorcy (Nexus Cloud).

### 6.2 Klucze Valkey

| Klucz | Instancja | Typ | Czas życia | Rola |
|---|---|---|---|---|
| `chat:inbox:{sub}` | ulotna `danaco-nexus-valkey` | strumień, `MAXLEN ~ 2000` | 7 dni bez aktywności | wznowienie połączeń |
| `chat.wake.{sub}` | ulotna | kanał pub/sub | — | budzenie procesu brokera |
| `chat:presence:{sub}` | ulotna | hash `{connection_id: last_ping}` | 90 s (wzorzec `ONLINE_STALE_SECONDS`) | obecność; centrum powiadomień zna ją wyłącznie z pola `recipient_active` trasy podglądu |
| `chat:typing:{conversation_id}` | ulotna | hash | 8 s | „pisze…” |
| `chat:rl:{sub}:{rodzaj}` | ulotna | licznik okna | długość okna | limity antyspamowe |
| `chat:notified:{sub}:{conversation_id}` | ulotna | znacznik | 7 dni | warunek publikacji `chat.conversation.read` |
| `chat:session:{id}` | ulotna | hash | czas życia sesji BFF | sesja serwerowa z tokenami (utrata = ponowne logowanie) |
| `nexus:events:chat` | szyna `danaco-nexus-valkey-events` | strumień | 7 dni (`MINID ~`, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Retencja”) | publikacja zdarzeń `chat.*` |

## 7. Punkty rozszerzeń Premium (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”)

W kotwicy aplikacja umieszcza wyłącznie komponent `ExtensionSlot` z `@nexus/design-shell` (krok „@nexus/design-shell”); widoczność ustala powłoka z kontekstu powłoki. W Free `hidden` nie tworzy węzła DOM, `teaser` renderuje zaślepkę z `data-testid` = `place.trigger`; pokazanie wysyła `kind: "viewed"`, kliknięcie `kind: "activated"` do `POST /api/chat/v1/premium-extension-events` i przenosi na `{home}/premium?from=<extension_id>`; żadnego żądania do usług Premium. Źródłem prawdy jest `extensions/premium.json` (w artefakcie `meta/premium-extensions.json`).

| `id` | `place` (`view`, `placement`, `anchor`) | `action` | `data` | `required_scopes` | `free_behavior` | `premium_provider` | Etykieta |
|---|---|---|---|---|---|---|---|
| `chat.thread.summarize` | `thread`, `context_menu`, `thread-header.menu` | `summarize` | `conversation_id` (`uuid`, wymagane), `since_seq` (`integer`, od `last_read_seq`) | `nexus.agent`, `nexus.chat.read` | `teaser` | `agent` | „Podsumuj nieprzeczytane” |
| `chat.message.translate` | `thread`, `context_menu`, `message.menu` | `translate` | `message_id` (`uuid`, wymagane), `target_language` (`enum`, wymagane, z profilu) | `nexus.agent`, `nexus.chat.read` | `teaser` | `ai` | „Przetłumacz” |
| `chat.compose.draft_assist` | `thread`, `toolbar`, `composer.toolbar` | `draft_assist` | `conversation_id` (`uuid`, wymagane), `since_seq` (`integer`) | `nexus.agent`, `nexus.chat.write` | `hidden` | `agent` | „Pomóż napisać” |
| `chat.conversation.ask_agent` | `thread`, `toolbar`, `thread-header.actions` | `ask_agent` | `conversation_id` (`uuid`, wymagane) | `nexus.agent`, `nexus.chat.read` | `hidden` | `agent` | „Zapytaj Agenta Nexus o tę rozmowę” |

Wspólne pola: `place.surface = "web"`, `place.route = "/c/:conversation_id"`, `user_input: false`, `status: "planned"`, `title_key` = `premium.<id>`, `place.trigger` = `premium-<id z myślnikami>`. Test warstwy 4 otwiera rozmowę wzorcową z danych testowych (`tests/e2e/fixtures/premium.ts`). Treść z rozmowy grupowej trafia do agenta tylko dla członka z Premium i tylko z wiadomości widocznych dla niego (`first_visible_seq`); agent czyta ją przez API czatu tokenem z wymiany (krok „Wymiana tokenu RFC 8693”), dostęp zapisuje dziennik dostępu agenta (`docs/architecture/memory.md`).

Fragment deklaracji:

```json
{
  "schema_version": 1,
  "app": "chat",
  "extensions": [
    {
      "id": "chat.thread.summarize",
      "app": "chat",
      "place": {
        "surface": "web",
        "view": "thread",
        "anchor": "thread-header.menu",
        "placement": "context_menu",
        "route": "/c/:conversation_id",
        "trigger": "premium-chat-thread-summarize"
      },
      "action": "summarize",
      "title_key": "premium.chat.thread.summarize",
      "data": [
        {
          "name": "conversation_id",
          "type": "uuid",
          "required": true
        },
        {
          "name": "since_seq",
          "type": "integer",
          "required": false
        }
      ],
      "user_input": false,
      "required_scopes": [
        "nexus.agent",
        "nexus.chat.read"
      ],
      "free_behavior": "teaser",
      "funnel": {
        "viewed": "chat.premium_extension.viewed",
        "activated": "chat.premium_extension.activated"
      },
      "premium_provider": "agent",
      "status": "planned"
    }
  ]
}
```

## 8. Bezpieczeństwo, moderacja, retencja i limity Free

| Obszar | Rozwiązanie |
|---|---|
| Izolacja | każde zapytanie filtruje po członkostwie `active`; rozmowa nie-członka — 404 (zasada „404 zamiast 403”, `docs/adr/0013-security-and-gdpr.md`) |
| Nieznajomi | pierwsza wiadomość od osoby spoza Nexus Contacts adresata tworzy członkostwo `request`; do akceptacji: brak załączników, brak potwierdzeń odczytu, brak obecności, tylko jedna wiadomość; `who_can_message = contacts_only` odrzuca prośbę (bez ujawnienia nadawcy, że jest odrzucona) |
| Blokady | blokada ukrywa obecność i odczyt, odrzuca nowe wiadomości 1:1, w grupach wiadomości zablokowanego są zwinięte u blokującego, blokujący nie jest odbiorcą powiadomień o wiadomościach zablokowanego (`recipient_ids`) |
| Limity antyspamowe (wartości z konfiguracji i katalogu uprawnień, nie w kodzie) | wiadomości na minutę na konto; nowe rozmowy z nieznajomymi na dobę; konto młodsze niż 24 h ze ścisłymi limitami; liczba odnośników w wiadomości; ten sam tekst do wielu rozmów w krótkim czasie — wyciszenie czasowe i zgłoszenie do operatora; `users/lookup` z limitem zapytań na konto i adres IP (bez wyliczania kont); przekroczenie — 429 `zbyt-wiele-zadan` z `Retry-After` |
| Bez AI w moderacji | wyłącznie reguły i liczniki; żadnych klasyfikatorów modelowych |
| Zgłoszenia | `chat_reports` z kopią zgłoszonych wiadomości; zdarzenie `chat.report.created` (grupa `platform.support`); kolejka i rozstrzygnięcia w panelu operatora przez trasy `/api/chat/v1/internal/reports*` (`docs/adr/0015-support-and-operations.md`, rozdział „API panelu operatora”, uprawnienia `chat.reports.read`, `chat.reports.resolve`); rozstrzygnięcie z uzasadnieniem dla zgłaszającego (wymogi prawne zgłaszania treści nielegalnych — `docs/adr/0013-security-and-gdpr.md`) |
| Retencja | wiadomości bez limitu czasu do usunięcia przez użytkownika; usunięcie — `body` czyszczone od razu, nagrobek usuwany po 30 dniach; usunięcie „u siebie” = ukrycie; rozmowa bez aktywnych członków — usunięcie po 30 dniach (z załącznikami); nieprzypięte załączniki 24 h; strumienie Valkey 7 dni; zgłoszenia 180 dni od rozstrzygnięcia; sankcje do wygaśnięcia + 180 dni; `event_outbox` 7 dni, `processed_events` 8 dni |
| Limity Free (z API uprawnień `nexus-billing`, biblioteka `nexus-entitlements`) | `chat.group_members` (50), `chat.attachment_max_bytes` (10 MB na plik w Free, 100 MB w planach płatnych); załączniki i tekst wiadomości nie liczą się do miejsca planu (przekaz, rozdział „Załączniki — decyzja: przekaz z urządzenia na urządzenie (decyzja właściciela 04.10.2026)”) |
| Załączniki | przekaz z terminem 7 dni (rozdział „Załączniki — decyzja: przekaz z urządzenia na urządzenie (decyzja właściciela 04.10.2026)”); pobranie wyłącznie przez `GET /attachments/{id}` z kontrolą członkostwa i nagłówkami `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff`; skan antywirusowy `clamd` przy przyjęciu; przekroczenie przestrzeni — 429 `limit-planu` |
| Valkey | użytkownik ACL `nexus_chat` na instancji ulotnej (klucze `chat:*`, kanały `chat.*`) i `nexus-chat` na instancji szyny (tylko `XADD nexus:events:chat` i grupy czatu) — krok „Valkey z ACL na środowisko”, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Instancje i środowiska”; naprawa z audytu 06 |
| Sekrety | dane dostępowe do PostgreSQL i dwóch instancji Valkey, klucz prywatny klientów `nexus-chat-web` i `nexus-chat-service` (`private_key_jwt`), klucz sesji BFF, klucz HMAC kursorów; pliki przez `LoadCredential` (krok „Sekrety”) |

### 8.1 Usuwanie konta (załącznik „Usunięcie konta i eksport danych”)

| Krok | Działanie (grupa `chat.events`, zdarzenie `identity.account.deleted`) |
|---|---|
| 1 | wpis `chat_lifecycle_runs (deletion, deletion_id)`; ponowne zdarzenie z tym samym `deletion_id` — to samo potwierdzenie |
| 2 | zamknięcie połączeń konta (4403), dalsze żądania z tym `sub` — 401 `konto-nieaktywne` |
| 3 | wiadomości autora: `body` wyczyszczone, `sender_deleted = true` (w rozmowach grupowych widoczne jako „Wiadomość usunięta — konto usunięte”); załączniki autora: pliki usunięte z przekazu, wiersze `deleted`; rozmowy `direct` z usuniętym kontem: członkostwo usunięte, rozmowa zamknięta |
| 4 | członkostwa (`chat.member.removed` z `reason = account_deleted`), kursory, ustawienia, blokady (w obu kierunkach) usunięte; `chat_reports.reporter_id` = NULL; sankcje usunięte |
| 5 | — (załączniki należą do składowej `cloud` nadawcy; czat nie raportuje zużycia) |
| 6 | `POST /api/identity/v1/internal/deletions/{sub}/receipts/chat` z `{"deletion_id", "result": "deleted"}` (także dla konta nieznanego) w ≤ 15 min; przy niedostępnej bazie — brak `XACK`, ponowienie, bez potwierdzenia, dopóki dane istnieją |

### 8.2 Eksport danych (załącznik „Usunięcie konta i eksport danych”)

Po `identity.account.export_requested` czat buduje część `chat`: ZIP z `README.txt` (opis pól) i `conversations.json` (rozmowy, w których użytkownik uczestniczy, z wiadomościami widocznymi dla niego od `first_visible_seq`, nadawcy jako `sub` i nazwa wyświetlana; własne pliki załączników jeszcze obecne w przekazie dołączone do części `chat`). Część przesyła strumieniowo `PUT /api/identity/v1/internal/exports/{export_id}/parts/chat` z nagłówkiem `Repr-Digest: sha-256=:<base64>:` (RFC 9530); 201 przy przyjęciu, powtórzenie z tym samym skrótem — 200. Konto bez rozmów — ZIP z samym `README.txt`.

## 9. Zależności

| Składnik | Kierunek | Interfejs | Kroki Chat | Charakter |
|---|---|---|---|---|
| `tozsamosc` (`nexus-identity`) | korzysta z | JWKS i `nexus-identity-client` (krok „Pakiety klienckie nexus-identity-client i @nexus/identity-client”), rejestr klientów `nexus-chat-web`, `nexus-chat-service` i zakresu `nexus.chat.internal` (krok „Rejestr klientów i serwerów zasobów w bazie”), `POST /api/identity/v1/internal/accounts/lookup`, zdarzenia `identity.session.revoked`, `identity.device.revoked`, `identity.account.disabled`, koordynator usunięcia i eksportu (krok „Procedura usunięcia konta”), wymiana tokenu dla Premium (krok „Wymiana tokenu RFC 8693”) | krok „BFF, uwierzytelnienie i zakresy”, krok „API rozmów i członków”, krok „Cykl życia konta: usuwanie i eksport, retencja”, krok „Punkty rozszerzeń Premium” | twarda |
| `platnosci` (`nexus-billing`) | korzysta z | API uprawnień i `nexus-entitlements` (krok „API uprawnień”, krok „Biblioteka nexus-entitlements”), zdarzenia `billing.entitlements.changed`, `billing.usage.threshold_reached` (krok „Zdarzenia, integracja z entitlements i usuwanie konta”) | krok „API rozmów i członków”, krok „Załączniki jako przekaz (decyzja właściciela 04.10.2026)” | twarda |
| `platforma` — część „Usługi serwera, środowiska, izolacja, panel operatora” | korzysta z | role PostgreSQL (krok „Klaster PostgreSQL przedsionków 5434 i role per składnik i środowisko (konwencja środowisk)”), Valkey z ACL (krok „Valkey z ACL na środowisko”), Caddy (krok „Caddy: jedno źródło”), sekrety (krok „Sekrety”), `doctor` (krok „doctor/: kontrole platformy”), miejsce składnika (krok „Miejsca dla aplikacji Free i usług Premium”) | krok „Model danych i migracje”, krok „Broker WebSocket na wielu procesach”, krok „Wdrożenie i dane do runbooka” | twarda |
| `platforma` — część „Potok repozytoriów i wydań, budowa główna” | korzysta z | szablon i kontrola jakości (krok „Szkielet repozytorium”), przedsionek repozytorium (krok „Przedsionek repozytorium”), produkcja wewnętrzna (krok „Promocja do produkcji wewnętrznej”), budowa główna i przedsionek ekosystemu (krok „Budowa główna”, krok „Przedsionek ekosystemu test.danaco-nexus.pl”), promocja publiczna i cofnięcie (krok „Promocja publiczna i cofnięcie”) | krok „Szkielet repozytorium nexus-chat z szablonu”, krok „Wydanie: przedsionek repozytorium → produkcja wewnętrzna”, krok „Budowa główna → przedsionek ekosystemu → produkcja publiczna” | twarda |
| `platforma` — wsparcie (`docs/adr/0015-support-and-operations.md`) | dostarcza dla | `chat.report.created` (grupa `platform.support`) i trasy `/api/chat/v1/internal/reports*` dla panelu operatora (krok „Moduł support”, krok „Panel operatora”) | krok „Moderacja i ochrona przed spamem” | miękka |
| `docs/adr/0004-shared-data-and-sync.md` | korzysta z | szyna z ACL (krok „Instancje szyny”), rejestr typów (krok „Rejestr typów i schematy data”), `nexus-events` (krok „events-python (nexus-events)”), `check-events` (krok „nexus-contract check-events w kontroli jakości nadawcy i konsumenta”), zestawy usuwania i eksportu (krok „Usunięcie: zestaw conformance/account-deletion”, krok „Eksport: zestaw conformance/account-export”), schemat deklaracji i `check-extensions`, generator warstwy 4, strażnik wyjścia (krok „Schemat deklaracji premium-extensions.schema.json”–krok „Strażnik wyjścia HTTP (warstwa 5)”), `conformance/service` (krok „Zestaw zgodności conformance/service szkieletu usługi”), szablon wpięcia (krok „Wpięcie kontraktu w szablon repozytorium”) | krok „Szkielet repozytorium nexus-chat z szablonu”, krok „Zdarzenia, rejestr, dokumenty dla Search i podglądy powiadomień”, krok „Cykl życia konta: usuwanie i eksport, retencja”, krok „Punkty rozszerzeń Premium” | twarda |
| `design` | korzysta z | `@nexus/design-react` (krok „@nexus/design-styles + @nexus/design-react”), `@nexus/design-shell` z `ExtensionSlot` (krok „@nexus/design-shell”) | krok „Aplikacja web w powłoce @nexus/design-shell”, krok „Punkty rozszerzeń Premium” | twarda |
| `home` | korzysta z | rejestr aplikacji i panel (krok „Rejestr, stan aplikacji i panel startowy”), kontekst powłoki (krok „Kontekst powłoki i API wewnętrzne powłoki”), centrum powiadomień (grupa `home.notifier`) | krok „Aplikacja web w powłoce @nexus/design-shell” | twarda |
| `cloud` | korzysta z | `POST /api/cloud/v1/internal/users/{sub}/files` (klient `nexus-chat-service`, korzeń `/Nexus Chat/Zapisane/`) — krok „Trasy usługowe dla aplikacji (port wewnętrzny)” | krok „Załączniki jako przekaz (decyzja właściciela 04.10.2026)” | miękka |
| `contacts` | korzysta z | `GET /api/contacts/v1/suggestions?context=chat` (krok „Podpowiedzi adresów”) | krok „Moderacja i ochrona przed spamem”, krok „Aplikacja web w powłoce @nexus/design-shell” | miękka (bez niego tylko dokładny adres) |
| `search` | dostarcza dla | zdarzenia `chat.*`, `search-documents`, `search-acl-groups` w formacie `search-contract` (krok „Pakiet kontraktu dla aplikacji”); włączenie źródła `chat` (krok „Odwzorowania sześciu źródeł”) | krok „Zdarzenia, rejestr, dokumenty dla Search i podglądy powiadomień” | miękka (czat działa bez wyszukiwania) |
| centrum powiadomień (`docs/adr/0007-notifications.md`) | dostarcza dla | `chat.message.created`, `chat.message.deleted`, `chat.request.created`, `chat.member.added`, `chat.conversation.read`, trasa podglądu (krok „Pełny katalog źródeł”, krok „Kontrakt notification-previews”) | krok „Zdarzenia, rejestr, dokumenty dla Search i podglądy powiadomień” | miękka |
| `agent-nexus`, `ai` | dostarcza dla | punkty rozszerzeń z rozdziału „Punkty rozszerzeń Premium”; API czatu dla tokenu z wymiany | krok „Punkty rozszerzeń Premium” | miękka (Premium) |
| klienci natywni (`docs/architecture/ai.md`, rozwiązanie `docs/adr/0009-mobile-and-desktop-clients.md`) | dostarcza dla | pakiet `@nexus/chat-protocol` (krok „Repozytorium nexus-mobile z potokiem rodzaju client”, krok „Powłoka iOS w nexus-mobile”) | krok „Broker WebSocket na wielu procesach” | miękka |

## 10. Tabela przejścia kodu

| Ścieżka źródłowa | Miejsce docelowe | Rodzaj |
|---|---|---|
| `nexus-ai/backend/nexus/api/modules/pulpit.py` — `_authenticate` (pierwsza ramka z limitem czasu), stałe `AUTH_TIMEOUT_SECONDS`, `REVALIDATE_SECONDS`, kody `4401`, pętla odbioru z obsługą `websocket.disconnect` | `nexus-chat/apps/api/nexus_chat/gateway/connection.py` | wzorzec do przepisania (uwierzytelnienie tokenem OIDC zamiast klucza urządzenia `nxd_`) |
| `nexus-ai/backend/nexus/pulpit.py` — `RedisAsyncBroker.subscribe` (pub/sub z `get_message(timeout)`), `ONLINE_KEY`, `ONLINE_STALE_SECONDS` | `gateway/fanout.py`, `gateway/presence.py` | wzorzec |
| `nexus-ai/backend/nexus/events.py` — `EventBus` (Valkey budzi, baza jest prawdą; zapasowe odpytywanie przy braku Valkey) | `gateway/fanout.py` (zapasowe odpytywanie `GET /messages?after_seq` przy braku Valkey ulotnego) | wzorzec |
| `nexus-mail/apps/web/src/mail-app.tsx` — `suggestAddresses` (pole adresata z podpowiedziami) | `web/src/members/recipient-picker.tsx` przez `GET /api/chat/v1/suggestions` | wzorzec interfejsu |
| `nexus-ai/backend/nexus/push_service.py`, `api/modules/push.py`, `nexus-mail/apps/web/public/sw.js` | centrum powiadomień (`docs/adr/0007-notifications.md`), nie czat | — |
| — | protokół, model danych, magazyn załączników, moderacja, interfejs, testy obciążeniowe | od nowa |

Do wydzielenia: nic (czat nie istnieje w żadnym projekcie). Do wygaszenia: nic po stronie czatu. Rozmowy z agentem w Nexus AI (`conversations`, `messages`) nie są czatem między ludźmi i przechodzą do `agent-nexus`.

## 11. Dane do runbooka

| Pozycja | Wartość |
|---|---|
| Usługi systemd | `danaco-nexus-chat@.service` (szablon instancji; produkcja `@1`, `@2`; przedsionki `@1`), `chat-retencja/.timer` (raz na dobę, `nexus-chat retention run`), `chat-migracje`; przyrostki: przedsionek ekosystemu `-test`, przedsionek składnika `-przedsionek`; `OnFailure=danaco-powiadom@%n.service` |
| Konta | `nexus-chat`, `nexus-chat-test`, `nexus-chat-przedsionek` (`docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Konwencje (wiążące dla 26 składników)”) |
| Porty | rozdział „Porty składnika”; nasłuch wyłącznie `127.0.0.1`; Caddy kieruje ruch tylko na porty `+0` i `+2` |
| Trasa publiczna | `chat.danaco-nexus.pl`: `/api/chat/v1/*` bez `internal` (z WebSocket `/api/chat/v1/ws`) — `least_conn` na instancje, kontrola `/health/ready`; reszta — statyczna aplikacja web |
| Magazyny | PostgreSQL 5436 (przedsionki 5434), baza `nexus_chat`, role `nexus_chat_app`, `nexus_chat_migrator`; załączniki w przekazie (katalog danych, 7 dni); Valkey ulotny (ACL `nexus_chat`, `chat:*`); Valkey szyny (`nexus:events:chat`, grupa `chat.events`) |
| Zależności przy starcie | PostgreSQL, Valkey ulotny i Valkey szyny (`After=`, `Wants=`; brak Valkey — tryb degradacji, nie awaria — rozdział „Wiele procesów, Valkey jako szyna procesów brokera, wznowienie, numeracja”), JWKS `nexus-identity`, `nexus-cloud` (brak — odmowa załączników 503, wiadomości tekstowe działają) |
| Zimny start | 1) PostgreSQL — `danaco-nexus-chat-migracje`; 2) Valkey ulotny i Valkey szyny; 3) `systemctl start danaco-nexus-chat@1 danaco-nexus-chat@2`; 4) `curl -fsS 127.0.0.1:<port>/health/ready` i `127.0.0.1:<port>/health/ready`; 5) klienci łączą się sami i dostają `resync_required`, jeśli strumienie zniknęły; 6) przekaźnik outboksu wysyła zaległe zdarzenia |
| Limity procesu | `LimitNOFILE=65536` (połączenia WebSocket); `MemoryHigh`/`MemoryMax` z rejestru (`docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Usługi wspólne (w posiadaniu platforma)”), korekta według pomiaru `MemoryPeak` z kroku „Testy obciążeniowe połączeń” |
| Metryki | `/metrics` na `+1`, `+3`: liczba połączeń, wiadomości/s, opóźnienie zapis — doręczenie (p50/p95), `resync_required`/min, odrzucenia limitów, `nexus_events_*` (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Biblioteka szyny”) |
| Kontrole `doctor` | `chat-ready` (`/health/ready` obu instancji), `chat-valkey-acl` (użytkownik `nexus_chat` dostaje `NOPERM` na `GET home:x`), `chat-outbox-lag` (najstarszy nieopublikowany wpis < 60 s) |
| Zależności zewnętrzne | brak (powiadomienia mobilne — centrum powiadomień) |

---

## Załącznik 1. Kontrakt wspólny — wiersze dotyczące Nexus Chat (`docs/adr/0004-shared-data-and-sync.md` i kontrakt aplikacji Free)

**Magazyn prawdy (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Mapa”)**

| Aplikacja (repozytorium) | Byty | Magazyn prawdy | Protokół dostępu klientów | Magazyn pomocniczy | Fakty z kodu |
|---|---|---|---|---|---|
| Nexus Chat (`nexus-chat`) | rozmowy, członkowie, wiadomości, zgłoszenia | PostgreSQL `nexus_chat`; załączniki w przekazie (`chat_attachments.storage_key`, 7 dni) | REST + WebSocket przez BFF | Valkey: `chat:inbox:{sub}`, `chat:presence:*`, `chat:rl:*`, `chat:session:*`; `chat_lifecycle_runs`, `event_outbox`, `processed_events` | rozdział „Model danych” |

**Klienci offline i konflikty (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Reguły offline i konfliktów”)**

| Typ danych | Zapis offline | Wykrycie konfliktu | Rozstrzygnięcie | Ziarnistość scalania |
|---|---|---|---|---|
| czat | tak — skrzynka nadawcza z `client_msg_id` (UUIDv7) | duplikat `client_msg_id` | serwer nadaje `seq`; ponowne wysłanie tego samego `client_msg_id` zwraca istniejącą wiadomość; edycja — późniejsza wygrywa | wiadomość |

**Rejestr typów zdarzeń (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”)** — typy nadawcy `nexus-chat`, ładunki i konsumenci: tabela w rozdziale „Zdarzenia publikowane i konsumowane (szyna docs/adr/0004-shared-data-and-sync.md)” (jedno źródło).

**Zachowanie przy przekroczeniu przestrzeni (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Zachowanie aplikacji przy przekroczeniu”)**

| Aplikacja | `warning` | `exceeded` | Kod i komunikat | Skąd aplikacja zna stan |
|---|---|---|---|---|
| Nexus Chat | baner w rozmowie | wiadomości tekstowe działają; załącznik — odmowa przy zapisie do `nexus-cloud` | 429 `limit-planu` przekazany z `nexus-cloud` bez zmiany treści | odpowiedź Cloud; `billing.usage.threshold_reached` w `chat.events` |

**Usuwanie konta — zakres danych (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Co usuwa każdy odbiorca”)**

| Dzisiejszy krok w `usun_dane_konta` | Odbiorca (`deletion_consumers`) | Co usuwa w Nexus 2.0 |
|---|---|---|
| — (nowa aplikacja) | `chat` | rozdział „Usuwanie konta”; pliki załączników usuwa `cloud` razem z kontem Nextcloud |

**Wpływ `docs/adr/0004-shared-data-and-sync.md` na aplikację (rozdział „Wpływ na aplikacje i usługi”)**

| Aplikacja | Magazyn prawdy | Publikuje | Konsumuje (grupa `chat.events`) | Licznik przestrzeni | Offline | Usuwanie / eksport | Kroki w planie aplikacji |
|---|---|---|---|---|---|---|---|
| Chat | PostgreSQL + Cloud (załączniki) | `chat.*` (`nexus-chat/api`, `nexus-chat/retention`) | `identity.*`, `billing.entitlements.changed`, `billing.usage.threshold_reached`, `cloud.file.deleted/restored/purged` | załączniki w składowej `cloud` nadawcy | `client_msg_id` | konsument `identity.account.deleted`; `conversations.json` | krok „Zdarzenia, rejestr, dokumenty dla Search i podglądy powiadomień”, krok „Cykl życia konta: usuwanie i eksport, retencja” |

**Wpływ kontraktu aplikacji Free (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Kontrakt aplikacji Free”)**

| Aplikacja | Backend | Punkty rozszerzeń | Szyna: publikacja / konsumpcja | Licznik przestrzeni | Cykl życia konta | Kontrole jakości | Krok w planie aplikacji |
|---|---|---|---|---|---|---|---|
| Chat | FastAPI — Python | 4 | tak / tak | 429 z Cloud | konsument `identity.account.deleted` + `conversations.json` | wszystkie | krok „Punkty rozszerzeń Premium” |

## Załącznik 2. Runbook Nexus Chat — elementy swoiste (`docs/adr/0015-support-and-operations.md`)

Sekcje „Cofnięcie wydania” i „Odtworzenie z kopii” mają treść wspólnego wzoru runbooka (kopie wyłącznie w ramach automatyzacji zatwierdzonej przez właściciela).

| Sekcja | Treść |
|---|---|
| Usługi | `danaco-nexus-chat@.service` (produkcja `@1`, `@2`, rozkład `least_conn` w Caddy, `LimitNOFILE=65536`), `chat-retencja/.timer` (dobowo `nexus-chat retention run`), `chat-migracje` |
| Porty | rozdział „Porty składnika” |
| Magazyny | prawda: PostgreSQL `nexus_chat`; Valkey ulotny (`chat:*`): strumienie `chat:inbox:{sub}`, budzenie, obecność, sesje BFF — odtwarzalne; załączniki — przekaz w katalogu danych (7 dni, kopia zapasowa nie obejmuje przekazu) |
| Zimny start | PostgreSQL — `-migracje` — Valkey ulotny i Valkey szyny — `danaco-nexus-chat@1`, `@2` — `ready` na 9350 i 9352; klienci łączą się sami i dostają `resync_required`, jeśli strumienie zniknęły |
| Rotacja sekretów | dane dostępowe PostgreSQL i Valkey, klucz klientów `nexus-chat-web` i `nexus-chat-service`, klucz sesji BFF, klucz HMAC kursorów |
| Swoiste awarie | zerwane połączenia po restarcie — ramka `1012` i wznowienie od `stream_id`; spam i nadużycia — rozstrzygnięcia zgłoszeń i sankcje w panelu operatora (`docs/adr/0015-support-and-operations.md`, rozdział „API panelu operatora”); brak Valkey ulotnego — tryb odpytywania; utrata sesji BFF — ponowne logowanie; kontrole `doctor` `chat-ready`, `chat-valkey-acl`, `chat-outbox-lag` |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
