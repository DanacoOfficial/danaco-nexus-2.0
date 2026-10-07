# Architektura — Nexus Cloud (`cloud`)

| Pole | Wartość |
|---|---|
| Dokument | `architektura-cloud.md` (para: `plan-wykonawczy-cloud.md`) |
| Składnik | `cloud` — Nexus Cloud, aplikacja usługowa Free (bez AI) |
| Repozytorium | `nexus-cloud/kod` (repozytorium wewnętrzne aplikacji `nexus-cloud`; w `DanacoGroup/danaco-nexus-2.0` jako `nexus-cloud/` przez git subtree) |
| Pozycja w tabeli składników | `n = 9` (`architektura-nexus.md` rozdz. 0.3); wartości — rozdz. 0 |
| Warstwa | aplikacje Free (warstwa 2): Mail, One, Cloud, Photos, Calendar, Contacts, Password, Wallet, Chat, Search |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `architektura-nexus.md` (rozdz. 0.4 i zał. A): kopertę zdarzeń i tabelę `event_outbox`, nazwy zdarzeń, protokół usunięcia konta i eksportu, prefiksy tras, katalog błędów RFC 9457, odbiorców i zakresy tokenów, kontrolę stanu i metryki, konwencję środowisk, wersje narzędzi (Python 3.12), punkty rozszerzeń Premium (zał. A.8) i regułę „Free bez AI” (łączniki narzędzi agenta `cloud_*` są w `nexus-agent`). Transport zdarzeń, licznik przestrzeni i kontrakt aplikacji Free opisuje `solutions/04-r04.md`. Kontraktów nie powtarza się tutaj; tabela podaje wartości tego składnika.

| Element | Wartość dla `cloud` |
|---|---|
| Identyfikator kodu, pozycja `n` | `cloud`, 9 |
| Repozytorium | `nexus-cloud/kod` |
| Porty | produkcja 9290 (HTTP) / 9291 (wewnętrzny); przedsionek składnika 9295 / 9296; przedsionek ekosystemu 9297 / 9298; procesy dodatkowe — rozdz. 0.1 |
| Konta, bazy, Valkey | `nexus-cloud`, `nexus-cloud-test`, `nexus-cloud-przedsionek`; bazy `nexus_cloud`, `nexus_cloud_test`, `nexus_cloud_przedsionek`; role `nexus_cloud_app`, `nexus_cloud_migrator`; klucze Valkey `cloud:*` |
| Hosty (wariant poddomen) | `cloud.danaco-nexus.pl`, `cloud.test.danaco-nexus.pl`, `cloud.przedsionek.danaco-nexus.pl` |
| Tokeny | `aud` = `nexus-cloud`; zakres aplikacji `nexus.cloud` (= `nexus.cloud.read` + `nexus.cloud.write`, zał. A.3); zakres wewnętrzny `nexus.cloud.internal` z listą `x-nexus-clients`; klienci `nexus-cloud-web` (Nextcloud `user_oidc`), `nexus-cloud-service` |
| Zdarzenia | wydawca `cloud.*` (strumień `nexus:events:cloud`); grupa odbiorcza `cloud.events`; lejek `cloud.premium_extension.viewed` / `.activated` (`POST /api/cloud/v1/premium-extension-events`) |

Architektura i plan są parą (`plan-wykonawczy-cloud.md`); numeracja rozdziałów pochodzi z opracowania źródłowego. Kroki planu mają identyfikatory `cloud.01` …; kroki innych planów zapisuje się `<składnik>.<numer>`, kroki rozwiązań przekrojowych — `r04.R01`, `r04.K01`, `r07.01` … (`architektura-nexus.md` rozdz. 0.5).

### 0.1 Porty składnika

| Przesunięcie | Produkcja | Przedsionek składnika (`-przedsionek`) | Przedsionek ekosystemu (`-test`) | Proces i rola |
|---|---|---|---|---|
| `+0` | 9290 | 9295 | 9297 | API `/api/cloud/v1/*`, `/health/*` |
| `+1` | 9291 | 9296 | 9298 | port wewnętrzny: `/api/cloud/v1/internal/*` (trasy usługowe), `/metrics` |
| `+2` | 9292 | z puli 9460–9499 | z puli 9460–9499 | Nextcloud (FrankenPHP) |

Przesunięcia `+0` i `+1` mają w przedsionkach stałe porty `+5`/`+6` (składnik) i `+7`/`+8` (ekosystem); procesy dodatkowe przedsionków dostają porty z puli 9460–9499 przydzielane w rejestrze składników `nexus-platform/uslugi/skladniki.json` (rozstrzygnięcie 11).

### 0.2 Uzgodnienia z innymi dokumentami

| Sprawa | Ustalenie obowiązujące |
|---|---|
| Magazyn licznika przestrzeni | `nexus-billing` (D-C11, rozdz. 0.5); `nexus-cloud` mierzy składową `cloud`, ustawia kwotę dynamiczną Nextclouda i wystawia `GET /api/cloud/v1/quota` |
| Załączniki czatu | nie w Cloud: przekaz `nexus-chat` z terminem 7 dni (`architektura-chat.md` rozdz. 6.1, decyzja właściciela 04.10.2026); w Cloud wyłącznie kopie zapisane przez odbiorcę w `/Nexus Chat/Zapisane/` (D-C2) |
| Zapis PDF biletów Wallet | trasa usługowa `POST /api/cloud/v1/internal/users/{sub}/files`, klient `nexus-wallet-service`, korzeń `/Wallet/` (D-C10, rozdz. 0.3) |
| Usunięcie konta i eksport | konsument `identity.account.deleted` i `identity.account.export_requested` w grupie `cloud.events`, potwierdzenie `receipts` i część eksportu w `nexus-identity` (rozstrzygnięcia 4 i 5) |
| Przekroczenie przestrzeni | API REST: 429 `limit-planu` (rozstrzygnięcie 8); WebDAV Nextclouda: 507 (zachowanie protokołu) |
| Błędy swoiste Cloud | wyłącznie typy katalogu `architektura-nexus.md` zał. A.2: plik za duży → 413 `za-duze`; plik zainfekowany → 422 `walidacja` (`errors[0].code` = `malware_detected`); plik w koszu albo usunięty → 404 `nie-znaleziono`; wygasła sesja przesyłania → 409 `konflikt` (`conflict` = `state`); osobne typy — decyzja właściciela O-08 (`plan-wykonawczy-nexus.md`) |

### 0.3 Zapis PDF biletów Wallet (D-C10)

Backend Wallet zapisuje PDF trasą usługową Cloud jako klient `nexus-wallet-service` z korzeniem `/Wallet/` (`architektura-wallet.md` rozdz. 3.5); zależność `wallet.07` ← `cloud.12`. Token usługowy ogranicza dostęp do folderu `/Wallet/` i sieci wewnętrznej; interfejs Wallet nie potrzebuje zakresu `nexus.cloud.write`. Odrzucony wariant: zapis z przeglądarki tokenem użytkownika (wymagałby `nexus.cloud.write` w kliencie `nexus-wallet-web`).

| Etap przebiegu Wallet | Wywołanie Cloud | Odpowiedzi | Krok `cloud` |
|---|---|---|---|
| sprawdzenie miejsca (opcjonalne) | `GET /api/cloud/v1/internal/users/{sub}/quota` (klient `nexus-wallet-service`, zakres `nexus.cloud.internal`) → `available_bytes`, `state`, `limit_bytes` — pola jak `GET /api/cloud/v1/quota` (rozdz. 4.5) | 200 | `cloud.12` |
| zapis | `POST /api/cloud/v1/internal/users/{sub}/files` z `X-Target-Path: <pass_id>.pdf`, `Content-Length`, `X-Content-Sha256`, `X-Conflict: fail` (rozdz. 5.2) | 201 `{file_id, path, etag, size_bytes, sha256}`; 413 `za-duze` (limit klienta 10 MB z `service_clients.json`); 429 `limit-planu` przed odczytem treści; 422 `walidacja` (`malware_detected`); 503 `usluga-niedostepna` | `cloud.12` (odrzucenie z góry wymaga kwoty z `cloud.07`) |
| odczyt | `GET /api/cloud/v1/internal/users/{sub}/files/{file_id}/content` | 200/206; 404 `nie-znaleziono` (plik usunięty albo w koszu) → `cloud_file_id = NULL` | `cloud.12` |
| odłączenie przez użytkownika | `DELETE /api/cloud/v1/internal/users/{sub}/files/{file_id}?mode=trash` | 204; 404 traktowane jako stan docelowy | `cloud.12` |
| trwałe usunięcie przepustki (po 30 dniach) | `DELETE …?mode=permanent` — prawo trwałego usuwania klienta `nexus-wallet-service` w `service_clients.json` | 204 | `cloud.12` |

Folder `/Wallet/` zakłada Cloud przy pierwszym zapisie jako korzeń klienta. PDF należy do składowej `cloud` (`solutions/04-r04.md` rozdz. 6.1); Wallet nie raportuje zużycia.

### 0.4 Załączniki czatu (D-C2)

Załączniki rozmów nie leżą w Nexus Cloud (decyzja właściciela 04.10.2026): `nexus-chat` trzyma je w przekazie z terminem 7 dni (`architektura-chat.md` rozdz. 6.1). Odbiorca może zapisać kopię w swoim Nexus Cloud — `nexus-chat` zapisuje ją trasą usługową w `/Nexus Chat/Zapisane/` odbiorcy (miejsce planu odbiorcy; w Free i przy braku miejsca 429 `limit-planu` z propozycją planu).

| Nr | Działanie | Odpowiedź przy błędzie |
|---|---|---|
| 1 | klient: `POST /api/chat/v1/attachments` z `Content-Length`; `nexus-chat` sprawdza `chat.attachment_max_bytes` (`nexus-entitlements`) | 413 `za-duze` |
| 2 | `nexus-chat` → `POST /api/cloud/v1/internal/users/{sender_sub}/files` (klient `nexus-chat-service`, `X-Target-Path: <conversation_id>/<attachment_id>-<nazwa>`, `X-Conflict: rename`) strumieniem, bez pliku tymczasowego po stronie czatu | 429 `limit-planu` z Cloud przekazany klientowi bez zmian; 422 `walidacja` (`malware_detected`); 503 `usluga-niedostepna` z `Retry-After: 30` — wiadomości tekstowe działają |
| 3 | 201 z Cloud `{file_id, etag, size_bytes, sha256}` → wiersz `chat_attachments` (`cloud_file_id`, `state = stored`) | — |
| 4 | wysłanie wiadomości z `attachment_ids` → `state = attached` | — |
| 5 | odbiorca: `GET /api/chat/v1/attachments/{id}` → `nexus-chat` → `GET /api/cloud/v1/internal/users/{sender_sub}/files/{file_id}/content` (`Range`) | stan `unavailable` → 404 `nie-znaleziono` |
| 6 | usunięcie wiadomości u wszystkich albo załącznik nieprzypięty ponad 24 h | `DELETE /api/cloud/v1/internal/users/{sender_sub}/files/{file_id}?mode=permanent` |
| 7 | „Zapisz w Nexus Cloud” u odbiorcy | pobranie przez czat i przesłanie tokenem odbiorcy do `/api/cloud/v1/uploads` (składowa `cloud` odbiorcy) |

### 0.5 Licznik przestrzeni (D-C11)

Magazynem licznika jest `nexus-billing` (`solutions/04-r04.md` D10; `usage_counters`, metryka `storage.bytes`, `platnosci.U05`). `nexus-cloud` nie ma tabel licznika, rezerwacji ani progów; jego zadania:

| Zadanie `nexus-cloud` | Interfejs | Krok |
|---|---|---|
| pomiar składowej `cloud` i raport do `nexus-billing` | `PUT /api/billing/v1/internal/entitlements/{sub}/usage/storage.bytes` `{component: "cloud", value, measured_at}` przez `report_usage` z `nexus-entitlements` (`architektura-platnosci.md` część U 2.6.2) | `cloud.06` |
| kwota dynamiczna Nextclouda | `quota = max(0, limit − Σ składowych innych niż cloud − aktywne rezerwacje storage.bytes)` z `GET /api/billing/v1/entitlements/{sub}` (migawka z `usage.storage.bytes.components`); przeliczenie po `billing.entitlements.changed` i `billing.usage.changed` (grupa `cloud.storage`), nie częściej niż raz na 60 s na konto, uzgodnienie co 15 min (`solutions/04-r04.md` rozdz. 6.3) | `cloud.07` |
| stan przestrzeni dla aplikacji | `GET /api/cloud/v1/quota` (rozdz. 5.1): przydział Cloud, zajętość składowej `cloud`, suma i stan z migawki `nexus-billing`, rozbicie `used_by_source` (pliki, zdjęcia, czat, Wallet, kosz, wersje) | `cloud.06` |

Nie powstają: API `/api/cloud/v1/storage-usage/*`, tabele licznika w `nexus_cloud` (zostaje `storage_usage_reports`, rozdz. 4.4), zdarzenie `cloud.storage_usage.changed`, zakres `nexus.storage.read`, raport rozbicia od `nexus-photos`. Progi 80/100 % publikuje `nexus-billing` (`billing.usage.threshold_reached`, `home.notifier`), zmianę składowej — `billing.usage.changed` (grupa `cloud.storage`). Rozbicie `used_by_source` `nexus-cloud` liczy sam z `oc:size` folderów `/Zdjęcia`, `/Nexus Chat`, `/Wallet` (`PROPFIND` głębokości 0) oraz z kosza i wersji. Zapisy przez Nextcloud egzekwuje kwota, bez rezerwacji `nexus-billing` (rozdz. 4.3). Specyfikacja składowych i test przekrojowy: `r04.R09`.

### 0.6 Kopia profilu Nexus One (D-C13)

Kopia profilu Nexus One to plik w Nexus Cloud użytkownika (WebDAV, folder `Kopie zapasowe/Nexus One/`, ADR-0040 Nexus One), szyfrowany po stronie przeglądarki kluczem z frazy synchronizacji, w składowej `cloud`. Wartości: archiwum ≤ 5 MB (`one.profile_backup.max_archive_bytes`), ≤ 3 kopie na parę urządzenie–profil (`one.profile_backup.max_copies_per_device_profile`), z katalogu cech `nexus-billing`, nie z kodu; rotację wykonuje przeglądarka (`one.18`). Przed kopią automatyczną przeglądarka czyta stan z `GET /api/billing/v1/entitlements/me/usage`; kopia automatyczna jest wstrzymana w stanie `exceeded` albo gdy wolne miejsce (`limit − used`) jest mniejsze niż archiwum, ręczna — po potwierdzeniu w panelu; odpowiedź WebDAV 507 → komunikat z odnośnikiem `/home/storage`. Poświadczenia WebDAV urządzenia: `cloud.15` (`one.17`). Typowe zajęcie: kilkadziesiąt–kilkaset KB na archiwum.

## 1. Cel i miejsce w ekosystemie

Nexus Cloud to magazyn plików użytkownika w Nexus Home. Każde konto Free dostaje:

| Funkcja | Zakres Free |
|---|---|
| Pliki i foldery | przeglądanie, tworzenie folderów, zmiana nazwy, przenoszenie, kopiowanie, pobieranie (także `Range`), paczka ZIP zaznaczonych, ulubione, wyszukiwanie po nazwie |
| Przesyłanie | pojedynczym żądaniem (małe pliki) i wznawialne kawałkami (duże pliki, telefon) |
| Kosz | usunięcie do kosza, przywrócenie, opróżnienie; retencja z ustawień platformy |
| Wersje | lista, pobranie i przywrócenie poprzedniej wersji — dostępność według uprawnienia `cloud.versions` z `nexus-billing` (rozdz. 10, sprawa D-C4) |
| Udostępnianie | link publiczny (podgląd albo edycja, hasło, data wygaśnięcia, etykieta) oraz udostępnienie innemu kontu Nexus (odczyt albo edycja) |
| Przestrzeń | wartość uprawnienia `storage.bytes` z `nexus-billing`, nie z kodu (`architektura-nexus.md` zał. A.14): **Free — 0, bez plików i zdjęć** (wejście do aplikacji pokazuje baner z propozycją planu Personal Standard; pliki i dyski udostępnione przez inne konta są dostępne według uprawnienia nadanego przez właściciela dysku, rozdz. 5.1a); Personal Standard 100 MB, Personal Premium 1 GB, Professional 2 GB, Business 4 GB, Ultra AI 2 GB; **jeden licznik miejsca** — metryka `storage.bytes` (`solutions/04-r04.md` rozdz. 6, D6) ze składowymi `cloud` (pliki, zdjęcia, PDF Wallet), `mail` (w planach płatnych) i `agent_files`; w Free PDF Wallet liczy osobna metryka `wallet.files_bytes` (10 MB); Cloud mierzy i raportuje składową `cloud` i egzekwuje limit kwotą Nextclouda (rozdz. 4) |
| Dostęp z urządzeń | WebDAV (Nexus One, aplikacje Nextcloud na komputerze i telefonie) — według uprawnienia `cloud.desktop_sync` (w Free „tak”, do potwierdzenia właściciela — W5 w `architektura-platnosci.md` część U) |
| Ochrona | skan antywirusowy każdego zapisu z każdej drogi, izolacja kont, limity rozmiaru (`cloud.file_max_bytes`) |

Nexus Cloud nie zawiera AI. Wszystko, co dziś łączy chmurę z agentem (`POST /api/cloud/do-rozmowy`, narzędzia `cloud_browse`, `cloud_import`, `cloud_save` w `backend/nexus/tools/cloud.py`), przechodzi do warstwy Premium jako punkty rozszerzeń (rozdz. 9) i narzędzia `nexus-agent` (`architektura-agent-nexus.md`).

