# nexus-home/plany-i-platnosci/config/catalog

## Cel
Jedyne źródło cen i parametrów handlowych planów (`cennik.json`) wraz ze schematem JSON.

## Kto korzysta
Usługa `nexus-billing` (wczytanie przy starcie), budowa pliku dla witryny (`nexus-billing-cli catalog build`), potok wydań `nexus-releases`, `nexus-website` (przez plik z artefaktu), właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `cennik.json` | plany, ceny netto (miesiąc, rok), klucze cen Stripe, kwoty przedłużenia; bez liczb limitów | krok „Katalog cennika” | tak |
| `cennik.schema.json` | schemat JSON 2020-12 pliku źródłowego i zbudowanego (`plany[].limity` tylko w zbudowanym) | krok „Katalog cennika” | tak |

## Sprzątanie
Liczby limitów są wyłącznie w `apps/api/src/nexus_billing/entitlements/catalog/tiers.yaml`; plik zbudowany `dist/catalog/cennik.json` nie jest w repozytorium.
