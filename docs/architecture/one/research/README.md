<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/one/research/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Research Chromium 154.0.8037.57

Dokumenty opisują podsystemy Chromium, które nakładka Nexus One zmienia albo z których korzysta.
Każda ścieżka w tabelach została sprawdzona w drzewie `chromium/src` przypiętej wersji
(tag `154.0.8037.57`, commit `73c14f6228d7`) — test `scripts/verify-research-paths.sh` w tym repozytorium
sprawdza je ponownie po zmianie wersji.

| Dokument | Zakres |
|---|---|
| [multiprocess-architecture.md](multiprocess-architecture.md) | procesy przeglądarki, renderera, GPU, sieci, narzędzi; Mojo |
| [rendering-pipeline.md](rendering-pipeline.md) | Blink — cc — Viz |
| [profiles.md](profiles.md) | profile, `BrowserContext`, usługi per profil |
| [extensions.md](extensions.md) | system rozszerzeń, MV3, instalacja z Chrome Web Store |
| [sync.md](sync.md) | silnik synchronizacji i protokół serwera |
| [prefs-and-policy.md](prefs-and-policy.md) | preferencje i polityki zarządzane |
| [updater.md](updater.md) | `//chrome/updater`, `update_client`, zucchini |
| [sandbox.md](sandbox.md) | sandbox na Windows, macOS, Linux |
| [site-isolation.md](site-isolation.md) | model bezpieczeństwa: Site Isolation, ORB, polityka bezpieczeństwa procesów potomnych |
| [build-system.md](build-system.md) | GN, Ninja, siso, toolchainy |
| [environment.md](environment.md) | host budowy (rozpoznanie wstępne przed pracą) |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
