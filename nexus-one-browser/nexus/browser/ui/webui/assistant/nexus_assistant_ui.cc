// Nexus One — kontroler WebUI panelu asystenta chrome://nexus-assistant.top-chrome (ADR-0028).

#include "nexus/browser/ui/webui/assistant/nexus_assistant_ui.h"

#include "chrome/browser/profiles/profile.h"
#include "content/public/browser/web_contents.h"
#include "content/public/browser/web_ui.h"
#include "content/public/browser/web_ui_data_source.h"
#include "content/public/common/url_constants.h"
#include "nexus/browser/ui/webui/assistant/nexus_assistant_page_handler.h"
#include "nexus/grit/nexus_strings.h"
#include "nexus/grit/nexus_assistant_resources.h"
#include "nexus/grit/nexus_assistant_resources_map.h"
#include "ui/webui/webui_util.h"

namespace nexus {

NexusAssistantUIConfig::NexusAssistantUIConfig()
    : DefaultTopChromeWebUIConfig(content::kChromeUIScheme,
                                  kNexusAssistantHost) {}

NexusAssistantUIConfig::~NexusAssistantUIConfig() = default;

NexusAssistantUI::NexusAssistantUI(content::WebUI* web_ui)
    : TopChromeWebUIController(web_ui) {
  content::WebUIDataSource* source = content::WebUIDataSource::CreateAndAdd(
      web_ui->GetWebContents()->GetBrowserContext(), kNexusAssistantHost);
  webui::SetupWebUIDataSource(source, kNexusAssistantResources,
                              IDR_NEXUS_ASSISTANT_NEXUS_ASSISTANT_HTML);
  static constexpr webui::LocalizedString kStrings[] = {
      {"assistantName", IDS_NEXUS_ASSISTANT_NAME},
      {"loading", IDS_NEXUS_ASSISTANT_LOADING},
      {"localMode", IDS_NEXUS_ASSISTANT_LOCAL_MODE},
      {"signinIntro", IDS_NEXUS_ASSISTANT_SIGNIN_INTRO},
      {"signin", IDS_NEXUS_ASSISTANT_SIGNIN},
      {"localModel", IDS_NEXUS_ASSISTANT_LOCAL_MODEL},
      {"newConversation", IDS_NEXUS_ASSISTANT_NEW_CONVERSATION},
      {"conversation", IDS_NEXUS_ASSISTANT_CONVERSATION},
      {"summarize", IDS_NEXUS_ASSISTANT_SUMMARIZE},
      {"translate", IDS_NEXUS_ASSISTANT_TRANSLATE},
      {"summarizeRequest", IDS_NEXUS_ASSISTANT_SUMMARIZE_REQUEST},
      {"translateRequest", IDS_NEXUS_ASSISTANT_TRANSLATE_REQUEST},
      {"prompt", IDS_NEXUS_ASSISTANT_PROMPT},
      {"message", IDS_NEXUS_ASSISTANT_MESSAGE},
      {"stop", IDS_NEXUS_ASSISTANT_STOP},
      {"send", IDS_NEXUS_ASSISTANT_SEND},
      {"errorNotSignedIn", IDS_NEXUS_ASSISTANT_ERROR_NOT_SIGNED_IN},
      {"errorQuota", IDS_NEXUS_ASSISTANT_ERROR_QUOTA},
      {"errorProviderUnavailable", IDS_NEXUS_ASSISTANT_ERROR_PROVIDER_UNAVAILABLE},
      {"errorProvider", IDS_NEXUS_ASSISTANT_ERROR_PROVIDER},
      {"errorPageUnreadable", IDS_NEXUS_ASSISTANT_ERROR_PAGE_UNREADABLE},
      {"errorNoPage", IDS_NEXUS_ASSISTANT_ERROR_NO_PAGE},
      {"errorNetwork", IDS_NEXUS_ASSISTANT_ERROR_NETWORK},
      {"errorBusy", IDS_NEXUS_ASSISTANT_ERROR_BUSY},
      {"errorLocalUnavailable", IDS_NEXUS_ASSISTANT_ERROR_LOCAL_UNAVAILABLE},
      {"errorLocal", IDS_NEXUS_ASSISTANT_ERROR_LOCAL},
      {"errorLocalModelRequired", IDS_NEXUS_ASSISTANT_ERROR_LOCAL_MODEL_REQUIRED},
      {"errorLocalNoModels", IDS_NEXUS_ASSISTANT_ERROR_LOCAL_NO_MODELS},
      {"errorGeneric", IDS_NEXUS_ASSISTANT_ERROR_GENERIC},
  };
  source->AddLocalizedStrings(kStrings);
  source->UseStringsJs();
}

NexusAssistantUI::~NexusAssistantUI() = default;

void NexusAssistantUI::BindInterface(
    mojo::PendingReceiver<nexus_assistant::mojom::PageHandlerFactory>
        receiver) {
  factory_receiver_.reset();
  factory_receiver_.Bind(std::move(receiver));
}

void NexusAssistantUI::CreatePageHandler(
    mojo::PendingRemote<nexus_assistant::mojom::Page> page,
    mojo::PendingReceiver<nexus_assistant::mojom::PageHandler> receiver) {
  page_handler_ = std::make_unique<NexusAssistantPageHandler>(
      std::move(receiver), std::move(page), this,
      Profile::FromWebUI(web_ui()));
}

WEB_UI_CONTROLLER_TYPE_IMPL(NexusAssistantUI)

}  // namespace nexus
