<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/cloud.md -->
<!-- Responsibility:   Documents cloud.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Architektura — Nexus Cloud (`cloud`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków planu migracji, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `docs/architecture/cloud.md` (para: plan wykonawczy `cloud` (poza repozytorium)) |
| Składnik | `cloud` — Nexus Cloud, aplikacja usługowa Free (bez AI) |
| Repozytorium | `nexus-cloud/kod` (repozytorium wewnętrzne aplikacji `nexus-cloud`; w `repozytorium danaco-nexus-2.0` jako `nexus-cloud/` przez git subtree) |
| Pozycja w tabeli składników | `n = 9` (rozdział „Identyfikatory składników” w `docs/architecture/overview.md`); wartości — rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” |
| Warstwa | aplikacje Free (warstwa 2): Mail, One, Cloud, Photos, Calendar, Contacts, Password, Wallet, Chat, Search |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, protokół usunięcia konta i eksportu, prefiksy tras, katalog błędów RFC 9457, odbiorców i zakresy tokenów, kontrolę stanu i metryki, konwencję środowisk, wersje narzędzi (Python 3.12), punkty rozszerzeń Premium (załącznik „Punkty rozszerzeń Premium” w `docs/architecture/overview.md`) i regułę „Free bez AI” (łączniki narzędzi agenta `cloud_*` są w `nexus-agent`). Transport zdarzeń, licznik przestrzeni i kontrakt aplikacji Free opisuje `docs/adr/0004-shared-data-and-sync.md`. Kontraktów nie powtarza się tutaj; tabela podaje wartości tego składnika.

| Element | Wartość dla `cloud` |
|---|---|
| Identyfikator kodu, pozycja `n` | `cloud`, 9 |
| Repozytorium | `nexus-cloud/kod` |
| Porty | produkcja 9290 (HTTP) / 9291 (wewnętrzny); przedsionek składnika 9295 / 9296; przedsionek ekosystemu 9297 / 9298; procesy dodatkowe — rozdział „Porty składnika” |
| Konta, bazy, Valkey | `nexus-cloud`, `nexus-cloud-test`, `nexus-cloud-przedsionek`; bazy `nexus_cloud`, `nexus_cloud_test`, `nexus_cloud_przedsionek`; role `nexus_cloud_app`, `nexus_cloud_migrator`; klucze Valkey `cloud:*` |
| Hosty (wariant poddomen) | `cloud.danaco-nexus.pl`, `cloud.test.danaco-nexus.pl`, `cloud.przedsionek.danaco-nexus.pl` |
| Tokeny | `aud` = `nexus-cloud`; zakres aplikacji `nexus.cloud` (= `nexus.cloud.read` + `nexus.cloud.write`, załącznik „Tokeny użytkownika i oświadczenia planu” w `docs/architecture/overview.md`); zakres wewnętrzny `nexus.cloud.internal` z listą `x-nexus-clients`; klienci `nexus-cloud-web` (Nextcloud `user_oidc`), `nexus-cloud-service` |
| Zdarzenia | wydawca `cloud.*` (strumień `nexus:events:cloud`); grupa odbiorcza `cloud.events`; lejek `cloud.premium_extension.viewed` / `.activated` (`POST /api/cloud/v1/premium-extension-events`) |

Architektura i plan są parą (plan wykonawczy `cloud` (poza repozytorium)); numeracja rozdziałów pochodzi z opracowania źródłowego. Kroki planu mają identyfikatory `cloud.01` … (klucze harmonogramu); kroki innych planów, w tym kroki rozwiązań przekrojowych, zapisuje się tytułami (rozdział „Oznaczenia kroków planów” w `docs/architecture/overview.md`).

### 0.1 Porty składnika

| Przesunięcie | Produkcja | Przedsionek składnika (`-przedsionek`) | Przedsionek ekosystemu (`-test`) | Proces i rola |
|---|---|---|---|---|
| `+0` | 9290 | 9295 | 9297 | API `/api/cloud/v1/*`, `/health/*` |
| `+1` | 9291 | 9296 | 9298 | port wewnętrzny: `/api/cloud/v1/internal/*` (trasy usługowe), `/metrics` |
| `+2` | 9292 | z puli 9460–9499 | z puli 9460–9499 | Nextcloud (FrankenPHP) |

Przesunięcia `+0` i `+1` mają w przedsionkach stałe porty `+5`/`+6` (składnik) i `+7`/`+8` (ekosystem); procesy dodatkowe przedsionków dostają porty z puli 9460–9499 przydzielane w rejestrze składników `nexus-platform/uslugi/skladniki.json` (rozstrzygnięcie „Porty” w `docs/architecture/overview.md`).

### 0.2 Uzgodnienia z innymi dokumentami

| Sprawa | Ustalenie obowiązujące |
|---|---|
| Magazyn licznika przestrzeni | `nexus-billing` (decyzja „magazyn licznika w `nexus-billing`”, rozdział „Licznik przestrzeni”); `nexus-cloud` mierzy składową `cloud`, ustawia kwotę dynamiczną Nextclouda i wystawia `GET /api/cloud/v1/quota` |
| Załączniki czatu | nie w Cloud: przekaz `nexus-chat` z terminem 7 dni (`docs/architecture/chat.md`, rozdział o załącznikach, decyzja właściciela 04.10.2026); w Cloud wyłącznie kopie zapisane przez odbiorcę w `/Nexus Chat/Zapisane/` (decyzja „załączniki czatu poza Cloud”) |
| Zapis PDF biletów Wallet | trasa usługowa `POST /api/cloud/v1/internal/users/{sub}/files`, klient `nexus-wallet-service`, korzeń `/Wallet/` (decyzja „zapis PDF biletów Wallet trasą usługową”, rozdział „Zapis PDF biletów Wallet”) |
| Usunięcie konta i eksport | konsument `identity.account.deleted` i `identity.account.export_requested` w grupie `cloud.events`, potwierdzenie `receipts` i część eksportu w `nexus-identity` (rozstrzygnięcia „Usunięcie konta” i „Eksport danych” w `docs/architecture/overview.md`) |
| Przekroczenie przestrzeni | API REST: 429 `limit-planu` (rozstrzygnięcie „Błędy HTTP” w `docs/architecture/overview.md`); WebDAV Nextclouda: 507 (zachowanie protokołu) |
| Błędy swoiste Cloud | wyłącznie typy katalogu z załącznika „Katalog typów błędów (RFC 9457)” w `docs/architecture/overview.md`: plik za duży — 413 `za-duze`; plik zainfekowany — 422 `walidacja` (`errors[0].code` = `malware_detected`); plik w koszu albo usunięty — 404 `nie-znaleziono`; wygasła sesja przesyłania — 409 `konflikt` (`conflict` = `state`); osobne typy — decyzja właściciela O-08 (plan wykonawczy `overview` (poza repozytorium)) |

### 0.3 Zapis PDF biletów Wallet

Backend Wallet zapisuje PDF trasą usługową Cloud jako klient `nexus-wallet-service` z korzeniem `/Wallet/` (`docs/architecture/wallet.md`, rozdział o zapisie PDF w Cloud); zależność kroku „Przepustki: model, API, szyfrowanie, import, PDF w Cloud” (w plan wykonawczy `wallet` (poza repozytorium)) od kroku „Trasy usługowe dla aplikacji” (w plan wykonawczy `cloud` (poza repozytorium)). Token usługowy ogranicza dostęp do folderu `/Wallet/` i sieci wewnętrznej; interfejs Wallet nie potrzebuje zakresu `nexus.cloud.write`. Odrzucony wariant: zapis z przeglądarki tokenem użytkownika (wymagałby `nexus.cloud.write` w kliencie `nexus-wallet-web`).

| Etap przebiegu Wallet | Wywołanie Cloud | Odpowiedzi | Krok `cloud` |
|---|---|---|---|
| sprawdzenie miejsca (opcjonalne) | `GET /api/cloud/v1/internal/users/{sub}/quota` (klient `nexus-wallet-service`, zakres `nexus.cloud.internal`) — `available_bytes`, `state`, `limit_bytes` — pola jak `GET /api/cloud/v1/quota` (rozdział „Stan przestrzeni dla aplikacji — `GET /api/cloud/v1/quota`”) | 200 | krok „Trasy usługowe dla aplikacji” |
| zapis | `POST /api/cloud/v1/internal/users/{sub}/files` z `X-Target-Path: <pass_id>.pdf`, `Content-Length`, `X-Content-Sha256`, `X-Conflict: fail` (rozdział „Trasy usługowe i wewnętrzne (token usługowy, port wewnętrzny)”) | 201 `{file_id, path, etag, size_bytes, sha256}`; 413 `za-duze` (limit klienta 10 MB z `service_clients.json`); 429 `limit-planu` przed odczytem treści; 422 `walidacja` (`malware_detected`); 503 `usluga-niedostepna` | krok „Trasy usługowe dla aplikacji” (odrzucenie z góry wymaga kwoty z kroku „Kwota dynamiczna Nextclouda”) |
| odczyt | `GET /api/cloud/v1/internal/users/{sub}/files/{file_id}/content` | 200/206; 404 `nie-znaleziono` (plik usunięty albo w koszu) — `cloud_file_id = NULL` | krok „Trasy usługowe dla aplikacji” |
| odłączenie przez użytkownika | `DELETE /api/cloud/v1/internal/users/{sub}/files/{file_id}?mode=trash` | 204; 404 traktowane jako stan docelowy | krok „Trasy usługowe dla aplikacji” |
| trwałe usunięcie przepustki (po 30 dniach) | `DELETE …?mode=permanent` — prawo trwałego usuwania klienta `nexus-wallet-service` w `service_clients.json` | 204 | krok „Trasy usługowe dla aplikacji” |

Folder `/Wallet/` zakłada Cloud przy pierwszym zapisie jako korzeń klienta. PDF należy do składowej `cloud` (rozdział „Model” w `docs/adr/0004-shared-data-and-sync.md`, część „Jeden licznik przestrzeni”); Wallet nie raportuje zużycia.

### 0.4 Załączniki czatu

Załączniki rozmów nie leżą w Nexus Cloud (decyzja właściciela 04.10.2026): `nexus-chat` trzyma je w przekazie z terminem 7 dni (`docs/architecture/chat.md`, rozdział o załącznikach). Odbiorca może zapisać kopię w swoim Nexus Cloud — `nexus-chat` zapisuje ją trasą usługową w `/Nexus Chat/Zapisane/` odbiorcy (miejsce planu odbiorcy; w Free i przy braku miejsca 429 `limit-planu` z propozycją planu).

| Nr | Działanie | Odpowiedź przy błędzie |
|---|---|---|
| 1 | klient: `POST /api/chat/v1/attachments` z `Content-Length`; `nexus-chat` sprawdza `chat.attachment_max_bytes` (`nexus-entitlements`) | 413 `za-duze` |
| 2 | `nexus-chat` — `POST /api/cloud/v1/internal/users/{sender_sub}/files` (klient `nexus-chat-service`, `X-Target-Path: <conversation_id>/<attachment_id>-<nazwa>`, `X-Conflict: rename`) strumieniem, bez pliku tymczasowego po stronie czatu | 429 `limit-planu` z Cloud przekazany klientowi bez zmian; 422 `walidacja` (`malware_detected`); 503 `usluga-niedostepna` z `Retry-After: 30` — wiadomości tekstowe działają |
| 3 | 201 z Cloud `{file_id, etag, size_bytes, sha256}` — wiersz `chat_attachments` (`cloud_file_id`, `state = stored`) | — |
| 4 | wysłanie wiadomości z `attachment_ids` — `state = attached` | — |
| 5 | odbiorca: `GET /api/chat/v1/attachments/{id}` — `nexus-chat` — `GET /api/cloud/v1/internal/users/{sender_sub}/files/{file_id}/content` (`Range`) | stan `unavailable` — 404 `nie-znaleziono` |
| 6 | usunięcie wiadomości u wszystkich albo załącznik nieprzypięty ponad 24 h | `DELETE /api/cloud/v1/internal/users/{sender_sub}/files/{file_id}?mode=permanent` |
| 7 | „Zapisz w Nexus Cloud” u odbiorcy | pobranie przez czat i przesłanie tokenem odbiorcy do `/api/cloud/v1/uploads` (składowa `cloud` odbiorcy) |

### 0.5 Licznik przestrzeni

Magazynem licznika jest `nexus-billing` (decyzja „Jeden licznik przestrzeni” w `docs/adr/0004-shared-data-and-sync.md`; `usage_counters`, metryka `storage.bytes`, krok „Rezerwacje limitów i liczniki” w plan wykonawczy `billing` (poza repozytorium)). `nexus-cloud` nie ma tabel licznika, rezerwacji ani progów; jego zadania:

| Zadanie `nexus-cloud` | Interfejs | Krok |
|---|---|---|
| pomiar składowej `cloud` i raport do `nexus-billing` | `PUT /api/billing/v1/internal/entitlements/{sub}/usage/storage.bytes` `{component: "cloud", value, measured_at}` przez `report_usage` z `nexus-entitlements` (rozdział „Trasy usług `/api/billing/v1/internal/...`” w `docs/architecture/billing.md`, część U) | krok „Składowa cloud licznika” |
| kwota dynamiczna Nextclouda | `quota = max(0, limit − Σ składowych innych niż cloud − aktywne rezerwacje storage.bytes)` z `GET /api/billing/v1/entitlements/{sub}` (migawka z `usage.storage.bytes.components`); przeliczenie po `billing.entitlements.changed` i `billing.usage.changed` (grupa `cloud.storage`), nie częściej niż raz na 60 s na konto, uzgodnienie co 15 min (rozdział „Egzekwowanie” w `docs/adr/0004-shared-data-and-sync.md`) | krok „Kwota dynamiczna Nextclouda” |
| stan przestrzeni dla aplikacji | `GET /api/cloud/v1/quota` (rozdział „API REST `/api/cloud/v1/` (token użytkownika)”): przydział Cloud, zajętość składowej `cloud`, suma i stan z migawki `nexus-billing`, rozbicie `used_by_source` (pliki, zdjęcia, czat, Wallet, kosz, wersje) | krok „Składowa cloud licznika” |

Nie powstają: API `/api/cloud/v1/storage-usage/*`, tabele licznika w `nexus_cloud` (zostaje `storage_usage_reports`, rozdział „Model danych składowej (baza `nexus_cloud`)”), zdarzenie `cloud.storage_usage.changed`, zakres `nexus.storage.read`, raport rozbicia od `nexus-photos`. Progi 80/100 % publikuje `nexus-billing` (`billing.usage.threshold_reached`, `home.notifier`), zmianę składowej — `billing.usage.changed` (grupa `cloud.storage`). Rozbicie `used_by_source` `nexus-cloud` liczy sam z `oc:size` folderów `/Zdjęcia`, `/Nexus Chat`, `/Wallet` (`PROPFIND` głębokości 0) oraz z kosza i wersji. Zapisy przez Nextcloud egzekwuje kwota, bez rezerwacji `nexus-billing` (rozdział „Kwota Nextclouda i egzekwowanie”). Specyfikacja składowych i test przekrojowy: krok „Licznik” w `docs/adr/0004-shared-data-and-sync.md`.

### 0.6 Kopia profilu Nexus One

Kopia profilu Nexus One to plik w Nexus Cloud użytkownika (WebDAV, folder `Kopie zapasowe/Nexus One/`, ADR-0040 Nexus One), szyfrowany po stronie przeglądarki kluczem z frazy synchronizacji, w składowej `cloud`. Wartości: archiwum ≤ 5 MB (`one.profile_backup.max_archive_bytes`), ≤ 3 kopie na parę urządzenie–profil (`one.profile_backup.max_copies_per_device_profile`), z katalogu cech `nexus-billing`, nie z kodu; rotację wykonuje przeglądarka (krok „Kopia profilu w granicach przestrzeni Free” w plan wykonawczy `one` (poza repozytorium)). Przed kopią automatyczną przeglądarka czyta stan z `GET /api/billing/v1/entitlements/me/usage`; kopia automatyczna jest wstrzymana w stanie `exceeded` albo gdy wolne miejsce (`limit − used`) jest mniejsze niż archiwum, ręczna — po potwierdzeniu w panelu; odpowiedź WebDAV 507 — komunikat z odnośnikiem `/home/storage`. Poświadczenia WebDAV urządzenia: krok „Poświadczenia WebDAV urządzeń” (w plan wykonawczy `cloud` (poza repozytorium); krok „Chmura i kalendarz w przeglądarce na API aplikacji Free” w plan wykonawczy `one` (poza repozytorium)). Typowe zajęcie: kilkadziesiąt–kilkaset KB na archiwum.

## 1. Cel i miejsce w ekosystemie

Nexus Cloud to magazyn plików użytkownika w Nexus Home. Każde konto Free dostaje:

| Funkcja | Zakres Free |
|---|---|
| Pliki i foldery | przeglądanie, tworzenie folderów, zmiana nazwy, przenoszenie, kopiowanie, pobieranie (także `Range`), paczka ZIP zaznaczonych, ulubione, wyszukiwanie po nazwie |
| Przesyłanie | pojedynczym żądaniem (małe pliki) i wznawialne kawałkami (duże pliki, telefon) |
| Kosz | usunięcie do kosza, przywrócenie, opróżnienie; retencja z ustawień platformy |
| Wersje | lista, pobranie i przywrócenie poprzedniej wersji — dostępność według uprawnienia `cloud.versions` z `nexus-billing` (rozdział „Bezpieczeństwo i limity Free”, decyzja „wersje plików według uprawnienia `cloud.versions`”) |
| Udostępnianie | link publiczny (podgląd albo edycja, hasło, data wygaśnięcia, etykieta) oraz udostępnienie innemu kontu Nexus (odczyt albo edycja) |
| Przestrzeń | wartość uprawnienia `storage.bytes` z `nexus-billing`, nie z kodu (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” w `docs/architecture/overview.md`): **Free — 0, bez plików i zdjęć** (wejście do aplikacji pokazuje baner z propozycją planu Personal Standard; pliki i dyski udostępnione przez inne konta są dostępne według uprawnienia nadanego przez właściciela dysku, rozdział „Dysk użytkownika i goście (decyzja właściciela 04.10.2026)”); Personal Standard 100 MB, Personal Premium 1 GB, Professional 2 GB, Business 4 GB, Ultra AI 2 GB; **jeden licznik miejsca** — metryka `storage.bytes` (rozdział „Jeden licznik przestrzeni” w `docs/adr/0004-shared-data-and-sync.md`) ze składowymi `cloud` (pliki, zdjęcia, PDF Wallet), `mail` (w planach płatnych) i `agent_files`; w Free PDF Wallet liczy osobna metryka `wallet.files_bytes` (10 MB); Cloud mierzy i raportuje składową `cloud` i egzekwuje limit kwotą Nextclouda (rozdział „Jeden licznik przestrzeni — składowa `cloud`”) |
| Dostęp z urządzeń | WebDAV (Nexus One, aplikacje Nextcloud na komputerze i telefonie) — według uprawnienia `cloud.desktop_sync` (w Free „tak”, do potwierdzenia właściciela — sprawa o cechach Free w `docs/architecture/billing.md`, część U) |
| Ochrona | skan antywirusowy każdego zapisu z każdej drogi, izolacja kont, limity rozmiaru (`cloud.file_max_bytes`) |

Nexus Cloud nie zawiera AI. Wszystko, co dziś łączy chmurę z agentem (`POST /api/cloud/do-rozmowy`, narzędzia `cloud_browse`, `cloud_import`, `cloud_save` w `backend/nexus/tools/cloud.py`), przechodzi do warstwy Premium jako punkty rozszerzeń (rozdział „Punkty rozszerzeń Premium”) i narzędzia `nexus-agent` (`docs/architecture/agent-nexus.md`).

Miejsce w ekosystemie: Cloud jest magazynem prawdy plików i zdjęć (rozdział „Mapa” w `docs/adr/0004-shared-data-and-sync.md`, część „Magazyny prawdy”), mierzy składową `cloud` jednego licznika przestrzeni prowadzonego przez `nexus-billing` i egzekwuje limit kwotą Nextclouda (rozdział „Egzekwowanie” w `docs/adr/0004-shared-data-and-sync.md`). Korzystają z niego: Nexus Photos (oryginały zdjęć), Nexus One (panel plików, zapis pobrań, szyfrowana kopia profilu — ADR-0040 Nexus One), Nexus Mail (eksport skrzynki do Cloud), Nexus Wallet (PDF biletów w `/Wallet/`, zapis trasą usługową — rozdział „Zapis PDF biletów Wallet”), Nexus Chat (kopie załączników zapisane przez odbiorcę w `/Nexus Chat/Zapisane/` — rozdział „Załączniki czatu”), Nexus Search (dokumenty indeksu, `docs/architecture/search.md`), Nexus Home (rozbicie przestrzeni na stronie `/home/storage` z `GET /api/cloud/v1/quota`), w Premium Agent Nexus i Nexus Memory.

## 2. Inwentarz stanu wyjściowego

### 2.1 Nexus AI — co dziś działa

| Element | Ścieżka | Fakty (odczyt kodu) |
|---|---|---|
| API modułu Cloud | `backend/nexus/api/modules/cloud.py` (867 wierszy) | prefiks `/api/cloud`, zależności `oidc_zakres("nexus.cloud.write")`, `require_session`, `wymagaj_uslugi`; trasy po polsku: `/lista`, `/info`, `/miejsce`, `/szukaj`, `/ulubione`, `/download`, `/zip`, `/miniatura`, `/folder`, `/zmien-nazwe`, `/przenies`, `/usun`, `/kosz`, `/kosz/przywroc`, `/wersje`, `/wersje/pobierz`, `/wersje/przywroc`, `/udostepnienia` (GET, POST, PATCH, DELETE), `/plik` (PUT z `If-Match` i wykrywaniem konfliktu 412), `/przesylanie` (start, kawałek, zakończ, anuluj; `MAX_CHUNK_BYTES` = 100 MB), `/do-rozmowy` (import do rozmowy agenta), `/synchronizacja` (adres serwera, kod QR, linki do aplikacji Nextcloud) |
| Klient Nextcloud | `backend/nexus/cloud_service.py` (703 wiersze), klasa `CloudService` | WebDAV (`PROPFIND`, `SEARCH`, `REPORT` ulubionych, `MKCOL`, `MOVE`, `COPY`, `DELETE`), kosz i wersje przez DAV, udostępnienia przez OCS, podgląd `index.php/core/preview`, przesyłanie kawałkami Nextcloud chunking v2 (`upload_start`, `upload_chunk`, `upload_finish`, `upload_abort`); XML przez `defusedxml` |
| Konta Nextcloud klientów | `backend/nexus/chmura_konta.py` (426 wierszy) | dwa tryby: **konto techniczne** `admin` z folderami `/Konta/<owner>` (rozdział tylko ścieżką) albo **własne konto** `nexus-<owner.hex>` dla planów z `synchronizacja=True`; zakładanie przez `occ user:add` (`occ_uslugi` — `deploy/chmura/occ.sh`), hasło w pliku 0600 w `Settings.chmura_konta_dir`, limit przez `occ user:setting <uid> files quota "<n> MB"`, przeniesienie plików i kalendarzy z konta technicznego (`przenies_pliki`, `przenies_kalendarze`), `uzgodnij_limit_po_zmianie_planu` po zdarzeniu subskrypcji |
| Hasła WebDAV urządzeń | `backend/nexus/oidc/chmura.py`, model `OidcHasloChmury` (`backend/nexus/models/oidc.py`, tabela `oidc_hasla_chmury`), trasa `POST /api/nexus-one/chmura/dostep` (`backend/nexus/api/modules/nexus_one.py`) | hasło aplikacji z `occ user:auth-tokens:add` na urządzenie Nexus One; cofanie przy unieważnieniu rodziny tokenów, usunięciu konta i co godzinę (`cofnij_oznaczone`) |
| Limity planu | `backend/nexus/platnosci/uprawnienia.py` (`Limity.przestrzen_mb`, `Limity.synchronizacja`), `backend/nexus/platnosci/plany.py` | przestrzeń i synchronizacja zaszyte w katalogu planów (`przestrzen_mb=1_024`/`2_048`, `probny_przestrzen_mb=100`); wersje i synchronizacja jako funkcje planów płatnych |
| Jeden licznik w zalążku | `backend/nexus/api/files.py` (`zajete_miejsce`, wiersze 81–96, blokada `_blokada_przestrzeni` 99–106) | suma `StoredFile.size` + `Skrzynka.uzyte_bajty`; blokada działa tylko w jednym procesie — model z rozdziału „Jeden licznik przestrzeni” w `docs/adr/0004-shared-data-and-sync.md` zastępuje ją rezerwacjami |
| Usuwanie konta | `backend/nexus/usuwanie_konta.py` | kroki „hasła chmury Nexus One” i „chmura” (`_usun_chmure`) po transakcji bazodanowej (naprawa z audytu 06) |
| Wdrożenie Nextcloud | `deploy/chmura/` (`README.md`, `Caddyfile.szablon`, `php.szablon/nextcloud.ini.szablon`, `konfiguracja.sh`, `occ.sh`, `przedsionek.sh`, `sprawdz-sso-sekret.sh`, `sso-sekret.caddy`) | Nextcloud 34 na FrankenPHP (`<katalog usług>/frankenphp`), produkcja `127.0.0.1:<port>` (`cloud.danaco-nexus.pl`), przedsionek `127.0.0.1:<port>` (`test.danaco-nexus.pl/chmura/`); PostgreSQL 5436 (bazy `nextcloud`, `nextcloud_test`); Valkey baza 1 na produkcji; `skeletondirectory` puste |
| Jednostki | `deploy/systemd/szablony/chmura.szablon`, `danaco-nexus-chmura-cron.{service,timer}.szablon`, wersje `-przedsionek` | stan 2026-10-03: `chmura` i `chmura-test` aktywne; cron co 5 min (produkcja) i 15 min (przedsionek) |
| Interfejs | `frontend/src/modules/cloud/` (`CloudPage.tsx`, `ListaChmury.tsx`, `PodgladChmury.tsx`, `EdycjaObrazuChmury.tsx`, `SyncPanel.tsx`, `dialogs.tsx`, `api.ts`, `index.tsx`; 2334 wiersze) + testy `__tests__/` (`CloudPage.test.tsx`, `EdycjaObrazuChmury.test.ts`, `kontener.test.ts`, `udostepnianie.test.tsx`) | React PWA; edycja PNG/JPEG z zapisem `PUT /api/cloud/plik` z `If-Match` |
| Testy zaplecza | `backend/tests/test_cloud.py`, `test_chmura_konta.py`, `test_chmura_klient.py`, `test_biuro_cloud.py` | podstawa testów kontraktowych nowego API |

Stan danych w katalogu użytkowników produkcji Nexusa 1.0 (odczyt 2026-10-03):

| Katalog | Stan |
|---|---|
| `chmura/` (dane Nextcloud produkcji) | 72 MB; jedno konto `admin` (pliki przykładowe Nextcloud, `Documents`, `Photos`, `Kopie zapasowe`) |
| `chmura/admin/files/Konta` | pusty — żaden klient nie ma plików w trybie konta technicznego |
| `chmura-konta/` | pusty — żaden klient nie ma własnego konta Nextcloud `nexus-<id>` |

Wniosek: przejście na model „jedno konto Nextcloud na użytkownika” nie wymaga przenoszenia plików klientów; dotyczy wyłącznie konta właściciela (`admin`) i danych testowych przedsionka.

Aplikacje Nextcloud obecne w instalacji produkcji (`produkcja/dane/nextcloud/nextcloud/apps`): między innymi `files_versions`, `files_trashbin`, `files_sharing`, `photos`, `user_saml`, `webhook_listeners`, `oauth2`, `files_external`, `user_ldap`, `federation`, `federatedfilesharing`, `encryption`, `app_api`, `twofactor_totp`, `bruteforcesettings`, `theming`. Brak `files_antivirus`, `user_oidc`, `memories`, `recognize`. Aplikacja `webhook_listeners` jest w paczce Nextcloud 34, ale nie jest włączona (`deploy/chmura/konfiguracja.sh` włącza tylko `user_saml`; fakt potwierdzony też w rozdziale „Stan wyjściowy (fakty z kodu)” w `docs/adr/0004-shared-data-and-sync.md`).

Usługi serwera istotne dla Cloud: `clamav-daemon` aktywny (gniazdo `<gniazdo ClamAV>`, `MaxFileSize 25M`, `StreamMaxLength 25M`, `/etc/clamav/clamd.conf`), współdzielony z `clamav-milter` poczty.

### 2.2 Nexus One — wzorce z `nexus-one-1/nexus-cloud` i decyzje

`nexus-cloud` (NestJS 12 na Fastify, PostgreSQL przez Drizzle, magazyn S3, `service/src/{files,shares,scanning,storage,plans,backups,avatars}`) jest wycofany decyzją ADR-0042 Nexus One. Ocena wzorców:

| Wzorzec | Gdzie w `nexus-cloud` | Fakt | Decyzja | Uzasadnienie |
|---|---|---|---|---|
| Przesyłanie wznawialne („tus”) | `service/src/files/uploads.service.ts`, ADR-0024 | **To nie jest protokół tus.** Usługa ma własny protokół części: `POST /v1/uploads`, `PUT /v1/uploads/:id/parts/:n`, `GET /v1/uploads/:id` (stan części), `POST …/complete`; części 8 MiB na S3 multipart, stan w PostgreSQL | **Odrzucić serwer tus i własny magazyn części. Przyjąć kształt API ze stanem części (`GET` z listą przyjętych kawałków) jako usługę pośrednią w `nexus-cloud` nad Nextcloud chunking v2.** | Nextcloud chunking v2 już działa w `cloud_service.py` (`/remote.php/dav/uploads/<uid>/<id>`) i obejmuje kwotę, wersje i skan. Brakuje tylko odczytu przyjętych kawałków do wznowienia — daje go `PROPFIND` na katalogu przesyłania. Protokół tus wymagałby drugiego magazynu tymczasowego poza kwotą Nextcloud i osobnej biblioteki klienckiej. |
| Wersje plików | `service/src/files/versions.service.ts`, tabela `file_versions`, retencja z `GET /v1/plans` (`fileVersionsRetentionDays`) | licznik miejsca obejmuje wszystkie wersje | **Odrzucić implementację. Przyjąć zasadę „retencja z konfiguracji, nie z kodu” i przenieść ją do Nextcloud** (`files_versions`, `versions_retention_obligation`). | Nextcloud wersjonuje zapisy z każdej drogi (WebDAV, klienci synchronizacji, API). Retencja `versions_retention_obligation` jest globalna dla instancji; dostępność wersji w interfejsie i API zależy od uprawnienia `cloud.versions` (`nexus-billing`), a nie od kodu. |
| Skan antywirusowy ClamAV | `service/src/scanning/clamav.ts`, ADR-0024 (`zINSTREAM` w tym samym przebiegu co SHA-256, fail-closed, 503 przy niedostępnym skanerze) | skan tylko dla plików przechodzących przez usługę | **Przyjąć zasadę fail-closed. Przenieść do Nextcloud jako aplikację `files_antivirus` w trybie gniazda demona** (`<gniazdo ClamAV>`); trasy usługowe (rozdział „API REST `/api/cloud/v1/` (token użytkownika)”) dodatkowo skanują strumień `zINSTREAM` przed zapisem. | Skan w usłudze pośredniej pomijałby zapisy WebDAV z Nexus One i aplikacji Nextcloud. `files_antivirus` skanuje każdy zapis do magazynu plików. Demon ClamAV już działa na serwerze. Fail-closed weryfikuje krok „Skan antywirusowy”; gdy ustawienie aplikacji tego nie zapewnia, blokadę zapisu przy niedziałającym demonie realizuje kontrola gotowości `nexus-cloud` (`/health/ready` = 503, trasy zapisu 503 `usluga-niedostepna`). |
| Szyfrowanie w spoczynku SSE-S3 | `service/src/storage/object-storage.ts`, ADR-0024 | wymaga magazynu S3 | **Odrzucić.** Moduł `encryption` Nextcloud pozostaje wyłączony. | Brak S3 w ekosystemie; szyfrowanie po stronie serwera Nextcloud zwiększa rozmiar plików (narzut liczony do miejsca planu) i psuje podglądy; ochrona nośników należy do `platforma` (szyfrowanie dysku), a dane wrażliwe Nexus One (kopia profilu) są szyfrowane po stronie przeglądarki już dziś (ADR-0040). |
| Linki udostępniania (token 192 bity jako SHA-256, hasło Argon2id, wygaśnięcie) | `service/src/shares/shares.service.ts` | — | **Odrzucić implementację dla Cloud, przyjąć wymagania jako konfigurację Nextcloud:** obowiązkowa data wygaśnięcia z wartością domyślną, hasło opcjonalne, ochrona przed odgadywaniem (`bruteforcesettings`). Dla Photos — przyjąć wzorzec w kodzie `nexus-photos` (`docs/architecture/photos.md`, rozdział „Zależności”). | Linki publiczne Nextcloud działają i są używane (`create_share` w `cloud_service.py`); podwójny system linków plików byłby sprzeczny z jednym magazynem prawdy. Photos potrzebuje linków do albumów i renderowania bez lokalizacji, czego Nextcloud nie daje. |
| Kopie profilu przeglądarki | `service/src/backups/` | — | **Odrzucić API kopii.** Kopia profilu Nexus One pozostaje plikiem w Cloud użytkownika na WebDAV (ADR-0040), z retencją po stronie przeglądarki. | Jeden magazyn plików; odpowiedź na wymaganie `docs/architecture/one.md` — rozdział „Kopia profilu Nexus One” w tym dokumencie. |
| Awatary kont | `service/src/avatars/` | API wewnętrzne dla Nexus Account | **Odrzucić — należy do `tozsamosc`/`home`** (profil Nexus Home, krok „Profil” w plan wykonawczy `home` (poza repozytorium)). | Awatar jest atrybutem tożsamości, nie pliku użytkownika. |
| Licznik zajętości w transakcji z wersją | ADR-0024 | — | **Przyjąć zasadę jednego licznika, implementacji nie przenosić**: licznikiem jest metryka `storage.bytes` w `nexus-billing` (decyzja „Jeden licznik przestrzeni” w `docs/adr/0004-shared-data-and-sync.md`, krok „Rezerwacje limitów i liczniki”); `nexus-cloud` raportuje składową `cloud` z pomiarem znakowanym czasem (`measured_at`, starszy pomiar — 409 `konflikt`). | Jedno źródło wartości; kwota dynamiczna Nextclouda i rezerwacje `nexus-billing` zastępują blokadę jednoprocesową z `api/files.py`. |
| Problem+json, OpenAPI, typowany klient | `service/src/common/problem.ts`, `packages/api-client` | — | **Przyjąć** (RFC 9457 według rozstrzygnięcia „Błędy HTTP” — typy z katalogu `nexus-platform/contracts/problemy.json`; klient TS `@nexus/cloud-api-client` generowany z OpenAPI FastAPI, `meta/openapi.json` w artefakcie). | Wspólny kontrakt dla `nexus-photos`, `nexus-one`, `nexus-home`. |

## 3. Repozytorium `nexus-cloud` i moduły

### 3.1 Drzewo katalogów

```
nexus-cloud/
├── README.md
├── extensions/premium.json              # deklaracja punktów rozszerzeń (format z załącznika „Punkty rozszerzeń Premium” w docs/architecture/overview.md)
├── apps/nextcloud/                         # instancja Nextcloud (z nexus-ai/deploy/chmura)
│   ├── Caddyfile.szablon              # FrankenPHP
│   ├── php/nextcloud.ini.szablon
│   ├── configure.sh                   # z konfiguracja.sh: baza, instalacja, ustawienia systemowe, aplikacje
│   ├── occ.sh                         # occ z uprawnieniami usługi
│   ├── apps-enabled.txt               # wykaz aplikacji włączonych; pozostałe wyłączane przez configure.sh
│   ├── przedsionek.sh                 # z deploy/chmura/przedsionek.sh: instancja przedsionka
│   └── checks/                        # testy instancji (OIDC, antywirus, kwota, aplikacje wyłączone, izolacja przedsionka)
├── apps/api/                           # usługa API /api/cloud/v1 (Python 3.12, FastAPI, szkielet z rozdziału „Wymagania dla usług Premium jako dostawców działań” w `docs/adr/0004-shared-data-and-sync.md`)
│   ├── pyproject.toml, uv.lock
│   ├── src/nexus_cloud/
│   │   ├── app.py                     # aplikacja FastAPI: port API 9290 (/api/cloud/v1/*, /health/*),
│   │   │                              # port wewnętrzny 9291 (/api/cloud/v1/internal/*, /metrics)
│   │   ├── settings.py                # zmienne środowiskowe walidowane przy starcie (`docs/adr/0004-shared-data-and-sync.md` S14)
│   │   ├── auth.py                    # tokeny JWKS nexus-identity (nexus-identity-client), zakresy, klienci usługowi
│   │   ├── api/                       # files.py, uploads.py, trash.py, versions.py, shares.py, favorites.py, quota.py,
│   │   │                              # devices.py, search_documents.py, premium_extension_events.py
│   │   ├── internal/                  # service_files.py, accounts.py, nextcloud_events.py, account_deletions.py, reconcile.py
│   │   ├── nextcloud/                 # webdav.py (z cloud_service.py), ocs.py, provisioning_api.py, previews.py, occ.py
│   │   ├── accounts/                  # provisioning.py (z chmura_konta.py), credentials.py (z oidc/chmura.py)
│   │   ├── storage/                   # składowa cloud licznika nexus-billing (rozdział „Jeden licznik przestrzeni” w `docs/adr/0004-shared-data-and-sync.md`): measurement.py (PROPFIND),
│   │   │                              # reporting.py (report_usage), allowance.py (kwota dynamiczna), breakdown.py (used_by_source)
│   │   ├── scanning/                  # clamd.py (zINSTREAM dla tras usługowych), incidents.py
│   │   ├── events/                    # bridge.py (webhooki Nextcloud → event_outbox), consumers.py (grupy cloud.events, cloud.storage)
│   │   ├── lifecycle/                 # deletion.py (konsument `identity.account.deleted`, rozdział „Usunięcie” w `docs/adr/0004-shared-data-and-sync.md`), export.py (część cloud, rozdział „Eksport” w `docs/adr/0004-shared-data-and-sync.md`)
│   │   ├── search/                    # documents.py (SearchDocument `docs/architecture/search.md`), signed_content.py (content_url)
│   │   ├── db/                        # models.py, migrations/ (Alembic, tylko dodające)
│   │   └── worker.py                  # przekaźnik outboksu, konsumenci, pomiar i raport składowej cloud, kwota dynamiczna, sprzątanie przesyłań
│   └── tests/                         # jednostkowe, kontraktowe (z backend/tests/test_cloud*.py), conformance `docs/adr/0004-shared-data-and-sync.md`
├── apps/web/                               # moduł interfejsu Cloud (React + Vite, `@nexus/design-react`, slot punktów rozszerzeń z `@nexus/design-shell`)
│   ├── src/                           # z frontend/src/modules/cloud
│   └── e2e/                           # Playwright: przedsionek repozytorium, premium-free-guard.spec.ts (generowany)
├── packages/cloud-api-client/         # @nexus/cloud-api-client (OpenAPI → TS)
└── deploy/
    ├── systemd/                       # szablony jednostek (rozdział „Dane do runbooka”)
    └── caddy/nexus-cloud.caddy        # plik tras składnika (rozdział „Tabela docelowa: 26 składników” w `docs/architecture/platform.md`, część E; krok „Caddy: jedno źródło”)
```

### 3.2 Technologie i uzasadnienie

| Warstwa | Technologia | Uzasadnienie z istniejącego kodu |
|---|---|---|
| Magazyn plików, WebDAV, kosz, wersje, udziały | Nextcloud 34 na FrankenPHP, PostgreSQL (klaster platformy), Valkey | produkcyjne od wdrożenia `deploy/chmura`; obsługa klientów synchronizacji na komputerach i telefonach |
| Usługa API i składowa licznika | Python 3.12, FastAPI, `httpx`, `defusedxml`, SQLAlchemy 2 + Alembic, `segno` (QR), `nexus-events` (rozdział „Biblioteka szyny” w `docs/adr/0004-shared-data-and-sync.md`), `nexus-entitlements` (krok „Biblioteka nexus-entitlements”: migawka uprawnień, `report_usage`), `nexus-identity-client` (krok „Pakiety klienckie nexus-identity-client (Python) i @nexus/identity-client (TS)”), `nexus-app-contract` (zdrowie, cykl życia konta, strażnik wyjścia) | ten sam stos co `cloud.py`, `cloud_service.py`, `chmura_konta.py` — przeniesienie bez przepisywania logiki WebDAV i OCS; wybór stosu należy do aplikacji (rozdział „Kontrakt aplikacji Free” w `docs/adr/0004-shared-data-and-sync.md`): zostaje Python |
| Interfejs | React + Vite, `@nexus/design-react` i `@nexus/design-shell` (kroki „@nexus/design-styles + @nexus/design-react”, „@nexus/design-shell”; komponent slotu punktów rozszerzeń z `@nexus/design-shell`), osadzenie w powłoce Nexus Home | przeniesienie `frontend/src/modules/cloud` |
| Skan | ClamAV (`clamav-daemon`) przez `files_antivirus` i `zINSTREAM` w trasach usługowych | demon działa na serwerze |
| Zdarzenia | `webhook_listeners` Nextcloud — most w `nexus-cloud` (`events/bridge.py`) — `event_outbox` — Valkey Streams `nexus:events:cloud` (rozdział „Źródła zdarzeń z magazynów, które nie publikują same” w `docs/adr/0004-shared-data-and-sync.md`, krok „Źródło Nextclouda”) | aplikacja obecna w paczce; obejmuje zapisy z każdej drogi |

### 3.3 Moduły

| Moduł | Odpowiedzialność |
|---|---|
| Instancja Nextcloud (`nextcloud/`) | instalacja i konfiguracja idempotentna (`configure.sh`), wykaz aplikacji włączonych: `files`, `dav`, `files_sharing`, `files_trashbin`, `files_versions`, `files_antivirus`, `user_oidc`, `webhook_listeners`, `bruteforcesettings`, `theming`, `provisioning_api`, `files_downloadlimit`, `viewer`, `text`; wyłączone: `photos` (`docs/architecture/photos.md`, rozdział „Decyzja: Nextcloud Photos / Memories czy własny interfejs”), `files_external`, `user_ldap`, `federation`, `federatedfilesharing`, `sharebymail`, `encryption`, `app_api`, `appstore`, `dashboard`, `weather_status`, `survey_client`, `firstrunwizard`, `recommendations`, `user_saml` (po przejściu na OIDC) |
| Zakładanie kont (`accounts/provisioning.py`) | jedno konto Nextcloud na użytkownika, `uid` = `sub` tokenu Nexus Home; zakładanie po zdarzeniu `identity.account.created` (grupa `cloud.events`) i leniwie przy pierwszym żądaniu API z zakresem `nexus.cloud.write`; publikacja `cloud.account.provisioned`; logowanie interaktywne do Nextcloud (Login Flow v2) przez `user_oidc` z klientem `nexus-cloud-web` (rozdział „Interfejsy” w `docs/architecture/identity.md`); brak konta technicznego z folderami `/Konta/<owner>` |
| Składowa `cloud` licznika (`storage/`) | licznik prowadzi `nexus-billing` (decyzja „Jeden licznik przestrzeni” w `docs/adr/0004-shared-data-and-sync.md`, krok „Rezerwacje limitów i liczniki”); moduł mierzy zajętość konta Nextcloud, raportuje składową `cloud` (`PUT /api/billing/v1/internal/entitlements/{sub}/usage/storage.bytes`), ustawia kwotę dynamiczną Nextclouda po `billing.entitlements.changed` i `billing.usage.changed` (grupa `cloud.storage`), liczy rozbicie `used_by_source` dla `GET /api/cloud/v1/quota`; tabela `storage_usage_reports`; szczegóły w rozdziale „Jeden licznik przestrzeni — składowa `cloud`” |
| API `/api/cloud/v1/` (`api/`) | pliki, foldery, przesyłanie, kosz, wersje, udostępnianie, ulubione, wyszukiwanie po nazwie, miniatury, stan przestrzeni (`/quota`), poświadczenia WebDAV urządzeń, trasa zdarzeń lejka Premium (`/premium-extension-events`) |
| Trasy usługowe (`internal/service_files.py`) | zapis, odczyt, metadane, listowanie, foldery i usunięcie pliku w imieniu użytkownika tokenem usługowym dla Mail, Wallet, Chat, Photos — na porcie wewnętrznym, z odrzuceniem z góry przy braku miejsca i skanem (rozdział „Trasy usługowe i wewnętrzne (token usługowy, port wewnętrzny)”) |
| WebDAV | Nextcloud `remote.php/dav/files/<uid>/` z hasłem aplikacji urządzenia (Nexus One, aplikacje Nextcloud); bez proxy przez usługę API |
| Przesyłanie wznawialne (`api/uploads.py`) | warstwa nad Nextcloud chunking v2: start, kawałek, stan przyjętych kawałków, zakończenie, anulowanie; metadane sesji w `upload_sessions` do sprzątania |
| Skan antywirusowy (`scanning/`) | `files_antivirus` (tryb `daemon socket`), akcja dla zainfekowanych: usunięcie i wpis w `scan_incidents`; `zINSTREAM` przed zapisem w trasach usługowych; zdarzenie `cloud.file.quarantined` |
| Most i zdarzenia (`events/`) | odbiór webhooków Nextcloud (`POST /api/cloud/v1/internal/nextcloud-events`, sekret z pliku 0600), mapowanie na typy z rejestru z rozdziału „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)” w `docs/adr/0004-shared-data-and-sync.md`, zapis do `event_outbox` (DDL: załącznik „Koperta zdarzeń i publikacja” w `docs/architecture/overview.md`), przekaźnik do `nexus:events:cloud`; zapis i usunięcie pliku oznaczają konto do pomiaru składowej `cloud` (bez konsumowania własnego strumienia); konsumenci grup `cloud.events` i `cloud.storage` z `processed_events` |
| Cykl życia konta (`lifecycle/`) | usuwanie jako konsument `identity.account.deleted` (grupa `cloud.events`, rozstrzygnięcie „Usunięcie konta”) i eksport po `identity.account.export_requested` (rozstrzygnięcie „Eksport danych”) — rozdział „Usuwanie konta i eksport” |
| Dokumenty dla indeksu Search (`search/`) | `GET /api/cloud/v1/internal/search-documents…` według kontraktu z rozdziału „Kontrakt aplikacji źródłowej” w `docs/architecture/search.md` z podpisanym `content_url` i filtrem `path_prefix` (rozdział „Dokumenty dla indeksu Search”) |
| Punkty rozszerzeń (`extensions/premium.json`, `api/premium_extension_events.py`) | deklaracja w formacie z załącznika „Punkty rozszerzeń Premium” w `docs/architecture/overview.md`, trasa `POST /api/cloud/v1/premium-extension-events`, zdarzenia lejka `cloud.premium_extension.viewed` / `.activated` (rozdział „Punkty rozszerzeń Premium”) |

