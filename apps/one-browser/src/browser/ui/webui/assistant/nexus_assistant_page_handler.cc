// Nexus One — obsługa panelu asystenta: token konta Nexus (zakres `assistant`), API usługi asystenta i strumień
// odpowiedzi SSE przekazywany do strony przez Mojo (ADR-0028).

#include "nexus/browser/ui/webui/assistant/nexus_assistant_page_handler.h"

#include <utility>

#include "base/command_line.h"
#include "base/json/json_reader.h"
#include "base/json/json_writer.h"
#include "base/strings/string_util.h"
#include "base/strings/utf_string_conversions.h"
#include "chrome/browser/profiles/profile.h"
#include "chrome/browser/signin/identity_manager_factory.h"
#include "chrome/browser/ui/browser_window/public/browser_window_interface.h"
#include "chrome/browser/ui/tabs/tab_strip_model.h"
#include "chrome/browser/ui/webui/top_chrome/top_chrome_web_ui_controller.h"
#include "chrome/browser/ui/webui/webui_embedding_context.h"
#include "components/content_extraction/content/browser/inner_text.h"
#include "components/signin/public/base/consent_level.h"
#include "components/signin/public/base/oauth_consumer_id.h"
#include "components/signin/public/identity_manager/access_token_info.h"
#include "components/signin/public/identity_manager/identity_manager.h"
#include "components/signin/public/identity_manager/primary_account_access_token_fetcher.h"
#include "content/public/browser/render_frame_host.h"
#include "content/public/browser/web_contents.h"
#include "google_apis/gaia/google_service_auth_error.h"
#include "net/base/url_util.h"
#include "net/http/http_request_headers.h"
#include "net/http/http_response_headers.h"
#include "net/traffic_annotation/network_traffic_annotation.h"
#include "nexus/build/nexus_urls.h"
#include "services/network/public/cpp/resource_request.h"
#include "services/network/public/cpp/shared_url_loader_factory.h"
#include "services/network/public/cpp/simple_url_loader.h"
#include "services/network/public/mojom/url_response_head.mojom.h"
#include "ui/base/window_open_disposition.h"

