<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/audio.md -->
<!-- Responsibility:   Documents audio.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Architektura — Nexus Audio (`audio`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `docs/architecture/audio.md` (para: plan wykonawczy `audio` (poza repozytorium)) |
| Składnik | `audio` — Nexus Audio, usługa Nexus Premium |
| Repozytorium | `nexus-ai/kod`, moduł `packages/audio` (repozytorium wewnętrzne aplikacji `nexus-ai`; w `repozytorium danaco-nexus-2.0` jako `nexus-ai/` przez git subtree) |
| Pozycja w tabeli składników | `n = 24` (`docs/architecture/overview.md`, rozdział „Identyfikatory składników”); wartości — rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” |
| Warstwa | usługi Nexus Premium (warstwa 3): Agent Nexus, AI, Memory, Workspace, Builder, Studio, Video, Audio, Agents |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, protokół usunięcia konta i eksportu, prefiksy tras, katalog błędów RFC 9457, odbiorców i zakresy tokenów (w tym wymianę tokenu RFC 8693 dla usług warstwy 3 — krok „Wymiana tokenu RFC 8693” planu tożsamości), kontrolę stanu i metryki, konwencję środowisk, wersje narzędzi (Python 3.12), kontrakt kredytów (`docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Kontrakt kredytów dla usług Premium”) i punkty rozszerzeń Premium (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”; rejestracja działań w `extensions.json` usługi). Transport zdarzeń opisuje `docs/adr/0004-shared-data-and-sync.md`, obserwowalność — `docs/adr/0012-observability.md`, bezpieczeństwo i RODO — `docs/adr/0013-security-and-gdpr.md`. Kontraktów nie powtarza się tutaj; tabela podaje wartości tego składnika.

| Element | Wartość |
|---|---|
| Identyfikator kodu, pozycja `n` | `audio`, 24 |
| Repozytorium | `nexus-ai/kod`, moduł `packages/audio` (gałąź `main`, scalanie lokalne po zielonej kontroli jakości; wydanie z całą aplikacją `nexus-ai`) |
| Konta systemowe | `nexus-audio` (produkcja), `nexus-audio-test` (przedsionek ekosystemu), `nexus-audio-przedsionek` (przedsionek składnika) |
| Baza PostgreSQL | `nexus_audio` (klaster produkcji 5436), role `nexus_audio_app` (DML) i `nexus_audio_migrator` (DDL, tylko jednostka `danaco-nexus-audio-migracje`); przedsionek ekosystemu `nexus_audio_test`, przedsionek składnika `nexus_audio_przedsionek` (klaster 5434) |
| Valkey | użytkownik ACL `nexus_audio`, klucze `audio:*`, strumień `nexus:events:audio`; przedsionek ekosystemu `nexus_audio_test`, `test:audio:*`; przedsionek składnika `nexus_audio_przedsionek`, `przedsionek:audio:*` |
| Qdrant | — |
| Host i trasy publiczne | `audio.danaco-nexus.pl` — `/` (moduł interfejsu w powłoce Nexus Home), `/api/audio/v1/*`; przedsionek ekosystemu `audio.test.danaco-nexus.pl`, przedsionek składnika `audio.przedsionek.danaco-nexus.pl` |
| Trasy wewnętrzne | `/api/audio/v1/internal/*` i `/metrics` na porcie wewnętrznym `+1` (`127.0.0.1`), poza Caddy; `/health/live` i `/health/ready` na porcie HTTP (Caddy odpowiada na nie `404` z zewnątrz) |
| Sekrety | `<katalog sekretów>/` (pliki 0600), do procesu przez `LoadCredential` |
| Inne zasoby | transkrypcja plików i synteza długa jako zadania `nexus-agent` (start od razu, bez kolejki); bez własnego procesu roboczego (korekta wiersza `docs/architecture/platform.md` część E 5.3) |

Architektura i plan są parą (plan wykonawczy `audio` (poza repozytorium)). Kroki planu mają identyfikatory `audio.01` …; kroki innych planów zapisuje się `<składnik>.<numer>`, kroki rozwiązań przekrojowych — `r04.R01`, `r12.01`, `r13.01` … (`docs/architecture/overview.md`, rozdział „Oznaczenia kroków planów”).

### 0.1 Porty i procesy składnika

| Jednostka | Rola | HTTP / wewn. (produkcja) | Metryki (produkcja) | HTTP / wewn. (przedsionek ekosystemu) | Metryki (przedsionek ekosystemu) | HTTP / wewn. (przedsionek składnika) | Metryki (przedsionek składnika) |
|---|---|---|---|---|---|---|---|
| `danaco-nexus-audio` | API syntezy i transkrypcji z modelami w procesie (Piper, faster-whisper); wysyłka `event_outbox` i `usage_outbox` | 9440 / 9441 | 9441 | 9447 / 9448 | 9448 | 9445 / 9446 | 9446 |

Jednostki przedsionka ekosystemu mają przyrostek `-test`, przedsionka składnika `-przedsionek`; każda jednostka ma `OnFailure=danaco-powiadom@%n.service` i limity z rejestru.

### 0.2 Ustalenia wspólne z innymi dokumentami

| Sprawa | Ustalenie |
|---|---|
| Baza danych | rozdz. „Model danych”, decyzje „Schemat `media`: jedna definicja, dwie instancje” i „Tabela `media.audit_log` w każdej z baz” (`docs/architecture/video.md`) |
| Ustawienia głosu | rozdz. „Model danych”, decyzja „Głos wybrany przez użytkownika w ustawieniach aplikacji `ai`” |
| Zdarzenia zadań, koperta | rozdz. „Zdarzenia” |
| Proces roboczy | rozdz. „Umiejscowienie” |
| Procesy i porty | rozdz. „Obserwowalność” |

## 1. Cel i miejsce w ekosystemie

Nexus Audio to usługa Premium do pracy z dźwiękiem i mową: synteza mowy (lektor, także długie teksty), transkrypcja i napisy (z czasami słów i podziałem na mówców), spot i intro dźwiękowe (lektor + podkład z ściszaniem), muzyka (biblioteka z licencjami i generowanie), obróbka (głośność EBU R128, konwersja, wycięcie, odszumianie, rozdzielenie ścieżek), klony głosu za udokumentowaną zgodą. Audio jest jednocześnie **dostawcą mowy dla ekosystemu Premium**: API syntezy i transkrypcji dla Nexus AI (tryb głosowy `VoiceMode` i dyktowanie `useDyktowanie` wołają `nexus-audio` przez proxy BFF `nexus-ai` — `docs/architecture/ai.md`, decyzja „Głos przez proxy BFF do `nexus-audio`”) i Nexus Video (lektor, napisy) oraz jedyne źródło zużycia głosu wobec `nexus-billing`. Wyniki plikowe zapisuje w Nexus Cloud, w `Nexus/Audio/<obszar>/` (`Lektor`, `Transkrypcje`, `Spoty`, `Muzyka`, `Operacje`).

Free nie ma dostępu (402). Tryb głosowy jest funkcją Nexus AI (`docs/architecture/ai.md`), więc też tylko w Premium.

### 1.1 Rola w ekosystemie

Nexus Audio to usługa Premium do pracy z dźwiękiem i mową: synteza mowy (lektor, także długie teksty), transkrypcja i napisy (czasy słów, podział na mówców), spot i intro dźwiękowe (lektor z podkładem i ściszaniem), muzyka (biblioteka z licencjami i generowanie), obróbka (głośność EBU R128, konwersja, wycięcie, odszumianie, rozdzielenie ścieżek) oraz klony głosu za udokumentowaną zgodą. Audio jest dostawcą mowy dla całej warstwy Premium: tryb głosowy i dyktowanie Nexus AI wołają synchroniczne API `nexus-audio` przez proxy BFF `nexus-ai`, a Nexus Video używa go do lektora i napisów. Audio jest jedynym źródłem zużycia głosu wobec `nexus-billing` (`service=audio`). Krótkie wypowiedzi syntetyzuje i rozpoznaje w procesie API (Piper, faster-whisper w pamięci), prace długie zleca kolejce `nexus-agent`.

### 1.2 Zakres funkcji: Free i Premium

| Funkcja | Free | Premium |
|---|---|---|
| Synteza, transkrypcja, spoty, muzyka, operacje | brak (402) | pełne; wyniki w `Nexus/Audio/<obszar>/` (`Lektor`, `Transkrypcje`, `Spoty`, `Muzyka`, `Operacje`) |
| Tryb głosowy i dyktowanie (funkcja Nexus AI) | brak | API synchroniczne `/api/audio/v1/speech`, `/transcriptions`, `/voices`, `/config` (przez proxy BFF `nexus-ai`) |
| Klony głosu | brak | od pierwszego wydania; zgoda użytkownika zaznaczona polem wyboru przy rejestracji (regulamin i polityka prywatności obejmują przetwarzanie głosu i wizerunku), dla głosu innej osoby — dodatkowe pole wyboru z oświadczeniem użytkownika (decyzja właściciela 04.10.2026) |

### 1.3 Integracje z Nexus Home i innymi aplikacjami

| Składnik | Interfejs | Cel |
|---|---|---|
| `home` (Nexus Home) | moduł Audio w powłoce, trasy powłoki BFF (`/api/audio/v1/shell/*`, `docs/architecture/overview.md`, załącznik „Rejestr aplikacji”); wartość początkowa głosu trasą wewnętrzną `GET /api/home/v1/internal/accounts/{sub}/apps/ai/settings` (pole `voice` w `app_settings[ai]`); informacja przed utworzeniem klonu (`home.consents`) | interfejs, ustawienia głosu |
| `tozsamosc` (`nexus-identity`) | `identity.account.deleted` i `identity.account.export_requested` (część `audio`: transkrypty SRT/VTT/JSON, wykaz klonów i zgód) | usunięcie konta i eksport |
| `ai` | klient `VoiceMode.tsx`/`useDyktowanie.ts` woła `nexus-audio` przez proxy BFF `nexus-ai` (`/api/ai/v1/voice/*`) z `X-Run-Id`, `X-Conversation-Id`; migracja `glos` — `app_settings[ai].voice` (krok „Przekazanie danych do migracji” planu `ai`, odwzorowanie `legacy_ids`) | tryb głosowy |
| `video` | `nexus-media-core` (oś czasu, graf `ffmpeg`, napisy, definicja schematu `media`); zadania syntezy dla `voice_line` | spot, intro, lektor w filmie |
| `agent-nexus` | zadania `kind=program` (`job_type` = `audio.speech`, `audio.transcribe`, `media.render`, `media.operation`) i `kind=tool` (`transcribe_audio`, do 14 400 s), pakiet `nexus_audio_agent_tools` (`audio_speech`, `audio_transcribe`, `audio_compose`, `audio_music`), `allowlist/audio.yaml` | prace długie, narzędzia agenta |
| `studio` | katalog biblioteki (`dzial=media`) z licencjami, trasy `/api/studio/v1/internal/library/*` | podkłady muzyczne |
| `memory` | `audio.transcript.completed` konsumowane przy zgodzie `indexed` na `Nexus/Audio/` | transkrypty w pamięci |
| `workspace` | `GET /api/audio/v1/internal/resources/{resource_type}/{resource_id}/access` (`project`, `transcript`), zdarzenia usunięcia | zasoby przestrzeni |
| `platnosci` | zużycie z tras synchronicznych (`units.audio_s`, `units.chars`) i rezerwacje przez `nexus-agent` dla zadań | rozliczenie głosu |

### 1.4 Co przejmuje z obecnych projektów

| Źródło (Nexus AI) | Miejsce docelowe | Rodzaj |
|---|---|---|
| `voice.py` (`VoiceEngine`: faster-whisper, Piper), `voice_google.py`, `api/voice.py` (`/api/voice/*`) | silniki w procesie `nexus-audio`, trasy `/api/audio/v1/*` | przenieść |
| `tools/speech.py` (`transcribe_audio`, limit 4 h), `tools/transkrypcja_proces.py` | pakiet `nexus_audio_agent_tools`, `transcribe_worker.py` | przenieść |
| akcje audio z `modules/studio` (transkrypcja, napisy, streszczenie, normalizacja, wyodrębnienie dźwięku) | moduł Audio (`web/`), operacje | przenieść ze zmianą |
| semantyka usuniętego `audio_compose`, `dzwiek.py` kampanii | kompozycje (`/compositions`) na osi czasu `kind=audio` | zbudować od nowa |
| programy serwera dziedziny `dzwiek` (Piper, lektory, whisperx, demucs, stable-audio, ACE-Step) | `allowlist/audio.yaml` | konfiguracja |

### 1.5 Podział modułu Studio z Nexus AI między Studio, Video i Audio

Zgodnie z `docs/architecture/overview.md`, rozdział „Warstwy i składniki” („część graficzna → `studio`, montaż filmu i animacje → `video`, spot, intro, lektor, muzyka → `audio`”) i ze stanem faktycznym fakt 1.

| Element `modules/studio` | Co robi dziś | Składnik docelowy | Uwagi |
|---|---|---|---|
| zakładka „Montaż” (`Montaz.tsx`: ujęcia, ruch kamery, napis, czas, kadr, przejście, nastrój podkładu, lektor przy ujęciu) | polecenie dla agenta — `video_compose` (usunięte, fakt 3) | `video` | przebudowa na edytor osi czasu i render przez API (bez pośrednictwa modelu) |
| akcja „Kompresja wideo” (`compress`) | `media_process: compress_video` (usunięte) | `video` | operacja `compress` w `/api/video/v1/operations` |
| akcje „Wytnij fragment”, „Konwertuj” dla pliku wideo | `media_process: trim/convert` | `video` | operacje `trim`, `convert` |
| akcje „Wytnij fragment”, „Konwertuj” dla pliku audio | jak wyżej | `audio` | rozdział po typie pliku (`isVideo`) |
| akcja „Wyodrębnij dźwięk” (`extract_audio`) | `media_process: extract_audio` | `audio` | wejście wideo, wynik audio |
| akcja „Wyrównaj głośność” (`normalize`, EBU R128) | `media_process: normalize_audio` | `audio` | operacja `normalize` |
| akcje „Transkrypcja”, „Napisy” (`transcribe`, `subtitles`) | `transcribe_audio` (ukryte przed agentem, fakt 3) | `audio` | `/api/audio/v1/transcriptions/jobs`; napisy wypalane w filmie robi `video` z segmentów `audio` |
| akcja „Streszczenie” (`summary`, opcjonalna notatka DOCX) | transkrypcja + model | `audio` (transkrypcja) + przebieg Agenta Nexus (streszczenie) | streszczenie to praca modelu — wyłącznie przez `POST /api/agent/v1/runs` z `context_refs` = transkrypt |
| lektor przy ujęciu (`Ujecie.lektor`) | Piper w `video_compose` | `audio` (synteza) wołane przez `video` (oś czasu) | — |
| spot i intro dźwiękowe (dawne `audio_compose`, CHANGELOG) | brak w interfejsie Studia, tylko narzędzie (usunięte) | `audio` | kompozycja audio na tej samej osi czasu (`kind = audio`) |
| podkład z biblioteki (`NASTROJE`, `asset_library` dział „media”) | agent wybiera utwór | katalog: `studio` (`docs/architecture/studio.md`, decyzja „Biblioteka zasobów serwera”, `GET /api/studio/v1/internal/library/search?dzial=media`); widok muzyki z nastrojem i licencją: `audio`; użycie na osi czasu: `video` | `audio` i `video` nie mają własnego kodu katalogu (decyzja „Biblioteka zasobów serwera: Studio prowadzi jeden katalog” w `docs/architecture/video.md`) |
| część graficzna | nie istnieje w `modules/studio` (fakt 1) | `studio` (`docs/architecture/studio.md`) — nic nie przechodzi z tego modułu | grafika przechodzi z `modules/obrazy` (`docs/architecture/studio.md`); nazwa modułu „Studio” zwalnia się dla Nexus Studio |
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
nexus-audio/
├── apps/api/nexus_audio/
│   ├── api/
│   │   ├── realtime.py        # synchroniczne: /speech (strumień), /transcriptions, /config (tryb głosowy i dyktowanie, krótkie wypowiedzi)
│   │   ├── jobs.py            # zadania: synteza długa, transkrypcja plików, kompozycje, muzyka, operacje
│   │   ├── voices.py          # katalog głosów (z `legacy_ids`), klony za zgodą
│   │   ├── transcripts.py     # transkrypty i segmenty
│   │   └── library.py         # widok muzyki: filtr wyników katalogu Studio (`dzial=media`, `rodzaj=muzyka`), bez własnego katalogu
│   ├── internal/              # /api/audio/v1/internal: resources/.../access
│   ├── bff/                   # logowanie nexus-audio-web, sesja w Valkey, ciasteczko __Host-nexus_audio_session, shell/*, proxy /agent/*, głos początkowy z Home
│   ├── engines/
│   │   ├── piper_engine.py    # z `voice.py`: głosy Piper w pamięci procesu, blokada
│   │   ├── spoken_text.py     # z `voice.py`: `spoken_text`, `MARKDOWN` — czyszczenie tekstu przed syntezą (`docs/architecture/ai.md`: nic z głosu nie zostaje w `nexus-ai`)
│   │   ├── whisper_engine.py  # z `voice.py`: faster-whisper w pamięci procesu (tryb głosowy)
│   │   └── google_provider.py # z `voice_google.py`; domyślnie wyłączony (decyzja „Dostawca Google Cloud TTS/STT domyślnie wyłączony”)
│   ├── jobs/
│   │   └── planner.py            # praca → zadania `kind=program` (programy `dzwiek`) albo `kind=tool` (`transcribe_audio`)
│   ├── limits.py
│   ├── usage.py               # zapis `media.usage_outbox` tras synchronicznych i wysyłka do `nexus-billing` (uzgodnienie „Podwójne rozliczanie trybu głosowego”, decyzja „Rozliczenie trybu głosowego i dyktowania wyłącznie w `nexus-audio`”)
│   └── doctor.py              # modele obecne, wersje programów, rozgrzanie, baza, nexus-agent, zgodność schematu `media`
├── apps/web/src/{nagranie,lektor,spot,muzyka,transkrypcje,glosy}/
├── packages/agent-tools/               # pakiet `nexus_audio_agent_tools` (punkt wejścia `nexus_agent.tools`, `docs/architecture/agent-nexus.md`, decyzje „Właściciel kodu i jedno miejsce wykonania narzędzi” i „Punkty wejścia pakietów”):
│   ├── transcribe_audio.py    #   narzędzie ukryte wykonywane jako `kind=tool` (`docs/architecture/agent-nexus.md` tabela narzędzi poz. 57)
│   ├── transcribe_worker.py   #   z `transkrypcja_proces.py`; uruchamiany przez `transcribe_audio` w piaskownicy `nexus-agent`
│   └── tools.py               #   narzędzia widoczne dla agenta: audio_speech, audio_transcribe, audio_compose, audio_music
├── tests/{unit,contract,e2e,privacy,jakosc-mowy}/
├── config/allowlist/audio.yaml       # lista dozwolona programów `audio` (`docs/architecture/agent-nexus.md`, rozdział „`agent.service_program_allowlist`”; `max_timeout_s=14400` dla `python-mowa`, `whisperx`)
└── deploy/                    # `audio` (modele w pamięci), `audio-kontrola`/`.timer`,
                               #   skrypty wydania (`docs/architecture/platform.md` część W), `artifact.json`
```

`deploy/artifact.json`: `{"component": "audio", "version": "<wersja>", "nexus_media_core": "<wersja przypięta w uv.lock>", "media_schema_required": <liczba porządkowa rewizji>}` — porównywany w kontroli jakości budowy głównej z manifestem `nexus-video` (uzgodnienie „Zależność `nexus-audio` od artefaktu `nexus-video`”). Wersję artefaktu `nexus-audio` przypina wpis `audio` w `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`) (uzgodnienie „Brak wskazania przypięcia wersji w budowie głównej”).

Zależność: pakiet `nexus-media-core` (wheel z produkcji wewnętrznej `nexus-video`, przypięta wersja) — oś czasu, graf `ffmpeg` (miks, `adelay`, `sidechaincompress`, `loudnorm`), napisy, modele schematu `media`, Cloud, zużycie, zdarzenia.

## 3. Interfejsy — REST `/api/audio/v1`


Przeglądarka uwierzytelnia się sesją BFF: klient poufny `nexus-audio-web`, ciasteczko `__Host-nexus_audio_session`, `X-Nexus-Request` i kontrola `Origin` (`docs/architecture/overview.md`, rozdział „Ustalenia”, rozdział „Granice zaufania i zasady”); tokeny wyłącznie po stronie serwera. Tryb głosowy i dyktowanie Nexus AI wołają trasy synchroniczne przez proxy BFF `nexus-ai` (`/api/ai/v1/voice/*`, token z wymiany RFC 8693 z `audience=nexus-audio`; `docs/architecture/ai.md`, decyzja „Proxy BFF do strumienia SSE `nexus-agent`”, decyzja „Głos przez proxy BFF do `nexus-audio`”). Klienci natywni wołają te same trasy tokenem OIDC z PKCE w nagłówku `Authorization`. Każda trasa wymaga zakresu `nexus.audio` i oświadczeń `nexus_plan=premium`, `nexus_active=true`; brak Premium — 402 `wymagany-premium` (`service=audio`); obcy zasób — 404 `nie-znaleziono`; błędy według katalogu `docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”. Rozmowa z agentem w module idzie przez proxy BFF `/api/audio/v1/agent/*` do `/api/agent/v1/*` (SSE bez buforowania). Trasy powłoki w BFF (`docs/architecture/overview.md`, załącznik „Rejestr aplikacji”): `GET /api/audio/v1/shell/context`, `PATCH …/shell/preferences`, `GET …/shell/suggest`, `GET …/shell/avatar`, `GET …/auth/login`, `GET …/auth/callback`, `POST …/auth/logout`; klient `nexus-audio-service` z zakresami `nexus.home.internal`, `nexus.search.internal` i `nexus.studio.internal`; zależność od kroku „Kontekst powłoki i API wewnętrzne powłoki” planu `home` oraz od kroku „@nexus/design-shell” planu `design`.

| Metoda | Ścieżka | Zakres | Opis |
|---|---|---|---|
| GET | `/api/audio/v1/voices` | `nexus.audio` | głosy: wbudowane (Piper: gosia, mc_speech, darkman, bass, mls_6892; lektory jakościowe w trybie zadania) i własne klony; pola `id`, `label`, `engine`, `language`, `latency_class` (`realtime`, `job`), `legacy_ids[]` (stare identyfikatory `glos`, na przykład `pl_PL-gosia-medium`), `realtime_available` (modele wczytane); **bez głosu wybranego przez użytkownika** — ten jest w ustawieniach aplikacji `ai` w Nexus Home (uzgodnienie „Miejsce preferencji `glos`”) |
| GET | `/api/audio/v1/config` | `nexus.audio` | konfiguracja dla klienta trybu głosowego (zastępuje `/api/voice/config`): `stt_available`, `tts_available`, `engines[]`, `default_voice_id` usługi (`piper:pl_PL-gosia-medium`, gdy klient nie przekaże `voice`), limity (`max_audio_bytes` 26 214 400, `max_speak_chars` 1200), `languages[]` |
| POST | `/api/audio/v1/speech` | `nexus.audio` | synteza synchroniczna (`docs/architecture/ai.md`, decyzja „Głos przez proxy BFF do `nexus-audio`”): `text` (≤ 1200 znaków, jak `MAX_SPEAK_CHARS`; czyszczenie `spoken_text` w usłudze), `voice` (`media.voices.id`; brak — `default_voice_id`), `speed` 0,5–2,0; nagłówki `X-Run-Id`, `X-Conversation-Id` (opcjonalne) — odpowiedź strumieniowa (`Transfer-Encoding: chunked`) `audio/wav` (Piper) albo `audio/mpeg`; bez zapisu treści; zużycie `units.chars` do `media.usage_outbox` (uzgodnienie „Podwójne rozliczanie trybu głosowego”), z wyjątkiem odsłuchu próbnego z interfejsu `audio` (`X-Nexus-Preview: 1`, ≤ 200 znaków) |
| POST | `/api/audio/v1/transcriptions` | `nexus.audio` | transkrypcja synchroniczna (`docs/architecture/ai.md`, decyzja „Głos przez proxy BFF do `nexus-audio`”, tryb głosowy i dyktowanie): `multipart` `audio` (≤ 25 MB, jak `MAX_AUDIO_BYTES`), `language` (`pl`, `auto`…); nagłówki `X-Run-Id`, `X-Conversation-Id` — `{text, language, duration}`; bez zapisu treści; zużycie `units.audio_s` (czas nagrania zaokrąglony w górę do 1 s) do `media.usage_outbox`; nagranie uszkodzone albo zbyt krótkie — 200 z pustym tekstem i bez zużycia |
| POST | `/api/audio/v1/speech/jobs` | `nexus.audio` | synteza długa: `text` (≤ 100 000 znaków), `voice`, `engine` (`piper`, `lektor-lekkie`, `chatterbox`, `voxcpm`), `format` (`wav`, `mp3`, `opus`), `target` (`cloud`, `render:<render_id>`) — `202` + `job_id` |
| POST | `/api/audio/v1/transcriptions/jobs` | `nexus.audio` + `nexus.cloud.read` | transkrypcja pliku z Cloud: `cloud_file_id`, `language`, `formats[]` (`txt`, `srt`, `vtt`, `json`), `diarize`, `word_timestamps` — `202` |
| GET | `/api/audio/v1/transcripts` | `nexus.audio` | lista transkryptów |
| GET | `/api/audio/v1/transcripts/{transcript_id}` | `nexus.audio` | transkrypt z metadanymi i odnośnikami plików |
| GET | `/api/audio/v1/transcripts/{transcript_id}/segments` | `nexus.audio` | segmenty (`start_ms`, `end_ms`, `speaker`, `text`, `words`) — dla napisów `video` |
| DELETE | `/api/audio/v1/transcripts/{transcript_id}` | `nexus.audio` | usunięcie transkryptu (`audit_log` `transcript.deleted`, zdarzenie `audio.transcript.deleted`) |
| GET | `/api/audio/v1/projects` | `nexus.audio` | projekty `kind='audio'` (spoty, intro) |
| DELETE | `/api/audio/v1/projects/{project_id}` | `nexus.audio` | usunięcie projektu audio (`audit_log` `project.deleted`, zdarzenie `audio.project.deleted`) |
| POST | `/api/audio/v1/compositions` | `nexus.audio` | spot/intro: `lines[] {text, voice, pause_ms}`, `bed {library_item \| cloud_file_id \| generate}`, `duck_db`, `pre_roll_ms`, `post_roll_ms`, `target_lufs` — projekt `kind=audio` + render |
| POST | `/api/audio/v1/music/jobs` | `nexus.audio` | muzyka: `mode` (`instrumental` — `python-stable-audio`, `song` — `acestep-ace-lm` + `acestep-ace-synth`), `prompt`, `duration_s` (≤ 120 instrumental, ≤ 240 piosenka), `lyrics` |
| GET | `/api/audio/v1/library/music` | `nexus.audio` | podkłady z nastrojem, długością, licencją i wymaganym podpisem autora — widok wyników `GET /api/studio/v1/internal/library/search?dzial=media&rodzaj=muzyka` (`docs/architecture/studio.md`, decyzja „Biblioteka zasobów serwera”) uzupełniony o długość z metadanych; bez własnej kopii katalogu |
| POST | `/api/audio/v1/operations` | `nexus.audio` + `nexus.cloud.read` | `normalize` (EBU R128), `convert`, `trim`, `extract_audio` (z wideo), `denoise`, `separate` (wokal/perkusja/bas/reszta) |
| GET | `/api/audio/v1/jobs/{job_id}` | `nexus.audio` | stan pracy (wspólny model `media.renders`, `service='audio'`; `job_id` = `media.renders.id`, nie `task_id` `docs/architecture/agent-nexus.md`) |
| GET | `/api/audio/v1/jobs/{job_id}/events` | `nexus.audio` | SSE postępu złożony z `GET /api/agent/v1/tasks/{task_id}/events` zadań pracy |
| POST | `/api/audio/v1/jobs/{job_id}/cancel` | `nexus.audio` | anulowanie: `POST /api/agent/v1/tasks/{task_id}/cancel` dla zadań w trakcie z `media.render_tasks` |
| POST | `/api/audio/v1/voices/clones` | `nexus.audio` | klon głosu: `sample_cloud_file_id`, `speaker` (`self` albo `other` z `speaker_name`), `statement_accepted` (pole wyboru oświadczenia, wymagane dla `other`) — `media.voice_consents` (z wersją regulaminu zaakceptowaną przy rejestracji) + `media.voices` |
| DELETE | `/api/audio/v1/voices/clones/{voice_id}` | `nexus.audio` | cofnięcie zgody i dezaktywacja klonu (`audit_log`) |

Zgodność z trybem głosowym Nexus AI (`docs/architecture/ai.md`, decyzje „Proxy BFF do strumienia SSE `nexus-agent`” i „Głos przez proxy BFF do `nexus-audio`”): `VoiceMode.tsx` i `useDyktowanie.ts` (kod w `nexus-ai/frontend/src/voice/`) wołają BFF `nexus-ai` (`/api/ai/v1/voice/transcriptions`, `/voice/speech`, `/voice/voices`, `/voice/config`), a ten przekazuje żądania do `POST /api/audio/v1/transcriptions`, `POST /api/audio/v1/speech`, `GET /api/audio/v1/voices`, `GET /api/audio/v1/config` tokenem z wymiany (`audience=nexus-audio`, zakres `nexus.audio`) z nagłówkami `X-Run-Id`/`X-Conversation-Id` dla rozliczenia, strumieniowo i bez zapisu na dysku; `nexus-ai` nie prowadzi sesji głosowych. Trasy `/api/voice/*` są przekierowane `307` na `/api/ai/v1/voice/*` przez `api/compat.py` `nexus-ai` do przełączenia (`docs/adr/0010-start-without-data-migration.md`, `docs/architecture/ai.md`, rozdział „Trasy REST `nexus-ai`”). Zachowanie z `api/voice.py` przeniesione bez zmian: „uszkodzone albo zbyt krótkie nagranie → pusty tekst, nie błąd”, limity 25 MB i 1200 znaków, czyszczenie tekstu `spoken_text`. Głos wybrany przez użytkownika przekazuje w `voice` klient trybu głosowego (wartość z ustawień aplikacji `ai`, które BFF `nexus-ai` czyta z Nexus Home); BFF modułu Audio czyta wartość początkową wyboru głosu trasą wewnętrzną `GET /api/home/v1/internal/accounts/{sub}/apps/ai/settings` (uzgodnienie „Miejsce preferencji `glos`”).

### 3.1 Trasy wewnętrzne `/api/audio/v1/internal` (sieć wewnętrzna, token usługi; zakres zależny od wołającego jak w `video`)

| Metoda | Ścieżka | Wywołujący i token | Opis |
|---|---|---|---|
| GET | `/api/audio/v1/internal/resources/{resource_type}/{resource_id}/access?user_id=` | `nexus-workspace` (`docs/architecture/workspace.md`, krok „Zasoby”), zakres `nexus.audio.internal` | `resource_type` = `project` albo `transcript`; 200 `{title}` dla właściciela albo członka przestrzeni z powiązaniem w `media.workspace_links`; inaczej 404. Klony głosu nie są zasobem udostępnialnym (zawsze 404) |

Dostęp członka przestrzeni: jak w `video` (nagłówek `X-Nexus-Workspace`, `media.workspace_links`, `GET /api/workspace/v1/internal/access`); dotyczy tras `transcripts/{id}`, `transcripts/{id}/segments` i projektów audio.

## 4. Zdarzenia


| Kierunek | Typ | Dane | Odbiorcy / nadawca |
|---|---|---|---|
| emituje | `audio.speech.completed` | `job_id`, `voice_id`, `chars`, `duration_ms`, `output {cloud_file_id \| render_id}` | `video`, `notifier` |
| emituje | `audio.speech.failed` | `job_id`, `error_code`, `retryable` | `video`, `notifier` |
| emituje | `audio.transcript.completed` | `transcript_id`, `language`, `duration_ms`, `segments`, `outputs[]` | `video`, `memory` (`docs/architecture/memory.md` — indeksowanie za zgodą użytkownika), `notifier` |
| emituje | `audio.transcript.failed` | `transcript_id`, `error_code` | `notifier` |
| emituje | `audio.composition.completed`, `audio.composition.failed` | `render_id`, `project_id`, `outputs[]` | `notifier` |
| emituje | `audio.music.completed`, `audio.music.failed` | `job_id`, `outputs[]`, `generated=true` | `notifier` |
| emituje | `audio.voice.clone_created`, `audio.voice.clone_revoked` | `voice_id`, `consent_id` | obserwowalność i `notifier` (potwierdzenie dla użytkownika); dowodem zgody jest rekord `media.voice_consents`, a wpis `audit_log` (`voice_clone.created` ze skrótem dokumentu zgody, `voice_clone.revoked`) powstaje w `media.audit_log` w tej samej transakcji (`docs/adr/0013-security-and-gdpr.md`, rozdział „Katalog działań rejestrowanych (minimum)”) |
| emituje | `audio.transcript.deleted` | `resource_type="transcript"`, `resource_id`, `transcript_id` | `workspace` (`docs/architecture/workspace.md`), `memory` (`docs/architecture/memory.md` — usunięcie indeksu transkryptu) |
| emituje | `audio.project.deleted` | `resource_type="project"`, `resource_id`, `project_id` | `workspace` (`docs/architecture/workspace.md`), `memory` |
| emituje | `audio.account.purge_failed` | `deletion_id`, `error_code` (`storage_error`, `billing_unavailable`, `agent_unavailable`), `retryable` | obserwowalność (alert); zdarzenie `identity.account.deleted` nie jest potwierdzane w grupie `audio.events` i wraca do ponowienia; po 24 h bez potwierdzenia `nexus-identity` publikuje je ponownie |
| odbiera | `identity.account.deleted` (`id`, `subject`, `data.deletion_id`, `data.organization_ids`), grupa `audio.events` | — | `nexus-identity` — usunięcie danych konta i potwierdzenie `receipts/audio` (rozdział „Prywatność: usunięcie konta i eksport”) |
| odbiera | `agent.task.completed`, `agent.task.failed`, `agent.task.cancelled` (`docs/architecture/agent-nexus.md`, rozdział „Zdarzenia na szynie — `agent.*`”, krok „Zdarzenia agent.*”) | `task_id`, `kind` (`program`, `tool`), `job_type`, `source_service="audio"`, `output_file_refs[]`, `usage`; dopasowanie po `media.render_tasks.task_id` | `nexus-agent` |
| odbiera | `identity.account.export_requested` (`docs/architecture/overview.md`, załącznik „Usunięcie konta i eksport danych”) | `export_id`, `required_parts` (gdy zawiera `audio`), `deadline` | `nexus-identity` — część eksportu (rozdział „Prywatność: usunięcie konta i eksport”) |
| odbiera | `billing.credits.exhausted`, `billing.credits.topped_up`, `billing.entitlements.changed` | `user_id`, `billing_account_id` | `nexus-billing` — znacznik salda w pamięci podręcznej usługi: trasy synchroniczne zwracają 402 `brak-kredytow`, gdy saldo wyczerpane (uzgodnienie „Podwójne rozliczanie trybu głosowego”) |
| odbiera | `workspace.resource.attached`, `workspace.resource.detached`, `workspace.workspace.deleted` | jak w `video` | `nexus-workspace` — `media.workspace_links` |
| odbiera | `cloud.file.deleted` | plik zgody lub próbki klonu | dezaktywacja klonu (`voices.active=false`, wpis `audit_log` `voice_clone.deactivated`) |

Usunięcie konta jak w `video`: jedynym wyzwalaczem jest zdarzenie `identity.account.deleted` odbierane w grupie `audio.events`, potwierdzeniem — `POST /api/identity/v1/internal/deletions/{sub}/receipts/audio` (`docs/architecture/overview.md`, załącznik „Usunięcie konta i eksport danych”). Rozliczenie trybu głosowego prowadzi `nexus-audio` przez `media.usage_outbox` i rezerwacje `nexus-billing` (rozdział „Bezpieczeństwo i limity”, uzgodnienie „Podwójne rozliczanie trybu głosowego”, decyzja „Rozliczenie trybu głosowego i dyktowania wyłącznie w `nexus-audio`”); `nexus-ai` nie publikuje zdarzeń o sesjach głosowych (`docs/architecture/ai.md`, decyzja „Głos przez proxy BFF do `nexus-audio`”).

## 5. Wykonanie: operacje i programy serwera


Dwa tryby (rejestr decyzji, decyzja „Synteza i transkrypcja krótkich wypowiedzi w procesie `danaco-nexus-audio`”): **w procesie** (`danaco-nexus-audio`, modele w pamięci jak dziś w `VoiceEngine`) wyłącznie dla krótkich wypowiedzi trybu głosowego i dyktowania — bibliotekami Pythona `piper-tts` i `faster-whisper`, nie programami serwera; **w kolejce `nexus-agent`** wszystko inne, przez programy serwera w bwrap.

Odwzorowanie na kontrakt `docs/architecture/agent-nexus.md` (rozdziały „Rodzaje zadań — zamknięta lista `kind` (rozstrzygnięcie dla wszystkich usług)”, „`JobRequest` i `JobSpec` (wiele kroków programów)”, „Start bez kolejki i pojemność serwera (decyzja właściciela 04.10.2026)” i „`agent.service_program_allowlist`”) — nazwy `audio.speech`, `audio.transcribe`, `audio.composition`, `audio.music` są etykietą `job_type` zadania i wewnętrznym `media.renders.job_type`, nie `kind`. Każdy typ pracy to **jedno zadanie**; `limits.timeout_s` ≤ `max_timeout_s` wpisu listy dozwolonej `audio` (3600, dla `python-mowa`, `whisperx` i `kind=tool` `transcribe_audio` — 14 400; `docs/architecture/agent-nexus.md`, decyzja „Limit czasu zadania do 14 400 s wyłącznie dla wpisów listy dozwolonej”):

| Typ pracy `audio` (`job_type`) | Zadanie w `nexus-agent` (`steps[]`) | Kroki | `limits.timeout_s` | Warunek |
|---|---|---|---|---|
| `audio.speech` (synteza długa) | `kind=program`: `piper` albo `python-lektor-*` (tekst w `text_files{}`, ≤ 200 000 znaków — limit `docs/architecture/agent-nexus.md`; limit usługi 100 000) | 1 | ≤ 3600 | od kroku „Zadania w tle” |
| `audio.transcribe` (bez mówców) | `kind=tool`, `tool=transcribe_audio` z pakietu `nexus_audio_agent_tools` (`docs/architecture/agent-nexus.md` tabela narzędzi poz. 57), `arguments {cloud_file_id, language, formats[], word_timestamps}` | — | do 14 400 (jednostka `tool`: `RuntimeMaxSec` 14 460) | od kroków „Zadania w tle” i „Rejestr narzędzi z pakietów składników” |
| `audio.transcribe` (z mówcami) | `kind=program`: `whisperx` (`heavy=true`) | 1 | do 14 400 | od kroku „Zadania w tle” |
| `audio.composition` (spot, intro) | `kind=program`: `ffmpeg` (`loudnorm=print_format=json`, pomiar) — `ffmpeg` (graf `adelay`, `sidechaincompress`, `amix`, `afade`, `loudnorm` z wartościami pomiaru `{prev.measure.out}`) — `ffmpeg-normalize` (kontrola −16 LUFS / −1,5 dBTP) | 3 | ≤ 3600 | od kroku „Zadania w tle” |
| `audio.music` (instrumental) | `kind=program`: `python-stable-audio` (`heavy=true`, `generative=true`) — `ffmpeg-normalize` | 2 | ≤ 3600 | od kroku „Zadania w tle” |
| `audio.music` (piosenka) | `kind=program`: `acestep-ace-lm` — `acestep-ace-synth` (oba `heavy=true`, `generative=true`) — `ffmpeg-normalize` | 3 | ≤ 3600 | od kroku „Zadania w tle” |
| `media.operation` (`normalize`, `convert`, `trim`, `extract_audio`, `denoise`, `separate`) | `kind=program` z jednym programem | 1 | ≤ 3600 | od kroku „Zadania w tle” |
| `media.probe` (fala dźwięku) | `kind=program`: `audiowaveform` (`interactive=true`) | 1 | 60 | od kroku „Zadania w tle” |

Najdłuższy plan `audio` ma 3 kroki — limit kontraktu `docs/architecture/agent-nexus.md` (1–20) i walidacji `nexus_media` (8) wystarcza (uzgodnienie „Liczba kroków `steps[]` zadania wielokrokowego”). Pliki pośrednie (pomiar głośności, tekst piosenki z `acestep-ace-lm`) zostają w katalogu roboczym zadania i nie trafiają do Cloud użytkownika.

Programy ciężkie (`whisperx`, `acestep-*`, `demucs`, `python-lektor-*`, `python-stable-audio` — kolumna `heavy_allowed` listy dozwolonej `audio`, `docs/architecture/agent-nexus.md`, rozdział „`agent.service_program_allowlist`”) mają w kroku `heavy=true`: startują od razu (bez kolejki i bez blokady `ciezki_model`) w jednostce przejściowej „ciężkiej” (20G, 1600%, `docs/architecture/agent-nexus.md`, rozdział „Limity jednostek przejściowych”).

| Operacja | Program serwera (katalog `dzwiek`, chyba że wskazano) | Tryb | Uwagi |
|---|---|---|---|
| synteza krótka (tryb głosowy) | biblioteka `piper-tts` z modelami `$DANACO_NEXUS_2_MODELS_DIR/piper` | w procesie | p95 < 1 s dla 200 znaków (cel) |
| transkrypcja krótka (tryb głosowy) | biblioteka `faster-whisper` z `$DANACO_NEXUS_2_MODELS_DIR/whisper-large-v3-turbo` | w procesie | `beam_size=1`, VAD jak w `voice.py` |
| synteza długa, szybka | `piper` | zadanie `program` (`job_type=audio.speech`) | `--sentence_silence`, `--length_scale` |
| synteza długa, jakościowa | `python-lektor-lekkie`, `python-lektor-chatterbox`, `python-lektor-voxcpm`, `python-lektor-f5` | zadanie `nexus-agent` (ciężkie, `lektor-`) | `chatterbox` RTF ok. 3 na CPU (opis programu) |
| klon głosu | `python-lektor-chatterbox`, `python-lektor-voxcpm` (z próbki) | zadanie `nexus-agent` | tylko z rekordem zgody (decyzja „Klony głosu tylko z rekordem zgody”); `lektor-omnivoice` wykluczony (opis: „niekomercyjnie”) |
| transkrypcja pliku | narzędzie `transcribe_audio` (pakiet `nexus_audio_agent_tools`) uruchamiające `transcribe_worker.py` interpreterem `whisper_python` (faster-whisper, model `$DANACO_NEXUS_2_MODELS_DIR/mowa`) | zadanie `tool` (`job_type=audio.transcribe`) | port `transkrypcja_proces.py`; limit 4 h (`timeout_s=14400`, `docs/architecture/agent-nexus.md`, decyzja „Limit czasu zadania do 14 400 s wyłącznie dla wpisów listy dozwolonej”; decyzja „Transkrypcja plików do 3 h z limitem zadania 4 h”) |
| transkrypcja z mówcami i czasami słów | `whisperx` (`--model turbo --diarize`) | zadanie `nexus-agent` (ciężki) | `HF_HOME` według opisu programu |
| spot, intro, miks, ściszanie pod lektorem | `ffmpeg` (`adelay`, `sidechaincompress`, `amix`, `afade`), `ffmpeg-normalize` | zadanie `program` (`job_type=audio.composition`) | graf z `nexus_media.ffmpeg` |
| głośność EBU R128 | `ffmpeg-normalize` | zadanie `program` (`job_type=media.operation`) | −16 LUFS, −1,5 dBTP (wzór kampanii) |
| konwersja, wycięcie, wyodrębnienie | `ffmpeg`, `sox`, `opusenc`, `lame`, `flac` | zadanie `nexus-agent` | — |
| odszumianie mowy | `deep-filter` | zadanie `nexus-agent` | — |
| rozdzielenie ścieżek | `demucs` | zadanie `nexus-agent` (ciężki) | — |
| muzyka instrumentalna i efekty | `python-stable-audio` | zadanie `nexus-agent` (ciężki) | do 120 s (opis programu) |
| piosenka z polskim wokalem | `acestep-ace-lm` — `acestep-ace-synth` | zadanie `nexus-agent` (ciężki, `acestep-`) | WAV/MP3 48 kHz |
| analiza tempa pod montaż | `aubio` | zadanie `nexus-agent` | znaczniki uderzeń dla osi czasu `video` |
| fala dźwięku do edytora | `audiowaveform` | zadanie `program` (`job_type=media.probe`) | JSON dla podglądu w `web/` |
| dopasowanie długości lektora | `rubberband` | zadanie `nexus-agent` | spot o zadanej długości |
| sygnał marki z kodu | `tone-render` | zadanie `nexus-agent` | intro dźwiękowe |

## 6. Model danych

Schemat `media` jak w architekturze `video` (ta sama definicja, baza `nexus_audio`). Tabele własne obszaru `audio`: `media.voices`, `media.voice_consents`, `media.transcripts`, `media.transcript_segments`; `audio` zapisuje też `media.projects` (`kind='audio'`), `media.timelines`, `media.renders` (`service='audio'`), `media.render_tasks`, `media.workspace_links` (`service='audio'`), `media.privacy_requests`, `media.audit_log` (`component='audio'`), `media.usage_outbox` (wyłącznie `audio`) oraz `app.event_outbox` i `app.processed_events` (`docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja”). Dane początkowe `media.voices`: z `VOICE_NAMES` w `voice.py` (`pl_PL-gosia-medium` — „Gosia”, `pl_PL-mc_speech-medium` — „Magda”, `pl_PL-darkman-medium` — „Marek”) oraz `bass`, `mls_6892` z `$DANACO_NEXUS_2_MODELS_DIR/piper/wszystkie-pl/pl/pl_PL/`. Głos wybrany przez użytkownika (uzgodnienie „Miejsce preferencji `glos`”, decyzja „Głos wybrany przez użytkownika w ustawieniach aplikacji `ai`”): źródłem prawdy są **ustawienia aplikacji `ai` w Nexus Home** (`nexus_home.app_settings`, `app_id='ai'`, pole `voice`, na przykład `"piper:pl_PL-gosia-medium"`, oraz `speech_speed`; schemat `nexus-ai/contracts/app-settings/ai.json` — `docs/architecture/ai.md`, decyzja „Ustawienia rozmowy głosowej jako ustawienie aplikacji `ai`”, `docs/architecture/home.md`, rozdział „Model danych”). `audio` go nie przechowuje: tryb głosowy Nexus AI przekazuje `voice` w każdym `POST /api/audio/v1/speech`, a BFF modułu `nexus-audio/web` (Lektor, Spot) czyta trasą wewnętrzną `GET /api/home/v1/internal/accounts/{sub}/apps/ai/settings` wartość początkową wyboru głosu. Bez `voice` usługa używa `default_voice_id` z `GET /api/audio/v1/config`. Wartość `voice` spoza `media.voices` (na przykład głos wyłączonego dostawcy Google) — `/speech` używa głosu domyślnego usługi i zwraca nagłówek `X-Voice-Fallback: <default_voice_id>`. `memory.preferences` nie przechowuje ustawień głosu (`docs/architecture/memory.md` D-23).

Odwzorowanie starych identyfikatorów `glos` (z `VOICE_NAMES` w `voice.py` i `voice_google.py`) na `media.voices.id` — dane `legacy_ids` w `GET /api/audio/v1/voices`, używane przez krok migracji „Przekazanie danych do migracji” (`docs/architecture/ai.md`) przy zapisie `app_settings[ai].voice`:

| Stara wartość `glos` | `media.voices.id` |
|---|---|
| `pl_PL-gosia-medium` | `piper:pl_PL-gosia-medium` |
| `pl_PL-mc_speech-medium` | `piper:pl_PL-mc_speech-medium` |
| `pl_PL-darkman-medium` | `piper:pl_PL-darkman-medium` |
| `google:<nazwa>` | `google:<nazwa>`, gdy dostawca Google włączony (decyzja „Dostawca Google Cloud TTS/STT domyślnie wyłączony”); inaczej `piper:pl_PL-gosia-medium` |
| wartość nieznana albo pusta | brak `voice` w `app_settings[ai]` (głos domyślny usługi) |

## 7. Prywatność: usunięcie konta i eksport (kontrakt `docs/architecture/overview.md`, załącznik „Usunięcie konta i eksport danych”, `docs/adr/0013-security-and-gdpr.md`, rozdziały „Usunięcie konta we wszystkich aplikacjach — jedna procedura” i „Eksport danych (art. 15 ust. 3 i art. 20 RODO)”)

`audio` jest odbiorcą fazy 1 procedury usunięcia konta (`nexus-identity`) i uczestnikiem eksportu; kod wspólny z `video` w `nexus_media.privacy`, każda usługa obsługuje wyłącznie swoje wiersze (`service='audio'`, `kind='audio'`).

| Element kontraktu | `audio` |
|---|---|
| Wyzwalacz usunięcia | zdarzenie `identity.account.deleted` (`subject`, `data.deletion_id`, `data.organization_ids`) z szyny, grupa `audio.events` (wiersz `audio` w `deletion_consumers`, faza 1); konto jest już zablokowane; idempotencja w `media.privacy_requests` i `app.processed_events` |
| Kolejność usuwania | 1) zadania `nexus-agent` są zatrzymane wcześniej przez `nexus-agent` (`stop-runs`) — `audio` oznacza otwarte `render_tasks` jako `cancelled`; 2) wysłanie niezaraportowanych wierszy `usage_outbox` do `nexus-billing` i zamknięcie otwartych rezerwacji sesji głosowych; 3) próbki głosu klonów w `Nexus/Audio/Glosy/` (przez API `nexus-cloud` tokenem usługi; silniki `chatterbox` i `voxcpm` klonują bez trenowania, z próbki referencyjnej — usługa nie przechowuje modelu klonu; wpis `voice_clone.sample_purged`); 4) `voices` (`kind='clone'`); 5) `transcript_segments`, `transcripts`; 6) `render_tasks`, `renders` (`service='audio'`), `timelines`, `projects` (`kind='audio'`); 7) `workspace_links`, `usage_outbox`; pozostałe pliki w `Nexus/Audio/` usuwa `cloud` jako osobny odbiorca. `voice_consents` **nie są usuwane** (uzgodnienie „Retencja i los rekordu zgody na klon przy usunięciu konta”) |
| Potwierdzenie | `POST /api/identity/v1/internal/deletions/{sub}/receipts/audio` (`result=deleted`, `counts`) tokenem `nexus-audio-service`; konto bez danych — to samo potwierdzenie; błąd — brak potwierdzenia, informacyjne `audio.account.purge_failed`, zdarzenie wraca do ponowienia; metryka `nexus_audio_account_purges_total{result}`, wpis `account.purged` w `media.audit_log` |
| Dowód zgody na klon | rekord `media.voice_consents` (wersja zaakceptowanego regulaminu i treść oświadczenia z pola wyboru, `speaker_name`, `granted_at`, `revoked_at`, oświadczenie) zostaje po usunięciu konta; `platforma` w fazie 2 zastępuje `user_id` pseudonimem HMAC; retencja: czas istnienia klonu + 3 lata od cofnięcia (`docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych”, wymaganie „retencja rekordu zgody”), potem usunięcie zadaniem `retencja` rolą `nexus_audio_maintenance` (metryka `nexus_audio_retention_deleted_total{object="voice_consent"}`) |
| Eksport — wyzwalacz | `identity.account.export_requested` z `audio` w `required_parts`, termin `deadline` (72 h) |
| Eksport — część | archiwum ZIP części `audio`: `transcripts/<transcript_id>.json` (metadane + segmenty z czasami i mówcami), `transcripts/<transcript_id>.srt`, `.vtt`, `.txt` (generowane z segmentów przez `nexus_media.subtitles`), `projects/<project_id>/project.json` i `timeline-v<n>.json` (spoty, intro), `voices/clones.json` (wykaz klonów i zgód bez próbek: osoba, daty udzielenia i cofnięcia, skrót dokumentu zgody, odnośniki Cloud), `jobs.json` (historia prac z wynikami jako ścieżki Cloud), `README.txt`; przesłanie `PUT /api/identity/v1/internal/exports/{export_id}/parts/audio` z nagłówkiem `Repr-Digest` |
| Eksport — potwierdzenie | przyjęcie części przez `nexus-identity` (odpowiedź `201` trasy `parts/audio`); błąd — ponowienie do terminu |
| Kryterium | test kontraktowy `prywatnosc` z pakietu `docs/adr/0013-security-and-gdpr.md` (krok „Dostosowanie 9 usług Premium do kontraktu prywatności”) zielony w CI `nexus-audio` (krok „Kontrakt prywatności”); `audio` w E2E `repozytorium/testy-e2e/usuniecie-konta.spec.ts` (krok „E2E usunięcia konta i eksportu na całym ekosystemie”) i `eksport.spec.ts` |

## 8. Zależności od innych składników


| Składnik | Co `audio` bierze | Interfejs |
|---|---|---|
| `video` (`docs/architecture/video.md`) | pakiet `nexus-media-core` (oś czasu, graf `ffmpeg`, napisy, definicja schematu `media` z migracjami uruchamianymi przez `nexus-audio` na bazie `nexus_audio`) | wheel z produkcji wewnętrznej `nexus-video` |
| `agent-nexus` (`docs/architecture/agent-nexus.md`) | zadania `kind=program` z `steps[]` (najwyżej 8 kroków w szablonach; programy `dzwiek`, `wideo`) i `kind=tool` (`transcribe_audio` z pakietu `nexus_audio_agent_tools`), ciężkie modele bez kolejki, piaskownica, oznaczanie pochodzenia, rezerwacja i rozliczenie z `billing.service=audio`; `limits.timeout_s` do 14 400 dla transkrypcji (`max_timeout_s` wpisów `python-mowa`, `whisperx`, decyzja „Limit czasu zadania do 14 400 s wyłącznie dla wpisów listy dozwolonej”); `agent.task.cancelled` na szynie; lista dozwolona z `allowlist/audio.yaml`; ładowanie pakietu z punktu wejścia `nexus_agent.tools`; zatrzymanie zadań konta w procedurze usunięcia | `POST/GET /api/agent/v1/tasks`, `/events`, `/cancel`; kroki „Rozliczenie”, „Zdarzenia agent.*”, „Zadania w tle” i „Rejestr narzędzi z pakietów składników” |
| `ai` (`docs/architecture/ai.md`) | odbiorca: klient `VoiceMode.tsx`/`useDyktowanie.ts` woła `audio` przez proxy BFF `nexus-ai` (`/api/ai/v1/voice/*`) z `X-Run-Id`, `X-Conversation-Id`; schemat ustawień `contracts/app-settings/ai.json` z polem `voice`; migracja `glos` w kroku „Przekazanie danych do migracji” z tabelą `legacy_ids`; przekierowanie `/api/voice/*` — `/api/ai/v1/voice/*` (`api/compat.py`) | `POST /api/audio/v1/speech` (strumień), `POST /api/audio/v1/transcriptions`, `GET /api/audio/v1/voices`, `GET /api/audio/v1/config`; kroki „Tryb głosowy i dyktowanie” i „Przekazanie danych do migracji” |
| `cloud` | wejścia i wyniki `Nexus/Audio/`; próbki klonów `Nexus/Audio/Glosy/` | WebDAV/API |
| `memory` (`docs/architecture/memory.md`) | odbiorca transkryptów za zgodą (indeksowanie, usunięcie indeksu) | zdarzenia `audio.transcript.completed`, `audio.transcript.deleted`; bez zależności od kroków „Preferencje” i „Narzędzie migracji danych dla r10” planu `memory` (uzgodnienie „Miejsce preferencji `glos`”) |
| `studio` (`docs/architecture/studio.md`) | katalog biblioteki serwera, dział `media` (muzyka z licencją i podpisem autora) — `docs/architecture/studio.md`, decyzja „Biblioteka zasobów serwera” | `GET /api/studio/v1/internal/library/search?dzial=media`; `GET …/internal/library/items/{item_id}`; krok „Biblioteka” planu `studio` |
| `workspace` (`docs/architecture/workspace.md`) | rola członka przestrzeni dla transkryptów i projektów audio dołączonych do przestrzeni | `GET /api/workspace/v1/internal/access`; `audio` udostępnia `GET /api/audio/v1/internal/resources/.../access` |
| `home` (`docs/architecture/home.md`) | trasy powłoki BFF (`docs/architecture/overview.md`, załącznik „Rejestr aplikacji”); ustawienia aplikacji `ai` (`voice`) czytane przez BFF `nexus-audio` trasą wewnętrzną; wpis `audio` w `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`) | `GET /api/home/v1/internal/accounts/{sub}/apps/ai/settings`; kroki „Kontekst powłoki i API wewnętrzne powłoki” i „Ustawienia aplikacji” planu `home` |
| `docs/adr/0013-security-and-gdpr.md` | `audit_log`; CZ-11 i CZ-18 w rejestrze czynności, DPIA klonów, wymagania z rozdziału „Klony głosu, licencje modeli, oznaczanie treści AI” | `r13.27` **blokuje krok „Klony głosu za zgodą”**; kroki `r13.03` i „Dostosowanie 9 usług Premium do kontraktu prywatności” |
| `tozsamosc` | jak w `video`: tokeny, zakres `nexus.audio`, klienci `nexus-audio-web` i `nexus-audio-service`, wymiana tokenu RFC 8693 (proxy BFF `nexus-ai` z `audience=nexus-audio`); procedura usunięcia konta i eksport | OIDC; zdarzenia `identity.account.deleted`, `identity.account.export_requested`; trasy `receipts/audio` i `parts/audio`; wiersz `audio` w `deletion_consumers` |
| `platnosci` | cennik do kosztorysu (`credit-rates?service=audio`); rezerwacje sesji głosowych i raport zużycia tras synchronicznych (`service=audio`, `units.chars`, `units.audio_s`); zdarzenia salda `billing.credits.exhausted`, `billing.credits.topped_up` | `POST /api/billing/v1/internal/credit-reservations`, `…/{reservation_id}/heartbeat`, `…/capture`, `…/release` (`docs/architecture/billing.md`, rozdział „Trasy usług /api/billing/v1/internal/... (port wewnętrzny)”) |
| `design`, `platforma` | jak w `video` | jak wyżej |

## 9. Migracja kodu


| Ścieżka źródłowa (względem kodu Nexusa AI 1.0) | Miejsce docelowe | Rodzaj |
|---|---|---|
| `backend/nexus/voice.py` (`VoiceEngine`, `_synthesize`, `VOICE_NAMES`) | `nexus-audio/apps/api/nexus_audio/engines/{piper_engine,whisper_engine}.py`, dane `media.voices` | przenieść |
| `backend/nexus/voice_google.py` | `nexus-audio/apps/api/nexus_audio/engines/google_provider.py` | przenieść (domyślnie wyłączony, decyzja „Dostawca Google Cloud TTS/STT domyślnie wyłączony”) |
| `backend/nexus/api/voice.py` (`/config`, `/transcribe`, `/speak`: wywołania `VoiceEngine`, plik tymczasowy, pusty tekst przy uszkodzonym nagraniu, limity 25 MB i 1200 znaków) | `nexus-audio/apps/api/nexus_audio/api/realtime.py` (`/config`, `/transcriptions`, `/speech`) | przenieść w całości — w `nexus-ai` nie zostaje nic z głosu po stronie serwera (`docs/architecture/ai.md`, decyzja „Głos przez proxy BFF do `nexus-audio`”); `nexus-ai` zostawia proxy BFF `/api/ai/v1/voice/*` i przekierowanie `307` w `api/compat.py` do przełączenia (`docs/adr/0010-start-without-data-migration.md`) |
| `backend/nexus/voice.py` (`spoken_text`, `MARKDOWN`) | `nexus-audio/apps/api/nexus_audio/spoken_text.py` | przenieść; czyszczenie tekstu wykonuje `/speech` przed syntezą |
| `backend/nexus/tools/speech.py` (`timestamp`, `to_srt`, `to_text`) | `nexus-video/packages/media-core/nexus_media/subtitles/` | wydzielić (wspólne z `video`) |
| `backend/nexus/tools/speech.py` (`transcribe_audio`) | `nexus-audio/packages/agent-tools/transcribe_audio.py` (pakiet `nexus_audio_agent_tools`, wykonanie `kind=tool` w `nexus-agent`, `docs/architecture/agent-nexus.md` poz. 57) + zlecanie z `nexus-audio/apps/api/nexus_audio/api/jobs.py` | przenieść (z rejestru Nexus AI usunąć) |
| `backend/nexus/tools/transkrypcja_proces.py` | `nexus-audio/packages/agent-tools/transcribe_worker.py` | przenieść bez zmian protokołu (JSON na stdout, `POSTEP` na stderr — mapowany na `task.progress` `docs/architecture/agent-nexus.md`) |
| `backend/nexus/config.py` (`voice_stt_model_dir`, `voice_tts_dir`, `voice_default`, `voice_google_key_file`, `voice_threads`, `voice_warm_up`, `whisper_python`, `whisper_model_dir`) | `nexus-audio/apps/api/nexus_audio/settings.py` (`DANACO_NEXUS_2_AUDIO_*`) | przenieść |
| `backend/pyproject.toml` (`faster-whisper>=1.2,<2`, `piper-tts>=1.3,<2`) | `nexus-audio/pyproject.toml` | przenieść |
| `backend/tests/test_speech.py` | `nexus-audio/tests/` | przenieść |
| `frontend/src/modules/studio/index.tsx` („Nagranie” dla audio: `transcribe`, `subtitles`, `summary`, `extract_audio`, `normalize`, `trim`/`convert` audio) | `nexus-audio/apps/web/src/nagranie/` | wydzielić; `summary` przez przebieg Agenta Nexus |
| semantyka usuniętego `audio_compose` (`CHANGELOG.md` w. 677–683) | `nexus-audio` (`/compositions`) na `nexus_media.ffmpeg` | zbudować od nowa |
| `backend/nexus/biblioteki_serwera.py` (manifest działu „media”), `tools/zasoby.py` (`asset_library`, dział „media”, katalog „muzyka”) | `nexus-studio` (`apps/api/nexus_studio/library/`, `docs/architecture/studio.md`, decyzja „Biblioteka zasobów serwera”) — wszystkie działy; `nexus-audio/apps/api/nexus_audio/api/library.py` tylko filtruje wyniki Studio | przenosi `docs/architecture/studio.md`; `audio` nie przenosi kodu katalogu |
| `backend/nexus/agent/prompt.py` (lektor po polsku, transkrypcja z mówcami, muzyka ACE-Step) | `nexus-audio/packages/agent-tools/tools.py` (opisy narzędzi pakietu `nexus_audio_agent_tools`) | wydzielić |
| `frontend/src/voice/VoiceMode.tsx`, `useDyktowanie.ts`, `player.ts`, `sentences.ts` | zostają w `ai` (`nexus-ai/frontend/src/voice/`, `docs/architecture/ai.md`) | odwołanie — klient przez proxy BFF `/api/ai/v1/voice/*` do `/api/audio/v1/transcriptions` i `/speech` z `X-Run-Id` (krok „Tryb głosowy i dyktowanie”) |

## 10. Obserwowalność


| Metryka | Typ | Etykiety |
|---|---|---|
| `nexus_audio_http_requests_total`, `nexus_audio_http_request_duration_seconds` | licznik, histogram | `route`, `method`, `status_class` (`docs/adr/0012-observability.md`, rozstrzygnięcie o etykietach metryk HTTP) |
| `nexus_audio_speech_realtime_seconds` | histogram | `voice`, `engine` |
| `nexus_audio_transcription_realtime_seconds` | histogram | `engine` |
| `nexus_audio_speech_chars_total` | licznik | `engine`, `mode` (`realtime`, `job`), `caller` (`ai`, `audio-web`) — do uzgadniania z sumą `units.chars` zaraportowaną do `nexus-billing` |
| `nexus_audio_usage_outbox_pending`, `nexus_audio_usage_reported_total` | wskaźnik, licznik | `route` (`speech`, `transcriptions`), `result` |
| `nexus_audio_transcribed_audio_seconds_total` | licznik | `engine`, `diarized` |
| `nexus_audio_jobs_total` | licznik | `kind`, `status` |
| `nexus_audio_model_loaded` | wskaźnik | `model` |
| `nexus_audio_credits_charged_total` | licznik | `job_type` (wartość z `agent.task.completed`) |
| `nexus_audio_retention_deleted_total` | licznik | `object` (`clone_sample`, `voice_consent`, `transcript`) — standard `docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych” |

SLO (zgodne z `docs/architecture/ai.md`, rozdział „Model danych (PostgreSQL, schemat `ai`)”): `/speech` do pierwszego bajtu strumienia p95 ≤ 700 ms, całość p95 < 1,5 s dla tekstu ≤ 200 znaków; `/transcriptions` p95 ≤ 2,5 s dla nagrania ≤ 15 s; dostępność tras synchronicznych 99,5% (tryb głosowy Nexus AI od nich zależy); `media.usage_outbox` bez wiersza starszego niż 15 min (alert `UsageOutboxStuck`). Gotowość (`doctor`, `/health/ready`): modele z `config` obecne i wczytane (503 do chwili `nexus_audio_model_loaded == 1` — `docs/adr/0012-observability.md` `r12.35`), `piper` i `whisperx` w katalogu ze statusem `dziala`.

## 11. Bezpieczeństwo i limity


| Obszar | Ustalenie |
|---|---|
| Dostęp i izolacja | wyłącznie Premium, zakres `nexus.audio`; cudze transkrypty, głosy, zadania — 404 |
| Dane trybu głosowego | nagranie w pliku tymczasowym w katalogu roboczym usługi, usuwane po rozpoznaniu (jak dziś `NamedTemporaryFile`); tekst i dźwięk nie są zapisywane ani logowane (dziennik: tylko rozmiar i czas) |
| Dostawca zewnętrzny | Google Cloud TTS/STT (`voice_google.py`) przekazuje głos użytkownika poza serwer — domyślnie wyłączony do decyzji właściciela (decyzja „Dostawca Google Cloud TTS/STT domyślnie wyłączony”, `docs/adr/0013-security-and-gdpr.md` decyzja 19) |
| Klony głosu | wymagane: próbka; zgoda — zaakceptowany przy rejestracji regulamin (pole wyboru; zgoda na przetwarzanie głosu i wizerunku), a dla głosu innej osoby dodatkowo pole wyboru oświadczenia użytkownika o zgodzie tej osoby (bez przesyłania dokumentu zgody — decyzja właściciela 04.10.2026); zgoda cofalna; wynik oznaczony jako treść AI (wymaganie 5); klon widoczny tylko dla właściciela, bez `org_id` (wymaganie 4); nieudostępnialny w przestrzeniach Workspace; brak funkcji rozpoznawania mówcy (wymaganie 8, reguła semgrep w kontroli jakości). Funkcja włączona od pierwszego wydania; DPIA `nexus-home/docs/zgodnosc/dpia/klony-glosu.md` sporządza zespół w `r13.27` jako dokument, nie jako blokadę |
| Wymagania `docs/adr/0013-security-and-gdpr.md` dla klonów (rozdział „Klony głosu, licencje modeli, oznaczanie treści AI”, przyjęte bez zmian) | Wymaganie 1 rekord zgody; wymaganie 2 rekord niezmienny poza `revoked_at` (uprawnienia kolumnowe roli `nexus_audio_app`); wymaganie 3 cofnięcie albo `cloud.file.deleted` — `voices.active=false` w ≤ 60 s, próbka i `model_ref` usunięte w ≤ 24 h; wymaganie 4 tylko właściciel; wymaganie 5 znacznik pochodzenia; wymaganie 6 3 aktywne klony; wymaganie 7 silniki `python-lektor-chatterbox`, `python-lektor-voxcpm` z `commercial_ok=true` w `modele.yaml`, `lektor-omnivoice` wykluczony; wymaganie 8 brak rozpoznawania mówcy; wymaganie 9 retencja rekordu zgody: czas istnienia klonu + 3 lata od cofnięcia; wymaganie 10 DPIA jako dokument (bez blokady włączenia — decyzja właściciela 04.10.2026). Kwalifikacja: głos jest daną osobową osoby nagranej; art. 9 RODO dopiero przy rozpoznawaniu osoby (wymaganie 8) — podstawa `art6_1a`. Otwarte (propozycja, decyzja właściciela): klon nieużywany 12 miesięcy — dezaktywacja i usunięcie próbki z powiadomieniem 14 dni wcześniej |
| Treść generowana | wyniki syntezy i muzyki generowanej oznaczane znacznikiem pochodzenia (fakt 10, AI Act art. 50 ust. 2) |
| `audit_log` | `media.audit_log` (`component='audio'`, model `docs/adr/0013-security-and-gdpr.md`, rozdział „Model wpisu (jeden DDL w 25 repozytoriach, migracja wzorcowa w `nexus-security`)”, ta sama transakcja), akcje z katalogu `docs/adr/0013-security-and-gdpr.md`, rozdział „Katalog działań rejestrowanych (minimum)”: `transcript.deleted`, `voice_clone.created` (z `consent_id` i skrótem dokumentu zgody), `voice_clone.revoked`, `voice_clone.deactivated`, `voice_clone.sample_purged`; `project.deleted` (projekty audio), `account.purged`; trasy wewnętrzne: `…/access` z zakresem `nexus.audio.internal`; RLS na tabelach z `user_id` |
| Retencja | transkrypty do usunięcia przez użytkownika albo w procedurze usunięcia konta (konsument `identity.account.deleted`, rozdział „Prywatność: usunięcie konta i eksport”); segmenty usuwane kaskadowo; próbki klonów do cofnięcia zgody, usunięcia klonu albo konta (≤ 24 h); rekord zgody według wymagania „retencja rekordu zgody”; `usage_outbox` 13 miesięcy po raporcie; po utracie Premium dane tylko do odczytu (`docs/adr/0013-security-and-gdpr.md`, rozdział „Utrata Premium — jedna oś czasu”), eksport przez `nexus-identity`; pliki wynikowe w Cloud użytkownika |
| Licencje | katalog muzyki podaje licencję i podpis autora (`incompetech-kevin-macleod` — CC BY 4.0, wymagany podpis autora; `kenney-music-jingles` — CC0); programy z ograniczeniem niekomercyjnym wykluczone |

| Limit (techniczny, `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów”) | Personal Premium | Professional, Business, Ultra AI |
|---|---|---|
| `/speech` | 1200 znaków na żądanie, 60 żądań/min | jak wyżej |
| `/transcriptions` (synchroniczna) | 25 MB na żądanie, 60 żądań/min | jak wyżej |
| synteza w zadaniu | 100 000 znaków na zadanie | jak wyżej |
| transkrypcja pliku | 3 h nagrania na plik, `limits.timeout_s` 14 400 (4 h, fakt 6; `docs/architecture/agent-nexus.md`, decyzja „Limit czasu zadania do 14 400 s wyłącznie dla wpisów listy dozwolonej”) | jak wyżej |
| muzyka | 120 s instrumental, 240 s piosenka | jak wyżej |
| zadania w trakcie | bez limitu planu i bez kolejki — każde zadanie startuje od razu, pracę ogranicza zakres kredytów (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów”) | jak wyżej |
| klony głosu | 3 aktywne | 5 |

Kredyty — jedno źródło rozliczenia na rodzaj pracy (uzgodnienie „Podwójne rozliczanie trybu głosowego”, decyzja „Rozliczenie trybu głosowego i dyktowania wyłącznie w `nexus-audio`”, decyzja „`video` nie raportuje zużycia, `audio` raportuje trasy synchroniczne”):

| Praca | Kto raportuje zużycie do `nexus-billing` | Jednostki | `audio` raportuje? |
|---|---|---|---|
| tryb głosowy i dyktowanie Nexus AI (`/speech`, `/transcriptions` wołane przez proxy BFF `nexus-ai` z `X-Run-Id`, `X-Conversation-Id`) | **`nexus-audio`**: rezerwacja sesji głosowej `POST /api/billing/v1/internal/credit-reservations` (`service="audio"`, jedna na konto rozliczeniowe i `X-Conversation-Id`, ważna 15 min, przedłużana `heartbeat`); wiersz `media.usage_outbox` z `reservation_id` na każde żądanie; wysyłka `POST /api/billing/v1/internal/credit-reservations/{reservation_id}/capture` `{service:"audio", units, run_id, conversation_id}` z `Idempotency-Key: audio:<request_id>`; po 15 min bez żądań `capture` z `final: true` albo `release` (`docs/architecture/ai.md`, decyzja „Głos przez proxy BFF do `nexus-audio`”, `docs/architecture/billing.md`, rozdział „Trasy usług /api/billing/v1/internal/... (port wewnętrzny)”) | `chars` (synteza), `audio_s` (rozpoznawanie) | **tak** — jedyne źródło zużycia głosu |
| odsłuch próbny głosu w interfejsie `audio` (`/speech`, ≤ 200 znaków) | nikt — bez opłaty, limit 60 żądań/min | — | nie |
| synteza długa, transkrypcja pliku, kompozycja, muzyka, operacje | `nexus-agent`: rezerwacja przy `POST /tasks` i raport po zadaniu z `billing {service:"audio", units}` (`docs/architecture/agent-nexus.md`, rozdział „`JobRequest` i `JobSpec` (wiele kroków programów)”, krok „Rozliczenie”) | `chars` (synteza), `audio_s` (transkrypcja, operacje), `output_s` (muzyka, kompozycje), klasa silnika (`piper` tańszy od lektorów jakościowych), `machine_seconds` | nie — `audio` liczy tylko kosztorys z cennika `GET /api/billing/v1/internal/credit-rates?service=audio` |

Stawki ustala cennik `nexus-billing` (`docs/architecture/billing.md` część P, `docs/adr/0014-pricing-and-funnel.md`). Nie istnieje ścieżka, w której ta sama praca jest raportowana przez dwa składniki: tryb głosowy nie tworzy zadań w `nexus-agent` (raportuje go wyłącznie `audio` z `media.usage_outbox`), a zadania w tle nie przechodzą przez trasy synchroniczne (raportuje je wyłącznie `nexus-agent`); `nexus-ai` nie raportuje głosu (`docs/architecture/ai.md`, decyzja „Głos przez proxy BFF do `nexus-audio`”). Odmowa rezerwacji sesji (402 `brak-kredytow`) jest przekazywana bez zmian; znacznik salda z `billing.credits.exhausted` (pamięć podręczna, odświeżana `billing.credits.topped_up`) pozwala odrzucić żądanie przed próbą rezerwacji.

## 12. Bezpieczeństwo i dane osobowe — wymagania `docs/adr/0013-security-and-gdpr.md` dla składnika

Wymagania z opracowania „Bezpieczeństwo i RODO ekosystemu Nexus” (`docs/adr/0013-security-and-gdpr.md`), odfiltrowane do wierszy dotyczących składnika. Zasady wspólne dla wszystkich usług (izolacja kont, `audit_log`, retencja, procedura usunięcia konta i eksportu) — `docs/architecture/overview.md`, załącznik „Usunięcie konta i eksport danych”, i `docs/adr/0013-security-and-gdpr.md`.

### 12.1 Granice zaufania ekosystemu (`docs/adr/0013-security-and-gdpr.md`, rozdział „Granice zaufania”)

| Nr | Granica | Strona mniej zaufana — bardziej zaufana | Kanał |
|---|---|---|---|
| Granica 16 | materiał osoby trzeciej — usługi twórcze | próbka głosu i oświadczenie użytkownika o zgodzie osoby nagranej (pole wyboru), zdjęcia twarzy — `audio`, `studio`, `video` | `POST /api/audio/v1/voices/clones`, renderowanie w kolejce `nexus-agent` (decyzja „Klony głosu tylko z rekordem zgody”) |

### 12.2 Model zagrożeń STRIDE (`docs/adr/0013-security-and-gdpr.md`, rozdział „Model zagrożeń STRIDE”)

| Nr | Granica | S/T/R/I/D/E | Zagrożenie | Przeciwdziałanie | Składnik odpowiedzialny | Sprawdzenie | Audyt |
|---|---|---|---|---|---|---|---|
| 56 | Granica 16 | S | klonowanie głosu osoby bez jej zgody (podszycie się, oszustwo „na wnuczka”) | klon wyłącznie z rekordem `media.voice_consents` (oświadczenie użytkownika z pola wyboru, oświadczenie użytkownika, `speaker_name`), klon widoczny tylko dla właściciela, cofalny; limit 3 klonów Premium; każdy wynik klonu oznaczony jako treść AI; regulamin i polityka dopuszczalnego użycia zakazują podszywania się (rozdział „Model zagrożeń STRIDE”) | `audio` | test kroku „Klony głosu za zgodą”: żądanie bez `consent_cloud_file_id` — 422; po cofnięciu zgody synteza — 409 `konflikt` (`conflict` = `voice_revoked`); wynik syntezy klonem ma znacznik IPTC `trainedAlgorithmicMedia` | — (decyzja „Klony głosu tylko z rekordem zgody”) |
| 57 | Granica 16 | I | próbka i model głosu (dane osobowe osoby trzeciej, potencjalnie biometryczne) dostępne poza kontem lub trwające po cofnięciu zgody | próbka i osadzenie głosu w katalogu konta, dostęp tylko przez `audio`; cofnięcie zgody lub usunięcie pliku zgody w Cloud (`cloud.file.deleted`) — dezaktywacja w ≤ 60 s i usunięcie próbki oraz osadzenia w ≤ 24 h; retencja rekordu zgody według `docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych”; DPIA (rozdział „Klony głosu”) | `audio` | test: `DELETE /api/audio/v1/voices/clones/{id}` — po 24 h (czas symulowany) brak pliku próbki i `model_ref`; rekord zgody bez próbki z `revoked_at` | — |
| 58 | Granica 16 | R | brak dowodu zgody osoby nagranej przy sporze | rekord zgody niezmienny (tylko `revoked_at`), wersja zaakceptowanego regulaminu i treść oświadczenia z pola wyboru zapisany w rekordzie, wpisy `audit_log` `voice_clone.created`, `voice_clone.revoked` | `audio` | test: próba `UPDATE media.voice_consents SET speaker_name=…` rolą aplikacji — błąd uprawnień | — |
| 59 | Granica 17 | T | użycie w płatnej usłudze wag o licencji niekomercyjnej (FLUX.1 Kontext [dev], `bria-rmbg` w `rembg`, `lektor-omnivoice`) albo programu wymagającego licencji (Remotion) | rejestr `modele.yaml` w `nexus-agent` (plik wag, licencja, `commercial_ok`, źródło karty); kontrola rejestru szablonów odrzuca szablon usługi Premium odwołujący się do pliku wag lub programu bez `commercial_ok=true`; przegląd licencji przy każdym nowym pliku wag | `agent-nexus` (rejestr), `studio`, `video`, `audio` | `sprawdz-licencje-modeli.py` w kontroli jakości `nexus-agent`: szablon z `flux-kontext` — kod ≠ 0; wszystkie szablony `studio.*`, `video.*`, `audio.*` — wagi z `commercial_ok=true` | — (`docs/architecture/studio.md` ryzyka, `docs/architecture/video.md`, decyzja „`remotion` poza usługą do decyzji właściciela”) |
| 60 | Granica 17 | R | treść wygenerowana przez AI bez oznaczenia (AI Act art. 50 ust. 2, stosowany od 2.08.2026) i deepfake bez ujawnienia (art. 50 ust. 4) | każdy wynik kroku generatywnego oznaczany w kolejce `nexus-agent` (`pochodzenie.oznacz`): IPTC `DigitalSourceType=trainedAlgorithmicMedia` (obraz, wideo), znacznik w metadanych audio; etap 2 — manifest C2PA (decyzja 20, certyfikat); render wyłącznie z materiałów użytkownika bez oznaczenia; regulamin nakłada na użytkownika obowiązek ujawnienia deepfake | `agent-nexus`, `studio`, `video`, `audio` | test na każdym szablonie generatywnym: `exiftool -XMP-iptcExt:DigitalSourceType` = `…/trainedAlgorithmicMedia`; dla audio `ffprobe -show_format` zawiera znacznik pochodzenia | — (`docs/architecture/studio.md` fakty wyjściowe, `docs/architecture/video.md` fakt 10) |
| 61 | Granica 17 | I | zasoby z licencją wymagającą podpisu autora lub niekomercyjne trafiają do materiału klienta bez informacji | filtr `license=commercial` domyślnie, pole `license` w `studio.assets`, plik `.licencja.txt` przy imporcie, `outputs[].attribution` dla muzyki CC BY | `studio`, `audio`, `video` | test: wynik z utworem `incompetech-kevin-macleod` ma `attribution_required=true` i komunikat w interfejsie | — |

### 12.3 Katalog działań rejestrowanych (minimum) (`docs/adr/0013-security-and-gdpr.md`, rozdział „Katalog działań rejestrowanych (minimum)”)

| Składnik | `action` |
|---|---|
| `audio` | `asset.deleted_permanently`, `project.deleted`, `transcript.deleted`, `voice_clone.created` (z `consent_id`, wersją regulaminu i oświadczeniem z pola wyboru), `voice_clone.revoked`, `voice_clone.deactivated` (skutek `cloud.file.deleted`), `voice_clone.sample_purged`, `account.purged` |

### 12.4 Retencja danych na składnik (`docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych”)

| Składnik | Dane | Okres | Mechanizm / podstawa |
|---|---|---|---|
| `studio`, `video`, `audio` | wyniki (w Cloud `Nexus/<Usługa>/`) | jak pliki Cloud; pliki pośrednie renderów usuwane po zadaniu | — |
| `video`, `audio` | podglądy klatek; katalog roboczy zadania | 24 h; usuwany po zakończeniu | `docs/architecture/video.md` |
| `audio` | próbka głosu i model klonu (`media.voices.model_ref`, plik próbki) | do cofnięcia zgody lub usunięcia klonu; po cofnięciu usunięcie próbki i osadzenia w ≤ 24 h | `docs/adr/0013-security-and-gdpr.md`, rozdział „Klony głosu”; decyzja „Klony głosu tylko z rekordem zgody” |
| `audio` | rekord zgody na klon (`media.voice_consents`: `speaker_name`, wersja zaakceptowanego regulaminu i treść oświadczenia z pola wyboru, `granted_at`, `revoked_at`) bez próbki | czas istnienia klonu + 3 lata od cofnięcia (nowe — dowód zgody w razie roszczeń z naruszenia dóbr osobistych; do potwierdzenia przez radcę) | art. 5 ust. 2, art. 6 ust. 1 lit. f RODO |
| `audio` | próbka jako plik w Cloud użytkownika | według decyzji użytkownika (pliki należą do jego Cloud); usunięcie pliku — dezaktywacja klonu | `cloud.file.deleted` |
| `audio` | transkrypty | do usunięcia przez użytkownika lub konta | `docs/architecture/video.md` |

### 12.5 Utrata Premium — jedna oś czasu dla wszystkich usług Premium (`docs/adr/0013-security-and-gdpr.md`, rozdział „Utrata Premium — jedna oś czasu”)

| Dzień | Stan | Powiadomienie (`docs/adr/0007-notifications.md`) | Dotyczy |
|---|---|---|---|
| 0 | dane tylko do odczytu, eksport i usuwanie dostępne; przetwarzanie zatrzymane (indeksowanie, automatyzacje `paused`/`plan_inactive`, przebiegi odrzucane 402); publikacje Builder wycofane po karencji z `docs/adr/0014-pricing-and-funnel.md`, instancje `suspended` | e-mail i centrum powiadomień: termin usunięcia, odnośnik do eksportu | `memory`, `agents`, `agent-nexus`, `builder`, `workspace`, `studio`, `video`, `audio`, `ai` |

### 12.6 Kontrakt prywatności — trasy i zdarzenia na składnik (`docs/adr/0013-security-and-gdpr.md`, rozdział „Co usuwa każdy odbiorca”)

| Składnik | Odbiorca usunięcia | Usuwa | Zatrzymanie przebiegów | Część eksportu (zawartość, formaty) | Trasa użytkownika w opracowaniu (zostaje) | Potwierdzenie informacyjne |
|---|---|---|---|---|---|---|
| `audio` | faza 1 | `media.*` z `service='audio'`, transkrypty, klony (`media.voices` `kind=clone`) z próbkami; rekord zgody pseudonimizowany w fazie 2 | — | transkrypty (SRT, VTT, JSON), wykaz klonów i zgód bez próbek | — | metryka `nexus_audio_account_purges_total`, przy błędzie `audio.account.purge_failed` |

### 12.7 Obowiązek informacyjny o dostawcy modelu w Premium (`docs/adr/0013-security-and-gdpr.md`, rozdział „Obowiązek informacyjny o dostawcy modelu (Premium)”)

| Nr | Wymaganie | Miejsce | Składnik |
|---|---|---|---|
| 9 | Przed utworzeniem klonu głosu: informacja o obowiązku posiadania zgody osoby nagranej, o oznaczaniu wyników jako treści AI, o zakazie podszywania się i o retencji rekordu zgody; oświadczenie użytkownika zapisane w `media.voice_consents` | formularz klonu w Nexus Audio | `audio` |
| 10 | Wyniki generowane przez AI (obraz, wideo, lektor, muzyka): oznaczenie w interfejsie przy pobraniu i informacja o znaczniku w metadanych (AI Act art. 50 ust. 2); dla klonu głosu i wideo z wizerunkiem — przypomnienie o obowiązku ujawnienia deepfake (art. 50 ust. 4) | widoki wyników `studio`, `video`, `audio` | `studio`, `video`, `audio` |

### 12.8 Rejestr czynności — nowy układ (`docs/adr/0013-security-and-gdpr.md`, rozdział „Rejestr czynności”)

| Czynność (dziś) | Nowa czynność | Składnik | Zmiana |
|---|---|---|---|
| CZ-11 głos (Google) | Rozmowa głosowa i nagrania (Premium): tryb głosowy, dyktowanie, transkrypcja i synteza plików | `ai`, `audio` | opis rozszerzony o tabele `media.transcripts`, `media.transcript_segments`, `media.usage_outbox` oraz projekty i prace `audio` |
| — | **nowe CZ-18**: Klony głosu w Nexus Audio | `audio` (`media.voices`, `media.voice_consents`, pliki próbek) | kategorie osób: użytkownik i osoba nagrana (osoba trzecia); dane: próbka głosu, model głosu, imię i nazwisko osoby nagranej, dokument zgody (skrót), oświadczenie użytkownika; podstawa wobec osoby nagranej: jej wyraźna zgoda przekazana przez użytkownika (art. 6 ust. 1 lit. a; przy użyciu głosu do identyfikacji — art. 9 ust. 2 lit. a); podstawa przechowywania rekordu zgody po cofnięciu: art. 6 ust. 1 lit. f; retencja z rozdziału „`audit_log` działań nieodwracalnych”; DPIA (rozdział „Klony głosu, licencje modeli, oznaczanie treści AI”) |
| — | **nowe CZ-20**: Generowanie treści AI z oznaczeniem pochodzenia | `studio`, `video`, `audio`, `agent-nexus` | dane wejściowe użytkownika (opisy, materiały), metadane pochodzenia w wynikach; bez danych osobowych w metadanych (`--disable-image-metadata`, usuwanie EXIF/GPS przy eksporcie) |

### 12.9 Dokumenty prawne do aktualizacji (`docs/adr/0013-security-and-gdpr.md`, rozdział „Dokumenty prawne 2.0”)

| Dokument | Dziś | Zmiana w Nexus 2.0 | Źródło / składnik |
|---|---|---|---|
| Klauzula informacyjna dla osoby nagranej (art. 14 RODO) | brak | treść oświadczenia przy polu wyboru w formularzu Nexus Audio (cel, administrator, okres, prawo cofnięcia, kontakt) — użytkownik przekazuje go osobie nagranej | `witryna`, `audio` |

### 12.10 Naprawy z audytu 06 przypisane do składników (`docs/adr/0013-security-and-gdpr.md`, rozdział „Naprawy z audytu 06”)

| Audyt | Błąd (skrót) | Waga po weryf. | Składnik docelowy | Kryterium ukończenia w składniku (maszynowe) |
|---|---|---|---|---|
| `06/§4.17` | limit zadań twórczych blokuje wszystkich | NISKI | `agent-nexus`, `studio`, `video`, `audio` | brak limitu „zadań naraz” (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów”); test: 50 równoczesnych zadań konta A i nowe zadanie konta B — wszystkie startują ≤ 1 s |

### 12.11 Klony głosu i dane biometryczne (`audio`, decyzja „Klony głosu tylko z rekordem zgody”) (`docs/adr/0013-security-and-gdpr.md`, rozdział „Klony głosu”)

| Nr | Wymaganie | Realizacja | Sprawdzenie |
|---|---|---|---|
| Wymaganie 1 | Klon powstaje wyłącznie z rekordem zgody: próbka, oświadczenie użytkownika z pola wyboru (dla głosu innej osoby), `speaker_name`, oświadczenie użytkownika o prawdziwości zgody | `POST /api/audio/v1/voices/clones` waliduje obecność obu plików i oświadczenia; wersja zaakceptowanego regulaminu i treść oświadczenia z pola wyboru w rekordzie | żądanie bez `consent_cloud_file_id` — 422 (krok „Klony głosu za zgodą”) |
| V8 | Dane biometryczne: głos jest daną osobową osoby nagranej; jeśli usługa kiedykolwiek porównuje głosy w celu rozpoznania osoby (na przykład weryfikacja, że próbka należy do `speaker_name`), staje się to przetwarzaniem art. 9 — **zakazane bez decyzji właściciela i DPIA**; dziś klon nie identyfikuje osoby | brak funkcji rozpoznawania mówcy w `audio` (diaryzacja transkrypcji oznacza mówców jako „Mówca 1, 2” bez przypisania tożsamości) | przegląd kodu w kontroli jakości: brak importu bibliotek weryfikacji mówcy w `nexus-audio` (reguła semgrep) |
| Wymaganie 9 | Retencja rekordu zgody: czas istnienia klonu + 3 lata od cofnięcia; po usunięciu konta rekord pseudonimizowany (faza 2, `docs/adr/0013-security-and-gdpr.md`, rozdział „Usunięcie konta we wszystkich aplikacjach — jedna procedura”) | zadanie `retencja` `audio`; metryka `nexus_audio_retention_deleted_total{object="voice_consent"}` | test z przesuniętym zegarem |
| Wymaganie 10 | DPIA dla CZ-18 przed wydaniem kroku „Klony głosu za zgodą”; do tego czasu krok wyłączony flagą `DANACO_NEXUS_2_AUDIO_VOICE_CLONES=false` (ryzyka w plan wykonawczy `audio` (poza repozytorium)) | dokument DPIA w `nexus-home/docs/zgodnosc/dpia/klony-glosu.md` | kontrola wydania `audio`: flaga włączona tylko z plikiem DPIA zatwierdzonym przez właściciela |

## 13. Obserwowalność — standard `docs/adr/0012-observability.md` dla składnika

Wymagania z opracowania „Obserwowalność ekosystemu Nexus” (`docs/adr/0012-observability.md`), odfiltrowane do wierszy dotyczących składnika; porty metryk według rozdziału „Umiejscowienie w infrastrukturze ekosystemu”, punkty gotowości `/health/live` i `/health/ready` (`docs/architecture/overview.md`, rozdział „Kontrola stanu i metryki”).

### 13.1 Rejestr składników, procesów, typów i portów metryk (`docs/adr/0012-observability.md`, rozdział „Rejestr składników, procesów, typów i portów metryk”)

| `n` | Id | Repozytorium | Prefiks metryk | Procesy (jednostka) — typ — port metryk produkcji | Pulpit |
|---|---|---|---|---|---|
| 24 | `audio` | `nexus-audio` | `nexus_audio_` | `danaco-nexus-audio` — API + modele w procesie (piper-tts, faster-whisper) + zdarzenia — 9441; transkrypcja plików i synteza długa w kolejce `nexus-agent` | Audio |

### 13.2 Zestaw na typ procesu (`docs/adr/0012-observability.md`, rozdział „Zestaw na typ procesu”)

| Typ | Metryka | Rodzaj | Etykiety | Cel |
|---|---|---|---|---|
| modele w procesie | `nexus_<x>_inference_duration_seconds` | histogram | `model`, `operation` | opóźnienie inferencji w procesie (w `audio` — `speech_realtime_seconds`, `transcription_realtime_seconds`, rozdział „Metryki procesów usług Premium (zgodność z architekturami usług Premium)”) |

### 13.3 Metryki procesów usług Premium (zgodność z opracowaniami `docs/architecture/ai.md`–`docs/architecture/video.md`) (`docs/adr/0012-observability.md`, rozdział „Metryki procesów usług Premium (zgodność z architekturami usług Premium)”)

| Składnik | Proces — port | Metryki własne z opracowania (zachowane) | Dopisane przez standard rozwiązania „Obserwowalność ekosystemu Nexus” | Zmiana w opracowaniu |
|---|---|---|---|---|
| `audio` | API + modele w procesie + outboxy — 9441 | `speech_realtime_seconds{voice,engine}`, `transcription_realtime_seconds{engine}`, `speech_chars_total{engine,mode}`, `transcribed_audio_seconds_total{engine,diarized}`, `jobs_total{kind,status}`, `model_loaded{model}`, `credits_charged_total{kind}` | `inference_duration_seconds` zastępują istniejące `*_realtime_seconds` (bez dublowania); `process_resident_memory_bytes` pod alertem pamięci (jedna instancja na serwer, `MemoryMax` — ryzyka w plan wykonawczy `audio` (poza repozytorium)); zestaw zdarzenia | `docs/architecture/audio.md`: `status` — `status_class` w metrykach HTTP |

### 13.4 SLO (`docs/adr/0012-observability.md`, rozdział „SLO”)

| Usługa | Wskaźnik (SLI) | Cel | Budżet błędów (30 dni) | Źródło metryki |
|---|---|---|---|---|
| API usług Premium (`ai`, `memory`, `workspace`, `builder`, `studio`, `video`, `audio`, `agents`, API `nexus-agent`) | odsetek odpowiedzi nie-5xx | 99,5% | 3 h 36 min | `nexus_<x>_http_requests_total` |
| Nexus Audio | synteza krótka trybu głosowego p95 dla 200 znaków (rozdział „Obserwowalność”) | < 1 s | — | `nexus_audio_speech_realtime_seconds` |

### 13.5 Alerty (`docs/adr/0012-observability.md`, rozdział „Alerty”)

| Alert | Wyrażenie / próg | Czas trwania | Ważność | Adresat |
|---|---|---|---|---|
| `AudioModelNotLoaded` | `nexus_audio_model_loaded == 0` | 5 min | krytyczny (tryb głosowy niedostępny) | `danaco-powiadom@` |

## 14. Uzgodnienia z innymi dokumentami

| Nr | Brak wskazany przez weryfikatora | Rozstrzygnięcie w tym opracowaniu | Miejsce w pliku | Wymaganie do innego zadania |
|---|---|---|---|---|
| Rozstrzygnięcie 1 | Rodzaje `media.render`, `media.probe`, `media.preview`, `media.operation`, `audio.speech`, `audio.transcribe` i wielokrokowy `JobSpec` nie istnieją w kontrakcie `docs/architecture/agent-nexus.md` (`kind` = `agent_run`, `program`, `tool`, `vm_session`) | Nazwy `media.*`/`audio.*` są etykietą `job_type` zadania w `nexus-agent` (`docs/architecture/agent-nexus.md`, rozdział „Rodzaje zadań — zamknięta lista `kind` (rozstrzygnięcie dla wszystkich usług)”) i wewnętrznym typem pracy `media.renders.job_type` w schemacie `media`; nie są wartościami `kind`. Do `nexus-agent` idą tylko `kind=program` (`JobSpec` z `steps[]`, 1–20 kroków, `docs/architecture/agent-nexus.md`, rozdział „`JobRequest` i `JobSpec` (wiele kroków programów)”, krok „Zadania w tle”) i `kind=tool` (narzędzie `transcribe_audio` z pakietu `nexus_audio_agent_tools`, `docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe”, narzędzie `transcribe_audio`). Najdłuższy szablon `docs/architecture/video.md` ma 4 kroki (uzgodnienie „Liczba kroków `steps[]` zadania wielokrokowego”), więc limit kontraktu wystarcza | „Wykonanie renderu: zadania `nexus-agent`” (video), „Wykonanie: operacje i programy serwera” (audio), decyzje „Typy zadań `media.*` i `audio.*`” i „Limit kroków zadania wielokrokowego: 1–20” z `docs/architecture/video.md` | brak — spełnione w kroku „Zadania w tle” |
| Rozstrzygnięcie 2 | Limit 4 h transkrypcji wobec limitu 3600 s w `docs/architecture/agent-nexus.md` | Spełnione w `docs/architecture/agent-nexus.md` (rozdziały „`JobRequest` i `JobSpec` (wiele kroków programów)” i „`agent.service_program_allowlist`”, decyzja „Limit czasu zadania do 14 400 s wyłącznie dla wpisów listy dozwolonej”): pole `limits.timeout_s` (suma czasu kroków) ≤ `max_timeout_s` wpisu listy dozwolonej; `audio`/`python-mowa`, `audio`/`whisperx` i `kind=tool` `transcribe_audio` mają `max_timeout_s=14400`, pozostałe 3600; `limit_s` jest limitem jednego kroku (10–3600). Nazwy pól w tym opracowaniu zmienione na `limits.timeout_s` i `max_timeout_s` | krok „Transkrypcja plików w kolejce”, ryzyka audio, decyzja „Transkrypcja plików do 3 h z limitem zadania 4 h” | brak — spełnione w kroku „Zadania w tle” |
| Rozstrzygnięcie 3 | Nazwy zdarzeń i identyfikatora zadania `nexus-agent` oraz droga anulowania | Odbierane `agent.task.completed`, `agent.task.failed`, `agent.task.cancelled` z szyny (`docs/architecture/agent-nexus.md`, rozdział „Zdarzenia na szynie — `agent.*`”; `cancelled` na szynie publikuje krok „Zdarzenia agent.*”); kolumna `task_id uuid` w tabeli `media.render_tasks`; anulowanie: `POST /api/agent/v1/tasks/{task_id}/cancel` dla każdego zadania renderu w trakcie | zdarzenia video/audio, model danych, trasa `/renders/{render_id}/cancel` | brak — spełnione w kroku „Zdarzenia agent.*” |
| Rozstrzygnięcie 4 | Podwójne rozliczanie trybu głosowego | Jedno źródło zużycia głosu to **`nexus-audio`** (`docs/architecture/ai.md`, decyzja „Głos przez proxy BFF do `nexus-audio`”): trasy synchroniczne `POST /api/audio/v1/transcriptions` i `POST /api/audio/v1/speech`, wołane przez proxy BFF `nexus-ai` (`/api/ai/v1/voice/*`) z nagłówkami `X-Run-Id`, `X-Conversation-Id`, zapisują zużycie (`units.audio_s`, `units.chars`, `service="audio"`) w `media.usage_outbox` i raportują je do `nexus-billing`; `nexus-ai` nie prowadzi sesji głosowych i nie publikuje zdarzeń o nich. Prace zadaniowe `video`/`audio` rozlicza `nexus-agent` przez rezerwację przy `POST /tasks` z `billing.service` = `video`/`audio` (`docs/architecture/agent-nexus.md`, rozdział „`JobRequest` i `JobSpec` (wiele kroków programów)”, krok „Rozliczenie”). Te dwie drogi nie pokrywają się: tryb głosowy nie tworzy zadań, zadania nie przechodzą przez trasy synchroniczne | „Kredyty” w obu architekturach, kroki „Kredyty i limity” (audio i video), decyzje „Rozliczenie trybu głosowego i dyktowania wyłącznie w `nexus-audio`” i „`video` nie raportuje zużycia, `audio` raportuje trasy synchroniczne” | brak — `billing.service` spełnione w kroku „Rozliczenie” |
| Rozstrzygnięcie 5 | Ścieżki tras synchronicznych audio | Przyjęte ścieżki `docs/architecture/ai.md`: `POST /api/audio/v1/transcriptions` (multipart, ≤ 25 MB), `POST /api/audio/v1/speech` (`text` ≤ 1200 znaków, `voice`, `speed`), `GET /api/audio/v1/voices`, `GET /api/audio/v1/config`; przeglądarka (`VoiceMode.tsx`, `useDyktowanie.ts`) woła je przez proxy BFF `nexus-ai` (`/api/ai/v1/voice/*`, token z wymiany RFC 8693 z `audience=nexus-audio`), klienci natywni — bezpośrednio tokenem z zakresem `nexus.audio` | REST audio, krok „API synchroniczne dla trybu głosowego i dyktowania”, decyzja „Trasy synchroniczne `audio` według `docs/architecture/ai.md`” | brak (zgodne z `docs/architecture/ai.md`, decyzja „Głos przez proxy BFF do `nexus-audio`”) |
| Rozstrzygnięcie 6 | Miejsce preferencji `glos` | Przyjęte **ustawienia aplikacji `ai` w Nexus Home** (`nexus_home.app_settings`, schemat `nexus-ai/contracts/app-settings/ai.json`, pola `voice`, `speech_speed`; `docs/architecture/home.md`, rozdział „Model danych”, `docs/architecture/ai.md`, decyzja „Ustawienia rozmowy głosowej jako ustawienie aplikacji `ai`”): ustawienie nie wygasa razem z pamięcią po utracie Premium. Tryb głosowy Nexus AI przekazuje `voice` w każdym `/speech`; bez `voice` usługa używa głosu domyślnego `piper:pl_PL-gosia-medium`. BFF modułu `nexus-audio/web` czyta wartość początkową wyboru głosu trasą wewnętrzną `GET /api/home/v1/internal/accounts/{sub}/apps/ai/settings` tokenem `nexus-audio-service` (wyjątek od zasady „tylko własne `app_id`” wpisany w `docs/architecture/home.md`). Migrację `glos` wykonuje krok „Przekazanie danych do migracji” (`docs/architecture/ai.md`) z tabelą `legacy_ids` z `GET /api/audio/v1/voices`; `memory.preferences` nie przechowuje głosu | model danych audio, dane do migracji audio, krok „Wsparcie przełączenia trybu głosowego i dyktowania Nexus AI”, decyzja „Głos wybrany przez użytkownika w ustawieniach aplikacji `ai`” | brak (zgodne z `docs/architecture/memory.md`, ustalenie „preferencja głosu w audio”, i `docs/architecture/ai.md`, wymaganie „ustawienia rozmowy głosowej jako ustawienie aplikacji `ai`”) |
| Rozstrzygnięcie 7 | Właściciel biblioteki zasobów serwera (`docs/architecture/studio.md`, decyzja „Biblioteka zasobów serwera”) | **Przyjęta decyzja „Biblioteka zasobów serwera” z `docs/architecture/studio.md`**: katalog działów `media` i `ruch` prowadzi `nexus-studio` (`GET /api/studio/v1/internal/library/search?dzial=`); `video` i `audio` nie mają własnego kodu katalogu, tylko zapisują w osi czasu odwołanie `library_item_id` i sprawdzają je przy planowaniu przez Studio | REST video `/library/transitions`, REST audio `/library/music`, migracja kodu, decyzja „Biblioteka zasobów serwera: Studio prowadzi jeden katalog” z `docs/architecture/video.md` | brak — trasy `/api/studio/v1/internal/library/*` w `docs/architecture/studio.md` (rozstrzygnięcie 08, krok „Biblioteka” planu `studio`) |
| Rozstrzygnięcie 8 | Wymagania prywatności dla klonów głosu (decyzja „Klony głosu tylko z rekordem zgody”) | `docs/adr/0013-security-and-gdpr.md`, rozdział „Klony głosu” (wymaganie 1–wymaganie 10), czynność CZ-18 w `rejestr-czynnosci.yaml`, retencja z rozdziału „Retencja danych” (rekord zgody: czas istnienia klonu + 3 lata od cofnięcia), DPIA `nexus-home/docs/zgodnosc/dpia/klony-glosu.md`, krok `r13.27`. Krok „Klony głosu za zgodą” zależy blokująco od `r13.27`; dowód zgody jest rekordem `media.voice_consents` (niezmienny poza `revoked_at`, wersja zaakceptowanego regulaminu i treść oświadczenia z pola wyboru), nie wpisem rejestru zgód `nexus-home` | krok „Klony głosu za zgodą”, bezpieczeństwo audio, decyzja „Blokada klonów głosu do zatwierdzenia DPIA” | brak — spełnione w `docs/adr/0013-security-and-gdpr.md` |
| Rozstrzygnięcie 9 | Kontrakt prywatności dla `video` i `audio` | Według `docs/architecture/overview.md`, załącznik „Usunięcie konta i eksport danych”, i `docs/adr/0013-security-and-gdpr.md`, rozdziały „Usunięcie konta we wszystkich aplikacjach — jedna procedura” i „Eksport danych (art. 15 ust. 3 i art. 20 RODO)”: jedynym wyzwalaczem usunięcia danych jest zdarzenie `identity.account.deleted` z szyny (grupy `video.events`, `audio.events`); potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/{video,audio}`; obie usługi są odbiorcami fazy 1 w `deletion_consumers` (`docs/architecture/identity.md`, rozdział „Reguły potwierdzeń”). Eksport: konsument `identity.account.export_requested`, część `PUT /api/identity/v1/internal/exports/{export_id}/parts/{video,audio}` (ZIP, `Repr-Digest`, 72 h); `media.audit_log` według `docs/adr/0013-security-and-gdpr.md`, rozdział „Model wpisu (jeden DDL w 25 repozytoriach, migracja wzorcowa w `nexus-security`)” | „Prywatność: usunięcie konta i eksport” (obie architektury), kroki „Kontrakt prywatności” (video i audio) | brak — `render.deleted` (`video`) i `project.deleted` (`audio`) w katalogu `docs/adr/0013-security-and-gdpr.md`, rozdział „Katalog działań rejestrowanych (minimum)” |
| Rozstrzygnięcie 10 | Trasy dostępu do zasobu dla `docs/architecture/workspace.md` i zdarzenia usunięcia | `GET /api/video/v1/internal/resources/{resource_type}/{resource_id}/access?user_id=` (`resource_type` = `project`, `render`) i `GET /api/audio/v1/internal/resources/{resource_type}/{resource_id}/access?user_id=` (`project`, `transcript`) — 200 `{title}` albo 404; zdarzenia `video.project.deleted`, `video.render.deleted`, `audio.project.deleted`, `audio.transcript.deleted` z polami `resource_type`, `resource_id` (wyszukiwanie odwrotne w `workspace_resources`); dostęp członków przestrzeni przez `media.workspace_links` i `GET /api/workspace/v1/internal/access` | trasy wewnętrzne, zdarzenia, model danych, kroki „Dostęp z przestrzeni Workspace” (video i audio) | brak (zgodne z `docs/architecture/workspace.md`) |
| Rozstrzygnięcie 11 | Zależność `nexus-audio` od artefaktu `nexus-video` (decyzje „Wspólna biblioteka osi czasu i renderu jako pakiet `packages/media-core`” i „Schemat `media`: jedna definicja, dwie instancje”) bez kontroli w budowie głównej | Kryterium kontroli jakości budowy głównej: wersja `nexus-media-core` przypięta w manifestach artefaktów `nexus-video` i `nexus-audio` identyczna, a wymagana wersja schematu `media` przez `nexus-audio` ≤ wersji schematu migrowanej przez `nexus-video`; obie wersje składników czytane z `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`) | „Wydanie (video)”, „Wydanie (audio)”, kroki „Obserwowalność” (video i audio), wkład do planu głównego | `platforma` (`docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”, W-R11-1) |
| Rozstrzygnięcie 12 | Punkt wejścia pakietów narzędzi `nexus.agent_tools` niezgodny z `docs/architecture/agent-nexus.md` | Przyjęte `docs/architecture/agent-nexus.md`, decyzje „Właściciel kodu i jedno miejsce wykonania narzędzi” i „Punkty wejścia pakietów”: grupa punktów wejścia **`nexus_agent.tools`** (przestrzeń nazw pakietu czytającego grupę); pakiety `nexus_video_agent_tools` i `nexus_audio_agent_tools` deklarują `[project.entry-points."nexus_agent.tools"]` w `pyproject.toml`; `nexus.agent_tools` nie występuje | repozytoria video i audio, migracja kodu, kroki „Narzędzia Agenta Nexus dla video” i „Narzędzia Agenta Nexus”, wkład do planu głównego | brak |
| Rozstrzygnięcie 13 | Nazwy jednostek bez prefiksu `danaco-` (`docs/adr/0012-observability.md`, rozdział „Stan ujednolicenia architektur składników”, R5) | Jednostki według wzorca `danaco-nexus-<repo>-<proces>`: **`video`** (port metryk 9431) i **`audio`** (port metryk 9441), na przedsionku z przyrostkiem `-przedsionek`; jednostki kontroli `video-kontrola`/`.timer` i `audio-kontrola`/`.timer` (`docs/adr/0012-observability.md`) z `OnFailure=danaco-powiadom@%n.service` | repozytoria (`deploy/`), wydania, ryzyka audio, kroki „Obserwowalność” (video i audio) | brak |
| Rozstrzygnięcie 14 | Brak wskazania przypięcia wersji w budowie głównej | Wydanie aplikacji `nexus-ai` (z modułami `video` i `audio`) kończy się zmianą wpisu aplikacji w **`components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`)** (nazwa wspólna dla wszystkich składników — `docs/architecture/overview.md`, `docs/architecture/workspace.md`, decyzja „Plik przypiętych wersji składników: `components.lock.json`”; format pliku ustala `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”); kontrola zgodności z uzgodnieniem „Zależność `nexus-audio` od artefaktu `nexus-video`” czyta wersje z tego pliku | „Wydanie (video)”, „Wydanie (audio)”, krok „Obserwowalność” planu `video`, krok „Obserwowalność” planu `audio` | brak |
| Rozstrzygnięcie 15 | Liczba kroków `steps[]` zadania wielokrokowego | Kontrakt `nexus-agent` dopuszcza 1–20 kroków (`docs/architecture/agent-nexus.md`, rozdział „`JobRequest` i `JobSpec` (wiele kroków programów)”); szablony `nexus_media` mają najwyżej **8 kroków**. Sprawdzenie szablonów: animacja HTML `node` — `ffmpeg` — `MP4Box` (3), `manim` — `ffmpeg` (2), Lottie `anim-klatki` — `ffmpeg` (2), montaż z szybkim startem `ffmpeg` — `MP4Box` (2), spot `ffmpeg` (pomiar `loudnorm`) — `ffmpeg` (miks) — `ffmpeg-normalize` (3), piosenka `acestep-ace-lm` — `acestep-ace-synth` — `ffmpeg-normalize` (3), wariant z kontrolą jakości (+ `ffprobe`) — najwyżej 4. Walidacja szablonu w `nexus_media` odrzuca plan > 8 kroków przed zleceniem (`422`, kod `too_many_steps`) | „Wykonanie renderu”, „Wykonanie: operacje”, krok „Szablony animacji” planu `video`, decyzja „Limit kroków zadania wielokrokowego: 1–20” z `docs/architecture/video.md` | brak |
| Rozstrzygnięcie 16 | Retencja i los rekordu zgody na klon przy usunięciu konta | Według `docs/adr/0013-security-and-gdpr.md`, rozdziału „Retencja danych”, rozdziału „Usunięcie konta we wszystkich aplikacjach — jedna procedura” i rozdziału „Klony głosu”: usunięcie konta w `audio` usuwa klony (`media.voices` `kind='clone'`) i próbki, a **rekordy `media.voice_consents` zostają** (bez próbki), pseudonimizowane przez `platforma` w fazie 2; retencja rekordu: czas istnienia klonu + 3 lata od cofnięcia, usuwa rola `nexus_audio_maintenance` | model danych, prywatność audio, krok „Klony głosu za zgodą”, krok „Kontrakt prywatności” | brak |

## 15. Rejestr decyzji

| Nr | Decyzja | Uzasadnienie | Odstępstwo od kontraktu `docs/architecture/overview.md` |
|---|---|---|---|
| Synteza i transkrypcja krótkich wypowiedzi w procesie audio | Synteza i transkrypcja krótkich wypowiedzi (tryb głosowy, dyktowanie) wykonywane **w procesie `danaco-nexus-audio`** bibliotekami `piper-tts` i `faster-whisper` (modele w pamięci), nie jako zadania `nexus-agent`. Wszystko inne — jako zadania `nexus-agent`. | opóźnienie trybu głosowego (dziś modele w pamięci procesu API, fakt 5); zadanie w tle ładowałoby model od zera przy każdej wypowiedzi (sekundy opóźnienia); to biblioteki usługi, nie programy serwera | brak — zasada „programy serwera wyłącznie jako zadania `nexus-agent`” (`docs/architecture/overview.md`, rozdział „Warstwa Premium z Agentem Nexus”) dotyczy programów serwera, a nie bibliotek Pythona w procesie usługi |
| Trasy synchroniczne audio | Trasy synchroniczne `audio` według `docs/architecture/ai.md`, decyzja „Głos przez proxy BFF do `nexus-audio`”: `POST /api/audio/v1/transcriptions`, `POST /api/audio/v1/speech` (strumień, `voice`, `speed`), `GET /api/audio/v1/voices`, `GET /api/audio/v1/config`; nagłówki `X-Run-Id`, `X-Conversation-Id`; przeglądarka woła je przez proxy BFF `nexus-ai` (`/api/ai/v1/voice/*`), klienci natywni bezpośrednio; zachowanie silnika z `api/voice.py` (pusty tekst przy uszkodzonym nagraniu, limity 25 MB i 1200 znaków, `spoken_text`) bez zmian. | `docs/architecture/ai.md` jest właścicielem klienta głosu; zasada BFF (`docs/architecture/overview.md`, rozdział „Ustalenia”, rozdział „Granice zaufania i zasady”) wyklucza tokeny w przeglądarce; proxy przekazuje strumień bez buforowania | brak |
| Transkrypcja plików do 3 h | Transkrypcja plików do 3 h nagrania z limitem zadania 4 h (jak dziś w `speech.py`): `limits.timeout_s=14400` przy `max_timeout_s=14400` wpisów `python-mowa`, `whisperx` i `kind=tool` `transcribe_audio` (`docs/architecture/agent-nexus.md`, decyzja „Limit czasu zadania do 14 400 s wyłącznie dla wpisów listy dozwolonej”); | zachowanie obecnej funkcji | brak (spełnione w `docs/architecture/agent-nexus.md`) |
| Google Cloud TTS/STT domyślnie wyłączony | Dostawca Google Cloud TTS/STT przeniesiony, lecz domyślnie wyłączony do decyzji właściciela (umowa powierzenia — `docs/adr/0013-security-and-gdpr.md` decyzja 19). | przekazanie głosu użytkownika poza serwer; kontrakt zakazuje własnych proxy modeli — synteza i rozpoznawanie mowy nie są modelem językowym, ale dotyczą danych osobowych | brak; włączenie — decyzja właściciela (`docs/adr/0013-security-and-gdpr.md` decyzja 19) |
| Klony głosu za zgodą | Klony głosu tylko z rekordem zgody `media.voice_consents` (niezmienny poza `revoked_at`, wersja zaakceptowanego regulaminu i treść oświadczenia z pola wyboru, oświadczenie użytkownika), cofalne, z dezaktywacją ≤ 60 s, usunięciem próbki ≤ 24 h i wpisami `audit_log`; rekord zgody przechowywany przez czas istnienia klonu + 3 lata od cofnięcia, po usunięciu konta pseudonimizowany (`docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych”, rozdział „Przebieg” krok 6, rozdział „Klony głosu, licencje modeli, oznaczanie treści AI”); funkcja za flagą do `r13.27` i DPIA (decyzja „Blokada klonów głosu do zatwierdzenia DPIA”); rejestr zgód `nexus-home` nie przechowuje zgody na klon. | ryzyko podszywania się; `docs/adr/0013-security-and-gdpr.md`, rozdział „Klony głosu”, przyjmuje rekord w `media` jako dowód zgody | brak |
| Streszczenie nagrania przez Agenta Nexus | Streszczenie nagrania (akcja `summary` Studia) wykonuje przebieg Agenta Nexus z transkryptem w `context_refs`; `audio` nie woła modeli. | kontrakt: modele wyłącznie przez Agenta Nexus | brak |
| Rozliczenie trybu głosowego w audio | Rozliczenie trybu głosowego i dyktowania wyłącznie w `nexus-audio`: rezerwacja sesji głosowej w `nexus-billing` (jedna na konto rozliczeniowe i rozmowę, 15 min), wiersz `media.usage_outbox` z `reservation_id` na każde żądanie `/speech` i `/transcriptions` (poza odsłuchem próbnym; `units.chars` albo `units.audio_s`, `run_id`, `conversation_id`), wysyłka `POST /api/billing/v1/internal/credit-reservations/{reservation_id}/capture` z `service=audio` i kluczem idempotencji `audio:<request_id>`. `nexus-ai` nie raportuje głosu, `nexus-agent` nie widzi tych żądań. | jedno źródło zużycia głosu (`docs/architecture/ai.md`, decyzja „Głos przez proxy BFF do `nexus-audio`”); trasa `capture` wymaga rezerwacji (`docs/architecture/billing.md`, rozdział „Trasy usług /api/billing/v1/internal/... (port wewnętrzny)”), a rezerwacja na sesję zamiast na żądanie nie wydłuża pętli głosowej | brak |
| Głos wybrany w ustawieniach aplikacji ai | Głos wybrany przez użytkownika: źródło prawdy — ustawienia aplikacji `ai` w Nexus Home (`app_settings[ai].voice`, schemat `contracts/app-settings/ai.json`; `docs/architecture/ai.md`, decyzja „Ustawienia rozmowy głosowej jako ustawienie aplikacji `ai`”, `docs/architecture/home.md`). `audio` go nie przechowuje; głos przychodzi w żądaniu `/speech`, a BFF modułu Audio czyta wartość początkową trasą wewnętrzną `GET /api/home/v1/internal/accounts/{sub}/apps/ai/settings` (jedyny wyjątek od zasady „usługa czyta tylko własne `app_id`”, wpisany w `docs/architecture/home.md`); migracja `glos` w kroku „Przekazanie danych do migracji” z tabelą `legacy_ids`. | `docs/architecture/ai.md` (właściciel aplikacji i klienta głosu) i `docs/architecture/home.md` (właściciel ustawień); ustawienie nie wygasa razem z pamięcią po utracie Premium; zgodne z `docs/architecture/memory.md`, ustalenie „preferencja głosu w audio” | brak |
| Blokada klonów głosu do zatwierdzenia DPIA | krok „Klony głosu za zgodą” zablokowany do zakończenia `r13.27` i zatwierdzenia DPIA klonów (`docs/adr/0013-security-and-gdpr.md` wymaganie 10); funkcja za flagą `DANACO_NEXUS_2_AUDIO_VOICE_CLONES=false`, pozostałe kroki audio niezależne. | `docs/adr/0013-security-and-gdpr.md`, rozdział „Klony głosu”, i CZ-18 wymagają uprawnień kolumnowych, zadania retencji i DPIA przed wydaniem | brak |
| Osobni odbiorcy usunięcia konta dla video i audio | `video` i `audio` są osobnymi odbiorcami fazy 1 procedury usunięcia konta `nexus-identity` (dwa wiersze w `deletion_consumers`, osobne grupy konsumentów `video.events` i `audio.events`, osobne potwierdzenia `receipts/video` i `receipts/audio`) i osobnymi uczestnikami eksportu (`parts/video`, `parts/audio`), mimo wspólnego schematu `media`; kod wspólny w `nexus_media.privacy`. Jedynym wyzwalaczem usunięcia jest zdarzenie `identity.account.deleted` (`docs/architecture/overview.md`, załącznik „Usunięcie konta i eksport danych”, rozstrzygnięcie wiążące „Usunięcie konta”). | jeden koordynator (`nexus-identity`), odbiorca per składnik; każdy składnik usuwa swoje wiersze (`service`/`kind`) | brak |
| Dziennik audytu w bazach mediów | Tabela `media.audit_log` w każdej z baz (`nexus_video`, `nexus_audio`) z kolumną `component` i własnym łańcuchem skrótów. | model `docs/adr/0013-security-and-gdpr.md` (`<schemat>.audit_log` na składnik) zachowany, bo każda usługa ma własną bazę | brak |

### 15.1 Obserwacje poza zakresem (do właścicieli składników)

| Obserwacja | Ścieżka | Właściciel |
|---|---|---|

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
