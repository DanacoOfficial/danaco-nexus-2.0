# nexus-ai/tests

## Cel
Testy przekrojowe: contract, e2e, integration, vectors, visual.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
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
| `integration/agent/` | testy modułu agent: przebieg przez atrapę CLI, piaskownica, narzędzia, programy serwera, API rozmów | krok `agent-nexus.01` | tak |
| `e2e/agent/` | próba izolacji piaskownicy dla bramki przedsionka (`sandbox_isolation.py`) | krok `agent-nexus.01` | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
