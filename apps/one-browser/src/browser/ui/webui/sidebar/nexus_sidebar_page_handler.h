// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/ui/webui/sidebar/nexus_sidebar_page_handler.h
// Responsibility:   Implements nexus_sidebar_page_handler.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — obsługa panelu Nexus: chmura, notatki i kolekcje w Nexus Cloud (ADR-0038). Wywołania usługi
// wykonuje proces przeglądarki z tokenem konta (zakres `cloud`); strona dostaje wyłącznie dane.

#ifndef NEXUS_BROWSER_UI_WEBUI_SIDEBAR_NEXUS_SIDEBAR_PAGE_HANDLER_H_
#define NEXUS_BROWSER_UI_WEBUI_SIDEBAR_NEXUS_SIDEBAR_PAGE_HANDLER_H_

#include <list>
#include <map>
#include <memory>
#include <optional>
#include <string>
#include <vector>

#include "base/functional/callback.h"
#include "base/memory/raw_ptr.h"
#include "base/memory/weak_ptr.h"
#include "base/task/cancelable_task_tracker.h"
#include "base/values.h"
#include "base/files/file_path.h"
#include "mojo/public/cpp/bindings/pending_receiver.h"
#include "mojo/public/cpp/bindings/receiver.h"
#include "nexus/browser/ui/webui/sidebar/nexus_sidebar.mojom.h"
#include "url/gurl.h"

class GoogleServiceAuthError;
class Profile;
class TopChromeWebUIController;

namespace network {
class SimpleURLLoader;
}

namespace signin {
class PrimaryAccountAccessTokenFetcher;
struct AccessTokenInfo;
}

namespace nexus {

class ProfileBackup;

// Adres usługi Cloud: przełącznik `--nexus-cloud-url` (testy) albo wartość z budowy.
GURL CloudServiceUrl();

class NexusSidebarPageHandler : public nexus_sidebar::mojom::PageHandler {
 public:
  NexusSidebarPageHandler(
      mojo::PendingReceiver<nexus_sidebar::mojom::PageHandler> receiver,
      TopChromeWebUIController* controller,
      Profile* profile);
  ~NexusSidebarPageHandler() override;

  NexusSidebarPageHandler(const NexusSidebarPageHandler&) = delete;
  NexusSidebarPageHandler& operator=(const NexusSidebarPageHandler&) = delete;

  // nexus_sidebar::mojom::PageHandler:
  void ShowUI() override;
  void GetState(GetStateCallback callback) override;
  void OpenSignIn() override;
  void QueryHistory(const std::string& query,
                    QueryHistoryCallback callback) override;
  void ListFolder(const std::optional<std::string>& folder_id,
                  ListFolderCallback callback) override;
  void DownloadFile(const std::string& node_id) override;
  void ListNotes(ListNotesCallback callback) override;
  void ReadNote(const std::string& note_id, ReadNoteCallback callback) override;
  void SaveNote(const std::optional<std::string>& note_id,
                const std::string& title,
                const std::string& text,
                SaveNoteCallback callback) override;
  void ListCollections(ListCollectionsCallback callback) override;
  void CreateCollection(const std::string& title,
                        CreateCollectionCallback callback) override;
  void AddActiveTab(const std::string& collection_id,
                    AddActiveTabCallback callback) override;
  void OpenUrl(const GURL& url) override;
  void ListDownloads(ListDownloadsCallback callback) override;
  void SaveDownload(const std::string& download_id,
                    SaveDownloadCallback callback) override;
  void ListBackups(ListBackupsCallback callback) override;
  void CreateBackup(const std::string& passphrase,
                    CreateBackupCallback callback) override;
  void RestoreBackup(const std::string& node_id,
                     const std::string& passphrase,
                     RestoreBackupCallback callback) override;
  void OpenExtensionPage(const std::string& extension_id) override;

 private:
  struct Response {
    Response();
    Response(Response&&);
    Response& operator=(Response&&);
    ~Response();

    int status = 0;
    std::string body;
    std::optional<base::Value> json;
    // Kod błędu; brak — odpowiedź 2xx w oczekiwanym formacie.
    std::optional<std::string> error;
  };
  using ResponseCallback = base::OnceCallback<void(Response)>;
  using TokenCallback = base::OnceCallback<void(std::optional<std::string>)>;
  using PendingLoaders = std::list<std::unique_ptr<network::SimpleURLLoader>>;
  using NodesCallback =
      base::OnceCallback<void(std::vector<base::DictValue>, std::optional<std::string>)>;
  using IdCallback = base::OnceCallback<void(std::optional<std::string> id,
                                             std::optional<std::string> error)>;
  using NodeCallback = base::OnceCallback<void(std::optional<base::DictValue> node,
                                               std::optional<std::string> error)>;

