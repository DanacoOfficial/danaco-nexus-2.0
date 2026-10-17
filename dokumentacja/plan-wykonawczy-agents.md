# Plan wykonawczy — Nexus Agents (`agents`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `solutions/10-r10.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy okien O1–O3, kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `plan-wykonawczy-agents.md` (para: `architektura-agents.md`) |
| Składnik | `agents` — Nexus Agents, usługa Nexus Premium |
| Repozytorium | `nexus-ai/kod`, moduł `packages/agents` (repozytorium wewnętrzne aplikacji `nexus-ai`; w `DanacoGroup/danaco-nexus-2.0` jako `nexus-ai/` przez git subtree) |
| Pozycja w tabeli składników | `n = 25` (`architektura-nexus.md` rozdz. 0.3); wartości — `architektura-agents.md` rozdz. 0 |
| Warstwa | usługi Nexus Premium (warstwa 3): Agent Nexus, AI, Memory, Workspace, Builder, Studio, Video, Audio, Agents |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne i oznaczenia

Plan stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `architektura-nexus.md` (rozdz. 0.4 i zał. A); wartości składnika podaje `architektura-agents.md` rozdz. 0. Kroki mają identyfikatory `agents.01` …; zależności od innych planów zapisano identyfikatorami ich kroków, kroki rozwiązań przekrojowych — `r04.R01`, `r12.01`, `r13.01` … (`architektura-nexus.md` rozdz. 0.5).

## 1. Podsumowanie, etapy i kamienie milowe

| Pole | Wartość |
|---|---|
| Nakład składnika | **58,5 osobodnia** (kroki `agents.01`–`agents.15`; zawiera dopłatę r12 0,5 w `agents.13`); łatka wykonawcy F16 po stronie Nexus One — 12 osobodni w planie `one` |
| Nakład r13 przypisany do składnika | 3 osobodni netto (r13.13 0,5, r13.17 0,5, r13.19 0,5, r13.22 0,5, r13.26 1) |
| Ścieżka krytyczna składnika | `agents.01` → `.02` → `.03` → `.06` → `.07` → `.08` → `.09` → `.14` (32 osobodnie); równolegle `.10` → `.13` oraz `.15` (przed wygaszeniem przeglądarki w `nexus-ai`) |
| Wejście | kamienie fundamentu 1–3; `agent-nexus.06`, `.12`, `.14` (profile, routery, `browser_device_action`); `solutions/04-r04.md` (szyna); `one` (łatka F16) |

### 1.1 Etapy

| Etap | Kroki | Nakład (od) | Wynik etapu (kryterium) |
|---|---|---|---|
| E1. Repozytorium, definicje, uruchamianie, katalog | `agents.01`, `.02`, `.03`, `.04` | 13 | schemat `agents`; definicje i wersje z walidacją `allowed_tools`; profile dla `nexus-agent`; katalog systemowy |
| E2. Agenci organizacji | `agents.05` | 4 | `scope=org`, role, zasoby w przestrzeniach |
| E3. Automatyzacje | `agents.06`, `.07`, `.08` | 11 | harmonogram z dzierżawą jednej instancji; wyzwalacze zdarzeniowe z szyny r04; limity kredytów i polityki |
| E4. Interfejs | `agents.09` | 7,5 | moduł w powłoce Nexus Home z BFF `nexus-agents-web` i pośrednikiem do `nexus-agent` |
| E5. Przeglądarka | `agents.10`, `.11`, `.15` | 14 | zadania przeglądarki Nexus One z potwierdzeniami; mapowanie działań na `chrome/browser/actor`; pakiet przeglądarki serwerowej |
| E6. Migracja, obserwowalność i prywatność, wydanie | `agents.12`, `.13`, `.14` | 9 | migracja `agenci_uzytkownika`; metryki trzech procesów, `stop-runs`, konsument `identity.account.deleted`, część eksportu; artefakt w kanale `wewnetrzna`, wpis w `components.lock.json` |

### 1.2 Kamienie milowe składnika

| Kamień | Warunek | Co odblokowuje |
|---|---|---|
| AG1. Agenci specjalistyczni w przebiegach | `agents.03` + `agent-nexus.14` | uruchamianie agentów z Nexus AI i Workspace |
| AG2. Automatyzacje na przedsionku | `agents.08` | wygaszenie automatyzacji w `nexus-ai` |
| AG3. Nexus Agents na produkcji wewnętrznej | `agents.14` | wpis w `components.lock.json` |
| AG4. Zadania przeglądarki Nexus One | `agents.10`, `agents.11`, łatka F16 (plan `one`), `r13.26` | funkcja F16 dla klientów Premium |

## 2. Kroki wykonawcze

