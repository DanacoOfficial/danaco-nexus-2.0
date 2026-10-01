// Nexus One — obsługa strony chrome://nexus-signin: logowanie kontem Danaco Nexus (OIDC, ADR-0050) i zasilenie
// profilu kontem Nexusa z synchronizacją (ADR-0023, ADR-0026).

#include "nexus/browser/ui/webui/signin/nexus_signin_page_handler.h"

#include <optional>
#include <utility>

#include "base/functional/bind.h"
#include "base/logging.h"
#include "base/scoped_observation.h"
#include "base/task/sequenced_task_runner.h"
#include "chrome/browser/profiles/profile.h"
#include "chrome/browser/signin/identity_manager_factory.h"
#include "chrome/browser/sync/sync_service_factory.h"
#include "chrome/browser/ui/webui/webui_embedding_context.h"
#include "components/signin/public/base/signin_metrics.h"
#include "components/signin/public/identity_manager/accounts_mutator.h"
#include "components/signin/public/identity_manager/identity_manager.h"
#include "components/signin/public/identity_manager/primary_account_mutator.h"
#include "components/sync/service/sync_service.h"
#include "components/sync/service/sync_service_observer.h"
#include "components/sync/service/sync_user_settings.h"
#include "content/public/browser/web_contents.h"
#include "google_apis/gaia/gaia_id.h"

namespace nexus {

namespace {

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

}  // namespace

NexusSigninPageHandler::NexusSigninPageHandler(
    mojo::PendingReceiver<nexus_signin::mojom::PageHandler> receiver,
    mojo::PendingRemote<nexus_signin::mojom::Page> page,
    Profile* profile,
    content::WebContents* web_contents)
    : receiver_(this, std::move(receiver)),
      page_(std::move(page)),
      profile_(profile),
      web_contents_(web_contents) {
  observation_.Observe(NexusOidcSignin::GetForProfile(profile_));
}

NexusSigninPageHandler::~NexusSigninPageHandler() = default;

void NexusSigninPageHandler::GetState(GetStateCallback callback) {
  signin::IdentityManager* identity_manager =
      IdentityManagerFactory::GetForProfile(profile_);
  auto state = nexus_signin::mojom::SigninState::New();
  if (identity_manager->HasPrimaryAccount(signin::ConsentLevel::kSignin)) {
    state->signed_in_email =
        identity_manager->GetPrimaryAccountInfo(signin::ConsentLevel::kSignin)
            .email;
  }
  if (const auto& authorized =
          NexusOidcSignin::GetForProfile(profile_)->authorized()) {
    state->authorized_email = authorized->account.email;
  }
  std::move(callback).Run(std::move(state));
}

void NexusSigninPageHandler::StartSignIn() {
  if (BrowserWindowInterface* browser =
          webui::GetBrowserWindowInterface(web_contents_)) {
    NexusOidcSignin::GetForProfile(profile_)->Start(browser);
  }
}

void NexusSigninPageHandler::OnAuthorized(const oidc::Account& account) {
  page_->OnAuthorized(account.email);
}

void NexusSigninPageHandler::OnAuthorizationFailed(const std::string& code) {
  page_->OnAuthorizationFailed(code);
}

void NexusSigninPageHandler::CompleteSignIn(
    const std::string& sync_passphrase,
    CompleteSignInCallback callback) {
  if (sync_passphrase.size() < 12) {
    std::move(callback).Run(StepFailure("passphrase_too_short"));
    return;
  }
  signin::IdentityManager* identity_manager =
      IdentityManagerFactory::GetForProfile(profile_);
  if (identity_manager->HasPrimaryAccount(signin::ConsentLevel::kSignin)) {
    std::move(callback).Run(StepFailure("already_signed_in"));
    return;
  }
  std::optional<oidc::SignInResult> authorized =
      NexusOidcSignin::GetForProfile(profile_)->TakeAuthorized();
  if (!authorized) {
    std::move(callback).Run(StepFailure("not_logged_in"));
    return;
  }
  signin::AccountsMutator* accounts = identity_manager->GetAccountsMutator();
  if (!accounts) {
    std::move(callback).Run(StepFailure("unsupported"));
    return;
  }
  // `sub` konta Nexusa pełni rolę identyfikatora Gaia; token odświeżania przechowuje delegat tokenów Chromium
  // (szyfrowanie OSCrypt), a zrotowane tokeny zapisuje łatka 0015 (ADR-0050).
  const CoreAccountId core_account_id = accounts->AddOrUpdateAccount(
      GaiaId(authorized->account.sub), authorized->account.email,
      authorized->refresh_token,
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
    SyncPassphraseSetter::Start(sync_service, sync_passphrase);
  }
  std::move(callback).Run(nexus_signin::mojom::StepResult::New(true, std::nullopt));
}

}  // namespace nexus
