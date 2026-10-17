# Plan wykonawczy — Nexus Video (`video`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `solutions/10-r10.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy okien O1–O3, kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `plan-wykonawczy-video.md` (para: `architektura-video.md`) |
| Składnik | `video` — Nexus Video, usługa Nexus Premium |
| Repozytorium | `nexus-ai/kod`, moduł `packages/video` (repozytorium wewnętrzne aplikacji `nexus-ai`; w `DanacoGroup/danaco-nexus-2.0` jako `nexus-ai/` przez git subtree) |
| Pozycja w tabeli składników | `n = 23` (`architektura-nexus.md` rozdz. 0.3); wartości — `architektura-video.md` rozdz. 0 |
| Warstwa | usługi Nexus Premium (warstwa 3): Agent Nexus, AI, Memory, Workspace, Builder, Studio, Video, Audio, Agents |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne i oznaczenia

Plan stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `architektura-nexus.md` (rozdz. 0.4 i zał. A); wartości składnika podaje `architektura-video.md` rozdz. 0. Kroki mają identyfikatory `video.01` …; zależności od innych planów zapisano identyfikatorami ich kroków, kroki rozwiązań przekrojowych — `r04.R01`, `r12.01`, `r13.01` … (`architektura-nexus.md` rozdz. 0.5).

## 1. Podsumowanie, etapy i kamienie milowe

| Pole | Wartość |
|---|---|
| Nakład składnika | **69,5 osobodnia** (kroki `video.01`–`video.18`) |
| Nakład r13 przypisany do składnika | 1 osobodzień netto (r13.13 0,5, r13.22 0,5) |
| Ścieżka krytyczna składnika | `video.01` → `.02` → `.03` → `.04` → `.06` → `.07` → `.08` → `.09` → `.12` → `.15` (oraz `.17`, `.18` przed `.15`) |
| Kolejność względem Audio | `video.01`–`video.04` przed `audio.01` (biblioteka `nexus-media-core` w produkcji wewnętrznej) |
| Wejście | kamienie fundamentu 1–3; `agent-nexus.07`, `.08`, `.09`, `.12`; `audio.05` (synteza w zadaniach dla lektora); `studio.12` (katalog działów `media`, `ruch`); `workspace.08` |

### 1.1 Etapy

| Etap | Kroki | Nakład (od) | Wynik etapu (kryterium) |
|---|---|---|---|
| E1. Repozytorium, oś czasu, schemat | `video.01`, `.02`, `.03` | 9 | potok `architektura-platforma.md` część W; `nexus_media.timeline` i `@nexus/media-timeline`; schemat `media` z migracjami (baza `nexus_video`) |
| E2. Silnik renderu | `video.04`, `.05`, `.06` | 15 | graf `ffmpeg` montażu; render klatek HTML; render referencyjny kampanii zgodny z wzorcem |
| E3. API, zadania agenta, Cloud, kredyty | `video.07`, `.08`, `.09`, `.10` | 16 | `/api/video/v1` (projekty, oś czasu z `If-Match`, rendery, operacje); zadania `kind=program`; klipy i wyniki w Cloud; kosztorys i rezerwacje |
| E4. Lektor, interfejs, narzędzia agenta, szablony | `video.11`, `.12`, `.13`, `.14` | 20,5 | lektor i napisy przez `nexus-audio`; moduł Video w powłoce z BFF; narzędzia `video_*`; szablony animacji |
| E5. Prywatność i dostęp z przestrzeni | `video.17`, `.18` | 5 | konsument `identity.account.deleted` z potwierdzeniem `receipts/video`, część eksportu; trasa dostępu do zasobu |
| E6. Wydanie i wygaszenie w Nexus AI | `video.15`, `.16` | 4 | metryki, `doctor`, runbook; artefakty `nexus-video`, `nexus-media-core` w kanale `wewnetrzna`, wpis w `components.lock.json`; zakładka „Montaż” usunięta z Nexus AI |

### 1.2 Kamienie milowe składnika

| Kamień | Warunek | Co odblokowuje |
|---|---|---|
| V1. `nexus-media-core` w produkcji wewnętrznej | `video.04` + wydanie pakietu | start `audio.01` |
| V2. Render jako zadania agenta | `video.08` | narzędzia `video_*`, film z albumu |
| V3. Video na produkcji wewnętrznej | `video.15` | wpis w `components.lock.json`; wygaszenie montażu w Nexus AI (`video.16`) |

## 2. Kroki wykonawcze

