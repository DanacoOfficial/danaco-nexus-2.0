# Plan wykonawczy — Nexus Search (`search`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `solutions/10-r10.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy okien O1–O3, kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `plan-wykonawczy-search.md` (para: `architektura-search.md`) |
| Składnik | `search` — Nexus Search, aplikacja usługowa Free (bez AI) |
| Repozytorium | `nexus-search/kod` (repozytorium wewnętrzne aplikacji `nexus-search`; w `DanacoGroup/danaco-nexus-2.0` jako `nexus-search/` przez git subtree) |
| Pozycja w tabeli składników | `n = 16` (`architektura-nexus.md` rozdz. 0.3); wartości — `architektura-search.md` rozdz. 0 |
| Warstwa | aplikacje Free (warstwa 2): Mail, One, Cloud, Photos, Calendar, Contacts, Password, Wallet, Chat, Search |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne i oznaczenia

Plan stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `architektura-nexus.md` (rozdz. 0.4 i zał. A) oraz kontrakt aplikacji Free i transport zdarzeń z `solutions/04-r04.md`; wartości składnika podaje `architektura-search.md` rozdz. 0. Kroki mają identyfikatory `search.01` …; zależności od innych planów zapisano identyfikatorami ich kroków, kroki rozwiązań przekrojowych — `r04.R01`, `r04.K01`, `r07.01` … (`architektura-nexus.md` rozdz. 0.5).

Treść kroków innych składników — rozdz. 7. Kroki przekrojowe rozwiązania r06 (`r06.01`–`r06.06`) — `solutions/06-r06.md` rozdz. 12.2.

## 1. Kroki

