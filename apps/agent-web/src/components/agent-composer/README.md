<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/agent-web/src/components/agent-composer/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-10 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# agent-composer

## Cel
Pole polecenia dla agenta pod rozmową. Enter wysyła, Shift+Enter dodaje wiersz, limit 100 000 znaków. W czasie trwającego przebiegu obok przycisku „Dopisz” stoi przycisk „Zatrzymaj”, a wysłany tekst trafia do przebiegu jako dopisek.

## Właściwości
| Nazwa | Typ | Opis |
|---|---|---|
| `busy` | `boolean` | w rozmowie trwa przebieg |
| `disabledReason` | `string \| undefined` | powód blokady pola, pokazywany nad polem |
| `onSend` | `(text) => void` | wysłanie polecenia albo dopisku |
| `onStop` | `() => void` | zatrzymanie trwającego przebiegu |

## Klasy
`agent-composer`, `agent-composer-field`, `agent-composer-actions`, `agent-composer-note`; wyłącznie zmienne `--nx-*`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
