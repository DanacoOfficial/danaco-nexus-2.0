// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/ui/color/nexus_color_mixer.h
// Responsibility:   Implements nexus_color_mixer.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — mikser barw ramy okna z tokenów @nexus/tokens (ADR-0047).

#ifndef NEXUS_BROWSER_UI_COLOR_NEXUS_COLOR_MIXER_H_
#define NEXUS_BROWSER_UI_COLOR_NEXUS_COLOR_MIXER_H_

namespace ui {
class ColorProvider;
struct ColorProviderKey;
}  // namespace ui

namespace nexus {

// Rama okna w barwach @nexus/tokens (ADR-0047): pasek kart na bg.canvas,
// aktywna karta i pasek narzędzi na bg.surface, omnibox na bg.subtle, ikony
// fg.muted. Działa tylko dla motywu domyślnego — motyw, kolor użytkownika,
// motyw systemowy, wysoki kontrast i okna incognito zostają przy barwach
// Chromium.
void AddNexusColorMixer(ui::ColorProvider* provider,
                        const ui::ColorProviderKey& key);

}  // namespace nexus

#endif  // NEXUS_BROWSER_UI_COLOR_NEXUS_COLOR_MIXER_H_

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
