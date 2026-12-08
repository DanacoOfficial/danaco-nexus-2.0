<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/0012-observability.md -->
<!-- Responsibility:   Documents 0012-observability.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Obserwowalność ekosystemu Nexus

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Temat | Dzienniki, metryki, ślady, kontrola gotowości (`doctor`), pulpity, SLO, alerty i powiadomienia dla 26 składników |
| Warstwa | wszystkie warstwy; część wspólna w `nexus-platform` (`platforma`) i `nexus-home` (`doctor --ekosystem`) |
| Podstawa | `docs/architecture/product-vision.md`; `docs/architecture/overview.md`, rozdział „Rozstrzygnięcia wiążące (2026-10-04)” (w szczególności rozstrzygnięcia „Kontrola stanu i metryki” i „Porty”), załącznik „Kontrakty wspólne — treść pełna” (podrozdziały „`X-Request-Id`”, „Kontrola stanu, metryki i trasy operacyjne”, „Koperta zdarzeń i publikacja”, „Konwencja środowisk”), załącznik „Porty, konta i bazy 26 składników”; `docs/architecture/platform.md` (rozdziały „Usługi wspólne (w posiadaniu `platforma`)” i „Kontrakt gotowości i kontrole `doctor`”, część „Potok repozytoriów i wydań, budowa główna” — kontrola jakości); architektury 26 składników (rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” — porty i procesy); kod: `nexus-ai/backend/nexus/doctor.py`, `kontrole/`, `logging_setup.py`; `nexus-mail-infra/compose/observability/*`, ADR-0027 Nexus Mail; `nexus-one-1/nexus-infra/update-server` |
| Data | 2026-10-04 |
| Hierarchia przy sprzeczności | `docs/architecture/product-vision.md` — rozstrzygnięcia wiążące — `docs/architecture/overview.md` — ten dokument — architektury składników |
| Nakład | 89,5 osd kroków od „Warunek wejścia: naprawy audytu 06” do kroku obserwowalności składnika `platforma` (panel operatora); do planu głównego wchodzi 67 osd netto (rozdział „Podsumowanie nakładu”, plan wykonawczy `overview` (poza repozytorium), rozdział „Tematy przekrojowe (liczone raz, poza sumami składników)”) |

Dokument jest rozwiązaniem gotowym do wdrożenia. Wartości wspólne (porty, środowiska, nagłówki, koperta zdarzeń) pochodzą z rozstrzygnięć wiążących; architektura każdego składnika powtarza wiersze tego standardu w rozdziale „Obserwowalność”.

## Spis treści

1. Stan wyjściowy
2. Podział odpowiedzialności
3. Rejestr składników, procesów, typów i portów metryk
4. Dzienniki
5. Metryki obowiązkowe
6. Ślady OpenTelemetry
7. `doctor` — kontrola gotowości
8. Pulpity Grafany
9. SLO
10. Alerty
11. Powiadomienia o awariach
12. Uruchomienie zaplecza
- Kroki wdrożenia, kryteria i nakład
- Rejestr decyzji

---

## 1. Stan wyjściowy (fakty z kodu)

| Obszar | Nexus AI (kod Nexusa AI 1.0) | Nexus Mail (`nexus-mail-infra`, ADR-0027) | Nexus One (`nexus-one-1`) |
|---|---|---|---|
| Dzienniki | tekst `asctime \| level \| name \| message` (`logging_setup.py:22`), konsola — journald i plik z rotacją 5 × 10 MB; maskowanie adresów e-mail (`FormatBezAdresow`, `maskuj_adres` — `j***@firma.pl`) i tokenów w adresach (`FiltrTokenowWAdresach`: `code`, `id_token_hint`, `refresh_token`, `access_token`, `token`) | logi JSON kontenerów zbierane przez Alloy (`config.alloy`: `discovery.docker` — `loki.process "json"` — Loki); zasada ADR-0027: bez treści wiadomości i danych osobowych | brak wspólnego formatu (odczyt ograniczony do `telemetry.ts` i serwera aktualizacji) |
| Korelacja | brak `request_id` w żądaniach HTTP; `request_id` istnieje tylko w kanale pulpitu (`pulpit.py:52,329`, `uuid4().hex`); `run_id` istnieje (tabela `runs`, `run_events`, zmienna `DANACO_NEXUS_2_RUN_ID` dla serwera MCP — `doctor.py:576`) | W3C Trace Context przez instrumentację HTTP (ADR-0027, „Konsekwencje”) | — |
| Metryki | brak eksportu Prometheus | Prometheus 3.7.3 (retencja 30 dni), blackbox 0.27.0, zbieranie Stalwarta (`/metrics/prometheus`) i Caddy (`:2019`) | serwer aktualizacji: `GET /metrics` z licznikami `nexus_update_requests_total`, `nexus_update_offers_total`, `nexus_update_noupdate_total`, `nexus_update_bad_requests_total` (`handler.go:190–197`); `GET /health/live`, `GET /health/ready` (`nexus-infra/README.md:53`) |
| Ślady | brak | `telemetry.ts` w usługach Node, ładowany `node --import`, wybrane instrumentacje (HTTP, Express, PostgreSQL, ioredis), pomijane `/health*`, wyłączony bez `OTEL_EXPORTER_OTLP_ENDPOINT`; Tempo 2.9.0, 7 dni | `nexus-account/service/src/telemetry.ts`: `NodeSDK` z automatyczną instrumentacją całości (bez `fs`), ślady i metryki OTLP/HTTP — wariant odrzucony w ADR-0027 |
| Alerty | brak reguł; `OnFailure=danaco-powiadom@%n.service` w szablonach usług; kontrola cykliczna co 5 min (`kontrola`, `doctor --cykliczny`, kod 1 — powiadomienie) | `alerts.yml`: `ServiceDown` (2 min), `MailPortDown` (2 min), `CertificateExpiresSoon` (< 14 dni), `ScrapeFailing` (5 min), `SlowHealth` (> 2 s przez 10 min); brak Alertmanagera | — |
| Gotowość | `nexus-cli doctor` (`doctor.py`): 20 kontroli wbudowanych + moduły `nexus.kontrole` odkrywane przez `pkgutil`, rodzaje `lekka`/`ciezka`/`online`, kolejność co 10, wyjątek kontroli = wynik „kontrola przerwana”; wynik tekstowy (`OK`/`UWAGA`/`BŁĄD`), kod wyjścia 1 przy błędzie; `GET /api/health` — `{"status":"ok","version"}`; test dymny wydania `deploy/wydania/dym.sh` | `/health/live` i punkt gotowości Stalwarta | `/health/live`, `/health/ready` |
| Pulpity | brak | `grafana/dashboards/nexus-mail.json` jako kod | — |
| Powiadomienia | `danaco-powiadom@.service` — `danaco-powiadom` — `sendmail` (msmtp) — konto `noreply@danaco-nexus.pl` w Stalwarcie — alias `root` w `/etc/aliases`; najwyżej 1 wiadomość na jednostkę na godzinę (`POWIADOMIENIA.md`) | — | — |

Ustalenia audytu 06 wiążące dla tego rozwiązania (`AUDYT.md:113–120,161,182–185`; `PLAN-NAPRAWY.md:28–31,40`): kontrola cykliczna nie jest zainstalowana na serwerze (timer `not-found`), więc dziś nie ma żadnych powiadomień z `doctor`; Stalwart upada bez alarmu; LanguageTool przy planowym restarcie daje fałszywe powiadomienie (brak `SuccessExitStatus=143`); kolejka usuwania danych Sync nie jest widoczna w `doctor`. Te naprawy są kryterium wejścia kroku „Warunek wejścia: naprawy audytu 06” (rozdział „Kroki wdrożenia, kryteria i nakład”), nie są tu powtarzane.

## 2. Podział odpowiedzialności

| Element | `nexus-platform` (część wspólna) | Każde repozytorium składowe |
|---|---|---|
| Biblioteki | moduł `observability` pakietów kontraktowych `nexus-api-contracts` (Python) i `@nexus/api-contracts` (Node) oraz moduł Go `nexus-platform/pakiety/observability-go` (serwer aktualizacji Nexus One, `nexus-password-breach`): format dzienników, `X-Request-Id`, rejestr metryk z prefiksem, metryki zdarzeń (outbox, konsument — wspólnie z biblioteką szyny `events-*`), OpenTelemetry, szkielet `doctor` | używa biblioteki; nie pisze własnego formatera ani własnego eksportera |
| Zaplecze | Prometheus, Alertmanager, blackbox_exporter, node_exporter (kolektor plików tekstowych), Loki, Alloy, Tempo, Grafana — jednostki systemd `danaco-nexus-obs-*` na Nexus 1.0, porty 13000–13009 na `127.0.0.1` (rozdział „Uruchomienie zaplecza”, `docs/architecture/platform.md`, rozdział „Usługi wspólne (w posiadaniu `platforma`)”) | — |
| Rejestr składników | jeden rejestr `nexus-platform/uslugi/skladniki.json` (`docs/architecture/platform.md`, decyzja „Jeden rejestr `uslugi/skladniki.json` źródłem nazw, portów, kont, baz, ACL, hostów i tras, limitów i sekretów”): procesy z typami i portami metryk, adresy zdrowia, adresat alertów, interwały zadań cyklicznych; generator `nexus-platform/obserwowalnosc/generuj.py` tworzy `prometheus.yml` (zbieranie i sondy) | wpis procesów w rejestrze przez PR do `nexus-platform` przy pierwszym wydaniu |
| Reguły | reguły wspólne (sondy, `up`, dysk, certyfikaty, SLO burn rate, `doctor`, outbox i konsumenci), szablony reguł na typ procesu | `observability/alerts.yml` (reguły własne) i `observability/slo.yml` (cele) w repozytorium; artefakt wydania je zawiera, `nexus-platform` je ładuje |
| Pulpity | pulpity przekrojowe: ekosystem, SLO, infrastruktura serwera, kolejki i szyna zdarzeń, `doctor`, budowa główna | `observability/dashboard.json` (pulpit składnika z panelami obowiązkowymi z rozdziału „Pulpity Grafany”) |
| `doctor` | szkielet (wzorzec `nexus/kontrole/__init__.py` + `doctor.py:run_checks`), schemat JSON wyniku `nexus-platform/obserwowalnosc/doctor.schema.json`, kontrole wspólne (baza, Valkey, dysk, zgodność jednostek z rejestrem, integralność wydania); `doctor` platformy (krok „`doctor/`” planu `platforma`) i ekosystemu w `nexus-home` | kontrole własne w `<pakiet>/kontrole/`, polecenie `doctor` w CLI repozytorium |
| Powiadomienia | Alertmanager — `danaco-powiadom@` (tryb alertu), raport zbiorczy ostrzeżeń raz na dobę, sonda zewnętrzna | `OnFailure=danaco-powiadom@%n.service` w każdej jednostce, `SuccessExitStatus` dla procesów kończących się sygnałem |
| Kontrola jakości (rozstrzygnięcie „Potok repozytoriów i wydań”) | akcja CI `kontrola-obserwowalnosci`: `promtool check rules`, `promtool test rules`, `promtool check metrics` na zrzucie `/metrics`, walidacja `doctor --json` schematem, test pól dziennika, test nazw metryk względem rejestru | uruchamia akcję w swoim potoku; bez zielonej akcji brak promocji na przedsionek |

## 3. Rejestr składników, procesów, typów i portów metryk

Typy procesów (zestaw obowiązkowy metryk w rozdziale „Metryki obowiązkowe”): **API** (proces HTTP), **worker** (proces kolejki lub zadań cyklicznych), **zdarzenia** (proces albo część procesu z outboxem lub konsumentem szyny zdarzeń (rozstrzygnięcie „Wspólne dane i synchronizacja”); typ łączy się z API lub workerem), **agent** (przebiegi modelu i narzędzia), **hosting** (serwowanie treści klientów po nagłówku `Host`), **scheduler** (zegar z dzierżawą jednej aktywnej instancji), **modele w procesie** (proces API z modelami ML w pamięci), **poczta** (SMTP/IMAP/JMAP), **przeglądarka** (serwer Sync, serwer aktualizacji, budowa klienta), **statyczny** (paczka lub witryna bez procesu własnego — tylko sondy i metryki budowy), **wsadowy** (zadanie jednorazowe; metryki przez kolektor plików tekstowych node_exportera).

Port metryk (rozstrzygnięcie „Kontrola stanu i metryki”, `docs/architecture/overview.md`, podrozdział „Kontrola stanu, metryki i trasy operacyjne” oraz załącznik „Porty, konta i bazy 26 składników”): `/metrics` na porcie wewnętrznym `+1` procesu głównego; procesy dodatkowe — na swoim porcie wewnętrznym `+3` (albo `+4` przy trzecim porcie: `mail`, `workspace`, `builder`, `agents`); nasłuch `127.0.0.1` (oraz adres sieci prywatnej, gdy składnik stanie na innym serwerze — rozstrzygnięcie „Potok repozytoriów i wydań”), bez uwierzytelnienia, poza Caddy, zablokowany dla kont runnerów. Przedsionek składnika: `+6`, przedsionek ekosystemu `test`: `+8`; procesy dodatkowe przedsionków — z puli 9460–9499 przydzielanej w `uslugi/skladniki.json`. Procesy bez własnego portu (na przykład proces roboczy `nexus-identity`, `danaco-nexus-home-events`) wystawiają metryki w trybie wieloprocesowym biblioteki klienta przez port wewnętrzny procesu głównego; instancje tej samej jednostki rozróżnia etykieta `instance`.

| `n` | Id | Repozytorium | Prefiks metryk | Procesy (jednostka) — typ — port metryk produkcji | Pulpit |
|---|---|---|---|---|---|
| 0 | `home` | `nexus-home` | `nexus_home_` | `danaco-nexus-home` — API — 9201; `danaco-nexus-home-events` — zdarzenia (tryb wieloprocesowy, 9201); `danaco-nexus-home-notifier@1`, `@2` — zdarzenia + worker — 9202, 9203; budowa główna — wsadowy (plik tekstowy) | Nexus Home + budowa ekosystemu |
| 1 | `tozsamosc` | `nexus-identity` | `nexus_identity_` | `danaco-nexus-identity` — API — 9211; proces roboczy (outbox, ponawianie usunięć) — worker + zdarzenia (tryb wieloprocesowy, 9211) | Tożsamość |
| 2 | `platforma` | `nexus-platform` | `nexus_platform_` | `danaco-nexus-platform` (panel operatora) — API — 9221; `danaco-nexus-platform-support` — API — 9223; wydania, `doctor` ekosystemu, migracje — wsadowy | Platforma i wydania |
| 3 | `platnosci` | `nexus-billing` | `nexus_billing_` | `danaco-nexus-billing` — API — 9231; `danaco-nexus-billing-webhooks` (webhooki Stripe, ponawianie, wygaszanie rezerwacji, outbox) — API + worker + zdarzenia — 9232 | Płatności |
| 4 | `design` | `nexus-design` | `nexus_design_` | statyczny, bez portu | — (panel w pulpicie budowy) |
| 5 | `witryna` | `nexus-website` | `nexus_website_` | statyczny, bez portu (sondy, metryki Caddy) | Witryna |
| 6 | `migracja` | `nexus-platform/migracje` | `nexus_migration_` | wsadowy, bez portu | Migracja (na czas rozstrzygnięcia „Start bez migracji danych z Nexusa 1.0”) |
| 7 | `mail` | `nexus-mail` | `nexus_mail_` | Stalwart — poczta (metryki natywne Stalwarta przez jego port HTTP 9272); `control-plane` — API + worker + zdarzenia — 9271; webmail i BFF — API — 9274 | Poczta |
| 8 | `one` | `nexus-one` | `nexus_one_` | `danaco-nexus-one-sync` — API — 9281; serwer aktualizacji — przeglądarka — 9283; budowa Chromium — wsadowy | Nexus One |
| 9 | `cloud` | `nexus-cloud` | `nexus_cloud_` | API — 9291; Nextcloud (FrankenPHP, 9292) i jego cron — worker (`last_success` z pliku tekstowego) | Cloud |
| 10 | `photos` | `nexus-photos` | `nexus_photos_` | API z kolejką miniatur w procesie — API + worker — 9301 | Photos |
| 11 | `calendar` | `nexus-calendar` | `nexus_calendar_` | `api` — API — 9311; `worker` (przypomnienia, `changes-feed`) — worker + zdarzenia — 9313 | Calendar |
| 12 | `contacts` | `nexus-contacts` | `nexus_contacts_` | `api` — API — 9321; `worker` — worker + zdarzenia — 9323 | Contacts |
| 13 | `password` | `nexus-password` | `nexus_password_` | API — 9331; `nexus-password-breach` (Go) — API — 9332 | Password |
| 14 | `wallet` | `nexus-wallet` | `nexus_wallet_` | API — 9341 | Wallet |
| 15 | `chat` | `nexus-chat` | `nexus_chat_` | instancje `@1`, `@2` (API, BFF, WebSocket) — API — 9351, 9353 | Chat |
| 16 | `search` | `nexus-search` | `nexus_search_` | `danaco-nexus-search` — API — 9361; `danaco-nexus-search-indexer` — worker + zdarzenia — 9362 | Search |
| 17 | `agent-nexus` | `nexus-agent` | `nexus_agent_` | `danaco-nexus-agent` — API — 9371; `danaco-nexus-agent-worker` — agent + worker + zdarzenia (`agent.event_outbox`) — 9373; serwer narzędzi MCP i procesy w piaskownicy — bez portu, metryki zbiera worker | Agent Nexus |
| 18 | `ai` | `nexus-ai` | `nexus_ai_` | `danaco-nexus-ai` — API — 9381 | Nexus AI |
| 19 | `memory` | `nexus-memory` | `nexus_memory_` | `danaco-nexus-memory` — API — 9391; `danaco-nexus-memory-worker` (indeksowanie, czyszczenie po cofnięciu zgody, eksport, cykl życia) — worker + zdarzenia — 9393 | Memory |
| 20 | `workspace` | `nexus-workspace` | `nexus_workspace_` | `danaco-nexus-workspace` — API — 9401; `danaco-nexus-workspace-events` — zdarzenia — 9403; `danaco-nexus-workspace-terminal` (WebSocket terminala, PTY w pamięci) — API (WebSocket) — 9404; jednostki przejściowe poleceń i klonów — bez portu | Workspace |
| 21 | `builder` | `nexus-builder` | `nexus_builder_` | `danaco-nexus-builder` — API — 9411; `danaco-nexus-builder-worker` (domeny, certyfikaty, instancje, zużycie, magazyn) — worker + zdarzenia — 9413; `danaco-nexus-builder-hosting` — hosting — 9414; `danaco-nexus-builder-instance@<id>` — bez portu, stan zbiorczo z workera (decyzja „Instancje klientów Buildera nie mają portu metryk ani instrumentacji kodu”) | Builder |
| 22 | `studio` | `nexus-studio` | `nexus_studio_` | `danaco-nexus-studio` — API — 9421; rendery w kolejce `nexus-agent` (`kind=program`, `job_type=studio.<operacja>`) | Studio |
| 23 | `video` | `nexus-video` | `nexus_video_` | `danaco-nexus-video` — API + zdarzenia (`event_outbox` w procesie API) — 9431; rendery w kolejce `nexus-agent` | Video |
| 24 | `audio` | `nexus-audio` | `nexus_audio_` | `danaco-nexus-audio` — API + modele w procesie (piper-tts, faster-whisper) + zdarzenia — 9441; transkrypcja plików i synteza długa w kolejce `nexus-agent` | Audio |
| 25 | `agents` | `nexus-agents` | `nexus_agents_` | `danaco-nexus-agents` — API — 9451; `danaco-nexus-agents-scheduler` — scheduler — 9453; `danaco-nexus-agents-triggers` — zdarzenia (grupy `agents.triggers`, `agents.events`) — 9454 | Agents |

