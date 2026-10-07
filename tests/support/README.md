# nexus-ai/tests/support

## Cel
Pomocnicze moduły testów integracyjnych: tymczasowy klaster PostgreSQL, serwer Valkey, serwer JWKS i wolne porty.

## Kto korzysta
Testy w `tests/integration/builder` (w tym `builder_schema`), `tests/workspace/db`, agenci budowy Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok builder.01 | tak |
| `builder_services.py` | uruchamianie zależności modułu builder na czas testów | krok builder.01 | tak |
| `builder_schema.py` | role i baza z prawami migratora w testach schematu builder | krok builder.02 | tak |
| `workspace_schema.py` | role platformy, baza z prawami migratora i praca w imieniu roli w testach schematu workspace | krok workspace.02 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
