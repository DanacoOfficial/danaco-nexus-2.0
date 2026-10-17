# Architektura — Nexus Search (`search`)

| Pole | Wartość |
|---|---|
| Dokument | `architektura-search.md` (para: `plan-wykonawczy-search.md`) |
| Składnik | `search` — Nexus Search, aplikacja usługowa Free (bez AI) |
| Repozytorium | `nexus-search/kod` (repozytorium wewnętrzne aplikacji `nexus-search`; w `DanacoGroup/danaco-nexus-2.0` jako `nexus-search/` przez git subtree) |
| Pozycja w tabeli składników | `n = 16` (`architektura-nexus.md` rozdz. 0.3); wartości — rozdz. 0 |
| Warstwa | aplikacje Free (warstwa 2): Mail, One, Cloud, Photos, Calendar, Contacts, Password, Wallet, Chat, Search |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `architektura-nexus.md` (rozdz. 0.4 i zał. A): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, protokół usunięcia konta i eksportu, prefiksy tras, katalog błędów RFC 9457, odbiorców i zakresy tokenów, kontrolę stanu i metryki, konwencję środowisk, wersje narzędzi (Python 3.12), punkty rozszerzeń Premium (zał. A.8) i regułę „Free bez AI” (łączniki narzędzi agenta `search_*` są w `nexus-agent`). Transport zdarzeń i kontrakt aplikacji Free opisuje `solutions/04-r04.md`, rozwiązanie przekrojowe wyszukiwania — `solutions/06-r06.md`. Kontraktów nie powtarza się tutaj; tabela podaje wartości tego składnika.

| Element | Wartość dla `search` |
|---|---|
| Identyfikator kodu, pozycja `n` | `search`, 16 |
| Repozytorium | `nexus-search/kod` |
| Porty | produkcja 9360 (HTTP) / 9361 (wewnętrzny) / 9362 (indeksator); przedsionek składnika 9365 / 9366; przedsionek ekosystemu 9367 / 9368 — rozdz. 0.1 |
| Konta, bazy, Valkey | `nexus-search`, `nexus-search-test`, `nexus-search-przedsionek`; bazy `nexus_search`, `nexus_search_test`, `nexus_search_przedsionek`; role `nexus_search_app`, `nexus_search_migrator`; klucze Valkey `search:*` |
| Hosty (wariant poddomen) | `search.danaco-nexus.pl`, `search.test.danaco-nexus.pl`, `search.przedsionek.danaco-nexus.pl` |
| Tokeny | `aud` = `nexus-search`; zakres aplikacji `nexus.search` (= `nexus.search.read` + `nexus.search.write`, zał. A.3); zakres wewnętrzny `nexus.search.internal` z listą `x-nexus-clients`; klienci `nexus-search-web` (BFF), `nexus-search-service` (API i indeksator) |
| Zdarzenia | wydawca `search.*` (strumień `nexus:events:search`, `source` = `nexus-search/api` albo `nexus-search/indexer`); grupy odbiorcze `search.indexer` (strumienie aplikacji źródłowych) i `search.events` (cykl życia konta, plan, preferencje, zgody); lejek `search.premium_extension.viewed` / `.activated` (`POST /api/search/v1/premium-extension-events`) |

Architektura i plan są parą (`plan-wykonawczy-search.md`). Kroki planu mają identyfikatory `search.01` …; kroki innych planów zapisuje się `<składnik>.<numer>`, kroki rozwiązań przekrojowych — `r04.R01`, `r04.K01`, `r06.01` … (`architektura-nexus.md` rozdz. 0.5).

### 0.1 Porty składnika

| Przesunięcie | Produkcja | Przedsionek składnika (`-przedsionek`) | Przedsionek ekosystemu (`-test`) | Proces i rola |
|---|---|---|---|---|
| `+0` | 9360 | 9365 | 9367 | `danaco-nexus-search`: API i BFF `/api/search/v1/*`, `/health/*` |
| `+1` | 9361 | 9366 | 9368 | `danaco-nexus-search`: port wewnętrzny `/api/search/v1/internal/*`, `/metrics` |
| `+2` | 9362 | z puli 9460–9499 | z puli 9460–9499 | `danaco-nexus-search-indexer`: `/health/*`, `/metrics` |

Procesy dodatkowe przedsionków dostają porty z puli 9460–9499 przydzielane w rejestrze składników `nexus-platform/uslugi/skladniki.json` (rozstrzygnięcie 11).

### 0.2 Ustalenia wspólne z innymi dokumentami

| Sprawa | Ustalenie |
|---|---|
| Historia Nexus One w indeksie | **decyzja właściciela O-04** (`plan-wykonawczy-nexus.md`, sprawa D36); rekomendacja i stan obowiązujący do decyzji: wyłącznie lokalnie w przeglądarce (D-04); krok `one.29` warunkowy |
| Przepustki Wallet w indeksie | **decyzja właściciela O-05**; rekomendacja i stan obowiązujący do decyzji: poza indeksem (D-05); krok `wallet.13` warunkowy |
| Wyszukiwanie w sieci | **decyzja właściciela O-07** (D-06); rekomendacja: płatne API niezależnego indeksu, przekierowanie do wyszukiwarki zewnętrznej jako rezerwa |
| Usunięcie konta i eksport | konsument `identity.account.deleted` i `identity.account.export_requested` wyłącznie w grupie `search.events` (rozstrzygnięcia 4 i 5, zał. A.7; D-16) |
| Podpowiedzi w polu powłoki innych aplikacji | przez BFF aplikacji gospodarza: `GET /api/<id>/v1/shell/suggest` → `GET /api/search/v1/internal/accounts/{sub}/suggest` (`solutions/08-r08.md` R5); przeglądarka nie wysyła tokenów do Search, CORS nie jest potrzebny |
| Zakres indeksatora | indeksator woła trasy `…/internal/search-documents` aplikacji źródłowej tokenem `nexus-search-service` z zakresem `nexus.<id>.internal` tej aplikacji (rozstrzygnięcie 9) |

## 1. Cel i miejsce w ekosystemie

Nexus Search jest aplikacją usługową Free. Użytkownik po założeniu konta Nexus Home dostaje:

| Funkcja | Co widzi użytkownik | AI |
|---|---|---|
| Wyszukiwanie we własnych danych | pole w pasku powłoki każdej aplikacji i strona wyników Nexus Search: poczta, pliki, zdjęcia (metadane), kontakty, wydarzenia, zadania, notatki, rozmowy czatu; filtry po aplikacji, dacie, osobie, rodzaju; podpowiedzi w trakcie pisania; przejście jednym kliknięciem do elementu w jego aplikacji | brak |
| Wyszukiwanie w sieci | zakładka „Sieć” na stronie wyników i pozycja „Nexus Search” na liście wyszukiwarek Nexus One | brak |
| Wyszukiwanie ustawień i pomocy | pozycje „Zmień hasło”, „Urządzenia”, „Przestrzeń w Cloud” w podpowiedziach (katalog wspólny, nie dane użytkownika) | brak |

Historia przeglądania i zakładki Nexus One są przeszukiwane wyłącznie lokalnie w przeglądarce (pole `<nexus-search-box>` na nowej karcie łączy wyniki lokalne z podpowiedziami indeksu — `one.19`, D-04). Przepustki Nexus Wallet są poza indeksem (D-05).

Nexus Search jest właścicielem **jedynego indeksu pełnotekstowego danych aplikacji** w ekosystemie (rozgraniczenie z `architektura-memory.md`: Memory nie buduje indeksu pełnotekstowego, Search nie buduje indeksu wektorowego). Żadna aplikacja Free nie buduje własnego indeksu przekrojowego; wyszukiwanie wewnątrz jednej aplikacji (operatory `from:` w webmailu przez JMAP `Email/query`, wyszukiwanie po nazwie w Cloud, podpowiedzi adresów w Contacts, filtr listy przepustek w Wallet, historia w Nexus One) zostaje w tej aplikacji.

W Premium ten sam indeks obsługuje Agenta Nexus (token z wymiany z oświadczeniem `act`, dziennik dostępu w Memory), a wyniki pełnotekstowe są scalane z wyszukiwaniem semantycznym Nexus Memory. W Free kod tych punktów nie wykonuje żadnego wywołania sieciowego.

## 2. Repozytorium `nexus-search` i moduły

Technologia: Python 3.12 + FastAPI + SQLAlchemy 2 (async, `asyncpg`) + Alembic — ten sam stos co backend Nexus AI i Nexus Memory, co pozwala przenieść kod `research/web.py` i `research/store.extract_file_text` bez przepisywania; biblioteka szyny `nexus-events` (`solutions/04-r04.md` rozdz. 5.11), pakiet `nexus-app-contract` (szkielet S1–S15, zestawy zgodności), BFF według wzorca `home-api` (moduł `auth`, `architektura-home.md`). Interfejs: React + TypeScript + Vite, komponenty i tokeny z `nexus-design`; komponent pola wyszukiwania także jako element Lit dla WebUI Nexus One.

