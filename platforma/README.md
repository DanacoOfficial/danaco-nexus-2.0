# platforma

## Cel
Platforma Nexus 2.0 (dawny składnik `nexus-platform`, rozstrzygnięcie „Układ projektu i repozytoriów Nexus 2.0”): instalator serwera, rejestr składników i renderery jednostek systemd, plików usług i Caddy, sekrety, klastry baz, szyna zdarzeń, konta potoku i rejestr wydań. Platforma nie jest aplikacją: instaluje się ją z `main` repozytorium `danaco-nexus-2.0`, a jej dane środowisk leżą w `nexus-home/<przedsionek|produkcja>/dane` (rozstrzygnięcie „Wydanie całej aplikacji”, punkt o platformie jako elemencie niebędącym aplikacją). Potok wydań i kontrola jakości leżą w `../wydania/`.

Architektura: `../dokumentacja/architektura-platforma.md` (część „Potok repozytoriów i wydań, budowa główna” czyta się według rozstrzygnięcia „Wydanie całej aplikacji”), kroki: `../dokumentacja/plan-wykonawczy-platforma.md`, nazwy w kodzie: `../dokumentacja/glossary-names.md`.

## Kto korzysta
Właściciel serwera (instalacja jako root), agenci budowy Nexus 2.0, potok wydań (`services switch`, `services migrate`), testy.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `pyproject.toml` | projekt Pythona 3.12: zależności, konfiguracja pytest (także testy `../wydania/pipeline/tests` i `../umowy`), ruff i pokrycia | krok „Szkielet nexus-platform” | tak |
| `uv.lock` | blokada zależności | `uv lock` | tak |
| `.python-version` | wersja interpretera dla `uv` | szablon repozytorium | tak |
| `.quality-check.toml` | ustawienia szybkiej kontroli jakości (`danaco-quality-check`) dla platformy | szablon repozytorium | tak |
| `apps/` | programy: instalator serwera (`server/`), rejestr składników i renderery (`services/`) | kroki części „Usługi serwera, środowiska, izolacja, panel operatora” planu platformy | tak |
| `deploy/` | szablony wdrożeniowe (fragmenty Caddy) | krok „nexus-platform (pakiety kontraktowe, conformance/service, szablon Caddy, schematy)” | tak |
| `docs/` | opisy rejestru wydań i specyfikacje | kroki „Kontrola cykliczna integralności rejestru” oraz „Specyfikacja zachowania slotu i testy kontraktowe slotu” | tak |
| `tests/` | testy platformy | kroki planu | tak |
| `tools/` | narzędzia kontroli repozytorium | krok „Kontrola zgodności dokumentacji i rejestru przed budową (bez zmian na serwerze)” | tak |

## Uruchamianie
- Testy (platforma, potok wydań i umowy): `UV_PROJECT_ENVIRONMENT=$TMPDIR/venv-platforma uv run pytest -q` w tym katalogu.
- Lint: `uvx ruff check . && uvx ruff format --check .`.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
