<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0027-updater-client-identity.md -->
<!-- Responsibility:   Documents 0027-updater-client-identity.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0027: Klient aktualizacji Nexus One — tożsamość, serwer i klucz CUP

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

ADR-0007 wybrał `//chrome/updater` z własnym serwerem Omaha 4 (`nexus-infra/update-server`). W Chromium 154:

- Gałąź `chrome/updater/branding.gni` bez marki Google wskazuje serwer testowy Google
  (`omaha-qa.sandbox.google.com`), nazwy „Chromium” i wspólne z Chromium identyfikatory GUID (appid, klasy
  i interfejsy COM, muteksy).
- `components/update_client/request_sender.cc` ma na stałe klucz publiczny CUP serwera Google. Ten klient
  obsługuje updater i component updater.
- Component updater pobiera komponenty z `update.googleapis.com` (sprzeczne z ADR-0010).

## Decyzja

Łatka `0004-nexus-updater-identity.patch`:

- **Tożsamość.** Gałąź bez marki Google w `branding.gni` dostaje:
  - nazwy „Nexus One” i firmę Danaco;
  - identyfikatory pakietów macOS `pl.danaco.*`;
  - nowe, stałe identyfikatory GUID wszystkich appid, klas i interfejsów COM oraz muteksów. Nexus One
    i Chromium mogą więc być zainstalowane obok siebie bez konfliktu rejestracji COM ani usług.
- **Adresy.** `update_check_url` updatera i domyślny adres component updatera wskazują `nexus_update_url`
  (argument GN, `nexus/build/config.gni`). Component updater pobiera wyłącznie komponenty publikowane przez Nexus,
  a dla pozostałych serwer odpowiada `noupdate`.
- **CUP.** Klucz publiczny ECDSA P-256 (SubjectPublicKeyInfo w base64) i jego wersja pochodzą z argumentów GN
  `nexus_cup_public_key` i `nexus_cup_key_version`.
  - Budowa oficjalna bez klucza kończy się błędem `gn gen` (asercja w `//nexus/build`).
  - Budowa deweloperska bez klucza zachowuje klucz Chromium. Odpowiedzi serwera Nexus nie przechodzą wtedy
    weryfikacji, więc aktualizacje są wyłączone (fail-closed), a nie przyjmowane bez podpisu.
  - Podpis ML-DSA (`kPqcCupSigning`) pozostaje dla klucza Chromium. Serwer Nexus podpisuje ECDSA.
- **Raporty awarii i telemetria updatera.** Adresy są puste (`crash_upload_url`, `updater_event_logging_url`) —
  brak usług Google, a serwer raportów Nexus to decyzja etapów kontroli bezpieczeństwa i wydań.

## Konsekwencje

- Klucz prywatny CUP istnieje wyłącznie w menedżerze sekretów wdrożenia (Secret `cup.pem` serwera aktualizacji).
  Jego wygenerowanie i wpisanie klucza publicznego do argumentów budów oficjalnych należy do właściciela — BLOCKERS, blokada „Klucz CUP serwera aktualizacji”.
- Zmiana klucza oznacza nową wersję klucza: serwer odrzuca `cup2key` z nieznaną wersją (403), a klient nowej wersji
  przeglądarki wysyła nową wersję.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
