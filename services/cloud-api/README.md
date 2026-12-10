<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           services/cloud-api/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# cloud-api

## Cel
Usługa API Nexus Cloud (`/api/cloud/v1`, Python 3.12, FastAPI): pliki, udostępnianie i dysk z gośćmi nad instancją Nextcloud. Dwa porty (API 9290, wewnętrzny 9291), tokeny, błędy `problem+json`, kontrola stanu (`/health/live`, `/health/ready`), metryki, skaner antywirusowy clamd oraz proces roboczy `nexus-cloud-worker`: relay tabeli wychodzących zdarzeń do strumienia Valkey, konsument grupy `cloud.events` (`identity.account.created` zakłada konto Nextcloud, `identity.device.revoked` i `identity.credentials.changed` cofają hasła aplikacji WebDAV z wpisem `audit_log`) i cogodzinne sprzątanie bazy (klucze webhooków starsze niż 8 dni, stan plików niezmienianych 400 dni).

## Wymagania
- Python 3.12 i `uv`;
- pakiety kontraktów z korzenia repozytorium: `packages/api-contracts-python`, `packages/events-python`;
- usługi zewnętrzne: PostgreSQL, Valkey, Nextcloud, clamd i dostawca tokenów (JWKS);
- testy integracyjne uruchamiają własne instancje PostgreSQL (`initdb`, `pg_ctl`), Valkey (`valkey-server`) i clamd; gdy programu brak w `PATH`, odpowiednie testy są pomijane.

## Szybki start
```
uv sync --all-packages
uv run nexus-cloud-api       # API i port wewnętrzny
uv run nexus-cloud-worker    # relay zdarzeń, konsument cloud.events, sprzątanie bazy
```
Zmienne środowiska podano poniżej. Migracje bazy: `databases/migrations/cloud/` (Alembic):
```
alembic -c databases/migrations/cloud/alembic.ini upgrade head
```
Migracje łączą się rolą migracyjną ze zmiennych `PG*` biblioteki libpq.

## Budowa i testy
W katalogu `services/cloud-api`:
```
uv run pytest
uv run ruff check .
uv run mypy
uv run python ../../tools/cloud-generate-openapi.py
```
Ostatnie polecenie zapisuje `contracts/schemas/cloud/openapi.json`; test `tests/test_openapi.py` sprawdza zgodność pliku z kodem.

## Trasy plików
Każda trasa działa na koncie Nextcloud o identyfikatorze `sub` z tokenu. Pierwsze żądanie konta zakłada konto Nextcloud z losowym hasłem zapisanym w tabeli `app.cloud_accounts`.

