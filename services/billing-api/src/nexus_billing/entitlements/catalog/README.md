<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           services/billing-api/src/nexus_billing/entitlements/catalog/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# catalog

## Cel
Jedyne źródło cech uprawnień (`features.yaml`) i liczb limitów planów (`tiers.yaml`).

## Kto korzysta
Wczytanie przy starcie składnika, testy katalogu i budowa pliku cennika dla witryny.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `features.yaml` | usługi (Nexus Home, 10 aplikacji Free, 9 usług Premium) i cechy | danaco-official | tak |
| `tiers.yaml` | poziom, kolejność, plan wyższy i liczby limitów każdego planu | danaco-official | tak |
| `features.schema.json`, `tiers.schema.json` | schematy JSON obu plików | danaco-official | tak |
| `loader.py` | wczytanie plików, walidacja schematem, wiersze planów | danaco-official | tak |
| `sync.py` | odtworzenie tabel `plans` i `entitlement_features` z plików katalogu przy starcie procesu `api` | danaco-official | tak |
| `rules.py` | reguła zgodności katalogu (rozdział „Reguła zgodności katalogu” architektury płatności) | danaco-official | tak |

## Sprzątanie
Brak plików tymczasowych.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
