# nexus-design/packages

## Cel
Biblioteki repozytorium.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `design-tokens/` | pakiet `@nexus/design-tokens` (tokeny DTCG, generator wyjść, test kontrastu) | kroki „Repozytorium nexus-design/kod z szablonu” i „@nexus/design-tokens” | tak |
| `design-tailwind/` | pakiet `@nexus/design-tailwind` (preset Tailwind CSS 4 mapujący tokeny `--nx-*`) | krok „preset CSS Tailwind 4” | tak |
| `fonts/` | pakiet `@nexus/design-fonts` (kroje woff2, `fonts.css`) | krok „@nexus/design-fonts, @nexus/design-icons” | tak |
| `styles/` | pakiet `@nexus/design-styles` (CSS komponentów na tokenach `--nx-*`) | krok „@nexus/design-styles + @nexus/design-react” | tak |
| `react/` | pakiet `@nexus/design-react` (komponenty React 19) | krok „@nexus/design-styles + @nexus/design-react” | tak |
| `lit/` | pakiet `@nexus/design-lit` (elementy `nx-*` na Lit 3, wariant `webui` dla Chromium) | krok „@nexus/design-lit” | tak |
| `icons/` | pakiet `@nexus/design-icons` (ikony SVG, sprite, komponenty React i Lit) | krok „@nexus/design-fonts, @nexus/design-icons” | tak |
| `shell/` | pakiet `@nexus/design-shell` (powłoka nawigacji: źródło danych, motyw, React i Lit, banery planu, punkty rozszerzeń) | krok „@nexus/design-shell” | tak |
| `design-brand/` | pakiet `@nexus/design-brand` (znaki, generator zasobów, manifest) | krok „@nexus/design-brand” | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
