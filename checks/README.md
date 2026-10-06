# nexus-ai/checks

## Cel
Progi zapadek bramki jakości dla kodu przeniesionego z `danaco-nexus`: liczba błędów `mypy` nie może rosnąć.

## Kto korzysta
Potok `nexus-platform` (kontrola 9 bramki), agenci budowy Nexus 2.0, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `agent-nexus.01` | tak |
| `mypy.threshold` | największa dopuszczalna liczba błędów `mypy --strict` w repozytorium; obniżana wraz z poprawkami typów | krok `agent-nexus.01` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu; wartość w `mypy.threshold` wolno tylko zmniejszać.
