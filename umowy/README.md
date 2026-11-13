# umowy

## Cel
Kontrakty wspólne Nexusa 2.0 (API, zdarzenia, rozszerzenia Premium, kontekst powłoki, rejestr aplikacji) oraz pakiety kontraktowe w Pythonie i TypeScripcie, z których korzystają aplikacje i platforma (`architektura-nexus.md`, załącznik „Kontrakty wspólne — treść pełna” oraz rozstrzygnięcie o układzie projektu i repozytoriów Nexus 2.0).

## Kto korzysta
Aplikacje Nexusa 2.0 (pakiety z indeksu `nexus`), platforma (`repozytorium/platforma`), potok wydań `nexus-releases` (kontrole jakości), budowa Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `contracts/` | schematy i przykłady kontraktów; opis w `contracts/README.md` | kroki planu platformy | tak |
| `packages/` | pakiety kontraktowe `nexus-api-contracts`, `nexus-app-contract`, `nexus-events` (Python i TypeScript); opis w `packages/README.md` | kroki szyny zdarzeń i kontraktu aplikacji Free oraz pakietów kontraktowych klientów natywnych | tak |
| `tests/` | testy schematów i przykładów z `contracts/` | kroki planu platformy | tak |
| `package.json`, `pnpm-workspace.yaml`, `pnpm-lock.yaml` | obszar roboczy pakietów TypeScript | budowa Nexus 2.0 | tak |
| `ruff.toml` | ustawienia ruff dla kodu Pythona w `umowy/` | budowa Nexus 2.0 | tak |

## Sprzątanie
Zawartość zarządzana przez git. Testy Pythona uruchamia projekt `platforma/` (`uv run pytest`), testy TypeScript `pnpm -r test` w tym katalogu.
