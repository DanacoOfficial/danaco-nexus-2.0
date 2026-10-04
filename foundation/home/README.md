# nexus-home/foundation/home

## Cel
Własny kod Nexus Home: panel konta, logowanie, plan, powłoka i rejestr aplikacji (`architektura-home.md`). Układ według zał. A.13: `apps/home-web`, `apps/home-login`, `apps/home-api`, `packages/`, `openapi/`, `contracts/`, `migrations/`, `config/`, `tests/`, `tools/`, `deploy/`, `docs/`.

## Kto korzysta
Agenci budowy Nexus 2.0 (kroki `home.*`), potok `nexus-platform`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `apps/`, `packages/`, `openapi/`, `contracts/`, `migrations/`, `config/`, `tests/`, `tools/`, `deploy/`, `docs/` | części kodu Nexus Home (opis w `README.md` każdego katalogu) | kroki `home.*` | tak |

## Sprzątanie
Zawartość zarządzana przez git.
