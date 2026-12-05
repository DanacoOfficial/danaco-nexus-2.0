<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           contracts/schemas/ai/media-timeline/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# contracts/schemas/ai/media-timeline

## Cel
Kontrakt dokumentu osi czasu projektu wideo i audio (wersja schematu 1).

## Kto korzysta
Moduł video (API, edytor osi czasu), moduł audio, pakiet `@nexus/media-timeline` (typy TypeScript), eksport danych konta.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `timeline-1.json` | JSON Schema; generowany poleceniem `python -m nexus_media.timeline.schema_export contracts/media-timeline/timeline-1.json`, test porównuje go z modelem | danaco-official | tak |
| `shot-mapping-cases.json` | wspólne przypadki odwzorowania ujęć na oś czasu; sprawdzane testami Pythona i TypeScriptu | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nie edytować ręcznie, plik powstaje z modelu Pydantic.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
