# nexus-platform

Platforma: potok wydań, bramka, rejestr artefaktów, środowiska, kontrakty wspólne, panel operatora. Składnik ekosystemu Nexus 2.0, podmoduł repozytorium głównego `nexus-home` w `platform/nexus-platform/`.

## Cel
Kod składnika według architektury `/danaco-projects/danaco-nexus-2.0/repozytorium/dokumentacja/architektura-platforma.md` i kroków planu `/danaco-projects/danaco-nexus-2.0/repozytorium/dokumentacja/plan-wykonawczy-platforma.md`; nazwy w kodzie według `glossary-names.md` (rozstrzygnięcie 26).

## Układ
Model Vercel/Turborepo (`architektura-nexus.md` zał. A.13): `apps/` (programy), `packages/` (biblioteki), `openapi/`, `contracts/`, `migrations/`, `config/`, `tests/`, `tools/`, `deploy/`, `docs/`; potok wydań (pakiet `nexus_releases`) leży w `apps/pipeline/`, instalator serwera w `apps/server/`, rejestr składników i renderery w `apps/services/`. Katalogi powstają w krokach planu; szkielet narzędzi zakłada `nexus-platform` (szablon repozytorium).

Plik `config/tool-versions.toml` to jedyne źródło wersji interpretera i narzędzi dla kontroli 1 bramki i szablonu repozytoriów.

## Potok wydań
Pakiet `nexus_releases` (`apps/pipeline/`): wersje niezmienne z manifestem SHA-256, kanały z blokadą i cofnięciem do pięciu poprzednich wersji, kontrola integralności wszystkich wersji wskazanych kanałami (`check`) oraz sprzątanie z ochroną okna cofnięcia (`prune`). Układ rejestru, kontrola i retencja: `docs/releases-registry.md`; polecenia i testy: `apps/pipeline/README.md`.

## Zasady
Zmiany wyłącznie przez PR do `main` z zieloną bramką; pliki ≤ 400 linii; ekrany z kontrolą 33 „działa i wygląda”.

## Konfiguracja GitHuba (krok `platforma.W02`)
Decyzja DW-02 (04.10.2026): konto `DanacoGroup` jako użytkownik, na obecnym planie, bez organizacji. Stan sprawdzony 04.10.2026 przez `gh api`:

| Repozytorium | Ochrona `main` na GitHubie | Skutek |
|---|---|---|
| `danaco-nexus` | niedostępna (HTTP 403, wymagany GitHub Pro lub repozytorium publiczne) | egzekucja tylko po stronie serwera |
| `danaco-nexus-witryna` | niedostępna (HTTP 403) | egzekucja tylko po stronie serwera |
| `nexus-one` | niedostępna (HTTP 403) | egzekucja tylko po stronie serwera |

Decyzja: egzekucja tylko po stronie serwera. Przyjęcie artefaktu do rejestru (`architektura-platforma.md` rozdz. 2.6.3) odmawia commitu bez scalonego PR do `main` i bez zaliczonych kontroli. Ochrona gałęzi na GitHubie wróci jako druga warstwa po zmianie planu konta. Ustawień istniejących repozytoriów nie zmieniano (rozstrzygnięcie 21).

GitHub Actions są wyłączone (decyzja właściciela 06.10.2026): GitHub służy wyłącznie jako zdalne repozytorium, a bramka `nexus-releases gate` działa na serwerze. Repozytorium i szkielet nie zawierają przepływów `.github/workflows/`.
