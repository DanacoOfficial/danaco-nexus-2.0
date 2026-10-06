// Nexus One — szyfrowanie kopii zapasowej profilu (ADR-0040).

#include "nexus/browser/cloud/backup_crypto.h"

#include <string>

#include "base/base64.h"
#include "base/containers/span.h"
#include "base/json/json_reader.h"
#include "base/json/json_writer.h"
#include "base/values.h"
#include "crypto/aead.h"
#include "crypto/random.h"
#include "third_party/boringssl/src/include/openssl/evp.h"

namespace nexus {

namespace {

constexpr std::string_view kMagic = "NXBK1\n";
constexpr crypto::aead::Algorithm kAlgorithm = crypto::aead::AES_256_GCM;
constexpr size_t kKeyBytes = 32;
constexpr size_t kSaltBytes = 16;
// scrypt: N = 2^15, r = 8, p = 1 (32 MiB pamięci) — koszt zgodny z zaleceniami RFC 7914 dla haseł interaktywnych.
constexpr uint64_t kScryptN = 1u << 15;
constexpr uint64_t kScryptR = 8;
constexpr uint64_t kScryptP = 1;
// Limit pamięci scrypt przy odczycie i zapisie (128 · r · N bajtów; 1 GiB mieści N = 2^20 przy r = 8).
constexpr size_t kScryptMaxMemory = 1024u * 1024 * 1024;
// Górna granica akceptowanych parametrów przy odczycie — plik z nagłówkiem wymuszającym ogromny koszt jest odrzucany.
constexpr uint64_t kMaxScryptN = 1u << 20;

std::optional<std::vector<uint8_t>> DeriveKey(std::string_view passphrase,
                                              base::span<const uint8_t> salt,
                                              uint64_t n,
                                              uint64_t r,
                                              uint64_t p) {
  std::vector<uint8_t> key(kKeyBytes);
  if (EVP_PBE_scrypt(passphrase.data(), passphrase.size(), salt.data(),
                     salt.size(), n, r, p, kScryptMaxMemory, key.data(),
                     key.size()) != 1) {
    return std::nullopt;
  }
  return key;
}

}  // namespace

std::vector<uint8_t> SealBackup(base::span<const uint8_t> archive,
                                std::string_view passphrase) {
  std::vector<uint8_t> salt = crypto::RandBytesAsVector(kSaltBytes);
  std::vector<uint8_t> nonce =
      crypto::RandBytesAsVector(crypto::aead::NonceSizeFor(kAlgorithm));
  std::optional<std::vector<uint8_t>> key =
      DeriveKey(passphrase, salt, kScryptN, kScryptR, kScryptP);
  CHECK(key);
  std::string header = base::WriteJson(base::DictValue()
                                           .Set("kdf", "scrypt")
                                           .Set("n", static_cast<int>(kScryptN))
                                           .Set("r", static_cast<int>(kScryptR))
                                           .Set("p", static_cast<int>(kScryptP))
                                           .Set("salt", base::Base64Encode(salt))
                                           .Set("nonce", base::Base64Encode(nonce)))
                           .value();
  std::string prefix = std::string(kMagic) + header + "\n";
  std::vector<uint8_t> sealed(prefix.begin(), prefix.end());
  std::vector<uint8_t> ciphertext = crypto::aead::Seal(
      kAlgorithm, *key, archive, nonce, base::as_byte_span(prefix));
  sealed.insert(sealed.end(), ciphertext.begin(), ciphertext.end());
  return sealed;
}

std::optional<std::vector<uint8_t>> OpenBackup(base::span<const uint8_t> sealed,
                                               std::string_view passphrase) {
  const std::string_view text(reinterpret_cast<const char*>(sealed.data()),
                              sealed.size());
  if (!text.starts_with(kMagic)) {
    return std::nullopt;
  }
  const size_t header_end = text.find('\n', kMagic.size());
  if (header_end == std::string_view::npos) {
    return std::nullopt;
  }
  std::optional<base::Value> header = base::JSONReader::Read(
      text.substr(kMagic.size(), header_end - kMagic.size()),
      base::JSON_PARSE_RFC);
  if (!header || !header->is_dict()) {
    return std::nullopt;
  }
  const base::DictValue& fields = header->GetDict();
  const std::string* kdf = fields.FindString("kdf");
  const std::optional<int> n = fields.FindInt("n");
  const std::optional<int> r = fields.FindInt("r");
  const std::optional<int> p = fields.FindInt("p");
  const std::string* salt_b64 = fields.FindString("salt");
  const std::string* nonce_b64 = fields.FindString("nonce");
  if (!kdf || *kdf != "scrypt" || !n || !r || !p || !salt_b64 || !nonce_b64 ||
      *n <= 1 || static_cast<uint64_t>(*n) > kMaxScryptN || *r < 1 || *r > 32 ||
      *p < 1 || *p > 16) {
    return std::nullopt;
  }
  std::optional<std::vector<uint8_t>> salt = base::Base64Decode(*salt_b64);
  std::optional<std::vector<uint8_t>> nonce = base::Base64Decode(*nonce_b64);
  if (!salt || salt->size() < kSaltBytes || !nonce ||
      nonce->size() != crypto::aead::NonceSizeFor(kAlgorithm)) {
    return std::nullopt;
  }
  std::optional<std::vector<uint8_t>> key = DeriveKey(
      passphrase, *salt, static_cast<uint64_t>(*n), static_cast<uint64_t>(*r),
      static_cast<uint64_t>(*p));
  if (!key) {
    return std::nullopt;
  }
  const size_t prefix_size = header_end + 1;
  return crypto::aead::Open(kAlgorithm, *key, sealed.subspan(prefix_size),
                            *nonce, sealed.first(prefix_size));
}

}  // namespace nexus
