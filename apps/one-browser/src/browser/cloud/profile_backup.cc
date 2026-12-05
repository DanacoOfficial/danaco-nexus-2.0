// Nexus One — kopia zapasowa profilu (wymaganie PRD „Zapis pobrań do chmury, kopia zapasowa profilu”, ADR-0040).

#include "nexus/browser/cloud/profile_backup.h"

#include <utility>

#include "base/files/file_util.h"
#include "base/i18n/time_formatting.h"
#include "base/json/json_reader.h"
#include "base/json/json_writer.h"
#include "base/strings/utf_string_conversions.h"
#include "base/task/thread_pool.h"
#include "base/time/time.h"
#include "base/values.h"
#include "chrome/browser/bookmarks/bookmark_html_writer.h"
#include "chrome/browser/browser_process.h"
#include "chrome/browser/importer/external_process_importer_host.h"
#include "chrome/browser/importer/profile_writer.h"
#include "chrome/browser/profiles/profile.h"
#include "chrome/browser/profiles/profile_attributes_entry.h"
#include "chrome/browser/profiles/profile_attributes_storage.h"
#include "chrome/browser/profiles/profile_manager.h"
#include "components/prefs/pref_service.h"
#include "components/user_data_importer/common/importer_data_types.h"
#include "components/version_info/version_info.h"
#include "extensions/browser/extension_registry.h"
#include "extensions/common/extension.h"
#include "extensions/common/manifest.h"
#include "net/base/network_interfaces.h"
#include "nexus/browser/cloud/backup_crypto.h"
#include "third_party/zlib/google/zip.h"

