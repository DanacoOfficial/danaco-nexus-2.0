// Nexus One — obsługa strony nowej karty: kafelki z historii, wyszukiwanie domyślną wyszukiwarką (ADR-0034),
// pytanie do asystenta i ostatni workspace (ADR-0047), pogoda z Open-Meteo (ADR-0048).

#include "nexus/browser/ui/webui/newtab/nexus_newtab_page_handler.h"

#include <algorithm>
#include <memory>
#include <utility>
#include <vector>

#include "base/strings/string_util.h"
#include "base/strings/utf_string_conversions.h"
#include "base/uuid.h"
#include "chrome/browser/browser_process.h"
#include "chrome/browser/history/top_sites_factory.h"
#include "chrome/browser/profiles/profile.h"
#include "chrome/browser/search_engines/template_url_service_factory.h"
#include "chrome/browser/tab_group_sync/tab_group_sync_service_factory.h"
#include "chrome/browser/ui/browser_window/public/browser_window_interface.h"
#include "chrome/browser/ui/side_panel/side_panel_entry_id.h"
#include "chrome/browser/ui/side_panel/side_panel_enums.h"
#include "chrome/browser/ui/side_panel/side_panel_ui.h"
#include "chrome/browser/ui/tabs/saved_tab_groups/tab_group_action_context_desktop.h"
#include "chrome/browser/ui/webui/webui_embedding_context.h"
#include "components/saved_tab_groups/public/saved_tab_group.h"
#include "components/saved_tab_groups/public/saved_tab_group_tab.h"
#include "components/saved_tab_groups/public/tab_group_sync_service.h"
#include "components/saved_tab_groups/public/types.h"
#include "components/tab_groups/tab_group_color.h"
#include "components/history/core/browser/top_sites.h"
#include "components/search_engines/template_url.h"
#include "components/search_engines/template_url_service.h"
#include "content/public/browser/navigation_controller.h"
#include "content/public/browser/web_contents.h"
#include "nexus/browser/policy/nexus_policy_service.h"
#include "nexus/browser/policy/nexus_policy_service_factory.h"
#include "nexus/browser/ui/webui/assistant/assistant_prompt_queue.h"
#include "nexus/browser/weather/weather_client.h"
#include "nexus/grit/nexus_strings.h"
#include "ui/base/l10n/l10n_util.h"
#include "ui/base/page_transition_types.h"
#include "url/gurl.h"