| Metoda i ścieżka | Zakres | Działanie |
|---|---|---|
| `GET /files?path=&cursor=&limit=` | `nexus.cloud.read` | strona zawartości folderu (najwyżej 500 pozycji) |
| `GET /files/info?path=` albo `?file_id=` | `nexus.cloud.read` | opis pliku albo folderu; `file_id` innego konta daje 404 |
| `GET /files/content?path=&inline=&version=` | `nexus.cloud.read` | pobranie pliku albo jego wersji, nagłówek `Range` daje odpowiedź 206 |
| `PUT /files/content?path=` | `nexus.cloud.write` | zapis do 100 MiB po skanie clamd; 201 nowy plik, 200 nadpisanie, `If-Match` daje 412 przy niezgodnym etag |
| `POST /folders` | `nexus.cloud.write` | nowy folder (201); istniejący albo brak folderu nadrzędnego daje 409 |
| `PATCH /files` | `nexus.cloud.write` | przeniesienie albo zmiana nazwy |
| `POST /files/copy` | `nexus.cloud.write` | kopia (201) |
| `POST /files/delete` | `nexus.cloud.write` | przeniesienie do kosza najwyżej 1000 ścieżek |
| `POST /uploads` | `nexus.cloud.write` | start przesyłania kawałkami `{path, size, chunk_size}` (kawałek 5–100 MiB, domyślnie 10 MiB; sesja ważna 24 godziny); 413 dla pliku powyżej 10 000 kawałków po 100 MiB, 422 dla sesji ponad 10 000 kawałków, 429 przy braku miejsca |
| `PUT /uploads/{upload_id}/chunks/{n}` | `nexus.cloud.write` | kawałek `n` (od 1) po skanie clamd; każdy kawałek oprócz ostatniego ma dokładnie `chunk_size` bajtów; 204 |
| `GET /uploads/{upload_id}` | `nexus.cloud.write` | stan sesji i numery przyjętych kawałków (wznowienie) |
| `POST /uploads/{upload_id}/complete` | `nexus.cloud.write` | złożenie pliku `{size, mtime}`; 409 przy brakujących kawałkach albo wygasłej sesji; 201 |
| `DELETE /uploads/{upload_id}` | `nexus.cloud.write` | anulowanie i usunięcie przyjętych kawałków; 204 |
| `GET /trash?cursor=&limit=` | `nexus.cloud.read` | elementy kosza od ostatnio usuniętych: `item_id`, nazwa, pierwotna ścieżka, typ, rozmiar, czas usunięcia |
| `POST /trash/{item_id}/restore` | `nexus.cloud.write` | przywrócenie do pierwotnej lokalizacji po kontroli wolnego miejsca (429) |
| `DELETE /trash/{item_id}` | `nexus.cloud.write` | trwałe usunięcie elementu; 204 |
| `DELETE /trash` | `nexus.cloud.write` | opróżnienie kosza; 204 |
| `GET /files/versions?path=` | `nexus.cloud.read` | poprzednie wersje pliku od najnowszej (`version_id`, rozmiar, czas); folder daje 400 |
| `POST /files/versions/{version_id}/restore` | `nexus.cloud.write` | przywrócenie wersji `{path}` po kontroli wolnego miejsca; bieżąca treść staje się nową wersją; bramka uprawnienia `cloud.versions` czeka na trasę uprawnień `nexus-billing` |
| `GET /favorites` | `nexus.cloud.read` | ulubione pliki i foldery |
| `PUT /favorites/{file_id}`, `DELETE /favorites/{file_id}` | `nexus.cloud.write` | oznaczenie albo zdjęcie ulubionego; 204 |
| `GET /search?q=&cursor=&limit=` | `nexus.cloud.read` | pliki i foldery, których nazwa zawiera frazę (bez rozróżniania wielkości liter, najwyżej 1000 wyników) |
| `GET /shares?path=` | `nexus.cloud.read` | linki publiczne elementu |
| `POST /shares` | `nexus.cloud.write` | link publiczny `{type: "link", path, permission: read\|edit, password, expires_on, label}`; hasło 8–200 znaków, data wygaśnięcia późniejsza niż dziś (bez daty Nextcloud ustawia domyślną z konfiguracji `shareapi_default_expire_date`); 201; wpis `audit_log` `share.public_created` i zdarzenie `cloud.share.created` |
| `PATCH /shares/{share_id}` | `nexus.cloud.write` | zmiana uprawnienia, hasła, daty wygaśnięcia albo etykiety |
| `DELETE /shares/{share_id}` | `nexus.cloud.write` | odwołanie linku; 204; wpis `share.revoked` i zdarzenie `cloud.share.deleted` (`reason=revoked`) |
| `POST /premium-extension-events` | `nexus.cloud.read` | zdarzenie lejka Premium `{extension_id, kind: viewed\|activated, surface: web\|pwa\|desktop\|mobile\|one_webui, session_id}`; identyfikator spoza deklaracji `contracts/schemas/cloud/premium-extensions.json` (a w planie Free także punkt `hidden`) daje 422; 202 bez treści; zdarzenie `cloud.premium_extension.viewed` albo `.activated` (`target=offer` w Free, `service` w innych planach, plan z oświadczenia `nexus_plan`); `viewed` jest publikowane raz na konto, punkt i kartę w ciągu doby; ponad 60 żądań na minutę na konto daje 429 `too-many-requests` (`limit_scope=account`) |
| `POST /devices/{device_id}/webdav-credentials` | `nexus.cloud.write` | nowe hasło aplikacji Nextclouda dla urządzenia `{webdav_url, login, app_password}`; 201, `Cache-Control: no-store`; poprzednie hasło tego urządzenia zostaje cofnięte; wpisy `audit_log` `device.webdav_credentials_issued` i `device.webdav_credentials_revoked` |
| `DELETE /devices/{device_id}/webdav-credentials` | `nexus.cloud.write` | cofnięcie haseł urządzenia; 204 także wtedy, gdy urządzenie nie ma ważnego hasła |
| `GET /sync-info` | `nexus.cloud.read` | `server_url`, `webdav_url`, `uid`, `qr_payload` (`nc://login/server:<adres>`, bez hasła) i odnośniki `apps` do aplikacji Nextcloud na komputer, Androida i iOS |
| `POST /files/archive` | `nexus.cloud.read` | archiwum ZIP `{paths[]}` (foldery rekurencyjnie) przesyłane strumieniowo bez kompresji (ZIP64); nazwy względne wobec folderu nadrzędnego zaznaczenia; jeden element daje nazwę `<element>.zip`, kilka — `pliki.zip`; ponad 1000 plików — 422, ponad 2 GiB łącznie — 413 `payload-too-large` (`max_bytes`) przed wysłaniem pierwszego bajtu |
| `GET /files/thumbnail?file_id=&size=` | `nexus.cloud.read` | miniatura z podglądu Nextclouda (`index.php/core/preview`) w kwadracie `size` 64–1024 pikseli (domyślnie 256) z zachowaniem proporcji; tylko PNG, JPEG, WebP i GIF; plik bez podglądu i folder dają 404; `Cache-Control: private, max-age=3600`, CSP `sandbox` |
| `GET /quota` | `nexus.cloud.read` | przydział Cloud: `allowance_bytes` (`null` bez kwoty Nextclouda), `used_bytes` (`quota-used-bytes`), `available_bytes`, `used_by_source` (`photos` `/Zdjęcia`, `chat` `/Nexus Chat`, `wallet` `/Wallet`, `mail_exports` `/Nexus Mail`, `profile_backups` `/Kopie zapasowe/Nexus One`, `files` reszta, `trash`, `versions` poza `quota-used-bytes`), `measured_at`; pomiar zapisany w `app.storage_usage_reports` (migracja `0006`) i trzymany 30 s w Valkey `cloud:quota:<sub>`; pola migawki `nexus-billing` (`limit_bytes`, `total_used_bytes`, `components`, `state`) mają wartość `null` do czasu trasy uprawnień `nexus-billing` |

