<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/one/research/prefs-and-policy.md -->
<!-- Responsibility:   Documents prefs-and-policy.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Preferencje i polityki

| Element | Opis | Ścieżki |
|---|---|---|
| `PrefService` | magazyn preferencji z warstwami (zarządzane > rozszerzenia > użytkownik > domyślne) | `components/prefs/pref_service.cc` |
| Rejestracja preferencji | `RegisterProfilePrefs`/`RegisterLocalState` | `chrome/browser/prefs/browser_prefs.cc` |
| Usługa polityk | łączy dostawców (platforma, chmura, profil) | `components/policy/core/common/policy_service_impl.cc` |
| Definicje polityk | pliki YAML per polityka | `components/policy/resources/templates/policy_definitions/` |
| Mapowanie polityka — preferencja | lista handlerów | `chrome/browser/policy/configuration_policy_handler_list_factory.cc` |
| Polityki z plików na Linux | `/etc/chromium/policies/managed/*.json` | `components/policy/core/common/config_dir_policy_loader.cc` |

## Nexus

- Własne preferencje: prefiks `nexus.` (na przykład `nexus.sidebar.width`, `nexus.assistant.provider`, `nexus.profile.kind`),
  rejestrowane w `src/nexus/browser/nexus_prefs.cc` wywoływanym z `browser_prefs.cc` (łatka jednowierszowa).
- Własne polityki (profil biznesowy): `NexusAssistantEnabled`, `NexusAssistantAllowedProviders`, `NexusCloudEnabled`,
  `NexusCloudDownloadTarget` — pliki YAML w `nexus/policy/definitions/` kopiowane do `policy_definitions/Nexus/`.
- Na Linux katalog polityk: `/etc/nexus-one/policies/managed` (łatka ścieżki w `chrome/common/chrome_paths.cc`).

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
