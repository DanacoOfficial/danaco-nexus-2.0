// Nexus One — obsługa strony chrome://nexus-signin: logowanie w Nexus Account z procesu przeglądarki i zasilenie
// profilu kontem Nexus (ADR-0023, ADR-0026).

#include "nexus/browser/ui/webui/signin/nexus_signin_page_handler.h"

#include <algorithm>
#include <utility>

#include "base/json/json_reader.h"
#include "base/json/json_writer.h"
#include "base/location.h"
#include "base/logging.h"
#include "base/scoped_observation.h"
#include "base/strings/string_util.h"
#include "base/task/sequenced_task_runner.h"
#include "build/build_config.h"
#include "chrome/browser/profiles/profile.h"
#include "chrome/browser/signin/identity_manager_factory.h"
#include "chrome/browser/sync/sync_service_factory.h"
#include "components/signin/public/base/signin_metrics.h"
#include "components/signin/public/identity_manager/accounts_mutator.h"
#include "components/signin/public/identity_manager/identity_manager.h"
#include "components/signin/public/identity_manager/primary_account_mutator.h"
#include "components/sync/service/sync_service.h"
#include "components/sync/service/sync_service_observer.h"
#include "components/sync/service/sync_user_settings.h"
#include "components/version_info/version_info.h"
#include "google_apis/gaia/gaia_id.h"
#include "google_apis/gaia/gaia_urls.h"
#include "net/http/http_request_headers.h"
#include "net/http/http_response_headers.h"
#include "net/traffic_annotation/network_traffic_annotation.h"
#include "services/network/public/cpp/resource_request.h"
#include "services/network/public/cpp/shared_url_loader_factory.h"
#include "services/network/public/cpp/simple_url_loader.h"
#include "services/network/public/mojom/url_response_head.mojom.h"

namespace nexus {

namespace {

// Odpowiedzi Account są małe (tokeny, poświadczenie, problem+json).
constexpr size_t kMaxResponseBytes = 64 * 1024;

constexpr net::NetworkTrafficAnnotationTag kTrafficAnnotation =
    net::DefineNetworkTrafficAnnotation("nexus_signin", R"(
      semantics {
        sender: "Nexus One sign-in page"
        description:
          "Signs the user in to their Nexus account (password and two-step "
          "verification) and requests a device credential used by sync."
        trigger: "The user submits the form on chrome://nexus-signin."
        data: "E-mail or username, password, one-time code, device name."
        destination: OTHER
        destination_other: "Nexus Account service."
      }
      policy {
        cookies_allowed: NO
        setting: "Only sent when the user signs in on chrome://nexus-signin."
        policy_exception_justification: "User-initiated sign-in."
      })");

nexus_signin::mojom::StepResultPtr StepFailure(const std::string& code) {
  return nexus_signin::mojom::StepResult::New(false, code);
}

// Ustawia frazę synchronizacji, gdy silnik Sync jest gotowy: na urządzeniu, na którym konto ma już frazę
// (Nigori z serwera wymaga odszyfrowania) — odszyfrowanie; na pierwszym urządzeniu — ustawienie frazy
// (ADR-0014). Obiekt usuwa się sam po wykonaniu zadania albo zamknięciu usługi.
class SyncPassphraseSetter : public syncer::SyncServiceObserver {
 public:
  static void Start(syncer::SyncService* sync_service, std::string passphrase) {
    // Własność przechodzi na obiekt; zwolnienie w Finish().
    auto* setter = new SyncPassphraseSetter(std::move(passphrase));
    setter->observation_.Observe(sync_service);
    setter->OnStateChanged(sync_service);
  }

  SyncPassphraseSetter(const SyncPassphraseSetter&) = delete;
  SyncPassphraseSetter& operator=(const SyncPassphraseSetter&) = delete;
  // Publiczny dla DeleteSoon; obiekt jest usuwany wyłącznie przez Finish().
  ~SyncPassphraseSetter() override = default;

