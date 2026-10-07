# platforma/apps/services/templates/configs

## Cel
Szablony plików usług wspólnych serwera ns341156: `postgres/pg_hba.conf`, `postgres/pg_ident.conf`, `valkey/valkey.conf`, `qdrant/config.yaml`. Symbole `{{NAZWA}}` wypełnia `python -m services.render konfiguracja` wartościami z `apps/server/values-ns341156.env`; wynik trafia do konfiguracji serwera, nie do repozytorium.

## Kto korzysta
`apps/services/render.py`, instalator serwera, testy w `tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E10` | tak |
| `postgres/` | `pg_hba.conf.template`, `pg_ident.conf.template` | krok `platforma.E10` (przeniesione z nexus-ai) | tak |
| `valkey/` | `valkey.conf.template` | krok `platforma.E10` | tak |
| `qdrant/` | `config.yaml.template` | krok `platforma.E10` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
