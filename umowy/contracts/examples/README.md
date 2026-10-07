# umowy/contracts/examples

## Cel
Pliki przykładowe kontraktów: rejestr aplikacji, manifest repozytorium, deklaracje rozszerzeń Premium aplikacji, lista celów Premium i adresy etapów. Testy w `umowy/tests/` sprawdzają je schematami.

## Kto korzysta
Testy umów, testy pakietów kontraktowych, budowa rejestru aplikacji, autorzy deklaracji aplikacji.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `apps.json` | przykład rejestru aplikacji | krok `platforma.K02` | tak |
| `app.manifest.json` | szablon manifestu repozytorium z interfejsem | krok `platforma.K02` | tak |
| `premium-extensions.<aplikacja>.json` | deklaracje punktów rozszerzeń Premium aplikacji Free i Nexus Home | krok `platforma.K02` | tak |
| `extensions.agent.json` | rejestracja działań usługi Premium Agent | krok `platforma.K02` | tak |
| `premium-targets.json` | lista celów Premium generowana `nexus-contract premium-targets`, porównywana w testach | krok `r04.K05` | tak |
| `urls-subdomains/` | adresy etapów w wariancie poddomen (obowiązujący) | krok `platforma.K02` | tak |
| `urls-paths/` | adresy etapów w wariancie ścieżek (wariant rozważany w planie migracji) | krok `platforma.K02` | tak |

## Sprzątanie
Zawartość zarządzana przez git. `premium-targets.json` odtwarza się poleceniem `nexus-contract premium-targets`.
