<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0005-sync-server-chromium-protocol.md -->
<!-- Responsibility:   Documents 0005-sync-server-chromium-protocol.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0005: Serwer synchronizacji implementuje protokół Chromium Sync jako moduł `nexus-account`

- Status: przyjęta
- Data: 2026-09-29

## Kontekst i problem

Przeglądarka ma synchronizować zakładki, hasła, historię, ustawienia, kolekcje, workspace'y, otwarte karty,
rozszerzenia i profile. Chromium zawiera kompletny silnik synchronizacji po stronie klienta
(`components/sync/`), który rozmawia z serwerem protokołem `ClientToServerMessage`/`ClientToServerResponse`
(protobuf, `components/sync/protocol/sync.proto`) przez HTTP POST na `<sync_url>/command/`.

## Czynniki decyzji

- ilość kodu klienta do napisania i utrzymania,
- poprawność semantyki konfliktów (wersje, `originator_cache_guid`, `client_tag_hash`),
- szyfrowanie end-to-end,
- wspólne uwierzytelnianie z kontem Nexus.

## Rozważone warianty

1. Serwer protokołu Chromium Sync (jak `chromium/components/sync/test/fake_server` i projekty
   `ungoogled`/`brave sync`) + natywny silnik klienta skierowany na serwer Nexus łatką adresu domyślnego w `components/sync/base/sync_util.cc` (`GetSyncServiceURL`); `--sync-url` pozostaje do testów.
2. Własny protokół REST i własny silnik klienta w C++.
3. Wydzielona usługa `nexus-sync` poza `nexus-account`.

## Wynik decyzji

Wariant „Serwer protokołu Chromium Sync”, jako moduł `SyncModule` w `nexus-account` (osobny kontroler `/sync/command/`,
osobne tabele, osobny limit zapytań), wydzielalny do osobnego wdrożenia tym samym obrazem z innym
zestawem modułów (`DANACO_NEXUS_2_MODULES=sync`).

- Uwierzytelnianie: nagłówek `Authorization: Bearer <access token Nexus>` — przeglądarka dostaje token z logowania
  kontem Nexus (łatka `IdentityManager` — dostawca kont Nexus zamiast Gaia).
- Szyfrowanie: hasła i typy wrażliwe przesyłane jako `EntitySpecifics.encrypted` (`EncryptedData`),
  klucz z frazy (Custom Passphrase, `scrypt`) wyprowadzony po stronie klienta — natywny mechanizm Chromium.
  Serwer przechowuje `specifics` jako nieprzezroczyste bajty i odrzuca niezaszyfrowane hasła (`PASSWORD` bez `encrypted`).
  Nexus wymusza tryb Custom Passphrase dla typów wrażliwych (ADR-0014).
- Typy własne Nexus (kolekcje, workspace'y) przenoszone jako nowe pola `EntitySpecifics` w łatce na `sync.proto`
  i `DataType` — z numerami pól z zakresu zarezerwowanego dla Nexus (≥ 900000).

### Konsekwencje pozytywne

- Silnik klienta, kolejki offline, rozwiązywanie konfliktów, szyfrowanie — z Chromium, przetestowane na miliardach urządzeń.
- Jedna baza użytkowników i jeden token dla konta i synchronizacji.

### Konsekwencje negatywne

- Serwer musi śledzić zmiany protokołu w nowych wersjach Chromium (plik `sync.proto` kopiowany z przypiętej wersji; test zgodności porównuje).

## Porównanie wariantów

| Kryterium | Protokół Chromium | Własny protokół | Osobna usługa |
|---|---|---|---|
| Kod klienta do napisania | minimalny (typy Nexus) | cały silnik | minimalny |
| E2E | natywne (`Nigori`, custom passphrase) | do napisania | natywne |
| Konta i tokeny | wspólne | wspólne | wymaga federacji tokenów |
| Skalowanie | osobne wdrożenie tym samym obrazem | — | osobne |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
