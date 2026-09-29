# Nexus Design System

Tokeny, komponenty, motywy, ruch i branding ekosystemu Nexus One — wspólne dla przeglądarki (WebUI w Lit,
kolory ramy w C++) i portali webowych (React).

| Pakiet                              | Zawartość                                                                |
| ----------------------------------- | ------------------------------------------------------------------------ |
| `packages/tokens` (`@nexus/tokens`) | źródła tokenów W3C, budowa do CSS, TS i zasobów Chromium, test kontrastu |
| `packages/lit` (`@nexus/lit`)       | komponenty Web Components (Lit) dla WebUI                                |
| `packages/react` (`@nexus/react`)   | komponenty React dla portali — to samo API wizualne                      |
| `packages/brand` (`@nexus/brand`)   | logo, sygnet, ikony aplikacji i assety sklepów generowane z SVG          |

## Wymagania

Node.js ≥ 24, pnpm 12.

## Polecenia

```bash
pnpm install
pnpm build        # wszystkie pakiety
pnpm test         # testy z progiem pokrycia 95% (linie, gałęzie, funkcje)
pnpm lint         # ESLint + Prettier
pnpm typecheck
```

## Motywy

`light` (domyślny), `dark`, `amoled` (czysta czerń dla ekranów OLED), `midnight` (granat o obniżonym
niebieskim świetle w tle). Wybór: atrybut `data-theme` na `<html>`; bez atrybutu motyw wynika z
`prefers-color-scheme`. Każda para tekst/tło z `packages/tokens/src/contrast-pairs.ts` jest sprawdzana testem
WCAG 2.2 AA we wszystkich motywach.

Dokumentacja zasad: [`docs/`](docs/).
