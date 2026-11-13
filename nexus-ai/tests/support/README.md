# nexus-ai/tests/support

## Cel
Pomocnicze moduły testów integracyjnych: tymczasowy klaster PostgreSQL, serwer Valkey, serwer JWKS i wolne porty.

## Kto korzysta
Testy w `tests/integration/builder` (w tym `builder_schema`), `tests/workspace/db`, agenci budowy Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `builder_services.py` | uruchamianie zależności modułu builder na czas testów | danaco-official | tak |
| `builder_schema.py` | role i baza z prawami migratora w testach schematu builder | danaco-official | tak |
| `workspace_schema.py` | role platformy, baza z prawami migratora i praca w imieniu roli w testach schematu workspace | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
