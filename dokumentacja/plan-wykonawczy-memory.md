# Plan wykonawczy — Nexus Memory (`memory`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `solutions/10-r10.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy okien O1–O3, kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `plan-wykonawczy-memory.md` (para: `architektura-memory.md`) |
| Składnik | `memory` — Nexus Memory, usługa Nexus Premium |
| Repozytorium | `nexus-ai/kod`, moduł `packages/memory` (repozytorium wewnętrzne aplikacji `nexus-ai`; w `DanacoGroup/danaco-nexus-2.0` jako `nexus-ai/` przez git subtree) |
| Pozycja w tabeli składników | `n = 19` (`architektura-nexus.md` rozdz. 0.3); wartości — `architektura-memory.md` rozdz. 0 |
| Warstwa | usługi Nexus Premium (warstwa 3): Agent Nexus, AI, Memory, Workspace, Builder, Studio, Video, Audio, Agents |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne i oznaczenia

Plan stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `architektura-nexus.md` (rozdz. 0.4 i zał. A); wartości składnika podaje `architektura-memory.md` rozdz. 0. Kroki mają identyfikatory `memory.01` …; zależności od innych planów zapisano identyfikatorami ich kroków, kroki rozwiązań przekrojowych — `r04.R01`, `r12.01`, `r13.01` … (`architektura-nexus.md` rozdz. 0.5).

## 1. Podsumowanie, etapy i kamienie milowe

| Pole | Wartość |
|---|---|
| Nakład składnika | **92 osobodni** (kroki `memory.01`–`memory.17`) |
| Nakład tematu r05 w innych składnikach | `tozsamosc` 3 (wymiana tokenu z punktem decyzji Memory), `search` 5 (w planie `search`), aplikacje Free z katalogu zgód po 1 (przyjmowanie tokenów delegowanych), `home` 2, `platforma` 1 (lista cofnięć, `app.space_ids`), `audio`/`ai` 0,5 |
| Nakład r13 przypisany do składnika | 2 osobodni netto (r13.13 0,5, r13.16 1, r13.22 0,5) |
| Ścieżka krytyczna składnika | `memory.01` → `.02` → `.03` → `.04` → `.17` → `.05` → `.12` → `.16` (43 osobodni); równolegle `.07` → `.08` (28 osobodni do gotowości `.08`); `.09` zaraz po `.02` (warunek `agent-nexus.25`) |
| Wejście | kamienie fundamentu 1–3; `tozsamosc` (wymiana tokenu z `/grants/authorize`); `search.15`; `workspace.07`; `agent-nexus.25` |

### 1.1 Etapy

| Etap | Kroki | Nakład (od) | Wynik etapu (kryterium) |
|---|---|---|---|
| E1. Repozytorium, dane, wektory | `memory.01`, `.02`, `.03` | 12 | szkielet z kontrolą jakości i kodami błędów; schemat `memory` z RLS, `access_log`, `audit_log`; kolekcje Qdrant na najemcę z aliasami |
| E2. API pamięci i przestrzenie | `memory.04`, `.05`, `.06`, `.17` | 19 | projekty, dokumenty, źródła, indeksowanie; `/search` i `/context` (pamięć, budżet 12 000); preferencje agenta; przestrzenie pamięci Workspace |
| E3. Zgody i indeksowanie danych aplikacji | `memory.07`, `.08` | 18 | katalog zgód, `/grants/check`, `/grants/authorize`, lista cofnięć, dziennik; indeksowanie `indexed` i test cofnięcia zgody (a)–(g) |
| E4. Sesje Agent SDK i narzędzia agenta | `memory.09`, `.13` | 10 | magazyn migawek z odtworzeniem i cofnięciem; pakiet `nexus_memory_agent_tools` (5 narzędzi o nazwach bez zmian) |
| E5. Prywatność i cykl życia | `memory.10`, `.11` | 10 | eksport samodzielny i część eksportu konta; konsument `identity.account.deleted` z potwierdzeniem `receipts/memory`; oś 0/60/76/89/90 dni po utracie Premium |
| E6. Interfejs | `memory.12` | 11 | moduł „Pamięć” i strona „Zgody i dziennik dostępu” (WCAG 2.2 AA) |
| E7. Obserwowalność, migracja, wydanie | `memory.14`, `.15`, `.16` | 12 | metryki i SLO; narzędzie migracji r10 (wiedza, punkty Qdrant, migawki `migration`); artefakty w kanale `wewnetrzna` i wpis w `components.lock.json` |

### 1.2 Kamienie milowe składnika

| Kamień | Warunek | Co odblokowuje |
|---|---|---|
| M1. Kontekst i migawki na przedsionku | `memory.05`, `memory.09` | `agent-nexus.25` (kontekst pamięci i odtwarzanie sesji) |
| M2. Zgody i punkt decyzji | `memory.07` | konektory `agent-nexus.13`, wymiana tokenu w `nexus-identity`, punkty rozszerzeń z danymi aplikacji Free |
| M3. Memory na produkcji wewnętrznej | `memory.16` | wpis `memory` w `components.lock.json`; okno migracji O3 (wiedza i rozmowy) |

## 2. Kroki wykonawcze