```
nexus-search/
├── apps/api/
│   ├── nexus_search/
│   │   ├── app.py                    # FastAPI 9360 (API, BFF, /health/*) i aplikacja wewnętrzna 9361; request_id, problem+json
│   │   ├── config.py                 # NEXUS_SEARCH_* (pydantic-settings), bez wartości limitów w kodzie
│   │   ├── bff/                      # logowanie nexus-search-web, sesja w Valkey, ciasteczko __Host-nexus_search_session, shell/*
│   │   ├── auth/
│   │   │   ├── tokens.py             # weryfikacja ES256 przez JWKS nexus-identity, zakresy, nexus_plan, nexus_org, act
│   │   │   ├── service_tokens.py     # client credentials nexus-search-service (nexus.<id>.internal, nexus.memory.internal …)
│   │   │   └── delegation.py         # tokeny z wymiany (claim act), grants/check w Memory, lista cofnięć
│   │   ├── db/
│   │   │   ├── models.py             # documents, acl_group_members, source_state, index_failures, reindex_runs,
│   │   │   │                         # user_settings, settings_catalog, deletion_runs, processed_events, event_outbox
│   │   │   ├── session.py            # pula połączeń z rozgrzaniem słownika ispell, SET LOCAL search.user_id
│   │   │   └── migrations/           # Alembic: schemat, konfiguracja FTS polish, RLS, partycje (fazy expand/data/contract)
│   │   ├── query/
│   │   │   ├── parser.py             # składnia operatorów (wzorzec nexus-mail/packages/domain/src/search.ts)
│   │   │   ├── builder.py            # tsquery polish + simple/unaccent, pg_trgm, filtry, kursor; user_id obowiązkowy
│   │   │   ├── ranking.py            # wagi pól, świeżość, wagi źródeł (konfiguracja)
│   │   │   ├── suggest.py            # prefiksy tytułów, kontakty, katalog ustawień
│   │   │   ├── links.py              # adres wyniku = adres aplikacji z rejestru Nexus Home + deep_link (rozdz. 3.3.3)
│   │   │   └── merge.py              # scalanie RRF z wynikami Memory (tylko Premium)
│   │   ├── indexer/
│   │   │   ├── consumer.py           # nexus_events.Consumer: grupy search.indexer i search.events, XACK po skutku
│   │   │   ├── coalesce.py           # łączenie zmian (user_id, source, source_id) w oknie 2 s
│   │   │   ├── fetch.py              # GET search-documents w aplikacji źródłowej, 404/410 → usunięcie
│   │   │   ├── upsert.py             # zapis idempotentny po source_version; blokada po żądaniu usunięcia (D-17)
│   │   │   ├── acl_groups.py         # członkostwa grup udostępnień (rozdz. 3.3.4)
│   │   │   ├── retry.py              # ponowienia z wykładniczym odstępem, index_failures
│   │   │   ├── reindex.py            # pełna reindeksacja użytkownika/źródła, uzgadnianie (sieroty, członkostwa)
│   │   │   └── purge.py              # usunięcie źródła, elementu, gałęzi folderu
│   │   ├── lifecycle/
│   │   │   ├── deletion.py           # identity.account.deleted (grupa search.events), delete_user_data
│   │   │   └── export.py             # identity.account.export_requested → część settings.json
│   │   ├── sources/                  # odwzorowanie dokumentu źródła na wiersz indeksu
│   │   │   ├── base.py               # SearchDocument (pydantic), walidacja deep_link i rozmiarów
│   │   │   ├── mail.py  cloud.py  photos.py  contacts.py  calendar.py  chat.py
│   │   │   └── catalog.py            # katalog ustawień i pomocy (plik z budowy nexus-home)
│   │   ├── extract/
│   │   │   ├── text.py               # z research/store.extract_file_text (PDF PyMuPDF, HTML, tekst)
│   │   │   └── tika.py               # z tools/files._tika_text (DOCX, ODT, XLSX…), proces z limitem pamięci
│   │   ├── web/
│   │   │   ├── provider.py           # interfejs WebSearchProvider, wynik WebResult
│   │   │   ├── providers/            # searxng.py (z research/web.py; dev i przedsionki), dostawca produkcyjny po decyzji O-07
│   │   │   ├── quota.py              # licznik dzienny (Valkey), budżet miesięczny, wyłącznik
│   │   │   └── fallback.py           # przejście do wyszukiwarki zewnętrznej po wyczerpaniu limitu
│   │   ├── premium/
│   │   │   ├── agent_api.py          # wejście agenta: filtr źródeł po zgodach, wpis w dzienniku dostępu
│   │   │   ├── queries.py            # kontekst zapytania query_id (Valkey, 600 s)
│   │   │   └── memory_client.py      # POST /api/memory/v1/search (wyłącznie przy nexus_plan=premium)
│   │   ├── api/
│   │   │   ├── search.py  suggest.py  web.py  sources.py  settings.py  documents.py  queries.py
│   │   │   ├── premium_extensions.py # POST /premium-extension-events → search.premium_extension.viewed/.activated
│   │   │   └── internal.py           # /internal/extract, /internal/accounts/{sub}/suggest
│   │   └── events.py                 # publikacja search.* przez event_outbox
│   └── tests/
│       ├── relevance/pl/             # zestaw wzorcowy: corpus.jsonl, queries.tsv, qrels.tsv, run.py
│       ├── isolation/                # testy izolacji: API, SQL (RLS), zdarzenia, ACL, grupy udostępnień
│       ├── contract/                 # testy kontraktu search-documents (wydawane aplikacjom)
│       └── load/                     # k6: /search, /suggest, opóźnienie indeksowania
├── packages/
│   ├── search-ui/                    # @nexus/search-ui: wyniki i pole dla strony Search, <nexus-search-box> (Lit) dla Nexus One
│   └── search-contract/              # schemat JSON SearchDocument, OpenAPI tras źródła, polecenie nexus-search-contract
├── apps/web/                              # strona wyników (React, Vite) w powłoce @nexus/design-shell
├── extensions/premium.json           # deklaracja punktów rozszerzeń (zał. A.8)
├── deploy/systemd/                   # danaco-nexus-search, -search-indexer, -search-reconcile.timer, -search-migracje (warianty środowisk)
└── docs/adr/
```

## 3. Interfejsy

### 3.1 API publiczne `/api/search/v1/` (port 9360)

Przeglądarka na stronie Search uwierzytelnia się sesją BFF (ciasteczko `__Host-nexus_search_session`, `X-Nexus-Request` i kontrola `Origin` — `architektura-nexus.md` rozdz. 14); BFF sprawdza token `aud=nexus-search` z sesji. Nexus One i Agent Nexus wołają te same trasy tokenem w nagłówku `Authorization` (klient natywny przeglądarki, token z wymiany). Błędy RFC 9457 z katalogu zał. A.2, zawsze z `request_id`.

| Metoda | Trasa | Opis | Zakres | Plan |
|---|---|---|---|---|
| GET | `/auth/login`, `/auth/callback`; POST `/auth/logout`; GET `/me` | logowanie klienta poufnego `nexus-search-web`, sesja serwerowa | — / sesja | Free |
| GET | `/shell/context`; PATCH `/shell/preferences`; GET `/shell/suggest` | kontekst powłoki i preferencje (zał. A.9); podpowiedzi pola powłoki na stronie Search | sesja | Free |
| GET | `/search` | `q` (≤ 400 znaków, operatory z rozdz. 3.4), `apps` (`mail,cloud,photos,contacts,calendar,chat`), `kind`, `after`, `before`, `cursor`, `limit` ≤ 50, `semantic` (`0`/`1`, tylko Premium); odpowiedź: `results[]` (`document_id`, `source`, `kind`, `title`, `snippet` z `<mark>`, `people`, `updated_at`, `url` — adres złożony według rozdz. 3.3.3, `facets`), `facet_counts`, `next_cursor`; w Premium przy `semantic=1`: `semantic` {`status`: `ok`/`timeout`/`unavailable`, `results[]` z `match` = `fulltext`/`semantic`/`both`} | `nexus.search.write` albo `nexus.search.read` | Free (pole `semantic` Premium) |
| GET | `/suggest` | `q` ≥ 2 znaki, `limit` ≤ 10; tytuły dokumentów (prefiks i trygramy), kontakty, katalog ustawień; bez podpowiedzi z sieci (D-08); wołane także z nowej karty Nexus One | jw. | Free |
| GET | `/web` | `q`, `page` ≤ 5, `safe` (`off`/`moderate`/`strict`, domyślnie z ustawień); odpowiedź `results[]` (`title`, `url`, `snippet`), `quota` {`used`, `limit`}, `fallback_url` po wyczerpaniu limitu | jw. | Free |
| GET | `/sources` | stan na źródło: `enabled`, `documents`, `last_indexed_at`, `reindex_state` | `nexus.search.write` | Free |
| PATCH | `/settings` | `disabled_sources[]` (wyłączenie źródła = usunięcie jego dokumentów z indeksu), `web_safe_search` | `nexus.search.write` | Free |
| POST | `/reindex` | `sources[]` (opcjonalnie); najwyżej 1 na 24 h, inaczej 429 `zbyt-wiele-zadan` z `Retry-After` | `nexus.search.write` | Free |
| POST | `/premium-extension-events` | zdarzenie lejka (zał. A.8): `{extension_id, kind: "viewed"\|"activated", surface, session_id}` → `search.premium_extension.viewed` / `.activated`; `extension_id` spoza deklaracji → 422 `walidacja` | `nexus.search.write` | Free |
| POST | `/queries` | kontekst działania Premium: `q`, `apps`, filtry, do 10 odwołań `{source, source_id}` z bieżących wyników → `query_id` (UUIDv7), Valkey 600 s; wołane wyłącznie przez stronę wyników przy aktywnym slocie; token Free → 402 `wymagany-premium` | `nexus.search.write` | Premium |
| GET | `/queries/{query_id}` | odczyt kontekstu przez Agenta Nexus albo Memory (ten sam `sub`, token z `act`); po 600 s → 404 | `nexus.search.read` + `act` | Premium |
| GET | `/documents/{document_id}/text` | `body_text` dokumentu dla indeksowania semantycznego w Memory (jedna ekstrakcja tekstu w ekosystemie, D-10) | `nexus.<source>.read` (token z wymiany `nexus-memory-service`) | Premium |

| Sytuacja | Kod i typ |
|---|---|
| brak sesji albo tokenu, zły wystawca, token wygasły | 401 `wymagane-logowanie` |
| token konta po żądaniu usunięcia | 401 `konto-nieaktywne` z `reason = "deleted"` (lista `search:deleted:<sub>` w Valkey do wygaśnięcia ostatniego tokenu) |
| brak zakresu | 403 `brak-uprawnien` |
| token agenta z cofniętą zgodą (`grant_id` na liście cofnięć) | 403 `wymagana-zgoda` z `consent`, `consent_url`, `state = "revoked"` |
| dokument innego użytkownika albo nieistniejący | 404 `nie-znaleziono` (nigdy 403) |
| trasa lub pole Premium przy planie Free; token z `act` przy Free | 402 `wymagany-premium` |
| przekroczony limit zapytań API na minutę | 429 `zbyt-wiele-zadan` + `Retry-After` |
| przekroczony limit dzienny wyszukiwania w sieci | 200 z `results: []`, `quota`, `fallback_url` (żądanie nie trafia do dostawcy) |
| dostawca wyszukiwania w sieci niedostępny | 503 `usluga-niedostepna` |

Kontrola stanu na porcie 9360 (i 9362 dla indeksatora): `GET /health/live`, `GET /health/ready?rodzaj=lekka|ciezka` (rozstrzygnięcie 10) — `{skladnik, wersja, kontrole: [{nazwa, ok, ostrzezenie, szczegoly}]}`, 503 gdy któraś `ok=false`. Kontrole lekkie: `postgres`, `valkey-szyny`, `jwks`, `slownik-polish-ispell` (załadowany w puli), `outbox` (najstarszy nieopublikowany wpis > 30 min → `ok=false`), `opoznienie-konsumentow` (`nexus_events_lag_seconds` > 300 s → ostrzeżenie, > 1800 s → `ok=false`), `martwe-zdarzenia` (wpisy w `nexus:events:dead:search.*` > 0 → ostrzeżenie); ciężkie: dodatkowo zapytanie kontrolne `/search` na koncie technicznym i dostępność dostawcy wyszukiwania w sieci (ostrzeżenie).

### 3.2 API wewnętrzne (port 9361, token usługi) i wywołania wychodzące

| Metoda | Trasa | Klient (`x-nexus-clients`) | Opis |
|---|---|---|---|
| GET | `/api/search/v1/internal/accounts/{sub}/suggest?q=&app=` | `nexus-<id>-service` każdej aplikacji z powłoką, `nexus-home-service` (pomocnik `shell_suggest` z `nexus-api-contracts`) | podpowiedzi dla pola powłoki w innych aplikacjach (`solutions/08-r08.md` R5); ten sam wynik co `/suggest`; limit 10/s na `sub` |
| POST | `/api/search/v1/internal/extract` | `nexus-memory-service` (D-10) | ekstrakcja tekstu pliku (PDF, DOCX, ODT, XLSX, HTML, tekst), ≤ 10 MB (`NEXUS_SEARCH_EXTRACT_MAX_MB`) i 200 000 znaków; zwraca `text`, `truncated` |
| GET | `/metrics` | Prometheus | metryki `nexus_search_*` (`solutions/06-r06.md` rozdz. 5.7) i metryki szyny `nexus_events_*` |

Zakres na wszystkich trasach: `nexus.search.internal`.

| Cel | Trasa | Zakres tokenu `nexus-search-service` | Kiedy |
|---|---|---|---|
| aplikacja źródłowa | `GET /api/<id>/v1/internal/search-documents…`, `GET /api/<id>/v1/internal/search-acl-groups…` | `nexus.<id>.internal` | indeksowanie, reindeksacja, uzgadnianie |
| `nexus-billing` | `GET /api/billing/v1/entitlements/{sub}` | `nexus.billing.internal` | brak wpisu w pamięci podręcznej planu |
| `nexus-identity` | `POST /api/identity/v1/internal/deletions/{sub}/receipts/search`, `PUT /api/identity/v1/internal/exports/{export_id}/parts/search` | `nexus.identity.internal` | usunięcie i eksport konta |
| `nexus-home` | `GET /api/home/v1/internal/accounts/{sub}/shell-context` | `nexus.home.internal` | kontekst powłoki strony Search |
| `nexus-memory` (Premium) | `GET /api/memory/v1/internal/grants/check`, `POST /api/memory/v1/internal/access-log`; `POST /api/memory/v1/search` | `nexus.memory.internal`; dla wyszukiwania — token użytkownika z wymiany (`aud = nexus-memory`, `nexus.memory.read`, `tozsamosc.20`) | wyłącznie `nexus_plan=premium` |

