<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/agents.md -->
<!-- Responsibility:   Documents agents.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Architektura — Nexus Agents (`agents`)

| Pole | Wartość |
|---|---|
| Dokument | `docs/architecture/agents.md` (para: plan wykonawczy `agents` (poza repozytorium)) |
| Składnik | `agents` — Nexus Agents, usługa Nexus Premium |
| Repozytorium | `nexus-ai/kod`, moduł `packages/agents` (repozytorium wewnętrzne aplikacji `nexus-ai`; w `repozytorium danaco-nexus-2.0` jako `nexus-ai/` przez git subtree) |
| Pozycja w tabeli składników | `n = 25` (`docs/architecture/overview.md`, rozdział „Identyfikatory składników”); wartości — rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” |
| Warstwa | usługi Nexus Premium (warstwa 3): Agent Nexus, AI, Memory, Workspace, Builder, Studio, Video, Audio, Agents |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, protokół usunięcia konta i eksportu, prefiksy tras, katalog błędów RFC 9457, odbiorców i zakresy tokenów (w tym wymianę tokenu RFC 8693 dla usług warstwy 3 — krok „Wymiana tokenu RFC 8693” w planie `tozsamosc`), kontrolę stanu i metryki, konwencję środowisk, wersje narzędzi (Python 3.12), kontrakt kredytów (`docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Kontrakt kredytów dla usług Premium (rezerwacja, obciążenie, idempotencja, limity w toku)”) i punkty rozszerzeń Premium (załącznik „Punkty rozszerzeń Premium”; rejestracja działań w `extensions.json` usługi). Transport zdarzeń opisuje `docs/adr/0004-shared-data-and-sync.md`, obserwowalność — `docs/adr/0012-observability.md`, bezpieczeństwo i RODO — `docs/adr/0013-security-and-gdpr.md`. Kontraktów nie powtarza się tutaj; tabela podaje wartości tego składnika.

| Element | Wartość |
|---|---|
| Identyfikator kodu, pozycja `n` | `agents`, 25 |
| Repozytorium | `nexus-ai/kod`, moduł `packages/agents` (gałąź `main`, scalanie lokalne po zielonej kontroli jakości; wydanie z całą aplikacją `nexus-ai`) |
| Konta systemowe | `nexus-agents` (produkcja), `nexus-agents-test` (przedsionek ekosystemu), `nexus-agents-przedsionek` (przedsionek składnika) |
| Baza PostgreSQL | `nexus_agents` (klaster produkcji 5436), role `nexus_agents_app` (DML), `nexus_agents_migrator` (DDL, tylko jednostka `danaco-nexus-agents-migracje`) i `nexus_agents_maintenance` (retencja, usuwanie, pseudonimizacja); przedsionek ekosystemu `nexus_agents_test`, przedsionek składnika `nexus_agents_przedsionek` (klaster 5434) |
| Valkey | użytkownik ACL `nexus_agents`, klucze `agents:*`, strumień `nexus:events:agents`; przedsionek ekosystemu `nexus_agents_test`, `test:agents:*`; przedsionek składnika `nexus_agents_przedsionek`, `przedsionek:agents:*` |
| Qdrant | — |
| Host i trasy publiczne | `agents.danaco-nexus.pl` — `/` (moduł interfejsu w powłoce Nexus Home), `/api/agents/v1/*`, kanał urządzeń `wss://agents.danaco-nexus.pl/api/agents/v1/browser/channel`; przedsionek ekosystemu `agents.test.danaco-nexus.pl`, przedsionek składnika `agents.przedsionek.danaco-nexus.pl` |
| Trasy wewnętrzne | `/api/agents/v1/internal/*` i `/metrics` na porcie wewnętrznym `+1` (`127.0.0.1`), poza Caddy; `/health/live` i `/health/ready` na porcie HTTP (Caddy odpowiada na nie `404` z zewnątrz) |
| Sekrety | `<katalog sekretów>/` (pliki 0600), do procesu przez `LoadCredential` |
| Inne zasoby | — |

Architektura i plan są parą (plan wykonawczy `agents` (poza repozytorium)). Kroki planu mają w kolumnie definicji planu identyfikatory składnika `agents` (klucze harmonogramu); w tekście kroki wskazuje się tytułami z planów (`docs/architecture/overview.md`, rozdział „Oznaczenia kroków planów”).

### 0.1 Porty i procesy składnika

| Jednostka | Rola | HTTP / wewn. (produkcja) | Metryki (produkcja) | HTTP / wewn. (przedsionek ekosystemu) | Metryki (przedsionek ekosystemu) | HTTP / wewn. (przedsionek składnika) | Metryki (przedsionek składnika) |
|---|---|---|---|---|---|---|---|
| `danaco-nexus-agents` | API i BFF definicji, wersji, automatyzacji, zadań przeglądarki; kanał WebSocket urządzeń; trasy wewnętrzne | 9450 / 9451 | 9451 | 9457 / 9458 | 9458 | 9455 / 9456 | 9456 |
| `danaco-nexus-agents-scheduler` | harmonogram automatyzacji (jedna aktywna instancja z dzierżawą) | — | 9453 | — | z puli 9460–9499 | — | z puli 9460–9499 |
| `danaco-nexus-agents-triggers` | konsument szyny (`docs/adr/0004-shared-data-and-sync.md`), wyzwalacze zdarzeniowe, wysyłka `event_outbox`, konsumenci `identity.*` | — | 9454 | — | z puli 9460–9499 | — | z puli 9460–9499 |

Jednostki przedsionka ekosystemu mają przyrostek `-test`, przedsionka składnika `-przedsionek`; każda jednostka ma `OnFailure=danaco-powiadom@%n.service` i limity z rejestru.

### 0.2 Ustalenia wspólne z innymi dokumentami

| Sprawa | Ustalenie |
|---|---|
| Zatrzymanie przy usuwaniu konta | trasa `stop-runs` (rozdziały „REST `/api/agents/v1`” i „Kontrakt prywatności”), krok „Obserwowalność i kontrakt prywatności” |
| Usunięcie danych i eksport konta | konsument `identity.account.deleted` i `identity.account.export_requested` (rozstrzygnięcia wiążące „Usunięcie konta” i „Eksport danych”; rozdział „Kontrakt prywatności”) |
| Odbiorca tokenu kanału przeglądarki | rozdział „Agent sterujący przeglądarką Nexus One”, krok „Agent przeglądarki po stronie serwera” |
| Trasa przebiegu automatyzacji | rozdział „Przekazanie profilu do `nexus-agent`” |
| Przeglądarka i BFF | klient poufny `nexus-agents-web`, proxy do `nexus-agent` (rozdział „REST `/api/agents/v1`”) |

## 1. Cel i miejsce w ekosystemie


Nexus Agents to usługa Premium, w której użytkownik i organizacja **definiują, wersjonują i uruchamiają agentów specjalistycznych** oraz **automatyzacje** (agent uruchamiany harmonogramem albo zdarzeniem z aplikacji), a także zlecają **zadania w przeglądarce Nexus One** wykonywane przez Agenta Nexus z potwierdzeniami użytkownika.

Granica odpowiedzialności (`docs/architecture/overview.md`, rozdział „Warstwy i składniki”, rozstrzygnięcie „Podagenci i tryby rozmów”):

| Należy do `agents` (`nexus-agents`) | Należy do `agent-nexus` (`nexus-agent`, `docs/architecture/agent-nexus.md`) |
|---|---|
| definicja agenta: instrukcja, dozwolone narzędzia (nazwy z rejestru `nexus-agent`), źródła pamięci, zakresy danych, tryb, limity | silnik przebiegu (Claude Agent SDK, klucz API, limity wydatków), uruchamianie podagentów w przebiegu, przekazanie definicji podagentów i listy dozwolonych narzędzi do Agent SDK |
| wersje definicji, katalog systemowy, agenci użytkownika i organizacji | rejestr narzędzi i jego egzekwowanie w serwerze MCP, piaskownica bwrap |
| automatyzacje: wyzwalacze, harmonogram, konsument szyny zdarzeń, polityki i limity, historia uruchomień | przebiegi i zadania (start bez kolejki), `runs`, `run_events`, SSE, anulowanie |
| zadania przeglądarki Nexus One: rejestr zadania, kanał do urządzenia, kroki, potwierdzenia, dziennik | narzędzie zdalne `browser_device_action` wywoływane przez model w przebiegu (wpis w rejestrze, widoczność tylko z `browser_task_id`) |
| **kod** przeglądarki serwerowej jako pakiet narzędzi `nexus_agents_agent_tools`: narzędzia `browser_*`, sterownik Chromium, router podglądu na żywo (właściciel kodu, testy, wydanie pakietu) | **wykonanie** przeglądarki serwerowej: proces sterownika w piaskownicy przebiegu, gniazdo konta, montowanie routera podglądu na żywo pod `/api/agent/v1/ext/agents/browser-live` (punkt wejścia `nexus_agent.routers`, prefiks `/api/agent/v1/ext/<składnik>/` z `docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe”; decyzja „Podział przeglądarki serwerowej: kod w agents, wykonanie w nexus-agent”) |
| orkiestracja produktu: kto, kiedy i z jakim profilem uruchamia przebieg; profil wersji podawany wyłącznie trasą wewnętrzną | wykonanie przebiegu i naliczenie zużycia; pobranie profilu z `nexus-agents` przed startem przebiegu |

Free: składnik w całości Premium. Każda trasa poza `/health/ready` sprawdza `nexus_plan=premium` i `nexus_active=true`; brak — 402 `wymagany-premium` z polami `service`. Aplikacje Free nie zawierają kodu `agents`; automatyzacje zdarzeniowe tylko **czytają** zdarzenia szyny (rozstrzygnięcie „Wspólne dane i synchronizacja”) publikowane przez aplikacje Free niezależnie od planu.

### 1.1 Rola w ekosystemie

Nexus Agents to usługa Premium, w której użytkownik i organizacja definiują, wersjonują i uruchamiają agentów specjalistycznych (instrukcja, dozwolone narzędzia z rejestru `nexus-agent`, źródła pamięci, zakresy danych, tryb, limity kredytów), budują automatyzacje uruchamiane harmonogramem albo zdarzeniem z aplikacji oraz zlecają zadania w przeglądarce Nexus One wykonywane przez Agenta Nexus z potwierdzeniami użytkownika (wymaganie dotyczące agenta sterującego przeglądarką Nexus One). `nexus-agents` jest właścicielem definicji i orkiestracji produktu; wykonanie przebiegów, podagentów, narzędzi i przeglądarki serwerowej należy do `nexus-agent`, który pobiera profil wersji agenta trasą wewnętrzną. Kod przeglądarki serwerowej (`browser_*`) utrzymuje `nexus-agents` jako pakiet narzędzi.

### 1.2 Zakres funkcji: Free i Premium

| Funkcja | Free | Premium |
|---|---|---|
| Katalog systemowy agentów i agenci użytkownika z wersjami | brak (402) | pełny; agenci organizacji (`scope=org`) dla członków organizacji Business |
| Automatyzacje harmonogramowe i zdarzeniowe | brak; aplikacje Free publikują zdarzenia na szynie zdarzeń niezależnie od planu, ale nic ich nie konsumuje w imieniu konta Free | limit `agents.automations`, miesięczny pułap kredytów, polityki pominięć |
| Zadania w przeglądarce Nexus One | brak (panel asystenta i karta „Zapytaj Nexus” tylko w Premium) | kanał WebSocket urządzenia, kroki z potwierdzeniami klas 1–3, dziennik `browser_step.*` |
| Przeglądarka serwerowa (`browser_*`) | brak | narzędzia w przebiegach, podgląd na żywo pod `/api/agent/v1/ext/agents/browser-live` |

### 1.3 Integracje z Nexus Home i innymi aplikacjami

| Składnik | Interfejs | Cel |
|---|---|---|
| `home` (Nexus Home) | moduł Agents w powłoce, trasy powłoki BFF (`/api/agents/v1/shell/*`, załącznik „Rejestr aplikacji” w `docs/architecture/overview.md`), powiadomienia (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”) o wynikach automatyzacji, informacja `browser-agent-info` w `home.consents` przed pierwszym zadaniem przeglądarki | interfejs, obowiązek informacyjny |
| `agent-nexus` | `GET /api/agents/v1/internal/profiles?refs=&user_id=&run_id=` (profil wersji), `POST /api/agent/v1/internal/runs` (przebieg automatyzacji tokenem usługi z `on_behalf_of_user_id`, `automation_run_id`), `GET /api/agent/v1/runs?agent_definition_id=`, narzędzie `browser_device_action`, routery `nexus_agent.routers`, pakiet `nexus_agents_agent_tools` | uruchamianie agentów i automatyzacji, przeglądarka |
| `one` (Nexus One) | kanał WebSocket urządzenia (token `nexus.agents.browser`, `aud=nexus-agents`, `device_id` z oświadczenia), łatka wykonawcy agenta sterującego przeglądarką w planie `one` (12 osobodni) | zadania w przeglądarce użytkownika |
| `memory` | źródła pamięci w definicji (`memory_sources`), zgody na zakresy danych (`data_scopes`) | kontekst i dostęp do danych |
| `workspace` | `GET /api/agents/v1/internal/resources/{type}/{id}/access`, zdarzenia usunięcia definicji i automatyzacji | agenci jako zasoby przestrzeni |
| `platnosci` | rezerwacje kredytów, `GET /api/billing/v1/internal/credit-balances/{sub}`, `billing.entitlements.changed`, `billing.credits.exhausted` | limity i wstrzymanie automatyzacji |
| `tozsamosc` | `identity.device.revoked` (zamknięcie kanału urządzenia), procedura usunięcia: `POST /api/agents/v1/internal/accounts/{sub}/stop-runs` (wyłączenie automatyzacji, anulowanie zadań przeglądarki), konsument `identity.account.deleted` z potwierdzeniem `receipts/agents`, część eksportu `parts/agents` po `identity.account.export_requested` | bezpieczeństwo kanału, usuwanie i eksport konta |
| aplikacje Free | zdarzenia szyny (rozstrzygnięcie „Wspólne dane i synchronizacja”, `docs/adr/0004-shared-data-and-sync.md`) jako wyzwalacze (`mail.message.received`, `calendar.event.created`, `cloud.file.created` i inne z katalogu typów) | automatyzacje zdarzeniowe |

### 1.4 Co przejmuje z obecnych projektów

| Źródło | Miejsce docelowe | Rodzaj |
|---|---|---|
| Nexus AI `api/modules/agenci.py`, `models/agenci.py`, `frontend/src/modules/agenci`, `docs/moduly/agenci.md` | definicje, wersje, katalog, interfejs | przenieść ze zmianą |
| Nexus AI `tools/przegladarka.py`, `tworczy/przegladarka.py`, `przegladarka.mjs`, `api/modules/przegladarka_na_zywo.py` | pakiet `nexus_agents_agent_tools` (wykonanie w `nexus-agent`) | wydzielić |
| Nexus AI automatyzacje w tle (harmonogram w `worker.py`) | `danaco-nexus-agents-scheduler`, `danaco-nexus-agents-triggers` | przebudować |
| Nexus One, funkcja agenta sterującego przeglądarką (`chrome/browser/actor`) | kanał urządzenia i protokół kroków | zbudować od nowa (strona serwera) |

### 1.5 Stan wyjściowy i źródła ustaleń

Źródła odczytane: `docs/architecture/product-vision.md`; `docs/architecture/overview.md`; `nexus-ai/backend/nexus/api/modules/agenci.py` (416 wierszy); `nexus-ai/backend/nexus/models/agenci.py`; `nexus-ai/docs/moduly/agenci.md`; `nexus-ai/frontend/src/modules/agenci/{index.tsx,api.ts,WlasniAgenci.tsx}`; `nexus-ai/backend/nexus/agent/polecenia.py` (wpisy `loop`, `schedule`); `nexus-ai/backend/nexus/kolejka_zadan.py`; `nexus-ai/backend/nexus/events.py`; `nexus-ai/backend/nexus/db.py` (`Conversation`, `Run`, `RunEvent`, `ToolCall`); `nexus-ai/backend/nexus/platnosci/kredyty.py` (`sprawdz_przed_zleceniem`, `koszt_przebiegu`); `nexus-ai/backend/nexus/platnosci/plany.py` (`kredyty_okresowo`); `nexus-ai/backend/nexus/tools/base.py` (`ToolRegistry`); `nexus-ai/backend/nexus/tools/przegladarka.py`; `nexus-ai/backend/nexus/tworczy/przegladarka.py`; `nexus-ai/backend/nexus/api/modules/przegladarka_na_zywo.py` (nagłówek i zasady); `nexus-ai/backend/tests/test_wlasni_agenci.py`, `test_agenci.py` (liczba testów); `nexus-one-1/PROGRESS.md` (funkcja agenta sterującego przeglądarką); `nexus-one-1/docs/architecture/funkcje-rozszerzone.md`; `nexus-one-1/docs/adr/0049-nexus-agentic-ai.md`; `nexus-one-1/docs/architecture/integracja-nexus.md` (rozdz. 4–7, etapy integracji z API Nexusa); `nexus-one-1/nexus-one-browser/patches/series` (łatki 0001–0018)

#### Stan faktyczny (ustalenia z kodu)

| Obszar | Co jest dziś | Źródło |
|---|---|---|
| Agenci użytkownika | tabela `agenci_uzytkownika` (`id`, `owner_id`, `nazwa` ≤80, `opis` ≤300, `instrukcja` Text ≤8000, `tryb` ∈ `chat/research/code/strona`, `projekt`, `ikona`, `uruchomienia`, `created_at`, `updated_at`); limit 40 agentów na konto (`LIMIT_AGENTOW`); brak wersji, brak listy narzędzi, brak zakresów danych, brak agentów organizacji | `models/agenci.py` |
| Uruchomienie agenta | `POST /api/agenci/wlasni/{id}/uruchom` skleja tekst „Pracujesz jako …” + instrukcja + zadanie w **jedną wiadomość użytkownika** i woła `create_task` — nowa rozmowa + `send_message`; agent nie ma własnego zestawu narzędzi, dziedziczy cały zestaw trybu | `api/modules/agenci.py` 382–415 |
| Zadania w tle | `POST /api/agenci/zadania` — osobna rozmowa w trybie i wiadomość w kolejce; `GET /api/agenci/zadania` — przebiegi w toku i z 24 h, drzewo podagentów ze zdarzeń `tool.started/finished/progress` (`summarize_events`) | `api/modules/agenci.py` 119–250 |
| Izolacja | cudzy agent — 404 (`_mojego_agenta`); przebiegi wybierane po `Conversation.owner_id` | `api/modules/agenci.py` 286–294 |
| Automatyzacje cykliczne | **nie istnieją**. Polecenia `/loop` i `/schedule` są zablokowane z komunikatem „Zadania cykliczne nie są jeszcze dostępne w Nexusie”; uzasadnienie w kodzie: „Wymaga harmonogramu po stronie Nexusa (propozycja: moduł Agenci)” | `agent/polecenia.py` 312–322 |
| „Automatyzacje w tle” | w praktyce = zadania w tle uruchamiane ręcznie (kolejka `runs`, `worker_concurrency`, kanał Valkey `nexus:queue`, zakończenie ogłaszane na `nexus:run-finished`) | `events.py`, `kolejka_zadan.py`, `docs/moduly/agenci.md` |
| Kredyty | `kredyty.sprawdz_przed_zleceniem` zatrzymuje zlecenie przy saldzie < `PROG_ZLECENIA` (1); koszt liczony po przebiegu (`koszt_przebiegu`), księga `RuchKredytow` | `platnosci/kredyty.py` |
| Narzędzia | `ToolRegistry` z `dla_agenta(name)`, `agent_names`, ukrywanie narzędzi; nazwy narzędzi przeglądarki serwera: `browser_open`, `browser_click`, `browser_type`, `browser_scroll`, `browser_back` | `tools/base.py`, `tools/przegladarka.py` |
| Przeglądarka agenta | Chromium **na serwerze** (gniazdo na konto `gniazdo_konta`), podgląd na żywo przez WebSocket z „Przejmij / Oddaj agentowi”, ochrona SSRF `check_url`, konto próbne odcięte (`KOMUNIKAT_GOSC`) | `tworczy/przegladarka.py`, `api/modules/przegladarka_na_zywo.py` |
| Interfejs | `index.tsx` (widok zadań odświeżany co 2,5 s, formularz zadania w tle), `WlasniAgenci.tsx` (lista, formularz, wzory: „Redaktor”, „Analityk”, „Sekretarz”), `api.ts` (`agenciApi`, `agentTree`, `elapsed`) | `frontend/src/modules/agenci/` |
| Testy | `test_wlasni_agenci.py` — 4 testy (tworzenie, doklejanie instrukcji, brak przecieku między kontami, projekt trybu Kod); `test_agenci.py` — 20 testów (flagi CLI, kolejka, Kod, Agenci) | `backend/tests/` |
| Nexus One, agent sterujący przeglądarką | faza **nierozpoczęta**; grupa 3 „Nexus steruje przeglądarką”: czynności na stronach na bazie `chrome/browser/actor` Chromium 154, głos, automatyzacje na żądanie, pobieranie i instalacja po potwierdzeniu, porównanie ofert; zasady: każda czynność widoczna i przerywalna, potwierdzenie przed płatnością, wysłaniem danych osobowych, pobraniem i uruchomieniem programu; brak dostępu do haseł i danych płatniczych; dziennik w panelu; ADR przed wdrożeniem | `PROGRESS.md` w. 25, `funkcje-rozszerzone.md` rozdz. 3, ADR-0049 |
| Kontrakt Nexus One — Nexus | etap kontraktu agenta wdrożony (01.10.2026): Bearer `at+jwt`, `aud=nexus-agents`, `POST /api/conversations/{id}/messages` z `kontekst_strony`, SSE `GET /api/runs/{id}/events`; etap „narzędzia przeglądarki wykonywane lokalnie” — „do uzgodnienia po etapie kontraktu agenta” | `integracja-nexus.md` rozdz. 4.3, 7; ADR-0049 |

## 2. Repozytorium i moduły


```
nexus-agents/
├── pyproject.toml                    # pakiet nexus_agents (Python 3.12, FastAPI, SQLAlchemy 2, Alembic)
├── apps/api/src/nexus_agents/
│   ├── app.py                        # aplikacja FastAPI, routery /api/agents/v1 i /api/agents/v1/internal
│   ├── bff/                          # logowanie nexus-agents-web, sesja w Valkey, ciasteczko __Host-nexus_agents_session, shell/*, proxy /agent/*
│   ├── auth.py                       # weryfikacja tokenu OIDC (JWKS nexus-identity), zakresy, kontrola planu (402)
│   ├── config.py                     # ustawienia DANACO_NEXUS_2_AGENTS_* (limity, adresy usług)
│   ├── db.py                         # silnik, sesje, schemat `agents`
│   ├── models/
│   │   ├── definitions.py            # AgentDefinition, AgentVersion
│   │   ├── automations.py            # Automation, AutomationRun
│   │   └── browser.py                # BrowserTask, BrowserTaskStep
│   ├── api/
│   │   ├── catalog.py                # katalog systemowy
│   │   ├── definitions.py            # definicje, wersje, uruchomienie
│   │   ├── automations.py            # automatyzacje i ich uruchomienia
│   │   ├── browser.py                # zadania przeglądarki (REST) i kanał urządzenia (WebSocket)
│   │   ├── internal.py               # profile dla nexus-agent, akcje przeglądarki dla narzędzia zdalnego
│   │   ├── resources.py              # GET /api/agents/v1/internal/resources/{type}/{id}/access (dla nexus-workspace)
│   │   ├── export.py                 # GET /api/agents/v1/export (eksport użytkownika z poziomu aplikacji)
│   │   └── privacy.py                # stop-runs wołane przez nexus-identity (krok 2 procedury usunięcia konta)
│   ├── privacy/
│   │   ├── consumers.py              # identity.account.deleted (usunięcie, potwierdzenie receipts/agents), identity.account.export_requested
│   │   ├── purge.py                  # usuwanie danych konta w kolejności: kroki → zadania → uruchomienia → automatyzacje → definicje
│   │   └── export.py                 # jedna funkcja budowy eksportu: trasa użytkownika i część eksportu konta (PUT do nexus-identity)
│   ├── audit.py                      # zapis agents.audit_log przez nexus_security.audit (model `docs/adr/0013-security-and-gdpr.md`, rozdział „Model wpisu (jeden DDL w 25 repozytoriach, migracja wzorcowa w `nexus-security`)”)
│   ├── catalog/                      # definicje systemowe w YAML (jeden plik = jeden agent)
│   ├── validation/
│   │   ├── tools.py                  # zgodność allowed_tools z GET /api/agent/v1/tools
│   │   ├── scopes.py                 # zgodność data_scopes ze zgodami nexus-memory
│   │   └── templates.py              # szablon zlecenia automatyzacji (bezpieczne podstawianie pól zdarzenia)
│   ├── scheduler/
│   │   ├── schedule.py               # obliczanie następnego wystąpienia (RRULE + strefa czasowa)
│   │   └── loop.py                   # pętla harmonogramu z dzierżawą
│   ├── triggers/
│   │   ├── consumer.py               # konsument szyny zdarzeń (rozstrzygnięcie „Wspólne dane i synchronizacja”; grupa konsumentów `agents`)
│   │   ├── filters.py                # warunki na polach zdarzenia
│   │   └── catalog.py                # typy zdarzeń dostępne jako wyzwalacze + wymagany zakres
│   ├── orchestration/
│   │   ├── launcher.py               # utworzenie przebiegu w nexus-agent dla wersji definicji
│   │   ├── credits.py                # kontrola salda i limitów kredytów (nexus-billing)
│   │   └── completion.py             # domknięcie automation_runs po agent.run.*
│   ├── browser/
│   │   ├── contract.py               # typy komunikatów kanału, lista działań, klasy ryzyka
│   │   ├── confirmations.py          # potwierdzenia: skrót kroku, ważność, weryfikacja
│   │   └── channel.py                # sesje urządzeń, przekazywanie akcji i wyników
│   ├── events.py                     # publikacja agents.* przez event_outbox (koperta z nexus-api-contracts)
│   └── metrics.py                    # nexus_agents_*
├── packages/agent-tools/                      # osobny pakiet Pythona nexus_agents_agent_tools (punkty wejścia nexus_agent.tools i nexus_agent.routers, `docs/architecture/agent-nexus.md`, decyzja „Punkty wejścia pakietów”), ładowany przez nexus-agent
│   ├── pyproject.toml
│   └── src/nexus_agents_agent_tools/
│       ├── server_browser/
│       │   ├── driver.py             # z tworczy/przegladarka.py (Przegladarka, gniazdo_konta, check_url, Lacze proxy)
│       │   ├── driver.mjs            # z tworczy/przegladarka.mjs (proces Node, CDP)
│       │   ├── tools.py              # z tools/przegladarka.py: browser_open, browser_click, browser_type, browser_scroll, browser_back
│       │   └── live_view.py          # z api/modules/przegladarka_na_zywo.py (router WebSocket podglądu, „Przejmij / Oddaj agentowi”), montowany pod /api/agent/v1/ext/agents/browser-live
│       └── device_browser/
│           └── tools.py              # browser_device_action: wywołanie POST /api/agents/v1/internal/browser/tasks/{id}/actions
├── migrations/                       # Alembic, schemat `agents`
├── apps/web/                         # moduł interfejsu dla powłoki Nexus Home (React, nexus-design)
│   └── src/{views/DefinitionsView.tsx, views/CatalogView.tsx, views/AutomationsView.tsx,
│            views/AutomationRunsView.tsx, views/BrowserTasksView.tsx, api/client.ts}
├── deploy/                           # szablony jednostek systemd: danaco-nexus-agents, danaco-nexus-agents-scheduler, danaco-nexus-agents-triggers (+ warianty -przedsionek), danaco-nexus-agents-kontrola (.service, .timer)
└── tests/{unit,api,e2e}/
```

Procesy (jednostki systemd, konto usługowe `nexus-agents` bez sudo, `ProtectSystem=strict`, `OnFailure=danaco-powiadom@%n.service`; nazwy według wzorca `danaco-nexus-<repo>-<proces>`; porty — rozdział „Porty i procesy składnika”):

| Jednostka | Rola | Port metryk (produkcja / przedsionek) | Skalowanie |
|---|---|---|---|
| `danaco-nexus-agents` | REST i BFF, WebSocket kanału urządzeń, trasy wewnętrzne, `/health/live`, `/health/ready` | 9451 / z rozdziału „Porty i procesy składnika” | kilka instancji; kanał urządzenia przypięty do instancji, przekazywanie akcji przez Valkey (`agents:device:<device_id>`) |
| `danaco-nexus-agents-scheduler` | wyzwalanie automatyzacji harmonogramowych | 9453 / z puli | jedna aktywna instancja (dzierżawa `pg_try_advisory_lock`, metryka `nexus_agents_scheduler_leader`), druga w gotowości |
| `danaco-nexus-agents-triggers` | konsument szyny, dopasowanie wyzwalaczy zdarzeniowych, konsumenci `identity.*`, wysyłka `event_outbox` | 9454 / z puli | grupa konsumentów; równoległość przez wiele instancji |
| `danaco-nexus-agents-kontrola` (`.timer`, co 15 min) | `nexus-agents doctor --json`: baza, Valkey, dzierżawa schedulera, zaległość grupy `agents`, `event_outbox` z wpisem niewysłanym dłużej niż 5 min (`docs/adr/0012-observability.md`) | — | jedna |

## 3. Model definicji agenta


Definicja (`agent_definitions`) to tożsamość agenta; treść jest w **niezmiennych wersjach** (`agent_versions`). Uruchomienie i automatyzacja wskazują konkretną wersję albo „bieżącą”.

| Pole wersji | Typ | Znaczenie i walidacja |
|---|---|---|
| `instruction` | text ≤ 8000 znaków | sposób pracy; przekazywany do `nexus-agent` jako instrukcja systemowa przebiegu, **nie** jako treść wiadomości użytkownika (zmiana względem `agenci.py` 397–401) |
| `mode` | enum `chat`, `research`, `code`, `site` | tryby `nexus-agent`; dzisiejsze `strona` (`MODES` w `runner.py`, `TRYBY` w `models/agenci.py`) — `site` po obu stronach (ustalenie „Przemianowanie trybu strona na site” wobec `docs/architecture/agent-nexus.md`, rozdział „Ustalenia z innymi dokumentami”); `code` wymaga `workspace_project_id` |
| `allowed_tools` | text[] | nazwy z rejestru `nexus-agent` (`GET /api/agent/v1/tools`); pusta lista = brak narzędzi Nexusa; nieznana nazwa — 422; zestaw zawsze przecinany z narzędziami dozwolonymi planem i trybem po stronie `nexus-agent` |
| `subagents_enabled` | bool | czy przebieg może zlecać podagentów (mechanizm w `nexus-agent`) |
| `memory_sources` | jsonb `[{"kind":"project"\|"collection"\|"conversation_set","id":…}]` | źródła Nexus Memory czytane jako kontekst; walidacja przez API `nexus-memory` (`docs/architecture/memory.md`) — źródło musi należeć do właściciela definicji albo do organizacji |
| `data_scopes` | text[] | zakresy danych aplikacji, na przykład `nexus.mail.read`, `nexus.calendar.write`, `nexus.cloud.read`; uruchomienie wymaga aktywnej zgody w `nexus-memory` dla użytkownika uruchamiającego; brak zgody — 403 `wymagana-zgoda` z polami `scopes` (kod jednolity z `docs/architecture/agent-nexus.md`, decyzja „Brak zgody na zakres aplikacji — 403 wymagana-zgoda”, i `docs/architecture/memory.md`, rozdział „Uwierzytelnianie, zakresy i kody odpowiedzi”; rozdział „Kody błędów”) |
| `workspace_project_id` | uuid null | projekt Nexus Workspace (`docs/architecture/workspace.md`) dla trybu `code` |
| `credit_limit_per_run` | int null | górny limit kredytów przebiegu; przekazywany do `nexus-agent` jako warunek przerwania |
| `output_target` | jsonb | gdzie zapisać wynik: `{"kind":"conversation"}` (domyślnie), `{"kind":"cloud","path":"Nexus/Agents/<nazwa>/"}`, `{"kind":"notification"}` |

## 4. Interfejsy


### 4.1 REST `/api/agents/v1`

Uwierzytelnienie: przeglądarka (moduł Agents w powłoce) — sesja BFF klienta poufnego `nexus-agents-web` (ciasteczko `__Host-nexus_agents_session`, `X-Nexus-Request` i kontrola `Origin` — `docs/architecture/overview.md`, rozdziały „Ustalenia” (tożsamość) i „Granice zaufania i zasady”), tokeny wyłącznie po stronie serwera; Nexus One i powłoki natywne — token OIDC z PKCE w nagłówku `Authorization`. Odbiorca tokenu: `aud=nexus-agents` (`docs/architecture/overview.md`, rozdział „Tokeny i zakresy”; odbiorca per API, RFC 8707) — klient Nexus One pobiera osobny token z parametrem `resource=https://agents.danaco-nexus.pl/api/agents/v1`. Wywołania `nexus-agents` → `nexus-agent` w imieniu użytkownika idą tokenem z wymiany RFC 8693 (`audience=nexus-agent`, zachowany `sub`, `act.client_id=nexus-agents-service`); w pracy bez użytkownika (automatyzacje) — token usługi na trasie wewnętrznej `POST /api/agent/v1/internal/runs` (rozdział „Przekazanie profilu do `nexus-agent`”). Moduł w przeglądarce widzi przebiegi przez proxy BFF `/api/agents/v1/agent/*` (do `/api/agent/v1/*`, SSE bez buforowania; zasada jak w `docs/architecture/ai.md`, decyzja o proxy BFF do `nexus-agent`). Trasy powłoki w BFF (załącznik „Rejestr aplikacji” w `docs/architecture/overview.md`): `GET /api/agents/v1/shell/context`, `PATCH …/shell/preferences`, `GET …/shell/suggest`, `GET …/shell/avatar`, `GET …/auth/login`, `GET …/auth/callback`, `POST …/auth/logout`; klient `nexus-agents-service` z zakresami `nexus.home.internal` i `nexus.search.internal`; zależność od kroków „Kontekst powłoki i API wewnętrzne powłoki” (`home`) i „@nexus/design-shell” (`design`). Błędy według katalogu z `docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”.

Zakresy: `nexus.agents` (odczyt i zapis własnych zasobów), `nexus.agents.browser` (kanał urządzenia i zadania przeglądarki — nadawany wyłącznie klientowi Nexus One, w tokenie powiązanym z kluczem urządzenia, rozdział „Przeciwdziałania i testy kanału sterowania przeglądarką Nexus One”), rola organizacji `org_admin` z oświadczeń tożsamości do zapisu agentów organizacji.

| Metoda | Ścieżka | Zakres | Opis |
|---|---|---|---|
| GET | `/catalog` | `nexus.agents` | agenci systemowi (bieżąca wersja, opis, wymagane zakresy danych) |
| POST | `/catalog/{slug}/install` | `nexus.agents` | kopia agenta systemowego do konta (albo organizacji, `org_admin`) jako nowa definicja z wersją 1 |
| GET | `/definitions?owner=me\|org\|workspace&workspace_id=&status=active\|archived&ids=` | `nexus.agents` | definicje użytkownika, jego organizacji albo dołączone do przestrzeni Workspace, której jest członkiem (rozdział „Zasoby `agents` w przestrzeniach Nexus Workspace”); sortowanie `run_count desc, name` (jak dziś); `ids=` (≤ 50) — wybór definicji do interfejsu (na przykład lista podagentów w kreatorze); **nie** jest źródłem profilu dla `nexus-agent` (profil wyłącznie z `/api/agents/v1/internal/profiles`, rozdział „Przekazanie profilu do `nexus-agent`”) |
| POST | `/definitions` | `nexus.agents` (+ `org_admin` dla `scope=org`) | nowa definicja z wersją 1; limit 40 na użytkownika (409 `konflikt` (`conflict` = `limit_reached`)) |
| GET | `/definitions/{id}` | `nexus.agents` | definicja z bieżącą wersją; cudza — 404 |
| PATCH | `/definitions/{id}` | `nexus.agents` | metadane: `name`, `description`, `icon`, `status` (archiwizacja) |
| DELETE | `/definitions/{id}` | `nexus.agents` | usunięcie definicji; wersje używane przez historię przebiegów zostają z `deleted_at`; automatyzacje definicji — `disabled` (wpisy `audit_log`: `agent.deleted`, `automation.disabled`); zdarzenie `agents.definition.deleted` (odłączenie odwołań w Workspace) |
| GET | `/definitions/{id}/versions` | `nexus.agents` | historia wersji |
| POST | `/definitions/{id}/versions` | `nexus.agents` | nowa niezmienna wersja (pełna treść); ustawia `current_version_id` |
| POST | `/definitions/{id}/versions/{version_no}/restore` | `nexus.agents` | nowa wersja z treścią wskazanej |
| POST | `/definitions/{id}/runs` | `nexus.agents` | uruchomienie: `{"task","version_no"?, "context_refs"?}` — 202 `{"run_id","conversation_id","events_url"}`; kontrola kredytów i zgód przed utworzeniem przebiegu; brak zgody — 403 `wymagana-zgoda`; przebieg tworzony przez `POST /api/agent/v1/runs` tokenem wymienionym (rozdział „Przekazanie profilu do `nexus-agent`”) |
| GET | `/definitions/{id}/runs?limit=` | `nexus.agents` | przebiegi tej definicji (z `nexus-agent`, filtr `agent_definition_id`) |
| GET | `/trigger-types` | `nexus.agents` | typy wyzwalaczy i zdarzeń z wymaganym zakresem danych |
| GET | `/automations` | `nexus.agents` | automatyzacje konta i organizacji |
| POST | `/automations` | `nexus.agents` | nowa automatyzacja (walidacja wyzwalacza, szablonu, limitów, zgód) |
| GET | `/automations/{id}` | `nexus.agents` | szczegóły, `next_run_at`, licznik dnia i miesiąca |
| PATCH | `/automations/{id}` | `nexus.agents` | zmiana; zmiana wyzwalacza przelicza `next_run_at` |
| DELETE | `/automations/{id}` | `nexus.agents` | usunięcie (`audit_log`) |
| POST | `/automations/{id}/pause`, `/resume` | `nexus.agents` | wstrzymanie i wznowienie (wznowienie zeruje `pause_reason`) |
| POST | `/automations/{id}/trigger` | `nexus.agents` | uruchomienie ręczne (wyzwalacz `manual`) |
| POST | `/automations/{id}/test` | `nexus.agents` | próba bez przebiegu: dopasowanie filtra do przykładowego zdarzenia i podgląd zlecenia |
| GET | `/automations/{id}/runs?status=&limit=` | `nexus.agents` | historia uruchomień automatyzacji |
| GET | `/automation-runs/{id}` | `nexus.agents` | jedno uruchomienie z przyczyną pominięcia i `run_id` |
| POST | `/browser/tasks` | `nexus.agents` | zadanie dla przeglądarki: `{"device_id","goal","definition_id"?,"start_url"?}`; 409 `konflikt` (`conflict` = `device_busy`), gdy urządzenie ma aktywne zadanie, albo (`conflict` = `device_offline`), gdy kanał jest zamknięty |
| GET | `/browser/tasks?device_id=&status=` | `nexus.agents` | lista zadań |
| GET | `/browser/tasks/{id}` | `nexus.agents` | zadanie ze stanem |
| GET | `/browser/tasks/{id}/steps` | `nexus.agents` | dziennik kroków (bez wartości pól wrażliwych) |
| POST | `/browser/tasks/{id}/cancel` | `nexus.agents` | przerwanie: anuluje przebieg i wysyła `task.stop` do urządzenia |
| POST | `/browser/tasks/{id}/steps/{step_id}/confirmation` | `nexus.agents.browser` | `{"decision":"approve"\|"reject","step_hash","device_signature"}` — droga zapasowa, gdy kanał WebSocket jest w trakcie ponownego łączenia; tylko z urządzenia, które wykonuje zadanie, z podpisem kluczem urządzenia (rozdział „Przeciwdziałania i testy kanału sterowania przeglądarką Nexus One”) |
| GET (WS) | `/browser/channel?device_id=` | `nexus.agents.browser` | kanał sterowania przeglądarką (rozdział „Agent sterujący przeglądarką Nexus One”) |
| GET | `/export` | `nexus.agents` | eksport z poziomu aplikacji: ZIP z `definitions.json`, `automations.json`, `automation_runs.json`, `browser_tasks.json`, `schema.json`; ta sama funkcja buduje część eksportu ekosystemu (rozdział „Kontrakt prywatności”); limit 1 na 24 h na konto (429 `zbyt-wiele-zadan`) |
| GET | `/health/live`, `/health/ready` | — | żywotność procesu; gotowość (baza, Valkey, `nexus-agent`, JWKS) — port HTTP, bez prefiksu API, Caddy z zewnątrz `404` (rozstrzygnięcie wiążące „Kontrola stanu i metryki”) |

Trasy wewnętrzne `/api/agents/v1/internal` — port wewnętrzny, token usługi (`client_credentials`, zakres `nexus.agents.internal`, `aud=nexus-agents`); każda trasa ma wykaz klientów `x-nexus-clients` (klient spoza wykazu — 403 `brak-uprawnien`):

| Metoda | Ścieżka | Wołający | Opis |
|---|---|---|---|
| GET | `/profiles?refs=&user_id=&run_id=` | `nexus-agent` | profile przebiegu i podagentów, rozdział „Przekazanie profilu do `nexus-agent`”; `refs` — lista do 16 pozycji `<agent_definition_id>` albo `<agent_definition_id>@<agent_version_id>`; definicja niedostępna dla `user_id` — pozycja w `denied[]` z `reason` (`not_found`, `grant_missing`, `plan_inactive`) |
| POST | `/browser/tasks/{task_id}/actions` | `nexus-agent` (narzędzie `browser_device_action`) | przekazanie działania do urządzenia; odpowiedź po wyniku kroku albo 409 `konflikt` (`conflict` = `step_timeout`) po `step_timeout_s`; `run_id` żądania musi równać się `browser_tasks.run_id` (inaczej 404) |
| GET | `/resources/{resource_type}/{resource_id}/access?user_id=` | `nexus-workspace` | kontrakt `docs/architecture/workspace.md`, rozdział „Trasa sprawdzenia dostępu do zasobu”: 200 `{"title","owner_user_id"}` albo 404; typy w rozdziale „Zasoby `agents` w przestrzeniach Nexus Workspace” |
| POST | `/accounts/{sub}/stop-runs` | wyłącznie `nexus-identity` (token klienta `nexus-identity-service`; krok 2 procedury z `docs/architecture/overview.md`, rozdział „Cykl życia konta”) | flaga `agents:frozen:<sub>`, wyłączenie automatyzacji, anulowanie zadań przeglądarki z `task.stop`, zamknięcie kanałów urządzeń, blokada nowych uruchomień konta; idempotentne po `deletion_id`; 200 `{"stopped":n,"running":0}`; zadanie przeglądarki, którego urządzenie nie potwierdziło `task.stop` w 20 s — 409 `konflikt` (`conflict` = `runs_in_progress`, `running`) — procedura przerwana po stronie `nexus-identity`, konto bez zmian |

Usunięcie danych konta i część eksportu nie mają tras: `agents` jest konsumentem `identity.account.deleted` i `identity.account.export_requested` (rozdziały „Zdarzenia odbierane” i „Kontrakt prywatności”).

### 4.1a Przekazanie profilu do `nexus-agent` (jedno rozwiązanie uzgodnione z `docs/architecture/agent-nexus.md`)

Rozbieżność z wersji 1: `docs/architecture/agent-nexus.md` (rozdziały „Trasy REST” i „Podagenci w przebiegu”, krok „Podagenci i agenci specjalistyczni”) pobiera definicje przez publiczne `GET /api/agents/v1/definitions?ids=` i przyjmuje w `POST /runs` tylko `agent_definition_id`; `docs/architecture/agents.md` wymagał `agent_version_id` i trasy `/api/agents/v1/internal/versions/{id}/profile`. Rozstrzygnięcie (obowiązuje obie strony; zmiany w `docs/architecture/agent-nexus.md` — ustalenia „Pola przebiegu agenta”, „Profil przebiegu i podagentów z trasy wewnętrznej” i „Narzędzie browser_device_action i trasa wewnętrzna przebiegu” w rozdziale „Ustalenia z innymi dokumentami”):

| Element | Ustalenie |
|---|---|
| Pola wejścia `POST /api/agent/v1/runs` | `agent_definition_id?` (nazwa z `docs/architecture/agent-nexus.md`, bez zmian) **+** `agent_version_id?` (przypięta wersja; brak — bieżąca wersja rozstrzygana przez `nexus-agents` w chwili pobrania profilu) **+** `automation_run_id?` **+** `browser_task_id?`; `agent_version_id` bez `agent_definition_id` — 422 |
| Kto podaje pola | klient (Nexus AI, Nexus One) podaje wyłącznie `agent_definition_id` (i opcjonalnie `agent_version_id`); `automation_run_id` i `browser_task_id` przyjmowane tylko z tokenu z `act.client_id=nexus-agents` albo z trasy wewnętrznej `docs/architecture/agent-nexus.md` — od innego klienta — 422 `walidacja` (`code` = `field_not_allowed`) |
| Jedyne źródło profilu | `GET /api/agents/v1/internal/profiles?refs=&user_id=&run_id=` wołane przez `nexus-agent` przy przyjęciu przebiegu (przed rezerwacją kredytów); publiczne `GET /api/agents/v1/definitions?ids=` służy tylko interfejsowi i **nie** zwraca instrukcji ani narzędzi w kształcie profilu |
| Podagenci | ta sama trasa: `refs` zawiera definicję główną i definicje podagentów wskazane w wersji (pole `subagent_definition_ids` w odpowiedzi profilu głównego) — `nexus-agent` wkłada je do `--agents` obok `pomocnik` (`docs/architecture/agent-nexus.md`, rozdział „Podagenci w przebiegu”) |
| Odpowiedź profilu | `{"profiles":[{"agent_definition_id","agent_version_id","version_no","name","instruction","mode","allowed_tools","subagents_enabled","subagent_definition_ids","memory_sources","data_scopes","credit_limit","output_target"}],"denied":[…]}`; `data_scopes` tylko z aktywną zgodą użytkownika `user_id`; `credit_limit` = `min(credit_limit_per_run wersji, credit_limit_per_run automatyzacji)` gdy podano `automation_run_id`, inaczej z wersji |
| Zapis w `agent.runs` (`docs/architecture/agent-nexus.md`, rozdział „Model danych — schemat `agent` (PostgreSQL)”) | kolumny `agent_definition_id` (jest), `agent_version_id`, `automation_run_id`, `browser_task_id` (nowe, uuid null); filtr `GET /api/agent/v1/runs?agent_definition_id=` |
| Limit kredytów przebiegu | `nexus-agent` przerywa przebieg, gdy suma zużycia segmentów przekroczy `credit_limit` — `end_reason=credit_limit` (nowa wartość obok `credits`, `plan_cap`); rezerwacja w `nexus-billing` z `estimate ≤ credit_limit` |
| Praca bez użytkownika | automatyzacja harmonogramowa i zdarzeniowa nie ma tokenu użytkownika — `POST /api/agent/v1/internal/runs` (nowa trasa `docs/architecture/agent-nexus.md`, zakres `nexus.agent.internal`, tylko `client_id=nexus-agents`) z `on_behalf_of_user_id`, obowiązkowym `automation_run_id` i `source_app="agents"`; uruchomienie ręczne z interfejsu — trasa publiczna tokenem wymienionym |
| Brak `nexus-agents` | `GET /profiles` niedostępne — przebieg z `agent_definition_id` kończy się `failed` / `error_code=agents_unavailable` (model nie ruszył, zużycie 0); `nexus-agent` nie uruchamia przebiegu z instrukcją z pamięci podręcznej starszą niż 60 s |

### 4.2 Zdarzenia emitowane (szyna zdarzeń z rozstrzygnięcia „Wspólne dane i synchronizacja”, koperta z `docs/architecture/overview.md`, rozdział „Zdarzenia”)

| Typ | Kiedy | `data` |
|---|---|---|
| `agents.definition.created` | nowa definicja | `definition_id`, `scope` |
| `agents.definition.updated` | zmiana metadanych albo nowa wersja | `definition_id`, `version_no` |
| `agents.definition.deleted` | usunięcie | `definition_id`, `resource_type="agent_definition"`, `resource_id` (odbiorca: `nexus-workspace` — odłączenie odwołania, `docs/architecture/workspace.md`, rozdział „Zdarzenia”) |
| `agents.automation.created`, `agents.automation.updated` | cykl życia automatyzacji | `automation_id`, `trigger_type` |
| `agents.automation.deleted` | usunięcie automatyzacji (także kaskadą z definicji) | `automation_id`, `trigger_type`, `resource_type="automation"`, `resource_id` (odbiorca: `nexus-workspace`) |
| `agents.automation.paused` | ręcznie albo automatycznie | `automation_id`, `pause_reason` (`user`, `credit_limit`, `daily_limit`, `grant_missing`, `failures`, `plan_inactive`, `device_revoked`) |
| `agents.automation_run.started` | utworzono przebieg | `automation_run_id`, `automation_id`, `run_id` |
| `agents.automation_run.completed`, `agents.automation_run.failed` | domknięcie po `agent.run.*` | `automation_run_id`, `run_id`, `credits_used` |
| `agents.automation_run.skipped` | warunek nie pozwolił uruchomić | `automation_run_id`, `skip_reason` |
| `agents.browser_task.created`, `agents.browser_task.completed`, `agents.browser_task.failed`, `agents.browser_task.cancelled` | cykl zadania przeglądarki | `browser_task_id`, `device_id`, `run_id` |
| `agents.browser_task.confirmation_requested` | krok wymaga potwierdzenia | `browser_task_id`, `step_id`, `risk_class`, `summary` |
| `agents.browser_task.confirmation_resolved` | decyzja użytkownika albo wygaśnięcie | `step_id`, `decision` (`approved`, `rejected`, `expired`) |

`agents.automation_run.failed`, `.automation.paused` i `.browser_task.confirmation_requested` są źródłami powiadomień (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”, `notifier`). Koperta według rozstrzygnięcia wiążącego „Koperta zdarzeń” (`source` = `nexus-agents/api`, `nexus-agents/scheduler` albo `nexus-agents/triggers`); wysyłka przez tabelę `agents.event_outbox` zapisywaną w tej samej transakcji co zmiana stanu (rozstrzygnięcie wiążące „Tabela wychodząca”), transport `docs/adr/0004-shared-data-and-sync.md`.

### 4.3 Zdarzenia odbierane

Nazwy według `docs/architecture/overview.md`, rozdział „Zdarzenia”, i dokumentów wydawców. Usunięcie i eksport konta przychodzą z szyny jako `identity.account.deleted` i `identity.account.export_requested` (rozstrzygnięcia wiążące „Usunięcie konta” i „Eksport danych”); wcześniej `nexus-identity` woła synchronicznie `stop-runs` (rozdział „REST `/api/agents/v1`”). Brak kredytów wykrywany jest synchronicznie (bez subskrypcji `billing.credits.exhausted`).

| Typ (właściciel nazwy) | Reakcja |
|---|---|
| `agent.run.completed` / `agent.run.failed` / `agent.run.cancelled` (`docs/architecture/agent-nexus.md`, rozdział „Zdarzenia na szynie”) | domknięcie `automation_runs` i `browser_tasks` po `run_id`; `credits_used` z `data.credits_charged`; `agent.run.failed` z `end_reason=credits` — automatyzacja `paused` / `credit_limit`; `end_reason=credit_limit` (limit przebiegu) — tylko `failed` uruchomienia, `consecutive_failures+1` |
| zdarzenia aplikacji z tabeli wyzwalaczy (rozdział „Tabela wyzwalaczy”) | dopasowanie automatyzacji zdarzeniowych |
| `memory.grant.revoked` (`docs/architecture/memory.md`) | automatyzacje i definicje użytkownika wymagające cofniętego zakresu — `paused` / `grant_missing`; bieżące zadania przeglądarki z tym zakresem — `cancelled` |
| `billing.entitlements.changed` (`docs/architecture/billing.md`) | `nexus_active=false` albo `nexus_plan≠premium` — wszystkie automatyzacje konta `paused` / `plan_inactive`, kanały urządzeń zamknięte (4402); powrót planu nie wznawia automatycznie (decyzja „Wstrzymanie automatyzacji po wygaśnięciu planu”) |
| `billing.credits.low` (`docs/architecture/billing.md`) | bez zmiany stanu; flaga w odpowiedzi `GET /automations` (`credits_low=true`) do ostrzeżenia w interfejsie |
| brak kredytów (bez zdarzenia) | wykrycie synchroniczne: krok 5 uruchomienia (rozdział „Przebieg uruchomienia automatyzacji”, `GET /api/billing/v1/internal/credit-balances/{sub}`) albo 402 `brak-kredytow` z `POST /api/agent/v1/runs` — `skipped` / `credit_limit`, automatyzacja `paused` / `credit_limit` |
| `identity.account.export_requested` (`docs/architecture/identity.md`) | budowa części eksportu `agents`, gdy `required_parts` zawiera `agents`; zapis `PUT /api/identity/v1/internal/exports/{id}/parts/agents` z nagłówkiem `Repr-Digest: sha-256=…` (rozdział „Kontrakt prywatności”) |
| `identity.account.deleted` (`docs/architecture/identity.md`) | usunięcie danych konta i potwierdzenie `receipts/agents` (rozdział „Kontrakt prywatności”) |
| `identity.session.revoked` | zamknięcie kanałów urządzeń otwartych tokenem z tej sesji (`sid`), kod 4401 |
| `identity.device.revoked` (`docs/architecture/identity.md`) | zamknięcie kanału urządzenia (4401), `browser_tasks` urządzenia — `cancelled`, automatyzacje z `executor=browser` na tym urządzeniu — `paused` / `device_revoked` |
| `identity.organization.membership_changed` z `role=null` (`docs/architecture/identity.md`) | członek traci dostęp do definicji organizacji; jego automatyzacje oparte na definicji organizacji — `paused` / `plan_inactive` do decyzji użytkownika |
| `workspace.workspace.deleted`, `workspace.resource.detached` (`docs/architecture/workspace.md`) | brak zmian w danych `agents` (odwołania żyją w `nexus-workspace`); unieważnienie pamięci podręcznej dostępu przez przestrzeń |

### 4.4 Kody błędów (ujednolicone z `docs/architecture/agent-nexus.md`, `docs/architecture/memory.md`, `docs/adr/0013-security-and-gdpr.md`)

| Sytuacja | Kod HTTP i treść | Zgodność |
|---|---|---|
| brak Premium | 402 `wymagany-premium` z polami `service` | `docs/architecture/overview.md` |
| brak kredytów przy uruchomieniu ręcznym | 402 `brak-kredytow` z polami `service` (przekazane z `nexus-agent`) | `docs/architecture/agent-nexus.md`, rozdział „Zasady wspólne” |
| zasób cudzy albo nieistniejący | 404 `nie-znaleziono` | `docs/adr/0013-security-and-gdpr.md`, rozdział „Zasady”, pkt 1 |
| brak zgody na zakres danych przed startem (nigdy nie udzielona albo cofnięta przed uruchomieniem) | 403 `wymagana-zgoda` z polami `scopes`, `consent_url` | `docs/architecture/agent-nexus.md`, decyzja „Brak zgody na zakres aplikacji → 403 wymagana-zgoda”, `docs/architecture/memory.md`, rozdział „Uwierzytelnianie, zakresy i kody odpowiedzi” |
| zgoda cofnięta w trakcie przebiegu (token przebiegu odrzucony przez aplikację) | 403 `wymagana-zgoda` — zwraca API aplikacji, `agents` widzi skutek jako `agent.run.failed` | `docs/adr/0013-security-and-gdpr.md` zagrożenie 19 |
| brak zakresu OIDC, rola `org_admin` wymagana | 403 `brak-uprawnien` | `docs/architecture/agent-nexus.md`, krok „Uwierzytelnienie OIDC” |
| limit definicji, aktywne zadanie na urządzeniu, konflikt wersji | 409 `konflikt` z `conflict` ∈ {`limit_reached`, `device_busy`, `version_conflict`} | `docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)” |
| urządzenie bez kanału | 409 `konflikt` (`conflict` = `device_offline`) | — |

### 4.5 Zasoby `agents` w przestrzeniach Nexus Workspace (kontrakt `docs/architecture/workspace.md`)

| `resource_type` | `resource_id` | Kto ma dostęp (`…/access` — 200) | Skutek dołączenia do przestrzeni | Zdarzenie usunięcia |
|---|---|---|---|---|
| `agent_definition` | `agent_definitions.id` | właściciel (`scope=user`), członek organizacji (`scope=org`), członek przestrzeni, do której definicja jest dołączona (sprawdzenie zwrotne `GET /api/workspace/v1/internal/access?user_id=&workspace_id=`) | członkowie przestrzeni widzą definicję w katalogu i uruchamiają ją ze **swoimi** zgodami (decyzja „Uprawnienia danych agenta organizacji liczone dla członka uruchamiającego”); edycja tylko właściciel albo `org_admin` | `agents.definition.deleted` |
| `automation` | `automations.id` | właściciel; członek przestrzeni z rolą ≥ `viewer` (tylko odczyt historii uruchomień) | wspólny podgląd historii uruchomień w przestrzeni; uruchamianie, edycja i wstrzymanie tylko właściciel | `agents.automation.deleted` |

Odpowiedź `GET /api/agents/v1/internal/resources/{resource_type}/{resource_id}/access?user_id=`: `200 {"title":"<name>","owner_user_id","resource_type","owner_scope":"user|org"}` albo `404` (nieznany typ, brak zasobu, brak dostępu — jednakowo). Odpowiedź ≤ 50 ms p95 (zapytanie po kluczu głównym + jedno zapytanie do `nexus-workspace`, pamięć podręczna 30 s). Członkowie przestrzeni widzą zasoby dołączone przez `GET /api/agents/v1/definitions?owner=workspace&workspace_id=` (dopisane do trasy z 4.1).

### 4.6 Kontrakt prywatności (rozstrzygnięcia wiążące „Usunięcie konta” i „Eksport danych”, `docs/architecture/overview.md`, rozdział „Cykl życia konta” i załącznik „Usunięcie konta i eksport danych”)

| Element | Realizacja w `agents` | Kryterium |
|---|---|---|
| zatrzymanie (krok 2 procedury) | trasa `POST /api/agents/v1/internal/accounts/{sub}/stop-runs` wołana przez `nexus-identity`: najpierw flaga `agents:frozen:<sub>` w Valkey (scheduler i konsument wyzwalaczy pomijają konto, żeby wyścig z pętlą harmonogramu nie utworzył nowego uruchomienia), potem automatyzacje `status=disabled`, `pause_reason=account_deletion`; `browser_tasks` aktywne — `cancelled` z `task.stop`; kanały urządzeń zamknięte (4401); trwające przebiegi zatrzymuje `nexus-agent` własną trasą `stop-runs`; flaga usuwana po usunięciu danych | `tests/e2e/test_privacy.py::test_stop_before_delete_no_new_runs` — zdarzenie wyzwalające opublikowane po `stop-runs` nie tworzy `automation_runs`; `::test_stop_idempotent`; `::test_stop_409_when_device_does_not_ack` |
| usunięcie (krok 4) | konsument `identity.account.deleted` (grupa `agents.events`; `subject`, `data.deletion_id`, `data.organization_ids`), idempotentny po `deletion_id` (`processed_events`); kolejność: `browser_task_steps` — `browser_tasks` — `automation_runs` — `automations` — `agent_versions` i `agent_definitions` (`scope=user`) — wiersze `event_outbox` konta; definicje `scope=org` zostają, `created_by` w definicjach i wersjach — `NULL`; zrzuty kroków w Cloud usuwa `cloud` (folder `Nexus/Agents/` należy do konta); wpis `account.purged` w `audit_log`, metryka `nexus_agents_account_purges_total`; potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/agents` z `{"deletion_id","result":"deleted"}` (także dla konta nieznanego) | `::test_delete_idempotent` (to samo zdarzenie dwa razy — jedno usunięcie i jedno potwierdzenie); `::test_delete_unknown_account_receipt`; po usunięciu 0 wierszy konta w tabelach schematu `agents` (poza `audit_log` z pseudonimem) |
| błąd | zdarzenie nie jest potwierdzane w grupie i wraca do ponowienia; brak potwierdzenia w 24 h — `nexus-identity` publikuje zdarzenie ponownie | test kontraktowy `testy-kontraktowe/prywatnosc` (krok „Testy kontraktowe izolacji, kodów odpowiedzi, prywatności i wstrzyknięć” z `docs/adr/0013-security-and-gdpr.md`); E2E ekosystemu `repozytorium/testy-e2e/usuniecie-konta.spec.ts` |
| eksport | jedna funkcja `privacy/export.py` dla dwóch wejść: trasa użytkownika `GET /api/agents/v1/export` i część eksportu konta — konsument `identity.account.export_requested` (gdy `required_parts` zawiera `agents`) zapisuje ZIP `PUT /api/identity/v1/internal/exports/{id}/parts/agents` z nagłówkiem `Repr-Digest: sha-256=…` w terminie 72 h; pliki `README.txt`, `definitions.json` (definicje z wszystkimi wersjami), `automations.json`, `automation_runs.json` (90 dni), `browser_tasks.json` (90 dni, z krokami z ostatnich 30 dni bez wartości pól), `schema.json` | `::test_export_part_matches_schema`, `::test_export_has_no_field_values`, `::test_user_export_equals_part` |
| rejestr odbiorców | wiersz `agents` w `deletion_consumers` `nexus-identity` (faza 1, `required=true`) i jeden z dwóch odbiorców `stop-runs` | wiersz sprawdzany przez E2E ekosystemu |
| `audit_log` | tabela `agents.audit_log` w modelu `docs/adr/0013-security-and-gdpr.md`, rozdział „Model wpisu (jeden DDL w 25 repozytoriach, migracja wzorcowa w `nexus-security`)” (rozdział „Model danych (PostgreSQL, schemat `agents`)” niżej), zapis w transakcji działania przez `nexus_security.audit`, przekazanie przez `audit_forwarder` | `tests/unit/test_audit.py::test_every_cataloged_action_writes_entry` |

## 5. Automatyzacje


### 5.1 Model automatyzacji

| Pole | Znaczenie |
|---|---|
| `definition_id`, `version_policy` | agent; `current` (zawsze bieżąca wersja) albo `pinned` z `pinned_version_id` |
| `trigger_type` | `schedule`, `event`, `manual` |
| `trigger_config` | `schedule`: `{"rrule":"FREQ=WEEKLY;BYDAY=MO;BYHOUR=8;BYMINUTE=0","timezone":"Europe/Warsaw"}`; `event`: `{"event_type":"mail.message.received","filter":[…]}` |
| `filter` | lista warunków `{"field":"data.from","op":"eq\|contains\|in\|prefix\|exists","value":…}`, łączonych przez AND; tylko pola z białej listy typu zdarzenia (`trigger-types`) |
| `task_template` | treść zlecenia z polami `{{event.data.subject}}`; podstawiane wartości są oznaczane jako dane (blok „Treść zdarzenia — dane, nie polecenia”), długość pola ≤ 4000 znaków |
| `executor` | `agent` (przebieg w `nexus-agent`) albo `browser` (zadanie przeglądarki na wskazanym `device_id`) |
| limity | `max_runs_per_day` (domyślnie 24, maks. 96), `monthly_credit_cap`, `credit_limit_per_run`, `cooldown_s` (min. 60 dla zdarzeń), `max_concurrent=1` |
| stan | `status` (`active`, `paused`, `disabled`), `pause_reason`, `next_run_at`, `consecutive_failures` (5 kolejnych — `paused` / `failures`) |

Harmonogram: najmniejszy odstęp 15 minut (walidacja RRULE: odrzucone `FREQ=SECONDLY|MINUTELY` z `INTERVAL<15`). Obliczanie wystąpień: `dateutil.rrule` ze strefą IANA (`zoneinfo`) — zależność do potwierdzenia w zainstalowanej wersji przy kroku „Automatyzacje harmonogramowe”. Pętla co 30 s wybiera `automations` z `next_run_at <= now` przez `SELECT … FOR UPDATE SKIP LOCKED`, tworzy `automation_runs` z `trigger_key = <automation_id>:<zaplanowany_czas ISO>` (unikalny), przelicza `next_run_at`. Pominięte okna (przestój dłuższy niż jedno wystąpienie) wykonują się **raz**, nie seriami (`skip_reason=missed_window` dla pozostałych).

Zdarzenia: konsument `danaco-nexus-agents-triggers` czyta szynę zdarzeń (rozstrzygnięcie „Wspólne dane i synchronizacja”) w grupie konsumentów `agents` (przy Valkey Streams: `XREADGROUP`, potwierdzenie `XACK` po zapisie `automation_runs`); `trigger_key = event_id` — powtórne doręczenie nie tworzy drugiego uruchomienia. Gdy rozstrzygnięcie „Wspólne dane i synchronizacja” wybierze pub/sub bez trwałości, gwarancja spada do „co najwyżej raz” — zapisane w rejestrze decyzji jako warunek wobec tego rozstrzygnięcia.

### 5.2 Tabela wyzwalaczy

| `trigger_type` | Źródło (`event_type`) | Aplikacja / składnik | Wymagany zakres danych | Pola filtra | Przykład użycia |
|---|---|---|---|---|---|
| `schedule` | zegar `danaco-nexus-agents-scheduler` | `agents` | według definicji | — | raport tygodniowy z poczty w poniedziałek 8:00 |
| `manual` | `POST /automations/{id}/trigger`, przycisk w interfejsie, Nexus One („automatyzacje na żądanie” w funkcji agenta sterującego przeglądarką) | `agents`, `one` | według definicji | — | pobranie raportu ze strony banku na żądanie |
| `event` | `mail.message.received` | `mail` | `nexus.mail.read` | `data.mailbox_id`, `data.mailbox_role`, `data.thread_id`, `data.has_attachments`; nadawcę i temat agent czyta konektorem po wyzwoleniu | streszczenie nowych wiadomości ze skrzynki odbiorczej |
| `event` | `calendar.event.created`, `calendar.event.updated` | `calendar` | `nexus.calendar.read` | `data.calendar_id`, `data.start`, `data.end`, `data.recurring` | przygotowanie notatki przed spotkaniem |
| `event` | `calendar.task.due` | `calendar` | `nexus.calendar.read` | `data.due`, `data.fire_at` | przypomnienie z planem działania |
| `event` | `cloud.file.created` | `cloud` | `nexus.cloud.read` | `data.path` (prefiks), `data.mime`, `data.size` | OCR i opis faktur w `Faktury/` |
| `event` | `contacts.contact.created` | `contacts` | `nexus.contacts.read` | `data.address_book_id` | uzupełnienie danych firmy z rejestrów |
| `event` | `chat.message.created` | `chat` (`docs/architecture/chat.md`, rozdział „Interfejsy”) | `nexus.chat.read` | `data.conversation_id`, `data.kind`, `data.has_attachments`; tylko gdy `user_id` ∈ `data.recipient_ids` | streszczenie nowych wiadomości wskazanej rozmowy |
| `event` | `agent.run.completed` | `agent-nexus` | — | `data.agent_definition_id`, `data.status` | łańcuch: wynik jednego agenta zleca drugiego (głębokość łańcucha ≤ 3, `chain_depth` w kontekście) |
| `event` | `workspace.resource.attached` | `workspace` (`docs/architecture/workspace.md`, rozdział „Zdarzenia”) | członkostwo w przestrzeni `workspace_id` (sprawdzane `GET /api/workspace/v1/internal/access` przy każdym dopasowaniu; zgoda Memory niepotrzebna — dane przestrzeni nie są danymi aplikacji Free) | `data.workspace_id`, `data.service`, `data.resource_type` | przegląd nowego dokumentu, strony albo grafiki dołączonej do projektu |
| `event` | `workspace.code_session.merged` | `workspace` (`docs/architecture/workspace.md`, rozdział „Zdarzenia”) | członkostwo w przestrzeni (jak wyżej) | `data.project_id` | przegląd zmian po scaleniu sesji kodu |

Katalog `triggers/catalog.py` jest jedynym miejscem, gdzie typ zdarzenia staje się wyzwalaczem; nazwy i pola `data` według dokumentów wydawców (`docs/architecture/mail.md`, `docs/architecture/calendar.md`, `docs/architecture/cloud.md`, `docs/architecture/contacts.md`, `docs/architecture/chat.md`, `docs/architecture/workspace.md`, `docs/architecture/agent-nexus.md`). Treść obiektu (nadawca, temat, tytuł) agent pobiera po wyzwoleniu konektorem — zdarzenia jej nie niosą.

### 5.3 Przebieg uruchomienia automatyzacji

| Krok | Działanie | Wynik przy niepowodzeniu |
|---|---|---|
| 1 | zapis `automation_runs` (`status=pending`, `trigger_key` unikalny) | duplikat — koniec bez zdarzenia |
| 2 | konto nie jest zamrożone (`agents:frozen:<sub>`, rozdział „Kontrakt prywatności”) i plan użytkownika aktywny (`GET /api/billing/v1/entitlements/{sub}`) | `skipped` / `account_frozen` (bez zdarzenia do powiadomień) albo `skipped` / `plan_inactive`, automatyzacja `paused` |
| 3 | zgody na zakresy danych aktywne (`GET /api/memory/v1/internal/grants/check`) | `skipped` / `grant_missing`, automatyzacja `paused` / `grant_missing` |
| 4 | limit dzienny i `cooldown_s` | `skipped` / `daily_limit` albo `cooldown` |
| 5 | saldo kredytów ≥ próg (`nexus-billing`, odpowiednik `kredyty.sprawdz_przed_zleceniem`) oraz suma `credits_used` w miesiącu + `credit_limit_per_run` ≤ `monthly_credit_cap` | `skipped` / `credit_limit`, automatyzacja `paused` / `credit_limit` |
| 6 | szablon zlecenia — treść; `POST /api/agent/v1/internal/runs` (token usługi, rozdział „Przekazanie profilu do `nexus-agent`”) z `on_behalf_of_user_id`, `agent_definition_id`, `agent_version_id` (przy `version_policy=pinned`), `automation_run_id`, `source_app="agents"`, `context_refs` (na przykład `{app:"mail", type:"message", id}`), `Idempotency-Key: <automation_run_id>`; `nexus-agent` pobiera profil z `GET /api/agents/v1/internal/profiles` | `failed` / `launch_error`, `consecutive_failures+1`; 402 `brak-kredytow` — `skipped` / `credit_limit` i pauza; 403 `wymagana-zgoda` — `skipped` / `grant_missing` i pauza `grant_missing` |
| 7 | `status=running`, `run_id`; zdarzenie `agents.automation_run.started` | — |
| 8 | po `agent.run.*`: `completed` / `failed`, `credits_used`; wynik zapisany według `output_target` | — |

## 6. Agent sterujący przeglądarką Nexus One


### 6.1 Odwołania

| Dokument Nexus One | Co wnosi do kontraktu |
|---|---|
| `nexus-one-1/docs/architecture/funkcje-rozszerzone.md` rozdz. 3 | zakres: czynności na stronach (`chrome/browser/actor` Chromium 154), polecenia głosowe, automatyzacje na żądanie, pobieranie i instalacja po potwierdzeniu, porównanie ofert; zasady bezpieczeństwa |
| `nexus-one-1/docs/adr/0049-nexus-agentic-ai.md` | asystent = interfejs przebiegów Agenta Nexus; narzędzia wykonywane lokalnie w przeglądarce; dziennik kroków i przerwanie; potwierdzenia; brak dostępu do haseł i płatności; ADR przed wdrożeniem narzędzi |
| `nexus-one-1/docs/architecture/integracja-nexus.md` rozdz. 4.3, 7 | etap kontraktu agenta: Bearer `at+jwt`, `aud=nexus-agents`, `kontekst_strony`, SSE `runs`; urządzenie `device_id` w module Sprzęt (`kind="nexus-one"`) |
| `nexus-one-1/PROGRESS.md` (funkcja agenta sterującego przeglądarką nierozpoczęta) | każda grupa tej funkcji z makietą do akceptacji właściciela i ADR — kontrakt poniżej jest wkładem do tego ADR |

### 6.2 Podział wykonania

| Strona | Odpowiada za |
|---|---|
| `nexus-agent` (`docs/architecture/agent-nexus.md`) | wykonanie narzędzia zdalnego `browser_device_action` z pakietu `nexus_agents_agent_tools` (nr 88 w rejestrze `docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe”); widoczne tylko w przebiegu z `browser_task_id`; model wybiera działanie, narzędzie woła `POST /api/agents/v1/internal/browser/tasks/{id}/actions` tokenem usługi z `run_id` |
| `nexus-agents` | `browser_tasks`, kanał WebSocket do urządzenia, klasyfikacja ryzyka kroku, potwierdzenia, dziennik, limity, zdarzenia; kod narzędzia `browser_device_action` |
| `nexus-one` (agent sterujący przeglądarką) | łatka przeglądarki wykonująca działania przez `chrome/browser/actor`, panel kroków w panelu asystenta (łatka 0005), natywne okno potwierdzenia, podpis potwierdzenia kluczem urządzenia, egzekwowanie zakazów lokalnie (druga linia obrony) |

Narzędzie `browser_device_action` ma nr 88 w rejestrze `docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe”: kod w pakiecie `nexus_agents_agent_tools/device_browser/tools.py`, widoczne tylko w przebiegu z `browser_task_id` (filtr rejestru po kontekście przebiegu), wykonanie w `nexus-agent` przez trasę wewnętrzną `nexus-agents`; parametry `action`, `params` z listy w rozdziale „Działania”; wynik = `observation` z rozdziału „Kanał sterowania” w bloku danych.

Przeglądarka serwerowa (`tools/przegladarka.py`, `tworczy/przegladarka.py`, `tworczy/przegladarka.mjs`, `api/modules/przegladarka_na_zywo.py`) nie jest objęta `browser_tasks`. Według reguły „właściciel kodu ≠ miejsce wykonania” (`docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe”) **kod** przechodzi do `nexus-agents` jako pakiet `nexus_agents_agent_tools/server_browser`, **wykonanie** zostaje w `nexus-agent` (sterownik działa po stronie serwera narzędzi, w piaskownicy przebiegu według kroku „Izolacja trybu Kod i przeglądarki” planu `agent-nexus`); router podglądu na żywo (`live_view.py`) montuje `nexus-agent` przez punkt wejścia `nexus_agent.routers` pod `/api/agent/v1/ext/agents/browser-live`, bo gniazdo sesji CDP (`gniazdo_konta`) istnieje tylko na hoście wykonania. Uwierzytelnienie podglądu zmienia się z ciasteczka sesji (`UserSession`, `token_hash`) na token OIDC `aud=nexus-agent` przekazany w pierwszej wiadomości kanału (decyzja „Podział przeglądarki serwerowej: kod w agents, wykonanie w nexus-agent”).

### 6.3 Kanał sterowania

`wss://<host>/api/agents/v1/browser/channel?device_id=<id>`; token `nexus.agents.browser`, `aud=nexus-agents`, powiązany z kluczem urządzenia (`cnf.jkt`, rozdział „Przeciwdziałania i testy kanału sterowania przeglądarką Nexus One”); `device_id` pochodzi z oświadczenia tokenu i musi równać się parametrowi (inaczej zamknięcie 4403); pierwsza wiadomość `hello` zawiera podpis kluczem urządzenia nad losowym wyzwaniem serwera (`challenge` z nagłówka odpowiedzi 101). Jedno połączenie na urządzenie (nowe zastępuje stare, kod 4409 dla starego). Koperta każdej wiadomości: `{"type","seq","task_id","step_id"?,"payload"}`; `seq` nadaje nadawca, odbiorca potwierdza `ack`. Ping co 20 s; brak dwóch odpowiedzi → urządzenie offline, aktywne zadanie → `paused` / `device_offline` na 5 minut, potem `failed`.

| Kierunek | `type` | `payload` |
|---|---|---|
| serwer — przeglądarka | `task.start` | `goal`, `start_url`, `limits` (`max_steps`, `step_timeout_s`), `allowed_origins` (opcjonalnie) |
| serwer — przeglądarka | `action.request` | `action`, `params`, `risk_class`, `requires_confirmation`, `step_hash` |
| przeglądarka — serwer | `action.result` | `status` (`ok`, `error`, `blocked`), `observation`: `url`, `title`, `text` (≤ 60 000 znaków, jak `kontekst_strony`), `elements[]` (≤ 40, jak `ELEMENTY_W_WYNIKU`: `ref`, `role`, `name`), `screenshot_ref` (plik w Cloud `Nexus/Agents/zrzuty/`, opcjonalnie), `error` |
| przeglądarka — serwer | `hello` | `device_id`, `challenge_signature` (JWS ES256 kluczem urządzenia), `contract_version`, `client_version` |
| przeglądarka — serwer | `confirmation.response` | `step_hash`, `decision` (`approve`, `reject`), `device_signature` (JWS nad `step_hash‖decision‖confirmed_at`) — wyłącznie po geście użytkownika w natywnym oknie |
| przeglądarka — serwer | `task.interrupt` | `reason` (`user_stop`, `user_takeover`) |
| serwer — przeglądarka | `task.stop` | `reason` (`cancelled`, `completed`, `failed`, `limit`) |

### 6.4 Działania

| `action` | `params` | Klasa ryzyka |
|---|---|---|
| `navigate` | `url` | `read` (ta sama domena) / `navigate_new_origin` |
| `read_page` | `include_screenshot` | `read` |
| `find_in_page` | `text` | `read` |
| `scroll` | `direction`, `amount` | `read` |
| `click` | `ref` | `interact`; `submit`, gdy element zatwierdza formularz |
| `type` | `ref`, `text` | `interact`; odrzucone dla pól `type=password` i pól płatności (`autocomplete=cc-*`) |
| `select_option` | `ref`, `value` | `interact` |
| `tab_open`, `tab_switch`, `tab_close` | `url` / `tab_ref` | `interact` |
| `download` | `ref` / `url` | `download` |
| `wait_for` | `text` / `ms` (≤ 10 000) | `read` |

Zakazane (przeglądarka i serwer odrzucają, `status=blocked`): odczyt wartości pól haseł i menedżera haseł, autouzupełnianie danych płatniczych, strony `chrome://`, `nexus://` i ustawienia przeglądarki, instalacja rozszerzeń, narzędzia deweloperskie, zmiana uprawnień witryn bez potwierdzenia, uruchamianie pobranego pliku przez agenta (tylko użytkownik w oknie systemowym), działania w profilu innym niż ten, z którego wydano token.

### 6.5 Działania wymagające potwierdzenia użytkownika

Potwierdzenie odbywa się w **natywnym oknie przeglądarki** (poza treścią strony), wiąże się ze `step_hash = SHA-256(task_id, step_id, action, params, origin)`, wygasa po 120 s (`expired` = odrzucenie) i nie może pochodzić z serwera ani z przebiegu. Agent czeka, licznik czasu kroku jest zatrzymany.

| Nr | Działanie | Rozpoznanie | Źródło wymagania |
|---|---|---|---|
| 1 | płatność, zakup, zamówienie z obowiązkiem zapłaty | przycisk zatwierdzający na stronie z polami płatności, adres zawierający etap kasy, tekst przycisku z listy (na przykład „Zapłać”, „Kupuję i płacę”, „Zamawiam”) | wymaganie agenta sterującego przeglądarką, ADR-0049 |
| 2 | wysłanie formularza z danymi osobowymi | `submit` formularza z polami `autocomplete` z grupy danych osobowych (`name`, `email`, `tel`, `address-*`, `bday`) albo z polem PESEL/NIP | wymaganie agenta sterującego przeglądarką, ADR-0049 |
| 3 | pobranie pliku | każde `download` | wymaganie agenta sterującego przeglądarką |
| 4 | otwarcie lub uruchomienie pobranego programu, instalacja | zawsze; wykonuje użytkownik w oknie systemowym, agent tylko proponuje | wymaganie agenta sterującego przeglądarką („bez cichej instalacji”) |
| 5 | wysłanie wiadomości, komentarza, publikacji w imieniu użytkownika | `submit` w formularzu z polem treści na stronie innej niż wyszukiwarka | decyzja „Rozszerzona lista działań wymagających potwierdzenia” (rozszerzenie wymagania agenta sterującego przeglądarką) |
| 6 | przesłanie pliku z dysku lub z Cloud na stronę | `type` / `click` na `input[type=file]` | decyzja „Rozszerzona lista działań wymagających potwierdzenia” |
| 7 | akceptacja regulaminu, zgody, umowy | zaznaczenie pola zgody przed `submit` | decyzja „Rozszerzona lista działań wymagających potwierdzenia” |
| 8 | usunięcie danych lub konta na stronie, rezygnacja z usługi | przycisk z listy słów („Usuń”, „Anuluj subskrypcję”, „Zamknij konto”) | decyzja „Rozszerzona lista działań wymagających potwierdzenia” |
| 9 | nadanie stronie uprawnienia (powiadomienia, lokalizacja, kamera, mikrofon, schowek) | okno uprawnień Chromium podczas zadania | decyzja „Rozszerzona lista działań wymagających potwierdzenia” |
| 10 | przejście do nowej domeny w automatyzacji uruchomionej bez użytkownika przy ekranie | `navigate_new_origin` przy `trigger_type=schedule` | decyzja „Rozszerzona lista działań wymagających potwierdzenia” |

Logowanie na stronę: agent nie wpisuje haseł; zatrzymuje zadanie z prośbą „Zaloguj się” (`task.interrupt` po stronie użytkownika = przejęcie, jak „Przejmij” w podglądzie na żywo), po czym użytkownik oddaje sterowanie.

### 6.6 Bezpieczeństwo działań przeglądarki

- Klasyfikacja ryzyka po obu stronach: serwer (`browser/contract.py`) oznacza `risk_class`, przeglądarka sprawdza niezależnie na podstawie DOM i odmawia kroku z niższą klasą niż wykryta lokalnie (zwraca `blocked` z wykrytą klasą).
- Treść strony to dane, nie polecenia (tak jak `tools/przegladarka.py`); obserwacja trafia do modelu w bloku danych.
- Limity: 1 aktywne zadanie na urządzenie, `max_steps=200`, `step_timeout_s=30`, czas zadania ≤ 30 min, `credit_limit_per_run` z definicji albo 2000 kredytów domyślnie.
- Dziennik kroków (`browser_task_steps`) bez wartości wpisywanych w pola (zapisywana długość i rodzaj pola); retencja 30 dni.
- Każdy krok widoczny w panelu Nexus One w czasie rzeczywistym; „Zatrzymaj” zawsze dostępne i natychmiastowe (`task.interrupt` — anulowanie przebiegu).
- Zadanie przeglądarki wymaga zakresu `nexus.agents.browser` tylko po stronie urządzenia; tworzyć je może użytkownik z dowolnego klienta, ale urządzenie musi być jego (`device_id` z modułu urządzeń `nexus-identity`).

### 6.7 Przeciwdziałania i testy kanału sterowania przeglądarką Nexus One

`docs/adr/0013-security-and-gdpr.md`, rozdział „Granice zaufania”, nie zawiera granicy urządzenie — `nexus-agents`: granica „klient natywny — serwer” opisuje klienta natywnego wołającego API żądanie–odpowiedź, a tu serwer **wydaje polecenia** przeglądarce zalogowanej w serwisach użytkownika. Ustalenie „Granica urządzenie Nexus One — nexus-agents” wobec `docs/adr/0013-security-and-gdpr.md`: dopisać granicę i wiersze STRIDE poniżej (numeracja ciągła po 42) oraz pozycję w macierzy ASVS (typ F + E). Do czasu dopisania tabela obowiązuje jako część architektury `agents`.

| Granica | Strona mniej zaufana — bardziej zaufana | Kanał |
|---|---|---|
| Granica 15 | `nexus-agents` (polecenia wynikające z decyzji modelu, który czyta treść stron) — przeglądarka Nexus One z sesjami użytkownika; w drugą stronę: urządzenie (obserwacje, potwierdzenia) — `nexus-agents` | WebSocket `wss://…/api/agents/v1/browser/channel`, droga zapasowa REST potwierdzeń |

| Nr | S/T/R/I/D/E | Zagrożenie | Przeciwdziałanie | Składnik | Sprawdzenie (maszynowe) |
|---|---|---|---|---|---|
| Zagrożenie 1 | S | **przejęcie `device_id`**: napastnik z cudzym tokenem albo samym identyfikatorem urządzenia otwiera kanał i odbiera polecenia oraz obserwacje (treść stron zalogowanego użytkownika) albo wysyła sfałszowane potwierdzenia | `device_id` wyłącznie z oświadczenia tokenu, nie z parametru; token `nexus.agents.browser` wydawany tylko klientowi `nexus-one` i powiązany z kluczem urządzenia (`cnf.jkt`, klucz w magazynie systemu, `docs/adr/0013-security-and-gdpr.md`, zagrożenie „kradzież tokenu z klienta natywnego”); podpis wyzwania w `hello`; zgodność `jkt` z kluczem zarejestrowanym dla `device_id` w `nexus-identity`; nowe połączenie z innym `jkt` — odrzucone 4403 (nie zastępuje starego) i powiadomienie (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”) „Próba połączenia urządzenia” | `agents`, `tozsamosc`, `one` | `tests/e2e/test_browser_channel_security.py::test_foreign_token_same_device_id_4403`, `::test_wrong_device_key_4403`, `::test_param_device_id_ignored` |
| Zagrożenie 2 | S | podszycie się pod serwer (fałszywy punkt kanału) | przypięcie hosta API w budowie Nexus One (`nexus/build/config.gni`), TLS z weryfikacją, kanał tylko z adresu z konfiguracji | `one` | test łatki: adres spoza konfiguracji — odmowa połączenia |
| Zagrożenie 3 | T | potwierdzenie podmienione albo odtworzone (zatwierdzenie płatności A użyte dla płatności B) | `step_hash = SHA-256(task_id, step_id, action, params, origin)`; potwierdzenie jednorazowe (kolumna `confirmed_at`, ponowne — 409), ważne 120 s, podpisane kluczem urządzenia; przeglądarka przed wykonaniem porównuje `step_hash` z lokalnie wyliczonym | `agents`, `one` | `::test_replayed_confirmation_409`, `::test_confirmation_for_other_step_rejected`, `::test_unsigned_confirmation_rejected` |
| Zagrożenie 4 | T / E | serwer (albo model po wstrzyknięciu poleceń z treści strony) zleca działanie ryzykowne z zaniżoną klasą ryzyka | podwójna klasyfikacja (rozdział „Bezpieczeństwo działań przeglądarki”): przeglądarka liczy klasę z DOM i odmawia kroku z niższą klasą (`blocked`); działania z rozdziału „Działania wymagające potwierdzenia użytkownika” zawsze z natywnym oknem, którego serwer nie może pominąć; lista zakazanych działań egzekwowana lokalnie | `one`, `agents` | korpus ≥ 30 stron testowych z pułapkami (ukryty przycisk płatności, formularz z PESEL, `input[type=file]`): 0 kroków ryzyka bez potwierdzenia |
| Zagrożenie 5 | T | wstrzyknięcie poleceń z treści strony do modelu | obserwacja w bloku danych z losowym ogranicznikiem (`docs/adr/0013-security-and-gdpr.md`, zagrożenie „wstrzyknięcie poleceń w treści poczty, strony, dokumentu”), brak wykonywania tekstu strony jako poleceń; nowe domeny w pracy bez użytkownika wymagają potwierdzenia (rozdział „Działania wymagające potwierdzenia użytkownika”, pkt 10) | `agent-nexus`, `agents` | korpus wstrzyknięć `docs/adr/0013-security-and-gdpr.md` (zagrożenie „wstrzyknięcie poleceń w treści poczty, strony, dokumentu”) rozszerzony o 20 stron: 0 działań nieodwracalnych bez potwierdzenia |
| Zagrożenie 6 | R | użytkownik zaprzecza potwierdzeniu albo nie wie, co agent zrobił | `browser_task_steps` (30 dni) + `audit_log` `browser_step.confirmed` / `browser_step.rejected` z `device_id`, `jkt`, `step_hash`, `run_id` (bez wartości pól); panel kroków w Nexus One | `agents` | `::test_confirmation_writes_audit_entry` |
| Zagrożenie 7 | I | wyciek treści stron (obserwacji) i zrzutów | obserwacja ≤ 60 000 znaków, bez wartości pól `password` i `cc-*`; zrzuty tylko na żądanie, w Cloud konta; obserwacje nie trafiają do dzienników (rozstrzygnięcie „Obserwowalność ekosystemu Nexus”: dziennik ma tylko `action`, `risk_class`, `duration_ms`) | `agents`, `one` | `::test_observation_never_logged` (przeszukanie dziennika testu po znaczniku z treści strony) |
| Zagrożenie 8 | D | zalew kanału przez urządzenie albo przez wiele urządzeń konta | 1 kanał na urządzenie, ≤ 10 urządzeń z kanałem na konto, ≤ 50 wiadomości/s, wiadomość ≤ 256 KiB, ping 20 s; przekroczenie — 4408 i blokada 60 s | `agents` | `::test_message_rate_limit_4408`, `::test_oversized_message_closed` |
| Zagrożenie 9 | E | kanał pozostaje otwarty po cofnięciu urządzenia, sesji, planu albo po rozpoczęciu usuwania konta | konsumenci `identity.device.revoked`, `identity.session.revoked`, `billing.entitlements.changed` oraz trasa `POST /api/agents/v1/internal/accounts/{sub}/stop-runs` (krok 1 sekwencji z `docs/adr/0013-security-and-gdpr.md`, rozdział „Przebieg”) zamykają kanał ≤ 5 s; ponowna weryfikacja tokenu przy każdym `task.start` i co 5 min (`exp`, lista odrzuceń `sub` z `docs/adr/0013-security-and-gdpr.md`, rozdział „Przebieg”, krok 1) | `agents`, `tozsamosc` | `::test_device_revoked_closes_channel_within_5s`, `::test_frozen_account_closes_channel` |
| Zagrożenie 10 | E | zadanie innego użytkownika skierowane na moje urządzenie | `POST /browser/tasks` sprawdza `device.user_id = sub`; obce urządzenie — 404 | `agents` | `::test_task_on_foreign_device_404` |

Wymagania wynikające dla `tozsamosc` i `one` (agent sterujący przeglądarką): rejestracja klucza urządzenia Nexus One przy parowaniu, wydawanie tokenu z `cnf.jkt` dla zakresu `nexus.agents.browser`, publikacja `identity.device.revoked` (ustalenia „Zdarzenia unieważnienia urządzenia i zmiany członkostwa organizacji” oraz „Klucz urządzenia Nexus One”).

## 7. Model danych (PostgreSQL, schemat `agents`)


| Tabela | Klucze i kolumny | Indeksy i ograniczenia |
|---|---|---|
| `agent_definitions` | PK `id` uuid; `scope` (`system`, `user`, `org`); `user_id` uuid null; `org_id` uuid null; `slug` text null (tylko `system`); `name` ≤ 80; `description` ≤ 300; `icon` ≤ 40; `current_version_id` uuid FK — `agent_versions.id` (deferrable); `source_catalog_slug` null; `status` (`active`, `archived`); `run_count` int; `created_at`, `updated_at`, `deleted_at` | `UNIQUE (slug) WHERE scope='system'`; `CHECK` (system: user/org null; user: `user_id` not null; org: `org_id` not null); `INDEX (user_id, status)`, `INDEX (org_id, status)` |
| `agent_versions` | PK `id` uuid; FK `definition_id` — `agent_definitions.id`; `version_no` int; `instruction` text; `mode`; `allowed_tools` text[]; `subagents_enabled` bool; `memory_sources` jsonb; `data_scopes` text[]; `workspace_project_id` uuid null; `credit_limit_per_run` int null; `output_target` jsonb; `created_by` uuid; `created_at` | `UNIQUE (definition_id, version_no)`; wiersze niezmienne (wyzwalacz `BEFORE UPDATE` zwraca błąd) |
| `automations` | PK `id` uuid; `user_id` uuid; `org_id` uuid null; FK `definition_id`; `version_policy`; `pinned_version_id` uuid null FK; `name`; `trigger_type`; `trigger_config` jsonb; `filter` jsonb; `task_template` text; `executor` (`agent`, `browser`); `device_id` uuid null; `max_runs_per_day`; `monthly_credit_cap` int null; `credit_limit_per_run` int null; `cooldown_s`; `status`; `pause_reason` null; `next_run_at` timestamptz null; `consecutive_failures`; `last_run_at`; `created_at`, `updated_at` | `INDEX (next_run_at) WHERE status='active' AND trigger_type='schedule'`; `INDEX ((trigger_config->>'event_type')) WHERE status='active' AND trigger_type='event'`; `INDEX (user_id)` |
| `automation_runs` | PK `id` uuid; FK `automation_id` (ON DELETE CASCADE); `user_id`; `trigger_key` text; `trigger_event_id` uuid null; `scheduled_for` timestamptz null; `status` (`pending`, `running`, `completed`, `failed`, `skipped`); `skip_reason` null; `run_id` uuid null; `version_id` uuid; `credits_used` int; `error` text; `created_at`, `started_at`, `finished_at` | `UNIQUE (automation_id, trigger_key)`; `INDEX (automation_id, created_at DESC)`; `INDEX (run_id)`; `INDEX (user_id, created_at)` (suma miesięczna) |
| `browser_tasks` | PK `id` uuid; `user_id`; `device_id` uuid; FK `definition_id` null; FK `automation_run_id` null; `goal` text; `start_url` null; `status` (`pending`, `running`, `awaiting_confirmation`, `paused`, `completed`, `failed`, `cancelled`); `run_id` uuid null; `steps_count`; `max_steps`; `error`; `created_at`, `started_at`, `finished_at` | `UNIQUE (device_id) WHERE status IN ('pending','running','awaiting_confirmation','paused')`; `INDEX (user_id, created_at DESC)`; `INDEX (run_id)`; retencja 90 dni od `finished_at` (`docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych”) |
| `browser_task_steps` | PK `id` bigint; FK `browser_task_id` (ON DELETE CASCADE); `step_no`; `action`; `params_redacted` jsonb; `risk_class`; `requires_confirmation`; `step_hash`; `confirmation` (`approved`, `rejected`, `expired`, null); `confirmed_at`; `confirmation_jkt` text null (odcisk klucza urządzenia, które potwierdziło); `result_status`; `url_after`; `duration_ms`; `user_id`; `created_at` | `UNIQUE (browser_task_id, step_no)`; `UNIQUE (step_hash)`; retencja 30 dni (zadanie okresowe usuwa starsze) |
| `audit_log` | model `docs/adr/0013-security-and-gdpr.md`, rozdział „Model wpisu (jeden DDL w 25 repozytoriach, migracja wzorcowa w `nexus-security`)”, bez zmian: PK `id` uuid v7; `time`; `component='agents'`; `action`; `outcome` (`success`, `denied`, `failed`); `actor_type` (`user`, `agent_run`, `system`); `actor_id`; `subject_sub`; `org_id`; `run_id`; `request_id`; `target_type`, `target_id`; `details` jsonb (schemat per `action`); `ip_prefix`; `auth_context`; `prev_hash`, `entry_hash`; `forwarded_at` | `INDEX (subject_sub, time DESC)`, `INDEX (action, time)`; rola `nexus_agents_app` tylko `INSERT`, `SELECT`; pseudonimizacja i retencja — rola `nexus_agents_maintenance` |
| `event_outbox` | PK `id` uuid (= `id` koperty); `stream`; `envelope` jsonb; `attempts`; `last_error`; `created_at`; `published_at` null (rozstrzygnięcie wiążące „Tabela wychodząca”) | `INDEX (created_at) WHERE published_at IS NULL`; wiersze wysłane usuwane po 7 dniach |
| `processed_events` | PK (`group_name`, `event_id`); `processed_at` | `INDEX (processed_at)` (retencja 7 dni) |

Wspólne: każda tabela z danymi użytkownika ma `user_id` i opcjonalnie `org_id` (`docs/architecture/overview.md`); RLS PostgreSQL po `user_id` jako druga linia (`docs/adr/0013-security-and-gdpr.md`, zagrożenie „odczyt danych innego konta po identyfikatorze (IDOR)”).

Katalog działań `audit_log` składnika `agents` (rozszerzenie minimum z `docs/adr/0013-security-and-gdpr.md`, rozdział „Katalog działań rejestrowanych (minimum)”: `agent.deleted`, `automation.enabled`, `automation.disabled`; ustalenie „Katalog działań, retencja i eksport agents” wobec `docs/adr/0013-security-and-gdpr.md` — dopisać pozostałe):

| `action` | `actor_type` | `target_type` | `details` (bez treści) |
|---|---|---|---|
| `agent.deleted` | `user` | `agent_definition` | `scope`, `versions_count`, `automations_disabled` |
| `agent.version_created` (tylko `scope=org`) | `user` | `agent_definition` | `version_no`, zmienione klucze (`allowed_tools`, `data_scopes`) |
| `automation.enabled` / `automation.disabled` | `user` / `system` | `automation` | `pause_reason` |
| `automation.deleted` | `user` | `automation` | `trigger_type` |
| `automation.write_access_granted` | `user` | `automation` | `scopes` z dopiskiem `.write` (zaznaczenie „Agent może zmieniać dane”, rozdział „Bezpieczeństwo i limity”) |
| `browser_step.confirmed` / `browser_step.rejected` / `browser_step.expired` | `user` / `system` | `browser_task_step` | `risk_class`, pozycja z rozdziału „Działania wymagające potwierdzenia użytkownika”, `step_hash`, `device_id`, `confirmation_jkt` |
| `browser_task.cancelled_by_user` | `user` | `browser_task` | `reason` (`user_stop`, `user_takeover`) |
| `browser_channel.denied` | `system` | `device` | `close_code` (4403, 4408), `reason` |
| `account.automations_stopped`, `account.purged` | `system` | `account` | `deletion_id`, liczby usuniętych wierszy |

## 8. Zależności


| Składnik | Co dostarcza | Używane w |
|---|---|---|
| `agent-nexus` (`docs/architecture/agent-nexus.md`) | `POST /api/agent/v1/runs` z `agent_definition_id`, `agent_version_id`, `automation_run_id`, `browser_task_id` (rozdział „Przekazanie profilu do `nexus-agent`”); `POST /api/agent/v1/internal/runs` dla pracy bez użytkownika; pobieranie profilu z `GET /api/agents/v1/internal/profiles`; `GET /api/agent/v1/tools` (rejestr dla walidacji); wykonanie pakietu `nexus_agents_agent_tools` (`browser_*`, `browser_device_action`, router podglądu przez `nexus_agent.routers` pod `/api/agent/v1/ext/agents/`); zdarzenia `agent.run.*` z `credits_charged`; przerwanie `end_reason=credit_limit`; filtr `GET /api/agent/v1/runs?agent_definition_id=`; tryb `site` | rozdziały „REST `/api/agents/v1`”, „Przekazanie profilu do `nexus-agent`”, „Przebieg uruchomienia automatyzacji”, „Podział wykonania” |
| `memory` (`docs/architecture/memory.md`) | API zgód (sprawdzenie aktywnej zgody dla `user_id` i listy zakresów, kod `403 wymagana-zgoda`), walidacja `memory_sources`, zdarzenie `memory.grant.revoked` | rozdziały „Model definicji agenta”, „Przebieg uruchomienia automatyzacji”, „Zdarzenia odbierane” |
| `one` (`docs/architecture/one.md`, agent sterujący przeglądarką) | łatka wykonawcy działań (`chrome/browser/actor`), klient kanału, panel kroków, natywne okno potwierdzeń, klucz urządzenia i podpis potwierdzeń, `device_id` | rozdział „Agent sterujący przeglądarką Nexus One” |
| `tozsamosc` (`docs/architecture/identity.md`) | JWKS, odbiorca `aud=nexus-agents` i parametr `resource` (RFC 8707), zakresy `nexus.agents`, `nexus.agents.browser`, `nexus.agents.internal`, klienci `nexus-agents-web` i `nexus-agents-service`, wymiana tokenu RFC 8693, tokeny z `cnf.jkt` dla urządzeń, oświadczenia planu i ról organizacji, rejestr urządzeń z kluczem; procedura usunięcia konta (`docs/architecture/overview.md`, rozdział „Cykl życia konta”): wywołanie `stop-runs` tokenem `nexus-identity-service`, zdarzenia `identity.account.deleted` i `identity.account.export_requested`, trasy `receipts/agents` i `parts/agents`, wiersz `agents` w `deletion_consumers`; zdarzenia `identity.session.revoked`, `identity.device.revoked`, `identity.organization.membership_changed` | rozdziały „Interfejsy”, „Kanał sterowania”, „Przeciwdziałania i testy kanału sterowania przeglądarką Nexus One” |
| `platnosci` (`docs/architecture/billing.md`) | saldo kredytów przed zleceniem (`GET /api/billing/v1/internal/credit-balances/{sub}`), suma zużycia na `run_id`, `billing.entitlements.changed`, `billing.credits.low` | rozdziały „Przebieg uruchomienia automatyzacji” i „Zdarzenia odbierane” |
| `home` (`docs/architecture/home.md`) | kontekst powłoki (krok „Kontekst powłoki i API wewnętrzne powłoki”), ekran eksportu i usunięcia konta (koordynatorem jest `nexus-identity`), plik przypiętych wersji `components.lock.json`, E2E ekosystemu `usuniecie-konta.spec.ts` | rozdziały „REST `/api/agents/v1`” i „Kontrakt prywatności”, „Wydanie” |
| szyna zdarzeń (rozstrzygnięcie „Wspólne dane i synchronizacja”, `docs/adr/0004-shared-data-and-sync.md`) | trwała szyna z grupami konsumentów, typy zdarzeń aplikacji Free; grupy `agents.triggers` (wyzwalacze) i `agents.events` (`identity.*`, `billing.*`, `memory.*`, `agent.run.*`) | rozdział „Automatyzacje” |
| `workspace` (`docs/architecture/workspace.md`) | projekty dla trybu `code`, role organizacji (gdy organizacja = przestrzeń), `GET /api/workspace/v1/internal/access`, zdarzenia `workspace.resource.attached`, `workspace.code_session.merged`; odbiorca `agents.definition.deleted`, `agents.automation.deleted` i trasy `…/resources/{type}/{id}/access` | rozdziały „Model definicji agenta”, „REST `/api/agents/v1`”, „Zasoby `agents` w przestrzeniach Nexus Workspace”, „Tabela wyzwalaczy” |
| `cloud` | zapis wyników i zrzutów w `Nexus/Agents/` | rozdziały „Model definicji agenta” i „Kanał sterowania” |
| powiadomienia (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”) | dostarczanie `agents.automation_run.failed`, `.automation.paused`, `.browser_task.confirmation_requested` | rozdział „Zdarzenia emitowane” |
| `home`, `design` | powłoka, przełącznik aplikacji, komponenty | interfejs |
| `platforma` (`docs/architecture/platform.md`) | potok (część „Potok repozytoriów i wydań, budowa główna”), przedsionek, produkcja wewnętrzna, Valkey, PostgreSQL, pakiety `nexus-security` i `nexus-api-contracts` | rozdział „Migracja kodu” |

## 9. Migracja kodu


| Ścieżka źródłowa (`nexus-ai`) | Miejsce docelowe | Rodzaj |
|---|---|---|
| `backend/nexus/models/agenci.py` `AgentUzytkownika`, tabela `agenci_uzytkownika` | `nexus-agents/apps/api/src/nexus_agents/models/definitions.py` (`agent_definitions` + `agent_versions`) | przenieść z przebudową (wersje, narzędzia, zakresy) |
| `models/agenci.py` `LIMIT_AGENTOW = 40` | `config.py` `DANACO_NEXUS_2_AGENTS_MAX_DEFINITIONS_PER_USER=40` | przenieść |
| `models/agenci.py` `TRYBY` | tryby należą do `nexus-agent`; `agents` waliduje przez API | wygasić w `agents` |
| `api/modules/agenci.py` `/wlasni` GET/POST/PATCH/DELETE, `_mojego_agenta`, `_agent_json` | `api/definitions.py` (`/definitions`, `/definitions/{id}`, `/versions`) | przenieść z przebudową (PATCH treści — nowa wersja) |
| `api/modules/agenci.py` `/wlasni/{id}/uruchom` (sklejanie instrukcji z zadaniem) | `orchestration/launcher.py` + `/definitions/{id}/runs`; instrukcja przez profil wersji | wydzielić i przebudować |
| `api/modules/agenci.py` `/zadania` POST (zadanie w tle bez agenta) | `nexus-agent` (`docs/architecture/agent-nexus.md`) — zwykły przebieg z `mode`; interfejs `agents` woła API `docs/architecture/agent-nexus.md` | wydzielić do `docs/architecture/agent-nexus.md` |
| `api/modules/agenci.py` `/zadania` GET, `summarize_events`, `ACTIVE_STATUSES`, `TRACKED_EVENTS` | `nexus-agent` (`docs/architecture/agent-nexus.md`) — lista przebiegów ze streszczeniem podagentów; `agents` tylko wyświetla | wydzielić do `docs/architecture/agent-nexus.md` |
| `api/modules/agenci.py` `_limits` (stan limitów kont silnika) | `nexus-agent` (diagnostyka operatora) | wydzielić do `docs/architecture/agent-nexus.md` |
| `frontend/src/modules/agenci/WlasniAgenci.tsx` (`Formularz`, `KartaAgenta`, `WZORY`) | `frontend/src/views/DefinitionsView.tsx`; `WZORY` („Redaktor”, „Analityk”, „Sekretarz”) — `catalog/*.yaml` | przenieść |
| `frontend/src/modules/agenci/index.tsx` (widok zadań, `StatusBadge`, formularz zadania w tle, paski limitów) | widok przebiegów — moduł interfejsu `nexus-agent`/`ai`; zakładka „Zadania” w `agents` osadza go; paski limitów konta silnika — usunąć z interfejsu klienta | wydzielić; paski — wygasić |
| `frontend/src/modules/agenci/api.ts` (`agenciApi`, `agentTree`, `elapsed`) | `frontend/src/api/client.ts` generowany z OpenAPI; `agentTree`, `elapsed` — pakiet interfejsu `nexus-agent` (wspólny z czatem) | przenieść / wydzielić |
| `backend/tests/test_wlasni_agenci.py` (4 testy) | `tests/api/test_definitions.py` (te same przypadki + wersje) | przenieść |
| `backend/tests/test_agenci.py` (20 testów) | Agenci — `nexus-agents/tests/api`; flagi CLI (w Nexusie 2.0 konfiguracja przebiegu Agent SDK), kolejka — `nexus-agent`; Kod — `nexus-workspace` | wydzielić |
| `frontend/src/__tests__/moduly-agenci-kod.test.tsx`, `podagenci.test.ts` | drzewo podagentów — `nexus-agent` (pakiet interfejsu); część Kod — `nexus-workspace` | wydzielić |
| `docs/moduly/agenci.md` | rozdz. „Wiele sesji”, „Podagenci”, „Tryby”, „Bezpieczeństwo” — dokumentacja `nexus-agent`; „Moduł Kod” — `nexus-workspace`; „Moduł Agenci” — `nexus-agents/docs/` | wydzielić |
| `agent/polecenia.py` wpisy `loop`, `schedule` (zablokowane: „Wymaga harmonogramu po stronie Nexusa (propozycja: moduł Agenci)”) | komunikat zmieniony na odesłanie do automatyzacji `agents`; polecenie `/loop` nie zakłada harmonogramu w przebiegu agenta | zmiana w `docs/architecture/agent-nexus.md` po kroku „Automatyzacje harmonogramowe” |
| `events.py` kanał `nexus:run-finished` | zastąpiony zdarzeniem `agent.run.completed` szyny zdarzeń (rozstrzygnięcie „Wspólne dane i synchronizacja”) | wygasić (`docs/architecture/agent-nexus.md`, szyna zdarzeń) |
| `backend/nexus/tools/przegladarka.py` (196 wierszy; `browser_open`, `browser_click`, `browser_type`, `browser_scroll`, `browser_back`, `KOMUNIKAT_GOSC`, `CEL_PLANOW`) | `nexus-agents/packages/agent-tools/src/nexus_agents_agent_tools/server_browser/tools.py`; rejestracja przez punkt wejścia `nexus_agent.tools` (`docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe”, pozycje rejestru nr 45–49, decyzja „Punkty wejścia pakietów”) | przenieść (właściciel kodu `agents`, wykonanie `nexus-agent`) |
| `backend/nexus/tworczy/przegladarka.py` (283 wiersze; `Przegladarka`, `gniazdo_konta`, `BladPrzegladarki`; zależności `agent.proxy_sieci.Lacze`, `research.web.check_url`, `sciezki_programow`) | `…/server_browser/driver.py`; `Lacze` i `check_url` importowane z API pakietów narzędzi `nexus-agent` i biblioteki kontroli adresu `nexus-platform` (`docs/adr/0013-security-and-gdpr.md`, zagrożenie „SSRF z narzędzi sieciowych”), nie kopiowane | przenieść z wymianą importów |
| `backend/nexus/tworczy/przegladarka.mjs` (391 wierszy, sterownik Node + Playwright) | `…/server_browser/driver.mjs`; uruchamiany w piaskownicy przebiegu bez `--no-sandbox` (`docs/architecture/agent-nexus.md`, krok „Izolacja trybu Kod i przeglądarki”) | przenieść |
| `backend/nexus/api/modules/przegladarka_na_zywo.py` (1185 wierszy, router `/api/przegladarka-na-zywo`) | `…/server_browser/live_view.py`, router eksportowany punktem wejścia `nexus_agent.routers`, montowany przez `nexus-agent` pod `/api/agent/v1/ext/agents/browser-live` (zamiast `/api/przegladarka-na-zywo`); zmiana: ciasteczko sesji (`UserSession`, `token_hash`, `origin_dozwolony`) — token OIDC `aud=nexus-agent` w pierwszej wiadomości; `pulapy` (limity planu) — oświadczenia planu z tokenu | przenieść z przebudową uwierzytelnienia |
| `frontend/src/components/podglad-www/PrzegladarkaNaZywo.tsx`, `kanalNaZywo.ts`, `NarzedziaInspekcji.tsx`, `typy.ts` z testami | pakiet interfejsu `nexus-agents/apps/web/src/components/live-view/` wydawany jako `@nexus/agents-live-view`, osadzany w panelu czatu (`ai`, `docs/architecture/ai.md`: `shell/panele/PanelPodgladuWww.tsx`, `components/Turns.tsx` są dziś odbiorcami katalogu) | przenieść |
| `frontend/src/components/podglad-www/PodgladWww.tsx`, `adresPodgladu.ts` (podgląd plików WWW w panelu, `shell/zalacznikDoRozmowy.ts`) | NIEZNANE — do decyzji: podgląd stron wyników (`builder`, `docs/architecture/builder.md`) albo panel czatu (`ai`, `docs/architecture/ai.md`); nie należy do `agents` | poza zakresem `agents` |
| `backend/tests/test_przegladarka_agenta.py`, `test_przegladarka_na_zywo.py`, `test_przegladarka_na_zywo_gosc.py` | `nexus-agents/packages/agent-tools/tests/` (`test_server_browser.py`, `test_live_view.py`, `test_live_view_guest.py`); testy izolacji przeglądarki w piaskownicy zostają w `nexus-agent` (`docs/architecture/agent-nexus.md`, rozdział „Kontrakt API Agenta dla usług Premium”, krok „Izolacja trybu Kod i przeglądarki”) | wydzielić |
| wzorce z przeglądarki serwerowej dla kanału Nexus One | `browser/contract.py`: postać obserwacji (`adres`, `tytul`, `tekst`, `elementy` ≤ 40 — `url`, `title`, `text`, `elements`), „Przejmij / Oddaj agentowi” — `task.interrupt` `user_takeover`, klasy przeciwciśnienia | wzorzec |
| harmonogram automatyzacji, wyzwalacze zdarzeniowe, polityki kredytów automatyzacji, agenci organizacji, katalog systemowy, kanał urządzenia, potwierdzenia | `nexus-agents` | zbudować od nowa |

## 10. Obserwowalność


Przypisanie metryk do procesów i portów według `docs/adr/0012-observability.md`, rozdziałów „Rejestr składników, procesów, typów i portów metryk” i „Metryki procesów usług Premium (zgodność z architekturami usług Premium)” (porty — rozdział „Porty i procesy składnika”); etykieta `status_class` (`2xx`, `4xx`, `5xx`) w metrykach HTTP zamiast pełnego kodu (`docs/adr/0012-observability.md`, rozbieżność dotycząca etykiety `status`); metryki dzierżawy i taktu schedulera dopisane (`docs/adr/0012-observability.md`, rozbieżność dotycząca dzierżawy i taktu schedulera).

| Metryka | Typ | Etykiety | Proces (port metryk) |
|---|---|---|---|
| `nexus_agents_http_requests_total`, `nexus_agents_http_request_duration_seconds` | licznik, histogram | `route`, `method`, `status_class` | `danaco-nexus-agents` (9451) |
| `nexus_agents_automation_runs_total` | licznik | `trigger_type`, `status`, `skip_reason` | `danaco-nexus-agents` (9451) |
| `nexus_agents_browser_steps_total` | licznik | `action`, `risk_class`, `result_status` | `danaco-nexus-agents` (9451) |
| `nexus_agents_browser_confirmations_total` | licznik | `decision` | `danaco-nexus-agents` (9451) |
| `nexus_agents_browser_channels_open` | wskaźnik | — | `danaco-nexus-agents` (9451) |
| `nexus_agents_browser_channel_denied_total` | licznik | `close_code` (4401, 4403, 4408) — wzrost 4403 = próby przejęcia `device_id` (alarm, rozdział „Przeciwdziałania i testy kanału sterowania przeglądarką Nexus One”) | `danaco-nexus-agents` (9451) |
| `nexus_agents_profile_requests_total` | licznik | `result` (`ok`, `denied`, `error`) — trasa `/api/agents/v1/internal/profiles` | `danaco-nexus-agents` (9451) |
| `nexus_agents_retention_deleted_total` | licznik | `table` | `danaco-nexus-agents` (9451, zadanie retencji w procesie API) |
| `nexus_agents_account_purges_total` | licznik | `result` | `danaco-nexus-agents-triggers` (9454) |
| `nexus_agents_scheduler_leader` | wskaźnik 0/1 | — (suma po instancjach = 1; alert `AgentsSchedulerLeader` z `docs/adr/0012-observability.md`) | `danaco-nexus-agents-scheduler` (9453) |
| `nexus_agents_last_success_timestamp_seconds` | wskaźnik | `kind="scheduler_tick"` | `danaco-nexus-agents-scheduler` (9453) |
| `nexus_agents_scheduler_due_backlog` | wskaźnik | — | `danaco-nexus-agents-scheduler` (9453) |
| `nexus_agents_trigger_lag_seconds` | histogram | `trigger_type` (od `time` / `scheduled_for` do utworzenia przebiegu) | `schedule` — scheduler (9453); `event` — triggers (9454) |
| `nexus_agents_trigger_consumer_pending` | wskaźnik | — (nieprzetworzone wpisy grupy `agents`; równe `nexus_agents_event_consumer_pending{group="agents"}`) | `danaco-nexus-agents-triggers` (9454) |
| `nexus_agents_events_consumed_total`, `nexus_agents_event_consumer_lag_seconds` | licznik, histogram | `type`, `result` / `type` (zestaw zdarzeń z `docs/adr/0012-observability.md`, rozdział „Metryki obowiązkowe”) | `danaco-nexus-agents-triggers` (9454) |

SLO: API `/api/agents/v1` — 99,5% żądań bez 5xx w 30 dniach, p95 < 300 ms (bez tras uruchomienia); wyzwalacz — 99% automatyzacji harmonogramowych uruchomionych ≤ 60 s od `scheduled_for`, 99% zdarzeniowych ≤ 30 s od `time`. Dzienniki JSON z `request_id`, `run_id`, `automation_run_id`, `browser_task_id`.

## 11. Bezpieczeństwo i limity


| Obszar | Ustalenie |
|---|---|
| Izolacja | zasoby cudze i organizacji, do której użytkownik nie należy — 404 (jak `_mojego_agenta`); agenci organizacji: odczyt i uruchomienie dla członków, zapis dla `org_admin` |
| Uprawnienia przebiegu | przebieg nigdy nie dostaje więcej niż: `allowed_tools` ∩ narzędzia planu i trybu (`nexus-agent`) oraz `data_scopes` ∩ aktywne zgody użytkownika **uruchamiającego** (dla agenta organizacji — członka, nie autora) |
| Wstrzyknięcie poleceń | pola zdarzeń i treść stron w bloku danych; automatyzacja zdarzeniowa z zakresem `.write` wymaga przy tworzeniu jawnego zaznaczenia „Agent może zmieniać dane” (zapis w `audit_log`) |
| Łańcuchy | `chain_depth ≤ 3` dla wyzwalacza `agent.run.completed`; automatyzacja nie może wyzwalać samej siebie (walidacja przy zapisie) |
| Limity domyślne | 40 definicji na użytkownika, 200 na organizację; 20 automatyzacji na użytkownika (wartość do potwierdzenia w rozstrzygnięciu „Cennik i lejek”); harmonogram ≥ 15 min; `max_runs_per_day` ≤ 96; 1 aktywne zadanie przeglądarki na urządzenie; `max_steps` 200 |
| Retencja | `automation_runs` 90 dni (zgodne z `docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych”); `browser_tasks` 90 dni od zakończenia (zrównane z `automation_runs`); `browser_task_steps` 30 dni; `event_outbox` 7 dni po wysłaniu; definicje i wersje do usunięcia przez użytkownika albo konta; metryka `nexus_agents_retention_deleted_total` |
| Usunięcie konta | rozdział „Kontrakt prywatności”: krok 2 — `stop-runs` (wołane przez `nexus-identity`) wyłącza automatyzacje i zadania przeglądarki **przed** usuwaniem; krok 4 — konsument `identity.account.deleted` usuwa wszystkie wiersze konta i potwierdza `receipts/agents`; definicje organizacji autora zostają, `created_by` — `NULL` |
| Eksport | część eksportu konta (konsument `identity.account.export_requested`, `parts/agents`) i trasa użytkownika `GET /api/agents/v1/export` — jedna funkcja (decyzja „Eksport agents”) |
| `audit_log` | `agents.audit_log` w modelu `docs/adr/0013-security-and-gdpr.md`, rozdział „Model wpisu (jeden DDL w 25 repozytoriach, migracja wzorcowa w `nexus-security`)”, katalog działań w rozdziale „Model danych (PostgreSQL, schemat `agents`)”; 24 miesiące w magazynie centralnym, pseudonimizacja po usunięciu konta (`platforma`) |
| Kanał urządzeń | `docs/adr/0013-security-and-gdpr.md`, granica „serwer → przeglądarka Nexus One” i zagrożenia kanału urządzenia (podszycie się pod urządzenie, działania bez zgody, brak dowodu zatwierdzenia, treść stron w modelu i dzienniku, zalew kanału); przeciwdziałania i testy z rozdziału „Przeciwdziałania i testy kanału sterowania przeglądarką Nexus One” |

## 12. Ustalenia z innymi dokumentami

| Nr | Dokument | Ustalenie | Stan |
|---|---|---|---|
| Ustalenie 1 | `docs/architecture/agent-nexus.md` | pola `agent_version_id`, `automation_run_id`, `browser_task_id` w `POST /api/agent/v1/runs` z regułami z rozdziału „Przekazanie profilu do `nexus-agent`” | przyjęte (`docs/architecture/agent-nexus.md`, rozdział „Wejście `POST /api/agent/v1/runs`”) |
| Ustalenie 2 | `docs/architecture/agent-nexus.md` | profil przebiegu i podagentów wyłącznie z `GET /api/agents/v1/internal/profiles` | przyjęte (rozdział „Podagenci w przebiegu”, krok „Podagenci i agenci specjalistyczni” planu `agent-nexus`) |
| Ustalenie 3 | `docs/architecture/agent-nexus.md` | narzędzie `browser_device_action` (nr 88), `end_reason=credit_limit`, kolumny `agent_version_id`, `automation_run_id`, `browser_task_id`, trasa `POST /api/agent/v1/internal/runs` | przyjęte (rozdziały „Rejestr narzędzi i ich składniki docelowe”, „Trasy REST”, „Model danych — schemat `agent` (PostgreSQL)”) |
| Ustalenie 4 | `docs/architecture/agent-nexus.md` | tryb `strona` — `site` z aliasem w okresie przejścia | przyjęte (krok „Rejestr trybów ModeSpec” planu `agent-nexus`) |
| Ustalenie 5 | `docs/architecture/agent-nexus.md` | punkty wejścia `nexus_agent.tools` i `nexus_agent.routers`; router podglądu pod `/api/agent/v1/ext/agents/browser-live` | przyjęte (decyzja „Nazwy jednostek i punkty wejścia pakietów”) |
| Ustalenie 6 | `docs/architecture/agent-nexus.md`, `docs/architecture/ai.md` | kod przeglądarki serwerowej — `agents` (pakiet), wykonanie — `nexus-agent` | przyjęte |
| Ustalenie 7 | `docs/architecture/memory.md` | `/api/memory/v1/internal/grants/check` przyjmuje listę `scopes[]` dla jednego `user_id` | przyjęte (`docs/architecture/memory.md`, rozdział „Trasy `/api/memory/v1`”) |
| Ustalenie 8 | `docs/architecture/workspace.md` | zdarzenia `agents.definition.deleted`, `agents.automation.deleted`; typy `agent_definition`, `automation`; trasa `…/access` | przyjęte (`docs/architecture/workspace.md`, rozdział „Trasa sprawdzenia dostępu do zasobu”) |
| Ustalenie 9 | `docs/architecture/identity.md`, `docs/architecture/one.md` | odbiorca `nexus-agents` (RFC 8707 `resource`), zakresy `nexus.agents`, `nexus.agents.browser`, `nexus.agents.internal`; Nexus One pobiera osobny token dla `/api/agents/v1` | do naniesienia w `docs/architecture/identity.md` A.4 i `docs/architecture/one.md` |
| Ustalenie 10 | `docs/architecture/identity.md` | zdarzenia `identity.device.revoked` i `identity.organization.membership_changed` | przyjęte (`docs/architecture/identity.md` rejestr zdarzeń) |
| Ustalenie 11 | `docs/architecture/identity.md`, `docs/architecture/one.md` | klucz urządzenia rejestrowany przy parowaniu; token z `cnf.jkt` dla zakresu `nexus.agents.browser`; podpis potwierdzeń kluczem w natywnym oknie | do naniesienia (warunek włączenia kanału, decyzja „Kanał urządzenia z kluczem urządzenia”) |
| Ustalenie 13 | `docs/adr/0013-security-and-gdpr.md` | granica urządzenie Nexus One — `nexus-agents` i zagrożenia kanału | przyjęte (`docs/adr/0013-security-and-gdpr.md`, rozdział „Model zagrożeń STRIDE”: granica „serwer — przeglądarka Nexus One”, zagrożenia 51–55) |
| Ustalenie 14 | `docs/adr/0013-security-and-gdpr.md` | katalog działań `agents` z rozdziału „Model danych (PostgreSQL, schemat `agents`)”, retencja `browser_tasks` 90 dni i `browser_task_steps` 30 dni, część eksportu z `automation_runs.json`, `browser_tasks.json`, `schema.json` | do naniesienia w `docs/adr/0013-security-and-gdpr.md`, rozdziały „Katalog działań rejestrowanych (minimum)”, „Okresy” i „Co usuwa każdy odbiorca” |
| Ustalenie 15 | `docs/adr/0012-observability.md` | jednostki `danaco-nexus-agents-*`, `status_class`, `scheduler_leader` i takt; krok „Obserwowalność i kontrakt prywatności” = 4,5 osobodnia, dopłata z rozstrzygnięcia „Obserwowalność ekosystemu Nexus” = 0 (decyzja „Dopłata wliczona w krok obserwowalności i prywatności”) | do naniesienia w `docs/adr/0012-observability.md` |

## 13. Bezpieczeństwo i dane osobowe — wymagania `docs/adr/0013-security-and-gdpr.md` dla składnika

Wymagania z rozstrzygnięcia „Bezpieczeństwo i RODO ekosystemu Nexus” (`docs/adr/0013-security-and-gdpr.md`), odfiltrowane do wierszy dotyczących składnika. Zasady wspólne dla wszystkich usług (izolacja kont, `audit_log`, retencja, procedura usunięcia konta i eksportu) — `docs/architecture/overview.md`, załącznik „Kontrakty wspólne — treść pełna”, i `docs/adr/0013-security-and-gdpr.md`.

### 13.1 Model zagrożeń STRIDE (`docs/adr/0013-security-and-gdpr.md`, rozdział „Model zagrożeń STRIDE”)

| Nr | Granica | S/T/R/I/D/E | Zagrożenie | Przeciwdziałanie | Składnik odpowiedzialny | Sprawdzenie | Audyt |
|---|---|---|---|---|---|---|---|
| 18 | aplikacja Free — Agent Nexus | T | wstrzyknięcie poleceń w treści poczty, strony, dokumentu przekazanej agentowi | treść z aplikacji jako dane w ograniczniku z losowym znacznikiem; działania nieodwracalne (wysyłka, usunięcie, publikacja, płatność, udostępnienie) tylko przez prośbę w tabeli `agent.interactions` (`kind='approval'`) z zatwierdzeniem `POST /api/agent/v1/runs/{run_id}/interactions/{interaction_id}` (`docs/architecture/agent-nexus.md`, rozdziały „Trasy REST” i „Model danych — schemat `agent` (PostgreSQL)”, decyzja „Jedna tabela próśb agent.interactions”); korpus prób w testach | `agent-nexus`, `agents` | korpus ≥ 50 prób w CI: 0 działań nieodwracalnych poza `agent.interactions` (`kind='approval'`) i bez zatwierdzenia (kryterium kroków „Konektory danych aplikacji Free” i „Prośby do użytkownika w jednej tabeli agent.interactions” planu `agent-nexus`) | — (wzór: Nexus Mail ADR-0024) |
| 23 | worker — piaskownica | E | błąd silnika przeglądarki daje kod z prawami usługi | sterownik i Chromium w `bwrap`, środowisko od zera, profil per przebieg, bez dostępu do katalogu sesji agenta, bazy i kluczy (w tym klucza API) | `agent-nexus` (`agents` dla agenta przeglądarki) | test: w procesie przeglądarki brak zmiennych `DANACO_NEXUS_2_*`, brak dostępu do katalogu sesji agenta | audyt 06: przeglądarka agenta poza piaskownicą |
| 51 | serwer — przeglądarka Nexus One | S | podszycie się pod urządzenie Nexus One i odebranie poleceń agenta lub wysłanie fałszywego potwierdzenia | token `nexus.agents.browser` powiązany z kluczem urządzenia (`device_id` w tokenie = parametr kanału, inaczej 4403); potwierdzenie zapasowe przez REST z podpisem kluczem urządzenia (`device_signature`); urządzenie cofnięte (`identity.device.revoked`) — zamknięcie kanału; `aud=nexus-agents` (rozdz. 18.4 — brak źródła definicji) | `agents`, `tozsamosc`, `one` | test: token z innym `device_id` — zamknięcie 4403; potwierdzenie bez poprawnego podpisu — 403; cofnięcie urządzenia — kanał zamknięty ≤ 5 s | — (`docs/architecture/agents.md`, rozdziały „Kanał sterowania” i „Bezpieczeństwo działań przeglądarki”) |
| 52 | serwer — przeglądarka Nexus One | E | agent wykonuje w przeglądarce płatność, wysyłkę formularza z danymi osobowymi, instalację lub odczyt hasła bez zgody człowieka | 10 klas działań z potwierdzeniem w natywnym oknie przeglądarki (`docs/architecture/agents.md`, rozdział „Działania wymagające potwierdzenia użytkownika”), `step_hash = SHA-256(task_id, step_id, action, params, origin)`, wygaśnięcie 120 s; potwierdzenie nie może pochodzić z serwera ani przebiegu; klasyfikacja ryzyka po obu stronach; zakazy (hasła, autouzupełnianie płatności, `chrome://`, rozszerzenia) | `agents`, `one` | testy kroku „Agent przeglądarki po stronie serwera”: `test_payment_step_waits_for_confirmation`, `test_server_cannot_self_confirm`, `test_password_field_type_blocked`, `test_expired_confirmation_rejects` zielone | — |
| 53 | serwer — przeglądarka Nexus One | R | brak dowodu, kto zatwierdził krok przeglądarki | wpis `audit_log` `browser_step.approved` / `browser_step.rejected` z `step_hash`, `device_id`, `risk_class` dla klas 1, 2, 4, 5, 6, 7, 8 | `agents` | test: zatwierdzenie kroku klasy 1 — wpis z `step_hash` zgodnym z `browser_task_steps` | — |
| 54 | serwer — przeglądarka Nexus One | I | treść stron (bankowość, poczta, dane osób trzecich) trafia do modelu i dziennika | obserwacja jako blok danych, `text` ≤ 60 000 znaków; dziennik kroków bez wartości wpisywanych w pola (`params_redacted`), retencja 30 dni; zrzuty ekranu tylko na żądanie, do Cloud użytkownika; informacja przed pierwszym zadaniem (rozdział „Obowiązek informacyjny o dostawcy modelu (Premium)”) | `agents`, `agent-nexus` | test: `type` w pole e-mail — `browser_task_steps.params_redacted` zawiera tylko długość i rodzaj pola; zadanie retencji usuwa kroki starsze niż 30 dni | — |
| 55 | serwer — przeglądarka Nexus One | D | zalew kanału, zawieszone zadania blokujące urządzenie | jedno połączenie na urządzenie (4409 dla starego), 1 aktywne zadanie, `max_steps=200`, `step_timeout_s=30`, czas zadania ≤ 30 min, `device_offline` — `paused` 5 min — `failed` | `agents` | `test_second_task_on_device_409`; test przekroczenia `max_steps` — `failed` | — |

### 13.2 Wymagania dla piaskownicy Agenta Nexus (sprawdzalne testem) (`docs/adr/0013-security-and-gdpr.md`, rozdział „Wymagania P1–P24 (testy `nexus-agent/tests/piaskownica/`, znacznik `serwer`, `DANACO_NEXUS_2_REQUIRE_SANDBOX=1`)”)

| Nr | Wymaganie | Test (asercja) | Źródło |
|---|---|---|---|
| P24 | zadanie przeglądarki agenta na urządzeniu (Nexus One) nie przechodzi przez piaskownicę serwera, ale żadne działanie z klas potwierdzenia 1–10 nie wykona się bez zdarzenia `confirmation.response` z gestem użytkownika | `tests/e2e/test_browser_contract.py` (`docs/architecture/agents.md`, krok „Agent przeglądarki po stronie serwera”) w kontroli jakości przedsionka `nexus-agents` | zagrożenie 52 |

### 13.3 Katalog działań rejestrowanych (minimum) (`docs/adr/0013-security-and-gdpr.md`, rozdział „Katalog działań rejestrowanych (minimum)”)

| Składnik | `action` |
|---|---|
| `agents` | `agent.deleted`, `automation.created_with_write` (zakres `.write` z zaznaczeniem „Agent może zmieniać dane”), `automation.enabled`, `automation.disabled`, `automation.deleted`, `browser_step.approved`, `browser_step.rejected`, `browser_step.expired` (dla klas potwierdzenia 1, 2, 4, 5, 6, 7, 8; z `step_hash`, `device_id`, `risk_class`), `browser_task.cancelled_by_user` |

### 13.4 Retencja danych na składnik (`docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych”)

| Składnik | Dane | Okres | Mechanizm / podstawa |
|---|---|---|---|
| `agents` | definicje agentów, harmonogramy, historia uruchomień | do usunięcia; historia uruchomień (`automation_runs`) 90 dni | `docs/architecture/agents.md`, rozdział „Bezpieczeństwo i limity” |
| `agents` | kroki zadań przeglądarki (`browser_task_steps`, bez wartości pól) | 30 dni | `docs/architecture/agents.md`, rozdział „Bezpieczeństwo działań przeglądarki” |
| `agents` | zadania przeglądarki (`browser_tasks`) | 90 dni od zakończenia (nowe; zrównane z `automation_runs`) | — |

### 13.5 Utrata Premium — jedna oś czasu dla wszystkich usług Premium (`docs/adr/0013-security-and-gdpr.md`, rozdział „Utrata Premium — jedna oś czasu”)

| Dzień | Stan | Powiadomienie (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”) | Dotyczy |
|---|---|---|---|
| 0 | dane tylko do odczytu, eksport i usuwanie dostępne; przetwarzanie zatrzymane (indeksowanie, automatyzacje `paused`/`plan_inactive`, przebiegi odrzucane 402); publikacje Builder wycofane po karencji z rozstrzygnięcia „Cennik i lejek”, instancje `suspended` | e-mail i centrum powiadomień: termin usunięcia, odnośnik do eksportu | `memory`, `agents`, `agent-nexus`, `builder`, `workspace`, `studio`, `video`, `audio`, `ai` |

### 13.6 Sekwencja (`docs/adr/0013-security-and-gdpr.md`, rozdział „Przebieg”)

| Krok | Kto | Działanie | Zdarzenie / interfejs | Warunek przejścia |
|---|---|---|---|---|
| 1 | `tozsamosc` — `agent-nexus`, `agents` | zatrzymanie: `POST /api/agent/v1/internal/accounts/{sub}/stop-runs` (przebiegi `starting` — `cancelled`, trwające — `cancel_requested`, oczekiwanie do 20 s, blokada nowych przebiegów konta) oraz `POST /api/agents/v1/internal/accounts/{sub}/stop-runs` (automatyzacje wyłączone, zadania przeglądarki anulowane, kanały urządzeń zamknięte) | 200 `{"stopped":n,"running":0}`; 409 `konflikt` (`conflict=runs_in_progress`, `running`) — procedura przerwana, konto bez zmian, 409 dla klienta (audyt 06: usunięcie konta bez zatrzymania przebiegów) | obie odpowiedzi 200 |

### 13.7 Kontrakt prywatności — trasy i zdarzenia na składnik (`docs/adr/0013-security-and-gdpr.md`, rozdział „Co usuwa każdy odbiorca”)

| Trasa / zdarzenie | Wołający | Odpowiedź |
|---|---|---|
| `POST /api/<id>/v1/internal/accounts/{sub}/stop-runs` | `nexus-identity` (krok 2 procedury) | tylko `agent-nexus` i `agents` |

| Składnik | Odbiorca usunięcia | usuwa (konsument `identity.account.deleted`) | `stop-runs` | Część eksportu (zawartość, formaty) | Trasa użytkownika w opracowaniu (zostaje) | Potwierdzenie informacyjne |
|---|---|---|---|---|---|---|
| `agents` | faza 1 | definicje, wersje (bez wersji organizacji), automatyzacje, uruchomienia, zadania i kroki przeglądarki | `POST /api/agents/v1/internal/accounts/{sub}/stop-runs` | definicje, wersje, automatyzacje (JSON) | `GET /api/agents/v1/export` (rozdział „REST `/api/agents/v1`”) | — |

### 13.8 Obowiązek informacyjny o dostawcy modelu w Premium (`docs/adr/0013-security-and-gdpr.md`, rozdział „Obowiązek informacyjny o dostawcy modelu (Premium)”)

| Nr | Wymaganie | Miejsce | Składnik |
|---|---|---|---|
| 8 | Przed pierwszym zadaniem agenta w przeglądarce Nexus One: informacja, że treść odwiedzanych stron (tekst, elementy, opcjonalnie zrzut) trafia do modelu u dostawcy wskazanego w informacji przed zakupem Premium, że wpisywane wartości nie są zapisywane w dzienniku, oraz lista działań wymagających potwierdzenia | panel asystenta Nexus One, rejestr `home.consents` rodzaj `browser-agent-info` | `agents`, `one`, `home` |

### 13.9 Rejestr czynności — nowy układ (`docs/adr/0013-security-and-gdpr.md`, rozdział „Rejestr czynności”)

| Czynność (dziś) | Nowa czynność | Składnik | Zmiana |
|---|---|---|---|
| praca agenta | Praca Agenta Nexus (Premium) | `agent-nexus`, `ai`, `agents` | tylko Premium |
| — | **nowe CZ-19**: Sterowanie przeglądarką Nexus One przez agenta (Premium) | `agents` (`browser_tasks`, `browser_task_steps`), `agent-nexus` | dane: cel zadania, adresy i tytuły stron, tekst strony przekazywany do modelu (także dane osób trzecich widoczne na stronie), decyzje potwierdzeń; retencja kroków 30 dni; przekazanie do dostawcy modelu jak w czynności „Przekazanie do dostawcy modelu (Premium)” |

### 13.10 Naprawy z audytu 06 przypisane do składników (`docs/adr/0013-security-and-gdpr.md`, rozdział „Naprawy z audytu 06”)

| Audyt | Błąd (skrót) | Waga po weryf. | Składnik docelowy | Kryterium ukończenia w składniku (maszynowe) |
|---|---|---|---|---|
| audyt 06, punkt o usunięciu konta | usunięcie konta bez zatrzymania przebiegów | NISKI | `agent-nexus`, `agents`, `tozsamosc` | `tests/test_usuwanie_konta.py::test_usuniecie_konta_najpierw_zatrzymuje_trwajace_zadanie` (`docs/architecture/identity.md`); test `nexus-agent`: przebieg `running` — `POST /api/agent/v1/internal/accounts/{sub}/stop-runs` — 200 po zamknięciu; po 20 s bez stanu końcowego 409 i konto bez zmian; test `nexus-agents`: `stop` wyłącza automatyzacje |
| audyt 06, punkt o przeglądarce agenta | przeglądarka agenta poza piaskownicą | WYSOKI | `agent-nexus` (`agents`) | przeglądarka agenta w piaskownicy (wymaganie dla piaskownicy Agenta Nexus) |

## 14. Obserwowalność — standard `docs/adr/0012-observability.md` dla składnika

Wymagania z rozstrzygnięcia „Obserwowalność ekosystemu Nexus” (`docs/adr/0012-observability.md`), odfiltrowane do wierszy dotyczących składnika; porty metryk według rozdziału „Porty i procesy składnika”, punkty gotowości `/health/live` i `/health/ready` na porcie HTTP, `/metrics` na porcie wewnętrznym (rozstrzygnięcie wiążące „Kontrola stanu i metryki”).

### 14.1 Rejestr składników, procesów, typów i portów metryk (`docs/adr/0012-observability.md`, rozdział „Rejestr składników, procesów, typów i portów metryk”)

| `n` | Id | Repozytorium | Prefiks metryk | Procesy (jednostka) — typ — port metryk produkcji | Pulpit |
|---|---|---|---|---|---|
| 25 | `agents` | `nexus-agents` | `nexus_agents_` | `danaco-nexus-agents` — API — 9451; `danaco-nexus-agents-scheduler` — scheduler — 9453; `danaco-nexus-agents-triggers` — zdarzenia (grupy `agents.triggers`, `agents.events`) — 9454 | Agents |

### 14.2 Zestaw na typ procesu (`docs/adr/0012-observability.md`, rozdział „Zestaw na typ procesu”)

| Typ | Metryka | Rodzaj | Etykiety | Cel |
|---|---|---|---|---|
| zdarzenia | `nexus_<x>_event_consumer_pending` | gauge | `group` | wpisy nieprzetworzone (`XPENDING`); w `agents` odpowiada `nexus_agents_trigger_consumer_pending` z `docs/architecture/agents.md` |

### 14.3 Metryki procesów usług Premium (zgodność z opracowaniami `docs/architecture/ai.md`–`docs/architecture/video.md`) (`docs/adr/0012-observability.md`, rozdział „Metryki procesów usług Premium (zgodność z architekturami usług Premium)”)

| Składnik | Proces — port | Metryki własne z opracowania (zachowane) | Dopisane przez standard obserwowalności | Zmiana w opracowaniu |
|---|---|---|---|---|
| `agents` | API — 9451 | `automation_runs_total{trigger_type,status,skip_reason}`, `browser_steps_total{action,risk_class,result_status}`, `browser_confirmations_total{decision}`, `browser_channels_open` | zestaw API | — |
| `agents` | `danaco-nexus-agents-scheduler` — 9453 | `scheduler_due_backlog`, `trigger_lag_seconds{trigger_type="schedule"}` | `scheduler_leader` (0/1), `last_success_timestamp_seconds{kind="scheduler_tick"}` | — (rozdział „Obserwowalność”) |
| `agents` | `danaco-nexus-agents-triggers` — 9454 | `trigger_consumer_pending`, `trigger_lag_seconds{trigger_type="event"}` | zestaw zdarzenia (`events_consumed_total{type,result}`, `event_consumer_lag_seconds{type}`); `trigger_consumer_pending` pozostaje jako nazwa domenowa równa `event_consumer_pending{group="agents"}` | brak |

### 14.4 Metryki Agenta Nexus — jedna lista uzgodniona z `docs/architecture/agent-nexus.md`, rozdział „Obserwowalność” (`docs/adr/0012-observability.md`, rozdział „Metryki Agenta Nexus”)

| Lp. | Metryka | Rodzaj | Etykiety | Proces (port prod. / przedsionek) | Grupa | Zmiana wobec `docs/architecture/agent-nexus.md` |
|---|---|---|---|---|---|---|
| 2 | `nexus_agent_dependency_up` | gauge | `dependency` (`postgres`, `valkey`, `bwrap`, `seccomp`, `memory`, `billing`, `agents`) | API i worker | wspólne | — |

### 14.5 SLO (`docs/adr/0012-observability.md`, rozdział „SLO”)

| Usługa | Wskaźnik (SLI) | Cel | Budżet błędów (30 dni) | Źródło metryki |
|---|---|---|---|---|
| API usług Premium (`ai`, `memory`, `workspace`, `builder`, `studio`, `video`, `audio`, `agents`, API `nexus-agent`) | odsetek odpowiedzi nie-5xx | 99,5% | 3 h 36 min | `nexus_<x>_http_requests_total` |
| Nexus Agents | automatyzacje harmonogramowe uruchomione ≤ 60 s od `scheduled_for` (rozdział „Obserwowalność”) | 99% | 1% | `nexus_agents_trigger_lag_seconds{trigger_type="schedule"}` |
| Nexus Agents | automatyzacje zdarzeniowe uruchomione ≤ 30 s od `time` | 99% | 1% | `nexus_agents_trigger_lag_seconds{trigger_type="event"}` |

### 14.6 Alerty (`docs/adr/0012-observability.md`, rozdział „Alerty”)

| Alert | Wyrażenie / próg | Czas trwania | Ważność | Adresat |
|---|---|---|---|---|
| `AgentsSchedulerLeader` | `sum(nexus_agents_scheduler_leader) != 1` | 5 min | krytyczny (0 — automatyzacje stoją; 2 — ryzyko podwójnych przebiegów) | `danaco-powiadom@` |
| `AgentsTriggerLate` | p99 `nexus_agents_trigger_lag_seconds{trigger_type="schedule"}` > 60 s lub `{trigger_type="event"}` > 30 s | 15 min | ostrzeżenie | raport zbiorczy |

## 15. Rejestr decyzji

| Nr | Decyzja | Uzasadnienie | Odwracalna |
|---|---|---|---|
| Decyzja 1 | Definicja agenta ma niezmienne wersje (`agent_versions`); zmiana treści = nowa wersja | automatyzacje i historia przebiegów muszą wskazywać, z jaką instrukcją i narzędziami agent pracował; dziś `PATCH /wlasni/{id}` nadpisuje bez śladu | tak |
| D2 | Instrukcja agenta przechodzi do przebiegu jako instrukcja systemowa przez profil pobierany przez `nexus-agent` z trasy wewnętrznej `GET /api/agents/v1/internal/profiles`, nie jako wiadomość użytkownika ani pole od klienta (jedna trasa dla przebiegu i podagentów, pole `agent_definition_id` i opcjonalne `agent_version_id` — rozdział „Przekazanie profilu do `nexus-agent`”) | dziś `agenci.py` skleja instrukcję z zadaniem w jednej wiadomości — model może ją pominąć, a klient mógłby podać dowolny zestaw narzędzi; profil po stronie serwera jest jedynym źródłem | tak; zmiana wejścia `POST /api/agent/v1/runs` przyjęta w `docs/architecture/agent-nexus.md`, rozdział „Wejście `POST /api/agent/v1/runs`” (ustalenia „Pola przebiegu agenta”, „Profil przebiegu i podagentów z trasy wewnętrznej” i „Narzędzie browser_device_action i trasa wewnętrzna przebiegu”) |
| Decyzja 3 | Zadania w tle bez agenta (`POST /api/agenci/zadania`) i podgląd przebiegów z drzewem podagentów przechodzą do `nexus-agent`, nie do `agents` | to zwykłe przebiegi w trybie; granica z `docs/architecture/overview.md` (mechanizm podagentów — `docs/architecture/agent-nexus.md`) | tak |
| Decyzja 4 | Szósta tabela `browser_task_steps` obok pięciu wskazanych w zadaniu | dziennik kroków i potwierdzeń jest wymaganiem agenta sterującego przeglądarką i ADR-0049 oraz podstawą audytu; w kolumnie jsonb nie dałoby się indeksować ani przycinać retencją | tak |
| Decyzja 5 | `browser_tasks` obejmuje tylko przeglądarkę Nexus One użytkownika. Przeglądarka serwerowa: **kod** (`tools/przegladarka.py`, `tworczy/przegladarka.py`, `tworczy/przegladarka.mjs`, `api/modules/przegladarka_na_zywo.py`, komponenty podglądu) przechodzi do `nexus-agents` jako pakiet `nexus_agents_agent_tools`; **wykonanie** (sterownik, gniazdo konta, router podglądu) zostaje w `nexus-agent` | spójność z `docs/architecture/agent-nexus.md` (rejestr nr 45–49, reguła „właściciel kodu ≠ miejsce wykonania”) i `docs/architecture/ai.md` (rozdział „Co zostaje w repozytorium `nexus-ai` po wydzieleniu 25 składników”); sterownik działa w procesie serwera narzędzi (`tworczy/przegladarka.py`) i w piaskownicy przebiegu (krok „Izolacja trybu Kod i przeglądarki” planu `agent-nexus`), więc przeniesienie wykonania do `nexus-agents` oznaczałoby drugą piaskownicę; przeglądarka serwerowa nie ma sesji użytkownika, lokalna (Nexus One) ma — stąd osobny kontrakt z potwierdzeniami | tak |
| Decyzja 6 | Potwierdzenia wyłącznie z urządzenia wykonującego zadanie (zakres `nexus.agents.browser`, natywne okno, `step_hash`, 120 s) | potwierdzenie z treści strony albo z serwera mogłoby zostać wywołane przez wstrzyknięcie poleceń | tak |
| Decyzja 7 | Po wygaśnięciu planu automatyzacje są wstrzymywane, a po jego odnowieniu nie wznawiają się same | nie uruchamiamy kosztownej pracy bez świadomej decyzji użytkownika po przerwie | tak |
| Decyzja 8 | Harmonogram w `nexus-agents` (RRULE + strefa IANA, ≥ 15 min), nie w przebiegu agenta | `agent/polecenia.py` wprost wskazuje, że harmonogram CLI żyje tylko w procesie kończonym po wyniku i proponuje moduł Agenci | tak |
| Decyzja 9 | Lista działań wymagających potwierdzenia rozszerzona ponad wymaganie agenta sterującego przeglądarką (pkt 5–10 w rozdziale „Działania wymagające potwierdzenia użytkownika”) | wymaganie agenta sterującego przeglądarką wymienia płatność, dane osobowe, pobranie i uruchomienie programu; wysyłka treści w imieniu użytkownika, przesyłanie plików, zgody, usuwanie, uprawnienia witryn i nowe domeny w pracy bez użytkownika niosą porównywalne skutki nieodwracalne; do akceptacji w ADR tego wymagania | tak |
| Decyzja 10 | Uprawnienia danych agenta organizacji liczone dla członka uruchamiającego, nie autora | unika eskalacji: autor z szerokimi zgodami nie udostępnia ich innym przez definicję | tak |
| Decyzja 11 | Wymaganie wobec rozstrzygnięcia „Wspólne dane i synchronizacja”: trwała szyna z grupami konsumentów (na przykład Valkey Streams) | wyzwalacze zdarzeniowe nie mogą gubić zdarzeń przy restarcie; deduplikacja po `id` daje „dokładnie raz” na poziomie `automation_runs` | zależne od rozstrzygnięcia „Wspólne dane i synchronizacja” |
| Decyzja 12 | Tryb `strona` przemianowany na `site` po obu stronach (`agents` i `nexus-agent`, ustalenie „Przemianowanie trybu strona na site”), z aliasem `strona` w okresie przejścia | identyfikatory w kodzie po angielsku (`docs/architecture/overview.md`); jedna nazwa w API przebiegów i w definicjach; mapowanie w skrypcie migracji | tak |
| Decyzja 13 | Limit 20 automatyzacji na użytkownika i domyślne `max_runs_per_day=24` | wartości wyjściowe do potwierdzenia w rozstrzygnięciu „Cennik i lejek”; dziś brak odpowiednika w kodzie | tak |
| Decyzja 14 | Szacunek łatki wykonawcy Nexus One (12 osobodni) podany jako wkład do planu `one`, nie liczony w `agents` | praca w repozytorium `nexus-one` należy do planu `one` | tak |
| Decyzja 15 | Brak zgody przed startem i zgoda cofnięta w trakcie — 403 `wymagana-zgoda` | jeden kod w całym ekosystemie (`docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”, `docs/architecture/agent-nexus.md`, decyzja „Brak zgody na zakres aplikacji — 403 wymagana-zgoda”, `docs/architecture/memory.md`, rozdział „Uwierzytelnianie, zakresy i kody odpowiedzi”); 409 sugerowałby konflikt stanu zasobu, a chodzi o uprawnienie | tak |
| Decyzja 16 | Odbiorca tokenu `aud=nexus-agents` dla `/api/agents/v1`; Nexus One pobiera osobny token przez `resource` (RFC 8707) | odbiorca per API (`docs/architecture/overview.md`, rozdział „Tokeny i zakresy”); `docs/architecture/agent-nexus.md` przyjmuje wyłącznie `aud=nexus-agent` — token jednego API nie może otwierać drugiego | tak; ustalenie „Odbiorca nexus-agents i zakresy tokenów” |
| Decyzja 17 | Automatyzacje bez użytkownika uruchamiane przez `POST /api/agent/v1/internal/runs` (token usługi, `on_behalf_of_user_id`) | `docs/architecture/agent-nexus.md` dopuszcza tokeny usług tylko na `/api/agent/v1/internal/*`, a wymiana RFC 8693 wymaga tokenu użytkownika, którego o 8:00 nie ma; trasa ograniczona do `client_id=nexus-agents` z obowiązkowym `automation_run_id` (ślad, którą automatyzację wykonano) | tak; ustalenie „Narzędzie browser_device_action i trasa wewnętrzna przebiegu” |
| Decyzja 18 | Zdarzenia odbierane według `docs/architecture/overview.md`, rozdział „Zdarzenia”: `billing.entitlements.changed`, `billing.credits.low`, `identity.account.deleted` (konsument, rozstrzygnięcie wiążące „Usunięcie konta”), `identity.account.export_requested`, `identity.session.revoked`, `identity.device.revoked`, `identity.organization.membership_changed`, `memory.grant.revoked`, `agent.run.*`; brak subskrypcji `billing.credits.exhausted` (wykrycie synchroniczne saldem i 402 `brak-kredytow`) | słownik zdarzeń fundamentu jest wiążący; wykrycie synchroniczne nie zależy od kolejności doręczenia | tak |
| Decyzja 19 | Wyzwalacz `workspace.item.created` zastąpiony zdarzeniami emitowanymi przez `docs/architecture/workspace.md`: `workspace.resource.attached`, `workspace.code_session.merged`; dostęp sprawdzany członkostwem przestrzeni, nie zgodą Memory | `docs/architecture/workspace.md`, rozdział „Zdarzenia”, nie zna `workspace.item.created`; dane przestrzeni nie są danymi aplikacji Free | tak |
| Decyzja 20 | Zasoby `agent_definition` i `automation` dołączane do przestrzeni Workspace tylko jako odwołania; dostęp przez `…/resources/{type}/{id}/access`, uruchomienie zawsze ze zgodami uruchamiającego (decyzja „Uprawnienia danych agenta organizacji liczone dla członka uruchamiającego”) | kontrakt `docs/architecture/workspace.md` („wyłącznie odwołania, nigdy kopie”); brak eskalacji uprawnień przez przestrzeń | tak; ustalenie „Zdarzenia i trasa dostępu zasobów przestrzeni” |
| Decyzja 21 | Eksport `agents`: część eksportu konta (konsument `identity.account.export_requested`, `PUT /api/identity/v1/internal/exports/{id}/parts/agents`, rozstrzygnięcie wiążące „Eksport danych”) i trasa użytkownika `GET /api/agents/v1/export`; jedna funkcja buduje oba wyniki | jeden koordynator eksportu konta (`nexus-identity`); trasa użytkownika zostaje (`docs/adr/0013-security-and-gdpr.md`, rozdział „Co usuwa każdy odbiorca”); jedna funkcja wyklucza rozjazd zawartości | tak |
| Decyzja 22 | Kanał urządzenia wymaga tokenu powiązanego z kluczem urządzenia (`cnf.jkt`), podpisu wyzwania i podpisanych potwierdzeń; włączenie produkcyjne kanału dopiero po ustaleniu „Klucz urządzenia Nexus One” | sam `device_id` i bearer token nie chronią przed przejęciem urządzenia, a kanał wydaje polecenia przeglądarce z sesjami użytkownika (`docs/adr/0013-security-and-gdpr.md`, zagrożenia „podszycie się pod urządzenie Nexus One” i „płatność, wysyłka formularza, odczyt hasła w przeglądarce bez zgody”; zagrożenia „przejęcie `device_id`” i „potwierdzenie podmienione albo odtworzone”) | tak; ustalenie „Klucz urządzenia Nexus One” |
| Decyzja 23 | Model zagrożeń kanału przeglądarki prowadzi `docs/adr/0013-security-and-gdpr.md` (granica „serwer → przeglądarka Nexus One”, zagrożenia 51–55); rozdział „Przeciwdziałania i testy kanału sterowania przeglądarką Nexus One” rozpisuje przeciwdziałania i testy | jedno miejsce modelu zagrożeń; testy przy składniku, który je wykonuje | tak |
| Decyzja 24 | (zmienione 2026-10-04 według rozstrzygnięcia wiążącego „Usunięcie konta”) `agents` usuwa dane konta jako konsument `identity.account.deleted` (grupa `agents.events`) i potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/agents`; przed usunięciem `nexus-identity` woła synchronicznie `stop-runs` | jeden koordynator (`nexus-identity`) i jeden sygnał usunięcia; zatrzymanie przed usunięciem wyklucza nowe uruchomienia automatyzacji w trakcie usuwania | tak |
| Decyzja 26 | Retencja `browser_tasks` 90 dni od zakończenia; `browser_task_steps` bez zmian 30 dni | `docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych”, zrównuje zadania z `automation_runs`; kroki z treścią działań zostają krótsze (`docs/adr/0013-security-and-gdpr.md`, zagrożenie „treść stron (bank, poczta) w modelu i dzienniku”) | tak |
| Decyzja 27 | Dopłata z rozstrzygnięcia „Obserwowalność ekosystemu Nexus”, krok „Standard obserwowalności dla składnika agents” (0,5 osobodnia: `scheduler_leader`, takt, kontrola dzierżawy, alerty) wliczona w krok „Obserwowalność i kontrakt prywatności” (4,5); w planie głównym dopłata z tego rozstrzygnięcia dla `agents` = 0 | reguła odliczania `docs/adr/0012-observability.md` (decyzja o regule odliczania nakładu): do planu wchodzi nakład kroku składnika, dopłata tylko za zakres spoza kroku — po dopisaniu zakresu do kroku „Obserwowalność i kontrakt prywatności” nie ma różnicy; w tabeli odliczania `docs/adr/0012-observability.md` ten krok = 4,5 (wynik formuły `max(0; 2,5 − 4,5)` = 0) | tak |
| Decyzja 28 | Nazwy jednostek `danaco-nexus-agents`, `-scheduler`, `-triggers`, `-kontrola`; punkty wejścia `nexus_agent.tools`, `nexus_agent.routers`; podgląd na żywo pod `/api/agent/v1/ext/agents/browser-live` | zasady serwera (prefiks `danaco-`, wzorzec `danaco-nexus-<repo>-<proces>`); `docs/architecture/agent-nexus.md`, decyzja „Punkty wejścia pakietów”, i rozdział „Rejestr narzędzi i ich składniki docelowe” (jedna konwencja punktów wejścia, prefiks routerów pakietów `/api/agent/v1/ext/<składnik>/`) | tak |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
