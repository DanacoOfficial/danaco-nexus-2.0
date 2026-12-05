<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           tests/contract/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# tests/contract

## Cel
Testy schematów i plików przykładowych z `contracts/schemas/`: rejestr aplikacji, zdarzenia, rozszerzenia Premium, kontekst powłoki, moduły natywne, problemy HTTP, trasy i adresy etapów.

## Kto korzysta
Pełne testy repozytorium (`cd platforma && uv run pytest`), autorzy kontraktów.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `contracts_helpers.py` | wspólne ścieżki i wczytywanie schematów dla testów | danaco-official | tak |
| `test_app_registry.py` | schemat rejestru aplikacji i manifestu repozytorium | danaco-official | tak |
| `test_event_fixtures.py`, `test_event_registry.py`, `test_event_schemas.py` | koperta, rejestr typów i schematy zdarzeń | danaco-official | tak |
| `test_example_declarations.py`, `test_extension_schemas.py` | deklaracje i schematy rozszerzeń Premium | danaco-official | tak |
| `test_free_without_ai.py` | lista Free bez AI | danaco-official | tak |
| `test_native_modules.py` | lista modułów natywnych | danaco-official | tak |
| `test_problems.py`, `test_routes.py` | katalog problemów HTTP i trasy | danaco-official | tak |
| `test_shell_context.py` | kontekst powłoki `ShellContext` v1 | danaco-official | tak |
| `test_stage_urls.py` | adresy etapów (warianty poddomen i ścieżek) | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy test dopisuje się do wykazu.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