Prefiks powstaje z identyfikatora kodu składnika (`docs/architecture/overview.md`, rozdział „Identyfikatory składników”: `identity`, `billing`, `platform`, `agent`…), czyli z nazwy repozytorium bez `nexus-` (rejestr decyzji, decyzja „Prefiks metryk z identyfikatora kodu składnika”); `migracja` ma prefiks `nexus_migration_`.

Usługi Premium mają procesy własne obok API (`memory`, `workspace`, `builder`, `agents`) albo trzymają w procesie API pracę wymagającą obserwacji (`audio` — modele, `video` i `audio` — outboxy). Ciężkie wykonanie (rendery `studio`, `video`, transkrypcja plików `audio`, budowy stron `builder`, programy serwera) idzie do `nexus-agent` jako zadania z zamkniętej listy `kind` (`agent_run`, `program`, `tool`, `vm_session` — `docs/architecture/agent-nexus.md`, rozdział „Rodzaje zadań — zamknięta lista `kind`”), a nazwa pracy usługi przechodzi jako `job_type`; metryki samego wykonania są więc w `nexus_agent_jobs_total{kind,job_type,source_service,status}`, `nexus_agent_job_duration_seconds{kind,job_type}` i `nexus_agent_heavy_runs_active`, a metryki domenowe zlecającej usługi (na przykład `nexus_studio_renders_total`, `nexus_video_render_start_seconds`) — w jej własnym prefiksie.

Nazwy jednostek: proces główny `danaco-nexus-<repo bez „nexus-”>`, procesy dodatkowe `danaco-nexus-<repo bez „nexus-”>-<proces>`, jednostka kontroli `danaco-nexus-<repo bez „nexus-”>-kontrola` (decyzja „Nazwy jednostek systemd”). Rejestr `uslugi/skladniki.json` przyjmuje wyłącznie te nazwy — wpis bez prefiksu `danaco-` odrzuca test generatora (krok „Sekcja obserwowalności w rejestrze `uslugi/skladniki.json`”).

## 4. Dzienniki

Format: jeden obiekt JSON w wierszu (JSON Lines), UTF-8, na standardowe wyjście; journald jest jedynym miejscem zapisu procesów systemd, Alloy czyta journald (`loki.source.journal`) i wysyła do Lokiego. Pliki z rotacją z `logging_setup.py` zostają tylko dla procesów spoza systemd (serwer MCP uruchamiany na zadanie — plik dobowy, `plik_dobowy()`).

| Pole | Typ | Obowiązkowe | Źródło | Uwagi |
|---|---|---|---|---|
| `ts` | tekst RFC 3339, UTC, milisekundy | zawsze | biblioteka | `2026-10-03T18:26:52.123Z` |
| `level` | `debug`/`info`/`warning`/`error`/`critical` | zawsze | biblioteka | `debug` wyłączony na produkcji |
| `service` | tekst | zawsze | konfiguracja | nazwa repozytorium, na przykład `nexus-agent`; równa `service.name` w OpenTelemetry |
| `process` | `api`/`worker`/`events`/`scheduler`/`hosting`/`cli`/`mcp`/`build` | zawsze | konfiguracja | rodzaj procesu w repozytorium (rozdział „Rejestr składników, procesów, typów i portów metryk”) |
| `srodowisko` | `produkcja`/`test`/`przedsionek` | zawsze | zmienna `DANACO_NEXUS_2_ENV` | `docs/architecture/overview.md`, podrozdział „Konwencja środowisk” |
| `version` | tekst | zawsze | artefakt wydania | `<data>-<godzina>-<commit>` jak katalogi `aplikacja/wersje` |
| `logger` | tekst | zawsze | biblioteka | nazwa modułu |
| `msg` | tekst | zawsze | kod | po polsku, bez danych osobowych |
| `event` | tekst `snake_case` | przy zdarzeniach domenowych i błędach | kod | stały kod do filtrowania i alertów, na przykład `run_failed`, `smtp_deferred` |
| `request_id` | UUID (RFC 9562, małe litery) | w kontekście żądania HTTP i obsługi zdarzenia z szyny | nagłówek `X-Request-Id` (`docs/architecture/overview.md`, podrozdział „`X-Request-Id`”) albo nowy UUID w zadaniu w tle; przy zdarzeniu — pole `request_id` koperty | |
| `run_id` | UUID | w kontekście przebiegu agenta lub zadania w tle | `runs.id` | także w serwerze MCP i piaskownicy (zmienna `DANACO_NEXUS_2_RUN_ID`) |
| `trace_id`, `span_id` | 32 i 16 znaków hex | gdy aktywny ślad | OpenTelemetry | Grafana łączy dziennik ze śladem w Tempo po `trace_id` |
| `user_id` | UUID konta Nexus Home | gdy znany | token OIDC (`sub`) | nigdy adres e-mail ani login |
| `org_id` | UUID | gdy znany | token | |
| `source_app` | id składnika | w wywołaniach między aplikacjami i przebiegach agenta | nagłówek `X-Nexus-Source-App`, pole przebiegu | |
| identyfikatory domenowe | UUID | gdy dotyczy | kod | dopuszczone pola z architektur: `task_id` (`agent-nexus`), `workspace_id` (`workspace`), `automation_run_id`, `browser_task_id` (`agents`), `site_id`, `instance_id` (`builder`), `render_id` (`studio`, `video`, `audio`); nazwy w `snake_case`, bez treści |
| `http.method`, `http.route`, `http.status`, `duration_ms` | tekst, szablon trasy, liczba, liczba | w dzienniku dostępu | biblioteka (middleware) | `http.route` jako szablon (`/api/agent/v1/runs/{run_id}`), nigdy pełny adres z parametrami |
| `error.type`, `error.stack` | tekst | przy `error`/`critical` | biblioteka | ślad wyjątku przez `slad_bez_adresow()` |

Zakazane w dziennikach (test kontroli jakości na próbkach dziennika z testów E2E, wzorzec z `logging_setup.py`): adresy e-mail niezamaskowane, treść wiadomości, treść promptów i odpowiedzi modelu, treść plików, hasła, tokeny i kody OIDC, klucze API, numery kart, parametry zapytań z poświadczeniami. Biblioteka przenosi `FormatBezAdresow`, `bez_adresow`, `slad_bez_adresow` i `FiltrTokenowWAdresach` z `nexus-ai/backend/nexus/logging_setup.py` do `nexus-api-contracts` (moduł `observability`) bez zmiany zachowania i dokłada serializację JSON.

