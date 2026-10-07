# nexus-ai/tests

## Cel
Testy przekrojowe aplikacji: integracyjne, E2E, baz modułów i jednostek wdrożenia.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `integration/workspace/` | testy punktów zdrowia modułu workspace na tymczasowym klastrze PostgreSQL | krok `workspace.01` | tak |
| `deploy/` | testy jednostek systemd | builder.01 | tak |
| `e2e/video/` | testy E2E modułu video | krok video.01 | tak |
| `e2e/audio/` | testy E2E modułu audio | krok audio.01 | tak |
| `e2e/studio/` | testy E2E modułu studio | krok studio.01 | tak |
| `studio/` | testy modułu studio (baza) | krok studio.03 | tak |
| `video/` | testy modułu video (baza) | krok video.03 | tak |
| `integration/builder/` | testy integracyjne modułu builder (PostgreSQL, Valkey, JWKS, procesy) | builder.01 | tak |
| `workspace/` | testy modułu workspace (baza: migracje, ograniczenia, RLS, uprawnienia ról) | krok workspace.02 | tak |
| `support/` | wspólne pomocnicze moduły testów integracyjnych | builder.01 | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
