# nexus-design/packages

## Cel
Biblioteki repozytorium.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `design-tokens/` | pakiet `@nexus/design-tokens` (tokeny DTCG, generator wyjść, test kontrastu) | kroki `design.01`, `design.02` | tak |
| `design-tailwind/` | pakiet `@nexus/design-tailwind` (preset Tailwind CSS 4 mapujący tokeny `--nx-*`) | krok `design.04` | tak |
| `fonts/` | pakiet `@nexus/design-fonts` (kroje woff2, `fonts.css`) | krok `design.05` | tak |
| `styles/` | pakiet `@nexus/design-styles` (CSS komponentów na tokenach `--nx-*`) | krok `design.06` | tak |
| `react/` | pakiet `@nexus/design-react` (komponenty React 19) | krok `design.06` | tak |
| `lit/` | pakiet `@nexus/design-lit` (elementy `nx-*` na Lit 3, wariant `webui` dla Chromium) | krok `design.07` | tak |
| `icons/` | pakiet `@nexus/design-icons` (ikony SVG, sprite, komponenty React i Lit) | krok `design.05` | tak |
| `shell/` | pakiet `@nexus/design-shell` (powłoka nawigacji: źródło danych, motyw, React i Lit, banery planu, punkty rozszerzeń) | krok `design.10` | tak |
| `design-brand/` | pakiet `@nexus/design-brand` (znaki, generator zasobów, manifest) | krok `design.09` | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
