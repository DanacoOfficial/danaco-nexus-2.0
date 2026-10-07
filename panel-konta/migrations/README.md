# nexus-home/panel-konta/migrations

## Cel
Migracje bazy Nexus Home z fazą `expand` / `contract` / `data`.

## Kto korzysta
Agenci budowy Nexus 2.0 i potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `env.py` | środowisko Alembic (połączenie asynchroniczne, rola migratora, schematy `public` i `notifications`) | krok `home.01` | tak |
| `script.py.mako` | szablon migracji z nagłówkiem fazy | krok `home.01` | tak |
| `versions/` | wersje migracji (`0001` — model danych z rozdz. 2.5; `0002` — schemat `notifications`) | kroki `home.02`, `r07.01` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
