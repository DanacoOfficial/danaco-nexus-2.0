<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/0006-cross-app-search.md -->
<!-- Responsibility:   Documents 0006-cross-app-search.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Wyszukiwanie przekrojowe (Nexus Search)

| Pole | Wartość |
|---|---|
| Temat | Wyszukiwanie przekrojowe: indeks danych użytkownika ze wszystkich aplikacji Free bez AI, wyszukiwanie w sieci, uprawnienia indeksu per użytkownik, w Premium ten sam indeks dla Agenta Nexus i wyszukiwanie semantyczne z Nexus Memory |
| Warstwa | aplikacje Free |
| Składnik wiodący | `search` — Nexus Search, repozytorium `nexus-search/kod` (pozycja 16 tabeli składników, blok portów 9360–9369) |
| Składniki dotknięte | `mail`, `cloud`, `photos`, `calendar` (z notatkami), `contacts`, `chat`, `one`, `wallet`, `password`, `home`, `design`, `tozsamosc`, `platnosci`, `platforma`, `agent-nexus`, `memory` |
| Podstawa | `docs/architecture/product-vision.md`; `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)”); `docs/architecture/ecosystem-structure.md`; plan wykonawczy `overview` (poza repozytorium); `docs/architecture/search.md` i plan wykonawczy `search` (poza repozytorium); `docs/architecture/memory.md`; `docs/architecture/agent-nexus.md` |
| Stan kodu źródłowego | odczyt 2026-10-04: `nexus-ai` `main` `1166b63a`, `nexus-mail` (`packages/domain/src/search.ts`), PostgreSQL 18.6 instancji usług `<katalog PostgreSQL>` |
| Data | 2026-10-04 |

Dokument jest rozwiązaniem gotowym do wdrożenia. Decyzje (rozdział „Decyzje projektowe”), model danych i izolacja (rozdział „Model danych i izolacja”), przebieg zapytania (rozdział „Przebieg zapytania, ranking, podpowiedzi”) i wyszukiwanie w sieci (rozdział „Wyszukiwanie w sieci”) są rozwinięciem przyjętym w `docs/architecture/search.md`; pełny kontrakt tras, zakresów, zdarzeń i punktów rozszerzeń prowadzi wyłącznie `docs/architecture/search.md` (rozdziały „Interfejsy” i „Punkty rozszerzeń Premium”), kroki — plan wykonawczy `search` (poza repozytorium). Stan ujednolicenia innych plików — rozdział „Stan ujednolicenia innych plików”.

## Spis treści

1. Co dostaje użytkownik
2. Stan wyjściowy (fakty z kodu i serwera)
3. Decyzje projektowe
4. Architektura
5. Interfejsy
6. Model danych i izolacja
7. Przebieg zapytania, ranking, podpowiedzi
8. Wyszukiwanie w sieci
9. Premium: Agent Nexus i wyszukiwanie semantyczne
10. Cykl życia danych: usuwanie, eksport, utrata Premium
11. Wybór technologii
12. Kroki wdrożenia, kryteria ukończenia, nakład
13. Wpływ na aplikacje i usługi
14. Ryzyka
15. Poprawki do naniesienia w innych plikach
16. Sprawy do decyzji właściciela

---

## 1. Co dostaje użytkownik

| Plan | Funkcja | Zachowanie | AI |
|---|---|---|---|
| Free | „Szukaj wszędzie” | jedno pole w pasku powłoki Nexus Home w każdej aplikacji (`/` albo Ctrl K) i strona wyników `{search}/?q=`; źródła: poczta, pliki (nazwa, ścieżka, tekst PDF/DOCX/ODT/XLSX/HTML), zdjęcia (metadane), kontakty, wydarzenia, zadania, notatki, rozmowy czatu; polska odmiana i zapytania bez znaków diakrytycznych; filtry po aplikacji, dacie, osobie, rodzaju; podpowiedzi w trakcie pisania; przejście jednym kliknięciem do elementu w jego aplikacji | brak |
| Free | wyszukiwanie w sieci | zakładka „Sieć” na stronie wyników; pozycja „Nexus Search” na liście wyszukiwarek Nexus One; limit dzienny z planu (`search.web_per_day`), po wyczerpaniu przejście do wyszukiwarki zewnętrznej | brak |
| Free | ustawienia i pomoc | podpowiedzi „Zmień hasło”, „Urządzenia”, „Przestrzeń w Cloud” z katalogu budowanego w `nexus-home` | brak |
| Free | kontrola nad indeksem | strona „Źródła wyszukiwania”: liczba elementów na źródło, ostatnia aktualizacja, wyłączenie źródła (usuwa jego wpisy z indeksu w ≤ 60 s), przebudowa raz na dobę | brak |
| Premium | Agent Nexus korzysta z tego samego indeksu | agent szuka w danych użytkownika tylko w źródłach z aktywną zgodą; każde użycie trafia do dziennika dostępu Nexus Memory | agent |
| Premium | wyszukiwanie semantyczne | na stronie wyników sekcja „Wyniki według znaczenia” scalona z wynikami pełnotekstowymi (RRF) z Nexus Memory | Memory |
| Premium | działania na wynikach | „Odpowiedz na podstawie wyników”, „Zapytaj Agenta Nexus” z pola, „Podsumuj” w podglądzie elementu | agent |

Poza indeksem zawsze: Nexus Password (całość), dane finansowe Nexus Wallet, zakładki Nexus One. Poza indeksem do decyzji właściciela (rekomendacja: na stałe w etapie 1): historia Nexus One (decyzja właściciela „Historia Nexus One w Search”) i przepustki Nexus Wallet (decyzja właściciela „Przepustki Wallet i faktury w Search”). Treść wiadomości i notatek szyfrowanych E2E nie trafia do indeksu nigdy (tylko metadane).

## 2. Stan wyjściowy (fakty z kodu i serwera)

| Obszar | Stan (sprawdzone 2026-10-04) | Źródło | Skutek dla tego rozwiązania |
|---|---|---|---|
| Wyszukiwanie przekrojowe | nie istnieje; każde wyszukiwanie działa w jednej aplikacji, na żywo | przegląd modułów | indeks budowany od zera, bez danych do migracji |
| Wyszukiwanie w sieci | `web_search` (`research/web.py:544`): SearXNG przy ustawionym `research_searxng_url` (`config.py:219`), inaczej POST na `https://html.duckduckgo.com/html/` (`web.py:573`) i parser `_DuckDuckGoParser` (`web.py:508`) | `nexus-ai/backend/nexus/research/web.py` | gałąź SearXNG przechodzi do `nexus-search` (dev, przedsionki); parser DuckDuckGo wygasa |
| Konfiguracja produkcji | `DANACO_NEXUS_2_RESEARCH_SEARXNG_URL` nieustawione w konfiguracji produkcji ani przedsionka Nexusa 1.0 — dziś działa gałąź DuckDuckGo | odczyt plan wykonawczy `search` (poza repozytorium) B.3 | produkcja nie ma dziś stabilnego dostawcy (decyzja właściciela „Dostawca wyszukiwania w sieci”) |
| Użycie wyszukiwania w sieci | wyłącznie narzędzie agenta (`tools/research.py:106–124`) | `nexus-ai` | dziś funkcja AI; w Nexus 2.0 staje się funkcją Free, a agent korzysta z niej przez konektor |
| Pliki | WebDAV `SEARCH` z `d:like` po `displayname` (`cloud_service.py:53–62, 311–315`) — tylko nazwa | `nexus-ai/backend/nexus/cloud_service.py` | treść plików wymaga ekstrakcji w indeksie |
| Ekstrakcja tekstu | `extract_file_text` (`research/store.py:316`), `_tika_text` (`tools/files.py:217`); limity `research_page_max_mb = 8`, `research_page_max_chars = 200_000` (`config.py:213–214`) | `nexus-ai` | kod przechodzi do `nexus_search/extract/` |
| Indeks semantyczny | Qdrant, jedna kolekcja na instalację; `KnowledgeBase.search(owner_id: uuid.UUID | None = None)` (`knowledge.py:163`) bez filtra zwraca fragmenty wszystkich kont | `nexus-ai/backend/nexus/knowledge.py` | lekcja: w Search `user_id` obowiązkowy w warstwie zapytań i dodatkowo RLS w bazie |
| Składnia zapytań poczty | parser operatorów w stylu Gmaila z testami | `nexus-mail/packages/domain/src/search.ts`, `search.test.ts` | przypadki testowe przechodzą do parsera Pythona |
| Słownik polski PostgreSQL | `pl_pl.dict`, `pl_pl.affix`, `polski.stop` w `<katalog PostgreSQL>/usr/share/postgresql/18/tsearch_data/`; moduły `pg_trgm.so`, `unaccent.so`; `psql` 18.6 | odczyt serwera | konfiguracja `polish` bez nowych pakietów |
| Sprawdzenie odmiany (2026-10-03, klaster próbny) | `faktury` — `{faktura}`, `kubków` — `{kubek}`, `Łodzi` — `{łodzi,łódź}`, `spotkaniu` — `{spotkanie,spotkać}`; `similarity('Kowalski','Kowalsky')` = 0,636; pierwsze użycie słownika w połączeniu ≈ 150 ms, kolejne 0,06 ms | `docs/architecture/search.md` C.3 | rozgrzewanie puli połączeń jest wymaganiem |
| Paleta poleceń | `frontend/src/shell/Paleta.tsx`: Ctrl K, wyniki z kilku modułów pobierane osobno w przeglądarce, opóźnienie 200 ms, akcja „Zapytaj asystenta” | `nexus-ai/frontend` | wzorzec interakcji `SearchBox`; akcja agenta tylko jako działanie Premium |
| Historia i zakładki Nexus One | Sync z obowiązkową frazą (`CUSTOM_PASSPHRASE`, decyzja architektoniczna o obowiązkowej frazie synchronizacji dla danych wrażliwych); zakładki szyfrowane frazą, typ `HISTORY` przy frazie się nie synchronizuje (`data_type.cc:742`) | `nexus-one-1` | serwer nie może indeksować historii ani zakładek bez złamania obietnicy szyfrowania |

## 3. Decyzje projektowe

