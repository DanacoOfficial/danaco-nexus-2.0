# nexus-home/strona/deploy

## Cel
Szablony jednostek i wpis rejestru składników.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `media.json` | manifest sum SHA-256 plików katalogu mediów (313 plików z `kampania`, `film`, `ruch`, `znak` strony produktu Nexus AI) | `node tools/media/manifest.mjs buduj` | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
