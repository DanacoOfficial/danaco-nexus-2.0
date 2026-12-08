<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0008-extensions-mv3-cws.md -->
<!-- Responsibility:   Documents 0008-extensions-mv3-cws.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0008: Rozszerzenia — Manifest wersji 3 i instalacja z Chrome Web Store

- Status: przyjęta
- Data: 2026-09-29

## Wynik decyzji

- System rozszerzeń Chromium (`extensions/`, `chrome/browser/extensions/`) bez zmian funkcjonalnych.
- Chrome Web Store: instalacja przez stronę sklepu działa w Chromium bez kluczy Google API
  (`webstore_private` API i `WebstoreInstaller`), a aktualizacje rozszerzeń pobierane są z
  `https://clients2.google.com/service/update2/crx` — jedyny dozwolony kontakt z usługą Google, jawnie
  opisany w polityce prywatności i wyłączalny polityką `ExtensionInstallBlocklist`/przełącznikiem w ustawieniach.
- Manifest wersji 2 niedostępny (zgodnie z przypiętą wersją Chromium).
- Weryfikacja: test E2E w `nexus-one-browser/nexus/test/e2e/extension_install_test.py` instaluje rozszerzenie
  z plików CRX3 (offline) i sprawdza działanie service workera MV3; test online ze sklepu uruchamiany w CI z dostępem do sieci.

## Porównanie wariantów

| Kryterium | CWS | Własny sklep | Tylko ręczne CRX |
|---|---|---|---|
| Dostępność rozszerzeń | pełna | pusty katalog | minimalna |
| Kontakt z Google | aktualizacje rozszerzeń | brak | brak |
| Oczekiwania użytkowników (porównywalność z Edge) | spełnione | nie | nie |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