  void FetchToken(TokenCallback callback);
  void OnTokenFetched(
      std::list<std::unique_ptr<signin::PrimaryAccountAccessTokenFetcher>>::iterator it,
      TokenCallback callback,
      GoogleServiceAuthError error,
      signin::AccessTokenInfo info);
  // Żądanie do usługi Cloud; `body` z typem `content_type` (JSON albo treść części pliku). `json` — odpowiedź
  // w JSON, inaczej treść pliku jako tekst.
  void Request(const std::string& method,
               const std::string& path,
               std::optional<std::string> body,
               const std::string& content_type,
               bool json,
               ResponseCallback callback);
  void RequestWithToken(const std::string& method,
                        const std::string& path,
                        std::optional<std::string> body,
                        std::string content_type,
                        bool json,
                        ResponseCallback callback,
                        std::optional<std::string> token);
  void OnRequestComplete(PendingLoaders::iterator it,
                         bool json,
                         ResponseCallback callback,
                         std::optional<std::string> response_body);

  // Węzły folderu (bez usuniętych do kosza).
  void ListNodes(const std::optional<std::string>& folder_id, NodesCallback callback);
  // Identyfikator folderu `Nexus/<name>` — tworzy brakujące foldery; wynik trafia do pamięci podręcznej.
  void EnsureModuleFolder(const std::string& name, IdCallback callback);
  void EnsureFolder(std::optional<std::string> parent_id,
                    std::string name,
                    IdCallback callback);
  void OnFolderListed(std::optional<std::string> parent_id,
                      std::string name,
                      IdCallback callback,
                      std::vector<base::DictValue> nodes,
                      std::optional<std::string> error);
  // Zapis pliku w folderze `parent_id` (nowy plik albo nowa wersja `target_node_id`): wysyłka jednoczęściowa.
  // Nowa wersja pliku o innej nazwie zmienia też nazwę pliku.
  void UploadFile(std::string parent_id,
                  std::optional<std::string> target_node_id,
                  std::string name,
                  std::string content_type,
                  std::string content,
                  NodeCallback callback);
  void OnUploadCreated(std::optional<std::string> rename_to,
                       std::string content,
                       NodeCallback callback,
                       Response response);
  void OnPartUploaded(std::optional<std::string> rename_to,
                      std::string upload_id,
                      NodeCallback callback,
                      Response response);
  // Wysyłka pliku z dysku: `create_path` otwiera wysyłkę (uploads albo backups), części czytane z pliku
  // zgodnie z `partSize` i `partCount`; `done` dostaje identyfikator wysyłki gotowej do zakończenia.
  using FileUploadCallback = base::OnceCallback<void(std::optional<std::string> upload_id,
                                                    std::optional<std::string> error)>;
  void UploadFromDisk(const std::string& create_path,
                      base::DictValue create_body,
                      base::FilePath file,
                      FileUploadCallback done);
  void UploadNextPart(std::string upload_id,
                      base::FilePath file,
                      int64_t size,
                      int64_t part_size,
                      int part_count,
                      int part,
                      FileUploadCallback done);
  void RequestFileRange(const std::string& path,
                        base::FilePath file,
                        uint64_t offset,
                        uint64_t length,
                        ResponseCallback callback,
                        std::optional<std::string> token);
  void OnBackupArchive(CreateBackupCallback callback,
                       std::optional<base::FilePath> archive);
  void OnUploadCompleted(std::optional<std::string> rename_to,
                         NodeCallback callback,
                         Response response);

  void OnNotesFolder(ListNotesCallback callback,
                     std::optional<std::string> id,
                     std::optional<std::string> error);
  void OnSaveNoteFolder(std::optional<std::string> note_id,
                        std::string title,
                        std::string text,
                        SaveNoteCallback callback,
                        std::optional<std::string> id,
                        std::optional<std::string> error);
  void OnCollectionsFolder(ListCollectionsCallback callback,
                           std::optional<std::string> id,
                           std::optional<std::string> error);
  void OnCollectionFiles(ListCollectionsCallback callback,
                         std::vector<base::DictValue> nodes,
                         std::optional<std::string> error);
  void OnCreateCollectionFolder(std::string title,
                                CreateCollectionCallback callback,
                                std::optional<std::string> id,
                                std::optional<std::string> error);
  void OnCollectionRead(std::string collection_id,
                        GURL url,
                        std::string title,
                        AddActiveTabCallback callback,
                        Response response);

  raw_ptr<TopChromeWebUIController> controller_;
  raw_ptr<Profile> profile_;
  const GURL service_url_;
  mojo::Receiver<nexus_sidebar::mojom::PageHandler> receiver_;
  std::list<std::unique_ptr<signin::PrimaryAccountAccessTokenFetcher>> token_fetchers_;
  PendingLoaders loaders_;
  // Folder główny modułów (`Nexus`) i foldery modułów (`Notatki`, `Kolekcje`) po nazwie.
  std::optional<std::string> root_folder_id_;
  std::map<std::string, std::string> module_folders_;
  base::CancelableTaskTracker history_tracker_;
  // Kopia profilu w toku (katalog roboczy żyje razem z obiektem).
  std::unique_ptr<ProfileBackup> backup_;

  base::WeakPtrFactory<NexusSidebarPageHandler> weak_factory_{this};
};

}  // namespace nexus

#endif  // NEXUS_BROWSER_UI_WEBUI_SIDEBAR_NEXUS_SIDEBAR_PAGE_HANDLER_H_

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
