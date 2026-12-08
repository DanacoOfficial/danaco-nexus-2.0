<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0023-browser-account-token-bridge.md -->
<!-- Responsibility:   Documents 0023-browser-account-token-bridge.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0023: Logowanie kontem Nexus w przeglądarce i tokeny dla silnika synchronizacji

- Status: przyjęta
- Data: 2026-09-30

## Kontekst

Silnik synchronizacji Chromium pobiera token przez `IdentityManager::CreateAccessTokenFetcherForAccount`
(`components/sync/service/sync_auth_manager.cc`). Na desktopie tokeny odświeżania przechowuje
`MutableProfileOAuth2TokenServiceDelegate` (zaszyfrowane OSCrypt: DPAPI, Keychain, libsecret), a wymienia je
na tokeny dostępu pod adresem `GaiaUrls::oauth2_token_url()` (`google_apis/gaia/gaia_urls.cc`, domyślnie
`<google_apis_origin>/oauth2/v4/token`, nadpisywany plikiem konfiguracji Gaia).

## Rozważone opcje

| Kryterium | A: własny `SyncAuthManager` | B: własny delegat tokenów | C: punkt wymiany tokenów zgodny z Google w Nexus Account |
|---|---|---|---|
| Zmiany w C++ | duże (silnik sync) | średnie (nowy delegat, fabryki) | małe (konfiguracja adresu, zasilenie konta) |
| Przechowywanie poświadczeń | do napisania | do napisania | istniejące, szyfrowane OSCrypt |
| Utrzymanie przy aktualizacjach Chromium | trudne | średnie | łatwe |

## Decyzja

Opcja C.

- Nexus Account udostępnia `POST /oauth2/v4/token` (format Google: `grant_type=refresh_token`, odpowiedź
  `access_token`, `expires_in`, `token_type`) dla **poświadczeń przeglądarki**: długowiecznego, nierotowanego
  tokenu odświeżania powiązanego z sesją urządzenia (odwołanie sesji w portalu unieważnia go natychmiast).
  Brak rotacji wynika z kontraktu klienta Chromium, który nie zapisuje nowego tokenu z odpowiedzi;
  ochronę zapewnia szyfrowanie OSCrypt i powiązanie z urządzeniem.
- Przeglądarka po zalogowaniu na stronie `nexus://signin` (WebUI osadzające przepływ logowania portalu)
  zasila konto: `AccountsMutator::AddOrUpdateAccount` (identyfikator konta = identyfikator użytkownika Nexus)
  i `PrimaryAccountMutator::SetPrimaryAccount`. Adres wymiany tokenów i adres serwera sync (`GetSyncServiceURL`)
  ustawia łatka nakładki na adresy Nexus z konfiguracji budowy.
- Zakresy Google w żądaniu tokenu są mapowane na zakresy Nexus (`chromesync` — `sync`); nieznane zakresy są odrzucane.

## Konsekwencje

- Silnik synchronizacji, magazyn poświadczeń i obsługa błędów uwierzytelniania pozostają kodem Chromium.
- Test dwóch profili (kontrola F5) wymaga łatek klienta: zasilenia konta, adresów i strony `nexus://signin`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
