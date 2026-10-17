# Plan wykonawczy — Nexus AI (`ai`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `solutions/10-r10.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy okien O1–O3, kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `plan-wykonawczy-ai.md` (para: `architektura-ai.md`) |
| Składnik | `ai` — Nexus AI, usługa Nexus Premium |
| Repozytorium | `nexus-ai/kod` (repozytorium wewnętrzne aplikacji `nexus-ai`; w `DanacoGroup/danaco-nexus-2.0` jako `nexus-ai/` przez git subtree) |
| Pozycja w tabeli składników | `n = 18` (`architektura-nexus.md` rozdz. 0.3); wartości — `architektura-ai.md` rozdz. 0 |
| Warstwa | usługi Nexus Premium (warstwa 3): Agent Nexus, AI, Memory, Workspace, Builder, Studio, Video, Audio, Agents |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne i oznaczenia

Plan stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `architektura-nexus.md` (rozdz. 0.4 i zał. A); wartości składnika podaje `architektura-ai.md` rozdz. 0. Kroki mają identyfikatory `ai.01` …; zależności od innych planów zapisano identyfikatorami ich kroków, kroki rozwiązań przekrojowych — `r04.R01`, `r12.01`, `r13.01` … (`architektura-nexus.md` rozdz. 0.5).

## 1. Podsumowanie, etapy i kamienie milowe

| Pole | Wartość |
|---|---|
| Nakład składnika | **63 osobodni** (kroki `ai.01`–`ai.18`; `ai.17` bez zakresu po przeniesieniu przekaźnika do `nexus-agent`) |
| Nakład tematu r09 | 89,5 osd liczone w temacie r09 planu głównego (`solutions/09-r09.md` rozdz. 14: `home` 61, `platforma` 7, `one` 5, `ai` 6, `migracja` 1, aplikacje 9,5) — rozdz. 3 |
| Nakład r13 przypisany do składnika | 1,5 osobodnia netto (r13.13 0,5, r13.19 0,5, r13.22 0,5) |
| Ścieżka krytyczna składnika | `ai.01` → `ai.03` → `ai.04` → `ai.05` → `ai.06` → `ai.14` → `ai.15` (29 osobodni) |
| Wejście | `agent-nexus.06` (API v1), `agent-nexus.28` (`@nexus/sse-client`, `@nexus/agent-conversation`), `agent-nexus.12` (ładowanie pakietu), `audio.04` (API mowy), `memory.04`/`.05` (projekty, kontekst), kamienie fundamentu 1–4 |

### 1.1 Etapy

| Etap | Kroki | Nakład (od) | Wynik etapu (kryterium) |
|---|---|---|---|
| E1. Repozytorium i dane | `ai.01`, `ai.02` | 5 | szkielet `nexus-ai` 2.0 z kontrolą jakości i OIDC; schemat `ai` (7 tabel) z rolami bez `UPDATE`/`DELETE` na dziennikach |
| E2. Czat na Agencie Nexus | `ai.03`, `ai.04`, `ai.05` | 18 | moduł `@nexus/ai` z BFF i pośrednikiem do `nexus-agent` i `nexus-audio`; `POST /api/ai/v1/messages` z załącznikami i `context_refs`; strumień przez `@nexus/sse-client`, prośby i dopiski |
| E3. Głos | `ai.06` | 4 | tryb głosowy i dyktowanie na `nexus-audio`; ustawienia głosu w Nexus Home |
| E4. Narzędzia i zadania | `ai.07`, `ai.08`, `ai.09`, `ai.10`, `ai.11` | 22 | pakiet `nexus_ai_agent_tools` (14 narzędzi, tryby); zadania OCR, tłumaczenia, analizy; tryb badawczy; wycinanie `sam3`; opis obrazu `florence2`/`moondream` |
| E5. Prywatność, obserwowalność, Free bez AI | `ai.12`, `ai.13`, `ai.14` | 8 | konsument `identity.account.deleted` z potwierdzeniem `receipts/ai`, część eksportu; metryki i alerty; test przekrojowy „0 żądań do warstwy 3 dla konta Free” |
| E6. Wydanie, migracja, zgodność | `ai.15`, `ai.16`, `ai.18` | 6 | artefakty w kanale `wewnetrzna`, wpis `ai` w `components.lock.json`; dane do r10 (raporty, załączniki, `glos`); przekierowania starych tras i wygaszenie |

### 1.2 Kamienie milowe składnika

| Kamień | Warunek | Co odblokowuje |
|---|---|---|
| AI1. Czat na przedsionku składnika | `ai.05` | test E2E czatu na atrapie odpowiedzi Agent SDK |
| AI2. Nexus AI na produkcji wewnętrznej | `ai.15` | wpis w `components.lock.json`; moduł `/ai` w przedsionku ekosystemu |
| AI3. Przełączenie z monolitu | `ai.16`, `ai.18`, `agent-nexus.22` | wygaszenie tras `/api/conversations`, `/api/runs`, `/api/voice/*` w Nexus AI |

## 2. Kroki wykonawcze

