// Nexus One — obsługa panelu Nexus: historia, chmura, notatki i kolekcje (ADR-0038).

#include "nexus/browser/ui/webui/sidebar/nexus_sidebar_page_handler.h"

#include <algorithm>
#include <utility>

#include "base/barrier_callback.h"
#include "base/command_line.h"
#include "base/i18n/time_formatting.h"
#include "base/json/json_reader.h"
#include "base/json/json_writer.h"
#include "base/numerics/safe_conversions.h"
#include "base/strings/escape.h"
#include "base/strings/string_number_conversions.h"
#include "base/strings/string_util.h"
#include "base/strings/utf_string_conversions.h"
#include "chrome/browser/history/history_service_factory.h"
#include "base/files/file_util.h"
#include "base/task/thread_pool.h"
#include "components/download/public/common/download_item.h"
#include "nexus/browser/cloud/profile_backup.h"
#include "chrome/browser/profiles/profile.h"
#include "chrome/browser/signin/identity_manager_factory.h"
#include "chrome/browser/ui/browser_window/public/browser_window_interface.h"
#include "chrome/browser/ui/tabs/tab_strip_model.h"
#include "chrome/browser/ui/webui/top_chrome/top_chrome_web_ui_controller.h"
#include "chrome/browser/ui/webui/webui_embedding_context.h"
#include "components/download/public/common/download_url_parameters.h"
#include "components/history/core/browser/history_service.h"
#include "components/history/core/browser/history_types.h"
#include "components/keyed_service/core/service_access_type.h"
#include "components/signin/public/base/consent_level.h"
#include "components/signin/public/base/oauth_consumer_id.h"
#include "components/signin/public/identity_manager/access_token_info.h"
#include "components/signin/public/identity_manager/identity_manager.h"
#include "components/signin/public/identity_manager/primary_account_access_token_fetcher.h"
#include "content/public/browser/download_manager.h"
#include "content/public/browser/web_contents.h"
#include "google_apis/gaia/google_service_auth_error.h"
#include "net/base/filename_util.h"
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

using nexus_sidebar::mojom::CloudNode;
using nexus_sidebar::mojom::CloudNodePtr;
using nexus_sidebar::mojom::Collection;
using nexus_sidebar::mojom::CollectionItem;
using nexus_sidebar::mojom::CollectionPtr;
using nexus_sidebar::mojom::Failure;
using nexus_sidebar::mojom::FailurePtr;

constexpr char kCloudUrlSwitch[] = "nexus-cloud-url";
constexpr char kRootFolder[] = "Nexus";
constexpr char kNotesFolder[] = "Notatki";
constexpr char kCollectionsFolder[] = "Kolekcje";
constexpr char kDownloadsFolder[] = "Pobrane";
constexpr size_t kMaxDownloads = 20;
// Minimalna długość frazy synchronizacji (strona logowania przeglądarki, ADR-0026).
constexpr size_t kMinPassphraseChars = 12;
constexpr char kNoteExtension[] = ".md";
constexpr char kCollectionExtension[] = ".json";
// Treść odpowiedzi JSON i plików notatek oraz kolekcji czytanych do pamięci.
constexpr size_t kMaxBodyBytes = 4 * 1024 * 1024;
constexpr size_t kMaxHistoryEntries = 100;
constexpr size_t kMaxNameChars = 200;

constexpr net::NetworkTrafficAnnotationTag kTrafficAnnotation =
    net::DefineNetworkTrafficAnnotation("nexus_sidebar", R"(
      semantics {
        sender: "Nexus One side panel"
        description:
          "Lists the user's Nexus Cloud files and reads or saves the user's "
          "notes and collections, which are stored as files in Nexus Cloud."
        trigger: "The user opens the Nexus side panel or edits a note or collection."
        data:
          "Note text, collection entries (page titles and addresses the user "
          "added) and folder listings of the user's cloud storage."
        destination: OTHER
        destination_other: "Nexus Cloud service."
      }
      policy {
        cookies_allowed: NO
        setting: "Only used when the user interacts with the Nexus side panel."
        policy_exception_justification: "User-initiated."
      })");

constexpr net::NetworkTrafficAnnotationTag kDownloadTrafficAnnotation =
    net::DefineNetworkTrafficAnnotation("nexus_sidebar_download", R"(
      semantics {
        sender: "Nexus One side panel"
        description: "Downloads a file from the user's Nexus Cloud storage."
        trigger: "The user clicks a file in the cloud section of the side panel."
        data: "The identifier of the file."
        destination: OTHER
        destination_other: "Nexus Cloud service."
      }
      policy {
        cookies_allowed: NO
        setting: "Only used when the user downloads a file from the side panel."
        policy_exception_justification: "User-initiated."
      })");

FailurePtr MakeFailure(std::string code) {
  return Failure::New(std::move(code));
}

// Nazwa pliku z tytułu: bez separatorów ścieżki i znaków sterujących, najwyżej kMaxNameChars znaków.
std::string FileName(const std::string& title,
                     const std::string& fallback,
                     const std::string& extension) {
  std::u16string name = base::UTF8ToUTF16(title);
  std::u16string cleaned;
  for (char16_t c : name) {
    cleaned.push_back(c == u'/' || c == u'\\' || c < 0x20 ? u'-' : c);
  }
  cleaned = std::u16string(base::TrimWhitespace(cleaned, base::TRIM_ALL));
  if (cleaned.size() > kMaxNameChars) {
    cleaned.resize(kMaxNameChars);
  }
  return (cleaned.empty() ? fallback : base::UTF16ToUTF8(cleaned)) + extension;
}

std::string Title(const std::string& name, const std::string& extension) {
  return base::EndsWith(name, extension)
             ? name.substr(0, name.size() - extension.size())
             : name;
}

CloudNodePtr ToCloudNode(const base::DictValue& node) {
  const std::string* id = node.FindString("id");
  const std::string* name = node.FindString("name");
  const std::string* kind = node.FindString("kind");
  if (!id || !name || !kind) {
    return nullptr;
  }
  const std::string* updated_at = node.FindString("updatedAt");
  return CloudNode::New(*id, *name, *kind == "folder",
                        static_cast<int64_t>(node.FindDouble("size").value_or(0)),
                        updated_at ? *updated_at : std::string());
}

nexus_sidebar::mojom::BackupPtr ToBackup(const base::DictValue& item) {
  const std::string* id = item.FindString("id");
  const std::string* node_id = item.FindString("nodeId");
  const std::string* device = item.FindString("deviceName");
  const std::string* profile = item.FindString("profileName");
  const std::string* created_at = item.FindString("createdAt");
  if (!id || !node_id || !device || !profile || !created_at) {
    return nullptr;
  }
  return nexus_sidebar::mojom::Backup::New(
      *id, *node_id, *device, *profile,
      static_cast<int64_t>(item.FindDouble("size").value_or(0)), *created_at);
}

