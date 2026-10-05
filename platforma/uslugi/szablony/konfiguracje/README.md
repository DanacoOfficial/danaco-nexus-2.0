# nexus-platform/uslugi/szablony/konfiguracje

## Cel
Szablony plików usług serwera ns341156: `postgres/pg_hba.conf`, `postgres/pg_ident.conf`, `valkey/valkey.conf`, `qdrant/config.yaml`, `chmura/Caddyfile`, `chmura/php/nextcloud.ini`. Symbole `{{NAZWA}}` wypełnia `uslugi/renderuj.py konfiguracja`; wynik trafia do `konfiguracja/` produkcji, nie do repozytorium.

## Kto korzysta
`uslugi/renderuj.py`, instalator serwera, testy w `testy/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E10` | tak |
| `postgres/` | `pg_hba.conf.szablon`, `pg_ident.conf.szablon` | krok `platforma.E10` (przeniesione z nexus-ai) | tak |
| `valkey/` | `valkey.conf.szablon` | krok `platforma.E10` | tak |
| `qdrant/` | `config.yaml.szablon` | krok `platforma.E10` | tak |
| `chmura/` | `Caddyfile.szablon` i `php/nextcloud.ini.szablon` (PHP czyta każdy `*.ini` z katalogu) | krok `platforma.E10` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
