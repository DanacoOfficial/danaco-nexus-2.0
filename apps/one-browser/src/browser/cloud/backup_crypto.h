// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/cloud/backup_crypto.h
// Responsibility:   Implements backup_crypto.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — szyfrowanie kopii zapasowej profilu (ADR-0040): format NXBK1, klucz AES-256-GCM z frazy
// synchronizacji przez scrypt z losową solą.
//
// Plik: wiersz `NXBK1`, wiersz nagłówka JSON (`kdf`, `n`, `r`, `p`, `salt`, `nonce` w base64) i szyfrogram.
// Oba wiersze są danymi uwierzytelnianymi AEAD — zmiana parametrów w nagłówku uniemożliwia odszyfrowanie.

#ifndef NEXUS_BROWSER_CLOUD_BACKUP_CRYPTO_H_
#define NEXUS_BROWSER_CLOUD_BACKUP_CRYPTO_H_

#include <cstdint>
#include <optional>
#include <string_view>
#include <vector>

#include "base/containers/span.h"

namespace nexus {

// Szyfruje archiwum kopii. Zwraca plik w formacie NXBK1.
std::vector<uint8_t> SealBackup(base::span<const uint8_t> archive,
                                std::string_view passphrase);

// Odszyfrowuje plik NXBK1. nullopt — zły format, nieobsługiwane parametry albo błędna fraza.
std::optional<std::vector<uint8_t>> OpenBackup(base::span<const uint8_t> sealed,
                                               std::string_view passphrase);

}  // namespace nexus

#endif  // NEXUS_BROWSER_CLOUD_BACKUP_CRYPTO_H_

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