Miejsce w ekosystemie: Cloud jest magazynem prawdy plików i zdjęć (`solutions/04-r04.md` rozdz. 3.1), mierzy składową `cloud` jednego licznika przestrzeni prowadzonego przez `nexus-billing` i egzekwuje limit kwotą Nextclouda (`solutions/04-r04.md` rozdz. 6.3). Korzystają z niego: Nexus Photos (oryginały zdjęć), Nexus One (panel plików, zapis pobrań, szyfrowana kopia profilu — ADR-0040 Nexus One), Nexus Mail (eksport skrzynki do Cloud), Nexus Wallet (PDF biletów w `/Wallet/`, zapis trasą usługową — rozdz. 0.3), Nexus Chat (kopie załączników zapisane przez odbiorcę w `/Nexus Chat/Zapisane/` — rozdz. 0.4), Nexus Search (dokumenty indeksu, `architektura-search.md`), Nexus Home (rozbicie przestrzeni na stronie `/home/storage` z `GET /api/cloud/v1/quota`), w Premium Agent Nexus i Nexus Memory.

## 2. Inwentarz stanu wyjściowego

### 2.1 Nexus AI — co dziś działa

| Element | Ścieżka | Fakty (odczyt kodu) |
|---|---|---|
| API modułu Cloud | `backend/nexus/api/modules/cloud.py` (867 wierszy) | prefiks `/api/cloud`, zależności `oidc_zakres("nexus.cloud.write")`, `require_session`, `wymagaj_uslugi`; trasy po polsku: `/lista`, `/info`, `/miejsce`, `/szukaj`, `/ulubione`, `/pobierz`, `/zip`, `/miniatura`, `/folder`, `/zmien-nazwe`, `/przenies`, `/usun`, `/kosz`, `/kosz/przywroc`, `/wersje`, `/wersje/pobierz`, `/wersje/przywroc`, `/udostepnienia` (GET, POST, PATCH, DELETE), `/plik` (PUT z `If-Match` i wykrywaniem konfliktu 412), `/przesylanie` (start, kawałek, zakończ, anuluj; `MAX_CHUNK_BYTES` = 100 MB), `/do-rozmowy` (import do rozmowy agenta), `/synchronizacja` (adres serwera, kod QR, linki do aplikacji Nextcloud) |
| Klient Nextcloud | `backend/nexus/cloud_service.py` (703 wiersze), klasa `CloudService` | WebDAV (`PROPFIND`, `SEARCH`, `REPORT` ulubionych, `MKCOL`, `MOVE`, `COPY`, `DELETE`), kosz i wersje przez DAV, udostępnienia przez OCS, podgląd `index.php/core/preview`, przesyłanie kawałkami Nextcloud chunking v2 (`upload_start`, `upload_chunk`, `upload_finish`, `upload_abort`); XML przez `defusedxml` |
| Konta Nextcloud klientów | `backend/nexus/chmura_konta.py` (426 wierszy) | dwa tryby: **konto techniczne** `admin` z folderami `/Konta/<owner>` (rozdział tylko ścieżką) albo **własne konto** `nexus-<owner.hex>` dla planów z `synchronizacja=True`; zakładanie przez `occ user:add` (`occ_uslugi` → `deploy/chmura/occ.sh`), hasło w pliku 0600 w `Settings.chmura_konta_dir`, limit przez `occ user:setting <uid> files quota "<n> MB"`, przeniesienie plików i kalendarzy z konta technicznego (`przenies_pliki`, `przenies_kalendarze`), `uzgodnij_limit_po_zmianie_planu` po zdarzeniu subskrypcji |
| Hasła WebDAV urządzeń | `backend/nexus/oidc/chmura.py`, model `OidcHasloChmury` (`backend/nexus/models/oidc.py`, tabela `oidc_hasla_chmury`), trasa `POST /api/nexus-one/chmura/dostep` (`backend/nexus/api/modules/nexus_one.py`) | hasło aplikacji z `occ user:auth-tokens:add` na urządzenie Nexus One; cofanie przy unieważnieniu rodziny tokenów, usunięciu konta i co godzinę (`cofnij_oznaczone`) |
| Limity planu | `backend/nexus/platnosci/uprawnienia.py` (`Limity.przestrzen_mb`, `Limity.synchronizacja`), `backend/nexus/platnosci/plany.py` | przestrzeń i synchronizacja zaszyte w katalogu planów (`przestrzen_mb=1_024`/`2_048`, `probny_przestrzen_mb=100`); wersje i synchronizacja jako funkcje planów płatnych |
| Jeden licznik w zalążku | `backend/nexus/api/files.py` (`zajete_miejsce`, wiersze 81–96, blokada `_blokada_przestrzeni` 99–106) | suma `StoredFile.size` + `Skrzynka.uzyte_bajty`; blokada działa tylko w jednym procesie — model `solutions/04-r04.md` rozdz. 6 zastępuje ją rezerwacjami |
| Usuwanie konta | `backend/nexus/usuwanie_konta.py` | kroki „hasła chmury Nexus One” i „chmura” (`_usun_chmure`) po transakcji bazodanowej (naprawa z audytu 06) |
| Wdrożenie Nextcloud | `deploy/chmura/` (`README.md`, `Caddyfile.szablon`, `php.szablon/nextcloud.ini.szablon`, `konfiguracja.sh`, `occ.sh`, `przedsionek.sh`, `sprawdz-sso-sekret.sh`, `sso-sekret.caddy`) | Nextcloud 34 na FrankenPHP (`/danaco/uslugi/frankenphp`), produkcja `127.0.0.1:8940` (`cloud.danaco-nexus.pl`), przedsionek `127.0.0.1:8945` (`test.danaco-nexus.pl/chmura/`); PostgreSQL 5433 (bazy `nextcloud`, `nextcloud_test`); Valkey baza 1 na produkcji; `skeletondirectory` puste |
| Logowanie jednokrotne | `deploy/chmura/konfiguracja.sh` (sekcja `user_saml`), `deploy/chmura/sso-sekret.caddy`, `deploy/caddy/danaco-nexus.caddy` (blok `cloud.` i `test.`), `backend/nexus/api/auth.py` (`GET /api/auth/sso`) | Caddy hosta `forward_auth` → `/api/auth/sso` → nagłówek `X-Nexus-User`; `user_saml` w trybie `environment-variable` (`HTTP_X_NEXUS_USER`), nagłówek przepuszczany tylko z sekretem `X-Nexus-Sekret` |
| Jednostki | `deploy/systemd/szablony/danaco-nexus-chmura.service.szablon`, `danaco-nexus-chmura-cron.{service,timer}.szablon`, wersje `-przedsionek` | stan 2026-10-03: `danaco-nexus-chmura.service` i `danaco-nexus-chmura-test.service` aktywne; cron co 5 min (produkcja) i 15 min (przedsionek) |
| Interfejs | `frontend/src/modules/cloud/` (`CloudPage.tsx`, `ListaChmury.tsx`, `PodgladChmury.tsx`, `EdycjaObrazuChmury.tsx`, `SyncPanel.tsx`, `dialogs.tsx`, `api.ts`, `index.tsx`; 2334 wiersze) + testy `__tests__/` (`CloudPage.test.tsx`, `EdycjaObrazuChmury.test.ts`, `kontener.test.ts`, `udostepnianie.test.tsx`) | React PWA; edycja PNG/JPEG z zapisem `PUT /api/cloud/plik` z `If-Match` |
| Testy zaplecza | `backend/tests/test_cloud.py`, `test_chmura_konta.py`, `test_chmura_klient.py`, `test_biuro_cloud.py` | podstawa testów kontraktowych nowego API |

Stan danych w `/danaco-projects/danaco-nexus-1.0/nexus/produkcja/uzytkownicy` (odczyt 2026-10-03):

| Katalog | Stan |
|---|---|
| `chmura/` (dane Nextcloud produkcji) | 72 MB; jedno konto `admin` (pliki przykładowe Nextcloud, `Documents`, `Photos`, `Kopie zapasowe`) |
| `chmura/admin/files/Konta` | pusty — żaden klient nie ma plików w trybie konta technicznego |
| `chmura-konta/` | pusty — żaden klient nie ma własnego konta Nextcloud `nexus-<id>` |

Wniosek: przejście na model „jedno konto Nextcloud na użytkownika” nie wymaga przenoszenia plików klientów; dotyczy wyłącznie konta właściciela (`admin`) i danych testowych przedsionka.

Aplikacje Nextcloud obecne w instalacji produkcji (`produkcja/dane/nextcloud/nextcloud/apps`): m.in. `files_versions`, `files_trashbin`, `files_sharing`, `photos`, `user_saml`, `webhook_listeners`, `oauth2`, `files_external`, `user_ldap`, `federation`, `federatedfilesharing`, `encryption`, `app_api`, `twofactor_totp`, `bruteforcesettings`, `theming`. Brak `files_antivirus`, `user_oidc`, `memories`, `recognize`. Aplikacja `webhook_listeners` jest w paczce Nextcloud 34, ale nie jest włączona (`deploy/chmura/konfiguracja.sh` włącza tylko `user_saml`; fakt potwierdzony też w `solutions/04-r04.md` rozdz. 2).

Usługi serwera istotne dla Cloud: `clamav-daemon` aktywny (gniazdo `/var/run/clamav/clamd.ctl`, `MaxFileSize 25M`, `StreamMaxLength 25M`, `/etc/clamav/clamd.conf`), współdzielony z `clamav-milter` poczty.

### 2.2 Nexus One — wzorce z `nexus-one-1/nexus-cloud` i decyzje

`nexus-cloud` (NestJS 12 na Fastify, PostgreSQL przez Drizzle, magazyn S3, `service/src/{files,shares,scanning,storage,plans,backups,avatars}`) jest wycofany decyzją ADR-0042 Nexus One. Ocena wzorców:

| Wzorzec | Gdzie w `nexus-cloud` | Fakt | Decyzja | Uzasadnienie |
|---|---|---|---|---|
| Przesyłanie wznawialne („tus”) | `service/src/files/uploads.service.ts`, ADR-0024 | **To nie jest protokół tus.** Usługa ma własny protokół części: `POST /v1/uploads`, `PUT /v1/uploads/:id/parts/:n`, `GET /v1/uploads/:id` (stan części), `POST …/complete`; części 8 MiB na S3 multipart, stan w PostgreSQL | **Odrzucić serwer tus i własny magazyn części. Przyjąć kształt API ze stanem części (`GET` z listą przyjętych kawałków) jako usługę pośrednią w `nexus-cloud` nad Nextcloud chunking v2.** | Nextcloud chunking v2 już działa w `cloud_service.py` (`/remote.php/dav/uploads/<uid>/<id>`) i obejmuje kwotę, wersje i skan. Brakuje tylko odczytu przyjętych kawałków do wznowienia — daje go `PROPFIND` na katalogu przesyłania. Protokół tus wymagałby drugiego magazynu tymczasowego poza kwotą Nextcloud i osobnej biblioteki klienckiej. |
| Wersje plików | `service/src/files/versions.service.ts`, tabela `file_versions`, retencja z `GET /v1/plans` (`fileVersionsRetentionDays`) | licznik miejsca obejmuje wszystkie wersje | **Odrzucić implementację. Przyjąć zasadę „retencja z konfiguracji, nie z kodu” i przenieść ją do Nextcloud** (`files_versions`, `versions_retention_obligation`). | Nextcloud wersjonuje zapisy z każdej drogi (WebDAV, klienci synchronizacji, API). Retencja `versions_retention_obligation` jest globalna dla instancji; dostępność wersji w interfejsie i API zależy od uprawnienia `cloud.versions` (`nexus-billing`), a nie od kodu. |
| Skan antywirusowy ClamAV | `service/src/scanning/clamav.ts`, ADR-0024 (`zINSTREAM` w tym samym przebiegu co SHA-256, fail-closed, 503 przy niedostępnym skanerze) | skan tylko dla plików przechodzących przez usługę | **Przyjąć zasadę fail-closed. Przenieść do Nextcloud jako aplikację `files_antivirus` w trybie gniazda demona** (`/var/run/clamav/clamd.ctl`); trasy usługowe (rozdz. 5.1) dodatkowo skanują strumień `zINSTREAM` przed zapisem. | Skan w usłudze pośredniej pomijałby zapisy WebDAV z Nexus One i aplikacji Nextcloud. `files_antivirus` skanuje każdy zapis do magazynu plików. Demon ClamAV już działa na serwerze. Fail-closed weryfikuje krok `cloud.11`; gdy ustawienie aplikacji tego nie zapewnia, blokadę zapisu przy niedziałającym demonie realizuje kontrola gotowości `nexus-cloud` (`/health/ready` = 503, trasy zapisu 503 `usluga-niedostepna`). |
| Szyfrowanie w spoczynku SSE-S3 | `service/src/storage/object-storage.ts`, ADR-0024 | wymaga magazynu S3 | **Odrzucić.** Moduł `encryption` Nextcloud pozostaje wyłączony. | Brak S3 w ekosystemie; szyfrowanie po stronie serwera Nextcloud zwiększa rozmiar plików (narzut liczony do miejsca planu) i psuje podglądy; ochrona nośników należy do `platforma` (szyfrowanie dysku), a dane wrażliwe Nexus One (kopia profilu) są szyfrowane po stronie przeglądarki już dziś (ADR-0040). |
| Linki udostępniania (token 192 bity jako SHA-256, hasło Argon2id, wygaśnięcie) | `service/src/shares/shares.service.ts` | — | **Odrzucić implementację dla Cloud, przyjąć wymagania jako konfigurację Nextcloud:** obowiązkowa data wygaśnięcia z wartością domyślną, hasło opcjonalne, ochrona przed odgadywaniem (`bruteforcesettings`). Dla Photos — przyjąć wzorzec w kodzie `nexus-photos` (`architektura-photos.md` rozdz. 7). | Linki publiczne Nextcloud działają i są używane (`create_share` w `cloud_service.py`); podwójny system linków plików byłby sprzeczny z jednym magazynem prawdy. Photos potrzebuje linków do albumów i renderowania bez lokalizacji, czego Nextcloud nie daje. |
| Kopie profilu przeglądarki | `service/src/backups/` | — | **Odrzucić API kopii.** Kopia profilu Nexus One pozostaje plikiem w Cloud użytkownika na WebDAV (ADR-0040), z retencją po stronie przeglądarki. | Jeden magazyn plików; odpowiedź na wymaganie `architektura-one.md` — rozdz. 0.6. |
| Awatary kont | `service/src/avatars/` | API wewnętrzne dla Nexus Account | **Odrzucić — należy do `tozsamosc`/`home`** (profil Nexus Home, `home.04`). | Awatar jest atrybutem tożsamości, nie pliku użytkownika. |
| Licznik zajętości w transakcji z wersją | ADR-0024 | — | **Przyjąć zasadę jednego licznika, implementacji nie przenosić**: licznikiem jest metryka `storage.bytes` w `nexus-billing` (`solutions/04-r04.md` D10, `platnosci.U05`); `nexus-cloud` raportuje składową `cloud` z pomiarem znakowanym czasem (`measured_at`, starszy pomiar → 409 `konflikt`). | Jedno źródło wartości; kwota dynamiczna Nextclouda i rezerwacje `nexus-billing` zastępują blokadę jednoprocesową z `api/files.py`. |
| Problem+json, OpenAPI, typowany klient | `service/src/common/problem.ts`, `packages/api-client` | — | **Przyjąć** (RFC 9457 według rozstrzygnięcia 8 — typy z katalogu `nexus-platform/contracts/problemy.json`; klient TS `@nexus/cloud-api-client` generowany z OpenAPI FastAPI, `meta/openapi.json` w artefakcie). | Wspólny kontrakt dla `nexus-photos`, `nexus-one`, `nexus-home`. |

## 3. Repozytorium `nexus-cloud` i moduły

### 3.1 Drzewo katalogów

```
nexus-cloud/
├── README.md
├── extensions/premium.json              # deklaracja punktów rozszerzeń (format architektura-nexus.md zał. A.8)
├── apps/nextcloud/                         # instancja Nextcloud (z nexus-ai/deploy/chmura)
│   ├── Caddyfile.szablon              # FrankenPHP
│   ├── php/nextcloud.ini.szablon
│   ├── configure.sh                   # z konfiguracja.sh: baza, instalacja, ustawienia systemowe, aplikacje
│   ├── occ.sh                         # occ z uprawnieniami usługi
│   ├── apps-enabled.txt               # wykaz aplikacji włączonych; pozostałe wyłączane przez configure.sh
│   ├── przedsionek.sh                 # z deploy/chmura/przedsionek.sh: instancja przedsionka
│   └── checks/                        # testy instancji (OIDC, antywirus, kwota, aplikacje wyłączone, izolacja przedsionka)
├── apps/api/                           # usługa API /api/cloud/v1 (Python 3.12, FastAPI, szkielet `solutions/04-r04.md` rozdz. 15.3)
│   ├── pyproject.toml, uv.lock
│   ├── src/nexus_cloud/
│   │   ├── app.py                     # aplikacja FastAPI: port API 9290 (/api/cloud/v1/*, /health/*),
│   │   │                              # port wewnętrzny 9291 (/api/cloud/v1/internal/*, /metrics)
│   │   ├── settings.py                # zmienne środowiskowe walidowane przy starcie (`solutions/04-r04.md` S14)
│   │   ├── auth.py                    # tokeny JWKS nexus-identity (nexus-identity-client), zakresy, klienci usługowi
│   │   ├── api/                       # files.py, uploads.py, trash.py, versions.py, shares.py, favorites.py, quota.py,
│   │   │                              # devices.py, search_documents.py, premium_extension_events.py
│   │   ├── internal/                  # service_files.py, accounts.py, nextcloud_events.py, account_deletions.py, reconcile.py
│   │   ├── nextcloud/                 # webdav.py (z cloud_service.py), ocs.py, provisioning_api.py, previews.py, occ.py
│   │   ├── accounts/                  # provisioning.py (z chmura_konta.py), credentials.py (z oidc/chmura.py)
│   │   ├── storage/                   # składowa cloud licznika nexus-billing (`solutions/04-r04.md` rozdz. 6): measurement.py (PROPFIND),
│   │   │                              # reporting.py (report_usage), allowance.py (kwota dynamiczna), breakdown.py (used_by_source)
│   │   ├── scanning/                  # clamd.py (zINSTREAM dla tras usługowych), incidents.py
│   │   ├── events/                    # bridge.py (webhooki Nextcloud → event_outbox), consumers.py (grupy cloud.events, cloud.storage)
│   │   ├── lifecycle/                 # deletion.py (konsument `identity.account.deleted`, `solutions/04-r04.md` rozdz. 7.1), export.py (część cloud, `solutions/04-r04.md` rozdz. 7.3)
│   │   ├── search/                    # documents.py (SearchDocument `architektura-search.md`), signed_content.py (content_url)
│   │   ├── db/                        # models.py, migrations/ (Alembic, tylko dodające)
│   │   └── worker.py                  # przekaźnik outboksu, konsumenci, pomiar i raport składowej cloud, kwota dynamiczna, sprzątanie przesyłań
│   └── tests/                         # jednostkowe, kontraktowe (z backend/tests/test_cloud*.py), conformance `solutions/04-r04.md`
├── apps/web/                               # moduł interfejsu Cloud (React + Vite, `@nexus/design-react`, slot punktów rozszerzeń z `@nexus/design-shell`)
│   ├── src/                           # z frontend/src/modules/cloud
│   └── e2e/                           # Playwright: przedsionek repozytorium, premium-free-guard.spec.ts (generowany)
├── packages/cloud-api-client/         # @nexus/cloud-api-client (OpenAPI → TS)
└── deploy/
    ├── systemd/                       # szablony jednostek (rozdz. 12)
    └── caddy/nexus-cloud.caddy        # plik tras składnika (`architektura-platforma.md` część E 5.3, `platforma.E15`)
```