| Krok | Opis | Zależności | Kryterium ukończenia (maszynowe) | Nakład (osobodni) |
|---|---|---|---|---|
| `ai.01` | Szkielet repozytorium `nexus-ai` 2.0: pakiety `nexus_ai` i `nexus_ai_agent_tools`, uwierzytelnienie tokenem OIDC (JWKS), zakres `nexus.ai`, tokeny usług dla `/api/ai/v1/internal` (zakres `nexus.ai.internal`, lista `x-nexus-clients`: `nexus-identity-service`), odpowiedź 402, `request_id`, błędy `problem+json`, `/health/live` i `/health/ready` na porcie HTTP bez prefiksu `/api/ai/v1`, `/metrics` na porcie wewnętrznym (rozstrzygnięcie wiążące 10); kontrola jakości (ruff, mypy, pytest, tsc, eslint, vitest, gitleaks, osv-scanner, Trivy) | `tozsamosc` (JWKS, zakresy, klient `nexus-identity-service`), `platnosci` (oświadczenia planu), r11 (szablon kontroli jakości) | `pytest tests/test_auth.py` zielony: token Free → 402 `wymagany-premium`, brak zakresu → 403 `brak-uprawnien`, cudzy zasób → 404, token usługi na `/api/ai/v1` → 403, token użytkownika na `/api/ai/v1/internal` → 403, klient spoza `x-nexus-clients` → 403 `brak-uprawnien` (`client_not_allowed`); `curl -fsS :9380/health/live` → 200, `curl -fsS :9381/metrics` → 200 i `curl -s -o /dev/null -w '%{http_code}' :9380/health/live` → 404; kontrola jakości przechodzi w CI | 3 |
| `ai.02` | Schemat `ai` w PostgreSQL: 7 tabel z rozdz. 4, migracje Alembic, indeksy, role `nexus_ai_app` (bez `UPDATE`/`DELETE` na `audit_log`) i `nexus_ai_maintenance` | `ai.01`, `platforma` (instancja PostgreSQL ze schematami) | `alembic upgrade head` i `alembic downgrade base` na pustej bazie bez błędów; `alembic check` bez różnic; test: `UPDATE ai.audit_log` rolą aplikacji → błąd uprawnień | 2 |
| `ai.03` | Wydzielenie interfejsu czatu do pakietu `@nexus/ai` (`architektura-ai.md` rozdz. 6.1): przeniesienie plików, przejście na `@nexus/design-*` i na komponenty rozmowy z `@nexus/agent-conversation` (widok rozmowy, tury, pole wpisywania, karty zaznaczania), manifest modułu `plan: "premium"`; BFF `nexus_ai/bff/`: logowanie klienta poufnego `nexus-ai-web`, sesja w Valkey, ciasteczko `__Host-nexus_ai_session`, `X-Nexus-Request` i kontrola `Origin`, trasy powłoki (`shell/context`, `shell/preferences`, `shell/suggest`, `shell/avatar`, `auth/*`), pośrednik `/api/ai/v1/agent/*` (lista dozwolonych ścieżek, SSE bez buforowania) i `/api/ai/v1/voice/*` z wymianą tokenu RFC 8693, `GET /api/ai/v1/settings` | `home.15` (kontekst powłoki), `home.07` (rejestr modułów, ładowanie leniwe), `design.10`, `tozsamosc.20` (wymiana tokenu, klienci `nexus-ai-web`, `nexus-ai-service`), `agent-nexus.28` (`@nexus/agent-conversation`, `@nexus/sse-client` w wersji `1.x`) | `vitest run` w `frontend/` — przeniesione testy (`ReportView.test`, `citations.test`, `__tests__` modułu) zielone; `tsc --noEmit` bez błędów; `rg -l "components/Turns\|shell/sse" frontend/src` = 0 (kod z pakietów, bez kopii); budowa daje osobny plik `ai-*.js` niewłączony do paczki powłoki (test rozmiaru paczki); żadne żądanie przeglądarki nie zawiera nagłówka `Authorization` ani nie trafia na host `agent.` i `audio.`; ścieżka spoza listy pośrednika → 404; strumień SSE przez pośrednika przekazuje zdarzenia w ≤ 50 ms od ich wysłania przez atrapę agenta; `shell/context` zgodny ze schematem `shell-context.schema.json` | 9 |
| `ai.04` | `POST /api/ai/v1/messages` i załączniki: tworzenie rozmowy z `incognito`, składanie `input.file_refs` i `context_refs` w postaci `architektura-agent-nexus.md` D33 (`ai:page` albo do W-02 `one:page`, `memory:item`, `memory:project`, `cloud:file`), wywołanie `POST /api/agent/v1/runs` z `Idempotency-Key`, dopisek przez `/runs/{id}/messages`, zapis załączników do Cloud, metadane i miniatura przez `nexus-imaging` | `ai.02`, `agent-nexus.06` (conversations, runs, messages, schemat `context_refs` 7.2.2), `cloud` (zapis z licznikiem), `studio.02` (wheel `nexus-imaging`) | test kontraktowy z atrapą agenta: żądanie `runs` przechodzi walidację schematem z OpenAPI `nexus-agent`; każdy element `context_refs[]` ma niepuste `app`, `type`, `id` i **nie ma** pola `ref` (`jq -e '.context_refs \| all(has("app") and has("type") and has("id") and (has("ref") \| not))'`); dwa dokumenty Memory → dwa elementy `{app:"memory", type:"item"}`; `content` wyłącznie w elemencie strony; brak pola `incognito` w `runs`; 51 odwołań → 422 przed wywołaniem agenta; nagłówek `X-Nexus-Test-Scenario` przekazany do agenta wyłącznie przy konfiguracji przedsionka i tokenie z `nexus_test_account=true` (w konfiguracji produkcyjnej atrapa agenta go nie otrzymuje); test: plik 5 MB → `file_ref` w `Nexus/AI/Załączniki/`; brak miejsca w Cloud → 413 z komunikatem dla użytkownika; JPEG → `GET …/thumbnail` 200 `image/webp` | 5 |
| `ai.05` | Strumień i sterowanie przebiegiem w kliencie: `@nexus/sse-client` na `/api/agent/v1/runs/{id}/events` z `Last-Event-ID` i `auth.expired`, anulowanie, dopiski (`message.accepted`), obsługa `402`, `403 wymagana-zgoda`, `429 zbyt-wiele-zadan`, pasek zadań w toku | `ai.03`, `agent-nexus.06` (SSE, cancel), `agent-nexus.28` (`@nexus/sse-client`), `agent-nexus.23` (atrapa odpowiedzi Agent SDK na przedsionku) | E2E `czat.spec.ts` (rozdz. „E2E czatu i głosu”) zielone na przedsionku na atrapie odpowiedzi Agent SDK | 4 |
| `ai.06` | Tryb głosowy i dyktowanie: `VoiceMode.tsx`, `useDyktowanie.ts` na pośredniku `/api/ai/v1/voice/transcriptions` i `/voice/speech` (do `nexus-audio`) z `X-Run-Id`; ustawienia rozmowy głosowej z Nexus Home (`app_settings[ai]`: `voice`, `speech_speed`, `recognition_language`, `default_mode`): odczyt `GET /api/ai/v1/settings` (BFF → trasa wewnętrzna Home), edycja w ustawieniach Nexus Home (formularz ze schematu), schemat `contracts/app-settings/ai.json` rejestrowany przy wdrożeniu; klucz `localStorage` `nexus-voice` usuwany przy pierwszym wejściu (wartość serwerowa migruje `ai.16`) | `ai.05`, `audio.04` i `audio.13` (API głosu, przełączenie), `home.16` (ustawienia aplikacji i rejestracja schematu) | E2E `glos.spec.ts` zielone; test: zmiana głosu w ustawieniach Nexus Home → `PATCH /api/home/v1/apps/ai/settings` 200 i następne `POST /api/ai/v1/voice/speech` przekazuje do `nexus-audio` nowy `voice`; test: w ruchu modułu brak żądań do `/api/voice/*`, `/api/ai/v1/preferences*` i `/api/memory/v1/preferences*` | 4 |
| `ai.07` | Pakiet `nexus_ai_agent_tools`: 11 narzędzi przypisanych do `ai` w `architektura-agent-nexus.md` rozdz. 6 + 3 nowe (`describe_image`, `translate_text`, `quick_action`) — razem 14; tryby `research`, `documents`, `translate` (`modes/*.md`); punkty wejścia `nexus_agent.tools` i `nexus_agent.modes` w `pyproject.toml`; tłumaczenie dokumentu przez `ToolContext.complete` zamiast `claude -p` (W-01); bez `pc_*` i `web_fetch_page` (rdzeń i konektor `agent-nexus`, `architektura-agent-nexus.md` D31) | `agent-nexus.12` (ładowanie pakietów), `agent-nexus.24` (rejestr trybów), W-01 (wywołanie modelu z narzędzia), `studio.02` | `pytest packages/agent-tools/` zielone (przeniesione testy OCR, tłumaczenia, `scholar`); `python -c "from importlib.metadata import entry_points; assert entry_points(group='nexus_agent.tools', name='ai')"` i to samo dla `nexus_agent.modes`; `rg -n 'nexus\.agent_tools\|\bpc_(info\|find_files\|read_file\|powershell\|screenshot)\b\|web_fetch_page' packages/agent-tools/` = 0; test kontraktu: `nexus-agent` ładuje pakiet, `GET /api/agent/v1/tools` zawiera 7 narzędzi widocznych pakietu `ai` (6 z `architektura-agent-nexus.md` + `describe_image`), `kind=tool` przyjmuje 7 ukrytych (5 z `architektura-agent-nexus.md` + `translate_text`, `quick_action`), `GET /api/agent/v1/modes?source_app=ai` zawiera `research`, `documents`, `translate` | 6 |
| `ai.08` | Zadania w tle `/api/ai/v1/jobs` (OCR, tłumaczenie dokumentu, analiza plików) przez `POST /api/agent/v1/tasks`, odbiór `agent.task.*` do `ai.jobs`, wyniki w `Nexus/AI/Wyniki/`; interfejs Tłumacza i tłumaczenie tekstu | `ai.07`, `agent-nexus.09` (zadania `tasks`), `agent-nexus.08` (zdarzenia), r04 (szyna) | E2E `tlumacz.spec.ts`: DOCX 3 strony → zadanie `completed`, plik wynikowy w Cloud, liczba akapitów równa źródłowej; OCR skanu PDF → wynikowy PDF ma warstwę tekstową (`pdftotext` niepusty); trzecie równoległe zadanie przy limicie 2 → komunikat z `429`; regresja audytu 06 nr 54: tekst do tłumaczenia przekazywany plikiem w katalogu zadania, nie argumentem wiersza poleceń (`ps` nie pokazuje treści) | 5 |
| `ai.09` | Tryb badawczy: `/api/ai/v1/research`, polecenia badań, projekt „Badania” w Memory (`/projects`), rozmowa z dokumentami (tryb `documents`, `context_refs` `{app:"memory", type:"item"}`), `web_search` i `web_fetch_page` jako narzędzia konektora `search` w `nexus-agent` (bez kodu w `nexus-ai`), podgląd źródła `POST /api/ai/v1/research/page-preview` przez zadanie `kind=tool` `web_fetch_page` | `ai.05`, `ai.07`, `memory` (`/projects`, `/items`, `/context`), `agent-nexus.13` (konektor `search` z `web_search` i `web_fetch_page`), `search` (`/web`), W-09 (wywołanie `web_fetch_page` zadaniem `kind=tool` z `source_service=ai`) | E2E `badania.spec.ts` na atrapie odpowiedzi Agent SDK (scenariusz `tool:scholar_search`, `architektura-agent-nexus.md` rozdz. 16) i z atrapą `nexus-search`: przebieg ma `mode=research`, w strumieniu `tool.started` i `tool.finished` narzędzia `scholar_search` z pakietu `ai`, `ai.research_reports.status = completed`, projekt „Badania” istnieje w Memory i jest w `context_refs` przebiegu; rozmowa z dokumentami: przebieg `mode=documents` z dwoma elementami `{app:"memory", type:"item"}`; podgląd strony atrapy → `200` z niepustym `text`, adres `http://127.0.0.1/` → błąd odmowy z konektora; przeniesione testy `scholar` (scalanie po DOI) zielone; `rg -n 'fetch_page\|check_url' backend/ packages/agent-tools/` w `nexus-ai` = 0 | 5 |
| `ai.10` | Wycinanie: `kind: cutout_mask` (zadanie `kind=program` `sam3`, wpis listy dozwolonej usługi `ai`), obsługa `interaction.requested` z `kind=selection` i odpowiedź przez `POST /api/agent/v1/runs/{id}/interactions/{id}`, interfejs `cutout/` | `ai.08`, `agent-nexus.26` (interakcje), `agent-nexus.09` (`kind=program`, lista dozwolona) | E2E `wycinanie.spec.ts`: zdjęcie wzorcowe + punkt → `podglad.png` i `maska.png` w `Nexus/AI/Wyniki/`; prośba agenta (atrapa odpowiedzi Agent SDK, scenariusz `interaction`) → kliknięcie → `tool.finished` narzędzia `ask_user_selection` zawiera wysłane współrzędne; `rg -l 'zaznaczenia' backend/` w `nexus-ai` = 0 | 3 |
| `ai.11` | Opis obrazu (właściciel `ai`, `architektura-studio.md` rozdz. 2): narzędzie i zadanie `describe_image` — `florence2` (opis szczegółowy, obiekty z ramkami) i `moondream` (pytanie o obraz) jako `kind=program` w piaskownicy; zapis wyniku w `ai.attachments.analysis`; akcja „Opisz obraz” w karcie pliku | `ai.04`, `ai.07`, `agent-nexus.09` (lista dozwolona `ai` → `florence2`, `moondream`, W-03) | test integracyjny na przedsionku: JPEG wzorcowy → zadanie `completed`, `analysis_status = described`, `analysis.objects` niepuste; przebieg na atrapie odpowiedzi Agent SDK ze scenariuszem `tool:describe_image` wywołuje narzędzie pakietu (zdarzenie `tool.started` z tą nazwą, `tool.finished` bez błędu); konto bez Premium → 402 | 3 |
| `ai.12` | Kontrakt prywatności i retencja (rozstrzygnięcia wiążące 4 i 5, `architektura-nexus.md` 9.4): konsument `identity.account.deleted` (grupa `ai.events`) usuwa dane konta i potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/ai` z `{"deletion_id","result":"deleted"}`; konsument `identity.account.export_requested` zapisuje część `ai/` (manifest załączników, badania, zadania; rozmowy w części `agent/` z `agent-nexus.27`) trasą `PUT /api/identity/v1/internal/exports/{id}/parts/ai` (ZIP, `Repr-Digest`, termin 72 h); wpis `account.purged` w `ai.audit_log`, metryka `nexus_ai_account_purges_total`; `ai.audit_log` z łańcuchem skrótów i przekazywaniem; odbiór `billing.entitlements.changed`, `agent.conversation.deleted`; zadanie retencji | `ai.02`, r13 (`r13.10`–`r13.13`: biblioteka `nexus_security.audit`, procedura usunięcia), `tozsamosc` (wiersz `ai` w `deletion_consumers`, trasy `receipts` i `parts`, klient `nexus-ai-service`), `agent-nexus.27` (część `agent/` z rozmowami) | testy kontraktowe `prywatnosc`: zdarzenie `identity.account.deleted` na szynie → potwierdzenie `receipts/ai` z `result=deleted`, potem 0 wierszy konta w tabelach schematu `ai` i brak katalogu miniatur konta; to samo zdarzenie drugi raz (ten sam `deletion_id`) → jedno potwierdzenie, dane bez zmian; konto nieznane → potwierdzenie `deleted`; zdarzenie `identity.account.export_requested` z `ai` w `required_parts` dla konta z 2 załącznikami i 1 badaniem → zapisana część z `ai/attachments/manifest.json` (2 wpisy) i `ai/research/<id>.json`, nagłówek `Repr-Digest` zgodny z treścią, brak katalogu `ai/conversations/`; `doctor audit` przelicza łańcuch bez przerw; koniec Premium → zadania `cancelled`; `rg -n 'uczestnicy\.yaml\|deletion_requested\|account-deletions\|home\.export\.requested' backend/` w `nexus-ai` = 0 | 4 |
| `ai.13` | Obserwowalność: metryki z rozdz. 8, dzienniki JSON, ślady OpenTelemetry przez wywołania usług, reguły alertów SLO | `ai.04`, r12 (standard `solutions/12-r12.md`) | `curl -fsS 127.0.0.1:9381/metrics` zawiera 11 metryk `nexus_ai_*` z tabeli „Obserwowalność” w `architektura-ai.md`; `promtool check rules` dla reguł SLO bez błędów; akcja `kontrola-obserwowalnosci` (`solutions/12-r12.md` `r12.10`) zielona | 2 |
| `ai.14` | Klient Free bez AI: test przekrojowy przez powłokę Nexus Home i serwer | `ai.03`, `home` (powłoka z kontem Free), r09 (`r09.04`) | E2E `free-bez-ai.spec.ts` zielone (rozdz. 9) | 2 |
| `ai.15` | Potok wydań: artefakt (koło `nexus_ai`, koło `nexus_ai_agent_tools`, paczka `@nexus/ai` z manifestem, plik `allowlist/ai.yaml` dla `agent.service_program_allowlist`, jednostka `danaco-nexus-ai.service`), przedsionek składnika, produkcja wewnętrzna, cofnięcie | r11, `platforma` (rejestr artefaktów, przedsionek) | `nexus-wydania przedsionek ai <wersja>` → `GET /health/ready` (bez prefiksu `/api/ai/v1`) 200 na przedsionku składnika (port 9385); E2E `czat`, `glos`, `free-bez-ai`, `prywatnosc` zielone na przedsionku; `cofnij` przywraca poprzednią wersję (test: wersja w `/api/ai/v1/config` równa poprzedniej) | 2 |
| `ai.16` | Przekazanie danych do migracji r10: `research_reports` → `ai.research_reports` (z `conversation_id` po odwzorowaniu `architektura-agent-nexus.md`), załączniki rozmów (`files` z `conversation_id`) → Cloud + `ai.attachments`; pole `glos` (`ustawienia_konta.dane.glos`) → `app_settings[ai].voice` w Nexus Home z odwzorowaniem `legacy_ids` z `architektura-audio.md` (`GET /api/audio/v1/voices`) | `ai.02`, r10 (okna przełączenia), `cloud` (import), `agent-nexus.22` (odwzorowanie rozmów), `home.16` | skrypt migracji na kopii danych przedsionka: liczba wierszy źródłowych = docelowych, sumy `sha256` załączników zgodne; 100% kont z ustawionym `glos` ma `voice` w `GET /api/home/v1/internal/accounts/{sub}/apps/ai/settings` | 2 |
| `ai.17` | Usunięty w wersji 3: przekaźnik komputera użytkownika (`pc_*`, WebSocket, Valkey) przechodzi do `nexus-agent` (`architektura-agent-nexus.md` rozdz. 6, D31, krok `agent-nexus.12`); przeniesione testy `test_pulpit*` należą do `nexus-agent/tests/` | — | — | 0 |
| `ai.18` | Zgodność wsteczna i wygaszenie starych tras: `api/compat.py` (307 na `/api/agent/v1/*` i `/api/audio/v1/*`, 410 z `successor` dla tras modułów), usunięcie z `nexus-ai` kodu przeniesionego do innych składników po przełączeniu | `ai.15`, `agent-nexus.22`, `audio.13`, `studio.19` | test: `GET /api/runs/{id}` → 307 na `/api/agent/v1/runs/{id}`; `POST /api/zaznaczenia/x` → 410 z `successor`; `rg -l 'tworczy.zadania\|voice_google\|knowledge\.py\|pulpit' backend/` w `nexus-ai` = 0 | 2 |
| **Razem** | | | | **63** |

### 2.1 E2E czatu i głosu (kontrola jakości przedsionka)

Silnik: **atrapa odpowiedzi Claude Agent SDK** `nexus_agent_fake_sdk` na instancji przedsionka `nexus-agent` (`architektura-agent-nexus.md` rozdz. 16, D36, krok `agent-nexus.23`) — deterministyczny strumień zdarzeń przebiegu z prawdziwym serwerem MCP, bez wywołań modelu i bez zużycia klucza API. Scenariusz wybiera nagłówek `X-Nexus-Test-Scenario` w żądaniu `POST /api/ai/v1/messages`, który `nexus-ai` przekazuje bez zmian do `POST /api/agent/v1/runs` wyłącznie na przedsionku i tylko dla tokenu z `nexus_test_account=true` (na produkcji `nexus-ai` nagłówka nie przekazuje — test w `ai.04`). Czas uśpienia scenariuszy `sleep` i `dopisek` ustawia konfiguracja instancji przedsionka (20 s). Testy sprawdzają zdarzenia i stan, nie treść modelu; przebiegi na prawdziwym Agent SDK z kluczem API przedsionka (poziom 2 `architektura-agent-nexus.md`) nie są używane w tej kontroli jakości.

| Test | Scenariusz atrapy | Przebieg testu | Warunek zaliczenia |
|---|---|---|---|
| `czat.spec.ts` / wysyłka | `text` | konto Premium testowe, nowa rozmowa, wiadomość z załącznikiem PDF | `POST /api/ai/v1/messages` 202; żądanie `runs` ma `input.file_refs` z identyfikatorem Cloud załącznika; w strumieniu `run.started`, ≥ 1 `text.delta`, `run.completed` w ≤ 30 s; tekst odpowiedzi atrapy widoczny w widoku |
| `czat.spec.ts` / wznowienie | `sleep` | zerwanie połączenia SSE po 3. zdarzeniu (`page.route` przerywa odpowiedź) | ponowne połączenie z `Last-Event-ID` na trasie pośrednika; brak duplikatów i braków identyfikatorów zdarzeń w widoku (porównanie z `GET /api/ai/v1/agent/runs/{id}/events?after=0`); `run.completed` po uśpieniu |
| `czat.spec.ts` / wygaśnięcie tokenu | `sleep` | token o ważności 10 s wydany przez przedsionek `tozsamosc` w trakcie przebiegu | zdarzenie `auth.expired`, odświeżenie tokenu przez BFF z sesji, wznowienie bez utraty zdarzeń |
| `czat.spec.ts` / anulowanie | `sleep` | Esc po `run.started` | zdarzenie `run.cancelled` w ≤ 5 s; przycisk „Zatrzymaj” znika |
| `czat.spec.ts` / dopisek | `dopisek` | druga wiadomość w trakcie przebiegu | odpowiedź `appended: true`, zdarzenie `message.accepted` z `message_id`; w strumieniu `text.block` z treścią „Uwzględniam: …” |
| `czat.spec.ts` / brak limitu równoległości | `sleep` | konto Personal Premium, druga rozmowa w trakcie pierwszej | obie rozmowy trwają; przy wyczerpanym zakresie pracy `402 brak-kredytow` z propozycją wyższego planu |
| `czat.spec.ts` / incognito | `text` | nowa rozmowa incognito | rozmowa nieobecna w `GET /api/ai/v1/agent/conversations`; atrapa Memory nie otrzymuje zapisu |
| `czat.spec.ts` / tryb osadzony | `text` | `/ai?widok=panel` w ramce strony testowej z `nexus:auth`, `nexus:context`, `nexus:prompt` | żądanie `runs` zawiera element `context_refs[]` z `app` = `ai`, `type` = `page`, `id` = SHA-256 adresu strony testowej, `content.url` równym adresowi strony i **bez pola `ref`**; odpowiedź `nexus:insert` po kliknięciu „Wstaw”; wiadomość z obcego pochodzenia odrzucona |
| `glos.spec.ts` / pętla | `text` | Chromium z `--use-fake-device-for-media-stream --use-file-for-fake-audio-capture=pytanie.wav` (polskie zdanie 3 s) | fazy `listening → transcribing → thinking → speaking`; żądanie `POST /api/ai/v1/voice/transcriptions` z `X-Run-Id` przekazane do `nexus-audio`; tekst rozpoznany zawiera słowo kluczowe nagrania; żądanie `runs` z `input.voice = true`; ≥ 1 odpowiedź `audio/*` z `/api/ai/v1/voice/speech` (synteza tekstu odpowiedzi atrapy) |
| `glos.spec.ts` / przerwanie | `sleep` + `text` | drugie nagranie w fazie `speaking` | odtwarzanie zatrzymane w ≤ 300 ms, nowa wypowiedź wysłana z `input.voice = true` |
| `glos.spec.ts` / rozliczenie | `text` | zamknięcie trybu głosowego | w przedsionku `nexus-audio` zapisał zużycie `service=audio` z `run_id` rozmowy (`units.chars` > 0, `units.audio_s` > 0); `nexus-ai` nie opublikował żadnego zdarzenia zużycia |
| `glos.spec.ts` / ustawienia | `text` | zmiana głosu w ustawieniach Nexus Home (formularz ze schematu `ai`) | `PATCH /api/home/v1/apps/ai/settings` 200; następne `POST /api/ai/v1/voice/speech` przekazuje do `nexus-audio` nowy `voice`; brak żądań do `/api/memory/v1/preferences*` |

### 2.2 Ryzyka i blokady zewnętrzne

| Ryzyko lub blokada | Wpływ | Postępowanie |
|---|---|---|
| Wymagania W-01, W-02, W-03, W-06, W-09 wobec `architektura-agent-nexus.md` nieprzyjęte | tłumaczenie dokumentu, szybkie akcje, typ `ai:page`, programy opisu obrazu, panel `_tworczy`, podgląd źródła | W-01: do czasu przyjęcia tłumaczenie tekstu i szybka akcja jako przebieg trybu `translate` (`tools=none`, `architektura-agent-nexus.md` 3.1) w rozmowie incognito (zgodny z `architektura-agent-nexus.md` bez zmian, wolniejszy); W-02: `one:page` według tabeli odwzorowań `architektura-agent-nexus.md` 7.2.2; W-03: `ai.11` czeka; W-09: podgląd źródła wyłączony w interfejsie do przyjęcia; uzgodnienie w planie głównym przed `ai.07`, `ai.09`, `ai.11` |
| Opóźnienie głosu | rozmowa głosowa wolniejsza niż dziś (modele w procesie API) | pośrednik BFF strumieniuje bez buforowania; `nexus-ai` i `nexus-audio` na tym samym serwerze (pętla zwrotna); SLO `architektura-audio.md` |
| Klucz Google Cloud (Chirp 3 HD, Speech-to-Text) | jakość głosu | własność `nexus-audio`, domyślnie wyłączony do decyzji r13 (`architektura-audio.md` D-A4); Nexus AI działa z każdym dostawcą udostępnionym przez `nexus-audio` |
| Atrapa odpowiedzi Agent SDK rozjeżdża się z bieżącą wersją Agent SDK | E2E zielone mimo niezgodności z prawdziwym strumieniem Agent SDK | test dymny poziomu 2 `architektura-agent-nexus.md` (rozdz. 16) na prawdziwym Agent SDK z kluczem API przedsionka i limitem wydatków po każdym wydaniu `nexus-agent`; niezgodność blokuje aktualizację wersji Agent SDK, nie kontrolę jakości `ai` |
| Wariant repozytoriów klientów natywnych | miejsce wykonawcy `pc_*` i powłok r09 | decyzja właściciela D17 planu głównego (`architektura-nexus.md` rozdz. 19, nr 12); nie dotyczy kroków `ai.01`–`ai.18` |
| Opis obrazu po angielsku (Florence-2) | opis w interfejsie po angielsku | w interfejsie pokazywane tylko obiekty i ramki; opis służy agentowi jako dane; tłumaczenie opisu — decyzja produktowa, NIEZNANE |
| Tika i LanguageTool jako usługi | `extract_text`, `check_grammar` | usługi platformy (`platforma`), adresy w konfiguracji pakietu narzędzi |

### 2.3 Wydanie

Artefakt: koło `nexus_ai-<wersja>-py3-none-any.whl`, koło `nexus_ai_agent_tools-<wersja>-py3-none-any.whl` (przypinane przez budowę główną także w `nexus-agent`), paczka `nexus-ai-frontend-<wersja>.tgz` z `nexus-module.json`, `allowlist/ai.yaml` (wpisy `sam3`, `florence2`, `moondream` dla `agent.service_program_allowlist`, `architektura-agent-nexus.md` 8.4), jednostka `danaco-nexus-ai.service` (+ `-test`, `-przedsionek`), fragment Caddy `/api/ai/v1/*` (bez `/api/ai/v1/internal/*` i `/health/*`, które Caddy odrzuca `404`) i `/apps/ai/*`, ZIP rozszerzenia (r09). Przedsionek składnika: wdrożenie na porty przedsionka (9385 / 9386), E2E z tabeli powyżej i testy kontraktowe `prywatnosc`. Produkcja wewnętrzna: artefakt wersjonowany w rejestrze `platforma`; `nexus-home` przypina wersję w budowie głównej. Cofnięcie: przełączenie dowiązania na poprzednią wersję (wzorzec `deploy/wydania/cofnij.sh`), migracje schematu `ai` tylko rozszerzające w obrębie wydania N, usuwanie kolumn najwcześniej w N+1.

### 2.4 Dane do migracji (przekazywane do r10)

| Dane | Źródło | Cel | Uwagi |
|---|---|---|---|
| raporty badań | tabela `research_reports` | `ai.research_reports` | `conversation_id` po odwzorowaniu rozmów do `nexus-agent` |
| załączniki rozmów | `files` (`conversation_id IS NOT NULL`, `origin = upload`), pliki z `storage_path` | Cloud `Nexus/AI/Załączniki/` + `ai.attachments` | wyniki narzędzi (`origin = tool`) → `Nexus/AI/Wyniki/`; rozmowy incognito pomijane (`architektura-agent-nexus.md`) |
| ustawienia głosu | `ustawienia_konta.dane.glos` (serwer) | `app_settings[ai].voice` w Nexus Home — migracja `ai.16`, odwzorowanie identyfikatorów `legacy_ids` z `architektura-audio.md` (`pl_PL-gosia-medium` → `piper:pl_PL-gosia-medium`) | `localStorage` `nexus-voice` (klient) odczytywany jednorazowo przy pierwszym wejściu do `/ai`, gdy ustawienia nie mają wartości (`ai.06`) |
| prośby o zaznaczenie | `<data_dir>/zaznaczenia/*.json` | nie migrowane | krótkotrwałe (600 s) |

### 2.5 Wymagania wobec innych dokumentów

| Nr | Wobec | Wymaganie | Stan |
|---|---|---|---|
| W-01 | `architektura-agent-nexus.md` | `ToolContext.complete` — wywołanie modelu z narzędzia bez rozmowy, rozliczane w zadaniu; narzędzia `translate_text`, `quick_action` (ukryte) | przyjęte (`plan-wykonawczy-agent-nexus.md` rozdz. 4) |
| W-02 | `architektura-agent-nexus.md` | typ `context_refs` `ai:page` z `content` (`url`, `title`, `text` ≤ 60 000) | przyjęte (`architektura-agent-nexus.md` 7.2.2) |
| W-03 | `architektura-agent-nexus.md` | lista dozwolona `ai` → `sam3`, `florence2`, `moondream`; narzędzie `describe_image` | przyjęte (`architektura-agent-nexus.md` 8.4) |
| W-04 | `architektura-agent-nexus.md` | trasa eksportu rozmów dla części `ai` | odrzucone: rozmowy w części `agent/` eksportu konta (`agent-nexus.27`) |
| W-05 | `architektura-agent-nexus.md` | `@nexus/sse-client` jako osobny artefakt | przyjęte (`agent-nexus.28`) |
| W-06 | `architektura-agent-nexus.md` | `@nexus/agent-conversation` z `Markdown.tsx` i testami; `_tworczy` jako kod wyjściowy `@nexus/agent-embed` | przyjęte (`architektura-agent-nexus.md` 9.4) |
| W-07 | `architektura-memory.md`, `architektura-audio.md`, `architektura-home.md` | ustawienia rozmowy głosowej jako ustawienia aplikacji `ai` w Nexus Home | przyjęte (`architektura-memory.md` D-23, `architektura-audio.md` D-A8, `home.16`) |
| W-08 | właściciel, `architektura-platforma.md` część W | repozytoria klientów natywnych `nexus-mobile`, `nexus-desktop` (wariant C) | decyzja właściciela (`architektura-nexus.md` rozdz. 19, nr 12) |
| W-09 | `architektura-agent-nexus.md` | trasa WebSocket przekaźnika `pc_*` i lista komputerów z wymaganiami bezpieczeństwa (token OIDC zamiast `nxd_`, zatwierdzenie `pc_powershell`, polityka, limity, odrzucenie Free); wywołanie `web_fetch_page` zadaniem `kind=tool` | przyjęte (`GET /api/agent/v1/devices/ws`, `GET /api/agent/v1/devices`) |

## 3. Klienci natywni (`solutions/09-r09.md`)

Kroki, zależności, kryteria, nakład i ryzyka klientów natywnych prowadzi `solutions/09-r09.md` rozdz. 14–15 (`r09.01`–`r09.15`, 89,5 osd, temat przekrojowy planu głównego). W repozytorium `nexus-ai` wykonuje się:

| Krok | Zakres w `nexus-ai` | Nakład |
|---|---|---|
| `r09.07` | rozszerzenie MV3 `clients/extension`: logowanie `chrome.identity.launchWebAuthFlow` (klient `nexus-ai-extension`), trasy `/api/ai/v1/extension/*`, usunięcie klucza `nxd_`, paczka sklepowa | 5 osd (w temacie r09) |
| `r09.12` (część) | usunięcie `android/` i `desktop/`; ostatnia wersja Electron z komunikatem o nowej aplikacji; APK Nexus AI → aktualizacja do powłoki tym samym kluczem | 1 osd (w temacie r09) |

Nakład tych kroków nie wchodzi do 63 osd planu `ai`.

## 4. Repozytorium i potok wydań

Potok według `r11` (`architektura-platforma.md` część W): aplikacja `nexus-ai` przechodzi kontrolę jakości na serwerze i jest wydawana w całości (`architektura-nexus.md` rozstrzygnięcie 29); wersję aplikacji przypina `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`).

| Etap | Co się dzieje | Kryterium przejścia (maszynowe) |
|---|---|---|
| 1. Gałąź kroku w `nexus-ai/kod` | kontrola jakości na serwerze (`repozytorium/wydania/budowa/kontrola-kroku.sh`) → `nexus-wydania kontrola --profil premium`: lint, typy, testy jednostkowe i kontraktowe (`nexus-platform/pakiety`: problem+json, `X-Request-Id`, 404 dla cudzego zasobu, 402 `wymagany-premium` dla konta `free`), gitleaks, osv-scanner, Trivy, semgrep, kontrola schematów `app.manifest.json` i `extensions.json`, akcja `kontrola-obserwowalnosci` (r12), testy kontraktowe `izolacja`, `kody-odpowiedzi`, `prywatnosc` (r13) | `raport-kontroli.json` bez błędów; kontrola jakości czerwona blokuje scalenie |
| 2. Scalenie do `main` | scalenie lokalne do `main` w `nexus-ai/kod` po zielonej kontroli jakości wszystkich części aplikacji (`repozytorium/wydania/budowa/scal-krok.sh`, bez PR); budowa artefaktu całej aplikacji `nexus-ai` wersji `<RRRRMMDD>-<GGMMSS>-<commit 8 znaków>` z `manifest.json`, `MANIFEST.sha256`, SBOM; przesyłka `nexus-ai--<wersja>` do skrzynki przyjęć `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/incoming/` | przyjęcie podpisuje manifest; zdarzenie `platform.release.accepted` |
| 3. Przedsionek składnika | `nexus-wydania przedsionek ai <wersja>` → `nexus-platform uslugi migruj` i `uslugi przelacz --srodowisko przedsionek` (`ai.przedsionek.danaco-nexus.pl`, porty 9385 / 9386), migracje rolą `nexus_ai_migrator`, test dymny `smoke.ready` (`GET /health/ready`) i logowanie kontem testowym (`smoke.login`, sondy `smoke.public_probes`), obserwacja co najmniej 30 min, E2E składnika z atrapami sąsiadów | `platform.release.staged` z wynikiem dymu; E2E zielone |
| 4. Produkcja wewnętrzna | `nexus-wydania promuj` do kanału `wewnetrzna` rejestru (`/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/ai/versions/<wersja>/files`), obserwacja po promocji | `platform.release.promoted`; potok aktualizuje wpis aplikacji w zamku ekosystemu |
| 5. Aplikacja w budowie głównej | potok zmienia wpis aplikacji `nexus-ai` w `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`); `nexus-wydania ekosystem sprawdz` weryfikuje zamek, kontrakty, `registry/apps.json` i `registry/extensions.json`; potem złożenie ekosystemu i przedsionek ekosystemu (`test.danaco-nexus.pl`, E2E przekrojowe), potem promocja publiczna | `platform.ecosystem.staged`, E2E przekrojowe zielone; `platform.ecosystem.promoted` |
| Cofnięcie | składnik: przełączenie dowiązania `aplikacja/srodowiska/<srod>/ai/biezaca` na poprzednią wersję z rejestru (`platform.component.rolled_back`); ekosystem: poprzednia wersja zamka (`platform.ecosystem.rolled_back`); migracje wyłącznie addytywne w obrębie jednego wydania | czas cofnięcia < 2 min, test dymny zielony po cofnięciu |

Szczegóły artefaktów, testów E2E kontroli jakości i cofnięcia właściwe dla składnika podaje rozdział „Kroki wykonawcze” (podrozdziały o wydaniu).

Wartości z rejestru składników `nexus-platform/uslugi/skladniki.json` według `architektura-nexus.md` rozdz. 8.2–8.3 i rozstrzygnięć wiążących 11 i 12; pozycja w rejestrze `n` = 18. Blok portów `9200 + 10·n` = 9380–9389: produkcja `+0` (HTTP) i `+1` (port wewnętrzny z `/metrics`), przedsionek składnika `+5` / `+6`, przedsionek ekosystemu (`test`) `+7` / `+8`.

| Element | Wartość |
|---|---|
| Repozytorium | `nexus-ai/kod` (gałąź `main`, scalanie lokalne po zielonej kontroli jakości; wydanie z całą aplikacją) |
| Konta systemowe | `nexus-ai` (produkcja), `nexus-ai-test` (przedsionek ekosystemu), `nexus-ai-przedsionek` (przedsionek składnika) |
| Baza PostgreSQL | `nexus_ai` (klaster produkcji 5436), role `nexus_ai_app` (DML) i `nexus_ai_migrator` (DDL, tylko jednostka `danaco-nexus-ai-migracje`); przedsionek ekosystemu `nexus_ai_test`, przedsionek składnika `nexus_ai_przedsionek` (klaster 5434) |
| Valkey | użytkownik ACL `nexus_ai`, klucze `ai:*`; przedsionek ekosystemu `nexus_ai_test`, `test:ai:*`; przedsionek składnika `nexus_ai_przedsionek`, `przedsionek:ai:*` |
| Qdrant | — |
| Host i trasy publiczne | `ai.danaco-nexus.pl` — `/` (moduł interfejsu w powłoce Nexus Home), `/api/ai/v1/*` (wariant poddomen; w wariancie ścieżek `https://danaco-nexus.pl/ai/` i ten sam prefiks API — decyzja właściciela, rozstrzygnięcie 18); przedsionek ekosystemu `ai.test.danaco-nexus.pl`, przedsionek składnika `ai.przedsionek.danaco-nexus.pl` |
| Trasy wewnętrzne | `/api/ai/v1/internal/*` i `/metrics` na porcie wewnętrznym `+1` (`127.0.0.1`), poza Caddy; `/health/live` i `/health/ready` na porcie HTTP (Caddy odpowiada na nie `404` z zewnątrz) |
| Sekrety | `/etc/danaco/nexus-home/<srodowisko>/ai/secrets/` (pliki 0600), do procesu przez `LoadCredential` |
| Inne zasoby | — |

| Jednostka | Rola | HTTP / wewn. (produkcja) | Metryki (produkcja) | HTTP / wewn. (przedsionek ekosystemu) | Metryki (przedsionek ekosystemu) | HTTP / wewn. (przedsionek składnika) | Metryki (przedsionek składnika) |
|---|---|---|---|---|---|---|---|
| `danaco-nexus-ai` | API `nexus-ai`, moduł `@nexus/ai` dla powłoki | 9380 / 9381 | 9381 | 9387 / 9388 | 9388 | 9385 / 9386 | 9386 |

Jednostki przedsionka ekosystemu mają przyrostek `-test`, przedsionka składnika `-przedsionek`; każda jednostka ma `OnFailure=danaco-powiadom@%n.service` i limity z rejestru.

## 5. Wkład do planu głównego i zależności między składnikami

| Składnik / temat | Łączny nakład (osobodni) | Kroki na ścieżce krytycznej | Kamień milowy „składnik na produkcji wewnętrznej” | Zależności wejściowe od fundamentu i aplikacji Free |
|---|---|---|---|---|
| `ai` | 63 | `ai.01` → `ai.03` → `ai.04` → `ai.05` → `ai.06` → `ai.14` → `ai.15` (29 osobodni) | `ai.15`: artefakt `nexus-ai` (API, pakiet narzędzi i trybów `nexus_ai_agent_tools`, moduł `@nexus/ai`, `allowlist/ai.yaml`) w rejestrze produkcji wewnętrznej po E2E czatu i głosu na atrapie odpowiedzi Agent SDK, Free bez AI i prywatności na przedsionku | fundament: `tozsamosc` (JWKS, zakres `nexus.ai`, oświadczenia planu, wymiana tokenu, klient `nexus-extension`, procedura usunięcia i eksportu z wierszem `ai` w `deletion_consumers`, trasami `receipts` i `parts` oraz klientem `nexus-identity-service`), `platnosci` (`billing.entitlements.changed`), `home` (rejestr modułów, ekran eksportu i usunięcia konta), `design` (komponenty), `platforma` (przedsionek, rejestr, szyna, `nexus_security.audit`); aplikacje Free: `cloud` (zapis `Nexus/AI/`, odbiorca usunięcia), `search` (`/web` dla konektora agenta); usługi Premium: `agent-nexus` (`.06`, `.09`, `.12`, `.13`, `.23`, `.24`, `.26`, `.27`, `.28`; W-01, W-02, W-03, W-06, W-09), `memory` (`memory.06`, `memory.15`; W-07), `audio` (`audio.04`, `audio.13`), `studio` (`studio.02`), r13 |
| `r09` (temat przekrojowy) | 89,5 (`solutions/09-r09.md` rozdz. 14) | `r09.01` → `r09.14` → `r09.02` ∥ `r09.05` → `r09.04` → `r09.08` → `r09.09` → `r09.13` → `r09.11` → `r09.10` → `r09.12` | binaria w kanałach `dev`/`beta`/`stable` serwera aktualizacji Nexus One i w sklepach; w `nexus-ai`: rozszerzenie (`r09.07`) | `home`, `platforma`, `one`, decyzja D17 |

Blokady zewnętrzne do harmonogramu: konto Google Play Console, konto Apple Developer, runner macOS z Xcode, konto Microsoft Partner Center, certyfikat Authenticode (D23), konta Chrome Web Store i Edge Add-ons, projekt Firebase.

Decyzja właściciela przed startem kroków `r09.02`, `r09.05`, `r09.06`, `r09.13`: wariant repozytoriów klientów natywnych (D17 planu głównego, `architektura-nexus.md` rozdz. 19, nr 12).

## 6. Wymagania r12 i r13 wykonywane w krokach składnika

Reguła odliczania nakładu (polecenie właściciela 2026-10-04: piaskownica, obserwowalność i bezpieczeństwo liczone raz): do planu głównego wchodzi nakład kroków tego planu; kroki r12 i r13 przypisane do składnika są dla nich kryteriami odbioru, a do nakładu dolicza się wyłącznie „dopłatę r12” i „nakład netto r13” wskazane poniżej.

### 6.1 Obserwowalność (r12)

### 6.2 r12 — Kroki w repozytoriach składników

| Krok | Składnik | Zakres szczególny | Zależności | Kryterium szczegółowe | Nakład |
|---|---|---|---|---|---|
| `r12.28` | `ai` | typ API; etykieta `mode` dla czatu, głosu, OCR; rozbieżność R4 | `r12.02`, `r12.14`; krok `ai.13` | ślad czatu łączy `nexus-ai` z `nexus-agent` | 2 |

### 6.3 r12 — Reguła odliczania nakładu (pokrycie z planami `architektura-agent-nexus.md`–`architektura-video.md`)

| Krok r12 | Nakład r12 | Krok planu składnika (wiersz) | Nakład planu składnika | Dopłata r12 | Uzasadnienie dopłaty |
|---|---|---|---|---|---|
| `r12.28` | 2 | `ai.13` (`architektura-ai.md`) | 2 | 0 | — |

| Opracowanie | Krok przejmujący | Nakład kroku: dziś → w planie głównym | Kryteria do dopisania do kroku (z `r12.xx` i kryterium wspólnego) |
|---|---|---|---|
| `architektura-ai.md`, `architektura-studio.md`, `architektura-video.md` | `ai.13`, `studio.17`, `video.15`, `audio.15` | bez zmian (dopłata 0) | rozbieżności R4 (`architektura-ai.md`), R4b (kryterium `/health/live` z zewnątrz = 404 w `studio.17`), R5 (`architektura-video.md`) i R6 (`architektura-ai.md`, `architektura-studio.md`, `architektura-video.md`); akcja `kontrola-obserwowalnosci` zielona; w `ai.13` liczba metryk 10 (zgodna z rozdz. 5.2) |

### 6.4 r12 — Podsumowanie nakładu

| Składnik | Kroki r12 | Nakład r12 (od) | Do planu głównego jako r12 (od) | Na ścieżce krytycznej | Kamień milowy | Zależności wejściowe od fundamentu i aplikacji Free |
|---|---|---|---|---|---|---|
| usługi Premium (9) | `r12.14`, `r12.28`–`r12.35` | 22,5 | 4,5 (dopłata do `agent-nexus.20` +3 i `workspace.15` +1,5; 24 od w planach `architektura-agent-nexus.md`–`architektura-video.md`) | `r12.14` | jw. | `agent-nexus` (silnik), `r12.02`, `r04` |

### 6.5 Bezpieczeństwo i RODO (r13)

### 6.6 r13 — Reguła odliczania nakładu

| Krok r13 | Nakład przed odliczeniem | Krok realizujący (nakład w planie składnika) | Co jest tylko kryterium | Nakład netto r13 (do planu głównego) |
|---|---|---|---|---|
| r13.13 | 22 | `agent-nexus.03` (5), `.05` (3), `.12` (5), `.13` (7), `.27` (3); `ai.12` (3); `memory.10` (5), `memory.11`; `workspace.03`, `workspace.18`; `agents.13` (4); kroki bezpieczeństwa i retencji `builder`, `studio`, `video`, `audio` (`architektura-builder.md`–`architektura-audio.md`) | naprawy `§2.2`, `§4.5`–`§4.7`, `§4.10`–`§4.14`, `§4.17`, `§4.19`, `§5.1`, `§5.3`, `§5.5`; 404/402; testy izolacji każdego składnika; retencja; trasa `stop-runs`, konsument `identity.account.deleted` z potwierdzeniem `receipts` | 4,5 — dostosowanie 9 usług do zmian z 9.5 (wyzwalacz z `nexus-identity`, lista odbiorców `deletion_consumers` (`clients/deletion-consumers.json`), manifest części eksportu, testy kontraktowe `prywatnosc`; 0,5 na usługę) |

### 6.7 r13 — Kroki wdrożenia r13

| Krok | Składnik | Opis | Zależności | Kryterium ukończenia (maszynowe) | Nakład |
|---|---|---|---|---|---|
| r13.19 | `home`, `agent-nexus`, `ai`, `agents`, `audio` | obowiązek informacyjny (rozdz. 11 pkt 1–10): rejestr `home.consents`, dialogi pierwszego użycia (agent, przeglądarka, klon głosu), `GET /api/home/v1/legal/{dokument}` | r13.20 | `premium-informacja.spec.ts` zielony; test: pierwsze zadanie przeglądarki bez wpisu `browser-agent-info` → dialog | 4 |

### 6.8 r13 — Wkład na składnik

| Składnik | Nakład netto r13 (osobodni) | Kroki r13 na ścieżce krytycznej | Kamień milowy | Zależności wejściowe od fundamentu i aplikacji Free |
|---|---|---|---|---|
| `ai` | 1,5 (r13.13 0,5, r13.19 0,5, r13.22 0,5) | — | odbiorca procedury | `architektura-ai.md` |