namespace nexus {

namespace {

constexpr char kAssistantUrlSwitch[] = "nexus-assistant-url";
constexpr char kOllamaUrlSwitch[] = "nexus-ollama-url";
constexpr char kDefaultOllamaUrl[] = "http://127.0.0.1:11434";
constexpr size_t kMaxJsonBytes = 1024 * 1024;
// Limit tekstu strony wysyłanego jako materiał źródłowy (zgodny z limitem usługi, 400 tys. znaków).
constexpr size_t kMaxPageTextChars = 400000;

constexpr net::NetworkTrafficAnnotationTag kTrafficAnnotation =
    net::DefineNetworkTrafficAnnotation("nexus_assistant", R"(
      semantics {
        sender: "Nexus One assistant side panel"
        description:
          "Lists the user's assistant conversations and sends chat messages to "
          "the Nexus assistant service, streaming the answer back."
        trigger: "The user opens the assistant side panel or sends a message."
        data:
          "The message text; the current page text only when the user asks to "
          "summarize or translate the page."
        destination: OTHER
        destination_other: "Nexus assistant service (nexus-copilot)."
      }
      policy {
        cookies_allowed: NO
        setting: "Only used when the user interacts with the assistant panel."
        policy_exception_justification: "User-initiated."
      })");

constexpr net::NetworkTrafficAnnotationTag kLocalTrafficAnnotation =
    net::DefineNetworkTrafficAnnotation("nexus_assistant_local", R"(
      semantics {
        sender: "Nexus One assistant side panel, local mode"
        description:
          "Sends chat messages to the Ollama server running on this device "
          "and streams the answer back. Nothing leaves the device."
        trigger: "The user sends a message with local mode enabled."
        data:
          "The conversation; the current page text only when the user asks to "
          "summarize or translate the page."
        destination: LOCAL
      }
      policy {
        cookies_allowed: NO
        setting: "Local mode is enabled in the assistant panel."
        policy_exception_justification: "User-initiated, loopback only."
      })");

// Instrukcje zadań trybu lokalnego (w trybie chmurowym buduje je usługa asystenta).
constexpr char kSummarizeInstruction[] =
    "Summarize the page provided below. Answer in the language of the user's "
    "request. Use a short introduction and bullet points with the key facts.";
constexpr char kTranslateInstruction[] =
    "Translate the page text provided below into the requested language. "
    "Keep the structure and do not add comments.";
constexpr char kPageContextInstruction[] =
    "Use the page provided below as the source material for your answer.";

const char* TaskName(nexus_assistant::mojom::Task task) {
  switch (task) {
    case nexus_assistant::mojom::Task::kSummarize:
      return "summarize";
    case nexus_assistant::mojom::Task::kTranslate:
      return "translate";
    case nexus_assistant::mojom::Task::kChat:
      return "chat";
  }
}

const std::string* FindString(const std::optional<base::Value>& body,
                              std::string_view key) {
  return body && body->is_dict() ? body->GetDict().FindString(key) : nullptr;
}

}  // namespace

GURL OllamaUrl() {
  const base::CommandLine* command_line =
      base::CommandLine::ForCurrentProcess();
  if (command_line->HasSwitch(kOllamaUrlSwitch)) {
    GURL url(command_line->GetSwitchValueASCII(kOllamaUrlSwitch));
    // Tylko pętla zwrotna: tryb lokalny nie może wysłać danych poza urządzenie.
    if (url.is_valid() && url.SchemeIsHTTPOrHTTPS() && net::IsLocalhost(url)) {
      return url;
    }
  }
  return GURL(kDefaultOllamaUrl);
}

GURL AssistantServiceUrl() {
  const base::CommandLine* command_line =
      base::CommandLine::ForCurrentProcess();
  if (command_line->HasSwitch(kAssistantUrlSwitch)) {
    GURL url(command_line->GetSwitchValueASCII(kAssistantUrlSwitch));
    if (url.is_valid()) {
      return url;
    }
  }
  return GURL(BUILDFLAG(DANACO_NEXUS_2_ASSISTANT_URL));
}

NexusAssistantPageHandler::ApiResponse::ApiResponse() = default;
NexusAssistantPageHandler::ApiResponse::ApiResponse(ApiResponse&&) = default;
NexusAssistantPageHandler::ApiResponse&
NexusAssistantPageHandler::ApiResponse::operator=(ApiResponse&&) = default;
NexusAssistantPageHandler::ApiResponse::~ApiResponse() = default;

NexusAssistantPageHandler::NexusAssistantPageHandler(
    mojo::PendingReceiver<nexus_assistant::mojom::PageHandler> receiver,
    mojo::PendingRemote<nexus_assistant::mojom::Page> page,
    TopChromeWebUIController* controller,
    Profile* profile)
    : receiver_(this, std::move(receiver)),
      page_(std::move(page)),
      controller_(controller),
      profile_(profile),
      service_url_(AssistantServiceUrl()) {
  prompt_observation_.Observe(AssistantPromptQueue::GetForProfile(profile_));
}

NexusAssistantPageHandler::~NexusAssistantPageHandler() = default;

void NexusAssistantPageHandler::ShowUI() {
  if (auto embedder = controller_->embedder()) {
    embedder->ShowUI();
  }
}

void NexusAssistantPageHandler::FetchToken(TokenCallback callback) {
  signin::IdentityManager* identity_manager =
      IdentityManagerFactory::GetForProfile(profile_);
  if (!identity_manager->HasPrimaryAccount(signin::ConsentLevel::kSignin)) {
    std::move(callback).Run(std::nullopt);
    return;
  }
  token_fetchers_.push_front(nullptr);
  auto it = token_fetchers_.begin();
  *it = std::make_unique<signin::PrimaryAccountAccessTokenFetcher>(
      signin::OAuthConsumerId::kNexusAssistant, identity_manager,
      base::BindOnce(&NexusAssistantPageHandler::OnTokenFetched,
                     weak_factory_.GetWeakPtr(), it, std::move(callback)),
      signin::PrimaryAccountAccessTokenFetcher::Mode::kImmediate,
      signin::ConsentLevel::kSignin);
}

void NexusAssistantPageHandler::OnTokenFetched(
    std::list<std::unique_ptr<signin::PrimaryAccountAccessTokenFetcher>>::
        iterator it,
    TokenCallback callback,
    GoogleServiceAuthError error,
    signin::AccessTokenInfo info) {
  token_fetchers_.erase(it);
  if (error.state() != GoogleServiceAuthError::NONE) {
    std::move(callback).Run(std::nullopt);
    return;
  }
  std::move(callback).Run(info.token);
}

void NexusAssistantPageHandler::Call(const std::string& method,
                                     const std::string& path,
                                     std::optional<base::DictValue> body,
                                     ApiCallback callback) {
  FetchToken(base::BindOnce(&NexusAssistantPageHandler::CallWithToken,
                            weak_factory_.GetWeakPtr(), method, path,
                            std::move(body), std::move(callback)));
}

void NexusAssistantPageHandler::CallWithToken(
    const std::string& method,
    const std::string& path,
    std::optional<base::DictValue> body,
    ApiCallback callback,
    std::optional<std::string> token) {
  if (!token) {
    ApiResponse failure;
    failure.error = "not_signed_in";
    std::move(callback).Run(std::move(failure));
    return;
  }
  auto request = std::make_unique<network::ResourceRequest>();
  request->url = service_url_.Resolve(path);
  request->method = method;
  request->credentials_mode = network::mojom::CredentialsMode::kOmit;
  request->headers.SetHeader(net::HttpRequestHeaders::kAccept,
                             "application/json");
  request->headers.SetHeader(net::HttpRequestHeaders::kAuthorization,
                             "Bearer " + *token);
  auto loader =
      network::SimpleURLLoader::Create(std::move(request), kTrafficAnnotation);
  if (body) {
    loader->AttachStringForUpload(base::WriteJson(*body).value_or("{}"),
                                  "application/json");
  }
  loader->SetAllowHttpErrorResults(true);
  loaders_.push_front(std::move(loader));
  auto it = loaders_.begin();
  (*it)->DownloadToString(
      profile_->GetURLLoaderFactory().get(),
      base::BindOnce(&NexusAssistantPageHandler::OnCallComplete,
                     weak_factory_.GetWeakPtr(), it, std::move(callback)),
      kMaxJsonBytes);
}

void NexusAssistantPageHandler::OnCallComplete(
    PendingLoaders::iterator it,
    ApiCallback callback,
    std::optional<std::string> response_body) {
  ApiResponse response;
  if ((*it)->ResponseInfo() && (*it)->ResponseInfo()->headers) {
    response.status = (*it)->ResponseInfo()->headers->response_code();
  }
  loaders_.erase(it);
  if (!response_body || response.status == 0) {
    response.error = "network";
    std::move(callback).Run(std::move(response));
    return;
  }
  // Parser JSON Chromium jest napisany w Rust — treść z sieci może być parsowana w procesie przeglądarki.
  response.body = base::JSONReader::Read(*response_body, base::JSON_PARSE_RFC);
  if (response.status < 200 || response.status >= 300) {
    const std::string* code = FindString(response.body, "code");
    response.error = code ? *code : "error";
  } else if (response.status != 204 && !response.body) {
    response.error = "invalid_response";
  }
  std::move(callback).Run(std::move(response));
}

void NexusAssistantPageHandler::GetState(GetStateCallback callback) {
  signin::IdentityManager* identity_manager =
      IdentityManagerFactory::GetForProfile(profile_);
  if (!identity_manager->HasPrimaryAccount(signin::ConsentLevel::kSignin)) {
    std::move(callback).Run(nexus_assistant::mojom::PanelState::New());
    return;
  }
  const std::string email =
      identity_manager->GetPrimaryAccountInfo(signin::ConsentLevel::kSignin)
          .email;
  Call("GET", "/v1/assistant/providers", std::nullopt,
       base::BindOnce(&NexusAssistantPageHandler::OnProviders,
                      weak_factory_.GetWeakPtr(), std::move(callback), email));
}

void NexusAssistantPageHandler::OnProviders(GetStateCallback callback,
                                            std::string email,
                                            ApiResponse response) {
  auto state = nexus_assistant::mojom::PanelState::New();
  state->account_email = email;
  if (response.error) {
    state->error = response.error;
    std::move(callback).Run(std::move(state));
    return;
  }
  if (const base::ListValue* items = response.body->GetDict().FindList("items")) {
    for (const base::Value& item : *items) {
      if (!item.is_dict()) {
        continue;
      }
      const std::string* id = item.GetDict().FindString("id");
      if (id) {
        state->providers.push_back(nexus_assistant::mojom::Provider::New(
            *id, item.GetDict().FindBool("available").value_or(false),
            item.GetDict().FindBool("local").value_or(false)));
      }
    }
  }
  Call("GET", "/v1/assistant/conversations?limit=50", std::nullopt,
       base::BindOnce(&NexusAssistantPageHandler::OnConversations,
                      weak_factory_.GetWeakPtr(), std::move(callback),
                      std::move(state)));
}

void NexusAssistantPageHandler::OnConversations(
    GetStateCallback callback,
    nexus_assistant::mojom::PanelStatePtr state,
    ApiResponse response) {
  if (response.error) {
    state->error = response.error;
  } else if (const base::ListValue* items =
                 response.body->GetDict().FindList("items")) {
    for (const base::Value& item : *items) {
      if (!item.is_dict()) {
        continue;
      }
      const base::DictValue& dict = item.GetDict();
      const std::string* id = dict.FindString("id");
      const std::string* title = dict.FindString("title");
      const std::string* model = dict.FindString("model");
      if (id && title && model) {
        state->conversations.push_back(
            nexus_assistant::mojom::Conversation::New(*id, *title, *model));
      }
    }
  }
  std::move(callback).Run(std::move(state));
}

void NexusAssistantPageHandler::OpenConversation(
    const std::string& conversation_id,
    OpenConversationCallback callback) {
  Call("GET", "/v1/assistant/conversations/" + conversation_id, std::nullopt,
       base::BindOnce(
           [](OpenConversationCallback callback, ApiResponse response) {
             std::vector<nexus_assistant::mojom::ChatMessagePtr> messages;
             if (response.error) {
               std::move(callback).Run(std::move(messages), response.error);
               return;
             }
             if (const base::ListValue* items =
                     response.body->GetDict().FindList("messages")) {
               for (const base::Value& item : *items) {
                 if (!item.is_dict()) {
                   continue;
                 }
                 const std::string* role = item.GetDict().FindString("role");
                 const std::string* content =
                     item.GetDict().FindString("content");
                 if (role && content) {
                   messages.push_back(
                       nexus_assistant::mojom::ChatMessage::New(*role, *content));
                 }
               }
             }
             std::move(callback).Run(std::move(messages), std::nullopt);
           },
           std::move(callback)));
}

void NexusAssistantPageHandler::NewConversation(
    const std::optional<std::string>& model,
    NewConversationCallback callback) {
  base::DictValue body;
  if (model && !model->empty()) {
    body.Set("model", *model);
  }
  Call("POST", "/v1/assistant/conversations", std::move(body),
       base::BindOnce(
           [](NewConversationCallback callback, ApiResponse response) {
             if (response.error) {
               std::move(callback).Run(nullptr, response.error);
               return;
             }
             const base::DictValue& dict = response.body->GetDict();
             const std::string* id = dict.FindString("id");
             const std::string* title = dict.FindString("title");
             const std::string* conversation_model = dict.FindString("model");
             if (!id || !title || !conversation_model) {
               std::move(callback).Run(nullptr, "invalid_response");
               return;
             }
             std::move(callback).Run(nexus_assistant::mojom::Conversation::New(
                                         *id, *title, *conversation_model),
                                     std::nullopt);
           },
           std::move(callback)));
}

content::WebContents* NexusAssistantPageHandler::ActiveTab() const {
  BrowserWindowInterface* browser = webui::GetBrowserWindowInterface(
      controller_->web_ui()->GetWebContents());
  return browser ? browser->GetTabStripModel()->GetActiveWebContents()
                 : nullptr;
}

void NexusAssistantPageHandler::SendMessage(
    const std::string& conversation_id,
    const std::string& content,
    nexus_assistant::mojom::Task task,
    bool include_page,
    const std::optional<std::string>& target_language) {
  if (stream_loader_) {
    page_->OnStreamError("busy");
    return;
  }
  base::DictValue body;
  body.Set("content", content);
  body.Set("task", TaskName(task));
  if (target_language && !target_language->empty()) {
    body.Set("targetLanguage", *target_language);
  }
  if (include_page) {
    ReadActiveTabText(base::BindOnce(&NexusAssistantPageHandler::OnPageText,
                                     weak_factory_.GetWeakPtr(),
                                     std::move(body), conversation_id));
    return;
  }
  FetchToken(base::BindOnce(&NexusAssistantPageHandler::StartStream,
                            weak_factory_.GetWeakPtr(), std::move(body),
                            conversation_id));
}

void NexusAssistantPageHandler::ReadActiveTabText(PageTextCallback callback) {
  content::WebContents* tab = ActiveTab();
  if (!tab) {
    page_->OnStreamError("no_page");
    return;
  }
  // Tekst strony tylko na jawne żądanie użytkownika (wymaganie PRD „Podsumowanie strony, analiza PDF i dokumentów, tłumaczenie”) i tylko z bieżącej karty.
  std::string title = base::UTF16ToUTF8(tab->GetTitle());
  std::string url = tab->GetLastCommittedURL().spec();
  content_extraction::GetInnerText(
      *tab->GetPrimaryMainFrame(), std::nullopt,
      base::BindOnce(
          [](PageTextCallback callback, std::string title, std::string url,
             std::unique_ptr<content_extraction::InnerTextResult> result) {
            std::move(callback).Run(
                std::move(title), std::move(url),
                result ? std::optional<std::string>(result->inner_text)
                       : std::nullopt);
          },
          std::move(callback), std::move(title), std::move(url)));
}

void NexusAssistantPageHandler::OnPageText(base::DictValue body,
                                           std::string conversation_id,
                                           std::string title,
                                           std::string url,
                                           std::optional<std::string> text) {
  if (!text || base::TrimWhitespaceASCII(*text, base::TRIM_ALL).empty()) {
    page_->OnStreamError("page_unreadable");
    return;
  }
  if (text->size() > kMaxPageTextChars) {
    text->resize(kMaxPageTextChars);
  }
  base::DictValue context;
  context.Set("kind", "page");
  context.Set("title", title.empty() ? url : title);
  if (GURL(url).SchemeIsHTTPOrHTTPS()) {
    context.Set("url", url);
  }
  context.Set("text", *text);
  body.Set("context", std::move(context));
  FetchToken(base::BindOnce(&NexusAssistantPageHandler::StartStream,
                            weak_factory_.GetWeakPtr(), std::move(body),
                            std::move(conversation_id)));
}

void NexusAssistantPageHandler::StartStream(base::DictValue body,
                                            const std::string& conversation_id,
                                            std::optional<std::string> token) {
  if (!token) {
    page_->OnStreamError("not_signed_in");
    return;
  }
  auto request = std::make_unique<network::ResourceRequest>();
  request->url = service_url_.Resolve("/v1/assistant/conversations/" +
                                      conversation_id + "/messages");
  request->headers.SetHeader(net::HttpRequestHeaders::kAccept,
                             "text/event-stream");
  request->headers.SetHeader(net::HttpRequestHeaders::kAuthorization,
                             "Bearer " + *token);
  BeginStream(std::move(request), base::WriteJson(body).value_or("{}"),
              StreamFormat::kSse, kTrafficAnnotation);
}

void NexusAssistantPageHandler::BeginStream(
    std::unique_ptr<network::ResourceRequest> request,
    const std::string& body,
    StreamFormat format,
    const net::NetworkTrafficAnnotationTag& annotation) {
  request->method = net::HttpRequestHeaders::kPostMethod;
  request->credentials_mode = network::mojom::CredentialsMode::kOmit;
  stream_loader_ =
      network::SimpleURLLoader::Create(std::move(request), annotation);
  stream_loader_->AttachStringForUpload(body, "application/json");
  stream_loader_->SetAllowHttpErrorResults(true);
  stream_loader_->SetOnResponseStartedCallback(
      base::BindOnce(&NexusAssistantPageHandler::OnStreamResponseStarted,
                     weak_factory_.GetWeakPtr()));
  stream_format_ = format;
  stream_ok_ = false;
  stream_finished_ = false;
  stream_buffer_.clear();
  sse_event_.clear();
  sse_data_.clear();
  stream_loader_->DownloadAsStream(profile_->GetURLLoaderFactory().get(),
                                   this);
}

void NexusAssistantPageHandler::OnStreamResponseStarted(
    const GURL& final_url,
    const network::mojom::URLResponseHead& head) {
  const bool status_ok =
      head.headers && head.headers->response_code() == 200;
  // Ollama odpowiada `application/x-ndjson`; usługa asystenta — `text/event-stream`.
  stream_ok_ = status_ok && (stream_format_ == StreamFormat::kNdjson ||
                             head.mime_type == "text/event-stream");
  if (stream_ok_ && stream_format_ == StreamFormat::kNdjson) {
    page_->OnStreamStart(std::string(), "ollama:" + local_model_);
  }
}

void NexusAssistantPageHandler::OnDataReceived(std::string_view data,
                                               base::OnceClosure resume) {
  stream_buffer_.append(data);
  if (stream_ok_ && stream_format_ == StreamFormat::kNdjson) {
    size_t newline;
    while ((newline = stream_buffer_.find('\n')) != std::string::npos) {
      const std::string line = stream_buffer_.substr(0, newline);
      stream_buffer_.erase(0, newline + 1);
      DispatchNdjsonLine(line);
    }
  } else if (stream_ok_) {
    // Zdarzenia SSE rozdzielone pustym wierszem: `event: <typ>` i `data: <JSON>`.
    size_t newline;
    while ((newline = stream_buffer_.find('\n')) != std::string::npos) {
      std::string line = stream_buffer_.substr(0, newline);
      stream_buffer_.erase(0, newline + 1);
      if (!line.empty() && line.back() == '\r') {
        line.pop_back();
      }
      if (line.empty()) {
        DispatchSseEvent();
      } else if (line.starts_with("event:")) {
        sse_event_ = std::string(
            base::TrimWhitespaceASCII(line.substr(6), base::TRIM_ALL));
      } else if (line.starts_with("data:")) {
        sse_data_ += std::string(
            base::TrimWhitespaceASCII(line.substr(5), base::TRIM_LEADING));
      }
    }
  } else if (stream_buffer_.size() > kMaxJsonBytes) {
    // Odpowiedź błędu (problem+json) nie jest strumieniem — ograniczenie rozmiaru.
    stream_buffer_.resize(kMaxJsonBytes);
  }
  std::move(resume).Run();
}

void NexusAssistantPageHandler::DispatchNdjsonLine(std::string_view line) {
  const std::optional<base::Value> data =
      base::JSONReader::Read(line, base::JSON_PARSE_RFC);
  if (!data || !data->is_dict() || stream_finished_) {
    return;
  }
  const base::DictValue& dict = data->GetDict();
  if (dict.FindString("error")) {
    stream_finished_ = true;
    page_->OnStreamError("local_error");
    return;
  }
  if (const std::string* text = dict.FindStringByDottedPath("message.content");
      text && !text->empty()) {
    page_->OnStreamDelta(*text);
  }
  if (dict.FindBool("done").value_or(false)) {
    stream_finished_ = true;
    const std::string* reason = dict.FindString("done_reason");
    page_->OnStreamDone(dict.FindInt("prompt_eval_count").value_or(0),
                        dict.FindInt("eval_count").value_or(0),
                        reason ? *reason : "stop");
  }
}

void NexusAssistantPageHandler::DispatchSseEvent() {
  const std::string event = std::move(sse_event_);
  const std::optional<base::Value> data =
      base::JSONReader::Read(sse_data_, base::JSON_PARSE_RFC);
  sse_event_.clear();
  sse_data_.clear();
  if (!data || !data->is_dict()) {
    return;
  }
  const base::DictValue& dict = data->GetDict();
  if (event == "start") {
    const std::string* id = dict.FindString("messageId");
    const std::string* provider = dict.FindString("provider");
    const std::string* model = dict.FindString("model");
    if (id && provider && model) {
      page_->OnStreamStart(*id, *provider + ":" + *model);
    }
  } else if (event == "delta") {
    if (const std::string* text = dict.FindString("text")) {
      page_->OnStreamDelta(*text);
    }
  } else if (event == "done") {
    stream_finished_ = true;
    const std::string* reason = dict.FindString("finishReason");
    page_->OnStreamDone(dict.FindInt("inputTokens").value_or(0),
                        dict.FindInt("outputTokens").value_or(0),
                        reason ? *reason : "stop");
  } else if (event == "error") {
    stream_finished_ = true;
    const std::string* code = dict.FindString("code");
    page_->OnStreamError(code ? *code : "error");
  }
}

void NexusAssistantPageHandler::OnComplete(bool success) {
  if (!stream_ok_ && stream_format_ == StreamFormat::kNdjson) {
    // Brak połączenia z Ollamą albo błąd modelu (np. model nie jest pobrany).
    page_->OnStreamError(success ? "local_error" : "local_unavailable");
  } else if (!stream_ok_) {
    // Błąd przed strumieniem (np. 429 quota_exceeded) — problem+json w treści.
    const std::optional<base::Value> problem =
        base::JSONReader::Read(stream_buffer_, base::JSON_PARSE_RFC);
    const std::string* code = FindString(problem, "code");
    page_->OnStreamError(code ? *code : (success ? "error" : "network"));
  } else if (stream_format_ == StreamFormat::kNdjson && !stream_finished_ &&
             !stream_buffer_.empty()) {
    // Ostatni wiersz NDJSON bez końcowego znaku nowej linii.
    DispatchNdjsonLine(stream_buffer_);
    if (!stream_finished_) {
      page_->OnStreamError(success ? "incomplete_response" : "network");
    }
  } else if (!stream_finished_) {
    page_->OnStreamError(success ? "incomplete_response" : "network");
  }
  stream_loader_.reset();
  stream_buffer_.clear();
}

void NexusAssistantPageHandler::OnRetry(base::OnceClosure start_retry) {
  // Żądania wiadomości nie są ponawiane (odpowiedź częściowa jest już zapisana w rozmowie).
}

void NexusAssistantPageHandler::CancelMessage() {
  if (stream_loader_) {
    // Zamknięcie połączenia przerywa generowanie po stronie usługi (zapis jako `cancelled`).
    stream_loader_.reset();
    stream_buffer_.clear();
    page_->OnStreamDone(0, 0, "cancelled");
  }
}

void NexusAssistantPageHandler::GetLocalModels(
    GetLocalModelsCallback callback) {
  auto request = std::make_unique<network::ResourceRequest>();
  request->url = OllamaUrl().Resolve("/api/tags");
  request->credentials_mode = network::mojom::CredentialsMode::kOmit;
  auto loader = network::SimpleURLLoader::Create(std::move(request),
                                                 kLocalTrafficAnnotation);
  loaders_.push_front(std::move(loader));
  auto it = loaders_.begin();
  (*it)->DownloadToString(
      profile_->GetURLLoaderFactory().get(),
      base::BindOnce(
          [](base::WeakPtr<NexusAssistantPageHandler> handler,
             PendingLoaders::iterator it, GetLocalModelsCallback callback,
             std::optional<std::string> response_body) {
            if (handler) {
              handler->loaders_.erase(it);
            }
            std::vector<std::string> models;
            const std::optional<base::Value> tags =
                response_body ? base::JSONReader::Read(*response_body,
                                                       base::JSON_PARSE_RFC)
                              : std::nullopt;
            const base::ListValue* items =
                tags && tags->is_dict() ? tags->GetDict().FindList("models")
                                        : nullptr;
            if (!items) {
              std::move(callback).Run(std::move(models), "local_unavailable");
              return;
            }
            for (const base::Value& item : *items) {
              const std::string* name =
                  item.is_dict() ? item.GetDict().FindString("name") : nullptr;
              if (name) {
                models.push_back(*name);
              }
            }
            std::move(callback).Run(std::move(models), std::nullopt);
          },
          weak_factory_.GetWeakPtr(), it, std::move(callback)),
      kMaxJsonBytes);
}

void NexusAssistantPageHandler::SendLocalMessage(
    const std::string& model,
    std::vector<nexus_assistant::mojom::ChatMessagePtr> history,
    const std::string& content,
    nexus_assistant::mojom::Task task,
    bool include_page,
    const std::optional<std::string>& target_language) {
  if (stream_loader_) {
    page_->OnStreamError("busy");
    return;
  }
  if (model.empty()) {
    page_->OnStreamError("local_model_required");
    return;
  }
  local_model_ = model;
  base::ListValue messages;
  for (const auto& message : history) {
    // Strona przekazuje wyłącznie role rozmowy; instrukcje systemowe dodaje proces przeglądarki.
    if (message->role != "user" && message->role != "assistant") {
      continue;
    }
    messages.Append(base::DictValue()
                        .Set("role", message->role)
                        .Set("content", message->content));
  }
  messages.Append(base::DictValue().Set("role", "user").Set("content", content));
  base::DictValue request;
  request.Set("model", model);
  request.Set("stream", true);
  request.Set("messages", std::move(messages));
  if (include_page || task != nexus_assistant::mojom::Task::kChat) {
    ReadActiveTabText(base::BindOnce(
        &NexusAssistantPageHandler::OnLocalPageText, weak_factory_.GetWeakPtr(),
        std::move(request), task, target_language));
    return;
  }
  StartLocalStream(std::move(request));
}

void NexusAssistantPageHandler::OnLocalPageText(
    base::DictValue request,
    nexus_assistant::mojom::Task task,
    std::optional<std::string> target_language,
    std::string title,
    std::string url,
    std::optional<std::string> text) {
  if (!text || base::TrimWhitespaceASCII(*text, base::TRIM_ALL).empty()) {
    page_->OnStreamError("page_unreadable");
    return;
  }
  if (text->size() > kMaxPageTextChars) {
    text->resize(kMaxPageTextChars);
  }
  std::string instruction =
      task == nexus_assistant::mojom::Task::kSummarize ? kSummarizeInstruction
      : task == nexus_assistant::mojom::Task::kTranslate
          ? kTranslateInstruction
          : kPageContextInstruction;
  if (task == nexus_assistant::mojom::Task::kTranslate && target_language &&
      !target_language->empty()) {
    instruction += " Target language: " + *target_language + ".";
  }
  const std::string system = instruction + "\n\n# " +
                             (title.empty() ? url : title) + "\n\n" + *text;
  base::ListValue* messages = request.FindList("messages");
  base::ListValue with_system;
  with_system.Append(
      base::DictValue().Set("role", "system").Set("content", system));
  for (base::Value& message : *messages) {
    with_system.Append(std::move(message));
  }
  request.Set("messages", std::move(with_system));
  StartLocalStream(std::move(request));
}

void NexusAssistantPageHandler::StartLocalStream(base::DictValue request) {
  auto resource = std::make_unique<network::ResourceRequest>();
  resource->url = OllamaUrl().Resolve("/api/chat");
  resource->headers.SetHeader(net::HttpRequestHeaders::kAccept,
                              "application/x-ndjson");
  BeginStream(std::move(resource), base::WriteJson(request).value_or("{}"),
              StreamFormat::kNdjson, kLocalTrafficAnnotation);
}

void NexusAssistantPageHandler::OpenSignIn() {
  if (BrowserWindowInterface* browser = webui::GetBrowserWindowInterface(
          controller_->web_ui()->GetWebContents())) {
    browser->OpenGURL(GURL("chrome://nexus-signin"),
                      WindowOpenDisposition::NEW_FOREGROUND_TAB);
  }
}

void NexusAssistantPageHandler::TakePendingPrompt(
    TakePendingPromptCallback callback) {
  std::move(callback).Run(
      AssistantPromptQueue::GetForProfile(profile_)->Take());
}

void NexusAssistantPageHandler::OnPromptQueued() {
  page_->OnPromptQueued();
}

}  // namespace nexus
