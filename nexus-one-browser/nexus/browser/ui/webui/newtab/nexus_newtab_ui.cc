// Nexus One — kontroler WebUI strony nowej karty chrome://nexus-newtab (ADR-0034).

#include "nexus/browser/ui/webui/newtab/nexus_newtab_ui.h"

#include "chrome/browser/profiles/profile.h"
#include "chrome/browser/ui/webui/favicon_source.h"
#include "components/favicon_base/favicon_url_parser.h"
#include "content/public/browser/url_data_source.h"
#include "content/public/browser/web_contents.h"
#include "content/public/browser/web_ui.h"
#include "content/public/browser/web_ui_data_source.h"
#include "content/public/common/url_constants.h"
#include "nexus/browser/ui/webui/newtab/nexus_newtab_page_handler.h"
#include "nexus/grit/nexus_strings.h"
#include "nexus/grit/nexus_newtab_resources.h"
#include "nexus/grit/nexus_newtab_resources_map.h"
#include "services/network/public/mojom/content_security_policy.mojom.h"
#include "ui/webui/webui_util.h"

namespace nexus {

NexusNewTabUIConfig::NexusNewTabUIConfig()
    : DefaultWebUIConfig(content::kChromeUIScheme, kNexusNewTabHost) {}

NexusNewTabUIConfig::~NexusNewTabUIConfig() = default;

NexusNewTabUI::NexusNewTabUI(content::WebUI* web_ui)
    : ui::MojoWebUIController(web_ui) {
  Profile* profile = Profile::FromWebUI(web_ui);
  content::WebUIDataSource* source =
      content::WebUIDataSource::CreateAndAdd(profile, kNexusNewTabHost);
  webui::SetupWebUIDataSource(source, kNexusNewtabResources,
                              IDR_NEXUS_NEWTAB_NEXUS_NEWTAB_HTML);
  static constexpr webui::LocalizedString kStrings[] = {
      {"title", IDS_NEXUS_NEWTAB_TITLE},
      {"searchPlaceholder", IDS_NEXUS_NEWTAB_SEARCH_PLACEHOLDER},
      {"searchDisabled", IDS_NEXUS_NEWTAB_SEARCH_DISABLED},
      {"mostVisited", IDS_NEXUS_NEWTAB_MOST_VISITED},
      {"modes", IDS_NEXUS_NEWTAB_MODES},
      {"modeAsk", IDS_NEXUS_NEWTAB_MODE_ASK},
      {"modeWeb", IDS_NEXUS_NEWTAB_MODE_WEB},
      {"askPlaceholder", IDS_NEXUS_NEWTAB_ASK_PLACEHOLDER},
      {"submit", IDS_NEXUS_NEWTAB_SUBMIT},
      {"starters", IDS_NEXUS_NEWTAB_STARTERS},
      {"starterSummarize", IDS_NEXUS_NEWTAB_STARTER_SUMMARIZE},
      {"starterSummarizePrompt", IDS_NEXUS_NEWTAB_STARTER_SUMMARIZE_PROMPT},
      {"starterTranslate", IDS_NEXUS_NEWTAB_STARTER_TRANSLATE},
      {"starterTranslatePrompt", IDS_NEXUS_NEWTAB_STARTER_TRANSLATE_PROMPT},
      {"starterEmail", IDS_NEXUS_NEWTAB_STARTER_EMAIL},
      {"starterEmailPrompt", IDS_NEXUS_NEWTAB_STARTER_EMAIL_PROMPT},
      {"starterPlan", IDS_NEXUS_NEWTAB_STARTER_PLAN},
      {"starterPlanPrompt", IDS_NEXUS_NEWTAB_STARTER_PLAN_PROMPT},
      {"cards", IDS_NEXUS_NEWTAB_CARDS},
      {"workspaceCard", IDS_NEXUS_NEWTAB_WORKSPACE_CARD},
      {"workspaceUntitled", IDS_NEXUS_NEWTAB_WORKSPACE_UNTITLED},
      {"customize", IDS_NEXUS_NEWTAB_CUSTOMIZE},
      {"showClock", IDS_NEXUS_NEWTAB_SHOW_CLOCK},
      {"showTiles", IDS_NEXUS_NEWTAB_SHOW_TILES},
      {"showCards", IDS_NEXUS_NEWTAB_SHOW_CARDS},
      {"profileBusiness", IDS_NEXUS_PROFILE_KIND_BUSINESS},
      {"profileFamily", IDS_NEXUS_PROFILE_KIND_FAMILY},
  };
  source->AddLocalizedStrings(kStrings);
  source->UseStringsJs();
  // Ikony kafelków z lokalnej bazy favicon (chrome://favicon2), bez pobierania z sieci.
  source->OverrideContentSecurityPolicy(
      network::mojom::CSPDirectiveName::ImgSrc,
      "img-src chrome://favicon2 chrome://resources 'self' data:;");
  // Figtree znaku słownego z zasobów strony (ADR-0047).
  source->OverrideContentSecurityPolicy(
      network::mojom::CSPDirectiveName::FontSrc, "font-src 'self';");
  content::URLDataSource::Add(
      profile, std::make_unique<FaviconSource>(
                   profile, chrome::FaviconUrlFormat::kFavicon2));
}

NexusNewTabUI::~NexusNewTabUI() = default;

void NexusNewTabUI::BindInterface(
    mojo::PendingReceiver<nexus_newtab::mojom::PageHandlerFactory> receiver) {
  factory_receiver_.reset();
  factory_receiver_.Bind(std::move(receiver));
}

void NexusNewTabUI::CreatePageHandler(
    mojo::PendingReceiver<nexus_newtab::mojom::PageHandler> receiver) {
  page_handler_ = std::make_unique<NexusNewTabPageHandler>(
      std::move(receiver), Profile::FromWebUI(web_ui()),
      web_ui()->GetWebContents());
}

WEB_UI_CONTROLLER_TYPE_IMPL(NexusNewTabUI)

}  // namespace nexus
