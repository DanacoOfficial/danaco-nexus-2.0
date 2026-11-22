<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-design/extensions

## Cel
Deklaracja punktów rozszerzeń Premium, które galeria `nexus-design` osadza w komponencie `ExtensionSlot` / `nx-extension-slot`, po jednym punkcie na każdą wartość `placement`. Plik przechodzi walidację schematem `contracts/premium-extensions.schema.json` (kontrola jakości „Schematy rejestru aplikacji i rozszerzeń”). Punkt `shell.bar.agent` jest elementem powłoki i nie ma tu wpisu (architektura design, rozdział „Punkt rozszerzenia Agenta Nexus w pasku powłoki”).

## Kto korzysta
Galeria i testy powłoki `nexus-design`, kontrola jakości profilu `web`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `premium.json` | deklaracje punktów galerii (`home.gallery.*`) w formacie `premium-extensions.schema.json` | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
