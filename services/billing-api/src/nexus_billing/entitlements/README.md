<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           services/billing-api/src/nexus_billing/entitlements/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# entitlements

## Cel
Moduł uprawnień planów Free i Premium: katalog cech i liczby limitów, z których składnik wypełnia plany.

## Kto korzysta
Pakiet `nexus_billing` (tabela `plans`, silnik migawki uprawnień) i budowa pliku cennika dla witryny.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `models.py` | modele tabel uprawnień z rozdziału „Model danych (wspólny z `platnosci`, baza `nexus_billing`)” architektury (schemat tworzy migracja 0005) | danaco-official | tak |
| `catalog/` | pliki `features.yaml` i `tiers.yaml`, ich schematy JSON, wczytanie i reguła zgodności | danaco-official | tak |

## Sprzątanie
Brak plików tymczasowych.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
