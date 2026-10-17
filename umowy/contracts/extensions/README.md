# umowy/contracts/extensions

## Cel
Schematy punktów rozszerzeń Premium (`architektura-nexus.md` zał. A.8): deklaracja aplikacji Free i Nexus Home, rejestracja działań w usłudze Premium oraz lista celów warstwy 3 generowana z rejestru aplikacji.

## Kto korzysta
Biblioteka `nexus-app-contract` (polecenie `nexus-contract`), budowa główna `nexus-home`, repozytoria aplikacji Free (kontrola jakości), usługi Premium.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `r04.K01` | tak |
| `premium-extensions.schema.json` | schemat `extensions/premium.json` aplikacji Free i Nexus Home | krok `platforma.K02` | tak |
| `extensions.schema.json` | schemat `extensions.json` usługi Premium | krok `platforma.K02` | tak |
| `extensions-registry.schema.json` | schemat `registry/extensions.json` składanego przez budowę główną z deklaracji i rejestracji | krok `r04.K06` | tak |
| `funnel-catalog.schema.json` | schemat katalogu punktów styku lejka dla `build-registry --catalog` | krok `r04.K06` | tak |
| `premium-targets.schema.json` | schemat `premium-targets.json`: hosty i prefiksy tras usług Premium (warstwy 4 i 5 kontraktu) | krok `r04.K01` | tak |
| `fixtures/` | pliki wzorcowe poprawnych i niepoprawnych deklaracji | krok `r04.K01` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