namespace nexus {

namespace {

constexpr size_t kMaxTiles = 8;
constexpr size_t kMaxQueryLength = 2048;
constexpr size_t kMaxPromptLength = 8000;
constexpr size_t kWorkspaceTabTitles = 3;

const char* ColorName(tab_groups::TabGroupColorId color) {
  switch (color) {
    case tab_groups::TabGroupColorId::kBlue:
      return "blue";
    case tab_groups::TabGroupColorId::kRed:
      return "red";
    case tab_groups::TabGroupColorId::kYellow:
      return "yellow";
    case tab_groups::TabGroupColorId::kGreen:
      return "green";
    case tab_groups::TabGroupColorId::kPink:
      return "pink";
    case tab_groups::TabGroupColorId::kPurple:
      return "purple";
    case tab_groups::TabGroupColorId::kCyan:
      return "cyan";
    case tab_groups::TabGroupColorId::kOrange:
      return "orange";
    case tab_groups::TabGroupColorId::kGrey:
    case tab_groups::TabGroupColorId::kNumEntries:
      return "grey";
  }
}

}  // namespace

NexusNewTabPageHandler::NexusNewTabPageHandler(
    mojo::PendingReceiver<nexus_newtab::mojom::PageHandler> receiver,
    Profile* profile,
    content::WebContents* web_contents)
    : receiver_(this, std::move(receiver)),
      profile_(profile),
      web_contents_(web_contents) {}

NexusNewTabPageHandler::~NexusNewTabPageHandler() = default;

void NexusNewTabPageHandler::GetTiles(GetTilesCallback callback) {
  scoped_refptr<history::TopSites> top_sites =
      TopSitesFactory::GetForProfile(profile_);
  if (!top_sites) {
    std::move(callback).Run({});
    return;
  }
  top_sites->GetMostVisitedURLs(
      base::BindOnce(&NexusNewTabPageHandler::OnMostVisited,
                     weak_factory_.GetWeakPtr(), std::move(callback)));
}

void NexusNewTabPageHandler::OnMostVisited(
    GetTilesCallback callback,
    const history::MostVisitedURLList& urls) {
  std::vector<nexus_newtab::mojom::TilePtr> tiles;
  for (const history::MostVisitedURL& visited : urls) {
    // Tylko strony WWW: kafelek jest zwykłym odnośnikiem, a strony wewnętrzne mają własne skróty.
    if (!visited.url.SchemeIsHTTPOrHTTPS()) {
      continue;
    }
    tiles.push_back(nexus_newtab::mojom::Tile::New(
        base::UTF16ToUTF8(visited.title), visited.url.spec()));
    if (tiles.size() == kMaxTiles) {
      break;
    }
  }
  std::move(callback).Run(std::move(tiles));
}

void NexusNewTabPageHandler::GetSearchEngineName(
    GetSearchEngineNameCallback callback) {
  TemplateURLService* service =
      TemplateURLServiceFactory::GetForProfile(profile_);
  const TemplateURL* engine =
      service ? service->GetDefaultSearchProvider() : nullptr;
  std::move(callback).Run(engine ? base::UTF16ToUTF8(engine->short_name())
                                 : std::string());
}

void NexusNewTabPageHandler::Search(const std::string& query) {
  const std::u16string terms = base::UTF8ToUTF16(
      base::TrimWhitespaceASCII(query, base::TRIM_ALL));
  TemplateURLService* service =
      TemplateURLServiceFactory::GetForProfile(profile_);
  const TemplateURL* engine =
      service ? service->GetDefaultSearchProvider() : nullptr;
  if (terms.empty() || query.size() > kMaxQueryLength || !engine) {
    return;
  }
  const GURL url(engine->url_ref().ReplaceSearchTerms(
      TemplateURLRef::SearchTermsArgs(terms), service->search_terms_data()));
  // Wyłącznie adres wyszukiwarki z ustawień profilu — strona nie wskazuje celu nawigacji.
  if (!url.is_valid() || !url.SchemeIsHTTPOrHTTPS()) {
    return;
  }
  web_contents_->GetController().LoadURL(
      url, content::Referrer(), ui::PAGE_TRANSITION_GENERATED, std::string());
}

void NexusNewTabPageHandler::GetProfileKind(GetProfileKindCallback callback) {
  NexusPolicyService* service =
      NexusPolicyServiceFactory::GetForProfile(profile_);
  if (!service) {
    std::move(callback).Run(std::string(), std::string());
    return;
  }
  std::move(callback).Run(service->kind(), service->organization_name());
}

void NexusNewTabPageHandler::AskAssistant(const std::string& prompt) {
  const std::string text(base::TrimWhitespaceASCII(prompt, base::TRIM_ALL));
  BrowserWindowInterface* browser =
      webui::GetBrowserWindowInterface(web_contents_);
  SidePanelUI* side_panel = browser ? SidePanelUI::From(browser) : nullptr;
  if (text.empty() || text.size() > kMaxPromptLength || !side_panel) {
    return;
  }
  AssistantPromptQueue::GetForProfile(profile_)->Push(text);
  side_panel->Show(SidePanelEntryId::kAssistant,
                   SidePanelOpenTrigger::kNewTabPage);
}

void NexusNewTabPageHandler::GetWorkspace(GetWorkspaceCallback callback) {
  tab_groups::TabGroupSyncService* service =
      tab_groups::TabGroupSyncServiceFactory::GetForProfile(profile_);
  if (!service) {
    std::move(callback).Run(nullptr);
    return;
  }
  const std::vector<tab_groups::SavedTabGroup> groups = service->GetAllGroups();
  const auto latest = std::ranges::max_element(
      groups, {}, [](const tab_groups::SavedTabGroup& group) {
        return group.update_time();
      });
  if (latest == groups.end()) {
    std::move(callback).Run(nullptr);
    return;
  }
  auto workspace = nexus_newtab::mojom::Workspace::New();
  workspace->id = latest->saved_guid().AsLowercaseString();
  workspace->title = base::UTF16ToUTF8(latest->title());
  workspace->color = ColorName(latest->color());
  workspace->tab_count_label =
      base::UTF16ToUTF8(l10n_util::GetPluralStringFUTF16(
          IDS_NEXUS_WORKSPACES_TAB_COUNT, latest->saved_tabs().size()));
  for (const tab_groups::SavedTabGroupTab& tab : latest->saved_tabs()) {
    if (workspace->tab_titles.size() == kWorkspaceTabTitles) {
      break;
    }
    workspace->tab_titles.push_back(base::UTF16ToUTF8(tab.title()));
  }
  std::move(callback).Run(std::move(workspace));
}

void NexusNewTabPageHandler::OpenWorkspace(const std::string& id) {
  const base::Uuid uuid = base::Uuid::ParseLowercase(id);
  BrowserWindowInterface* browser =
      webui::GetBrowserWindowInterface(web_contents_);
  tab_groups::TabGroupSyncService* service =
      tab_groups::TabGroupSyncServiceFactory::GetForProfile(profile_);
  if (!uuid.is_valid() || !browser || !service) {
    return;
  }
  service->OpenTabGroup(
      uuid, std::make_unique<tab_groups::TabGroupActionContextDesktop>(
                browser, tab_groups::OpeningSource::kOpenedFromRevisitUi));
}

void NexusNewTabPageHandler::SearchCities(const std::string& query,
                                          SearchCitiesCallback callback) {
  // Język nazw miast: kod języka interfejsu bez regionu („pl-PL” → „pl”).
  const std::string& locale = g_browser_process->GetApplicationLocale();
  weather::WeatherClient::GetForProfile(profile_)->SearchCities(
      query, locale.substr(0, locale.find('-')),
      base::BindOnce([](std::vector<weather::City> cities) {
        std::vector<nexus_newtab::mojom::CityPtr> result;
        for (weather::City& city : cities) {
          result.push_back(nexus_newtab::mojom::City::New(
              std::move(city.name), std::move(city.region),
              std::move(city.country), city.latitude, city.longitude));
        }
        return result;
      }).Then(std::move(callback)));
}

void NexusNewTabPageHandler::GetWeather(double latitude,
                                        double longitude,
                                        GetWeatherCallback callback) {
  weather::WeatherClient::GetForProfile(profile_)->GetConditions(
      latitude, longitude,
      base::BindOnce([](std::optional<weather::Conditions> conditions) {
        return conditions ? nexus_newtab::mojom::Weather::New(
                                conditions->temperature, conditions->code,
                                std::move(conditions->rain_from))
                          : nullptr;
      }).Then(std::move(callback)));
}

}  // namespace nexus