| Nr | Decyzja | Uzasadnienie | Odrzucone warianty |
|---|---|---|---|
| D-01 | **Jeden indeks centralny w `nexus-search`**, zasilany zdarzeniami aplikacji i trasą `search-documents` | jeden ranking, fasety i podpowiedzi; p95 niezależny od najwolniejszego źródła; polska odmiana w jednym miejscu; ten sam indeks dla agenta i jedna ekstrakcja tekstu dla Memory | federacja zapytań do API aplikacji (p95 = najwolniejsze źródło, Nextcloud szuka tylko po nazwie, JMAP kontaktów tylko całych słów); indeks w każdej aplikacji (sześć implementacji jednej funkcji, zakaz własnych indeksów przekrojowych) |
| D-02 | **Silnik: PostgreSQL 18 FTS** (`polish_ispell` + `unaccent` + `pg_trgm`) w instancji platformy | jedyny kandydat z polską odmianą dostępny bez nowych pakietów; izolacja egzekwowana przez bazę (RLS `FORCE`); usuwanie transakcyjne (RODO); brak nowej usługi | Meilisearch i Typesense (brak polskiej odmiany, druga kopia danych osobowych, w Meilisearch usuwanie asynchroniczne); OpenSearch (JVM, pakiet spoza listy dozwolonych); Tantivy (biblioteka, stemmer do napisania); SQLite FTS5 (brak odmiany, plik na konto) |
| D-02a | **Punkt rewizji silnika**: jeśli p95 `/suggest` > 120 ms albo zestaw wzorcowy nie osiąga progów w kategorii „literówki”, podpowiedzi (tylko tytuły i kontakty) przechodzą na Meilisearch z tokenami najemcy; pełne wyszukiwanie zostaje w PostgreSQL | decyzja oparta na pomiarze w kroku „Obserwowalność i obciążenie” planu `search`, nie na założeniu | — |
| D-03 | **Zdarzenie niesie tylko identyfikator; indeksator pobiera bieżący dokument** trasą `GET /api/<id>/v1/internal/search-documents/{source_id}`; uzgadnianie nocne | kolejność zdarzeń bez znaczenia (zapis po `source_version`); 404/410 usuwa wpis; ta sama trasa służy reindeksacji; brak danych osobowych w strumieniu Valkey | treść w zdarzeniu (dane osobowe na szynie, rozmiar); odpytywanie okresowe; webhooki Stalwarta (dotyczą dostarczania, nie zmian skrzynek — ADR-0019 Nexus Mail) |
| D-04 | **Historia i zakładki Nexus One wyłącznie lokalnie**: `<nexus-search-box>` na nowej karcie łączy w przeglądarce wyniki lokalne z podpowiedziami `/suggest` | zgodność z decyzją architektoniczną o obowiązkowej frazie synchronizacji i z decyzją architektoniczną zakazującą połączeń z usługami Google; brak jawnych adresów odwiedzanych stron na serwerze | indeks serwerowy za zgodą (krok „Indeks historii dla Nexus Search za zgodą” planu `one`, 4 osd — wykonywany tylko przy decyzji właściciela „Historia Nexus One w Search” „tak”, decyzja planu głównego „Historia Nexus One w Search, przepustki Wallet w Search”) |
| D-05 | **Jawne wyłączenia**: Password całkowicie; Wallet (przepustki w etapie 1, dane finansowe zawsze); Nexus One (historia, zakładki); treści E2E tylko `metadata_only`; współrzędne GPS zdjęć nigdy (najwyżej `place_name`); dane usług Premium poza indeksem Free | dane szyfrowane po stronie klienta albo finansowe; profilowanie z nazw witryn; dane Premium należą do Memory | przepustki bez kodu i numeru (krok „Dokumenty dla Nexus Search” planu `wallet`, 1,5 osd — tylko przy decyzji „Przepustki Wallet i faktury w Search” „tak”, decyzja planu głównego „Historia Nexus One w Search, przepustki Wallet w Search”) |
| D-06 | **Wyszukiwanie w sieci przez adapter `WebSearchProvider`**; rekomendacja: płatne API niezależnego indeksu z limitem dziennym na konto i budżetem miesięcznym z wyłącznikiem, przekierowanie do wyszukiwarki zewnętrznej jako rezerwa; SearXNG wyłącznie dev i przedsionki | stabilność i warunki prawne; koszt kontrolowany limitem z `nexus-billing` | SearXNG na produkcji (AGPL-3.0 przy usłudze dla klientów, blokady wyszukiwarek źródłowych); pobieranie `html.duckduckgo.com` (nieoficjalne, okresowe blokady — `docs/moduly/research.md:98`). **Decyzja właściciela „Dostawca wyszukiwania w sieci”** (decyzja planu głównego „Wyszukiwanie w sieci bez AI”) |
| D-07 | **Udostępnienia przez `acl` dokumentu właściciela i grupy udostępnień** (`acl_group_members`); odebranie dostępu natychmiast ze zdarzenia, nadanie po potwierdzeniu w aplikacji źródłowej | jeden dokument zamiast N kopii; zmiana składu rozmowy = jeden wiersz | kopia u każdego odbiorcy; lista członków w każdym dokumencie |
| D-08 | **Bez zapisu zapytań po stronie serwera i bez podpowiedzi z sieci**; historia ostatnich zapytań w `localStorage` komponentu z przyciskiem „Wyczyść”; jedyny wyjątek: kontekst `query_id` 600 s w Valkey w Premium | minimalizacja danych; spójność z ADR-0036 Nexus One (podpowiedzi omniboksu domyślnie wyłączone) | podpowiedzi dostawcy (każde naciśnięcie klawisza u podmiotu zewnętrznego) |
| D-09 | **`body_text` ≤ 16 000 znaków w indeksie** | fragmenty z podświetleniem (`ts_headline`) i trasa tekstu dla Memory | pobieranie fragmentu ze źródła przy każdym zapytaniu |
| D-10 | **Jedna ekstrakcja tekstu w ekosystemie** — `nexus-search` (`extract/`); Memory woła `POST /api/search/v1/internal/extract` dla plików przesłanych wprost do pamięci | uzgodnione z Nexus Memory (`docs/architecture/memory.md`, decyzja „Indeksowanie semantyczne danych aplikacji ze strumienia `nexus-search`, ścieżka zapasowa ze zdarzeń aplikacji”) | ekstrakcja w Memory i w Search |
| D-11 | **Indeks bez kopii zapasowej** — dane pochodne, odbudowa `nexus-search-cli reindex --all` | mniej kopii danych osobowych | rekomendacja; decyzję o automatyzacji kopii podejmuje wyłącznie właściciel (rozstrzygnięcie „Wsparcie i eksploatacja”) |
| D-12 | **Pobieranie stron (`web_fetch_page`) w rdzeniu `nexus-agent`**, nie w Search; trasa `POST /api/search/v1/fetch` nie powstaje | jedynym użytkownikiem jest agent (Premium); proxy sieci i kontrola SSRF są w piaskownicy agenta | rozstrzygnięte w `docs/architecture/agent-nexus.md`, decyzja „Przypisania sporne narzędzi” |
| D-13 | **`deep_link` względny wobec korzenia aplikacji; adres bezwzględny składany przy zapytaniu z rejestru aplikacji Nexus Home** | zmiana wariantu adresów (poddomeny czy ścieżki, sprawa „Adresy aplikacji: poddomeny czy ścieżki”) bez reindeksacji; brak otwartego przekierowania | adres bezwzględny w dokumencie |
| D-14 | **Zakresy**: `nexus.search.write` (BFF strony Search), `nexus.search.read` (Nexus One bez `act`, Agent Nexus z `act`), `nexus.search.internal` (Memory: ekstrakcja; BFF aplikacji z powłoką: podpowiedzi), `nexus.<id>.internal` (indeksator wobec aplikacji źródłowych), `nexus.memory.internal` (Search wobec Memory); klienci `nexus-search-web` (BFF) i `nexus-search-service` | rozstrzygnięcie wiążące „Tokeny”; zasada BFF (`docs/architecture/overview.md`, rozdział „Granice zaufania i zasady”) | osobny zakres indeksowania przyjmowany przez aplikacje; token przeglądarki do API Search |
| D-15 | **Zdarzenia własne `search.*`** tylko z odbiorcami w rejestrze: `search.document.indexed/.deleted`, `search.source.disabled` (Memory), `search.reindex.*` (audyt platformy), `search.web.limit_reached` i `search.premium_extension.viewed/.activated` z `extension_id` (lejek `billing.funnel`) | konsumenci są na szynie, metryki do nich nie docierają | samo metryki |
| D-16 | **Podział grup konsumentów**: `search.indexer` czyta wyłącznie strumienie aplikacji źródłowych; `search.events` czyta `identity`, `billing`, `home`, `memory` (usunięcie i eksport konta, plan, preferencje, zgody) | indeksowanie skaluje się osobno; zdarzenia cyklu życia konta nie czekają w kolejce za falą zmian poczty; jedna grupa obsługuje `identity.account.deleted` | obsługa `identity.account.deleted` w dwóch grupach (podwójny skutek, wyścig) |
| D-17 | **Blokada zapisu po żądaniu usunięcia**: `upsert` odrzuca dokument, gdy `sub` jest w `deletion_runs` albo w Valkey `search:deleted:<sub>` | zdarzenie aplikacji spóźnione względem `identity.account.deleted` nie odtworzy danych usuniętego konta | — |

## 4. Architektura

### 4.1 Procesy i przepływy

```mermaid
flowchart LR
  subgraph APPS["Aplikacje Free (źródła)"]
    mail[nexus-mail] ; cloud[nexus-cloud] ; photos[nexus-photos]
    cal[nexus-calendar] ; con[nexus-contacts] ; chat[nexus-chat]
  end
  BUS[("Valkey szyny<br/>nexus:events:&lt;id&gt;")]
  subgraph S["nexus-search"]
    API["danaco-nexus-search<br/>API 9360 · wewn. 9361"]
    IDX["danaco-nexus-search-indexer<br/>grupy search.indexer, search.events · 9362"]
    REC["search-reconcile<br/>uzgadnianie nocne"]
    DB[("PostgreSQL nexus_search<br/>RLS FORCE")]
    VK[("Valkey nexus_search<br/>limity, query_id")]
  end
  SHELL["pole powłoki w aplikacji<br/>SearchBox"] -->|"/api/&lt;id&gt;/v1/shell/suggest"| BFFG["BFF aplikacji gospodarza"]
  BFFG -->|"/api/search/v1/internal/accounts/{sub}/suggest<br/>nexus.search.internal"| API
  PAGE["strona wyników Search"] -->|"sesja BFF nexus-search-web"| API
  ONE["Nexus One<br/>nexus-search-box"] -->|"/suggest, /web (nexus.search.read)"| API
  APPS -->|"zdarzenia z data.object_id"| BUS --> IDX
  IDX -->|"GET /api/&lt;id&gt;/v1/internal/search-documents/{id}<br/>nexus.&lt;id&gt;.internal"| APPS
  IDX --> DB ; API --> DB ; API --> VK ; REC --> APPS ; REC --> DB
  API -->|"GET /api/billing/v1/entitlements/{sub}"| BILL[nexus-billing]
  API -->|"adapter WebSearchProvider"| WEB[(dostawca wyszukiwania w sieci)]
  AG["nexus-agent (Premium)"] -->|"token delegowany nexus.search.read + act"| API
  API -->|"Premium: POST /api/memory/v1/search<br/>grants/check, access-log"| MEM[nexus-memory]
  IDX -->|"Premium: search.document.*"| BUS
```