### 3.2 Technologie i uzasadnienie

| Warstwa | Technologia | Uzasadnienie z istniejącego kodu |
|---|---|---|
| Magazyn plików, WebDAV, kosz, wersje, udziały | Nextcloud 34 na FrankenPHP, PostgreSQL (klaster platformy), Valkey | produkcyjne od wdrożenia `deploy/chmura`; obsługa klientów synchronizacji na komputerach i telefonach |
| Usługa API i składowa licznika | Python 3.12, FastAPI, `httpx`, `defusedxml`, SQLAlchemy 2 + Alembic, `segno` (QR), `nexus-events` (`solutions/04-r04.md` rozdz. 5.11), `nexus-entitlements` (`platnosci.U07`: migawka uprawnień, `report_usage`), `nexus-identity-client` (`tozsamosc.07`), `nexus-app-contract` (zdrowie, cykl życia konta, strażnik wyjścia) | ten sam stos co `cloud.py`, `cloud_service.py`, `chmura_konta.py` — przeniesienie bez przepisywania logiki WebDAV i OCS; wybór stosu należy do aplikacji (`solutions/04-r04.md` rozdz. 15): zostaje Python |
| Interfejs | React + Vite, `@nexus/design-react` i `@nexus/design-shell` (`design.06`, `design.10`; komponent slotu punktów rozszerzeń z `@nexus/design-shell`), osadzenie w powłoce Nexus Home | przeniesienie `frontend/src/modules/cloud` |
| Skan | ClamAV (`clamav-daemon`) przez `files_antivirus` i `zINSTREAM` w trasach usługowych | demon działa na serwerze |
| Zdarzenia | `webhook_listeners` Nextcloud → most w `nexus-cloud` (`events/bridge.py`) → `event_outbox` → Valkey Streams `nexus:events:cloud` (`solutions/04-r04.md` rozdz. 5.8, `r04.R08`) | aplikacja obecna w paczce; obejmuje zapisy z każdej drogi |

### 3.3 Moduły

| Moduł | Odpowiedzialność |
|---|---|
| Instancja Nextcloud (`nextcloud/`) | instalacja i konfiguracja idempotentna (`configure.sh`), wykaz aplikacji włączonych: `files`, `dav`, `files_sharing`, `files_trashbin`, `files_versions`, `files_antivirus`, `user_oidc`, `webhook_listeners`, `bruteforcesettings`, `theming`, `provisioning_api`, `files_downloadlimit`, `viewer`, `text`; wyłączone: `photos` (`architektura-photos.md` rozdz. 3), `files_external`, `user_ldap`, `federation`, `federatedfilesharing`, `sharebymail`, `encryption`, `app_api`, `appstore`, `dashboard`, `weather_status`, `survey_client`, `firstrunwizard`, `recommendations`, `user_saml` (po przejściu na OIDC) |
| Zakładanie kont (`accounts/provisioning.py`) | jedno konto Nextcloud na użytkownika, `uid` = `sub` tokenu Nexus Home; zakładanie po zdarzeniu `identity.account.created` (grupa `cloud.events`) i leniwie przy pierwszym żądaniu API z zakresem `nexus.cloud.write`; publikacja `cloud.account.provisioned`; logowanie interaktywne do Nextcloud (Login Flow v2) przez `user_oidc` z klientem `nexus-cloud-web` (`architektura-tozsamosc.md` A.4); brak konta technicznego z folderami `/Konta/<owner>` |
| Składowa `cloud` licznika (`storage/`) | licznik prowadzi `nexus-billing` (`solutions/04-r04.md` D10, `platnosci.U05`); moduł mierzy zajętość konta Nextcloud, raportuje składową `cloud` (`PUT /api/billing/v1/internal/entitlements/{sub}/usage/storage.bytes`), ustawia kwotę dynamiczną Nextclouda po `billing.entitlements.changed` i `billing.usage.changed` (grupa `cloud.storage`), liczy rozbicie `used_by_source` dla `GET /api/cloud/v1/quota`; tabela `storage_usage_reports`; szczegóły rozdz. 4 |
| API `/api/cloud/v1/` (`api/`) | pliki, foldery, przesyłanie, kosz, wersje, udostępnianie, ulubione, wyszukiwanie po nazwie, miniatury, stan przestrzeni (`/quota`), poświadczenia WebDAV urządzeń, trasa zdarzeń lejka Premium (`/premium-extension-events`) |
| Trasy usługowe (`internal/service_files.py`) | zapis, odczyt, metadane, listowanie, foldery i usunięcie pliku w imieniu użytkownika tokenem usługowym dla Mail, Wallet, Chat, Photos — na porcie wewnętrznym, z odrzuceniem z góry przy braku miejsca i skanem (rozdz. 5.2) |
| WebDAV | Nextcloud `remote.php/dav/files/<uid>/` z hasłem aplikacji urządzenia (Nexus One, aplikacje Nextcloud); bez proxy przez usługę API |
| Przesyłanie wznawialne (`api/uploads.py`) | warstwa nad Nextcloud chunking v2: start, kawałek, stan przyjętych kawałków, zakończenie, anulowanie; metadane sesji w `upload_sessions` do sprzątania |
| Skan antywirusowy (`scanning/`) | `files_antivirus` (tryb `daemon socket`), akcja dla zainfekowanych: usunięcie i wpis w `scan_incidents`; `zINSTREAM` przed zapisem w trasach usługowych; zdarzenie `cloud.file.quarantined` |
| Most i zdarzenia (`events/`) | odbiór webhooków Nextcloud (`POST /api/cloud/v1/internal/nextcloud-events`, sekret z pliku 0600), mapowanie na typy z rejestru `solutions/04-r04.md` rozdz. 5.10, zapis do `event_outbox` (DDL `architektura-nexus.md` zał. A.5), przekaźnik do `nexus:events:cloud`; zapis i usunięcie pliku oznaczają konto do pomiaru składowej `cloud` (bez konsumowania własnego strumienia); konsumenci grup `cloud.events` i `cloud.storage` z `processed_events` |
| Cykl życia konta (`lifecycle/`) | usuwanie jako konsument `identity.account.deleted` (grupa `cloud.events`, rozstrzygnięcie 4) i eksport po `identity.account.export_requested` (rozstrzygnięcie 5) — rozdz. 6.3 |
| Dokumenty dla indeksu Search (`search/`) | `GET /api/cloud/v1/internal/search-documents…` według kontraktu `architektura-search.md` 3.3 z podpisanym `content_url` i filtrem `path_prefix` (rozdz. 5.4) |
| Punkty rozszerzeń (`extensions/premium.json`, `api/premium_extension_events.py`) | deklaracja w formacie `architektura-nexus.md` zał. A.8, trasa `POST /api/cloud/v1/premium-extension-events`, zdarzenia lejka `cloud.premium_extension.viewed` / `.activated` (rozdz. 9) |

### 3.4 Szkielet usługi (kontrakt `solutions/04-r04.md` rozdz. 15.3)

| Wymóg `solutions/04-r04.md` | Rozwiązanie w `nexus-cloud` |
|---|---|
| S1–S2 tokeny i plan | `nexus-identity-client` (`tozsamosc.07`): ES256, JWKS, `aud` = `nexus-cloud`; `sub`, `nexus_plan`, `nexus_active`, zakresy; brak zakresu → 403 `brak-uprawnien`; uprawnienie niedostępne w planie → 402 `wymagany-premium` |
| S3 błędy | wyłącznie `application/problem+json` z katalogu `nexus-platform/contracts/problemy.json` (`https://danaco-nexus.pl/problemy/<kod>`, `request_id`); 429 `limit-planu`; typy Cloud z katalogu: `za-duze` (413), `walidacja` (422, `code` = `malware_detected`), `konflikt` (409, wygasła sesja przesyłania), `usluga-niedostepna` (503), `nie-znaleziono` (404, także plik w koszu); osobne typy — decyzja właściciela O-08 |
| S4 kursory | `limit` ≤ 200, `cursor` podpisany HMAC; dla folderów Nextcloud kursor = (`name`, `fileid`) |
| S5 współbieżność | `ETag` = etag Nextcloud; `If-Match` na `PUT /files/content`, `PATCH /files`, `POST /files/delete` → 412 `warunek-niespelniony` |
| S7 zdrowie (rozstrzygnięcie 10) | **`GET /health/live`** (proces żyje, bez zależności) i **`GET /health/ready?rodzaj=lekka|ciezka`** na porcie usługi 9290, Caddy nie wystawia `/health/*` (`architektura-platforma.md` część E 6.3), odpowiedź `{skladnik, wersja, kontrole: [{nazwa, ok, ostrzezenie, szczegoly}]}`; kontrole: PostgreSQL `nexus_cloud`, Nextcloud `status.php` → `installed:true, maintenance:false`, JWKS, Valkey szyny, gniazdo `clamd` (`PING`), opóźnienie grup `cloud.events` i `cloud.storage` (> 300 s ostrzeżenie, > 1800 s `ok=false`), wiek `event_outbox` (> 30 min `ok=false`), wpisy w strumieniach martwych (ostrzeżenie); `rodzaj=ciezka` dodatkowo zapis i odczyt pliku próbnego w koncie technicznym przedsionka; `doctor` (`platforma.E17`) i test dymny potoku czytają `ready?rodzaj=lekka` |
| S8 metryki | `/metrics` na porcie wewnętrznym 9291, nie na porcie API; metryki szyny, `nexus_cloud_usage_reports_total{result}`, `nexus_cloud_scan_total{result}`, `nexus_cloud_quota_apply_seconds` |
| S9 korelacja | `X-Request-Id` → `request_id` w kopercie zdarzenia, `traceparent` przenoszony |
| S10–S13 | biblioteka szyny (`r04.R04`); konsument `identity.account.deleted` (grupa `cloud.events`) i konsument `identity.account.export_requested` z `delete_user_data`/`export_user_data` (`r04.R10`, `r04.R11`); składowa licznika przez `report_usage` z `nexus-entitlements`, obsługa 429 `limit-planu`; trasa `premium-extension-events` i strażnik wyjścia `NEXUS_PREMIUM_EGRESS_GUARD` (`r04.K05`) |
| S14 sekrety | `*_FILE` z `$CREDENTIALS_DIRECTORY` (`LoadCredential`, `platforma.E16`) |
| S15 OpenAPI | `meta/openapi.json` w artefakcie, klient `@nexus/cloud-api-client` |

## 4. Jeden licznik przestrzeni — składowa `cloud` (licznik: `nexus-billing`, `solutions/04-r04.md` D10)

### 4.1 Podział pracy

| Sprawa | Rozstrzygnięcie |
|---|---|
| Magazyn licznika | `nexus-billing`: `usage_counters(sub, metric, component)`, metryka `storage.bytes`, rezerwacje, progi 80/100% (`architektura-platnosci.md` część U 2.10, krok `platnosci.U05`; `solutions/04-r04.md` rozdz. 6.1, D6). W `nexus-cloud` nie ma tabel licznika, rezerwacji ani progów |
| Składowe `storage.bytes` (`solutions/04-r04.md` rozdz. 6.1) | `cloud` (raportuje `nexus-cloud`), `mail` (raportuje `nexus-mail`, `solutions/04-r04.md` D10 = D-C1), `agent_files` (raportuje `nexus-agent`). Bez składowej `chat` (`solutions/04-r04.md` rozdz. 3.1 = D-C2) i bez składowej Photos (oryginały są plikami Cloud) |
| Rola `nexus-cloud` | (1) pomiar i raport składowej `cloud`; (2) kwota dynamiczna Nextclouda (`solutions/04-r04.md` D10); (3) `GET /api/cloud/v1/quota` — przydział Cloud i rozbicie na Pliki, Zdjęcia, Czat, Wallet, kosz, wersje |
| Krok `r04.R09` | zostaje w `solutions/04-r04.md` (3 osd: specyfikacja składowych, test przekrojowy `conformance/storage`); wykonanie po stronie Cloud: `cloud.06`, `cloud.07` (5,5 osd) |
| Styk z `platnosci` | `nexus-cloud` wysyła wyłącznie składową `cloud` metryki `storage.bytes` (D-C6); Nexus Home czyta sumę i składowe z `GET /api/billing/v1/entitlements/me/usage` (`architektura-platnosci.md` część U 2.6.1), rozbicie składowej `cloud` — z `GET /api/cloud/v1/quota` |

### 4.2 Pomiar i raport składowej `cloud`

| Element | Zasada |
|---|---|
| Pomiar | WebDAV `PROPFIND` `quota-used-bytes` konta (`cloud_service.py::quota`) |
| Wyzwalacze | zapis, usunięcie, przywrócenie i opróżnienie kosza zgłoszone przez most webhooków (`events/bridge.py`) oznaczają konto (`storage_usage_reports.pending_since`); pomiar po 30 s opóźnienia zbiorczego na konto; uzgodnienie wszystkich kont aktywnych w ostatniej dobie co 15 min (`solutions/04-r04.md` rozdz. 6.1) |
| Raport | `PUT /api/billing/v1/internal/entitlements/{sub}/usage/storage.bytes` `{"component": "cloud", "value": <bajty>, "measured_at": "<RFC 3339>"}` przez `report_usage` z `nexus-entitlements` (`platnosci.U07`), token `client_credentials` klienta `nexus-cloud-service`, zakres `nexus.billing.internal`; wysyłany, gdy zmiana ≥ 1 MB względem ostatniego raportu albo przy uzgodnieniu; 409 `konflikt` (pomiar starszy niż zapisany) → pominięcie bez ponawiania; `nexus-billing` niedostępny → `pending_since` zostaje, ponowienie z wykładniczym odstępem 30 s–15 min |
| Rozbicie `used_by_source` | `PROPFIND` głębokości 0 z `oc:size` folderów `/Zdjęcia`, `/Nexus Chat`, `/Wallet`, `/Nexus Mail`, `/Kopie zapasowe/Nexus One` oraz kolekcji `trashbin` i `versions`; `files` = `quota-used-bytes` − pozostałe pozycje wliczone do `quota-used-bytes`; wynik w `storage_usage_reports.breakdown` (jsonb), bez raportu do `nexus-billing` (rozbicie informacyjne) |
| Foldery źródłowe zdjęć spoza `/Zdjęcia` | liczone jako `files` (rozbicie dotyczy wyłącznie folderu domyślnego) |

NIEZNANE — do sprawdzenia w `cloud.07`: czy `quota-used-bytes` Nextcloud 34 obejmuje kosz i wersje (`solutions/04-r04.md` rozdz. 6.1 przyjmuje „poza `quota-used-bytes`” jako założenie). Warianty: (A) nie obejmuje — kosz i wersje poza składową `cloud`, Nextcloud sam ogranicza je do 50% wolnego miejsca konta, `used_by_source.trash` i `.versions` informacyjnie; (B) obejmuje — w składowej `cloud`. Rekomendacja: przyjąć wynik pomiaru bez zmiany kodu; wynik zapisany w `README.md` repozytorium i przekazany do `solutions/04-r04.md` rozdz. 6.1.

### 4.3 Kwota Nextclouda i egzekwowanie (`solutions/04-r04.md` rozdz. 6.3, D8)

| Element | Zasada |
|---|---|
| Limit | `storage.bytes` z migawki `GET /api/billing/v1/entitlements/{sub}` (`platnosci.U04`, zakres `nexus.billing.internal`) przez `nexus-entitlements`; w kodzie brak stałych limitów (kontrola w bramce `rg -n "52428800|50 \* 1024" service/src` → 0) |
| Kwota Nextclouda (twarda) | `quota = max(0, limit − Σ składowych innych niż cloud − aktywne rezerwacje storage.bytes)` z pól `usage.storage.bytes.components` i `reserved` migawki; ustawiana przez API provisioning Nextclouda (`PUT /ocs/v1.php/cloud/users/{uid}`, klucz `quota`; `solutions/04-r04.md` rozdz. 6.3 podaje `occ user:setting` — skutek ten sam, API nie wymaga procesu PHP CLI na żądanie); obejmuje WebDAV, klienta desktop i aplikacje Nextcloud |
| Wyzwalacze przeliczenia | grupa `cloud.storage`: `billing.entitlements.changed` (zmiana planu, limitu) i `billing.usage.changed` (`{metric, component, used, limit}`, `architektura-platnosci.md` część U, `platnosci.U06`); nie częściej niż raz na 60 s na konto; uzgodnienie co 15 min dla kont z przeliczeniem starszym niż 15 min |
| Zapisy przez API i trasy usługowe | odrzucenie z góry: deklarowany rozmiar (`size` w `POST /uploads`, `Content-Length` w `PUT /files/content` i w trasie usługowej) > `quota-available-bytes` konta → 429 `limit-planu` bez przyjęcia treści; równoległe strumienie rozstrzyga kwota Nextclouda przy składaniu pliku (507 z Nextclouda przekazany w tej samej postaci). Rezerwacji `nexus-billing` Cloud nie używa — `solutions/04-r04.md` rozdz. 6.3 zastrzega je dla zapisów omijających kwotę magazynu |
| Kwota Stalwarta | bez zmian (`solutions/04-r04.md` rozdz. 6.3): ustawia Mail |
| Odpowiedź | 413 `za-duze` dla pliku ponad `cloud.file_max_bytes`; 429 `limit-planu` według schematu `solutions/04-r04.md` rozdz. 6.3 (`limit_name: "storage.bytes"`, `limit`, `used`, `requested`, `manage_url: "/home/storage"`) |
| Konto przechodzące na Free z plikami albo na plan z mniejszym miejscem (`architektura-nexus.md` zał. A.14) | stan `exceeded` w `nexus-billing`: kwota Nextclouda 0 — przesyłanie, kopiowanie, przywracanie z kosza odmawiane; pobieranie, usuwanie, przenoszenie, udostępnianie działają (`solutions/04-r04.md` rozdz. 6.4); `nexus-cloud` nie usuwa plików samodzielnie; moduł web pokazuje baner z propozycją planu z miejscem |

