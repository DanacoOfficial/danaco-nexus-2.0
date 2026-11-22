<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# Nexus One Browser — nakładka na Chromium

Przeglądarka Nexus One powstaje jako nakładka na przypięte wydanie Chromium (`CHROMIUM_VERSION`, ADR-0001).
Katalog repozytorium projektu (ADR-0052); nie zawiera kodu Chromium. Zawiera:

| Katalog | Zawartość |
|---|---|
| `nexus/` | kod Nexus montowany w drzewie jako `src/nexus` (cele GN, WebUI, argumenty budowy) |
| `overrides/src/` | pliki podmieniane 1:1 (branding, ikony) |
| `patches/` | minimalne łatki plików Chromium w kolejności `patches/series` |
| `scripts/` | synchronizacja drzewa, nakładanie nakładki, budowa, import assetów marki |
| `test/e2e/` | testy na zbudowanej binarce (Playwright przez CDP) |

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

## Praca

```bash
export PATH=/danaco-nexus/danaco-projects/danaco-nexus-2.0/build/chromium/depot_tools:$PATH DEPOT_TOOLS_METRICS=0
CHROMIUM_ROOT=/danaco-nexus/danaco-projects/danaco-nexus-2.0/build/chromium/chromium scripts/sync.sh # drzewo na przypiętym tagu
scripts/apply-patches.sh                                        # nexus/ + overrides/ + patches/series
NEXUS_JOBS=24 scripts/build.sh linux_x64_dev chrome             # warianty: nexus/build/args/*.gn
```

Nowa łatka powstaje z różnicy w drzewie po nałożeniu nakładki:
`git -C ../chromium/src diff -- <pliki> > patches/NNNN-opis.patch`, a następnie wpis w `patches/series`.

## Adresy usług

`nexus/build/config.gni` zawiera wartości produkcyjne. Budowy i testy mogą je nadpisać bez ponownej kompilacji:

- `--nexus-oidc-issuer=<wystawca>` — dostawca OIDC Danaco Nexus (logowanie, ADR-0050);
- `--google-apis-url=<serwer Sync>/` — warstwa zgodności tokenów Chromium (`oauth2/v4/token`,
  `oauth2/v1/userinfo`, `o/oauth2/revoke`) w serwerze Sync;
- `--sync-url=<serwer Sync>/v1/sync` — serwer Sync;
- `--gaia-config=<plik JSON>` — wszystkie adresy Gaia naraz.

Przedsionek Nexusa: `--nexus-oidc-issuer=https://test.danaco-nexus.pl`,
`--google-apis-url=https://test.danaco-nexus.pl/nexus-one/sync/`,
`--sync-url=https://test.danaco-nexus.pl/nexus-one/sync/v1/sync`.

## Test kontroli F5 (dwa profile, logowanie kontem Nexus)

```bash
cd test/e2e && pnpm install
node sync-two-profiles.mjs ../../../chromium/src/out/linux_x64_dev/chrome ../../../nexus-account/service
```

Skrypt przygotowuje środowisko i sprawdza logowanie oraz synchronizację:

1. Uruchamia PostgreSQL (podman), dublet dostawcy OIDC Nexusa (`nexus-oidc.mjs`) i serwer Sync
   (`nexus-account/service/dist/sync-main.js`).
2. Profil A odmawia zgody u Nexusa; oba profile logują się przez `chrome://nexus-signin` (OIDC z PKCE) tą samą
   frazą synchronizacji.
3. Zakładka, hasło, ustawienie, otwarta karta i workspace z profilu A pojawiają się w profilu B.
4. Profil B startuje ponownie — Sync działa na zrotowanym tokenie odświeżania (0 ponownych użyć u dostawcy).
5. Wylogowanie profilu A unieważnia jego token u dostawcy.

`staging-signin.mjs <chrome> <plik kont testowych>` — ten sam przepływ na żywo na przedsionku Nexusa
(budowa bez `dcheck_always_on`: strona logowania Nexusa wywołuje DCHECK Blink w `linux_x64_dev`).

## Pozostałe testy E2E

Wszystkie testy przyjmują ścieżkę binarki jako pierwszy argument; usługi uruchamiają z katalogów `dist`.
Testy `assistant-panel`, `family-policy`, `extension-cws`, `sidebar-panel` i `cloud-backup` korzystają
z implementacji referencyjnych Nexus One (konto, chmura, proxy modeli) i logowania sprzed ADR-0050 — do przepisania
na API Nexusa 2.0 w kroku „Przepisanie testów E2E na przedsionek ekosystemu” (`dokumentacja/plan-wykonawczy-one.md`).

| Test | Sprawdza | Dodatkowe argumenty |
|---|---|---|
| `newtab.mjs` | strona nowej karty, FCP w budżecie otwarcia nowej karty (poniżej 300 ms), wyszukiwanie | — |
| `workspaces.mjs` | zapisane grupy kart | — |
| `nexus-scheme.mjs` | alias `nexus://`: `nexus://version` i pełna strona `nexus://collections` | — |
| `assistant-panel.mjs` | panel asystenta z usługą `nexus-copilot` | `nexus-account/service`, `nexus-copilot/service` |
| `assistant-local.mjs` | tryb lokalny asystenta (Ollama na pętli zwrotnej) | — |
| `search-choice.mjs` | ekran wyboru wyszukiwarki | — |
| `family-policy.mjs` | zasady profilu rodzinnego i etykieta na nowej karcie | `nexus-account/service` |
| `extension-cws.mjs` | rozszerzenie MV3 z Chrome Web Store przez zasadę organizacji | `nexus-account/service` |
| `native-side-panels.mjs` | panele zakładek i listy czytelniczej | — |
| `sidebar-panel.mjs` | panel Nexus: historia, chmura, notatki, kolekcje; pełne strony `nexus://cloud` i `nexus://collections` | `nexus-account/service`, `nexus-cloud/service` |
| `sidebar-shortcuts.mjs` | skróty Alt+Shift+S i Alt+Shift+K (okno na Xvfb, klawisze z xdotool, stan z histogramów `SidePanel.*`) | uruchamiać przez `xvfb-run -a -s "-screen 0 1600x1000x24"` |
| `cloud-backup.mjs` | zapis pobrań w chmurze, szyfrowana kopia profilu i przywracanie (zapis pobrań w chmurze i kopia zapasowa profilu) | `nexus-account/service`, `nexus-cloud/service` |
| `a11y-webui.mjs` | axe na stronach Nexus (w tym panel Nexus, Cloud, Collections) w motywie jasnym i ciemnym | — |
| `perf-metrics.mjs` | NF-1..NF-3 (zimny start, FCP nowej karty, pamięć 10 kart) | liczba prób |

Pakiet deb sprawdza `scripts/verify-linux-package.sh <pakiet .deb>` (instalacja w czystym kontenerze Debiana).

Testy jednostkowe kodu `//nexus` bez przeglądarki (format kopii NXBK1, model panelu Nexus, pogoda, PKCE i tokeny
OIDC, odbiorcy tokenów dostępu):
`scripts/build.sh linux_x64_dev nexus:nexus_unittests`, potem
`chromium/src/out/linux_x64_dev/nexus_unittests`.
