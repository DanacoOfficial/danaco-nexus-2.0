<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/one/research/updater.md -->
<!-- Responsibility:   Documents updater.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Updater

| Element | Opis | Ścieżki |
|---|---|---|
| `//chrome/updater` | wieloplatformowy klient Omaha 4 (Windows, macOS, Linux) — usługa systemowa/użytkownika | `chrome/updater/`, `chrome/updater/update_service_impl.cc` |
| Branding updatera | nazwy, identyfikatory aplikacji, `update_check_url`, GUID-y COM | `chrome/updater/branding.gni`, `chrome/updater/apply_updater_branding.gni` |
| Linux | punkt wejścia i integracja z systemd | `chrome/updater/linux/main.cc`, `chrome/updater/linux/systemd_util.cc` |
| Protokół | `update_client`: serializacja JSON Omaha 4, CUP (podpis odpowiedzi ECDSA), pobieranie, różnice | `components/update_client/update_client.cc`, `components/update_client/protocol_serializer_json.cc` |
| Aktualizacje różnicowe | zucchini (generowanie i nakładanie łatek binarnych) | `components/zucchini/` |
| Włączenie w przeglądarce | `enable_updater = is_chrome_branded && target_os != "android"` | `chrome/browser/buildflags.gni` |

## Wnioski dla Nexus

- `branding.gni` ma gałąź `else` (Chromium) z adresem `update_check_url = "https://omaha-qa.sandbox.google.com/service/update2/json"`
  — łatka zastępuje ją importem `//nexus/updater/branding_nexus.gni` (nazwy Nexus, nowe GUID-y, adres serwera Nexus).
- `enable_updater` jest powiązany z `is_chrome_branded` — łatka dodaje `|| is_nexus_branded` (nowa flaga w `//nexus/build/config/nexus.gni`).
- Serwer (Go, `nexus-infra/update-server`) implementuje `/service/update2/json` według `protocol_serializer_json.cc`
  i CUP-ECDSA (`components/client_update_protocol/`).
- Linux: pakiety deb/rpm z `chrome/installer/linux/` (`debian/build.py`, `rpm/build.py`, szablony w `common/`) z brandingiem Nexus;
  repozytoria APT/RPM obsługuje system pakietów, a nie updater.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
