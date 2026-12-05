// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/ui/webui/assistant/nexus_assistant_page_handler.h
// Responsibility:   Implements nexus_assistant_page_handler.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — obsługa panelu asystenta: token konta Nexus (zakres `assistant`), API usługi asystenta i strumień
// odpowiedzi SSE przekazywany do strony przez Mojo (ADR-0028).

#ifndef NEXUS_BROWSER_UI_WEBUI_ASSISTANT_NEXUS_ASSISTANT_PAGE_HANDLER_H_
#define NEXUS_BROWSER_UI_WEBUI_ASSISTANT_NEXUS_ASSISTANT_PAGE_HANDLER_H_

#include <list>
#include <memory>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

#include "base/functional/callback.h"
#include "base/memory/raw_ptr.h"
#include "base/memory/weak_ptr.h"
#include "base/scoped_observation.h"
#include "base/values.h"
#include "net/traffic_annotation/network_traffic_annotation.h"
#include "mojo/public/cpp/bindings/pending_receiver.h"
#include "mojo/public/cpp/bindings/pending_remote.h"
#include "mojo/public/cpp/bindings/receiver.h"
#include "mojo/public/cpp/bindings/remote.h"
#include "nexus/browser/ui/webui/assistant/assistant_prompt_queue.h"
#include "nexus/browser/ui/webui/assistant/nexus_assistant.mojom.h"
#include "services/network/public/cpp/simple_url_loader_stream_consumer.h"
#include "services/network/public/mojom/url_response_head.mojom-forward.h"
#include "url/gurl.h"

class GoogleServiceAuthError;
class Profile;
class TopChromeWebUIController;

namespace content {
class WebContents;
}

namespace network {
class SimpleURLLoader;
struct ResourceRequest;
}

namespace signin {
class PrimaryAccountAccessTokenFetcher;
struct AccessTokenInfo;
}

