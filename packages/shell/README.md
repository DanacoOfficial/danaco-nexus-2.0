# @nexus/design-shell

## Cel
Powłoka nawigacji Nexusa: pasek górny wspólny dla Nexus Home i każdej aplikacji, w React (`<NexusShell>`) i w Lit (`<nexus-shell>`), ze wspólną logiką w `core`. Zawiera też stosowanie motywu (`theme`), banery planu, slot punktów rozszerzeń Premium i panel wyników działania. Kontrakt według architektury design, rozdz. 2.4.2–2.4.4 i 2.5.

## Kto korzysta
Każda aplikacja przeglądarkowa Nexusa z powłoką (przez podścieżki `/react` albo `/element`), `@nexus/preferences-client` (import `/theme`), galeria repozytorium.

## Użycie
```tsx
import { createShellDataSource } from "@nexus/design-shell/core";
import { NexusShell } from "@nexus/design-shell/react";

<NexusShell currentApp="mail" dataSource={createShellDataSource({ currentApp: "mail" })} />;
```
- Źródło danych pobiera `GET /api/<id>/v1/shell/context` z własnego pochodzenia; powłoka nie widzi tokenów.
- Skrypt `@nexus/design-shell/theme-boot.js` dołącza się jako zewnętrzny plik przed pierwszym malowaniem.
- Teksty widoczne dla użytkownika leżą wyłącznie w `src/messages/pl.ts`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `src/core/` | źródło danych, pamięć podręczna, problemy RFC 9457, widok paska, widoczność punktów, lejek zaślepki, wykonanie działań, strumień wyników | krok `design.10` | tak |
| `src/theme/` | `applyTheme`, `resolveTheme`, `applyReducedMotion`, nasłuch motywu systemu | krok `design.10` | tak |
| `src/theme-boot.js` | skrypt motywu przed pierwszym malowaniem (kopiowany do `dist/`) | krok `design.10` | tak |
| `src/messages/pl.ts` | słownik tekstów powłoki | krok `design.10` | tak |
| `src/react/` | `NexusShell`, banery, `ExtensionSlot`, `ExtensionResultPanel` | krok `design.10` | tak |
| `src/element/` | `<nexus-shell>` i elementy `nx-*` powłoki | krok `design.10` | tak |
| `scripts/` | kopiowanie skryptu motywu, kontrola rozmiaru CSS tokenów | krok `design.10` | tak |
| `.size-limit.json` | progi rozmiaru z rozdz. 2.8 (`pnpm size`) | krok `design.10` | tak |
| `tests/` | testy jednostkowe (Vitest, happy-dom) | krok `design.10` | tak |

## Sprzątanie
`dist/` powstaje z `pnpm build` i nie trafia do repozytorium.
