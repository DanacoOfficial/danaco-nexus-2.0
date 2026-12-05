<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/one/research/site-isolation.md -->
<!-- Responsibility:   Documents site-isolation.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Model bezpieczeństwa: Site Isolation

| Element | Opis | Ścieżki |
|---|---|---|
| `SiteInstance` | przypisanie dokumentu do procesu według „site” (schemat + eTLD+1) | `content/browser/site_instance_impl.cc` |
| Polityka uprawnień procesów | co proces może żądać (origin, pliki, schematy WebUI) | `content/browser/security/cpsp/child_process_security_policy_impl.cc` |
| Blokowanie odpowiedzi cross-origin | ORB (następca CORB) w usłudze sieciowej | `services/network/orb/orb_impl.cc` |
| Funkcje i flagi | `kSitePerProcess` i pokrewne | `content/public/common/content_features.cc` |
| Testy | scenariusze izolacji | `content/browser/site_per_process_browsertest.cc` |

## Wnioski dla Nexus

- Strony `nexus://` otrzymują uprawnienia WebUI (`BINDINGS_POLICY_MOJO_WEB_UI`) tylko we własnym procesie;
  `ChildProcessSecurityPolicy` nie pozwala zwykłej stronie nawigować do `nexus://` z uprawnieniami.
- Treść strony dla asystenta pobierana jest z procesu przeglądarki (izolowany świat skryptu) — WebUI asystenta nie dostaje
  dostępu do procesu strony.
- Nexus nie wyłącza Site Isolation na żadnej platformie desktopowej.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
