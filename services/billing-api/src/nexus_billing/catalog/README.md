<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           services/billing-api/src/nexus_billing/catalog/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# catalog

## Cel
Cennik planów: wczytanie `pricing.json`, walidacja, budowa plików dla witryny i Stripe, zgodność cen Stripe z cennikiem, publiczna trasa katalogu i fakty o planach.

## Kto korzysta
Aplikacja publiczna `nexus-billing`, polecenie `nexus-billing-cli catalog`, kontrola jakości repozytorium, budowa artefaktu.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pricing.py` | model cennika, przeliczenie złotych na grosze | danaco-official | tak |
| `validation.py` | schemat i reguły zgodności z `tiers.yaml` i `features.yaml` | danaco-official | tak |
| `loading.py` | wczytanie i walidacja cennika z katalogu | danaco-official | tak |
| `build.py` | `dist/catalog/pricing.json` (limity z `tiers.yaml`) i `stripe-prices.<środowisko>.json` | danaco-official | tak |
| `price_check.py` | porównanie cen Stripe z cennikiem, sprzedawalność planów | danaco-official | tak |
| `service.py` | katalog w usłudze: pamięć podręczna cen Stripe, kontrola gotowości `prices` | danaco-official | tak |
| `api.py` | trasa `GET /api/billing/v1/catalog` | danaco-official | tak |
| `facts.py` | fakty o planach i plik `docs/architecture/billing/pricing-facts.md` | danaco-official | tak |

## Sprzątanie
Brak plików tymczasowych.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
