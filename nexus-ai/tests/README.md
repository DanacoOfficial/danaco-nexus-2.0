# nexus-ai/tests

## Cel
Testy przekrojowe aplikacji: integracyjne, E2E, baz modułów i jednostek wdrożenia.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `integration/workspace/` | testy punktów zdrowia modułu workspace na tymczasowym klastrze PostgreSQL | danaco-official | tak |
| `deploy/` | testy jednostek systemd | danaco-official | tak |
| `e2e/video/` | testy E2E modułu video | danaco-official | tak |
| `e2e/audio/` | testy E2E modułu audio | danaco-official | tak |
| `e2e/studio/` | testy E2E modułu studio | danaco-official | tak |
| `studio/` | testy modułu studio (baza) | danaco-official | tak |
| `video/` | testy modułu video (baza) | danaco-official | tak |
| `integration/builder/` | testy integracyjne modułu builder (PostgreSQL, Valkey, JWKS, procesy) | danaco-official | tak |
| `workspace/` | testy modułu workspace (baza: migracje, ograniczenia, RLS, uprawnienia ról) | danaco-official | tak |
| `support/` | wspólne pomocnicze moduły testów integracyjnych | danaco-official | tak |


## Sprzątanie
Zawartość zarządzana przez git.
