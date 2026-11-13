# nexus-chat/apps/api

## Cel
Usługa API Nexus Chat (FastAPI): port 9350 (trasy `/health/*` i `/api/chat/v1/*`) i port wewnętrzny 9351 (`/metrics`, `/api/chat/v1/internal/*`); kod pakietu `nexus_chat` w warstwach `routes`, `service`, `repository`.

## Kto korzysta
Autorzy składnika, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet `nexus-chat-api` i jego zależności | krok „szkielet repozytorium `nexus-chat` z szablonu” | tak |
| `src/nexus_chat/` | kod usługi: konfiguracja, baza, aplikacja, trasy, usługi, repozytoria | krok „szkielet repozytorium `nexus-chat` z szablonu” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
