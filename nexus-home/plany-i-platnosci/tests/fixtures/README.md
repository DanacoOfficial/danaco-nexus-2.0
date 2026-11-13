# fixtures

## Cel
Dane wejściowe testów: syntetyczne zbiory odwzorowujące liczności i sumy inwentarza migracji.

## Kto korzysta
Testy w `tests/postgres/` (import danych Nexus AI) i kroki planu `migracja`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `import/` | wsady tras importu: konta, 23 subskrypcje, 81 sald otwarcia, 128 ruchów kredytów, zdarzenie Stripe, lejek; sumy zgodne z inwentarzem (saldo 1 154 987, w tym 42 698 kont osieroconych) | krok „Model danych płatności i trasy importu” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
