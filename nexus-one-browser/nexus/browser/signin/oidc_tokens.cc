// Nexus One — PKCE, adres autoryzacji i odczyt tokenów OIDC Danaco Nexus (ADR-0050).

#include "nexus/browser/signin/oidc_tokens.h"

#include <string_view>
#include <vector>

#include "base/base64url.h"
#include "base/json/json_reader.h"
#include "base/strings/escape.h"
#include "base/strings/string_split.h"
#include "crypto/random.h"
#include "crypto/sha2.h"
#include "net/base/url_util.h"

namespace nexus::oidc {

namespace {

// Dopuszczalne przesunięcie zegarów przeglądarki i Nexusa przy sprawdzaniu `exp`.
constexpr base::TimeDelta kClockSkew = base::Minutes(2);

std::string RandomUrlSafe(size_t bytes) {
  std::vector<uint8_t> random(bytes);
  crypto::RandBytes(random);
  std::string encoded;
  base::Base64UrlEncode(random, base::Base64UrlEncodePolicy::OMIT_PADDING,
                        &encoded);
  return encoded;
}

std::optional<base::DictValue> JwtPayload(const std::string& jwt) {
  const std::vector<std::string_view> parts = base::SplitStringPiece(
      jwt, ".", base::KEEP_WHITESPACE, base::SPLIT_WANT_ALL);
  std::string payload;
  if (parts.size() != 3 ||
      !base::Base64UrlDecode(parts[1],
                             base::Base64UrlDecodePolicy::IGNORE_PADDING,
                             &payload)) {
    return std::nullopt;
  }
  return base::JSONReader::ReadDict(payload, base::JSON_PARSE_RFC);
}

bool AudienceIncludes(const base::DictValue& claims, std::string_view client) {
  if (const std::string* audience = claims.FindString("aud")) {
    return *audience == client;
  }
  if (const base::ListValue* audiences = claims.FindList("aud")) {
    for (const base::Value& audience : *audiences) {
      if (audience.is_string() && audience.GetString() == client) {
        return true;
      }
    }
  }
  return false;
}

std::string StringClaim(const base::DictValue& claims, std::string_view key) {
  const std::string* value = claims.FindString(key);
  return value ? *value : std::string();
}

// Wystawca w oświadczeniach i parametrze `iss` jest adresem bez ukośnika na końcu.
std::string IssuerString(const GURL& issuer) {
  std::string spec = issuer.spec();
  if (!spec.empty() && spec.back() == '/') {
    spec.pop_back();
  }
  return spec;
}

}  // namespace

AuthorizationRequest NewAuthorizationRequest() {
  return {RandomUrlSafe(32), RandomUrlSafe(16), RandomUrlSafe(16)};
}

std::string CodeChallenge(const std::string& code_verifier) {
  std::string encoded;
  base::Base64UrlEncode(crypto::SHA256HashString(code_verifier),
                        base::Base64UrlEncodePolicy::OMIT_PADDING, &encoded);
  return encoded;
}

GURL CallbackUrl(const GURL& issuer) {
  return issuer.Resolve(kCallbackPath);
}

GURL AuthorizationUrl(const GURL& issuer,
                      const AuthorizationRequest& request,
                      const std::string& device_id,
                      const std::string& device_name) {
  GURL url = issuer.Resolve("/oauth/authorize");
  url = net::AppendQueryParameter(url, "response_type", "code");
  url = net::AppendQueryParameter(url, "client_id", kClientId);
  url = net::AppendQueryParameter(url, "redirect_uri",
                                  CallbackUrl(issuer).spec());
  url = net::AppendQueryParameter(url, "scope", kScopes);
  url = net::AppendQueryParameter(url, "state", request.state);
  url = net::AppendQueryParameter(url, "nonce", request.nonce);
  url = net::AppendQueryParameter(url, "code_challenge",
                                  CodeChallenge(request.code_verifier));
  url = net::AppendQueryParameter(url, "code_challenge_method", "S256");
  url = net::AppendQueryParameter(url, "device_id", device_id);
  return net::AppendQueryParameter(url, "device_name", device_name);
}

base::expected<SignInResult, std::string> ParseTokenResponse(
    const base::Value& response,
    const GURL& issuer,
    const std::string& nonce,
    base::Time now) {
  const base::DictValue* dict = response.GetIfDict();
  const std::string* refresh_token =
      dict ? dict->FindString("refresh_token") : nullptr;
  const std::string* id_token = dict ? dict->FindString("id_token") : nullptr;
  if (!refresh_token || refresh_token->empty() || !id_token) {
    return base::unexpected("invalid_response");
  }
  const std::optional<base::DictValue> claims = JwtPayload(*id_token);
  if (!claims) {
    return base::unexpected("invalid_response");
  }
  const std::optional<double> expires = claims->FindDouble("exp");
  if (StringClaim(*claims, "iss") != IssuerString(issuer) ||
      !AudienceIncludes(*claims, kClientId) ||
      StringClaim(*claims, "nonce") != nonce || !expires ||
      base::Time::FromSecondsSinceUnixEpoch(*expires) + kClockSkew < now) {
    return base::unexpected("invalid_id_token");
  }
  SignInResult result;
  result.refresh_token = *refresh_token;
  result.account.sub = StringClaim(*claims, "sub");
  result.account.email = StringClaim(*claims, "email");
  result.account.name = StringClaim(*claims, "name");
  result.account.plan = StringClaim(*claims, "nexus_plan");
  result.account.active = claims->FindBool("nexus_active").value_or(false);
  if (result.account.sub.empty()) {
    return base::unexpected("invalid_id_token");
  }
  // Konto przeglądarki wymaga adresu e-mail (konto administratora Nexusa go nie ma).
  if (result.account.email.empty()) {
    return base::unexpected("no_email");
  }
  return result;
}

base::expected<CallbackParams, std::string> ParseCallback(const GURL& url,
                                                          const GURL& issuer) {
  std::string error;
  if (net::GetValueForKeyInQuery(url, "error", &error)) {
    return base::unexpected(error == "access_denied" ? "access_denied"
                                                     : "authorization_failed");
  }
  CallbackParams params;
  std::string iss;
  if (!net::GetValueForKeyInQuery(url, "code", &params.code) ||
      !net::GetValueForKeyInQuery(url, "state", &params.state) ||
      params.code.empty() || params.state.empty()) {
    return base::unexpected("invalid_response");
  }
  // RFC 9207: odpowiedź musi pochodzić od oczekiwanego wystawcy (ochrona przed pomieszaniem dostawców).
  if (!net::GetValueForKeyInQuery(url, "iss", &iss) ||
      iss != IssuerString(issuer)) {
    return base::unexpected("issuer_mismatch");
  }
  return params;
}

}  // namespace nexus::oidc
