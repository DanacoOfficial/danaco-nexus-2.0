// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/ui/webui/sidebar/sidebar_model.h
// Responsibility:   Implements sidebar_model.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — model danych panelu Nexus (ADR-0038, ADR-0040): funkcje bez stanu, testowane w nexus_unittests.

#ifndef NEXUS_BROWSER_UI_WEBUI_SIDEBAR_SIDEBAR_MODEL_H_
#define NEXUS_BROWSER_UI_WEBUI_SIDEBAR_SIDEBAR_MODEL_H_

#include <string>

#include "base/values.h"
#include "nexus/browser/ui/webui/sidebar/nexus_sidebar.mojom.h"

namespace nexus {

// Nazwa pliku z tytułu: bez separatorów ścieżki i znaków sterujących, najwyżej 200 znaków; pusty tytuł — `fallback`.
std::string FileName(const std::string& title,
                     const std::string& fallback,
                     const std::string& extension);

// Tytuł z nazwy pliku (bez rozszerzenia `extension`).
std::string TitleFromFileName(const std::string& name,
                              const std::string& extension);

// Węzeł Cloud i kopia zapasowa z odpowiedzi API; nullptr — brak wymaganych pól.
nexus_sidebar::mojom::CloudNodePtr ToCloudNode(const base::DictValue& node);
nexus_sidebar::mojom::BackupPtr ToBackup(const base::DictValue& item);

// Typ MIME do wysyłki w formacie akceptowanym przez Cloud (`typ/podtyp`), inaczej `application/octet-stream`.
std::string UploadContentType(const std::string& mime);

// Plik (nie folder) o nazwie z rozszerzeniem `extension`.
bool IsFileWithExtension(const base::DictValue& node,
                         const std::string& extension);

// Treść dokumentu kolekcji (`{"title", "items": [...]}`) i jej odczyt; nullptr — dokument niepoprawny.
// Odczyt przyjmuje wyłącznie adresy http i https.
std::string SerializeCollection(const nexus_sidebar::mojom::Collection& collection);
nexus_sidebar::mojom::CollectionPtr ParseCollection(const std::string& id,
                                                    const std::string& json);

}  // namespace nexus

#endif  // NEXUS_BROWSER_UI_WEBUI_SIDEBAR_SIDEBAR_MODEL_H_

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
