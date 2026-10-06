// Copyright 2026 Danaco. All rights reserved.

#ifndef NEXUS_COMMON_NEXUS_URL_CONSTANTS_H_
#define NEXUS_COMMON_NEXUS_URL_CONSTANTS_H_

#include <string_view>

namespace nexus {

// Alias schematu stron wewnętrznych: `nexus://settings` wpisane w omniboksie prowadzi do
// `chrome://settings`, a pasek adresu pokazuje strony `chrome://` jako `nexus://` (ADR-0029).
inline constexpr std::string_view kNexusScheme = "nexus";
inline constexpr std::u16string_view kNexusSchemePrefix16 = u"nexus://";
inline constexpr std::u16string_view kChromeSchemePrefix16 = u"chrome://";

// Host strony nowej karty Nexus (chrome://nexus-newtab, ADR-0034); fokus startowy ma jej pole, nie omniboks
// (ADR-0047).
inline constexpr char kNexusNewTabHost[] = "nexus-newtab";

}  // namespace nexus

#endif  // NEXUS_COMMON_NEXUS_URL_CONSTANTS_H_