| Nr | Krok | Wynik | Kryterium ukończenia (maszynowe) | Zależność | Osobodni |
|---|---|---|---|---|---|
| `search.01` | Repozytorium `nexus-search` z szablonu, szkielet FastAPI (`nexus-app-contract`, S1–S15), BFF (logowanie `nexus-search-web`, sesja `__Host-nexus_search_session`, `shell/*`), weryfikacja tokenów, zakresy, 401/402/403/404, problemy z katalogu, `/health/*` na 9360, `/metrics` na 9361, kontrola jakości | repozytorium w `DanacoGroup`, potok zielony | kontrola jakości (ruff, mypy `--strict`, pytest, gitleaks, osv-scanner, Trivy) zielona; `conformance/service` zielony; `ready` = 503 po zatrzymaniu bazy; token bez `nexus.search.write` i `nexus.search.read` → 403, obcy wystawca → 401, token z `act` przy `free` → 402; `POST` bez `X-Nexus-Request` → 403; odpowiedzi BFF bez tokenów | `platforma.W06`, `tozsamosc.05`, `tozsamosc.07`, `home.15`, `r04.K07`, `r04.K08` | 4 |
| `search.02` | Schemat i konfiguracja FTS: `documents` z partycjami, `acl_group_members`, `polish_ispell`, `unaccent`, `pg_trgm`, RLS `FORCE`, rola `nexus_search_app`, pozostałe tabele z architektury rozdz. 4 (w tym `deletion_runs`, `processed_events`, `event_outbox`) | migracje Alembic | `alembic upgrade head` i `downgrade base` na czystej bazie; `SELECT ts_lexize('polish_ispell','faktury')` = `{faktura}`; zapytanie bez `SET LOCAL search.user_id` → błąd albo 0 wierszy; rola aplikacji bez `BYPASSRLS` (`pg_roles`); wstawienie członkostwa innego użytkownika → naruszenie polityki | `search.01`, `platforma.E12`, `platforma.E24` | 3 |
| `search.03` | Usługa zapytań: parser operatorów, budowa `tsquery` (polish OR simple/unaccent), ranking, `/search`, `/suggest`, fasety, kursor, katalog ustawień, składanie adresów z rejestru aplikacji (`links.py`); pula połączeń z rozgrzaniem słownika | trasy z architektury rozdz. 3.1 (bez `/web` i Premium) i trasa wewnętrzna `GET /api/search/v1/internal/accounts/{sub}/suggest` | test kontraktowy OpenAPI; przypadki z `search.test.ts` przechodzą w `test_parser.py`; pierwsze zapytanie po starcie puli < 50 ms; test `links.py`: ten sam dokument daje poprawny `url` dla rejestru w wariancie ścieżek i poddomen; token `nexus.search.read` bez `act` → 200 na `/suggest`; trasa wewnętrzna podpowiedzi przyjmuje klienta z listy `x-nexus-clients`, obcego → 403 | `search.02`, `platnosci.U04`, `home.07` | 6 |
| `search.04` | Zestaw wzorcowy trafności po polsku i jego uruchamianie w kontroli jakości | `tests/relevance/pl`: korpus ≥ 5 000 dokumentów 6 źródeł (generator `faker` pl_PL + teksty ręczne), ≥ 200 zapytań w kategoriach: odmiana, bez znaków diakrytycznych, literówki w nazwiskach, prefiksy, frazy, operatory, kody (`FV/2026/10/15`), adresy e-mail, zapytania bez wyników | kontrola jakości: nDCG@10 ≥ 0,85; MRR ≥ 0,80; Recall@10 = 1,0 w kategoriach „odmiana” i „bez znaków”; 0 trafień dla zapytań negatywnych; wynik zapisany jako artefakt budowy | `search.03` | 4 |
| `search.05` | Indeksator: konsument grup `search.indexer` i `search.events` (`nexus_events.Consumer`), łączenie zmian, pobieranie dokumentu, zapis idempotentny po `source_version`, usuwanie przy 404/410, członkostwa grup (architektura rozdz. 3.3.4), ponowienia (1 s → 15 min, 8 prób), `index_failures`, przekaźnik `event_outbox`, publikacja `search.document.*` dla Premium i `search.reindex.*`, blokada zapisu po żądaniu usunięcia (D-17) | usługa `danaco-nexus-search-indexer` (port 9362) | test z fałszywym źródłem: 10 000 zdarzeń z duplikatami i odwróconą kolejnością → stan indeksu równy stanowi źródła; awaria źródła 5 min → 0 utraconych zdarzeń; opóźnienie zdarzenie → wyszukiwalność p95 ≤ 10 s przy 200 zdarzeniach/s; zdarzenie trujące → wpis w `nexus:events:dead:search.indexer` po 10 dostarczeniach; koperta z `subject` ≠ `user_id` dokumentu → dokument odrzucony; zdarzenie aplikacji po `identity.account.deleted` → brak zapisu; grupa `search.indexer` nie czyta `nexus:events:identity`; `nexus-contract check-events` zielone | `search.02`, `r04.R03`, `r04.R04`, `r04.R06`, `tozsamosc.05` | 6 |
| `search.06` | Pełna reindeksacja i uzgadnianie nocne (dokumenty i członkostwa grup), `/reindex`, `/sources`, `nexus-search-cli` | `reindex.py`, timer `reconcile` | test: indeks z 500 sierotami, 500 brakami i 50 nieaktualnymi członkostwami → po uzgadnianiu 0 różnic; drugi `POST /reindex` w ciągu 24 h → 429; reindeksacja 100 000 dokumentów ≤ 15 min; każdy przebieg → para `search.reindex.started` i `.completed`/`.failed` | `search.05` | 4 |
| `search.07` | Ekstrakcja tekstu plików (PDF, DOCX, ODT, XLSX, HTML, tekst) z `content_url`, `POST /internal/extract` dla Memory, limity (`NEXUS_SEARCH_EXTRACT_MAX_MB`), proces Tika | `extract/` | testy na 20 plikach wzorcowych: tekst zgodny z oczekiwanym (podobieństwo ≥ 0,98); plik 11 MB → tylko metadane, `truncated`; zawieszony Tika → przerwanie po 60 s bez zatrzymania indeksatora; obsługa odpowiedzi `content_url`: 403 (drugie użycie albo po 300 s), 409 (zmieniony plik) → ponowne pobranie dokumentu, nie błąd trwały | `search.05`, `cloud.14` | 4 |
| `search.08` | Pakiet kontraktu dla aplikacji: `packages/search-contract` (schemat JSON, OpenAPI tras `search-documents` i `search-acl-groups`, polecenie `nexus-search-contract test --base-url`), źródło wzorcowe; wpis typów `search.*` i konsumentów w rejestrze zdarzeń | wydany pakiet (wydanie przed krokami aplikacji — zależy tylko od szkieletu) | aplikacja wzorcowa przechodzi testy; dokument z `deep_link` bezwzględnym albo `//…`, `user_id` niezgodnym z parametrem, `body_text` > 16 000 znaków, `source` spoza wyliczenia → odrzucony z błędem walidacji; wywołanie bez `user_id` → 400; token bez `nexus.<id>.internal` → 403 | `search.01`, `r04.R02` | 3,5 |
| `search.09` | Odwzorowania sześciu źródeł (`sources/*.py`): pola, rodzaje, fasety, wagi, grupy; włączenie źródeł w kolejności: `mail`, `cloud`, `contacts`, `calendar`, `photos`, `chat` | źródła aktywne na przedsionku | dla każdego źródła: E2E na przedsionku — utworzenie elementu w aplikacji → trafienie w `/search` ≤ 10 s; usunięcie → brak trafienia ≤ 10 s; dla `cloud`: `cloud.file.deleted` folderu (`node_type = folder`) z 50 plikami → 0 trafień ≤ 10 s, `cloud.share.deleted` → 0 trafień u odbiorcy ≤ 10 s; dla `chat` i `calendar`: odebranie członkostwa → 0 trafień dla odebranego użytkownika ≤ 10 s; testy kontraktowe zielone w repozytorium aplikacji | `search.08`, `mail.05`, `cloud.13`, `cloud.14`, `contacts.08`, `calendar.09`, `calendar.10`, `photos.10`, `chat.11` | 7 |
| `search.10` | Cykl życia konta: konsument `identity.account.deleted` w grupie `search.events` (potwierdzenie `receipts`), część eksportu z `identity.account.export_requested` (`PUT /api/identity/v1/internal/exports/{export_id}/parts/search`), wyłączenie źródła, usunięcie elementu | `lifecycle/deletion.py`, `lifecycle/export.py`, `purge.py` | `conformance/account-deletion` (`r04.R10`) i `conformance/account-export` (`r04.R11`) zielone; 0 wierszy użytkownika we wszystkich tabelach i potwierdzenie `receipts` z `result=deleted` ≤ 15 min (konto 200 000 dokumentów ≤ 60 min); konto nieznane → to samo potwierdzenie; powtórzenie z tym samym `deletion_id` → bez drugiego skutku; zdarzenie dostarczone ponownie → brak drugiego skutku; token usuniętego `sub` → 401 `konto-nieaktywne`; część eksportu z `Repr-Digest` zgodnym → 201; `PATCH /settings` z wyłączeniem `mail` → 0 dokumentów `mail` ≤ 60 s | `search.05`, `r04.R10`, `r04.R11`, `tozsamosc.16` | 4 |
| `search.11` | Zestaw testów izolacji (API, SQL, zdarzenia, ACL, grupy, organizacje) w kontroli jakości | `tests/isolation` | 2 000 kont, 10 000 losowych zapytań → 0 wyników spoza `user_id`/`acl`; B odpytuje 100 losowych `document_id` A na każdej trasie → wyłącznie 404; zdarzenie ze sfałszowanym `subject` → dokument odrzucony; `chat.member.added` bez potwierdzenia w źródle → brak członkostwa; `identity.organization.membership_changed` → 0 dokumentów `acl_orgs` tej organizacji także dla tokenu sprzed zmiany | `search.09`, `search.10` | 3 |
| `search.12` | Wyszukiwanie w sieci: interfejs dostawcy, SearXNG (dev, przedsionek), dostawca produkcyjny według D-06, limit `search.web_per_day` z `nexus-billing`, budżet miesięczny z wyłącznikiem, przejście do wyszukiwarki zewnętrznej, `search.web.limit_reached` | `/web` | testy: limit dobowy z API uprawnień → wywołanie ponad limit zwraca `fallback_url` bez połączenia z dostawcą i dokładnie jedno `search.web.limit_reached` na dobę; żądanie do dostawcy nie zawiera nagłówków klienta (test na serwerze-atrapie); awaria dostawcy → 503 problem+json, nie 500 | `search.03`, `platnosci.U04`, decyzja właściciela O-07 | 5 |
| `search.13` | Interfejs: strona wyników w powłoce (zakładki aplikacji, filtry, podgląd, stany ładowania, pusty, błąd, brak wyników z podpowiedzią), `@nexus/search-ui` (komponenty wyników React, `<nexus-search-box>` Lit z punktem wpięcia wyników lokalnych dla Nexus One), skróty `/` i Ctrl K, historia lokalna | `web/`, `packages/search-ui` | Playwright: wyszukanie, filtr, przejście do elementu, klawiatura bez myszy; axe-core 0 naruszeń WCAG 2.2 AA; tsc i eslint bez błędów; Lighthouse dostępność 100; test komponentu Lit: wyniki dostarczone przez stronę osadzającą łączą się z podpowiedziami `/suggest` bez wysyłania ich do API | `search.03`, `design.06`, `design.07` | 8 |
| `search.14` | Osadzenie w powłoce i w Nexus One: podpowiedzi pola powłoki przez BFF gospodarza (`shell/suggest` → trasa wewnętrzna Search, `solutions/08-r08.md` R5), zakres bieżącej aplikacji (`app:` jako wstępny filtr); sprawdzenie pozycji „Nexus Search” na liście wyszukiwarek i pola nowej karty dostarczonych przez `one.19` | E2E podpowiedzi w trzech aplikacjach | E2E `nexus-home` na przedsionku ekosystemu: Ctrl K w dowolnej aplikacji → podpowiedzi ≤ 300 ms (pomiar w teście), bez żądań przeglądarki do pochodzenia Search; test Nexus One (`architektura-one.md` `newtab.mjs`): wybór „Nexus Search” → zapytanie z omniboksu otwiera stronę wyników z `?q=`; w dzienniku sieci brak adresów i tytułów historii | `search.13`, `design.10`, `home.07`, `home.15`, `one.19` | 2 |
| `search.15` | Wejście Premium: tokeny delegowane, filtr źródeł po zgodach, wpisy w dzienniku dostępu, `/queries`, `/documents/{id}/text`, scalanie RRF z Memory, deklaracja `extensions/premium.json` (architektura rozdz. 7), `ExtensionSlot` z `@nexus/design-shell`, `/premium-extension-events`; test „Free bez sieci” | `premium/`, `extensions/premium.json` | `nexus-contract check-extensions` (warstwa 3), zadanie `free-no-ai` (warstwy 1–2), `premium-free-guard.spec.ts` (warstwa 4) i strażnik wyjścia (warstwa 5) zielone; konto Free — przechwycenie ruchu wychodzącego podczas pełnego scenariusza UI i API → 0 połączeń do `nexus-memory`/`nexus-agent` i 0 wywołań `POST /queries`; zaślepka `teaser` → jedno `search.premium_extension.viewed` na sesję; konto Premium ze zgodą tylko na `mail` → agent dostaje wyłącznie dokumenty `mail`; każda odpowiedź dla agenta ma wpis w `access_log` Memory (liczba wpisów = liczba żądań); `query_id` po 600 s → 404 | `search.11`, `r04.K01`–`r04.K05`, `tozsamosc.20`, `memory.07`, `memory.08` | 5,5 |
| `search.16` | Obserwowalność i obciążenie: metryki `nexus_search_*`, alerty (zaległość, błędy, `index_failures`, strumienie martwych, wiek outboksu), k6 | `r12.25` | `promtool check rules` bez błędów; k6 na korpusie 5 mln dokumentów / 2 000 kont (konto największe 200 000): p95 `/search` ≤ 250 ms, p95 `/suggest` ≤ 120 ms przy 50 zapytaniach/s, 0 błędów 5xx | `search.09`, `r12.02` | 3 |
| `search.17` | Indeksowanie początkowe kont przeniesionych przy migracji | zadanie `migration` w `reindex_runs` | po przełączeniu aplikacji w oknach migracji: `source_state.reindex_state = idle` dla 100% kont z danymi; różnica liczby dokumentów indeks ↔ źródła = 0 (raport uzgadniania) | `search.06`, `migracja.18`, `migracja.19` | 2 |
| `search.18` | Wydanie: przedsionek repozytorium → produkcja wewnętrzna, cofnięcie | artefakt `<RRRRMMDD>-<GGMMSS>-<commit>` w rejestrze | kontrole z rozdz. 5 (etapy 1–4) zielone; próba cofnięcia przywraca poprzednią wersję < 2 min | wszystkie powyższe, `platforma.W07`, `platforma.W08`, `platforma.W09` | 2 |
| `search.19` | Przedsionek ekosystemu i produkcja publiczna: składnik w budowie głównej | wpis `nexus-search` w `components.lock.json`, scenariusze przekrojowe | E2E przedsionka ekosystemu (rozdz. 5, etap 5) zielone; po promocji publicznej test dymny produkcji: `curl -fsS '127.0.0.1:9360/health/ready?rodzaj=lekka'` → 200, zapytanie konta kontrolnego zwraca dokument kontrolny, `nexus_search_indexer_lag_seconds` < 30 s przez 30 min | `search.18`, `platforma.W10`, `platforma.W11`, `platforma.W12` | 1 |
| | **Razem** | | | | **77** |


