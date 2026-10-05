# nexus-platform/uslugi

## Cel
Rejestr składników Nexusa i renderery plików serwera: jednostki systemd, konfiguracje PostgreSQL, Valkey, Qdranta i chmury. Rejestr `skladniki.json` jest jedynym źródłem nazw jednostek, kont, portów, baz, ról i limitów; renderery i testy czytają ten sam plik.

## Kto korzysta
Instalator serwera, polecenia potoku (`nexus-platform uslugi …`), `doctor`, panel operatora, agenci budowy Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `platforma.E10` | tak |
| `skladniki.json` | rejestr 26 składników: identyfikatory, konta i UID na środowisko, bazy i role PostgreSQL, użytkownicy Valkey, porty, jednostki z limitami i `OnFailure`, plik i hosty Caddy, nazwy sekretów, trwałe katalogi danych | krok `platforma.E10` | tak |
| `rejestr.py` | wczytanie rejestru, nazwy jednostek według konwencji środowisk, przeliczanie limitów pamięci, nazwy zajęte przez dzisiejszy system | krok `platforma.E10` | tak |
| `renderuj.py` | polecenie `python -m uslugi.renderuj` (jednostki i pliki usług) | krok `platforma.E10` | tak |
| `jednostki.py` | renderer jednostek systemd z szablonów `@NAZWA@` | krok `platforma.E10` | tak |
| `konfiguracje.py` | renderer plików usług z szablonów `{{NAZWA}}` | krok `platforma.E10` | tak |
| `wartosci.py` | wczytywanie pliku wartości serwera | krok `platforma.E10` | tak |
| `pliki.py` | zapis atomowy i porównanie plików wynikowych | krok `platforma.E10` | tak |
| `bledy.py` | wyjątek `BladSzablonu` | krok `platforma.E10` | tak |
| `__init__.py` | oznaczenie pakietu | krok `platforma.E10` | tak |
| `szablony/` | szablony jednostek systemd (`*.szablon`) i katalog `konfiguracje/` z szablonami plików usług | krok `platforma.E10` | tak |

## Schemat rejestru
Plik `skladniki.json` jest listą składników w kolejności pozycji `n`. Pola wpisu: `id`, `id_kodu`, `n`, `repozytorium`, `warstwa`, `blok_portow`, `srodowiska` (konto, UID, baza, role, użytkownik Valkey na `produkcja`, `test`, `przedsionek`), `porty` (`produkcja` z nazwami portów, stałe `przedsionek` i `test`, `pula_przedsionkow` — nazwy portów procesów dodatkowych do przydziału z puli 9460–9499), `jednostki`, `qdrant`, `caddy`, `sekrety`, `katalogi_trwale`.

Jednostka ma `nazwa` (produkcja; przyrostek środowiska dodaje `rejestr.nazwa_jednostki`), `rola`, `rodzaj` (`usluga` albo `jednorazowa`), `porty` (nazwy z `porty.produkcja`), `zegar` (jednostka ma parę `.timer`), `srodowiska`, `limity` produkcji i `on_failure`. Limity przedsionków to połowa wartości produkcji (`rejestr.limity_przedsionkow`). Jednostki z `nazwa_niestandardowa` mają nazwę bez przyrostka środowiska (instancje `@<srod>`, jednostki tylko produkcji).

Wartości limitów jednostek bez wartości podanej przez właściciela składnika (`architektura-platforma.md` 5.4) są początkowe i podlegają korekcie po pomiarze `MemoryPeak` w przedsionku.

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
