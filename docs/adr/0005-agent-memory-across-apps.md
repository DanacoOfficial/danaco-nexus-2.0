<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/0005-agent-memory-across-apps.md -->
<!-- Responsibility:   Documents 0005-agent-memory-across-apps.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Pamięć agenta między aplikacjami (Nexus Memory)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Temat | Nexus Memory: projekty, dokumenty, rozmowy, preferencje; osadzenia w Qdrant, sesje Agent SDK i migawki; uprawnienia agenta do danych aplikacji (zakresy, zgody, dziennik dostępu); kontekst z aplikacji do agenta; usuwanie i eksport; brak pamięci w Free |
| Warstwa | Nexus Premium |
| Składnik główny | `memory` — repozytorium `nexus-memory` (`DanacoGroup`), składnik budowy głównej |
| Rodzaj dokumentu | rozwiązanie konkretne, gotowe do wdrożenia; rozwija `docs/architecture/memory.md`, rozdział „Migracja kodu” i plan wykonawczy `memory` (poza repozytorium) |
| Podstawa | `docs/architecture/product-vision.md`; `docs/architecture/overview.md` (w tym rozdział „Rozstrzygnięcia wiążące 2026-10-04”); `docs/architecture/ecosystem-structure.md`; plan wykonawczy `overview` (poza repozytorium); `docs/architecture/memory.md`, plan wykonawczy `memory` (poza repozytorium); `docs/architecture/agent-nexus.md` (rozdziały „Start przebiegu — kolejność wywołań”, „Zasady wspólne”, „Jedna postać `context_refs`” i „Punkty rozszerzeń w aplikacjach Free”); `docs/architecture/identity.md` (rozdział „Oświadczenia i zakresy — mechanika wydawania”, wymiana tokenu); `docs/architecture/platform.md` (rejestr składników, Qdrant); (migracja z Nexusa 1.0 – poza planem 2.0; decyzja właściciela „Termin przechowania danych AI klientów Nexus AI bez Premium”) |
| Stan faktyczny sprawdzony w kodzie | Nexus AI `main` `1166b63a`: `backend/nexus/knowledge.py` (195 w.), `tools/knowledge.py`, `research/store.py`, `models/research.py`, `api/modules/research.py`, `incognito.py`, `usuwanie_konta.py`, `config.py`, `backend/pyproject.toml`; serwer: `<katalog usług>/qdrant/qdrant --version` = **1.19.1** |
| Data | 2026-10-04 |

## Spis treści

1. Wynik w skrócie
2. Zakres, zasady i granice
3. Stan wyjściowy
4. Decyzje projektowe
5. Architektura i podział odpowiedzialności
6. Model danych
7. Interfejsy API
8. Zdarzenia
9. Przepływy
10. Free bez pamięci — egzekwowanie
11. Technologia, środowiska i zasoby
12. Wpływ na aplikacje i usługi
13. Kroki wdrożenia
14. Ryzyka
15. Sprawy do decyzji właściciela
16. Poprawki do naniesienia w plikach składnika `memory`

---

## 1. Wynik w skrócie

| Sprawa | Rozwiązanie |
|---|---|
| Czym jest pamięć | jedna pamięć konta Premium w `nexus-memory`: cztery typy — projekty, dokumenty, rozmowy, preferencje — plus przestrzenie pamięci Nexus Workspace; wszystkie usługi Premium korzystają wyłącznie z API `nexus-memory`, żadna nie trzyma własnych osadzeń |
| Osadzenia | lokalnie (fastembed, `paraphrase-multilingual-MiniLM-L12-v2`, 384 wymiary, jak dziś); treść nie wychodzi do dostawcy modelu na etapie indeksowania; Qdrant 1.19.1 z jedną kolekcją na środowisko i podziałem na najemców (`tenant_id`, `is_tenant=true`) |
| Sesje Agent SDK | zapis bieżący prowadzi `nexus-agent` lokalnie; po każdej turze migawka `tar.zst` do `nexus-memory`; z migawek odtworzenie, cofnięcie rozmowy i eksport; incognito bez migawek |
| Dostęp agenta do danych aplikacji Free | wyłącznie tokenem z wymiany RFC 8693, który `nexus-identity` wydaje dopiero po decyzji `allow` z `POST /api/memory/v1/internal/grants/authorize`; podstawą jest odwołanie jawne (obiekt wskazany przez użytkownika), zgoda stała `on_demand` albo zgoda z indeksowaniem `indexed`; Password i Wallet poza katalogiem zgód |
| Dziennik dostępu | każda decyzja, każde użycie tokenu i każdy odczyt pamięci w `access_log` (tylko dopisywanie, 12 miesięcy), widok i CSV dla użytkownika |
| Cofnięcie zgody | odmowa nowych tokenów natychmiast; stare tokeny odrzucane przez aplikacje ≤ 5 s (lista cofnięć w Valkey); dane pobrane na podstawie zgody usunięte p99 ≤ 60 s |
| Kontekst z aplikacji | aplikacja Free przekazuje wyłącznie identyfikatory (`extensions/premium.json` — `POST /api/agent/v1/actions`); treść obiektów pobierają konektory `nexus-agent`; pamięć składa `GET /api/memory/v1/context` (budżet 12 000 znaków) |
| Usuwanie i eksport | użytkownik: element, projekt, zakres, całość; konto: konsument `identity.account.deleted` + potwierdzenie `receipts/memory`; eksport konta: `identity.account.export_requested` — `PUT …/exports/{id}/parts/memory`; eksport samodzielny w Premium |
| Free | brak najemcy, punktów w Qdrant, przetwarzania i zakresu `nexus.memory`; po utracie Premium dane tylko do odczytu i eksportu przez Nexus Home, usunięcie w dniu 90 |
| Nakład | `nexus-memory` 91 osobodni (bez zmian, kroki od „Repozytorium `nexus-memory`” do „Przestrzenie pamięci Workspace” planu `memory`); prace tego rozwiązania w innych składnikach 21 osobodni (w tym 2,5 nowe względem planów składników) |
| Terminy (plan główny, wariant zalecany) | pasmo `memory` dni 61–162; wydanie wewnętrzne 1 (bez indeksowania danych aplikacji) dzień 129; wydanie 2 (krok „Indeksowanie danych aplikacji Free po zgodzie `mode=indexed`” planu `memory` po kroku „Wejście Premium” planu `search`) dzień 137,5 |

---

## 2. Zakres, zasady i granice

### 2.1 Zasady

1. Pamięć jest jedna na konto we wszystkich usługach Premium: Agent Nexus, Nexus AI, Workspace, Agents, Builder, Studio, Video, Audio.
2. Pamięć istnieje wyłącznie w Premium. Free nie tworzy, nie czyta, nie indeksuje i nie przechowuje pamięci; aplikacje Free nie mają kodu, zależności ani połączeń do `nexus-memory`.
3. Agent nie czyta danych aplikacji Free bez podstawy dostępu: odwołania jawnego (użytkownik wskazał obiekt) albo zgody stałej. Jedynym miejscem zgód i jedynym punktem decyzji o tokenie delegowanym jest `nexus-memory`.
4. Każdy dostęp agenta do pamięci i do danych aplikacji zostaje w dzienniku dostępu widocznym dla użytkownika.
5. Użytkownik w każdej chwili cofa zgodę, usuwa pamięć w całości lub części i pobiera eksport.
6. Pamięć przestrzeni Workspace jest wspólna dla członków; prawo dostępu wynika z członkostwa w `nexus-workspace`, nie ze zgody.
7. `nexus-memory` nie wywołuje modelu językowego. Jedynym miejscem wywołania modelu jest `nexus-agent` (`docs/architecture/overview.md`, rozdział „Warstwa Premium z Agentem Nexus”). Osadzenia liczy lokalny model ONNX — to nie jest wywołanie modelu językowego ani przekazanie danych dostawcy.

### 2.2 Granice odpowiedzialności

| Sprawa | `nexus-memory` | `nexus-agent` | `nexus-identity` | `nexus-search` | aplikacja Free |
|---|---|---|---|---|---|
| rozmowy, wiadomości, przebiegi | fragmenty do wyszukiwania (element `conversation`) | **źródło prawdy** | — | nie indeksuje | — |
| zapis bieżący sesji Agent SDK | — | **właściciel** (katalog lokalny, piaskownica) | — | — | — |
| migawki sesji Agent SDK | **właściciel** (`tar.zst`, przycinanie, eksport, usuwanie) | wysyła po turze, odtwarza | — | — | — |
| zgody i punkt decyzji | **właściciel** | sprawdza przed przebiegiem, składa prośby | wydaje token tylko po `allow` | sprawdza przy wynikach dla agenta | — |
| odczyt obiektów aplikacji | tylko przy indeksowaniu `indexed` | **konektory** `mail_*`, `cloud_*` … | — | tekst dokumentów dla Memory | API z tokenem delegowanym |
| indeks pełnotekstowy | — | — | — | **właściciel** (Free i Premium, bez AI) | źródło |
| indeks semantyczny | **właściciel** (tylko zgody `indexed` i dane własne pamięci) | korzysta | — | scala wyniki w Premium | — |
| dziennik dostępu agenta | **właściciel** | raportuje użycie tokenów | `security_events` (`token.exchanged`) | raportuje zapytania agenta | własny dziennik dostępu z `act.sub` |
| preferencje interfejsu (motyw, ruch, głos) | — | — | — | — | Nexus Home (`app_settings`) |

---

## 3. Stan wyjściowy

| Fakt (Nexus AI, `1166b63a`) | Źródło | Skutek dla tego rozwiązania |
|---|---|---|
| jedna kolekcja Qdrant `nexus_documents` dla całej instalacji, rozdzielenie kont tylko polem `owner_id` w ładunku, indeks ładunku wyłącznie na `file_id` | `config.py:122-123`, `knowledge.py:89-95`, `:103-123` | nowa kolekcja z indeksem najemcy i drugą granicą w PostgreSQL |
| `owner_id` w `index()` i `search()` opcjonalny (`uuid.UUID \| None = None`) | `knowledge.py:103`, `:168` | najemca obowiązkowy w każdej funkcji warstwy wektorowej (audyt 06 §5.5) |
| osadzenia lokalne fastembed, model `paraphrase-multilingual-MiniLM-L12-v2`, fragmenty 1200 znaków z zakładką 200 | `config.py:147`, `knowledge.py` | model i fragmentacja bez zmian; migracja punktów bez ponownego liczenia wektorów |
| zależności `qdrant-client>=1.19,<2`, `fastembed>=0.8,<1`, `requires-python >=3.12` | `backend/pyproject.toml:9,32,33` | te same zależności w `nexus-memory`; Python 3.12 (rozstrzygnięcie wiążące „Python”) |
| serwer Qdrant **1.19.1** na `127.0.0.1:<port>`, wspólny dla produkcji i przedsionka | `<katalog usług>/qdrant`, jednostka `danaco-nexus-qdrant` | `is_tenant` (wymaga ≥ 1.11) dostępne bez instalacji pakietu; rozdzielenie środowisk przez `nexus-platform` |
| wyszukiwanie z dwiema granicami: lista wpisów konta z PostgreSQL i filtr `owner_id` w Qdrant | `api/modules/research.py:515-560` | ten sam wzorzec dwóch granic w `nexus-memory` |
| baza wiedzy `research_collections`, `research_sources`, `research_notes`; trasy `/api/research/kolekcje*`, `/zrodla*`, `/notatki*`, `/szukaj` | `models/research.py`, `api/modules/research.py` | migracja do `items` i `sources`, wygaszenie tras |
| narzędzia `index_documents`, `search_documents`, `knowledge_save`, `knowledge_notes`, `knowledge_read` | `tools/knowledge.py`, `tools/research.py` | nazwy i schematy bez zmian (stabilny prefiks pamięci podręcznej promptu) |
| incognito: odmowa zapisu do wiedzy, kasowanie zapisu sesji CLI | `incognito.py` | odmowa w narzędziach i w API; brak migawek |
| zapisy sesji CLI w `dane/claude-profil/konta/k<hex>/projects/k<hex>/`; migawek w kodzie nie ma | `agent/runner.py:300-365` | migawki budowane od nowa |
| eksport konta bez bazy wiedzy; usunięcie konta kasuje fragmenty (`KnowledgeBase.usun_konto`) | `api/modules/konto.py:270-300`, `usuwanie_konta.py:183-190` | część `memory` w eksporcie konta; usuwanie przez procedurę `nexus-identity` |
| zgód agenta na dane aplikacji, dziennika dostępu, przestrzeni pamięci i cyklu życia po utracie planu — brak | — | budowa od nowa |

---

## 4. Decyzje projektowe

Decyzje zgodne z rozstrzygnięciami wiążącymi 2026-10-04 (`docs/architecture/overview.md`, rozdział „Rozstrzygnięcia wiążące (2026-10-04)”). Kolumna „Wobec `docs/architecture/memory.md`” wskazuje, co to rozwiązanie zmieniło w pliku składnika (stan ujednolicenia w rozdziale „Stan ujednolicenia plików składnika `memory`”).

