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
- Zdalne repozytorium: prywatne repozytorium organizacji `DanacoGroup` na GitHubie, gałąź `main`.
- CI w `.github/workflows/`: potok na komponent, uruchamiany zmianami w jego katalogu; `security.yml`
  (CodeQL, gitleaks) dla całego repozytorium; `release-linux.yml` uruchamiany ręcznie.
- Skrypt wydań serwera Sync (`nexus-infra/sync/wydanie.sh`) klonuje całe repozytorium.
- Poza gitem zostają: drzewo Chromium, `depot_tools`, `logs/`.

## Konsekwencje

- Jeden commit może obejmować zmiany wielu komponentów (np. przeglądarka i serwer Sync).
- Zależność portalu konta od design systemu (`link:`) jest w obrębie repozytorium, bez drugiego pobierania w CI.
- Kopie pierwotnych repozytoriów: `/danaco/cache/konta/admin/kopia-repozytoriow-nexus-one-20261001/`.
