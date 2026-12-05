// Nexus One — testy modelu danych panelu Nexus (ADR-0038, ADR-0040).

#include "nexus/browser/ui/webui/sidebar/sidebar_model.h"

#include <string>
#include <utility>
#include <vector>

#include "base/values.h"
#include "testing/gtest/include/gtest/gtest.h"
#include "url/gurl.h"

namespace nexus {
namespace {

using nexus_sidebar::mojom::Collection;
using nexus_sidebar::mojom::CollectionItem;

TEST(NexusSidebarModelTest, FileNameSanitizesTitles) {
  EXPECT_EQ(FileName("Plan tygodnia", "Notatka", ".md"), "Plan tygodnia.md");
  EXPECT_EQ(FileName("  a/b\\c\td  ", "Notatka", ".md"), "a-b-c-d.md");
  EXPECT_EQ(FileName("   ", "Notatka", ".md"), "Notatka.md");
  EXPECT_EQ(FileName("Zażółć gęślą jaźń", "Notatka", ".md"), "Zażółć gęślą jaźń.md");
  const std::string long_title(250, 'x');
  EXPECT_EQ(FileName(long_title, "Notatka", ".md"), std::string(200, 'x') + ".md");
}

TEST(NexusSidebarModelTest, TitleFromFileName) {
  EXPECT_EQ(TitleFromFileName("Plan.md", ".md"), "Plan");
  EXPECT_EQ(TitleFromFileName("Plan.txt", ".md"), "Plan.txt");
}

TEST(NexusSidebarModelTest, ToCloudNode) {
  auto node = ToCloudNode(base::DictValue()
                              .Set("id", "n1")
                              .Set("name", "Nexus")
                              .Set("kind", "folder")
                              .Set("size", 0)
                              .Set("updatedAt", "2026-09-30T08:00:00.000Z"));
  ASSERT_TRUE(node);
  EXPECT_TRUE(node->is_folder);
  EXPECT_EQ(node->updated_at, "2026-09-30T08:00:00.000Z");

  auto file = ToCloudNode(
      base::DictValue().Set("id", "n2").Set("name", "raport.txt").Set("kind", "file").Set("size", 42));
  ASSERT_TRUE(file);
  EXPECT_FALSE(file->is_folder);
  EXPECT_EQ(file->size, 42);
  EXPECT_EQ(file->updated_at, "");

  EXPECT_FALSE(ToCloudNode(base::DictValue().Set("id", "n3").Set("name", "x")));
}

TEST(NexusSidebarModelTest, ToBackup) {
  base::DictValue item = base::DictValue()
                             .Set("id", "b1")
                             .Set("nodeId", "n1")
                             .Set("deviceName", "laptop")
                             .Set("profileName", "Osobisty")
                             .Set("size", 1171)
                             .Set("createdAt", "2026-09-30T09:30:00.000Z");
  auto backup = ToBackup(item);
  ASSERT_TRUE(backup);
  EXPECT_EQ(backup->node_id, "n1");
  EXPECT_EQ(backup->size, 1171);
  item.Remove("nodeId");
  EXPECT_FALSE(ToBackup(item));
}

TEST(NexusSidebarModelTest, UploadContentType) {
  EXPECT_EQ(UploadContentType("text/plain"), "text/plain");
  EXPECT_EQ(UploadContentType("application/vnd.nexus+json"), "application/vnd.nexus+json");
  EXPECT_EQ(UploadContentType(""), "application/octet-stream");
  EXPECT_EQ(UploadContentType("text"), "application/octet-stream");
  EXPECT_EQ(UploadContentType("/plain"), "application/octet-stream");
  EXPECT_EQ(UploadContentType("text/"), "application/octet-stream");
  EXPECT_EQ(UploadContentType("text/plain; charset=utf-8"), "application/octet-stream");
  EXPECT_EQ(UploadContentType(std::string(250, 'a') + "/" + std::string(10, 'b')),
            "application/octet-stream");
}

TEST(NexusSidebarModelTest, IsFileWithExtension) {
  EXPECT_TRUE(IsFileWithExtension(base::DictValue().Set("kind", "file").Set("name", "Plan.md"), ".md"));
  EXPECT_FALSE(IsFileWithExtension(base::DictValue().Set("kind", "folder").Set("name", "Stare.md"), ".md"));
  EXPECT_FALSE(IsFileWithExtension(base::DictValue().Set("kind", "file").Set("name", "Plan.txt"), ".md"));
  EXPECT_FALSE(IsFileWithExtension(base::DictValue().Set("kind", "file"), ".md"));
}

TEST(NexusSidebarModelTest, CollectionRoundTrip) {
  auto collection = Collection::New("c1", "Lektury", std::vector<nexus_sidebar::mojom::CollectionItemPtr>());
  collection->items.push_back(
      CollectionItem::New(GURL("https://nexus-one.test/artykul"), "Artykuł", "2026-09-30T09:00:00Z"));
  const std::string json = SerializeCollection(*collection);
  auto parsed = ParseCollection("c1", json);
  ASSERT_TRUE(parsed);
  EXPECT_EQ(parsed->title, "Lektury");
  ASSERT_EQ(parsed->items.size(), 1u);
  EXPECT_EQ(parsed->items[0]->url, GURL("https://nexus-one.test/artykul"));
  EXPECT_EQ(parsed->items[0]->title, "Artykuł");
}

TEST(NexusSidebarModelTest, ParseCollectionRejectsUnsafeEntries) {
  // Dokument edytowalny poza przeglądarką: tylko adresy http/https, brakujący tytuł zastępuje adres.
  auto parsed = ParseCollection(
      "c2",
      R"json({"title":"Mieszana","items":[
        {"url":"javascript:alert(1)","title":"x"},
        {"url":"file:///etc/passwd","title":"x"},
        {"url":"chrome://settings","title":"x"},
        "nie obiekt",
        {"title":"bez adresu"},
        {"url":"http://nexus-one.test/a"}
      ]})json");
  ASSERT_TRUE(parsed);
  ASSERT_EQ(parsed->items.size(), 1u);
  EXPECT_EQ(parsed->items[0]->title, "http://nexus-one.test/a");
  EXPECT_EQ(parsed->items[0]->added_at, "");

  EXPECT_FALSE(ParseCollection("c3", "nie json"));
  EXPECT_FALSE(ParseCollection("c3", "[]"));
  EXPECT_FALSE(ParseCollection("c3", R"({"items":[]})"));
  EXPECT_FALSE(ParseCollection("c3", R"({"title":"bez listy"})"));
}

}  // namespace
}  // namespace nexus