| Proces (jednostka systemd) | Rola | Port produkcja / przedsionek składnika / przedsionek ekosystemu `test` |
|---|---|---|
| `search` (uvicorn, 2 nasłuchy) | API publiczne `/api/search/v1/*`, `/health/*`; port wewnętrzny `/api/search/v1/internal/*`, `/metrics` | 9360 i 9361 / 9365 i 9366 / 9367 i 9368 |
| `search-indexer` | konsument grup `search.indexer` i `search.events`, ponowienia `index_failures`, przekaźnik `event_outbox`; własne `/health/*` i `/metrics` | 9362 / z puli 9460–9499 (przydział w rejestrze portów `nexus-platform`) / jak wyżej |
| `search-reconcile` + `.service` | uzgadnianie nocne (03:30 UTC): listy `search-documents` i `search-acl-groups` wobec indeksu, sieroty, członkostwa | bez portu |

Nasłuch wyłącznie `127.0.0.1`. Caddy kieruje ruch tylko na port API; trasy `internal` nigdy nie przechodzą przez Caddy. Warianty środowisk: przyrostek `-przedsionek` (przedsionek składnika, host `search.przedsionek.danaco-nexus.pl`, baza `nexus_search_przedsionek`) i `-test` (przedsionek ekosystemu, host `search.test.danaco-nexus.pl`, baza `nexus_search_test`), zgodnie z `docs/architecture/overview.md` (tabela środowisk i N10).

### 4.2 Repozytorium `nexus-search`

Drzewo repozytorium, moduły (`bff/`, `auth/`, `db/`, `query/`, `indexer/`, `lifecycle/`, `sources/`, `extract/`, `web/`, `premium/`, `api/`) i pakiety (`packages/search-ui`, `packages/search-contract`) — `docs/architecture/search.md`, rozdział „Repozytorium `nexus-search` i moduły”. Repozytorium nie zawiera kodu AI (rozstrzygnięcie wiążące „Aplikacje Free bez AI”): katalog `premium/` to wyłącznie klient HTTP do `nexus-memory` i kontrola tokenów delegowanych, wykonywany tylko przy `nexus_plan=premium`.

## 5. Interfejsy

### 5.1 API publiczne, BFF i API wewnętrzne

Pełna lista tras, parametrów, błędów i wywołań wychodzących: `docs/architecture/search.md`, rozdziały od „API publiczne `/api/search/v1/` (port 9360)” do „API wewnętrzne (port 9361, token usługi) i wywołania wychodzące” (wersja wiążąca). Zasady wynikające z tego rozwiązania:

| Zasada | Ustalenie |
|---|---|
| przeglądarka | strona wyników łączy się wyłącznie z BFF `nexus-search-web` (ciasteczko `__Host-nexus_search_session`, `X-Nexus-Request`, `Origin`); pole powłoki innych aplikacji pyta BFF swojej aplikacji (`GET /api/<id>/v1/shell/suggest` — `GET /api/search/v1/internal/accounts/{sub}/suggest`); CORS do Search nie jest potrzebny |
| Nexus One | `/suggest`, `/search`, `/web` tokenem `nexus.search.read` bez `act` |
| Agent Nexus (Premium) | `/search`, `/web`, `/queries/{id}` tokenem z wymiany z `act`; wyniki tylko ze źródeł z aktywną zgodą |
| błędy | RFC 9457 z `request_id`; cudzy albo nieistniejący dokument — 404 `nie-znaleziono` (nigdy 403); token konta po żądaniu usunięcia — 401 `konto-nieaktywne` z `reason = "deleted"`; cofnięta zgoda — 403 `wymagana-zgoda` z `scopes`, `consent_url`; Premium przy Free — 402 `wymagany-premium` |
| limit wyszukiwania w sieci | po wyczerpaniu 200 z `results: []`, `quota`, `fallback_url` — żądanie nie trafia do dostawcy |
| porty | `/health/*` na porcie usługi 9360, `/metrics` na porcie wewnętrznym 9361 (rozstrzygnięcie wiążące „Kontrola stanu i metryki”) |

### 5.3 Kontrakt aplikacji źródłowej

Implementują: `nexus-mail`, `nexus-cloud`, `nexus-photos`, `nexus-calendar`, `nexus-contacts`, `nexus-chat`. Pakiet `packages/search-contract` (schemat, OpenAPI, polecenie `nexus-search-contract test --base-url <adres>`) wchodzi do kontroli jakości każdej z tych aplikacji.

| Metoda | Trasa w aplikacji | Zasada |
|---|---|---|
| GET | `/api/<id>/v1/internal/search-documents/{source_id}?user_id=<sub>` | `user_id` obowiązkowy (brak — 400); dokument tylko, gdy `user_id` jest właścicielem; inaczej 404; 404/410 — indeksator usuwa wpis; brak zakresu `nexus.<id>.internal` — 403 |
| GET | `/api/<id>/v1/internal/search-documents?user_id=&cursor=&limit=` | lista do reindeksacji i uzgadniania, ≤ 500 na stronę, kursor nieprzezroczysty (Mail: stan JMAP `Email/changes`; Cloud: `fileid` rosnąco; Calendar: pozycja dziennika zmian) |
| GET | `/api/cloud/v1/internal/search-documents?user_id=&path_prefix=&cursor=` | tylko Cloud: gałąź folderu (po przeniesieniu i po przywróceniu z kosza) |
| GET | `/api/cloud/v1/internal/search-documents/{file_id}/content?user_id=&exp=&nonce=&sig=` | tylko Cloud, adres z pola `content_url`: HMAC-SHA256 nad (`file_id`, `user_id`, `etag`, `exp`, `nonce`), ważny 300 s, jednorazowy (drugie użycie — 410), zmieniony plik — 409 |
| GET | `/api/<id>/v1/internal/search-acl-groups?user_id=` oraz `?cursor=&limit=` | tylko `chat` i `calendar` (później `photos` przy udostępnianiu albumów kontom): klucze grup użytkownika albo wszystkie pary `{group_key, member_user_id}` |

Schemat `SearchDocument` (`packages/search-contract/search-document.schema.json`, JSON Schema 2020-12, `schema_version` = 1):

| Pole | Typ | Wymagane | Zasada |
|---|---|---|---|
| `schema_version` | int | tak | 1 |
| `user_id` | uuid | tak | `sub` właściciela; ≠ `subject` koperty albo ≠ parametr wywołania — dokument odrzucony |
| `source` | enum | tak | `mail`, `cloud`, `photos`, `contacts`, `calendar`, `chat`; nowe źródło = zmiana minor pakietu |
| `source_id` | string ≤ 200 | tak | równy `data.object_id` zdarzeń źródła (`<accountId>:<emailId>`, `fileid`, `event:<id>`, `task:<id>`, `note:<uuid>`, `contact:<id>`, `group:<id>`, UUIDv7 wiadomości czatu) |
| `kind` | enum na źródło | tak | tabela w rozdziale „Źródła indeksu” |
| `title` | string ≤ 500 | tak | — |
| `body_excerpt` | string ≤ 300 | nie | podgląd bez dopasowania |
| `body_text` | string ≤ 16 000 | nie | pusty dla plików (tekst z `content_url`) i dla `metadata_only` |
| `people` | `[{name, address}]` ≤ 50 | nie | nadawca, odbiorcy, uczestnicy, autor |
| `created_at`, `updated_at` | RFC 3339 UTC | `updated_at` tak | — |
| `deep_link` | string ≤ 1000 | tak | ścieżka względna wobec korzenia aplikacji, wzorzec `^/(?!/)[^\s\\]*$`; adresy bezwzględne, `//…`, `javascript:` odrzucane |
| `acl` | `{users: uuid[], orgs: uuid[], groups: string[]}` | tak | może być pusty |
| `facets` | obiekt | nie | `mailbox_ids`, `has_attachment`, `thread_id`, `mime`, `path`, `size`, `start_at`, `end_at`, `due_at`, `completed`, `list_id`, `album_ids`, `taken_at`, `place_name`, `conversation_id`, `calendar_id`, `folder`, `group_ids`, `book_id` |
| `content_url` | string | nie | tylko `cloud` |
| `source_version` | string | tak | stan JMAP, ETag, wersja wiersza; starsza wersja nie nadpisuje nowszej |
| `sensitivity` | `normal` / `metadata_only` | tak | `metadata_only` dla E2E (OpenPGP, S/MIME) — `body_*` puste |

### 5.4 Źródła indeksu

| Aplikacja | `source` | `kind` | Treść indeksowana | `acl` | Zdarzenia zmian (`data.object_id` = `source_id`) | Krok aplikacji |
|---|---|---|---|---|---|---|
| Nexus Mail | `mail` | `message` | temat; tekst treści (część `text/plain` albo HTML po oczyszczeniu); `people` | pusty (Free: jedna skrzynka) | `mail.message.received`, `.updated`, `.deleted`, `mail.mailbox.deleted` | krok „Zdarzenia i trasy dla innych składników” planu `mail` |
| Nexus Cloud | `cloud` | `file`, `folder` | nazwa, ścieżka, tekst z ekstrakcji | `users` = odbiorcy udziałów typu `user` bez wygasłych | `cloud.file.created`, `.updated`, `.moved`, `.deleted` (usunięcie folderu: `node_type = folder`), `.restored`, `.purged`, `cloud.folder.created`, `cloud.share.created`, `cloud.share.deleted` | kroki „Most Nextclouda i zdarzenia `cloud.*`” i „Dokumenty dla indeksu Search” planu `cloud` |
| Nexus Photos | `photos` | `photo`, `album` | nazwa pliku, nazwa albumu, opis użytkownika, nazwa miejsca (bez GPS) | pusty w Free 1.0 | `photos.photo.created`, `.updated`, `.deleted`, `photos.album.created`, `.updated`, `.deleted` | krok „Zdarzenia `photos.*` i dokumenty Search” planu `photos` |
| Nexus Contacts | `contacts` | `contact`, `contact_group` | imię i nazwisko, organizacja, e-mail, telefony, notatka | pusty | `contacts.contact.created`, `.updated`, `.deleted`, `.merged`, `contacts.group.created`, `.updated`, `.deleted` | krok „Zdarzenia `contacts.*`” planu `contacts` |
| Nexus Calendar | `calendar` | `event`, `task`, `note` | tytuł, opis, miejsce, uczestnicy; zadania; notatki (Nexus Notes, w tym notatki panelu Nexus One zapisywane przez API `nexus-calendar`) | `groups` = `calendar:calendar:<id>` | `calendar.event.*`, `calendar.task.created`, `.updated`, `.completed`, `.deleted`, `calendar.note.created`, `.updated`, `.deleted`, `calendar.calendar.shared`, `calendar.calendar.unshared` | kroki „Proces worker” i „Dokumenty wyszukiwania” planu `calendar` |
| Nexus Chat | `chat` | `message`, `conversation` | treść wiadomości, nazwa rozmowy, autor | `groups` = `chat:conversation:<id>` | `chat.message.created`, `.edited`, `.deleted`, `chat.conversation.created`, `chat.member.added`, `chat.member.removed` | krok „Zdarzenia, rejestr, dokumenty dla Search i podglądy powiadomień” planu `chat` |
| Nexus Home | — | `setting` | katalog ustawień i pomocy (plik z budowy głównej, bez `user_id`) | — | budowa główna | `home` |
| Nexus One, Nexus Wallet, Nexus Password | — | — | poza indeksem (decyzje „Historia i zakładki Nexus One wyłącznie lokalnie” i „Jawne wyłączenia”) | — | — | — |