Hasło aplikacji leży w tabeli `app.device_webdav_credentials` zaszyfrowane kluczem kont (dane dodatkowe = identyfikator wiersza), bo API OCS cofa hasło aplikacji tylko żądaniem uwierzytelnionym tym hasłem. Przynależność urządzenia do konta sprawdzi lista urządzeń `nexus-identity`; do tego czasu `device_id` jest przyjmowany bez kontroli, a cofnięcie po `identity.device.revoked` czeka na konsumenta zdarzeń. Uprawnienie planu `cloud.desktop_sync` dla `/sync-info` czeka na trasę uprawnień `nexus-billing`.

Udostępnienie innemu kontu Nexus (`type = user`, tabela `share_grants`) wymaga rozpoznania odbiorcy przez `nexus-identity` i dziś daje 422. Uprawnienia planu `cloud.share_links` i `cloud.versions` nie są jeszcze sprawdzane, bo `nexus-billing` nie wystawia trasy odczytu uprawnień.

Zapis, kopia i start przesyłania sprawdzają wolną przestrzeń konta (`quota-available-bytes` Nextclouda) przed przyjęciem treści. Przekroczenie kwoty daje błąd `plan-limit-exceeded` (429) z `limit_name=storage.bytes`, a plik ze złośliwym oprogramowaniem daje błąd `validation-failed` (422); wykrycie trafia do tabeli `app.scan_incidents` (migracja `0008`, kanał `api` albo `service`, działanie `rejected`) i do zdarzenia `cloud.file.quarantined` z `file_id = null`. Skan obejmuje każdy kawałek osobno, więc sygnatura przecięta granicą dwóch kawałków nie zostanie wykryta na tym etapie. Sesje przesyłania leżą w tabeli `app.upload_sessions`; przeterminowane sesje konta są usuwane przy starcie jego nowej sesji.

## Trasy usługowe (port wewnętrzny, prefiks `/api/cloud/v1/internal`)
Token `client_credentials` z zakresem `nexus.cloud.internal`. Plik `src/nexus_cloud/internal/service_clients.json` przypisuje klientowi korzenie folderów w koncie użytkownika, operacje (`write`, `read`, `metadata`, `list`, `folders`, `quota`, `delete_trash`, `delete_permanent`) i limit pliku (`null` — limit zapisu jednym żądaniem, 100 MiB; `0` — klient bez zapisu). Plik spoza korzeni klienta daje 404, operacja spoza listy — 403, klient spoza pliku — 403.

