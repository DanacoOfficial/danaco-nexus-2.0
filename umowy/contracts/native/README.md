# umowy/contracts/native

## Cel
Kontrakt podpisanej listy modułów natywnych `GET /api/home/v1/native/modules` (dokument klientów mobilnych i desktop, rozdział „Lista modułów i paczki modułów”).

## Kto korzysta
Nexus Home (wydawanie listy), aplikacje Nexus Desktop i Nexus Mobile, test `umowy/tests/test_native_modules.py`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `native-modules.schema.json` | schemat ładunku listy modułów | krok pakietów kontraktowych klientów natywnych | tak |
| `native-modules.example.json` | przykładowy ładunek (aplikacja Free i usługa Premium) | krok pakietów kontraktowych klientów natywnych | tak |

## Sprzątanie
Zawartość zarządzana przez git.