Wydarzenia powtarzalne są jednym dokumentem (bez rozwijania wystąpień). Kolejność włączania źródeł: `mail` — `cloud` — `contacts` — `calendar` — `photos` — `chat`; brak jednego źródła nie blokuje wydania z pozostałymi.

### 5.5 Grupy udostępnień

| Źródło | `group_key` | Nadanie członkostwa | Odebranie |
|---|---|---|---|
| `chat` | `chat:conversation:<conversation_id>` | `chat.member.added` — wpis dopiero po weryfikacji `GET /api/chat/v1/internal/search-acl-groups?user_id=` | `chat.member.removed` — usunięcie wiersza natychmiast, bez weryfikacji |
| `calendar` | `calendar:calendar:<calendar_id>` | `calendar.calendar.shared` — weryfikacja jak wyżej | `calendar.calendar.unshared` — natychmiast |
| `photos` | `photos:album:<album_id>` | razem z udostępnianiem albumów kontom (poza Free 1.0) | jak wyżej |

Uzgadnianie nocne porównuje `acl_group_members` z listą `search-acl-groups` źródła. Otwarcie elementu z wyniku zawsze sprawdza uprawnienie w aplikacji źródłowej — indeks nie jest źródłem uprawnień przy otwarciu.

### 5.6 Zdarzenia

Koperta (rozstrzygnięcie wiążące „Koperta zdarzeń”): `id` (UUIDv7), `type`, `source` = `nexus-search/<proces>` (`nexus-search/api`, `nexus-search/indexer`), `subject` (`sub`), `time` (RFC 3339 UTC), `data_version`, `request_id`, `data` (identyfikator obiektu jako `data.object_id`, bez treści). Publikacja przez `event_outbox` w transakcji skutku; konsumpcja z `processed_events` w transakcji skutku; `XACK` po trwałym skutku; strumienie odrzuconych `nexus:events:dead:search.indexer`, `nexus:events:dead:search.events` po 10 dostarczeniach.

Publikowane (strumień `nexus:events:search`):

| Typ | `data` | Odbiorcy | Warunek |
|---|---|---|---|
| `search.document.indexed` | `object_id` = `document_id`, `source`, `source_id`, `kind`, `updated_at` | `memory.indexer` | tylko konta `nexus_plan=premium` |
| `search.document.deleted` | `object_id`, `source`, `source_id` | `memory.indexer` | jak wyżej |
| `search.source.disabled` | `source` | `memory.indexer` | jak wyżej |
| `search.reindex.started`, `.completed`, `.failed` | `object_id` = `run_id`, `sources`, `documents`, `failures` | `platform.audit` | każda przebudowa |
| `search.web.limit_reached` | `limit`, `period` (bez tekstu zapytania) | `billing.funnel` | raz na dobę i konto |
| `search.premium_extension.viewed`, `.activated` | `extension_id`, `surface`, `session_id` | `billing.funnel` | zaślepka `teaser` w Free |

Konsumowane:

| Grupa | Strumienie | Typy i reakcja |
|---|---|---|
| `search.indexer` | `nexus:events:mail`, `:cloud`, `:photos`, `:calendar`, `:contacts`, `:chat` | typy z tabeli w rozdziale „Źródła indeksu”: `*.created`, `*.updated`, `*.received`, `*.edited`, `*.restored`, `*.moved`, `*.completed` — pobranie dokumentu i zapis; `*.deleted`, `*.purged` — usunięcie; `mail.mailbox.deleted` — usunięcie dokumentów z tą skrzynką w `facets.mailbox_ids`, potem uzgadnianie źródła; `cloud.file.deleted` z `node_type = folder` — usunięcie folderu i dokumentów o prefiksie jego `facets.path`; `cloud.file.moved` dla folderu — ponowne pobranie gałęzi `?path_prefix=`; `contacts.contact.merged` — usunięcie źródłowych, pobranie celu; `cloud.share.*` — ponowne pobranie dokumentu; `chat.member.*`, `calendar.calendar.*shared` — członkostwa (rozdział „Grupy udostępnień”). Zmiany tego samego `(user_id, source, source_id)` łączone w oknie 2 s |
| `search.events` | `nexus:events:identity`, `:billing`, `:home`, `:memory` | `identity.account.created` — `user_settings` z wartościami domyślnymi; `identity.account.deleted` — usunięcie (rozdział „Cykl życia danych: usuwanie, eksport, utrata Premium”); `identity.account.export_requested` — część eksportu; `identity.organization.membership_changed` — `search:org_revoked:<sub>:<org_id>` na 15 min; `billing.entitlements.changed` — pamięć podręczna planu i limitu `search.web_per_day`, start/stop publikacji `search.document.*`; `home.preferences.changed` — domyślne `web_safe_search` i język katalogu; `memory.grant.created`, `.updated`, `.revoked`, `.expired`, `.suspended`, `.resumed` — unieważnienie pamięci podręcznej zgód |

### 5.7 Metryki (`/metrics`, prefiks `nexus_search_`)

| Metryka | Typ | Etykiety |
|---|---|---|
| `nexus_search_request_duration_seconds` | histogram | `route`, `status` |
| `nexus_search_results_count` | histogram | `route` (bez tekstu zapytania) |
| `nexus_search_indexer_lag_seconds` | gauge | `source` (czas od `time` zdarzenia do zapisu) |
| `nexus_search_documents_total` | gauge | `source` |
| `nexus_search_index_failures_total` | gauge | `source` |
| `nexus_search_extract_duration_seconds` | histogram | `mime` |
| `nexus_search_web_requests_total` | licznik | `provider`, `outcome` (`ok`, `limit`, `error`) |
| `nexus_search_web_budget_used_ratio` | gauge | `provider` |
| `nexus_search_semantic_merge_total` | licznik | `status` (`ok`, `timeout`, `unavailable`) |

Alerty (reguły w `nexus-platform`, obserwowalność liczona w `platforma`): `nexus_search_indexer_lag_seconds` > 60 s przez 10 min; `index_failures` > 1 000; wpisy w strumieniach martwych > 0 przez 30 min; outbox > 30 min; `nexus_search_web_budget_used_ratio` > 0,8 (ostrzeżenie) i ≥ 1,0 (wyłącznik zadziałał).

### 5.8 Zakresy OIDC i klienci

Zakresy i klienci według decyzji „Zakresy” — tabela wiążąca: `docs/architecture/search.md`, rozdział „Zakresy OIDC i klienci”.

## 6. Model danych i izolacja

Baza `nexus_search` w instancji PostgreSQL platformy (5436; `test` i `przedsionek` w klastrze 5434), rola DML `nexus_search_app` bez `BYPASSRLS` i bez własności tabel, rola DDL `nexus_search_migrator`. Migracje Alembic w fazach `expand` / `data` / `contract`.

```sql
CREATE EXTENSION IF NOT EXISTS unaccent;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE TEXT SEARCH DICTIONARY polish_ispell (TEMPLATE = ispell, DictFile = pl_pl, AffFile = pl_pl, StopWords = polski);
CREATE TEXT SEARCH CONFIGURATION polish (COPY = simple);
ALTER TEXT SEARCH CONFIGURATION polish
  ALTER MAPPING FOR asciiword, asciihword, hword_asciipart, word, hword, hword_part WITH polish_ispell, simple;

CREATE TABLE documents (
  id             uuid        NOT NULL,            -- UUIDv7
  user_id        uuid        NOT NULL,
  source         text        NOT NULL,
  source_id      text        NOT NULL,
  kind           text        NOT NULL,
  title          text        NOT NULL,
  title_norm     text        NOT NULL,            -- lower(unaccent(title)), liczone przy zapisie
  body_excerpt   text,
  body_text      text,
  people         jsonb       NOT NULL DEFAULT '[]',
  facets         jsonb       NOT NULL DEFAULT '{}',
  acl_users      uuid[]      NOT NULL DEFAULT '{}',
  acl_orgs       uuid[]      NOT NULL DEFAULT '{}',
  acl_groups     text[]      NOT NULL DEFAULT '{}',
  deep_link      text        NOT NULL,
  sensitivity    text        NOT NULL,
  source_version text        NOT NULL,
  created_at     timestamptz,
  updated_at     timestamptz NOT NULL,
  indexed_at     timestamptz NOT NULL DEFAULT now(),
  tsv            tsvector    NOT NULL,            -- A: title, B: people, C: body_text; konfiguracja polish
  tsv_plain      tsvector    NOT NULL,            -- simple po unaccent, te same wagi
  PRIMARY KEY (user_id, id),
  UNIQUE (user_id, source, source_id)
) PARTITION BY HASH (user_id);                    -- 16 partycji documents_p00 … documents_p15

CREATE INDEX ON documents USING gin (tsv);
CREATE INDEX ON documents USING gin (tsv_plain);
CREATE INDEX ON documents USING gin (title_norm gin_trgm_ops);
CREATE INDEX ON documents USING gin (acl_users);
CREATE INDEX ON documents USING gin (acl_groups);
CREATE INDEX ON documents (user_id, source, updated_at DESC);
```