// Typ MIME pliku do wysyłki w formacie akceptowanym przez Cloud (`typ/podtyp`).
std::string UploadContentType(const std::string& mime) {
  const size_t slash = mime.find('/');
  const bool valid =
      !mime.empty() && mime.size() <= 255 && slash != std::string::npos &&
      slash > 0 && slash + 1 < mime.size() &&
      std::ranges::all_of(mime, [](char c) {
        return base::IsAsciiAlphaNumeric(c) || c == '/' || c == '.' ||
               c == '+' || c == '-' || c == '_';
      });
  return valid ? mime : "application/octet-stream";
}

// Nazwa pobranego pliku do listy i do chmury. Pobrania sterowane przez DevTools (automatyzacja, testy) zapisują
// plik pod identyfikatorem GUID pobrania — nazwę wyznaczają wtedy nagłówki odpowiedzi, tak jak przy zwykłym
// pobraniu (`net::GenerateFileName`).
std::string DownloadName(download::DownloadItem* item) {
  const base::FilePath reported = item->GetFileNameToReportUser();
  if (reported.AsUTF8Unsafe() != item->GetGuid()) {
    return reported.AsUTF8Unsafe();
  }
  return net::GenerateFileName(item->GetURL(), item->GetContentDisposition(),
                               std::string(), item->GetSuggestedFilename(),
                               item->GetMimeType(), "download")
      .AsUTF8Unsafe();
}

bool IsFile(const base::DictValue& node, const std::string& extension) {
  const std::string* kind = node.FindString("kind");
  const std::string* name = node.FindString("name");
  return kind && *kind == "file" && name && base::EndsWith(*name, extension);
}

}  // namespace

GURL CloudServiceUrl() {
  const base::CommandLine* command_line =
      base::CommandLine::ForCurrentProcess();
  if (command_line->HasSwitch(kCloudUrlSwitch)) {
    GURL url(command_line->GetSwitchValueASCII(kCloudUrlSwitch));
    if (url.is_valid()) {
      return url;
    }
  }
  return GURL(BUILDFLAG(NEXUS_CLOUD_URL));
}

std::string SerializeCollection(const Collection& collection) {
  base::ListValue items;
  for (const auto& item : collection.items) {
    items.Append(base::DictValue()
                     .Set("url", item->url.spec())
                     .Set("title", item->title)
                     .Set("addedAt", item->added_at));
  }
  return base::WriteJson(base::DictValue()
                             .Set("title", collection.title)
                             .Set("items", std::move(items)))
      .value_or("{}");
}

CollectionPtr ParseCollection(const std::string& id, const std::string& json) {
  std::optional<base::Value> value =
      base::JSONReader::Read(json, base::JSON_PARSE_RFC);
  if (!value || !value->is_dict()) {
    return nullptr;
  }
  const std::string* title = value->GetDict().FindString("title");
  const base::ListValue* items = value->GetDict().FindList("items");
  if (!title || !items) {
    return nullptr;
  }
  auto collection = Collection::New(id, *title, std::vector<nexus_sidebar::mojom::CollectionItemPtr>());
  for (const base::Value& entry : *items) {
    if (!entry.is_dict()) {
      continue;
    }
    const std::string* url = entry.GetDict().FindString("url");
    const std::string* item_title = entry.GetDict().FindString("title");
    const std::string* added_at = entry.GetDict().FindString("addedAt");
    GURL parsed(url ? *url : std::string());
    // Dokument jest edytowalny poza przeglądarką — przyjmowane są tylko adresy http i https.
    if (!parsed.is_valid() || !parsed.SchemeIsHTTPOrHTTPS()) {
      continue;
    }
    collection->items.push_back(CollectionItem::New(
        parsed, item_title ? *item_title : parsed.spec(),
        added_at ? *added_at : std::string()));
  }
  return collection;
}

NexusSidebarPageHandler::Response::Response() = default;
NexusSidebarPageHandler::Response::Response(Response&&) = default;
NexusSidebarPageHandler::Response& NexusSidebarPageHandler::Response::operator=(
    Response&&) = default;
NexusSidebarPageHandler::Response::~Response() = default;

NexusSidebarPageHandler::NexusSidebarPageHandler(
    mojo::PendingReceiver<nexus_sidebar::mojom::PageHandler> receiver,
    TopChromeWebUIController* controller,
    Profile* profile)
    : controller_(controller),
      profile_(profile),
      service_url_(CloudServiceUrl()),
      receiver_(this, std::move(receiver)) {}

NexusSidebarPageHandler::~NexusSidebarPageHandler() = default;

void NexusSidebarPageHandler::ShowUI() {
  if (auto embedder = controller_->embedder()) {
    embedder->ShowUI();
  }
}

void NexusSidebarPageHandler::GetState(GetStateCallback callback) {
  signin::IdentityManager* identity_manager =
      IdentityManagerFactory::GetForProfile(profile_);
  auto state = nexus_sidebar::mojom::SidebarState::New();
  if (identity_manager->HasPrimaryAccount(signin::ConsentLevel::kSignin)) {
    state->email =
        identity_manager->GetPrimaryAccountInfo(signin::ConsentLevel::kSignin)
            .email;
  }
  std::move(callback).Run(std::move(state));
}

void NexusSidebarPageHandler::OpenSignIn() {
  if (BrowserWindowInterface* browser = webui::GetBrowserWindowInterface(
          controller_->web_ui()->GetWebContents())) {
    browser->OpenGURL(GURL("chrome://nexus-signin"),
                      WindowOpenDisposition::NEW_FOREGROUND_TAB);
  }
}

void NexusSidebarPageHandler::OpenUrl(const GURL& url) {
  if (!url.SchemeIsHTTPOrHTTPS()) {
    return;
  }
  if (BrowserWindowInterface* browser = webui::GetBrowserWindowInterface(
          controller_->web_ui()->GetWebContents())) {
    browser->OpenGURL(url, WindowOpenDisposition::NEW_FOREGROUND_TAB);
  }
}

void NexusSidebarPageHandler::QueryHistory(const std::string& query,
                                           QueryHistoryCallback callback) {
  history::HistoryService* history = HistoryServiceFactory::GetForProfile(
      profile_, ServiceAccessType::EXPLICIT_ACCESS);
  if (!history) {
    std::move(callback).Run({});
    return;
  }
  history::QueryOptions options;
  options.max_count = kMaxHistoryEntries;
  options.duplicate_policy = history::QueryOptions::REMOVE_ALL_DUPLICATES;
  history->QueryHistory(
      base::UTF8ToUTF16(query), options,
      base::BindOnce(
          [](QueryHistoryCallback callback, history::QueryResults results) {
            std::vector<nexus_sidebar::mojom::HistoryEntryPtr> entries;
            for (const history::URLResult& result : results) {
              entries.push_back(nexus_sidebar::mojom::HistoryEntry::New(
                  result.url(), base::UTF16ToUTF8(result.title()),
                  result.visit_time().InMillisecondsFSinceUnixEpoch()));
            }
            std::move(callback).Run(std::move(entries));
          },
          std::move(callback)),
      &history_tracker_);
}

