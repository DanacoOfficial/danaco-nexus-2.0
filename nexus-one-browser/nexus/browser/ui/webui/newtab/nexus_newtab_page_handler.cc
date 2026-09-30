// Nexus One — obsługa strony nowej karty: kafelki z historii i wyszukiwanie domyślną wyszukiwarką (ADR-0034).

#include "nexus/browser/ui/webui/newtab/nexus_newtab_page_handler.h"

#include <utility>
#include <vector>

#include "base/strings/utf_string_conversions.h"
#include "base/strings/string_util.h"
#include "chrome/browser/history/top_sites_factory.h"
#include "chrome/browser/profiles/profile.h"
#include "chrome/browser/search_engines/template_url_service_factory.h"
#include "components/history/core/browser/top_sites.h"
#include "components/search_engines/template_url.h"
#include "components/search_engines/template_url_service.h"
#include "content/public/browser/navigation_controller.h"
#include "content/public/browser/web_contents.h"
#include "nexus/browser/policy/nexus_policy_service.h"
#include "nexus/browser/policy/nexus_policy_service_factory.h"
#include "ui/base/page_transition_types.h"
#include "url/gurl.h"

namespace nexus {

namespace {

constexpr size_t kMaxTiles = 8;
constexpr size_t kMaxQueryLength = 2048;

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

}  // namespace nexus
