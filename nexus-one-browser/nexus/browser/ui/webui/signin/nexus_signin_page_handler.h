// Nexus One — obsługa strony chrome://nexus-signin: logowanie w Nexus Account z procesu przeglądarki i zasilenie
// profilu kontem Nexus (ADR-0023, ADR-0026).

#ifndef NEXUS_BROWSER_UI_WEBUI_SIGNIN_NEXUS_SIGNIN_PAGE_HANDLER_H_
#define NEXUS_BROWSER_UI_WEBUI_SIGNIN_NEXUS_SIGNIN_PAGE_HANDLER_H_

#include <memory>
#include <optional>
#include <string>

#include "base/functional/callback.h"
#include "base/memory/raw_ptr.h"
#include "base/memory/weak_ptr.h"
#include "base/values.h"
#include "mojo/public/cpp/bindings/pending_receiver.h"
#include "mojo/public/cpp/bindings/receiver.h"
#include "nexus/browser/ui/webui/signin/nexus_signin.mojom.h"
#include "url/gurl.h"

class Profile;

namespace network {
class SimpleURLLoader;
}

namespace nexus {

class NexusSigninPageHandler : public nexus_signin::mojom::PageHandler {
 public:
  NexusSigninPageHandler(
      mojo::PendingReceiver<nexus_signin::mojom::PageHandler> receiver,
      Profile* profile);
  ~NexusSigninPageHandler() override;

  NexusSigninPageHandler(const NexusSigninPageHandler&) = delete;
  NexusSigninPageHandler& operator=(const NexusSigninPageHandler&) = delete;

  // nexus_signin::mojom::PageHandler:
  void GetState(GetStateCallback callback) override;
  void Login(const std::string& identifier,
             const std::string& password,
             LoginCallback callback) override;
  void SubmitMfaCode(const std::string& code,
                     SubmitMfaCodeCallback callback) override;
  void CompleteSignIn(const std::string& sync_passphrase,
                      CompleteSignInCallback callback) override;

 private:
  // Odpowiedź API Account: status HTTP i sparsowany obiekt JSON; `error` to kod błędu
  // (`code` z problem+json albo błąd transportu).
  struct ApiResponse {
    ApiResponse();
    ApiResponse(ApiResponse&&);
    ApiResponse& operator=(ApiResponse&&);
    ~ApiResponse();

    int status = 0;
    std::optional<base::DictValue> body;
    std::optional<std::string> error;
  };
  using ApiCallback = base::OnceCallback<void(ApiResponse)>;

  void Post(const std::string& path,
            base::DictValue body,
            const std::string& access_token,
            ApiCallback callback);
  void OnPostComplete(ApiCallback callback,
                      std::optional<std::string> response_body);

  base::DictValue DeviceDict() const;
  void OnLogin(LoginCallback callback, ApiResponse response);
  void OnMfa(SubmitMfaCodeCallback callback, ApiResponse response);
  void OnCredential(std::string sync_passphrase,
                    CompleteSignInCallback callback,
                    ApiResponse response);

  mojo::Receiver<nexus_signin::mojom::PageHandler> receiver_;
  raw_ptr<Profile> profile_;
  const GURL account_url_;
  std::unique_ptr<network::SimpleURLLoader> loader_;
  // Stan logowania w pamięci procesu przeglądarki — nigdy nie trafia do strony.
  std::string challenge_id_;
  std::string access_token_;
  base::WeakPtrFactory<NexusSigninPageHandler> weak_factory_{this};
};

}  // namespace nexus

#endif  // NEXUS_BROWSER_UI_WEBUI_SIGNIN_NEXUS_SIGNIN_PAGE_HANDLER_H_
