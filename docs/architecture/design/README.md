<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/design/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Design: system wyglądu Nexusa

System wyglądu: tokeny, komponenty React i Lit, powłoka nawigacji, ikony, kroje pisma i znaki marki, wspólne dla wszystkich aplikacji Nexus 2.0.

## Układ w repozytorium

| Ścieżka | Rola |
|---|---|
| `packages/design-tokens/` | tokeny wizualne (DTCG 2025), motywy light, dark, amoled; wyjścia CSS, JS, JSON i Chromium |
| `packages/design-styles/` | style komponentów generowane z tokenów |
| `packages/design-tailwind/` | preset Tailwind CSS 4 mapujący tokeny `--nx-*` |
| `packages/design-fonts/` | kroje Inter, Figtree i Cascadia Code (WOFF2) |
| `packages/design-icons/` | ikony SVG (siatka 24) z modułami React i Lit |
| `packages/design-react/` | komponenty React i formularze uwierzytelniania |
| `packages/design-lit/` | elementy `nx-*` w Lit |
| `packages/design-shell/` | powłoka nawigacji (`<NexusShell>`, `<nexus-shell>`) |
| `packages/design-brand/` | znaki marki: geometria, generator zasobów, manifest |
| `apps/design-docs/` | dokumentacja Storybook (komponenty i strony wytycznych) |
| `apps/design-gallery/` | galeria stron przykładowych i testy przeglądarkowe (Playwright) |
| `tools/design-codemods/` | skrypty migracji aplikacji na tokeny `@nexus/design-tokens` |
| `tools/design-config/` | wspólna konfiguracja TypeScript, ESLint, Prettier i Vitest dla elementu |
| `contracts/schemas/design/` | schematy `ShellContext` v1, rozszerzeń Premium i katalog problemów RFC 9457 |
| `contracts/fixtures/design/shell-context/` | pliki wzorcowe kontekstu powłoki (`valid/`, `invalid/`) |
| `tests/integration/design/` | testy przekrojowe powłoki: kontrakt i granice |
| `deploy/design/` | skrypt budowy artefaktów elementu |

Pakiety mają nazwy npm `@nexus/design-*`; aplikacje i narzędzia: `@nexus/design-docs`, `@nexus/design-gallery`, `@nexus/design-codemods`.

## Zależności

`design-tokens` → `design-styles`, `design-tailwind` → `design-react`, `design-lit` → `design-shell`; `design-icons` i `design-fonts` są używane przez komponenty i aplikacje; `design-brand` jest niezależny. Aplikacje `design-docs` i `design-gallery` korzystają ze wszystkich pakietów.

## Zasady

- pliki źródłowe do 400 wierszy, funkcje do 60 wierszy, złożoność do 10 (reguły w `tools/design-config/eslint.rules.mjs`);
- próg pokrycia testów jednostkowych: 90% (`tools/design-config/vitest.config.ts`);
- teksty widoczne dla użytkownika powłoki leżą w `packages/design-shell/src/messages/pl.ts`;
- wartości tokenów pochodzą wyłącznie z `packages/design-tokens/tokens/`.

## Wymagania i polecenia

Node.js 26, pnpm 12. Polecenia opisuje runbook `docs/runbooks/design/build-and-test.md`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