| Krok | Opis | Zależności | Kryterium ukończenia (maszynowe) | Nakład (osobodni) |
|---|---|---|---|---|
| `agents.01` | Repozytorium `nexus-ai/kod` (moduł `packages/agents`), szkielet FastAPI, Alembic ze schematem `agents` (9 tabel: 6 merytorycznych + `audit_log`, `event_outbox`, `processed_events`), weryfikacja tokenu (JWKS, `aud=nexus-agents`), kontrola 402, `/health/ready`, `nexus_security.audit`, kontrola jakości (ruff, mypy, pytest, gitleaks, osv, Trivy) | `tozsamosc` (JWKS, zakresy, odbiorca `nexus-agents` — U9), `platforma` (szablon potoku `architektura-platforma.md` część W, `nexus_security.audit`) | CI zielone; `alembic upgrade head` i `downgrade base` na czystej bazie; `tests/api/test_auth.py::test_free_plan_gets_402`, `::test_missing_scope_gets_403`, `::test_wrong_audience_nexus_api_401` przechodzą; test roli: `UPDATE agents.audit_log` rolą `nexus_agents_app` → błąd uprawnień | 3 |
| `agents.02` | Definicje i wersje: model, API `/definitions`, `/versions`, `/restore`; walidacja `allowed_tools` przez `GET /api/agent/v1/tools`, `memory_sources` i `data_scopes` przez `nexus-memory`; limit 40 | agents.01; `agent-nexus` (rejestr narzędzi przez API); `memory` (API zgód) | `tests/api/test_definitions.py` (przeniesione 4 przypadki z `test_wlasni_agenci.py` + `test_version_is_immutable`, `test_unknown_tool_rejected_422`, `test_foreign_definition_404`, `test_limit_40_returns_409`) | 4 |
| `agents.03` | Uruchomienie: `GET /api/agents/v1/internal/profiles` (definicja główna + podagenci, `denied[]`), `launcher.py` z wymianą tokenu RFC 8693, `POST /definitions/{id}/runs`; instrukcja jako instrukcja systemowa przebiegu | agents.02; `agent-nexus` (U1–U3: pola `agent_definition_id` + `agent_version_id`, pobieranie profilu, `end_reason=credit_limit`); `tozsamosc` (wymiana tokenu) | `tests/e2e/test_definition_run.py::test_run_uses_profile_tools_only` — na atrapie odpowiedzi Agent SDK w `nexus-agent` przebieg widzi tylko `allowed_tools`; `::test_missing_grant_returns_403_wymagana_zgoda`; `::test_profile_resolves_current_version_when_not_pinned`; `::test_client_cannot_set_automation_run_id_422`; test kontraktowy z `architektura-agent-nexus.md`: schemat odpowiedzi `/profiles` zgodny z `contracts/agents-profile.schema.json` po obu stronach | 4 |
| `agents.04` | Katalog systemowy: `catalog/*.yaml` (start: „Redaktor”, „Analityk”, „Sekretarz” z `WZORY`), ładowanie przy starcie z wersjonowaniem, `/catalog`, `/catalog/{slug}/install` | agents.02 | `tests/api/test_catalog.py::test_install_creates_user_copy_v1`; walidacja YAML w CI (`tests/unit/test_catalog_files.py`) | 2 |
| `agents.05` | Agenci organizacji i zasoby w przestrzeniach: `scope=org`, role `org_admin`, uruchamianie przez członków z ich zgodami; trasa `GET /api/agents/v1/internal/resources/{type}/{id}/access`, `owner=workspace`, zdarzenia `agents.definition.deleted` / `agents.automation.deleted` z `resource_type` | agents.03; `tozsamosc` (oświadczenia organizacji, r02); `workspace` (`GET /api/workspace/v1/internal/access`, U8; krok `workspace.08`) | `tests/api/test_org_agents.py::test_member_runs_with_own_grants`, `::test_member_cannot_edit_403`, `::test_non_member_404`; `tests/api/test_resource_access.py::test_owner_200_with_title`, `::test_workspace_member_200`, `::test_stranger_404_same_as_missing`, `::test_unknown_type_404`; `tests/e2e/test_resource_deleted_event.py` — usunięcie definicji → zdarzenie z `resource_type="agent_definition"` w ≤ 5 s | 4 |
| `agents.06` | Automatyzacje harmonogramowe: model, API `/automations`, `/pause`, `/resume`, `/trigger`, `/test`, `danaco-nexus-agents-scheduler` z dzierżawą, RRULE + strefa, okna pominięte; uruchamianie przez `POST /api/agent/v1/internal/runs` | agents.03; `agent-nexus` (trasa wewnętrzna przebiegu bez użytkownika, U3) | `tests/e2e/test_automation_schedule.py::test_due_automation_starts_run_once` (zegar podstawiony, dwie instancje schedulera → dokładnie 1 `automation_run`); `::test_dst_change_europe_warsaw`; `::test_min_interval_15_min_rejected` | 4 |
| `agents.07` | Wyzwalacze zdarzeniowe: konsument szyny r04 (grupa `agents`), katalog typów, filtry, szablon z blokiem danych, deduplikacja `id`, łańcuchy ≤ 3, domknięcie po `agent.run.*` | agents.06; szyna r04; `mail` (zdarzenie `mail.message.received`); `agent-nexus` (zdarzenia `agent.run.*`) | **test automatyzacji uruchamianej zdarzeniem**: `tests/e2e/test_automation_event_trigger.py::test_mail_received_starts_run` — opublikowanie `mail.message.received` pasującego do filtra → `automation_runs.status=running` z `run_id` ≤ 5 s, po `agent.run.completed` → `completed` z `credits_used`; `::test_duplicate_event_single_run`; `::test_filter_mismatch_no_run`; `::test_self_trigger_rejected` | 4 |
| `agents.08` | Kredyty i polityki: kontrola salda w `nexus-billing`, `monthly_credit_cap`, `credit_limit_per_run` (→ `credit_limit` profilu), `max_runs_per_day`, `cooldown_s`, pauza po 5 błędach, reakcja na `billing.entitlements.changed`, `billing.credits.low`, `agent.run.failed` z `end_reason=credits`, `memory.grant.revoked` | agents.07; `platnosci` (saldo i zużycie na `run_id`, zdarzenia `billing.entitlements.changed`, `billing.credits.low`, r03); `memory` (`memory.grant.revoked`); `agent-nexus` (`end_reason=credit_limit`, U3) | **test limitu kredytów**: `tests/e2e/test_automation_credit_limit.py::test_monthly_cap_skips_and_pauses` — suma `credits_used` w miesiącu + limit przebiegu > `monthly_credit_cap` → `automation_runs.status=skipped`, `skip_reason=credit_limit`, brak wywołania `POST /api/agent/v1/runs` (atrapa liczy 0), automatyzacja `paused`, zdarzenie `agents.automation.paused`; `::test_zero_balance_skips`; `::test_plan_inactive_pauses_all` (zdarzenie `billing.entitlements.changed` z `nexus_active=false`); `::test_run_credit_limit_passed_in_profile` (profil zawiera `credit_limit = min(wersja, automatyzacja)`) | 3 |
| `agents.09` | Interfejs w powłoce Nexus Home i BFF (logowanie klienta poufnego `nexus-agents-web`, sesja w Valkey, ciasteczko `__Host-nexus_agents_session`, trasy powłoki zał. A.9, pośrednik `/api/agents/v1/agent/*` z wymianą tokenu RFC 8693): katalog, definicje z historią wersji, automatyzacje (kreator wyzwalacza, podgląd „Test”), historia uruchomień, zadania przeglądarki; stany ładowania, pusty, błąd | agents.08; `home.15`, `design.10`, `tozsamosc.20` | testy Vitest widoków; Playwright `e2e/agents.spec.ts` (utworzenie agenta → automatyzacja → uruchomienie ręczne → wpis w historii); żadne żądanie przeglądarki nie zawiera nagłówka `Authorization`; `shell/context` zgodny ze schematem; axe bez naruszeń WCAG 2.2 AA | 7,5 |
| `agents.10` | Agent przeglądarki po stronie serwera: `browser_tasks`, `browser_task_steps`, kanał WebSocket (`hello` z podpisem wyzwania, `cnf.jkt`), klasy ryzyka, potwierdzenia (`step_hash`, 120 s, jednorazowe, podpisane kluczem urządzenia), `/internal/.../actions`, limity i ochrony z modelu zagrożeń 6.7; narzędzie `browser_device_action` w pakiecie `nexus_agents_agent_tools`; ADR kontraktu dla Nexus One F16 | agents.03; **warunek wejścia: narzędzie nr 88 `browser_device_action` w rejestrze `architektura-agent-nexus.md` i ładowanie pakietu przez `agent-nexus.12`**; `tozsamosc` (zakres `nexus.agents.browser`, `device_id`, klucz urządzenia, `identity.device.revoked` — U10, U11) | `tests/e2e/test_browser_contract.py` z atrapą przeglądarki: `::test_payment_step_waits_for_confirmation`, `::test_expired_confirmation_rejects`, `::test_server_cannot_self_confirm`, `::test_password_field_type_blocked`, `::test_second_task_on_device_409`, `::test_user_stop_cancels_run`; `tests/e2e/test_browser_channel_security.py` — wszystkie testy z kolumny „Sprawdzenie” K1–K10 (`architektura-agents.md` rozdz. 6.7); `GET /api/agent/v1/tools` w przebiegu z `browser_task_id` zawiera `browser_device_action`, bez niego — nie zawiera (test kontraktowy z `nexus-agent`) | 7 |
| `agents.11` | Integracja z Nexus One: uzgodnienie mapowania działań na `chrome/browser/actor` (do zweryfikowania w źródłach Chromium 154), klient kanału, panel kroków, okno potwierdzeń — praca w `nexus-one`; po stronie `agents` wsparcie i E2E | agents.10; `one` (F16 grupa 3: makieta zaakceptowana, ADR, łatka wykonawcy) | E2E na przedsionku z budową Nexus One: scenariusz „wyszukanie produktu i pobranie pliku” → krok `download` czeka na potwierdzenie, po akceptacji plik w `Nexus/Pobrane`; dziennik kroków zgodny z `browser_task_steps` | 3 (strona `agents`; nakład łatki po stronie `one` — wkład do planu `one`, szacunek 12) |
| `agents.12` | Migracja danych: skrypt `nexus-platform/migrations/agents_from_nexus_ai.py` (`agenci_uzytkownika` → definicja `scope=user` + wersja 1; `tryb` `strona` → `site`; `projekt` → `workspace_project_id` przez mapę z `architektura-workspace.md`; `uruchomienia` → `run_count`; `allowed_tools` = pełny zestaw trybu z dnia migracji); stare trasy `/api/agenci/*` → 410 z adresem nowego API po przełączeniu | agents.02; `migracja` (r10); `workspace` (mapa projektów) | `tests/migration/test_agents_import.py` na zrzucie testowym: liczba definicji = liczba wierszy źródła, suma `run_count` zgodna, ponowne uruchomienie nie tworzy duplikatów | 2 |
| `agents.13` | Obserwowalność i kontrakt prywatności: metryki `nexus_agents_*` przypisane do procesów (`architektura-agents.md` rozdz. 10, etykieta `status_class`), dzienniki z korelacją, jednostka `danaco-nexus-agents-kontrola` z `doctor`, katalog `audit_log` z rozdz. 7 i `audit_forwarder`, retencja (90 / 30 / 7 dni); trasa `stop-runs` wołana przez `nexus-identity` (token `nexus-identity-service`); konsument `identity.account.deleted` (grupa `agents.events`) z potwierdzeniem `receipts/agents`; wiersz `agents` w `deletion_consumers`; konsument `identity.account.export_requested` z zapisem części `PUT /api/identity/v1/internal/exports/{id}/parts/agents`; trasa użytkownika `GET /api/agents/v1/export`; **dopłata r12 z `r12.31` (0,5 osobodnia):** metryka `nexus_agents_scheduler_leader`, takt `last_success_timestamp_seconds{kind="scheduler_tick"}`, kontrola dzierżawy, reguły alertów `AgentsSchedulerLeader` i `AgentsTriggerLate` | agents.10; r12 (`solutions/12-r12.md`: `r12.02`, `r12.14`, `r12.31`), r13 (`solutions/13-r13.md`: `nexus_security.audit`, `testy-kontraktowe/prywatnosc`, krok r13.13); `tozsamosc` (moduł `deletion/`, trasy `receipts` i `parts`, klient `nexus-identity-service`) | `tests/api/test_metrics.py` (obecność metryk na portach 9451, 9453, 9454; brak etykiety `status` w `http_requests_total`); `tests/e2e/test_privacy.py::test_stop_before_delete_no_new_runs`, `::test_stop_idempotent`, `::test_stop_409_when_device_does_not_ack`, `::test_delete_idempotent` (to samo zdarzenie dwa razy → jedno usunięcie i jedno potwierdzenie), `::test_delete_unknown_account_receipt`, `::test_org_definition_kept_created_by_null`, `::test_stop_rejects_other_clients_403` (klient spoza `x-nexus-clients` → 403 `brak-uprawnien`), `::test_export_part_matches_schema`, `::test_export_has_no_field_values`, `::test_user_export_equals_part`; po usunięciu 0 wierszy konta w tabelach schematu `agents` (poza `audit_log` z pseudonimem); kontrola jakości `wycofane-nazwy` bez trafień w `src`; zestaw `testy-kontraktowe/prywatnosc` i `izolacja` zielony; `tests/unit/test_audit.py::test_every_cataloged_action_writes_entry`; `tests/unit/test_retention.py` (`browser_tasks` 90 dni, kroki 30 dni); na przedsionku dwie instancje schedulera → `sum(nexus_agents_scheduler_leader) == 1`, zatrzymanie obu → alert `AgentsSchedulerLeader` w teście `promtool test rules`; semgrep bez ustaleń wysokich | 4,5 |
| `agents.15` | Pakiet `nexus_agents_agent_tools` — przeglądarka serwerowa: przeniesienie `tools/przegladarka.py`, `tworczy/przegladarka.py`, `tworczy/przegladarka.mjs`, `api/modules/przegladarka_na_zywo.py` (narzędzia przez punkt wejścia `nexus_agent.tools`, router `live_view` przez `nexus_agent.routers` pod `/api/agent/v1/ext/agents/browser-live`, uwierzytelnienie OIDC zamiast ciasteczka), komponentów `PrzegladarkaNaZywo.tsx`, `kanalNaZywo.ts`, `NarzedziaInspekcji.tsx` jako `@nexus/agents-live-view`; przeniesione testy | agents.01; `agent-nexus` (U5: punkty wejścia `nexus_agent.tools`, `nexus_agent.routers` i prefiks `/api/agent/v1/ext/<składnik>/` z `architektura-agent-nexus.md` D28; `agent-nexus.11`: przeglądarka w piaskownicy; `agent-nexus.12`: ładowanie pakietów); `ai` (`architektura-ai.md`: osadzenie komponentu w panelu czatu) | przeniesione `test_przegladarka_agenta.py`, `test_przegladarka_na_zywo.py`, `test_przegladarka_na_zywo_gosc.py` zielone w `packages/agent-tools/tests`; test integracyjny w `nexus-agent` z zainstalowanym pakietem: `GET /api/agent/v1/tools` zawiera 5 narzędzi `browser_*` ze składnikiem `agents`; `importlib.metadata.entry_points(group='nexus_agent.tools')` i `(group='nexus_agent.routers')` w środowisku `nexus-agent` zawierają wpis `agents`; WebSocket `/api/agent/v1/ext/agents/browser-live` z tokenem innego konta → zamknięcie bez danych; `rg -n 'nexus\.agent_(tools\|routers)\|browser-live\b' agent_tools \| rg -v '/ext/agents/'` → 0 trafień; Vitest komponentów zielony; w `nexus-ai` po przełączeniu brak plików źródłowych (`rg -l 'przegladarka_na_zywo\|tworczy.przegladarka' backend` → 0 trafień) | 4 |
| `agents.14` | Potok wydań według sekcji „Wydanie”: artefakty (koło `nexus_agents`, koło `nexus_agents_agent_tools`, paczka `@nexus/agents-live-view`, paczka modułu interfejsu, szablony jednostek `danaco-nexus-agents`, `danaco-nexus-agents-scheduler`, `danaco-nexus-agents-triggers`, `danaco-nexus-agents-kontrola` z wariantami `-przedsionek`), przedsionek repozytorium z kontrolą jakości E2E, promocja do produkcji wewnętrznej, wpis w `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`), cofnięcie `cofnij.sh` | agents.09, agents.13, agents.15; `platforma` (`architektura-platforma.md` część W: szablon potoku, rejestr artefaktów, wzorzec `deploy/wydania`); `home` (PR do `components.lock.json`); `agent-nexus` (atrapa odpowiedzi Agent SDK `nexus_agent_fake_sdk` do E2E, `agent-nexus.23`) | kontrola jakości E2E przedsionka (lista w sekcji „Wydanie”) zielona; `systemctl is-active danaco-nexus-agents-przedsionek danaco-nexus-agents-scheduler-przedsionek danaco-nexus-agents-triggers-przedsionek` = `active`; artefakt `nexus-agents-<RRRRMMDD>-<GGMMSS>-<commit>` z sumami SHA-256 w rejestrze `platforma`; PR do `components.lock.json` z wersjami `nexus_agents` i `nexus_agents_agent_tools` scalony; test potoku `cofnij.sh` na przedsionku: od wywołania do `/health/ready` = 200 na poprzedniej wersji ≤ 60 s, bez `alembic downgrade`, `sum(nexus_agents_scheduler_leader) == 1` po cofnięciu | 2,5 |