| Krok | Opis | Zależności | Kryterium ukończenia (maszynowe) | Nakład [osobodni] |
|---|---|---|---|---|
| `video.01` | Repozytorium `nexus-video` z szablonem potoku (`architektura-platforma.md` część W): kontrola jakości (ruff, mypy, pytest, eslint, tsc, vitest, gitleaks, osv-scanner, Trivy), budowa artefaktów (wheel `nexus-media-core`, wheel `nexus-video`, paczka `web/`), przedsionek składnika | `platforma` (`architektura-platforma.md` część W: szablon potoku, runner, rejestr artefaktów) | potok na pustym kodzie zielony przed scaleniem do `main`; artefakt z numerem wersji w rejestrze produkcji wewnętrznej | 2 |
| `video.02` | `nexus_media.timeline`: model osi czasu, JSON Schema, walidacja, wersja schematu; `@nexus/media-timeline` (typy TS z JSON Schema, `ffmpegTime`/`parseTime`/`formatTime`/`isVideo` przeniesione z `logic.ts`) | `video.01` | ≥ 40 testów jednostkowych (w tym odwzorowanie `Ujecie` → elementy osi czasu); `tsc --noEmit` bez błędów; zgodność schematu JSON z modelem Pydantic sprawdzana testem | 4 |
| `video.03` | Schemat `media`: modele SQLAlchemy, migracje Alembic, `media.usage_outbox`; tabele `app.event_outbox` i `app.processed_events` z wzorcowej migracji `nexus-api-contracts` (`architektura-nexus.md` zał. A.5) | `video.02`; `platforma` (PostgreSQL 5436, rola `nexus_video_migrator`) | `alembic upgrade head` i `downgrade base` na pustej bazie testowej bez błędów; test sprawdza obecność kluczy, indeksów i `check` z tabeli modelu danych | 3 |
| `video.04` | `nexus_media.ffmpeg`: graf montażu (zoompan, tpad/trim, overlay napisu, `drawtext` z `textfile`, `xfade` wbudowane i `xfade-danaco`, `adelay`, `sidechaincompress`, `loudnorm` dwuprzebiegowy), presety kodowania | `video.02` | testy złote: 6 ujęć (zdjęcia + klip krótszy od ujęcia) → `ffprobe` czas = suma − przejścia ± 1 klatka, 1080×1920 dla 9:16, `ebur128` −16 ± 0,5 LUFS, szczyt ≤ −1,5 dBTP; napis z „Zażółć gęślą jaźń” i cudzysłowem renderuje się bez błędu filtru | 6 |
| `video.05` | `nexus_media.frames`: render klatek strony HTML (protokół `__gotowe`, `__seek`, `__plan`, `__scena.czas`; N stron równolegle; znacznik `gotowe`); przypięta wersja `chrome` w artefakcie wydania | `video.02` | ta sama strona renderowana dwa razy daje identyczne sumy SHA-256 klatek 0, 450, 899; czas renderu 900 klatek 1080p na 6 wątkach ≤ 240 s | 4 |
| `video.06` | **Render referencyjny kampanii**: przeniesienie `kampania/zrodla` + zależności `film/zrodla` do `tests/reference/kampania/`, wzorce w Git LFS (`nexus-wiedza-16x9.mp4`, `.pl.srt`, `.en.srt`, `.pl.vtt`, `.en.vtt`, okładka); render materiału `wiedza 16x9` przez `nexus_media` z parametrami README (60 kl./s, H.264 CRF 16, AAC 256 kb/s, 48 kHz) | `video.04`, `video.05`; decyzja D-V5 (`design`: własność źródeł marki); test biblioteki w kontroli jakości repozytorium wg D-V9; ten sam render jako zadanie `nexus-agent` na przedsionku po `video.14` | test `test_render_kampania_wiedza_16x9`: `ffprobe` → `h264`, 1920×1080, `60/1`, czas 15,000 ± 0,017 s; VMAF względem wzorca ≥ 95 (`ffmpeg-quality-metrics`), 5% najgorszych klatek ≥ 90; `ebur128` I = −15,8 ± 0,3 LUFS, szczyt ≤ −1,5 dBTP; napisy PL/EN SRT i VTT identyczne bajtowo ze wzorcem; okładka (klatka 2,6 s) SSIM ≥ 0,99 względem wzorca | 5 |
| `video.07` | Usługa API `/api/video/v1` (projekty, oś czasu z `If-Match`, klipy, rendery, operacje, szablony, limity, kosztorys); autoryzacja OIDC, zakres `nexus.video`, 402, 404 dla cudzych zasobów | `video.03`; `tozsamosc` (JWKS, zakresy), `platnosci` (oświadczenia planu) | testy kontraktowe (schemathesis na OpenAPI) bez błędów; testy: token Free → 402 z treścią kontraktu, token innego użytkownika → 404 na każdej trasie z `{id}` | 5 |
| `video.08` | Integracja z zadaniami `nexus-agent` wg kontraktu `architektura-agent-nexus.md`: `nexus_media.agent_tasks` (zadania `kind=program` w kształcie `JobRequest`/`JobSpec` `architektura-agent-nexus.md` rozdz. 8.2 — `steps[]` (kontrakt 1–20, szablony najwyżej 8), `job_type`, `job_type_version`, `subject_id`, `limits.timeout_s`, `Idempotency-Key`, `source_service=video`, `output_folder`, `network=none`), `media.render_tasks`, odbiór `agent.task.completed`/`failed`/`cancelled` z szyny, SSE postępu z `GET /api/agent/v1/tasks/{task_id}/events`, anulowanie przez `POST /api/agent/v1/tasks/{task_id}/cancel`, wymiana tokenu na odbiorcę `nexus-agent`; plik `allowlist/video.yaml` w artefakcie | `video.07`; `agent-nexus.09` (zadania `kind=program` z `steps[]`, `/tasks`, `agent.service_program_allowlist`), `agent-nexus.08` (zdarzenia `agent.task.*`, w tym `cancelled`, na szynie); `tozsamosc` (wymiana tokenu RFC 8693) | E2E na przedsionku: render 3 ujęć (preset `web-h264`) → w `agent.tasks` jedno zadanie `kind=program`, `job_type=media.render`, `source_service=video`, `payload.steps` = [`ffmpeg`, `MP4Box`] (zapytanie `GET /api/agent/v1/tasks/{task_id}`), render `succeeded` po zdarzeniu `agent.task.completed`; test statyczny `agent_tasks.py`: brak wartości `kind` spoza `program`/`tool` i brak planu > 8 kroków (plan 9-krokowy → `422 too_many_steps` bez wywołania `architektura-agent-nexus.md`); `nexus-agent-admin allowlist sync` na przedsionku przyjmuje `allowlist/video.yaml` (kod 0), a program spoza listy w kroku → 403 `brak-uprawnien` (`reason` = `program_not_allowed`); SSE dostarcza ≥ 3 zdarzenia `task.progress` i wznawia się po zerwaniu (`Last-Event-ID`); anulowanie w trakcie → `POST …/tasks/{task_id}/cancel` w dzienniku, stan `cancelled` w ≤ 10 s po zdarzeniu szyny `agent.task.cancelled`, `systemctl list-units 'nexus-agent-task-*'` bez jednostki zadania | 5 |
| `video.09` | Cloud: klipy z Nexus Cloud, wyniki do `Nexus/Video/<projekt>/`, obsługa braku miejsca i usuniętych plików | `video.08`; `cloud` (API plików, zdarzenie `cloud.file.deleted`) | E2E: wynik renderu widoczny w Cloud pod `Nexus/Video/…` z poprawnym rozmiarem; przy pełnym limicie render kończy się `failed` z `error_code=storage_quota`; usunięcie pliku źródłowego → klip `missing` | 3 |
| `video.10` | Kredyty i limity: kosztorys z cennika `nexus-billing` (`renders:estimate`), przekazanie `billing {service:"video", estimate_credits, units}` w `POST /tasks`, przyjęcie `credits_charged`/`usage` z `agent.task.completed`, limity planu (tabela w architekturze); brak własnego raportu zużycia w `video` | `video.08`; `agent-nexus.07` (rozliczenie zadań z `billing.service` i `billing.units`); `platnosci` (cennik usługi `video`) | test na przedsionku: render 30 s → w `nexus-billing` dokładnie jeden wpis zużycia z `service=video` i kluczem `<task_id>` (zapytanie do API zużycia); w `media.usage_outbox` zero wierszy z `service='video'` (ograniczenie `check service = 'audio'`); konto bez kredytów → 402 `brak-kredytow` przed startem; przekroczenie długości → 422 z `limit` w treści przed startem; błąd serwera w zadaniu po dwóch krokach → `credits_charged` = koszt dwóch wykonanych kroków, reszta rezerwacji zwolniona; błąd przed startem pierwszego kroku → `credits_charged=0` | 3 |
| `video.11` | Lektor i napisy przez `audio`: element `voice_line` → `POST /api/audio/v1/speech/jobs`; napisy `sidecar`/`burned` z `/transcripts/{id}/segments` | `video.08`, `audio.05`, `audio.06` | E2E (port testu z CHANGELOG): film z 3 zdaniami lektora po polsku → transkrypcja wyniku zwraca rdzenie słów wszystkich 3 zdań w kolejności ujęć; podkład pod lektorem ściszony (RMS podkładu w oknie lektora ≤ −9 dB względem okna bez lektora) | 3 |
| `video.12` | Interfejs `web/` i BFF: logowanie klienta poufnego `nexus-video-web`, sesja w Valkey, ciasteczko `__Host-nexus_video_session`, `X-Nexus-Request` i kontrola `Origin`, trasy powłoki (zał. A.9: `shell/context`, `shell/preferences`, `shell/suggest`, `shell/avatar`, `auth/login`, `auth/callback`, `auth/logout`), pośrednik `/api/video/v1/agent/*` (wymiana tokenu RFC 8693, SSE bez buforowania); projekty, montaż (port `Montaz.tsx`), oś czasu, podgląd klatki, lista renderów, operacje na nagraniu wideo; komponenty `nexus-design`, powłoka Nexus Home | `video.07`; `design.10`, `home.15`, `tozsamosc` (klienci `nexus-video-web`, `nexus-video-service`) | Playwright E2E: wgranie 4 zdjęć z Cloud, zmiana kolejności, „Złóż film” → render `succeeded` i odtwarzacz z wynikiem; żadne żądanie przeglądarki nie zawiera nagłówka `Authorization`; `shell/context` zgodny ze schematem; żądanie zmieniające stan bez `X-Nexus-Request` → 403; vitest (port `montaz.test.tsx`) zielony; axe-core bez naruszeń WCAG 2.2 AA | 9,5 |
| `video.13` | Narzędzia Agenta Nexus dla video (`video_project_create`, `video_timeline_put`, `video_render_start`, `video_render_status`) rejestrowane w `nexus-agent` | `video.07`; `agent-nexus` (rejestracja narzędzi usług Premium) | E2E: przebieg agenta z poleceniem „złóż rolkę 9:16 z tych 5 zdjęć” tworzy projekt z osią czasu ważną wg `timeline:validate` i render `succeeded`; agent nie woła `run_program` z `ffmpeg` bezpośrednio (sprawdzenie w dzienniku przebiegu) | 3 |
| `video.14` | Szablony animacji: animacja tematyczna (wzór kampanii, HTML), animacja objaśniająca (`manim`), animacja Lottie (`anim-klatki`/`lottie-convert`) | `video.05`, `video.08`; `agent-nexus.09` (`steps[]`, kontrakt 1–20 kroków) | każdy szablon renderuje się w E2E (jedno zadanie wielokrokowe `nexus-agent`: HTML 3 kroki, `manim` 2, Lottie 2) do MP4 o zadanym czasie ± 1 klatka; test walidacji: liczba kroków każdego szablonu ≤ 8; render referencyjny kampanii (`video.06`) powtórzony jako zadanie `nexus-agent` na przedsionku spełnia te same progi VMAF, LUFS i czasu; `manim` bez `MathTex` sprawdzone testem walidacji szablonu | 5 |
| `video.15` | Obserwowalność (metryki z architektury, dzienniki JSON), `doctor`, runbook, jednostki `danaco-nexus-video.service` (port metryk 9431) i `danaco-nexus-video-kontrola.service`/`.timer` z `OnFailure=danaco-powiadom@%n.service` (`solutions/12-r12.md` R5, D-11), wydanie: przedsionek → produkcja wewnętrzna → wpis aplikacji `nexus-ai` w `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`), cofnięcie; manifest `deploy/artifact.json` z `nexus_media_core` i `media_schema_head` | `video.12`, `video.17`, `video.18`; `platforma` (`architektura-platforma.md` część W: kontrola zgodności `nexus-media-core` w budowie głównej — `solutions/11-r11.md` W-R11-1, format `components.lock.json`); `solutions/12-r12.md` `r12.34` | `doctor` zwraca `ok` na przedsionku; `systemctl is-enabled danaco-nexus-video-kontrola.timer` = `enabled`, `systemctl list-units 'nexus-video-*'` puste (brak jednostek bez prefiksu); reguły alertów Prometheus ładują się (`promtool check rules`); próba cofnięcia na przedsionku przywraca poprzednią wersję w ≤ 60 s; `artifact.json` przechodzi walidację schematu JSON i `nexus_media_core` w nim = wersja wheel zbudowanego w tym samym przebiegu potoku; PR z wpisem `video` w `components.lock.json` przechodzi walidację schematu pliku i budowę główną na przedsionku ekosystemu | 3 |
| `video.16` | Wygaszenie montażu i operacji wideo w Nexus AI: usunięcie zakładki „Montaż” i akcji wideo z `modules/studio` (zmiana w `nexus-ai` przez `architektura-ai.md`), przekierowanie do Nexus Video | `video.15`, `audio.15`; `ai` (`architektura-ai.md`) | w budowie głównej brak modułu `studio` w Nexus AI; test E2E przełącznika aplikacji otwiera Nexus Video | 1 |
| `video.17` | Kontrakt prywatności (`architektura-video.md` rozdz. 7, rozstrzygnięcia wiążące 4 i 5): konsument `identity.account.deleted` (grupa `video.events`) z potwierdzeniem `POST /api/identity/v1/internal/deletions/{sub}/receipts/video`, przy błędzie informacyjne `video.account.purge_failed`, metryka `nexus_video_account_purges_total`, wpis `account.purged` w `media.audit_log`; konsument `identity.account.export_requested` z częścią `PUT /api/identity/v1/internal/exports/{export_id}/parts/video` (ZIP, `README.txt`, `Repr-Digest`, 72 h); `media.audit_log` z łańcuchem skrótów i `audit_forwarder`, RLS; kod wspólny `nexus_media.privacy` | `video.09`; `r13.03`, `r13.13` (`solutions/13-r13.md`: pakiet `nexus_security.audit`, testy kontraktowe `prywatnosc`); `tozsamosc` (`architektura-tozsamosc.md` A.8: `deletion_consumers`, trasy `receipts` i `parts`, klient `nexus-video-service`) | testy kontraktowe `prywatnosc` z pakietu `solutions/13-r13.md` zielone; test: konto z 2 projektami, 3 renderami i powiązaniem z przestrzenią → zdarzenie `identity.account.deleted` → potwierdzenie `receipts/video` z `result=deleted`, 0 wierszy konta `service='video'` w tabelach `media.*` (poza `audit_log` i `privacy_requests`), licznik `nexus_video_account_purges_total{result="deleted"}` +1; to samo zdarzenie drugi raz → jedno potwierdzenie, bez zmian; wiersze `service='audio'` tego konta w bazie testowej nietknięte; kontrola jakości `wycofane-nazwy` (`architektura-nexus.md` rozdz. 18) bez trafień w `service/ packages/`; eksport: archiwum części zawiera `project.json`, wszystkie `timeline-v<n>.json` ważne wg `schema/timeline-1.json`, `Repr-Digest` zgodny z treścią; `doctor audit` — łańcuch `component='video'` ciągły; rola aplikacji: `UPDATE media.audit_log` → błąd uprawnień | 3 |
| `video.18` | Dostęp z przestrzeni Workspace: `GET /api/video/v1/internal/resources/{resource_type}/{resource_id}/access`, `media.workspace_links` z `workspace.resource.attached`/`detached`/`workspace.workspace.deleted`, nagłówek `X-Nexus-Workspace` w trasach publicznych, zdarzenia `video.project.deleted`/`video.render.deleted` z `resource_type`, `resource_id` | `video.07`; `workspace.08` (`architektura-workspace.md`: katalog typów zasobów, konsumenci zdarzeń usunięcia) | test integracyjny z `nexus-workspace` na przedsionku: dołączenie projektu użytkownika A do przestrzeni → B (`viewer`) czyta oś czasu (200), `PUT …/timeline` → 404, B (`editor`) uruchamia render (kredyty B); C spoza przestrzeni → 404 na każdej trasie z `{project_id}`; trasa `…/access` z tokenem użytkownika → 401; usunięcie projektu → w `workspace_resources` `deleted_at` ustawione w < 5 s | 2 |
| | **Razem** | | | **69,5** |

