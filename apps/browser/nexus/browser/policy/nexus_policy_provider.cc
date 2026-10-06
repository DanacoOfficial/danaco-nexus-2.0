// Nexus One — dostawca zasad profilu z konta Nexus (organizacja albo rodzina, ADR-0037).

#include "nexus/browser/policy/nexus_policy_provider.h"

#include "components/policy/core/common/policy_bundle.h"
#include "components/policy/core/common/policy_map.h"
#include "components/policy/core/common/policy_namespace.h"
#include "components/policy/core/common/policy_types.h"

namespace nexus {

NexusPolicyProvider::NexusPolicyProvider() = default;

NexusPolicyProvider::~NexusPolicyProvider() = default;

void NexusPolicyProvider::SetPolicies(const base::DictValue& policies) {
  policy::PolicyBundle bundle;
  policy::PolicyMap& map = bundle.Get(
      policy::PolicyNamespace(policy::POLICY_DOMAIN_CHROME, std::string()));
  for (const auto [name, value] : policies) {
    // Zasady konta obowiązują użytkownika profilu i nie mogą być zmienione w ustawieniach (MANDATORY).
    map.Set(name, policy::POLICY_LEVEL_MANDATORY, policy::POLICY_SCOPE_USER,
            policy::POLICY_SOURCE_CLOUD, value.Clone(), nullptr);
  }
  UpdatePolicy(std::move(bundle));
}

void NexusPolicyProvider::RefreshPolicies(policy::PolicyFetchReason reason) {
  // Odświeżenie wykonuje NexusPolicyService (harmonogram i zmiana konta); dostawca publikuje stan bieżący.
  UpdatePolicy(policies().Clone());
}

}  // namespace nexus
