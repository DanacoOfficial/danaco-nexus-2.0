<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0003-no-electron.md -->
<!-- Responsibility:   Documents 0003-no-electron.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0003: Electron nie jest używany

- Status: przyjęta
- Data: 2026-09-29

## Kontekst i problem

Wymaganie brzmi „Electron tylko jeśli potrzebny”. Sprawdzono, czy którakolwiek funkcja ekosystemu wymaga Electron.

## Analiza funkcji

| Funkcja | Realizacja bez Electron |
|---|---|
| Rama przeglądarki, karty, sidebar | Views w Chromium (ADR-0002) |
| Strony wewnętrzne | WebUI w Chromium |
| Panel asystenta AI | WebUI w side panelu (`SidePanelEntry`) + Mojo |
| Panel Cloud, zapis pobrań do chmury | WebUI + `DownloadManager` w C++ |
| Updater | `//chrome/updater` (ADR-0007) |
| Portale webowe | React w przeglądarce użytkownika — nie wymagają powłoki desktopowej |
| Aplikacja desktopowa poza przeglądarką | nie jest wymagana przez żaden punkt zlecenia |

## Wynik decyzji

Electron nie jest używany. Każda funkcja jest realizowana w Chromium albo jako aplikacja webowa.

### Konsekwencje pozytywne

- Jeden silnik (a nie drugi Chromium w Electron) — brak podwójnych aktualizacji bezpieczeństwa.
- Mniejszy rozmiar instalatora i zużycie pamięci.

### Konsekwencje negatywne

- Brak osobnej aplikacji desktopowej Cloud/Copilot działającej bez przeglądarki; te funkcje są dostępne w
  przeglądarce i w portalach webowych (możliwa instalacja jako PWA).

## Porównanie wariantów

| Kryterium | Bez Electron | Z Electron dla paneli |
|---|---|---|
| Liczba silników do łatania | 1 | 2 |
| Pamięć (panel otwarty) | + renderer WebUI | + cały proces Electron |
| Integracja z kartą i treścią strony | bezpośrednia (Mojo) | przez IPC między aplikacjami |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
