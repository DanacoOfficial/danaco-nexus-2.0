<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/one-browser/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Nexus One Browser — nakładka na Chromium

## Cel

Przeglądarka Nexus One powstaje jako nakładka na przypięte wydanie Chromium (`CHROMIUM_VERSION`, ADR-0001).
Katalog nie zawiera kodu Chromium. Zawiera:

| Katalog | Zawartość |
|---|---|
| `src/` | kod Nexus montowany w drzewie Chromium jako `src/nexus` (cele GN, WebUI, argumenty budowy; etykiety GN pozostają `//nexus/...`) |
| `overrides/src/` | pliki podmieniane 1:1 (branding, ikony) |
| `patches/` | minimalne łatki plików Chromium w kolejności `patches/series` |
| `scripts/` | synchronizacja drzewa, nakładanie nakładki, budowa, import assetów marki |
| `tests/e2e/one/` (korzeń repozytorium) | testy na zbudowanej binarce (Playwright przez CDP) |

## Łatki

| Łatka | Zakres |
|---|---|
| `0001-nexus-service-urls.patch` | domyślne adresy usług z argumentów GN (`nexus_account_url`, `nexus_sync_url`); punkt tokenów i userinfo w Nexus Account, serwer Sync w Nexus Account (ADR-0023, ADR-0026) |
| `0002-nexus-signin-webui.patch` | rejestracja `chrome://nexus-signin`: konfiguracja WebUI, powiązanie Mojo, cele GN, pakiet zasobów, identyfikatory GRIT, widoczność Lit dla `//nexus/*` |
| `0003-nexus-signin-without-google-oauth.patch` | logowanie do przeglądarki dozwolone bez klienta OAuth Google (ADR-0010); brak klienta wyłącza tylko spójność kont DICE z ciasteczkami Gaia |
| `0004-nexus-updater-identity.patch` | updater z tożsamością Nexus One (nazwy, `pl.danaco.*`, nowe GUID), serwer aktualizacji Nexus także dla component updatera, klucz CUP z `nexus_cup_public_key` (ADR-0027) |
| `0005-nexus-assistant-side-panel.patch` | panel boczny asystenta: rejestracja wpisu i akcji panelu, WebUI `chrome://nexus-assistant.top-chrome`, konsument OAuth `kNexusAssistant` (zakres `assistant`), zasoby i napisy `nexus_strings`, nazwa WebUI w metrykach (ADR-0028) |
| `0006-nexus-url-scheme-alias.patch` | alias `nexus://`: poprawiacz adresów i klasyfikator omniboksu przepisują `nexus://` na `chrome://`, pasek adresu wyświetla strony wewnętrzne jako `nexus://` (ADR-0029) |
| `0007-nexus-workspaces-webui.patch` | strona `chrome://nexus-workspaces` (`nexus://workspaces`) na zapisanych grupach kart: konfiguracja WebUI, binder Mojo, zasoby (ADR-0033) |
| `0008-nexus-new-tab-page.patch` | strona nowej karty `chrome://nexus-newtab` dla profili zwykłych (`search.cc`), rejestracja WebUI i zasobów (ADR-0034) |
| `0009-nexus-privacy-defaults.patch` | ekran wyboru wyszukiwarki przy pierwszym uruchomieniu we wszystkich regionach, bez wstępnie wybranego Google; podpowiedzi omniboksu domyślnie wyłączone (ADR-0010, ADR-0036) |
| `0010-nexus-profile-policy.patch` | zasady profilu z konta Nexus (organizacja, rodzina): dostawca zasad w `ProfilePolicyConnector`, usługa profilu `NexusPolicyService`, konsument OAuth `kNexusPolicy` (ADR-0037) |
| `0011-nexus-sidebar-panel.patch` | panel boczny Nexus `chrome://nexus-sidebar.top-chrome` (historia, chmura, notatki, kolekcje): wpis `kNexusSidebar`, akcja paska narzędzi, konsument OAuth `kNexusCloud`, skróty Alt+Shift+K i Alt+Shift+S (ADR-0038) |
| `0012-nexus-linux-packages.patch` | nazwa pakietów deb i rpm `nexus-one` w `chrome/installer/linux/BUILD.gn`; tożsamość pakietu w `overrides/…/chromium-browser.info`, test `scripts/verify-linux-package.sh` (ADR-0039) |
| `0013-nexus-disable-gcm.patch` | klient GCM nie startuje (funkcja `NexusGcmClient` wyłączona domyślnie): bez połączeń z serwerami Google; Sync przez odpytywanie (ADR-0041) |
| `0014-nexus-window-frame-and-toolbar.patch` | rama okna w barwach tokenów, przypięte akcje paska narzędzi, rozszerzenia zawsze widoczne, przycisk Workspaces w pasku kart, fokus nowej karty (ADR-0047) |
| `0015-nexus-oauth-tokens.patch` | zapis zrotowanego tokenu odświeżania Nexusa; tokeny dostępu wyłącznie dla konsumentów usług Nexusa; unieważnienie tokenu przez warstwę zgodności zamiast `accounts.google.com` (ADR-0050) |
| `0016-nexus-oidc-callback-throttle.patch` | rejestracja `OidcCallbackThrottle` przejmującego powrót z logowania OIDC Nexusa (ADR-0050) |
| `0017-nexus-signout-revokes-tokens.patch` | wylogowanie usuwa konto i unieważnia token w Nexusie, bez karty wylogowania Google (ADR-0050) |
| `0018-nexus-windows-install-identity.patch` | tożsamość instalacji Windows Danaco Group\Nexus One z własnymi GUID/CLSID (ADR-0051) |

