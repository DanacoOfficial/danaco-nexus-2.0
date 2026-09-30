// Nexus One — kontroler WebUI chrome://nexus-signin (ADR-0023).

#include "nexus/browser/ui/webui/signin/nexus_signin_ui.h"

#include "chrome/browser/profiles/profile.h"
#include "content/public/browser/web_contents.h"
#include "content/public/browser/web_ui.h"
#include "content/public/browser/web_ui_data_source.h"
#include "content/public/common/url_constants.h"
#include "nexus/browser/ui/webui/signin/nexus_signin_page_handler.h"
#include "nexus/grit/nexus_strings.h"
#include "nexus/grit/nexus_signin_resources.h"
#include "nexus/grit/nexus_signin_resources_map.h"
#include "ui/webui/webui_util.h"

namespace nexus {

NexusSigninUIConfig::NexusSigninUIConfig()
    : DefaultWebUIConfig(content::kChromeUIScheme, kNexusSigninHost) {}

NexusSigninUIConfig::~NexusSigninUIConfig() = default;

NexusSigninUI::NexusSigninUI(content::WebUI* web_ui)
    : ui::MojoWebUIController(web_ui) {
  content::WebUIDataSource* source = content::WebUIDataSource::CreateAndAdd(
      web_ui->GetWebContents()->GetBrowserContext(), kNexusSigninHost);
  webui::SetupWebUIDataSource(source, kNexusSigninResources,
                              IDR_NEXUS_SIGNIN_NEXUS_SIGNIN_HTML);
  static constexpr webui::LocalizedString kStrings[] = {
      {"pageTitle", IDS_NEXUS_SIGNIN_PAGE_TITLE},
      {"heading", IDS_NEXUS_SIGNIN_HEADING},
      {"intro", IDS_NEXUS_SIGNIN_INTRO},
      {"email", IDS_NEXUS_SIGNIN_EMAIL},
      {"password", IDS_NEXUS_SIGNIN_PASSWORD},
      {"next", IDS_NEXUS_SIGNIN_NEXT},
      {"mfaHeading", IDS_NEXUS_SIGNIN_MFA_HEADING},
      {"mfaHintTotp", IDS_NEXUS_SIGNIN_MFA_HINT_TOTP},
      {"mfaHintBackup", IDS_NEXUS_SIGNIN_MFA_HINT_BACKUP},
      {"code", IDS_NEXUS_SIGNIN_CODE},
      {"confirm", IDS_NEXUS_SIGNIN_CONFIRM},
      {"passphraseHeading", IDS_NEXUS_SIGNIN_PASSPHRASE_HEADING},
      {"passphraseIntro", IDS_NEXUS_SIGNIN_PASSPHRASE_INTRO},
      {"passphrase", IDS_NEXUS_SIGNIN_PASSPHRASE},
      {"turnOnSync", IDS_NEXUS_SIGNIN_TURN_ON_SYNC},
      {"working", IDS_NEXUS_SIGNIN_WORKING},
      {"doneHeading", IDS_NEXUS_SIGNIN_DONE_HEADING},
      {"doneAccount", IDS_NEXUS_SIGNIN_DONE_ACCOUNT},
      {"errorInvalidCredentials", IDS_NEXUS_SIGNIN_ERROR_INVALID_CREDENTIALS},
      {"errorEmailNotVerified", IDS_NEXUS_SIGNIN_ERROR_EMAIL_NOT_VERIFIED},
      {"errorInvalidCode", IDS_NEXUS_SIGNIN_ERROR_INVALID_CODE},
      {"errorCodeExpired", IDS_NEXUS_SIGNIN_ERROR_CODE_EXPIRED},
      {"errorRateLimited", IDS_NEXUS_SIGNIN_ERROR_RATE_LIMITED},
      {"errorNetwork", IDS_NEXUS_SIGNIN_ERROR_NETWORK},
      {"errorAlreadySignedIn", IDS_NEXUS_SIGNIN_ERROR_ALREADY_SIGNED_IN},
      {"errorAccountRejected", IDS_NEXUS_SIGNIN_ERROR_ACCOUNT_REJECTED},
      {"errorPassphraseTooShort", IDS_NEXUS_SIGNIN_ERROR_PASSPHRASE_TOO_SHORT},
      {"errorGeneric", IDS_NEXUS_SIGNIN_ERROR_GENERIC},
  };
  source->AddLocalizedStrings(kStrings);
  source->UseStringsJs();
}

NexusSigninUI::~NexusSigninUI() = default;

void NexusSigninUI::BindInterface(
    mojo::PendingReceiver<nexus_signin::mojom::PageHandlerFactory> receiver) {
  factory_receiver_.reset();
  factory_receiver_.Bind(std::move(receiver));
}

void NexusSigninUI::CreatePageHandler(
    mojo::PendingReceiver<nexus_signin::mojom::PageHandler> receiver) {
  page_handler_ = std::make_unique<NexusSigninPageHandler>(
      std::move(receiver), Profile::FromWebUI(web_ui()));
}

WEB_UI_CONTROLLER_TYPE_IMPL(NexusSigninUI)

}  // namespace nexus
