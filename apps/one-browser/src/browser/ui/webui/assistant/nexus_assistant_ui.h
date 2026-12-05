// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/ui/webui/assistant/nexus_assistant_ui.h
// Responsibility:   Implements nexus_assistant_ui.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — kontroler WebUI panelu asystenta chrome://nexus-assistant.top-chrome (ADR-0028).

#ifndef NEXUS_BROWSER_UI_WEBUI_ASSISTANT_NEXUS_ASSISTANT_UI_H_
#define NEXUS_BROWSER_UI_WEBUI_ASSISTANT_NEXUS_ASSISTANT_UI_H_

#include <memory>
#include <string_view>

#include "chrome/browser/ui/webui/top_chrome/top_chrome_web_ui_controller.h"
#include "chrome/browser/ui/webui/top_chrome/top_chrome_webui_config.h"
#include "mojo/public/cpp/bindings/pending_receiver.h"
#include "mojo/public/cpp/bindings/pending_remote.h"
#include "mojo/public/cpp/bindings/receiver.h"
#include "nexus/browser/ui/webui/assistant/nexus_assistant.mojom.h"

namespace nexus {

inline constexpr char kNexusAssistantHost[] = "nexus-assistant.top-chrome";
inline constexpr char kNexusAssistantUrl[] =
    "chrome://nexus-assistant.top-chrome/";

class NexusAssistantPageHandler;
class NexusAssistantUI;

class NexusAssistantUIConfig
    : public DefaultTopChromeWebUIConfig<NexusAssistantUI> {
 public:
  NexusAssistantUIConfig();
  ~NexusAssistantUIConfig() override;
};

class NexusAssistantUI : public TopChromeWebUIController,
                         public nexus_assistant::mojom::PageHandlerFactory {
 public:
  explicit NexusAssistantUI(content::WebUI* web_ui);
  ~NexusAssistantUI() override;

  NexusAssistantUI(const NexusAssistantUI&) = delete;
  NexusAssistantUI& operator=(const NexusAssistantUI&) = delete;

  void BindInterface(
      mojo::PendingReceiver<nexus_assistant::mojom::PageHandlerFactory>
          receiver);

  static constexpr std::string_view GetWebUIName() { return "NexusAssistant"; }

 private:
  // nexus_assistant::mojom::PageHandlerFactory:
  void CreatePageHandler(
      mojo::PendingRemote<nexus_assistant::mojom::Page> page,
      mojo::PendingReceiver<nexus_assistant::mojom::PageHandler> receiver)
      override;

  std::unique_ptr<NexusAssistantPageHandler> page_handler_;
  mojo::Receiver<nexus_assistant::mojom::PageHandlerFactory> factory_receiver_{
      this};

  WEB_UI_CONTROLLER_TYPE_DECL();
};

}  // namespace nexus

#endif  // NEXUS_BROWSER_UI_WEBUI_ASSISTANT_NEXUS_ASSISTANT_UI_H_

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
