<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0041-no-gcm-sync-polling.md -->
<!-- Responsibility:   Documents 0041-no-gcm-sync-polling.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0041: Bez GCM/FCM — Sync przez odpytywanie z interwałem ustalanym przez serwer

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

Klient GCM Chromium (`components/gcm_driver`) łączy się z serwerami Google. Rejestruje urządzenie i utrzymuje
połączenie MCS. Log przeglądarki Nexus One pokazuje te połączenia także w profilu, który nie był zalogowany do
żadnego konta (`registration_request.cc: PHONE_REGISTRATION_ERROR`, `QUOTA_EXCEEDED`,
`mcs_client.cc: Authentication Failed`). Jest to połączenie z usługą Google przy każdej instalacji, wbrew ADR-0010
(ustalenie przeglądu bezpieczeństwa o kliencie GCM).

GCM w Chromium służy do:

- unieważnień Sync przez FCM (`components/sync/invalidations`): serwer Google powiadamia przeglądarkę o zmianach
  z innych urządzeń;
- Web Push (Push API) — powiadomień wysyłanych przez witryny przez FCM;
- rejestracji Instance ID innych funkcji Google.

Serwer Sync Nexus (ADR-0022) nie wysyła powiadomień FCM. Nie ustawiał też interwału odpytywania, więc przeglądarka
używała domyślnego interwału Chromium (godziny). Zmiany z innych urządzeń trafiały do profilu dopiero przy
najbliższym pobraniu wywołanym lokalną aktywnością. Test dwóch profili pokazał, że hasło zapisane w profilu A nie
dotarło do profilu B w ciągu 2 minut.

PRD nie wymaga Web Push (BR-*, SY-*, AS-*).

## Decyzja

- Łatka 0013: `GCMDriverDesktop::EnsureStarted` zwraca `GCM_DISABLED`. Klient GCM nie startuje, więc nie ma
  połączeń z Google. Rejestracje (Instance ID, Push API) kończą się błędem, który Chromium obsługuje jak
  niedostępność usługi.
- Unieważnienia Sync zastępuje odpytywanie. Serwer Sync w każdej udanej odpowiedzi ustawia
  `client_command.set_sync_poll_interval` na wartość zmiennej `SYNC_POLL_INTERVAL_SECONDS` (domyślnie 120 s,
  zakres 15–86 400 s). Chromium stosuje ją bez dolnego ograniczenia (`syncer_proto_util.cc`).
- Opóźnienie zmian między urządzeniami wynosi najwyżej jeden interwał, a przy lokalnej aktywności urządzenia
  mniej. Test `sync-two-profiles.mjs` sprawdza dostarczenie zmian do profilu B bez jego aktywności.

## Konsekwencje

- Witryny nie mogą wysyłać powiadomień Web Push. Push API zwraca błąd rejestracji. Powiadomienia z otwartych kart
  (Notifications API) działają. Web Push wymagałby własnej usługi push Nexus — to osobna decyzja, jeśli
  pojawi się wymaganie produktowe.
- Obciążenie serwera Sync: przy N aktywnych przeglądarkach odpytywanie daje około N / 120 żądań GetUpdates na
  sekundę (100 tysięcy przeglądarek ≈ 830 żądań/s). Interwał można zwiększyć zmienną bez wydania przeglądarki.
  Pomiar wydajności API (p95 poniżej 200 ms przy 1000 żądań/s na instancję Account) obejmuje prostsze żądania, więc skalowanie Sync jest
  sprawdzane osobno przed wdrożeniem (blokada „Hosting usług Nexus One”).

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
