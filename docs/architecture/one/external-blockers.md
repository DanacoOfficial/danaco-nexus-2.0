<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/one/external-blockers.md -->
<!-- Responsibility:   Documents external-blockers.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Blokady zewnętrzne

Elementy, których nie da się ukończyć w środowisku wykonawczym. Każdy wpis: co jest gotowe, czego brakuje,
jedyny brakujący krok. Stan pozycji „gotowe” aktualizowany wraz z postępem faz.

| # | Element | Brakujący zasób | Stan przygotowania | Jedyny brakujący krok |
|---|---|---|---|---|
| Blokada 1 | Buildy Windows x64 / ARM64 | — (budowa krzyżowa na Nexus 1.0) | przygotowane na serwerze 30.09: MSVC 14.51 + Windows SDK 10.0.28000.2270 z pakietem dla Chromium (katalog wskazany zmienną `DANACO_NEXUS_2_MSVC_ROOT`) i maszyna testowa Windows 11; 01.10: drzewo z `target_os = ["linux", "win"]` zsynchronizowane (`DANACO_NEXUS_2_TARGET_OS="linux win" scripts/sync.sh`), narzędzia MSVC rozpakowane, wariant `win_x64_dev`, tożsamość instalacji Danaco Group\Nexus One (łatka 0018, ADR-0051), ikony Windows; `gn gen` przechodzi | budowa `win_x64_dev` (`chrome mini_installer`, przerwana 01.10 decyzją właściciela) i test na maszynie Windows; podpis — blokada „Podpis Authenticode” |
| Blokada 2 | Buildy macOS x64 / arm64 | host macOS z Xcode | w przygotowaniu (fazy klienta i wydań) | rejestracja self-hosted runnera macOS |
| Blokada 3 | Podpis Authenticode | certyfikat EV Authenticode | w przygotowaniu (faza wydań) | wgranie certyfikatu do sekretów CI |
| Blokada 4 | Podpis i notaryzacja macOS | Apple Developer ID, konto notaryzacji | w przygotowaniu (faza wydań) | wgranie certyfikatu i danych `notarytool` do sekretów CI |
| Blokada 5 | Klucze dostawców AI | — | nieaktualne (ADR-0042): asystent przeglądarki to agent Nexusa; tryb „własny klucz” i Ollama bez zmian | — |
| Blokada 6 | OAuth / SSO | przeniesione do Nexusa (ADR-0042, etapy logowania OAuth i SSO) | implementacja referencyjna i testy w `nexus-account` przekazane zespołowi Nexusa | rejestracja aplikacji u dostawców po wdrożeniu etapu logowania OAuth w Nexusie |
| Blokada 7 | Widevine, kodeki własnościowe | licencja Widevine, licencje kodeków | build bez nich jest domyślny (ADR-0013) | uzyskanie licencji i przełączenie flag GN |
| Blokada 8 | Hosting usług Nexus One | trasy Caddy `api.danaco-nexus.pl/nexus-one/*` i baza `nexus_one_sync` (Nexus, etap „Dostawca OIDC i API Nexusa”) | decyzja: Nexus 1.0, konwencja Nexusa (ADR-0042); porty 8960/8961 (przedsionek 8970/8971) | jednostki systemd Sync i serwera aktualizacji po etapie „Dostawca OIDC i API Nexusa” |
| Blokada 9 | Płatności | — | nieaktualne (ADR-0042): plany i Stripe Nexusa | — |
| Blokada 12 | Repozytorium apt/yum Nexus One | hosting pakietów | klucz podpisu wygenerowany (ADR-0045, odcisk `7C4451FF…999B16F0`); pakiety deb/rpm i potok `release-linux` gotowe | wskazanie hostingu pakietów (po etapie „Dostawca OIDC i API Nexusa”: Nexus 1.0) |
| Blokada 11 | Klucz CUP serwera aktualizacji | — | ROZWIĄZANE 2026-09-30 (ADR-0045): klucz v1 wygenerowany, publiczny w `config.gni` | walidacja automatycznych aktualizacji w kanałach Stable/Beta/Dev z rollbackiem z budową oficjalną |
| Blokada 13 | Android w Google Play | konto Google Play Console (weryfikacja firmy) | decyzja: rdzeń + usługi, Google Play i własny APK (ADR-0043) | założenie konta Play Console |
| Blokada 14 | Dostawca OIDC i API Nexusa | — | etap „Dostawca OIDC i API Nexusa” działa na przedsionku `test.danaco-nexus.pl` (odkrywanie, JWKS, `/oauth/*` z `revoke`, sprawdzone 01.10); przeglądarka loguje się przez OIDC (ADR-0050) | konto testowe na przedsionku (prośba do zespołu Nexusa 01.10) do testu E2E na żywo; produkcja po wydaniu etapu „Dostawca OIDC i API Nexusa” w Nexusie |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
