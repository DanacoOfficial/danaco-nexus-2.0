# nexus-platform/.github

## Cel
Przepływy GitHub Actions repozytorium.

## Kto korzysta
Repozytoria Nexusa wywołujące wspólną bramkę (`workflow_call`), runnery `nexus-ci`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `workflows/gate.yml` | wspólny przepływ bramki: pobranie z pełną historią, `nexus-releases gate`, raport jako artefakt, sprzątanie `$RUNNER_TEMP` | krok `platforma.W04` | tak |
| `actionlint.yaml` | etykieta runnera `nexus-ci` dla `actionlint` (kontrola 15) | krok `platforma.W04` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
