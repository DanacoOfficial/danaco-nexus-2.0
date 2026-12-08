<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/photos.md -->
<!-- Responsibility:   Documents photos.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Architektura — Nexus Photos (`photos`)

| Pole | Wartość |
|---|---|
| Dokument | `docs/architecture/photos.md` (para: plan wykonawczy `photos` (poza repozytorium)) |
| Składnik | `photos` — Nexus Photos, aplikacja usługowa Free (bez AI) |
| Repozytorium | `nexus-photos/kod` (repozytorium wewnętrzne aplikacji `nexus-photos`; w `repozytorium danaco-nexus-2.0` jako `nexus-photos/` przez git subtree) |
| Pozycja w tabeli składników | `n = 10` (rozdział „Identyfikatory składników” w `docs/architecture/overview.md`); wartości — rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” |
| Warstwa | aplikacje Free (warstwa 2): Mail, One, Cloud, Photos, Calendar, Contacts, Password, Wallet, Chat, Search |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, protokół usunięcia konta i eksportu, prefiksy tras, katalog błędów RFC 9457, odbiorców i zakresy tokenów, kontrolę stanu i metryki, konwencję środowisk, wersje narzędzi (Python 3.12), punkty rozszerzeń Premium (załącznik „Punkty rozszerzeń Premium”) i regułę „Free bez AI” (łączniki narzędzi agenta `photos_*` są w `nexus-agent`). Transport zdarzeń, licznik przestrzeni i kontrakt aplikacji Free opisuje `docs/adr/0004-shared-data-and-sync.md`. Kontraktów nie powtarza się tutaj; tabela podaje wartości tego składnika.

| Element | Wartość dla `photos` |
|---|---|
| Identyfikator kodu, pozycja `n` | `photos`, 10 |
| Repozytorium | `nexus-photos/kod` |
| Porty | produkcja 9300 (HTTP) / 9301 (wewnętrzny); przedsionek składnika 9305 / 9306; przedsionek ekosystemu 9307 / 9308; procesy dodatkowe — rozdział „Porty składnika” |
| Konta, bazy, Valkey | `nexus-photos`, `nexus-photos-test`, `nexus-photos-przedsionek`; bazy `nexus_photos`, `nexus_photos_test`, `nexus_photos_przedsionek`; role `nexus_photos_app`, `nexus_photos_migrator`; klucze Valkey `photos:*` |
| Hosty (wariant poddomen) | `photos.danaco-nexus.pl`, `photos.test.danaco-nexus.pl`, `photos.przedsionek.danaco-nexus.pl` |
| Tokeny | `aud` = `nexus-photos`; zakres aplikacji `nexus.photos` (= `nexus.photos.read` + `nexus.photos.write`, załącznik „Tokeny użytkownika i oświadczenia planu”); zakres wewnętrzny `nexus.photos.internal` z listą `x-nexus-clients`; klienci `nexus-photos-web` (BFF), `nexus-photos-service` |
| Zdarzenia | wydawca `photos.*` (strumień `nexus:events:photos`); grupa odbiorcza `photos.events`; lejek `photos.premium_extension.viewed` / `.activated` (`POST /api/photos/v1/premium-extension-events`) |

Architektura i plan są parą (plan wykonawczy `photos` (poza repozytorium)); numeracja rozdziałów pochodzi z opracowania źródłowego. Kroki planu mają w planie identyfikatory w postaci `<składnik>.<numer>`, zachowane jako klucze; w tym pliku kroki własne i kroki innych planów podaje się tytułem z tabeli kroków właściwego planu, a kroki rozwiązań przekrojowych — od kroku „Schematy” i kroku „Schemat deklaracji premium-extensions.schema.json” do kroku „Schemat notifications” (rozdział „Oznaczenia kroków planów” w `docs/architecture/overview.md`).

### 0.1 Porty składnika

| Przesunięcie | Produkcja | Przedsionek składnika (`-przedsionek`) | Przedsionek ekosystemu (`-test`) | Proces i rola |
|---|---|---|---|---|
| `+0` | 9300 | 9305 | 9307 | API `/api/photos/v1/*`, `/health/*` |
| `+1` | 9301 | 9306 | 9308 | port wewnętrzny: `/api/photos/v1/internal/*`, `/metrics` |

Przesunięcia `+0` i `+1` mają w przedsionkach stałe porty `+5`/`+6` (składnik) i `+7`/`+8` (ekosystem); procesy dodatkowe przedsionków dostają porty z puli 9460–9499 przydzielane w rejestrze składników `nexus-platform/uslugi/skladniki.json` (rozstrzygnięcie „Porty”).

## 1. Cel i miejsce w ekosystemie

Nexus Photos to galeria zdjęć i filmów użytkownika. Free dostaje:

| Funkcja | Zakres Free |
|---|---|
| Oś czasu | wszystkie zdjęcia i filmy według daty wykonania (EXIF), grupowanie dzień/miesiąc/rok |
| Albumy | tworzenie, zmiana nazwy, okładka, dodawanie/usuwanie zdjęć, kolejność |
| Ulubione, ukryte | oznaczenia w indeksie |
| Podgląd | miniatury i podglądy (także HEIC), odtwarzanie filmów z telefonu, metadane (aparat, data, wymiary), nazwa miejsca (miasto, kraj) widoczna wyłącznie dla właściciela |
| Udostępnianie | link do albumu lub zdjęcia, hasło i wygaśnięcie; **dane lokalizacji usuwane zawsze** (także nazwa miejsca) |
| Przesyłanie z telefonu | przez przeglądarkę (PWA) i powłokę natywną Nexus Home (`r09.02`, `r09.03`) do folderu zdjęć |
| Przestrzeń | Free — brak miejsca: wejście do Photos pokazuje baner z propozycją planu Personal Standard (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”); w planach płatnych oryginały w Nexus Cloud — ten sam limit `storage.bytes` i **ten sam licznik**: metryka `storage.bytes` w `nexus-billing`, składowa `cloud` mierzona przez `nexus-cloud` (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Model”, decyzja 6); Photos nie raportuje zużycia — rozbicie „Zdjęcia” liczy Cloud z rozmiaru folderu `/Zdjęcia` (`GET /api/cloud/v1/quota`, `used_by_source.photos`) |

