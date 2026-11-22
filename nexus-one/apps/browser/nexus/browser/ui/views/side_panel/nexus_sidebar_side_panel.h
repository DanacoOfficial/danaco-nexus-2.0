// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
// Nexus One — wpis panelu bocznego Nexus (historia, chmura, notatki, kolekcje) i jego akcja paska narzędzi
// (ADR-0038).

#ifndef NEXUS_BROWSER_UI_VIEWS_SIDE_PANEL_NEXUS_SIDEBAR_SIDE_PANEL_H_
#define NEXUS_BROWSER_UI_VIEWS_SIDE_PANEL_NEXUS_SIDEBAR_SIDE_PANEL_H_

#include <memory>

namespace actions {
class ActionItem;
}

class BrowserWindowInterface;
class SidePanelRegistry;

namespace nexus {

// Rejestruje wpis `SidePanelEntryId::kNexusSidebar` w rejestrze okna (wywołanie z SidePanelHelper).
void RegisterNexusSidebarSidePanel(BrowserWindowInterface* browser,
                                   SidePanelRegistry* window_registry);

// Akcja `kActionSidePanelShowNexusSidebar` (przycisk paska narzędzi i menu), dodawana w BrowserActions.
std::unique_ptr<actions::ActionItem> CreateNexusSidebarSidePanelAction(
    BrowserWindowInterface* browser);

}  // namespace nexus

#endif  // NEXUS_BROWSER_UI_VIEWS_SIDE_PANEL_NEXUS_SIDEBAR_SIDE_PANEL_H_