| Tabela | Kolumny | Klucze | Rola |
|---|---|---|---|
| `documents` | jak wyżej | PK `(user_id, id)`, UNIQUE `(user_id, source, source_id)` | indeks przekrojowy |
| `acl_group_members` | `group_key`, `member_user_id`, `source`, `verified_at` | PK `(group_key, member_user_id)`, INDEX `(member_user_id)` | członkostwa grup udostępnień |
| `source_state` | `user_id`, `source`, `enabled`, `cursor`, `documents`, `last_indexed_at`, `reindex_state` (`idle`/`running`/`failed`) | PK `(user_id, source)` | stan źródła na użytkownika |
| `index_failures` | `id bigint`, `user_id`, `source`, `source_id`, `event_id`, `attempts`, `last_error` (bez treści), `next_attempt_at`, `created_at` | PK `id`, INDEX `(next_attempt_at)` | ponowienia pobrań (1 s — 15 min, 8 prób) |
| `reindex_runs` | `id uuid`, `user_id`, `sources text[]`, `requested_by` (`user`/`system`/`migration`), `started_at`, `finished_at`, `documents`, `failures` | PK `id`, INDEX `(user_id, started_at DESC)` | limit 1/24 h, źródło `search.reindex.*` |
| `user_settings` | `user_id`, `disabled_sources text[]`, `web_safe_search` | PK `user_id` | część eksportu |
| `settings_catalog` | `id`, `title`, `keywords`, `deep_link`, `tsv` | PK `id` | katalog ustawień i pomocy (bez `user_id`) |
| `deletion_runs` | `deletion_id`, `user_id`, `received_at`, `completed_at`, `counts jsonb`, `receipt_sent_at` | PK `deletion_id`, INDEX `(user_id)`; bez RLS użytkownika, bez treści | idempotencja usunięcia, blokada zapisu (decyzja „Blokada zapisu po żądaniu usunięcia”); czyszczenie po 30 dniach |
| `processed_events` | `group_name`, `event_id`, `processed_at` | PK `(group_name, event_id)` | idempotencja konsumentów; czyszczenie po 8 dniach |
| `event_outbox` | `id`, `stream`, `envelope`, `attempts`, `last_error`, `created_at`, `published_at` | PK `id`, indeks częściowy `WHERE published_at IS NULL` | publikacja `search.*` |

Izolacja — druga granica obok obowiązkowego `user_id` w `query/builder.py` (brak wersji funkcji bez użytkownika):

```sql
ALTER TABLE documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE documents FORCE ROW LEVEL SECURITY;
CREATE POLICY documents_read ON documents FOR SELECT USING (
  user_id = current_setting('search.user_id')::uuid
  OR current_setting('search.user_id')::uuid = ANY (acl_users)
  OR acl_orgs && string_to_array(current_setting('search.org_ids', true), ',')::uuid[]
  OR acl_groups && ARRAY(SELECT group_key FROM acl_group_members
                         WHERE member_user_id = current_setting('search.user_id')::uuid));
CREATE POLICY documents_write ON documents FOR ALL
  USING (user_id = current_setting('search.user_id')::uuid)
  WITH CHECK (user_id = current_setting('search.user_id')::uuid);
ALTER TABLE acl_group_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE acl_group_members FORCE ROW LEVEL SECURITY;
CREATE POLICY acl_group_members_own ON acl_group_members FOR ALL
  USING (member_user_id = current_setting('search.user_id')::uuid)
  WITH CHECK (member_user_id = current_setting('search.user_id')::uuid);
-- te same polityki „własnego wiersza” dla source_state, index_failures, reindex_runs, user_settings
```

`search.user_id` i `search.org_ids` ustawiane `SET LOCAL` w każdej transakcji: w API z tokenu (`sub`, `nexus_org` minus organizacje z `search:org_revoked:<sub>:*`), w indeksatorze z `subject` koperty. Usuwanie konta działa z `SET LOCAL` usuwanego `sub`, więc żadna rola nie potrzebuje `BYPASSRLS`.

Nie zapisuje się: tekstu zapytań (w bazie i dziennikach), wyników wyszukiwania w sieci, historii zapytań. Valkey składnika (użytkownik ACL `nexus_search`, klucze `search:*`): `search:quota:<sub>:<RRRRMMDD>` (licznik dzienny), `search:budget:<RRRRMM>` (budżet miesięczny), `search:query:<sub>:<query_id>` (600 s, Premium), `search:org_revoked:<sub>:<org_id>` (15 min), `search:deleted:<sub>` (do wygaśnięcia tokenów), `search:plan:<sub>` (pamięć podręczna uprawnień, odświeżana zdarzeniem).

## 7. Przebieg zapytania, ranking, podpowiedzi

### 7.1 `/search`

1. `auth/tokens.py`: weryfikacja ES256 przez JWKS `nexus-identity`, `aud = nexus-search`, zakres; token z `act` — ścieżka z rozdziału „Agent Nexus w indeksie”.
2. `query/parser.py` rozbiera `q` na operatory i tekst.
3. `query/builder.py` buduje jedno zapytanie SQL w transakcji z `SET LOCAL search.user_id`, `search.org_ids`:
   - dopasowanie: `tsv @@ websearch_to_tsquery('polish', :tekst) OR tsv_plain @@ websearch_to_tsquery('simple', unaccent(:tekst))`; fraza w cudzysłowie: `phraseto_tsquery`;
   - filtry z operatorów i parametrów (`source = ANY(:apps)`, `kind`, `updated_at`, `facets->>'…'`), z pominięciem `disabled_sources`;
   - kursor: `(rank, updated_at, id)` zakodowany base64url, bez `OFFSET`.
4. `query/ranking.py`: `rank = ts_rank_cd(tsv, q, 32) · w_source + 0,3 · ts_rank_cd(tsv_plain, q_plain, 32) + 0,1 · exp(−wiek_dni / 180)`; wagi źródeł `w_source` w konfiguracji (`DANACO_NEXUS_2_SEARCH_SOURCE_WEIGHTS`, domyślnie 1,0), strojone wyłącznie zestawem wzorcowym z kroku „Zestaw wzorcowy trafności po polsku” planu `search`.
5. Fragment: `ts_headline('polish', body_text, q, 'StartSel=<mark>, StopSel=</mark>, MaxFragments=2, MaxWords=24')`; dla `metadata_only` — tylko tytuł.
6. `query/links.py`: `url = app_base_url[source] + deep_link`, `app_base_url` z rejestru aplikacji Nexus Home (krok „Rejestr, stan aplikacji i panel startowy” planu `home`), wczytywanego przy starcie i po zmianie rejestru.
7. `facet_counts` z tego samego zbioru dopasowań (`GROUP BY source, kind`, limit 10 000 wierszy do zliczenia; powyżej — wartość przybliżona z flagą `approximate`).
8. Dziennik: `request_id`, czas, liczba wyników, źródła — bez tekstu zapytania.

### 7.2 Składnia zapytań (wzorzec `nexus-mail/packages/domain/src/search.ts`)

| Operator | Znaczenie |
|---|---|
| `app:mail`, `app:pliki`, `app:zdjecia`, `app:kalendarz`, `app:kontakty`, `app:czat` | ogranicza źródło (aliasy polskie i angielskie `app:cloud`, `app:photos`, …) |
| `from:`, `to:` | pole `people` (adres albo nazwa) |
| `type:pdf`, `type:zdjecie`, `type:zadanie`, `type:notatka` | `facets.mime` albo `kind` |
| `before:RRRR-MM-DD`, `after:`, `newer_than:7d`, `older_than:1m` | `updated_at` (dla wydarzeń `start_at`) |
| `has:attachment`, `in:<folder>` | tylko poczta |
| `"fraza"` | `phraseto_tsquery` |
| `-słowo`, `OR` | negacja, alternatywa |
| nieznany operator | traktowany jako tekst |

### 7.3 `/suggest`

Trzy zapytania równoległe w jednej transakcji, scalone i obcięte do `limit`: (1) tytuły — `title_norm LIKE :prefiks || '%'` oraz `title_norm % :tekst` (próg `pg_trgm.similarity_threshold = 0,35`); (2) kontakty — to samo na dokumentach `kind = 'contact'`; (3) `settings_catalog` — `tsv @@ to_tsquery('polish', :ostatnie_słowo || ':*')`. Opóźnienie po stronie komponentu 150 ms, minimum 2 znaki. Pula połączeń z rozgrzaniem: po otwarciu połączenia `SELECT ts_lexize('polish_ispell','faktury')`; `ready` czeka na rozgrzanie.

### 7.4 Komponent `@nexus/search-ui`

| Element | Zachowanie |
|---|---|
| `SearchBox` (React) w pasku powłoki `@nexus/design-shell` | skróty `/` i Ctrl K; wstępny filtr `app:<bieżąca aplikacja>` usuwany Backspace; lista podpowiedzi; Enter — `{search}/?q=`; rola `combobox`, `aria-activedescendant`, `aria-expanded`; na wąskim ekranie przycisk otwierający pole na całą szerokość |
| `<nexus-search-box>` (Lit) w WebUI Nexus One | `/suggest` tokenem `nexus.search.read`; punkt wpięcia `localResults` — przeglądarka dokłada wyniki historii i zakładek po stronie klienta, komponent nie wysyła ich do serwera |
| historia ostatnich zapytań | `localStorage` per pochodzenie (przy poddomenach osobna na aplikację), przycisk „Wyczyść” |
| strona wyników (`web/`) | zakładki „Wszystko / Poczta / Pliki / Zdjęcia / Kontakty / Kalendarz / Czat / Sieć”; filtry daty i osoby; podgląd po prawej; stany: ładowanie, pusto („Brak wyników — sprawdź pisownię albo usuń filtr”), błąd z ponowieniem, indeks w budowie („Wyniki pojawią się po zakończeniu indeksowania: X z Y elementów”) |
| pole powłoki w innych aplikacjach | podpowiedzi przez BFF aplikacji gospodarza (pomocnik `shell_suggest` w `nexus-api-contracts`); przeglądarka nie łączy się z pochodzeniem Search, CORS nie jest potrzebny |

## 8. Wyszukiwanie w sieci