## Wymagania

- Linux x64 (Windows i macOS: wyłącznie budowa krzyżowa według ADR-0051), `git`, Python 3, `depot_tools`;
- zmienne środowiska (wzór: `deploy/one/env.example`): `DEPOT_TOOLS_DIR` (katalog `depot_tools`), `CHROMIUM_ROOT` (katalog drzewa Chromium poza repozytorium, wymagany), `DANACO_NEXUS_2_JOBS`, `DANACO_NEXUS_2_SISO_CACHE`, `DANACO_NEXUS_2_GN_ARGS`, `DANACO_NEXUS_2_BRAND_ASSETS`, `DANACO_NEXUS_2_TOKENS_DIST`, `DANACO_NEXUS_2_FONTTOOLS_PYTHON`, `DANACO_NEXUS_2_TARGET_OS`.

## Szybki start

```bash
export PATH="$DEPOT_TOOLS_DIR:$PATH" DEPOT_TOOLS_METRICS=0
export CHROMIUM_ROOT=/ścieżka/do/chromium         # katalog drzewa poza repozytorium
scripts/sync.sh                                  # drzewo na przypiętym tagu
scripts/apply-patches.sh                         # src/ + overrides/ + patches/series
DANACO_NEXUS_2_JOBS=24 scripts/build.sh linux_x64_dev chrome   # warianty: src/build/args/*.gn
```

Nowa łatka powstaje z różnicy w drzewie po nałożeniu nakładki:
`git -C "$CHROMIUM_ROOT/src" diff -- <pliki> > patches/NNNN-opis.patch`, a następnie wpis w `patches/series`.

## Adresy usług

`src/build/config.gni` zawiera wartości produkcyjne. Budowy i testy mogą je nadpisać bez ponownej kompilacji:

- `--nexus-oidc-issuer=<wystawca>` — dostawca OIDC Danaco Nexus (logowanie, ADR-0050);
- `--google-apis-url=<serwer Sync>/` — warstwa zgodności tokenów Chromium (`oauth2/v4/token`,
  `oauth2/v1/userinfo`, `o/oauth2/revoke`) w serwerze Sync;
- `--sync-url=<serwer Sync>/v1/sync` — serwer Sync;
- `--gaia-config=<plik JSON>` — wszystkie adresy Gaia naraz.

Środowisko testowe: te same trzy argumenty z adresem środowiska testowego, na przykład `--google-apis-url=<adres>/nexus-one/sync/` i `--sync-url=<adres>/nexus-one/sync/v1/sync`.

Testy E2E: `tests/e2e/one/README.md`.


Testy jednostkowe kodu `//nexus` bez przeglądarki (format kopii NXBK1, model panelu Nexus, pogoda, PKCE i tokeny
OIDC, odbiorcy tokenów dostępu):
`scripts/build.sh linux_x64_dev nexus:nexus_unittests`, potem
`chromium/src/out/linux_x64_dev/nexus_unittests`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