## 2. Suma nakładu

77 osobodni po stronie `nexus-search` (`search.01` obejmuje BFF). Żadna pozycja nie przekracza 10 osobodni. Nakład aplikacji źródłowych na kontrakt i zdarzenia (architektura rozdz. 10.6.1) liczy się w ich planach; kroki przekrojowe r06 (2,5 osd) — `solutions/06-r06.md` rozdz. 12.2. Przy decyzji właściciela przywracającej historię One (O-04) albo przepustki (O-05): +0,5 osobodnia na źródło w `search.09`.

## 3. Wymagania migracyjne (poza planem 2.0)

> Migracja danych z Nexusa 1.0 jest poza planem budowy Nexusa 2.0 (decyzja właściciela 07.10.2026; ewentualnie osobny projekt). Rozdział zostaje wyłącznie jako materiał informacyjny i nie jest zależnością żadnego kroku.

| Co | Skąd | Kolejność | Uwagi |
|---|---|---|---|
| Brak danych do przeniesienia | Nexus AI nie ma indeksu pełnotekstowego danych użytkownika (wyszukiwanie IMAP `SEARCH` i WebDAV `SEARCH` działa na żywo, bez indeksu) | — | indeks powstaje od nowa w `search.17` |
| Ustawienie wyszukiwarki w sieci | `NEXUS_RESEARCH_SEARXNG_URL` w środowisku Nexus AI | przy wdrożeniu `search.12` | zmienna nieustawiona ani w konfiguracji produkcji, ani przedsionka Nexusa 1.0 (`zrodla-z-nexus-1-0.md`; `nexus.env`, `produkcja.env`, sprawdzone 2026-10-03) — dziś działa gałąź DuckDuckGo |
| Indeksowanie początkowe | indeks narasta od zera wraz z danymi 2.0 | od pierwszego dokumentu aplikacji źródłowej; z ograniczeniem 50 dokumentów/s na źródło | aplikacja może być aktywna, zanim indeks się zapełni; `/sources` pokazuje postęp |
| Historia Nexus One, przepustki Wallet | nie dotyczy — poza indeksem (D-04, D-05) | — | historia przeszukiwana lokalnie w przeglądarce; przepustki filtrowane w Wallet |

