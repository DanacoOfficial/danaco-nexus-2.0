// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/policy/nexus_policy_provider.h
// Responsibility:   Implements nexus_policy_provider.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — dostawca zasad profilu z konta Nexus (organizacja albo rodzina, ADR-0037).
//
// Dostawca należy do ProfilePolicyConnector profilu i nie ma zależności od profilu: zasady ustawia
// NexusPolicyService po pobraniu `GET /v1/browser/profile-policy` (albo z pamięci podręcznej przy starcie).

#ifndef NEXUS_BROWSER_POLICY_NEXUS_POLICY_PROVIDER_H_
#define NEXUS_BROWSER_POLICY_NEXUS_POLICY_PROVIDER_H_

#include "base/values.h"
#include "components/policy/core/common/configuration_policy_provider.h"

namespace nexus {

class NexusPolicyProvider : public policy::ConfigurationPolicyProvider {
 public:
  NexusPolicyProvider();
  ~NexusPolicyProvider() override;

  NexusPolicyProvider(const NexusPolicyProvider&) = delete;
  NexusPolicyProvider& operator=(const NexusPolicyProvider&) = delete;

  // Zasady Chromium w formacie {nazwa zasady: wartość}; zastępują poprzednie. Pusty słownik zdejmuje zasady
  // (np. po wylogowaniu albo usunięciu konta z organizacji).
  void SetPolicies(const base::DictValue& policies);

  // policy::ConfigurationPolicyProvider:
  void RefreshPolicies(policy::PolicyFetchReason reason) override;
};

}  // namespace nexus

#endif  // NEXUS_BROWSER_POLICY_NEXUS_POLICY_PROVIDER_H_

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
