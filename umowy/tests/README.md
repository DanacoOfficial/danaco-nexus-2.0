# umowy/tests

## Cel
Testy schematów i plików przykładowych z `umowy/contracts/`: rejestr aplikacji, zdarzenia, rozszerzenia Premium, kontekst powłoki, moduły natywne, problemy HTTP, trasy i adresy etapów.

## Kto korzysta
Pełne testy repozytorium (`cd platforma && uv run pytest`), autorzy kontraktów.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `contracts_helpers.py` | wspólne ścieżki i wczytywanie schematów dla testów | kroki planu platformy | tak |
| `test_app_registry.py` | schemat rejestru aplikacji i manifestu repozytorium | krok kontraktu rejestru aplikacji i adresów etapów | tak |
| `test_event_fixtures.py`, `test_event_registry.py`, `test_event_schemas.py` | koperta, rejestr typów i schematy zdarzeń | kroki szyny zdarzeń | tak |
| `test_example_declarations.py`, `test_extension_schemas.py` | deklaracje i schematy rozszerzeń Premium | kroki kontraktu rejestru aplikacji oraz kontraktu rozszerzeń Premium | tak |
| `test_free_without_ai.py` | lista Free bez AI | krok kontraktów wspólnych platformy | tak |
| `test_native_modules.py` | lista modułów natywnych | krok pakietów kontraktowych klientów natywnych | tak |
| `test_problems.py`, `test_routes.py` | katalog problemów HTTP i trasy | kroki planu platformy | tak |
| `test_shell_context.py` | kontekst powłoki `ShellContext` v1 | krok schematu kontekstu powłoki w planie systemu projektowego | tak |
| `test_stage_urls.py` | adresy etapów (warianty poddomen i ścieżek) | krok kontraktu rejestru aplikacji i adresów etapów | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy test dopisuje się do wykazu.