## 4. Ryzyka i blokady zewnętrzne

| Ryzyko | Skutek | Działanie |
|---|---|---|
| Koszt i warunki dostawcy wyszukiwania w sieci (D-06, decyzja O-07): cena za zapytanie, zakaz przechowywania wyników, wymóg oznaczenia źródła, zmiana warunków | koszt rośnie z liczbą kont Free (przy `search.web_per_day` = 200 górna granica to 200 zapytań na konto dziennie) | interfejs `WebSearchProvider` (wymiana dostawcy bez zmian API), budżet miesięczny z wyłącznikiem, przejście do wyszukiwarki zewnętrznej; Bing Web Search API zostało wycofane przez Microsoft w 2025 r. — przykład ryzyka |
| SearXNG na produkcji: AGPL-3.0 (udostępnianie usługi klientom = obowiązek udostępnienia kodu zmian) i blokady wyszukiwarek źródłowych (skill `searxng`: „część wyszukiwarek bywa czasowo blokowana”) | niestabilne wyniki, obowiązki licencyjne | SearXNG tylko dev/przedsionek (D-06) |
| Ładowanie słownika `polish_ispell` (≈ 150 ms przy pierwszym użyciu w połączeniu — pomiar w architekturze rozdz. 10.3) | skoki czasu odpowiedzi | pula stałych połączeń z rozgrzewką; kryterium w `search.03`; kontrola `slownik_polish_ispell` w `ready` |
| Rozmiar indeksu dla dużych skrzynek (indeks bez limitu liczby dokumentów, `architektura-platnosci.md` część U) | wzrost bazy | `body_text` ≤ 16 000 znaków; pomiar bajtów na dokument w `search.16`; przy przekroczeniu budżetu dysku — propozycja cechy w katalogu uprawnień (`architektura-platnosci.md` część U) |
| Zależność od terminów aplikacji źródłowych (`search.09`) | źródła dochodzą stopniowo | źródła niezależne: brak jednego nie blokuje wydania z pozostałymi |
| Wymagania kontraktu nieprzyjęte w planach aplikacji (architektura rozdz. 10.6.2) | brak `calendar.calendar.unshared`, `cloud.share.deleted` przy wygaśnięciu udziału → opóźnione odebranie dostępu (do 24 h przez uzgadnianie) | pozycje jako kryteria kroków aplikacji; test kontraktowy w kontroli jakości aplikacji |
| Rejestr zdarzeń niezgodny z nadawcami | kontrola jakości `check-events` czerwona u nadawcy albo konsumenta | wpisy rejestru według nadawców w `search.08` i `r06.01` |
| Decyzja właściciela odwrotna do rekomendacji (O-04, O-05) | dodatkowe źródło | kontrakt przyjmuje nowe źródło jako zmianę minor; +0,5 osobodnia na źródło (rozdz. 2) |
| Trafność literówek bez wyszukiwarki z tolerancją literówek | słabsze trafienia dla zapytań z błędem w środku słowa | trygramy na tytułach i nazwach; kryterium zestawu wzorcowego; punkt rewizji D-02 |

