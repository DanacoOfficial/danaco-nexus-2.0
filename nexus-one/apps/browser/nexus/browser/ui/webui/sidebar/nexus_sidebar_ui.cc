// Nexus One — kontroler WebUI panelu Nexus chrome://nexus-sidebar.top-chrome (ADR-0038).

#include "nexus/browser/ui/webui/sidebar/nexus_sidebar_ui.h"

#include <string>

#include "chrome/browser/profiles/profile.h"
#include "content/public/browser/web_contents.h"
#include "content/public/browser/web_ui.h"
#include "content/public/browser/web_ui_data_source.h"
#include "content/public/common/url_constants.h"
#include "nexus/browser/ui/webui/sidebar/nexus_sidebar_page_handler.h"
#include "nexus/grit/nexus_sidebar_resources.h"
#include "nexus/grit/nexus_sidebar_resources_map.h"
#include "nexus/grit/nexus_strings.h"
#include "ui/webui/webui_util.h"

namespace nexus {

NexusSidebarUIConfig::NexusSidebarUIConfig(std::string_view host)
    : DefaultTopChromeWebUIConfig(content::kChromeUIScheme, host) {}

NexusSidebarUIConfig::~NexusSidebarUIConfig() = default;

NexusSidebarUI::NexusSidebarUI(content::WebUI* web_ui, const GURL& url)
    : TopChromeWebUIController(web_ui) {
  // Źródło danych pod hostem strony: panel boczny albo pełne strony chmury i kolekcji.
  content::WebUIDataSource* source = content::WebUIDataSource::CreateAndAdd(
      web_ui->GetWebContents()->GetBrowserContext(), std::string(url.host()));
  webui::SetupWebUIDataSource(source, kNexusSidebarResources,
                              IDR_NEXUS_SIDEBAR_NEXUS_SIDEBAR_HTML);
  static constexpr webui::LocalizedString kStrings[] = {
      {"sidebarTitle", IDS_NEXUS_SIDEBAR_TITLE},
      {"sections", IDS_NEXUS_SIDEBAR_SECTIONS},
      {"history", IDS_NEXUS_SIDEBAR_HISTORY},
      {"cloud", IDS_NEXUS_SIDEBAR_CLOUD},
      {"notes", IDS_NEXUS_SIDEBAR_NOTES},
      {"collections", IDS_NEXUS_SIDEBAR_COLLECTIONS},
      {"searchHistory", IDS_NEXUS_SIDEBAR_SEARCH_HISTORY},
      {"historyEmpty", IDS_NEXUS_SIDEBAR_HISTORY_EMPTY},
      {"signinIntro", IDS_NEXUS_SIDEBAR_SIGNIN_INTRO},
      {"signin", IDS_NEXUS_SIDEBAR_SIGNIN},
      {"cloudRoot", IDS_NEXUS_SIDEBAR_CLOUD_ROOT},
      {"folderUp", IDS_NEXUS_SIDEBAR_FOLDER_UP},
      {"folderEmpty", IDS_NEXUS_SIDEBAR_FOLDER_EMPTY},
      {"download", IDS_NEXUS_SIDEBAR_DOWNLOAD},
      {"newNote", IDS_NEXUS_SIDEBAR_NEW_NOTE},
      {"noteTitle", IDS_NEXUS_SIDEBAR_NOTE_TITLE},
      {"noteText", IDS_NEXUS_SIDEBAR_NOTE_TEXT},
      {"save", IDS_NEXUS_SIDEBAR_SAVE},
      {"saved", IDS_NEXUS_SIDEBAR_SAVED},
      {"notesEmpty", IDS_NEXUS_SIDEBAR_NOTES_EMPTY},
      {"newCollection", IDS_NEXUS_SIDEBAR_NEW_COLLECTION},
      {"collectionTitle", IDS_NEXUS_SIDEBAR_COLLECTION_TITLE},
      {"create", IDS_NEXUS_SIDEBAR_CREATE},
      {"addActiveTab", IDS_NEXUS_SIDEBAR_ADD_ACTIVE_TAB},
      {"collectionsEmpty", IDS_NEXUS_SIDEBAR_COLLECTIONS_EMPTY},
      {"collectionEmpty", IDS_NEXUS_SIDEBAR_COLLECTION_EMPTY},
      {"errorNotSignedIn", IDS_NEXUS_SIDEBAR_ERROR_NOT_SIGNED_IN},
      {"errorNetwork", IDS_NEXUS_SIDEBAR_ERROR_NETWORK},
      {"errorNoPage", IDS_NEXUS_SIDEBAR_ERROR_NO_PAGE},
      {"errorTooLarge", IDS_NEXUS_SIDEBAR_ERROR_TOO_LARGE},
      {"errorQuota", IDS_NEXUS_SIDEBAR_ERROR_QUOTA},
      {"errorGeneric", IDS_NEXUS_SIDEBAR_ERROR_GENERIC},
      {"downloads", IDS_NEXUS_SIDEBAR_DOWNLOADS},
      {"downloadsEmpty", IDS_NEXUS_SIDEBAR_DOWNLOADS_EMPTY},
      {"saveToCloud", IDS_NEXUS_SIDEBAR_SAVE_TO_CLOUD},
      {"savedToCloud", IDS_NEXUS_SIDEBAR_SAVED_TO_CLOUD},
      {"backup", IDS_NEXUS_SIDEBAR_BACKUP},
      {"backupIntro", IDS_NEXUS_SIDEBAR_BACKUP_INTRO},
      {"passphrase", IDS_NEXUS_SIDEBAR_PASSPHRASE},
      {"createBackup", IDS_NEXUS_SIDEBAR_CREATE_BACKUP},
      {"backupCreated", IDS_NEXUS_SIDEBAR_BACKUP_CREATED},
      {"backupsEmpty", IDS_NEXUS_SIDEBAR_BACKUPS_EMPTY},
      {"restore", IDS_NEXUS_SIDEBAR_RESTORE},
      {"restored", IDS_NEXUS_SIDEBAR_RESTORED},
      {"backupExtensions", IDS_NEXUS_SIDEBAR_BACKUP_EXTENSIONS},
      {"install", IDS_NEXUS_SIDEBAR_INSTALL},
      {"errorWrongPassphrase", IDS_NEXUS_SIDEBAR_ERROR_WRONG_PASSPHRASE},
      {"errorPassphraseTooShort", IDS_NEXUS_SIDEBAR_ERROR_PASSPHRASE_TOO_SHORT},
      {"errorNameTaken", IDS_NEXUS_SIDEBAR_ERROR_NAME_TAKEN},
      {"errorBusy", IDS_NEXUS_SIDEBAR_ERROR_BUSY},
      {"errorInvalidBackup", IDS_NEXUS_SIDEBAR_ERROR_INVALID_BACKUP},
      {"errorNotFound", IDS_NEXUS_SIDEBAR_ERROR_NOT_FOUND},
      {"errorInfected", IDS_NEXUS_SIDEBAR_ERROR_INFECTED},
      {"errorScanUnavailable", IDS_NEXUS_SIDEBAR_ERROR_SCAN_UNAVAILABLE},
  };
  source->AddLocalizedStrings(kStrings);
  source->UseStringsJs();
}

NexusSidebarUI::~NexusSidebarUI() = default;

void NexusSidebarUI::BindInterface(
    mojo::PendingReceiver<nexus_sidebar::mojom::PageHandlerFactory> receiver) {
  factory_receiver_.reset();
  factory_receiver_.Bind(std::move(receiver));
}

void NexusSidebarUI::CreatePageHandler(
    mojo::PendingReceiver<nexus_sidebar::mojom::PageHandler> receiver) {
  page_handler_ = std::make_unique<NexusSidebarPageHandler>(
      std::move(receiver), this, Profile::FromWebUI(web_ui()));
}

WEB_UI_CONTROLLER_TYPE_IMPL(NexusSidebarUI)

}  // namespace nexus