### 3.3 Kontrakt aplikacji źródłowej (implementuje każda aplikacja z tabeli 10.4)

#### 3.3.1 Trasy

Implementują: `nexus-mail`, `nexus-cloud`, `nexus-photos`, `nexus-calendar`, `nexus-contacts`, `nexus-chat`. Pakiet `packages/search-contract` (schemat, OpenAPI, polecenie `nexus-search-contract test --base-url <adres>`) wchodzi do kontroli jakości każdej z tych aplikacji.

| Metoda | Trasa w aplikacji źródłowej | Zasada | Uwierzytelnienie |
|---|---|---|---|
| GET | `/api/<id>/v1/internal/search-documents/{source_id}?user_id=<sub>` | jeden dokument `SearchDocument`; `user_id` obowiązkowy (brak → 400); dokument tylko, gdy `user_id` jest właścicielem elementu; inaczej 404; 404 albo 410 → indeksator usuwa wpis | token `nexus-search-service` z zakresem `nexus.<id>.internal`; tylko sieć wewnętrzna; brak zakresu → 403 |
| GET | `/api/<id>/v1/internal/search-documents?user_id=&cursor=&limit=` | lista do pełnej reindeksacji i uzgadniania, ≤ 500 na stronę, kursor nieprzezroczysty (Mail: stan JMAP `Email/changes`; Cloud: `fileid` rosnąco; Calendar: pozycja dziennika zmian) | jw. |
| GET | `/api/cloud/v1/internal/search-documents?user_id=&path_prefix=&cursor=` | tylko Cloud: gałąź folderu (po przeniesieniu i po przywróceniu z kosza) | jw. |
| GET | `/api/<id>/v1/internal/search-acl-groups?user_id=` oraz `?cursor=&limit=` | tylko `chat` i `calendar` (później `photos` przy udostępnianiu albumów kontom): klucze grup użytkownika albo wszystkie pary `{group_key, member_user_id}` (rozdz. 3.3.4) | jw. |
| GET | `content_url` z dokumentu (tylko Cloud) | `GET /api/cloud/v1/internal/search-documents/{file_id}/content?user_id=&exp=&nonce=&sig=` (`architektura-cloud.md` rozdz. 5.4): podpis HMAC-SHA256 nad (`file_id`, `user_id`, `etag`, `exp`, `nonce`), ważny 300 s, jednorazowy (drugie użycie → 403 `brak-uprawnien`), zmieniony plik → 409 `konflikt` | podpis w adresie, tylko sieć wewnętrzna |

#### 3.3.2 Schemat `SearchDocument`

Plik `packages/search-contract/search-document.schema.json` (JSON Schema 2020-12), `schema_version` = 1:

| Pole | Typ | Wymagane | Zasada |
|---|---|---|---|
| `schema_version` | int | tak | 1 |
| `user_id` | uuid | tak | `sub` właściciela elementu; indeksator odrzuca dokument, którego `user_id` ≠ `subject` koperty zdarzenia albo ≠ parametrowi wywołania |
| `source` | enum | tak | `mail`, `cloud`, `photos`, `contacts`, `calendar`, `chat`; nowe źródło (np. `wallet` po decyzji O-05) = nowa wartość wyliczenia i zmiana minor pakietu |
| `source_id` | string ≤ 200 | tak | równy `data.object_id` koperty zdarzeń źródła (`<accountId>:<emailId>`, `fileid`, `event:<id>`, `task:<id>`, `note:<uuid>`, `contact:<id>`, `group:<id>`, UUIDv7 wiadomości czatu) |
| `kind` | enum na źródło | tak | tabela 10.4 |
| `title` | string ≤ 500 | tak | temat, nazwa pliku, imię i nazwisko, tytuł wydarzenia |
| `body_excerpt` | string ≤ 300 | nie | podgląd pokazywany bez dopasowania |
| `body_text` | string ≤ 16 000 | nie | tekst do indeksowania i fragmentów z podświetleniem; pusty dla plików (tekst daje ekstrakcja z `content_url`) i dla `metadata_only` |
| `people` | lista `{name, address}` ≤ 50 | nie | nadawca, odbiorcy, uczestnicy, autor wiadomości czatu |
| `created_at`, `updated_at` | RFC 3339 UTC z `Z` | `updated_at` tak | czas zmiany w źródle |
| `deep_link` | string ≤ 1000 | tak | ścieżka względna wobec **korzenia aplikacji źródłowej**, zaczyna się od `/`, bez schematu i hosta; wzorzec `^/(?!/)[^\s\\]*$`; adresy bezwzględne, `//…`, `javascript:` indeksator odrzuca |
| `acl` | `{users: uuid[], orgs: uuid[], groups: string[]}` | tak (może być pusty) | kto poza właścicielem ma prawo odczytu: `users` — udostępnienia imienne (udziały Cloud), `orgs` — organizacje (`nexus_org`), `groups` — klucze grup udostępnień |
| `facets` | obiekt | nie | `mailbox_ids`, `has_attachment`, `thread_id`, `mime`, `path`, `size`, `start_at`, `end_at`, `due_at`, `completed`, `list_id`, `album_ids`, `taken_at`, `place_name`, `conversation_id`, `calendar_id`, `folder`, `group_ids`, `book_id` |
| `content_url` | string | nie | tylko `cloud` |
| `source_version` | string | tak | stan JMAP, ETag, wersja wiersza; starszej wersji indeksator nie zapisuje na nowszej |
| `sensitivity` | `normal` / `metadata_only` | tak | `metadata_only` dla elementów szyfrowanych E2E (OpenPGP, S/MIME — ADR-0011 Nexus Mail; rozmowy `direct_encrypted` czatu, jeżeli powstaną) — wtedy `body_*` puste |

#### 3.3.3 Adresy elementów: `deep_link` w obu wariantach adresów

Indeks nie przechowuje adresów bezwzględnych aplikacji. Adres wyniku składa `query/links.py`: `url = app_base_url[source] + deep_link`, gdzie `app_base_url` pochodzi z rejestru aplikacji Nexus Home (`home.07`, pole `url` wpisu aplikacji, zał. A.9), wczytywanego przy starcie i po zmianie rejestru.

| Sprawa | Wariant ścieżek (`danaco-nexus.pl/<id>`) | Wariant poddomen (`<id>.danaco-nexus.pl`, rekomendacja `architektura-design.md` decyzja 8) |
|---|---|---|
| `app_base_url[mail]` | `https://danaco-nexus.pl/mail` | `https://mail.danaco-nexus.pl` |
| adres wyniku dla `deep_link` = `/message/A1:M9` | `https://danaco-nexus.pl/mail/message/A1:M9` | `https://mail.danaco-nexus.pl/message/A1:M9` |
| strona wyników Nexus Search | `https://danaco-nexus.pl/search/?q=` | `https://search.danaco-nexus.pl/?q=` |
| wpis „Nexus Search” na liście wyszukiwarek Nexus One (`one.19`) | `{app_base_url[search]}/?q={searchTerms}` — wartość wstawiana przy budowie łatki 0009 z rejestru | jak obok |
| podpowiedzi z pola powłoki innej aplikacji | BFF gospodarza → `GET /api/search/v1/internal/accounts/{sub}/suggest` (rozdz. 3.2); bez CORS | jak obok |
| historia ostatnich wyszukiwań (`localStorage` komponentu pola) | wspólna dla wszystkich aplikacji | osobna na aplikację (pamięć przeglądarki jest per pochodzenie) — przyjęte; serwerowej historii nie ma (D-08) |
| zmiana wariantu po wydaniu | zmiana rejestru aplikacji; **bez reindeksacji** | jak obok |

Aplikacja źródłowa otwiera element pod `deep_link` i sama sprawdza uprawnienie użytkownika (indeks nie jest źródłem uprawnień przy otwarciu).

#### 3.3.4 Grupy udostępnień

Elementy widoczne dla zmiennego zbioru osób (wiadomości rozmowy czatu, wydarzenia udostępnionego kalendarza) nie niosą listy osób w każdym dokumencie. Dokument ma klucz grupy w `acl.groups`, a członkostwa przechowuje tabela `acl_group_members`. Zmiana składu grupy to jeden wiersz, nie przepisanie tysięcy dokumentów.

| Źródło | `group_key` | Dodanie członka | Odebranie członkostwa |
|---|---|---|---|
| `chat` | `chat:conversation:<conversation_id>` | `chat.member.added` → wpis po weryfikacji `GET /api/chat/v1/internal/search-acl-groups?user_id=` | `chat.member.removed` → usunięcie wiersza natychmiast, bez weryfikacji |
| `calendar` | `calendar:calendar:<calendar_id>` | `calendar.calendar.shared` → weryfikacja jak wyżej | `calendar.calendar.unshared` → natychmiast |
| `photos` | `photos:album:<album_id>` | razem z udostępnianiem albumów kontom (poza Free 1.0; Photos udostępnia tylko odnośnikami) | jw. |

Zasada: odebranie dostępu działa natychmiast z samego zdarzenia (kierunek bezpieczny), nadanie wymaga potwierdzenia w aplikacji źródłowej. Uzgadnianie nocne porównuje `acl_group_members` z listą `search-acl-groups` źródła.

### 3.4 Składnia zapytań

Wzorzec: `nexus-mail/packages/domain/src/search.ts` (operatory Gmaila i Outlooka, nieznane operatory traktowane jako tekst, negacja `-`, `OR`). Parser w Pythonie z tymi samymi przypadkami testowymi (dane z `search.test.ts`).

| Operator | Znaczenie |
|---|---|
| `app:mail`, `app:pliki`, `app:zdjecia`, `app:kalendarz`, `app:kontakty`, `app:czat` | ogranicza źródło (aliasy polskie) |
| `from:`, `to:` | pole `people` (adres albo nazwa) |
| `type:pdf`, `type:zdjecie`, `type:zadanie` | `facets.mime` albo `kind` |
| `before:RRRR-MM-DD`, `after:`, `newer_than:7d`, `older_than:1m` | `updated_at` (dla wydarzeń `start_at`) |
| `has:attachment`, `in:<folder>` | tylko poczta |
| `"fraza"` | `phraseto_tsquery` |
| pozostałe słowa | `websearch_to_tsquery('polish', …)` OR wariant bez znaków diakrytycznych; ostatnie słowo jako prefiks (`:*`) w `/suggest` |

### 3.5 Zdarzenia

Koperta (rozstrzygnięcie 1): `id` (UUIDv7), `type`, `source` = `nexus-search/api` albo `nexus-search/indexer`, `subject` (`sub`), `time`, `data_version`, `request_id`, `data` (identyfikator obiektu jako `data.object_id`, bez treści). Publikacja przez `event_outbox` w transakcji skutku; konsumpcja z `processed_events` w transakcji skutku; `XACK` po trwałym skutku; `XAUTOCLAIM` co 30 s; strumienie odrzuconych `nexus:events:dead:search.indexer`, `nexus:events:dead:search.events` po 10 dostarczeniach (ponowne przetworzenie `nexus-events requeue --group <grupa>`). Błędy pobrania dokumentu ze źródła trafiają do `index_failures` z własnym harmonogramem ponowień, a zdarzenie jest potwierdzane po trwałym zapisie wpisu.

**Publikowane** (strumień `nexus:events:search`):