### 2.1 Ryzyka i blokady zewnętrzne (video)

| Ryzyko | Wpływ | Działanie |
|---|---|---|
| Serwer bez GPU: render klatkowy ok. 5 kl./s (F7), programy ciężkie równolegle dzielą procesor (bez kolejki) | wolniejsze rendery w godzinach szczytu, wyczerpanie pamięci serwera | limity długości animacji, kosztorys przed startem, limity pamięci jednostek, alert przy zajętości ≥ 70%; decyzja o osobnej maszynie renderującej — do `platforma` |
| Determinizm renderu zależy od wersji Chrome i krojów | test referencyjny chwiejny po aktualizacji programów | wersja `chrome` przypięta w artefakcie; próg VMAF zamiast zgodności bitowej MP4; zgodność bitowa tylko dla klatek PNG w obrębie jednej wersji |
| Licencja Remotion (opis programu: firma > 3 osób) | blokada szablonów React | D-V6: Remotion poza usługą do decyzji właściciela; szablony HTML przez własny render klatek |
| Źródła kampanii poza gitem i bez kopii (F9) | utrata przypadku testowego | `video.06` przenosi je do repozytorium jako pierwszy krok testu referencyjnego |
| Rozjazd README kampanii i `zbuduj.sh` (F8) | niejasny wzorzec | wzorcem są gotowe pliki i README (60 kl./s, CRF 16) — D-V7 |
| Blokady zewnętrzne | — | brak (wszystkie programy na serwerze; Git LFS na GitHubie `DanacoGroup` — do potwierdzenia limitu przestrzeni LFS w `architektura-platforma.md` część W) |