### 4.4 Model danych składowej (baza `nexus_cloud`)

| Tabela | Kolumny (klucze) | Rola |
|---|---|---|
| `storage_usage_reports` | **`user_id` uuid PK**, `nextcloud_uid` text, `reported_bytes` bigint, `measured_at` timestamptz, `reported_at` timestamptz NULL, `pending_since` timestamptz NULL, `breakdown` jsonb (`files`, `photos`, `chat`, `wallet`, `mail_exports`, `profile_backups`, `trash`, `versions`), `quota_bytes` bigint, `quota_applied_at` timestamptz NULL, `quota_pending_since` timestamptz NULL | ostatni pomiar i raport składowej `cloud` (nazwa z `solutions/04-r04.md` rozdz. 3.1), ostatnio ustawiona kwota Nextclouda i kolejka przeliczenia |

Migracja Alembic `0003_storage_usage_reports` (tylko dodająca). Wiersz usuwany przez konsumenta usunięcia konta (rozdz. 6.3).

### 4.5 Stan przestrzeni dla aplikacji — `GET /api/cloud/v1/quota`

| Pole odpowiedzi | Źródło |
|---|---|
| `limit_bytes` | `storage.bytes` z migawki `nexus-billing` |
| `total_used_bytes`, `components` (`cloud`, `mail`, `agent_files`), `state` (`ok`, `warning`, `exceeded`) | migawka `nexus-billing` (stany `solutions/04-r04.md` rozdz. 6.1) |
| `allowance_bytes` | kwota Nextclouda konta (przydział Cloud) |
| `used_bytes` | `quota-used-bytes` konta (składowa `cloud`) |
| `available_bytes` | `max(0, allowance_bytes − used_bytes)` — `quota-available-bytes` Nextclouda |
| `used_by_source` | `storage_usage_reports.breakdown` |
| `measured_at` | czas pomiaru Cloud |

Zakres `nexus.cloud.read` (token użytkownika). Korzystają: Nexus Home (rozbicie na `/home/storage`, `solutions/04-r04.md` rozdz. 6.3), Photos (przed przesłaniem, `architektura-photos.md` rozdz. 2), moduł web Cloud; klienci usługowi czytają te same pola trasą `GET /api/cloud/v1/internal/users/{sub}/quota` (Wallet — rozdz. 0.3). Nexus One czyta stan przestrzeni z `GET /api/billing/v1/entitlements/me/usage` (rozdz. 0.6). Odczyt z pamięci podręcznej Valkey `cloud:quota:<sub>` (TTL 30 s), unieważnianej przy raporcie i przy przeliczeniu kwoty.

### 4.6 Decyzje licznika

| Nr | Sprawa | Decyzja | Odrzucone | Uzasadnienie |
|---|---|---|---|---|
| D-C1 | Kto mierzy pocztę | Nexus Mail raportuje składową `mail` do `nexus-billing` (`architektura-mail.md` `mail.05`, moduł `usage`) — zgodne z `solutions/04-r04.md` D10 | `nexus-cloud` odpytuje Stalwart | zasada najmniejszych uprawnień: token administracyjny Stalwarta zostaje w `nexus-mail` |
| D-C2 | Załączniki czatu | **poza Cloud**: przekaz `nexus-chat` z terminem 7 dni; w Cloud tylko kopia zapisana przez odbiorcę w `/Nexus Chat/Zapisane/` (miejsce planu odbiorcy) | Nexus Cloud nadawcy (wycofane 04.10.2026) | decyzja właściciela 04.10.2026: przekaz z urządzenia na urządzenie, Free bez miejsca na pliki |
| D-C3 | Komunikat przy pełnej przestrzeni (r14 `cloud.quota.full`) | **to nie jest punkt rozszerzenia Premium**: wyłącznie odpowiedź 429 `limit-planu` (`solutions/04-r04.md` rozdz. 6.3) i komunikat interfejsu z odnośnikiem „Zarządzaj przestrzenią” → `/home/storage`; treść: „Przestrzeń konta jest pełna. Usuń niepotrzebne pliki albo opróżnij kosz, aby przesłać nowe.” (limit podawany z `limit` problemu); bez odnośnika do oferty Premium i bez hasła „więcej miejsca” | wpis `cloud.quota.full` w rejestrze punktów (`solutions/14-r14.md`) z komunikatem „Więcej miejsca w Nexus Premium” | format `architektura-nexus.md` zał. A.8 wymaga `nexus.agent` w `required_scopes`, a komunikat nie wywołuje Agenta; zlecenie: Premium „nie jest więcej GB”; `solutions/04-r04.md` rozdz. 6.3: problem bez `upgrade_url`; `cloud.quota.full` nie występuje w rejestrze punktów `solutions/14-r14.md` |
| D-C11 | Magazyn licznika | `nexus-billing` (`solutions/04-r04.md` D10); `nexus-cloud` mierzy i raportuje składową `cloud`, ustawia kwotę dynamiczną, wystawia `GET /quota` | moduł `storage_usage` w `nexus-cloud` | jedno źródło liczb w `architektura-platnosci.md` część U 2.10 (tabele, rezerwacje, progi już zaprojektowane) |

## 5. Interfejsy

### 5.1 API REST `/api/cloud/v1/` (token użytkownika)

Trasy powłoki w BFF (zał. A.9, `solutions/08-r08.md` rozdz. 5): `GET /api/cloud/v1/shell/context`, `PATCH /api/cloud/v1/shell/preferences`, `GET /api/cloud/v1/shell/suggest` (podpowiedzi Nexus Search przez `GET /api/search/v1/internal/accounts/{sub}/suggest`), `GET /api/cloud/v1/shell/avatar`, `POST /api/cloud/v1/auth/logout`; pomocniki `nexus-api-contracts` / `@nexus/api-contracts`; klient `nexus-cloud-service` z zakresami `nexus.home.internal` i `nexus.search.internal`; zależność `home.15`, `design.10`.

Wszystkie trasy: JSON, błędy `application/problem+json`, stronicowanie `cursor`/`limit`, czasy ISO 8601 UTC, identyfikator pliku = `fileid` Nextcloud (liczba), ścieżki względne do korzenia konta. Zakresy według rozstrzygnięcia 9 (`architektura-nexus.md` zał. A.3).

| Metoda | Trasa | Opis | Zakres | Źródło (dziś) |
|---|---|---|---|---|
| GET | `/files?path=&cursor=&limit=` | zawartość folderu | `nexus.cloud.read` | `GET /api/cloud/lista` |
| GET | `/files/info?path=` lub `?file_id=` | metadane pliku lub folderu (`etag`, `fileid`, `mime`, `size`, `mtime`) | `nexus.cloud.read` | `/info` |
| GET | `/files/content?path=&inline=&version=` | pobranie strumieniowe, `Range`, `ETag` | `nexus.cloud.read` | `/pobierz`, `/wersje/pobierz` |
| PUT | `/files/content?path=` | zapis pliku jednym żądaniem (≤ rozmiar kawałka), `If-Match` → 412 `warunek-niespelniony` z wersją serwera; `Content-Length` > `quota-available-bytes` → 429 `limit-planu` przed przyjęciem treści | `nexus.cloud.write` | `PUT /plik` |
| POST | `/folders` | nowy folder `{path}` → 201 `{file_id, path}`; istniejący → 409 `konflikt` | `nexus.cloud.write` | `/folder` |
| PATCH | `/files` | zmiana nazwy lub przeniesienie `{path, new_path, overwrite}` | `nexus.cloud.write` | `/zmien-nazwe`, `/przenies` |
| POST | `/files/copy` | kopia `{path, new_path}`; rozmiar > `quota-available-bytes` → 429 `limit-planu` | `nexus.cloud.write` | `CloudService.copy` |
| POST | `/files/delete` | przeniesienie do kosza `{paths[]}` | `nexus.cloud.write` | `/usun` |
| POST | `/files/archive` | paczka ZIP zaznaczonych `{paths[]}` (limity `ZIP_MAX_POZYCJI`, `ZIP_MAX_BAJTOW`) | `nexus.cloud.read` | `/zip` |
| GET | `/files/thumbnail?file_id=&size=` | miniatura (64–1024) z podglądu Nextcloud | `nexus.cloud.read` | `/miniatura` |
| GET | `/search?q=&cursor=` | wyszukiwanie po nazwie w koncie (DAV `SEARCH`) | `nexus.cloud.read` | `/szukaj` |
| GET | `/favorites` | ulubione | `nexus.cloud.read` | `/ulubione` |
| PUT / DELETE | `/favorites/{file_id}` | oznaczenie / zdjęcie ulubionego | `nexus.cloud.write` | `POST /ulubione` |
| POST | `/uploads` | start przesyłania `{path, size, chunk_size}` → 201 `{upload_id, chunk_size, expires_at}`; odrzucenie z góry: 413 `za-duze` (`cloud.file_max_bytes`), 429 `limit-planu` (`size` > `quota-available-bytes`) | `nexus.cloud.write` | `/przesylanie` |
| PUT | `/uploads/{upload_id}/chunks/{n}` | kawałek (numeracja od 1, `Content-Length` obowiązkowy, ≤ 100 MB) | `nexus.cloud.write` | `/przesylanie/{id}/{n}` |
| GET | `/uploads/{upload_id}` | stan: przyjęte kawałki, rozmiar, termin ważności (wznowienie) | `nexus.cloud.write` | nowe (wzorzec `nexus-cloud` `GET /v1/uploads/:id`) |
| POST | `/uploads/{upload_id}/complete` | złożenie pliku `{size, mtime, sha256?}` → 201 `{file_id, path, etag, size_bytes}`; 429 `limit-planu`, gdy kwota Nextclouda odrzuci złożenie (równoległe zapisy); przeterminowana sesja → 409 `konflikt` (`conflict` = `state`) | `nexus.cloud.write` | `/przesylanie/{id}/zakoncz` |
| DELETE | `/uploads/{upload_id}` | anulowanie, usunięcie przyjętych kawałków | `nexus.cloud.write` | `DELETE /przesylanie/{id}` |
| GET | `/trash?cursor=` | zawartość kosza | `nexus.cloud.read` | `/kosz` |
| POST | `/trash/{item_id}/restore` | przywrócenie (429 `limit-planu` w stanie `exceeded`) | `nexus.cloud.write` | `/kosz/przywroc` |
| DELETE | `/trash/{item_id}` | trwałe usunięcie elementu (wpis `audit_log` r13: `file.deleted_permanently`) | `nexus.cloud.write` | nowe |
| DELETE | `/trash` | opróżnienie kosza (`audit_log`: `trash.emptied`) | `nexus.cloud.write` | nowe |
| GET | `/files/versions?path=` | lista wersji; 402 `wymagany-premium`, gdy `cloud.versions` = nie (sprawa D-C4) | `nexus.cloud.read` | `/wersje` |
| POST | `/files/versions/{version_id}/restore` | przywrócenie wersji `{path}` | `nexus.cloud.write` | `/wersje/przywroc` |
| GET | `/shares?path=` | udziały pliku/folderu (linki i konta) | `nexus.cloud.read` | `GET /udostepnienia` |
| POST | `/shares` | link: `{type: "link", path, permission: read|edit, password?, expires_on, label?}`; konto Nexus (gość): `{type: "user", path, permission: read|edit|admin, recipient_email}` — `path` = folder albo `/` (cały dysk), rozdz. 5.1a; adres konta Nexus, odbiorca rozpoznawany przez `nexus-identity` (rozdz. 11); wywołuje właściciel dysku albo gość z uprawnieniem `admin` do tej ścieżki; 402, gdy `cloud.share_links` = nie | `nexus.cloud.write` | `POST /udostepnienia` |
| PATCH | `/shares/{share_id}` | zmiana hasła, daty, etykiety i uprawnienia gościa (`read`, `edit`, `admin`); właściciel dysku albo gość `admin` tej ścieżki (rozdz. 5.1a) | `nexus.cloud.write` | `PATCH /udostepnienia/{id}` |
| DELETE | `/shares/{share_id}` | odwołanie (właściciel dysku albo gość `admin` tej ścieżki; dostępu właściciela nie da się odebrać) | `nexus.cloud.write` | `DELETE /udostepnienia/{id}` |
| GET | `/shared-with-me?cursor=` | dyski i foldery udostępnione temu kontu przez inne konta, z nazwą właściciela i uprawnieniem (`read`, `edit`, `admin`) | `nexus.cloud.read` | nowe |
| GET | `/quota` | stan przestrzeni: `limit_bytes`, `total_used_bytes`, `components`, `state` (z `nexus-billing`), `allowance_bytes`, `used_bytes`, `available_bytes`, `used_by_source`, `measured_at` (rozdz. 4.5) | `nexus.cloud.read` | `/miejsce` |
| GET | `/sync-info` | adres serwera, `webdav_url`, `uid`, kod QR, odnośniki do aplikacji Nextcloud; 402, gdy `cloud.desktop_sync` = nie | `nexus.cloud.read` | `/synchronizacja` |
| POST | `/devices/{device_id}/webdav-credentials` | hasło aplikacji Nextcloud dla urządzenia z listy urządzeń Nexus Home → `{webdav_url, login, app_password}` | `nexus.cloud.write` | `POST /api/nexus-one/chmura/dostep` |
| DELETE | `/devices/{device_id}/webdav-credentials` | cofnięcie | `nexus.cloud.write` | `cofnij_oznaczone` |
| POST | `/premium-extension-events` | `{extension_id, kind: viewed|activated, surface, session_id}` → publikacja `cloud.premium_extension.<kind>` (`architektura-nexus.md` zał. A.8); `extension_id` spoza `extensions/premium.json` → 422 `walidacja` | `nexus.cloud.read` | nowe |
| GET | `/health/live`, `/health/ready?rodzaj=lekka|ciezka` | zdrowie i gotowość (rozstrzygnięcie 10) — na porcie usługi 9290, poza prefiksem API; Caddy nie wystawia `/health/*` | bez tokenu | nowe |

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
| Miejsce | pliki zapisane przez gościa na cudzym dysku liczą się do miejsca właściciela dysku (zachowanie Nextclouda); przy pełnym miejscu właściciela zapis gościa → 429 `limit-planu` z komunikatem, że dysk właściciela jest pełny |
| Zmiana i odebranie | właściciel albo gość `admin` zmienia uprawnienie (`PATCH /shares/{share_id}`) albo odbiera dostęp (`DELETE`); zmiana działa od razu na wszystkich udziałach Nextcloud danego wpisu `share_grants` |
| Widok gościa | lista „Udostępnione mi” (`GET /shared-with-me`) z nazwą właściciela i uprawnieniem; w interfejsie bez nazw technicznych („Może przeglądać”, „Może edytować”, „Administrator”) |
| Usunięcie konta właściciela | udziały znikają razem z dyskiem; gość dostaje powiadomienie o utracie dostępu (`cloud.share.deleted`, `reason=revoked`) |
| Utrata planu z miejscem przez właściciela | dysk zostaje (dane nie są usuwane, rozdz. 4.3), udziały działają w trybie tylko do odczytu do czasu wyboru planu z miejscem |

### 5.2 Trasy usługowe i wewnętrzne (token usługowy, port wewnętrzny)

Prefiks `/api/cloud/v1/internal/` na porcie wewnętrznym 9291 (przedsionki 9296, 9298; rozstrzygnięcie 6); plik `nexus-cloud.caddy` nie wystawia portu wewnętrznego, więc trasy są nieosiągalne z zewnątrz. Uwierzytelnienie: token `client_credentials` z `nexus-identity` (`aud` = `nexus-cloud`, zakres `nexus.cloud.internal`), klient przypisany w pliku konfiguracji `service_clients.json` do **korzenia folderów**, w których może działać, i do listy operacji. Każde wywołanie zapisuje `user_id`, `client_id`, operację i `file_id` w dzienniku JSON (r12) i w `audit_log` dla usunięć (r13).

| Klient usługowy | Korzeń w koncie użytkownika | Operacje | Limit pliku | Kto i po co |
|---|---|---|---|---|
| `nexus-mail-service` | `/Nexus Mail/` | zapis, odczyt, metadane | `cloud.file_max_bytes` | `architektura-mail.md`: eksport korespondencji `POST /api/mail/v1/exports`, eksport przed usunięciem skrzynki (`mail.04`) |
| `nexus-wallet-service` | `/Wallet/` | zapis, odczyt treści i metadanych, usunięcie (`trash`, `permanent`), odczyt stanu przestrzeni | 10 MB (`wallet.import_max_bytes`) | `architektura-wallet.md` `wallet.07`: PDF biletów (D-C10, rozdz. 0.3) |
| `nexus-chat-service` | `/Nexus Chat/Zapisane/` | zapis kopii u odbiorcy | `cloud.file_max_bytes` planu odbiorcy | `architektura-chat.md` `chat.09`: „Zapisz w Nexus Cloud” (D-C2) |
| `nexus-home-service` | `/Udostępnione/` | zapis | `cloud.file_max_bytes` | `architektura-home.md` `home.17`: pliki przekazane z ekranu udostępniania (cel `cloud`) |
| `nexus-workspace-service` | `/Nexus/Workspace/` | założenie folderu przestrzeni, udziały użytkowników (`user-shares`), sprawdzenie dostępu (`resources/*/access`) | — | `architektura-workspace.md` rozdz. 6.1–6.2: folder przestrzeni i dostęp członków |
| `nexus-photos-service` | `/Zdjęcia/` i foldery źródłowe zdjęć użytkownika (`photo_sources`) | odczyt, metadane, listowanie, foldery, usunięcie do kosza | — (bez zapisu) | `photos.02`, `photos.03`, `photos.08` |

