<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0007-updater.md -->
<!-- Responsibility:   Documents 0007-updater.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0007: Nexus Updater — Omaha 4 (Windows, macOS), repozytoria APT/RPM (Linux)

- Status: przyjęta
- Data: 2026-09-29

## Kontekst i problem

Przeglądarka musi się aktualizować automatycznie, z kanałami Stable / Beta / Dev, aktualizacjami różnicowymi i rollbackiem.
Chromium zawiera `//chrome/updater` — wieloplatformowy klient protokołu Omaha 4 (Windows i macOS), następcę Google Update i Keystone.

## Rozważone warianty dla macOS

| Kryterium | `//chrome/updater` | Sparkle 2 |
|---|---|---|
| Kod wspólny z Windows | tak (ten sam klient, ten sam serwer) | nie (appcast XML) |
| Aktualizacje różnicowe | tak (puffin / zucchini, `CRX3`) | delta w formacie Sparkle |
| Aktualizacja w tle bez uruchomionej przeglądarki | tak (usługa systemowa `launchd`) | nie (w procesie aplikacji) |
| Polityki dla firm (wstrzymanie, kanał, wersja docelowa) | tak (polityki updatera) | ograniczone |
| Rollback | tak (`rollback_allowed` + wersja docelowa) | nie |

## Wynik decyzji

- Windows i macOS: `//chrome/updater` z brandingiem Nexus (`chrome/updater/branding.gni` — łatka ustawia
  nazwę firmy, identyfikatory aplikacji, adresy `UPDATE_CHECK_URL`, `CRASH_UPLOAD_URL`) i własny serwer Omaha 4
  w `nexus-infra/update-server` (Go: endpoint `/service/update2/json`, podpisane odpowiedzi CUP-ECDSA,
  kanały przez atrybut `ap`, rollout procentowy przez `cohort`, rollback przez `targetversionprefix` + `rollback_allowed`).
- Linux: repozytoria APT (`deb`, podpis `InRelease` GPG) i RPM (`repomd.xml.asc`, podpisane pakiety),
  z kanałami jako osobne komponenty/repozytoria (`stable`, `beta`, `dev`); AppImage z `zsync` (aktualizacja różnicowa).
- Pakiety aktualizacji różnicowych: `zucchini` z drzewa Chromium (`components/zucchini`).

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
