<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           services/billing-api/src/nexus_billing/models/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# models

## Cel
Modele deklaratywne SQLAlchemy tabel `nexus_billing`, z których `alembic check` porównuje schemat po migracjach.

## Kto korzysta
Środowisko Alembic (`alembic_env/env.py`) i moduły dostępu do bazy.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `base.py` | wspólna klasa bazowa modeli | danaco-official | tak |
| `plans.py` | tabela `plans` (ceny, Stripe, `level`, `sort_order`, `limits`) | danaco-official | tak |

Modele tabel uprawnień leżą w `entitlements/models.py`.

## Sprzątanie
Brak plików tymczasowych.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
