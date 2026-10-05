# nexus-app-contract (Python)

## Cel
Biblioteka i polecenie `nexus-contract` kontraktu aplikacji Free (`solutions/04-r04.md` rozdz. 15): walidacja deklaracji punktów rozszerzeń Premium `extensions/premium.json` z komunikatami wskazującymi `architektura-nexus.md` zał. A.8 oraz generator listy celów warstwy 3 `premium-targets.json` z rejestru aplikacji.

## Kto korzysta
Repozytoria aplikacji Free i `nexus-home` (bramka), budowa główna `nexus-home`, potok `nexus-platform`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | opis pakietu, polecenie `nexus-contract`, dołączenie schematów z `contracts/` przy budowie | krok `r04.K01` | tak |
| `src/nexus_app_contract/` | kod biblioteki: `extensions.py` (walidacja deklaracji), `targets.py` (generator celów), `cli.py` (polecenie) | krok `r04.K01` | tak |
| `tests/` | testy jednostkowe biblioteki | krok `r04.K01` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
