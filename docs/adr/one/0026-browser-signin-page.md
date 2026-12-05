<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0026-browser-signin-page.md -->
<!-- Responsibility:   Documents 0026-browser-signin-page.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0026: Strona logowania przeglądarki `chrome://nexus-signin` i adresy usług w budowie

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

ADR-0023 ustala, że przeglądarka dostaje poświadczenie urządzenia z Nexus Account i zasila nim konto w
`IdentityManager`. Brakowało decyzji, jak użytkownik się loguje i skąd przeglądarka zna adresy usług.

Ustalenia z Chromium 154:

- Renderer strony WebUI z powiązaniami Mojo nie ma dostępu do sieci. `WebUIURLLoaderFactory` odrzuca inne
  schematy niż `chrome://` i zabija renderer (`bad Mojo message: Incorrect scheme`). Potwierdził to test kontroli F5.
- Włączenie Sync-the-feature na desktopie wymaga dwóch kroków (jak w `turn_sync_on_helper.cc`):
  1. `SetPrimaryAccount(…, ConsentLevel::kSync)`;
  2. `SetInitialSyncFeatureSetupComplete()`.

  W trybie samego `kSignin` zakładki trafiają do osobnego magazynu konta, więc istniejące zakładki profilu nie
  byłyby synchronizowane.

## Rozważone opcje logowania

| Kryterium | Portal w ramce na stronie WebUI | Przekazanie z karty portalu (przechwycenie nawigacji) | Formularz WebUI, API Account wołane przez proces przeglądarki |
|---|---|---|---|
| Hasło i TOTP/kod zapasowy | tak | tak | tak |
| Passkeys | nie (RP ID ≠ pochodzenie ramki) | tak | nie (RP ID ≠ `chrome://`) |
| OAuth (Google, Apple…) | nie (dostawcy blokują ramki) | tak | nie |
| Tokeny w rendererze | tak (ramka) | nie | nie — zostają w procesie przeglądarki |
| Zmiany w C++ | CSP ramek, `postMessage` | `NavigationThrottle`, wymiana kodu | handler Mojo z `SimpleURLLoader` |

## Decyzja

Wariant „formularz WebUI, API Account wołane przez proces przeglądarki” teraz, wariant „przekazanie z karty portalu (przechwycenie nawigacji)” jako uzupełnienie w etapie stron `nexus://`.

- Strona `chrome://nexus-signin` (kod w `nexus/browser/…`) to formularz Lit bez dostępu do sieci. Metody Mojo:
  - `Login(identifier, password)` — `POST /v1/auth/login`;
  - `SubmitMfaCode(code)` — `POST /v1/auth/mfa/totp` albo `mfa/recovery`;
  - `CompleteSignIn(passphrase)` — `POST /v1/me/browser-credentials`, a następnie zasilenie profilu.

  Zapytania wysyła proces przeglądarki: `SimpleURLLoader` bez ciasteczek, JSON parsowany przez `JSONReader`
  (parser w Rust, bezpieczny pamięciowo — zgodny z zasadą dwóch Chromium). Token dostępowy i poświadczenie urządzenia nie trafiają do renderera. Account nie potrzebuje
  CORS.
- `CompleteSignIn` wykonuje kolejno:
  1. `AccountsMutator::AddOrUpdateAccount` (identyfikator konta Nexus w roli `GaiaId`, poświadczenie jako
     token odświeżania szyfrowany OSCrypt);
  2. `SetPrimaryAccount(kSync)`;
  3. `SetInitialSyncFeatureSetupComplete()`;
  4. ustawienie frazy synchronizacji po starcie silnika: odszyfrowanie, gdy konto ma już frazę, albo nowa
     fraza na pierwszym urządzeniu (ADR-0014).
- Adresy usług pochodzą z argumentów GN `nexus_account_url` i `nexus_sync_url` (`nexus/build/config.gni`, nagłówek
  `nexus/build/nexus_urls.h`). Łatki podmieniają domyślne `kDefaultGoogleApisBaseUrl` (punkt tokenów, userinfo,
  API logowania) oraz `kSyncServerUrl`/`kSyncDevServerUrl`. Przełączniki `--google-apis-url`, `--sync-url`
  i `--gaia-config` nadal nadpisują adresy (testy, środowiska przejściowe).
- Chromium bez klienta OAuth Google (ADR-0010) blokuje logowanie do przeglądarki (`prefs::kSigninAllowed`). Łatka
  0003 rozdziela te sprawy: logowanie kontem Nexus jest dozwolone, a brak klienta wyłącza wyłącznie spójność
  kont DICE z ciasteczkami Gaia (`AccountConsistencyMethod::kDisabled`).
- Host `chrome://nexus-signin`; alias `nexus://` dla wszystkich stron Nexus powstaje w etapie stron `nexus://` (ADR-0002).
- Logowanie passkey i OAuth do przeglądarki (wariant „przekazanie z karty portalu”: karta portalu i przekazanie jednorazowego kodu
  przechwycone przez przeglądarkę) — etap stron `nexus://`.

## Konsekwencje

- Minimalne łatki Chromium: rejestracja konfiguracji WebUI, powiązanie Mojo, cele GN, pakiet zasobów,
  identyfikatory GRIT, widoczność Lit dla `//nexus/*` i dwie stałe adresów.
- Do czasu wariantu B konta wyłącznie z passkey lub OAuth logują się do przeglądarki kodem zapasowym albo po
  ustawieniu hasła w portalu.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