### 2.2 Wydanie (video)
Artefakty: wheel `nexus-media-core` (konsumowany przez `nexus-audio`), wheel `nexus-video`, wheel `nexus_video_agent_tools` (przypinany przez budowę główną także w `nexus-agent`, punkt wejścia `nexus_agent.tools`), plik `allowlist/video.yaml`, paczka `web/` (moduł powłoki), jednostki `danaco-nexus-video.service` (+ `danaco-nexus-video-przedsionek.service`) i `danaco-nexus-video-kontrola.service`/`.timer`, migracje schematu `media`, `deploy/artifact.json`. Kontrola jakości: testy jednostkowe, kontraktowe, `test_render_kampania_wiedza_16x9`, E2E `video.08`–`video.12`. Przedsionek składnika → produkcja wewnętrzna (wersja niezmienna, dowiązanie, cofnięcie przez `rename` wg `deploy/wydania`). Migracje schematu wyłącznie wstecznie zgodne (dodawanie kolumn i tabel), bo cofnięcie nie cofa schematu.

Przypięcie w budowie głównej: po promocji do produkcji wewnętrznej potok wydań zmienia wpis aplikacji `nexus-ai` (z modułem `video`) w **`components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`)** (wersja `<RRRRMMDD>-<GGMMSS>-<commit>`, suma SHA-256 artefaktu; format pliku — `architektura-platforma.md` część W, `architektura-workspace.md` D16); zmiana wpisu uruchamia budowę główną i przedsionek ekosystemu `test.danaco-nexus.pl`. Wersja `nexus_video_agent_tools` w `nexus-agent` pochodzi z tego samego wpisu (`architektura-agent-nexus.md` rozdz. 2: pakiety przypięte w budowie głównej).

