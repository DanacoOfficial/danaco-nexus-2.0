<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           tests/e2e/one/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Testy E2E przeglądarki Nexus One

## Cel

Testy end-to-end zbudowanej binarki przeglądarki Nexus One (Playwright przez CDP) wraz z serwerem Sync
(`services/one-sync-server`) i podwójnym dostawcą OIDC (`nexus-oidc.mjs`).

## Wymagania

- zbudowana binarka przeglądarki (`apps/one-browser/scripts/build.sh`, wariant `linux_x64_dev`);
- Node 26 i pnpm; PostgreSQL w kontenerze (podman albo Docker, zmienne w `deploy/one/env.example`);
- zbudowany serwer Sync (`pnpm --filter @nexus/one-sync-server build`), którego katalog podajesz jako argument;
- dla testów z oknem: wyświetlacz (`DISPLAY`), na przykład `xvfb-run -a -s "-screen 0 1600x1000x24"`.

## Szybki start

```bash
cd tests/e2e/one && pnpm install
node sync-two-profiles.mjs "$DANACO_NEXUS_2_ONE_CHROME_BINARY" services/one-sync-server
```

## Test kontroli F5 (dwa profile, logowanie kontem Nexus)

Skrypt przygotowuje środowisko i sprawdza logowanie oraz synchronizację:

1. Uruchamia PostgreSQL (podman), dublet dostawcy OIDC Nexusa (`nexus-oidc.mjs`) i serwer Sync
   (`services/one-sync-server/dist/main.js`).
2. Profil A odmawia zgody u Nexusa; oba profile logują się przez `chrome://nexus-signin` (OIDC z PKCE) tą samą
   frazą synchronizacji.
3. Zakładka, hasło, ustawienie, otwarta karta i workspace z profilu A pojawiają się w profilu B.
4. Profil B startuje ponownie — Sync działa na zrotowanym tokenie odświeżania (0 ponownych użyć u dostawcy).
5. Wylogowanie profilu A unieważnia jego token u dostawcy.

`staging-signin.mjs <chrome> <plik kont testowych>` — ten sam przepływ na żywo w środowisku testowym Nexusa
(budowa bez `dcheck_always_on`: strona logowania Nexusa wywołuje DCHECK Blink w `linux_x64_dev`).

## Pozostałe testy E2E

Wszystkie testy przyjmują ścieżkę binarki jako pierwszy argument; usługi uruchamiają z katalogów `dist`.
Testy `assistant-panel`, `family-policy`, `extension-cws`, `sidebar-panel` i `cloud-backup` korzystają
z implementacji referencyjnych Nexus One (konto, chmura, proxy modeli) i logowania sprzed ADR-0050 — do przepisania
na API Nexusa 2.0 w kroku „Przepisanie testów E2E na przedsionek ekosystemu” .

| Test | Sprawdza | Dodatkowe argumenty |
|---|---|---|
| `newtab.mjs` | strona nowej karty, FCP w budżecie otwarcia nowej karty (poniżej 300 ms), wyszukiwanie | — |
| `workspaces.mjs` | zapisane grupy kart | — |
| `nexus-scheme.mjs` | alias `nexus://`: `nexus://version` i pełna strona `nexus://collections` | — |
| `assistant-panel.mjs` | panel asystenta z usługą `nexus-copilot` | `<katalog usługi konta>`, `<usługa asystenta>` |
| `assistant-local.mjs` | tryb lokalny asystenta (Ollama na pętli zwrotnej) | — |
| `search-choice.mjs` | ekran wyboru wyszukiwarki | — |
| `family-policy.mjs` | zasady profilu rodzinnego i etykieta na nowej karcie | `<katalog usługi konta>` |
| `extension-cws.mjs` | rozszerzenie MV3 z Chrome Web Store przez zasadę organizacji | `<katalog usługi konta>` |
| `native-side-panels.mjs` | panele zakładek i listy czytelniczej | — |
| `sidebar-panel.mjs` | panel Nexus: historia, chmura, notatki, kolekcje; pełne strony `nexus://cloud` i `nexus://collections` | `<katalog usługi konta>`, `<usługa chmury>` |
| `sidebar-shortcuts.mjs` | skróty Alt+Shift+S i Alt+Shift+K (okno na Xvfb, klawisze z xdotool, stan z histogramów `SidePanel.*`) | uruchamiać przez `xvfb-run -a -s "-screen 0 1600x1000x24"` |
| `cloud-backup.mjs` | zapis pobrań w chmurze, szyfrowana kopia profilu i przywracanie (zapis pobrań w chmurze i kopia zapasowa profilu) | `<katalog usługi konta>`, `<usługa chmury>` |
| `a11y-webui.mjs` | axe na stronach Nexus (w tym panel Nexus, Cloud, Collections) w motywie jasnym i ciemnym | — |
| `perf-metrics.mjs` | NF-1..NF-3 (zimny start, FCP nowej karty, pamięć 10 kart) | liczba prób |

Pakiet deb sprawdza `scripts/verify-linux-package.sh <pakiet .deb>` (instalacja w czystym kontenerze Debiana).

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
