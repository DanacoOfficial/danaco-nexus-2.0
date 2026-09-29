# Postęp realizacji

Ostatnia aktualizacja: 2026-09-29 (nowy znak ADR-0019, budowa linux_x64_dev ukończona).

| Faza | Stan | Uwagi |
|---|---|---|
| F0 Środowisko | ukończona | `docs/research/environment.md`; Chromium 154.0.8037.57 przypięty; podman zainstalowany |
| F1 Research Chromium | ukończona | 10 dokumentów w `docs/research/`; bramka `scripts/verify-research-paths.sh`: 98 ścieżek, 0 brakujących |
| F2 Architektura | ukończona | PRD, TAD (C4), model danych, kontrakty, 6 sekwencji; ADR 0001–0014; bramka `scripts/verify-mermaid.sh`: 17 diagramów, 0 błędów |
| F3 Design system | ukończona | tokeny W3C + 4 motywy; nowy znak w rodzinie Danaco Nexus (ADR-0019, zastępuje 0015), 66 assetów; 16 komponentów Lit+React; 108 testów jedn. (pokrycie ≥ 99% gałęzi), 16 testów Playwright (36 zrzutów, parytet Lit=React, axe); Storybook |
| F4 Account | nie rozpoczęta | |
| F5 Sync | nie rozpoczęta | |
| F6 Cloud | nie rozpoczęta | |
| F7 Assistant | nie rozpoczęta | |
| F8 Rdzeń przeglądarki | w toku | drzewo zsynchronizowane; budowa `linux_x64_dev` OK; smoke headless `--dump-dom` OK; `--version` = „Chromium 154.0.8037.57” — branding nakładki jeszcze niewłączony |
| F9 WebUI | nie rozpoczęta | |
| F10 Bezpieczeństwo | nie rozpoczęta | |
| F11 Wydajność | nie rozpoczęta | |
| F12 CI/CD | nie rozpoczęta | |
| F13 Dokumentacja | nie rozpoczęta | |
| F14 Walidacja | nie rozpoczęta | |

## Procesy w tle

| Proces | Log | Uruchomienie |
|---|---|---|
| — | — | — |

## Następny krok

1. F8: uruchomienie zbudowanego `chrome` (headless, smoke), podmiana ikon nakładki na assety `@nexus/brand`
   (ADR-0019) i budowa przyrostowa.
2. F4 Nexus Account (NestJS 12, ADR-0018) — równolegle z budowami Chromium.
