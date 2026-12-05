// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/common/nexus_url_constants.h
// Responsibility:   Defines the nexus URL scheme constants.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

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

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
