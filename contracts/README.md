<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           contracts/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# contracts

## Cel
Jedno źródło prawdy komunikacji między składnikami Nexus 2.0: schematy API, zdarzeń, rozszerzeń Premium, kontekstu powłoki i rejestru aplikacji oraz przykładowe komunikaty do testów. Pakiety kontraktowe w Pythonie i TypeScripcie (`packages/api-contracts-*`, `packages/app-contract-*`, `packages/events-*`) czytają te pliki; aplikacje i usługi komunikują się wyłącznie przez typy z tego katalogu.

## Kto korzysta
Aplikacje, usługi i pakiety repozytorium, kontrola jakości potoku wydań (`tools/release-pipeline`), testy kontraktów (`tests/contract`).

## Wykaz
| Plik/katalog | Rola |
|---|---|
| `schemas/` | schematy JSON i dokumenty OpenAPI; podkatalogi `events/`, `extensions/`, `native/`, `shell-context/` oraz po jednym katalogu na składnik (`ai/`, `chat/`, `cloud/`, `one/`, `accounts/`, `billing/`, `account-panel/`, `home-site/`, `design/`) |
| `fixtures/` | przykładowe komunikaty do testów: `events/valid`, `events/invalid`, `extensions/`, `shell-context/`, `app-registry/`, `urls/` |
| `packages.md` | opis pakietów kontraktowych |

## Testy
```sh
bash tools/run-tests.sh tests/contract            # schematy i przykłady
bash tools/run-tests.sh packages/api-contracts-python
pnpm --dir packages/api-contracts-ts run test
```

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