| Typ | `data.object_id` | `data` | Odbiorcy | Warunek |
|---|---|---|---|---|
| `search.document.indexed` | `document_id` | `source`, `source_id`, `kind`, `updated_at` (bez treści) | `memory.indexer` | tylko konta `nexus_plan=premium` |
| `search.document.deleted` | `document_id` | `source`, `source_id` | `memory.indexer` | jw. |
| `search.source.disabled` | — | `source` | `memory.indexer` | jw. |
| `search.reindex.started`, `.completed`, `.failed` | `run_id` | `sources`, `documents`, `failures` | `platform.audit` | każda przebudowa |
| `search.web.limit_reached` | — | `limit`, `period` (bez tekstu zapytania) | `billing.funnel` | raz na dobę i konto |
| `search.premium_extension.viewed`, `.activated` | — | `extension_id`, `kind`, `surface`, `session_id` | `billing.funnel` | zaślepka `teaser` w Free |

**Konsumowane**:

| Grupa | Strumienie | Typy i reakcja |
|---|---|---|
| `search.indexer` | `nexus:events:mail`, `:cloud`, `:photos`, `:calendar`, `:contacts`, `:chat` | typy z tabeli 10.4: tworzenie i zmiana (`*.created`, `*.updated`, `*.received`, `*.edited`, `*.restored`, `*.moved`, `*.completed`) → pobranie dokumentu i zapis; `*.deleted`, `*.purged` → usunięcie; `mail.mailbox.deleted` → usunięcie dokumentów z tą skrzynką w `facets.mailbox_ids`, potem uzgadnianie źródła; `cloud.file.deleted` z `node_type = folder` → usunięcie folderu i dokumentów o prefiksie jego `facets.path`; `cloud.file.moved` dla folderu → ponowne pobranie gałęzi `?path_prefix=`; `contacts.contact.merged` → usunięcie źródłowych, pobranie celu; `cloud.share.created`, `cloud.share.deleted` → ponowne pobranie dokumentu; `chat.member.*`, `calendar.calendar.shared` / `.unshared` → członkostwa grup (rozdz. 3.3.4) |
| `search.events` | `nexus:events:identity`, `:billing`, `:home`, `:memory` | `identity.account.created` → `user_settings` z wartościami domyślnymi; `identity.account.deleted` → usunięcie (rozdz. 10.5); `identity.account.export_requested` → część eksportu; `identity.organization.membership_changed` → `search:org_revoked:<sub>:<org_id>` na 15 min; `billing.entitlements.changed` → pamięć podręczna planu i limitu `search.web_per_day`, start i stop publikacji `search.document.*`; `home.preferences.changed` → domyślne `web_safe_search` i język katalogu; `memory.grant.created`, `.updated`, `.revoked`, `.expired`, `.suspended`, `.resumed` → unieważnienie pamięci podręcznej zgód |

Widoczność przez organizację (`acl.orgs`) jest liczona z oświadczenia `nexus_org` bieżącego tokenu z odjęciem organizacji odebranych w ciągu ostatnich 15 min.

### 3.6 Zakresy OIDC i klienci

| Zakres / klient | Kto | Do czego |
|---|---|---|
| `nexus.search.write` | klient `nexus-search-web` (BFF strony wyników, `architektura-tozsamosc.md` A.4.5) | wszystkie trasy publiczne poza `/queries/{id}` i `/documents/{id}/text` |
| `nexus.search.read` | Nexus One (bez `act`): `/suggest`, `/search`, `/web`; Agent Nexus (token z wymiany z `act`, Premium): `/search`, `/web`, `/queries/{id}` | odczyt; dla `act` wyniki tylko ze źródeł z aktywną zgodą |
| `nexus.<source>.read` | `nexus-memory-service` (token z wymiany) | `/documents/{id}/text` dla dokumentów źródła objętego zgodą `indexed` |
| `nexus.search.internal` | `nexus-memory-service` (`/internal/extract`); `nexus-<id>-service` aplikacji z powłoką i `nexus-home-service` (`/internal/accounts/{sub}/suggest`) | trasy z rozdz. 3.2 |
| klient poufny `nexus-search-service` | API i indeksator `nexus-search` | zakresy `nexus.mail.internal`, `nexus.cloud.internal`, `nexus.photos.internal`, `nexus.contacts.internal`, `nexus.calendar.internal`, `nexus.chat.internal`, `nexus.billing.internal`, `nexus.identity.internal`, `nexus.home.internal`, `nexus.memory.internal`; wymiana tokenu (RFC 8693, `tozsamosc.20`) na `aud = nexus-memory`, `nexus.memory.read` tylko przy `nexus_plan=premium` |

## 4. Model danych

Baza `nexus_search` w instancji PostgreSQL platformy (5436; przedsionki w klastrze 5434), rola DML `nexus_search_app` bez `BYPASSRLS` i bez własności tabel, rola DDL `nexus_search_migrator`; migracje Alembic w fazach `expand` / `data` / `contract`. Indeks jest **danymi pochodnymi**: można go w całości odbudować z aplikacji źródłowych (`POST /reindex`, `reindex.py`), więc nie jest magazynem prawdy żadnej informacji.

Konfiguracja wyszukiwania pełnotekstowego (migracja Alembic, sprawdzona na PostgreSQL 18.6 serwera — rozdz. 10.3):

```sql
CREATE EXTENSION IF NOT EXISTS unaccent;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE TEXT SEARCH DICTIONARY polish_ispell (TEMPLATE = ispell, DictFile = pl_pl, AffFile = pl_pl, StopWords = polski);
CREATE TEXT SEARCH CONFIGURATION polish (COPY = simple);
ALTER TEXT SEARCH CONFIGURATION polish
  ALTER MAPPING FOR asciiword, asciihword, hword_asciipart, word, hword, hword_part WITH polish_ispell, simple;
```

| Tabela | Kolumny | Klucze i indeksy | Rola |
|---|---|---|---|
| `documents` | `id uuid` (UUIDv7), `user_id uuid NOT NULL`, `source`, `source_id`, `kind`, `title`, `title_norm` (tytuł bez diakrytyków, małe litery), `body_excerpt`, `body_text`, `people jsonb`, `facets jsonb`, `acl_users uuid[]`, `acl_orgs uuid[]`, `acl_groups text[]`, `deep_link`, `sensitivity`, `source_version`, `created_at`, `updated_at`, `indexed_at`, `tsv tsvector` (wagi: A `title`, B `people`, C `body_text`; konfiguracja `polish`), `tsv_plain tsvector` (`simple` po `unaccent`) | PK `(user_id, id)`; `UNIQUE (user_id, source, source_id)`; `PARTITION BY HASH (user_id)` 16 partycji; GIN `tsv`, `tsv_plain`, `title_norm gin_trgm_ops`, `acl_users`, `acl_groups`; B-tree `(user_id, source, updated_at DESC)` | indeks przekrojowy |
| `acl_group_members` | `group_key`, `member_user_id`, `source`, `verified_at` | PK `(group_key, member_user_id)`; `INDEX (member_user_id)` | członkostwa grup udostępnień |
| `source_state` | `user_id`, `source`, `enabled`, `cursor`, `documents`, `last_indexed_at`, `reindex_state` (`idle`/`running`/`failed`) | PK `(user_id, source)` | stan źródła na użytkownika |
| `index_failures` | `id bigint`, `user_id`, `source`, `source_id`, `event_id`, `attempts`, `last_error` (bez treści), `next_attempt_at`, `created_at` | PK `id`; `INDEX (next_attempt_at)` | ponowienia pobrań (1 s → 15 min, 8 prób) |
| `reindex_runs` | `id uuid`, `user_id`, `sources text[]`, `requested_by` (`user`/`system`/`migration`), `started_at`, `finished_at`, `documents`, `failures` | PK `id`; `INDEX (user_id, started_at DESC)` | limit 1/24 h; źródło `search.reindex.*` |
| `user_settings` | `user_id`, `disabled_sources text[]`, `web_safe_search` | PK `user_id` | ustawienia (część eksportu) |
| `settings_catalog` | `id`, `title`, `keywords`, `deep_link`, `tsv` | PK `id` | katalog ustawień i pomocy (bez `user_id`), ładowany z artefaktu budowy głównej |
| `deletion_runs` | `deletion_id`, `user_id`, `received_at`, `completed_at`, `counts jsonb`, `receipt_sent_at` | PK `deletion_id`; `INDEX (user_id)`; bez RLS użytkownika, bez treści | idempotencja usunięcia, blokada zapisu (D-17); czyszczenie po 30 dniach |
| `processed_events` | `group_name`, `event_id`, `processed_at` | PK `(group_name, event_id)` | idempotencja konsumentów; czyszczenie po 8 dniach |
| `event_outbox` | DDL `architektura-nexus.md` zał. A.5 | indeks częściowy nieopublikowanych | publikacja `search.*` |

Izolacja w bazie (druga granica obok warunku `user_id` w każdym zapytaniu — `query/builder.py` nie ma wersji funkcji bez użytkownika):

```sql
ALTER TABLE documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE documents FORCE ROW LEVEL SECURITY;
CREATE POLICY documents_read ON documents FOR SELECT USING (
  user_id = current_setting('search.user_id')::uuid
  OR current_setting('search.user_id')::uuid = ANY (acl_users)
  OR acl_orgs && string_to_array(current_setting('search.org_ids', true), ',')::uuid[]
  OR acl_groups && ARRAY(SELECT group_key FROM acl_group_members
                         WHERE member_user_id = current_setting('search.user_id')::uuid));
CREATE POLICY documents_write ON documents FOR ALL USING (user_id = current_setting('search.user_id')::uuid)
  WITH CHECK (user_id = current_setting('search.user_id')::uuid);
ALTER TABLE acl_group_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE acl_group_members FORCE ROW LEVEL SECURITY;
CREATE POLICY acl_group_members_own ON acl_group_members FOR ALL
  USING (member_user_id = current_setting('search.user_id')::uuid)
  WITH CHECK (member_user_id = current_setting('search.user_id')::uuid);
```

`search.user_id` i `search.org_ids` ustawiane `SET LOCAL` w każdej transakcji — z tokenu (API) albo z pola `subject` koperty zdarzenia (indeksator; dla `chat.member.*` i `calendar.calendar.*shared` jest to członek grupy, więc zapis członkostwa przechodzi przez tę samą politykę). Usuwanie konta działa z `SET LOCAL` usuwanego użytkownika, więc żadna rola nie potrzebuje `BYPASSRLS`. Te same polityki „własnego wiersza” dla `source_state`, `index_failures`, `reindex_runs`, `user_settings`.

Nie zapisuje się: tekstu zapytań w bazie i dziennikach (metryki liczą tylko czas i liczbę wyników), historii ostatnich wyszukiwań (tylko w przeglądarce), wyników wyszukiwania w sieci. Valkey składnika (użytkownik ACL `nexus_search`, klucze `search:*`): `search:quota:<sub>:<RRRRMMDD>`, `search:budget:<RRRRMM>`, `search:query:<sub>:<query_id>` (600 s, Premium), `search:org_revoked:<sub>:<org_id>` (15 min), `search:deleted:<sub>` (do wygaśnięcia ostatniego tokenu), `search:plan:<sub>`, `search:session:<id>` (sesja BFF).

## 5. Zależności