Blokady zewnętrzne: umowa i klucz API dostawcy wyszukiwania w sieci (O-07); przy wariancie poddomen — rekordy DNS i certyfikat dla `search.danaco-nexus.pl`, `search.test.danaco-nexus.pl` i `search.przedsionek.danaco-nexus.pl` (`architektura-design.md` sprawa 5, zakłada właściciel). Brak zależności od sklepów i innych zasobów spoza serwera.

## 5. Wydanie: przedsionek repozytorium → produkcja wewnętrzna → budowa główna → produkcja publiczna

| Etap | Kontrola przejścia |
|---|---|
| 1. Kontrola jakości | wspólne kontrole jakości (ruff, mypy, pytest, testy kontraktowe, gitleaks, osv-scanner, Trivy, tsc, eslint), **zestaw trafności (progi `search.04`)**, **testy izolacji (`search.11`)**, `nexus-contract check-events`, `check-extensions`, `free-no-ai`, `conformance/service`, `conformance/account-deletion`, `conformance/account-export` |
| 2. Artefakt | wersja `<RRRRMMDD>-<GGMMSS>-<commit 8 znaków>`, niezmienny (wzorzec `nexus-ai/deploy/wydania`, `platforma.W07`); w artefakcie `meta/openapi.json`, `meta/premium-extensions.json` |
| 3. Przedsionek repozytorium (`search.przedsionek.danaco-nexus.pl`, `-przedsionek`, `platforma.W08`) | migracje na bazie przedsionka; E2E: sześć źródeł na atrapach aplikacji z pakietu kontraktu, usunięcie konta zdarzeniem `identity.account.deleted` (`search.10`), `/web` na SearXNG; `127.0.0.1:9365/health/ready?rodzaj=lekka` 200; zaległość indeksatora < 30 s |
| 4. Produkcja wewnętrzna | artefakt w rejestrze, kanał `wewnetrzna` (`platforma.W09`); wydania wyłącznie z `main` po zielonej kontroli jakości na serwerze (scalanie lokalne, bez PR) |
| 5. Przedsionek ekosystemu (`search.beta.danaco-nexus.pl`, `-test`, `platforma.W11`) | `nexus-home` przypina wersję w `components.lock.json` (`platforma.W10`); E2E przekrojowe z prawdziwymi aplikacjami: dla każdego włączonego źródła utworzenie → trafienie ≤ 10 s i usunięcie → brak trafienia ≤ 10 s; Ctrl K w trzech różnych aplikacjach; usunięcie konta testowego → potwierdzenie `receipts/search` z `result=deleted` i `identity.account.purged`; konto Free → 0 żądań do usług Premium |
| 6. Produkcja publiczna | promocja `platforma.W12`; test dymny `search.19` (`ready`, zapytanie konta kontrolnego, zaległość < 30 s przez 30 min); przy niepowodzeniu — cofnięcie składnika przez `ekosystem cofnij` z kontrolą `rollback_floor` |
| Cofnięcie | poprzedni artefakt; migracje wyłącznie zgodne wstecz w obrębie dwóch wersji (fazy `expand` / `data` / `contract`, kolumny dodawane, nie usuwane) |

