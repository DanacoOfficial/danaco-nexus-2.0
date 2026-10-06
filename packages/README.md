# nexus-design/packages

## Cel
Biblioteki repozytorium.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `design-tokens/` | pakiet `@nexus/design-tokens` (tokeny DTCG, generator wyjść, test kontrastu) | kroki `design.01`, `design.02` | tak |
| `design-tailwind/` | pakiet `@nexus/design-tailwind` (preset Tailwind CSS 4 mapujący tokeny `--nx-*`) | krok `design.04` | tak |
| `fonts/` | pakiet `@nexus/design-fonts` (kroje woff2, `fonts.css`) | krok `design.05` | tak |
| `icons/` | pakiet `@nexus/design-icons` (ikony SVG, sprite, komponenty React i Lit) | krok `design.05` | tak |
| `design-brand/` | pakiet `@nexus/design-brand` (znaki, generator zasobów, manifest) | krok `design.09` | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