Łączny nakład `agents`: **58,5 osobodnia** (bez łatki Nexus One w `one`); dopłata r12 z `r12.31` (0,5 osobodnia: `scheduler_leader`, takt, kontrola dzierżawy, alerty) jest wliczona do `agents.13`, więc w planie głównym dopłata r12 dla `agents` = 0 (D27).

### 2.1 Ryzyka i blokady zewnętrzne

| Ryzyko / blokada | Wpływ | Postępowanie |
|---|---|---|
| F16 Nexus One nierozpoczęta; każda grupa wymaga makiety i ADR akceptowanych przez właściciela | agents.11 nie zakończy się bez akceptacji | agents.10 kończy się na atrapie przeglądarki; ADR kontraktu przygotowany w agents.10 jako wkład do F16 |
| API `chrome/browser/actor` w Chromium 154 — zakres i stabilność nieustalone w odczytanych dokumentach | mapowanie działań może wymagać zmiany listy w 6.4 | lista działań w kontrakcie jest wersjonowana (`contract_version` w `task.start`); weryfikacja w źródłach przy agents.11 |
| Szyna r04 bez trwałości (pub/sub) | utrata zdarzeń w czasie restartu konsumenta | wymaganie wobec r04: strumień z grupami konsumentów; inaczej wyzwalacze zdarzeniowe oznaczone „co najwyżej raz” |
| Koszt automatyzacji (zużycie klucza API Anthropic przez Agent SDK) | automatyzacje wielu kont mogą wyczerpać limit wydatków klucza API (globalny albo aplikacji `agents`) | limity dzienne, `monthly_credit_cap`, limity wydatków (globalny, na aplikację, na użytkownika) i rozliczenie zużycia na użytkownika i aplikację w `nexus-billing`, start bez kolejki z wagą procesora: przebiegi interaktywne 400, automatyzacje 200 (`architektura-agent-nexus.md` rozdz. 8.3); alert operatora przy zajętości pamięci ≥ 70% |
| Fałszywe rozpoznanie działań ryzyka (pkt 6.5) | krok ryzykowny bez potwierdzenia | podwójna klasyfikacja (serwer i przeglądarka), domyślnie `submit` na nieznanej stronie = potwierdzenie w automatyzacjach bez użytkownika |
| Zmiana pól zdarzeń aplikacji Free | opóźnienie agents.07 | katalog wyzwalaczy startuje od `mail.message.received` i `cloud.file.created`; pola filtrów według dokumentów wydawców, test kontraktowy schematów zdarzeń |
| Rozjazd kontraktu profilu między `nexus-agents` i `nexus-agent` | `agents.03`, `.06`, `.10`, `.15` | test kontraktowy schematu `/profiles` w obu repozytoriach (`contracts/agents-profile.schema.json`) jako kontrola jakości `agents.03` i `agent-nexus.14` |
| Klucz urządzenia Nexus One (U11) niedostępny w `tozsamosc`/F16 | kanał przeglądarki bez ochrony przed przejęciem `device_id` (K1) | `agents.10` na przedsionku tylko z atrapą klucza; produkcyjne włączenie kanału (`NEXUS_AGENTS_BROWSER_CHANNEL_ENABLED`) dopiero po U11 — bez wyjątku |
| Router podglądu na żywo w obcym procesie (`nexus-agent`) | błąd pakietu `agents` może zatrzymać serwer narzędzi | wersja pakietu przypięta w budowie głównej; `/health/ready` `nexus-agent` sprawdza ładowanie routerów; testy pakietu w kontroli jakości obu repozytoriów |

