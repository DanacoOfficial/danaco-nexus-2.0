<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           tools/release-pipeline/config/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# tools/release-pipeline/config

## Cel
Dane deklaratywne potoku wydań bez kodu: wersje narzędzi i rejestr repozytoriów kontroli jakości.

## Kto korzysta
Kontrola jakości `nexus-releases gate` (kontrole „Wersje narzędzi”, „Pliki szablonu” i „Zależności Free bez AI”), `nexus-releases repository create|check`, przyjęcie wersji (`accept`), instalator platformy (lista aplikacji), agenci budowy Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `tool-versions.toml` | jedyne źródło wersji Pythona, Node.js, `uv`, `pnpm`, `turbo` i PostgreSQL dla kontroli jakości „Wersje narzędzi” i szablonu repozytoriów | danaco-official | tak |
| `repositories.toml` | rejestr 28 wpisów: `id` składnika z `components.json`, `repository` = element aplikacji (rozstrzygnięcie „Wydanie całej aplikacji”), warstwa, rodzaje i profile kontroli jakości; wydawalny jest wpis o identyfikatorze aplikacji | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
