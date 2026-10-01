// Nexus One — pobieranie zasad profilu z konta Nexus i przekazywanie ich do NexusPolicyProvider (ADR-0037).

#include "nexus/browser/policy/nexus_policy_service.h"

#include <utility>

#include "base/files/file_util.h"
#include "base/files/important_file_writer.h"
#include "base/json/json_reader.h"
#include "base/json/json_writer.h"
#include "base/logging.h"
#include "base/task/thread_pool.h"
#include "chrome/browser/profiles/profile.h"
#include "components/signin/public/base/consent_level.h"
#include "components/signin/public/base/oauth_consumer_id.h"
#include "components/signin/public/identity_manager/access_token_info.h"
#include "components/signin/public/identity_manager/primary_account_access_token_fetcher.h"
#include "components/signin/public/identity_manager/primary_account_change_event.h"
#include "google_apis/gaia/gaia_urls.h"
#include "google_apis/gaia/google_service_auth_error.h"
#include "net/http/http_request_headers.h"
#include "net/http/http_response_headers.h"
#include "net/traffic_annotation/network_traffic_annotation.h"
#include "nexus/browser/policy/nexus_policy_provider.h"
#include "services/network/public/cpp/resource_request.h"
#include "services/network/public/cpp/shared_url_loader_factory.h"
#include "services/network/public/cpp/simple_url_loader.h"
#include "services/network/public/mojom/url_response_head.mojom.h"

