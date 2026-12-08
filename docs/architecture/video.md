<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/video.md -->
<!-- Responsibility:   Documents video.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Architektura — Nexus Video (`video`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `docs/architecture/video.md` (para: plan wykonawczy `video` (poza repozytorium)) |
| Składnik | `video` — Nexus Video, usługa Nexus Premium |
| Repozytorium | `nexus-ai/kod`, moduł `packages/video` (repozytorium wewnętrzne aplikacji `nexus-ai`; w `repozytorium danaco-nexus-2.0` jako `nexus-ai/` przez git subtree) |
| Pozycja w tabeli składników | `n = 23` (`docs/architecture/overview.md`, rozdział „Identyfikatory składników”); wartości — rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” |
| Warstwa | usługi Nexus Premium (warstwa 3): Agent Nexus, AI, Memory, Workspace, Builder, Studio, Video, Audio, Agents |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, protokół usunięcia konta i eksportu, prefiksy tras, katalog błędów RFC 9457, odbiorców i zakresy tokenów (w tym wymianę tokenu RFC 8693 dla usług warstwy 3 — krok „Wymiana tokenu RFC 8693” w plan wykonawczy `identity` (poza repozytorium)), kontrolę stanu i metryki, konwencję środowisk, wersje narzędzi (Python 3.12), kontrakt kredytów (`docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Kontrakt kredytów dla usług Premium”) i punkty rozszerzeń Premium (załącznik „Punkty rozszerzeń Premium” w `docs/architecture/overview.md`; rejestracja działań w `extensions.json` usługi). Transport zdarzeń opisuje `docs/adr/0004-shared-data-and-sync.md`, obserwowalność — `docs/adr/0012-observability.md`, bezpieczeństwo i RODO — `docs/adr/0013-security-and-gdpr.md`. Kontraktów nie powtarza się tutaj; tabela podaje wartości tego składnika.

| Element | Wartość |
|---|---|
| Identyfikator kodu, pozycja `n` | `video`, 23 |
| Repozytorium | `nexus-ai/kod`, moduł `packages/video` (gałąź `main`, scalanie lokalne po zielonej kontroli jakości; wydanie z całą aplikacją `nexus-ai`) |
| Konta systemowe | `nexus-video` (produkcja), `nexus-video-test` (przedsionek ekosystemu), `nexus-video-przedsionek` (przedsionek składnika) |
| Baza PostgreSQL | `nexus_video` (klaster produkcji 5436), role `nexus_video_app` (DML) i `nexus_video_migrator` (DDL, tylko jednostka `danaco-nexus-video-migracje`); przedsionek ekosystemu `nexus_video_test`, przedsionek składnika `nexus_video_przedsionek` (klaster 5434) |
| Valkey | użytkownik ACL `nexus_video`, klucze `video:*`, strumień `nexus:events:video`; przedsionek ekosystemu `nexus_video_test`, `test:video:*`; przedsionek składnika `nexus_video_przedsionek`, `przedsionek:video:*` |
| Qdrant | — |
| Host i trasy publiczne | `video.danaco-nexus.pl` — `/` (moduł interfejsu w powłoce Nexus Home), `/api/video/v1/*`; przedsionek ekosystemu `video.test.danaco-nexus.pl`, przedsionek składnika `video.przedsionek.danaco-nexus.pl` |
| Trasy wewnętrzne | `/api/video/v1/internal/*` i `/metrics` na porcie wewnętrznym `+1` (`127.0.0.1`), poza Caddy; `/health/live` i `/health/ready` na porcie HTTP (Caddy odpowiada na nie `404` z zewnątrz) |
| Sekrety | `<katalog sekretów>/` (pliki 0600), do procesu przez `LoadCredential` |
| Inne zasoby | rendery wykonuje `nexus-agent` jako zadania w tle (start od razu, bez kolejki); bez własnego procesu roboczego (korekta wiersza `docs/architecture/platform.md` część E 5.3) |

Architektura i plan są parą (plan wykonawczy `video` (poza repozytorium)). Kroki planu mają identyfikatory `video.01` …; kroki innych planów zapisuje się `<składnik>.<numer>`, kroki tematów przekrojowych (szyna i dane wspólne, obserwowalność, bezpieczeństwo i RODO) mają identyfikatory zapisane w tabelach kroków w `docs/adr/` (`docs/architecture/overview.md`, rozdział „Oznaczenia kroków planów”).

### 0.1 Porty i procesy składnika

| Jednostka | Rola | HTTP / wewn. (produkcja) | Metryki (produkcja) | HTTP / wewn. (przedsionek ekosystemu) | Metryki (przedsionek ekosystemu) | HTTP / wewn. (przedsionek składnika) | Metryki (przedsionek składnika) |
|---|---|---|---|---|---|---|---|
| `danaco-nexus-video` | API projektów, osi czasu, renderów i operacji; wysyłka `event_outbox` i `usage_outbox` | 9430 / 9431 | 9431 | 9437 / 9438 | 9438 | 9435 / 9436 | 9436 |

Jednostki przedsionka ekosystemu mają przyrostek `-test`, przedsionka składnika `-przedsionek`; każda jednostka ma `OnFailure=danaco-powiadom@%n.service` i limity z rejestru.

### 0.2 Ustalenia wspólne z innymi dokumentami

| Sprawa | Ustalenie |
|---|---|
| Baza danych | rozdz. „Model danych”, decyzje „Schemat `media` ma jedną definicję, lecz dwie instancje” i „Tabela `media.audit_log` w każdej z baz” |
| Limit kroków zadania | uzgodnienia „Rodzaje `media.*`/`audio.*` i wielokrokowy `JobSpec` nie istnieją w kontrakcie `docs/architecture/agent-nexus.md`” i „Liczba kroków `steps[]` zadania wielokrokowego”, decyzja „Limit kroków zadania wielokrokowego w kontrakcie `nexus-agent`: 1–20” |
| Koperta i zdarzenia | rozdz. „Zdarzenia” |
| Proces roboczy | rozdz. „Umiejscowienie” |
| Procesy i porty | rozdz. „Obserwowalność” |

## 1. Cel i miejsce w ekosystemie

Nexus Video to usługa Premium do tworzenia filmów i animacji: montaż ze zdjęć i klipów z Nexus Cloud (ruch kamery, napisy, przejścia, lektor, podkład), operacje na gotowym nagraniu wideo (wycięcie, konwersja, kompresja, kadr pionowy, wypalenie napisów), animacje z szablonów (HTML/Chrome, Manim, Lottie). Usługa jest **deterministyczna**: projekt to oś czasu w JSON, render to funkcja osi czasu i przypiętych wersji programów. Model językowy jest potrzebny tylko wtedy, gdy użytkownik prosi Agenta Nexus o ułożenie filmu z opisu — agent tworzy wtedy oś czasu przez API `video` (narzędzia agenta), a render idzie tą samą drogą co z interfejsu. Wyniki trafiają do Nexus Cloud, do `Nexus/Video/<projekt>/`.

Nexus Video jest wyłącznie w Premium (`nexus_plan=premium`, `nexus_active=true`); w Free zwraca 402. Nie dodaje niczego do aplikacji Free. Punkt rozszerzenia „Zrób film z tych zdjęć” w Nexus Photos i Nexus Cloud definiuje `docs/architecture/agent-nexus.md` (katalog punktów); `video` dostarcza tylko adres docelowy `/video/new?from=<cloud_file_ids>`.

### 1.1 Rola w ekosystemie

Nexus Video to usługa Premium do tworzenia filmów i animacji: montaż ze zdjęć i klipów z Nexus Cloud (ruch kamery, napisy, przejścia, lektor, podkład), operacje na gotowym nagraniu (wycięcie, konwersja, kompresja, kadr pionowy, wypalenie napisów) i animacje z szablonów (HTML/Chrome, Manim, Lottie). Usługa jest deterministyczna: projekt to oś czasu w JSON, render to funkcja osi czasu i przypiętych wersji programów; model językowy jest potrzebny tylko wtedy, gdy użytkownik prosi Agenta Nexus o ułożenie filmu z opisu (narzędzia `video_*`). Rendery wykonuje `nexus-agent` jako zadania w tle, które startują od razu. Repozytorium `nexus-video` wydaje też wspólną bibliotekę osi czasu i renderu `nexus-media-core` (Python `nexus_media`, npm `@nexus/media-timeline`), z której korzysta Nexus Audio.

### 1.2 Zakres funkcji: Free i Premium

| Funkcja | Free | Premium |
|---|---|---|
| Projekty, montaż, operacje na wideo, animacje z szablonów | brak (402); usługa niczego nie dodaje do aplikacji Free | pełne; wyniki w `Nexus/Video/<projekt>/` |
| Film z albumu lub zaznaczonych zdjęć | brak | działanie w punkcie `photos.photo.actions` (Photos) i `cloud.file.actions` (Cloud) rejestrowane przez `nexus-agent`; adres docelowy `/video/new?from=<cloud_file_ids>` |
| Lektor i napisy w filmie | brak | synteza i transkrypcja przez API `nexus-audio` |

### 1.3 Integracje z Nexus Home i innymi aplikacjami

| Składnik | Interfejs | Cel |
|---|---|---|
| `home` (Nexus Home) | moduł Video w powłoce, trasy powłoki BFF (`/api/video/v1/shell/*`, załącznik „Rejestr aplikacji” w `docs/architecture/overview.md`) | interfejs |
| `tozsamosc` (`nexus-identity`) | `identity.account.deleted` i `identity.account.export_requested` (część `video`: projekty i osie czasu JSON) | usunięcie konta i eksport |
| `agent-nexus` | zadania `kind=program` (`job_type` = `media.render`, `media.probe`, `media.preview`, `media.operation`; `JobSpec` z krokami), zdarzenia `agent.task.*`, anulowanie `POST /api/agent/v1/tasks/{task_id}/cancel`, pakiet `nexus_video_agent_tools`, `allowlist/video.yaml` | wykonanie renderów |
| `audio` | `POST /api/audio/v1/speech/jobs` (lektor `voice_line`), segmenty transkrypcji do napisów; biblioteka `nexus-media-core` przypinana przez `nexus-audio` | mowa w filmie, wspólny kod osi czasu |
| `studio` | katalog biblioteki (`dzial=media`, `ruch`: przejścia `xfade-danaco`, `gl-transitions`, muzyka z licencjami) | zasoby montażu |
| `cloud` | klipy źródłowe, wyniki w `Nexus/Video/` | pliki użytkownika |
| `workspace` | `GET /api/video/v1/internal/resources/{resource_type}/{resource_id}/access` (`project`, `render`), zdarzenia `video.project.deleted`, `video.render.deleted` | zasoby przestrzeni |
| `platnosci` | rezerwacja kredytów przez `nexus-agent` z `billing.service=video`, kosztorys z `GET /api/billing/v1/internal/credit-rates?service=video` | rozliczenie renderów |

### 1.4 Co przejmuje z obecnych projektów

| Źródło (Nexus AI) | Miejsce docelowe | Rodzaj |
|---|---|---|
| `frontend/src/modules/studio/Montaz.tsx`, akcje wideo z `index.tsx`, `_tworczy/logic.ts` (czas) | moduł Video (`web/`), `@nexus/media-timeline` | przenieść ze zmianą (oś czasu zamiast polecenia dla agenta) |
| semantyka usuniętego `video_compose` (`docs/moduly/tworczy.md`, `CHANGELOG.md`) | `nexus_media.ffmpeg` (graf montażu) | zbudować od nowa według opisu |
| `marka/promocja/kampania` (`zbuduj.sh`, `nagraj.mjs`, `dzwiek.py`) | `nexus_media.frames`, render referencyjny w testach (krok „Render referencyjny kampanii”) | przenieść (dziś poza gitem) |
| programy serwera dziedziny `wideo` | `allowlist/video.yaml` | konfiguracja |

### 1.5 Podział modułu Studio z Nexus AI między Studio, Video i Audio

Zgodnie z `docs/architecture/overview.md`, rozdział „Warstwy i składniki” („część graficzna → `studio`, montaż filmu i animacje → `video`, spot, intro, lektor, muzyka → `audio`”) i ze stanem faktycznym (ustalenie „Moduł `studio` w Nexus AI ma dwie części”).

| Element `modules/studio` | Co robi dziś | Składnik docelowy | Uwagi |
|---|---|---|---|
| zakładka „Montaż” (`Montaz.tsx`: ujęcia, ruch kamery, napis, czas, kadr, przejście, nastrój podkładu, lektor przy ujęciu) | polecenie dla agenta — `video_compose` (usunięte; ustalenie „Narzędzia `video_compose`, `audio_compose` i `media_process` zostały usunięte z rejestru 28.09.2026”) | `video` | przebudowa na edytor osi czasu i render przez API (bez pośrednictwa modelu) |
| akcja „Kompresja wideo” (`compress`) | `media_process: compress_video` (usunięte) | `video` | operacja `compress` w `/api/video/v1/operations` |
| akcje „Wytnij fragment”, „Konwertuj” dla pliku wideo | `media_process: trim/convert` | `video` | operacje `trim`, `convert` |
| akcje „Wytnij fragment”, „Konwertuj” dla pliku audio | jak wyżej | `audio` | rozdział po typie pliku (`isVideo`) |
| akcja „Wyodrębnij dźwięk” (`extract_audio`) | `media_process: extract_audio` | `audio` | wejście wideo, wynik audio |
| akcja „Wyrównaj głośność” (`normalize`, EBU R128) | `media_process: normalize_audio` | `audio` | operacja `normalize` |
| akcje „Transkrypcja”, „Napisy” (`transcribe`, `subtitles`) | `transcribe_audio` (ukryte przed agentem; ustalenie „Narzędzia `video_compose`, `audio_compose` i `media_process` zostały usunięte z rejestru 28.09.2026”) | `audio` | `/api/audio/v1/transcriptions/jobs`; napisy wypalane w filmie robi `video` z segmentów `audio` |
| akcja „Streszczenie” (`summary`, opcjonalna notatka DOCX) | transkrypcja + model | `audio` (transkrypcja) + przebieg Agenta Nexus (streszczenie) | streszczenie to praca modelu — wyłącznie przez `POST /api/agent/v1/runs` z `context_refs` = transkrypt |
| lektor przy ujęciu (`Ujecie.lektor`) | Piper w `video_compose` | `audio` (synteza) wołane przez `video` (oś czasu) | — |
| spot i intro dźwiękowe (dawne `audio_compose`, CHANGELOG) | brak w interfejsie Studia, tylko narzędzie (usunięte) | `audio` | kompozycja audio na tej samej osi czasu (`kind = audio`) |
| podkład z biblioteki (`NASTROJE`, `asset_library` dział „media”) | agent wybiera utwór | katalog: `studio` (`docs/architecture/studio.md`, decyzja „Biblioteka zasobów serwera: Studio prowadzi jeden katalog wszystkich działów”, `GET /api/studio/v1/internal/library/search?dzial=media`); widok muzyki z nastrojem i licencją: `audio`; użycie na osi czasu: `video` | `audio` i `video` nie mają własnego kodu katalogu (decyzja „Przyjęta decyzja `docs/architecture/studio.md`: katalog biblioteki serwera prowadzi `nexus-studio`”) |
| część graficzna | nie istnieje w `modules/studio` (ustalenie „Moduł `studio` w Nexus AI ma dwie części”) | `studio` (`docs/architecture/studio.md`) — nic nie przechodzi z tego modułu | grafika przechodzi z `modules/obrazy` (`docs/architecture/studio.md`); nazwa modułu „Studio” zwalnia się dla Nexus Studio |
| komponenty wspólne `_tworczy/` (`ChatPanel`, `useConversation`, `nowaRozmowa`, `FileDrop`, `ErrorBanner`, `ModuleHeader`) | wspólne z modułem „Obrazy” | `design` (komponenty interfejsu, `docs/architecture/design.md`) i klient API agenta (`docs/architecture/agent-nexus.md`) | `video` i `audio` nie kopiują ich; korzystają z pakietów |
| `_tworczy/logic.ts`: `ffmpegTime`, `formatTime`, `parseTime`, `isVideo` | zapis czasu i rozpoznanie wideo | `video` — pakiet `@nexus/media-timeline` (wspólny z `audio`) | `studioPrompt` wygasa (zastąpione API) |

### 1.6 Stan wyjściowy i źródła ustaleń

Źródła odczytane: `frontend/src/modules/studio/index.tsx`, `frontend/src/modules/studio/Montaz.tsx`, `frontend/src/modules/_tworczy/logic.ts` (`studioPrompt`), `frontend/src/preferencje.ts`, `backend/nexus/tools/speech.py`, `backend/nexus/tools/transkrypcja_proces.py`, `backend/nexus/voice.py`, `backend/nexus/voice_google.py`, `backend/nexus/api/voice.py`, `backend/nexus/config.py` (pola `voice_*`, `whisper_*`), `backend/nexus/tools/__init__.py` (`UKRYTE_PRZED_AGENTEM`), `backend/nexus/tools/programy.py` (`CIEZKIE`, limity `run_program`, oznaczanie pochodzenia), `backend/nexus/agent/prompt.py` (przepisy filmu i dźwięku), `backend/nexus/biblioteki_serwera.py`, `backend/nexus/db.py`, `backend/pyproject.toml`, `backend/tests/test_speech.py`, `CHANGELOG.md` (wpisy `video_compose`, `audio_compose`, usunięcie nakładek 28.09.2026), `docs/moduly/tworczy.md` (rozdz. „Studio audio/wideo”), `marka/promocja/kampania/README.md`, `marka/promocja/kampania/zrodla/{zbuduj.sh,nagraj.mjs,dzwiek.py}`, `.gitignore` (reguła `/marka/*`)

#### Ustalenia ze stanu faktycznego (podstawa decyzji)

| Nr | Fakt | Źródło |
|---|---|---|
| Fakt 1 | Moduł `studio` w Nexus AI ma dwie części: „Nagranie” (8 akcji na gotowym pliku: transkrypcja, napisy, streszczenie, wycięcie, konwersja, wyodrębnienie dźwięku, wyrównanie głośności, kompresja wideo) i „Montaż” (film ze zdjęć i klipów). Części graficznej nie ma — grafika jest w `modules/obrazy`. | `modules/studio/index.tsx` (tablica `ACTIONS`), `Montaz.tsx` |
| Fakt 2 | Oba tryby nie mają własnego API: wysyłają polecenie tekstowe do rozmowy z agentem (`wyslijWNowejRozmowie`, `studioPrompt`, `montazPrompt`). Stan montażu (ujęcia, kadr, przejście, nastrój) żyje tylko w stanie React. | `index.tsx` w. 72–102, `Montaz.tsx` w. 62–86 |
| Fakt 3 | Narzędzia `video_compose`, `audio_compose` i `media_process` zostały usunięte z rejestru 28.09.2026 (decyzja „agent bez gotowców”), a `backend/nexus/tools/montaz.py` nie istnieje. Polecenia Studia nadal je wymieniają; `transcribe_audio` jest w `UKRYTE_PRZED_AGENTEM`, a `studioPrompt` każe agentowi go użyć. | `CHANGELOG.md` w. 160–175, `tools/__init__.py` w. 25–43, `logic.ts` w. 105–133 |
| Fakt 4 | Semantyka dawnego `video_compose` jest opisana w dokumentacji: `zoompan` (ruch kamery), `tpad`+`trim` (klip krótszy od ujęcia), nakładka napisu z Pillow, `xfade` (26 wbudowanych + własne z `przejscia/xfade-danaco`), lektor Piper wstawiany `adelay`, podkład zapętlony `-stream_loop`, ściszany pod lektorem do 35%. | `docs/moduly/tworczy.md`, `CHANGELOG.md` w. 644–666 |
| F5 | Rozmowa głosowa: `VoiceEngine` trzyma w pamięci procesu API faster-whisper (`$DANACO_NEXUS_2_MODELS_DIR/whisper-large-v3-turbo`, int8, CPU) i głosy Piper (`$DANACO_NEXUS_2_MODELS_DIR/piper`: gosia, mc_speech, darkman); opcjonalnie Google Cloud TTS/STT, gdy jest klucz. Trasy `/api/voice/config`, `/api/voice/transcribe` (do 25 MB), `/api/voice/speak` (do 1200 znaków). | `voice.py`, `api/voice.py`, `voice_google.py` |
| Fakt 6 | Transkrypcja plików: `transcribe_audio` uruchamia `transkrypcja_proces.py` w osobnym interpreterze (`whisper_python`, model `$DANACO_NEXUS_2_MODELS_DIR/mowa`), limit 4 h, wynik JSON `{language, language_probability, duration, segments[]}`, postęp na stderr (`POSTEP <s> <s>`), pliki TXT/SRT/VTT. Test po polsku: `test_transcribes_polish_speech` (espeak-ng — „faktur”, „płatności”, język `pl`). | `speech.py`, `transkrypcja_proces.py`, `tests/test_speech.py` |
| Fakt 7 | Kampania (`marka/promocja/kampania`) to render deterministyczny: strona `kampania.html` z protokołem `window.__gotowe`, `window.__seek(ms)`, `window.__plan`, `window.__scena.czas`; klatki PNG z Chrome przez Playwright w N wątkach; podkład syntezowany `dzwiek.py` z planu; `loudnorm` dwuprzebiegowy do −16 LUFS / −1,5 dBTP; napisy PL/EN SRT/VTT z planu; okładka = klatka renderu. | `kampania/README.md` rozdz. 7, 8, 11; `zrodla/zbuduj.sh`, `nagraj.mjs`, `dzwiek.py` |
| Fakt 8 | Rozjazd w kampanii: README i gotowe pliki mają 60 kl./s, H.264 CRF 16, AAC 256 kb/s; obecny `zbuduj.sh` koduje `-r 30`, CRF 23, AAC 128 kb/s. Katalog `wideo/` ma 26 materiałów (README opisuje 20; dodatkowe: `czas`, `praca`, `wszystko`). | `README.md` rozdz. 2, `zbuduj.sh` w. 57–62, `ls wideo` |
| Fakt 9 | `marka/promocja/` jest poza gitem (`.gitignore` w. 88: `/marka/*`); kampania (181 MB) i `film/zrodla` (8,6 MB) istnieją tylko w drzewie roboczym serwera, bez kopii. | `.gitignore` w. 80–88, `du` |
| Fakt 10 | `run_program`: limit czasu 10–3600 s (domyślnie 600), wyniki do 1,5 GB i 40 plików, programy ciężkie (`whisperx`, `acestep-`, `demucs`, środowiska `lektor-`, `wideo`, `pycaps`…) przez kolejkę „jeden ciężki model naraz”, wyniki programów generatywnych oznaczane znacznikiem pochodzenia IPTC (AI Act art. 50 ust. 2). | `tools/programy.py` w. 70–155, 662, 1090–1115 |
| Fakt 11 | Biblioteka mediów serwera: `$DANACO_NEXUS_2_MEDIA_DIR` (`manifest.json`, `muzyka/` 142 nagrania (56 MP3, 86 OGG) w dwóch pakietach: `incompetech-kevin-macleod` — CC BY 4.0 z plikiem `ATRYBUCJA.md`, `kenney-music-jingles` — CC0, `przejscia/xfade-danaco`, `gl-transitions`). Ścieżka `media-zasoby/…` w `Montaz.tsx` i `CHANGELOG.md` jest nieaktualna. | `biblioteki_serwera.py` w. 138–144, `ls` |
| Fakt 12 | Preferencja głosu użytkownika `glos` jest synchronizowana z serwerem (nie tylko `localStorage`). | `frontend/src/preferencje.ts` w. 3–27 |
| Fakt 13 | Schemat bazy Nexus AI powstaje przez `create_all` i dopisywanie kolumn `ALTER TABLE` (bez narzędzia migracji). | `backend/nexus/db.py` w. 43, 305–311 |

## 2. Repozytorium i moduły


```
nexus-video/
├── packages/
│   ├── media-core/                 # pakiet Pythona `nexus_media` (wspólny z nexus-audio, wheel)
│   │   ├── nexus_media/timeline/   # model osi czasu (Pydantic), JSON Schema, walidacja, wersja schematu
│   │   ├── nexus_media/ffmpeg/     # budowa grafu filtrów: zoompan, tpad/trim, overlay, xfade, adelay,
│   │   │                           #   sidechaincompress, amix, loudnorm dwuprzebiegowy, presety kodowania
│   │   ├── nexus_media/frames/     # render klatek strony HTML (protokół __gotowe/__seek/__plan, Playwright)
│   │   ├── nexus_media/subtitles/  # SRT/VTT z segmentów (przeniesione `timestamp`, `to_srt`, `to_text`)
│   │   ├── nexus_media/probe.py    # ffprobe → metadane klipu
│   │   ├── nexus_media/agent_tasks.py # budowa zadań `kind=program` (`JobSpec` z `steps[]` ≤ 8, `limits.timeout_s`)
│   │   │                           #   i `kind=tool` dla `POST /api/agent/v1/tasks` (`docs/architecture/agent-nexus.md`, rozdział „`JobRequest` i `JobSpec` (wiele kroków programów)”), klient `/tasks/{id}`, `/events`, `/cancel`
│   │   ├── nexus_media/db/         # modele SQLAlchemy schematu `media` + migracje Alembic
│   │   ├── nexus_media/cloud.py    # klient Nexus Cloud (pobranie wejść, zapis do Nexus/Video|Audio/)
│   │   ├── nexus_media/billing.py  # kosztorys z cennika `nexus-billing`; raport zużycia tylko tras synchronicznych `audio` (decyzja „brak raportowania zużycia przez video”)
│   │   ├── nexus_media/privacy.py  # konsumenci identity.account.deleted i export_requested, potwierdzenia receipts, części eksportu (wspólny kod obu usług)
│   │   ├── nexus_media/access.py   # trasy dostępu do zasobu dla `docs/architecture/workspace.md`, `media.workspace_links`, pytanie do `nexus-workspace`
│   │   ├── nexus_media/audit.py    # zapis do `media.audit_log` przez `nexus_security.audit` (`docs/adr/0013-security-and-gdpr.md`, rozdział „Model wpisu (jeden DDL w 25 repozytoriach, migracja wzorcowa w `nexus-security`)”)
│   │   └── nexus_media/events.py   # koperta zdarzeń i `event_outbox` przez `nexus-api-contracts`
│   └── media-timeline-ts/          # pakiet npm `@nexus/media-timeline`: typy z JSON Schema, zapis czasu
├── apps/api/nexus_video/
│   ├── api/                        # FastAPI: projects, timeline, clips, renders, operations, templates
│   ├── internal/                   # /api/video/v1/internal: resources/.../access
│   ├── bff/                        # logowanie nexus-video-web, sesja w Valkey, ciasteczko __Host-nexus_video_session, shell/*, proxy /agent/*
│   ├── planner.py                  # oś czasu → plan renderu (zadania nexus-agent, zasoby, kosztorys)
│   ├── render_jobs.py              # zlecenie zadań do nexus-agent, odbiór `agent.task.*`, zapis wyników
│   ├── templates/                  # szablony animacji: html (strona z protokołem), manim, lottie
│   ├── limits.py                   # limity planu i kosztorys kredytów
│   └── doctor.py                   # kontrola gotowości (programy, wersje, baza, nexus-agent, Cloud)
├── apps/web/                            # moduł interfejsu w powłoce Nexus Home (React, `nexus-design`)
│   └── src/{projekty,montaz,os-czasu,rendery,operacje}/
├── packages/agent-tools/                    # pakiet `nexus_video_agent_tools` (punkt wejścia `nexus_agent.tools`, `docs/architecture/agent-nexus.md`, decyzje „Narzędzia mają właściciela kodu (składnik) i jedno miejsce wykonania (`nexus-agent`)” oraz „Punkty wejścia pakietów: `nexus_agent.tools`, `nexus_agent.modes`, `nexus_agent.routers`”)
├── config/allowlist/video.yaml            # lista dozwolona programów `video` dla `agent.service_program_allowlist` (`docs/architecture/agent-nexus.md`, rozdział „`agent.service_program_allowlist`”)
├── tests/{unit,contract,e2e,privacy,reference/kampania}/
└── deploy/                         # jednostki `video`, `video-kontrola`/`.timer`,
                                    #   skrypty wydania (`docs/architecture/platform.md` część W), `artifact.json`
```

`deploy/artifact.json` (manifest artefaktu dla budowy głównej): `{"component": "video", "version": "<wersja>", "nexus_media_core": "<wersja>", "media_schema_head": <numer rewizji Alembic jako liczba porządkowa>}` — podstawa kryterium kontroli jakości z uzgodnienia „Zależność `nexus-audio` od artefaktu `nexus-video` bez kontroli w budowie głównej”. Wersję artefaktu `nexus-video` przypina wpis `video` w `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`) (uzgodnienie „Brak wskazania przypięcia wersji w budowie głównej”).

## 3. Interfejsy — REST `/api/video/v1`


Przeglądarka uwierzytelnia się sesją BFF: klient poufny `nexus-video-web`, ciasteczko `__Host-nexus_video_session`, `X-Nexus-Request` i kontrola `Origin` (`docs/architecture/overview.md`, rozdziały „Ustalenia” i „Granice zaufania i zasady”); tokeny wyłącznie po stronie serwera. Klienci natywni wołają te same trasy tokenem OIDC z PKCE w nagłówku `Authorization`. Każda trasa wymaga zakresu `nexus.video` i oświadczeń `nexus_plan=premium`, `nexus_active=true`; brak Premium — 402 `wymagany-premium` (`service=video`); obcy zasób — 404 `nie-znaleziono`; błędy według katalogu `docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”. Rozmowa z agentem w module (ułożenie filmu z opisu) idzie przez proxy BFF `/api/video/v1/agent/*` do `/api/agent/v1/*` (token z wymiany RFC 8693, SSE bez buforowania; zasada `docs/architecture/ai.md`, decyzja „Klient czatu łączy się ze strumieniem SSE `nexus-agent` przez proxy BFF `nexus-ai`”). Trasy powłoki w BFF (załącznik „Rejestr aplikacji” w `docs/architecture/overview.md`): `GET /api/video/v1/shell/context`, `PATCH …/shell/preferences`, `GET …/shell/suggest`, `GET …/shell/avatar`, `GET …/auth/login`, `GET …/auth/callback`, `POST …/auth/logout`; klient `nexus-video-service` z zakresami `nexus.home.internal` i `nexus.search.internal`; zależność od kroków „Kontekst powłoki i API wewnętrzne powłoki” (plan wykonawczy `home` (poza repozytorium)) i „`@nexus/design-shell`” (plan wykonawczy `design` (poza repozytorium)).

| Metoda | Ścieżka | Zakres | Opis |
|---|---|---|---|
| GET | `/api/video/v1/projects` | `nexus.video` | lista projektów użytkownika (stronicowanie `cursor`, filtr `kind=video`) |
| POST | `/api/video/v1/projects` | `nexus.video` | nowy projekt: `title`, `aspect` (`16:9`, `9:16`, `1:1`, `4:5`), `fps` (25/30/60), opcjonalnie `template_id` |
| GET | `/api/video/v1/projects/{project_id}` | `nexus.video` | projekt z bieżącą wersją osi czasu |
| PATCH | `/api/video/v1/projects/{project_id}` | `nexus.video` | zmiana tytułu, kadru, fps |
| DELETE | `/api/video/v1/projects/{project_id}` | `nexus.video` | usunięcie projektu (wyniki w Cloud zostają u użytkownika); wpis do `audit_log` |
| GET | `/api/video/v1/projects/{project_id}/timeline` | `nexus.video` | bieżąca oś czasu (`ETag` = wersja) |
| PUT | `/api/video/v1/projects/{project_id}/timeline` | `nexus.video` | nowa wersja osi czasu; `If-Match` wymagany, konflikt — 412 |
| POST | `/api/video/v1/projects/{project_id}/timeline:validate` | `nexus.video` | walidacja bez zapisu: błędy schematu, brakujące klipy, przekroczone limity, kosztorys |
| POST | `/api/video/v1/projects/{project_id}/clips` | `nexus.video` + `nexus.cloud.read` | dodanie klipu z Nexus Cloud (`cloud_file_id`) albo z biblioteki (`library_path`); `ffprobe` w kolejce |
| DELETE | `/api/video/v1/projects/{project_id}/clips/{clip_id}` | `nexus.video` | usunięcie klipu (409, gdy używany w bieżącej osi czasu) |
| POST | `/api/video/v1/projects/{project_id}/renders` | `nexus.video` | render: `preset` (`web-h264`, `web-av1`, `social-9x16`, `master-prores`), `formats[]`, `cover_at_s`, `subtitles` (`none`, `sidecar`, `burned`) |
| POST | `/api/video/v1/renders:estimate` | `nexus.video` | kosztorys: przewidywany czas, kredyty, czy mieści się w limicie |
| GET | `/api/video/v1/renders/{render_id}` | `nexus.video` | stan, postęp, wyniki (odnośniki Cloud), metryki (czas, LUFS, dBTP) |
| GET | `/api/video/v1/renders/{render_id}/events` | `nexus.video` | SSE postępu (wznowienie `Last-Event-ID`); źródło: zdarzenia zadania `nexus-agent` |
| POST | `/api/video/v1/renders/{render_id}/cancel` | `nexus.video` | anulowanie: dla każdego zadania renderu w stanie `starting`/`running` z `media.render_tasks` wywołanie `POST /api/agent/v1/tasks/{task_id}/cancel` (`docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe”); stan `cancelled` po zdarzeniu `agent.task.cancelled` albo SSE `task.cancelled` |
| DELETE | `/api/video/v1/renders/{render_id}` | `nexus.video` | usunięcie renderu z historii (pliki w Cloud zostają); `audit_log` `render.deleted`; zdarzenie `video.render.deleted` |
| GET | `/api/video/v1/projects/{project_id}/preview?t=<s>` | `nexus.video` | klatka podglądu PNG w chwili `t` (zadanie lekkie `nexus-agent` z `interactive=true`, wynik w pamięci podręcznej 24 h) |
| POST | `/api/video/v1/operations` | `nexus.video` + `nexus.cloud.read` | operacja na gotowym pliku wideo: `trim`, `convert`, `compress`, `reframe_vertical` (`verthor`), `burn_subtitles`, `gif` (`gifski`); wynik do `Nexus/Video/Operacje/` |
| GET | `/api/video/v1/operations/{operation_id}` | `nexus.video` | stan operacji (ten sam model co render, `kind=operation`) |
| GET | `/api/video/v1/templates` | `nexus.video` | szablony: montaż ze zdjęć, rolka 9:16, portfolio, zapowiedź (z `Montaz.tsx`), animacja tematyczna (wzór kampanii), animacja objaśniająca (Manim), animacja Lottie |
| GET | `/api/video/v1/library/transitions` | `nexus.video` | przejścia: wbudowane `xfade` (lista stała w `nexus_media.ffmpeg`) oraz pozycje `przejscia/xfade-danaco` z katalogu Studio (`GET /api/studio/v1/internal/library/search?dzial=media&rodzaj=przejscia`, `docs/architecture/studio.md`, decyzja „Biblioteka zasobów serwera: Studio prowadzi jeden katalog wszystkich działów”); odpowiedź Studio przekazana bez kopiowania katalogu |
| GET | `/api/video/v1/limits` | `nexus.video` | limity planu i bieżące wykorzystanie |

Dostęp członka przestrzeni (`docs/architecture/workspace.md`): trasy z `{project_id}` i `{render_id}` przyjmują nagłówek `X-Nexus-Workspace: <workspace_id>`. Gdy zasób nie należy do konta, a w `media.workspace_links` jest jego powiązanie z tą przestrzenią, usługa pyta `GET /api/workspace/v1/internal/access?user_id=&workspace_id=`: rola `viewer` — tylko `GET`, `editor`/`admin`/`owner` — także `PUT …/timeline`, `POST …/clips`, `POST …/renders` (kredyty z konta rozliczeniowego wykonującego, rezerwacja w `docs/architecture/agent-nexus.md`). Brak powiązania albo 404 z `nexus-workspace` — 404.

### 3.1 Trasy wewnętrzne `/api/video/v1/internal` (sieć wewnętrzna, token usługi `client_credentials`; zakres zależny od wołającego — wzór `docs/architecture/workspace.md`, decyzja „Zakres usługowy `nexus.workspace.internal` z listą klientów `x-nexus-clients`”, i `docs/adr/0013-security-and-gdpr.md`, rozdział „Właściciel i uczestnicy”, pkt 3)

| Metoda | Ścieżka | Wywołujący i token | Opis |
|---|---|---|---|
| GET | `/api/video/v1/internal/resources/{resource_type}/{resource_id}/access?user_id=` | `nexus-workspace` (`docs/architecture/workspace.md`, krok „Zasoby” w plan wykonawczy `workspace` (poza repozytorium)), zakres `nexus.video.internal` | `resource_type` = `project` albo `render`; 200 `{title}`, gdy `user_id` jest właścicielem albo członkiem przestrzeni z powiązaniem w `media.workspace_links` (sprawdzenie w `nexus-workspace`); inaczej 404 — także dla nieistniejącego zasobu |

Model osi czasu (wersja schematu `1`, w `nexus_media.timeline`): `canvas {width, height, fps, background}`, `tracks[]` (`video`, `overlay`, `text`, `audio`), `items[]` z `track`, `start_ms`, `duration_ms`, `source` (`clip_id` | `template` | `text` | `voice_line` | `library_item` — identyfikator pozycji katalogu Studio z działu `media`, sprawdzany przy planowaniu wraz z licencją), `effects` (`camera: zoom_in|zoom_out|pan_left|pan_right|none`, `transition_in: <xfade id>, duration_ms`), `audio {gain_db, duck_under_voice_db, fade_in_ms, fade_out_ms}`. Pola `Ujecie` z `Montaz.tsx` (`sekundy`, `napis`, `ruch`, `lektor`) mapują się 1:1 na element ścieżki `video` + `text` + `voice_line`.

## 4. Zdarzenia (szyna `docs/adr/0004-shared-data-and-sync.md`, koperta `docs/architecture/overview.md`, rozdział „Zdarzenia”)


| Kierunek | Typ | Dane (`data`) | Odbiorcy / nadawca |
|---|---|---|---|
| emituje | `video.project.created` | `project_id`, `kind`, `template_id` | `memory` (`docs/architecture/memory.md`, za zgodą), `workspace` (`docs/architecture/workspace.md`) |
| emituje | `video.project.deleted` | `resource_type="project"`, `resource_id`, `project_id` | `memory`, `workspace` (`docs/architecture/workspace.md`: `deleted_at` w `workspace_resources` po `service="video"`, `resource_type`, `resource_id`) |
| emituje | `video.render.deleted` | `resource_type="render"`, `resource_id`, `project_id` | `workspace` (`docs/architecture/workspace.md`), `memory` |
| emituje | `video.render.started` | `render_id`, `project_id`, `estimate_credits`, `task_ids[]` | — (dziennik) |
| emituje | `video.render.completed` | `render_id`, `project_id`, `outputs[] {cloud_file_id, path, format, bytes, duration_ms}`, `credits_charged` (z `agent.task.completed`) | `notifier` (`docs/adr/0007-notifications.md`), `memory`, `ai` |
| emituje | `video.render.failed` | `render_id`, `error_code`, `retryable` | `notifier` (`docs/adr/0007-notifications.md`) |
| emituje | `video.render.cancelled` | `render_id` | — |
| emituje | `video.account.purge_failed` | `deletion_id`, `error_code` (`storage_error`, `agent_unavailable`), `retryable` | obserwowalność (alert); zdarzenie `identity.account.deleted` nie jest potwierdzane w grupie `video.events` i wraca do ponowienia; po 24 h bez potwierdzenia `nexus-identity` publikuje je ponownie |
| odbiera | `identity.account.deleted` (`id`, `subject`, `data.deletion_id`, `data.organization_ids`), grupa `video.events` | — | `nexus-identity` — usunięcie danych konta i potwierdzenie `receipts/video` (rozdział „Prywatność: usunięcie konta i eksport”) |
| odbiera | `agent.task.completed`, `agent.task.failed`, `agent.task.cancelled` (`docs/architecture/agent-nexus.md`, rozdział „Zdarzenia na szynie — `agent.*`”, krok „Zdarzenia `agent.*`” w plan wykonawczy `agent-nexus` (poza repozytorium)) | `task_id`, `kind`, `job_type`, `source_service="video"`, `output_file_refs[]`, `usage`; dopasowanie po `media.render_tasks.task_id` | `nexus-agent` |
| odbiera | `audio.speech.completed`, `audio.transcript.completed` | lektor i segmenty napisów zamówione przez `video` | `nexus-audio` |
| odbiera | `cloud.file.deleted` | plik źródłowy klipu | `nexus-cloud` — klip oznaczony `missing`, projekt do poprawy |
| odbiera | `identity.account.export_requested` (`docs/architecture/overview.md`, załącznik „Usunięcie konta i eksport danych”) | `export_id`, `required_parts` (gdy zawiera `video`), `deadline` | `nexus-identity` — część eksportu (rozdział „Prywatność: usunięcie konta i eksport”) |
| odbiera | `workspace.resource.attached` / `workspace.resource.detached` (`docs/architecture/workspace.md`) | `workspace_id`, `service="video"`, `resource_type`, `resource_id` | `nexus-workspace` — wpis/usunięcie w `media.workspace_links` |
| odbiera | `workspace.workspace.deleted` (`docs/architecture/workspace.md`) | `workspace_id` | `nexus-workspace` — usunięcie powiązań przestrzeni z `media.workspace_links` |
| odbiera | `billing.entitlements.changed` (`nexus_active=false`) | `user_id` | `nexus-billing` — dane zostają, trasy publiczne 402; zadania w toku anulowane w `docs/architecture/agent-nexus.md` (`docs/architecture/ai.md` „koniec Premium”) |

Usunięcie konta według `docs/architecture/overview.md`, załącznik „Usunięcie konta i eksport danych”, i `docs/adr/0013-security-and-gdpr.md`, rozdział „Usunięcie konta we wszystkich aplikacjach — jedna procedura”: jedynym wyzwalaczem usunięcia danych jest zdarzenie `identity.account.deleted` odbierane z szyny w grupie `video.events`; potwierdzeniem jest `POST /api/identity/v1/internal/deletions/{sub}/receipts/video`. Test statyczny w kontroli jakości: kontrola jakości `wycofane-nazwy` (lista `nexus-platform/contracts/wycofane-nazwy.txt`, `docs/architecture/overview.md`, rozdział „Kontrola zgodności dokumentacji i kodu”) bez trafień w `service/ packages/`.

## 5. Wykonanie renderu: zadania `nexus-agent` (kontrakt `docs/architecture/agent-nexus.md`, rozdziały od „Rodzaje zadań — zamknięta lista `kind` (rozstrzygnięcie dla wszystkich usług)” do „`agent.service_program_allowlist`”)


Usługa nie uruchamia programów samodzielnie. `planner.py` zamienia oś czasu w zadania w kształcie `JobRequest` `docs/architecture/agent-nexus.md` (rozdział „`JobRequest` i `JobSpec` (wiele kroków programów)”), a `render_jobs.py` zleca je przez `POST /api/agent/v1/tasks` (nagłówek `Idempotency-Key: <render_id>:<step_id>:<attempt>`, token użytkownika po wymianie RFC 8693 na odbiorcę `nexus-agent` z zakresem `nexus.agent` — opracowanie „Jednolite logowanie i tożsamość”, `docs/adr/0001-single-sign-on-and-identity.md`). Zlecane są **wyłącznie** rodzaje istniejące w `docs/architecture/agent-nexus.md`: `kind=program` (`payload.steps[]` — kontrakt 1–20 kroków, szablony usługi najwyżej 8 (uzgodnienie „Liczba kroków `steps[]` zadania wielokrokowego”), wykonywanych w jednym katalogu roboczym, każdy z `program`, `args[]` z podstawieniami `{input.<name>}`, `{prev.<id>.out}`, `{out}`, `text_files{}` — graf filtrów `ffmpeg` jako `-filter_complex_script`, teksty napisów dla `drawtext textfile=` —, `output_patterns[]`, `limit_s` kroku 10–3600, `heavy`, `generative`; `input_file_refs[]` z Cloud; `final[]`; `network="none"`) i `kind=tool` (tylko `audio`, narzędzie `transcribe_audio`). Pola zadania: `job_type` (na przykład `media.render`), `job_type_version` (wersja szablonu), `source_service="video"`, `subject_id=<render_id>`, `interactive` (`true` dla `media.probe`/`media.preview`, inaczej `false`), `output_folder="Nexus/Video/<tytuł>-<krótki id>/"`, `billing {service:"video", estimate_credits, units}`, `limits.timeout_s` (suma kroków, ≤ `max_timeout_s` = 3600 wpisu `video`). Wykonanie: piaskownica bwrap z jednostką przejściową `nexus-agent-task-<task_id>` (`docs/architecture/agent-nexus.md`, rozdział „Limity jednostek przejściowych (wartości startowe, konfiguracja `nexus-agent`; wszystkie w `nexus-agent-runs.slice`)”: lekkie 4G/200%, z krokiem `heavy` 20G/1600%, `RuntimeMaxSec` = `timeout_s` + 60), lista dozwolona `agent.service_program_allowlist` dla `video` z pliku `allowlist/video.yaml` (`docs/architecture/agent-nexus.md`, rozdział „`agent.service_program_allowlist`”).

Nazwy `media.render`, `media.probe`, `media.preview`, `media.operation` są etykietą `job_type` w `nexus-agent` i wewnętrznym typem pracy usługi (`media.renders.job_type`); nie są wartościami `kind`. Każdy typ pracy to **jedno zadanie** `kind=program`:

| Typ pracy `video` (`job_type`) | Kroki `steps[]` zadania | Liczba kroków | `limits.timeout_s` | Warunek |
|---|---|---|---|---|
| `media.probe` (metadane klipu) | `ffprobe` | 1 | 60 | od kroku „Zadania w tle” |
| `media.preview` (klatka podglądu) | `ffmpeg` (`-ss <t> -frames:v 1`) | 1 | 60 | od kroku „Zadania w tle” |
| `media.render` — montaż ze zdjęć i klipów (preset `social-9x16`, `master-prores`) | `ffmpeg` (cały graf w jednym `-filter_complex_script`: napisy, przejścia, lektor i podkład jako wejścia z Cloud) | 1 | z kosztorysu, ≤ 3600 | od kroku „Zadania w tle” |
| `media.render` — preset `web-h264`, `web-av1` (szybki start) | `ffmpeg` — `MP4Box` (`-inter 500`, wejście `{prev.encode.out}`) | 2 | z kosztorysu, ≤ 3600 | od kroku „Zadania w tle”; plik pośredni tylko w katalogu roboczym zadania |
| `media.render` — animacja z HTML (wzór kampanii) | `node` (`nexus_media.frames`, Playwright, `chrome`; klatki PNG) — `ffmpeg` (kodowanie, `loudnorm` z wartościami pomiaru w `text_files`) — `MP4Box` | 3 | ≤ 3600 (limit długości animacji w tabeli limitów) | od kroku „Zadania w tle” |
| `media.render` — `manim` | `manim` — `ffmpeg` | 2 | ≤ 3600 | od kroku „Zadania w tle” |
| `media.render` — Lottie | `anim-klatki` — `ffmpeg` | 2 | ≤ 3600 | od kroku „Zadania w tle” |
| kontrola jakości renderu referencyjnego (tylko przedsionek, krok „Szablony animacji”) | dowolny z powyższych + `ffprobe` | ≤ 4 | ≤ 3600 | od kroku „Zadania w tle” |
| `media.operation` (`trim`, `convert`, `compress`, `reframe_vertical`, `burn_subtitles`, `gif`) | jeden program (`ffmpeg`, `verthor`, `gifski`) | 1 | ≤ 3600 | od kroku „Zadania w tle” |

Limit kontraktu `docs/architecture/agent-nexus.md` (1–20 kroków) wystarcza; walidacja `nexus_media` przyjmuje najwyżej 8 (najdłuższy plan: 4 kroki; uzgodnienie „Liczba kroków `steps[]` zadania wielokrokowego”). `nexus_media.agent_tasks` odrzuca plan dłuższy niż 8 kroków przed zleceniem (`422 too_many_steps`), a `limits.timeout_s` większy niż 3600 dla `video` — `422 duration_limit` (`docs/architecture/agent-nexus.md` przyjąłby go jako 422 od siebie; usługa sprawdza wcześniej, żeby nie zakładać rezerwacji).

Postęp renderu: `GET /api/video/v1/renders/{render_id}/events` przekazuje SSE `GET /api/agent/v1/tasks/{task_id}/events` (`task.started`, `task.step_started`, `task.progress`, `task.step_finished`, `task.completed`, `task.failed`, `task.cancelled`) z postępem ważonym kosztorysem kroków; stan końcowy zapisuje się po zdarzeniu szyny `agent.task.*` (SSE służy tylko do podglądu). Każdy program potwierdzony w katalogu narzędziem `lista` dziedziny `wideo`/`dzwiek`/`web` (stan 2026-10-03).

| Operacja | Program serwera (katalog) | Dziedzina | Uwagi |
|---|---|---|---|
| metadane klipu | `ffprobe` | wideo | `-v error -of json` |
| montaż ze zdjęć i klipów (ruch kamery, przejścia, napisy, miks) | `ffmpeg` (n9.0.2, = `ffmpeg9`) | wideo | `zoompan`, `tpad`, `xfade`, `overlay`, `drawtext` z `textfile=…:expansion=none` i `fontfile=` z `<katalog programów>/zasoby/kroje` |
| montaż złożony (wiele ścieżek, projekt MLT) | `melt` | wideo | eksport osi czasu do MLT XML — etap 2 |
| animacja z HTML (wzór kampanii) | `chrome` (`<katalog programów>/bin/chrome`) + Playwright (`<katalog programów>/kod/node/lib/node_modules/playwright`), potem `ffmpeg` | web, wideo | protokół `__gotowe/__seek/__plan` z `nagraj.mjs` |
| animacja z HTML/GSAP | `hyperframes` | wideo | alternatywa dla szablonów z biblioteki; licencja do sprawdzenia (rejestr decyzji: remotion poza usługą) |
| animacja z React | `remotion` | wideo | **tylko po decyzji licencyjnej** (opis programu: firma powyżej 3 osób wymaga licencji Remotion) |
| animacja objaśniająca | `manim` | wideo | bez `MathTex` (brak `standalone.cls`, opis programu) |
| Lottie — klatki/wideo | `anim-klatki`, `lottie-convert`, `glaxnimate`, `python-lottie` | wideo | — |
| kadr pionowy ze śledzeniem | `verthor` | wideo | operacja `reframe_vertical` |
| GIF | `gifski` | wideo | operacja `gif` |
| napisy animowane słowo po słowie | `pycaps` | wideo | program ciężki (`CIEZKIE_CALE_NAZWY`), etap 2 |
| kontrola jakości wyniku | `ffmpeg-quality-metrics` (VMAF/SSIM), `ffmpeg -af ebur128` | wideo | test renderu referencyjnego, metryki renderu |
| przygotowanie do strony (fast start, HLS/DASH) | `MP4Box`, `shaka-packager` | wideo | preset `web-*`; strumieniowanie — etap 2 |
| lektor, napisy z transkrypcji | API `nexus-audio` (nie program wprost) | — | `video` nie woła `piper`/`whisperx` |

Programy wykluczone z usługi płatnej: `python-awatar-wav2lip` (opis: „niekomercyjnie”), awatary i zamiana twarzy (`python-awatar-*`) do czasu decyzji o zgodach na wizerunek (decyzja otwarta o wizerunku — `docs/adr/0013-security-and-gdpr.md`, rozdział „Rejestr czynności przetwarzania i dokumenty prawne”, sprawa „wizerunek, modele twarzy”); `fastwan` (wideo z opisu) — poza zakresem etapu 1.

## 6. Model danych — schemat `media` (ta sama definicja w bazach `nexus_video` i `nexus_audio`)


Definicja schematu i migracje: pakiet `nexus_media` (`nexus-media-core`) z repozytorium `nexus-video`. Każda usługa ma własną bazę według rejestru (`nexus_video`, `nexus_audio`; `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Tabela docelowa: 26 składników”) i uruchamia migracje na swojej bazie rolą `nexus_<id>_migrator` przy własnym wydaniu (rejestr decyzji: wspólna biblioteka osi czasu i renderu, jeden schemat `media` w dwóch bazach). Kolumny `kind` i `service` zostają w tabelach wspólnej definicji; w każdej bazie przyjmują wyłącznie wartość właściwej usługi (ograniczenie `CHECK` ustawiane przez migrację danej usługi). Tabele z danymi użytkownika mają `user_id` (UUID z `nexus-identity`) i opcjonalnie `org_id`.

| Tabela | Klucz główny | Kolumny | Klucze obce, indeksy, ograniczenia |
|---|---|---|---|
| `media.projects` | `id uuid` | `user_id uuid`, `org_id uuid null`, `kind text` (`video`, `audio`), `title text`, `aspect text`, `width int`, `height int`, `fps int`, `timeline_version int`, `template_id text null`, `cloud_folder text` (`Nexus/Video/<tytuł>-<krótki id>/`), `created_at`, `updated_at`, `deleted_at null` | `ix_projects_user_updated (user_id, updated_at desc) where deleted_at is null`; `check kind in ('video','audio')` |
| `media.timelines` | `(project_id, version)` | `doc jsonb`, `schema_version int`, `created_by uuid`, `created_at` | `project_id → media.projects.id on delete cascade`; `check jsonb_typeof(doc)='object'` |
| `media.clips` | `id uuid` | `project_id uuid`, `user_id uuid`, `source text` (`cloud`, `library`, `generated`), `cloud_file_id text null`, `cloud_etag text null`, `library_path text null`, `media_kind text` (`image`, `video`, `audio`), `duration_ms int null`, `width int`, `height int`, `fps numeric`, `has_audio bool`, `probe jsonb`, `sha256 text`, `status text` (`ready`, `probing`, `missing`) | `project_id → projects on delete cascade`; `ix_clips_project (project_id)`; `ix_clips_cloud (user_id, cloud_file_id)` |
| `media.renders` | `id uuid` | `project_id uuid null`, `user_id uuid`, `org_id uuid null`, `billing_account_id uuid` (konto rozliczeniowe wykonującego), `kind text` (`render`, `operation`, `preview`), `job_type text` (`media.render`, `media.probe`, `media.preview`, `media.operation`, `audio.speech`, `audio.transcribe`, `audio.music`, `audio.composition` — typ wewnętrzny, nie `kind` `docs/architecture/agent-nexus.md`), `service text` (`video`, `audio`), `timeline_version int null`, `preset text`, `params jsonb`, `status text` (`starting`, `running`, `succeeded`, `failed`, `cancelled`), `progress numeric`, `outputs jsonb`, `metrics jsonb`, `credits_estimated int`, `credits_charged int` (suma z `agent.task.completed`), `machine_seconds numeric`, `error_code text null`, `error_message text null`, `queued_at`, `started_at`, `finished_at`, `deleted_at null` | `project_id → projects on delete set null`; `ix_renders_user_status (user_id, status)`; `ix_renders_project (project_id, queued_at desc)`; `check service in ('video','audio')` |
| `media.render_tasks` | `(render_id, seq)` | `task_id uuid` (identyfikator zadania `agent.tasks.id` w `nexus-agent`), `agent_kind text` (`program`, `tool`), `program text null`, `tool text null`, `status text` (stany zadania `docs/architecture/agent-nexus.md`: `starting`, `running`, `completed`, `failed`, `cancelled`), `output_file_refs jsonb`, `credits_charged int`, `error_code text null`, `created_at`, `finished_at` | `render_id → media.renders.id on delete cascade`; `uq_render_tasks_task (task_id)` — dopasowanie zdarzeń `agent.task.*`; `ix_render_tasks_open (status) where status in ('queued','running')` |
| `media.voices` | `id text` (`piper:pl_PL-gosia-medium`, `chatterbox:clone:<uuid>`) | `engine text`, `language text`, `label text`, `kind text` (`builtin`, `clone`), `owner_user_id uuid null`, `consent_id uuid null`, `model_ref text`, `sample_rate int`, `latency_class text` (`realtime`, `job`), `active bool` | `consent_id → media.voice_consents.id`; `check (kind='builtin') = (owner_user_id is null)` |
| `media.voice_consents` | `id uuid` | `user_id uuid`, `speaker_name text`, `speaker_is_user bool`, `terms_version text`, `statement_accepted bool` (skrót dokumentu zgody, `docs/adr/0013-security-and-gdpr.md`, wymaganie 1 rozdziału „Klony głosu”), `sample_cloud_file_id text`, `user_statement text` (treść oświadczenia z wersją, `docs/adr/0013-security-and-gdpr.md`, rozdział „Obowiązek informacyjny o dostawcy modelu (Premium)”, pkt 9), `legal_basis text` (`art6_1a`; `art9_2a` tylko po decyzji z `docs/adr/0013-security-and-gdpr.md` V8), `granted_at`, `revoked_at null`, `samples_purged_at null`, `retention_until timestamptz null` (czas istnienia klonu + 3 lata od cofnięcia, `docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych”, i wymaganie „retencja rekordu zgody: czas klonu + 3 lata, pseudonimizacja po usunięciu konta”) | `ix_consents_user (user_id)`; rola `nexus_audio_app`: `INSERT`, `SELECT`, `UPDATE (revoked_at, samples_purged_at)` — uprawnienia kolumnowe, bez `DELETE` (`docs/adr/0013-security-and-gdpr.md`, rozdział „Klony głosu (`audio`, CZ-18)”); usuwa rola `nexus_audio_maintenance` po `retention_until`; cofnięcie — `voices.active=false` w ≤ 60 s, usunięcie próbki z `Nexus/Audio/Glosy/` w ≤ 24 h (`samples_purged_at`), wpisy `audit_log`; po usunięciu konta wiersz zostaje, `user_id` pseudonimizuje `platforma` (faza 2, `docs/adr/0013-security-and-gdpr.md`, rozdział „Usunięcie konta we wszystkich aplikacjach — jedna procedura”) |
| `media.transcripts` | `id uuid` | `user_id uuid`, `org_id uuid null`, `source text` (`cloud`, `render`, `sync`), `source_cloud_file_id text null`, `render_id uuid null`, `language text`, `language_probability numeric`, `duration_ms int`, `engine text` (`faster-whisper`, `whisperx`), `model text`, `diarized bool`, `status text`, `outputs jsonb`, `run_id uuid null`, `title text`, `created_at`, `deleted_at null` | `render_id → renders on delete set null`; `ix_transcripts_user_created (user_id, created_at desc)` |
| `media.transcript_segments` | `(transcript_id, idx)` | `start_ms int`, `end_ms int`, `speaker text null`, `text text`, `words jsonb null` | `transcript_id → transcripts on delete cascade`; `check end_ms >= start_ms` |
| `media.workspace_links` | `(workspace_id, service, resource_type, resource_id)` | `owner_user_id uuid`, `attached_at` | z zdarzeń `workspace.resource.attached`/`detached` (`docs/architecture/workspace.md`); `ix_links_resource (service, resource_type, resource_id)`; `check service in ('video','audio')`; `check resource_type in ('project','render','transcript')` |
| `media.privacy_requests` | `id uuid` (= `deletion_id` albo `export_id`) | `service text`, `kind text` (`deletion`, `export`), `user_id uuid`, `status text`, `counts jsonb`, `received_at`, `finished_at` | idempotencja konsumentów `identity.account.deleted` i `identity.account.export_requested` (`uq (id, service)`); wiersz bez danych treściowych; usuwany 30 dni po zakończeniu |
| `media.audit_log` | `id uuid` (v7) | pola modelu `docs/adr/0013-security-and-gdpr.md`, rozdział „Model wpisu (jeden DDL w 25 repozytoriach, migracja wzorcowa w `nexus-security`)”: `time`, `component` (`video`, `audio`), `action`, `outcome`, `actor_type`, `actor_id`, `subject_sub`, `org_id`, `run_id`, `request_id`, `target_type`, `target_id`, `details jsonb`, `ip_prefix cidr`, `auth_context jsonb`, `prev_hash bytea`, `entry_hash bytea`, `forwarded_at null` | `ix_audit_subject (subject_sub, time desc)`, `ix_audit_action (action, time)`; łańcuch skrótów liczony **osobno dla `component`** (jedna tabela, dwa łańcuchy); rola aplikacji tylko `INSERT`/`SELECT`, pseudonimizacja rolą `nexus_<id>_maintenance`; `audit_forwarder` do `platform.audit_log` |
| `app.event_outbox`, `app.processed_events` | według `docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja” | definicja wzorcowa z pakietu `nexus-api-contracts` (migracja w schemacie `app` każdej z baz) | `processed_events` dla grup `video.events` / `audio.events` |
| `media.usage_outbox` | `id bigserial` | `idempotency_key text` (`audio:<request_id>`), `reservation_id uuid` (rezerwacja sesji głosowej, `docs/architecture/audio.md`, rozdział „Bezpieczeństwo i limity”), `user_id uuid`, `billing_account_id uuid`, `service text` (zawsze `audio`), `route text` (`speech`, `transcriptions`), `units jsonb` (`{"chars": n}` albo `{"audio_s": n}`), `run_id uuid null`, `conversation_id uuid null` (z `X-Run-Id`, `X-Conversation-Id`), `created_at`, `reported_at null`, `attempts int`, `billing_usage_id text null` | `uq_usage_key (idempotency_key)`; `ix_usage_pending (reported_at) where reported_at is null`; `check service = 'audio'`; wysyłka `POST /api/billing/v1/internal/credit-reservations/{reservation_id}/capture` z `Idempotency-Key` = `idempotency_key` (kształt jak raport `nexus-agent`, `docs/architecture/agent-nexus.md`, rozdział „Raportowanie zużycia kredytów do `nexus-billing`”); wiersz usuwany 13 miesięcy po `reported_at` (retencja rozliczeń `docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych”) |

Tabela `media.usage_outbox` służy wyłącznie trasom synchronicznym `audio` (tryb głosowy i dyktowanie Nexus AI — `docs/architecture/ai.md`, decyzja „Głos: klient woła `nexus-audio` przez proxy BFF `nexus-ai`”; uzgodnienie „Podwójne rozliczanie trybu głosowego”). Prace zadaniowe `video` i `audio` rozlicza `nexus-agent` (rezerwacja przy `POST /tasks`, raport `machine_seconds` i `units` z `billing.service`) i nie trafiają do tej tabeli (decyzja „brak raportowania zużycia przez video”). Wszystkie tabele z `user_id`/`owner_user_id`/`subject_sub` mają politykę RLS PostgreSQL (`docs/adr/0013-security-and-gdpr.md`, decyzja „RLS PostgreSQL jako druga linia izolacji na każdej tabeli z `sub`”) i są przypisane do czynności w `rejestr-czynnosci.yaml` (`docs/adr/0013-security-and-gdpr.md`, rozdział „Rejestr czynności”): `projects`, `timelines`, `clips`, `renders`, `render_tasks`, `workspace_links` — wiersze `video`: CZ-14 „Przetwarzanie wizerunku w usługach twórczych”, wiersze `audio`: CZ-11 „Rozmowa głosowa (Premium)”; `voices`, `voice_consents` — CZ-18 „Klony głosu w Nexus Audio”; `transcripts`, `transcript_segments`, `usage_outbox` — CZ-11 (rozszerzenie opisu czynności o transkrypcję plików nagrań); `audit_log` — „Dziennik audytu”.

Spot i intro dźwiękowe są projektami `kind='audio'` na tej samej osi czasu (ścieżki wyłącznie `audio`) i tych samych renderach (`service='audio'`). Synteza mowy w trybie zadania zapisuje wynik w `media.renders` (`kind='render'`, `preset='speech'`); synteza synchroniczna (tryb głosowy Nexus AI) nie jest zapisywana.

## 7. Prywatność: usunięcie konta i eksport (kontrakt `docs/architecture/overview.md`, załącznik „Usunięcie konta i eksport danych”, `docs/adr/0013-security-and-gdpr.md`, rozdziały „Usunięcie konta we wszystkich aplikacjach — jedna procedura” i „Eksport danych (art. 15 ust. 3 i art. 20 RODO)”)

`video` jest odbiorcą fazy 1 procedury usunięcia konta prowadzonej przez `nexus-identity` (wiersz `video` w `deletion_consumers`, `phase=1`, `required=true` — `docs/architecture/identity.md`, rozdział „Usunięcie konta — jedna procedura”, `docs/architecture/overview.md`, załącznik „Usunięcie konta i eksport danych”) i uczestnikiem eksportu koordynowanego przez `nexus-identity` (`docs/adr/0013-security-and-gdpr.md`, rozdział „Eksport danych (art. 15 ust. 3 i art. 20 RODO)”). Kod wspólny z `audio` w `nexus_media.privacy`; każda usługa obsługuje wyłącznie swoje wiersze (`kind='video'`, `service='video'`).

| Element kontraktu | `video` |
|---|---|
| Wyzwalacz usunięcia | zdarzenie `identity.account.deleted` (`subject`, `data.deletion_id`, `data.organization_ids`) z szyny, grupa `video.events`; konto jest już zablokowane; idempotencja w `media.privacy_requests` (`id` = `deletion_id`) i `app.processed_events` |
| Kolejność usuwania (dane pochodne — główne) | 1) zadania `nexus-agent` są zatrzymane wcześniej przez `nexus-agent` (`POST /api/agent/v1/internal/accounts/{sub}/stop-runs`) — `video` oznacza otwarte `render_tasks` jako `cancelled` bez wywołań `nexus-agent`; 2) podglądy w pamięci podręcznej usługi; 3) `render_tasks`, `renders`; 4) `clips`, `timelines`, `projects`; 5) `workspace_links`; pliki w `Nexus/Video/` (w tym `.prace/`) usuwa `cloud` jako osobny odbiorca (konto Nextcloud) |
| Potwierdzenie | `POST /api/identity/v1/internal/deletions/{sub}/receipts/video` (`result=deleted`, `counts`) tokenem `nexus-video-service`; konto bez danych — to samo potwierdzenie; błąd — brak potwierdzenia, informacyjne `video.account.purge_failed`, zdarzenie wraca do ponowienia; metryka `nexus_video_account_purges_total{result}`, wpis `account.purged` w `media.audit_log` |
| `audit_log` | po potwierdzeniu wszystkich odbiorców fazy 1 `subject_sub` pseudonimizuje `platforma` (faza 2); `video` nie usuwa wpisów |
| Eksport — wyzwalacz | `identity.account.export_requested` z `video` w `required_parts`, termin `deadline` (72 h) |
| Eksport — część | archiwum ZIP części `video`: `projects/<project_id>/project.json` (metadane), `projects/<project_id>/timeline-v<n>.json` (wszystkie wersje osi czasu, JSON Schema w `schema/timeline-1.json`), `projects/<project_id>/clips.json` (źródła klipów z odnośnikami Cloud, bez kopii plików — pliki są w części `cloud`), `renders.json` (historia renderów: preset, stan, wyniki jako ścieżki Cloud, kredyty); format otwarty JSON + `README.txt` z opisem pól; przesłanie strumieniowe `PUT /api/identity/v1/internal/exports/{export_id}/parts/video` z nagłówkiem `Repr-Digest` |
| Eksport — potwierdzenie | przyjęcie części przez `nexus-identity` (odpowiedź `201` trasy `parts/video`); błąd — ponowienie do terminu, potem część oznaczona w manifeście jako brakująca |
| Kryterium | test kontraktowy `prywatnosc` z pakietu `docs/adr/0013-security-and-gdpr.md` (krok „Dostosowanie 9 usług Premium do kontraktu prywatności”) zielony w CI `nexus-video` (krok „Kontrakt prywatności”); `video` w E2E `repozytorium/testy-e2e/usuniecie-konta.spec.ts` (krok „E2E usunięcia konta i eksportu na całym ekosystemie”) i `eksport.spec.ts` |

## 8. Zależności od innych składników


| Składnik | Co `video` bierze | Interfejs |
|---|---|---|
| `agent-nexus` (`docs/architecture/agent-nexus.md`) | zadania `kind=program` z `steps[]` (najwyżej 8 kroków w szablonach; montaż, animacje, operacje, metadane, podgląd); rezerwacja i rozliczenie kredytów zadań z `billing.service=video`; piaskownica bwrap z jednostką przejściową, oznaczanie pochodzenia wyników, anulowanie `POST /api/agent/v1/tasks/{task_id}/cancel`; zdarzenia `agent.task.*` (w tym `cancelled`) na szynie; lista dozwolona programów `video` z `allowlist/video.yaml` (`max_timeout_s=3600`); ładowanie pakietu `nexus_video_agent_tools` z punktu wejścia `nexus_agent.tools`; zatrzymanie zadań konta w procedurze usunięcia | `POST /api/agent/v1/tasks`, `GET /tasks/{task_id}`, `GET /tasks/{task_id}/events`, `POST /tasks/{task_id}/cancel`; kroki „Rozliczenie” (rozliczenie z `billing.service`), „Zdarzenia `agent.*`” (zdarzenia `agent.task.*`), „Zadania w tle” (zadania, `steps[]`, lista dozwolona), „Rejestr narzędzi z pakietów składników” (pakiety narzędzi) |
| `audio` (`docs/architecture/audio.md`) | lektor (`POST /api/audio/v1/speech/jobs`), segmenty napisów (`POST /api/audio/v1/transcriptions/jobs`, `GET /transcripts/{id}/segments`) | `/api/audio/v1`, zdarzenia `audio.*` |
| `cloud` | pobranie wejść, zapis wyników do `Nexus/Video/`, limit przestrzeni (507 przy braku miejsca) | WebDAV/API `nexus-cloud`, zdarzenie `cloud.file.deleted` |
| `studio` (`docs/architecture/studio.md`) | plansze tytułowe i grafiki z projektów Studio jako klipy (`source=cloud`, plik z `Nexus/Studio/`); katalog biblioteki serwera działów `media` i `ruch` (przejścia `xfade-danaco`, podkłady) — `docs/architecture/studio.md`, decyzja „Biblioteka zasobów serwera: Studio prowadzi jeden katalog wszystkich działów” | wyszukiwanie `GET /api/studio/v1/internal/library/search?dzial=` i `GET …/internal/library/items/{item_id}` (token usługi, zakres `nexus.studio.internal`); krok „Biblioteka” w plan wykonawczy `studio` (poza repozytorium) |
| `workspace` (`docs/architecture/workspace.md`) | sprawdzenie roli członka przestrzeni dla zasobów dołączonych; zdarzenia `workspace.resource.*`, `workspace.workspace.deleted` | `GET /api/workspace/v1/internal/access`; `video` udostępnia `GET /api/video/v1/internal/resources/.../access` dla kroku „Zasoby” w plan wykonawczy `workspace` (poza repozytorium) |
| `home` (`docs/architecture/home.md`) | moduł w powłoce (trasy powłoki BFF, załącznik „Rejestr aplikacji” w `docs/architecture/overview.md`); wpis `video` w `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`) | „Kontekst powłoki i API wewnętrzne powłoki” |
| `docs/adr/0013-security-and-gdpr.md` | magazyn centralny `audit_log`, pakiet `nexus_security.audit`, testy kontraktowe `prywatnosc` | kroki „Pakiet nexus-security / @nexus/security” i „Dostosowanie 9 usług Premium do kontraktu prywatności” |
| `tozsamosc` | tokeny, JWKS, zakres `nexus.video`, oświadczenia planu, klienci `nexus-video-web` i `nexus-video-service`; procedura usunięcia konta i eksport (`docs/architecture/identity.md` A.8) | OIDC; zdarzenia `identity.account.deleted`, `identity.account.export_requested`; trasy `receipts/video` i `parts/video`; wiersz `video` w `deletion_consumers` |
| `platnosci` (`docs/architecture/billing.md`) | cennik kredytów usługi `video` do kosztorysu (rozliczenie prowadzi `nexus-agent` przez rezerwacje) | `GET /api/billing/v1/internal/credit-rates?service=video` |
| `design` (`docs/architecture/design.md`) | komponenty, tokeny, powłoka; pakiety marki (źródła kampanii — patrz decyzja „Źródła kampanii przechodzą do `nexus-video/tests/reference/kampania/`”) | pakiety npm `@nexus/*`; krok „`@nexus/design-shell`” |
| `platforma` (`docs/architecture/platform.md`) | potok, przedsionek, produkcja wewnętrzna, PostgreSQL 5436 (baza `nexus_video` ze schematem `media`) | `deploy/` według części W |
| `memory` (`docs/architecture/memory.md`) | opcjonalne: odnotowanie projektów i wyników w pamięci za zgodą | zdarzenia `video.*` |
| szyna (`docs/adr/0004-shared-data-and-sync.md`) | publikacja i odbiór zdarzeń | Valkey |

## 9. Migracja kodu


| Ścieżka źródłowa (względem kodu Nexusa AI 1.0) | Miejsce docelowe | Rodzaj |
|---|---|---|
| `frontend/src/modules/studio/Montaz.tsx` (`MontazPanel`, `RUCHY`, `KADRY`, `NASTROJE`, `PRZEJSCIA`, `MONTAZ_ACCEPT`) | `nexus-video/apps/web/src/montaz/` | przenieść; `montazPrompt` zastąpić zapisem osi czasu przez API |
| `frontend/src/modules/studio/index.tsx` (część „Nagranie” dla wideo: `trim`, `convert`, `compress`) | `nexus-video/apps/web/src/operacje/` | wydzielić |
| `frontend/src/modules/_tworczy/logic.ts` (`ffmpegTime`, `formatTime`, `parseTime`, `isVideo`) | `nexus-video/packages/media-timeline-ts/` | wydzielić |
| `frontend/src/modules/_tworczy/logic.ts` (`studioPrompt`) | — | wygasić |
| `frontend/src/__tests__/montaz.test.tsx` | `nexus-video/apps/web/src/montaz/__tests__/` | przenieść, dopasować do API |
| semantyka usuniętego `video_compose` (`docs/moduly/tworczy.md`, tabela „Co robi narzędzie”) | `nexus-video/packages/media-core/nexus_media/ffmpeg/` | zbudować od nowa (kodu nie ma w repozytorium; ustalenie „Narzędzia `video_compose`, `audio_compose` i `media_process` zostały usunięte z rejestru 28.09.2026”) |
| `marka/promocja/kampania/zrodla/*` (12 plików, 1825 wierszy) i zależności `marka/promocja/film/zrodla/{silnik.js,film.css,dzwiek.py,zapozyczone/}` | `nexus-video/tests/reference/kampania/` | przenieść jako przypadek testowy (poza gitem — ustalenie „`marka/promocja/` jest poza gitem”; decyzja „Źródła kampanii przechodzą do `nexus-video/tests/reference/kampania/`”) |
| `marka/promocja/kampania/zrodla/nagraj.mjs` (protokół klatek, wątki) | `nexus-video/packages/media-core/nexus_media/frames/` | wydzielić (uogólnić na szablony) |
| `marka/promocja/kampania/zrodla/zbuduj.sh` (loudnorm dwuprzebiegowy, okładka, kodowanie) | `nexus_media/ffmpeg/` (presety, `loudness.py`) | wydzielić; skrypt wygasa |
| `marka/promocja/kampania/wideo/nexus-wiedza-16x9.mp4`, `napisy/nexus-wiedza-16x9.*`, `okladki/nexus-wiedza-16x9.png` | `nexus-video/tests/reference/kampania/wzorce/` (Git LFS) | przenieść jako wzorce testu |
| `backend/nexus/agent/prompt.py` (przepis „Filmik promocyjny…”) | `nexus-video/packages/agent-tools/` — pakiet `nexus_video_agent_tools` (narzędzia `video_project_create`, `video_timeline_put`, `video_render_start`, `video_render_status`; punkt wejścia `nexus_agent.tools`, `docs/architecture/agent-nexus.md`, decyzje „Narzędzia mają właściciela kodu (składnik) i jedno miejsce wykonania (`nexus-agent`)” oraz „Punkty wejścia pakietów: `nexus_agent.tools`, `nexus_agent.modes`, `nexus_agent.routers`”) | wydzielić |
| `docs/moduly/tworczy.md` rozdz. „Studio audio/wideo”, „Montaż” | `nexus-video/docs/` | przenieść z poprawą nieaktualnych odwołań (`montaz.py`, `media-zasoby`) |
| moduł `studio` w Nexus AI (rejestracja w `modules/registry`) | — | wygasić po krokach „Wygaszenie montażu i operacji wideo w Nexus AI” (plan wykonawczy `video` (poza repozytorium)) i „Obserwowalność, `doctor`” (plan wykonawczy `audio` (poza repozytorium)) |

## 10. Obserwowalność


| Metryka (Prometheus, port wewnętrzny) | Typ | Etykiety |
|---|---|---|
| `nexus_video_http_requests_total`, `nexus_video_http_request_duration_seconds` | licznik, histogram | `route`, `method`, `status_class` (`docs/adr/0012-observability.md`, rozstrzygnięcie o etykietach metryk HTTP) |
| `nexus_video_renders_total` | licznik | `kind`, `preset`, `status` |
| `nexus_video_render_start_seconds` | histogram | `kind` |
| `nexus_video_render_duration_seconds` | histogram | `kind`, `preset` |
| `nexus_video_render_output_seconds_total` | licznik | `preset` |
| `nexus_video_credits_charged_total` | licznik | `kind` |
| `nexus_video_outbox_pending` | wskaźnik | `outbox` (`event`) |

SLO: API poza renderem — 99,5% żądań w miesiącu bez 5xx, p95 < 300 ms; render — 99% renderów zakończonych `succeeded` albo błędem użytkownika (nie 5xx), czas oczekiwania w kolejce p95 < 120 s przy wolnej kolejce. Dzienniki JSON z `request_id`, `run_id`, `render_id` (standard `docs/adr/0012-observability.md`).

## 11. Bezpieczeństwo i limity


| Obszar | Ustalenie |
|---|---|
| Dostęp | wyłącznie Premium; zakres `nexus.video`; odczyt Cloud tylko z `nexus.cloud.read` w tokenie użytkownika (bez konta technicznego z dostępem do wszystkich plików) |
| Izolacja | każdy odczyt filtrowany `user_id`/`org_id`; cudzy projekt, klip, render — 404 |
| Wejścia | tylko pliki z Cloud użytkownika i biblioteki `$DANACO_NEXUS_2_MEDIA_DIR`; ścieżki biblioteki walidowane względem `manifest.json` (bez `..`); tekst napisów przez `textfile=` (bez wstrzyknięć do grafu filtrów) |
| Wykonanie | tylko zadania `nexus-agent` w bwrap (`kind=program`); sieć w piaskownicy wyłączona: wpisy `video` w `agent.service_program_allowlist` mają `network=none` (`docs/architecture/agent-nexus.md`, rozdział „`agent.service_program_allowlist`”) — render nie potrzebuje sieci; wyjątek `remotion` (pobiera Chrome Headless Shell) — dlatego wyłączony (decyzja „`remotion` poza usługą do decyzji właściciela”) |
| Operacje nieodwracalne do `audit_log` | tabela `media.audit_log` (model `docs/adr/0013-security-and-gdpr.md`, rozdział „Model wpisu (jeden DDL w 25 repozytoriach, migracja wzorcowa w `nexus-security`)”, `component='video'`, zapis w tej samej transakcji co działanie, `nexus_security.audit`); akcje: `project.deleted` (katalog `docs/adr/0013-security-and-gdpr.md`, rozdział „Katalog działań rejestrowanych (minimum)”, wiersz `studio`, `video`, `ai`), `render.deleted` (katalog `docs/adr/0013-security-and-gdpr.md`, rozdział „Katalog działań rejestrowanych (minimum)”); `asset.deleted_permanently` nie występuje, bo `video` nie usuwa plików Cloud |
| Trasy wewnętrzne | `/api/video/v1/internal/...` tylko w sieci wewnętrznej; `…/resources/…/access` — token usługi z zakresem `nexus.video.internal`, token użytkownika — 401, token usługi bez właściwego zakresu — 403 |
| Izolacja w bazie | RLS na tabelach schematu `media` z `user_id` (`docs/adr/0013-security-and-gdpr.md`, decyzja „RLS PostgreSQL jako druga linia izolacji na każdej tabeli z `sub`”); osobne bazy `nexus_video` i `nexus_audio` z rolami `nexus_video_app` i `nexus_audio_app` — usługa nie ma dostępu do bazy drugiej usługi (`docs/architecture/overview.md`, rozdział „Diagram zależności”) |
| Retencja | katalog roboczy zadania usuwany po zakończeniu (`docs/architecture/agent-nexus.md`); podglądy klatek 24 h; pliki `.prace/` w Cloud usuwane po zakończeniu renderu; projekty do usunięcia przez użytkownika albo w procedurze usunięcia konta (konsument `identity.account.deleted`, rozdział „Prywatność: usunięcie konta i eksport”); po utracie Premium dane tylko do odczytu (`docs/adr/0013-security-and-gdpr.md`, rozdział „Utrata Premium — jedna oś czasu”), eksport działa przez `nexus-identity`; wyniki należą do Cloud |
| Oznaczanie treści AI | wyniki z kroków generatywnych (lektor syntetyczny, muzyka generowana) dziedziczą znacznik pochodzenia (`pochodzenie.oznacz`, `docs/architecture/agent-nexus.md`); render z samych materiałów użytkownika nie jest oznaczany |
| Licencje materiałów | podkład z `incompetech-kevin-macleod` wymaga wskazania autora — `outputs[].attribution` i komunikat w interfejsie |

| Limit (techniczny, `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”) | Personal Premium | Professional, Business, Ultra AI |
|---|---|---|
| długość filmu z montażu (`ffmpeg`) | 10 min | 20 min |
| długość animacji z HTML/Chrome (render klatkowy, ok. 5 kl./s na 6 wątkach — ustalenie „Kampania (`marka/promocja/kampania`) to render deterministyczny”) | 60 s przy 60 kl./s, 120 s przy 30 kl./s | jak wyżej |
| rozdzielczość | do 1920×1080 (4K — etap 2) | jak wyżej |
| klipów w projekcie | 200 | 400 |
| rozmiar pliku wejściowego | 2 GB | 4 GB |
| suma wyników jednego renderu | 1,5 GB (granica `run_program`; ustalenie „`run_program`: limit czasu 10–3600 s (domyślnie 600), wyniki do 1,5 GB i 40 plików”) | jak wyżej |
| czas jednego zadania | 3600 s (`limits.timeout_s` ≤ `max_timeout_s` wpisu `video`, `docs/architecture/agent-nexus.md`, rozdziały „`JobRequest` i `JobSpec` (wiele kroków programów)” oraz „`agent.service_program_allowlist`”); krok ≤ 3600 s (`limit_s`), najwyżej 8 kroków | jak wyżej |
| renderów naraz | bez limitu — każdy render startuje od razu, bez kolejki; pracę ogranicza zakres kredytów (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”, `docs/architecture/agent-nexus.md`, rozdział „Start bez kolejki i pojemność serwera (decyzja właściciela 04.10.2026)”) | jak wyżej |

Kredyty — jedno źródło rozliczenia: **`nexus-agent`**. `video` liczy kosztorys (`renders:estimate`) z cennika `nexus-billing` (`units.output_s` i klasa `montaż`, `html`, `operacja`) i przekazuje go w `POST /api/agent/v1/tasks` jako `billing {service:"video", estimate_credits, units}` (`docs/architecture/agent-nexus.md`, rozdział „`JobRequest` i `JobSpec` (wiele kroków programów)”, krok „Rozliczenie” w plan wykonawczy `agent-nexus` (poza repozytorium)); `nexus-agent` rezerwuje kredyty (`POST /api/billing/v1/internal/credit-reservations` z `service="video"`), po zadaniu raportuje zużycie (`machine_seconds` + `units`, klucz idempotencji `<task_id>`), a kwota trafia do `video` w `agent.task.completed` i do `media.renders.credits_charged`. Brak rezerwacji — 402 `brak-kredytow` przekazany użytkownikowi bez zmian (`docs/architecture/agent-nexus.md`, decyzja „Brak kredytów — `402 brak-kredytow` obok `402 wymagany-premium`”). Błąd w trakcie renderu (także po stronie serwera) — naliczane jest zużycie do chwili błędu (sekundy programów wykonanych kroków), reszta rezerwacji zwolniona (`docs/architecture/agent-nexus.md`, rozdział „Raportowanie zużycia kredytów do `nexus-billing`”, decyzja właściciela 04.10.2026). `video` nie wysyła własnych raportów zużycia (decyzja „brak raportowania zużycia przez video”).

## 12. Bezpieczeństwo i dane osobowe — wymagania `docs/adr/0013-security-and-gdpr.md` dla składnika

Wymagania z opracowania „Bezpieczeństwo i RODO ekosystemu Nexus” (`docs/adr/0013-security-and-gdpr.md`), odfiltrowane do wierszy dotyczących składnika. Zasady wspólne dla wszystkich usług (izolacja kont, `audit_log`, retencja, procedura usunięcia konta i eksportu) — `docs/architecture/overview.md`, załącznik „Usunięcie konta i eksport danych”, i `docs/adr/0013-security-and-gdpr.md`.

### 12.1 Granice zaufania ekosystemu (`docs/adr/0013-security-and-gdpr.md`, rozdział „Granice zaufania”)

| Nr | Granica | Strona mniej zaufana — bardziej zaufana | Kanał |
|---|---|---|---|
| Granica 16 | materiał osoby trzeciej — usługi twórcze | próbka głosu i oświadczenie użytkownika o zgodzie osoby nagranej (pole wyboru), zdjęcia twarzy — `audio`, `studio`, `video` | `POST /api/audio/v1/voices/clones`, renderowanie w kolejce `nexus-agent` (`docs/architecture/audio.md`, decyzja „Klony głosu tylko z rekordem zgody `media.voice_consents`”) |

### 12.2 Model zagrożeń STRIDE (`docs/adr/0013-security-and-gdpr.md`, rozdział „Model zagrożeń STRIDE”)

| Nr | Granica | S/T/R/I/D/E | Zagrożenie | Przeciwdziałanie | Składnik odpowiedzialny | Sprawdzenie | Audyt |
|---|---|---|---|---|---|---|---|
| 59 | wagi modeli i zasoby z licencjami — wynik klienta (granica zaufania, `docs/adr/0013-security-and-gdpr.md`) | T | użycie w płatnej usłudze wag o licencji niekomercyjnej (FLUX.1 Kontext [dev], `bria-rmbg` w `rembg`, `lektor-omnivoice`) albo programu wymagającego licencji (Remotion) | rejestr `modele.yaml` w `nexus-agent` (plik wag, licencja, `commercial_ok`, źródło karty); kontrola rejestru szablonów odrzuca szablon usługi Premium odwołujący się do pliku wag lub programu bez `commercial_ok=true`; przegląd licencji przy każdym nowym pliku wag | `agent-nexus` (rejestr), `studio`, `video`, `audio` | `sprawdz-licencje-modeli.py` w kontroli jakości `nexus-agent`: szablon z `flux-kontext` — kod ≠ 0; wszystkie szablony `studio.*`, `video.*`, `audio.*` — wagi z `commercial_ok=true` | — (`docs/architecture/studio.md` ryzyka, `docs/architecture/video.md`, decyzja „remotion poza usługą”) |
| 60 | wagi modeli i zasoby z licencjami — wynik klienta (granica zaufania, `docs/adr/0013-security-and-gdpr.md`) | R | treść wygenerowana przez AI bez oznaczenia (AI Act art. 50 ust. 2, stosowany od 2.08.2026) i deepfake bez ujawnienia (art. 50 ust. 4) | każdy wynik kroku generatywnego oznaczany w kolejce `nexus-agent` (`pochodzenie.oznacz`): IPTC `DigitalSourceType=trainedAlgorithmicMedia` (obraz, wideo), znacznik w metadanych audio; etap 2 — manifest C2PA (decyzja 20, certyfikat); render wyłącznie z materiałów użytkownika bez oznaczenia; regulamin nakłada na użytkownika obowiązek ujawnienia deepfake | `agent-nexus`, `studio`, `video`, `audio` | test na każdym szablonie generatywnym: `exiftool -XMP-iptcExt:DigitalSourceType` = `…/trainedAlgorithmicMedia`; dla audio `ffprobe -show_format` zawiera znacznik pochodzenia | — (`docs/architecture/studio.md` fakty wyjściowe, `docs/architecture/video.md`, ustalenie „`run_program`: limit czasu 10–3600 s (domyślnie 600), wyniki do 1,5 GB i 40 plików”) |
| 61 | wagi modeli i zasoby z licencjami — wynik klienta (granica zaufania, `docs/adr/0013-security-and-gdpr.md`) | I | zasoby z licencją wymagającą podpisu autora lub niekomercyjne trafiają do materiału klienta bez informacji | filtr `license=commercial` domyślnie, pole `license` w `studio.assets`, plik `.licencja.txt` przy imporcie, `outputs[].attribution` dla muzyki CC BY | `studio`, `audio`, `video` | test: wynik z utworem `incompetech-kevin-macleod` ma `attribution_required=true` i komunikat w interfejsie | — |

### 12.3 Katalog działań rejestrowanych (minimum) (`docs/adr/0013-security-and-gdpr.md`, rozdział „Katalog działań rejestrowanych (minimum)”)

| Składnik | `action` |
|---|---|
| `studio`, `video`, `ai` | `asset.deleted_permanently`, `project.deleted`, `account.purged`; w `video` także `render.deleted` |

### 12.4 Retencja danych na składnik (`docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych”)

| Składnik | Dane | Okres | Mechanizm / podstawa |
|---|---|---|---|
| `studio`, `video`, `audio` | wyniki (w Cloud `Nexus/<Usługa>/`) | jak pliki Cloud; pliki pośrednie renderów usuwane po zadaniu | — |
| `video`, `audio` | podglądy klatek; katalog roboczy zadania | 24 h; usuwany po zakończeniu | `docs/architecture/video.md` |

### 12.5 Utrata Premium — jedna oś czasu dla wszystkich usług Premium (`docs/adr/0013-security-and-gdpr.md`, rozdział „Utrata Premium — jedna oś czasu”)

| Dzień | Stan | Powiadomienie (`docs/adr/0007-notifications.md`) | Dotyczy |
|---|---|---|---|
| 0 | dane tylko do odczytu, eksport i usuwanie dostępne; przetwarzanie zatrzymane (indeksowanie, automatyzacje `paused`/`plan_inactive`, przebiegi odrzucane 402); publikacje Builder wycofane po karencji z `docs/adr/0014-pricing-and-funnel.md`, instancje `suspended` | e-mail i centrum powiadomień: termin usunięcia, odnośnik do eksportu | `memory`, `agents`, `agent-nexus`, `builder`, `workspace`, `studio`, `video`, `audio`, `ai` |

### 12.6 Kontrakt prywatności — trasy i zdarzenia na składnik (`docs/adr/0013-security-and-gdpr.md`, rozdział „Co usuwa każdy odbiorca”)

| Składnik | Odbiorca usunięcia | Usuwa | Zatrzymanie przebiegów | Część eksportu (zawartość, formaty) | Trasa użytkownika w opracowaniu (zostaje) | Potwierdzenie informacyjne |
|---|---|---|---|---|---|---|
| `video` | faza 1 | `media.*` z `service='video'` (projekty, osie czasu, rendery) | — | projekty i osie czasu JSON | — | metryka `nexus_video_account_purges_total`, przy błędzie `video.account.purge_failed` |

### 12.7 Obowiązek informacyjny o dostawcy modelu w Premium (`docs/adr/0013-security-and-gdpr.md`, rozdział „Obowiązek informacyjny o dostawcy modelu (Premium)”)

| Nr | Wymaganie | Miejsce | Składnik |
|---|---|---|---|
| 10 | Wyniki generowane przez AI (obraz, wideo, lektor, muzyka): oznaczenie w interfejsie przy pobraniu i informacja o znaczniku w metadanych (AI Act art. 50 ust. 2); dla klonu głosu i wideo z wizerunkiem — przypomnienie o obowiązku ujawnienia deepfake (art. 50 ust. 4) | widoki wyników `studio`, `video`, `audio` | `studio`, `video`, `audio` |

### 12.8 Rejestr czynności — nowy układ (`docs/adr/0013-security-and-gdpr.md`, rozdział „Rejestr czynności”)

| Czynność (dziś) | Nowa czynność | Składnik | Zmiana |
|---|---|---|---|
| CZ-14 wizerunek | Przetwarzanie wizerunku w usługach twórczych | `studio`, `video` (+ `photos` przy grupowaniu twarzy, wyłączonym do rozstrzygnięcia sprawy „wizerunek, modele twarzy” w `docs/adr/0013-security-and-gdpr.md`) | sprawa „wizerunek, modele twarzy” nadal otwarta; głos przeniesiony do osobnej czynności CZ-18 (inna kategoria danych, inna podstawa i inne zabezpieczenia) |
| — | **nowe CZ-20**: Generowanie treści AI z oznaczeniem pochodzenia | `studio`, `video`, `audio`, `agent-nexus` | dane wejściowe użytkownika (opisy, materiały), metadane pochodzenia w wynikach; bez danych osobowych w metadanych (`--disable-image-metadata`, usuwanie EXIF/GPS przy eksporcie) |

### 12.9 Naprawy z audytu 06 przypisane do składników (`docs/adr/0013-security-and-gdpr.md`, rozdział „Naprawy z audytu 06”)

| Audyt | Błąd (skrót) | Waga po weryf. | Składnik docelowy | Kryterium ukończenia w składniku (maszynowe) |
|---|---|---|---|---|
| `06/§4.17` | limit zadań twórczych blokuje wszystkich | NISKI | `agent-nexus`, `studio`, `video`, `audio` | brak limitu „zadań naraz” (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”); test: 50 równoczesnych zadań konta A i nowe zadanie konta B — wszystkie startują ≤ 1 s |

## 13. Obserwowalność — standard `docs/adr/0012-observability.md` dla składnika

Wymagania z opracowania „Obserwowalność ekosystemu Nexus” (`docs/adr/0012-observability.md`), odfiltrowane do wierszy dotyczących składnika; porty metryk według rozdziału „Umiejscowienie w infrastrukturze ekosystemu”, punkty gotowości `/health/live` i `/health/ready` (`docs/architecture/overview.md` rozdz. 3.1.8).

### 13.1 Rejestr składników, procesów, typów i portów metryk (`docs/adr/0012-observability.md`, rozdział „Rejestr składników, procesów, typów i portów metryk”)

| `n` | Id | Repozytorium | Prefiks metryk | Procesy (jednostka) — typ — port metryk produkcji | Pulpit |
|---|---|---|---|---|---|
| 23 | `video` | `nexus-video` | `nexus_video_` | `danaco-nexus-video` — API + zdarzenia (`event_outbox` w procesie API) — 9431; rendery jako zadania `nexus-agent` | Video |

### 13.2 Metryki procesów usług Premium (zgodność z opracowaniami `docs/architecture/ai.md`–`docs/architecture/video.md`) (`docs/adr/0012-observability.md`, rozdział „Metryki procesów usług Premium (zgodność z architekturami usług Premium)”)

| Składnik | Proces — port | Metryki własne z opracowania (zachowane) | Dopisane przez standard obserwowalności (opracowanie „Obserwowalność ekosystemu Nexus”, `docs/adr/0012-observability.md`) | Zmiana w opracowaniu |
|---|---|---|---|---|
| `video` | API + `event_outbox` — 9431 | `renders_total{kind,preset,status}`, `render_start_seconds{kind}`, `render_duration_seconds{kind,preset}`, `render_output_seconds_total{preset}`, `credits_charged_total{kind}`, `outbox_pending{outbox}` | zestaw zdarzenia (`outbox_oldest_age_seconds{outbox}`, `events_published_total{type}`) | `docs/architecture/video.md`: `status` — `status_class` w metrykach HTTP |

### 13.3 SLO (`docs/adr/0012-observability.md`, rozdział „SLO”)

| Usługa | Wskaźnik (SLI) | Cel | Budżet błędów (30 dni) | Źródło metryki |
|---|---|---|---|---|
| API usług Premium (`ai`, `memory`, `workspace`, `builder`, `studio`, `video`, `audio`, `agents`, API `nexus-agent`) | odsetek odpowiedzi nie-5xx | 99,5% | 3 h 36 min | `nexus_<x>_http_requests_total` |

## 14. Uzgodnienia z innymi dokumentami

| Nr | Brak wskazany przez weryfikatora | Rozstrzygnięcie w tym opracowaniu | Miejsce w pliku | Wymaganie do innego zadania |
|---|---|---|---|---|
| Rozstrzygnięcie 1 | Rodzaje `media.render`, `media.probe`, `media.preview`, `media.operation`, `audio.speech`, `audio.transcribe` i wielokrokowy `JobSpec` nie istnieją w kontrakcie `docs/architecture/agent-nexus.md` (`kind` = `agent_run`, `program`, `tool`, `vm_session`) | Nazwy `media.*`/`audio.*` są etykietą `job_type` zadania w `nexus-agent` (`docs/architecture/agent-nexus.md`, rozdział „Rodzaje zadań — zamknięta lista `kind` (rozstrzygnięcie dla wszystkich usług)”) i wewnętrznym typem pracy `media.renders.job_type` w schemacie `media`; nie są wartościami `kind`. Do `nexus-agent` idą tylko `kind=program` (`JobSpec` z `steps[]`, 1–20 kroków, `docs/architecture/agent-nexus.md`, rozdział „`JobRequest` i `JobSpec` (wiele kroków programów)”, krok „Zadania w tle”) i `kind=tool` (narzędzie `transcribe_audio` z pakietu `nexus_audio_agent_tools`, `docs/architecture/agent-nexus.md` tabela narzędzi poz. 57). Najdłuższy szablon `docs/architecture/video.md` ma 4 kroki (uzgodnienie „Liczba kroków `steps[]` zadania wielokrokowego”), więc limit kontraktu wystarcza | „Wykonanie renderu: zadania `nexus-agent`” (video), „Wykonanie: operacje i programy serwera” (audio), decyzje „Typy `media.render`, `media.probe`, `media.preview`, `media.operation`, `audio.speech`, `audio.transcribe`, `audio.music`, `audio.composition` są etykietą `job_type` zadania” oraz „Limit kroków zadania wielokrokowego w kontrakcie `nexus-agent`: 1–20” | brak — spełnione w kroku „Zadania w tle” |
| Rozstrzygnięcie 2 | Limit 4 h transkrypcji wobec limitu 3600 s w `docs/architecture/agent-nexus.md` | Spełnione w `docs/architecture/agent-nexus.md` (rozdziały „`JobRequest` i `JobSpec` (wiele kroków programów)” i „`agent.service_program_allowlist`”, decyzja „Limit czasu zadania do 14 400 s wyłącznie dla wpisów listy dozwolonej”): pole `limits.timeout_s` (suma czasu kroków) ≤ `max_timeout_s` wpisu listy dozwolonej; `audio`/`python-mowa`, `audio`/`whisperx` i `kind=tool` `transcribe_audio` mają `max_timeout_s=14400`, pozostałe 3600; `limit_s` jest limitem jednego kroku (10–3600). Nazwy pól w tym opracowaniu zmienione na `limits.timeout_s` i `max_timeout_s` | krok „Transkrypcja plików w kolejce”, ryzyka audio, decyzja „Transkrypcja plików do 3 h nagrania z limitem zadania 4 h” | brak — spełnione w kroku „Zadania w tle” |
| Rozstrzygnięcie 3 | Nazwy zdarzeń i identyfikatora zadania `nexus-agent` oraz droga anulowania | Odbierane `agent.task.completed`, `agent.task.failed`, `agent.task.cancelled` z szyny (`docs/architecture/agent-nexus.md`, rozdział „Zdarzenia na szynie — `agent.*`”; `cancelled` na szynie publikuje krok „Zdarzenia `agent.*`”); kolumna `task_id uuid` w tabeli `media.render_tasks`; anulowanie: `POST /api/agent/v1/tasks/{task_id}/cancel` dla każdego zadania renderu w toku | zdarzenia video/audio, model danych, trasa `/renders/{render_id}/cancel` | brak — spełnione w kroku „Zdarzenia `agent.*`” |
| Rozstrzygnięcie 4 | Podwójne rozliczanie trybu głosowego | Jedno źródło zużycia głosu to **`nexus-audio`** (`docs/architecture/ai.md`, decyzja „Głos: klient woła `nexus-audio` przez proxy BFF `nexus-ai`”): trasy synchroniczne `POST /api/audio/v1/transcriptions` i `POST /api/audio/v1/speech`, wołane przez proxy BFF `nexus-ai` (`/api/ai/v1/voice/*`) z nagłówkami `X-Run-Id`, `X-Conversation-Id`, zapisują zużycie (`units.audio_s`, `units.chars`, `service="audio"`) w `media.usage_outbox` i raportują je do `nexus-billing`; `nexus-ai` nie prowadzi sesji głosowych i nie publikuje zdarzeń o nich. Prace zadaniowe `video`/`audio` rozlicza `nexus-agent` przez rezerwację przy `POST /tasks` z `billing.service` = `video`/`audio` (`docs/architecture/agent-nexus.md`, rozdział „`JobRequest` i `JobSpec` (wiele kroków programów)”, krok „Rozliczenie”). Te dwie drogi nie pokrywają się: tryb głosowy nie tworzy zadań, zadania nie przechodzą przez trasy synchroniczne | „Kredyty” w obu architekturach, kroki „Kredyty i limity” (audio i video), decyzje „Rozliczenie trybu głosowego i dyktowania wyłącznie w `nexus-audio`” oraz „`video` nie raportuje zużycia” | brak — `billing.service` spełnione w kroku „Rozliczenie” |
| Rozstrzygnięcie 5 | Ścieżki tras synchronicznych audio | Przyjęte ścieżki `docs/architecture/ai.md`: `POST /api/audio/v1/transcriptions` (multipart, ≤ 25 MB), `POST /api/audio/v1/speech` (`text` ≤ 1200 znaków, `voice`, `speed`), `GET /api/audio/v1/voices`, `GET /api/audio/v1/config`; przeglądarka (`VoiceMode.tsx`, `useDyktowanie.ts`) woła je przez proxy BFF `nexus-ai` (`/api/ai/v1/voice/*`, token z wymiany RFC 8693 z `audience=nexus-audio`), klienci natywni — bezpośrednio tokenem z zakresem `nexus.audio` | REST audio, krok „API synchroniczne dla trybu głosowego i dyktowania”, decyzja „Trasy synchroniczne `audio`” | brak (zgodne z `docs/architecture/ai.md`, decyzja „Głos: klient woła `nexus-audio` przez proxy BFF `nexus-ai`”) |
| Rozstrzygnięcie 6 | Miejsce preferencji `glos` | Przyjęte **ustawienia aplikacji `ai` w Nexus Home** (`nexus_home.app_settings`, schemat `nexus-ai/contracts/app-settings/ai.json`, pola `voice`, `speech_speed`; `docs/architecture/home.md`, rozdział „Model danych”, `docs/architecture/ai.md`, decyzja „Ustawienia rozmowy głosowej jako ustawienie aplikacji `ai`”): ustawienie nie wygasa razem z pamięcią po utracie Premium. Tryb głosowy Nexus AI przekazuje `voice` w każdym `/speech`; bez `voice` usługa używa głosu domyślnego `piper:pl_PL-gosia-medium`. BFF modułu `nexus-audio/web` czyta wartość początkową wyboru głosu trasą wewnętrzną `GET /api/home/v1/internal/accounts/{sub}/apps/ai/settings` tokenem `nexus-audio-service` (wyjątek od zasady „tylko własne `app_id`” wpisany w `docs/architecture/home.md`). Migrację `glos` wykonuje krok „Przekazanie danych do migracji” (plan wykonawczy `ai` (poza repozytorium)) z tabelą `legacy_ids` z `GET /api/audio/v1/voices`; `memory.preferences` nie przechowuje głosu | model danych audio, dane do migracji audio, krok „Wsparcie przełączenia trybu głosowego i dyktowania Nexus AI”, decyzja „Głos wybrany przez użytkownika” | brak (zgodne z `docs/architecture/memory.md`, ustalenie „preferencja głosu w audio”, i `docs/architecture/ai.md`, wymaganie „ustawienia rozmowy głosowej jako ustawienie aplikacji `ai`”) |
| Rozstrzygnięcie 7 | Właściciel biblioteki zasobów serwera (`docs/architecture/studio.md`, decyzja „Biblioteka zasobów serwera: Studio prowadzi jeden katalog wszystkich działów”) | **Przyjęta decyzja `docs/architecture/studio.md` „Biblioteka zasobów serwera: Studio prowadzi jeden katalog wszystkich działów”**: katalog działów `media` i `ruch` prowadzi `nexus-studio` (`GET /api/studio/v1/internal/library/search?dzial=`); `video` i `audio` nie mają własnego kodu katalogu, tylko zapisują w osi czasu odwołanie `library_item_id` i sprawdzają je przy planowaniu przez Studio | REST video `/library/transitions`, REST audio `/library/music`, migracja kodu, decyzja „Przyjęta decyzja `docs/architecture/studio.md`: katalog biblioteki serwera prowadzi `nexus-studio`” | brak — trasy `/api/studio/v1/internal/library/*` w `docs/architecture/studio.md` (uzgodnienie „katalog wszystkich działów biblioteki serwera prowadzi Studio”, krok „Biblioteka”) |
| Rozstrzygnięcie 8 | Wymagania prywatności dla klonów głosu (decyzja „Klony głosu tylko z rekordem zgody `media.voice_consents`”) | `docs/adr/0013-security-and-gdpr.md`, rozdział „Klony głosu (`audio`, CZ-18)” (wymagania 1–10), czynność CZ-18 w `rejestr-czynnosci.yaml`, retencja z rozdziału „Retencja danych” (rekord zgody: czas istnienia klonu + 3 lata od cofnięcia), DPIA `nexus-home/docs/zgodnosc/dpia/klony-glosu.md`, krok „wymagania klonów głosu”. Krok „Klony głosu za zgodą” zależy blokująco od kroku „wymagania klonów głosu”; dowód zgody jest rekordem `media.voice_consents` (niezmienny poza `revoked_at`, wersja zaakceptowanego regulaminu i treść oświadczenia z pola wyboru), nie wpisem rejestru zgód `nexus-home` | krok „Klony głosu za zgodą”, bezpieczeństwo audio, decyzja „Klony głosu za flagą do zakończenia kroku „wymagania klonów głosu” i zatwierdzenia DPIA klonów” | brak — spełnione w `docs/adr/0013-security-and-gdpr.md` |
| Rozstrzygnięcie 9 | Kontrakt prywatności dla `video` i `audio` | Według `docs/architecture/overview.md`, załącznik „Usunięcie konta i eksport danych”, i `docs/adr/0013-security-and-gdpr.md`, rozdziały „Usunięcie konta we wszystkich aplikacjach — jedna procedura” i „Eksport danych (art. 15 ust. 3 i art. 20 RODO)”: jedynym wyzwalaczem usunięcia danych jest zdarzenie `identity.account.deleted` z szyny (grupy `video.events`, `audio.events`); potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/{video,audio}`; obie usługi są odbiorcami fazy 1 w `deletion_consumers` (`docs/architecture/identity.md`, rozdział „Usunięcie konta — jedna procedura”). Eksport: konsument `identity.account.export_requested`, część `PUT /api/identity/v1/internal/exports/{export_id}/parts/{video,audio}` (ZIP, `Repr-Digest`, 72 h); `media.audit_log` według `docs/adr/0013-security-and-gdpr.md`, rozdział „Model wpisu (jeden DDL w 25 repozytoriach, migracja wzorcowa w `nexus-security`)” | „Prywatność: usunięcie konta i eksport” (obie architektury), kroki „Kontrakt prywatności” (video i audio) | brak — `render.deleted` (`video`) i `project.deleted` (`audio`) w katalogu `docs/adr/0013-security-and-gdpr.md`, rozdział „Katalog działań rejestrowanych (minimum)” |
| Rozstrzygnięcie 10 | Trasy dostępu do zasobu dla `docs/architecture/workspace.md` i zdarzenia usunięcia | `GET /api/video/v1/internal/resources/{resource_type}/{resource_id}/access?user_id=` (`resource_type` = `project`, `render`) i `GET /api/audio/v1/internal/resources/{resource_type}/{resource_id}/access?user_id=` (`project`, `transcript`) — 200 `{title}` albo 404; zdarzenia `video.project.deleted`, `video.render.deleted`, `audio.project.deleted`, `audio.transcript.deleted` z polami `resource_type`, `resource_id` (wyszukiwanie odwrotne w `workspace_resources`); dostęp członków przestrzeni przez `media.workspace_links` i `GET /api/workspace/v1/internal/access` | trasy wewnętrzne, zdarzenia, model danych, kroki „Dostęp z przestrzeni Workspace” (video i audio) | brak (zgodne z `docs/architecture/workspace.md`) |
| Rozstrzygnięcie 11 | Zależność `nexus-audio` od artefaktu `nexus-video` (decyzje „Wspólna biblioteka osi czasu i renderu” oraz „Schemat `media` ma jedną definicję, lecz dwie instancje”) bez kontroli w budowie głównej | Kryterium kontroli jakości budowy głównej: wersja `nexus-media-core` przypięta w manifestach artefaktów `nexus-video` i `nexus-audio` identyczna, a wymagana wersja schematu `media` przez `nexus-audio` ≤ wersji schematu migrowanej przez `nexus-video`; obie wersje składników czytane z `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`) | „Wydanie (video)”, „Wydanie (audio)”, kroki „Obserwowalność” (video) i „Obserwowalność, `doctor`” (audio), wkład do planu głównego | `platforma` (`docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”, W-R11-1) |
| Rozstrzygnięcie 12 | Punkt wejścia pakietów narzędzi `nexus.agent_tools` niezgodny z `docs/architecture/agent-nexus.md` | Przyjęte `docs/architecture/agent-nexus.md`, decyzje „Narzędzia mają właściciela kodu (składnik) i jedno miejsce wykonania (`nexus-agent`)” oraz „Punkty wejścia pakietów: `nexus_agent.tools`, `nexus_agent.modes`, `nexus_agent.routers`”: grupa punktów wejścia **`nexus_agent.tools`** (przestrzeń nazw pakietu czytającego grupę); pakiety `nexus_video_agent_tools` i `nexus_audio_agent_tools` deklarują `[project.entry-points."nexus_agent.tools"]` w `pyproject.toml`; `nexus.agent_tools` nie występuje | repozytoria video i audio, migracja kodu, kroki „Narzędzia Agenta Nexus dla video” i „Narzędzia Agenta Nexus” (audio), wkład do planu głównego | brak |
| Rozstrzygnięcie 13 | Nazwy jednostek bez prefiksu `danaco-` (`docs/adr/0012-observability.md`, rozdział „Stan ujednolicenia architektur składników”, R5) | Jednostki według wzorca `danaco-nexus-<repo>-<proces>`: **`video`** (port metryk 9431) i **`audio`** (port metryk 9441), na przedsionku z przyrostkiem `-przedsionek`; jednostki kontroli `video-kontrola`/`.timer` i `audio-kontrola`/`.timer` (`docs/adr/0012-observability.md`) z `OnFailure=danaco-powiadom@%n.service` | repozytoria (`deploy/`), wydania, ryzyka audio, kroki „Obserwowalność” (video) i „Obserwowalność, `doctor`” (audio) | brak |
| Rozstrzygnięcie 14 | Brak wskazania przypięcia wersji w budowie głównej | Wydanie aplikacji `nexus-ai` (z modułami `video` i `audio`) kończy się zmianą wpisu aplikacji w **`components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`)** (nazwa wspólna dla wszystkich składników — `docs/architecture/overview.md`, `docs/architecture/workspace.md`, decyzja „Plik przypiętych wersji składników: `components.lock.json`”; format pliku ustala `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”); kontrola zgodności z uzgodnienia „Zależność `nexus-audio` od artefaktu `nexus-video` bez kontroli w budowie głównej” czyta wersje z tego pliku | „Wydanie (video)”, „Wydanie (audio)”, kroki „Obserwowalność” (video) i „Obserwowalność, `doctor`” (audio) | brak |
| Rozstrzygnięcie 15 | Liczba kroków `steps[]` zadania wielokrokowego | Kontrakt `nexus-agent` dopuszcza 1–20 kroków (`docs/architecture/agent-nexus.md`, rozdział „`JobRequest` i `JobSpec` (wiele kroków programów)”); szablony `nexus_media` mają najwyżej **8 kroków**. Sprawdzenie szablonów: animacja HTML `node` — `ffmpeg` — `MP4Box` (3), `manim` — `ffmpeg` (2), Lottie `anim-klatki` — `ffmpeg` (2), montaż z szybkim startem `ffmpeg` — `MP4Box` (2), spot `ffmpeg` (pomiar `loudnorm`) — `ffmpeg` (miks) — `ffmpeg-normalize` (3), piosenka `acestep-ace-lm` — `acestep-ace-synth` — `ffmpeg-normalize` (3), wariant z kontrolą jakości (+ `ffprobe`) — najwyżej 4. Walidacja szablonu w `nexus_media` odrzuca plan > 8 kroków przed zleceniem (`422`, kod `too_many_steps`) | „Wykonanie renderu”, „Wykonanie: operacje”, krok „Szablony animacji”, decyzja „Limit kroków zadania wielokrokowego w kontrakcie `nexus-agent`: 1–20” | brak |
| Rozstrzygnięcie 16 | Retencja i los rekordu zgody na klon przy usunięciu konta | Według `docs/adr/0013-security-and-gdpr.md`, rozdziały „Retencja danych”, „Usunięcie konta we wszystkich aplikacjach — jedna procedura” i „Klony głosu (`audio`, CZ-18)”: usunięcie konta w `audio` usuwa klony (`media.voices` `kind='clone'`) i próbki, a **rekordy `media.voice_consents` zostają** (bez próbki), pseudonimizowane przez `platforma` w fazie 2; retencja rekordu: czas istnienia klonu + 3 lata od cofnięcia, usuwa rola `nexus_audio_maintenance` | model danych, prywatność audio, kroki „Klony głosu za zgodą” i „Kontrakt prywatności” (audio) | brak |

## 15. Rejestr decyzji

| Nr | Decyzja | Uzasadnienie | Odstępstwo od kontraktu `docs/architecture/overview.md` |
|---|---|---|---|
| Wspólna biblioteka osi czasu i renderu | Wspólna biblioteka osi czasu i renderu powstaje jako pakiet `packages/media-core` (Python `nexus_media`) i `packages/media-timeline-ts` (npm `@nexus/media-timeline`) **w repozytorium `nexus-video`**, wydawany jako wheel/paczka do produkcji wewnętrznej; `nexus-audio` przypina wersję. Bez nowego repozytorium. | `video` jest szerszym konsumentem (ścieżki obrazu, tekstu i dźwięku), `audio` korzysta z podzbioru (ścieżki dźwięku, napisy); jeden graf `ffmpeg` dla miksu lektora z podkładem w filmie i w spocie | brak |
| Jeden schemat media w dwóch bazach | Schemat `media` ma jedną definicję (pakiet `nexus_media`, migracje Alembic), lecz dwie instancje: w bazie `nexus_video` i w bazie `nexus_audio` (zasada „baza na składnik”, `docs/architecture/overview.md` ADR 4); każda usługa migruje własną bazę przy swoim wydaniu; migracje wyłącznie wstecznie zgodne. Zgodność obu składników pilnuje kryterium kontroli jakości budowy głównej (W-R11-1; opracowanie „Potok repozytoriów i wydań”, `docs/adr/0011-repository-and-release-pipeline.md`): identyczna wersja `nexus-media-core` w `artifact.json` obu artefaktów i `media_schema_required` ≤ `media_schema_head`. | jeden kod tabel (`projects`, `timelines`, `renders`) bez dzielenia bazy między usługami; konto i rola usługi nie sięgają do danych drugiej usługi; Nexus AI nie ma narzędzia migracji (ustalenie „Schemat bazy Nexus AI powstaje przez `create_all` i dopisywanie kolumn `ALTER TABLE`”) — Alembic to nowa zależność do potwierdzenia przez `platforma` (`docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”) | brak |
| Montaż bez modelu | Montaż z interfejsu idzie bez modelu: oś czasu — plan — zadania `nexus-agent`. Agent Nexus tylko układa oś czasu przez narzędzia `video_*`. | dziś montaż przechodzi przez rozmowę z agentem, a narzędzie `video_compose` usunięto (ustalenia „Oba tryby nie mają własnego API” i „Narzędzia `video_compose`, `audio_compose` i `media_process` zostały usunięte z rejestru 28.09.2026”) — wynik zależy od improwizacji modelu; render deterministyczny jest powtarzalny, tańszy i testowalny | brak |
| Spot i intro na osi czasu | Spot i intro (`audio`) są projektami `kind='audio'` na tej samej osi czasu i w tych samych renderach. | jeden model danych i jeden graf miksu zamiast dwóch | brak |
| Źródła kampanii w testach | Źródła kampanii (`marka/promocja/kampania/zrodla`, zależności z `film/zrodla`) przechodzą do `nexus-video/tests/reference/kampania/`, wzorce wyników do Git LFS. Wymaga zgody właściciela `design` (przejmuje `marka/`). | źródła są poza gitem i bez kopii (ustalenie „`marka/promocja/` jest poza gitem”); przypadek testowy musi być w repozytorium, które go uruchamia | brak; uzgodnienie z `design` w kroku „Render referencyjny kampanii” |
| Remotion poza usługą | `remotion` poza usługą do decyzji właściciela (licencja dla firm > 3 osób według opisu programu; pierwszy render pobiera Chrome Headless Shell z sieci). Szablony HTML przez własny render klatek; `hyperframes` dopuszczony po sprawdzeniu licencji (NIEZNANE — do decyzji). | ryzyko licencyjne i sieć w piaskownicy | brak |
| Wzorzec renderu referencyjnego | Wzorcem renderu referencyjnego są gotowe pliki i README kampanii (60 kl./s, H.264 CRF 16, AAC 256 kb/s), nie bieżący `zbuduj.sh` (30 kl./s, CRF 23, AAC 128 kb/s). Porównanie przez VMAF ≥ 95, nie bitowo. | rozjazd w kampanii (ustalenie „Rozjazd w kampanii: README i gotowe pliki mają 60 kl./s, H.264 CRF 16, AAC 256 kb/s”); kodowanie x264 wielowątkowe i wersje Chrome nie gwarantują zgodności bitowej MP4 | brak |
| Programy z ograniczeniem niekomercyjnym | Programy z ograniczeniem niekomercyjnym (`python-awatar-wav2lip`, `lektor-omnivoice`) i awatary/zamiana twarzy wyłączone z usług płatnych. | opisy programów w katalogu; zgody na wizerunek należą do `docs/adr/0013-security-and-gdpr.md` | brak |
| Testy renderu i testy złote | Test renderu referencyjnego kampanii (krok „Render referencyjny kampanii”) i testy złote `nexus_media.ffmpeg` (krok „nexus_media.ffmpeg”) uruchamiają programy serwera bezpośrednio w kontroli jakości repozytorium (runner CI), przez `nexus_media.local_runner` używany wyłącznie w testach; usługa `nexus-video` na przedsionku i produkcji uruchamia programy wyłącznie jako zadania `nexus-agent`. Ten sam render jako zadanie `nexus-agent` jest testem E2E kroku „Szablony animacji” na przedsionku. | test biblioteki nie może zależeć od działającego `nexus-agent`; zasada kontraktu dotyczy usług, nie kontroli jakości w CI | brak (kontrakt dotyczy wykonania w usłudze) |
| Brak raportowania zużycia przez video | `video` nie raportuje zużycia; `audio` raportuje wyłącznie trasy synchroniczne (decyzja „Rozliczenie trybu głosowego i dyktowania wyłącznie w `nexus-audio`”) przez `media.usage_outbox` z ograniczeniem `service = 'audio'`. Prace zadaniowe obu usług rozlicza `nexus-agent` (rezerwacja przy `POST /tasks`, raport po zadaniu, `billing.service` = `video`/`audio` — `docs/architecture/agent-nexus.md`, rozdział „`JobRequest` i `JobSpec` (wiele kroków programów)”, krok „Rozliczenie”). | jedno źródło na rodzaj pracy: zadanie w tle — `nexus-agent`, żądanie synchroniczne głosu — `nexus-audio` | brak |
| Typy zadań media i audio | Typy `media.render`, `media.probe`, `media.preview`, `media.operation`, `audio.speech`, `audio.transcribe`, `audio.music`, `audio.composition` są etykietą `job_type` zadania w `nexus-agent` i wewnętrznym `media.renders.job_type`; do `nexus-agent` trafiają tylko `kind=program` (z `steps[]`) i `kind=tool` (`transcribe_audio`); jeden typ pracy = jedno zadanie. Powiązanie z zadaniem: `media.render_tasks.task_id`. | kontrakt `docs/architecture/agent-nexus.md`, rozdział „Rodzaje zadań — zamknięta lista `kind` (rozstrzygnięcie dla wszystkich usług)”, ma zamkniętą listę `kind`; usługa nie dodaje własnych rodzajów zadań | brak |
| Biblioteka zasobów serwera Studio | Przyjęta decyzja `docs/architecture/studio.md` „Biblioteka zasobów serwera: Studio prowadzi jeden katalog wszystkich działów”: katalog biblioteki serwera (działy `media`, `ruch`) prowadzi `nexus-studio`; `video` i `audio` nie przenoszą kodu katalogu, tylko filtrują wyniki Studio i zapisują `library_item` w osi czasu. | jedna implementacja przeszukiwania i kontroli licencji | brak |
| Dostęp członków przestrzeni Workspace | Dostęp członków przestrzeni Workspace przez `media.workspace_links` (z `workspace.resource.*`) i rolę z `GET /api/workspace/v1/internal/access`; zasób nie jest kopiowany; kredyty renderu członka obciążają jego konto rozliczeniowe. | kontrakt `docs/architecture/workspace.md` („wyłącznie odwołania, nigdy kopie”), izolacja 404 | brak |
| Osobni odbiorcy usunięcia konta dla video i audio | `video` i `audio` są osobnymi odbiorcami fazy 1 procedury usunięcia konta `nexus-identity` (dwa wiersze w `deletion_consumers`, osobne grupy konsumentów `video.events` i `audio.events`, osobne potwierdzenia `receipts/video` i `receipts/audio`) i osobnymi uczestnikami eksportu (`parts/video`, `parts/audio`), mimo wspólnego schematu `media`; kod wspólny w `nexus_media.privacy`. Jedynym wyzwalaczem usunięcia jest zdarzenie `identity.account.deleted` (`docs/architecture/overview.md`, załącznik „Usunięcie konta i eksport danych”, rozstrzygnięcie wiążące „Usunięcie konta”). | jeden koordynator (`nexus-identity`), odbiorca per składnik; każdy składnik usuwa swoje wiersze (`service`/`kind`) | brak |
| Punkt wejścia pakietów narzędzi | Punkt wejścia pakietów narzędzi: `nexus_agent.tools` (`nexus_video_agent_tools`, `nexus_audio_agent_tools`). | `docs/architecture/agent-nexus.md`, decyzje „Narzędzia mają właściciela kodu (składnik) i jedno miejsce wykonania (`nexus-agent`)” oraz „Punkty wejścia pakietów: `nexus_agent.tools`, `nexus_agent.modes`, `nexus_agent.routers`” — jedna konwencja dla wszystkich pakietów | brak |
| Jednostki systemd video i audio | Jednostki systemd: `video`, `audio` (+ `-przedsionek`), `danaco-nexus-video-kontrola`, `danaco-nexus-audio-kontrola` (`.service`/`.timer`). | zasady serwera (prefiks `danaco-`), `docs/adr/0012-observability.md` R5 i decyzja 11 | brak |
| Limit kroków zadania wielokrokowego | Limit kroków zadania wielokrokowego w kontrakcie `nexus-agent`: 1–20 (`docs/architecture/agent-nexus.md`, rozdział „`JobRequest` i `JobSpec` (wiele kroków programów)”); szablony `video`/`audio` mają najwyżej 4 kroki, walidacja `nexus_media` przyjmuje najwyżej 8; plan dłuższy odrzucany w usłudze (`422`, kod `too_many_steps`). | uzgodnienie „Liczba kroków `steps[]` zadania wielokrokowego” | brak |
| Wydanie aplikacji nexus-ai i zamek ekosystemu | Wydanie aplikacji `nexus-ai` kończy się zmianą jej wpisu w `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`); kryterium zgodności `nexus-media-core` (W-R11-1) czyta wersje z tego pliku. | jedna nazwa pliku przypięć dla wszystkich składników (`docs/architecture/overview.md`, `docs/architecture/workspace.md`, decyzja „Plik przypiętych wersji składników: `components.lock.json`”) | brak |
| Dziennik audytu w bazach mediów | Tabela `media.audit_log` w każdej z baz (`nexus_video`, `nexus_audio`) z kolumną `component` i własnym łańcuchem skrótów. | model `docs/adr/0013-security-and-gdpr.md` (`<schemat>.audit_log` na składnik) zachowany, bo każda usługa ma własną bazę | brak |

### 15.1 Obserwacje poza zakresem (do właścicieli składników)

| Obserwacja | Ścieżka | Właściciel |
|---|---|---|

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
