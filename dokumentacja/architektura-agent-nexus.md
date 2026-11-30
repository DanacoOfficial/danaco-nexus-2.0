<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# Architektura — Agent Nexus (`agent-nexus`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `solutions/10-r10.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `architektura-agent-nexus.md` (para: `plan-wykonawczy-agent-nexus.md`) |
| Składnik | `agent-nexus` — Agent Nexus, usługa Nexus Premium |
| Repozytorium | `nexus-ai/kod`, moduł `packages/agent` (repozytorium wewnętrzne aplikacji `nexus-ai`; w `DanacoGroup/danaco-nexus-2.0` jako `nexus-ai/` przez git subtree) |
| Pozycja w tabeli składników | `n = 17` (`architektura-nexus.md`, rozdział „Identyfikatory składników”); wartości — rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” |
| Warstwa | usługi Nexus Premium (warstwa 3): Agent Nexus, AI, Memory, Workspace, Builder, Studio, Video, Audio, Agents |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `architektura-nexus.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, protokół usunięcia konta i eksportu, prefiksy tras, katalog błędów RFC 9457, odbiorców i zakresy tokenów (w tym wymianę tokenu RFC 8693 dla usług warstwy 3 — krok „Wymiana tokenu RFC 8693” planu tożsamości), kontrolę stanu i metryki, konwencję środowisk, wersje narzędzi (Python 3.12), kontrakt kredytów (`architektura-platnosci.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Kontrakt kredytów dla usług Premium (rezerwacja, obciążenie, idempotencja, limity w toku)”) i punkty rozszerzeń Premium (załącznik „Punkty rozszerzeń Premium”; rejestracja działań w `extensions.json` usługi). Transport zdarzeń opisuje `solutions/04-r04.md`, obserwowalność — `solutions/12-r12.md`, bezpieczeństwo i RODO — `solutions/13-r13.md`. Kontraktów nie powtarza się tutaj; tabela podaje wartości tego składnika.

| Element | Wartość |
|---|---|
| Identyfikator kodu, pozycja `n` | `agent`, 17 |
| Repozytorium | `nexus-ai/kod`, moduł `packages/agent` (gałąź `main`, scalanie lokalne po zielonej kontroli jakości; wydanie z całą aplikacją `nexus-ai`) |
| Konta systemowe | `nexus-agent` (produkcja), `nexus-agent-test` (przedsionek ekosystemu), `nexus-agent-przedsionek` (przedsionek składnika) |
| Baza PostgreSQL | `nexus_agent` (klaster produkcji 5436), role `nexus_agent_app` (DML) i `nexus_agent_migrator` (DDL, tylko jednostka `danaco-nexus-agent-migracje`); przedsionek ekosystemu `nexus_agent_test`, przedsionek składnika `nexus_agent_przedsionek` (klaster 5434) |
| Valkey | użytkownik ACL `nexus_agent`, klucze `agent:*`, strumień `nexus:events:agent`; przedsionek ekosystemu `nexus_agent_test`, `test:agent:*`; przedsionek składnika `nexus_agent_przedsionek`, `przedsionek:agent:*` |
| Qdrant | — |
| Host i trasy publiczne | `agent.danaco-nexus.pl` — `/` (moduł interfejsu w powłoce Nexus Home), `/api/agent/v1/*`; przedsionek ekosystemu `agent.test.danaco-nexus.pl`, przedsionek składnika `agent.przedsionek.danaco-nexus.pl` |
| Trasy wewnętrzne | `/api/agent/v1/internal/*` i `/metrics` na porcie wewnętrznym `+1` (`127.0.0.1`), poza Caddy; `/health/live` i `/health/ready` na porcie HTTP (Caddy odpowiada na nie `404` z zewnątrz) |
| Sekrety | `/etc/danaco/nexus-home/<srodowisko>/agent/secrets/` (pliki 0600), do procesu przez `LoadCredential` |
| Inne zasoby | jednostki przejściowe `nexus-agent-run-<run_id>` i `nexus-agent-task-<task_id>` w plasterku `nexus-agent-runs.slice`; procesy w piaskownicy na koncie `nexus-sandbox` |

Architektura i plan są parą (`plan-wykonawczy-agent-nexus.md`). Kroki planu mają identyfikatory `agent-nexus.01` …; kroki innych planów i kroki rozwiązań przekrojowych wskazuje się tytułem kroku z tabeli definicji właściwego planu; identyfikator pozostaje kluczem harmonogramu (`architektura-nexus.md`, rozdział „Oznaczenia kroków planów”).

### 0.1 Porty i procesy składnika

| Jednostka | Rola | HTTP / wewn. (produkcja) | Metryki (produkcja) | HTTP / wewn. (przedsionek ekosystemu) | Metryki (przedsionek ekosystemu) | HTTP / wewn. (przedsionek składnika) | Metryki (przedsionek składnika) |
|---|---|---|---|---|---|---|---|
| `danaco-nexus-agent` | API przebiegów, rozmów, zadań i SSE; trasy wewnętrzne | 9370 / 9371 | 9371 | 9377 / 9378 | 9378 | 9375 / 9376 | 9376 |
| `danaco-nexus-agent-worker` | uruchamianie przebiegów i zadań bez oczekiwania, wywołania Claude Agent SDK, proxy modelu, most MCP, serwer narzędzi, outbox zdarzeń | — | 9373 | — | z puli 9460–9499 | — | z puli 9460–9499 |

Jednostki przedsionka ekosystemu mają przyrostek `-test`, przedsionka składnika `-przedsionek`; każda jednostka ma `OnFailure=danaco-powiadom@%n.service` i limity z rejestru.

### 0.2 Ustalenia wspólne z innymi dokumentami

| Sprawa | Ustalenie |
|---|---|
| Narzędzia `pc_*` (5) i przekaźnik komputera | tabela narzędzi poz. 32–36, decyzja „Przypisania sporne narzędzi”; zakres kroku „Rejestr narzędzi z pakietów składników”; `nexus-ai` nie ma tras `desktop/*` (krok `ai.17` usunięty) |
| `web_fetch_page` | poz. 50, decyzja „Przypisania sporne narzędzi”; pakiet `nexus_ai_agent_tools` ma 14 narzędzi |
| Liczności rejestru narzędzi | rozdział „Rejestr narzędzi i ich składniki docelowe”, kryterium kroku „Rejestr narzędzi z pakietów składników” |
| Punkty rozszerzeń | rozdział „Punkty rozszerzeń w aplikacjach Free”; zakres kroku „Rejestracja działań Agenta dla deklaracji aplikacji Free i Nexus Home” (trasa `actions` i `extensions.json` w nakładzie kroku — cienka warstwa nad `POST /runs`) |
| Moduły `/agent/ext/<point>.js` | rozdziały „Repozytorium i moduły”, „Kontrakt osadzenia”, „Pakiety klienckie `clients/js`”, kroki „Pakiet @nexus/agent-embed” i „Potok wydań” |
| Rezerwacja miejsc przebiegu | rozdział „Start przebiegu — kolejność wywołań” (krok 2), rozdział „Raportowanie zużycia kredytów do `nexus-billing`”, krok „Rozliczenie” |
| Tokeny delegowane i sesje Agent SDK | rozdziały „Start przebiegu — kolejność wywołań” i „Zasady wspólne”, kroki „Konektory danych aplikacji Free” i „Sesje Agent SDK i kontekst pamięci” |
| Dostęp do modeli Claude | wyłącznie Claude Agent SDK i Messages API z kluczem API Anthropic (`architektura-nexus.md`, rozstrzygnięcie „Dostęp do modeli Claude”); rozdział „Dostęp do modeli: Claude Agent SDK, klucz API i limity wydatków”, kroki „Dostęp do modeli przez Claude Agent SDK z kluczem API” i „Atrapa Agent SDK jako koło nexus_agent_fake_sdk” |
| Kod 429 | rozdziały „Dostęp do modeli: Claude Agent SDK, klucz API i limity wydatków” i „Trasy REST” |
| Procesy i porty | rozdział „Umiejscowienie”, rozdział „Obserwowalność” |

## 1. Cel i miejsce w ekosystemie


Agent Nexus to jedyny silnik modeli językowych ekosystemu: jeden asystent, jedna historia rozmów, jedno miejsce wykonywania pracy i jedna piaskownica, z których korzystają wszystkie usługi Premium (Nexus AI, Workspace, Builder, Studio, Video, Audio, Agents) oraz punkty rozszerzeń w 10 aplikacjach Free. Pamięć i kontekst długoterminowy dostarcza Nexus Memory (`nexus-memory`, `architektura-memory.md`); Agent Nexus wykonuje pracę.

| Agent Nexus odpowiada za | Agent Nexus nie odpowiada za (właściciel) |
|---|---|
| przebiegi (`run`) na Claude Agent SDK, rozmowy i ich historię, zadania w tle, klucz API Anthropic, limity wydatków i rozliczenie zużycia modelu, piaskownicę bwrap, proxy sieci, most MCP, rejestr narzędzi i ich wykonanie, programy serwera (`kind=program`), podagentów w przebiegu, raport zużycia do `nexus-billing`, zdarzenia `agent.*`, pakiet osadzenia dla punktów rozszerzeń, konektory danych aplikacji Free | osadzenia i pamięć długoterminowa, zgody na dostęp do danych aplikacji (`memory`, `architektura-memory.md`); definicje agentów specjalistycznych i harmonogramy (`agents`, `architektura-agents.md`); interfejs czatu i klienci natywne (`ai`, `architektura-ai.md`); projekty kodu (`workspace`, `architektura-workspace.md`); OIDC i zakresy (`tozsamosc`, tematy „Jednolite logowanie i tożsamość” oraz „Model uprawnień Free/Premium”); kredyty i plany (`platnosci`, temat „Rozliczenia i płatności”); szyna zdarzeń (temat „Wspólne dane i synchronizacja”); powiadomienia (temat „Powiadomienia w ekosystemie Nexus”) |

Zasada Free bez AI: kod agenta nie trafia do pakietów aplikacji Free. Aplikacja Free zawiera tylko pusty slot z `nexus-design`; pakiet osadzenia agenta jest dociągany dopiero, gdy token ma `nexus_plan=premium` i `nexus_active=true` (rozdział „Punkty rozszerzeń w aplikacjach Free”).

### 1.1 Rola w ekosystemie

Agent Nexus jest rdzeniem warstwy Premium: jedynym miejscem, w którym ekosystem wywołuje model językowy (Claude Agent SDK z kluczem API Anthropic), i jedynym miejscem wykonywania pracy w tle z piaskownicą dla programów serwera. Przebiegi i zadania nie czekają w kolejce: każde startuje od razu po przyjęciu (decyzja właściciela 04.10.2026, rozdział „Start bez kolejki i pojemność serwera (decyzja właściciela 04.10.2026)”). Realizuje zasadę ze zlecenia „jeden asystent, jedna pamięć, jeden kontekst, jedna historia”: każda rozmowa i każdy przebieg — z Nexus AI, z punktu rozszerzenia w aplikacji Free, z Workspace, Builder, Studio, Video, Audio i Agents — trafia do jednego API `nexus-agent`, jednej historii rozmów i jednego rozliczenia kredytów. Pamięć długoterminową i zgody prowadzi Nexus Memory; Agent Nexus wykonuje pracę. Dwa dzisiejsze proxy modeli (`nexus-mail-copilot`, `nexus-one/nexus-copilot`) wygasają na rzecz tego składnika.

### 1.2 Zakres funkcji: Free i Premium

| Funkcja | Free | Premium |
|---|---|---|
| Rozmowa z agentem, przebiegi, historia rozmów | brak (zakres `nexus.agent` nie jest wydawany; API → 402 `wymagany-premium`) | pełna: `POST /api/agent/v1/runs`, SSE, dopiski, anulowanie, prośby do użytkownika (`agent.interactions`) |
| Działania w punktach rozszerzeń aplikacji Free (Mail, One, Cloud, Photos, Calendar, Contacts, Password, Wallet, Chat, Search, panel Nexus Home) | slot nie tworzy węzła DOM, nie pobiera manifestu ani skryptów; w powłoce jedna pozycja „Nexus Premium” prowadząca do oferty | działania z `registry/extensions.json`, wywołanie `POST /api/agent/v1/actions`, wynik w panelu wyników powłoki |
| Dostęp agenta do danych aplikacji Free | brak | konektory tokenem z wymiany RFC 8693 po zgodzie w Nexus Memory; działania nieodwracalne tylko po zatwierdzeniu (`approval`) |
| Zadania w tle i programy serwera (1174 programy `/danaco-nexus/danaco-programs`) | brak | `kind` ∈ {`agent_run`, `program`, `tool`, `vm_session`}, `JobSpec` 1–20 kroków, piaskownica bwrap, lista dozwolona na usługę |
| Komputer użytkownika (`pc_*` przez Nexus Desktop) | brak (402 na kanale `devices/ws`) | przekaźnik WebSocket w `nexus-agent`, wykonawca w powłoce desktop |
| Panel asystenta i karta „Zapytaj Nexus” w Nexus One | nowa karta bez AI (wyszukiwarka, skróty, „Następne” z kalendarza) | panel boczny i karta na `/api/agent/v1` |

Limity planu wynikają z cech w `nexus-billing` (`agent.run_credit_cap`); plan nie ogranicza liczby przebiegów i zadań w toku (`architektura-nexus.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) — nadmiar czeka w kolejce `nexus-agent`, a pracę ogranicza zakres kredytów; zużycie raportowane jako obciążenia rezerwacji kredytów.

### 1.3 Integracje z Nexus Home i innymi aplikacjami

| Składnik | Kierunek | Interfejs | Cel |
|---|---|---|---|
| `home` (Nexus Home) | Home → agent | punkt `home.dashboard.agent` (panel startowy), punkt powłoki `shell.bar.agent` (`nexus-design`); kontekst powłoki: BFF agenta podaje `GET /api/agent/v1/shell/context`, składany z `GET /api/home/v1/internal/accounts/{sub}/shell-context` (pole `services`) | wejście do agenta z panelu i paska powłoki tylko przy `plan=premium` |
| `tozsamosc` | identity → agent | `identity.account.export_requested` → część `agent` zapisywana przez `PUT /api/identity/v1/internal/exports/{id}/parts/agent` (termin 72 h); z `home`: `home.preferences.changed` (język odpowiedzi, strefa czasowa) | eksport rozmów, preferencje konta w przebiegu |
| `tozsamosc` | identity ↔ agent | JWKS, `aud=nexus-agent`, zakres `nexus.agent`; wymiana tokenu RFC 8693 w `nexus-identity` (`/oauth/token`); `nexus-identity` woła `POST /api/agent/v1/internal/accounts/{sub}/stop-runs` (zakres `nexus.agent.internal`, klient `nexus-identity-service`); `nexus-agent` jako konsument `identity.account.deleted` usuwa dane i potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/agent` | tożsamość, dane aplikacji Free w imieniu użytkownika, procedura usunięcia konta |
| `platnosci` | agent → billing | `POST /api/billing/v1/internal/credit-reservations`, `…/heartbeat`, `…/capture`, `…/release`, `GET /api/billing/v1/internal/credit-balances/{sub}`, `GET /api/billing/v1/entitlements/{sub}`; zdarzenia `billing.entitlements.changed`, `billing.credits.low`, `billing.credits.exhausted`, `billing.credits.topped_up` | rezerwacja kredytów i miejsc, raport zużycia, reakcja na zmianę planu |
| `memory` | agent ↔ memory | `GET /api/memory/v1/internal/grants/check` (krok 1a), kontekst przebiegu `GET /api/memory/v1/context` (krok 6a, rozstrzygnięcie wiążące „Granica Agent / Memory”), migawki sesji Agent SDK, `POST /api/memory/v1/internal/access-log`; decyzja `/grants/authorize` wołana przez `nexus-identity` przy każdej wymianie | jedna pamięć, zgody, dziennik dostępu |
| aplikacje Free (`mail`, `calendar`, `contacts`, `cloud`, `photos`, `chat`, `search`, `one`) | agent → aplikacja | API aplikacji tokenem z wymiany (`nexus.<app>.read`/`.write`, `act.sub=nexus-agent-service`); deklaracje `extensions/premium.json` aplikacji | konektory danych, punkty rozszerzeń; backend aplikacji Free nie wywołuje agenta |
| usługi Premium (`ai`, `workspace`, `builder`, `studio`, `video`, `audio`, `agents`) | usługa → agent | API przebiegów i zadań, pakiety `nexus_<id>_agent_tools` (punkty wejścia `nexus_agent.tools`, `nexus_agent.modes`, `nexus_agent.routers`), pliki `allowlist/<usługa>.yaml`, pakiety `@nexus/sse-client`, `@nexus/agent-conversation`, `@nexus/agent-embed`, koło `nexus_agent_sandbox` | wspólny silnik, wykonywanie przebiegów i zadań, piaskownica |
| `platforma` | platforma → agent | rejestr składników, jednostki, `systemd --user` z delegacją cgroup, panel operatora (`/api/agent/v1/internal/model-access`, klient `nexus-platform-service`, zakres `nexus.agent.internal`), manifest sekretów (`anthropic_api_key`) | wdrożenie, klucz API, limity wydatków i wyłącznik dostępu do modeli dla operatora |
| powiadomienia (temat „Powiadomienia w ekosystemie Nexus”) | agent → powiadomienia | `agent.run.completed`, `agent.run.failed`, `agent.interaction.requested` | powiadomienia o końcu pracy i prośbach o zatwierdzenie |

### 1.4 Co przejmuje z obecnych projektów

| Projekt | Co przechodzi | Rodzaj |
|---|---|---|
| Nexus AI (`backend/nexus/agent`, `worker.py`, `kolejka_zadan.py`, `mcp_server.py`, `events.py`, `api/runs.py`, `api/conversations.py`, `tools/` — 71 narzędzi, `programy_serwera.py`, `pochodzenie.py`, `model_krotki.py`, `pulpit.py`, `oczekujace.py`, `dopiski.py`, `zaznaczenia.py`) | silnik bez części wywołującej Claude, piaskownica, most MCP, wykonywanie przebiegów i zadań, rejestr narzędzi, przekaźnik komputera | przenieść z historią (`git filter-repo`), wydzielić narzędzia do pakietów usług; kod wywołujący Claude Code CLI (`agent/konta.py`, uruchamianie CLI i parser `stream-json` w `agent/runner.py`, `model_krotki.py`, wywołanie `claude -p` w `tworczy/tlumaczenie.py`, `doctor.py` `check_claude_cli`, `kontrole/konfiguracja_cli.py`, `deploy/claude/`, `deploy/zapisz-token.sh`, `backend/tests/fake_claude.py`) nie jest przenoszony — odpowiedniki pisane od nowa na Claude Agent SDK (rozdziały „Dostęp do modeli: Claude Agent SDK, klucz API i limity wydatków” i „Migracja kodu”) |
| Nexus AI `frontend/src/shell/sse.ts`, `useChat.ts`, `turnDisplay.ts`, `components/Turns.tsx`, `Composer.tsx`, `Markdown.tsx`, `_tworczy/ChatPanel.tsx` | pakiety `@nexus/sse-client`, `@nexus/agent-conversation`, `@nexus/agent-embed` | wydzielić |
| Nexus Mail `nexus-mail-copilot` | wzorzec „treść poczty wyłącznie jako dane” | wygasić |
| Nexus One `nexus-copilot`, łatka panelu asystenta (`0005-…`) | panel boczny przechodzi na `/api/agent/v1` | wygasić proxy, zmienić łatkę (plan `one`) |

### 1.5 Stan wyjściowy i źródła ustaleń

Źródła odczytane (Nexus AI, `main` `1166b63a`, tylko odczyt): `backend/nexus/agent/runner.py`, `konta.py`, `piaskownica.py`, `most_mcp.py`, `proxy_sieci.py`, `polecenia.py`, `prompt.py`, `przestrzenie.py`, `sesje_kodu.py`, `tryby/` (`code.md`, `research.md`, `strona.md`); `backend/nexus/worker.py`, `kolejka_zadan.py`, `mcp_server.py`, `events.py`, `programy_serwera.py`, `config.py`, `db.py` (modele `Conversation`, `Message`, `Run`, `RunEvent`, `ToolCall`); `backend/nexus/api/runs.py`, `api/conversations.py`, `api/modules/terminal.py`; `backend/nexus/tools/__init__.py`, `base.py`, `common.py`, `programy.py` i nagłówki wszystkich 24 modułów narzędzi; `backend/nexus/oidc/klienci.py`, `oidc/usluga.py`; `backend/nexus/platnosci/kredyty.py` (sygnatury); `deploy/systemd/szablony/danaco-nexus-worker.service.szablon`; `deploy/wydania/` (wykaz skryptów); `backend/tests/` (wykaz)

Ustalenia faktyczne, które korygują dane wejściowe:
- Rejestr narzędzi liczy **71** narzędzia (nie 70): 71 rejestracji `@registry.register` w 24 modułach `backend/nexus/tools/*.py`; 14 z nich jest ukrytych przed agentem (`UKRYTE_PRZED_AGENTEM` w `tools/__init__.py`), agent widzi 57.
- Jednostki przejściowe systemd (`systemd-run --user --scope` z `MemoryMax`, `CPUQuota`, `TasksMax`) stosuje dziś wyłącznie terminal modułu Kod (`api/modules/terminal.py:353-371`). Proces CLI agenta i `run_program` działają w `bwrap` bez własnej jednostki; limit zasobów daje im tylko jednostka procesu roboczego (`MemoryMax=40%`, `OOMPolicy=continue`, `TasksMax=4096` w szablonie `danaco-nexus-worker.service.szablon`). Jednostki przejściowe dla przebiegów i zadań są w tym planie do zbudowania.
- Atrapa Claude Code CLI istnieje (`backend/tests/fake_claude.py` wypisuje zdarzenia `stream-json`, uruchamia prawdziwy serwer MCP), ale nie przechodzi do `nexus-agent`, bo udaje proces CLI; z niej pochodzi wyłącznie lista scenariuszy dla atrapy Agent SDK (rozdział „Model testowy E2E (przedsionek)”): `tool`, `agents`, `text`, `sleep`, `auth`, `hang`, `zuzycie`, `tlo`, `crash`, `dopisek`, `limit`, `przegladarka-gosc` .
- Działania nieodwracalne agenta czekają dziś w tabeli `biuro_oczekujace` (`models/biuro.py`, `kind` ∈ {`mail`, `kalendarz_usun`}, `status` ∈ {`pending`, `done`, `cancelled`, `failed`}); to źródło próśb o zatwierdzenie w tabeli `agent.interactions` z `kind='approval'` (`solutions/13-r13.md`, decyzja „Działania nieodwracalne agenta: `agent.interactions` `kind='approval'`, wpisy `interaction.approved`/`.rejected`”, rozdział „Wpływ na aplikacje i usługi”).
- Panel asystenta Nexus One (łatka `0005-nexus-assistant-side-panel.patch`) nadal woła API `nexus-copilot` (`/v1/assistant/conversations` pod `nexus_assistant_url = "https://assistant.nexus-one.danaco.pl"` w `config.gni`), choć kontrakt `integracja-nexus.md` rozdz. 4.3 i 7 przenosi asystenta na `/api/conversations` i `/api/runs` Nexusa, a te już przyjmują `kontekst_strony` (`api/conversations.py:84-89`, `ZRODLO_NEXUS_ONE`).

---

## 2. Repozytorium i moduły


Repozytorium `nexus-agent` (GitHub `DanacoGroup`), Python 3.12 / FastAPI dla usług, TypeScript dla pakietu osadzenia.

```
nexus-agent/
├── pyproject.toml                    # pakiet nexus_agent; skrypty: nexus-agent-api, nexus-agent-worker, nexus-agent-tool-server;
│                                     # grupy punktów wejścia czytane z pakietów składników: nexus_agent.tools, nexus_agent.modes, nexus_agent.routers
├── apps/api/src/nexus_agent/
│   ├── api/
│   │   ├── app.py                    # FastAPI /api/agent/v1, /health/live, /health/ready (port HTTP); /api/agent/v1/internal, /metrics (port wewnętrzny)
│   │   ├── interactions.py           # prośby do użytkownika (agent.interactions): selection, question, choice, approval (z oczekujace.py)
│   │   ├── modes.py                  # nowe: GET /modes (rejestr trybów)
│   │   ├── privacy.py                # nowe: kontrakt prywatności (stop-runs, usunięcie danych, część eksportu)
│   │   ├── auth.py                   # weryfikacja tokenu OIDC (JWKS nexus-identity), zakres nexus.agent, kontrola planu 402
│   │   ├── conversations.py          # z backend/nexus/api/conversations.py
│   │   ├── runs.py                   # z backend/nexus/api/runs.py (SSE, anulowanie, dopiski)
│   │   ├── tasks.py                  # nowe: zadania w tle z polem kind
│   │   ├── programs.py               # nowe: katalog programów serwera dla usług
│   │   ├── tools.py                  # nowe: katalog narzędzi widocznych dla agenta
│   │   ├── commands.py               # z GET /api/polecenia (polecenia „/”)
│   │   ├── extension_points.py       # nowe: katalog punktów rozszerzeń
│   │   └── operator.py               # nowe: dostęp do modeli dla operatora — limity wydatków, wyłącznik, zużycie (RBAC z nexus-platform)
│   ├── engine/
│   │   ├── runner.py                 # z agent/runner.py bez uruchamiania CLI; moduły sdk_options (ClaudeAgentOptions z trybu i profilu), message_mapper (komunikaty SDK → SSE), run_state
│   │   ├── model_access.py           # nowe: klucz API z LoadCredential, limity wydatków, budżet przebiegu, rozliczenie zużycia (agent.model_usage), obsługa błędów API
│   │   ├── prompt.py                 # z agent/prompt.py (tożsamość „Agent Nexus”)
│   │   ├── modes/                    # rejestr trybów (rozdział „Tryby przebiegu — zamknięty rejestr z trybami dostarczanymi przez usługi”): tryby rdzenia z agent/tryby/*.md (chat, research, code, site) + tryby z pakietów usług
│   │   ├── commands.py               # z agent/polecenia.py
│   │   ├── subagents.py              # z runner.agent_definitions + profil wersji agenta z nexus-agents
│   │   ├── memory_client.py          # nowe: GET /api/memory/v1/internal/grants/check przed POST /runs, GET /api/memory/v1/context, /grant-requests, raport /api/memory/v1/internal/access-log
│   │   ├── token_exchange.py         # nowe: wymiana RFC 8693 w nexus-identity (tokeny aud=nexus-memory i delegowane nexus.<app>.read|write; decyzję podejmuje Memory w /grants/authorize)
│   │   ├── agent_sessions.py         # nowe: zapis bieżący sesji Agent SDK lokalnie (CLAUDE_CONFIG_DIR konta klienta); migawka tar.zst po turze → POST /api/memory/v1/internal/agent-sessions/{id}/snapshots; odtworzenie z migawki
│   │   ├── completion.py             # nowe (zastępuje model_krotki.py): ToolContext.complete — Messages API przez bibliotekę anthropic, bez narzędzi i bez sesji (`architektura-ai.md`, wymaganie „wywołanie modelu z narzędzia (ToolContext.complete)”)
│   │   └── code_sessions.py          # z agent/sesje_kodu.py i przestrzenie.py (wykonanie; projekty w nexus-workspace)
│   ├── sandbox/
│   │   ├── bwrap.py                  # z agent/piaskownica.py
│   │   ├── seccomp.py                # nowe: program BPF (wymaganie „filtr seccomp” z `solutions/13-r13.md`), przekazywany przez bwrap --seccomp <fd>
│   │   ├── network_proxy.py          # z agent/proxy_sieci.py
│   │   ├── model_gateway.py          # nowe: proxy modelu na łączu proxy — podmiana tokenu przebiegu na klucz API, kontrola limitów wydatków, tylko api.anthropic.com
│   │   ├── mcp_bridge.py             # z agent/most_mcp.py (4 połączenia, 32 uruchomienia na przebieg)
│   │   ├── transient_units.py        # nowe: systemd-run --scope w nexus-agent-runs.slice na przebieg i zadanie
│   │   └── provenance.py             # z pochodzenie.py: znacznik IPTC trainedAlgorithmicMedia (etap 2: C2PA) na wynikach kroków generatywnych
│   ├── execution/
│   │   ├── worker.py                 # z backend/nexus/worker.py (tylko praca agenta; pętle poczty, Stripe i sprzątania kont odchodzą)
│   │   ├── start.py                  # natychmiastowy start przebiegu i zadania (blokada rozmowy, bez kolejki i priorytetów)
│   │   └── jobs/                     # nowe: JobRequest/JobSpec (rozdział „`JobRequest` i `JobSpec` (wiele kroków programów)”), walidacja z listą dozwoloną, wykonawca kroków programów, wagi procesora
│   ├── tools/
│   │   ├── base.py                   # z tools/base.py (owner_id obowiązkowy)
│   │   ├── registry.py               # rejestr + ładowanie pakietów narzędzi składników (punkt wejścia nexus_agent.tools)
│   │   ├── server.py                 # z mcp_server.py
│   │   ├── core/                     # narzędzia rdzenia: archive, programy, srodowisko, zaznaczanie, pc (przekaźnik komputera użytkownika z pulpit.py), web_fetch (pobieranie stron przez proxy sieci); środowisko wykonania przeglądarki serwerowej dla pakietu `agents`
│   │   └── connectors/               # konektory danych aplikacji Free: mail, calendar, contacts, cloud, photos, chat, search, password (tylko udziały agent-shares), wallet (tylko odczyt)
│   ├── programs/catalog.py           # z programy_serwera.py, sciezki_programow.py
│   ├── programs/model_licenses.py    # nowe: odczyt modele.yaml, kontrola sumy SHA-256 wag przed krokiem z klasą model (`solutions/13-r13.md`, rozdział „Licencje modeli i oznaczanie”)
│   ├── billing.py                    # klient nexus-billing (rezerwacja kredytów, raport zużycia)
│   ├── events.py                     # z events.py + wydawca zdarzeń agent.* (outbox → szyna zdarzeń z tematu „Wspólne dane i synchronizacja”) + konsumenci billing.*, identity.*, memory.*
│   └── db/                           # modele i migracje Alembic schematu agent
├── packages/sandbox/                 # koło nexus_agent_sandbox: bwrap.command(), network_proxy, seccomp, transient_units — biblioteka dla nexus-workspace (terminal, polecenia, klon, git; `architektura-workspace.md`, decyzja „operacje kodu w procesach nexus-workspace przez nexus_agent_sandbox”)
│                                     # kod źródłowy jeden: apps/api/src/nexus_agent/sandbox/ budowany też jako to koło
├── packages/agent-client/                       # pakiety npm dla klientów usług (rozdział „Pakiety klienckie `clients/js`”)
│   ├── sse-client/                   # @nexus/sse-client — z frontend/src/shell/sse.ts (fetch z Authorization, Last-Event-ID, ponowienia)
│   └── agent-conversation/           # @nexus/agent-conversation — komponenty rozmowy z Turns.tsx, Composer.tsx, KartaZaznaczenia.tsx, ZaznaczanieObrazu.tsx, turnDisplay.ts, useChat.ts
├── packages/agent-embed/                            # pakiet @nexus/agent-embed (React + Lit): panel rozmowy osadzany w usługach Premium; w aplikacjach Free wynik działania pokazuje panel wyników powłoki nexus-design (`architektura-nexus.md`, załącznik „Punkty rozszerzeń Premium”)
├── extensions.json                   # rejestracja działań Agenta Nexus w punktach rozszerzeń aplikacji Free (`architektura-nexus.md`, załącznik „Punkty rozszerzeń Premium”)
├── packages/fake-sdk/                # atrapa Agent SDK: transport SDK z nagranymi komunikatami i klient HTTP biblioteki anthropic z nagraniami (rozdział „Model testowy E2E (przedsionek)”), osobne koło nexus_agent_fake_sdk
├── modele.yaml                       # rejestr licencji wag i programów generatywnych (`solutions/13-r13.md`, wymagania „jeden rejestr `nexus-agent/modele.yaml`” i „oznaczanie: IPTC `DigitalSourceType=trainedAlgorithmicMedia`”)
├── tools/sprawdz-licencje-modeli.py # kontrola jakości CI: szablony usług tylko z commercial_ok=true (`solutions/13-r13.md`, wymagania „szablon usługi Premium tylko z wagami i programami `commercial_ok=true`” i „nowe wpisy `commercial_ok=false` do przeglądu”)
├── deploy/systemd/                   # szablony danaco-nexus-agent, danaco-nexus-agent-worker (+ przedsionek), nexus-agent-runs.slice
└── tests/                            # testy przeniesione z backend/tests + tests/piaskownica (wymagania dla piaskownicy z `solutions/13-r13.md`) + E2E przebiegu
```

Procesy na serwerze: `danaco-nexus-agent` (uvicorn, API i SSE), `danaco-nexus-agent-worker` (start przebiegów i zadań od razu po przyjęciu; bez stałej liczby miejsc — dzisiejsze `worker_concurrency` = 24 znika), na każdy przebieg klient Claude Agent SDK w procesie roboczym, proces wykonawczy SDK w piaskownicy i proces serwera narzędzi poza nią (most MCP), na każde zadanie w tle (rozdział „Zadania w tle i programy serwera”) proces w piaskownicy. Konto usługi `nexus-agent`; procesy wewnątrz piaskownicy — konto `nexus-sandbox` (wymaganie „osobne konto piaskownicy”, rozdział „Piaskownica bwrap, proxy sieci i most MCP”).

## 3. Silnik przebiegu (stan dzisiejszy i docelowy)


Stan dzisiejszy (`agent/runner.py`):
- `AgentRunner.execute` (`runner.py:1355-1565`) zbiera wiadomości przebiegu, przepuszcza je przez polecenia „/” (`polecenia.rozpoznaj`), wybiera tryb (`MODES = ("chat", "research", "code", "strona")`), liczy limit czasu (`run_timeout_minutes`: 24 h, tryb badań 360 min, krótszy dla konta próbnego), uruchamia CLI na kontach (`_run_cli_na_kontach`), zamyka przebieg, nalicza kredyty (`kredyty.koszt_przebiegu` + `kredyty.obciaz` na koncie rozliczeniowym z `konto_rozliczeniowe`) i emituje zdarzenie końcowe.
- CLI uruchamiane z białą listą narzędzi (`ALLOWED_TOOLS = ["mcp__nexus", "ToolSearch"]`), jawnym zakazem narzędzi wbudowanych (`DISALLOWED_TOOLS`), bez ustawień z plików (`--setting-sources ""`), w trybie Kod z `CODE_TOOLS` i zakazami `CODE_BASH_DENY`.
- Sesja CLI rozmowy wznawiana po `Conversation.claude_session_id`; gdy zapis sesji zniknął — streszczenie 16 ostatnich wiadomości (`_history_digest`) i zdarzenie `notice`.
- Dopiski w czasie pracy wchodzą na wejście CLI (`_dostarczaj_dopiski`, co 1 s), nieodebrane przechodzą do następnego przebiegu (`dopiski.przenies_nieodebrane`).
- Strażnik zatrzymuje przebieg przy braku kredytów, górnej granicy planu (`pulap`) albo bezczynności (`run_idle_s` = 6 h).

Docelowo silnik wywołuje model przez bibliotekę Claude Agent SDK (Python, `claude-agent-sdk`) w procesie roboczym — jeden `ClaudeSDKClient` na przebieg — i zachowuje funkcje dzisiejszego runnera bez uruchamiania Claude Code CLI: narzędzia z białej listy jak dziś (`allowed_tools` = `mcp__nexus`, `ToolSearch`; pozostałe narzędzia wbudowane SDK zablokowane przez `disallowed_tools`, w trybie `code` zestaw `CODE_TOOLS` z `ModeSpec`), bez ustawień z plików (`setting_sources=[]`), serwer narzędzi Nexusa jako serwer MCP w `mcp_servers` (most MCP, rozdział „Piaskownica bwrap, proxy sieci i most MCP”), wznowienie rozmowy przez `resume=<sdk_session_id>`, dopiski przez wejście strumieniowe klienta (`query()` w trakcie przebiegu), anulowanie przez `interrupt()`, limity `max_turns` i `max_budget_usd` (rozdział „Dostęp do modeli: Claude Agent SDK, klucz API i limity wydatków”), wysiłek z `ModeSpec.effort`, podagenci przez `agents`; zdarzenia SSE powstają z typowanych komunikatów SDK (`AssistantMessage`, `UserMessage`, `SystemMessage`, `ResultMessage`, `RateLimitEvent`) zamiast z parsera `stream-json`. Zmiany funkcjonalne względem dziś: (1) wejście przebiegu rozszerzone o `source_app`, `context_refs[]` i `parent_run_id`; (2) przed wywołaniem SDK dwa bloki danych w ogranicznikach z losowym znacznikiem: kontekst **pamięci** z `nexus-memory` (`GET /api/memory/v1/context`, `architektura-memory.md`, decyzja „Agent woła `GET /api/memory/v1/context` przy starcie każdego przebiegu”) i obiekty **aplikacji** z `context_refs` pobrane konektorami `nexus-agent` tokenem delegowanym (rozdział „Start przebiegu — kolejność wywołań”); konektory pobierają dalsze obiekty w trakcie przebiegu (wzorzec z `nexus-mail-copilot`: treść poczty wyłącznie jako dane); (3) rozliczenie i wznowienia w segmentach (rozdział „Kontrakt API Agenta dla usług Premium”, naprawa audytu); (4) każdy przebieg w jednostce przejściowej systemd (rozdział „Piaskownica bwrap, proxy sieci i most MCP”); (5) limity wydatków i rozliczenie zużycia modelu na użytkownika i aplikację (rozdział „Dostęp do modeli: Claude Agent SDK, klucz API i limity wydatków”).

### 3.1 Tryby przebiegu — zamknięty rejestr z trybami dostarczanymi przez usługi

Dziś tryb to zamknięta krotka `MODES = ("chat", "research", "code", "strona")` (`runner.py:145`) i plik instrukcji `tryby/<tryb>.md` (`runner.py:275-279`); wysiłek modelu na tryb daje `claude_effort_tryby` (`runner.py:479-486`), głos ma pierwszeństwo przed trybem. Docelowo tryb jest wpisem rejestru `engine/modes/` o kształcie `ModeSpec`:

| Pole `ModeSpec` | Znaczenie |
|---|---|
| `name` | identyfikator `snake_case` (wartość pola `mode` w `POST /runs`) |
| `owner` | składnik, który utrzymuje treść instrukcji |
| `instruction` | ścieżka pliku Markdown w pakiecie właściciela (dołączany do promptu systemowego jak dziś `tryby/<tryb>.md`) |
| `tools` | `all` (narzędzia widoczne dla agenta), lista nazw (podzbiór) albo `none` (przebieg bez narzędzi — puste `allowed_tools` i `mcp_servers`) |
| `effort` | wysiłek modelu (zastępuje wpis w `claude_effort_tryby`) |
| `timeout_s` | górny limit czasu przebiegu w trybie (przecinany z limitem planu) |
| `source_apps` | lista `source_app`, z których tryb wolno wywołać (`*` — wszystkie) |
| `version` | liczba całkowita; zmiana instrukcji = nowa wersja, przebieg zapisuje `mode_version` |

Mechanizm: tryby rdzenia leżą w `nexus-agent`; tryby usług dostarcza pakiet narzędzi usługi przez punkt wejścia `nexus_agent.modes` (ten sam pakiet `nexus_<id>_agent_tools`, który daje narzędzia). Rejestr jest **zamknięty w chwili budowy**: obowiązuje zestaw z pakietów przypiętych w budowie głównej; nieznany `mode` → 422 `walidacja` (`code` = `unknown_mode`), tryb niedozwolony dla `source_app` → 422 `walidacja` (`code` = `mode_not_allowed`). Kolizja nazw trybów między pakietami przerywa start (`/health/ready` 503), tak jak kolizja nazw narzędzi.

| Tryb | Właściciel instrukcji (repozytorium, plik) | Narzędzia | Wywołujący | Źródło dziś |
|---|---|---|---|---|
| `chat` | `nexus-agent` (bez instrukcji dodatkowej) | `all` | wszyscy | `MODES` |
| `research` | `nexus-ai` (`nexus_ai_tools/modes/research.md`) | `all` | `ai`, `agents` | `tryby/research.md` |
| `code` | `nexus-workspace` (`code/mode_code.md`) | `all` + `CODE_TOOLS` (narzędzia wbudowane SDK w piaskownicy) | `workspace` | `tryby/code.md`, `runner.CODE_TOOLS` |
| `site` | `nexus-builder` (`packages/agent-tools/mode_site.md`) | `all` | `builder`, `ai` | `tryby/strona.md` |
| `documents` | `nexus-ai` (`nexus_ai_tools/modes/documents.md`) | `knowledge_read`, `search_documents`, `inspect_files`, `view_pages`, `extract_text` | `ai` | nowe (`architektura-ai.md`: rozmowa z dokumentami) |
| `translate` | `nexus-ai` (`nexus_ai_tools/modes/translate.md`) | `none` | `ai` | `tworczy/tlumaczenie.py` (`claude -p` bez narzędzi) |
| `studio_logo` | `nexus-studio` (`logo/instrukcja.md`) | `studio_render`, `studio_assets`, `icon_find` | `studio` | `prompt.py` w. 102–137 |
| `studio_image` | `nexus-studio` (`logo/instrukcja_obrazu.md`) | `studio_render`, `studio_assets` | `studio` | `prompt.py` w. 102–137 |

Głos nie jest trybem: `architektura-ai.md` wysyła `mode: "voice"`, a dzisiejszy kod traktuje głos jako cechę wiadomości z pierwszeństwem wysiłku (`runner.py:479`). Rozstrzygnięcie: pole `voice: true` w `POST /runs` (z dowolnym trybem dozwolonym dla `source_app`); `mode="voice"` jest odrzucany `422 unknown_mode` po okresie przejścia (do kroku „Przełączenie produkcji” przyjmowany jako `chat` + `voice=true`). Nazwa trybu stron: **`site`** (zgodnie z `architektura-agents.md`, decyzją „Tryb `strona` przemianowany na `site` po obu stronach”, i konwencją nazw z `architektura-nexus.md`); `strona` przyjmowane jako alias do kroku „Przełączenie produkcji”, w migracji danych `conversations.mode='strona'` → `site`.

### 3.2 Start przebiegu — kolejność wywołań

| Krok | Działanie | Wywołanie | Błąd |
|---|---|---|---|
| 1 | przyjęcie `POST /runs`: walidacja wejścia, trybu, profilu agenta (gdy `agent_definition_id`) | `GET /api/agents/v1/internal/profiles?refs=<agent_definition_id>[@<agent_version_id>]&user_id=&run_id=` (`architektura-agents.md`, rozdział „Przekazanie profilu do `nexus-agent`”) | pozycja w `denied[]` → 422 `walidacja` (`code` = `agent_not_available`) z `reason`; `nexus-agents` niedostępne → `failed` `agents_unavailable`; model nie ruszył, więc zużycie = 0 |
| 1a | sprawdzenie zgód przed przyjęciem (`architektura-memory.md`, ustalenie „sprawdzenie zgód /grants/check przed przyjęciem przebiegu”, **przyjęte**) | `GET /api/memory/v1/internal/grants/check?user_id=&scopes[]=&refs[]=` dla zakresów wymaganych przez tryb lub punkt rozszerzenia (`ModeSpec`, manifest punktu, pole `scopes[]` z rozdziału „Katalog działań Agenta w aplikacjach Free”) i dla `context_refs` aplikacji Free; odpowiedź w pamięci podręcznej 60 s, unieważnianej zdarzeniami `memory.grant.*` | `missing_scopes` niepuste → 403 `wymagana-zgoda` z `scopes`, `consent_url` bez zapisu przebiegu; odwołania jawne na `.read` nie wymagają zgody stałej (`architektura-memory.md`, decyzja „Odwołanie jawne z punktu rozszerzenia (`context_refs`) jest jednorazową zgodą na odczyt wskazanych obiektów”); `nexus-memory` niedostępne → 503 `usluga-niedostepna` (`dependency` = `memory`) tylko wtedy, gdy przebieg wymaga zakresu `nexus.<app>.*`, w przeciwnym razie przyjęcie bez sprawdzenia |
| 2 | rezerwacja kredytów (pułap pracy; pokrycie każdego wywołania API sprawdza proxy modelu, rozdział „Dostęp do modeli: Claude Agent SDK, klucz API i limity wydatków”) | jedna rezerwacja `POST /api/billing/v1/internal/credit-reservations` w `nexus-billing` (`architektura-nexus.md`, rozdział „Kredyty (kontrakt dla warstwy 3)”; rozdział „Raportowanie zużycia kredytów do `nexus-billing`”) | 402 `brak-kredytow` z propozycją wyższego planu |
| 3 | zapis `agent.runs` (`starting`), `agent.event_outbox` (`agent.run.accepted`) w jednej transakcji; powiadomienie procesu roboczego (`NOTIFY`) | — | — |
| 4 | natychmiastowy start przez proces roboczy (≤ 1 s od przyjęcia, bez kolejki), kontrola wyłącznika i limitów wydatków (globalny, `source_app`, użytkownik; rozdział „Dostęp do modeli: Claude Agent SDK, klucz API i limity wydatków”), wyliczenie `max_budget_usd` | — | brak pamięci serwera → `failed` z `end_reason=capacity`; wyczerpany limit wydatków → `failed` z `end_reason=spend_limit`; wyłącznik operatora → `failed` z `end_reason=model_paused`; we wszystkich trzech przypadkach praca nie ruszyła (zużycie = 0), komunikat „Nie udało się uruchomić zadania. Spróbuj ponownie później.” (bez wskazywania przyczyny klientowi) i alert operatora (rozdziały „Dostęp do modeli: Claude Agent SDK, klucz API i limity wydatków” i „Start bez kolejki i pojemność serwera (decyzja właściciela 04.10.2026)”) |
| 5 | zapis bieżący sesji Agent SDK rozmowy — **lokalnie** w katalogu danych `nexus-agent` (katalog konfiguracji Agent SDK konta klienta `<dane>/sesje-sdk/k<hex>/`, ustawiany jako `CLAUDE_CONFIG_DIR`; zapis `projects/<katalog projektu>/<sdk_session_id>.jsonl` + katalog `<sdk_session_id>/`, montowany w piaskownicy jak dziś); bez wypożyczania i bez dzierżawy | brak lub uszkodzenie pliku lokalnego (np. po przeniesieniu na inny serwer) → odtworzenie z ostatniej migawki: `GET /api/memory/v1/internal/agent-sessions/{sdk_session_id}/snapshots` → `GET …/snapshots/{snapshot_id}/content` (strumień `tar.zst`, nagłówek `X-Content-SHA256`) → rozpakowanie do katalogu sesji konta | brak migawki (404) albo niezgodna suma → streszczenie historii (`_history_digest`) i SSE `notice` `history_digest`; blokada rozmowy (unikalny indeks `running`) wyklucza równoległy zapis; nowa wiadomość w trwającej rozmowie dołącza jako dopisek |
| 6 | kontekst pamięci i obiekty aplikacji | (a) token `aud=nexus-memory` z wymiany w `nexus-identity` (rozdział „Zasady wspólne”); `GET /api/memory/v1/context?run_id&conversation_id&source_app&workspace_id&ref&q&budget_chars=12000` (rozstrzygnięcie „Granica Agent / Memory”) — parametry `ref` = elementy `context_refs` z `app="memory"` w postaci `nexus:memory:<type>:<id>`; (b) obiekty aplikacji Free z `context_refs` pobierają konektory tokenem delegowanym `grant_kind=explicit_ref` (rozdział „Zasady wspólne”), łącznie ≤ 12 000 znaków; oba bloki trafiają do wejścia przebiegu SDK w ograniczniku z losowym znacznikiem | `denied_refs` z `/context` albo odmowa wymiany tokenu → SSE `context.denied` (karta prośby o zgodę); błąd `nexus-memory` → przebieg rusza bez kontekstu pamięci z SSE `notice` (`memory_unavailable`) |
| 7 | start klienta Agent SDK; proces wykonawczy SDK w piaskownicy w jednostce przejściowej, ruch do API przez proxy modelu | rozdziały „Dostęp do modeli: Claude Agent SDK, klucz API i limity wydatków” i „Piaskownica bwrap, proxy sieci i most MCP” | brak piaskownicy → `failed` `sandbox_unavailable`; model nie został wywołany, zużycie = 0 |
| 8 | po zakończonym przebiegu (rozmowa nie incognito) | migawka: spakowanie `<id>.jsonl` + `<id>/` do `tar.zst` (zstd 6), wpis `agent.event_outbox` (`stream=memory.agent_session_snapshot`), wysyłka `POST /api/memory/v1/internal/agent-sessions/{sdk_session_id}/snapshots?user_id=&conversation_id=&run_id=&reason=turn_end` z nagłówkiem `X-Content-SHA256` (pierwsza migawka rejestruje sesję w Memory; ta sama suma → 200 bez nowej migawki); raport użycia tokenów delegowanych: `POST /api/memory/v1/internal/access-log` (paczka ≤ 500 wpisów) | błąd wysyłki → ponowienie z outboksu wykładniczo; przebieg nie czeka na migawkę; zapis lokalny pozostaje źródłem prawdy |
| 9 | koniec przebiegu | zapis `agent.model_usage` z `ResultMessage` (tokeny i koszt na model), raport zużycia (rozdział „Raportowanie zużycia kredytów do `nexus-billing`”), zwolnienie rezerwacji kredytów, `agent.run.completed` | — |

Rozmowa incognito: sesja Agent SDK bez migawek (krok 8 pomijany), zapis lokalny kasowany po bezczynności jak dziś (`incognito.sprzataj_bezczynne`); `/context` dostaje `incognito=true` i nie zapisuje dziennika rozmowy. Cofnięcie rozmowy do wcześniejszej tury (`architektura-memory.md`, ustalenie „migawki sesji po przebiegu”): `POST /api/agent/v1/conversations/{conversation_id}/restore {snapshot_id}` — `nexus-agent` wysyła najpierw migawkę `reason=before_restore`, potem pobiera wskazaną migawkę i podmienia zapis lokalny; trasa odrzuca 409, gdy w rozmowie trwa przebieg. Rozmowa zatrzymana z braku kredytów: po 24 h (`sesja_po_kredytach_h`) kasowanie zapisu lokalnego i `DELETE /api/memory/v1/internal/agent-sessions/{sdk_session_id}`.

## 4. Dostęp do modeli: Claude Agent SDK, klucz API i limity wydatków


Agent Nexus wywołuje modele Claude wyłącznie przez bibliotekę Claude Agent SDK (przebiegi) i bibliotekę `anthropic` (Messages API, `ToolContext.complete`, rozdział „Wywołanie modelu z narzędzia — `ToolContext.complete`”), rozliczane kluczem API Anthropic (`architektura-nexus.md`, rozstrzygnięcie „Dostęp do modeli Claude”). Claude Code CLI, `claude -p`, konta subskrypcyjne, pula i rotacja kont oraz logowanie OAuth do Claude nie występują w produkcie.

| Element | Stan dzisiejszy (kod) | Docelowo |
|---|---|---|
| Biblioteka | proces `claude` z `/danaco-nexus/danaco-services/claude-code` uruchamiany przez `runner.py` z `stream-json` na wejściu i wyjściu, konfiguracja `deploy/claude/` | pakiet Pythona `claude-agent-sdk` przypięty w `uv.lock` (wersja sprawdzona przy opracowaniu: 0.2.163) i `anthropic`; `ClaudeSDKClient(options, transport)` na przebieg w procesie roboczym, `ClaudeAgentOptions` budowane z `ModeSpec`, profilu agenta i limitów; biblioteka sama uruchamia i nadzoruje swój proces wykonawczy dołączony do koła (start w piaskownicy przez opcję ścieżki procesu `cli_path` wskazującą opakowanie `bwrap`, rozdział „Piaskownica bwrap, proxy sieci i most MCP”); usługa nie instaluje i nie wywołuje Claude Code CLI; podniesienie wersji SDK tylko przez PR z testem kontraktu komunikatów (rozdział „Model testowy E2E (przedsionek)”) |
| Klucz API | brak; tokeny OAuth kont subskrypcyjnych w `<profil>/oauth-tokeny/<nazwa>` (`konta.py:26`, `deploy/zapisz-token.sh`) | sekret `anthropic_api_key` w manifeście sekretów składnika (`serwer/sekrety.py zaloz\|rotuj\|sprawdz agent-nexus anthropic_api_key`), plik `/etc/danaco/nexus-home/<środowisko>/agent-nexus/secrets/anthropic_api_key` (0600), przekazywany jednostce procesu roboczego przez `LoadCredential`; osobny klucz na środowisko (produkcja, przedsionek ekosystemu, przedsionek składnika); nigdy w kodzie, bazie, dziennikach, zdarzeniach ani w piaskownicy; `/health/ready` i `doctor` sprawdzają obecność pliku bez odczytu wartości do dziennika |
| Przekazanie klucza | token potokiem do procesu CLI (`token_potokiem`) | jeden klucz API Anthropic Danaco dla wszystkich użytkowników; proces wykonawczy SDK działa w piaskownicy przebiegu i nie dostaje klucza: `ClaudeAgentOptions.env` ustawia `ANTHROPIC_BASE_URL` na proxy modelu na łączu proxy sieci przebiegu (`sandbox/model_gateway.py`) i `ANTHROPIC_API_KEY` na losowy token przebiegu ważny do jego końca; proxy sprawdza token, podmienia go na klucz z `$CREDENTIALS_DIRECTORY/anthropic_api_key`, sprawdza wyłącznik i limity wydatków przed każdym żądaniem, wykonuje kontrolę salda użytkownika przed wywołaniem (poniżej, „Rozliczenie wywołań”) i przekazuje żądanie po TLS wyłącznie do `api.anthropic.com`; `ToolContext.complete` woła Messages API z procesu roboczego poza piaskownicą |
| Limity wydatków | brak (limit narzuca plan konta subskrypcyjnego) | tabela `agent.model_spend_limits`: limit **globalny**, **na aplikację** (`source_app`, dla zadań `billing.service`) i **na użytkownika**, każdy w USD na dobę i na miesiąc kalendarzowy; globalny i na aplikację obowiązkowe — brak wpisu dla środowiska → `/health/ready` 503; wartości startowe w konfiguracji wydania, zmiana przez operatora (wpis `audit_log` `spend_limit.changed`); kontrola przed startem (rozdział „Start przebiegu — kolejność wywołań”, krok 4) i w proxy przed każdym żądaniem; w przebiegu `max_budget_usd` = najmniejsza reszta z trzech limitów, a wynik SDK `error_max_budget_usd` albo odmowa proxy kończy przebieg `failed` z `end_reason=spend_limit` i naliczeniem faktycznego zużycia (rozdział „Raportowanie zużycia kredytów do `nexus-billing`”); alert przy 80% limitu globalnego albo aplikacji |
| Rozliczenie zużycia | `usage` z wyniku CLI → `kredyty.koszt_przebiegu` (stały przelicznik kredytów na żetony) | wiersz `agent.model_usage` na segment przebiegu i na wywołanie `complete`: `user_id`, `org_id`, `source_app`, `billing_service`, `run_id` albo `task_id`, `segment_id`, `model`, żetony wejścia, wyjścia, odczytu i zapisu pamięci podręcznej, `cost_usd` — z `ResultMessage` (`usage`, `model_usage` z `costUSD` na model, `total_cost_usd`, `num_turns`) i z pola `usage` odpowiedzi Messages API; zapis dotyczy każdego wywołania API z osobna (wiersz ma `call_id` i `request_id` Anthropic); koszt dla użytkownika liczy `nexus-billing` z pól `usage` (nie z `cost_usd`, który służy limitom wydatków i kontroli zgodności) i zapisuje przy rozliczeniu wywołania (rozdział „Raportowanie zużycia kredytów do `nexus-billing`”), zbiorczo trasą `GET /api/agent/v1/internal/model-usage` (rozdział „Trasy REST”) |
| Błędy API | dopasowanie tekstu (`LIMIT_PATTERNS`, `AUTH_PATTERNS`, `konta.rodzaj_bledu`); audyt: wzorce `"/login"`, `"rate limit"` trafiają w zwykłą treść | wyłącznie pola strukturalne: `ResultMessage.is_error` z `api_error_status`, `RateLimitEvent`, wyjątki SDK (`ResultError`, `ProcessError`, `CLIConnectionError`) i typowane wyjątki biblioteki `anthropic` (`RateLimitError`, `AuthenticationError`, `APIStatusError`, `APIConnectionError`); tekst odpowiedzi modelu nie jest analizowany. 429 i 529: ponowienia wbudowane w biblioteki, potem wznowienie tej samej sesji SDK w nowym segmencie po przerwie 30 s, 2 min, 5 min (najwyżej 3 razy), dalej `failed` z `end_reason=model_api_error` i naliczeniem zużycia do chwili błędu; 401 i 403: `failed` `model_api_error`, alert krytyczny (klucz odrzucony) |
| Wyłącznik | brak | `POST /api/agent/v1/internal/model-access/pause` i `…/resume` (operator): po wyłączeniu nowe przebiegi i wywołania `complete` kończą się od razu `model_paused` (zużycie 0), trwające kończą bieżącą turę; wpisy `audit_log` `model_access.paused`, `model_access.resumed` |
| Izolacja klientów | katalog konfiguracji CLI na konto klienta `<profil>/konta/k<owner hex>` (`katalog_konfiguracji_konta`), zapisy sesji w `projects/k<hex>` (`CLAUDE_CODE_PROJECT_DIR_NAME`), w piaskownicy profil jako pusty `tmpfs` z podmontowanym wyłącznie katalogiem tego konta | katalog konfiguracji Agent SDK na konto klienta `<dane>/sesje-sdk/k<owner hex>/` (`CLAUDE_CONFIG_DIR` w `ClaudeAgentOptions.env`), w piaskownicy montowany wyłącznie katalog tego konta; ustawienia z plików wyłączone (`setting_sources=[]`); klucza API w piaskownicy nie ma |
| Limity współbieżności | wspólne miejsca procesu roboczego (`worker_concurrency`), plany „4–8 zadań naraz na konto” (`kolejka_zadan.py`) | **brak**: bez kolejki i bez stałej liczby miejsc; każdy przebieg i każde zadanie startuje od razu; plan nie ogranicza liczby przebiegów i zadań w toku (`architektura-nexus.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) — pracę ogranicza zakres kredytów, `credit_limit_per_run` przebiegu (rozdział „Trasy REST”) i limity wydatków; limity szybkości organizacji w API Anthropic dają 429 obsługiwane jak wyżej; pojemność serwera — rozdział „Start bez kolejki i pojemność serwera (decyzja właściciela 04.10.2026)” |
| Operator | brak | `GET /api/agent/v1/internal/model-access` (obecność klucza bez wartości, wersja SDK, limity i ich wykorzystanie, błędy API z 24 h), `PUT /api/agent/v1/internal/model-access/spend-limits`, `POST …/pause`, `POST …/resume` (zakres `nexus.agent.internal`, klient `nexus-platform-service` — panel operatora w `nexus-platform`) |

**Rozliczenie wywołań (wymaganie właściciela 06.10.2026; `architektura-platnosci.md`, rozdział „Rozliczenie wywołań API Anthropic (jeden klucz, koszt z `usage`, brak salda ujemnego)”).** Jedno konto i jeden klucz API obsługują wszystkich użytkowników; o tym, czyje jest wywołanie, decyduje token przebiegu sprawdzany przez proxy modelu. Każde żądanie do API — główne, wewnętrzne wywołania Agent SDK (np. model krótki, streszczanie kontekstu), podagentów i `ToolContext.complete` (ta ścieżka używa tej samej biblioteki kontroli, nie woła API bezpośrednio) — jest przypisane do użytkownika, który uruchomił czynność, i zapisane w jego rozliczeniu. Żądania bez ważnego tokenu przebiegu nie są przekazywane. Proxy dla każdego żądania:

| Krok | Działanie |
|---|---|
| 1 | odczyt modelu, `max_tokens`, narzędzi (w tym wyszukiwania w sieci z `max_uses`) i ustawień myślenia z treści żądania |
| 2 | `POST /v1/messages/count_tokens` dla tego samego żądania (model, `system`, `messages`, `tools`) kluczem Danaco → `input_tokens` |
| 3 | `POST /api/billing/v1/internal/credit-reservations/{reservation_id}/calls` `{model, input_tokens, requested_max_tokens, cache_write, web_search_max_uses}`; `402 brak-kredytow` (`reason=input_not_covered`), gdy saldo nie pokrywa wejścia i minimalnej odpowiedzi |
| 4a | odmowa: żądanie nie jest wysyłane do API (zero kosztu), SDK dostaje niepowtarzalną odpowiedź błędu w formacie błędów API, a proces roboczy kończy przebieg lub zadanie z `end_reason=credits` i komunikatem o braku kredytów |
| 4b | zgoda: proxy ustawia w żądaniu `max_tokens` = `allowed_max_tokens`, obniża budżet myślenia (gdy model go przyjmuje) i `max_uses` wyszukiwania do wartości dozwolonych, po czym wysyła żądanie |
| 5 | odczyt `usage` z odpowiedzi albo ze zdarzeń strumienia (`message_start`, `message_delta`) i `request-id`; `POST …/calls/{call_id}/settle` `{status, usage, model, request_id}` także przy przerwaniu, błędzie i odrzuceniu; zapis wiersza `agent.model_usage` |

Rozliczane jest wszystko, co Anthropic naliczył, w tym wywołania przerwane przez użytkownika, zerwane, z błędem i odrzucone. Wiele wywołań jednego użytkownika równolegle (podagenci) dzieli saldo przez blokady wywołań w `nexus-billing`, więc razem nie przekroczą salda. Limity wydatków (globalny, aplikacji, użytkownika w USD) pozostają dodatkową barierą; `max_budget_usd` przebiegu to mniejsza z reszty limitów i dostępnego salda ÷ marża.


## 5. Piaskownica bwrap, proxy sieci i most MCP


Stan dzisiejszy (`agent/piaskownica.py:823-958`, funkcja `polecenie`) — zostaje bez zmian merytorycznych:

| Warstwa | Ustawienie w kodzie |
|---|---|
| Przestrzenie nazw | `--unshare-all`, `--die-with-parent`, własne `/proc`, `/dev`, `tmpfs` na `/tmp` i `/run`, nazwa hosta `nexus` |
| Środowisko | `--clearenv`, do środka tylko `ZMIENNE_DOZWOLONE` (`PATH`, `HOME`, `LANG`, `LC_ALL`, `TERM`, `TMPDIR`, `TZ`, `USER`, `LOGNAME`) plus jawnie podane |
| System plików | `/usr` tylko do odczytu; z `/etc` wyłącznie wykaz `ETC_DOZWOLONE` (certyfikaty, kroje, DNS, `danaco/klucze`); `/danaco-nexus/danaco-programs` tylko do odczytu z plikami sekretów przykrytymi pustym plikiem (`pliki_sekretow`, wzorce `SEKRETY_NAZWY`, `.env`, `.npmrc` z logowaniem); do zapisu tylko katalog roboczy zadania, katalog projektu, katalog sesji Agent SDK konta |
| Sieć | pusta przestrzeń sieciowa; internet wyłącznie przez `proxy_sieci.Lacze` (gniazdo uniksowe, `CONNECT` i HTTP, tylko adresy `is_global`, porty `NEXUS_PROXY_PORTY` = 80, 443, odmowa dla adresów własnych serwera); `--share-net` tylko jako wyjście awaryjne `NEXUS_PIASKOWNICA_SIEC=host` |
| Zasoby | `prlimit --core=0:0`; poza tym limit jednostki procesu roboczego |
| Narzędzia Nexusa | serwer MCP poza piaskownicą, w piaskownicy przelotka Node łącząca stdio z gniazdem (`most_mcp.py`) |
| Brak piaskownicy | `BrakPiaskownicy` — proces wykonawczy nie startuje, przebieg kończy się z zużyciem 0 |

Zmiany docelowe (wymagania z audytu 06 jako kryteria ukończenia):

| Zmiana | Uzasadnienie (audyt 06) |
|---|---|
| Jednostka przejściowa na każdy przebieg: `systemd-run --user --scope --collect --slice=nexus-agent-runs.slice --unit=nexus-agent-run-<run_id>` z `MemoryMax`, `MemorySwapMax=0`, `CPUQuota`, `TasksMax`, `RuntimeMaxSec` z limitu planu; proces wykonawczy Agent SDK, przelotka i procesy mostu MCP w tym samym zakresie | „Most MCP nie ogranicza liczby połączeń” (WYSOKI); „Proces roboczy bez limitów zasobów” (WYSOKI); `solutions/13-r13.md` |
| Jednostka przejściowa na każde zadanie w tle (rozdział „Zadania w tle i programy serwera”): `nexus-agent-task-<task_id>` w tym samym plasterku, limity z `JobSpec.limits` przeciętymi z tabelą z rozdziału „Limity jednostek przejściowych (wartości startowe, konfiguracja `nexus-agent`; wszystkie w `nexus-agent-runs.slice`)” | jak wyżej; zadania usług nie mogą zabrać pamięci przebiegom |
| Plasterek `nexus-agent-runs.slice` (szablon w `deploy/systemd/`): limit sumaryczny `MemoryMax` = pamięć serwera − rezerwa usług (wartość z konfiguracji wydania), `TasksMax=16384`; wszystkie jednostki przebiegów i zadań wyłącznie w nim | `solutions/13-r13.md`, zagrożenie „wyczerpanie pamięci i procesów serwera przez przebieg” |
| Jedna nazwa jednostek: `nexus-agent-run-<run_id>` i `nexus-agent-task-<task_id>`; `solutions/13-r13.md` (`test_brak_sierot`) sprawdza wzorzec `nexus-agent-*` zamiast `nexus-run-*` | ujednolicenie z `solutions/13-r13.md` (rejestr decyzji, decyzja „Jedna nazwa jednostek przejściowych”) |
| Most MCP: semafor 4 połączeń na przebieg, najwyżej 32 uruchomienia serwera narzędzi na przebieg, odrzucanie nadmiarowych z wpisem w dzienniku, bezczynność połączenia 300 s | „Most MCP nie ogranicza liczby połączeń”; `solutions/13-r13.md` |
| Filtr wywołań systemowych (`sandbox/seccomp.py`): program BPF budowany przy starcie procesu roboczego (biblioteka `libseccomp`, wiązanie Pythona — dostępność pakietu do potwierdzenia na serwerze w kroku „Jednostki przejściowe przebiegów i zadań”), przekazywany przez `bwrap --seccomp <fd>`; `EPERM` dla `keyctl`, `add_key`, `request_key`, `bpf`, `perf_event_open`, `userfaultfd`, `kexec_load`, `init_module`, `finit_module`, `delete_module`, `open_by_handle_at`, `name_to_handle_at`; `ptrace` dozwolony (debuger trybu `code`) | `solutions/13-r13.md` |
| Osobne konto systemowe `nexus-sandbox` dla procesów wewnątrz piaskownicy (bez dostępu do plików konta `nexus-agent`); wariant wykonania: `systemd-run --uid=nexus-sandbox` dla zakresu i katalog roboczy z ACL dla obu kont; wykonalność na `bwrap` 0.11.1 potwierdzana prototypem; przy niewykonalności zostaje UID usługi z `InaccessiblePaths=` dla katalogów usługi w jednostce przejściowej (wariant zapasowy `solutions/13-r13.md`) | `solutions/13-r13.md`, decyzja `solutions/13-r13.md` nr 10 |
| Odmowa startu na produkcji bez piaskownicy i przy `NEXUS_PIASKOWNICA_SIEC=host`; kontrola `doctor piaskownica` czerwona | `solutions/13-r13.md` |
| Znacznik pochodzenia: `sandbox/provenance.py` (z `pochodzenie.py`, funkcje `generatywny`, `oznacz`, `polecenie_exiftool`, `polecenie_ffmpeg`) uruchamiany jako krok końcowy wykonawcy po każdym kroku `JobSpec` z `generative=true` i po `run_program`, gdy `generatywny` rozpozna program generatywny; wynik: IPTC `DigitalSourceType=trainedAlgorithmicMedia`, w `tool.finished`/`task.completed` pole `provenance: {"marked": true, "c2pa_signed": false}`; przed krokiem z klasą `model` kontrola licencji wag z `modele.yaml` (rozdział „Rejestr licencji modeli `modele.yaml` i kontrola `sprawdz-licencje-modeli.py`”) | wymaganie `architektura-studio.md` (decyzja „`pochodzenie.py` pozostaje w `nexus-agent` (krok wyjścia piaskownicy)”) i `architektura-video.md` (oznaczanie treści AI, AI Act art. 50 ust. 2); `solutions/13-r13.md`, rozdział „Licencje modeli i oznaczanie” |
| `.git` projektu trybu Kod bez zapisu dla agenta (tylko obiekty i referencje); ścieżki drzew roboczych wyłącznie z bazy, `resolve` + przynależność do katalogu projektu konta przed każdym montowaniem | KRYTYCZNY: `.git` zapisywalny i wpływający na montowania |
| Wszystkie operacje git na repozytoriach projektów wewnątrz piaskownicy (`code_sessions.py`); poza nią zakaz | KRYTYCZNY: git poza piaskownicą |
| Przeglądarka agenta (`tworczy/przegladarka.mjs`) w piaskownicy przebiegu, z osobnym profilem i bez `--no-sandbox` | WYSOKI: przeglądarka poza piaskownicą |
| Przygotowanie przebiegu (most, `run_dir`, hooki) w jednym `AsyncExitStack` | ŚREDNI: wyciek mostu i katalogów przy błędzie przed startem procesu wykonawczego |
| Proxy modelu (`sandbox/model_gateway.py`) na łączu proxy sieci: jedyna droga z piaskownicy do `api.anthropic.com`, token przebiegu zamiast klucza API, kontrola limitów wydatków i wyłącznika przed każdym żądaniem; inne adresy Anthropic z piaskownicy odrzucane | `architektura-nexus.md`, rozstrzygnięcie „Dostęp do modeli Claude” (klucz poza kodem i dziennikami); `solutions/13-r13.md`, wymaganie „brak tokenu modelu w katalogach zapisywalnych” (sekret modelu nie trafia do piaskownicy) |
| Kasowanie katalogu zadania przez `asyncio.to_thread` | NISKI: blokowanie pętli zdarzeń |

## 6. Rejestr narzędzi i ich składniki docelowe


Mechanizm docelowy: narzędzie ma **właściciela kodu** (repozytorium, które je rozwija, testuje i wydaje) i **miejsce wykonania** (zawsze serwer narzędzi `nexus-agent`, w kontekście przebiegu: piaskownica, limity pamięci ciężkich modeli, kredyty, `run_id`). Składniki Premium wydają pakiet Pythona `nexus_<id>_agent_tools` z punktem wejścia `nexus_agent.tools` (nazwa grupy jak w `architektura-ai.md`, decyzja „Narzędzia i tryby Nexus AI w pakiecie `nexus_ai_agent_tools`”: przestrzeń nazw pakietu, który grupę czyta; w tej samej konwencji `nexus_agent.modes` dla trybów i `nexus_agent.routers` dla routerów ASGI pakietów montowanych pod `/api/agent/v1/ext/<składnik>/` — np. podgląd na żywo przeglądarki serwerowej z `nexus-agents`, `architektura-agents.md`, wymaganie „punkty wejścia `nexus_agent.tools` i `nexus_agent.routers`”; kolizja prefiksów przerywa start); `nexus-agent` ładuje zainstalowane pakiety w wersjach przypiętych w budowie głównej. Narzędzia danych aplikacji Free są konektorami w `nexus-agent` (`tools/connectors/`) i wołają API aplikacji tokenem delegowanym z zakresem `nexus.<app>.read|write` — kod aplikacji Free nie zawiera nic z agenta. Narzędzia ukryte przed agentem (wołane wprost przez moduły okna) przechodzą na zadania `kind=tool` (rozdział „Zadania w tle i programy serwera”), co zamyka błąd audytu „Moduły Obrazy, Tłumacz i Wycinanie uruchamiają narzędzia bez kredytów i bez limitu na konto” (WYSOKI).

Legenda kolumny „Sposób”: **rdzeń** — zostaje w `nexus-agent/tools/core`; **konektor** — `nexus-agent/tools/connectors/<app>` wołający API aplikacji Free; **pakiet** — kod przechodzi do pakietu narzędzi składnika, wykonanie w `nexus-agent`.

| # | Narzędzie | Źródło (`backend/nexus/tools/…:wiersz`) | Widoczne dla agenta | Składnik docelowy | Sposób |
|---|---|---|---|---|---|
| 1 | `app_templates` | `aplikacje.py:161` | tak | `builder` | pakiet |
| 2 | `app_from_template` | `aplikacje.py:230` | tak | `workspace` | pakiet `nexus_workspace_agent_tools` (`architektura-workspace.md`, rozdział „Repozytorium i moduły”; `architektura-builder.md`, wydanie 3, rozdział „Wpis do rejestru narzędzi `architektura-agent-nexus.md` (zgłoszenie korekty)”): `POST /api/workspace/v1/workspaces/{workspace_id}/code-projects` z `template_id`; archiwum szablonu Workspace pobiera z `GET /api/builder/v1/internal/app-templates/{template_id}/archive` |
| 3 | `create_archive` | `archive.py:29` | tak | `agent-nexus` | rdzeń |
| 4 | `extract_archive` | `archive.py:52` | tak | `agent-nexus` | rdzeń |
| 5 | `cloud_browse` | `cloud.py:251` | tak | `agent-nexus` (dane: `cloud`) | konektor `nexus.cloud.read` |
| 6 | `cloud_import` | `cloud.py:273` | tak | `agent-nexus` (dane: `cloud`) | konektor `nexus.cloud.read` |
| 7 | `cloud_save` | `cloud.py:317` | tak | `agent-nexus` (dane: `cloud`) | konektor `nexus.cloud.write` |
| 8 | `inspect_files` | `files.py:144` | tak | `ai` | pakiet |
| 9 | `view_pages` | `files.py:190` | tak | `ai` | pakiet |
| 10 | `extract_text` | `files.py:252` | tak | `ai` | pakiet |
| 11 | `icon_find` | `ikony.py:190` | tak | `studio` | pakiet (klient `GET /api/studio/v1/icons/search`; zapis `do_strony` wygaszony — `architektura-studio.md`, decyzja „`asset_to_site` i zapis `do_strony` w `icon_find` wygaszone w Studio”) |
| 12 | `enhance_document_scan` | `images.py:142` | ukryte | `ai` (OCR i skany) | pakiet, wywołanie modułu przez `kind=tool` |
| 13 | `enhance_photo` | `images.py:248` | ukryte | `studio` | **wygaszone** jako narzędzie (`architektura-studio.md`, decyzje „wygaszenie narzędzi ukrytych Studio” i „8 narzędzi ukrytych przypisanych do `studio`”): interfejs woła `POST /api/studio/v1/renders`, agent — `studio_render`; logika → `nexus_imaging` i `operations/specs/` w `nexus-studio` |
| 14 | `retouch_portrait` | `images.py:325` | ukryte | `studio` | wygaszone (jak nr 13) |
| 15 | `upscale_image` | `images.py:370` | ukryte | `studio` | wygaszone (jak nr 13) |
| 16 | `imagemagick` | `images.py:475` | ukryte | `studio` | wygaszone (jak nr 13) |
| 17 | `convert_images` | `images.py:516` | ukryte | `studio` | wygaszone (jak nr 13) |
| 18 | `calendar_list` | `kalendarz.py:87` | tak | `agent-nexus` (dane: `calendar`) | konektor `nexus.calendar.read` |
| 19 | `calendar_create` | `kalendarz.py:111` | tak | `agent-nexus` (dane: `calendar`) | konektor `nexus.calendar.write` |
| 20 | `calendar_update` | `kalendarz.py:136` | tak | `agent-nexus` (dane: `calendar`) | konektor `nexus.calendar.write` |
| 21 | `calendar_delete` | `kalendarz.py:161` | tak | `agent-nexus` (dane: `calendar`) | konektor `nexus.calendar.write`, usunięcie po zatwierdzeniu w aplikacji |
| 22 | `site_kit_catalog` | `kit_www.py:202` | tak | `builder` | pakiet |
| 23 | `index_documents` (nazwa bez zmian, `architektura-memory.md`, decyzja o nazwach narzędzi pamięci bez zmian) | `knowledge.py:36` | tak | `memory` | pakiet `nexus_memory_agent_tools` (woła `POST /api/memory/v1/items`) |
| 24 | `search_documents` (nazwa bez zmian) | `knowledge.py:75` | tak | `memory` | pakiet `nexus_memory_agent_tools` (woła `POST /api/memory/v1/search`) |
| 25 | `remove_background` | `obrazy.py:98` | ukryte | `studio` | wygaszone (jak nr 13) |
| 26 | `change_background` | `obrazy.py:141` | ukryte | `studio` | wygaszone (jak nr 13) |
| 27 | `erase_objects` | `obrazy.py:197` | ukryte | `studio` | wygaszone (jak nr 13) |
| 28 | `ocr_documents` | `ocr.py:60` | ukryte | `ai` | pakiet, `kind=tool` |
| 29 | `convert_documents` | `office.py:53` | ukryte | `ai` | pakiet, `kind=tool` |
| 30 | `write_document` | `office.py:137` | ukryte | `ai` | pakiet, `kind=tool` |
| 31 | `check_grammar` | `office.py:192` | tak | `ai` | pakiet (LanguageTool) |
| 32 | `pc_info` | `pc.py:169` | tak | `agent-nexus` (wykonawca: powłoka Tauri w repozytorium `nexus-desktop`, `solutions/09-r09.md`, rozdział „Model działania”, krok „Port agenta komputera w `nexus-desktop`”) | rdzeń: `tools/core/pc.py` z przekaźnikiem z `pulpit.py` (Valkey `nexus:agent:pc:*`); kanał do komputera `GET /api/agent/v1/devices/ws` (WebSocket, token OIDC klienta publicznego `nexus-desktop`, zakres `nexus.agent`), lista komputerów `GET /api/agent/v1/devices`; konto Free → 402 |
| 33 | `pc_find_files` | `pc.py:182` | tak | `agent-nexus` | jak nr 32 |
| 34 | `pc_read_file` | `pc.py:197` | tak | `agent-nexus` | jak nr 32 |
| 35 | `pc_powershell` | `pc.py:229` | tak | `agent-nexus` | jak nr 32; wykonanie po zatwierdzeniu na komputerze, polityka PowerShell powłoki (`powershellPolicy.js`), wpis `agent.audit_log` z kodem wyjścia i skrótem polecenia |
| 36 | `pc_screenshot` | `pc.py:249` | tak | `agent-nexus` | jak nr 32; limit obrazu 12 MB, pliku 10 MB (`pulpit.py`) |
| 37 | `mail_list` | `poczta.py:186` | tak | `agent-nexus` (dane: `mail`) | konektor `nexus.mail.read` (JMAP) |
| 38 | `mail_search` | `poczta.py:235` | tak | `agent-nexus` (dane: `mail`) | konektor `nexus.mail.read` |
| 39 | `mail_read` | `poczta.py:260` | tak | `agent-nexus` (dane: `mail`) | konektor `nexus.mail.read` |
| 40 | `mail_draft` | `poczta.py:302` | tak | `agent-nexus` (dane: `mail`) | konektor `nexus.mail.write` (szkic) |
| 41 | `mail_send` | `poczta.py:332` | tak | `agent-nexus` (dane: `mail`) | konektor `nexus.mail.write`, wysyłka wyłącznie po zatwierdzeniu w Nexus Mail |
| 42 | `server_programs` | `programy.py:212` | tak | `agent-nexus` | rdzeń |
| 43 | `program_instrukcja` | `programy.py:402` | tak | `agent-nexus` | rdzeń |
| 44 | `run_program` | `programy.py:970` | tak | `agent-nexus` | rdzeń |
| 45 | `browser_open` | `przegladarka.py:107` | tak | `agents` (przeglądarka serwerowa; `architektura-agents.md`, decyzja „przeglądarka serwerowa: kod w `agents`, wykonanie w `nexus-agent`” w wersji 2) | pakiet `nexus_agents_agent_tools`, wykonanie (sterownik, gniazdo, podgląd) w `nexus-agent`, w piaskownicy przebiegu (wymaganie „przeglądarka w piaskownicy”) |
| 46 | `browser_click` | `przegladarka.py:141` | tak | `agents` | pakiet |
| 47 | `browser_type` | `przegladarka.py:159` | tak | `agents` | pakiet |
| 48 | `browser_scroll` | `przegladarka.py:179` | tak | `agents` | pakiet |
| 49 | `browser_back` | `przegladarka.py:191` | tak | `agents` | pakiet |
| 50 | `web_fetch_page` | `research.py:83` | tak | `agent-nexus` | rdzeń: `tools/core/web_fetch.py` z `research/web.py` (`fetch_page`, `check_url`, ochrona SSRF); pobieranie przez proxy sieci `nexus-agent` i kontrolę adresu `nexus_agent_sandbox.network_proxy`; `nexus-search` stron nie pobiera (`architektura-search.md`, decyzja „pobieranie stron w `nexus-agent`”) |
| 51 | `web_search` | `research.py:112` | tak | `agent-nexus` (usługa: `search`) | konektor `search`: `GET /api/search/v1/web`; licznik `search.web_per_day` (`architektura-platnosci.md`, część „Model uprawnień Free/Premium”) |
| 52 | `scholar_search` | `research.py:144` | tak | `ai` | pakiet |
| 53 | `scholar_paper` | `research.py:182` | tak | `ai` | pakiet |
| 54 | `knowledge_save` (nazwa bez zmian) | `research.py:216` | tak | `memory` | pakiet `nexus_memory_agent_tools` (pobranie strony `_fetch` przez kontrolę adresu `network_proxy`; odmowa w incognito) |
| 55 | `knowledge_notes` (nazwa bez zmian) | `research.py:308` | tak | `memory` | pakiet `nexus_memory_agent_tools` |
| 56 | `knowledge_read` (nazwa bez zmian) | `research.py:393` | tak | `memory` | pakiet `nexus_memory_agent_tools` |
| 57 | `transcribe_audio` | `speech.py:59` | ukryte | `audio` | pakiet `nexus_audio_agent_tools`, wyłącznie `kind=tool` (zadanie `audio.transcribe`, do 14 400 s — `architektura-audio.md`, wymagania „rodzaje zadań `media.*` i `audio.*` oraz wielokrokowy `JobSpec`” i „limit 4 h transkrypcji”); dla modelu zastępuje go `audio_transcribe` |
| 58 | `srodowisko` | `srodowisko.py:483` | tak | `agent-nexus` | rdzeń (strefy środowisk przez `danaco-srodowisko`; `workspace` zleca `kind=vm_session`) |
| 59 | `site_list` | `strony.py:33` | tak | `builder` | pakiet |
| 60 | `site_read_file` | `strony.py:75` | tak | `builder` | pakiet |
| 61 | `site_write_file` | `strony.py:94` | tak | `builder` | pakiet |
| 62 | `site_import_file` | `strony.py:115` | tak | `builder` | pakiet |
| 63 | `site_delete_file` | `strony.py:138` | tak | `builder` | pakiet |
| 64 | `site_save_version` | `strony.py:153` | tak | `builder` | pakiet |
| 65 | `site_publish` | `strony.py:167` | tak | `builder` | pakiet (limit publikacji z planu) |
| 66 | `site_unpublish` | `strony.py:214` | tak | `builder` | pakiet |
| 67 | `translate_document` | `tlumacz.py:43` | ukryte | `ai` | pakiet, `kind=tool`; model wołany przez `ToolContext.complete` zamiast `claude -p` z `tworczy/tlumaczenie.py` (rozdział „Wywołanie modelu z narzędzia — `ToolContext.complete`”, `architektura-ai.md`, wymaganie „wywołanie modelu z narzędzia (ToolContext.complete)”) |
| 68 | `asset_library` | `zasoby.py:144` | tak | `studio` | pakiet |
| 69 | `asset_to_site` | `zasoby.py:207` | tak | `builder` | pakiet |
| 70 | `ask_user_selection` | `zaznaczanie.py:94` | tak | `agent-nexus` | rdzeń: interakcja `kind=selection` w `agent.interactions`; interfejs zaznaczania w `ai` |
| 71 | `site_vendor_assets` | `zewnetrzne.py:118` | tak | `builder` | pakiet |

Podsumowanie przypisań 71 narzędzi dzisiejszego rejestru: `agent-nexus` rdzeń 13 (`create_archive`, `extract_archive`, `server_programs`, `program_instrukcja`, `run_program`, `srodowisko`, `ask_user_selection`, `pc_*` 5, `web_fetch_page`), `agent-nexus` konektory 13 (12 danych aplikacji Free + `web_search` wołające `nexus-search`), `ai` 11 (6 widocznych i 5 ukrytych), `builder` 12, `workspace` 1, `studio` 10 (2 widoczne przechodzą do pakietu, 8 ukrytych wygaszonych), `memory` 5, `agents` 5 (`browser_*`), `audio` 1 — razem 71.

Narzędzia nowe, zgłoszone w opracowaniach usług (kod w pakiecie właściciela, wykonanie w `nexus-agent`):

| # | Narzędzie | Źródło (opracowanie, krok) | Widoczne dla agenta | Składnik docelowy | Wywołanie |
|---|---|---|---|---|---|
| 72 | `site_build` | `architektura-builder.md`, kroki „Pakiet `nexus_builder_agent_tools`” i „Budowa Web Kit przez zadanie `kind=program`” | tak | `builder` | `POST /api/builder/v1/sites/{site_id}/builds` → zadanie `builder.site.build` |
| 73 | `site_deploy_build` | `architektura-builder.md`, krok „Pakiet `nexus_builder_agent_tools`” (decyzja „Właścicielem kodu `app_from_template` jest `workspace`”) | tak | `builder` | `PUT /api/builder/v1/sites/{site_id}/files:batch` z wyniku projektu Workspace |
| 74 | `site_rollback` | `architektura-builder.md`, krok „Pakiet `nexus_builder_agent_tools`” | tak | `builder` | `POST /sites/{site_id}/rollback-requests` (prośba, cofa użytkownik) |
| 75 | `instance_request` | `architektura-builder.md`, krok „Pakiet `nexus_builder_agent_tools`” | tak | `builder` | `POST /api/builder/v1/instances` (`awaiting_confirmation`) |
| 76 | `instance_status` | `architektura-builder.md`, krok „Pakiet `nexus_builder_agent_tools`” | tak | `builder` | `GET /api/builder/v1/instances/{id}` |
| 77 | `domain_status` | `architektura-builder.md`, krok „Pakiet `nexus_builder_agent_tools`” | tak | `builder` | `GET /api/builder/v1/domains/{id}` |
| 78 | `studio_render` | `architektura-studio.md`, krok „Pakiet narzędzi agenta `nexus_studio_agent_tools`” | tak | `studio` | `POST /api/studio/v1/renders` (zakres `nexus.studio.write` ze zgody) |
| 79 | `studio_assets` | `architektura-studio.md`, krok „Pakiet narzędzi agenta `nexus_studio_agent_tools`” | tak | `studio` | `GET /api/studio/v1/assets` |
| 80 | `video_project_create` | `architektura-video.md`, krok „Narzędzia Agenta Nexus dla video” | tak | `video` | API `nexus-video` (projekty) |
| 81 | `video_timeline_put` | `architektura-video.md`, krok „Narzędzia Agenta Nexus dla video” | tak | `video` | API `nexus-video` (oś czasu, walidacja `timeline:validate`) |
| 82 | `video_render_start` | `architektura-video.md`, krok „Narzędzia Agenta Nexus dla video” | tak | `video` | API `nexus-video` → zadanie `media.render` |
| 83 | `video_render_status` | `architektura-video.md`, krok „Narzędzia Agenta Nexus dla video” | tak | `video` | API `nexus-video` |
| 84 | `audio_speech` | `architektura-audio.md`, krok „Narzędzia Agenta Nexus” | tak | `audio` | API `nexus-audio` → zadanie `audio.speech` |
| 85 | `audio_transcribe` | `architektura-audio.md`, krok „Narzędzia Agenta Nexus” | tak | `audio` | API `nexus-audio` → zadanie `audio.transcribe` (do 4 h) |
| 86 | `audio_compose` | `architektura-audio.md`, krok „Narzędzia Agenta Nexus” | tak | `audio` | `POST /api/audio/v1/compositions` → zadanie `media.render` |
| 87 | `audio_music` | `architektura-audio.md`, krok „Narzędzia Agenta Nexus” | tak | `audio` | API `nexus-audio` → zadanie `media.operation` z krokiem ciężkim (`python-stable-audio`, `acestep-*`) |
| 88 | `browser_device_action` | `architektura-agents.md`, rozdział „Podział wykonania”, krok „Agent przeglądarki po stronie serwera” | tylko w przebiegu z `browser_task_id` | `agents` | `POST /api/agents/v1/internal/browser/tasks/{id}/actions` |
| 89 | `describe_image` | `architektura-ai.md`, krok „Opis obrazu” | tak | `ai` | zadanie `kind=program` `florence2` (opis, obiekty z ramkami) albo `moondream` (pytanie o obraz) z listy dozwolonej `ai` |
| 90 | `translate_text` | `architektura-ai.md`, wymaganie „wywołanie modelu z narzędzia (ToolContext.complete)”, krok „Pakiet `nexus_ai_agent_tools`” | ukryte | `ai` | `kind=tool`; `ToolContext.complete` (z `tworczy/tlumaczenie.py`) |
| 91 | `quick_action` | `architektura-ai.md`, wymaganie „wywołanie modelu z narzędzia (ToolContext.complete)”, krok „Pakiet `nexus_ai_agent_tools`” | ukryte | `ai` | `kind=tool`; `ToolContext.complete` (z `api/modules/rozszerzenie.py` `_prompt` i `model_krotki.zapytaj`) |

Rejestr docelowy po wdrożeniu wszystkich pakietów: 71 dzisiejszych − 8 wygaszonych (`studio`, `architektura-studio.md`, decyzja „8 narzędzi ukrytych przypisanych do `studio`”) + 20 nowych (nr 72–91) = **83 narzędzia**: **74 stale widoczne**, **1 widoczne warunkowo** (`browser_device_action`, tylko z `browser_task_id`), **8 ukrytych dostępnych wyłącznie przez `kind=tool`** (`ai`: `enhance_document_scan`, `ocr_documents`, `convert_documents`, `write_document`, `translate_document`, `translate_text`, `quick_action`; `audio`: `transcribe_audio` — `architektura-audio.md`, wymaganie „rodzaje zadań `media.*` i `audio.*` oraz wielokrokowy `JobSpec`”, agent widzi `audio_transcribe`). Udział składników (razem 83):

| Składnik | Widoczne stale | Warunkowo | Tylko `kind=tool` | Razem | Pakiet (repozytorium) |
|---|---|---|---|---|---|
| `agent-nexus` (rdzeń 13 + konektory 13) | 26 | 0 | 0 | 26 | `nexus-agent` (`tools/core`, `tools/connectors`) |
| `ai` | 7 | 0 | 7 | 14 | `nexus_ai_agent_tools` (`nexus-ai`) |
| `builder` | 18 | 0 | 0 | 18 | `nexus_builder_agent_tools` (`nexus-builder`) |
| `workspace` | 1 | 0 | 0 | 1 | `nexus_workspace_agent_tools` (`nexus-workspace`) |
| `studio` | 4 | 0 | 0 | 4 | `nexus_studio_agent_tools` (`nexus-studio`) |
| `memory` | 5 | 0 | 0 | 5 | `nexus_memory_agent_tools` (`nexus-memory`) |
| `agents` | 5 | 1 | 0 | 6 | `nexus_agents_agent_tools` (`nexus-agents`) |
| `audio` | 4 | 0 | 1 | 5 | `nexus_audio_agent_tools` (`nexus-audio`) |
| `video` | 4 | 0 | 0 | 4 | `nexus_video_agent_tools` (`nexus-video`) |
| **razem** | **74** | **1** | **8** | **83** | |

Etapy liczności sprawdzane w kroku „Rejestr narzędzi z pakietów składników” (pole `visibility` ∈ {`agent`, `conditional`, `task_only`} w `GET /api/agent/v1/tools?include=all`): (1) po przeniesieniu kodu, przed rozdzieleniem pakietów — 71 = 57 `agent` + 14 `task_only` (stan dzisiejszy); (2) po wpięciu wyłącznie pakietu `builder` — 77 = 63 + 14 (liczba z `architektura-builder.md`, rozdział „Wpis do rejestru narzędzi `architektura-agent-nexus.md` (zgłoszenie korekty)”, przed uzgodnieniem); (3) stan docelowy — 83 = 74 + 1 + 8. Liczba 88 (74/14) z poprzedniej wersji i z `architektura-builder.md` wydania 3 jest nieaktualna: nie uwzględniała wygaszenia 8 narzędzi `studio` (`architektura-studio.md`, decyzja „wygaszenie narzędzi ukrytych Studio”) i 3 nowych narzędzi `ai` (`architektura-ai.md`, krok „Pakiet `nexus_ai_agent_tools`”).

Rozstrzygnięcia sporów o przypisanie (wiążą `architektura-ai.md`–`architektura-studio.md`):

| Narzędzie lub sprawa | Stanowiska | Rozstrzygnięcie | Uzasadnienie |
|---|---|---|---|
| `pc_*` (5) | `architektura-agent-nexus.md` v1: `ai`; `architektura-agent-nexus.md` rozbudowa 1: rdzeń `agent-nexus` z przekaźnikiem; `architektura-agent-nexus.md` rozbudowa 2: pakiet `ai` z kanałem w `nexus-ai`; `architektura-ai.md` wersja 3 i `solutions/04-r04.md` (przekaźnik żądanie–odpowiedź „zostaje w Agencie Nexus”): rdzeń `agent-nexus` | **rdzeń `agent-nexus`** (rozstrzygnięcie scalenia): `tools/core/pc.py` i przekaźnik z `pulpit.py` w `nexus-agent`, kanał WebSocket `GET /api/agent/v1/devices/ws` (token OIDC klienta publicznego `nexus-desktop`, zakres `nexus.agent`), lista komputerów `GET /api/agent/v1/devices`; wykonawca: powłoka Tauri w repozytorium `nexus-desktop` (`solutions/09-r09.md`, rozdział „Model działania”, krok „Port agenta komputera w `nexus-desktop`”); `pc_powershell` po zatwierdzeniu na komputerze; wpis `agent.audit_log` | przekaźnik służy wyłącznie przebiegom agenta, więc jego stan jest tam, gdzie przebieg; `nexus-ai` nie ma kodu przekaźnika ani tras `desktop/*`; zgodne z `architektura-ai.md` wersja 3 i `solutions/04-r04.md` |
| `srodowisko` | `architektura-agent-nexus.md` v1: `agent-nexus`; `architektura-ai.md`: `workspace` | `agent-nexus` rdzeń; `workspace` i `builder` zlecają `kind=vm_session` | maszyny stref są programami serwera (`danaco-srodowisko`) — kontrakt 3.3: wykonanie wyłącznie jako zadanie agenta |
| `web_search` | `architektura-agent-nexus.md`: konektor; `architektura-ai.md`: konektor agenta do `nexus-search` | konektor `search` w `agent-nexus` (`GET /api/search/v1/web`, licznik `search.web_per_day`) | wyszukiwarka i licznik zapytań są w `nexus-search` |
| `web_fetch_page` | `architektura-agent-nexus.md` rozbudowa 1: konektor `search` (`POST /api/search/v1/fetch`); `architektura-agent-nexus.md` rozbudowa 2: pakiet `ai`; `architektura-ai.md` wersja 3: w `agent-nexus`; `architektura-search.md`, decyzja „pobieranie stron w `nexus-agent`”: pobieranie stron w `agent-nexus`, Search nie pobiera stron | **rdzeń `agent-nexus`** (rozstrzygnięcie scalenia): `tools/core/web_fetch.py` z `research/web.py` (`fetch_page`, `check_url`), pobranie przez proxy sieci `nexus-agent` z kontrolą adresu z koła `nexus_agent_sandbox` (odmowa `127.0.0.1`, `169.254.169.254`, `[::1]`, adresów prywatnych i własnych serwera); trasa `POST /api/search/v1/fetch` nie powstaje | jedynym użytkownikiem jest agent (Premium); proxy sieci i kontrola SSRF są w `nexus-agent`; podgląd źródła w trybie badawczym `ai` korzysta z narzędzia agenta |
| `browser_*` (5) | `architektura-agent-nexus.md` v1: `agents` pakiet; `architektura-agents.md`, decyzja o przeglądarce serwerowej w wersji 1: zostaje w `nexus-agent`; `architektura-agents.md`, ta sama decyzja w wersji 2: kod w `nexus-agents`, wykonanie w `nexus-agent` | kod `agents` (pakiet `nexus_agents_agent_tools`, w tym `tworczy/przegladarka.py`, `przegladarka.mjs`, `api/modules/przegladarka_na_zywo.py` jako router `nexus_agent.routers`), wykonanie w piaskownicy przebiegu `nexus-agent` (wymaganie „przeglądarka w piaskownicy”); `browser_device_action` dla przeglądarki Nexus One też w tym pakiecie | reguła „Narzędzia mają właściciela kodu (składnik) i jedno miejsce wykonania (`nexus-agent`)” (właściciel kodu ≠ miejsce wykonania), zgodnie z `architektura-agents.md`, wymaganiem „kod przeglądarki serwerowej → `agents` (pakiet), wykonanie → `nexus-agent`” |
| `app_from_template` | `architektura-agent-nexus.md` v1: `builder`; `architektura-builder.md` wydanie 2 (decyzja „Właścicielem kodu `app_from_template` jest `workspace`”): kod w `builder`; `architektura-builder.md` wydanie 3 (rozdział „Wpis do rejestru narzędzi `architektura-agent-nexus.md` (zgłoszenie korekty)”) i `architektura-workspace.md` (rozdział „Repozytorium i moduły”): `workspace` | **`workspace`** (pakiet `nexus_workspace_agent_tools`; Builder dostarcza wyłącznie archiwum szablonu trasą `GET /api/builder/v1/internal/app-templates/{template_id}/archive`); `app_templates` zostaje w `builder` (`architektura-builder.md`, rozdział „Wpis do rejestru narzędzi `architektura-agent-nexus.md` (zgłoszenie korekty)” — pakiet `nexus_builder_agent_tools` 18 narzędzi; wpis `app_templates` w drzewie `architektura-workspace.md`, rozdział „Repozytorium i moduły”, do usunięcia przy scaleniu) | projekt kodu należy do Workspace (`architektura-nexus.md`, rozdział „Warstwy i składniki”); narzędzie tworzy projekt, nie stronę |
| 8 narzędzi ukrytych `studio` (nr 13–17, 25–27) | `architektura-agent-nexus.md`: pakiet `studio`, `kind=tool`; `architektura-studio.md`, decyzje „wygaszenie narzędzi ukrytych Studio” i „8 narzędzi ukrytych przypisanych do `studio`”: wygaszone | **wygaszone jako narzędzia agenta** (wyjątek od decyzji „Narzędzia ukryte (moduły okna) wołane wyłącznie przez zadania `kind=tool`” dla `studio`); interfejs woła `POST /api/studio/v1/renders`, agent `studio_render` | jedna droga wykonania operacji obrazu z trwałym stanem `studio.renders` |
| `describe_image`, `translate_text`, `quick_action` | `architektura-ai.md`, kroki „Pakiet `nexus_ai_agent_tools`” i „Opis obrazu” oraz wymaganie „wywołanie modelu z narzędzia (ToolContext.complete)” | przyjęte jako nr 89–91 (`ai`) | opis obrazu i krótkie wywołania modelu należą do `ai`; wywołanie modelu przez `ToolContext.complete` (rozdział „Wywołanie modelu z narzędzia — `ToolContext.complete`”) |
| `ask_user_selection` i miejsce prośby | `architektura-ai.md`: pakiet `ai` + tabela `ai.selection_requests` + `POST /runs/{id}/inputs`; `architektura-memory.md`, decyzja „`zaznaczenia.py` i `dopiski.py` nie przechodzą do memory, tylko do `nexus-agent`”: stan przebiegu w `nexus-agent` | narzędzie w rdzeniu `agent-nexus`; jedna tabela **`agent.interactions`** (`kind=selection`); odpowiedź `POST /api/agent/v1/runs/{run_id}/interactions/{interaction_id}`; `ai.selection_requests` i `/inputs` nie powstają; `ai` renderuje kartę zaznaczania (`KartaZaznaczenia.tsx`, `ZaznaczanieObrazu.tsx` w `@nexus/agent-conversation`) | przebieg czeka na odpowiedź w procesie roboczym agenta — stan musi być tam, gdzie przebieg; ta sama mechanika służy zgodom i zatwierdzeniom w innych usługach |
| `knowledge_*`, `index_documents`, `search_documents` | `architektura-agent-nexus.md` v1: nazwy bez zmian; `architektura-memory.md` wersja 1: `memory_*`; `architektura-agent-nexus.md` rozbudowa 1: `memory_*`; `architektura-memory.md` ostateczna (decyzja o nazwach narzędzi pamięci bez zmian, ustalenie „rejestr ładuje pakiet narzędzi pamięci”, krok „Pakiet `nexus_memory_agent_tools` z punktem wejścia `nexus_agent.tools`”): nazwy bez zmian | **nazwy bez zmian**: `index_documents`, `search_documents`, `knowledge_save`, `knowledge_notes`, `knowledge_read`; kod w pakiecie `nexus_memory_agent_tools` repozytorium `nexus-memory`; tryby `documents` i `research` używają tych nazw | stabilny prefiks pamięci podręcznej promptu (`ToolRegistry` sortuje po nazwie); test kroku „Pakiet `nexus_memory_agent_tools` z punktem wejścia `nexus_agent.tools`” oczekuje listy `["index_documents","knowledge_notes","knowledge_read","knowledge_save","search_documents"]` |
| `icon_find` | `architektura-agent-nexus.md` v1: pakiet `studio`; `architektura-studio.md`: narzędzie w `nexus-agent` wołające Studio | pakiet `nexus_studio_agent_tools` (właściciel `studio`), wykonanie w `nexus-agent` | ta sama zasada co dla wszystkich narzędzi usług (decyzja „Narzędzia mają właściciela kodu (składnik) i jedno miejsce wykonania (`nexus-agent`)”) |
| nazwa punktu wejścia | `architektura-agent-nexus.md` v1 i `architektura-agents.md`: `nexus.agent_tools`, `nexus.agent_routers`; `architektura-ai.md`: `nexus_agent.tools` | **`nexus_agent.tools`**, `nexus_agent.modes`, `nexus_agent.routers` (`architektura-agents.md` dostosowuje nazwy w `packages/agent-tools/`) | jedna konwencja: przestrzeń nazw pakietu czytającego grupę; `architektura-ai.md`, `architektura-memory.md`, `architektura-workspace.md`, `architektura-studio.md`, `architektura-video.md` zmieniają `nexus.agent_tools` na `nexus_agent.tools` przy scaleniu |

Moduły pomocnicze `tools/base.py`, `tools/common.py` (m.in. `ciezki_model`, `bezpieczna_nazwa`) i `tools/transkrypcja_proces.py` nie rejestrują narzędzi: `base.py` i `common.py` → `nexus-agent/tools/` (API pakietów narzędzi), `transkrypcja_proces.py` → `audio`.

Zasady rejestru docelowego: nazwy narzędzi dzisiejszego rejestru bez zmian (stabilny prefiks pamięci podręcznej promptu, `ToolRegistry` sortuje po nazwie); kolizja nazw między pakietami przerywa start serwera narzędzi z błędem w `/health/ready`; `owner_id` w `ToolContext` obowiązkowy (audyt NISKI „Domyślny właściciel otwiera dostęp”); komunikat błędu narzędzia dla modelu i użytkownika stały, z identyfikatorem zdarzenia (audyt ŚREDNI „Treść wyjątków narzędzi trafia do modelu”); zapis plików wynikowych pod kontrolą przestrzeni planu (audyt ŚREDNI „Pliki wynikowe agenta nie są liczone do limitu”) — wyniki trafiają do Nexus Cloud `Nexus/<Usługa>/` i licznik przestrzeni prowadzi `cloud`.

### 6.1 Wywołanie modelu z narzędzia — `ToolContext.complete` (odpowiedź na wymaganie „wywołanie modelu z narzędzia (ToolContext.complete)” z `architektura-ai.md`: przyjęte)

Dziś dwa miejsca wołają model poza przebiegiem przez `claude -p`: `model_krotki.zapytaj` (przybornik rozszerzenia, bez narzędzi i bez zapisu sesji, limit odpowiedzi 4000 znaków) i `tworczy/tlumaczenie.py` (odpowiedź według schematu JSON, partie segmentów). Kod nie jest przenoszony; w silniku powstaje jedna funkcja `engine/completion.py` na Messages API, udostępniona pakietom narzędzi przez kontekst:

| Element | Ustalenie |
|---|---|
| Sygnatura | `await ctx.complete(prompt: str, *, system: str, max_output_chars: int = 4000, json_schema: dict \| None = None, model: str \| None = None, timeout_s: int = 600) -> Completion(text, data, usage)` |
| Wykonanie | jedno żądanie Messages API przez bibliotekę `anthropic` (`messages.create`, przy `json_schema` odpowiedź strukturalna `output_config.format`) z procesu roboczego, klucz API z rozdziału „Dostęp do modeli: Claude Agent SDK, klucz API i limity wydatków”, bez narzędzi, bez serwera MCP i bez sesji; wyłącznik i limity wydatków jak dla przebiegu (ten sam rozdział); 429 i 529 — ponowienia biblioteki, potem `ToolError("model_unavailable")`; treść tylko w treści żądania HTTPS, nigdy w argumentach procesu ani w dzienniku (`solutions/13-r13.md`, zagrożenie „treść dokumentów w wierszu poleceń widoczna w `/proc`”) |
| Treść od użytkownika | zawsze w bloku danych z losowym znacznikiem; instrukcja systemowa podaje, że treść jest danymi (wzorzec `model_krotki.INSTRUKCJA`) |
| Rozliczenie | wiersz `agent.model_usage` (żetony, `cost_usd`) dopisywany do segmentu bieżącego zadania `kind=tool` albo przebiegu (rozdziały „Dostęp do modeli: Claude Agent SDK, klucz API i limity wydatków” i „Raportowanie zużycia kredytów do `nexus-billing`”), `billing.service` = usługa zlecająca (`ai`); brak osobnego raportu |
| Limity | najwyżej 64 wywołania `complete` na zadanie i 8 równoczesnych na zadanie (tłumaczenie partiami); przekroczenie → `ToolError("completion_limit")` |
| Użytkownicy | `translate_document`, `translate_text`, `quick_action` (`ai`); pozostałe pakiety po zgłoszeniu w opracowaniu właściciela |
| Test | atrapa Agent SDK (rozdział „Model testowy E2E (przedsionek)”) — klient HTTP biblioteki `anthropic` z nagraniami — w scenariuszu `text` ze schematem: `complete` zwraca `data` zgodne ze schematem; dziennik żądań atrapy: brak pola `tools` i `mcp_servers`, treść w treści żądania, wiersz `agent.model_usage` zapisany |

## 7. Kontrakt API Agenta dla usług Premium


### 7.1 Zasady wspólne

| Element | Ustalenie |
|---|---|
| Uwierzytelnienie | `Authorization: Bearer <access token OIDC Nexus Home>` (ES256, JWKS z `nexus-identity`), `aud=nexus-agent`; usługi Premium wołają API tokenem użytkownika przekazanym dalej albo tokenem wymienionym (RFC 8693) z zachowaniem `sub`; tokeny usług bez użytkownika (`client_credentials`) tylko dla `/api/agent/v1/internal/*`; moduły usług Premium w przeglądarce wołają API Agenta przez proxy BFF swojego pochodzenia (`/api/<id>/v1/agent/*`, token z wymiany `audience=nexus-agent`, `architektura-ai.md`, decyzja „Klient czatu łączy się ze strumieniem SSE `nexus-agent` przez proxy BFF `nexus-ai`”), punkty rozszerzeń w aplikacjach Free i Nexus Home — przez BFF Agenta (`{agent}/api/agent/v1/actions`, ciasteczko `__Host-nexus_agent_session` klienta poufnego `nexus-agent-web`, `fetch` z `credentials: "include"`; CORS z poświadczeniami wyłącznie dla pochodzeń z `registry/apps.json`, `X-Nexus-Request` + kontrola `Origin`; brak sesji → 401 i przejście najwyższego poziomu na `{agent}/api/agent/v1/auth/login?return=<adres>`, które przy aktywnej sesji `nexus-identity` kończy się bez pytania); aplikacja Free nie pośredniczy w żądaniu (krok „Strażnik wyjścia HTTP”); klienci natywni — bezpośrednio tokenem z PKCE |
| Tokeny delegowane do danych aplikacji Free | wydawca: **`nexus-identity`** (`architektura-memory.md`, decyzja „Memory jako jedyny wystawca zgód i punkt decyzji” oraz ustalenie „wymiana tokenu RFC 8693 z decyzją Memory”). `nexus-agent` (moduł `engine/token_exchange.py`) żąda wymiany RFC 8693 na `POST /oauth/token` (`grant_type=urn:ietf:params:oauth:grant-type:token-exchange`, `subject_token` = token użytkownika przebiegu, `audience` = aplikacja, `scope=nexus.<app>.read\|write`, parametry `run_id`, `refs[]`, `incognito`); `nexus-identity` przed wydaniem woła punkt decyzji `POST /api/memory/v1/internal/grants/authorize` w `nexus-memory` i wydaje token tylko przy `allow` (TTL 300 s, do wdrożenia listy cofnięć w `nexus-security` — 60 s; oświadczenia `run_id`, `grant_id`, `grant_kind` ∈ {`standing`, `explicit_ref`}, `refs`); `deny` → 403 `wymagana-zgoda` → karta prośby o zgodę (`POST /api/memory/v1/grant-requests`, interakcja `kind=approval` z `action=grant.request`). Każde użycie tokenu raportowane do `POST /api/memory/v1/internal/access-log` (paczki ≤ 500). Trasa `POST /api/memory/v1/delegations` z poprzedniej wersji **nie istnieje** (usunięta w `architektura-memory.md`). Ta sama wymiana daje token `aud=nexus-memory` dla `/context` i narzędzi pakietu `memory` |
| Sprawdzenie zgód przed przyjęciem przebiegu | **przyjęte** (`architektura-memory.md`, ustalenie „sprawdzenie zgód /grants/check przed przyjęciem przebiegu”): `GET /api/memory/v1/internal/grants/check` przed zapisem przebiegu w `POST /runs` (rozdział „Start przebiegu — kolejność wywołań”, krok 1a); brak zgody stałej na zakres wymagany przez tryb lub punkt → 403 `wymagana-zgoda` z `scopes`, `consent_url`; wymiana tokenu w trakcie przebiegu pozostaje ostatecznym punktem kontroli (zgoda może zostać cofnięta po przyjęciu) |
| Kontrola planu | treść 402 w postaci problemu z `architektura-platnosci.md`, część „Model uprawnień Free/Premium”, rozdział „Odpowiedzi 402 i pokrewne (`application/problem+json`)”: `type=https://danaco-nexus.pl/problemy/wymagany-premium`, `status=402`, `service="agent"`, `feature="agent.runs"`, `reason` ∈ {`plan_without_ai`, `account_trial`, `subscription_ended`}, `upgrade_url`, `request_id`; brak kredytów → 402 `https://danaco-nexus.pl/problemy/brak-kredytow` (treść ustala `architektura-platnosci.md`, część „Płatności, kredyty i rozliczenia”; dziś `brak_kredytow` w `oidc/usluga.py`); biblioteka `nexus-entitlements` (`Depends(entitlements.require_service("agent"))`, `architektura-platnosci.md`, część „Model uprawnień Free/Premium”) |
| Izolacja | zasób innego użytkownika → `404` (jak dziś `api/runs.py:_run`); `org_id` z tokenu ogranicza zasoby przestrzeni organizacji Business |
| Idempotencja | nagłówek `Idempotency-Key` przy `POST /runs` i `POST /tasks`; powtórka w 24 h zwraca ten sam zasób |
| Korelacja | `X-Request-Id` (generowany, gdy brak) w odpowiedzi i dziennikach; `run_id` / `task_id` w każdym zdarzeniu |
| Wersja | ścieżka `/api/agent/v1`; zmiana niezgodna → `v2` równolegle przez co najmniej jedno wydanie `nexus-home` |
| Błędy | `application/problem+json` według katalogu `architektura-nexus.md`, załącznik „Katalog typów błędów (RFC 9457)” (`type`, `title`, `status`, `request_id` i pola typu); kody swoiste Agenta w `errors[].code` przy 422 `walidacja` (`unknown_mode`, `mode_not_allowed`, `agent_not_available`, `field_not_allowed`, `unknown_context_type`), w `conflict` przy 409 i w `reason` przy 403 `brak-uprawnien`; bez treści wyjątków |

### 7.2 Trasy REST

| Metoda | Ścieżka | Zakres | Opis |
|---|---|---|---|
| `GET` | `/api/agent/v1/conversations` | `nexus.agent` | lista rozmów z kursorem (`?cursor=&limit=&source_app=&workspace_id=`), bez incognito; filtr `workspace_id` zwraca rozmowy konta przypięte do przestrzeni (`architektura-workspace.md`, rozdział „Wymagania wobec innych dokumentów”) |
| `POST` | `/api/agent/v1/conversations` | `nexus.agent` | nowa rozmowa: `title?`, `incognito` (wyłącznie tu i przy `POST /runs` bez `conversation_id`; niezmienne przez życie rozmowy), `mode` (z rejestru, rozdział „Tryby przebiegu — zamknięty rejestr z trybami dostarczanymi przez usługi”), `source_app`, `workspace_id?`, `context_refs[]?` (np. `architektura-workspace.md` `workspace:code_session:<id>`) |
| `GET` | `/api/agent/v1/conversations/{conversation_id}` | `nexus.agent` | rozmowa z metadanymi (bez `sdk_session_id`) |
| `PATCH` | `/api/agent/v1/conversations/{conversation_id}` | `nexus.agent` | tytuł, tryb |
| `DELETE` | `/api/agent/v1/conversations/{conversation_id}` | `nexus.agent` | usunięcie: anulowanie trwających przebiegów przed skasowaniem (audyt NISKI „Usunięcie konta kasuje trwające przebiegi”), skasowanie zapisu sesji Agent SDK, zdarzenie `agent.conversation.deleted` dla `memory` |
| `GET` | `/api/agent/v1/conversations/{conversation_id}/messages` | `nexus.agent` | historia wiadomości z kursorem (`?before_id=&limit=`) |
| `GET` | `/api/agent/v1/conversations/{conversation_id}/snapshots` | `nexus.agent` | migawki sesji Agent SDK rozmowy (przekazanie z `GET /api/memory/v1/internal/agent-sessions/{sdk_session_id}/snapshots`: `snapshot_id`, czas, `reason`, rozmiar) |
| `POST` | `/api/agent/v1/conversations/{conversation_id}/restore` | `nexus.agent` | cofnięcie rozmowy do migawki `{snapshot_id}` (`architektura-memory.md`, ustalenie „migawki sesji po przebiegu”): migawka `before_restore`, pobranie wskazanej, podmiana zapisu lokalnego; 409, gdy trwa przebieg; wpis `audit_log` `agent_session.snapshot_restored` zapisuje `memory` |
| `POST` | `/api/agent/v1/runs` | `nexus.agent` | nowy przebieg; pełny schemat wejścia w rozdziale „Wejście `POST /api/agent/v1/runs`”; przed zapisem `GET /api/memory/v1/internal/grants/check` (rozdział „Start przebiegu — kolejność wywołań”, krok 1a) — brak zgody → 403 `wymagana-zgoda` z `scopes`, `consent_url`; gdy w rozmowie trwa przebieg — wiadomość dołącza do niego jako dopisek (dzisiejsze `_dolacz_do_trwajacego`, odpowiedź z `appended: true`); odpowiedź `202 {"run_id","conversation_id","status","appended"}` (`status` = `starting` albo `running`) |
| `GET` | `/api/agent/v1/runs` | `nexus.agent` | lista przebiegów użytkownika z kursorem; filtry `agent_definition_id`, `agent_version_id`, `automation_run_id`, `browser_task_id`, `conversation_id`, `source_app`, `status`, `from`, `to`; pozycja zawiera streszczenie podagentów (z `agenci.py` `summarize_events`, `architektura-agents.md`, decyzja „Zadania w tle bez agenta i podgląd przebiegów z drzewem podagentów przechodzą do `nexus-agent`”) |
| `GET` | `/api/agent/v1/runs/{run_id}` | `nexus.agent` | stan: `status`, `start_s` (czas od przyjęcia do startu), `usage`, `credits_charged`, `credit_limit_per_run`, `error` |
| `GET` | `/api/agent/v1/runs/{run_id}/events` | `nexus.agent` | strumień SSE (rozdział „Zdarzenia SSE przebiegu”), wznowienie `Last-Event-ID` albo `?after=` |
| `POST` | `/api/agent/v1/runs/{run_id}/cancel` | `nexus.agent` | anulowanie: oczekujący od razu `cancelled`, trwający przez `cancel_requested` |
| `POST` | `/api/agent/v1/runs/{run_id}/messages` | `nexus.agent` | dopisek do trwającego przebiegu (`text`, `file_refs[]`) |
| `GET` | `/api/agent/v1/runs/{run_id}/interactions` | `nexus.agent` | otwarte prośby przebiegu (odtworzenie karty po przeładowaniu klienta) |
| `GET` | `/api/agent/v1/interactions?kind=&status=&target_app=` | `nexus.agent` | prośby użytkownika ze wszystkich przebiegów — przede wszystkim `kind=approval&status=open` (karty zatwierdzeń w Nexus AI i w komponencie osadzonym w aplikacji Free; zastępuje dzisiejsze `oczekujace.py`) |
| `POST` | `/api/agent/v1/runs/{run_id}/interactions/{interaction_id}` | `nexus.agent`; dla `kind=approval` z `action` klasy `external_send` (`mail.send`, `chat.send`) token bez `act` i `auth_time` ≤ 15 min | **jedyna** trasa odpowiedzi na prośbę agenta (trasa `/inputs` z `architektura-ai.md` i trasy `/pending-actions/*` nie powstają); treść zależna od `kind`: `selection` — `{points[], negative[], box?, cancel?}` (kształt z `zaznaczenia.py`), `question` — `{text}`, `choice` — `{option_id}`, `approval` — `{decision: "approve"\|"reject"}`; po `approve` wykonanie konektorem z tokenem delegowanym `.write` i wpis `audit_log` `interaction.approved` (po `reject` — `interaction.rejected`); 409, gdy prośba już rozstrzygnięta lub wygasła (prośby blokujące 1 h, `approval` 7 dni) |
| `GET` | `/api/agent/v1/modes` | `nexus.agent` | tryby dozwolone dla `source_app` z tokenu lub parametru (nazwa, opis dla interfejsu, właściciel, wersja) |
| `POST` | `/api/agent/v1/tasks` | `nexus.agent` | zadanie w tle (rozdział „Zadania w tle i programy serwera”): `JobRequest` — `kind` (`program`, `tool`, `vm_session`), `job_type`, `job_type_version?`, `source_service`, `subject_id?`, `payload` (`JobSpec`), `output_folder?`, `billing`, `limits`, `interactive?` (zadanie, na które użytkownik czeka — wyższa waga procesora); `202 {"task_id","status"}` |
| `GET` | `/api/agent/v1/tasks?kind=&job_type=&status=&source_service=` | `nexus.agent` | lista zadań użytkownika |
| `GET` | `/api/agent/v1/program-allowlist?service=` | `nexus.agent` | wpisy listy dozwolonej usługi (walidacja specyfikacji po stronie usług, np. test kroku „`JobSpec` i wykonawca renderów na `kind=program`” planu studio) |
| `POST` | `/api/agent/v1/internal/runs` | token usługi `nexus-agents` (zakres `nexus.agent.internal`, `client_id=nexus-agents`) | przebieg automatyzacji bez tokenu użytkownika: `on_behalf_of_user_id`, obowiązkowe `automation_run_id`, `source_app="agents"`, reszta jak w rozdziale „Wejście `POST /api/agent/v1/runs`” (`architektura-agents.md`, rozdział „Przekazanie profilu do `nexus-agent`” i wymaganie „trasa `POST /api/agent/v1/internal/runs` dla automatyzacji bez tokenu użytkownika”) |
| `POST` | `/api/agent/v1/internal/tasks` | token usługi (`client_credentials`, zakres `nexus.agent.internal`) | kontynuacja kroków zadania usługi: `on_behalf_of_user_id`, `parent_task_id` (ten sam użytkownik i usługa, zakończony ≤ 10 min wcześniej), reszta jak `POST /tasks` (`architektura-studio.md`, wymaganie „kontynuacja kroków renderu tokenem usługi”) |
| `GET` | `/api/agent/v1/tasks/{task_id}` | `nexus.agent` | stan zadania, wyniki (`output_file_refs[]`), zużycie |
| `GET` | `/api/agent/v1/tasks/{task_id}/events` | `nexus.agent` | SSE postępu zadania (`task.started`, `task.progress`, `task.completed`, `task.failed`, `task.cancelled`) |
| `POST` | `/api/agent/v1/tasks/{task_id}/cancel` | `nexus.agent` | anulowanie zadania |
| `GET` | `/api/agent/v1/programs/domains` | `nexus.agent` | dziedziny programów serwera z opisem i liczbą programów (`programy_serwera.dziedziny`) |
| `GET` | `/api/agent/v1/programs?domain=&q=` | `nexus.agent` | programy dziedziny albo wyszukiwanie (`programy_dziedziny`) |
| `GET` | `/api/agent/v1/programs/{name}` | `nexus.agent` | opis szczegółowy i instrukcja programu (`program_instrukcja`) |
| `GET` | `/api/agent/v1/tools?include=agent\|all` | `nexus.agent` (`include=all` — także `nexus.agent.internal`) | rejestr narzędzi: nazwa, opis, składnik właściciel, pakiet z wersją, `visibility` ∈ {`agent`, `conditional`, `task_only`}; domyślnie `include=agent` (74 stale widoczne w stanie docelowym; `nexus-agents` waliduje `allowed_tools` na tej liście) |
| `GET` | `/api/agent/v1/commands` | `nexus.agent` | polecenia „/” w stanie `dozwolone` i `zastapione` (dziś `GET /api/polecenia`) |
| `GET` | `/api/agent/v1/usage?from=&to=` | `nexus.agent` | zużycie przebiegów i zadań użytkownika (do Nexus Wallet i panelu Premium) |
| `GET` | `/api/agent/v1/extension-points?app=` | publiczny, bez tokenu | katalog punktów rozszerzeń (rozdział „Katalog działań Agenta w aplikacjach Free”) |
| `GET` | `/api/agent/v1/internal/resources/conversation/{conversation_id}/access?user_id=` | `nexus.agent.internal`, klient `nexus-workspace-service` | kontrakt `architektura-workspace.md`, rozdział „Trasa sprawdzenia dostępu do zasobu — zależność blokująca kroku „Zasoby””: 200 `{title, owner_user_id}`, gdy rozmowa należy do konta albo jest dołączona do przestrzeni, której konto jest członkiem; inaczej 404 (także rozmowa incognito) |
| `GET` | `/api/agent/v1/internal/model-access` | `nexus.agent.internal`, klient `nexus-platform-service` (panel operatora) | stan dostępu do modeli (rozdział „Dostęp do modeli: Claude Agent SDK, klucz API i limity wydatków”): obecność klucza API bez wartości, wersja Claude Agent SDK, wyłącznik, limity wydatków i ich wykorzystanie, błędy API z 24 h |
| `PUT` | `/api/agent/v1/internal/model-access/spend-limits` | `nexus.agent.internal`, klient `nexus-platform-service` | ustawienie limitów `{scope: global\|app\|user, scope_id, period: day\|month, limit_usd}`; wpis `audit_log` `spend_limit.changed` |
| `POST` | `/api/agent/v1/internal/model-access/pause`, `…/resume` | `nexus.agent.internal`, klient `nexus-platform-service` | wyłącznik dostępu do modeli (rozdział „Dostęp do modeli: Claude Agent SDK, klucz API i limity wydatków”) |
| `GET` | `/api/agent/v1/internal/model-usage?from=&to=&group_by=user\|app` | `nexus.agent.internal`, klient `nexus-billing-service` i `nexus-platform-service` | zużycie modelu z `agent.model_usage`: żetony i `cost_usd` na użytkownika albo aplikację w okresie |
| `POST` | `/api/agent/v1/internal/accounts/{sub}/stop-runs` | wyłącznie `nexus-identity` (token usługi `nexus-identity-service`, `client_credentials`, `aud=nexus-agent`, zakres `nexus.agent.internal`, lista `x-nexus-clients` z jednym klientem) | krok 2 procedury usunięcia konta (`architektura-nexus.md`, rozdział „Cykl życia konta”): przebiegi `starting` → `cancelled`, trwające i zadania → `cancel_requested`, oczekiwanie ≤ 20 s na stan końcowy, blokada nowych przebiegów i zadań konta (401 `konto-nieaktywne`, `reason=deleted`); odpowiedź `200 {"stopped": n, "running": 0}` albo `409 konflikt` z `conflict=runs_in_progress` i liczbą trwających przebiegów (procedura przerwana po stronie `nexus-identity`, konto bez zmian); idempotentne po `deletion_id` |
| zdarzenie | konsument `identity.account.deleted` (grupa `agent.events`) | koperta `identity.account.deleted` (`id`, `subject`, `data.deletion_id`, `data.organization_ids`) | krok 4 procedury (`architektura-nexus.md`, rozdział „Cykl życia konta”): usunięcie w kolejności dane pochodne → główne: katalogi robocze i pamięć budów konta, lokalne zapisy sesji Agent SDK, `tool_calls`, `run_events`, `run_segments`, `task_events`, `tasks`, `interactions`, `runs`, `messages`, `conversations`; migawek w `nexus-memory` nie usuwa (usuwa je `memory` jako konsument tego samego zdarzenia); pseudonimizacja `audit_log` — faza 2 w `nexus-platform`; po usunięciu potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/agent` z `{"deletion_id","result":"deleted"}`; konto nieznane też kończy się potwierdzeniem `deleted`; idempotentne po `deletion_id` (`processed_events`); liczby usuniętych wierszy w dzienniku i metryce, bez zdarzenia na szynie |
| `GET` | `/health/live`, `/health/ready` (port HTTP, bez tokenu, Caddy z zewnątrz `404`); `/metrics` (port wewnętrzny) | — | standard `solutions/12-r12.md` z nazwami z rozstrzygnięcia wiążącego „Kontrola stanu i metryki”: `live` — proces żyje (< 50 ms); `ready` — lekkie kontrole z pamięci podręcznej ≤ 30 s (baza, Valkey, `bwrap` z `--unshare-net`, plasterek, filtr seccomp, katalog programów, ładowanie pakietów narzędzi, trybów i routerów bez kolizji, lista dozwolona programów zsynchronizowana z manifestem, klucz API obecny, limit wydatków globalny i na aplikację ustawiony), 503 z listą nazw nieudanych kontroli; `/metrics` Prometheus |

Zgodność wsteczna w okresie przejścia: `nexus-ai` (składnik `ai`, `architektura-ai.md`) przekierowuje `/api/conversations/*` i `/api/runs/*` na `/api/agent/v1/*`; `nexus-agent` przyjmuje w tym okresie także zakres `nexus.assistant` (dziś jedyny zakres asystenta w `oidc/klienci.py`) jako równoważny `nexus.agent`. Koniec okresu: krok „Nexus One: panel boczny” (Nexus One na nowym API).

### 7.2.1 Wejście `POST /api/agent/v1/runs`

| Pole | Typ | Wymagane | Ustalenie |
|---|---|---|---|
| `conversation_id` | uuid | nie | brak → nowa rozmowa |
| `source_app` | enum | tak | `ai`, `mail`, `one`, `cloud`, `photos`, `calendar`, `contacts`, `password`, `wallet`, `chat`, `search`, `workspace`, `builder`, `studio`, `video`, `audio`, `agents` |
| `mode` | text | nie (domyślnie `chat`) | z rejestru trybów (rozdział „Tryby przebiegu — zamknięty rejestr z trybami dostarczanymi przez usługi”) |
| `input` | obiekt | tak | `text` ≤ 100 000 znaków, `file_refs[]` ≤ 500 (identyfikatory Nexus Cloud), `voice` (bool) |
| `context_refs[]` | lista ≤ 50 | nie | jedna postać z rozdziału „Jedna postać `context_refs`” |
| `incognito` | bool | nie | dozwolone **tylko** bez `conversation_id` (zakłada rozmowę incognito); przy istniejącej rozmowie wartość różna od zapisanej → 409 `konflikt` (`conflict` = `incognito_mismatch`); incognito jest cechą rozmowy (`agent.conversations.incognito`), przebieg ją dziedziczy |
| `agent_definition_id` | uuid | nie | agent specjalistyczny z `nexus-agents`; `nexus-agent` pobiera profil z `GET /api/agents/v1/internal/profiles?refs=&user_id=&run_id=` (instrukcja jako instrukcja systemowa, `mode`, `allowed_tools` przecinane z narzędziami trybu i planu, `subagents_enabled`, `subagent_definition_ids`, `memory_sources`, `data_scopes`, `credit_limit`); profilu nie przyjmuje się od klienta (`architektura-agents.md`, decyzja „Instrukcja agenta przechodzi do przebiegu jako instrukcja systemowa przez profil”, rozdział „Przekazanie profilu do `nexus-agent`”) |
| `agent_version_id` | uuid | nie | przypięta wersja (`refs=<definicja>@<wersja>`); brak → bieżąca wersja rozstrzygana przez `nexus-agents`; `agent_version_id` bez `agent_definition_id` → 422 |
| `automation_run_id` | uuid | nie | tylko z tokenu z `act.client_id=nexus-agents` albo z trasy `POST /api/agent/v1/internal/runs`; od innego klienta → 422 `walidacja` (`code` = `field_not_allowed`); zapis w `agent.runs`, zwrot w zdarzeniach `agent.run.*`; klasa priorytetu `automation` (rozdział „Start bez kolejki i pojemność serwera (decyzja właściciela 04.10.2026)”) |
| `browser_task_id` | uuid | nie | jw.; włącza narzędzie `browser_device_action` w przebiegu |
| `credit_limit_per_run` | int > 0 | nie | limit skuteczny = min(wartość z żądania, `credit_limit` z profilu `architektura-agents.md`, pułap planu `agent.run_credit_cap` z `architektura-platnosci.md`, część „Model uprawnień Free/Premium”); po przekroczeniu strażnik kończy przebieg `failed` z `end_reason=credit_limit` |
| `parent_run_id` | uuid | nie | przebieg potomny (rozdział „Podagenci w przebiegu”) |
| `interactive` | bool | nie | domyślnie `true` dla tokenu użytkownika, `false` dla `automation_run_id`; wyłącznie waga procesora jednostki (rozdział „Start bez kolejki i pojemność serwera (decyzja właściciela 04.10.2026)”), nie kolejność startu |

Trasa `GET /api/agents/v1/definitions?ids=` z wersji pierwszej nie jest używana przez `nexus-agent` (służy tylko interfejsowi). Trasa `GET /api/agents/v1/internal/versions/{id}/profile` z pierwszej wersji `architektura-agents.md` została w `architektura-agents.md` zastąpiona przez `GET /api/agents/v1/internal/profiles?refs=` — przyjęta tutaj.

### 7.2.2 Jedna postać `context_refs` (uzgodnienie `architektura-ai.md`, `architektura-memory.md`, `architektura-workspace.md`, `architektura-builder.md`)

Element: `{"app": "<app>", "type": "<type>", "id": "<id>", "version": "<opcjonalnie>", "account_id": "<opcjonalnie>", "label": "<opcjonalnie>", "content": {…opcjonalnie}}`. Na wejściu przyjmowane są też i normalizowane do obiektu: skrót tekstowy `"<app>:<type>:<id>"` (postać z `architektura-builder.md`) oraz obiekt z polem `ref` w postaci `"nexus:<app>:<type>:<id>"` z dodatkowymi polami (`{"ref":"nexus:ai:page:<sha256>", "url", "title", "content"}` — postać z `architektura-ai.md`, krok „`POST /api/ai/v1/messages` i załączniki”, i `architektura-memory.md`, rozdział „Pamięć agenta między aplikacjami”). Jeden element wskazuje jeden obiekt (lista identyfikatorów `ids` z `architektura-ai.md` nie jest przyjmowana — tyle elementów, ile obiektów). **Treść przekazana** (`content`) wyłącznie dla typów, których treści nie ma na serwerze albo które są poza katalogiem zgód: `one:page`, `one:selection`, **`ai:page`** (kontekst strony z rozszerzenia przeglądarki, panelu osadzonego i udostępnienia w Androidzie — `architektura-ai.md`, wymaganie „typ `ai:page` z treścią przekazaną”, przyjęte) — `url`, `title`, `text` ≤ 60 000 znaków; Treść przekazana trafia do wejścia przebiegu SDK jako dane w ograniczniku z losowym znacznikiem, nigdy jako polecenie (zachowanie `_kontekst_strony`), i nie wymaga tokenu delegowanego ani zgody. Do `GET /api/memory/v1/context` (parametry `ref`) przechodzą wyłącznie elementy `app="memory"` jako `memory_refs` (`nexus:memory:item:<id>`, `nexus:memory:project:<id>`); obiekty pozostałych aplikacji pobierają konektory (`architektura-memory.md`, decyzja „Agent woła `GET /api/memory/v1/context` przy starcie każdego przebiegu”).

| Postać w opracowaniu | Postać wspólna |
|---|---|
| `architektura-ai.md` `{type:"cloud_file", ref}` | `{app:"cloud", type:"file", id}` |
| `architektura-ai.md` `{type:"page", url, title}` (rozszerzenie, panel osadzony, Android) | `{app:"ai", type:"page", id:"<sha256 adresu>", content:{url,title,text}}` (wymaganie „typ `ai:page` z treścią przekazaną”) |
| `architektura-ai.md` `{ref:"nexus:ai:page:<sha256>", url, title, content}` | `{app:"ai", type:"page", id:"<sha256>", content:{url,title,text:content}}` |
| panel boczny Nexus One | `{app:"one", type:"page", id:"<sha256 adresu>", content:{url,title,text}}` |
| `architektura-memory.md` `nexus:memory:item:<id>` w `memory_refs` | `{app:"memory", type:"item", id}` (i odwrotnie przy wywołaniu `/context`) |
| `architektura-ai.md` `{type:"memory_collection", id}` | `{app:"memory", type:"project", id}` |
| `architektura-ai.md` `{type:"memory_items", ids}` | po jednym `{app:"memory", type:"item", id}` na element |
| `architektura-memory.md` `{app:"mail", type:"message", id, version}` | bez zmian |
| `architektura-workspace.md` `{type:"workspace.code_session", id}` | `{app:"workspace", type:"code_session", id}` |
| `architektura-builder.md` `builder:site:<id>`, `builder:template:<ref>` | `{app:"builder", type:"site", id}`, `{app:"builder", type:"template", id}` |
| `architektura-agent-nexus.md` v1 `{"ref":"nexus:<app>:<type>:<id>", …}` | przyjmowane na wejściu i normalizowane; w odpowiedziach API i zdarzeniach wyłącznie postać obiektowa |

Typy dozwolone na aplikację publikuje `GET /api/agent/v1/extension-points` (pole `context_types[]`) i schemat JSON w OpenAPI `nexus-agent`; nieznana para `app:type` → 422 `walidacja` (`code` = `unknown_context_type`).

### 7.3 Zdarzenia SSE przebiegu

Mechanizm bez zmian względem `api/runs.py`: źródłem prawdy jest tabela `agent.run_events` (identyfikator rosnący = `id:` SSE), Valkey tylko budzi strumień (`events.py`, kanał `nexus:run:<id>`), bez Valkey — odpytywanie bazy co 0,25 s; `retry: 2000`, komentarz `: keepalive` co 15 s, paczki po 500 zdarzeń, strumień zamyka się po zdarzeniu końcowym. Nowe: strumień zamyka się z `event: auth.expired`, gdy wygasa token, a klient wznawia z nowym tokenem i `Last-Event-ID` (dziś „otwarty strumień SSE nie wygasa z tokenem” — `integracja-nexus.md` rozdz. 7).

| Zdarzenie v1 | Dzisiejsza nazwa | Dane | Uwagi |
|---|---|---|---|
| `run.accepted` | — (nowe) | `run_id` | przyjęcie; bez pozycji w kolejce (kolejki nie ma) |
| `run.started` | `run.started` | `mode` | |
| `text.block` | `text.block` | `parent_tool_use_id?` | początek bloku tekstu (także podagenta) |
| `text.delta` | `text.delta` | `text`, `parent_tool_use_id?` | |
| `thinking.delta` | `thinking.delta` | `text` | |
| `tool.pending` | `tool.pending` | `name` | |
| `tool.started` | `tool.started` | `tool_use_id`, `name`, `input_preview`, `parent_tool_use_id?` | podagent ma `name="podagent"` |
| `tool.progress` | `tool.progress` | `tool_use_id`, `text` | |
| `tool.finished` | `tool.finished` | `tool_use_id`, `status`, `summary`, `output_file_refs[]`, `duration_ms` | |
| `message.accepted` | `dopisek.odebrany` | `message_id` | dopisek trafił do sesji Agent SDK |
| `interaction.requested` | zdarzenie `zaznaczenie` z `ask_user_selection`; dla `approval` — dziś zapis w `biuro_oczekujace` bez zdarzenia | `interaction_id`, `kind` (`selection`, `question`, `choice`, `approval`), `blocking` (`true` dla trzech pierwszych, `false` dla `approval`), `payload` (dla `selection`: `file_ref`, `media` `image`/`video`, `prompt`; dla `approval`: `action`, `target_app`, `summary` ≤ 300 znaków bez treści), `expires_at` | odpowiedź przez `POST …/interactions/{id}`; zdarzenia `selection.requested` (`architektura-ai.md`) i `pending_action.created` (poprzednia wersja) nie powstają |
| `interaction.resolved` | — (nowe) | `interaction_id`, `status` (`answered`, `approved`, `rejected`, `executed`, `failed`, `cancelled`, `expired`) | zamyka kartę w innych kartach przeglądarki |
| `context.denied` | — (nowe) | `denied_refs[]` (`{app,type,id,reason}`), `grant_request_id?` | z odpowiedzi `/context` (`architektura-memory.md`); karta prośby o zgodę |
| `notice` | `notice` | `text`, `code` | np. streszczenie zamiast zapisu sesji (`history_digest`), przełączenie konta (`account_switched`, bez nazwy konta), brak Memory (`memory_unavailable`) |
| `run.completed` | `run.completed` | `usage`, `credits_charged`, `balance` | końcowe |
| `run.failed` | `run.failed` | `error_code`, `end_reason` (w tym `credit_limit`), `message`, `usage`, `credits_charged` | końcowe |
| `run.cancelled` | `run.cancelled` | `usage`, `credits_charged` | końcowe |

Strumień zadania (`GET /api/agent/v1/tasks/{task_id}/events`, ten sam mechanizm `Last-Event-ID` na tabeli `agent.task_events`): `task.accepted`, `task.started` (`attempt`), `task.step_started` (`step_id`, `program`), `task.progress` (`step_id`, `progress` 0–1, `text` — z wiersza `POSTEP` programu, wzorzec `transkrypcja_proces.py`), `task.step_finished` (`step_id`, `exit_code`, `duration_ms`), `task.completed` (`output_file_refs[]`, `usage`, `provenance`), `task.failed` (`error_code`, `step_id`), `task.cancelled`.

### 7.4 Zdarzenia na szynie — `agent.*`

Szyna zdarzeń pochodzi z tematu „Wspólne dane i synchronizacja”. Koperta według rozstrzygnięcia wiążącego „Koperta zdarzeń” (`architektura-nexus.md`, rozdział „Zdarzenia”): `id`, `type`, `data_version`, `source` (`nexus-agent/api` albo `nexus-agent/worker` — proces, który zapisał zdarzenie), `subject` (`sub` konta), `time`, `request_id`, `data`; `run_id`, `org_id` i `traceparent` przenoszone w `data`. Publikacja przez tabelę `agent.event_outbox` (zapis w tej samej transakcji co zmiana stanu, wysyłka do Valkey Streams przez proces roboczy) — zastępuje dzisiejszy kanał `nexus:run-finished` (`events.py:25`) używany przez Web Push.

| Typ | Kiedy | `data` | Odbiorcy |
|---|---|---|---|
| `agent.run.accepted` | zapis przebiegu | `conversation_id`, `source_app`, `mode`, `parent_run_id`, `agent_definition_id`, `agent_version_id`, `automation_run_id`, `browser_task_id` | `memory` (dziennik), `agents`, obserwowalność |
| `agent.run.started` | start przez proces roboczy | `attempt`, `start_s` | obserwowalność |
| `agent.run.resumed` | wznowienie po restarcie procesu roboczego (ta sama sesja Agent SDK, nowy segment) | `attempt`, `reason` (`worker_restart`) | obserwowalność |
| `agent.run.completed` | koniec `done` | `conversation_id`, `source_app`, `incognito`, `usage`, `credits_charged` (bez tytułu i treści — `notifier` składa tekst z szablonu) | `notifier` (powiadomienia), `memory` (zapis rozmowy do pamięci), `nexus-billing` |
| `agent.run.failed` | koniec `failed` | `error_code`, `end_reason` (`credits`, `plan_cap`, `idle`, `timeout`, `sandbox_unavailable`, `capacity`, `spend_limit`, `model_paused`, `model_api_error`, `internal`) | powiadomienia, obserwowalność |
| `agent.run.cancelled` | koniec `cancelled` | `usage`, `credits_charged` | powiadomienia |
| `agent.task.accepted`, `agent.task.started` | przyjęcie i start zadania | `task_id`, `kind`, `job_type`, `job_type_version`, `source_service`, `subject_id` (np. `render_id`, `build_id` usługi) | usługa zlecająca |
| `agent.task.progressed` | postęp (najwyżej 1 na 5 s na zadanie) | `task_id`, `kind`, `job_type`, `step_id`, `progress` | usługa zlecająca |
| `agent.task.completed` / `agent.task.failed` / `agent.task.cancelled` | koniec zadania w tle | `task_id`, `kind`, `job_type`, `job_type_version`, `source_service`, `subject_id`, `output_file_refs[]`, `usage`, `provenance`, `error_code` | usługa zlecająca, powiadomienia; **zastępuje** nazwy `agent.job.*` z `architektura-studio.md` i `architektura-video.md` (`architektura-studio.md`, rozdział „Zdarzenia”, `architektura-video.md`, rozdział „Zdarzenia”) |
| `agent.interaction.requested` | prośba do użytkownika (blokująca w trakcie pracy w tle albo `approval`) | `interaction_id`, `kind`, `action` (dla `approval`), `target_app` | powiadomienia, aplikacja docelowa (karta zatwierdzenia) |
| `agent.interaction.resolved` | rozstrzygnięcie albo wygaśnięcie prośby; dla `approval` także wynik wykonania | `interaction_id`, `kind`, `action`, `status` | aplikacja docelowa (odświeżenie), powiadomienia |
| `agent.usage.reported` | potwierdzenie raportu zużycia | `segment_id`, `credits`, `billing_usage_id` | obserwowalność (raport marży) |
| `agent.model_spend.threshold_reached` | wykorzystanie limitu wydatków globalnego albo aplikacji przekroczyło 80% albo 100% | `scope` (`global`, `app`), `scope_id`, `period`, `ratio` | obserwowalność, panel operatora |
| `agent.conversation.deleted` | usunięcie rozmowy | `conversation_id` | `memory` |

Odbierane — nazwy ze słownika fundamentu (`architektura-nexus.md`, rozdział „Zdarzenia”, rozstrzygnięcia wiążące „Nazwy zdarzeń”, „Usunięcie konta” i „Eksport danych”), z `architektura-wallet.md` (zdarzenia kredytów) i z `architektura-memory.md`. Usunięcie konta (rozstrzygnięcie wiążące „Usunięcie konta”, `architektura-nexus.md`, rozdział „Cykl życia konta”): `nexus-identity` najpierw synchronicznie woła `/api/agent/v1/internal/accounts/{sub}/stop-runs` (krok 2 procedury); potem `nexus-agent` jako konsument `identity.account.deleted` usuwa dane i potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/agent` — rozdział „Trasy REST”. `nexus-agent` jest zarejestrowany jako odbiorca w tabeli `deletion_consumers` modułu `deletion/` `nexus-identity` (wiersz w rozdziale „Bezpieczeństwo i limity”). Nazwy wycofane wymienia wyłącznie `architektura-nexus.md`, rozdział „Kontrola zgodności dokumentacji i kodu”.

| Zdarzenie | Wydawca | Reakcja `nexus-agent` |
|---|---|---|
| `billing.entitlements.changed` | `nexus-billing` (`architektura-platnosci.md`, część „Model uprawnień Free/Premium”) | unieważnienie pamięci podręcznej uprawnień konta (`data.version`); przy `active=false` — trwające przebiegi kończą bieżącą turę, nowe → 402 `wymagany-premium` (`reason` = `subscription_ended`) |
| `billing.credits.low` | `nexus-billing` | SSE `notice` `credits_low` w trwających przebiegach konta |
| `billing.credits.exhausted` | `nexus-billing` (`architektura-wallet.md`) | strażnik kończy przebiegi konta `end_reason=credits` bez czekania na odpytanie salda |
| `billing.credits.topped_up` | `nexus-billing` (`architektura-wallet.md`) | wznowienie przebiegów zatrzymanych z braku kredytów w ostatnich 24 h (`sesja_po_kredytach_h`) |
| `memory.grant.revoked`, `memory.grant.expired` | `nexus-memory` | unieważnienie pamięci podręcznej `/grants/check` (60 s) i tokenów delegowanych przebiegu; konektory przestają używać zgody |
| `memory.agent_session.snapshotted` | `nexus-memory` | zapis `snapshot_id` i `sha256` ostatniej migawki w `agent.conversations` (pominięcie wysyłki tej samej sumy) |
| `memory.agent_session.deleted` | `nexus-memory` (użytkownik usunął migawki) | wyzerowanie `last_snapshot_id`; zapis lokalny zostaje (należy do rozmowy) |
| `memory.tenant.purged` | `nexus-memory` (90. dzień po utracie Premium, `solutions/13-r13.md`, rozdział „Utrata Premium — jedna oś czasu”) | skasowanie lokalnych zapisów sesji Agent SDK konta (`architektura-memory.md`, ustalenie „migawki sesji po przebiegu”); dane schematu `agent` usuwa ta sama funkcja co przy usunięciu konta, w zakresie danych usługi |
| `identity.session.revoked` | `nexus-identity` | zamknięcie otwartych strumieni SSE sesji zdarzeniem `auth.expired` |
| `identity.account.deleted` | `nexus-identity` (`architektura-nexus.md`, rozdział „Cykl życia konta”) | usunięcie danych konta (rozdział „Trasy REST”, wiersz „konsument `identity.account.deleted`”) i potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/agent` |
| `identity.account.export_requested` | `nexus-identity` (rozstrzygnięcie wiążące „Eksport danych”) | budowa części eksportu, gdy `agent` jest w `required_parts`: `agent/conversations/<conversation_id>.json` i `.md` (bez incognito), `agent/runs.json` (lista przebiegów i zadań z kosztem, bez `run_events`); zapis części `PUT /api/identity/v1/internal/exports/{id}/parts/agent` (ZIP, nagłówek `Repr-Digest: sha-256=…`, termin 72 h); stan części widzi `nexus-identity` po odpowiedzi na `PUT` (bez zdarzenia na szynie) |

### 7.5 Podagenci w przebiegu

- Stan dzisiejszy: narzędzie CLI `Agent`/`Task` z typem `pomocnik` (`runner.agent_definitions`, `SUBAGENT_TYPE`), bez zmiany modelu i bez izolacji (`AGENT_DENY = ["Agent(model:*)", "Agent(isolation:*)"]`), z tymi samymi narzędziami MCP co przebieg; limit `agenci_max_podagentow = 15` (`config.py`).
- Docelowo przebieg z `agent_definition_id` (i opcjonalnie `agent_version_id`) pobiera profil z `GET /api/agents/v1/internal/profiles?refs=&user_id=&run_id=` (`architektura-agents.md` rozdział „Przekazanie profilu do `nexus-agent`”; token usługi `nexus-agent`, zakres `nexus.agents.internal`) przed rezerwacją kredytów i wywołuje Agent SDK z instrukcją profilu jako instrukcją systemową (`system_prompt`); podagenci to definicje `AgentDefinition` w opcji `agents` (`pomocnik` i definicje z `subagent_definition_ids` pobierane tą samą trasą, do 16 pozycji `refs`), bez zmiany modelu i bez izolacji jak dziś; `subagents_enabled=false` wyłącza narzędzie podagentów (`disallowed_tools`). Profil nie jest używany z pamięci podręcznej starszej niż 60 s (`architektura-agents.md`); nadania `data_scopes` mogą zostać cofnięte.
- Podagent nie jest osobnym przebiegiem: jego tekst i narzędzia idą tym samym strumieniem SSE z `parent_tool_use_id`, zużycie wlicza się do przebiegu nadrzędnego. Każde wywołanie API podagenta przechodzi przez proxy modelu z tokenem przebiegu nadrzędnego, ma własną kontrolę salda i własne rozliczenie, przypisane do użytkownika, który uruchomił przebieg.
- Osobny przebieg potomny (`parent_run_id`) służy automatyzacjom `nexus-agents` i zadaniom długim; ma własny SSE, rozliczenie i zdarzenia, a przebieg nadrzędny dostaje `tool.finished` z odwołaniem do `run_id` potomnego.

### 7.6 Raportowanie zużycia kredytów do `nexus-billing`

Dziś: `kredyty.sprawdz_przed_zleceniem` (próg `PROG_ZLECENIA = 1`) przy wysłaniu wiadomości, `kredyty.koszt_przebiegu(usage, narzędzia)` z tabelą `KOSZT_NARZEDZI` i `kredyty.obciaz` po zakończeniu, w tej samej bazie. Docelowo `nexus-agent` nie liczy salda — pyta i raportuje:

| Chwila | Wywołanie `nexus-billing` (temat „Rozliczenia i płatności”) | Skutek |
|---|---|---|
| `POST /runs`, `POST /tasks` | jedna rezerwacja `POST /api/billing/v1/internal/credit-reservations` `{sub, service, estimate, run_id}` (`architektura-nexus.md`, rozdział „Kredyty (kontrakt dla warstwy 3)”): zajmuje kredyty; odpowiedź `reservation_id` albo 402 `brak-kredytow`; odnawianie `…/{reservation_id}/heartbeat` w trakcie przebiegu | zlecenie nie rusza bez rezerwacji; konto rozliczeniowe = konto użytkownika (każde konto płaci za siebie); `credit_limit_per_run` ogranicza kwotę rezerwacji |
| wywołanie narzędzia i koniec segmentu przebiegu (zakończenie, wznowienie po błędzie API, restart) | `POST /api/billing/v1/internal/credit-reservations/{reservation_id}/capture`: po każdym wywołaniu narzędzia `{run_id, tool_call_id, tool, machine_seconds}` z `Idempotency-Key: <run_id>:<tool_call_id>`; na koniec segmentu podsumowanie zużycia modelu z `agent.model_usage` `{run_id, segment_id, user_id, source_app, usage:{model, input_tokens, output_tokens, cache_read_input_tokens, cache_creation_input_tokens, server_tool_use, num_turns, cost_usd}}` (informacyjne; naliczenie za wywołania modelu następuje przy `settle` każdego wywołania, żeby nic nie zostało naliczone dwa razy) z `Idempotency-Key: <run_id>:<segment_id>` | koszt wywołań modelu liczy `nexus-billing` z pól `usage`, cennika modelu i mnożnika marży z konfiguracji, koszt narzędzi programowych — z tabeli stawek przeniesionej z `kredyty.py` (do decyzji „Ceny pozycji niebędących kosztem Anthropic (programy serwera `KOSZT_NARZEDZI`, jednostki mediów)” w `architektura-platnosci.md`); każde wywołanie narzędzia rozliczone raz — naprawa audytu ŚREDNI „Po wznowieniu koszt narzędzi naliczany ponownie” (audyt 06) |
| każde wywołanie API przebiegu | kontrola i rozliczenie wywołania (`…/calls`, `…/calls/{call_id}/settle`, rozdział „Dostęp do modeli: Claude Agent SDK, klucz API i limity wydatków”) | wywołanie bez pokrycia salda nie rusza; zatrzymanie `end_reason=credits`; `GET /api/billing/v1/internal/credit-balances/{sub}` co 60 s służy tylko do odświeżenia paska zużycia i pułapu `credit_limit_per_run` |
| koniec przebiegu, odmowa bez piaskownicy albo z limitu wydatków, przebieg bez wywołania modelu (same polecenia „/”) | `POST /api/billing/v1/internal/credit-reservations/{reservation_id}/release` (zwolnienie reszty kredytów i miejsca) | przy odmowie i przebiegu bez wywołania modelu zero kosztu (jak dziś `odmowa or bez_cli`) |

**Zasada naliczania przy błędzie (decyzja właściciela 04.10.2026, rozszerzona 06.10.2026 na każde wywołanie API):** kredyty liczą się za faktyczne zużycie do chwili przerwania — każdy żeton odczytany i wygenerowany przez model, każde wywołanie narzędzia i każda sekunda programu przed błędem — niezależnie od przyczyny (błąd użytkownika, narzędzia, modelu, platformy, przekroczenie czasu, anulowanie). Ostatni segment przerwany błędem raportuje `capture` z `usage` odczytanym do chwili błędu (`end_reason` w kluczu, `Idempotency-Key: <run_id>:<segment_id>`), dopiero potem `release` reszty rezerwacji. Zużycie 0 jest tylko wtedy, gdy praca nie ruszyła (`capacity`, `sandbox_unavailable`, `agents_unavailable`, `spend_limit` i `model_paused` przed startem, odmowa przed wywołaniem SDK).

Brak odpowiedzi `nexus-billing` przy raporcie: wpis w `agent.event_outbox` ponawiany wykładniczo do skutku; przebieg zamyka się niezależnie (dziś `except Exception` w `runner.py:1532` tylko loguje — zgubione naliczenie).

## 8. Zadania w tle i programy serwera


### 8.1 Rodzaje zadań — zamknięta lista `kind` (rozstrzygnięcie dla wszystkich usług)

Rozstrzygnięcie: `kind` jest zamkniętą listą czterech wartości. Wszystkie rodzaje pracy nazwane w opracowaniach usług (`builder.site.build`, `studio.<operacja>`, `media.render`, `media.probe`, `media.preview`, `media.operation`, `audio.speech`, `audio.transcribe`, `ai.cutout_mask`) są zadaniami **`kind=program`** (jeden program albo `steps[]`) z listą dozwoloną usługi; nazwa pracy w usłudze przechodzi jako etykieta `job_type` (do metryk, rozliczenia, wagi procesora i audytu), nie jako nowy rodzaj. Zgodne z `architektura-builder.md`, rozdział „Generowanie, edycja i podgląd” (rozszerzenie `payload`, bez nowego rodzaju), `architektura-studio.md`, rozdział „Wykonanie operacji programami: `kind=program` i `JobSpec` Studio” (decyzja „Studio nie wystawia `/analysis` ani `/thumbnails`”: brak szablonów `studio.*` w `nexus-agent`) i `architektura-audio.md` (wymaganie „rodzaje zadań `media.*` i `audio.*` oraz wielokrokowy `JobSpec`”: nazwy `media.*`/`audio.*` wewnętrzne w schemacie `media`). Wycofuje to rejestr `nexus_agent.task_kinds` z rozdziału „Repozytorium i moduły” — grupa punktów wejścia nie powstaje.

| `kind` | Zlecający | `payload` | Wykonanie |
|---|---|---|---|
| `agent_run` | wewnętrznie przy `POST /runs` | `run_id` | przebieg Agent SDK (rozdział „Silnik przebiegu (stan dzisiejszy i docelowy)”) |
| `program` | usługi Premium (`builder`, `studio`, `video`, `audio`, `ai`) | `JobSpec` (rozdział „`JobRequest` i `JobSpec` (wiele kroków programów)”); skrót jednoprogramowy w kształcie `UruchomInput` z `tools/programy.py:638` (`program`, `args[]`, `input_file_refs[]`, `text_files{}` ≤ 200 000 znaków, `output_patterns[]`, `as_zip`, `limit_s`, `site_id?`, `project_id?`) = `JobSpec` z jednym krokiem | piaskownica bwrap + proxy sieci (albo bez sieci) + jednostka przejściowa; bez wymogu `program_instrukcja` (dziś `opis_przed_uzyciem=False` dla modułów okna); każdy program kroku musi mieć wpis w `agent.service_program_allowlist` dla `source_service` |
| `tool` | moduły okna usług (dziś `tworczy/zadania.py:start_tool_job`): `ai` (`ocr_documents`, `enhance_document_scan`, `convert_documents`, `write_document`, `translate_document`, `translate_text`, `quick_action`, `inspect_files`), `audio` (`transcribe_audio`); narzędzia obrazu Studio nie przechodzą na `kind=tool` (`architektura-studio.md`, decyzja „8 narzędzi ukrytych przypisanych do `studio`”) | `tool`, `arguments` | narzędzie z rejestru w kontekście zadania (także `visibility=task_only`); wywołanie modelu przez `ToolContext.complete` (rozdział „Wywołanie modelu z narzędzia — `ToolContext.complete`”); zamiast puli wątków API (audyt WYSOKI) |
| `vm_session` | `workspace`, `builder` | `zone` (`windows`, `android`, `linux`), `operations[]` | narzędzie `srodowisko` przez `danaco-srodowisko` |

| Praca nazwana w opracowaniu | Opracowanie | Postać zadania `nexus-agent` | `job_type` | Limit czasu | Na wynik czeka użytkownik (`interactive`) | Sieć |
|---|---|---|---|---|---|---|
| polecenie terminala, klon repozytorium (`code.command`, `code.clone` z wersji 1 `architektura-workspace.md`) | `architektura-workspace.md`, rozdział „Model wykonania terminala, poleceń, klonu i gita” (decyzja „operacje kodu w procesach nexus-workspace przez nexus_agent_sandbox”, wersja 2) | **poza `nexus-agent`**: procesy `nexus-workspace` uruchamiają `bwrap` przez bibliotekę `nexus_agent_sandbox` (rozdział „Repozytorium i moduły”, pakiet `packages/sandbox`) | — | 600 s (`RuntimeMaxSec` jednostki `nexus-workspace-*`) | nie dotyczy | proxy (klon) |
| budowa strony Web Kit | `architektura-builder.md`, rozdział „Generowanie, edycja i podgląd” | `program`, kroki `pnpm install --offline`, `pnpm astro build`; `site_mode=build`, `site_output_dir=dist`, wywołanie zwrotne `PUT /api/builder/v1/internal/builds/{build_id}/artifact` (`tar.zst`) | `builder.site.build` | 900 s | nie | brak |
| operacje Studio (`studio.<operacja>@<wersja>`) | `architektura-studio.md`, rozdział „Wykonanie operacji programami: `kind=program` i `JobSpec` Studio” | `program` z `steps[]` ze zrzutu specyfikacji Studio (kroki `in_process` wykonuje Studio między zadaniami); rejestr i wersjonowanie specyfikacji w repozytorium `nexus-studio` (`operations/specs/<operacja>.yaml`, `spec_version`) | `studio.<operacja>`, `job_type_version` = `spec_version` | ≤ 3600 s | tak dla podglądu 512 px, inaczej nie | brak |
| montaż i animacja | `architektura-video.md` | `program` z `steps[]` (`node`/`chrome` → `ffmpeg`, `manim` → `ffmpeg`) | `media.render` | ≤ 3600 s | nie | brak |
| metadane klipu, fala dźwięku | `architektura-audio.md` | `program` (`ffprobe`, `audiowaveform`) | `media.probe` | 120 s | tak | brak |
| klatka podglądu | `architektura-video.md` | `program` (`ffmpeg`) | `media.preview` | 120 s | tak | brak |
| operacja na pliku (normalizacja, GIF, kadr, rozdzielenie ścieżek, muzyka) | `architektura-video.md` | `program` (jeden albo `steps[]`) | `media.operation` | ≤ 3600 s | nie | brak |
| synteza mowy długiej | `architektura-audio.md` | `program` (`piper`, `python-lektor-*`) | `audio.speech` | ≤ 3600 s | nie | brak |
| transkrypcja pliku | `architektura-audio.md` (decyzja „Transkrypcja plików do 3 h nagrania z limitem zadania 4 h”) | `tool` `transcribe_audio` z pakietu `nexus_audio_agent_tools` albo `program` `python-mowa`/`whisperx` | `audio.transcribe` | **do 14 400 s** (4 h) | nie | brak |
| maska wycinania | `architektura-ai.md` (krok „Wycinanie”) | `program` `sam3` | `ai.cutout_mask` | 600 s | tak | brak |
| opis obrazu, obiekty z ramkami, pytanie o obraz | `architektura-ai.md` (krok „Opis obrazu”) | `program` `florence2` albo `moondream` | `ai.describe_image` | 600 s | tak | brak |

Wspólne: `status` (`starting`, `running`, `completed`, `failed`, `cancelled`), rezerwacja kredytów, wyniki zapisywane do Nexus Cloud w `Nexus/<Usługa>/` (lub `output_folder`) albo — dla `site_mode=build` — wyłącznie przez wywołanie zwrotne usługi; bez limitu równoczesnych zadań na użytkownika (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” w `architektura-nexus.md` — limitem są kredyty; audyt NISKI „Limit zadań modułów twórczych blokuje wszystkie konta naraz” zamknięty brakiem wspólnego limitu); zadania w tabeli `agent.tasks`, start od razu jak przebiegi (rozdział „Start bez kolejki i pojemność serwera (decyzja właściciela 04.10.2026)”).

### 8.2 `JobRequest` i `JobSpec` (wiele kroków programów)

```json
{
  "kind": "program",
  "job_type": "media.render",
  "job_type_version": 3,
  "source_service": "video",
  "subject_id": "1f0c…",
  "interactive": false,
  "payload": {
    "steps": [
      {"id": "frames", "program": "node", "args": ["{input.plan}", "--out", "{out}"],
       "inputs": ["source"], "text_files": {"plan.json": "…"}, "output_patterns": ["*.png"],
       "limit_s": 1800, "heavy": false, "generative": false},
      {"id": "encode", "program": "ffmpeg", "args": ["-framerate", "30", "-i", "{prev.frames.out}/%05d.png", "{out}/film.mp4"],
       "inputs": ["prev:frames"], "output_patterns": ["*.mp4"], "limit_s": 1800, "heavy": false, "generative": false}
    ],
    "input_file_refs": [{"name": "source", "file_ref": "cloud:…"}],
    "final": ["prev:encode"],
    "as_zip": false,
    "network": "none",
    "site_mode": null, "site_output_dir": null,
    "callback": null
  },
  "output_folder": "Nexus/Video/.prace/1f0c…/",
  "billing": {"service": "video", "estimate_credits": 40, "units": {"output_s": 60}},
  "limits": {"timeout_s": 3600}
}
```

| Reguła | Ustalenie |
|---|---|
| Kroki | **1–20 kroków** (wymóg `architektura-video.md`, wymaganie „liczba kroków `steps[]` zadania wielokrokowego”) wykonywanych kolejno w jednym katalogu roboczym i jednej jednostce `nexus-agent-task-<task_id>`; niepowodzenie kroku kończy zadanie `failed` z `step_id`; `steps[]` zastępuje skrót jednoprogramowy (`architektura-studio.md`, rozdział „Wykonanie operacji programami: `kind=program` i `JobSpec` Studio”); pliki pośrednie zostają w katalogu roboczym zadania i nie trafiają do Cloud. Uzasadnienie liczby 20: kroki dzielą jedną jednostkę przejściową i jeden limit `timeout_s`, więc liczba kroków nie zwiększa zużycia zasobów ponad limit zadania; łańcuchy `architektura-studio.md` (operacje Studio ze zrzutu specyfikacji) i `architektura-video.md` (klatki → kodowanie → miks dwuprzebiegowy → normalizacja → podgląd) mieszczą się w 20 z zapasem; powyżej 20 specyfikacja usługi dzieli pracę na zadania kontynuowane przez `parent_task_id` |
| Podstawienia | wyłącznie `{input.<name>}`, `{prev.<id>.out}`, `{out}`, `{workdir}`, `{param.<nazwa>}` (wartości już zwalidowane przez usługę); bez powłoki — `sh`, `bash`, `python -c` nie mają wpisów list dozwolonych usług |
| Limit czasu | `limit_s` kroku 10–3600; `limits.timeout_s` (suma) ≤ `max_timeout_s` z listy dozwolonej (domyślnie 3600, dla wpisów `audio`/`python-mowa`, `audio`/`whisperx` i `kind=tool` `transcribe_audio` — 14 400 s; `architektura-audio.md`, wymaganie „limit 4 h transkrypcji”); `RuntimeMaxSec` jednostki = `timeout_s` + 60 |
| Ciężkie kroki | `heavy=true` tylko dla wpisów z `heavy_allowed`; krok startuje od razu we własnej jednostce z limitem pamięci ciężkiego modelu, bez wspólnej blokady `ciezki_model` — kilka ciężkich modeli działa równolegle |
| Pochodzenie | po kroku z `generative=true` (albo rozpoznanym przez `pochodzenie.generatywny`) wykonawca uruchamia `provenance.oznacz` na jego wynikach |
| Sieć | `network` ∈ {`none`, `proxy`}; `proxy` tylko, gdy wpis listy dozwolonej ma `network=proxy` (`architektura-video.md`, rozdział „Bezpieczeństwo i limity”: `video`, `audio` bez sieci) |
| Wynik | pliki z `final` do `output_folder` w Cloud (`output_file_refs[]`), albo `callback` (`PUT` na trasę wewnętrzną usługi tokenem usługi `nexus-agent`, archiwum `tar.zst`) |
| Rozliczenie | `billing.service` i `billing.units` przekazywane do rezerwacji i raportu (`architektura-video.md`, wymaganie „podwójne rozliczanie trybu głosowego”, `architektura-studio.md`, wymaganie „cennik usługi `studio` po `billing.units.operation` zadań `kind=program`”); `estimate_credits` ≤ saldo, inaczej 402 |
| Kontynuacja bez tokenu użytkownika | `POST /api/agent/v1/internal/tasks` dla tokenu usługi (`client_credentials`, zakres `nexus.agent.internal`) z `on_behalf_of_user_id` i `parent_task_id` — przyjmowane, gdy `parent_task_id` należy do tego samego użytkownika i usługi i zakończył się ≤ 10 min wcześniej (`architektura-studio.md`, wymaganie „kontynuacja kroków renderu tokenem usługi”) |
| Idempotencja | `Idempotency-Key` (np. `<render_id>:<step_id>:<attempt>`), 24 h |

### 8.3 Start bez kolejki i pojemność serwera (decyzja właściciela 04.10.2026)

Przebiegi i zadania nie czekają w kolejce. Nie ma klas priorytetu, pozycji w kolejce, starzenia, podziału miejsc między konta ani limitu liczby prac konta w toku (`architektura-nexus.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” — limitem są kredyty).

| Element | Ustalenie |
|---|---|
| Start | przyjęcie (`POST /runs`, `POST /tasks`) zapisuje wiersz w stanie `starting` i budzi proces roboczy (`NOTIFY nexus_agent_start`); proces roboczy od razu uruchamia jednostkę przejściową (`nexus-agent-run-*`, `nexus-agent-task-*`) i ustawia `running`; czas od przyjęcia do startu ≤ 1 s (p99) |
| Liczba prac naraz | bez stałej liczby miejsc procesu roboczego i bez limitu na konto klienta; każda praca ma własną jednostkę z limitami z rozdziału „Limity jednostek przejściowych (wartości startowe, konfiguracja `nexus-agent`; wszystkie w `nexus-agent-runs.slice`)” |
| Podział procesora | gdy prac jest więcej niż rdzeni, wszystkie działają równocześnie i dzielą procesor przez wagi `CPUWeight` jednostek: praca, na którą czeka użytkownik (przebieg z tokenu użytkownika, zadanie z `interactive=true` — `media.probe`, `media.preview`, `ai.cutout_mask`, `ai.describe_image`, podgląd Studio), ma wagę 400, automatyzacje 200, pozostałe zadania 100; nikt nie czeka na start, praca w tle najwyżej zwalnia |
| Pamięć | suma `MemoryMax` jednostek ograniczona plasterkiem `nexus-agent-runs.slice` (pamięć serwera − rezerwa usług); przed startem proces roboczy sprawdza, czy wolna pamięć plasterka mieści limit pracy |
| Brak pojemności | gdy pamięć plasterka nie mieści nowej pracy: przebieg lub zadanie kończy się od razu `failed` z `end_reason=capacity` (praca nie ruszyła, więc nie ma zużycia do naliczenia), z komunikatem „Nie udało się uruchomić zadania. Spróbuj ponownie za chwilę.” (bez wskazywania przyczyny klientowi) i alertem operatora; praca nie jest odkładana do kolejki |
| Zapobieganie brakowi pojemności | alert operatora przy zajętości pamięci plasterka ≥ 70% przez 5 min; tygodniowy raport szczytowej zajętości w panelu operatora (krok „Panel operatora — API” planu platformy); dołożenie pamięci serwera — decyzja właściciela (plan główny, decyzja „Dostęp do modeli Claude i pojemność serwera”) |
| Blokada rozmowy | jedna rozmowa ma najwyżej jeden przebieg w toku (unikalny indeks `running`); kolejna wiadomość w tej rozmowie dołącza do trwającego przebiegu jako dopisek, nie czeka |

### 8.4 `agent.service_program_allowlist`

Lista ładowana przy wdrożeniu z plików `allowlist/<service>.yaml` w artefaktach usług przypiętych w manifeście budowy głównej (`architektura-studio.md`, wymaganie „Studio używa `kind=program` z wieloetapowym `JobSpec` po swojej stronie”); polecenie `nexus-agent-admin allowlist sync --manifest <plik>` zastępuje wiersze usługi w jednej transakcji; zmiana listy = nowe wydanie usługi. Program spoza listy → 403 `brak-uprawnien` (`reason` = `program_not_allowed`) z polami `program`; program nieistniejący w katalogu `/danaco-nexus/danaco-programs` → wiersz odrzucony przy synchronizacji (`/health/ready` 503).

| `service` | Programy (`program`, wzorzec `*` na końcu dozwolony) | `heavy_allowed` | `network` | `max_timeout_s` | Źródło |
|---|---|---|---|---|---|
| `agent-nexus` (narzędzie `run_program` w przebiegu) | `*` poza `programy_serwera.UKRYTE` i `NIEURUCHAMIALNE`; wymagany opis (`program_instrukcja`) | tak (wg `CIEZKIE`) | `proxy` | 3600 | `tools/programy.py` |
| `ai` | `sam3`, `florence2`, `moondream` (`architektura-ai.md`, wymaganie „lista dozwolona ai: sam3, florence2, moondream”: przyjęte) | `sam3` (`florence2` i `moondream` bez `heavy`) | `none` | 600 | `architektura-ai.md`, kroki „Wycinanie” i „Opis obrazu”; `rejestr/ai.json`, `rejestr/wideo.json` |
| `builder` | `pnpm` | nie | `none` | 900 | `architektura-builder.md`, rozdział „Generowanie, edycja i podgląd” |
| `studio` | `rembg`, `transparent-background`, `pymatting`, `realesrgan`, `iopaint`, `danaco-twarze`, `sd-cpp`, `sd-cpp-serwer`, `ocena-estetyki`, `magick`, `potrace`, `python-druk`, `svgo`, `svglint`, `resvg`, `inkscape`, `rsvg-convert`, `collink`, `tificc`, `transicc`, `scribus`, `okolors`, `pastel`, `apca-kontrast`, `python-kolor`, `kroje-szukaj`, `pyftsubset`, `hb-view`, `python-brand-yml`, `favicons`, `pwa-asset-generator`, `oslllo-svg-fixer`, `fantasticon`, `svg-sprite`, `qr-marka`, `segno`, `logo3d`, `mockup`, `exiftool`, `c2patool`, `cjpegli`, `mozjpeg-cjpeg`, `cwebp`, `avifenc`, `cjxl`, `oxipng`, `pngquant`, `vips` | `rembg`, `transparent-background`, `realesrgan`, `iopaint`, `sd-cpp`, `sd-cpp-serwer`, `danaco-twarze`, `logo3d`, `mockup`, `ocena-estetyki` | `none` | 3600 | `architektura-studio.md`, rozdział „Katalog operacji i programy serwera”, `allowlist/studio.yaml`; wykluczone: `flux-kontext`, `colormind`, `vectorizer-ai` |
| `video` | `ffprobe`, `ffmpeg`, `node`, `chrome`, `manim`, `anim-klatki`, `lottie-convert`, `glaxnimate`, `python-lottie`, `verthor`, `gifski`, `ffmpeg-quality-metrics`, `MP4Box`, `shaka-packager`, `audiowaveform`; etap 2: `melt`, `pycaps` | `pycaps` (etap 2) | `none` | 3600 | `architektura-video.md`, rozdział „Programy”; wykluczone do decyzji licencyjnej: `remotion`, `hyperframes` (`architektura-video.md`, decyzja „`remotion` poza usługą do decyzji właściciela”) |
| `audio` | `piper`, `python-lektor-lekkie`, `python-lektor-chatterbox`, `python-lektor-voxcpm`, `python-lektor-f5`, `python-mowa`, `whisperx`, `ffmpeg`, `ffmpeg-normalize`, `sox`, `opusenc`, `lame`, `flac`, `deep-filter`, `demucs`, `python-stable-audio`, `acestep-ace-lm`, `acestep-ace-synth`, `aubio`, `audiowaveform`, `rubberband`, `tone-render` | `python-lektor-*`, `whisperx`, `demucs`, `python-stable-audio`, `acestep-*` | `none` | 3600; `python-mowa`, `whisperx`: 14 400 | `architektura-audio.md`, rozdział „Silniki audio”; wykluczony `lektor-omnivoice` |
| `workspace`, `memory`, `agents` | brak wpisów (praca kodu w procesach `nexus-workspace` przez `nexus_agent_sandbox`; maszyny przez `kind=vm_session`) | — | — | — | `architektura-workspace.md`, decyzja „operacje kodu w procesach nexus-workspace przez nexus_agent_sandbox” |

### 8.5 Programy serwera `/danaco-nexus/danaco-programs`

| Warstwa | Dziś (kod) | Docelowo |
|---|---|---|
| Katalog | `katalog/rejestr/*.json` (15 dziedzin), `katalog/dzialy.json`, `katalog/skille/<id>/SKILL.md` z `indeks.json`, `katalog/maszyny.json`; czytane przy każdym przebiegu (`programy_serwera.py`), 1174 programy | bez zmian; odczyt wpisów pojedynczo z pominięciem i zalogowaniem błędnych (audyt ŚREDNI „Jeden błędny wpis zatrzymuje wszystkie przebiegi”); metryka `nexus_agent_program_catalog_errors` |
| Wiedza agenta | 1) drzewo dziedzin w instrukcji serwera MCP (limit `LIMIT_OPISOW_MCP = 16_000` znaków); 2) `server_programs`; 3) `program_instrukcja`; `run_program` odrzuca program bez pobranego opisu (`oznacz_opisany`, `_wymagaj_opisu`), także wewnątrz skryptów powłoki | bez zmian |
| Wywołanie | `run_program`: kopia plików do katalogu roboczego, `bwrap` z proxy, środowisko programów (`srodowisko_programow`, pamięć budów konta 6 GB), zbieranie wyłącznie zwykłych plików, limit wyników 1,5 GB / 40 plików | dodatkowo jednostka przejściowa i wyniki do Cloud |
| Ciężkie modele | `ciezki_model` (`tools/common.py:190`): `flock` na jednym pliku (jeden ciężki model naraz, pozostałe czekają), rozpoznanie po wzorcach `CIEZKIE`, `SRODOWISKA_CIEZKIE`, `KATALOGI_CIEZKIE` | **blokada `flock` usunięta** (bez oczekiwania); rozpoznanie po tych samych wzorcach (także w `text_files` i w skryptach powłoki przez `polecenia_skryptu`) służy wyłącznie do nadania jednostce limitu pamięci ciężkiego modelu; metryka `nexus_agent_heavy_runs_active` |
| Niedostępne | `programy_serwera.UKRYTE` (`claude`, `stalwart`, …), `NIEURUCHAMIALNE` | bez zmian |

### 8.6 Limity jednostek przejściowych (wartości startowe, konfiguracja `nexus-agent`; wszystkie w `nexus-agent-runs.slice`)

| Jednostka | `MemoryMax` | `CPUQuota` | `TasksMax` | `RuntimeMaxSec` |
|---|---|---|---|---|
| przebieg (`nexus-agent-run-*`), domyślnie | 4G (wg planu, `solutions/13-r13.md`) | 400% | 512 | limit czasu przebiegu z trybu i planu |
| przebieg trybu `code` | 8G | 400% | 1024 | jw. |
| zadanie `program` lekkie (`nexus-agent-task-*`) | 4G | 200% | 256 | `limits.timeout_s` + 60 |
| zadanie `program` z krokiem `heavy` | 20G | 1600% | 512 | `limits.timeout_s` + 60 (do 14 460 s) |
| zadanie `tool` | 4G | 200% | 256 | 3600 + 60 (`transcribe_audio`: 14 460) |

### 8.7 Rejestr licencji modeli `modele.yaml` i kontrola `sprawdz-licencje-modeli.py` (wymagania „Licencje modeli i oznaczanie” z `solutions/13-r13.md` i krok „Licencje modeli generatywnych”)

| Element | Ustalenie |
|---|---|
| Plik | `nexus-agent/modele.yaml` (wersjonowany z repozytorium, wydawany w artefakcie `nexus_agent`); wpis: `plik` (ścieżka w `/danaco-nexus/danaco-programs/modele/*`), `sha256`, `licencja` (SPDX albo nazwa), `commercial_ok` (domyślnie `false` dla nowych wpisów — wymaganie „nowe wpisy `commercial_ok=false` do przeglądu”), `zrodlo_karty`, `przeglad` (`data`, `kto`), opcjonalnie `warunek` (licencja ograniczona, np. Remotion), `programy[]` (nazwy programów z `/danaco-nexus/danaco-programs`, które z wag korzystają); schemat JSON `schemas/modele.schema.json` |
| Kontrola CI | `scripts/sprawdz-licencje-modeli.py` w kontroli jakości repozytorium `nexus-agent`: (1) walidacja `modele.yaml` schematem; (2) dla każdego pliku `allowlist/<service>.yaml` z manifestu budowy głównej i dla każdej specyfikacji kroków z klasą `model` (`generative=true` albo program w `CIEZKIE`) — każdy program odwołujący się do wag ma wpis z `commercial_ok=true`; (3) `--raport` wypisuje wpisy bez przeglądu; kod wyjścia ≠ 0 przy naruszeniu (przypadki wzorcowe wymagania „szablon usługi Premium tylko z wagami i programami `commercial_ok=true`”: `flux-kontext`, `rembg` z `bria-rmbg`, `lektor-omnivoice` → kod ≠ 0) |
| Kontrola w czasie wykonania | `programs/model_licenses.py`: przed krokiem z klasą `model` wykonawca liczy SHA-256 pliku wag (wynik w pamięci podręcznej po `inode` i `mtime`) i porównuje z `modele.yaml`; niezgodność albo `commercial_ok=false` → krok i zadanie `failed` z `error_code=model_license_blocked`, wpis `audit_log` `model_license.blocked` |
| Oznaczanie wyników | krok końcowy każdego szablonu z klasą `model` — `provenance.oznacz` (rozdział „Piaskownica bwrap, proxy sieci i most MCP”); szablon bez klasy `model` nie oznacza (wymaganie „materiał wyłącznie użytkownika bez oznaczenia AI”) |
| Publikacja | eksport `modele.yaml` → publiczny wykaz modeli i licencji na witrynie (`solutions/13-r13.md`, wymaganie „publiczny wykaz modeli z `modele.yaml`”, właściciel strony `witryna`) |
| Test | `tests/piaskownica/test_szablony_generatywne_oznaczone.py` (wymaganie „oznaczanie pochodzenia treści generatywnych”): dla każdego szablonu z klasą `model` na danych testowych znacznik IPTC obecny; `sprawdz-licencje-modeli.py` kod 0 |

## 9. Punkty rozszerzeń w aplikacjach Free


### 9.1 Katalog działań Agenta w aplikacjach Free

Źródłem katalogu są deklaracje aplikacji Free (`extensions/premium.json` każdej aplikacji, `architektura-nexus.md`, załącznik „Punkty rozszerzeń Premium”). Agent Nexus nie dodaje punktów od siebie: rejestruje w `extensions.json` działania dla tych deklaracji, w których `premium_provider = agent`. Działania z innym dostawcą (`ai`, `memory`, `studio`, `agents`) rejestrują te usługi; wykonanie i tak przechodzi przez przebieg albo zadanie `nexus-agent`. Każde działanie wymaga `nexus_plan=premium` i `nexus_active=true`; zakres danych spoza obiektu wskazanego w punkcie nadaje zgoda w Nexus Memory (`architektura-memory.md`). „Zapis” oznacza zawsze propozycję zatwierdzaną przez użytkownika (rozdział „Kontrakt osadzenia”, wiersz „Zapisy”).

| Aplikacja | `extension_id` | `free_behavior` | `premium_provider` | Zakresy (`required_scopes`) | Działanie Agenta |
|---|---|---|---|---|---|
| Mail | `mail.compose.draft_assist` | `teaser` | `agent` | `nexus.agent`, `nexus.mail.write` | szkic albo poprawa tonu w edytorze; zapis jako szkic |
| Mail | `mail.thread.summarize` | `teaser` | `agent` | `nexus.agent`, `nexus.mail.read` | streszczenie wątku |
| Mail | `mail.message.reply_draft` | `teaser` | `agent` | `nexus.agent`, `nexus.mail.write` | szkic odpowiedzi; wysłanie tylko przez prośbę `approval` (`mail.send`) |
| Mail | `mail.message.extract_actions` | `hidden` | `agent` | `nexus.agent`, `nexus.mail.read`, `nexus.calendar.write` | terminy i zadania z wiadomości jako propozycje w kalendarzu |
| Mail | `mail.inbox.prioritize` | `hidden` | `agent` | `nexus.agent`, `nexus.mail.read` | zadanie w tle: kolejność ważności skrzynki |
| One | `one.newtab.ask` | `hidden` | `agent` | `nexus.agent` | rozmowa z agentem od pustej karty |
| One | `one.sidebar.agent` | `teaser` | `agent` | `nexus.agent` | panel boczny: pytania o stronę (`one:page` z `content`) |
| One | `one.page.ask` | `hidden` | `agent` | `nexus.agent` | pytanie o zaznaczenie lub stronę z menu kontekstowego |
| One | `one.page.selection_bar` | `hidden` | `agent` | `nexus.agent` | wyjaśnienie zaznaczenia z paska zaznaczenia |
| One | `one.page.translate` | `hidden` | `agent` | `nexus.agent` | tłumaczenie strony |
| One | `one.page.summarize` | `hidden` | `agent` | `nexus.agent` | streszczenie strony |
| One | `one.search.answer` | `hidden` | `agent` | `nexus.agent` | odpowiedź nad wynikami wyszukiwania |
| One | `one.browser.actor` | `hidden` | `agents` | `nexus.agent`, `nexus.agents` | działania w karcie przeglądarki (`architektura-agents.md`); przebieg z `browser_task_id` |
| Cloud | `cloud.file.summarize` | `teaser` | `ai` | `nexus.agent`, `nexus.cloud.read` | streszczenie pliku (tryb `documents`) |
| Cloud | `cloud.file.ask` | `teaser` | `agent` | `nexus.agent`, `nexus.cloud.read` | pytania o plik |
| Cloud | `cloud.file.send_to_agent` | `teaser` | `agent` | `nexus.agent`, `nexus.cloud.read` | przekazanie pliku do rozmowy w Nexus AI |
| Cloud | `cloud.folder.ask` | `teaser` | `agent` | `nexus.agent`, `nexus.cloud.read` | pytania o zawartość folderu |
| Cloud | `cloud.file.extract_text` | `hidden` | `ai` | `nexus.agent`, `nexus.cloud.write` | tekst z dokumentu lub skanu jako nowy plik obok |
| Cloud | `cloud.image.edit_assist` | `hidden` | `studio` | `nexus.agent`, `nexus.cloud.write` | edycja obrazu (narzędzie `studio_render`, `architektura-studio.md`, decyzja „wygaszenie narzędzi ukrytych Studio”) |
| Photos | `photos.library.search_by_content` | `teaser` | `memory` | `nexus.agent`, `nexus.photos.read` | wyszukiwanie zdjęć po treści |
| Photos | `photos.album.auto_create` | `teaser` | `agent` | `nexus.agent`, `nexus.photos.write` | propozycja albumu z okresu |
| Photos | `photos.people.group_faces` | `hidden` | `studio` | `nexus.agent`, `nexus.photos.read` | grupowanie twarzy |
| Photos | `photos.photo.describe` | `hidden` | `ai` | `nexus.agent`, `nexus.photos.read` | opis zdjęcia (`describe_image`) |
| Photos | `photos.photo.enhance` | `teaser` | `studio` | `nexus.agent`, `nexus.photos.write`, `nexus.cloud.write` | retusz i usunięcie tła; wynik jako nowa wersja w Cloud |
| Calendar | `calendar.event.schedule_assist` | `teaser` | `agent` | `nexus.agent`, `nexus.calendar.write` | propozycja terminu spotkania |
| Calendar | `calendar.week.plan_assist` | `hidden` | `agent` | `nexus.agent`, `nexus.calendar.write` | plan tygodnia jako propozycje wydarzeń i zadań |
| Calendar | `calendar.event.prepare_brief` | `hidden` | `agent` | `nexus.agent`, `nexus.calendar.read` | przygotowanie do spotkania |
| Calendar | `calendar.task.plan_day` | `teaser` | `agent` | `nexus.agent`, `nexus.calendar.write` | plan dnia z zadań |
| Calendar | `calendar.note.summarize` | `teaser` | `agent` | `nexus.agent`, `nexus.calendar.read` | streszczenie notatki |
| Calendar | `calendar.note.extract_tasks` | `hidden` | `agent` | `nexus.agent`, `nexus.calendar.write` | zadania z notatki jako propozycje |
| Calendar | `calendar.event.delete_approval` | `hidden` | `agent` | `nexus.agent`, `nexus.calendar.write` | karta zatwierdzenia prośby `approval` z `action=calendar.delete` |
| Contacts | `contacts.contact.enrich` | `teaser` | `agent` | `nexus.agent`, `nexus.contacts.write`, `nexus.mail.read` | uzupełnienie karty z poczty jako propozycja |
| Contacts | `contacts.duplicates.resolve_assist` | `hidden` | `agent` | `nexus.agent`, `nexus.contacts.write` | propozycja scalenia; scalenie tylko przez prośbę `approval` (`contacts.merge`) |
| Contacts | `contacts.group.suggest` | `hidden` | `agent` | `nexus.agent`, `nexus.contacts.write` | propozycje grup |
| Contacts | `contacts.contact.relationship_brief` | `teaser` | `agent` | `nexus.agent`, `nexus.contacts.read`, `nexus.mail.read`, `nexus.calendar.read` | historia kontaktu z poczty i kalendarza |
| Password | `password.audit.explain` | `teaser` | `agent` | `nexus.agent` | wyjaśnienie ryzyka na licznikach kontroli przekazanych w `data` slotu (bez nazw wpisów, adresów i haseł) |
| Password | `password.audit.change_plan` | `hidden` | `agent` | `nexus.agent`, `nexus.password.agent_shares` | plan zmian haseł z udziału `agent-shares` wskazanego przez użytkownika (domeny i kody problemów, bez haseł) |
| Password | `password.generator.site_rules` | `hidden` | `agent` | `nexus.agent` | wymagania serwisu co do haseł; adres wpisuje użytkownik (`user_input`) |
| Wallet | `wallet.spending.analyze` | `teaser` | `agent` | `nexus.agent`, `nexus.wallet.read`, `nexus.billing` | podsumowanie transakcji z okresu |
| Wallet | `wallet.pass.import_from_mail` | `teaser` | `agent` | `nexus.agent`, `nexus.mail.read`, `nexus.wallet.write` | bilety z poczty jako propozycje przepustek |
| Wallet | `wallet.subscriptions.review` | `hidden` | `agent` | `nexus.agent`, `nexus.mail.read` | przegląd subskrypcji z poczty |
| Wallet | `wallet.invoice.explain` | `hidden` | `agent` | `nexus.agent`, `nexus.billing` | wyjaśnienie faktury |
| Chat | `chat.thread.summarize` | `teaser` | `agent` | `nexus.agent`, `nexus.chat.read` | streszczenie nieprzeczytanych |
| Chat | `chat.message.translate` | `teaser` | `ai` | `nexus.agent`, `nexus.chat.read` | tłumaczenie wiadomości (`translate_text`) |
| Chat | `chat.compose.draft_assist` | `hidden` | `agent` | `nexus.agent`, `nexus.chat.write` | szkic odpowiedzi; wysłanie tylko przez prośbę `approval` (`chat.send`) |
| Chat | `chat.conversation.ask_agent` | `hidden` | `agent` | `nexus.agent`, `nexus.chat.read` | pytanie o rozmowę; wynik widzi tylko wywołujący |
| Search | `search.results.answer` | `teaser` | `agent` | `nexus.agent`, `nexus.search.read` | odpowiedź z wyników |
| Search | `search.results.semantic` | `teaser` | `memory` | `nexus.agent`, `nexus.search.read`, `nexus.memory.read` | wyszukiwanie znaczeniowe w Memory |
| Search | `search.box.ask_agent` | `hidden` | `agent` | `nexus.agent`, `nexus.search.read` | przejście z pola wyszukiwania do panelu Agenta |
| Search | `search.result.summarize` | `hidden` | `agent` | `nexus.agent`, `nexus.search.read` | streszczenie wyniku |
| Home | `home.dashboard.agent` | `hidden` | `agent` | `nexus.agent` | karta Agenta na panelu startowym (`dashboard_card`, `architektura-home.md`) |

Szczegóły miejsca (`place`), dane slotu (`data[]`) i teksty interfejsu ustalają pliki aplikacji (rozdział „Punkty rozszerzeń Premium” każdej z nich); przy rozbieżności obowiązuje plik aplikacji. Manifest `GET /api/agent/v1/extension-points?app=<id>` to widok tylko do odczytu z `registry/extensions.json` budowy głównej dla działań z dostawcą `agent`: `extension_id`, `app`, `place`, `title_key`, `context_types[]`, `required_scopes[]`, `default_mode`, `free_behavior`. Punkt wzmianki agenta w rozmowie Chat nie istnieje: działania agenta w Chat wywołuje wyłącznie użytkownik z Premium, a wynik widzi tylko on.

### 9.2 Kontrakt osadzenia

| Element | Ustalenie |
|---|---|
| Slot w aplikacji Free | komponent `ExtensionSlot` z `@nexus/design-shell` (React) i `<nx-extension-slot>` (Lit, dla WebUI Nexus One): atrybuty `extension-id` i `data` (JSON zgodny z `data[]` deklaracji); slot nie zawiera kodu agenta |
| Rejestracja punktu i działania | aplikacja Free deklaruje miejsca w `extensions/premium.json` swojego repozytorium (`id`, `place`, `action`, `title_key`, `data[]`, `user_input`, `required_scopes`, `free_behavior`, `funnel`, `premium_provider`, `status`; `architektura-nexus.md`, załącznik „Punkty rozszerzeń Premium”); `nexus-agent` rejestruje w `extensions.json` działania dla deklaracji z `premium_provider = agent`: `extension_id` (identyfikator z deklaracji aplikacji), `action` (`method` = `POST`, `path` = `/api/agent/v1/actions`, `kind` ∈ {`inline`, `panel`, `task`}), `requires` (plan, usługa `agent`, zakresy); budowa główna składa oba pliki w `registry/extensions.json`; manifest `GET /api/agent/v1/extension-points` i pliki aplikacji porównuje test kontraktowy (krok „Rejestracja działań Agenta dla deklaracji aplikacji Free i Nexus Home”) |
| Kontrola planu po stronie klienta | slot powłoki (`@nexus/design-shell`) pokazuje działanie wyłącznie, gdy kontekst powłoki (`GET /api/<id>/v1/shell/context` aplikacji gospodarza) ma `plan=premium` i `agent` w `services`; bez tego slot zachowuje się według `free_behavior` (`teaser` — zaślepka z odnośnikiem `{home}/premium?from=<extension_id>` i zdarzeniem lejka, `hidden` — brak węzła DOM) i nie pobiera niczego z warstwy 3; z Premium kliknięcie wysyła `POST /api/agent/v1/actions` do BFF Agenta (`{agent}/api/agent/v1/actions`, ciasteczko `__Host-nexus_agent_session` klienta poufnego `nexus-agent-web`, `fetch` z `credentials: "include"`; CORS z poświadczeniami wyłącznie dla pochodzeń z `registry/apps.json`, `X-Nexus-Request` + kontrola `Origin`; brak sesji → 401 i przejście najwyższego poziomu na `{agent}/api/agent/v1/auth/login?return=<adres>`, które przy aktywnej sesji `nexus-identity` kończy się bez pytania) (`Idempotency-Key`; treść `{extension_id, context: {app, type, data}, input}`), odpowiedź `202 {run_id, status, status_url, events_url, presentation}`; wynik pokazuje panel wyników powłoki na strumieniu `events_url` |
| Kontrola planu po stronie serwera | każda trasa `/api/agent/v1/*` sprawdza plan niezależnie od klienta → `402 wymagany-premium` |
| Komponent agenta | `NexusAgentPanel` (React) / `<nexus-agent-panel>` (Lit): rozmowa, strumień SSE, wyniki, interakcje; tokeny z `nexus-design`; tryby `inline` (wynik w miejscu), `panel` (boczny), `task` (zadanie w tle z powiadomieniem, temat „Powiadomienia w ekosystemie Nexus”) |
| `context_refs[]` | jedna postać z rozdziału „Jedna postać `context_refs`” (`{app, type, id, version?, account_id?, label?, content?}`); aplikacja przekazuje wyłącznie identyfikatory; `content` tylko dla `one:page`, `one:selection`, `ai:page` (treści nie ma na serwerze); obiekty pozostałych aplikacji pobierają konektory `nexus-agent` tokenem delegowanym z wymiany w `nexus-identity` (`grant_kind=explicit_ref`), elementy `memory:*` przechodzą do `/context` jako `memory_refs` |
| Zakresy i zgody | obiekt wskazany w punkcie to odwołanie jawne = jednorazowa zgoda na ten obiekt w tym przebiegu (`architektura-memory.md`, decyzja „Odwołanie jawne z punktu rozszerzenia (`context_refs`) jest jednorazową zgodą na odczyt wskazanych obiektów”) — bez karty zgody; dostęp szerszy (inne obiekty aplikacji, zapis) wymaga zgody stałej: agent wysyła prośbę `POST /api/memory/v1/grant-requests`, komponent pokazuje kartę (`context.denied`), zatwierdza użytkownik w Nexus Home albo w karcie; przed przyjęciem przebiegu `GET /api/memory/v1/internal/grants/check` — brak zgody na zakres wymagany przez punkt lub tryb → 403 `wymagana-zgoda` z `scopes`, `consent_url`; cofnięcie (`memory.grant.revoked`) natychmiast blokuje konektor; Password i Wallet poza katalogiem zgód |
| Token delegowany | wydaje `nexus-identity` na żądanie `nexus-agent` (wymiana RFC 8693, rozdział „Zasady wspólne”) po decyzji `allow` z `POST /api/memory/v1/internal/grants/authorize` w `nexus-memory`: `aud=<aplikacja>`, zakres `nexus.<app>.read\|write`, oświadczenia `run_id`, `grant_id`, `grant_kind`, `refs`; TTL 300 s (60 s do wdrożenia listy cofnięć); każde użycie raportowane do `POST /api/memory/v1/internal/access-log` |
| Zapisy | szkice (poczta, czat) konektor zapisuje od razu tokenem `.write`; działania nieodwracalne wobec osób trzecich lub danych (wysłanie poczty i wiadomości czatu, usunięcie wydarzenia, scalenie kontaktów) wyłącznie jako prośba `agent.interactions` z `kind='approval'` (`action` ∈ {`mail.send`, `chat.send`, `calendar.delete`, `contacts.merge`}) — zatwierdzenie w karcie komponentu agenta osadzonego w aplikacji albo w Nexus AI (`POST …/interactions/{id}` z `decision`), wykonanie przez `nexus-agent` po zatwierdzeniu (`architektura-memory.md`, decyzja „Wysłanie poczty i wiadomości czatu przez agenta zawsze z potwierdzeniem w rozmowie, także przy zgodzie `.write`”, `solutions/13-r13.md`, zagrożenie „wstrzyknięcie poleceń w treści poczty, strony, dokumentu”, decyzja 26); wpisy `audit_log`: `<action>_requested` przy utworzeniu (`mail.send_requested`, `chat.send_requested`, `calendar.delete_requested`, `contacts.merge_requested`), `interaction.approved` / `interaction.rejected` przy decyzji |
| Zdarzenia interfejsu | komponent emituje `nexus-agent:run-started`, `nexus-agent:run-finished`, `nexus-agent:result-ready` (z `output_file_refs`), aplikacja odświeża swój widok |
| Dostępność | komponent spełnia WCAG 2.2 AA (temat „System projektowy i nawigacja między aplikacjami”): obsługa klawiaturą, `aria-live` dla strumienia tekstu |

### 9.3 Nexus One: karta „Zapytaj Nexus” i panel boczny

- Karta „Zapytaj Nexus” to nowa wersja strony nowej karty (łatka `0008-nexus-new-tab-page.patch`) z punktem `one.newtab.ask`; renderowana wyłącznie, gdy `/api/nexus-one/uprawnienia` (od Nexus 2.0: uprawnienia Nexus Home) zwraca Premium; w Free nowa karta pozostaje bez AI (wyszukiwarka Nexus Search, skróty, karta „Następne” z kalendarza).
- Panel boczny (łatka `0005-nexus-assistant-side-panel.patch`, `nexus/browser/ui/webui/assistant/*`) przechodzi z API `nexus-copilot` (`/v1/assistant/conversations`, `NEXUS_ASSISTANT_URL`) na `/api/agent/v1` (`POST /runs` z `context_refs` typu `one:page`, SSE `/runs/{id}/events`); usuwany jest tryb modelu lokalnego (`localModel_` w `assistant_app.ts`) i flaga `nexus_assistant_url`.
- Treść strony wysyłana tylko na jawne działanie użytkownika (jak dziś `includePage` i zasada `nexus-copilot`).

### 9.4 Pakiety klienckie `clients/js`

| Pakiet | Zawartość | Źródło (Nexus AI, tylko odczyt) | Odbiorcy |
|---|---|---|---|
| `@nexus/sse-client` | klient strumieni `/runs/{id}/events` i `/tasks/{id}/events`: `fetch` (nie `EventSource`) — w przeglądarce na trasie pośredniczącej BFF gospodarza (usługi Premium) albo na BFF Agenta (punkty rozszerzeń aplikacji Free) z ciasteczkiem sesji i nagłówkiem `X-Nexus-Request`, w klientach natywnych z nagłówkiem `Authorization`; parser SSE, wznowienie `Last-Event-ID`, ponowienia z rosnącym odstępem, obsługa `auth.expired` (odświeżenie tokenu i wznowienie), 401/403/404 → błąd końcowy | `frontend/src/shell/sse.ts` (172 w.) | `nexus-ai` (`architektura-ai.md`, decyzja „`sse.ts` jako pakiet `@nexus/sse-client` w `nexus-agent/packages/agent-client/sse-client`”), `nexus-workspace` (`architektura-workspace.md`), `nexus-agents` (`architektura-agents.md`), `nexus-studio`, `nexus-video`, `@nexus/agent-embed` |
| `@nexus/agent-conversation` | komponenty rozmowy React: renderowanie tur (Markdown z odnośnikami i przewijaniem, bloki tekstu, narzędzi i podagentów), pole wpisywania z dopiskami, karty `interaction.requested` (zaznaczanie obrazu i wideo, zatwierdzenie `approval`), `context.denied`; hak stanu przebiegu | `components/Turns.tsx`, `Composer.tsx`, `KartaZaznaczenia.tsx`, `ZaznaczanieObrazu.tsx`, **`components/Markdown.tsx` z testami `Markdown.odnosniki.test.ts`, `Markdown.przewijanie.test.tsx`**, `shell/turnDisplay.ts`, `shell/useChat.ts`, `shell/useRozmowa.ts`, `shell/WidokRozmowy.tsx` | `nexus-ai` (`architektura-ai.md` — czat importuje renderowanie tur stąd), `nexus-workspace` (moduł Kod, `architektura-workspace.md`), `nexus-agents` (podgląd przebiegów, `architektura-agents.md`), `@nexus/agent-embed` |
| `@nexus/agent-embed` (katalog `embed/`) | `NexusAgentPanel` (React) i `<nexus-agent-panel>` (Lit) — panel rozmowy osadzany w usługach Premium; budowany z panelu rozmowy modułów twórczych, nie od nowa | `frontend/src/modules/_tworczy/ChatPanel.tsx`, `useConversation.ts`, `nowaRozmowa.ts` (`architektura-ai.md`, wymaganie „komponenty rozmowy jako pakiet”: przyjęte); renderowanie tur z `@nexus/agent-conversation` | panele rozmowy obok edytorów `workspace`, `agents`, `builder`, `studio`, `video`, `audio`; w aplikacjach Free nie jest ładowany (wynik pokazuje panel powłoki `nexus-design`) |

Odpowiedź na wymaganie „komponenty rozmowy jako pakiet” z `architektura-ai.md`: **przyjęte** — `Markdown.tsx` (z testami) i `turnDisplay.ts` przechodzą do `@nexus/agent-conversation` (jedna implementacja renderowania tur dla czatu `ai` i paneli), a `ChatPanel.tsx`, `useConversation.ts`, `nowaRozmowa.ts` są podstawą `NexusAgentPanel` w `@nexus/agent-embed`; wiersz migracji `embed/` zmienia rodzaj z „zbudować od nowa” na „wydzielić” (rozdział „Migracja kodu”). Odpowiedź na wymaganie „klient SSE jako osobny pakiet” z `architektura-ai.md`: pakiet SSE zostaje w `clients/js/sse-client` (nie `embed/packages/sse-client`), osobny artefakt `@nexus/sse-client` wydawany w kroku „Pakiety klienckie i biblioteka piaskownicy” — zgodnie z treścią wymagania (osobny artefakt), zmienia się tylko katalog i numer kroku.

Zasady: oba pakiety `clients/js` zależą tylko od `nexus-design` (tokeny, komponenty bazowe) i są publikowane z wersją równą wersji API (`1.x` dla `/api/agent/v1`); test kontraktowy klienta SSE na nagraniach strumieni z atrapy Agent SDK (rozdział „Model testowy E2E (przedsionek)”); kontrola jakości z `architektura-platnosci.md`, część „Model uprawnień Free/Premium”, rozdział „Punkty rozszerzeń Premium w aplikacjach Free” zabrania ich w pakietach aplikacji Free (lista `nexus-platform/contracts/free-bez-ai.json` obejmuje `@nexus/agent*`, `@nexus/sse-client`).

## 10. Model danych — schemat `agent` (PostgreSQL)


Każda tabela z danymi użytkownika ma `user_id` (UUID = `sub` OIDC) i `org_id` (opcjonalnie). Typy: `uuid`, `bigint` (`bigserial` dla kolejnych identyfikatorów), `jsonb`, `timestamptz`.

| Tabela | Kolumny (klucz główny pogrubiony) | Klucze obce, indeksy, ograniczenia | Źródło dzisiejsze |
|---|---|---|---|
| `agent.conversations` | **`id`**, `user_id`, `org_id`, `title`, `source_app`, `mode`, `incognito`, `workspace_id`, `sdk_session_id`, `last_snapshot_id` (uuid z `nexus-memory`, NULL), `last_snapshot_sha256` (`bytea`, NULL), `meta`, `created_at`, `updated_at`, `deleted_at` | idx `(user_id, updated_at desc) where deleted_at is null and not incognito`; idx `(user_id, source_app)` | `conversations` (`owner_id` → `user_id`, `claude_session_id` → `sdk_session_id`, `meta.konto_claude` pomijane, `meta.mode` → `mode`) |
| `agent.messages` | **`id`**, `conversation_id`, `run_id`, `user_id`, `role`, `kind`, `content`, `meta`, `delivery_state` (`pending`, `delivered`, `moved`), `created_at` | FK `conversation_id` → `conversations.id` on delete cascade; FK `run_id` → `runs.id`; idx `(conversation_id, id)`; idx `(run_id) where delivery_state = 'pending'` | `messages` (+ stan dopisku z `dopiski.py`) |
| `agent.runs` | **`id`**, `conversation_id`, `user_id`, `org_id`, `billing_account_id`, `source_app`, `mode`, `mode_version`, `voice`, `context_refs`, `parent_run_id`, `agent_definition_id`, `agent_version_id`, `automation_run_id`, `browser_task_id`, `credit_limit_per_run`, `interactive`, `status` (`starting`, `running`, `done`, `failed`, `cancelled`), `cancel_requested`, `attempt`, `error_code`, `error_message`, `end_reason` (`credits`, `credit_limit`, `plan_cap`, `idle`, `timeout`, `sandbox_unavailable`, `agents_unavailable`, `capacity`, `spend_limit`, `model_paused`, `model_api_error`, `oom`, `internal`), `usage`, `credits_charged`, `reservation_id`, `idempotency_key`, `request_id` (`char(32)`), `traceparent` (`text`), `created_at`, `started_at`, `heartbeat_at`, `finished_at` | FK `conversation_id` → `conversations.id` cascade; FK `parent_run_id` → `runs.id`; **unikalny częściowy `(conversation_id) where status = 'running'`** (audyt NISKI wyścig przy pobieraniu); unikalny `(user_id, idempotency_key)`; idx `(status, created_at)`; idx `(heartbeat_at) where status = 'running'`; idx `(user_id, agent_definition_id, created_at desc)` (filtr `GET /runs?agent_definition_id=`); idx `(automation_run_id)`; idx `(browser_task_id)` | `runs` (`wznowienia` → `attempt`, `powod_konca` → `end_reason`, `worker_id` → w `run_segments`); `request_id`, `traceparent` — `solutions/12-r12.md`, rozdział „Ślady OpenTelemetry” |
| `agent.run_segments` | **`id`**, `run_id`, `attempt`, `worker_id` (`host:pid:losowy`), `sdk_version`, `started_at`, `finished_at`, `usage`, `billed_at`, `billing_usage_id` | FK `run_id` → `runs.id` cascade; unikalny `(run_id, attempt, started_at)`; idx `(run_id)` | nowe (audyt: podwójne naliczanie, `worker_id` powtarzalny) |
| `agent.run_events` | **`id`**, `run_id`, `type`, `data`, `created_at` | FK `run_id` → `runs.id` cascade; idx `(run_id, id)` (dziś `ix_run_events_run_seq`); retencja 90 dni po `finished_at` | `run_events` |
| `agent.tool_calls` | **`id`**, `run_id`, `segment_id`, `tool_use_id`, `parent_tool_use_id`, `name`, `owner_component`, `input`, `status`, `summary`, `output_file_refs`, `started_at`, `duration_ms` | FK `run_id` cascade; FK `segment_id` → `run_segments.id`; idx `(run_id)`; idx `(tool_use_id)` | `tool_calls` (`output_file_ids` → `output_file_refs`) |
| `agent.tasks` | **`id`**, `user_id`, `org_id`, `billing_account_id`, `kind` (`agent_run`, `program`, `tool`, `vm_session`), `job_type`, `job_type_version`, `source_service`, `subject_id`, `parent_task_id`, `run_id`, `payload` (`JobSpec`), `output_folder`, `billing` (`service`, `estimate_credits`, `units`), `timeout_s`, `interactive`, `heavy`, `network`, `status` (`starting`, `running`, `completed`, `failed`, `cancelled`), `attempt`, `current_step_id`, `result`, `output_file_refs`, `provenance`, `error_code`, `error_message`, `reservation_id`, `idempotency_key`, `request_id` (`char(32)`), `traceparent` (`text`), `created_at`, `started_at`, `heartbeat_at`, `finished_at` | FK `run_id` → `runs.id`; FK `parent_task_id` → `tasks.id`; unikalny `(user_id, idempotency_key)`; idx `(status, created_at)`; idx `(user_id, status)`; idx `(source_service, subject_id)`; CHECK `kind in ('agent_run','program','tool','vm_session')`; CHECK `timeout_s between 10 and 14400` | nowe (dziś przebiegi w `runs`, zadania modułów w pamięci procesu `tworczy/zadania.py`) |
| `agent.task_events` | **`id`**, `task_id`, `type`, `data`, `created_at` | FK `task_id` cascade; idx `(task_id, id)` | nowe |
| `agent.interactions` | **`id`**, `run_id`, `conversation_id`, `user_id`, `org_id`, `kind` (`selection`, `question`, `choice`, `approval`), `blocking` (bool; `false` tylko dla `approval`), `action` (dla `approval`: `mail.send`, `chat.send`, `calendar.delete`, `contacts.merge`, `grant.request`; NULL dla pozostałych), `target_app`, `summary` (≤ 300 znaków, bez treści), `payload` (dla `approval` — szkic do wykonania), `response`, `status` (`open`, `answered`, `approved`, `rejected`, `executed`, `failed`, `cancelled`, `expired`), `error_code`, `created_at`, `expires_at` (blokujące 1 h, `approval` 7 dni), `answered_at`, `executed_at` | FK `run_id` → `runs.id` on delete cascade; FK `conversation_id` → `conversations.id` cascade; idx `(run_id) where status = 'open'`; idx `(user_id, kind, status, created_at desc)`; CHECK `(kind = 'approval') = (action is not null)`; CHECK `blocking = (kind <> 'approval')`; retencja: rozstrzygnięte 30 dni (`HISTORIA_DZIALAN_DNI`, `solutions/13-r13.md`, rozdział „Retencja danych”), wpis `audit_log` zostaje | dziś pliki JSON `<data_dir>/zaznaczenia` (`zaznaczenia.py`, czas 600 s) i zdarzenie `zaznaczenie` (prośby blokujące) oraz tabela `biuro_oczekujace` (`models/biuro.py`: `kind` `mail` → `action=mail.send`, `kalendarz_usun` → `calendar.delete`; `owner_id` → `user_id`) dla `approval`; jedna tabela próśb (`solutions/13-r13.md`, decyzja „Działania nieodwracalne agenta: `agent.interactions` `kind='approval'`”, rozdział „Wpływ na aplikacje i usługi”; `architektura-memory.md`, ustalenie „konektory z wymianą tokenu i prośbą o zgodę”) |
| `agent.model_spend_limits` | **`id`**, `scope` (`global`, `app`, `user`), `scope_id` (NULL dla `global`, `source_app` albo `user_id`), `period` (`day`, `month`), `limit_usd` (`numeric(12,4)`), `alert_ratio` (domyślnie 0,8), `updated_by`, `updated_at` | unikalny `(scope, coalesce(scope_id, ''), period)`; CHECK `limit_usd >= 0` | nowe (rozdział „Dostęp do modeli: Claude Agent SDK, klucz API i limity wydatków”) |
| `agent.model_usage` | **`id`**, `time`, `user_id`, `org_id`, `source_app`, `billing_service`, `run_id`, `task_id`, `segment_id`, `model`, `input_tokens`, `output_tokens`, `cache_read_input_tokens`, `cache_creation_input_tokens`, `server_tool_use` (jsonb), `cost_usd` (`numeric(12,6)`), `call_id` (nullable, wywołanie w `nexus-billing`), `anthropic_request_id` (nullable), `call_status` (`completed`, `aborted`, `error`, `rejected`), `source` (`sdk_result`, `messages_api`, `gateway`) | FK `run_id` → `runs.id`, FK `task_id` → `tasks.id`, FK `segment_id` → `run_segments.id`; idx `(user_id, time)`; idx `(source_app, time)`; idx `(time)` dla sum limitu globalnego; retencja jak `agent.runs` | nowe (rozdział „Dostęp do modeli: Claude Agent SDK, klucz API i limity wydatków”) |
| `agent.service_program_allowlist` | **`service`**, **`program`** (nazwa albo wzorzec z `*` na końcu), `heavy_allowed`, `network` (`none`, `proxy`), `max_timeout_s`, `source_release` (wersja artefaktu usługi), `synced_at` | klucz złożony `(service, program)`; CHECK `max_timeout_s between 10 and 14400` | nowe; wpisy w rozdziale „`agent.service_program_allowlist`” |
| `agent.event_outbox` | **`id`**, `stream`, `envelope`, `attempts`, `last_error`, `created_at`, `published_at` (rozstrzygnięcie wiążące „Tabela wychodząca”) | idx `(created_at) where published_at is null` | nowe |
| `agent.processed_events` | **`group_name`**, **`event_id`**, `processed_at` (idempotencja odbioru, `architektura-nexus.md`, rozdział „Zdarzenia”) | idx `(processed_at)` dla retencji 7 dni | nowe |
| `agent.audit_log` | **`id`** (uuid v7), `time`, `component` (`agent`), `action` — katalog `solutions/13-r13.md`, rozdział „Katalog działań rejestrowanych (minimum)”, dla `agent-nexus`: `interaction.approved`, `interaction.rejected`, `mail.send_requested`, `calendar.delete_requested`, `conversation.deleted`, `model_access.paused`, `run.cancelled_by_operator`, `account.purged`, `program.network_denied` (próbkowane), `model_license.blocked`; rozszerzenie zgłoszone do `solutions/13-r13.md` (katalog jest minimum): `chat.send_requested`, `contacts.merge_requested`, `model_access.resumed`, `spend_limit.changed`, `outcome` (`success`, `denied`, `failed`), `actor_type` (`user`, `agent_run`, `operator`, `system`), `actor_id`, `subject_sub`, `org_id`, `run_id`, `request_id`, `target_type`, `target_id`, `details` (bez treści), `ip_prefix`, `auth_context`, `prev_hash`, `entry_hash`, `forwarded_at` | idx `(subject_sub, time desc)`; idx `(action, time)`; idx `(forwarded_at) where forwarded_at is null`; rola aplikacji `nexus_agent_app` tylko `INSERT`, `SELECT`; wpis w tej samej transakcji co działanie (`nexus_security.audit`); przekazanie do `platform.audit_log` przez `audit_forwarder` | nowe — model `solutions/13-r13.md`, rozdział „Model wpisu”, katalog `solutions/13-r13.md`, rozdział „Katalog działań rejestrowanych (minimum)” |

Pliki rozmów (`StoredFile`) nie wchodzą do schematu `agent`: magazynem plików jest Nexus Cloud; `file_refs` to identyfikatory Cloud. **Zapis bieżący sesji Agent SDK** jest w lokalnym systemie plików `nexus-agent` (`<dane>/sesje-sdk/k<hex>/projects/<katalog projektu>/<sdk_session_id>.jsonl` + katalog `<sdk_session_id>/`; jedna wersja z `architektura-memory.md`, decyzją „Zapis bieżący sesji Agent SDK prowadzi `nexus-agent` lokalnie”): nie ma tabeli w schemacie `agent` poza kolumnami `sdk_session_id`, `last_snapshot_id`, `last_snapshot_sha256` w `agent.conversations`. **Migawki** (po każdym przebiegu, `reason=turn_end`; `before_restore`; `migration`) przechowuje `nexus-memory` (`memory.agent_sessions`, `memory.agent_session_snapshots`, magazyn `/danaco/dane/nexus-memory/migawki/`), przyjmowane trasą `POST /api/memory/v1/internal/agent-sessions/{sdk_session_id}/snapshots` (rozdział „Start przebiegu — kolejność wywołań”, kroki 5 i 8). Wypożyczanie z dzierżawą i zwrot `tar.zst` z poprzedniej wersji — wycofane. Rozróżnienie w jednej tabeli `agent.interactions`: prośby blokujące (`selection`, `question`, `choice`; przebieg czeka, wygasają po 1 h) i prośby o zatwierdzenie (`approval`; przebieg nie czeka, trwają do 7 dni, zatwierdzenie może przyjść po końcu przebiegu, wykonanie przez `nexus-agent` z wpisem w `audit_log`). Tabela `agent.pending_actions` z poprzedniej wersji nie powstaje (`solutions/13-r13.md`, decyzja „Działania nieodwracalne agenta: `agent.interactions` `kind='approval'`”).

## 11. Zależności od innych składników


| Składnik | Co Agent Nexus potrzebuje | Interfejs |
|---|---|---|
| `tozsamosc` (`nexus-identity`) | JWKS, `aud=nexus-agent`, zakresy `nexus.agent` (użytkownik) i `nexus.agent.internal` (usługi i panel operatora, rozróżnione listą `x-nexus-clients`); wymiana tokenu RFC 8693 dla usług wołających agenta w imieniu użytkownika (`act.client_id`) **oraz** wydawanie tokenów delegowanych `nexus.<app>.read\|write` i `aud=nexus-memory` na żądanie `nexus-agent` po decyzji `POST /api/memory/v1/internal/grants/authorize` (`architektura-memory.md`, ustalenie „wymiana tokenu RFC 8693 z decyzją Memory”); procedura usunięcia konta (`architektura-nexus.md`, rozdział „Cykl życia konta”): wywołanie `/api/agent/v1/internal/accounts/{sub}/stop-runs` tokenem `nexus-identity-service`, zdarzenie `identity.account.deleted` z potwierdzeniem `receipts/agent`, wiersz `agent` w `deletion_consumers`; zdarzenia `identity.session.revoked`, `identity.account.export_requested` | OIDC, `/oauth/token` (`grant_type=urn:ietf:params:oauth:grant-type:token-exchange`); trasy wewnętrzne agenta; `POST /api/identity/v1/internal/deletions/{sub}/receipts/agent`, `PUT /api/identity/v1/internal/exports/{id}/parts/agent` |
| `platnosci` (`nexus-billing`) | uprawnienia planu (biblioteka `nexus-entitlements`: `services.agent`, `agent.run_credit_cap`), jedna rezerwacja kredytów na przebieg, księga kredytów (rezerwacja, raport zużycia, saldo — `architektura-platnosci.md`, część „Płatności, kredyty i rozliczenia”), zdarzenia `billing.entitlements.changed`, `billing.credits.low`, `billing.credits.exhausted`, `billing.credits.topped_up` | `GET /api/billing/v1/entitlements/{sub}`, `/api/billing/v1/internal/credit-reservations` (z `heartbeat`, `capture`, `release`), `GET /api/billing/v1/internal/credit-balances/{sub}` (`architektura-nexus.md`, rozdziały „Jedno źródło prawdy o planie” i „Kredyty (kontrakt dla warstwy 3)”) |
| `platforma` (`nexus-platform`) | potok repozytorium, jednostki systemd, przedsionek, rejestr artefaktów, panel operatora, PostgreSQL (schemat `agent`), Valkey | `architektura-platforma.md`, część „Potok repozytoriów i wydań, budowa główna” |
| `memory` (`nexus-memory`) | kontekst pamięci przebiegu, sprawdzenie zgód, punkt decyzji przy wymianie tokenu (wołany przez `nexus-identity`), prośby o zgodę, dziennik dostępu, magazyn migawek sesji Agent SDK, pakiet narzędzi `nexus_memory_agent_tools` (5 narzędzi o nazwach bez zmian) | `GET /api/memory/v1/context`, `/grant-requests`, `/items`, `/search`; `GET /api/memory/v1/internal/grants/check`; `POST`/`GET /api/memory/v1/internal/agent-sessions/{id}/snapshots`, `GET …/snapshots/{snapshot_id}/content`, `DELETE /api/memory/v1/internal/agent-sessions/{id}`; `POST /api/memory/v1/internal/access-log` (`architektura-memory.md`, rozdział „Trasy `/api/memory/v1`”); zdarzenia `memory.grant.*`, `memory.agent_session.*`, `memory.tenant.purged` |
| `ai` (`nexus-ai`) | pakiet `nexus_ai_agent_tools` (14 narzędzi: 11 z rejestru dzisiejszego i `describe_image`, `translate_text`, `quick_action`), tryby `research`, `documents`, `translate`, plik `allowlist/ai.yaml` | punkt wejścia `nexus_agent.tools`; `architektura-ai.md`, krok „Pakiet `nexus_ai_agent_tools`” |
| `cloud` (`nexus-cloud`) | pliki wejściowe i wynikowe, licznik przestrzeni | API Cloud / WebDAV |
| `design` (`nexus-design`) | `ExtensionSlot` z `@nexus/design-shell`, tokeny, komponenty panelu | pakiety npm `@nexus/design-*` |
| aplikacje Free | API danych dla konektorów, deklaracja działań w `extensions/premium.json` | JMAP (`mail`, `calendar`, `contacts`), API `cloud`, `photos`, `chat`, `search` (`/api/search/v1/web`); `password` — wyłącznie `GET /api/password/v1/agent-shares/{id}` (`nexus.password.agent_shares`); `wallet` — odczyt `GET /api/wallet/v1/transactions`, `/invoices/{id}` (`nexus.wallet.read`) dla obiektu wskazanego w punkcie |
| `agents` (`nexus-agents`) | profile przebiegów i podagentów, działania przeglądarki Nexus One, pakiet `nexus_agents_agent_tools` (przeglądarka serwerowa) | `GET /api/agents/v1/internal/profiles`, `POST /api/agents/v1/internal/browser/tasks/{id}/actions` (`architektura-agents.md`, rozdział „REST `/api/agents/v1`”) |
| `workspace` (`nexus-workspace`) | montowania sesji kodu i blokada wspólnego drzewa; odbiorca biblioteki `nexus_agent_sandbox` | `/api/workspace/v1/internal/code-sessions/{id}/mount`, `/lock` (`architektura-workspace.md`, rozdział „Trasy wewnętrzne”) |
| `builder`, `studio`, `video`, `audio`, `workspace` | pakiety narzędzi i trybów, pliki `allowlist/<service>.yaml`, wywołania zwrotne wyników (`builder`) | punkty wejścia `nexus_agent.*`; `PUT /api/builder/v1/internal/builds/{build_id}/artifact` |
| `home` (`nexus-home`) | przypięcie wersji w `components.lock.json`, kontekst powłoki z `services`, ustawienia aplikacji | `components.lock.json`, `GET /api/home/v1/internal/accounts/{sub}/shell-context`, zdarzenie `home.preferences.changed` |
| tematy „Wspólne dane i synchronizacja”, „Powiadomienia w ekosystemie Nexus”, „Obserwowalność ekosystemu Nexus” i „Bezpieczeństwo i RODO ekosystemu Nexus” | szyna zdarzeń, powiadomienia, standard metryk, procedura usuwania konta | — |

## 12. Migracja kodu


| Ścieżka źródłowa | Miejsce docelowe | Rodzaj |
|---|---|---|
| `nexus-ai/backend/nexus/agent/runner.py` (bez budowy polecenia `claude`, parsera `stream-json` i `_run_cli_na_kontach`) | `nexus-agent/apps/api/src/nexus_agent/engine/runner.py` (+ `sdk_options.py`, `message_mapper.py`, `run_state.py` pisane od nowa na Claude Agent SDK) | przenieść część niezależną od Claude, resztę przepisać |
| `nexus-ai/backend/nexus/agent/konta.py`, `deploy/zapisz-token.sh`, `deploy/claude/`, `backend/nexus/kontrole/konfiguracja_cli.py`, `doctor.py` `check_claude_cli` | — (zastępuje je `engine/model_access.py`, sekret `anthropic_api_key` i kontrola `doctor` obecności klucza, rozdział „Dostęp do modeli: Claude Agent SDK, klucz API i limity wydatków”) | nie przenosić |
| `nexus-ai/backend/nexus/agent/piaskownica.py` | `sandbox/bwrap.py` | przenieść |
| `nexus-ai/backend/nexus/agent/proxy_sieci.py` | `sandbox/network_proxy.py` (także w kole `nexus_agent_sandbox` dla `nexus-workspace`) | przenieść |
| `nexus-ai/backend/nexus/agent/most_mcp.py` | `sandbox/mcp_bridge.py` | przenieść |
| — | `sandbox/transient_units.py` | zbudować od nowa |
| `nexus-ai/backend/nexus/agent/prompt.py` | `engine/prompt.py` (tożsamość „Agent Nexus” zamiast „Danaco Nexus”) | przenieść |
| `nexus-ai/backend/nexus/agent/tryby/*.md` | `engine/modes/` | przenieść |
| `nexus-ai/backend/nexus/agent/polecenia.py` | `engine/commands.py` | przenieść |
| `nexus-ai/backend/nexus/agent/sesje_kodu.py`, `przestrzenie.py` | `engine/code_sessions.py` (wykonanie, git w piaskownicy); rejestr projektów → `nexus-workspace` (`architektura-workspace.md`) | wydzielić |
| `nexus-ai/backend/nexus/worker.py` (pobieranie, odzyskiwanie, wykonanie przebiegów) | `execution/worker.py`, `execution/start.py` (start od razu zamiast pobierania z kolejki) | przenieść |
| `nexus-ai/backend/nexus/worker.py` (pętle: poczta portalu, Stripe, wycofanie stron, zgłoszenia, przypomnienia, sprzątanie kont próbnych, incognito, Sync Nexus One, hasła chmury, skrzynki) | `nexus-billing` (Stripe, kolejka poczty zdarzeń), `nexus-builder` (wycofanie stron), `nexus-platform` (zgłoszenia, cykl życia), `nexus-identity` (konta próbne), `nexus-one` (Sync), `nexus-cloud` (hasła), `nexus-mail` (skrzynki); incognito i sesje bez kredytów zostają w `nexus-agent` | wydzielić |
| `nexus-ai/backend/nexus/kolejka_zadan.py` | — (pozycja w kolejce i limity „zadań naraz” znikają; start od razu w `execution/start.py`) | wygasić |
| `nexus-ai/backend/nexus/mcp_server.py` | `tools/server.py` | przenieść |
| `nexus-ai/backend/nexus/events.py` | `events.py` (+ outbox) | przenieść |
| `nexus-ai/backend/nexus/api/runs.py` | `api/runs.py` (`/api/agent/v1/runs`) | przenieść |
| `nexus-ai/backend/nexus/api/conversations.py` | `api/conversations.py` (`/api/agent/v1/conversations`); obsługa plików i eksportu rozmowy → `ai` | przenieść |
| `nexus-ai/backend/nexus/dopiski.py`, `incognito.py` | `engine/` | przenieść |
| `nexus-ai/backend/nexus/model_krotki.py` (116 w.) | `engine/completion.py` (`ToolContext.complete`, rozdział „Wywołanie modelu z narzędzia — `ToolContext.complete`”) | przenieść |
| `nexus-ai/backend/nexus/tworczy/tlumaczenie.py` — wywołanie `claude -p` (w. 215–260) nie jest przenoszone | zastąpione `ToolContext.complete` na Messages API; rozbiór i złożenie dokumentów → pakiet `nexus_ai_agent_tools` (`architektura-ai.md`) | wydzielić |
| — | `engine/model_access.py`, `engine/completion.py` (zamiast `model_krotki.py`), `sandbox/model_gateway.py`, `engine/token_exchange.py`, `engine/agent_sessions.py` (migawki), `programs/model_licenses.py`, `modele.yaml`, `scripts/sprawdz-licencje-modeli.py` | zbudować od nowa |
| `nexus-ai/backend/nexus/programy_serwera.py`, `sciezki_programow.py` | `programs/catalog.py` | przenieść |
| `nexus-ai/backend/nexus/tools/base.py`, `common.py`, `__init__.py` | `tools/base.py`, `tools/registry.py` | przenieść |
| `nexus-ai/backend/nexus/tools/*.py` (71 narzędzi) | według tabeli z rozdziału „Rejestr narzędzi i ich składniki docelowe” | przenieść / wydzielić |
| `nexus-ai/backend/nexus/tworczy/zadania.py` (`start_tool_job`) | zadania `kind=tool` w `nexus-agent` | zbudować od nowa (zastępuje) |
| `nexus-ai/backend/nexus/platnosci/kredyty.py` (`koszt_przebiegu`, `KOSZT_NARZEDZI`) | `nexus-billing` | wydzielić |
| `nexus-ai/backend/nexus/api/modules/terminal.py` | `nexus-workspace` (WebSocket terminala) z piaskownicą z `nexus-agent/sandbox` jako biblioteką | wydzielić |
| — | `api/tasks.py`, `api/programs.py`, `api/tools.py`, `api/extension_points.py`, `api/operator.py`, `billing.py`, `tools/connectors/*` | zbudować od nowa |
| `nexus-ai/frontend/src/modules/_tworczy/ChatPanel.tsx`, `useConversation.ts`, `nowaRozmowa.ts` | `embed/` (`@nexus/agent-embed`, `NexusAgentPanel`; `architektura-ai.md`, wymaganie „komponenty rozmowy jako pakiet”) | wydzielić |
| — | `embed/` — wersja Lit `<nexus-agent-panel>`; `extensions.json` z rejestracją działań w punktach rozszerzeń; obsługa `POST /api/agent/v1/actions` | zbudować od nowa |
| `nexus-ai/backend/tests/test_agent.py`, `test_agent_odmowa_goscia.py`, `test_api_polecenia.py`, `test_dopiski.py`, `test_most_mcp.py`, `test_piaskownica.py`, `test_klon_piaskownica.py`, `test_polecenie_programy.py`, `test_programy.py`, `test_programy_serwera.py`, `test_narzedzie_srodowisko.py`, `test_przegladarka_agenta.py`, `test_tools.py` | `nexus-agent/tests/` (narzędzia pakietów — do repozytoriów właścicieli); testy oparte na atrapie CLI (`make_fake_cli`) przepisane na atrapę Agent SDK; `test_konta_claude.py` i `test_konfiguracja_cli.py` nie są przenoszone | przenieść |
| `nexus-ai/deploy/wydania/dym-izolacji.py` | `nexus-agent/tests/e2e/sandbox_isolation.py` (kontrola jakości przedsionka) | przenieść |
| `nexus-ai/deploy/systemd/szablony/danaco-nexus-worker*.service.szablon` | `nexus-agent/deploy/systemd/danaco-nexus-agent-worker*.service.szablon` | przenieść |
| `nexus-ai/backend/nexus/agent/piaskownica.py`, `proxy_sieci.py` (część wykonawcza) | `packages/sandbox` → koło `nexus_agent_sandbox` dla `nexus-workspace` (`architektura-workspace.md`, decyzja „operacje kodu w procesach nexus-workspace przez nexus_agent_sandbox”) | wydzielić |
| — | `sandbox/seccomp.py`, szablon `deploy/systemd/nexus-agent-runs.slice`, konto systemowe `nexus-sandbox` (wymagania „filtr seccomp” i „osobne konto piaskownicy”) | zbudować od nowa |
| `nexus-ai/backend/nexus/pochodzenie.py` (`generatywny`, `oznacz`, `polecenie_exiftool`, `polecenie_ffmpeg`) | `sandbox/provenance.py` (krok wyjścia `run_program` i kroków `JobSpec` z `generative=true`; `architektura-studio.md`, decyzja „`pochodzenie.py` pozostaje w `nexus-agent` (krok wyjścia piaskownicy)”, `architektura-video.md`) | przenieść |
| `nexus-ai/backend/tests/test_pochodzenie.py` | `nexus-agent/tests/sandbox/test_provenance.py` | przenieść |
| `nexus-ai/backend/nexus/models/biuro.py` (`PendingAction`, tabela `biuro_oczekujace`), `oczekujace.py` | `api/interactions.py` + tabela `agent.interactions` (`kind='approval'`); wykonanie po zatwierdzeniu przez konektory `mail`, `calendar`, `chat`, `contacts` | przenieść |
| `nexus-ai/backend/nexus/zaznaczenia.py` (wymiana plików JSON w `<data_dir>/zaznaczenia`) | `api/interactions.py` + tabela `agent.interactions` (`kind=selection`); wymiana przez pliki wygasa | wydzielić (`architektura-memory.md`, decyzja „`zaznaczenia.py` i `dopiski.py` nie przechodzą do memory, tylko do `nexus-agent`”; `ai.selection_requests` z `architektura-ai.md` nie powstaje) |
| `nexus-ai/backend/nexus/agent/tryby/strona.md` | `nexus-builder/agent_tools/mode_site.md` (tryb `site`, punkt wejścia `nexus_agent.modes`) | przenieść do innego składnika |
| `nexus-ai/backend/nexus/agent/tryby/research.md` | `nexus-ai` pakiet `nexus_ai_tools/modes/research.md` | przenieść do innego składnika |
| `nexus-ai/backend/nexus/agent/tryby/code.md` | `nexus-workspace` `code/mode_code.md` | przenieść do innego składnika |
| `nexus-ai/backend/nexus/agent/prompt.py` w. 102–137 (obrazy, logo, pochodzenie) | tryby `studio_logo`, `studio_image` w pakiecie `nexus_studio_agent_tools` | wydzielić |
| `nexus-ai/backend/nexus/tools/przegladarka.py`, `tworczy/przegladarka.py`, `tworczy/przegladarka.mjs`, `api/modules/przegladarka_na_zywo.py` | kod: pakiet `nexus_agents_agent_tools` (`nexus-agents`, router `nexus_agent.routers`); wykonanie: piaskownica przebiegu `nexus-agent` (`architektura-agents.md`, decyzja o przeglądarce serwerowej) | wydzielić |
| `nexus-ai/backend/nexus/tools/pc.py`, `pulpit.py`, `api/modules/pulpit.py` (kanał WebSocket do Nexus Desktop) | `nexus-agent`: `tools/core/pc.py`, przekaźnik (Valkey `nexus:agent:pc:*`), trasy `GET /api/agent/v1/devices/ws`, `GET /api/agent/v1/devices` (krok „Rejestr narzędzi z pakietów składników”); wykonawca w repozytorium `nexus-desktop` (`solutions/09-r09.md`, rozdział „Model działania”, krok „Port agenta komputera w `nexus-desktop`”) | przenieść |
| `nexus-ai/backend/nexus/tools/research.py` (`web_fetch_page`), `research/web.py` (`fetch_page`, `check_url`) | `nexus-agent`: `tools/core/web_fetch.py` z kontrolą adresu z koła `nexus_agent_sandbox` | przenieść |
| `nexus-ai/backend/nexus/tools/knowledge.py`, `tools/research.py` (`knowledge_*`) | pakiet `nexus_memory_agent_tools` (`index_documents`, `search_documents`, `knowledge_save`, `knowledge_notes`, `knowledge_read` — nazwy bez zmian, `architektura-memory.md`, decyzja o nazwach narzędzi pamięci bez zmian) | przenieść do innego składnika |
| `nexus-ai/backend/nexus/tools/images.py` (bez `enhance_document_scan`), `tools/obrazy.py` (8 narzędzi ukrytych) | `nexus-studio`: `nexus_imaging`, `operations/specs/` (`architektura-studio.md`, decyzja „8 narzędzi ukrytych przypisanych do `studio`”); z rejestru agenta usunięte | wygasić jako narzędzia |
| `nexus-ai/backend/nexus/tools/aplikacje.py` (`app_from_template`) | `nexus-workspace` pakiet `nexus_workspace_agent_tools`; `app_templates` → `nexus-builder` `packages/agent-tools/catalog.py` | przenieść do innego składnika |
| `nexus-ai/frontend/src/shell/sse.ts` | `nexus-agent/packages/agent-client/sse-client` (`@nexus/sse-client`) | wydzielić (`architektura-ai.md`, decyzja „`sse.ts` jako pakiet `@nexus/sse-client`”) |
| `nexus-ai/frontend/src/components/Turns.tsx`, `Composer.tsx`, `KartaZaznaczenia.tsx`, `ZaznaczanieObrazu.tsx`, `Markdown.tsx`, `Markdown.odnosniki.test.ts`, `Markdown.przewijanie.test.tsx`, `shell/turnDisplay.ts`, `shell/useChat.ts`, `shell/useRozmowa.ts`, `shell/WidokRozmowy.tsx` | `nexus-agent/packages/agent-client/agent-conversation` (`@nexus/agent-conversation`) dla `architektura-ai.md`, `architektura-workspace.md`, `architektura-agents.md` (`architektura-ai.md`, wymaganie „komponenty rozmowy jako pakiet”) | wydzielić |
| `nexus-ai/backend/tests/fake_claude.py` (556 w.), `make_fake_cli` z `test_agent.py` | — (nie przenosić; atrapę Agent SDK `nexus-agent/packages/fake-sdk/`, koło `nexus_agent_fake_sdk`, pisze się od nowa z tą samą listą scenariuszy, rozdział „Model testowy E2E (przedsionek)”) | nie przenosić |
| `nexus-ai/backend/nexus/api/modules/agenci.py` `/zadania` (GET, `summarize_events`), `_limits` | `GET /api/agent/v1/runs` ze streszczeniem podagentów; stan dostępu do modeli dla operatora `/api/agent/v1/internal/model-access` (`architektura-agents.md`, decyzja „Zadania w tle bez agenta i podgląd przebiegów z drzewem podagentów przechodzą do `nexus-agent`”) | wydzielić |
| `nexus-mail/nexus-mail-copilot` (`apps/assistant`, `packages/model-gateway`) | — (korpus prób wstrzyknięć `packages/model-gateway/fixtures/injection` → testy konektora `mail` w `nexus-agent`) | wygasić |
| `nexus-mail/nexus-mail/apps/web/src/server/assistant.ts`, `assistant.test.ts`, `components/assistant-panel.tsx`, klucze `assistant` w `i18n/messages.ts` | slot `mail.message.actions` / `mail.compose.assist` | wygasić (zastąpić slotem) |
| `nexus-mail/nexus-mail-infra/compose/compose.assistant.yaml`, `Makefile` (budowa obrazu `assistant`), wpis repozytorium w `terraform/github/main.tf` | — | wygasić |
| `nexus-one-1/nexus-copilot` (`service`, `packages/api-client`, baza `nexus_assistant`: `conversations`, `messages`, `provider_keys`, `usage_daily`) | — | wygasić |
| `nexus-one-1/nexus-one-browser/nexus/browser/ui/webui/assistant/*`, `resources/assistant/*`, łatka `0005-nexus-assistant-side-panel.patch`, `nexus_assistant_url` w `nexus/build/config.gni`, testy `test/e2e/assistant-panel.mjs`, `assistant-local.mjs` | panel na `/api/agent/v1` w repozytorium `nexus-one` | przenieść z przepisaniem klienta API; tryb modelu lokalnego wygasić |
| `nexus-one-1/nexus-infra/compose/compose.yaml` (usługa `assistant`), `nginx/nexus.conf` (`upstream nexus_assistant`, `location /api/assistant/`), `helm/nexus-platform/values.yaml`, `terraform/main.tf` (wpisy asystenta) | — | wygasić |

## 13. Wygaszenie `nexus-mail-copilot` i `nexus-one/nexus-copilot`


| Krok | Co sprawdzić (maszynowo) | Co usunąć | Warunek przejścia |
|---|---|---|---|
| 1. Inwentaryzacja | `rg -l -i 'assistant\|copilot\|13003\|v1/assistant'` w `nexus-mail/apps`, `packages`, `nexus-mail-infra`, `nexus-one-browser/nexus`, `patches`, `nexus-infra` (bez `node_modules`, `dist`, `build`); `systemctl list-units '*assistant*'` i `ss -ltn` (porty 13003, 8080 asystenta) na wszystkich serwerach; istnienie baz `nexus_assistant` w klastrach PostgreSQL | — | lista trafień zapisana w rejestrze decyzji wykonania; brak wdrożeń produkcyjnych potwierdzony albo wdrożenia wypisane |
| 2. API agenta na przedsionku | kroki „API v1 rozmów i przebiegów” i „Pakiet @nexus/agent-embed” ukończone | — | E2E przebiegu z `source_app=mail` i `one` zielone |
| 3. Nexus One | E2E `assistant-panel.mjs` przepisany na `/api/agent/v1` zielony; brak `NEXUS_ASSISTANT_URL` w `rg` | łatka `0005` w nowej postaci, usunięty tryb lokalny (`localModel_`, Ollama), flaga `nexus_assistant_url` | wydanie `nexus-one` na produkcji wewnętrznej |
| 4. Nexus Mail | E2E webmaila: punkt `mail.message.actions` widoczny dla Premium, niewidoczny dla Free; `rg 'proxyAssistant\|ASSISTANT_RESOURCE'` = 0 | `server/assistant.ts`, `assistant.test.ts`, `components/assistant-panel.tsx`, klucze i18n `assistant`, zmienna `ASSISTANT_URL`, zasób `urn:nexus:assistant` w kliencie OIDC | wydanie `nexus-mail` na produkcji wewnętrznej |
| 5. Infrastruktura | `docker compose config` bez usługi `assistant`; `nginx -t` bez `nexus_assistant` | `compose.assistant.yaml`, cel budowy obrazu w `Makefile`, usługa w `nexus-infra/compose`, upstream i lokacje nginx, wartości Helm, wpisy Terraform | kontrole jakości repozytoriów zielone |
| 6. Dane | liczba wierszy `provider_keys`, `conversations` w bazach asystentów (jeśli istnieją) | baza `nexus_assistant` (klucze API użytkowników usunięte, nie migrowane — zaszyfrowane klucze cudzych dostawców nie są potrzebne Agentowi Nexus) | zgoda właściciela na usunięcie (operacja nieodwracalna) |
| 7. Repozytoria | brak odwołań z budowy głównej | repozytorium `nexus-mail-copilot` oznaczone jako zarchiwizowane na GitHubie; katalog `nexus-copilot` usunięty z repozytorium `nexus-one` | wpis w rejestrze decyzji `nexus-home` |

Kolejność: Nexus One przed Nexus Mail, bo jego panel jest już zapowiedziany jako klient agenta (`integracja-nexus.md` rozdz. 4.3); Nexus Mail ma asystenta wyłącznie w stosie deweloperskim (`compose.assistant.yaml`, model lokalny Ollama), więc jego wygaszenie nie dotyka klientów produkcyjnych.

## 14. Obserwowalność


Dzienniki JSON z `request_id`, `run_id`, `task_id`, `user_id` (bez treści wiadomości i odpowiedzi — zasada z `nexus-mail-copilot`); ślady OpenTelemetry: żądanie API → przebieg → segment → wywołanie narzędzia → wywołanie konektora.

Nazwy, typy i etykiety według standardu `solutions/12-r12.md`, rozdział „Metryki obowiązkowe” (prefiks `nexus_agent_` z nazwy repozytorium, `solutions/12-r12.md`; etykiety zakazane: `user_id`, `org_id`, `request_id`, `run_id`, adresy). Kolumny `request_id` (`char(32)`) i `traceparent` (`text`) w `agent.runs` i `agent.tasks`, zapisywane przy `POST /runs` i `POST /tasks`; proces roboczy otwiera span `run <mode>` albo `task <job_type>` z łączem do `traceparent` (`solutions/12-r12.md`, rozdział „Ślady OpenTelemetry”, krok „31 rodzin metryk Agenta Nexus”).

Rozstrzygnięcie liczby metryk z `solutions/12-r12.md` (rozdział „Metryki Agenta Nexus — jedna lista uzgodniona z `architektura-agent-nexus.md`”, decyzja o liczbie metryk Agenta, krok „31 rodzin metryk Agenta Nexus”): obowiązuje **jedna lista 31 rodzin metryk `nexus_agent_*`** — 25 z grup standardu `solutions/12-r12.md`, rozdział „Zestaw na typ procesu” (wspólne, API, worker, agent) i 6 własnych składnika; poprzednie liczby 25 (`architektura-agent-nexus.md`, tylko grupy standardu) i 18 (`solutions/12-r12.md` wersja 2) są nieaktualne. Etykiety według kolumny „Zmiana wobec `architektura-agent-nexus.md`” `solutions/12-r12.md`, rozdział „Metryki Agenta Nexus — jedna lista uzgodniona z `architektura-agent-nexus.md`”. Dwie metryki własne zmieniają nazwę wskutek decyzji tej rozbudowy (decyzja „Zapis bieżący sesji Agent SDK lokalnie z migawkami w Memory” — brak dzierżawy sesji Agent SDK, decyzja „Jedna tabela próśb `agent.interactions`” — brak tabeli `pending_actions`): `nexus_agent_memory_lease_wait_seconds` → `nexus_agent_memory_snapshot_failures_total`, `nexus_agent_pending_actions` → `nexus_agent_interactions_open`; liczba 31 bez zmian (zgłoszenie do `solutions/12-r12.md`: wiersze 30–31 tabeli z rozdziału „Metryki Agenta Nexus — jedna lista uzgodniona z `architektura-agent-nexus.md`” i plik `observability/metryki.txt`). Metryki 19 i 20 opisują dostęp do modeli przez klucz API (`model_spend_ratio`, `model_api_errors_total`, rozdział „Dostęp do modeli: Claude Agent SDK, klucz API i limity wydatków”) w miejsce metryk puli kont; liczba 31 bez zmian (zgłoszenie do `solutions/12-r12.md`: wiersze 19–20 tabeli z rozdziału „Metryki Agenta Nexus — jedna lista uzgodniona z `architektura-agent-nexus.md`”).

| Nr | Metryka | Rodzaj | Etykiety | Proces (port prod. / przedsionek) | Grupa |
|---|---|---|---|---|---|
| 1 | `nexus_agent_build_info` | gauge | `version`, `commit`, `env`, `process` | API i worker | wspólne |
| 2 | `nexus_agent_dependency_up` | gauge | `dependency` (`postgres`, `valkey`, `bwrap`, `seccomp`, `memory`, `billing`, `agents`) | API i worker | wspólne |
| 3 | `nexus_agent_http_requests_total` | counter | `method`, `route`, `status_class` | API 9371 / 9378 | API |
| 4 | `nexus_agent_http_request_duration_seconds` | histogram (kubełki `solutions/12-r12.md`) | `method`, `route` | API | API |
| 5 | `nexus_agent_http_requests_in_flight` | gauge | — | API | API |
| 6 | `nexus_agent_auth_failures_total` | counter | `reason` | API | API |
| 7 | `nexus_agent_premium_denied_total` | counter | `service` | API | API |
| 8 | `nexus_agent_db_pool_connections` | gauge | `state` | API i worker | API |
| 9 | `nexus_agent_stream_connections` | gauge | `kind` (`sse`) | API | API |
| 10 | `nexus_agent_jobs_total` | counter | `kind` (`agent_run`, `program`, `tool`, `vm_session`), `job_type`, `source_service`, `status` (`succeeded`, `failed`, `cancelled`, `retried`) | worker 9373 / port z puli 9460–9499 (środowisko `test`) | worker |
| 11 | `nexus_agent_job_duration_seconds` | histogram | `kind`, `job_type` | worker | worker |
| 12 | `nexus_agent_jobs_active` | gauge | `kind`, `state` (`starting`, `running`) | worker | worker |
| 13 | `nexus_agent_capacity_refusals_total` | counter | `kind`, `reason` (`memory`, `spend_limit`, `model_paused`) | worker | worker |
| 14 | `nexus_agent_workers` | gauge | `state` (`busy`, `capacity`) | worker | worker |
| 15 | `nexus_agent_runs_total` | counter | `mode`, `source_app`, `service`, `status` (`completed`, `failed`, `cancelled`, `limit`), `end_reason` | worker | agent |
| 16 | `nexus_agent_run_duration_seconds` | histogram (1; 5; 15; 60; 300; 900; 3600; 14400; 86400) | `mode`, `service` | worker | agent |
| 17 | `nexus_agent_run_first_event_seconds` | histogram (0,5; 1; 2; 5; 10; 20; 30; 60) | `mode` | worker | agent |
| 18 | `nexus_agent_start_seconds` | histogram (0,1; 0,25; 0,5; 1; 2; 5) | `kind` | worker | agent |
| 19 | `nexus_agent_model_spend_ratio` | gauge | `scope` (`global`, `app`), `period` (`day`, `month`) — wykorzystanie limitu wydatków 0–1, bez etykiety użytkownika | worker | agent |
| 20 | `nexus_agent_model_api_errors_total` | counter | `status` (`429`, `529`, `401`, `403`, `5xx`, `connection`), `api` (`agent_sdk`, `messages`) | worker | agent |
| 21 | `nexus_agent_tool_calls_total` | counter | `tool`, `status` | worker | agent |
| 22 | `nexus_agent_tool_call_duration_seconds` | histogram | `tool` | worker | agent |
| 23 | `nexus_agent_sandbox_starts_total` | counter | `status` (`started`, `failed`) | worker | agent |
| 24 | `nexus_agent_server_program_runs_total` | counter | `domain`, `status` | worker | agent |
| 25 | `nexus_agent_credits_consumed_total` | counter | `service` | worker | agent |
| 26 | `nexus_agent_mcp_bridge_connections` | gauge | — | worker (most MCP działa w procesie roboczym; `solutions/12-r12.md` podaje API — zgłoszenie) | własne |
| 27 | `nexus_agent_heavy_runs_active` | gauge | — | worker | własne |
| 28 | `nexus_agent_program_catalog_errors` | gauge | — | worker | własne |
| 29 | `nexus_agent_billing_report_failures_total` | counter | — | worker | własne |
| 30 | `nexus_agent_memory_snapshot_failures_total` | counter | `reason` (`unavailable`, `rejected`, `too_large`) | worker | własne |
| 31 | `nexus_agent_interactions_open` | gauge | `kind` (`selection`, `question`, `choice`, `approval`) | API | własne |

Sprawdzenie (kryterium kroku „Obserwowalność”): `( curl -s 127.0.0.1:9378/metrics; curl -s 127.0.0.1:<port metryk procesu roboczego w środowisku test z rejestru skladniki.json>/metrics ) | grep -oE '^# TYPE nexus_agent_[a-z_]+' | sort -u | wc -l` = 31 i lista równa plikowi wzorcowemu `nexus-agent/observability/metryki.txt` (31 wierszy, ta tabela); `promtool check metrics` zielone. Wywołania `ToolContext.complete` liczone w `tool_calls_total` narzędzia wołającego (bez osobnej rodziny).

Alerty (`solutions/12-r12.md`, rozdział „Alerty”, wyrażenia na nazwach z tabeli): `AgentApiKeyRejected` (`increase(nexus_agent_model_api_errors_total{status=~"401|403"}[5m]) > 0`, krytyczny — klucz API odrzucony), `AgentApiSpendLimitNear` (`nexus_agent_model_spend_ratio > 0.8` przez 15 min, ostrzeżenie), `AgentApiSpendLimitReached` (`nexus_agent_model_spend_ratio >= 1` przez 5 min, krytyczny), `AgentFirstEventSlow` (p95 `run_first_event_seconds` > 30 s), `AgentSandboxFailing` (`increase(nexus_agent_sandbox_starts_total{status="failed"}[10m]) >= 3`), `AgentPlatformFailures` (udział przebiegów `failed` z `end_reason` ∈ {`internal`, `sandbox_unavailable`} > 5% w 1 h przy ≥ 20 przebiegach), `AgentBillingReportFailing` (`increase(nexus_agent_billing_report_failures_total[30m]) > 10`).

SLO (`solutions/12-r12.md`, rozdział „SLO”, plik `observability/slo.yml` repozytorium): przyjęcie przebiegu (`POST /api/agent/v1/runs` bez 5xx) 99,5% miesięcznie; start przebiegu i zadania od przyjęcia p99 ≤ 1 s (`start_seconds`, bez kolejki); odmowy z braku pojemności (`end_reason=capacity`) = 0 w miesiącu; pierwsze zdarzenie SSE po podjęciu p95 < 10 s; przebiegi zakończone błędem platformy (`end_reason` ∈ {`internal`, `sandbox_unavailable`}) ≤ 1% dobowo; przebiegi zakończone `end_reason=model_api_error` ≤ 1% dobowo.

## 15. Bezpieczeństwo i limity


| Obszar | Ustalenie |
|---|---|
| Zakresy | `nexus.agent` (użytkownik), `nexus.agent.internal` (usługi: `nexus-agents`, `nexus-identity`, kontynuacja zadań usług, panel operatora `nexus-platform-service` — dostęp do tras ograniczony listą `x-nexus-clients`), `nexus.<app>.read\|write` (tylko w tokenach delegowanych wydawanych przez `nexus-identity` po decyzji `nexus-memory`) |
| Izolacja kont | zasób cudzy → 404; `owner_id` obowiązkowy w `ToolContext`, serwisie plików i konektorach; katalog konfiguracji Agent SDK per użytkownik; piaskownica bez sieci hosta |
| Dane w modelu | treść z aplikacji jako dane w bloku z losowym znacznikiem; korpus prób wstrzyknięć z `nexus-mail-copilot` w testach konektorów; akcje zapisu tylko jako propozycje |
| Operacje w `audit_log` | katalog `solutions/13-r13.md`, rozdział „Katalog działań rejestrowanych (minimum)”, dla `agent-nexus` bez zmian nazw: `interaction.approved`, `interaction.rejected`, `mail.send_requested`, `calendar.delete_requested`, `conversation.deleted`, `model_access.paused`, `run.cancelled_by_operator`, `account.purged`, `program.network_denied` (próbkowane), `model_license.blocked`; rozszerzenie (zgłoszenie do `solutions/13-r13.md`): `chat.send_requested`, `contacts.merge_requested`, `model_access.resumed`, `spend_limit.changed` → `agent.audit_log` w modelu `solutions/13-r13.md`, rozdział „Model wpisu”; nazwy `pending_action.*` z poprzedniej wersji wycofane |
| Sekrety | klucz API Anthropic wyłącznie w pliku 0600 manifestu sekretów (`LoadCredential`), poza bazą, dziennikami i piaskownicą (proxy modelu podmienia token przebiegu, rozdział „Dostęp do modeli: Claude Agent SDK, klucz API i limity wydatków”), maskowanie plików sekretów w `/danaco-nexus/danaco-programs`, środowisko piaskownicy budowane od zera |
| Limity (wartości z `config.py`) | `worker_concurrency=24` (docelowo usunięte — start bez kolejki, rozdział „Start bez kolejki i pojemność serwera (decyzja właściciela 04.10.2026)”), `tool_threads=8`, `run_timeout_minutes=1440`, `run_timeout_research_minutes=360`, `run_idle_s=21600`, `run_resume_max=10`, `agenci_max_podagentow=15`, `sesja_po_kredytach_h=24`; wejście: tekst ≤ 100 000, pliki ≤ 500, kontekst strony ≤ 60 000 znaków; limity planu z `nexus-billing` |
| Retencja | `run_events` 90 dni po zakończeniu; rozmowy do usunięcia przez użytkownika; incognito usuwane po bezczynności (`incognito.sprzataj_bezczynne`, co 300 s); zapis sesji Agent SDK rozmów zatrzymanych z braku kredytów kasowany po 24 h (`zwolnij_sesje_bez_kredytow`) |
| Model zagrożeń piaskownicy | wymagania i STRIDE prowadzi `solutions/13-r13.md` (temat „Bezpieczeństwo i RODO ekosystemu Nexus”); ten dokument odpowiada za wykonanie |
| Działania nieodwracalne | wyłącznie przez prośbę `agent.interactions` z `kind='approval'` i zatwierdzeniem użytkownika (także przy zgodzie `.write`, `architektura-memory.md`, decyzja „Wysłanie poczty i wiadomości czatu przez agenta zawsze z potwierdzeniem w rozmowie”; `solutions/13-r13.md`, decyzja „Działania nieodwracalne agenta: `agent.interactions` `kind='approval'`”); korpus ≥ 50 prób wstrzyknięć w CI: 0 działań bez zatwierdzenia (`solutions/13-r13.md`, krok „Wspólny korpus testów wstrzyknięć”) |
| Kontrakt prywatności (`solutions/13-r13.md`, rozdział „Usunięcie konta we wszystkich aplikacjach — jedna procedura”, `architektura-tozsamosc.md`, rozdział „Usunięcie konta — jedna procedura”) | rejestracja odbiorcy w tabeli `deletion_consumers` modułu `deletion/` `nexus-identity`: wiersz `consumer='agent'`, `phase=1`, `required=true`, oraz trasa zatrzymania `stop_url='/api/agent/v1/internal/accounts/{sub}/stop-runs'`; procedura według rozstrzygnięcia wiążącego „Usunięcie konta” (`architektura-nexus.md`, rozdział „Cykl życia konta”): `stop-runs` wołane synchronicznie przez `nexus-identity` (krok 2, 200 `{"stopped":n,"running":0}` / 409 `konflikt` z `conflict=runs_in_progress`), potem konsument `identity.account.deleted` usuwa dane i potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/agent` z `{"deletion_id","result":"deleted"}` (konto nieznane też `deleted`; brak odpowiedzi ani 404 magazynu nie jest potwierdzeniem); część eksportu: konsument `identity.account.export_requested` → `PUT /api/identity/v1/internal/exports/{id}/parts/agent` (ZIP z `README.txt`, nagłówek `Repr-Digest`) |
| Piaskownica — wymagania `solutions/13-r13.md`, rozdział „Wymagania dla piaskownicy” | wymagania dla piaskownicy jako testy `nexus-agent/tests/piaskownica/` (oznaczenie `serwer`, `NEXUS_WYMAGAJ_PIASKOWNICY=1`) w kontroli jakości przedsionka; nowe w tym składniku: „`.git` bez zapisu”, „git w piaskownicy”, „przeglądarka w piaskownicy”, „limit połączeń mostu MCP”, „limity jednostek”, „filtr seccomp”, „odmowa startu bez piaskownicy”, „brak tokenu modelu w katalogach zapisywalnych”, „twardy limit czasu programu”, „osobne konto piaskownicy”, „owner_id obowiązkowy” i „oznaczanie pochodzenia treści generatywnych” (szablony generatywne oznaczone i tylko wagi z `commercial_ok=true`, rozdział „Rejestr licencji modeli `modele.yaml` i kontrola `sprawdz-licencje-modeli.py`”); wymaganie „przeglądarka na urządzeniu” w kontroli jakości `nexus-agents` |

## 16. Model testowy E2E (przedsionek)


Rozstrzygnięcie sprawy otwartej z `architektura-ai.md` („Model testowy dla E2E na przedsionku — NIEZNANE, do decyzji w `architektura-agent-nexus.md`”): **dwa poziomy**.

| Poziom | Silnik | Gdzie i kiedy | Co sprawdza | Kontrola jakości |
|---|---|---|---|---|
| 1. Atrapa Agent SDK (deterministyczna) | `nexus_agent_fake_sdk` — pisana od nowa (kod `backend/tests/fake_claude.py` nie jest przenoszony): implementacja interfejsu transportu SDK (`Transport`, przekazywana jako `transport` do `ClaudeSDKClient`) odtwarzająca nagrane komunikaty ze scenariusza (`AssistantMessage`, `ResultMessage` z `usage` i `total_cost_usd`, `RateLimitEvent`, błędy z `api_error_status`), wywołująca narzędzia **prawdziwego** serwera MCP Nexusa i zapisująca sesję w katalogu `CLAUDE_CONFIG_DIR` konta; dla `ToolContext.complete` — klient HTTP biblioteki `anthropic` z nagranymi odpowiedziami; bez klucza API i bez ruchu do Anthropic | CI każdego repozytorium (testy integracyjne) i instancja przedsionka `nexus-agent` (konfiguracja `model_backend=fake`); na produkcji niedozwolona — `/health/ready` 503, gdy `model_backend` wskazuje atrapę | cykl przebiegu, SSE i wznowienie `Last-Event-ID`, dopiski, anulowanie (`interrupt`), podagenci, błędy API 429, 529 i 401, limit wydatków i budżet przebiegu, rozliczenie `agent.model_usage`, zadania w tle, interakcje, narzędzia pakietów usług | **tak** — kontrola jakości przedsionka `nexus-agent` i E2E usług `architektura-ai.md`–`architektura-video.md` |
| 2. Klucz API przedsionka (rzeczywisty) | Claude Agent SDK z osobnym kluczem API przedsionka (sekret `anthropic_api_key` środowiska przedsionka) i limitem wydatków przedsionka (globalny dzienny) | przedsionek, test dymny po każdym wydaniu i raz na dobę | zgodność odwzorowania komunikatów SDK i pól błędów z bieżącą wersją SDK, rozliczenie kosztu rzeczywistego (`cost_usd` z `ResultMessage` równy sumie wierszy `agent.model_usage`) | nie — wynik w raporcie wydania; niezgodność blokuje podniesienie wersji `claude-agent-sdk` |

Sterowanie scenariuszem atrapy na przedsionku: nagłówek `X-Nexus-Test-Scenario` przyjmowany **wyłącznie** na instancji przedsionka i tylko z tokenem konta testowego (`nexus_test_account=true` w tokenie przedsionka) — przekazywany do atrapy transportu przebiegu. Scenariusze (lista z atrapy Nexusa 1.0): `tool`, `agents`, `text`, `sleep`, `auth` (401 klucza), `hang`, `zuzycie`, `tlo`, `crash`, `dopisek`, `limit` (429 z `RateLimitEvent`), `przegladarka-gosc`; nowe: `budget` (wynik `error_max_budget_usd`), `interaction` (prośba `selection` i oczekiwanie na odpowiedź), `approval` (prośba `kind=approval` z `action=mail.send` — propozycja wysłania poczty), `tool:<nazwa>` (wywołanie wskazanego narzędzia pakietu usługi z argumentami z wejścia — dla E2E `architektura-ai.md`, `architektura-agents.md`–`architektura-audio.md`), `context_denied` (przebieg z odmową z `/context`). Nagrania strumieni ze scenariuszy (`testing/fake_sdk/recordings/*.jsonl`) są wejściem testów kontraktowych `@nexus/sse-client`.

Limity kosztu poziomu 2: `credit_limit_per_run=50`, najwyżej 20 przebiegów na dobę (licznik w `agent.runs` dla konta testowego), `run_timeout` 5 min, tryb `chat` bez narzędzi ciężkich; przekroczenie → test dymny pomija poziom 2 z ostrzeżeniem.

## 17. Bezpieczeństwo i dane osobowe — wymagania `solutions/13-r13.md` dla składnika

Wymagania z opracowania r13 (`solutions/13-r13.md`), odfiltrowane do wierszy dotyczących składnika. Zasady wspólne dla wszystkich usług (izolacja kont, `audit_log`, retencja, procedura usunięcia konta i eksportu) — `architektura-nexus.md`, załącznik „Kontrakty wspólne — treść pełna”, i `solutions/13-r13.md`.

### 17.1 Granice zaufania ekosystemu (`solutions/13-r13.md`, rozdział „Granice zaufania”)

| Nr | Granica | Strona mniej zaufana → bardziej zaufana | Kanał |
|---|---|---|---|
| G4 | aplikacja Free → Agent Nexus (punkt rozszerzenia) | kontekst z aplikacji → `nexus-agent` | `POST /api/agent/v1/runs` z `source_app`, `context_refs[]` |
| G16 | materiał osoby trzeciej → usługi twórcze | próbka głosu i oświadczenie użytkownika o zgodzie osoby nagranej (pole wyboru), zdjęcia twarzy → `audio`, `studio`, `video` | `POST /api/audio/v1/voices/clones`, renderowanie w kolejce `nexus-agent` (`architektura-audio.md`, decyzja „Klony głosu tylko z rekordem zgody `media.voice_consents`”) |

### 17.2 Model zagrożeń STRIDE (`solutions/13-r13.md`, rozdział „Model zagrożeń STRIDE”)

| Nr | Granica | S/T/R/I/D/E | Zagrożenie | Przeciwdziałanie | Składnik odpowiedzialny | Sprawdzenie | Audyt |
|---|---|---|---|---|---|---|---|
| 15 | serwer Caddy → aplikacje Free | T | przekroczenie przestrzeni planu wynikami agenta | jeden licznik przestrzeni w `cloud` (temat „Wspólne dane i synchronizacja”), zapis wyników pod blokadą przestrzeni | `cloud`, `agent-nexus` | test: limit 1 MB, wynik 2 MB → brak pliku, komunikat | §5.2 |
| 17 | aplikacja Free → Agent Nexus | E | aplikacja Free wywołuje agenta bez Premium | punkt rozszerzenia renderowany i API przyjmowane tylko przy `nexus_plan=premium` i `nexus_active=true`; `nexus-agent` sprawdza oświadczenia niezależnie (402 `wymagany-premium`) | `agent-nexus`, aplikacje Free | test: token Free → `POST /api/agent/v1/runs` → 402; test interfejsu: brak punktu w DOM | — |
| 18 | aplikacja Free → Agent Nexus | T | wstrzyknięcie poleceń w treści poczty, strony, dokumentu przekazanej agentowi | treść z aplikacji jako dane w ograniczniku z losowym znacznikiem; działania nieodwracalne (wysyłka, usunięcie, publikacja, płatność, udostępnienie) tylko przez prośbę w tabeli `agent.interactions` (`kind='approval'`) z zatwierdzeniem `POST /api/agent/v1/runs/{run_id}/interactions/{interaction_id}` z `decision` (rozdziały „Trasy REST” i „Model danych — schemat `agent` (PostgreSQL)”, decyzja „Jedna tabela próśb `agent.interactions` z `kind` ∈ {`selection`, `question`, `choice`, `approval`}”; dziś `biuro_oczekujace` i `oczekujace.py`); korpus prób w testach | `agent-nexus`, `agents` | korpus ≥ 50 prób w CI: 0 działań nieodwracalnych poza `agent.interactions` (`kind='approval'`) i bez zatwierdzenia (kryterium kroków „Konektory danych aplikacji Free” i „Prośby do użytkownika w jednej tabeli agent.interactions”) | — (wzór: Nexus Mail ADR-0024) |
| 19 | Agent Nexus → dane aplikacji | I | agent czyta dane aplikacji bez zgody lub po jej cofnięciu | token przebiegu z zakresami wyłącznie z aktywnych zgód w `nexus-memory`; cofnięcie zgody (`memory.grant.revoked`) unieważnia tokeny przebiegów w ≤ 60 s; dziennik dostępu agenta widoczny dla użytkownika | `memory`, `agent-nexus`, aplikacje Free | test: cofnięcie `nexus.mail.read` → kolejne wywołanie API poczty z tokenem przebiegu → 403 `wymagana-zgoda` (kod jak w kroku „Konektory danych aplikacji Free” planu agent-nexus i w `architektura-agents.md`, rozdział „REST `/api/agents/v1`”) | — |
| 21 | worker → piaskownica | E | ucieczka z piaskownicy przez metadane `.git` decydujące o montowaniach | `.git` montowany tylko jako katalog przez `--bind-fd` z `O_PATH\|O_NOFOLLOW`; ścieżki drzew roboczych wyłącznie z bazy | `agent-nexus`, `workspace` | test podmiany dowiązaniem (T1 z planu naprawy) | §4.1 |
| 22 | worker → piaskownica | E | wykonanie poleceń z prawami usługi przez konfigurację git (`diff.external`, filtry, haki) | wszystkie operacje git na repozytoriach użytkownika wewnątrz `bwrap`, środowisko od zera, `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null`, `core.hooksPath=/dev/null`; wszystkie operacje git serwera, polecenia, klon i terminal w procesach `nexus-workspace` przez bibliotekę `nexus_agent_sandbox` (profil odczytu bez sieci z repozytorium tylko do odczytu; `architektura-workspace.md`, decyzja „operacje kodu w procesach nexus-workspace przez nexus_agent_sandbox” (wersja 2), `architektura-agent-nexus.md`, decyzja „`kind` to zamknięta lista `agent_run`, `program`, `tool`, `vm_session`”, rozdz. 18.2) | `workspace`, `agent-nexus` (biblioteka) | test: `.git/config` z `diff.external` → program nie wykonany poza piaskownicą | §4.2 |
| 23 | worker → piaskownica | E | błąd silnika przeglądarki daje kod z prawami usługi | sterownik i Chromium w `bwrap`, środowisko od zera, profil per przebieg, bez dostępu do katalogu sesji Agent SDK, bazy i kluczy | `agent-nexus` (`agents` dla agenta przeglądarki) | test: w procesie przeglądarki brak zmiennych `NEXUS_*`, brak dostępu do katalogu sesji Agent SDK | §4.3 |
| 24 | worker → piaskownica | D | wyczerpanie pamięci i procesów serwera przez przebieg | jednostka przejściowa systemd per przebieg (`nexus-agent-run-<run_id>`) i per zadanie programu (`nexus-agent-task-<task_id>`) — nazwy z `architektura-agent-nexus.md`, rozdział „Piaskownica bwrap, proxy sieci i most MCP” — w plasterku `nexus-agent-runs.slice` (`MemoryMax`, `TasksMax`, `CPUQuota`, `RuntimeMaxSec`); limit połączeń mostu MCP 4 i uruchomień 32; limity jednostek workerów | `agent-nexus`, `platforma` | test „fork bomb” i „pochłanianie pamięci”: przebieg `failed`, worker i inne przebiegi żyją | §3.5, §4.4, §3.16 |
| 25 | worker → piaskownica | I | treść wyjątków (SQL, ścieżki, adresy) trafia do modelu i użytkownika | stały komunikat z identyfikatorem zdarzenia; pełny wyjątek tylko do dziennika; błędy API w RFC 9457 | `agent-nexus`, każde API | test: wynik narzędzia z wyjątkiem bazy nie zawiera `SELECT`, `/danaco/`, `host=` | §4.13 |
| 27 | worker → piaskownica | D | utrata kontroli nad przebiegiem (brak anulowania, przebieg wiszący) | odporna pętla anulowania i strażnika, zamykanie przebiegu po wyjątku, unikalny `worker_id`, blokada doradcza na rozmowę | `agent-nexus` | testy z planu naprawy (2 failed na HEAD → passed) | §4.5, §4.6, §4.7, §4.14 |
| 29 | serwer → dostawcy | I | przekazanie treści do dostawcy modelu bez podstawy i informacji | Free bez przekazań do modelu; w Premium obowiązek informacyjny (rozdz. 11), umowa powierzenia (D19), zakres danych ograniczony do bieżącego zadania | `agent-nexus`, `home`, `witryna` | test architektoniczny: żaden pakiet Free nie zależy od klienta modelu (`import-linter`/`dependency-cruiser`); test E2E: Free nie wysyła ruchu do `api.anthropic.com` | — |
| 31 | serwer → dostawcy | D | wyczerpanie wspólnego limitu wydatków API modelu przez jedno konto | limit wydatków na użytkownika i na aplikację (rozdział „Dostęp do modeli: Claude Agent SDK, klucz API i limity wydatków”), limity równoległych przebiegów per konto, rezerwacja kredytów i kontrola salda przed każdym wywołaniem API (ten sam rozdział) | `agent-nexus`, `platnosci` | test: 3 równoległe akcje przy limicie 2 → trzecia 429; saldo z rezerwacją → 402 | §5.1, §5.3, §4.17 |
| 54 | serwer → przeglądarka Nexus One | I | treść stron (bankowość, poczta, dane osób trzecich) trafia do modelu i dziennika | obserwacja jako blok danych, `text` ≤ 60 000 znaków; dziennik kroków bez wartości wpisywanych w pola (`params_redacted`), retencja 30 dni; zrzuty ekranu tylko na żądanie, do Cloud użytkownika; informacja przed pierwszym zadaniem (rozdz. 11 pkt 3) | `agents`, `agent-nexus` | test: `type` w pole e-mail → `browser_task_steps.params_redacted` zawiera tylko długość i rodzaj pola; zadanie retencji usuwa kroki starsze niż 30 dni | — |
| 59 | wagi modeli i zasoby z licencjami → wynik klienta | T | użycie w płatnej usłudze wag o licencji niekomercyjnej (FLUX.1 Kontext [dev], `bria-rmbg` w `rembg`, `lektor-omnivoice`) albo programu wymagającego licencji (Remotion) | rejestr `modele.yaml` w `nexus-agent` (plik wag, licencja, `commercial_ok`, źródło karty); kontrola rejestru szablonów odrzuca szablon usługi Premium odwołujący się do pliku wag lub programu bez `commercial_ok=true`; przegląd licencji przy każdym nowym pliku wag | `agent-nexus` (rejestr), `studio`, `video`, `audio` | `sprawdz-licencje-modeli.py` w kontroli jakości `nexus-agent`: szablon z `flux-kontext` → kod ≠ 0; wszystkie szablony `studio.*`, `video.*`, `audio.*` → wagi z `commercial_ok=true` | — (`architektura-studio.md` ryzyka, `architektura-video.md`, decyzja „`remotion` poza usługą do decyzji właściciela”) |
| 60 | wagi modeli i zasoby z licencjami → wynik klienta | R | treść wygenerowana przez AI bez oznaczenia (AI Act art. 50 ust. 2, stosowany od 2.08.2026) i deepfake bez ujawnienia (art. 50 ust. 4) | każdy wynik kroku generatywnego oznaczany w kolejce `nexus-agent` (`pochodzenie.oznacz`): IPTC `DigitalSourceType=trainedAlgorithmicMedia` (obraz, wideo), znacznik w metadanych audio; etap 2 — manifest C2PA (D20, certyfikat); render wyłącznie z materiałów użytkownika bez oznaczenia; regulamin nakłada na użytkownika obowiązek ujawnienia deepfake | `agent-nexus`, `studio`, `video`, `audio` | test na każdym szablonie generatywnym: `exiftool -XMP-iptcExt:DigitalSourceType` = `…/trainedAlgorithmicMedia`; dla audio `ffprobe -show_format` zawiera znacznik pochodzenia | — (`architektura-studio.md` fakty wyjściowe, `architektura-video.md` F10) |

### 17.3 Wymagania dla piaskownicy Agenta Nexus (sprawdzalne testem) (`solutions/13-r13.md`, rozdział „Wymagania dla piaskownicy”)

| Nr | Wymaganie | Test (asercja) | Źródło |
|---|---|---|---|
| P8 | operacje git wykonywane przez serwer na repozytorium użytkownika działają w `bwrap` z `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null`, `core.hooksPath=/dev/null`, `core.attributesFile=/dev/null`, `core.fsmonitor=false`, `core.pager=cat`, `--no-ext-diff`, `--no-textconv`; zapis i odczyt w `.git` z `O_NOFOLLOW`. Dotyczy obu miejsc: przebiegu agenta w sesji Kod w `nexus-agent` i wszystkich operacji git serwera (`status`, `diff`, `log`, `show`, `grep`, `ls-files`, `worktree`, scalanie, `init`, `bundle`), poleceń, klonu i terminala w procesach `nexus-workspace` (`architektura-workspace.md`, decyzja „operacje kodu w procesach nexus-workspace przez nexus_agent_sandbox” (wersja 2), `architektura-agent-nexus.md`, decyzja „`kind` to zamknięta lista `agent_run`, `program`, `tool`, `vm_session`”); w obu miejscach ta sama biblioteka `nexus_agent_sandbox` (rozdz. 18.2) | `test_git_diff_external_nie_wykonuje`: `.git/config` z `diff.external=<skrypt tworzący plik znacznik>` → po `GET status/diff` brak pliku znacznika poza piaskownicą | `06/§4.2` |
| P12 | proces piaskownicy ginie z rodzicem; po zabiciu workera nie zostaje żaden proces przebiegu | `test_brak_sierot`: `kill -9` workera testowego → po 5 s `systemctl --user list-units 'nexus-agent-*'` puste (wzorzec nazw jak w kryterium kroku „Jednostki przejściowe przebiegów i zadań”) | `--die-with-parent` |
| P21 | procesy piaskownicy działają na osobnym koncie systemowym (`nexus-sandbox`, bez dostępu do plików usługi), a nie na UID usługi | `test_uid_piaskownicy`: `id -u` w środku po odwzorowaniu z zewnątrz ≠ UID `nexus-agent`; plik usługi 0600 zamontowany przypadkiem → `EACCES` | nowe; wykonalność do potwierdzenia na `bwrap` 0.11.1 i `systemd-run --uid` (decyzja 10) |
| P23 | każdy szablon zadania generatywnego (`studio.*`, `video.*`, `audio.*`) kończy się krokiem oznaczenia pochodzenia, a odwołuje się wyłącznie do wag z `commercial_ok=true` w `modele.yaml` | `test_szablony_generatywne_oznaczone`: dla każdego szablonu z klasą `model` uruchomienie na danych testowych → znacznik IPTC obecny; `sprawdz-licencje-modeli.py` kod 0 | zagrożenia „użycie w płatnej usłudze wag o licencji niekomercyjnej” i „treść wygenerowana przez AI bez oznaczenia”; wykonanie: krok „Rejestr narzędzi z pakietów składników” (rejestr i kontrola, rozdz. 18.6) i krok „Jednostki przejściowe przebiegów i zadań” (`provenance.py`, kryterium wymagań dla piaskownicy) |

### 17.4 Katalog działań rejestrowanych (minimum) (`solutions/13-r13.md`, rozdział „Katalog działań rejestrowanych (minimum)”)

| Składnik | `action` |
|---|---|
| `agent-nexus` | `interaction.approved`, `interaction.rejected` (działania nieodwracalne z `agent.interactions` (`kind='approval'`), decyzja „Jedna tabela próśb `agent.interactions` z `kind` ∈ {`selection`, `question`, `choice`, `approval`}”), `chat.send_requested`, `contacts.merge_requested`, `model_access.resumed`, `spend_limit.changed`, `mail.send_requested`, `calendar.delete_requested`, `conversation.deleted`, `model_access.paused`, `run.cancelled_by_operator`, `account.purged`, `program.network_denied` (próbkowane), `model_license.blocked` (szablon odrzucony przez rejestr licencji) |

### 17.5 Retencja danych na składnik (`solutions/13-r13.md`, rozdział „Retencja danych”)

| Składnik | Dane | Okres | Mechanizm / podstawa |
|---|---|---|---|
| `agent-nexus` | rozmowy, przebiegi, `run_events`, `tool_calls` | do usunięcia rozmowy przez użytkownika | czynność „praca agenta” |
| `agent-nexus` | katalog roboczy przebiegu | usuwany po zakończeniu przebiegu | `runner.py` |
| `agent-nexus` | działania oczekujące | do decyzji + 30 dni historii | `HISTORIA_DZIALAN_DNI` |
| `agent-nexus` | dane u dostawcy modelu | według umowy powierzenia (D19) — wpisać po akceptacji | czynność „przekazanie do modelu” |
| `agent-nexus` | `run_events` | 90 dni po zakończeniu przebiegu | `architektura-agent-nexus.md`, rozdział „Bezpieczeństwo i limity” |
| `agent-nexus` | prośby o zatwierdzenie (`agent.interactions`, `kind='approval'`) | `open` wygasa po 7 dniach (`expired`); rozstrzygnięte 30 dni (`HISTORIA_DZIALAN_DNI`), potem usunięcie wiersza z `payload`; wpis `audit_log` zostaje wg retencji `audit_log` | `architektura-agent-nexus.md`, rozdział „Model danych — schemat `agent` (PostgreSQL)”, decyzja „Jedna tabela próśb `agent.interactions` z `kind` ∈ {`selection`, `question`, `choice`, `approval`}” |
| `agent-nexus` | prośby blokujące przebieg (`agent.interactions`: `selection`, `question`, `choice`) | wygasają po 1 h; usuwane razem z przebiegiem (`run_events` 90 dni) | `architektura-agent-nexus.md`, rozdział „Model danych — schemat `agent` (PostgreSQL)” |
| `agent-nexus` | zapis sesji Agent SDK rozmów zatrzymanych z braku kredytów | 24 h | `zwolnij_sesje_bez_kredytow` |
| `agent-nexus` | rejestr licencji modeli (`modele.yaml`) | bezterminowo (dane techniczne, bez danych osobowych) | — |

### 17.6 Utrata Premium — jedna oś czasu dla wszystkich usług Premium (`solutions/13-r13.md`, rozdział „Utrata Premium — jedna oś czasu”)

| Dzień | Stan | Powiadomienie (temat „Powiadomienia w ekosystemie Nexus”) | Dotyczy |
|---|---|---|---|
| 0 | dane tylko do odczytu, eksport i usuwanie dostępne; przetwarzanie zatrzymane (indeksowanie, automatyzacje `paused`/`plan_inactive`, przebiegi odrzucane 402); publikacje Builder wycofane po karencji z `solutions/14-r14.md`, instancje `suspended` | e-mail i centrum powiadomień: termin usunięcia, odnośnik do eksportu | `memory`, `agents`, `agent-nexus`, `builder`, `workspace`, `studio`, `video`, `audio`, `ai` |

### 17.7 Sekwencja (`solutions/13-r13.md`, rozdział „Przebieg”)

| Krok | Kto | Działanie | Zdarzenie / interfejs | Warunek przejścia |
|---|---|---|---|---|
| 1 | `tozsamosc` → `agent-nexus`, `agents` | zatrzymanie: `POST /api/agent/v1/internal/accounts/{sub}/stop-runs` (przebiegi `starting` → `cancelled`, trwające → `cancel_requested`, oczekiwanie do 20 s, blokada nowych przebiegów konta) oraz `POST /api/agents/v1/internal/accounts/{sub}/stop-runs` (automatyzacje wyłączone, zadania przeglądarki anulowane, kanały urządzeń zamknięte) | 200 `{"stopped":n,"running":0}`; 409 `konflikt` (`conflict=runs_in_progress`, `running`) → procedura przerwana, konto bez zmian, 409 dla klienta (`06/§1.8`) | obie odpowiedzi 200 |

### 17.8 Kontrakt prywatności — trasy i zdarzenia na składnik (`solutions/13-r13.md`, rozdział „Co usuwa każdy odbiorca”)

| Trasa / zdarzenie | Wołający | Odpowiedź |
|---|---|---|
| `POST /api/<id>/v1/internal/accounts/{sub}/stop-runs` | `nexus-identity` (krok 2 procedury z `architektura-nexus.md`, rozdział „Cykl życia konta”) | tylko `agent-nexus` i `agents` |
| zdarzenie `identity.account.deleted` → `POST /api/identity/v1/internal/deletions/{sub}/receipts/<id>` | każdy składnik jako konsument (krok 4) | potwierdzenie `{"deletion_id","result":"deleted"}` |

| Składnik | Odbiorca usunięcia | usuwa (konsument `identity.account.deleted`) | `stop-runs` | Część eksportu (zawartość, formaty) | Trasa użytkownika w opracowaniu (zostaje) | Potwierdzenie informacyjne |
|---|---|---|---|---|---|---|
| `agent-nexus` | faza 1 | rozmowy, wiadomości, przebiegi, `run_segments`, `run_events`, `tool_calls`, `tasks`, `interactions` (także otwarte `approval` — działanie nie zostanie wykonane po usunięciu konta), lokalna kopia zapisów sesji Agent SDK (`agent_sessions_local`; zapisy główne usuwa `memory`), pamięć budów | `POST /api/agent/v1/internal/accounts/{sub}/stop-runs` | rozmowy JSON i Markdown, lista przebiegów z kosztem (bez `run_events`) | — | — |

### 17.9 Obowiązek informacyjny o dostawcy modelu w Premium (`solutions/13-r13.md`, rozdział „Obowiązek informacyjny o dostawcy modelu (Premium)”)

| Nr | Wymaganie | Miejsce | Składnik |
|---|---|---|---|
| 3 | Przy pierwszym uruchomieniu Agenta Nexus i przy pierwszym udzieleniu zgody na dane aplikacji (np. `nexus.mail.read`): krótka informacja, które dane z tej aplikacji trafią do modelu przy użyciu | dialog w powłoce Nexus Home, punkt rozszerzenia aplikacji | `agent-nexus`, `memory` |

### 17.10 Rejestr czynności — nowy układ (`solutions/13-r13.md`, rozdział „Rejestr czynności”)

| Czynność (dziś) | Nowa czynność | Składnik | Zmiana |
|---|---|---|---|
| praca agenta | Praca Agenta Nexus (Premium) | `agent-nexus`, `ai`, `agents` | tylko Premium |
| przekazanie do modelu | Przekazanie do dostawcy modelu (Premium) | `agent-nexus` | instrument z D19 |
| — | **nowe CZ-19**: Sterowanie przeglądarką Nexus One przez agenta (Premium) | `agents` (`browser_tasks`, `browser_task_steps`), `agent-nexus` | dane: cel zadania, adresy i tytuły stron, tekst strony przekazywany do modelu (także dane osób trzecich widoczne na stronie), decyzje potwierdzeń; retencja kroków 30 dni; przekazanie do dostawcy modelu jak w czynności „przekazanie do modelu” |
| — | **nowe CZ-20**: Generowanie treści AI z oznaczeniem pochodzenia | `studio`, `video`, `audio`, `agent-nexus` | dane wejściowe użytkownika (opisy, materiały), metadane pochodzenia w wynikach; bez danych osobowych w metadanych (`--disable-image-metadata`, usuwanie EXIF/GPS przy eksporcie) |

### 17.11 Dokumenty prawne do aktualizacji (`solutions/13-r13.md`, rozdział „Dokumenty prawne 2.0”)

| Dokument | Dziś | Zmiana w Nexus 2.0 | Źródło / składnik |
|---|---|---|---|
| Wykaz licencji modeli i zasobów | brak | publiczna strona z modelami używanymi w Premium (nazwa, licencja, zastosowanie) generowana z `modele.yaml` | `witryna`, `agent-nexus` |

### 17.12 Naprawy z audytu 06 przypisane do składników (`solutions/13-r13.md`, rozdział „Naprawy z audytu 06”)

| Audyt | Błąd (skrót) | Waga po weryf. | Składnik docelowy | Kryterium ukończenia w składniku (maszynowe) |
|---|---|---|---|---|
| `06/§1.8` | usunięcie konta bez zatrzymania przebiegów | NISKI | `agent-nexus`, `agents`, `tozsamosc` | `tests/test_usuwanie_konta.py::test_usuniecie_konta_najpierw_zatrzymuje_trwajace_zadanie` (`architektura-tozsamosc.md`); test `nexus-agent`: przebieg `running` → `POST /api/agent/v1/internal/accounts/{sub}/stop-runs` → 200 po zamknięciu; po 20 s bez stanu końcowego 409 i konto bez zmian; test `nexus-agents`: `stop` wyłącza automatyzacje |
| `06/§3.5` | workery bez limitów i utwardzenia | WYSOKI | `platforma`, `agent-nexus` | `renderuj.py --sprawdz` kod 0 przed promocją; `systemctl show nexus-agent-worker -p MemoryMax,TasksMax` = wartości z szablonu; wymaganie „limity jednostek” |
| `06/§4.1` | `.git` zapisywalny, wpływa na montowania | KRYTYCZNY | `agent-nexus`, `workspace` | wymaganie „`.git` bez zapisu” |
| `06/§4.2` | git poza piaskownicą na repozytorium agenta | KRYTYCZNY | `workspace`, `agent-nexus` | wymaganie „git w piaskownicy” |
| `06/§4.3` | przeglądarka agenta poza piaskownicą | WYSOKI | `agent-nexus` (`agents`) | wymaganie „przeglądarka w piaskownicy” |
| `06/§4.4` | most MCP bez limitu połączeń | WYSOKI | `agent-nexus` | wymaganie „limit połączeń mostu MCP” |
| `06/§4.5` | błąd bazy wyłącza anulowanie i strażnika | WYSOKI | `agent-nexus` | test: błąd bazy w pętli → anulowanie działa po ponowieniu; po N błędach przebieg przerwany jawnie |
| `06/§4.6` | wyjątek zostawia przebieg `running` | WYSOKI | `agent-nexus` | test: wyjątek przed blokiem → `failed` + `run.failed` |
| `06/§4.7` | `worker_id` może się powtórzyć | ŚREDNI | `agent-nexus` | test unikalności (składnik losowy) |
| `06/§4.10` | błąd przed startem procesu wykonawczego: otwarty most i katalogi | NISKI | `agent-nexus` | test: wymuszony błąd startu → brak gniazda mostu i katalogu roboczego przebiegu (`run_dir`) |
| `06/§4.11` | błędny wpis rejestru programów zatrzymuje agenta | NISKI | `agent-nexus` | test: wpis o złej strukturze pominięty, reszta działa, kontrola cykliczna zgłasza |
| `06/§4.13` | treść wyjątków do modelu i użytkownika | ŚREDNI | `agent-nexus`, każde API | test: wynik narzędzia bez SQL i ścieżek; RFC 9457 w testach kontraktowych |
| `06/§4.14` | wyścig pobierania zadań | NISKI | `agent-nexus` | test 40 równoległych pobrań: 0 podwójnych przebiegów rozmowy |
| `06/§4.17` | limit zadań twórczych blokuje wszystkich | NISKI | `agent-nexus`, `studio`, `video`, `audio` | brak limitu „zadań naraz” (`architektura-nexus.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”); test: 50 równoczesnych zadań konta A i nowe zadanie konta B — wszystkie startują ≤ 1 s |
| `06/§5.1` | moduły twórcze bez kredytów i limitu | WYSOKI | `agent-nexus`, `platnosci`, `studio` | test: brak salda → 402; 3. równoległe zadanie → 429; zadania w workerze, nie w puli API |
| `06/§5.2` | wyniki agenta poza limitem przestrzeni | ŚREDNI | `cloud`, `agent-nexus` | test: limit 1 MB, wynik 2 MB → brak pliku, komunikat |
| `06/§5.5` | domyślny właściciel otwiera dostęp | NISKI | `agent-nexus`, `memory`, `cloud` | wymaganie „owner_id obowiązkowy”; `search` bez właściciela → `TypeError` |
| `PLAN-NAPRAWY` obs. poza zakresem | `mcp_server.py` i `przegladarka.py` przyjmują konto administratora przy braku zmiennej | — | `agent-nexus` | test: start bez `NEXUS_OWNER_ID` → błąd startu |

| Punkty audytu | Krok realizujący | Opracowanie |
|---|---|---|
| `§1.6`, `§1.8`, `§3.2`, `§3.3` | krok „Procedura usunięcia konta” planu tożsamości + trasa `stop` w `agent-nexus` | `architektura-tozsamosc.md`, `architektura-agent-nexus.md` |
| `§4.5`, `§4.6`, `§4.7`, `§4.10`, `§4.11`, `§4.14` | krok „Naprawy procesu roboczego z audytu 06” | `architektura-agent-nexus.md` |
| `§4.1`, `§4.2`, `§4.3` | krok „Izolacja trybu Kod i przeglądarki” (+ kroki planu workspace „Kod — magazyn i odczyt/zapis”, „Sesje kodu” i „Wykonanie kodu użytkownika w nexus-workspace”: git, polecenia, klon i terminal przez `nexus_agent_sandbox`; kryterium kroku „Piaskownica operacji kodu w Workspace”) | `architektura-agent-nexus.md`, `architektura-workspace.md` |
| `§4.4`, `§3.5` (część agenta) | krok „Jednostki przejściowe przebiegów i zadań” | `architektura-agent-nexus.md` |
| `§4.13`, `§5.5` | krok „Rejestr narzędzi z pakietów składników” | `architektura-agent-nexus.md` |
| `§5.1`, `§4.17` | krok „Zadania w tle” (limity równoległości, 429), rezerwacja kredytów w kroku „Rozliczenie” | `architektura-agent-nexus.md` |

### 17.13 Licencje modeli generatywnych i oznaczanie treści AI (`agent-nexus`, `studio`, `video`, `audio`) (`solutions/13-r13.md`, rozdział „Licencje modeli i oznaczanie”)

| Nr | Wymaganie | Realizacja | Sprawdzenie |
|---|---|---|---|
| L1 | Jeden rejestr wag i programów generatywnych używanych w Premium | `nexus-agent/modele.yaml`: `plik` (ścieżka w `/danaco-nexus/danaco-programs/modele/*`), `sha256`, `licencja` (SPDX albo nazwa), `commercial_ok`, `zrodlo_karty` (adres lub ścieżka karty modelu), `przeglad` (data, kto); program z licencją ograniczoną (Remotion) z polem `warunek` | plik walidowany schematem w CI `nexus-agent` |
| L2 | Szablon zadania usługi Premium nie odwołuje się do wag ani programu bez `commercial_ok=true` | `sprawdz-licencje-modeli.py` w kontroli jakości `nexus-agent` (rejestr szablonów z `architektura-agent-nexus.md`, rozdział „`JobRequest` i `JobSpec` (wiele kroków programów)”); odmowa w czasie wykonania, gdy plik wag ma inną sumę niż w rejestrze | szablon z `flux-kontext`, `rembg` z `bria-rmbg`, `lektor-omnivoice` → kod ≠ 0; plik wag podmieniony → zadanie `failed` z `model_license_blocked` |
| L4 | Oznaczanie treści generowanych (AI Act art. 50 ust. 2, stosowany od 2.08.2026) | krok końcowy każdego szablonu z klasą `model`: `pochodzenie.oznacz` w `nexus-agent` — IPTC `DigitalSourceType=trainedAlgorithmicMedia` (obraz, wideo), znacznik w metadanych pliku audio; etap 2: manifest C2PA (`c2patool`) po decyzji D20 i dostarczeniu certyfikatu | wymaganie „oznaczanie pochodzenia treści generatywnych”; test każdego szablonu generatywnego (zagrożenie „treść wygenerowana przez AI bez oznaczenia”) |

## 18. Obserwowalność — standard `solutions/12-r12.md` dla składnika

Wymagania z opracowania r12 (`solutions/12-r12.md`), odfiltrowane do wierszy dotyczących składnika; porty metryk według rozdziału „Umiejscowienie w infrastrukturze ekosystemu”, punkty gotowości `/health/live` i `/health/ready` na porcie HTTP, `/metrics` na porcie wewnętrznym (rozstrzygnięcie wiążące „Kontrola stanu i metryki”).

### 18.1 Rejestr składników, procesów, typów i portów metryk (`solutions/12-r12.md`, rozdział „Rejestr składników, procesów, typów i portów metryk”)

| `n` | Id | Repozytorium | Prefiks metryk | Procesy (jednostka) → typ → port metryk produkcji | Pulpit |
|---|---|---|---|---|---|
| 17 | `agent-nexus` | `nexus-agent` | `nexus_agent_` | `danaco-nexus-agent` → API → 9371; `danaco-nexus-agent-worker` → agent + worker + zdarzenia (`agent.event_outbox`) → 9373; serwer narzędzi MCP i procesy w piaskownicy — bez portu, metryki zbiera worker | Agent Nexus |
| 22 | `studio` | `nexus-studio` | `nexus_studio_` | `danaco-nexus-studio` → API → 9421; rendery w kolejce `nexus-agent` (`kind=program`, `job_type=studio.<operacja>`) | Studio |
| 23 | `video` | `nexus-video` | `nexus_video_` | `danaco-nexus-video` → API + zdarzenia (`event_outbox` w procesie API) → 9431; rendery w kolejce `nexus-agent` | Video |
| 24 | `audio` | `nexus-audio` | `nexus_audio_` | `danaco-nexus-audio` → API + modele w procesie (piper-tts, faster-whisper) + zdarzenia → 9441; transkrypcja plików i synteza długa w kolejce `nexus-agent` | Audio |

### 18.2 Dzienniki (`solutions/12-r12.md`, rozdział „Dzienniki”)

| Pole | Typ | Obowiązkowe | Źródło | Uwagi |
|---|---|---|---|---|
| `service` | tekst | zawsze | konfiguracja | nazwa repozytorium, np. `nexus-agent`; równa `service.name` w OpenTelemetry |

### 18.3 Zestaw na typ procesu (`solutions/12-r12.md`, rozdział „Zestaw na typ procesu”)

| Typ | Metryka | Rodzaj | Etykiety | Cel |
|---|---|---|---|---|
| API (WebSocket/SSE) | `nexus_<x>_stream_connections` | gauge | `kind` (`sse`, `websocket`) | `chat`, `agent-nexus`, pulpit |
| agent | zestaw z rozdziału „Metryki Agenta Nexus — jedna lista uzgodniona z `architektura-agent-nexus.md`” | — | — | tylko `nexus-agent` |

### 18.4 Metryki Agenta Nexus (`solutions/12-r12.md`, rozdział „Metryki Agenta Nexus — jedna lista uzgodniona z `architektura-agent-nexus.md`”)

Obowiązuje jedna lista 31 rodzin metryk `nexus_agent_*` z rozdziału „Obserwowalność” (25 z grup standardu i 6 własnych składnika). Rozdział „Obserwowalność” jest jedynym miejscem listy; zmiany nazw i etykiet nanosi się tylko tam.

### 18.5 Pulpity Grafany (`solutions/12-r12.md`, rozdział „Pulpity Grafany”)

| Pulpit | Właściciel | Panele obowiązkowe |
|---|---|---|
| Agent Nexus | `nexus-agent` | przebiegi wg `mode`, `source_app`, `status`, `end_reason` (`runs_total`); zadania wg `kind`, `job_type` i `source_service` (`jobs_total`, `heavy_runs_active`); czas startu p99, odmowy z braku pojemności i pierwsze zdarzenie p95; zajętość pamięci i procesora plasterka `nexus-agent-runs.slice`; dostęp do modeli (`model_spend_ratio` wg `scope`, `model_api_errors_total` wg `status`); narzędzia (top 10 błędów wg `tool`, czasy `tool_call_duration_seconds`); piaskownica (`sandbox_starts_total`); programy serwera; most MCP; działania oczekujące; raporty do `nexus-billing` (`billing_report_failures_total`) |

### 18.6 SLO (`solutions/12-r12.md`, rozdział „SLO”)

| Usługa | Wskaźnik (SLI) | Cel | Budżet błędów (30 dni) | Źródło metryki |
|---|---|---|---|---|
| API usług Premium (`ai`, `memory`, `workspace`, `builder`, `studio`, `video`, `audio`, `agents`, API `nexus-agent`) | odsetek odpowiedzi nie-5xx | 99,5% | 3 h 36 min | `nexus_<x>_http_requests_total` |
| Agent Nexus | przyjęcie przebiegu (`POST /api/agent/v1/runs` 2xx/402/4xx bez 5xx) | 99,5% | 3 h 36 min | `nexus_agent_http_requests_total{route="/api/agent/v1/runs"}` |
| Agent Nexus | start przebiegu od przyjęcia, p99 (bez kolejki) | ≤ 1 s | — | `nexus_agent_start_seconds{kind="agent_run"}` |
| Agent Nexus | odmowy z braku pojemności serwera | 0 w miesiącu | alert operatora przy każdej | `nexus_agent_runs_total{end_reason="capacity"}` |
| Agent Nexus | pierwsze zdarzenie SSE po podjęciu, p95 | < 10 s | — | `nexus_agent_run_first_event_seconds` |
| Agent Nexus | przebiegi zakończone błędem platformy (`status="failed"` z `end_reason` w `internal`, `sandbox_unavailable`; `cancelled`, `limit` i błędy użytkownika nie są błędem platformy) — cel z `architektura-agent-nexus.md`, rozdział „Obserwowalność” | ≤ 1% dobowo | 1% przebiegów | `nexus_agent_runs_total{status,end_reason}` |
| Agent Nexus | przebiegi bez błędu API modelu (`end_reason` różny od `model_api_error`) | 99% przebiegów | 1% przebiegów w miesiącu | `1 - sum(rate(nexus_agent_runs_total{end_reason="model_api_error"}[30d])) / sum(rate(nexus_agent_runs_total[30d]))` |

### 18.7 Alerty (`solutions/12-r12.md`, rozdział „Alerty”)

| Alert | Wyrażenie / próg | Czas trwania | Ważność | Adresat |
|---|---|---|---|---|
| `ScrapeFailing` | `up == 0` dla celu z rejestru | 5 min | ostrzeżenie (krytyczny dla `nexus-identity`, `nexus-agent`, `nexus-mail`) | raport zbiorczy / `danaco-powiadom@` |
| `AgentApiKeyRejected` | `increase(nexus_agent_model_api_errors_total{status=~"401\|403"}[5m]) > 0` | 10 min | krytyczny (klucz API wymaga wymiany) | `danaco-powiadom@` |
| `AgentApiSpendLimitNear` | `nexus_agent_model_spend_ratio > 0.8` (próg z `architektura-agent-nexus.md`, rozdział „Dostęp do modeli: Claude Agent SDK, klucz API i limity wydatków”) | 15 min | ostrzeżenie | raport zbiorczy |
| `AgentApiSpendLimitReached` | `nexus_agent_model_spend_ratio >= 1` (limit globalny albo aplikacji wyczerpany) | 5 min | krytyczny | `danaco-powiadom@` |
| `AgentFirstEventSlow` | p95 `nexus_agent_run_first_event_seconds` > 30 s | 15 min | ostrzeżenie | raport zbiorczy |
| `AgentSandboxFailing` | `increase(nexus_agent_sandbox_starts_total{status="failed"}[10m]) >= 3` | 10 min | krytyczny | `danaco-powiadom@` |
| `AgentPlatformFailures` | `sum(increase(nexus_agent_runs_total{status="failed",end_reason=~"internal\|sandbox_unavailable"}[1h])) / sum(increase(nexus_agent_runs_total[1h])) > 0,05` przy ≥ 20 przebiegach w 1 h | 15 min | krytyczny | `danaco-powiadom@` |
| `AgentBillingReportFailing` | `increase(nexus_agent_billing_report_failures_total[30m]) > 10` | 30 min | krytyczny (zagrożone naliczenia) | `danaco-powiadom@` |

## 19. Rejestr decyzji

| # | Decyzja | Uzasadnienie | Uwagi |
|---|---|---|---|
| D1 | Rejestr ma 71 narzędzi; tabela obejmuje wszystkie, w tym 14 ukrytych | stan kodu `tools/*.py` na `1166b63a` | korekta danych wejściowych („70 narzędzi”) |
| D2 | Narzędzia mają właściciela kodu (składnik) i jedno miejsce wykonania (`nexus-agent`); pakiety ładowane przez punkty wejścia `nexus_agent.tools` (wersja pierwsza: `nexus.agent_tools` — zmienione, decyzja „Punkty wejścia pakietów”) | piaskownica, limity pamięci ciężkich modeli, kredyty i `run_id` zostają w jednym miejscu; usługi rozwijają własne narzędzia niezależnie | brak |
| D3 | Narzędzia danych aplikacji Free są konektorami w `nexus-agent`, nie w repozytoriach aplikacji | zasada „Free bez AI”: kod aplikacji Free nie zawiera niczego z agenta | brak |
| D4 | Narzędzia ukryte (moduły okna) wołane wyłącznie przez zadania `kind=tool` | naprawa audytu WYSOKI: kredyty i limity na konto, koniec pracy w puli wątków API | brak |
| D5 | Modele Claude wyłącznie przez Claude Agent SDK (przebiegi) i Messages API (`ToolContext.complete`) z kluczem API Anthropic w manifeście sekretów; błędy API rozpoznawane wyłącznie z pól strukturalnych SDK i typowanych wyjątków | `architektura-nexus.md` rozstrzygnięcie 27; audyt NISKI o zbyt szerokich wzorcach tekstowych | brak |
| D6 | Przebieg nigdy nie czeka w kolejce (decyzja właściciela 04.10.2026): startuje od razu po kontroli wyłącznika i limitów wydatków; wyczerpany limit albo wyłącznik → od razu `failed` `spend_limit` albo `model_paused` (zużycie 0) z alertem operatora; brak pamięci → `capacity` | jedna reguła startu dla wszystkich prac; limity wydatków chronią przed niekontrolowanym kosztem API | brak |
| D7 | Rozliczenie wywołań API przez proxy modelu (kontrola przed wywołaniem, `settle` po nim) z kluczem idempotencji wywołania; segmenty przebiegu i `<run_id>:<tool_call_id>` dla narzędzi programowych; koszt liczy `nexus-billing` z `usage` × cennik modelu × marża | naprawa audytu ŚREDNI (podwójne naliczanie po wznowieniu); jedno źródło cen | brak |
| D8 | Brak kredytów → `402 brak-kredytow` obok `402 wymagany-premium` | klient musi odróżnić brak planu od braku kredytów (dziś `wymagana_usluga_nexus` i `brak_kredytow`) | rozstrzygnięte w katalogu błędów (rozstrzygnięcie wiążące 8, `architektura-nexus.md` 10.2) |
| D9 | Brak zgody na zakres aplikacji → `403 wymagana-zgoda`; zasób cudzy → `404` | zgoda to stan użytkownika, nie ukrywanie istnienia zasobu | rozstrzygnięte w katalogu błędów (rozstrzygnięcie wiążące 8) |
| D10 | Zgodność wsteczna: zakres `nexus.assistant` przyjmowany jako `nexus.agent` do kroku „Nexus One: panel boczny”; trasy `/api/conversations` i `/api/runs` przekierowywane przez `ai` | działające klienty (PWA, Android, desktop, rozszerzenie, Nexus One) nie mogą przestać działać w dniu przełączenia | przejściowe odstępstwo od nazw zakresów |
| D11 | Nazwy zdarzeń SSE zachowane; dwie zmienione na angielskie opisowe (`dopisek.odebrany` → `message.accepted`, `zaznaczenie` → `interaction.requested`), dodane `run.accepted` i `auth.expired` | konwencja nazw zdarzeń (`architektura-nexus.md`, rozdział „Zdarzenia”); minimalna zmiana dla klientów | brak |
| D12 | Każdy przebieg i każde zadanie `program` w jednostce przejściowej `systemd-run --user --scope` | dziś tylko terminal ma własne limity; audyt WYSOKI (most MCP, proces roboczy bez limitów) | brak |
| D13 | (zmienione w drugiej rozbudowie — jedna wersja z `architektura-memory.md`, decyzją „Zapis bieżący sesji Agent SDK prowadzi `nexus-agent` lokalnie”) Zapis bieżący sesji Agent SDK zostaje w lokalnym systemie plików `nexus-agent` (katalog sesji konta montowany w piaskownicy); po każdym przebiegu nieincognito `nexus-agent` wysyła migawkę `tar.zst` przez outbox na `POST /api/memory/v1/internal/agent-sessions/{sdk_session_id}/snapshots`; przy braku lub uszkodzeniu pliku lokalnego odtwarza ostatnią migawkę (`GET …/snapshots/{snapshot_id}/content`); cofnięcie rozmowy trasą `POST /api/agent/v1/conversations/{id}/restore`. Wypożyczanie z dzierżawą i zwrot `tar.zst` (rozbudowa 1) — wycofane | proces wykonawczy Agent SDK wymaga lokalnego katalogu sesji w piaskownicy; wypożyczanie przy każdej turze dodawało opóźnienie i punkt awarii na ścieżce przebiegu; migawka asynchroniczna daje cofnięcie, odtworzenie i eksport bez blokowania przebiegu; trasy istnieją w `architektura-memory.md`, rozdział „Trasy `/api/memory/v1`” | uzgodnione z `architektura-memory.md` (decyzja „Zapis bieżący sesji Agent SDK prowadzi `nexus-agent` lokalnie”, ustalenie „migawki sesji po przebiegu”) |
| D16 | Slot Free może pokazać statyczny odnośnik do Premium (`teaser`), ale bez wywołań API agenta; „Zapytaj Nexus” w Nexus One nie ma odnośnika w Free | zlecenie: nowa karta „Zapytaj Nexus” tylko w Premium; lejek r14 potrzebuje punktów styku bez AI | brak |
| D17 | Klucze API użytkowników z `nexus-copilot` (`provider_keys`) usuwane bez migracji | Agent Nexus nie korzysta z kluczy dostawców użytkownika; jedna droga do modeli | brak; usunięcie bazy wymaga zgody właściciela (nieodwracalne) |
| D18 | Repozytorium `nexus-mail-copilot` archiwizowane na GitHubie, nie usuwane; katalog `nexus-copilot` usuwany z repozytorium `nexus-one` | archiwum zachowuje historię decyzji ADR bez utrzymania kodu | brak |
| D19 | Tożsamość w instrukcji systemowej zmienia się z „Danaco Nexus” na „Agent Nexus” | nazwa produktu ze zlecenia | brak |
| D20 | Pętle procesu roboczego niezwiązane z agentem (Stripe, poczta portalu, skrzynki, Sync, hasła chmury, publikacje stron, zgłoszenia, konta próbne) wychodzą do właściwych składników | proces roboczy `nexus-agent` wykonuje wyłącznie pracę agenta; zmiana w jednym składniku nie restartuje procesu roboczego agenta | brak |
| D21 | `kind` to zamknięta lista `agent_run`, `program`, `tool`, `vm_session`; prace usług (`builder.site.build`, `studio.<operacja>`, `media.*`, `audio.*`, `ai.cutout_mask`) są `kind=program` z `JobSpec` i etykietą `job_type`; `code.command`, `code.clone` nie istnieją (praca kodu w procesach `nexus-workspace` przez `nexus_agent_sandbox`) | jedna droga wykonania i jedna lista dozwolona na usługę; zgodność z `architektura-workspace.md`, decyzją „operacje kodu w procesach nexus-workspace przez nexus_agent_sandbox” (wersja 2), `architektura-builder.md`, rozdział „Generowanie, edycja i podgląd”, `architektura-studio.md`, decyzją „Studio nie wystawia `/analysis` ani `/thumbnails`”, `architektura-video.md`, wymaganiem „rodzaje zadań `media.*` i `audio.*` oraz wielokrokowy `JobSpec`” | brak (kontrakt 3.3: zadania z polem `kind`) |
| D22 | Wersjonowanie specyfikacji prac (`@wersja`) prowadzi usługa (np. Studio `spec_version`); agent zapisuje `job_type_version` do audytu i metryk, nie rejestruje szablonów | specyfikacja zmienia się z wydaniem usługi, a zadania w toku kończą się na zrzucie specyfikacji przekazanym w żądaniu | brak |
| D23 | Limit czasu zadania do 14 400 s wyłącznie dla wpisów listy dozwolonej z `max_timeout_s=14400` (`audio`: `python-mowa`, `whisperx`) i `kind=tool` `transcribe_audio`; pozostałe 3600 s | zachowanie dzisiejszej transkrypcji 4 h (`speech.py:88`, `architektura-video.md` D-A3) bez podnoszenia limitu dla wszystkich | brak |
| D24 | Tokeny delegowane wydaje **`nexus-identity`** (wymiana RFC 8693 na żądanie `nexus-agent`), a decyzję podejmuje `nexus-memory` w `POST /api/memory/v1/internal/grants/authorize` wołanym przez `nexus-identity`; `POST /api/memory/v1/delegations` nie istnieje. Przed przyjęciem przebiegu `nexus-agent` woła `GET /api/memory/v1/internal/grants/check` (`architektura-memory.md`, ustalenie „sprawdzenie zgód /grants/check przed przyjęciem przebiegu” — przyjęte) | jedno miejsce wymiany tokenów (`nexus-identity`) i jedno miejsce decyzji (Memory), dziennik `delegate` kompletny; `/grants/check` odrzuca przebieg bez zgody przed rezerwacją kredytów, a wymiana w trakcie pozostaje ostateczną kontrolą | uzgodnione z `architektura-memory.md` (decyzja „Memory jako jedyny wystawca zgód i punkt decyzji”, ustalenia „sprawdzenie zgód /grants/check przed przyjęciem przebiegu” i „wymiana tokenu RFC 8693 z decyzją Memory”); wymaganie do `tozsamosc` (wywołanie `/grants/authorize` przy wymianie) |
| D25 | Tryby: zamknięty w chwili budowy rejestr `ModeSpec` (tryby rdzenia + `nexus_agent.modes` z pakietów usług); `site` zamiast `strona`; głos jako pole `voice`, nie tryb | `architektura-ai.md` i `architektura-studio.md` potrzebują trybów z własną instrukcją; jedna nazwa z `architektura-agents.md` (decyzja „Tryb `strona` przemianowany na `site` po obu stronach”) | brak |
| D26 | `incognito` jest cechą rozmowy: dozwolone w `POST /conversations` i w `POST /runs` tylko przy zakładaniu rozmowy | zmiana incognito w trakcie rozmowy rozjechałaby zapis w Memory i sesję Agent SDK (`ephemeral`) | brak |
| D27 | Jedna nazwa jednostek: `nexus-agent-run-<run_id>`, `nexus-agent-task-<task_id>` w `nexus-agent-runs.slice`; `solutions/13-r13.md` dostosowuje wzorzec testu | nazwa z prefiksem repozytorium; jeden plasterek z limitem sumarycznym | wymaganie do `solutions/13-r13.md` |
| D28 | Punkty wejścia pakietów: `nexus_agent.tools`, `nexus_agent.modes`, `nexus_agent.routers` | `architektura-ai.md` używa `nexus_agent.tools`; jedna konwencja (przestrzeń nazw czytelnika); `architektura-agents.md` zmienia `nexus.agent_tools`, `nexus.agent_routers` | brak |
| D29 | Jedna tabela próśb w przebiegu `agent.interactions` i jedna trasa `POST /runs/{run_id}/interactions/{interaction_id}`; `ai.selection_requests` i `/runs/{id}/inputs` (`architektura-ai.md`) nie powstają | stan oczekującego przebiegu musi być tam, gdzie przebieg (`architektura-memory.md`, decyzja „`zaznaczenia.py` i `dopiski.py` nie przechodzą do memory, tylko do `nexus-agent`”) | wymaganie do `architektura-ai.md` |
| D30 | Jedna tabela próśb `agent.interactions` z `kind` ∈ {`selection`, `question`, `choice`, `approval`}; działania nieodwracalne to prośby `kind='approval'` (`blocking=false`, 7 dni, wykonanie po zatwierdzeniu, także po końcu przebiegu); tabela `agent.pending_actions` i trasy `/pending-actions/*` nie powstają; wpisy `audit_log` z katalogu `solutions/13-r13.md`, rozdział „Katalog działań rejestrowanych (minimum)” (`interaction.approved`, `interaction.rejected`, `mail.send_requested`, `calendar.delete_requested`) | `solutions/13-r13.md`, decyzja „Działania nieodwracalne agenta: `agent.interactions` `kind='approval'`”, przyjmuje `agent.interactions` z `kind='approval'` jako nazwę obowiązującą; `architektura-memory.md`, ustalenie „konektory z wymianą tokenu i prośbą o zgodę”, używa tej samej interakcji dla próśb o zgodę; różne cykle życia rozróżnia kolumna `blocking` i `expires_at` | uzgodnione z `solutions/13-r13.md` i `architektura-memory.md` |
| D31 | (rozstrzygnięte przy scaleniu) Przypisania sporne: `srodowisko`, `pc_*` (z przekaźnikiem i trasami `/api/agent/v1/devices*`) i `web_fetch_page` → rdzeń `agent-nexus`; `web_search` → konektor `search`; `browser_*` → kod `agents`, wykonanie `nexus-agent`; `app_from_template` → `workspace`; narzędzia pamięci → `memory` z nazwami bez zmian; 8 narzędzi ukrytych `studio` wygaszonych | tabela rozstrzygnięć w rozdziale „Rejestr narzędzi i ich składniki docelowe”; zgodność z `architektura-ai.md` wersja 3, `architektura-search.md`, decyzją „pobieranie stron w `nexus-agent`” (Search nie pobiera stron) i `solutions/04-r04.md` (przekaźnik w Agencie Nexus) | zgodne z `architektura-ai.md`, `architektura-memory.md`, `architektura-builder.md`, `architektura-studio.md` |
| D32 | (zmienione 2026-10-04) Password i Wallet poza katalogiem zgód stałych (`architektura-memory.md`, decyzja „Password i Wallet poza katalogiem zgód stałych i bez indeksowania”); Agent czyta je wyłącznie jako odwołanie jawne (`grant_kind=explicit_ref`) do obiektu wskazanego w punkcie: Password — udział `agent-shares` utworzony przez użytkownika (`nexus.password.agent_shares`), Wallet — transakcje okresu i faktura (`nexus.wallet.read`, `nexus.billing`); `password.audit.explain` działa na licznikach z `data` slotu | deklaracje punktów Password i Wallet (`architektura-password.md`, `architektura-wallet.md`) zastąpiły postać `content` przekazywaną przez klienta | typy `password:report` i `wallet:statement` wycofane |
| D33 | Postać `context_refs`: `{app, type, id, version?, account_id?, label?, content?}` + skrót `"<app>:<type>:<id>"`; pole `ref` z wersji pierwszej usunięte | postać `architektura-memory.md` z rozszerzeniami; ten sam obiekt przechodzi do `/context` bez przekształceń | wymaganie do `architektura-ai.md`, `architektura-workspace.md`, `architektura-builder.md` |
| D34 | Profil agenta specjalistycznego z `GET /api/agents/v1/internal/profiles?refs=` (`architektura-agents.md` 4.1a); wejście `agent_definition_id` + `agent_version_id?`; `automation_run_id`, `browser_task_id` tylko od `nexus-agents`; `POST /api/agent/v1/internal/runs` dla automatyzacji bez tokenu użytkownika | uzgodnienie z `architektura-agents.md` (U1–U3) | brak |
| D35 | Treść 402 w postaci problemu z katalogu `architektura-nexus.md`, załącznik „Katalog typów błędów (RFC 9457)” (`wymagany-premium` z `reason`, `upgrade_url`; `brak-kredytow`); kody swoiste Agenta tylko w `errors[].code`, `conflict` albo `reason`, bez pola `error` | jedna postać w całym ekosystemie (banery `PremiumRequiredBanner`) | rozstrzygnięcie wiążące 8 |
| D36 | Model testowy E2E: atrapa Agent SDK (transport SDK z nagranymi komunikatami, prawdziwy serwer MCP, klient HTTP `anthropic` z nagraniami) jako kontrola jakości przedsionka; osobny klucz API przedsionka z dziennym limitem wydatków tylko do testu dymnego | testy bez kosztu i bez zależności od API Anthropic; zgodność z rzeczywistym SDK sprawdza test dymny | brak |
| D37 | (zmienione 2026-10-04 według rozstrzygnięć wiążących „Nazwy zdarzeń”, „Usunięcie konta” i „Eksport danych”) Zdarzenia odbierane w nazwach słownika fundamentu (`billing.entitlements.changed`, `billing.credits.low`, `billing.credits.exhausted`, `billing.credits.topped_up`, `memory.grant.*`, `memory.agent_session.*`, `memory.tenant.purged`, `identity.session.revoked`, `identity.account.deleted`, `identity.account.export_requested`); `nexus-agent` usuwa dane jako konsument `identity.account.deleted` i potwierdza trasą `receipts`; synchronicznie przed tym `nexus-identity` woła tylko `stop-runs`; zdarzenia zadań wyłącznie `agent.task.*` | jedna procedura usunięcia konta dla wszystkich składników (`architektura-nexus.md`, rozdział „Cykl życia konta”); potwierdzenie daje trasa `receipts`, nie odpowiedź HTTP na doręczenie | zastępuje wersję z drugiej rozbudowy (trasa `purge` jako jedyny wyzwalacz) |
| D38 | (zmienione 2026-10-04) Kontrakt prywatności: trasa `stop-runs` tylko dla tokenu `nexus-identity-service`; usuwanie danych jako konsument `identity.account.deleted` z potwierdzeniem `receipts/agent`; rejestracja odbiorcy w tabeli `deletion_consumers` modułu `deletion/` `nexus-identity` zamiast wpisu w `nexus-home/privacy/uczestnicy.yaml`; część eksportu przez `PUT /api/identity/v1/internal/exports/{id}/parts/agent` po `identity.account.export_requested`; trasa `/api/agent/v1/internal/users/{id}/erase` i zdarzenia `agent.account.runs_stopped`, `agent.account.purge_failed`, `agent.export_part.completed` wycofane | jedna procedura usuwania konta z jednym koordynatorem `nexus-identity`; moduł `privacy` w `nexus-home` nie istnieje | zgodne z rozstrzygnięciami wiążącymi „Usunięcie konta” i „Eksport danych” |
| D39 | Standard `solutions/12-r12.md` z nazwami z rozstrzygnięcia wiążącego „Kontrola stanu i metryki”: `/health/live`, `/health/ready` na porcie HTTP, `/metrics` na porcie wewnętrznym, nazwy metryk `nexus_agent_<miara>_<jednostka>`, `request_id` i `traceparent` w `agent.runs`, `agent.tasks` i kopercie zdarzeń | jeden standard obserwowalności | brak |
| D40 | `clients/js` w repozytorium `nexus-agent`: `@nexus/sse-client` (`architektura-ai.md`, decyzja „`sse.ts` jako pakiet `@nexus/sse-client`”) i `@nexus/agent-conversation` (komponenty rozmowy dla `architektura-ai.md`, `architektura-workspace.md`, `architektura-agents.md`); `pochodzenie.py` → `sandbox/provenance.py` jako krok wyjścia wykonawcy | jedna implementacja klienta strumieni i komponentów rozmowy; znakowanie treści AI musi działać dla każdego wyniku programu generatywnego (`architektura-studio.md`, decyzja „`pochodzenie.py` pozostaje w `nexus-agent` (krok wyjścia piaskownicy)”, `architektura-video.md`) | brak |
| D41 | Liczność rejestru docelowego: 83 narzędzia (74 stale widoczne, 1 warunkowe, 8 tylko `kind=tool`) zamiast 88 (74/14); kryterium kroku „Rejestr narzędzi z pakietów składników” w trzech etapach (71 → 77 → 83) | wygaszenie 8 narzędzi `studio` (`architektura-studio.md`, decyzja „wygaszenie narzędzi ukrytych Studio”) i 3 nowe narzędzia `ai` (`architektura-ai.md`, krok „Pakiet `nexus_ai_agent_tools`”); etap 77 = 63 + 14 odpowiada liczbie `architektura-builder.md` | korekta liczby z `architektura-builder.md` wydania 3 (88) |
| D42 | `ToolContext.complete` w silniku (`engine/completion.py` na Messages API, zamiast `model_krotki.py`) jako jedyna droga wywołania modelu z narzędzia | `architektura-ai.md`, wymaganie „wywołanie modelu z narzędzia (ToolContext.complete)”; jeden klucz API, jedne limity wydatków, jedno rozliczenie (`agent.model_usage`), treść tylko w żądaniu HTTPS (`solutions/13-r13.md`, zagrożenie „treść dokumentów w wierszu poleceń widoczna w `/proc`”) | brak |
| D43 | `JobSpec.steps[]` do 20 kroków (było 8) | `architektura-video.md`, wymaganie „liczba kroków `steps[]` zadania wielokrokowego”; kroki dzielą jedną jednostkę przejściową i jeden limit czasu, więc większa liczba kroków nie zwiększa zużycia zasobów | brak |
| D44 | Typ `ai:page` z treścią przekazaną; obiekt z polem `ref` (`nexus:<app>:<type>:<id>`) przyjmowany na wejściu i normalizowany | `architektura-ai.md`, wymaganie „typ `ai:page` z treścią przekazaną” i krok „`POST /api/ai/v1/messages` i załączniki” używają `ref`; `architektura-memory.md` przekazuje `memory_refs` w tej postaci; normalizacja zamiast zmiany w dwóch opracowaniach | rozszerzenie decyzji „Postać `context_refs`” |
| D45 | Obserwowalność: 31 rodzin metryk `nexus_agent_*` z `solutions/12-r12.md`, rozdział „Metryki Agenta Nexus — jedna lista uzgodniona z `architektura-agent-nexus.md`”, z poprawkami etykiet; dwie metryki własne przemianowane (`memory_snapshot_failures_total`, `interactions_open`) wskutek decyzji „Zapis bieżący sesji Agent SDK lokalnie z migawkami w Memory” i „Jedna tabela próśb `agent.interactions`”; nakład kroku „Obserwowalność” 3 → 6 | jedna lista w `architektura-agent-nexus.md` i `solutions/12-r12.md`; liczby 25 i 18 z wcześniejszych wersji nieaktualne | zgłoszenie do `solutions/12-r12.md` (wiersze 26, 30, 31 tabeli z rozdziału „Metryki Agenta Nexus — jedna lista uzgodniona z `architektura-agent-nexus.md`”) |
| D46 | Rejestr licencji `modele.yaml` i kontrola `sprawdz-licencje-modeli.py` w repozytorium `nexus-agent` (krok „Rejestr narzędzi z pakietów składników”), kontrola sumy wag w czasie wykonania, wymaganie „oznaczanie pochodzenia treści generatywnych” w `tests/piaskownica/` (kryterium kroku „Jednostki przejściowe przebiegów i zadań”: 23/23) | `solutions/13-r13.md`, rozdział „Licencje modeli i oznaczanie”, krok „Licencje modeli generatywnych”; wykonanie generatywne odbywa się wyłącznie w kolejce `nexus-agent` | brak |
| D47 | Wersję `nexus-agent` i pakietów narzędzi przypina `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`) (wpis `agent-nexus` w sekcji „Wydanie”); `consumes` wymienia pakiety narzędzi 8 składników w wersjach z ich wpisów | jeden zamek wersji ekosystemu (`architektura-platforma.md`, część „Potok repozytoriów i wydań, budowa główna”); rejestr narzędzi i listy dozwolone muszą pochodzić z tych samych wersji | brak |
| D48 | Odpowiedzi na wymagania: `architektura-ai.md`, wymagania „wywołanie modelu z narzędzia (ToolContext.complete)”, „typ `ai:page` z treścią przekazaną”, „lista dozwolona ai: sam3, florence2, moondream”, „klient SSE jako osobny pakiet” i „komponenty rozmowy jako pakiet” przyjęte, wymaganie dotyczące części eksportu z rozmowami odrzucone (część eksportu z rozmowami buduje `agent-nexus`, `solutions/13-r13.md`, rozdział „Co usuwa każdy odbiorca”); `architektura-audio.md`, wymaganie „liczba kroków `steps[]` zadania wielokrokowego” przyjęte (20 kroków) | tabela „Odpowiedzi na wymagania” we „Wkładzie do planu głównego” | wymaganie do `architektura-ai.md` (usunąć odrzucone wymaganie i część rozmów z eksportu `ai`) |

