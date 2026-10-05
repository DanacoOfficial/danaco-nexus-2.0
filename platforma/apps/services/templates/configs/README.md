# nexus-platform/apps/services/templates/configs

## Cel
Szablony plików usług serwera ns341156: `postgres/pg_hba.conf`, `postgres/pg_ident.conf`, `valkey/valkey.conf`, `qdrant/config.yaml`, `cloud/Caddyfile`, `cloud/php/nextcloud.ini`. Symbole `{{NAZWA}}` wypełnia `apps/services/render.py konfiguracja`; wynik trafia do `konfiguracja/` produkcji, nie do repozytorium.

## Kto korzysta
`apps/services/render.py`, instalator serwera, testy w `tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E10` | tak |
| `postgres/` | `pg_hba.conf.template`, `pg_ident.conf.template` | krok `platforma.E10` (przeniesione z nexus-ai) | tak |
| `valkey/` | `valkey.conf.template` | krok `platforma.E10` | tak |
| `qdrant/` | `config.yaml.template` | krok `platforma.E10` | tak |
| `cloud/` | `Caddyfile.template` i `php/nextcloud.ini.template` (PHP czyta każdy `*.ini` z katalogu) | krok `platforma.E10` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
