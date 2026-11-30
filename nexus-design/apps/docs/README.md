<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-design/apps/docs

## Cel
Dokumentacja Nexus Design w Storybook 10: historie komponentów `@nexus/design-react` i `@nexus/design-lit`, strony zasad systemu projektowego, przełącznik motywów jasny, ciemny i AMOLED.

## Kto korzysta
Projektanci i programiści aplikacji Nexus, agenci budowy Nexus 2.0, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `.storybook/` | konfiguracja Storybook (`main.ts`, `preview.tsx`, `preview.css`) | danaco-official | tak |
| `stories/` | historie komponentów (`*.stories.tsx`) oraz pomocnicze widoki `lit-view.tsx` i `token-swatches.tsx` | danaco-official | tak |
| `zasady/` | strony zasad w formacie MDX: system projektowy, ruch, znak (z dokumentów marki Nexus AI), tokeny i powłoka | danaco-official | tak |
| `package.json`, `tsconfig.json` | konfiguracja | danaco-official | tak |
| `dist/` | wynik budowy Storybook | `pnpm build` | nie |

## Sprzątanie
`dist/` jest ignorowany przez git i odtwarzany przy budowie.

## Uruchomienie
`pnpm --filter @nexus/docs dev` (port 13106) albo `pnpm --filter @nexus/docs build`. Historie Lit są wyświetlane w Storybook dla React jako widoki szablonów `lit`, dzięki czemu obie biblioteki mają jedną kompilację i jeden przełącznik motywu.
