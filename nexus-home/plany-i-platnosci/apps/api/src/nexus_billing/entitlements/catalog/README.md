# catalog

## Cel
Jedyne źródło cech uprawnień (`features.yaml`) i liczb limitów planów (`tiers.yaml`).

## Kto korzysta
Wczytanie przy starcie składnika, testy katalogu i budowa pliku cennika dla witryny.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `features.yaml` | usługi (Nexus Home, 10 aplikacji Free, 9 usług Premium) i cechy | krok „Katalog cech uprawnień” | tak |
| `tiers.yaml` | poziom, kolejność, plan wyższy i liczby limitów każdego planu | krok „Katalog cech uprawnień” | tak |
| `features.schema.json`, `tiers.schema.json` | schematy JSON obu plików | krok „Katalog cech uprawnień” | tak |
| `loader.py` | wczytanie plików, walidacja schematem, wiersze planów | krok „Katalog cech uprawnień” | tak |
| `sync.py` | odtworzenie tabel `plans` i `entitlement_features` z plików katalogu przy starcie procesu `api` | krok „Model danych płatności i trasy importu” | tak |
| `rules.py` | reguła zgodności katalogu (rozdział „Reguła zgodności katalogu” architektury płatności) | krok „Katalog cech uprawnień” | tak |

## Sprzątanie
Brak plików tymczasowych.
