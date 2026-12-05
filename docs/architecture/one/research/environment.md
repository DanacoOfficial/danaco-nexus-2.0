<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/one/research/environment.md -->
<!-- Responsibility:   Documents environment.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Środowisko wykonawcze (rozpoznanie wstępne przed pracą)

Data pomiaru: 29.09.2026. Host: Nexus 1.0.

| Parametr | Wartość | Wymaganie budowy Chromium | Ocena |
|---|---|---|---|
| System | Ubuntu 26.04.1 LTS (`resolute`), jądro 7.0.0-34-generic, x86_64 | Linux x86_64 | spełnia |
| Rdzenie (`nproc`) | 32 | min. 16 | spełnia |
| RAM | 125 GiB (+15 GiB swap) | 64 GiB zalecane | spełnia |
| Wolne miejsce | 799 GB na `/danaco` (md RAID, 1,7 TB) | 250 GB SSD | spełnia |

## Narzędzia

| Narzędzie | Wersja | Uwagi |
|---|---|---|
| git | 2.53.0 | |
| python3 | 3.13.15 | |
| node | 26.8.2 | |
| pnpm | 12.4.2 | |
| go | dostępny w `PATH` | |
| ninja | 1.13.2 | Chromium używa własnego `ninja`/`siso` z depot_tools |
| clang | systemowy | Chromium używa własnego clang pobieranego przez `gclient runhooks` |
| docker | brak | zastąpiony bezrootowym podmanem (ADR-0012) |
| actionlint | 1.7.12 | kontrola wydań |
| trivy | 0.74.0 | skan kontenerów |
| gitleaks | 8.30.1 | skan sekretów |
| osv-scanner | 2.6.0 | SCA |
| semgrep, codeql, zap, axe | dostępne w `PATH` | przegląd bezpieczeństwa |
| psql, valkey-server | dostępne | lokalne bazy poza kontenerami |
| ollama | brak | instalacja w fazie asystenta lokalnego |
| Microsoft Edge | brak | porównanie wydajności w pomiarach wydajności |

## Wersja Chromium

Kanał Stable dla Linux według `chromiumdash.appspot.com/fetch_releases?channel=Stable&platform=Linux`
(odczyt 29.09.2026): **154.0.8037.57**, commit `73c14f6228d7cd537c855007e8f88678969cc0eb`,
pozycja gałęzi głównej 1689415. Wersja przypięta w `apps/one-browser/CHROMIUM_VERSION`.

Windows pokazywał w tym samym czasie 155.0.8059.12 w stopniowym wdrażaniu kanału Stable — linia 155
nie jest jeszcze Stable na wszystkich platformach, dlatego przypięto 154.

## Wnioski

- Host spełnia wymagania budowy Chromium dla Linux x64 — budowa lokalna jest możliwa.
- Host jest serwerem produkcyjnym (poczta, Caddy, API Danaco Nexus): budowa i pobieranie działają
  z `nice -n 19` i `ionice -c3`, a kompilacja z ograniczeniem `-j 24`.
- Budowy Windows i macOS wymagają innych hostów (`BLOCKERS.md`).

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
