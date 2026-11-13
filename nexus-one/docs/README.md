# nexus-one/docs

## Cel
Dokumentacja Nexus One: decyzje (`adr/`), architektura linii 1 nadal obowiązująca, instrukcje dewelopera i operatora, badania drzewa Chromium, notatki historyczne.

## Kto korzysta
Autorzy składnika, operatorzy, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | szkielet repozytorium (`nexus-releases repository create`) | tak |
| `adr/, architecture/, development/, operations/, performance/, research/, user/` | dokumentacja przeniesiona z nexus-one i uaktualniona do Nexusa 2.0 | krok „Przebudowa repozytorium nexus-one”, porządki 07.10.2026 | tak |
| `history/` | `BLOCKERS.md` (wykaz blokad zewnętrznych cytowanych w planie) i `deploy-sync-README.md` (wdrożenie Sync do kroku „Jednostki, konto i porty na platformie”) | krok „Przebudowa repozytorium nexus-one” | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
