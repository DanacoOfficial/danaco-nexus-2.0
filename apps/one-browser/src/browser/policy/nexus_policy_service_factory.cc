// Nexus One — fabryka NexusPolicyService (usługa tworzona razem z profilem, ADR-0037).

#include "nexus/browser/policy/nexus_policy_service_factory.h"

#include "chrome/browser/policy/profile_policy_connector.h"
#include "chrome/browser/profiles/profile.h"
#include "chrome/browser/signin/identity_manager_factory.h"
#include "nexus/browser/policy/nexus_policy_service.h"

namespace nexus {

// static
NexusPolicyService* NexusPolicyServiceFactory::GetForProfile(Profile* profile) {
  return static_cast<NexusPolicyService*>(
      GetInstance()->GetServiceForBrowserContext(profile, /*create=*/true));
}

// static
NexusPolicyServiceFactory* NexusPolicyServiceFactory::GetInstance() {
  static base::NoDestructor<NexusPolicyServiceFactory> instance;
  return instance.get();
}

NexusPolicyServiceFactory::NexusPolicyServiceFactory()
    : ProfileKeyedServiceFactory(
          "NexusPolicyService",
          // Tylko profile zwykłe: incognito dziedziczy zasady profilu rodzica przez ProfilePolicyConnector.
          ProfileSelections::Builder()
              .WithRegular(ProfileSelection::kOriginalOnly)
              .WithGuest(ProfileSelection::kNone)
              .WithSystem(ProfileSelection::kNone)
              .Build()) {
  DependsOn(IdentityManagerFactory::GetInstance());
}

NexusPolicyServiceFactory::~NexusPolicyServiceFactory() = default;

std::unique_ptr<KeyedService>
NexusPolicyServiceFactory::BuildServiceInstanceForBrowserContext(
    content::BrowserContext* context) const {
  Profile* profile = Profile::FromBrowserContext(context);
  NexusPolicyProvider* provider =
      profile->GetProfilePolicyConnector()->nexus_policy_provider();
  if (!provider) {
    return nullptr;
  }
  return std::make_unique<NexusPolicyService>(
      profile, IdentityManagerFactory::GetForProfile(profile), provider);
}

bool NexusPolicyServiceFactory::ServiceIsCreatedWithBrowserContext() const {
  // Zasady rodzica i organizacji mają obowiązywać od pierwszego okna profilu.
  return true;
}

}  // namespace nexus
