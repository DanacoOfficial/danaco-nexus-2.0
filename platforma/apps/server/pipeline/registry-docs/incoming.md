# nexus-home/releases/incoming

## Cel
Skrzynka przyjęć artefaktów z potoku wydań. Runner składa przesyłkę w `work/<repozytorium>--<run_id>/`, a po zapisaniu wszystkich plików przenosi katalog `rename(2)` do `ready/`. Niepusty `ready/` uruchamia `danaco-nexus-releases-intake.path`, a ta jednostka usługę przyjęcia, która widzi wyłącznie kompletne przesyłki.

## Kto korzysta
`nexus-releases` i `nexus-build` (zapis do `work/` i przeniesienie do `ready/`), `nexus-pipeline` (przyjęcie: `nexus-releases accept --all`), właściciel serwera.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E30` | tak |
| `work/` | przesyłki w trakcie zapisu, `nexus-pipeline:nexus-intake` 2770; wpisy starsze niż 6 h usuwa `danaco-nexus-releases-intake-cleanup.timer` | krok `platforma.E30` | tak |
| `ready/` | kompletne przesyłki po `rename(2)`, `nexus-pipeline:nexus-intake` 2770 | krok `platforma.E30` | tak |

## Sprzątanie
`work/` czyści timer po 6 h (przez kosz serwera). `ready/` opróżnia przyjęcie po zapisaniu wersji w `releases/apps/`.