void NexusSidebarPageHandler::FetchToken(TokenCallback callback) {
  signin::IdentityManager* identity_manager =
      IdentityManagerFactory::GetForProfile(profile_);
  if (!identity_manager->HasPrimaryAccount(signin::ConsentLevel::kSignin)) {
    std::move(callback).Run(std::nullopt);
    return;
  }
  token_fetchers_.push_front(nullptr);
  auto it = token_fetchers_.begin();
  *it = std::make_unique<signin::PrimaryAccountAccessTokenFetcher>(
      signin::OAuthConsumerId::kNexusCloud, identity_manager,
      base::BindOnce(&NexusSidebarPageHandler::OnTokenFetched,
                     weak_factory_.GetWeakPtr(), it, std::move(callback)),
      signin::PrimaryAccountAccessTokenFetcher::Mode::kImmediate,
      signin::ConsentLevel::kSignin);
}

void NexusSidebarPageHandler::OnTokenFetched(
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

void NexusSidebarPageHandler::Request(const std::string& method,
                                      const std::string& path,
                                      std::optional<std::string> body,
                                      const std::string& content_type,
                                      bool json,
                                      ResponseCallback callback) {
  FetchToken(base::BindOnce(&NexusSidebarPageHandler::RequestWithToken,
                            weak_factory_.GetWeakPtr(), method, path,
                            std::move(body), content_type, json,
                            std::move(callback)));
}

void NexusSidebarPageHandler::RequestWithToken(
    const std::string& method,
    const std::string& path,
    std::optional<std::string> body,
    std::string content_type,
    bool json,
    ResponseCallback callback,
    std::optional<std::string> token) {
  if (!token) {
    Response failure;
    failure.error = "not_signed_in";
    std::move(callback).Run(std::move(failure));
    return;
  }
  auto request = std::make_unique<network::ResourceRequest>();
  request->url = service_url_.Resolve(path);
  request->method = method;
  request->credentials_mode = network::mojom::CredentialsMode::kOmit;
  request->headers.SetHeader(net::HttpRequestHeaders::kAuthorization,
                             "Bearer " + *token);
  if (json) {
    request->headers.SetHeader(net::HttpRequestHeaders::kAccept,
                               "application/json");
  }
  auto loader =
      network::SimpleURLLoader::Create(std::move(request), kTrafficAnnotation);
  if (body) {
    loader->AttachStringForUpload(*body, content_type);
  }
  loader->SetAllowHttpErrorResults(true);
  loaders_.push_front(std::move(loader));
  auto it = loaders_.begin();
  (*it)->DownloadToString(
      profile_->GetURLLoaderFactory().get(),
      base::BindOnce(&NexusSidebarPageHandler::OnRequestComplete,
                     weak_factory_.GetWeakPtr(), it, json,
                     std::move(callback)),
      kMaxBodyBytes);
}

void NexusSidebarPageHandler::OnRequestComplete(
    PendingLoaders::iterator it,
    bool json,
    ResponseCallback callback,
    std::optional<std::string> response_body) {
  Response response;
  if ((*it)->ResponseInfo() && (*it)->ResponseInfo()->headers) {
    response.status = (*it)->ResponseInfo()->headers->response_code();
  }
  loaders_.erase(it);
  if (!response_body || response.status == 0) {
    response.error = "network";
    std::move(callback).Run(std::move(response));
    return;
  }
  const bool ok = response.status >= 200 && response.status < 300;
  if (json || !ok) {
    // Parser JSON Chromium jest napisany w Rust — treść z sieci może być parsowana w procesie przeglądarki.
    response.json = base::JSONReader::Read(*response_body, base::JSON_PARSE_RFC);
  }
  if (!ok) {
    const std::string* code = response.json && response.json->is_dict()
                                  ? response.json->GetDict().FindString("code")
                                  : nullptr;
    response.error = code ? *code : "error";
  } else if (json && response.status != 204 &&
             (!response.json || !response.json->is_dict())) {
    response.error = "invalid_response";
  }
  response.body = std::move(*response_body);
  std::move(callback).Run(std::move(response));
}

void NexusSidebarPageHandler::ListNodes(
    const std::optional<std::string>& folder_id,
    NodesCallback callback) {
  std::string path = "v1/nodes";
  if (folder_id) {
    path += "?parentId=" + base::EscapeQueryParamValue(*folder_id, true);
  }
  Request("GET", path, std::nullopt, std::string(), /*json=*/true,
          base::BindOnce(
              [](NodesCallback callback, Response response) {
                std::vector<base::DictValue> nodes;
                if (response.error) {
                  std::move(callback).Run(std::move(nodes), response.error);
                  return;
                }
                const base::ListValue* items =
                    response.json->GetDict().FindList("items");
                if (!items) {
                  std::move(callback).Run(std::move(nodes), "invalid_response");
                  return;
                }
                for (const base::Value& item : *items) {
                  if (item.is_dict() && !item.GetDict().FindString("trashedAt")) {
                    nodes.push_back(item.GetDict().Clone());
                  }
                }
                std::move(callback).Run(std::move(nodes), std::nullopt);
              },
              std::move(callback)));
}

void NexusSidebarPageHandler::ListFolder(
    const std::optional<std::string>& folder_id,
    ListFolderCallback callback) {
  ListNodes(folder_id,
            base::BindOnce(
                [](ListFolderCallback callback, std::vector<base::DictValue> nodes,
                   std::optional<std::string> error) {
                  std::vector<CloudNodePtr> result;
                  for (const base::DictValue& node : nodes) {
                    if (CloudNodePtr converted = ToCloudNode(node)) {
                      result.push_back(std::move(converted));
                    }
                  }
                  // Foldery przed plikami, potem alfabetycznie.
                  std::ranges::sort(result, [](const CloudNodePtr& a,
                                               const CloudNodePtr& b) {
                    return a->is_folder != b->is_folder ? a->is_folder
                                                        : a->name < b->name;
                  });
                  std::move(callback).Run(
                      std::move(result),
                      error ? MakeFailure(*error) : nullptr);
                },
                std::move(callback)));
}

void NexusSidebarPageHandler::DownloadFile(const std::string& node_id) {
  FetchToken(base::BindOnce(
      [](base::WeakPtr<NexusSidebarPageHandler> handler, std::string node_id,
         std::optional<std::string> token) {
        if (!handler || !token) {
          return;
        }
        auto params = std::make_unique<download::DownloadUrlParameters>(
            handler->service_url_.Resolve(
                "v1/nodes/" + base::EscapePath(node_id) + "/content"),
            kDownloadTrafficAnnotation);
        params->add_request_header(net::HttpRequestHeaders::kAuthorization,
                                   "Bearer " + *token);
        params->set_download_source(download::DownloadSource::WEB_CONTENTS_API);
        handler->profile_->GetDownloadManager()->DownloadUrl(std::move(params));
      },
      weak_factory_.GetWeakPtr(), node_id));
}

void NexusSidebarPageHandler::EnsureModuleFolder(const std::string& name,
                                                 IdCallback callback) {
  if (auto it = module_folders_.find(name); it != module_folders_.end()) {
    std::move(callback).Run(it->second, std::nullopt);
    return;
  }
  auto on_root = base::BindOnce(
      [](base::WeakPtr<NexusSidebarPageHandler> handler, std::string name,
         IdCallback callback, std::optional<std::string> root_id,
         std::optional<std::string> error) {
        if (!handler) {
          return;
        }
        if (!root_id) {
          std::move(callback).Run(std::nullopt, error);
          return;
        }
        handler->root_folder_id_ = root_id;
        handler->EnsureFolder(
            root_id, name,
            base::BindOnce(
                [](base::WeakPtr<NexusSidebarPageHandler> handler,
                   std::string name, IdCallback callback,
                   std::optional<std::string> id,
                   std::optional<std::string> error) {
                  if (handler && id) {
                    handler->module_folders_[name] = *id;
                  }
                  std::move(callback).Run(id, error);
                },
                handler, name, std::move(callback)));
      },
      weak_factory_.GetWeakPtr(), name, std::move(callback));
  if (root_folder_id_) {
    std::move(on_root).Run(root_folder_id_, std::nullopt);
    return;
  }
  EnsureFolder(std::nullopt, kRootFolder, std::move(on_root));
}

void NexusSidebarPageHandler::EnsureFolder(std::optional<std::string> parent_id,
                                           std::string name,
                                           IdCallback callback) {
  ListNodes(parent_id,
            base::BindOnce(&NexusSidebarPageHandler::OnFolderListed,
                           weak_factory_.GetWeakPtr(), parent_id, name,
                           std::move(callback)));
}

void NexusSidebarPageHandler::OnFolderListed(
    std::optional<std::string> parent_id,
    std::string name,
    IdCallback callback,
    std::vector<base::DictValue> nodes,
    std::optional<std::string> error) {
  if (error) {
    std::move(callback).Run(std::nullopt, error);
    return;
  }
  for (const base::DictValue& node : nodes) {
    const std::string* kind = node.FindString("kind");
    const std::string* node_name = node.FindString("name");
    const std::string* id = node.FindString("id");
    if (kind && *kind == "folder" && node_name && *node_name == name && id) {
      std::move(callback).Run(*id, std::nullopt);
      return;
    }
  }
  base::DictValue body;
  body.Set("name", name);
  if (parent_id) {
    body.Set("parentId", *parent_id);
  } else {
    body.Set("parentId", base::Value());
  }
  Request("POST", "v1/folders", base::WriteJson(body).value_or("{}"),
          "application/json", /*json=*/true,
          base::BindOnce(
              [](IdCallback callback, Response response) {
                const std::string* id =
                    response.error ? nullptr
                                   : response.json->GetDict().FindString("id");
                if (!id) {
                  std::move(callback).Run(
                      std::nullopt, response.error.value_or("invalid_response"));
                  return;
                }
                std::move(callback).Run(*id, std::nullopt);
              },
              std::move(callback)));
}

void NexusSidebarPageHandler::UploadFile(std::string parent_id,
                                         std::optional<std::string> target_node_id,
                                         std::string name,
                                         std::string content_type,
                                         std::string content,
                                         NodeCallback callback) {
  base::DictValue body;
  body.Set("parentId", parent_id);
  body.Set("name", name);
  body.Set("size", base::checked_cast<int>(content.size()));
  body.Set("contentType", content_type);
  std::optional<std::string> rename_to;
  if (target_node_id) {
    body.Set("targetNodeId", *target_node_id);
    rename_to = name;
  }
  Request("POST", "v1/uploads", base::WriteJson(body).value_or("{}"),
          "application/json", /*json=*/true,
          base::BindOnce(&NexusSidebarPageHandler::OnUploadCreated,
                         weak_factory_.GetWeakPtr(), std::move(rename_to),
                         std::move(content), std::move(callback)));
}

void NexusSidebarPageHandler::OnUploadCreated(
    std::optional<std::string> rename_to,
    std::string content,
    NodeCallback callback,
    Response response) {
  if (response.error) {
    std::move(callback).Run(std::nullopt, response.error);
    return;
  }
  const std::string* id = response.json->GetDict().FindString("id");
  std::optional<int> parts = response.json->GetDict().FindInt("partCount");
  if (!id) {
    std::move(callback).Run(std::nullopt, "invalid_response");
    return;
  }
  // Notatki i kolekcje mieszczą się w jednej części (część ma co najmniej 5 MiB, treść najwyżej 4 MiB).
  if (parts != 1) {
    std::move(callback).Run(std::nullopt, "too_large");
    return;
  }
  const std::string upload_id = *id;
  Request("PUT", "v1/uploads/" + base::EscapePath(upload_id) + "/parts/1",
          std::move(content), "application/octet-stream", /*json=*/true,
          base::BindOnce(&NexusSidebarPageHandler::OnPartUploaded,
                         weak_factory_.GetWeakPtr(), std::move(rename_to),
                         upload_id, std::move(callback)));
}

void NexusSidebarPageHandler::OnPartUploaded(
    std::optional<std::string> rename_to,
    std::string upload_id,
    NodeCallback callback,
    Response response) {
  if (response.error) {
    std::move(callback).Run(std::nullopt, response.error);
    return;
  }
  Request("POST", "v1/uploads/" + base::EscapePath(upload_id) + "/complete",
          // Bez treści: pusty dokument z typem JSON serwer odrzuca (400).
          std::nullopt, std::string(), /*json=*/true,
          base::BindOnce(&NexusSidebarPageHandler::OnUploadCompleted,
                         weak_factory_.GetWeakPtr(), std::move(rename_to),
                         std::move(callback)));
}

void NexusSidebarPageHandler::OnUploadCompleted(
    std::optional<std::string> rename_to,
    NodeCallback callback,
    Response response) {
  if (response.error) {
    std::move(callback).Run(std::nullopt, response.error);
    return;
  }
  base::DictValue node = response.json->GetDict().Clone();
  const std::string* id = node.FindString("id");
  const std::string* name = node.FindString("name");
  if (!rename_to || !id || (name && *name == *rename_to)) {
    std::move(callback).Run(std::move(node), std::nullopt);
    return;
  }
  // Nowa wersja pliku z innym tytułem: zmiana nazwy pliku.
  base::DictValue body;
  body.Set("name", *rename_to);
  Request("PATCH", "v1/nodes/" + base::EscapePath(*id),
          base::WriteJson(body).value_or("{}"), "application/json",
          /*json=*/true,
          base::BindOnce(
              [](NodeCallback callback, Response response) {
                if (response.error) {
                  std::move(callback).Run(std::nullopt, response.error);
                  return;
                }
                std::move(callback).Run(response.json->GetDict().Clone(),
                                        std::nullopt);
              },
              std::move(callback)));
}

void NexusSidebarPageHandler::ListNotes(ListNotesCallback callback) {
  EnsureModuleFolder(kNotesFolder,
                     base::BindOnce(&NexusSidebarPageHandler::OnNotesFolder,
                                    weak_factory_.GetWeakPtr(),
                                    std::move(callback)));
}

void NexusSidebarPageHandler::OnNotesFolder(ListNotesCallback callback,
                                            std::optional<std::string> id,
                                            std::optional<std::string> error) {
  if (!id) {
    std::move(callback).Run({}, MakeFailure(error.value_or("error")));
    return;
  }
  ListNodes(id, base::BindOnce(
                    [](ListNotesCallback callback,
                       std::vector<base::DictValue> nodes,
                       std::optional<std::string> error) {
                      std::vector<CloudNodePtr> notes;
                      for (const base::DictValue& node : nodes) {
                        if (!IsFile(node, kNoteExtension)) {
                          continue;
                        }
                        if (CloudNodePtr note = ToCloudNode(node)) {
                          note->name = Title(note->name, kNoteExtension);
                          notes.push_back(std::move(note));
                        }
                      }
                      // Ostatnio zmienione na górze.
                      std::ranges::sort(notes, [](const CloudNodePtr& a,
                                                  const CloudNodePtr& b) {
                        return a->updated_at > b->updated_at;
                      });
                      std::move(callback).Run(
                          std::move(notes),
                          error ? MakeFailure(*error) : nullptr);
                    },
                    std::move(callback)));
}

void NexusSidebarPageHandler::ReadNote(const std::string& note_id,
                                       ReadNoteCallback callback) {
  Request("GET", "v1/nodes/" + base::EscapePath(note_id) + "/content",
          std::nullopt, std::string(), /*json=*/false,
          base::BindOnce(
              [](ReadNoteCallback callback, Response response) {
                if (response.error) {
                  std::move(callback).Run(std::nullopt,
                                          MakeFailure(*response.error));
                  return;
                }
                std::move(callback).Run(std::move(response.body), nullptr);
              },
              std::move(callback)));
}

void NexusSidebarPageHandler::SaveNote(const std::optional<std::string>& note_id,
                                       const std::string& title,
                                       const std::string& text,
                                       SaveNoteCallback callback) {
  EnsureModuleFolder(
      kNotesFolder,
      base::BindOnce(&NexusSidebarPageHandler::OnSaveNoteFolder,
                     weak_factory_.GetWeakPtr(), note_id, title, text,
                     std::move(callback)));
}

void NexusSidebarPageHandler::OnSaveNoteFolder(
    std::optional<std::string> note_id,
    std::string title,
    std::string text,
    SaveNoteCallback callback,
    std::optional<std::string> id,
    std::optional<std::string> error) {
  if (!id) {
    std::move(callback).Run(nullptr, MakeFailure(error.value_or("error")));
    return;
  }
  UploadFile(*id, note_id, FileName(title, "Notatka", kNoteExtension),
             "text/markdown", std::move(text),
             base::BindOnce(
                 [](SaveNoteCallback callback,
                    std::optional<base::DictValue> node,
                    std::optional<std::string> error) {
                   CloudNodePtr note = node ? ToCloudNode(*node) : nullptr;
                   if (!note) {
                     std::move(callback).Run(
                         nullptr,
                         MakeFailure(error.value_or("invalid_response")));
                     return;
                   }
                   note->name = Title(note->name, kNoteExtension);
                   std::move(callback).Run(std::move(note), nullptr);
                 },
                 std::move(callback)));
}

void NexusSidebarPageHandler::ListCollections(ListCollectionsCallback callback) {
  EnsureModuleFolder(
      kCollectionsFolder,
      base::BindOnce(&NexusSidebarPageHandler::OnCollectionsFolder,
                     weak_factory_.GetWeakPtr(), std::move(callback)));
}

void NexusSidebarPageHandler::OnCollectionsFolder(
    ListCollectionsCallback callback,
    std::optional<std::string> id,
    std::optional<std::string> error) {
  if (!id) {
    std::move(callback).Run({}, MakeFailure(error.value_or("error")));
    return;
  }
  ListNodes(id, base::BindOnce(&NexusSidebarPageHandler::OnCollectionFiles,
                               weak_factory_.GetWeakPtr(),
                               std::move(callback)));
}

void NexusSidebarPageHandler::OnCollectionFiles(
    ListCollectionsCallback callback,
    std::vector<base::DictValue> nodes,
    std::optional<std::string> error) {
  if (error) {
    std::move(callback).Run({}, MakeFailure(*error));
    return;
  }
  std::vector<std::string> ids;
  for (const base::DictValue& node : nodes) {
    if (const std::string* node_id = node.FindString("id");
        node_id && IsFile(node, kCollectionExtension)) {
      ids.push_back(*node_id);
    }
  }
  // Każdy dokument kolekcji czytany osobno; niepoprawne dokumenty są pomijane.
  auto barrier = base::BarrierCallback<CollectionPtr>(
      ids.size(),
      base::BindOnce(
          [](ListCollectionsCallback callback,
             std::vector<CollectionPtr> read) {
            std::vector<CollectionPtr> collections;
            for (CollectionPtr& collection : read) {
              if (collection) {
                collections.push_back(std::move(collection));
              }
            }
            std::ranges::sort(collections, [](const CollectionPtr& a,
                                              const CollectionPtr& b) {
              return a->title < b->title;
            });
            std::move(callback).Run(std::move(collections), nullptr);
          },
          std::move(callback)));
  for (const std::string& collection_id : ids) {
    Request("GET", "v1/nodes/" + base::EscapePath(collection_id) + "/content",
            std::nullopt, std::string(), /*json=*/false,
            base::BindOnce(
                [](std::string collection_id,
                   base::RepeatingCallback<void(CollectionPtr)> barrier,
                   Response response) {
                  barrier.Run(response.error
                                  ? nullptr
                                  : ParseCollection(collection_id, response.body));
                },
                collection_id, barrier));
  }
}

void NexusSidebarPageHandler::CreateCollection(
    const std::string& title,
    CreateCollectionCallback callback) {
  EnsureModuleFolder(
      kCollectionsFolder,
      base::BindOnce(&NexusSidebarPageHandler::OnCreateCollectionFolder,
                     weak_factory_.GetWeakPtr(), title, std::move(callback)));
}

void NexusSidebarPageHandler::OnCreateCollectionFolder(
    std::string title,
    CreateCollectionCallback callback,
    std::optional<std::string> id,
    std::optional<std::string> error) {
  if (!id) {
    std::move(callback).Run(nullptr, MakeFailure(error.value_or("error")));
    return;
  }
  auto collection = Collection::New(std::string(), title,
                                    std::vector<nexus_sidebar::mojom::CollectionItemPtr>());
  const std::string content = SerializeCollection(*collection);
  UploadFile(*id, std::nullopt,
             FileName(title, "Kolekcja", kCollectionExtension),
             "application/json", content,
             base::BindOnce(
                 [](CollectionPtr collection, CreateCollectionCallback callback,
                    std::optional<base::DictValue> node,
                    std::optional<std::string> error) {
                   const std::string* node_id =
                       node ? node->FindString("id") : nullptr;
                   if (!node_id) {
                     std::move(callback).Run(
                         nullptr,
                         MakeFailure(error.value_or("invalid_response")));
                     return;
                   }
                   collection->id = *node_id;
                   std::move(callback).Run(std::move(collection), nullptr);
                 },
                 std::move(collection), std::move(callback)));
}

void NexusSidebarPageHandler::AddActiveTab(const std::string& collection_id,
                                           AddActiveTabCallback callback) {
  BrowserWindowInterface* browser = webui::GetBrowserWindowInterface(
      controller_->web_ui()->GetWebContents());
  content::WebContents* tab =
      browser ? browser->GetTabStripModel()->GetActiveWebContents() : nullptr;
  if (!tab || !tab->GetLastCommittedURL().SchemeIsHTTPOrHTTPS()) {
    std::move(callback).Run(nullptr, MakeFailure("no_page"));
    return;
  }
  Request("GET", "v1/nodes/" + base::EscapePath(collection_id) + "/content",
          std::nullopt, std::string(), /*json=*/false,
          base::BindOnce(&NexusSidebarPageHandler::OnCollectionRead,
                         weak_factory_.GetWeakPtr(), collection_id,
                         tab->GetLastCommittedURL(),
                         base::UTF16ToUTF8(tab->GetTitle()),
                         std::move(callback)));
}

void NexusSidebarPageHandler::OnCollectionRead(std::string collection_id,
                                               GURL url,
                                               std::string title,
                                               AddActiveTabCallback callback,
                                               Response response) {
  if (response.error) {
    std::move(callback).Run(nullptr, MakeFailure(*response.error));
    return;
  }
  CollectionPtr collection = ParseCollection(collection_id, response.body);
  if (!collection) {
    std::move(callback).Run(nullptr, MakeFailure("invalid_response"));
    return;
  }
  collection->items.push_back(CollectionItem::New(
      url, title.empty() ? url.spec() : title,
      base::TimeFormatAsIso8601(base::Time::Now())));
  const std::string content = SerializeCollection(*collection);
  EnsureModuleFolder(
      kCollectionsFolder,
      base::BindOnce(
          [](base::WeakPtr<NexusSidebarPageHandler> handler,
             CollectionPtr collection, std::string content,
             AddActiveTabCallback callback, std::optional<std::string> folder_id,
             std::optional<std::string> error) {
            if (!handler) {
              return;
            }
            if (!folder_id) {
              std::move(callback).Run(nullptr,
                                      MakeFailure(error.value_or("error")));
              return;
            }
            const std::string name =
                FileName(collection->title, "Kolekcja", kCollectionExtension);
            const std::string id = collection->id;
            handler->UploadFile(
                *folder_id, id, name, "application/json", std::move(content),
                base::BindOnce(
                    [](CollectionPtr collection, AddActiveTabCallback callback,
                       std::optional<base::DictValue> node,
                       std::optional<std::string> error) {
                      if (!node) {
                        std::move(callback).Run(
                            nullptr, MakeFailure(error.value_or("error")));
                        return;
                      }
                      std::move(callback).Run(std::move(collection), nullptr);
                    },
                    std::move(collection), std::move(callback)));
          },
          weak_factory_.GetWeakPtr(), std::move(collection), content,
          std::move(callback)));
}

void NexusSidebarPageHandler::ListDownloads(ListDownloadsCallback callback) {
  content::DownloadManager::DownloadVector items;
  profile_->GetDownloadManager()->GetAllDownloads(&items);
  std::vector<download::DownloadItem*> completed;
  for (download::DownloadItem* item : items) {
    if (item->GetState() == download::DownloadItem::COMPLETE &&
        !item->GetFileExternallyRemoved() && !item->IsTemporary()) {
      completed.push_back(item);
    }
  }
  std::ranges::sort(completed, [](download::DownloadItem* a,
                                  download::DownloadItem* b) {
    return a->GetEndTime() > b->GetEndTime();
  });
  std::vector<nexus_sidebar::mojom::DownloadPtr> downloads;
  for (download::DownloadItem* item : completed) {
    if (downloads.size() == kMaxDownloads) {
      break;
    }
    downloads.push_back(nexus_sidebar::mojom::Download::New(
        item->GetGuid(), DownloadName(item),
        item->GetReceivedBytes(),
        item->GetEndTime().InMillisecondsFSinceUnixEpoch()));
  }
  std::move(callback).Run(std::move(downloads));
}

void NexusSidebarPageHandler::SaveDownload(const std::string& download_id,
                                           SaveDownloadCallback callback) {
  download::DownloadItem* item =
      profile_->GetDownloadManager()->GetDownloadByGuid(download_id);
  if (!item || item->GetState() != download::DownloadItem::COMPLETE ||
      item->GetFileExternallyRemoved()) {
    std::move(callback).Run(nullptr, MakeFailure("not_found"));
    return;
  }
  base::FilePath file = item->GetTargetFilePath();
  std::string name = DownloadName(item);
  std::string content_type = UploadContentType(item->GetMimeType());
  const int64_t size = item->GetReceivedBytes();
  EnsureModuleFolder(
      kDownloadsFolder,
      base::BindOnce(
          [](base::WeakPtr<NexusSidebarPageHandler> handler,
             base::FilePath file, std::string name, std::string content_type,
             int64_t size, SaveDownloadCallback callback,
             std::optional<std::string> folder_id,
             std::optional<std::string> error) {
            if (!handler) {
              return;
            }
            if (!folder_id) {
              std::move(callback).Run(nullptr,
                                      MakeFailure(error.value_or("error")));
              return;
            }
            base::DictValue body;
            body.Set("parentId", *folder_id);
            body.Set("name", name);
            body.Set("size", static_cast<double>(size));
            body.Set("contentType", content_type);
            handler->UploadFromDisk(
                "v1/uploads", std::move(body), std::move(file),
                base::BindOnce(
                    [](base::WeakPtr<NexusSidebarPageHandler> handler,
                       SaveDownloadCallback callback,
                       std::optional<std::string> upload_id,
                       std::optional<std::string> error) {
                      if (!handler) {
                        return;
                      }
                      if (!upload_id) {
                        std::move(callback).Run(
                            nullptr, MakeFailure(error.value_or("error")));
                        return;
                      }
                      handler->Request(
                          "POST",
                          "v1/uploads/" + base::EscapePath(*upload_id) +
                              "/complete",
                          std::nullopt, std::string(), /*json=*/true,
                          base::BindOnce(
                              [](SaveDownloadCallback callback,
                                 Response response) {
                                CloudNodePtr node =
                                    response.error
                                        ? nullptr
                                        : ToCloudNode(response.json->GetDict());
                                if (!node) {
                                  std::move(callback).Run(
                                      nullptr,
                                      MakeFailure(response.error.value_or(
                                          "invalid_response")));
                                  return;
                                }
                                std::move(callback).Run(std::move(node),
                                                        nullptr);
                              },
                              std::move(callback)));
                    },
                    handler, std::move(callback)));
          },
          weak_factory_.GetWeakPtr(), std::move(file), std::move(name),
          std::move(content_type), size, std::move(callback)));
}

void NexusSidebarPageHandler::UploadFromDisk(const std::string& create_path,
                                             base::DictValue create_body,
                                             base::FilePath file,
                                             FileUploadCallback done) {
  const int64_t size = create_body.FindDouble("size").value_or(0);
  Request(
      "POST", create_path, base::WriteJson(create_body).value_or("{}"),
      "application/json", /*json=*/true,
      base::BindOnce(
          [](base::WeakPtr<NexusSidebarPageHandler> handler,
             base::FilePath file, int64_t size, FileUploadCallback done,
             Response response) {
            if (!handler) {
              return;
            }
            if (response.error) {
              std::move(done).Run(std::nullopt, response.error);
              return;
            }
            const base::DictValue& upload = response.json->GetDict();
            const std::string* id = upload.FindString("id");
            const std::optional<double> part_size = upload.FindDouble("partSize");
            const std::optional<int> part_count = upload.FindInt("partCount");
            if (!id || !part_size || *part_size <= 0 || !part_count ||
                *part_count < 1) {
              std::move(done).Run(std::nullopt, "invalid_response");
              return;
            }
            handler->UploadNextPart(*id, std::move(file), size,
                                    static_cast<int64_t>(*part_size),
                                    *part_count, 1, std::move(done));
          },
          weak_factory_.GetWeakPtr(), std::move(file), size, std::move(done)));
}

void NexusSidebarPageHandler::UploadNextPart(std::string upload_id,
                                             base::FilePath file,
                                             int64_t size,
                                             int64_t part_size,
                                             int part_count,
                                             int part,
                                             FileUploadCallback done) {
  if (part > part_count) {
    std::move(done).Run(std::move(upload_id), std::nullopt);
    return;
  }
  const int64_t offset = part_size * (part - 1);
  const int64_t length = std::min(part_size, size - offset);
  if (length < 0) {
    std::move(done).Run(std::nullopt, "invalid_response");
    return;
  }
  const std::string path = "v1/uploads/" + base::EscapePath(upload_id) +
                           "/parts/" + base::NumberToString(part);
  FetchToken(base::BindOnce(
      &NexusSidebarPageHandler::RequestFileRange, weak_factory_.GetWeakPtr(),
      path, file, static_cast<uint64_t>(offset), static_cast<uint64_t>(length),
      base::BindOnce(
          [](base::WeakPtr<NexusSidebarPageHandler> handler,
             std::string upload_id, base::FilePath file, int64_t size,
             int64_t part_size, int part_count, int part,
             FileUploadCallback done, Response response) {
            if (!handler) {
              return;
            }
            if (response.error) {
              std::move(done).Run(std::nullopt, response.error);
              return;
            }
            handler->UploadNextPart(std::move(upload_id), std::move(file), size,
                                    part_size, part_count, part + 1,
                                    std::move(done));
          },
          weak_factory_.GetWeakPtr(), upload_id, file, size, part_size,
          part_count, part, std::move(done))));
}

void NexusSidebarPageHandler::RequestFileRange(const std::string& path,
                                               base::FilePath file,
                                               uint64_t offset,
                                               uint64_t length,
                                               ResponseCallback callback,
                                               std::optional<std::string> token) {
  if (!token) {
    Response failure;
    failure.error = "not_signed_in";
    std::move(callback).Run(std::move(failure));
    return;
  }
  auto request = std::make_unique<network::ResourceRequest>();
  request->url = service_url_.Resolve(path);
  request->method = "PUT";
  request->credentials_mode = network::mojom::CredentialsMode::kOmit;
  request->headers.SetHeader(net::HttpRequestHeaders::kAuthorization,
                             "Bearer " + *token);
  request->headers.SetHeader(net::HttpRequestHeaders::kAccept,
                             "application/json");
  auto loader =
      network::SimpleURLLoader::Create(std::move(request), kTrafficAnnotation);
  loader->AttachFileForUpload(file, "application/octet-stream", offset, length);
  loader->SetAllowHttpErrorResults(true);
  loaders_.push_front(std::move(loader));
  auto it = loaders_.begin();
  (*it)->DownloadToString(
      profile_->GetURLLoaderFactory().get(),
      base::BindOnce(&NexusSidebarPageHandler::OnRequestComplete,
                     weak_factory_.GetWeakPtr(), it, /*json=*/true,
                     std::move(callback)),
      kMaxBodyBytes);
}

void NexusSidebarPageHandler::ListBackups(ListBackupsCallback callback) {
  Request("GET", "v1/backups", std::nullopt, std::string(), /*json=*/true,
          base::BindOnce(
              [](ListBackupsCallback callback, Response response) {
                std::vector<nexus_sidebar::mojom::BackupPtr> backups;
                const base::ListValue* items =
                    response.error ? nullptr
                                   : response.json->GetDict().FindList("items");
                if (!items) {
                  std::move(callback).Run(
                      std::move(backups),
                      MakeFailure(response.error.value_or("invalid_response")));
                  return;
                }
                for (const base::Value& item : *items) {
                  if (item.is_dict()) {
                    if (auto backup = ToBackup(item.GetDict())) {
                      backups.push_back(std::move(backup));
                    }
                  }
                }
                std::move(callback).Run(std::move(backups), nullptr);
              },
              std::move(callback)));
}

void NexusSidebarPageHandler::CreateBackup(const std::string& passphrase,
                                           CreateBackupCallback callback) {
  if (passphrase.size() < kMinPassphraseChars) {
    std::move(callback).Run(nullptr, MakeFailure("passphrase_too_short"));
    return;
  }
  if (backup_) {
    std::move(callback).Run(nullptr, MakeFailure("busy"));
    return;
  }
  backup_ = std::make_unique<ProfileBackup>(profile_);
  backup_->Create(passphrase,
                  base::BindOnce(&NexusSidebarPageHandler::OnBackupArchive,
                                 weak_factory_.GetWeakPtr(), std::move(callback)));
}

void NexusSidebarPageHandler::OnBackupArchive(
    CreateBackupCallback callback,
    std::optional<base::FilePath> archive) {
  if (!archive) {
    backup_.reset();
    std::move(callback).Run(nullptr, MakeFailure("backup_failed"));
    return;
  }
  const std::string device = ProfileBackup::DeviceName();
  const std::string profile_name = backup_->ProfileName();
  base::ThreadPool::PostTaskAndReplyWithResult(
      FROM_HERE, {base::MayBlock(), base::TaskPriority::USER_VISIBLE},
      base::BindOnce(&base::GetFileSize, *archive),
      base::BindOnce(
          [](base::WeakPtr<NexusSidebarPageHandler> handler,
             base::FilePath archive, std::string device,
             std::string profile_name, CreateBackupCallback callback,
             std::optional<int64_t> size) {
            if (!handler) {
              return;
            }
            if (!size || *size <= 0) {
              handler->backup_.reset();
              std::move(callback).Run(nullptr, MakeFailure("backup_failed"));
              return;
            }
            base::DictValue body;
            body.Set("deviceName", device);
            body.Set("profileName", profile_name);
            body.Set("size", static_cast<double>(*size));
            handler->UploadFromDisk(
                "v1/backups", std::move(body), std::move(archive),
                base::BindOnce(
                    [](base::WeakPtr<NexusSidebarPageHandler> handler,
                       std::string device, std::string profile_name,
                       CreateBackupCallback callback,
                       std::optional<std::string> upload_id,
                       std::optional<std::string> error) {
                      if (!handler) {
                        return;
                      }
                      if (!upload_id) {
                        handler->backup_.reset();
                        std::move(callback).Run(
                            nullptr, MakeFailure(error.value_or("error")));
                        return;
                      }
                      base::DictValue target;
                      target.Set("deviceName", device);
                      target.Set("profileName", profile_name);
                      handler->Request(
                          "POST",
                          "v1/backups/" + base::EscapePath(*upload_id) +
                              "/commit",
                          base::WriteJson(target).value_or("{}"),
                          "application/json", /*json=*/true,
                          base::BindOnce(
                              [](base::WeakPtr<NexusSidebarPageHandler> handler,
                                 CreateBackupCallback callback,
                                 Response response) {
                                if (handler) {
                                  handler->backup_.reset();
                                }
                                auto backup =
                                    response.error
                                        ? nullptr
                                        : ToBackup(response.json->GetDict());
                                if (!backup) {
                                  std::move(callback).Run(
                                      nullptr,
                                      MakeFailure(response.error.value_or(
                                          "invalid_response")));
                                  return;
                                }
                                std::move(callback).Run(std::move(backup),
                                                        nullptr);
                              },
                              handler, std::move(callback)));
                    },
                    handler, std::move(device), std::move(profile_name),
                    std::move(callback)));
          },
          weak_factory_.GetWeakPtr(), *archive, device, profile_name,
          std::move(callback)));
}

void NexusSidebarPageHandler::RestoreBackup(const std::string& node_id,
                                            const std::string& passphrase,
                                            RestoreBackupCallback callback) {
  if (backup_) {
    std::move(callback).Run(nullptr, MakeFailure("busy"));
    return;
  }
  backup_ = std::make_unique<ProfileBackup>(profile_);
  FetchToken(base::BindOnce(
      [](base::WeakPtr<NexusSidebarPageHandler> handler, std::string node_id,
         std::string passphrase, RestoreBackupCallback callback,
         std::optional<std::string> token) {
        if (!handler) {
          return;
        }
        if (!token) {
          handler->backup_.reset();
          std::move(callback).Run(nullptr, MakeFailure("not_signed_in"));
          return;
        }
        auto request = std::make_unique<network::ResourceRequest>();
        request->url = handler->service_url_.Resolve(
            "v1/nodes/" + base::EscapePath(node_id) + "/content");
        request->credentials_mode = network::mojom::CredentialsMode::kOmit;
        request->headers.SetHeader(net::HttpRequestHeaders::kAuthorization,
                                   "Bearer " + *token);
        handler->loaders_.push_front(network::SimpleURLLoader::Create(
            std::move(request), kTrafficAnnotation));
        auto it = handler->loaders_.begin();
        (*it)->DownloadToTempFile(
            handler->profile_->GetURLLoaderFactory().get(),
            base::BindOnce(
                [](base::WeakPtr<NexusSidebarPageHandler> handler,
                   PendingLoaders::iterator it, std::string passphrase,
                   RestoreBackupCallback callback, base::FilePath file) {
                  if (!handler) {
                    return;
                  }
                  handler->loaders_.erase(it);
                  if (file.empty()) {
                    handler->backup_.reset();
                    std::move(callback).Run(nullptr, MakeFailure("network"));
                    return;
                  }
                  handler->backup_->Restore(
                      file, std::move(passphrase),
                      base::BindOnce(
                          [](base::WeakPtr<NexusSidebarPageHandler> handler,
                             base::FilePath file,
                             RestoreBackupCallback callback,
                             RestoreResult result) {
                            base::ThreadPool::PostTask(
                                FROM_HERE,
                                {base::MayBlock(),
                                 base::TaskPriority::BEST_EFFORT},
                                base::GetDeleteFileCallback(file));
                            if (handler) {
                              handler->backup_.reset();
                            }
                            if (result.error) {
                              std::move(callback).Run(
                                  nullptr, MakeFailure(*result.error));
                              return;
                            }
                            std::vector<nexus_sidebar::mojom::BackupExtensionPtr>
                                extensions;
                            for (const BackupExtension& extension :
                                 result.extensions) {
                              extensions.push_back(
                                  nexus_sidebar::mojom::BackupExtension::New(
                                      extension.id, extension.name,
                                      extension.version));
                            }
                            std::move(callback).Run(
                                nexus_sidebar::mojom::RestoreSummary::New(
                                    result.settings_restored,
                                    result.bookmarks_restored,
                                    std::move(extensions)),
                                nullptr);
                          },
                          handler, file, std::move(callback)));
                },
                handler, it, std::move(passphrase), std::move(callback)),
            // Kopia: zakładki i ustawienia, limit jak przy odczycie pliku kopii.
            256 * 1024 * 1024);
      },
      weak_factory_.GetWeakPtr(), node_id, passphrase, std::move(callback)));
}

void NexusSidebarPageHandler::OpenExtensionPage(const std::string& extension_id) {
  const bool valid =
      extension_id.size() == 32 &&
      std::ranges::all_of(extension_id, [](char c) { return c >= 'a' && c <= 'p'; });
  if (valid) {
    OpenUrl(GURL("https://chromewebstore.google.com/detail/" + extension_id));
  }
}

}  // namespace nexus
