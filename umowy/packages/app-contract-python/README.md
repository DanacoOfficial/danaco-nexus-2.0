# nexus-app-contract (Python)

## Cel
Biblioteka i polecenie `nexus-contract` kontraktu aplikacji Free (dokument „Wspólne dane i synchronizacja”, rozdział „Kontrakt aplikacji Free”): walidacja deklaracji punktów rozszerzeń Premium `extensions/premium.json` z komunikatami wskazującymi załącznik „Punkty rozszerzeń Premium” z `architektura-nexus.md` (w treści komunikatów zapisany jako „zał. A.8”) oraz złożenie rejestru `registry/extensions.json` (`build-registry`, opcjonalnie z katalogiem lejka `--catalog`), generator listy celów usług Premium `premium-targets.json` z rejestru aplikacji, strażnik wyjścia HTTP po stronie serwera dla `httpx` (moduł `premium`) oraz kontrolę zdarzeń `check-events`: publikacje (typ z rejestru, `source` z jego listy, właściciel typu), grupy konsumentów (grupa z `groups`, wpis na liście konsumentów typu) i pola zakazane w schematach `data`, z deklaracji `contracts/events.json` i ze skanu wywołań `build_event` i `Consumer` w kodzie Pythona. Kod 0 = zgodne, 1 = naruszenie (komunikaty na stderr). Skan nie obejmuje jeszcze kodu TypeScript.

## Kto korzysta
Repozytoria aplikacji Free i `nexus-home` (kontrola jakości), budowa główna `nexus-home`, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | opis pakietu, polecenie `nexus-contract`, dołączenie schematów z `contracts/` przy budowie | krok schematu deklaracji rozszerzeń Premium i generatora listy celów | tak |
| `src/nexus_app_contract/` | kod biblioteki: `extensions.py` (walidacja deklaracji), `targets.py` (generator celów), `registry.py` (składanie rejestru), `catalog.py` (katalog lejka), `cli.py` (polecenie) | kroki schematu deklaracji rozszerzeń Premium i generatora listy celów oraz poleceń `validate-manifest` i `build-registry` | tak |
| `src/nexus_app_contract/events_check.py` | podpolecenie `check-events` (flagi `--declaration`, `--source`, `--no-scan`, `--contracts-dir`, `--registry-only`); logika w `nexus_events.contract_check` | krok polecenia `nexus-contract check-events` | tak |
| `src/nexus_app_contract/premium/` | strażnik wyjścia: tryb z `NEXUS_PREMIUM_EGRESS_GUARD`, dopasowanie celów, licznik naruszeń, wpięcie w `httpx`, aktywacja | krok strażnika wyjścia HTTP aplikacji Free | tak |
| `tests/` | testy jednostkowe biblioteki, w tym strażnika na aplikacji wzorcowej FastAPI | kroki schematu deklaracji rozszerzeń Premium i generatora listy celów oraz strażnika wyjścia HTTP aplikacji Free | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
