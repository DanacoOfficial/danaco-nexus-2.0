# nexus-cloud/tests

## Cel
Testy przekrojowe repozytorium: `contract/`, `e2e/`, `integration/`, `vectors/`. Testy jednostkowe leżą przy kodzie w `apps/*` i `packages/*`.

## Kto korzysta
Autorzy składnika, kontrola jakości.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | szkielet repozytorium (`nexus-releases repository create`) | tak |
| `contract/` | testy kontraktowe repozytorium (deklaracja `extensions/premium.json`) | krok `cloud.01` | tak |
| `contract/test_internal_surface.py` | port wewnętrzny i `/metrics` poza Caddy, brak tras `healthz`/`readyz` | krok `cloud.02` | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
