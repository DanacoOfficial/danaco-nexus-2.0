# @nexus/design-shell

## Cel
Powłoka nawigacji Nexusa: pasek górny wspólny dla Nexus Home i każdej aplikacji, w React (`<NexusShell>`) i w Lit (`<nexus-shell>`), ze wspólną logiką w `core`. Zawiera też stosowanie motywu (`theme`), banery planu, slot punktów rozszerzeń Premium i panel wyników działania. Kontrakt według architektury design, rozdziałów „Powłoka nawigacji — kontrakt”, „Punkt rozszerzenia Agenta Nexus w pasku powłoki”, „Zachowanie offline i przy błędzie” oraz „Model danych”.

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
| `src/core/` | źródło danych, pamięć podręczna, problemy RFC 9457, widok paska, widoczność punktów, lejek zaślepki, wykonanie działań, strumień wyników | krok „@nexus/design-shell” | tak |
| `src/theme/` | `applyTheme`, `resolveTheme`, `applyReducedMotion`, nasłuch motywu systemu | krok „@nexus/design-shell” | tak |
| `src/theme-boot.js` | skrypt motywu przed pierwszym malowaniem (kopiowany do `dist/`) | krok „@nexus/design-shell” | tak |
| `src/messages/pl.ts` | słownik tekstów powłoki | krok „@nexus/design-shell” | tak |
| `src/react/` | `NexusShell`, banery, `ExtensionSlot`, `ExtensionResultPanel` | krok „@nexus/design-shell” | tak |
| `src/element/` | `<nexus-shell>` i elementy `nx-*` powłoki | krok „@nexus/design-shell” | tak |
| `scripts/` | kopiowanie skryptu motywu, kontrola rozmiaru CSS tokenów | krok „@nexus/design-shell” | tak |
| `.size-limit.json` | progi rozmiaru z rozdziału „Bezpieczeństwo i limity” architektury design (`pnpm size`) | krok „@nexus/design-shell” | tak |
| `tests/` | testy jednostkowe (Vitest, happy-dom) | krok „@nexus/design-shell” | tak |

## Sprzątanie
`dist/` powstaje z `pnpm build` i nie trafia do repozytorium.