namespace nexus {

const char* const kBackupPreferences[] = {
    "homepage",
    "homepage_is_newtabpage",
    "browser.show_home_button",
    "session.restore_on_startup",
    "session.startup_urls",
    "bookmark_bar.show_on_all_tabs",
    "intl.accept_languages",
    "search.suggest_enabled",
    "enable_do_not_track",
    "safebrowsing.enabled",
    "safebrowsing.enhanced",
    "webkit.webprefs.default_font_size",
    "webkit.webprefs.default_fixed_font_size",
    "webkit.webprefs.minimum_font_size",
    "webkit.webprefs.fonts.standard.Zyyy",
    "webkit.webprefs.fonts.serif.Zyyy",
    "webkit.webprefs.fonts.sansserif.Zyyy",
    "webkit.webprefs.fonts.fixed.Zyyy",
};

namespace {

constexpr int kSchemaVersion = 1;
constexpr char kBookmarksFile[] = "bookmarks.html";
constexpr char kSettingsFile[] = "settings.json";
constexpr char kExtensionsFile[] = "extensions.json";
constexpr char kManifestFile[] = "manifest.json";
// Plik kopii do odczytu przy przywracaniu — zakładki i ustawienia zajmują najwyżej kilka MiB.
constexpr int64_t kMaxBackupBytes = 256 * 1024 * 1024;

base::FilePath EnsureDir(base::FilePath dir) {
  if (!dir.empty()) {
    return dir;
  }
  base::FilePath created;
  return base::CreateNewTempDirectory("nexus-backup", &created) ? created
                                                                : base::FilePath();
}

struct Sealed {
  base::FilePath work_dir;
  std::optional<base::FilePath> file;
};

// Pakuje katalog z treścią kopii i szyfruje archiwum (wątek z dostępem do dysku).
Sealed SealContent(base::FilePath work_dir,
                   base::FilePath content_dir,
                   std::string passphrase,
                   std::string settings,
                   std::string extensions,
                   std::string manifest) {
  Sealed result{work_dir, std::nullopt};
  const base::FilePath zip_path = work_dir.AppendASCII("backup.zip");
  if (!base::WriteFile(content_dir.AppendASCII(kSettingsFile), settings) ||
      !base::WriteFile(content_dir.AppendASCII(kExtensionsFile), extensions) ||
      !base::WriteFile(content_dir.AppendASCII(kManifestFile), manifest) ||
      !zip::Zip(content_dir, zip_path, /*include_hidden_files=*/false)) {
    return result;
  }
  std::optional<std::vector<uint8_t>> archive = base::ReadFileToBytes(zip_path);
  base::DeleteFile(zip_path);
  base::DeletePathRecursively(content_dir);
  if (!archive) {
    return result;
  }
  const base::FilePath sealed_path = work_dir.AppendASCII("profile.nxbackup");
  if (base::WriteFile(sealed_path, SealBackup(*archive, passphrase))) {
    result.file = sealed_path;
  }
  return result;
}

}  // namespace

struct ProfileBackup::Unpacked {
  base::FilePath work_dir;
  std::optional<std::string> error;
  std::optional<base::FilePath> bookmarks;
  base::DictValue settings;
  std::vector<BackupExtension> extensions;
};

namespace {

// Odszyfrowuje i rozpakowuje kopię (wątek z dostępem do dysku).
std::unique_ptr<ProfileBackup::Unpacked> UnpackBackup(base::FilePath work_dir,
                                                      base::FilePath sealed_file,
                                                      std::string passphrase) {
  auto unpacked = std::make_unique<ProfileBackup::Unpacked>();
  unpacked->work_dir = EnsureDir(work_dir);
  const std::optional<int64_t> size = base::GetFileSize(sealed_file);
  if (unpacked->work_dir.empty() || !size || *size <= 0 ||
      *size > kMaxBackupBytes) {
    unpacked->error = "invalid_backup";
    return unpacked;
  }
  std::optional<std::vector<uint8_t>> sealed = base::ReadFileToBytes(sealed_file);
  if (!sealed) {
    unpacked->error = "invalid_backup";
    return unpacked;
  }
  std::optional<std::vector<uint8_t>> archive = OpenBackup(*sealed, passphrase);
  if (!archive) {
    unpacked->error = "wrong_passphrase";
    return unpacked;
  }
  const base::FilePath zip_path = unpacked->work_dir.AppendASCII("restore.zip");
  const base::FilePath content_dir = unpacked->work_dir.AppendASCII("restore");
  base::DeletePathRecursively(content_dir);
  if (!base::WriteFile(zip_path, *archive) ||
      !zip::Unzip(zip_path, content_dir)) {
    unpacked->error = "invalid_backup";
    return unpacked;
  }
  base::DeleteFile(zip_path);
  std::string text;
  if (base::ReadFileToString(content_dir.AppendASCII(kSettingsFile), &text)) {
    if (std::optional<base::Value> value =
            base::JSONReader::Read(text, base::JSON_PARSE_RFC);
        value && value->is_dict()) {
      unpacked->settings = std::move(value->GetDict());
    }
  }
  if (base::ReadFileToString(content_dir.AppendASCII(kExtensionsFile), &text)) {
    std::optional<base::Value> value =
        base::JSONReader::Read(text, base::JSON_PARSE_RFC);
    if (value && value->is_list()) {
      for (const base::Value& item : value->GetList()) {
        if (!item.is_dict()) {
          continue;
        }
        const std::string* id = item.GetDict().FindString("id");
        const std::string* name = item.GetDict().FindString("name");
        const std::string* version = item.GetDict().FindString("version");
        if (id && name && version) {
          unpacked->extensions.push_back({*id, *name, *version});
        }
      }
    }
  }
  const base::FilePath bookmarks = content_dir.AppendASCII(kBookmarksFile);
  if (base::PathExists(bookmarks)) {
    unpacked->bookmarks = bookmarks;
  }
  return unpacked;
}

}  // namespace

RestoreResult::RestoreResult() = default;
RestoreResult::RestoreResult(RestoreResult&&) = default;
RestoreResult& RestoreResult::operator=(RestoreResult&&) = default;
RestoreResult::~RestoreResult() = default;

ProfileBackup::ProfileBackup(Profile* profile) : profile_(profile) {}

ProfileBackup::~ProfileBackup() {
  if (importer_host_) {
    importer_host_->set_observer(nullptr);
  }
  if (!work_dir_.empty()) {
    base::ThreadPool::PostTask(
        FROM_HERE, {base::MayBlock(), base::TaskPriority::BEST_EFFORT},
        base::GetDeletePathRecursivelyCallback(work_dir_));
  }
}

// static
std::string ProfileBackup::DeviceName() {
  const std::string host = net::GetHostName();
  return host.empty() ? "Nexus One" : host.substr(0, 100);
}

std::string ProfileBackup::ProfileName() const {
  ProfileAttributesEntry* entry =
      g_browser_process->profile_manager()
          ->GetProfileAttributesStorage()
          .GetProfileAttributesWithPath(profile_->GetPath());
  const std::string name =
      entry ? base::UTF16ToUTF8(entry->GetLocalProfileName()) : std::string();
  return name.empty() ? profile_->GetBaseName().AsUTF8Unsafe().substr(0, 100)
                      : name.substr(0, 100);
}

void ProfileBackup::Create(std::string passphrase, CreateCallback callback) {
  base::ThreadPool::PostTaskAndReplyWithResult(
      FROM_HERE, {base::MayBlock(), base::TaskPriority::USER_VISIBLE},
      base::BindOnce(
          [](base::FilePath dir) -> std::optional<base::FilePath> {
            base::FilePath work_dir = EnsureDir(dir);
            if (work_dir.empty() ||
                !base::CreateDirectory(work_dir.AppendASCII("content"))) {
              return std::nullopt;
            }
            return work_dir;
          },
          work_dir_),
      base::BindOnce(&ProfileBackup::OnWorkDirReady, weak_factory_.GetWeakPtr(),
                     std::move(passphrase), std::move(callback)));
}

void ProfileBackup::OnWorkDirReady(std::string passphrase,
                                   CreateCallback callback,
                                   std::optional<base::FilePath> dir) {
  if (!dir) {
    std::move(callback).Run(std::nullopt);
    return;
  }
  work_dir_ = *dir;
  bookmark_html_writer::WriteBookmarks(
      profile_, work_dir_.AppendASCII("content").AppendASCII(kBookmarksFile),
      base::BindOnce(
          [](base::WeakPtr<ProfileBackup> self, std::string passphrase,
             CreateCallback callback, bookmark_html_writer::Result result) {
            if (!self) {
              return;
            }
            self->OnBookmarksWritten(
                std::move(passphrase), std::move(callback),
                result == bookmark_html_writer::Result::kSuccess);
          },
          weak_factory_.GetWeakPtr(), std::move(passphrase),
          std::move(callback)));
}

void ProfileBackup::OnBookmarksWritten(std::string passphrase,
                                       CreateCallback callback,
                                       bool bookmarks_ok) {
  if (!bookmarks_ok) {
    std::move(callback).Run(std::nullopt);
    return;
  }
  // Ustawienia: tylko wartości zmienione przez użytkownika z zamkniętej listy.
  PrefService* prefs = profile_->GetPrefs();
  base::DictValue settings;
  for (const char* key : kBackupPreferences) {
    const PrefService::Preference* pref = prefs->FindPreference(key);
    if (pref && pref->HasUserSetting()) {
      settings.Set(key, pref->GetValue()->Clone());
    }
  }
  base::ListValue extensions;
  for (const auto& extension :
       extensions::ExtensionRegistry::Get(profile_)->enabled_extensions()) {
    if (extensions::Manifest::IsComponentLocation(extension->location())) {
      continue;
    }
    extensions.Append(base::DictValue()
                          .Set("id", extension->id())
                          .Set("name", extension->name())
                          .Set("version", extension->VersionString()));
  }
  base::DictValue manifest;
  manifest.Set("schema", kSchemaVersion);
  manifest.Set("browserVersion", version_info::GetVersionNumber());
  manifest.Set("device", DeviceName());
  manifest.Set("profile", ProfileName());
  manifest.Set("createdAt", base::TimeFormatAsIso8601(base::Time::Now()));

  base::ThreadPool::PostTaskAndReplyWithResult(
      FROM_HERE, {base::MayBlock(), base::TaskPriority::USER_VISIBLE},
      base::BindOnce(&SealContent, work_dir_, work_dir_.AppendASCII("content"),
                     std::move(passphrase),
                     base::WriteJson(settings).value_or("{}"),
                     base::WriteJson(extensions).value_or("[]"),
                     base::WriteJson(manifest).value_or("{}")),
      base::BindOnce(
          [](CreateCallback callback, Sealed sealed) {
            std::move(callback).Run(sealed.file);
          },
          std::move(callback)));
}

void ProfileBackup::Restore(base::FilePath sealed_file,
                            std::string passphrase,
                            RestoreCallback callback) {
  base::ThreadPool::PostTaskAndReplyWithResult(
      FROM_HERE, {base::MayBlock(), base::TaskPriority::USER_VISIBLE},
      base::BindOnce(&UnpackBackup, work_dir_, std::move(sealed_file),
                     std::move(passphrase)),
      base::BindOnce(&ProfileBackup::OnUnpacked, weak_factory_.GetWeakPtr(),
                     std::move(callback)));
}

void ProfileBackup::OnUnpacked(RestoreCallback callback,
                               std::unique_ptr<Unpacked> unpacked) {
  if (work_dir_.empty()) {
    work_dir_ = unpacked->work_dir;
  }
  RestoreResult result;
  if (unpacked->error) {
    result.error = unpacked->error;
    std::move(callback).Run(std::move(result));
    return;
  }
  // Ustawienia z listy: tylko preferencje zarejestrowane, modyfikowalne i o zgodnym typie.
  PrefService* prefs = profile_->GetPrefs();
  for (const char* key : kBackupPreferences) {
    const base::Value* value = unpacked->settings.Find(key);
    const PrefService::Preference* pref = prefs->FindPreference(key);
    if (value && pref && pref->IsUserModifiable() &&
        value->type() == pref->GetType()) {
      prefs->Set(key, value->Clone());
      ++result.settings_restored;
    }
  }
  result.extensions = std::move(unpacked->extensions);
  if (!unpacked->bookmarks) {
    std::move(callback).Run(std::move(result));
    return;
  }
  // Zakładki: importer plików HTML przeglądarki (osobny folder w pasku zakładek).
  pending_restore_ = std::move(result);
  pending_callback_ = std::move(callback);
  user_data_importer::SourceProfile source;
  source.importer_type = user_data_importer::TYPE_BOOKMARKS_FILE;
  source.source_path = *unpacked->bookmarks;
  importer_host_ = new ExternalProcessImporterHost();
  importer_host_->set_observer(this);
  importer_host_->set_headless();
  importer_host_->StartImportSettings(source, profile_,
                                      user_data_importer::FAVORITES,
                                      new ProfileWriter(profile_));
}

void ProfileBackup::ImportStarted() {}

void ProfileBackup::ImportItemStarted(user_data_importer::ImportItem item) {}

void ProfileBackup::ImportItemEnded(user_data_importer::ImportItem item) {
  if (item == user_data_importer::FAVORITES) {
    pending_restore_.bookmarks_restored = true;
  }
}

void ProfileBackup::ImportEnded() {
  importer_host_->set_observer(nullptr);
  importer_host_ = nullptr;
  RestoreResult result = std::move(pending_restore_);
  pending_restore_ = RestoreResult();
  RestoreCallback callback = std::move(pending_callback_);
  if (!result.bookmarks_restored) {
    result.error = "import_failed";
  }
  // Wywołanie zwrotne może zniszczyć ten obiekt (handler zwalnia kopię po przywróceniu) — to ostatnia operacja.
  if (callback) {
    std::move(callback).Run(std::move(result));
  }
}

}  // namespace nexus
