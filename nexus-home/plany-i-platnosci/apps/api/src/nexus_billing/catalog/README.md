# catalog

## Cel
Cennik planów: wczytanie `cennik.json`, walidacja, budowa plików dla witryny i Stripe, zgodność cen Stripe z cennikiem, publiczna trasa katalogu i fakty o planach.

## Kto korzysta
Aplikacja publiczna `nexus-billing`, polecenie `nexus-billing-cli catalog`, kontrola jakości repozytorium, budowa artefaktu.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pricing.py` | model cennika, przeliczenie złotych na grosze | krok `platnosci.P03` | tak |
| `validation.py` | schemat i reguły zgodności z `tiers.yaml` i `features.yaml` | krok `platnosci.P03` | tak |
| `loading.py` | wczytanie i walidacja cennika z katalogu | krok `platnosci.P03` | tak |
| `build.py` | `dist/catalog/cennik.json` (limity z `tiers.yaml`) i `stripe-prices.<środowisko>.json` | krok `platnosci.P03` | tak |
| `price_check.py` | porównanie cen Stripe z cennikiem, sprzedawalność planów | krok `platnosci.P03` | tak |
| `service.py` | katalog w usłudze: pamięć podręczna cen Stripe, kontrola gotowości `prices` | krok `platnosci.P03` | tak |
| `api.py` | trasa `GET /api/billing/v1/catalog` | krok `platnosci.P03` | tak |
| `facts.py` | fakty o planach i plik `docs/FAKTY.md` | krok `platnosci.P03` | tak |

## Sprzątanie
Brak plików tymczasowych.