### 2.2 Wydanie przez przedsionek do produkcji wewnętrznej

Według `architektura-platforma.md` część W, wzorca `deploy/wydania` z `nexus-ai` i ustaleń wspólnych z `plan-wykonawczy-agent-nexus.md` („Wydanie”) oraz `plan-wykonawczy-workspace.md` (rozdz. 3). Kolejność: kontrola jakości repozytorium → budowa artefaktów → przedsionek repozytorium z kontrolą jakości E2E → produkcja wewnętrzna → wpis w budowie głównej → przedsionek ekosystemu → produkcja publiczna (ostatnie dwa etapy prowadzi `home`).

#### Artefakty

| Artefakt | Zawartość | Odbiorca |
|---|---|---|
| `nexus_agents-<wersja>-py3-none-any.whl` | aplikacja FastAPI, scheduler, konsument wyzwalaczy, migracje Alembic schematu `agents`, katalog `catalog/*.yaml`; zależności zablokowane (`uv.lock`) | jednostki `danaco-nexus-agents-*` |
| `nexus_agents_agent_tools-<wersja>-py3-none-any.whl` | narzędzia `browser_*`, `browser_device_action`, sterownik `driver.py` + `driver.mjs`, router `live_view` (punkty wejścia `nexus_agent.tools`, `nexus_agent.routers`) | `nexus-agent` (instalacja w jego środowisku, wersja przypięta w `components.lock.json`) |
| paczka modułu interfejsu `nexus-agents-frontend-<wersja>.tgz` | widoki z `frontend/src/views/`, klient `api/client.ts` z OpenAPI | budowa powłoki `nexus-home` |
| paczka npm `@nexus/agents-live-view` | komponenty podglądu na żywo z `components/live-view/` | `ai` (panel czatu, `architektura-ai.md`) |
| szablony jednostek | `danaco-nexus-agents.service`, `danaco-nexus-agents-scheduler.service`, `danaco-nexus-agents-triggers.service`, `danaco-nexus-agents-kontrola.service` + `.timer`; warianty `-przedsionek` (porty z `architektura-agents.md` rozdz. 0.1, baza `nexus_agents_przedsionek`) | `platforma` (instalacja w `/etc/systemd/system`) |
| `openapi.json`, `contracts/agents-profile.schema.json`, `contracts/browser-channel.schema.json` | kontrakty publikowane z artefaktem | testy kontraktowe `nexus-agent`, `nexus-one`, `nexus-workspace` |

