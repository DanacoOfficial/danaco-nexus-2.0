// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/ui/webui/signin/nexus_signin_ui.h
// Responsibility:   Implements nexus_signin_ui.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — kontroler WebUI chrome://nexus-signin (ADR-0023).

#ifndef NEXUS_BROWSER_UI_WEBUI_SIGNIN_NEXUS_SIGNIN_UI_H_
#define NEXUS_BROWSER_UI_WEBUI_SIGNIN_NEXUS_SIGNIN_UI_H_

#include <memory>

#include "content/public/browser/webui_config.h"
#include "mojo/public/cpp/bindings/pending_receiver.h"
#include "mojo/public/cpp/bindings/pending_remote.h"
#include "mojo/public/cpp/bindings/receiver.h"
#include "nexus/browser/ui/webui/signin/nexus_signin.mojom.h"
#include "ui/webui/mojo_web_ui_controller.h"

namespace nexus {

inline constexpr char kNexusSigninHost[] = "nexus-signin";

class NexusSigninPageHandler;
class NexusSigninUI;

class NexusSigninUIConfig : public content::DefaultWebUIConfig<NexusSigninUI> {
 public:
  NexusSigninUIConfig();
  ~NexusSigninUIConfig() override;
};

class NexusSigninUI : public ui::MojoWebUIController,
                      public nexus_signin::mojom::PageHandlerFactory {
 public:
  explicit NexusSigninUI(content::WebUI* web_ui);
  ~NexusSigninUI() override;

  NexusSigninUI(const NexusSigninUI&) = delete;
  NexusSigninUI& operator=(const NexusSigninUI&) = delete;

  void BindInterface(
      mojo::PendingReceiver<nexus_signin::mojom::PageHandlerFactory> receiver);

 private:
  // nexus_signin::mojom::PageHandlerFactory:
  void CreatePageHandler(
      mojo::PendingRemote<nexus_signin::mojom::Page> page,
      mojo::PendingReceiver<nexus_signin::mojom::PageHandler> receiver)
      override;

  std::unique_ptr<NexusSigninPageHandler> page_handler_;
  mojo::Receiver<nexus_signin::mojom::PageHandlerFactory> factory_receiver_{
      this};

  WEB_UI_CONTROLLER_TYPE_DECL();
};

}  // namespace nexus

#endif  // NEXUS_BROWSER_UI_WEBUI_SIGNIN_NEXUS_SIGNIN_UI_H_

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
