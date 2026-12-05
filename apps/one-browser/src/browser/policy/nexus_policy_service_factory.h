// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/policy/nexus_policy_service_factory.h
// Responsibility:   Implements nexus_policy_service_factory.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — fabryka NexusPolicyService (usługa tworzona razem z profilem, ADR-0037).

#ifndef NEXUS_BROWSER_POLICY_NEXUS_POLICY_SERVICE_FACTORY_H_
#define NEXUS_BROWSER_POLICY_NEXUS_POLICY_SERVICE_FACTORY_H_

#include "base/no_destructor.h"
#include "chrome/browser/profiles/profile_keyed_service_factory.h"

class Profile;

namespace nexus {

class NexusPolicyService;

class NexusPolicyServiceFactory : public ProfileKeyedServiceFactory {
 public:
  static NexusPolicyService* GetForProfile(Profile* profile);
  static NexusPolicyServiceFactory* GetInstance();

  NexusPolicyServiceFactory(const NexusPolicyServiceFactory&) = delete;
  NexusPolicyServiceFactory& operator=(const NexusPolicyServiceFactory&) =
      delete;

 private:
  friend base::NoDestructor<NexusPolicyServiceFactory>;

  NexusPolicyServiceFactory();
  ~NexusPolicyServiceFactory() override;

  // ProfileKeyedServiceFactory:
  std::unique_ptr<KeyedService> BuildServiceInstanceForBrowserContext(
      content::BrowserContext* context) const override;
  bool ServiceIsCreatedWithBrowserContext() const override;
};

}  // namespace nexus

#endif  // NEXUS_BROWSER_POLICY_NEXUS_POLICY_SERVICE_FACTORY_H_

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
