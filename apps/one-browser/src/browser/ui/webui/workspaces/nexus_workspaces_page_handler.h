// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/ui/webui/workspaces/nexus_workspaces_page_handler.h
// Responsibility:   Implements nexus_workspaces_page_handler.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — obsługa strony Workspaces: zapisane grupy kart (TabGroupSyncService) i bieżące okno (ADR-0033).

#ifndef NEXUS_BROWSER_UI_WEBUI_WORKSPACES_NEXUS_WORKSPACES_PAGE_HANDLER_H_
#define NEXUS_BROWSER_UI_WEBUI_WORKSPACES_NEXUS_WORKSPACES_PAGE_HANDLER_H_

#include <string>

#include "base/memory/raw_ptr.h"
#include "base/scoped_observation.h"
#include "components/saved_tab_groups/public/tab_group_sync_service.h"
#include "mojo/public/cpp/bindings/pending_receiver.h"
#include "mojo/public/cpp/bindings/pending_remote.h"
#include "mojo/public/cpp/bindings/receiver.h"
#include "mojo/public/cpp/bindings/remote.h"
#include "nexus/browser/ui/webui/workspaces/nexus_workspaces.mojom.h"

class BrowserWindowInterface;

namespace content {
class WebContents;
}

namespace nexus {

class NexusWorkspacesPageHandler
    : public nexus_workspaces::mojom::PageHandler,
      public tab_groups::TabGroupSyncService::Observer {
 public:
  NexusWorkspacesPageHandler(
      mojo::PendingReceiver<nexus_workspaces::mojom::PageHandler> receiver,
      mojo::PendingRemote<nexus_workspaces::mojom::Page> page,
      content::WebContents* web_contents,
      tab_groups::TabGroupSyncService* service);
  ~NexusWorkspacesPageHandler() override;

  NexusWorkspacesPageHandler(const NexusWorkspacesPageHandler&) = delete;
  NexusWorkspacesPageHandler& operator=(const NexusWorkspacesPageHandler&) =
      delete;

  // nexus_workspaces::mojom::PageHandler:
  void GetWorkspaces(GetWorkspacesCallback callback) override;
  void OpenWorkspace(const std::string& id) override;
  void DeleteWorkspace(const std::string& id) override;
  void SaveCurrentWindow(const std::string& title,
                         SaveCurrentWindowCallback callback) override;

  // tab_groups::TabGroupSyncService::Observer:
  void OnInitialized() override;
  void OnTabGroupAdded(const tab_groups::SavedTabGroup& group,
                       tab_groups::TriggerSource source) override;
  void OnTabGroupUpdated(const tab_groups::SavedTabGroup& group,
                         tab_groups::TriggerSource source) override;
  void OnTabGroupRemoved(const tab_groups::LocalTabGroupID& local_id,
                         tab_groups::TriggerSource source) override;
  void OnTabGroupRemoved(const base::Uuid& sync_id,
                         tab_groups::TriggerSource source) override;
  void OnWillBeDestroyed() override;

 private:
  BrowserWindowInterface* Browser() const;

  mojo::Receiver<nexus_workspaces::mojom::PageHandler> receiver_;
  mojo::Remote<nexus_workspaces::mojom::Page> page_;
  raw_ptr<content::WebContents> web_contents_;
  raw_ptr<tab_groups::TabGroupSyncService> service_;
  base::ScopedObservation<tab_groups::TabGroupSyncService,
                          tab_groups::TabGroupSyncService::Observer>
      observation_{this};
};

}  // namespace nexus

#endif  // NEXUS_BROWSER_UI_WEBUI_WORKSPACES_NEXUS_WORKSPACES_PAGE_HANDLER_H_

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
