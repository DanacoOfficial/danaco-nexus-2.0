# nexus-cloud/extensions

## Cel
Deklaracja punktów rozszerzeń: `premium.json` (aplikacje Free i Nexus Home) albo `extensions.json` (usługi Premium).

## Kto korzysta
Kontrola jakości „Schematy rejestru aplikacji i rozszerzeń”, rejestr rozszerzeń ekosystemu.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | szkielet repozytorium (`nexus-releases repository create`) | tak |
| `premium.json` | deklaracja sześciu punktów rozszerzeń Cloud w stanie `planned` (`architektura-cloud.md`, rozdział „Punkty rozszerzeń Premium”), zgodna ze schematem z załącznika „Punkty rozszerzeń Premium” (`architektura-nexus.md`) | krok „repozytorium `nexus-cloud` z szablonu i kontrola jakości” | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