| Klient | Korzeń | Operacje |
|---|---|---|
| `nexus-mail-service` | `/Nexus Mail` | `write`, `read`, `metadata`, `folders`, `quota` |
| `nexus-wallet-service` | `/Wallet` (pliki do 10 MiB) | `write`, `read`, `metadata`, `folders`, `quota`, `delete_trash`, `delete_permanent` |
| `nexus-chat-service` | `/Nexus Chat/Zapisane` | `write`, `metadata`, `folders`, `quota`, `delete_trash`, `delete_permanent` |
| `nexus-home-service` | `/Udostępnione` | `write`, `metadata`, `folders`, `quota` |
| `nexus-photos-service` | `/Zdjęcia` | `read`, `metadata`, `list`, `folders`, `quota`, `delete_trash` |
| `nexus-workspace-service` | `/Nexus/Workspace` | `metadata`, `list`, `folders` |

| Trasa | Opis |
|---|---|
| `POST /users/{sub}/files` | zapis; nagłówki `X-Target-Path` (względem korzenia klienta), `Content-Length` (wymagany), `X-Content-Sha256` (opcjonalny), `X-Conflict: fail\|rename` (domyślnie `fail` — 409); kolejność: 413 `payload-too-large` ponad limit klienta, 429 `plan-limit-exceeded` ponad wolne miejsce (przed odczytem treści), 422 przy niezgodnym skrócie albo złośliwym oprogramowaniu; brakujące foldery powstają; 201 `{file_id, path, etag, size_bytes, sha256}` |
| `GET /users/{sub}/files/{file_id}` | metadane `{file_id, path, type, mime, size_bytes, etag, parent_id, ancestor_ids, mtime}`; `ancestor_ids` obejmuje foldery do korzenia klienta |
| `GET /users/{sub}/files/{file_id}/content` | treść strumieniowo, `Range` |
| `GET /users/{sub}/files?parent_id=&cursor=&limit=` | zawartość folderu w korzeniu klienta (najwyżej 500 pozycji na stronę) |
| `POST /users/{sub}/folders` | `{path}` względem korzenia klienta; 201 po założeniu, 200 dla istniejącego folderu |
| `GET /users/{sub}/quota` | pola jak `GET /quota` |
| `DELETE /users/{sub}/files/{file_id}?mode=trash\|permanent` | do kosza albo trwale; wpis `audit_log` (`file.trashed` albo `file.deleted_permanently`, `actor_type=system`, `actor_id` = klient) |
| `POST /nextcloud-events` | webhooki `webhook_listeners` Nextclouda z nagłówkiem `X-Nexus-Webhook-Secret` (porównanie w czasie stałym, błędny sekret — 401); `NodeCreatedEvent` — `cloud.file.created` albo `cloud.folder.created`, `NodeWrittenEvent` — `cloud.file.updated` (`previous_etag` z tabeli `app.nextcloud_file_state`), `NodeRenamedEvent` — `cloud.file.moved`, `NodeDeletedEvent` — `cloud.file.deleted` (`trash_item_id` z kosza), `NodeRestoredEvent` — `cloud.file.restored`; `source` = `nexus-cloud/worker`; powtórzony webhook nie tworzy drugiego zdarzenia (`app.nextcloud_webhook_receipts`, migracja `0007`); konta spoza `cloud_accounts` i ścieżki spoza `/<uid>/files/` są pomijane; przyjęte zdarzenie oznacza konto do pomiaru (`pending_since`) i usuwa `cloud:quota:<sub>` z Valkey; 204 |
| `GET /search-documents/{file_id}?user_id=`, `GET /search-documents?user_id=&path_prefix=&cursor=&limit=` | klient `nexus-search-service`; `SearchDocument` (`schema_version` 1, `source=cloud`, `deep_link` `/cloud/files/{file_id}`, `facets` `mime`, `path`, `size`, `node_type`, `source_version` = `etag`); lista rosnąco po `fileid`, najwyżej 500 na stronę; konto spoza `cloud_accounts` — 404 |
| `GET /search-documents/{file_id}/content?user_id=&etag=&exp=&nonce=&sig=` | treść pliku do ekstrakcji (`content_url` dokumentów PDF, DOCX, ODT, XLSX, HTML i tekstu do 10 MB); podpis HMAC-SHA256 ważny 300 s i jednorazowy (Valkey); błędny albo wygasły podpis — 403, zmieniony plik — 409 |

Zapis usługowy przyjmuje dziś treść jednym żądaniem (do 100 MiB); zapis strumieniowy przez Nextcloud chunking v2 dla większych eksportów Mail pozostaje do wykonania. Udziały kont (`user-shares`), sprawdzenie dostępu (`resources/*/access`), `accounts/{sub}` i foldery źródłowe zdjęć (`photo_sources`) czekają na `nexus-identity` i Photos.