| Składnik | Kierunek | Interfejs | Kroki Search | Charakter |
|---|---|---|---|---|
| `tozsamosc` | korzysta z | JWKS i `nexus-identity-client` (`tozsamosc.07`), klienci `nexus-search-web` i `nexus-search-service` z zakresami z rozdz. 3.6, zakres `nexus.search.internal` dla klientów aplikacji (`tozsamosc.05`), koordynator usunięcia i eksportu (`tozsamosc.16`), wymiana tokenu (`tozsamosc.20`); zdarzenia `identity.*` | `search.01`, `search.05`, `search.10`, `search.15` | twarda |
| `platnosci` | korzysta z | API uprawnień (`platnosci.U04`): `search.web_per_day`, proponowany `search.web_agent_per_day`; `billing.entitlements.changed` (`platnosci.P10`) | `search.03`, `search.12` | twarda |
| `platforma` | korzysta z | baza i role (`platforma.E12`), Valkey z ACL (`platforma.E13`), miejsce składnika (`platforma.E24`), `doctor` (`platforma.E17`); potok: szablon (`platforma.W06`), artefakt (`platforma.W07`), przedsionek repozytorium (`platforma.W08`), produkcja wewnętrzna (`platforma.W09`), budowa główna (`platforma.W10`), przedsionek ekosystemu (`platforma.W11`), promocja publiczna (`platforma.W12`); obserwowalność (`r12.02`, `r12.25`) | `search.01`, `search.02`, `search.16`, `search.18`, `search.19` | twarda |
| `design` | korzysta z | `@nexus/design-react` i komponenty Lit (`design.06`, `design.07`), `@nexus/design-shell` z polem wyszukiwania powłoki (`shell/suggest`) i `ExtensionSlot` (`design.10`) | `search.13`, `search.14`, `search.15` | twarda |
| `home` | korzysta z | rejestr aplikacji z adresami (`home.07`), kontekst powłoki (`home.15`), katalog ustawień z budowy głównej | `search.03`, `search.13`, `search.14` | twarda |
| `solutions/04-r04.md` | korzysta z | rejestr typów (`r04.R02`), Valkey szyny (`r04.R03`), `nexus-events` (`r04.R04`), `check-events` (`r04.R06`), zestawy usuwania i eksportu (`r04.R10`, `r04.R11`), deklaracja i kontrole punktów (`r04.K01`–`r04.K05`), szkielet (`r04.K07`), szablon (`r04.K08`) | `search.01`, `search.05`, `search.08`, `search.10`, `search.15` | twarda |
| `mail` | korzysta z | `search-documents`, zdarzenia `mail.message.*`, `mail.mailbox.deleted` (`mail.05`) | `search.09` | twarda dla źródła `mail` |
| `cloud` | korzysta z | `search-documents` z `content_url` i `path_prefix` (`cloud.14`), zdarzenia `cloud.file.*`, `cloud.folder.created`, `cloud.share.created`, `cloud.share.deleted` (`cloud.13`) | `search.07`, `search.09` | twarda dla źródła `cloud` |
| `photos` | korzysta z | `search-documents`, zdarzenia `photos.photo.*`, `photos.album.*` (`photos.10`) | `search.09` | miękka |
| `calendar` | korzysta z | `search-documents` (wydarzenia, zadania, notatki), `search-acl-groups`, zdarzenia `calendar.*` (`calendar.09`, `calendar.10`) | `search.09` | twarda dla źródła `calendar` |
| `contacts` | korzysta z | `search-documents`, zdarzenia `contacts.contact.*`, `contacts.group.*` (`contacts.08`) | `search.09` | twarda dla źródła `contacts` |
| `chat` | korzysta z | `search-documents`, `search-acl-groups`, zdarzenia `chat.message.*`, `chat.conversation.created`, `chat.member.*` (`chat.11`) | `search.09` | miękka |
| `one` | dostarcza dla | `<nexus-search-box>` (Lit, `search.13`) i `/suggest`; Nexus One dostarcza pozycję „Nexus Search” na liście wyszukiwarek (`one.19`) | `search.14` | miękka |
| `memory` | korzysta z / dostarcza dla | korzysta: `grants/check`, `access-log` (`memory.07`), `POST /api/memory/v1/search`, zdarzenia `memory.grant.*`; dostarcza: `search.document.*`, `search.source.disabled`, `/documents/{id}/text`, `/internal/extract` (`memory.08`) | `search.15` | twarda dla Premium, brak w Free |
| `agent-nexus` | dostarcza dla | `/search`, `/web`, `/queries/{id}` tokenem z wymiany `nexus.search.read` (konektor `search` w `architektura-agent-nexus.md`) | `search.15` | miękka |
| `wallet`, `password` | brak | poza indeksem (D-05); `wallet` po decyzji O-05 | — | — |

## 6. Przejście kodu

| Ścieżka źródłowa | Miejsce docelowe | Działanie |
|---|---|---|
| `nexus-ai/backend/nexus/research/web.py:505–597` (`_DuckDuckGoParser`, `_unwrap_ddg`, `web_search`) | `nexus_search/web/providers/searxng.py` (gałąź SearXNG, deduplikacja, limity 300/1000/500 znaków) | przenieść gałąź SearXNG; parser DuckDuckGo HTML **wygasić** (nieoficjalne pobieranie strony wyników, okresowe blokady — `docs/moduly/research.md:98`) |
| `nexus-ai/backend/nexus/research/web.py:1–502` (`fetch_page`, `check_url`, ochrona SSRF) | rdzeń `nexus-agent` (D-12, `architektura-agent-nexus.md` D31) | Search nie pobiera stron |
| `nexus-ai/backend/nexus/tools/research.py:106–124` (`WebSearchInput`, `web_search_tool`) | `nexus-agent`: konektor `web_search` wołający `GET /api/search/v1/web` | przenosi `agent-nexus`; Search dostarcza API |
| `nexus-ai/backend/nexus/config.py:219` `research_searxng_url` | `NEXUS_SEARCH_WEB_SEARXNG_URL` | przenieść |
| `nexus-ai/backend/nexus/research/store.py:316–346` `extract_file_text` | `nexus_search/extract/text.py` | przenieść (PDF, HTML, tekst) |
| `nexus-ai/backend/nexus/tools/files.py:217–232` `_tika_text` | `nexus_search/extract/tika.py` | przenieść; własny proces z `-Xmx` i limitem czasu |
| `nexus-ai/backend/nexus/cloud_service.py:304–323` (WebDAV `SEARCH`) i `api/modules/cloud.py:237` `/szukaj` | zostaje w `nexus-cloud` jako wyszukiwanie po nazwie wewnątrz aplikacji (`GET /api/cloud/v1/search`) | bez przeniesienia |
| `nexus-ai/backend/nexus/api/modules/poczta.py:350–364`, `mail.py:722` (IMAP `SEARCH`) | brak | wygasza się z modułem poczty Nexus AI (webmail Nexus Mail, JMAP `Email/query`) |
| `nexus-mail/packages/domain/src/search.ts` (+ `search.test.ts`) | `nexus_search/query/parser.py` + `tests/query/test_parser.py` | przenieść składnię i przypadki testowe |
| `nexus-ai/frontend/src/shell/Paleta.tsx`, `polecenia.ts` (Ctrl K, tryby, opóźnienie 200 ms) | wzorzec pola w `@nexus/design-shell` i `packages/search-ui` | przenieść wzorzec; akcja „Zapytaj asystenta” tylko jako działanie Premium `search.box.ask_agent` |
| `nexus-ai/backend/nexus/knowledge.py:163–189` (`search(owner_id=None)` zwraca fragmenty wszystkich kont, gdy brak filtra) | — | lekcja: w Search `user_id` jest parametrem obowiązkowym i dodatkowo egzekwowany przez RLS |
| `knowledge.py`, Qdrant | `nexus-memory` | granica: Search nie korzysta z Qdranta |

Do zbudowania od nowa: BFF, indeksator, schemat i konfiguracja FTS, grupy udostępnień, usługa zapytań i podpowiedzi, składanie adresów z rejestru aplikacji, kontrakt `search-documents` i `search-acl-groups`, odwzorowania sześciu źródeł, cykl życia konta, zestaw wzorcowy trafności, interfejs wyników, `@nexus/search-ui`, adapter dostawcy wyszukiwania w sieci, wejście Premium.

## 7. Punkty rozszerzeń Premium (`architektura-nexus.md` zał. A.8)

W kotwicy aplikacja umieszcza wyłącznie komponent `ExtensionSlot` z `@nexus/design-shell` (`design.10`); widoczność ustala powłoka z kontekstu powłoki. W Free `hidden` nie tworzy węzła DOM, `teaser` renderuje zaślepkę z `data-testid` = `place.trigger`; pokazanie wysyła `kind: "viewed"` (raz na sesję), kliknięcie `kind: "activated"` do `POST /api/search/v1/premium-extension-events` i przenosi na `{home}/premium?from=<extension_id>`. Tekst zapytania nie przechodzi przez `data` (tylko identyfikatory i parametry) — usługa Premium czyta go przez `GET /api/search/v1/queries/{query_id}`; `query_id` powstaje wyłącznie w Premium, gdy powłoka zgłosi aktywny slot. Wywołanie działania wykonuje powłoka (`POST /api/agent/v1/actions`); serwer Search nie woła usług Premium poza ścieżką Memory z rozdz. 7.1.

| `id` | `place` (`view`, `placement`, `anchor`, `route`) | `action` | `data` | `user_input` | `required_scopes` | `free_behavior` | `premium_provider` |
|---|---|---|---|---|---|---|---|
| `search.results.answer` | `results`, `search_results`, `results.header`, `/` | `answer` | `query_id` (`uuid`, wymagane), `tab` (`enum`: `data`, `web`, wymagane) | false | `nexus.agent`, `nexus.search.read` | `teaser` | `agent` |
| `search.results.semantic` | `results`, `search_results`, `results.semantic-section`, `/` | `semantic` | `query_id` (`uuid`, wymagane) | false | `nexus.agent`, `nexus.search.read`, `nexus.memory.read` | `teaser` | `memory` |
| `search.box.ask_agent` | `shell_box`, `toolbar`, `suggestions.footer`, `/` | `ask_agent` | `query_id` (`uuid`, wymagane) | true (doprecyzowanie pytania w panelu Agenta powłoki) | `nexus.agent`, `nexus.search.read` | `hidden` | `agent` |
| `search.result.summarize` | `result_preview`, `side_panel`, `result.preview`, `/` | `summarize` | `document_id` (`uuid`, wymagane) | false | `nexus.agent`, `nexus.search.read` | `hidden` | `agent` |

Wspólne pola: `place.surface = "web"`, `status: "planned"`, `title_key` = `premium.<id>`, `place.trigger` = `premium-<id z myślnikami>`.

Fragment deklaracji:

```json
{
  "schema_version": 1,
  "app": "search",
  "extensions": [
    {
      "id": "search.results.answer",
      "app": "search",
      "place": {
        "surface": "web",
        "view": "results",
        "anchor": "results.header",
        "placement": "search_results",
        "route": "/",
        "trigger": "premium-search-results-answer"
      },
      "action": "answer",
      "title_key": "premium.search.results.answer",
      "data": [
        { "name": "query_id", "type": "uuid", "required": true },
        { "name": "tab", "type": "enum", "required": true }
      ],
      "user_input": false,
      "required_scopes": ["nexus.agent", "nexus.search.read"],
      "free_behavior": "teaser",
      "funnel": {
        "viewed": "search.premium_extension.viewed",
        "activated": "search.premium_extension.activated"
      },
      "premium_provider": "agent",
      "status": "planned"
    }
  ]
}
```

### 7.1 Dostęp Agenta Nexus i Memory do indeksu

Każde wywołanie z tokenem z wymiany (`/search`, `/web`, `/queries/{id}`, `/documents/{id}/text`): token z `act` przy `nexus_plan=free` → 402; `grant_id` na liście cofnięć `memory:revoked_grant:<grant_id>` → 403 `wymagana-zgoda`; sprawdzenie zgody (`GET /api/memory/v1/internal/grants/check`, pamięć podręczna 60 s unieważniana zdarzeniami `memory.grant.*`) i odfiltrowanie źródeł bez zgody; wpis w dzienniku dostępu Memory (`POST /api/memory/v1/internal/access-log`: `service=search`, `operation=search`/`read`, `app`, `object_refs` = zwrócone `{source, source_id}`, `run_id` z tokenu, `grant_id`, `result`). Wpis wysyła Search niezależnie od raportu agenta — agent nie może go pominąć.

