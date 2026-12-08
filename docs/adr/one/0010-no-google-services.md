<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0010-no-google-services.md -->
<!-- Responsibility:   Documents 0010-no-google-services.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0010: Usunięcie zależności od kluczy i usług Google

- Status: przyjęta
- Data: 2026-09-29

## Wynik decyzji

| Obszar Chromium | Działanie w Nexus One |
|---|---|
| Klucze API (`google_api_key`, `google_default_client_id/secret`) | puste w `args.gn`; brak ostrzeżenia o brakujących kluczach (łatka `google_api_keys_infobar_delegate`) |
| Logowanie Gaia, Chrome Sync | zastąpione kontem Nexus i serwerem Nexus Sync (ADR-0005) |
| Safe Browsing (Google) | domyślnie wyłączone zapytania do Google; lokalna lista blokad z serwera Nexus (format zgodny z `components/safe_browsing` w wersji 4, lokalny) — pełne zastąpienie opisane w przeglądzie bezpieczeństwa |
| Wyszukiwarka domyślna | wybór przy pierwszym uruchomieniu (ekran wyboru), bez wstępnie wybranego Google |
| Podpowiedzi omniboxa, tłumaczenia, sprawdzanie pisowni online | wyłączone domyślnie; tłumaczenia przez asystenta Nexus |
| Raportowanie awarii | Crashpad — serwer Nexus (`nexus-infra`, minidump do S3) za zgodą użytkownika |
| Field Trials / Variations | wyłączone (`--variations-server-url` puste, łatka `variations_service`) |
| UMA / metryki | wyłączone; telemetria Nexus tylko za zgodą (OpenTelemetry) |
| Aktualizacje rozszerzeń CWS | pozostawione (ADR-0008) |
| Aktualizacje komponentów (`component_updater`) | serwer Nexus (Omaha 4), komponenty wymagające Google (Widevine) wyłączone |

Wzorzec: łatki `ungoogled-chromium` dla tej samej gałęzi jako punkt odniesienia; Nexus nie kopiuje ich w całości —
wybiera tylko te, które dotyczą usług Google, bez zmian zachowania stron.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
