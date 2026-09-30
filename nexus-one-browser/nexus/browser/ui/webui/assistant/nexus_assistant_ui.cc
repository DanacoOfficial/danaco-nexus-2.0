// Nexus One — kontroler WebUI panelu asystenta chrome://nexus-assistant.top-chrome (ADR-0028).

#include "nexus/browser/ui/webui/assistant/nexus_assistant_ui.h"

#include "chrome/browser/profiles/profile.h"
#include "content/public/browser/web_contents.h"
#include "content/public/browser/web_ui.h"
#include "content/public/browser/web_ui_data_source.h"
#include "content/public/common/url_constants.h"
#include "nexus/browser/ui/webui/assistant/nexus_assistant_page_handler.h"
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