Źródła dostępne dla agenta to wyłącznie sześć źródeł indeksu (rozdz. 10.4), każde za zgodą z katalogu zgód Memory. Dane Nexus Password, Nexus Wallet i historia Nexus One nie są w indeksie, więc nie są dostępne przez Search także w Premium. Scalanie z wyszukiwaniem semantycznym (Reciprocal Rank Fusion, limit czasu Memory 400 ms, sekcja „Z pamięci”) — `solutions/06-r06.md` rozdz. 9.3.

## 8. Bezpieczeństwo i limity Free

| Sprawa | Ustalenie |
|---|---|
| Izolacja | warunek `user_id` obowiązkowy w `builder.py` + RLS `FORCE` + 404 dla cudzych dokumentów; testy w `tests/isolation` (`search.11`) |
| Udostępnienia | widoczność przez `acl_users`, `acl_orgs`, `acl_groups` dostarczane przez źródło; odebranie dostępu = zdarzenie aplikacji → natychmiastowe usunięcie członkostwa albo ponowne pobranie dokumentu; nadanie dostępu tylko po potwierdzeniu w źródle |
| Dane szyfrowane E2E | tylko `metadata_only`; treść nigdy nie trafia do indeksu |
| `deep_link` | wyłącznie ścieżki względne wobec korzenia aplikacji; adres bezwzględny składany z rejestru aplikacji (brak otwartego przekierowania); wyniki z sieci nie są zapisywane |
| Ekstrakcja tekstu | pliki ≤ 10 MB, tekst ≤ 200 000 znaków (`NEXUS_SEARCH_EXTRACT_MAX_MB`, wartość wspólna z Memory; w Nexus AI `research_page_max_mb = 8`), Tika w osobnym procesie z `MemoryMax` jednostki i limitem czasu 60 s; obrazy, audio i wideo — tylko metadane (OCR i transkrypcja to Premium) |
| Limity Free | wartości wyłącznie z API uprawnień `nexus-billing`: `search.web_per_day` (`struktura-ekosystemu.md` 3.3, decyzja O-16); indeks własnych danych bez limitu liczby dokumentów — ochrona techniczna przez `body_text` ≤ 16 000 znaków; limit zapytań API na minutę jako konfiguracja usługi (`NEXUS_SEARCH_RATE_LIMIT_PER_MINUTE`) |
| Wyszukiwanie w sieci | zapytanie do dostawcy wysyłane przez serwer bez identyfikatora użytkownika, adresu IP klienta i ciasteczek; adresy wyników bezpośrednie |
| Dzienniki | bez tekstu zapytań i treści dokumentów; `request_id`, czas, liczba wyników, źródła |
| Sesja i tokeny | BFF z ciasteczkiem `__Host-`; tokeny tylko po stronie serwera; podpowiedzi z innych aplikacji przez ich BFF (bez CORS) |
| Konto usunięte | po przyjęciu usunięcia każde żądanie z tokenem tego `sub` → 401 `konto-nieaktywne`; spóźnione zdarzenia aplikacji nie odtwarzają dokumentów (D-17) |

## 9. Dane do runbooka

| Pozycja | Wartość |
|---|---|
| Usługi | `danaco-nexus-search.service` (uvicorn: API i BFF na 9360, wewnętrzne na 9361), `danaco-nexus-search-indexer.service` (grupy `search.indexer` i `search.events`, ponowienia, przekaźnik `event_outbox`; `/health/*` i `/metrics` na 9362), `danaco-nexus-search-reconcile.timer` + `.service` (uzgadnianie nocne 03:30 UTC: listy `search-documents` i `search-acl-groups` wobec indeksu, usunięcie sierot), `danaco-nexus-search-migracje.service`; przyrostki: przedsionek ekosystemu `-test`, przedsionek składnika `-przedsionek` |
| Konta | `nexus-search`, `nexus-search-test`, `nexus-search-przedsionek` (`architektura-platforma.md` część E 5.1) |
| Porty | rozdz. 0.1; nasłuch wyłącznie `127.0.0.1`; Caddy kieruje ruch tylko na port `+0` |
| Kontrola zdrowia | `curl -fsS 127.0.0.1:9360/health/live`; `curl -fsS '127.0.0.1:9360/health/ready?rodzaj=lekka'`; `curl -fsS 127.0.0.1:9362/health/ready`; `nexus-doctor --kontrola search` |
| Magazyny | PostgreSQL `nexus_search` (przedsionki: klaster 5434); Valkey szyny: grupy `search.indexer`, `search.events`, strumienie martwych; Valkey składnika (`nexus_search`): klucze z rozdz. 4 |
| Sekrety | klucz prywatny klientów `nexus-search-web` i `nexus-search-service` (`private_key_jwt`), klucz sesji BFF, klucz API dostawcy wyszukiwania w sieci (po decyzji O-07) — przez `LoadCredential` (`platforma.E16`) |
| Zimny start | PostgreSQL → `danaco-nexus-search-migracje` → API (`ready` czeka na załadowanie słownika ispell w puli) → indeksator (wznawia od ostatniego `XACK`; oczekujące przejmuje `XAUTOCLAIM`; przekaźnik wysyła zaległe `event_outbox`); może startować przed źródłami |
| Odbudowa indeksu | `nexus-search-cli reindex --all --rate 50/s` (pełna odbudowa z aplikacji źródłowych; indeks nie wymaga kopii zapasowej — rekomendacja D-11) |
| Zależności zewnętrzne | dostawca wyszukiwania w sieci (D-06) |
| Objawy i reakcje | rosnąca zaległość (`nexus_events_lag_seconds{group="search.indexer"}`, `nexus_search_indexer_lag_seconds`) → sprawdzić dostępność API źródła; `index_failures` > 1 000 → alert, `nexus-search-cli failures retry`; wpisy w strumieniu martwych → `nexus-events requeue --group search.indexer` (albo `search.events`); `ready` 503 z `slownik-polish-ispell` `ok=false` → plik `pl_pl.dict` w `tsearch_data` instalacji PostgreSQL; `outbox` `ok=false` → przekaźnik indeksatora; brak potwierdzenia usunięcia > 48 h → błąd `doctor` koordynatora — sprawdzić `lifecycle.deletion` i `deletion_runs` |

## 10. Rozstrzygnięcia projektowe (`solutions/06-r06.md`)

### 10.1 Stan wyjściowy (fakty z kodu)

| Obszar | Stan | Źródło |
|---|---|---|
| Wyszukiwanie w sieci | `web_search`: SearXNG, gdy ustawiono `research_searxng_url`, inaczej pobranie strony `https://html.duckduckgo.com/html/` (POST, `kl=pl-pl`) i parsowanie HTML klasą `_DuckDuckGoParser`; wyniki przycinane do 300/1000/500 znaków, deduplikacja adresów | `research/web.py:505–597`, `config.py:218–219` |
| Użycie | wyłącznie jako narzędzie agenta `web_search` — dziś funkcja AI, nie produktu | `tools/research.py:106–124`, `docs/moduly/research.md:45, 89–99` |
| Dostępność | DuckDuckGo HTML „może okresowo blokować zapytania automatyczne”; na serwerze `danaco-szukaj` (SearXNG 127.0.0.1:8899, AGPL-3.0, użycie wewnętrzne) | `docs/moduly/research.md:98`, skill `searxng` |
| Wyszukiwanie semantyczne | Qdrant, jedna kolekcja na instalację; filtr `owner_id` opcjonalny — bez niego wyniki wszystkich kont | `knowledge.py:163–189` |
| Pliki | WebDAV `SEARCH` z `d:like` po `displayname` (tylko nazwa) | `cloud_service.py:53–62, 304–323` |
| Poczta (Nexus AI) | IMAP `SEARCH` na żywo, jeden folder, limit 100 | `api/modules/poczta.py:350–364`, `mail.py:722` |
| Poczta (Nexus Mail) | JMAP `Email/query` z operatorami (`domain/search.ts`); dla wiadomości E2E wyszukiwanie serwerowe niemożliwe | `PROGRESS.md` F7, `docs/adr/0011-szyfrowanie.md:14, 24` |
| Kontakty (Nexus Mail F8) | filtr `text` kart JMAP dopasowuje całe słowa, bez prefiksu | `PROGRESS.md` F8 |
| Zdarzenia Stalwarta | webhooki `delivery.*`, `queue.*`, `smtp.*`, `auth.*` (ślad wiadomości), nie zmiany zawartości skrzynek | Nexus Mail ADR-0019 |
| Nexus One — zakładki i historia | serwer Sync przechowuje `specifics` jako nieprzezroczyste bajty; ADR-0014 wymusza `CUSTOM_PASSPHRASE`; w Chromium typ `HISTORY` nie synchronizuje się przy włączonym szyfrowaniu | `nexus-account/service/drizzle/0002_sync_protocol.sql`, ADR-0014, `data_type.cc:101–108, 735–744` |
| Nexus One — wybór wyszukiwarki | łatka 0009 włącza ekran wyboru; podpowiedzi omniboksu domyślnie wyłączone (ADR-0010, ADR-0036) | `patches/0009-nexus-privacy-defaults.patch` |
| Paleta poleceń | Ctrl K, wyniki z wielu modułów pobierane osobno po stronie klienta, opóźnienie 200 ms, akcja „Zapytaj asystenta” | `frontend/src/shell/Paleta.tsx` |

Wniosek: dziś nie istnieje żadne wyszukiwanie przekrojowe; każde wyszukiwanie działa w jednej aplikacji, na żywo i bez polskiej odmiany. Jedyny istniejący indeks (Qdrant) ma opcjonalną granicę konta.

### 10.2 Decyzje

Pełne uzasadnienia i warianty odrzucone: `solutions/06-r06.md` rozdz. 3. Porównanie silników (D-02), które rozstrzygnęło wybór:

| Kryterium | **PostgreSQL 18 FTS** (`polish_ispell` + `unaccent` + `pg_trgm`) | Meilisearch 1.54 CE | Typesense 30.2 | OpenSearch | Tantivy | SQLite FTS5 |
|---|---|---|---|---|---|---|
| Polska odmiana | **tak** — sprawdzone: `faktury`→`faktura`, `kubków`→`kubek`, `spotkaniu`→`spotkanie`, `Łodzi`→`łódź` | nie (sprawdzone na serwerze, skill `meilisearch` §4.3) | brak polskiego stemmera | tak (`analysis-stempel`) | brak w standardowym zestawie | nie |
| Zapytania bez znaków (`lodz`) | tak — kolumna `simple`+`unaccent` | nie (`ł` nie jest sprowadzane do `l`) | częściowo | tak | wymaga własnego filtru | tak |
| Literówki | częściowo: `pg_trgm` na tytułach i nazwach | tak | tak | tak | tak | nie |
| Izolacja per użytkownik | **RLS `FORCE` + warunek w zapytaniu + partycje** | tokeny najemcy, filtr w aplikacji | klucze z filtrem | DLS w module bezpieczeństwa | do napisania | plik na konto |
| Usuwanie | transakcyjne, natychmiastowe | asynchroniczne zadania | synchroniczne | asynchroniczne odświeżanie | do napisania | natychmiastowe |
| Zasoby serwera | istniejąca instancja platformy | nowa usługa | indeks w RAM | JVM, sterta ≥ 1–2 GB | usługa do napisania | tysiące plików |
| Licencja | PostgreSQL | MIT | GPL-3.0 | Apache-2.0 | MIT | domena publiczna |
| Dostępność na serwerze | jest (PostgreSQL 18.6, `tsearch_data/pl_pl.*`, `polski.stop`) | jest | jest | brak — nowy pakiet (straż pakietów) | brak | jest |

