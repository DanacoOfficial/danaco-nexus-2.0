<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/memory.md -->
<!-- Responsibility:   Documents memory.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Architektura — Nexus Memory (`memory`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `docs/architecture/memory.md` (para: plan wykonawczy `memory` (poza repozytorium)) |
| Składnik | `memory` — Nexus Memory, usługa Nexus Premium |
| Repozytorium | `nexus-ai/kod`, moduł `packages/memory` (repozytorium wewnętrzne aplikacji `nexus-ai`; w `repozytorium danaco-nexus-2.0` jako `nexus-ai/` przez git subtree) |
| Pozycja w tabeli składników | `n = 19` (`docs/architecture/overview.md`, rozdział „Identyfikatory składników”); wartości — rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” |
| Warstwa | usługi Nexus Premium (warstwa 3): Agent Nexus, AI, Memory, Workspace, Builder, Studio, Video, Audio, Agents |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, protokół usunięcia konta i eksportu, prefiksy tras, katalog błędów RFC 9457, odbiorców i zakresy tokenów (w tym wymianę tokenu RFC 8693 dla usług warstwy 3 — krok „Wymiana tokenu RFC 8693” w plan wykonawczy `identity` (poza repozytorium)), kontrolę stanu i metryki, konwencję środowisk, wersje narzędzi (Python 3.12), kontrakt kredytów (`docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”) i punkty rozszerzeń Premium (załącznik „Punkty rozszerzeń Premium” w `docs/architecture/overview.md`; rejestracja działań w `extensions.json` usługi). Transport zdarzeń opisuje `docs/adr/0004-shared-data-and-sync.md`, obserwowalność — `docs/adr/0012-observability.md`, bezpieczeństwo i RODO — `docs/adr/0013-security-and-gdpr.md`. Kontraktów nie powtarza się tutaj; tabela podaje wartości tego składnika.

| Element | Wartość |
|---|---|
| Identyfikator kodu, pozycja `n` | `memory`, 19 |
| Repozytorium | `nexus-ai/kod`, moduł `packages/memory` (gałąź `main`, scalanie lokalne po zielonej kontroli jakości; wydanie z całą aplikacją `nexus-ai`) |
| Konta systemowe | `nexus-memory` (produkcja), `nexus-memory-test` (przedsionek ekosystemu), `nexus-memory-przedsionek` (przedsionek składnika) |
| Baza PostgreSQL | `nexus_memory` (klaster produkcji 5436), role `nexus_memory_app` (DML) i `nexus_memory_migrator` (DDL, tylko jednostka `danaco-nexus-memory-migracje`); przedsionek ekosystemu `nexus_memory_test`, przedsionek składnika `nexus_memory_przedsionek` (klaster 5434) |
| Valkey | użytkownik ACL `nexus_memory`, klucze `memory:*`, strumień `nexus:events:memory`; przedsionek ekosystemu `nexus_memory_test`, `test:memory:*`; przedsionek składnika `nexus_memory_przedsionek`, `przedsionek:memory:*` |
| Qdrant | kolekcje `memory_user_<hex>_minilm384`, `memory_space_<hex>_minilm384`; token JWT `rw` na kolekcje środowiska |
| Host i trasy publiczne | `memory.danaco-nexus.pl` — `/` (moduł interfejsu w powłoce Nexus Home), `/api/memory/v1/*`; przedsionek ekosystemu `memory.test.danaco-nexus.pl`, przedsionek składnika `memory.przedsionek.danaco-nexus.pl` |
| Trasy wewnętrzne | `/api/memory/v1/internal/*` i `/metrics` na porcie wewnętrznym `+1` (`127.0.0.1`), poza Caddy; `/health/live` i `/health/ready` na porcie HTTP (Caddy odpowiada na nie `404` z zewnątrz) |
| Sekrety | `<katalog sekretów>/` (pliki 0600), do procesu przez `LoadCredential` |
| Inne zasoby | — |

Architektura i plan są parą (plan wykonawczy `memory` (poza repozytorium)). Kroki planu mają identyfikatory `memory.01` …; kroki innych planów zapisuje się `<składnik>.<numer>`, kroki rozwiązań przekrojowych — na przykład krok „Instancje szyny” (w `docs/adr/0004-shared-data-and-sync.md`), krok „Warunek wejścia” (w `docs/adr/0012-observability.md`), krok „Pakiet nexus-security / @nexus/security” (w `docs/adr/0013-security-and-gdpr.md`) … (`docs/architecture/overview.md`, rozdział „Oznaczenia kroków planów”).

### 0.1 Porty i procesy składnika

| Jednostka | Rola | HTTP / wewn. (produkcja) | Metryki (produkcja) | HTTP / wewn. (przedsionek ekosystemu) | Metryki (przedsionek ekosystemu) | HTTP / wewn. (przedsionek składnika) | Metryki (przedsionek składnika) |
|---|---|---|---|---|---|---|---|
| `danaco-nexus-memory` | API pamięci, zgód, kontekstu i migawek sesji Agent SDK | 9390 / 9391 | 9391 | 9397 / 9398 | 9398 | 9395 / 9396 | 9396 |
| `danaco-nexus-memory-worker` | indeksowanie, czyszczenie po cofnięciu zgody, eksport, cykl życia, wysyłka `event_outbox` | — | 9393 | — | z puli 9460–9499 | — | z puli 9460–9499 |

Jednostki przedsionka ekosystemu mają przyrostek `-test`, przedsionka składnika `-przedsionek`; każda jednostka ma `OnFailure=danaco-powiadom@%n.service` i limity z rejestru.

### 0.2 Ustalenia wspólne z innymi dokumentami

| Sprawa | Ustalenie |
|---|---|
| Tokeny delegowane | `nexus-agent` wymienia token w `nexus-identity` (`act.sub=nexus-agent-service`); `nexus-identity` przed wydaniem woła `POST /api/memory/v1/internal/grants/authorize`; Memory zapisuje decyzję `delegate` |
| Zapis sesji Agent SDK | zapis bieżący lokalnie w `nexus-agent`; Memory przechowuje migawki po każdej turze, udostępnia je do odtworzenia i cofnięcia rozmowy; bez dzierżawy; sesja to zapis rozmowy biblioteki Claude Agent SDK, jedynej drogi do modeli Claude (`docs/architecture/overview.md`, rozstrzygnięcie „Dostęp do modeli Claude”) |
| `/context` | składa wyłącznie pamięć (`memory_refs`, budżet 12 000); obiekty aplikacji pobierają konektory `nexus-agent` |
| `/grants/check` | także krok „sprawdzenie zgód przed przyjęciem” przyjęcia przebiegu w `nexus-agent` |
| Nazwy narzędzi | `index_documents`, `search_documents`, `knowledge_save`, `knowledge_notes`, `knowledge_read` (bez zmian) |
| Przestrzenie pamięci Workspace | zostają (`spaces`, krok „Przestrzenie pamięci Workspace”); `docs/architecture/workspace.md` dostosowana (`memory_space_id`) |

## 1. Cel i miejsce w ekosystemie


Nexus Memory to jedna pamięć Agenta Nexus dla wszystkich aplikacji i usług Premium. Przechowuje cztery typy pamięci: **projekty**, **dokumenty**, **rozmowy**, **preferencje**. Prowadzi przestrzenie pamięci Nexus Workspace wspólne dla członków przestrzeni. Jest jedynym miejscem, w którym zapisuje się zgody użytkownika na dostęp agenta do danych aplikacji Free, i **punktem decyzji** dla każdego tokenu delegowanego: `nexus-identity` przed wydaniem tokenu `nexus.<app>.read|write` (wymiana RFC 8693, o którą prosi `nexus-agent`, a przy indeksowaniu sama Memory) woła `POST /api/memory/v1/internal/grants/authorize` i wydaje token tylko przy `allow`. Prowadzi dziennik każdego dostępu. Składa kontekst pamięci dla przebiegu agenta (`/context` z elementami pamięci; obiekty aplikacji Free pobierają konektory `nexus-agent`). Przechowuje migawki zapisów sesji Claude Agent SDK: zapis bieżący prowadzi `nexus-agent` lokalnie, migawka `tar.zst` po każdej turze trafia do Memory i służy odtworzeniu zapisu, cofnięciu rozmowy do wcześniejszej tury i eksportowi. Realizuje usuwanie i eksport pamięci.

Memory jest usługą wyłącznie Premium. Aplikacje Free nie wywołują Memory i nie zależą od niej; w Free pamięć nie istnieje (rozdział „Brak pamięci w Free i utrata Premium”).

### 1.1 Rozdzielenie odpowiedzialności: memory, agent-nexus, search

| Sprawa | `memory` (`nexus-memory`) | `agent-nexus` (`nexus-agent`, `docs/architecture/agent-nexus.md`) | `search` (`nexus-search`, `docs/architecture/search.md`) |
|---|---|---|---|
| Rozmowy (wiadomości, przebiegi, SSE) | indeks semantyczny i streszczenie rozmowy jako element pamięci typu `conversation` | **źródło prawdy**: `conversations`, `messages`, `runs`, `run_events`; eksport rozmów w sadze eksportu | nie indeksuje rozmów agenta |
| Sesje Agent SDK (zapis rozmowy biblioteki Claude Agent SDK) | **magazyn migawek**: rejestracja sesji przy pierwszej migawce, migawki `tar.zst` po każdej turze (`turn_end`), przed cofnięciem (`before_restore`) i z migracji (`migration`); udostępnienie treści migawki do odtworzenia, cofnięcie rozmowy, eksport, kasowanie; rozmowy incognito bez migawek | **zapis bieżący** w katalogu danych `nexus-agent`; wywołania Claude Agent SDK, klucz API Anthropic, limity wydatków, katalog konfiguracji SDK konta klienta (`CLAUDE_CONFIG_DIR`); wysyłka migawki po turze (`docs/architecture/agent-nexus.md`, rozdział „Start przebiegu — kolejność wywołań”, krok „po zakończonym przebiegu”), odtworzenie z ostatniej migawki przy braku albo uszkodzeniu pliku lokalnego (krok „zapis bieżący sesji Agent SDK rozmowy”) | — |
| Dopiski w trakcie przebiegu (`dopiski.py`) | — (treść trafia do pamięci dopiero jako część zakończonej rozmowy) | **właściciel** | — |
| Prośby o zaznaczenie (`zaznaczenia.py`) | — | **właściciel** (prośby do człowieka w przebiegu); wynik wycinania — `studio` | — |
| Indeks pełnotekstowy danych aplikacji (poczta, pliki, kontakty, kalendarz, notatki, historia One) | nie buduje | korzysta z API search tokenem delegowanym | **właściciel**, bez AI, także w Free |
| Ekstrakcja tekstu z plików | nie prowadzi własnej; woła `POST /api/search/v1/internal/extract` (`docs/architecture/search.md`, decyzja „jedna ekstrakcja w ekosystemie”) | — | **właściciel** (jedna ekstrakcja w ekosystemie) |
| Indeks semantyczny (wektory) danych aplikacji | **właściciel**, tylko dla aplikacji z aktywną zgodą `mode=indexed` | korzysta przez `/context` i narzędzie `search_documents` | w Premium wywołuje `/api/memory/v1/search` i scala wyniki |
| Zgody agenta na dane aplikacji Free | **właściciel** (jedyny wystawca zgód; punkt decyzji `POST /api/memory/v1/internal/grants/authorize` wołany przez `nexus-identity` przy każdej wymianie tokenu delegowanego) | sprawdza zgody przed przyjęciem przebiegu (`GET /api/memory/v1/internal/grants/check`, `docs/architecture/agent-nexus.md`, rozdział „Start przebiegu — kolejność wywołań”, krok „sprawdzenie zgód przed przyjęciem”), składa prośby o zgodę (`/grant-requests`) | sprawdza zgody (`/grants/check`) przy filtrowaniu wyników dla agenta |
| Token delegowany `nexus.<app>.read\|write` | **decyduje** (`/grants/authorize`: `allow`/`deny`, `grant_id`, `grant_kind`) i zapisuje decyzję `delegate` w dzienniku; do własnego indeksowania prosi o wymianę jako klient `nexus-memory-service` | **uzyskuje** wymianą RFC 8693 w `nexus-identity` (`engine/token_exchange.py`, `act.sub` = `nexus-agent-service`, `docs/architecture/overview.md`, rozdział „Tokeny i zakresy”); `nexus-identity` wydaje token tylko po `allow` | otrzymuje token `nexus.search.read` od agenta |
| Odczyt obiektów aplikacji wskazanych w `context_refs` przy starcie przebiegu | — (`/context` składa wyłącznie pamięć: `memory_refs`, projekty, przestrzenie, wyniki semantyczne) | **konektory** tokenem delegowanym `grant_kind=explicit_ref` (`docs/architecture/agent-nexus.md`, rozdział „Start przebiegu — kolejność wywołań”, krok „kontekst pamięci i obiekty aplikacji”, ≤ 12 000 znaków) | — |
| Odczyt dalszych obiektów aplikacji w trakcie przebiegu | decyzja `/grants/authorize` przy każdej wymianie | **konektory** (`docs/architecture/agent-nexus.md`, rozdział „Kontrakt osadzenia”, krok „Konektory danych aplikacji Free”) | — |
| Dziennik dostępu | **właściciel**: zapis decyzji `delegate` (z `/grants/authorize`), odczytów w `/context`, przyjmowanie raportów użycia | raportuje każde użycie tokenu delegowanego (`docs/architecture/agent-nexus.md`, rozdział „Start przebiegu — kolejność wywołań”, krok „po zakończonym przebiegu”) | raportuje każde zapytanie agenta i odczyt tekstu |
| Narzędzia agenta `index_documents`, `search_documents`, `knowledge_save`, `knowledge_notes`, `knowledge_read` (nazwy bez zmian — stabilny prefiks pamięci podręcznej promptu) | **kod**: pakiet `nexus_memory_agent_tools` w repozytorium `nexus-memory` (cienki klient API) | **rejestr i wykonanie**: ładuje pakiet przez punkt wejścia `nexus_agent.tools` (`docs/architecture/agent-nexus.md`, decyzje „Narzędzia mają właściciela kodu (składnik) i jedno miejsce wykonania (`nexus-agent`)” oraz „Punkty wejścia pakietów: `nexus_agent.tools`, `nexus_agent.modes`, `nexus_agent.routers`”) | — |
| Pobieranie stron WWW do zapisu w pamięci | przyjmuje gotową treść | pobiera narzędziem `knowledge_save` przez proxy sieci `nexus-agent` z kontrolą adresu `network_proxy` (`docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe”) | `web_search` (wyszukiwanie); stron nie pobiera |
| Przestrzenie pamięci Workspace | **właściciel** (`spaces`, `space_members` jako odwzorowanie członkostwa) | przekazuje `workspace_id` w przebiegu | — |
| Członkostwo i role w przestrzeni | — (projekcja ze zdarzeń) | — | — (właściciel: `nexus-workspace`, `docs/architecture/workspace.md`) |

### 1.2 Rola w ekosystemie

Nexus Memory to „jedna pamięć” Agenta Nexus ze zlecenia: projekty, dokumenty, rozmowy i preferencje użytkownika dostępne w każdej usłudze Premium i w każdym punkcie rozszerzenia aplikacji Free. Memory jest jedynym miejscem zgód użytkownika na dostęp agenta do danych aplikacji Free i punktem decyzji dla każdego tokenu delegowanego (`nexus-identity` wydaje token dopiero po `allow`), prowadzi dziennik dostępu widoczny dla użytkownika, składa kontekst pamięci dla przebiegu, przechowuje migawki sesji Claude Agent SDK, przestrzenie pamięci Nexus Workspace oraz realizuje usuwanie, eksport i cykl życia danych po utracie Premium. Jest jedynym klientem Qdrant w ekosystemie.

### 1.3 Zakres funkcji: Free i Premium

| Funkcja | Free | Premium |
|---|---|---|
| Pamięć (projekty, dokumenty, rozmowy, preferencje agenta) | nie istnieje: brak najemcy, kolekcji i przetwarzania; aplikacje Free nie wywołują Memory | pełna, kolekcja Qdrant na konto i na przestrzeń Workspace |
| Zgody agenta na dane aplikacji Free i dziennik dostępu | nie dotyczy (brak agenta) | katalog zgód (Mail, Cloud, Calendar z notatkami, Contacts, Photos, Chat, One, Search, Workspace; Password i Wallet poza katalogiem), tryby `on_demand` i `indexed`, cofnięcie ze skutkiem ≤ 60 s, dziennik 12 miesięcy |
| Wyszukiwanie semantyczne | brak (Nexus Search działa pełnotekstowo bez AI) | `/api/memory/v1/search`, scalane przez `nexus-search` w Premium |
| Stan po utracie Premium | — | `retained` przez 90 dni: odczyt, eksport i usuwanie działają; powiadomienia w dniach 0, 60, 76, 89; usunięcie w dniu 90 |

### 1.4 Integracje z Nexus Home i innymi aplikacjami

| Składnik | Interfejs | Cel |
|---|---|---|
| `home` (Nexus Home) | moduł „Pamięć” w powłoce (`app.manifest.json`), strona „Zgody i dziennik dostępu” w ustawieniach konta, powiadomienia o zgodach i terminach (opracowanie „Powiadomienia w ekosystemie Nexus”, `docs/adr/0007-notifications.md`) | interfejs pamięci i zgód |
| `tozsamosc` | wymiana tokenu RFC 8693 z wywołaniem `POST /api/memory/v1/internal/grants/authorize`; usunięcie konta (`identity.account.deleted` — `receipts/memory`) i eksport (`identity.account.export_requested` — `PUT /api/identity/v1/internal/exports/{id}/parts/memory`) | decyzja o tokenach delegowanych, usuwanie, eksport konta |
| `agent-nexus` | `GET /api/memory/v1/internal/grants/check` (krok „sprawdzenie zgód przed przyjęciem”), `GET /api/memory/v1/context` (krok „kontekst pamięci i obiekty aplikacji”, parametry w adresie — rozstrzygnięcie „Granica Agent / Memory”), migawki `POST /api/memory/v1/internal/agent-sessions/{id}/snapshots`, raporty `POST /api/memory/v1/internal/access-log`, pakiet `nexus_memory_agent_tools` (5 narzędzi o nazwach bez zmian) | kontekst, zgody, sesje Agent SDK |
| `workspace` | `POST /api/memory/v1/internal/spaces`, zdarzenia `workspace.workspace.*`, `workspace.member.*` | pamięć wspólna przestrzeni |
| `search` | strumień `search.document.*`, `GET /api/search/v1/documents/{id}/text`, `POST /api/search/v1/internal/extract`; Search wywołuje `/api/memory/v1/search` w Premium i `/grants/check` | indeksowanie semantyczne danych aplikacji przy zgodzie `indexed` |
| aplikacje Free z katalogu zgód | przyjmują tokeny delegowane z `grant_id` i sprawdzają listę cofnięć (`nexus-security`) | egzekwowanie zgód po stronie aplikacji |
| `platnosci` | `billing.entitlements.changed` | stan `retained` i powrót |
| `cloud` | odczyt plików dokumentów, zapis eksportu samodzielnego `Nexus/Memory/Eksport/`, `cloud.file.deleted` | pliki |

### 1.5 Co przejmuje z obecnych projektów

| Źródło (Nexus AI) | Miejsce docelowe | Rodzaj |
|---|---|---|
| `knowledge.py` (fastembed, Qdrant `nexus_documents`), `tools/knowledge.py`, `tools/research.py` (`knowledge_*`) | `nexus_memory/vectors/`, pakiet `nexus_memory_agent_tools` (nazwy narzędzi bez zmian) | przenieść ze zmianą: kolekcja na najemcę |
| `research/store.py`, `models/research.py`, `api/modules/research.py` (kolekcje, źródła, notatki, szukaj) | `memory.items`, `memory.sources`, `/api/memory/v1/projects`, `/items`, `/search` | przenieść |
| `frontend/src/modules/wiedza` | moduł „Pamięć” (`nexus-memory/web`) | przenieść i rozbudować |
| `preferencje.ts` (`glos`, motyw, ruch, wysyłka) | `nexus-home` (ustawienia konta i ustawienia aplikacji `ai`); do Memory nic | poza memory |
| zapisy sesji Claude Code CLI Nexusa 1.0 `dane/claude-profil/...` | zapis bieżący przechodzi do katalogu sesji Agent SDK w `nexus-agent`; migawka `migration` w `agent_session_store` | migracja (opracowanie „Start bez migracji danych z Nexusa 1.0”, `docs/adr/0010-start-without-data-migration.md`) |
| — | zgody, dziennik dostępu, przestrzenie, migawki, cykl życia | zbudować od nowa |

### 1.6 Stan wyjściowy i źródła ustaleń

Źródła odczytane (Nexus AI, `main` `1166b63a`, tylko odczyt): `backend/nexus/knowledge.py`; `backend/nexus/tools/knowledge.py`; `backend/nexus/tools/research.py` (`knowledge_save`, `knowledge_notes`, `knowledge_read`); `backend/nexus/research/store.py`; `backend/nexus/models/research.py`; `backend/nexus/api/modules/research.py`; `backend/nexus/api/modules/konto.py`; `backend/nexus/models/ustawienia.py`; `backend/nexus/incognito.py`; `backend/nexus/zaznaczenia.py`; `backend/nexus/dopiski.py`; `backend/nexus/agent/runner.py` (wiersze 300–410: katalogi profilu CLI, `przenies_sesje`, `usun_zapis_sesji`, `cli_environment`); `backend/nexus/agent/sesje_kodu.py`; `backend/nexus/worker.py` (sprzątanie sesji po kredytach); `backend/nexus/usuwanie_konta.py`; `backend/nexus/config.py`; `backend/nexus/db.py` (`Conversation`); `backend/nexus/kontrole/kopia.py`; `frontend/src/preferencje.ts`; `frontend/src/modules/wiedza/index.tsx`; `deploy/systemd/szablony/qdrant.szablon`; `pyproject.toml`

#### Stan wyjściowy ustalony z kodu

| Fakt | Źródło |
|---|---|
| Jedna wspólna kolekcja Qdrant `nexus_documents` dla całej instalacji, Qdrant na `127.0.0.1:<port>`, opcjonalny klucz API z pliku | `config.py` wiersze 122–147 |
| Osadzenia lokalne: fastembed (ONNX), model `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, odległość kosinusowa, fragmenty 1200 znaków z zakładką 200 | `config.py:147`, `knowledge.py` |
| Rozdzielenie kont w indeksie wyłącznie polem `owner_id` w ładunku punktu; indeks ładunku tylko na `file_id` (na `owner_id` brak) | `knowledge.py:95`, `knowledge.py:107–110` |
| Baza wiedzy w PostgreSQL: `research_collections` (`owner_id`), `research_sources`, `research_notes`; identyfikator źródła/notatki pełni w Qdrant rolę `file_id` | `models/research.py` |
| API wiedzy pod `/api/research` (kolekcje, źródła, notatki, `szukaj`, `badania`, `rozmowa`, `podglad`); wyszukiwanie z podwójną granicą: lista wpisów konta z PostgreSQL i filtr `owner_id` w Qdrant | `api/modules/research.py:29`, `:514–560` |
| Narzędzia agenta: `index_documents`, `search_documents`, `knowledge_save`, `knowledge_notes`, `knowledge_read` | `tools/knowledge.py`, `tools/research.py` |
| Moduł interfejsu „Baza wiedzy” korzysta z `modules/research/api.ts` (kolekcje, źródła, notatki, wyszukiwanie) | `frontend/src/modules/wiedza/index.tsx` |
| Preferencje konta: dokument JSON `ustawienia_konta.dane` z białą listą pól `motyw`, `ograniczony_ruch`, `wysylka`, `modul_startowy`, `glos`; trasy `GET/PUT /api/konto/preferencje`; kopia w `localStorage` | `api/modules/konto.py:42–224`, `frontend/src/preferencje.ts` |
| Sesje Claude Code CLI: `dane/claude-profil/konta/k<hex konta>/projects/k<hex konta>/<session_id>.jsonl` + katalog `<session_id>/` (podagenci, duże wyniki narzędzi); przenoszenie ze starego układu, kasowanie | `runner.py:300–365`, `config.py:46` |
| Migawek sesji CLI w kodzie **nie ma** (jedyne „snapshot” to `--system-prompt-snapshot off` i składnik kopii `qdrant.snapshot`) | `runner.py:970–1006`, `kontrole/kopia.py:32` |
| Eksport konta obejmuje tylko profil, preferencje i spis rozmów (bez incognito, bez treści, bez bazy wiedzy) | `api/modules/konto.py:270–300` |
| Rozmowa incognito: odmowa zapisu do wiedzy (`index_documents`, `knowledge_save`, `knowledge_notes action=add`), kasowanie zapisu sesji CLI i fragmentów w Qdrant | `incognito.py` |
| Sesja CLI rozmowy zatrzymanej z braku kredytów kasowana po `sesja_po_kredytach_h` = 24 h | `worker.py:160–195`, `config.py:78` |
| Usunięcie konta kasuje fragmenty z bazy wiedzy (`KnowledgeBase.usun_konto`) | `usuwanie_konta.py:183–190` |
| `zaznaczenia.py`: prośba agenta o zaznaczenie obiektu myszką i odpowiedź (pliki JSON w `<data_dir>/zaznaczenia`, czas 600 s) — stan krótkotrwały przebiegu | `zaznaczenia.py` |
| `dopiski.py`: wiadomości dopisane w trakcie pracy agenta, stan w `Message.meta["w_locie"]`, przenoszenie nieodebranych do nowego zadania — stan przebiegu | `dopiski.py` |
| Mechanizm kopii aplikacji usunięty decyzją właściciela | `kontrole/kopia.py:3–6` |

---

## 2. Repozytorium i moduły


Repozytorium `nexus-memory` (Python 3.12, FastAPI, SQLAlchemy 2 async, Alembic, `qdrant-client` ≥ 1.19, `fastembed` ≥ 0.8 — te same zależności co dziś w `pyproject.toml` Nexus AI; pakiety `nexus-security` (`isolation`, `audit`, `privacy`, `retention`) i `nexus-api-contracts` (problem+json, tokeny, koperta zdarzeń) z `nexus-platform`; interfejs React + TypeScript na pakietach `@nexus/design-*`).

```
nexus-memory/
├── pyproject.toml
├── migrations/                       # migracje schematu memory
├── apps/api/src/nexus_memory/
│   ├── app.py                     # FastAPI, montaż /api/memory/v1, /api/memory/v1/internal, /health/live, /health/ready, /metrics (port wewnętrzny)
│   ├── config.py                  # DANACO_NEXUS_2_MEMORY_*: PG, Qdrant, Valkey, model osadzeń, okresy przechowania
│   ├── bff/                       # logowanie nexus-memory-web, sesja w Valkey, ciasteczko __Host-nexus_memory_session, shell/*
│   ├── auth.py                    # weryfikacja tokenu ES256 przez JWKS nexus-identity, zakresy, plan, act, run_id
│   ├── tenancy.py                 # najemca (user/space) wyłącznie z tokenu i członkostwa; nexus_security.isolation: SET LOCAL app.sub, app.space_ids
│   ├── db/models.py               # tabele schematu memory
│   ├── api/
│   │   ├── items.py               # elementy pamięci (dokumenty, rozmowy), projekty
│   │   ├── spaces.py              # przestrzenie pamięci Workspace
│   │   ├── search.py              # wyszukiwanie semantyczne
│   │   ├── context.py             # kontekst pamięci dla przebiegu agenta
│   │   ├── preferences.py
│   │   ├── grants.py              # zgody, katalog zakresów, prośby o zgodę, /grants/check dla nexus-search
│   │   ├── authorize.py           # punkt decyzji o tokenie delegowanym (POST /api/memory/v1/internal/grants/authorize, wołany przez nexus-identity)
│   │   ├── access_log.py
│   │   ├── agent_sessions.py        # migawki sesji Agent SDK: przyjęcie, lista, pobranie treści, kasowanie, lista dla użytkownika
│   │   ├── exports.py
│   │   ├── deletions.py
│   │   └── status.py              # stan najemcy, plan, terminy przechowania
│   ├── vectors/
│   │   ├── chunking.py            # z knowledge.py: chunk_pages, TextChunk
│   │   ├── embedding.py           # fastembed, blokada modelu, pamięć podręczna modelu
│   │   └── collections.py         # kolekcje per najemca, aliasy, indeksy ładunku, usuwanie filtrem
│   ├── ingest/
│   │   ├── consumer.py            # grupa konsumentów Valkey Streams (szyna zdarzeń; opracowanie „Wspólne dane i synchronizacja”, `docs/adr/0004-shared-data-and-sync.md`)
│   │   ├── sources.py             # pobieranie tekstu obiektów aplikacji tokenem delegowanym (/documents/{id}/text w nexus-search)
│   │   ├── extract_client.py      # klient POST /api/search/v1/internal/extract (pliki przesłane wprost do pamięci)
│   │   └── backfill.py            # indeksowanie wsteczne po udzieleniu zgody
│   ├── context/builder.py         # składanie kontekstu: pamięć, obiekty z context_refs, budżet, kolejność, cytowania
│   ├── context/refs.py            # rozpoznanie memory_refs (nexus:memory:item|project:<id>) i blokad incognito
│   ├── identity_client.py         # wymiana RFC 8693 w nexus-identity jako klient nexus-memory-service (tylko indeksowanie mode=indexed)
│   ├── agent_session_store/                 # magazyn migawek sesji Agent SDK (tar.zst), sumy SHA-256, przycinanie
│   ├── revocation.py              # lista cofniętych zgód w Valkey (memory:revoked_grant:<grant_id>)
│   ├── lifecycle/                 # utrata Premium, powiadomienia w dniach 0, 60, 76, 89, czyszczenie w dniu 90, powrót
│   ├── exporter/                  # część eksportu konta (konsument identity.account.export_requested, PUT do nexus-identity) i eksport samodzielny ZIP
│   ├── events.py                  # emisja memory.* przez event_outbox; konsument identity.account.deleted (usunięcie, potwierdzenie receipts/memory)
│   ├── worker.py                  # proces roboczy: indeksowanie, czyszczenie, eksport, cykl życia, przekazywanie audit_log
│   └── metrics.py                 # nexus_memory_*
├── packages/agent-tools/                   # pakiet nexus_memory_agent_tools: 5 narzędzi agenta, punkt wejścia nexus_agent.tools
│   └── src/nexus_memory_agent_tools/{index_documents,search_documents,knowledge_save,knowledge_notes,knowledge_read,client}.py
├── apps/web/                           # moduł „Pamięć” (paczka frontendu do powłoki Nexus Home)
│   └── src/{projekty,dokumenty,rozmowy,przestrzenie,preferencje,zgody,dziennik}/
├── tests/
│   ├── unit/
│   ├── isolation/                 # testy izolacji między użytkownikami i przestrzeniami
│   ├── grants/                    # testy cofnięcia zgody i wydawania tokenów delegowanych
│   ├── agent_sessions/              # migawki, deduplikacja, odtworzenie, limit, brak migawek dla incognito
│   ├── privacy/                   # usunięcie konta z potwierdzeniem, część eksportu
│   └── e2e/                       # z nexus-agent, nexus-identity i aplikacją Free na przedsionku
└── deploy/
    ├── memory
    └── memory-worker
```

Artefakty wersjonowane: koło Pythona `nexus_memory-<wersja>.whl` (usługa), koło `nexus_memory_agent_tools-<wersja>.whl` (pakiet narzędzi przypinany przez `nexus-agent` i `nexus-home`), paczka frontendu `nexus-memory-web-<wersja>.tar.zst`, dwie jednostki systemd, migracje Alembic. Qdrant, PostgreSQL i Valkey dostarcza `nexus-platform` (dziś `qdrant.szablon` z kluczem API w `qdrant.env`).

## 3. Interfejsy


### 3.1 Uwierzytelnianie, zakresy i kody odpowiedzi

| Rodzaj wywołującego | Token | Wymagane |
|---|---|---|
| Użytkownik w przeglądarce (moduł Pamięć z widokiem „Zgody i dziennik dostępu”) | sesja BFF klienta poufnego `nexus-memory-web` (ciasteczko `__Host-nexus_memory_session`, `X-Nexus-Request` i kontrola `Origin` — `docs/architecture/overview.md`, rozdział „Granice zaufania i zasady”); BFF dołącza po stronie serwera token `aud=nexus-memory` z sesji | zakres `nexus.memory`, `nexus_plan=premium`, `nexus_active=true`; wyjątki dla stanu przechowania w tabeli 3.2 |
| Agent Nexus w przebiegu (narzędzia, `/context`, prośby o zgodę) | token użytkownika z `run_id` (`docs/architecture/agent-nexus.md`, rozdziały „Start przebiegu — kolejność wywołań”, krok „kontekst pamięci i obiekty aplikacji”, i „Zasady wspólne”: token przekazany dalej albo wymieniony RFC 8693 z zachowaniem `sub`): `sub` = użytkownik, `act.sub` = `nexus-agent-service`, `aud=nexus-memory`, oświadczenia `run_id`, `incognito` (bool) | zakres `nexus.memory`; trasy oznaczone „bez agenta” odrzucają token z `act` |
| Usługa (`nexus-agent`, `nexus-search`, `nexus-workspace`, `nexus-home`; `nexus-identity` dla `/grants/authorize`) | token klienta poufnego (client credentials) | zakres `nexus.memory.internal`; wyłącznie trasy `/api/memory/v1/internal`; każda trasa ma wykaz dozwolonych klientów `x-nexus-clients` (klient spoza wykazu — 403 `brak-uprawnien`) |
| `nexus-identity` (wymiana tokenu, procedura usunięcia konta) | token klienta `nexus-identity-service` (client credentials), `aud=nexus-memory` | zakres `nexus.memory.internal`; w wykazie klientów `/grants/authorize`; usunięcie danych przychodzi zdarzeniem `identity.account.deleted`, nie trasą |

Trasy powłoki w BFF (załącznik „Rejestr aplikacji” w `docs/architecture/overview.md`, `docs/adr/0008-design-system-and-navigation.md`, rozdział „Powłoka Nexus Home — kontrakt”): `GET /api/memory/v1/shell/context`, `PATCH /api/memory/v1/shell/preferences`, `GET /api/memory/v1/shell/suggest` (podpowiedzi Nexus Search przez `GET /api/search/v1/internal/accounts/{sub}/suggest`), `GET /api/memory/v1/shell/avatar`, `POST /api/memory/v1/auth/logout`; pomocniki `nexus-api-contracts`; klient `nexus-memory-service` z zakresami `nexus.home.internal` i `nexus.search.internal`; zależność od kroków „Kontekst powłoki i API wewnętrzne powłoki” (plan wykonawczy `home` (poza repozytorium)) i „@nexus/design-shell” (plan wykonawczy `design` (poza repozytorium)). Ustawienia konta Nexus Home („Dane i prywatność”) prowadzą odnośnikiem do widoku `{memory}/zgody`.

Kody odpowiedzi (katalog z `docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”; izolacja według `docs/adr/0013-security-and-gdpr.md`, rozdział „Zasady”):

| Sytuacja | Kod | Treść |
|---|---|---|
| brak Premium | 402 | `wymagany-premium` (`service=memory`, `reason`, `upgrade_url`) |
| obiekt innego najemcy albo nieistniejący, przestrzeń bez członkostwa | 404 | `nie-znaleziono` (`nexus_security.isolation.owned_resource`) |
| brak zgody na zakres aplikacji | 403 | `wymagana-zgoda` z `scopes`, `consent`, `consent_url`; `denied_refs` tylko gdy żądanie zawierało odwołania |
| zgoda cofnięta po wydaniu tokenu (zwracane przez aplikację Free po sprawdzeniu listy cofnięć) | 403 | `wymagana-zgoda` z `scopes` |
| zgoda stała na zakres poza katalogiem (`nexus.password.agent_shares`, `nexus.wallet.read`) albo tryb niedostępny (`mode=indexed` dla Chat) | 422 | `walidacja` (`errors[].code` = `grant_not_available`) |
| zapis z tokenu przebiegu incognito | 422 | `walidacja` (`errors[].code` = `incognito_write_refused`) |

Jedna postać 403 obowiązuje w `nexus-memory` (`/context` w `denied_refs`), `nexus-agent` (odmowa wymiany tokenu w konektorach, krok „sprawdzenie zgód przed przyjęciem”) i aplikacjach Free; zakres `nexus.<app>.read` albo `nexus.<app>.write` niesie aplikację i rodzaj dostępu. Typy błędów pochodzą z `nexus-platform/contracts/problemy.json` (krok „`nexus-platform/contracts/`” w plan wykonawczy `platform` (poza repozytorium)).

### 3.2 Trasy `/api/memory/v1`

Kolumna „Plan”: P — wymaga Premium; R — działa też w stanie przechowania po utracie Premium (rozdział „Brak pamięci w Free i utrata Premium”).

| Metoda | Ścieżka | Zakres | Plan | Opis |
|---|---|---|---|---|
| GET | `/status` | `nexus.memory` | P, R | stan najemcy (`active`/`retained`/`purged`), liczniki, zajętość, termin usunięcia danych |
| GET | `/projects` | `nexus.memory` | P, R | projekty pamięci (dawne kolekcje bazy wiedzy); filtr `space_id` |
| POST | `/projects` | `nexus.memory` | P | nowy projekt (`name`, `description`, `space_id` opcjonalnie — wymaga roli zapisu w przestrzeni) |
| PATCH | `/projects/{project_id}` | `nexus.memory` | P | zmiana nazwy, opisu |
| DELETE | `/projects/{project_id}` | `nexus.memory` | P, R | usunięcie projektu z elementami (wpis `memory.project_deleted` w `audit_log`) |
| GET | `/spaces` | `nexus.memory` | P, R | przestrzenie pamięci, w których konto jest członkiem: `space_id`, `workspace_id`, `kind`, `role`, liczniki |
| GET | `/spaces/{space_id}` | `nexus.memory` | P, R | przestrzeń pamięci: `workspace_id`, `org_id`, `kind`, `state`, rola konta (`read`/`write`), liczba projektów i elementów; brak członkostwa — 404 |
| GET | `/items` | `nexus.memory` | P, R | lista elementów; filtry `kind`, `project_id`, `space_id`, `app`, `updated_after`, kursor |
| POST | `/items` | `nexus.memory` | P | zapis: `kind=document` (tekst, adres z gotową treścią, plik z Cloud przez `cloud_path`), opcjonalnie `space_id`; `kind=conversation` tylko z tokenem usługi `nexus-agent` |
| GET | `/items/{item_id}` | `nexus.memory` | P, R | element z treścią (stronicowanie `offset`, `max_chars` jak w `knowledge_read`) |
| PATCH | `/items/{item_id}` | `nexus.memory` | P | zmiana tytułu, treści, projektu; ponowne indeksowanie |
| DELETE | `/items/{item_id}` | `nexus.memory` | P, R | usunięcie elementu i jego punktów w Qdrant (`memory.item_deleted` w `audit_log`) |
| POST | `/items/{item_id}/reindex` | `nexus.memory` | P | ponowne indeksowanie (202) |
| POST | `/search` | `nexus.memory` | P | wyszukiwanie semantyczne: `query`, `kinds[]`, `apps[]`, `project_id`, `space_id`, `limit` ≤ 30, `scope` (`personal`/`spaces`/`all`); wyniki danych aplikacji tylko z aktywną zgodą `mode=indexed` |
| POST | `/context` | `nexus.memory` (token agenta z `run_id`) | P | kontekst pamięci dla przebiegu (`docs/architecture/agent-nexus.md`, rozdział „Start przebiegu — kolejność wywołań”, krok „kontekst pamięci i obiekty aplikacji”): `run_id`, `conversation_id`, `source_app`, `workspace_id?`, `memory_refs[]` (elementy `context_refs` z `app="memory"`: `nexus:memory:item:<id>`, `nexus:memory:project:<id>`), `query`, `budget_chars` (domyślnie 12 000), `incognito`; obiektów aplikacji Free nie czyta (pobierają je konektory `nexus-agent`); zwraca bloki z cytowaniami i `denied_refs` (elementy spoza najemcy — `not_found`) |
| GET | `/preferences` | `nexus.memory` | P, R | wszystkie preferencje w przestrzeniach nazw |
| GET | `/preferences/{namespace}` | `nexus.memory` | P, R | preferencje jednej przestrzeni nazw (na przykład `ai` — preferencje zapisane przez agenta w Nexus AI, `ai/response_language`, `docs/architecture/ai.md`, rozdział „Użycie API Nexus Memory”; ustawienia głosu i rozmowy głosowej są w Nexus Home; decyzja „Ustawienia głosu i rozmowy głosowej jako ustawienie aplikacji ai”) |
| PUT | `/preferences/{namespace}` | `nexus.memory` | P | zapis zbiorczy kluczy przestrzeni (`{key: value}`), `source=user` |
| PUT | `/preferences/{namespace}/{key}` | `nexus.memory` | P | zapis jednej preferencji (`value`, `source=user\|agent`) |
| DELETE | `/preferences/{namespace}/{key}` | `nexus.memory` | P, R | usunięcie preferencji |
| GET | `/grants/catalog` | `nexus.memory` | P | katalog aplikacji, zakresów `nexus.<app>.read/write`, dozwolonych trybów, filtrów i opisów dla użytkownika |
| GET | `/grants` | `nexus.memory` | P, R | zgody użytkownika z historią stanów |
| POST | `/grants` | `nexus.memory` (bez agenta, logowanie ≤ 15 min dla `.write`) | P | udzielenie zgody: `scope` (`nexus.<app>.read\|write`), `mode` (`on_demand`/`indexed`), `filter`, `expires_at`; zakres spoza katalogu — 422 `walidacja` (`grant_not_available`) |
| PATCH | `/grants/{grant_id}` | `nexus.memory` (bez agenta) | P | zawężenie filtra, zmiana terminu, zmiana trybu |
| DELETE | `/grants/{grant_id}` | `nexus.memory` (bez agenta) | P, R | **cofnięcie zgody** (rozdział „Cofanie zgód”) |
| POST | `/grant-requests` | `nexus.memory` (token agenta) | P | prośba agenta o zgodę (`scopes[]`, `reason`, `run_id`; stan `requested`), pokazywana użytkownikowi jako karta w rozmowie i w Nexus Home |
| POST | `/grant-requests/{grant_id}/approve` | `nexus.memory` (bez agenta) | P | zatwierdzenie prośby — zgoda `active` |
| POST | `/grant-requests/{grant_id}/reject` | `nexus.memory` (bez agenta) | P | odrzucenie prośby |
| GET | `/access-log` | `nexus.memory` | P, R | dziennik dostępu: filtry `app`, `run_id`, `operation`, `result`, `from`, `to`, kursor |
| GET | `/access-log.csv` | `nexus.memory` | P, R | dziennik w CSV |
| GET | `/agent-sessions` | `nexus.memory` | P, R | lista sesji Agent SDK (metadane: rozmowa, liczba migawek, rozmiar, ostatnia tura); rozmowy incognito nie mają migawek |
| GET | `/agent-sessions/{sdk_session_id}/snapshots` | `nexus.memory` | P, R | migawki sesji (czas, powód, rozmiar); cofnięcie rozmowy do migawki zleca użytkownik w rozmowie przez API agenta (`POST /api/agent/v1/conversations/{id}/restore`, zgłoszenie „migawki sesji po przebiegu”) |
| POST | `/exports` | `nexus.memory` (bez agenta, logowanie ≤ 15 min) | P, R | eksport samodzielny całej pamięci (202), limit 1 na 24 h; wynik w Cloud albo jako link pobrania |
| GET | `/exports/{export_id}` | `nexus.memory` | P, R | stan eksportu, link (ważny 7 dni) |
| GET | `/exports/{export_id}/download` | `nexus.memory` | P, R | pobranie paczki ZIP (strumień) |
| POST | `/deletions` | `nexus.memory` (bez agenta) | P, R | usunięcie zbiorcze: `scope` = `all`/`app`/`project`/`kind`/`before`; 202 |
| GET | `/deletions/{deletion_id}` | `nexus.memory` | P, R | stan usuwania z liczbą usuniętych elementów i punktów |

Zmiany tras przy scaleniu (kontrakt `agent-nexus`): trasa `POST /delegations` nie istnieje — tokeny delegowane wydaje `nexus-identity` na żądanie `nexus-agent` po decyzji `POST /api/memory/v1/internal/grants/authorize`; zapis bieżący sesji Agent SDK prowadzi `nexus-agent`, Memory przechowuje wyłącznie migawki (bez rejestracji z dzierżawą, wypożyczenia i zwrotu); `GET /api/memory/v1/internal/users/{user_id}/preferences/{namespace}` nie istnieje (głos domyślny `nexus-audio` czyta z ustawień aplikacji `ai` w Nexus Home — decyzja „Ustawienia głosu i rozmowy głosowej jako ustawienie aplikacji ai”).

Trasy wewnętrzne `/api/memory/v1/internal` (zakres `nexus.memory.internal`, wykaz klientów `x-nexus-clients` na każdej trasie, port wewnętrzny):

| Metoda | Ścieżka | Wywołujący | Opis |
|---|---|---|---|
| GET | `/resources/{resource_type}/{resource_id}/access?user_id=` | `nexus-workspace` | kontrakt `docs/architecture/workspace.md`, rozdział „Trasa sprawdzenia dostępu do zasobu — zależność blokująca”: `resource_type` ∈ `project`, `item`; 200 `{title, owner_user_id}`, gdy konto jest właścicielem albo członkiem przestrzeni pamięci elementu; inaczej 404 |
| GET | `/grants/check` | `nexus-agent` (krok „sprawdzenie zgód przed przyjęciem” przyjęcia przebiegu, `docs/architecture/agent-nexus.md`, rozdział „Start przebiegu — kolejność wywołań”), `nexus-search` (filtr wyników dla agenta) | `user_id`, `scopes[]`, `refs[]` — `{missing_scopes[], grant_ids{scope: id}}`; odpowiedź do pamięci podręcznej 60 s, unieważnianej zdarzeniami `memory.grant.*` |
| POST | `/grants/authorize` | `nexus-identity` (przed każdą wymianą tokenu delegowanego, `docs/architecture/agent-nexus.md`, rozdział „Zasady wspólne”) | `user_id`, `client_id` wymiany (`nexus-agent-service` albo `nexus-memory-service`), `run_id`, `audience`, `scope` (`nexus.<app>.read\|write`), `refs[]` — `{decision: "allow"\|"deny", reason, grant_id, grant_kind: "standing"\|"explicit_ref", refs_allowed[], denied_refs[]}`; wpis `delegate` w `access_log` dla każdej decyzji; aplikacja poza katalogiem zgód stałych (Password, Wallet) — `allow` wyłącznie jako `explicit_ref` dla obiektu wskazanego w punkcie rozszerzenia (Password — udział `agent-shares`, Wallet — okres transakcji albo faktura), w pozostałych przypadkach `deny` z `reason=grant_not_available`; konto bez Premium albo w stanie `retained` — `deny` z `reason=premium_ended`; p95 < 50 ms |
| POST | `/access-log` | `nexus-agent` (po każdej turze, `docs/architecture/agent-nexus.md`, rozdział „Start przebiegu — kolejność wywołań”, krok „po zakończonym przebiegu”), `nexus-search` | raport użycia tokenu delegowanego (paczka do 500 wpisów; `service`, `operation`, `app`, `object_refs`, `run_id`, `grant_id`, `result`) |
| POST | `/agent-sessions/{sdk_session_id}/snapshots` | `nexus-agent` (`docs/architecture/agent-nexus.md`, rozdział „Start przebiegu — kolejność wywołań”, krok „po zakończonym przebiegu”, po każdej turze rozmowy nieincognito; parametry `user_id`, `conversation_id`, `run_id`, `reason` = `turn_end` albo `before_restore`) | treść `tar.zst` (`<id>.jsonl` + katalog `<id>/`), nagłówek `X-Content-SHA256`; pierwsza migawka rejestruje sesję w `agent_sessions`; ta sama suma co ostatnia migawka — 200 bez nowej migawki; niezgodna suma — 422 `walidacja` (`code` = `checksum_mismatch`); limit 5 GB — 413 `za-duze`; sesja innego konta — 404; `201 {snapshot_id, sha256}`; zdarzenie `memory.agent_session.snapshotted` |
| GET | `/agent-sessions/{sdk_session_id}/snapshots` | `nexus-agent` | lista migawek (`snapshot_id`, czas, `reason`, rozmiar) |
| GET | `/agent-sessions/{sdk_session_id}/snapshots/{snapshot_id}/content` | `nexus-agent` (krok „zapis bieżący sesji Agent SDK rozmowy”: brak albo uszkodzenie zapisu lokalnego; cofnięcie rozmowy `POST /api/agent/v1/conversations/{id}/restore`) | strumień `tar.zst` z nagłówkiem `X-Content-SHA256`; sesja innego konta — 404; parametr `purpose=restore` dopisuje wpis `agent_session.snapshot_restored` w `audit_log` |
| DELETE | `/agent-sessions/{sdk_session_id}` | `nexus-agent` | skasowanie migawek sesji: usunięcie rozmowy, brak kredytów po 24 h; 204; zdarzenie `memory.agent_session.deleted` |
| POST | `/spaces` | `nexus-workspace` | założenie przestrzeni pamięci dla przestrzeni `team` albo `project` (`workspace_id`, `kind`, `org_id`, `owner_user_id`); idempotentne po `workspace_id`; zwraca `memory_space_id` |
| PUT | `/spaces/{space_id}/members/{user_id}` | `nexus-workspace` | synchronizacja członka (`role`) przy uzgadnianiu dobowym; zwykła ścieżka to zdarzenia `workspace.member.*` |

Usunięcie danych konta nie ma trasy: Memory jest konsumentem `identity.account.deleted` (grupa `memory.events`) i potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/memory` z `{"deletion_id","result":"deleted"}` (rozdział „Usuwanie i eksport”).

Kontrola stanu i metryki (poza prefiksem API):

| Metoda | Ścieżka | Wywołujący | Opis |
|---|---|---|---|
| GET | `/health/live` (port HTTP) | `nexus-platform` | proces żyje, bez zależności, < 50 ms; z zewnątrz Caddy odpowiada `404` |
| GET | `/health/ready` (port HTTP) | `nexus-platform` | wynik lekkich kontroli zależności z pamięci podręcznej ≤ 30 s: `postgres`, `qdrant`, `valkey`, `embedding_model`, `agent_session_store`, `identity_token_exchange`; 200 albo 503 z listą nazw nieudanych kontroli |
| GET | `/metrics` (port wewnętrzny) | Prometheus | metryki z rozdziału „Obserwowalność” |

### 3.3 Zdarzenia

Koperta według `docs/architecture/overview.md`, rozdział „Zdarzenia”: `id` (UUID), `type`, `data_version`, `source` (`nexus-memory/api` albo `nexus-memory/worker` — rozstrzygnięcie wiążące „Koperta zdarzeń”), `subject` (`sub` konta albo `null`), `time` (RFC 3339 UTC), `request_id`, `data`; `org_id`, `run_id` i `traceparent` (W3C, `docs/adr/0012-observability.md`) przenoszone w `data`. Wysyłka przez tabelę `memory.event_outbox` (rozstrzygnięcie wiążące „Tabela wychodząca”); odbiór idempotentny przez `memory.processed_events`.

Emitowane:

| Zdarzenie | `data` | Odbiorcy |
|---|---|---|
| `memory.item.created`, `memory.item.updated`, `memory.item.deleted` | `item_id`, `kind`, `project_id`, `space_id`, `origin_app` | `nexus-ai` (odświeżenie widoków), `nexus-workspace` (licznik zasobów) |
| `memory.item.indexed`, `memory.item.index_failed` | `item_id`, `chunks`, `error` | interfejs Pamięć |
| `memory.space.created`, `memory.space.deleted` | `space_id`, `workspace_id` | `nexus-workspace` |
| `memory.grant.requested` | `grant_id`, `scopes`, `run_id` | `nexus-home` (powiadomienia; opracowanie „Powiadomienia w ekosystemie Nexus”, `docs/adr/0007-notifications.md`) |
| `memory.grant.created`, `memory.grant.updated` | `grant_id`, `scope`, `mode`, `filter` | `nexus-search`, aplikacja zakresu, `nexus-agent` |
| `memory.grant.revoked`, `memory.grant.expired` | `grant_id`, `scope`, `reason`, `purged_points` | aplikacja zakresu, `nexus-search`, `nexus-agent` (konektory przestają używać zgody) |
| `memory.grant.suspended`, `memory.grant.resumed` | `grant_id`, `reason` (`premium_ended`/`premium_started`) | aplikacja zakresu, `nexus-search` |
| `memory.access.denied` | `scopes`, `operation`, `reason`, `run_id` | `nexus-platform` (alert przy skoku) |
| `memory.agent_session.snapshotted` | `sdk_session_id`, `snapshot_id`, `size_bytes`, `reason` | interfejs Pamięć (lista sesji) |
| `memory.agent_session.deleted` | `sdk_session_id`, `conversation_id`, `reason` (`conversation_deleted`/`credits_expired`/`tenant_purged`/`account_purged`/`user`) | `nexus-agent` (wyzerowanie `last_snapshot_id` rozmowy; zapis lokalny zostaje — `docs/architecture/agent-nexus.md`, rozdział „Zdarzenia na szynie — agent.*”) |
| `memory.export.completed`, `memory.export.failed` | `export_id`, `size_bytes`, `target` | powiadomienia (eksport samodzielny; opracowanie „Powiadomienia w ekosystemie Nexus”, `docs/adr/0007-notifications.md`) |
| `memory.deletion.completed` | `deletion_id`, `scope`, `items`, `points` | opracowanie „Bezpieczeństwo i RODO ekosystemu Nexus” (`docs/adr/0013-security-and-gdpr.md`; dowód usunięcia) |
| `memory.tenant.retained` | `tenant_id`, `purge_after` | powiadomienia (powiadomienie w dniu 0 z odnośnikiem eksportu; opracowanie „Powiadomienia w ekosystemie Nexus”, `docs/adr/0007-notifications.md`) |
| `memory.tenant.purge_scheduled` | `tenant_id`, `purge_after`, `days_left` (30, 14 albo 1 — dzień 60, 76, 89) | powiadomienia (przypomnienia przed usunięciem; opracowanie „Powiadomienia w ekosystemie Nexus”, `docs/adr/0007-notifications.md`, oraz `docs/adr/0013-security-and-gdpr.md`, rozdział „Utrata Premium — jedna oś czasu”) |
| `memory.tenant.purged` | `tenant_id`, `tenant_kind` | opracowanie „Bezpieczeństwo i RODO ekosystemu Nexus” (`docs/adr/0013-security-and-gdpr.md`) oraz powiadomienia (potwierdzenie usunięcia w dniu 90; opracowanie „Powiadomienia w ekosystemie Nexus”, `docs/adr/0007-notifications.md`), `nexus-billing` (statystyka) — wyłącznie utrata Premium, nie usunięcie konta |
| `memory.preference.updated` | `namespace`, `key`, `source` | interfejs Pamięć; `nexus-agent` nie przechowuje preferencji (czyta je przy każdym `/context`) |

Odbierane (nazwy według słownika grup i opracowań właścicieli):

| Zdarzenie (właściciel) | Reakcja memory |
|---|---|
| `agent.run.completed` (`docs/architecture/agent-nexus.md`) | aktualizacja elementu `conversation` (streszczenie, nowe fragmenty); rozmowy incognito pomijane (`incognito=true` w rozmowie) |
| `agent.conversation.deleted` (`docs/architecture/agent-nexus.md`) | usunięcie elementu `conversation`; sesję Agent SDK rozmowy (treść i migawki) kasuje wywołanie `DELETE /api/memory/v1/internal/agent-sessions/{id}` z `nexus-agent` (`docs/architecture/agent-nexus.md`, rozdział „Trasy REST”), zdarzenie służy uzgodnieniu, gdy wywołanie nie dotarło |
| `identity.account.deleted` (`tozsamosc`; `subject`, `data.deletion_id`, `data.organization_ids`) | konsument w grupie `memory.events` (rozstrzygnięcie wiążące „Usunięcie konta”): usunięcie wszystkich danych konta (rozdział „Usuwanie i eksport”), idempotentne po `deletion_id`; potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/memory` z `{"deletion_id","result":"deleted"}` (także dla konta nieznanego); Memory jest odbiorcą obowiązkowym fazy 1 |
| `billing.entitlements.changed` (`docs/architecture/billing.md` część U: `plan`, `active`, `previous`, `org`, `version`, `reason`) | przejście Premium — inny plan albo `active=false`: stan `retained` (rozdział „Brak pamięci w Free i utrata Premium”); powrót do Premium: `active`; dotyczy najemcy `user` oraz przestrzeni, których właściciel albo organizacja zmienili plan; zdarzenia o `version` niższej niż zapamiętana są pomijane |
| `identity.account.export_requested` (`tozsamosc`; `subject`, `data.export_id`, `data.required_parts[]`) | gdy `required_parts` zawiera `memory`: budowa paczki z rozdziału „Usuwanie i eksport” (ZIP) i zapis `PUT /api/identity/v1/internal/exports/{id}/parts/memory` z nagłówkiem `Repr-Digest: sha-256=…` w terminie 72 h (rozstrzygnięcie wiążące „Eksport danych”) |
| `workspace.workspace.created` (`docs/architecture/workspace.md`) | brak działania — przestrzeń pamięci zakłada wywołanie `POST /api/memory/v1/internal/spaces` w transakcji założenia przestrzeni; zdarzenie służy uzgodnieniu (brak przestrzeni pamięci — założenie) |
| `workspace.workspace.archived`, `workspace.workspace.restored` (`docs/architecture/workspace.md`) | przestrzeń pamięci tylko do odczytu / z powrotem do zapisu |
| `workspace.workspace.deleted` (`docs/architecture/workspace.md`: `workspace_id`, `memory_space_id`) | usunięcie przestrzeni pamięci: elementy, projekty, kolekcja Qdrant; `memory.space_deleted` w `audit_log`; `memory.space.deleted` |
| `workspace.member.added`, `workspace.member.role_changed` (`docs/architecture/workspace.md`) | wpis albo zmiana w `space_members` (`owner`/`admin`/`editor` — `write`, `viewer` — `read`) |
| `workspace.member.removed` (`docs/architecture/workspace.md`) | usunięcie z `space_members` — natychmiastowa utrata dostępu (≤ 5 s); elementy zapisane przez członka zostają w przestrzeni |
| `search.document.indexed`, `search.document.deleted` (`docs/architecture/search.md`: `document_id`, `source`, `source_id`, `kind`, `updated_at`) | indeksowanie semantyczne obiektu aplikacji przy zgodzie `mode=indexed` na `source`; usunięcie punktów obiektu |
| `search.source.disabled` (`docs/architecture/search.md`) | wstrzymanie pobierania tekstu tego źródła |
| `cloud.file.deleted` (`docs/architecture/cloud.md`, `docs/adr/0013-security-and-gdpr.md` zagrożenie 14) | usunięcie elementów `subtype=file` z tym `cloud_path` i punktów w ≤ 60 s |
| `audio.transcript.completed` (`docs/architecture/audio.md`), `video.project.created`, `video.render.completed` (`docs/architecture/video.md`) | odnotowanie w pamięci tylko przy zgodzie `mode=indexed` na zakres `nexus.cloud.read` dla katalogu `Nexus/Audio/` albo `Nexus/Video/` (tekst transkryptu jako dokument) |
| `mail.message.received`, `cloud.file.updated`, `calendar.event.*`, `contacts.contact.*`, `chat.message.created` | ścieżka zapasowa, gdy strumień `search.document.*` jest niedostępny (rejestr decyzji, decyzja „Indeksowanie semantyczne danych aplikacji ze strumienia nexus-search”) |

## 4. Model danych


### 4.1 PostgreSQL — schemat `memory`

Wspólne zasady (zgodne z `docs/adr/0013-security-and-gdpr.md`, rozdział „Zasady”, pkt 3–4): każda tabela z danymi użytkownika ma `user_id uuid NOT NULL` i `org_id uuid NULL`; tabele danych wspólnych przestrzeni mają też `space_id uuid NULL`. Izolację w bazie ustawia biblioteka `nexus_security.isolation`: na początku transakcji żądania `SET LOCAL app.sub = '<sub>'` oraz `SET LOCAL app.space_ids = '<uuid>,<uuid>'` (przestrzenie z `space_members` konta; rozszerzenie biblioteki zgłoszone do kroku „Pakiet nexus-security / @nexus/security”, `docs/adr/0013-security-and-gdpr.md`). Polityka RLS:

```sql
USING (
  user_id = current_setting('app.sub')::uuid
  OR (space_id IS NOT NULL
      AND space_id = ANY (string_to_array(current_setting('app.space_ids', true), ',')::uuid[]))
)
```

Rola aplikacji `nexus_memory_app` bez `BYPASSRLS`; zadania systemowe (cykl życia, purge, retencja, pseudonimizacja `audit_log`) działają rolą `nexus_memory_maintenance` (nazwa według `docs/adr/0013-security-and-gdpr.md`: `nexus_<id>_maintenance`) z jawnie zawężonymi zapytaniami. To druga granica obok warunków w zapytaniach — ten sam wzorzec „dwóch niezależnych granic” co w `api/modules/research.py:520–525`.

| Tabela | Kolumny (klucz) | Indeksy i ograniczenia | Opis |
|---|---|---|---|
| `tenants` | `tenant_id uuid` **PK**, `tenant_kind` (`user`/`space`), `qdrant_alias text`, `qdrant_collection text`, `embedding_model text`, `dimension int`, `state` (`active`/`retained`/`purged`), `premium_ended_at`, `purge_after`, `last_notice_day smallint NULL` (0, 60, 76, 89 — ostatnie wysłane powiadomienie osi `docs/adr/0013-security-and-gdpr.md`, rozdział „Utrata Premium — jedna oś czasu”), `entitlements_version bigint`, `created_at`, `updated_at` | `UNIQUE (qdrant_alias)`, `INDEX (state, purge_after)` | najemca pamięci = konto albo przestrzeń; kolekcja Qdrant i stan po utracie Premium |
| `spaces` | `id uuid` **PK** (= `memory_space_id`), `workspace_id uuid` **UNIQUE**, `kind` (`team`/`project`), `org_id uuid NULL`, `owner_user_id uuid`, `state` (`active`/`read_only`/`deleted`), `created_at`, `updated_at` | `INDEX (org_id)`, `INDEX (owner_user_id)` | przestrzeń pamięci przestrzeni Nexus Workspace (przestrzeń `personal` nie ma osobnej przestrzeni pamięci — korzysta z najemcy `user`) |
| `space_members` | `space_id` + `user_id` **PK**, `access` (`read`/`write`), `workspace_role` (`owner`/`admin`/`editor`/`viewer`), `synced_at` | `FK space_id → spaces(id) ON DELETE CASCADE`; `INDEX (user_id)` | odwzorowanie członkostwa z `nexus-workspace` (źródło prawdy: `workspace.members`, `docs/architecture/workspace.md`) |
| `items` | `id uuid` **PK**, `user_id` (autor), `org_id`, `space_id uuid NULL` **FK** `spaces(id) ON DELETE CASCADE`, `kind` (`project`/`document`/`conversation`), `subtype` (`web_page`/`file`/`paper`/`text`/`note`/`app_object`/`summary`), `project_id uuid NULL` **FK** `items(id) ON DELETE CASCADE`, `source_id uuid NULL` **FK** `sources(id) ON DELETE CASCADE`, `conversation_id uuid NULL`, `title text`, `content text`, `summary text`, `meta jsonb`, `origin_app text`, `origin_ref text`, `content_sha256 bytea`, `index_state` (`pending`/`indexed`/`failed`/`skipped`), `index_error text`, `indexed_chunks int`, `created_at`, `updated_at` | `UNIQUE (user_id, origin_app, origin_ref) WHERE origin_ref IS NOT NULL`; `INDEX (user_id, kind, updated_at DESC)`; `INDEX (space_id, kind) WHERE space_id IS NOT NULL`; `INDEX (project_id)`; `INDEX (conversation_id)`; `INDEX (index_state) WHERE index_state <> 'indexed'`; `CHECK (kind <> 'conversation' OR space_id IS NULL)` | projekty, dokumenty, rozmowy (preferencje w osobnej tabeli); `space_id` wskazuje pamięć wspólną przestrzeni |
| `sources` | `id uuid` **PK**, `user_id`, `org_id`, `app` (`memory`/`agent`/`mail`/`cloud`/`calendar`/`contacts`/`photos`/`chat`/`one`/`web`/`audio`/`video`), `source_type` (`web_page`/`paper`/`upload`/`mail_message`/`cloud_file`/`calendar_event`/`calendar_note`/`contact`/`chat_message`/`bookmark`/`transcript`), `external_id text`, `search_document_id text NULL`, `url text`, `grant_id uuid NULL` **FK** `grants(id) ON DELETE CASCADE`, `version text`, `fetched_at`, `meta jsonb` | `UNIQUE (user_id, app, external_id)`; `INDEX (grant_id)`; `INDEX (search_document_id)` | skąd pochodzi treść elementu; `grant_id` wiąże dane aplikacji Free ze zgodą — cofnięcie zgody kasuje kaskadowo |
| `grants` | `id uuid` **PK**, `user_id`, `org_id`, `app text`, `scope text` (`nexus.<app>.read`/`.write`), `access` (`read`/`write`), `mode` (`on_demand`/`indexed`), `filter jsonb` (na przykład foldery poczty, kalendarze, katalogi Cloud), `state` (`requested`/`active`/`suspended`/`revoked`/`expired`/`rejected`), `requested_by_run_id uuid NULL`, `granted_at`, `expires_at`, `revoked_at`, `revoked_reason` (`user`/`premium_retention_expired`/`account_deleted`/`app_removed`), `state_history jsonb`, `created_at`, `updated_at` | `UNIQUE (user_id, app, access) WHERE state IN ('active','suspended','requested')`; `INDEX (user_id, state)`; `INDEX (expires_at) WHERE state='active'`; `CHECK (scope = 'nexus.' \|\| app \|\| '.' \|\| access)`; `CHECK (app NOT IN ('password','wallet'))` (decyzja „Password i Wallet poza katalogiem zgód stałych”); `CHECK (app <> 'workspace' OR (access='read' AND mode='on_demand'))` | zgody stałe agenta na dane aplikacji Free (odwołania jawne nie tworzą wiersza — decyzja „Odwołanie jawne z punktu rozszerzenia jest jednorazową zgodą na odczyt”) |
| `access_log` | `id bigint` **PK** (tożsamość), `time timestamptz`, `user_id`, `org_id`, `actor_type` (`agent_run`/`user`/`service`/`system`), `actor_id text` (`run_id`, `client_id`), `service text` (`agent`/`ai`/`workspace`/`agents`/`search`/`memory`), `app text`, `scope text`, `grant_id uuid NULL`, `grant_kind` (`standing`/`explicit_ref`/`membership`/`none`), `operation` (`read`/`write`/`search`/`context`/`delegate`/`index`/`export`/`delete`/`grant`/`revoke`), `object_refs jsonb`, `item_ids uuid[]`, `result` (`allowed`/`denied`/`error`), `reason text`, `request_id text`, `run_id uuid NULL` | partycjonowanie miesięczne po `time`; `INDEX (user_id, time DESC)`; `INDEX (run_id)`; `INDEX (grant_id)`; rola aplikacji ma tylko `INSERT`, `SELECT` | dziennik dostępu dla użytkownika, tylko do dopisywania (odrębny od `audit_log`: dotyczy odczytów, nie tylko działań nieodwracalnych) |
| `audit_log` | model z `docs/adr/0013-security-and-gdpr.md`, rozdział „Model wpisu (jeden DDL w 25 repozytoriach, migracja wzorcowa w nexus-security)”: `id uuid` (v7) **PK**, `time`, `component` (= `memory`), `action`, `outcome` (`success`/`denied`/`failed`), `actor_type` (`user`/`agent_run`/`operator`/`system`), `actor_id text`, `subject_sub text`, `org_id`, `run_id`, `request_id`, `target_type`, `target_id`, `details jsonb` (liczby usuniętych elementów i punktów, bez treści), `ip_prefix cidr`, `auth_context jsonb`, `prev_hash bytea`, `entry_hash bytea`, `forwarded_at` | `INDEX (subject_sub, time DESC)`; `INDEX (action, time)`; `INDEX (forwarded_at) WHERE forwarded_at IS NULL`; rola aplikacji tylko `INSERT`, `SELECT` | działania nieodwracalne; zapis w tej samej transakcji co działanie (`nexus_security.audit`); przekazywanie do `platform.audit_log` przez `audit_forwarder` |
| `preferences` | `user_id` + `namespace text` + `key text` **PK**, `org_id`, `value jsonb`, `source` (`user`/`agent`), `confidence real NULL`, `created_at`, `updated_at` | `INDEX (user_id, namespace)`; `CHECK (namespace IN ('agent','ai','style','work','memory'))`; walidacja `value` schematem JSON per `(namespace, key)` | preferencje agenta i usług Premium: język, ton, sposób pracy, fakty o użytkowniku, `memory.learning_enabled`; przestrzeń `ai`: preferencje zapisywane przez agenta w Nexus AI (na przykład `response_language`, `docs/architecture/ai.md`, rozdział „Użycie API Nexus Memory”); **bez** ustawień głosu i rozmowy głosowej (Nexus Home; decyzja „Ustawienia głosu i rozmowy głosowej jako ustawienie aplikacji ai”) |
| `agent_sessions` | `id uuid` **PK**, `user_id`, `org_id`, `conversation_id uuid`, `sdk_session_id text` **UNIQUE**, `workspace_id uuid NULL`, `last_snapshot_id uuid NULL` **FK** `agent_session_snapshots(id)`, `snapshots_bytes bigint`, `status` (`active`/`deleted`), `last_turn_at`, `created_at`, `updated_at` | `INDEX (user_id, last_turn_at DESC)`; `INDEX (conversation_id)` | rejestr sesji Agent SDK zakładany przy pierwszej migawce (decyzja „Zapis bieżący sesji Agent SDK lokalnie z migawkami w Memory” tego dokumentu i `docs/architecture/agent-nexus.md`); zapis bieżący prowadzi `nexus-agent`; rozmowy incognito nie mają wiersza |
| `agent_session_snapshots` | `id uuid` **PK**, `agent_session_id uuid` **FK** `agent_sessions(id) ON DELETE CASCADE`, `user_id`, `run_id uuid NULL`, `reason` (`turn_end`/`before_restore`/`migration`), `storage_key text`, `size_bytes bigint`, `sha256 bytea`, `created_at` | `INDEX (agent_session_id, created_at DESC)`; `UNIQUE (agent_session_id, sha256)` | wersje zapisu sesji: bieżąca (wskazana w `agent_sessions.last_snapshot_id`) i wcześniejsze (cofnięcie rozmowy do wcześniejszej tury, eksport) |
| `exports` | `id uuid` **PK**, `user_id`, `org_id`, `origin` (`memory`/`account_export`), `identity_export_id uuid NULL`, `status` (`queued`/`running`/`done`/`failed`), `target` (`cloud`/`download`/`account_part`), `cloud_path`, `storage_key`, `size_bytes`, `sha256`, `requested_at`, `finished_at`, `expires_at`, `error` | `INDEX (user_id, requested_at DESC)`; `UNIQUE (identity_export_id) WHERE identity_export_id IS NOT NULL` | eksport samodzielny i części eksportu konta (`identity.account.export_requested`) |
| `deletions` | `id uuid` **PK**, `user_id`, `org_id`, `origin` (`user`/`account_deletion`/`retention`), `identity_deletion_id uuid NULL`, `scope jsonb`, `status`, `items_deleted int`, `points_deleted int`, `receipt_sent_at`, `requested_at`, `finished_at` | `INDEX (status)`; `UNIQUE (identity_deletion_id) WHERE identity_deletion_id IS NOT NULL` | zlecenia usunięcia; idempotencja procedury `nexus-identity` po `deletion_id`; `receipt_sent_at` — wysłane potwierdzenie końcowe po odpowiedzi 202 |
| `ingest_cursors` | `user_id` + `app` **PK**, `grant_id` **FK**, `backfill_state` (`pending`/`running`/`done`), `cursor text`, `objects_indexed int`, `updated_at` | — | postęp indeksowania wstecznego po zgodzie |
| `event_outbox` | `id uuid` **PK** (= `id` koperty), `stream`, `envelope jsonb`, `attempts`, `last_error`, `created_at`, `published_at` (rozstrzygnięcie wiążące „Tabela wychodząca”) | `INDEX (created_at) WHERE published_at IS NULL` | wysyłka zdarzeń `memory.*` bez utraty przy restarcie |
| `processed_events` | `group_name` + `event_id` **PK**, `processed_at` | `INDEX (processed_at)` (retencja 7 dni) | idempotencja odbioru zdarzeń (`docs/architecture/overview.md` 10.4) |

Działania zapisywane w `audit_log` (katalog `docs/adr/0013-security-and-gdpr.md`, rozdział „Katalog działań rejestrowanych (minimum)” dla `memory` rozszerzony — zgłoszenie do `docs/adr/0013-security-and-gdpr.md` o katalogu działań): `grant.created`, `grant.revoked`, `memory.item_deleted`, `memory.wiped` (usunięcie zbiorcze `scope=all`), `tenant.purged` (czyszczenie w dniu 90), oraz nowe: `memory.project_deleted`, `memory.bulk_deleted` (usunięcie zbiorcze inne niż `all`), `memory.space_deleted`, `account.purged` (usunięcie konta, jak w `agent-nexus`), `agent_session.snapshot_restored`, `export.prepared`.

### 4.2 Qdrant — kolekcje per użytkownik i przestrzeń

| Element | Ustalenie |
|---|---|
| Serwer | Qdrant z `nexus-platform` (dziś `127.0.0.1:<port>`, klucz API z `qdrant.env`; JWT na kolekcję etapu według kroku „Izolacja środowisk i składników” w `docs/adr/0013-security-and-gdpr.md`); jedynym klientem jest `nexus-memory` |
| Kolekcja fizyczna | `memory_user_<32 hex user_id>_minilm384` dla konta; `memory_space_<32 hex space_id>_minilm384` dla przestrzeni pamięci Workspace (przestrzeń zespołu `team` pełni rolę pamięci organizacji) |
| Alias | `memory_user_<hex>` / `memory_space_<hex>` — kolekcja fizyczna; zmiana modelu osadzeń = budowa nowej kolekcji i przełączenie aliasu bez przerwy |
| Wyznaczenie nazwy | wyłącznie z `sub` tokenu i z `space_members` konta w `tenancy.py`; żadna trasa nie przyjmuje nazwy kolekcji ani `user_id` z żądania |
| Wektor | nazwany `dense`, 384 wymiary (`paraphrase-multilingual-MiniLM-L12-v2`, jak dziś), `Distance.COSINE`, HNSW `m=16`, `ef_construct=100`; kwantyzacja skalarna `int8` po przekroczeniu 100 000 punktów w kolekcji |
| Identyfikator punktu | `uuid5(NAMESPACE, f"{item_id}:{chunk}")` — ten sam sposób co `knowledge.py:119` |
| Ładunek | `item_id`, `kind`, `subtype`, `project_id`, `conversation_id`, `app`, `source_id`, `grant_id`, `user_id` (autor; obowiązkowy także w kolekcji przestrzeni — `docs/adr/0013-security-and-gdpr.md`, rozdział „Zasady”, pkt 3), `space_id`, `title`, `page`, `chunk`, `text`, `created_at` |
| Indeksy ładunku | `item_id`, `kind`, `app`, `grant_id`, `project_id`, `conversation_id`, `user_id`, `space_id` — keyword; `created_at` — datetime |
| Filtr zgód przy wyszukiwaniu | punkty z `grant_id` zwracane tylko, gdy `grant_id` należy do zbioru aktywnych zgód `mode=indexed` konta (zbiór z PostgreSQL w tej samej obsłudze żądania) |
| Tworzenie | leniwie przy pierwszym zapisie najemcy Premium; konto bez Premium nie ma kolekcji |
| Usuwanie | element: filtr `item_id`; zgoda: filtr `grant_id`; aplikacja: filtr `app`; autor usunięty z przestrzeni nie zmienia punktów; najemca: usunięcie kolekcji i aliasu |
| Próg skali | przy > 5000 kolekcjach na węzeł przejście na kolekcję wspólną z indeksem ładunku `tenant_id` (`is_tenant=true`) — rejestr decyzji, decyzja „Próg 5000 kolekcji i przejście na kolekcję wspólną” |

### 4.3 Magazyn zapisów sesji Agent SDK (`agent_session_store`)

| Element | Ustalenie |
|---|---|
| Miejsce | katalog danych `nexus-memory` na dysku danych (`/danaco/dane/nexus-memory/agent-session-store/<2 znaki hex user_id>/<user_id>/<sdk_session_id>/<snapshot_id>.tar.zst`), prawa 0600, właściciel konto usługi `nexus-memory` |
| Format | `tar` z `<sdk_session_id>.jsonl` i katalogiem `<sdk_session_id>/` (podagenci, duże wyniki narzędzi — układ z `runner.py:300–365`), kompresja zstd poziom 6; suma SHA-256 nieskompresowanego archiwum w `agent_session_snapshots.sha256` |
| Migawka | każda migawka (`POST …/snapshots`) zapisywana najpierw pod nazwą tymczasową w tym samym katalogu; wskaźnik `last_snapshot_id` zmieniany po `fsync` i sprawdzeniu sumy w jednej transakcji; ta sama suma co ostatnia migawka — bez nowego pliku |
| Zapis bieżący | w katalogu danych `nexus-agent` (katalog konfiguracji Agent SDK konta klienta `<dane>/sesje-sdk/k<hex>/projects/`), montowany w piaskownicy przebiegu; Memory niczego nie wypożycza ani nie blokuje — równoległy zapis wyklucza blokada rozmowy w kolejce `nexus-agent` (unikalny indeks przebiegu `running`); odtworzenie z ostatniej migawki, gdy pliku lokalnego brak albo jest uszkodzony (`docs/architecture/agent-nexus.md`, rozdział „Start przebiegu — kolejność wywołań”, krok „zapis bieżący sesji Agent SDK rozmowy”) |
| Przycinanie | 20 ostatnich migawek na sesję + jedna dzienna z 30 dni; migawka bieżąca nigdy nie jest przycinana; starsze kasowane przez proces roboczy |
| Limit | 5 GB na konto; przekroczenie — najstarsze migawki dzienne kasowane, potem 413 `za-duze` dla zwrotu i metryka; `nexus-agent` zgłasza wtedy w rozmowie `notice` |
| Charakter | dane produktu (wznowienie rozmowy, cofnięcie do wcześniejszej tury, eksport), nie kopia zapasowa; podlegają usuwaniu i retencji jak pozostałe dane konta |

## 5. Zależności od innych składników


| Składnik | Co memory potrzebuje | Krok wejściowy |
|---|---|---|
| `tozsamosc` (`nexus-identity`) | JWKS ES256, zakresy `nexus.memory`, `nexus.memory.internal`; wymiana tokenu RFC 8693 dla klientów warstwy 3 z wywołaniem punktu decyzji `POST /api/memory/v1/internal/grants/authorize` przed wydaniem tokenu `nexus.<app>.read\|write` (oświadczenia `run_id`, `grant_id`, `grant_kind`, `refs`, `incognito`); procedura usunięcia konta i eksportu (`docs/architecture/overview.md` 9.4): wpis `memory` w `deletion_consumers` (faza 1, `required=true`), zdarzenia `identity.account.deleted` i `identity.account.export_requested`, trasy `receipts/memory` i `parts/memory` | tozsamosc: OIDC produkcyjne, wymiana tokenu z punktem decyzji Memory, moduł `deletion/` |
| `platnosci` (`nexus-billing`) | `nexus_plan`, `nexus_active` w tokenie; zdarzenie `billing.entitlements.changed` | platnosci: uprawnienia planu |
| `platforma` (`nexus-platform`) | PostgreSQL (schemat `memory`), Qdrant, Valkey Streams i klucze listy cofnięć, potok `docs/architecture/platform.md` część W, przedsionek, obserwowalność; pakiety `nexus-security` (`isolation` z `app.space_ids`, `audit`, `privacy`, `retention`, sprawdzanie listy cofniętych zgód) i `nexus-api-contracts` | platforma: potok repozytorium składowego, krok „Pakiet nexus-security / @nexus/security” (`docs/adr/0013-security-and-gdpr.md`) |
| `home` (`nexus-home`) | powłoka i miejsce modułu „Pamięć”; strona „Zgody i dziennik dostępu” w ustawieniach konta; ekran eksportu i usunięcia konta (koordynatorem jest `nexus-identity`); ustawienia aplikacji `ai` z głosem (`docs/architecture/ai.md`, decyzja „Ustawienia rozmowy głosowej jako ustawienie aplikacji ai”); powiadomienia (rozwiązanie „Powiadomienia w ekosystemie Nexus”) | home: powłoka z modułami, ustawienia aplikacji (krok „Ustawienia aplikacji” w plan wykonawczy `home` (poza repozytorium)), kontekst powłoki (krok „Kontekst powłoki i API wewnętrzne powłoki”) |
| `design` (`nexus-design`) | komponenty i tokeny | design: pakiet komponentów |
| `agent-nexus` (`nexus-agent`, `docs/architecture/agent-nexus.md`) | wywołania `/grants/check` (krok „sprawdzenie zgód przed przyjęciem”), `/context` (krok „kontekst pamięci i obiekty aplikacji”), `/grant-requests`, raporty `access-log`; migawki sesji Agent SDK po turze i odtworzenie z migawki (`docs/architecture/agent-nexus.md`, rozdział „Start przebiegu — kolejność wywołań”, kroki „zapis bieżący sesji Agent SDK rozmowy” i „po zakończonym przebiegu”); ładowanie pakietu `nexus_memory_agent_tools` przez `nexus_agent.tools`; token `aud=nexus-memory` w `ToolContext`; zdarzenia `agent.run.completed`, `agent.conversation.deleted`; konsument `memory.grant.revoked`, `memory.agent_session.*` | agent-nexus: kroki „API v1 rozmów i przebiegów”, „Zdarzenia agent.*”, „Rejestr narzędzi z pakietów składników”, „Konektory danych aplikacji Free”, „Przełączenie produkcji”, „Sesje Agent SDK i kontekst pamięci” |
| `cloud` (`nexus-cloud`) | odczyt plików dokumentów (`cloud_path`), zapis eksportu samodzielnego do `Nexus/Memory/Eksport/`; zdarzenie `cloud.file.deleted` | cloud: API plików z tokenem delegowanym |
| `search` (`nexus-search`, rozwiązanie „Wyszukiwanie przekrojowe (Nexus Search)”) | strumień `search.document.*`, trasa `GET /api/search/v1/documents/{id}/text`, `POST /api/search/v1/internal/extract`; wywołuje `/api/memory/v1/search` w Premium, `/grants/check`, `/api/memory/v1/internal/access-log` | search: krok „Wejście Premium” (plan wykonawczy `search` (poza repozytorium)) |
| aplikacje Free z katalogu zgód (`mail`, `calendar`, `contacts`, `cloud`, `chat`, `photos`, `one`) oraz `password`, `wallet` (tylko odwołania jawne) | API odczytu obiektów przyjmujące token delegowany z kontrolą `refs` i listy cofnięć; zdarzenia zmian (ścieżka zapasowa); Password przyjmuje token delegowany wyłącznie dla udziałów `agent-shares`, Wallet — wyłącznie do odczytu wskazanego okresu lub faktury (decyzja „Password i Wallet poza katalogiem zgód stałych”) | każda aplikacja: API z zakresami (krok „Dostosowanie 10 aplikacji Free do kontraktu prywatności” w `docs/adr/0013-security-and-gdpr.md`) |
| `workspace` (`docs/architecture/workspace.md`) | `POST /api/memory/v1/internal/spaces` przy zakładaniu przestrzeni `team`/`project`; zdarzenia `workspace.workspace.*`, `workspace.member.*`; `GET /api/workspace/v1/internal/users/{user_id}/workspaces` do uzgadniania | workspace: krok „Folder w Cloud i przestrzeń pamięci w Memory przy zakładaniu” |
| `ai` (`docs/architecture/ai.md`) | zapis preferencji agenta w przestrzeni `ai` (`PUT /api/memory/v1/preferences/ai/{key}`, `source=agent`); `context_refs` typów `memory` | ai: rozmowa z dokumentami (`docs/architecture/ai.md` D-ai-9b) |

## 6. Migracja kodu


| Ścieżka źródłowa (Nexus AI) | Miejsce docelowe | Rodzaj |
|---|---|---|
| `backend/nexus/knowledge.py` — `chunk_pages`, `TextChunk`, stałe fragmentacji | `nexus_memory/vectors/chunking.py` | przenieść |
| `backend/nexus/knowledge.py` — `KnowledgeBase` (`_model`, `_embed`, `_ensure_collection`, `index`, `delete`, `search`, `usun_konto`) | `nexus_memory/vectors/embedding.py`, `vectors/collections.py` | przenieść i zmienić: kolekcja per najemca zamiast `nexus_documents`, indeksy ładunku, usuwanie po `grant_id`/`app`, `owner_id` obowiązkowy (`docs/adr/0013-security-and-gdpr.md`, rozdział „Zasady”, pkt 5) |
| `backend/nexus/tools/knowledge.py` — `index_documents`, `search_documents` | logika: `POST /items`, `POST /search`; narzędzia o tych samych nazwach i schematach w pakiecie `nexus-memory/agent_tools` (klient API), ładowane przez `nexus-agent` punktem wejścia `nexus_agent.tools` | wydzielić |
| `backend/nexus/tools/research.py` — `knowledge_save`, `knowledge_notes`, `knowledge_read` | logika: `/items`, `/projects`; narzędzia o tych samych nazwach w `nexus-memory/agent_tools`; pobranie strony (`_fetch`) przez proxy sieci `nexus-agent` z kontrolą adresu `network_proxy` (`docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe”) | wydzielić |
| `backend/nexus/research/store.py` — `resolve_collection`, `save_source`, `save_note`, `index_text`, `index_entry`, `forget_entries`, `*_payload` | `nexus_memory/api/items.py` | przenieść |
| `backend/nexus/research/store.py` — `extract_file_text` | `nexus-search` (`extract/`, `docs/architecture/search.md`, decyzja „jedna ekstrakcja w ekosystemie”); memory woła `POST /api/search/v1/internal/extract` (`ingest/extract_client.py`) | poza memory |
| `backend/nexus/models/research.py` — `research_collections`, `research_sources`, `research_notes` | `memory.items` (`kind=project`; `kind=document` z `subtype` `web_page`/`paper`/`text`/`file`/`note`) + `memory.sources` | przenieść model i dane (rozwiązanie „Start bez migracji danych z Nexusa 1.0”) |
| `backend/nexus/models/research.py` — `ResearchReport` | `nexus-ai` (`docs/architecture/ai.md`, tryb badawczy) | poza memory |
| `backend/nexus/api/modules/research.py` — `/kolekcje*`, `/zrodla*`, `/notatki*`, `/szukaj` | `/api/memory/v1/projects`, `/items`, `/search` | przenieść i zmienić trasy |
| `backend/nexus/api/modules/research.py` — `/badania*`, `/rozmowa`, `/podglad` | `nexus-ai` (`docs/architecture/ai.md`) | poza memory |
| `frontend/src/modules/wiedza/index.tsx` | `nexus-memory/apps/web/src/dokumenty`, `projekty` (moduł „Pamięć”); nowe zakładki Rozmowy, Przestrzenie, Preferencje, Zgody, Dziennik | przenieść i rozbudować |
| `frontend/src/modules/research/api.ts` (część kolekcji, źródeł, notatek, wyszukiwania) | `nexus-memory/apps/web/src/api.ts` | wydzielić |
| `frontend/src/preferencje.ts` — `motyw`, `ograniczony_ruch`, `wysylka`, `modul_startowy`, kopia lokalna, `zastosujRuch` | `nexus-home` (ustawienia konta, Free) | wydzielić poza memory |
| `frontend/src/preferencje.ts` + `api/modules/konto.py` `POLA` — `glos` | ustawienia aplikacji `ai` w Nexus Home (`voice`, schemat `contracts/app-settings/ai.json`, `docs/architecture/ai.md`, decyzja „Ustawienia rozmowy głosowej jako ustawienie aplikacji ai”); migrację wykonuje `docs/architecture/ai.md`, krok „Przekazanie danych do migracji”, z odwzorowaniem `legacy_ids` z `docs/architecture/video.md`; memory nic nie przejmuje | poza memory (decyzja „Ustawienia głosu i rozmowy głosowej jako ustawienie aplikacji ai”) |
| `api/modules/konto.py` — `GET/PUT /preferencje`, `models/ustawienia.py` `UstawieniaKonta` | `nexus-home` (pola interfejsu); memory tylko preferencje agenta i usług Premium | wydzielić |
| `api/modules/konto.py` — `/eksport` | `nexus-identity` koordynuje eksport konta (rozstrzygnięcie wiążące „Eksport danych”); memory zapisuje część `PUT /api/identity/v1/internal/exports/{id}/parts/memory` | wydzielić |
| `agent/runner.py` — `klucz_konta`, `katalog_konfiguracji_konta`, `katalog_sesji_konta`, `find_session_file` | zostaje w `nexus-agent` (zapis bieżący sesji, `docs/architecture/agent-nexus.md`, rozdział „Model danych — schemat agent (PostgreSQL)”) | poza memory |
| `agent/runner.py` — `przenies_sesje` (stary układ `projects/*/` — `projects/k<hex>/`) | krok „Przełączenie produkcji” (plan wykonawczy `agent-nexus` (poza repozytorium); porządkowanie układu w `nexus-agent`); krok „Narzędzie migracji danych” czyta oba układy przy budowie migawek `migration` | przenieść do migracji |
| `agent/runner.py` — `usun_zapis_sesji` | `nexus-agent` (zapis lokalny) + `DELETE /api/memory/v1/internal/agent-sessions/{id}` (migawki) | wydzielić |
| magazyn migawek sesji Agent SDK | `nexus_memory/agent_session_store/`, `api/agent_sessions.py`, tabele `agent_sessions`, `agent_session_snapshots`; klient migawek w `nexus-agent` (`engine/agent_sessions.py`, krok „Sesje Agent SDK i kontekst pamięci”) | zbudować od nowa |
| dane `dane/claude-profil/konta/k<hex>/projects/k<hex>/*.jsonl` i katalogi `<id>/` (oraz stary układ `projects/*/`) | pliki przenoszone do katalogu sesji Agent SDK w `nexus-agent` (`<dane>/sesje-sdk/k<hex>/projects/`, krok „Przełączenie produkcji”); krok „Narzędzie migracji danych” buduje z niego migawkę `reason=migration` w `agent_session_store` | przenieść dane (rozwiązanie „Start bez migracji danych z Nexusa 1.0”) |
| `incognito.py` — `NARZEDZIA_ZAPISU_WIEDZY`, `zapis_do_wiedzy`, `ODMOWA_WIEDZY` | pakiet `nexus_memory_agent_tools` (odmowa w `index_documents`, `knowledge_save`, `knowledge_notes action=add` przy `ToolContext.incognito`) + memory odrzuca zapis z tokenu `incognito=true` (422) | wydzielić |
| `incognito.py` — `usun_zapis_sesji_cli` | `nexus-agent` usuwa zapis lokalny po końcu przebiegu incognito; rozmowy incognito nie mają migawek w Memory | wydzielić |
| `incognito.py` — `_usun_z_wiedzy` | `DELETE /items/{id}` (zapis do pamięci w incognito nie powstaje; pozostaje dla danych sprzed migracji) | wydzielić |
| `worker.py` — kasowanie sesji po kredytach (`sesja_po_kredytach_h`) | decyzja i usunięcie zapisu lokalnego w `nexus-agent`, skasowanie migawek `DELETE /api/memory/v1/internal/agent-sessions/{id}` | wydzielić |
| `usuwanie_konta.py` — usuwanie z bazy wiedzy | konsument `identity.account.deleted` z potwierdzeniem `receipts/memory` (`nexus_memory/events.py`) | wydzielić |
| `zaznaczenia.py` | `nexus-agent` (prośby do człowieka w przebiegu) i `nexus-studio` (wycinanie); memory nic nie przejmuje | poza memory (rejestr decyzji, decyzja „zaznaczenia.py i dopiski.py nie przechodzą do memory”) |
| `dopiski.py` | `nexus-agent` (stan przebiegu); treść dopisków trafia do pamięci jako część rozmowy po `agent.run.completed` | poza memory (rejestr decyzji, decyzja „zaznaczenia.py i dopiski.py nie przechodzą do memory”) |
| `config.py` — `qdrant_url`, `qdrant_collection`, `qdrant_api_key_file`, `embedding_model` | `nexus_memory/config.py` (`DANACO_NEXUS_2_MEMORY_QDRANT_URL`, `DANACO_NEXUS_2_MEMORY_QDRANT_API_KEY_FILE`, `DANACO_NEXUS_2_MEMORY_EMBEDDING_MODEL`) | przenieść |
| `deploy/qdrant`, `qdrant.szablon`, `deploy/zapisz-klucz-qdrant.sh`, `zapisz-token-qdrant-przedsionka.sh` | `nexus-platform` | poza memory (usługa wspólna) |
| `kontrole/kopia.py` — składnik `qdrant.snapshot` | `nexus-platform`; kopie wyłącznie w ramach automatyzacji zatwierdzonej przez właściciela | poza memory |
| `doctor.py` — kontrole profilu CLI (wiersze 540, 604) | kontrola obecności klucza API (bez wartości), limitów wydatków i katalogu zapisów sesji — `nexus-agent`; kontrola magazynu migawek — `/health/ready` memory (`agent_session_store`) | wydzielić |
| kolekcja Qdrant `nexus_documents` | wygasić po migracji do kolekcji najemców (rozwiązanie „Start bez migracji danych z Nexusa 1.0”) | wygasić |
| trasy `/api/research/kolekcje*`, `/zrodla*`, `/notatki*`, `/szukaj` | wygasić po przełączeniu interfejsu | wygasić |

## 7. Obserwowalność


Standard `docs/adr/0012-observability.md`: prefiks `nexus_memory_`, `nexus_memory_build_info{version,commit,env}`, `nexus_memory_dependency_up{dependency}` z `/health/ready`; etykiety bez `user_id`, `org_id`, `request_id`, `run_id`.

| Metryka | Typ | Etykiety |
|---|---|---|
| `nexus_memory_http_requests_total` | licznik | `route`, `method`, `status_class` |
| `nexus_memory_http_request_duration_seconds` | histogram | `route` |
| `nexus_memory_context_build_duration_seconds` | histogram | `source_app` |
| `nexus_memory_context_chars` | histogram | `block_type` |
| `nexus_memory_search_duration_seconds` | histogram | `scope` |
| `nexus_memory_embedding_duration_seconds` | histogram | — |
| `nexus_memory_index_queue_lag_seconds` | miernik | `app` |
| `nexus_memory_index_chunks_total` | licznik | `kind`, `result` |
| `nexus_memory_grants_active` | miernik | `app`, `mode` |
| `nexus_memory_grant_decisions_total` | licznik | `app`, `grant_kind`, `decision` |
| `nexus_memory_token_exchange_duration_seconds` | histogram | — |
| `nexus_memory_access_total` | licznik | `operation`, `result`, `app` |
| `nexus_memory_revocation_purge_duration_seconds` | histogram | `app` |
| `nexus_memory_agent_session_store_bytes` | miernik | — |
| `nexus_memory_agent_session_snapshots_total` | licznik | `reason`, `result` |
| `nexus_memory_agent_session_snapshot_transfer_seconds` | histogram | `direction` (`upload`/`download`) |
| `nexus_memory_tenants` | miernik | `state`, `tenant_kind` |
| `nexus_memory_qdrant_collections` | miernik | — |
| `nexus_memory_retention_deleted_total` | licznik | `kind` |
| `nexus_memory_account_purges_total` | licznik | `result` |

Proces roboczy (port metryk 9393) wystawia `index_queue_lag_seconds`, `index_chunks_total`, `embedding_duration_seconds` przy indeksowaniu, `revocation_purge_duration_seconds`, `agent_session_store_bytes`, `retention_deleted_total` i `account_purges_total`; pozostałe metryki wystawia proces API (9391).

SLO: `/context` p95 < 500 ms (pamięć bez obiektów aplikacji), dostępność 99,5% miesięcznie; `/grants/authorize` p95 < 50 ms i `/grants/check` p95 < 50 ms (na ścieżce każdej wymiany i każdego przyjęcia przebiegu); przyjęcie migawki p95 < 2 s dla ≤ 20 MB (poza ścieżką przebiegu, wysyłka z outboksu `nexus-agent`); `/search` p95 < 500 ms; czyszczenie po cofnięciu zgody p99 < 60 s; opóźnienie indeksowania danych aplikacji p95 < 5 min. Dzienniki JSON z `request_id`, `run_id`, `user_id` (bez treści elementów).

## 8. Bezpieczeństwo i limity


| Obszar | Ustalenie |
|---|---|
| Izolacja kont | najemca wyłącznie z tokenu i `space_members`; RLS (`app.sub`, `app.space_ids`) przez `nexus_security.isolation`; kolekcja Qdrant per najemca; obiekt innego najemcy — 404 |
| Agent nie nadaje sobie zgód | trasy zgód odrzucają token z `act`; agent może tylko złożyć prośbę (`/grant-requests`) |
| Zapis do aplikacji Free (`.write`) | zgoda wymaga logowania z ostatnich 15 min (`auth_time`); każda operacja zapisu w dzienniku; zapis to zawsze propozycja zatwierdzana w aplikacji (`docs/architecture/agent-nexus.md`, rozdział „Katalog działań Agenta w aplikacjach Free”) |
| Tokeny delegowane | wydaje wyłącznie `nexus-identity` (wymiana RFC 8693, o którą prosi `nexus-agent`, a przy indeksowaniu `nexus-memory`), zawsze po decyzji `allow` z `POST /api/memory/v1/internal/grants/authorize`; TTL 300 s (60 s do wdrożenia listy cofnięć), `aud` = aplikacja, zakres ze zgody, oświadczenia `run_id`, `grant_id`, `grant_kind`, `refs` (dla `explicit_ref` — tylko wskazane obiekty); niedostępność Memory — `nexus-identity` odmawia wymiany (zamknięcie bezpieczne) |
| Sesje Agent SDK | Memory przechowuje wyłącznie migawki (pliki 0600, konto usługi); treść sesji nigdy w dziennikach; migawkę przyjmuje tylko od klienta `nexus-agent-service`, z `user_id` zgodnym z rejestracją sesji |
| Unieważnienie po cofnięciu | klucz `memory:revoked_grant:<grant_id>` w Valkey (TTL 600 s) ustawiany w transakcji cofnięcia; aplikacje Free i `nexus-search` sprawdzają go w `nexus-security` przy każdym żądaniu z tokenem zawierającym `grant_id` — 403 `wymagana-zgoda`; brak Valkey — 503 (odmowa, nie przepuszczenie); skuteczność ≤ 5 s, wymóg `docs/adr/0013-security-and-gdpr.md`, zagrożenie „agent czyta dane bez zgody lub po jej cofnięciu”: ≤ 60 s |
| Aplikacje poza katalogiem zgód stałych | Nexus Password i Nexus Wallet: bez zgód stałych i bez indeksowania; agent dostaje wyłącznie token `explicit_ref` na obiekt wskazany przez użytkownika w punkcie rozszerzenia (Password — udział `agent-shares` z domenami zaznaczonymi ręcznie, bez haseł i notatek; Wallet — transakcje okresu albo faktura, bez danych kart); historia przeglądania Nexus One poza katalogiem (decyzja „Password i Wallet poza katalogiem zgód stałych”) |
| Treść w dziennikach | nigdy; tylko identyfikatory obiektów |
| Rozmowy incognito | nie tworzą elementów pamięci (narzędzia odmawiają, memory zwraca 422 dla tokenu `incognito=true`); bez migawek sesji Agent SDK; `/context` z `incognito=true` czyta pamięć, ale nic w niej nie zapisuje; poza eksportem |
| `audit_log` | model `docs/adr/0013-security-and-gdpr.md`, rozdział „Model wpisu (jeden DDL w 25 repozytoriach, migracja wzorcowa w nexus-security)”, zapis w transakcji działania, łańcuch SHA-256, przekazywanie do `platform.audit_log`; katalog działań w rozdziale „PostgreSQL — schemat memory” |
| Limity na użytkownika | 50 000 elementów; 2 GB treści tekstowej w `items`; 5 GB migawek sesji Agent SDK; 20 ostatnich migawek na sesję + migawki dzienne z 30 dni; element `document` do 500 000 znaków (jak `KnowledgeSaveInput.content`); 30 wyników wyszukiwania; przestrzeń pamięci: 100 000 elementów |
| Limity szybkości | `/search` 60/min, `/context` 120/min, `/grant-requests` 10/min na użytkownika; `/grants/authorize` 600/min na użytkownika (wywołania `nexus-identity`); przekroczenie — 429 |
| Retencja | dziennik dostępu 12 miesięcy; dane po utracie Premium 90 dni z powiadomieniami w dniach 0, 60, 76, 89 (rozdział „Brak pamięci w Free i utrata Premium”); eksport 7 dni; `audit_log` lokalny do przekazania + 30 dni, centralny według `docs/adr/0013-security-and-gdpr.md` (24 miesiące) |
| Kopie | memory nie wykonuje kopii zapasowych; migawki sesji Agent SDK są danymi produktu objętymi limitami i usuwaniem jak pozostałe dane użytkownika |

## 9. Pamięć agenta między aplikacjami (`docs/adr/0005-agent-memory-across-apps.md`)

### 9.1 Zakres i zasady

1. Pamięć jest jedna dla użytkownika we wszystkich usługach Premium: Agent Nexus, Nexus AI, Workspace, Agents, Builder, Studio, Video, Audio korzystają wyłącznie z API `nexus-memory`; żadna usługa nie trzyma własnych osadzeń.
2. Pamięć istnieje tylko w Premium. Free nie tworzy, nie czyta i nie indeksuje pamięci.
3. Agent nie ma dostępu do danych aplikacji Free bez zgody użytkownika albo bez jawnego działania użytkownika wskazującego konkretny obiekt. Każdy token delegowany wydaje `nexus-identity` dopiero po decyzji Memory (`POST /api/memory/v1/internal/grants/authorize`); Memory jest jedynym miejscem zgód i dziennika decyzji.
4. Każdy dostęp agenta do pamięci i do danych aplikacji jest zapisany w dzienniku widocznym dla użytkownika.
5. Użytkownik może w każdej chwili cofnąć zgodę, usunąć pamięć w całości lub części i pobrać jej eksport.
6. Pamięć przestrzeni Workspace jest wspólna dla członków przestrzeni; prawo dostępu wynika z członkostwa w `nexus-workspace`, nie ze zgody.

### 9.2 Typy pamięci

| Typ | Co obejmuje | Źródło prawdy | Co przechowuje memory | Kto zapisuje |
|---|---|---|---|---|
| Projekty | grupy wiedzy na temat (dawne kolekcje „Bazy wiedzy”), osobiste albo w przestrzeni Workspace | `memory.items` (`kind=project`) | całość | użytkownik, agent (`knowledge_save` z nazwą kolekcji) |
| Dokumenty | strony, prace naukowe, teksty, notatki, pliki z Cloud, obiekty aplikacji Free objęte zgodą indeksowania | dokumenty własne: `memory.items`; obiekty aplikacji: aplikacja Free | treść i fragmenty w Qdrant; dla obiektów aplikacji — fragmenty i odwołanie (`sources.external_id`, `search_document_id`) | użytkownik, agent, proces indeksowania |
| Rozmowy | rozmowy z Agentem Nexus we wszystkich usługach | wiadomości, przebiegi i zapis bieżący sesji Agent SDK: `nexus-agent`; migawki sesji Agent SDK: `nexus-memory` (`agent_session_store`, `docs/architecture/agent-nexus.md`, decyzja „Zapis bieżący sesji Agent SDK zostaje w lokalnym systemie plików `nexus-agent`, migawki w Memory”) | streszczenie, fragmenty do wyszukiwania; migawki sesji Agent SDK | `nexus-agent` przez zdarzenia `agent.run.completed` i `POST /api/memory/v1/internal/agent-sessions/{id}/snapshots` |
| Preferencje | język odpowiedzi, ton, sposób pracy, fakty o użytkowniku (bez ustawień głosu — Nexus Home; decyzja „Ustawienia głosu i rozmowy głosowej jako ustawienie aplikacji ai”) | `memory.preferences` | całość | użytkownik; agent tylko gdy `memory.learning_enabled=true` |

### 9.3 Przepływ kontekstu aplikacja — agent

Jedna sekwencja, zgodna krok w krok z `docs/architecture/agent-nexus.md`, rozdział „Start przebiegu — kolejność wywołań” (numery kroków `docs/architecture/agent-nexus.md` w nawiasach). Podział pracy: zgody sprawdza `nexus-agent` przed przyjęciem przebiegu (`GET /api/memory/v1/internal/grants/check`, krok „sprawdzenie zgód przed przyjęciem”); pamięć składa Memory w `/context` (krok „kontekst pamięci i obiekty aplikacji”); obiekty aplikacji wskazane w `context_refs` i dalsze obiekty w trakcie przebiegu pobierają konektory `nexus-agent` tokenem delegowanym, który wydaje `nexus-identity` po decyzji Memory (`/grants/authorize`).

```mermaid
sequenceDiagram
    participant U as Użytkownik
    participant A as Aplikacja Free (np. Nexus Mail)
    participant G as nexus-agent
    participant I as nexus-identity
    participant M as nexus-memory
    U->>A: „Zapytaj Agenta” przy wiadomości (punkt rozszerzenia, tylko Premium)
    A->>G: POST /api/agent/v1/actions {extension_id, context:{app:"mail",type:"message",id}}
    G->>M: (1a) GET /api/memory/v1/internal/grants/check {user_id, scopes, refs}
    Note over G: (2) rezerwacje, (3) runs starting, (4) start od razu i kontrola limitów wydatków
    Note over G: (5) zapis bieżący sesji lokalnie; brak pliku → GET …/snapshots/{id}/content
    G->>M: (6a) GET /api/memory/v1/context?run_id&conversation_id&source_app&ref&q&budget_chars&incognito
    M-->>G: bloki pamięci z cytowaniami, denied_refs
    G->>I: (6b) wymiana RFC 8693 (klient nexus-agent-service): aud=nexus-mail, scope nexus.mail.read, run_id, refs
    I->>M: POST /api/memory/v1/internal/grants/authorize
    M-->>I: allow (explicit_ref) + wpis delegate w access_log
    I-->>G: token delegowany (TTL 300 s)
    G->>A: odczyt obiektu konektorem (token z refs)
    G-->>U: SSE context.denied dla odmów (karta prośby o zgodę)
    Note over G: (7) start Agent SDK w jednostce przejściowej
    G->>I: w trakcie przebiegu: kolejne wymiany (decyzja Memory jak wyżej; deny → POST /api/memory/v1/grant-requests)
    G->>M: (8) po turze: POST /api/memory/v1/internal/agent-sessions/{id}/snapshots (migawka turn_end)
    G->>M: (8) POST /api/memory/v1/internal/access-log (paczka ≤ 500)
    G-->>M: (9) agent.run.completed → element conversation
```

| Krok `docs/architecture/agent-nexus.md` | Wywołanie Memory | Wynik w Memory | Błąd |
|---|---|---|---|
| 1a | `GET /api/memory/v1/internal/grants/check` (zakresy wymagane przez tryb lub punkt i `context_refs` aplikacji Free) | odpowiedź w pamięci podręcznej 60 s | `missing_scopes` niepuste — `nexus-agent` odpowiada 403 `wymagana-zgoda` bez zapisu przebiegu; odwołania jawne na `.read` nie wymagają zgody stałej; Memory niedostępne — 503 tylko, gdy przebieg wymaga zakresu aplikacji |
| 2–4 | — | — | Memory nie uczestniczy |
| 5 | tylko przy braku zapisu lokalnego: `GET /api/memory/v1/internal/agent-sessions/{sdk_session_id}/snapshots` i `…/snapshots/{snapshot_id}/content` | strumień `tar.zst` ostatniej migawki | 404 albo niezgodna suma — agent używa `_history_digest` i SSE `notice` |
| 6a | `GET /api/memory/v1/context` z parametrami `ref` (elementy `memory_refs`), `q`, `budget_chars` = 12 000, `incognito` | bloki z cytowaniami; wpis `context` w `access_log`; brak zapisu do pamięci przy `incognito=true` | błąd Memory — przebieg rusza bez kontekstu pamięci z `notice` `memory_unavailable` (`docs/architecture/agent-nexus.md`) |
| 6b i dalej (w trakcie) | `POST /api/memory/v1/internal/grants/authorize` (wołane przez `nexus-identity` przy każdej wymianie); `POST /api/memory/v1/grant-requests` | wpis `delegate`; prośba w stanie `requested` | `deny` — 403 `wymagana-zgoda` — prośba o zgodę i interakcja `approval` (`docs/architecture/agent-nexus.md` `agent.interactions`) |
| 8 | `POST /api/memory/v1/internal/agent-sessions/{id}/snapshots` (`reason=turn_end`); `POST /api/memory/v1/internal/access-log` | migawka `turn_end`; wpisy użycia tokenów | błąd sieci — ponowienie z outboksu `nexus-agent`, zapis lokalny bez zmian |
| 9 | zdarzenie `agent.run.completed` | aktualizacja elementu `conversation` (pomijana dla incognito) | ponowienie z szyny |

Punkt rozszerzenia wymagający zakresu `.write` (na przykład `mail.compose.draft_assist`) przy braku zgody stałej: `GET /grants/check` w kroku 1a zwraca brakujący zakres i `nexus-agent` odpowiada 403 `wymagana-zgoda` (pola `consent`, `consent_url`) bez zapisu przebiegu; komponent punktu pokazuje kartę zgody, a po zatwierdzeniu użytkownik ponawia działanie. Zgoda cofnięta po przyjęciu przebiegu wychodzi przy wymianie tokenu (decyzja `deny`) jako prośba `POST /api/memory/v1/grant-requests` i interakcja `approval`.

Kontekst w `/context` (domyślnie `budget_chars` = 12 000 według `docs/architecture/agent-nexus.md`, krok „kontekst pamięci i obiekty aplikacji”; obiekty aplikacji dokłada `nexus-agent` osobnym blokiem ≤ 12 000 znaków w kroku 6b):

| Kolejność | Blok | Limit | Warunek |
|---|---|---|---|
| 1 | preferencje (`agent`, `style`, `work`; `ai` dla `source_app=ai`) | 1 500 znaków | zawsze |
| 2 | elementy i projekty pamięci z `memory_refs` (`{app:"memory", type:"item"\|"project", id}`; typy `docs/architecture/ai.md` `memory_collection`, `memory_items` normalizuje `docs/architecture/agent-nexus.md`, rozdział „Jedna postać context_refs”) | 4 000 znaków | odwołanie jawne |
| 3 | elementy projektu rozmowy albo przestrzeni (`workspace_id` — `space_id`) | 2 500 znaków | rozmowa przypięta do projektu lub przestrzeni, konto jest członkiem |
| 4 | streszczenia poprzednich rozmów | 1 500 znaków | dopasowanie semantyczne |
| 5 | wyniki semantyczne z kolekcji konta i przestrzeni konta (w tym obiekty aplikacji z aktywną zgodą `indexed`) | reszta budżetu (≥ 2 500 znaków) | zapytanie `query` |

Każdy blok ma `citation` (`item_id`), żeby odpowiedź agenta wskazywała źródło. Odwołania odrzucone wracają w `denied_refs` z powodem `not_found` (element spoza najemcy); limit znaków bloku niewykorzystany przez blok przechodzi na blok 5.

### 9.4 Model zgód

Rodzaje dostępu agenta do danych aplikacji Free:

| Rodzaj | Kiedy | Zakres | Zapis w `access_log.grant_kind` |
|---|---|---|---|
| Odwołanie jawne | użytkownik w aplikacji wskazał obiekt (przycisk punktu rozszerzenia, załączenie do rozmowy) | tylko wskazane obiekty (`refs` w tokenie), tylko odczyt, tylko ten przebieg | `explicit_ref` |
| Zgoda stała na żądanie (`mode=on_demand`) | użytkownik udzielił zgody w Nexus Home, w komponencie punktu rozszerzenia albo zatwierdził prośbę agenta | aplikacja i filtr (na przykład folder „Faktury”), `read` albo `write`; agent pobiera dane tylko w trakcie przebiegu | `standing` |
| Zgoda stała z indeksowaniem (`mode=indexed`) | jak wyżej, z dodatkowym wskazaniem „pamiętaj na stałe” | jak wyżej + memory indeksuje obiekty semantycznie (także wstecz) | `standing` |
| Członkostwo w przestrzeni | konto jest członkiem przestrzeni Workspace | pamięć przestrzeni (odczyt; zapis dla ról `owner`, `admin`, `editor`) | `membership` |

Punkty rozszerzeń, które wymagają `.write` (na przykład `mail.compose.draft_assist`, `calendar.week.plan_assist`), wymagają zgody stałej; punkty tylko z `.read` działają na odwołaniu jawnym.

Katalog zakresów (`GET /grants/catalog`), uzgodniony z katalogiem punktów rozszerzeń `docs/architecture/agent-nexus.md`, rozdział „Katalog działań Agenta w aplikacjach Free”:

| Aplikacja | `.read` | `.write` | Filtr | Indeksowanie | Odwołanie jawne |
|---|---|---|---|---|---|
| Mail | wiadomości, wątki, tekst załączników | szkice (wysłanie zawsze z potwierdzeniem użytkownika) | foldery, nadawcy, zakres dat | tak | tak |
| Cloud | pliki i katalogi | zapis w `Nexus/<Usługa>/` i katalogach wskazanych w filtrze | katalogi | tak | tak |
| Calendar (z zadaniami i notatkami) | wydarzenia, zadania, notatki | propozycje wydarzeń, zadań, notatek | kalendarze, listy | tak | tak |
| Contacts | kontakty | propozycje zmian i scaleń | książki adresowe | tak | tak |
| Photos | metadane i opisy zdjęć | albumy | albumy | tak (tylko metadane i opisy) | tak |
| Chat | wiadomości w rozmowach wskazanych w filtrze | szkic albo wiadomość z potwierdzeniem | rozmowy | nie (tylko na żądanie) | tak |
| One | zakładki; treść strony i zaznaczenia przekazuje przeglądarka (`one:page`, `one:selection`) bez odczytu z serwera | zakładki | foldery zakładek | nie; historia przeglądania wyłączona z katalogu | tak |
| Search | wyniki wyszukiwania w danych objętych pozostałymi zgodami | — | — | nie dotyczy | tak |
| Workspace | metadane przestrzeni i zasobów (`docs/architecture/workspace.md`: `nexus.workspace.read`) | — | przestrzenie | nie | tak |
| Wallet | **poza katalogiem zgód stałych** (zgoda stała — 422 `walidacja`, `grant_not_available`); odczyt transakcji wskazanego okresu i wskazanej faktury (`wallet.spending.analyze`, `wallet.invoice.explain`), bez danych kart i metod płatności | — | — | nie | tak (`nexus.wallet.read`, tylko wskazany okres lub faktura) |
| Password | **poza katalogiem zgód stałych** (422 `walidacja`, `grant_not_available`); udział `agent-shares` utworzony przez użytkownika w oknie zgody Password (`password.audit.change_plan`: domeny zaznaczone ręcznie i kody problemów, bez nazw użytkowników i haseł, ważny 24 h); `password.audit.explain` działa na licznikach z `data` slotu, bez tokenu delegowanego; serwer nie ma klucza sejfu | — | — | nie | tak (`nexus.password.agent_shares`, tylko wskazany udział) |

Stany zgody: `requested` — `active` | `rejected`; `active` — `revoked` (użytkownik, usunięcie konta, koniec przechowania) | `expired` (`expires_at`) | `suspended` (utrata Premium); `suspended` — `active` (powrót Premium) | `revoked` (koniec przechowania). Każda zmiana stanu dopisuje się do `grants.state_history`, do `access_log` (`operation=grant|revoke`) i — dla udzielenia i cofnięcia — do `audit_log` (`grant.created`, `grant.revoked`).

Kto może co: zgodę udziela, zmienia i cofa wyłącznie użytkownik tokenem bez `act` (interfejs Nexus Home, moduł Pamięć, komponent punktu rozszerzenia); zgody `.write` wymagają logowania z ostatnich 15 minut. Agent składa tylko prośbę. Administrator organizacji ani właściciel przestrzeni nie udziela zgód w imieniu członków — członek udziela zgody na dane, które sam widzi w aplikacji; aplikacja egzekwuje własne uprawnienia do obiektów.

Wydanie tokenu delegowanego:

| Krok | Kto | Działanie |
|---|---|---|
| 1 | `nexus-agent` (konektor, `engine/token_exchange.py`) | `POST /oauth/token` w `nexus-identity`: `grant_type=urn:ietf:params:oauth:grant-type:token-exchange`, `subject_token` = token użytkownika przebiegu, `actor_token` = token klienta `nexus-agent-service`, `audience=nexus-<app>`, `scope=nexus.<app>.read\|write`, parametry `run_id`, `refs[]`, `incognito`; dla indeksowania `mode=indexed` ten sam krok wykonuje `nexus-memory` jako klient `nexus-memory-service` |
| 2 | `nexus-identity` | sprawdza plan (`nexus_plan=premium`) i zakres wewnętrzny klienta `nexus.identity.internal` (klient na liście `x-nexus-clients` trasy wymiany), następnie woła `POST /api/memory/v1/internal/grants/authorize` |
| 3 | `nexus-memory` | rozstrzyga: zgoda stała aktywna z filtrem (`standing`) albo odwołanie jawne na `.read` z obiektami wskazanymi w `context_refs` przebiegu (`explicit_ref`) — `allow`; inaczej `deny`; aplikacja poza katalogiem zgód stałych: `allow` tylko jako `explicit_ref` (Password — udział `agent-shares`, Wallet — wskazany okres lub faktura), inaczej `deny` (`grant_not_available`); zapis `delegate` w `access_log` dla każdej decyzji |
| 4 | `nexus-identity` | przy `allow` wydaje token: `aud`, `scope`, `sub`, `act` (`nexus-agent-service` albo `nexus-memory-service`), `run_id`, `grant_id` (dla `standing`), `grant_kind`, `refs` (dla `explicit_ref`), `exp − iat` = 300 s; przy `deny` — błąd wymiany, a `nexus-agent` zwraca w przebiegu 403 `wymagana-zgoda` i składa prośbę `/grant-requests` |
| 5 | aplikacja Free | weryfikuje token biblioteką `nexus-security`: `aud`, zakres, `refs` (obiekt spoza listy — 404), lista cofnięć (403 `wymagana-zgoda`); dziennik dostępu z `act.sub` prowadzi aplikacja (`docs/architecture/overview.md`, rozdział „Tokeny i zakresy”) |
| 6 | `nexus-agent` / `nexus-search` | raport użycia `POST /api/memory/v1/internal/access-log` (agent w kroku 8 `docs/architecture/agent-nexus.md`) |

### 9.5 Dziennik dostępu

| Ustalenie | Treść |
|---|---|
| Co się zapisuje | każde: `/context`, `/search`, decyzja `/grants/authorize` (`delegate`) i decyzje przy indeksowaniu, raport użycia tokenu przez `nexus-agent` i `nexus-search`, odczyt i zapis elementów przez agenta, indeksowanie obiektu aplikacji, udzielenie i cofnięcie zgody, eksport, usunięcie |
| Pola | kto (`actor_type`, `actor_id`, `service`), w jakim przebiegu (`run_id`), do czego (`app`, `scope`, `object_refs`, `item_ids`), na jakiej podstawie (`grant_id`, `grant_kind`), wynik (`allowed`/`denied`/`error`, `reason`), `request_id` |
| Kompletność | decyzję zapisuje Memory i nie da się jej pominąć: `nexus-identity` nie wyda tokenu bez wywołania `/grants/authorize`; użycie raportują `nexus-agent` i niezależnie `nexus-search`; test kroku „Pakiet nexus_memory_agent_tools” porównuje liczbę decyzji `allow` z liczbą raportów dla `run_id` |
| Nienaruszalność | tabela tylko do dopisywania (rola bez `UPDATE`/`DELETE`), partycje miesięczne |
| Relacja do `audit_log` | `access_log` to dziennik odczytów i decyzji dla użytkownika; działania nieodwracalne idą dodatkowo do `audit_log` (model `docs/adr/0013-security-and-gdpr.md`) i dalej do „Aktywności konta” w Nexus Home |
| Widok użytkownika | Nexus Home — Pamięć — „Dziennik dostępu”: oś czasu z filtrem aplikacji i przebiegu, przejście do rozmowy z `run_id`, eksport CSV |
| Retencja | 12 miesięcy (usunięcie całych partycji); przy usunięciu konta — razem z kontem |

### 9.6 Cofanie zgód

`DELETE /api/memory/v1/grants/{grant_id}` wykonuje w kolejności:

| Krok | Działanie | Czas |
|---|---|---|
| 1 | `grants.state = revoked`, `revoked_at`, `revoked_reason=user`; wpis `revoke` w `access_log`, `grant.revoked` w `audit_log`; klucz `memory:revoked_grant:<grant_id>` w Valkey | w transakcji żądania |
| 2 | od tej chwili `/grants/authorize` dla tego zakresu bez `refs` odpowiada `deny`, a `/grants/check` zwraca zakres w `missing_scopes` (odwołania jawne na `.read` nadal działają — wynikają z nowego działania użytkownika) | natychmiast |
| 3 | aplikacje Free i `nexus-search` odrzucają tokeny z tym `grant_id` (`403 wymagana-zgoda`) | ≤ 5 s (wymóg `docs/adr/0013-security-and-gdpr.md`, zagrożenie „agent czyta dane bez zgody lub po jej cofnięciu”: ≤ 60 s) |
| 4 | zdarzenie `memory.grant.revoked`; `nexus-agent` przerywa w trwających przebiegach dalsze użycie konektora tej aplikacji | ≤ 5 s |
| 5 | usunięcie punktów Qdrant filtrem `grant_id` i wierszy `sources` (kaskadowo `items` typu `app_object`) | p99 ≤ 60 s |
| 6 | tokeny wygasają (TTL) | ≤ 300 s |

Cofnięcie nie usuwa danych w samej aplikacji Free ani wyników pracy agenta zapisanych przez użytkownika w Cloud — usuwa wyłącznie to, co memory pobrało i zapamiętało na podstawie zgody. Odpowiedź trasy podaje liczbę usuniętych elementów i punktów.

### 9.7 Usuwanie i eksport

Usuwanie:

| Zakres | Trasa / zdarzenie | Skutek |
|---|---|---|
| element | `DELETE /items/{id}` | wiersz `items`, punkty Qdrant elementu; `memory.item_deleted` |
| projekt | `DELETE /projects/{id}` | projekt z elementami; `memory.project_deleted` |
| aplikacja / typ / data | `POST /deletions` (`scope`) | elementy i punkty z zakresu; dowód w `deletions`, `memory.deletion.completed`, `memory.bulk_deleted` |
| cała pamięć | `POST /deletions {scope:"all"}` | wszystkie elementy osobiste, preferencje, migawki sesji Agent SDK (`agent_session_store`), kolekcja Qdrant konta; zgody — `revoked`; `memory.wiped`; dziennik dostępu zostaje do końca retencji; elementy zapisane w przestrzeniach Workspace zostają w przestrzeniach |
| przestrzeń | `workspace.workspace.deleted` | elementy, projekty i kolekcja przestrzeni; `memory.space_deleted` |
| konto | procedura `docs/architecture/overview.md`, rozdział „Cykl życia konta”: Memory jako konsument `identity.account.deleted` (krok „każdy odbiorca usuwa dane i potwierdza”) usuwa dane i potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/memory` | wszystko łącznie z dziennikiem dostępu, zapisami sesji Agent SDK i eksportami; elementy autora w przestrzeniach wspólnych przechodzą na właściciela przestrzeni (`user_id := spaces.owner_user_id`, `meta.author_removed=true`); potwierdzenie `{"deletion_id","result":"deleted"}` (brak potwierdzenia w 24 h — ponowna publikacja zdarzenia); wpis `account.purged` w `audit_log` i metryka `nexus_memory_account_purges_total` |

Usunięcie rozmowy w `nexus-agent`: agent kasuje zapis lokalny i woła `DELETE /api/memory/v1/internal/agent-sessions/{id}` (migawki w `agent_session_store`); Memory po `agent.conversation.deleted` usuwa element `conversation`. Usunięcia są trwałe; memory nie przechowuje kopii.

Eksport — dwie drogi, ten sam kod `exporter/` i ten sam układ plików:

| Droga | Wejście | Wynik |
|---|---|---|
| eksport konta (koordynator `nexus-identity`, rozstrzygnięcie wiążące „Eksport danych”) | zdarzenie `identity.account.export_requested` z `required_parts` zawierającym `memory` | zapis strumieniowy części (ZIP) `PUT /api/identity/v1/internal/exports/{id}/parts/memory` z nagłówkiem `Repr-Digest: sha-256=…` w terminie 72 h; archiwum składa `nexus-identity` (`identity.account.export_ready`), pobranie z Nexus Home |
| eksport samodzielny (moduł Pamięć, także w stanie `retained`) | `POST /api/memory/v1/exports` | ZIP w Cloud `Nexus/Memory/Eksport/<data>.zip`; gdy brak miejsca w Cloud (Free i Personal Standard bez miejsca na taki eksport) — link pobrania ważny 7 dni (`/exports/{id}/download`); limit 1 na 24 h |

| Plik | Zawartość |
|---|---|
| `README.txt` | opis paczki i formatów |
| `projekty.json` | projekty (osobiste i z przestrzeni, w których konto jest autorem) |
| `dokumenty.jsonl` | dokumenty własne z treścią i metadanymi, bez osadzeń; obiekty aplikacji tylko jako odwołania (`app`, `external_id`) — ich treść jest w aplikacji |
| `rozmowy/<conversation_id>.json` | streszczenia rozmów z pamięci; pełna treść rozmów jest w części `agent-nexus` eksportu konta (w eksporcie samodzielnym: przez API `nexus-agent`) |
| `sesje-agenta/<sdk_session_id>.tar.zst` | ostatnia migawka każdej sesji Agent SDK z `agent_session_store` (rozmowy incognito nie mają migawek) |
| `preferencje.json` | preferencje |
| `zgody.json` | zgody z historią stanów |
| `dziennik-dostepu.csv` | dziennik dostępu z 12 miesięcy |
| `SUMY.sha256` | sumy kontrolne plików |

### 9.8 Brak pamięci w Free i utrata Premium

W Free memory nie ma najemcy, kolekcji ani przetwarzania; aplikacje Free nie renderują punktów rozszerzeń (`docs/architecture/overview.md`). Konto próbne (gość) nie ma pamięci.

Utrata Premium (zdarzenie `billing.entitlements.changed`: `previous.plan=premium` i teraz inny plan albo `active=false` po okresie karencji płatności z rozwiązania „Rozliczenia i płatności”; zmiana planu na plan bez AI). Oś czasu jest wspólna dla wszystkich usług Premium (`docs/adr/0013-security-and-gdpr.md`, rozdział „Utrata Premium — jedna oś czasu”):

| Dzień | Stan najemcy | Co działa | Co memory robi |
|---|---|---|---|
| 0 | `retained` | `/status`, lista i odczyt elementów, preferencji, zgód, dziennika, sesji Agent SDK i migawek; eksport; usuwanie (trasy „R” w tabeli 3.2) | zgody — `suspended` (`memory.grant.suspended`); zatrzymanie indeksowania; ostatnia migawka każdej sesji Agent SDK jest w `agent_session_store`; `memory.tenant.retained` — powiadomienie (rozwiązanie „Powiadomienia w ekosystemie Nexus”; e-mail i centrum powiadomień) z terminem usunięcia i odnośnikiem eksportu; `last_notice_day=0` |
| 0–90 | `retained` | jak wyżej; `/search`, `/context`, zapis — 402, `/grants/authorize` — `deny` (`premium_ended`); nowe migawki sesji Agent SDK nie powstają (przebiegi odrzucane 402 przez `nexus-agent`, `docs/adr/0013-security-and-gdpr.md`, rozdział „Utrata Premium — jedna oś czasu”) | brak przetwarzania semantycznego; dane bez zmian |
| 60 | `retained` | jak wyżej | `memory.tenant.purge_scheduled` z `days_left=30` — przypomnienie (rozwiązanie „Powiadomienia w ekosystemie Nexus”; 30 dni do usunięcia); `last_notice_day=60` |
| 76 | `retained` | jak wyżej | `memory.tenant.purge_scheduled` z `days_left=14` — przypomnienie (rozwiązanie „Powiadomienia w ekosystemie Nexus”); `last_notice_day=76` |
| 89 | `retained` | jak wyżej | `memory.tenant.purge_scheduled` z `days_left=1` — przypomnienie (rozwiązanie „Powiadomienia w ekosystemie Nexus”); `last_notice_day=89` |
| 90 | `purged` | `/status` (stan `purged`) | usunięcie tą samą funkcją co usunięcie konta, w zakresie danych usługi: kolekcja Qdrant, elementy, źródła, preferencje, zapisy sesji Agent SDK z migawkami, eksporty; zgody — `revoked` (`premium_retention_expired`); `tenant.purged` w `audit_log`; zdarzenie `memory.tenant.purged` — rozwiązanie „Powiadomienia w ekosystemie Nexus” (potwierdzenie usunięcia); dziennik dostępu zostaje do końca 12 miesięcy |
| powrót przed 90. dniem | `active` | wszystko | zgody `suspended` — `active` z powiadomieniem; indeksowanie wznawia się od kursorów |
| powrót po 90. dniu | `active` (nowy) | wszystko | pusta pamięć |

Przestrzenie pamięci Workspace: stan przestrzeni wynika z planu właściciela przestrzeni albo organizacji (`billing.entitlements.changed` z `org`); ta sama oś czasu dla najemcy `space`; eksport przestrzeni wykonuje właściciel przestrzeni. Członek usunięty z przestrzeni traci dostęp natychmiast (`workspace.member.removed`); elementy, które zapisał w przestrzeni, zostają w przestrzeni.

### 9.9 Styk z rozwiązaniem „Wyszukiwanie przekrojowe (Nexus Search)”

Uzgodnione z `docs/architecture/search.md` (krok „Wejście Premium” w plan wykonawczy `search` (poza repozytorium), decyzja „Ekstrakcja tekstu plików przesłanych wprost do pamięci” tego dokumentu):

| Sprawa | Ustalenie |
|---|---|
| Indeks pełnotekstowy danych aplikacji | wyłącznie `nexus-search`, dla Free i Premium, bez AI; memory go nie powiela |
| Indeks semantyczny danych aplikacji | wyłącznie `nexus-memory`, tylko dla aplikacji z `mode=indexed` |
| Źródło tekstu do indeksowania semantycznego | strumień `search.document.indexed` + `GET /api/search/v1/documents/{id}/text`; memory pobiera tekst tokenem delegowanym `nexus.<source>.read`, który uzyskuje wymianą w `nexus-identity` jako klient `nexus-memory-service` (decyzja `standing` w `/grants/authorize`) |
| Ekstrakcja tekstu plików przesłanych wprost do pamięci | `POST /api/search/v1/internal/extract` (jedna ekstrakcja w ekosystemie; limit 10 MB i 200 000 znaków) |
| Wyszukiwanie w Premium | `nexus-search` wywołuje `POST /api/memory/v1/search` z tokenem użytkownika i scala wyniki z pełnotekstowymi (RRF); w Free tego wywołania nie ma |
| Agent i wyszukiwanie słów kluczowych | agent wywołuje API `nexus-search` tokenem delegowanym `nexus.search.read` z wymiany w `nexus-identity` (decyzja Memory `/grants/authorize`); search zwraca tylko wyniki z aplikacji, na które użytkownik ma zgodę (`GET /api/memory/v1/internal/grants/check`), i sam raportuje każde zapytanie do `POST /api/memory/v1/internal/access-log` (`service=search`) |
| Usuwanie | `search.document.deleted` — memory usuwa punkty obiektu; cofnięcie zgody w memory nie zmienia indeksu search (należy do Free) |

### 9.10 Styk z migracją istniejącej wiedzy i rozmów (rozwiązanie „Start bez migracji danych z Nexusa 1.0”)

| Grupa klientów Nexus AI | Wiedza (`research_*`, `nexus_documents`) | Rozmowy i sesje Agent SDK |
|---|---|---|
| plan płatny odwzorowany na Premium (rozwiązanie „Cennik i lejek”) | pełna migracja (krok „Narzędzie migracji danych”) w oknie przełączenia | rozmowy — `nexus-agent`; zapisy sesji Agent SDK zostają w `nexus-agent`, migawka `migration` w `agent_session_store` (krok „Narzędzie migracji danych” w ramach kroku „Przełączenie produkcji” z plan wykonawczy `agent-nexus` (poza repozytorium)); elementy `conversation` budowane po migracji |
| bez planu Premium po przełączeniu | migracja do najemcy w stanie `retained` z dniem 0 = dzień przełączenia (90 dni na eksport albo zakup Premium; powiadomienia w dniach 0, 60, 76, 89, usunięcie w dniu 90) | jak obok, stan `retained`; rozmowy tylko do odczytu i eksportu (`docs/architecture/agent-nexus.md`) |
| konto próbne (gość) | bez migracji (dane konta próbnego znikają po 2 dniach — `usuwanie_konta.py`) | bez migracji |
| rozmowy incognito | bez migracji | bez migracji |
| administrator instalacji (`ADMIN_OWNER`) | pełna migracja do konta właściciela w Nexus Home | pełna migracja |

Wymagania memory wobec rozwiązania „Start bez migracji danych z Nexusa 1.0”: identyfikatory kont Nexus AI odwzorowane na `sub` Nexus Home przed krokiem „Narzędzie migracji danych”; pliki zaindeksowane przeniesione do Cloud przed odtworzeniem `cloud_path`; odwzorowanie `conversation_id` — `sdk_session_id` z kroku „Przełączenie produkcji” (plan wykonawczy `agent-nexus` (poza repozytorium)) przed budową migawek `migration`; kolekcja `nexus_documents` tylko do odczytu w oknie migracji; po akceptacji migracji wygaszenie `nexus_documents` i tras `/api/research/kolekcje*`, `/zrodla*`, `/notatki*`, `/szukaj`.

### 9.11 Kryteria akceptacji tematu

| Kryterium | Sprawdzenie |
|---|---|
| izolacja między użytkownikami i przestrzeniami | `tests/isolation` (kroki „API projects, items, sources”, „/search i /context”, „Przestrzenie pamięci Workspace”) i `testy-kontraktowe/izolacja` (`docs/adr/0013-security-and-gdpr.md`) zielone na przedsionku |
| cofnięcie zgody | test (a)–(g) z kroku „Indeksowanie danych aplikacji Free po zgodzie mode=indexed” zielony |
| sesje Agent SDK | `tests/agent_sessions` (krok „Migawki sesji Agent SDK”) i test wspólny z krokiem „Sesje Agent SDK i kontekst pamięci” (plan wykonawczy `agent-nexus` (poza repozytorium)): odtworzenie zapisu z migawki bajtowo zgodne, 0 migawek dla rozmów incognito |
| kompletność dziennika | test zgodności decyzji i raportów z kroku „Pakiet nexus_memory_agent_tools”; test kroku „Wejście Premium” (plan wykonawczy `search` (poza repozytorium); liczba wpisów = liczba żądań) |
| brak pamięci w Free | test: token `nexus_plan=free` na każdej trasie „P” — 402; brak kolekcji Qdrant dla konta Free; test „Free bez sieci” z kroku „Wejście Premium” (plan wykonawczy `search` (poza repozytorium)) |
| utrata Premium | test z przesuniętym zegarem z kroku „Cykl życia Premium” (powiadomienia w dniach 0, 60, 76 i 89, usunięcie w dniu 90) |
| eksport i usunięcie konta | testy kroku „Eksport”; test E2E `repozytorium/testy-e2e/usuniecie-konta.spec.ts` (procedura `nexus-identity`; po potwierdzeniu 0 wierszy konta w tabelach schematu `memory`, brak kolekcji Qdrant i katalogu `agent_session_store` konta) i `eksport.spec.ts` (`docs/adr/0013-security-and-gdpr.md`) z częścią memory |

### 9.12 Ustalenia z innymi dokumentami

| Nr | Sprawa | Ustalenie | Dokument powiązany |
|---|---|---|---|
| 1 | Przechowywanie sesji Agent SDK | zapis bieżący lokalnie w `nexus-agent`, migawka `tar.zst` po każdej turze do Memory (`POST …/agent-sessions/{id}/snapshots`), odtworzenie z migawki przy braku pliku, cofnięcie rozmowy do migawki; bez dzierżawy; rozmowy incognito bez migawek (decyzja „Zapis bieżący sesji Agent SDK lokalnie z migawkami w Memory”) | `docs/architecture/agent-nexus.md`, rozdział „Start przebiegu — kolejność wywołań”, kroki „zapis bieżący sesji Agent SDK rozmowy” i „po zakończonym przebiegu”, oraz ta sama decyzja |
| 2 | Wydawca tokenów delegowanych i sekwencja startu | wydawca `nexus-identity` na żądanie `nexus-agent` (wymiana RFC 8693, `act.sub` = `nexus-agent-service`), decyzja w Memory (`POST /api/memory/v1/internal/grants/authorize`); `/grants/check` w kroku 1a przed przyjęciem przebiegu; `/context` składa wyłącznie pamięć, obiekty aplikacji pobierają konektory (decyzje „Memory jedynym wystawcą zgód i punktem decyzji”, „Agent woła GET /api/memory/v1/context przy starcie każdego przebiegu”, „GET /api/memory/v1/internal/grants/check jest krokiem przyjęcia przebiegu”) | `docs/architecture/overview.md`, rozdział „Tokeny i zakresy”; `docs/architecture/identity.md` (zgłoszenie „wymiana tokenu RFC 8693”) |
| 3 | Nazwy narzędzi | `index_documents`, `search_documents`, `knowledge_save`, `knowledge_notes`, `knowledge_read` — 5 narzędzi, nazwy i schematy wejścia bez zmian (decyzja „Narzędzia pamięci: index_documents, search_documents, knowledge_save, knowledge_notes, knowledge_read”) | `docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe” |
| 4 | Punkt wejścia pakietu narzędzi | `nexus_agent.tools` | `docs/architecture/agent-nexus.md`, decyzje „Narzędzia mają właściciela kodu” i „Punkty wejścia pakietów” |
| 5 | Usunięcie konta | Memory jako konsument `identity.account.deleted` usuwa dane i potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/memory` (decyzja „Usunięcie konta: Memory jest konsumentem identity.account.deleted”) | `docs/architecture/overview.md`, rozdział „Cykl życia konta” i załącznik „Usunięcie konta i eksport danych”; `docs/architecture/identity.md` (zgłoszenie „moduł deletion/”) |
| 6 | Powiadomienia po utracie Premium | dni 0, 60, 76, 89, usunięcie w dniu 90; `tenants.last_notice_day`, `memory.tenant.purge_scheduled` z `days_left` 30, 14, 1 (decyzja „Okres przechowania po utracie Premium: 90 dni”) | `docs/adr/0013-security-and-gdpr.md`, rozdział „Utrata Premium — jedna oś czasu” |
| 7 | Miejsce ustawień głosu | ustawienia aplikacji `ai` w Nexus Home; `memory.preferences (ai, *)` tylko dla preferencji zapisywanych przez agenta (decyzja „Ustawienia głosu i rozmowy głosowej jako ustawienie aplikacji ai”) | `docs/architecture/ai.md`, decyzja „Ustawienia rozmowy głosowej jako ustawienie aplikacji ai”; `docs/architecture/audio.md` (zgłoszenie dotyczące głosu) |
| 8 | Password i Wallet | poza katalogiem zgód stałych; dostęp agenta wyłącznie jako odwołanie jawne do obiektu wskazanego w punkcie (Password — udział `agent-shares`, Wallet — okres transakcji albo faktura) (decyzja „Password i Wallet poza katalogiem zgód stałych”) | `docs/architecture/agent-nexus.md`, rozdział „Katalog działań Agenta w aplikacjach Free” i decyzja „Password i Wallet poza katalogiem zgód stałych”; `docs/architecture/password.md`, `docs/architecture/wallet.md` (punkty Premium) |
| 9 | Przestrzenie pamięci Workspace | `spaces`, `space_members`, `memory_space_id` (decyzja „Przestrzenie pamięci Workspace jako osobny rodzaj najemcy”) | `docs/architecture/workspace.md` (zgłoszenie „bez zmian względem wersji 2”) |
| 10 | Postać 403 | jeden typ `wymagana-zgoda` (decyzja „Jedna postać 403: typ wymagana-zgoda”) | `docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)” |
| 11 | RLS, `audit_log`, punkty zdrowia | decyzje „RLS przez nexus_security.isolation” i „Punkty zdrowia na porcie HTTP, metryki na porcie wewnętrznym”; katalog działań uzupełniony o `account.purged`, `tenant.purged` | `docs/adr/0013-security-and-gdpr.md`, rozdział „audit_log działań nieodwracalnych” (zgłoszenia o katalogu działań i o `app.space_ids`) |

Zgłoszenia do innych dokumentów (kroki po drugiej stronie):

| Id | Adresat | Krok adresata | Treść zmiany | Kryterium maszynowe | Nakład (od, do ich planów) |
|---|---|---|---|---|---|
| Sesje Agent SDK i kontekst pamięci | `docs/architecture/agent-nexus.md` `agent-nexus` | kroki „Sesje Agent SDK i kontekst pamięci”, „Przełączenie produkcji” | migawki: (1) `sdk_session_id` nadawany przez `nexus-agent`; (2) trasa `POST /api/agent/v1/conversations/{id}/restore {snapshot_id}` wysyłająca najpierw migawkę `before_restore`, potem pobierająca wskazaną migawkę; (3) w kroku „Przełączenie produkcji” odwzorowanie `conversation_id` — `sdk_session_id` dla kroku „Narzędzie migracji danych” | test: `restore` — następny przebieg wznawia z wybranej migawki (SHA-256 równy); usunięcie pliku lokalnego — odtworzenie z migawki | 0 (w zakresie kroku „Sesje Agent SDK i kontekst pamięci”) |
| Sprawdzenie zgód przed przyjęciem rozmowy | `docs/architecture/agent-nexus.md` `agent-nexus` | kroki „API v1 rozmów i przebiegów”, „Rejestracja działań Agenta dla deklaracji aplikacji Free i Nexus Home” | `/grants/check` w kroku „sprawdzenie zgód przed przyjęciem” (przyjęte w `docs/architecture/agent-nexus.md`, rozdział „Start przebiegu — kolejność wywołań”) | E2E: punkt `mail.compose.draft_assist` bez zgody `.write` — 403 `wymagana-zgoda` z polem `consent`; atrapa Memory liczy 1 wywołanie `/grants/check` na przyjęcie przebiegu | 0 |
| Konektory danych aplikacji Free | `docs/architecture/agent-nexus.md` `agent-nexus` | krok „Konektory danych aplikacji Free” | konektory z wymianą w `nexus-identity` (decyzja `/grants/authorize`), raporty `POST /api/memory/v1/internal/access-log` | test kroku „Pakiet nexus_memory_agent_tools”: liczba decyzji `allow` = liczba raportów dla `run_id` | 0 |
| Rejestr narzędzi pamięci | `docs/architecture/agent-nexus.md` `agent-nexus` | krok „Rejestr narzędzi z pakietów składników” | rejestr ładuje `nexus_memory_agent_tools` punktem wejścia `nexus_agent.tools`, 5 narzędzi o nazwach bez zmian; `ToolContext` niesie token `aud=nexus-memory` przebiegu i flagę `incognito` | `GET /api/agent/v1/tools` zawiera 5 nazw z pakietu `memory` | 0 |
| Konektor password tylko dla udziałów agenta | `docs/architecture/agent-nexus.md` `agent-nexus` | kroki „Konektory danych aplikacji Free”, „Rejestracja działań Agenta dla deklaracji aplikacji Free i Nexus Home” | konektor `password` wyłącznie dla udziałów `agent-shares`, konektor `wallet` wyłącznie do odczytu, oba tylko z `grant_kind=explicit_ref` (przyjęte w `docs/architecture/agent-nexus.md`, decyzja „Password i Wallet poza katalogiem zgód stałych”) | E2E: 0 wymian `standing` z `audience` `nexus-password` i `nexus-wallet` | 0 |
| Wymiana tokenu z kontrolą zgód | `docs/architecture/identity.md` `tozsamosc` | krok „Wymiana tokenu RFC 8693” | przed wydaniem tokenu `nexus.<app>.read\|write` w imieniu użytkownika wywołanie `POST /api/memory/v1/internal/grants/authorize`; oświadczenia `run_id`, `grant_id`, `grant_kind`, `refs`, `incognito`; TTL 300 s; Memory niedostępne — odmowa wymiany | test: wymiana bez zgody — odmowa i 0 tokenów; z odwołaniem jawnym — token z `refs` i `exp − iat = 300`; liczba tokenów `nexus.<app>.*` = `nexus_memory_grant_decisions_total{decision="allow"}` | 3 |
| Odbiorca usunięcia konta memory | `docs/architecture/identity.md` `tozsamosc` (`docs/architecture/overview.md`, rozdział „Cykl życia konta”) | moduł `deletion/` | wpis `memory` w `deletion_consumers` (faza 1, `required=true`; potwierdzenie przez `receipts/memory`) | test E2E `usuniecie-konta.spec.ts`: potwierdzenie `memory` w `deletion_receipts`, 0 wierszy konta w schemacie `memory` | 0 (w ramach A.8) |
| Folder w Cloud i przestrzeń pamięci w Workspace | `docs/architecture/workspace.md` `workspace` | krok „Folder w Cloud i przestrzeń pamięci w Memory przy zakładaniu” | bez zmian względem wersji 2 | kryterium tego kroku bez zmian | 0 |
| Preferencja głosu w audio | `docs/architecture/audio.md` `audio` | krok „Wsparcie przełączenia trybu głosowego i dyktowania Nexus AI”, ustalenie „Miejsce preferencji glos”, decyzja o migracji głosu w `docs/architecture/audio.md`, model danych `audio` | głos domyślny użytkownika czytany z ustawień aplikacji `ai` w Nexus Home (`GET /api/home/v1/internal/accounts/{sub}/apps/ai/settings`, `docs/architecture/ai.md`, decyzja „Ustawienia rozmowy głosowej jako ustawienie aplikacji ai”), nie z `memory.preferences`; zależność kroku „Wsparcie przełączenia trybu głosowego i dyktowania Nexus AI” od kroku „Narzędzie migracji danych” zastąpiona zależnością od kroku „Przekazanie danych do migracji” (`docs/architecture/ai.md`; migracja `glos` do Nexus Home) i od `home` (ustawienia aplikacji, `docs/architecture/home.md`, krok „Ustawienia aplikacji”); tabela `legacy_ids` adresowana do kroku „Przekazanie danych do migracji” w `docs/architecture/ai.md`; kryterium E2E `glos.spec.ts`: „odpowiedź czytana głosem z ustawień aplikacji `ai` w Nexus Home” | test: zmiana głosu w ustawieniach Nexus Home — następne `POST /api/audio/v1/speech` z nowym `voice` (zgodnie z `docs/architecture/ai.md` `glos.spec.ts` / ustawienia); `rg -c 'memory.preferences' nexus-audio/` = 0 | 0,5 |
| Potwierdzenie ustawień głosu w ai | `docs/architecture/ai.md` `ai` | — | potwierdzenie: decyzja „Ustawienia rozmowy głosowej jako ustawienie aplikacji ai” oraz wymaganie agenta o ustawieniach głosu przyjęte bez zmian; typy `context_refs` `memory` w postaci `docs/architecture/agent-nexus.md` `{app:"memory", type:"project"\|"item", id}` | brak nowego kryterium | 0 |
| Kody błędów zgód w bezpieczeństwie | `docs/adr/0013-security-and-gdpr.md` | rozdział „OWASP ASVS 5.0 poziom 2”, pkt 2 | tabela kodów: 403 `wymagana-zgoda` (brak zgody oraz zgoda cofnięta po wydaniu tokenu), 422 `walidacja` z `grant_not_available` | test kontraktowy kodów obejmuje trzy przypadki | 0 |
| Katalog działań pamięci w bezpieczeństwie | `docs/adr/0013-security-and-gdpr.md` | rozdz. 7.3, 9.5 (bez pewnego źródła — pozostawione, patrz raport) | katalog działań `memory` rozszerzony o `memory.project_deleted`, `memory.bulk_deleted`, `memory.space_deleted`, `account.purged`, `agent_session.snapshot_restored`, `export.prepared`; tabela 9.4 wiersz `memory`: „zapisy sesji Agent SDK z migawkami” obejmuje `agent_session_store`; w kroku 4 elementy autora w przestrzeniach wspólnych przechodzą na właściciela przestrzeni | `sprawdz-rejestr.py` zna działania `memory` | 0 |
| Pakiet nexus-security | `docs/adr/0013-security-and-gdpr.md` / `platforma` | krok „Pakiet nexus-security / @nexus/security” | bez zmian względem wersji 2 (`app.space_ids`, lista cofnięć w `nexus-security`) | test biblioteki: token z cofniętym `grant_id` — 403 `wymagana-zgoda`; brak Valkey — 503 | 1 |

## 10. Bezpieczeństwo i dane osobowe — wymagania `docs/adr/0013-security-and-gdpr.md` dla składnika

Wymagania z opracowania „Bezpieczeństwo i RODO ekosystemu Nexus” (`docs/adr/0013-security-and-gdpr.md`), odfiltrowane do wierszy dotyczących składnika. Zasady wspólne dla wszystkich usług (izolacja kont, `audit_log`, retencja, procedura usunięcia konta i eksportu) — `docs/architecture/overview.md`, załącznik „Kontrakty wspólne — treść pełna”, i `docs/adr/0013-security-and-gdpr.md`.

### 10.1 Model zagrożeń STRIDE (`docs/adr/0013-security-and-gdpr.md`, rozdział „Model zagrożeń STRIDE”)

| Nr | Granica | S/T/R/I/D/E | Zagrożenie | Przeciwdziałanie | Składnik odpowiedzialny | Sprawdzenie | Audyt |
|---|---|---|---|---|---|---|---|
| 13 | serwer Caddy — aplikacje Free (granica zaufania, `docs/adr/0013-security-and-gdpr.md`) | I | wektory wiedzy dostępne dla każdego procesu hosta | klucz API Qdranta, token JWT na kolekcję etapu, `owner_id` obowiązkowy w filtrze | `memory`, `platforma` | `curl http://127.0.0.1:<port>/collections` bez klucza — 401; `KnowledgeBase.search` bez właściciela — `TypeError` | audyt 06: „Qdrant bez klucza, wspólny dla etapów”, „domyślny właściciel otwiera dostęp” |
| 14 | serwer Caddy — aplikacje Free (granica zaufania, `docs/adr/0013-security-and-gdpr.md`) | I | dane usuniętego pliku zostają w miniaturach, indeksie, wynikach | jedna funkcja usuwania pliku per magazyn; zdarzenie `cloud.file.deleted` konsumowane przez `memory`, `search`, `photos` | `cloud`, `memory`, `search`, `photos` | test: plik zaindeksowany — usunięcie — po 60 s brak miniatury, 0 trafień w `memory` i `search` | audyt 06: „usunięty plik zostaje w bazie wiedzy”, „wyniki agenta poza limitem przestrzeni” |
| 19 | Agent Nexus — dane aplikacji (granica zaufania, `docs/adr/0013-security-and-gdpr.md`) | I | agent czyta dane aplikacji bez zgody lub po jej cofnięciu | token przebiegu z zakresami wyłącznie z aktywnych zgód w `nexus-memory`; cofnięcie zgody (`memory.grant.revoked`) unieważnia tokeny przebiegów w ≤ 60 s; dziennik dostępu agenta widoczny dla użytkownika | `memory`, `agent-nexus`, aplikacje Free | test: cofnięcie `nexus.mail.read` — kolejne wywołanie API poczty z tokenem przebiegu — 403 `wymagana-zgoda` (kod jak w `docs/architecture/agent-nexus.md`, krok „Konektory danych aplikacji Free”, i `docs/architecture/agents.md`, rozdział „Profil agenta specjalistycznego”) | — |
| 20 | Agent Nexus — dane aplikacji (granica zaufania, `docs/adr/0013-security-and-gdpr.md`) | R | użytkownik nie wie, co agent przeczytał | wpis dziennika dostępu (aplikacja, obiekt, czas, `run_id`) i `audit_log` dla zapisów | `memory` | test: każde wywołanie z tokenem przebiegu tworzy wpis dostępu | — |

### 10.2 Katalog działań rejestrowanych (minimum) (`docs/adr/0013-security-and-gdpr.md`, rozdział „Katalog działań rejestrowanych (minimum)”)

| Składnik | `action` |
|---|---|
| `memory` | `grant.created`, `grant.revoked`, `memory.item_deleted`, `memory.wiped`, `tenant.purged` |

### 10.3 Retencja danych na składnik (`docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych”)

| Składnik | Dane | Okres | Mechanizm / podstawa |
|---|---|---|---|
| `memory` | elementy pamięci, osadzenia, migawki sesji Agent SDK | do usunięcia przez użytkownika; po utracie Premium 90 dni tylko do odczytu i eksportu (stan `retained`), potem usunięcie; powiadomienia w dniu 0, 60, 76 i 89 (`docs/adr/0013-security-and-gdpr.md`, rozdział „Utrata Premium — jedna oś czasu”; decyzja „Okres przechowania po utracie Premium: 90 dni”) | krok „Cykl życia Premium” |
| `memory` | dziennik dostępu agenta | 12 miesięcy (nowe) | rozliczalność |

### 10.4 Utrata Premium — jedna oś czasu dla wszystkich usług Premium (`docs/adr/0013-security-and-gdpr.md`, rozdział „Utrata Premium — jedna oś czasu”)

| Dzień | Stan | Powiadomienie (opracowanie „Powiadomienia w ekosystemie Nexus”, `docs/adr/0007-notifications.md`) | Dotyczy |
|---|---|---|---|
| 0 | dane tylko do odczytu, eksport i usuwanie dostępne; przetwarzanie zatrzymane (indeksowanie, automatyzacje `paused`/`plan_inactive`, przebiegi odrzucane 402); publikacje Builder wycofane po karencji z opracowania „Cennik i lejek” (`docs/adr/0014-pricing-and-funnel.md`), instancje `suspended` | e-mail i centrum powiadomień: termin usunięcia, odnośnik do eksportu | `memory`, `agents`, `agent-nexus`, `builder`, `workspace`, `studio`, `video`, `audio`, `ai` |

### 10.5 Kontrakt prywatności — trasy i zdarzenia na składnik (`docs/adr/0013-security-and-gdpr.md`, rozdział „Co usuwa każdy odbiorca”)

| Trasa / zdarzenie | Wołający | Odpowiedź |
|---|---|---|
| `POST /api/<id>/v1/internal/accounts/{sub}/stop-runs` | `nexus-identity` (krok „stop-runs” procedury z `docs/architecture/overview.md`, rozdział „Cykl życia konta”) | tylko `agent-nexus` i `agents` |
| zdarzenie `identity.account.deleted` — `POST /api/identity/v1/internal/deletions/{sub}/receipts/<id>` | każdy składnik jako konsument (krok „każdy odbiorca usuwa dane i potwierdza”) | potwierdzenie `{"deletion_id","result":"deleted"}` |

| Składnik | Odbiorca usunięcia | usuwa (konsument `identity.account.deleted`) | `stop-runs` | Część eksportu (zawartość, formaty) | Trasa użytkownika w opracowaniu (zostaje) | Potwierdzenie informacyjne |
|---|---|---|---|---|---|---|
| `memory` | faza 1 | najemca, kolekcja Qdrant, elementy, źródła, preferencje, zgody, dziennik dostępu, zapisy sesji Agent SDK z migawkami, eksporty; potwierdzenie `receipts/memory` | — | paczka z rozdziału „Usuwanie i eksport” bez osadzeń (ZIP, `parts/memory`) | `POST /api/memory/v1/exports`, `POST /api/memory/v1/deletions` (rozdział „Trasy /api/memory/v1”) | — |

### 10.6 Obowiązek informacyjny o dostawcy modelu w Premium (`docs/adr/0013-security-and-gdpr.md`, rozdział „Obowiązek informacyjny o dostawcy modelu (Premium)”)

| Nr | Wymaganie | Miejsce | Składnik |
|---|---|---|---|
| 3 | Przy pierwszym uruchomieniu Agenta Nexus i przy pierwszym udzieleniu zgody na dane aplikacji (na przykład `nexus.mail.read`): krótka informacja, które dane z tej aplikacji trafią do modelu przy użyciu | dialog w powłoce Nexus Home, punkt rozszerzenia aplikacji | `agent-nexus`, `memory` |
| 4 | Stała informacja w ustawieniach Premium i w panelu Memory: dostawca, zakres, odnośnik do dziennika dostępu agenta | Nexus Home „Dane i prywatność” | `home`, `memory` |

### 10.7 Rejestr czynności — nowy układ (`docs/adr/0013-security-and-gdpr.md`, rozdział „Rejestr czynności”)

| Czynność (dziś) | Nowa czynność | Składnik | Zmiana |
|---|---|---|---|
| — | **nowe**: Pamięć agenta i zgody dostępu | `memory` | dziennik dostępu |

### 10.8 Naprawy z audytu 06 przypisane do składników (`docs/adr/0013-security-and-gdpr.md`, rozdział „Naprawy z audytu 06”)

| Audyt | Błąd (skrót) | Waga po weryf. | Składnik docelowy | Kryterium ukończenia w składniku (maszynowe) |
|---|---|---|---|---|
| audyt 06 | usunięty plik zostaje w bazie wiedzy | ŚREDNI | `memory`, `search` (konsumenci `cloud.file.deleted`) | test: plik zaindeksowany — usunięcie — 0 trafień w ≤ 60 s; niedostępny Qdrant — 503 i plik zostaje |
| audyt 06 | Qdrant bez klucza, wspólny dla etapów | WYSOKI | `memory`, `platforma` | `curl …/collections` bez klucza — 401; token przedsionka bez dostępu do kolekcji produkcji (403) |
| audyt 06 | brak limitów w pozostałych usługach | NISKI | `platforma` (+ `cloud`, `memory` dla swoich jednostek) | `systemctl show` każdej jednostki: `MemoryMax`, `TasksMax` ≠ `infinity` (test szablonów) |
| audyt 06 | domyślny właściciel otwiera dostęp | NISKI | `agent-nexus`, `memory`, `cloud` | kontekst narzędzi bez właściciela nie powstaje (wymaganie z `docs/adr/0013-security-and-gdpr.md`); `search` bez właściciela — `TypeError` |

| Punkty audytu | Krok realizujący | Opracowanie |
|---|---|---|
| audyt 06: „usunięty plik zostaje w bazie wiedzy”, „Qdrant bez klucza, wspólny dla etapów” (część Memory) | krok „Eksport”, kroki Qdrant `docs/architecture/memory.md` | `docs/architecture/memory.md` |

## 11. Obserwowalność — standard `docs/adr/0012-observability.md` dla składnika

Wymagania z opracowania „Obserwowalność ekosystemu Nexus” (`docs/adr/0012-observability.md`), odfiltrowane do wierszy dotyczących składnika; porty metryk według rozdziału „Porty i procesy składnika”, punkty gotowości `/health/live` i `/health/ready` na porcie HTTP, `/metrics` na porcie wewnętrznym (rozstrzygnięcie wiążące „Kontrola stanu i metryki”).

### 11.1 Rejestr składników, procesów, typów i portów metryk (`docs/adr/0012-observability.md`, rozdział „Rejestr składników, procesów, typów i portów metryk”)

| `n` | Id | Repozytorium | Prefiks metryk | Procesy (jednostka) — typ — port metryk produkcji | Pulpit |
|---|---|---|---|---|---|
| 19 | `memory` | `nexus-memory` | `nexus_memory_` | `danaco-nexus-memory` — API — 9391; `danaco-nexus-memory-worker` (indeksowanie, czyszczenie po cofnięciu zgody, eksport, cykl życia) — worker + zdarzenia — 9393 | Memory |

### 11.2 Metryki procesów usług Premium (zgodność z opracowaniami `docs/architecture/ai.md`–`docs/architecture/video.md`) (`docs/adr/0012-observability.md`, rozdział „Metryki procesów usług Premium (zgodność z architekturami usług Premium)”)

| Składnik | Proces — port | Metryki własne z opracowania (zachowane) | Dopisane przez standard obserwowalności (opracowanie „Obserwowalność ekosystemu Nexus”, `docs/adr/0012-observability.md`) | Zmiana w opracowaniu |
|---|---|---|---|---|
| `memory` | API — 9391 | `context_build_duration_seconds{source_app}`, `context_chars{block_type}`, `search_duration_seconds{scope}`, `grants_active{app,mode}`, `access_total{operation,result,app}`, `tenants{state}`, `qdrant_collections` | zestaw API | — |
| `memory` | worker `danaco-nexus-memory-worker` — 9393 | `index_queue_lag_seconds{app}`, `index_chunks_total{kind,result}`, `embedding_duration_seconds`, `revocation_purge_duration_seconds{app}`, `agent_session_store_bytes` | zestaw worker (`jobs_total{kind}` dla `index`, `purge`, `export`, `lifecycle`; `last_success_timestamp_seconds{kind}`), zestaw zdarzenia (konsument zdarzeń aplikacji Free i `identity.account.deleted`) | podział procesów w rozdziale „Obserwowalność” |

### 11.3 Metryki Agenta Nexus — jedna lista uzgodniona z `docs/architecture/agent-nexus.md`, rozdział „Obserwowalność” (`docs/adr/0012-observability.md`, rozdział „Metryki Agenta Nexus”)

| Lp. | Metryka | Rodzaj | Etykiety | Proces (port prod. / przedsionek) | Grupa | Zmiana wobec `docs/architecture/agent-nexus.md` |
|---|---|---|---|---|---|---|
| 2 | `nexus_agent_dependency_up` | gauge | `dependency` (`postgres`, `valkey`, `bwrap`, `seccomp`, `memory`, `billing`, `agents`) | API i worker | wspólne | — |

### 11.4 SLO (`docs/adr/0012-observability.md`, rozdział „SLO”)

| Usługa | Wskaźnik (SLI) | Cel | Budżet błędów (30 dni) | Źródło metryki |
|---|---|---|---|---|
| API usług Premium (`ai`, `memory`, `workspace`, `builder`, `studio`, `video`, `audio`, `agents`, API `nexus-agent`) | odsetek odpowiedzi nie-5xx | 99,5% | 3 h 36 min | `nexus_<x>_http_requests_total` |
| Nexus Memory | `/context` p95 (`docs/architecture/memory.md`, rozdział „Obserwowalność”) | < 500 ms | — | `nexus_memory_http_request_duration_seconds{route=~".*/context"}` |
| Nexus Memory | opóźnienie indeksowania danych aplikacji p95 | < 5 min | — | `nexus_memory_index_queue_lag_seconds` |

### 11.5 Alerty (`docs/adr/0012-observability.md`, rozdział „Alerty”)

| Alert | Wyrażenie / próg | Czas trwania | Ważność | Adresat |
|---|---|---|---|---|
| `MemoryIndexLag` | `nexus_memory_index_queue_lag_seconds > 300` | 15 min | ostrzeżenie | raport zbiorczy |
| `MemoryRevocationPurgeSlow` | p99 `nexus_memory_revocation_purge_duration_seconds` > 60 s | 15 min | krytyczny (zgoda cofnięta, dane nadal dostępne agentowi) | `danaco-powiadom@` |

## 12. Rejestr decyzji

| Nr | Decyzja | Uzasadnienie | Odwracalna |
|---|---|---|---|
| D-01 | Kolekcja Qdrant per najemca (`memory_user_<hex>_minilm384`, `memory_space_<hex>_minilm384`) z aliasem | wymaganie zadania; dziś jedyną granicą jest pole `owner_id` w ładunku wspólnej kolekcji (`knowledge.py:107–110`), a indeksu na `owner_id` brak — błąd jednego filtra ujawnia cudze fragmenty; alias pozwala zmienić model bez przerwy; zmiana po weryfikacji: najemca `org` zastąpiony najemcą `space` (decyzja „Przestrzenie pamięci Workspace jako osobny rodzaj najemcy”) | tak |
| D-02 | Próg 5000 kolekcji na węzeł — kolekcja wspólna z `tenant_id` jako `is_tenant=true` | koszt wielu kolekcji w Qdrant; warunek: wersja serwera ≥ 1.11 (do sprawdzenia) | tak |
| D-03 | Druga granica izolacji: RLS w PostgreSQL | ten sam wzorzec dwóch niezależnych granic co `api/modules/research.py:520–525`; realizacja według decyzji „RLS przez nexus_security.isolation” | tak |
| D-04 | Model osadzeń bez zmian (`paraphrase-multilingual-MiniLM-L12-v2`, 384) w pierwszym wydaniu | migracja punktów bez ponownego liczenia wektorów; zmiana modelu później przez alias | tak |
| D-05 | Preferencje interfejsu (`motyw`, `ograniczony_ruch`, `wysylka`, `modul_startowy`) i — od wersji 3 — `glos` przechodzą do `nexus-home`, nie do memory; do memory tylko preferencje agenta i usług Premium zapisywane w rozmowie | Free nie ma pamięci, a motyw i wysyłka muszą działać w Free; pierwotny podział przypisywał `preferencje.ts` do `memory` | tak |
| D-06 | Memory jest jedynym wystawcą zgód i punktem decyzji dla każdego tokenu delegowanego: `nexus-identity` przed wymianą RFC 8693 (o którą prosi `nexus-agent`, a przy indeksowaniu `nexus-memory`) woła `POST /api/memory/v1/internal/grants/authorize`; TTL tokenu 300 s; cofnięcie skuteczne przez listę cofnięć w Valkey (≤ 5 s). | token wymienia usługa, która go używa (`act.sub` = `nexus-agent-service`), więc aplikacja Free widzi w dzienniku rzeczywistego wykonawcę; decyzja i dziennik `delegate` pozostają w jednym miejscu, bo `nexus-identity` nie wyda tokenu bez `allow`; do czasu listy cofnięć w `nexus-security` TTL 60 s (wymóg `docs/adr/0013-security-and-gdpr.md`, zagrożenie „agent czyta dane bez zgody lub po jej cofnięciu”) | tak |
| D-07 | (zmienione 2026-10-04) Password i Wallet poza katalogiem zgód stałych i bez indeksowania; `/grants/authorize` wydaje dla nich wyłącznie `allow` z `grant_kind=explicit_ref` na obiekt wskazany w punkcie rozszerzenia: Password — udział `agent-shares` utworzony przez użytkownika (`nexus.password.agent_shares`), Wallet — transakcje okresu albo faktura (`nexus.wallet.read`); `password.audit.explain` działa na licznikach z `data` slotu bez tokenu; historia przeglądania Nexus One poza katalogiem | deklaracje punktów Password i Wallet (`docs/architecture/password.md`, `docs/architecture/wallet.md`) i `docs/architecture/agent-nexus.md` (decyzja „Password i Wallet poza katalogiem zgód stałych”); hasła, notatki sejfu i dane kart nie trafiają do modelu; użytkownik wskazuje każdy obiekt sam | tak |
| D-08 | Indeksowanie semantyczne danych aplikacji ze strumienia `nexus-search`, ścieżka zapasowa ze zdarzeń aplikacji | jedna ekstrakcja tekstu w ekosystemie; uzgodnione z `docs/architecture/search.md` (krok „Wejście Premium” w plan wykonawczy `search` (poza repozytorium)) | tak |
| D-09 | Odwołanie jawne z punktu rozszerzenia (`context_refs`) jest jednorazową zgodą na odczyt wskazanych obiektów; zakresy `.write` punktu wymagają zgody stałej | działanie użytkownika wskazuje obiekt jednoznacznie; bez tego każdy przycisk „Zapytaj Agenta” wymagałby osobnej zgody stałej; zapis ma skutki wobec danych, więc wymaga świadomej zgody | tak |
| D-10 | `zaznaczenia.py` i `dopiski.py` nie przechodzą do memory, tylko do `nexus-agent` (stan przebiegu); prośba o zaznaczenie w części wycinania także do `studio` | to krótkotrwały stan trwającego przebiegu (pliki JSON z czasem 600 s, `Message.meta["w_locie"]`), nie pamięć; zgodne z `docs/architecture/agent-nexus.md` (`agent.interactions`, `messages.delivery_state`) | tak |
| D-11 | Memory ma własny proces roboczy (indeksowanie, eksport, czyszczenie) zamiast zadań `nexus-agent` | odstępstwo od `docs/architecture/overview.md` („zadania w tle wyłącznie jako zadania nexus-agent”): indeksowanie nie wywołuje modeli językowych ani programów serwera, a musi działać także w stanie `retained` (eksport, usuwanie), gdy przebiegi agenta są niedostępne | tak |
| D-12 | Zapis bieżący sesji Agent SDK prowadzi `nexus-agent` lokalnie (`docs/architecture/agent-nexus.md`, decyzja „Zapis bieżący sesji Agent SDK zostaje w lokalnym systemie plików `nexus-agent`, migawki w Memory”); Memory przechowuje migawki `tar.zst` po każdej turze (`turn_end`), przed cofnięciem (`before_restore`) i z migracji (`migration`), z deduplikacją po SHA-256, odtworzeniem przy braku pliku lokalnego i cofnięciem rozmowy; rozmowy incognito bez migawek. | brak wywołań Memory na ścieżce startu przebiegu (poza odtworzeniem po utracie pliku); równoległy zapis wyklucza blokada rozmowy w kolejce `nexus-agent`; migawki, eksport i usuwanie pozostają w jednym miejscu z resztą danych konta | tak |
| D-13 | Migawki sesji Agent SDK budowane od nowa (w kodzie nie istnieją); 20 ostatnich + dzienne z 30 dni; deduplikacja po SHA-256 | funkcja produktu (cofnięcie rozmowy do wcześniejszej tury, odtworzenie po uszkodzeniu zapisu); nie są kopią zapasową i podlegają usuwaniu jak pozostałe dane | tak |
| D-14 | Okres przechowania po utracie Premium: 90 dni; powiadomienia w dniach 0 (z odnośnikiem eksportu), 60, 76 i 89; usunięcie w dniu 90; ten sam okres dla klientów Nexus AI bez Premium po przełączeniu (rozwiązanie „Start bez migracji danych z Nexusa 1.0”). Oś zgodna z `docs/adr/0013-security-and-gdpr.md`, rozdział „Utrata Premium — jedna oś czasu” | czas na eksport i powrót bez utraty danych; jedna oś czasu dla wszystkich usług Premium (`docs/adr/0013-security-and-gdpr.md`, rozdział „Utrata Premium — jedna oś czasu”); do akceptacji właściciela i rozwiązania „Bezpieczeństwo i RODO ekosystemu Nexus” (dokumenty prawne) | tak, do dnia czyszczenia |
| D-15 | W stanie `retained` działają odczyt, eksport i usuwanie, nie działa wyszukiwanie semantyczne ani kontekst | Free bez AI: wyszukiwanie semantyczne korzysta z modelu osadzeń; przeglądanie i eksport własnych danych nie są AI i są wymagane przez RODO (art. 15, 20) | tak |
| D-16 | Dziennik dostępu: 12 miesięcy, zostaje po usunięciu pamięci do końca retencji, znika z kontem | rozliczalność (RODO art. 5 ust. 2) wobec użytkownika; zgodne z `docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych” | tak |
| D-17 | Eksport samodzielny do Cloud albo link pobrania 7 dni, gdy brak miejsca; eksport konta przez `nexus-identity` (`identity.account.export_requested`, część `parts/memory`) | Free nie ma miejsca w Cloud, a eksport pamięci po utracie planu z AI bywa duży; eksport konta składa jedno archiwum (rozstrzygnięcie wiążące „Eksport danych”) | tak |
| D-18 | Wysłanie poczty i wiadomości czatu przez agenta zawsze z potwierdzeniem w rozmowie, także przy zgodzie `.write` | działanie nieodwracalne wobec osób trzecich; potwierdzenie egzekwuje `nexus-agent` (`docs/architecture/agent-nexus.md`: zapis jako propozycja) | tak |
| D-19 | Narzędzia pamięci: `index_documents`, `search_documents`, `knowledge_save`, `knowledge_notes`, `knowledge_read` — nazwy i schematy bez zmian; kod w repozytorium `nexus-memory` (pakiet `nexus_memory_agent_tools`, cienki klient API, punkt wejścia `nexus_agent.tools`), wykonanie i rejestr w `nexus-agent`. | stabilny prefiks pamięci podręcznej promptu (`ToolRegistry` sortuje po nazwie), brak kosztu odbudowy pamięci podręcznej; właściciel kodu narzędzia = właściciel API (`docs/architecture/agent-nexus.md`, decyzja „Narzędzia mają właściciela kodu (składnik) i jedno miejsce wykonania (`nexus-agent`)”) | tak |
| D-20 | Przestrzenie pamięci Workspace (`spaces`, `space_members`, `memory_space_id`) jako osobny rodzaj najemcy; przestrzeń zespołu `team` pełni rolę pamięci organizacji; dostęp członków z członkostwa w `nexus-workspace`, nie ze zgód. | `docs/architecture/workspace.md` wymaga `memory_space_id`, `GET /api/memory/v1/spaces/{id}` i reakcji na skład przestrzeni; przestrzenie `project` mogą nie mieć organizacji, więc granica „organizacja” była za szeroka albo za wąska; pamięć wspólna to dane, które członek i tak widzi w przestrzeni | tak |
| D-21 | Jedna postać 403: typ `wymagana-zgoda` z polami `scopes` (+ `denied_refs`), `consent`, `consent_url` — dla braku zgody i dla zgody cofniętej po wydaniu tokenu (rozstrzygnięcie wiążące „Błędy HTTP”); zakres poza katalogiem — 422 `walidacja` z `errors[].code = grant_not_available`. | zgodność z `docs/architecture/agent-nexus.md`, decyzja „Brak zgody na zakres aplikacji — 403 wymagana-zgoda”, i `docs/adr/0013-security-and-gdpr.md`, rozdział „Zasady”, pkt 2; zakres `nexus.<app>.read\|write` niesie obie informacje; punkt rozszerzenia może wymagać kilku zakresów naraz | tak |
| D-22 | (zmienione 2026-10-04 według rozstrzygnięć wiążących 4 i 5) Usunięcie konta: Memory jest konsumentem `identity.account.deleted` (grupa `memory.events`), usuwa dane i potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/memory`; eksport konta: `identity.account.export_requested` — `PUT /api/identity/v1/internal/exports/{id}/parts/memory`; moduł `privacy` i plik `uczestnicy.yaml` w `nexus-home` nie istnieją | jeden koordynator usunięcia i eksportu (`nexus-identity`, `docs/architecture/overview.md` 9.4); potwierdzeniem jest trasa `receipts`, nie odpowiedź na doręczenie ani zdarzenie | tak |
| D-23 | Ustawienia głosu i rozmowy głosowej (`voice`, `speech_speed`, `recognition_language`, `default_mode`) są ustawieniem aplikacji `ai` w Nexus Home (`docs/architecture/ai.md` D-ai-12), nie w `memory.preferences`; `memory.preferences (ai, *)` tylko dla preferencji zapisywanych przez agenta; `nexus-audio` czyta głos domyślny z Nexus Home; migrację `glos` wykonuje `docs/architecture/ai.md`, krok „Przekazanie danych do migracji” (plan wykonawczy `ai` (poza repozytorium)). | ustawienie interfejsu wybierane przez użytkownika, a nie pamięć agenta; Nexus Home ma mechanizm ustawień aplikacji z wersjami i API wewnętrznym; ustawienie nie znika po 90 dniach przechowania pamięci po utracie Premium (rozdział „Brak pamięci w Free i utrata Premium”) — przy powrocie do Premium użytkownik ma swój głos; jedna prawda zgodna z właścicielem modułu `ai` | tak |
| D-24 | RLS przez `nexus_security.isolation` ze zmienną `app.sub` (+ `app.space_ids`), rola `nexus_memory_maintenance`; `audit_log` według modelu `docs/adr/0013-security-and-gdpr.md`, rozdział „Model wpisu (jeden DDL w 25 repozytoriach, migracja wzorcowa w nexus-security)”, z łańcuchem SHA-256 i `audit_forwarder`; `access_log` pozostaje odrębnym dziennikiem odczytów. | jedna biblioteka izolacji i jeden model audytu dla 26 składników (`docs/adr/0013-security-and-gdpr.md`); dziennik dostępu ma inną treść (odczyty, decyzje) i inną publiczność (użytkownik) | tak |
| D-25 | Punkty zdrowia `/health/live`, `/health/ready` na porcie HTTP, metryki `/metrics` na porcie wewnętrznym (`docs/adr/0012-observability.md`, decyzja „punkty HTTP każdego procesu z portem”, rozstrzygnięcie wiążące „Kontrola stanu i metryki”). | wspólny standard sond blackbox i `doctor --ekosystem` | tak |
| D-26 | Agent woła `GET /api/memory/v1/context` (parametry w adresie, rozstrzygnięcie „Granica Agent / Memory”) przy starcie każdego przebiegu (`docs/architecture/agent-nexus.md`, rozdział „Start przebiegu — kolejność wywołań”, krok „kontekst pamięci i obiekty aplikacji”) z `memory_refs`; Memory składa wyłącznie bloki pamięci (budżet 12 000 znaków); obiekty aplikacji z `context_refs` i dalsze obiekty pobierają konektory `nexus-agent` tokenem delegowanym (druga część kroku „kontekst pamięci i obiekty aplikacji”: pobranie obiektów aplikacji Free z `context_refs` przez konektory). | jedna droga odczytu danych aplikacji (konektory) zamiast dwóch; Memory nie potrzebuje tokenów do danych aplikacji na ścieżce przebiegu | tak |
| D-27 | Ekstrakcja tekstu plików przesłanych wprost do pamięci przez `POST /api/search/v1/internal/extract`; memory nie ma własnego `extract.py` | propozycja `docs/architecture/search.md`, decyzja „jedna ekstrakcja w ekosystemie”, zgodna z rozdziałem „Styk z rozwiązaniem „Wyszukiwanie przekrojowe (Nexus Search)”” | tak |
| D-28 | Koperta zdarzeń według `docs/architecture/overview.md`, rozdział „Zdarzenia” (`id`, `type`, `data_version`, `source`, `subject`, `time`, `request_id`, `data`); `run_id` i `org_id` w `data` | jedna koperta ekosystemu (polecenie właściciela 2026-10-04) | tak |
| D-29 | `GET /api/memory/v1/internal/grants/check` jest krokiem 1a przyjęcia przebiegu w `nexus-agent` i filtrem wyników `nexus-search`; ostatecznym punktem kontroli pozostaje decyzja `/grants/authorize` przy wymianie (zgoda może zostać cofnięta po przyjęciu). | brak zgody wykrywany przed zużyciem kredytów i wywołaniem Agent SDK; odpowiedź z pamięci podręcznej 60 s | tak |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
