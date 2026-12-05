<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           services/billing-api/config/catalog/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# services/billing-api/config/catalog

## Cel
Jedyne źródło cen i parametrów handlowych planów (`pricing.json`) wraz ze schematem JSON.

## Kto korzysta
Usługa `nexus-billing` (wczytanie przy starcie), budowa pliku dla witryny (`nexus-billing-cli catalog build`), potok wydań `nexus-releases`, `nexus-website` (przez plik z artefaktu), właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pricing.json` | plany, ceny netto (miesiąc, rok), klucze cen Stripe, kwoty przedłużenia; bez liczb limitów | danaco-official | tak |
| `pricing.schema.json` | schemat JSON 2020-12 pliku źródłowego i zbudowanego (`plany[].limity` tylko w zbudowanym) | danaco-official | tak |

## Sprzątanie
Liczby limitów są wyłącznie w `apps/api/src/nexus_billing/entitlements/catalog/tiers.yaml`; plik zbudowany `dist/catalog/pricing.json` nie jest w repozytorium.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