### 3.4 Szkielet usługi (kontrakt z rozdziału „Wymagania dla usług Premium jako dostawców działań” w `docs/adr/0004-shared-data-and-sync.md`)

| Wymóg `docs/adr/0004-shared-data-and-sync.md` | Rozwiązanie w `nexus-cloud` |
|---|---|
| tokeny i plan | `nexus-identity-client` (krok „Pakiety klienckie nexus-identity-client (Python) i @nexus/identity-client (TS)”): ES256, JWKS, `aud` = `nexus-cloud`; `sub`, `nexus_plan`, `nexus_active`, zakresy; brak zakresu — 403 `brak-uprawnien`; uprawnienie niedostępne w planie — 402 `wymagany-premium` |
| błędy | wyłącznie `application/problem+json` z katalogu `nexus-platform/contracts/problemy.json` (`danaco-nexus.pl/problemy/<kod>`, `request_id`); 429 `limit-planu`; typy Cloud z katalogu: `za-duze` (413), `walidacja` (422, `code` = `malware_detected`), `konflikt` (409, wygasła sesja przesyłania), `usluga-niedostepna` (503), `nie-znaleziono` (404, także plik w koszu); osobne typy — decyzja właściciela O-08 |
| kursory | `limit` ≤ 200, `cursor` podpisany HMAC; dla folderów Nextcloud kursor = (`name`, `fileid`) |
| współbieżność | `ETag` = etag Nextcloud; `If-Match` na `PUT /files/content`, `PATCH /files`, `POST /files/delete` — 412 `warunek-niespelniony` |
| zdrowie (rozstrzygnięcie „Kontrola stanu i metryki”) | **`GET /health/live`** (proces żyje, bez zależności) i **`GET /health/ready?rodzaj=lekka|ciezka`** na porcie usługi 9290, Caddy nie wystawia `/health/*` (rozdział „Kontrakt gotowości i kontrole `doctor`” w `docs/architecture/platform.md`, część E), odpowiedź `{skladnik, wersja, kontrole: [{nazwa, ok, ostrzezenie, szczegoly}]}`; kontrole: PostgreSQL `nexus_cloud`, Nextcloud `status.php` — `installed:true, maintenance:false`, JWKS, Valkey szyny, gniazdo `clamd` (`PING`), opóźnienie grup `cloud.events` i `cloud.storage` (> 300 s ostrzeżenie, > 1800 s `ok=false`), wiek `event_outbox` (> 30 min `ok=false`), wpisy w strumieniach martwych (ostrzeżenie); `rodzaj=ciezka` dodatkowo zapis i odczyt pliku próbnego w koncie technicznym przedsionka; `doctor` (krok „doctor/”) i test dymny potoku czytają `ready?rodzaj=lekka` |
| metryki | `/metrics` na porcie wewnętrznym 9291, nie na porcie API; metryki szyny, `nexus_cloud_usage_reports_total{result}`, `nexus_cloud_scan_total{result}`, `nexus_cloud_quota_apply_seconds` |
| korelacja | `X-Request-Id` — `request_id` w kopercie zdarzenia, `traceparent` przenoszony |
| S10–S13 | biblioteka szyny (krok „events-python”); konsument `identity.account.deleted` (grupa `cloud.events`) i konsument `identity.account.export_requested` z `delete_user_data`/`export_user_data` (kroki „Usunięcie”, „Eksport” w `docs/adr/0004-shared-data-and-sync.md`); składowa licznika przez `report_usage` z `nexus-entitlements`, obsługa 429 `limit-planu`; trasa `premium-extension-events` i strażnik wyjścia `DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD` (krok „Strażnik wyjścia HTTP (warstwa 5)”) |
| sekrety | `*_FILE` z `$CREDENTIALS_DIRECTORY` (`LoadCredential`, krok „Sekrety”) |
| S15 OpenAPI | `meta/openapi.json` w artefakcie, klient `@nexus/cloud-api-client` |