**Free nie ma rozpoznawania treści**: brak rozpoznawania twarzy, obiektów, scen, tekstu na zdjęciach i automatycznych albumów (uprawnienie `photos.face_grouping` = nie w `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”; grupowanie twarzy dodatkowo blokuje decyzja „wizerunek, modele twarzy” w `docs/adr/0013-security-and-gdpr.md`). Odpowiednie funkcje są punktami rozszerzeń Premium (rozdział „Punkty rozszerzeń Premium”). Indeks zawiera wyłącznie dane z pliku (EXIF, wymiary, czas, typ), nazwę miejsca wyliczoną deterministycznie ze współrzędnych (rozdział „Moduły”) i działania użytkownika.

## 2. Magazyn zdjęć w Nexus Cloud

| Zasada | Rozwiązanie |
|---|---|
| Miejsce oryginałów | folder `/Zdjęcia` w koncie Cloud użytkownika (zakładany przez `nexus-photos` po `cloud.account.provisioned` trasą `POST /api/cloud/v1/internal/users/{sub}/folders`); przesłane z telefonu: `/Zdjęcia/Telefon/<RRRR>/<MM>` |
| Dodatkowe źródła | użytkownik może wskazać inne foldery Cloud jako źródła zdjęć (tabela `photo_sources`, po identyfikatorze folderu); domyślnie tylko `/Zdjęcia` |
| Limit | oryginały liczą się do `quota-used-bytes` konta Nextcloud — składowa `cloud` jednego licznika (`docs/architecture/cloud.md`, rozdział „Jeden licznik przestrzeni — składowa `cloud`”); przed przesłaniem klient czyta `GET /api/cloud/v1/quota` (`available_bytes`, `state`); limit egzekwuje kwota Nextclouda (429 `limit-planu`) |
| Rozbicie | `used_by_source.photos` liczy `nexus-cloud` z `oc:size` folderu `/Zdjęcia` (`docs/architecture/cloud.md`, rozdział „Pomiar i raport składowej `cloud`”); raport `PUT …/breakdown/cloud.photos` z wersji 2 wycofany — Photos nie jest nadawcą danych licznika |
| Usunięcie | usunięcie zdjęcia w Photos = przeniesienie pliku do kosza Cloud (`DELETE /api/cloud/v1/internal/users/{sub}/files/{file_id}?mode=trash`); przywrócenie z kosza Cloud przywraca zdjęcie w indeksie (zdarzenie `cloud.file.restored`) |
| Spójność | Cloud jest magazynem prawdy; indeks Photos odtwarzalny w całości z plików (`POST /reindex`) |

## 3. Decyzja: Nextcloud Photos / Memories czy własny interfejs

| Kryterium | A: Nextcloud Photos (aplikacja `photos`, obecna w instalacji) | B: Memories (aplikacja zewnętrzna Nextcloud) | C: własny interfejs `nexus-photos` nad API Cloud |
|---|---|---|---|
| Interfejs w powłoce Nexus Home i `nexus-design` | nie — interfejs Vue Nextcloud, tylko motyw `theming` | nie — interfejs Vue Nextcloud | tak |
| Brak rozpoznawania treści w Free | tak (bez `recognize`) | wymaga pilnowania, by nie włączyć integracji z `recognize` i rozpoznawania twarzy | tak — z definicji |
| Usuwanie lokalizacji przy udostępnianiu | brak — link publiczny podaje oryginał z EXIF | brak gwarancji dla oryginału w linku | tak — renderowanie bez metadanych i oryginał z wyciętym GPS |
| Przesyłanie z telefonu | przez aplikację Nextcloud (osobna marka) | jak wyżej | przez API Cloud (przesyłanie wznawialne) z PWA i powłoki natywnej (rozstrzygnięcie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”) |
| Zdarzenia `photos.*`, dokumenty Search, punkty Premium | brak | brak | tak |
| Zależności i utrzymanie | w paczce Nextcloud | aplikacja społeczności, `exiftool`, `ffmpeg`, `go-vod` w PHP; aktualizacje zależne od wersji Nextcloud | własny kod; libvips i `ffmpeg` (obecne na serwerze) |
| Albumy | DAV `/remote.php/dav/photos/<uid>/albums` | własne tabele | własne tabele `nexus_photos` |
| Koszt startu | najniższy | niski | wyższy (plan wykonawczy `photos` (poza repozytorium), rozdział „Suma nakładu”: 54,5 osobodni) |

**Decyzja: wariant C — własny interfejs i usługa `nexus-photos` nad API Cloud.** Oryginały zostają w Nextcloud (wspólny magazyn i jeden licznik), a indeks, albumy, miniatury i udostępnianie prowadzi `nexus-photos`.

Uzasadnienie: tylko C spełnia jednocześnie wymagania twarde zlecenia — jeden system projektowy i powłoka (`docs/architecture/design.md`), usuwanie lokalizacji przy udostępnianiu, przesyłanie z telefonu przez stos klientów z rozstrzygnięcia „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”, zdarzenia `docs/adr/0004-shared-data-and-sync.md`, dokumenty dla Search i punkty rozszerzeń Premium, których aplikacja Free nie wywołuje.

Warianty odrzucone:
- **A (Nextcloud Photos)** — odrzucony: linki publiczne podają oryginał z GPS, interfejs spoza `nexus-design`, brak zdarzeń i punktów rozszerzeń. Aplikacja `photos` zostaje **wyłączona** w instancji (`docs/architecture/cloud.md`, rozdział „Moduły”), żeby nie powstały dwa systemy albumów.
- **B (Memories)** — odrzucony: te same braki co A, a dodatkowo zależność od aplikacji społeczności z usługami pomocniczymi w PHP i integracją z rozpoznawaniem twarzy, którą w Free trzeba by stale blokować. Z Memories bierzemy tylko wzorce funkcjonalne: oś czasu grupowana po dniach, przewijanie z wirtualizacją, filmy z ramką podglądu.

## 4. Repozytorium `nexus-photos` i moduły

### 4.1 Drzewo katalogów

```
nexus-photos/
├── README.md
├── extensions/premium.json              # deklaracja punktów rozszerzeń (format docs/architecture/overview.md, załącznik „Punkty rozszerzeń Premium”)
├── apps/api/                           # Python 3.12, FastAPI, szkielet `docs/adr/0004-shared-data-and-sync.md`, rozdział „Wymagania dla usług Premium jako dostawców działań”
│   ├── src/nexus_photos/
│   │   ├── app.py, settings.py, auth.py   # API 9300 (/api/photos/v1/*, /health/*); wewnętrzny 9301 (/api/photos/v1/internal/*, /metrics)
│   │   ├── api/                       # timeline.py, photos.py, albums.py, shares.py, uploads.py,
│   │   │                              # sources.py, search_documents.py, public.py, premium_extension_events.py
│   │   ├── cloud_client.py            # klient tras usługowych /api/cloud/v1/internal/users/* i GET /api/cloud/v1/quota
│   │   ├── indexing/                  # consumer.py (grupa photos.ingest), metadata.py (EXIF), places.py, reindex.py
│   │   ├── renditions/                # thumbnails.py (libvips), video_poster.py (ffmpeg), store.py
│   │   ├── sharing/                   # links.py, location_removal.py
│   │   ├── lifecycle/                 # deletion.py (konsument `identity.account.deleted`, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Usunięcie (rozstrzygnięcie 4)”), export.py (część photos, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Eksport (rozstrzygnięcie 5)”)
│   │   ├── db/                        # models.py, migrations/ (Alembic), geo_places_load.py
│   │   └── worker.py                  # konsument, przekaźnik outboksu, kolejka miniatur
│   └── tests/                         # w tym zestaw plików wzorcowych EXIF (JPEG, HEIC, PNG, MP4, MOV)
├── apps/web/                               # React + Vite, `@nexus/design-react`; oś czasu, albumy, przeglądarka, przesyłanie, strona publiczna
│   └── e2e/
├── packages/photos-api-client/        # @nexus/photos-api-client
└── deploy/systemd/, deploy/caddy/nexus-photos.caddy
```

### 4.2 Technologie

| Warstwa | Technologia | Uzasadnienie |
|---|---|---|
| Usługa | Python 3.12, FastAPI, SQLAlchemy 2, Alembic, `httpx`, `nexus-events`, `nexus-identity-client`, `nexus-app-contract` | ten sam stos co `nexus-cloud` (przeniesiony z Nexus AI); biblioteka uprawnień `nexus-entitlements` (Python, krok „Biblioteka nexus-entitlements (Python 3.12)” w plan wykonawczy `billing` (poza repozytorium)) |
| Miniatury i podglądy | libvips przez `pyvips` (libvips 8.18.0 z libheif na serwerze: `vipsthumbnail --vips-version`, `/usr/lib/x86_64-linux-gnu/libheif.so.1.21.2`) | szybkie skalowanie strumieniowe, HEIC, orientacja EXIF, zapis WebP bez metadanych |
| Metadane EXIF | Pillow + `pillow-heif` (odczyt), `piexif` (bezstratne usunięcie GPS z JPEG) | Pillow jest już zależnością Nexus AI (`backend/.venv/.../PIL`); bez zewnętrznego procesu |
| Nazwa miejsca | tabela `geo_places` z GeoNames `cities1000` (CC BY 4.0), wyszukiwanie najbliższej miejscowości (indeks GiST `cube`/`earthdistance` albo siatka 0,1° w zwykłym B-tree) | deterministyczne, lokalne, bez usług zewnętrznych i bez AI; wymagane przez `docs/architecture/search.md` („nazwa miejsca bez GPS”) |
| Filmy | `ffprobe`/`ffmpeg` (czas, długość, ramka podglądu) | narzędzia obecne na serwerze; brak transkodowania w Free |
| Wzorzec | `backend/nexus/tools/imaging.py` z Nexus AI **tylko jako wzorzec** | plik zawiera korekcję i analizę obrazu na OpenCV (`analyze_image`, `white_balance`, `auto_levels`, `sharpen`, `smooth_skin`…), a nie generowanie miniatur; do `nexus-photos` nie przechodzi żaden kod — przyjmujemy jedynie zasadę funkcji bez efektów ubocznych i skalowania do boku (`ANALYSIS_SIDE`). Funkcje korekcji to materiał dla Nexus Studio (Premium) |
| Interfejs | React + Vite, `@nexus/design-react`, `@nexus/design-shell`, wirtualizowana siatka | spójność z powłoką |

### 4.3 Moduły

| Moduł | Odpowiedzialność |
|---|---|
| Indeksowanie (`indexing/`) | grupa `photos.ingest` konsumuje `cloud.file.created/updated/moved/deleted/restored/purged` i `cloud.account.provisioned`; filtr: `node_type = file` i `mime` `image/*`/`video/*`, potem dopasowanie `path` do folderów źródłowych (pole `path` w `data`, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”) i potwierdzenie `GET /api/cloud/v1/internal/users/{sub}/files/{file_id}` (`ancestor_ids`) — plik w folderze źródłowym — odczyt oryginału, zapis wiersza `photos`; `node_type = folder` przy `moved`/`deleted`/`restored` — przeliczenie zdjęć z prefiksem ścieżki; pełna reindeksacja z listowania źródeł |
| Metadane EXIF (`indexing/metadata.py`) | data wykonania (`DateTimeOriginal` + `OffsetTimeOriginal`; zapasowo czas pliku), aparat, obiektyw, wymiary, orientacja, GPS (do wyświetlenia właścicielowi, nazwy miejsca i usuwania przy udostępnianiu), długość filmu |
| Nazwa miejsca (`indexing/places.py`) | najbliższa miejscowość ≥ 1000 mieszkańców w promieniu 50 km — `place_name` (na przykład „Kraków, Polska”); poza zasięgiem — tylko kraj albo brak |
| Oś czasu (`api/timeline.py`) | grupowanie po dniu/miesiącu w strefie czasowej użytkownika (preferencje Nexus Home, krok „Profil” w plan wykonawczy `home` (poza repozytorium)), kursor po (`taken_at`, `id`) |
| Albumy (`api/albums.py`) | CRUD albumów i pozycji, okładka |
| Miniatury i podglądy (`renditions/`) | `thumb` 256 px (kwadrat), `preview` 1600 px (dłuższy bok), WebP bez metadanych; ramka podglądu filmu; generowanie przy indeksowaniu i leniwie przy braku |
| Udostępnianie (`sharing/`) | linki do albumu lub zdjęcia; strona publiczna serwowana przez `nexus-photos`; **usuwanie lokalizacji** zawsze |
| Przesyłanie z telefonu (`api/uploads.py`) | sprawdzenie duplikatów po SHA-256, wskazanie folderu docelowego, przesyłanie przez API Cloud (przesyłanie wznawialne), potwierdzenie i indeksowanie |
| Zdarzenia `photos.*` | `event_outbox` (DDL `docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja”), przekaźnik do `nexus:events:photos`; konsument grupy `photos.events` (`identity.*`, `identity.account.export_requested`) |
| Dokumenty dla Search (`api/search_documents.py`) | kontrakt `docs/architecture/search.md`, rozdział „Kontrakt aplikacji źródłowej (implementuje każda aplikacja z tabeli 10.4)” (rozdział „Dokumenty dla indeksu Search” w tym pliku) |
| Cykl życia konta (`lifecycle/`) | konsument `identity.account.deleted` (grupa `photos.events`) i część eksportu po `identity.account.export_requested` (rozstrzygnięcia „Usunięcie konta” i „Eksport danych”; rozdział „Usuwanie konta i eksport (rozstrzygnięcia 4 i 5)”) |

## 5. Interfejsy

### 5.1 API REST `/api/photos/v1/`

Trasy powłoki w BFF (załącznik „Rejestr aplikacji” w `docs/architecture/overview.md`, `docs/adr/0008-design-system-and-navigation.md`, rozdział „Powłoka Nexus Home — kontrakt”): `GET /api/photos/v1/shell/context`, `PATCH /api/photos/v1/shell/preferences`, `GET /api/photos/v1/shell/suggest` (podpowiedzi Nexus Search przez `GET /api/search/v1/internal/accounts/{sub}/suggest`), `GET /api/photos/v1/shell/avatar`, `POST /api/photos/v1/auth/logout`; pomocniki `nexus-api-contracts` / `@nexus/api-contracts`; klient `nexus-photos-service` z zakresami `nexus.home.internal` i `nexus.search.internal`; zależność od kroków „Kontekst powłoki i API wewnętrzne powłoki” i „@nexus/design-shell”.

| Metoda | Trasa | Opis | Zakres |
|---|---|---|---|
| GET | `/timeline?cursor=&limit=&from=&to=&group=day|month` | oś czasu: grupy z liczbą i stroną zdjęć | `nexus.photos.read` |
| GET | `/photos/{photo_id}` | metadane zdjęcia (bez GPS; pola `has_location`, `place_name`) | `nexus.photos.read` |
| GET | `/photos/{photo_id}/location` | współrzędne GPS zdjęcia własnego (do mapy właściciela) | `nexus.photos.read` |
| GET | `/photos/{photo_id}/thumbnail?size=thumb|preview` | miniatura/podgląd WebP, `ETag`, `Cache-Control: private` | `nexus.photos.read` |
| GET | `/photos/{photo_id}/original` | oryginał (strumień z Cloud, `Range`) | `nexus.photos.read` |
| PATCH | `/photos/{photo_id}` | `{favorite?, hidden?}` | `nexus.photos.write` |
| POST | `/photos/delete` | `{photo_ids[]}` — pliki do kosza Cloud | `nexus.photos.write` |
| GET | `/favorites?cursor=` | ulubione | `nexus.photos.read` |
| GET | `/albums?cursor=` | lista albumów | `nexus.photos.read` |
| POST | `/albums` | `{title}` | `nexus.photos.write` |
| GET | `/albums/{album_id}?cursor=` | album z pozycjami | `nexus.photos.read` |
| PATCH | `/albums/{album_id}` | `{title?, cover_photo_id?}` | `nexus.photos.write` |
| DELETE | `/albums/{album_id}` | usunięcie albumu (zdjęcia zostają) | `nexus.photos.write` |
| POST | `/albums/{album_id}/items` | `{photo_ids[]}` | `nexus.photos.write` |
| DELETE | `/albums/{album_id}/items` | `{photo_ids[]}` | `nexus.photos.write` |
| PUT | `/albums/{album_id}/items/order` | `{photo_ids[]}` w kolejności | `nexus.photos.write` |
| GET | `/shares?target_type=&target_id=` | linki | `nexus.photos.read` |
| POST | `/shares` | `{target_type: album|photo, target_id, password?, expires_on, allow_original_download}` — `{url, share_id}` | `nexus.photos.write` |
| PATCH | `/shares/{share_id}` | hasło, data, pobieranie oryginałów | `nexus.photos.write` |
| DELETE | `/shares/{share_id}` | odwołanie | `nexus.photos.write` |
| GET | `/sources` | foldery źródłowe | `nexus.photos.read` |
| POST / DELETE | `/sources` | dodanie / usunięcie folderu źródłowego `{cloud_folder_id}` | `nexus.photos.write` |
| POST | `/uploads/check` | `{items: [{sha256, size, name, taken_at?}]}` — które już są | `nexus.photos.write` |
| POST | `/uploads` | `{name, size, sha256, taken_at?}` — folder docelowy i `upload_id` przesyłania Cloud (`POST /api/cloud/v1/uploads` tokenem użytkownika) | `nexus.photos.write` (+ `nexus.cloud.write` dla kawałków) |
| POST | `/uploads/{upload_id}/complete` | potwierdzenie (wywołuje `complete` w Cloud, indeksuje natychmiast) | `nexus.photos.write` |
| POST | `/reindex` | ponowne zbudowanie indeksu konta (limit: raz na godzinę) | `nexus.photos.write` |
| POST | `/premium-extension-events` | `{extension_id, kind: viewed|activated, surface, session_id}` — `photos.premium_extension.<kind>` (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”); `extension_id` spoza deklaracji — 422 `walidacja` | `nexus.photos.read` |
| GET | `/internal/search-documents/{photo_id}?user_id=`, `/internal/search-documents?user_id=&cursor=&limit=` | dokumenty indeksu `docs/architecture/search.md` (rozdział „Dokumenty dla indeksu Search” w tym pliku) | token usługi `nexus-search-indexer`, zakres `nexus.photos.internal` |
| GET | `/public/shares/{token}` | publiczny widok albumu/zdjęcia (hasło w nagłówku `X-Share-Password`) | brak (token linku) |
| GET | `/public/shares/{token}/photos/{photo_id}/{rendition}` | `thumb`, `preview` (bez metadanych), `original` (GPS usunięty; tylko gdy `allow_original_download`) | brak (token linku) |
| POST | `/api/photos/v1/internal/renditions/rebuild` | odtworzenie miniatur (operator) | port wewnętrzny 9301, token `nexus-platform-service` (panel operatora) |
| GET | `/health/live`, `/health/ready?rodzaj=lekka|ciezka` | zdrowie i gotowość na porcie usługi 9300, Caddy nie wystawia `/health/*` (rozstrzygnięcie „Kontrola stanu i metryki”; kontrole: baza `nexus_photos`, JWKS, Valkey szyny, `ready?rodzaj=lekka` `nexus-cloud`, katalog miniatur zapisywalny, opóźnienie grup `photos.ingest` i `photos.events`, wiek `event_outbox`) | bez tokenu |

Zakresy OIDC: `nexus.photos.write` (odczyt i zapis), `nexus.photos.read` (odczyt). Klient `nexus-photos-web` (`docs/architecture/identity.md`, rozdział „Interfejsy”: `openid nexus.photos nexus.cloud`) — kawałki przesyłania idą wprost do API Cloud. Klient usługowy `nexus-photos-service` (`nexus.cloud.internal`; Photos nie raportuje do licznika). `nexus.agent` nigdy.

### 5.2 Protokoły standardowe

Brak własnego protokołu plików: oryginały są dostępne przez WebDAV Cloud (folder `/Zdjęcia`). Strona publiczna linku jest HTML/JSON `nexus-photos`.

### 5.3 Zdarzenia (`docs/architecture/overview.md`, załączniki „Koperta zdarzeń i publikacja” i „Katalog zdarzeń fundamentu”; strumień `nexus:events:photos`)

Koperta jak w `docs/architecture/cloud.md`, rozdział „Zdarzenia” z `source` = `nexus-photos/worker`; publikacja przez `event_outbox`. `data` bez współrzędnych, nazw plików, tytułów albumów i nazw miejsc (pola `gps_lat`, `gps_lon`, `title` są na liście `forbidden-fields.json`).

Publikowane (rejestr `docs/adr/0004-shared-data-and-sync.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”):

| Typ | Obiekt (`data.object_id`) | `data` | Konsumenci (grupy) |
|---|---|---|---|
| `photos.photo.created` | `photo_id` (UUIDv7) | `cloud_file_id`, `taken_at`, `media_type`, `size_bytes` | `search.indexer` |
| `photos.photo.updated` | `photo_id` | `changed` (lista: `favorite`, `hidden`, `album_ids`, `file`, `metadata`) | `search.indexer` |
| `photos.photo.deleted` | `photo_id` | — | `search.indexer` |
| `photos.album.created` / `.updated` / `.deleted` | `album_id` | `item_count` dla `created`/`updated` (bez tytułu) | `search.indexer` |
| `photos.share.created` | `share_id` | `target_type`, `target_id`, `expires_on`, `allow_original_download` | `platform.audit`, `home.notifier` |
| `photos.share.deleted` | `share_id` | `reason` (`revoked`, `expired`) | `platform.audit`, `home.notifier` |
| `photos.upload.completed` | — | `count`, `bytes`, `device_id` | `home.notifier` |
| `photos.premium_extension.viewed` / `.activated` | — | `extension_id`, `plan`, `surface`, `session_id`; w `activated` także `target` | `billing.funnel` |

`photos.share.created` i `photos.share.deleted` dotyczą wyłącznie linków; udostępniania albumu innemu kontu w Free nie ma (`docs/architecture/cloud.md`, decyzja „Udostępnianie między kontami Nexus w Cloud”), więc dokumenty Search Photos mają puste `acl`. Odwołanie i wygaśnięcie linku publikuje `photos.share.deleted` z `reason`.

Konsumowane:

| Grupa | Strumień | Typ | Reakcja |
|---|---|---|---|
| `photos.ingest` | `nexus:events:cloud` | `cloud.account.provisioned` | założenie folderu `/Zdjęcia` i wiersza `photo_sources` |
| `photos.ingest` | `nexus:events:cloud` | `cloud.file.created`, `.updated`, `.moved`, `.deleted`, `.restored`, `.purged` (z `node_type`) | indeksowanie, aktualizacja ścieżki, oznaczenie usunięcia, przywrócenie, usunięcie miniatur (rozdział „Moduły”) |
| `photos.events` | `nexus:events:identity` | `identity.account.deleted` | usunięcie danych konta funkcją `delete_user_data` i potwierdzenie `receipts` (rozdział „Usuwanie konta i eksport (rozstrzygnięcia 4 i 5)”) |
| `photos.events` | `nexus:events:identity` | `identity.account.export_requested` | część eksportu `photos` (rozdział „Usuwanie konta i eksport (rozstrzygnięcia 4 i 5)”) |
| `photos.events` | `nexus:events:home` | `home.preferences.changed` | strefa czasowa osi czasu |

Photos nie konsumuje `billing.*`; stan przestrzeni klient Photos czyta z `GET /api/cloud/v1/quota` i z odpowiedzi 429 `limit-planu`.

### 5.4 Dokumenty dla indeksu Search (kontrakt `docs/architecture/search.md`, rozdział „Kontrakt aplikacji źródłowej (implementuje każda aplikacja z tabeli 10.4)”)

| Pole | Zdjęcie (`kind` = `photo`) | Album (`kind` = `album`) |
|---|---|---|
| `user_id`, `source`, `source_id` | `sub`, `photos`, `photo_id` | `sub`, `photos`, `album_id` |
| `title` | nazwa pliku | tytuł albumu |
| `body_excerpt` / `body_text` | `place_name` („Kraków, Polska”), aparat — **bez współrzędnych** | puste |
| `deep_link` | `/photos/photo/{photo_id}` | `/photos/album/{album_id}` |
| `acl` | `{users: [], orgs: []}` (Photos w Free nie udostępnia kontom) | jak wyżej |
| `facets` | `taken_at`, `album_ids`, `mime` | `taken_at` (zakres osi albumu) |
| `content_url` | brak (Photos: „tylko metadane”, `docs/architecture/search.md`, rozdział „Źródła indeksu i kontrakt dostarczania na aplikację”) | brak |
| `source_version` | `photos.version` (licznik wiersza) | `albums.version` |
| `sensitivity` | `normal` | `normal` |
| 404 / 410 | zdjęcie usunięte / konto w stanie `deleting` | jak wyżej |

Uwierzytelnienie: token `nexus-search-indexer` z `nexus.photos.internal`, parametr `?user_id=` obowiązkowy i zgodny z właścicielem; lista: ≤ 500 na stronę, kursor po `id`.

## 6. Model danych

### 6.1 Tabele (baza `nexus_photos`, rola `nexus_photos_app`; przedsionek `nexus_photos_test` w klastrze 5434)

| Tabela | Kolumny (klucze) | Rola |
|---|---|---|
| `photos` | **`id` uuid7 PK**, `user_id` uuid, `cloud_file_id` bigint, `cloud_path` text, `etag` text, `sha256` char(64), `mime` text, `size_bytes` bigint, `media_type` (`image`, `video`), `width`, `height`, `orientation` smallint, `duration_ms` int NULL, `taken_at` timestamptz, `taken_at_source` (`exif`, `file_mtime`), `camera_make`, `camera_model`, `lens_model` NULL, `gps_lat` numeric(9,6) NULL, `gps_lon` numeric(9,6) NULL, `has_location` bool, `place_name` text NULL, `place_country` char(2) NULL, `favorite` bool, `hidden` bool, `version` int, `indexed_at`, `deleted_at` NULL; UNIQUE (`user_id`, `cloud_file_id`); indeksy (`user_id`, `taken_at` DESC, `id`), (`user_id`, `sha256`) | indeks zdjęć |
| `photo_sources` | **(`user_id`, `cloud_folder_id`) PK**, `added_at`, `is_default` bool | foldery źródłowe (po identyfikatorze, nie po ścieżce — odporne na zmianę nazwy) |
| `albums` | **`id` uuid7 PK**, `user_id`, `title` (≤ 200), `cover_photo_id` NULL FK — `photos`, `version` int, `created_at`, `updated_at`; indeks (`user_id`, `updated_at`) | albumy |
| `album_items` | **(`album_id`, `photo_id`) PK**, `position` int, `added_at`; FK z `ON DELETE CASCADE` | pozycje albumów |
| `shares` | **`id` uuid7 PK**, `user_id`, `target_type` (`album`, `photo`), `target_id` uuid, `token_hash` char(64) UNIQUE (SHA-256 z tokenu 192-bitowego), `password_hash` NULL (Argon2id), `expires_on` date, `allow_original_download` bool, `created_at`, `revoked_at` NULL | linki publiczne (wzorzec `nexus-cloud` ADR-0024) |
| `renditions` | **(`photo_id`, `kind`) PK** (`thumb`, `preview`, `video_poster`), `relative_path`, `bytes`, `etag_source`, `generated_at` | miniatury i podglądy |
| `upload_intents` | **`id` uuid7 PK**, `user_id`, `cloud_upload_id`, `target_path`, `sha256`, `size_bytes`, `device_id` NULL, `batch_id` uuid NULL, `created_at`, `completed_at` NULL | przesyłanie z telefonu, deduplikacja |
| `geo_places` | **`geonameid` int PK**, `name`, `country_code` char(2), `lat` numeric(9,6), `lon` numeric(9,6), `population` int; indeks przestrzenny (siatka `round(lat,1)`, `round(lon,1)`) | odwrotne wyszukiwanie miejscowości (dane GeoNames, wspólne, bez `user_id`) |
| `event_outbox` | DDL `docs/architecture/overview.md`, załącznik „Koperta zdarzeń i publikacja” | publikacja |
| `processed_events` | `docs/adr/0004-shared-data-and-sync.md`, rozdział „Koperta (wiążąca)” (podrozdział o konsumentach) | idempotencja konsumenta |
| `deletion_runs`, `export_runs` | jak w `nexus-cloud` | idempotencja cyklu życia konta |

### 6.2 Miniatury i podglądy — miejsce i limit

| Pytanie | Rozstrzygnięcie |
|---|---|
| Gdzie | system plików składnika: `<środowisko>/photos/dane/renditions/<user_id>/<photo_id>/<kind>.webp` (układ `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Układ katalogów docelowy”) |
| Czy w Nextcloud | nie — poza kontem Cloud, więc poza kwotą i poza WebDAV użytkownika |
| Czy liczone do miejsca planu | **nie**: dane pochodne, odtwarzalne z oryginału, kasowane razem z oryginałem; rozmiar ograniczony (ok. 20 KB `thumb` + 150–300 KB `preview` na zdjęcie); zgodnie z `docs/adr/0004-shared-data-and-sync.md`, rozdział „Model” („miniatury Photos — dane pochodne, koszt systemu”) |
| Raport | brak raportu do licznika; rozmiar katalogu w metryce `nexus_photos_renditions_bytes` (rozstrzygnięcie „Obserwowalność ekosystemu Nexus”) do planowania dysku |
| Sprzątanie | usunięcie zdjęcia (`cloud.file.deleted`, `trashed=false` albo opróżnienie kosza) — usunięcie miniatur w ≤ 60 s; zadanie nocne usuwa sieroty (naprawa z audytu 06 według `docs/adr/0013-security-and-gdpr.md`, rozdział „Naprawy z audytu 06”) |
| Podglądy Nextcloud | `nexus-photos` nie używa `index.php/core/preview`, żeby nie dublować podglądów; Nextcloud nadal generuje własne podglądy dla modułu Cloud (`/files/thumbnail`) |
| Albumy i indeks | metadane w `nexus_photos`; nieliczone do limitu |

### 6.3 Usuwanie konta i eksport (rozstrzygnięcia 4 i 5)

| Etap | Działanie `nexus-photos` |
|---|---|
| `identity.account.deleted` (grupa `photos.events`, strumień `nexus:events:identity`) | usunięcie wierszy `photos`, `albums`, `album_items`, `shares`, `renditions`, `upload_intents`, `photo_sources` i katalogu `renditions/<user_id>`; zapis `deletion_runs`; oryginały znikają z kontem Nextcloud (odbiorca `cloud`); potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/photos` (`result=deleted`, także dla konta nieznanego); powtórzenie z tym samym `deletion_id` — bez drugiego skutku; żądania z tokenem tego `sub` — 401 `konto-nieaktywne` |
| `identity.account.export_requested` (grupa `photos.events`) | część `photos`: `albums.json` (albumy z tytułami, kolejnością, okładką i odwołaniami do ścieżek oryginałów w części `cloud/`, ulubione, ukryte); `PUT /api/identity/v1/internal/exports/{id}/parts/photos` z `Repr-Digest`; konto bez albumów — część pusta (ZIP z `README.txt`); bez zdarzenia potwierdzenia |
| Format części | zgodny z `docs/adr/0004-shared-data-and-sync.md`, rozdział „Eksport (rozstrzygnięcie 5)” (wiersz Photos: `albums.json`, oryginały w części Cloud) |

## 7. Zależności 

| Składnik | Kierunek | Interfejs | Wymagane w kroku | Charakter |
|---|---|---|---|---|
| `cloud` (`nexus-cloud`) | korzysta z | trasy usługowe (`/api/cloud/v1/internal/users/{sub}/files…`, `folders`), przesyłanie wznawialne `/api/cloud/v1/uploads`, stan przestrzeni `GET /api/cloud/v1/quota`, 429 `limit-planu` z kwoty Nextclouda, zdarzenia `cloud.*` z `path` i `node_type` | krok „Folder zdjęć i dostęp do Cloud” — kroki „Zakładanie kont i tabela cloud_accounts”, „Trasy usługowe dla aplikacji”; krok „Indeksowanie i EXIF” — krok „Most Nextclouda i zdarzenia cloud.*”; krok „Przesyłanie z telefonu (API i PWA)” — kroki „Składowa cloud licznika”, „Kwota dynamiczna Nextclouda”, „Przesyłanie wznawialne”; krok „Wydanie” — krok „Wydanie” w plan wykonawczy `cloud` (poza repozytorium); krok „Budowa główna” — krok „Budowa główna” w plan wykonawczy `cloud` (poza repozytorium) | twarda |
| `tozsamosc` (`docs/architecture/identity.md`) | korzysta z | `nexus-identity-client`, klienci `nexus-photos-web` i `nexus-photos-service`, zdarzenia `identity.*`, wpis `photos` w `deletion_consumers` | krok „Repozytorium nexus-photos z szablonu, kontrola jakości i szkielet usługi” — krok „Pakiety klienckie nexus-identity-client”; krok „Folder zdjęć i dostęp do Cloud” — krok „Rejestr klientów i serwerów zasobów w bazie”; krok „Cykl życia konta” — krok „Procedura usunięcia konta” | twarda |
| `home` (`docs/architecture/home.md`) | korzysta z / dostarcza dla | preferencje (strefa czasowa, `home.preferences.changed`), rejestr aplikacji w powłoce / moduł Photos | krok „API osi czasu, zdjęć, ulubionych, albumów” — krok „Profil”; krok „Interfejs webowy Photos” — krok „Rejestr, stan aplikacji i panel startowy” | twarda |
| `design` (`docs/architecture/design.md`) | korzysta z | `@nexus/design-react`, `@nexus/design-shell` (z komponentem slotu punktów rozszerzeń) | kroki „Interfejs webowy Photos”, „Punkty rozszerzeń Premium” — kroki „@nexus/design-styles + @nexus/design-react”, „@nexus/design-shell” | twarda |
| `platnosci` (`docs/architecture/billing.md`, część „Model uprawnień Free/Premium”) | korzysta z | uprawnienia (`storage.bytes` pośrednio przez Cloud, `photos.face_grouping` = nie) | krok „Punkty rozszerzeń Premium” — krok „API uprawnień” | miękka |
| r04 i kontrakt (`docs/adr/0004-shared-data-and-sync.md`) | korzysta z | `nexus-events` (krok „events-python (nexus-events)”), rejestr (krok „Rejestr typów i schematy data typów aplikacji Free i fundamentu”), `check-events` (krok „nexus-contract check-events”), zestawy cyklu życia (kroki „Usunięcie” i „Eksport”), deklaracja, slot i kontrole Premium (kroki od „Schemat deklaracji premium-extensions.schema.json” do „Strażnik wyjścia HTTP (warstwa 5)”), `conformance/service` (krok „Zestaw zgodności conformance/service szkieletu usługi”), szablon (krok „Wpięcie kontraktu w szablon repozytorium”) | krok „Repozytorium nexus-photos z szablonu, kontrola jakości i szkielet usługi” — kroki „events-python (nexus-events)”, „Zestaw zgodności conformance/service szkieletu usługi”, „Wpięcie kontraktu w szablon repozytorium”; krok „Zdarzenia `photos.*` i dokumenty Search” — kroki „Rejestr typów i schematy data typów aplikacji Free i fundamentu”, „nexus-contract check-events”; krok „Punkty rozszerzeń Premium” — kroki od „Schemat deklaracji premium-extensions.schema.json” do „Strażnik wyjścia HTTP (warstwa 5)”; krok „Cykl życia konta” — kroki „Usunięcie”, „Eksport” | twarda |
| `platforma` (`docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora” i część „Potok repozytoriów i wydań, budowa główna”) | korzysta z | miejsce składnika (n = 10: porty 9300/9301, konto `nexus-photos`, baza, Valkey `nexus_photos`), kontrakt gotowości (krok „doctor/: kontrole platformy”), szablon i kontrola jakości, przedsionek repozytorium, promocja, budowa główna | krok „Repozytorium nexus-photos z szablonu, kontrola jakości i szkielet usługi” — kroki „Szkielet repozytorium”, „doctor/: kontrole platformy”, „Miejsca dla aplikacji Free i usług Premium”; krok „Wydanie: przedsionek repozytorium — produkcja wewnętrzna” — kroki „Przedsionek repozytorium”, „Promocja do produkcji wewnętrznej”; krok „Budowa główna: przedsionek ekosystemu — produkcja publiczna” — kroki od „Budowa główna” do „Promocja publiczna i cofnięcie” (`docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”) | twarda |
| `search` (`docs/architecture/search.md`) | korzysta z / dostarcza dla | pakiet `search-contract` / `search-documents`, zdarzenia `photos.*` | krok „Zdarzenia `photos.*` i dokumenty Search” — krok „Pakiet kontraktu dla aplikacji” / krok „Odwzorowania sześciu źródeł” — krok „Zdarzenia `photos.*` i dokumenty Search” | miękka |
| `notifier` (`docs/adr/0007-notifications.md`, grupa `home.notifier`) | dostarcza dla | `photos.upload.completed`, `photos.share.created`, `photos.share.deleted` | krok „Pełny katalog źródeł” — krok „Zdarzenia `photos.*` i dokumenty Search” | miękka |
| `platnosci` (lejek, grupa `billing.funnel`, `docs/adr/0014-pricing-and-funnel.md`) | dostarcza dla | `photos.premium_extension.*` | krok „Punkty rozszerzeń Premium” | miękka |
| r09 (`docs/adr/0009-mobile-and-desktop-clients.md`) | korzysta z / dostarcza dla | powłoka natywna (kolejka przesyłania w tle) / API przesyłania i wymagania z tabeli wymagań przesyłania z telefonu (rozdział „Bezpieczeństwo, prywatność i limity Free”) | krok „Przesyłanie z telefonu (API i PWA)” (PWA niezależnie) / `r09.02`, `r09.03` — krok „Przesyłanie z telefonu (API i PWA)” | twarda dla kopii z aparatu w aplikacji natywnej |
| `studio`, `agent-nexus`, `memory`, `ai` (usługi Premium) | dostarcza dla | działania punktów rozszerzeń (rozdział „Punkty rozszerzeń Premium”) | po kroku „Punkty rozszerzeń Premium” | miękka |

## 8. Przejście kodu

| Kategoria | Treść |
|---|---|
| Przechodzi | nic z kodu produkcyjnego; testy i zachowanie miniatur Cloud (`cloud_service.preview`, `PREVIEW_SIZES` w `api/modules/cloud.py`) jako odniesienie rozmiarów |
| Wzorzec bez przenoszenia | `backend/nexus/tools/imaging.py` (zasady funkcji czystych, skalowanie do boku); `nexus-one-1/nexus-cloud/service/src/shares/shares.service.ts` (token jako SHA-256, Argon2id, wygaśnięcie) |
| Do wydzielenia | brak |
| Od nowa | całe repozytorium `nexus-photos` |
| Do wygaszenia | aplikacja `photos` Nextcloud (wyłączona w kroku „Instancja Nextcloud w nextcloud/ i jednostki w miejscu składnika”); folder `Photos` z przykładowymi plikami konta `admin` (decyzja właściciela) |

## 9. Punkty rozszerzeń Premium (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”)

Deklaracja `extensions/premium.json` w korzeniu repozytorium `nexus-photos`; komponent `ExtensionSlot` z `@nexus/design-shell` (krok „@nexus/design-shell”), trasa lejka `POST /api/photos/v1/premium-extension-events` (`kind` `viewed` / `activated`), zdarzenia `photos.premium_extension.viewed` / `.activated`, przejście do `{home}/premium?from=<extension_id>` i kontrole jak w `docs/architecture/cloud.md`, rozdział „Punkty rozszerzeń Premium”. `data` zawiera wyłącznie identyfikatory i daty — zapytanie tekstowe w `search_by_content` i opis zmiany w `enhance` wpisuje użytkownik w panelu Agenta powłoki (`user_input: true`); nie przechodzą przez aplikację Free.

| `id` | `place` (`view`, `placement`, `anchor`, `route`) | `trigger` | `action` | `data` | `user_input` | `required_scopes` | `free_behavior` | `premium_provider` | Uwagi |
|---|---|---|---|---|---|---|---|---|---|
| `photos.library.search_by_content` | `timeline`, `toolbar`, `search-field.end`, `/photos` | `premium-photos-library-search-by-content` | `search_by_content` | — | tak | `nexus.agent`, `nexus.photos.read` | `teaser` | `memory` | zapytanie wpisuje użytkownik w panelu Agenta powłoki |
| `photos.album.auto_create` | `albums`, `toolbar`, `albums-toolbar.end`, `/photos/albums` | `premium-photos-album-auto-create` | `auto_create` | `from` (`iso-date`), `to` (`iso-date`) | nie | `nexus.agent`, `nexus.photos.write` | `teaser` | `agent` | — |
| `photos.people.group_faces` | `people`, `empty_state`, `people-tab`, `/photos/people` | `premium-photos-people-group-faces` | `group_faces` | — | nie | `nexus.agent`, `nexus.photos.read` | `hidden` | `studio` | blokada: decyzja „wizerunek, modele twarzy” w `docs/adr/0013-security-and-gdpr.md` |
| `photos.photo.describe` | `viewer`, `toolbar`, `viewer-toolbar.end`, `/photos/photo` | `premium-photos-photo-describe` | `describe` | `photo_id` (`uuid`, wymagane) | nie | `nexus.agent`, `nexus.photos.read` | `hidden` | `ai` | — |
| `photos.photo.enhance` | `viewer`, `toolbar`, `viewer-toolbar.after-describe`, `/photos/photo` | `premium-photos-photo-enhance` | `enhance` | `photo_id` (`uuid`, wymagane), `file_id` (`nextcloud-file-id`, wymagane) | tak | `nexus.agent`, `nexus.photos.write`, `nexus.cloud.write` | `teaser` | `studio` | opis zmiany wpisuje użytkownik w panelu Agenta |

Wspólne pola: `place.surface = "web"`, `status: "planned"`, `title_key` = `premium.<id>`.

Fragment deklaracji:

```json
{
  "schema_version": 1,
  "app": "photos",
  "extensions": [
    {
      "id": "photos.photo.enhance",
      "app": "photos",
      "place": {
        "surface": "web",
        "view": "viewer",
        "anchor": "viewer-toolbar.after-describe",
        "placement": "toolbar",
        "route": "/photos/photo",
        "trigger": "premium-photos-photo-enhance"
      },
      "action": "enhance",
      "title_key": "premium.photos.photo.enhance",
      "data": [
        {
          "name": "photo_id",
          "type": "uuid",
          "required": true
        },
        {
          "name": "file_id",
          "type": "nextcloud-file-id",
          "required": true
        }
      ],
      "user_input": true,
      "required_scopes": [
        "nexus.agent",
        "nexus.photos.write",
        "nexus.cloud.write"
      ],
      "free_behavior": "teaser",
      "funnel": {
        "viewed": "photos.premium_extension.viewed",
        "activated": "photos.premium_extension.activated"
      },
      "premium_provider": "studio",
      "status": "planned"
    }
  ]
}
```

W Free nie istnieje żaden kod rozpoznawania twarzy, obiektów ani scen, nie są instalowane modele ani aplikacje Nextcloud `recognize`/`memories`. Sprawdzenie w kontroli jakości: `rg -n "face|recogn|detect|embedding|clip|onnx|torch" service/src web/src` — brak trafień poza `extensions/premium.json` oraz `nexus-contract check-extensions` i `free-no-ai` (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Kontrakt aplikacji Free”).

## 10. Bezpieczeństwo, prywatność i limity Free

| Obszar | Rozwiązanie | Kontrola maszynowa |
|---|---|---|
| Usuwanie lokalizacji przy udostępnianiu | `thumb` i `preview` zapisywane przez libvips bez metadanych (`strip`); oryginał w linku tylko gdy `allow_original_download`, wydawany po usunięciu GPS: JPEG — `piexif` bez rekompresji (usunięcie IFD GPS i znaczników XMP `exif:GPS*`), HEIC/PNG/WebP — konwersja do JPEG jakości 92 bez metadanych lokalizacji, filmy — `ffmpeg -map_metadata -1 -c copy` (usunięcie atomów lokalizacji bez transkodowania); strona publiczna nie pokazuje `place_name` | test na zestawie wzorcowym: każde wydanie publiczne bez `GPSLatitude`, `GPSLongitude`, `com.apple.quicktime.location.ISO6709`, `©xyz` (odczyt Pillow i `ffprobe`); odpowiedź JSON strony publicznej bez pól `place_*`, `gps_*` |
| Lokalizacja w API zalogowanym | GPS tylko przez `/photos/{id}/location` dla właściciela; zdarzenia i dokumenty Search bez współrzędnych (dokument ma tylko `place_name`) | test kontraktowy schematów |
| Izolacja kont | każde zapytanie filtrowane `user_id` z tokenu; cudzy `photo_id`, `album_id`, `share_id` — 404 | testy kontraktowe |
| Linki publiczne | token 192-bitowy, w bazie tylko SHA-256; hasło Argon2id w nagłówku; obowiązkowa data wygaśnięcia (domyślna z konfiguracji platformy); ograniczenie prób (Valkey, 10/min na token i IP); `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex` | testy: zły token — 404, 11. próba hasła — 429 |
| Pliki wejściowe | limit pikseli libvips (ochrona przed bombą dekompresyjną), limit czasu przetwarzania 30 s/plik, przetwarzanie w `danaco-nexus-photos-worker` z `MemoryMax=4G` (`docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Usługi wspólne (w posiadaniu `platforma`)”: worker 2G/4G/1024) | test z plikiem 30000×30000 — odrzucony bez awarii |
| Limit | klient przed paczką czyta `GET /api/cloud/v1/quota` (`available_bytes`, `state`); `POST /api/photos/v1/uploads` wywołuje `POST /api/cloud/v1/uploads` tokenem użytkownika, a Cloud odrzuca z góry 429 `limit-planu` — Photos przekazuje odpowiedź klientowi bez zmian (`docs/adr/0004-shared-data-and-sync.md`, obowiązek licznika przestrzeni); Photos nie czyta licznika tokenem usługowym | test E2E |
| Audyt (`docs/adr/0013-security-and-gdpr.md`) | `audit_log`: `share.public_created`, `share.revoked`, `file.deleted_permanently` (przy trwałym usunięciu przez Photos) | test obecności wpisów |
| Brak AI | kontrola jakości w CI (rozdział „Punkty rozszerzeń Premium”), punkty rozszerzeń bez wywołań sieciowych w Free | Playwright z przechwyceniem sieci (`premium-free-guard.spec.ts`) |

Wymagania przesyłania z telefonu dla r09 (powłoka natywna Nexus Home `r09.02`, `r09.03`, oraz PWA):

| Nr | Wymaganie |
|---|---|
| Wymaganie 1 | Przesyłanie przez `POST /api/photos/v1/uploads` — kawałki `PUT /api/cloud/v1/uploads/{id}/chunks/{n}` (rozmiar kawałka z odpowiedzi, domyślnie 8 MiB) — `POST /api/photos/v1/uploads/{id}/complete` |
| Wymaganie 2 | Wznowienie po przerwaniu i zabiciu aplikacji: stan z `GET /api/cloud/v1/uploads/{id}`; kolejka trwała na urządzeniu |
| Wymaganie 3 | Deduplikacja przed wysłaniem: `POST /api/photos/v1/uploads/check` z SHA-256 liczonym na urządzeniu |
| T4 | Oryginał bez zmian (HEIC zostaje HEIC, EXIF zachowany w Cloud) |
| T5 | Ustawienia użytkownika: tylko Wi-Fi, tylko podczas ładowania, wybór albumów urządzenia; tryb tła zgodny z ograniczeniami systemu (Android `WorkManager`, iOS `BGProcessingTask`); w Free kopia automatyczna niedostępna (brak miejsca), w Personal Standard **domyślnie wyłączona** (100 MB to kilkadziesiąt zdjęć) |
| Wymaganie 6 | Uprawnienia: Android `READ_MEDIA_IMAGES`/`READ_MEDIA_VIDEO` (i `ACCESS_MEDIA_LOCATION`, żeby nie tracić EXIF GPS w oryginale), iOS `PHPhotoLibrary` z obsługą dostępu ograniczonego |
| Wymaganie 7 | Obsługa 429 `limit-planu` (pola `limit`, `used`, `requested`, `manage_url`) i odczyt `GET /api/cloud/v1/quota` przed wznowieniem kolejki: wstrzymanie kolejki i komunikat z zajętością oraz odnośnikiem `/home/storage`; 413 `za-duze`: pominięcie pliku ponad limit pojedynczego pliku |
| Wymaganie 8 | Folder docelowy z odpowiedzi API (`/Zdjęcia/Telefon/<RRRR>/<MM>`), nie wyliczany na urządzeniu |
| Wymaganie 9 | Brak jakiegokolwiek przetwarzania AI na urządzeniu w Free |

## 11. Dane do runbooka

| Pozycja | Wartość |
|---|---|
| Jednostki | `photos` (API), `photos-worker` (indeksowanie, miniatury, przekaźnik outboksu); przedsionek ekosystemu — przyrostek `-test`, przedsionek składnika — `-przedsionek` |
| Konto systemowe | `nexus-photos` (`nexus-photos-test`, `nexus-photos-przedsionek`) |
| Porty wewnętrzne (`docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Tabela docelowa: 26 składników”, n = 10) | według tabeli 0.1: `+0` 9300 (przedsionki 9305, 9307) — API `/api/photos/v1/*`, `/health/*`; `+1` 9301 (9306, 9308) — port wewnętrzny: `/api/photos/v1/internal/*`, `/metrics`; nasłuch wyłącznie `127.0.0.1`; Caddy kieruje ruch tylko na `+0` |
| Magazyny | PostgreSQL 5436 `nexus_photos` (przedsionki 5434: `nexus_photos_test`, `nexus_photos_przedsionek`); `<środowisko>/photos/dane/renditions`; Valkey użytkownik `nexus_photos` (limity prób linków) i szyna `nexus:events:photos` |
| Zimny start | po `nexus-cloud` (`docs/architecture/cloud.md`, rozdział „Dane do runbooka”): PostgreSQL — Valkey — `danaco-nexus-cloud` (`127.0.0.1:<port>/health/ready?rodzaj=lekka`) — `danaco-nexus-photos` (`127.0.0.1:<port>/health/ready?rodzaj=lekka`) — `danaco-nexus-photos-worker` |
| Odtworzenie | utrata `renditions/` — `POST /api/photos/v1/internal/renditions/rebuild` (port 9301) (leniwe odtworzenie przy odczycie); utrata bazy — pełna reindeksacja z Cloud (albumy i linki tylko z kopii zatwierdzonej automatyzacji właściciela) |
| Dane wspólne | `geo_places` ładowane z pliku `cities1000.zip` przypiętego sumą SHA-256 (`db/geo_places_load.py`, raz na wydanie) |
| Zależności zewnętrzne | pobranie GeoNames `cities1000` (download.geonames.org, licencja CC BY 4.0 — wzmianka o źródle na stronie „O aplikacji”); poza tym brak (libvips, ffmpeg, Pillow lokalnie) |
| Kontrole zdrowia | `curl -s 127.0.0.1:<port>/health/live`, `curl -s '127.0.0.1:<port>/health/ready?rodzaj=ciezka'`, `curl -s 127.0.0.1:<port>/metrics`, `nexus-events pending --group photos.ingest`, `nexus-events pending --group photos.events` |
| Dzienniki | `journalctl -u danaco-nexus-photos*`, JSON z `request_id` (r12) |

---


## 12. Rejestr decyzji

| Nr | Decyzja | Odwracalność | Do potwierdzenia przez |
|---|---|---|---|
| Własny interfejs Photos | Własny interfejs i usługa `nexus-photos` nad API Cloud; aplikacja `photos` Nextclouda wyłączona (rozdział „Decyzja: Nextcloud Photos / Memories czy własny interfejs”) | odwracalna przed krokiem „Interfejs webowy Photos” | — |
| Miniatury i podglądy poza kontem Nextcloud | Miniatury i podglądy poza kontem Nextcloud i poza licznikiem `storage.bytes` (dane pochodne, rozdział „Miniatury i podglądy — miejsce i limit”) | odwracalna | `docs/adr/0004-shared-data-and-sync.md`, rozdział „Model” |
| Udostępnianie między kontami w Cloud | Photos w Free udostępnia wyłącznie linkami; udostępnianie między kontami — tylko w Cloud | odwracalna | `docs/architecture/search.md` (pole `acl`) |
| Eksport Photos bez oryginałów | Część eksportu Photos bez oryginałów (są w części `cloud`) | odwracalna | `docs/adr/0004-shared-data-and-sync.md`, rozdział „Eksport (rozstrzygnięcie 5)” |
| Nazwa miejsca z danych GeoNames | Nazwa miejsca ze współrzędnych przez lokalne dane GeoNames (bez usług zewnętrznych, bez AI) | odwracalna | — |

## Załącznik A. Sprawdzone ścieżki źródłowe

Ścieżki bez przedrostka są względne wobec kodu Nexusa AI 1.0; pozostałe korzenie oznaczono nazwą.

| Ścieżka | Sprawdzono |
|---|---|
| `backend/nexus/api/modules/cloud.py` | `PREVIEW_SIZES`, `MAX_CHUNK_BYTES` (odniesienie rozmiarów podglądów i kawałków) |
| `backend/nexus/cloud_service.py` | `preview`, chunking v2 |
| `backend/nexus/tools/imaging.py` | funkcje OpenCV (analiza i korekcja), brak generowania miniatur |
| Nexus One linia 2: `chmura/apps/api/src/shares/shares.service.ts`, `<katalog repozytoriów>/nexus-one/docs/adr/0024-cloud-storage-encryption-and-scanning.md` | wzorzec linków: token jako SHA-256, Argon2id, wygaśnięcie |
| produkcja 1.0: `dane/nextcloud/nextcloud/{version.php,apps}` | Nextcloud 34.0.4; aplikacja `photos` obecna, `memories`, `recognize` nieobecne |
| `vipsthumbnail --vips-version`, `/usr/lib/x86_64-linux-gnu/libheif.so.1.21.2` | libvips 8.18.0 z obsługą HEIC |
| audyt 06 z 03.10.2026 (`AUDYT.md`, `PLAN-NAPRAWY.md`; materiał usunięty z serwera) | miniatury usuniętych plików (§2.1) |

## Załącznik 1. Kontrakt wspólny — wiersze dotyczące Nexus Photos (`docs/adr/0004-shared-data-and-sync.md` i kontrakt aplikacji Free)

**Magazyn prawdy (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Mapa”)**

| Aplikacja (repozytorium) | Byty | Magazyn prawdy | Protokół dostępu klientów | Magazyn pomocniczy (PostgreSQL 5436, baza aplikacji) | Fakty z kodu |
|---|---|---|---|---|---|
| Nexus Photos (`nexus-photos`) | zdjęcia i filmy (oryginały), albumy, linki | oryginały: Nextcloud (folder `/Zdjęcia` konta); indeks, albumy, linki: PostgreSQL `nexus_photos` | REST; oryginały przez trasy usługowe Nexus Cloud | `photos`, `albums`, `album_items`, `shares`, `renditions` (miniatury na dysku środowiska, poza licznikiem), `upload_intents`, `event_outbox`, `processed_events` | rozdział „Model danych” |

**Klienci offline i konflikty (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Reguły offline i konfliktów”)**

| Typ danych | Zapis offline | Wykrycie konfliktu | Rozstrzygnięcie | Ziarnistość scalania |
|---|---|---|---|---|
| zdjęcia | przesyłanie w kolejce urządzenia | SHA-256 oryginału (`upload_intents`) | oryginały niezmienne — duplikat pomijany; metadane albumu: późniejszy zapis wygrywa | oryginał: plik; album: pole |

**Rejestr typów zdarzeń (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”)** — typy nadawcy `nexus-photos/worker`, ładunki i konsumenci: tabela w rozdziale „Zdarzenia” (jedno źródło).

**Zachowanie przy przekroczeniu przestrzeni (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Zachowanie aplikacji przy przekroczeniu”)**

| Aplikacja | `warning` | `exceeded` | Kod i komunikat | Skąd aplikacja zna stan |
|---|---|---|---|---|
| Nexus Photos | baner w osi czasu | kopia zdjęć z urządzeń wstrzymana („wstrzymano — brak miejsca”), przesyłanie ręczne — odmowa; przeglądanie i usuwanie działają | 429 `limit-planu` z `nexus-cloud` przekazany bez zmian | `GET /api/cloud/v1/quota` i odpowiedź 429 |

**Usuwanie konta — zakres danych (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Co usuwa każdy odbiorca”)**

| Dzisiejszy krok w `usun_dane_konta` | Odbiorca (`deletion_consumers`) | Co usuwa w Nexus 2.0 |
|---|---|---|
| — (nowa aplikacja) | `photos` | `photos`, `albums`, `album_items`, `shares`, `renditions` (pliki miniatur), `upload_intents`, `photo_sources` |

**Wpływ `docs/adr/0004-shared-data-and-sync.md` na aplikację (rozdział „Wpływ na aplikacje i usługi”)**

| Aplikacja | Magazyn prawdy | Publikuje | Konsumuje | Licznik przestrzeni | Offline | Usuwanie / eksport | Kroki w planie aplikacji |
|---|---|---|---|---|---|---|---|
| Photos | Nextcloud + PostgreSQL | `photos.*` (`nexus-photos/worker`) | `cloud.*` (`photos.ingest`); `identity.account.deleted`, `identity.account.export_requested`, `home.preferences.changed` (`photos.events`) | w składowej `cloud` | kolejka przesyłania | konsument `identity.account.deleted`; `albums.json` | kroki „Zdarzenia `photos.*` i dokumenty Search”, „Cykl życia konta” |

**Wpływ kontraktu aplikacji Free (`docs/adr/0004-shared-data-and-sync.md`, rozdział „Kontrakt aplikacji Free”)**

| Aplikacja | Backend | Punkty rozszerzeń | Szyna: publikacja / konsumpcja | Licznik przestrzeni | Cykl życia konta | Kontrole jakości | Krok w planie aplikacji |
|---|---|---|---|---|---|---|---|
| Photos | FastAPI (Python 3.12) | 5 | tak / tak | 429 z Cloud | konsument `identity.account.deleted` + `albums.json` | wszystkie | krok „Punkty rozszerzeń Premium” |

## Załącznik 2. Runbook Nexus Photos — elementy swoiste (r15, `docs/adr/0015-support-and-operations.md`)

Sekcje „Cofnięcie wydania” i „Odtworzenie z kopii” mają treść wspólnego wzoru runbooka r15 (kopie wyłącznie w ramach automatyzacji zatwierdzonej przez właściciela).

| Sekcja | Treść |
|---|---|
| Usługi | `photos` (API), `photos-worker` (indeksowanie, miniatury, przekaźnik outboksu) |
| Porty | według tabeli 0.1: `+0` 9300 (przedsionki 9305, 9307) — API `/api/photos/v1/*`, `/health/*`; `+1` 9301 (9306, 9308) — port wewnętrzny: `/api/photos/v1/internal/*`, `/metrics`; nasłuch wyłącznie `127.0.0.1`; Caddy kieruje ruch tylko na `+0` |
| Magazyny | prawda oryginałów: Nexus Cloud; pomocnicze: `nexus_photos` (indeks, albumy, linki, `geo_places`); pochodne: `<środowisko>/photos/dane/renditions`; Valkey `nexus_photos` (limity prób linków) |
| Zimny start | po Nexus Cloud: PostgreSQL — Valkey — `danaco-nexus-cloud` (`ready`) — `danaco-nexus-photos` (`9300/health/ready`) — `danaco-nexus-photos-worker` |
| Rotacja sekretów | sekret klienta usługowego `nexus-photos-service` (trasy usługowe Cloud) |
| Odtworzenie | utrata `renditions/` — `POST /api/photos/v1/internal/renditions/rebuild` (leniwe odtworzenie przy odczycie); utrata bazy — pełna reindeksacja z Cloud; albumy i linki — tylko z kopii zatwierdzonej automatyzacji właściciela |
| Swoiste awarie | zaległość indeksowania (`nexus-events pending --group photos.ingest`); publiczny link z lokalizacją — incydent bezpieczeństwa (test zestawu wzorcowego w kontroli jakości, krok „Udostępnianie z usuwaniem lokalizacji”) |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
