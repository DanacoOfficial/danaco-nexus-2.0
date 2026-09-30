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

namespace nexus {

inline constexpr char kNexusSidebarHost[] = "nexus-sidebar.top-chrome";
inline constexpr char kNexusSidebarUrl[] = "chrome://nexus-sidebar.top-chrome/";

class NexusSidebarPageHandler;
class NexusSidebarUI;

class NexusSidebarUIConfig : public DefaultTopChromeWebUIConfig<NexusSidebarUI> {
 public:
  NexusSidebarUIConfig();
  ~NexusSidebarUIConfig() override;
};

class NexusSidebarUI : public TopChromeWebUIController,
                       public nexus_sidebar::mojom::PageHandlerFactory {
 public:
  explicit NexusSidebarUI(content::WebUI* web_ui);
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