namespace nexus {

// Adres usługi asystenta: przełącznik `--nexus-assistant-url` (testy) albo wartość z budowy.
GURL AssistantServiceUrl();

// Adres Ollamy trybu lokalnego (ADR-0030): `http://127.0.0.1:11434` albo przełącznik `--nexus-ollama-url`,
// przyjmowany wyłącznie dla adresów pętli zwrotnej — tryb lokalny nie może wysłać danych poza urządzenie.
GURL OllamaUrl();

class NexusAssistantPageHandler : public nexus_assistant::mojom::PageHandler,
                                  public network::SimpleURLLoaderStreamConsumer,
                                  public AssistantPromptQueue::Observer {
 public:
  NexusAssistantPageHandler(
      mojo::PendingReceiver<nexus_assistant::mojom::PageHandler> receiver,
      mojo::PendingRemote<nexus_assistant::mojom::Page> page,
      TopChromeWebUIController* controller,
      Profile* profile);
  ~NexusAssistantPageHandler() override;

  NexusAssistantPageHandler(const NexusAssistantPageHandler&) = delete;
  NexusAssistantPageHandler& operator=(const NexusAssistantPageHandler&) = delete;

  // nexus_assistant::mojom::PageHandler:
  void ShowUI() override;
  void GetState(GetStateCallback callback) override;
  void OpenConversation(const std::string& conversation_id,
                        OpenConversationCallback callback) override;
  void NewConversation(const std::optional<std::string>& model,
                       NewConversationCallback callback) override;
  void SendMessage(const std::string& conversation_id,
                   const std::string& content,
                   nexus_assistant::mojom::Task task,
                   bool include_page,
                   const std::optional<std::string>& target_language) override;
  void CancelMessage() override;
  void OpenSignIn() override;
  void TakePendingPrompt(TakePendingPromptCallback callback) override;

  // AssistantPromptQueue::Observer:
  void OnPromptQueued() override;
  void GetLocalModels(GetLocalModelsCallback callback) override;
  void SendLocalMessage(
      const std::string& model,
      std::vector<nexus_assistant::mojom::ChatMessagePtr> history,
      const std::string& content,
      nexus_assistant::mojom::Task task,
      bool include_page,
      const std::optional<std::string>& target_language) override;

  // network::SimpleURLLoaderStreamConsumer (strumień SSE odpowiedzi):
  void OnDataReceived(std::string_view data, base::OnceClosure resume) override;
  void OnComplete(bool success) override;
  void OnRetry(base::OnceClosure start_retry) override;

 private:
  struct ApiResponse {
    ApiResponse();
    ApiResponse(ApiResponse&&);
    ApiResponse& operator=(ApiResponse&&);
    ~ApiResponse();

    int status = 0;
    std::optional<base::Value> body;
    std::optional<std::string> error;
  };
  using ApiCallback = base::OnceCallback<void(ApiResponse)>;
  using TokenCallback = base::OnceCallback<void(std::optional<std::string>)>;
  using PendingLoaders = std::list<std::unique_ptr<network::SimpleURLLoader>>;

  void FetchToken(TokenCallback callback);
  void OnTokenFetched(std::list<std::unique_ptr<
                          signin::PrimaryAccountAccessTokenFetcher>>::iterator it,
                      TokenCallback callback,
                      GoogleServiceAuthError error,
                      signin::AccessTokenInfo info);
  // Żądanie JSON do usługi asystenta z tokenem konta.
  void Call(const std::string& method,
            const std::string& path,
            std::optional<base::DictValue> body,
            ApiCallback callback);
  void CallWithToken(const std::string& method,
                     const std::string& path,
                     std::optional<base::DictValue> body,
                     ApiCallback callback,
                     std::optional<std::string> token);
  void OnCallComplete(PendingLoaders::iterator it,
                      ApiCallback callback,
                      std::optional<std::string> response_body);

  void OnProviders(GetStateCallback callback,
                   std::string email,
                   ApiResponse response);
  void OnConversations(GetStateCallback callback,
                       nexus_assistant::mojom::PanelStatePtr state,
                       ApiResponse response);

  // Format strumienia odpowiedzi: SSE usługi asystenta albo NDJSON Ollamy (tryb lokalny).
  enum class StreamFormat { kSse, kNdjson };

  // Tekst bieżącej karty (wymaganie PRD „Podsumowanie strony, analiza PDF i dokumentów, tłumaczenie”); `callback` dostaje tytuł, adres i tekst albo nullopt.
  using PageTextCallback = base::OnceCallback<
      void(std::string title, std::string url, std::optional<std::string> text)>;
  void ReadActiveTabText(PageTextCallback callback);

  void StartStream(base::DictValue body,
                   const std::string& conversation_id,
                   std::optional<std::string> token);
  void OnPageText(base::DictValue body,
                  std::string conversation_id,
                  std::string title,
                  std::string url,
                  std::optional<std::string> text);
  void OnLocalPageText(base::DictValue request,
                       nexus_assistant::mojom::Task task,
                       std::optional<std::string> target_language,
                       std::string title,
                       std::string url,
                       std::optional<std::string> text);
  void StartLocalStream(base::DictValue request);
  void BeginStream(std::unique_ptr<network::ResourceRequest> request,
                   const std::string& body,
                   StreamFormat format,
                   const net::NetworkTrafficAnnotationTag& annotation);
  void DispatchNdjsonLine(std::string_view line);
  void OnStreamResponseStarted(const GURL& final_url,
                               const network::mojom::URLResponseHead& head);
  void DispatchSseEvent();
  content::WebContents* ActiveTab() const;

  mojo::Receiver<nexus_assistant::mojom::PageHandler> receiver_;
  mojo::Remote<nexus_assistant::mojom::Page> page_;
  raw_ptr<TopChromeWebUIController> controller_;
  raw_ptr<Profile> profile_;
  const GURL service_url_;
  std::list<std::unique_ptr<signin::PrimaryAccountAccessTokenFetcher>>
      token_fetchers_;
  PendingLoaders loaders_;

  // Strumień odpowiedzi w toku (co najwyżej jeden).
  std::unique_ptr<network::SimpleURLLoader> stream_loader_;
  StreamFormat stream_format_ = StreamFormat::kSse;
  // Odpowiedź 200 w oczekiwanym formacie; inaczej treść jest błędem (problem+json albo `{"error"}` Ollamy).
  bool stream_ok_ = false;
  std::string local_model_;
  bool stream_finished_ = false;
  std::string stream_buffer_;
  std::string sse_event_;
  std::string sse_data_;

  base::ScopedObservation<AssistantPromptQueue, AssistantPromptQueue::Observer>
      prompt_observation_{this};
  base::WeakPtrFactory<NexusAssistantPageHandler> weak_factory_{this};
};

}  // namespace nexus

#endif  // NEXUS_BROWSER_UI_WEBUI_ASSISTANT_NEXUS_ASSISTANT_PAGE_HANDLER_H_

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
