// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/signin/oidc_callback_throttle.h
// Responsibility:   Implements oidc_callback_throttle.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — przechwycenie powrotu z autoryzacji Nexusa (`<wystawca>/oauth/nexus-one/callback`, ADR-0050):
// kod trafia do `NexusOidcSignin` w procesie przeglądarki, nawigacja jest przerywana, a karta zamykana.

#ifndef NEXUS_BROWSER_SIGNIN_OIDC_CALLBACK_THROTTLE_H_
#define NEXUS_BROWSER_SIGNIN_OIDC_CALLBACK_THROTTLE_H_

#include "content/public/browser/navigation_throttle.h"

namespace content {
class NavigationThrottleRegistry;
}

namespace nexus {

class OidcCallbackThrottle : public content::NavigationThrottle {
 public:
  // Dodaje przechwycenie dla nawigacji ramki głównej.
  static void MaybeCreateAndAdd(content::NavigationThrottleRegistry& registry);

  explicit OidcCallbackThrottle(content::NavigationThrottleRegistry& registry);
  OidcCallbackThrottle(const OidcCallbackThrottle&) = delete;
  OidcCallbackThrottle& operator=(const OidcCallbackThrottle&) = delete;
  ~OidcCallbackThrottle() override;

  // content::NavigationThrottle:
  ThrottleCheckResult WillStartRequest() override;
  ThrottleCheckResult WillRedirectRequest() override;
  const char* GetNameForLogging() override;

 private:
  ThrottleCheckResult Check();
};

}  // namespace nexus

#endif  // NEXUS_BROWSER_SIGNIN_OIDC_CALLBACK_THROTTLE_H_

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
