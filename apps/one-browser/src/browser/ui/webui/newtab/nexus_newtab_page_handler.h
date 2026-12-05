// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/ui/webui/newtab/nexus_newtab_page_handler.h
// Responsibility:   Implements nexus_newtab_page_handler.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — obsługa strony nowej karty: kafelki z historii i wyszukiwanie domyślną wyszukiwarką (ADR-0034).

#ifndef NEXUS_BROWSER_UI_WEBUI_NEWTAB_NEXUS_NEWTAB_PAGE_HANDLER_H_
#define NEXUS_BROWSER_UI_WEBUI_NEWTAB_NEXUS_NEWTAB_PAGE_HANDLER_H_

#include <string>

#include "base/memory/raw_ptr.h"
#include "base/memory/weak_ptr.h"
#include "components/history/core/browser/history_types.h"
#include "mojo/public/cpp/bindings/pending_receiver.h"
#include "mojo/public/cpp/bindings/receiver.h"
#include "nexus/browser/ui/webui/newtab/nexus_newtab.mojom.h"

class Profile;

namespace content {
class WebContents;
}

namespace nexus {

class NexusNewTabPageHandler : public nexus_newtab::mojom::PageHandler {
 public:
  NexusNewTabPageHandler(
      mojo::PendingReceiver<nexus_newtab::mojom::PageHandler> receiver,
      Profile* profile,
      content::WebContents* web_contents);
  ~NexusNewTabPageHandler() override;

  NexusNewTabPageHandler(const NexusNewTabPageHandler&) = delete;
  NexusNewTabPageHandler& operator=(const NexusNewTabPageHandler&) = delete;

  // nexus_newtab::mojom::PageHandler:
  void GetTiles(GetTilesCallback callback) override;
  void GetSearchEngineName(GetSearchEngineNameCallback callback) override;
  void Search(const std::string& query) override;
  void GetProfileKind(GetProfileKindCallback callback) override;
  void AskAssistant(const std::string& prompt) override;
  void GetWorkspace(GetWorkspaceCallback callback) override;
  void OpenWorkspace(const std::string& id) override;
  void SearchCities(const std::string& query,
                    SearchCitiesCallback callback) override;
  void GetWeather(double latitude,
                  double longitude,
                  GetWeatherCallback callback) override;

 private:
  void OnMostVisited(GetTilesCallback callback,
                     const history::MostVisitedURLList& urls);

  mojo::Receiver<nexus_newtab::mojom::PageHandler> receiver_;
  raw_ptr<Profile> profile_;
  raw_ptr<content::WebContents> web_contents_;
  base::WeakPtrFactory<NexusNewTabPageHandler> weak_factory_{this};
};

}  // namespace nexus

#endif  // NEXUS_BROWSER_UI_WEBUI_NEWTAB_NEXUS_NEWTAB_PAGE_HANDLER_H_

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
