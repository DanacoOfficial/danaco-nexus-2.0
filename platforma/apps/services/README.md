# nexus-platform/apps/services

## Cel
Rejestr składników Nexusa i renderery plików serwera: jednostki systemd, konfiguracje PostgreSQL, Valkey, Qdranta i chmury. Rejestr `components.json` jest jedynym źródłem nazw jednostek, kont, portów, baz, ról i limitów; renderery i testy czytają ten sam plik.

## Kto korzysta
Instalator serwera, polecenia potoku (`nexus-platform services …`), `doctor`, panel operatora, agenci budowy Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E10` | tak |
| `components.json` | rejestr 26 składników: identyfikatory, konta i UID na środowisko, bazy i role PostgreSQL, użytkownicy Valkey, porty, jednostki z limitami i `OnFailure`, plik i hosty Caddy, nazwy sekretów, trwałe katalogi danych | krok `platforma.E10` | tak |
| `registry.py` | wczytanie rejestru, nazwy jednostek według konwencji środowisk, przeliczanie limitów pamięci, nazwy zajęte przez dzisiejszy system | krok `platforma.E10` | tak |
| `render.py` | polecenie `python -m services.render` (jednostki i pliki usług) | krok `platforma.E10` | tak |
| `units.py` | renderer jednostek systemd z szablonów `@NAZWA@` | krok `platforma.E10` | tak |
| `configs.py` | renderer plików usług z szablonów `{{NAZWA}}` | krok `platforma.E10` | tak |
| `values.py` | wczytywanie pliku wartości serwera | krok `platforma.E10` | tak |
| `files.py` | zapis atomowy i porównanie plików wynikowych | krok `platforma.E10` | tak |
| `errors.py` | wyjątek `BladSzablonu` | krok `platforma.E10` | tak |
| `environments.py` | środowiska `production`, `test`, `staging` (klucze rejestru, przyrostki jednostek), ścieżki środowisk, rejestru wydań i blokad (`NEXUS_ENVIRONMENTS_DIR`, `NEXUS_RELEASES_DIR`, `NEXUS_LOCKS_DIR`), nazwy celu i jednostki migracji | krok `platforma.E28` | tak |
| `release_check.py` | kontrola wydania przed przestawieniem: właściciel i brak zapisu, `cosign verify-blob` manifestu, sumy `MANIFEST.sha256` | krok `platforma.E28` | tak |
| `source_check.py` | źródło wersji: wpis w podpisanym zamku ekosystemu (test, production) albo kanał `staging` i zdarzenie `platform.release.accepted` | krok `platforma.E28` | tak |
| `environment_link.py` | dowiązanie `environments/<środowisko>/<id>/app` jednym `rename(2)` i lista `previous/1…5` | krok `platforma.E28` | tak |
| `component_units.py` | render i instalacja jednostek składnika (cel, migracje) z `templates/components/`, `systemctl`, ustawienia tymczasowe jednostki | krok `platforma.E28` | tak |
| `install.py` | `services switch`: kontrole, render, dowiązanie, instalacja jednostek, `daemon-reload`, restart celu, `nexus-doctor`; tryb `--ecosystem` i `--caddy` | krok `platforma.E28` | tak |
| `migrate.py` | `services migrate`: start jednostki migracji z wersją i fazą (`expand`, `data`, `contract`) | krok `platforma.E28` | tak |
| `migration_runner.py` | `services run-migration`: polecenie `[migrations] command` z `nexus-release.toml` wydania | krok `platforma.E28` | tak |
| `cli.py` | `python -m services.cli switch\|migrate\|run-migration` (kody wyjścia 0, 1, 2) | krok `platforma.E28` | tak |
| `__init__.py` | oznaczenie pakietu | krok `platforma.E10` | tak |
| `event_bus_acl.py` | `users.acl` szyny zdarzeń z `contracts/events/registry.json`: selektory ACL na publikację, odczyt, martwe wpisy i deduplikację | krok `r04.R03` | tak |
| `templates/` | szablony jednostek systemd (`*.template`) i katalog `configs/` z szablonami plików usług | krok `platforma.E10` | tak |

## Przestawienie środowiska
`nexus-platform services switch ID --environment production|test|staging --version WERSJA [--lock PLIK] [--caddy]` jest jedynym poleceniem przestawiającym `environments/<środowisko>/<id>/app`. Konto `nexus-pipeline` wywołuje je przez `sudo -n` (reguła w `danaco-nexus-pipeline`); `sudo -n ln` i zapis w `environments/` są dla niego zamknięte.

Kontrole przed zmianą (każda odmowa to kod 1, dowiązanie zostaje): wydanie `releases/apps/<id>/versions/<wersja>/files` należy do roota i nie ma prawa zapisu, podpis `manifest.json` zgodny z `releases/keys/release-signing.pub`, sumy plików zgodne z `MANIFEST.sha256`, a dla `test` i `production` wpis `<id>` w podpisanym zamku `releases/ecosystem/<wersja>/components.lock.json` równy wersji (`--lock` wymagany). Dla `staging` kanał `staging` składnika wskazuje wersję i dziennik `releases/log/events.jsonl` ma dla niej zdarzenie `platform.release.accepted`. Środowisko spoza trzech identyfikatorów to kod 2.

Potem: render jednostek, przestawienie dowiązania (lista `previous/1…5` zapisywana przed dowiązaniem, więc przerwanie zostawia starą wersję), zapis zmienionych jednostek 0644, `daemon-reload`, restart `danaco-nexus-<id>[-test|-staging].target` i `nexus-doctor --environment ... --component <id>` (polecenie z `NEXUS_DOCTOR_COMMAND`). Czerwony `nexus-doctor` daje kod 1 po przestawieniu; cofnięcie zleca potok tym samym poleceniem z wersją poprzednią. `--ecosystem --lock PLIK` przestawia wszystkie składniki zamka w kolejności `start_order`; `--caddy` kończy wywołaniem `nexus-platform caddy deploy --environment ...` (krok `platforma.E15`).

`nexus-platform services migrate ID --environment ... --version WERSJA --phase expand|data|contract [--lock PLIK]` robi te same kontrole, instaluje jednostkę `danaco-nexus-<id>-migrations[-test|-staging].service` i uruchamia ją z `--wait`; wersja, faza i katalog wydania trafiają do tymczasowego pliku w `/run/systemd/system/<jednostka>.d/`. Jednostka łączy się rolą `_migrator` i wykonuje `[migrations] command` z `nexus-release.toml`.

Polecenie `nexus-platform` w `/usr/local/bin` (cel reguł sudo) wywołuje `python -m services.cli` z wydania platformy; instaluje je pierwsze wydanie `platform` (część W), bo wykonuje się jako root i nie może wskazywać drzewa zapisywalnego dla agentów.

## Schemat rejestru
Plik `components.json` jest listą składników w kolejności pozycji `n`. Pola wpisu: `id`, `id_kodu`, `n`, `repozytorium`, `warstwa`, `blok_portow`, `srodowiska` (konto, UID, baza, role, użytkownik Valkey na `produkcja`, `test`, `przedsionek`), `porty` (`produkcja` z nazwami portów, stałe `przedsionek` i `test`, `pula_przedsionkow` — nazwy portów procesów dodatkowych do przydziału z puli 9460–9499), `jednostki`, `qdrant`, `caddy`, `sekrety`, `katalogi_trwale`.

Jednostka ma `nazwa` (produkcja; przyrostek środowiska dodaje `rejestr.nazwa_jednostki`), `rola`, `rodzaj` (`usluga` albo `jednorazowa`), `porty` (nazwy z `porty.produkcja`), `zegar` (jednostka ma parę `.timer`), `srodowiska`, `limity` produkcji i `on_failure`. Limity przedsionków to połowa wartości produkcji (`rejestr.limity_przedsionkow`). Jednostki z `nazwa_niestandardowa` mają nazwę bez przyrostka środowiska (instancje `@<srod>`, jednostki tylko produkcji). Jednostki szyny zdarzeń (`danaco-nexus-valkey-events`, `danaco-nexus-valkey-events-staging`) są jednostkami `platform` z własnymi limitami; instancja `staging` obsługuje dwa środowiska, co opisuje pole `obsluguje_srodowiska`, a `srodowiska` zawiera tylko `przedsionek`, żeby nazwa jednostki nie powtarzała się w wykazie.

Wartości limitów jednostek bez wartości podanej przez właściciela składnika (`architektura-platforma.md` 5.4) są początkowe i podlegają korekcie po pomiarze `MemoryPeak` w przedsionku.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
