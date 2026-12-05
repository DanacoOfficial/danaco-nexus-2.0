// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/signin/nexus_oidc_signin.h
// Responsibility:   Implements nexus_oidc_signin.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — logowanie przeglądarki kontem Danaco Nexus (OIDC authorization code + PKCE, ADR-0050): karta
// z autoryzacją Nexusa, przechwycenie powrotu (`OidcCallbackThrottle`) i wymiana kodu w procesie przeglądarki.
// Wynik (konto i token odświeżania) czeka w pamięci profilu na frazę synchronizacji ze strony logowania.

#ifndef NEXUS_BROWSER_SIGNIN_NEXUS_OIDC_SIGNIN_H_
#define NEXUS_BROWSER_SIGNIN_NEXUS_OIDC_SIGNIN_H_

#include <memory>
#include <optional>
#include <string>

#include "base/memory/raw_ptr.h"
#include "base/memory/weak_ptr.h"
#include "base/observer_list.h"
#include "base/observer_list_types.h"
#include "base/supports_user_data.h"
#include "base/time/time.h"
#include "nexus/browser/signin/oidc_tokens.h"
#include "url/gurl.h"

class BrowserWindowInterface;
class Profile;

namespace network {
class SimpleURLLoader;
}

namespace nexus {

class NexusOidcSignin : public base::SupportsUserData::Data {
 public:
  class Observer : public base::CheckedObserver {
   public:
    // Konto czeka na frazę synchronizacji (`TakeAuthorized()`).
    virtual void OnAuthorized(const oidc::Account& account) = 0;
    virtual void OnAuthorizationFailed(const std::string& code) = 0;
  };

  static NexusOidcSignin* GetForProfile(Profile* profile);

  // Wystawca tokenów: przełącznik `--nexus-oidc-issuer` albo `nexus_oidc_issuer` z konfiguracji budowy.
  static GURL Issuer();

  explicit NexusOidcSignin(Profile* profile);
  NexusOidcSignin(const NexusOidcSignin&) = delete;
  NexusOidcSignin& operator=(const NexusOidcSignin&) = delete;
  ~NexusOidcSignin() override;

  // Otwiera kartę autoryzacji Nexusa w oknie `browser`; poprzednie niedokończone logowanie przepada.
  void Start(BrowserWindowInterface* browser);

  // Nawigacja na adres powrotu: true — przejęta (trwa logowanie), wtedy nawigacja jest przerywana.
  bool HandleCallback(const GURL& url);

  // Konto po udanej autoryzacji (zostaje do odebrania) — stan strony logowania.
  const std::optional<oidc::SignInResult>& authorized() const {
    return authorized_;
  }
  std::optional<oidc::SignInResult> TakeAuthorized();

  void AddObserver(Observer* observer);
  void RemoveObserver(Observer* observer);

 private:
  struct Pending {
    oidc::AuthorizationRequest request;
    base::TimeTicks started;
  };

  void Exchange(const std::string& code, oidc::AuthorizationRequest request);
  void OnExchanged(std::string nonce, std::optional<std::string> body);
  void Fail(const std::string& code);

  raw_ptr<Profile> profile_;
  std::optional<Pending> pending_;
  std::optional<oidc::SignInResult> authorized_;
  std::unique_ptr<network::SimpleURLLoader> loader_;
  base::ObserverList<Observer> observers_;
  base::WeakPtrFactory<NexusOidcSignin> weak_factory_{this};
};

}  // namespace nexus

#endif  // NEXUS_BROWSER_SIGNIN_NEXUS_OIDC_SIGNIN_H_

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
