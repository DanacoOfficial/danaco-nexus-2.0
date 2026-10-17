# wydania

## Cel
Potok wydań Nexus 2.0 (dawny `nexus-releases`, rozstrzygnięcie 28): kontrola jakości `nexus-releases gate`, artefakt i przyjęcie wersji aplikacji do rejestru, szablon repozytoriów wewnętrznych `kod/` oraz skrypty budowy kroków. Jednostką wydania jest aplikacja (rozstrzygnięcie 29).

## Kto korzysta
Agenci budowy Nexus 2.0 (kontrola jakości i scalanie kroków), konta potoku na serwerze (`nexus-releases accept`), instalator platformy (`python -m server.install tool`), właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `pyproject.toml` | pakiet `nexus-releases` bez zależności zewnętrznych (koło z `pipeline/nexus_releases`, dane z `config/` i `repository-template/files`), ustawienia ruff | układ repozytorium (rozstrzygnięcie 28) | tak |
| `.python-version` | wersja interpretera dla `uv` | układ repozytorium (rozstrzygnięcie 28) | tak |
| `config/` | rejestr repozytoriów kontroli jakości i wersje narzędzi | kroki `platforma.W04`, `W06` | tak |
| `pipeline/` | pakiet `nexus_releases` i jego testy | kroki `platforma.W03`–`W21` | tak |
| `repository-template/` | szkielet repozytorium wewnętrznego `kod/` | krok `platforma.W06` | tak |
| `budowa/` | skrypty budowy kroków: kontrola jakości, scalanie, przeniesienie do `repozytorium/`, zabezpieczenie pracy, stan budowy | budowa Nexus 2.0 | tak |

## Uruchamianie
Testy pakietu uruchamia `pytest` w `../platforma` (ścieżka `../wydania/pipeline/tests` w jego konfiguracji). Lint: `uvx ruff check . && uvx ruff format --check .` w tym katalogu.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu. Raport `pipeline/gate-report.json` z uruchomień lokalnych jest ignorowany przez git.