| Nr | Decyzja (skrót) |
|---|---|
| D-01 | jeden indeks centralny w `nexus-search`, zasilany zdarzeniami i trasą `search-documents` |
| D-02 | silnik PostgreSQL 18 FTS; punkt rewizji: p95 `/suggest` > 120 ms albo słaba trafność literówek → podpowiedzi (tylko tytuły i kontakty) na Meilisearch z tokenami najemcy, pełne wyszukiwanie zostaje w PostgreSQL |
| D-03 | zdarzenie niesie tylko identyfikator; indeksator pobiera bieżący dokument; uzgadnianie nocne |
| D-04 | historia i zakładki Nexus One wyłącznie lokalnie (`<nexus-search-box>`); serwerowy indeks historii tylko po decyzji O-04 (krok `one.29`) |
| D-05 | wyłączenia: Password całkowicie; Wallet (przepustki do decyzji O-05, dane finansowe zawsze); historia i zakładki One; treści E2E tylko `metadata_only`; współrzędne GPS zdjęć nigdy (najwyżej `place_name`); dane usług Premium poza indeksem Free; zawartość obrazów, audio i wideo poza Free |
| D-06 | wyszukiwanie w sieci przez adapter `WebSearchProvider`; rekomendacja: płatne API niezależnego indeksu z limitem dziennym na konto i budżetem miesięcznym z wyłącznikiem, przekierowanie jako rezerwa; SearXNG wyłącznie dev i przedsionki; dla agenta osobny licznik `search.web_agent_per_day` — **decyzja właściciela O-07** |
| D-07 | udostępnienia przez `acl` dokumentu właściciela i grupy udostępnień; odebranie natychmiast, nadanie po potwierdzeniu |
| D-08 | bez zapisu zapytań po stronie serwera i bez podpowiedzi z sieci; wyjątek: `query_id` 600 s w Premium |
| D-09 | `body_text` ≤ 16 000 znaków w indeksie |
| D-10 | jedna ekstrakcja tekstu w ekosystemie — `nexus-search`; Memory woła `/internal/extract` (`architektura-memory.md` D-08) |
| D-11 | indeks bez kopii zapasowej (dane pochodne); rekomendacja — decyzja o automatyzacji kopii należy do właściciela |
| D-12 | pobieranie stron (`web_fetch_page`) w rdzeniu `nexus-agent`, nie w Search (`architektura-agent-nexus.md` D31) |
| D-13 | `deep_link` względny wobec korzenia aplikacji; adres z rejestru aplikacji Nexus Home |
| D-14 | zakresy: `nexus.search.write` (BFF strony Search), `nexus.search.read` (Nexus One bez `act`, Agent Nexus z `act`), `nexus.search.internal` (podpowiedzi powłoki, ekstrakcja), `nexus.<id>.internal` (indeksator wobec aplikacji); jeden klient `nexus-search-service` |
| D-15 | zdarzenia własne `search.*` tylko z odbiorcami w rejestrze (rozdz. 3.5) |
| D-16 | grupa `search.indexer` czyta wyłącznie strumienie aplikacji źródłowych; `search.events` — `identity`, `billing`, `home`, `memory` |
| D-17 | blokada zapisu po żądaniu usunięcia: `upsert` odrzuca dokument, gdy `sub` jest w `deletion_runs` albo w `search:deleted:<sub>` |

### 10.3 Weryfikacja słownika polskiego (wykonana 2026-10-03)

Próbny klaster PostgreSQL 18.6 (`initdb --locale-provider=icu --icu-locale=pl-PL` w `$TMPDIR`, usunięty po próbie), konfiguracja z rozdz. 4:

| Sprawdzenie | Wynik |
|---|---|
| `ts_lexize('polish_ispell', 'faktury' / 'kubków' / 'Łodzi' / 'spotkaniu')` | `{faktura}`, `{kubek}`, `{łodzi,łódź}`, `{spotkanie,spotkać}` |
| `to_tsvector('polish','Faktura za wynajem biura w Łodzi') @@ websearch_to_tsquery('polish','faktury łódź')` | `true` |
| wariant `unaccent` po obu stronach: zapytanie `faktury lodzi` | `true` |
| `similarity('Kowalski','Kowalsky')` | 0,636 |
| pierwsze użycie słownika w nowym połączeniu | ≈ 150–155 ms; kolejne zapytania 0,06 ms |

### 10.4 Źródła indeksu i kontrakt dostarczania na aplikację

| Aplikacja (repozytorium) | `source` | `kind` | `title` / treść indeksowana | `facets` | `acl` | Zdarzenia zmian | Trasa dokumentu (krok aplikacji) |
|---|---|---|---|---|---|---|---|
| Nexus Mail (`nexus-mail`) | `mail` | `message` | temat; tekst treści (część `text/plain` albo HTML po oczyszczeniu) ≤ 16 000 znaków; `people` | `mailbox_ids`, `has_attachment`, `thread_id` | pusty (Free: jedna skrzynka) | `mail.message.received`, `.updated`, `.deleted`, `mail.mailbox.deleted` | `GET /api/mail/v1/internal/search-documents/{accountId:emailId}?user_id=` — `mail.05`; E2E → `metadata_only` |
| Nexus Cloud (`nexus-cloud`) | `cloud` | `file`, `folder` | nazwa, ścieżka; tekst z ekstrakcji (`content_url`) | `mime`, `path`, `size` | `users` = odbiorcy udziałów typu `user` bez wygasłych | `cloud.file.created`, `.updated`, `.moved`, `.deleted` (także `node_type = folder`), `.restored`, `.purged`, `cloud.folder.created`, `cloud.share.created`, `cloud.share.deleted` — `cloud.13` | `GET /api/cloud/v1/internal/search-documents/{fileid}?user_id=`, lista z `path_prefix`, `content_url` — `cloud.14` |
| Nexus Photos (`nexus-photos`) | `photos` | `photo`, `album` | nazwa pliku, nazwa albumu, opis użytkownika, nazwa miejsca (bez GPS) | `taken_at`, `album_ids`, `mime`, `place_name` | pusty w Free 1.0 | `photos.photo.created`, `.updated`, `.deleted`, `photos.album.created`, `.updated`, `.deleted` | `GET /api/photos/v1/internal/search-documents/{photo_id}?user_id=` — `photos.10` |
| Nexus Contacts (`nexus-contacts`) | `contacts` | `contact`, `contact_group` | imię i nazwisko, organizacja, adresy e-mail, telefony, notatka | `group_ids`, `book_id` | pusty | `contacts.contact.created`, `.updated`, `.deleted`, `.merged`, `contacts.group.created`, `.updated`, `.deleted` | `GET /api/contacts/v1/internal/search-documents/{contact:<id>\|group:<id>}?user_id=` — `contacts.08` |
| Nexus Calendar (`nexus-calendar`) | `calendar` | `event`, `task`, `note` | tytuł, opis, miejsce, uczestnicy; zadania; notatki (Nexus Notes, w tym notatki panelu Nexus One zapisywane przez API `nexus-calendar`) | `calendar_id`, `start_at`, `end_at`, `due_at`, `completed`, `list_id`, `folder` | `groups` = `calendar:calendar:<id>` | `calendar.event.*`, `calendar.task.created`, `.updated`, `.completed`, `.deleted`, `calendar.note.created`, `.updated`, `.deleted`, `calendar.calendar.shared`, `.unshared` — `calendar.09` | `…/search-documents/{event:<id>\|task:<id>\|note:<uuid>}` — `calendar.10`; wydarzenia powtarzalne jako jeden dokument |
| Nexus Chat (`nexus-chat`) | `chat` | `message`, `conversation` | treść wiadomości; nazwa rozmowy; `people` autor | `conversation_id` | `groups` = `chat:conversation:<id>` | `chat.message.created`, `.edited`, `.deleted`, `chat.conversation.created`, `chat.member.added`, `chat.member.removed` | `GET /api/chat/v1/internal/search-documents/{message_id}?user_id=` (`user_id` = autor) — `chat.11` |
| Nexus Home (`nexus-home`) | — | `setting` | katalog ustawień i pomocy | — | — | budowa główna | plik w artefakcie, bez `user_id` |
| Nexus One, Nexus Wallet, Nexus Password | — | — | poza indeksem (D-04, D-05) | — | — | — | — |

Kolejność włączania źródeł: `mail` → `cloud` → `contacts` → `calendar` → `photos` → `chat`; brak jednego źródła nie blokuje wydania z pozostałymi.

### 10.5 Izolacja per użytkownik i usuwanie danych

| Zdarzenie | Działanie | Termin |
|---|---|---|
| Zapytanie | `SET LOCAL search.user_id`, `search.org_ids` z tokenu (bez organizacji odebranych w ostatnich 15 min); warunek w zapytaniu + RLS; 404 dla cudzych `document_id` | test `search.11` |
| Usunięcie elementu w aplikacji | zdarzenie usunięcia → `DELETE`; zgubione zdarzenie → 404 przy uzgadnianiu → `DELETE` | p95 ≤ 10 s, najgorzej ≤ 24 h |
| Usunięcie folderu Cloud | `cloud.file.deleted` z `node_type = folder` → `DELETE` folderu i dokumentów o prefiksie jego `facets.path` | ≤ 10 s |
| Odebranie udostępnienia | `cloud.share.deleted` (także przy wygaśnięciu udziału) → ponowne pobranie dokumentu; `chat.member.removed`, `calendar.calendar.unshared` → usunięcie członkostwa bez weryfikacji | ≤ 10 s |
| Odejście z organizacji | `identity.organization.membership_changed` → organizacja odfiltrowana także z tokenów sprzed zmiany | ≤ 10 s |
| Wyłączenie źródła | `PATCH /settings` → `DELETE` dokumentów źródła; `search.source.disabled` (tylko konta Premium) | ≤ 60 s |
| Usunięcie konta | `identity.account.deleted` (grupa `search.events`) → wpis `deletion_runs` i `search:deleted:<sub>` (blokada zapisu, D-17) → jedna transakcja z `SET LOCAL` usuwanego `sub`: `documents`, `acl_group_members`, `source_state`, `index_failures`, `reindex_runs`, `user_settings`; Valkey: `search:query:<sub>:*`, `search:quota:<sub>:*`, `search:plan:<sub>` → `POST /api/identity/v1/internal/deletions/{sub}/receipts/search` z `{"deletion_id", "result": "deleted"}` (także dla konta nieznanego) → `XACK`; ponowienie → bez drugiego skutku; magazyn niedostępny → brak `XACK`, zdarzenie wraca do grupy; potem 401 `konto-nieaktywne` dla tokenów tego `sub`; identyfikator usuniętego użytkownika w `acl` cudzych dokumentów znika po usunięciu konta w aplikacjach źródłowych i najpóźniej po uzgadnianiu nocnym | potwierdzenie ≤ 15 min (konto 200 000 dokumentów ≤ 60 min) |
| Eksport konta | `identity.account.export_requested` (grupa `search.events`) → ZIP z `README.txt` i `settings.json` (`disabled_sources`, `web_safe_search`; indeks pochodny nie jest eksportowany) → `PUT /api/identity/v1/internal/exports/{export_id}/parts/search` z `Repr-Digest: sha-256=:<base64>:`; 201 przy przyjęciu, 200 przy powtórzeniu z tym samym skrótem | ≤ 30 min |
| Utrata Premium | indeks bez zmian (należy do Free); trasy i pola Premium → 402; publikacja `search.document.*` zatrzymana po `billing.entitlements.changed` | natychmiast |

