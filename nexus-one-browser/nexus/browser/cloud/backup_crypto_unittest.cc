// Nexus One — testy formatu kopii NXBK1 (ADR-0040).

#include "nexus/browser/cloud/backup_crypto.h"

#include <string>
#include <vector>

#include "base/containers/span.h"
#include "testing/gtest/include/gtest/gtest.h"

namespace nexus {
namespace {

std::vector<uint8_t> Bytes(std::string_view text) {
  return std::vector<uint8_t>(text.begin(), text.end());
}

std::string Text(const std::vector<uint8_t>& bytes) {
  return std::string(bytes.begin(), bytes.end());
}

// Podmienia fragment nagłówka JSON (wiersz po `NXBK1`) — sprawdza walidację i uwierzytelnienie nagłówka.
std::vector<uint8_t> ReplaceInHeader(const std::vector<uint8_t>& sealed,
                                     std::string_view from,
                                     std::string_view to) {
  std::string text = Text(sealed);
  const size_t header_end = text.find('\n', 6);
  const size_t at = text.find(from);
  EXPECT_NE(at, std::string::npos);
  EXPECT_LT(at, header_end);
  text.replace(at, from.size(), to);
  return Bytes(text);
}

TEST(NexusBackupCryptoTest, RoundTrip) {
  const std::vector<uint8_t> archive = Bytes("zip z zakładkami Nexus One");
  const std::vector<uint8_t> sealed = SealBackup(archive, "fraza-synchronizacji");
  EXPECT_TRUE(Text(sealed).starts_with("NXBK1\n{"));
  EXPECT_EQ(Text(sealed).find("zakładkami"), std::string::npos);
  EXPECT_EQ(OpenBackup(sealed, "fraza-synchronizacji"), archive);
}

TEST(NexusBackupCryptoTest, RandomSaltAndNonce) {
  const std::vector<uint8_t> archive = Bytes("ta sama treść");
  EXPECT_NE(SealBackup(archive, "fraza-synchronizacji"),
            SealBackup(archive, "fraza-synchronizacji"));
}

TEST(NexusBackupCryptoTest, WrongPassphrase) {
  const std::vector<uint8_t> sealed =
      SealBackup(Bytes("kopia"), "fraza-synchronizacji");
  EXPECT_FALSE(OpenBackup(sealed, "inna-fraza-synchronizacji").has_value());
}

TEST(NexusBackupCryptoTest, TamperedCiphertext) {
  std::vector<uint8_t> sealed = SealBackup(Bytes("kopia"), "fraza");
  sealed.back() ^= 0x01;
  EXPECT_FALSE(OpenBackup(sealed, "fraza").has_value());
}

TEST(NexusBackupCryptoTest, HeaderIsAuthenticated) {
  const std::vector<uint8_t> sealed = SealBackup(Bytes("kopia"), "fraza");
  // Zmiana parametru w granicach akceptowanych wartości: klucz inny, więc AEAD odrzuca plik.
  EXPECT_FALSE(
      OpenBackup(ReplaceInHeader(sealed, "\"p\":1", "\"p\":2"), "fraza")
          .has_value());
}

TEST(NexusBackupCryptoTest, RejectsInvalidFiles) {
  const std::vector<uint8_t> sealed = SealBackup(Bytes("kopia"), "fraza");
  EXPECT_FALSE(OpenBackup(Bytes(""), "fraza").has_value());
  EXPECT_FALSE(OpenBackup(Bytes("NXBK2\n{}\n"), "fraza").has_value());
  EXPECT_FALSE(OpenBackup(Bytes("NXBK1\nbez końca wiersza"), "fraza").has_value());
  EXPECT_FALSE(OpenBackup(Bytes("NXBK1\n[]\nx"), "fraza").has_value());
  EXPECT_FALSE(OpenBackup(Bytes("NXBK1\n{\"kdf\":\"pbkdf2\"}\nx"), "fraza").has_value());
  // Parametry kosztu poza limitem (ochrona przed plikiem wymuszającym ogromne zużycie pamięci).
  EXPECT_FALSE(OpenBackup(ReplaceInHeader(sealed, "\"n\":32768", "\"n\":2097152"),
                          "fraza")
                   .has_value());
  EXPECT_FALSE(
      OpenBackup(ReplaceInHeader(sealed, "\"r\":8", "\"r\":64"), "fraza").has_value());
  EXPECT_FALSE(
      OpenBackup(ReplaceInHeader(sealed, "\"p\":1", "\"p\":0"), "fraza").has_value());
  EXPECT_FALSE(OpenBackup(ReplaceInHeader(sealed, "\"salt\":\"", "\"salt\":\"!"),
                          "fraza")
                   .has_value());
  EXPECT_FALSE(OpenBackup(ReplaceInHeader(sealed, "\"nonce\":\"", "\"nonce\":\"AAAA"),
                          "fraza")
                   .has_value());
}

}  // namespace
}  // namespace nexus