| Element | Rozwiązanie |
|---|---|
| Interfejs | `web/provider.py`: `class WebSearchProvider(Protocol): async def search(q: str, page: int, safe: str, lang: str) -> list[WebResult]`; `WebResult(title, url, snippet)` przycinane do 300/1000/500 znaków, deduplikacja adresów (logika z `research/web.py`) |
| Dostawcy | `providers/searxng.py` (dev, przedsionki; adres `DANACO_NEXUS_2_SEARCH_WEB_SEARXNG_URL`, na serwerze instancja `danaco-szukaj` 127.0.0.1:<port>); dostawca produkcyjny po decyzji właściciela „Dostawca wyszukiwania w sieci” jako kolejny plik w `providers/`; wybór zmienną `DANACO_NEXUS_2_SEARCH_WEB_PROVIDER` |
| Limit na konto | klucz uprawnień `search.web_per_day` z `GET /api/billing/v1/entitlements/{sub}` (propozycja 200; decyzja właściciela „Limit `search.web_per_day` dla Free”); licznik `search:quota:<sub>:<dzień UTC>` (`INCR` + `EXPIRE 172800`); po przekroczeniu: odpowiedź z `fallback_url` bez połączenia z dostawcą, `search.web.limit_reached` raz na dobę |
| Agent (Premium) | osobny licznik `search.web_agent_per_day` (propozycja do `platnosci`), żeby zapytania agenta nie zużywały limitu Free; rozpoznanie po `act` w tokenie |
| Budżet miesięczny | `DANACO_NEXUS_2_SEARCH_WEB_MONTHLY_BUDGET` (liczba zapytań do dostawcy); licznik `search:budget:<RRRRMM>`; po wyczerpaniu wyłącznik: wszystkie `/web` zwracają `fallback_url`, alert do operatora |
| Rezerwa | `fallback.py`: `fallback_url` = adres wyszukiwarki wybranej przez użytkownika w ustawieniach Nexus Home (domyślnie z listy ekranu wyboru Nexus One) z zakodowanym `q` |
| Prywatność | do dostawcy idzie wyłącznie `q`, `page`, `safe`, `lang`; bez identyfikatora użytkownika, adresu IP klienta, ciasteczek i nagłówków klienta; adresy wyników bezpośrednie (bez przekierowania zliczającego); brak zapisu wyników i zapytań |
| Podpowiedzi z sieci | brak (decyzja „Bez zapisu zapytań po stronie serwera i bez podpowiedzi z sieci”) |

## 9. Premium: Agent Nexus i wyszukiwanie semantyczne

### 9.1 Punkty rozszerzeń

Deklaracja `extensions/premium.json` Nexus Search (punkty, działania, `free_behavior`, dostawcy) i zasady lejka — `docs/architecture/search.md`, rozdział „Punkty rozszerzeń Premium” oraz katalog `docs/architecture/ecosystem-structure.md`, rozdział „Punkty rozszerzeń Premium w aplikacjach Free”. Tekst zapytania nie przechodzi przez `context` — usługa Premium czyta go przez `GET /api/search/v1/queries/{query_id}`; `query_id` powstaje wyłącznie, gdy powłoka zgłosi aktywny slot. W Free slot `teaser` wysyła wyłącznie `POST /api/search/v1/premium-extension-events` z `extension_id` (`viewed` raz na sesję, `activated` przy kliknięciu — `{home}/premium?from=<extension_id>`); slot `hidden` nie tworzy węzła DOM. Działanie w Premium wywołuje powłoka przez BFF Agenta: `POST {agent}/api/agent/v1/actions` (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”).

### 9.2 Agent Nexus w indeksie

```mermaid
sequenceDiagram
  participant AG as nexus-agent (konektor search)
  participant ID as nexus-identity
  participant S as nexus-search
  participant M as nexus-memory
  AG->>ID: wymiana tokenu (RFC 8693), aud=nexus-search, scope=nexus.search.read
  ID->>M: POST /api/memory/v1/internal/grants/authorize
  M-->>ID: allow + grant_ids
  ID-->>AG: token z act, nexus_plan=premium, grant_id
  AG->>S: GET /api/search/v1/search?q=...
  S->>S: nexus_plan=free? → 402; grant_id na liście cofnięć? → 403 wymagana-zgoda
  S->>M: GET /api/memory/v1/internal/grants/check (pamięć podręczna 60 s)
  M-->>S: źródła ze zgodą (np. tylko mail)
  S->>S: zapytanie z filtrem source = ANY(źródła ze zgodą)
  S->>M: POST /api/memory/v1/internal/access-log {service=search, operation=search, app, object_refs, run_id, grant_id, result}
  S-->>AG: wyniki (tylko źródła ze zgodą)
```

Zasady: wpis w dzienniku dostępu wysyła Search niezależnie od raportu agenta (agent nie może go pominąć); test porównuje liczbę żądań z `act` z liczbą wpisów. Pamięć podręczna zgód unieważniana zdarzeniami `memory.grant.*`; klucz cofnięcia `memory:cofnieta-zgoda:<grant_id>` sprawdzany przy każdym żądaniu (skuteczność ≤ 5 s, wymóg ≤ 60 s). Źródła dla agenta: wyłącznie sześć źródeł indeksu. Dane Password, Wallet i historii One nie są w indeksie, więc nie są dostępne przez Search także w Premium. Konektor `search` i narzędzie `web_search` (`GET /api/search/v1/web`) są w `nexus-agent` (rozstrzygnięcie wiążące „Aplikacje Free bez AI”); `web_fetch_page` — rdzeń `nexus-agent` (decyzja „Pobieranie stron (`web_fetch_page`) w rdzeniu `nexus-agent`”).

### 9.3 Wyszukiwanie semantyczne (scalanie z Memory)

| Krok | Działanie |
|---|---|
| 1 | strona wyników przy aktywnym slocie `search.results.semantic` woła `/search?semantic=1` |
| 2 | Search równolegle: zapytanie pełnotekstowe (rozdział „`/search`”) i `POST /api/memory/v1/search` {`q`, `apps`, `limit`: 50} tokenem użytkownika po wymianie (`aud = nexus-memory`, `nexus.memory.read`); limit czasu 400 ms |
| 3 | `query/merge.py`: Reciprocal Rank Fusion, `score(d) = Σ 1 / (60 + rank_i(d))` po listach pełnotekstowej i semantycznej; dokumenty łączone po `(source, source_id)`; pole `match` = `fulltext`/`semantic`/`both` |
| 4 | wyniki Memory bez odpowiednika w indeksie (elementy pamięci, rozmowy z agentem) — osobna sekcja „Z pamięci” z adresem `app_base_url[memory] + deep_link` |
| 5 | przekroczony czas albo błąd Memory — wyniki pełnotekstowe, `semantic.status = timeout`/`unavailable`, licznik `nexus_search_semantic_merge_total` |
| 6 | konto Free albo brak zgody `indexed` — zapytanie do Memory nie wychodzi (test „Free bez sieci”) |

Zasilanie Memory: konsument `memory.indexer` czyta `search.document.indexed/.deleted` i `search.source.disabled` (publikowane wyłącznie dla kont Premium), pobiera tekst `GET /api/search/v1/documents/{id}/text` tokenem delegowanym `nexus.<source>.read` i buduje osadzenia w Qdrant tylko dla źródeł ze zgodą `mode=indexed`. Search nie korzysta z Qdranta; Memory nie buduje indeksu pełnotekstowego.

## 10. Cykl życia danych: usuwanie, eksport, utrata Premium

| Zdarzenie | Działanie | Termin |
|---|---|---|
| Usunięcie elementu | zdarzenie `*.deleted` — `DELETE`; zgubione zdarzenie — 404 przy uzgadnianiu — `DELETE` | p95 ≤ 10 s; najgorzej ≤ 24 h |
| Usunięcie folderu Cloud | `cloud.file.deleted` z `node_type = folder` — folder i dokumenty o prefiksie `facets.path` | ≤ 10 s |
| Odebranie udostępnienia | `cloud.share.deleted` (także przy wygaśnięciu udziału) — ponowne pobranie dokumentu; `chat.member.removed`, `calendar.calendar.unshared` — usunięcie członkostwa bez weryfikacji | ≤ 10 s |
| Odejście z organizacji | `identity.organization.membership_changed` — organizacja odfiltrowana także z tokenów sprzed zmiany | ≤ 10 s |
| Wyłączenie źródła | `PATCH /settings` — `DELETE` dokumentów źródła; `search.source.disabled` (Premium) | ≤ 60 s |
| Usunięcie konta | `identity.account.deleted` (grupa `search.events`) — wpis `deletion_runs` i `search:deleted:<sub>` (blokada zapisu, decyzja „Blokada zapisu po żądaniu usunięcia”) — jedna transakcja z `SET LOCAL` usuwanego `sub`: `documents`, `acl_group_members`, `source_state`, `index_failures`, `reindex_runs`, `user_settings`; Valkey: `search:query:<sub>:*`, `search:quota:<sub>:*`, `search:plan:<sub>` — `POST /api/identity/v1/internal/deletions/{sub}/receipts/search` z `result=deleted` — `XACK`. Konto nieznane — to samo potwierdzenie. Powtórzenie — bez drugiego skutku (klucz `deletion_id`). Magazyn niedostępny — brak `XACK`, zdarzenie wraca. Identyfikator usuniętego `sub` w `acl` cudzych dokumentów znika po usunięciu konta w aplikacjach źródłowych i najpóźniej po uzgadnianiu nocnym. Po komplecie potwierdzeń `nexus-identity` publikuje `identity.account.purged` | potwierdzenie ≤ 15 min (konto 200 000 dokumentów ≤ 60 min); brak potwierdzenia > 48 h = błąd `doctor` koordynatora |
| Eksport konta | `identity.account.export_requested` — `settings.json` (`disabled_sources`, `web_safe_search`; indeks pochodny nie jest eksportowany) w ZIP — `PUT /api/identity/v1/internal/exports/{id}/parts/search` z `Repr-Digest: sha-256=:<base64>:`; 201 przy przyjęciu, 200 przy powtórzeniu z tym samym skrótem; po komplecie części `identity.account.export_ready` | ≤ 30 min |
| Utrata Premium | indeks bez zmian (należy do Free); trasy i pola Premium — 402; publikacja `search.document.*` zatrzymana po `billing.entitlements.changed` | natychmiast |

## 11. Wybór technologii

