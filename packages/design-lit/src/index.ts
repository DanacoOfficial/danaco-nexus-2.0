// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/src/index.ts
// Responsibility:   Implements index.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import "@nexus/design-icons/lit";

export { componentElements, reactOnlyComponents, supplementaryElements } from "./components.ts";
export { NxElement, registeredElements } from "./base/nx-element.ts";
export { inlineStyle } from "./base/inline-style.ts";
export { isReducedMotion, observeReducedMotion } from "./base/motion.ts";
export { ensureComponentStyles } from "./base/styles.ts";

export { NxAgentStatus } from "./elements/agent-status.ts";
export type {
  AgentRun,
  AgentStepAction,
  AgentStepData,
  AgentStepState,
} from "./elements/agent-status.ts";
export { announce, NxAnnouncer } from "./elements/announcer.ts";
export { NxAvatar } from "./elements/avatar.ts";
export { NxBadge, NxTag } from "./elements/badge.ts";
export { NxButton, NxIconButton, type ButtonVariant } from "./elements/button.ts";
export { NxCard } from "./elements/card.ts";
export { NxBeforeAfterCompare } from "./elements/compare.ts";
export {
  NxCommandPalette,
  onCommandPaletteShortcut,
  type CommandGroup,
  type CommandItem,
  type CommandMode,
  type CommandRunOptions,
} from "./elements/command-palette.ts";
export { NxDialog, type DialogConfirmDetail, type DialogVariant } from "./elements/dialog.ts";
export {
  NxEmptyState,
  type EmptyStateAction,
  type EmptyStateVariant,
} from "./elements/empty-state.ts";
export { NxField } from "./elements/field.ts";
export { NxProgress, NxProgressRing, NxSkeleton, NxSpinner } from "./elements/indicators.ts";
export { NxKbd } from "./elements/kbd.ts";
export { NxCluster, NxPageTransition, NxStack, NxStagger } from "./elements/layout.ts";
export { NxMenu, NxMenuItem, type MenuEntry, type MenuItemData } from "./elements/menu.ts";
export { NxSelect, type SelectOption } from "./elements/select.ts";
export { NxSheet, type SheetSide } from "./elements/sheet.ts";
export { NxSidePanel } from "./elements/side-panel.ts";
export { NxTable, type TableColumn, type TableSort } from "./elements/table.ts";
export { NxTabs, type TabItem } from "./elements/tabs.ts";
export { NxTextField, type InputAttributes } from "./elements/text-field.ts";
export { NxOneTimeCodeField, NxPasswordField } from "./elements/text-variants.ts";
export { NxTextarea } from "./elements/textarea.ts";
export {
  NxToastRegion,
  type ToastAction,
  type ToastData,
  type ToastOptions,
  type ToastVariant,
} from "./elements/toast-region.ts";
export {
  NxCheckbox,
  NxSwitch,
  type CheckboxChangeDetail,
  type SwitchChangeDetail,
} from "./elements/toggles.ts";
export { NxTooltip } from "./elements/tooltip.ts";

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
