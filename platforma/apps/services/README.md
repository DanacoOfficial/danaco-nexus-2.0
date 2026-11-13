# platforma/apps/services

## Cel
Rejestr składników Nexusa, renderery plików serwera (jednostki systemd, konfiguracje PostgreSQL, Valkey, Qdranta, fragmenty Caddy) i przestawianie środowisk aplikacji (rozstrzygnięcie „Wydanie całej aplikacji”). Rejestr `components.json` jest jedynym źródłem nazw jednostek, kont, portów, baz, ról i limitów; renderery i testy czytają ten sam plik.

## Kto korzysta
Instalator serwera, potok wydań (polecenie `nexus-platform services …`), `doctor`, agenci budowy Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Szkielet nexus-platform” | tak |
| `porty-zajete.json` | porty Nexusa 1.0 i usług serwera (stan z 2026-10-07), których rejestr nie może użyć; tylko do odczytu | audyt Nexusa 2.0 z 2026-10-07 | tak |
| `components.json` | rejestr 26 składników: identyfikatory, konta i UID na środowisko, bazy i role PostgreSQL, użytkownicy Valkey, porty, jednostki z limitami i `OnFailure`, plik i hosty Caddy, nazwy sekretów, trwałe katalogi danych | krok „Szkielet nexus-platform” | tak |
| `registry.py` | wczytanie rejestru, nazwy jednostek według konwencji środowisk, przeliczanie limitów pamięci, nazwy zajęte przez Nexusa 1.0 (`JEDNOSTKI_ZAJETE`), wykaz portów zajętych | krok „Szkielet nexus-platform” | tak |
| `render.py` | polecenie `python -m services.render` (jednostki i pliki usług) | krok „Szkielet nexus-platform” | tak |
| `units.py` | renderer jednostek systemd z szablonów `@NAZWA@` | krok „Szkielet nexus-platform” | tak |
| `configs.py` | renderer plików usług z szablonów `{{NAZWA}}` | krok „Szkielet nexus-platform” | tak |
| `values.py` | wczytywanie pliku wartości serwera | krok „Szkielet nexus-platform” | tak |
| `files.py` | zapis atomowy i porównanie plików wynikowych | krok „Szkielet nexus-platform” | tak |
| `errors.py` | wyjątek `BladSzablonu` | krok „Szkielet nexus-platform” | tak |
| `environments.py` | środowiska `production`, `test`, `staging` (klucze rejestru, przyrostki jednostek), ścieżki elementów aplikacji, rejestru wydań i blokad (`NEXUS_ENVIRONMENTS_DIR`, `NEXUS_RELEASES_DIR`, `NEXUS_LOCKS_DIR`), nazwy celu i jednostki migracji | krok „Polecenia uslugi przelacz i uslugi migruj, układ aplikacja/srodowiska/<srod>/” | tak |
| `release_check.py` | kontrola wydania przed przestawieniem: właściciel i brak zapisu, `cosign verify-blob` manifestu, sumy `MANIFEST.sha256` | krok „Polecenia uslugi przelacz i uslugi migruj, układ aplikacja/srodowiska/<srod>/” | tak |
| `source_check.py` | źródło wersji: wpis w podpisanym zamku ekosystemu (test, production) albo kanał `staging` i zdarzenie `platform.release.accepted` | krok „Polecenia uslugi przelacz i uslugi migruj, układ aplikacja/srodowiska/<srod>/” | tak |
| `environment_link.py` | dowiązanie `environments/<staging|production>/<element>/app` jednym `rename(2)`, punkty cofnięcia produkcji `releases/<element>/rollback/1…20` i `bazowy` | krok „Polecenia uslugi przelacz i uslugi migruj, układ aplikacja/srodowiska/<srod>/” | tak |
| `component_units.py` | render i instalacja jednostek składnika (cel, migracje) z `templates/components/`, `systemctl`, ustawienia tymczasowe jednostki | krok „Polecenia uslugi przelacz i uslugi migruj, układ aplikacja/srodowiska/<srod>/” | tak |
| `install.py` | `services switch`: kontrole, render, dowiązanie, instalacja jednostek, `daemon-reload`, restart celu, `nexus-doctor`; tryb `--ecosystem` i `--caddy` | krok „Polecenia uslugi przelacz i uslugi migruj, układ aplikacja/srodowiska/<srod>/” | tak |
| `migrate.py` | `services migrate`: start jednostki migracji z wersją i fazą (`expand`, `data`, `contract`) | krok „Polecenia uslugi przelacz i uslugi migruj, układ aplikacja/srodowiska/<srod>/” | tak |
| `migration_runner.py` | `services run-migration`: polecenie `[migrations] command` z `nexus-release.toml` wydania | krok „Polecenia uslugi przelacz i uslugi migruj, układ aplikacja/srodowiska/<srod>/” | tak |
| `cli.py` | `python -m services.cli switch\|migrate\|run-migration` (kody wyjścia 0, 1, 2) | krok „Polecenia uslugi przelacz i uslugi migruj, układ aplikacja/srodowiska/<srod>/” | tak |
| `__init__.py` | oznaczenie pakietu | krok „Szkielet nexus-platform” | tak |
| `valkey_acl.py` | użytkownicy `users.acl` Valkey ekosystemu z rejestru: prefiksy kluczy i kanałów, skróty haseł | krok „Valkey z ACL na środowisko” | tak |
| `event_bus_acl.py` | `users.acl` szyny zdarzeń z `contracts/events/registry.json`: selektory ACL na publikację, odczyt, martwe wpisy i deduplikację | krok „Instancje szyny” | tak |
| `templates/` | szablony jednostek systemd i plików usług (opis w `templates/README.md`) | krok „Szkielet nexus-platform” | tak |

