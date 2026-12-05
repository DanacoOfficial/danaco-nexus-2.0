// Nexus One — model danych panelu Nexus: nazwy plików, węzły Cloud, kopie i dokumenty kolekcji (ADR-0038,
// ADR-0040). Funkcje bez stanu i bez zależności od przeglądarki — testowane w nexus_unittests.

#include "nexus/browser/ui/webui/sidebar/sidebar_model.h"

#include <algorithm>
#include <utility>

#include "base/json/json_reader.h"
#include "base/json/json_writer.h"
#include "base/strings/string_util.h"
#include "base/strings/utf_string_conversions.h"
#include "url/gurl.h"

namespace nexus {

using nexus_sidebar::mojom::CloudNode;
using nexus_sidebar::mojom::CloudNodePtr;
using nexus_sidebar::mojom::Collection;
using nexus_sidebar::mojom::CollectionItem;
using nexus_sidebar::mojom::CollectionPtr;

namespace {
constexpr size_t kMaxNameChars = 200;
}  // namespace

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

std::string TitleFromFileName(const std::string& name, const std::string& extension) {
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

bool IsFileWithExtension(const base::DictValue& node,
                         const std::string& extension) {
  const std::string* kind = node.FindString("kind");
  const std::string* name = node.FindString("name");
  return kind && *kind == "file" && name && base::EndsWith(*name, extension);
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

}  // namespace nexus
