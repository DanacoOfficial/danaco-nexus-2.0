# nexus-home-app

## Cel
Nexus Home: panel konta, logowanie, plan i przełącznik aplikacji (`architektura-home.md`). Układ według zał. A.13.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `apps/` | programy wdrażane: web (interfejs), api (serwer), worker (prace w tle) | kroki `home.*` | tak |
| `packages/` | biblioteki repozytorium | kroki `home.*` | tak |
| `openapi/` | opis API generowany z kodu | kroki `home.*` | tak |
| `contracts/` | zdarzenia i oczekiwania wobec innych aplikacji | kroki `home.*` | tak |
| `migrations/` | migracje bazy | kroki `home.*` | tak |
| `config/` | dane deklaratywne bez kodu | kroki `home.*` | tak |
| `tests/` | testy przekrojowe: contract, e2e, integration, vectors, visual | kroki `home.*` | tak |
| `tools/` | skrypty budowy i pakowania | kroki `home.*` | tak |
| `deploy/` | szablony jednostek i wpis rejestru składników | kroki `home.*` | tak |
| `docs/` | decyzje, pomoc, runbooki | kroki `home.*` | tak |

## Sprzątanie
Zawartość zarządzana przez git.
