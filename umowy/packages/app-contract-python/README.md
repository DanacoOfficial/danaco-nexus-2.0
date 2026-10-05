# nexus-app-contract (Python)

## Cel
Biblioteka i polecenie `nexus-contract` kontraktu aplikacji Free (`solutions/04-r04.md` rozdz. 15): walidacja deklaracji punktów rozszerzeń Premium `extensions/premium.json` z komunikatami wskazującymi `architektura-nexus.md` zał. A.8 oraz generator listy celów warstwy 3 `premium-targets.json` z rejestru aplikacji oraz strażnik wyjścia HTTP warstwy 5 dla `httpx` (moduł `premium`).

## Kto korzysta
Repozytoria aplikacji Free i `nexus-home` (bramka), budowa główna `nexus-home`, potok `nexus-platform`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | opis pakietu, polecenie `nexus-contract`, dołączenie schematów z `contracts/` przy budowie | krok `r04.K01` | tak |
| `src/nexus_app_contract/` | kod biblioteki: `extensions.py` (walidacja deklaracji), `targets.py` (generator celów), `cli.py` (polecenie) | krok `r04.K01` | tak |
| `src/nexus_app_contract/premium/` | strażnik wyjścia: tryb z `NEXUS_PREMIUM_EGRESS_GUARD`, dopasowanie celów, licznik naruszeń, wpięcie w `httpx`, aktywacja | krok `r04.K05` | tak |
| `tests/` | testy jednostkowe biblioteki, w tym strażnika na aplikacji wzorcowej FastAPI | krok `r04.K01`, `r04.K05` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
