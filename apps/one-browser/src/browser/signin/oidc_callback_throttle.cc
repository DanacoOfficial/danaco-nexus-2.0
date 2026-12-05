// Nexus One — przechwycenie powrotu z autoryzacji Nexusa (ADR-0050).

#include "nexus/browser/signin/oidc_callback_throttle.h"

#include <memory>

#include "base/functional/bind.h"
#include "base/task/sequenced_task_runner.h"
#include "chrome/browser/profiles/profile.h"
#include "content/public/browser/navigation_handle.h"
#include "content/public/browser/navigation_throttle_registry.h"
#include "content/public/browser/web_contents.h"
#include "nexus/browser/signin/nexus_oidc_signin.h"
#include "nexus/browser/signin/oidc_tokens.h"

namespace nexus {

// static
void OidcCallbackThrottle::MaybeCreateAndAdd(
    content::NavigationThrottleRegistry& registry) {
  if (registry.GetNavigationHandle().IsInPrimaryMainFrame()) {
    registry.AddThrottle(std::make_unique<OidcCallbackThrottle>(registry));
  }
}

OidcCallbackThrottle::OidcCallbackThrottle(
    content::NavigationThrottleRegistry& registry)
    : content::NavigationThrottle(registry) {}

OidcCallbackThrottle::~OidcCallbackThrottle() = default;

content::NavigationThrottle::ThrottleCheckResult
OidcCallbackThrottle::WillStartRequest() {
  return Check();
}

content::NavigationThrottle::ThrottleCheckResult
OidcCallbackThrottle::WillRedirectRequest() {
  return Check();
}

const char* OidcCallbackThrottle::GetNameForLogging() {
  return "NexusOidcCallbackThrottle";
}

content::NavigationThrottle::ThrottleCheckResult OidcCallbackThrottle::Check() {
  const GURL& url = navigation_handle()->GetURL();
  const GURL callback = oidc::CallbackUrl(NexusOidcSignin::Issuer());
  if (url.DeprecatedGetOriginAsURL() != callback.DeprecatedGetOriginAsURL() ||
      url.path() != callback.path()) {
    return PROCEED;
  }
  content::WebContents* web_contents = navigation_handle()->GetWebContents();
  Profile* profile =
      Profile::FromBrowserContext(web_contents->GetBrowserContext());
  if (!NexusOidcSignin::GetForProfile(profile)->HandleCallback(url)) {
    // Brak logowania w toku: strona powrotu Nexusa wyświetla się normalnie.
    return PROCEED;
  }
  // Karta autoryzacji spełniła zadanie; zamknięcie po zakończeniu obsługi nawigacji.
  base::SequencedTaskRunner::GetCurrentDefault()->PostTask(
      FROM_HERE, base::BindOnce(&content::WebContents::ClosePage,
                                web_contents->GetWeakPtr()));
  return CANCEL_AND_IGNORE;
}

}  // namespace nexus