Wersja artefaktu: `<RRRRMMDD>-<GGMMSS>-<commit 8 znaków>` (jak `architektura-workspace.md`); nazwa wydania w rejestrze: `nexus-agents-<wersja>`.

#### Kontrola jakości repozytorium

ruff, mypy, pytest (unit, api, contract) z kontrolą liczby testów, Vitest, gitleaks, osv-scanner, Trivy na kołach i paczkach, semgrep, test zgodności OpenAPI z poprzednią wersją (zmiana niezgodna wymaga nowej wersji API), walidacja `catalog/*.yaml`, `alembic upgrade head` na czystej bazie i na kopii schematu poprzedniej wersji.

#### Kontrola jakości E2E przedsionka repozytorium (warunek promocji)

Instalacja w `wersje/<wersja>` z dowiązaniem `biezaca`, baza `nexus_agents_przedsionek`, Valkey przedsionka, atrapa odpowiedzi Agent SDK `nexus_agent_fake_sdk` w `nexus-agent` przedsionka, atrapa szyny (strumienie z grupami `agents.triggers` i `agents.events`), atrapy `nexus-memory` (zgody), `nexus-billing` (saldo), `nexus-identity` (JWKS, wymiana tokenu, klient `nexus-identity-service`) i atrapa przeglądarki Nexus One (klient kanału z kluczem testowym).

| Test | Krok | Co sprawdza |
|---|---|---|
| `tests/e2e/test_definition_run.py` | `agents.03` | przebieg widzi wyłącznie `allowed_tools` profilu; `403 wymagana-zgoda` |
| `tests/e2e/test_automation_schedule.py` | `agents.06` | dwie instancje schedulera → dokładnie jedno uruchomienie; zmiana czasu `Europe/Warsaw` |
| `tests/e2e/test_automation_event_trigger.py` | `agents.07` | `mail.message.received` → przebieg ≤ 5 s, deduplikacja, łańcuch, brak samowyzwolenia |
| `tests/e2e/test_automation_credit_limit.py` | `agents.08` | `monthly_credit_cap` → `skipped` / `credit_limit` i pauza bez wywołania `POST /runs`; plan nieaktywny |
| `tests/e2e/test_browser_contract.py`, `test_browser_channel_security.py` | `agents.10` | potwierdzenia, zakazy, K1–K10 |
| `tests/e2e/test_privacy.py` | `agents.13` | `stop-runs` przed usunięciem, idempotencja konsumenta `identity.account.deleted`, potwierdzenie `receipts/agents`, eksport |
| `tests/e2e/test_resource_deleted_event.py`, `tests/api/test_resource_access.py` | `agents.05` | kontrakt zasobów Workspace |
| `packages/agent-tools/tests/test_live_view.py` w `nexus-agent` przedsionka | `agents.15` | podgląd pod `/api/agent/v1/ext/agents/browser-live`, odrzucenie cudzego tokenu |
| Playwright `e2e/agents.spec.ts` + axe | `agents.09` | agent → automatyzacja → uruchomienie ręczne → wpis w historii; WCAG 2.2 AA |
| test dymny `deploy/dym.sh` | — | `/health/ready` = 200 na trzech jednostkach; `sum(nexus_agents_scheduler_leader) == 1`; cele Prometheus przedsionka (`architektura-agents.md` rozdz. 0.1) `up == 1` |

