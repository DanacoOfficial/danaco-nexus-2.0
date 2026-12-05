// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/ui/webui/signin/nexus_signin_page_handler.h
// Responsibility:   Implements nexus_signin_page_handler.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — obsługa strony chrome://nexus-signin: logowanie kontem Danaco Nexus (OIDC, ADR-0050) i zasilenie
// profilu kontem Nexusa z synchronizacją (ADR-0023, ADR-0026).

#ifndef NEXUS_BROWSER_UI_WEBUI_SIGNIN_NEXUS_SIGNIN_PAGE_HANDLER_H_
#define NEXUS_BROWSER_UI_WEBUI_SIGNIN_NEXUS_SIGNIN_PAGE_HANDLER_H_

#include <string>

#include "base/memory/raw_ptr.h"
#include "base/scoped_observation.h"
#include "mojo/public/cpp/bindings/pending_receiver.h"
#include "mojo/public/cpp/bindings/pending_remote.h"
#include "mojo/public/cpp/bindings/receiver.h"
#include "mojo/public/cpp/bindings/remote.h"
#include "nexus/browser/signin/nexus_oidc_signin.h"
#include "nexus/browser/ui/webui/signin/nexus_signin.mojom.h"

class Profile;

namespace content {
class WebContents;
}

namespace nexus {

class NexusSigninPageHandler : public nexus_signin::mojom::PageHandler,
                               public NexusOidcSignin::Observer {
 public:
  NexusSigninPageHandler(
      mojo::PendingReceiver<nexus_signin::mojom::PageHandler> receiver,
      mojo::PendingRemote<nexus_signin::mojom::Page> page,
      Profile* profile,
      content::WebContents* web_contents);
  ~NexusSigninPageHandler() override;

  NexusSigninPageHandler(const NexusSigninPageHandler&) = delete;
  NexusSigninPageHandler& operator=(const NexusSigninPageHandler&) = delete;

  // nexus_signin::mojom::PageHandler:
  void GetState(GetStateCallback callback) override;
  void StartSignIn() override;
  void CompleteSignIn(const std::string& sync_passphrase,
                      CompleteSignInCallback callback) override;

  // NexusOidcSignin::Observer:
  void OnAuthorized(const oidc::Account& account) override;
  void OnAuthorizationFailed(const std::string& code) override;

 private:
  mojo::Receiver<nexus_signin::mojom::PageHandler> receiver_;
  mojo::Remote<nexus_signin::mojom::Page> page_;
  raw_ptr<Profile> profile_;
  raw_ptr<content::WebContents> web_contents_;
  base::ScopedObservation<NexusOidcSignin, NexusOidcSignin::Observer>
      observation_{this};
};

}  // namespace nexus

#endif  // NEXUS_BROWSER_UI_WEBUI_SIGNIN_NEXUS_SIGNIN_PAGE_HANDLER_H_

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
