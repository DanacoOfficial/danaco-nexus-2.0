# Rejestr wydań

## Cel
Opis układu katalogu wydań (`/danaco-projects/danaco-nexus-2.0/materialy/potok/wydania`, poza git), zasad niezmienności, kontroli integralności i sprzątania. Kod: pakiet `nexus_releases` w `apps/pipeline/`.

## Kto korzysta
Potok `nexus-platform` (przedsionek, promocja, cofnięcie), kontrola cykliczna, operator.

## Układ
| Ścieżka | Zawartość |
|---|---|
| `apps/<id>/versions/<wersja>/files/` | pliki wersji składnika; wersja ma nazwę `RRRRMMDD-GGMMSS-<skrót commita>` |
| `apps/<id>/versions/<wersja>/MANIFEST.sha256` | suma SHA-256 każdego pliku z `files/` w formacie `sha256sum` |
| `apps/<id>/versions/<wersja>/manifest.json` | dane wydania; pole `files_manifest_sha256` to suma `MANIFEST.sha256` |
| `apps/<id>/channels/{staging,internal}` | dowiązania kanałów na `versions/<wersja>` |
| `apps/<id>/channels/<kanał>-previous/1..5` | pięć poprzednich wersji kanału, od najnowszej |
| `ecosystem/<wersja ekosystemu>/components.lock.json` | zamek: wersje składników tworzących ekosystem |
| `channels/{test,production}` i `channels/<kanał>-previous/1..5` | kanały ekosystemu |

Wersja jest niezmienna: po przyjęciu nie ma prawa zapisu, a zmiana kanału przestawia dowiązanie jednym `rename(2)`.

## Przyjęcie
Wersje powstają wyłącznie przez `nexus-releases accept` (opis w `apps/pipeline/README.md`). Przyjęta wersja ma `files/`, `manifest.json` z podpisem `manifest.json.bundle`, `sbom.cdx.json`, `gate-report.json`, `MANIFEST.sha256` i `SHA256SUMS`; `.venv` w korzeniu `files/` nie wchodzi do `MANIFEST.sha256`. Pliki niezmienione względem poprzedniej wersji składnika są dowiązaniami twardymi (`stat -c %h` co najmniej 2).

## Kontrola integralności
`python -m nexus_releases --releases <katalog> --locks <katalog> --all check [--json]` przelicza sumy każdej wersji, na którą wskazuje kanał albo lista poprzednich, każdego składnika (`--component <id>` zawęża kontrolę do jednego, `--ecosystem` do ekosystemu).

| Sprawdzane | Czerwony wynik |
|---|---|
| plik z `files/` względem `MANIFEST.sha256` | zmieniony bajt, brakujący albo nadmiarowy plik |
| `MANIFEST.sha256` względem `files_manifest_sha256` z `manifest.json` | podmieniony manifest |
| wersja wskazana kanałem | brak katalogu wersji, manifestu albo `files/` |
| wersja ekosystemu wskazana kanałem | brak albo niepoprawny `components.lock.json` |

Polecenie niczego nie zapisuje, kończy się kodem 1 przy pierwszej rozbieżności w którejkolwiek wersji i wypisuje wszystkie. Polecenie jest przeznaczone do uruchamiania z timera co godzinę, wtedy zmiana bajtu w wersji dostępnej do cofnięcia jest widoczna najpóźniej po godzinie. Jednostki timera nie ma jeszcze w repozytorium; instaluje się ją razem z rejestrem na serwerze.

## Sprzątanie
`python -m nexus_releases --component <id> prune [--keep-latest N] [--execute]` bez `--execute` tylko pokazuje plan. Zostaje wersja:
- wskazana kanałem składnika albo jego poprzednimi 1-5,
- przypięta w `components.lock.json` dowolnej wersji ekosystemu wskazanej przez kanały `test` i `production` albo ich poprzednie 1-5 (okno cofnięcia),
- jedna z `N` najnowszych (domyślnie 20).

Brak `components.lock.json` w wersji ekosystemu wskazanej kanałem przerywa sprzątanie błędem integralności, bo nie wiadomo wtedy, co chroni okno cofnięcia. Plan i usuwanie biegną pod blokadami kanałów składnika i ekosystemu, więc promocja nie przestawi kanału w trakcie. Usuwanie idzie przez kosz serwera (`NEXUS_TRASH_RM`), utwardzone wersje przez `sudo -n`.

## Sprzątanie katalogu
Wersje usuwa wyłącznie `prune`; blokady kanałów zostają w katalogu blokad.
