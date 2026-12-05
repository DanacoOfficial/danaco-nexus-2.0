<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0022-sync-server-semantics.md -->
<!-- Responsibility:   Documents 0022-sync-server-semantics.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0022: Semantyka serwera Nexus Sync i egzekwowanie szyfrowania end-to-end

- Status: przyjęta; doprecyzowuje ADR-0014
- Data: 2026-09-30

## Kontekst

ADR-0005 wybrał serwer protokołu Chromium Sync w `nexus-account`, ADR-0014 — obowiązkową frazę użytkownika
(Custom Passphrase) dla danych wrażliwych. Implementacja wymagała rozstrzygnięcia trzech kwestii:
jak przechowywać `EntitySpecifics` (61+ typów, nowe co kilka wersji Chromium), jaką semantykę konfliktów
przyjąć oraz czy serwer wydaje klucz Keystore.

## Rozważone opcje

| Kwestia | Opcja A | Opcja B (wybrana) |
|---|---|---|
| `specifics` | pełny schemat wszystkich `*.proto` i dekodowanie | nieprzezroczyste bajty; serwer czyta tylko numer pola typu i obecność `encrypted` |
| Konflikty | `LoopbackServer` domyślnie (ostatni zapis wygrywa) | wykrywanie wersji jak serwer produkcyjny Chromium (`CONFLICT`) |
| Klucz Keystore | nigdy nie wydawany | wydawany na żądanie (`need_encryption_key`), jak wymaga bootstrap Nigori klienta |

Opcja A dla `specifics` gubi pola nieznane w przypiętej wersji protokołu (protobufjs pomija nieznane pola)
i wymaga aktualizacji schematu przy każdym wydaniu Chromium. Brak klucza Keystore blokuje inicjalizację
Nigori klienta (`NigoriSyncBridgeImpl` oczekuje kluczy Keystore przed migracją), zanim użytkownik ustawi frazę.

## Decyzja

- Podzbiór `sync.proto` z identycznymi numerami pól; `specifics`, `unique_position`, metadane współpracy
  jako `bytes` — przechowywane i odsyłane bajt w bajt. Typ danych = numer pola w `EntitySpecifics`.
- Semantyka `LoopbackServer` z Chromium 154: encje stałe (`google_chrome_bookmarks`, `google_chrome_nigori`,
  foldery `bookmark_bar`, `other_bookmarks`, `synced_bookmarks`), identyfikatory `<numer_pola>_<id>`,
  kasowanie poddrzewa zakładek, `store_birthday` zmieniany przez `CLEAR_SERVER_DATA` (`NOT_MY_BIRTHDAY`),
  partie `GetUpdates` po 500 encji z `changes_remaining`; dodatkowo wykrywanie konfliktów wersji.
- Klucz Keystore (16 B, zaszyfrowany kopertą AES-256-GCM w bazie) jest wydawany na żądanie, ale
  **dane wrażliwe** (hasła, autouzupełnianie, dane kontaktowe, passkeys, sieci Wi-Fi) serwer przyjmuje
  wyłącznie, gdy Nigori konta ma `passphrase_type = CUSTOM_PASSPHRASE` i treść leży w polu `encrypted`.
  Klucz frazy powstaje po stronie klienta (scrypt) — serwer go nie zna. Powrót z frazy do Keystore
  jest odrzucany (wymaga `CLEAR_SERVER_DATA`).
- Operacje jednego konta są serializowane blokadą wiersza `sync_accounts` — wersje encji rosną monotonicznie.

## Konsekwencje

- Dane wrażliwe na serwerze są wyłącznie szyfrogramami; test integracyjny sprawdza to na poziomie bazy.
- Serwer działa z nowszymi klientami bez zmian schematu, dopóki nie zmieni się kontrakt `SyncEntity`.
- Test zgodności z przeglądarką (dwa profile) wymaga łatek klienta z F8 (adres serwera, token konta Nexus).

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
