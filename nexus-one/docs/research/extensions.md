# System rozszerzeń

| Element | Opis | Ścieżki |
|---|---|---|
| Rejestr rozszerzeń profilu | zbiory: włączone, wyłączone, zablokowane | `extensions/browser/extension_registry.cc` |
| Instalacja CRX | weryfikacja podpisu CRX3, rozpakowanie w procesie utility, instalacja | `extensions/browser/crx_installer.cc` |
| Instalacja ze sklepu | `webstorePrivate` API i instalator sklepu | `extensions/browser/webstore_installer.cc` |
| MV3: service worker w tle | kolejka zadań do workera rozszerzenia | `extensions/browser/service_worker/service_worker_task_queue.cc`, `extensions/common/manifest_handlers/background_info.cc` |
| Aktualizacje rozszerzeń | `ExtensionUpdater` → `update_client` (Omaha) na adres z manifestu (`update_url`) lub CWS | `chrome/browser/extensions/updater/` |

## Zgodność z Chrome Web Store

- Strona `chromewebstore.google.com` wywołuje `chrome.webstorePrivate` — API jest dostępne w Chromium bez kluczy Google.
- Rozszerzenia z CWS aktualizują się z `https://clients2.google.com/service/update2/crx` (ADR-0008).
- Nexus nie zmienia API rozszerzeń; test E2E (faza budowy przeglądarki na platformy) instaluje rozszerzenie MV3 i wywołuje jego service worker.

## Zarządzanie per profil

`ExtensionRegistry` i `ExtensionPrefs` są usługami profilu — rozszerzenia profilu biznesowego i prywatnego są
rozdzielone bez zmian w kodzie. Polityki `ExtensionInstallForcelist`/`ExtensionInstallBlocklist` działają per profil
w profilu biznesowym.