## 6. Kryteria akceptacji tematu r06

| Kryterium | Próg | Sprawdzenie |
|---|---|---|
| Trafność po polsku | nDCG@10 ≥ 0,85; MRR ≥ 0,80; Recall@10 = 1,0 dla odmiany i zapytań bez znaków; 0 trafień dla zapytań negatywnych | `search.04` w kontroli jakości każdego wydania |
| Izolacja | 0 wyników cudzych w 10 000 zapytań / 2 000 kont; wyłącznie 404 dla cudzych identyfikatorów; członkostwo bez potwierdzenia źródła nie nadaje dostępu | `search.11` |
| Czas odpowiedzi | p95 `/search` ≤ 250 ms, p95 `/suggest` ≤ 120 ms przy 50 zapytaniach/s i 5 mln dokumentów | `search.16` (k6) |
| Świeżość | zmiana w aplikacji wyszukiwalna p95 ≤ 10 s | `search.05`, `search.09` |
| Usuwanie | element i odebranie dostępu ≤ 10 s; konto: potwierdzenie `receipts` ≤ 15 min, potem 401 `konto-nieaktywne` | `search.09`, `search.10` |
| Free bez AI | 0 połączeń z kontem Free do `nexus-memory`/`nexus-agent`; 0 wywołań `POST /queries` | `search.15` |
| Niezależność od wariantu adresów | ten sam dokument daje poprawny adres w wariancie ścieżek i poddomen bez reindeksacji | `search.03` |
| Prywatność historii przeglądania | żadne żądanie Nexus One do API Search nie zawiera adresów ani tytułów z historii | `search.14` (test `architektura-one.md` `newtab.mjs`) |