#### Produkcja wewnętrzna i budowa główna

| Element | Ustalenie |
|---|---|
| Rejestr artefaktów | artefakty z sumami SHA-256 w rejestrze `platforma`; zdarzenie o nowej wersji dla `nexus-home` |
| `components.lock.json` | PR do `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`) (nazwa wspólna dla wszystkich składników, `architektura-nexus.md`; format `architektura-platforma.md` część W) z dwoma wpisami: `nexus-agents` (wersja `nexus_agents`, paczki interfejsu, jednostek) i `nexus-agents-agent-tools` (wersja koła instalowanego w `nexus-agent`, zgodna z wersją `nexus-agent` w tym samym pliku); wpis pakietu narzędzi zmienia się tylko razem z testem integracyjnym `agents.15` na przedsionku `nexus-agent` |
| Flagi włączenia | `NEXUS_AGENTS_SCHEDULER_ENABLED=false` do zakończenia `agents.08`; `NEXUS_AGENTS_BROWSER_CHANNEL_ENABLED=false` do U11 (klucz urządzenia, D22) |
| Migracje | wydanie N wyłącznie rozszerzające (expand: nowe tabele, kolumny `NULL`, indeksy `CONCURRENTLY`); usuwanie kolumn i zaostrzanie ograniczeń (contract) najwcześniej w wydaniu N+1, gdy N−1 nie jest już celem cofnięcia; test `tests/migration/test_expand_only.py` odrzuca `DROP` w migracjach wydania |

#### Cofnięcie

| Element | Ustalenie |
|---|---|
| Mechanizm | `deploy/wydania/cofnij.sh` (wzorzec z `nexus-ai`): przełączenie dowiązania `biezaca` na poprzednią wersję przez `rename` (atomowo), restart `danaco-nexus-agents`, `-scheduler`, `-triggers`, test dymny |
| Schemat | bez `alembic downgrade` — wersja N−1 działa na schemacie N dzięki regule expand/contract |
| Stan w toku | scheduler: nowa instancja przejmuje dzierżawę, `trigger_key` unikalny chroni przed podwójnym uruchomieniem; konsument wyzwalaczy: nie potwierdzone (`XACK`) wpisy grup `agents.triggers` i `agents.events` przetwarzane ponownie, deduplikacja po `id`; kanały urządzeń zamykane kodem 1012, klient Nexus One łączy się ponownie, aktywne zadanie przechodzi w `paused` / `device_offline` na ≤ 5 min |
| Pakiet narzędzi | cofnięcie `nexus_agents_agent_tools` = cofnięcie wpisu w `components.lock.json` i ponowna instalacja w `nexus-agent` (procedura `nexus-agent`, `architektura-agent-nexus.md`) |
| Kryterium czasu | od wywołania `cofnij.sh` do `/health/ready` = 200 na wszystkich trzech jednostkach poprzedniej wersji ≤ 60 s (test potoku w `agents.14`) |

### 2.3 Dane do migracji przekazywane do r10

| Źródło | Docelowo | Uwagi |
|---|---|---|
| `nexus-ai` PostgreSQL, tabela `agenci_uzytkownika` | `agents.agent_definitions` + `agents.agent_versions` | `owner_id` → `user_id` przez mapę kont (migracja z Nexusa 1.0 — poza planem 2.0); tylko konta z planem Premium po migracji mają aktywne definicje, pozostałe `status=archived` (dostępne po zakupie) |
| projekty modułu Kod (`dane/app/kod/<nazwa>`) wskazywane w `projekt` | `workspace_project_id` | mapa nazw → identyfikatorów z `architektura-workspace.md` |
| przebiegi i rozmowy zleceń agentów | `nexus-agent` / `memory` (`architektura-agent-nexus.md`, `architektura-memory.md`) | `agents` nie przenosi historii przebiegów |

## 3. Repozytorium i potok wydań

Potok według `r11` (`architektura-platforma.md` część W): moduł `packages/agents` aplikacji `nexus-ai` przechodzi kontrolę jakości na serwerze profilem swojej części i wchodzi do wydania całej aplikacji `nexus-ai` (`architektura-nexus.md` rozstrzygnięcie 29); wersję aplikacji przypina `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`).

| Etap | Co się dzieje | Kryterium przejścia (maszynowe) |
|---|---|---|
| 1. Gałąź kroku w `nexus-ai/kod` (moduł `packages/agents`) | kontrola jakości na serwerze (`repozytorium/wydania/budowa/kontrola-kroku.sh`) → `nexus-wydania kontrola --profil premium`: lint, typy, testy jednostkowe i kontraktowe (`nexus-platform/pakiety`: problem+json, `X-Request-Id`, 404 dla cudzego zasobu, 402 `wymagany-premium` dla konta `free`), gitleaks, osv-scanner, Trivy, semgrep, kontrola schematów `app.manifest.json` i `extensions.json`, akcja `kontrola-obserwowalnosci` (r12), testy kontraktowe `izolacja`, `kody-odpowiedzi`, `prywatnosc` (r13) | `raport-kontroli.json` bez błędów; kontrola jakości czerwona blokuje scalenie |
| 2. Scalenie do `main` | scalenie lokalne do `main` w `nexus-ai/kod` po zielonej kontroli jakości wszystkich części aplikacji (`repozytorium/wydania/budowa/scal-krok.sh`, bez PR); budowa artefaktu całej aplikacji `nexus-ai` wersji `<RRRRMMDD>-<GGMMSS>-<commit 8 znaków>` z `manifest.json`, `MANIFEST.sha256`, SBOM; przesyłka `nexus-ai--<wersja>` do skrzynki przyjęć `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/incoming/` | przyjęcie podpisuje manifest; zdarzenie `platform.release.accepted` |
| 3. Przedsionek repozytorium | `nexus-platform uslugi zainstaluj` w środowisku `przedsionek` (`agents.przedsionek.danaco-nexus.pl`, porty 9455 / 9456), migracje rolą `nexus_agents_migrator`, test dymny `GET /health/ready` i logowanie kontem testowym (`GET /api/agents/v1/me` albo sondy z `smoke.probes`), E2E składnika z atrapami sąsiadów | `platform.release.staged` z wynikiem dymu; E2E zielone |
| 4. Produkcja wewnętrzna | `nexus-wydania promuj` do kanału `wewnetrzna` rejestru (`/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/ai/versions/<wersja>/files`), obserwacja po promocji | `platform.release.promoted`; potok aktualizuje wpis aplikacji w zamku ekosystemu |
| 5. Aplikacja w budowie głównej | potok zmienia wpis aplikacji `nexus-ai` w `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`); `nexus-wydania ekosystem sprawdz` weryfikuje zamek, kontrakty, `registry/apps.json` i `registry/extensions.json`; potem złożenie ekosystemu i przedsionek ekosystemu (`test.danaco-nexus.pl`, E2E przekrojowe), potem promocja publiczna | `platform.ecosystem.staged`, E2E przekrojowe zielone; `platform.ecosystem.promoted` |
| Cofnięcie | składnik: przełączenie dowiązania `aplikacja/srodowiska/<srod>/agents/biezaca` na poprzednią wersję z rejestru (`platform.component.rolled_back`); ekosystem: poprzednia wersja zamka (`platform.ecosystem.rolled_back`); migracje wyłącznie addytywne w obrębie jednego wydania | czas cofnięcia < 2 min, test dymny zielony po cofnięciu |