Kryterium kontroli jakości budowy głównej (`solutions/11-r11.md` W-R11-1, sprawdzenie zgodności D-V1/D-V2): skrypt kontroli jakości budowy głównej czyta `deploy/artifact.json` artefaktów `nexus-video` i `nexus-audio` w wersjach z `components.lock.json` i odrzuca budowę, gdy (1) `nexus-video.nexus_media_core` ≠ `nexus-audio.nexus_media_core` (wersje muszą być identyczne — jeden kod schematu, napisów i grafu miksu w całym ekosystemie), albo (2) `nexus-audio.media_schema_required` > `nexus-video.media_schema_head` (audio wymaga migracji, której wydanie video nie zawiera). Test kontroli jakości: manifest z wersjami `1.4.0`/`1.4.1` → budowa czerwona z komunikatem wskazującym oba składniki; manifest zgodny → zielona. Wydanie nowej wersji `nexus-media-core` wymaga więc wydania obu składników z tą samą wersją przed promocją do budowy głównej.

### 2.3 Dane do migracji (`solutions/10-r10.md`)
Montaż nie ma danych trwałych (stan w React, F2) — nic do przeniesienia. Wyniki dawnych montaży są plikami w rozmowach Nexus AI i przechodzą z rozmowami (`agent-nexus`/`memory`).

## 3. Repozytorium i potok wydań

Potok według `architektura-platforma.md` część W: moduł `packages/video` aplikacji `nexus-ai` przechodzi kontrolę jakości na serwerze profilem swojej części i wchodzi do wydania całej aplikacji `nexus-ai` (`architektura-nexus.md` rozstrzygnięcie 29); wersję aplikacji przypina `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`).

| Etap | Co się dzieje | Kryterium przejścia (maszynowe) |
|---|---|---|
| 1. Gałąź kroku w `nexus-ai/kod` (moduł `packages/video`) | kontrola jakości na serwerze (`repozytorium/wydania/budowa/kontrola-kroku.sh`) → `nexus-wydania kontrola --profil premium`: lint, typy, testy jednostkowe i kontraktowe (`nexus-platform/pakiety`: problem+json, `X-Request-Id`, 404 dla cudzego zasobu, 402 `wymagany-premium` dla konta `free`), gitleaks, osv-scanner, Trivy, semgrep, kontrola schematów `app.manifest.json` i `extensions.json`, akcja `kontrola-obserwowalnosci` (`solutions/12-r12.md`), testy kontraktowe `izolacja`, `kody-odpowiedzi`, `prywatnosc` (`solutions/13-r13.md`) | `raport-kontroli.json` bez błędów; kontrola jakości czerwona blokuje scalenie |
| 2. Scalenie do `main` | scalenie lokalne do `main` w `nexus-ai/kod` po zielonej kontroli jakości wszystkich części aplikacji (`repozytorium/wydania/budowa/scal-krok.sh`, bez PR); budowa artefaktu całej aplikacji `nexus-ai` wersji `<RRRRMMDD>-<GGMMSS>-<commit 8 znaków>` z `manifest.json`, `MANIFEST.sha256`, SBOM; przesyłka `nexus-ai--<wersja>` do skrzynki przyjęć `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/incoming/` | przyjęcie podpisuje manifest; zdarzenie `platform.release.accepted` |
| 3. Przedsionek składnika | `nexus-platform uslugi zainstaluj` w środowisku `przedsionek` (`video.przedsionek.danaco-nexus.pl`, porty 9435/9436), migracje rolą `nexus_video_migrator`, test dymny `GET /health/ready` i logowanie kontem testowym (`GET /api/video/v1/me` albo sondy z `smoke.probes`), E2E składnika z atrapami sąsiadów | `platform.release.staged` z wynikiem dymu; E2E zielone |
| 4. Produkcja wewnętrzna | `nexus-wydania promuj` do kanału `wewnetrzna` rejestru (`/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/apps/ai/versions/<wersja>/files`), obserwacja po promocji | `platform.release.promoted`; potok aktualizuje wpis aplikacji w zamku ekosystemu |
| 5. Aplikacja w budowie głównej | potok zmienia wpis aplikacji `nexus-ai` w `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`); `nexus-wydania ekosystem sprawdz` weryfikuje zamek, kontrakty, `registry/apps.json` i `registry/extensions.json`; potem złożenie ekosystemu i przedsionek ekosystemu (`test.danaco-nexus.pl`, E2E przekrojowe), potem promocja publiczna | `platform.ecosystem.staged`, E2E przekrojowe zielone; `platform.ecosystem.promoted` |
| Cofnięcie | składnik: przełączenie dowiązania `aplikacja/<srodowisko>/video/biezaca` na poprzednią wersję z rejestru (`platform.component.rolled_back`); ekosystem: poprzednia wersja zamka (`platform.ecosystem.rolled_back`); migracje wyłącznie addytywne w obrębie jednego wydania | czas cofnięcia < 2 min, test dymny zielony po cofnięciu |

Szczegóły artefaktów, testów E2E kontroli jakości i cofnięcia właściwe dla składnika podaje rozdział „Kroki wykonawcze” (podrozdziały o wydaniu).

Wartości z rejestru składników `nexus-platform/uslugi/skladniki.json` według `architektura-nexus.md` rozdz. 8.2–8.3 i rozstrzygnięć wiążących 11 i 12; pozycja w rejestrze `n` = 23. Blok portów `9200 + 10·n` = 9430–9439: produkcja `+0` (HTTP) i `+1` (port wewnętrzny z `/metrics`), przedsionek składnika `+5` / `+6`, przedsionek ekosystemu (`test`) `+7` / `+8`.