| Metoda | Trasa | Opis |
|---|---|---|
| POST | `/api/cloud/v1/internal/users/{sub}/files` | zapis strumieniowy; nagłówki `X-Target-Path` (względem korzenia klienta), `Content-Length`, `X-Content-Sha256`, `X-Conflict: rename|fail`; kolejność: (1) 413 `za-duze`, gdy rozmiar > `cloud.file_max_bytes` albo > limit klienta; (2) `Content-Length` > `quota-available-bytes` konta → 429 `limit-planu` bez odczytu treści; (3) strumień do pliku tymczasowego usługi z równoległym `zINSTREAM` do `clamd` i SHA-256; wynik `FOUND` → 422 `walidacja` (`code` = `malware_detected`), wpis `scan_incidents`; `clamd` niedostępny → 503 `usluga-niedostepna`; (4) przesłanie do Nextcloud (chunking v2, konto użytkownika, hasło aplikacji usługi z `cloud_accounts`) — drugi skan wykonuje `files_antivirus`; kwota Nextclouda odrzuca złożenie przy równoległych zapisach → 429 `limit-planu`; (5) oznaczenie konta do pomiaru składowej `cloud`; odpowiedź 201 `{file_id, path, etag, size_bytes, sha256}` |
| GET | `/api/cloud/v1/internal/users/{sub}/files/{file_id}` | metadane (`path`, `mime`, `size_bytes`, `etag`, `parent_id`, `ancestor_ids[]`, `mtime`); 404 `nie-znaleziono`, gdy plik poza korzeniem klienta albo nie należy do `sub`; plik w koszu → 404 `nie-znaleziono` |
| GET | `/api/cloud/v1/internal/users/{sub}/files/{file_id}/content` | treść strumieniowo, `Range` |
| GET | `/api/cloud/v1/internal/users/{sub}/files?parent_id=&cursor=&limit=` | listowanie folderu w korzeniu klienta |
| POST | `/api/cloud/v1/internal/users/{sub}/folders` | `{path}` względem korzenia klienta; idempotentnie (istniejący → 200) |
| GET | `/api/cloud/v1/internal/users/{sub}/quota` | stan przestrzeni konta (pola jak `GET /api/cloud/v1/quota`, rozdz. 4.5) dla wczesnej odpowiedzi 429 `limit-planu` w aplikacji (Wallet, Chat) |
| DELETE | `/api/cloud/v1/internal/users/{sub}/files/{file_id}?mode=trash|permanent` | `trash` (domyślnie) — do kosza użytkownika; `permanent` tylko dla klientów z prawem trwałego usuwania (Chat przy usunięciu wiadomości z załącznikiem u wszystkich i przy wygaśnięciu nieprzypiętego załącznika; Wallet przy trwałym usunięciu przepustki) |
| GET | `/api/cloud/v1/internal/accounts/{sub}` | `{nextcloud_uid, status}` dla przejściowego `forward_auth` (`architektura-tozsamosc.md` A.4, `tozsamosc.08`); klient `nexus-identity-service`, zakres `nexus.cloud.internal` |
| POST | `/api/cloud/v1/internal/nextcloud-events` | webhooki `webhook_listeners` z nagłówkiem sekretu z pliku 0600 (tylko pętla zwrotna, wywołujący: Nextcloud) |
| POST | `/api/cloud/v1/internal/users/{sub}/user-shares` | udział folderu z kontem Nexus: `{path, share_with_sub, permission: read\|edit}` → `{share_id}` (udział Nextcloud typu użytkownik, zdarzenie `cloud.share.created` z `share_type=user`); wyłącznie `nexus-workspace-service` w korzeniu `/Nexus/Workspace/` (`architektura-workspace.md` rozdz. 6.2) |
| DELETE | `/api/cloud/v1/internal/users/{sub}/user-shares/{share_id}` | odwołanie udziału (`cloud.share.deleted`, `reason=revoked`); wyłącznie `nexus-workspace-service` |
| GET | `/api/cloud/v1/internal/resources/{resource_type}/{resource_id}/access?user_id=` | kontrakt `architektura-workspace.md` rozdz. 6.1: `resource_type` ∈ `file`, `folder`; 200 `{title, owner_user_id}`, gdy konto jest właścicielem albo odbiorcą udziału; inaczej 404; wyłącznie `nexus-workspace-service` |
| POST | `/api/cloud/v1/internal/users/{sub}/reconcile` | ponowne uzgodnienie konta, pomiaru składowej `cloud` i kwoty (operator, `nexus-billing`) |
| GET | `/api/cloud/v1/internal/notification-previews/{share_id}?user_id=&kind=cloud.shared_with_you` | podgląd dla centrum powiadomień według kontraktu `solutions/07-r07.md` rozdz. 6: nazwa udostępniającego i nazwa pliku albo folderu, wyłącznie gdy `user_id` jest odbiorcą udziału; inaczej 404; wyłącznie `nexus-home-service` (`x-nexus-clients`) |

Bezpieczeństwo tras usługowych: klient nie może wyjść poza swój korzeń (normalizacja ścieżki, odrzucenie `..` i bezwzględnych, porównanie `ancestor_ids` z identyfikatorem korzenia); konto w stanie `deleting` → 401 `konto-nieaktywne` (`solutions/04-r04.md` rozdz. 7.1 wymóg 5); limit 20 równoczesnych zapisów na klienta (429). Trasy usługowe przyjmują wyłącznie tokeny `client_credentials`; wymiana tokenu (RFC 8693, `tozsamosc.20`) służy usługom Premium wywołującym API `/api/cloud/v1/` w imieniu użytkownika.

### 5.3 Protokoły standardowe

| Protokół | Adres | Uwierzytelnienie | Kto korzysta |
|---|---|---|---|
| WebDAV | `https://cloud.danaco-nexus.pl/remote.php/dav/files/<uid>/` | hasło aplikacji Nextcloud wydane urządzeniu (`/devices/{device_id}/webdav-credentials`) | Nexus One (panel plików, pobrania, kopia profilu), aplikacje Nextcloud |
| Nextcloud Login Flow v2 | `https://cloud.danaco-nexus.pl/index.php/login/v2` | logowanie przez `user_oidc` do Nexus Home (klient `nexus-cloud-web`) | aplikacje Nextcloud na komputerze i telefonie |
| Link publiczny | `https://cloud.danaco-nexus.pl/s/<token>` (`public.php`) | token linku, opcjonalne hasło | odbiorcy linków |
| CalDAV/CardDAV Nextcloud | wyłączone dla nowych kont; dane kalendarzy przechodzą do Stalwarta (`architektura-calendar.md`) | — | — |

### 5.4 Dokumenty dla indeksu Search (kontrakt `architektura-search.md` 3.3)

| Metoda | Trasa | Opis | Uwierzytelnienie |
|---|---|---|---|
| GET | `/api/cloud/v1/internal/search-documents/{file_id}?user_id=` | jeden `SearchDocument`; 404, gdy plik nie istnieje, jest w koszu albo nie należy do `user_id`; 410, gdy konto w stanie `deleting` | token usługi klienta `nexus-search-service`, zakres `nexus.cloud.internal` |
| GET | `/api/cloud/v1/internal/search-documents?user_id=&path_prefix=&cursor=&limit=` | lista do pełnej reindeksacji, ≤ 500 na stronę, kursor nieprzezroczysty (`fileid` rosnąco), `next_cursor`; `path_prefix` (opcjonalny) zawęża do gałęzi folderu — używany przez `architektura-search.md` po `cloud.file.moved` i `cloud.file.restored` z `node_type = folder` | jw. |
| GET | `/api/cloud/v1/internal/search-documents/{file_id}/content?user_id=&exp=&nonce=&sig=` (wartość `content_url`) | treść pliku do ekstrakcji; podpis HMAC-SHA256 kluczem z pliku 0600 nad (`file_id`, `user_id`, `etag`, `exp`, `nonce`); ważność 300 s; jednorazowość: `SET nexus:cloud:content-nonce:<nonce> 1 NX EX 300` w Valkey (drugie użycie → 403 `brak-uprawnien`); zmieniony plik (inny `etag`) → 409 | podpis w adresie, tylko sieć wewnętrzna |

Odwzorowanie pól `SearchDocument` (`schema_version` 1):

| Pole | Wartość z Cloud |
|---|---|
| `user_id` | `sub` właściciela pliku |
| `source`, `source_id`, `kind` | `cloud`, `fileid`, `file` albo `folder` |
| `title` | nazwa pliku lub folderu |
| `body_excerpt`, `body_text` | puste (tekst daje ekstrakcja `architektura-search.md` z `content_url`) |
| `people` | puste |
| `created_at`, `updated_at` | `creation_time` (jeśli jest), `mtime` |
| `deep_link` | `/cloud/files/{file_id}` (ścieżka względna; przy wariancie poddomen — rozstrzygnięcie 18 — powłoka mapuje prefiks `/cloud/` na adres aplikacji, `design.10`) |
| `acl` | `{users: [sub odbiorców udziałów typu user, bez udziałów wygasłych], orgs: []}`; udziały typu link nie trafiają do `acl` |
| `facets` | `{mime, path, size, node_type}` (`node_type` = `file` albo `folder`, wymaganie `architektura-search.md`) |
| `content_url` | tylko dla `mime` z listy ekstrakcji `architektura-search.md` (PDF, DOCX, ODT, XLSX, HTML, tekst) i rozmiaru ≤ 10 MB |
| `source_version` | `etag` Nextcloud |
| `sensitivity` | `normal` |

### 5.5 Zdarzenia (`architektura-nexus.md` zał. A.5, A.6; `solutions/04-r04.md` rozdz. 5)

Koperta `architektura-nexus.md` zał. A.5 z polami opcjonalnymi (`solutions/04-r04.md` rozdz. 5.4): `id` (UUIDv7), `type`, `data_version` = 1, `source` = `nexus-cloud/worker`, `subject` = `sub` właściciela pliku, `time`, `request_id` (z `X-Request-Id`; `null` dla zdarzeń mostu webhooków), `data.object_id` według kolumny „Obiekt”, opcjonalnie `traceparent`. Publikacja wyłącznie przez `event_outbox` (DDL `architektura-nexus.md` zał. A.5) i przekaźnik do strumienia `nexus:events:cloud`. `data` zawiera ścieżki plików (`solutions/04-r04.md` rozdz. 5.4 dopuszcza je w `cloud.*`, bo Photos i Search kierują po ścieżce), nigdy treści pliku.

Publikowane (rejestr `solutions/04-r04.md` rozdz. 5.10):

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

Usunięcie folderu publikuje `cloud.file.deleted` z `node_type = folder` (most `webhook_listeners` nie gwarantuje zdarzeń dla elementów usuwanego folderu; `architektura-search.md` usuwa gałąź po `path_prefix`); osobnego typu usunięcia folderu nie ma. Odwołanie i wygaśnięcie udziału publikuje `cloud.share.deleted` z `reason` (`revoked`, `expired`; wygaśnięcie wykrywa zadanie co godzinę).

Mapowanie zdarzeń Nextclouda w moście: `NodeCreatedEvent` → `cloud.file.created` / `cloud.folder.created`; `NodeWrittenEvent` → `cloud.file.updated`; `NodeRenamedEvent` → `cloud.file.moved`; `NodeDeletedEvent` dla elementu przenoszonego do kosza → `cloud.file.deleted`; `NodeRestoredEvent` → `cloud.file.restored`; trwałe usunięcie z kosza (opróżnienie, retencja, `DELETE /trash*`) → `cloud.file.purged`. NIEZNANE — do sprawdzenia w `cloud.13`: czy `webhook_listeners` Nextcloud 34 zgłasza usunięcie z kosza; jeżeli nie — `cloud.file.purged` publikuje uzgodnienie kosza (`PROPFIND` `trashbin`) co 15 min, a dla `DELETE /trash*` przez API — sam `nexus-cloud` po wywołaniu.

Konsumowane:

| Grupa | Strumień | Typ | Reakcja |
|---|---|---|---|
| `cloud.events` | `nexus:events:identity` | `identity.account.created` | założenie konta Nextcloud i wiersza `storage_usage_reports` (idempotentnie), `cloud.account.provisioned` |
| `cloud.events` | `nexus:events:identity` | `identity.account.updated` | aktualizacja nazwy wyświetlanej i adresu konta Nextcloud (OCS) |
| `cloud.events` | `nexus:events:identity` | `identity.device.revoked`, `identity.session.revoked`, `identity.credentials.changed` | cofnięcie haseł aplikacji WebDAV urządzenia (dla `credentials.changed` — wszystkich urządzeń konta) |
| `cloud.events` | `nexus:events:identity` | `identity.account.deleted` | usunięcie danych konta funkcją `delete_user_data` i potwierdzenie `receipts` (rozdz. 6.3) |
| `cloud.events` | `nexus:events:identity` | `identity.account.export_requested` | budowa i przesłanie części `cloud` (rozdz. 6.3) |
| `cloud.storage` | `nexus:events:billing` | `billing.entitlements.changed`, `billing.usage.changed` | odświeżenie limitu i kwoty dynamicznej (rozdz. 4.3) |



### 5.6 Zakresy OIDC

| Zakres | Kto | Znaczenie |
|---|---|---|
| `nexus.cloud.write` | moduł webowy Cloud, Nexus One, Photos (kawałki przesyłania), Chat (odbiorca: „Zapisz w Nexus Cloud”) | odczyt i zapis plików, udziały, przesyłanie, poświadczenia urządzeń |
| `nexus.cloud.read` | Nexus Home, aplikacje (`GET /quota`) | wyłącznie odczyt |
| `openid profile email nexus.cloud` | klient poufny `nexus-cloud-web` (`user_oidc` instancji Nextcloud, Login Flow v2) — `architektura-tozsamosc.md` A.4 | logowanie do Nextcloud |
| `nexus.cloud.internal` | klienci usługowi z rozdz. 5.2 (`nexus-mail-service`, `nexus-wallet-service`, `nexus-chat-service`, `nexus-photos-service`, `nexus-identity-service`) i `nexus-search-service` (`search-documents`) | trasy `/api/cloud/v1/internal/*` w granicach korzenia klienta |
| `nexus.billing.internal` | klient `nexus-cloud-service` (wywołania `nexus-cloud` do `nexus-billing`) | raport składowej `cloud`, migawka uprawnień i składowych (`architektura-platnosci.md` część U 2.6.2) |
| `nexus.agent` | — | nigdy nie żądany przez `nexus-cloud` (kontrola `nexus-contract check-extensions` i `free-no-ai`, `solutions/04-r04.md` rozdz. 15) |

## 6. Model danych

### 6.1 Magazyn prawdy

Nextcloud: baza `nexus_cloud_nextcloud` (rola `nexus_cloud_nextcloud_app`; dziś `nextcloud` — zmiana nazwy w `platforma.E24` i wymaganiu M1) w klastrze PostgreSQL platformy (produkcja 5433; przedsionki 5434, baza `nexus_cloud_nextcloud_test`) — tabele `oc_filecache`, `oc_share`, `oc_files_trash`, `oc_files_versions`, `oc_authtoken`; katalog danych `<środowisko>/cloud/uzytkownicy/<uid>/files` (układ `architektura-platforma.md` część E 5.2). `nexus-cloud` nie kopiuje metadanych plików do własnej bazy.

### 6.2 Baza `nexus_cloud` (rola `nexus_cloud_app`; przedsionek `nexus_cloud_test`)

| Tabela | Kolumny (klucze) | Rola |
|---|---|---|
| `cloud_accounts` | **`user_id` uuid PK**, `nextcloud_uid` text UNIQUE, `service_app_password_enc` bytea (AES-256-GCM, klucz z sekretu 0600), `status` (`active`, `suspended`, `deleting`), `created_at` | konto Nextcloud użytkownika i hasło aplikacji usługi (zastępuje pliki w `chmura-konta/`) |
| `device_webdav_credentials` | **`id` uuid7 PK**, `user_id` FK → `cloud_accounts`, `device_id` uuid (z `nexus-identity`), `nextcloud_token_id` int NULL, `token_name` text UNIQUE, `issued_at`, `revoke_requested_at` NULL, `revoked_at` NULL; indeks (`user_id`, `device_id`) | następca `oidc_hasla_chmury` (i przejściowej `cloud_app_passwords` z `architektura-tozsamosc.md` A.5) |
| `upload_sessions` | **`id` text PK** (`nexus-<hex>`), `user_id` FK, `target_path`, `expected_size` bigint, `chunk_size` int, `created_at`, `expires_at`, `status` (`open`, `completing`, `completed`, `aborted`) | sprzątanie przeterminowanych przesyłań, wznowienie |
| `service_writes` | **`id` uuid7 PK**, `user_id`, `client_id`, `file_id` bigint NULL, `bytes`, `sha256`, `result` (`stored`, `malware`, `quota`, `error`), `created_at` | dziennik zapisów usługowych (audyt, ograniczanie) |
| `event_outbox` | DDL `architektura-nexus.md` zał. A.5: **`id` uuid PK** (= `envelope.id`), `stream`, `envelope` jsonb, `created_at`, `published_at`, `attempts`, `last_error`; indeks `event_outbox_pending` | gwarancja publikacji |
| `processed_events` | `solutions/04-r04.md` rozdz. 5.6: **(`group_name`, `event_id`) PK**, `processed_at` | idempotencja konsumentów |
| `nextcloud_webhook_receipts` | **`nextcloud_event_key` text PK** (typ + `fileid` + `etag`/czas), `received_at` | punkt kontrolny mostu: duplikat webhooka nie tworzy drugiego zdarzenia; czyszczenie po 8 dniach |
| `scan_incidents` | **`id` uuid7 PK**, `user_id`, `file_id` NULL, `channel`, `signature`, `action`, `detected_at` | dziennik wykryć (r13) |
| `deletion_runs` | **(`deletion_id`, `user_id`) PK**, `started_at`, `completed_at` NULL, `counts` jsonb, `receipt_sent_at` NULL | idempotencja konsumenta usunięcia (ponowne zdarzenie → bez drugiego skutku) i stan potwierdzenia `receipts` |
| `export_runs` | **(`export_id`, `user_id`) PK**, `size_bytes`, `sha256`, `status`, `completed_at` | idempotencja części eksportu (powtórzenie z tym samym skrótem → 200 w `nexus-identity`) |
| `share_grants` | **`id` uuid7 PK**, `owner_user_id`, `path` (folder albo `/`), `recipient_user_id`, `role` (`read`, `edit`, `admin`), `granted_by_user_id`, `nextcloud_share_ids` int[] (dla `/` — udziały wszystkich elementów najwyższego poziomu), `created_at`, `updated_at`; unikalny (`owner_user_id`, `path`, `recipient_user_id`) | uprawnienia gości do dysku (rozdz. 5.1a); źródło prawdy dla roli `admin`, której Nextcloud nie zna |
| `storage_usage_reports` | rozdz. 4.4 | ostatni pomiar i raport składowej `cloud`, stan kwoty Nextclouda (D-C11) |

