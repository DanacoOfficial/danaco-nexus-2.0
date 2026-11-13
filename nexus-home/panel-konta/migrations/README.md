# nexus-home/panel-konta/migrations

## Cel
Migracje bazy Nexus Home z fazą `expand` / `contract` / `data`.

## Kto korzysta
Agenci budowy Nexus 2.0 i potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `env.py` | środowisko Alembic (połączenie asynchroniczne, rola migratora, schematy `public` i `notifications`) | krok „Szkielet repozytorium nexus-home” | tak |
| `script.py.mako` | szablon migracji z nagłówkiem fazy | krok „Szkielet repozytorium nexus-home” | tak |
| `versions/` | wersje migracji (`0001` — model danych z rozdziału „Model danych” architektury panelu konta; `0002` — schemat `notifications`) | kroki „Model danych i migracje panelu konta” i „Schemat powiadomień” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