| Element | Wartość |
|---|---|
| Repozytorium | `nexus-ai/kod`, moduł `packages/video` (gałąź `main`, scalanie lokalne po zielonej kontroli jakości; wydanie z całą aplikacją `nexus-ai`) |
| Konta systemowe | `nexus-video` (produkcja), `nexus-video-test` (przedsionek ekosystemu), `nexus-video-przedsionek` (przedsionek składnika) |
| Baza PostgreSQL | `nexus_video` (klaster produkcji 5436), role `nexus_video_app` (DML) i `nexus_video_migrator` (DDL, tylko jednostka `danaco-nexus-video-migracje`); przedsionek ekosystemu `nexus_video_test`, przedsionek składnika `nexus_video_przedsionek` (klaster 5434) |
| Valkey | użytkownik ACL `nexus_video`, klucze `video:*`, strumień `nexus:events:video`; przedsionek ekosystemu `nexus_video_test`, `test:video:*`; przedsionek składnika `nexus_video_przedsionek`, `przedsionek:video:*` |
| Qdrant | — |
| Host i trasy publiczne | `video.danaco-nexus.pl` — `/` (moduł interfejsu w powłoce Nexus Home), `/api/video/v1/*` (wariant poddomen; w wariancie ścieżek `https://danaco-nexus.pl/video/` i ten sam prefiks API — decyzja właściciela, rozstrzygnięcie 18); przedsionek ekosystemu `video.test.danaco-nexus.pl`, przedsionek składnika `video.przedsionek.danaco-nexus.pl` |
| Trasy wewnętrzne | `/api/video/v1/internal/*` i `/metrics` na porcie wewnętrznym `+1` (`127.0.0.1`), poza Caddy; `/health/live` i `/health/ready` na porcie HTTP (Caddy odpowiada na nie `404` z zewnątrz) |
| Sekrety | `/etc/danaco/nexus-home/<srodowisko>/video/secrets/` (pliki 0600), do procesu przez `LoadCredential` |
| Inne zasoby | rendery wykonuje `nexus-agent` jako zadania w tle (bez kolejki); bez własnego procesu roboczego (korekta wiersza `architektura-platforma.md` część E 5.3) |

| Jednostka | Rola | HTTP / wewn. (produkcja) | Metryki (produkcja) | HTTP / wewn. (przedsionek ekosystemu) | Metryki (przedsionek ekosystemu) | HTTP / wewn. (przedsionek składnika) | Metryki (przedsionek składnika) |
|---|---|---|---|---|---|---|---|
| `danaco-nexus-video` | API projektów, osi czasu, renderów i operacji; wysyłka `event_outbox` | 9430 / 9431 | 9431 | 9437 / 9438 | 9438 | 9435 / 9436 | 9436 |

Jednostki przedsionka ekosystemu mają przyrostek `-test`, przedsionka składnika `-przedsionek`; każda jednostka ma `OnFailure=danaco-powiadom@%n.service` i limity z rejestru.

## 4. Wkład do planu głównego i zależności między składnikami

| Składnik | Łączny nakład [osobodni] | Kroki na ścieżce krytycznej | Kamień milowy „składnik na produkcji wewnętrznej” | Zależności wejściowe od fundamentu i aplikacji Free |
|---|---|---|---|---|
| `video` | 69,5 | `video.01` → `video.02` → `video.03` → `video.04` → `video.06` → `video.07` → `video.08` → `video.09` → `video.12` → `video.15` (oraz `video.17`, `video.18` przed `video.15`) | `video.15` zakończony: render referencyjny kampanii zielony w kontroli jakości, E2E montażu z Cloud przez zadania `nexus-agent` zielone, testy kontraktowe `prywatnosc` i dostępu z przestrzeni zielone, `artifact.json` z wersją `nexus-media-core`, artefakty w rejestrze produkcji wewnętrznej, wpis `video` w `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`) scalony i budowa główna zielona, jednostki `danaco-nexus-video-*` aktywne | `platforma` (potok i rejestr `architektura-platforma.md` część W, PostgreSQL, obserwowalność `solutions/12-r12.md`; kryterium zgodności `nexus-media-core` w budowie głównej — `solutions/11-r11.md` W-R11-1; format `components.lock.json`), `tozsamosc` (OIDC, zakresy `nexus.video`, `nexus.video.internal`, klienci `nexus-video-web` i `nexus-video-service`, wymiana tokenu RFC 8693; procedura usunięcia konta i eksportu `architektura-tozsamosc.md` A.8 z wierszem `video` w `deletion_consumers`), `platnosci` (oświadczenia planu, cennik usługi `video` do kosztorysu), `design` (`design.10` komponenty i powłoka; własność źródeł kampanii), `home` (`home.15` trasy powłoki, `components.lock.json`), `cloud` (API plików, `cloud.file.deleted`), szyna `solutions/04-r04.md` |

Zależności między usługami Premium (krok dostawcy → krok odbiorcy):