## Zmienne środowiska
| Zmienna | Znaczenie |
|---|---|
| `DANACO_NEXUS_2_ISSUER` | wystawca tokenów (wymagana) |
| `DANACO_NEXUS_2_JWKS_URL` | adres zestawu kluczy; domyślnie `<DANACO_NEXUS_2_ISSUER>/.well-known/jwks.json` |
| `DANACO_NEXUS_2_CLOUD_DATABASE_URL_FILE` | plik z adresem bazy (wymagana) |
| `DANACO_NEXUS_2_CLOUD_NEXTCLOUD_URL` | adres instancji Nextcloud (wymagana) |
| `DANACO_NEXUS_2_CLOUD_NEXTCLOUD_PUBLIC_URL` | adres Nextclouda widziany przez urządzenia i aplikacje Nextcloud (`webdav_url`, `server_url`); domyślnie `DANACO_NEXUS_2_CLOUD_NEXTCLOUD_URL` |
| `DANACO_NEXUS_2_CLOUD_NEXTCLOUD_ADMIN_USER`, `DANACO_NEXUS_2_CLOUD_NEXTCLOUD_ADMIN_PASSWORD_FILE` | konto administracyjne Nextcloud, którym usługa zakłada konta dysku (API provisioning OCS) (wymagane) |
| `DANACO_NEXUS_2_CLOUD_ACCOUNT_KEY_FILE` | plik z kluczem 32 bajtów w base64 (`openssl rand -base64 32`); klucz szyfruje AES-256-GCM hasła kont Nextcloud w tabeli `app.cloud_accounts` i hasła aplikacji urządzeń w tabeli `app.device_webdav_credentials` (wymagana); zmiana klucza odcina dostęp do istniejących kont |
| `DANACO_NEXUS_2_CLOUD_CONTENT_URL_KEY_FILE` | plik z kluczem podpisu `content_url` dokumentów Search (opcjonalna; bez niej dokumenty nie mają `content_url`) |
| `DANACO_NEXUS_2_CLOUD_INTERNAL_URL` | adres portu wewnętrznego w `content_url`; domyślnie `http://127.0.0.1:<port wewnętrzny>` |
| `DANACO_NEXUS_2_CLOUD_WEBHOOK_SECRET_FILE` | plik z sekretem nagłówka `X-Nexus-Webhook-Secret` webhooków `webhook_listeners` Nextclouda (opcjonalna; bez niej `POST /internal/nextcloud-events` odpowiada 404) |
| `DANACO_NEXUS_2_CLOUD_CLAMD_SOCKET` | gniazdo clamd (wymagana) |
| `DANACO_NEXUS_2_CLOUD_API_PORT`, `DANACO_NEXUS_2_CLOUD_INTERNAL_PORT` | porty nasłuchu (domyślnie 9290 i 9291, tylko `127.0.0.1`) |
| `DANACO_NEXUS_2_CLOUD_PROBE_USER`, `DANACO_NEXUS_2_CLOUD_PROBE_PASSWORD_FILE` | konto kontroli głębokiej (`kind=heavy`) |
| `DANACO_NEXUS_2_CLOUD_VERSION` | wersja zgłaszana w metrykach; domyślnie wersja pakietu |
| `CREDENTIALS_DIRECTORY` | katalog plików z sekretami; ścieżki względne zmiennych `*_FILE` liczy się od niego |
| zmienne magistrali zdarzeń | nazwy definiuje pakiet `nexus-events` (`nexus_events.config`): środowisko, gniazdo Valkey, użytkownik i hasło |

## Układ
| Ścieżka | Rola |
|---|---|
| `src/nexus_cloud/` | kod: `settings.py`, `app.py`, `server.py`, `worker.py`, `auth.py`, `errors.py`, `api/`, `internal/`, `readiness/`, `scanning/`, `files/` (ścieżki), `nextcloud/` (WebDAV, konta, udziały, hasła aplikacji), `storage/` (pomiar przestrzeni), `maintenance.py` (sprzątanie), `identity_events.py` (konsument `cloud.events`) |
| `tests/` | testy usługi (`support/` — instancje PostgreSQL, Valkey i clamd oraz lokalni wystawcy tokenów) i kontraktowe (`contract/`) |
| `pyproject.toml`, `ruff.toml` | pakiet `nexus-cloud-api`, konfiguracja testów, typów i reguł ruff |

Kontrakty usługi leżą w `contracts/schemas/cloud/`, migracje w `databases/migrations/cloud/`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
