# platforma/apps

## Cel
Programy platformy: instalator serwera i rejestr składników z rendererami plików serwera.

## Kto korzysta
Właściciel serwera (instalacja jako root), potok wydań (`nexus-platform services …`), agenci budowy Nexus 2.0, testy w `../tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `server/` | instalator serwera: programy, konta, sekrety, ustawienia, bazy, Valkey, Qdrant, szyna zdarzeń, konta potoku i rejestr wydań | danaco-official | tak |
| `services/` | rejestr składników `components.json`, renderery jednostek i plików usług, przestawienie środowisk aplikacji | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
