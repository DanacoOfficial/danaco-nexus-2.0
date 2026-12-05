// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/ui/webui/workspaces/nexus_workspaces_ui.h
// Responsibility:   Implements nexus_workspaces_ui.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — kontroler WebUI chrome://nexus-workspaces (nexus://workspaces, ADR-0033).

#ifndef NEXUS_BROWSER_UI_WEBUI_WORKSPACES_NEXUS_WORKSPACES_UI_H_
#define NEXUS_BROWSER_UI_WEBUI_WORKSPACES_NEXUS_WORKSPACES_UI_H_

#include <memory>

#include "content/public/browser/webui_config.h"
#include "mojo/public/cpp/bindings/pending_receiver.h"
#include "mojo/public/cpp/bindings/pending_remote.h"
#include "mojo/public/cpp/bindings/receiver.h"
#include "nexus/browser/ui/webui/workspaces/nexus_workspaces.mojom.h"
#include "ui/webui/mojo_web_ui_controller.h"

namespace nexus {

inline constexpr char kNexusWorkspacesHost[] = "nexus-workspaces";

class NexusWorkspacesPageHandler;
class NexusWorkspacesUI;

class NexusWorkspacesUIConfig
    : public content::DefaultWebUIConfig<NexusWorkspacesUI> {
 public:
  NexusWorkspacesUIConfig();
  ~NexusWorkspacesUIConfig() override;
};

class NexusWorkspacesUI : public ui::MojoWebUIController,
                          public nexus_workspaces::mojom::PageHandlerFactory {
 public:
  explicit NexusWorkspacesUI(content::WebUI* web_ui);
  ~NexusWorkspacesUI() override;

  NexusWorkspacesUI(const NexusWorkspacesUI&) = delete;
  NexusWorkspacesUI& operator=(const NexusWorkspacesUI&) = delete;

  void BindInterface(
      mojo::PendingReceiver<nexus_workspaces::mojom::PageHandlerFactory>
          receiver);

 private:
  // nexus_workspaces::mojom::PageHandlerFactory:
  void CreatePageHandler(
      mojo::PendingRemote<nexus_workspaces::mojom::Page> page,
      mojo::PendingReceiver<nexus_workspaces::mojom::PageHandler> receiver)
      override;

  std::unique_ptr<NexusWorkspacesPageHandler> page_handler_;
  mojo::Receiver<nexus_workspaces::mojom::PageHandlerFactory>
      factory_receiver_{this};

  WEB_UI_CONTROLLER_TYPE_DECL();
};

}  // namespace nexus

#endif  // NEXUS_BROWSER_UI_WEBUI_WORKSPACES_NEXUS_WORKSPACES_UI_H_

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
