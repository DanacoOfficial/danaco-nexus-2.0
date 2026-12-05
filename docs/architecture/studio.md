<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/studio.md -->
<!-- Responsibility:   Documents studio.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Architektura — Nexus Studio (`studio`)

| Pole | Wartość |
|---|---|
| Dokument | `docs/architecture/studio.md` (para: plan wykonawczy `studio` (poza repozytorium)) |
| Składnik | `studio` — Nexus Studio, usługa Nexus Premium |
| Repozytorium | `nexus-ai/kod`, moduł `packages/studio` (repozytorium wewnętrzne aplikacji `nexus-ai`; w `repozytorium danaco-nexus-2.0` jako `nexus-ai/` przez git subtree) |
| Pozycja w tabeli składników | `n = 22` (`docs/architecture/overview.md`, rozdział „Identyfikatory składników”); wartości — rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” |
| Warstwa | usługi Nexus Premium (warstwa 3): Agent Nexus, AI, Memory, Workspace, Builder, Studio, Video, Audio, Agents |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, protokół usunięcia konta i eksportu, prefiksy tras, katalog błędów RFC 9457, odbiorców i zakresy tokenów (w tym wymianę tokenu RFC 8693 dla usług warstwy 3 — krok „Wymiana tokenu RFC 8693”), kontrolę stanu i metryki, konwencję środowisk, wersje narzędzi (Python 3.12), kontrakt kredytów (`docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia”, rozdział „Kontrakt kredytów dla usług Premium”) i punkty rozszerzeń Premium (załącznik „Punkty rozszerzeń Premium”; rejestracja działań w `extensions.json` usługi). Transport zdarzeń opisuje `docs/adr/0004-shared-data-and-sync.md`, obserwowalność — `docs/adr/0012-observability.md`, bezpieczeństwo i RODO — `docs/adr/0013-security-and-gdpr.md`. Kontraktów nie powtarza się tutaj; tabela podaje wartości tego składnika.

| Element | Wartość |
|---|---|
| Identyfikator kodu, pozycja `n` | `studio`, 22 |
| Repozytorium | `nexus-ai/kod`, moduł `packages/studio` (gałąź `main`, scalanie lokalne po zielonej kontroli jakości; wydanie z całą aplikacją `nexus-ai`) |
| Konta systemowe | `nexus-studio` (produkcja), `nexus-studio-test` (przedsionek ekosystemu), `nexus-studio-przedsionek` (przedsionek składnika) |
| Baza PostgreSQL | `nexus_studio` (klaster produkcji 5436), role `nexus_studio_app` (DML) i `nexus_studio_migrator` (DDL, tylko jednostka `danaco-nexus-studio-migracje`); przedsionek ekosystemu `nexus_studio_test`, przedsionek składnika `nexus_studio_przedsionek` (klaster 5434) |
| Valkey | użytkownik ACL `nexus_studio`, klucze `studio:*`, strumień `nexus:events:studio`; przedsionek ekosystemu `nexus_studio_test`, `test:studio:*`; przedsionek składnika `nexus_studio_przedsionek`, `przedsionek:studio:*` |
| Qdrant | — |
| Host i trasy publiczne | `studio.danaco-nexus.pl` — `/` (moduł interfejsu w powłoce Nexus Home), `/api/studio/v1/*`; przedsionek ekosystemu `studio.test.danaco-nexus.pl`, przedsionek składnika `studio.przedsionek.danaco-nexus.pl` |
| Trasy wewnętrzne | `/api/studio/v1/internal/*` i `/metrics` na porcie wewnętrznym `+1` (`127.0.0.1`), poza Caddy; `/health/live` i `/health/ready` na porcie HTTP (Caddy odpowiada na nie `404` z zewnątrz) |
| Sekrety | `<katalog sekretów>/` (pliki 0600), do procesu przez `LoadCredential` |
| Inne zasoby | rendery wykonuje `nexus-agent` jako zadania w tle (`kind=program`, start od razu, bez kolejki); bez własnego procesu roboczego (korekta wiersza `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Tabela docelowa: 26 składników”, który wymienia `danaco-nexus-studio-worker`) |

Architektura i plan są parą (plan wykonawczy `studio` (poza repozytorium)). Kroki planu mają w planie identyfikatory w postaci `<składnik>.<numer>`, zachowane jako klucze; w tym pliku kroki własne i kroki innych planów, a także kroki rozwiązań przekrojowych, podaje się tytułem z tabeli kroków właściwego planu lub rozwiązania (rozdział „Oznaczenia kroków planów” w `docs/architecture/overview.md`).

### 0.1 Porty i procesy składnika

| Jednostka | Rola | HTTP / wewn. (produkcja) | Metryki (produkcja) | HTTP / wewn. (przedsionek ekosystemu) | Metryki (przedsionek ekosystemu) | HTTP / wewn. (przedsionek składnika) | Metryki (przedsionek składnika) |
|---|---|---|---|---|---|---|---|
| `danaco-nexus-studio` | API projektów, zasobów, renderów i operacji `/ops` | 9420 / 9421 | 9421 | 9427 / 9428 | 9428 | 9425 / 9426 | 9426 |

Jednostki przedsionka ekosystemu mają przyrostek `-test`, przedsionka składnika `-przedsionek`; każda jednostka ma `OnFailure=danaco-powiadom@%n.service` i limity z rejestru.

### 0.2 Ustalenia wspólne z innymi dokumentami

| Sprawa | Ustalenie |
|---|---|
| Punkt rozszerzenia w Nexus Photos | rozdziały „Cel i miejsce w ekosystemie” i „Granica Studio / Photos / AI” |
| Koperta zdarzeń | rozdział „Zdarzenia”, decyzja „Koperta zdarzeń” |
| Zdarzenia zadań | rozdział „Zdarzenia” |
| Proces roboczy | brak osobnego procesu: rendery wykonuje `nexus-agent` jako zadania w tle, uzgadnianie i retencja działają w procesie API (rozdział „Wykonanie operacji programami: `kind=program` i `JobSpec` Studio”) |
| Przeglądarka i BFF | klient poufny `nexus-studio-web`, proxy do `nexus-agent` (rozdział „Zakresy OIDC”) |
| Procesy i porty | rozdziały „Porty i procesy składnika” i „Obserwowalność” |

## 1. Cel i miejsce w ekosystemie


Nexus Studio to usługa Premium do pracy graficznej: projekty graficzne, generowanie obrazów, logo i identyfikacja wizualna, ikony, edycja obrazów (usuwanie tła, powiększanie, kadrowanie, gumka, edycja opisem), eksport do formatów ekranowych i drukowych, biblioteka zasobów użytkownika w Nexus Cloud (`Nexus/Studio/`). Dodatkowo Studio jest **jedynym właścicielem przetwarzania obrazów** w ekosystemie:

- pakiet `nexus-imaging` (biblioteka deterministyczna, bez modeli) — używany w procesie przez Studio i Nexus AI (oba Premium); Nexus Photos (Free) w wersji 1 go nie używa (miniatury ma własne na libvips, `docs/architecture/cloud.md`, rozdział „Repozytorium `nexus-cloud` i moduły”), a ewentualne przejęcie przez Photos opisuje decyzja „Przejście pakietu nexus-imaging do nexus-platform”;
- API operacji `/api/studio/v1/ops/...` — operacje z modelami (tło, powiększanie, generowanie, edycja opisem) dla Nexus AI; Nexus Photos dociera do Studio wyłącznie przez punkt rozszerzenia `photos.photo.actions` (przebieg Agenta Nexus z narzędziem `studio_render`), bez wywołań z kodu `nexus-photos`.

Studio nie ma własnego proxy modeli, kolejki ani piaskownicy (`nexus-agent` też nie ma kolejki — prace startują od razu): modele językowe tylko przez przebieg Agenta Nexus, programy serwera tylko przez zadania `kind=program` w `nexus-agent` (`docs/architecture/overview.md`, rozdział „Warstwa Premium z Agentem Nexus”; `docs/architecture/agent-nexus.md`, rozdział „Rodzaje zadań — zamknięta lista `kind` (rozstrzygnięcie dla wszystkich usług)”). Wieloetapowość operacji (na przykład wycięcie — kompozycja — kompresja) prowadzi Studio własną specyfikacją `JobSpec` (rozdział „Wykonanie operacji programami: `kind=program` i `JobSpec` Studio”) — `nexus-agent` nie musi znać szablonów Studio.

### 1.1 Rola w ekosystemie

Nexus Studio to usługa Premium do pracy graficznej: projekty, generowanie obrazów, logo i identyfikacja wizualna, ikony, edycja obrazów (tło, powiększanie, kadrowanie, gumka, edycja opisem), eksport ekranowy i drukowy, biblioteka zasobów użytkownika w `Nexus/Studio/`. Studio jest jedynym właścicielem przetwarzania obrazów w ekosystemie: deterministyczna biblioteka `nexus-imaging` (używana w procesie przez Studio i Nexus AI) oraz API operacji z modelami (`/api/studio/v1/ops/*`). Studio nie ma własnego proxy modeli, kolejki ani piaskownicy (`nexus-agent` też nie ma kolejki — prace startują od razu): model językowy tylko przez przebieg Agenta Nexus (tryby `studio_logo`, `studio_image`), programy serwera tylko przez zadania `kind=program` z wieloetapową specyfikacją `JobSpec` prowadzoną przez Studio.

### 1.2 Zakres funkcji: Free i Premium

| Funkcja | Free | Premium |
|---|---|---|
| Projekty graficzne, generowanie, logo, ikony, edycja, eksport | brak (402) | pełne, wyniki w `Nexus/Studio/` |
| Ulepszanie zdjęć z Nexus Photos | Photos w Free ma własne miniatury (libvips) i nie woła Studio | działanie w punkcie `photos.photo.actions` (przebieg Agenta Nexus z narzędziem `studio_render`) |
| Katalog biblioteki zasobów serwera (działy `grafika`, `media`, `ruch`) | brak | wyszukiwanie z licencjami; katalog działów `media` i `ruch` służy też Video i Audio |

### 1.3 Integracje z Nexus Home i innymi aplikacjami

| Składnik | Interfejs | Cel |
|---|---|---|
| `home` (Nexus Home) | moduł Studio w powłoce (edytor z przeniesionego modułu Obrazy), trasy powłoki BFF (`/api/studio/v1/shell/*`, załącznik „Rejestr aplikacji”) | interfejs |
| `agent-nexus` | zadania `kind=program` (`job_type=studio.<operacja>`, `job_type_version` = wersja specyfikacji), kontynuacja `POST /api/agent/v1/internal/tasks` z `parent_task_id`, tryby `studio_logo`/`studio_image` (`nexus_agent.modes`), pakiet `nexus_studio_agent_tools` (`studio_render`, `studio_assets`, `icon_find`, `asset_library`), `allowlist/studio.yaml`, rejestr licencji wag `nexus-agent/modele.yaml` | wykonanie operacji i generowania |
| `ai` | `/api/studio/v1/ops/*` (token usługi + token użytkownika delegowany), biblioteka `nexus-imaging` w procesie `nexus-ai` | obróbka obrazu z czatu |
| `video`, `audio` | katalog biblioteki `GET /api/studio/v1/internal/library/search?dzial=` i odczyt pozycji z licencją `GET …/internal/library/items/{item_id}` | podkłady, przejścia, zasoby ruchu |
| `builder` | zasoby do stron (`asset_to_site`) | grafika na stronach |
| `workspace` | `GET /api/studio/v1/internal/resources/{resource_type}/{resource_id}/access`, zdarzenia usunięcia projektów i zasobów | zasoby przestrzeni |
| `cloud` | zapis i odczyt `Nexus/Studio/` | pliki użytkownika |
| `photos` | punkt `photos.photo.actions` deklarowany przez Photos; brak wywołań z kodu `nexus-photos` | Free bez AI |

### 1.4 Co przejmuje z obecnych projektów

| Źródło (Nexus AI) | Miejsce docelowe | Rodzaj |
|---|---|---|
| `tworczy/obrazy.py`, `tools/images.py`, `imaging.py`, `tools/obrazy.py` | `nexus-imaging` (część deterministyczna) i specyfikacje operacji `operations/specs/*.yaml` | wydzielić; 8 ukrytych narzędzi agenta wygaszonych |
| `ikony.py`, `zasoby.py`, `tools/ikony.py`, `tools/zasoby.py` | API ikon i biblioteki, pakiet narzędzi | przenieść |
| `frontend/src/modules/obrazy`, część graficzna `_tworczy` | moduł Studio w powłoce | przenieść |
| `agent/prompt.py` (przepisy logo i obrazu, w. 102–137) | tryby `studio_logo`, `studio_image` w pakiecie Studio | przenieść |
| programy serwera dziedzin `grafika`, `obraz`, `3d` | lista dozwolona `allowlist/studio.yaml` (48 programów) | konfiguracja |

### 1.5 Stan wyjściowy i źródła ustaleń

Źródła odczytane (tylko odczyt, `main` `1166b63a`): `docs/architecture/product-vision.md`, `docs/architecture/overview.md`; kod Nexusa AI 1.0: `backend/nexus/tworczy/obrazy.py` (170 w.), `tworczy/zadania.py` (191 w.), `tools/images.py` (550 w.), `tools/imaging.py` (311 w.), `tools/obrazy.py` (225 w.), `tools/ikony.py` (260 w.), `tools/zasoby.py` (238 w.), `tools/__init__.py`, `tools/programy.py` (w. 55–214), `tools/files.py` (import `analyze_image`), `api/modules/obrazy.py` (151 w.), `pochodzenie.py` (165 w.), `platnosci/kredyty.py` (`KOSZT_NARZEDZI`), `agent/prompt.py` (w. 95–167), `config.py` (`tworczy_rembg_*`, `realesrgan_dir`), `file_service.py` (`store_outputs`), `biblioteki_serwera.py`; `frontend/src/modules/obrazy/index.tsx` (365 w.), `obrazy/MaskCanvas.tsx` (99 w.), `studio/index.tsx` (318 w.), `studio/Montaz.tsx` (312 w.), `modules/_tworczy/*`; testy `backend/tests/test_obrazy_gumka.py`, `test_tworczy.py`, `test_zasoby_biblioteki.py`, `test_pochodzenie.py`

#### Fakty wyjściowe istotne dla projektu (z odczytu kodu)

| Fakt | Źródło |
|---|---|
| Moduł „Obrazy” ma cztery operacje: usuń tło, zmień tło, gumka, powiększ; uruchamiane jako zadania w tle przez `start_tool_job`, który woła narzędzia agenta bez modelu językowego | `api/modules/obrazy.py`, `tworczy/zadania.py` |
| Rejestr zadań modułów twórczych trzyma stan **w pamięci procesu API** (`JobRegistry`, `MAX_JOBS = 200`, TTL 6 h); restart usługi gubi trwające zadania | `tworczy/zadania.py` w. 28–105 |
| Narzędzia obróbki obrazów (`remove_background`, `change_background`, `erase_objects`, `upscale_image`, `enhance_photo`, `retouch_portrait`, `imagemagick`, `convert_images`, `enhance_document_scan`) są **ukryte przed agentem** (`UKRYTE_PRZED_AGENTEM`); agent robi to samo programami przez `run_program` | `tools/__init__.py` w. 25–46 |
| `tools/imaging.py` i część `tworczy/obrazy.py` (`compose_background`, `erase_with_mask` na `cv2.inpaint`, `regions_mask`, `linear_gradient`) to algorytmy deterministyczne OpenCV/NumPy/Pillow bez wag modeli | odczyt plików |
| Usuwanie tła to `rembg` (modele ONNX), powiększanie to Real-ESRGAN (`realesrgan-ncnn-vulkan` przez lavapipe na CPU) — oba to modele uczone | `tworczy/obrazy.py` w. 152–163, `tools/images.py` w. 363–446 |
| `icon_find` czyta lokalny Iconify (`indeks-nazw.tsv`, zbiory JSON) i umie zapisać ikony do szkicu strony (`site_store`) | `tools/ikony.py` |
| `asset_library`/`asset_to_site` obsługują trzy działy biblioteki serwera: `grafika`, `ruch`, `media` | `tools/zasoby.py` |
| Wyniki programów generatywnych dostają znacznik IPTC `trainedAlgorithmicMedia` (etap 1); podpis C2PA (etap 2) czeka na decyzję decyzja 20 | `pochodzenie.py` |
| Koszt kredytowy operacji obrazu: `upscale_image` 20, `erase_objects` 10, `enhance_photo` 8, `retouch_portrait` 8, `remove_background` 6, `change_background` 6, `enhance_document_scan` 6 | `platnosci/kredyty.py` `KOSZT_NARZEDZI` |
| Moduł frontu `studio` zawiera **wyłącznie** obróbkę nagrań (transkrypcja, napisy, cięcie, konwersja) i montaż filmu ze zdjęć; nie ma w nim części graficznej poza presetami kadrów `16:9`, `9:16`, `1:1`, `4:5` (`KADRY` w `Montaz.tsx`) | `frontend/src/modules/studio/index.tsx`, `Montaz.tsx` |
| Pliki wynikowe modułów twórczych lądują w magazynie Nexus AI z `origin="result"`, `run_id=None`, `conversation_id=None` | `file_service.py` w. 47–74, `tworczy/zadania.py` w. 184 |
| Procedura logo w instrukcji agenta: koncepty obrazem — wektoryzacja `potrace`/vtracer — dopracowanie `inkscape` — napis prawdziwym krojem | `agent/prompt.py` w. 117–120 |

---

## 2. Granica Studio / Photos / AI


Kryterium rozstrzygające: **operacja deterministyczna** = algorytm bez wag modelu uczonego (OpenCV, Pillow, libvips, NumPy), ten sam wynik dla tych samych danych. Tylko takie operacje wolno wykonać w aplikacji Free. Operacja korzystająca z wag modelu (ONNX, GGUF, PyTorch, ncnn) to AI i należy do Premium.

Kolumna „Photos Free” podaje dwie rzeczy: co wolno według kryterium (klasa deterministyczna) i co faktycznie robi Nexus Photos w wersji 1 według `docs/architecture/cloud.md`, rozdział „Repozytorium `nexus-cloud` i moduły” (bez edycji obrazu; własne miniatury `renditions/` na libvips; usuwanie GPS przy udostępnianiu `piexif`).

| Operacja | Klasa | Nexus Photos Free: dozwolone / wersja 1 (`docs/architecture/cloud.md`) | Nexus Photos z Premium (punkt `photos.photo.actions`, `docs/architecture/agent-nexus.md` i `docs/architecture/photos.md` 3.9) | Nexus Studio | Nexus AI |
|---|---|---|---|---|---|
| Miniatury, podgląd, dekodowanie HEIC/AVIF | deterministyczna | dozwolone / tak — własny kod `nexus-photos/renditions/thumbnails.py` (pyvips) | bez zmian | tak, `nexus-imaging.formats.thumbnail` (`GET /assets/{id}/preview`) | tak, `nexus-imaging` w procesie (miniatura załącznika, krok „Opis obrazu”) |
| Obrót, odbicie, kadrowanie, proporcje (`1:1`, `4:5`, `16:9`, `9:16`) | deterministyczna | dozwolone / nie w wersji 1 | przebieg Agenta — `studio_render` `crop`/`rotate` | tak | — |
| Korekty tonalne: balans bieli, poziomy, ekspozycja, cienie/światła, CLAHE, nasycenie, temperatura, wyostrzanie, odszumianie NLM (`imaging.py`) | deterministyczna | dozwolone / nie w wersji 1 | `studio_render` `adjust` | tak | — |
| Prostowanie pionów i perspektywy (Hough, `straighten_verticals`) | deterministyczna | dozwolone / nie w wersji 1 | `studio_render` `adjust` | tak | — |
| Wygładzenie skóry (`smooth_skin`, filtr bilateralny + maska YCrCb) | deterministyczna | dozwolone / nie w wersji 1 | `studio_render` `retouch_portrait` | tak | — |
| Gumka prosta (`cv2.inpaint` Telea/NS według maski) | deterministyczna | dozwolone / nie w wersji 1 | `studio_render` `erase_simple` | tak | — |
| Nowe tło dla obrazu **już przezroczystego** (kolor, gradient, obraz) | deterministyczna | dozwolone / nie w wersji 1 | `studio_render` `background_replace` | tak | — |
| Konwersja formatów, kompresja, usuwanie metadanych EXIF/GPS | deterministyczna | dozwolone / tylko usuwanie GPS przy udostępnianiu (własny kod) | `studio_render` `convert` | tak | — |
| Metryki jakości (`analyze_image`) | deterministyczna | dozwolone / nie w wersji 1 | — | tak | tak, `nexus-imaging.analysis` w procesie (`inspect_files`, krok „Opis obrazu”) |
| Usuwanie tła (rembg, transparent-background) | model | **zakazane** | `studio_render` `background_remove`, wynik obok oryginału (`target=caller`) | tak | tak, przez `/api/studio/v1/ops` |
| Rozmyte tło portretowe (wymaga wycięcia obiektu) | model | zakazane | `studio_render` `background_blur` | tak | — |
| Powiększanie z rekonstrukcją (Real-ESRGAN) | model | zakazane (zwykłe skalowanie Lanczos jest deterministyczne) | `studio_render` `upscale` | tak | — |
| Gumka z domalowaniem LaMa (`iopaint`) | model | zakazane | `studio_render` `inpaint` | tak | — |
| Naprawa twarzy (`danaco-twarze`, GFPGAN) | model | zakazane | wstrzymane do decyzji „wizerunek, modele twarzy” (`docs/adr/0013-security-and-gdpr.md`) | tak, po tej decyzji | — |
| Generowanie obrazu z opisu, edycja opisem | model | zakazane | nie (wejście do Studio) | tak | tak, przez `/api/studio/v1/ops` z czatu |
| Poprawa skanu dokumentu (`enhance_document_scan`) | deterministyczna | — | — | — | **tak** (OCR w `ai`, korzysta z `nexus-imaging`) |
| Wycinanie obiektu wskazanego kliknięciem (`sam3`, `zaznaczenia.py`) | model | zakazane | — | — (odstępstwo od `docs/architecture/memory.md` D-10, rozdział „Ustalenia z innymi dokumentami”, ustalenie „Wycinanie obiektu zostaje w ai”) | **tak** (krok „Wycinanie”, `kind: cutout_mask`) |
| Opis słowny obrazu | model językowy | zakazane | `photos.photo.actions` — przebieg Agenta | — | tak, przebieg Agenta Nexus (model widzi obraz); zapis w `ai.attachments.analysis.description` |
| Wykrywanie twarzy, obiektów, scen | model | zakazane (`docs/architecture/cloud.md`: kontrola CI wyszukująca słów rozpoznawania) | `photos.people.group_faces` (po decyzji „wizerunek, modele twarzy”) | — | — |

Zasady wykonawcze granicy:
1. Kod `nexus-photos` nie zna adresu `/api/studio/v1` i nie wykonuje żadnego żądania do usług Premium (zasada punktów rozszerzeń aplikacje Free: test Playwright konta Free bez żądań do adresów usług Premium). Operacje Premium na zdjęciu wykonuje przebieg Agenta Nexus uruchomiony z punktu rozszerzenia (kod osadzenia `@nexus/agent-embed` z `docs/architecture/agent-nexus.md`, renderowany przy `nexus_plan=premium` i `nexus_active=true`); agent woła narzędzie `studio_render` z `inputs=[{cloud_file_id, etag}]` i `target=caller`. Studio niezależnie odrzuca każde żądanie bez Premium kodem 402 (podwójna kontrola planu).
2. `nexus-imaging` nie zawiera żadnego importu `onnxruntime`, `torch`, `ncnn`, `nexus_studio` ani wywołań programów serwera; pilnują tego testy kontroli jakości (`tests/test_bez_modeli.py`: analiza importów przez `ast`, zakaz `subprocess`; `tests/test_niezaleznosc_pakietu.py`: brak importu `nexus_studio`).
3. Operacje deterministyczne wykonywane w procesie Studio są rozliczane cennikiem Studio (decyzja „Koszty kredytowe operacji deterministycznych”); w Photos Free takich operacji w wersji 1 nie ma. Zajętość wyników liczy wspólny licznik przestrzeni Cloud (r04).
4. Nexus AI nie zmienia obrazów samodzielnie: miniatura i analiza załącznika to `nexus-imaging` w procesie `nexus-ai` (decyzja „Brak /analysis i /thumbnails w Studio”), opis słowny to przebieg Agenta, a każda zmiana obrazu z czatu to wywołanie `POST /api/studio/v1/ops/{operation}` z `source_service=ai` (wynik w `Nexus/Studio/` i odnośnik w rozmowie — decyzja „Wynik operacji z czatu w Nexus/Studio/”).

## 3. Repozytorium i moduły


```
nexus-studio/
├── packages/
│   ├── imaging/                     # pakiet Pythona nexus-imaging (wheel), bez modeli i bez programów serwera
│   │   ├── nexus_imaging/
│   │   │   ├── analysis.py          # analyze_image, _assessment (z tools/imaging.py)
│   │   │   ├── adjust.py            # white_balance, auto_levels, exposure, shadows_highlights, local_contrast, saturation, warm_tone, sharpen, denoise
│   │   │   ├── geometry.py          # crop, rotate, cover_fit, straighten_verticals, find_document_quad, warp_document
│   │   │   ├── retouch.py           # skin_mask, smooth_skin
│   │   │   ├── compose.py           # parse_color, linear_gradient, compose_background (tryby bez wycinania), regions_mask
│   │   │   ├── inpaint.py           # erase_with_mask (cv2.inpaint)
│   │   │   ├── formats.py           # open_image (HEIC/AVIF), convert, encode (JPEG/PNG/WebP/AVIF/TIFF), strip_metadata, thumbnail
│   │   │   └── limits.py            # MAX_PIXELS, ochrona przed bombą dekompresyjną
│   │   └── tests/                   # w tym test_bez_modeli.py, test_niezaleznosc_pakietu.py, test determinizmu
│   └── agent-tools/                 # pakiet nexus_studio_agent_tools (wheel), punkt wejścia nexus_agent.tools, tryby studio_logo i studio_image przez nexus_agent.modes (`docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe”; decyzja „Punkty wejścia pakietów: `nexus_agent.tools`, `nexus_agent.modes`, `nexus_agent.routers`”)
│       └── nexus_studio_agent_tools/ # studio_render, studio_assets, icon_find, asset_library — klienci HTTP API Studio
├── apps/api/
│   └── nexus_studio/
│       ├── app.py                   # FastAPI, router /api/studio/v1 i /api/studio/v1/internal
│       ├── bff/                     # logowanie nexus-studio-web, sesja w Valkey, ciasteczko __Host-nexus_studio_session, shell/*, proxy /agent/*
│       ├── auth.py                  # weryfikacja tokenu OIDC (JWKS nexus-identity), zakresy, 402
│       ├── db/                      # SQLAlchemy, migracje Alembic schematu studio
│       ├── projects/                # projekty, wersje projektu, plik projektu w Cloud
│       ├── assets/                  # zasoby użytkownika, import z Cloud, licencje, pochodzenie, sanitizacja SVG
│       ├── operations/              # katalog operacji (ops.yaml), walidacja parametrów
│       │   └── specs/               # JobSpec operacji wykonywanych programami: background_remove.yaml, background_blur.yaml, upscale.yaml, inpaint.yaml, face_restore.yaml, image_generate.yaml, image_edit_prompt.yaml, vectorize.yaml, export_pack.yaml, icon_build.yaml, logo_3d.yaml, mockup.yaml; wagi modeli wskazywane wyłącznie przez wpisy rejestru nexus-agent/modele.yaml (`docs/adr/0013-security-and-gdpr.md` decyzja 30) — Studio nie trzyma własnej listy licencji
│       ├── renders/                 # jobspec.py (model i rozwijanie specyfikacji), executor.py (kroki → zadania kind=program), agent_client.py (POST/GET /api/agent/v1/tasks, SSE), reconciler.py (uzgadnianie stanu po restarcie), routes.py
│       ├── logo/                    # koncepcje, wektoryzacja, typografia, paleta, brand kit, pakiet eksportu
│       ├── icons/                   # wyszukiwanie Iconify z filtrem licencji, zestawy ikon, budowa fontu/sprite/favicon
│       ├── library/                 # katalog zasobów serwera, działy „grafika”, „media”, „ruch” (decyzja „Biblioteka zasobów serwera”), trasy użytkownika i wewnętrzne — tylko odczyt
│       ├── ops_api/                 # API usługowe dla nexus-ai (token usługi + token użytkownika delegowany)
│       ├── internal_api/            # /api/studio/v1/internal: dostęp do zasobu dla nexus-workspace
│       ├── privacy/                 # kontrakt prywatności: konsumenci identity.account.deleted (potwierdzenie receipts/studio) i identity.account.export_requested (część parts/studio), audit_log, audit_forwarder
│       ├── usage/                   # limity, saldo przed zleceniem, zgłoszenia zużycia operacji w procesie
│       ├── events.py                # publikacja (event_outbox) i odbiór zdarzeń szyny
│       └── metrics.py               # Prometheus nexus_studio_*
├── config/allowlist/
│   └── studio.yaml                  # programy serwera dozwolone dla source_service=studio (wejście do agent.service_program_allowlist, ustalenie „Wieloetapowy JobSpec po stronie Studio i lista dozwolona service=studio”)
├── apps/web/                             # moduł interfejsu dla powłoki Nexus Home (React, komponenty nexus-design)
│   └── src/features/{projects,editor,logo,icons,library,exports}/
├── tests/e2e/                             # Playwright i testy API na przedsionku
├── deploy/                          # jednostka systemd, konfiguracja, skrypty wydań (`docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”)
└── docs/                            # README, API (OpenAPI), runbook
```

## 4. Interfejsy


### 4.1 Zakresy OIDC

| Zakres | Kto | Znaczenie |
|---|---|---|
| `nexus.studio` | BFF `nexus-studio-web` (sesja przeglądarki) i klienci natywni użytkownika Premium | pełny dostęp do własnych projektów, zasobów i renderów |
| `nexus.studio.read` | Agent Nexus (zgoda w Memory, `docs/architecture/memory.md`) | odczyt projektów i zasobów jako kontekst przebiegu |
| `nexus.studio.write` | Agent Nexus (zgoda w Memory) | zlecanie renderów i zapis zasobów w imieniu użytkownika |
| `nexus.studio.internal` (klient `nexus-ai-service` na liście `x-nexus-clients` tras `/ops`) | konto usługi `nexus-ai` (token usługi + token użytkownika delegowany, RFC 8693) | wywołanie API operacji; nadal wymaga `nexus_plan=premium`, `nexus_active=true` w tokenie użytkownika; `nexus-photos` tego zakresu nie dostaje (rozdział „Granica Studio / Photos / AI”, zasada 1) |
| `nexus.studio.internal` | konta usług `nexus-workspace` (sprawdzenie dostępu), `nexus-video` i `nexus-audio` (katalog biblioteki), każdy klient na liście `x-nexus-clients` trasy; `client_credentials`, `aud=nexus-studio` | wyłącznie trasy `/api/studio/v1/internal/*` (rozdział „Trasy wewnętrzne `/api/studio/v1/internal`, kontrola stanu i metryki”); bez dostępu do `/api/studio/v1` |

Przeglądarka uwierzytelnia się sesją BFF: klient poufny `nexus-studio-web`, ciasteczko `__Host-nexus_studio_session`, `X-Nexus-Request` i kontrola `Origin` (`docs/architecture/overview.md`, rozdziały „Ustalenia” i „Granice zaufania i zasady”); tokeny wyłącznie po stronie serwera; klienci natywni wołają te same trasy tokenem OIDC z PKCE. Panel rozmowy edytora (`@nexus/agent-embed`) idzie przez proxy BFF `/api/studio/v1/agent/*` do `/api/agent/v1/*` (token z wymiany RFC 8693, SSE bez buforowania; zasada `docs/architecture/ai.md`, decyzja „Proxy BFF dla strumienia SSE czatu”). Trasy powłoki w BFF (załącznik „Rejestr aplikacji”): `GET /api/studio/v1/shell/context`, `PATCH …/shell/preferences`, `GET …/shell/suggest`, `GET …/shell/avatar`, `GET …/auth/login`, `GET …/auth/callback`, `POST …/auth/logout`; klient `nexus-studio-service` z zakresami `nexus.home.internal` i `nexus.search.internal`; zależność od kroków „Kontekst powłoki i API wewnętrzne powłoki” i „@nexus/design-shell”. Błędy według katalogu `docs/architecture/overview.md`, załącznik „Katalog typów błędów (RFC 9457)”.

Brak Premium — 402 `wymagany-premium` z polami `service`. Brak kredytów — 402 `brak-kredytow` z polami `service` (jak w `docs/architecture/agent-nexus.md`, decyzja „Brak kredytów — `402 brak-kredytow` obok `402 wymagany-premium`”). Zasób innego konta — `404`. Wygasły Premium (`nexus_active=false`) — tryb tylko do odczytu: `GET` działa, pobieranie z Cloud działa, `POST /renders` zwraca 402.

Dostęp członków przestrzeni (`docs/architecture/workspace.md`): projekt z `workspace_id` jest widoczny dla członka przestrzeni; Studio pyta `GET /api/workspace/v1/internal/access?user_id=&workspace_id=` (pamięć podręczna 60 s, unieważniana zdarzeniem `workspace.member.removed`) i mapuje rolę: `viewer` — odczyt, `editor`/`admin` — zapis i rendery; brak roli — 404. Rendery członka rozlicza konto rozliczeniowe członka (`docs/architecture/agent-nexus.md`, rozdział „Raportowanie zużycia kredytów do `nexus-billing`”).

### 4.2 Trasy REST `/api/studio/v1`

| Metoda | Ścieżka | Zakres | Opis |
|---|---|---|---|
| GET | `/capabilities` | `nexus.studio` | dostępność operacji (programy i modele w katalogu serwera), limity planu |
| GET | `/operations` | `nexus.studio` | katalog operacji z parametrami (schemat JSON), klasą (`deterministic`/`model`), kosztem w kredytach |
| GET | `/projects` | `nexus.studio`, `.read` | lista projektów (`kind`, `q`, `cursor`, `limit`) |
| POST | `/projects` | `nexus.studio`, `.write` | nowy projekt (`kind`: `graphic`, `logo`, `icon_set`, `brand_kit`, `photo_edit`; `title`; `brief`; opcjonalnie `workspace_id`) — tworzy katalog w Cloud |
| GET | `/projects/{project_id}` | `nexus.studio`, `.read` | projekt z wersjami i zasobami |
| PATCH | `/projects/{project_id}` | `nexus.studio`, `.write` | tytuł, brief, dokument projektu (warstwy, plansze) z kontrolą wersji `If-Match` |
| POST | `/projects/{project_id}/duplicate` | `nexus.studio` | kopia projektu jako nowy projekt użytkownika |
| DELETE | `/projects/{project_id}` | `nexus.studio` | usunięcie miękkie (30 dni), potem trwałe z plikami w Cloud; wpis w `audit_log` |
| GET | `/assets` | `nexus.studio`, `.read` | zasoby (`kind`, `project_id`, `origin`, `ai_generated`, `q`) |
| POST | `/assets` | `nexus.studio`, `.write` | rejestracja zasobu: wgranie (multipart, zapis przez API Cloud) albo import pliku z Cloud (`cloud_path`) |
| GET | `/assets/{asset_id}` | `nexus.studio`, `.read` | metadane, licencja, pochodzenie, łańcuch edycji (`parent_asset_id`) |
| GET | `/assets/{asset_id}/content` | `nexus.studio`, `.read` | przekierowanie 302 na podpisany adres pobrania z Nexus Cloud |
| GET | `/assets/{asset_id}/preview` | `nexus.studio`, `.read` | podgląd WebP do 1024 px (`nexus-imaging.thumbnail`, pamięć podręczna) |
| PATCH | `/assets/{asset_id}` | `nexus.studio` | nazwa, tagi, przypisanie do projektu |
| DELETE | `/assets/{asset_id}` | `nexus.studio` | usunięcie miękkie zasobu i pliku w Cloud |
| POST | `/renders` | `nexus.studio`, `.write` | zlecenie operacji: `operation`, `inputs[]` (asset_id), `params`, `project_id`; 202 z `render_id`; operacje deterministyczne do 12 Mpx wykonywane synchronicznie (200) |
| GET | `/renders` | `nexus.studio` | historia renderów (`project_id`, `status`) |
| GET | `/renders/{render_id}` | `nexus.studio`, `.read` | stan: `starting`, `running`, `done`, `failed`, `cancelled`; wyniki jako `asset_id[]` |
| GET | `/renders/{render_id}/events` | `nexus.studio` | SSE postępu renderu (`render.step_started`, `render.progress`, `render.step_completed`, `render.completed`, `render.failed`, `render.cancelled`) zbudowane z SSE `task.*` kroków `nexus-agent`; wznowienie `Last-Event-ID` |
| POST | `/renders/{render_id}/cancel` | `nexus.studio` | anulowanie bieżącego kroku (`POST /api/agent/v1/tasks/{task_id}/cancel`); kolejne kroki nie startują |
| POST | `/renders/{render_id}/resume` | `nexus.studio`, `.write` | wznowienie renderu `failed` z `error_code` ∈ {`auth_expired`, `agent_unavailable`} od pierwszego niezakończonego kroku, bez ponownego naliczenia (ten sam `billing_ref.render_id`) |
| POST | `/projects/{project_id}/logo/concepts` | `nexus.studio` | koncepcje znaku: przebieg Agenta Nexus (tryb `studio_logo`) zamienia brief na opisy obrazu, potem render `image_generate` ×N wariantów |
| POST | `/projects/{project_id}/logo/vectorize` | `nexus.studio` | wektoryzacja wybranego konceptu (`vectorize`) |
| POST | `/projects/{project_id}/brand-kit` | `nexus.studio` | zestaw identyfikacji: znak (SVG), warianty (poziomy, pionowy, sygnet, monochromatyczny, negatyw), paleta, kroje, reguły kontrastu — zasób `brand_kit` + plik `_brand.yml` |
| POST | `/projects/{project_id}/export` | `nexus.studio` | pakiet eksportu według presetu (`web`, `print`, `social`, `app_icons`, `favicon`) — render `export_pack`, wynik ZIP + pliki w `Nexus/Studio/Eksport/` |
| GET | `/icons/search` | `nexus.studio` | Iconify: `q`, `set`, `license` (`commercial`, `any`), `limit`; zwraca SVG i licencję zestawu |
| POST | `/icon-sets/{project_id}/icons` | `nexus.studio` | dodanie ikon (z Iconify albo własnego SVG po sanitizacji) do zestawu |
| POST | `/icon-sets/{project_id}/build` | `nexus.studio` | budowa zestawu: font ikon (WOFF2/TTF + CSS), sprite SVG, komplet favicon/PWA — render `icon_build` |
| GET | `/library/search` | `nexus.studio` | biblioteka serwera: działy `grafika` (ilustracje, wzory teł, makiety, kroje, zdjęcia wolnych licencji), `media` (muzyka, przejścia), `ruch` (`dzial`, `rodzaj`, `q`, `license`) |
| POST | `/library/import` | `nexus.studio` | skopiowanie pozycji biblioteki serwera do zasobów użytkownika (z plikiem licencji) |
| GET | `/usage` | `nexus.studio` | zużycie w okresie: liczba renderów, kredyty, zajętość `Nexus/Studio/` |
| POST | `/ops/{operation}` | `nexus.studio.internal` (`nexus-ai-service`) | API usługowe dla `nexus-ai`: `operation` ∈ {`background-remove`, `background-replace`, `upscale`, `inpaint`, `image-generate`, `image-edit`}; wejście `cloud_file_id` + `etag` (plik w Cloud użytkownika), `params`, `target` (`studio` — `Nexus/Studio/Zasoby/Obrazy/`, albo `caller` — folder pliku źródłowego), `run_id` przebiegu czatu; 202 z `render_id` |
| GET | `/ops/renders/{render_id}` | `nexus.studio.internal` (`nexus-ai-service`) | stan renderu zleconego przez usługę |

Kontrakt OpenAPI publikowany jako `docs/api/openapi.json`; zmiana niekompatybilna wymaga `/v2`.

Trasy, których Studio **nie** wystawia (rozstrzygnięcie uwagi 3 weryfikatora, decyzja „Brak /analysis i /thumbnails w Studio”): `POST /api/studio/v1/analysis` i `POST /api/studio/v1/thumbnails`, zakładane w `docs/architecture/ai.md` (rozdział zależności i krok „Opis obrazu”). Miniatura i analiza deterministyczna załącznika to `nexus-imaging` w procesie `nexus-ai`; opis słowny to przebieg Agenta Nexus. Proponowana treść kroku „Opis obrazu” — rozdział „Ustalenia z innymi dokumentami”, ustalenie „Brak tras /analysis i /thumbnails”.

### 4.3 Wykonanie operacji programami: `kind=program` i `JobSpec` Studio

Rozstrzygnięcie uwagi 1 weryfikatora: Studio **nie** rejestruje szablonów w `nexus-agent` i nie używa rodzaju `studio.<szablon>`. Korzysta wyłącznie z rodzaju `kind=program` z `docs/architecture/agent-nexus.md` (rozdział „Rodzaje zadań — zamknięta lista `kind` (rozstrzygnięcie dla wszystkich usług)”: `program`, `args[]`, `input_file_refs[]`, `text_files{}`, `output_patterns[]`, `as_zip`, `limit_s`, `project_id?`), a wieloetapowość prowadzi samo, według specyfikacji `JobSpec` trzymanej w repozytorium Studio. Ten sam wzorzec stosuje `docs/architecture/video.md` (`nexus_media.jobs.JobSpec`), więc oba składniki wymagają od `docs/architecture/agent-nexus.md` tylko istniejącego rodzaju zadania.

**Specyfikacja (`apps/api/nexus_studio/operations/specs/<operacja>.yaml`, model `renders/jobspec.py`)**

| Pole | Typ | Znaczenie |
|---|---|---|
| `operation` | text | id z katalogu operacji (rozdział „Katalog operacji i programy serwera”) |
| `spec_version` | int | wersja specyfikacji; zmiana kroków, programów lub argumentów podnosi wersję |
| `params_schema` | JSON Schema | parametry od klienta (walidacja przed zleceniem) |
| `steps[]` | lista | kroki wykonywane kolejno |
| `steps[].id` | text | na przykład `cut`, `refine`, `compose`, `mark` |
| `steps[].program` | text | nazwa programu z katalogu `<katalog programów>` (musi być w `allowlist/studio.yaml`) |
| `steps[].args[]` | lista | argumenty z podstawieniami `{input}`, `{prev.<id>.out}`, `{param.<nazwa>}`, `{out}`; podstawienia tylko wartościami po walidacji schematem (bez powłoki) |
| `steps[].inputs` | `source` \| `prev:<id>` | pliki wejściowe kroku: wejście renderu albo wynik poprzedniego kroku |
| `steps[].output_patterns[]` | lista | wzorce plików wynikowych (przekazywane do `docs/architecture/agent-nexus.md`) |
| `steps[].limit_s` | int | 10–3600 (`docs/architecture/agent-nexus.md`) |
| `steps[].heavy` | bool | krok ciężkiego modelu (jednostka z limitem pamięci ciężkiego modelu, start od razu — `docs/architecture/agent-nexus.md`, rozdział „`JobRequest` i `JobSpec` (wiele kroków programów)”) |
| `steps[].in_process` | text null | zamiast programu: funkcja `nexus_imaging` wykonana przez Studio między krokami (na przykład `compose.compose_background` w `background_blur`) |
| `final` | lista | które wyniki są wynikiem renderu (`prev:<id>`) |

Przykład `background_blur@1`: krok `cut` — `rembg` (`i -m birefnet-general {input} {out}`), `heavy=true`; krok `compose` — `in_process: compose.compose_background(mode=blur)`; krok `encode` — `cjpegli` dla wyniku JPEG; `final: [prev:encode]`.

**Wykonawca (`renders/executor.py`)**

| Etap | Działanie | Kontrakt `docs/architecture/agent-nexus.md` |
|---|---|---|
| 1. Przyjęcie | `POST /renders`: walidacja `params`, limity (rozdział „Bezpieczeństwo i limity”), kontrola salda `GET /api/billing/v1/internal/credit-balances/{sub}`; zapis `renders` ze **zrzutem specyfikacji** `job_spec` (jsonb) i `spec_version` | — |
| 2. Krok programowy | `POST /api/agent/v1/tasks` z `kind=program`, `source_service=studio`, `payload` = krok po podstawieniu, `output_folder=Nexus/Studio/.prace/<render_id>/<step_id>/`, nagłówek `Idempotency-Key: <render_id>:<step_id>:<attempt>`; zapis `render_steps.task_id` | `docs/architecture/agent-nexus.md`, rozdziały „Trasy REST” i „Rodzaje zadań — zamknięta lista `kind` (rozstrzygnięcie dla wszystkich usług)”; idempotencja 24 h |
| 3. Postęp | `GET /api/agent/v1/tasks/{task_id}/events` (SSE `task.started`, `task.progress`, `task.completed`, `task.failed`, `task.cancelled`), przekazywane jako SSE renderu `GET /renders/{id}/events` | `docs/architecture/agent-nexus.md`, rozdział „Trasy REST” |
| 4. Koniec kroku | zdarzenie szyny `agent.task.completed` / `agent.task.failed` z filtrem `source_service=studio` (źródło prawdy), `output_file_refs[]` — wejście następnego kroku | `docs/architecture/agent-nexus.md`, rozdział „Zdarzenia na szynie (r04) — `agent.*`” |
| 5. Krok w procesie | pobranie pliku z Cloud, funkcja `nexus_imaging`, zapis wyniku do `.prace/` | — |
| 6. Zakończenie | przeniesienie wyników `final` do `Nexus/Studio/…` (albo `target=caller`), rejestracja `assets` z `parent_asset_id`, usunięcie `.prace/<render_id>/` (`docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych”: pliki pośrednie usuwane po zadaniu), `studio.render.completed` | `cloud` API plików |
| 7. Anulowanie | `POST /api/agent/v1/tasks/{task_id}/cancel` dla bieżącego kroku; kolejne kroki nie startują | `docs/architecture/agent-nexus.md`, rozdział „Trasy REST” |
| 8. Uzgadnianie | `reconciler.py` co 60 s: kroki `running` bez zdarzenia od 5 min — `GET /api/agent/v1/tasks/{task_id}`; po restarcie Studio rendery wznawiają się od pierwszego niezakończonego kroku | `docs/architecture/agent-nexus.md`, rozdział „Trasy REST” |

Wersje: render w toku zawsze kończy się na swoim zrzucie `job_spec`, więc wydanie nowej specyfikacji (albo cofnięcie Studio) nie zmienia renderów trwających; wersję operacji zapisuje para `operation` + `spec_version` w `renders`.

Lista dozwolona programów: plik `allowlist/studio.yaml` (programy wszystkich specyfikacji, `heavy_allowed` dla `rembg`, `transparent-background`, `realesrgan`, `iopaint`, `sd-cpp`, `sd-cpp-serwer`, `danaco-twarze`, `logo3d`, `mockup`, `ocena-estetyki`), wydawany w artefakcie `nexus-studio` i wczytywany przez `nexus-agent` do `agent.service_program_allowlist` (wiersze `service=studio`) z manifestu budowy głównej. Mechanizm wczytania: `docs/architecture/agent-nexus.md`, rozdział „`agent.service_program_allowlist`” (ustalenie „Wieloetapowy JobSpec po stronie Studio i lista dozwolona service=studio”).

Ciągłość uprawnień: kroki 2+ startują po zakończeniu poprzedniego, kiedy token użytkownika z żądania może już wygasnąć (access token 15 min). Studio zleca je trasą `POST /api/agent/v1/internal/tasks` tokenem usługi `nexus-studio-service` (`client_credentials`) z polami `on_behalf_of_user_id` i `parent_task_id`, przyjmowaną tylko, gdy `parent_task_id` należy do tego samego użytkownika i usługi i zakończył się w ostatnich 10 min (`docs/architecture/agent-nexus.md`, rozdział „Trasy REST”; ustalenie „Kontynuacja kroków renderu tokenem usługi”).

Rozliczenie (decyzja „Rozliczenie renderu”): rezerwację i raport zużycia zadań wykonuje `nexus-agent` (`docs/architecture/agent-nexus.md`, rozdział „Raportowanie zużycia kredytów do `nexus-billing`”). Studio przekazuje w polu `billing` zadania (`docs/architecture/agent-nexus.md`, rozdział „Trasy REST”: `service`, `estimate_credits`, `units`) `service="studio"` i `units` = `{operation, render_id, step_index}`; `nexus-billing` wycenia render ceną operacji z cennika Studio (pierwszy krok), kolejne kroki tego samego renderu mają cenę 0 (ustalenie „Cennik usługi studio po billing.units.operation”). Studio samo raportuje wyłącznie operacje wykonywane w całości w procesie (klasa deterministyczna).

### 4.4 Zdarzenia

Nazwy według `docs/architecture/overview.md`, rozdział „Zdarzenia”, i dokumentów wydawców (`docs/architecture/agent-nexus.md`, rozdział „Zdarzenia na szynie (r04) — `agent.*`”, `docs/architecture/cloud.md`, `docs/architecture/billing.md`). Usunięcie i eksport konta przychodzą z szyny jako `identity.account.deleted` i `identity.account.export_requested` (rozstrzygnięcia wiążące „Usunięcie konta” i „Eksport danych”). Publikacja przez `studio.event_outbox` w tej samej transakcji co zmiana stanu (rozstrzygnięcie wiążące „Tabela wychodząca”); odbiór idempotentny przez `studio.processed_events`.

| Kierunek | Typ | Dane (`data`) | Odbiorcy / nadawca |
|---|---|---|---|
| emitowane | `studio.project.created` | `project_id`, `kind`, `workspace_id` | obserwowalność (`docs/adr/0012-observability.md`) |
| emitowane | `studio.project.deleted` | `project_id`, `hard`, `workspace_id` | `workspace` (`docs/architecture/workspace.md`: `workspace_resources.deleted_at`), `search` |
| emitowane | `studio.asset.created` | `asset_id`, `kind`, `origin`, `ai_generated`, `cloud_path`, `bytes`, `workspace_id` | `search`, obserwowalność (`docs/adr/0012-observability.md`) |
| emitowane | `studio.asset.deleted` | `asset_id`, `hard`, `cloud_path`, `workspace_id` | `workspace` (`docs/architecture/workspace.md`), `search` |
| emitowane | `studio.render.started` | `render_id`, `operation`, `spec_version`, `source_service` | obserwowalność (`docs/adr/0012-observability.md`) |
| emitowane | `studio.render.completed` | `render_id`, `operation`, `output_asset_ids`, `credits`, `duration_ms`, `run_id` | `ai` (odnośnik w rozmowie), `home.notifier` (`docs/adr/0007-notifications.md`) |
| emitowane | `studio.render.failed` | `render_id`, `operation`, `error_code`, `failed_step` | `ai`, `home.notifier` (`docs/adr/0007-notifications.md`) |
| emitowane | `studio.brand_kit.published` | `project_id`, `asset_id` | `builder` (`docs/architecture/builder.md`: motyw strony z palety i krojów) |
| emitowane | `studio.account.purge_failed` | `deletion_id`, `error_code` | obserwowalność (`docs/adr/0012-observability.md`, alert); zdarzenie `identity.account.deleted` wraca do ponowienia w grupie `studio.events` |
| odbierane | `agent.task.completed`, `agent.task.failed` (filtr `source_service=studio`) | koniec kroku renderu: `task_id`, `output_file_refs[]` | `agent-nexus` (`docs/architecture/agent-nexus.md`, rozdział „Zdarzenia na szynie (r04) — `agent.*`”) |
| odbierane (SSE, nie szyna) | `task.started`, `task.progress`, `task.cancelled` z `GET /api/agent/v1/tasks/{task_id}/events` | postęp i anulowanie kroku | `agent-nexus` (`docs/architecture/agent-nexus.md`, rozdział „Trasy REST”) |
| odbierane | `cloud.file.moved` (`old_path`, `new_path`), `cloud.file.deleted` (`path`, `trash_item_id`), `cloud.file.restored` | synchronizacja `assets.cloud_path`; usunięcie do kosza — `assets.deleted_at`; przywrócenie — wyczyszczenie `deleted_at` | `cloud` (`docs/architecture/cloud.md`) |
| odbierane | `billing.entitlements.changed` | `nexus_active=false` — tryb tylko do odczytu; unieważnienie pamięci podręcznej limitów planu | `platnosci` |
| odbierane | `identity.account.deleted` (`id`, `subject`, `data.deletion_id`, `data.organization_ids`), grupa `studio.events` | usunięcie danych konta i potwierdzenie `receipts/studio` (rozdział „Kontrakt prywatności”) | `nexus-identity` (`tozsamosc`; odbiorca fazy 1 w `deletion_consumers`) |
| odbierane | `identity.account.export_requested` (`subject`, `data.export_id`, `data.required_parts[]`) | przygotowanie i zapis części eksportu `parts/studio`, gdy `required_parts` zawiera `studio` | `nexus-identity` (rozstrzygnięcie wiążące „Eksport danych”) |
| odbierane | `workspace.member.removed` | unieważnienie pamięci podręcznej ról | `workspace` (`docs/architecture/workspace.md`) |

Koperta według `docs/architecture/overview.md`, rozdział „Zdarzenia”: `id` (UUID), `type`, `data_version`, `source` (`nexus-studio/api` — rozstrzygnięcie wiążące „Koperta zdarzeń”), `subject` (`sub` konta albo `null`), `time` (RFC 3339 UTC), `request_id`, `data`; `org_id`, `run_id` i `traceparent` (W3C, `docs/adr/0012-observability.md`) przenoszone w `data`. Studio buduje ją biblioteką `nexus-api-contracts` (decyzja „Koperta zdarzeń”).

### 4.5 Trasy wewnętrzne `/api/studio/v1/internal`, kontrola stanu i metryki

| Metoda | Ścieżka | Wołający (zakres `nexus.studio.internal`, lista `x-nexus-clients`) | Opis |
|---|---|---|---|
| GET | `/api/studio/v1/internal/resources/{resource_type}/{resource_id}/access?user_id=` | `nexus-workspace` (`docs/architecture/workspace.md`, rozdział „Trasa sprawdzenia dostępu do zasobu”) | `resource_type` ∈ {`project`, `asset`}; 200 `{"title","owner_user_id"}`, gdy `user_id` jest właścicielem albo zasób ma `workspace_id`, a `GET /api/workspace/v1/internal/access` zwraca rolę; w każdym innym przypadku 404 (także dla usuniętych miękko) |
| GET | `/api/studio/v1/internal/library/search?dzial=&rodzaj=&q=&license=` | `nexus-video-service`, `nexus-audio-service` (`docs/architecture/video.md`, `docs/architecture/audio.md`) | wyszukiwanie w katalogu biblioteki serwera, działy `grafika`, `media`, `ruch`; pozycja: `item_id`, `dzial`, `rodzaj`, `title`, `path` (względem `<katalog programów>/zasoby`), `license` (SPDX), `attribution_required`, `attribution`, `duration_ms` (media) |
| GET | `/api/studio/v1/internal/library/items/{item_id}` | jak wyżej | jedna pozycja z licencją i podpisem autora — sprawdzenie przy planowaniu renderu `video`/`audio`; nieznana pozycja — 404 |
| GET, HEAD | `/health/live` (port HTTP, poza prefiksem API) | sonda blackbox, `doctor --ekosystem` | proces żyje, bez sprawdzania zależności, < 50 ms; z zewnątrz Caddy odpowiada `404` |
| GET, HEAD | `/health/ready` (port HTTP) | jak wyżej | wynik lekkich kontroli zależności z pamięci podręcznej ≤ 30 s: baza, Valkey, API Cloud, API `nexus-agent`; 200 albo 503 z listą nazw nieudanych kontroli, bez szczegółów |
| GET | `/metrics` | Prometheus (port wewnętrzny) | metryki z rozdziału „Obserwowalność” |

Usunięcie danych konta i część eksportu nie mają tras — Studio jest konsumentem `identity.account.deleted` i `identity.account.export_requested` (rozdział „Kontrakt prywatności”).

## 5. Model danych (PostgreSQL, schemat `studio`)


| Tabela | Kolumny (typ) | Klucze i indeksy |
|---|---|---|
| `studio.projects` | `id` uuid, `user_id` uuid, `org_id` uuid null, `workspace_id` uuid null, `kind` text (`graphic`, `logo`, `icon_set`, `brand_kit`, `photo_edit`), `title` text, `brief` jsonb, `document` jsonb (warstwy, plansze, rozmiar, preset kadru), `document_version` int, `cloud_path` text, `cover_asset_id` uuid null, `created_at`, `updated_at`, `deleted_at` timestamptz null | PK `id`; `ix_projects_user_updated (user_id, updated_at desc) where deleted_at is null`; `ix_projects_workspace (workspace_id)`; CHECK `kind` |
| `studio.assets` | `id` uuid, `user_id`, `org_id`, `project_id` uuid null FK — projects, `parent_asset_id` uuid null FK — assets, `kind` text (`source`, `generated`, `edited`, `vector`, `icon`, `font`, `palette`, `brand_kit`, `export`, `mask`), `origin` text (`upload`, `cloud_import`, `render`, `server_library`, `iconify`), `cloud_path` text, `cloud_file_id` text, `cloud_etag` text, `mime` text, `bytes` bigint, `width` int, `height` int, `sha256` char(64), `ai_generated` bool, `digital_source_type` text null, `c2pa_signed` bool, `license` jsonb (`spdx`, `source`, `author`, `attribution_required`, `commercial_ok`), `tags` text[], `created_at`, `deleted_at` | PK `id`; `ix_assets_user_project (user_id, project_id)`; `ix_assets_user_kind (user_id, kind)`; `ux_assets_cloud (user_id, cloud_file_id)` unikalny; `ix_assets_sha (user_id, sha256)` (deduplikacja wgrań) |
| `studio.renders` | `id` uuid, `user_id`, `org_id`, `project_id` uuid null, `operation` text (id z katalogu), `spec_version` int null (null dla operacji w procesie), `job_spec` jsonb null (zrzut specyfikacji po walidacji), `params` jsonb, `input_asset_ids` uuid[], `output_asset_ids` uuid[], `target` jsonb (`studio` albo `caller` z folderem Cloud), `status` text (`starting`, `running`, `done`, `failed`, `cancelled`), `current_step` int, `progress` text, `source_service` text (`studio`, `ai`, `agent`), `source_app` text null (z przebiegu: `photos`, `ai`, `builder`…), `run_id` uuid null (przebieg Agenta, gdy zlecił agent albo czat), `request_id` text, `model` text null, `credits` int, `error_code` text null, `failed_step` text null, `created_at`, `started_at`, `finished_at` | PK `id`; `ix_renders_user_created (user_id, created_at desc)`; `ix_renders_active (status) where status in ('queued','running')`; `ix_renders_run (run_id) where run_id is not null`; CHECK `status`, CHECK `source_service` |
| `studio.render_steps` | `render_id` uuid FK — renders on delete cascade, `step_index` int, `step_id` text, `program` text null, `in_process` text null, `task_id` uuid null (identyfikator zadania `agent.tasks.id` z `docs/architecture/agent-nexus.md`), `attempt` int, `status` text (`pending`, `starting`, `running`, `completed`, `failed`, `cancelled`), `input_file_refs` text[], `output_file_refs` text[], `error_code` text null, `started_at`, `finished_at`, `last_event_at` | PK (`render_id`, `step_index`); `ux_render_steps_task (task_id)` unikalny częściowy `where task_id is not null`; `ix_render_steps_stale (status, last_event_at) where status in ('queued','running')` (uzgadnianie) |
| `studio.audit_log` | model z `docs/adr/0013-security-and-gdpr.md`, rozdział „Model wpisu”: `id` uuid v7, `time`, `component` (= `studio`), `action`, `outcome` (`success`, `denied`, `failed`), `actor_type` (`user`, `agent_run`, `operator`, `system`), `actor_id`, `subject_sub`, `org_id`, `run_id`, `request_id`, `target_type`, `target_id`, `details` jsonb (bez treści: liczba plików, bajty), `ip_prefix` cidr null, `auth_context` jsonb, `prev_hash` bytea, `entry_hash` bytea, `forwarded_at` null | PK `id`; `ix_audit_subject (subject_sub, time desc)`; `ix_audit_action (action, time)`; `ix_audit_forward (forwarded_at) where forwarded_at is null`; rola aplikacji tylko `INSERT`, `SELECT`; pseudonimizacja rolą `nexus_studio_maintenance` |
| `studio.event_outbox` | `id` uuid (= `id` koperty), `stream` text, `envelope` jsonb, `attempts` int, `last_error` text null, `created_at`, `published_at` null (rozstrzygnięcie wiążące „Tabela wychodząca”) | PK `id`; `ix_outbox_pending (created_at) where published_at is null` |
| `studio.processed_events` | `group_name` text, `event_id` uuid, `processed_at` | PK `(group_name, event_id)`; `(processed_at)` dla retencji 7 dni |
| `studio.purges` | `deletion_id` uuid, `user_id` uuid, `status` (`running`, `completed`, `failed`), `counts` jsonb, `error_code` null, `started_at`, `finished_at` | PK `deletion_id`; `ix_purges_user (user_id)` — idempotencja `purge` i odpowiedź przy powtórzeniu |

Katalog działań `studio.audit_log` (`docs/adr/0013-security-and-gdpr.md`, rozdział „Katalog działań rejestrowanych (minimum)” i propozycja uzupełnienia): `asset.deleted_permanently` (z katalogu `docs/adr/0013-security-and-gdpr.md`), `project.deleted_permanently`, `account.purged`, `export.part_prepared` — trzy ostatnie do dopisania w katalogu `docs/adr/0013-security-and-gdpr.md` (ustalenie „Odbiorca procedury usunięcia i część eksportu”).

Zasady: każda tabela z danymi użytkownika (`projects`, `assets`, `renders`, `purges`) ma `user_id` i `org_id`; `render_steps` dziedziczy właściciela przez `render_id`; zapytania zawsze filtrowane `user_id` (lub `org_id` przez członkostwo z `nexus-workspace`); pliki nigdy w bazie — tylko odnośnik do Cloud. Wersje projektu: `document_version` z optymistyczną blokadą; historia wersji pliku projektu przez wersje plików Nextcloud (bez osobnej tabeli).

Układ w Nexus Cloud (katalog użytkownika):

```
Nexus/Studio/
├── Projekty/<tytuł projektu>/        # plik projektu projekt.json + zasoby projektu
├── Zasoby/                           # biblioteka użytkownika: Logo/, Ikony/, Kroje/, Palety/, Obrazy/
├── Eksport/<tytuł projektu>/<data>/  # pakiety eksportu (ZIP i pliki)
└── .prace/<render_id>/<krok>/      # pliki pośrednie kroków renderu; usuwane po zakończeniu renderu i przez zadanie retencji po 24 h
```

## 6. Katalog operacji i programy serwera


Kolumna „Wykonanie”: `nexus-imaging` = w procesie Studio; `JobSpec` `<nazwa>` = specyfikacja `operations/specs/<nazwa>.yaml` wykonywana krokami `kind=program` (rozdział „Wykonanie operacji programami: `kind=program` i `JobSpec` Studio”). Nazwy programów potwierdzone narzędziem `lista` (dziedziny `grafika`, `obraz`, `3d`, `ai`, `danaco`) i, gdzie zaznaczono, `opis`. „Kredyty” — wartości obecne w `KOSZT_NARZEDZI` albo propozycja do `docs/adr/0003-billing-and-payments.md` (oznaczone „prop.”).

| Operacja (`operation`) | Klasa | Wykonanie | Program serwera (dziedzina) | Potwierdzenie | Kredyty |
|---|---|---|---|---|---|
| `crop`, `rotate`, `resize`, `aspect_preset` | deterministyczna | `nexus-imaging` w procesie | — (Pillow, libvips przez pyvips) | — | 0 |
| `adjust` (balans bieli, poziomy, ekspozycja, cienie/światła, kontrast lokalny, nasycenie, temperatura, wyostrzanie, odszumianie) | deterministyczna | `nexus-imaging` | — (OpenCV) | — | 0 w Photos, 2 prop. w Studio przy wsadzie > 20 plików |
| `retouch_portrait` (deterministyczny) | deterministyczna | `nexus-imaging` | — | — | 8 (dziś) — 2 prop. |
| `erase_simple` (`cv2.inpaint`) | deterministyczna | `nexus-imaging` | — | — | 10 (dziś) — 2 prop. |
| `background_replace` dla obrazu z alfą | deterministyczna | `nexus-imaging.compose` | — | — | 0 |
| `convert` / `compress` | deterministyczna | `JobSpec` `export_pack` przy formatach programowych | `cjpegli`, `mozjpeg-cjpeg`, `cwebp`, `avifenc`, `cjxl`, `oxipng`, `pngquant`, `vips` (obraz) | lista; `vips` opis | 1 prop. |
| `metadata_strip` | deterministyczna | `nexus-imaging` (Pillow) albo `exiftool` w eksporcie | `exiftool` (obraz) | lista | 0 |
| `background_remove` | model | `JobSpec` `background_remove` | `rembg` z `-m birefnet-general` albo `-m isnet-general-use`; tryb dokładny `transparent-background` (obraz) | opis obu | 6 |
| `background_blur` | model | `JobSpec` `background_blur` (krok programu wycinania + krok w procesie `nexus-imaging.compose(blur)`) | `rembg` (obraz) | opis | 6 |
| `matting_refine` (włosy, futro) | model/algorytm | `JobSpec` `background_remove` krok `refine` | `pymatting` (obraz) | lista | 0 dodatkowo |
| `upscale` ×2/×3/×4 | model | `JobSpec` `upscale` | `realesrgan` (`-n realesrgan-x4plus` zdjęcia, `realesr-animevideov3` grafika) (obraz) | opis | 20 |
| `inpaint` (LaMa) | model | `JobSpec` `inpaint` | `iopaint run --model=lama --device=cpu` (obraz) | opis | 10 |
| `face_restore` | model | `JobSpec` `face_restore` | `danaco-twarze` (danaco) | lista | 10 prop. |
| `image_generate` | model | `JobSpec` `image_generate` | `sd-cpp` (pojedynczy obraz) albo `sd-cpp-serwer` (seria, model w pamięci); modele Z-Image-Turbo, FLUX.2 klein 4B, Qwen-Image 2512 (ai) | opis obu | 15 prop. za obraz 1024 px, 4 prop. za podgląd 512 px |
| `image_edit_prompt` | model | `JobSpec` `image_edit_prompt` | `sd-cpp` z Qwen-Image-Edit 2511 (ai); **bez** `flux-kontext` w produkcji (licencja niekomercyjna) | opis `sd-cpp`, `flux-kontext` | 20 prop. |
| `vectorize` (logo czarno-białe) | deterministyczna | `JobSpec` `vectorize` | `magick` — `potrace` (grafika) | opis obu | 2 prop. |
| `vectorize_color` | deterministyczna | `JobSpec` `vectorize` | `python-druk` (vtracer) (grafika) | lista | 2 prop. |
| `svg_optimize`, `svg_lint` | deterministyczna | `JobSpec` `export_pack` | `svgo`, `svglint` (grafika) | lista | 0 |
| `svg_render` (SVG — PNG/PDF/EPS) | deterministyczna | `JobSpec` `export_pack` | `resvg`, `inkscape` (`--export-text-to-path`), `rsvg-convert` (grafika) | opis `inkscape` | 1 prop. |
| `print_pdf` (PDF/X, CMYK) | deterministyczna | `JobSpec` `export_pack` | `inkscape` — `collink`/`tificc`/`transicc` (profile ICC), `scribus` (grafika) | lista | 3 prop. |
| `palette_extract`, `palette_build`, `contrast_check` | deterministyczna | `nexus-imaging` + `JobSpec` `export_pack` | `okolors`, `pastel`, `apca-kontrast`, `python-kolor` (grafika); **bez** `colormind` (zewnętrzne API) | lista | 0 |
| `font_search`, `font_subset` | deterministyczna | `library` + `JobSpec` `export_pack` | `kroje-szukaj`, `pyftsubset`, `hb-view` (grafika) | lista | 0 |
| `brand_kit_validate` | deterministyczna | `JobSpec` `export_pack` | `python-brand-yml` (grafika) | lista | 0 |
| `favicon_pack` | deterministyczna | `JobSpec` `icon_build` | `favicons`, `pwa-asset-generator` (grafika) | opis `favicons` | 1 prop. |
| `icon_search` | deterministyczna | `icons` (odczyt indeksu Iconify w procesie, jak `tools/ikony.py`) | zbiór `danaco-ikona` / `iconify-api` (danaco, grafika) | opis `danaco-ikona` | 0 |
| `icon_font`, `icon_sprite` | deterministyczna | `JobSpec` `icon_build` | `oslllo-svg-fixer` — `fantasticon`; `svg-sprite` (grafika) | lista | 1 prop. |
| `brand_logo_lookup` (logo partnerów do sekcji integracji) | deterministyczna | `library` | `logo-marki --komercyjne` bez `--online` (grafika) | opis | 0 |
| `qr_brand` | deterministyczna | `JobSpec` `export_pack` | `qr-marka`, `segno` (grafika) | lista | 0 |
| `logo_3d` | model renderu (Blender Cycles, bez wag ML) | `JobSpec` `logo_3d` | `logo3d` (3d) | opis | 15 prop. (minuty CPU) |
| `mockup_business_card` | render | `JobSpec` `mockup` | `mockup` (3d; zależy od `blenderproc`, `deepbump`) | opis | 10 prop. |
| `server_library_search` | deterministyczna | `library` | `danaco-zasoby`, `zdjecia-szukaj` (offline Unsplash Lite), `muzea-cc0` (danaco, grafika) | opis `danaco-zasoby` | 0 |
| `provenance_mark` | deterministyczna | oznaczenie wyjścia programu generatywnego w `nexus-agent` (`pochodzenie.oznacz`, ta sama ścieżka wyjścia dla `run_program` i `kind=program`, decyzja „pochodzenie.py w nexus-agent”); Studio sprawdza znacznik po każdym kroku generatywnym, a przy jego braku dokłada krok `mark` (`exiftool`) w `JobSpec` | `exiftool`; etap 2 `c2patool` (obraz) | opis `c2patool` | 0 |
| `quality_score` (wybór najlepszego wariantu) | model | `JobSpec` `image_generate` krok opcjonalny | `ocena-estetyki` (obraz) | lista | 0 |

Programy z katalogu **wyłączone** ze Studio w produkcji: `flux-kontext` (FLUX.1 [dev] Non-Commercial), `colormind` (dane wychodzą do publicznego API), `vectorizer-ai` (płatne API zewnętrzne, dane klienta poza serwerem), `logo-marki --online`, `pixabay`, `szukaj-zdjec` z kluczami Pexels/Unsplash (zewnętrzne API — tylko po decyzji właściciela), `krita-mcp`, `penpot-mcp`, `figma-mcp`, `photopea` (sterowanie programami okienkowymi, poza zakresem v1).

## 7. Zależności od innych składników


| Składnik | Co Studio potrzebuje | Interfejs |
|---|---|---|
| `tozsamosc` | tokeny ES256, JWKS, zakresy `nexus.studio*`, klienci `nexus-studio-web` i `nexus-studio-service`, tokeny usług, wymiana tokenu RFC 8693 | OIDC (`docs/architecture/identity.md`) |
| `platnosci` | oświadczenia planu, zdarzenie `billing.entitlements.changed`, saldo kredytów przed zleceniem, cennik operacji Studio wyceniający `billing.units` zadań (decyzja „Rozliczenie renderu”), zgłaszanie zużycia operacji w procesie | `docs/architecture/billing.md`; `GET /api/billing/v1/internal/credit-balances/{sub}`, `POST /api/billing/v1/internal/credit-reservations/{reservation_id}/capture` (nazwy według `docs/architecture/agent-nexus.md`, rozdziały „Raportowanie zużycia kredytów do `nexus-billing`” i „Silnik przebiegu (stan dzisiejszy i docelowy)”) |
| `design` | komponenty (FileDrop z wyborem z Cloud, Segmented, Slider, kolor), tokeny, powłoka | pakiety `@nexus/design-*` (`docs/architecture/design.md`) |
| `platforma` | potok wydań, przedsionek, produkcja wewnętrzna, systemd | `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna” |
| `cloud` | zapis/odczyt `Nexus/Studio/`, podpisane adresy pobrania, zdarzenia `cloud.file.moved`, `cloud.file.deleted`, `cloud.file.restored`, licznik przestrzeni, usunięcie folderu konta przy usunięciu konta | API `/api/cloud/v1` i trasy wewnętrzne `nexus-cloud` (`docs/architecture/cloud.md`), `docs/adr/0004-shared-data-and-sync.md` |
| `photos` | brak zależności w kodzie: Photos w wersji 1 nie używa `nexus-imaging` (`docs/architecture/cloud.md`: miniatury na libvips we własnym `renditions/`) i nie woła Studio; operacje Premium na zdjęciu idą przez punkt `photos.photo.actions` — przebieg Agenta — `studio_render` z `target=caller` | ustalenie „Photos w wersji 1 bez zależności od artefaktu Premium” (rozdział „Ustalenia z innymi dokumentami”), decyzja „Przejście pakietu nexus-imaging do nexus-platform” |
| `agent-nexus` (`docs/architecture/agent-nexus.md`) | zadania `kind=program` (`POST /api/agent/v1/tasks`, SSE `/tasks/{task_id}/events`, anulowanie), zdarzenia `agent.task.completed`/`agent.task.failed`, lista dozwolona `service=studio` (ustalenie „Wieloetapowy JobSpec po stronie Studio i lista dozwolona service=studio”), kontynuacja kroków tokenem usługi (ustalenie „Kontynuacja kroków renderu tokenem usługi”), pole `billing` zadań (ustalenie „Cennik usługi studio po billing.units.operation”), rejestr narzędzi z pakietu `nexus_studio_agent_tools` przez punkt wejścia `nexus_agent.tools` (ustalenie „Pakiet nexus_studio_agent_tools i wygaszenie 8 dawnych narzędzi”; `docs/architecture/agent-nexus.md`, decyzja „Punkty wejścia pakietów: `nexus_agent.tools`, `nexus_agent.modes`, `nexus_agent.routers`”), rejestr licencji wag `modele.yaml` z kontrolą `sprawdz-licencje-modeli.py` (ustalenie „Jeden rejestr licencji wag modeli”), przebiegi (tryby `studio_logo`, `studio_image`), oznaczanie pochodzenia | `docs/architecture/agent-nexus.md`, rozdziały „Rejestr narzędzi i ich składniki docelowe”, „Trasy REST”, „Zdarzenia na szynie (r04) — `agent.*`” i „Rodzaje zadań — zamknięta lista `kind` (rozstrzygnięcie dla wszystkich usług)”; kroki „Zdarzenia agent.*”, „Zadania w tle”, „Rejestr narzędzi z pakietów składników” |
| `memory` (`docs/architecture/memory.md`) | zgody `nexus.studio.read/write` dla agenta | API zgód `docs/architecture/memory.md` |
| `ai` (`docs/architecture/ai.md`) | odbiorca `/api/studio/v1/ops` (zmiany obrazu z czatu) i wheel `nexus-imaging` (miniatury, analiza załączników, `inspect_files`, skany); bez tras `/analysis`, `/thumbnails` (decyzja „Brak /analysis i /thumbnails w Studio”) | `/api/studio/v1/ops`, wheel `nexus-imaging`; ustalenie „Brak tras /analysis i /thumbnails” |
| `builder` (`docs/architecture/builder.md`) | odbiorca: zasoby i brand kit do stron (zastępuje `do_strony` w `icon_find` i `asset_to_site`) | `GET /assets/{id}/content`, `studio.brand_kit.published` |
| `video`, `audio` (`docs/architecture/video.md`, `docs/architecture/audio.md`) | katalog biblioteki serwera działów `media` i `ruch` przez trasy wewnętrzne `/api/studio/v1/internal/library/*` (decyzja „Biblioteka zasobów serwera”; ustalenie „Katalog biblioteki serwera prowadzony przez Studio”); grafiki Studio trafiają do Video jako pliki z `Nexus/Studio/` | trasy wewnętrzne, Cloud |
| `workspace` (`docs/architecture/workspace.md`) | rola członka przestrzeni (`GET /api/workspace/v1/internal/access`), zdarzenie `workspace.member.removed`; Studio dostarcza trasę `…/resources/{type}/{id}/access` i zdarzenia usunięcia (rozdziały „Trasy wewnętrzne `/api/studio/v1/internal`, kontrola stanu i metryki” i „Zdarzenia”) | `docs/architecture/workspace.md`, rozdział „Trasy wewnętrzne”; krok „Zasoby”; ustalenie „Trasa dostępu do zasobów i zdarzenia usunięcia z workspace_id” |
| `tozsamosc` (usunięcie i eksport konta) | zdarzenia `identity.account.deleted` i `identity.account.export_requested`; potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/studio`; część eksportu `PUT /api/identity/v1/internal/exports/{id}/parts/studio`; wiersz `studio` w `deletion_consumers` (`phase=1`, `required=true`) | rozstrzygnięcia wiążące „Usunięcie konta” i „Eksport danych”; ustalenie „Odbiorca procedury usunięcia i część eksportu” |
| `platforma` (`docs/adr/0013-security-and-gdpr.md`, rozdział „`audit_log` działań nieodwracalnych”) | magazyn centralny `platform.audit_log`, biblioteka `nexus_security.audit` | `docs/adr/0013-security-and-gdpr.md` |

## 8. Migracja kodu z nexus-ai


| Ścieżka źródłowa (względem kodu Nexusa AI 1.0) | Miejsce docelowe | Rodzaj |
|---|---|---|
| `backend/nexus/tools/imaging.py` (całość: analiza, korekty, geometria, skóra) | `nexus-studio/packages/imaging/nexus_imaging/{analysis,adjust,geometry,retouch}.py` | przenieść (wydzielić do pakietu) |
| `backend/nexus/tworczy/obrazy.py`: `parse_color`, `cover_fit`, `linear_gradient`, `compose_background`, `_subject_free_background`, `erase_with_mask`, `regions_mask`, `has_transparency` | `nexus_imaging/compose.py`, `inpaint.py` | przenieść |
| `backend/nexus/tworczy/obrazy.py`: `remove_background` (wywołanie `rembg`) | `operations/specs/background_remove.yaml` (krok `kind=program` w `nexus-agent`) | wydzielić |
| `backend/nexus/tools/obrazy.py` (`remove_background`, `change_background`, `erase_objects`, `_save`, `_preview` z szachownicą) | `apps/api/nexus_studio/renders/` (operacje), `nexus_imaging/formats.py` (`_save`), podgląd szachownicy — `web/src/features/editor` | przenieść i przepisać na renders |
| `backend/nexus/tools/images.py`: `enhance_photo`, `retouch_portrait`, `convert_images`, `_save_bgr`, `_output_suffix` | `nexus_imaging` (operacje `adjust`, `retouch_portrait`, `convert`) | przenieść |
| `backend/nexus/tools/images.py`: `upscale_image`, `_lavapipe_icd` | `operations/specs/upscale.yaml` (program `realesrgan` zamiast bezpośredniej ścieżki `realesrgan-ncnn-vulkan`) | wydzielić |
| `backend/nexus/tools/images.py`: `run_imagemagick` z `MAGICK_ALLOWED`, `MAGICK_VALUE` | `operations/specs/export_pack.yaml` krok `magick_safe` (walidacja argumentów białą listą w `jobspec.py` przed zleceniem) | przenieść |
| Narzędzia ukryte przed agentem (`UKRYTE_PRZED_AGENTEM`): `enhance_photo`, `retouch_portrait`, `upscale_image`, `imagemagick`, `convert_images` (`tools/images.py`), `remove_background`, `change_background`, `erase_objects` (`tools/obrazy.py`) — `docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe”, wiersze 13–17 i 25–27 | nie przechodzą do rejestru `nexus-agent` ani na `kind=tool`; interfejs woła `POST /api/studio/v1/renders`, agent narzędzie `studio_render` (decyzja „8 narzędzi ukrytych nie przechodzi na kind=tool”) | wygasić jako narzędzia; kod — `nexus_imaging` i `operations/specs/` (wiersze wyżej) |
| `backend/nexus/tools/images.py`: `enhance_document_scan`, `_clean_scan`, `_unpaper`, `_images_to_pdf` | `nexus-ai` (`docs/architecture/ai.md`, OCR), korzysta z `nexus_imaging` | poza Studio (przekazać `docs/architecture/ai.md`) |
| `backend/nexus/tools/ikony.py` (`icon_find`, indeks, preferowane zestawy, `_svg_ikony`, `_podglad_ikon`) | `apps/api/nexus_studio/icons/` (wyszukiwanie) + narzędzie `icon_find` w pakiecie `nexus_studio_agent_tools` jako klient `GET /api/studio/v1/icons/search` (ta sama nazwa i schemat wejścia bez `do_strony`) | przenieść; zapis `do_strony` — wygasić (zastępuje Builder) |
| `backend/nexus/tools/zasoby.py` (`asset_library`, `_manifest`, `_pliki`, `POMIJANE*`, `MATERIALY`) — dział `grafika` | `apps/api/nexus_studio/library/` + narzędzie `asset_library` w `nexus_studio_agent_tools` jako klient `GET /library/search` | przenieść |
| `backend/nexus/tools/zasoby.py` i `biblioteki_serwera.py` — dział `media` | `apps/api/nexus_studio/library/` (katalog); widok muzyki w `nexus-audio`, przejścia w `nexus-video` jako filtry wyników Studio | przenieść (ustalenie „Katalog biblioteki serwera prowadzony przez Studio”) |
| `backend/nexus/tools/zasoby.py` — dział `ruch` (WebGL, CSS/JS, shadery, Lottie) | `apps/api/nexus_studio/library/` (katalog); konsumenci: strony (`docs/architecture/builder.md`, `asset_to_site`) i animacje (`docs/architecture/video.md`) | przenieść (ustalenie „Katalog biblioteki serwera prowadzony przez Studio”) |
| `backend/nexus/tools/zasoby.py` (`asset_to_site`) | `nexus-builder` (`docs/architecture/builder.md`) — import z `GET /library/...` | wygasić w Studio |
| `backend/nexus/biblioteki_serwera.py` (opis bibliotek dla instrukcji agenta) | `library/catalog.py` (dane katalogu działu `grafika`); tekst instrukcji — `nexus-agent` (`docs/architecture/agent-nexus.md`) | wydzielić |
| `backend/nexus/api/files.py` `/thumbnail` | `nexus-ai` w procesie przez `nexus_imaging.formats.thumbnail` (`docs/architecture/ai.md`, krok „Opis obrazu” po zmianie według ustalenia „Brak tras /analysis i /thumbnails”) | poza Studio |
| `backend/nexus/api/modules/obrazy.py` (`/api/obrazy/*`, `_decode_mask`, `MAX_MASK_BYTES`) | `apps/api/nexus_studio/renders/routes.py` (`POST /renders`), walidacja maski — `nexus_imaging/limits.py` | przenieść; trasy `/api/obrazy/*` — wygasić po 1 wydaniu z odpowiedzią 410 i wskazaniem `/api/studio/v1` |
| `backend/nexus/tworczy/zadania.py` (`JobRegistry`, `start_tool_job`) — dla obrazów | `studio.renders`, `studio.render_steps` + zadania `kind=program` | wygasić (stan w pamięci zastąpiony trwałym) |
| `backend/nexus/pochodzenie.py` | pozostaje w `nexus-agent` (`docs/architecture/agent-nexus.md`) jako krok wyjścia `run_program` i `kind=program`; Studio zapisuje wynik w `assets.ai_generated`, `digital_source_type`, `c2pa_signed` | bez zmian właściciela; Studio — zbudować od nowa odczyt i prezentację |
| `backend/nexus/platnosci/kredyty.py` `KOSZT_NARZEDZI` (pozycje obrazów) | cennik zużycia `studio` w `nexus-billing` (`docs/architecture/billing.md`) | przenieść wartości |
| `backend/nexus/config.py` `tworczy_rembg_bin`, `tworczy_rembg_model`, `tworczy_rembg_fast_model`, `realesrgan_dir` | parametry specyfikacji `operations/specs/*.yaml` (`isnet-general-use` jako tryb szybki, `birefnet-general` domyślny) | przenieść |
| `backend/nexus/agent/prompt.py` w. 102–137 (tworzenie obrazów, logo, napisy krojem, pochodzenie) | instrukcja trybu `studio_logo` i `studio_image` dostarczana do `nexus-agent` z repozytorium Studio (`apps/api/nexus_studio/logo/instrukcja.md`) | wydzielić |
| `backend/nexus/tools/files.py` (import `analyze_image`) | `nexus-ai` importuje `nexus_imaging.analysis` | zmienić zależność (`docs/architecture/ai.md`) |
| `frontend/src/modules/obrazy/index.tsx` | `nexus-studio/apps/web/src/features/editor/EditorPage.tsx` | przenieść i rozbudować (projekty, zapis do Cloud zamiast „wyników tej sesji”) |
| `frontend/src/modules/obrazy/MaskCanvas.tsx` | `web/src/features/editor/MaskCanvas.tsx` | przenieść |
| `frontend/src/modules/_tworczy/BeforeAfter.tsx` | `web/src/features/editor/BeforeAfter.tsx` | przenieść |
| `frontend/src/modules/_tworczy/ui.tsx` (`FileDrop`, `Segmented`, `Spinner`, `ErrorBanner`) | pakiet `@nexus/design-react` z wyborem pliku z Cloud | przekazać do `design` |
| `frontend/src/modules/_tworczy/http.ts` (`waitForJob`, odpytywanie) | `web/src/api/renders.ts` na SSE `/renders/{id}/events` | przepisać |
| `frontend/src/modules/studio/index.tsx`, `Montaz.tsx` | `nexus-video` / `nexus-audio` (`docs/architecture/audio.md`); do Studio przechodzą tylko presety kadrów `KADRY` jako presety eksportu `social` | poza Studio |
| `backend/tests/test_obrazy_gumka.py`, część `test_tworczy.py` (obrazy), `test_zasoby_biblioteki.py` | `packages/imaging/tests/`, `backend/tests/` | przenieść |
| `backend/tests/test_pochodzenie.py` | `nexus-agent` (`docs/architecture/agent-nexus.md`) | poza Studio |
| — | projekty, zasoby, wersje, logo, brand kit, zestawy ikon, eksport, API usługowe, limity | zbudować od nowa |

## 9. Bezpieczeństwo i limity


**Bezpieczeństwo**
- Izolacja kont: każde zapytanie z `user_id` z tokenu; zasób cudzy — 404; `render_id` i `asset_id` to UUID v4.
- Operacje nieodwracalne (trwałe usunięcie projektu i zasobu, usunięcie danych konta, przygotowanie części eksportu) — `studio.audit_log` według modelu z `docs/adr/0013-security-and-gdpr.md`, rozdział „Model wpisu”, w tej samej transakcji co działanie; `audit_forwarder` przekazuje wpisy do `platform.audit_log`.
- Wgrania: weryfikacja typu po zawartości (Pillow/libmagic), `Image.MAX_IMAGE_PIXELS = 40_000_000` (jak `MAX_PIXELS` w `tools/obrazy.py`), odrzucenie animacji > 300 klatek.
- SVG od użytkownika i z zewnętrznych zbiorów: sanitizacja przed zapisem (usunięcie `script`, atrybutów `on*`, `foreignObject`, odwołań `href` poza `#…` i `data:image/*`) filtrem na `lxml` z testem korpusu złośliwych plików; SVG serwowane z `Content-Type: image/svg+xml`, `Content-Security-Policy: default-src 'none'` i `Content-Disposition: attachment` przy pobraniu.
- Parametry operacji walidowane schematem z katalogu; `magick` tylko z białą listą `MAGICK_ALLOWED`; kroki `JobSpec` to program z listy dozwolonej i argumenty z podstawień po walidacji — bez powłoki i bez skryptów w `text_files`.
- Dane użytkownika nie wychodzą poza serwer: programy z zewnętrznym API wyłączone (rozdział „Katalog operacji i programy serwera”).
- Prywatność eksportu: domyślnie usuwanie EXIF/GPS; obrazy generowane bez metadanych promptu (`--disable-image-metadata` w `sd-cpp` według skillu), z zachowanym znacznikiem IPTC pochodzenia.
- Wizerunek osób: `face_restore` i `image_edit_prompt` na zdjęciu z twarzą wymagają potwierdzenia zgody w interfejsie (pole `consent_likeness=true`), zapis w `renders.params`; zgodne z regułą w `agent/prompt.py` w. 162–164.
- Retencja (`docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych”): usunięte miękko 30 dni; `renders` i `render_steps` 13 miesięcy, potem anonimizacja `params`; pliki pośrednie `.prace/` usuwane po renderze, zapasowo po 24 h; `audit_log` 24 miesiące z pseudonimizacją po usunięciu konta (faza 2, `platforma`); po zdarzeniu `identity.account.deleted` procedura usunięcia danych konta (rozdział „Kontrakt prywatności”). Metryka `nexus_studio_retention_deleted_total`.

### 9.1 Kontrakt prywatności (`docs/adr/0013-security-and-gdpr.md`, rozdziały „Usunięcie konta we wszystkich aplikacjach — jedna procedura” i „Eksport danych (art. 15 ust. 3 i art. 20 RODO)”)

Studio jest odbiorcą fazy 1 procedury usunięcia konta prowadzonej przez `nexus-identity` (moduł `deletion/`; drugiego koordynatora nie ma, moduł `privacy` w `nexus-home` wycofany) oraz uczestnikiem eksportu koordynowanego przez `nexus-identity` (rozstrzygnięcia wiążące „Usunięcie konta” i „Eksport danych”, `docs/architecture/overview.md`, rozdział „Cykl życia konta”). Rejestracja odbiorcy: wiersz w tabeli `deletion_consumers` `nexus-identity` (`consumer=studio`, `phase=1`, `required=true`); część eksportu `studio` w `required_parts` eksportu. Studio nie prowadzi własnego pliku rejestru uczestników.

**Usunięcie danych konta** — wyzwalane zdarzeniem `identity.account.deleted` (`subject`, `data.deletion_id`, `data.organization_ids`) odbieranym z szyny w grupie `studio.events`; konto jest już zablokowane. Idempotentne po `deletion_id` (stan w `studio.purges`). Po wykonaniu kroków 1–5 Studio potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/studio` z `{"deletion_id","result":"deleted"}` (także dla konta, którego Studio nie zna). Przy błędzie zdarzenie nie jest potwierdzane w grupie i wraca do ponowienia; brak potwierdzenia w 24 h — `nexus-identity` publikuje zdarzenie ponownie. Kolejność: dane pochodne — dane główne — pliki.

| Krok | Działanie | Kryterium kroku |
|---|---|---|
| 1 | anulowanie renderów `starting`/`running` konta: `POST /api/agent/v1/tasks/{task_id}/cancel` dla bieżących kroków (token usługi; ustalenie „Kontynuacja kroków renderu tokenem usługi”), status `cancelled` | brak wierszy `render_steps` w stanie `starting`/`running` dla konta |
| 2 | usunięcie danych pochodnych: pamięć podręczna podglądów (`preview_cache`), pliki `.prace/` konta | `preview_cache` = 0 |
| 3 | usunięcie wierszy `render_steps`, `renders`, `assets`, `projects` konta (jedna transakcja na tabelę, paczki po 1000) | 0 wierszy konta w tych tabelach |
| 4 | usunięcie folderu `Nexus/Studio/` przez API `nexus-cloud` (trasa wewnętrzna usunięcia folderu konta); odpowiedź 204 albo 404 z kodem `user_not_found` (konto Cloud usunięte wcześniej przez uczestnika `cloud`) uznawana za sukces; samo 404 bez kodu — błąd (`docs/adr/0013-security-and-gdpr.md` `06/§3.2`) | `cloud_files` = 0 |
| 5 | wpis `studio.audit_log` `account.purged` (`details`: liczby), metryka `nexus_studio_account_purges_total`; potwierdzenie `receipts/studio` | wiersz `studio.purges` `status=done`; potwierdzenie przyjęte przez `nexus-identity` |
| błąd | kod błędu (`cloud_unavailable`, `agent_unavailable`, `db_error`) w dzienniku, zdarzenie `studio.account.purge_failed` dla obserwowalności; zdarzenie `identity.account.deleted` wraca do ponowienia w grupie | — |

`audit_log` konta nie jest usuwany przy usunięciu konta: pseudonimizację `subject_sub` wykonuje `platforma` w fazie 2 (po `identity.account.purged`) we wszystkich schematach, w tym `studio.audit_log` (rola `nexus_studio_maintenance` z uprawnieniem `UPDATE` tylko kolumn `subject_sub`, `ip_prefix`).

**Część eksportu (art. 15 ust. 3 i art. 20 RODO)** — zdarzenie `identity.account.export_requested` z `studio` w `required_parts`; Studio buduje część (ZIP) i zapisuje ją strumieniowo `PUT /api/identity/v1/internal/exports/{id}/parts/studio` z nagłówkiem `Repr-Digest: sha-256=…` w terminie 72 h (rozstrzygnięcie wiążące „Eksport danych”). Zawartość części:

| Plik | Zawartość |
|---|---|
| `projekty.json` | projekty: `id`, `kind`, `title`, `brief`, `document`, daty, `cloud_path` |
| `zasoby.json` | zasoby: metadane, `license`, `ai_generated`, `digital_source_type`, `parent_asset_id`, `cloud_path` |
| `rendery.json` | historia renderów: `operation`, `spec_version`, `params` (bez anonimizowanych), status, kredyty, daty |
| `README.txt` | wyjaśnienie, że pliki graficzne są w części eksportu `cloud` (folder `Nexus/Studio/`) — bez duplikowania plików |

Po przyjęciu części przez `nexus-identity` (odpowiedź `201`) wpis `audit_log` `export.part_prepared`.

**Workspace (`docs/architecture/workspace.md`)**: trasa `GET /api/studio/v1/internal/resources/{resource_type}/{resource_id}/access?user_id=` (rozdział „Trasy wewnętrzne `/api/studio/v1/internal`, kontrola stanu i metryki”) i zdarzenia `studio.project.deleted`, `studio.asset.deleted` z `workspace_id` (rozdział „Zdarzenia”) — `nexus-workspace` ustawia `workspace_resources.deleted_at`. Wartości `resource_type` w `workspace_resources` dla `service=studio`: `project`, `asset`.

**Limity (propozycja do `docs/adr/0002-free-premium-entitlements.md` i `docs/adr/0014-pricing-and-funnel.md`; egzekwuje Studio, kredyty egzekwuje `nexus-billing`)**

| Limit | Wartość | Źródło |
|---|---|---|
| Wejście obrazu | 40 Mpx, 50 MB | `MAX_PIXELS` w `tools/obrazy.py` |
| Wejście powiększania | 12 Mpx | `upscale_image` w `tools/images.py` |
| Maska gumki | 20 MB, 60 Mpx | `MAX_MASK_BYTES`, `_decode_mask` |
| Plików w jednym renderze | 20 (tło), 30 (powiększanie), 100 (korekty) | `max_length` modeli wejścia w `tools/*.py` |
| Renderów aktywnych na użytkownika | bez limitu — każdy render startuje od razu, bez kolejki; pracę ogranicza zakres kredytów | `docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”; `docs/architecture/agent-nexus.md`, rozdział „Start bez kolejki i pojemność serwera (decyzja właściciela 04.10.2026)” |
| Generowanie | domyślnie podgląd 512 px; 1024 px po wyborze wariantu; maks. 4 warianty w jednym zleceniu | skill `sd-cpp` („Na CPU obraz 1024 px to minuty”) |
| Projekty | 500 na użytkownika, 2000 zasobów na projekt | nowe |
| Przestrzeń | wspólny licznik przestrzeni (`docs/architecture/overview.md`, rozdział „Jeden licznik przestrzeni”); Studio nie ma osobnego przydziału | `docs/architecture/overview.md` |
| Saldo | zlecenie odrzucane 402 `brak-kredytow`, gdy saldo < koszt operacji | `PROG_ZLECENIA` w `kredyty.py` |

## 10. Obserwowalność


| Metryka | Typ | Etykiety |
|---|---|---|
| `nexus_studio_http_requests_total` | licznik | `route`, `method`, `status_class` (`2xx`…`5xx`; `docs/adr/0012-observability.md`, rozdział „Stan ujednolicenia architektur składników”) |
| `nexus_studio_http_request_duration_seconds` | histogram | `route` |
| `nexus_studio_renders_total` | licznik | `operation`, `status`, `source_service` |
| `nexus_studio_render_duration_seconds` | histogram | `operation` |
| `nexus_studio_render_start_seconds` | histogram | `operation` |
| `nexus_studio_credits_charged_total` | licznik | `operation` |
| `nexus_studio_assets_bytes` | miernik | — (suma, próbkowana co 15 min) |
| `nexus_studio_upload_rejected_total` | licznik | `reason` (`too_large`, `bad_type`, `svg_unsafe`) |
| `nexus_studio_render_steps_total` | licznik | `operation`, `step_id`, `status` |
| `nexus_studio_agent_task_errors_total` | licznik | `reason` (`rejected`, `timeout`, `reconciled`) |
| `nexus_studio_purge_duration_seconds` | histogram | — |
| `nexus_studio_retention_deleted_total` | licznik | `kind` (`renders`, `scratch_files`, `soft_deleted`) |
| `nexus_studio_account_purges_total` | licznik | `result` |

SLO: API `GET` p95 < 300 ms, dostępność 99,5% miesięcznie; operacje deterministyczne synchroniczne do 12 Mpx p95 < 5 s; `background_remove` p95 < 90 s (tryb szybki < 15 s); udział renderów `failed` z przyczyny serwera < 2% tygodniowo. Dzienniki JSON z `request_id`, `run_id`, `render_id`.

## 11. Ustalenia z innymi dokumentami

| Nr | Dokument | Ustalenie | Stan | Kroki Studio |
|---|---|---|---|---|
| Ustalenie 01 | `docs/architecture/agent-nexus.md` | Studio używa `kind=program` z wieloetapowym `JobSpec` po swojej stronie (rozdział „Wykonanie operacji programami: `kind=program` i `JobSpec` Studio”); lista dozwolona `service=studio` z pliku `allowlist/studio.yaml` w artefakcie Studio, wczytywana przez `nexus-agent` z manifestu budowy głównej | przyjęte (`docs/architecture/agent-nexus.md`, rozdział „`agent.service_program_allowlist`”; krok „Zadania w tle”) | krok „JobSpec i wykonawca renderów na kind=program” |
| Ustalenie 02 | `docs/architecture/agent-nexus.md` | kontynuacja kroków renderu tokenem usługi: `POST /api/agent/v1/internal/tasks` z `on_behalf_of_user_id` i `parent_task_id`; anulowanie przy usuwaniu konta tą samą drogą | przyjęte (`docs/architecture/agent-nexus.md`, rozdział „Trasy REST”) | kroki „JobSpec i wykonawca renderów na kind=program”, „Kontrakt prywatności” |
| Ustalenie 03 | `docs/architecture/ai.md` | trasy `/analysis` i `/thumbnails` nie powstają; miniatura i analiza w procesie `nexus-ai` przez `nexus-imaging`, opis słowny przebiegiem Agenta | przyjęte (`docs/architecture/ai.md`, decyzja „Opis obrazu należy do ai”; krok „Opis obrazu”) | krok „Pakiet nexus-imaging” |
| Ustalenie 04 | `docs/architecture/billing.md` | cennik usługi `studio` po `billing.units.operation` zadań `kind=program`; cena naliczana raz na render (decyzja „Rozliczenie renderu”) | do naniesienia w `docs/architecture/billing.md`, część „Płatności, kredyty i rozliczenia” (cennik usług) | krok „Limity i zużycie” |
| Ustalenie 05 | `docs/architecture/agent-nexus.md` | pakiet `nexus_studio_agent_tools`: `studio_render`, `studio_assets`, `icon_find`, `asset_library`; 8 dawnych narzędzi ukrytych wygaszonych (decyzja „8 narzędzi ukrytych nie przechodzi na kind=tool”) | przyjęte (rejestr `docs/architecture/agent-nexus.md`, rozdział „Rejestr narzędzi i ich składniki docelowe”: `studio` 4) | krok „Pakiet narzędzi agenta nexus_studio_agent_tools” |
| Ustalenie 06 | `docs/architecture/photos.md`, `docs/architecture/ecosystem-structure.md` | Photos w wersji 1 nie zależy od artefaktu Premium; `nexus-imaging` konsumują tylko `nexus-studio` i `nexus-ai`; kontrola jakości budowy głównej odrzuca zależność aplikacji Free od artefaktu Premium (decyzja „Przejście pakietu nexus-imaging do nexus-platform”) | przyjęte (`docs/architecture/photos.md`) | kroki „Pakiet nexus-imaging”, „Wydanie” |
| Ustalenie 07 | `docs/adr/0013-security-and-gdpr.md`, `docs/architecture/identity.md` | odbiorca fazy 1 procedury usunięcia (`identity.account.deleted`, `receipts/studio`), część eksportu `parts/studio`; katalog działań `studio`: `project.deleted_permanently`, `account.purged`, `export.part_prepared` | do naniesienia w `docs/adr/0013-security-and-gdpr.md`, rozdział „Katalog działań rejestrowanych (minimum)”, i `docs/architecture/identity.md` (`deletion_consumers`) | krok „Kontrakt prywatności” |
| Ustalenie 08 | `docs/architecture/video.md`, `docs/architecture/audio.md`, `docs/architecture/builder.md` | katalog wszystkich działów biblioteki serwera prowadzi Studio (decyzja „Biblioteka zasobów serwera”); `video` i `audio` czytają go trasami `/api/studio/v1/internal/library/search` i `…/items/{item_id}`; Builder korzysta z katalogu przez narzędzie `asset_to_site` (`docs/architecture/builder.md`) | przyjęte | krok „Biblioteka” |
| Ustalenie 09 | `docs/architecture/ai.md`, `docs/architecture/memory.md` | wycinanie obiektu wskazanego kliknięciem (`sam3`) zostaje w `ai` | przyjęte (`docs/architecture/ai.md`, decyzja „Wycinanie zostaje w ai”) | — |
| Ustalenie 10 | `docs/architecture/workspace.md` | trasa `…/resources/{project\|asset}/{id}/access` i zdarzenia `studio.project.deleted`, `studio.asset.deleted` z `workspace_id` | przyjęte (`docs/architecture/workspace.md`, rozdział „Trasa sprawdzenia dostępu do zasobu”) | krok „Dostęp do zasobów dla Nexus Workspace” |
| Ustalenie 11 | `docs/architecture/agent-nexus.md`, `docs/adr/0013-security-and-gdpr.md` | jeden rejestr licencji wag `nexus-agent/modele.yaml` z kontrolą `sprawdz-licencje-modeli.py`; Studio dostarcza przegląd licencji swoich wag jako PR do `nexus-agent` | przyjęte (`docs/architecture/agent-nexus.md`, rozdział „`JobRequest` i `JobSpec` (wiele kroków programów)”; krok „Rejestr narzędzi z pakietów składników”) | kroki „JobSpec i wykonawca renderów na kind=program”, „Generowanie obrazu”, „Edycja opisem image_edit_prompt na Qwen-Image-Edit 2511” |

## 12. Bezpieczeństwo i dane osobowe — wymagania `docs/adr/0013-security-and-gdpr.md` dla składnika

Wymagania z opracowania r13 (`docs/adr/0013-security-and-gdpr.md`), odfiltrowane do wierszy dotyczących składnika. Zasady wspólne dla wszystkich usług (izolacja kont, `audit_log`, retencja, procedura usunięcia konta i eksportu) — `docs/architecture/overview.md`, załącznik „Kontrakty wspólne — treść pełna”, i `docs/adr/0013-security-and-gdpr.md`.

### 12.1 Granice zaufania ekosystemu (`docs/adr/0013-security-and-gdpr.md`, rozdział „Granice zaufania”)

| Nr | Granica | Strona mniej zaufana — bardziej zaufana | Kanał |
|---|---|---|---|
| Granica 16 | materiał osoby trzeciej — usługi twórcze | próbka głosu i oświadczenie użytkownika o zgodzie osoby nagranej (pole wyboru), zdjęcia twarzy — `audio`, `studio`, `video` | `POST /api/audio/v1/voices/clones`, renderowanie w kolejce `nexus-agent` (`docs/architecture/audio.md`, decyzja „Klony głosu tylko z rekordem zgody `media.voice_consents`”) |

### 12.2 Model zagrożeń STRIDE (`docs/adr/0013-security-and-gdpr.md`, rozdział „Model zagrożeń STRIDE”)

| Nr | Granica | S/T/R/I/D/E | Zagrożenie | Przeciwdziałanie | Składnik odpowiedzialny | Sprawdzenie | Audyt |
|---|---|---|---|---|---|---|---|
| 59 | wagi modeli i zasoby z licencjami — wynik klienta | T | użycie w płatnej usłudze wag o licencji niekomercyjnej (FLUX.1 Kontext [dev], `bria-rmbg` w `rembg`, `lektor-omnivoice`) albo programu wymagającego licencji (Remotion) | rejestr `modele.yaml` w `nexus-agent` (plik wag, licencja, `commercial_ok`, źródło karty); kontrola rejestru szablonów odrzuca szablon usługi Premium odwołujący się do pliku wag lub programu bez `commercial_ok=true`; przegląd licencji przy każdym nowym pliku wag | `agent-nexus` (rejestr), `studio`, `video`, `audio` | `sprawdz-licencje-modeli.py` w kontroli jakości `nexus-agent`: szablon z `flux-kontext` — kod ≠ 0; wszystkie szablony `studio.*`, `video.*`, `audio.*` — wagi z `commercial_ok=true` | — (`docs/architecture/studio.md` ryzyka, `docs/architecture/video.md`, decyzja „`remotion` poza usługą do decyzji właściciela”) |
| 60 | wagi modeli i zasoby z licencjami — wynik klienta | R | treść wygenerowana przez AI bez oznaczenia (AI Act art. 50 ust. 2, stosowany od 2.08.2026) i deepfake bez ujawnienia (art. 50 ust. 4) | każdy wynik kroku generatywnego oznaczany w kolejce `nexus-agent` (`pochodzenie.oznacz`): IPTC `DigitalSourceType=trainedAlgorithmicMedia` (obraz, wideo), znacznik w metadanych audio; etap 2 — manifest C2PA (decyzja 20, certyfikat); render wyłącznie z materiałów użytkownika bez oznaczenia; regulamin nakłada na użytkownika obowiązek ujawnienia deepfake | `agent-nexus`, `studio`, `video`, `audio` | test na każdym szablonie generatywnym: `exiftool -XMP-iptcExt:DigitalSourceType` = `…/trainedAlgorithmicMedia`; dla audio `ffprobe -show_format` zawiera znacznik pochodzenia | — (`docs/architecture/studio.md` fakty wyjściowe, `docs/architecture/video.md`, fakt „`run_program`: limit czasu 10–3600 s”) |
| 61 | wagi modeli i zasoby z licencjami — wynik klienta | I | zasoby z licencją wymagającą podpisu autora lub niekomercyjne trafiają do materiału klienta bez informacji | filtr `license=commercial` domyślnie, pole `license` w `studio.assets`, plik `.licencja.txt` przy imporcie, `outputs[].attribution` dla muzyki CC BY | `studio`, `audio`, `video` | test: wynik z utworem `incompetech-kevin-macleod` ma `attribution_required=true` i komunikat w interfejsie | — |

### 12.3 Katalog działań rejestrowanych (minimum) (`docs/adr/0013-security-and-gdpr.md`, rozdział „Katalog działań rejestrowanych (minimum)”)

| Składnik | `action` |
|---|---|
| `studio`, `video`, `ai` | `asset.deleted_permanently`, `project.deleted` |

### 12.4 Retencja danych na składnik (`docs/adr/0013-security-and-gdpr.md`, rozdział „Retencja danych”)

| Składnik | Dane | Okres | Mechanizm / podstawa |
|---|---|---|---|
| `studio`, `video`, `audio` | wyniki (w Cloud `Nexus/<Usługa>/`) | jak pliki Cloud; pliki pośrednie renderów usuwane po zadaniu | — |
| `studio` | zasoby usunięte miękko; `renders` | 30 dni; 13 miesięcy, potem anonimizacja `params` | `docs/architecture/studio.md`, rozdział „Bezpieczeństwo i limity” |

### 12.5 Utrata Premium — jedna oś czasu dla wszystkich usług Premium (`docs/adr/0013-security-and-gdpr.md`, rozdział „Utrata Premium — jedna oś czasu”)

| Dzień | Stan | Powiadomienie (`docs/adr/0007-notifications.md`) | Dotyczy |
|---|---|---|---|
| 0 | dane tylko do odczytu, eksport i usuwanie dostępne; przetwarzanie zatrzymane (indeksowanie, automatyzacje `paused`/`plan_inactive`, przebiegi odrzucane 402); publikacje Builder wycofane po karencji z `docs/adr/0014-pricing-and-funnel.md`, instancje `suspended` | e-mail i centrum powiadomień: termin usunięcia, odnośnik do eksportu | `memory`, `agents`, `agent-nexus`, `builder`, `workspace`, `studio`, `video`, `audio`, `ai` |

### 12.6 Kontrakt prywatności — trasy i zdarzenia na składnik (`docs/adr/0013-security-and-gdpr.md`, rozdział „Co usuwa każdy odbiorca”)

| Składnik | Odbiorca usunięcia | `purge` usuwa | `stop` | Część eksportu (zawartość, formaty) | Trasa użytkownika w opracowaniu (zostaje) | Potwierdzenie informacyjne |
|---|---|---|---|---|---|---|
| `studio` | faza 1 | schemat `studio` (projekty, metadane `assets`, `renders`); pliki `Nexus/Studio/` znikają z kontem Cloud | — | metadane projektów i zasobów z licencją i pochodzeniem (JSON) | `POST /api/studio/v1/projects/{project_id}/export` (rozdział „Trasy REST `/api/studio/v1`”) | — |

### 12.7 Obowiązek informacyjny o dostawcy modelu w Premium (`docs/adr/0013-security-and-gdpr.md`, rozdział „Obowiązek informacyjny o dostawcy modelu (Premium)”)

| Nr | Wymaganie | Miejsce | Składnik |
|---|---|---|---|
| 10 | Wyniki generowane przez AI (obraz, wideo, lektor, muzyka): oznaczenie w interfejsie przy pobraniu i informacja o znaczniku w metadanych (AI Act art. 50 ust. 2); dla klonu głosu i wideo z wizerunkiem — przypomnienie o obowiązku ujawnienia deepfake (art. 50 ust. 4) | widoki wyników `studio`, `video`, `audio` | `studio`, `video`, `audio` |

### 12.8 Rejestr czynności — nowy układ (`docs/adr/0013-security-and-gdpr.md`, rozdział „Rejestr czynności”)

| Czynność (dziś) | Nowa czynność | Składnik | Zmiana |
|---|---|---|---|
| wizerunek | Przetwarzanie wizerunku w usługach twórczych | `studio`, `video` (+ `photos` przy grupowaniu twarzy, wyłączonym do decyzji „wizerunek, modele twarzy”) | decyzja „wizerunek, modele twarzy” nadal otwarta; głos przeniesiony do osobnej czynności „Klony głosu” (inna kategoria danych, inna podstawa i inne zabezpieczenia) |
| — | **nowe CZ-20**: Generowanie treści AI z oznaczeniem pochodzenia | `studio`, `video`, `audio`, `agent-nexus` | dane wejściowe użytkownika (opisy, materiały), metadane pochodzenia w wynikach; bez danych osobowych w metadanych (`--disable-image-metadata`, usuwanie EXIF/GPS przy eksporcie) |

### 12.9 Naprawy z audytu 06 przypisane do składników (`docs/adr/0013-security-and-gdpr.md`, rozdział „Naprawy z audytu 06”)

| Audyt | Błąd (skrót) | Waga po weryf. | Składnik docelowy | Kryterium ukończenia w składniku (maszynowe) |
|---|---|---|---|---|
| `06/§4.17` | limit zadań twórczych blokuje wszystkich | NISKI | `agent-nexus`, `studio`, `video`, `audio` | brak limitu „zadań naraz” (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”); test: 50 równoczesnych zadań konta A i nowe zadanie konta B — wszystkie startują ≤ 1 s |
| `06/§5.1` | moduły twórcze bez kredytów i limitu | WYSOKI | `agent-nexus`, `platnosci`, `studio` | test: brak salda — 402; 3. równoległe zadanie — 429; zadania w workerze, nie w puli API |

### 12.10 Licencje modeli generatywnych i oznaczanie treści AI (`agent-nexus`, `studio`, `video`, `audio`) (`docs/adr/0013-security-and-gdpr.md`, rozdział „Licencje modeli i oznaczanie”)

| Nr | Wymaganie | Realizacja | Sprawdzenie |
|---|---|---|---|
| L3 | Modele o nieustalonej licencji (RealVisXL, wagi pomocnicze z `docs/architecture/studio.md`: Real-ESRGAN, LaMa, InSPyReNet, BiRefNet, IS-Net, GFPGAN, Aesthetic Predictor) nie wchodzą do szablonów do czasu przeglądu | `commercial_ok=false` domyślnie dla nowych wpisów; przegląd w kroku „JobSpec i wykonawca renderów na kind=program” (`docs/architecture/studio.md`) | raport `sprawdz-licencje-modeli.py --raport`: lista wpisów bez przeglądu = 0 przed wydaniem `studio` |

## 13. Obserwowalność — standard `docs/adr/0012-observability.md` dla składnika

Wymagania z opracowania r12 (`docs/adr/0012-observability.md`), odfiltrowane do wierszy dotyczących składnika; porty metryk według rozdziału „Porty i procesy składnika”, punkty gotowości `/health/live` i `/health/ready` na porcie HTTP, `/metrics` na porcie wewnętrznym (rozstrzygnięcie wiążące „Kontrola stanu i metryki”).

### 13.1 Rejestr składników, procesów, typów i portów metryk (`docs/adr/0012-observability.md`, rozdział „Rejestr składników, procesów, typów i portów metryk”)

| `n` | Id | Repozytorium | Prefiks metryk | Procesy (jednostka) — typ — port metryk produkcji | Pulpit |
|---|---|---|---|---|---|
| 22 | `studio` | `nexus-studio` | `nexus_studio_` | `danaco-nexus-studio` — API — 9421; rendery jako zadania `nexus-agent` (`kind=program`, `job_type=studio.<operacja>`) | Studio |

### 13.2 Metryki procesów usług Premium (zgodność z opracowaniami `docs/architecture/ai.md`–`docs/architecture/video.md`) (`docs/adr/0012-observability.md`, rozdział „Metryki procesów usług Premium (zgodność z architekturami usług Premium)”)

| Składnik | Proces — port | Metryki własne z opracowania (zachowane) | Dopisane przez standard r12 | Zmiana w opracowaniu |
|---|---|---|---|---|
| `studio` | API — 9421 | `renders_total{operation,status,source_service}`, `render_duration_seconds{operation}`, `render_start_seconds{operation}`, `credits_charged_total{operation}`, `assets_bytes`, `upload_rejected_total{reason}` | zestaw API | `docs/architecture/studio.md`, rozdział „Obserwowalność”: `status` — `status_class` w metrykach HTTP |

### 13.3 SLO (`docs/adr/0012-observability.md`, rozdział „SLO”)

| Usługa | Wskaźnik (SLI) | Cel | Budżet błędów (30 dni) | Źródło metryki |
|---|---|---|---|---|
| API usług Premium (`ai`, `memory`, `workspace`, `builder`, `studio`, `video`, `audio`, `agents`, API `nexus-agent`) | odsetek odpowiedzi nie-5xx | 99,5% | 3 h 36 min | `nexus_<x>_http_requests_total` |

## 14. Rejestr decyzji

| Nr | Decyzja | Uzasadnienie | Odwracalna |
|---|---|---|---|
| D-01 | Granica Free/Premium dla obrazów: deterministyczne (bez wag modelu) dozwolone w Photos Free; wszystko z wagami modelu tylko Premium przez Studio | zasada „Free bez AI” ze zlecenia; kryterium sprawdzalne testem importów | tak |
| D-02 | Gumka prosta (`cv2.inpaint`) i wygładzanie skóry (`smooth_skin`) są deterministyczne i trafiają do Photos Free; gumka LaMa i naprawa twarzy GFPGAN — Premium | odczyt `tworczy/obrazy.py` i `imaging.py`: brak modeli | tak |
| D-03 | Kod deterministyczny wydzielony do pakietu `nexus-imaging` w repozytorium `nexus-studio`, używanego w procesie przez Studio i Nexus AI zamiast wywołań sieciowych; Nexus Photos (Free) w wersji 1 go nie używa (zgodnie z `docs/architecture/cloud.md`) | jedna implementacja zamiast trzech (`imaging.py` dziś też w `files.py`); brak zależności aplikacji Free od repozytorium Premium | tak |
| D-04 | (zmienione 2026-10-04 według rozstrzygnięcia wiążącego „Tokeny”) Jeden zakres usługowy `nexus.studio.internal` obok `nexus.studio.read/write`; wywołujących rozróżnia lista klientów `x-nexus-clients` trasy: `nexus-ai-service` dla `/ops`, `nexus-video-service` i `nexus-audio-service` dla `/api/studio/v1/internal/library/*`, `nexus-workspace-service` dla `/api/studio/v1/internal/resources/…/access` | API operacji i trasy wewnętrzne wywołują usługi, nie agent ani klient; kontrola wywołującego bez mnożenia zakresów | tak |
| D-05 | Biblioteka zasobów serwera: Studio prowadzi jeden katalog wszystkich działów (`grafika`, `media`, `ruch`) z licencjami i podpisem autora; `video` i `audio` czytają go trasami wewnętrznymi `/api/studio/v1/internal/library/*` i nie mają własnego kodu katalogu (`docs/architecture/video.md`, decyzja „Katalog biblioteki serwera (działy `media`, `ruch`) prowadzi `nexus-studio`”); wstawianie materiału do stron należy do Builder (decyzja „asset_to_site wygaszone, wstawianie do stron w Builder”). | jedna implementacja przeszukiwania i kontroli licencji dla wszystkich usług twórczych | nie |
| D-06 | `asset_to_site` i zapis `do_strony` w `icon_find` wygaszone w Studio; wstawianie do stron należy do Builder (`docs/architecture/builder.md`) przez API Studio | rozdział odpowiedzialności: Studio nie zna szkiców stron | tak |
| D-07 | Wynik operacji zleconej z czatu Nexus AI zapisuje się w `Nexus/Studio/` i jest podpinany do rozmowy odnośnikiem (`renders.run_id`); `target=caller` (wynik w folderze pliku źródłowego) używa przebieg Agenta z punktu `photos.photo.actions` (wynik obok oryginału w `/Zdjęcia`) | jedna biblioteka zasobów użytkownika, brak kopii w dwóch magazynach; Photos bez kodu wołającego Studio | tak |
| D-08 | `flux-kontext` wyłączony z produkcji Studio; edycja opisem na Qwen-Image-Edit 2511 (Apache-2.0) | FLUX.1 [dev] Non-Commercial; dopuszczenie właściciela z 02.10.2026 dotyczy okresu przed wydaniem aplikacji | tak, decyzją właściciela |
| D-09 | Programy z zewnętrznym API (`colormind`, `vectorizer-ai`, `pixabay`, `logo-marki --online`, Pexels/Unsplash z kluczem) wyłączone | dane użytkownika nie wychodzą poza serwer (`agent/prompt.py` w. 149–152); koszty zewnętrzne | tak |
| D-10 | Stan zadań obrazów trwały w `studio.renders` zamiast `JobRegistry` w pamięci | odczyt `tworczy/zadania.py`: restart gubi zadania; wymóg trwałości stanu zadań z kontraktu | nie dotyczy danych (zmiana architektury) |
| D-11 | `pochodzenie.py` pozostaje w `nexus-agent` (krok wyjścia piaskownicy); Studio przechowuje i pokazuje stan pochodzenia | znakowanie musi działać dla każdego wyniku programu generatywnego, także poza Studio | tak |
| D-12 | `enhance_document_scan` należy do Nexus AI (OCR), nie do Studio | operacja służy rozpoznaniu tekstu, nie grafice | tak |
| D-13 | Moduł frontu `studio` w całości przechodzi do `docs/architecture/video.md`; ze Studio graficznego zostają tylko presety kadrów jako presety eksportu `social` | odczyt `studio/index.tsx` i `Montaz.tsx`: brak części graficznej | tak |
| D-14 | Koszty kredytowe operacji deterministycznych w Studio obniżone (`retouch_portrait` 8 — 2, `erase_simple` 10 — 2) i 0 w Photos | koszt maszyny tych operacji to sekundy; spójność z Free (te same operacje bez opłat) — propozycja do cennika `docs/architecture/billing.md` | tak |
| D-15 | Generowanie: podgląd 512 px domyślnie, 1024 px po wyborze wariantu; domyślny model Z-Image-Turbo | skill `sd-cpp`: minuty na CPU dla 1024 px; Z-Image-Turbo sprawdzony i najszybszy | tak |
| D-16 | Studio nie wystawia `/analysis` ani `/thumbnails`; miniatura i analiza deterministyczna załączników w procesie `nexus-ai` przez `nexus-imaging`, opis słowny przez przebieg Agenta (ustalenie „Brak tras /analysis i /thumbnails”) | brak sieciowej zależności czatu od Studio przy każdym załączniku; Studio nie ma modelu językowego (`docs/architecture/overview.md`, rozdział „Warstwa Premium z Agentem Nexus”) i nie powinno pośredniczyć w opisie | tak |
| D-17 | Gdyby Nexus Photos (Free) dostał edycję deterministyczną, pakiet `nexus-imaging` przechodzi do `nexus-platform` przed pierwszym użyciem przez Photos; do tego czasu pakiet zostaje w `nexus-studio`, a manifest `nexus-home` zabrania aplikacjom Free jego deklarowania (ustalenie „Photos w wersji 1 bez zależności od artefaktu Premium”) | aplikacja Free nie może zależeć od wydania repozytorium Premium; przeniesienie przygotowane testem niezależności pakietu | tak |
| D-18 | 8 narzędzi ukrytych przypisanych w `docs/architecture/agent-nexus.md` do `studio` (`enhance_photo`, `retouch_portrait`, `upscale_image`, `imagemagick`, `convert_images`, `remove_background`, `change_background`, `erase_objects`) nie przechodzi na `kind=tool`; interfejs woła `POST /renders`, agent `studio_render` (ustalenie „Pakiet nexus_studio_agent_tools i wygaszenie 8 dawnych narzędzi”) | jedna droga wykonania (w procesie albo `JobSpec`), trwały stan renderu w `studio.renders` zamiast stanu zadania narzędzia; mniej narzędzi w rejestrze agenta | tak; odstępstwo od `docs/architecture/agent-nexus.md`, decyzja „Narzędzia ukryte (moduły okna) wołane wyłącznie przez zadania `kind=tool`”, dla składnika `studio` |
| D-19 | Rozliczenie renderu: zadania `kind=program` rozlicza `nexus-agent` z polem `billing` (`service=studio`, `units`: `operation`, `render_id`, `step_index`), cena operacji z cennika `studio` naliczana raz na render; Studio raportuje wyłącznie operacje w procesie (ustalenie „Cennik usługi studio po billing.units.operation”) | uniknięcie podwójnego naliczenia (`docs/architecture/agent-nexus.md` rezerwuje przy każdym `POST /tasks`); cena dla klienta zależy od operacji, nie od liczby kroków | tak, do uzgodnienia z `docs/architecture/agent-nexus.md` i `docs/adr/0003-billing-and-payments.md` |
| D-20 | Wieloetapowość operacji w Studio (`JobSpec` w repozytorium Studio, zrzut specyfikacji w `renders.job_spec`) zamiast szablonów `studio.<szablon>` rejestrowanych w `nexus-agent` (ustalenie „Wieloetapowy JobSpec po stronie Studio i lista dozwolona service=studio”) | `docs/architecture/agent-nexus.md` nie przewiduje rejestru szablonów (rozdział „Rodzaje zadań — zamknięta lista `kind` (rozstrzygnięcie dla wszystkich usług)”); ten sam wzorzec ma `docs/architecture/video.md` (`nexus_media.jobs.JobSpec`); wersjonowanie i cofnięcie w jednym repozytorium | tak |
| D-21 | Koperta zdarzeń według `docs/architecture/overview.md`, rozdział „Zdarzenia”; pola `data` niezależne od kształtu koperty | jedna koperta dla 26 składników (rozstrzygnięcie wiążące „Koperta zdarzeń”) | tak |
| D-22 | Projekty z `workspace_id` dostępne dla członków przestrzeni według roli z `nexus-workspace` (viewer — odczyt, editor/admin — zapis i rendery), rozliczenie na koncie członka zlecającego render | kontrakt `docs/architecture/workspace.md`: dostęp z członkostwa, bez kopiowania zasobów | tak |
| D-23 | Wycinanie obiektu wskazanego kliknięciem (`sam3`) zostaje w Nexus AI (`docs/architecture/ai.md`), wbrew zapisowi `docs/architecture/memory.md` D-10 (ustalenie „Wycinanie obiektu zostaje w ai”) | `docs/architecture/ai.md` przejmuje `api/modules/wycinanie.py` i `zaznaczenia.py` (krok „Wycinanie”; `docs/architecture/ai.md`, decyzja „`zaznaczenia.py` i `tools/zaznaczanie.py` przechodzą do `nexus-agent`”); wycinanie działa w trwającym przebiegu czatu | tak |
| D-24 | Licencje wag modeli używanych przez Studio prowadzi jeden rejestr `nexus-agent/modele.yaml` (`docs/adr/0013-security-and-gdpr.md`, rozdział „Licencje modeli i oznaczanie”, wymaganie „jeden rejestr `nexus-agent/modele.yaml`”); plik `nexus-studio/operations/specs/modele.yaml` nie powstaje; Studio dostarcza przegląd licencji PR-em do `nexus-agent` i sprawdza specyfikacje testem `test_modele_z_rejestru` (ustalenie „Jeden rejestr licencji wag modeli”) | dwa rejestry rozjechałyby się (`docs/architecture/studio.md` i `docs/architecture/video.md` używają tych samych wag); wykonanie programów i znakowanie pochodzenia są w `nexus-agent`; publiczny wykaz licencji (`docs/adr/0013-security-and-gdpr.md`, wymaganie „publiczny wykaz modeli z `modele.yaml`”) generowany z jednego pliku | tak |
| D-25 | (zmienione 2026-10-04 według rozstrzygnięcia wiążącego „Usunięcie konta”) Jedynym wyzwalaczem usunięcia danych konta w Studio jest zdarzenie `identity.account.deleted` (konsument w grupie `studio.events`) z potwierdzeniem `POST /api/identity/v1/internal/deletions/{sub}/receipts/studio`; rejestracja odbiorcy w `deletion_consumers` `nexus-identity` | koordynator procedury jest jeden (`nexus-identity`); usunięcie przed zatrzymaniem przebiegów i transakcją tożsamości (krok 2) otwierałoby okno niespójności | nie — po wdrożeniu usunięte dane nie wracają; sama zmiana projektu odwracalna |
| D-26 | Punkty zdrowia Studio: `/health/live` i `/health/ready` na porcie HTTP, `/metrics` na porcie wewnętrznym (`docs/adr/0012-observability.md`, decyzja „Punkty zdrowia `/health/live` i `/health/ready` w każdym procesie z portem”; rozstrzygnięcie wiążące „Kontrola stanu i metryki”) | jedna sonda blackbox i jedno `doctor --ekosystem` dla wszystkich procesów ekosystemu | tak |
| D-27 | Pakiet narzędzi agenta rejestrowany punktem wejścia `nexus_agent.tools`, tryby `studio_logo`, `studio_image` przez `nexus_agent.modes` (`docs/architecture/agent-nexus.md`, decyzja „Punkty wejścia pakietów: `nexus_agent.tools`, `nexus_agent.modes`, `nexus_agent.routers`”) | jedna konwencja nazw grup punktów wejścia w ekosystemie | tak |
| D-28 | Wydanie Studio kończy się przypięciem wpisu `components.studio` w `components.lock.json` (zamek ekosystemu w `materialy/potok/wydania/ecosystem/`) przez potok (`docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”, rozdziały „`components.lock.json`” i „Aktualizacja zamka”); ten wpis jest jedynym źródłem wersji pakietu narzędzi agenta, listy dozwolonej i `nexus-imaging` dla innych składników | budowa główna składa ekosystem wyłącznie z zamka; cofnięcie przez poprzedni wpis zamka | tak |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
