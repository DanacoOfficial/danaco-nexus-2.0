# Preferencje i polityki

| Element | Opis | Ścieżki |
|---|---|---|
| `PrefService` | magazyn preferencji z warstwami (zarządzane > rozszerzenia > użytkownik > domyślne) | `components/prefs/pref_service.cc` |
| Rejestracja preferencji | `RegisterProfilePrefs`/`RegisterLocalState` | `chrome/browser/prefs/browser_prefs.cc` |
| Usługa polityk | łączy dostawców (platforma, chmura, profil) | `components/policy/core/common/policy_service_impl.cc` |
| Definicje polityk | pliki YAML per polityka | `components/policy/resources/templates/policy_definitions/` |
| Mapowanie polityka → preferencja | lista handlerów | `chrome/browser/policy/configuration_policy_handler_list_factory.cc` |
| Polityki z plików na Linux | `/etc/chromium/policies/managed/*.json` | `components/policy/core/common/config_dir_policy_loader.cc` |

## Nexus

- Własne preferencje: prefiks `nexus.` (np. `nexus.sidebar.width`, `nexus.assistant.provider`, `nexus.profile.kind`),
  rejestrowane w `src/nexus/browser/nexus_prefs.cc` wywoływanym z `browser_prefs.cc` (łatka jednowierszowa).
- Własne polityki (profil biznesowy): `NexusAssistantEnabled`, `NexusAssistantAllowedProviders`, `NexusCloudEnabled`,
  `NexusCloudDownloadTarget` — pliki YAML w `nexus/policy/definitions/` kopiowane do `policy_definitions/Nexus/`.
- Na Linux katalog polityk: `/etc/nexus-one/policies/managed` (łatka ścieżki w `chrome/common/chrome_paths.cc`).
