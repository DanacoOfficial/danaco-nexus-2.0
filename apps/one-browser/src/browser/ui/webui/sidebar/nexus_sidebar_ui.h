// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/ui/webui/sidebar/nexus_sidebar_ui.h
// Responsibility:   Implements nexus_sidebar_ui.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — kontroler WebUI panelu Nexus chrome://nexus-sidebar.top-chrome (ADR-0038).

#ifndef NEXUS_BROWSER_UI_WEBUI_SIDEBAR_NEXUS_SIDEBAR_UI_H_
#define NEXUS_BROWSER_UI_WEBUI_SIDEBAR_NEXUS_SIDEBAR_UI_H_

#include <memory>
#include <string_view>

#include "chrome/browser/ui/webui/top_chrome/top_chrome_web_ui_controller.h"
#include "chrome/browser/ui/webui/top_chrome/top_chrome_webui_config.h"
#include "mojo/public/cpp/bindings/pending_receiver.h"
#include "mojo/public/cpp/bindings/receiver.h"
#include "nexus/browser/ui/webui/sidebar/nexus_sidebar.mojom.h"
#include "url/gurl.h"

namespace nexus {

inline constexpr char kNexusSidebarHost[] = "nexus-sidebar.top-chrome";
inline constexpr char kNexusSidebarUrl[] = "chrome://nexus-sidebar.top-chrome/";
// Ten sam interfejs jako pełne strony `nexus://cloud` i `nexus://collections` (wymaganie PRD „Strony wewnętrzne pod `nexus://`”, alias ADR-0029).
inline constexpr char kNexusCloudPageHost[] = "cloud";
inline constexpr char kNexusCollectionsPageHost[] = "collections";

class NexusSidebarPageHandler;
class NexusSidebarUI;

class NexusSidebarUIConfig : public DefaultTopChromeWebUIConfig<NexusSidebarUI> {
 public:
  explicit NexusSidebarUIConfig(std::string_view host = kNexusSidebarHost);
  ~NexusSidebarUIConfig() override;
};

class NexusSidebarUI : public TopChromeWebUIController,
                       public nexus_sidebar::mojom::PageHandlerFactory {
 public:
  NexusSidebarUI(content::WebUI* web_ui, const GURL& url);
  ~NexusSidebarUI() override;

  NexusSidebarUI(const NexusSidebarUI&) = delete;
  NexusSidebarUI& operator=(const NexusSidebarUI&) = delete;

  void BindInterface(
      mojo::PendingReceiver<nexus_sidebar::mojom::PageHandlerFactory> receiver);

  static constexpr std::string_view GetWebUIName() { return "NexusSidebar"; }

 private:
  // nexus_sidebar::mojom::PageHandlerFactory:
  void CreatePageHandler(
      mojo::PendingReceiver<nexus_sidebar::mojom::PageHandler> receiver) override;

  std::unique_ptr<NexusSidebarPageHandler> page_handler_;
  mojo::Receiver<nexus_sidebar::mojom::PageHandlerFactory> factory_receiver_{this};

  WEB_UI_CONTROLLER_TYPE_DECL();
};

}  // namespace nexus

#endif  // NEXUS_BROWSER_UI_WEBUI_SIDEBAR_NEXUS_SIDEBAR_UI_H_

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
