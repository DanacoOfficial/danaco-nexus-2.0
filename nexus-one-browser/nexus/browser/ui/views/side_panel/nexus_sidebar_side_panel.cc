// Nexus One — wpis panelu bocznego Nexus i jego akcja paska narzędzi (ADR-0038).

#include "nexus/browser/ui/views/side_panel/nexus_sidebar_side_panel.h"

#include <type_traits>

#include "base/functional/bind.h"
#include "base/functional/callback_helpers.h"
#include "chrome/browser/profiles/profile.h"
#include "chrome/browser/ui/actions/chrome_action_id.h"
#include "chrome/browser/ui/browser_window/public/browser_window_interface.h"
#include "chrome/browser/ui/side_panel/side_panel_action_callback.h"
#include "chrome/browser/ui/side_panel/side_panel_entry.h"
#include "chrome/browser/ui/side_panel/side_panel_entry_id.h"
#include "chrome/browser/ui/side_panel/side_panel_entry_key.h"
#include "chrome/browser/ui/side_panel/side_panel_registry.h"
#include "chrome/browser/ui/views/side_panel/side_panel_web_ui_view.h"
#include "components/vector_icons/vector_icons.h"
#include "nexus/browser/ui/webui/sidebar/nexus_sidebar_ui.h"
#include "nexus/grit/nexus_strings.h"
#include "ui/actions/actions.h"
#include "ui/base/l10n/l10n_util.h"
#include "ui/base/metadata/metadata_header_macros.h"
#include "ui/base/metadata/metadata_impl_macros.h"
#include "ui/base/models/image_model.h"
#include "ui/color/color_id.h"

namespace nexus {

namespace {

using SidePanelWebUIViewT_NexusSidebarUI = SidePanelWebUIViewT<NexusSidebarUI>;

// Widok panelu: strona WebUI panelu Nexus w kontenerze panelu bocznego.
class NexusSidebarSidePanelView : public SidePanelWebUIViewT_NexusSidebarUI {
  METADATA_HEADER(NexusSidebarSidePanelView, SidePanelWebUIViewT_NexusSidebarUI)

 public:
  NexusSidebarSidePanelView(Profile* profile, SidePanelEntryScope& scope)
      : SidePanelWebUIViewT(
            scope,
            /*on_show_cb=*/base::RepeatingClosure(),
            /*close_cb=*/base::RepeatingClosure(),
            std::make_unique<WebUIContentsWrapperT<NexusSidebarUI>>(
                GURL(kNexusSidebarUrl), profile, IDS_NEXUS_TASK_MANAGER_SIDEBAR,
                /*esc_closes_ui=*/false)) {}
  NexusSidebarSidePanelView(const NexusSidebarSidePanelView&) = delete;
  NexusSidebarSidePanelView& operator=(const NexusSidebarSidePanelView&) =
      delete;
  ~NexusSidebarSidePanelView() override = default;
};

}  // namespace
}  // namespace nexus

BEGIN_TEMPLATE_METADATA(nexus::SidePanelWebUIViewT_NexusSidebarUI,
                        SidePanelWebUIViewT)
END_METADATA

namespace nexus {
namespace {

BEGIN_METADATA(NexusSidebarSidePanelView)
END_METADATA

std::unique_ptr<views::View> CreateSidebarView(Profile* profile,
                                               SidePanelEntryScope& scope) {
  return std::make_unique<NexusSidebarSidePanelView>(profile, scope);
}

}  // namespace

void RegisterNexusSidebarSidePanel(BrowserWindowInterface* browser,
                                   SidePanelRegistry* window_registry) {
  window_registry->Register(std::make_unique<SidePanelEntry>(
      SidePanelEntry::Key(SidePanelEntry::Id::kNexusSidebar),
      base::BindRepeating(&CreateSidebarView, browser->GetProfile()),
      /*default_content_width_callback=*/base::NullCallback()));
}

std::unique_ptr<actions::ActionItem> CreateNexusSidebarSidePanelAction(
    BrowserWindowInterface* browser) {
  return actions::ActionItem::Builder(
             CreateToggleSidePanelActionCallback(
                 SidePanelEntryKey(SidePanelEntryId::kNexusSidebar), browser))
      .SetActionId(kActionSidePanelShowNexusSidebar)
      .SetText(l10n_util::GetStringUTF16(IDS_NEXUS_SIDEBAR_TITLE))
      .SetTooltipText(
          l10n_util::GetStringUTF16(IDS_NEXUS_SIDEBAR_SIDE_PANEL_TOOLTIP))
      .SetImage(ui::ImageModel::FromVectorIcon(vector_icons::kFolderOpenIcon,
                                               ui::kColorIcon))
      .SetProperty(actions::kActionItemPinnableKey,
                   std::underlying_type_t<actions::ActionPinnableState>(
                       actions::ActionPinnableState::kPinnable))
      .Build();
}

}  // namespace nexus