## 4. Jeden licznik przestrzeni — składowa `cloud` (licznik: `nexus-billing`, decyzja „Jeden licznik przestrzeni” w `docs/adr/0004-shared-data-and-sync.md`)

### 4.1 Podział pracy

| Sprawa | Rozstrzygnięcie |
|---|---|
| Magazyn licznika | `nexus-billing`: `usage_counters(sub, metric, component)`, metryka `storage.bytes`, rezerwacje, progi 80/100% (rozdział „Liczniki zużycia” w `docs/architecture/billing.md`, część U, krok „Rezerwacje limitów i liczniki”; rozdział „Model” w `docs/adr/0004-shared-data-and-sync.md` i decyzja „Koperta zdarzeń”). W `nexus-cloud` nie ma tabel licznika, rezerwacji ani progów |
| Składowe `storage.bytes` (rozdział „Model” w `docs/adr/0004-shared-data-and-sync.md`) | `cloud` (raportuje `nexus-cloud`), `mail` (raportuje `nexus-mail`, decyzja „Jeden licznik przestrzeni” w `docs/adr/0004-shared-data-and-sync.md` = decyzja „kto mierzy pocztę”), `agent_files` (raportuje `nexus-agent`). Bez składowej `chat` (rozdział „Mapa” w `docs/adr/0004-shared-data-and-sync.md` = decyzja „załączniki czatu”) i bez składowej Photos (oryginały są plikami Cloud) |
| Rola `nexus-cloud` | (1) pomiar i raport składowej `cloud`; (2) kwota dynamiczna Nextclouda (decyzja „Jeden licznik przestrzeni” w `docs/adr/0004-shared-data-and-sync.md`); (3) `GET /api/cloud/v1/quota` — przydział Cloud i rozbicie na Pliki, Zdjęcia, Czat, Wallet, kosz, wersje |
| Krok „Licznik” | zostaje w `docs/adr/0004-shared-data-and-sync.md` (3 osd: specyfikacja składowych, test przekrojowy `conformance/storage`); wykonanie po stronie Cloud: kroki „Składowa cloud licznika”, „Kwota dynamiczna Nextclouda” (5,5 osd) |
| Styk z `platnosci` | `nexus-cloud` wysyła wyłącznie składową `cloud` metryki `storage.bytes` (decyzja „`nexus-cloud` raportuje wyłącznie składową `cloud`”); Nexus Home czyta sumę i składowe z `GET /api/billing/v1/entitlements/me/usage` (rozdział „Trasy dla konta (token użytkownika, odbiorca `nexus-billing`)” w `docs/architecture/billing.md`, część U), rozbicie składowej `cloud` — z `GET /api/cloud/v1/quota` |

### 4.2 Pomiar i raport składowej `cloud`

| Element | Zasada |
|---|---|
| Pomiar | WebDAV `PROPFIND` `quota-used-bytes` konta (`cloud_service.py::quota`) |
| Wyzwalacze | zapis, usunięcie, przywrócenie i opróżnienie kosza zgłoszone przez most webhooków (`events/bridge.py`) oznaczają konto (`storage_usage_reports.pending_since`); pomiar po 30 s opóźnienia zbiorczego na konto; uzgodnienie wszystkich kont aktywnych w ostatniej dobie co 15 min (rozdział „Model” w `docs/adr/0004-shared-data-and-sync.md`) |
| Raport | `PUT /api/billing/v1/internal/entitlements/{sub}/usage/storage.bytes` `{"component": "cloud", "value": <bajty>, "measured_at": "<RFC 3339>"}` przez `report_usage` z `nexus-entitlements` (krok „Biblioteka nexus-entitlements”), token `client_credentials` klienta `nexus-cloud-service`, zakres `nexus.billing.internal`; wysyłany, gdy zmiana ≥ 1 MB względem ostatniego raportu albo przy uzgodnieniu; 409 `konflikt` (pomiar starszy niż zapisany) — pominięcie bez ponawiania; `nexus-billing` niedostępny — `pending_since` zostaje, ponowienie z wykładniczym odstępem 30 s–15 min |
| Rozbicie `used_by_source` | `PROPFIND` głębokości 0 z `oc:size` folderów `/Zdjęcia`, `/Nexus Chat`, `/Wallet`, `/Nexus Mail`, `/Kopie zapasowe/Nexus One` oraz kolekcji `trashbin` i `versions`; `files` = `quota-used-bytes` − pozostałe pozycje wliczone do `quota-used-bytes`; wynik w `storage_usage_reports.breakdown` (jsonb), bez raportu do `nexus-billing` (rozbicie informacyjne) |
| Foldery źródłowe zdjęć spoza `/Zdjęcia` | liczone jako `files` (rozbicie dotyczy wyłącznie folderu domyślnego) |

NIEZNANE — do sprawdzenia w kroku „Kwota dynamiczna Nextclouda”: czy `quota-used-bytes` Nextcloud 34 obejmuje kosz i wersje (rozdział „Model” w `docs/adr/0004-shared-data-and-sync.md` przyjmuje „poza `quota-used-bytes`” jako założenie). Warianty: (A) nie obejmuje — kosz i wersje poza składową `cloud`, Nextcloud sam ogranicza je do 50% wolnego miejsca konta, `used_by_source.trash` i `.versions` informacyjnie; (B) obejmuje — w składowej `cloud`. Rekomendacja: przyjąć wynik pomiaru bez zmiany kodu; wynik zapisany w `README.md` repozytorium i przekazany do rozdziału „Model” w `docs/adr/0004-shared-data-and-sync.md`.

### 4.3 Kwota Nextclouda i egzekwowanie (rozdział „Egzekwowanie” w `docs/adr/0004-shared-data-and-sync.md`, decyzja „Nazwę typu ustala nadawca”)

| Element | Zasada |
|---|---|
| Limit | `storage.bytes` z migawki `GET /api/billing/v1/entitlements/{sub}` (krok „API uprawnień”, zakres `nexus.billing.internal`) przez `nexus-entitlements`; w kodzie brak stałych limitów (sprawdzane w kontroli jakości: `rg -n "52428800|50 \* 1024" service/src` — 0) |
| Kwota Nextclouda (twarda) | `quota = max(0, limit − Σ składowych innych niż cloud − aktywne rezerwacje storage.bytes)` z pól `usage.storage.bytes.components` i `reserved` migawki; ustawiana przez API provisioning Nextclouda (`PUT /ocs/v1.php/cloud/users/{uid}`, klucz `quota`; rozdział „Egzekwowanie” w `docs/adr/0004-shared-data-and-sync.md` podaje `occ user:setting` — skutek ten sam, API nie wymaga procesu PHP CLI na żądanie); obejmuje WebDAV, klienta desktop i aplikacje Nextcloud |
| Wyzwalacze przeliczenia | grupa `cloud.storage`: `billing.entitlements.changed` (zmiana planu, limitu) i `billing.usage.changed` (`{metric, component, used, limit}`, `docs/architecture/billing.md`, część U, krok „Treść i wyzwalacze billing.entitlements.changed”); nie częściej niż raz na 60 s na konto; uzgodnienie co 15 min dla kont z przeliczeniem starszym niż 15 min |
| Zapisy przez API i trasy usługowe | odrzucenie z góry: deklarowany rozmiar (`size` w `POST /uploads`, `Content-Length` w `PUT /files/content` i w trasie usługowej) > `quota-available-bytes` konta — 429 `limit-planu` bez przyjęcia treści; równoległe strumienie rozstrzyga kwota Nextclouda przy składaniu pliku (507 z Nextclouda przekazany w tej samej postaci). Rezerwacji `nexus-billing` Cloud nie używa — rozdział „Egzekwowanie” w `docs/adr/0004-shared-data-and-sync.md` zastrzega je dla zapisów omijających kwotę magazynu |
| Kwota Stalwarta | bez zmian (rozdział „Egzekwowanie” w `docs/adr/0004-shared-data-and-sync.md`): ustawia Mail |
| Odpowiedź | 413 `za-duze` dla pliku ponad `cloud.file_max_bytes`; 429 `limit-planu` według schematu z rozdziału „Egzekwowanie” w `docs/adr/0004-shared-data-and-sync.md` (`limit_name: "storage.bytes"`, `limit`, `used`, `requested`, `manage_url: "/home/storage"`) |
| Konto przechodzące na Free z plikami albo na plan z mniejszym miejscem (załącznik „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)” w `docs/architecture/overview.md`) | stan `exceeded` w `nexus-billing`: kwota Nextclouda 0 — przesyłanie, kopiowanie, przywracanie z kosza odmawiane; pobieranie, usuwanie, przenoszenie, udostępnianie działają (rozdział „Zachowanie aplikacji przy przekroczeniu” w `docs/adr/0004-shared-data-and-sync.md`); `nexus-cloud` nie usuwa plików samodzielnie; moduł web pokazuje baner z propozycją planu z miejscem |

### 4.4 Model danych składowej (baza `nexus_cloud`)

| Tabela | Kolumny (klucze) | Rola |
|---|---|---|
| `storage_usage_reports` | **`user_id` text PK** FK — `cloud_accounts.sub` (`ON DELETE CASCADE`), `nextcloud_uid` text, `measured_bytes` bigint, `measured_at` timestamptz, `reported_bytes` bigint NULL, `reported_at` timestamptz NULL, `pending_since` timestamptz NULL, `breakdown` jsonb (`files`, `photos`, `chat`, `wallet`, `mail_exports`, `profile_backups`, `trash`, `versions`), `quota_bytes` bigint NULL, `quota_applied_at` timestamptz NULL, `quota_pending_since` timestamptz NULL | ostatni pomiar i raport składowej `cloud` (nazwa z rozdziału „Mapa” w `docs/adr/0004-shared-data-and-sync.md`), ostatnio ustawiona kwota Nextclouda i kolejka przeliczenia |

Migracja Alembic `0006_storage_usage_reports` (tylko dodająca; numery `0003`–`0005` zajęły `upload_sessions`, `audit_log` i `device_webdav_credentials`). Wiersz usuwany przez konsumenta usunięcia konta (rozdział „Usuwanie konta i eksport”).

### 4.5 Stan przestrzeni dla aplikacji — `GET /api/cloud/v1/quota`

| Pole odpowiedzi | Źródło |
|---|---|
| `limit_bytes` | `storage.bytes` z migawki `nexus-billing` |
| `total_used_bytes`, `components` (`cloud`, `mail`, `agent_files`), `state` (`ok`, `warning`, `exceeded`) | migawka `nexus-billing` (stany z rozdziału „Model” w `docs/adr/0004-shared-data-and-sync.md`) |
| `allowance_bytes` | kwota Nextclouda konta (przydział Cloud) |
| `used_bytes` | `quota-used-bytes` konta (składowa `cloud`) |
| `available_bytes` | `max(0, allowance_bytes − used_bytes)` — `quota-available-bytes` Nextclouda |
| `used_by_source` | `storage_usage_reports.breakdown` |
| `measured_at` | czas pomiaru Cloud |

Zakres `nexus.cloud.read` (token użytkownika). Korzystają: Nexus Home (rozbicie na `/home/storage`, rozdział „Egzekwowanie” w `docs/adr/0004-shared-data-and-sync.md`), Photos (przed przesłaniem, `docs/architecture/photos.md`, rozdział „Cel i miejsce w ekosystemie”), moduł web Cloud; klienci usługowi czytają te same pola trasą `GET /api/cloud/v1/internal/users/{sub}/quota` (Wallet — rozdział „Zapis PDF biletów Wallet”). Nexus One czyta stan przestrzeni z `GET /api/billing/v1/entitlements/me/usage` (rozdział „Kopia profilu Nexus One”). Odczyt z pamięci podręcznej Valkey `cloud:quota:<sub>` (TTL 30 s), unieważnianej przy raporcie i przy przeliczeniu kwoty.

