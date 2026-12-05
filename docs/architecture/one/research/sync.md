<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/one/research/sync.md -->
<!-- Responsibility:   Documents sync.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Silnik synchronizacji i protokół

## Klient (przeglądarka)

| Element | Opis | Ścieżki |
|---|---|---|
| `SyncServiceImpl` | stan synchronizacji profilu, włączanie typów, uwierzytelnianie | `components/sync/service/sync_service_impl.cc` |
| Fabryka usługi | tworzenie usługi per profil | `chrome/browser/sync/sync_service_factory.cc` |
| `SyncManagerImpl` | cykl sync (GetUpdates/Commit), adres `…/command/` (`kSyncServerSyncPath`) | `components/sync/engine/sync_manager_impl.cc` |
| HTTP | wysyłka protobufów przez URLLoader | `components/sync/engine/net/http_bridge.cc` |
| Adres serwera | `--sync-url` → `--gaia-config` → adres domyślny zależny od kanału | `components/sync/base/sync_util.cc` (`GetSyncServiceURL`) |
| Typy danych | enum `DataType` | `components/sync/base/data_type.h` |
| Szyfrowanie | Nigori: klucze z frazy (scrypt) lub keystore | `components/sync/model/crypto/nigori.cc`, `components/sync/protocol/nigori_specifics.proto` |
| Serwer testowy Chromium | implementacja referencyjna serwera w C++ | `components/sync/test/fake_server.cc` |

## Protokół

Zdefiniowany w `components/sync/protocol/sync.proto`:

- `ClientToServerMessage` z polem `message_contents`: `COMMIT = 1`, `GET_UPDATES = 2`, `CLEAR_SERVER_DATA = 5`;
  `share` (identyfikator konta), `protocol_version`, `bag_of_chips`, `client_status`, `invalidator_client_id`.
- `CommitMessage`: lista `SyncEntity` (`components/sync/protocol/sync_entity.proto`) z `id_string`, `parent_id_string`,
  `version`, `ctime`/`mtime`, `name`, `specifics`, `deleted`, `client_tag_hash`, `originator_cache_guid`,
  `originator_client_item_id`; `cache_guid` klienta.
- `GetUpdatesMessage`: `from_progress_marker` per typ (nieprzezroczysty token postępu), `need_encryption_key`,
  `get_updates_origin`.
- `ClientToServerResponse`: `commit` (wyniki per encja: `SUCCESS`, `CONFLICT`, `TRANSIENT_ERROR` … z nowym `id_string` i `version`),
  `get_updates` (encje, `new_progress_marker`, `changes_remaining`, `encryption_keys`), `error_code`, `store_birthday`.
- `EntitySpecifics` (`components/sync/protocol/entity_specifics.proto`): 61 pól specyfikacji typów + `encrypted`
  (`EncryptedData`) — gdy typ jest szyfrowany, treść leży wyłącznie w `encrypted`.

## Semantyka konfliktów (wymagana od serwera)

1. Commit encji z `version` różną od bieżącej wersji serwera → `CONFLICT`; klient pobiera stan serwera i rozstrzyga
   lokalnie (dla większości typów: wygrywa nowsza zmiana; zakładki: scalanie pozycji).
2. Nowa encja (`version = 0`) z istniejącym `client_tag_hash` → serwer traktuje jako aktualizację istniejącej (typy tagowane).
3. `store_birthday` identyfikuje „wcielenie” danych konta — po `CLEAR_SERVER_DATA` zmienia się i klient wykonuje pełną resynchronizację.
4. Progress marker musi być monotoniczny per typ; serwer zwraca zmiany z wersją większą niż marker.

## Uwierzytelnianie

`SyncServiceImpl` pobiera token OAuth przez `IdentityManager` (`components/signin/public/identity_manager/identity_manager.h`)
dla zakresu sync i wysyła go jako `Authorization: Bearer`. Nexus podmienia źródło tokenu: konto Nexus zalogowane w profilu
dostarcza access token (JWT) z `nexus-account`; serwer sync weryfikuje go przez JWKS.

## Wnioski dla Nexus

- Serwer Nexus Sync implementuje dokładnie powyższą semantykę; test zgodności porównuje zachowanie z `fake_server.cc`.
- Adres serwera zmieniany łatką w `GetSyncServiceURL` (trzeci, ostatni element kolejności ustalania adresu z tabeli powyżej: adres domyślny) na adres Nexus z pliku konfiguracyjnego budowy.
  Chromium 154 nie ma polityki zmieniającej adres sync — dla firm adres ustawia się przełącznikiem w pliku `initial_preferences`/skrócie.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
