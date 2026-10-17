# nexus-app-contract (Python)

## Cel
Biblioteka i polecenie `nexus-contract` kontraktu aplikacji Free (`solutions/04-r04.md` rozdz. 15): walidacja deklaracji punktów rozszerzeń Premium `extensions/premium.json` z komunikatami wskazującymi `architektura-nexus.md` zał. A.8 oraz złożenie rejestru `registry/extensions.json` (`build-registry`, opcjonalnie z katalogiem lejka `--catalog`), generator listy celów warstwy 3 `premium-targets.json` z rejestru aplikacji, strażnik wyjścia HTTP warstwy 5 dla `httpx` (moduł `premium`) oraz kontrolę zdarzeń `check-events`: publikacje (typ z rejestru, `source` z jego listy, właściciel typu), grupy konsumentów (grupa z `groups`, wpis na liście konsumentów typu) i pola zakazane w schematach `data`, z deklaracji `contracts/events.json` i ze skanu wywołań `build_event` i `Consumer` w kodzie Pythona. Kod 0 = zgodne, 1 = naruszenie (komunikaty na stderr). Skan nie obejmuje jeszcze kodu TypeScript.

## Kto korzysta
Repozytoria aplikacji Free i `nexus-home` (kontrola jakości), budowa główna `nexus-home`, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | opis pakietu, polecenie `nexus-contract`, dołączenie schematów z `contracts/` przy budowie | krok `r04.K01` | tak |
| `src/nexus_app_contract/` | kod biblioteki: `extensions.py` (walidacja deklaracji), `targets.py` (generator celów), `registry.py` (składanie rejestru), `catalog.py` (katalog lejka), `cli.py` (polecenie) | krok `r04.K01`, `r04.K06` | tak |
| `src/nexus_app_contract/events_check.py` | podpolecenie `check-events` (flagi `--declaration`, `--source`, `--no-scan`, `--contracts-dir`, `--registry-only`); logika w `nexus_events.contract_check` | krok `r04.R06` | tak |
| `src/nexus_app_contract/premium/` | strażnik wyjścia: tryb z `NEXUS_PREMIUM_EGRESS_GUARD`, dopasowanie celów, licznik naruszeń, wpięcie w `httpx`, aktywacja | krok `r04.K05` | tak |
| `tests/` | testy jednostkowe biblioteki, w tym strażnika na aplikacji wzorcowej FastAPI | krok `r04.K01`, `r04.K05` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
