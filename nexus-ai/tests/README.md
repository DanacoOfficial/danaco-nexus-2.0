# nexus-ai/tests

## Cel
Testy przekrojowe aplikacji: integracyjne, E2E, baz modułów i jednostek wdrożenia.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `integration/workspace/` | testy punktów zdrowia modułu workspace na tymczasowym klastrze PostgreSQL | krok „Repozytorium nexus-ai/kod (moduł packages/workspace)” planu workspace | tak |
| `deploy/` | testy jednostek systemd | krok „Repozytorium nexus-builder” planu builder | tak |
| `e2e/video/` | testy E2E modułu video | krok „Repozytorium nexus-video z szablonem potoku” planu video | tak |
| `e2e/audio/` | testy E2E modułu audio | krok „Repozytorium nexus-audio z szablonem potoku” planu audio | tak |
| `e2e/studio/` | testy E2E modułu studio | krok „Repozytorium nexus-ai/kod (moduł packages/studio)” planu studio | tak |
| `studio/` | testy modułu studio (baza) | krok „Schemat studio” planu studio | tak |
| `video/` | testy modułu video (baza) | krok „Schemat media” planu video | tak |
| `integration/builder/` | testy integracyjne modułu builder (PostgreSQL, Valkey, JWKS, procesy) | krok „Repozytorium nexus-builder” planu builder | tak |
| `workspace/` | testy modułu workspace (baza: migracje, ograniczenia, RLS, uprawnienia ról) | krok „Baza nexus_workspace” planu workspace | tak |
| `support/` | wspólne pomocnicze moduły testów integracyjnych | krok „Repozytorium nexus-builder” planu builder | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
