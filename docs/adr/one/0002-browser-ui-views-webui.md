<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0002-browser-ui-views-webui.md -->
<!-- Responsibility:   Documents 0002-browser-ui-views-webui.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0002: Interfejs przeglądarki — rama w Views (C++), strony wewnętrzne w WebUI (TypeScript + Lit + Mojo)

- Status: przyjęta
- Data: 2026-09-29

## Kontekst i problem

Przeglądarka ma natywną ramę (pasek kart, omnibox, sidebar, menu) oraz strony wewnętrzne (New Tab, Settings,
History, Bookmarks, Downloads, Passwords, Collections, Workspaces, Copilot, Cloud). Trzeba wybrać technologię
dla obu warstw i sposób komunikacji stron z przeglądarką.

## Czynniki decyzji

- wydajność ramy (zimny start < 2 s, nowa karta < 300 ms),
- dostępność (drzewo dostępności systemu dla ramy, ARIA dla stron),
- bezpieczeństwo (strony wewnętrzne mają uprawnienia — muszą mieć ścisłe CSP i typowane IPC),
- zgodność z mechanizmami Chromium (lokalizacja GRIT, motywy, polityki),
- wspólne tokeny z Nexus Design System.

## Rozważone warianty

1. Views (C++) dla ramy + WebUI (TypeScript, Lit, Mojo) dla stron — konwencja samego Chromium.
2. Rama w WebUI (cały interfejs jako strona, wzorzec Vivaldi/Arc).
3. WebUI w React zamiast Lit.

## Wynik decyzji

Wariant „Views dla ramy i WebUI dla stron”.

- Rama: Views, rozszerzana przez klasy w `src/nexus/browser/ui/views/` i minimalne łatki w
  `chrome/browser/ui/views/frame/`, `chrome/browser/ui/views/side_panel/`.
- Strony: `nexus://` jako alias schematu `chrome://` (rejestracja w `chrome/common/webui_url_constants.cc`
  i `content/public/common/url_constants`), kontrolery `WebUIController`/`MojoWebUIController`, interfejsy
  `.mojom` w `src/nexus/browser/ui/webui/<strona>/`, komponenty Lit budowane `build_webui()` z `//ui/webui/resources/tools`.
- Style: CSS custom properties generowane z tokenów Nexus Design System do `ui/webui/resources/nexus/tokens.css`.

### Konsekwencje pozytywne

- Brak dodatkowego procesu renderera dla ramy — koszt pamięci jak w Chromium.
- Mojo daje typowane, sprawdzane przez system IPC wywołania z listą dozwolonych interfejsów per strona.
- Lit jest już w drzewie (`third_party/lit`) — brak nowej zależności.

### Konsekwencje negatywne

- Dwie technologie komponentów (Lit w przeglądarce, React w portalach) — łagodzone wspólnymi tokenami i tym samym API wizualnym.

## Porównanie wariantów

| Kryterium | Views + WebUI/Lit | Rama w WebUI | WebUI w React |
|---|---|---|---|
| Pamięć ramy | natywna | + renderer ramy (~40–80 MB) | natywna |
| Czas startu | jak Chromium | dłuższy (ładowanie strony ramy) | jak Chromium |
| Zgodność z `build_webui` i GRIT | pełna | częściowa | wymaga własnego bundlera |
| Nowe zależności | brak | brak | React w drzewie Chromium (licencje, rozmiar, CSP) |
| Dostępność systemowa ramy | natywna | przez drzewo AX renderera | natywna |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
