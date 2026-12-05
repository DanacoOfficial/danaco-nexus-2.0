// Nexus One — logowanie przeglądarki kontem Danaco Nexus (ADR-0050).

#include "nexus/browser/signin/nexus_oidc_signin.h"

#include <utility>

#include "base/command_line.h"
#include "base/json/json_reader.h"
#include "base/strings/escape.h"
#include "base/strings/strcat.h"
#include "build/build_config.h"
#include "chrome/browser/profiles/profile.h"
#include "chrome/browser/signin/chrome_device_id_helper.h"
#include "chrome/browser/ui/browser_window/public/browser_window_interface.h"
#include "net/base/load_flags.h"
#include "net/base/url_util.h"
#include "net/http/http_request_headers.h"
#include "net/traffic_annotation/network_traffic_annotation.h"
#include "nexus/build/nexus_urls.h"
#include "services/network/public/cpp/resource_request.h"
#include "services/network/public/cpp/shared_url_loader_factory.h"
#include "services/network/public/cpp/simple_url_loader.h"
#include "ui/base/window_open_disposition.h"

namespace nexus {

namespace {

const char kUserDataKey[] = "nexus_oidc_signin";
const char kIssuerSwitch[] = "nexus-oidc-issuer";
constexpr size_t kMaxResponseBytes = 64 * 1024;
// Czas na zalogowanie się na stronie Nexusa (logowanie, MFA, passkey).
constexpr base::TimeDelta kAuthorizationLifetime = base::Minutes(15);

constexpr net::NetworkTrafficAnnotationTag kTrafficAnnotation =
    net::DefineNetworkTrafficAnnotation("nexus_oidc_signin", R"(
      semantics {
        sender: "Nexus One sign-in"
        description:
          "Exchanges the authorization code from the Danaco Nexus sign-in "
          "page for the account tokens of this browser (OpenID Connect, "
          "PKCE)."
        trigger: "The user signs in with a Nexus account."
        data: "Authorization code, PKCE verifier, client identifier."
        destination: OTHER
        destination_other: "Danaco Nexus OpenID provider."
      }
      policy {
        cookies_allowed: NO
        setting: "Only on user-initiated sign-in."
        policy_exception_justification: "User-initiated sign-in."
      })");

std::string DeviceName() {
#if BUILDFLAG(IS_WIN)
  constexpr char kPlatformName[] = "Windows";
#elif BUILDFLAG(IS_MAC)
  constexpr char kPlatformName[] = "macOS";
#else
  constexpr char kPlatformName[] = "Linux";
#endif
  return base::StrCat({"Nexus One · ", kPlatformName});
}

}  // namespace

// static
NexusOidcSignin* NexusOidcSignin::GetForProfile(Profile* profile) {
  auto* signin =
      static_cast<NexusOidcSignin*>(profile->GetUserData(kUserDataKey));
  if (!signin) {
    auto created = std::make_unique<NexusOidcSignin>(profile);
    signin = created.get();
    profile->SetUserData(kUserDataKey, std::move(created));
  }
  return signin;
}

// static
GURL NexusOidcSignin::Issuer() {
  const base::CommandLine* command_line =
      base::CommandLine::ForCurrentProcess();
  const GURL issuer(command_line->HasSwitch(kIssuerSwitch)
                        ? command_line->GetSwitchValueASCII(kIssuerSwitch)
                        : BUILDFLAG(DANACO_NEXUS_2_OIDC_ISSUER));
  return issuer;
}

NexusOidcSignin::NexusOidcSignin(Profile* profile) : profile_(profile) {}
NexusOidcSignin::~NexusOidcSignin() = default;

void NexusOidcSignin::Start(BrowserWindowInterface* browser) {
  loader_.reset();
  authorized_.reset();
  pending_ = Pending{oidc::NewAuthorizationRequest(), base::TimeTicks::Now()};
  browser->OpenGURL(
      oidc::AuthorizationUrl(Issuer(), pending_->request,
                             GetSigninScopedDeviceIdForProfile(profile_),
                             DeviceName()),
      WindowOpenDisposition::NEW_FOREGROUND_TAB);
}

bool NexusOidcSignin::HandleCallback(const GURL& url) {
  if (!pending_) {
    return false;
  }
  Pending pending = std::move(*pending_);
  pending_.reset();
  if (base::TimeTicks::Now() - pending.started > kAuthorizationLifetime) {
    Fail("authorization_expired");
    return true;
  }
  base::expected<oidc::CallbackParams, std::string> params =
      oidc::ParseCallback(url, Issuer());
  if (!params.has_value()) {
    Fail(params.error());
  } else if (params->state != pending.request.state) {
    Fail("state_mismatch");
  } else {
    Exchange(params->code, std::move(pending.request));
  }
  return true;
}

void NexusOidcSignin::Exchange(const std::string& code,
                               oidc::AuthorizationRequest request) {
  const GURL issuer = Issuer();
  auto resource = std::make_unique<network::ResourceRequest>();
  resource->url = issuer.Resolve("/oauth/token");
  resource->method = net::HttpRequestHeaders::kPostMethod;
  resource->credentials_mode = network::mojom::CredentialsMode::kOmit;
  resource->load_flags = net::LOAD_DISABLE_CACHE;
  resource->headers.SetHeader(net::HttpRequestHeaders::kAccept,
                              "application/json");
  std::string form;
  for (const auto& [key, value] :
       {std::pair<std::string, std::string>{"grant_type",
                                            "authorization_code"},
        {"code", code},
        {"redirect_uri", oidc::CallbackUrl(issuer).spec()},
        {"client_id", oidc::kClientId},
        {"code_verifier", request.code_verifier}}) {
    base::StrAppend(&form, {form.empty() ? "" : "&", key, "=",
                            base::EscapeQueryParamValue(value, true)});
  }
  loader_ = network::SimpleURLLoader::Create(std::move(resource),
                                             kTrafficAnnotation);
  loader_->AttachStringForUpload(form, "application/x-www-form-urlencoded");
  loader_->SetAllowHttpErrorResults(true);
  loader_->DownloadToString(
      profile_->GetURLLoaderFactory().get(),
      base::BindOnce(&NexusOidcSignin::OnExchanged, weak_factory_.GetWeakPtr(),
                     std::move(request.nonce)),
      kMaxResponseBytes);
}

void NexusOidcSignin::OnExchanged(std::string nonce,
                                  std::optional<std::string> body) {
  loader_.reset();
  // Parser JSON Chromium jest napisany w Rust — treść z sieci może być parsowana w procesie przeglądarki.
  const std::optional<base::Value> json =
      body ? base::JSONReader::Read(*body, base::JSON_PARSE_RFC)
           : std::nullopt;
  if (!json) {
    Fail("network");
    return;
  }
  base::expected<oidc::SignInResult, std::string> result =
      oidc::ParseTokenResponse(*json, Issuer(), nonce, base::Time::Now());
  if (!result.has_value()) {
    const base::DictValue* dict = json->GetIfDict();
    const std::string* error = dict ? dict->FindString("error") : nullptr;
    Fail(error ? *error : result.error());
    return;
  }
  authorized_ = std::move(result.value());
  for (Observer& observer : observers_) {
    observer.OnAuthorized(authorized_->account);
  }
}

void NexusOidcSignin::Fail(const std::string& code) {
  for (Observer& observer : observers_) {
    observer.OnAuthorizationFailed(code);
  }
}

std::optional<oidc::SignInResult> NexusOidcSignin::TakeAuthorized() {
  return std::exchange(authorized_, std::nullopt);
}

void NexusOidcSignin::AddObserver(Observer* observer) {
  observers_.AddObserver(observer);
}

void NexusOidcSignin::RemoveObserver(Observer* observer) {
  observers_.RemoveObserver(observer);
}

}  // namespace nexus
