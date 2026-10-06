// Nexus One — testy PKCE, adresu autoryzacji i odczytu tokenów OIDC Nexusa (ADR-0050).

#include "nexus/browser/signin/oidc_tokens.h"

#include "base/base64url.h"
#include "base/json/json_writer.h"
#include "net/base/url_util.h"
#include "testing/gtest/include/gtest/gtest.h"

namespace nexus::oidc {
namespace {

GURL Issuer() {
  return GURL("https://test.danaco-nexus.pl");
}

base::Time Now() {
  return base::Time::FromSecondsSinceUnixEpoch(1790000000);
}

std::string Jwt(const base::DictValue& claims) {
  std::string payload;
  base::Base64UrlEncode(base::WriteJson(claims).value(),
                        base::Base64UrlEncodePolicy::OMIT_PADDING, &payload);
  return "eyJhbGciOiJFUzI1NiJ9." + payload + ".podpis";
}

base::DictValue Claims() {
  return base::DictValue()
      .Set("iss", "https://test.danaco-nexus.pl")
      .Set("aud", kClientId)
      .Set("nonce", "n-1")
      .Set("exp", 1790000900)
      .Set("sub", "0c4f8a52-0000-4000-8000-000000000001")
      .Set("email", "anna@nexus.test")
      .Set("name", "Anna")
      .Set("nexus_plan", "pro")
      .Set("nexus_active", true);
}

base::Value Response(const base::DictValue& claims) {
  return base::Value(base::DictValue()
                         .Set("access_token", "a")
                         .Set("refresh_token", "r-1")
                         .Set("id_token", Jwt(claims)));
}

TEST(OidcTokensTest, CodeChallengeIsS256OfVerifier) {
  // RFC 7636, dodatek B.
  EXPECT_EQ(CodeChallenge("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"),
            "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM");
}

TEST(OidcTokensTest, NewRequestsAreRandomAndUrlSafe) {
  const AuthorizationRequest first = NewAuthorizationRequest();
  const AuthorizationRequest second = NewAuthorizationRequest();
  EXPECT_EQ(first.code_verifier.size(), 43u);
  EXPECT_NE(first.code_verifier, second.code_verifier);
  EXPECT_NE(first.state, second.state);
  EXPECT_NE(first.nonce, second.nonce);
  EXPECT_EQ(first.state.find_first_of("+/="), std::string::npos);
}

TEST(OidcTokensTest, AuthorizationUrlCarriesPkceAndDevice) {
  const AuthorizationRequest request{"weryfikator", "stan", "jednorazowy"};
  const GURL url = AuthorizationUrl(Issuer(), request, "urzadzenie-1",
                                    "Nexus One · Linux");
  EXPECT_EQ(url.path(), "/oauth/authorize");
  std::string value;
  ASSERT_TRUE(net::GetValueForKeyInQuery(url, "client_id", &value));
  EXPECT_EQ(value, kClientId);
  ASSERT_TRUE(net::GetValueForKeyInQuery(url, "redirect_uri", &value));
  EXPECT_EQ(value, "https://test.danaco-nexus.pl/oauth/nexus-one/callback");
  ASSERT_TRUE(net::GetValueForKeyInQuery(url, "code_challenge", &value));
  EXPECT_EQ(value, CodeChallenge("weryfikator"));
  ASSERT_TRUE(net::GetValueForKeyInQuery(url, "code_challenge_method", &value));
  EXPECT_EQ(value, "S256");
  ASSERT_TRUE(net::GetValueForKeyInQuery(url, "device_name", &value));
  EXPECT_EQ(value, "Nexus One · Linux");
  ASSERT_TRUE(net::GetValueForKeyInQuery(url, "scope", &value));
  EXPECT_EQ(value, kScopes);
  EXPECT_FALSE(net::GetValueForKeyInQuery(url, "code_verifier", &value));
}

TEST(OidcTokensTest, ParsesAccountFromValidTokenResponse) {
  base::DictValue claims = Claims();
  claims.Set("aud", base::ListValue().Append("inny").Append(kClientId));
  const auto result =
      ParseTokenResponse(Response(claims), Issuer(), "n-1", Now());
  ASSERT_TRUE(result.has_value());
  EXPECT_EQ(result->refresh_token, "r-1");
  EXPECT_EQ(result->account.sub, "0c4f8a52-0000-4000-8000-000000000001");
  EXPECT_EQ(result->account.email, "anna@nexus.test");
  EXPECT_EQ(result->account.name, "Anna");
  EXPECT_EQ(result->account.plan, "pro");
  EXPECT_TRUE(result->account.active);
}

TEST(OidcTokensTest, RejectsInvalidIdTokens) {
  const struct {
    const char* key;
    base::Value value;
    const char* error;
  } cases[] = {
      {"iss", base::Value("https://inny.pl"), "invalid_id_token"},
      {"aud", base::Value("inny-klient"), "invalid_id_token"},
      {"aud", base::Value(7), "invalid_id_token"},
      {"nonce", base::Value("n-2"), "invalid_id_token"},
      {"exp", base::Value(1789990000), "invalid_id_token"},
      {"sub", base::Value(""), "invalid_id_token"},
      {"email", base::Value(""), "no_email"},
  };
  for (const auto& test_case : cases) {
    base::DictValue claims = Claims();
    claims.Set(test_case.key, test_case.value.Clone());
    EXPECT_EQ(
        ParseTokenResponse(Response(claims), Issuer(), "n-1", Now()).error(),
        test_case.error)
        << test_case.key;
  }
  base::DictValue without_exp = Claims();
  without_exp.Remove("exp");
  EXPECT_EQ(
      ParseTokenResponse(Response(without_exp), Issuer(), "n-1", Now()).error(),
      "invalid_id_token");
}

TEST(OidcTokensTest, RejectsMalformedResponses) {
  EXPECT_EQ(ParseTokenResponse(base::Value(base::ListValue()), Issuer(), "n",
                               Now())
                .error(),
            "invalid_response");
  EXPECT_EQ(
      ParseTokenResponse(base::Value(base::DictValue().Set("id_token", "x")),
                         Issuer(), "n", Now())
          .error(),
      "invalid_response");
  for (const char* id_token : {"nie-jwt", "a.!!!.c", "a.e30x.c"}) {
    EXPECT_EQ(ParseTokenResponse(
                  base::Value(base::DictValue()
                                  .Set("refresh_token", "r")
                                  .Set("id_token", id_token)),
                  Issuer(), "n", Now())
                  .error(),
              "invalid_response")
        << id_token;
  }
}

TEST(OidcTokensTest, ParsesCallbackWithIssuer) {
  const auto params = ParseCallback(
      GURL("https://test.danaco-nexus.pl/oauth/nexus-one/callback?code=k&"
           "state=s&iss=https%3A%2F%2Ftest.danaco-nexus.pl"),
      Issuer());
  ASSERT_TRUE(params.has_value());
  EXPECT_EQ(params->code, "k");
  EXPECT_EQ(params->state, "s");
}

TEST(OidcTokensTest, RejectsCallbackErrorsAndForeignIssuer) {
  const GURL base("https://test.danaco-nexus.pl/oauth/nexus-one/callback");
  EXPECT_EQ(ParseCallback(net::AppendQueryParameter(base, "error",
                                                    "access_denied"),
                          Issuer())
                .error(),
            "access_denied");
  EXPECT_EQ(ParseCallback(net::AppendQueryParameter(base, "error",
                                                    "server_error"),
                          Issuer())
                .error(),
            "authorization_failed");
  EXPECT_EQ(ParseCallback(GURL(base.spec() + "?code=k"), Issuer()).error(),
            "invalid_response");
  EXPECT_EQ(ParseCallback(GURL(base.spec() + "?code=&state=s"), Issuer())
                .error(),
            "invalid_response");
  EXPECT_EQ(ParseCallback(GURL(base.spec() + "?code=k&state=s"), Issuer())
                .error(),
            "issuer_mismatch");
  EXPECT_EQ(ParseCallback(GURL(base.spec() +
                               "?code=k&state=s&iss=https%3A%2F%2Finny.pl"),
                          Issuer())
                .error(),
            "issuer_mismatch");
}

}  // namespace
}  // namespace nexus::oidc
