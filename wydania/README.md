# wydania

## Cel
Potok wydań Nexus 2.0 (dawny `nexus-releases`, rozstrzygnięcie „Układ projektu i repozytoriów Nexus 2.0”): kontrola jakości `nexus-releases gate`, artefakt i przyjęcie wersji aplikacji do rejestru, szablon repozytoriów wewnętrznych `kod/` oraz skrypty budowy kroków. Jednostką wydania jest aplikacja (rozstrzygnięcie „Wydanie całej aplikacji”).

## Kto korzysta
Agenci budowy Nexus 2.0 (kontrola jakości i scalanie kroków), konta potoku na serwerze (`nexus-releases accept`), instalator platformy (`python -m server.install tool`), właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `pyproject.toml` | pakiet `nexus-releases` bez zależności zewnętrznych (koło z `pipeline/nexus_releases`, dane z `config/` i `repository-template/files`), ustawienia ruff | układ repozytorium (rozstrzygnięcie „Układ projektu i repozytoriów Nexus 2.0”) | tak |
| `.python-version` | wersja interpretera dla `uv` | układ repozytorium (rozstrzygnięcie „Układ projektu i repozytoriów Nexus 2.0”) | tak |
| `config/` | rejestr repozytoriów kontroli jakości i wersje narzędzi | kroki „Wspólna kontrola jakości” oraz „Szkielet repozytorium” | tak |
| `pipeline/` | pakiet `nexus_releases` i jego testy | kroki od „Repozytorium nexus-platform, pakiet nexus_wydania” do „Szybka pętla i standard kodu w szkielecie” | tak |
| `repository-template/` | szkielet repozytorium wewnętrznego `kod/` | krok „Szkielet repozytorium” | tak |
| `budowa/` | skrypty budowy kroków: kontrola jakości, scalanie, przeniesienie do `repozytorium/`, zabezpieczenie pracy, stan budowy | budowa Nexus 2.0 | tak |

## Uruchamianie
Testy pakietu uruchamia `pytest` w `../platforma` (ścieżka `../wydania/pipeline/tests` w jego konfiguracji). Lint: `uvx ruff check . && uvx ruff format --check .` w tym katalogu.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu. Raport `pipeline/gate-report.json` z uruchomień lokalnych jest ignorowany przez git.
