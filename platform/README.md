# nexus-home/platform

## Cel
Części wspólne, z których korzystają wszystkie aplikacje. W tym katalogu są wyłącznie repozytoria (podmoduły git); nazwa katalogu = nazwa repozytorium.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `nexus-identity/` | konta, logowanie, sesje, urządzenia | orkiestracja | tak |
| `nexus-billing/` | plany, płatności, sklepy, kredyty | orkiestracja | tak |
| `nexus-platform/` | potok wydań, kontrakty i schematy wspólne, biblioteki wspólne (klienci API, SDK) | orkiestracja | tak |

## Sprzątanie
Zawartość zarządzana przez git.