Szczegóły artefaktów, testów E2E kontroli jakości i cofnięcia właściwe dla składnika podaje rozdział „Kroki wykonawcze” (podrozdziały o wydaniu).

Wartości z rejestru składników `nexus-platform/uslugi/skladniki.json` według `architektura-nexus.md` rozdz. 8.2–8.3 i rozstrzygnięć wiążących 11 i 12; pozycja w rejestrze `n` = 25. Blok portów `9200 + 10·n` = 9450–9459: produkcja `+0` (HTTP) i `+1` (port wewnętrzny z `/metrics`), przedsionek składnika `+5` / `+6`, przedsionek ekosystemu (`test`) `+7` / `+8`.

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
| Sekrety | `/etc/danaco/nexus-home/<srodowisko>/agents/secrets/` (pliki 0600), do procesu przez `LoadCredential` |
| Inne zasoby | — |

| Jednostka | Rola | HTTP / wewn. (produkcja) | Metryki (produkcja) | HTTP / wewn. (przedsionek ekosystemu) | Metryki (przedsionek ekosystemu) | HTTP / wewn. (przedsionek składnika) | Metryki (przedsionek składnika) |
|---|---|---|---|---|---|---|---|
| `danaco-nexus-agents` | API i BFF definicji, wersji, automatyzacji, zadań przeglądarki; kanał WebSocket urządzeń; trasy wewnętrzne | 9450 / 9451 | 9451 | 9457 / 9458 | 9458 | 9455 / 9456 | 9456 |
| `danaco-nexus-agents-scheduler` | harmonogram automatyzacji (jedna aktywna instancja z dzierżawą) | — | 9453 | — | z puli 9460–9499 | — | z puli 9460–9499 |
| `danaco-nexus-agents-triggers` | konsument szyny (`solutions/04-r04.md`), wyzwalacze zdarzeniowe, wysyłka `event_outbox`, konsumenci `identity.*` | — | 9454 | — | z puli 9460–9499 | — | z puli 9460–9499 |

Jednostki przedsionka ekosystemu mają przyrostek `-test`, przedsionka składnika `-przedsionek`; każda jednostka ma `OnFailure=danaco-powiadom@%n.service` i limity z rejestru.

## 4. Wkład do planu głównego i zależności między składnikami

| Składnik | Łączny nakład (osobodni) | Kroki na ścieżce krytycznej | Kamień milowy „składnik na produkcji wewnętrznej” | Zależności wejściowe |
|---|---|---|---|---|
| `agents` (`nexus-agents`) | 58,5 (w tym dopłata r12 z `r12.31` — 0,5 w `agents.13`, D27; + 12 po stronie `one` za łatkę wykonawcy F16, do planu `one`) | agents.01 → .02 → .03 → .06 → .07 → .08 → .09 → .14 (32 osobodnie); równolegle .10 → .13 (prywatność) i .15 (pakiet przeglądarki serwerowej, musi zdążyć przed wygaszeniem modułów w `nexus-ai`); gałąź przeglądarki Nexus One agents.10 → .11 poza ścieżką krytyczną pierwszego wydania | **Nexus Agents na produkcji wewnętrznej** (po `agents.14`): definicje z wersjami, katalog systemowy, agenci organizacji, automatyzacje harmonogramowe i zdarzeniowe z limitami kredytów, kontrakt prywatności i pakiet przeglądarki serwerowej; artefakt w rejestrze `platforma`, wpis w `components.lock.json`, kontrola jakości E2E przedsionka zielona, scheduler włączony. **Drugi etap — agent przeglądarki Nexus One na produkcji wewnętrznej** (po `agents.11`, zależny od F16 i U11): kanał urządzenia włączony flagą po akceptacji ADR F16 | fundament: `tozsamosc` (JWKS, odbiorca `nexus-agents`, zakresy, wymiana tokenu, organizacje, urządzenia z kluczem, `identity.device.revoked` — U9–U11), `platnosci` (saldo, zużycie, `billing.entitlements.changed`, `billing.credits.low`), `platforma` (potok `architektura-platforma.md` część W, `nexus_security.audit`), `home` (eksport, `components.lock.json`, E2E usunięcia konta), `design` (powłoka); procedura usunięcia konta w `tozsamosc` (A.8, `deletion_consumers`); aplikacje Free: szyna r04, `mail` (pierwsze zdarzenie wyzwalające), `one` (F16, klucz urządzenia), `cloud` (zapis wyników), r07 (powiadomienia); usługi Premium: `agent-nexus` (U1–U5: pola przebiegu, `/profiles`, `POST /api/agent/v1/internal/runs`, wpis nr 72 `browser_device_action`, punkty wejścia `nexus_agent.tools` i `nexus_agent.routers` z prefiksem `/api/agent/v1/ext/agents/`, tryb `site`), `memory` (zgody, `403 wymagana-zgoda`), `workspace` (projekty, role, `…/access`, U8), `solutions/13-r13.md` (U12–U14) |

## 5. Wymagania obserwowalności i bezpieczeństwa w krokach składnika (`solutions/12-r12.md`, `solutions/13-r13.md`)