Wartości limitów (przestrzeń, maksymalny rozmiar pliku, wersje, retencja kosza i wersji, domyślne wygaśnięcie linku) nie są kolumnami ani stałymi — pochodzą z uprawnień `nexus-billing` (`storage.bytes`, `cloud.file_max_bytes`, `cloud.versions`, `cloud.desktop_sync`, `cloud.share_links`) i konfiguracji platformy.

### 6.3 Usuwanie konta i eksport (rozstrzygnięcia 4 i 5)

| Etap | Działanie `nexus-cloud` |
|---|---|
| `identity.account.deleted` (grupa `cloud.events`, strumień `nexus:events:identity`) | `cloud_accounts.status = deleting` (żądania z tokenem tego `sub` → 401 `konto-nieaktywne`); cofnięcie haseł aplikacji (`occ user:auth-tokens:delete`), usunięcie udziałów, `occ user:delete <uid>` (pliki, kosz, wersje — z nimi oryginały zdjęć, załączniki czatu, PDF Wallet), usunięcie wierszy `device_webdav_credentials`, `upload_sessions`, `service_writes`, `storage_usage_reports`; zapis `deletion_runs`. Po zakończeniu (także dla konta z wieloma plikami) potwierdzenie `POST /api/identity/v1/internal/deletions/{sub}/receipts/cloud`; konto nieznane → to samo potwierdzenie `deleted` (`architektura-nexus.md` zał. A.7); powtórzenie z tym samym `deletion_id` → bez drugiego skutku; niedostępny Nextcloud → brak `XACK`, zdarzenie wraca do grupy |
| Składowa licznika | wiersze `usage_counters` usuwa `nexus-billing` jako własny konsument; `nexus-cloud` nie wysyła raportu zerowego |
| `identity.account.export_requested` (grupa `cloud.events`) | budowa części `cloud`: pliki własne w drzewie katalogów (bez plików udostępnionych przez innych; z `/Nexus Chat/Zapisane/`, `/Wallet/`, `/Zdjęcia/`) + `manifest.json` (`path`, `size_bytes`, `sha256`, `mtime`, `created_at`); archiwum ZIP strumieniowo `PUT /api/identity/v1/internal/exports/{id}/parts/cloud` z `Content-Type: application/zip` i `Repr-Digest: sha-256=:<base64>:` (RFC 9530), token usługi `nexus-cloud-service`; 201 przy przyjęciu, powtórzenie z tym samym skrótem → 200; konto bez plików → część pusta (ZIP z `README.txt`); oryginały zdjęć są w tej części (Photos ich nie dubluje — `architektura-photos.md` rozdz. 6.3); bez zdarzenia potwierdzenia |

Koordynatorem usunięcia jest `nexus-identity`: publikuje `identity.account.deleted` (konto zablokowane), składnik usuwa dane jako konsument w swojej grupie `cloud.events` i potwierdza `POST /api/identity/v1/internal/deletions/{sub}/receipts/cloud`; po komplecie potwierdzeń `nexus-identity` publikuje `identity.account.purged` (rozstrzygnięcie wiążące nr 4).

## 7. Zależności 

| Składnik | Kierunek | Interfejs | Wymagane w kroku | Charakter |
|---|---|---|---|---|
| `platforma` (`architektura-platforma.md` część W) | korzysta z | szablon repozytorium i bramka na serwerze, artefakt, przedsionek repozytorium, promocja, budowa główna, przedsionek ekosystemu, promocja publiczna | `cloud.01` ← `platforma.W06`; `cloud.20` ← `platforma.W08`, `platforma.W09`; `cloud.21` ← `platforma.W10`, `platforma.W11`, `platforma.W12` | twarda |
| `platforma` (`architektura-platforma.md` część E) | korzysta z | miejsce składnika (konta `nexus-cloud[-test|-przedsionek]`, bazy, Valkey, Caddy, jednostki, porty 9290–9291), klaster przedsionka 5434, ACL Valkey szyny, sekrety `LoadCredential`, kontrakt gotowości `/health/ready` i `doctor` | `cloud.03` ← `platforma.E12`, `platforma.E13`, `platforma.E15`, `platforma.E16`, `platforma.E24`; `cloud.02` ← `platforma.E17` | twarda |
| `tozsamosc` (`architektura-tozsamosc.md`) | korzysta z | pakiet `nexus-identity-client` (JWKS), rejestr klientów (`nexus-cloud-web`, `nexus-cloud-service`, klienci usługowi z `nexus-wallet-service`, zakresy), OIDC na przedsionku, kontrakt `user_oidc`, zdarzenia `identity.*` na `nexus:events:identity`, procedura usunięcia i wpis `deletion_consumers` | `cloud.02` ← `tozsamosc.07`; `cloud.04` ← `tozsamosc.05`, `tozsamosc.08`, `tozsamosc.17`; `cloud.05`, `cloud.15` ← `tozsamosc.04`; `cloud.12` ← `tozsamosc.05`; `cloud.16` ← `tozsamosc.16` | twarda |
| `tozsamosc` (`architektura-tozsamosc.md`) | dostarcza dla | `GET /api/cloud/v1/internal/accounts/{sub}` (przejściowy `forward_auth`), przedsionek chmury do testu `test_nextcloud_user_oidc.py`, konsument `identity.account.deleted` (grupa `cloud.events`) | `tozsamosc.08` ← `cloud.05`; `tozsamosc.17` ← `cloud.04`; `tozsamosc.16` (lista odbiorców) ← `cloud.16` | twarda |
| `platnosci` (`architektura-platnosci.md` część U, `nexus-billing`) | korzysta z | migawka uprawnień i składowych `GET /api/billing/v1/entitlements/{sub}` (`storage.bytes`, `cloud.file_max_bytes`, `cloud.versions`, `cloud.desktop_sync`, `cloud.share_links`), licznik `usage_counters` i raport `PUT /api/billing/v1/internal/entitlements/{sub}/usage/storage.bytes`, biblioteka `nexus-entitlements` (`report_usage`), zdarzenia `billing.entitlements.changed`, `billing.usage.changed` | `cloud.06` ← `platnosci.U04`, `platnosci.U05`, `platnosci.U07`; `cloud.07` ← `platnosci.U06`; `cloud.10` ← `platnosci.U04` | twarda |
| `platnosci` (`architektura-platnosci.md` część U) | dostarcza dla | składowa `cloud` metryki `storage.bytes` | `platnosci.U05`, `r04.R09` ← `cloud.06` | miękka |
| `home` (`architektura-home.md`) | korzysta z / dostarcza dla | rejestracja modułu w powłoce / `GET /api/cloud/v1/quota` (rozbicie na stronie przestrzeni), moduł webowy Cloud | `cloud.17` ← `home.07` / `home.07` ← `cloud.06`, `cloud.17` | twarda |
| `design` (`architektura-design.md`) | korzysta z | `@nexus/design-react` (`design.06`), `@nexus/design-shell` z komponentem slotu punktów rozszerzeń (`design.10`) | `cloud.17`, `cloud.18` ← `design.06`, `design.10` | twarda |
| r04 i kontrakt (`solutions/04-r04.md`) | korzysta z | biblioteka szyny `nexus-events` (`r04.R04`), rejestr typów (`r04.R02`), kontrola `check-events` (`r04.R06`), specyfikacja mostu Nextclouda (`r04.R08`), specyfikacja składowych licznika (`r04.R09`), zestawy usuwania i eksportu (`r04.R10`, `r04.R11`), schemat deklaracji i slot (`r04.K01`, `r04.K02`), `check-extensions` (`r04.K03`), generator E2E (`r04.K04`), strażnik wyjścia (`r04.K05`), zestaw `conformance/service` (`r04.K07`), szablon (`r04.K08`) | `cloud.01` ← `r04.K08`; `cloud.02` ← `r04.R04`, `r04.K07`; `cloud.06` ← `r04.R09` (specyfikacja); `cloud.13` ← `r04.R02`, `r04.R06`, `r04.R08`; `cloud.16` ← `r04.R10`, `r04.R11`; `cloud.18` ← `r04.K01`–`r04.K05` | twarda |
| r04 (`solutions/04-r04.md`) | dostarcza dla | wykonanie mostu Nextclouda (źródło `r04.R08`), pomiar składowej `cloud` i kwota dynamiczna (część `r04.R09`) | `r04.R08` ← `cloud.13`; `r04.R09` ← `cloud.06`, `cloud.07` | twarda |
| `mail` (`architektura-mail.md`) | dostarcza dla / korzysta z | trasa usługowa zapisu `/Nexus Mail/`, 429 `limit-planu` / składowa `mail` w `nexus-billing` (wpływa na kwotę Nextclouda) | `mail.04` (eksporty) ← `cloud.12` / `cloud.07` ← `mail.05` (test kwoty dynamicznej z pocztą — do czasu atrapa raportu w `nexus-billing` przedsionka) | twarda (eksport), miękka (pomiar) |
| `one` (`architektura-one.md`) | dostarcza dla | WebDAV, `POST /devices/{device_id}/webdav-credentials`, kopia profilu w folderze `Kopie zapasowe/Nexus One/` (rozdz. 0.6) | `one.17` ← `cloud.15`; `one.18` ← `cloud.15` (stan przestrzeni z `nexus-billing`, `platnosci.U04`) | twarda dla panelu plików Nexus One |
| `photos` (`architektura-photos.md`) | dostarcza dla | trasy usługowe, przesyłanie wznawialne, zdarzenia `cloud.*`, `GET /quota` | `photos.02` ← `cloud.05`, `cloud.12`; `photos.03` ← `cloud.13`; `photos.08` ← `cloud.06`, `cloud.07`, `cloud.09`; `photos.14` ← `cloud.20`; `photos.15` ← `cloud.21` | twarda |
| `wallet` (`architektura-wallet.md`) | dostarcza dla | trasy usługowe w korzeniu `/Wallet/` (zapis, odczyt, usunięcie, stan przestrzeni) dla klienta `nexus-wallet-service` (rozdz. 0.3) | `wallet.07` ← `cloud.12` | miękka (bez Cloud — przepustki bez PDF) |
| `chat` (`architektura-chat.md`) | dostarcza dla | zapis kopii załącznika w `/Nexus Chat/Zapisane/` odbiorcy trasą usługową, 429 `limit-planu` (rozdz. 0.4) | `chat.09` ← `cloud.12` | miękka |
| `search` (`architektura-search.md`) | korzysta z / dostarcza dla | pakiet `packages/search-contract` (testy kontraktowe w bramce Cloud) / `search-documents` z `content_url` i `path_prefix`, zdarzenia z `node_type` | `cloud.14` ← `search.08` / `search.07` ← `cloud.14`; `search.09` ← `cloud.13`, `cloud.14` | miękka |
| `notifier` (`solutions/07-r07.md`, r07, grupa `home.notifier`) | dostarcza dla | `cloud.file.quarantined`, `cloud.share.created` (typ `user`); progi przestrzeni publikuje `billing.usage.threshold_reached` (nie Cloud) | `r07.09` ← `cloud.13` | miękka |
| `agent-nexus`, `ai`, `memory`, `studio` (usługi Premium) | dostarcza dla | działania punktów rozszerzeń (rozdz. 9), API `/api/cloud/v1` tokenem z wymiany (`tozsamosc.20`) z zakresem `nexus.cloud.write` | po `cloud.18` | miękka |
| `migracja` (`architektura-migracja.md`) | dostarcza dla | wymagania migracyjne (`plan-wykonawczy-cloud.md` rozdz. 3) | `cloud.22` ← `migracja.08`, `migracja.20` | twarda dla przełączenia |
| `calendar` (`architektura-calendar.md`) | dostarcza dla | brak CalDAV/CardDAV dla nowych kont, kolejność wyłączenia (W-C1 `architektura-calendar.md`) | `plan-wykonawczy-calendar.md` 2.3 wiersze 1 i 8 ← `cloud.03` (przedsionek), `cloud.22` (produkcja) | twarda dla okna O2 |

## 8. Przejście kodu

### 8.1 Przechodzi (ścieżka → miejsce docelowe)

| Ścieżka źródłowa (`nexus-ai`) | Miejsce docelowe (`nexus-cloud`) | Zmiana |
|---|---|---|
| `backend/nexus/cloud_service.py` | `service/src/nexus_cloud/nextcloud/webdav.py`, `ocs.py`, `previews.py` | usunięcie trybu konta technicznego (`_przedrostek`, `przygotuj_przestrzen`, `KATALOG_KONT`); `CloudService` zawsze na koncie użytkownika |
| `backend/nexus/api/modules/cloud.py` | `service/src/nexus_cloud/api/*.py` | trasy po angielsku pod `/api/cloud/v1`, `problem+json`, kursor; usunięte `/do-rozmowy` (→ Premium) |
| `backend/nexus/chmura_konta.py` (`zapewnij_konto`, `occ_uslugi`, `_blokady`) | `service/src/nexus_cloud/accounts/provisioning.py` | `uid` = `sub`; blokada przez `pg_advisory_xact_lock` zamiast `asyncio.Lock` (kilka procesów); hasło w `cloud_accounts`; kwota przez API provisioning zamiast `occ`; usunięte `przenies_pliki`, `przenies_kalendarze` (zbędne — rozdz. 2.1) i warunek `synchronizacja` |
| `backend/nexus/api/files.py` (`zajete_miejsce`, `_blokada_przestrzeni`) | nie przechodzi — licznik w `nexus-billing` (`platnosci.U05`, `solutions/04-r04.md` D10); w `nexus-cloud` tylko pomiar składowej `cloud` (`service/src/nexus_cloud/storage/`) | suma `StoredFile.size` + `Skrzynka.uzyte_bajty` zastąpiona składowymi `agent_files`, `mail`, `cloud`; blokada jednoprocesowa zastąpiona kwotą Nextclouda i rezerwacjami `nexus-billing` |
| `backend/nexus/oidc/chmura.py`, model `OidcHasloChmury` | `service/src/nexus_cloud/accounts/credentials.py`, tabela `device_webdav_credentials` | wyzwalacz cofnięcia: zdarzenia `identity.device.revoked`, `identity.session.revoked`, `identity.credentials.changed` (grupa `cloud.events`) zamiast wywołań z modułu OIDC |
| `backend/nexus/api/modules/nexus_one.py` (`chmura_dostep`) | `service/src/nexus_cloud/api/devices.py` | trasa `POST /devices/{device_id}/webdav-credentials` |
| `backend/nexus/usuwanie_konta.py` (`_usun_chmure`, krok „hasła chmury Nexus One”) | `service/src/nexus_cloud/lifecycle/deletion.py` | uruchamiane zdarzeniem `identity.account.deleted` (grupa `cloud.events`) |
| `deploy/chmura/*` | `nextcloud/*` | `user_saml` → `user_oidc`; dodane `files_antivirus`, `webhook_listeners`, wykaz aplikacji włączonych; `przedsionek.sh` na klaster 5434 |
| `deploy/systemd/szablony/danaco-nexus-chmura*.szablon` | `deploy/systemd/` (nazwy w rozdz. 12) | `MemoryHigh`/`MemoryMax`/`TasksMax` według `architektura-platforma.md` część E 5.4 (`cloud-nextcloud` 3G/4G/1024) |
| `frontend/src/modules/cloud/*` + `__tests__` | `web/src/`, `web/src/__tests__` | komponenty `@nexus/design-react`; `SyncPanel` zależny od `cloud.desktop_sync`; z `EdycjaObrazuChmury.tsx` usunięty punkt „Popraw z Nexusem” (→ slot `@nexus/design-shell` z działaniem `cloud.image.edit_assist`) |
| `backend/tests/test_cloud.py`, `test_chmura_konta.py`, `test_chmura_klient.py` | `service/tests/` | dostosowanie do nowych tras |

### 8.2 Do wydzielenia

| Co | Skąd | Dokąd | Uwagi |
|---|---|---|---|
| `Limity.przestrzen_mb`, `Limity.synchronizacja` | `backend/nexus/platnosci/uprawnienia.py`, `plany.py` | `nexus-billing` jako uprawnienia `storage.bytes`, `cloud.desktop_sync`, `cloud.file_max_bytes`, `cloud.versions`, `cloud.share_links` | `nexus-cloud` tylko czyta |
| `GET /api/auth/sso` i blok `forward_auth` chmury | `backend/nexus/api/auth.py`, `deploy/caddy/danaco-nexus.caddy` | przejściowo `nexus-identity` (`tozsamosc.08`), potem wygaszane (rozdz. 8.4) | logowanie przez `user_oidc` |
| Kalendarze CalDAV w Nextcloud | `backend/nexus/calendar.py`, `api/modules/kalendarz.py` | `nexus-calendar` (`architektura-calendar.md`, Stalwart) | `nexus-cloud` nie udostępnia CalDAV nowym kontom |
| Narzędzia agenta `cloud_browse`, `cloud_import`, `cloud_save` | `backend/nexus/tools/cloud.py` | `nexus-agent` (`architektura-agent-nexus.md`) | wywołują `/api/cloud/v1` tokenem z zakresem `nexus.cloud.write` i zgodą użytkownika (r05) |

