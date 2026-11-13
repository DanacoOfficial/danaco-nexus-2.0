# nexus-ai/packages/builder/ui

## Cel
Pakiet `@nexus/builder-ui`: wejście modułu builder w interfejsie Nexus AI (adres API, rejestracja modułu).

## Kto korzysta
Interfejs Nexus AI, testy Vitest.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `package.json, tsconfig.json, tsconfig.build.json` | opis pakietu i kompilacja | krok „Repozytorium nexus-builder” planu builder | tak |
| `src/` | kod i testy pakietu | krok „Repozytorium nexus-builder” planu builder | tak |
| `vitest.config.ts` | zakres testów vitest w pakiecie (`src/**/*.test.ts`) | porządki nexus-ai 07.10.2026 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
