<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# Kontrakty Nexus One

## Cel

Kontrakty składnika Nexus One: opis API serwera Sync i deklaracja punktów rozszerzeń Premium.

## Wykaz

| Plik | Rola |
|---|---|
| `sync-server.openapi.json` | opis OpenAPI serwera Sync; szkielet z pustymi trasami, docelowo generowany z kodu `services/one-sync-server` |
| `premium-extensions.json` | deklaracja punktów rozszerzeń Premium (`schema_version`, `app`, lista `extensions` z miejscem, akcją, zakresami i zdarzeniami lejka) |

Schematy zdarzeń (`events/<typ>.v<n>.json`) i oczekiwania wobec innych składników (`expectations/*.json`) dodaje się w tym katalogu.
