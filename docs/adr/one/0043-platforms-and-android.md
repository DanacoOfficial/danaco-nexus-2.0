<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0043-platforms-and-android.md -->
<!-- Responsibility:   Documents 0043-platforms-and-android.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0043: Platformy pierwszego wydania — Linux, Windows, macOS i Android

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

PRD obejmował przeglądarkę desktopową (Linux, Windows, macOS). Właściciel rozszerzył pierwsze wydanie
o Androida.

## Decyzja (właściciel, 2026-09-30)

- Pierwsze wydanie: Linux, Windows, macOS i Android.
- Android — **rdzeń i usługi**: marka Nexus One, logowanie kontem Nexus, Sync z desktopem (zakładki, hasła,
  karty), strona nowej karty, prywatne ustawienia domyślne (ADR-0010, ADR-0044) i asystent Nexusa jako
  osobny ekran. Funkcje typowo desktopowe (panel boczny, Workspaces w wersji WebUI) nie są przenoszone 1:1.
- Dystrybucja Androida: Google Play oraz podpisany APK do pobrania ze strony Nexus z własnym kanałem aktualizacji.
- Android to nowa faza (faza Androida) po domknięciu desktopu: `target_os = ["android"]` w `.gclient`, osobne argumenty
  `android_arm64_*.gn`, łatki w wariantach Androida, testy na emulatorze (na Nexus 1.0 działają `adb`
  i emulator).

## Konsekwencje

- Nowe blokady: konto Google Play Console (blokada „Android w Google Play”); klucz podpisu aplikacji generowany na danaco-nexus.
- Dodatkowe około 40 GB drzewa Chromium i osobne budowy.
- PRD do uzupełnienia o wymagania Androida.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
