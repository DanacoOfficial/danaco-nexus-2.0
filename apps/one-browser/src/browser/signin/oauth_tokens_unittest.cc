// Nexus One — testy łatki 0015 (ADR-0050): tokeny dostępu wyłącznie dla konsumentów usług Nexusa oraz
// przekazanie zrotowanego tokenu odświeżania z odpowiedzi punktu tokenów do delegata.

#include <map>
#include <memory>
#include <string>
#include <vector>

#include "base/memory/scoped_refptr.h"
#include "base/run_loop.h"
#include "base/test/task_environment.h"
#include "google_apis/gaia/core_account_id.h"
#include "google_apis/gaia/gaia_access_token_fetcher.h"
#include "google_apis/gaia/gaia_urls.h"
#include "google_apis/gaia/google_service_auth_error.h"
#include "google_apis/gaia/oauth2_access_token_manager.h"
#include "services/network/public/cpp/weak_wrapper_shared_url_loader_factory.h"
#include "services/network/test/test_url_loader_factory.h"
#include "testing/gtest/include/gtest/gtest.h"

namespace nexus {
namespace {

class RecordingDelegate : public OAuth2AccessTokenManager::Delegate {
 public:
  explicit RecordingDelegate(network::TestURLLoaderFactory* factory)
      : factory_(base::MakeRefCounted<
                 network::WeakWrapperSharedURLLoaderFactory>(factory)) {}

  std::unique_ptr<OAuth2AccessTokenFetcher> CreateAccessTokenFetcher(
      const CoreAccountId& account_id,
      scoped_refptr<network::SharedURLLoaderFactory> url_loader_factory,
      OAuth2AccessTokenConsumer* consumer,
      const std::string& token_binding_challenge) override {
    return GaiaAccessTokenFetcher::
        CreateExchangeRefreshTokenForAccessTokenInstance(
            consumer, url_loader_factory, refresh_tokens_[account_id]);
  }
  bool HasRefreshToken(const CoreAccountId& account_id) const override {
    return refresh_tokens_.contains(account_id);
  }
  scoped_refptr<network::SharedURLLoaderFactory> GetURLLoaderFactory()
      const override {
    return factory_;
  }
  void OnRefreshTokenRotated(const CoreAccountId& account_id,
                             const std::string& refresh_token) override {
    refresh_tokens_[account_id] = refresh_token;
    rotations_.push_back(refresh_token);
  }

  std::map<CoreAccountId, std::string> refresh_tokens_;
  std::vector<std::string> rotations_;

 private:
  scoped_refptr<network::SharedURLLoaderFactory> factory_;
};

class RecordingConsumer : public OAuth2AccessTokenManager::Consumer {
 public:
  explicit RecordingConsumer(const std::string& id)
      : OAuth2AccessTokenManager::Consumer(id) {}

  void OnGetTokenSuccess(
      const OAuth2AccessTokenManager::Request* request,
      const OAuth2AccessTokenConsumer::TokenResponse& response) override {
    access_token_ = response.access_token;
    run_loop_.Quit();
  }
  void OnGetTokenFailure(const OAuth2AccessTokenManager::Request* request,
                         const GoogleServiceAuthError& error) override {
    error_ = error;
    run_loop_.Quit();
  }

  std::string access_token_;
  GoogleServiceAuthError error_ = GoogleServiceAuthError::AuthErrorNone();
  base::RunLoop run_loop_;
};

class OAuthTokensTest : public testing::Test {
 protected:
  OAuthTokensTest() : delegate_(&factory_), manager_(&delegate_) {
    delegate_.refresh_tokens_[account_] = "odswiezenie-1";
  }

  void Respond(const std::string& body) {
    factory_.AddResponse(GaiaUrls::GetInstance()->oauth2_token_url().spec(),
                         body);
  }

  base::test::TaskEnvironment task_environment_;
  network::TestURLLoaderFactory factory_;
  RecordingDelegate delegate_;
  OAuth2AccessTokenManager manager_;
  const CoreAccountId account_ = CoreAccountId::FromString("konto-nexus");
};

TEST_F(OAuthTokensTest, RefusesConsumersOutsideNexusWithoutNetwork) {
  for (const char* id :
       {"account_capabilities_fetcher", "oauth_multilogin_token_request",
        "extensions_identity_api", "password_leak_detection", "test"}) {
    RecordingConsumer consumer(id);
    auto request = manager_.StartRequest(account_, {"zakres"}, &consumer);
    consumer.run_loop_.Run();
    EXPECT_EQ(consumer.error_.state(),
              GoogleServiceAuthError::SCOPE_LIMITED_UNRECOVERABLE_ERROR)
        << id;
    EXPECT_TRUE(consumer.access_token_.empty());
  }
  EXPECT_EQ(factory_.NumPending(), 0);
  EXPECT_EQ(factory_.total_requests(), 0u);
}

TEST_F(OAuthTokensTest, NexusConsumersGetTokensAndRotationIsStored) {
  Respond(R"({"access_token":"dostep-1","expires_in":900,)"
          R"("refresh_token":"odswiezenie-2"})");
  RecordingConsumer sync("sync");
  auto request = manager_.StartRequest(account_, {"zakres"}, &sync);
  sync.run_loop_.Run();
  EXPECT_EQ(sync.access_token_, "dostep-1");
  EXPECT_EQ(delegate_.rotations_, std::vector<std::string>{"odswiezenie-2"});
  EXPECT_EQ(delegate_.refresh_tokens_[account_], "odswiezenie-2");

  for (const char* id : {"gaia_account_tracker", "force_signin_verifier",
                         "nexus_assistant", "nexus_cloud", "nexus_policy"}) {
    RecordingConsumer consumer(id);
    auto cached = manager_.StartRequest(account_, {"zakres"}, &consumer);
    consumer.run_loop_.Run();
    EXPECT_EQ(consumer.access_token_, "dostep-1") << id;
  }
}

TEST_F(OAuthTokensTest, ResponseWithoutRefreshTokenKeepsStoredToken) {
  Respond(R"({"access_token":"dostep-2","expires_in":900})");
  RecordingConsumer sync("sync");
  auto request = manager_.StartRequest(account_, {"zakres"}, &sync);
  sync.run_loop_.Run();
  EXPECT_EQ(sync.access_token_, "dostep-2");
  EXPECT_TRUE(delegate_.rotations_.empty());
  EXPECT_EQ(delegate_.refresh_tokens_[account_], "odswiezenie-1");
}

TEST_F(OAuthTokensTest, UnknownAccountIsReportedForNexusConsumers) {
  RecordingConsumer sync("sync");
  auto request = manager_.StartRequest(CoreAccountId::FromString("brak"),
                                       {"zakres"}, &sync);
  sync.run_loop_.Run();
  EXPECT_EQ(sync.error_.state(), GoogleServiceAuthError::ACCOUNT_NOT_FOUND);
}

}  // namespace
}  // namespace nexus
