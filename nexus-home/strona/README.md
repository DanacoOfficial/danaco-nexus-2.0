# nexus-home/strona

Witryna produktu (Astro): strony, cennik, pomoc. Składnik ekosystemu Nexus 2.0, repozytorium wewnętrzne `kod/` elementu `nexus-home` (kopia w `repozytorium/nexus-home`).

## Cel
Kod składnika według architektury `/danaco-nexus/danaco-projects/danaco-nexus-2.0/repositories/danaco-nexus-2.0/dokumentacja/architektura-witryna.md` i kroków planu `/danaco-nexus/danaco-projects/danaco-nexus-2.0/repositories/danaco-nexus-2.0/dokumentacja/plan-wykonawczy-witryna.md`.

## Układ
Model Vercel/Turborepo (`architektura-nexus.md`, załącznik „Układ repozytorium i struktura kodu”): `apps/` (programy), `contracts/` (kontrakty), `tests/` (testy), `tools/` (narzędzia), `deploy/` (wdrożenie). Katalogi powstają w krokach planu; szkielet zakłada `nexus-releases repository create` (`repozytorium/wydania`).

## Zasady
Zmiany scala się do `main` repozytorium wewnętrznego `kod/` po zielonej kontroli jakości (rozstrzygnięcie „Wydanie całej aplikacji”); pliki ≤ 400 linii; ekrany z kontrolą jakości „Działa i wygląda” (rozstrzygnięcie „Działa i wygląda”).

## Kto korzysta
Zespół budowy Nexus 2.0 (kroki `witryna.*`), potok wydań `nexus-releases`, Nexus Home (wejście ze strony).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `.quality-check.toml` | konfiguracja lokalnej kontroli jakości | szkielet repozytorium i kroki planu | tak |
| `.gitignore` | pliki pomijane przez git | szkielet repozytorium i kroki planu | tak |
| `.npmrc` | rejestr pakietów `@nexus` | szkielet repozytorium i kroki planu | tak |
| `.nvmrc` | wersja Node | szkielet repozytorium i kroki planu | tak |
| `README.md` | opis katalogu | szkielet repozytorium i kroki planu | tak |
| `apps/` | programy (osobno budowane i wdrażane) | szkielet repozytorium i kroki planu | tak |
| `contracts/` | kontrakty i oczekiwania wobec innych składników | szkielet repozytorium i kroki planu | tak |
| `deploy/` | wdrożenie: szablony jednostek, wartości etapów, wydanie | szkielet repozytorium i kroki planu | tak |
| `eslint.config.mjs` | konfiguracja ESLint | szkielet repozytorium i kroki planu | tak |
| `eslint.rules.mjs` | reguły rozmiaru i granic warstw (architektura-nexus.md, załącznik „Układ repozytorium i struktura kodu”), zarządzane szablonem | szkielet repozytorium i kroki planu | tak |
| `lefthook.yml` | haki git przed zatwierdzeniem | szkielet repozytorium i kroki planu | tak |
| `nexus-release.toml` | deklaracja składnika dla potoku wydań | szkielet repozytorium i kroki planu | tak |
| `package.json` | obszar roboczy pnpm i skrypty | szkielet repozytorium i kroki planu | tak |
| `pnpm-lock.yaml` | zamek zależności pnpm | szkielet repozytorium i kroki planu | tak |
| `pnpm-workspace.yaml` | pakiety obszaru roboczego pnpm | szkielet repozytorium i kroki planu | tak |
| `tests/` | testy przekrojowe | szkielet repozytorium i kroki planu | tak |
| `tools/` | narzędzia budowy, kontroli i pakowania | szkielet repozytorium i kroki planu | tak |
| `turbo.json` | zadania Turborepo | szkielet repozytorium i kroki planu | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog w korzeniu dopisuje się do wykazu.