### 4.6 Decyzje licznika

| Nr | Sprawa | Decyzja | Odrzucone | Uzasadnienie |
|---|---|---|---|---|
| D-C1 | Kto mierzy pocztę | Nexus Mail raportuje składową `mail` do `nexus-billing` (`docs/architecture/mail.md`, krok „Zdarzenia i trasy dla innych składników”, moduł `usage`) — zgodne z decyzją „Jeden licznik przestrzeni” w `docs/adr/0004-shared-data-and-sync.md` | `nexus-cloud` odpytuje Stalwart | zasada najmniejszych uprawnień: token administracyjny Stalwarta zostaje w `nexus-mail` |
| D-C2 | Załączniki czatu | **poza Cloud**: przekaz `nexus-chat` z terminem 7 dni; w Cloud tylko kopia zapisana przez odbiorcę w `/Nexus Chat/Zapisane/` (miejsce planu odbiorcy) | Nexus Cloud nadawcy (wycofane 04.10.2026) | decyzja właściciela 04.10.2026: przekaz z urządzenia na urządzenie, Free bez miejsca na pliki |
| D-C3 | Komunikat przy pełnej przestrzeni (rozwiązanie „Cennik i lejek”, punkt `cloud.quota.full`) | **to nie jest punkt rozszerzenia Premium**: wyłącznie odpowiedź 429 `limit-planu` (rozdział „Egzekwowanie” w `docs/adr/0004-shared-data-and-sync.md`) i komunikat interfejsu z odnośnikiem „Zarządzaj przestrzenią” — `/home/storage`; treść: „Przestrzeń konta jest pełna. Usuń niepotrzebne pliki albo opróżnij kosz, aby przesłać nowe.” (limit podawany z `limit` problemu); bez odnośnika do oferty Premium i bez hasła „więcej miejsca” | wpis `cloud.quota.full` w rejestrze punktów (`docs/adr/0014-pricing-and-funnel.md`) z komunikatem „Więcej miejsca w Nexus Premium” | format z załącznika „Punkty rozszerzeń Premium” w `docs/architecture/overview.md` wymaga `nexus.agent` w `required_scopes`, a komunikat nie wywołuje Agenta; zlecenie: Premium „nie jest więcej GB”; rozdział „Egzekwowanie” w `docs/adr/0004-shared-data-and-sync.md`: problem bez `upgrade_url`; `cloud.quota.full` nie występuje w rejestrze punktów `docs/adr/0014-pricing-and-funnel.md` |
| D-C11 | Magazyn licznika | `nexus-billing` (decyzja „Jeden licznik przestrzeni” w `docs/adr/0004-shared-data-and-sync.md`); `nexus-cloud` mierzy i raportuje składową `cloud`, ustawia kwotę dynamiczną, wystawia `GET /quota` | moduł `storage_usage` w `nexus-cloud` | jedno źródło liczb w rozdziale „Liczniki zużycia” w `docs/architecture/billing.md`, część U (tabele, rezerwacje, progi już zaprojektowane) |

## 5. Interfejsy

### 5.1 API REST `/api/cloud/v1/` (token użytkownika)

Trasy powłoki w BFF (załącznik „Rejestr aplikacji” w `docs/architecture/overview.md`, rozdział „Interfejsy” w `docs/adr/0008-design-system-and-navigation.md`): `GET /api/cloud/v1/shell/context`, `PATCH /api/cloud/v1/shell/preferences`, `GET /api/cloud/v1/shell/suggest` (podpowiedzi Nexus Search przez `GET /api/search/v1/internal/accounts/{sub}/suggest`), `GET /api/cloud/v1/shell/avatar`, `POST /api/cloud/v1/auth/logout`; pomocniki `nexus-api-contracts` / `@nexus/api-contracts`; klient `nexus-cloud-service` z zakresami `nexus.home.internal` i `nexus.search.internal`; zależność od kroków „Kontekst powłoki i API wewnętrzne powłoki” (w plan wykonawczy `home` (poza repozytorium)) i „@nexus/design-shell”.

Wszystkie trasy: JSON, błędy `application/problem+json`, stronicowanie `cursor`/`limit`, czasy ISO 8601 UTC, identyfikator pliku = `fileid` Nextcloud (liczba), ścieżki względne do korzenia konta. Zakresy według rozstrzygnięcia „Tokeny” (`docs/architecture/overview.md`, załącznik „Tokeny użytkownika i oświadczenia planu”).

| Metoda | Trasa | Opis | Zakres | Źródło (dziś) |
|---|---|---|---|---|
| GET | `/files?path=&cursor=&limit=` | zawartość folderu | `nexus.cloud.read` | `GET /api/cloud/lista` |
| GET | `/files/info?path=` lub `?file_id=` | metadane pliku lub folderu (`etag`, `fileid`, `mime`, `size`, `mtime`) | `nexus.cloud.read` | `/info` |
| GET | `/files/content?path=&inline=&version=` | pobranie strumieniowe, `Range`, `ETag` | `nexus.cloud.read` | `/download`, `/wersje/pobierz` |
| PUT | `/files/content?path=` | zapis pliku jednym żądaniem (≤ rozmiar kawałka), `If-Match` — 412 `warunek-niespelniony` z wersją serwera; `Content-Length` > `quota-available-bytes` — 429 `limit-planu` przed przyjęciem treści | `nexus.cloud.write` | `PUT /plik` |
| POST | `/folders` | nowy folder `{path}` — 201 `{file_id, path}`; istniejący — 409 `konflikt` | `nexus.cloud.write` | `/folder` |
| PATCH | `/files` | zmiana nazwy lub przeniesienie `{path, new_path, overwrite}` | `nexus.cloud.write` | `/zmien-nazwe`, `/przenies` |
| POST | `/files/copy` | kopia `{path, new_path}`; rozmiar > `quota-available-bytes` — 429 `limit-planu` | `nexus.cloud.write` | `CloudService.copy` |
| POST | `/files/delete` | przeniesienie do kosza `{paths[]}` | `nexus.cloud.write` | `/usun` |
| POST | `/files/archive` | paczka ZIP zaznaczonych `{paths[]}` (limity `ZIP_MAX_POZYCJI`, `ZIP_MAX_BAJTOW`) | `nexus.cloud.read` | `/zip` |
| GET | `/files/thumbnail?file_id=&size=` | miniatura (64–1024) z podglądu Nextcloud | `nexus.cloud.read` | `/miniatura` |
| GET | `/search?q=&cursor=` | wyszukiwanie po nazwie w koncie (DAV `SEARCH`) | `nexus.cloud.read` | `/szukaj` |
| GET | `/favorites` | ulubione | `nexus.cloud.read` | `/ulubione` |
| PUT / DELETE | `/favorites/{file_id}` | oznaczenie / zdjęcie ulubionego | `nexus.cloud.write` | `POST /ulubione` |
| POST | `/uploads` | start przesyłania `{path, size, chunk_size}` — 201 `{upload_id, chunk_size, expires_at}`; odrzucenie z góry: 413 `za-duze` (`cloud.file_max_bytes`), 429 `limit-planu` (`size` > `quota-available-bytes`) | `nexus.cloud.write` | `/przesylanie` |
| PUT | `/uploads/{upload_id}/chunks/{n}` | kawałek (numeracja od 1, `Content-Length` obowiązkowy, ≤ 100 MB) | `nexus.cloud.write` | `/przesylanie/{id}/{n}` |
| GET | `/uploads/{upload_id}` | stan: przyjęte kawałki, rozmiar, termin ważności (wznowienie) | `nexus.cloud.write` | nowe (wzorzec `nexus-cloud` `GET /v1/uploads/:id`) |
| POST | `/uploads/{upload_id}/complete` | złożenie pliku `{size, mtime, sha256?}` — 201 `{file_id, path, etag, size_bytes}`; 429 `limit-planu`, gdy kwota Nextclouda odrzuci złożenie (równoległe zapisy); przeterminowana sesja — 409 `konflikt` (`conflict` = `state`) | `nexus.cloud.write` | `/przesylanie/{id}/zakoncz` |
| DELETE | `/uploads/{upload_id}` | anulowanie, usunięcie przyjętych kawałków | `nexus.cloud.write` | `DELETE /przesylanie/{id}` |
| GET | `/trash?cursor=` | zawartość kosza | `nexus.cloud.read` | `/kosz` |
| POST | `/trash/{item_id}/restore` | przywrócenie (429 `limit-planu` w stanie `exceeded`) | `nexus.cloud.write` | `/kosz/przywroc` |
| DELETE | `/trash/{item_id}` | trwałe usunięcie elementu (wpis `audit_log` zgodny z rozwiązaniem „Bezpieczeństwo i RODO ekosystemu Nexus”: `file.deleted_permanently`) | `nexus.cloud.write` | nowe |
| DELETE | `/trash` | opróżnienie kosza (`audit_log`: `trash.emptied`) | `nexus.cloud.write` | nowe |
| GET | `/files/versions?path=` | lista wersji; 402 `wymagany-premium`, gdy `cloud.versions` = nie (decyzja „wersje plików według uprawnienia `cloud.versions`”) | `nexus.cloud.read` | `/wersje` |
| POST | `/files/versions/{version_id}/restore` | przywrócenie wersji `{path}` | `nexus.cloud.write` | `/wersje/przywroc` |
| GET | `/shares?path=` | udziały pliku/folderu (linki i konta) | `nexus.cloud.read` | `GET /udostepnienia` |
| POST | `/shares` | link: `{type: "link", path, permission: read|edit, password?, expires_on, label?}`; konto Nexus (gość): `{type: "user", path, permission: read|edit|admin, recipient_email}` — `path` = folder albo `/` (cały dysk), rozdział „Dysk użytkownika i goście (decyzja właściciela 04.10.2026)”; adres konta Nexus, odbiorca rozpoznawany przez `nexus-identity` (rozdział „Wymagania wobec innych składników wynikające z architektury Cloud”); wywołuje właściciel dysku albo gość z uprawnieniem `admin` do tej ścieżki; 402, gdy `cloud.share_links` = nie | `nexus.cloud.write` | `POST /udostepnienia` |
| PATCH | `/shares/{share_id}` | zmiana hasła, daty, etykiety i uprawnienia gościa (`read`, `edit`, `admin`); właściciel dysku albo gość `admin` tej ścieżki (rozdział „Dysk użytkownika i goście (decyzja właściciela 04.10.2026)”) | `nexus.cloud.write` | `PATCH /udostepnienia/{id}` |
| DELETE | `/shares/{share_id}` | odwołanie (właściciel dysku albo gość `admin` tej ścieżki; dostępu właściciela nie da się odebrać) | `nexus.cloud.write` | `DELETE /udostepnienia/{id}` |
| GET | `/shared-with-me?cursor=` | dyski i foldery udostępnione temu kontu przez inne konta, z nazwą właściciela i uprawnieniem (`read`, `edit`, `admin`) | `nexus.cloud.read` | nowe |
| GET | `/quota` | stan przestrzeni: `limit_bytes`, `total_used_bytes`, `components`, `state` (z `nexus-billing`), `allowance_bytes`, `used_bytes`, `available_bytes`, `used_by_source`, `measured_at` (rozdział „Stan przestrzeni dla aplikacji — `GET /api/cloud/v1/quota`”) | `nexus.cloud.read` | `/miejsce` |
| GET | `/sync-info` | adres serwera, `webdav_url`, `uid`, kod QR, odnośniki do aplikacji Nextcloud; 402, gdy `cloud.desktop_sync` = nie | `nexus.cloud.read` | `/synchronizacja` |
| POST | `/devices/{device_id}/webdav-credentials` | hasło aplikacji Nextcloud dla urządzenia z listy urządzeń Nexus Home — `{webdav_url, login, app_password}` | `nexus.cloud.write` | `POST /api/nexus-one/chmura/dostep` |
| DELETE | `/devices/{device_id}/webdav-credentials` | cofnięcie | `nexus.cloud.write` | `cofnij_oznaczone` |
| POST | `/premium-extension-events` | `{extension_id, kind: viewed|activated, surface, session_id}` — publikacja `cloud.premium_extension.<kind>` (załącznik „Punkty rozszerzeń Premium” w `docs/architecture/overview.md`); `extension_id` spoza `extensions/premium.json` — 422 `walidacja` | `nexus.cloud.read` | nowe |
| GET | `/health/live`, `/health/ready?rodzaj=lekka|ciezka` | zdrowie i gotowość (rozstrzygnięcie „Kontrola stanu i metryki”) — na porcie usługi 9290, poza prefiksem API; Caddy nie wystawia `/health/*` | bez tokenu | nowe |

### 5.1a Dysk użytkownika i goście (decyzja właściciela 04.10.2026)

Każde konto ma własny dysk i jest jego administratorem. Nie ma dysku organizacji ani dysku wspólnego: konta (także konta Business tej samej domeny) współpracują, udostępniając sobie foldery albo cały dysk. Kto dostaje dostęp do cudzego dysku, jest na nim gościem z uprawnieniem nadanym przez właściciela.

| Uprawnienie gościa | Co może gość | Uprawnienia udziału Nextcloud |
|---|---|---|
| `read` — odczyt | przeglądać, pobierać, otwierać podgląd | 1 (odczyt) |
| `edit` — odczyt i zapis | jak `read` oraz tworzyć, zmieniać, przenosić i usuwać pliki i foldery w udostępnionej ścieżce | 15 (odczyt, zmiana, tworzenie, usuwanie) |
| `admin` — administrator | jak `edit` oraz udostępniać dalej, nadawać, zmieniać i odbierać uprawnienia innym gościom tej ścieżki (także `admin`) | 31 (wszystkie, z udostępnianiem); zarządzanie cudzymi udziałami wykonuje `nexus-cloud` hasłem aplikacji usługi właściciela po sprawdzeniu `share_grants` |

| Zasada | Ustalenie |
|---|---|
| Właściciel | zawsze administrator własnego dysku; jego dostępu nie może odebrać żaden gość; tylko właściciel usuwa cały dysk (usunięcie konta) i zmienia plan |
| Zakres udostępnienia | folder albo cały dysk (`path` = `/`); Nextcloud nie udostępnia katalogu głównego konta, więc dla `/` `nexus-cloud` udostępnia każdy element najwyższego poziomu i dopina nowe elementy najwyższego poziomu (zdarzenie utworzenia węzła w katalogu głównym z mostu `webhook_listeners`) z tym samym uprawnieniem |
| Kto może być gościem | dowolne konto Nexus, także Free (bez własnego miejsca) — korzysta z cudzego dysku według nadanego uprawnienia, a miejsce liczy się właścicielowi |
| Miejsce | pliki zapisane przez gościa na cudzym dysku liczą się do miejsca właściciela dysku (zachowanie Nextclouda); przy pełnym miejscu właściciela zapis gościa — 429 `limit-planu` z komunikatem, że dysk właściciela jest pełny |
| Zmiana i odebranie | właściciel albo gość `admin` zmienia uprawnienie (`PATCH /shares/{share_id}`) albo odbiera dostęp (`DELETE`); zmiana działa od razu na wszystkich udziałach Nextcloud danego wpisu `share_grants` |
| Widok gościa | lista „Udostępnione mi” (`GET /shared-with-me`) z nazwą właściciela i uprawnieniem; w interfejsie bez nazw technicznych („Może przeglądać”, „Może edytować”, „Administrator”) |
| Usunięcie konta właściciela | udziały znikają razem z dyskiem; gość dostaje powiadomienie o utracie dostępu (`cloud.share.deleted`, `reason=revoked`) |
| Utrata planu z miejscem przez właściciela | dysk zostaje (dane nie są usuwane, rozdział „Kwota Nextclouda i egzekwowanie”), udziały działają w trybie tylko do odczytu do czasu wyboru planu z miejscem |

### 5.2 Trasy usługowe i wewnętrzne (token usługowy, port wewnętrzny)

Prefiks `/api/cloud/v1/internal/` na porcie wewnętrznym 9291 (przedsionki 9296, 9298; rozstrzygnięcie „Prefiks tras”); plik `nexus-cloud.caddy` nie wystawia portu wewnętrznego, więc trasy są nieosiągalne z zewnątrz. Uwierzytelnienie: token `client_credentials` z `nexus-identity` (`aud` = `nexus-cloud`, zakres `nexus.cloud.internal`), klient przypisany w pliku konfiguracji `service_clients.json` do **korzenia folderów**, w których może działać, i do listy operacji. Każde wywołanie zapisuje `user_id`, `client_id`, operację i `file_id` w dzienniku JSON (rozwiązanie „Obserwowalność ekosystemu Nexus”) i w `audit_log` dla usunięć (rozwiązanie „Bezpieczeństwo i RODO ekosystemu Nexus”).

| Klient usługowy | Korzeń w koncie użytkownika | Operacje | Limit pliku | Kto i po co |
|---|---|---|---|---|
| `nexus-mail-service` | `/Nexus Mail/` | zapis, odczyt, metadane | `cloud.file_max_bytes` | `docs/architecture/mail.md`: eksport korespondencji `POST /api/mail/v1/exports`, eksport przed usunięciem skrzynki (krok „control-plane” w plan wykonawczy `mail` (poza repozytorium)) |
| `nexus-wallet-service` | `/Wallet/` | zapis, odczyt treści i metadanych, usunięcie (`trash`, `permanent`), odczyt stanu przestrzeni | 10 MB (`wallet.import_max_bytes`) | `docs/architecture/wallet.md`, krok „Przepustki: model, API, szyfrowanie, import, PDF w Cloud”: PDF biletów (decyzja „zapis PDF biletów Wallet trasą usługową”, rozdział „Zapis PDF biletów Wallet”) |
| `nexus-chat-service` | `/Nexus Chat/Zapisane/` | zapis kopii u odbiorcy | `cloud.file_max_bytes` planu odbiorcy | `docs/architecture/chat.md`, krok „Załączniki jako przekaz”: „Zapisz w Nexus Cloud” (decyzja „załączniki czatu poza Cloud”) |
| `nexus-home-service` | `/Udostępnione/` | zapis | `cloud.file_max_bytes` | `docs/architecture/home.md`, krok „Organizacja Business i udostępnianie”: pliki przekazane z ekranu udostępniania (cel `cloud`) |
| `nexus-workspace-service` | `/Nexus/Workspace/` | założenie folderu przestrzeni, udziały użytkowników (`user-shares`), sprawdzenie dostępu (`resources/*/access`) | — | `docs/architecture/workspace.md`, rozdziały o integracji z Cloud: folder przestrzeni i dostęp członków |
| `nexus-photos-service` | `/Zdjęcia/` i foldery źródłowe zdjęć użytkownika (`photo_sources`) | odczyt, metadane, listowanie, foldery, usunięcie do kosza | — (bez zapisu) | kroki „Folder zdjęć i dostęp do Cloud”, „Indeksowanie i EXIF”, „Przesyłanie z telefonu (API i PWA)” (w plan wykonawczy `photos` (poza repozytorium)) |

