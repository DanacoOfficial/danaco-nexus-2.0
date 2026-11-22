<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/banner-dark.png">
  <img src=".github/assets/banner.png" alt="Danaco Nexus 2.0" width="100%">
</picture>
</p>

> **About.** Danaco Nexus 2.0: main repository of the project — Nexus 2.0 applications, platform, contracts, end-to-end tests and documentation. Part of [Danaco Official](https://github.com/DanacoOfficial), owned by Danaco Holding Group sp. z o.o. The documentation below is written in Polish.

# danaco-nexus-2.0 — repozytorium Nexus 2.0

Jedyne repozytorium GitHub projektu Nexus 2.0 (`DanacoGroup/danaco-nexus-2.0`). Na serwerze: `/danaco-nexus/danaco-projects/danaco-nexus-2.0/repositories/danaco-nexus-2.0`.

| Katalog | Zawartość |
|---|---|
| `nexus-home/`, `nexus-ai/`, `nexus-chat/`, `nexus-cloud/`, `nexus-design/`, `nexus-one/` | kod aplikacji; katalogi `nexus-brand/`, `nexus-calendar/`, `nexus-contacts/`, `nexus-desktop/`, `nexus-mail/`, `nexus-mobile/`, `nexus-password/`, `nexus-photos/`, `nexus-search/`, `nexus-wallet/` zawierają na razie tylko opis |
| `platforma/` | platforma: serwer, usługi, Caddy, jednostki, kontrole, migracje |
| `umowy/` | kontrakty API i zdarzeń oraz pakiety kontraktowe Python i TypeScript |
| `testy-e2e/` | testy przekrojowe |
| `dokumentacja/` | architektura, plany wykonawcze, rozwiązania przekrojowe |
| `wydania/` | potok wydań `nexus-releases` (kontrola jakości, artefakty, rejestr), szablon repozytorium, zestawienie stanu budowy (`budowa/`) |
| `tools/` | hooki gita repozytorium |
| `.gitignore`, `.gitleaksignore` | wyniki budowy i sekrety lokalne poza gitem; odciski gitleaks danych testowych |

Testy platformy, umów i wydań: `UV_PROJECT_ENVIRONMENT=$TMPDIR/venv-platforma uv run pytest` w katalogu `platforma` (konfiguracja obejmuje `../wydania` i `../umowy`).