| Dostawca | Krok dostawcy | Odbiorca w `architektura-video.md` | Blokuje? |
|---|---|---|---|
| `agent-nexus` (`architektura-agent-nexus.md`) | `agent-nexus.09` (zadania `kind=program\|tool`, `JobSpec` z `steps[]` 1–20, `limits.timeout_s` ≤ `max_timeout_s` do 14 400, `/tasks`, `/cancel`, `agent.service_program_allowlist` z `allowlist/<service>.yaml`) | `video.08`, `video.14`, `audio.03`, `audio.05`, `audio.07`, `audio.08`, `audio.09` | tak |
| `agent-nexus` (`architektura-agent-nexus.md`) | `agent-nexus.08` (zdarzenia `agent.task.*`, w tym `agent.task.cancelled`, na szynie) | `video.08` | tak |
| `agent-nexus` (`architektura-agent-nexus.md`) | `agent-nexus.07` (rozliczenie zadań z `billing.service` i `billing.units`) | `video.10`, `audio.11` | tak |
| `agent-nexus` (`architektura-agent-nexus.md`) | `agent-nexus.12` (pakiety z punktu wejścia `nexus_agent.tools`) | `audio.03` (`transcribe_audio`), `video.13`, `audio.14` | tak |
| `ai` (`architektura-ai.md`) | `ai.06` (pośrednik BFF `/api/ai/v1/voice/*` do `/api/audio/v1/transcriptions` i `/speech` z `X-Run-Id`; schemat `contracts/app-settings/ai.json`) | `audio.11` (test wspólny), `audio.13` | tak dla `audio.13` |
| `ai` (`architektura-ai.md`) | `ai.16` (migracja `glos` → `app_settings[ai].voice` z tabelą `legacy_ids`) | `audio.13` (migracja próbna) | tak dla kryterium migracji w `audio.13` |
| `ai` (`architektura-ai.md`) | zmiana w `nexus-ai` usuwająca moduł `studio` | `video.16` | tak |
| `home` (`architektura-home.md`) | `home.16` (ustawienia aplikacji `app_settings`, rejestracja schematu `ai.json`, trasa wewnętrzna `…/internal/accounts/{sub}/apps/ai/settings` z wyjątkiem dla `nexus-audio-service`); `home.15` (trasy powłoki BFF) | `audio.12` (wartość początkowa głosu), `audio.13` | tak dla `audio.13` |
| `memory` (`architektura-memory.md`) | brak zależności od `memory.06` i `memory.15` (U6); `audio.transcript.*` konsumuje `memory` | — | nie |
| `workspace` (`architektura-workspace.md`) | `workspace.08` (katalog typów zasobów, konsumenci usunięć) | `video.18`, `audio.17` | tak |
| `studio` (`architektura-studio.md`) | `studio.12` (katalog działów `media`, `ruch`) (trasy `/api/studio/v1/internal/library/*`) | `audio.08`, `/library/transitions` w `video.07` | tak dla `audio.08` |
| `solutions/13-r13.md` | `r13.03` (`nexus_security.audit`), `r13.13` (testy `prywatnosc` dla Premium) | `video.17`, `audio.16` | tak |
| `tozsamosc` (`architektura-tozsamosc.md`) | A.8 procedura usunięcia i eksportu: `deletion_consumers` z wierszami `video`, `audio`, trasy `receipts` i `parts`, klienci `nexus-video-service`, `nexus-audio-service`, `nexus-video-web`, `nexus-audio-web` | `video.17`, `audio.16` | tak |
| `solutions/13-r13.md` | `r13.27` (klony głosu: V2, V3, V8, V9, V10, CZ-18) i zatwierdzona DPIA klonów | `audio.10` | tak — jedyny krok audio zależny |

Kolejność między składnikami: `video.01`–`video.04` przed `audio.01` (pakiet `nexus-media-core`); `video.17`/`video.18` przed `audio.16`/`audio.17` (wspólne `nexus_media.privacy` i `nexus_media.access`); `audio.04`–`audio.06` przed `video.11`. Równoległość: po `video.04` oba składniki mogą iść dwoma zespołami; łączny czas kalendarzowy przy 2 osobach ok. 65 dni roboczych.

Kryterium dla budowy głównej (`solutions/11-r11.md` W-R11-1, plan `platforma`): zgodność `nexus-media-core` w `nexus-video` i `nexus-audio` oraz `media_schema_required` ≤ `media_schema_head` — opis i test w „Wydanie (video)”.

### 4.1 Ustalenia z innymi dokumentami

Wymagania wobec innych dokumentów zgłoszone przy opracowaniu `video` i `audio` i ich stan. Wszystkie są przyjęte; kolumna „Gdzie” wskazuje miejsce przyjęcia.

| Nr | Dokument | Ustalenie | Gdzie przyjęte | Kryterium po stronie `video`/`audio` |
|---|---|---|---|---|
| W-01 | `architektura-agent-nexus.md` | `kind=program` z `steps[]`: kontrakt 1–20 kroków w jednym katalogu roboczym i jednej jednostce; szablony `nexus_media` najwyżej 8 (najdłuższy 4, U15) | rozdz. 8.2, D43, krok `agent-nexus.09` | `video.08` (plan > 8 kroków → 422 przed zleceniem), `video.14`, `audio.07`, `audio.08` |
| W-02 | `architektura-agent-nexus.md` | limit czasu: `limits.timeout_s` (suma kroków) ≤ `max_timeout_s` wpisu listy dozwolonej; 14 400 s dla `audio`/`python-mowa`, `audio`/`whisperx` i `kind=tool` `transcribe_audio`; `limit_s` kroku 10–3600 | rozdz. 8.2, 8.4, D23, krok `agent-nexus.09` | `audio.03` (nagranie 70 min `succeeded`) |
| W-03 | `architektura-agent-nexus.md` | pole `billing {service, estimate_credits, units}` w `POST /api/agent/v1/tasks`; rezerwacja i raport z `billing.service` | rozdz. 8.2, krok `agent-nexus.07` | `video.10`, `audio.11` (jeden wpis zużycia z kluczem `<task_id>`) |
| W-04 | `architektura-agent-nexus.md` | listy dozwolone `video` i `audio` z `network=none`; wykluczone `remotion`, `hyperframes`, `lektor-omnivoice` | rozdz. 8.4 | `allowlist/video.yaml`, `allowlist/audio.yaml`; `nexus-agent-admin allowlist sync` w `video.08` |
| W-05 | `architektura-ai.md` | tryb głosowy i dyktowanie: przeglądarka woła `nexus-audio` przez pośrednika BFF `nexus-ai` (`/api/ai/v1/voice/*`, wymiana tokenu z `audience=nexus-audio`) z `X-Run-Id`, `X-Conversation-Id`; jedyne źródło zużycia głosu — `nexus-audio` | D-ai-1, D-ai-11 | `audio.11`, `audio.13` (`glos.spec.ts`) |
| W-06 | `architektura-memory.md`, `architektura-home.md` | głos użytkownika w ustawieniach aplikacji `ai` w Nexus Home, nie w `memory.preferences`; BFF `nexus-audio` czyta wartość początkową trasą `GET /api/home/v1/internal/accounts/{sub}/apps/ai/settings` (wyjątek dla `nexus-audio-service`) | `architektura-memory.md` Z-V1; `architektura-home.md` trasy wewnętrzne, `home.16` | `audio.12`, `audio.13` |
| W-07 | `architektura-studio.md` | katalog biblioteki serwera wszystkich działów w Studio; trasy `GET /api/studio/v1/internal/library/search` i `…/internal/library/items/{item_id}` (token usługi, zakres `nexus.studio.internal`) | D-05, U-08, krok `studio.12` | `video.07` (`/library/transitions`), `audio.08` (`/library/music`, walidacja `library_item`) |
| W-08 | `solutions/13-r13.md` | katalog działań: `video` — `render.deleted`; `audio` — `project.deleted` | rozdz. 8.3 | `video.17`, `audio.16` |
| W-09 | `solutions/13-r13.md` | czynność CZ-11 obejmuje transkrypcję i syntezę plików (`media.transcripts`, `media.transcript_segments`, `media.usage_outbox`, projekty i prace `audio`) | rozdz. 13.1 | `sprawdz-rejestr.py` kod 0 na schemacie `media` |
| W-10 | `solutions/11-r11.md`, `architektura-platforma.md` część W | kryterium kontroli jakości budowy głównej (W-R11-1): identyczna wersja `nexus-media-core` w `artifact.json` `nexus-video` i `nexus-audio`, `media_schema_required` ≤ `media_schema_head` | `solutions/11-r11.md` (R9: reguła w `nexus-wydania ekosystem sprawdz`, pole `compatibility.media_core` w zamku) | `video.15`, `audio.15` |
| W-11 | `architektura-tozsamosc.md` | wiersze `video` i `audio` w `deletion_consumers` (faza 1, `required=true`); klienci `nexus-video-service`, `nexus-audio-service` (trasy `receipts` i `parts`) oraz `nexus-video-web`, `nexus-audio-web` (BFF) | A.8.2 (lista 22 odbiorców) | `video.17`, `audio.16`; E2E `usuniecie-konta.spec.ts` (`r13.23`) |

