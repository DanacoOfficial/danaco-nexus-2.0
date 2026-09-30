// Nexus One — wpis panelu bocznego asystenta i jego akcja paska narzędzi (ADR-0028).

#include "nexus/browser/ui/views/side_panel/nexus_assistant_side_panel.h"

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
#include "nexus/browser/ui/webui/assistant/nexus_assistant_ui.h"
#include "nexus/grit/nexus_strings.h"
#include "ui/actions/actions.h"
#include "ui/base/l10n/l10n_util.h"
#include "ui/base/metadata/metadata_header_macros.h"
#include "ui/base/metadata/metadata_impl_macros.h"
#include "ui/base/models/image_model.h"
#include "ui/color/color_id.h"

namespace nexus {

namespace {

using SidePanelWebUIViewT_NexusAssistantUI =
    SidePanelWebUIViewT<NexusAssistantUI>;

// Widok panelu: strona WebUI asystenta w kontenerze panelu bocznego.
class NexusAssistantSidePanelView : public SidePanelWebUIViewT_NexusAssistantUI {
  METADATA_HEADER(NexusAssistantSidePanelView,
                  SidePanelWebUIViewT_NexusAssistantUI)

 public:
  NexusAssistantSidePanelView(Profile* profile, SidePanelEntryScope& scope)
      : SidePanelWebUIViewT(
            scope,
            /*on_show_cb=*/base::RepeatingClosure(),
            /*close_cb=*/base::RepeatingClosure(),
            std::make_unique<WebUIContentsWrapperT<NexusAssistantUI>>(
                GURL(kNexusAssistantUrl), profile,
                IDS_NEXUS_TASK_MANAGER_ASSISTANT,
                /*esc_closes_ui=*/false)) {}
  NexusAssistantSidePanelView(const NexusAssistantSidePanelView&) = delete;
  NexusAssistantSidePanelView& operator=(const NexusAssistantSidePanelView&) =
      delete;
  ~NexusAssistantSidePanelView() override = default;
};

}  // namespace
}  // namespace nexus

BEGIN_TEMPLATE_METADATA(nexus::SidePanelWebUIViewT_NexusAssistantUI,
                        SidePanelWebUIViewT)
END_METADATA

namespace nexus {
namespace {

BEGIN_METADATA(NexusAssistantSidePanelView)
END_METADATA

std::unique_ptr<views::View> CreateAssistantView(Profile* profile,
                                                 SidePanelEntryScope& scope) {
  return std::make_unique<NexusAssistantSidePanelView>(profile, scope);
}

}  // namespace

void RegisterAssistantSidePanel(BrowserWindowInterface* browser,
                                SidePanelRegistry* window_registry) {
  window_registry->Register(std::make_unique<SidePanelEntry>(
      SidePanelEntry::Key(SidePanelEntry::Id::kAssistant),
      base::BindRepeating(&CreateAssistantView, browser->GetProfile()),
      /*default_content_width_callback=*/base::NullCallback()));
}

std::unique_ptr<actions::ActionItem> CreateAssistantSidePanelAction(
    BrowserWindowInterface* browser) {
  return actions::ActionItem::Builder(
             CreateToggleSidePanelActionCallback(
                 SidePanelEntryKey(SidePanelEntryId::kAssistant), browser))
      .SetActionId(kActionSidePanelShowAssistant)
      .SetText(l10n_util::GetStringUTF16(IDS_NEXUS_ASSISTANT_SIDE_PANEL_TITLE))
      .SetTooltipText(
          l10n_util::GetStringUTF16(IDS_NEXUS_ASSISTANT_SIDE_PANEL_TOOLTIP))
      .SetImage(ui::ImageModel::FromVectorIcon(vector_icons::kChatSparkIcon,
                                               ui::kColorIcon))
      .SetProperty(actions::kActionItemPinnableKey,
                   std::underlying_type_t<actions::ActionPinnableState>(
                       actions::ActionPinnableState::kPinnable))
      .Build();
}

}  // namespace nexus