## Przestawienie środowiska
`nexus-platform services switch APLIKACJA --environment production|staging --version WERSJA [--lock PLIK] [--caddy]` jest jedynym poleceniem przestawiającym dowiązanie `environments/<production|staging>/<element>/app` (rozstrzygnięcie „Wydanie całej aplikacji”). Jednostką jest aplikacja: identyfikator części (np. `identity`) daje kod 2 ze wskazaniem aplikacji. Konto `danaco-nexus-pipeline` wywołuje polecenie przez `sudo -n` (reguła w `danaco-nexus-pipeline`).

Kontrole przed zmianą (każda odmowa to kod 1, dowiązanie zostaje): wydanie `<element>/wersje/<wersja>/files` należy do roota i nie ma prawa zapisu, podpis `manifest.json` zgodny z kluczem `environments/pipeline/wydania/keys/release-signing.pub`, sumy plików zgodne z `MANIFEST.sha256`. Dla `production` wersja musi być wpisana w podpisanym zamku `environments/pipeline/wydania/ecosystem/<wersja>/components.lock.json` (`--lock`); dla `staging` kanał `staging` aplikacji w rejestrze wydań wskazuje wersję, a dziennik `environments/pipeline/wydania/log/events.jsonl` ma dla niej zdarzenie `platform.release.accepted`. Środowisko `test` jest wstrzymane (rozstrzygnięcie „Wydanie całej aplikacji”, punkt o wstrzymanym środowisku `test`).

Potem: render jednostek wszystkich składników aplikacji, przestawienie dowiązania (względnego, `../wersje/<wersja>/files`), na produkcji przesunięcie punktów `przywracanie/1…20` przed dowiązaniem (pierwsza wersja produkcyjna zostaje w `przywracanie/bazowy`), zapis zmienionych jednostek 0644, `daemon-reload`, restart celu każdego składnika i `nexus-doctor --environment … --component <id>` (polecenie z `NEXUS_DOCTOR_COMMAND`). Czerwony `nexus-doctor` daje kod 1 po przestawieniu; cofnięcie zleca się tym samym poleceniem z wersją z `przywracanie/<n>`. `--ecosystem --lock PLIK` przestawia wszystkie aplikacje zamka w kolejności `start_order`; `--caddy` kończy wywołaniem `nexus-platform caddy deploy --environment …`.

`nexus-platform services migrate ID --environment … --version WERSJA --phase expand|data|contract [--lock PLIK]` robi te same kontrole, instaluje jednostkę `danaco-nexus-<id>-migrations[-staging].service` i uruchamia ją z `--wait`; wersja, faza i katalog wydania trafiają do tymczasowego pliku w `/run/systemd/system/<jednostka>.d/`. Jednostka łączy się rolą `_migrator` i wykonuje `[migrations] command` z `nexus-release.toml`.

Polecenie `nexus-platform` w `/usr/local/bin` (cel reguł sudo) wywołuje `python -m services.cli` z instalacji platformy; instaluje je instalator platformy z `main` repozytorium `danaco-nexus-2.0` (rozstrzygnięcie „Wydanie całej aplikacji”, punkt o platformie jako elemencie niebędącym aplikacją), bo wykonuje się jako root i nie może wskazywać drzewa zapisywalnego dla agentów.

## Schemat rejestru
Plik `components.json` jest listą składników w kolejności pozycji `n`. Pola wpisu: `id`, `id_kodu`, `n`, `repozytorium`, `warstwa`, `blok_portow`, `srodowiska` (konto, UID, baza, role, użytkownik Valkey na `produkcja`, `test`, `przedsionek`), `porty` (`produkcja` z nazwami portów, stałe `przedsionek` i `test`, `pula_przedsionkow` — nazwy portów procesów dodatkowych do przydziału z puli 9460–9499, `lokalne` — stałe porty lokalne z tej puli, np. porty poczty składnika `mail`), `jednostki`, `qdrant`, `caddy`, `sekrety`, `katalogi_trwale`.

Jednostka ma `nazwa` (produkcja; przyrostek środowiska dodaje `rejestr.nazwa_jednostki`), `rola`, `rodzaj` (`usluga` albo `jednorazowa`), `porty` (nazwy z `porty.produkcja`), `zegar` (jednostka ma parę `.timer`), `srodowiska`, `limity` produkcji i `on_failure`. Limity przedsionków to połowa wartości produkcji (`rejestr.limity_przedsionkow`). Jednostki z `nazwa_niestandardowa` mają nazwę bez przyrostka środowiska (instancje `@<srod>`, jednostki tylko produkcji). Jednostki szyny zdarzeń (`danaco-nexus-2-valkey-events`, `danaco-nexus-2-valkey-events-staging`) są jednostkami `platform` z własnymi limitami; instancja `staging` obsługuje dwa środowiska, co opisuje pole `obsluguje_srodowiska`, a `srodowiska` zawiera tylko `przedsionek`, żeby nazwa jednostki nie powtarzała się w wykazie.

Wartości limitów jednostek bez wartości podanej przez właściciela składnika (`architektura-platforma.md` 5.4) są początkowe i podlegają korekcie po pomiarze `MemoryPeak` w przedsionku.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
