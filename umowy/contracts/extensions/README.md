# umowy/contracts/extensions

## Cel
Schematy punktów rozszerzeń Premium (`architektura-nexus.md`, załącznik „Punkty rozszerzeń Premium”): deklaracja aplikacji Free i Nexus Home, rejestracja działań w usłudze Premium oraz lista celów usług Premium generowana z rejestru aplikacji.

## Kto korzysta
Biblioteka `nexus-app-contract` (polecenie `nexus-contract`), budowa główna `nexus-home`, repozytoria aplikacji Free (kontrola jakości), usługi Premium.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok schematu deklaracji rozszerzeń Premium i generatora listy celów | tak |
| `premium-extensions.schema.json` | schemat `extensions/premium.json` aplikacji Free i Nexus Home | krok kontraktu rejestru aplikacji i adresów etapów | tak |
| `extensions.schema.json` | schemat `extensions.json` usługi Premium | krok kontraktu rejestru aplikacji i adresów etapów | tak |
| `extensions-registry.schema.json` | schemat `registry/extensions.json` składanego przez budowę główną z deklaracji i rejestracji | krok poleceń `validate-manifest` i `build-registry` | tak |
| `funnel-catalog.schema.json` | schemat katalogu punktów styku lejka dla `build-registry --catalog` | krok poleceń `validate-manifest` i `build-registry` | tak |
| `premium-targets.schema.json` | schemat `premium-targets.json`: hosty i prefiksy tras usług Premium (kontrole przeglądarkowa i serwerowa ochrony „Free bez AI”) | krok schematu deklaracji rozszerzeń Premium i generatora listy celów | tak |
| `fixtures/` | pliki wzorcowe poprawnych i niepoprawnych deklaracji | krok schematu deklaracji rozszerzeń Premium i generatora listy celów | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
