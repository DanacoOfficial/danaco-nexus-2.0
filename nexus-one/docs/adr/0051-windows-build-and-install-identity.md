<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# ADR-0051: Budowa Windows z Linuksa i tożsamość instalacji Nexus One

- Status: przyjęta
- Data: 2026-10-01
- Dotyczy: blokada „Buildy Windows x64 / ARM64” (`BLOCKERS.md`), ADR-0043 (platformy)

## Kontekst

Właściciel wymaga wersji Windows. Na danaco-nexus są MSVC 14.51 i Windows SDK 10.0.28000.2270 spakowane
w układzie `depot_tools` (`/danaco-nexus/danaco-programs/kod/msvc`) oraz maszyna testowa Windows 11
(`/danaco-nexus/danaco-programs/kod/maszyna-windows`). Na tym samym serwerze i tej samej maszynie testowej pracuje druga
kompilacja Nexus One (linia 2, repozytorium Nexus One) z tożsamością „Danaco\Nexus One”.

## Decyzja

- Budowa krzyżowa na Linuksie: `.gclient` z `target_os = ["linux", "win"]` (`NEXUS_TARGET_OS="linux win"
  scripts/sync.sh` po wczytaniu `pakiet-chromium/chromium.env`), wariant `win_x64_dev` (bez `dcheck_always_on`)
  do testów i `win_x64_official` do wydań; cele `chrome` i `mini_installer`.
- Tożsamość instalacji (łatka 0018): katalogi i rejestr „Danaco Group\Nexus One”, `base_app_id`
  `DanacoGroup.NexusOne`, ProgID `DgNexusOneHTM`/`DgNexusOnePDF`, schemat bezpośredniego uruchomienia
  `danaco-nexus-one`, własne GUID Active Setup i CLSID powiadomień, usługi podniesienia uprawnień i śledzenia.
  Identyfikatory interfejsów COM (IID) zostają jak w Chromium — są zapisane w plikach IDL.
- Ikony Windows i kafelki menu Start z assetów marki (`scripts/import-brand-assets.sh`).

## Konsekwencje

- Instalacje obu kompilacji Nexus One na jednej maszynie nie nadpisują się (poza nazwą skrótu „Nexus One”).
- Podpis Authenticode instalatora wymaga certyfikatu (blokada „Podpis Authenticode”); bez niego SmartScreen ostrzega przy instalacji.
- `chrome/test/mini_installer/variable_expander.py` zawiera stare CLSID Chromium — testy `mini_installer`
  Chromium nie są uruchamiane w kontrolach jakości Nexus One.