  // syncer::SyncServiceObserver:
  void OnStateChanged(syncer::SyncService* sync_service) override {
    if (finished_ || !sync_service->IsEngineInitialized()) {
      return;
    }
    syncer::SyncUserSettings* settings = sync_service->GetUserSettings();
    if (settings->IsPassphraseRequired()) {
      if (!settings->SetDecryptionPassphrase(passphrase_)) {
        LOG(WARNING) << "Nexus: fraza synchronizacji nie pasuje do konta";
      }
      Finish();
    } else if (sync_service->GetTransportState() ==
               syncer::SyncService::TransportState::ACTIVE) {
      if (!settings->IsUsingExplicitPassphrase()) {
        settings->SetEncryptionPassphrase(passphrase_);
      }
      Finish();
    }
  }

  void OnSyncShutdown(syncer::SyncService* sync_service) override { Finish(); }

 private:
  explicit SyncPassphraseSetter(std::string passphrase)
      : passphrase_(std::move(passphrase)) {}

  void Finish() {
    if (finished_) {
      return;
    }
    finished_ = true;
    observation_.Reset();
    // Usunięcie po powrocie z wywołania obserwatora.
    base::SequencedTaskRunner::GetCurrentDefault()->DeleteSoon(FROM_HERE, this);
  }

