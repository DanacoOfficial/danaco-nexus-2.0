# models

## Cel
Modele deklaratywne SQLAlchemy tabel `nexus_billing`, z których `alembic check` porównuje schemat po migracjach.

## Kto korzysta
Środowisko Alembic (`alembic_env/env.py`) i moduły dostępu do bazy.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `base.py` | wspólna klasa bazowa modeli | krok „Modele tabel uprawnień” | tak |
| `plans.py` | tabela `plans` (ceny, Stripe, `level`, `sort_order`, `limits`) | krok „Modele tabel uprawnień” | tak |

Modele tabel uprawnień leżą w `entitlements/models.py`.

## Sprzątanie
Brak plików tymczasowych.
