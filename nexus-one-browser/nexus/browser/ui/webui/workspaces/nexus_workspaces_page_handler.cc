// Nexus One — obsługa strony Workspaces: zapisane grupy kart (TabGroupSyncService) i bieżące okno (ADR-0033).

#include "nexus/browser/ui/webui/workspaces/nexus_workspaces_page_handler.h"

#include <algorithm>
#include <memory>
#include <utility>
#include <vector>

#include "base/strings/utf_string_conversions.h"
#include "base/uuid.h"
#include "chrome/browser/ui/browser_window/public/browser_window_interface.h"
#include "chrome/browser/ui/tabs/saved_tab_groups/tab_group_action_context_desktop.h"
#include "chrome/browser/ui/tabs/tab_strip_model.h"
#include "chrome/browser/ui/webui/webui_embedding_context.h"
#include "components/saved_tab_groups/public/saved_tab_group.h"
#include "components/saved_tab_groups/public/saved_tab_group_tab.h"
#include "components/saved_tab_groups/public/types.h"
#include "components/tab_groups/tab_group_color.h"
#include "components/tab_groups/tab_group_visual_data.h"
#include "content/public/browser/web_contents.h"
#include "nexus/grit/nexus_strings.h"
#include "ui/base/l10n/l10n_util.h"

namespace nexus {

namespace {

const char* ColorName(tab_groups::TabGroupColorId color) {
  switch (color) {
    case tab_groups::TabGroupColorId::kBlue:
      return "blue";
    case tab_groups::TabGroupColorId::kRed:
      return "red";
    case tab_groups::TabGroupColorId::kYellow:
      return "yellow";
    case tab_groups::TabGroupColorId::kGreen:
      return "green";
    case tab_groups::TabGroupColorId::kPink:
      return "pink";
    case tab_groups::TabGroupColorId::kPurple:
      return "purple";
    case tab_groups::TabGroupColorId::kCyan:
      return "cyan";
    case tab_groups::TabGroupColorId::kOrange:
      return "orange";
    case tab_groups::TabGroupColorId::kGrey:
    case tab_groups::TabGroupColorId::kNumEntries:
      return "grey";
  }
}

}  // namespace

NexusWorkspacesPageHandler::NexusWorkspacesPageHandler(
    mojo::PendingReceiver<nexus_workspaces::mojom::PageHandler> receiver,
    mojo::PendingRemote<nexus_workspaces::mojom::Page> page,
    content::WebContents* web_contents,
    tab_groups::TabGroupSyncService* service)
    : receiver_(this, std::move(receiver)),
      page_(std::move(page)),
      web_contents_(web_contents),
      service_(service) {
  observation_.Observe(service_);
}

NexusWorkspacesPageHandler::~NexusWorkspacesPageHandler() = default;

BrowserWindowInterface* NexusWorkspacesPageHandler::Browser() const {
  return webui::GetBrowserWindowInterface(web_contents_);
}

void NexusWorkspacesPageHandler::GetWorkspaces(GetWorkspacesCallback callback) {
  std::vector<nexus_workspaces::mojom::WorkspacePtr> workspaces;
  for (const tab_groups::SavedTabGroup& group : service_->GetAllGroups()) {
    auto workspace = nexus_workspaces::mojom::Workspace::New();
    workspace->id = group.saved_guid().AsLowercaseString();
    workspace->title = base::UTF16ToUTF8(group.title());
    workspace->color = ColorName(group.color());
    workspace->open = group.local_group_id().has_value();
    workspace->updated_ms = group.update_time().InMillisecondsFSinceUnixEpoch();
    workspace->tab_count_label = base::UTF16ToUTF8(l10n_util::GetPluralStringFUTF16(
        IDS_NEXUS_WORKSPACES_TAB_COUNT, group.saved_tabs().size()));
    for (const tab_groups::SavedTabGroupTab& tab : group.saved_tabs()) {
      workspace->tabs.push_back(nexus_workspaces::mojom::WorkspaceTab::New(
          base::UTF16ToUTF8(tab.title()), tab.url().spec()));
    }
    workspaces.push_back(std::move(workspace));
  }
  // Ostatnio zmieniane na górze listy.
  std::ranges::sort(workspaces, [](const auto& a, const auto& b) {
    return a->updated_ms > b->updated_ms;
  });
  std::move(callback).Run(std::move(workspaces));
}

void NexusWorkspacesPageHandler::OpenWorkspace(const std::string& id) {
  const base::Uuid uuid = base::Uuid::ParseLowercase(id);
  BrowserWindowInterface* browser = Browser();
  if (!uuid.is_valid() || !browser) {
    return;
  }
  service_->OpenTabGroup(
      uuid, std::make_unique<tab_groups::TabGroupActionContextDesktop>(
                browser, tab_groups::OpeningSource::kOpenedFromRevisitUi));
}

void NexusWorkspacesPageHandler::DeleteWorkspace(const std::string& id) {
  const base::Uuid uuid = base::Uuid::ParseLowercase(id);
  if (uuid.is_valid()) {
    service_->RemoveGroup(uuid);
  }
}

void NexusWorkspacesPageHandler::SaveCurrentWindow(
    const std::string& title,
    SaveCurrentWindowCallback callback) {
  BrowserWindowInterface* browser = Browser();
  TabStripModel* tabs = browser ? browser->GetTabStripModel() : nullptr;
  if (!tabs) {
    std::move(callback).Run("no_tabs");
    return;
  }
  // Karty przypięte nie mogą należeć do grupy; karty już zgrupowane należą do innego workspace'u.
  std::vector<int> indices;
  for (int index = 0; index < tabs->count(); ++index) {
    if (tabs->GetWebContentsAt(index) != web_contents_ &&
        !tabs->IsTabPinned(index) && !tabs->GetTabGroupForTab(index)) {
      indices.push_back(index);
    }
  }
  if (indices.empty()) {
    std::move(callback).Run("no_tabs");
    return;
  }
  const tab_groups::TabGroupId group = tabs->AddToNewGroup(indices);
  tabs->ChangeTabGroupVisuals(
      group, tab_groups::TabGroupVisualData(base::UTF8ToUTF16(title),
                                            tab_groups::TabGroupColorId::kBlue),
      /*is_customized=*/true);
  std::move(callback).Run(std::nullopt);
}

void NexusWorkspacesPageHandler::OnInitialized() {
  page_->OnWorkspacesChanged();
}

void NexusWorkspacesPageHandler::OnTabGroupAdded(
    const tab_groups::SavedTabGroup& group,
    tab_groups::TriggerSource source) {
  page_->OnWorkspacesChanged();
}

void NexusWorkspacesPageHandler::OnTabGroupUpdated(
    const tab_groups::SavedTabGroup& group,
    tab_groups::TriggerSource source) {
  page_->OnWorkspacesChanged();
}

void NexusWorkspacesPageHandler::OnTabGroupRemoved(
    const tab_groups::LocalTabGroupID& local_id,
    tab_groups::TriggerSource source) {
  page_->OnWorkspacesChanged();
}

void NexusWorkspacesPageHandler::OnTabGroupRemoved(
    const base::Uuid& sync_id,
    tab_groups::TriggerSource source) {
  page_->OnWorkspacesChanged();
}

void NexusWorkspacesPageHandler::OnWillBeDestroyed() {
  observation_.Reset();
}

}  // namespace nexus