| Warstwa | Technologia | Spójność z obecnym stosem |
|---|---|---|
| API i indeksator | Python 3.12, FastAPI, SQLAlchemy 2 (async, `asyncpg`), Alembic, pydantic-settings, uvicorn | backend Nexus AI (`backend/nexus`), `nexus-memory`; pozwala przenieść `research/web.py` i `research/store.py` bez przepisywania |
| Indeks | PostgreSQL 18.6 instancji platformy: `polish_ispell` (`pl_pl.dict`, `pl_pl.affix`, `polski.stop`), `unaccent`, `pg_trgm` — pliki obecne w `<katalog PostgreSQL>/usr/share/postgresql/18/tsearch_data/` | ta sama instancja co bazy składników; bez nowych pakietów (straż pakietów) |
| Szyna zdarzeń | Valkey Streams przez bibliotekę `nexus-events` (`nexus-platform/pakiety/`) | rozstrzygnięcie „Wspólne dane i synchronizacja”, wszystkie składniki |
| Ekstrakcja | PyMuPDF (PDF), parser HTML z `research/store.py`, Apache Tika w osobnym procesie (`MemoryMax` jednostki, limit 60 s) | kod `nexus-ai` |
| Interfejs | React + TypeScript + Vite; komponenty i tokeny `nexus-design`; Lit dla WebUI Nexus One | `frontend/` Nexus AI, rozstrzygnięcie „System projektowy i nawigacja między aplikacjami” |
| Testy | pytest, testy kontraktowe (JSON Schema 2020-12, OpenAPI), Playwright, axe-core, k6 | kontrola jakości rozstrzygnięcia „Potok repozytoriów i wydań” |
| Wyszukiwanie w sieci | adapter HTTP (`httpx`); SearXNG (dev, przedsionki) | `research/web.py` |

## 12. Kroki wdrożenia, kryteria ukończenia, nakład

### 12.1 Kroki repozytorium `nexus-search`

Kroki, zależności i kryteria ukończenia prowadzi plan wykonawczy `search` (poza repozytorium) (kroki od „Repozytorium `nexus-search` z szablonu” do „Przedsionek ekosystemu i produkcja publiczna”, **77 osd**); dni — harmonogram plan wykonawczy `overview` (poza repozytorium), wariant zalecany.

| Krok | Zakres | Osd | Dni |
|---|---|---|---|
| `search.01` | repozytorium z szablonu, szkielet FastAPI na kontrakcie usługi, tokeny, zakresy, problemy RFC 9457, `/health/*` na 9360, `/metrics` na 9361, kontrola jakości | 4 | 85,5–89,5 |
| `search.02` | schemat, konfiguracja `polish`, partycje, RLS `FORCE`, role, tabele z rozdziału „Model danych i izolacja” | 3 | 89,5–92,5 |
| `search.03` | parser, `tsquery`, ranking, `/search`, `/suggest`, fasety, kursor, katalog ustawień, `links.py`, rozgrzanie puli | 6 | 92,5–98,5 |
| `search.04` | zestaw wzorcowy trafności po polsku w kontroli jakości | 4 | 107–111 |
| `search.05` | indeksator: grupy `search.indexer` i `search.events`, łączenie zmian, pobieranie, zapis po `source_version`, 404/410, członkostwa, ponowienia, outbox, blokada zapisu po usunięciu | 6 | 93–99 |
| `search.06` | reindeksacja, uzgadnianie nocne, `/reindex`, `/sources`, `nexus-search-cli` | 4 | 103–107 |
| `search.07` | ekstrakcja tekstu i `/internal/extract` | 4 | 111–115 |
| `search.08` | pakiet `search-contract` z poleceniem `nexus-search-contract test`; wpisy typów `search.*` i konsumentów w rejestrze rozstrzygnięcia „Wspólne dane i synchronizacja” | 3,5 | 89,5–93 |
| `search.09` | odwzorowania sześciu źródeł, włączanie po kolei | 7 | 112,5–119,5 |
| `search.10` | usunięcie i eksport konta, wyłączenie źródła | 4 | 99–103 |
| `search.11` | testy izolacji w kontroli jakości | 3 | 119,5–122,5 |
| `search.12` | wyszukiwanie w sieci: adapter, SearXNG, dostawca produkcyjny, limit, budżet, wyłącznik, rezerwa | 5 | 106,5–111,5 |
| `search.13` | strona wyników, `@nexus/search-ui` (React i Lit), skróty, historia lokalna | 8 | 98,5–106,5 |
| `search.14` | osadzenie w powłoce (podpowiedzi przez BFF aplikacji gospodarza) i w Nexus One | 2 | 122,5–124,5 |
| `search.15` | Premium: tokeny delegowane, zgody, dziennik dostępu, `/queries`, `/documents/{id}/text`, RRF z Memory, `extensions/premium.json`, `/premium-extension-events` | 5,5 | 122,5–128 |
| `search.16` | metryki, alerty, k6 | 3 | 119,5–122,5 |
| `search.17` | indeksowanie początkowe kont przeniesionych w rozstrzygnięciu „Start bez migracji danych z Nexusa 1.0” (`requested_by = migration`, 50 dokumentów/s na źródło) | 2 | 128,5–130,5 |
| `search.18` | wydanie: przedsionek składnika — produkcja wewnętrzna | 2 | 130,5–132,5 |
| `search.19` | przedsionek ekosystemu i produkcja publiczna | 1 | 132,5–133,5 |

### 12.2 Kroki przekrojowe tego rozwiązania (poza repozytorium `nexus-search`)

| Nr | Krok | Kryterium ukończenia | Zależność | Osd |
|---|---|---|---|---|
| `r06.01` | publikacja kontraktu `search-documents`, `search-acl-groups` i wpisy w rejestrze typów rozstrzygnięcia „Wspólne dane i synchronizacja” (typy z rozdziału „Zdarzenia”, poprawki konsumentów z rozdziału „Stan ujednolicenia innych plików”) | pakiet wydany; schemat waliduje się jako JSON Schema 2020-12; `nexus-contract check-events` bez typów spoza rozdziału „Zdarzenia” i bez konsumenta `search.indexer` dla `one.history.changed`, `wallet.pass.*`, `mail.mailbox.created` | krok „Pakiet kontraktu dla aplikacji” planu `search` | 1 |
| `r06.02` | decyzje właściciela „Dostawca wyszukiwania w sieci”, „Historia Nexus One w Search”, „Przepustki Wallet i faktury w Search”, „Limit `search.web_per_day` dla Free”; wpis limitów w `nexus-billing` | odpowiedzi w rejestrze decyzji; `GET /api/billing/v1/entitlements/{sub}` na przedsionku zwraca `search.web_per_day` (test kroku „Wyszukiwanie w sieci” planu `search`) | właściciel | 0,5 |
| `r06.03` | uzgodnienie z Nexus Memory zapisu tras i zakresów (rozdział „Stan ujednolicenia innych plików”) i identyfikatorów działań (rozdział „Punkty rozszerzeń”) | `docs/architecture/memory.md` i `docs/architecture/agent-nexus.md` używają `/api/memory/v1/…`, `/api/search/v1/…`, `nexus.memory.internal`, `wymagana-zgoda`; krok „Wejście Premium” zielony | kroki „Zgody i punkt decyzji” i „Indeksowanie danych aplikacji Free po zgodzie `mode=indexed`” planu `memory` | 0,5 |
| `r06.04` | pozycje z `docs/architecture/search.md`, rozdział „Pozycje do kryteriów kroków aplikacji” jako kryteria kroków planów `mail`, `cloud`, `photos`, `calendar`, `contacts`, `chat` | każda pozycja obecna w kolumnie kryterium wskazanego kroku | plany aplikacji | 0,5 |
| `r06.05` | włączanie źródeł na `test` w kolejności `mail` — `cloud` — `contacts` — `calendar` — `photos` — `chat` | E2E kroku „Odwzorowania sześciu źródeł” zielone na `test` dla każdego źródła | kroki aplikacji z rozdziału „Pozycje do kryteriów kroków aplikacji” w `docs/architecture/search.md` | ujęte w kroku „Odwzorowania sześciu źródeł” |
| `r06.06` | pole wyszukiwania w powłoce (rozstrzygnięcie „System projektowy i nawigacja między aplikacjami”) i w Nexus One (krok „Nexus Search w przeglądarce” planu `one`) | E2E kroku „Osadzenie w powłoce i w Nexus One” zielone | kroki „Pole wyszukiwania powłoki” planu `design`, „Rejestr, stan aplikacji i panel startowy” planu `home` i „Nexus Search w przeglądarce” planu `one` | ujęte w kroku „Osadzenie w powłoce i w Nexus One” |
| | **Razem poza repozytorium** | | | **2,5** |

Nakład tego rozwiązania łącznie: **79,5 osobodnia** (77 w `search` + 2,5 przekrojowo). Nakład aplikacji źródłowych na kontrakt i zdarzenia (16,5 osd, tabela w `docs/architecture/search.md`, rozdział „Co dostarcza każda aplikacja”) jest w ich planach; obserwowalność wspólna w `platforma`, moduł uprawnień w `platnosci`, piaskownica i konektory agenta w `agent-nexus` — tu bez osobodni (rozstrzygnięcie wiążące „Nakład liczony raz”). Przy decyzji „tak” w sprawie „Historia Nexus One w Search” albo „Przepustki Wallet i faktury w Search”: +0,5 osd na źródło w kroku „Odwzorowania sześciu źródeł” (oraz 4 osd kroku „Indeks historii dla Nexus Search za zgodą” planu `one` albo 1,5 osd kroku „Dokumenty dla Nexus Search” planu `wallet` w planach tych aplikacji).

### 12.3 Miejsce w harmonogramie (plan wykonawczy `overview` (poza repozytorium), wariant zalecany)

| Okres (dzień) | Kroki | Warunek wejścia |
|---|---|---|
| 85,5–93 | kroki „Repozytorium `nexus-search` z szablonu”, „Schemat i konfiguracja FTS” i „Pakiet kontraktu dla aplikacji” (pakiet kontraktu zaraz po szkielecie — krok „Zdarzenia i trasy dla innych składników” planu `mail` i kroki dokumentów aplikacji na niego czekają) | szablon repozytorium, oświadczenia planu (krok „Oświadczenia planu” planu `tozsamosc`), kontrakt aplikacji Free (kroki „Zestaw zgodności `conformance/service` szkieletu usługi” i „Wpięcie kontraktu w szablon repozytorium” rozstrzygnięcia „Wspólne dane i synchronizacja”) |
| 92,5–115 | kroki od „Usługa zapytań” do „Ekstrakcja tekstu plików” oraz „Cykl życia konta”, „Wyszukiwanie w sieci” i „Interfejs” | źródła w budowie; decyzja właściciela „Dostawca wyszukiwania w sieci” (decyzja planu głównego „Wyszukiwanie w sieci bez AI”) przed krokiem „Wyszukiwanie w sieci” (dzień 106) |
| 112,5–119,5 | krok „Odwzorowania sześciu źródeł” (sześć źródeł) | kroki „Zdarzenia i trasy dla innych składników” (`mail`), „Most Nextclouda i zdarzenia `cloud.*`” i „Dokumenty dla indeksu Search” (`cloud`), „Zdarzenia `contacts.*`” (`contacts`), „Proces worker” i „Dokumenty wyszukiwania” (`calendar`), „Zdarzenia `photos.*` i dokumenty Search” (`photos`), „Zdarzenia, rejestr, dokumenty dla Search i podglądy powiadomień” (`chat`) |
| 119,5–133,5 | kroki „Zestaw testów izolacji”, „Osadzenie w powłoce i w Nexus One”, „Wejście Premium”, „Obserwowalność i obciążenie”, „Indeksowanie początkowe kont przeniesionych przy migracji”, „Wydanie” (wydanie wewnętrzne w dniu 132,5) i „Przedsionek ekosystemu i produkcja publiczna” | krok „Zgody i punkt decyzji” planu `memory` dla kroku „Wejście Premium”; potem krok „Indeksowanie danych aplikacji Free po zgodzie `mode=indexed`” planu `memory` (drugie wydanie Memory, dzień 137,5) |