  std::string passphrase_;
  bool finished_ = false;
  base::ScopedObservation<syncer::SyncService, syncer::SyncServiceObserver>
      observation_{this};
};

const std::string* FindString(const std::optional<base::DictValue>& body,
                              std::string_view path) {
  return body ? body->FindStringByDottedPath(path) : nullptr;
}

}  // namespace

NexusSigninPageHandler::ApiResponse::ApiResponse() = default;
NexusSigninPageHandler::ApiResponse::ApiResponse(ApiResponse&&) = default;
NexusSigninPageHandler::ApiResponse&
NexusSigninPageHandler::ApiResponse::operator=(ApiResponse&&) = default;
NexusSigninPageHandler::ApiResponse::~ApiResponse() = default;

NexusSigninPageHandler::NexusSigninPageHandler(
    mojo::PendingReceiver<nexus_signin::mojom::PageHandler> receiver,
    Profile* profile)
    : receiver_(this, std::move(receiver)),
      profile_(profile),
      account_url_(GaiaUrls::GetInstance()->google_apis_origin_url()) {}

NexusSigninPageHandler::~NexusSigninPageHandler() = default;

void NexusSigninPageHandler::GetState(GetStateCallback callback) {
  signin::IdentityManager* identity_manager =
      IdentityManagerFactory::GetForProfile(profile_);
  std::optional<std::string> signed_in_email;
  if (identity_manager->HasPrimaryAccount(signin::ConsentLevel::kSignin)) {
    signed_in_email =
        identity_manager->GetPrimaryAccountInfo(signin::ConsentLevel::kSignin)
            .email;
  }
  std::move(callback).Run(
      nexus_signin::mojom::SigninState::New(std::move(signed_in_email)));
}

base::DictValue NexusSigninPageHandler::DeviceDict() const {
#if BUILDFLAG(IS_WIN)
  constexpr char kPlatform[] = "windows";
  constexpr char kPlatformName[] = "Windows";
#elif BUILDFLAG(IS_MAC)
  constexpr char kPlatform[] = "macos";
  constexpr char kPlatformName[] = "macOS";
#else
  constexpr char kPlatform[] = "linux";
  constexpr char kPlatformName[] = "Linux";
#endif
  return base::DictValue()
      .Set("name", std::string("Nexus One · ") + kPlatformName)
      .Set("platform", kPlatform)
      .Set("clientVersion", std::string(version_info::GetVersionNumber()));
}

void NexusSigninPageHandler::Post(const std::string& path,
                                  base::DictValue body,
                                  const std::string& access_token,
                                  ApiCallback callback) {
  if (loader_) {
    ApiResponse busy;
    busy.error = "busy";
    std::move(callback).Run(std::move(busy));
    return;
  }
  auto request = std::make_unique<network::ResourceRequest>();
  request->url = account_url_.Resolve(path);
  request->method = net::HttpRequestHeaders::kPostMethod;
  request->credentials_mode = network::mojom::CredentialsMode::kOmit;
  request->headers.SetHeader(net::HttpRequestHeaders::kAccept,
                             "application/json");
  if (!access_token.empty()) {
    request->headers.SetHeader(net::HttpRequestHeaders::kAuthorization,
                               "Bearer " + access_token);
  }
  loader_ = network::SimpleURLLoader::Create(std::move(request),
                                             kTrafficAnnotation);
  loader_->AttachStringForUpload(base::WriteJson(body).value_or("{}"),
                                 "application/json");
  loader_->SetAllowHttpErrorResults(true);
  loader_->DownloadToString(
      profile_->GetURLLoaderFactory().get(),
      base::BindOnce(&NexusSigninPageHandler::OnPostComplete,
                     weak_factory_.GetWeakPtr(), std::move(callback)),
      kMaxResponseBytes);
}

void NexusSigninPageHandler::OnPostComplete(
    ApiCallback callback,
    std::optional<std::string> response_body) {
  int status = 0;
  if (loader_->ResponseInfo() && loader_->ResponseInfo()->headers) {
    status = loader_->ResponseInfo()->headers->response_code();
  }
  loader_.reset();
  if (!response_body || status == 0) {
    ApiResponse failure;
    failure.error = "network";
    std::move(callback).Run(std::move(failure));
    return;
  }
  // Parser JSON Chromium jest napisany w Rust (bezpieczny pamięciowo) — treść z sieci może być parsowana
  // w procesie przeglądarki.
  ApiResponse response;
  response.status = status;
  response.body = base::JSONReader::ReadDict(*response_body,
                                            base::JSON_PARSE_RFC);
  if (status < 200 || status >= 300) {
    const std::string* code = FindString(response.body, "code");
    response.error = code ? *code : "error";
  } else if (!response.body) {
    response.error = "invalid_response";
  }
  std::move(callback).Run(std::move(response));
}

void NexusSigninPageHandler::Login(const std::string& identifier,
                                   const std::string& password,
                                   LoginCallback callback) {
  challenge_id_.clear();
  access_token_.clear();
  Post("/v1/auth/login",
       base::DictValue()
           .Set("identifier", identifier)
           .Set("password", password)
           .Set("device", DeviceDict()),
       /*access_token=*/std::string(),
       base::BindOnce(&NexusSigninPageHandler::OnLogin,
                      weak_factory_.GetWeakPtr(), std::move(callback)));
}

void NexusSigninPageHandler::OnLogin(LoginCallback callback,
                                     ApiResponse response) {
  auto result = nexus_signin::mojom::LoginResult::New();
  if (response.error) {
    result->error = response.error;
    std::move(callback).Run(std::move(result));
    return;
  }
  if (response.body->FindBool("mfaRequired").value_or(false)) {
    const std::string* challenge = FindString(response.body, "challengeId");
    if (!challenge) {
      result->error = "invalid_response";
      std::move(callback).Run(std::move(result));
      return;
    }
    challenge_id_ = *challenge;
    if (const base::ListValue* methods = response.body->FindList("methods")) {
      for (const base::Value& method : *methods) {
        if (method.is_string()) {
          result->mfa_methods.push_back(method.GetString());
        }
      }
    }
    result->mfa_required = true;
    result->success = true;
    std::move(callback).Run(std::move(result));
    return;
  }
  const std::string* token = FindString(response.body, "tokens.accessToken");
  if (!token) {
    result->error = "invalid_response";
  } else {
    access_token_ = *token;
    result->success = true;
  }
  std::move(callback).Run(std::move(result));
}

void NexusSigninPageHandler::SubmitMfaCode(const std::string& code,
                                           SubmitMfaCodeCallback callback) {
  if (challenge_id_.empty()) {
    std::move(callback).Run(StepFailure("mfa_challenge_expired"));
    return;
  }
  // Kod TOTP ma 6 cyfr; dłuższy kod to kod zapasowy.
  const bool totp = code.size() == 6 && std::ranges::all_of(code, [](char c) {
                      return base::IsAsciiDigit(c);
                    });
  Post(totp ? "/v1/auth/mfa/totp" : "/v1/auth/mfa/recovery",
       base::DictValue().Set("challengeId", challenge_id_).Set("code", code),
       /*access_token=*/std::string(),
       base::BindOnce(&NexusSigninPageHandler::OnMfa,
                      weak_factory_.GetWeakPtr(), std::move(callback)));
}

void NexusSigninPageHandler::OnMfa(SubmitMfaCodeCallback callback,
                                   ApiResponse response) {
  if (response.error) {
    std::move(callback).Run(StepFailure(*response.error));
    return;
  }
  const std::string* token = FindString(response.body, "accessToken");
  if (!token) {
    std::move(callback).Run(StepFailure("invalid_response"));
    return;
  }
  challenge_id_.clear();
  access_token_ = *token;
  std::move(callback).Run(nexus_signin::mojom::StepResult::New(true, std::nullopt));
}

void NexusSigninPageHandler::CompleteSignIn(
    const std::string& sync_passphrase,
    CompleteSignInCallback callback) {
  if (access_token_.empty()) {
    std::move(callback).Run(StepFailure("not_logged_in"));
    return;
  }
  if (sync_passphrase.size() < 12) {
    std::move(callback).Run(StepFailure("passphrase_too_short"));
    return;
  }
  if (IdentityManagerFactory::GetForProfile(profile_)->HasPrimaryAccount(
          signin::ConsentLevel::kSignin)) {
    std::move(callback).Run(StepFailure("already_signed_in"));
    return;
  }
  Post("/v1/me/browser-credentials",
       base::DictValue().Set("device", DeviceDict()), access_token_,
       base::BindOnce(&NexusSigninPageHandler::OnCredential,
                      weak_factory_.GetWeakPtr(), sync_passphrase,
                      std::move(callback)));
}

void NexusSigninPageHandler::OnCredential(std::string sync_passphrase,
                                          CompleteSignInCallback callback,
                                          ApiResponse response) {
  if (response.error) {
    std::move(callback).Run(StepFailure(*response.error));
    return;
  }
  const std::string* credential = FindString(response.body, "credential");
  const std::string* account_id = FindString(response.body, "accountId");
  const std::string* email = FindString(response.body, "email");
  if (!credential || !account_id || !email) {
    std::move(callback).Run(StepFailure("invalid_response"));
    return;
  }
  access_token_.clear();
  signin::IdentityManager* identity_manager =
      IdentityManagerFactory::GetForProfile(profile_);
  signin::AccountsMutator* accounts = identity_manager->GetAccountsMutator();
  if (!accounts) {
    std::move(callback).Run(StepFailure("unsupported"));
    return;
  }
  // Identyfikator konta Nexus pełni rolę identyfikatora Gaia; token odświeżania to poświadczenie urządzenia,
  // przechowywane przez delegata tokenów Chromium (szyfrowanie OSCrypt).
  const CoreAccountId core_account_id = accounts->AddOrUpdateAccount(
      GaiaId(*account_id), *email, *credential,
      /*is_under_advanced_protection=*/false,
      signin_metrics::AccessPoint::kSettings,
      signin_metrics::SourceForRefreshTokenOperation::kUnknown);
  const signin::PrimaryAccountMutator::PrimaryAccountError error =
      identity_manager->GetPrimaryAccountMutator()->SetPrimaryAccount(
          core_account_id, signin::ConsentLevel::kSync,
          signin_metrics::AccessPoint::kSettings);
  if (error != signin::PrimaryAccountMutator::PrimaryAccountError::kNoError) {
    accounts->RemoveAccount(
        core_account_id,
        signin_metrics::SourceForRefreshTokenOperation::kUnknown);
    std::move(callback).Run(StepFailure("primary_account_rejected"));
    return;
  }
  if (syncer::SyncService* sync_service =
          SyncServiceFactory::GetForProfile(profile_)) {
    sync_service->GetUserSettings()->SetInitialSyncFeatureSetupComplete();
    SyncPassphraseSetter::Start(sync_service, std::move(sync_passphrase));
  }
  std::move(callback).Run(nexus_signin::mojom::StepResult::New(true, std::nullopt));
}

}  // namespace nexus