namespace nexus {

namespace {

constexpr char kCacheFileName[] = "Nexus Profile Policy.json";
constexpr base::TimeDelta kRefreshInterval = base::Hours(3);
constexpr size_t kMaxResponseBytes = 256 * 1024;

constexpr net::NetworkTrafficAnnotationTag kTrafficAnnotation =
    net::DefineNetworkTrafficAnnotation("nexus_profile_policy", R"(
      semantics {
        sender: "Nexus One profile policy"
        description:
          "Fetches the browser policies of the signed-in Nexus account: the "
          "organization policies for work accounts and the parent's settings "
          "for child accounts."
        trigger: "Sign-in with a Nexus account and every three hours."
        data: "The account access token."
        destination: OTHER
        destination_other: "Nexus Account service."
      }
      policy {
        cookies_allowed: NO
        setting: "Signing out of the Nexus account stops the requests."
        policy_exception_justification: "Required to apply account policies."
      })");

std::optional<base::DictValue> ReadCache(const base::FilePath& path) {
  std::string content;
  if (!base::ReadFileToStringWithMaxSize(path, &content, kMaxResponseBytes)) {
    return std::nullopt;
  }
  std::optional<base::Value> value =
      base::JSONReader::Read(content, base::JSON_PARSE_RFC);
  if (!value || !value->is_dict()) {
    return std::nullopt;
  }
  return std::move(*value).TakeDict();
}

}  // namespace

NexusPolicyService::NexusPolicyService(Profile* profile,
                                       signin::IdentityManager* identity_manager,
                                       NexusPolicyProvider* provider)
    : profile_(profile),
      identity_manager_(identity_manager),
      provider_(provider),
      account_url_(GaiaUrls::GetInstance()->google_apis_origin_url()),
      cache_path_(profile->GetPath().AppendASCII(kCacheFileName)) {
  // Zasady z poprzedniej sesji obowiązują od startu (mały plik, odczyt synchroniczny przy tworzeniu profilu).
  if (identity_manager_->HasPrimaryAccount(signin::ConsentLevel::kSignin)) {
    if (std::optional<base::DictValue> cached = ReadCache(cache_path_)) {
      Apply(*cached, /*persist=*/false);
    }
  }
  identity_observation_.Observe(identity_manager_);
  refresh_timer_.Start(FROM_HERE, kRefreshInterval,
                       base::BindRepeating(&NexusPolicyService::Refresh,
                                           base::Unretained(this)));
  Refresh();
}

NexusPolicyService::~NexusPolicyService() = default;

void NexusPolicyService::Shutdown() {
  refresh_timer_.Stop();
  identity_observation_.Reset();
  token_fetcher_.reset();
  loader_.reset();
}

void NexusPolicyService::Refresh() {
  if (!identity_manager_->HasPrimaryAccount(signin::ConsentLevel::kSignin) ||
      token_fetcher_ || loader_) {
    return;
  }
  VLOG(1) << "Nexus profile policy: refresh";
  token_fetcher_ = std::make_unique<signin::PrimaryAccountAccessTokenFetcher>(
      signin::OAuthConsumerId::kNexusPolicy, identity_manager_,
      base::BindOnce(&NexusPolicyService::OnTokenFetched,
                     weak_factory_.GetWeakPtr()),
      signin::PrimaryAccountAccessTokenFetcher::Mode::kWaitUntilAvailable,
      signin::ConsentLevel::kSignin);
}

void NexusPolicyService::OnTokenFetched(GoogleServiceAuthError error,
                                        signin::AccessTokenInfo info) {
  token_fetcher_.reset();
  if (error.state() != GoogleServiceAuthError::NONE) {
    VLOG(1) << "Nexus profile policy: token error " << error.ToString();
    return;
  }
  auto request = std::make_unique<network::ResourceRequest>();
  request->url = account_url_.Resolve("/v1/browser/profile-policy");
  request->credentials_mode = network::mojom::CredentialsMode::kOmit;
  request->headers.SetHeader(net::HttpRequestHeaders::kAccept,
                             "application/json");
  request->headers.SetHeader(net::HttpRequestHeaders::kAuthorization,
                             "Bearer " + info.token);
  loader_ =
      network::SimpleURLLoader::Create(std::move(request), kTrafficAnnotation);
  loader_->DownloadToString(
      profile_->GetURLLoaderFactory().get(),
      base::BindOnce(&NexusPolicyService::OnPolicyFetched,
                     weak_factory_.GetWeakPtr()),
      kMaxResponseBytes);
}

void NexusPolicyService::OnPolicyFetched(std::optional<std::string> body) {
  const bool ok = loader_->ResponseInfo() && loader_->ResponseInfo()->headers &&
                  loader_->ResponseInfo()->headers->response_code() == 200;
  loader_.reset();
  VLOG(1) << "Nexus profile policy: fetched, ok=" << ok;
  if (!ok || !body) {
    // Błąd sieci albo usługi: zostają zasady ostatnio pobrane (bez zdejmowania ograniczeń).
    return;
  }
  std::optional<base::Value> value =
      base::JSONReader::Read(*body, base::JSON_PARSE_RFC);
  if (value && value->is_dict()) {
    Apply(value->GetDict(), /*persist=*/true);
  }
}

void NexusPolicyService::Apply(const base::DictValue& response, bool persist) {
  const std::string* kind = response.FindString("kind");
  const base::DictValue* policies = response.FindDict("policies");
  if (!kind || !policies) {
    return;
  }
  kind_ = *kind;
  VLOG(1) << "Nexus profile policy: kind=" << kind_
          << " policies=" << policies->size();
  const std::string* organization =
      response.FindStringByDottedPath("organization.name");
  organization_name_ = organization ? *organization : std::string();
  provider_->SetPolicies(*policies);
  if (persist) {
    base::ThreadPool::PostTask(
        FROM_HERE, {base::MayBlock(), base::TaskPriority::BEST_EFFORT},
        base::BindOnce(
            [](base::FilePath path, std::string content) {
              base::ImportantFileWriter::WriteFileAtomically(path, content);
            },
            cache_path_, base::WriteJson(response).value_or("{}")));
  }
}

void NexusPolicyService::Clear() {
  kind_.clear();
  organization_name_.clear();
  provider_->SetPolicies(base::DictValue());
  base::ThreadPool::PostTask(
      FROM_HERE, {base::MayBlock(), base::TaskPriority::BEST_EFFORT},
      base::BindOnce(base::IgnoreResult(&base::DeleteFile), cache_path_));
}

void NexusPolicyService::OnPrimaryAccountChanged(
    const signin::PrimaryAccountChangeEvent& event) {
  switch (event.GetEventTypeFor(signin::ConsentLevel::kSignin)) {
    case signin::PrimaryAccountChangeEvent::Type::kSet:
      Refresh();
      break;
    case signin::PrimaryAccountChangeEvent::Type::kCleared:
      token_fetcher_.reset();
      loader_.reset();
      Clear();
      break;
    case signin::PrimaryAccountChangeEvent::Type::kNone:
      break;
  }
}

void NexusPolicyService::OnRefreshTokenUpdatedForAccount(
    const CoreAccountInfo& account_info) {
  // Poświadczenie konta dostępne po logowaniu na chrome://nexus-signin — pierwsze pobranie zasad.
  if (kind_.empty()) {
    Refresh();
  }
}

}  // namespace nexus