Retencja: Loki 30 dni na produkcji, 7 dni w przedsionkach (`docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych”: dzienniki aplikacji 30 dni, serwera Caddy z IP 14 dni); journald według ustawień hosta. Dzienniki i dane telemetrii nie wchodzą do kopii zapasowych (rejestr decyzji, decyzja „Dane obserwowalności nie są objęte kopiami zapasowymi”).

**Nadawanie i przyjmowanie `request_id`:** według `docs/architecture/overview.md`, podrozdziału „`X-Request-Id`” załącznika „Kontrakty wspólne — treść pełna” — Caddy nadaje `X-Request-Id` (UUID) każdemu żądaniu z zewnątrz, wartość od klienta trafia wyłącznie do dziennika jako `X-Client-Request-Id`; usługa bez nagłówka (zadanie w tle) nadaje własny; wartość przechodzi bez zmiany w wywołaniach wewnętrznych, w kopercie zdarzenia i w każdym wpisie dziennika; odpowiedź zwraca ją w nagłówku i w polu `request_id` każdego problem+json, żeby zgłoszenie klienta (rozstrzygnięcie „Wsparcie i eksploatacja”) wskazywało wpis w dzienniku.

## 5. Metryki obowiązkowe

### 5.1 Zestaw na typ procesu

Wspólne dla każdego procesu z portem metryk: `nexus_<x>_build_info{version,commit,srodowisko,process}` = 1, metryki procesu i środowiska uruchomieniowego (`process_*`, `python_gc_*`, `nodejs_*`, `go_*` z bibliotek klienckich bez prefiksu), `nexus_<x>_dependency_up{dependency}` (0/1, wynik ostatniej lekkiej kontroli zależności z `/health/ready`).

Etykiety o ograniczonej liczności: zakazane `user_id`, `org_id`, `request_id`, `run_id`, `site_id`, `instance_id`, adresy, domeny klientów; dozwolone `route` (szablon), `method`, `status_class` (`2xx`…`5xx`) w metrykach HTTP, `status` wyłącznie w metrykach domenowych z zamkniętym słownikiem stanów (na przykład `jobs_total{status}`), `kind`, `mode`, `tool`, `source_service`, `source_app`, `owner_component`, `type` (typ zdarzenia), `app_type`, `reason`, `stage`. Etykiet z nazwą konta Claude ani z identyfikatorem klucza API nie ma — zużycie i limity wydatków na użytkownika i aplikację rozlicza `nexus-billing`, a metryki pokazują wskaźniki zbiorcze (rozdział „Metryki Agenta Nexus”).

| Typ | Metryka | Rodzaj | Etykiety | Cel |
|---|---|---|---|---|
| API | `nexus_<x>_http_requests_total` | counter | `method`, `route`, `status_class` | dostępność SLO, ruch |
| API | `nexus_<x>_http_request_duration_seconds` | histogram (kubełki 0,025; 0,05; 0,1; 0,25; 0,5; 1; 2,5; 5; 10) | `method`, `route` | opóźnienie SLO |
| API | `nexus_<x>_http_requests_in_flight` | gauge | — | nasycenie |
| API | `nexus_<x>_auth_failures_total` | counter | `reason` (`expired`, `invalid_signature`, `revoked`, `missing`) | ataki, błędy JWKS |
| API | `nexus_<x>_premium_denied_total` | counter | `service` | odpowiedzi 402 (rozstrzygnięcie „Model uprawnień Free/Premium”), lejek (rozstrzygnięcie „Cennik i lejek”) |
| API | `nexus_<x>_db_pool_connections` | gauge | `state` (`idle`, `used`) | nasycenie puli PostgreSQL |
| API (WebSocket/SSE) | `nexus_<x>_stream_connections` | gauge | `kind` (`sse`, `websocket`) | `chat`, `agent-nexus`, pulpit |
| worker | `nexus_<x>_jobs_total` | counter | `kind`, `status` (`succeeded`, `failed`, `cancelled`, `retried`) | skuteczność |
| worker | `nexus_<x>_job_duration_seconds` | histogram | `kind` | czas wykonania |
| worker | `nexus_<x>_queue_depth` | gauge | `kind`, `state` (`queued`, `running`) | zaległość |
| worker | `nexus_<x>_queue_oldest_age_seconds` | gauge | `kind` | odpowiednik kontroli `kolejka zadań` (`doctor.py:477`, próg 5 min) |
| worker | `nexus_<x>_workers` | gauge | `state` (`busy`, `capacity`) | nasycenie (`worker_concurrency`) |
| worker | `nexus_<x>_last_success_timestamp_seconds` | gauge | `kind` | zadania cykliczne (cron Nextcloud, ponawianie Stripe, usuwanie danych Sync, rewizja domen Buildera, czyszczenie Memory) |
| zdarzenia | `nexus_<x>_events_published_total` | counter | `type` | wysyłka z outboxu na szynę zdarzeń (rozstrzygnięcie „Wspólne dane i synchronizacja”; biblioteka, `publish_event`) |
| zdarzenia | `nexus_<x>_outbox_pending` | gauge | `outbox` (`event`, `usage`, …) | zaległość wysyłki; nazwa zgodna z `docs/architecture/workspace.md`, rozdział „Obserwowalność”, i `docs/architecture/video.md` i `docs/architecture/audio.md` |
| zdarzenia | `nexus_<x>_outbox_oldest_age_seconds` | gauge | `outbox` | najstarszy niewysłany wpis; podstawa alertu `EventOutboxStuck` |
| zdarzenia | `nexus_<x>_events_consumed_total` | counter | `type`, `result` (`ok`, `retried`, `dead`) | odbiór z grupy konsumentów (biblioteka, `consume_event`) |
| zdarzenia | `nexus_<x>_event_consumer_lag_seconds` | gauge | `type` | `now − time` (pole koperty) ostatnio przetworzonego; nazwa zgodna z `docs/architecture/workspace.md` |
| zdarzenia | `nexus_<x>_event_consumer_pending` | gauge | `group` | wpisy nieprzetworzone (`XPENDING`); w `agents` odpowiada `nexus_agents_trigger_consumer_pending` z `docs/architecture/agents.md` |
| hosting | `nexus_<x>_hosting_requests_total` | counter | `kind`, `status_class` | odpowiednik `http_requests_total` dla ruchu po nagłówku `Host` (bez etykiety domeny) |
| hosting | `nexus_<x>_hosting_request_duration_seconds` | histogram (0,01; 0,025; 0,05; 0,1; 0,2; 0,5; 1; 2,5) | `kind` | TTFB z serwera — SLO hostingu |
| scheduler | `nexus_<x>_scheduler_leader` | gauge 0/1 | — | dzierżawa (`pg_try_advisory_lock`): suma po instancjach = 1 |
| scheduler | `nexus_<x>_scheduler_due_backlog` | gauge | — | wyzwolenia zaległe |
| scheduler | `nexus_<x>_last_success_timestamp_seconds{kind="scheduler_tick"}` | gauge | `kind` | zegar żyje |
| modele w procesie | `nexus_<x>_model_loaded` | gauge 0/1 | `model` | gotowość dopiero po wczytaniu modeli; `/health/ready` = 503, dopóki któryś = 0 |
| modele w procesie | `nexus_<x>_inference_duration_seconds` | histogram | `model`, `operation` | opóźnienie inferencji w procesie (w `audio` — `speech_realtime_seconds`, `transcription_realtime_seconds`, rozdział „Metryki procesów usług Premium (zgodność z architekturami usług Premium)”) |
| agent | zestaw z rozdziału „Metryki Agenta Nexus” | — | — | tylko `nexus-agent` |
| poczta | metryki natywne Stalwarta z `/metrics/prometheus` (jak `nexus-mail-infra/compose/observability/prometheus.yml`, zadanie `stalwart`) mapowane regułami nagrywania na `nexus_mail_*`; nazwy źródłowe ustalane z wersji 0.16.24 przy kroku obserwowalności składnika `mail` | — | — | jedno źródło prawdy dla serwera poczty |
| poczta | `nexus_mail_smtp_outbound_total` | counter (reguła nagrywania) | `result` (`delivered`, `deferred`, `bounced`) | SLO wysyłki |
| poczta | `nexus_mail_smtp_queue_messages` | gauge (reguła nagrywania) | `state` | kolejka wychodząca |
| poczta | `nexus_mail_local_delivery_seconds` | histogram | — | czas przyjęcie — skrzynka (sonda pocztowa z kroku obserwowalności składnika `mail`) |
| poczta | `nexus_mail_probe_roundtrip_success` | gauge | `direction` (`inbound`, `outbound`) | sonda: wysłanie wiadomości testowej i odbiór przez JMAP co 10 min |
| poczta | sondy blackbox `smtp_banner` (25, 587), `tls_connect` (465, 993), `http_2xx` (punkt gotowości Stalwarta) | — | — | moduły z `nexus-mail-infra/compose/observability/blackbox.yml` bez zmian |
| przeglądarka | `nexus_one_update_requests_total`, `nexus_one_update_offers_total`, `nexus_one_update_noupdate_total`, `nexus_one_update_bad_requests_total` | counter | `channel`, `platform` | dziś `nexus_update_*` w `handler.go:190–197`; zmiana nazwy z okresem podwójnej emisji (decyzja „Liczniki serwera aktualizacji Nexus One zmieniają nazwy na `nexus_one_update_*`”) |
| przeglądarka | `nexus_one_sync_requests_total`, `nexus_one_sync_request_duration_seconds` | counter, histogram | `datatype`, `status_class` | serwer Sync (typ API z etykietą typu danych Chromium Sync) |
| przeglądarka | `nexus_one_sync_deletions_pending`, `nexus_one_sync_deletion_oldest_age_seconds` | gauge | — | kolejka usuwania danych Sync (`PLAN-NAPRAWY.md:28`) |
| przeglądarka | `nexus_one_build_duration_seconds`, `nexus_one_build_last_success_timestamp_seconds` | gauge (plik tekstowy) | `platform` (`linux`, `windows`, `android`) | budowa Chromium |
| statyczny | `nexus_<x>_build_last_success_timestamp_seconds`, `nexus_<x>_artifact_bytes` | gauge (plik tekstowy w CI) | — | `design`, `witryna`; witryna dodatkowo sondy blackbox i metryki Caddy |
| wsadowy | `nexus_<x>_job_last_success_timestamp_seconds`, `nexus_<x>_job_last_duration_seconds`, `nexus_<x>_job_last_exit_code` | gauge (plik tekstowy `<katalog Prometheus>/node-exporter/<repo>.prom` przez zapis atomowy) | `job` | `migracja`, budowa główna, `doctor` |
| `doctor` (każdy składnik) | `nexus_platform_doctor_check_ok` | gauge (plik tekstowy) | `component`, `check`, `kind`, `srodowisko` | 1/0, 0,5 dla ostrzeżenia; źródło alertu `DoctorCheckFailed` |

Proces o kilku typach (na przykład worker `memory` = worker + zdarzenia) wystawia sumę zestawów. Metryki własne aplikacji dopisuje architektura składnika w rozdziale „Obserwowalność” (nazwy `nexus_<id>_<miara>_<jednostka>`, `docs/architecture/overview.md`, podrozdział „Kontrola stanu, metryki i trasy operacyjne”); ta tabela jest minimum.

### 5.2 Metryki procesów usług Premium (zgodność z architekturami usług Premium)

| Składnik | Proces — port | Metryki własne z architektury (zachowane) | Dopisane przez standard obserwowalności | Ustalenie (naniesione w architekturze) |
|---|---|---|---|---|
| `ai` | API — 9381 | `nexus_ai_*` (9 metryk, `docs/architecture/ai.md`, rozdział „Obserwowalność”, i kryterium kroku „Obserwowalność” planu `ai`): `messages_total{mode,client,voice}`, `jobs_total{kind,status}`, `job_duration_seconds{kind}`, `desktop_connections`, `privacy_operations_total{kind,status}`, `retention_deleted_total{table}`, `upstream_errors_total{service}` + dwie metryki HTTP | zestaw API | `docs/architecture/ai.md`, rozdział „Obserwowalność”: `http_requests_total{route,status}` — `{method,route,status_class}`, `http_request_duration_seconds{route}` — `{method,route}` |
| `memory` | API — 9391 | `context_build_duration_seconds{source_app}`, `context_chars{block_type}`, `search_duration_seconds{scope}`, `grants_active{app,mode}`, `access_total{operation,result,app}`, `tenants{state}`, `qdrant_collections` | zestaw API | `docs/architecture/memory.md`, rozdział „Obserwowalność”: `http_requests_total{status}` — `{status_class}` |
| `memory` | worker `danaco-nexus-memory-worker` — 9393 | `index_queue_lag_seconds{app}`, `index_chunks_total{kind,result}`, `embedding_duration_seconds`, `revocation_purge_duration_seconds{app}`, `cli_session_bytes` | zestaw worker (`jobs_total{kind}` dla `index`, `purge`, `export`, `lifecycle`; `last_success_timestamp_seconds{kind}`), zestaw zdarzenia (konsument zdarzeń aplikacji Free i `identity.account.deleted`) | `docs/architecture/memory.md`, rozdział „Obserwowalność”: wskazać, które metryki wystawia worker (port 9393), a które API |
| `workspace` | API — 9401 | `invitations_total{kind,result}`, `team_saga_compensations_total{step}`, `git_operation_duration_seconds{operation}`, `code_commands_total{result}` | zestaw API | `docs/architecture/workspace.md`, rozdział „Obserwowalność”: `status` — `status_class` |
| `workspace` | `danaco-nexus-workspace-terminal` — 9404 | — (w `docs/architecture/workspace.md`, rozdział „Obserwowalność”, brak metryk procesu terminala) | zestaw API (WebSocket): `stream_connections{kind="websocket"}`, `http_requests_total` dla wejścia WebSocket; `terminal_sessions` (gauge, sesje PTY żywe, w tym w 60-sekundowym oknie po zerwaniu) | `docs/architecture/workspace.md`, rozdział „Obserwowalność”: dopisać proces, port 9404 i `nexus_workspace_terminal_sessions` |
| `workspace` | `danaco-nexus-workspace-events` — 9403 | `outbox_pending`, `event_consumer_lag_seconds{type}` | `events_published_total{type}`, `outbox_oldest_age_seconds`, `events_consumed_total{type,result}`, `event_consumer_pending{group}` | brak (nazwy z `docs/architecture/workspace.md` przyjęte jako standard) |
| `builder` | API — 9411 | `deployments_total{result}`, `builds_duration_seconds{result}` | zestaw API | `docs/architecture/builder.md`, rozdział „Obserwowalność”: `http_requests_total{route,status}` — `{method,route,status_class}` |
| `builder` | hosting `danaco-nexus-builder-hosting` — 9414 | `hosting_requests_total{kind,status}`, `hosting_egress_bytes_total` | `hosting_request_duration_seconds{kind}` (SLO TTFB p95 < 200 ms z `docs/architecture/builder.md` nie ma dziś metryki źródłowej), `hosting_host_lookup_failures_total` (brak wdrożenia dla `Host`) | `docs/architecture/builder.md`: dopisać histogram TTFB; `hosting_requests_total{status}` — `{status_class}` |
| `builder` | worker `danaco-nexus-builder-worker` — 9413 | `domains{status}`, `certificate_expiry_seconds` (najbliższe wygaśnięcie), `instances{app_type,status}`, `instance_updates_total{app_type,result}`, `blob_store_bytes` | zestaw worker (`last_success_timestamp_seconds{kind}` dla `domain_revision`, `certificate_check`, `usage_report`, `blob_gc`, `instance_update`); `certificates_expiring{within="14d"\|"3d"}` (liczba certyfikatów, nie tylko najbliższy); `instance_probe_failures_total{app_type}` (sonda HTTP instancji przez worker co 1 min); zestaw zdarzenia | `docs/architecture/builder.md`, rozdział „Obserwowalność”: przypisać metryki do procesów, dopisać trzy metryki z tej kolumny |
| `builder` | instancje `danaco-nexus-builder-instance@<id>` | — | brak portu i brak instrumentacji kodu aplikacji klientów (WooCommerce, Odoo, EspoCRM i in.); stan zbiorczo z workera; sonda blackbox `tls_connect` na stronę wzorcową hostingu i na `preview.<domena-hostingu>` | brak |
| `studio` | API — 9421 | `renders_total{operation,status,source_service}`, `render_duration_seconds{operation}`, `render_start_seconds{operation}`, `credits_charged_total{operation}`, `assets_bytes`, `upload_rejected_total{reason}` | zestaw API | `docs/architecture/studio.md`, rozdział „Obserwowalność”: `status` — `status_class` w metrykach HTTP |
| `video` | API + outboxy — 9431 | `renders_total{kind,preset,status}`, `render_start_seconds{kind}`, `render_duration_seconds{kind,preset}`, `render_output_seconds_total{preset}`, `credits_charged_total{kind}`, `outbox_pending{outbox}` | zestaw zdarzenia (`outbox_oldest_age_seconds{outbox}`, `events_published_total{type}`) | `docs/architecture/video.md` i `docs/architecture/audio.md`: `status` — `status_class` w metrykach HTTP |
| `audio` | API + modele w procesie + outboxy — 9441 | `speech_realtime_seconds{voice,engine}`, `transcription_realtime_seconds{engine}`, `speech_chars_total{engine,mode}`, `transcribed_audio_seconds_total{engine,diarized}`, `jobs_total{kind,status}`, `model_loaded{model}`, `credits_charged_total{kind}` | `inference_duration_seconds` zastępują istniejące `*_realtime_seconds` (bez dublowania); `process_resident_memory_bytes` pod alertem pamięci (jedna instancja na serwer, `MemoryMax` — `docs/architecture/video.md` i `docs/architecture/audio.md` ryzyka); zestaw zdarzenia | `docs/architecture/video.md` i `docs/architecture/audio.md`: `status` — `status_class` w metrykach HTTP |
| `agents` | API — 9451 | `automation_runs_total{trigger_type,status,skip_reason}`, `browser_steps_total{action,risk_class,result_status}`, `browser_confirmations_total{decision}`, `browser_channels_open` | zestaw API | `docs/architecture/agents.md`, rozdział „Obserwowalność”: `status` — `status_class` w metrykach HTTP |
| `agents` | `danaco-nexus-agents-scheduler` — 9453 | `scheduler_due_backlog`, `trigger_lag_seconds{trigger_type="schedule"}` | `scheduler_leader` (0/1), `last_success_timestamp_seconds{kind="scheduler_tick"}` | `docs/architecture/agents.md`, rozdział „Obserwowalność”: dopisać `nexus_agents_scheduler_leader` i przypisać metryki do procesów |
| `agents` | `danaco-nexus-agents-triggers` — 9454 | `trigger_consumer_pending`, `trigger_lag_seconds{trigger_type="event"}` | zestaw zdarzenia (`events_consumed_total{type,result}`, `event_consumer_lag_seconds{type}`); `trigger_consumer_pending` pozostaje jako nazwa domenowa równa `event_consumer_pending{group="agents"}` | brak |

### 5.3 Certyfikaty

| Źródło | Metryka / sonda | Zakres |
|---|---|---|
| domeny ekosystemu (`danaco-nexus.pl`, poczta, API) | `probe_ssl_earliest_cert_expiry` z sond blackbox `http_2xx`, `tls_connect` | jak `CertificateExpiresSoon` w `nexus-mail-infra/compose/observability/alerts.yml` |
| hosting Buildera (subdomeny i domeny klientów, TLS na żądanie Caddy) | `nexus_builder_certificate_expiry_seconds`, `nexus_builder_certificates_expiring{within}`, `last_success_timestamp_seconds{kind="certificate_check"}` (proces `domains/monitor.py`) | wszystkie certyfikaty wystawione przez `on_demand_tls` dla domen `verified`/`active`; nazwa domeny klienta tylko w bazie i w `doctor`, nie w etykiecie |
| certyfikat wieloznaczny hostingu (`*.<domena-hostingu>`, DNS-01 przez `caddy-dns/ovh`) | sonda blackbox `tls_connect` na stronę wzorcową | krok „Domena hostingu” planu `builder` |

### 5.4 Metryki Agenta Nexus — jedna lista uzgodniona z `docs/architecture/agent-nexus.md`, rozdział „Obserwowalność”

Stan wyjściowy (odczyt `docs/architecture/agent-nexus.md` 2026-10-03 23:37): rozdział „Obserwowalność” miał tabelę 25 metryk ułożoną według grup tego standardu (wspólne 2, API 7, worker 5, agent 11) oraz 6 metryk własnych; kryterium kroku „Obserwowalność” planu `agent-nexus` wymaga „wszystkich 25 metryk z tabeli rozdz. 14”. Wcześniejsza wersja standardu liczyła 18 metryk o innych nazwach. Rozstrzygnięcie (decyzja „Nazwy metryk Agenta Nexus”): **obowiązuje bieżąca tabela `docs/architecture/agent-nexus.md`** (właściciel kodu) z trzema poprawkami etykiet; standard obserwowalności wycofuje własną listę 18 nazw. Poniższa lista jest jedynym źródłem nazw dla alertów (rozdział „Alerty”), SLO (rozdział „SLO”), pulpitu (rozdział „Pulpity Grafany”) i kryteriów kroku „Obserwowalność” planu `agent-nexus` i kroku obserwowalności składnika `agent-nexus`.

| Lp. | Metryka | Rodzaj | Etykiety | Proces (port prod. / przedsionek) | Grupa | Zmiana wobec pierwszej wersji |
|---|---|---|---|---|---|---|
| 1 | `nexus_agent_build_info` | gauge | `version`, `commit`, `srodowisko`, `process` | API i worker | wspólne | dopisać `process` (podrozdział „Zestaw na typ procesu”) |
| 2 | `nexus_agent_dependency_up` | gauge | `dependency` (`postgres`, `valkey`, `bwrap`, `seccomp`, `memory`, `billing`, `agents`) | API i worker | wspólne | — |
| 3 | `nexus_agent_http_requests_total` | counter | `method`, `route`, `status_class` | API 9371 / 9376 | API | — |
| 4 | `nexus_agent_http_request_duration_seconds` | histogram (kubełki z podrozdziału „Zestaw na typ procesu”) | `method`, `route` | API | API | — |
| 5 | `nexus_agent_http_requests_in_flight` | gauge | — | API | API | — |
| 6 | `nexus_agent_auth_failures_total` | counter | `reason` | API | API | — |
| 7 | `nexus_agent_premium_denied_total` | counter | `service` | API | API | — |
| 8 | `nexus_agent_db_pool_connections` | gauge | `state` | API i worker | API | — |
| 9 | `nexus_agent_stream_connections` | gauge | `kind` (`sse`) | API | API | — |
| 10 | `nexus_agent_jobs_total` | counter | `kind` (`agent_run`, `program`, `tool`, `vm_session`), `job_type`, `source_service`, `status` (`succeeded`, `failed`, `cancelled`, `retried`) | worker 9373 / pula przedsionka | worker | dopisać `job_type` i `source_service` (`docs/architecture/agent-nexus.md`, rozdział „Rodzaje zadań — zamknięta lista `kind`”, zapowiada `job_type` „do metryk”; zbiór wartości zamknięty listami dozwolonymi usług) |
| 11 | `nexus_agent_job_duration_seconds` | histogram | `kind`, `job_type` | worker | worker | dopisać `job_type` |
| 12 | `nexus_agent_jobs_active` | gauge | `kind`, `state` (`starting`, `running`) | worker | worker | — |
| 13 | `nexus_agent_capacity_refusals_total` | counter | `kind`, `reason` (`memory`; wyczerpany limit wydatków klucza API — wartość według `docs/architecture/agent-nexus.md`, rozdział „Obserwowalność”) | worker | worker | wartość `cli_accounts` wycofana (pula kont CLI wycofana, `docs/architecture/overview.md`, rozstrzygnięcie „Dostęp do modeli Claude”) |
| 14 | `nexus_agent_workers` | gauge | `state` (`busy`, `capacity`) | worker | worker | — |
| 15 | `nexus_agent_runs_total` | counter | `mode`, `source_app`, `service`, `status` (`completed`, `failed`, `cancelled`, `limit`), `end_reason` | worker | agent | dopisać `end_reason` (zamknięty słownik `agent.runs.end_reason`) — SLO „błąd platformy” wymaga rozróżnienia `internal`, `sandbox_unavailable` od pozostałych |
| 16 | `nexus_agent_run_duration_seconds` | histogram (1; 5; 15; 60; 300; 900; 3600; 14400; 86400) | `mode`, `service` | worker | agent | — |
| 17 | `nexus_agent_run_first_event_seconds` | histogram (0,5; 1; 2; 5; 10; 20; 30; 60) | `mode` | worker | agent | wpisać kubełki |
| 18 | `nexus_agent_start_seconds` | histogram (0,1; 0,25; 0,5; 1; 2; 5) | `kind` | worker | agent | wpisać kubełki |
| 19 | zużycie limitu wydatków klucza API Anthropic (nazwa według `docs/architecture/agent-nexus.md`, rozdział „Obserwowalność”) | gauge | zakres limitu (globalny, aplikacja) | worker | agent | zastępuje `nexus_agent_cli_accounts` (pula kont CLI wycofana, `docs/architecture/overview.md`, rozstrzygnięcie „Dostęp do modeli Claude”); limit na użytkownika rozlicza `nexus-billing`, bez etykiety użytkownika |
| 20 | błędy wywołań API Anthropic przez Agent SDK (nazwa według `docs/architecture/agent-nexus.md`, rozdział „Obserwowalność”) | counter | rodzaj błędu (limit szybkości API, odrzucony klucz, inne) | worker | agent | zastępuje `nexus_agent_cli_account_errors_total`; bez etykiety klucza, konta i użytkownika (podrozdział „Zestaw na typ procesu”) |
| 21 | `nexus_agent_tool_calls_total` | counter | `tool`, `status` | worker | agent | — |
| 22 | `nexus_agent_tool_call_duration_seconds` | histogram | `tool` | worker | agent | — |
| 23 | `nexus_agent_sandbox_starts_total` | counter | `status` (`started`, `failed`) | worker | agent | wpisać słownik `status` |
| 24 | `nexus_agent_server_program_runs_total` | counter | `domain`, `status` | worker | agent | — |
| 25 | `nexus_agent_credits_consumed_total` | counter | `service` | worker | agent | — (wskaźnik operacyjny; źródłem rozliczeń pozostaje `nexus-billing`, zgodność przez `nexus_billing_usage_reports_total{service}`) |
| 26 | `nexus_agent_mcp_bridge_connections` | gauge | — | API | własne Agenta | — |
| 27 | `nexus_agent_heavy_runs_active` | gauge | — | worker | własne Agenta | — |
| 28 | `nexus_agent_program_catalog_errors` | gauge | — | worker | własne Agenta | — |
| 29 | `nexus_agent_billing_report_failures_total` | counter | — | worker | własne Agenta | — |
| 30 | `nexus_agent_memory_lease_wait_seconds` | histogram | — | worker | własne Agenta | — |
| 31 | `nexus_agent_pending_actions` | gauge | `state` | API | własne Agenta | — |

**Liczba obowiązująca: 31 rodzin metryk `nexus_agent_*`** (25 z tabeli `docs/architecture/agent-nexus.md` + 6 własnych Agenta; standard obserwowalności nie dopisuje żadnej nowej nazwy). Metryki są rozłożone na dwa procesy, więc sprawdzenie liczy unikalne rodziny z obu portów:

```
( curl -s 127.0.0.1:<port>/metrics; curl -s 127.0.0.1:<port>/metrics ) \
  | grep -oE '^# TYPE nexus_agent_[a-z_]+' | sort -u | wc -l     # = 31
```

oraz porównuje listę nazw z plikiem wzorcowym `nexus-agent/observability/metryki.txt` (31 wierszy, ta tabela) — test `promtool check metrics` i test nazw w akcji `kontrola-obserwowalnosci` (krok „Akcja kontroli jakości `kontrola-obserwowalnosci`”).

Nazwy wycofane — nie wolno ich używać w kodzie, regułach ani pulpitach: z wcześniejszej wersji standardu `nexus_agent_run_queue_wait_seconds`, `nexus_agent_queue_wait_seconds`, `nexus_agent_queue_depth`, `nexus_agent_queue_oldest_age_seconds`, `nexus_agent_heavy_queue_wait_seconds` (kolejki nie ma — decyzja właściciela 04.10.2026), `nexus_agent_runs_active`, `nexus_agent_tasks_total`, `nexus_agent_cli_accounts_available`, `nexus_agent_cli_accounts_cooling`, `nexus_agent_cli_account_switches_total`, `nexus_agent_sandbox_start_failures_total`, `nexus_agent_sse_streams`, `nexus_agent_watch_cancel_errors_total` (błędy `_watch_cancel` liczy `dependency_up{dependency="postgres"}` i dziennik — `docs/architecture/agent-nexus.md`, rozdział „Obserwowalność”); metryki puli kont CLI `nexus_agent_cli_accounts` i `nexus_agent_cli_account_errors_total` (`docs/architecture/overview.md`, rozstrzygnięcie „Dostęp do modeli Claude”).

Lista jest naniesiona w `docs/architecture/agent-nexus.md`, rozdział „Obserwowalność” (tabela z poprawionymi etykietami) i w kryterium kroku „Obserwowalność” planu `agent-nexus`: unikalne rodziny `# TYPE nexus_agent_` z portów 9371 i 9373 = 31 i zgodne z `observability/metryki.txt`.

## 6. Ślady OpenTelemetry

| Ustalenie | Treść |
|---|---|
| Protokół | OTLP/HTTP na `http://127.0.0.1:<port>` (Alloy jako odbiornik i próbkowanie ogonowe), składowanie Tempo (OTLP 13004/13005), retencja 7 dni (ADR-0027) |
| Python (FastAPI, worker) | `opentelemetry-sdk` + instrumentacje wybrane: ASGI/FastAPI, httpx, SQLAlchemy (asyncpg), redis; bez automatycznej instrumentacji całości; pomijane `/health/*` i `/metrics`; zapytania SQL bez parametrów |
| Node (Nexus Mail, Nexus One Sync) | `telemetry.ts` według ADR-0027 (`node --import`, HTTP, Express, PostgreSQL, ioredis); `nexus-account/service/src/telemetry.ts` przechodzi na ten wzorzec przy przeniesieniu do `nexus-one` (wyłączenie `getNodeAutoInstrumentations`) |
| Go (serwer aktualizacji) | `otelhttp` na `mux` z `server.go` |
| Caddy | nadaje `traceparent` i `X-Request-Id` na wejściu (dyrektywa `tracing`; obecność w zainstalowanej wersji Caddy sprawdza krok „Sekcja obserwowalności w rejestrze `uslugi/skladniki.json`”) |
| Hosting Buildera | proces `danaco-nexus-builder-hosting` bez śladów na produkcji (ruch publiczny stron klientów, bez kontekstu użytkownika Nexus Home); tylko metryki i dziennik dostępu bez adresów IP w pełnej postaci |
| Przeglądarka użytkownika | bez eksportu śladów z klienta w pierwszym etapie; ślad zaczyna się w Caddy |
| Zmienne | standardowe `OTEL_SERVICE_NAME` (= nazwa repozytorium), `OTEL_EXPORTER_OTLP_ENDPOINT`, `OTEL_RESOURCE_ATTRIBUTES=deployment.environment=<srodowisko>,service.version=<version>,service.instance.id=<process>`; bez punktu końcowego telemetria wyłączona (jak ADR-0027) |
| Próbkowanie | w aplikacjach `parentbased_always_on`; w Alloy próbkowanie ogonowe: 100% śladów z błędem lub dłuższych niż 2 s, 100% śladów z `run_id`, 10% pozostałych na produkcji, 100% na przedsionku |
| Zawartość spanów | trasa, metoda, status, czasy, `nexus.request_id`, `nexus.run_id`, `nexus.source_app`, `nexus.user_id` (UUID); nigdy ciała żądań, treść poczty, prompty, nazwy plików użytkownika |

**Propagacja przez szynę zdarzeń (rozstrzygnięcie „Wspólne dane i synchronizacja”; Valkey).** Koperta zdarzenia (`docs/architecture/overview.md`, podrozdział „Koperta zdarzeń i publikacja”) niesie `request_id`; kontekst W3C `traceparent` jest polem wpisu strumienia obok `envelope` (nie koperty), zapisywanym przez przekaźnik outboxu biblioteki szyny `events-*`. Wydawca otwiera span `publish <type>` (rodzaj `PRODUCER`), odbiorca — span `process <type>` (rodzaj `CONSUMER`) jako dziecko kontekstu z wpisu strumienia; przy braku `traceparent` odbiorca zaczyna nowy ślad z łączem do `request_id`. Metryki typu „zdarzenia” (podrozdział „Zestaw na typ procesu”) generuje biblioteka szyny wspólnie z modułem `observability`.

**Propagacja przez przebiegi i zadania Agenta Nexus.** Tabele `agent.runs` i `agent.tasks` mają kolumny `request_id uuid` i `traceparent text`, zapisywane przy `POST /api/agent/v1/runs` i przy zleceniu zadania; worker uruchamiający przebieg otwiera span `run` z łączem (nie relacją rodzic–dziecko) do kontekstu żądania, bo przebieg trwa dłużej niż żądanie; zmienne `DANACO_NEXUS_2_RUN_ID`, `DANACO_NEXUS_2_REQUEST_ID`, `TRACEPARENT` przechodzą do serwera MCP i procesów w piaskownicy (krok obserwowalności składnika `agent-nexus`).

## 7. `doctor` — kontrola gotowości

**Wymagania wobec każdego składnika (sprawdzalne maszynowo w kontroli jakości, rozstrzygnięcie „Potok repozytoriów i wydań”):**

| Nr | Wymaganie | Sprawdzenie maszynowe |
|---|---|---|
| D-01 | CLI repozytorium ma polecenie `doctor` z trybami `--cykliczny` (tylko `lekka`), domyślnym (`lekka` + `ciezka`), `--online` (wszystkie) i opcją `--json`; tryby wzajemnie wykluczające się jak w `cli.py:367–379` | test CLI: `doctor --help` zawiera trzy tryby i `--json` |
| D-02 | wynik `--json` zgodny ze schematem `nexus-platform/obserwowalnosc/doctor.schema.json` w kształcie zgodnym z `/health/ready` (`docs/architecture/overview.md`, podrozdział „Kontrola stanu, metryki i trasy operacyjne”): `{"skladnik","usluga","wersja","srodowisko","tryb","start","czas_ms","kontrole":[{"nazwa","ok","ostrzezenie","rodzaj","kolejnosc","czas_ms","szczegoly","proces"}],"podsumowanie":{"ok","ostrzezenia","bledy"}}` | walidacja schematem w kontroli jakości (`check-jsonschema`) |
| D-03 | kody wyjścia: 0 — brak błędów (ostrzeżenia dozwolone), 1 — co najmniej jeden błąd, 2 — zły argument | test kontroli jakości z kontrolą wymuszoną na błąd |
| D-04 | `--cykliczny` kończy się w czasie < 30 s całości i < 10 s na kontrolę (`POWIADOMIENIA.md:11`); nie pyta modelu i nie uruchamia ciężkich programów | test czasu w kontroli jakości na przedsionku; kontrola o rodzaju innym niż `lekka` nie wchodzi do trybu (test listy) |
| D-05 | kontrole odkrywane z pakietu `<pakiet>.kontrole` dekoratorem `kontrola(rodzaj, kolejnosc)`; wyjątek kontroli i błąd importu modułu to wynik „kontrola przerwana”, nie przerwanie diagnostyki (`kontrole/__init__.py:75–102`, `doctor.py:712–725`) | test z modułem rzucającym wyjątek przy imporcie |
| D-06 | `szczegoly` bez sekretów, ścieżek i adresów e-mail | `gitleaks` i wzorzec `ADRES_EMAIL` na wyniku `doctor --json` w kontroli jakości |
| D-07 | kontrole wspólne obowiązkowe (z biblioteki): `baza danych` (`SELECT 1` w `--cykliczny`), `valkey`, `katalog danych` (zapis), `miejsce na dysku` (próg 10%), `integralność wydania`, `zgodność jednostek systemd z szablonami` (`renderuj.py --sprawdz`, `AUDYT.md:120`), `tożsamość` (JWKS `nexus-identity` osiągalny, klucz `kid` ważny), `port metryk` (`/metrics` każdego procesu z rejestru odpowiada, `build_info` z bieżącą wersją) | test obecności nazw kontroli w wyniku |
| D-08 | kontrole typu: **API** — `/health/ready` 200; **worker** — `kolejka zadań` (zaległość > 5 min przy wolnych miejscach = błąd, `doctor.py:477–525`), ostatni sukces zadań cyklicznych; **zdarzenia** — `outbox` (najstarszy niewysłany wpis < 5 min), `konsument zdarzeń` (grupa istnieje w Valkey Streams, `XPENDING` < 1000, ostatnie przetworzenie < 10 min przy niepustym strumieniu); **agent** — `klucz API` (obecność sekretu w manifeście, bez odczytu wartości), `limit wydatków` (ustawiony globalny i na aplikację, niewyczerpany), `serwer MCP` (lista narzędzi = rejestr: 71, w tym 57 widocznych), `programy serwera`, `piaskownica` (próbne `bwrap` z `--unshare-net`), `model online` (próbne wywołanie modelu przez Agent SDK) tylko w `--online`; **hosting** — strona wzorcowa 200 przez Caddy, `tls/ask` dla domeny niezweryfikowanej = 404, najbliższe wygaśnięcie certyfikatu > 14 dni; **scheduler** — dokładnie jedna instancja trzyma dzierżawę, ostatni takt < 2 min; **modele w procesie** — każdy model z konfiguracji wczytany (`model_loaded` = 1), próbna synteza 10 znaków < 2 s tylko w trybie domyślnym; **poczta** — powitanie SMTP 220, ważność certyfikatów > 14 dni, kolejka wychodząca, `poczta portalu` i DMARC (`doctor.py:313–361`); **przeglądarka** — `/health/ready` Sync, kolejka usuwania danych Sync < 48 h, serwer aktualizacji odpowiada na `/health/ready`; **statyczny** — strona główna 200 i suma kontrolna artefaktu | macierz „typ → wymagane nazwy kontroli” w `nexus-platform`, test porównuje z wynikiem; składnik o kilku procesach musi mieć kontrole wszystkich swoich typów z rejestru |
| D-09 | punkty HTTP każdego procesu z portem: `GET/HEAD /health/live` (proces żyje, bez zależności, < 50 ms) i `GET/HEAD /health/ready?rodzaj=lekka\|ciezka` (wynik kontroli zależności z pamięci podręcznej ≤ 30 s, 200 albo 503 w kształcie z podrozdziału „Kontrola stanu, metryki i trasy operacyjne”) na porcie HTTP procesu (`+0`, `+5`, `+7`; procesy bez API publicznego — na porcie wewnętrznym); Caddy odpowiada 404 na `/health/*` z zewnątrz, żądanie z nagłówkiem proxy — 403 | sonda blackbox i test kontraktu gotowości (krok „Test kontraktu gotowości `testy/test_gotowosc_skladnikow.py` na przedsionku ekosystemu” rozstrzygnięcia „Wsparcie i eksploatacja”) |
| D-10 | po każdym przebiegu `doctor` zapisuje plik tekstowy `nexus_platform_doctor_check_ok` dla kolektora node_exportera (zapis atomowy) | test pliku po przebiegu w kontroli jakości przedsionka |
| D-11 | jednostka `danaco-nexus-<repo bez „nexus-”>-kontrola.service` + `.timer` co 5 min z `OnFailure=danaco-powiadom@%n.service` (wzorzec `danaco-nexus-kontrola.*`) | `systemctl is-enabled` w `doctor` ekosystemu |

### 7.1 Stan ujednolicenia architektur składników

Odstępstwa wykryte w pierwszych wersjach architektur usług Premium (punkty zdrowia w innych postaciach, etykieta `status` zamiast `status_class` w metrykach HTTP, nazwy jednostek bez prefiksu `danaco-`, przydział portów metryk spoza bloku składnika, timer kontroli co 15 min, brak metryk schedulera i hostingu) są usunięte w architekturach i planach składników (2026-10-04):

| Sprawa | Wersja obowiązująca | Pliki |
|---|---|---|
| punkty zdrowia | `/health/live`, `/health/ready` w każdym procesie z portem (wymaganie „punkty HTTP każdego procesu z portem”, rozstrzygnięcie „Kontrola stanu i metryki”) | wszystkie architektury |
| porty metryk | `+1` procesu głównego, `+3`/`+4` procesów dodatkowych (rozdział „Rejestr składników, procesów, typów i portów metryk”, `docs/architecture/overview.md`, załącznik „Porty, konta i bazy 26 składników”) | rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” architektur, `docs/architecture/overview.md`, rozdział „Porty produkcji (blok `9200 + 10·n`)” i załącznik „Porty, konta i bazy 26 składników” |
| etykiety HTTP | `{method,route,status_class}` w `http_requests_total` i `hosting_requests_total` (decyzja „Etykieta `status_class` w metrykach HTTP”) | `docs/architecture/ai.md`, `docs/architecture/workspace.md`, `docs/architecture/agents.md`, `docs/architecture/builder.md`, `docs/architecture/studio.md`, `docs/architecture/video.md`, `docs/architecture/audio.md` |
| nazwy jednostek | `danaco-nexus-<repo>` i `danaco-nexus-<repo>-<proces>` (decyzja „Nazwy jednostek systemd”) | architektury i plany składników |
| Agent Nexus | 31 rodzin `nexus_agent_*` (rozdział „Metryki Agenta Nexus”), kryterium kroku „Obserwowalność” planu `agent-nexus` | `docs/architecture/agent-nexus.md`, plan wykonawczy `agent-nexus` (poza repozytorium) |
| `agents` | `scheduler_leader`, timer kontroli co 5 min (wymaganie „jednostka `danaco-nexus-<repo bez „nexus-”>-kontrola.service` + `.timer` co 5 min”) | `docs/architecture/agents.md` |
| `builder` | `hosting_request_duration_seconds{kind}`, `certificates_expiring{within}`, `instance_probe_failures_total{app_type}`, hosting 9414 | `docs/architecture/builder.md` |
| `workspace` | proces `danaco-nexus-workspace-terminal` jako cel Prometheusa (9404) z `terminal_sessions` (decyzja „Proces `danaco-nexus-workspace-terminal` jako osobny cel Prometheusa”) | `docs/architecture/workspace.md` |

**`doctor` ekosystemu i budowy głównej** (`nexus-home doctor --ekosystem [--json]`, polecenie w CLI `nexus-home`, kontrole w `nexus_home/kontrole/`):

| Kontrola | Warunek zielony |
|---|---|
| `manifest budowy` | `components.lock.json` (rozstrzygnięcie „Potok repozytoriów i wydań”) istnieje, każdy przypięty składnik ma wersję i sumę SHA-256 |
| `artefakty produkcji wewnętrznej` | każdy przypięty artefakt istnieje w rejestrze i suma się zgadza |
| `wersje uruchomione` | `nexus_<x>_build_info{srodowisko}` każdego procesu z rejestru = wersja z manifestu (zapytanie do Prometheusa) |
| `gotowość składników` | `/health/ready` każdego procesu z rejestru `uslugi/skladniki.json` = 200 |
| `doctor składników` | żaden `nexus_platform_doctor_check_ok{srodowisko} == 0` starszy niż 10 min |
| `contracts` | JWKS `nexus-identity` osiągalny z każdego API (pole `dependency_up{dependency="identity"}` = 1); migracje schematów zastosowane (kontrola `indeksy`/`schemat` z każdego składnika); koperta zdarzeń zgodna ze schematem z podrozdziału „Koperta zdarzeń i publikacja” (`nexus-contract check-events` na przykładach z przedsionka) |
| `test dymny` | wzorzec `deploy/wydania/dym.sh` uogólniony: strona główna, logowanie kontem testowym, `GET /api/home/v1/me`, przełącznik aplikacji zwraca 10 aplikacji Free; bez uruchamiania przebiegu agenta |
| `obserwowalność` | Prometheus `up == 1` dla wszystkich celów z rejestru, Alertmanager odpowiada, ostatni alert `Watchdog` przyszedł do sondy zewnętrznej < 10 min temu |

Budowa główna przechodzi z przedsionka ekosystemu na produkcję końcową publiczną tylko przy kodzie 0 `doctor --ekosystem` na przedsionku; ten sam przebieg po promocji na produkcji z czerwonym wynikiem uruchamia cofnięcie (`nexus-wydania ekosystem cofnij`) — warunek opisany w rozstrzygnięciu „Potok repozytoriów i wydań”, tu tylko kryterium.

## 8. Pulpity Grafany

Pulpity jako kod (wzorzec `nexus-mail-infra/compose/observability/grafana/dashboards/`), wczytywane przez provisioning z artefaktów wydań; edycja w interfejsie nie jest zapisywana (pulpity tylko do odczytu). Grafana pod Caddy z logowaniem OIDC Nexus Home i rolą operatora (rozstrzygnięcia „Jednolite logowanie i tożsamość” i „Wsparcie i eksploatacja” — RBAC), bez kont lokalnych poza awaryjnym kontem administratora z hasłem w pliku 0600.

| Pulpit | Właściciel | Panele obowiązkowe |
|---|---|---|
| `<repo>` (26 sztuk, poza `design` — panel w pulpicie budowy) | repozytorium | `build_info` (wersja na produkcji i przedsionku, każdy proces), RED dla API (ruch, błędy 5xx, p50/p95/p99), nasycenie (w locie, pula bazy, workery), kolejka (głębokość, najstarsze), outbox i konsument (zaległość, opóźnienie) dla procesów typu „zdarzenia”, wynik `doctor` (tabela kontroli), budżet błędów SLO, dziennik z Lokiego filtrowany po `service` i `process` z przejściem do śladu po `trace_id`, zmienna `request_id` do wyszukania jednego żądania |
| Ekosystem | `nexus-platform` | macierz 26 składników × (gotowość każdego procesu, `doctor`, wersja, alerty aktywne), mapa usług z Tempo |
| SLO | `nexus-platform` | cele z rozdziału „SLO”, pozostały budżet w oknie 30 dni, tempo spalania 1 h / 6 h |
| Szyna zdarzeń | `nexus-platform` | `events_published_total` i `events_consumed_total` według `type` i składnika, `outbox_oldest_age_seconds`, `event_consumer_lag_seconds`, wpisy `dead` |
| Agent Nexus | `nexus-agent` | przebiegi według `mode`, `source_app`, `status`, `end_reason` (`runs_total`); zadania według `kind`, `job_type` i `source_service` (`jobs_total`, `heavy_runs_active`); czas startu p99, odmowy z braku pojemności i pierwsze zdarzenie p95; zajętość pamięci i procesora plasterka `nexus-agent-runs.slice`; limity wydatków klucza API (zużycie limitu globalnego i aplikacji) i błędy wywołań API Anthropic według rodzaju (metryki „zużycie limitu wydatków klucza API Anthropic” i „błędy wywołań API Anthropic przez Agent SDK” z rozdziału „Metryki Agenta Nexus”); narzędzia (top 10 błędów według `tool`, czasy `tool_call_duration_seconds`); piaskownica (`sandbox_starts_total`); programy serwera; most MCP; działania oczekujące; raporty do `nexus-billing` (`billing_report_failures_total`) |
| Builder | `nexus-builder` | API, hosting (TTFB p95, 5xx, transfer), certyfikaty (najbliższe wygaśnięcie, liczba < 14 dni), domeny według stanu, instancje według `app_type` i stanu, aktualizacje instancji |
| Poczta | `nexus-mail` | sondy SMTP/IMAP/TLS, kolejka wychodząca, doręczenia, sonda obiegu, certyfikaty |
| Infrastruktura serwera | `nexus-platform` | node_exporter: CPU, pamięć, wymiana, dysk `/` i `/danaco`, RAID, PostgreSQL, Valkey, Qdrant; pamięć procesów z modelami (`danaco-nexus-audio`) |
| Budowa i wydania | `nexus-platform` | ostatnie budowy składników i `nexus-home`, czas promocji, cofnięcia |

## 9. SLO

Okno: 30 dni kroczące. Liczone z `nexus_<x>_http_requests_total` i histogramów; 4xx nie jest błędem (poza 429 wynikającym z przeciążenia platformy); błędy z przyczyny limitu planu (402) nie są błędem.

| Usługa | Wskaźnik (SLI) | Cel | Budżet błędów (30 dni) | Źródło metryki |
|---|---|---|---|---|
| `nexus-identity` | odsetek odpowiedzi nie-5xx na `/token`, `/authorize`, JWKS | 99,9% | 43 min | `nexus_identity_http_requests_total` |
| `nexus-identity` | p95 `/token` | < 300 ms | — | histogram |
| API aplikacji Free (`home`, `mail` control-plane i BFF, `cloud`, `photos`, `calendar`, `contacts`, `password`, `wallet`, `chat`, `search`) | odsetek odpowiedzi nie-5xx | 99,5% | 3 h 36 min | `nexus_<x>_http_requests_total` |
| jak wyżej | p95 GET | < 500 ms | — | histogram |
| jak wyżej | p95 zapisów (POST, PUT, PATCH, DELETE) | < 1 s | — | histogram |
| API usług Premium (`ai`, `memory`, `workspace`, `builder`, `studio`, `video`, `audio`, `agents`, API `nexus-agent`) | odsetek odpowiedzi nie-5xx | 99,5% | 3 h 36 min | `nexus_<x>_http_requests_total` |
| Agent Nexus | przyjęcie przebiegu (`POST /api/agent/v1/runs` 2xx/402/4xx bez 5xx) | 99,5% | 3 h 36 min | `nexus_agent_http_requests_total{route="/api/agent/v1/runs"}` |
| Agent Nexus | start przebiegu od przyjęcia, p99 (bez kolejki, `docs/architecture/agent-nexus.md`, rozdział „Start bez kolejki i pojemność serwera”) | ≤ 1 s | — | `nexus_agent_start_seconds{kind="agent_run"}` |
| Agent Nexus | odmowy z braku pojemności serwera | 0 w miesiącu | alert operatora przy każdej | `nexus_agent_runs_total{end_reason="capacity"}` |
| Agent Nexus | pierwsze zdarzenie SSE po podjęciu, p95 | < 10 s | — | `nexus_agent_run_first_event_seconds` |
| Agent Nexus | przebiegi zakończone błędem platformy (`status="failed"` z `end_reason` w `internal`, `sandbox_unavailable`; `cancelled`, `limit` i błędy użytkownika nie są błędem platformy) — cel z `docs/architecture/agent-nexus.md`, rozdział „Obserwowalność” | ≤ 1% dobowo | 1% przebiegów | `nexus_agent_runs_total{status,end_reason}` |
| Agent Nexus | dostępność modelu (globalny limit wydatków niewyczerpany, klucz API przyjmowany) | 99% czasu | 7 h 12 min | metryki „zużycie limitu wydatków klucza API Anthropic” i „błędy wywołań API Anthropic przez Agent SDK” z rozdziału „Metryki Agenta Nexus” |
| Nexus Memory | `/context` p95 (`docs/architecture/memory.md`, krok „`/search` i `/context`” planu `memory`) | < 500 ms | — | `nexus_memory_http_request_duration_seconds{route=~".*/context"}` |
| Nexus Memory | opóźnienie indeksowania danych aplikacji p95 | < 5 min | — | `nexus_memory_index_queue_lag_seconds` |
| Nexus Builder | hosting stron — odpowiedzi nie-5xx (`docs/architecture/builder.md`, rozdział „Obserwowalność”) | 99,9% | 43 min | `nexus_builder_hosting_requests_total` |
| Nexus Builder | TTFB hostingu p95 z serwera | < 200 ms | — | `nexus_builder_hosting_request_duration_seconds` |
| Nexus Agents | automatyzacje harmonogramowe uruchomione ≤ 60 s od `scheduled_for` (`docs/architecture/agents.md`, rozdział „Obserwowalność”) | 99% | 1% | `nexus_agents_trigger_lag_seconds{trigger_type="schedule"}` |
| Nexus Agents | automatyzacje zdarzeniowe uruchomione ≤ 30 s od `time` zdarzenia | 99% | 1% | `nexus_agents_trigger_lag_seconds{trigger_type="event"}` |
| Nexus Audio | synteza krótka trybu głosowego p95 dla 200 znaków (`docs/architecture/video.md` i `docs/architecture/audio.md`) | < 1 s | — | `nexus_audio_speech_realtime_seconds` |
| Poczta | powitanie SMTP 25 i 587 | 99,9% | 43 min | `probe_success{job="mail-ports"}` |
| Poczta | IMAP 993 i JMAP (punkt gotowości Stalwarta) | 99,5% | 3 h 36 min | sondy blackbox |
| Poczta | sonda obiegu (wysłanie — odbiór JMAP) | 99% prób | 1% | `nexus_mail_probe_roundtrip_success` |
| Poczta | doręczenie lokalne p95 | < 60 s | — | `nexus_mail_local_delivery_seconds` |
| Poczta | wiadomości wychodzące odroczone > 1 h | < 1% | — | `nexus_mail_smtp_outbound_total`, kolejka |
| Witryna `danaco-nexus.pl` | sonda `http_2xx` strony głównej i `/cennik` | 99,9% | 43 min | `probe_success{job="website"}` |

Cele dodatkowe zapisane w architekturach usług (na przykład `docs/architecture/workspace.md`: outbox p99 < 30 s; `docs/architecture/studio.md`: `background_remove` p95 < 90 s; `docs/architecture/video.md` i `docs/architecture/audio.md`: oczekiwanie renderu p95 < 120 s) wchodzą do `observability/slo.yml` repozytoriów bez zmian; tabela jest minimum ekosystemu. Alerty SLO według tempa spalania budżetu (dwa okna): krytyczny, gdy tempo > 14,4 w oknie 1 h i 5 min (2% budżetu w godzinę); ostrzeżenie, gdy tempo > 6 w oknie 6 h i 30 min. Reguły generowane z `observability/slo.yml` każdego repozytorium przez generator `nexus-platform` (reguły nagrywania `slo:<x>:error_ratio:rate5m|30m|1h|6h|30d`).

## 10. Alerty

Ważność: **krytyczny** — natychmiastowe powiadomienie; **ostrzeżenie** — raport zbiorczy raz na dobę o 07:00 i pulpit; **informacja** — tylko pulpit. Grupowanie w Alertmanagerze po `alertname`, `component`; `repeat_interval` 4 h dla krytycznych (niezależnie od limitu 1 wiadomość na godzinę na jednostkę w `danaco-powiadom`).

| Alert | Wyrażenie / próg | Czas trwania | Ważność | Adresat |
|---|---|---|---|---|
| `ServiceDown` | `probe_success{job="health"} == 0` (wszystkie `/health/ready` procesów z rejestru) | 2 min | krytyczny | właściciel przez `danaco-powiadom@` |
| `ScrapeFailing` | `up == 0` dla celu z rejestru | 5 min | ostrzeżenie (krytyczny dla `nexus-identity`, `nexus-agent`, `nexus-mail`) | raport zbiorczy / `danaco-powiadom@` |
| `SlowHealth` | `probe_duration_seconds{job="health"} > 2` | 10 min | ostrzeżenie | raport zbiorczy |
| `MailPortDown` | `probe_success{job="mail-ports"} == 0` | 2 min | krytyczny | `danaco-powiadom@` + kanał zapasowy (decyzja „Kanał zapasowy powiadomień przy awarii poczty”) |
| `MailRoundtripFailing` | `nexus_mail_probe_roundtrip_success == 0` | 30 min (3 kolejne próby) | krytyczny | `danaco-powiadom@` + kanał zapasowy |
| `MailOutboundDeferred` | odroczone > 1 h stanowią > 1% wysyłki z 1 h | 30 min | ostrzeżenie | raport zbiorczy |
| `CertificateExpiresSoon` | `(probe_ssl_earliest_cert_expiry - time())/86400 < 14` | 1 h | ostrzeżenie; < 3 dni — krytyczny | raport zbiorczy / `danaco-powiadom@` (`AUDYT.md:161`: certyfikat poczty wygasa 27.12.2026) |
| `HighErrorRate` | 5xx > 5% ruchu trasy przy > 1 żądaniu/s | 5 min | krytyczny | `danaco-powiadom@` |
| `SLOBurnRateFast` | tempo spalania > 14,4 (1 h i 5 min) | 2 min | krytyczny | `danaco-powiadom@` |
| `SLOBurnRateSlow` | tempo spalania > 6 (6 h i 30 min) | 15 min | ostrzeżenie | raport zbiorczy |
| `QueueStuck` | `nexus_<x>_queue_oldest_age_seconds > 300` i `workers{state="busy"} < workers{state="capacity"}` | 5 min | krytyczny | `danaco-powiadom@` (odpowiednik kontroli `kolejka zadań`) |
| `AgentCapacityHigh` | zajętość pamięci plasterka `nexus-agent-runs.slice` ≥ 70% albo `nexus_agent_capacity_refusals_total` rośnie | 5 min | krytyczny | `danaco-powiadom@` (Agent Nexus nie ma kolejki — `docs/architecture/agent-nexus.md`, rozdział „Start bez kolejki i pojemność serwera”) |
| `QueueSaturated` | `workers{state="busy"} == workers{state="capacity"}` | 30 min | ostrzeżenie | raport zbiorczy |
| `EventOutboxStuck` | `nexus_<x>_outbox_oldest_age_seconds > 300` | 10 min | krytyczny dla `outbox="usage"` i `agent.outbox` (rozliczenia); ostrzeżenie dla pozostałych | `danaco-powiadom@` / raport zbiorczy |
| `EventConsumerLag` | `nexus_<x>_event_consumer_lag_seconds > 60` (próg z `docs/architecture/workspace.md`, krok „Obserwowalność” planu `workspace`) | 10 min | ostrzeżenie | raport zbiorczy |
| `EventDeadLetters` | `increase(nexus_<x>_events_consumed_total{result="dead"}[1h]) > 0` | — | ostrzeżenie | raport zbiorczy |
| `AgentApiSpendLimitReached` | wyczerpany limit wydatków klucza API, globalny albo aplikacji (metryka „zużycie limitu wydatków klucza API Anthropic” z rozdziału „Metryki Agenta Nexus”) | 5 min | krytyczny | `danaco-powiadom@` |
| `AgentApiSpendLimitNear` | zużycie limitu wydatków klucza API, globalnego albo aplikacji, ≥ 80% (metryka „zużycie limitu wydatków klucza API Anthropic”) | 15 min | ostrzeżenie | raport zbiorczy |
| `AgentApiKeyRejected` | przyrost błędów odrzuconego klucza API > 0 (metryka 20) | 10 min | krytyczny (klucz wymaga wymiany w manifeście sekretów) | `danaco-powiadom@` |
| `AgentFirstEventSlow` | p95 `nexus_agent_run_first_event_seconds` > 30 s | 15 min | ostrzeżenie | raport zbiorczy |
| `AgentSandboxFailing` | `increase(nexus_agent_sandbox_starts_total{status="failed"}[10m]) >= 3` | 10 min | krytyczny | `danaco-powiadom@` |
| `AgentPlatformFailures` | `sum(increase(nexus_agent_runs_total{status="failed",end_reason=~"internal\|sandbox_unavailable"}[1h])) / sum(increase(nexus_agent_runs_total[1h])) > 0,05` przy ≥ 20 przebiegach w 1 h | 15 min | krytyczny | `danaco-powiadom@` |
| `AgentBillingReportFailing` | `increase(nexus_agent_billing_report_failures_total[30m]) > 10` | 30 min | krytyczny (zagrożone naliczenia) | `danaco-powiadom@` |
| `MemoryIndexLag` | `nexus_memory_index_queue_lag_seconds > 300` | 15 min | ostrzeżenie | raport zbiorczy |
| `MemoryRevocationPurgeSlow` | p99 `nexus_memory_revocation_purge_duration_seconds` > 60 s | 15 min | krytyczny (zgoda cofnięta, dane nadal dostępne agentowi) | `danaco-powiadom@` |
| `BuilderHostingErrors` | 5xx hostingu > 1% ruchu (`docs/architecture/builder.md`, krok „Obserwowalność i audyt” planu `builder`) | 10 min | krytyczny | `danaco-powiadom@` |
| `BuilderCertificateExpiring` | `nexus_builder_certificates_expiring{within="14d"} > 0`; `{within="3d"} > 0` | 1 h | ostrzeżenie; < 3 dni — krytyczny | raport zbiorczy / `danaco-powiadom@` |
| `BuilderInstanceFailed` | `nexus_builder_instances{status="failed"} > 0` lub `increase(nexus_builder_instance_probe_failures_total[10m]) >= 5` | 10 min | krytyczny | `danaco-powiadom@` |
| `AgentsSchedulerLeader` | `sum(nexus_agents_scheduler_leader) != 1` | 5 min | krytyczny (0 — automatyzacje stoją; 2 — ryzyko podwójnych przebiegów) | `danaco-powiadom@` |
| `AgentsTriggerLate` | p99 `nexus_agents_trigger_lag_seconds{trigger_type="schedule"}` > 60 s lub `{trigger_type="event"}` > 30 s | 15 min | ostrzeżenie | raport zbiorczy |
| `AudioModelNotLoaded` | `nexus_audio_model_loaded == 0` | 5 min | krytyczny (tryb głosowy niedostępny) | `danaco-powiadom@` |
| `CronJobMissed` | `time() - nexus_<x>_last_success_timestamp_seconds > 2 × interwał` (interwał w rejestrze) | — | ostrzeżenie; dla usuwania danych Sync > 48 h — krytyczny | raport zbiorczy / `danaco-powiadom@` |
| `DoctorCheckFailed` | `nexus_platform_doctor_check_ok == 0` | 10 min | krytyczny | `danaco-powiadom@` |
| `DoctorStale` | brak zapisu wyniku `doctor` od 15 min | — | krytyczny (nie działa sama kontrola — `AUDYT.md:118`) | `danaco-powiadom@` |
| `DiskSpaceLow` | wolne < 10% na `/danaco` (próg z `doctor.py:401`); < 15% na `/` | 10 min | krytyczny | `danaco-powiadom@` |
| `DiskWillFillIn24h` | `predict_linear(node_filesystem_avail_bytes[6h], 86400) < 0` | 30 min | ostrzeżenie | raport zbiorczy |
| `MemoryPressure` | dostępna pamięć < 10% lub wymiana > 50% | 15 min | ostrzeżenie | raport zbiorczy |
| `RaidDegraded` | `node_md_disks{state="failed"} > 0` | 1 min | krytyczny | `danaco-powiadom@` (dziś mdadm bezpośrednio — zostaje) |
| `VersionDrift` | `build_info` na produkcji ≠ manifest `nexus-home` | 30 min | ostrzeżenie | raport zbiorczy |
| `BillingWebhookFailing` | webhooki Stripe z błędem > 3 w 15 min lub zaległość ponawiania > 1 h | 15 min | krytyczny | `danaco-powiadom@` |
| `Watchdog` | `vector(1)` — zawsze aktywny | — | informacja | sonda zewnętrzna (decyzja „`Watchdog` i sonda zewnętrzna na serwer pomocniczy”) |

Alerty przedsionka mają etykietę `srodowisko!="produkcja"` i trafiają wyłącznie do raportu zbiorczego. Alerty własne architektur (na przykład `docs/architecture/memory.md`, krok „Obserwowalność i obciążenie” planu `memory`: skok odmów; `docs/architecture/workspace.md`, krok „Obserwowalność” planu `workspace`: outbox > 500) zostają w `observability/alerts.yml` repozytoriów, z adresatem według ważności z tej tabeli.

## 11. Powiadomienia o awariach

1. Jednostki systemd: każda usługa każdego repozytorium ma `OnFailure=danaco-powiadom@%n.service`; procesy kończące się na SIGTERM kodem 143 (Java, część Node) mają `SuccessExitStatus=143` (`AUDYT.md:182–185`). Szablon `danaco-nexus-builder-instance@.service` (instancje klientów) nie wysyła `OnFailure` do właściciela pojedynczo — awarię instancji zgłasza alert zbiorczy `BuilderInstanceFailed`, żeby upadek wielu instancji nie dał wielu wiadomości.
2. Alertmanager — odbiornik webhook `danaco-nexus-obs-powiadom` (nasłuch `127.0.0.1`, w `nexus-platform/obserwowalnosc/powiadom/`) — `systemctl start danaco-powiadom@alert-<alertname>-<component>.service`. Program `danaco-powiadom` (dziś `deploy/serwer/danaco-powiadom`, przenoszony do `nexus-platform/deploy/serwer/`) dostaje tryb alertu: dla nazwy jednostki z prefiksem `alert-` zamiast stanu jednostki wypisuje treść alertu (podsumowanie, wartość, czas rozpoczęcia, odsyłacz do pulpitu i do zapytania Lokiego po `trace_id`/`request_id`). Zostaje jedna droga wysyłki (`sendmail` — msmtp — Stalwart — alias `root`) i limit 1 wiadomość na godzinę na jednostkę.
3. Raport zbiorczy ostrzeżeń: `obs-raport` codziennie 07:00, jedna wiadomość z listą ostrzeżeń z 24 h tą samą drogą.
4. Kanał zapasowy dla awarii poczty: wiadomość przez Stalwarta nie dojdzie, gdy padł Stalwart. Sonda zewnętrzna na serwer pomocniczy (osobny blackbox i Alertmanager, sieć prywatna) sprawdza `Watchdog` i sondy publiczne (`danaco-nexus.pl`, SMTP 25) i wysyła przez zewnętrzny serwer SMTP — wybór dostawcy i kanału (SMS, push z rozstrzygnięcia „Powiadomienia w ekosystemie Nexus”) „NIEZNANE — do decyzji” właściciela (decyzja „Kanał zapasowy powiadomień przy awarii poczty”).
5. Strona stanu usług (rozstrzygnięcie „Wsparcie i eksploatacja”) czyta stan z Prometheusa (`probe_success` i aktywne alerty krytyczne) przez API `nexus-platform`; opis należy do rozstrzygnięcia „Wsparcie i eksploatacja”.

## 12. Uruchomienie zaplecza

| Usługa | Jednostka | Port (127.0.0.1) | Konfiguracja w `nexus-platform/obserwowalnosc/` | Retencja |
|---|---|---|---|---|
| Prometheus | `obs-prometheus` | 13000 | `prometheus.yml` (generowany z `uslugi/skladniki.json`), `rules/*.yml` | 30 dni |
| Alertmanager | `obs-alertmanager` | 13001 | `alertmanager.yml` | — |
| Loki | `obs-loki` | 13002 | `loki.yaml` | 30 dni produkcja, 7 dni przedsionki |
| Tempo | `obs-tempo` | 13003 (OTLP gRPC 13004, HTTP 13005) | `tempo.yaml` (z `nexus-mail-infra`) | 7 dni |
| Grafana | `obs-grafana` | 13006 | `grafana/` (provisioning) | — |
| blackbox_exporter | `obs-blackbox` | 13007 | `blackbox.yml` (moduły `http_2xx`, `smtp_banner`, `tls_connect` z `nexus-mail-infra` + `imap_banner`) | — |
| Alloy | `obs-alloy` | 13008 (interfejs i odbiór OTLP/HTTP) | `config.alloy` (journald — Loki, OTLP — Tempo, próbkowanie ogonowe) | — |
| node_exporter | `obs-node` | 13009 | kolektor plików tekstowych | — |

Dane zaplecza w `<katalog środowisk>/production/nexus-home/data/obserwowalnosc/<usługa>` (`docs/architecture/platform.md`, układ katalogów; nie na `/`); stos jako jednostki systemd jak reszta Nexusa, nie Docker Compose (decyzja „Zaplecze jako jednostki systemd na Nexus 1.0”); jedna instancja dla wszystkich środowisk z etykietą `srodowisko`. Instalacja programów przechodzi przez straż pakietów: nowe pakiety systemowe zatwierdza właściciel (sprawa „Pakiety systemowe: obserwowalność, `libseccomp`, Qdrant ≥ 1.11” planu głównego) — blokada zewnętrzna kroku „Zaplecze: jednostki `danaco-nexus-obs-*`”. Grafana dostępna tunelem SSH w etapie 1, w etapie 2 przez panel operatora w sieci prywatnej (`docs/architecture/platform.md` 5.6), z logowaniem OIDC Nexus Home i rolą operatora.

## Kroki wdrożenia, kryteria i nakład

Kroki wdrożenia tematu „Obserwowalność ekosystemu Nexus”. Nakład w osobodniach (od). Kryteria ukończenia są sprawdzalne maszynowo.

### Kroki wspólne (`nexus-platform`) i `nexus-home`

| Krok | Składnik | Opis | Zależności | Kryterium ukończenia | Nakład |
|---|---|---|---|---|---|
| `r12.01` | `platforma` | Warunek wejścia: naprawy audytu 06 dotyczące kontroli cyklicznej i powiadomień w obecnym układzie (timer kontroli, jednostki z szablonów, `SuccessExitStatus=143`, kontrola kolejki usuwania Sync) | naprawy audytu 06 w części „Usługi serwera, środowiska, panel operatora” planu platformy (kroki od „Serwer Caddy i diagnostyka” do „Porządek”) | `systemctl is-enabled kontrola` = `enabled`; `renderuj.py --sprawdz` bez różnic; próba `systemd-run … /bin/false` daje wiadomość | 0 (w planie naprawy) |
| `r12.02` | `platforma` | Moduł `observability` pakietu `nexus-api-contracts` (Python): formater JSON z polami z rozdziału „Dzienniki” (przeniesienie `logging_setup.py`), middleware ASGI `request_id`, rejestr metryk z prefiksem i metrykami wspólnymi oraz typów „zdarzenia”, „scheduler”, „modele w procesie”, „hosting”, konfiguracja OpenTelemetry (wybrane instrumentacje), `publish_event`/`consume_event` z `request_id` i kontekstem śladu (koperta z podrozdziału „Koperta zdarzeń i publikacja”, `traceparent` w polu wpisu strumienia — rozdział „Ślady OpenTelemetry”), szkielet `doctor` (przeniesienie `kontrole/__init__.py` i `run_checks`) z `--json` i plikiem tekstowym | kroki „`events-python`” i „`events-ts`” rozstrzygnięcia „Wspólne dane i synchronizacja” (biblioteki szyny `events-python`, `events-ts`) | testy pakietu ≥ 90% pokrycia; test: wpis dziennika zawiera wszystkie pola obowiązkowe; test maskowania (przeniesione testy `logging_setup`); `doctor --json` przechodzi `doctor.schema.json`; test: zdarzenie opublikowane i odebrane przez bibliotekę szyny ma ten sam `request_id` i `trace_id` | 6 |
| `r12.03` | `platforma` | Moduł `observability` pakietu `@nexus/api-contracts` (Node, `telemetry.ts` według ADR-0027 + dziennik JSON z tymi samymi polami) i moduł Go (`slog` JSON, `otelhttp`, metryki) | krok „Moduł `observability` pakietu `nexus-api-contracts` (Python)” (schemat pól) | testy jednostkowe obu pakietów; zgodność pól z testem wspólnym (plik wzorcowy wpisu) | 4 |
| `r12.04` | `platforma` | Zaplecze: jednostki `danaco-nexus-obs-*` (8 usług z rozdziału „Uruchomienie zaplecza”, porty 13000–13009), katalogi danych, Grafana z OIDC przez tunel SSH (etap 1) | zatwierdzenie pakietów przez właściciela; `tozsamosc` (klient OIDC Grafany) | `doctor` platformy: 8 jednostek aktywnych, `up{job="prometheus"} == 1`, Loki przyjmuje wpis próbny, Tempo zwraca ślad próbny, Grafana loguje kontem operatora | 5 |
| `r12.05` | `platforma` | Sekcja obserwowalności w rejestrze `uslugi/skladniki.json` (26 składników, procesy z portami metryk z rozdziału „Rejestr składników, procesów, typów i portów metryk” i Stalwart z metrykami natywnymi; nazwy jednostek wyłącznie `danaco-nexus-*`), generator `prometheus.yml`, sondy blackbox, Caddy: `X-Request-Id` i `traceparent` | krok „Zaplecze: jednostki `danaco-nexus-obs-*`” | `promtool check config` zielony; test generatora: rejestr — oczekiwane cele (w tym 9393, 9403, 9413, 9453, 9414, 9454); żądanie przez Caddy ma `X-Request-Id` w odpowiedzi | 2,5 |
| `r12.06` | `platforma` | Reguły wspólne (tabela z rozdziału „Alerty”), generator reguł SLO z `slo.yml`, testy `promtool test rules` | krok „Sekcja obserwowalności w rejestrze `uslugi/skladniki.json`” | `promtool test rules` z przypadkami dla każdego alertu z rozdziału „Alerty” zielony | 3 |
| `r12.07` | `platforma` | Alertmanager — `danaco-nexus-obs-powiadom` — `danaco-powiadom@` w trybie alertu; raport zbiorczy 07:00 | krok „Reguły wspólne” | alert wymuszony (`amtool alert add`) daje jedną wiadomość z odsyłaczem; ostrzeżenie trafia tylko do raportu | 2 |
| `r12.08` | `platforma` | Sonda zewnętrzna na serwer pomocniczy (blackbox + Alertmanager, `Watchdog`, kanał zapasowy) | sieć prywatna vRack/WireGuard; decyzja „Kanał zapasowy powiadomień przy awarii poczty” | zatrzymanie Prometheusa na Nexus 1.0 daje powiadomienie kanałem zapasowym w ≤ 15 min | 2 |
| `r12.09` | `platforma` | Pulpity przekrojowe (ekosystem, SLO, szyna zdarzeń, infrastruktura, budowa i wydania) i szablon pulpitu aplikacji | krok „Sekcja obserwowalności w rejestrze `uslugi/skladniki.json`” | provisioning wczytuje pulpity bez błędów (API Grafany `/api/search` zwraca 5 pulpitów + szablon) | 3 |
| `r12.10` | `platforma` | Akcja kontroli jakości `kontrola-obserwowalnosci` dla rozstrzygnięcia „Potok repozytoriów i wydań” (promtool, schemat `doctor`, test pól dziennika, gitleaks na `doctor --json`, macierz kontroli typu (wymaganie „kontrole typu” z rozdziału „`doctor` — kontrola gotowości”), test nazw i etykiet metryk względem rozdziału „Metryki obowiązkowe”) | kroki „Moduł `observability` pakietu `nexus-api-contracts` (Python)” i „Reguły wspólne” | akcja uruchomiona na repozytorium wzorcowym przechodzi; celowo zepsuty wpis dziennika i metryka HTTP z etykietą `status` ją zatrzymują | 2,5 |
| `r12.11` | `migracja` | Metryki wsadowe migracji (plik tekstowy), pulpit migracji na okres rozstrzygnięcia „Start bez migracji danych z Nexusa 1.0”, alert przerwania migracji | krok „Moduł `observability` pakietu `nexus-api-contracts` (Python)”, rozstrzygnięcie „Start bez migracji danych z Nexusa 1.0” | każdy skrypt migracji zapisuje `job_last_*`; pulpit pokazuje przebiegi próbne | 1 |
| `r12.12` | `home` | API `nexus-home` według standardu; `nexus-home doctor --ekosystem` (8 kontroli z rozdziału „`doctor` — kontrola gotowości”); kontrola jakości przed promocją budowy głównej (przechodzi tylko kod 0); metryki budowy głównej | kroki „Moduł `observability` pakietu `nexus-api-contracts` (Python)” i „Sekcja obserwowalności w rejestrze `uslugi/skladniki.json`”, rozstrzygnięcie „Potok repozytoriów i wydań” | na przedsionku ekosystemu `doctor --ekosystem --json` zielony; wymuszona niezgodność wersji składnika daje kod 1 i zatrzymuje promocję | 4 |

### Kroki w repozytoriach składników

Każdy krok obejmuje: bibliotekę obserwowalności, `/metrics` na porcie z rejestru dla każdego procesu składnika, `/health/live` i `/health/ready`, kontrole `doctor` typu (wymaganie „kontrole typu”) dla wszystkich typów procesów składnika, jednostkę kontroli z timerem (wymaganie „jednostka `danaco-nexus-<repo bez „nexus-”>-kontrola.service` + `.timer` co 5 min”), `observability/alerts.yml`, `observability/slo.yml`, `observability/dashboard.json`, akcję kontroli jakości (krok „Akcja kontroli jakości `kontrola-obserwowalnosci`”).

**Kryterium wspólne:** akcja `kontrola-obserwowalnosci` zielona; cel każdego procesu składnika `up == 1` na przedsionku; `doctor --ekosystem` na przedsionku zawiera składnik na zielono; kod składnika zgodny z ustaleniami podrozdziału „Stan ujednolicenia architektur składników” (punkty zdrowia `/health/live` i `/health/ready`, etykiety `{method,route,status_class}`, nazwy jednostek `danaco-nexus-*`, porty metryk z rozdziału „Rejestr składników, procesów, typów i portów metryk”, timer kontroli co 5 min, lista 31 metryk Agenta).

| Krok | Składnik | Zakres szczególny | Zależności | Kryterium szczegółowe | Nakład |
|---|---|---|---|---|---|
| `r12.13` | `mail` | mapowanie metryk Stalwarta na `nexus_mail_*`, sonda obiegu wiadomości (konto testowe, JMAP), moduł `imap_banner`, przeniesienie `alerts.yml` i pulpitu `nexus-mail.json` z `nexus-mail-infra`, `telemetry.ts` w control-plane i BFF | kroki od „Moduł `observability` pakietu `@nexus/api-contracts` (Node) i moduł Go” do „Reguły wspólne” | sonda obiegu raportuje sukces co 10 min; zatrzymanie Stalwarta na przedsionku wyzwala `MailPortDown` w teście `promtool` i na żywo | 5 |
| `r12.14` | `agent-nexus` | 31 rodzin metryk z rozdziału „Metryki Agenta Nexus” (tabela `docs/architecture/agent-nexus.md` z poprawkami etykiet), kolumny `request_id`/`traceparent` w `agent.runs` i `agent.tasks`, spany `run`/`task <job_type>`/`tool`/`program`, zmienne `DANACO_NEXUS_2_RUN_ID`, `DANACO_NEXUS_2_REQUEST_ID`, `TRACEPARENT` dla MCP i bwrap, typ „zdarzenia” dla `agent.event_outbox`, kontrole: klucz API (obecność sekretu), limit wydatków, serwer MCP (71 narzędzi), piaskownica, programy serwera; jednostka `agent-kontrola` | krok „Moduł `observability` pakietu `nexus-api-contracts` (Python)”, krok „Repozytorium `nexus-agent`” planu `agent-nexus`; wykonanie w kroku „Obserwowalność” planu `agent-nexus` (reguła odliczania) | ślad jednego przebiegu na przedsionku zawiera span żądania HTTP, łącze do spanu `run`, co najmniej jeden span `tool`; dziennik serwera MCP ma ten sam `run_id`; `( curl -s :9371/metrics; curl -s :9373/metrics ) \| grep -oE '^# TYPE nexus_agent_[a-z_]+' \| sort -u \| wc -l` = 31 i lista równa `observability/metryki.txt`; metryki „zużycie limitu wydatków klucza API Anthropic” i „błędy wywołań API Anthropic przez Agent SDK” bez etykiety klucza, konta i użytkownika; `/health/ready` 200, inne ścieżki zdrowia 404 | 6 |
| `r12.15` | `one` | Sync: typ API + kolejka usuwania; serwer aktualizacji: zmiana nazw `nexus_update_*` — `nexus_one_update_*` (podwójna emisja przez 1 wydanie), `otelhttp`; budowa: metryki plikowe; `telemetry.ts` według ADR-0027 | krok „Moduł `observability` pakietu `@nexus/api-contracts` (Node) i moduł Go” | `promtool check metrics` na `/metrics` serwera aktualizacji zielony; obie nazwy liczników obecne w wydaniu przejściowym | 4 |
| `r12.16` | `tozsamosc` | typ API; SLO 99,9%; metryki logowań (`login_total{method,result}`), MFA, cofnięć urządzeń; JWKS w `/health/ready` | krok „Moduł `observability` pakietu `nexus-api-contracts` (Python)” | sonda `/token` w SLO; alert `ScrapeFailing` krytyczny dla `nexus-identity` | 3 |
| `r12.17` | `platnosci` | typ API + worker + zdarzenia; metryki webhooków Stripe i ponawiania; `usage_reports_total{service}`; alert `BillingWebhookFailing`; przeniesienie kontroli `kontrole/platnosci.py` | krok „Moduł `observability` pakietu `nexus-api-contracts` (Python)” | test `promtool` alertu; kontrola `zdarzenia stripe` w `doctor --json` | 2,5 |
| `r12.18` | `cloud` | typ API + worker; kontrola `chmura` (z `doctor.py:152`), cron Nextcloud jako `last_success`, metryki zajętości i limitu miejsca planu | krok „Moduł `observability` pakietu `nexus-api-contracts` (Python)” | `CronJobMissed` dla crona Nextcloud w teście `promtool` | 2,5 |
| `r12.19` | `calendar` | typ API (JMAP kalendarz, zadania, notatki) | krok „Moduł `observability` pakietu `nexus-api-contracts` (Python)”, `mail` (krok obserwowalności składnika `mail` — metryki Stalwarta) | wspólne | 1,5 |
| `r12.20` | `contacts` | typ API | krok „Moduł `observability` pakietu `nexus-api-contracts` (Python)” | wspólne | 1,5 |
| `r12.21` | `photos` | typ API + worker miniatur | krok „Moduł `observability` pakietu `nexus-api-contracts` (Python)” | `queue_oldest_age_seconds` dla miniatur obecne | 2 |
| `r12.22` | `password` | typ API; metryki bez etykiet z danymi sejfu | krok „Moduł `observability` pakietu `nexus-api-contracts` (Python)” | test: `/metrics` nie zawiera identyfikatorów wpisów | 1,5 |
| `r12.23` | `wallet` | typ API | krok „Moduł `observability` pakietu `nexus-api-contracts` (Python)” | wspólne | 1,5 |
| `r12.24` | `chat` | typ API (WebSocket `stream_connections`) + worker push | krok „Moduł `observability` pakietu `nexus-api-contracts` (Python)” | metryka połączeń zmienia się w teście E2E | 2 |
| `r12.25` | `search` | typ API + worker indeksowania (`last_success`, zaległość indeksu) | krok „Moduł `observability` pakietu `nexus-api-contracts` (Python)” | wspólne + `CronJobMissed` indeksowania | 2 |
| `r12.26` | `witryna` | typ statyczny; sondy `/` i `/cennik`; metryki Caddy; metryki budowy w CI | krok „Sekcja obserwowalności w rejestrze `uslugi/skladniki.json`” | SLO witryny liczone na pulpicie SLO | 1 |
| `r12.27` | `design` | typ statyczny; metryki budowy pakietu w CI | krok „Akcja kontroli jakości `kontrola-obserwowalnosci`” | wspólne (bez portu metryk) | 0,5 |
| `r12.28` | `ai` | typ API; etykieta `mode` dla czatu, głosu, OCR | krok „Moduł `observability` pakietu `nexus-api-contracts` (Python)”, krok obserwowalności składnika `agent-nexus`; krok „Obserwowalność” planu `ai` | ślad czatu łączy `nexus-ai` z `nexus-agent` | 2 |
| `r12.29` | `memory` | API + worker `danaco-nexus-memory-worker` (port 9393: worker + zdarzenia, metryki indeksowania i czyszczenia z rozdziału „Metryki procesów usług Premium (zgodność z architekturami usług Premium)”); kontrola `qdrant` z kluczem (`doctor.py:260`); kontrola magazynu migawek sesji Agent SDK w `/health/ready`; SLO `/context`, indeksowanie; alerty `MemoryIndexLag`, `MemoryRevocationPurgeSlow` | krok „Moduł `observability` pakietu `nexus-api-contracts` (Python)”; krok „Obserwowalność i obciążenie” planu `memory` | `doctor` czerwony przy braku klucza Qdranta (test); cel `:9393` `up == 1`; `promtool test rules` dla dwóch alertów | 3 |
| `r12.30` | `workspace` | `danaco-nexus-workspace` (9401) + `danaco-nexus-workspace-events` (9403: typ zdarzenia, metryki `docs/architecture/workspace.md` + dopisane z rozdziału „Metryki procesów usług Premium (zgodność z architekturami usług Premium)”) + `danaco-nexus-workspace-terminal` (9404: API WebSocket, `stream_connections`, `terminal_sessions`); kontrole `outbox`, `konsument zdarzeń`, `piaskownica`; jednostka `workspace-kontrola` | krok „Moduł `observability` pakietu `nexus-api-contracts` (Python)”; wykonanie w kroku „Obserwowalność” planu `workspace` | wstrzymanie procesu zdarzeń na przedsionku na 6 min daje `EventOutboxStuck` (test `promtool` i na żywo); cele `:9406` i procesów `events`, `terminal` przedsionka (pula 9460–9499) `up == 1`; inne ścieżki zdrowia = 404 na trzech portach; `doctor --json` zawiera kontrole `outbox`, `konsument zdarzeń`, `piaskownica` | 2,5 |
| `r12.31` | `agents` | `danaco-nexus-agents` (9451) + `danaco-nexus-agents-scheduler` (9453: `scheduler_leader`, takt) + `danaco-nexus-agents-triggers` (9454: konsument); SLO wyzwalaczy; alerty `AgentsSchedulerLeader`, `AgentsTriggerLate` | krok „Moduł `observability` pakietu `nexus-api-contracts` (Python)”, krok obserwowalności składnika `agent-nexus`; wykonanie w kroku „Obserwowalność i kontrakt prywatności” planu `agents` | dwie instancje schedulera na przedsionku — `sum(nexus_agents_scheduler_leader) == 1`; zatrzymanie obu — alert w teście `promtool`; `agents-kontrola` co 5 min | 2,5 |
| `r12.32` | `builder` | `danaco-nexus-builder` (9411) + `danaco-nexus-builder-hosting` (9414: typ hosting, histogram TTFB) + `danaco-nexus-builder-worker` (9413: domeny, certyfikaty, instancje, zużycie); sonda instancji; sondy `tls_connect` hostingu; alerty `BuilderHostingErrors`, `BuilderCertificateExpiring`, `BuilderInstanceFailed`; budowy stron jako zadania agenta (`kind="program"`, `job_type="builder.site.build"`, `source_service="builder"`) | krok obserwowalności składnika `agent-nexus`; wykonanie w kroku „Obserwowalność i audyt” planu `builder` | cele `:9411`, `:9413`, `:9414` (produkcja) `up == 1`, port 9447 nieużywany; instancja zatrzymana na przedsionku daje `BuilderInstanceFailed` w ≤ 15 min; SLO TTFB liczone na pulpicie SLO | 2,5 |
| `r12.33` | `studio` | typ API (`danaco-nexus-studio`, 9421); rendery jako zadania agenta (`kind="program"`, `job_type=studio.<operacja>`, `source_service="studio"`) | krok obserwowalności składnika `agent-nexus`; wykonanie w kroku „Obserwowalność i retencja” planu `studio` | wspólne; w szczególności `curl -s :9426/health/live` = 404, `curl -s :9426/health/ready` = 200, brak etykiety `status` w `nexus_studio_http_requests_total` | 1 |
| `r12.34` | `video` | typ API + zdarzenia (`danaco-nexus-video`, 9431; outboxy `event`, `usage` w procesie API); rendery jako zadania agenta (`source_service="video"`) | krok obserwowalności składnika `agent-nexus`; wykonanie w kroku „Obserwowalność” planu `video` | `outbox_oldest_age_seconds{outbox="usage"}` obecne; `EventOutboxStuck` krytyczny dla `usage` w teście `promtool` | 1,5 |
| `r12.35` | `audio` | typ API + modele w procesie (decyzja „synteza i transkrypcja krótkich wypowiedzi w procesie audio”) + zdarzenia (`danaco-nexus-audio`, 9441); kontrola `transkrypcja` (z `doctor.py:204`) i kontrola wczytania modeli; `/health/ready` 503 do wczytania modeli; alert `AudioModelNotLoaded`; SLO syntezy krótkiej | krok obserwowalności składnika `agent-nexus`; wykonanie w kroku „Obserwowalność” planu `audio` | restart `danaco-nexus-audio` na przedsionku: `/health/ready` = 503 do chwili `model_loaded == 1` dla wszystkich modeli, potem 200 | 1,5 |
| `r12.36` | `platforma` | panel operatora (`nexus-mail-admin` — `nexus-platform`) jako typ API | krok „Moduł `observability` pakietu `nexus-api-contracts` (Python)” | wspólne | 1,5 |

### Reguła odliczania nakładu (pokrycie z planami usług Premium)

Kroki obserwowalności składników `agent-nexus`, `ai`, `memory`, `workspace`, `agents`, `builder`, `studio`, `video` i `audio` pokrywają się zakresem z krokami obserwowalności w planach usług Premium. Żeby nakład nie wszedł do planu głównego dwa razy, obowiązuje reguła:

1. Do planu głównego wchodzi **nakład kroku z planu składnika** — to jedyny krok wykonawczy obserwowalności w repozytorium składnika.
2. Krok obserwowalności tego składnika w tym rozdziale jest dla niego **standardem i kryterium odbioru** (zakres i kryteria dopisuje się do kroku planu składnika), a nie osobną pozycją nakładu.
3. Jeżeli zakres standardu obserwowalności wykracza poza zakres kroku planu składnika, różnica wchodzi do planu głównego jako **dopłata standardu obserwowalności** przypisana do kroku planu składnika: `dopłata = max(0; nakład standardu − nakład kroku składnika)`.
4. Gdy nakład kroku składnika jest większy niż nakład standardu obserwowalności, dopłata = 0, a kryteria standardu dopisuje się do kroku składnika.

| Krok obserwowalności składnika | Nakład standardu | Krok planu składnika | Nakład planu składnika | Dopłata standardu | Uzasadnienie dopłaty |
|---|---|---|---|---|---|
| `agent-nexus` | 6 | krok „Obserwowalność” planu `agent-nexus` | 6 (z dopłatą) | 3 (w planie `agent-nexus`) | kolumny kontekstu w `agent.runs`/`agent.tasks`, propagacja `DANACO_NEXUS_2_REQUEST_ID`/`TRACEPARENT` do MCP i piaskownicy, kontrole `doctor --json`, jednostka kontroli, plik wzorcowy 31 metryk |
| `ai` | 2 | krok „Obserwowalność” planu `ai` | 2 | 0 | — |
| `memory` | 3 | krok „Obserwowalność i obciążenie” planu `memory` | 3 | 0 | — |
| `workspace` | 2,5 | krok „Obserwowalność” planu `workspace` | 1 | 1,5 (doliczana w planie głównym: `workspace` 59) | kontrole `doctor` (outbox, konsument, piaskownica), jednostka kontroli, punkty zdrowia i porty metryk procesów `events` i `terminal` |
| `agents` | 2,5 | krok „Obserwowalność i kontrakt prywatności” planu `agents` | 4,5 | 0 | — |
| `builder` | 2,5 | krok „Obserwowalność i audyt” planu `builder` | 3 | 0 | — |
| `studio` | 1 | krok „Obserwowalność i retencja” planu `studio` | 2 | 0 | — |
| `video` | 1,5 | krok „Obserwowalność” planu `video` | 3 | 0 | — |
| `audio` | 1,5 | krok „Obserwowalność” planu `audio` | 3 | 0 | — |
| **Razem** | **22,5** | | | **4,5** | |

### Podsumowanie nakładu

| Składnik | Kroki standardu obserwowalności | Nakład standardu (osd) | Do planu głównego jako temat „Obserwowalność ekosystemu Nexus” (osd) | Kamień | Zależności wejściowe |
|---|---|---|---|---|---|
| `platforma` | kroki od „Warunek wejścia: naprawy audytu 06” do „Akcja kontroli jakości `kontrola-obserwowalnosci`” oraz krok obserwowalności składnika `platforma` (panel operatora) | 31,5 | 31,5 | zaplecze obserwowalności przed pierwszym składnikiem w produkcji wewnętrznej | rozstrzygnięcie „Potok repozytoriów i wydań” (kontrola jakości, artefakty), `tozsamosc` (klient OIDC Grafany), zatwierdzenie pakietów (sprawa „Pakiety systemowe: obserwowalność, `libseccomp`, Qdrant ≥ 1.11” planu głównego), sieć prywatna (sprawa „Sieć prywatna vRack i WireGuard” planu głównego), rozstrzygnięcie „Wspólne dane i synchronizacja” (biblioteka szyny) |
| `home` | krok „API `nexus-home` wg standardu” | 4 | 4 | `doctor --ekosystem` jako warunek promocji publicznej | rozstrzygnięcie „Potok repozytoriów i wydań” (`components.lock.json`) |
| `migracja` | krok „Metryki wsadowe migracji” | 1 | 1 | pulpit migracji przed oknem przełączenia migracji: tożsamość, płatności i profil Home | rozstrzygnięcie „Start bez migracji danych z Nexusa 1.0” |
| `tozsamosc`, `platnosci`, `witryna`, `design` | kroki obserwowalności składników `tozsamosc`, `platnosci`, `witryna` i `design` | 7 | 7 | „obserwowalność zielona na przedsionku” w kryterium wydania | krok „Moduł `observability` pakietu `nexus-api-contracts` (Python)” |
| aplikacje Free (10) | kroki obserwowalności składników `mail`, `one`, `cloud`, `calendar`, `contacts`, `photos`, `password`, `wallet`, `chat` i `search` | 23,5 | 23,5 | jak wyżej | rozstrzygnięcie „Wspólne dane i synchronizacja” (koperta i strumienie) |
| usługi Premium (9) | kroki obserwowalności składników `agent-nexus`, `ai`, `memory`, `workspace`, `agents`, `builder`, `studio`, `video` i `audio` | 22,5 | 0 (dopłaty 4,5 liczone w planach i wierszu `workspace` planu głównego) | jak wyżej | `agent-nexus` (zadania w tle), krok „Moduł `observability` pakietu `nexus-api-contracts` (Python)”, rozstrzygnięcie „Wspólne dane i synchronizacja” |
| **Razem** | 36 kroków | **89,5** | **67** | | |

Ścieżka krytyczna tematu: „Moduł `observability` pakietu `nexus-api-contracts` (Python)” (6) — „Zaplecze: jednostki `danaco-nexus-obs-*`” (5) — „Sekcja obserwowalności w rejestrze `uslugi/skladniki.json`” (2,5) — „Reguły wspólne” (3) — „Akcja kontroli jakości `kontrola-obserwowalnosci`” (2,5) — „API `nexus-home` według standardu” (4) = 23 osd; kroki składnikowe idą równolegle po kroku „Moduł `observability` pakietu `nexus-api-contracts` (Python)” i wchodzą do planów składników jako krok „obserwowalność” z kryterium wspólnym. Temat wykonuje zespół przekrojowy (plan wykonawczy `overview` (poza repozytorium), rozdział „Obsada”).

Ryzyka i blokady zewnętrzne: zatwierdzenie pakietów zaplecza przez właściciela (straż pakietów; sprawa „Pakiety systemowe: obserwowalność, `libseccomp`, Qdrant ≥ 1.11” planu głównego); sieć prywatna do serwer pomocniczy (vRack po restarcie 03.10 nie działa — sonda zewnętrzna z kroku „Sonda zewnętrzna na serwer pomocniczy” czeka; sprawa „Sieć prywatna vRack i WireGuard” planu głównego); wybór kanału zapasowego powiadomień (decyzja „Kanał zapasowy powiadomień przy awarii poczty” tego dokumentu); nazwy metryk Stalwarta do potwierdzenia na żywym serwerze (krok obserwowalności składnika `mail`); obciążenie pamięci serwera przez 8 nowych usług (pomiar w kroku „Zaplecze: jednostki `danaco-nexus-obs-*`”, limity `MemoryMax` w jednostkach).

## Rejestr decyzji

| Nr | Decyzja | Uzasadnienie | Odwracalna | Dotyczy |
|---|---|---|---|---|
| Decyzja 1 | Jeden standard obserwowalności dla 26 składników, wdrażany bibliotekami `nexus-platform` (Python, Node, Go), nie kopiowaniem kodu | trzy dzisiejsze podejścia (brak w Nexus AI, ADR-0027 w Nexus Mail, automatyczna instrumentacja w `nexus-account`) dają niespójne pola i nazwy | tak | `platforma` |
| D2 | Prefiks metryk z identyfikatora kodu składnika (`nexus-agent` — `nexus_agent_`, `nexus-identity` — `nexus_identity_`), zgodnie z `docs/architecture/overview.md`, podrozdziałem „Kontrola stanu, metryki i trasy operacyjne”; `migracja` — `nexus_migration_` | identyfikatory `tozsamosc`, `agent-nexus`, `migracja` dają nazwy polskie lub z myślnikiem, niedozwolonym w Prometheusie | tak (przed pierwszym wydaniem) | `platforma` |
| Decyzja 3 | Liczniki serwera aktualizacji Nexus One zmieniają nazwy na `nexus_one_update_*` z podwójną emisją przez jedno wydanie | spójność prefiksu bez utraty ciągłości wykresów | tak | `one` |
| Decyzja 4 | Zaplecze jako jednostki systemd na Nexus 1.0 (nie Docker Compose z `nexus-mail-infra`) | cały Nexus działa na systemd z `OnFailure=` i szablonami `deploy/systemd`; konfiguracje Prometheusa, blackboxa, Tempo, Alloy i pulpitów z `nexus-mail-infra` przechodzą bez zmian | tak | `platforma` |
| Decyzja 5 | Koperta zdarzeń (`docs/architecture/overview.md`, podrozdział „Koperta zdarzeń i publikacja”) niesie `request_id`; kontekst W3C `traceparent` jest polem wpisu strumienia obok `envelope`; `nexus-agent` przechowuje `request_id` i `traceparent` w `agent.runs` i `agent.tasks`; przebieg łączy się ze żądaniem łączem spanu | jedna korelacja żądanie — zdarzenie — przebieg bez zmiany koperty | tak | rozstrzygnięcie „Wspólne dane i synchronizacja” |
| Decyzja 6 | `user_id` (UUID) dozwolony w dziennikach i spanach, zakazany w etykietach metryk; e-mail nigdy | diagnostyka zgłoszeń klienta wymaga odnalezienia wpisów; liczność etykiet; zasada z `logging_setup.py` | tak | `docs/adr/0013-security-and-gdpr.md` (rozstrzygnięcie „Bezpieczeństwo i RODO ekosystemu Nexus”, retencja) |
| Decyzja 7 | `Watchdog` i sonda zewnętrzna na serwer pomocniczy jako jedyne wykrycie awarii samego monitoringu | Prometheus nie wykryje własnego upadku | tak | właściciel (sieć prywatna) |
| Decyzja 8 | Kanał zapasowy powiadomień przy awarii poczty: NIEZNANE — do decyzji właściciela (zewnętrzny SMTP, SMS albo push z rozstrzygnięcia „Powiadomienia w ekosystemie Nexus”) | jedyna dzisiejsza droga (`sendmail` — Stalwart) nie działa, gdy pada Stalwart | — | właściciel |
| Decyzja 9 | Dane obserwowalności (metryki, dzienniki, ślady) nie są objęte kopiami zapasowymi; retencja zastępuje kopię; żadnych kopii poza zatwierdzoną automatyzacją właściciela | dane odtwarzalne i krótkotrwałe; zasada właściciela o kopiach | tak | właściciel (rozstrzygnięcie „Wsparcie i eksploatacja”) |
| Decyzja 10 | `doctor` zostaje mechanizmem gotowości każdego składnika (wzorzec `nexus-ai/backend/nexus/doctor.py` i `kontrole/`), z dodanym `--json`, schematem i plikiem tekstowym dla Prometheusa; `doctor --ekosystem` w `nexus-home` jest kontrolą jakości przed promocją publiczną | mechanizm działa i jest znany; brakowało formatu maszynowego i agregacji | tak | `platforma` (rozstrzygnięcie „Potok repozytoriów i wydań”), `home` |
| Decyzja 11 | Ostrzeżenia nie wysyłają natychmiastowych wiadomości — tylko raport dobowy | fałszywe alarmy uczą ignorowania powiadomień (`AUDYT.md:185`) | tak | właściciel |
| Decyzja 12 | Grafana dostępna wyłącznie z logowaniem OIDC Nexus Home i rolą operatora; `/metrics` wyłącznie na `127.0.0.1` lub sieci prywatnej | metryki i dzienniki ujawniają strukturę systemu | tak | `tozsamosc` (rozstrzygnięcie „Jednolite logowanie i tożsamość”), `docs/adr/0013-security-and-gdpr.md` |
| Decyzja 13 | Porty metryk według rozstrzygnięć „Kontrola stanu i metryki” i „Porty”: `+1` procesu głównego, `+3`/`+4` procesów dodatkowych, przedsionki `+6`/`+8` i pula 9460–9499 (rozdział „Rejestr składników, procesów, typów i portów metryk”, załącznik „Porty, konta i bazy 26 składników”) | jeden blok portów na składnik; brak osobnej puli metryk | tak | `platforma` |
| Decyzja 14 | Nazwy metryk Agenta Nexus: obowiązuje jedna lista 31 rodzin z rozdziału „Metryki Agenta Nexus” — bieżąca tabela `docs/architecture/agent-nexus.md`, rozdział „Obserwowalność” (25) i metryki własne Agenta (6), bez nowych nazw ze standardu obserwowalności; poprawki wyłącznie etykiet: `process` w `build_info`, `job_type` i `source_service` w `jobs_total`, `job_type` w `job_duration_seconds`, `end_reason` w `runs_total`, metryki „zużycie limitu wydatków klucza API Anthropic” i „błędy wywołań API Anthropic przez Agent SDK” w miejsce metryk puli kont CLI, kubełki `start_seconds` i `run_first_event_seconds`, słownik `status` w `sandbox_starts_total`. Wycofana lista 18 nazw z wcześniejszej wersji standardu (`run_queue_wait_seconds`, `runs_active`, `tasks_total`, `cli_accounts_available`, `cli_accounts_cooling`, `cli_account_switches_total`, `sandbox_start_failures_total`, `sse_streams`, `watch_cancel_errors_total`); alerty `AgentApiSpendLimitReached`, `AgentApiSpendLimitNear`, `AgentApiKeyRejected`, `AgentSandboxFailing` i SLO Agenta przepisane na nazwy z tabeli Agenta; kryterium kroku „Obserwowalność” planu `agent-nexus` i kroku obserwowalności składnika `agent-nexus`: 31 rodzin z portów 9371 i 9373 | jedna lista nazw; właścicielem kodu jest `agent-nexus`, a jego tabela pokrywa wszystkie sygnały SLO i alertów standardu obserwowalności (limity wydatków i błędy API przez metryki „zużycie limitu wydatków klucza API Anthropic” i „błędy wywołań API Anthropic przez Agent SDK”, błędy piaskownicy przez `sandbox_starts_total{status="failed"}`) | tak (przed pierwszym wydaniem `nexus-agent`) | `agent-nexus` |
| Decyzja 15 | Metryki HTTP (`http_requests_total`, `hosting_requests_total`) mają etykietę `status_class`, nie `status`; `status` tylko w metrykach domenowych z zamkniętym słownikiem | liczność serii (pełne kody × trasy × metody) i jedna postać reguł SLO dla 26 składników | tak | usługi Premium |
| Decyzja 16 | Punkty zdrowia `/health/live` i `/health/ready` w każdym procesie z portem (rozstrzygnięcie „Kontrola stanu i metryki”, `docs/architecture/overview.md`, podrozdział „Kontrola stanu, metryki i trasy operacyjne”) | jeden moduł sondy blackbox i jedno zapytanie `doctor --ekosystem` dla wszystkich procesów | tak | wszystkie składniki |
| Decyzja 17 | Reguła odliczania nakładu: do planu głównego wchodzi nakład kroku obserwowalności z planu składnika, a ze standardu obserwowalności tylko dopłata `max(0; nakład standardu − plan składnika)` doliczana do tego kroku (krok „Obserwowalność” planu `agent-nexus` +3, krok „Obserwowalność” planu `workspace` +1,5); kroki obserwowalności składników są standardem i kryterium odbioru | jeden krok wykonawczy na składnik | tak | plany usług Premium |
| Decyzja 18 | Typy procesów „zdarzenia”, „hosting”, „scheduler”, „modele w procesie” z obowiązkowymi zestawami metryk i kontroli `doctor`; metryki typu „zdarzenia” generuje biblioteka w `publish_event`/`consume_event` | architektury usług Premium wprowadzają outboxy, konsumentów, dzierżawę schedulera, hosting i modele w pamięci API — bez wspólnego zestawu każdy składnik nazwałby je inaczej | tak | `platforma`, rozstrzygnięcie „Wspólne dane i synchronizacja” |
| Decyzja 19 | Instancje klientów Buildera (`danaco-nexus-builder-instance@<id>`) nie mają portu metryk ani instrumentacji kodu; stan zbiorczo z workera Buildera (`instances{app_type,status}`, `instance_probe_failures_total`), bez `OnFailure` do właściciela na instancję | kod aplikacji klientów jest zewnętrzny (WooCommerce, Odoo, EspoCRM i in.); identyfikator instancji w etykiecie zwiększa liczność; zbiorczy alert zamiast wiadomości na każdą instancję | tak | `builder` |
| Decyzja 20 | Nazwy jednostek systemd: proces główny `danaco-nexus-<repo bez „nexus-”>`, procesy dodatkowe `danaco-nexus-<repo bez „nexus-”>-<proces>` (`-worker`, `-events`, `-scheduler`, `-triggers`, `-hosting`, `-terminal`, `-indexer`, `-webhooks`, `-notifier@`, szablon `-instance@`), jednostka `doctor` `danaco-nexus-<repo bez „nexus-”>-kontrola` | zasady serwera (prefiks `danaco-`); jeden wzorzec dla rejestru i `OnFailure=` | tak | `platforma` |
| Decyzja 21 | Proces `danaco-nexus-workspace-terminal` jest osobnym celem Prometheusa (9404) typu API (WebSocket) z metryką `nexus_workspace_terminal_sessions` | proces trzyma sesje PTY w pamięci — jego upadek zrywa wszystkie terminale | tak | `workspace` |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