| Nr | Decyzja | Uzasadnienie | Wobec `docs/architecture/memory.md` |
|---|---|---|---|
| Kolekcja Qdrant na środowisko | Jedna kolekcja Qdrant na środowisko: `nexus_memory_chunks_minilm384` (produkcja), `test_memory_chunks_minilm384`, `przedsionek_memory_chunks_minilm384`; alias bez przyrostka modelu (`nexus_memory_chunks` …); indeks ładunku `tenant_id` typu keyword z `is_tenant=true` | rejestr platformy przydziela tokeny JWT Qdranta na kolekcje środowiska (`nexus_memory_*`, `test_memory_*`, `przedsionek_memory_*`, `docs/architecture/platform.md`, rozdział „Konwencja środowisk”); token Qdranta na poziomie kolekcji nie obejmuje kolekcji tworzonych w biegu, więc kolekcja na konto wymagałaby tokenu z dostępem do wszystkich kolekcji instancji przedsionków, wspólnej dla `test` i `przedsionek`; zainstalowany Qdrant 1.19.1 obsługuje `is_tenant`; odpada późniejsza migracja przy 5000 kolekcjach (dawna decyzja „Próg 5000 kolekcji na węzeł → kolekcja wspólna z `tenant_id` jako `is_tenant=true`” w `docs/architecture/memory.md`) | zastępuje decyzje „Kolekcja Qdrant per najemca” i „Próg 5000 kolekcji na węzeł → kolekcja wspólna z `tenant_id` jako `is_tenant=true`” (w `docs/architecture/memory.md`; kolekcje `memory_user_<hex>`, `memory_space_<hex>`) |
| Granice izolacji wyszukiwania | Dwie niezależne granice izolacji w wyszukiwaniu: (1) jedyna funkcja zapytań wektorowych `vectors/tenant_query.py` zawsze dokłada `must: tenant_id ∈ {sub, space_ids}` i odrzuca wywołanie bez zbioru najemców (`TypeError`); (2) każdy trafiony `item_id` jest ponownie odczytywany z PostgreSQL pod RLS — trafienie niewidoczne jest odrzucane, licznik `nexus_memory_isolation_violations_total` rośnie, alert krytyczny | ten sam wzorzec co dziś w `research.py:515-560`; błąd jednego filtra nie ujawnia cudzych fragmentów | uzupełnia decyzję „Druga granica izolacji: RLS w PostgreSQL” (w `docs/architecture/memory.md`) |
| Zakładanie kolekcji przez platformę | Kolekcje i indeksy ładunku zakłada `nexus-platform` z deklaracji w `uslugi/skladniki.json` (sekcja `qdrant`: nazwa, wektor, indeksy); token `nexus-memory` ma wyłącznie `rw` do kolekcji swojego środowiska | podział jak w PostgreSQL (rola DDL i DML); klucz administratora Qdranta tylko w `nexus-platform` | nowe |
| Kontekst pamięci przez GET | Kontekst pamięci przez `GET /api/memory/v1/context` z parametrami w adresie; zapytanie `q` ≤ 2000 znaków; dziennik HTTP usługi zapisuje szablon trasy bez parametrów | rozstrzygnięcie wiążące „Granica Agent / Memory”; treść zapytania nie trafia do dzienników | zastępuje `POST /api/memory/v1/context` |
| Usunięcie konta w pamięci | Usunięcie konta: `nexus-memory` jest konsumentem `identity.account.deleted` z szyny (strumień `nexus:events:identity`, grupa `memory.events`), usuwa dane i potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/memory` z `result=deleted` | rozstrzygnięcie wiążące „Usunięcie konta”; `docs/architecture/overview.md`, załącznik „Usunięcie konta i eksport danych” | zastępuje doręczenie HTTP i zdarzenie zakończenia usunięcia po stronie `memory` |
| Eksport konta z pamięci | Eksport konta: konsument `identity.account.export_requested`; część `PUT /api/identity/v1/internal/exports/{export_id}/parts/memory` z `Repr-Digest`, termin 72 h; gotowość ogłasza `nexus-identity` (`identity.account.export_ready`) | rozstrzygnięcie wiążące „Eksport danych” | zastępuje zapis części przez Nexus Home i zdarzenie gotowości części po stronie `memory` |
| Dostęp do pamięci po utracie Premium | Dostęp do danych pamięci po utracie Premium wyłącznie przez Nexus Home: BFF Home woła trasy wewnętrzne `nexus-memory` (podsumowanie, dziennik, eksport samodzielny, usunięcie); przeglądarka konta `free` nie łączy się z hostem `memory.` | token konta `free` nie zawiera zakresu `nexus.memory` (`allowed_scopes` w `nexus-identity`), a E2E „Free bez AI” wymaga 0 żądań przeglądarki do warstwy 3; odczyt, eksport i usunięcie własnych danych to obowiązek RODO (art. 15, 17, 20), nie funkcja AI | zastępuje trasy „R” w API użytkownika |
| Termin usunięcia po utracie Premium | Termin usunięcia po utracie Premium jest parametrem najemcy (`retention_days`, `purge_after`); powiadomienia w dniu 0 oraz 30, 14 i 1 dzień przed `purge_after`; domyślnie 90 dni (dni 0, 60, 76, 89, usunięcie w 90) | jedna oś czasu dla wszystkich usług Premium (rozstrzygnięcie „Bezpieczeństwo i RODO ekosystemu Nexus”) | uogólnia decyzję „Okres przechowania po utracie Premium: 90 dni” (w `docs/architecture/memory.md`) |
| Element rozmowy jako fragmenty tekstu | Element `conversation` to fragmenty tekstu wiadomości (bez streszczenia modelem); tekst pobiera proces roboczy `nexus-memory` z nowej trasy `GET /api/agent/v1/internal/conversations/{conversation_id}/messages?after=<message_id>` (klient `nexus-memory-service`) po zdarzeniu `agent.run.completed` z `incognito=false` | `nexus-memory` nie wywołuje modelu; zdarzenia nie niosą treści (`docs/architecture/overview.md`, rozdział „Zdarzenia”) | doprecyzowuje „streszczenie rozmowy” |
| Świadoma zgoda na zapis | Zgoda `.write` i każda zmiana zgody wymagają świadomego działania użytkownika tokenem bez `act`; dla `.write` `auth_time` ≤ 600 s, inaczej `401 wymagane-logowanie` z `reason=reauthentication` | ten sam próg co działania wrażliwe w `nexus-identity` (5.2) | zastępuje próg 15 min |
| Odwołanie jawne | Odwołanie jawne (obiekt wskazany w punkcie rozszerzenia lub dołączony do rozmowy) jest jednorazową podstawą odczytu tylko tych obiektów w tym przebiegu; `.write` zawsze wymaga zgody stałej | jak decyzja „Odwołanie jawne z punktu rozszerzenia jest jednorazową zgodą na odczyt wskazanych obiektów” pliku składnika; bez tego każdy przycisk „Zapytaj Agenta” wymagałby karty zgody | bez zmian |
| Password i Wallet poza zgodami stałymi | Password i Wallet poza katalogiem zgód stałych i bez indeksowania; agent czyta je wyłącznie jako odwołanie jawne (`grant_kind=explicit_ref`) do obiektu wskazanego w punkcie rozszerzenia: Password — udział `agent-shares` utworzony przez użytkownika (domeny i kody kategorii, bez haseł i notatek), Wallet — okres transakcji albo faktura, tylko odczyt | sejf nie trafia do serwera agenta ani do modelu; użytkownik wskazuje każdy obiekt sam | zgodne z decyzją „Password i Wallet poza katalogiem zgód stałych i bez indeksowania” (zmienioną 2026-10-04) |
| Lista cofnięć zgód | Lista cofnięć: klucz Valkey `memory:cofnieta-zgoda:<grant_id>` (TTL 600 s) ustawiany w transakcji cofnięcia; sprawdzanie w bibliotece kontraktowej (`nexus-api-contracts`, `@nexus/api-contracts`) przy każdym tokenie z `grant_id`; brak Valkey — `503 usluga-niedostepna` (odmowa, nie przepuszczenie) | skuteczność ≤ 5 s przy TTL tokenu 300 s; jedna implementacja dla wszystkich aplikacji | zmienia nazwę klucza i bibliotekę na pakiet kontraktowy fundamentu (`docs/architecture/overview.md`, załącznik „Rejestr pakietów”) |
| Limity pamięci w katalogu uprawnień | Limity pamięci jako cechy katalogu uprawnień `nexus-billing` (`memory.items`, `memory.text_bytes`, `memory.cli_snapshot_bytes`, `memory.space_items`); przekroczenie — `429 limit-planu` | jedno źródło limitów planu (rozstrzygnięcie wiążące „Uprawnienia Free/Premium”); możliwość różnych limitów dla planów Premium | zastępuje limity zaszyte w konfiguracji |
| Operacje pamięci bez kredytów | Operacje pamięci nie zużywają kredytów; kredyty zużywa wyłącznie przebieg agenta | indeksowanie i wyszukiwanie działają lokalnie, bez modelu językowego; prostsze rozliczenie | nowe (doprecyzowanie) |
| Proces roboczy pamięci | Własny proces roboczy `danaco-nexus-memory-worker` (indeksowanie, czyszczenie po cofnięciu, eksport, cykl życia, przekaźnik `event_outbox`) zamiast zadań `nexus-agent` | indeksowanie nie uruchamia modelu ani programów serwera; eksport i usuwanie muszą działać, gdy przebiegi agenta są niedostępne (stan `retained`) | bez zmian (decyzja „Memory ma własny proces roboczy” w `docs/architecture/memory.md`) |

---

## 5. Architektura i podział odpowiedzialności

```mermaid
flowchart LR
  subgraph Free["Warstwa 2 — aplikacje Free (bez AI)"]
    MAIL["nexus-mail"]; CLOUD["nexus-cloud"]; CAL["nexus-calendar"]; CON["nexus-contacts"]; PH["nexus-photos"]; CHAT["nexus-chat"]; ONE["nexus-one"]; SRCH["nexus-search"]
  end
  subgraph Fund["Warstwa 1 — fundament"]
    ID["nexus-identity<br/>OIDC, wymiana RFC 8693"]; BILL["nexus-billing<br/>uprawnienia"]; HOME["nexus-home<br/>powłoka, ustawienia, notifier"]
  end
  subgraph Prem["Warstwa 3 — Premium"]
    AG["nexus-agent<br/>przebiegi, konektory, sesje Agent SDK"]
    MEM["nexus-memory<br/>API 9390 · wewn. 9391"]
    WRK["memory-worker<br/>metryki 9392"]
    WS["nexus-workspace"]
  end
  PG[("PostgreSQL 5436<br/>nexus_memory")]; QD[("Qdrant 6335<br/>nexus_memory_chunks")]; VK[("Valkey<br/>nexus:events:*, memory:*")]; FS[("dane/migawki-sesji-cli")]
  AG -- "grants/check, context, grant-requests, access-log, migawki" --> MEM
  AG -- "wymiana tokenu" --> ID
  ID -- "grants/authorize (decyzja)" --> MEM
  AG -- "token delegowany" --> MAIL & CLOUD & CAL & CON & PH & CHAT & SRCH
  SRCH -- "search.document.* · tekst dokumentu" --> WRK
  SRCH -- "/api/memory/v1/search (Premium)" --> MEM
  WS -- "spaces · workspace.*" --> MEM
  BILL -- "billing.entitlements.changed" --> WRK
  ID -- "identity.account.deleted · export_requested" --> WRK
  HOME -- "BFF: retained-summary, eksport, usunięcie" --> MEM
  MEM --- PG & QD & VK & FS
  WRK --- PG & QD & VK & FS
  MAIL & CLOUD & CAL & CON & PH & CHAT & SRCH -. "lista cofnięć memory:cofnieta-zgoda:*" .-> VK