### 8.3 Do zbudowania od nowa

Integracja `user_oidc` z Nexus Home; tabela kont w bazie zamiast plików; pomiar i raport składowej `cloud` do `nexus-billing`, kwota dynamiczna, `GET /quota` z rozbiciem; most webhooków Nextcloud → `event_outbox` → Valkey Streams; trasy usługowe na porcie wewnętrznym z odrzuceniem z góry i `zINSTREAM`; udziały między kontami Nexus; `GET /uploads/{id}` (stan kawałków); `DELETE /trash/*`; `search-documents` z podpisanym `content_url` i `path_prefix`; konsument usunięcia i część eksportu (rozstrzygnięcia 4 i 5); `extensions/premium.json` i trasa `premium-extension-events`; kontrola zdrowia `/health/live`, `/health/ready`; E2E Playwright na przedsionku repozytorium.

### 8.4 Do wygaszenia

| Element | Kiedy | Kontrola |
|---|---|---|
| Tryb konta technicznego `/Konta/<owner>` (`tools/cloud.py` `katalog_konta`, `CloudService._przedrostek`) | z przejściem kodu (`cloud.08`) | `rg -n "Konta" service/src` → brak trafień |
| `user_saml`, nagłówek `X-Nexus-User`, `sso-sekret.caddy`, `sprawdz-sso-sekret.sh`, `/etc/danaco/caddy/chmura-sso-sekret*`, przejściowy `forward_auth` w `nexus-identity` | po `cloud.04` na produkcji publicznej (`cloud.22`) | `occ app:list` bez `user_saml`; żądanie z `X-Nexus-User` nie loguje |
| `/api/cloud/*` w `nexus-ai` | po przełączeniu `nexus-home` na moduł `nexus-cloud` | odpowiedź 410 przez okres przejściowy ustalony w `architektura-migracja.md` |
| `/api/nexus-one/chmura/dostep` | po przełączeniu łatki Nexus One (`one.17`) | brak wywołań w dzienniku przez 14 dni |
| `oidc_hasla_chmury` (Nexus AI), `cloud_app_passwords` (przejściowo w `nexus-identity`) | po `cloud.15` | tabela pusta, migracja usuwająca w `nexus-identity` |
| `nexus-one-1/nexus-cloud` | już wycofany (ADR-0042) | usunięcie z repozytorium w `one.01` |

## 9. Punkty rozszerzeń Premium (`architektura-nexus.md` zał. A.8)

Deklaracja: `extensions/premium.json` w korzeniu repozytorium (schemat `nexus-platform/contracts/rozszerzenia/premium-extensions.schema.json`), w artefakcie `meta/premium-extensions.json`. W interfejsie każdy punkt to wyłącznie komponent `ExtensionSlot` z `@nexus/design-shell` (`design.10`); aplikacja nie ma własnego komponentu. Uprawnienie sprawdza powłoka na podstawie kontekstu z BFF gospodarza, bez wywołania sieciowego z kodu Cloud. W Free: `hidden` — slot nie tworzy węzła DOM i nie wysyła zdarzeń; `teaser` — zaślepka z `data-testid` = `place.trigger`; pokazanie (raz na sesję i punkt) → `POST /api/cloud/v1/premium-extension-events` `{"extension_id", "kind": "viewed", "surface", "session_id"}`, użycie → `kind: "activated"` i przejście do `{home}/premium?from=<extension_id>`; `nexus-cloud` publikuje `cloud.premium_extension.viewed` / `.activated` (grupa `billing.funnel`). Serwer `nexus-cloud` nigdy nie wywołuje usług Premium; usługa Premium wywołuje API Cloud tokenem z wymiany (RFC 8693, `tozsamosc.20`). Kontrola: `nexus-contract check-extensions` (warstwa 3, `r04.K03`), `free-no-ai` (warstwy 1–2), test E2E `premium-free-guard.spec.ts` generowany z deklaracji (warstwa 4, `r04.K04`), strażnik wyjścia `NEXUS_PREMIUM_EGRESS_GUARD=fail` (warstwa 5, `r04.K05`).

| `id` | `place` (`view`, `placement`, `anchor`) | `trigger` | `action` | `data` | `user_input` | `required_scopes` | `free_behavior` | `premium_provider` | Uwagi |
|---|---|---|---|---|---|---|---|---|---|
| `cloud.file.summarize` | `files`, `context_menu`, `file-menu.after-share` | `premium-cloud-file-summarize` | `summarize` | `file_id` (`nextcloud-file-id`, wymagane) | nie | `nexus.agent`, `nexus.cloud.read` | `teaser` | `ai` | — |
| `cloud.file.ask` | `files`, `context_menu`, `file-menu.after-summarize` | `premium-cloud-file-ask` | `ask` | `file_id` (`nextcloud-file-id`, wymagane) | tak | `nexus.agent`, `nexus.cloud.read` | `teaser` | `agent` | pytanie wpisane w panelu Agenta powłoki |
| `cloud.file.send_to_agent` | `files`, `context_menu`, `file-menu.after-ask` | `premium-cloud-file-send-to-agent` | `send_to_agent` | `file_id` (`nextcloud-file-id`, wymagane) | nie | `nexus.agent`, `nexus.cloud.read` | `teaser` | `agent` | zaznaczenie wielu plików = wiele wywołań slotu, do 20 (`MAX_TO_CONVERSATION`) |
| `cloud.folder.ask` | `files`, `toolbar`, `folder-toolbar.end` | `premium-cloud-folder-ask` | `ask` | `folder_id` (`nextcloud-file-id`, wymagane) | tak | `nexus.agent`, `nexus.cloud.read` | `teaser` | `agent` | — |
| `cloud.file.extract_text` | `preview`, `toolbar`, `preview-toolbar.end` | `premium-cloud-file-extract-text` | `extract_text` | `file_id` (`nextcloud-file-id`, wymagane) | nie | `nexus.agent`, `nexus.cloud.write` | `hidden` | `ai` | — |
| `cloud.image.edit_assist` | `editor`, `toolbar`, `editor-toolbar.end` | `premium-cloud-image-edit-assist` | `edit_assist` | `file_id` (`nextcloud-file-id`, wymagane) | tak | `nexus.agent`, `nexus.cloud.write` | `hidden` | `studio` | opis zmiany wpisany w panelu Agenta |