| Krok | Opis | Zależności | Kryterium ukończenia (maszynowe) | Nakład (od) |
|---|---|---|---|---|
| `memory.01` | Repozytorium `nexus-memory`, szkielet FastAPI, konfiguracja `NEXUS_MEMORY_*`, weryfikacja tokenów JWKS ES256 i zakresów, kody odpowiedzi z `nexus-api-contracts` (402 `wymagany-premium`, 404 `nie-znaleziono`, 403 `brak-uprawnien` i `wymagana-zgoda`, 422 `walidacja`), `/health/live` i `/health/ready` na porcie HTTP, `/metrics` na porcie wewnętrznym (rozstrzygnięcie wiążące 10), potok kontroli jakości | `platforma` (potok `architektura-platforma.md` część W, `nexus-security` r13.03), `tozsamosc` (JWKS na przedsionku) | kontrola jakości zielona: ruff, mypy `--strict`, pytest, gitleaks, osv-scanner, Trivy; test: token bez `nexus.memory` → 403 `brak-uprawnien`, bez Premium → 402 `wymagany-premium` z treścią z kontraktu, token obcego wystawcy → 401; `GET :9390/health/live` < 50 ms; `/health/ready` przy zatrzymanym Qdrant → 503 z `["qdrant"]`; `GET :9391/metrics` → 200 | 4 |
| `memory.02` | Schemat `memory` (16 tabel z rozdz. 4.1), migracje Alembic, role `nexus_memory_app`/`nexus_memory_maintenance`, RLS przez `nexus_security.isolation` (`app.sub`, `app.space_ids`), partycje `access_log`, `audit_log` według `solutions/13-r13.md` z `audit_forwarder`, `event_outbox`, `processed_events` | `memory.01`, `platforma` (PostgreSQL) | `alembic upgrade head` i `downgrade base` na czystej bazie; test RLS: zapytanie bez `SET LOCAL app.sub` zwraca 0 wierszy; rola aplikacji nie wykona `UPDATE`/`DELETE` na `access_log` ani `audit_log`; `doctor audit` przelicza łańcuch bez przerwy; skrypt kontroli jakości `solutions/13-r13.md`: każda tabela ma `user_id` | 4 |
| `memory.03` | Warstwa wektorowa: `chunking.py` z `knowledge.py`, fastembed, kolekcje `memory_user_*` i `memory_space_*` z aliasem i indeksami ładunku, usuwanie filtrem | `memory.02`, `platforma` (Qdrant z kluczem) | testy jednostkowe fragmentacji przeniesione z Nexus AI przechodzą bez zmian wyników; test: zapis najemcy A tworzy wyłącznie `memory_user_<A>_minilm384`; usunięcie po `grant_id` zostawia 0 punktów z tym `grant_id`; `search` bez właściciela → `TypeError` (`solutions/13-r13.md` rozdz. 6.1 pkt 5) | 4 |
| `memory.04` | API `projects`, `items`, `sources`; proces roboczy indeksowania (Valkey Streams); ekstrakcja tekstu przez `POST /api/search/v1/internal/extract`; dokumenty z Cloud przez `cloud_path`; konsument `cloud.file.deleted` | `memory.03`, `cloud` (API plików), `search` (`/api/search/v1/internal/extract`) | test kontraktowy OpenAPI tras z tabeli 3.2 (część items/projects); test E2E: zapis dokumentu → `memory.item.indexed` w ≤ 30 s; **testy izolacji** (`testy-kontraktowe/izolacja` `solutions/13-r13.md`): B odpytuje 100 losowych `item_id` A na każdej trasie → wyłącznie 404 `nie-znaleziono`; plik usunięty w Cloud → 0 trafień w ≤ 60 s | 6 |
| `memory.05` | `/search` i `/context` według `architektura-agent-nexus.md` rozdz. 3.2 krok 6a: `memory_refs` (elementy `context_refs` z `app="memory"`), budżet 12 000 znaków, kolejność bloków, cytowania, preferencje, zakres `spaces`, filtr aktywnych zgód `indexed`, `incognito` bez zapisu; obiektów aplikacji Free `/context` nie czyta | `memory.04`, `memory.06`, `memory.17` | test: wyszukiwanie B po 1000 losowych zapytaniach nigdy nie zwraca punktu z `user_id` A ani z przestrzeni, której B nie jest członkiem; `/context` mieści się w `budget_chars` dla 200 przypadków; `memory_refs` z elementem konta B w żądaniu A → `denied_refs` z `not_found` i 0 bajtów treści; `/context` z `incognito=true` → 0 nowych wierszy `items`; każde wywołanie ma wpis `context` w `access_log`; p95 `/context` < 500 ms przy 50 000 elementów (k6) | 7 |
| `memory.06` | Preferencje: tabela, trasy (pojedyncze i zbiorcze per przestrzeń nazw), schematy wartości, `memory.learning_enabled`, przestrzeń `ai` dla preferencji zapisywanych przez agenta (bez głosu — D-23) | `memory.02` | test: klucz spoza dozwolonej przestrzeni nazw → 422; `learning_enabled=false` → zapis `source=agent` odrzucany 403; `PUT /preferences/ai/voice` → 422 (klucz poza schematem przestrzeni `ai`); `PUT /preferences/ai/response_language {"value":"pl"}` z tokenem agenta → `memory.preference.updated` i wartość w bloku preferencji `/context` przebiegu z `source_app=ai` | 2 |
| `memory.07` | Zgody i punkt decyzji: katalog (Password i Wallet poza katalogiem zgód stałych — wyłącznie `explicit_ref` na udział `agent-shares` albo wskazany okres lub fakturę Wallet; Workspace tylko `.read` na żądanie), stany, prośby agenta, `/grants/check` (dla `nexus-agent` i `nexus-search`), `POST /api/memory/v1/internal/grants/authorize` (decyzja dla `nexus-identity` przy każdej wymianie), wymiana własna dla indeksowania (`identity_client.py`), lista cofnięć w Valkey, dziennik dostępu (zapis decyzji, raporty `nexus-agent` i `nexus-search`, odczyt, CSV) | `memory.02`, `tozsamosc` (wymiana tokenu z wywołaniem `/grants/authorize` i oświadczeniami `run_id`, `grant_id`, `grant_kind`, `refs`) | test: token z `act` na `POST /grants` → 403; `/grants/authorize` bez zgody i bez odwołania → `deny` ze `scopes:["nexus.mail.read"]` i wpis `denied` w `access_log`, wymiana w `nexus-identity` odrzucona, a konektor dostaje 403 `wymagana-zgoda`; z `refs` na `.read` → `allow` z `grant_kind=explicit_ref`, token z `refs` równymi wejściu, `aud=nexus-mail`, `exp − iat = 300`; z `refs` na `.write` bez zgody stałej → `deny`; `/grants/authorize {scope:"nexus.password.agent_shares"}` bez `refs` → `deny` z `grant_not_available`, z `refs` na udział → `allow` z `grant_kind=explicit_ref`; `POST /grants {scope:"nexus.wallet.read"}` → 422 `walidacja` (`grant_not_available`); każda decyzja ma wpis `delegate`; Memory niedostępne → `nexus-identity` odmawia wymiany (test z `tozsamosc`) | 8 |
| `memory.08` | Indeksowanie danych aplikacji Free po zgodzie `mode=indexed`: konsument `search.document.indexed` (tekst z `/documents/{id}/text` tokenem delegowanym; ścieżka zapasowa: zdarzenia aplikacji), indeksowanie wsteczne, **cofnięcie zgody z czyszczeniem** | `memory.04`, `memory.07`, `search` (`search.15`), `mail`, `calendar`, `contacts`, `cloud` (API z tokenem delegowanym i listą cofnięć) | **test cofnięcia zgody**: po `DELETE /grants/{id}` — (a) następne `/grants/authorize` dla tego zakresu bez `refs` → `deny`, wymiana w `nexus-identity` odrzucona, konektor dostaje 403 `wymagana-zgoda` ze `scopes[]`, (b) `/grants/check` zwraca zakres w `missing_scopes`, a `/context` przebiegu z obiektem tej aplikacji spoza `refs` → `denied_refs` z `wymagana-zgoda`, (c) w ≤ 60 s liczba punktów Qdrant z `grant_id` = 0 i 0 wierszy `sources` z tym `grant_id`, (d) wpis `revoke` w `access_log` i `grant.revoked` w `audit_log`, (e) zdarzenie `memory.grant.revoked` na szynie, (f) token wydany przed cofnięciem odrzucany przez aplikację Mail z 403 `wymagana-zgoda` w ≤ 60 s (pomiar: ≤ 5 s), (g) odwołanie jawne na `.read` po cofnięciu nadal działa (nowe działanie użytkownika) | 10 |
| `memory.09` | Migawki sesji Agent SDK według `architektura-agent-nexus.md` D13 i rozdz. 3.2 kroki 5 i 8: `POST /api/memory/v1/internal/agent-sessions/{id}/snapshots` (rejestracja przy pierwszej migawce, `X-Content-SHA256`, deduplikacja), lista, pobranie treści migawki, `DELETE`, cofnięcie rozmowy (migawka `before_restore` + pobranie wskazanej), przycinanie (20 ostatnich + dzienne z 30 dni), limit 5 GB | `memory.02`, `agent-nexus` (`agent-nexus.25` — klient migawek) | `tests/agent_sessions`: pierwsza migawka → 201 i wiersz `agent_sessions`; ta sama suma → 200 bez nowej migawki; błędna suma → 422; pobrana treść migawki bajtowo zgodna z wysłanym archiwum; sesja innego konta → 404; 21. migawka → najstarsza nie-dzienna skasowana, ostatnia zostaje; przekroczenie 5 GB → 413; `DELETE` → 204 i 0 plików sesji; test wspólny z `agent-nexus.25` na przedsionku: usunięcie pliku lokalnego → następny przebieg odtwarza zapis z migawki bez `notice` `history_digest`; rozmowa incognito → 0 wywołań migawek | 6 |
| `memory.10` | Eksport (samodzielny ZIP do Cloud albo link; część eksportu konta: konsument `identity.account.export_requested` → `PUT /api/identity/v1/internal/exports/{id}/parts/memory` (ZIP, `Repr-Digest`, termin 72 h)) i usuwanie (pojedyncze, zbiorcze; konto według rozstrzygnięcia wiążącego 4: konsument `identity.account.deleted` (grupa `memory.events`) usuwa dane i potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/memory` z `{"deletion_id","result":"deleted"}`; wpis `account.purged` w `audit_log`, metryka `nexus_memory_account_purges_total`) | `memory.04`, `memory.07`, `memory.09`, `cloud`, `tozsamosc` (moduł `deletion/`, wpis `memory` w `deletion_consumers`, trasy `receipts` i `parts`, token `nexus-identity-service`) | test: eksport zawiera wszystkie pliki z `architektura-memory.md` rozdz. 9.7 i przechodzi walidację schematu JSON; nagłówek `Repr-Digest` części zgodny z treścią; zdarzenie `identity.account.deleted` dwukrotnie z tym samym `deletion_id` → jedno usunięcie i jedno potwierdzenie `receipts/memory` (atrapa `nexus-identity` liczy wywołania); konto nieznane → potwierdzenie `deleted`; po usunięciu 0 wierszy konta w tabelach schematu `memory` (poza `audit_log` z pseudonimem) i brak kolekcji `memory_user_<hex>` oraz katalogu `agent-session-store/<…>/<user_id>`; test kontraktowy `prywatnosc` (`solutions/13-r13.md` r13.04) zielony; kontrola jakości `wycofane-nazwy` (lista `nexus-platform/contracts/wycofane-nazwy.txt`, `architektura-nexus.md` rozdz. 18) bez trafień w `nexus_memory/` | 6 |
| `memory.11` | Cykl życia Premium według `solutions/13-r13.md` rozdz. 9.4: konsument `billing.entitlements.changed`, stan `retained`, wstrzymanie zgód, powiadomienia w dniach 0, 60, 76, 89 (`memory.tenant.retained`, `memory.tenant.purge_scheduled` z `days_left` 30, 14, 1), usunięcie w dniu 90 (`memory.tenant.purged`), powrót | `memory.10`, `platnosci` (`billing.entitlements.changed`), r07 powiadomienia | test z przesuniętym zegarem: dzień 0 → stan `retained`, `memory.tenant.retained`, `/search` 402, `/exports` 202; dzień 60 → `purge_scheduled` z `days_left=30`; dzień 76 → `days_left=14`; dzień 89 → `days_left=1`; żadne inne dni nie wysyłają powiadomień (`last_notice_day` ∈ {0, 60, 76, 89}); dzień 90 → `memory.tenant.purged`, wpis `tenant.purged` w `audit_log`, 0 wierszy najemcy poza dziennikiem dostępu; powrót w dniu 30 → zgody `active`, wyniki wyszukiwania jak przed utratą; zdarzenie ze starszą `version` pomijane; ponowne uruchomienie procesu roboczego w dniu 76 nie wysyła drugiego powiadomienia | 4 |
| `memory.12` | Interfejs „Pamięć” (z `modules/wiedza`): Projekty, Dokumenty, Rozmowy, Przestrzenie, Preferencje, Zgody i Dziennik dostępu (`{memory}/zgody`, odnośnik z ustawień Nexus Home „Dane i prywatność”); BFF klienta `nexus-memory-web` (ciasteczko `__Host-nexus_memory_session`, `X-Nexus-Request`, kontrola `Origin`) z trasami powłoki `shell/context`, `shell/preferences`, `shell/suggest`, `shell/avatar`, `auth/logout` (zał. A.9); stany ładowania, pusty, błąd | `memory.05`, `memory.07`, `memory.17`, `home.15`, `design.10` | Playwright: zapis, wyszukanie, udzielenie i cofnięcie zgody, eksport, widok przestrzeni jako członek `viewer` bez przycisków zapisu; żadne żądanie przeglądarki nie zawiera nagłówka `Authorization`; `shell/context` zgodny ze schematem `shell-context.schema.json`; axe-core bez naruszeń WCAG 2.2 AA; tsc i eslint bez błędów | 11 |
| `memory.13` | Pakiet `nexus_memory_agent_tools` z punktem wejścia `nexus_agent.tools`: 5 narzędzi `index_documents`, `search_documents`, `knowledge_save`, `knowledge_notes`, `knowledge_read` (nazwy i schematy wejścia bez zmian; `architektura-agent-nexus.md` rozdz. 6 poz. 23, 24, 54–56), klient API, odmowa w incognito; integracja z Agentem Nexus według `architektura-agent-nexus.md` rozdz. 3.2: `/grants/check` w kroku 1a, `/context` w kroku 6a, decyzje `/grants/authorize` przy wymianach konektorów, raporty dziennika w kroku 8, karty próśb o zgodę (`context.denied`, `/grant-requests`) | `memory.05`, `memory.07`, `memory.09`, `agent-nexus` (`.12` rejestr pakietów, `.13` konektory, `.25` sesje Agent SDK i kontekst) | test pakietu: `importlib.metadata.entry_points(group="nexus_agent.tools")` zawiera wpis pakietu `nexus_memory_agent_tools`; lista nazw narzędzi = `["index_documents","knowledge_notes","knowledge_read","knowledge_save","search_documents"]` (dokładnie 5); `ToolContext` bez `owner_id` → `TypeError`; `GET /api/agent/v1/tools` na przedsionku zawiera te 5 nazw przypisanych do `memory`; E2E: przebieg z `source_app=mail` i `context_refs` → odpowiedź z cytowaniem wiadomości, wpisy `delegate` (`explicit_ref`) i `read` w dzienniku; liczba decyzji `allow` w `/grants/authorize` = liczba raportów użycia dla `run_id` | 4 |
| `memory.14` | Obserwowalność i obciążenie: metryki z rozdz. 7, alerty (opóźnienie indeksowania, skok odmów, czas czyszczenia, `/grants/authorize` p95, nieudane przyjęcia migawek), pulpit, `observability/{alerts,slo}.yml`, `dashboard.json` | `memory.05`, `memory.08`, r12 (`solutions/12-r12.md`) | akcja `kontrola-obserwowalnosci` zielona; `promtool check rules` bez błędów; test obciążenia k6 spełnia SLO z rozdz. 7 | 3 |
| `memory.15` | Narzędzie migracji danych dla r10: `research_*` → `items`/`sources`; punkty `nexus_documents` → kolekcje najemców (z przepisaniem ładunku, bez ponownego liczenia wektorów); zapisy sesji Claude Code CLI Nexusa 1.0: pliki przeniesione do katalogu sesji Agent SDK `nexus-agent` (`agent-nexus.22`), Memory buduje z nich migawkę `reason=migration` i rejestrację `agent_sessions` z odwzorowaniem `conversation_id` → `sdk_session_id` od `nexus-agent` | `memory.04`, `memory.09`, `agent-nexus.22` (odwzorowanie rozmów, okno przełączenia), `migracja` (okno przełączenia r10) | uruchomienie na kopii roboczej danych przedsionka: liczba elementów = liczba źródeł + notatek + kolekcji; liczba punktów per konto zgodna z filtrem `owner_id` w `nexus_documents`; dla każdej przeniesionej sesji SHA-256 migawki `migration` = SHA-256 archiwum katalogu źródłowego; rozmowy incognito i sesje starsze niż 90 dni bez tury → 0 wierszy `agent_sessions`; wynik wyszukiwania 50 zapytań kontrolnych identyczny (top 5) przed i po; kryterium wspólne z `agent-nexus.22`: losowa próba 50 rozmów wznawia sesję bez `notice` `history_digest` | 6 |
| `memory.16` | Wydanie: przedsionek składnika, E2E kontroli jakości, produkcja wewnętrzna, cofnięcie | wszystkie powyższe, `platforma` (rejestr artefaktów) | artefakty wersjonowane w rejestrze produkcji wewnętrznej; E2E (izolacja, cofnięcie zgody, kontekst, eksport, usunięcie konta, przestrzeń) zielone na przedsionku; próba cofnięcia wersji przywraca poprzednią w < 2 min | 3 |
| `memory.17` | Przestrzenie pamięci Workspace: `spaces`, `space_members`, `POST /api/memory/v1/internal/spaces`, `GET /api/memory/v1/spaces`, `/spaces/{id}`, konsumenci `workspace.workspace.*` i `workspace.member.*`, uzgadnianie dobowe z `/api/workspace/v1/internal/users/{id}/workspaces`, kolekcje `memory_space_*` | `memory.03`, `memory.04`, `workspace` (`workspace.07`) | test integracyjny z `architektura-workspace.md` (`workspace.07`): dodanie członka → 200 z `GET /api/memory/v1/spaces/{id}`; usunięcie członka → 404 w ≤ 5 s i 0 wyników z tej przestrzeni w `/search`; członek `viewer` → `POST /items {space_id}` 404; `workspace.workspace.deleted` → brak kolekcji `memory_space_<hex>` i wpis `memory.space_deleted` | 4 |
| | **Razem** | | | **92** |

### 2.1 Ryzyka i blokady zewnętrzne

| Ryzyko | Skutek | Środek |
|---|---|---|
| Liczba kolekcji Qdrant przy wzroście Premium i przestrzeni | wzrost pamięci RAM i czasu startu Qdrant | metryka `nexus_memory_qdrant_collections`, próg 5000 i przejście na `is_tenant` (D-02) |
| Wersja serwera Qdrant | `is_tenant` wymaga Qdrant ≥ 1.11; wersja serwera na produkcji NIEZNANE — do sprawdzenia w `nexus-platform` | sprawdzenie w `memory.03` |
| Jakość modelu MiniLM dla polszczyzny | słabsze trafienia w długich dokumentach | alias pozwala przejść na inny model bez przerwy; ocena po migracji, poza zakresem pierwszego wydania |
| Wymiana tokenu w `nexus-identity` z punktem decyzji `/grants/authorize` (oświadczenia `grant_id`, `grant_kind`, `refs`) | bez niej brak dostępu agenta do aplikacji Free | `memory.07` blokuje `memory.08` i `memory.13`; do czasu wdrożenia punkty rozszerzeń działają tylko na treści przekazanej przez klienta (zgodnie z `architektura-agent-nexus.md`); zależność wpisana do planu `tozsamosc` |
| Migawki sesji Agent SDK po każdej turze | przy niedostępności Memory brak nowych migawek | wysyłka z outboksu `nexus-agent` bez blokowania przebiegu (`architektura-agent-nexus.md` krok 8); zapis lokalny pozostaje źródłem prawdy; odtworzenie z migawki potrzebne tylko przy utracie pliku lokalnego |
| Lista cofnięć w `nexus-security` | bez niej cofnięcie działa dopiero po TTL tokenu (300 s), wbrew `solutions/13-r13.md` (≤ 60 s) | wymaganie dla r13.03; do czasu wdrożenia TTL tokenów delegowanych 60 s (D-06) |
| Strumień dokumentów z `nexus-search` | bez niego ścieżka zapasowa ze zdarzeń każdej aplikacji (więcej pracy, ok. +6 od) | uzgodnione z `architektura-search.md` (`search.15`) |
| Rozmiar zapisów sesji Agent SDK (katalog `<id>/` z dużymi wynikami narzędzi) | ruch dyskowy przy wysyłce migawki po każdej turze | deduplikacja po SHA-256, kompresja zstd, limit 5 GB; wysyłka ponawiana z outboksu `nexus-agent` (`architektura-agent-nexus.md` krok 8); metryka `nexus_memory_agent_session_snapshot_transfer_seconds` |
| Obciążenie CPU przy osadzeniach | wolne indeksowanie wsteczne | limit równoległości w procesie roboczym, indeksowanie wsteczne poza godzinami szczytu |
| Zasoby zewnętrzne | brak — memory działa wyłącznie na serwerze (Qdrant, PostgreSQL, Valkey, model lokalny) | — |

### 2.2 Wydanie przez przedsionek do produkcji wewnętrznej

| Etap | Treść |
|---|---|
| Kontrola jakości | ruff, mypy, pytest (jednostkowe, `tests/isolation`, `tests/grants`, `tests/agent_sessions`, `tests/privacy`), testy kontraktowe `solutions/13-r13.md` (`izolacja`, `kody-odpowiedzi`, `prywatnosc`), tsc, eslint, gitleaks, osv-scanner, Trivy, `kontrola-obserwowalnosci` |
| Artefakt | `nexus_memory-<wersja>.whl`, `nexus_memory_agent_tools-<wersja>.whl`, `nexus-memory-web-<wersja>.tar.zst`, jednostki `danaco-nexus-memory.service`, `danaco-nexus-memory-worker.service`, migracje Alembic |
| Przedsionek repozytorium | instalacja artefaktu na przedsionku, `alembic upgrade head`, E2E z `nexus-identity`, `nexus-agent`, `nexus-workspace` i jedną aplikacją Free (Mail) |
| Produkcja wewnętrzna | publikacja artefaktów w rejestrze `nexus-platform`; `nexus-home` przypina wersję usługi, `nexus-agent` i `nexus-home` przypinają wersję pakietu narzędzi |
| Cofnięcie | przełączenie dowiązania na poprzednią wersję (wzorzec `deploy/wydania/cofnij.sh`); migracje schematu wyłącznie addytywne w obrębie jednego wydania, kolumny usuwane dopiero w wydaniu następnym; pakiet narzędzi zachowuje nazwy i schematy wejścia między wersjami |

### 2.3 Dane do migracji przekazywane do r10

| Dane | Źródło | Cel | Reguła |
|---|---|---|---|
| Kolekcje, źródła, notatki bazy wiedzy | `research_collections`, `research_sources`, `research_notes` | `memory.items`, `memory.sources` | konta z planem przechodzącym na Premium — pełna migracja; pozostałe — `architektura-memory.md` rozdz. 9.10 |
| Fragmenty w Qdrant | kolekcja `nexus_documents` (filtr `owner_id`) | `memory_user_<hex>_minilm384` | przepisanie punktów z nowym ładunkiem; `file_id` → `item_id` |
| Pliki zaindeksowane narzędziem `index_documents` | `files` z `indexed=true` | `items` `subtype=file` ze `source.cloud_path` po przeniesieniu plików do Cloud | po migracji plików (r10, Cloud) |
| Zapisy sesji Claude Code CLI Nexusa 1.0 | `dane/claude-profil/konta/k<hex>/projects/k<hex>/` i stary układ `projects/*/` | pliki przeniesione do katalogu sesji Agent SDK `nexus-agent` (`<dane>/sesje-sdk/k<hex>/projects/`); migawka `reason=migration` w `agent_session_store` memory i rejestracja w `agent_sessions` | tylko rozmowy nieincognito; sesje starsze niż 90 dni bez tury — bez migawki; odwzorowanie `conversation_id` → `sdk_session_id` dostarcza `agent-nexus.22` |
| Rozmowy | `conversations`, `messages` (źródło prawdy przechodzi do `nexus-agent`) | elementy `conversation` budowane po migracji przez `agent.run.completed` albo zadanie jednorazowe | indeksowanie po migracji agenta |
| Głos lektora | `ustawienia_konta.dane.glos` | poza memory: ustawienia aplikacji `ai` w Nexus Home (`architektura-ai.md` `ai.16`, D-ai-12) | memory nie migruje `glos` (D-23) |

## 3. Repozytorium i potok wydań

Potok według `r11` (`architektura-platforma.md` część W): moduł `packages/memory` aplikacji `nexus-ai` przechodzi kontrolę jakości na serwerze profilem swojej części i wchodzi do wydania całej aplikacji `nexus-ai` (`architektura-nexus.md` rozstrzygnięcie 29); wersję aplikacji przypina `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`).

| Etap | Co się dzieje | Kryterium przejścia (maszynowe) |
|---|---|---|
| 1. Gałąź kroku w `nexus-ai/kod` (moduł `packages/memory`) | kontrola jakości na serwerze (`repozytorium/wydania/budowa/kontrola-kroku.sh`) → `nexus-wydania kontrola --profil premium`: lint, typy, testy jednostkowe i kontraktowe (`nexus-platform/pakiety`: problem+json, `X-Request-Id`, 404 dla cudzego zasobu, 402 `wymagany-premium` dla konta `free`), gitleaks, osv-scanner, Trivy, semgrep, kontrola schematów `app.manifest.json` i `extensions.json`, akcja `kontrola-obserwowalnosci` (r12), testy kontraktowe `izolacja`, `kody-odpowiedzi`, `prywatnosc` (r13) | `raport-kontroli.json` bez błędów; kontrola jakości czerwona blokuje scalenie |
| 2. Scalenie do `main` | scalenie lokalne do `main` w `nexus-ai/kod` po zielonej kontroli jakości wszystkich części aplikacji (`repozytorium/wydania/budowa/scal-krok.sh`, bez PR); budowa artefaktu całej aplikacji `nexus-ai` wersji `<RRRRMMDD>-<GGMMSS>-<commit 8 znaków>` z `manifest.json`, `MANIFEST.sha256`, SBOM; przesyłka `nexus-ai--<wersja>` do skrzynki przyjęć `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/incoming/` | przyjęcie podpisuje manifest; zdarzenie `platform.release.accepted` |
| 3. Przedsionek składnika | `nexus-wydania przedsionek memory <wersja>` → `nexus-platform uslugi migruj` i `uslugi przelacz --srodowisko przedsionek` (`memory.przedsionek.danaco-nexus.pl`, porty 9395 / 9396), migracje rolą `nexus_memory_migrator`, test dymny `smoke.ready` (`GET /health/ready`) i logowanie kontem testowym (`smoke.login`, sondy `smoke.public_probes`), obserwacja co najmniej 30 min, E2E składnika z atrapami sąsiadów | `platform.release.staged` z wynikiem dymu; E2E zielone |
| 4. Produkcja wewnętrzna | `nexus-wydania promuj` do kanału `wewnetrzna` rejestru (`/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/ai/versions/<wersja>/files`), obserwacja po promocji | `platform.release.promoted`; potok aktualizuje wpis aplikacji w zamku ekosystemu |
| 5. Aplikacja w budowie głównej | potok zmienia wpis aplikacji `nexus-ai` w `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`); `nexus-wydania ekosystem sprawdz` weryfikuje zamek, kontrakty, `registry/apps.json` i `registry/extensions.json`; potem złożenie ekosystemu i przedsionek ekosystemu (`test.danaco-nexus.pl`, E2E przekrojowe), potem promocja publiczna | `platform.ecosystem.staged`, E2E przekrojowe zielone; `platform.ecosystem.promoted` |
| Cofnięcie | składnik: przełączenie dowiązania `aplikacja/srodowiska/<srod>/memory/biezaca` na poprzednią wersję z rejestru (`platform.component.rolled_back`); ekosystem: poprzednia wersja zamka (`platform.ecosystem.rolled_back`); migracje wyłącznie addytywne w obrębie jednego wydania | czas cofnięcia < 2 min, test dymny zielony po cofnięciu |

Szczegóły artefaktów, testów E2E kontroli jakości i cofnięcia właściwe dla składnika podaje rozdział „Kroki wykonawcze” (podrozdziały o wydaniu).

Wartości z rejestru składników `nexus-platform/uslugi/skladniki.json` według `architektura-nexus.md` rozdz. 8.2–8.3 i rozstrzygnięć wiążących 11 i 12; pozycja w rejestrze `n` = 19. Blok portów `9200 + 10·n` = 9390–9399: produkcja `+0` (HTTP) i `+1` (port wewnętrzny z `/metrics`), przedsionek składnika `+5` / `+6`, przedsionek ekosystemu (`test`) `+7` / `+8`; procesy dodatkowe produkcji `+2`–`+4`, przedsionków z puli 9460–9499 (przydział w rejestrze, krok `platforma.E24`).

| Element | Wartość |
|---|---|
| Repozytorium | `nexus-ai/kod`, moduł `packages/memory` (gałąź `main`, scalanie lokalne po zielonej kontroli jakości; wydanie z całą aplikacją `nexus-ai`) |
| Konta systemowe | `nexus-memory` (produkcja), `nexus-memory-test` (przedsionek ekosystemu), `nexus-memory-przedsionek` (przedsionek składnika) |
| Baza PostgreSQL | `nexus_memory` (klaster produkcji 5436), role `nexus_memory_app` (DML) i `nexus_memory_migrator` (DDL, tylko jednostka `danaco-nexus-memory-migracje`); przedsionek ekosystemu `nexus_memory_test`, przedsionek składnika `nexus_memory_przedsionek` (klaster 5434) |
| Valkey | użytkownik ACL `nexus_memory`, klucze `memory:*`, strumień `nexus:events:memory`; przedsionek ekosystemu `nexus_memory_test`, `test:memory:*`; przedsionek składnika `nexus_memory_przedsionek`, `przedsionek:memory:*` |
| Qdrant | kolekcje `memory_user_<hex>_minilm384`, `memory_space_<hex>_minilm384`; token JWT `rw` na kolekcje środowiska |
| Host i trasy publiczne | `memory.danaco-nexus.pl` — `/` (moduł interfejsu w powłoce Nexus Home), `/api/memory/v1/*` (wariant poddomen; w wariancie ścieżek `https://danaco-nexus.pl/memory/` i ten sam prefiks API — decyzja właściciela, rozstrzygnięcie 18); przedsionek ekosystemu `memory.test.danaco-nexus.pl`, przedsionek składnika `memory.przedsionek.danaco-nexus.pl` |
| Trasy wewnętrzne | `/api/memory/v1/internal/*` i `/metrics` na porcie wewnętrznym `+1` (`127.0.0.1`), poza Caddy; `/health/live` i `/health/ready` na porcie HTTP (Caddy odpowiada na nie `404` z zewnątrz) |
| Sekrety | `/etc/danaco/nexus-home/<srodowisko>/memory/secrets/` (pliki 0600), do procesu przez `LoadCredential` |
| Inne zasoby | — |

| Jednostka | Rola | HTTP / wewn. (produkcja) | Metryki (produkcja) | HTTP / wewn. (przedsionek ekosystemu) | Metryki (przedsionek ekosystemu) | HTTP / wewn. (przedsionek składnika) | Metryki (przedsionek składnika) |
|---|---|---|---|---|---|---|---|
| `danaco-nexus-memory` | API pamięci, zgód, kontekstu i migawek sesji Agent SDK | 9390 / 9391 | 9391 | 9397 / 9398 | 9398 | 9395 / 9396 | 9396 |
| `danaco-nexus-memory-worker` | indeksowanie, czyszczenie po cofnięciu zgody, eksport, cykl życia, wysyłka `event_outbox` | — | 9393 | — | z puli 9460–9499 | — | z puli 9460–9499 |

Jednostki przedsionka ekosystemu mają przyrostek `-test`, przedsionka składnika `-przedsionek`; każda jednostka ma `OnFailure=danaco-powiadom@%n.service` i limity z rejestru.

## 4. Wkład do planu głównego i zależności między składnikami

| Składnik | Łączny nakład (od) | Kroki na ścieżce krytycznej | Kamień milowy „składnik na produkcji wewnętrznej” | Zależności wejściowe od fundamentu i aplikacji Free |
|---|---|---|---|---|
| `memory` (`nexus-memory`) | 92 | `memory.01` → `memory.02` → `memory.03` → `memory.04` → `memory.17` → `memory.05` → `memory.12` → `memory.16` (43 od przy jednym wykonawcy na ścieżce; równolegle `memory.07` → `memory.08`, 28 od do gotowości `memory.08`; `memory.09` zaraz po `memory.02`, 14 od, bo warunkuje `agent-nexus.25`) | po `memory.16`: artefakty w rejestrze produkcji wewnętrznej, E2E izolacji, cofnięcia zgody, migawek sesji Agent SDK, kontekstu, eksportu, usunięcia konta i przestrzeni zielone | fundament: `tozsamosc` (JWKS, zakresy `nexus.memory*` i `nexus.<app>.*`, wymiana tokenu RFC 8693 z punktem decyzji Memory, moduł `deletion/` z wpisem `memory`, trasy `receipts` i `parts`, token `nexus-identity-service`), `platnosci` (`nexus_plan`, `billing.entitlements.changed`), `platforma` (potok `architektura-platforma.md` część W, PostgreSQL, Qdrant, Valkey, `nexus-security` r13.03), `home` (powłoka, ekran eksportu i usunięcia konta), `design`, `migracja` (r10: odwzorowanie kont, okno przełączenia); aplikacje Free: `search` (`search.document.*`, `/documents/{id}/text`, `/api/search/v1/internal/extract`, `search.15`), `cloud` (API plików, zapis eksportu, `cloud.file.deleted`), `mail`, `calendar`, `contacts`, `photos`, `chat`, `one` (API z tokenem delegowanym i listą cofnięć), r04 (szyna zdarzeń Valkey), r07 (powiadomienia) |

Kroki równoległe poza ścieżką krytyczną: `memory.06`, `memory.07`, `memory.08`, `memory.09` (po `memory.02`; warunek odtwarzania z migawek w `agent-nexus.25`), `memory.10`, `memory.11`, `memory.13`, `memory.14`, `memory.15` (w oknie r10, w ramach `agent-nexus.22`). Ścieżkę mogą wydłużyć zależności zewnętrzne: wymiana tokenu z punktem decyzji Memory w `tozsamosc` (blokuje `memory.08` i `memory.13`), strumień dokumentów `search` (blokuje `memory.08`), `workspace.07` (blokuje kryterium `memory.17`).

Kroki tematu r05 przypisane do innych składników:

| Składnik | Krok | Nakład (od, szacunek do ich planów) |
|---|---|---|
| `agent-nexus` (`architektura-agent-nexus.md`) | `.25` (migawki sesji Agent SDK i `/context`), `.06` (`/grants/check`), `.13` konektory z wymianą tokenu — wszystko w planie `architektura-agent-nexus.md` | 0 (w planie `architektura-agent-nexus.md`) |
| `tozsamosc` | Z-G1 wymiana tokenu z wywołaniem `/grants/authorize` i oświadczeniami `run_id`, `grant_id`, `grant_kind`, `refs`, `incognito`; Z-G2 wpis `memory` w `deletion_consumers` | 3 |
| `search` | `search.15` (strumień `search.document.*`, trasa tekstu, ekstrakcja, wywołanie `/api/memory/v1/search` w Premium, `/grants/check`, raporty dziennika) | 5 (w planie `architektura-search.md`) |
| aplikacje Free z katalogu zgód (aplikacje Free: `mail`, `calendar`, `contacts`, `cloud`, `photos`, `chat`, `one`) | przyjmowanie tokenu delegowanego (`aud`, `scope`, łańcuch `act`, `refs`, lista cofnięć) w API odczytu i zapisu | 1 na aplikację |
| `home` | strona „Zgody i dziennik dostępu” (moduł Pamięć w powłoce), preferencje interfejsu przejęte z `preferencje.ts`, ustawienia aplikacji `ai` z głosem (`architektura-ai.md` D-ai-12) | 2 |
| `workspace` (`architektura-workspace.md`) | Z-W1 w ramach `workspace.07` | 0 |
| `audio` (`architektura-audio.md`), `ai` (`architektura-ai.md`) | Z-V1 (zależność `audio.13` od `ai.16` zamiast `memory.15`), Z-I1 | 0,5 |
| `platforma` (r13.03) | Z-B3 `app.space_ids`, lista cofnięć | 1 |

## 5. Wymagania obserwowalności i bezpieczeństwa w krokach składnika (`solutions/12-r12.md`, `solutions/13-r13.md`)

Reguła odliczania nakładu (polecenie właściciela 2026-10-04: piaskownica, obserwowalność i bezpieczeństwo liczone raz): do planu głównego wchodzi nakład kroków tego planu; kroki r12 i r13 przypisane do składnika są dla nich kryteriami odbioru, a do nakładu dolicza się wyłącznie „dopłatę r12” i „nakład netto r13” wskazane poniżej.

### 5.1 Obserwowalność (r12)

### 5.2 Kroki w repozytoriach składników (`solutions/12-r12.md`)

| Krok | Składnik | Zakres szczególny | Zależności | Kryterium szczegółowe | Nakład |
|---|---|---|---|---|---|
| `r12.29` | `memory` | API (metryki 9391) + worker `danaco-nexus-memory-worker` (port 9393: worker + zdarzenia, metryki indeksowania i czyszczenia z rozdz. 5.2); kontrola `qdrant` z kluczem (`doctor.py:260`); kontrola magazynu sesji Agent SDK w `/health/ready`; SLO `/context`, indeksowanie; alerty `MemoryIndexLag`, `MemoryRevocationPurgeSlow`; rozbieżności R2, R6 | `r12.02`; krok `memory.14` | `doctor` czerwony przy braku klucza Qdranta (test); cele `:9391` i `:9393` `up == 1`; `promtool test rules` dla dwóch alertów | 3 |

### 5.3 Reguła odliczania nakładu (pokrycie z planami `architektura-agent-nexus.md`–`architektura-video.md`) (`solutions/12-r12.md`)

| Krok r12 | Nakład r12 | Krok planu składnika (wiersz) | Nakład planu składnika | Dopłata r12 | Uzasadnienie dopłaty |
|---|---|---|---|---|---|
| `r12.29` | 3 | `memory.14` (`architektura-memory.md`) | 3 | 0 | — |


### 5.4 Bezpieczeństwo i RODO (r13)

### 5.5 Reguła odliczania nakładu (`solutions/13-r13.md`)

| Krok r13 | Nakład przed odliczeniem | Krok realizujący (nakład w planie składnika) | Co jest tylko kryterium | Nakład netto r13 (do planu głównego) |
|---|---|---|---|---|
| r13.13 | 22 | `agent-nexus.03` (5), `.05` (3), `.12` (5), `.13` (7), `.27` (3); `ai.12` (3); `memory.10` (5), `memory.11`; `workspace.03`, `workspace.18`; `agents.13` (4); kroki bezpieczeństwa i retencji `builder`, `studio`, `video`, `audio` (`architektura-builder.md`–`architektura-audio.md`) | naprawy `§2.2`, `§4.5`–`§4.7`, `§4.10`–`§4.14`, `§4.17`, `§4.19`, `§5.1`, `§5.3`, `§5.5`; 404/402; testy izolacji każdego składnika; retencja; trasa `stop-runs`, konsument `identity.account.deleted` z potwierdzeniem `receipts` | 4,5 — dostosowanie 9 usług do zmian z 9.5 (wyzwalacz z `nexus-identity`, lista odbiorców `deletion_consumers` (`clients/deletion-consumers.json`), manifest części eksportu, testy kontraktowe `prywatnosc`; 0,5 na usługę) |
| r13.16 | 4 | `memory` kroki zgód, dziennika, Qdrant (`architektura-memory.md`) | zagrożenia 19, 20; `§3.6`, `§5.5` | 1 — dziennik dostępu w `audit_log` (7.2) |

### 5.6 Kroki wdrożenia r13 (`solutions/13-r13.md`)

| Krok | Składnik | Opis | Zależności | Kryterium ukończenia (maszynowe) | Nakład |
|---|---|---|---|---|---|
| r13.16 | `memory` | dziennik dostępu agenta zapisywany też w `audit_log` (7.2) | `architektura-memory.md` (`r05`), r13.08 | test: wywołanie z tokenem przebiegu → wpis dostępu i wpis `audit_log` przy zapisie | 1 |

### 5.7 Wkład na składnik (`solutions/13-r13.md`)

| Składnik | Nakład netto r13 (osobodni) | Kroki r13 na ścieżce krytycznej | Kamień milowy | Zależności wejściowe od fundamentu i aplikacji Free |
|---|---|---|---|---|
| `memory` | 2 (r13.13 0,5, r13.16 1, r13.22 0,5) | — | dziennik dostępu w `audit_log` | `architektura-memory.md` |

