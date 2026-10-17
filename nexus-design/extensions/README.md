# nexus-design/extensions

## Cel
Deklaracja punktów rozszerzeń Premium, które galeria `nexus-design` osadza w komponencie `ExtensionSlot` / `nx-extension-slot`, po jednym punkcie na każdą wartość `placement`. Plik przechodzi walidację schematem `contracts/premium-extensions.schema.json` (kontrola jakości 30). Punkt `shell.bar.agent` jest elementem powłoki i nie ma tu wpisu (architektura design, rozdz. 2.4.3).

## Kto korzysta
Galeria i testy powłoki `nexus-design`, kontrola jakości profilu `web`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `design.10` | tak |
| `premium.json` | deklaracje punktów galerii (`home.gallery.*`) w formacie `premium-extensions.schema.json` | krok `design.10` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
