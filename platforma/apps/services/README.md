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
| `__init__.py` | oznaczenie pakietu | krok `platforma.E10` | tak |
| `event_bus_acl.py` | `users.acl` szyny zdarzeń z `contracts/events/registry.json`: selektory ACL na publikację, odczyt, martwe wpisy i deduplikację | krok `r04.R03` | tak |
| `templates/` | szablony jednostek systemd (`*.template`) i katalog `configs/` z szablonami plików usług | krok `platforma.E10` | tak |

## Schemat rejestru
Plik `components.json` jest listą składników w kolejności pozycji `n`. Pola wpisu: `id`, `id_kodu`, `n`, `repozytorium`, `warstwa`, `blok_portow`, `srodowiska` (konto, UID, baza, role, użytkownik Valkey na `produkcja`, `test`, `przedsionek`), `porty` (`produkcja` z nazwami portów, stałe `przedsionek` i `test`, `pula_przedsionkow` — nazwy portów procesów dodatkowych do przydziału z puli 9460–9499), `jednostki`, `qdrant`, `caddy`, `sekrety`, `katalogi_trwale`.

Jednostka ma `nazwa` (produkcja; przyrostek środowiska dodaje `rejestr.nazwa_jednostki`), `rola`, `rodzaj` (`usluga` albo `jednorazowa`), `porty` (nazwy z `porty.produkcja`), `zegar` (jednostka ma parę `.timer`), `srodowiska`, `limity` produkcji i `on_failure`. Limity przedsionków to połowa wartości produkcji (`rejestr.limity_przedsionkow`). Jednostki z `nazwa_niestandardowa` mają nazwę bez przyrostka środowiska (instancje `@<srod>`, jednostki tylko produkcji). Jednostki szyny zdarzeń (`danaco-nexus-valkey-events`, `danaco-nexus-valkey-events-staging`) są jednostkami `platform` z własnymi limitami; instancja `staging` obsługuje dwa środowiska, co opisuje pole `obsluguje_srodowiska`, a `srodowiska` zawiera tylko `przedsionek`, żeby nazwa jednostki nie powtarzała się w wykazie.

Wartości limitów jednostek bez wartości podanej przez właściciela składnika (`architektura-platforma.md` 5.4) są początkowe i podlegają korekcie po pomiarze `MemoryPeak` w przedsionku.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
