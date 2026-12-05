// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/cloud/profile_backup.h
// Responsibility:   Implements profile_backup.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — kopia zapasowa profilu (wymaganie PRD „Zapis pobrań do chmury, kopia zapasowa profilu”, ADR-0040): archiwum zakładek, wybranych ustawień i listy rozszerzeń
// szyfrowane frazą synchronizacji; przywracanie zakładek (importer plików HTML) i ustawień.

#ifndef NEXUS_BROWSER_CLOUD_PROFILE_BACKUP_H_
#define NEXUS_BROWSER_CLOUD_PROFILE_BACKUP_H_

#include <memory>
#include <optional>
#include <string>
#include <vector>

#include "base/files/file_path.h"
#include "base/functional/callback.h"
#include "base/memory/raw_ptr.h"
#include "base/memory/weak_ptr.h"
#include "chrome/browser/importer/importer_progress_observer.h"

class ExternalProcessImporterHost;
class Profile;

namespace nexus {

// Ustawienia zapisywane w kopii i przywracane z niej (zamknięta lista — bez danych konta i urządzenia).
extern const char* const kBackupPreferences[];

struct BackupExtension {
  std::string id;
  std::string name;
  std::string version;
};

struct RestoreResult {
  RestoreResult();
  RestoreResult(RestoreResult&&);
  RestoreResult& operator=(RestoreResult&&);
  ~RestoreResult();

  // Kod błędu (`wrong_passphrase`, `invalid_backup`, `import_failed`); brak — przywrócono.
  std::optional<std::string> error;
  int settings_restored = 0;
  bool bookmarks_restored = false;
  std::vector<BackupExtension> extensions;
};

class ProfileBackup : public importer::ImporterProgressObserver {
 public:
  using CreateCallback = base::OnceCallback<void(std::optional<base::FilePath>)>;
  using RestoreCallback = base::OnceCallback<void(RestoreResult)>;

  explicit ProfileBackup(Profile* profile);
  ~ProfileBackup() override;

  ProfileBackup(const ProfileBackup&) = delete;
  ProfileBackup& operator=(const ProfileBackup&) = delete;

  // Tworzy zaszyfrowany plik kopii w katalogu tymczasowym tego obiektu (ważny do jego zniszczenia).
  void Create(std::string passphrase, CreateCallback callback);

  // Odszyfrowuje plik kopii, importuje zakładki i stosuje ustawienia z listy.
  void Restore(base::FilePath sealed_file,
               std::string passphrase,
               RestoreCallback callback);

  // Katalog roboczy (tworzony przy pierwszym użyciu, usuwany w tle przy zniszczeniu obiektu).
  const base::FilePath& work_dir() const { return work_dir_; }

  // Nazwa urządzenia i profilu zapisywane w kopii i w rejestrze kopii Nexus Cloud.
  static std::string DeviceName();
  std::string ProfileName() const;

 public:
  // Wynik odszyfrowania i rozpakowania kopii (wątek z dostępem do dysku).
  struct Unpacked;

 private:
  void OnWorkDirReady(std::string passphrase,
                      CreateCallback callback,
                      std::optional<base::FilePath> dir);
  void OnBookmarksWritten(std::string passphrase,
                          CreateCallback callback,
                          bool bookmarks_ok);
  void OnUnpacked(RestoreCallback callback, std::unique_ptr<Unpacked> unpacked);

  // importer::ImporterProgressObserver:
  void ImportStarted() override;
  void ImportItemStarted(user_data_importer::ImportItem item) override;
  void ImportItemEnded(user_data_importer::ImportItem item) override;
  void ImportEnded() override;

  raw_ptr<Profile> profile_;
  base::FilePath work_dir_;
  raw_ptr<ExternalProcessImporterHost> importer_host_ = nullptr;
  RestoreResult pending_restore_;
  RestoreCallback pending_callback_;

  base::WeakPtrFactory<ProfileBackup> weak_factory_{this};
};

}  // namespace nexus

#endif  // NEXUS_BROWSER_CLOUD_PROFILE_BACKUP_H_

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
