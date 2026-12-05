// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/policy/nexus_policy_service.h
// Responsibility:   Implements nexus_policy_service.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — pobieranie zasad profilu z konta Nexus i przekazywanie ich do NexusPolicyProvider (ADR-0037).
//
// Usługa profilu (KeyedService) tworzona razem z profilem:
//   * przy starcie wczytuje zasady z pamięci podręcznej profilu (`Nexus Profile Policy.json`), aby zasady
//     rodzica albo organizacji obowiązywały od pierwszego okna, zanim odpowie usługa Nexus Account;
//   * po zalogowaniu i co 3 godziny pobiera `GET /v1/browser/profile-policy` z tokenem konta;
//   * po wylogowaniu zdejmuje zasady i usuwa pamięć podręczną.

#ifndef NEXUS_BROWSER_POLICY_NEXUS_POLICY_SERVICE_H_
#define NEXUS_BROWSER_POLICY_NEXUS_POLICY_SERVICE_H_

#include <memory>
#include <optional>
#include <string>

#include "base/files/file_path.h"
#include "base/memory/raw_ptr.h"
#include "base/memory/weak_ptr.h"
#include "base/scoped_observation.h"
#include "base/timer/timer.h"
#include "base/values.h"
#include "components/keyed_service/core/keyed_service.h"
#include "components/signin/public/identity_manager/identity_manager.h"
#include "url/gurl.h"

class GoogleServiceAuthError;
class Profile;

namespace network {
class SimpleURLLoader;
}

namespace signin {
class PrimaryAccountAccessTokenFetcher;
struct AccessTokenInfo;
}

namespace nexus {

class NexusPolicyProvider;

class NexusPolicyService : public KeyedService,
                           public signin::IdentityManager::Observer {
 public:
  NexusPolicyService(Profile* profile,
                     signin::IdentityManager* identity_manager,
                     NexusPolicyProvider* provider);
  ~NexusPolicyService() override;

  NexusPolicyService(const NexusPolicyService&) = delete;
  NexusPolicyService& operator=(const NexusPolicyService&) = delete;

  // Pobiera zasady teraz (logowanie, harmonogram, żądanie z interfejsu).
  void Refresh();

  // Rodzaj profilu z ostatniej odpowiedzi: `personal`, `business`, `family` (pusty — nieznany).
  const std::string& kind() const { return kind_; }
  // Nazwa organizacji profilu firmowego (pusta dla innych rodzajów).
  const std::string& organization_name() const { return organization_name_; }

  // KeyedService:
  void Shutdown() override;

  // signin::IdentityManager::Observer:
  void OnPrimaryAccountChanged(
      const signin::PrimaryAccountChangeEvent& event) override;
  void OnRefreshTokenUpdatedForAccount(
      const CoreAccountInfo& account_info) override;

 private:
  void OnTokenFetched(GoogleServiceAuthError error,
                      signin::AccessTokenInfo info);
  void OnPolicyFetched(std::optional<std::string> body);
  void Apply(const base::DictValue& response, bool persist);
  void Clear();

  raw_ptr<Profile> profile_;
  raw_ptr<signin::IdentityManager> identity_manager_;
  raw_ptr<NexusPolicyProvider> provider_;
  const GURL account_url_;
  const base::FilePath cache_path_;
  std::string kind_;
  std::string organization_name_;
  std::unique_ptr<signin::PrimaryAccountAccessTokenFetcher> token_fetcher_;
  std::unique_ptr<network::SimpleURLLoader> loader_;
  base::RepeatingTimer refresh_timer_;
  base::ScopedObservation<signin::IdentityManager,
                          signin::IdentityManager::Observer>
      identity_observation_{this};
  base::WeakPtrFactory<NexusPolicyService> weak_factory_{this};
};

}  // namespace nexus

#endif  // NEXUS_BROWSER_POLICY_NEXUS_POLICY_SERVICE_H_

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
