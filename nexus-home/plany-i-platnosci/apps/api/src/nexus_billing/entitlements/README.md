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