### 10.6 Wpływ na aplikacje

#### 10.6.1 Co dostarcza każda aplikacja

| Aplikacja / składnik | Co musi dostarczyć | Nakład po stronie aplikacji (w jej planie) |
|---|---|---|
| `mail` | trasa `search-documents` (dokument, lista z kursorem stanu JMAP), zdarzenia `mail.message.*`, `mail.mailbox.deleted`, `sensitivity` dla E2E, test kontraktowy w kontroli jakości | 3 (`mail.05`) |
| `cloud` | zdarzenia `cloud.file.*` (z `node_type`), `cloud.folder.created`, `cloud.share.created` / `.deleted` z `file_id` i `recipient_user_id` (także przy wygaśnięciu udziału) — `cloud.13`; trasa z `content_url` i `path_prefix`, `acl.users` z udziałów — `cloud.14` | 3 (`cloud.13`, `cloud.14`) |
| `photos` | trasa `search-documents`, zdarzenia `photos.photo.*`, `photos.album.*`; nazwa miejsca bez współrzędnych | 1,5 (`photos.10`) |
| `calendar` | trasa dla `event`, `task`, `note`; `search-acl-groups`; zdarzenia `calendar.calendar.shared` / `.unshared` | 2,5 (`calendar.09`, `calendar.10`) |
| `contacts` | trasa i zdarzenia | 1,5 (`contacts.08`) |
| `chat` | trasa, `search-acl-groups` z aktywnymi członkami rozmowy, zdarzenia `chat.*` | 2 (`chat.11`) |
| `one` | brak trasy i zdarzeń (D-04); pozycja „Nexus Search” na liście wyszukiwarek (łatka 0009, adres `{app_base_url[search]}/?q={searchTerms}`), `<nexus-search-box>` z wynikami lokalnymi i podpowiedziami `/suggest` | 2 (`one.19`) |
| `wallet`, `password` | brak (D-05); `wallet` po decyzji O-05 — `wallet.13` | 0 (≈ 1,5 po O-05) |
| `home`, `design` | pole wyszukiwania w powłoce `@nexus/design-shell` z podpowiedziami przez BFF gospodarza (`shell/suggest`, `solutions/08-r08.md` R5), skróty `/` i Ctrl K, wstępny filtr `app:<bieżąca aplikacja>`, rola `combobox`; slot `search.box.ask_agent`; katalog ustawień i pomocy z budowy głównej; rejestr aplikacji z polem `url` | w planach `home` i `design` |
| `platnosci` | `search.web_per_day`, proponowany `search.web_agent_per_day`; `billing.entitlements.changed` | w planie `platnosci` |
| `tozsamosc` | klienci `nexus-search-web`, `nexus-search-service`; zakres `nexus.search.internal` dla klientów aplikacji z powłoką i `nexus-memory-service`; `deletion_consumers` z `search` | `tozsamosc.05`, `tozsamosc.16` |
| `memory` | przyjęcie `nexus-search-service` na `access-log` i `grants/check`; konsumpcja `search.document.*` i `search.source.disabled` (grupa `memory.indexer`); pobieranie tekstu `/documents/{id}/text` | `memory.07`, `memory.08` |
| `agent-nexus` | konektor `search` (`web_search`, wyszukiwanie danych, `/queries/{id}`) tokenem z wymiany `nexus.search.read` | w planie `agent-nexus` |

#### 10.6.2 Pozycje do kryteriów kroków aplikacji

Wspólny test: `nexus-search-contract test --base-url <aplikacja na przedsionku>` z pakietu `search.08` zielony w kontroli jakości aplikacji.

| Krok aplikacji | Pozycja | Test |
|---|---|---|
| `mail.05` | `?user_id=` obowiązkowy, element innego konta → 404; zakres `nexus.mail.internal`; `acl` pusty; `sensitivity=metadata_only` dla OpenPGP/S/MIME; `deep_link` względny; zdarzenie `mail.message.updated` | test kontraktowy; wiadomość zaszyfrowana → `body_text` pusty |
| `one.19` | pozycja „Nexus Search” z adresem z rejestru aplikacji; `<nexus-search-box>` z `@nexus/search-ui` (Lit); żadne żądanie do API Search nie zawiera adresów ani tytułów z historii | `newtab.mjs` |
| `cloud.13` | usunięcie folderu → jedno `cloud.file.deleted` z `node_type = folder`; `cloud.share.deleted` z `file_id`, `share_type`, `recipient_user_id`, także przy wygaśnięciu udziału | wygaśnięcie udziału → `cloud.share.deleted` ≤ 60 s |
| `cloud.14` | `?user_id=`; `content_url` podpisany HMAC-SHA256, ważny 300 s, jednorazowy; lista `?path_prefix=` zwraca wyłącznie gałąź folderu; `acl.users` bez udziałów wygasłych | drugie użycie → 403, zmiana pliku → 409, plik w koszu → 404 |
| `photos.10` | `?user_id=`; dokument bez GPS (`place_name`); `photos.album.*` bez `title` | test kontraktowy |
| `calendar.09`, `calendar.10` | `calendar.calendar.unshared`; `search.indexer` w konsumentach `calendar.calendar.shared`; `acl.groups` = `calendar:calendar:<id>`; `search-acl-groups` | `DELETE /calendars/{id}/shares/{principal}` → `calendar.calendar.unshared` ≤ 60 s; test kontraktowy |
| `contacts.08` | `?user_id=`; `acl` pusty | test kontraktowy |
| `chat.11` | `?user_id=` = autor wiadomości; `acl.groups` = `chat:conversation:<id>`; `search-acl-groups` = aktywni członkowie | test kontraktowy |

## 11. Rejestr decyzji i sprawy do decyzji właściciela

| Id | Decyzja | Stan |
|---|---|---|
| D-01–D-03, D-07–D-10, D-13–D-17 | rozdz. 10.2 | przyjęte |
| D-04 | historia i zakładki Nexus One wyłącznie lokalnie | przyjęta do decyzji właściciela O-04 (rekomendacja: lokalnie) |
| D-05 | wyłączenia z indeksu | przyjęta; przepustki Wallet — decyzja właściciela O-05 (rekomendacja: poza indeksem) |
| D-06 | dostawca wyszukiwania w sieci, limity i budżet | **decyzja właściciela O-07** (rekomendacja: płatne API niezależnego indeksu + przekierowanie jako rezerwa) |
| D-11 | indeks poza kopiami zapasowymi | rekomendacja; decyzja właściciela |
| D-12 | pobieranie stron w `nexus-agent` | przyjęta (`architektura-agent-nexus.md` D31) |
| — | koperta zdarzeń, protokół usuwania i eksportu, kontrola zdrowia, outbox, deklaracja punktów | według `architektura-nexus.md` zał. A (rozstrzygnięcia 1–16) |

## Załącznik 1. Kontrakt wspólny — wiersze dotyczące Nexus Search (`solutions/04-r04.md` i kontrakt aplikacji Free)

**Magazyn prawdy (`solutions/04-r04.md` rozdz. 3.1)**

| Aplikacja (repozytorium) | Byty | Magazyn prawdy | Protokół dostępu klientów | Magazyn pomocniczy | Fakty z kodu |
|---|---|---|---|---|---|
| Nexus Search (`nexus-search`) | indeks przekrojowy | **brak magazynu prawdy** — indeks pochodny w PostgreSQL `nexus_search` | REST przez BFF; Nexus One i agent tokenem | dokumenty indeksu, `acl_group_members`, `index_failures`, `deletion_runs`, `processed_events`, `event_outbox` | rozdz. 4 |

**Rejestr typów zdarzeń (`solutions/04-r04.md` rozdz. 5.10)** — typy nadawcy `nexus-search`, ładunki i konsumenci: tabela w rozdz. 3.5 (jedno źródło).

**Zachowanie przy przekroczeniu przestrzeni (`solutions/04-r04.md` rozdz. 6.4)**

| Aplikacja | `warning` | `exceeded` | Kod i komunikat | Skąd aplikacja zna stan |
|---|---|---|---|---|
| Nexus Search | — | bez zmian; wyniki dostępne | — | — |

**Usuwanie konta — zakres danych (`solutions/04-r04.md` rozdz. 7.2)**

| Dzisiejszy krok w `usun_dane_konta` | Odbiorca (`deletion_consumers`) | Co usuwa w Nexus 2.0 |
|---|---|---|
| — (nowa aplikacja) | `search` | rozdz. 10.5 |

**Wpływ `solutions/04-r04.md` na aplikację (rozdz. 10)**

| Aplikacja | Magazyn prawdy | Publikuje | Konsumuje | Licznik przestrzeni | Offline | Usuwanie / eksport | Kroki w planie aplikacji |
|---|---|---|---|---|---|---|---|
| Search | indeks pochodny | `search.*` (`nexus-search/api`, `nexus-search/indexer`) | `search.indexer`: zdarzenia sześciu źródeł; `search.events`: `identity.*`, `billing.entitlements.changed`, `home.preferences.changed`, `memory.grant.*` | nieliczony | brak | konsument `identity.account.deleted`; `settings.json` | `search.05`, `search.10` |

**Wpływ kontraktu aplikacji Free (`solutions/04-r04.md` rozdz. 15)**

| Aplikacja | Backend | Punkty rozszerzeń | Szyna: publikacja / konsumpcja | Licznik przestrzeni | Cykl życia konta | Kontrole jakości | Krok w planie aplikacji |
|---|---|---|---|---|---|---|---|
| Search | FastAPI — Python | 4 | tak / tak (największy konsument) | nieliczony | konsument `identity.account.deleted` + `settings.json` | wszystkie | `search.15` |

## Załącznik 2. Runbook Nexus Search — elementy swoiste (`solutions/15-r15.md`)

Sekcje „Cofnięcie wydania” i „Odtworzenie z kopii” mają treść wspólnego wzoru runbooka (kopie wyłącznie w ramach automatyzacji zatwierdzonej przez właściciela).

| Sekcja | Treść |
|---|---|
| Usługi | `danaco-nexus-search.service` (API i BFF), `danaco-nexus-search-indexer.service` (grupy `search.indexer`, `search.events`, ponowienia), `danaco-nexus-search-reconcile.timer` + `.service` (uzgadnianie nocne, usuwanie sierot), `danaco-nexus-search-migracje.service` |
| Porty | rozdz. 0.1 |
| Magazyny | pochodny: PostgreSQL `nexus_search` (RLS `FORCE`); Valkey szyny: grupy i strumienie martwych `nexus:events:dead:search.*`; Valkey `nexus_search`: `search:quota:*`, `search:query:*` (600 s), sesje BFF; indeks w całości odtwarzalny — bez kopii (D-11) |
| Zimny start | PostgreSQL → `-migracje` → API (`ready` czeka na słownik `polish_ispell` w puli) → indeksator (wznawia od `XACK`, oczekujące przejmuje `XAUTOCLAIM`); może startować przed źródłami |
| Rotacja sekretów | klucz klientów `nexus-search-web` i `nexus-search-service`, klucz sesji BFF, klucz API dostawcy wyszukiwania w sieci (po decyzji O-07) |
| Odbudowa | `nexus-search-cli reindex --all --rate 50/s`; zaległe błędy `nexus-search-cli failures retry` (`index_failures` > 1000 → alert) |
| Swoiste awarie | `ready` 503 przy braku słownika → plik `pl_pl.dict` w `tsearch_data` PostgreSQL; wynik z danych innego konta → incydent bezpieczeństwa, natychmiastowe zatrzymanie API (`systemctl stop danaco-nexus-search`), test izolacji `search.11`; brak potwierdzenia `receipts/search` po 15 min → alert koordynatora |
