// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/signin/oidc_tokens.h
// Responsibility:   Implements oidc_tokens.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — logowanie przeglądarki kontem Danaco Nexus (OIDC, ADR-0050): PKCE, adres autoryzacji, odczyt
// odpowiedzi wymiany kodu i `id_token`. Funkcje bez sieci i stanu — testy w nexus_unittests.

#ifndef NEXUS_BROWSER_SIGNIN_OIDC_TOKENS_H_
#define NEXUS_BROWSER_SIGNIN_OIDC_TOKENS_H_

#include <optional>
#include <string>

#include "base/time/time.h"
#include "base/types/expected.h"
#include "base/values.h"
#include "url/gurl.h"

namespace nexus::oidc {

// Klient publiczny przeglądarki desktopowej u dostawcy OIDC Nexusa.
inline constexpr char kClientId[] = "nexus-one-desktop";
// Adres powrotu klienta (względem wystawcy); nawigację na niego przechwytuje przeglądarka.
inline constexpr char kCallbackPath[] = "/oauth/nexus-one/callback";
// Zakresy: tożsamość, odświeżanie oraz usługi Nexusa używane przez przeglądarkę.
inline constexpr char kScopes[] =
    "openid email profile offline_access nexus.sync nexus.assistant "
    "nexus.cloud nexus.browser_policy";

// Losowe wartości jednego logowania: weryfikator PKCE (RFC 7636), `state` i `nonce`.
struct AuthorizationRequest {
  std::string code_verifier;
  std::string state;
  std::string nonce;
};

AuthorizationRequest NewAuthorizationRequest();

// `BASE64URL(SHA256(code_verifier))` bez dopełnienia — metoda S256.
std::string CodeChallenge(const std::string& code_verifier);

GURL CallbackUrl(const GURL& issuer);

GURL AuthorizationUrl(const GURL& issuer,
                      const AuthorizationRequest& request,
                      const std::string& device_id,
                      const std::string& device_name);

// Konto z `id_token` (OIDC Core 3.1.3.7: token pochodzi wprost z punktu tokenów przez TLS, więc podpis nie jest
// wymagany; sprawdzane są wystawca, odbiorca, `nonce` i ważność).
struct Account {
  std::string sub;
  std::string email;
  std::string name;
  // Kod planu Nexusa (`osobisty`, `pro`, `zespol`, `bez_limitu`) albo pusty.
  std::string plan;
  bool active = false;
};

// Odpowiedź wymiany kodu z kontem i tokenem odświeżania.
struct SignInResult {
  Account account;
  std::string refresh_token;
};

// Kody błędów są pokazywane na stronie logowania (`nexus_signin` w napisach).
base::expected<SignInResult, std::string> ParseTokenResponse(
    const base::Value& response,
    const GURL& issuer,
    const std::string& nonce,
    base::Time now);

// Parametry powrotu z autoryzacji (RFC 6749 4.1.2, RFC 9207 `iss`); błąd — kod do pokazania.
struct CallbackParams {
  std::string code;
  std::string state;
};

base::expected<CallbackParams, std::string> ParseCallback(const GURL& url,
                                                          const GURL& issuer);

}  // namespace nexus::oidc

#endif  // NEXUS_BROWSER_SIGNIN_OIDC_TOKENS_H_

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
