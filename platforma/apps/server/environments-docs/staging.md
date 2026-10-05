# nexus-home/environments/staging

## Cel
Katalogi działających składników Nexusa 2.0 w środowisku: przedsionki aplikacji (<id>.staging.danaco-nexus.pl). Katalog należy do roota; konto potoku `nexus-pipeline` nie ma w nim prawa zapisu.

## Kto korzysta
`nexus-platform services switch` i `services migrate` (root przez `sudo -n`), konta składników (odczyt własnych katalogów), `nexus-doctor`, właściciel serwera.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | `python -m server.install environments --wykonaj` (krok `platforma.E28`) | tak |
| `<składnik>/app` | dowiązanie do `releases/apps/<składnik>/versions/<wersja>/files`; przestawia je wyłącznie `nexus-platform services switch` | `services switch` | tak |
| `<składnik>/previous/1…5` | pięć poprzednich wersji składnika (najnowsza pod numerem 1), do cofnięcia tym samym poleceniem | `services switch` | tak |
| `<składnik>/config/` | konfiguracja składnika bez sekretów | krok instalacji składnika | tak |
| `<składnik>/secrets/` | sekrety składnika (root 0700, pliki 0600, `LoadCredential`) | krok `platforma.E16` | tak |
| `<składnik>/data/` | stan i dane składnika | krok instalacji składnika | tak |
| `nexus-platform/` | dane klastra PostgreSQL przedsionków | krok `platforma.E12` | tak |
| `shared/` | usługi wspólne przedsionków: Valkey, Qdrant i ich konfiguracja | kroki `platforma.E13`, `platforma.E14` | tak |

## Sprzątanie
Listę `previous/` utrzymuje `services switch`. Katalogów składników nie czyści żaden proces.