| Metoda | Trasa | Opis |
|---|---|---|
| POST | `/api/cloud/v1/internal/users/{sub}/files` | zapis strumieniowy; nagłówki `X-Target-Path` (względem korzenia klienta), `Content-Length`, `X-Content-Sha256`, `X-Conflict: rename|fail`; kolejność: (1) 413 `za-duze`, gdy rozmiar > `cloud.file_max_bytes` albo > limit klienta; (2) `Content-Length` > `quota-available-bytes` konta — 429 `limit-planu` bez odczytu treści; (3) strumień do pliku tymczasowego usługi z równoległym `zINSTREAM` do `clamd` i SHA-256; wynik `FOUND` — 422 `walidacja` (`code` = `malware_detected`), wpis `scan_incidents`; `clamd` niedostępny — 503 `usluga-niedostepna`; (4) przesłanie do Nextcloud (chunking v2, konto użytkownika, hasło aplikacji usługi z `cloud_accounts`) — drugi skan wykonuje `files_antivirus`; kwota Nextclouda odrzuca złożenie przy równoległych zapisach — 429 `limit-planu`; (5) oznaczenie konta do pomiaru składowej `cloud`; odpowiedź 201 `{file_id, path, etag, size_bytes, sha256}` |
| GET | `/api/cloud/v1/internal/users/{sub}/files/{file_id}` | metadane (`path`, `mime`, `size_bytes`, `etag`, `parent_id`, `ancestor_ids[]`, `mtime`); 404 `nie-znaleziono`, gdy plik poza korzeniem klienta albo nie należy do `sub`; plik w koszu — 404 `nie-znaleziono` |
| GET | `/api/cloud/v1/internal/users/{sub}/files/{file_id}/content` | treść strumieniowo, `Range` |
| GET | `/api/cloud/v1/internal/users/{sub}/files?parent_id=&cursor=&limit=` | listowanie folderu w korzeniu klienta |
| POST | `/api/cloud/v1/internal/users/{sub}/folders` | `{path}` względem korzenia klienta; idempotentnie (istniejący — 200) |
| GET | `/api/cloud/v1/internal/users/{sub}/quota` | stan przestrzeni konta (pola jak `GET /api/cloud/v1/quota`, rozdział „Stan przestrzeni dla aplikacji — `GET /api/cloud/v1/quota`”) dla wczesnej odpowiedzi 429 `limit-planu` w aplikacji (Wallet, Chat) |
| DELETE | `/api/cloud/v1/internal/users/{sub}/files/{file_id}?mode=trash|permanent` | `trash` (domyślnie) — do kosza użytkownika; `permanent` tylko dla klientów z prawem trwałego usuwania (Chat przy usunięciu wiadomości z załącznikiem u wszystkich i przy wygaśnięciu nieprzypiętego załącznika; Wallet przy trwałym usunięciu przepustki) |
| GET | `/api/cloud/v1/internal/accounts/{sub}` | `{nextcloud_uid, status}` dla przejściowego `forward_auth` (rozdział „Interfejsy” w `docs/architecture/identity.md`, krok „Identity na przedsionku ekosystemu z własną bazą”); klient `nexus-identity-service`, zakres `nexus.cloud.internal` |
| POST | `/api/cloud/v1/internal/nextcloud-events` | webhooki `webhook_listeners` z nagłówkiem sekretu z pliku 0600 (tylko pętla zwrotna, wywołujący: Nextcloud) |
| POST | `/api/cloud/v1/internal/users/{sub}/user-shares` | udział folderu z kontem Nexus: `{path, share_with_sub, permission: read\|edit}` — `{share_id}` (udział Nextcloud typu użytkownik, zdarzenie `cloud.share.created` z `share_type=user`); wyłącznie `nexus-workspace-service` w korzeniu `/Nexus/Workspace/` (`docs/architecture/workspace.md`, rozdział o integracji z Cloud) |
| DELETE | `/api/cloud/v1/internal/users/{sub}/user-shares/{share_id}` | odwołanie udziału (`cloud.share.deleted`, `reason=revoked`); wyłącznie `nexus-workspace-service` |
| GET | `/api/cloud/v1/internal/resources/{resource_type}/{resource_id}/access?user_id=` | kontrakt z `docs/architecture/workspace.md` (rozdział o integracji z Cloud): `resource_type` ∈ `file`, `folder`; 200 `{title, owner_user_id}`, gdy konto jest właścicielem albo odbiorcą udziału; inaczej 404; wyłącznie `nexus-workspace-service` |
| POST | `/api/cloud/v1/internal/users/{sub}/reconcile` | ponowne uzgodnienie konta, pomiaru składowej `cloud` i kwoty (operator, `nexus-billing`) |
| GET | `/api/cloud/v1/internal/notification-previews/{share_id}?user_id=&kind=cloud.shared_with_you` | podgląd dla centrum powiadomień według kontraktu z rozdziału „Kontrakt `notification-previews`” w `docs/adr/0007-notifications.md`: nazwa udostępniającego i nazwa pliku albo folderu, wyłącznie gdy `user_id` jest odbiorcą udziału; inaczej 404; wyłącznie `nexus-home-service` (`x-nexus-clients`) |

Bezpieczeństwo tras usługowych: klient nie może wyjść poza swój korzeń (normalizacja ścieżki, odrzucenie `..` i bezwzględnych, porównanie `ancestor_ids` z identyfikatorem korzenia); konto w stanie `deleting` — 401 `konto-nieaktywne` (rozdział „Usunięcie” w `docs/adr/0004-shared-data-and-sync.md`, wymóg 5); limit 20 równoczesnych zapisów na klienta (429). Trasy usługowe przyjmują wyłącznie tokeny `client_credentials`; wymiana tokenu (RFC 8693, krok „Wymiana tokenu RFC 8693”) służy usługom Premium wywołującym API `/api/cloud/v1/` w imieniu użytkownika.

### 5.3 Protokoły standardowe

| Protokół | Adres | Uwierzytelnienie | Kto korzysta |
|---|---|---|---|
| WebDAV | `https://cloud.danaco-nexus.pl/remote.php/dav/files/<uid>/` | hasło aplikacji Nextcloud wydane urządzeniu (`/devices/{device_id}/webdav-credentials`) | Nexus One (panel plików, pobrania, kopia profilu), aplikacje Nextcloud |
| Nextcloud Login Flow v2 | `https://cloud.danaco-nexus.pl/index.php/login/v2` | logowanie przez `user_oidc` do Nexus Home (klient `nexus-cloud-web`) | aplikacje Nextcloud na komputerze i telefonie |
| Link publiczny | `https://cloud.danaco-nexus.pl/s/<token>` (`public.php`) | token linku, opcjonalne hasło | odbiorcy linków |
| CalDAV/CardDAV Nextcloud | wyłączone dla nowych kont; dane kalendarzy przechodzą do Stalwarta (`docs/architecture/calendar.md`) | — | — |

### 5.4 Dokumenty dla indeksu Search (kontrakt z rozdziału „Kontrakt aplikacji źródłowej” w `docs/architecture/search.md`)

| Metoda | Trasa | Opis | Uwierzytelnienie |
|---|---|---|---|
| GET | `/api/cloud/v1/internal/search-documents/{file_id}?user_id=` | jeden `SearchDocument`; 404, gdy plik nie istnieje, jest w koszu albo nie należy do `user_id`; 410, gdy konto w stanie `deleting` | token usługi klienta `nexus-search-service`, zakres `nexus.cloud.internal` |
| GET | `/api/cloud/v1/internal/search-documents?user_id=&path_prefix=&cursor=&limit=` | lista do pełnej reindeksacji, ≤ 500 na stronę, kursor nieprzezroczysty (`fileid` rosnąco), `next_cursor`; `path_prefix` (opcjonalny) zawęża do gałęzi folderu — używany przez `docs/architecture/search.md` po `cloud.file.moved` i `cloud.file.restored` z `node_type = folder` | jak wyżej |
| GET | `/api/cloud/v1/internal/search-documents/{file_id}/content?user_id=&exp=&nonce=&sig=` (wartość `content_url`) | treść pliku do ekstrakcji; podpis HMAC-SHA256 kluczem z pliku 0600 nad (`file_id`, `user_id`, `etag`, `exp`, `nonce`); ważność 300 s; jednorazowość: `SET nexus:cloud:content-nonce:<nonce> 1 NX EX 300` w Valkey (drugie użycie — 403 `brak-uprawnien`); zmieniony plik (inny `etag`) — 409 | podpis w adresie, tylko sieć wewnętrzna |

Odwzorowanie pól `SearchDocument` (`schema_version` 1):

| Pole | Wartość z Cloud |
|---|---|
| `user_id` | `sub` właściciela pliku |
| `source`, `source_id`, `kind` | `cloud`, `fileid`, `file` albo `folder` |
| `title` | nazwa pliku lub folderu |
| `body_excerpt`, `body_text` | puste (tekst daje ekstrakcja `docs/architecture/search.md` z `content_url`) |
| `people` | puste |
| `created_at`, `updated_at` | `creation_time` (jeśli jest), `mtime` |
| `deep_link` | `/cloud/files/{file_id}` (ścieżka względna; przy wariancie poddomen — rozstrzygnięcie „Poddomeny czy ścieżki dla aplikacji” — powłoka mapuje prefiks `/cloud/` na adres aplikacji, krok „@nexus/design-shell”) |
| `acl` | `{users: [sub odbiorców udziałów typu user, bez udziałów wygasłych], orgs: []}`; udziały typu link nie trafiają do `acl` |
| `facets` | `{mime, path, size, node_type}` (`node_type` = `file` albo `folder`, wymaganie `docs/architecture/search.md`) |
| `content_url` | tylko dla `mime` z listy ekstrakcji `docs/architecture/search.md` (PDF, DOCX, ODT, XLSX, HTML, tekst) i rozmiaru ≤ 10 MB |
| `source_version` | `etag` Nextcloud |
| `sensitivity` | `normal` |

### 5.5 Zdarzenia (`docs/architecture/overview.md`, załączniki „Koperta zdarzeń i publikacja” i „Katalog zdarzeń fundamentu”; rozdział „Szyna zdarzeń na Valkey” w `docs/adr/0004-shared-data-and-sync.md`)

Koperta z załącznika „Koperta zdarzeń i publikacja” w `docs/architecture/overview.md` z polami opcjonalnymi (rozdział „Koperta (wiążąca)” w `docs/adr/0004-shared-data-and-sync.md`): `id` (UUIDv7), `type`, `data_version` = 1, `source` = `nexus-cloud/worker`, `subject` = `sub` właściciela pliku, `time`, `request_id` (z `X-Request-Id`; `null` dla zdarzeń mostu webhooków), `data.object_id` według kolumny „Obiekt”, opcjonalnie `traceparent`. Publikacja wyłącznie przez `event_outbox` (DDL: załącznik „Koperta zdarzeń i publikacja” w `docs/architecture/overview.md`) i przekaźnik do strumienia `nexus:events:cloud`. `data` zawiera ścieżki plików (rozdział „Koperta (wiążąca)” w `docs/adr/0004-shared-data-and-sync.md` dopuszcza je w `cloud.*`, bo Photos i Search kierują po ścieżce), nigdy treści pliku.

Publikowane (rejestr z rozdziału „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)” w `docs/adr/0004-shared-data-and-sync.md`):

| Typ | Obiekt (`data.object_id`) | `data` | Konsumenci (grupy) |
|---|---|---|---|
| `cloud.account.provisioned` | `nextcloud_uid` | `nextcloud_uid` | `photos.ingest`, `home.events` |
| `cloud.file.created` | `fileid` | `path`, `mime`, `size`, `etag`, `node_type` (`file`) | `photos.ingest`, `search.indexer` |
| `cloud.file.updated` | `fileid` | `path`, `mime`, `size`, `etag`, `previous_etag`, `node_type` (`file`) | `photos.ingest`, `search.indexer` |
| `cloud.file.moved` | `fileid` | `old_path`, `new_path`, `node_type` (`file`, `folder`) | `photos.ingest`, `search.indexer` |
| `cloud.file.deleted` | `fileid` | `path`, `trash_item_id`, `node_type` | `photos.ingest`, `search.indexer`, `chat.events` |
| `cloud.file.restored` | `fileid` | `path`, `node_type` | `photos.ingest`, `search.indexer`, `chat.events` |
| `cloud.file.purged` | `fileid` | `trash_item_id`, `node_type` | `photos.ingest`, `search.indexer`, `chat.events` |
| `cloud.folder.created` | `fileid` | `path` | `search.indexer` |
| `cloud.file.quarantined` | identyfikator wpisu `scan_incidents` (UUIDv7) | `signature`, `file_id` (`null`, gdy plik nie powstał — odrzucenie w trasie usługowej), `channel` (`webdav`, `api`, `service`, `share`) | `home.notifier`, `platform.audit` |
| `cloud.share.created` | `share_id` | `path`, `permission` (`read`, `edit`, `admin` — `admin` tylko dla `share_type=user`), `expires_on`, `has_password`, `file_id`, `share_type` (`link`, `user`), `recipient_user_id` (`null` dla linku) | `search.indexer`, `platform.audit`, `home.notifier` (tylko `share_type = user`) |
| `cloud.share.deleted` | `share_id` | `file_id`, `share_type`, `recipient_user_id`, `reason` (`revoked`, `expired`) | `search.indexer`, `platform.audit` |
| `cloud.premium_extension.viewed` / `.activated` | — | `extension_id`, `plan`, `surface`, `session_id`; w `activated` także `target` | `billing.funnel` |

Usunięcie folderu publikuje `cloud.file.deleted` z `node_type = folder` (most `webhook_listeners` nie gwarantuje zdarzeń dla elementów usuwanego folderu; `docs/architecture/search.md` usuwa gałąź po `path_prefix`); osobnego typu usunięcia folderu nie ma. Odwołanie i wygaśnięcie udziału publikuje `cloud.share.deleted` z `reason` (`revoked`, `expired`; wygaśnięcie wykrywa zadanie co godzinę).

Mapowanie zdarzeń Nextclouda w moście: `NodeCreatedEvent` — `cloud.file.created` / `cloud.folder.created`; `NodeWrittenEvent` — `cloud.file.updated`; `NodeRenamedEvent` — `cloud.file.moved`; `NodeDeletedEvent` dla elementu przenoszonego do kosza — `cloud.file.deleted`; `NodeRestoredEvent` — `cloud.file.restored`; trwałe usunięcie z kosza (opróżnienie, retencja, `DELETE /trash*`) — `cloud.file.purged`. NIEZNANE — do sprawdzenia w kroku „Most Nextclouda i zdarzenia cloud.*”: czy `webhook_listeners` Nextcloud 34 zgłasza usunięcie z kosza; jeżeli nie — `cloud.file.purged` publikuje uzgodnienie kosza (`PROPFIND` `trashbin`) co 15 min, a dla `DELETE /trash*` przez API — sam `nexus-cloud` po wywołaniu.

Konsumowane:

| Grupa | Strumień | Typ | Reakcja |
|---|---|---|---|
| `cloud.events` | `nexus:events:identity` | `identity.account.created` | założenie konta Nextcloud i wiersza `storage_usage_reports` (idempotentnie), `cloud.account.provisioned` |
| `cloud.events` | `nexus:events:identity` | `identity.account.updated` | aktualizacja nazwy wyświetlanej i adresu konta Nextcloud (OCS) |
| `cloud.events` | `nexus:events:identity` | `identity.device.revoked`, `identity.session.revoked`, `identity.credentials.changed` | cofnięcie haseł aplikacji WebDAV urządzenia (dla `credentials.changed` — wszystkich urządzeń konta) |
| `cloud.events` | `nexus:events:identity` | `identity.account.deleted` | usunięcie danych konta funkcją `delete_user_data` i potwierdzenie `receipts` (rozdział „Usuwanie konta i eksport”) |
| `cloud.events` | `nexus:events:identity` | `identity.account.export_requested` | budowa i przesłanie części `cloud` (rozdział „Usuwanie konta i eksport”) |
| `cloud.storage` | `nexus:events:billing` | `billing.entitlements.changed`, `billing.usage.changed` | odświeżenie limitu i kwoty dynamicznej (rozdział „Kwota Nextclouda i egzekwowanie”) |



### 5.6 Zakresy OIDC

| Zakres | Kto | Znaczenie |
|---|---|---|
| `nexus.cloud.write` | moduł webowy Cloud, Nexus One, Photos (kawałki przesyłania), Chat (odbiorca: „Zapisz w Nexus Cloud”) | odczyt i zapis plików, udziały, przesyłanie, poświadczenia urządzeń |
| `nexus.cloud.read` | Nexus Home, aplikacje (`GET /quota`) | wyłącznie odczyt |
| `openid profile email nexus.cloud` | klient poufny `nexus-cloud-web` (`user_oidc` instancji Nextcloud, Login Flow v2) — rozdział „Interfejsy” w `docs/architecture/identity.md` | logowanie do Nextcloud |
| `nexus.cloud.internal` | klienci usługowi z rozdziału „Trasy usługowe i wewnętrzne (token usługowy, port wewnętrzny)” (`nexus-mail-service`, `nexus-wallet-service`, `nexus-chat-service`, `nexus-photos-service`, `nexus-identity-service`) i `nexus-search-service` (`search-documents`) | trasy `/api/cloud/v1/internal/*` w granicach korzenia klienta |
| `nexus.billing.internal` | klient `nexus-cloud-service` (wywołania `nexus-cloud` do `nexus-billing`) | raport składowej `cloud`, migawka uprawnień i składowych (rozdział „Trasy dla usług” w `docs/architecture/billing.md`, część U) |
| `nexus.agent` | — | nigdy nie żądany przez `nexus-cloud` (kontrola `nexus-contract check-extensions` i `free-no-ai`, rozdział „Kontrakt aplikacji Free” w `docs/adr/0004-shared-data-and-sync.md`) |

## 6. Model danych

### 6.1 Magazyn prawdy

Nextcloud: baza `nexus_cloud_nextcloud` (rola `nexus_cloud_nextcloud_app`; dziś `nextcloud` — zmiana nazwy w kroku „Miejsca dla aplikacji Free i usług Premium (19 składników)” i w pozycji 1 rozdziału „Wymagania migracyjne (poza planem 2.0)” w plan wykonawczy `cloud` (poza repozytorium)) w klastrze PostgreSQL platformy (produkcja 5436; przedsionki 5434, baza `nexus_cloud_nextcloud_test`) — tabele `oc_filecache`, `oc_share`, `oc_files_trash`, `oc_files_versions`, `oc_authtoken`; katalog danych `<środowisko>/cloud/uzytkownicy/<uid>/files` (układ z rozdziału „Układ katalogów docelowy” w `docs/architecture/platform.md`, część E). `nexus-cloud` nie kopiuje metadanych plików do własnej bazy.

### 6.2 Baza `nexus_cloud` (rola `nexus_cloud_app`; przedsionek `nexus_cloud_test`)

| Tabela | Kolumny (klucze) | Rola |
|---|---|---|
| `cloud_accounts` | **`sub` text PK** (= uid konta Nextcloud), `password_enc` bytea (AES-256-GCM: 12 bajtów nonce i szyfrogram, dane dodatkowe = `sub`, klucz z pliku `DANACO_NEXUS_2_CLOUD_ACCOUNT_KEY_FILE`), `created_at` (migracja `0002`) | konto Nextcloud użytkownika i hasło usługi (zastępuje pliki w `chmura-konta/`); kolumna `status` (`active`, `suspended`, `deleting`) powstanie z obsługą usunięcia konta |
| `device_webdav_credentials` | **`id` uuid7 PK**, `user_id` FK — `cloud_accounts`, `device_id` uuid (z `nexus-identity`), `nextcloud_token_id` int NULL, `token_name` text UNIQUE, `app_password_enc` bytea (AES-256-GCM kluczem kont, dane dodatkowe = `id`; cofnięcie przez OCS `DELETE /ocs/v2.php/core/apppassword` wymaga hasła aplikacji), `issued_at`, `revoke_requested_at` NULL, `revoked_at` NULL; indeks (`user_id`, `device_id`) (migracja `0005`) | następca `oidc_hasla_chmury` (i przejściowej `cloud_app_passwords` z rozdziału „Model danych (baza `nexus_identity`)” w `docs/architecture/identity.md`) |
| `upload_sessions` | **`upload_id` uuid PK**, `sub`, `path`, `size_bytes` bigint, `chunk_size` bigint, `created_at`, `expires_at` (24 godziny); indeks (`sub`, `expires_at`) (migracja `0003`) | sesje przesyłania kawałkami; zakończona albo anulowana sesja traci wiersz, przeterminowane wiersze konta są usuwane przy starcie jego nowej sesji |
| `service_writes` | **`id` uuid7 PK**, `user_id`, `client_id`, `file_id` bigint NULL, `bytes`, `sha256`, `result` (`stored`, `malware`, `quota`, `error`), `created_at` | dziennik zapisów usługowych (audyt, ograniczanie) |
| `event_outbox` | DDL z załącznika „Koperta zdarzeń i publikacja” w `docs/architecture/overview.md`: **`id` uuid PK** (= `envelope.id`), `stream`, `envelope` jsonb, `created_at`, `published_at`, `attempts`, `last_error`; indeks `event_outbox_pending` | gwarancja publikacji |
| `processed_events` | rozdział „Konsumpcja i idempotencja” w `docs/adr/0004-shared-data-and-sync.md`: **(`group_name`, `event_id`) PK**, `processed_at` | idempotencja konsumentów |
| `nextcloud_webhook_receipts` | **`nextcloud_event_key` text PK** (typ + `fileid` + `etag`/czas), `received_at` (migracja `0007`) | punkt kontrolny mostu: duplikat webhooka nie tworzy drugiego zdarzenia; czyszczenie po 8 dniach |
| `nextcloud_file_state` | **`file_id` bigint PK**, `user_id` text, `etag` text, `updated_at` (migracja `0007`) | ostatni znany `etag` pliku dla `previous_etag` zdarzenia `cloud.file.updated` (webhook Nextclouda nie podaje poprzedniego `etag`) |
| `scan_incidents` | **`id` uuid7 PK**, `user_id`, `file_id` NULL, `channel`, `signature`, `action`, `detected_at` | dziennik wykryć (rozwiązanie „Bezpieczeństwo i RODO ekosystemu Nexus”) |
| `deletion_runs` | **(`deletion_id`, `user_id`) PK**, `started_at`, `completed_at` NULL, `counts` jsonb, `receipt_sent_at` NULL | idempotencja konsumenta usunięcia (ponowne zdarzenie — bez drugiego skutku) i stan potwierdzenia `receipts` |
| `export_runs` | **(`export_id`, `user_id`) PK**, `size_bytes`, `sha256`, `status`, `completed_at` | idempotencja części eksportu (powtórzenie z tym samym skrótem — 200 w `nexus-identity`) |
| `share_grants` | **`id` uuid7 PK**, `owner_user_id`, `path` (folder albo `/`), `recipient_user_id`, `role` (`read`, `edit`, `admin`), `granted_by_user_id`, `nextcloud_share_ids` int[] (dla `/` — udziały wszystkich elementów najwyższego poziomu), `created_at`, `updated_at`; unikalny (`owner_user_id`, `path`, `recipient_user_id`) | uprawnienia gości do dysku (rozdział „Dysk użytkownika i goście (decyzja właściciela 04.10.2026)”); źródło prawdy dla roli `admin`, której Nextcloud nie zna |
| `storage_usage_reports` | rozdział „Model danych składowej (baza `nexus_cloud`)” | ostatni pomiar i raport składowej `cloud`, stan kwoty Nextclouda (decyzja „magazyn licznika w `nexus-billing`”) |
| `audit_log` | DDL z `docs/adr/0013-security-and-gdpr.md`, rozdział 8.2, z ograniczeniem `component = 'cloud'` (migracja `0004`) | działania nieodwracalne: `file.deleted_permanently` (`DELETE /trash/{item_id}`), `trash.emptied` (`DELETE /trash`, logowanie nie starsze niż 600 s); łańcuch `entry_hash` = SHA-256(`prev_hash` ‖ kanoniczny JSON wpisu) pod blokadą doradczą składnika; wpis i wywołanie Nextclouda w jednej transakcji |

