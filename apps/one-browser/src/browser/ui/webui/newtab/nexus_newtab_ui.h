// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/ui/webui/newtab/nexus_newtab_ui.h
// Responsibility:   Implements nexus_newtab_ui.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — kontroler WebUI strony nowej karty chrome://nexus-newtab (ADR-0034).

#ifndef NEXUS_BROWSER_UI_WEBUI_NEWTAB_NEXUS_NEWTAB_UI_H_
#define NEXUS_BROWSER_UI_WEBUI_NEWTAB_NEXUS_NEWTAB_UI_H_

#include <memory>

#include "content/public/browser/webui_config.h"
#include "mojo/public/cpp/bindings/pending_receiver.h"
#include "mojo/public/cpp/bindings/receiver.h"
#include "nexus/common/nexus_url_constants.h"
#include "nexus/browser/ui/webui/newtab/nexus_newtab.mojom.h"
#include "ui/webui/mojo_web_ui_controller.h"

namespace nexus {

inline constexpr char kNexusNewTabURL[] = "chrome://nexus-newtab/";

class NexusNewTabPageHandler;
class NexusNewTabUI;

class NexusNewTabUIConfig : public content::DefaultWebUIConfig<NexusNewTabUI> {
 public:
  NexusNewTabUIConfig();
  ~NexusNewTabUIConfig() override;
};

class NexusNewTabUI : public ui::MojoWebUIController,
                      public nexus_newtab::mojom::PageHandlerFactory {
 public:
  explicit NexusNewTabUI(content::WebUI* web_ui);
  ~NexusNewTabUI() override;

  NexusNewTabUI(const NexusNewTabUI&) = delete;
  NexusNewTabUI& operator=(const NexusNewTabUI&) = delete;

  void BindInterface(
      mojo::PendingReceiver<nexus_newtab::mojom::PageHandlerFactory> receiver);

 private:
  // nexus_newtab::mojom::PageHandlerFactory:
  void CreatePageHandler(
      mojo::PendingReceiver<nexus_newtab::mojom::PageHandler> receiver)
      override;

  std::unique_ptr<NexusNewTabPageHandler> page_handler_;
  mojo::Receiver<nexus_newtab::mojom::PageHandlerFactory> factory_receiver_{
      this};

  WEB_UI_CONTROLLER_TYPE_DECL();
};

}  // namespace nexus

#endif  // NEXUS_BROWSER_UI_WEBUI_NEWTAB_NEXUS_NEWTAB_UI_H_

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
