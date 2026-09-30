// Nexus One — kontroler WebUI chrome://nexus-workspaces (nexus://workspaces, ADR-0033).

#include "nexus/browser/ui/webui/workspaces/nexus_workspaces_ui.h"

#include "chrome/browser/profiles/profile.h"
#include "chrome/browser/tab_group_sync/tab_group_sync_service_factory.h"
#include "content/public/browser/web_contents.h"
#include "content/public/browser/web_ui.h"
#include "content/public/browser/web_ui_data_source.h"
#include "content/public/common/url_constants.h"
#include "nexus/browser/ui/webui/workspaces/nexus_workspaces_page_handler.h"
#include "nexus/grit/nexus_workspaces_resources.h"
#include "nexus/grit/nexus_workspaces_resources_map.h"
#include "ui/webui/webui_util.h"

namespace nexus {

NexusWorkspacesUIConfig::NexusWorkspacesUIConfig()
    : DefaultWebUIConfig(content::kChromeUIScheme, kNexusWorkspacesHost) {}

NexusWorkspacesUIConfig::~NexusWorkspacesUIConfig() = default;

NexusWorkspacesUI::NexusWorkspacesUI(content::WebUI* web_ui)
    : ui::MojoWebUIController(web_ui) {
  content::WebUIDataSource* source = content::WebUIDataSource::CreateAndAdd(
      web_ui->GetWebContents()->GetBrowserContext(), kNexusWorkspacesHost);
  webui::SetupWebUIDataSource(source, kNexusWorkspacesResources,
                              IDR_NEXUS_WORKSPACES_NEXUS_WORKSPACES_HTML);
}

NexusWorkspacesUI::~NexusWorkspacesUI() = default;

void NexusWorkspacesUI::BindInterface(
    mojo::PendingReceiver<nexus_workspaces::mojom::PageHandlerFactory>
        receiver) {
  factory_receiver_.reset();
  factory_receiver_.Bind(std::move(receiver));
}

void NexusWorkspacesUI::CreatePageHandler(
    mojo::PendingRemote<nexus_workspaces::mojom::Page> page,
    mojo::PendingReceiver<nexus_workspaces::mojom::PageHandler> receiver) {
  tab_groups::TabGroupSyncService* service =
      tab_groups::TabGroupSyncServiceFactory::GetForProfile(
          Profile::FromWebUI(web_ui()));
  if (!service) {
    return;
  }
  page_handler_ = std::make_unique<NexusWorkspacesPageHandler>(
      std::move(receiver), std::move(page), web_ui()->GetWebContents(),
      service);
}

WEB_UI_CONTROLLER_TYPE_IMPL(NexusWorkspacesUI)

}  // namespace nexus