Wartości limitów (przestrzeń, maksymalny rozmiar pliku, wersje, retencja kosza i wersji, domyślne wygaśnięcie linku) nie są kolumnami ani stałymi — pochodzą z uprawnień `nexus-billing` (`storage.bytes`, `cloud.file_max_bytes`, `cloud.versions`, `cloud.desktop_sync`, `cloud.share_links`) i konfiguracji platformy.

### 6.3 Usuwanie konta i eksport (rozstrzygnięcia „Usunięcie konta” i „Eksport danych”)

| Etap | Działanie `nexus-cloud` |
|---|---|
| `identity.account.deleted` (grupa `cloud.events`, strumień `nexus:events:identity`) | `cloud_accounts.status = deleting` (żądania z tokenem tego `sub` — 401 `konto-nieaktywne`); cofnięcie haseł aplikacji (`occ user:auth-tokens:delete`), usunięcie udziałów, `occ user:delete <uid>` (pliki, kosz, wersje — z nimi oryginały zdjęć, załączniki czatu, PDF Wallet), usunięcie wierszy `device_webdav_credentials`, `upload_sessions`, `service_writes`, `storage_usage_reports`; zapis `deletion_runs`. Po zakończeniu (także dla konta z wieloma plikami) potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/cloud`; konto nieznane — to samo potwierdzenie `deleted` (załącznik „Usunięcie konta i eksport danych” w `docs/architecture/overview.md`); powtórzenie z tym samym `deletion_id` — bez drugiego skutku; niedostępny Nextcloud — brak `XACK`, zdarzenie wraca do grupy |
| Składowa licznika | wiersze `usage_counters` usuwa `nexus-billing` jako własny konsument; `nexus-cloud` nie wysyła raportu zerowego |
| `identity.account.export_requested` (grupa `cloud.events`) | budowa części `cloud`: pliki własne w drzewie katalogów (bez plików udostępnionych przez innych; z `/Nexus Chat/Zapisane/`, `/Wallet/`, `/Zdjęcia/`) + `manifest.json` (`path`, `size_bytes`, `sha256`, `mtime`, `created_at`); archiwum ZIP strumieniowo `PUT /api/identity/v1/internal/exports/{id}/parts/cloud` z `Content-Type: application/zip` i `Repr-Digest: sha-256=:<base64>:` (RFC 9530), token usługi `nexus-cloud-service`; 201 przy przyjęciu, powtórzenie z tym samym skrótem — 200; konto bez plików — część pusta (ZIP z `README.txt`); oryginały zdjęć są w tej części (Photos ich nie dubluje — `docs/architecture/photos.md`, rozdział o usuwaniu konta i eksporcie); bez zdarzenia potwierdzenia |

Koordynatorem usunięcia jest `nexus-identity`: publikuje `identity.account.deleted` (konto zablokowane), składnik usuwa dane jako konsument w swojej grupie `cloud.events` i potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/cloud`; po komplecie potwierdzeń `nexus-identity` publikuje `identity.account.purged` (rozstrzygnięcie wiążące „Usunięcie konta”).

## 7. Zależności 

| Składnik | Kierunek | Interfejs | Wymagane w kroku | Charakter |
|---|---|---|---|---|
| `platforma` (`docs/architecture/platform.md` część W) | korzysta z | szablon repozytorium i kontrola jakości na serwerze, artefakt, przedsionek repozytorium, promocja, budowa główna, przedsionek ekosystemu, promocja publiczna | krok „Repozytorium nexus-cloud z szablonu i kontrola jakości” — krok „Szkielet repozytorium”; krok „Wydanie: przedsionek repozytorium — produkcja wewnętrzna; runbook” — kroki „Przedsionek repozytorium”, „Promocja do produkcji wewnętrznej”; krok „Budowa główna: przedsionek ekosystemu — produkcja publiczna” — kroki „Budowa główna”, „Przedsionek ekosystemu”, „Promocja publiczna i cofnięcie” | twarda |
| `platforma` (`docs/architecture/platform.md` część E) | korzysta z | miejsce składnika (konta `nexus-cloud[-test|-przedsionek]`, bazy, Valkey, Caddy, jednostki, porty 9290–9291), klaster przedsionka 5434, ACL Valkey szyny, sekrety `LoadCredential`, kontrakt gotowości `/health/ready` i `doctor` | krok „Instancja Nextcloud w nextcloud/ i jednostki w miejscu składnika” — kroki „Klaster PostgreSQL przedsionków 5434 i role per składnik i środowisko (konwencja środowisk)”, „Valkey z ACL na środowisko”, „Caddy: jedno źródło”, „Sekrety”, „Miejsca dla aplikacji Free i usług Premium (19 składników)”; krok „Szkielet usługi według rozdziału „Wymagania dla usług Premium jako dostawców działań” (w `docs/adr/0004-shared-data-and-sync.md`)” — krok „doctor/” | twarda |
| `tozsamosc` (`docs/architecture/identity.md`) | korzysta z | pakiet `nexus-identity-client` (JWKS), rejestr klientów (`nexus-cloud-web`, `nexus-cloud-service`, klienci usługowi z `nexus-wallet-service`, zakresy), OIDC na przedsionku, kontrakt `user_oidc`, zdarzenia `identity.*` na `nexus:events:identity`, procedura usunięcia i wpis `deletion_consumers` | krok „Szkielet usługi według rozdziału „Wymagania dla usług Premium jako dostawców działań” (w `docs/adr/0004-shared-data-and-sync.md`)” — krok „Pakiety klienckie nexus-identity-client (Python) i @nexus/identity-client (TS)”; krok „Logowanie do Nextcloud przez user_oidc z klientem nexus-cloud-web” — kroki „Rejestr klientów i serwerów zasobów w bazie”, „Identity na przedsionku ekosystemu z własną bazą”, „Kontrakty SSO po stronie identity”; kroki „Zakładanie kont i tabela cloud_accounts”, „Poświadczenia WebDAV urządzeń” — krok „Model docelowy”; krok „Trasy usługowe dla aplikacji” — krok „Rejestr klientów i serwerów zasobów w bazie”; krok „Cykl życia konta: konsument usunięcia i część eksportu” — krok „Procedura usunięcia konta” | twarda |
| `tozsamosc` (`docs/architecture/identity.md`) | dostarcza dla | `GET /api/cloud/v1/internal/accounts/{sub}` (przejściowy `forward_auth`), przedsionek chmury do testu `test_nextcloud_user_oidc.py`, konsument `identity.account.deleted` (grupa `cloud.events`) | krok „Identity na przedsionku ekosystemu z własną bazą” — krok „Zakładanie kont i tabela cloud_accounts”; krok „Kontrakty SSO po stronie identity” — krok „Logowanie do Nextcloud przez user_oidc z klientem nexus-cloud-web”; krok „Procedura usunięcia konta” (lista odbiorców) — krok „Cykl życia konta: konsument usunięcia i część eksportu” | twarda |
| `platnosci` (`docs/architecture/billing.md` część U, `nexus-billing`) | korzysta z | migawka uprawnień i składowych `GET /api/billing/v1/entitlements/{sub}` (`storage.bytes`, `cloud.file_max_bytes`, `cloud.versions`, `cloud.desktop_sync`, `cloud.share_links`), licznik `usage_counters` i raport `PUT /api/billing/v1/internal/entitlements/{sub}/usage/storage.bytes`, biblioteka `nexus-entitlements` (`report_usage`), zdarzenia `billing.entitlements.changed`, `billing.usage.changed` | krok „Składowa cloud licznika” — kroki „API uprawnień”, „Rezerwacje limitów i liczniki”, „Biblioteka nexus-entitlements”; krok „Kwota dynamiczna Nextclouda” — krok „Treść i wyzwalacze billing.entitlements.changed”; krok „Kosz, wersje, udostępnianie” — krok „API uprawnień” | twarda |
| `platnosci` (`docs/architecture/billing.md` część U) | dostarcza dla | składowa `cloud` metryki `storage.bytes` | kroki „Rezerwacje limitów i liczniki”, „Licznik” (w `docs/adr/0004-shared-data-and-sync.md`) — krok „Składowa cloud licznika” | miękka |
| `home` (`docs/architecture/home.md`) | korzysta z / dostarcza dla | rejestracja modułu w powłoce / `GET /api/cloud/v1/quota` (rozbicie na stronie przestrzeni), moduł webowy Cloud | krok „Moduł webowy Cloud w powłoce Nexus Home” — krok „Rejestr, stan aplikacji i panel startowy” / krok „Rejestr, stan aplikacji i panel startowy” — kroki „Składowa cloud licznika”, „Moduł webowy Cloud w powłoce Nexus Home” | twarda |
| `design` (`docs/architecture/design.md`) | korzysta z | `@nexus/design-react` (krok „@nexus/design-styles + @nexus/design-react”), `@nexus/design-shell` z komponentem slotu punktów rozszerzeń (krok „@nexus/design-shell”) | kroki „Moduł webowy Cloud w powłoce Nexus Home”, „Punkty rozszerzeń Premium” — kroki „@nexus/design-styles + @nexus/design-react”, „@nexus/design-shell” | twarda |
| rozwiązanie „Wspólne dane i synchronizacja” i kontrakt (`docs/adr/0004-shared-data-and-sync.md`) | korzysta z | biblioteka szyny `nexus-events` (krok „events-python”), rejestr typów (krok „Rejestr typów”), kontrola `check-events` (krok „nexus-contract check-events w kontroli jakości nadawcy i konsumenta”), specyfikacja mostu Nextclouda (krok „Źródło Nextclouda”), specyfikacja składowych licznika (krok „Licznik”), zestawy usuwania i eksportu (kroki „Usunięcie”, „Eksport”), schemat deklaracji i slot (kroki „Schemat deklaracji premium-extensions.schema.json”, „Specyfikacja zachowania slotu i testy kontraktowe slotu”), `check-extensions` (krok „nexus-contract check-extensions”), generator E2E (krok „Generator testu E2E warstwy 4”), strażnik wyjścia (krok „Strażnik wyjścia HTTP (warstwa 5)”), zestaw `conformance/service` (krok „Zestaw zgodności conformance/service”), szablon (krok „Wpięcie kontraktu w szablon repozytorium”) | krok „Repozytorium nexus-cloud z szablonu i kontrola jakości” — krok „Wpięcie kontraktu w szablon repozytorium”; krok „Szkielet usługi według rozdziału „Wymagania dla usług Premium jako dostawców działań” (w `docs/adr/0004-shared-data-and-sync.md`)” — kroki „events-python”, „Zestaw zgodności conformance/service”; krok „Składowa cloud licznika” — krok „Licznik” (specyfikacja); krok „Most Nextclouda i zdarzenia cloud.*” — kroki „Rejestr typów”, „nexus-contract check-events w kontroli jakości nadawcy i konsumenta”, „Źródło Nextclouda”; krok „Cykl życia konta: konsument usunięcia i część eksportu” — kroki „Usunięcie”, „Eksport”; krok „Punkty rozszerzeń Premium” — kroki od „Schemat deklaracji premium-extensions.schema.json” do „Strażnik wyjścia HTTP (warstwa 5)” | twarda |
| rozwiązanie „Wspólne dane i synchronizacja” (`docs/adr/0004-shared-data-and-sync.md`) | dostarcza dla | wykonanie mostu Nextclouda (źródło: krok „Źródło Nextclouda”), pomiar składowej `cloud` i kwota dynamiczna (część kroku „Licznik”) | krok „Źródło Nextclouda” — krok „Most Nextclouda i zdarzenia cloud.*”; krok „Licznik” — kroki „Składowa cloud licznika”, „Kwota dynamiczna Nextclouda” | twarda |
| `mail` (`docs/architecture/mail.md`) | dostarcza dla / korzysta z | trasa usługowa zapisu `/Nexus Mail/`, 429 `limit-planu` / składowa `mail` w `nexus-billing` (wpływa na kwotę Nextclouda) | krok „control-plane” (eksporty; w plan wykonawczy `mail` (poza repozytorium)) — krok „Trasy usługowe dla aplikacji” / krok „Kwota dynamiczna Nextclouda” — krok „Zdarzenia i trasy dla innych składników” (w plan wykonawczy `mail` (poza repozytorium); test kwoty dynamicznej z pocztą — do czasu atrapa raportu w `nexus-billing` przedsionka) | twarda (eksport), miękka (pomiar) |
| `one` (`docs/architecture/one.md`) | dostarcza dla | WebDAV, `POST /devices/{device_id}/webdav-credentials`, kopia profilu w folderze `Kopie zapasowe/Nexus One/` (rozdział „Kopia profilu Nexus One”) | kroki „Chmura i kalendarz w przeglądarce na API aplikacji Free”, „Kopia profilu w granicach przestrzeni Free” (w plan wykonawczy `one` (poza repozytorium)) — krok „Poświadczenia WebDAV urządzeń” (stan przestrzeni z `nexus-billing`, krok „API uprawnień”) | twarda dla panelu plików Nexus One |
| `photos` (`docs/architecture/photos.md`) | dostarcza dla | trasy usługowe, przesyłanie wznawialne, zdarzenia `cloud.*`, `GET /quota` | kroki „Folder zdjęć i dostęp do Cloud” — „Zakładanie kont i tabela cloud_accounts”, „Trasy usługowe dla aplikacji”; „Indeksowanie i EXIF” — „Most Nextclouda i zdarzenia cloud.*”; „Przesyłanie z telefonu (API i PWA)” — „Składowa cloud licznika”, „Kwota dynamiczna Nextclouda”, „Przesyłanie wznawialne”; „Wydanie: przedsionek repozytorium — produkcja wewnętrzna” (Photos) — „Wydanie: przedsionek repozytorium — produkcja wewnętrzna; runbook”; „Budowa główna: przedsionek ekosystemu — produkcja publiczna” (Photos) — „Budowa główna: przedsionek ekosystemu — produkcja publiczna” (Cloud) (wszystkie kroki Photos w plan wykonawczy `photos` (poza repozytorium)) | twarda |
| `wallet` (`docs/architecture/wallet.md`) | dostarcza dla | trasy usługowe w korzeniu `/Wallet/` (zapis, odczyt, usunięcie, stan przestrzeni) dla klienta `nexus-wallet-service` (rozdział „Zapis PDF biletów Wallet”) | krok „Przepustki: model, API, szyfrowanie, import, PDF w Cloud” (w plan wykonawczy `wallet` (poza repozytorium)) — krok „Trasy usługowe dla aplikacji” | miękka (bez Cloud — przepustki bez PDF) |
| `chat` (`docs/architecture/chat.md`) | dostarcza dla | zapis kopii załącznika w `/Nexus Chat/Zapisane/` odbiorcy trasą usługową, 429 `limit-planu` (rozdział „Załączniki czatu”) | krok „Załączniki jako przekaz” (w plan wykonawczy `chat` (poza repozytorium)) — krok „Trasy usługowe dla aplikacji” | miękka |
| `search` (`docs/architecture/search.md`) | korzysta z / dostarcza dla | pakiet `packages/search-contract` (testy kontraktowe w kontroli jakości Cloud) / `search-documents` z `content_url` i `path_prefix`, zdarzenia z `node_type` | krok „Dokumenty dla indeksu Search” — krok „Pakiet kontraktu dla aplikacji” (w plan wykonawczy `search` (poza repozytorium)) / krok „Ekstrakcja tekstu plików” (w plan wykonawczy `search` (poza repozytorium)) — krok „Dokumenty dla indeksu Search”; krok „Odwzorowania sześciu źródeł” (w plan wykonawczy `search` (poza repozytorium)) — kroki „Most Nextclouda i zdarzenia cloud.*”, „Dokumenty dla indeksu Search” | miękka |
| `notifier` (`docs/adr/0007-notifications.md`, rozwiązanie „Powiadomienia w ekosystemie Nexus”, grupa `home.notifier`) | dostarcza dla | `cloud.file.quarantined`, `cloud.share.created` (typ `user`); progi przestrzeni publikuje `billing.usage.threshold_reached` (nie Cloud) | krok „Pełny katalog źródeł” (w `docs/adr/0007-notifications.md`) — krok „Most Nextclouda i zdarzenia cloud.*” | miękka |
| `agent-nexus`, `ai`, `memory`, `studio` (usługi Premium) | dostarcza dla | działania punktów rozszerzeń (rozdział „Punkty rozszerzeń Premium”), API `/api/cloud/v1` tokenem z wymiany (krok „Wymiana tokenu RFC 8693”) z zakresem `nexus.cloud.write` | po kroku „Punkty rozszerzeń Premium” | miękka |
| `calendar` (`docs/architecture/calendar.md`) | dostarcza dla | brak CalDAV/CardDAV dla nowych kont, kolejność wyłączenia (wymaganie w `docs/architecture/calendar.md`) | plan wykonawczy `calendar` (poza repozytorium) 2.3 wiersze 1 i 8 — krok „Instancja Nextcloud w nextcloud/ i jednostki w miejscu składnika” (przedsionek), krok „Przełączenie z Nexus AI i wygaszenia” (produkcja) | twarda dla okna przełączenia migracji (poczta, kalendarze, MX `nexus.mail.pl`) |

## 8. Przejście kodu

### 8.1 Przechodzi (ścieżka — miejsce docelowe)

| Ścieżka źródłowa (`nexus-ai`) | Miejsce docelowe (`nexus-cloud`) | Zmiana |
|---|---|---|
| `backend/nexus/cloud_service.py` | `service/src/nexus_cloud/nextcloud/webdav.py`, `ocs.py`, `previews.py` | usunięcie trybu konta technicznego (`_przedrostek`, `przygotuj_przestrzen`, `KATALOG_KONT`); `CloudService` zawsze na koncie użytkownika |
| `backend/nexus/api/modules/cloud.py` | `service/src/nexus_cloud/api/*.py` | trasy po angielsku pod `/api/cloud/v1`, `problem+json`, kursor; usunięte `/do-rozmowy` ( — Premium) |
| `backend/nexus/chmura_konta.py` (`zapewnij_konto`, `occ_uslugi`, `_blokady`) | `service/src/nexus_cloud/accounts/provisioning.py` | `uid` = `sub`; blokada przez `pg_advisory_xact_lock` zamiast `asyncio.Lock` (kilka procesów); hasło w `cloud_accounts`; kwota przez API provisioning zamiast `occ`; usunięte `przenies_pliki`, `przenies_kalendarze` (zbędne — rozdział „Nexus AI — co dziś działa”) i warunek `synchronizacja` |
| `backend/nexus/api/files.py` (`zajete_miejsce`, `_blokada_przestrzeni`) | nie przechodzi — licznik w `nexus-billing` (krok „Rezerwacje limitów i liczniki”, decyzja „Jeden licznik przestrzeni” w `docs/adr/0004-shared-data-and-sync.md`); w `nexus-cloud` tylko pomiar składowej `cloud` (`service/src/nexus_cloud/storage/`) | suma `StoredFile.size` + `Skrzynka.uzyte_bajty` zastąpiona składowymi `agent_files`, `mail`, `cloud`; blokada jednoprocesowa zastąpiona kwotą Nextclouda i rezerwacjami `nexus-billing` |
| `backend/nexus/oidc/chmura.py`, model `OidcHasloChmury` | `service/src/nexus_cloud/accounts/credentials.py`, tabela `device_webdav_credentials` | wyzwalacz cofnięcia: zdarzenia `identity.device.revoked`, `identity.session.revoked`, `identity.credentials.changed` (grupa `cloud.events`) zamiast wywołań z modułu OIDC |
| `backend/nexus/api/modules/nexus_one.py` (`chmura_dostep`) | `service/src/nexus_cloud/api/devices.py` | trasa `POST /devices/{device_id}/webdav-credentials` |
| `backend/nexus/usuwanie_konta.py` (`_usun_chmure`, krok „hasła chmury Nexus One”) | `service/src/nexus_cloud/lifecycle/deletion.py` | uruchamiane zdarzeniem `identity.account.deleted` (grupa `cloud.events`) |
| `deploy/chmura/*` | `nextcloud/*` | `user_saml` — `user_oidc`; dodane `files_antivirus`, `webhook_listeners`, wykaz aplikacji włączonych; `przedsionek.sh` na klaster 5434 |
| `frontend/src/modules/cloud/*` + `__tests__` | `web/src/`, `web/src/__tests__` | komponenty `@nexus/design-react`; `SyncPanel` zależny od `cloud.desktop_sync`; z `EdycjaObrazuChmury.tsx` usunięty punkt „Popraw z Nexusem” ( — slot `@nexus/design-shell` z działaniem `cloud.image.edit_assist`) |
| `backend/tests/test_cloud.py`, `test_chmura_konta.py`, `test_chmura_klient.py` | `service/tests/` | dostosowanie do nowych tras |