## 7. Kroki innych składników i kroki, na które czekają inni

### 7.1 Kroki innych składników używane w tym pliku

| Odwołanie | Plan | Treść kroku | Do czego potrzebne |
|---|---|---|---|
| `platforma.W06`–`platforma.W12` | `plan-wykonawczy-platforma.md` część W | szablon, artefakt, przedsionek repozytorium, produkcja wewnętrzna, budowa główna, przedsionek ekosystemu, promocja publiczna | `search.01`, `search.18`, `search.19` |
| `platforma.E12`, `platforma.E24` | `plan-wykonawczy-platforma.md` część E | role PostgreSQL; miejsce składnika | `search.02` |
| `tozsamosc.05`, `tozsamosc.07`, `tozsamosc.16`, `tozsamosc.20` | `plan-wykonawczy-tozsamosc.md` | rejestr klientów (`nexus-search-web`, `nexus-search-service`, `nexus.search.internal`); `nexus-identity-client`; koordynator usunięcia i eksportu; wymiana tokenu | `search.01`, `search.05`, `search.10`, `search.15` |
| `home.07`, `home.15` | `plan-wykonawczy-home.md` | rejestr aplikacji z polem `url`; kontekst powłoki | `search.01`, `search.03`, `search.14` |
| `platnosci.U04` | `plan-wykonawczy-platnosci.md` | API uprawnień (`search.web_per_day`) | `search.03`, `search.12` |
| `design.06`, `design.07`, `design.10` | `plan-wykonawczy-design.md` | komponenty React i Lit; powłoka z polem wyszukiwania i `ExtensionSlot` | `search.13`, `search.14` |
| `r04.R02`–`r04.R06`, `r04.R10`, `r04.R11`, `r04.K01`–`r04.K08` | `solutions/04-r04.md` | rejestr typów, szyna, `nexus-events`, `check-events`, zestawy usuwania i eksportu; kontrakt aplikacji Free | `search.01`, `search.05`, `search.08`, `search.10`, `search.15` |
| `mail.05`, `cloud.13`, `cloud.14`, `photos.10`, `calendar.09`, `calendar.10`, `contacts.08`, `chat.11` | plany aplikacji | trasy `search-documents`, `search-acl-groups` i zdarzenia źródeł | `search.07`, `search.09` |
| `one.19` | `plan-wykonawczy-one.md` | pozycja „Nexus Search” i pole nowej karty | `search.14` |
| `memory.07`, `memory.08` | `plan-wykonawczy-memory.md` | zgody i dziennik dostępu; indeksowanie semantyczne | `search.15` |
| `r12.02`, `r12.25` | `solutions/12-r12.md` | obserwowalność | `search.16` |

### 7.2 Kroki Nexus Search, na które czekają inni

| Kto czeka | Krok | Co dostarcza krok |
|---|---|---|
| `mail.05`, `cloud.14`, `photos.10`, `calendar.10`, `contacts.08`, `chat.11` | `search.08` | pakiet `search-contract` z testem kontraktowym |
| `one.19` | `search.13` | `<nexus-search-box>` (Lit) i `/suggest` |
| `design.10` (pole powłoki) | `search.03` | trasa wewnętrzna podpowiedzi |
| `memory.08` | `search.07`, `search.15` | `/internal/extract`, `search.document.*`, `/documents/{id}/text` |
| `agent-nexus` (konektor `search`) | `search.15` | trasy dla tokenu z wymiany |
| `tozsamosc.16` | `search.10` | potwierdzenie `receipts/search`, część eksportu `search` |