```

Moduły repozytorium `nexus-memory` (układ z `docs/architecture/memory.md` rozdz. 5.2 z poprawkami tego rozwiązania):

| Moduł | Rola | Zmiana w tym rozwiązaniu |
|---|---|---|
| `apps/api/src/nexus_memory/app.py` | FastAPI: `/api/memory/v1/*` na 9390, `/api/memory/v1/internal/*` i `/metrics` na 9391, `/health/live`, `/health/ready` na 9390 | prefiksy i sondy według rozstrzygnięć wiążących „Prefiks tras” i „Kontrola stanu i metryki” |
| `auth.py` | weryfikacja ES256 przez JWKS (`nexus-api-contracts`), `aud=nexus-memory`, zakres `nexus.memory`, `nexus_plan`, `act`, `run_id`, `incognito`; trasy wewnętrzne: zakres `nexus.memory.internal` + lista `x-nexus-clients` | zakresy według rozstrzygnięcia wiążącego „Tokeny” |
| `tenancy.py` | najemca z `sub` tokenu i `space_members`; `SET LOCAL app.user_id`, `app.space_ids` na początku transakcji | — |
| `api/{items,projects,spaces,search,context,preferences,grants,authorize,access_log,cli_sessions,exports,deletions,privacy,status}.py` | trasy z rozdziału „Interfejsy API” | `context.py` jako `GET`; `privacy.py` bez trasy doręczenia usunięcia |
| `vectors/{chunking,embedding,collection,tenant_query}.py` | fragmentacja z `knowledge.py`, fastembed, jedna kolekcja środowiska, zapytania z obowiązkowym najemcą | `collection.py` i `tenant_query.py` zamiast kolekcji na najemcę |
| `ingest/{consumer,sources,extract_client,agent_transcripts,backfill}.py` | konsumenci szyny, pobieranie tekstu tokenem delegowanym, ekstrakcja przez `nexus-search`, fragmenty rozmów z `nexus-agent`, indeksowanie wsteczne | `agent_transcripts.py` nowy (decyzja „Element `conversation` to fragmenty tekstu wiadomości”) |
| `identity_client.py` | `client_credentials` (`nexus-memory-service`), wymiana RFC 8693 dla indeksowania `indexed`, potwierdzenia usunięć, części eksportu | — |
| `revocation.py` | zapis `memory:cofnieta-zgoda:<grant_id>` | nazwa klucza |
| `cli_store/` | magazyn migawek `tar.zst`, sumy SHA-256, przycinanie | ścieżka według konwencji środowisk |
| `lifecycle/` | stan `retained`, powiadomienia, czyszczenie, powrót | parametr `retention_days` |
| `exporter/` | jeden kod dla eksportu samodzielnego i części eksportu konta | adresat części: `nexus-identity` |
| `events.py`, `outbox.py` | `event_outbox` + przekaźnik `XADD nexus:events:memory`; `processed_events` dla konsumentów | nazwy tabel według rozstrzygnięcia wiążącego „Tabela wychodząca” |
| `packages/agent-tools/` | pakiet `nexus_memory_agent_tools`, punkt wejścia `nexus_agent.tools`, 5 narzędzi o nazwach bez zmian | — |
| `web/` | moduł „Pamięć” w powłoce Nexus Home (Projekty, Dokumenty, Rozmowy, Przestrzenie, Preferencje, Zgody, Dziennik dostępu) | — |

---

## 6. Model danych

### 6.1 PostgreSQL — baza `nexus_memory`, schemat `memory` (16 tabel)

Każda tabela z danymi konta ma `user_id uuid NOT NULL` (= `sub`) i `org_id uuid NULL`; tabele danych przestrzeni mają `space_id uuid NULL`. RLS na wszystkich tabelach z `user_id`:

```sql
USING (
  user_id = current_setting('app.user_id')::uuid
  OR (space_id IS NOT NULL
      AND space_id = ANY (string_to_array(current_setting('app.space_ids', true), ',')::uuid[]))
)
```

Rola `nexus_memory_app` bez `BYPASSRLS`; zadania systemowe (cykl życia, usuwanie konta, retencja dziennika) — rola `nexus_memory_maintenance` z jawnie zawężonymi zapytaniami; DDL wyłącznie `nexus_memory_migrator` w jednostce `danaco-nexus-memory-migracje`.

| Tabela | Klucz i najważniejsze kolumny | Ograniczenia i indeksy |
|---|---|---|
| `tenants` | `tenant_id` PK (= `sub` albo `space_id`), `tenant_kind` (`user`/`space`), `state` (`active`/`retained`/`deleting`/`purged`), `embedding_model`, `retention_days smallint`, `premium_ended_at`, `purge_after`, `last_notice_offset smallint NULL` (0, 30, 14, 1), `entitlements_version bigint` | `INDEX (state, purge_after)` |
| `spaces` | `id` PK (= `memory_space_id`), `workspace_id` UNIQUE, `kind` (`team`/`project`), `org_id`, `owner_user_id`, `state` (`active`/`read_only`/`deleted`) | `INDEX (owner_user_id)` |
| `space_members` | (`space_id`, `user_id`) PK, `access` (`read`/`write`), `workspace_role`, `synced_at` | FK `spaces` `ON DELETE CASCADE`; `INDEX (user_id)` |
| `items` | `id` PK, `user_id` (autor), `space_id` FK, `kind` (`project`/`document`/`conversation`), `subtype` (`web_page`/`file`/`paper`/`text`/`note`/`app_object`/`conversation_fragment`), `project_id` FK `items`, `source_id` FK `sources`, `conversation_id`, `title`, `content`, `meta jsonb`, `origin_app`, `origin_ref`, `content_sha256`, `index_state`, `indexed_chunks` | `UNIQUE (user_id, origin_app, origin_ref) WHERE origin_ref IS NOT NULL`; `CHECK (kind <> 'conversation' OR space_id IS NULL)`; `INDEX (user_id, kind, updated_at DESC)` |
| `sources` | `id` PK, `user_id`, `app`, `source_type`, `external_id`, `search_document_id`, `url`, `grant_id` FK `grants` `ON DELETE CASCADE`, `version`, `fetched_at` | `UNIQUE (user_id, app, external_id)`; `INDEX (grant_id)` |
| `grants` | `id` PK, `user_id`, `app`, `scope` (`nexus.<app>.read`/`.write`), `access`, `mode` (`on_demand`/`indexed`), `filter jsonb`, `state` (`requested`/`active`/`suspended`/`revoked`/`expired`/`rejected`), `requested_by_run_id`, `granted_at`, `expires_at`, `revoked_at`, `revoked_reason` (`user`/`premium_retention_expired`/`account_deleted`/`app_removed`), `state_history jsonb` | `UNIQUE (user_id, app, access) WHERE state IN ('requested','active','suspended')`; `CHECK (scope = 'nexus.' \|\| app \|\| '.' \|\| access)`; `CHECK (app NOT IN ('password','wallet'))`; `CHECK (app <> 'workspace' OR (access='read' AND mode='on_demand'))` |
| `access_log` | `id bigint` PK, `time`, `user_id`, `actor_type` (`agent_run`/`user`/`service`/`system`), `actor_id`, `service`, `app`, `scope`, `grant_id`, `grant_kind` (`standing`/`explicit_ref`/`membership`/`none`), `operation` (`read`/`write`/`search`/`context`/`delegate`/`index`/`export`/`delete`/`grant`/`revoke`), `object_refs jsonb` (wyłącznie identyfikatory), `item_ids uuid[]`, `result` (`allowed`/`denied`/`error`), `reason`, `request_id uuid`, `run_id uuid` | partycje miesięczne po `time`; rola aplikacji tylko `INSERT`, `SELECT`; `INDEX (user_id, time DESC)`, `INDEX (run_id)` |
| `audit_log` | model `docs/adr/0013-security-and-gdpr.md`, rozdział „Model wpisu”: `id` (UUIDv7), `time`, `component='memory'`, `action`, `outcome`, `actor_type`, `actor_id`, `subject_sub`, `run_id`, `request_id`, `target_type`, `target_id`, `details jsonb` (liczności, bez treści), `prev_hash`, `entry_hash`, `forwarded_at` | tylko `INSERT`, `SELECT`; przekazywanie do `nexus-platform` |
| `preferences` | (`user_id`, `namespace`, `key`) PK, `value jsonb`, `source` (`user`/`agent`), `confidence` | `CHECK (namespace IN ('agent','ai','style','work','memory'))`; schemat JSON na (`namespace`, `key`) |
| `cli_sessions` | `id` PK, `user_id`, `conversation_id`, `claude_session_id` UNIQUE, `workspace_id`, `last_snapshot_id`, `snapshots_bytes`, `status`, `last_turn_at` | `INDEX (user_id, last_turn_at DESC)` |
| `cli_session_snapshots` | `id` PK, `cli_session_id` FK `ON DELETE CASCADE`, `user_id`, `run_id`, `reason` (`turn_end`/`before_restore`/`migration`), `storage_key`, `size_bytes`, `sha256` | `UNIQUE (cli_session_id, sha256)` |
| `exports` | `id` PK, `user_id`, `origin` (`self`/`account_export`), `identity_export_id`, `status`, `target` (`cloud`/`download`/`identity_part`), `cloud_path`, `storage_key`, `size_bytes`, `sha256`, `expires_at` | `UNIQUE (identity_export_id) WHERE identity_export_id IS NOT NULL` |
| `deletions` | `id` PK, `user_id`, `origin` (`user`/`account_deletion`/`retention`), `identity_deletion_id`, `scope jsonb`, `status`, `items_deleted`, `points_deleted`, `receipt_sent_at` | `UNIQUE (identity_deletion_id) WHERE identity_deletion_id IS NOT NULL` |
| `ingest_cursors` | (`user_id`, `app`) PK, `grant_id` FK, `backfill_state`, `cursor`, `objects_indexed` | — |
| `event_outbox` | `id`, `stream`, `envelope jsonb`, `attempts`, `last_error`, `created_at`, `published_at` | rozstrzygnięcie wiążące „Tabela wychodząca”; `INDEX (published_at) WHERE published_at IS NULL` |
| `processed_events` | (`group_name`, `event_id`) PK, `processed_at` | idempotencja konsumentów w transakcji skutku |

### 6.2 Qdrant

| Element | Ustalenie |
|---|---|
| Instancje | produkcja `127.0.0.1:<port>` (HTTP) / `6336` (gRPC); przedsionki `6345` / `6346` (`docs/architecture/overview.md`, rozdział „Porty produkcji (blok `9200 + 10·n`)”); klucz administratora tylko `nexus-platform`, `jwt_rbac: true` |
| Kolekcje | `nexus_memory_chunks_minilm384` (produkcja), `test_memory_chunks_minilm384`, `przedsionek_memory_chunks_minilm384`; aliasy `nexus_memory_chunks`, `test_memory_chunks`, `przedsionek_memory_chunks` |
| Token `nexus-memory` | JWT z dostępem `rw` do kolekcji i aliasu własnego środowiska; plik w `sekrety/` środowiska, `LoadCredential` |
| Wektor | nazwany `dense`, 384, `Cosine`, HNSW `m=16`, `ef_construct=100`; kwantyzacja skalarna `int8` od 1 mln punktów |
| Najemca | ładunek `tenant_id` (keyword, `is_tenant=true`) = `sub` konta albo `space_id` |
| Indeksy ładunku | `tenant_id`, `item_id`, `kind`, `app`, `grant_id`, `project_id`, `conversation_id`, `user_id`, `space_id` (keyword), `created_at` (datetime) |
| Identyfikator punktu | `uuid5(NAMESPACE, f"{item_id}:{chunk}")` (jak `knowledge.py`) |
| Ładunek | `tenant_id`, `item_id`, `kind`, `subtype`, `app`, `source_id`, `grant_id`, `project_id`, `conversation_id`, `user_id`, `space_id`, `title`, `page`, `chunk`, `text`, `created_at` |
| Usuwanie | element: `item_id`; zgoda: `grant_id`; aplikacja: `tenant_id` + `app`; najemca: `tenant_id` |
| Zmiana modelu | nowa kolekcja `…_<model>` (zakłada `nexus-platform`), indeksowanie w tle, przełączenie aliasu |

### 6.3 Magazyn migawek sesji Agent SDK

| Element | Ustalenie |
|---|---|
| Miejsce | `nexus-ai/<srodowisko>/dane/migawki-sesji-cli/<2 znaki hex sub>/<sub>/<claude_session_id>/<snapshot_id>.tar.zst`, prawa 0600, konto `nexus-memory[-test\|-przedsionek]` |
| Format | `tar` z `<claude_session_id>.jsonl` i katalogiem `<claude_session_id>/`, zstd poziom 6; SHA-256 nieskompresowanego archiwum |
| Zapis | plik tymczasowy w tym samym katalogu — `fsync` — sprawdzenie sumy — `rename(2)` — `last_snapshot_id` w jednej transakcji; ta sama suma co ostatnia migawka — bez nowego pliku |
| Przycinanie | 20 ostatnich + jedna dzienna z 30 dni; migawka bieżąca nigdy |
| Limit | cecha `memory.cli_snapshot_bytes` (propozycja Premium: 5 GB); przekroczenie — kasowanie najstarszych dziennych, potem `429 limit-planu` |
| Charakter | dane produktu (odtworzenie, cofnięcie, eksport), nie kopia zapasowa; usuwane z kontem i po okresie przechowania |

---

## 7. Interfejsy API

### 7.1 Uwierzytelnianie

| Wywołujący | Token | Warunek |
|---|---|---|
| użytkownik (moduł „Pamięć” przez BFF `nexus-memory-web`, powrót `/api/memory/v1/auth/callback`) | token OIDC, `aud=nexus-memory`, zakres `nexus.memory` | `nexus_plan=premium`, `nexus_active=true`, `memory` w `services` migawki uprawnień; inaczej `402 wymagany-premium` |
| Agent Nexus w przebiegu (narzędzia, `context`, prośby o zgodę) | token z wymiany RFC 8693: `sub` użytkownika, `aud=nexus-memory`, `scope=nexus.memory`, `act.sub=nexus-agent-service`, `run_id`, `incognito` | jak wyżej; trasy zgód odrzucają token z `act` |
| usługa (`nexus-agent`, `nexus-search`, `nexus-workspace`, `nexus-home`, `nexus-identity`) | `client_credentials`, `private_key_jwt`, 5 min, `aud=nexus-memory`, zakres `nexus.memory.internal` | klient na liście `x-nexus-clients` trasy, inaczej `403 brak-uprawnien` (`client_not_allowed`) |

### 7.2 Trasy publiczne `/api/memory/v1` (port 9390, przez Caddy)

| Metoda | Ścieżka | Opis |
|---|---|---|
| GET | `/status` | stan najemcy, liczniki, zajętość wobec limitów |
| GET, POST | `/projects` | projekty pamięci (filtr `space_id`); nowy projekt (`name`, `description`, `space_id?`) |
| PATCH, DELETE | `/projects/{project_id}` | zmiana; usunięcie z elementami (`audit_log`: `memory.project_deleted`) |
| GET | `/spaces`, `/spaces/{space_id}` | przestrzenie pamięci, w których konto jest członkiem; brak członkostwa — `404 nie-znaleziono` |
| GET, POST | `/items` | lista (filtry `kind`, `project_id`, `space_id`, `app`, `updated_after`, kursor); zapis `kind=document` (tekst, adres z treścią, plik z Cloud `cloud_path`), `space_id?`; `kind=conversation` tylko proces roboczy |
| GET, PATCH, DELETE | `/items/{item_id}` | odczyt (`offset`, `max_chars`), zmiana z ponownym indeksowaniem, usunięcie z punktami |
| POST | `/items/{item_id}/reindex` | ponowne indeksowanie (202) |
| POST | `/search` | `query`, `kinds[]`, `apps[]`, `project_id`, `space_id`, `scope` (`personal`/`spaces`/`all`), `limit` ≤ 30; dane aplikacji tylko z aktywną zgodą `indexed` |
| GET | `/context` | kontekst pamięci przebiegu (rozdział „`GET /api/memory/v1/context`”) |
| GET | `/preferences`, `/preferences/{namespace}` | preferencje |
| PUT | `/preferences/{namespace}`, `/preferences/{namespace}/{key}` | zapis; `source=agent` tylko przy `memory.learning_enabled=true` |
| DELETE | `/preferences/{namespace}/{key}` | usunięcie |
| GET | `/grants/catalog` | katalog aplikacji, zakresów, trybów i filtrów (rozdział „Katalog zgód”) |
| GET, POST | `/grants` | zgody z historią; udzielenie (`scope`, `mode`, `filter`, `expires_at`) — bez `act`, `.write` z `auth_time` ≤ 600 s |
| PATCH, DELETE | `/grants/{grant_id}` | zawężenie, termin, tryb; **cofnięcie** |
| POST | `/grant-requests` | prośba agenta (`scopes[]`, `reason`, `run_id`) — wyłącznie token z `act` |
| POST | `/grant-requests/{grant_id}/approve`, `/reject` | decyzja użytkownika (bez `act`) |
| GET | `/access-log`, `/access-log.csv` | dziennik (filtry `app`, `run_id`, `operation`, `result`, `from`, `to`) |
| GET | `/cli-sessions`, `/cli-sessions/{claude_session_id}/snapshots` | lista sesji i migawek; cofnięcie rozmowy zleca się w `nexus-agent` (`POST /api/agent/v1/conversations/{id}/restore`) |
| POST, GET | `/exports`, `/exports/{export_id}`, `/exports/{export_id}/download` | eksport samodzielny (1 na 24 h, bez `act`, `auth_time` ≤ 600 s) |
| POST, GET | `/deletions`, `/deletions/{deletion_id}` | usunięcie zbiorcze (`scope`: `all`/`app`/`project`/`kind`/`before`) |

Wszystkie trasy zmieniające stan z przeglądarki wymagają `X-Nexus-Request: 1` i `Origin` z rejestru; `POST /exports` i `POST /deletions` wymagają `Idempotency-Key`.

### 7.3 Trasy wewnętrzne `/api/memory/v1/internal` (port 9391, tylko `127.0.0.1`)

| Metoda | Ścieżka | `x-nexus-clients` | Opis |
|---|---|---|---|
| GET | `/grants/check?sub=&scopes[]=&refs[]=` | `nexus-agent-service`, `nexus-search-service` | `{missing_scopes[], grant_ids{}}`; pamięć podręczna 60 s unieważniana zdarzeniami `memory.grant.*` |
| POST | `/grants/authorize` | `nexus-identity-service` | punkt decyzji (rozdział „`POST /api/memory/v1/internal/grants/authorize`”); p95 < 50 ms |
| POST | `/access-log` | `nexus-agent-service`, `nexus-search-service` | paczka ≤ 500 raportów użycia tokenów |
| POST, GET | `/cli-sessions/{claude_session_id}/snapshots` | `nexus-agent-service` | przyjęcie migawki (`?sub=&conversation_id=&run_id=&reason=`, `X-Content-SHA256`; 201, 200 przy tej samej sumie, `422 walidacja` `checksum_mismatch`, `413 za-duze`); lista |
| GET | `/cli-sessions/{claude_session_id}/snapshots/{snapshot_id}/content` | `nexus-agent-service` | strumień `tar.zst`; `purpose=restore` — `audit_log` `cli_session.snapshot_restored` |
| DELETE | `/cli-sessions/{claude_session_id}` | `nexus-agent-service` | skasowanie migawek (usunięcie rozmowy, brak kredytów po 24 h) |
| POST | `/spaces` | `nexus-workspace-service` | założenie przestrzeni pamięci (idempotentne po `workspace_id`) — `memory_space_id` |
| PUT | `/spaces/{space_id}/members/{sub}` | `nexus-workspace-service` | uzgadnianie członkostwa |
| GET | `/accounts/{sub}/retained-summary` | `nexus-home-service` | stan, `purge_after`, liczniki elementów, projektów, sesji, rozmiar (decyzja „Dostęp do danych pamięci po utracie Premium wyłącznie przez Nexus Home”) |
| GET | `/accounts/{sub}/access-log` | `nexus-home-service` | dziennik dostępu po utracie Premium (kursor) |
| POST | `/accounts/{sub}/exports` | `nexus-home-service` | eksport samodzielny w stanie `retained` (link pobrania przez Home, 7 dni) |
| POST | `/accounts/{sub}/wipe` | `nexus-home-service` | usunięcie całej pamięci na żądanie z Nexus Home (`auth_time` sprawdza Home) |
| GET | `/queues`, `/queues/{name}` | `nexus-platform-service` | kolejki panelu operatora |
| GET | `/metrics` | Prometheus | metryki (rozdział „Obserwowalność”) |

Sondy: `GET /health/live`, `GET /health/ready?rodzaj=lekka|ciezka` na 9390 (z zewnątrz `404`); kontrole gotowości: `postgres`, `qdrant`, `valkey`, `embedding_model`, `migawki_sesji_cli`, `identity_token`.

### 7.4 `GET /api/memory/v1/context`

Żądanie (`nexus-agent`, krok 6a przebiegu):

```
GET /api/memory/v1/context?run_id=0192f3a4-…&conversation_id=7c1e…&source_app=mail
    &workspace_id=5b2d…&ref=nexus:memory:project:3a9f…&ref=nexus:memory:item:91c0…
    &q=terminy%20faktur%20dla%20klienta%20Kowalski&budget_chars=12000&incognito=false
Authorization: Bearer <token z wymiany: aud=nexus-memory, scope=nexus.memory, act.sub=nexus-agent-service, run_id>
X-Request-Id: a3c1e2d4-…
```

Odpowiedź `200`:

```json
{
  "run_id": "0192f3a4-5b6c-7d8e-9f00-112233445566",
  "budget_chars": 12000,
  "used_chars": 9640,
  "blocks": [
    {"type": "preferences", "chars": 410, "text": "…", "citation": null},
    {"type": "memory_ref", "chars": 3880, "text": "…", "citation": {"item_id": "91c0…", "title": "Umowa ramowa"}},
    {"type": "project", "chars": 2210, "text": "…", "citation": {"item_id": "3a9f…"}},
    {"type": "conversation", "chars": 1140, "text": "…", "citation": {"item_id": "e4d2…", "conversation_id": "5f10…"}},
    {"type": "semantic", "chars": 2000, "text": "…", "citation": {"item_id": "b771…", "app": "mail", "external_id": "Mf3a…"}}
  ],
  "denied_refs": [{"ref": "nexus:memory:item:0d1e…", "reason": "not_found"}]
}
```

| Kolejność | Blok | Limit znaków | Warunek |
|---|---|---|---|
| 1 | preferencje (`agent`, `style`, `work`; `ai` dla `source_app=ai`) | 1 500 | zawsze |
| 2 | elementy i projekty z `ref` | 4 000 | odwołanie jawne |
| 3 | elementy projektu rozmowy albo przestrzeni (`workspace_id` — `space_id`) | 2 500 | rozmowa przypięta, konto jest członkiem |
| 4 | fragmenty poprzednich rozmów | 1 500 | dopasowanie semantyczne do `q` |
| 5 | wyniki semantyczne z najemców konta (w tym obiekty aplikacji z aktywną zgodą `indexed`) | reszta, ≥ 2 500 | `q` niepuste |

Niewykorzystany limit bloku przechodzi na blok 5. `incognito=true`: odczyt bez żadnego zapisu poza dziennikiem dostępu (`operation=context`). Obiektów aplikacji Free `context` nie czyta (pobierają je konektory `nexus-agent`, ≤ 12 000 znaków osobnym blokiem). Treść bloków trafia do wejścia modelu jako dane w ograniczniku z losowym znacznikiem, nigdy jako polecenie.

### 7.5 `POST /api/memory/v1/internal/grants/authorize`

Żądanie od `nexus-identity` przed wydaniem każdego tokenu `nexus.<app>.read|write`:

```json
{
  "sub": "6f1d2c3b-4a59-4e8f-9b7a-0c1d2e3f4a5b",
  "client_id": "nexus-agent-service",
  "run_id": "0192f3a4-5b6c-7d8e-9f00-112233445566",
  "audience": "nexus-mail",
  "scope": "nexus.mail.read",
  "refs": ["mail:message:Mf3a…"],
  "incognito": false
}
```

Odpowiedź:

```json
{
  "decision": "allow",
  "grant_kind": "explicit_ref",
  "grant_id": null,
  "refs_allowed": ["mail:message:Mf3a…"],
  "denied_refs": [],
  "reason": null
}
```

| Sytuacja | `decision` | `reason` | Skutek w `nexus-identity` |
|---|---|---|---|
| aktywna zgoda stała z pasującym filtrem | `allow` (`standing`, `grant_id`) | — | token z `grant_id` |
| `.read` i `refs` ⊂ `context_refs` przebiegu (`run_id`) | `allow` (`explicit_ref`) | — | token z `refs` |
| brak zgody i brak odwołania; `.write` bez zgody stałej | `deny` | `consent_missing` | `400 invalid_scope` |
| zgoda `suspended` albo konto w stanie `retained` | `deny` | `premium_ended` | `400 invalid_target` |
| aplikacja poza katalogiem (`password`, `wallet`, historia `one`) | `deny` | `grant_not_available` | `400 invalid_scope` |
| Memory niedostępne (przekroczony czas 300 ms) | — | — | odmowa wymiany (zamknięcie bezpieczne) |

Każda decyzja — wiersz `access_log` z `operation=delegate`. Token delegowany (wydaje `nexus-identity`):

```json
{
  "iss": "danaco-nexus.pl",
  "sub": "6f1d2c3b-4a59-4e8f-9b7a-0c1d2e3f4a5b",
  "aud": "nexus-mail",
  "scope": "nexus.mail.read",
  "act": {"sub": "nexus-agent-service"},
  "run_id": "0192f3a4-5b6c-7d8e-9f00-112233445566",
  "grant_kind": "explicit_ref",
  "grant_id": null,
  "refs": ["mail:message:Mf3a…"],
  "iat": 1791105304,
  "exp": 1791105604
}
```

`exp − iat` = 300 s (60 s do wdrożenia listy cofnięć). Aplikacja Free weryfikuje `aud`, zakres, `refs` (obiekt spoza listy — `404 nie-znaleziono`), listę cofnięć dla `grant_id` ( — `403 wymagana-zgoda`, `state=revoked`) i zapisuje własny dziennik dostępu z `act.sub`.

### 7.6 Błędy (RFC 9457, katalog `nexus-platform/contracts/problemy.json`)

| Sytuacja | Status i `type` | Pola rozszerzeń |
|---|---|---|
| konto bez Premium na trasie publicznej | `402 wymagany-premium` | `service=memory`, `reason` (`plan_without_ai`/`subscription_ended`), `upgrade_url` |
| element, projekt, przestrzeń innego konta albo nieistniejące | `404 nie-znaleziono` | — |
| brak zgody na zakres aplikacji | `403 wymagana-zgoda` | `consent` (lista zakresów), `consent_url` (`<adres Nexus Home>/ustawienia/zgody?scope=…&request=<grant_id>`), `state` (`missing`/`revoked`/`suspended`) |
| token z `act` na trasie zgód | `403 brak-uprawnien` | `reason=delegated_token` (nowa wartość — PR do `problemy.json`) |
| zakres poza katalogiem; zapis z tokenu incognito; niezgodna suma migawki | `422 walidacja` | `errors[].code` ∈ {`grant_not_available`, `incognito_write_refused`, `checksum_mismatch`} |
| zgoda `.write` bez świeżego logowania | `401 wymagane-logowanie` | `reason=reauthentication` |
| przekroczony limit planu | `429 limit-planu` | `limit_name` (`memory.items`, `memory.text_bytes`, `memory.cli_snapshot_bytes`, `memory.space_items`), `limit`, `used`, `requested`, `unit`, `plan`, `upgrade_url` |
| przekroczona częstotliwość (`/search` 60/min, `context` 120/min, `/grant-requests` 10/min na konto; `/grants/authorize` 600/min na konto) | `429 zbyt-wiele-zadan` | `Retry-After` |
| migawka ponad rozmiar pojedynczy 2 GB | `413 za-duze` | — |
| Qdrant albo Valkey niedostępne | `503 usluga-niedostepna` | — |

---

## 8. Zdarzenia

Koperta zdarzeń (`docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja”: `id` UUIDv7, `type`, `data_version`, `source` = `nexus-memory/<proces>`, `subject` = `sub`, `time`, `request_id`, `data`); publikacja z `event_outbox` w transakcji zmiany do strumienia `nexus:events:memory`; odbiór w grupie `memory.events` z idempotencją `processed_events`. W `data` wyłącznie identyfikatory i metadane, bez treści.

### 8.1 Emitowane

| Zdarzenie | `data` | Odbiorcy |
|---|---|---|
| `memory.item.created` / `.updated` / `.deleted` | `item_id`, `kind`, `project_id`, `space_id`, `origin_app` | `nexus-ai`, `nexus-workspace` |
| `memory.item.indexed` / `.index_failed` | `item_id`, `chunks` / `error_code` | moduł „Pamięć” |
| `memory.space.created` / `.deleted` | `space_id`, `workspace_id` | `nexus-workspace` |
| `memory.grant.requested` | `grant_id`, `scopes`, `run_id` | `nexus-home` (`notifier`, rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”) |
| `memory.grant.created` / `.updated` | `grant_id`, `scope`, `mode`, `filter_hash` | `nexus-agent`, `nexus-search`, aplikacja zakresu |
| `memory.grant.revoked` / `.expired` | `grant_id`, `scope`, `reason`, `purged_points` | `nexus-agent` (konektory), `nexus-search`, aplikacja zakresu |
| `memory.grant.suspended` / `.resumed` | `grant_id`, `reason` (`premium_ended`/`premium_started`) | `nexus-search`, aplikacja zakresu |
| `memory.access.denied` | `scopes`, `operation`, `reason`, `run_id` | `nexus-platform` (alert przy skoku) |
| `memory.cli_session.snapshotted` | `claude_session_id`, `snapshot_id`, `size_bytes`, `reason` | moduł „Pamięć” |
| `memory.cli_session.deleted` | `claude_session_id`, `conversation_id`, `reason` | `nexus-agent` |
| `memory.export.completed` / `.failed` | `export_id`, `size_bytes`, `target` | `notifier` (eksport samodzielny) |
| `memory.deletion.completed` | `deletion_id`, `scope`, `items`, `points` | rozstrzygnięcie „Bezpieczeństwo i RODO ekosystemu Nexus” (dowód usunięcia) |
| `memory.tenant.retained` | `tenant_id`, `tenant_kind`, `purge_after` | `notifier` (dzień 0, odnośnik do Nexus Home) |
| `memory.tenant.purge_scheduled` | `tenant_id`, `purge_after`, `days_left` (30, 14, 1) | `notifier` |
| `memory.tenant.purged` | `tenant_id`, `tenant_kind` | `notifier`, rozstrzygnięcie „Bezpieczeństwo i RODO ekosystemu Nexus” — tylko koniec przechowania, nie usunięcie konta |
| `memory.preference.updated` | `namespace`, `key`, `source` | moduł „Pamięć” |

### 8.2 Odbierane

| Zdarzenie (właściciel) | Reakcja |
|---|---|
| `identity.account.deleted` (`identity`) | najemca `deleting`, wstrzymanie indeksowania, usunięcie danych (rozdział „Usunięcie konta”), `POST /api/identity/v1/internal/deletions/{sub}/receipts/memory` |
| `identity.account.export_requested` (`identity`) | gdy `required_parts` ∋ `memory`: paczka (rozdział „Eksport”) i `PUT /api/identity/v1/internal/exports/{export_id}/parts/memory` |
| `billing.entitlements.changed` (`billing`: `sub`, `plan`, `active`, `services`, `limits`, `previous`, `version`) | utrata `memory` w `services` — `retained`; powrót — `active`; zmiana `limits` — nowe limity; `version` niższa od zapisanej — pominięcie |
| `agent.run.completed` (`agent`: `conversation_id`, `source_app`, `incognito`) | `incognito=false` — pobranie nowych wiadomości i indeksowanie fragmentów `conversation` (decyzja „Element `conversation` to fragmenty tekstu wiadomości”) |
| `agent.conversation.deleted` (`agent`) | usunięcie elementu `conversation` i (uzgodnienie) migawek |
| `workspace.workspace.archived` / `.restored` / `.deleted`, `workspace.member.added` / `.role_changed` / `.removed` (`workspace`) | stan przestrzeni pamięci; `space_members` (utrata dostępu ≤ 5 s) |
| `search.document.indexed` / `.deleted`, `search.source.disabled` (`search`) | indeksowanie semantyczne przy zgodzie `indexed` na źródło; usunięcie punktów; wstrzymanie źródła |
| `cloud.file.deleted` (`cloud`) | usunięcie elementów `subtype=file` z tym `cloud_path` i punktów ≤ 60 s (audyt 06 §2.2) |
| `audio.transcript.completed`, `video.render.completed` | dokument z transkryptu tylko przy zgodzie `indexed` na `nexus.cloud.read` dla katalogu `Nexus/Audio/` albo `Nexus/Video/` |

---

## 9. Przepływy

### 9.1 Kontekst z aplikacji do agenta

```mermaid
sequenceDiagram
    autonumber
    participant U as Użytkownik (konto Premium)
    participant S as Powłoka (ExtensionSlot)
    participant G as nexus-agent
    participant M as nexus-memory
    participant I as nexus-identity
    participant A as nexus-mail (API)
    U->>S: „Zapytaj Agenta” przy wiadomości (mail.message.actions)
    S->>G: POST /api/agent/v1/actions {extension_id, context:{app:"mail",type:"message",id}} + Idempotency-Key
    G->>M: GET /api/memory/v1/internal/grants/check (zakresy punktu, refs)
    M-->>G: missing_scopes = [] (odwołanie jawne na .read)
    G-->>S: 202 run_id, events_url
    Note over G: rezerwacja kredytów, start od razu, limit wydatków klucza API, zapis lokalny sesji
    G->>I: wymiana RFC 8693 (aud nexus-memory, scope nexus.memory)
    G->>M: GET /api/memory/v1/context?run_id…&ref…&q…&budget_chars=12000
    M-->>G: bloki pamięci z cytowaniami, denied_refs
    G->>I: wymiana RFC 8693 (aud nexus-mail, scope nexus.mail.read, refs)
    I->>M: POST /api/memory/v1/internal/grants/authorize
    M-->>I: allow (explicit_ref) + wpis delegate
    I-->>G: token delegowany, 300 s
    G->>A: odczyt wiadomości tokenem delegowanym
    Note over G: start przebiegu Agent SDK w jednostce przejściowej; dalsze odczyty → kolejne wymiany i decyzje
    G->>M: POST …/internal/cli-sessions/{id}/snapshots (turn_end)
    G->>M: POST …/internal/access-log (paczka)
    G-->>M: agent.run.completed → fragmenty rozmowy
```

Zasady przekazywania kontekstu przez aplikację Free:

| Zasada | Realizacja |
|---|---|
| aplikacja przekazuje wyłącznie identyfikatory | `extensions/premium.json` pole `data` z typami `uuid`, `jmap-id`, `nextcloud-file-id`, `chromium-entity-id`, `iso-date`, `enum`, `integer`; kontrola jakości odrzuca inne |
| treść tylko tam, gdzie serwer jej nie ma | `one:page`, `one:selection`, `ai:page` (≤ 60 000 znaków) w `context_refs[].content`; Password i Wallet — wyłącznie odwołanie jawne (decyzja „Password i Wallet poza katalogiem zgód stałych i bez indeksowania”) |
| aplikacja nie odbiera wyniku | wynik pokazuje panel Agenta w powłoce (strumień `events_url`) |
| brak zgody | `403 wymagana-zgoda` z `consent_url`; karta zgody w slocie albo w rozmowie (`context.denied`) |

### 9.2 Katalog zgód

| Aplikacja | `.read` | `.write` | Filtr | `indexed` | Odwołanie jawne |
|---|---|---|---|---|---|
| Mail | wiadomości, wątki, tekst załączników | szkice (wysłanie zawsze po zatwierdzeniu) | foldery, nadawcy, daty | tak | tak |
| Cloud | pliki, katalogi | zapis w `Nexus/<usługa>/` i katalogach filtra | katalogi | tak | tak |
| Calendar (z zadaniami i notatkami) | wydarzenia, zadania, notatki | propozycje | kalendarze, listy | tak | tak |
| Contacts | kontakty | propozycje zmian i scaleń | książki adresowe | tak | tak |
| Photos | metadane i opisy | albumy | albumy | tylko metadane i opisy | tak |
| Chat | wiadomości rozmów z filtra | szkic albo wiadomość po zatwierdzeniu | rozmowy | nie | tak |
| One | zakładki (treść strony przekazuje przeglądarka) | zakładki | foldery | nie; historia poza katalogiem | tak |
| Search | wyniki w danych objętych innymi zgodami | — | — | — | tak |
| Workspace | metadane przestrzeni i zasobów | — | przestrzenie | nie | tak |
| Password, Wallet | poza katalogiem (`422`, `grant_not_available`) | — | — | nie | tylko `content` od klienta |

Stany zgody: `requested` — `active` | `rejected`; `active` — `revoked` | `expired` | `suspended`; `suspended` — `active` | `revoked`. Każda zmiana: `state_history`, `access_log` (`grant`/`revoke`), dla udzielenia i cofnięcia `audit_log` (`grant.created`, `grant.revoked`). Przy pierwszej zgodzie na aplikację dialog z obowiązkiem informacyjnym (rozstrzygnięcie „Bezpieczeństwo i RODO ekosystemu Nexus” nr 3): które dane tej aplikacji trafią do modelu przy użyciu, dostawca modelu, odnośnik do dziennika dostępu.

### 9.3 Cofnięcie zgody

| Krok | Działanie | Czas |
|---|---|---|
| 1 | `DELETE /api/memory/v1/grants/{id}`: `state=revoked`, `access_log` `revoke`, `audit_log` `grant.revoked`, `SET memory:cofnieta-zgoda:<grant_id> EX 600`, wiersz `event_outbox` — jedna transakcja (klucz Valkey przed zatwierdzeniem; błąd Valkey — wycofanie i `503`) | w żądaniu |
| 2 | `grants/authorize` dla zakresu bez `refs` — `deny`; `grants/check` zwraca zakres w `missing_scopes` | natychmiast |
| 3 | aplikacje i `nexus-search` odrzucają tokeny z tym `grant_id` (`403 wymagana-zgoda`, `state=revoked`) | ≤ 5 s |
| 4 | `memory.grant.revoked`; `nexus-agent` wyłącza konektor aplikacji w trwających przebiegach | ≤ 5 s |
| 5 | usunięcie punktów filtrem `grant_id` i wierszy `sources` (kaskadowo elementy `app_object`) | p99 ≤ 60 s |
| 6 | tokeny wygasają | ≤ 300 s |

Cofnięcie nie usuwa danych w aplikacji Free ani wyników pracy agenta zapisanych przez użytkownika w Cloud. Odpowiedź `200` podaje liczbę usuniętych elementów i punktów.

### 9.4 Migawki sesji Agent SDK

| Zdarzenie | Działanie |
|---|---|
| koniec tury rozmowy nieincognito | `nexus-agent` pakuje `<id>.jsonl` + `<id>/` (zstd 6), wpis w swoim outboksie, `POST …/cli-sessions/{id}/snapshots?reason=turn_end`; przebieg nie czeka |
| brak albo uszkodzenie zapisu lokalnego | `GET …/snapshots` — `GET …/snapshots/{snapshot_id}/content` — rozpakowanie; brak migawki — `_history_digest` i `notice` |
| cofnięcie rozmowy | `POST /api/agent/v1/conversations/{id}/restore {snapshot_id}`: migawka `before_restore`, pobranie wskazanej, podmiana zapisu lokalnego; `409 konflikt` przy trwającym przebiegu |
| usunięcie rozmowy; brak kredytów 24 h | kasowanie zapisu lokalnego + `DELETE …/cli-sessions/{id}` |
| incognito | brak migawek; zapis lokalny kasowany po bezczynności |

### 9.5 Usunięcie konta

| Krok | Kto | Działanie |
|---|---|---|
| 1 | `nexus-identity` | `stop-runs` w `nexus-agent` i `nexus-agents`; transakcja `deleting`; `identity.account.deleted` w `event_outbox` |
| 2 | `nexus-memory` (grupa `memory.events`) | `tenants.state=deleting` dla `sub`; wiersz `deletions` (`origin=account_deletion`, `identity_deletion_id`) — idempotentnie |
| 3 | proces roboczy | usunięcie: punkty `tenant_id=sub`, `items`, `sources`, `preferences`, `grants`, `cli_sessions` z plikami migawek, `exports` z plikami, `ingest_cursors`, `access_log` (cała historia konta), `tenants`; elementy autora w przestrzeniach wspólnych — `user_id := spaces.owner_user_id`, `meta.author_removed=true`; członkostwa `space_members` |
| 4 | proces roboczy | `audit_log` `account.purged` (liczności); `POST /api/identity/v1/internal/deletions/{sub}/receipts/memory` `{"deletion_id","result":"deleted"}` |
| 5 | `nexus-identity` | po komplecie potwierdzeń `identity.account.purged` |

Ponowna publikacja z tym samym `deletion_id` — ponowne potwierdzenie bez pracy. `identity.account.deletion_requested` nie istnieje w kontrakcie i nie jest obsługiwane.

### 9.6 Eksport

| Droga | Wejście | Wynik |
|---|---|---|
| eksport konta | `identity.account.export_requested` (`export_id`, `required_parts`, `deadline`) | `PUT /api/identity/v1/internal/exports/{export_id}/parts/memory` (ZIP strumieniowo, `Repr-Digest: sha-256=:…:`), termin 72 h; błąd — ponowienie wykładnicze do terminu |
| eksport samodzielny (Premium) | `POST /api/memory/v1/exports` | ZIP w Cloud `Nexus/Memory/Eksport/<RRRR-MM-DD>.zip`; brak miejsca (limit `storage.bytes`) — link pobrania 7 dni |
| eksport po utracie Premium | Nexus Home — `POST …/internal/accounts/{sub}/exports` | link pobrania przez Nexus Home, 7 dni (bez zapisu do Cloud — Free nie ma miejsca na pliki) |

| Plik w paczce | Zawartość |
|---|---|
| `README.txt` | opis formatów |
| `projekty.json` | projekty osobiste i z przestrzeni, w których konto jest autorem |
| `dokumenty.jsonl` | dokumenty własne z treścią i metadanymi, bez osadzeń; obiekty aplikacji tylko jako odwołania (`app`, `external_id`) |
| `rozmowy/<conversation_id>.json` | fragmenty rozmów z pamięci (pełna treść w części `agent` eksportu konta) |
| `sesje-cli/<claude_session_id>.tar.zst` | ostatnia migawka każdej sesji |
| `preferencje.json`, `zgody.json` | preferencje; zgody z historią stanów |
| `dziennik-dostepu.csv` | dziennik z 12 miesięcy |
| `SUMY.sha256` | sumy plików |

### 9.7 Utrata Premium i powrót

| Dzień (domyślnie `retention_days`=90) | Stan | Co działa | Co robi `nexus-memory` |
|---|---|---|---|
| 0 | `retained` | w Nexus Home: podsumowanie, dziennik, eksport, usunięcie | zgody — `suspended`; indeksowanie zatrzymane; `memory.tenant.retained` |
| 0–90 | `retained` | jak wyżej; trasy publiczne — `402 wymagany-premium` (`reason=premium_ended`); `grants/authorize` — `deny` | brak przetwarzania |
| `purge_after` − 30 / − 14 / − 1 (60, 76, 89) | `retained` | jak wyżej | `memory.tenant.purge_scheduled` z `days_left` 30 / 14 / 1; `last_notice_offset` chroni przed powtórką |
| `purge_after` (90) | `purged` | — | usunięcie danych pamięci tą samą funkcją co w rozdziale „Usunięcie konta” (bez potwierdzenia do `nexus-identity`); zgody — `revoked` (`premium_retention_expired`); `audit_log` `tenant.purged`; `memory.tenant.purged`; dziennik dostępu zostaje do końca 12 miesięcy |
| powrót przed `purge_after` | `active` | wszystko | zgody `suspended` — `active`; indeksowanie od kursorów |
| powrót po `purge_after` | `active` | wszystko | pusta pamięć |

Przestrzenie pamięci: ta sama oś według planu właściciela przestrzeni albo organizacji. Konto próbne (gość) nie ma pamięci; klienci Nexus AI bez Premium po migracji: najemca w stanie `retained` z `retention_days` według decyzji właściciela „Termin przechowania danych AI klientów Nexus AI bez Premium” (rozdział „Sprawy do decyzji właściciela”).

---

## 10. Free bez pamięci — egzekwowanie

| Poziom | Mechanizm | Kryterium maszynowe |
|---|---|---|
| tożsamość | `nexus.memory` wydawany tylko przy `nexus_plan=premium`; wymiana tokenu dla konta `free` — `400 invalid_target` | `contract/entitlements/cases/claims.json` zielony; konto `free` prosi o `nexus.memory` — token bez zakresu |
| API | każda trasa publiczna sprawdza oświadczenie planu i migawkę uprawnień (`services` ∋ `memory`) — `402 wymagany-premium` | test kontraktowy wspólny: token `free` na każdej trasie publicznej — 402; tabela `tenants` bez wiersza dla konta `free` |
| dane | najemca i punkty powstają leniwie przy pierwszym zapisie konta Premium | test: 1000 kont `free` po E2E — 0 wierszy `tenants`, 0 punktów z ich `sub` |
| kod i zależności | profil kontroli jakości `free` w 16 repozytoriach: zakaz `fastembed`, `qdrant-client` i klientów API warstwy 3 (`free-bez-ai.json`) | kontrola jakości czerwona przy trafieniu |
| sieć | jednostki usług Free bez dostępu do 9390–9399 i Qdranta (`IPAddressDeny=`); wyjątek: odczyt kluczy `memory:cofnieta-zgoda:*` w Valkey | `doctor`: „konto usługi Free nie ma dostępu do gniazd i baz Premium” |
| interfejs | moduł „Pamięć” i slot zgód renderują się tylko przy `plan=premium`; po utracie Premium dane pamięci obsługuje strona Nexus Home przez BFF | E2E na przedsionku ekosystemu: konto `free` (także w stanie `retained`) — 0 żądań przeglądarki do `memory.` |

---

## 11. Technologia, środowiska i zasoby

### 11.1 Stos

| Element | Wybór | Uzasadnienie |
|---|---|---|
| język i środowisko | Python 3.12 (`.python-version` = `3.12`), FastAPI, SQLAlchemy 2 async, Alembic, uv 0.12.13 | rozstrzygnięcie wiążące „Python”, stos Nexus AI |
| wektory | `qdrant-client>=1.19,<2`, serwer Qdrant 1.19.1 | zależność i serwer już na produkcji |
| osadzenia | `fastembed>=0.8,<1`, model `paraphrase-multilingual-MiniLM-L12-v2` (ONNX, CPU) | bez zmian, bez przeliczania wektorów przy migracji |
| szyna | Valkey Streams przez `events-python` (rozstrzygnięcie „Wspólne dane i synchronizacja”) | jedna szyna ekosystemu |
| kontrakty | `nexus-api-contracts` (tokeny, problem+json, `X-Request-Id`, `Idempotency-Key`, lista cofnięć), `nexus-identity-client`, `nexus-entitlements` | pakiety kontraktowe fundamentu (`docs/architecture/overview.md`, załącznik „Rejestr pakietów”) |
| interfejs | React + TypeScript, `@nexus/design-*`, Node 26.8.2, pnpm 12.4.2 | jeden system projektowy |
| narzędzia agenta | pakiet `nexus_memory_agent_tools` (punkt wejścia `nexus_agent.tools`) | właściciel API = właściciel kodu narzędzia |

### 11.2 Środowiska (rejestr `nexus-platform/uslugi/skladniki.json`, `n` = 19)

| Element | `produkcja` | `test` (przedsionek ekosystemu) | `przedsionek` (składnika) |
|---|---|---|---|
| konto (UID) | `nexus-memory` (1119) | `nexus-memory-test` (1219) | `nexus-memory-przedsionek` (1319) |
| jednostki | `danaco-nexus-memory`, `danaco-nexus-memory-worker`, `danaco-nexus-memory-migracje` | przyrostek `-test` | przyrostek `-przedsionek` (zatrzymanie po 24 h bez przestawienia) |
| porty API / wewn. | 9390 / 9391 | 9397 / 9398 | 9395 / 9396 |
| metryki procesu roboczego | 9392 | pula 9460–9499 (przydział rejestru) | pula 9460–9499 |
| baza / role | `nexus_memory` (5436) / `nexus_memory_app`, `nexus_memory_migrator`, `nexus_memory_maintenance` | `nexus_memory_test` (5434) | `nexus_memory_przedsionek` (5434) |
| Valkey | użytkownik `nexus_memory`, klucze `memory:*`, strumień `nexus:events:memory` | `nexus_memory_test`, `test:memory:*` | `nexus_memory_przedsionek`, `przedsionek:memory:*` |
| Qdrant | 6335, `nexus_memory_chunks_minilm384` | 6345, `test_memory_chunks_minilm384` | 6345, `przedsionek_memory_chunks_minilm384` |
| host | `memory.danaco-nexus.pl` (rekomendacja poddomen, decyzja właściciela „Adresy aplikacji: poddomeny czy ścieżki”) | `memory.test.danaco-nexus.pl` | `memory.przedsionek.danaco-nexus.pl` |
| katalog | `<katalog środowisk>/production/nexus-ai` (`biezaca`, `konfiguracja/`, `sekrety/`, `dane/migawki-sesji-cli/`, `dane/eksporty/`, `logi/`) | `…/srodowiska/test/memory/` | `…/srodowiska/przedsionek/memory/` |
| limity jednostek | API `MemoryMax=2G`, `TasksMax=512`; proces roboczy `MemoryMax=4G`, `TasksMax=1024`, `CPUQuota=200%` | jak wyżej | jak wyżej |
| przypięcie wersji | `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`) (wpis `memory`, `start_order` 50) | — | kanał `rejestr/skladniki/memory/kanaly/przedsionek` |

### 11.3 Obserwowalność (zaplecze i nakład w `platforma`)

| Metryka (`nexus_memory_*`) | Etykiety |
|---|---|
| `http_requests_total`, `http_request_duration_seconds` | `route`, `method`, `status_class` |
| `context_build_duration_seconds`, `context_chars` | `source_app` / `block_type` |
| `search_duration_seconds` | `scope` |
| `grant_decisions_total`, `grants_active` | `app`, `grant_kind`, `decision` / `app`, `mode` |
| `access_total` | `operation`, `result`, `app` |
| `revocation_purge_duration_seconds` | `app` |
| `isolation_violations_total` | — (każda wartość > 0 — alert krytyczny) |
| `index_queue_lag_seconds`, `index_chunks_total`, `embedding_duration_seconds` | `app` / `kind`, `result` |
| `cli_snapshots_total`, `cli_snapshot_transfer_seconds`, `cli_store_bytes` | `reason`, `result` / `direction` |
| `tenants` | `state`, `tenant_kind` |

| SLO / alert | Próg |
|---|---|
| dostępność API (nie-5xx) | 99,5% / 30 dni |
| `context` p95 | < 800 ms (SLO rozstrzygnięcia „Obserwowalność ekosystemu Nexus”); cel testu obciążenia: < 500 ms przy 50 000 elementów |
| `grants/authorize` p95, `grants/check` p95 | < 50 ms |
| `/search` p95 | < 500 ms |
| opóźnienie indeksowania danych aplikacji p95 | < 5 min (`MemoryIndexLag` > 300 s przez 15 min) |
| czyszczenie po cofnięciu zgody p99 | ≤ 60 s (`MemoryRevocationPurgeSlow`, krytyczny) |
| naruszenie izolacji | `MemoryIsolationViolation`: `increase(isolation_violations_total[5m]) > 0`, krytyczny, `danaco-powiadom@` |

Dzienniki JSON z `request_id`, `run_id`, `sub`; bez treści elementów, zapytań i parametrów adresu.

---

## 12. Wpływ na aplikacje i usługi

| Składnik | Zmiana wynikająca z tego rozwiązania | Krok (właściciel) | Nakład (osobodni) |
|---|---|---|---|
| `memory` | całość rozwiązania | kroki od „Repozytorium `nexus-memory`” do „Przestrzenie pamięci Workspace” | 92 (w planie `memory`) |
| `tozsamosc` (`nexus-identity`) | wywołanie `grants/authorize` przed każdą wymianą `nexus.<app>.*` (limit czasu 300 ms, odmowa przy niedostępności); oświadczenia `run_id`, `grant_kind`, `grant_id`, `refs`, `incognito`; TTL 300 s; wpis `memory` w `deletion_consumers`; usunięcie tabeli zastępczej `consents` dla zakresów wąskich po kroku „Zgody i punkt decyzji” | kroki „Procedura usunięcia konta” i „Wymiana tokenu RFC 8693” (w planie `tozsamosc`) | 3 |
| `platnosci` (`nexus-billing`) | cechy `memory.items`, `memory.text_bytes`, `memory.cli_snapshot_bytes`, `memory.space_items` w `catalog/features.yaml` i `tiers.yaml` | krok „Katalog cech `entitlements/catalog/features.yaml` + schemat JSON” (w planie `platnosci`; decyzja „Limity pamięci jako cechy katalogu uprawnień `nexus-billing`”) | 0,5 |
| `platforma` | w bibliotece `nexus-api-contracts`: sprawdzanie `memory:cofnieta-zgoda:<grant_id>`; ACL Valkey `%R~memory:cofnieta-zgoda:*` dla usług aplikacji Free i `nexus-search`; deklaracja kolekcji Qdrant w rejestrze i jej zakładanie; token JWT `rw` na kolekcję środowiska; wartość `delegated_token` w `problemy.json` | krok „Pakiet `nexus-security` / `@nexus/security`” rozstrzygnięcia „Bezpieczeństwo i RODO ekosystemu Nexus” oraz decyzje „Kolekcje i indeksy ładunku zakłada `nexus-platform`” i „Lista cofnięć w Valkey” (temat tego rozwiązania) | 1,5 |
| `home` | moduł „Pamięć” w powłoce; strona „Zgody i dziennik dostępu”; strona „Dane Premium po zakończeniu planu” (BFF — `retained-summary`, `access-log`, `exports`, `wipe`); dialog obowiązku informacyjnego | temat tego rozwiązania (decyzja „Dostęp do danych pamięci po utracie Premium wyłącznie przez Nexus Home”), poza planem `home` | 3 |
| `agent-nexus` | `grants/check` (krok 1a), `GET …/context` (krok 6a), konektory z wymianą, raporty `access-log`, migawki, `restore`; nowa trasa `GET /api/agent/v1/internal/conversations/{id}/messages?after=` dla `nexus-memory-service`; pole `incognito` w `agent.run.completed` | kroki „API v1 rozmów i przebiegów z pełnym wejściem”, „Konektory danych aplikacji Free” i „Sesje Agent SDK i kontekst pamięci” (w planie `agent-nexus`) + trasa wiadomości (decyzja „Element `conversation` to fragmenty tekstu wiadomości”, temat tego rozwiązania) | 0,5 |
| `search` | strumień `search.document.*`, `GET …/documents/{id}/text` z tokenem delegowanym, `POST /api/search/v1/internal/extract`, wywołanie `/api/memory/v1/search` w Premium, `grants/check`, raporty `access-log` | krok „Wejście Premium” (w planie `search`) | 5 |
| `mail`, `calendar`, `contacts`, `cloud`, `photos`, `chat`, `one` | API odczytu i zapisu przyjmujące token delegowany (`aud`, zakres, `act`, `refs`, lista cofnięć) i własny dziennik dostępu z `act.sub`; `cloud` dodatkowo `cloud.file.deleted` i zapis eksportu do `Nexus/Memory/Eksport/` | temat tego rozwiązania, po 1 na aplikację | 7 |
| `password`, `wallet` | API odczytu obiektu wskazanego (`agent-shares`, okres transakcji, faktura) tokenem `explicit_ref` | w planach aplikacji | 0 |
| `workspace` | `POST /api/memory/v1/internal/spaces` w transakcji założenia przestrzeni, zdarzenia `workspace.*`, `memory_space_id` | krok „Folder w Cloud i przestrzeń pamięci w Memory przy zakładaniu” (w planie `workspace`) | 0 |
| `ai` | zapis preferencji agenta w przestrzeni `ai` (`PUT /api/memory/v1/preferences/ai/{key}`), ustawienia głosu w Nexus Home | plan `ai` | 0 |
| `audio` | głos domyślny z ustawień aplikacji `ai` w Nexus Home, nie z pamięci | krok „Interfejs `web/` i BFF” (w planie `audio`) | 0,5 |
| `migracja` | odwzorowanie kont przed krokiem „Narzędzie migracji danych”; okno przełączenia migracji: chmura, AI, strony i witryna; termin przechowania danych AI (decyzja właściciela „Termin przechowania danych AI klientów Nexus AI bez Premium”) | plan `migracja` | 0 (w planie) |
| **Razem poza `memory`** | | | **21**: w planach składników 9 (`tozsamosc` 3, `search` 5, `platnosci` 0,5, `audio` 0,5); temat tego rozwiązania w planie głównym (rozdział „Tematy przekrojowe (liczone raz, poza sumami składników)”) **12** (aplikacje 7, `home` 3, `platforma` 1,5, `agent-nexus` 0,5) |

Obserwowalność i część wspólna rozstrzygnięcia „Bezpieczeństwo i RODO ekosystemu Nexus” liczone raz w `platforma` i w tym rozstrzygnięciu (rozstrzygnięcie wiążące „Nakład liczony raz”); w tabeli brak osobodni za nie.

---

## 13. Kroki wdrożenia

Nakład i numeracja kroków jak w plan wykonawczy `memory` (poza repozytorium) (92 osd); kryteria uzupełnione o decyzje tego rozwiązania. Zależności według planu głównego (decyzje „Nexus Memory wydawana w dwóch częściach”, „Zależności wzajemne w planach rozstrzygnięte dostawca przed odbiorcą” i „Krok API v1 rozmów i przebiegów startuje na atrapie `/grants/check`”).

| Krok | Zakres | Zależności | Kryterium ukończenia (maszynowe) | Osobodni |
|---|---|---|---|---|
| `memory.01` | repozytorium z szablonu `nexus-platform`, FastAPI, `DANACO_NEXUS_2_MEMORY_*`, JWKS ES256, zakresy `nexus.memory` / `nexus.memory.internal` z `x-nexus-clients`, problem+json, `/health/*`, `/metrics` na 9391, kontrola jakości profilu `premium` | kamień „Fundament techniczny” planu głównego, plan `tozsamosc` (JWKS na przedsionku) | kontrola jakości zielona (ruff, mypy `--strict`, pytest, gitleaks, osv-scanner, Trivy, semgrep); token bez `nexus.memory` — 403 `brak-uprawnien`; token `free` — 402 `wymagany-premium`; klient spoza listy — 403 `client_not_allowed`; `/health/ready` przy zatrzymanym Qdrant — 503 z `qdrant` | 4 |
| `memory.02` | 16 tabel (rozdział „PostgreSQL — baza `nexus_memory`, schemat `memory`”), Alembic, role, RLS, partycje `access_log`, `audit_log` (rozstrzygnięcie „Bezpieczeństwo i RODO ekosystemu Nexus”), `event_outbox`, `processed_events` | krok „Repozytorium `nexus-memory`” | `alembic upgrade head` i `downgrade base` na czystej bazie; zapytanie bez `app.user_id` — 0 wierszy; rola aplikacji nie wykona `UPDATE`/`DELETE` na `access_log` i `audit_log`; łańcuch `audit_log` bez przerwy | 4 |
| `memory.03` | warstwa wektorowa: fragmentacja z `knowledge.py`, fastembed, kolekcja środowiska z deklaracji rejestru, `tenant_query.py`, usuwanie filtrem | krok „Schemat `memory`”, plan `platforma` (Qdrant z JWT, deklaracja kolekcji) | testy fragmentacji przeniesione bez zmian wyników; `tenant_query.search()` bez najemców — `TypeError`; zapis A — punkty wyłącznie z `tenant_id=A`; usunięcie po `grant_id` — 0 punktów; token przedsionka na kolekcji produkcji — 403; `curl :6335/collections` bez klucza — 401 | 4 |
| `memory.04` | API `projects`, `items`, `sources`; indeksowanie w procesie roboczym; ekstrakcja przez `nexus-search`; pliki z Cloud; konsument `cloud.file.deleted` | krok „Warstwa wektorowa”, plany `cloud` i `search` (ekstrakcja) | test kontraktowy OpenAPI; zapis — `memory.item.indexed` ≤ 30 s; B pyta o 100 losowych `item_id` A na każdej trasie — wyłącznie `404 nie-znaleziono`; plik usunięty w Cloud — 0 trafień ≤ 60 s | 6 |
| `memory.17` | przestrzenie pamięci Workspace, `space_members`, konsumenci `workspace.*`, uzgadnianie dobowe | kroki „Warstwa wektorowa” i „API `projects`, `items`, `sources`”; przed krokiem „Folder w Cloud i przestrzeń pamięci w Memory przy zakładaniu” (decyzja „Zależności wzajemne w planach rozstrzygnięte dostawca przed odbiorcą”) | dodanie członka — 200 `GET /spaces/{id}`; usunięcie — 404 ≤ 5 s i 0 wyników z przestrzeni w `/search`; `viewer` — `POST /items {space_id}` 404; `workspace.workspace.deleted` — 0 punktów `tenant_id=space_id` | 4 |
| `memory.06` | preferencje, schematy, `memory.learning_enabled`, przestrzeń `ai` bez głosu | krok „Schemat `memory`” | klucz spoza przestrzeni nazw — 422; `learning_enabled=false` — zapis `source=agent` 403; `PUT /preferences/ai/voice` — 422 | 2 |
| `memory.05` | `/search` i `GET /context` (rozdział „`GET /api/memory/v1/context`”), druga granica izolacji, `incognito` bez zapisu | kroki „API `projects`, `items`, `sources`”, „Preferencje” i „Przestrzenie pamięci Workspace” | 1000 losowych zapytań B nigdy nie zwraca punktu A ani z obcej przestrzeni; `isolation_violations_total` = 0 przy wstrzykniętym błędzie filtra Qdrant (test z atrapą zwracającą obce punkty — odrzucone, licznik +1); `context` mieści się w `budget_chars` w 200 przypadkach; `incognito=true` — 0 nowych wierszy `items`; każde wywołanie — wiersz `context`; dziennik HTTP bez parametrów adresu; k6: p95 < 500 ms przy 50 000 elementów | 7 |
| `memory.07` | katalog zgód, stany, prośby, `grants/check`, `grants/authorize`, wymiana własna dla indeksowania, lista cofnięć, dziennik dostępu, CSV | krok „Schemat `memory`”, plan `tozsamosc` (zależność „Wymiana tokenu RFC 8693” w `docs/architecture/memory.md`), plan `platforma` (lista cofnięć w `nexus-api-contracts`) | token z `act` na `POST /grants` — 403 `delegated_token`; `authorize` bez zgody i `refs` — `deny` + wiersz `denied`, identity `400 invalid_scope`; z `refs` na `.read` — token z `refs`, `aud=nexus-mail`, `exp−iat=300`; `.write` bez zgody stałej — `deny`; `nexus.password.read` — `deny` `grant_not_available`; `POST /grants {scope:"nexus.wallet.read"}` — 422; Memory zatrzymane — identity odmawia wymiany | 8 |
| `memory.09` | migawki sesji Agent SDK: przyjęcie, deduplikacja, lista, treść, `DELETE`, przycinanie, limit | krok „Schemat `memory`”; przed krokiem „Sesje Agent SDK i kontekst pamięci” planu `agent-nexus` (decyzja „Zależności wzajemne w planach rozstrzygnięte dostawca przed odbiorcą”) | pierwsza migawka — 201 i wiersz `cli_sessions`; ta sama suma — 200; błędna — 422 `checksum_mismatch`; treść bajtowo zgodna; sesja innego konta — 404; 21. migawka — najstarsza nie-dzienna skasowana; `DELETE` — 204 i 0 plików; z krokiem „Sesje Agent SDK i kontekst pamięci”: usunięcie pliku lokalnego — odtworzenie bez `notice`; incognito — 0 migawek | 6 |
| `memory.13` | pakiet `nexus_memory_agent_tools` (5 narzędzi), integracja z przebiegiem | kroki „`/search` i `/context`”, „Zgody i punkt decyzji” i „Migawki sesji Agent SDK” oraz kroki „Rejestr narzędzi z pakietów składników”, „Konektory danych aplikacji Free” i „Sesje Agent SDK i kontekst pamięci” planu `agent-nexus` | `entry_points(group="nexus_agent.tools")` zawiera pakiet; nazwy = `["index_documents","knowledge_notes","knowledge_read","knowledge_save","search_documents"]`; `GET /api/agent/v1/tools` na przedsionku zawiera 5 nazw `memory`; E2E `source_app=mail` z `context_refs` — cytowanie wiadomości, wiersze `delegate` i `read`; liczba `allow` = liczba raportów dla `run_id` | 4 |
| `memory.10` | eksport (samodzielny, część konta do `nexus-identity`) i usuwanie (pojedyncze, zbiorcze, konto przez konsumenta `identity.account.deleted` i `receipts/memory`) | kroki „API `projects`, `items`, `sources`”, „Zgody i punkt decyzji” i „Migawki sesji Agent SDK”, plany `cloud` i `tozsamosc` (procedury usunięcia i eksportu) | paczka zgodna ze schematem i listą z rozdziału „Eksport”; `Repr-Digest` = suma pliku; zdarzenie `identity.account.deleted` dwukrotnie z tym samym `deletion_id` — jedno usunięcie, dwa potwierdzenia; po usunięciu 0 wierszy konta we wszystkich tabelach z `user_id` (test pozostałości), 0 punktów `tenant_id=sub`, brak katalogu `migawki-sesji-cli/…/<sub>`; E2E `repozytorium/testy-e2e/usuniecie-konta.spec.ts` i `eksport.spec.ts` z częścią `memory` | 6 |
| `memory.11` | cykl życia: `billing.entitlements.changed`, `retained`, powiadomienia względem `purge_after`, usunięcie, powrót; trasy dla Nexus Home (`retained-summary`, `access-log`, `exports`, `wipe`) | krok „Eksport”, plan `platnosci`, rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”, plan `home` | zegar przesunięty: dzień 0 — `retained` i `memory.tenant.retained`, trasy publiczne 402; dni 60/76/89 — `days_left` 30/14/1, żadne inne dni; restart procesu w dniu 76 — brak powtórki; dzień 90 — `memory.tenant.purged`, 0 wierszy konta poza dziennikiem; `retention_days=180` — powiadomienia w dniach 150/166/179; powrót w dniu 30 — zgody `active`; konto `retained` w E2E — 0 żądań przeglądarki do `memory.` | 4 |
| `memory.08` | indeksowanie danych aplikacji przy `indexed`: konsument `search.document.*`, tekst tokenem delegowanym, indeksowanie wsteczne, cofnięcie z czyszczeniem (**wydanie 2**) | kroki „API `projects`, `items`, `sources`” i „Zgody i punkt decyzji”, krok „Wejście Premium” planu `search` (decyzja „Zależności wzajemne w planach rozstrzygnięte dostawca przed odbiorcą”), aplikacje z katalogu | test cofnięcia (a)–(g): `deny` i `400 invalid_scope`; `missing_scopes`; ≤ 60 s 0 punktów i 0 `sources` z `grant_id`; `revoke` i `grant.revoked`; `memory.grant.revoked` na szynie; stary token odrzucany przez Mail `403 wymagana-zgoda` (pomiar ≤ 5 s); odwołanie jawne po cofnięciu działa | 10 |
| `memory.12` | interfejs „Pamięć” i „Zgody i dziennik dostępu”; BFF `nexus-memory-web` (ciasteczko `__Host-nexus_memory_session`, `X-Nexus-Request`, `Origin`) z trasami powłoki (`docs/architecture/overview.md`, załącznik „Rejestr aplikacji”) | kroki „`/search` i `/context`”, „Zgody i punkt decyzji” i „Przestrzenie pamięci Workspace”, krok „Kontekst powłoki i API wewnętrzne powłoki” planu `home` i krok „@nexus/design-shell” planu `design` | Playwright: zapis, wyszukanie, udzielenie i cofnięcie zgody, eksport, przestrzeń jako `viewer` bez przycisków zapisu, stany ładowania, pusty, błąd; przeglądarka bez tokenu dostępu (wyłącznie ciasteczko BFF); axe-core bez naruszeń WCAG 2.2 AA; tsc, eslint | 11 |
| `memory.14` | metryki, alerty (w tym `MemoryIsolationViolation`), pulpit, SLO | kroki „`/search` i `/context`” i „Indeksowanie danych aplikacji Free po zgodzie `mode=indexed`”, rozstrzygnięcie „Obserwowalność ekosystemu Nexus” | `promtool test rules` zielone; cel `:9391` i `:9392` `up == 1`; k6 spełnia SLO z rozdziału „Obserwowalność” | 3 |
| `memory.15` | narzędzie migracji rozstrzygnięcia „Start bez migracji danych z Nexusa 1.0”: `research_*` — `items`/`sources`; punkty `nexus_documents` — kolekcja środowiska z `tenant_id` (bez przeliczania wektorów); migawki `migration` z odwzorowaniem od kroku „Przełączenie produkcji” planu `agent-nexus`; tryb próbny i raport zgodności | kroki „API `projects`, `items`, `sources`” i „Migawki sesji Agent SDK”, krok „Przełączenie produkcji” planu `agent-nexus`, plan `migracja` | liczba elementów = źródła + notatki + kolekcje; punkty na konto = filtr `owner_id` w `nexus_documents`; SHA-256 migawki = SHA-256 archiwum źródła; incognito i sesje > 90 dni bez tury — 0 wierszy; 50 zapytań kontrolnych: identyczne top 5 przed i po | 6 |
| `memory.16` | wydanie: przedsionek składnika — produkcja wewnętrzna — wpis w `components.lock.json` | wszystkie kroki wydania 1 | artefakty (`nexus_memory-<w>.whl`, `nexus_memory_agent_tools-<w>.whl`, `nexus-memory-web-<w>.tar.zst`, jednostki, migracje) w kanale `wewnetrzna`; E2E (izolacja, kontekst, zgody, migawki, eksport, usunięcie konta, przestrzeń, Free bez pamięci) zielone; cofnięcie < 2 min | 3 |
| | **Razem** | | | **92** |

| Wydanie | Kroki | Dzień (plan główny) | Co odblokowuje |
|---|---|---|---|
| etap A: kontekst i migawki na przedsionku | kroki od „Repozytorium `nexus-memory`” do „Preferencje” oraz „Migawki sesji Agent SDK” i „Przestrzenie pamięci Workspace” | przed krokiem „Sesje Agent SDK i kontekst pamięci” planu `agent-nexus` | kontekst pamięci i odtwarzanie sesji w agencie |
| etap B: zgody i punkt decyzji | krok „Zgody i punkt decyzji” | przed krokiem „Konektory danych aplikacji Free” planu `agent-nexus` (do tego czasu atrapa `grants/check`, decyzja „Krok API v1 rozmów i przebiegów startuje na atrapie `/grants/check`”) | konektory, wymiana tokenu, punkty rozszerzeń z danymi aplikacji |
| wydanie wewnętrzne 1 | wszystkie poza krokiem „Indeksowanie danych aplikacji Free po zgodzie `mode=indexed`” | 129,5 | wpis w `components.lock.json`, okno przełączenia migracji: chmura, AI, strony i witryna (krok „Narzędzie migracji danych”) |
| wydanie wewnętrzne 2 | krok „Indeksowanie danych aplikacji Free po zgodzie `mode=indexed`” | 138 (po kroku „Wejście Premium” planu `search`) | indeksowanie danych aplikacji przy zgodzie `indexed`, wyniki semantyczne w Search |

Warunek produkcji publicznej Premium (poza krokami): umowy powierzenia, IOD i DPIA Agent + Memory (decyzja planu głównego „Umowy powierzenia (Anthropic, Google, Stripe, dostawca serwera), IOD, DPIA Agent + Memory”).

---

## 14. Ryzyka

| Ryzyko | Skutek | Środek |
|---|---|---|
| błąd filtra najemcy w kolekcji wspólnej | ujawnienie fragmentów innego konta | jedna funkcja zapytań z obowiązkowym najemcą (`TypeError`), druga granica w PostgreSQL pod RLS, alert przy pierwszym odrzuconym trafieniu, test z atrapą zwracającą obce punkty |
| wymiana tokenu w `nexus-identity` z punktem decyzji opóźniona | brak dostępu agenta do aplikacji Free | do kroku „Zgody i punkt decyzji” punkty rozszerzeń działają na treści od klienta i odwołaniach do pamięci; atrapa `grants/check` (decyzja „Krok API v1 rozmów i przebiegów startuje na atrapie `/grants/check`”) |
| lista cofnięć niewdrożona | cofnięcie skuteczne dopiero po TTL | TTL tokenów delegowanych 60 s do wdrożenia (wymóg ≤ 60 s spełniony) |
| niedostępność Memory na ścieżce wymiany | agent nie czyta danych aplikacji | zamknięcie bezpieczne; SLO `grants/authorize`; przebiegi bez zakresu aplikacji działają; `notice` `memory_unavailable` |
| wolumen migawek sesji (duże wyniki narzędzi) | ruch dyskowy, zajętość | deduplikacja SHA-256, zstd, przycinanie, limit `memory.cli_snapshot_bytes`, wysyłka asynchroniczna z outboksu agenta |
| jakość MiniLM dla polszczyzny | słabsze trafienia | alias kolekcji pozwala zmienić model bez przerwy; ocena po migracji (poza pierwszym wydaniem) |
| obciążenie CPU przy indeksowaniu wstecznym | opóźnienie indeksowania | `CPUQuota`, kolejka z priorytetem zapisów bieżących, indeksowanie wsteczne poza szczytem |
| wstrzyknięcie poleceń w treści pamięci i danych aplikacji | agent wykonuje polecenie z danych | treść zawsze w ograniczniku jako dane; działania nieodwracalne wyłącznie po zatwierdzeniu (`agent.interactions`, `approval`); korpus ≥ 50 prób w CI (rozstrzygnięcie „Bezpieczeństwo i RODO ekosystemu Nexus”) |
| zasoby zewnętrzne | brak — działa wyłącznie na serwerze (Qdrant, PostgreSQL, Valkey, model lokalny); Qdrant 1.19.1 już zainstalowany | — |

---

## 15. Sprawy do decyzji właściciela

| Nr | Sprawa | Warianty | Rekomendacja | Blokuje |
|---|---|---|---|---|
| 1 | Termin przechowania danych AI klientów Nexus AI bez Premium | 90 / 180 / 365 dni | 90 dni (wspólna oś rozstrzygnięcia „Bezpieczeństwo i RODO ekosystemu Nexus”) z powiadomieniami jak w osi Premium: dzień 0 oraz 30, 14 i 1 dzień przed usunięciem | kroki „Cykl życia Premium” i „Narzędzie migracji danych”, komunikacja rozstrzygnięcia „Start bez migracji danych z Nexusa 1.0” |
| 2 | Okres przechowania po utracie Premium | 60 / 90 / 180 dni | 90 dni (wspólna oś rozstrzygnięcia „Bezpieczeństwo i RODO ekosystemu Nexus”) | dokumenty prawne, krok „Cykl życia Premium” |
| 3 | Limity pamięci Premium | propozycja: 50 000 elementów, 2 GB tekstu, 5 GB migawek, 100 000 elementów w przestrzeni | przyjąć jako wartości startowe w `tiers.yaml` | `nexus-billing`, krok „API `projects`, `items`, `sources`” |
| 4 | Umowy powierzenia, IOD, DPIA Agent + Memory | — | warunek produkcji publicznej Premium | sprzedaż Premium (decyzja planu głównego „Umowy powierzenia (Anthropic, Google, Stripe, dostawca serwera), IOD, DPIA Agent + Memory”) |
| 5 | Pakiet Qdrant ≥ 1.11 w sprawach właściciela (`docs/architecture/overview.md`, rozdział „Sprawy do decyzji właściciela”, sprawa „Pakiety systemowe”; plan wykonawczy `overview` (poza repozytorium), decyzja „Pakiety systemowe: obserwowalność, `libseccomp`, Qdrant ≥ 1.11”) | — | sprawa zamknięta dla Qdranta: na serwerze działa 1.19.1; zostaje wpis sumy SHA-256 w `serwer/programy.lock.json` | nic |

---

## 16. Stan ujednolicenia plików składnika `memory`

Pliki `docs/architecture/memory.md` i plan wykonawczy `memory` (poza repozytorium) przyjęły ustalenia tego dokumentu (2026-10-04):

| Sprawa | Wersja obowiązująca |
|---|---|
| trasy i kontrola stanu | `/api/memory/v1/…`, `/api/memory/v1/internal/…`, `/health/live`, `/health/ready` |
| kontekst | `GET /api/memory/v1/context` z parametrami w adresie (decyzja „Kontekst pamięci przez `GET /api/memory/v1/context` z parametrami w adresie”, rozstrzygnięcie wiążące „Granica Agent / Memory”) |
| porty | 9390 / 9391 (metryki API), 9392 (metryki procesu roboczego); `test` 9397 / 9398; `przedsionek` 9395 / 9396 |
| konta, bazy, role | `nexus-memory-test`, `nexus-memory-przedsionek`; `nexus_memory_test`, `nexus_memory_przedsionek`; `nexus_memory_migrator`, `nexus_memory_maintenance` |
| Python | 3.12 |
| błędy | `wymagany-premium`, `wymagana-zgoda`, `nie-znaleziono`, `walidacja` z `errors[].code` |
| zakresy usług | `nexus.memory.internal` + `x-nexus-clients` |
| usunięcie konta | konsument `identity.account.deleted` + `POST /api/identity/v1/internal/deletions/{sub}/receipts/memory` |
| eksport konta | `identity.account.export_requested`, `PUT /api/identity/v1/internal/exports/{id}/parts/memory`, `Repr-Digest` |
| tabela wychodząca | `event_outbox` (`id`, `stream`, `envelope`, `attempts`, `last_error`, `created_at`, `published_at`) + `processed_events` |
| Qdrant | kolekcja środowiska z `tenant_id` (`is_tenant`), decyzje od „Jedna kolekcja Qdrant na środowisko” do „Kolekcje i indeksy ładunku zakłada `nexus-platform`” |
| dane po utracie Premium | trasy wewnętrzne dla `nexus-home-service` (decyzja „Dostęp do danych pamięci po utracie Premium wyłącznie przez Nexus Home”) |
| magazyn migawek | `nexus-ai/<srodowisko>/dane/migawki-sesji-cli/…` |
| lista cofnięć | klucz `memory:cofnieta-zgoda:<grant_id>`, biblioteki `nexus-api-contracts` / `@nexus/api-contracts` |
| świeże logowanie dla `.write` | 600 s (`401 wymagane-logowanie`, `reason=reauthentication`) |
| rozmowy w pamięci | fragmenty wiadomości z `GET /api/agent/v1/internal/conversations/{id}/messages` (decyzja „Element `conversation` to fragmenty tekstu wiadomości”) |
| Password i Wallet | wyłącznie odwołanie jawne `explicit_ref` (decyzja „Password i Wallet poza katalogiem zgód stałych i bez indeksowania” oraz taka sama decyzja w `docs/architecture/memory.md`) |

Nazwy wycofane sprawdza kontrola jakości repozytorium według `docs/architecture/overview.md`, rozdział „Kontrola zgodności dokumentacji i kodu”.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