### 8.2 Do wydzielenia

| Co | Skąd | Dokąd | Uwagi |
|---|---|---|---|
| `Limity.przestrzen_mb`, `Limity.synchronizacja` | `backend/nexus/platnosci/uprawnienia.py`, `plany.py` | `nexus-billing` jako uprawnienia `storage.bytes`, `cloud.desktop_sync`, `cloud.file_max_bytes`, `cloud.versions`, `cloud.share_links` | `nexus-cloud` tylko czyta |
| Kalendarze CalDAV w Nextcloud | `backend/nexus/calendar.py`, `api/modules/kalendarz.py` | `nexus-calendar` (`docs/architecture/calendar.md`, Stalwart) | `nexus-cloud` nie udostępnia CalDAV nowym kontom |
| Narzędzia agenta `cloud_browse`, `cloud_import`, `cloud_save` | `backend/nexus/tools/cloud.py` | `nexus-agent` (`docs/architecture/agent-nexus.md`) | wywołują `/api/cloud/v1` tokenem z zakresem `nexus.cloud.write` i zgodą użytkownika (rozwiązanie „Pamięć agenta między aplikacjami (Nexus Memory)”) |

### 8.3 Do zbudowania od nowa

Integracja `user_oidc` z Nexus Home; tabela kont w bazie zamiast plików; pomiar i raport składowej `cloud` do `nexus-billing`, kwota dynamiczna, `GET /quota` z rozbiciem; most webhooków Nextcloud — `event_outbox` — Valkey Streams; trasy usługowe na porcie wewnętrznym z odrzuceniem z góry i `zINSTREAM`; udziały między kontami Nexus; `GET /uploads/{id}` (stan kawałków); `DELETE /trash/*`; `search-documents` z podpisanym `content_url` i `path_prefix`; konsument usunięcia i część eksportu (rozstrzygnięcia „Usunięcie konta” i „Eksport danych”); `extensions/premium.json` i trasa `premium-extension-events`; kontrola zdrowia `/health/live`, `/health/ready`; E2E Playwright na przedsionku repozytorium.

### 8.4 Do wygaszenia

| Element | Kiedy | Kontrola |
|---|---|---|
| Tryb konta technicznego `/Konta/<owner>` (`tools/cloud.py` `katalog_konta`, `CloudService._przedrostek`) | z przejściem kodu (krok „API plików /api/cloud/v1”) | `rg -n "Konta" service/src` — brak trafień |
| `user_saml`, nagłówek `X-Nexus-User`, `sso-sekret.caddy`, `sprawdz-sso-sekret.sh`, `<katalog konfiguracji serwera>/caddy/chmura-sso-sekret*`, przejściowy `forward_auth` w `nexus-identity` | po kroku „Logowanie do Nextcloud przez user_oidc z klientem nexus-cloud-web” na produkcji publicznej (krok „Przełączenie z Nexus AI i wygaszenia”) | `occ app:list` bez `user_saml`; żądanie z `X-Nexus-User` nie loguje |
| `/api/cloud/*` w `nexus-ai` | po przełączeniu `nexus-home` na moduł `nexus-cloud` | odpowiedź 410 przez okres przejściowy ustalony w (migracja z Nexusa 1.0 – poza planem 2.0) |
| `/api/nexus-one/chmura/dostep` | po przełączeniu łatki Nexus One (krok „Chmura i kalendarz w przeglądarce na API aplikacji Free”) | brak wywołań w dzienniku przez 14 dni |
| `oidc_hasla_chmury` (Nexus AI), `cloud_app_passwords` (przejściowo w `nexus-identity`) | po kroku „Poświadczenia WebDAV urządzeń” | tabela pusta, migracja usuwająca w `nexus-identity` |
| `nexus-one-1/nexus-cloud` | już wycofany (ADR-0042) | usunięcie z repozytorium w kroku „Przebudowa repozytorium nexus-one/kod” |

## 9. Punkty rozszerzeń Premium (załącznik „Punkty rozszerzeń Premium” w `docs/architecture/overview.md`)

Deklaracja: `extensions/premium.json` w korzeniu repozytorium (schemat `nexus-platform/contracts/rozszerzenia/premium-extensions.schema.json`), w artefakcie `meta/premium-extensions.json`. W interfejsie każdy punkt to wyłącznie komponent `ExtensionSlot` z `@nexus/design-shell` (krok „@nexus/design-shell”); aplikacja nie ma własnego komponentu. Uprawnienie sprawdza powłoka na podstawie kontekstu z BFF gospodarza, bez wywołania sieciowego z kodu Cloud. W Free: `hidden` — slot nie tworzy węzła DOM i nie wysyła zdarzeń; `teaser` — zaślepka z `data-testid` = `place.trigger`; pokazanie (raz na sesję i punkt) — `POST /api/cloud/v1/premium-extension-events` `{"extension_id", "kind": "viewed", "surface", "session_id"}`, użycie — `kind: "activated"` i przejście do `{home}/premium?from=<extension_id>`; `nexus-cloud` publikuje `cloud.premium_extension.viewed` / `.activated` (grupa `billing.funnel`). Serwer `nexus-cloud` nigdy nie wywołuje usług Premium; usługa Premium wywołuje API Cloud tokenem z wymiany (RFC 8693, krok „Wymiana tokenu RFC 8693”). Kontrola: `nexus-contract check-extensions` (warstwa 3, krok „nexus-contract check-extensions”), `free-no-ai` (warstwy 1–2), test E2E `premium-free-guard.spec.ts` generowany z deklaracji (warstwa 4, krok „Generator testu E2E warstwy 4”), strażnik wyjścia `DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD=fail` (warstwa 5, krok „Strażnik wyjścia HTTP (warstwa 5)”).

| `id` | `place` (`view`, `placement`, `anchor`) | `trigger` | `action` | `data` | `user_input` | `required_scopes` | `free_behavior` | `premium_provider` | Uwagi |
|---|---|---|---|---|---|---|---|---|---|
| `cloud.file.summarize` | `files`, `context_menu`, `file-menu.after-share` | `premium-cloud-file-summarize` | `summarize` | `file_id` (`nextcloud-file-id`, wymagane) | nie | `nexus.agent`, `nexus.cloud.read` | `teaser` | `ai` | — |
| `cloud.file.ask` | `files`, `context_menu`, `file-menu.after-summarize` | `premium-cloud-file-ask` | `ask` | `file_id` (`nextcloud-file-id`, wymagane) | tak | `nexus.agent`, `nexus.cloud.read` | `teaser` | `agent` | pytanie wpisane w panelu Agenta powłoki |
| `cloud.file.send_to_agent` | `files`, `context_menu`, `file-menu.after-ask` | `premium-cloud-file-send-to-agent` | `send_to_agent` | `file_id` (`nextcloud-file-id`, wymagane) | nie | `nexus.agent`, `nexus.cloud.read` | `teaser` | `agent` | zaznaczenie wielu plików = wiele wywołań slotu, do 20 (`MAX_TO_CONVERSATION`) |
| `cloud.folder.ask` | `files`, `toolbar`, `folder-toolbar.end` | `premium-cloud-folder-ask` | `ask` | `folder_id` (`nextcloud-file-id`, wymagane) | tak | `nexus.agent`, `nexus.cloud.read` | `teaser` | `agent` | — |
| `cloud.file.extract_text` | `preview`, `toolbar`, `preview-toolbar.end` | `premium-cloud-file-extract-text` | `extract_text` | `file_id` (`nextcloud-file-id`, wymagane) | nie | `nexus.agent`, `nexus.cloud.write` | `hidden` | `ai` | — |
| `cloud.image.edit_assist` | `editor`, `toolbar`, `editor-toolbar.end` | `premium-cloud-image-edit-assist` | `edit_assist` | `file_id` (`nextcloud-file-id`, wymagane) | tak | `nexus.agent`, `nexus.cloud.write` | `hidden` | `studio` | opis zmiany wpisany w panelu Agenta |

Wspólne pola: `place.surface = "web"`, `place.route = "/cloud/files"`, `status: "planned"`, `title_key` = `premium.<id>`. Komunikat przy pełnej przestrzeni nie jest punktem rozszerzenia (decyzja „brak komunikatu sprzedażowego o przestrzeni”).

Fragment deklaracji:

```json
{
  "schema_version": 1,
  "app": "cloud",
  "extensions": [
    {
      "id": "cloud.file.summarize",
      "app": "cloud",
      "place": {
        "surface": "web",
        "view": "files",
        "anchor": "file-menu.after-share",
        "placement": "context_menu",
        "route": "/cloud/files",
        "trigger": "premium-cloud-file-summarize"
      },
      "action": "summarize",
      "title_key": "premium.cloud.file.summarize",
      "data": [
        {
          "name": "file_id",
          "type": "nextcloud-file-id",
          "required": true
        }
      ],
      "user_input": false,
      "required_scopes": [
        "nexus.agent",
        "nexus.cloud.read"
      ],
      "free_behavior": "teaser",
      "funnel": {
        "viewed": "cloud.premium_extension.viewed",
        "activated": "cloud.premium_extension.activated"
      },
      "premium_provider": "ai",
      "status": "planned"
    }
  ]
}
```

## 10. Bezpieczeństwo i limity Free

| Obszar | Rozwiązanie | Kontrola maszynowa |
|---|---|---|
| Izolacja kont | jedno konto Nextcloud na `sub`; brak konta technicznego z dostępem do plików klientów; konto `admin` Nextcloud wyłącznie operatorskie; hasło aplikacji usługi per konto | test: token konta A, `GET /files?path=/` widzi tylko pliki A; `fileid` konta B w `/files/thumbnail` — 404 |
| Odpowiedzi dla cudzych zasobów | 404 `nie-znaleziono` zamiast 403 (`docs/adr/0013-security-and-gdpr.md`, rozwiązanie „Bezpieczeństwo i RODO ekosystemu Nexus”) dla `share_id`, `upload_id`, `file_id`, `trash_item_id` innego konta | testy kontraktowe |
| Trasy usługowe | korzeń folderów per klient, zakres `nexus.cloud.internal`, port wewnętrzny 9291 niewystawiony przez Caddy, dziennik `service_writes`, limit równoczesności | testy: klient Mail zapisujący do `/Nexus Chat/Zapisane/` — 404; ścieżka z `..` — 422; `curl https://cloud.danaco-nexus.pl/api/cloud/v1/internal/…` — 404; token klienta spoza `service_clients.json` — 403 |
| Uwierzytelnienie do Nextcloud | `user_oidc` (klient `nexus-cloud-web`); usunięte zaufanie do nagłówka `X-Nexus-User`; logowanie hasłem Nextcloud wyłączone dla kont klientów (tylko hasła aplikacji) | `checks/oidc.sh`: logowanie formularzem dla konta klienta — odmowa |
| Linki publiczne | domyślna data wygaśnięcia (`shareapi_default_expire_date`, wartość z konfiguracji platformy), hasło opcjonalne, `bruteforcesettings` aktywne, wyłączone udostępnianie federacyjne i przez e-mail (`sharebymail`) | `occ config:app:get core shareapi_default_expire_date` = `yes` |
| Udziały między kontami | odbiorca rozpoznawany wyłącznie przez `nexus-identity` (adres konta — `sub`); brak wyliczania kont: nieistniejący adres i konto bez zgody na udziały dają tę samą odpowiedź 202 „jeśli konto istnieje, otrzyma udział” | test czasu i treści odpowiedzi dla istniejącego i nieistniejącego adresu |
| Rozmiar pliku | limit z `cloud.file_max_bytes` (Free — brak przesyłania; w planach płatnych według `tiers.yaml`); kawałek ≤ 100 MB (`MAX_CHUNK_BYTES`); `upload_max_filesize`/`post_max_size` PHP i `request_body max_size` Caddy ≥ rozmiar kawałka | test: plik ponad limit — 413 przed przesłaniem pierwszego kawałka |
| Skan | `files_antivirus` z gniazdem `clamd`; `zINSTREAM` w trasach usługowych; `StreamMaxLength` i `MaxFileSize` w `/etc/clamav/clamd.conf` (dziś 25M) ≥ najwyższy `cloud.file_max_bytes` w planach — zmiana w kroku „Skan antywirusowy” uzgodniona z `docs/architecture/mail.md` (`clamav-milter`) | EICAR przez API, WebDAV, link z edycją i trasę usługową — plik nie istnieje, zdarzenie `cloud.file.quarantined` |
| Skan niedostępny | zapis odrzucany (fail-closed): `/health/ready` = 503, trasy zapisu API — 503 `usluga-niedostepna`; ustawienie `files_antivirus` dla braku odpowiedzi skanera weryfikowane w kroku „Skan antywirusowy” | test z zatrzymanym gniazdem na przedsionku |
| Pliki wykonywalne i podgląd w przeglądarce | `inline` tylko dla typów z listy (`INLINE_MIME_PREFIXES`, `INLINE_ZABRONIONE`), `Content-Disposition: attachment` dla pozostałych, `X-Content-Type-Options: nosniff` | test nagłówków |
| `content_url` | HMAC, 300 s, jednorazowy, powiązany z `etag` | testy: drugie użycie — 403; po 301 s — 403; zmieniony plik — 409 |
| XML | wyłącznie `defusedxml` | `rg "xml.etree" service/src` — brak |
| Zasoby usługi | `danaco-nexus-cloud-nextcloud` 3G/4G/1024, `danaco-nexus-cloud` 1G/2G/512, `danaco-nexus-cloud-worker` 2G/4G/1024 (rozdział „Usługi wspólne (w posiadaniu `platforma`)” w `docs/architecture/platform.md`, część E) | `systemctl show … -p MemoryHigh,MemoryMax,TasksMax` |
| Rozdział przedsionka | konto `nexus-cloud-test`, klaster 5434, Valkey przedsionka z ACL (kroki „Klaster PostgreSQL przedsionków 5434 i role per składnik i środowisko (konwencja środowisk)”, „Valkey z ACL na środowisko”) | `checks/przedsionek-izolacja.sh` |
| Sekrety | hasło bazy, sekret webhooków, klucz szyfrowania haseł aplikacji, klucz HMAC `content_url`, sekret klienta `nexus-cloud-web`, sekret klienta usługowego — pliki 0600 w `<srod>/cloud/sekrety/`, `LoadCredential` | gitleaks w kontroli jakości |
| Audyt działań nieodwracalnych (rozwiązanie „Bezpieczeństwo i RODO ekosystemu Nexus”) | `audit_log`: `file.deleted_permanently`, `trash.emptied`, `share.public_created`, `share.revoked` (`docs/adr/0013-security-and-gdpr.md`) | test obecności wpisów |
| Brak AI | warstwy 1–6 kontroli „Free bez AI” (rozdział „Kontrakt aplikacji Free” w `docs/adr/0004-shared-data-and-sync.md`: `free-no-ai`, `nexus-contract check-extensions`, `premium-free-guard.spec.ts`, strażnik wyjścia); w kodzie brak identyfikatorów usług Premium poza `extensions/premium.json` | kontrola jakości w CI i E2E warstwy 4 |
| Wersje (decyzja „wersje plików według uprawnienia `cloud.versions`”) | dostępność według `cloud.versions`; `docs/architecture/billing.md` część U przyjmuje „nie” w Free; zlecenie wskazuje, że Premium odblokowuje Agenta, a nie funkcje magazynu — sprawa do decyzji właściciela (sprawa o cechach Free w `docs/architecture/billing.md`, część U); rekomendacja: wersje w Free (retencja globalna, Nextcloud i tak je przechowuje i usuwa przy braku miejsca) | test kontraktowy dla obu wartości uprawnienia |

## 11. Wymagania wobec innych składników wynikające z architektury Cloud

| Do | Wymaganie |
|---|---|
| `docs/architecture/identity.md` (krok „Rejestr klientów i serwerów zasobów w bazie”) | klienci `nexus-cloud-web` i `nexus-cloud-service` (poufny, `client_credentials`, zakresy `nexus.billing.internal`, `nexus.identity.internal`); zakres `nexus.cloud.internal` dla `nexus-mail-service`, `nexus-wallet-service`, `nexus-chat-service`, `nexus-photos-service`, `nexus-identity-service`, `nexus-search-service` |
| `docs/architecture/identity.md` | rozpoznanie odbiorcy udziału trasą `POST /api/identity/v1/internal/accounts/lookup` (klient `nexus-cloud-service`); **NIEZNANE — do decyzji właściciela**: czy konto może zablokować przyjmowanie udziałów (rekomendacja: ustawienie w `home` „Kto może mi udostępniać pliki”: wszyscy / kontakty / nikt) |
| `docs/architecture/billing.md` część U (kroki „Rezerwacje limitów i liczniki”, „Treść i wyzwalacze billing.entitlements.changed”) | składowa `cloud` metryki `storage.bytes` raportowana przez `nexus-cloud`; zdarzenie `billing.usage.changed`; migawka `GET /api/billing/v1/entitlements/{sub}` z `usage.storage.bytes.components` i sumą aktywnych rezerwacji (wejście kwoty dynamicznej) |
| `docs/architecture/platform.md` część E (krok „Miejsca dla aplikacji Free i usług Premium (19 składników)”) | jednostka `danaco-nexus-cloud-worker` w rejestrze składnika `cloud`; port wewnętrzny 9291 niewystawiony w `nexus-cloud.caddy` |
| `docs/adr/0004-shared-data-and-sync.md` | rejestr z rozdziału „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)”: pola `node_type`, `share_type`, `recipient_user_id`, `reason`, `channel` w `cloud.*`, konsument `chat.events` dla `cloud.file.restored` i `.purged`, `home.notifier` dla `cloud.share.created`; osobny typ usunięcia folderu w rozdziale „Kontrola zgodności dokumentacji i kodu” w `docs/architecture/overview.md` (nazwy wycofane); grupa `cloud.events` (nie `cloud.provisioning`) dla `identity.account.created` |

## 12. Dane do runbooka