## 5. Wymagania obserwowalności i bezpieczeństwa w krokach składnika (`solutions/12-r12.md`, `solutions/13-r13.md`)

Reguła odliczania nakładu (polecenie właściciela 2026-10-04: piaskownica, obserwowalność i bezpieczeństwo liczone raz): do planu głównego wchodzi nakład kroków tego planu; kroki r12 i r13 przypisane do składnika są dla nich kryteriami odbioru, a do nakładu dolicza się wyłącznie „dopłatę r12” i „nakład netto r13” wskazane poniżej.

### 5.1 Obserwowalność (`solutions/12-r12.md`)

### 5.2 Kroki w repozytoriach składników (`solutions/12-r12.md`)

| Krok | Składnik | Zakres szczególny | Zależności | Kryterium szczegółowe | Nakład |
|---|---|---|---|---|---|
| `r12.34` | `video` | typ API + zdarzenia (`danaco-nexus-video`, 9431; `event_outbox` w procesie API); rendery jako zadania agenta (`source_service="video"`); rozbieżności R5, R6 | `r12.14`; wykonanie w kroku `video.15` | `outbox_oldest_age_seconds{outbox="event"}` obecne; `EventOutboxStuck` w teście `promtool` | 1,5 |

### 5.3 Reguła odliczania nakładu (pokrycie z planami `architektura-agent-nexus.md`–`architektura-video.md`) (`solutions/12-r12.md`)

| Krok r12 | Nakład r12 | Krok planu składnika (wiersz) | Nakład planu składnika | Dopłata r12 | Uzasadnienie dopłaty |
|---|---|---|---|---|---|
| `r12.34` | 1,5 | `video.15` (`architektura-video.md`) | 3 | 0 | — |


### 5.4 Bezpieczeństwo i RODO (`solutions/13-r13.md`)

### 5.5 Reguła odliczania nakładu (`solutions/13-r13.md`)

| Krok r13 | Nakład przed odliczeniem | Krok realizujący (nakład w planie składnika) | Co jest tylko kryterium | Nakład netto r13 (do planu głównego) |
|---|---|---|---|---|
| r13.13 | 22 | `agent-nexus.03` (5), `.05` (3), `.12` (5), `.13` (7), `.27` (3); `ai.12` (3); `memory.10` (5), `memory.11`; `workspace.03`, `workspace.18`; `agents.13` (4); kroki bezpieczeństwa i retencji `builder`, `studio`, `video`, `audio` (`architektura-builder.md`–`architektura-audio.md`) | naprawy `§2.2`, `§4.5`–`§4.7`, `§4.10`–`§4.14`, `§4.17`, `§4.19`, `§5.1`, `§5.3`, `§5.5`; 404/402; testy izolacji każdego składnika; retencja; trasa `stop-runs`, konsument `identity.account.deleted` | 4,5 — dostosowanie 9 usług do zmian z 9.5 (wyzwalacz z `nexus-identity`, lista odbiorców `deletion_consumers` (`clients/deletion-consumers.json`), manifest części eksportu, testy kontraktowe `prywatnosc`; 0,5 na usługę) |
| r13.28 | 2 | `agent-nexus.12` po zmianie z rozdz. 18.6 (rejestr `modele.yaml`, `sprawdz-licencje-modeli.py`, odmowa przy niezgodnej sumie), `agent-nexus.10` (`provenance.py`, P23 w kryterium), `studio.05` (przegląd licencji wag Studio i PR do rejestru), kroki bezpieczeństwa `architektura-audio.md` (wagi `video`, `audio`) | L1–L6, P23 | 0 (O4: 2, jeśli `architektura-agent-nexus.md` nie przyjmie zmiany z rozdz. 18.6) |

### 5.6 Kroki wdrożenia r13 (`solutions/13-r13.md`)

| Krok | Składnik | Opis | Zależności | Kryterium ukończenia (maszynowe) | Nakład |
|---|---|---|---|---|---|
| r13.28 | `agent-nexus`, `studio`, `video`, `audio` | wyłącznie kryterium: rejestr `nexus-agent/modele.yaml`, `sprawdz-licencje-modeli.py` i P23 — zakres `agent-nexus.12` i `.10` po zmianie z rozdz. 18.6; przegląd licencji wag — `studio.05`, kroki bezpieczeństwa `architektura-video.md` | `agent-nexus.12`, `studio.05` | `sprawdz-licencje-modeli.py` kod 0; `--raport`: wpisy bez przeglądu = 0; P23 zielony; w `nexus-studio`, `nexus-video`, `nexus-audio` `find. -name modele.yaml` → pusto | 0 |

### 5.7 Wkład na składnik (`solutions/13-r13.md`)

| Składnik | Nakład netto r13 (osobodni) | Kroki r13 na ścieżce krytycznej | Kamień milowy | Zależności wejściowe od fundamentu i aplikacji Free |
|---|---|---|---|---|
| `video` | 1 (r13.13 0,5, r13.22 0,5) | — | odbiorca procedury | `architektura-video.md` |

