// Nexus One — mikser barw ramy okna z tokenów @nexus/tokens (ADR-0047).

#include "nexus/browser/ui/color/nexus_color_mixer.h"

#include "chrome/browser/ui/color/chrome_color_id.h"
#include "nexus/browser/ui/color/nexus_theme_tokens.h"
#include "ui/color/color_id.h"
#include "ui/color/color_mixer.h"
#include "ui/color/color_provider.h"
#include "ui/color/color_provider_key.h"
#include "ui/color/color_recipe.h"
#include "ui/color/system_theme.h"

namespace nexus {

namespace {

bool UsesDefaultTheme(const ui::ColorProviderKey& key) {
  return !key.custom_theme && !key.app_controller &&
         key.user_color_source ==
             ui::ColorProviderKey::UserColorSource::kBaseline &&
         key.system_theme == ui::SystemTheme::kDefault &&
         key.forced_colors == ui::ColorProviderKey::ForcedColors::kNone &&
         key.contrast_mode == ui::ColorProviderKey::ContrastMode::kNormal;
}

}  // namespace

void AddNexusColorMixer(ui::ColorProvider* provider,
                        const ui::ColorProviderKey& key) {
  if (!UsesDefaultTheme(key)) {
    return;
  }
  const tokens::ThemeColors& theme =
      key.color_mode == ui::ColorProviderKey::ColorMode::kDark
          ? tokens::kDarkTheme
          : tokens::kLightTheme;
  ui::ColorMixer& mixer = provider->AddMixer();

  mixer[ui::kColorFrameActive] = {theme.bg_canvas};
  mixer[ui::kColorFrameInactive] = {theme.bg_canvas};
  mixer[kColorTabBackgroundInactiveFrameActive] = {theme.bg_canvas};
  mixer[kColorTabBackgroundInactiveFrameInactive] = {theme.bg_canvas};
  mixer[kColorTabBackgroundActiveFrameActive] = {theme.bg_surface};
  mixer[kColorTabBackgroundActiveFrameInactive] = {theme.bg_surface};
  mixer[kColorTabForegroundActiveFrameActive] = {theme.fg_default};
  mixer[kColorTabForegroundActiveFrameInactive] = {theme.fg_muted};
  mixer[kColorTabForegroundInactiveFrameActive] = {theme.fg_muted};
  mixer[kColorTabForegroundInactiveFrameInactive] = {theme.fg_faint};
  mixer[kColorTabDividerFrameActive] = {theme.border_default};
  mixer[kColorTabDividerFrameInactive] = {theme.border_default};
  mixer[kColorNewTabButtonForegroundFrameActive] = {theme.fg_muted};

  mixer[kColorToolbar] = {theme.bg_surface};
  mixer[kColorToolbarText] = {theme.fg_default};
  mixer[kColorToolbarButtonIcon] = {theme.fg_muted};
  mixer[kColorToolbarButtonIconHovered] = {theme.fg_default};
  mixer[kColorToolbarSeparator] = {theme.border_default};
  mixer[kColorToolbarTopSeparatorFrameActive] = {theme.border_default};
  mixer[kColorToolbarTopSeparatorFrameInactive] = {theme.border_default};
  mixer[kColorToolbarButtonBackgroundHighlightedDefault] = {
      theme.accent_subtle};

  mixer[kColorLocationBarBackground] = {theme.bg_subtle};
  mixer[kColorLocationBarBackgroundHovered] = {theme.border_default};
  mixer[kColorOmniboxText] = {theme.fg_default};
  mixer[kColorSidePanelBackground] = {theme.bg_surface};
}

}  // namespace nexus
