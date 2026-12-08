<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0039-linux-packages.md -->
<!-- Responsibility:   Documents 0039-linux-packages.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0039: Pakiety instalacyjne Nexus One dla Linuksa

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

Etap wydań wymaga pakietów instalacyjnych przeglądarki. Chromium 154 buduje pakiety deb i rpm celami
`//chrome/installer/linux:<kanał>` (`stable`, `beta`, `unstable`). Tożsamość pakietu (nazwa, katalog instalacji,
nazwa w menu, opis, opiekun, identyfikator RDN) pochodzi z pliku `common/chromium-browser.info` dla budowy bez
marki Google. Nazwa pliku wynikowego jest zapisana w `BUILD.gn` na stałe (`chromium-browser`).

Aktualizacje Nexus One dostarcza własny updater z serwera Omaha (ADR-0007, ADR-0027). Pakiety deb i rpm są
instalatorami pierwszej instalacji i pakietami dla dystrybucji zarządzanych przez administratorów.

## Decyzja

- Plik `chromium-browser.info` jest nadpisany w `overrides/` wartościami Nexus One: pakiet `nexus-one`, katalog
  `/opt/danaco/nexus-one`, nazwa w menu „Nexus One”, RDN `pl.danaco.NexusOne`, opiekun Danaco.
- Łatka 0012 zmienia nazwę pakietu w `chrome/installer/linux/BUILD.gn` z `chromium-browser` na `nexus-one`, więc
  pliki wynikowe to `nexus-one-<kanał>_<wersja>-1_amd64.deb` i `nexus-one-<kanał>-<wersja>-1.x86_64.rpm`.
- Katalog zasad administratora pozostaje ścieżką Chromium (`/etc/chromium/policies`). Zmiana ścieżki wymagałaby
  łatki w `chrome_paths` i nie daje użytkownikom korzyści.
- Poprawność pakietu sprawdza test instalacji w czystym kontenerze Debiana: `apt install` pakietu, uruchomienie
  `nexus-one --version` i sprawdzenie pliku `.desktop` (`scripts/verify-linux-package.sh`).

## Konsekwencje

- Adresy produktu w metadanych pakietu (`PRODUCTURL`, `HELPURL`) wskazują domenę wydania. Do czasu rozwiązania blokady „Hosting usług Nexus One” domena
  nie jest opublikowana.
- Repozytorium apt/yum z podpisanymi metadanymi to osobny etap wydań. Wymaga klucza podpisu repozytorium od
  właściciela (jak w blokadach „Podpis Authenticode” i „Podpis i notaryzacja macOS” dla innych platform).

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