## 13. Wpływ na aplikacje i usługi

Co dostarcza każda aplikacja i usługa (z krokami i nakładem w ich planach) oraz pozycje do kryteriów kroków aplikacji — `docs/architecture/search.md`, rozdziały „Co dostarcza każda aplikacja” i „Pozycje do kryteriów kroków aplikacji”. Wspólny test każdej aplikacji źródłowej: `nexus-search-contract test --base-url <aplikacja na przedsionku>` zielony w kontroli jakości. Nakład aplikacji źródłowych na kontrakt i zdarzenia jest w ich planach.

## 14. Ryzyka

| Ryzyko | Skutek | Działanie |
|---|---|---|
| Koszt i warunki dostawcy wyszukiwania w sieci (cena za zapytanie, zakaz przechowywania, wymóg oznaczenia źródła, wycofanie usługi — przykład: Bing Web Search API wycofane w 2025 r.) | koszt rośnie z liczbą kont Free; przerwa w usłudze | `WebSearchProvider` (wymiana bez zmiany API), limit dzienny z `nexus-billing`, budżet z wyłącznikiem, `fallback_url` |
| SearXNG na produkcji | AGPL-3.0 przy usłudze dla klientów, blokady wyszukiwarek źródłowych | tylko dev i przedsionki |
| Słaba tolerancja literówek w PostgreSQL FTS | gorsze trafienia przy błędzie w środku słowa | trygramy na tytułach i kontaktach; kategoria „literówki” w zestawie wzorcowym; punkt rewizji (decyzja „Punkt rewizji silnika”) |
| Ładowanie słownika `polish_ispell` (≈ 150 ms przy pierwszym użyciu w połączeniu) | skoki czasu odpowiedzi | pula stałych połączeń z rozgrzaniem; kontrola `slownik_polish_ispell` w `ready` |
| Wzrost bazy przy dużych skrzynkach (indeks bez limitu liczby dokumentów) | dysk instancji PostgreSQL | `body_text` ≤ 16 000; pomiar bajtów na dokument w kroku „Obserwowalność i obciążenie” planu `search`; przy przekroczeniu — klucz uprawnień do `platnosci` (decyzja właściciela) |
| Wyciek wyników między kontami | incydent bezpieczeństwa | dwie granice (warunek w zapytaniu + RLS `FORCE`), 404 dla cudzych identyfikatorów, testy kroku „Zestaw testów izolacji” w każdej kontroli jakości; reakcja: `systemctl stop danaco-nexus-search`, wpis incydentu, test izolacji |
| Nadanie dostępu przez sfałszowane zdarzenie | odczyt cudzych danych | nadanie członkostwa tylko po weryfikacji w źródle; `subject` koperty musi równać się `user_id` dokumentu |
| Spóźnione zdarzenie aplikacji po usunięciu konta | odtworzenie danych usuniętego konta | blokada zapisu (decyzja „Blokada zapisu po żądaniu usunięcia”); test w kroku „Indeksator” |
| Pozycje do kryteriów kroków aplikacji nieprzyjęte w planach aplikacji | opóźnione odebranie dostępu (do 24 h przez uzgadnianie) | pozycje jako kryteria kroków; test kontraktowy w kontroli jakości aplikacji |
| Zależność od terminów sześciu aplikacji | późniejsze pełne „Szukaj wszędzie” | źródła niezależne; wydanie z dostępnymi źródłami |
| Niezgodności zapisu tras i zakresów między plikami (rozdział „Stan ujednolicenia innych plików”) | czerwone kontraktowe kontrole jakości przy integracji | krok „Uzgodnienie z Nexus Memory zapisu tras i zakresów” przed krokiem „Wejście Premium”; kontrola jakości z listą nazw wycofanych |

Blokady zewnętrzne: umowa i klucz API dostawcy wyszukiwania w sieci (decyzja właściciela „Dostawca wyszukiwania w sieci”); przy wariancie poddomen — rekordy DNS i certyfikaty `search.danaco-nexus.pl`, `search.przedsionek.danaco-nexus.pl`, `search.test.danaco-nexus.pl` (sprawa „Adresy aplikacji: poddomeny czy ścieżki”, decyzje planu głównego „Adresy aplikacji” i „DNS i certyfikaty”).

## 15. Stan ujednolicenia innych plików

Ustalenia tego rozwiązania są naniesione w `docs/architecture/search.md`, plan wykonawczy `search` (poza repozytorium), `docs/architecture/memory.md`, `docs/architecture/agent-nexus.md`, `docs/architecture/cloud.md`, `docs/architecture/ecosystem-structure.md` i rejestrze zdarzeń `docs/adr/0004-shared-data-and-sync.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)” (2026-10-04):

| Sprawa | Wersja obowiązująca |
|---|---|
| usunięcie i eksport konta | potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/search`, część `PUT /api/identity/v1/internal/exports/{id}/parts/search` (rozstrzygnięcia wiążące „Usunięcie konta” i „Eksport danych”); `identity.account.deleted` wyłącznie w grupie `search.events` (decyzja „Podział grup konsumentów”) |
| lejek | `search.premium_extension.viewed` / `.activated` z `extension_id` (rozstrzygnięcie wiążące „Punkty Premium w aplikacjach Free”) |
| porty | produkcja 9360 / 9361, indeksator 9362; przedsionek składnika 9365 / 9366; `test` 9367 / 9368; `/metrics` na 9361 |
| trasy, zakresy i błędy Memory | `/api/memory/v1/…`, `nexus.memory.internal`, `403 wymagana-zgoda` |
| token konta po żądaniu usunięcia | `401 konto-nieaktywne` z `reason = "deleted"` (`docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”) |
| ekstrakcja | `DANACO_NEXUS_2_SEARCH_EXTRACT_MAX_MB = 10`, wspólna z Memory (decyzja „Jedna ekstrakcja tekstu w ekosystemie”); w Nexus AI dziś `research_page_max_mb = 8` |
| klient indeksatora | `nexus-search-service` |
| działania Search | `search.results.answer`, `search.results.semantic`, `search.box.ask_agent`, `search.result.summarize` (`docs/architecture/ecosystem-structure.md`, rozdział „Punkty rozszerzeń Premium w aplikacjach Free”) |
| zdarzenia Cloud | usunięcie folderu jako `cloud.file.deleted` z `node_type = folder`; odebranie udostępnienia jako `cloud.share.deleted`; bez konsumenta `search.indexer` dla `mail.mailbox.created`, historii Nexus One i przepustek Wallet; `search.events` wśród odbiorców `memory.grant.*` |
| podpowiedzi powłoki | przez BFF aplikacji gospodarza i `GET /api/search/v1/internal/accounts/{sub}/suggest` (`docs/adr/0008-design-system-and-navigation.md`, decyzja „Podpowiedzi wyszukiwania przez BFF gospodarza”) |

## 16. Sprawy do decyzji właściciela

| Nr | Sprawa | Warianty | Rekomendacja | Termin (dzień harmonogramu) | Kroki zależne | Decyzja planu głównego |
|---|---|---|---|---|---|---|
| Sprawa 07 | Dostawca wyszukiwania w sieci | (a) płatne API niezależnego indeksu przez adapter z limitem i budżetem; (b) SearXNG dla klientów; (c) tylko przekierowanie do wyszukiwarki zewnętrznej | (a) z (c) jako rezerwą; do akceptacji: dostawca, cennik i warunki (cena — NIEZNANE, do sprawdzenia w dniu decyzji), budżet miesięczny | 106,5 | krok „Wyszukiwanie w sieci” planu `search` | decyzja planu głównego „Wyszukiwanie w sieci bez AI” |
| Sprawa 16 | Limit `search.web_per_day` dla Free (oraz `search.web_agent_per_day` dla Premium) | wartość liczbowa | 200 dziennie dla Free; dla agenta osobny licznik o wartości z cennika Premium (rozstrzygnięcie „Cennik i lejek”) | 27 | kroki „Wyszukiwanie w sieci” planu `search` i „Katalog cech `entitlements/catalog/features.yaml` + schemat JSON” planu `platnosci` | decyzja planu głównego „Limity Free” |
| Sprawa 04 | Historia Nexus One w Search | (a) wyłącznie lokalnie; (b) indeks serwerowy za osobną, domyślnie wyłączoną zgodą | (a) | przed krokiem „Odwzorowania sześciu źródeł” | kroki „Indeks historii dla Nexus Search za zgodą” planu `one` i „Odwzorowania sześciu źródeł” planu `search` | decyzja planu głównego „Historia Nexus One w Search, przepustki Wallet w Search” |
| Sprawa 05 | Przepustki Wallet i faktury w Search | (a) poza indeksem w etapie 1; (b) przepustki bez kodu, numeru i notatek | (a) | przed krokiem „Odwzorowania sześciu źródeł” | kroki „Dokumenty dla Nexus Search” planu `wallet` i „Odwzorowania sześciu źródeł” planu `search` | decyzja planu głównego „Historia Nexus One w Search, przepustki Wallet w Search” |
| D-11 | Indeks w automatyzacji kopii | (a) poza kopiami (odbudowa z aplikacji); (b) w kopiach platformy | (a) — mniej kopii danych osobowych; decyzja wyłącznie właściciela (rozstrzygnięcie „Wsparcie i eksploatacja”) | przed krokiem „Przedsionek ekosystemu i produkcja publiczna” | runbook rozstrzygnięcia „Wsparcie i eksploatacja” | decyzja planu głównego „Kopie zapasowe i punkt cofnięcia” |
| nr 18 | Adresy aplikacji: poddomeny czy ścieżki | poddomeny / ścieżki | poddomeny (`search.danaco-nexus.pl`); Search działa w obu wariantach bez reindeksacji (decyzja „`deep_link` względny wobec korzenia aplikacji”) | 30 | krok „Osadzenie w powłoce i w Nexus One” planu `search`, `redirect_uris` | decyzja planu głównego „Adresy aplikacji” |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