Wspólne pola: `place.surface = "web"`, `place.route = "/cloud/files"`, `status: "planned"`, `title_key` = `premium.<id>`. Komunikat przy pełnej przestrzeni nie jest punktem rozszerzenia (D-C3).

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
| Izolacja kont | jedno konto Nextcloud na `sub`; brak konta technicznego z dostępem do plików klientów; konto `admin` Nextcloud wyłącznie operatorskie; hasło aplikacji usługi per konto | test: token konta A, `GET /files?path=/` widzi tylko pliki A; `fileid` konta B w `/files/thumbnail` → 404 |
| Odpowiedzi dla cudzych zasobów | 404 `nie-znaleziono` zamiast 403 (`solutions/13-r13.md`) dla `share_id`, `upload_id`, `file_id`, `trash_item_id` innego konta | testy kontraktowe |
| Trasy usługowe | korzeń folderów per klient, zakres `nexus.cloud.internal`, port wewnętrzny 9291 niewystawiony przez Caddy, dziennik `service_writes`, limit równoczesności | testy: klient Mail zapisujący do `/Nexus Chat/Zapisane/` → 404; ścieżka z `..` → 422; `curl https://cloud.danaco-nexus.pl/api/cloud/v1/internal/…` → 404; token klienta spoza `service_clients.json` → 403 |
| Uwierzytelnienie do Nextcloud | `user_oidc` (klient `nexus-cloud-web`); usunięte zaufanie do nagłówka `X-Nexus-User`; logowanie hasłem Nextcloud wyłączone dla kont klientów (tylko hasła aplikacji) | `checks/oidc.sh`: logowanie formularzem dla konta klienta → odmowa |
| Linki publiczne | domyślna data wygaśnięcia (`shareapi_default_expire_date`, wartość z konfiguracji platformy), hasło opcjonalne, `bruteforcesettings` aktywne, wyłączone udostępnianie federacyjne i przez e-mail (`sharebymail`) | `occ config:app:get core shareapi_default_expire_date` = `yes` |
| Udziały między kontami | odbiorca rozpoznawany wyłącznie przez `nexus-identity` (adres konta → `sub`); brak wyliczania kont: nieistniejący adres i konto bez zgody na udziały dają tę samą odpowiedź 202 „jeśli konto istnieje, otrzyma udział” | test czasu i treści odpowiedzi dla istniejącego i nieistniejącego adresu |
| Rozmiar pliku | limit z `cloud.file_max_bytes` (Free — brak przesyłania; w planach płatnych wg `tiers.yaml`); kawałek ≤ 100 MB (`MAX_CHUNK_BYTES`); `upload_max_filesize`/`post_max_size` PHP i `request_body max_size` Caddy ≥ rozmiar kawałka | test: plik ponad limit → 413 przed przesłaniem pierwszego kawałka |
| Skan | `files_antivirus` z gniazdem `clamd`; `zINSTREAM` w trasach usługowych; `StreamMaxLength` i `MaxFileSize` w `/etc/clamav/clamd.conf` (dziś 25M) ≥ najwyższy `cloud.file_max_bytes` w planach — zmiana w `cloud.11` uzgodniona z `architektura-mail.md` (`clamav-milter`) | EICAR przez API, WebDAV, link z edycją i trasę usługową → plik nie istnieje, zdarzenie `cloud.file.quarantined` |
| Skan niedostępny | zapis odrzucany (fail-closed): `/health/ready` = 503, trasy zapisu API → 503 `usluga-niedostepna`; ustawienie `files_antivirus` dla braku odpowiedzi skanera weryfikowane w `cloud.11` | test z zatrzymanym gniazdem na przedsionku |
| Pliki wykonywalne i podgląd w przeglądarce | `inline` tylko dla typów z listy (`INLINE_MIME_PREFIXES`, `INLINE_ZABRONIONE`), `Content-Disposition: attachment` dla pozostałych, `X-Content-Type-Options: nosniff` | test nagłówków |
| `content_url` | HMAC, 300 s, jednorazowy, powiązany z `etag` | testy: drugie użycie → 403; po 301 s → 403; zmieniony plik → 409 |
| XML | wyłącznie `defusedxml` | `rg "xml.etree" service/src` → brak |
| Zasoby usługi | `danaco-nexus-cloud-nextcloud` 3G/4G/1024, `danaco-nexus-cloud` 1G/2G/512, `danaco-nexus-cloud-worker` 2G/4G/1024 (`architektura-platforma.md` część E 5.4) | `systemctl show … -p MemoryHigh,MemoryMax,TasksMax` |
| Rozdział przedsionka | konto `nexus-cloud-test`, klaster 5434, Valkey przedsionka z ACL (`platforma.E12`, `platforma.E13`) | `checks/przedsionek-izolacja.sh` |
| Sekrety | hasło bazy, sekret webhooków, klucz szyfrowania haseł aplikacji, klucz HMAC `content_url`, sekret klienta `nexus-cloud-web`, sekret klienta usługowego — pliki 0600 w `<srod>/cloud/sekrety/`, `LoadCredential` | gitleaks w bramce |
| Audyt działań nieodwracalnych (r13) | `audit_log`: `file.deleted_permanently`, `trash.emptied`, `share.public_created`, `share.revoked` (`solutions/13-r13.md`) | test obecności wpisów |
| Brak AI | warstwy 1–6 kontroli „Free bez AI” (`solutions/04-r04.md` rozdz. 15: (`free-no-ai`, `nexus-contract check-extensions`, `premium-free-guard.spec.ts`, strażnik wyjścia); w kodzie brak identyfikatorów usług Premium poza `extensions/premium.json` | bramka CI i E2E warstwy 4 |
| Wersje (D-C4) | dostępność według `cloud.versions`; `architektura-platnosci.md` część U przyjmuje „nie” w Free; zlecenie wskazuje, że Premium odblokowuje Agenta, a nie funkcje magazynu — sprawa do decyzji właściciela (W5 `architektura-platnosci.md` część U); rekomendacja: wersje w Free (retencja globalna, Nextcloud i tak je przechowuje i usuwa przy braku miejsca) | test kontraktowy dla obu wartości uprawnienia |

## 11. Wymagania wobec innych składników wynikające z architektury Cloud

| Do | Wymaganie |
|---|---|
| `architektura-tozsamosc.md` (`tozsamosc.05`) | klienci `nexus-cloud-web` i `nexus-cloud-service` (poufny, `client_credentials`, zakresy `nexus.billing.internal`, `nexus.identity.internal`); zakres `nexus.cloud.internal` dla `nexus-mail-service`, `nexus-wallet-service`, `nexus-chat-service`, `nexus-photos-service`, `nexus-identity-service`, `nexus-search-service` |
| `architektura-tozsamosc.md` | rozpoznanie odbiorcy udziału trasą `POST /api/identity/v1/internal/accounts/lookup` (klient `nexus-cloud-service`); **NIEZNANE — do decyzji właściciela**: czy konto może zablokować przyjmowanie udziałów (rekomendacja: ustawienie w `home` „Kto może mi udostępniać pliki”: wszyscy / kontakty / nikt) |
| `architektura-platnosci.md` część U (`platnosci.U05`, `platnosci.U06`) | składowa `cloud` metryki `storage.bytes` raportowana przez `nexus-cloud`; zdarzenie `billing.usage.changed`; migawka `GET /api/billing/v1/entitlements/{sub}` z `usage.storage.bytes.components` i sumą aktywnych rezerwacji (wejście kwoty dynamicznej) |
| `architektura-platforma.md` część E (`platforma.E24`) | jednostka `danaco-nexus-cloud-worker` w rejestrze składnika `cloud`; port wewnętrzny 9291 niewystawiony w `nexus-cloud.caddy` |
| `solutions/04-r04.md` | rejestr 5.10: pola `node_type`, `share_type`, `recipient_user_id`, `reason`, `channel` w `cloud.*`, konsument `chat.events` dla `cloud.file.restored` i `.purged`, `home.notifier` dla `cloud.share.created`; osobny typ usunięcia folderu w `architektura-nexus.md` rozdz. 18 (nazwy wycofane); grupa `cloud.events` (nie `cloud.provisioning`) dla `identity.account.created` |

## 12. Dane do runbooka

| Pozycja | Produkcja wewnętrzna / publiczna | Przedsionek ekosystemu | Przedsionek repozytorium |
|---|---|---|---|
| Jednostki | `danaco-nexus-cloud.service` (API), `danaco-nexus-cloud-worker.service` (przekaźnik outboksu, konsumenci, uzgadnianie kwot, sprzątanie), `danaco-nexus-cloud-nextcloud.service` (FrankenPHP; następca `danaco-nexus-chmura.service`), `danaco-nexus-cloud-nextcloud-cron.timer` (5 min) | te same z przyrostkiem `-test` | te same z przyrostkiem `-przedsionek` (uruchamiane na żądanie, `platforma.E22`) |
| Konto systemowe | `nexus-cloud` | `nexus-cloud-test` | `nexus-cloud-przedsionek` |
| Porty wewnętrzne (`architektura-platforma.md` część E 5.3, n = 9) | API 9290, wewnętrzny i metryki 9291, Nextcloud 9292 (dziś 8940) | 9297 / 9298, Nextcloud z puli 9460–9499 (dziś 8945) | 9295 / 9296, Nextcloud z puli 9460–9499 |
| Adres publiczny | `cloud.danaco-nexus.pl` (WebDAV, Login Flow v2, linki `/s/<token>`); API pod adresem według rozstrzygnięcia 18 | `cloud.test.danaco-nexus.pl` | `cloud.przedsionek.danaco-nexus.pl` (rekord wieloznaczny — blokada zewnętrzna `architektura-platforma.md` część E) |
| Magazyny | PostgreSQL 5433: `nexus_cloud`, `nexus_cloud_nextcloud`; pliki `produkcja/cloud/uzytkownicy`; Valkey: użytkownik `nexus_cloud` (blokady Nextcloud, jednorazowe `content_url`) + szyna `nexus:events:cloud` | PostgreSQL 5434: `nexus_cloud_test`, `nexus_cloud_nextcloud_test`; `przedsionek/cloud/uzytkownicy` | PostgreSQL 5434: `nexus_cloud_przedsionek`, `nexus_cloud_nextcloud_przedsionek`; dane testowe z `dane-testowe/` |
| Kolejność zimnego startu | 1. PostgreSQL → 2. Valkey (pamięć podręczna) i Valkey szyny → 3. `clamav-daemon` → 4. `danaco-nexus-cloud-nextcloud` (`status.php` → `"installed":true`, `"maintenance":false`) → 5. `danaco-nexus-cloud` (`curl -s 127.0.0.1:9290/health/ready?rodzaj=lekka` = 200) → 6. `danaco-nexus-cloud-worker` → 7. timer cron | jw. | jw. |
| Kontrole zdrowia | `curl -s 127.0.0.1:9292/status.php`, `curl -s 127.0.0.1:9290/health/live`, `curl -s '127.0.0.1:9290/health/ready?rodzaj=ciezka'`, `curl -s 127.0.0.1:9291/metrics`, test EICAR (`checks/antywirus.sh`), `occ background-job:list`, `nexus-events pending --group cloud.events`, `nexus-events pending --group cloud.storage`, wiek najstarszego wpisu `event_outbox` (`doctor`) | jw. z portami 9297, 9298 | jw. z portami 9295, 9296 |
| Zależności zewnętrzne | DNS `cloud.danaco-nexus.pl` (istnieje), certyfikat TLS Caddy hosta, sygnatury `clamav-freshclam` (sieć do serwerów ClamAV), pakiety Nextcloud i aplikacji (`user_oidc`, `files_antivirus`) z weryfikacją `sha256sum` | brak dodatkowych | rekord `*.przedsionek.danaco-nexus.pl` |
| Dzienniki | `nextcloud.log` w katalogu konfiguracji środowiska, `journalctl -u danaco-nexus-cloud*`, dziennik `files_antivirus`, JSON z `request_id` | jw. | jw. |
| Operacje typowe | uzgodnienie konta, pomiaru składowej `cloud` i kwoty: `POST /api/cloud/v1/internal/users/{sub}/reconcile` (port 9291); skanowanie zaległe: `occ files:scan --all`; tryb serwisowy: `occ maintenance:mode --on`; ponowienie zdarzeń: `nexus-events requeue --group cloud.<rola>` | jw. | — |
| Rotacje sekretów | sekret webhooków Nextcloud, klucz HMAC `content_url` (podwójny klucz przez 300 s), sekret klienta `nexus-cloud-web`, klucz szyfrowania haseł aplikacji (przeszyfrowanie `cloud_accounts`) — przez `sekrety.py rotuj cloud <nazwa>` | jw. | — |
| Kopie zapasowe | wyłącznie w ramach zatwierdzonej automatyzacji właściciela (r15); `nexus-cloud` nie tworzy własnych kopii | — | — |

---


## 13. Rejestr decyzji

| Nr | Decyzja | Odwracalność | Do potwierdzenia przez |
|---|---|---|---|
| D-C1 | Mail sam raportuje źródło `mail` do licznika | odwracalna (zmiana nadawcy raportu) | `architektura-mail.md`, `solutions/04-r04.md` |
| D-C2 | Załączniki czatu poza Cloud (przekaz `nexus-chat`, 7 dni); w Cloud tylko kopie zapisane przez odbiorcę w `/Nexus Chat/Zapisane/` (decyzja właściciela 04.10.2026) | odwracalna przed wydaniem `chat.09` | `architektura-chat.md` |
| D-C3 | `cloud.quota.full` nie jest punktem rozszerzenia; brak komunikatu sprzedażowego o przestrzeni | odwracalna | `solutions/14-r14.md`, właściciel |
| D-C4 | Wersje plików: implementacja według `cloud.versions`; rekomendacja „tak” w Free | odwracalna (wartość uprawnienia) | właściciel (W5 `architektura-platnosci.md` część U) |
| D-C5 | Udostępnianie między kontami Nexus w Cloud (wymagane przez `acl` `architektura-search.md` i `recipient_user_id` `solutions/04-r04.md`); Photos w Free tylko linki | odwracalna | `architektura-tozsamosc.md` (rozpoznanie odbiorcy), `architektura-search.md`, `solutions/04-r04.md` |
| D-C6 | `nexus-cloud` raportuje wyłącznie składową `cloud` (Mail — `mail`, `nexus-agent` — `agent_files`; `solutions/04-r04.md` rozdz. 6.1) | odwracalna | `architektura-platnosci.md` część U |
| D-C7 | Część eksportu Photos bez oryginałów (są w części `cloud`) | odwracalna | `solutions/04-r04.md` |
| D-C8 | Nazwa miejsca ze współrzędnych przez lokalne dane GeoNames (bez usług zewnętrznych, bez AI) | odwracalna | — |
| D-C9 | Prefiks API `/api/cloud/v1/` (rozstrzygnięcie 6) | odwracalna | — |
| D-C10 | Wallet zapisuje PDF z backendu trasą usługową (klient `nexus-wallet-service`, korzeń `/Wallet/`, limit 10 MB, prawo trwałego usuwania); `wallet.07` ← `cloud.12`; dodana trasa `GET /api/cloud/v1/internal/users/{sub}/quota` | odwracalna | `architektura-wallet.md` |
| D-C11 | Magazyn licznika w `nexus-billing` (`solutions/04-r04.md` D10); moduł `storage_usage` wycofany; `cloud.06` i `cloud.07` = 5,5 osd; suma `cloud` 75,5 osd (z uprawnieniami gości w `cloud.10`, D-C15) | odwracalna do wydania `cloud.06` | `solutions/04-r04.md`, `architektura-platnosci.md` część U |
| D-C12 | Usunięcie folderu jako `cloud.file.deleted` z `node_type = folder` (wymaganie `architektura-search.md`), bez osobnego typu usunięcia folderu; odwołanie udziału jako `cloud.share.deleted` z `reason` (rejestr `solutions/04-r04.md`) | odwracalna do wydania pakietu kontraktu 1.0.0 (`solutions/04-r04.md`) | `architektura-search.md`, `solutions/04-r04.md` |
| D-C13 | Kopia profilu Nexus One według `architektura-one.md` D-15 (≤ 5 MB na archiwum, ≤ 3 kopie na parę urządzenie–profil, wartości z katalogu cech `nexus-billing`); wymagania w krokach `one.17`, `one.18` | odwracalna | `architektura-one.md` |
| D-C14 | Trasy usługowe i wewnętrzne pod `/api/cloud/v1/internal/` na porcie wewnętrznym (rozstrzygnięcie 6) | odwracalna | — |
| D-C15 | Dysk należy do konta użytkownika, który jest jego administratorem; innym kontom udostępnia folder albo cały dysk jako gościom z uprawnieniem `read`, `edit` albo `admin`; bez dysku organizacji (decyzja właściciela 04.10.2026, rozdz. 5.1a) | odwracalna | — |

Sprawy NIEZNANE — do decyzji: zakres `quota-used-bytes` Nextcloud 34 (kosz, wersje — pomiar w `cloud.07`); zgłaszanie usunięcia z kosza przez `webhook_listeners` (pomiar w `cloud.13`); blokowanie przyjmowania udziałów przez konto (właściciel); przeniesienie plików rozmów Nexus AI do Cloud (M8, `architektura-migracja.md`).


## Załącznik A. Sprawdzone ścieżki źródłowe

| Ścieżka | Sprawdzono |
|---|---|
| `/danaco-projects/danaco-nexus-1.0/nexus/kod/backend/nexus/api/modules/cloud.py` | trasy, `MAX_CHUNK_BYTES`, `PREVIEW_SIZES`, `/do-rozmowy`, `/synchronizacja` |
| `/danaco-projects/danaco-nexus-1.0/nexus/kod/backend/nexus/cloud_service.py` | `CloudService`, tryb `/Konta/<owner>`, `quota`, `search`, `preview`, `create_share`, chunking v2 |
| `/danaco-projects/danaco-nexus-1.0/nexus/kod/backend/nexus/chmura_konta.py` | `uid_konta`, `zapewnij_konto`, `konto_wedlug_planu`, `uzgodnij_limit_po_zmianie_planu`, `occ_uslugi` |
| `/danaco-projects/danaco-nexus-1.0/nexus/kod/backend/nexus/oidc/chmura.py`, `models/oidc.py` (`OidcHasloChmury`) (stan z 03.10.2026; plik usunięty później w Nexusie 1.0) | hasła aplikacji urządzeń |
| `/danaco-projects/danaco-nexus-1.0/nexus/kod/backend/nexus/api/modules/nexus_one.py` | `POST /api/nexus-one/chmura/dostep` |
| `/danaco-projects/danaco-nexus-1.0/nexus/kod/backend/nexus/api/files.py` | `zajete_miejsce`, `_blokada_przestrzeni` (za `solutions/04-r04.md` rozdz. 2 i `architektura-platnosci.md` część U) |
| `/danaco-projects/danaco-nexus-1.0/nexus/kod/backend/nexus/platnosci/uprawnienia.py`, `plany.py` | `Limity.przestrzen_mb`, `synchronizacja` |
| `/danaco-projects/danaco-nexus-1.0/nexus/kod/backend/nexus/usuwanie_konta.py` | kroki chmury przy usuwaniu konta |
| `/danaco-projects/danaco-nexus-1.0/nexus/kod/backend/nexus/tools/cloud.py` | `katalog_konta`, `cloud_browse`, `cloud_import`, `cloud_save` |
| `/danaco-projects/danaco-nexus-1.0/nexus/kod/backend/nexus/tools/imaging.py` | funkcje OpenCV (analiza i korekcja), brak generowania miniatur |
| `/danaco-projects/danaco-nexus-1.0/nexus/kod/backend/nexus/config.py` | `chmura_url`, `chmura_user`, `chmura_token_file`, `chmura_occ`, `chmura_konta_dir` |
| `/danaco-projects/danaco-nexus-1.0/nexus/kod/deploy/chmura/` (`README.md`, `konfiguracja.sh`, `sso-sekret.caddy` i pozostałe) | instancje, porty 8940/8945, `user_saml`, `skeletondirectory` |
| `/danaco-projects/danaco-nexus-1.0/repozytorium/platforma/caddy/danaco-nexus.caddy` | `forward_auth` do `/api/auth/sso`, `X-Nexus-User` |
| `/danaco-projects/danaco-nexus-1.0/repozytorium/platforma/jednostki/szablony/danaco-nexus-chmura*.szablon` | jednostki chmury |
| `/danaco-projects/danaco-nexus-1.0/nexus/kod/frontend/src/modules/cloud/` | pliki i testy modułu |
| `/danaco-projects/danaco-nexus-1.0/nexus/kod/backend/tests/test_cloud.py`, `test_chmura_konta.py`, `test_chmura_klient.py`, `test_biuro_cloud.py` | testy |
| `/danaco-projects/danaco-nexus-1.0/nexus/produkcja/uzytkownicy/{chmura,chmura-konta}` | 72 MB, tylko `admin`; `Konta` pusty; brak kont `nexus-<id>` |
| `/danaco-projects/danaco-nexus-1.0/nexus/produkcja/dane/nextcloud/nextcloud/{version.php,apps}` | Nextcloud 34.0.4; wykaz aplikacji |
| `/danaco-projects/danaco-nexus-1.0/nexus-one/kod/chmura/README.md`, `apps/api/src/{files,scan,shares,backups,storage,database}` | wzorce; brak protokołu tus |
| `/danaco-projects/danaco-nexus-2.0/nexus-one/kod/docs/adr/0024-cloud-storage-encryption-and-scanning.md`, `0042-danaco-nexus-integration.md` | decyzje Nexus One |
| `/danaco-projects/danaco-nexus-2.0/nexus-one/kod/docs/adr/0040-downloads-and-profile-backup.md` | zawartość i szyfrowanie kopii profilu, folder `Nexus/Pobrane` (odpowiedź dla `architektura-one.md`, rozdz. 0.6) |
| `nexus-one/kod/docs/architecture/integracja-nexus.md` (usunięty 07.10.2026; zastąpiony ADR 0042) | WebDAV w przeglądarce, `chmura/dostep` |
| `/etc/clamav/clamd.conf`, jednostki `clamav-daemon`, `clamav-freshclam` | gniazdo, limity 25M |
| audyt 06 z 03.10.2026 (`AUDYT.md`, `PLAN-NAPRAWY.md`; materiał usunięty z serwera) | limity jednostek chmury, usuwanie konta, rozdział przedsionka, miniatury usuniętych plików |

## Załącznik 1. Kontrakt wspólny — wiersze dotyczące Nexus Cloud (`solutions/04-r04.md` i kontrakt aplikacji Free)

**Magazyn prawdy (`solutions/04-r04.md` rozdz. 3.1)**

| Aplikacja (repozytorium) | Byty | Magazyn prawdy | Protokół dostępu klientów | Magazyn pomocniczy (PostgreSQL 5433, baza aplikacji) | Fakty z kodu |
|---|---|---|---|---|---|
| Nexus Cloud (`nexus-cloud`) | pliki, foldery, udostępnienia, wersje, kosz; także oryginały zdjęć (`/Zdjęcia/`), kopie załączników czatu zapisane przez odbiorcę (`/Nexus Chat/Zapisane/`), PDF Wallet (`/Wallet/`), eksporty Mail (`/Nexus Mail/`), kopie profilu Nexus One | Nextcloud 34: pliki `<środowisko>/cloud/uzytkownicy`, metadane w bazie `nexus_cloud_nextcloud` | WebDAV, REST | `nexus_cloud`: `cloud_accounts`, `device_webdav_credentials`, `upload_sessions`, `service_writes`, `scan_incidents`, `storage_usage_reports`, `event_outbox`, `processed_events` | `deploy/chmura/README.md`, `cloud_service.py` |

**Klienci offline i konflikty (`solutions/04-r04.md` rozdz. 4.2)**

| Typ danych | Zapis offline | Wykrycie konfliktu | Rozstrzygnięcie | Ziarnistość scalania |
|---|---|---|---|---|
| pliki | klient desktop Nextcloud: tak; web: nie | ETag WebDAV `If-Match` → 412 | zachowane obie wersje (konwencja klienta Nextcloud); poprzednia wersja w wersjach Nextcloud, gdy plan je obejmuje (D-C4) | plik |

**Rejestr typów zdarzeń (`solutions/04-r04.md` rozdz. 5.10)** — typy nadawcy `nexus-cloud/worker`, ładunki i konsumenci: tabela w rozdz. 5.5 (jedno źródło).

**Zachowanie przy przekroczeniu przestrzeni (`solutions/04-r04.md` rozdz. 6.4)**

| Aplikacja | `warning` | `exceeded` | Kod i komunikat | Skąd aplikacja zna stan |
|---|---|---|---|---|
| Nexus Cloud | baner | przesyłanie, kopiowanie, przywracanie z kosza — odmowa (kwota dynamiczna); pobieranie, usuwanie, przenoszenie, udostępnianie — działają | API: 429 `limit-planu`; WebDAV: 507 | kwota Nextclouda i migawka `nexus-billing` |

**Usuwanie konta — zakres danych (`solutions/04-r04.md` rozdz. 7.2)**

| Dzisiejszy krok w `usun_dane_konta` | Odbiorca (`deletion_consumers`) | Co usuwa w Nexus 2.0 |
|---|---|---|
| „hasła chmury Nexus One” i „chmura” (`occ user:delete`) | `cloud` | konto Nextcloud użytkownika (z nim oryginały zdjęć, załączniki czatu, PDF Wallet, eksporty Mail, kopie profilu), hasła aplikacji, wiersze `nexus_cloud` (rozdz. 6.3) |

**Wpływ `solutions/04-r04.md` na aplikację (rozdz. 10)**

| Aplikacja | Magazyn prawdy | Publikuje | Konsumuje | Licznik przestrzeni | Offline | Usuwanie / eksport | Kroki w planie aplikacji |
|---|---|---|---|---|---|---|---|
| Cloud | Nextcloud | `cloud.*` (`nexus-cloud/worker`) | `identity.*` (`cloud.events`); `billing.entitlements.changed`, `billing.usage.changed` (`cloud.storage`) | raportuje składową `cloud`; kwota dynamiczna; `GET /quota` | klient Nextcloud | konsument `identity.account.deleted`; część eksportu: pliki + `manifest.json` | `cloud.06`, `cloud.07`, `cloud.13`, `cloud.16` |

**Wpływ kontraktu aplikacji Free (`solutions/04-r04.md` rozdz. 15)**

| Aplikacja | Backend | Punkty rozszerzeń | Szyna: publikacja / konsumpcja | Licznik przestrzeni | Cykl życia konta | Kontrole w bramce | Krok w planie aplikacji |
|---|---|---|---|---|---|---|---|
| Cloud | FastAPI (Python 3.12) | 6 | tak / tak | raport składowej `cloud`, kwota dynamiczna, `GET /quota` | konsument `identity.account.deleted` + część eksportu | wszystkie | `cloud.18` |

## Załącznik 2. Runbook Nexus Cloud — elementy swoiste (r15, `solutions/15-r15.md`)

Sekcje „Cofnięcie wydania” i „Odtworzenie z kopii” mają treść wspólnego wzoru runbooka r15 (kopie wyłącznie w ramach automatyzacji zatwierdzonej przez właściciela).

| Sekcja | Treść |
|---|---|
| Usługi | `danaco-nexus-cloud.service` (API FastAPI `/api/cloud/v1/`, trasy usługowe, pomiar składowej `cloud`), `danaco-nexus-cloud-worker.service` (przekaźnik outboksu, konsumenci, uzgadnianie kwot, sprzątanie przesyłań), `danaco-nexus-cloud-nextcloud.service` (FrankenPHP; następca `danaco-nexus-chmura.service`), `danaco-nexus-cloud-nextcloud-cron.timer` (5 min) |
| Porty | według tabeli 0.1: `+0` 9290 (przedsionki 9295, 9297) — API `/api/cloud/v1/*`, `/health/*`; `+1` 9291 (9296, 9298) — port wewnętrzny: `/api/cloud/v1/internal/*`, `/metrics`; `+2` 9292 — Nextcloud (FrankenPHP; przedsionki z puli 9460–9499); nasłuch wyłącznie `127.0.0.1`; Caddy kieruje ruch na `+0` i Nextcloud |
| Magazyny | prawda: pliki `<środowisko>/cloud/uzytkownicy`, baza `nexus_cloud_nextcloud` (dziś `nextcloud`); pomocnicze: `nexus_cloud` (`cloud_accounts`, `device_webdav_credentials`, `upload_sessions`, `service_writes`, `scan_incidents`, `storage_usage_reports`, outbox); Valkey `nexus_cloud` (blokady Nextcloud, jednorazowe `content_url`) |
| Zimny start | PostgreSQL → Valkey i Valkey szyny → `clamav-daemon` → `danaco-nexus-cloud-nextcloud` (`status.php`) → `danaco-nexus-cloud` (`9290/health/ready`) → `danaco-nexus-cloud-worker` → timer cron; przed Photos |
| Rotacja sekretów | sekret webhooków `webhook_listeners`, klucz HMAC `content_url` (podwójny klucz przez 300 s), sekret klienta `nexus-cloud-web` (`user_oidc`), klucz szyfrowania haseł aplikacji usługi (przeszyfrowanie `cloud_accounts`) — `sekrety.py rotuj cloud <nazwa>`; dzisiejszy `chmura-sso-sekret` wygasa z `user_saml` i `forward_auth` w `cloud.22` |
| Operacje typowe | uzgodnienie konta, licznika i kwoty `POST /api/cloud/v1/internal/users/{sub}/reconcile`; skanowanie zaległe `occ files:scan --all`; tryb serwisowy `occ maintenance:mode --on`; ponowienie zdarzeń `nexus-events requeue --group cloud.<rola>` |
| Swoiste awarie | użytkownik przekroczył kwotę (nie awaria — artykuł pomocy); rozjazd licznika z kwotą Nextcloud → `reconcile`; skaner niedostępny → zapis 503; EICAR → `cloud.file.quarantined`, wpis `scan_incidents` |