Reguła odliczania nakładu (polecenie właściciela 2026-10-04: piaskownica, obserwowalność i bezpieczeństwo liczone raz): do planu głównego wchodzi nakład kroków tego planu; kroki r12 i r13 przypisane do składnika są dla nich kryteriami odbioru, a do nakładu dolicza się wyłącznie „dopłatę r12” i „nakład netto r13” wskazane poniżej.

### 5.1 Obserwowalność (r12)

### 5.2 Kroki w repozytoriach składników (`solutions/12-r12.md`)

| Krok | Składnik | Zakres szczególny | Zależności | Kryterium szczegółowe | Nakład |
|---|---|---|---|---|---|
| `r12.31` | `agents` | `danaco-nexus-agents` (9451) + `danaco-nexus-agents-scheduler` (9453: `scheduler_leader`, takt) + `danaco-nexus-agents-triggers` (9454: konsument); SLO wyzwalaczy; alerty `AgentsSchedulerLeader`, `AgentsTriggerLate`; rozbieżności R5, R6, R10 (R8 usunięta) | `r12.02`, `r12.14`; wykonanie w kroku `agents.13` | dwie instancje schedulera na przedsionku → `sum(nexus_agents_scheduler_leader) == 1`; zatrzymanie obu → alert w teście `promtool`; `danaco-nexus-agents-kontrola.timer` co 5 min | 2,5 |

### 5.3 Reguła odliczania nakładu (pokrycie z planami `architektura-agent-nexus.md`–`architektura-video.md`) (`solutions/12-r12.md`)

| Krok r12 | Nakład r12 | Krok planu składnika (wiersz) | Nakład planu składnika | Dopłata r12 | Uzasadnienie dopłaty |
|---|---|---|---|---|---|
| `r12.31` | 2,5 | `agents.13` (`architektura-agents.md`) | 4,5 | 0 | — (zakres r12 mieści się w kroku; kryteria dopisywane) |


### 5.4 Bezpieczeństwo i RODO (r13)

### 5.5 Reguła odliczania nakładu (`solutions/13-r13.md`)

| Krok r13 | Nakład przed odliczeniem | Krok realizujący (nakład w planie składnika) | Co jest tylko kryterium | Nakład netto r13 (do planu głównego) |
|---|---|---|---|---|
| r13.13 | 22 | `agent-nexus.03` (5), `.05` (3), `.12` (5), `.13` (7), `.27` (3); `ai.12` (3); `memory.10` (5), `memory.11`; `workspace.03`, `workspace.18`; `agents.13` (4,5); kroki bezpieczeństwa i retencji `builder`, `studio`, `video`, `audio` (`architektura-builder.md`–`architektura-audio.md`) | naprawy `§2.2`, `§4.5`–`§4.7`, `§4.10`–`§4.14`, `§4.17`, `§4.19`, `§5.1`, `§5.3`, `§5.5`; 404/402; testy izolacji każdego składnika; retencja; trasa `stop-runs`, konsument `identity.account.deleted` | 4,5 — dostosowanie 9 usług do zmian z 9.5 (wyzwalacz z `nexus-identity`, lista odbiorców `deletion_consumers` (`clients/deletion-consumers.json`), manifest części eksportu, testy kontraktowe `prywatnosc`; 0,5 na usługę) |
| r13.17 | 3 | `agent-nexus.13` (7: korpus konektorów ≥ 50 prób, 0 działań poza `agent.interactions` (`kind='approval'`)), `agent-nexus.26` (4: `agent.interactions` (`kind='approval'`), zatwierdzanie, korpus w kryterium), `agents.10` (7: korpus rozszerzony o 20 stron, `architektura-agents.md` K5) | korpus konektorów, stron i zatwierdzanie | 1 — wspólny korpus `nexus-platform/testy-kontraktowe/wstrzykniecia/` (format próby, ≥ 15 prób przez zdarzenia wyzwalaczy automatyzacji `agents.07`) używany przez oba repozytoria |

### 5.6 Kroki wdrożenia r13 (`solutions/13-r13.md`)

| Krok | Składnik | Opis | Zależności | Kryterium ukończenia (maszynowe) | Nakład |
|---|---|---|---|---|---|
| r13.17 | `agent-nexus`, `agents` | wspólny korpus wstrzyknięć `nexus-platform/testy-kontraktowe/wstrzykniecia/` (konektory, strony, zdarzenia wyzwalaczy automatyzacji); działania nieodwracalne wyłącznie przez `agent.interactions` (`kind='approval'`) z zatwierdzeniem (`architektura-agent-nexus.md` D30) — kryterium `agent-nexus.13`, `.26`, `agents.07`, `agents.10` | `agent-nexus.13`, `.26`, `agents.07`, `agents.10` | 0 działań bez zatwierdzenia w korpusie (≥ 50 prób, w tym ≥ 15 przez zdarzenia i strony); w korpusie 0 wierszy `agent.interactions` (`kind='approval'`) ze stanem `done` bez `decided_at` | 1 |
| r13.19 | `home`, `agent-nexus`, `ai`, `agents`, `audio` | obowiązek informacyjny (rozdz. 11 pkt 1–10): rejestr `home.consents`, dialogi pierwszego użycia (agent, przeglądarka, klon głosu), `GET /api/home/v1/legal/{dokument}` | r13.20 | `premium-informacja.spec.ts` zielony; test: pierwsze zadanie przeglądarki bez wpisu `browser-agent-info` → dialog | 4 |
| r13.26 | `agents` | kanał przeglądarki: `aud=nexus-agents`, token powiązany z kluczem urządzenia, wpisy `browser_step.*`; testy potwierdzeń — kryterium `agents.10` | `agents.10`, `tozsamosc` (klucze urządzeń) | test: token z innym `aud` → zamknięcie 4403; potwierdzenie klasy 1 → wpis `audit_log` z `step_hash` | 1 |

### 5.7 Wkład na składnik (`solutions/13-r13.md`)

| Składnik | Nakład netto r13 (osobodni) | Kroki r13 na ścieżce krytycznej | Kamień milowy | Zależności wejściowe |
|---|---|---|---|---|
| `agents` | 3 (r13.13 0,5, r13.17 0,5, r13.19 0,5, r13.22 0,5, r13.26 1) | r13.26 | kanał przeglądarki z `aud=nexus-agents` i wpisami `browser_step.*` | `architektura-agents.md` `agents.10` |

