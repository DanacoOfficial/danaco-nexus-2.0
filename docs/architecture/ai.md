<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/ai.md -->
<!-- Responsibility:   Documents ai.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Architektura — Nexus AI (`ai`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `docs/architecture/ai.md` (para: plan wykonawczy `ai` (poza repozytorium)) |
| Składnik | `ai` — Nexus AI, usługa Nexus Premium |
| Repozytorium | `nexus-ai/kod` (repozytorium wewnętrzne aplikacji `nexus-ai`; w `repozytorium danaco-nexus-2.0` jako `nexus-ai/` przez git subtree) |
| Pozycja w tabeli składników | `n = 18` (`docs/architecture/overview.md`, rozdział „Identyfikatory składników”); wartości — rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” |
| Warstwa | usługi Nexus Premium (warstwa 3): Agent Nexus, AI, Memory, Workspace, Builder, Studio, Video, Audio, Agents |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, protokół usunięcia konta i eksportu, prefiksy tras, katalog błędów RFC 9457, odbiorców i zakresy tokenów (w tym wymianę tokenu RFC 8693 dla usług warstwy 3 — krok „Wymiana tokenu RFC 8693” planu tożsamości), kontrolę stanu i metryki, konwencję środowisk, wersje narzędzi (Python 3.12), kontrakt kredytów (`docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Kontrakt kredytów dla usług Premium”) i punkty rozszerzeń Premium (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”; rejestracja działań w `extensions.json` usługi). Transport zdarzeń opisuje `docs/adr/0004-shared-data-and-sync.md`, obserwowalność — `docs/adr/0012-observability.md`, bezpieczeństwo i RODO — `docs/adr/0013-security-and-gdpr.md`. Kontraktów nie powtarza się tutaj; tabela podaje wartości tego składnika.

| Element | Wartość |
|---|---|
| Identyfikator kodu, pozycja `n` | `ai`, 18 |
| Repozytorium | `nexus-ai/kod` (gałąź `main`, scalanie lokalne po zielonej kontroli jakości; wydanie z całą aplikacją) |
| Konta systemowe | `nexus-ai` (produkcja), `nexus-ai-test` (przedsionek ekosystemu), `nexus-ai-przedsionek` (przedsionek składnika) |
| Baza PostgreSQL | `nexus_ai` (klaster produkcji 5436), role `nexus_ai_app` (DML) i `nexus_ai_migrator` (DDL, tylko jednostka `danaco-nexus-ai-migracje`); przedsionek ekosystemu `nexus_ai_test`, przedsionek składnika `nexus_ai_przedsionek` (klaster 5434) |
| Valkey | użytkownik ACL `nexus_ai`, klucze `ai:*`, strumień `nexus:events:ai`; przedsionek ekosystemu `nexus_ai_test`, `test:ai:*`; przedsionek składnika `nexus_ai_przedsionek`, `przedsionek:ai:*` |
| Qdrant | — |
| Host i trasy publiczne | `ai.danaco-nexus.pl` — `/` (moduł interfejsu w powłoce Nexus Home), `/api/ai/v1/*`; przedsionek ekosystemu `ai.test.danaco-nexus.pl`, przedsionek składnika `ai.przedsionek.danaco-nexus.pl` |
| Trasy wewnętrzne | `/api/ai/v1/internal/*` i `/metrics` na porcie wewnętrznym `+1` (`127.0.0.1`), poza Caddy; `/health/live` i `/health/ready` na porcie HTTP (Caddy odpowiada na nie `404` z zewnątrz) |
| Sekrety | `<katalog sekretów>/` (pliki 0600), do procesu przez `LoadCredential` |
| Inne zasoby | — |

Architektura i plan są parą (plan wykonawczy `ai` (poza repozytorium)). Kroki planu mają identyfikatory `ai.01` …; kroki innych planów zapisuje się `<składnik>.<numer>`, kroki rozwiązań przekrojowych — `r04.R01`, `r12.01`, `r13.01` … (`docs/architecture/overview.md`, rozdział „Oznaczenia kroków planów”).

### 0.1 Porty i procesy składnika

| Jednostka | Rola | HTTP / wewn. (produkcja) | Metryki (produkcja) | HTTP / wewn. (przedsionek ekosystemu) | Metryki (przedsionek ekosystemu) | HTTP / wewn. (przedsionek składnika) | Metryki (przedsionek składnika) |
|---|---|---|---|---|---|---|---|
| `danaco-nexus-ai` | API `nexus-ai`, moduł `@nexus/ai` dla powłoki | 9380 / 9381 | 9381 | 9387 / 9388 | 9388 | 9385 / 9386 | 9386 |

Jednostki przedsionka ekosystemu mają przyrostek `-test`, przedsionka składnika `-przedsionek`; każda jednostka ma `OnFailure=danaco-powiadom@%n.service` i limity z rejestru.

### 0.2 Ustalenia wspólne z innymi dokumentami

| Sprawa | Ustalenie |
|---|---|
| Ustawienia rozmowy głosowej | decyzja „Ustawienia rozmowy głosowej jako ustawienie aplikacji `ai`”, kroki „Tryb głosowy i dyktowanie” i „Przekazanie danych do migracji”, testy `glos.spec.ts` |
| `pc_*` i `web_fetch_page` | rozdziały „Cel i miejsce w ekosystemie”, „Użycie API pozostałych składników”, „Co zostaje w repozytorium `nexus-ai` po wydzieleniu 25 składników”; krok „Pakiet nexus_ai_agent_tools”; krok „Usunięty w wersji 3” bez zakresu |
| Repozytoria klientów natywnych | rozdziały „Repozytoria klientów a zasada „każdy element to osobne repozytorium”” i „Wejście artefaktów klientów do budowy głównej i przedsionka ekosystemu”; wariant repozytoriów — decyzja właściciela (`docs/architecture/overview.md`, rozdział „Sprawy do decyzji właściciela”, sprawa „Repozytoria klientów natywnych (`nexus-mobile`, `nexus-desktop` czy `nexus-home/clients/*`)”) |
| Przeglądarka i BFF | klient poufny `nexus-ai-web`, proxy do `nexus-agent` i `nexus-audio` (rozdział „Trasy REST `nexus-ai`”, decyzje „Proxy BFF do strumienia SSE `nexus-agent`” i „Głos przez proxy BFF do `nexus-audio`”) |

## 1. Cel i miejsce w ekosystemie


Nexus AI to usługa Premium. Daje interfejs rozmowy z Agentem Nexus: czat tekstowy, rozmowę głosową, analizę plików, OCR, tłumaczenie, tryb badawczy i wycinanie obiektów ze zdjęć i filmów. Po Nexus 2.0 Nexus AI **nie ma własnego silnika modeli, kolejki ani syntezy mowy**; jest klientem usług i właścicielem kodu narzędzi swojej dziedziny, które wykonuje Agent Nexus:

| Zdolność | Kto wykonuje | Co robi `nexus-ai` |
|---|---|---|
| model językowy, przebiegi, rozmowy i ich historia, zadania w tle, piaskownica, programy serwera, prośby do człowieka w przebiegu | `nexus-agent` (`docs/architecture/agent-nexus.md`) | składa wejście przebiegu (załączniki, kontekst strony, tryb badawczy), zleca zadania w tle, wyświetla strumień zdarzeń; dostarcza pakiet narzędzi i trybów `nexus_ai_agent_tools` (11 narzędzi przypisanych do `ai` w `docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe” + 3 nowe: `describe_image`, `translate_text`, `quick_action`; tryby `research`, `documents`, `translate` — `docs/architecture/agent-nexus.md`, rozdział „Tryby przebiegu — zamknięty rejestr z trybami dostarczanymi przez usługi”) |
| projekty, dokumenty, rozmowy jako pamięć, preferencje agenta, zgody | `nexus-memory` (`docs/architecture/memory.md`) | tworzy projekt „Badania”, wskazuje dokumenty do rozmowy z dokumentami odwołaniami `{app:"memory", ...}` w `context_refs`; czyta preferencje agenta w przestrzeni `ai` (na przykład `response_language`) |
| synteza i rozpoznawanie mowy, rozliczenie głosu | `nexus-audio` (`docs/architecture/audio.md`) | prowadzi pętlę rozmowy głosowej w kliencie (wykrywanie mowy, podział na zdania, przerywanie); klient woła je przez proxy BFF `nexus-ai` (`/api/ai/v1/voice/*`) |
| operacje obrazu z modelem (tło, powiększanie, generowanie, edycja opisem) | `nexus-studio` (`docs/architecture/studio.md`, `/api/studio/v1/ops/*`) | nie przetwarza obrazów samodzielnie; zmiany obrazu z czatu wykonuje agent narzędziami Studio |
| miniatury, dekodowanie HEIC/AVIF, metryki jakości obrazu | biblioteka `nexus-imaging` (wheel z `nexus-studio`, `docs/architecture/studio.md`) w procesie `nexus-ai` | miniatura i metryki załącznika |
| opis obrazu i wykrywanie obiektów (Florence-2, moondream) | `nexus-ai` (właściciel według `docs/architecture/studio.md`, rozdział „Granica Studio / Photos / AI”); wykonanie: zadanie `kind=program` w `nexus-agent` | narzędzie `describe_image` i zadanie `describe_image` |
| wyszukiwanie w sieci | `nexus-search` (`docs/architecture/search.md`, `GET /api/search/v1/web`) przez konektor `web_search` w `nexus-agent` | polecenie trybu badawczego; nie woła `nexus-search` samodzielnie |
| pobieranie stron do badań (`web_fetch_page`) | narzędzie rdzenia `nexus-agent`: pobranie przez proxy sieci z kontrolą adresu (`docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe”, decyzja „Przypisania sporne narzędzi `srodowisko`, `pc_*` i `web_fetch_page`”; `docs/architecture/search.md`, decyzja „Pobieranie stron (`web_fetch_page`) w rdzeniu `nexus-agent`, nie w Search” — Search nie pobiera stron) | brak kodu; tryb badawczy i podgląd źródła korzystają z narzędzia agenta |
| przechowywanie plików | `nexus-cloud` | załączniki w `Nexus/AI/Załączniki/`, wyniki w `Nexus/AI/Wyniki/` |
| ustawienia rozmowy głosowej (głos, tempo, język rozpoznawania, tryb domyślny) | `nexus-home`: ustawienia aplikacji `ai` (`app_settings[ai]`, schemat `contracts/app-settings/ai.json`; `docs/architecture/home.md`, `docs/architecture/memory.md` decyzja 23, `docs/architecture/audio.md`, decyzja „głos wybrany w ustawieniach aplikacji `ai`”) | formularz „Rozmowa głosowa” w ustawieniach Nexus Home (ze schematu); moduł `@nexus/ai` czyta wartości przez BFF (`GET /api/ai/v1/settings`) |
| komputer użytkownika (`pc_*`) | `nexus-agent`: narzędzia rdzenia i przekaźnik WebSocket (`docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe”, decyzja „Przypisania sporne narzędzi `srodowisko`, `pc_*` i `web_fetch_page`”); wykonawca w powłoce desktop (r09.06, repozytorium według decyzji o wykonawcy w powłoce desktop) | brak kodu; Nexus AI pokazuje przebiegi, w których agent używa komputera, jak każde inne narzędzie |

Nexus AI jest modułem powłoki Nexus Home (`/ai`), ładowanym wyłącznie przy uprawnieniu Premium (`nexus_plan=premium`, `nexus_active=true`). W planie Free kod Nexus AI nie trafia do klienta (rozdziały „Brak AI w kliencie planu Free” i „Brak AI w kliencie dla planu Free”).

### 1.1 Rola w ekosystemie

Nexus AI to interfejs rozmowy z Agentem Nexus w pakiecie Premium: czat tekstowy, rozmowa głosowa i dyktowanie, analiza plików, OCR, tłumaczenie, tryb badawczy, rozmowa z dokumentami, opis obrazu i wycinanie obiektów. Po Nexus 2.0 `nexus-ai` nie ma własnego silnika modeli, kolejki ani syntezy mowy: przebiegi wykonuje `nexus-agent`, pamięć i zgody prowadzi `nexus-memory`, mowę — `nexus-audio`, obróbkę obrazu z modelami — `nexus-studio`. Nexus AI jest właścicielem modułu `@nexus/ai` w powłoce Nexus Home, pakietu narzędzi i trybów `nexus_ai_agent_tools`, listy dozwolonej programów `allowlist/ai.yaml` oraz — jako składnik prowadzący temat rozwiązania „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” — kontraktu klientów natywnych ekosystemu (Android, desktop, rozszerzenie przeglądarki).

### 1.2 Zakres funkcji: Free i Premium

| Funkcja | Free | Premium |
|---|---|---|
| Moduł `/ai` w powłoce Nexus Home | nie jest pobierany; kafelek usługi w stanie `locked` prowadzi do oferty Premium | czat, historia rozmów (z `nexus-agent`), załączniki z Nexus Cloud (`Nexus/AI/Załączniki/`), tryby `research`, `documents`, `translate` |
| Rozmowa głosowa i dyktowanie | brak | `VoiceMode.tsx`, `useDyktowanie.ts` wołają `nexus-audio` przez BFF `nexus-ai` (`/api/ai/v1/voice/*`); ustawienia głosu w `app_settings[ai]` Nexus Home |
| Analiza plików, OCR, tłumaczenie dokumentów, wycinanie, opis obrazu | brak | zadania `kind=tool` i `kind=program` w `nexus-agent`, start od razu (`/api/ai/v1/jobs`), wyniki w `Nexus/AI/Wyniki/` |
| Klienci natywne (Android, Nexus Desktop, rozszerzenie) | powłoka Nexus Home bez modułów Premium (rozdział „Brak AI w kliencie dla planu Free”) | moduł AI w powłoce natywnej; komputer użytkownika (`pc_*`) przez powłokę desktop i przekaźnik `nexus-agent` |

### 1.3 Integracje z Nexus Home i innymi aplikacjami

| Składnik | Interfejs | Cel |
|---|---|---|
| `home` (Nexus Home) | rejestr aplikacji (`app.manifest.json`, moduł `/ai`), trasy powłoki BFF (`/api/ai/v1/shell/*`, `docs/architecture/overview.md`, załącznik „Rejestr aplikacji”), ustawienia aplikacji `ai` (odczyt trasą wewnętrzną `GET /api/home/v1/internal/accounts/{sub}/apps/ai/settings`, edycja w ustawieniach Nexus Home, schemat `contracts/app-settings/ai.json`), `home.preferences.changed` (język) | moduł w powłoce, ustawienia głosu |
| `agent-nexus` | przez BFF (proxy `/api/ai/v1/agent/*`, token z wymiany): `POST /api/agent/v1/runs`, SSE `/api/agent/v1/runs/{run_id}/events`, `POST /api/agent/v1/tasks`, prośby `…/interactions/{id}`, pakiety `@nexus/sse-client`, `@nexus/agent-conversation`; rejestracja pakietu `nexus_ai_agent_tools` (`nexus_agent.tools`, `nexus_agent.modes`) | wszystkie przebiegi i zadania Nexus AI |
| `memory` | projekty (`/api/memory/v1/projects`), dokumenty (`kind=document`), odwołania `{app:"memory", type, id}` w `context_refs`, preferencje agenta w przestrzeni `ai` | rozmowa z dokumentami, projekt „Badania” |
| `audio` | przez proxy BFF `/api/ai/v1/voice/*`: `/api/audio/v1/transcriptions`, `/speech`, `/voices`, `/config` z nagłówkami `X-Run-Id`, `X-Conversation-Id` | tryb głosowy (jedyne źródło zużycia głosu: `service=audio`) |
| `studio` | `/api/studio/v1/ops/*` (operacje z modelami), biblioteka `nexus-imaging` w procesie (miniatury, metryki) | obróbka obrazu z czatu |
| `cloud` | API plików (załączniki, wyniki) | pliki użytkownika |
| `search` | `web_search` przez konektor `nexus-agent` | tryb badawczy |
| `tozsamosc`, `platnosci` | OIDC (`aud=nexus-ai`, zakres `nexus.ai`), klienci natywni (`nexus-desktop`, `nexus-mobile`, rozszerzenie), `billing.entitlements.changed` | dostęp i plan |

### 1.4 Co przejmuje z obecnych projektów

| Źródło (Nexus AI) | Miejsce docelowe | Rodzaj |
|---|---|---|
| `frontend/src` czat, `shell/` (części rozmowy), `voice/`, moduły `tlumacz`, `research`, `wycinanie` | `nexus-ai/frontend` (moduł `@nexus/ai`); renderowanie tur w `@nexus/agent-conversation` | wydzielić |
| `ocr/`, `tools/ocr.py`, `files.py`, `office.py`, `tools/tlumacz.py`, `tworczy/tlumaczenie.py`, `research/` (tryb badawczy) | pakiet `nexus_ai_agent_tools` i API `nexus-ai` | przenieść |
| `voice.py`, `voice_google.py`, `api/voice.py` | `nexus-audio` (silniki); w `nexus-ai` tylko klient | przenieść do innego składnika |
| `tools/pc.py`, `pulpit.py`, `research/web.py` (`fetch_page`) | `nexus-agent` (rdzeń) | przenieść do innego składnika |
| `android/` (Capacitor 8), `desktop/` (Electron 44), `extension/` | rozwiązanie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”: `nexus-mobile` (Capacitor), `nexus-desktop` (Tauri 2), rozszerzenie; most `@nexus/native` | przebudować według rozwiązania „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” |

### 1.5 Stan wyjściowy i źródła ustaleń


Źródła odczytane:

| Obszar | Ścieżki |
|---|---|
| Czat (backend) | `backend/nexus/api/conversations.py` (trasy, `SendMessage`, dopiski, limity zadań, kontekst strony Nexus One), `backend/nexus/api/runs.py` (stan, anulowanie, SSE z `Last-Event-ID`), `backend/nexus/incognito.py`, `backend/nexus/dopiski.py` (nagłówek), `backend/nexus/db.py` (`StoredFile`) |
| Czat (frontend) | `frontend/src/shell/` (`WidokRozmowy.tsx`, `useChat.ts`, `useRozmowa.ts`, `sse.ts`, `embed.ts`, `Workspace.tsx`, `ModuleNav.tsx`, `polecenia.ts`), `frontend/src/components/` (`Composer.tsx`, `Turns.tsx`, `Markdown.tsx`, `podglad/`), `frontend/src/modules/registry.ts`, `modules/metadane.tsx`, `modules/_tworczy/` (8 plików), `frontend/src/pwa.ts` |
| Głos | `backend/nexus/voice.py` (faster-whisper, Piper, zapas Google), `backend/nexus/voice_google.py` (Chirp 3 HD, Speech-to-Text), `backend/nexus/api/voice.py` (`/api/voice/config\|transcribe\|speak`, 25 MB, 1200 znaków), `frontend/src/voice/VoiceMode.tsx`, `player.ts`, `sentences.ts`, `useDyktowanie.ts` |
| OCR i pliki | `backend/nexus/ocr/` (Tesseract, PyMuPDF, reportlab, pikepdf; eksport PDF/TXT/DOCX), `backend/nexus/tools/ocr.py` (`ocr_documents`), `tools/files.py` (`inspect_files`, `view_pages`, `extract_text` z Tika), `tools/office.py` (`convert_documents`, `write_document`, `check_grammar`), `tools/images.py` (`enhance_document_scan`), `backend/nexus/api/files.py` (wysyłka z limitem przestrzeni, `tresc`, `thumbnail`), `api/modules/pliki.py` |
| Tłumacz | `backend/nexus/api/modules/tlumacz.py` (`/api/tlumacz/jezyki\|tekst\|dokument\|zadania`), `backend/nexus/tworczy/tlumaczenie.py` (`claude -p` bez narzędzi, DOCX/PPTX/PDF), `tools/tlumacz.py` (`translate_document`), `tworczy/zadania.py` (zadania w procesie API) |
| Tryb badawczy | `backend/nexus/api/modules/research.py` (kolekcje, źródła, notatki, `/badania`, `/rozmowa`, `/podglad`), `backend/nexus/research/web.py` (`fetch_page`, `web_search` DuckDuckGo, ochrona SSRF), `research/scholar.py` (OpenAlex, Semantic Scholar, arXiv, Crossref), `research/store.py`, `tools/research.py`, `models/research.py` |
| Wycinanie | `backend/nexus/api/modules/wycinanie.py` (`sam3` przez `run_program`, `/api/zaznaczenia/{id}`), `backend/nexus/zaznaczenia.py`, `tools/zaznaczanie.py` (`ask_user_selection`) |
| Komputer użytkownika | `backend/nexus/pulpit.py` (przekaźnik `pc_*` przez Valkey: `nexus:pc:<urządzenie>:req`, `nexus:pc:resp:<id>`, hasz `nexus:pc:online`), `backend/nexus/api/modules/pulpit.py` (`/api/pulpit/ws`, `/api/pulpit/komputery`), `backend/nexus/tools/pc.py` (5 narzędzi `pc_*`) |
| Rozszerzenie i osadzanie | `backend/nexus/api/modules/rozszerzenie.py` (`/konfiguracja`, `/szybka-akcja` przez `model_krotki.zapytaj`), `backend/nexus/api/modules/osadzanie.py` (`/?widok=panel`, `frame-ancestors`), `frontend/src/shell/embed.ts` (umowa `nexus:auth`, `nexus:context`, `nexus:prompt`, `nexus:ready`, `nexus:insert`, `nexus:copy`) |
| Klienci natywne | `android/` (Capacitor 8.5.2, `capacitor.config.json`, moduły Kotlin), `docs/moduly/android.md`, `desktop/` (Electron 44.4.3, `src/main.js`, `src/agent/` 1534 wierszy, `podpisz.sh`), `extension/` (`manifest.json` MV3), `docs/moduly/rozszerzenie.md`, `api/modules/pobieranie.py` |
| Nexus Mail | `nexus-mail/apps/desktop` (Tauri 2, `src-tauri/src/lib.rs`, `tauri.conf.json`), `nexus-mail/apps/mobile` (Expo 57, React Native 0.86.3), `docs/adr/0005-desktop-tauri.md`, `docs/adr/0006-mobile-react-native.md`, `BLOCKERS.md` |
| Nexus One | `nexus-one-1/nexus-infra/update-server` (Omaha 4, katalog z kanałami i rolloutem, CUP-ECDSA), `nexus-infra/README.md`, `BLOCKERS.md` (blokady kont w sklepach i podpisów) |

## 2. Repozytorium i moduły


Repozytorium `nexus-ai` (to samo, które dziś zawiera cały produkt) po wydzieleniu 25 pozostałych składników zostaje repozytorium usługi Nexus AI. Docelowe drzewo:

```
nexus-ai/
├── README.md
├── apps/api/
│   ├── pyproject.toml                  pakiet nexus_ai (FastAPI, Python 3.12), zależność nexus-imaging (wheel z nexus-studio)
│   └── nexus_ai/
│       ├── app.py                      aplikacja, montaż /api/ai/v1 i /api/ai/v1/internal
│       ├── config.py                   ustawienia DANACO_NEXUS_2_AI_* (adresy usług, limity, katalog pamięci podręcznej miniatur)
│       ├── bff/                        logowanie nexus-ai-web, sesja w Valkey, ciasteczko __Host-nexus_ai_session, shell/*, proxy /agent/* i /voice/*, /settings (wymiana tokenu RFC 8693)
│       ├── auth.py                     weryfikacja tokenu OIDC (JWKS nexus-identity), zakres nexus.ai, 402, tokeny usług dla /internal
│       ├── clients/                    klienci HTTP: agent.py, audio.py, memory.py, cloud.py, home.py, identity.py
│       ├── api/
│       │   ├── messages.py             wysyłka wiadomości → rozmowa i przebieg agenta
│       │   ├── conversations.py        eksport pojedynczej rozmowy (Markdown, JSON)
│       │   ├── attachments.py          załączniki do Cloud, metadane, miniatura (nexus-imaging)
│       │   ├── jobs.py                 zadania OCR, tłumaczenia dokumentu, analizy plików, opisu obrazu, wycinania
│       │   ├── translate.py            tłumaczenie tekstu na bieżąco
│       │   ├── research.py             badania (deep, scholar), rozmowa z dokumentami
│       │   ├── extension.py            konfiguracja rozszerzenia i szybkie akcje przybornika
│       │   ├── health.py               /health/live, /health/ready bez prefiksu API (rozstrzygnięcie wiążące „Kontrola stanu i metryki”)
│       │   └── compat.py               przekierowania tras sprzed Nexus 2.0 (okres przejściowy, `docs/architecture/agent-nexus.md`, decyzja „Zgodność wsteczna zakresu `nexus.assistant`”)
│       ├── privacy/                    purge.py (konsument identity.account.deleted, potwierdzenie receipts/ai), export.py (konsument identity.account.export_requested, PUT części do nexus-identity)
│       ├── research_prompts.py         polecenia badań (z api/modules/research.py: research_prompt, chat_prompt, DEPTHS)
│       ├── conversation_render.py      zapis rozmowy jako Markdown (eksport)
│       ├── audit.py                    zapis ai.audit_log (nexus_security.audit z nexus-platform)
│       ├── models.py                   tabele schematu ai
│       ├── events.py                   outbox, odbiór zdarzeń szyny z rozwiązania „Wspólne dane i synchronizacja” (inbox z idempotencją)
│       └── migrations/                 Alembic, schemat ai
├── packages/agent-tools/                        pakiet nexus_ai_agent_tools — punkty wejścia nexus_agent.tools i nexus_agent.modes (`docs/architecture/agent-nexus.md`, decyzje „Właściciel kodu i jedno miejsce wykonania narzędzi” i „Punkty wejścia pakietów”)
│   ├── pyproject.toml                  [project.entry-points."nexus_agent.tools"] ai = "nexus_ai_agent_tools:tools"; [project.entry-points."nexus_agent.modes"] ai = "nexus_ai_agent_tools:modes"
│   └── nexus_ai_agent_tools/
│       ├── modes/                      research.md (z agent/tryby/research.md), documents.md, translate.md (`docs/architecture/agent-nexus.md`, rozdział „Tryby przebiegu — zamknięty rejestr z trybami dostarczanymi przez usługi”)
│       ├── ocr/                        z backend/nexus/ocr/ (bez zmian logiki)
│       ├── ocr_tool.py                 ocr_documents
│       ├── scan_tool.py                enhance_document_scan (z tools/images.py, korzysta z nexus-imaging)
│       ├── files_tool.py               inspect_files, view_pages, extract_text (analyze_image z nexus_imaging.analysis)
│       ├── office_tool.py              convert_documents, write_document, check_grammar
│       ├── translation/                z tworczy/tlumaczenie.py (rozbiór i złożenie DOCX/PPTX/PDF)
│       ├── translate_tool.py           translate_document, translate_text
│       ├── scholar/                    z research/scholar.py
│       ├── research_tool.py            scholar_search, scholar_paper
│       └── describe_tool.py            describe_image (florence2, moondream przez kind=program)
├── apps/web/                           pakiet @nexus/ai (moduł powłoki Nexus Home)
│   └── src/
│       ├── module.ts                   manifest modułu: id "ai", plan "premium", trasy, wejście, wymagane zakresy
│       ├── chat/                       widok rozmowy złożony z @nexus/agent-conversation (`docs/architecture/agent-nexus.md`, rozdział „Pakiety klienckie `clients/js`”) + własne: runState, plikiDoRozmowy, zalacznikDoRozmowy, Incognito, TasksPanel, useEscZatrzymaj, polecenia, share
│       ├── components/                 z components/MenuPolecen, FileCard, NagranieKroku, OknoPodgladu, Sidebar, WyborPlikow, wersjeRobocze
│       ├── voice/                      z voice/VoiceMode, player, sentences, useDyktowanie (klient /api/ai/v1/voice)
│       ├── embed/                      z shell/embed.ts: tryb osadzony (/ai?widok=panel), umowa postMessage nexus:*
│       ├── translate/                  z modules/tlumacz
│       ├── research/                   z modules/research (ReportView, SourcePanel, citations)
│       └── cutout/                     z modules/wycinanie
├── contracts/
│   ├── openapi/ai-api.yaml             generowany z FastAPI; zgodność sprawdzana w kontroli jakości
│   └── events/                         schematy JSON zdarzeń ai.* i odbieranych
├── packages/clients/
│   └── extension/                      rozszerzenie przeglądarki MV3 (z extension/) — część usługi Premium (rozwiązanie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”)
├── tests/e2e/                                Playwright: czat, głos, tryb osadzony, Free bez AI, prywatność
└── deploy/                             jednostka systemd danaco-nexus-ai (+ -przedsionek), fragment Caddy /api/ai/, /apps/ai/
```

## 3. Interfejsy


### 3.1 Trasy REST `nexus-ai`

Przeglądarka uwierzytelnia się sesją BFF: klient poufny `nexus-ai-web`, ciasteczko `__Host-nexus_ai_session`, `X-Nexus-Request` i kontrola `Origin` (`docs/architecture/overview.md`, rozdziały „Ustalenia” i „Granice zaufania i zasady”); tokeny są wyłącznie po stronie serwera. Klienci natywni (powłoki `nexus-mobile`, `nexus-desktop`, rozszerzenie przeglądarki) wołają te same trasy tokenem OIDC z PKCE w nagłówku `Authorization`. Każda trasa `/api/ai/v1` wymaga zakresu `nexus.ai` i oświadczeń `nexus_plan=premium`, `nexus_active=true`; brak Premium — 402 `wymagany-premium` (`service=ai`); cudzy zasób — 404 `nie-znaleziono`; błędy według katalogu `docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”, zawsze z `request_id`. Wywołania `nexus-agent`, `nexus-audio`, `nexus-memory` i `nexus-cloud` BFF wykonuje tokenem z wymiany RFC 8693 (`subject_token` z sesji, `actor_token` klienta `nexus-ai-service`, `audience` usługi docelowej).

| Metoda | Ścieżka | Zakres | Opis | Źródło dzisiejsze |
|---|---|---|---|---|
| GET | `/api/ai/v1/config` | `nexus.ai` | języki tłumacza, limity (znaki wiadomości, kontekst strony, rozmiar załącznika, tłumaczenie tekstu), wersja modułu | `api/modules/tlumacz.py` `/jezyki`, `api/voice.py` `/config` (część niegłosowa) |
| * | `/api/ai/v1/agent/{ścieżka}` | `nexus.ai` + `nexus.agent` | proxy do `/api/agent/v1/{ścieżka}` dla tras z rozdziału „Użycie API Agenta Nexus” (rozmowy, historia, przebieg i jego strumień SSE, anulowanie, dopisek, prośby, zadania i ich strumień, polecenia); lista dozwolonych ścieżek w kodzie, inne — 404; treść i nagłówki `Idempotency-Key`, `Last-Event-ID`, `X-Request-Id` bez zmian; SSE bez buforowania; token z wymiany (`audience=nexus-agent`) | nowe |
| POST, GET | `/api/ai/v1/voice/transcriptions`, `/voice/speech`, `/voice/voices`, `/voice/config` | `nexus.ai` + `nexus.audio` | proxy do `/api/audio/v1/transcriptions`, `/speech`, `/voices`, `/config` z nagłówkami `X-Run-Id`, `X-Conversation-Id`; nagranie i dźwięk strumieniowo, bez zapisu na dysku; token z wymiany (`audience=nexus-audio`) | `api/voice.py` |
| GET | `/api/ai/v1/settings` | `nexus.ai` | ustawienia rozmowy głosowej z Nexus Home: `GET /api/home/v1/internal/accounts/{sub}/apps/ai/settings` (klient `nexus-ai-service`, `nexus.home.internal`); edycja w ustawieniach Nexus Home | `api/modules/konto.py` (`glos`) |
| POST | `/api/ai/v1/messages` | `nexus.ai` + `nexus.agent` | wiadomość z czatu: `conversation_id?`, `active_run_id?`, `text`, `attachment_ids[]`, `page_context?` (`url`, `title`, `text` ≤ 60 000 znaków), `voice`, `mode` (`chat`, `research`, `documents`), `incognito` (tylko dla nowej rozmowy), `memory_refs[]?` (identyfikatory dokumentów i projektów Memory); składa wejście i woła API agenta (rozdział „Użycie API Agenta Nexus”); `202 {conversation_id, run_id, appended}` | `api/conversations.py` `send_message`, `_attachment_manifest`, `_kontekst_strony` |
| GET | `/api/ai/v1/conversations/{conversation_id}/export?format=md\|json` | `nexus.ai` + `nexus.agent` | pobranie jednej rozmowy jako Markdown albo JSON (`docs/architecture/agent-nexus.md`, rozdział „Migracja kodu”: eksport rozmowy — `ai`) | nowe (dziś `share.ts` w kliencie) |
| POST | `/api/ai/v1/attachments` | `nexus.ai` + `nexus.cloud.write` | wysyłka pliku (strumieniowo, limit przestrzeni z `nexus-cloud`), zapis w Cloud `Nexus/AI/Załączniki/<rrrr-mm>/`; dla obrazów metadane i metryki jakości z `nexus_imaging.analysis`; `201 {attachment_id, file_ref}` | `api/files.py` `POST /api/files` |
| GET | `/api/ai/v1/attachments/{attachment_id}` | `nexus.ai` | metadane, stan analizy, opis (gdy wykonano `describe_image`) | `api/files.py`, `conversations.file_payload` |
| GET | `/api/ai/v1/attachments/{attachment_id}/thumbnail` | `nexus.ai` | miniatura WebP do 512 px z `nexus_imaging.formats.thumbnail`, pamięć podręczna `<DANACO_NEXUS_2_AI_CACHE_DIR>/thumbnails/<user_id>/` | `api/files.py` `/thumbnail` |
| DELETE | `/api/ai/v1/attachments/{attachment_id}` | `nexus.ai` + `nexus.cloud.write` | usunięcie załącznika (plik do kosza Cloud, miniatura usunięta); wpis `asset.deleted_permanently` w `ai.audit_log` przy usunięciu trwałym | `api/modules/pliki.py` `DELETE` |
| POST | `/api/ai/v1/translate/text` | `nexus.ai` + `nexus.agent` | tłumaczenie tekstu (≤ 30 000 znaków, `target`, `source`, `style`, `glossary` ≤ 4000 znaków); zadanie `kind=tool` `translate_text` w `nexus-agent`, oczekiwanie na `task.completed` do 60 s, potem `202 {job_id}` | `api/modules/tlumacz.py` `/tekst` |
| POST | `/api/ai/v1/jobs` | `nexus.ai` + `nexus.agent` | zadanie w tle: `kind` = `ocr` \| `translate_document` \| `analyze_files` \| `describe_image` \| `cutout_mask`, `attachment_ids[]`, `options`; zleca `POST /api/agent/v1/tasks`; `202 {job_id, agent_task_id, status}` | `api/modules/tlumacz.py` `/dokument`, `api/modules/wycinanie.py` `/maska`, `tworczy/zadania.py` |
| GET | `/api/ai/v1/jobs` | `nexus.ai` | zadania użytkownika (kursor, ostatnie 200) | nowe |
| GET | `/api/ai/v1/jobs/{job_id}` | `nexus.ai` | stan, postęp, `output_file_refs[]`, `agent_task_id` (klient słucha `GET /api/agent/v1/tasks/{task_id}/events`) | `/api/tlumacz/zadania/{id}`, `/api/wycinanie/zadania/{id}` |
| POST | `/api/ai/v1/jobs/{job_id}/cancel` | `nexus.ai` | anulowanie (przekazane do `POST /api/agent/v1/tasks/{task_id}/cancel`) | `DELETE /api/tlumacz/zadania/{id}`, `DELETE /api/wycinanie/zadania/{id}` |
| POST | `/api/ai/v1/research` | `nexus.ai` + `nexus.agent` + `nexus.memory` | badanie: `question`, `kind` (`deep`, `scholar`), `depth` (`quick`, `standard`, `deep`), `memory_project_id?`, `save_sources`; rozmowa i przebieg trybu `research`; `201 {report_id, conversation_id, run_id}` | `api/modules/research.py` `POST /badania` |
| GET | `/api/ai/v1/research` | `nexus.ai` | badania od najnowszego ze stanem ostatniego przebiegu | `GET /badania` |
| GET | `/api/ai/v1/research/{report_id}` | `nexus.ai` | badanie z treścią raportu (bloki tekstu ostatniej odpowiedzi z `GET /api/agent/v1/conversations/{id}/messages`) | `GET /badania/{id}` |
| DELETE | `/api/ai/v1/research/{report_id}` | `nexus.ai` | usunięcie z listy (rozmowa zostaje w historii agenta); wpis `research_report.deleted` w `ai.audit_log` | `DELETE /badania/{id}` |
| POST | `/api/ai/v1/research/documents-chat` | `nexus.ai` + `nexus.agent` + `nexus.memory` | rozmowa z wybranymi dokumentami Nexus Memory (`memory_item_ids[]` albo `memory_project_id`); przebieg trybu `documents` (`docs/architecture/agent-nexus.md`, rozdział „Tryby przebiegu — zamknięty rejestr z trybami dostarczanymi przez usługi”) z `context_refs` `{app:"memory", type:"item", id}` (po jednym elemencie na dokument) albo `{app:"memory", type:"project", id}` | `POST /api/research/rozmowa` |
| POST | `/api/ai/v1/research/page-preview` | `nexus.ai` + `nexus.agent` | podgląd strony źródła w panelu źródeł (`url`); zadanie `kind=tool` narzędzia `web_fetch_page` z `nexus-agent` (konektor `search`, wymaganie przekaźnika `web_fetch_page`); `200 {title, text, fetched_at}` albo `202 {job_id}` po 20 s | `POST /api/research/podglad` |
| GET | `/api/ai/v1/extension/config` | `nexus.ai` | adres trybu osadzonego, wersja, dostępne szybkie akcje; konto Free — 402 | `GET /api/rozszerzenie/konfiguracja` |
| POST | `/api/ai/v1/extension/quick-actions` | `nexus.ai` + `nexus.agent` | jedna akcja przybornika na zaznaczonym tekście (`action`, `text` ≤ 8000 znaków); zadanie `kind=tool` `quick_action` bez zapisu rozmowy (wymaganie wywołania modelu bez zapisu rozmowy), odpowiedź `{result}` | `POST /api/rozszerzenie/szybka-akcja` (`model_krotki.zapytaj`) |
| GET, HEAD | `/health/live` | — (port HTTP usługi, bez tokenu i bez prefiksu `/api/ai/v1`; Caddy z zewnątrz `404`; rozstrzygnięcie wiążące „Kontrola stanu i metryki”) | proces żyje, bez zależności, < 50 ms | `GET /api/health` (alias do końca okresu przejściowego) |
| GET, HEAD | `/health/ready` | — (port HTTP usługi, bez tokenu i bez prefiksu; Caddy z zewnątrz `404`) | wynik lekkich kontroli z pamięci podręcznej ≤ 30 s: baza, JWKS, osiągalność `nexus-agent`, `nexus-memory`, `nexus-cloud`; 200 albo 503 z listą nazw nieudanych kontroli | `doctor.py` (wzorzec) |
| GET | `/metrics` | — (port wewnętrzny) | metryki Prometheus `nexus_ai_*` | nowe |

Trasy powłoki w BFF (`docs/architecture/overview.md`, załącznik „Rejestr aplikacji”, `docs/adr/0008-design-system-and-navigation.md`, rozdział „Powłoka Nexus Home — kontrakt”): `GET /api/ai/v1/shell/context`, `PATCH /api/ai/v1/shell/preferences`, `GET /api/ai/v1/shell/suggest` (podpowiedzi Nexus Search przez `GET /api/search/v1/internal/accounts/{sub}/suggest`), `GET /api/ai/v1/shell/avatar`, `GET /api/ai/v1/auth/login`, `GET /api/ai/v1/auth/callback`, `POST /api/ai/v1/auth/logout`; pomocniki `nexus-api-contracts`; klient `nexus-ai-service` z zakresami `nexus.home.internal` i `nexus.search.internal`; zależność od kroków „Kontekst powłoki i API wewnętrzne powłoki” planu `home` i „@nexus/design-shell” planu `design`.

Przekaźnik komputera użytkownika (`/api/pulpit/ws`, `/api/pulpit/komputery`) nie należy do `nexus-ai`: przechodzi do `nexus-agent` razem z narzędziami `pc_*` (`docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe”, decyzja „Przypisania sporne narzędzi `srodowisko`, `pc_*` i `web_fetch_page`”; trasy `GET /api/agent/v1/devices/ws` i `GET /api/agent/v1/devices`).

Usunięcie konta i eksport (rozstrzygnięcia wiążące „Usunięcie konta” i „Eksport danych”, `docs/architecture/overview.md`, rozdział „Cykl życia konta”): `nexus-ai` jest konsumentem zdarzeń `nexus-identity` i nie wystawia dla tej procedury tras wewnętrznych:

| Metoda | Ścieżka albo zdarzenie | Wywołujący | Opis |
|---|---|---|---|
| zdarzenie | konsument `identity.account.deleted` (grupa `ai.events`) | `nexus-identity` publikuje zdarzenie po zablokowaniu konta (krok 3 procedury); koperta: `id`, `subject`, `data.deletion_id`, `data.organization_ids` | usunięcie danych schematu `ai` i miniatur, potem potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/ai` z `{"deletion_id","result":"deleted"}`; konto nieznane też potwierdzane `deleted`; idempotentne po `id` zdarzenia (`processed_events`) |

Część eksportu nie ma trasy wewnętrznej w `nexus-ai`: `nexus-ai` jako konsument `identity.account.export_requested` (gdy `ai` jest w `required_parts`) zapisuje część trasą `PUT /api/identity/v1/internal/exports/{id}/parts/ai` w `nexus-identity` (ZIP, `Repr-Digest`, termin 72 h).

Trasy przejściowe (`api/compat.py`, do kroku „Nexus One: panel boczny” planu `nexus-agent` i przełączenia (rozwiązanie „Start bez migracji danych z Nexusa 1.0”)): `/api/conversations/*`, `/api/runs/*` — `307` na `/api/agent/v1/*` (`docs/architecture/agent-nexus.md`, decyzja „Zgodność wsteczna zakresu `nexus.assistant`”); `/api/voice/*` — `307` na `/api/audio/v1/*` (`docs/architecture/audio.md`, krok „Wsparcie przełączenia trybu głosowego i dyktowania Nexus AI”); `/api/tlumacz/*`, `/api/research/badania*`, `/api/research/rozmowa`, `/api/research/podglad`, `/api/wycinanie/*`, `/api/zaznaczenia/*`, `/api/rozszerzenie/*` — `410` z polem `successor` po przełączeniu klientów; `/api/pulpit/*` — `410` z `successor` wskazującym trasę przekaźnika `nexus-agent` (wymaganie przekaźnika `web_fetch_page`).

Trasy, których `nexus-ai` **nie** wystawia (właściciel w nawiasie): lista i usuwanie rozmów, historia wiadomości, stan i strumień przebiegu, dopiski, odpowiedzi na prośby agenta, zadania w tle i ich strumień, przekaźnik komputera użytkownika (`nexus-agent`); projekty, dokumenty, preferencje agenta i preferencje rozmowy głosowej (`nexus-memory`); transkrypcja i synteza mowy (`nexus-audio`); wyszukiwanie w sieci i pobieranie stron (`nexus-search` przez konektor `nexus-agent`); operacje obrazu z modelem (`nexus-studio`); katalogi plików (`nexus-cloud`); eksport całego konta (koordynator `nexus-identity`, `docs/adr/0013-security-and-gdpr.md`, rozdział „Eksport danych (art. 15 ust. 3 i art. 20 RODO)”).

### 3.2 Użycie API Agenta Nexus (kontrakt `docs/architecture/agent-nexus.md`, rozdziały „Kontrakt API Agenta dla usług Premium” i „Zadania w tle i programy serwera”)

Zasada podziału: wejście przebiegu (manifest załączników, kontekst strony, polecenie badania, odwołania do pamięci) składa `nexus-ai`; wszystko, co dotyczy trwającego przebiegu (strumień, anulowanie, dopisek, odpowiedź na prośbę), klient w przeglądarce wykonuje przez proxy BFF `/api/ai/v1/agent/*`, które przekazuje żądanie do `nexus-agent` bez zmiany treści i strumieniuje SSE bez buforowania (decyzja „Proxy BFF do strumienia SSE `nexus-agent`”); klienci natywni wołają `nexus-agent` bezpośrednio tokenem w nagłówku `Authorization`. W tabeli „klient →” oznacza wywołanie przez proxy.

| Krok | Wywołanie | Szczegóły (zgodne z `docs/architecture/agent-nexus.md`) |
|---|---|---|
| 1. lista rozmów, historia | klient — `GET /api/agent/v1/conversations?source_app=&cursor=&limit=`, `GET /api/agent/v1/conversations/{id}`, `GET /api/agent/v1/conversations/{id}/messages?before_id=&limit=` | rozmowy incognito nie występują na liście (`docs/architecture/agent-nexus.md`, rozdział „Trasy REST”); zmiana tytułu `PATCH`, usunięcie `DELETE` (zdarzenie `agent.conversation.deleted`) |
| 2. nowa rozmowa | `nexus-ai` — `POST /api/agent/v1/conversations` `{mode, source_app:"ai", incognito, title?}`, gdy `conversation_id` nie podano | **`incognito` jest atrybutem rozmowy** (`docs/architecture/agent-nexus.md` `agent.conversations.incognito`), ustawianym wyłącznie przy jej utworzeniu; `POST /runs` nie przyjmuje tej flagi |
| 3. wysyłka | `nexus-ai` — `POST /api/agent/v1/runs` z nagłówkami `Idempotency-Key: <request_id klienta>`, `X-Request-Id`; treść (`docs/architecture/agent-nexus.md`, rozdział „Wejście `POST /api/agent/v1/runs`”): `conversation_id`, `source_app: "ai"`, `mode` (`chat`, `research` albo `documents`), `input: {text, file_refs[], voice}` (`file_refs` — identyfikatory Cloud załączników, ≤ 500; `voice: true` w trybie głosowym), `context_refs[]` (≤ 50, postać poniżej) | odpowiedź `202 {run_id, conversation_id, status}`; gdy w rozmowie trwa przebieg, agent dołącza wiadomość jako dopisek (zachowanie `_dolacz_do_trwajacego`) — `nexus-ai` zwraca wtedy `appended: true` |
| 3a. dopisek do znanego przebiegu | `nexus-ai` — `POST /api/agent/v1/runs/{active_run_id}/messages` `{text, file_refs[]}`, gdy klient podał `active_run_id` | zdarzenie SSE `message.accepted` (`message_id`) potwierdza, że dopisek trafił do przebiegu (dawniej `dopisek.odebrany`) |
| 4. strumień | klient — `GET /api/agent/v1/runs/{run_id}/events` przez `fetch` z ciasteczkiem sesji na trasie pośredniczącej `/api/ai/v1/agent/runs/{run_id}/events` (klienci natywni — nagłówek `Authorization`; pakiet `@nexus/sse-client` z `nexus-agent/packages/agent-client/sse-client`, krok „Pakiety klienckie i biblioteka piaskownicy” planu `nexus-agent`, rozdział „Pakiety współdzielone z innymi usługami”); wznowienie `Last-Event-ID`; ponowienia z rosnącym odstępem; `event: auth.expired` — BFF odświeża token z sesji, klient wznawia z `Last-Event-ID`; 401/403/404 — błąd końcowy | obsługiwane zdarzenia (`docs/architecture/agent-nexus.md`, rozdział „Zdarzenia SSE przebiegu”): `run.accepted`, `run.started`, `text.block`, `text.delta`, `thinking.delta`, `tool.pending`, `tool.started`, `tool.progress`, `tool.finished` (`output_file_refs[]`), `message.accepted`, `interaction.requested`, `notice`, `run.completed`, `run.failed`, `run.cancelled`, `auth.expired` |
| 5. prośba agenta do człowieka | zdarzenie `interaction.requested` `{interaction_id, kind, payload}`; dla `kind="selection"` (narzędzie rdzenia `ask_user_selection`, `docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe”) `payload` = `{file_ref, media: "image"\|"video", frame?, hint}`; klient pokazuje `KartaZaznaczenia` / `ZaznaczanieObrazu` (komponenty `@nexus/agent-conversation`, `docs/architecture/agent-nexus.md`, rozdział „Pakiety klienckie `clients/js`”) i wysyła `POST /api/agent/v1/runs/{run_id}/interactions/{interaction_id}` z `{"response": {"points": [[x,y]...], "negative": [[x,y]...], "box": [x1,y1,x2,y2] \| null}}` albo `{"response": {"cancel": true}}`; dla `kind="approval"` — karta zatwierdzenia działania | stan prośby trzyma `agent.interactions` (`docs/architecture/agent-nexus.md`, rozdział „Model danych — schemat `agent` (PostgreSQL)”); `nexus-ai` nie ma własnej tabeli ani trasy (dawne `<data_dir>/zaznaczenia/*.json` i `POST /api/zaznaczenia/{id}` wygasają) |
| 6. przerwanie | klient — `POST /api/agent/v1/runs/{run_id}/cancel` | przycisk „Zatrzymaj”, klawisz Esc (`useEscZatrzymaj.ts`), przerwanie głosem w trybie głosowym |
| 7. stan przebiegu | klient — `GET /api/agent/v1/runs/{run_id}` | `status`, `usage`, `credits_charged` do paska „Zadania w trakcie” (bez pozycji w kolejce — kolejki nie ma; dzisiejsze `kolejka_zadan.pozycja`, `oczekiwanie_s` znikają) |
| 8. zadania w tle | `nexus-ai` — `POST /api/agent/v1/tasks` `{kind, payload, source_service:"ai", output_folder:"Nexus/AI/Wyniki/<job_id>"}` z `Idempotency-Key: <job_id>`; `kind="tool"` dla `ocr_documents`, `enhance_document_scan`, `translate_document`, `translate_text`, `inspect_files`, `quick_action` (`payload: {tool, arguments}`); `kind="program"` dla `sam3`, `florence2`, `moondream` (`payload` w kształcie `UruchomInput`: `program`, `args[]`, `input_file_refs[]`, `output_patterns[]`, `limit_s`) | klient słucha `GET /api/agent/v1/tasks/{task_id}/events` (`task.started`, `task.progress`, `task.completed`, `task.failed`, `task.cancelled`); `nexus-ai` przepisuje wynik do `ai.jobs` po zdarzeniu szyny `agent.task.completed` / `agent.task.failed`; programy usługi `ai` muszą być w `agent.service_program_allowlist` (wiersze: `ai` — `sam3`, `florence2`, `moondream`) |
| 9. polecenia „/” | klient — `GET /api/agent/v1/commands` | `MenuPolecen.tsx` (dziś `GET /api/polecenia`) |

Postać `context_refs[]` — jedna postać ekosystemu z `docs/architecture/agent-nexus.md`, rozdział „Jedna postać `context_refs`” i decyzja „Postać `context_refs`”: obiekt `{"app": "<app>", "type": "<type>", "id": "<id>", "version": "<opcjonalnie>", "account_id": "<opcjonalnie>", "label": "<opcjonalnie>", "content": {…opcjonalnie}}`. Pola `ref` nie ma. `nexus-agent` przyjmuje też skrót tekstowy `"<app>:<type>:<id>"` i normalizuje go do obiektu; `nexus-ai` zawsze wysyła obiekt (skrót nie niesie `label` ani `content`). Jeden element wskazuje jeden obiekt — lista identyfikatorów jest rozwijana na tyle elementów, ile obiektów. Elementy pamięci z tej postaci agent przekazuje jako parametry `ref` do `GET /api/memory/v1/context` (`docs/architecture/memory.md`, rozdział „Przepływ kontekstu aplikacja → agent”). Odwołania składane przez `nexus-ai` (`context_builder` w `api/messages.py`):

| Źródło w Nexus AI | Element `context_refs[]` | Skrót | Uwagi |
|---|---|---|---|
| kontekst strony z rozszerzenia, trybu osadzonego, aplikacji Android (udostępnienie) | `{app:"ai", type:"page", id:"<sha256(url)>", label:"<tytuł strony>", content:{url, title, text}}` (`text` ≤ 60 000 znaków) | `ai:page:<sha256(url)>` | treść przekazana, bo nie ma jej na serwerze (wymaganie jednej postaci `context_refs` przyjęte, `docs/architecture/agent-nexus.md`, rozdział „Jedna postać `context_refs`”); panel boczny Nexus One wysyła własne `one:page` |
| dokument Nexus Memory (rozmowa z dokumentami) | `{app:"memory", type:"item", id:"<item_id>", label:"<tytuł>"}` — po jednym elemencie na dokument | `memory:item:<item_id>` | rozwiązuje `nexus-memory` w `/context`; odmowa — zdarzenie SSE `context.denied` |
| projekt Nexus Memory (badanie w projekcie, rozmowa z całym projektem) | `{app:"memory", type:"project", id:"<project_id>", label:"Badania"}` | `memory:project:<project_id>` | jak wyżej |
| plik z Nexus Cloud wskazany w rozmowie (bez wysyłki) | `{app:"cloud", type:"file", id:"<file_id>", version:"<etag>", label:"<nazwa pliku>"}` | `cloud:file:<file_id>` | konektor `cloud` w `nexus-agent`; zgoda jednorazowa z odwołania jawnego (`docs/architecture/memory.md`, rozdział „Przepływ kontekstu aplikacja → agent”) |

Walidacja przed wysłaniem (test kontraktowy kroku „POST /api/ai/v1/messages i załączniki”): każdy element ma niepuste `app`, `type`, `id`; brak pola `ref`; `content` tylko przy `ai:page` albo `one:page`; liczba elementów ≤ 50 (`docs/architecture/agent-nexus.md`, rozdział „Wejście `POST /api/agent/v1/runs`”; nadmiar — 422 `walidacja` z `nexus-ai` przed wywołaniem agenta).

Załączniki wysłane w rozmowie nie są `context_refs`, tylko `input.file_refs[]` (`docs/architecture/agent-nexus.md`: pliki przebiegu = identyfikatory Cloud).

Tryby przebiegu (`mode`, rejestr zamknięty `docs/architecture/agent-nexus.md`, rozdział „Tryby przebiegu — zamknięty rejestr z trybami dostarczanymi przez usługi”): Nexus AI używa `chat` (rdzeń), `research` i `documents`; instrukcje trybów `research`, `documents` i `translate` dostarcza pakiet `nexus_ai_agent_tools` przez punkt wejścia `nexus_agent.modes` (pliki `modes/*.md`). Tryb głosowy to pole `input.voice: true` (`docs/architecture/agent-nexus.md`, rozdziały „Wejście `POST /api/agent/v1/runs`” i „Tryby przebiegu — zamknięty rejestr z trybami dostarczanymi przez usługi”), a nie osobny tryb. Rozmowa z dokumentami to tryb `documents` (narzędzia `knowledge_read`, `search_documents`, `inspect_files`, `view_pages`, `extract_text`) z `context_refs` `memory:item` albo `memory:project`. Tłumaczenie dokumentu i szybkie akcje przybornika są zadaniami `kind=tool` (narzędzia `translate_document`, `quick_action`); tłumaczenie tekstu jest zadaniem `kind=tool` `translate_text`.

Kody odpowiedzi agenta obsługiwane przez Nexus AI:

| Kod | Treść | Zachowanie interfejsu |
|---|---|---|
| `402` | `wymagany-premium` | powłoka przełącza moduł w stan „Premium wymagane” i usuwa moduł z pamięci podręcznej (rozdział „Powłoka natywna Nexus Home z modułami aplikacji”) |
| `402` | `brak-kredytow` | komunikat z odnośnikiem do Nexus Wallet (`docs/architecture/agent-nexus.md`, decyzja „Brak kredytów jako `402 brak-kredytow`”) |
| `403` | `wymagana-zgoda` | karta prośby o zgodę (`POST /api/memory/v1/grant-requests` wykonuje agent; zatwierdzenie w karcie przez `POST /api/memory/v1/grant-requests/{id}/approve`) |
| `429` | `zbyt-wiele-zadan` | komunikat „Masz już maksymalną liczbę zadań w trakcie” z listą z paska zadań; nowa wiadomość nie jest gubiona (zostaje w polu edycji) |
| `404` | — | rozmowa lub przebieg niedostępne (cudzy albo usunięty) |

Wtyczka narzędzi: pakiet `nexus_ai_agent_tools` (nazwa według `docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe”: `nexus_<id>_agent_tools`) rejestruje narzędzia przez punkt wejścia **`nexus_agent.tools`**, a instrukcje trybów przez `nexus_agent.modes` (`docs/architecture/agent-nexus.md`, decyzja „Punkty wejścia pakietów”: przestrzeń nazw pakietu, który grupę czyta); `nexus-agent` ładuje go w wersji przypiętej w budowie głównej (krok „Rejestr narzędzi z pakietów składników”, tryby — krok „Rejestr trybów ModeSpec”). Kolizja nazwy narzędzia lub trybu z innym pakietem przerywa start serwera narzędzi (`/health/ready` 503). Narzędzia pakietu: 11 pozycji przypisanych do `ai` w tabeli `docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe”, oraz 3 nowe — razem 14 (7 widocznych, 7 ukrytych):

| Narzędzie | Nr w `docs/architecture/agent-nexus.md` | Widoczne dla agenta | Wywołanie przez moduł okna | Źródło |
|---|---|---|---|---|
| `inspect_files`, `view_pages`, `extract_text` | 8–10 | tak | `kind=tool` (`analyze_files`) | `tools/files.py` |
| `enhance_document_scan` | 12 | ukryte | `kind=tool` (krok OCR skanu) | `tools/images.py:142` |
| `ocr_documents` | 28 | ukryte | `kind=tool` (`ocr`) | `tools/ocr.py` |
| `convert_documents`, `write_document` | 29–30 | ukryte | `kind=tool` | `tools/office.py` |
| `check_grammar` | 31 | tak | — | `tools/office.py` |
| `scholar_search`, `scholar_paper` | 52–53 | tak | — | `tools/research.py` |
| `translate_document` | 67 | ukryte | `kind=tool` (`translate_document`) | `tools/tlumacz.py` |
| `describe_image` (nowe) | — (wymaganie narzędzia `describe_image`) | tak | `kind=tool` (`describe_image`) | nowe; uruchamia `florence2` (`--zadanie` opis szczegółowy i obiekty) albo `moondream` (pytanie o obraz) jako `kind=program` w piaskownicy |
| `translate_text`, `quick_action` (nowe) | — (wymaganie wywołania modelu bez zapisu rozmowy) | ukryte | `kind=tool` | `tworczy/tlumaczenie.py` (`translate_text`), `api/modules/rozszerzenie.py` (`_prompt`) |

Narzędzia dzisiejszego rejestru, które **nie** wchodzą do pakietu `ai` (rozstrzygnięcia `docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe” i decyzja „Przypisania sporne narzędzi `srodowisko`, `pc_*` i `web_fetch_page`”, przyjęte): `pc_info`, `pc_find_files`, `pc_read_file`, `pc_powershell`, `pc_screenshot` (pozycje rejestru narzędzi Agenta Nexus) — rdzeń `agent-nexus` z przekaźnikiem WebSocket, wykonawca w powłoce desktop (r09.06); `web_fetch_page` (pozycja rejestru narzędzi Agenta Nexus) — rdzeń `agent-nexus` (pobranie przez proxy sieci), `web_search` (pozycja rejestru narzędzi Agenta Nexus) — konektor `search` w `agent-nexus`; `ask_user_selection` (pozycja rejestru narzędzi Agenta Nexus) — rdzeń `agent-nexus`. Nexus AI korzysta z nich jak z każdego narzędzia agenta: tryb `research` ma `tools=all`, a podgląd strony źródła woła `web_fetch_page` zadaniem `kind=tool` (wymaganie przekaźnika `web_fetch_page`).

### 3.3 Użycie API Nexus Memory (kontrakt `docs/architecture/memory.md`, rozdział „Trasy `/api/memory/v1`”)

| Potrzeba Nexus AI | Wywołanie (`nexus-memory`) | Uwagi |
|---|---|---|
| projekt na źródła badań | `GET /api/memory/v1/projects` (wyszukanie po nazwie „Badania”), w braku — `POST /api/memory/v1/projects` `{name:"Badania", description:"Źródła zebrane w trybie badawczym Nexus AI"}` | zastępuje kolekcję `KOLEKCJA_BADAN` / `KOLEKCJA_BADAN_STARA`; `nexus-ai` wykonuje to przed startem badania z `save_sources=true` i przekazuje `{app:"memory", type:"project", id}` w `context_refs` |
| zapis źródeł w trakcie badania | wykonuje agent narzędziami `knowledge_save`, `knowledge_notes` (`docs/architecture/memory.md`, rozdział „Migracja kodu”) — `POST /api/memory/v1/items` `{kind:"document", subtype:"web_page"\|"paper"\|"note", project_id, title, content, meta:{url, doi?}}` | `nexus-ai` nie zapisuje elementów samodzielnie |
| lista dokumentów do rozmowy z dokumentami | `GET /api/memory/v1/items?kind=document&project_id=&cursor=` | wybór w interfejsie; własność sprawdza Memory (404 dla cudzych) |
| treść w rozmowie z dokumentami | `context_refs` `{app:"memory", type:"item", id}` — Memory w `POST /context` (wołanym przez agenta) | `nexus-ai` nie pobiera treści dokumentów |
| odświeżenie widoku źródeł raportu | zdarzenia `memory.item.created`, `memory.item.deleted` (`docs/architecture/memory.md`, rozdział „Zdarzenia”, odbiorca `nexus-ai`) | aktualizacja licznika `sources_saved` w `ai.research_reports` |
| ustawienia rozmowy głosowej (decyzja „Ustawienia rozmowy głosowej jako ustawienie aplikacji `ai`”) | odczyt przy otwarciu modułu i trybu głosowego przez BFF: `GET /api/ai/v1/settings` — `GET /api/home/v1/internal/accounts/{sub}/apps/ai/settings` — klucze `voice` (identyfikator z `GET /api/audio/v1/voices`, na przykład `piper:pl_PL-gosia-medium`), `speech_speed` (0,5–2,0, zakres `speed` z `docs/architecture/audio.md`), `recognition_language`, `default_mode`; edycja w ustawieniach Nexus Home (`PATCH /api/home/v1/apps/ai/settings`, formularz ze schematu `GET /api/home/v1/apps/ai/settings/schema`); schemat `contracts/app-settings/ai.json` z repozytorium `nexus-ai` rejestruje potok przy wdrożeniu (`PUT /api/home/v1/internal/apps/ai/settings-schema`); wartość spoza schematu — 422 `walidacja` | jedyne źródło prawdy (`docs/architecture/home.md`, `docs/architecture/memory.md` decyzja 23, `docs/architecture/audio.md`, decyzja „głos wybrany w ustawieniach aplikacji `ai`”); `nexus-ai` nie ma tabeli ani pamięci podręcznej ustawień; `nexus-audio` dostaje `voice` w każdym `/speech`; ustawienie nie wygasa razem z pamięcią po utracie Premium |
| preferencje agenta | ta sama przestrzeń `ai` przyjmuje preferencje zapisywane przez agenta (`source=agent`, `PUT /api/memory/v1/preferences/ai/{key}`), na przykład `response_language`; `nexus-ai` ich nie zapisuje | `memory.learning_enabled=false` — zapis agenta 403 (`docs/architecture/memory.md`, krok „Preferencje”) |
| incognito | rozmowa z `incognito=true` (`docs/architecture/agent-nexus.md`); agent nie zapisuje jej do Memory, Memory odrzuca zapis z tokenu `incognito=true` (422 `walidacja`, `incognito_write_refused`, `docs/architecture/memory.md`, rozdział „Uwierzytelnianie, zakresy i kody odpowiedzi”); `nexus-ai` oznacza załączniki rozmowy `incognito=true` i usuwa je po `agent.conversation.deleted` | zachowanie z `incognito.py` |

Nexus AI nie trzyma osadzeń ani własnego indeksu Qdrant (jedynym klientem Qdrant jest `nexus-memory`, `docs/architecture/overview.md`, rozdział „Warstwa Premium z Agentem Nexus”).

### 3.4 Użycie API pozostałych składników

| Składnik | Wywołanie | Kto wywołuje | Zastępuje dziś |
|---|---|---|---|
| `nexus-audio` (`docs/architecture/audio.md`) | `POST /api/audio/v1/transcriptions` (multipart `audio` ≤ 25 MB, `language`) — `{text, language, duration}`; `POST /api/audio/v1/speech` (`text` ≤ 1200 znaków, `voice`, `speed` 0,5–2,0) — `audio/wav` albo `audio/mpeg`; `GET /api/audio/v1/voices`; `GET /api/audio/v1/config`; nagłówki `X-Run-Id` i `X-Conversation-Id` dla rozliczenia | klient (`VoiceMode.tsx`, `useDyktowanie.ts`) przez proxy BFF `/api/ai/v1/voice/*` (token z wymiany, `audience=nexus-audio`, zakres `nexus.audio`); klienci natywni — bezpośrednio | `/api/voice/*` (`api/voice.py`), `VoiceEngine` w procesie API, klucz Google `voice_google_key_file` |
| `nexus-imaging` (`docs/architecture/studio.md`, wheel) | `nexus_imaging.formats.open_image`, `thumbnail`; `nexus_imaging.analysis.analyze_image` | `nexus-ai` w procesie (miniatury, metryki) oraz pakiet narzędzi (`inspect_files`, `enhance_document_scan`) | `tools/imaging.py`, `api/files.py` `/thumbnail` |
| `nexus-studio` (`docs/architecture/studio.md`) | `POST /api/studio/v1/ops/{operation}` (`background-remove`, `upscale`, `image-edit`…) | agent narzędziami Studio w przebiegu czatu; `nexus-ai` backend nie woła `/ops` | `tools/obrazy.py`, `tworczy/obrazy.py` w czacie |
| `nexus-agent` (`docs/architecture/agent-nexus.md`) — programy | zadanie `kind=program` `florence2` (opis, obiekty z ramkami), `moondream` (pytanie o obraz) | `nexus-ai` (`describe_image`), agent (narzędzie `describe_image`) | brak (dziś opis obrazu robi model w przebiegu na podstawie `view_pages`) |
| `nexus-search` | `GET /api/search/v1/web?q=&page=&safe=` | konektor `web_search` w `nexus-agent` tokenem delegowanym `nexus.search.read`; `web_fetch_page` to narzędzie rdzenia `nexus-agent` (proxy sieci, `docs/architecture/search.md` D-12); `nexus-ai` nie woła `nexus-search` | `research/web.py` (`web_search`, DuckDuckGo; `fetch_page`, `check_url`) |
| `nexus-cloud` | API plików: zapis do `Nexus/AI/Załączniki/<rrrr-mm>/`, odczyt metadanych, kosz; licznik przestrzeni po stronie Cloud (413 przy braku miejsca) | `nexus-ai` tokenem użytkownika | `storage.py` (dysk lokalny), `StoredFile.storage_path`, `komunikat_braku_miejsca` |
| `nexus-home` (`docs/architecture/home.md`) — ustawienia aplikacji `ai` | `GET /api/home/v1/internal/accounts/{sub}/apps/ai/settings` (zakres `nexus.home.internal`) | BFF `nexus-ai` (dla `VoiceMode.tsx`); BFF `nexus-audio` czyta wartość początkową wyboru głosu tą samą trasą; edycja w ustawieniach Nexus Home | `frontend/src/preferencje.ts` (`glos`), `localStorage` `nexus-voice`, `api/modules/konto.py` (`POLA`) |
| `nexus-identity` (`docs/architecture/identity.md`) — eksport i usunięcie konta | przyjęcie części eksportu `PUT /api/identity/v1/internal/exports/{id}/parts/ai` z `Repr-Digest: sha-256=…`; potwierdzenie usunięcia `POST /api/identity/v1/internal/deletions/{sub}/receipts/ai` (rozstrzygnięcia wiążące „Usunięcie konta” i „Eksport danych”) | `nexus-ai` (`clients/identity.py`) | `GET /api/konto/eksport` (zostaje do przełączenia, `docs/adr/0013-security-and-gdpr.md`, rozdział „Eksport danych (art. 15 ust. 3 i art. 20 RODO)”) |
| `nexus-billing` | brak bezpośrednich wywołań: zużycie przebiegów i zadań raportuje `nexus-agent` (`docs/architecture/agent-nexus.md`, rozdział „Raportowanie zużycia kredytów do `nexus-billing`”, `service=agent-nexus`), zużycie głosu `nexus-audio` (`docs/architecture/audio.md`, `service=audio`) | — | `platnosci/uprawnienia.limity_uzytkownika` |

Rozliczenie głosu ma **jedno źródło**: `nexus-audio` zapisuje zużycie `units.chars` (synteza) i `units.audio_s` (transkrypcja) z `service='audio'` i `run_id` rozmowy przekazanym w nagłówku `X-Run-Id` (`docs/architecture/audio.md` „Bezpieczeństwo i limity”). Nexus AI nie emituje zdarzeń zużycia i nie prowadzi sesji głosowych.

### 3.5 Zdarzenia (szyna z rozwiązania „Wspólne dane i synchronizacja”)

Nazwy według `docs/architecture/overview.md`, rozdział „Zdarzenia”; koperta według rozstrzygnięcia wiążącego „Koperta zdarzeń” (`id`, `type`, `data_version`, `source` = `nexus-ai/api`, `subject`, `time`, `request_id`, `data`), publikacja przez `ai.event_outbox` (rozstrzygnięcie wiążące „Tabela wychodząca”), transport `docs/adr/0004-shared-data-and-sync.md`. Usunięcie i eksport konta przychodzą z szyny jako `identity.account.deleted` i `identity.account.export_requested` (rozstrzygnięcia wiążące „Usunięcie konta” i „Eksport danych”).

| Kierunek | Typ | Dane | Odbiorcy / reakcja |
|---|---|---|---|
| emitowane | `ai.job.completed` | `job_id`, `kind`, `output_file_refs[]` | rozwiązanie „Powiadomienia w ekosystemie Nexus” (powiadomienie, gdy okno zamknięte) |
| emitowane | `ai.job.failed` | `job_id`, `kind`, `error_code` | rozwiązanie „Powiadomienia w ekosystemie Nexus” |
| emitowane | `ai.research.completed` | `report_id`, `conversation_id`, `kind`, `sources_saved` | rozwiązanie „Powiadomienia w ekosystemie Nexus” |
| odbierane | `agent.run.completed`, `agent.run.failed`, `agent.run.cancelled` | `conversation_id`, `source_app` | stan badania w `ai.research_reports` (tylko `source_app=ai`) |
| odbierane | `agent.task.completed`, `agent.task.failed` | `task_id`, `source_service`, `output_file_refs[]` | przepisanie stanu do `ai.jobs` (tylko `source_service=ai`); dla `describe_image` zapis opisu w `ai.attachments.analysis` |
| odbierane | `agent.conversation.deleted` | `conversation_id` | usunięcie raportów badań rozmowy i załączników rozmów incognito |
| odbierane | `memory.item.created`, `memory.item.deleted` | `item_id`, `project_id` | licznik źródeł badań |
| odbierane | `identity.account.deleted` | `subject`, `data.deletion_id`, `data.organization_ids` | usunięcie danych konta i potwierdzenie `receipts/ai` (rozdział „Kontrakt prywatności”) |
| odbierane | `identity.account.export_requested` | `subject`, `data.export_id`, `data.required_parts[]`, termin 72 h | przygotowanie i zapis części `ai` (rozdział „Kontrakt prywatności”), gdy `ai` w `required_parts` |
| odbierane | `billing.entitlements.changed` | `sub`, `plan`, `active` | koniec Premium: anulowanie zadań w trakcie (`POST /api/agent/v1/tasks/{id}/cancel`); dane schematu `ai` zostają do terminów osi czasu `docs/adr/0013-security-and-gdpr.md`, rozdział „Utrata Premium — jedna oś czasu” |

Odbiór idempotentny po `id` (tabela `ai.processed_events`); publikacja przez tabelę `ai.event_outbox` w tej samej transakcji co zmiana stanu (rozstrzygnięcie wiążące „Tabela wychodząca”).

### 3.6 Zakresy OIDC

| Zakres | Kto | Gdzie |
|---|---|---|
| `nexus.ai` | BFF `nexus-ai-web` (sesja przeglądarki), rozszerzenie, powłoki natywne | wszystkie trasy `/api/ai/v1` |
| `nexus.agent` | BFF `nexus-ai` (token z wymiany dla proxy `/api/ai/v1/agent/*` i własnych wywołań), powłoki natywne | rozmowy, przebiegi, zadania (rozdział „Użycie API Agenta Nexus”) |
| `nexus.audio` | BFF `nexus-ai` (proxy `/api/ai/v1/voice/*`), powłoki natywne | tryb głosowy, dyktowanie |
| `nexus.memory` | BFF `nexus-ai`, powłoki natywne | wybór dokumentów i projektów, karty zgód |
| `nexus.cloud.write` | `nexus-ai` | zapis załączników i usunięcie |
| `nexus.home.internal`, `nexus.search.internal` (token klienta `nexus-ai-service`) | BFF `nexus-ai` | trasy powłoki, odczyt ustawień aplikacji `ai` |
| `nexus.identity.internal` (token klienta usługi `nexus-ai-service`, `aud=nexus-identity`) | `nexus-ai` | `PUT /api/identity/v1/internal/exports/{id}/parts/ai`, `POST /api/identity/v1/internal/deletions/{sub}/receipts/ai` |

`nexus-ai` woła API innych usług tokenem z wymiany RFC 8693 z zachowaniem `sub` (`docs/architecture/overview.md`, rozdział „Tokeny i zakresy”). Dziś przebiegi i rozmowy wymagają zakresu `nexus.assistant` (`api/runs.py`, `api/conversations.py`); `nexus-agent` przyjmuje go jako równoważny `nexus.agent` do kroku „Nexus One: panel boczny” (`docs/architecture/agent-nexus.md`, decyzja „Zgodność wsteczna zakresu `nexus.assistant`”).

### 3.7 Kontrakt prywatności (`docs/adr/0013-security-and-gdpr.md`, rozdziały „Usunięcie konta we wszystkich aplikacjach — jedna procedura” i „Eksport danych (art. 15 ust. 3 i art. 20 RODO)”)

`nexus-ai` jest uczestnikiem usunięcia konta i eksportu danych prowadzonych przez `nexus-identity` (rozstrzygnięcia wiążące „Usunięcie konta” i „Eksport danych”; `docs/architecture/overview.md`, rozdział „Cykl życia konta”): wiersz `ai` w `deletion_consumers` z `required=true`, część `ai` w `required_parts` eksportu. Osobnego rejestru uczestników w `nexus-home` nie ma.

| Element | Ustalenie dla `ai` |
|---|---|
| Wyzwalacz usunięcia | zdarzenie `identity.account.deleted` z szyny (grupa `ai.events`; `id`, `subject`, `data.deletion_id`, `data.organization_ids`); konto jest już zablokowane. Wcześniej `nexus-identity` zatrzymuje przebiegi i zadania konta w `nexus-agent` (`stop-runs`, krok 2), więc nowe zadania `ai.jobs` nie powstają |
| Kolejność usuwania (dane pochodne — dane główne) | 1) anulowanie zadań `ai.jobs` w stanie `starting`/`running` (`POST /api/agent/v1/tasks/{id}/cancel`; po kroku 1 sagi zwykle już końcowe); 2) usunięcie miniatur `<DANACO_NEXUS_2_AI_CACHE_DIR>/thumbnails/<user_id>/` i części eksportów w trakcie; 3) usunięcie wierszy `ai.attachments`, `ai.jobs`, `ai.research_reports`, `ai.privacy_operations` (poza bieżącą operacją) konta (`ai.processed_events` nie zawiera danych konta i wygasa po 7 dniach); pliki załączników i wyników w `Nexus/AI/` usuwa odbiorca `cloud` (konto Nextcloud); rozmowy — `agent-nexus` |
| Potwierdzenie | `POST /api/identity/v1/internal/deletions/{sub}/receipts/ai` z `{"deletion_id","result":"deleted"}` po usunięciu danych; także dla konta, którego `nexus-ai` nie zna (brak danych = usunięte); wpis `account.purged` w `ai.audit_log` i metryka `nexus_ai_account_purges_total` |
| Błąd | zdarzenie nie jest potwierdzane w grupie `ai.events` i wraca do ponowienia; ponowienie jest bezpieczne (idempotencja po `deletion_id` w `ai.privacy_operations`) |
| `audit_log` | wiersze `ai.audit_log` nie są usuwane; pseudonimizację `subject_sub` wykonuje `platforma` w fazie 2 (po `identity.account.purged`) rolą `nexus_ai_maintenance` |
| Wyzwalacz eksportu | zdarzenie `identity.account.export_requested` (`subject`, `data.export_id`, `data.required_parts[]`) z `ai` w `required_parts`; termin zapisu części 72 h |
| Zawartość części `ai/` eksportu | rozmowy (JSON i Markdown) są w części `agent/` budowanej przez `agent-nexus` (krok „Kontrakt prywatności” planu `nexus-agent`) — część `ai` ich nie powiela (wymaganie eksportu rozmów w części agenta zastąpione); `ai/attachments/manifest.json` (identyfikator, nazwa, typ, rozmiar, `sha256`, `conversation_id`, ścieżka) i pliki załączników rozmów: gdy w tym samym eksporcie jest część `cloud`, manifest wskazuje ścieżki `cloud/Nexus/AI/Załączniki/...` bez kopiowania; w przeciwnym razie pliki są kopiowane do `ai/attachments/files/`; `ai/research/<report_id>.json` (pytanie, rodzaj, głębokość, stan, `sources_saved`, `memory_project_id`, `conversation_id` — treść raportu z przypisami jest w rozmowie w części `agent/`, plik `agent/conversations/<conversation_id>.md`); `ai/jobs.json` (historia zadań bez treści plików) |
| Przesłanie części | strumieniowo `PUT /api/identity/v1/internal/exports/{id}/parts/ai` (archiwum ZIP) z nagłówkiem `Repr-Digest: sha-256=…`; `nexus-ai` nie zapisuje części na dysku innej usługi |
| Potwierdzenie eksportu | przyjęcie części przez `nexus-identity` (odpowiedź trasy `parts/ai`); po komplecie części `nexus-identity` publikuje `identity.account.export_ready`; brak części po 72 h — stan `failed` części i możliwość jej ponowienia |
| Eksport pojedynczej rozmowy przez użytkownika | `GET /api/ai/v1/conversations/{id}/export` — funkcja interfejsu, nie zastępuje eksportu konta; samodzielnego eksportu konta `nexus-ai` nie wystawia |
| Retencja (`docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych”) | nagranie głosu przechodzi przez proxy BFF strumieniowo, bez zapisu i bez dzienników treści; `ai.jobs` 90 dni po zakończeniu; miniatury 30 dni od ostatniego odczytu; `ai.processed_events` 7 dni; `ai.research_reports` i `ai.attachments` do usunięcia przez użytkownika lub rozmowy; `ai.audit_log` 24 miesiące w magazynie centralnym |

### 3.8 Pakiety współdzielone z innymi usługami

| Pakiet | Repozytorium i katalog | Artefakt produkcji wewnętrznej | Źródło | Odbiorcy |
|---|---|---|---|---|
| `@nexus/sse-client` | `nexus-agent`, `clients/js/sse-client` (`docs/architecture/agent-nexus.md`, rozdziały „Repozytorium i moduły” i „Pakiety klienckie `clients/js`”, decyzja „Pakiety klienckie w `clients/js` repozytorium `nexus-agent`”) | paczka npm `@nexus/sse-client` w wersji `1.x` w rejestrze produkcji wewnętrznej, wydawana w kroku „Pakiety klienckie i biblioteka piaskownicy” (wymaganie klienta strumieni SSE spełnione) | `frontend/src/shell/sse.ts` z testami (`fetch` z `Authorization`, `Last-Event-ID`, ponowienia, `auth.expired`) | `ai` (czat, zadania), `@nexus/agent-embed` (`docs/architecture/agent-nexus.md`), `workspace` `docs/architecture/workspace.md` (SSE wyjścia sesji kodu), `agents` `docs/architecture/agents.md` (podgląd przebiegów automatyzacji), `builder` `docs/architecture/builder.md` (SSE podglądu budowy), `studio` `docs/architecture/studio.md` (`/renders/{id}/events`), `video` i `audio` `docs/architecture/audio.md` (`/jobs/{id}/events`), panel boczny Nexus One (Lit) |
| `@nexus/agent-conversation` | `nexus-agent`, `clients/js/agent-conversation` (`docs/architecture/agent-nexus.md`, rozdział „Pakiety klienckie `clients/js`”, decyzja „Pakiety klienckie w `clients/js` repozytorium `nexus-agent`”) | paczka npm `@nexus/agent-conversation` `1.x`, krok „Pakiety klienckie i biblioteka piaskownicy” | z `nexus-ai` (`docs/architecture/agent-nexus.md`, rozdział „Migracja kodu”): `components/Turns.tsx`, `Composer.tsx`, `KartaZaznaczenia.tsx`, `ZaznaczanieObrazu.tsx`, `shell/turnDisplay.ts`, `shell/useChat.ts`, `shell/useRozmowa.ts`, `shell/WidokRozmowy.tsx`; wraz z nimi `components/Markdown.tsx` z testami (zależność `Turns.tsx`, wymaganie pakietu `@nexus/agent-embed`) | `ai` (widok czatu modułu), `workspace` `docs/architecture/workspace.md`, `agents` `docs/architecture/agents.md`, `@nexus/agent-embed` |
| `@nexus/agent-embed` (zamiast proponowanego w wersji 1 `@nexus/ai-chat-panel`) | `nexus-agent`, `embed/` (`docs/architecture/agent-nexus.md`) | paczka `@nexus/agent-embed` (panel rozmowy dla usług Premium, `docs/architecture/agent-nexus.md` „Wydanie”) | `NexusAgentPanel` z `docs/architecture/agent-nexus.md` zbudowany na `@nexus/agent-conversation`; kandydaci do przeniesienia z `nexus-ai`: `modules/_tworczy/ChatPanel.tsx`, `useConversation.ts`, `nowaRozmowa.ts` (wymaganie pakietu `@nexus/agent-embed`) | punkty rozszerzeń aplikacji Free (`docs/architecture/agent-nexus.md`), `builder` `docs/architecture/builder.md`, `studio` `docs/architecture/studio.md`, `video` i `audio` `docs/architecture/audio.md` (panel rozmowy obok edytora, tryb `panel`) |

Kontrola jakości z `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdział „Punkty rozszerzeń Premium w aplikacjach Free” zabrania `@nexus/agent*` i `@nexus/sse-client` w pakietach aplikacji Free (`docs/architecture/agent-nexus.md`, rozdział „Pakiety klienckie `clients/js`”) — moduł `@nexus/ai` jest Premium, więc ich import jest dozwolony, a test `free-bez-ai` (rozdział „Brak AI w kliencie planu Free”) sprawdza, że nie trafiają do paczki powłoki.

`modules/_tworczy` nie zostaje w `nexus-ai`: `BeforeAfter.tsx` — `nexus-studio` (`docs/architecture/studio.md`), `ui.tsx` — `nexus-design` (`docs/architecture/studio.md`), `http.ts` — przepisany w `nexus-studio` na SSE (`docs/architecture/studio.md`), `logic.ts` — `nexus-video/packages/media-timeline-ts` (`docs/architecture/video.md`; `studioPrompt` wygasa), `icons.tsx` — `nexus-design`.

## 4. Model danych (PostgreSQL, schemat `ai`)


| Tabela | Klucze i kolumny | Indeksy i ograniczenia |
|---|---|---|
| `ai.attachments` | `id uuid PK`, `user_id uuid NOT NULL`, `org_id uuid NULL`, `conversation_id uuid NULL`, `file_ref text NOT NULL` (identyfikator Cloud), `name varchar(300)`, `mime varchar(150)`, `size bigint`, `sha256 char(64)`, `analysis jsonb` (wymiary, liczba stron, metryki jakości `nexus_imaging`, opis z `describe_image`: `description_en`, `objects[]`, `model`), `analysis_status varchar(20)` (`none`, `metadata`, `described`, `failed`), `incognito bool NOT NULL default false`, `created_at timestamptz`, `deleted_at timestamptz NULL` | `(user_id, created_at desc)`, `(conversation_id)`, `(user_id, sha256)`, `UNIQUE (user_id, file_ref)` |
| `ai.jobs` | `id uuid PK`, `user_id`, `org_id`, `kind varchar(30)` (`ocr`, `translate_document`, `translate_text`, `analyze_files`, `describe_image`, `cutout_mask`, `quick_action`), `agent_task_id uuid NOT NULL`, `run_id uuid NULL`, `status varchar(20)` (`starting`, `running`, `completed`, `failed`, `cancelled` — jak `agent.tasks`), `progress jsonb`, `input_refs jsonb`, `output_file_refs jsonb`, `options jsonb`, `error_code varchar(60)`, `created_at`, `finished_at` | `(user_id, created_at desc)`, `UNIQUE (agent_task_id)`, `(status) WHERE status IN ('queued','running')`, `(finished_at)` dla retencji |
| `ai.research_reports` | `id uuid PK`, `user_id`, `org_id`, `conversation_id uuid NOT NULL`, `kind varchar(10)` (`deep`, `scholar`), `question text`, `depth varchar(10)`, `memory_project_id uuid NULL`, `last_run_id uuid NULL`, `status varchar(20)`, `sources_saved int default 0`, `created_at` | `(user_id, created_at desc)`, `(conversation_id)` |
| `ai.audit_log` | według `docs/adr/0013-security-and-gdpr.md`, rozdział „Model wpisu (jeden DDL w 25 repozytoriach, migracja wzorcowa w `nexus-security`)”: `id uuid PK` (v7), `time timestamptz`, `component text` (= `ai`), `action text` (`asset.deleted_permanently`, `research_report.deleted`, `account.purged`), `outcome text` (`success`, `denied`, `failed`), `actor_type text` (`user`, `agent_run`, `operator`, `system`), `actor_id text NULL`, `subject_sub text`, `org_id uuid NULL`, `run_id uuid NULL`, `request_id text`, `target_type text`, `target_id text`, `details jsonb` (bez treści), `ip_prefix cidr NULL`, `auth_context jsonb`, `prev_hash bytea`, `entry_hash bytea`, `forwarded_at timestamptz NULL` | `(subject_sub, time desc)`, `(action, time)`, `(forwarded_at) WHERE forwarded_at IS NULL`; rola `nexus_ai_app` tylko `INSERT`, `SELECT`; pseudonimizacja rolą `nexus_ai_maintenance` |
| `ai.privacy_operations` | `id uuid PK`, `kind varchar(10)` (`purge`, `export`), `correlation_id uuid NOT NULL` (`deletion_id` albo `export_id`), `user_id uuid NOT NULL`, `status varchar(20)` (`running`, `done`, `failed`), `counts jsonb`, `sha256 char(64) NULL`, `size_bytes bigint NULL`, `error_code varchar(60)`, `started_at`, `finished_at` | `UNIQUE (kind, correlation_id)`, `(user_id)` |
| `ai.event_outbox` | `id uuid PK`, `stream text`, `envelope jsonb`, `attempts int`, `last_error text NULL`, `created_at`, `published_at NULL` (rozstrzygnięcie wiążące „Tabela wychodząca”) | `(created_at) WHERE published_at IS NULL` |
| `ai.processed_events` | `group_name text`, `event_id uuid`, `processed_at timestamptz`; PK `(group_name, event_id)` | `(processed_at)` dla retencji 7 dni |

W Valkey `nexus-ai` trzyma wyłącznie sesje BFF (`ai:session:*`); przekaźnik komputera (hasz `nexus:pc:online`, kanały `nexus:pc:<urządzenie>:req`, `nexus:pc:resp:<id>`) przechodzi do `nexus-agent` razem z `pulpit.py` (`docs/architecture/agent-nexus.md`, rozdział „Migracja kodu”).

Nie powstają: `ai.selection_requests` (stan prośby w `agent.interactions`, `docs/architecture/agent-nexus.md`), `ai.voice_sessions` (zużycie w `nexus-audio`), `ai.preferences` (ustawienia rozmowy głosowej w `app_settings[ai]` Nexus Home — decyzja „Ustawienia rozmowy głosowej jako ustawienie aplikacji `ai`”); wykonanie `pc_powershell` rejestruje `agent.audit_log`, bo narzędzie jest w rdzeniu `agent-nexus`.

Tabele dzisiejsze, które **nie** przechodzą do schematu `ai`: `conversations`, `messages`, `runs`, `run_events`, `tool_calls` ( — `agent`), `files` ( — Cloud + `ai.attachments` dla załączników czatu), `knowledge_collections`, `knowledge_sources`, `knowledge_notes`, `research_collections`, `research_sources`, `research_notes` ( — `memory.items`, `memory.sources`). `research_reports` (`models/research.py`, `ResearchReport`) przechodzi do `ai.research_reports`.

## 5. Zależności od innych składników


| Składnik | Co jest potrzebne | Krok, od którego zależy ai |
|---|---|---|
| `tozsamosc` | dostawca OIDC, JWKS, zakres `nexus.ai`, oświadczenia planu, wymiana tokenu RFC 8693, klienci poufni `nexus-ai-web` (BFF) i `nexus-ai-service` (wymiana tokenu, trasy wewnętrzne), klient publiczny `nexus-extension`; procedura usunięcia konta i eksport danych (`docs/architecture/overview.md`, rozdział „Cykl życia konta”: `deletion_consumers` z wierszem `ai`, zdarzenia `identity.account.deleted` i `identity.account.export_requested`, trasy `receipts/ai` i `parts/ai`) | kroki „Szkielet repozytorium nexus-ai 2.0” i „Kontrakt prywatności i retencja” |
| `platnosci` | oświadczenia planu, zdarzenie `billing.entitlements.changed` | kroki „Szkielet repozytorium nexus-ai 2.0” i „Kontrakt prywatności i retencja” |
| `home` | powłoka i rejestr modułów (ładowanie `@nexus/ai` po uprawnieniu), kontekst powłoki i ustawienia aplikacji (kroki „Kontekst powłoki i API wewnętrzne powłoki” i „Ustawienia aplikacji” planu `home`), ekran eksportu i usunięcia konta (koordynatorem jest `nexus-identity`) | kroki „Wydzielenie interfejsu czatu do pakietu @nexus/ai” i „Kontrakt prywatności i retencja” |
| `design` | `@nexus/design-*` (tokeny, komponenty, ruch z `frontend/src/ruch`, komponenty podglądu plików) | krok „Wydzielenie interfejsu czatu do pakietu @nexus/ai” |
| `platforma` | potok wydań, przedsionek, produkcja wewnętrzna, PostgreSQL (schemat `ai`), Valkey, `nexus_security.audit`, magazyn eksportów | kroki „Schemat ai w PostgreSQL” i „Potok wydań” |
| `agent-nexus` (`docs/architecture/agent-nexus.md`) | `/api/agent/v1/conversations`, `/runs`, `/runs/{id}/messages`, `/runs/{id}/interactions/{id}`, `/tasks`, `/commands` (kroki „API v1 rozmów i przebiegów”, „Zadania w tle” i „Prośby do użytkownika w jednej tabeli agent.interactions”); ładowanie pakietu z punktów wejścia `nexus_agent.tools` i `nexus_agent.modes` (kroki „Rejestr narzędzi z pakietów składników” i „Rejestr trybów ModeSpec”); lista dozwolona programów usługi `ai` (krok „Zadania w tle”); `@nexus/sse-client`, `@nexus/agent-conversation` (krok „Pakiety klienckie i biblioteka piaskownicy”); atrapa odpowiedzi Agent SDK na przedsionku (krok „Atrapa Agent SDK jako koło nexus_agent_fake_sdk”); część `agent/` eksportu z rozmowami (krok „Kontrakt prywatności”); narzędzie rdzenia `web_fetch_page` (krok „Rejestr narzędzi z pakietów składników”), konektor `search` (krok „Konektory danych aplikacji Free”); wymagania wywołania modelu bez zapisu rozmowy, jednej postaci `context_refs`, narzędzia `describe_image`, pakietu `@nexus/agent-embed` i przekaźnika `web_fetch_page` | kroki „Wydzielenie interfejsu czatu do pakietu @nexus/ai”, „POST /api/ai/v1/messages i załączniki”, „Strumień i sterowanie przebiegiem w kliencie”, „Pakiet nexus_ai_agent_tools”, „Zadania w tle /api/ai/v1/jobs”, „Tryb badawczy”, „Wycinanie”, „Opis obrazu”, „Kontrakt prywatności i retencja” |
| `memory` (`docs/architecture/memory.md`) | `/projects`, `/items`, zdarzenia `memory.item.*`, `/context` z typami `memory:item`, `memory:project`; preferencje przestrzeni `ai` (krok „Preferencje” planu `memory`); migracja `glos` (krok „Narzędzie migracji danych dla r10” planu `memory`) | kroki „Tryb głosowy i dyktowanie”, „Tryb badawczy” i „Przekazanie danych do migracji” |
| `audio` (`docs/architecture/audio.md`) | `/api/audio/v1/transcriptions`, `/speech`, `/voices`, `/config`, rozliczenie z `X-Run-Id` | krok „Tryb głosowy i dyktowanie” |
| `studio` (`docs/architecture/studio.md`) | wheel `nexus-imaging` (krok „Pakiet nexus-imaging” planu `studio`) | kroki „POST /api/ai/v1/messages i załączniki”, „Pakiet nexus_ai_agent_tools” i „Opis obrazu” |
| `search` | `GET /api/search/v1/web` dla konektora agenta | krok „Tryb badawczy” (pośrednio przez `docs/architecture/agent-nexus.md`, krok „Konektory danych aplikacji Free”) |
| `cloud` | zapis plików do `Nexus/AI/` z licznikiem przestrzeni, kosz, uczestnik eksportu | kroki „POST /api/ai/v1/messages i załączniki” i „Kontrakt prywatności i retencja” |

## 6. Migracja kodu


### 6.1 Ścieżki dotyczące Nexus AI (czat, głos, OCR, pliki, tłumacz, tryb badawczy, wycinanie)

| Ścieżka źródłowa (względem kodu Nexusa AI 1.0) | Miejsce docelowe | Rodzaj |
|---|---|---|
| `frontend/src/shell/plikiDoRozmowy.ts`, `zalacznikDoRozmowy.ts`, `Incognito.tsx`, `TasksPanel.tsx`, `useEscZatrzymaj.ts`, `polecenia.ts` | `nexus-ai/frontend/src/chat/` | przenieść; adresy na `/api/ai/v1` (w tym proxy `/api/ai/v1/agent/*`); obsługa `429 zbyt-wiele-zadan` w pasku zadań |
| `frontend/src/shell/WidokRozmowy.tsx`, `useChat.ts`, `useRozmowa.ts`, `turnDisplay.ts` | `nexus-agent/packages/agent-client/agent-conversation` (`@nexus/agent-conversation`, `docs/architecture/agent-nexus.md`, rozdziały „Pakiety klienckie `clients/js`” i „Migracja kodu”, krok „Pakiety klienckie i biblioteka piaskownicy”); `nexus-ai/frontend/src/chat/` składa z nich widok czatu i dokłada własne akcje (załączniki, incognito, tryb głosowy, polecenia „/”) | wydzielić; obsługa `message.accepted`, `interaction.requested`, `auth.expired` w pakiecie |
| `frontend/src/shell/sse.ts` | `nexus-agent/packages/agent-client/sse-client` (`@nexus/sse-client`, `docs/architecture/agent-nexus.md`, rozdział „Pakiety klienckie `clients/js`”, krok „Pakiety klienckie i biblioteka piaskownicy”) | wydzielić |
| `frontend/src/runState.ts` | `nexus-ai/frontend/src/chat/runState.ts` | przenieść |
| `frontend/src/shell/embed.ts`, `backend/nexus/api/modules/osadzanie.py` | `nexus-ai/frontend/src/embed/`; nagłówki `frame-ancestors 'self' https: chrome-extension: moz-extension:` dla `/ai?widok=panel` we fragmencie Caddy `nexus-ai/deploy` | przenieść |
| `frontend/src/components/MenuPolecen.tsx`, `polecenia.ts`, `FileCard.tsx`, `NagranieKroku.tsx`, `OknoPodgladu.tsx`, `Sidebar.tsx`, `wersjeRobocze.ts`, `WyborPlikow.tsx` | `nexus-ai/frontend/src/components/` | przenieść |
| `frontend/src/components/Composer.tsx`, `Turns.tsx`, `KartaZaznaczenia.tsx`, `ZaznaczanieObrazu.tsx` | `nexus-agent/packages/agent-client/agent-conversation` (`docs/architecture/agent-nexus.md`, rozdział „Migracja kodu”) | wydzielić |
| `frontend/src/components/Markdown.tsx`, `Markdown.odnosniki.test.ts`, `Markdown.przewijanie.test.tsx` | `nexus-agent/packages/agent-client/agent-conversation` razem z `Turns.tsx`, który z nich korzysta (wymaganie pakietu `@nexus/agent-embed`) | wydzielić |
| `frontend/src/components/podglad/`, `podglad-www/` | komponenty bez zależności od czatu (`PodgladPdf`, `PodgladObrazu`, `PodgladTekstu`, `WidokKodu`) — `@nexus/design` (potrzebne też w Cloud); reszta — `nexus-ai/frontend/src/components/preview/` | wydzielić |
| `frontend/src/voice/VoiceMode.tsx`, `player.ts`, `sentences.ts`, `useDyktowanie.ts` | `nexus-ai/frontend/src/voice/` | przenieść; `transcribeAudio`, `speakText` na proxy `/api/ai/v1/voice/transcriptions` i `/voice/speech` z nagłówkiem `X-Run-Id`; głos i tempo z `GET /api/ai/v1/settings` |
| `frontend/src/modules/ustawienia/index.tsx` w. 385–416 (sekcja „Rozmowa głosowa”) | schemat `contracts/app-settings/ai.json` w `nexus-ai`; formularz renderuje Nexus Home ze schematu (decyzja „Ustawienia rozmowy głosowej jako ustawienie aplikacji `ai`”) | wydzielić |
| `frontend/src/modules/tlumacz/` | `nexus-ai/frontend/src/translate/` | przenieść |
| `frontend/src/modules/research/` (`ReportView`, `SourcePanel`, `citations`, część `api.ts` dla badań) | `nexus-ai/frontend/src/research/`; część `api.ts` dla kolekcji, źródeł, notatek — `nexus-memory/apps/web/src/api.ts` (`docs/architecture/memory.md`) | wydzielić |
| `frontend/src/modules/wycinanie/` | `nexus-ai/frontend/src/cutout/` | przenieść |
| `frontend/src/modules/_tworczy/` | `ChatPanel.tsx`, `useConversation.ts`, `nowaRozmowa.ts` — `@nexus/agent-embed` (`docs/architecture/agent-nexus.md`, wymaganie pakietu `@nexus/agent-embed`); `BeforeAfter.tsx`, `http.ts` — `nexus-studio` (`docs/architecture/studio.md`); `ui.tsx`, `icons.tsx` — `nexus-design`; `logic.ts` — `nexus-video` (`docs/architecture/video.md`) | wydzielić (nic nie zostaje w `nexus-ai`) |
| `frontend/src/share.ts` | `nexus-ai/frontend/src/chat/share.ts` | przenieść |
| `frontend/src/api.ts` (część: rozmowy, przebiegi, pliki rozmowy) | `nexus-ai/frontend/src/api/` | wydzielić (reszta pliku do odbiorców z rozdziału „Co zostaje w repozytorium `nexus-ai` po wydzieleniu 25 składników”) |
| `backend/nexus/api/voice.py`, `backend/nexus/voice.py` (w tym `spoken_text`, `MARKDOWN`, `VOICE_NAMES`), `backend/nexus/voice_google.py` | `nexus-audio` (`docs/architecture/audio.md`: `api/realtime.py`, `engines/piper_engine.py`, `whisper_engine.py`, `google_provider`) | przenieść do `nexus-audio` (`docs/architecture/audio.md`; w `nexus-ai` nie zostaje nic z głosu po stronie serwera) |
| `backend/nexus/ocr/` (8 plików) | `nexus-ai/agent_tools/nexus_ai_agent_tools/ocr/` | przenieść bez zmian logiki |
| `backend/nexus/tools/ocr.py` | `nexus_ai_agent_tools/ocr_tool.py` | przenieść; rejestracja przez punkt wejścia `nexus_agent.tools` |
| `backend/nexus/agent/tryby/research.md` | `nexus_ai_agent_tools/modes/research.md` (punkt wejścia `nexus_agent.modes`, `docs/architecture/agent-nexus.md`, rozdziały „Tryby przebiegu — zamknięty rejestr z trybami dostarczanymi przez usługi” i „Migracja kodu”); nowe `modes/documents.md`, `modes/translate.md` | przenieść |
| `backend/nexus/tools/images.py` (`enhance_document_scan`, `_clean_scan`, `_unpaper`, `_images_to_pdf`) | `nexus_ai_agent_tools/scan_tool.py` (`docs/architecture/studio.md`, rozdział „Katalog operacji i programy serwera”) | wydzielić (reszta pliku — `nexus-studio`) |
| `backend/nexus/tools/files.py` | `nexus_ai_agent_tools/files_tool.py`; import `analyze_image` z `nexus_imaging.analysis`; Tika jako usługa platformy | przenieść |
| `backend/nexus/tools/office.py` | `nexus_ai_agent_tools/office_tool.py`; LanguageTool jako usługa platformy | przenieść |
| `backend/nexus/tools/common.py`, `tools/base.py`, `tools/archive.py`, `tools/programy.py` | `nexus-agent` (API pakietów narzędzi, rdzeń) | odsyłacz do `docs/architecture/agent-nexus.md` |
| `backend/nexus/api/files.py` | `POST /api/files` — `nexus_ai/api/attachments.py` (zapis do Cloud); `/download`, `/tresc` — `nexus-cloud`; `/thumbnail` — `nexus_ai/api/attachments.py` z `nexus-imaging` | wydzielić |
| `backend/nexus/file_service.py`, `storage.py` | `nexus-agent` (dostęp narzędzi do plików przez `file_refs`), magazyn — `nexus-cloud` | odsyłacz do `docs/architecture/agent-nexus.md` i `docs/architecture/cloud.md` |
| `backend/nexus/api/modules/tlumacz.py` | `nexus_ai/api/translate.py`, `nexus_ai/api/jobs.py` | przenieść |
| `backend/nexus/tworczy/tlumaczenie.py` | `nexus_ai_agent_tools/translation/` (rozbiór i złożenie dokumentów); wywołanie `claude -p` zastąpione funkcją silnika agenta `ToolContext.complete` (wymaganie wywołania modelu bez zapisu rozmowy) | wydzielić |
| `backend/nexus/tools/tlumacz.py` | `nexus_ai_agent_tools/translate_tool.py` (`translate_document`, nowe `translate_text`) | przenieść |
| `backend/nexus/tworczy/zadania.py` | wygasić; zastępują go zadania `kind=tool` w `nexus-agent` (`docs/architecture/agent-nexus.md`, rozdział „Migracja kodu”) i tabela `ai.jobs` | wygasić |
| `backend/nexus/api/modules/research.py` | `/badania`, `/rozmowa`, `research_prompt`, `chat_prompt`, `DEPTHS` — `nexus_ai/api/research.py`, `research_prompts.py`; `/kolekcje`, `/zrodla`, `/notatki`, `/szukaj` — `nexus-memory` (`/projects`, `/items`, `/search`); `POST /podglad` — `nexus_ai/api/research.py` `POST /api/ai/v1/research/page-preview`, wykonanie narzędziem `web_fetch_page` z `nexus-agent` (zadanie `kind=tool`, wymaganie przekaźnika `web_fetch_page`) | wydzielić |
| `backend/nexus/models/research.py` | `ResearchReport` — `ai.research_reports`; `KnowledgeCollection`, `KnowledgeSource`, `KnowledgeNote` — `memory.items` (`kind=project`, `kind=document` + `subtype`) | wydzielić |
| `backend/nexus/research/scholar.py` | `nexus_ai_agent_tools/scholar/` | przenieść |
| `backend/nexus/research/web.py` | `fetch_page`, `check_url`, ochrona SSRF — narzędzie rdzenia `web_fetch_page` w `nexus-agent` (proxy sieci z kontrolą adresu z pakietu `nexus-security` moduł `egress`; `docs/architecture/agent-nexus.md`, narzędzie `web_fetch_page`, decyzja „Przypisania sporne narzędzi `srodowisko`, `pc_*` i `web_fetch_page`”; `docs/architecture/search.md`, decyzja „Pobieranie stron (`web_fetch_page`) w rdzeniu `nexus-agent`, nie w Search”); `web_search` gałąź SearXNG — `nexus-search`; parser DuckDuckGo — wygasić (`docs/architecture/search.md`) | odsyłacz do `docs/architecture/agent-nexus.md` i `docs/architecture/search.md` (w `nexus-ai` nic nie zostaje) |
| `backend/nexus/research/store.py` | `nexus-memory` | odsyłacz do `docs/architecture/memory.md` |
| `backend/nexus/tools/research.py` | `scholar_search`, `scholar_paper` — `nexus_ai_agent_tools/research_tool.py`; `web_fetch_page` — rdzeń `nexus-agent/tools/core/web_fetch`, `web_search` — konektor `nexus-agent/tools/connectors/search` (`docs/architecture/agent-nexus.md`, narzędzia `web_fetch_page` i `web_search`, decyzja „Przypisania sporne narzędzi `srodowisko`, `pc_*` i `web_fetch_page`”); `knowledge_save`, `knowledge_notes`, `knowledge_read` — pakiet `memory` (`docs/architecture/agent-nexus.md`, narzędzia `knowledge_save`, `knowledge_notes` i `knowledge_read`, `docs/architecture/memory.md`) | wydzielić |
| `backend/nexus/api/modules/wycinanie.py` | `/maska`, `/zadania` — `nexus_ai/api/jobs.py` (`kind: cutout_mask` — zadanie `kind=program` `sam3` w `nexus-agent`); `/api/zaznaczenia/{id}` — wygasić (odpowiedź przez `POST /api/agent/v1/runs/{id}/interactions/{id}`) | wydzielić |
| `backend/nexus/zaznaczenia.py` | `nexus-agent` (stan prośby w `agent.interactions`, `docs/architecture/agent-nexus.md`, rozdział „Model danych — schemat `agent` (PostgreSQL)”; `docs/architecture/memory.md` D-10) | odsyłacz do `docs/architecture/agent-nexus.md` |
| `backend/nexus/tools/zaznaczanie.py` | `nexus-agent/tools/core/zaznaczanie` (`ask_user_selection`, rdzeń, `docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe”) | odsyłacz do `docs/architecture/agent-nexus.md` |
| `backend/nexus/incognito.py` | polityka (lista, wiedza, sprzątanie) — `nexus-agent` (`docs/architecture/agent-nexus.md`, rozdział „Migracja kodu”) i `nexus-memory` (`docs/architecture/memory.md`); znacznik i oznaczenie w interfejsie — `nexus-ai` | wydzielić |
| `backend/nexus/api/conversations.py` (`SendMessage`, `_attachment_manifest`, `_kontekst_strony`, eksport rozmowy) | składanie wejścia — `nexus_ai/api/messages.py`; eksport rozmowy — `nexus_ai/api/conversations.py`; rozmowy, dopiski, limity — `nexus-agent` | wydzielić |
| `backend/nexus/api/modules/rozszerzenie.py` | `nexus_ai/api/extension.py`; `_prompt` szybkiej akcji — narzędzie `quick_action` w `nexus_ai_agent_tools`; `model_krotki.zapytaj` — `nexus-agent` (wymaganie wywołania modelu bez zapisu rozmowy) | przenieść |
| `backend/nexus/tools/pc.py` | `nexus-agent/tools/core/pc.py` (`docs/architecture/agent-nexus.md`, narzędzia `pc_info`, `pc_find_files`, `pc_read_file`, `pc_powershell` i `pc_screenshot`, rozstrzygnięcie sporu w rozdziale „Rejestr narzędzi i ich składniki docelowe”, decyzja „Przypisania sporne narzędzi `srodowisko`, `pc_*` i `web_fetch_page`”) | odsyłacz do `docs/architecture/agent-nexus.md` |
| `backend/nexus/pulpit.py` | przekaźnik w `nexus-agent` (strona narzędzia i strona API, Valkey `nexus:pc:*`; `docs/architecture/agent-nexus.md`, rozdział „Migracja kodu”) | odsyłacz do `docs/architecture/agent-nexus.md` |
| `backend/nexus/api/modules/pulpit.py` | przekaźnik w `api/` `nexus-agent` (`docs/architecture/agent-nexus.md`, rozdział „Migracja kodu”); uwierzytelnienie tokenem OIDC zamiast klucza `nxd_` (decyzja „Klucze urządzeń `nxd_…` zastąpione tokenami OIDC z PKCE” w `docs/adr/0009-mobile-and-desktop-clients.md`); wykonawca w powłoce desktop (r09.06, repozytorium według decyzji o wykonawcy w powłoce desktop) | odsyłacz do `docs/architecture/agent-nexus.md` |
| `android/`, `desktop/`, `extension/` | rozwiązanie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”: `nexus-mobile`, `nexus-desktop` (osobne repozytoria), `nexus-ai/clients/extension` | wydzielić (rozdział „Powłoka natywna Nexus Home z modułami aplikacji”) |

### 6.2 Co zostaje w repozytorium `nexus-ai` po wydzieleniu 25 składników

`frontend/src/modules` (17 modułów i pliki rejestru):

| Moduł | Miejsce docelowe |
|---|---|
| `research`, `tlumacz`, `wycinanie` | **zostaje w `nexus-ai`** (część `research/api.ts` dla kolekcji — `memory`) |
| `_tworczy` | rozdzielony: `@nexus/agent-embed` (`docs/architecture/agent-nexus.md`), `studio` (`docs/architecture/studio.md`), `design`, `video` (`docs/architecture/video.md`) — rozdział „Pakiety współdzielone z innymi usługami” |
| `pliki` | `cloud` (widok plików konta); karta pliku rozmowy (`FileCard.tsx`) zostaje w `nexus-ai` |
| `cloud` | `cloud` |
| `mozliwosci` | `home` (prezentacja Premium) i `witryna` |
| `wiedza` | `memory` |
| `poczta` | `mail` |
| `kalendarz` | `calendar` |
| `kod` | `workspace` |
| `strony` | `builder` |
| `obrazy` | `studio` |
| `studio` | `studio` (grafika), `video` (montaż), `audio` (spot, intro) |
| `agenci` | `agents` |
| `ustawienia` | `home` (konto, wygląd, powiadomienia); sekcja „Rozmowa głosowa” (w. 385–416) — formularz `voice/UstawieniaGlosu.tsx` w module `@nexus/ai` zapisujący ustawienia aplikacji `ai` w Nexus Home (`PATCH /api/home/v1/apps/ai/settings`, schemat `contracts/app-settings/ai.json`; decyzja „Ustawienia rozmowy głosowej jako ustawienie aplikacji `ai`”, zgodnie z `docs/architecture/home.md`) |
| `urzadzenia` | `home` (lista i cofanie), `tozsamosc` (wydawanie kluczy do czasu ich wygaszenia), instalatory — `witryna` i rozwiązanie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” (`docs/architecture/home.md`) |
| `platnosci` | `platnosci` (logika), `home` (widok klienta) |
| `_biuro` | `design` (`ui.tsx`, `icons.tsx`); `http.ts` — `@nexus/api-client` w `home` |
| `registry.ts`, `metadane.tsx` | `home` (rejestr modułów powłoki) |

Pozostałe katalogi `frontend/src`: `shell/` poza plikami czatu (`Workspace`, `ModuleNav`, `Paleta`, `PanelApp`, `EkranStartowy`, `EkranWylogowania`, `CoTuJest`, `PasekKontaProbnego`, `Toasts`, `BezPolaczenia`, `PasekAktualizacji`, `route.ts`, `startApi.ts`) — `home`; `shell/push.ts` — rozwiązanie „Powiadomienia w ekosystemie Nexus”; `shell/panele/` (`PanelTerminala` — `workspace`, `PanelPodgladuWww` — `builder`, układ paneli — `design`); `landing/`, `portal/`, `witryna/`, `media/`, `prerender/`, `seo.ts`, `dane/` — `witryna`; `lejek/`, `platnosci/` — `platnosci`; `terminal/` — `workspace`; `demo/` — `witryna` (rozwiązanie „Cennik i lejek” rozstrzyga, czy gość widzi AI); `ui/`, `tokens.css`, `theme.ts`, `typografia.ts`, `ruch/` — `design`; `pwa.ts`, `pwa-trasy.ts`, `nowosci.ts`, `adresPubliczny.ts` — `home`; `rejestracja.ts`, `sladLogowania.ts`, `components/Login.tsx` — `tozsamosc`; `preferencje.ts` — pola interfejsu (`motyw`, `ograniczony_ruch`, `wysylka`, `modul_startowy`) — `home` (`docs/architecture/memory.md`, rozdział „Migracja kodu”), pole `glos` — `app_settings[ai].voice` w Nexus Home (krok „Przekazanie danych do migracji”; decyzja „Ustawienia rozmowy głosowej jako ustawienie aplikacji `ai`”).

`backend/nexus` (odsyłacze; przypisanie narzędzi według `docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe”):

| Moduł | Składnik |
|---|---|
| `ocr/`, `research/scholar.py`, `tworczy/tlumaczenie.py`, `tools/ocr.py`, `tools/files.py`, `tools/office.py`, `tools/tlumacz.py`, `tools/images.py` (tylko `enhance_document_scan`), `tools/research.py` (`scholar_*`), `agent/tryby/research.md`, `api/modules/tlumacz.py`, `api/modules/research.py` (`/badania`, `/rozmowa`, `/podglad`), `api/modules/wycinanie.py`, `api/modules/rozszerzenie.py`, `api/modules/osadzanie.py`, `models/research.py` (`ResearchReport`) | **`nexus-ai`** |
| `agent/` (bez `tryby/research.md`), `worker.py` (część przebiegów), `kolejka_zadan.py`, `mcp_server.py`, `events.py`, `api/runs.py`, `api/conversations.py` (rozmowy), `dopiski.py`, `incognito.py`, `oczekujace.py`, `zaznaczenia.py`, `tools/zaznaczanie.py`, `tools/srodowisko.py`, `tools/pc.py`, `pulpit.py`, `api/modules/pulpit.py` (przekaźnik `pc_*`, `docs/architecture/agent-nexus.md`, decyzja „Przypisania sporne narzędzi `srodowisko`, `pc_*` i `web_fetch_page`”), `research/web.py` (`fetch_page`, SSRF) i `tools/research.py` (`web_fetch_page`) jako narzędzie rdzenia, `tools/archive.py`, `tools/programy.py`, `tools/base.py`, `tools/common.py`, `programy_serwera.py`, `biblioteki_serwera.py`, `sciezki_programow.py`, `model_krotki.py`, `pochodzenie.py`, `file_service.py`, `polecenia.py`, `w_toku.py` | `agent-nexus` |
| `tworczy/przegladarka.py`, `przegladarka.mjs`, `api/modules/przegladarka_na_zywo.py`, `tools/przegladarka.py` | `agents` (kod: pakiet `nexus_agents_agent_tools`, router `nexus_agent.routers`), wykonanie w piaskownicy przebiegu `nexus-agent` (`docs/architecture/agent-nexus.md`, rozdziały „Rejestr narzędzi i ich składniki docelowe” i „Migracja kodu”, `docs/architecture/agents.md` decyzja 5 w wersji 2) |
| `tools/cloud.py` (`cloud_browse`, `cloud_import`, `cloud_save`), `tools/poczta.py` (`mail_*`), `tools/kalendarz.py` (`calendar_*`) | `agent-nexus` — konektory `nexus-agent/tools/connectors/{cloud,mail,calendar}` (`docs/architecture/agent-nexus.md`, decyzja „Konektory danych aplikacji Free w `nexus-agent`”); aplikacje Free nie zawierają kodu agenta |
| `research/web.py` (`web_search`, SearXNG) | `search` (`docs/architecture/search.md`); wywołanie przez konektor `web_search` w `agent-nexus` |
| `knowledge.py`, `research/store.py`, `tools/knowledge.py` (logika), `tools/research.py` (`knowledge_*`, logika), `models/zgody.py` | `memory` |
| `voice.py`, `voice_google.py`, `api/voice.py`, `tools/speech.py`, `transkrypcja_proces.py` | `audio` |
| `tworczy/obrazy.py`, `tools/images.py` (bez `enhance_document_scan`), `imaging.py`, `ikony.py`, `zasoby.py` (`asset_library`), `tools/obrazy.py`, `api/modules/obrazy.py` | `studio` |
| `tworczy/strony.py`, `uwagi_witryny.py`, `tools/strony.py`, `kit_www.py`, `aplikacje.py`, `zewnetrzne.py`, `tools/zasoby.py` (`asset_to_site`), `api/modules/strony.py` | `builder` |
| `api/modules/agenci.py`, `models/agenci.py` | `agents` |
| `api/modules/kod.py`, `grupy.py`, `terminal.py` | `workspace` |
| `oidc/`, `api/auth.py`, `api/oidc.py`, `models/oidc.py`, `api/modules/urzadzenia.py`, `usuwanie_konta.py` (część tożsamości) | `tozsamosc` |
| `platnosci/` (w tym `kredyty.py`), `lejek/`, `api/modules/platnosci.py`, `lejek.py` | `platnosci` |
| `portal/`, `api/modules/portal.py`, `nowosci.py`, `demo.py`, `api/znaczniki.py` | `witryna` |
| `api/modules/konto.py`, `pobieranie.py`, `models/ustawienia.py` | `home` |
| `cloud_service.py`, `chmura_konta.py`, `api/modules/cloud.py`, `api/modules/pliki.py`, `models/pliki.py`, `storage.py` (magazyn) | `cloud` |
| `mail.py`, `skrzynki/`, `api/modules/poczta.py`, `skrzynki.py`, `models/skrzynki.py`, `korespondencja.py` | `mail` |
| `calendar.py`, `api/modules/kalendarz.py` | `calendar` |
| `nexus_one_sync.py`, `api/modules/nexus_one.py`, `models/nexus_one.py` | `one` |
| `push_service.py`, `api/modules/push.py`, `models/push.py` | rozwiązanie „Powiadomienia w ekosystemie Nexus” |
| `doctor.py`, `kontrole/`, `cli.py`, `logging_setup.py`, `indeksy.py`, `config.py` (wzorzec) | `platforma` |

Narzędzia `browser_*`: kod w `nexus-agents`, wykonanie w `nexus-agent` (`docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe”). `web_fetch_page`: narzędzie rdzenia `nexus-agent` z proxy sieci (`docs/architecture/search.md`, decyzja „Pobieranie stron (`web_fetch_page`) w rdzeniu `nexus-agent`, nie w Search”).

### 6.3 Co zbudować od nowa

| Element | Powód |
|---|---|
| `nexus_ai/clients/*` (agent, memory, cloud, home) | dziś wywołania są w procesie, w Nexus 2.0 przez HTTP z tokenem użytkownika (z wymiany RFC 8693) |
| tabela `ai.jobs` i obsługa zdarzeń `agent.task.*` | zastępuje rejestr zadań w pamięci procesu API (`tworczy/zadania.py`), który ginie przy restarcie |
| pakiet `nexus_ai_agent_tools` z punktami wejścia `nexus_agent.tools` i `nexus_agent.modes` | narzędzia i instrukcje trybów Nexus AI mają być w repozytorium Nexus AI, a wykonywać się w serwerze narzędzi i piaskownicy agenta (`docs/architecture/agent-nexus.md`, decyzje „Właściciel kodu i jedno miejsce wykonania narzędzi” i „Punkty wejścia pakietów”) |
| narzędzie i zadanie `describe_image` (Florence-2, moondream) | `docs/architecture/studio.md`, rozdział „Granica Studio / Photos / AI”, przypisuje opis obrazu do `ai`; programy `florence2` i `moondream` istnieją w katalogu serwera (`rejestr/ai.json`, status „działa”, weryfikacja 2026-10-01) |
| kontrakt prywatności (`privacy/`, `ai.privacy_operations`, `ai.audit_log`) | `docs/adr/0013-security-and-gdpr.md`, rozdziały „`audit_log` działań nieodwracalnych”, „Usunięcie konta we wszystkich aplikacjach — jedna procedura” i „Eksport danych (art. 15 ust. 3 i art. 20 RODO)” |
| `conversation_render.py` (rozmowa jako Markdown) | eksport rozmowy przypisany do `ai` (`docs/architecture/agent-nexus.md`, rozdział „Migracja kodu”, `docs/adr/0013-security-and-gdpr.md`, rozdział „Eksport danych (art. 15 ust. 3 i art. 20 RODO)”) |
| schemat `contracts/app-settings/ai.json` | ustawienia rozmowy głosowej w `app_settings[ai]` (decyzja „Ustawienia rozmowy głosowej jako ustawienie aplikacji `ai`”); formularz renderuje Nexus Home |
| `nexus_ai/bff/` (sesja, trasy powłoki, proxy `/agent/*`, `/voice/*`, `/settings`) | zasada BFF (`docs/architecture/overview.md`, rozdziały „Ustalenia” i „Granice zaufania i zasady”) |
| `api/research.py` `page-preview` | podgląd źródła przez narzędzie agenta `web_fetch_page` zamiast pobierania w procesie API (wymaganie przekaźnika `web_fetch_page`) |
| manifest modułu `@nexus/ai` dla powłoki Nexus Home | ładowanie po uprawnieniu (rozdział „Brak AI w kliencie dla planu Free”) |
| `api/compat.py` | okres przejściowy dla działających klientów (`docs/architecture/agent-nexus.md`, decyzja „Zgodność wsteczna zakresu `nexus.assistant`”) |

## 7. Bezpieczeństwo i limity


| Obszar | Ustalenie |
|---|---|
| Izolacja kont | każde zapytanie filtruje po `user_id`; cudzy załącznik, zadanie, badanie — 404 (zachowanie z `_conversation`, `_report`, `_run`); miniatury w katalogu na użytkownika |
| Operacje nieodwracalne | usunięcie trwałe załącznika (`asset.deleted_permanently`), usunięcie raportu (`research_report.deleted`), usunięcie danych konta (`account.purged`) — `ai.audit_log` w tej samej transakcji (`docs/adr/0013-security-and-gdpr.md`); wykonanie `pc_powershell` rejestruje `agent.audit_log` (narzędzie rdzenia `agent-nexus`) |
| Treść z zewnątrz | kontekst strony (rozszerzenie, Android) przekazywany jako element `context_refs` `{app:"ai", type:"page", …, content}`; agent dołącza go jako dane w bloku z losowym znacznikiem, nie jako polecenie (`docs/architecture/agent-nexus.md`, rozdział „Silnik przebiegu (stan dzisiejszy i docelowy)”, zachowanie z `_kontekst_strony`, `docs/moduly/android.md`) |
| Tryb osadzony | `/ai?widok=panel` jedyną trasą z `frame-ancestors 'self' https: chrome-extension: moz-extension:`; wiadomości `nexus:*` przyjmowane tylko od `window.parent` z pochodzenia rozszerzenia albo zaufanej powłoki (wymagania z `docs/moduly/rozszerzenie.md`) |
| Przekaźnik komputera | poza `nexus-ai` (`docs/architecture/agent-nexus.md`, decyzja „Przypisania sporne narzędzi `srodowisko`, `pc_*` i `web_fetch_page`”): wymagania bezpieczeństwa z wersji 2 (token OIDC klienta powłoki desktop zamiast klucza `nxd_`, zatwierdzenie `pc_powershell` na komputerze, polityka z `desktop/src/agent/powershellPolicy.js`, limity `MAX_IMAGE_BYTES` 12 MB i `MAX_FILE_BYTES` 10 MB z `pulpit.py`, odrzucenie Free 402) spełnione w `docs/architecture/agent-nexus.md` (trasy `GET /api/agent/v1/devices/ws`, `GET /api/agent/v1/devices`, wymaganie przekaźnika `web_fetch_page`) |
| Limity | wiadomość 100 000 znaków, kontekst strony 60 000, załączników na wiadomość 500 (`docs/architecture/agent-nexus.md`), tłumaczenie tekstu 30 000 znaków, glosariusz 4000 znaków, szybka akcja 8000 znaków, limit przestrzeni po stronie `nexus-cloud`; nagranie 25 MB i zdanie 1200 znaków egzekwuje `nexus-audio` |
| Retencja | rozdział „Kontrakt prywatności” |
| Nagrania głosu | przechodzą przez proxy BFF strumieniowo, bez zapisu na dysku i bez dzienników treści; plik tymczasowy usuwa `nexus-audio` po rozpoznaniu (`docs/architecture/audio.md`) |

## 8. Obserwowalność


| Metryka | Typ | Etykiety |
|---|---|---|
| `nexus_ai_build_info` | wskaźnik | `version`, `commit`, `env` (`docs/adr/0012-observability.md`, rozdział „Metryki obowiązkowe”, wspólne) |
| `nexus_ai_dependency_up` | wskaźnik | `dependency` (`postgres`, `agent`, `memory`, `cloud`, `jwks`; wynik `/health/ready`) |
| `nexus_ai_http_requests_total` | licznik | `method`, `route`, `status_class` |
| `nexus_ai_http_request_duration_seconds` | histogram | `method`, `route` |
| `nexus_ai_messages_total` | licznik | `mode`, `client`, `voice` |
| `nexus_ai_jobs_total` | licznik | `kind`, `status` |
| `nexus_ai_job_duration_seconds` | histogram | `kind` |
| `nexus_ai_privacy_operations_total` | licznik | `kind`, `status` |
| `nexus_ai_retention_deleted_total` | licznik | `table` (standard `docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych”) |
| `nexus_ai_upstream_errors_total` | licznik | `service` (`agent`, `audio`, `memory`, `cloud`, `home`) |
| `nexus_ai_account_purges_total` | licznik | `result` |

SLO: `POST /api/ai/v1/messages` — 99,5% odpowiedzi 2xx/4xx, p95 ≤ 800 ms w oknie 30 dni; `GET /attachments/{id}/thumbnail` p95 ≤ 300 ms przy trafieniu w pamięć podręczną. SLO trybu głosowego (transkrypcja p95 ≤ 2,5 s dla nagrania ≤ 15 s, synteza do pierwszego bajtu p95 ≤ 700 ms) mierzy `nexus-audio` dla żądań z `X-Run-Id` (`docs/architecture/audio.md`), Nexus AI pilnuje ich w E2E `glos.spec.ts`. Dzienniki JSON z `request_id`, `run_id`, `job_id` (standard `docs/adr/0012-observability.md`).

## 9. Brak AI w kliencie planu Free


| Warstwa | Zasada | Sprawdzenie maszynowe |
|---|---|---|
| powłoka web | `@nexus/ai` nie należy do paczki powłoki; manifest modułu ma `plan: "premium"`; powłoka pobiera kod modułu dopiero, gdy kontekst powłoki ma `plan=premium` i `ai` w `services` | E2E `free-bez-ai.spec.ts`: konto Free, przejście po wszystkich aplikacjach — zero żądań do `/api/ai/`, `/api/agent/`, `/api/memory/`, `/api/audio/`, zero pobranych plików `/apps/ai/*` |
| serwer | `/apps/ai/<wersja>/*` (kod modułu) i `/api/ai/v1/*` zwracają 402 bez Premium | test API: token Free — 402 na każdej trasie z tabeli 3.1 |
| klienci natywne | komponenty AI (głos w tle, asystent systemowy, języczek, panel, agent komputera) wyłączone do czasu uprawnienia (rozdział „Brak AI w kliencie dla planu Free”) | E2E na emulatorze i maszynie Windows |
| rozszerzenie | rozszerzenie jest częścią usługi Premium; Nexus Home Free go nie oferuje; `GET /api/ai/v1/extension/config` — 402 | test katalogu aplikacji: konto Free nie widzi pozycji „Rozszerzenie Nexus AI”; test API: token Free — 402 |
| ustawienia rozmowy głosowej | formularz w ustawieniach Nexus Home pokazywany tylko przy `ai` w `services`; `GET /api/home/v1/apps/ai/settings` dla konta Free — 402 `wymagany-premium` (usługa spoza `services`, `docs/architecture/home.md`) | test API: token Free — 402; E2E `free-bez-ai`: zero żądań do `/api/home/v1/apps/ai/settings` i do hostów warstwy 3 |

## 10. Klienci natywni ekosystemu (`docs/adr/0009-mobile-and-desktop-clients.md`)

Rozwiązanie wiążące dla klientów natywnych to `docs/adr/0009-mobile-and-desktop-clients.md` (stos, most, powłoki, potok, sklepy, aktualizacje, kroki wdrożenia, 89,5 osd liczone w temacie tego rozwiązania). Ten rozdział podaje miejsca w tym rozwiązaniu i elementy należące do składnika `ai`.

### 10.1 Stan wyjściowy klientów

`docs/adr/0009-mobile-and-desktop-clients.md`, rozdział „Stan wyjściowy klientów (fakty z repozytoriów, 2026-10-04)” (Android Capacitor Nexus AI, Electron Nexus Desktop, rozszerzenie MV3, Nexus Mail Tauri i Expo, Nexus One).

### 10.2 Porównanie stosów

`docs/adr/0009-mobile-and-desktop-clients.md`, rozdział „Ocena stosów i decyzja”.

### 10.3 Decyzja: jeden stos klientów

Jeden kod interfejsu web (React + `@nexus/design-*`) i jedna umowa mostu `@nexus/native` (`nexus-home/packages/native-bridge`, `r09.01`) w trzech nośnikach: przeglądarka, `nexus-mobile` (Capacitor 8, Android i iOS), `nexus-desktop` (Tauri 2, Windows, Linux, macOS) — `docs/adr/0009-mobile-and-desktop-clients.md`, rozdziały „Ocena stosów i decyzja”, „Architektura: powłoka natywna Nexus Home z modułami aplikacji” i „Interfejsy”.

### 10.4 Powłoka natywna Nexus Home z modułami aplikacji

Moduł każdej aplikacji deklaruje potrzeby natywne w sekcji `native` pliku `app.manifest.json` (`docs/adr/0009-mobile-and-desktop-clients.md`, rozdział „Sekcja `native` w `app.manifest.json` (każde repozytorium z interfejsem)”). Powłoka pobiera listę `GET /api/home/v1/native/modules` i paczki `GET /api/home/v1/native/modules/{app_id}/{version}/bundle`; lista jest podpisana w budowie głównej (`native-modules.jws`, rozdział „Lista modułów i paczki modułów (`nexus-home`)” w `docs/adr/0009-mobile-and-desktop-clients.md`). Moduł `ai` jest pobierany wyłącznie przy `nexus_plan=premium` i `nexus_active=true`; odpowiedź `402 wymagany-premium` usuwa moduł z pamięci powłoki.

#### 10.4.1 Repozytoria klientów a zasada „każdy element to osobne repozytorium”

`docs/adr/0009-mobile-and-desktop-clients.md`, rozdział „Repozytoria”: `nexus-mobile` i `nexus-desktop` (właściciel: składnik `home`), most w `nexus-home`, rozszerzenie w `nexus-ai/clients/extension`, serwer aktualizacji w `nexus-one`; wariant repozytoriów — decyzja właściciela „Repozytoria klientów natywnych” planu głównego.

#### 10.4.2 Wejście artefaktów klientów do budowy głównej i przedsionka ekosystemu

Binaria są budowane i podpisywane w potoku wydań na serwerze (`nexus-wydania artefakt zbuduj` po scaleniu do `main` repozytorium wewnętrznego aplikacji klienta, `docs/architecture/platform.md`, rozdział „Klienci natywni i rozszerzenie — miejsce w potoku”, rodzaj `client`); budowa główna przypina je w `components.lock.json` i sprawdza zgodność `native-manifest.json` z sekcjami `native` (krok „Wpisy mobile, desktop w components.lock.json”). Kanały: `dev` = przedsionek repozytorium, `beta` = produkcja wewnętrzna, `stable` = produkcja publiczna.

### 10.5 Macierz: aplikacja × platforma

`docs/adr/0009-mobile-and-desktop-clients.md`, rozdział „Macierz aplikacja × platforma”.

### 10.6 Brak AI w kliencie dla planu Free

`docs/adr/0009-mobile-and-desktop-clients.md`, rozdział „Free bez AI w klientach”: komponenty AI w powłokach (głos w tle, asystent systemowy, języczek, panel, agent komputera `pc_*`) są wtyczkami `nexus-mobile` i poleceniami `nexus-desktop` wyłączonymi do czasu uprawnienia Premium; dla konta Free moduł `ai` nie jest pobierany; scenariusz E2E `free-bez-ai` na web, Androidzie i desktopie.

### 10.7 Sklepy, podpisywanie i aktualizacje

`docs/adr/0009-mobile-and-desktop-clients.md`, rozdziały „Aktualizacje przez serwer aktualizacji Nexus One” i „Sklepy i podpisywanie”: serwer aktualizacji zostaje w `nexus-one` (trasy `/api/one/v1/updates/…`, krok „Trasy /api/one/v1/updates/desktop/… i /android/…”); sekrety podpisu w `<katalog konfiguracji serwera>/nexus-home/runners/release-secrets/` (0700 `nexus-wydania`, `docs/architecture/platform.md`); metryka awarii `nexus_home_native_crash_reports_total`; płatność Premium w aplikacjach sklepowych — decyzja „Płatność Premium w aplikacjach sklepowych” planu głównego.

Elementy składnika `ai`:

| Element | Ustalenie | Krok |
|---|---|---|
| Rozszerzenie przeglądarki | MV3 w `nexus-ai/clients/extension`, klient `nexus-ai-extension` (`chrome.identity.launchWebAuthFlow`), trasy `/api/ai/v1/extension/*`, bez klucza `nxd_`; ZIP w artefakcie `ai` | `r09.07` |
| Wygaszenie dawnych klientów | usunięcie `android/` i `desktop/` z repozytorium po przejściu użytkowników na powłoki; ostatnia wersja Electron z komunikatem; APK Nexus AI aktualizowany do powłoki tym samym kluczem | `r09.12` |
| Nakład | 6 osd (krok „nexus-ai/clients/extension” oraz 1 osd z kroku „Wygaszenie”), liczony w temacie rozwiązania „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” planu głównego | — |

## 11. Bezpieczeństwo i dane osobowe — wymagania `docs/adr/0013-security-and-gdpr.md` dla składnika

Wymagania z opracowania „Bezpieczeństwo i RODO ekosystemu Nexus” (`docs/adr/0013-security-and-gdpr.md`), odfiltrowane do wierszy dotyczących składnika. Zasady wspólne dla wszystkich usług (izolacja kont, `audit_log`, retencja, procedura usunięcia konta i eksportu) — `docs/architecture/overview.md`, załącznik „Kontrakty wspólne — treść pełna”, i `docs/adr/0013-security-and-gdpr.md`.

### 11.1 Model zagrożeń STRIDE (`docs/adr/0013-security-and-gdpr.md`, rozdział „Model zagrożeń STRIDE”)

| Nr | Granica | S/T/R/I/D/E | Zagrożenie | Przeciwdziałanie | Składnik odpowiedzialny | Sprawdzenie | Audyt |
|---|---|---|---|---|---|---|---|
| 26 | Granica 6 | I | treść dokumentów klientów widoczna w wierszu poleceń procesów (`/proc` bez `hidepid`) | treść przez stdin lub plik; `/proc` hosta z `hidepid=invisible`; `ProtectProc=invisible` w jednostkach | `ai` (tłumacz), `platforma` | test: tłumaczenie segmentu 140 000 B przechodzi; `/proc/<pid>/cmdline` workera niewidoczny dla innego konta | §4.19 |
| 28 | Granica 7 | S | SSRF z narzędzi sieciowych poza proxy | jedna implementacja kontroli adresu (biblioteka w `nexus-platform`), używana przez proxy, `research`, `search`, `mail`, `builder` (pobieranie zasobów) | `platforma`, `ai`, `search` | test: adres własny serwera, 10.0.0.0/8, 127.0.0.0/8, `[::1]`, adres po przekierowaniu — odmowa | §4.12 |
| 32 | Granica 9 | S | kradzież tokenu urządzenia z klienta natywnego | tokeny w magazynie systemu (Keystore, Keychain, DPAPI/libsecret), PKCE dla klientów publicznych (RFC 8252), refresh z rotacją | `ai` (rozwiązanie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”), `one` | test instrumentalny klienta: token nie występuje w `SharedPreferences`/plikach aplikacji | — |
| 33 | Granica 9 | E | klient natywny z uprawnieniami szerokimi (SMS, ekran, dostępność) przekazuje dane osób trzecich | funkcje tylko w Premium, osobna zgoda w aplikacji przy pierwszym użyciu z informacją, dokąd trafiają dane | `ai` (rozwiązanie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”) | test UI: przed pierwszym przekazaniem ekranu/SMS dialog informacyjny z zapisem potwierdzenia | — (CZ-16, CZ-17) |
| 34 | Granica 9 | T | podmieniona aktualizacja klienta | podpis pakietów (APK/AAB, MSIX/Authenticode, deb/rpm GPG), serwer aktualizacji Nexus One z sumami i podpisem manifestu | `one`, `ai` (rozwiązanie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”), `platforma` | test: manifest z błędnym podpisem — klient odrzuca | — |

### 11.2 Katalog działań rejestrowanych (minimum) (`docs/adr/0013-security-and-gdpr.md`, rozdział „Katalog działań rejestrowanych (minimum)”)

| Składnik | `action` |
|---|---|
| `studio`, `video`, `ai` | `asset.deleted_permanently`, `project.deleted` |

### 11.3 Retencja danych na składnik (`docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych”)

| Składnik | Dane | Okres | Mechanizm / podstawa |
|---|---|---|---|
| `ai` | nagranie głosu | usuwane zaraz po rozpoznaniu | CZ-11 |
| `ai` | zadania (`ai.jobs`) | 90 dni po zakończeniu | rozdział „Kontrakt prywatności” |

### 11.4 Utrata Premium — jedna oś czasu dla wszystkich usług Premium (`docs/adr/0013-security-and-gdpr.md`, rozdział „Utrata Premium — jedna oś czasu”)

| Dzień | Stan | Powiadomienie (rozwiązanie „Powiadomienia w ekosystemie Nexus”) | Dotyczy |
|---|---|---|---|
| 0 | dane tylko do odczytu, eksport i usuwanie dostępne; przetwarzanie zatrzymane (indeksowanie, automatyzacje `paused`/`plan_inactive`, przebiegi odrzucane 402); publikacje Builder wycofane po karencji z rozwiązania „Cennik i lejek”, instancje `suspended` | e-mail i centrum powiadomień: termin usunięcia, odnośnik do eksportu | `memory`, `agents`, `agent-nexus`, `builder`, `workspace`, `studio`, `video`, `audio`, `ai` |

### 11.5 Kontrakt prywatności — trasy i zdarzenia na składnik (`docs/adr/0013-security-and-gdpr.md`, rozdział „Co usuwa każdy odbiorca”)

| Trasa / zdarzenie | Wołający | Odpowiedź |
|---|---|---|
| `POST /api/<id>/v1/internal/accounts/{sub}/stop-runs` | `nexus-identity` (krok 2 procedury z `docs/architecture/overview.md`, rozdział „Cykl życia konta”) | tylko `agent-nexus` i `agents` |
| zdarzenie `identity.account.deleted` — `POST /api/identity/v1/internal/deletions/{sub}/receipts/<id>` | każdy składnik jako konsument (krok 4) | potwierdzenie `{"deletion_id","result":"deleted"}` |

| Składnik | Odbiorca usunięcia | usuwa (konsument `identity.account.deleted`) | `stop-runs` | Część eksportu (zawartość, formaty) | Trasa użytkownika w opracowaniu (zostaje) | Potwierdzenie informacyjne |
|---|---|---|---|---|---|---|
| `ai` | faza 1 | schemat `ai`: załączniki, zadania, raporty badań, miniatury, części eksportów w trakcie (rozdział „Kontrakt prywatności”) | — | `ai/attachments/manifest.json` i pliki załączników, `ai/research/<report_id>.json`, `ai/jobs.json` (JSON) | `GET /api/ai/v1/conversations/{id}/export` (eksport pojedynczej rozmowy) | — |

### 11.6 Obowiązek informacyjny o dostawcy modelu w Premium (`docs/adr/0013-security-and-gdpr.md`, rozdział „Obowiązek informacyjny o dostawcy modelu (Premium)”)

| Nr | Wymaganie | Miejsce | Składnik |
|---|---|---|---|
| 5 | Klienci natywni: ekran przed pierwszym przekazaniem ekranu, SMS, nagrania (CZ-16, CZ-17) z informacją, dokąd trafia treść | Android, desktop | `ai` (rozwiązanie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”) |

### 11.7 Rejestr czynności — nowy układ (`docs/adr/0013-security-and-gdpr.md`, rozdział „Rejestr czynności”)

| Czynność (dziś) | Nowa czynność | Składnik | Zmiana |
|---|---|---|---|
| CZ-5 praca agenta | Praca Agenta Nexus (Premium) | `agent-nexus`, `ai`, `agents` | tylko Premium |
| CZ-11 głos (Google) | Rozmowa głosowa (Premium) | `ai`, `audio` | — |
| CZ-16, CZ-17 SMS i ekran | bez zmian (Premium) | `ai` (klient Android) | — |

### 11.8 Naprawy z audytu 06 przypisane do składników (`docs/adr/0013-security-and-gdpr.md`, rozdział „Naprawy z audytu 06”)

| Audyt | Błąd (skrót) | Waga po weryf. | Składnik docelowy | Kryterium ukończenia w składniku (maszynowe) |
|---|---|---|---|---|
| `06/§4.12` | SSRF w `research/web.py` | NISKI | `platforma` (biblioteka kontroli adresu), `ai`, `search` | test podatności SSRF dla biblioteki; `research` i `search` korzystają z niej (test importu) |
| `06/§4.19` | tłumacz przez argumenty procesu | ŚREDNI | `ai`, `platforma` (`hidepid`) | test 140 000 B przez stdin; `/proc` z `hidepid=invisible` (kontrola `doctor`) |
| `06/§5.3` | szybka akcja rozszerzenia bez limitu | ŚREDNI | `ai`, `platnosci` | test: saldo 3, dwie akcje — druga 402; 3 równoległe — 429 |
| `06/§6.1` | zależności npm z podatnościami | NISKI | `ai` (klienci), `platforma` (szablon osv) | osv-scanner wszystkich blokad: 0 High/Critical; wyjątek `http-cache-semantics` z terminem |

## 12. Obserwowalność — standard `docs/adr/0012-observability.md` dla składnika

Wymagania z opracowania „Obserwowalność ekosystemu Nexus” (`docs/adr/0012-observability.md`), odfiltrowane do wierszy dotyczących składnika; porty metryk według rozdziału „Porty i procesy składnika”, punkty gotowości `/health/live` i `/health/ready` na porcie HTTP, `/metrics` na porcie wewnętrznym (rozstrzygnięcie wiążące „Kontrola stanu i metryki”).

### 12.1 Rejestr składników, procesów, typów i portów metryk (`docs/adr/0012-observability.md`, rozdział „Rejestr składników, procesów, typów i portów metryk”)

| `n` | Id | Repozytorium | Prefiks metryk | Procesy (jednostka) — typ — port metryk produkcji | Pulpit |
|---|---|---|---|---|---|
| 18 | `ai` | `nexus-ai` | `nexus_ai_` | `danaco-nexus-ai` — API — 9381 | Nexus AI |

### 12.2 Metryki procesów usług Premium (zgodność z opracowaniami `docs/architecture/ai.md`–`docs/architecture/video.md`) (`docs/adr/0012-observability.md`, rozdział „Metryki procesów usług Premium (zgodność z architekturami usług Premium)”)

| Składnik | Proces — port | Metryki własne z opracowania (zachowane) | Dopisane przez standard rozwiązania „Obserwowalność ekosystemu Nexus” | Zmiana w opracowaniu |
|---|---|---|---|---|
| `ai` | API — 9381 | `nexus_ai_*` (11 metryk, rozdział „Obserwowalność” i kryterium kroku „Obserwowalność”): `build_info`, `dependency_up{dependency}`, `messages_total{mode,client,voice}`, `jobs_total{kind,status}`, `job_duration_seconds{kind}`, `privacy_operations_total{kind,status}`, `retention_deleted_total{table}`, `upstream_errors_total{service}`, `account_purges_total{result}` + dwie metryki HTTP; `desktop_connections` wycofana razem z przekaźnikiem `pc_*` (decyzja „Narzędzia `pc_*` i przekaźnik komputera w rdzeniu `agent-nexus`”) | zestaw API | — (rozdział „Obserwowalność” ma etykiety `method`, `route`, `status_class`) |

### 12.3 SLO (`docs/adr/0012-observability.md`, rozdział „SLO”)

| Usługa | Wskaźnik (SLI) | Cel | Budżet błędów (30 dni) | Źródło metryki |
|---|---|---|---|---|
| API usług Premium (`ai`, `memory`, `workspace`, `builder`, `studio`, `video`, `audio`, `agents`, API `nexus-agent`) | odsetek odpowiedzi nie-5xx | 99,5% | 3 h 36 min | `nexus_<x>_http_requests_total` |

## 13. Rejestr decyzji

| Nr | Decyzja | Uzasadnienie | Odwracalna |
|---|---|---|---|
| D-ai-1 | Klient czatu łączy się ze strumieniem SSE `nexus-agent` przez proxy BFF `nexus-ai` (`/api/ai/v1/agent/*`: przekazanie bez zmiany treści, SSE bez buforowania), tak samo dopisek do znanego przebiegu, anulowanie i odpowiedź na prośbę agenta; nowa wiadomość idzie przez `nexus-ai`, który składa wejście; klienci natywni łączą się z `nexus-agent` bezpośrednio | zasada BFF (`docs/architecture/overview.md`, rozdziały „Ustalenia” i „Granice zaufania i zasady”: tokeny wyłącznie po stronie serwera); proxy nie przetwarza zdarzeń, więc nie powiela logiki agenta | tak |
| D-ai-2 | Rozmowy i ich historia należą do `nexus-agent` (`/api/agent/v1/conversations`); Nexus AI nie ma tabeli rozmów | `docs/architecture/agent-nexus.md`, rozdział „Trasy REST”; jedna historia dla wszystkich aplikacji (zlecenie: „jedna historia”) | tak |
| D-ai-3 | Narzędzia i tryby Nexus AI w pakiecie `nexus_ai_agent_tools` w repozytorium `nexus-ai`, ładowane przez agenta z punktów wejścia `nexus_agent.tools` i `nexus_agent.modes`; 11 narzędzi przypisanych do `ai` w `docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe” (`inspect_files`, `view_pages`, `extract_text`, `enhance_document_scan`, `ocr_documents`, `convert_documents`, `write_document`, `check_grammar`, `scholar_search`, `scholar_paper`, `translate_document`) + 3 nowe (`describe_image`, `translate_text`, `quick_action`); tryby `research`, `documents`, `translate` | `docs/architecture/agent-nexus.md`, decyzje „Właściciel kodu i jedno miejsce wykonania narzędzi” i „Punkty wejścia pakietów” (jedna konwencja nazw grup: przestrzeń nazw pakietu czytającego), rozdział „Tryby przebiegu — zamknięty rejestr z trybami dostarczanymi przez usługi”; kod dziedziny przy usłudze, wykonanie w piaskownicy agenta | tak |
| D-ai-4 | Tłumaczenie dokumentu nie wywołuje `claude -p` samodzielnie (`tworczy/tlumaczenie.py`), lecz przez funkcję silnika agenta (wymaganie wywołania modelu bez zapisu rozmowy) | modele językowe wyłącznie przez Agenta Nexus (`docs/architecture/overview.md`, rozdział „Warstwa Premium z Agentem Nexus”) | nie (po wdrożeniu) |
| D-ai-5 | `zaznaczenia.py` i `tools/zaznaczanie.py` przechodzą do `nexus-agent`; stan prośby w `agent.interactions`, odpowiedź przez `POST /api/agent/v1/runs/{id}/interactions/{id}`; `nexus-ai` zachowuje tylko karty interfejsu (`KartaZaznaczenia`, `ZaznaczanieObrazu`); tabela `ai.selection_requests` nie powstaje | `docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe” (narzędzie `ask_user_selection`, rdzeń), rozdział „Model danych — schemat `agent` (PostgreSQL)”; `docs/architecture/memory.md` D-10; jedno rozwiązanie zamiast dwóch | tak |
| D-ai-6 | Rejestr zadań w pamięci procesu API (`tworczy/zadania.py`) wygaszony na rzecz zadań `kind=tool`/`kind=program` w `nexus-agent` i tabeli `ai.jobs` ze stanami jak `agent.tasks` | dziś stan zadania ginie przy restarcie; `docs/architecture/agent-nexus.md`, decyzja „Narzędzia ukryte wołane wyłącznie przez zadania `kind=tool`” | nie |
| D-ai-7 | `sse.ts` jako pakiet `@nexus/sse-client` w `nexus-agent/packages/agent-client/sse-client` (`docs/architecture/agent-nexus.md`, rozdział „Pakiety klienckie `clients/js`”, decyzja „Pakiety klienckie w `clients/js` repozytorium `nexus-agent`”), wydawany w kroku „Pakiety klienckie i biblioteka piaskownicy”; odbiorcy: `ai`, `@nexus/agent-embed`, `@nexus/agent-conversation`, `docs/architecture/workspace.md`, `docs/architecture/agents.md`, `docs/architecture/builder.md`, `docs/architecture/studio.md`, `docs/architecture/video.md`, panel Nexus One | jedna implementacja wznowienia `Last-Event-ID` i `auth.expired` dla wszystkich strumieni ekosystemu (wymaganie klienta strumieni SSE spełnione) | tak |
| D-ai-8 | Rozszerzenie przeglądarki w repozytorium `nexus-ai` (`clients/extension`), wyłącznie w Premium, część artefaktu `ai` | każda funkcja rozszerzenia (panel, streszczenie, przybornik, tłumaczenie) to AI; Free bez AI; rozszerzenie jest klientem jednej usługi, nie elementem struktury | tak |
| D-ai-9a | Incognito ustawiane przy tworzeniu rozmowy (`POST /api/agent/v1/conversations`), nie w przebiegu | `docs/architecture/agent-nexus.md`: `agent.conversations.incognito`, `POST /runs` bez tej flagi | tak |
| D-ai-9b | Tryby przebiegu Nexus AI: `chat`, `research`, `documents` (rozmowa z dokumentami) i `translate`; instrukcje `research`, `documents`, `translate` w pakiecie `nexus_ai_agent_tools`; głos = pole `input.voice`; tłumaczenie dokumentu i szybkie akcje = zadania `kind=tool` | `docs/architecture/agent-nexus.md`, rozdział „Tryby przebiegu — zamknięty rejestr z trybami dostarczanymi przez usługi”, decyzja „Rejestr trybów `ModeSpec`” | tak |
| D-ai-9c | Wymagania wobec `docs/architecture/agent-nexus.md`: wywołanie modelu bez zapisu rozmowy, jedna postać `context_refs`, narzędzie `describe_image`, klient strumieni SSE, pakiet `@nexus/agent-embed` i przekaźnik `web_fetch_page` przyjęte; eksport rozmów w części agenta odrzucony (rozmowy w części `agent/` eksportu konta); ustawienia rozmowy głosowej w aplikacji `ai` przyjęte przez `docs/architecture/home.md`, `docs/architecture/memory.md`, `docs/architecture/audio.md`; wybór repozytorium wykonawcy w powłoce desktop — decyzja właściciela | stan po uzgodnieniu z `docs/architecture/agent-nexus.md` (plan wykonawczy `agent-nexus` (poza repozytorium), rozdział „Wkład do planu głównego i zależności między składnikami”) | tak |
| D-ai-10 | Opis obrazu (Florence-2, moondream) należy do `ai`: narzędzie i zadanie `describe_image` uruchamiające programy `florence2` i `moondream` jako `kind=program`; miniatury i metryki przez `nexus-imaging` w procesie `nexus-ai`; `nexus-ai` nie woła `/api/studio/v1/ops` | `docs/architecture/studio.md`, rozdział „Granica Studio / Photos / AI” (tabela granicy, wiersze „Opis obrazu” i „Miniatury”); trasy `/analysis` i `/thumbnails` z wersji 1 nie istnieją | tak |
| D-ai-11 | Głos: klient woła `nexus-audio` przez proxy BFF `nexus-ai` (`/api/ai/v1/voice/*`) z `X-Run-Id`; jedyne źródło zużycia głosu to `nexus-audio` (`service=audio`); `nexus-ai` nie zapisuje nagrań, nie ma sesji głosowych ani zdarzenia zużycia | zasada BFF; brak podwójnego rozliczania; proxy strumieniuje bez buforowania na pętli zwrotnej serwera | tak |
| D-ai-12 | Ustawienia rozmowy głosowej (`voice`, `speech_speed`, `recognition_language`, `default_mode`) są ustawieniem aplikacji `ai` w Nexus Home (`app_settings[ai]`, schemat `contracts/app-settings/ai.json`); moduł `@nexus/ai` czyta je przez BFF (`GET /api/ai/v1/settings` — trasa wewnętrzna Home), edycja w ustawieniach Nexus Home (formularz ze schematu); `nexus-audio` dostaje `voice` w każdym `/speech`, a jego BFF czyta wartość początkową trasą wewnętrzną Home; `nexus-ai` nie ma tabeli ani pamięci podręcznej; migracja `glos` w kroku „Przekazanie danych do migracji” | jedna wersja z `docs/architecture/home.md` (ustawienia aplikacji renderowane w Nexus Home), `docs/architecture/memory.md` decyzja 23 i `docs/architecture/audio.md`, decyzja „głos wybrany w ustawieniach aplikacji `ai`”; ustawienie nie wygasa razem z pamięcią po utracie Premium | tak |
| D-ai-13 | `@nexus/ai-chat-panel` nie powstaje; komponenty rozmowy (`Turns`, `Composer`, karty zaznaczania, `WidokRozmowy`, `useChat`, `useRozmowa`, `turnDisplay`) przechodzą do `@nexus/agent-conversation` (`docs/architecture/agent-nexus.md`, rozdział „Pakiety klienckie `clients/js`”, decyzja „Pakiety klienckie w `clients/js` repozytorium `nexus-agent`”), z którego korzysta moduł `@nexus/ai` i `NexusAgentPanel` z `@nexus/agent-embed`; `_tworczy/ChatPanel`, `useConversation`, `nowaRozmowa` jako kod wyjściowy `@nexus/agent-embed` (wymaganie pakietu `@nexus/agent-embed`) | jeden komponent rozmowy z agentem w całym ekosystemie zamiast dwóch pakietów o tej samej roli | tak |
| D-ai-14 | (zmienione 2026-10-04 według rozstrzygnięć wiążących „Usunięcie konta” i „Eksport danych”) `nexus-ai` jest odbiorcą fazy 1 procedury usunięcia konta `nexus-identity`: konsument `identity.account.deleted` (grupa `ai.events`), potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/ai`; uczestnik eksportu: po `identity.account.export_requested` część `ai/` (manifest i pliki załączników, badania, zadania) zapisywana `PUT /api/identity/v1/internal/exports/{id}/parts/ai`; rozmowy w części `agent/` (krok „Kontrakt prywatności”); brak samodzielnego eksportu konta | jedna procedura usunięcia i eksportu dla wszystkich składników (`docs/architecture/overview.md`, rozdział „Cykl życia konta” i załącznik „Usunięcie konta i eksport danych”) | nie (po wdrożeniu procedury) |
| D-ai-15 | Narzędzia `pc_*` i przekaźnik komputera (WebSocket, Valkey `nexus:pc:*`) przechodzą do rdzenia `agent-nexus`; `nexus-ai` nie ma kodu, tras ani stanu przekaźnika; wykonawca w powłoce desktop (krok `r09.06`, repozytorium według decyzji o wykonawcy w powłoce desktop) | rozstrzygnięcie `docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe” i decyzja „Przypisania sporne narzędzi `srodowisko`, `pc_*` i `web_fetch_page`”: narzędzie bez logiki dziedziny Nexus AI, kanał do urządzenia, potwierdzenia i odrzucenie Free muszą być w miejscu wykonania przebiegu | tak |
| D-ai-16 | Nazwy zdarzeń według `docs/architecture/overview.md`, rozdział „Zdarzenia”: sygnałem usunięcia danych jest `identity.account.deleted`, sygnałem eksportu `identity.account.export_requested`, zmiany planu `billing.entitlements.changed`; koperta według rozstrzygnięcia wiążącego „Koperta zdarzeń”, publikacja przez `ai.event_outbox` | jedna nazwa zdarzenia i jedna koperta w ekosystemie; `docs/architecture/agent-nexus.md`, decyzja „Zdarzenia odbierane w nazwach słownika fundamentu” | tak |
| D-ai-17 | Wycinanie zostaje w `ai` (zadanie `kind=program` `sam3`), mimo wzmianki `docs/architecture/memory.md` („wynik wycinania → `studio`”) | `docs/architecture/overview.md` przypisuje `wycinanie` do `ai`; `docs/architecture/studio.md` nie przejmuje wycinania; wynik zapisuje się w `Nexus/AI/Wyniki/`, skąd Studio może go zaimportować (`POST /assets` z `cloud_path`) | tak |
| D-ai-18 | `context_refs` wyłącznie w postaci z `docs/architecture/agent-nexus.md`, decyzja „Postać `context_refs`”: obiekt `{app, type, id, version?, account_id?, label?, content?}`, bez pola `ref` i bez prefiksu `nexus:`; `nexus-ai` zawsze wysyła obiekt, nie skrót `<app>:<type>:<id>`; jeden element na obiekt; strona — `ai:page` (wymaganie jednej postaci `context_refs` przyjęte) | jedna postać przechodząca bez przekształceń do `/context` Memory (`docs/architecture/agent-nexus.md`, rozdział „Jedna postać `context_refs`”, `docs/architecture/memory.md`, rozdział „Przepływ kontekstu aplikacja → agent”); obiekt niesie `label` i `content`, których skrót nie ma | tak |
| D-ai-19 | Kontrola E2E czatu, głosu, wycinania, badań i opisu obrazu na przedsionku działa na atrapie odpowiedzi Agent SDK `nexus_agent_fake_sdk` (krok „Atrapa Agent SDK jako koło nexus_agent_fake_sdk”; scenariusze `text`, `sleep`, `dopisek`, `interaction`, `tool:<nazwa>`) wybieranej nagłówkiem `X-Nexus-Test-Scenario`; testy sprawdzają zdarzenia i stan, nie treść modelu | `docs/architecture/agent-nexus.md`, decyzja „Model testowy E2E: atrapa Agent SDK” i rozdział „Model testowy E2E (przedsionek)” rozstrzygają NIEZNANE z wersji 2; deterministyczny wynik bez wywołań modelu i bez kosztu klucza API | tak |
| D-ai-20 | `web_search` jest narzędziem konektora `search`, a `web_fetch_page` narzędziem rdzenia `nexus-agent` (proxy sieci z kontrolą adresu); `nexus-ai` nie ma kodu pobierania stron (`research/web.py` wychodzi w całości); podgląd źródła w trybie badawczym woła `web_fetch_page` zadaniem `kind=tool` (wymaganie przekaźnika `web_fetch_page`) | `docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe” i decyzja „Przypisania sporne narzędzi `srodowisko`, `pc_*` i `web_fetch_page`”, `docs/architecture/search.md`, decyzja „Pobieranie stron (`web_fetch_page`) w rdzeniu `nexus-agent`, nie w Search”; ochrona SSRF w jednym miejscu poza `ai` | tak |
| D-r09-1 | Jeden stos klientów: jeden kod web + umowa `@nexus/native`; nośniki Capacitor 8 (Android, iOS) i Tauri 2 (desktop); PWA dla web | wyniki ważone po 136 (najwyższe w klasach mobile i desktop), jeden interfejs dla 19 aplikacji i usług, wykorzystanie działających modułów Kotlin i szkieletu Tauri | tak, kosztownie |
| D-r09-2 | Wygaszenie Electron (Nexus Desktop) i Expo (Nexus Mail mobile); Tauri Nexus Mail wchłonięty przez powłokę `nexus-desktop` | dwa stosy desktop i dwa mobile podwajają podpisywanie, aktualizacje i testy | nie (po migracji użytkowników) |
| D-r09-3 | Jedna aplikacja w sklepach: **Nexus** (`pl.danaco.nexus`); Nexus One osobno | zlecenie: aplikacje nie są osobnymi produktami; zachowanie ścieżki aktualizacji dzisiejszego APK | tak |
| D-r09-4 | Serwer aktualizacji Nexus One staje się wspólnym serwerem aktualizacji klientów, własność `platforma` | jeden katalog wydań, kanałów i rolloutu dla przeglądarki, desktopu i APK | tak |
| D-r09-5 | Powłoki natywne zawierają wbudowane moduły Free; moduły Premium pobierane po uprawnieniu z weryfikacją SHA-256 i podpisu listy | start bez sieci, zgodność z zasadami App Store, brak kodu AI w paczce Free | tak |
| D-r09-6 | Klucze urządzeń `nxd_…` (Android, desktop, rozszerzenie, przekaźnik komputera) zastąpione tokenami OIDC z PKCE (klienci publiczni) | jedna tożsamość (rozwiązanie „Jednolite logowanie i tożsamość”); dziś rozszerzenie wymaga ręcznego wklejenia klucza; `docs/architecture/home.md`, sprawa „Formularz wydawania kluczy urządzeń `nxd_`”, wariant (c) | nie (po migracji) |
| D-r09-7 | Szkice SMS (`READ_SMS`) tylko w wariancie APK spoza Google Play | polityka Play dopuszcza `READ_SMS` dla domyślnych aplikacji SMS | tak |
| D-r09-8 | Płatność Premium w aplikacjach sklepowych: NIEZNANE — do decyzji w rozwiązaniach „Rozliczenia i płatności” i „Cennik i lejek”; rekomendacja: zakup wyłącznie w witrynie, aplikacje odblokowują Premium po zalogowaniu | prowizja sklepów i zgodność z modelem „konto jako fundament”; ryzyko przeglądu opisane w 10.7.4 | tak |
| D-r09-9 | Powłoki w osobnych repozytoriach `nexus-mobile` i `nexus-desktop` (właściciel: składnik `home`), most `@nexus/native` w `nexus-home/packages/native-bridge`, rozszerzenie w `nexus-ai/clients/extension`; potoki repozytoriów klientów wydają artefakt źródłowy z `native-manifest.json`, a binaria sklepowe powstają w etapie „klienci natywne” budowy głównej i przechodzą przedsionek ekosystemu — produkcja publiczna bez ponownej budowy | zasada zlecenia „każdy element to osobne repozytorium”; różne łańcuchy narzędzi i sekrety; binaria muszą zawierać powłokę web z budowy głównej; wariant repozytoriów jest decyzją właściciela (`docs/architecture/overview.md`, rozdział „Sprawy do decyzji właściciela”, sprawa „Repozytoria klientów natywnych”), od niej zależy miejsce wykonawcy `pc_*` (rozdział „Repozytoria klientów a zasada „każdy element to osobne repozytorium””) | tak |
| D-r09-10 | Sekrety podpisu sklepów dostępne wyłącznie budowie głównej; przedsionki repozytoriów klientów podpisują kluczem testowym | jedno miejsce przechowywania i użycia kluczy wydania; mniejsza powierzchnia wycieku | tak |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