| Pozycja | Produkcja wewnętrzna / publiczna | Przedsionek ekosystemu | Przedsionek repozytorium |
|---|---|---|---|
| Jednostki | `cloud` (API), `cloud-worker` (przekaźnik outboksu, konsumenci, uzgadnianie kwot, sprzątanie), `cloud-nextcloud` (FrankenPHP; następca `chmura`), `cloud-nextcloud-cron` (5 min) | te same z przyrostkiem `-test` | te same z przyrostkiem `-przedsionek` (uruchamiane na żądanie, krok „Przedsionek repozytorium (środowisko przedsionek)”) |
| Konto systemowe | `nexus-cloud` | `nexus-cloud-test` | `nexus-cloud-przedsionek` |
| Porty wewnętrzne (rozdział „Tabela docelowa: 26 składników” w `docs/architecture/platform.md`, część E, n = 9) | API 9290, wewnętrzny i metryki 9291, Nextcloud 9292 (dziś 8940) | 9297 / 9298, Nextcloud z puli 9460–9499 (dziś 8945) | 9295 / 9296, Nextcloud z puli 9460–9499 |
| Adres publiczny | `cloud.danaco-nexus.pl` (WebDAV, Login Flow v2, linki `/s/<token>`); API pod adresem według rozstrzygnięcia „Poddomeny czy ścieżki dla aplikacji” | `cloud.test.danaco-nexus.pl` | `cloud.przedsionek.danaco-nexus.pl` (rekord wieloznaczny — blokada zewnętrzna `docs/architecture/platform.md` część E) |
| Magazyny | PostgreSQL 5436: `nexus_cloud`, `nexus_cloud_nextcloud`; pliki `produkcja/cloud/uzytkownicy`; Valkey: użytkownik `nexus_cloud` (blokady Nextcloud, jednorazowe `content_url`) + szyna `nexus:events:cloud` | PostgreSQL 5434: `nexus_cloud_test`, `nexus_cloud_nextcloud_test`; `przedsionek/cloud/uzytkownicy` | PostgreSQL 5434: `nexus_cloud_przedsionek`, `nexus_cloud_nextcloud_przedsionek`; dane testowe z `dane-testowe/` |
| Kolejność zimnego startu | 1. PostgreSQL — 2. Valkey (pamięć podręczna) i Valkey szyny — 3. `clamav-daemon` — 4. `danaco-nexus-cloud-nextcloud` (`status.php` — `"installed":true`, `"maintenance":false`) — 5. `danaco-nexus-cloud` (`curl -s 127.0.0.1:<port>/health/ready?rodzaj=lekka` = 200) — 6. `danaco-nexus-cloud-worker` — 7. timer cron | jak wyżej | jak wyżej |
| Kontrole zdrowia | `curl -s 127.0.0.1:<port>/status.php`, `curl -s 127.0.0.1:<port>/health/live`, `curl -s '127.0.0.1:<port>/health/ready?rodzaj=ciezka'`, `curl -s 127.0.0.1:<port>/metrics`, test EICAR (`checks/antywirus.sh`), `occ background-job:list`, `nexus-events pending --group cloud.events`, `nexus-events pending --group cloud.storage`, wiek najstarszego wpisu `event_outbox` (`doctor`) | jak wyżej z portami 9297, 9298 | jak wyżej z portami 9295, 9296 |
| Zależności zewnętrzne | DNS `cloud.danaco-nexus.pl` (istnieje), certyfikat TLS Caddy hosta, sygnatury `clamav-freshclam` (sieć do serwerów ClamAV), pakiety Nextcloud i aplikacji (`user_oidc`, `files_antivirus`) z weryfikacją `sha256sum` | brak dodatkowych | rekord `*.przedsionek.danaco-nexus.pl` |
| Dzienniki | `nextcloud.log` w katalogu konfiguracji środowiska, `journalctl -u danaco-nexus-cloud*`, dziennik `files_antivirus`, JSON z `request_id` | jak wyżej | jak wyżej |
| Operacje typowe | uzgodnienie konta, pomiaru składowej `cloud` i kwoty: `POST /api/cloud/v1/internal/users/{sub}/reconcile` (port 9291); skanowanie zaległe: `occ files:scan --all`; tryb serwisowy: `occ maintenance:mode --on`; ponowienie zdarzeń: `nexus-events requeue --group cloud.<rola>` | jak wyżej | — |
| Rotacje sekretów | sekret webhooków Nextcloud, klucz HMAC `content_url` (podwójny klucz przez 300 s), sekret klienta `nexus-cloud-web`, klucz szyfrowania haseł aplikacji (przeszyfrowanie `cloud_accounts`) — przez `sekrety.py rotuj cloud <nazwa>` | jak wyżej | — |
| Kopie zapasowe | wyłącznie w ramach zatwierdzonej automatyzacji właściciela (rozwiązanie „Wsparcie i eksploatacja”); `nexus-cloud` nie tworzy własnych kopii | — | — |

---


## 13. Rejestr decyzji

| Nr | Decyzja | Odwracalność | Do potwierdzenia przez |
|---|---|---|---|
| D-C1 | Mail sam raportuje źródło `mail` do licznika | odwracalna (zmiana nadawcy raportu) | `docs/architecture/mail.md`, `docs/adr/0004-shared-data-and-sync.md` |
| D-C2 | Załączniki czatu poza Cloud (przekaz `nexus-chat`, 7 dni); w Cloud tylko kopie zapisane przez odbiorcę w `/Nexus Chat/Zapisane/` (decyzja właściciela 04.10.2026) | odwracalna przed wydaniem kroku „Załączniki jako przekaz” (w plan wykonawczy `chat` (poza repozytorium)) | `docs/architecture/chat.md` |
| D-C3 | `cloud.quota.full` nie jest punktem rozszerzenia; brak komunikatu sprzedażowego o przestrzeni | odwracalna | `docs/adr/0014-pricing-and-funnel.md`, właściciel |
| D-C4 | Wersje plików: implementacja według `cloud.versions`; rekomendacja „tak” w Free | odwracalna (wartość uprawnienia) | właściciel (sprawa o cechach Free w `docs/architecture/billing.md`, część U) |
| D-C5 | Udostępnianie między kontami Nexus w Cloud (wymagane przez `acl` `docs/architecture/search.md` i `recipient_user_id` `docs/adr/0004-shared-data-and-sync.md`); Photos w Free tylko linki | odwracalna | `docs/architecture/identity.md` (rozpoznanie odbiorcy), `docs/architecture/search.md`, `docs/adr/0004-shared-data-and-sync.md` |
| D-C6 | `nexus-cloud` raportuje wyłącznie składową `cloud` (Mail — `mail`, `nexus-agent` — `agent_files`; rozdział „Model” w `docs/adr/0004-shared-data-and-sync.md`) | odwracalna | `docs/architecture/billing.md` część U |
| D-C7 | Część eksportu Photos bez oryginałów (są w części `cloud`) | odwracalna | `docs/adr/0004-shared-data-and-sync.md` |
| D-C8 | Nazwa miejsca ze współrzędnych przez lokalne dane GeoNames (bez usług zewnętrznych, bez AI) | odwracalna | — |
| D-C9 | Prefiks API `/api/cloud/v1/` (rozstrzygnięcie „Prefiks tras”) | odwracalna | — |
| D-C10 | Wallet zapisuje PDF z backendu trasą usługową (klient `nexus-wallet-service`, korzeń `/Wallet/`, limit 10 MB, prawo trwałego usuwania); krok „Przepustki: model, API, szyfrowanie, import, PDF w Cloud” (w plan wykonawczy `wallet` (poza repozytorium)) — krok „Trasy usługowe dla aplikacji”; dodana trasa `GET /api/cloud/v1/internal/users/{sub}/quota` | odwracalna | `docs/architecture/wallet.md` |
| D-C11 | Magazyn licznika w `nexus-billing` (decyzja „Jeden licznik przestrzeni” w `docs/adr/0004-shared-data-and-sync.md`); moduł `storage_usage` wycofany; kroki „Składowa cloud licznika” i „Kwota dynamiczna Nextclouda” = 5,5 osd; suma `cloud` 75,5 osd (z uprawnieniami gości w kroku „Kosz, wersje, udostępnianie”, decyzja „dysk użytkownika i goście”) | odwracalna do wydania kroku „Składowa cloud licznika” | `docs/adr/0004-shared-data-and-sync.md`, `docs/architecture/billing.md` część U |
| D-C12 | Usunięcie folderu jako `cloud.file.deleted` z `node_type = folder` (wymaganie `docs/architecture/search.md`), bez osobnego typu usunięcia folderu; odwołanie udziału jako `cloud.share.deleted` z `reason` (rejestr `docs/adr/0004-shared-data-and-sync.md`) | odwracalna do wydania pakietu kontraktu 1.0.0 (`docs/adr/0004-shared-data-and-sync.md`) | `docs/architecture/search.md`, `docs/adr/0004-shared-data-and-sync.md` |
| D-C13 | Kopia profilu Nexus One według decyzji o kopii profilu w `docs/architecture/one.md` (≤ 5 MB na archiwum, ≤ 3 kopie na parę urządzenie–profil, wartości z katalogu cech `nexus-billing`); wymagania w krokach „Chmura i kalendarz w przeglądarce na API aplikacji Free”, „Kopia profilu w granicach przestrzeni Free” (w plan wykonawczy `one` (poza repozytorium)) | odwracalna | `docs/architecture/one.md` |
| D-C14 | Trasy usługowe i wewnętrzne pod `/api/cloud/v1/internal/` na porcie wewnętrznym (rozstrzygnięcie „Prefiks tras”) | odwracalna | — |
| D-C15 | Dysk należy do konta użytkownika, który jest jego administratorem; innym kontom udostępnia folder albo cały dysk jako gościom z uprawnieniem `read`, `edit` albo `admin`; bez dysku organizacji (decyzja właściciela 04.10.2026, rozdział „Dysk użytkownika i goście (decyzja właściciela 04.10.2026)”) | odwracalna | — |

Sprawy NIEZNANE — do decyzji: zakres `quota-used-bytes` Nextcloud 34 (kosz, wersje — pomiar w kroku „Kwota dynamiczna Nextclouda”); zgłaszanie usunięcia z kosza przez `webhook_listeners` (pomiar w kroku „Most Nextclouda i zdarzenia cloud.*”); blokowanie przyjmowania udziałów przez konto (właściciel); przeniesienie plików rozmów Nexus AI do Cloud (pozycja 8 rozdziału „Wymagania migracyjne (poza planem 2.0)” w plan wykonawczy `cloud` (poza repozytorium), migracja z Nexusa 1.0 – poza planem 2.0).


## Załącznik — Sprawdzone ścieżki źródłowe

Ścieżki bez przedrostka są względne wobec kodu Nexusa AI 1.0; pozostałe korzenie oznaczono nazwą.

| Ścieżka | Sprawdzono |
|---|---|
| `backend/nexus/api/modules/cloud.py` | trasy, `MAX_CHUNK_BYTES`, `PREVIEW_SIZES`, `/do-rozmowy`, `/synchronizacja` |
| `backend/nexus/cloud_service.py` | `CloudService`, tryb `/Konta/<owner>`, `quota`, `search`, `preview`, `create_share`, chunking v2 |
| `backend/nexus/chmura_konta.py` | `uid_konta`, `zapewnij_konto`, `konto_wedlug_planu`, `uzgodnij_limit_po_zmianie_planu`, `occ_uslugi` |
| `backend/nexus/oidc/chmura.py`, `models/oidc.py` (`OidcHasloChmury`) (stan z 03.10.2026; plik usunięty później w Nexusie 1.0) | hasła aplikacji urządzeń |
| `backend/nexus/api/modules/nexus_one.py` | `POST /api/nexus-one/chmura/dostep` |
| `backend/nexus/api/files.py` | `zajete_miejsce`, `_blokada_przestrzeni` (za rozdziałem „Stan wyjściowy (fakty z kodu)” w `docs/adr/0004-shared-data-and-sync.md` i `docs/architecture/billing.md`, część U) |
| `backend/nexus/platnosci/uprawnienia.py`, `plany.py` | `Limity.przestrzen_mb`, `synchronizacja` |
| `backend/nexus/usuwanie_konta.py` | kroki chmury przy usuwaniu konta |
| `backend/nexus/tools/cloud.py` | `katalog_konta`, `cloud_browse`, `cloud_import`, `cloud_save` |
| `backend/nexus/tools/imaging.py` | funkcje OpenCV (analiza i korekcja), brak generowania miniatur |
| `backend/nexus/config.py` | `chmura_url`, `chmura_user`, `chmura_token_file`, `chmura_occ`, `chmura_konta_dir` |
| `deploy/chmura/` (`README.md`, `konfiguracja.sh`, `sso-sekret.caddy` i pozostałe) | instancje, porty 8940/8945, `user_saml`, `skeletondirectory` |
| `frontend/src/modules/cloud/` | pliki i testy modułu |
| `backend/tests/test_cloud.py`, `test_chmura_konta.py`, `test_chmura_klient.py`, `test_biuro_cloud.py` | testy |
| produkcja 1.0: `uzytkownicy/{chmura,chmura-konta}` | 72 MB, tylko `admin`; `Konta` pusty; brak kont `nexus-<id>` |
| produkcja 1.0: `dane/nextcloud/nextcloud/{version.php,apps}` | Nextcloud 34.0.4; wykaz aplikacji |
| Nexus One linia 2: `chmura/README.md`, `apps/api/src/{files,scan,shares,backups,storage,database}` | wzorce; brak protokołu tus |
| `<katalog repozytoriów>/nexus-one/docs/adr/0024-cloud-storage-encryption-and-scanning.md`, `0042-danaco-nexus-integration.md` | decyzje Nexus One |
| `<katalog repozytoriów>/nexus-one/docs/adr/0040-downloads-and-profile-backup.md` | zawartość i szyfrowanie kopii profilu, folder `Nexus/Pobrane` (odpowiedź dla `docs/architecture/one.md`, rozdział „Kopia profilu Nexus One” w tym dokumencie) |
| `nexus-one/kod/docs/architecture/integracja-nexus.md` (usunięty 07.10.2026; zastąpiony ADR 0042) | WebDAV w przeglądarce, `chmura/dostep` |
| `/etc/clamav/clamd.conf`, jednostki `clamav-daemon`, `clamav-freshclam` | gniazdo, limity 25M |
| audyt 06 z 03.10.2026 (`AUDYT.md`, `PLAN-NAPRAWY.md`; materiał usunięty z serwera) | limity jednostek chmury, usuwanie konta, rozdział przedsionka, miniatury usuniętych plików |

## Załącznik — Kontrakt wspólny — wiersze dotyczące Nexus Cloud (`docs/adr/0004-shared-data-and-sync.md` i kontrakt aplikacji Free)

**Magazyn prawdy (rozdział „Mapa” w `docs/adr/0004-shared-data-and-sync.md`)**

| Aplikacja (repozytorium) | Byty | Magazyn prawdy | Protokół dostępu klientów | Magazyn pomocniczy (PostgreSQL 5436, baza aplikacji) | Fakty z kodu |
|---|---|---|---|---|---|
| Nexus Cloud (`nexus-cloud`) | pliki, foldery, udostępnienia, wersje, kosz; także oryginały zdjęć (`/Zdjęcia/`), kopie załączników czatu zapisane przez odbiorcę (`/Nexus Chat/Zapisane/`), PDF Wallet (`/Wallet/`), eksporty Mail (`/Nexus Mail/`), kopie profilu Nexus One | Nextcloud 34: pliki `<środowisko>/cloud/uzytkownicy`, metadane w bazie `nexus_cloud_nextcloud` | WebDAV, REST | `nexus_cloud`: `cloud_accounts`, `device_webdav_credentials`, `upload_sessions`, `service_writes`, `scan_incidents`, `storage_usage_reports`, `event_outbox`, `processed_events` | `deploy/chmura/README.md`, `cloud_service.py` |

**Klienci offline i konflikty (rozdział „Reguły offline i konfliktów” w `docs/adr/0004-shared-data-and-sync.md`)**

| Typ danych | Zapis offline | Wykrycie konfliktu | Rozstrzygnięcie | Ziarnistość scalania |
|---|---|---|---|---|
| pliki | klient desktop Nextcloud: tak; web: nie | ETag WebDAV `If-Match` — 412 | zachowane obie wersje (konwencja klienta Nextcloud); poprzednia wersja w wersjach Nextcloud, gdy plan je obejmuje (decyzja „wersje plików według uprawnienia `cloud.versions`”) | plik |

**Rejestr typów zdarzeń (rozdział „Rejestr typów — stan na 2026-10-04 (nazwy nadawców)” w `docs/adr/0004-shared-data-and-sync.md`)** — typy nadawcy `nexus-cloud/worker`, ładunki i konsumenci: tabela w rozdziale „Zdarzenia” (jedno źródło).

**Zachowanie przy przekroczeniu przestrzeni (rozdział „Zachowanie aplikacji przy przekroczeniu” w `docs/adr/0004-shared-data-and-sync.md`)**

| Aplikacja | `warning` | `exceeded` | Kod i komunikat | Skąd aplikacja zna stan |
|---|---|---|---|---|
| Nexus Cloud | baner | przesyłanie, kopiowanie, przywracanie z kosza — odmowa (kwota dynamiczna); pobieranie, usuwanie, przenoszenie, udostępnianie — działają | API: 429 `limit-planu`; WebDAV: 507 | kwota Nextclouda i migawka `nexus-billing` |

**Usuwanie konta — zakres danych (rozdział „Co usuwa każdy odbiorca” w `docs/adr/0004-shared-data-and-sync.md`)**

| Dzisiejszy krok w `usun_dane_konta` | Odbiorca (`deletion_consumers`) | Co usuwa w Nexus 2.0 |
|---|---|---|
| „hasła chmury Nexus One” i „chmura” (`occ user:delete`) | `cloud` | konto Nextcloud użytkownika (z nim oryginały zdjęć, załączniki czatu, PDF Wallet, eksporty Mail, kopie profilu), hasła aplikacji, wiersze `nexus_cloud` (rozdział „Usuwanie konta i eksport”) |

**Wpływ `docs/adr/0004-shared-data-and-sync.md` na aplikację (rozdział „Wpływ na aplikacje i usługi” w `docs/adr/0004-shared-data-and-sync.md`)**

| Aplikacja | Magazyn prawdy | Publikuje | Konsumuje | Licznik przestrzeni | Offline | Usuwanie / eksport | Kroki w planie aplikacji |
|---|---|---|---|---|---|---|---|
| Cloud | Nextcloud | `cloud.*` (`nexus-cloud/worker`) | `identity.*` (`cloud.events`); `billing.entitlements.changed`, `billing.usage.changed` (`cloud.storage`) | raportuje składową `cloud`; kwota dynamiczna; `GET /quota` | klient Nextcloud | konsument `identity.account.deleted`; część eksportu: pliki + `manifest.json` | kroki „Składowa cloud licznika”, „Kwota dynamiczna Nextclouda”, „Most Nextclouda i zdarzenia cloud.*”, „Cykl życia konta: konsument usunięcia i część eksportu” |

**Wpływ kontraktu aplikacji Free (rozdział „Kontrakt aplikacji Free” w `docs/adr/0004-shared-data-and-sync.md`)**

| Aplikacja | Backend | Punkty rozszerzeń | Szyna: publikacja / konsumpcja | Licznik przestrzeni | Cykl życia konta | Kontrole jakości | Krok w planie aplikacji |
|---|---|---|---|---|---|---|---|
| Cloud | FastAPI (Python 3.12) | 6 | tak / tak | raport składowej `cloud`, kwota dynamiczna, `GET /quota` | konsument `identity.account.deleted` + część eksportu | wszystkie | krok „Punkty rozszerzeń Premium” |

## Załącznik — Runbook Nexus Cloud — elementy swoiste (rozwiązanie „Wsparcie i eksploatacja”, `docs/adr/0015-support-and-operations.md`)

Sekcje „Cofnięcie wydania” i „Odtworzenie z kopii” mają treść wspólnego wzoru runbooka z rozwiązania „Wsparcie i eksploatacja” (kopie wyłącznie w ramach automatyzacji zatwierdzonej przez właściciela).

| Sekcja | Treść |
|---|---|
| Usługi | `cloud` (API FastAPI `/api/cloud/v1/`, trasy usługowe, pomiar składowej `cloud`), `cloud-worker` (przekaźnik outboksu, konsumenci, uzgadnianie kwot, sprzątanie przesyłań), `cloud-nextcloud` (FrankenPHP; następca `chmura`), `cloud-nextcloud-cron` (5 min) |
| Porty | według tabeli 0.1: `+0` 9290 (przedsionki 9295, 9297) — API `/api/cloud/v1/*`, `/health/*`; `+1` 9291 (9296, 9298) — port wewnętrzny: `/api/cloud/v1/internal/*`, `/metrics`; `+2` 9292 — Nextcloud (FrankenPHP; przedsionki z puli 9460–9499); nasłuch wyłącznie `127.0.0.1`; Caddy kieruje ruch na `+0` i Nextcloud |
| Magazyny | prawda: pliki `<środowisko>/cloud/uzytkownicy`, baza `nexus_cloud_nextcloud` (dziś `nextcloud`); pomocnicze: `nexus_cloud` (`cloud_accounts`, `device_webdav_credentials`, `upload_sessions`, `service_writes`, `scan_incidents`, `storage_usage_reports`, outbox); Valkey `nexus_cloud` (blokady Nextcloud, jednorazowe `content_url`) |
| Zimny start | PostgreSQL — Valkey i Valkey szyny — `clamav-daemon` — `danaco-nexus-cloud-nextcloud` (`status.php`) — `danaco-nexus-cloud` (`9290/health/ready`) — `danaco-nexus-cloud-worker` — timer cron; przed Photos |
| Rotacja sekretów | sekret webhooków `webhook_listeners`, klucz HMAC `content_url` (podwójny klucz przez 300 s), sekret klienta `nexus-cloud-web` (`user_oidc`), klucz szyfrowania haseł aplikacji usługi (przeszyfrowanie `cloud_accounts`) — `sekrety.py rotuj cloud <nazwa>`; dzisiejszy `chmura-sso-sekret` wygasa z `user_saml` i `forward_auth` w kroku „Przełączenie z Nexus AI i wygaszenia” |
| Operacje typowe | uzgodnienie konta, licznika i kwoty `POST /api/cloud/v1/internal/users/{sub}/reconcile`; skanowanie zaległe `occ files:scan --all`; tryb serwisowy `occ maintenance:mode --on`; ponowienie zdarzeń `nexus-events requeue --group cloud.<rola>` |
| Swoiste awarie | użytkownik przekroczył kwotę (nie awaria — artykuł pomocy); rozjazd licznika z kwotą Nextcloud — `reconcile`; skaner niedostępny — zapis 503; EICAR — `cloud.file.quarantined`, wpis `scan_incidents` |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
