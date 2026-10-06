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
