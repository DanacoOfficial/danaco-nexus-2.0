<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0052-single-repository.md -->
<!-- Responsibility:   Documents 0052-single-repository.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0052: Jedno repozytorium git całego projektu ze zdalnym repozytorium na GitHubie

- Status: przyjęta
- Data: 2026-10-01
- Zastępuje: ADR-0011

## Kontekst

Projekt miał siedem osobnych repozytoriów git (dokumentacja przekrojowa i sześć komponentów w podkatalogach,
ADR-0011), żadne bez zdalnego repozytorium. Właściciel wymaga jednego repozytorium całego projektu ze zdalnym
repozytorium na GitHubie.

## Decyzja

- Repozytorium `nexus-one1` obejmuje wszystkie komponenty. Historia każdego komponentu jest zachowana:
  przepisana do jego podkatalogu (`git filter-repo --to-subdirectory-filter`) i scalona
  (`--allow-unrelated-histories`); pliki komponentów pozostały w tych samych ścieżkach.
- Zdalne repozytorium: prywatne `https://github.com/DanacoGroup/nexus-one`, gałąź `main`.
- CI w `.github/workflows/`: potok na komponent, uruchamiany zmianami w jego katalogu; `security.yml`
  (semgrep z regułami przeglądu bezpieczeństwa, gitleaks) dla całego repozytorium — CodeQL wymaga licencji GitHub Code Security dla
  repozytoriów prywatnych; `release-linux.yml` uruchamiany ręcznie. Obrazy usług skanowane Trivy przed publikacją
  w `ghcr.io/danacogroup`.
- Skrypt wydań serwera Sync (`nexus-infra/sync/wydanie.sh`) klonuje całe repozytorium.
- Poza gitem zostają: drzewo Chromium, `depot_tools`, `logs/`.

## Konsekwencje

- Jeden commit może obejmować zmiany wielu komponentów (na przykład przeglądarka i serwer Sync).
- Zależność portalu konta od design systemu (`link:`) jest w obrębie repozytorium, bez drugiego pobierania w CI.
- Pierwotne repozytoria nie są przechowywane osobno: ich pełna historia jest w tym repozytorium (kopie zapasowe
  sprzed połączenia usunięte 01.10.2026 decyzją właściciela).

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
