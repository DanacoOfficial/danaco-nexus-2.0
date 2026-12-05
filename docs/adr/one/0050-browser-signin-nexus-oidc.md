<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0050-browser-signin-nexus-oidc.md -->
<!-- Responsibility:   Documents 0050-browser-signin-nexus-oidc.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0050: Logowanie przeglądarki kontem Danaco Nexus (OIDC) i tokeny Chromium z rotacją

- Status: przyjęta
- Data: 2026-10-01
- Zmienia: ADR-0026 (logowanie e-mailem i hasłem na chrome://nexus-signin przez Nexus Account),
  ADR-0023 (tokeny Sync wystawiane przez Nexus Account)
- Wynika z: ADR-0042 (jedno konto Danaco Nexus dla Nexusa i Nexus One)

## Kontekst

Po ADR-0042 konta, MFA, passkeys i plany prowadzi Danaco Nexus. Nexus wystawia dostawcę OIDC (etap Nexusa „Dostawca OIDC i API Nexusa”,
raport `audyt/nexus-one/e1/RAPORT-E1.md`, materiał usunięty z serwera): kod autoryzacji z PKCE S256, `iss` w powrocie,
klient publiczny `nexus-one-desktop` z powrotem `<wystawca>/oauth/nexus-one/callback`, access token ES256
`at+jwt` (15 min) z odbiorcami `nexus-api` i `nexus-one-sync`, refresh token rotowany przy każdym użyciu
z unieważnieniem całej rodziny przy ponownym użyciu, bez okna tolerancji.

Silnik tokenów Chromium zakłada Gaia: wymienia token odświeżania w formacie Google
(`<google_apis>/oauth2/v4/token`, zakresy Google, pusty `client_secret`), równolegle dla wielu konsumentów
(Sync, profil konta, inne usługi) i nigdy nie zapisuje nowego tokenu odświeżania z odpowiedzi. Z rotacją
Nexusa każde drugie równoległe odświeżenie albo pierwsze po restarcie unieważniłoby urządzenie.

## Decyzja

1. **Logowanie w przeglądarce systemowej karty.** chrome://nexus-signin ma przycisk „Zaloguj kontem Nexus”:
   proces przeglądarki (`nexus/browser/signin/nexus_oidc_signin.*`) tworzy weryfikator PKCE (32 bajty),
   `state` i `nonce`, otwiera `<wystawca>/oauth/authorize` w zwykłej karcie (logowanie, MFA i passkeys Nexusa
   działają bez zmian) z identyfikatorem urządzenia profilu i nazwą „Nexus One · <system>”. Wystawca:
   argument budowy `nexus_oidc_issuer` (`https://danaco-nexus.pl`), w testach i na przedsionku przełącznik
   `--nexus-oidc-issuer`.
2. **Przejęcie powrotu.** `nexus::OidcCallbackThrottle` (łatka 0016) przechwytuje w ramce głównej nawigację
   i przekierowanie na `<wystawca>/oauth/nexus-one/callback`, anuluje ją (kod nie trafia do historii ani na
   serwer) i zamyka kartę. Sprawdzane są `state`, `iss` (RFC 9207) i czas życia próby (15 min); kod wymienia
   proces przeglądarki na `/oauth/token`.
3. **Weryfikacja ID tokenu bez podpisu.** ID token przychodzi bezpośrednio z punktu tokenów przez TLS
   (OIDC Core 3.1.3.7), więc przeglądarka sprawdza `iss`, `aud` = `nexus-one-desktop`, `nonce` i `exp`
   (tolerancja 2 min), bez pobierania JWKS. Odczytuje `sub`, `email`, `name`, `nexus_plan`, `nexus_active`.
4. **Konto w Chromium.** Po podaniu frazy synchronizacji (ADR-0014) konto trafia do `AccountsMutator` z `sub`
   jako identyfikatorem Gaia i tokenem odświeżania Nexusa, potem `SetPrimaryAccount(kSync)`.
5. **Warstwa zgodności w serwerze Sync.** `google_apis` przeglądarki wskazuje serwer Sync Nexus One
   (`https://api.danaco-nexus.pl/nexus-one/sync/`). `POST oauth2/v4/token` przekazuje Nexusowi wyłącznie
   `grant_type`, `refresh_token` i `client_id` (pełny przyznany zakres), łączy równoległe odświeżenia tym samym
   tokenem w jedno wywołanie (60 s, klucz SHA-256 tokenu, tokeny tylko w pamięci); `GET oauth2/v1/userinfo`
   przekazuje profil OIDC (Chromium przyjmuje `sub`). Brak odpowiedzi Nexusa — 503 `temporarily_unavailable`,
   aby Chromium ponowił, a nie wylogował.
6. **Zapis zrotowanego tokenu (łatka 0015).** `OAuth2AccessTokenManager::Fetcher` przekazuje niepusty
   `refresh_token` z odpowiedzi delegatowi (`OnRefreshTokenRotated`); `MutableProfileOAuth2TokenServiceDelegate`
   podmienia token w pamięci i w bazie tokenów **bez** powiadomienia obserwatorów (powiadomienie anulowałoby
   trwające żądania i czyściło pamięć tokenów dostępu). Token konta wylogowanego w trakcie żądania albo
   oznaczonego jako nieważny nie wraca.
7. **Tokeny wyłącznie dla usług Nexusa (łatka 0015).** `OAuth2AccessTokenManager` wydaje tokeny dostępu tylko
   konsumentom `sync`, `gaia_account_tracker` (profil przez warstwę zgodności), `force_signin_verifier`,
   `nexus_assistant`, `nexus_cloud` i `nexus_policy`. Pozostali (między innymi `account_capabilities_fetcher`,
   sprawdzanie wycieków haseł, udostępnianie haseł, `chrome.identity`, ciasteczka Gaia) dostają od razu błąd
   `SCOPE_LIMITED_UNRECOVERABLE_ERROR` bez ruchu sieciowego — inaczej wysłaliby token Nexusa (odbiorcy
   `nexus-api`, `nexus-one-sync`) do serwerów Google. Błąd dotyczy żądania, nie oznacza konta jako nieważnego.
8. **Wylogowanie unieważnia token w Nexusie.** Adres LSO Chromium (`o/oauth2/revoke`) domyślnie wskazuje
   `google_apis`, czyli warstwę zgodności (wcześniej `accounts.google.com` — token trafiłby do Google);
   warstwa przekazuje `token`, `token_type_hint=refresh_token` i `client_id` do `/oauth/revoke` Nexusa
   (RFC 7009, unieważnia rodzinę urządzenia) i usuwa zapamiętany wynik połączonego odświeżenia tego tokenu.

## Rozważane warianty

- *Odświeżanie bezpośrednio w Nexusie* (`google_apis` = wystawca) — odrzucone: Nexus odpowiada `invalid_scope`
  na zakresy Google i spala przy tym token; równoległe odświeżenia nadal unieważniałyby urządzenie.
- *Okno tolerancji ponownego użycia w Nexusie* — odrzucone przez Nexusa (bezpieczeństwo rodziny tokenów).
- *Wbudowany widok logowania (WebView)* — odrzucone: RFC 8252 wymaga zwykłej przeglądarki; karta dzieli
  sesję Nexusa i menedżera haseł.

## Konsekwencje

- Hasło Nexusa nie przechodzi przez kod Nexus One; MFA, passkeys i logowanie społecznościowe działają w Nexusie.
- Funkcje Chromium oparte na kontach Google (możliwości konta, udostępnianie haseł, `chrome.identity`
  w rozszerzeniach) nie działają z kontem Nexus; nowy konsument tokenów Nexusa wymaga wpisu na liście z punktu „Tokeny wyłącznie dla usług Nexusa”.
- Testy jednostkowe Chromium `OAuth2AccessTokenManager` z dowolnymi identyfikatorami konsumentów nie
  odpowiadają już zachowaniu nakładki (nie są uruchamiane w kontrolach jakości Nexus One).
- Usługi Nexus Account, Cloud i Copilot z ADR-0020–0024 przestają być używane przez przeglądarkę; asystent
  (ADR-0049), chmura i polityki rodzinne przechodzą na API Nexusa w kolejnych etapach integracji z API Nexusa. Testy E2E
  `assistant-panel`, `cloud-backup`, `family-policy` dotyczą starego układu i zostaną przepisane razem z nimi.
- Cofnięcie urządzenia w Nexusie działa po wygaśnięciu tokenu dostępu (do 15 min).
- Test `sync-two-profiles` sprawdza odmowę zgody, logowanie dwóch profili, synchronizację i ponowne
  uruchomienie profilu z zerową liczbą ponownych użyć tokenu u dostawcy (dublet `test/e2e/nexus-oidc.mjs`).

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
