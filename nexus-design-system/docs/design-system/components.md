# Komponenty

Jedno API wizualne w dwóch implementacjach. Źródło stylów: `packages/styles/src/*.css`.

| Komponent        | Lit (`@nexus/lit`)                                                              | React (`@nexus/react`)                                | Wzorzec dostępności                                                                       |
| ---------------- | ------------------------------------------------------------------------------- | ----------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| Przycisk         | `<nx-button variant size icon-only label type>`                                 | `<Button variant size iconOnly label type>`           | natywny `<button>`; `label` → `aria-label` dla ikon                                       |
| Pole tekstowe    | `<nx-text-field label hint error required name>`                                | `<TextField label hint error …input>`                 | `<label for>`, `aria-describedby` (podpowiedź, błąd), `aria-invalid`, błąd `role="alert"` |
| Przełącznik      | `<nx-switch checked label>`                                                     | `<Switch checked onChange label>`                     | `role="switch"`, `aria-checked`                                                           |
| Pole wyboru      | `<nx-checkbox checked label>`                                                   | `<Checkbox checked onChange label>`                   | `role="checkbox"`, `aria-checked`                                                         |
| Karta            | `<nx-card heading interactive>`                                                 | `<Card heading interactive>`                          | `<section>` z `<h3>`                                                                      |
| Dialog           | `<nx-dialog heading open>` + `show()`/`close()`                                 | `<Dialog heading open onClose actions>`               | natywny `<dialog>` modalny, `aria-labelledby`, Esc                                        |
| Menu             | `<nx-menu label>` + `<nx-menu-item value shortcut disabled danger>`, `openAt()` | `<Menu ref label items onSelect>`, `ref.openAt()`     | APG „menu”: strzałki, Home/End, Enter/Spacja, Esc/Tab, powrót fokusu                      |
| Karty            | `<nx-tabs label selected .tabs>` + sloty                                        | `<Tabs label tabs selected onChange>{id => …}</Tabs>` | APG „tabs”, aktywacja automatyczna, roving tabindex                                       |
| Powiadomienia    | `<nx-toast-region>` + `show(text, tone)`                                        | `<ToastProvider>` + `useToast().show()`               | `role="status"`, `aria-live="polite"`; błędy bez automatycznego znikania                  |
| Postęp           | `<nx-progress value max label>`, `<nx-spinner label>`                           | `<Progress>`, `<Spinner>`                             | `role="progressbar"`/`status`                                                             |
| Pusty stan       | `<nx-empty-state heading description>` + sloty `icon`, `actions`                | `<EmptyState heading description icon actions>`       | nagłówek `<h2>`                                                                           |
| Znacznik, awatar | `<nx-badge tone>`, `<nx-avatar name src size>`                                  | `<Badge>`, `<Avatar>`                                 | awatar `role="img"` z nazwą                                                               |
| Panel boczny     | `<nx-side-panel heading open width min-width max-width>`                        | `<SidePanel heading open width onResize onClose>`     | `<aside>`, uchwyt `role="separator"` ze strzałkami, zamknięty = `inert`                   |

## Weryfikacja

| Test              | Polecenie                                  | Co sprawdza                                                                           |
| ----------------- | ------------------------------------------ | ------------------------------------------------------------------------------------- |
| Jednostkowe Lit   | `pnpm --filter @nexus/lit test`            | zachowanie w Chromium (Vitest browser mode), pokrycie ≥ 95%                           |
| Jednostkowe React | `pnpm --filter @nexus/react test`          | jw.                                                                                   |
| Wizualne          | `pnpm --filter @nexus/gallery test:visual` | zrzuty referencyjne 4 motywów, parytet Lit = React piksel w piksel, axe (WCAG 2.2 AA) |
| Ruch              | `pnpm --filter @nexus/styles test`         | animacje tylko `transform`/`opacity`                                                  |
| Kontrast          | `pnpm --filter @nexus/tokens test`         | pary WCAG we wszystkich motywach                                                      |
