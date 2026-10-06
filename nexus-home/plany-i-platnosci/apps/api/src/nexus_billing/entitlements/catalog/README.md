# catalog

## Cel
Jedyne źródło cech uprawnień (`features.yaml`) i liczb limitów planów (`tiers.yaml`).

## Kto korzysta
Wczytanie przy starcie składnika, testy katalogu i budowa pliku cennika dla witryny.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `features.yaml` | usługi (Nexus Home, 10 aplikacji Free, 9 usług Premium) i cechy | krok platnosci.U01 | tak |
| `tiers.yaml` | poziom, kolejność, plan wyższy i liczby limitów każdego planu | krok platnosci.U01 | tak |
| `features.schema.json`, `tiers.schema.json` | schematy JSON obu plików | krok platnosci.U01 | tak |
| `loader.py` | wczytanie plików, walidacja schematem, wiersze planów | krok platnosci.U01 | tak |
| `sync.py` | odtworzenie tabel `plans` i `entitlement_features` z plików katalogu przy starcie procesu `api` | krok platnosci.P04 | tak |
| `rules.py` | reguła zgodności katalogu (rozdz. 2.3.3 architektury płatności) | krok platnosci.U01 | tak |

## Sprzątanie
Brak plików tymczasowych.
