// Nexus One — kontroler WebUI chrome://nexus-signin (ADR-0023).

#include "nexus/browser/ui/webui/signin/nexus_signin_ui.h"

#include "chrome/browser/profiles/profile.h"
#include "content/public/browser/web_contents.h"
#include "content/public/browser/web_ui.h"
#include "content/public/browser/web_ui_data_source.h"
#include "content/public/common/url_constants.h"
#include "nexus/browser/ui/webui/signin/nexus_signin_page_handler.h"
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
